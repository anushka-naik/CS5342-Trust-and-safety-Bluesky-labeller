"""Integration tests: dataset integrity, live-mode plumbing (with a fake
network), label emission, and a regression guard on the reported metrics."""
import csv
import json
from pathlib import Path

import pytest

from bluesky_client import BlueskyPublicClient, parse_bluesky_url
from evaluate import load_rows, predict, summarise
from label import DryRunEmitter, label_post
from policy_proposal_labeler import ALL_LABELS, PolicyProposalLabeler, PostRecord

ROOT = Path(__file__).resolve().parents[1]


# ------------------------------------------------------------- data.csv
@pytest.fixture(scope="module")
def rows():
    return load_rows(ROOT / "data.csv")


def test_data_csv_integrity(rows):
    ids = [r["case_id"] for r in rows]
    assert len(ids) == len(set(ids)), "duplicate case ids"
    assert len(rows) >= 400
    valid = set(ALL_LABELS) | {"none", "ambiguous"}
    assert all(r["expected_label"] in valid for r in rows)
    assert all(r["is_synthetic"] in ("yes", "no") for r in rows)
    assert all(r["author_did"].startswith(("did:plc:synthetic", "did:plc:redteam")) for r in rows if r["is_synthetic"] == "yes")


def test_no_account_in_both_dev_and_test(rows):
    dev = {r["author_did"] for r in rows if r["split"] == "dev"}
    test = {r["author_did"] for r in rows if r["split"] == "test"}
    assert not dev & test, "account leakage between splits"


def test_build_is_reproducible(tmp_path, monkeypatch):
    import build_dataset
    monkeypatch.setattr(build_dataset, "OUTPUT", tmp_path / "data.csv")
    build_dataset.main()
    assert (tmp_path / "data.csv").read_text(encoding="utf-8") == (ROOT / "data.csv").read_text(encoding="utf-8")


# ----------------------------------------------------- regression guard
def test_reported_test_metrics_hold(rows):
    """Pins the headline numbers in the report. If a code change moves them,
    this fails and the report must be updated deliberately."""
    summary = summarise(predict(PolicyProposalLabeler(), [r for r in rows if r["split"] == "test"]), with_ci=False)
    head = summary["per_label"]["possible-impersonation"]
    assert summary["accuracy"] >= 0.98
    assert head["precision"] >= 0.99
    assert head["recall"] >= 0.94
    assert summary["label_or_review_recall"] >= 0.97


@pytest.mark.parametrize("split, acc, precision, recall", [
    ("fresh1", 0.87, 0.90, 0.73),   # fresh-1: new identities, also used to design the extended cues
    ("fresh2", 0.81, 0.92, 0.66),   # fresh-2: held out, scored once
])
def test_fresh_held_out_floors(rows, split, acc, precision, recall):
    """Pins the fresh-set numbers in the report (rounded down)."""
    summary = summarise(predict(PolicyProposalLabeler(), [r for r in rows if r["split"] == split]), with_ci=False)
    head = summary["per_label"]["possible-impersonation"]
    assert summary["accuracy"] >= acc and head["precision"] >= precision and head["recall"] >= recall


def test_fresh_sets_match_their_fingerprints():
    import hashlib
    for name in ("fresh1_lookalike_candidates", "fresh2_lookalike_candidates"):
        digest = hashlib.sha256((ROOT / "data_sources" / f"{name}.csv").read_bytes()).hexdigest()
        assert (ROOT / "data_sources" / f"{name}.sha256").read_text().split()[0] == digest


# --------------------------------------------------- live mode (no network)
def test_parse_bluesky_url():
    assert parse_bluesky_url("https://bsky.app/profile/wario64.bsky.social/post/3lbws5uxfwk2w") == ("wario64.bsky.social", "3lbws5uxfwk2w")
    assert parse_bluesky_url("https://bsky.app/profile/nytimes.com") == ("nytimes.com", None)
    assert parse_bluesky_url("at://did:plc:abc/app.bsky.feed.post/xyz") == ("did:plc:abc", "xyz")
    with pytest.raises(ValueError):
        parse_bluesky_url("https://example.com/nope")


def test_moderate_post_with_fake_network(monkeypatch):
    """moderate_post(url) assembles a record from getProfile + getPosts + PLC log."""
    responses = {
        "getProfile": {"did": "did:plc:fake1", "handle": "kateiphang.bsky.social", "displayName": "Katie Phang",
                       "description": "Truth-Teller | Independent Journalist and Trial Lawyer", "createdAt": "2025-08-29T00:00:00Z"},
        "getPosts": {"posts": [{"uri": "at://did:plc:fake1/app.bsky.feed.post/3abc",
                                "record": {"text": "Trump's challenge is unlikely to succeed.", "createdAt": "2025-08-30T00:00:00Z"}}]},
        "log/audit": [{"operation": {"alsoKnownAs": ["at://old-name.bsky.social"]}},
                      {"operation": {"alsoKnownAs": ["at://kateiphang.bsky.social"]}}],
    }
    client = BlueskyPublicClient()

    def fake_get_json(url):
        client.requests_made += 1
        return next(v for k, v in responses.items() if k in url)

    monkeypatch.setattr(client, "_get_json", fake_get_json)
    labeler = PolicyProposalLabeler(client=client)
    assert labeler.moderate_post("https://bsky.app/profile/kateiphang.bsky.social/post/3abc") == ["possible-impersonation"]
    record = labeler.fetch_record("https://bsky.app/profile/kateiphang.bsky.social/post/3abc")
    assert record.handle_history == ["old-name.bsky.social"]
    assert client.requests_made == 4  # profile + PLC + post, then cached profile/PLC + post


# ------------------------------------------------------------- emission
def test_dry_run_emitter(tmp_path):
    emitter = DryRunEmitter(tmp_path / "events.jsonl")
    label_post(emitter, "at://did:plc:x/app.bsky.feed.post/1", "did:plc:x", ["possible-impersonation"], also_label_account=True)
    label_post(emitter, "at://did:plc:y/app.bsky.feed.post/2", "did:plc:y", [])   # nothing to emit
    events = [json.loads(line) for line in (tmp_path / "events.jsonl").read_text().splitlines()]
    assert emitter.events_emitted == 2
    assert [e["level"] for e in events] == ["post", "account"]


FRESH2_FROZEN_DECISIONS = "7701a599314705c5a1b804df06ff7915a451afc0282a18ae887ee31df6ca98dc"


def test_fresh2_decisions_match_the_frozen_run(rows):
    """The held-out fresh-2 decisions are exactly those of the single scoring run
    (results/fresh2_protocol.md)."""
    import hashlib
    decided = []
    labeler = PolicyProposalLabeler()
    for row in rows:
        if row["split"] == "fresh2":
            decision = labeler.decide(PostRecord.from_row(row))
            label = decision.labels[0] if decision.labels else "none"
            decided.append(f"{row['case_id']},{label},{int(decision.needs_human_review)}")
    assert hashlib.sha256("\n".join(sorted(decided)).encode()).hexdigest() == FRESH2_FROZEN_DECISIONS

