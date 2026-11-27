"""Profile cues and extended cues. Every input is a real account from the fresh-1
set (case id in the comment); fresh-2 stays held out (see
tests/test_pipeline.py::test_fresh_held_out_floors)."""
import pytest

from policy_proposal_labeler import LABEL_DISCLOSED, LABEL_IMPERSONATION, PolicyProposalLabeler, PostRecord


def _run(preset, handle, display="", bio="", post=""):
    return PolicyProposalLabeler(preset=preset).decide(PostRecord(
        author_handle=handle, author_display_name=display, author_bio=bio, post_text=post))


# --------------------------------------------- profile cues: blank clones and crypto phishing
@pytest.mark.parametrize("handle, display", [
    ("markhamillinchat.bsky.social", "Mark Hamill"),      # F026
    ("officberniesanders.bsky.social", "Bernie Sanders"),  # F065
    ("binancex.bsky.social", "Binance"),                   # F085
])
def test_blank_profile_clones_labeled(decide, handle, display):
    assert decide(handle, display).labels == [LABEL_IMPERSONATION]


def test_blank_clone_needs_the_profile_cues():
    assert _run("risk-score", "markhamillinchat.bsky.social", "Mark Hamill").labels == []   # F026


@pytest.mark.parametrize("handle, display, bio", [
    ("ledgrlivwalet.bsky.social", "Ledger Live wallet",
     "Ledger Live is a powerful app for managing cryptocurrencies and NFTs"),                    # F157 double typo
    ("ledgrcmstart.bsky.social", "Ledger.com/start",
     "Get started with your Ledger hardware wallet at Ledger.com/start. Download"),             # F163 official URL as bait
])
def test_crypto_wallet_phishing_labeled(decide, handle, display, bio):
    assert decide(handle, display, bio).labels == [LABEL_IMPERSONATION]


# --------------------------------------------- extended cues: multilingual and informal disclosures
@pytest.mark.parametrize("handle, display, bio", [
    ("stephenkingbr.bsky.social", "Stephen King Brasil", "Perfil oficial do fã site stephenking.com.br"),  # F046
    ("markcubanforever.bsky.social", "mark cubans biggest fan", ""),                                   # F080
    ("pearlabcnews.bsky.social", "ABC NEWS pearl", "#ANMUN2025 (fake acct)"),                         # F133
    ("abcrmun25.bsky.social", "ABC News (RMUN 2025)", "Fictional reporting from Sydney Model UN conference RMUN 2025."),  # F137
])
def test_multilingual_and_informal_disclosures(decide, handle, display, bio):
    assert decide(handle, display, bio).labels == [LABEL_DISCLOSED]


def test_scam_overrides_a_fake_disclosure(decide):
    # a "fan page" that asks for crypto is not protected by the word "fan" (scam override)
    decision = decide("binance-fanpage.bsky.social", "Binance", "Binance fan page",
                      post="Send 0.1 BTC to claim your giveaway, DM me")
    assert decision.labels == [LABEL_IMPERSONATION]


def test_official_domain_must_match_whole_domain():
    # stephenking.com.br is not stephenking.com
    from signals import _cites_domain
    assert _cites_domain("visit stephenking.com today", "stephenking.com")
    assert not _cites_domain("fã site stephenking.com.br", "stephenking.com")


def test_bounded_edit_distance_matches_full_distance():
    import random
    from identity_text import damerau_levenshtein, within_edits
    rng = random.Random(7)
    for _ in range(5000):
        a = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 9)))
        b = "".join(rng.choice("abcd") for _ in range(rng.randint(0, 9)))
        for k in (1, 2):
            assert within_edits(a, b, k) == (damerau_levenshtein(a, b) <= k)


def test_default_is_the_full_labeler():
    config = PolicyProposalLabeler().config
    assert config.name == "full" and config.profile_cues and config.extended_cues
    assert config.impersonation_threshold == 0.50
