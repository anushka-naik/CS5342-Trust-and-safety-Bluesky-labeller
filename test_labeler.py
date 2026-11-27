#!/usr/bin/env python3
"""Run the labeler over a CSV of cases and compare with expected labels.

Modelled on the course starter's ``test-labeler.py``: it reads cases, calls
the labeler on each, prints what it would label, and (optionally) emits the
labels. It is also the script we run live in the video demo.

Examples
--------
    python test_labeler.py                         # offline, data.csv test split
    python test_labeler.py --split all --show errors
    python test_labeler.py --case R025 --explain   # one case with its evidence trail
    python test_labeler.py --emit dry-run          # also "emit" labels to results/emitted_labels_dryrun.jsonl
    python test_labeler.py --live --limit 10       # re-fetch real posts from the public API first
    python test_labeler.py --emit ozone            # REALLY emit (needs atproto + .env, see label.py)

Input CSV needs either the ``data.csv`` columns, or just ``url`` +
``expected_label`` (live mode only).
"""
from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path
from typing import Dict, List

from label import DryRunEmitter, label_post
from policy_proposal_labeler import ABLATION_PRESETS, DEFAULT_PRESET, PolicyProposalLabeler, PostRecord

ROOT = Path(__file__).resolve().parent
SHORT = {"possible-impersonation": "PI", "disclosed-unofficial": "DU", "unverified-official-claim": "UOC",
         "none": "-", "ambiguous": "?"}


def load_cases(path: Path, split: str, case_ids: List[str], limit: int) -> List[Dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if case_ids:
        rows = [r for r in rows if r.get("case_id") in case_ids]
    elif split != "all" and rows and "split" in rows[0]:
        rows = [r for r in rows if r["split"] == split]
    return rows[:limit] if limit else rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Run the impersonation labeler on a CSV of cases")
    parser.add_argument("csv", nargs="?", default=str(ROOT / "data.csv"))
    parser.add_argument("--split", default="test", choices=["dev", "test", "redteam", "all"])
    parser.add_argument("--case", action="append", default=[], help="only these case_ids (repeatable)")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--preset", default=DEFAULT_PRESET, choices=list(ABLATION_PRESETS))
    parser.add_argument("--live", action="store_true", help="fetch each post/profile from the public API by URL")
    parser.add_argument("--emit", choices=["none", "dry-run", "ozone"], default="none")
    parser.add_argument("--account-labels", action="store_true", help="when emitting, also label the author account")
    parser.add_argument("--show", choices=["all", "errors", "labeled"], default="all")
    parser.add_argument("--explain", action="store_true", help="print the evidence trail for shown cases")
    args = parser.parse_args(argv)

    labeler = PolicyProposalLabeler(preset=args.preset)
    cases = load_cases(Path(args.csv), args.split, args.case, args.limit)
    if not cases:
        print("No cases selected.", file=sys.stderr)
        return 1
    emitter = None
    if args.emit == "dry-run":
        emitter = DryRunEmitter(ROOT / "results" / "emitted_labels_dryrun.jsonl")
    elif args.emit == "ozone":
        from label import OzoneEmitter
        emitter = OzoneEmitter()

    correct = scored = labeled = 0
    started = time.perf_counter()
    print(f"labeler {args.preset} | {len(cases)} cases | mode {'LIVE' if args.live else 'offline'} | emit {args.emit}\n")
    print(f"{'case':<6} {'gold':>4} {'pred':>4}  {'':2} account")
    for row in cases:
        try:
            record = labeler.fetch_record(row["url"]) if args.live else PostRecord.from_row(row)
        except Exception as exc:  # network errors, deleted posts
            print(f"{row.get('case_id', '?'):<6} fetch failed: {exc}")
            continue
        decision = labeler.decide(record)
        predicted = decision.labels[0] if decision.labels else "none"
        gold = row.get("expected_label", "")
        is_scored = gold not in ("", "ambiguous")
        ok = predicted == gold
        scored += is_scored
        correct += is_scored and ok
        labeled += bool(decision.labels)
        if emitter is not None and decision.labels:
            label_post(emitter, record.post_uri or f"at://{record.author_did}", record.author_did,
                       decision.labels, also_label_account=args.account_labels)
        show = args.show == "all" or (args.show == "errors" and is_scored and not ok) or (args.show == "labeled" and decision.labels)
        if show:
            mark = "  " if not is_scored else ("ok" if ok else "XX")
            review = "  [review queue]" if decision.needs_human_review else ""
            print(f"{row.get('case_id', ''):<6} {SHORT.get(gold, gold):>4} {SHORT[predicted]:>4}  {mark} "
                  f"@{record.author_handle}  \"{record.author_display_name[:40]}\"{review}")
            if args.explain:
                print("       " + decision.explain().replace("\n", "\n       "))
    elapsed = time.perf_counter() - started
    print(f"\n{correct}/{scored} correct ({correct / scored:.1%}) on scored cases" if scored else "")
    print(f"{labeled} cases labeled; {elapsed:.2f}s total, {1000 * elapsed / len(cases):.2f} ms per case")
    if emitter is not None:
        where = getattr(emitter, "path", "Ozone")
        print(f"{emitter.events_emitted} label events emitted -> {where}")
    if args.live and labeler._client is not None:
        print(f"network: {labeler._client.requests_made} HTTP requests, {labeler._client.bytes_received / 1024:.1f} KiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
