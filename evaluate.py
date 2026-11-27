#!/usr/bin/env python3
"""Evaluate the impersonation labeler against the annotated ``data.csv``.

What it reports
---------------
* Per-label precision / recall / F1 (one-vs-rest) and overall accuracy over
  the four classes {possible-impersonation, disclosed-unofficial,
  unverified-official-claim, none}. Rows annotated ``ambiguous`` are
  excluded from metrics (pre-registered rule, see docs/DATA.md) but their
  predictions are listed.
* The headline metric: precision/recall of ``possible-impersonation``
  with 95% bootstrap confidence intervals (resampling cases).
* Confusion matrix, breakdowns by source (handoff / collected / synthetic)
  and by case category, and every error with its evidence trail.
* Ablation: each preset in ``ABLATION_PRESETS`` adds one component, on dev,
  test and the two fresh sets (generalisation to identities not sampled before).
* Threshold sweep for the full labeler (precision-recall trade-off).
* Efficiency: decision latency, peak memory, network calls.

Usage
-----
    python evaluate.py                       # all splits, all reports -> results/
    python evaluate.py --split dev           # tune on dev only
    python evaluate.py --split test --preset risk-score --quiet
"""
from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import random
import statistics
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from identity_text import cache_entries, clear_caches
from policy_proposal_labeler import (ALL_LABELS, ABLATION_PRESETS, DEFAULT_PRESET, LabelerConfig, PolicyProposalLabeler,
                                     PostRecord)

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
CLASSES = ALL_LABELS + ("none",)
HEADLINE = "possible-impersonation"


# ==========================================================================
# Data
# ==========================================================================
def load_rows(path: Path, splits: Optional[Sequence[str]] = None) -> List[Dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if splits:
        rows = [r for r in rows if r["split"] in splits]
    return rows


def predict(labeler: PolicyProposalLabeler, rows: Iterable[Dict[str, str]]) -> List[Dict[str, object]]:
    """Run the labeler; return one prediction dict per row."""
    out = []
    for row in rows:
        decision = labeler.decide(PostRecord.from_row(row))
        out.append({
            "row": row,
            "predicted": decision.labels[0] if decision.labels else "none",
            "decision": decision,
        })
    return out


# ==========================================================================
# Metrics
# ==========================================================================
def per_label_metrics(gold: Sequence[str], pred: Sequence[str], label: str) -> Dict[str, float]:
    tp = sum(g == label and p == label for g, p in zip(gold, pred))
    fp = sum(g != label and p == label for g, p in zip(gold, pred))
    fn = sum(g == label and p != label for g, p in zip(gold, pred))
    tn = len(gold) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else float("nan")
    recall = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * precision * recall / (precision + recall) if tp else 0.0
    fpr = fp / (fp + tn) if fp + tn else float("nan")
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "support": tp + fn,
            "precision": precision, "recall": recall, "f1": f1, "false_positive_rate": fpr}


def bootstrap_ci(gold: Sequence[str], pred: Sequence[str], label: str, metric: str,
                 iterations: int = 2000, seed: int = 5342) -> Tuple[float, float]:
    """95% percentile bootstrap CI for precision or recall of ``label``."""
    rng = random.Random(seed)
    n = len(gold)
    values = []
    for _ in range(iterations):
        idx = [rng.randrange(n) for _ in range(n)]
        m = per_label_metrics([gold[i] for i in idx], [pred[i] for i in idx], label)[metric]
        if m == m:  # skip NaN
            values.append(m)
    if not values:
        return float("nan"), float("nan")
    values.sort()
    return values[int(0.025 * len(values))], values[int(0.975 * len(values)) - 1]


