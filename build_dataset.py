#!/usr/bin/env python3
"""Assemble ``data.csv`` from the annotated sources in ``data_sources/``.

Sources (see docs/DATA.md for provenance and annotation procedure)
------------------------------------------------------------------
1. ``handoff/01_data_for_annotation.csv`` + ``handoff/00_original_data_enriched.csv``
   150 real posts retrieved via the public API by Member 1, with ground truth
   in ``handoff_ground_truth.csv``.
2. ``real_lookalike_candidates.csv``: 191 real accounts found with
   ``app.bsky.actor.searchActors`` for protected identities (2026-11-26).
3. ``synthetic_cases.csv``: 80 clearly-labelled synthetic stress tests.
4. ``fresh1_lookalike_candidates.csv``: 165 real accounts for 18 protected identities
   whose lookalikes are not in source 2 (e.g. Mark Hamill, Binance, Ledger, ABC News),
   labelled and SHA-256 fingerprinted before the labeler ran on them. Split ``fresh1``.
5. ``fresh2_lookalike_candidates.csv``: 64 real accounts for six more identities
   (Taylor Swift, Coinbase, Angelina Jolie, ProPublica, Lizzo, Google), collected and
   fingerprinted after the labeler was frozen and scored once. Split ``fresh2``.
6. ``redteam_cases.csv``: adversarial cases written to break the core labeler.
   Always assigned split ``redteam``.
7. ``bluesky_moderation_labels.csv``: labels that Bluesky's own moderation service
   (moderation.bsky.app) shows on real accounts, used as an independent check of our
   gold labels (tools/external_validation.py). The fresh files carry this column too.

Split
-----
Rows are split into ``dev`` (used to design and tune the rules) and
``test`` (held out, reported in the write-up) **by author DID**, so no
account appears on both sides (the handoff warned about account leakage:
e.g. 73 publisher posts come from 8 accounts). The split is a deterministic
hash, so re-running gives the same split.

Run:  python build_dataset.py            (writes data.csv)
"""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "data_sources"
OUTPUT = ROOT / "data.csv"

FIELDS = [
    "case_id", "source", "is_synthetic", "split", "url", "post_uri",
    "author_handle", "author_did", "author_display_name", "author_bio", "post_text",
    "bsky_verified", "account_created_at", "post_created_at", "handle_history",
    "target_entity", "expected_label", "case_category", "annotation_rationale",
    "bluesky_moderation_label",
    "annotator_1_label", "annotator_2_label", "adjudication_note",
]
TEST_FRACTION = 0.5


