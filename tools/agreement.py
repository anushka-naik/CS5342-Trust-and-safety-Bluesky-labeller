#!/usr/bin/env python3
"""Inter-annotator agreement for the double-review pass (docs/DATA.md §4).

Fill ``annotator_1_label`` and ``annotator_2_label`` in data.csv (or a copy)
independently, then run:

    python tools/agreement.py               # reads data.csv
    python tools/agreement.py my_copy.csv

Prints raw agreement and Cohen's kappa over rows where both columns are
filled, plus every disagreement so the team can adjudicate it (write the
outcome in ``adjudication_note`` and, if needed, update ``expected_label``
in the source file under data_sources/ and re-run build_dataset.py).
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def cohens_kappa(a, b) -> float:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def main(path: str = str(ROOT / "data.csv")) -> int:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("annotator_1_label") and r.get("annotator_2_label")]
    if not rows:
        print("No rows have both annotator_1_label and annotator_2_label filled in yet.")
        return 1
    a = [r["annotator_1_label"].strip() for r in rows]
    b = [r["annotator_2_label"].strip() for r in rows]
    agree = sum(x == y for x, y in zip(a, b))
    print(f"double-annotated rows: {len(rows)}")
    print(f"raw agreement: {agree}/{len(rows)} = {agree / len(rows):.1%}")
    print(f"Cohen's kappa: {cohens_kappa(a, b):.3f}")
    vs_gold = sum(r["annotator_1_label"].strip() == r["expected_label"] for r in rows)
    print(f"annotator 1 vs current expected_label: {vs_gold}/{len(rows)}")
    print("\ndisagreements to adjudicate:")
    for r, x, y in zip(rows, a, b):
        if x != y:
            print(f"  {r['case_id']:<6} @{r['author_handle']:<40} A1={x:<26} A2={y}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