def summarise(predictions: List[Dict[str, object]], with_ci: bool = True) -> Dict[str, object]:
    scored = [p for p in predictions if p["row"]["expected_label"] != "ambiguous"]
    gold = [p["row"]["expected_label"] for p in scored]
    pred = [p["predicted"] for p in scored]
    labels = {label: per_label_metrics(gold, pred, label) for label in CLASSES}
    accuracy = sum(g == p for g, p in zip(gold, pred)) / len(gold) if gold else float("nan")
    macro_f1 = statistics.mean(labels[l]["f1"] for l in ALL_LABELS if labels[l]["support"])
    # binary view: did we (wrongly) put the *accusatory* label on someone?
    summary = {
        "n_cases": len(predictions), "n_scored": len(scored),
        "n_ambiguous_excluded": len(predictions) - len(scored),
        "accuracy": accuracy, "macro_f1_labels": macro_f1, "per_label": labels,
        "confusion": confusion_matrix(gold, pred),
    }
    # Human-in-the-loop view (A2 design): a true impersonator is "caught" if it is
    # labeled OR routed to the human review queue.
    positives = [p for p in scored if p["row"]["expected_label"] == HEADLINE]
    if positives:
        caught = sum(p["predicted"] == HEADLINE or p["decision"].needs_human_review for p in positives)
        queued_negatives = sum(p["decision"].needs_human_review for p in scored if p["row"]["expected_label"] != HEADLINE)
        summary["label_or_review_recall"] = caught / len(positives)
        summary["review_queue_size"] = sum(p["decision"].needs_human_review for p in scored)
        summary["review_queue_negatives"] = queued_negatives
    if with_ci and gold:
        summary["headline_ci"] = {
            "precision": bootstrap_ci(gold, pred, HEADLINE, "precision"),
            "recall": bootstrap_ci(gold, pred, HEADLINE, "recall"),
        }
    return summary


def confusion_matrix(gold: Sequence[str], pred: Sequence[str]) -> Dict[str, Dict[str, int]]:
    matrix = {g: {p: 0 for p in CLASSES} for g in CLASSES}
    for g, p in zip(gold, pred):
        matrix[g][p] += 1
    return matrix


def breakdown(predictions: List[Dict[str, object]], key: str) -> Dict[str, Dict[str, object]]:
    groups: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    for p in predictions:
        groups[p["row"][key]].append(p)
    out = {}
    for name, items in sorted(groups.items()):
        scored = [p for p in items if p["row"]["expected_label"] != "ambiguous"]
        correct = sum(p["predicted"] == p["row"]["expected_label"] for p in scored)
        out[name] = {"n": len(items), "scored": len(scored), "correct": correct,
                     "accuracy": correct / len(scored) if scored else float("nan"),
                     "gold": dict(Counter(p["row"]["expected_label"] for p in items)),
                     "predicted": dict(Counter(p["predicted"] for p in items))}
    return out


# ==========================================================================
# Experiments
# ==========================================================================
ABLATION_SPLITS = ("dev", "test", "fresh1", "fresh2")


