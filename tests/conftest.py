"""Shared fixtures. Makes the project root importable and provides one
labeler instance per test session (loading the registry is cheap, but this
keeps the tests fast and consistent)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from policy_proposal_labeler import PolicyProposalLabeler, PostRecord  # noqa: E402


@pytest.fixture(scope="session")
def labeler():
    return PolicyProposalLabeler()


@pytest.fixture
def decide(labeler):
    """decide(handle, display="", bio="", post="", did="", verified="", history=()) -> Decision"""
    def _decide(handle, display="", bio="", post="", did="", verified="", history=()):
        return labeler.decide(PostRecord(author_handle=handle, author_display_name=display, author_bio=bio,
                                         post_text=post, author_did=did, bsky_verified=verified,
                                         handle_history=list(history)))
    return _decide
