#!/usr/bin/env python3
"""Offline schema/quality check for Member 1 handoff. No network calls."""
from pathlib import Path
import csv
from collections import Counter
ROOT = Path(__file__).resolve().parent

def load(name):
    with (ROOT/name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

rows = load("01_data_for_annotation.csv")
original = load("00_original_data_enriched.csv")
leads = load("02_impersonation_leads.csv")
print("Original rows:", len(original))
print("Reviewer rows:", len(rows))
print("Unique cases:", len({r["case_id"] for r in rows}))
print("Unique post URLs:", len({r["source_url"] for r in rows}))
print("Unique author DIDs:", len({r["author_did"] for r in rows}))
print("Retrieved posts:", sum(r["api_status"] == "retrieved" for r in rows))
print("Report leads:", len(leads))
print("Review types:", dict(Counter(r["review_type"] for r in rows)))
print("Final ground-truth labels assigned:", sum(bool(r["policy_ground_truth"].strip()) for r in rows))
assert len(rows) == len(original) == 150
assert len({r["case_id"] for r in rows}) == 150
assert len({r["source_url"] for r in rows}) == 150
assert all(r["api_status"] == "retrieved" for r in rows)
print("PASS: structural checks complete (NOT human-label verification)")
