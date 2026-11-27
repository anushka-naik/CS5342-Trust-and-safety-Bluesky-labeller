"""Live mode against REAL Bluesky API responses, replayed from a fixture.

``moderate_post(url)`` is the starter-code entry point. These tests run it end
to end (URL parsing -> getProfile -> PLC audit log -> getPosts -> decision)
on responses captured from the public API on 2026-11-26, so they check that
the client reads Bluesky's actual response format. To run truly live on a
machine with internet access:

    python policy_proposal_labeler.py --url https://bsky.app/profile/kateiphang.bsky.social/post/3lxnkxsagdk2x --explain
"""
import json
from pathlib import Path

import pytest

from bluesky_client import BlueskyPublicClient
from policy_proposal_labeler import PolicyProposalLabeler

FIXTURE = json.loads((Path(__file__).parent / "fixtures" / "live_api_replay.json").read_text(encoding="utf-8"))["responses"]


@pytest.fixture
def replay_labeler(monkeypatch):
    client = BlueskyPublicClient()
    requested = []

    def fake_get_json(url):
        requested.append(url)
        client.requests_made += 1
        for key, body in FIXTURE.items():
            if url.endswith(key):
                return body
        raise RuntimeError(f"no recorded response for {url}")

    monkeypatch.setattr(client, "_get_json", fake_get_json)
    return PolicyProposalLabeler(client=client), client, requested


def test_real_impostor_post_is_labeled(replay_labeler):
    labeler, client, requested = replay_labeler
    url = "https://bsky.app/profile/kateiphang.bsky.social/post/3lxnkxsagdk2x"
    assert labeler.moderate_post(url) == ["possible-impersonation"]
    assert client.requests_made == 3  # profile, PLC audit log, post
    record = labeler.fetch_record(url)  # profile and history now cached
    assert record.post_text.startswith("Trump's challenge")
    assert record.handle_history == []  # never changed handle
    assert record.account_age_days() is not None and record.account_age_days() < 2


def test_real_verified_account_is_not_labeled(replay_labeler):
    labeler, _client, _ = replay_labeler
    record = labeler.fetch_record("https://bsky.app/profile/nytimes.com")
    assert record.bsky_verified == "valid"
    assert labeler.decide(record).outcome == "authentic"
