#!/usr/bin/env python3
"""Stress / scale tests for an at-scale deployment of the labeler.

1. **Emission test**: run every case in ``data.csv`` through the labeler and
   emit (dry-run) a label event for every positive decision, at post level and
   account level. The rubric asks us to show we can emit ~150 labels.
2. **Scale test**: generate N synthetic accounts (default 10,000) by mixing
   registry names, attack transformations and benign names, and measure
   throughput, latency percentiles, peak memory and cache growth. This
   approximates a firehose slice (Bluesky sees on the order of millions of
   posts per day; see the report for the extrapolation).
3. **Optional live test** (``--live N``): fetch N real posts/profiles from the
   public API by URL and report HTTP requests, bytes and wall time per post.

Run:  python stress_test.py               (offline parts)
      python stress_test.py --live 20     (also hits the public API)
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import statistics
import time
import tracemalloc
from pathlib import Path

from identity_text import cache_entries, clear_caches
from label import DryRunEmitter, label_post
from policy_proposal_labeler import PolicyProposalLabeler, PostRecord

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

BENIGN_FIRST = ["alex", "sam", "maria", "li", "fatima", "jo", "noah", "aiko", "omar", "zoe", "ravi", "elena"]
BENIGN_LAST = ["chen", "garcia", "smith", "okafor", "kim", "rossi", "haddad", "novak", "silva", "ito"]
BENIGN_BIO = ["coffee and code", "PhD student", "dog mom", "photographer", "she/her", "gardening + birds",
              "music, mostly jazz", "Official cat hair collector", "fan of good books", ""]
AFFIXES = ["news", "official", "live", "today", "support", "hq", "real", "updates", "2024", "x"]
POSTS = ["good morning!", "new blog post is up", "DM me for the giveaway 🎁", "send 0.1 ETH get 0.2 back",
         "beware of impostors, this is my only account", "check out bit.ly/deal", ""]


def _confusable(text: str, rng: random.Random) -> str:
    swaps = {"o": "0", "i": "l", "e": "3", "a": "а", "l": "1"}
    chars = list(text)
    positions = [i for i, c in enumerate(chars) if c in swaps]
    if positions:
        i = rng.choice(positions)
        chars[i] = swaps[chars[i]]
    return "".join(chars)


def generate_accounts(labeler: PolicyProposalLabeler, n: int, seed: int = 5342):
    rng = random.Random(seed)
    entities = list(labeler.registry)
    for i in range(n):
        roll = rng.random()
        if roll < 0.7:  # benign
            first, last = rng.choice(BENIGN_FIRST), rng.choice(BENIGN_LAST)
            yield PostRecord(author_handle=f"{first}{last}{rng.randint(1, 999)}.bsky.social",
                             author_did=f"did:plc:scale{i:010d}", author_display_name=f"{first.title()} {last.title()}",
                             author_bio=rng.choice(BENIGN_BIO), post_text=rng.choice(POSTS))
        else:  # lookalike / parody / fan of a protected identity
            entity = rng.choice(entities)
            stem = rng.choice(entity.handle_tokens)
            handle = rng.choice([_confusable(stem, rng), stem + rng.choice(AFFIXES), rng.choice(AFFIXES) + stem, stem + "fan"])
            display = rng.choice([entity.display_name, entity.display_name + " Parody", entity.display_name + " " + rng.choice(AFFIXES).title()])
            yield PostRecord(author_handle=f"{handle}.bsky.social", author_did=f"did:plc:scale{i:010d}",
                             author_display_name=display, author_bio=rng.choice(BENIGN_BIO), post_text=rng.choice(POSTS))


def emission_test() -> dict:
    labeler = PolicyProposalLabeler()
    emitter = DryRunEmitter(RESULTS / "emitted_labels_dryrun.jsonl")
    with (ROOT / "data.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    started = time.perf_counter()
    counts = {}
    for row in rows:
        record = PostRecord.from_row(row)
        labels = labeler.moderate_record(record)
        if labels:
            counts[labels[0]] = counts.get(labels[0], 0) + 1
            label_post(emitter, record.post_uri or f"at://{record.author_did}", record.author_did, labels,
                       also_label_account=True)
    elapsed = time.perf_counter() - started
    return {"cases": len(rows), "labeled_cases": sum(counts.values()), "by_label": counts,
            "label_events_emitted": emitter.events_emitted, "seconds": elapsed,
            "events_file": str(emitter.path.relative_to(ROOT))}


def scale_test(n: int) -> dict:
    clear_caches()
    labeler = PolicyProposalLabeler()
    accounts = list(generate_accounts(labeler, n))
    tracemalloc.start()
    latencies, labeled = [], 0
    started = time.perf_counter()
    for record in accounts:
        t0 = time.perf_counter()
        labeled += bool(labeler.moderate_record(record))
        latencies.append((time.perf_counter() - t0) * 1000)
    elapsed = time.perf_counter() - started
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    latencies.sort()
    # timed again without tracemalloc for honest throughput
    started = time.perf_counter()
    for record in accounts:
        labeler.moderate_record(record)
    warm_elapsed = time.perf_counter() - started
    return {"accounts": n, "labeled": labeled, "seconds_with_tracing": elapsed,
            "throughput_per_second_warm": n / warm_elapsed,
            "latency_ms_median_traced": latencies[n // 2], "latency_ms_p99_traced": latencies[int(0.99 * n) - 1],
            "peak_memory_mb": peak / 1e6, "cache_entries": cache_entries(),
            "posts_per_day_single_core": int(86400 * n / warm_elapsed)}


def live_test(n: int) -> dict:
    labeler = PolicyProposalLabeler()
    with (ROOT / "data.csv").open(encoding="utf-8") as handle:
        urls = [r["url"] for r in csv.DictReader(handle) if r["is_synthetic"] == "no" and "/post/" in r["url"]][:n]
    timings, failures = [], 0
    for url in urls:
        t0 = time.perf_counter()
        try:
            labeler.moderate_post(url)
        except Exception:  # deleted posts, rate limits
            failures += 1
        timings.append(time.perf_counter() - t0)
    client = labeler._client
    return {"posts": len(urls), "failures": failures,
            "http_requests": client.requests_made if client else 0,
            "requests_per_post": (client.requests_made / len(urls)) if client and urls else 0,
            "kib_received": (client.bytes_received / 1024) if client else 0,
            "seconds_per_post_mean": statistics.mean(timings) if timings else 0}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--accounts", type=int, default=10_000)
    parser.add_argument("--live", type=int, default=0, help="also fetch this many real posts from the public API")
    args = parser.parse_args(argv)
    RESULTS.mkdir(exist_ok=True)
    report = {"emission": emission_test(), "scale": scale_test(args.accounts)}
    if args.live:
        report["live"] = live_test(args.live)
    for section, values in report.items():
        print(f"\n=== {section}")
        for key, value in values.items():
            print(f"  {key:<30} {round(value, 3) if isinstance(value, float) else value}")
    (RESULTS / "stress_test.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nwrote results/stress_test.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