def run_ablation(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    table = []
    for preset in ABLATION_PRESETS:
        labeler = PolicyProposalLabeler(preset=preset)
        for split in ABLATION_SPLITS:
            subset = [r for r in rows if r["split"] == split]
            summary = summarise(predict(labeler, subset), with_ci=False)
            head = summary["per_label"][HEADLINE]
            table.append({"config": preset, "split": split, "accuracy": summary["accuracy"],
                          "pi_precision": head["precision"], "pi_recall": head["recall"], "pi_f1": head["f1"],
                          "pi_fp": head["fp"], "pi_fn": head["fn"], "macro_f1": summary["macro_f1_labels"]})
    return table


def run_threshold_sweep(rows: List[Dict[str, str]]) -> List[Dict[str, object]]:
    table = []
    for step in range(30, 101, 5):
        threshold = step / 100
        config = dataclasses.replace(ABLATION_PRESETS[DEFAULT_PRESET], impersonation_threshold=threshold,
                                     review_floor=min(threshold, 0.40))
        labeler = PolicyProposalLabeler(config=config)
        for split in ("dev", "test"):
            subset = [r for r in rows if r["split"] == split]
            head = summarise(predict(labeler, subset), with_ci=False)["per_label"][HEADLINE]
            table.append({"threshold": threshold, "split": split, "precision": head["precision"],
                          "recall": head["recall"], "f1": head["f1"], "fp": head["fp"], "fn": head["fn"]})
    return table


def measure_efficiency(rows: List[Dict[str, str]], repeats: int = 5) -> Dict[str, float]:
    """Latency per decision (offline), registry load time and peak memory.

    Latency is timed WITHOUT tracemalloc (which slows Python ~2x); memory is
    measured in a separate pass with tracemalloc on.
    """
    t0 = time.perf_counter()
    labeler = PolicyProposalLabeler()
    load_seconds = time.perf_counter() - t0
    records = [PostRecord.from_row(r) for r in rows]
    for record in records:  # warm caches once, as a long-running labeler would be
        labeler.decide(record)
    latencies = []
    for _ in range(repeats):
        for record in records:
            start = time.perf_counter()
            labeler.decide(record)
            latencies.append((time.perf_counter() - start) * 1000)
    latencies.sort()

    clear_caches()  # measure memory from a cold start, caches included
    tracemalloc.start()
    fresh = PolicyProposalLabeler()
    _, after_load_peak = tracemalloc.get_traced_memory()
    for record in records:
        fresh.decide(record)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "decisions_timed": len(latencies),
        "load_seconds": load_seconds,
        "latency_ms_mean": statistics.mean(latencies),
        "latency_ms_median": latencies[len(latencies) // 2],
        "latency_ms_p95": latencies[int(0.95 * len(latencies)) - 1],
        "latency_ms_max": latencies[-1],
        "throughput_per_second": 1000 / statistics.mean(latencies),
        "peak_memory_mb": peak / 1e6,
        "memory_after_load_mb": after_load_peak / 1e6,
        "network_calls_offline": 0,
        "network_calls_live_per_post": "2 (getProfile + getPosts) + 1 PLC audit-log call; profiles are cached",
        "registry_entities": len(labeler.registry),
        "cache_entries_after_run": cache_entries(),
    }


# ==========================================================================
# Reporting
# ==========================================================================
def fmt(x: object) -> str:
    if isinstance(x, float):
        return "  n/a" if x != x else f"{x:5.3f}"
    return str(x)


def print_summary(title: str, summary: Dict[str, object]) -> None:
    print(f"\n=== {title}: {summary['n_scored']} scored cases ({summary['n_ambiguous_excluded']} ambiguous excluded)")
    print(f"accuracy {fmt(summary['accuracy'])}   macro-F1 over labels {fmt(summary['macro_f1_labels'])}")
    print(f"{'label':<28}{'P':>7}{'R':>7}{'F1':>7}{'TP':>5}{'FP':>5}{'FN':>5}{'supp':>6}")
    for label in CLASSES:
        m = summary["per_label"][label]
        print(f"{label:<28}{fmt(m['precision']):>7}{fmt(m['recall']):>7}{fmt(m['f1']):>7}"
              f"{m['tp']:>5}{m['fp']:>5}{m['fn']:>5}{m['support']:>6}")
    if "label_or_review_recall" in summary:
        print(f"{HEADLINE} caught by label OR human-review queue: {fmt(summary['label_or_review_recall'])}  "
              f"(queue size {summary['review_queue_size']}, of which {summary['review_queue_negatives']} not impersonation)")
    if "headline_ci" in summary:
        ci = summary["headline_ci"]
        print(f"{HEADLINE}: precision 95% CI [{fmt(ci['precision'][0])}, {fmt(ci['precision'][1])}]  "
              f"recall 95% CI [{fmt(ci['recall'][0])}, {fmt(ci['recall'][1])}]")
    print("confusion (rows = gold, cols = predicted):")
    short = {"possible-impersonation": "PI", "disclosed-unofficial": "DU", "unverified-official-claim": "UOC", "none": "none"}
    print(" " * 6 + "".join(f"{short[c]:>6}" for c in CLASSES))
    for g in CLASSES:
        print(f"{short[g]:>6}" + "".join(f"{summary['confusion'][g][p]:>6}" for p in CLASSES))


def error_report(predictions: List[Dict[str, object]], title: str) -> str:
    lines = [f"# Errors: {title}", ""]
    errors = [p for p in predictions if p["row"]["expected_label"] not in ("ambiguous", p["predicted"])]
    ambiguous = [p for p in predictions if p["row"]["expected_label"] == "ambiguous"]
    lines.append(f"{len(errors)} errors out of {len(predictions) - len(ambiguous)} scored cases.\n")
    for p in errors:
        row, decision = p["row"], p["decision"]
        lines += [f"## {row['case_id']} ({row['source']}, {row['case_category']}): gold `{row['expected_label']}`, "
                  f"predicted `{p['predicted']}`",
                  f"- account: `@{row['author_handle']}`  display: `{row['author_display_name']}`",
                  f"- bio: {row['author_bio'][:160]!r}",
                  f"- post: {row['post_text'][:160]!r}" if row["post_text"] else "- post: (profile-level case)",
                  f"- annotator rationale: {row['annotation_rationale']}",
                  "```", decision.explain(), "```", ""]
    lines += ["# Ambiguous cases (excluded from metrics)", ""]
    for p in ambiguous:
        lines.append(f"- {p['row']['case_id']} `@{p['row']['author_handle']}` -> predicted `{p['predicted']}` "
                     f"(risk {p['decision'].risk_score:.2f}): {p['row']['annotation_rationale']}")
    return "\n".join(lines) + "\n"


def write_predictions(predictions: List[Dict[str, object]], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["case_id", "split", "source", "case_category", "author_handle", "expected_label",
                         "predicted_label", "correct", "outcome", "risk_score", "matched_entity",
                         "needs_human_review", "signals"])
        for p in predictions:
            row, d = p["row"], p["decision"]
            writer.writerow([row["case_id"], row["split"], row["source"], row["case_category"], row["author_handle"],
                             row["expected_label"], p["predicted"],
                             "" if row["expected_label"] == "ambiguous" else p["predicted"] == row["expected_label"],
                             d.outcome, f"{d.risk_score:.2f}", d.matched_entity or "", d.needs_human_review,
                             " | ".join(f"{s.name}:{s.weight:.2f}" for s in d.signals)])


def make_charts(ablation: List[Dict[str, object]], sweep: List[Dict[str, object]], summary_test: Dict[str, object]) -> None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib not installed: skipping charts)")
        return
    ink, muted, blue, orange = "#1f2933", "#7b8794", "#2563eb", "#d97706"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": muted,
                         "axes.labelcolor": ink, "xtick.color": ink, "ytick.color": ink})

    # 1. ablation: PI precision and recall on test, per preset
    test_rows = [r for r in ablation if r["split"] == "test"]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    xs = range(len(test_rows))
    width = 0.38
    ax.bar([x - width / 2 for x in xs], [r["pi_precision"] for r in test_rows], width, color=blue, label="precision")
    ax.bar([x + width / 2 for x in xs], [r["pi_recall"] for r in test_rows], width, color=orange, label="recall")
    for x, r in zip(xs, test_rows):
        ax.text(x - width / 2, r["pi_precision"] + 0.02, f"{r['pi_precision']:.2f}", ha="center", fontsize=7, color=ink)
        ax.text(x + width / 2, r["pi_recall"] + 0.02, f"{r['pi_recall']:.2f}", ha="center", fontsize=7, color=ink)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(["exact\nname", "+ look-\nalikes", "+ exclu-\nsions", "+ risk\nscore", "+ profile\ncues", "full\n(+ extended)"][:len(test_rows)], fontsize=8)
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("possible-impersonation (test)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    fig.tight_layout()
    fig.savefig(RESULTS / "ablation_test.png", dpi=200)
    plt.close(fig)

    # 1b. generalisation: PI recall on test vs the two fresh sets, last three presets
    green = "#059669"
    split_colors = (("test", blue, "test"), ("fresh1", orange, "fresh-1 (new identities)"),
                    ("fresh2", green, "fresh-2 (held out)"))
    versions = [v for v in ("risk-score", "profile-cues", "full") if any(r["config"] == v for r in ablation)]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    width = 0.26
    for k, (split, color, label) in enumerate(split_colors):
        vals = [next((r["pi_recall"] for r in ablation if r["config"] == v and r["split"] == split), float("nan")) for v in versions]
        pos = [i + (k - 1) * width for i in range(len(versions))]
        ax.bar(pos, vals, width, color=color, label=label)
        for x, val in zip(pos, vals):
            if val == val:
                ax.text(x, val + 0.02, f"{val:.2f}", ha="center", fontsize=7, color=ink)
    ax.set_xticks(range(len(versions)))
    ax.set_xticklabels(["core risk score", "+ profile cues", "full labeler"])
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("possible-impersonation recall")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left", fontsize=7, ncol=3)
    fig.tight_layout()
    fig.savefig(RESULTS / "generalisation_fresh.png", dpi=200)
    plt.close(fig)

    # 2. threshold sweep (precision-recall vs threshold) on test
    test_sweep = [r for r in sweep if r["split"] == "test"]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot([r["threshold"] for r in test_sweep], [r["precision"] for r in test_sweep], color=blue, marker="o", ms=3, label="precision")
    ax.plot([r["threshold"] for r in test_sweep], [r["recall"] for r in test_sweep], color=orange, marker="o", ms=3, label="recall")
    chosen = ABLATION_PRESETS[DEFAULT_PRESET].impersonation_threshold
    ax.axvline(chosen, color=muted, ls="--", lw=1)
    ax.text(chosen + 0.01, 0.05, "chosen threshold", color=muted, fontsize=8)
    ax.set_xlabel("risk-score threshold for possible-impersonation")
    ax.set_ylim(0, 1.05)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower left")
    fig.tight_layout()
    fig.savefig(RESULTS / "threshold_sweep_test.png", dpi=200)
    plt.close(fig)

    # 3. confusion matrix on test
    short = ["PI", "DU", "UOC", "none"]
    matrix = [[summary_test["confusion"][g][p] for p in CLASSES] for g in CLASSES]
    fig, ax = plt.subplots(figsize=(3.8, 3.4))
    ax.imshow(matrix, cmap="Blues")
    for i in range(4):
        for j in range(4):
            value = matrix[i][j]
            ax.text(j, i, str(value), ha="center", va="center", color="white" if value > 40 else ink, fontsize=10)
    ax.set_xticks(range(4)); ax.set_yticks(range(4))
    ax.set_xticklabels(short); ax.set_yticklabels(short)
    ax.set_xlabel("predicted"); ax.set_ylabel("gold")
    fig.tight_layout()
    fig.savefig(RESULTS / "confusion_test.png", dpi=200)
    plt.close(fig)


def _jsonable(obj):
    if isinstance(obj, float) and obj != obj:
        return None
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    return obj


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate the impersonation labeler on data.csv")
    parser.add_argument("--data", default=str(ROOT / "data.csv"))
    parser.add_argument("--split", choices=["dev", "test", "redteam", "fresh1", "fresh2", "all"], default="all")
    parser.add_argument("--preset", default=DEFAULT_PRESET, choices=list(ABLATION_PRESETS))
    parser.add_argument("--quiet", action="store_true", help="skip ablation, sweep, efficiency and charts")
    args = parser.parse_args(argv)
    RESULTS.mkdir(exist_ok=True)
    rows = load_rows(Path(args.data))
    labeler = PolicyProposalLabeler(preset=args.preset)

    splits = ["dev", "test", "redteam", "fresh1", "fresh2"] if args.split == "all" else [args.split]
    report: Dict[str, object] = {"preset": args.preset}
    all_predictions = []
    for split in splits:
        subset = [r for r in rows if r["split"] == split]
        if not subset:
            continue
        predictions = predict(labeler, subset)
        all_predictions += predictions
        summary = summarise(predictions)
        print_summary(f"{args.preset} on {split}", summary)
        report[split] = summary
        report[f"{split}_by_source"] = breakdown(predictions, "source")
        report[f"{split}_by_category"] = breakdown(predictions, "case_category")
        (RESULTS / f"errors_{split}.md").write_text(error_report(predictions, f"{args.preset} on {split}"), encoding="utf-8")
        for source, stats in report[f"{split}_by_source"].items():
            print(f"  {source:<16} n={stats['n']:<4} accuracy={fmt(stats['accuracy'])}")
    if args.split == "all":
        real = [p for p in all_predictions if p["row"]["split"] in ("dev", "test") and p["row"]["is_synthetic"] == "no"]
        synth = [p for p in all_predictions if p["row"]["split"] in ("dev", "test") and p["row"]["is_synthetic"] == "yes"]
        report["real_only_dev_test"] = summarise(real)
        report["synthetic_only_dev_test"] = summarise(synth)
        print_summary(f"{args.preset} on REAL data only (dev+test)", report["real_only_dev_test"])
        print_summary(f"{args.preset} on SYNTHETIC data only (dev+test)", report["synthetic_only_dev_test"])
    write_predictions(all_predictions, RESULTS / "predictions.csv")

    if not args.quiet:
        ablation = run_ablation(rows)
        sweep = run_threshold_sweep(rows)
        efficiency = measure_efficiency([r for r in rows if r["split"] in ("dev", "test")])
        report.update({"ablation": ablation, "threshold_sweep": sweep, "efficiency": efficiency})
        for name, table in (("ablation", ablation), ("threshold_sweep", sweep)):
            with (RESULTS / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(table[0]))
                writer.writeheader()
                writer.writerows(table)
        print("\n=== ablation (possible-impersonation)")
        print(f"{'preset':<14}{'split':<8}{'acc':>7}{'P':>7}{'R':>7}{'F1':>7}{'FP':>5}{'FN':>5}")
        for r in ablation:
            print(f"{r['config']:<14}{r['split']:<8}{fmt(r['accuracy']):>7}{fmt(r['pi_precision']):>7}"
                  f"{fmt(r['pi_recall']):>7}{fmt(r['pi_f1']):>7}{r['pi_fp']:>5}{r['pi_fn']:>5}")
        print("\n=== efficiency (offline)")
        for key, value in efficiency.items():
            print(f"  {key:<28} {fmt(value) if isinstance(value, float) else value}")
        if "test" in report:
            make_charts(ablation, sweep, report["test"])
    (RESULTS / "metrics.json").write_text(json.dumps(_jsonable(report), indent=2, default=str), encoding="utf-8")
    print(f"\nwrote results/ (metrics.json, predictions.csv, errors_*.md{', charts' if not args.quiet else ''})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