def read_csv(path: Path) -> List[Dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def assign_split(did: str, handle: str) -> str:
    key = (did or handle).encode("utf-8")
    bucket = int(hashlib.sha256(key).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "test" if bucket < TEST_FRACTION else "dev"


def profile_url(handle: str) -> str:
    return f"https://bsky.app/profile/{handle}"


def post_url(handle: str, post_uri: str) -> str:
    if post_uri and "/app.bsky.feed.post/" in post_uri:
        return f"https://bsky.app/profile/{handle}/post/{post_uri.rsplit('/', 1)[-1]}"
    return profile_url(handle)


def handoff_rows() -> List[Dict[str, str]]:
    annotated = {r["case_id"]: r for r in read_csv(SOURCES / "handoff" / "01_data_for_annotation.csv")}
    enriched = {r["case_id"]: r for r in read_csv(SOURCES / "handoff" / "00_original_data_enriched.csv")}
    truth = {r["case_id"]: r for r in read_csv(SOURCES / "handoff_ground_truth.csv")}
    rows = []
    for case_id, a in annotated.items():
        e, t = enriched[case_id], truth[case_id]
        rows.append(dict(
            case_id=case_id, source="handoff_real", is_synthetic="no", url=a["source_url"],
            post_uri=a["actual_post_uri"], author_handle=a["author_handle"], author_did=a["author_did"],
            author_display_name=a["author_display_name"], author_bio=a["author_bio"], post_text=a["post_text"],
            bsky_verified=t["bsky_verified"], account_created_at="", post_created_at=e.get("created_at", ""),
            handle_history="", target_entity="", expected_label=t["expected_label"],
            case_category=t["case_category"], annotation_rationale=t["annotation_rationale"]))
    return rows


def collected_rows() -> List[Dict[str, str]]:
    rows = []
    for r in read_csv(SOURCES / "real_lookalike_candidates.csv"):
        rows.append(dict(
            case_id=r["case_id"], source="collected_real", is_synthetic="no",
            url=post_url(r["author_handle"], r["post_uri"]), post_uri=r["post_uri"],
            author_handle=r["author_handle"], author_did=r["author_did"],
            author_display_name=r["author_display_name"], author_bio=r["author_bio"], post_text=r["post_text"],
            bsky_verified=r["bsky_verified"], account_created_at=r["account_created_at"], post_created_at="",
            handle_history="", target_entity=r["target_entity"], expected_label=r["expected_label"],
            case_category=r["case_category"], annotation_rationale=r["annotation_rationale"]))
    return rows


def fresh_rows(filename: str, source: str) -> List[Dict[str, str]]:
    """Fresh sets of real accounts, labelled and fingerprinted (``*.sha256``)
    before the labeler ran on them (see docs/DATA.md, section 5)."""
    path = SOURCES / filename
    if not path.exists():
        return []
    rows = []
    for r in read_csv(path):
        rows.append(dict(
            case_id=r["case_id"], source=source, is_synthetic="no", url=profile_url(r["author_handle"]),
            post_uri="", author_handle=r["author_handle"], author_did=r["author_did"],
            author_display_name=r["author_display_name"], author_bio=r["author_bio"], post_text="",
            bsky_verified=r["bsky_verified"], account_created_at=r["account_created_at"], post_created_at="",
            handle_history="", target_entity=r["target_entity"], expected_label=r["expected_label"],
            case_category=r["case_category"], annotation_rationale=r["annotation_rationale"],
            bluesky_moderation_label=r["bluesky_moderation_label"]))
    return rows


def synthetic_rows(filename: str, source: str) -> List[Dict[str, str]]:
    path = SOURCES / filename
    if not path.exists():
        return []
    rows = []
    for r in read_csv(path):
        rows.append(dict(
            case_id=r["case_id"], source=source, is_synthetic="yes", url=profile_url(r["author_handle"]), post_uri="",
            author_handle=r["author_handle"], author_did=r["author_did"],
            author_display_name=r["author_display_name"], author_bio=r["author_bio"], post_text=r["post_text"],
            bsky_verified=r["bsky_verified"], account_created_at=r["account_created_at"],
            post_created_at=r["post_created_at"], handle_history=r["handle_history"],
            target_entity=r["target_entity"], expected_label=r["expected_label"],
            case_category=r["case_category"], annotation_rationale=r["annotation_rationale"]))
    return rows


def main() -> None:
    rows = handoff_rows() + collected_rows() + synthetic_rows("synthetic_cases.csv", "synthetic")
    for row in rows:
        row["split"] = assign_split(row["author_did"], row["author_handle"])
    redteam = synthetic_rows("redteam_cases.csv", "redteam")
    for row in redteam:
        row["split"] = "redteam"
    rows += redteam
    for name in ("fresh1", "fresh2"):
        fresh = fresh_rows(f"{name}_lookalike_candidates.csv", f"{name}_real")
        for row in fresh:
            row["split"] = name
        rows += fresh
    moderation = {r["author_handle"]: r["bluesky_moderation_label"]
                  for r in read_csv(SOURCES / "bluesky_moderation_labels.csv")}
    for row in rows:
        # Independent check: the label Bluesky's own moderation service shows on the
        # account ("impersonation" / "none"), or "unchecked" (synthetic or not looked up).
        if row.get("bluesky_moderation_label"):
            pass  # fresh rows carry the label seen in their search result
        elif row["is_synthetic"] == "no":
            row["bluesky_moderation_label"] = moderation.get(row["author_handle"], "unchecked")
        else:
            row["bluesky_moderation_label"] = "n/a (synthetic)"
        for field in ("annotator_1_label", "annotator_2_label", "adjudication_note"):
            row.setdefault(field, "")
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows -> {OUTPUT.name}")
    print("  by source:", dict(Counter(r["source"] for r in rows)))
    print("  by split :", dict(Counter(r["split"] for r in rows)))
    print("  by label :", dict(Counter(r["expected_label"] for r in rows)))


if __name__ == "__main__":
    main()
