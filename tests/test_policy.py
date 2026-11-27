"""Policy-level tests: each one encodes a sentence of docs/POLICY.md.

Grouped as the policy is written: in-scope cases, out-of-scope exclusions,
the two informational labels, and the ablation presets.
Most inputs are real accounts from data.csv (case id in the comment).
"""
import pytest

from policy_proposal_labeler import (LABEL_DISCLOSED, LABEL_IMPERSONATION, LABEL_OFFICIAL_CLAIM,
                                     PolicyProposalLabeler, PostRecord)

NYT_DID = "did:plc:eclio37ymobqex2ncko63h4r"


# ---------------------------------------------------------------- in scope
@pytest.mark.parametrize("handle, display, bio, post", [
    ("nytimesusa.bsky.social", "The New York Times", "In-depth, independent reporting, now on Bluesky.", ""),   # R011
    ("kateiphang.bsky.social", "Katie Phang", "Truth-Teller | Independent Journalist and Trial Lawyer", ""),      # R161
    ("nintendona.bsky.social", "Nintendo of America", "Welcome to the official Nintendo profile for gaming news!", ""),  # R075
    ("cnn-live.bsky.social", "CNN | LIVE", "Asking the hard questions and bringing a unique perspective across the globe. This is CNN.", ""),  # R147
    ("metamaskwalet.bsky.social", "MetaMask Wallet", "", "Download MetaMask Wallet Official® Website https://sites.google.com/view/x"),  # R111
    ("wari064.bsky.social", "Wario64", "", "🎁 GIVEAWAY! DM me to claim"),   # S001 (handoff C001)
])
def test_lookalikes_are_labeled(decide, handle, display, bio, post):
    assert decide(handle, display, bio, post).labels == [LABEL_IMPERSONATION]


def test_impostor_using_victim_language_is_still_labeled(decide):
    # report language suppresses *post* cues, but profile resemblance still counts (S019)
    decision = decide("kateiphang2.bsky.social", "Katie Phang", post="PSA: beware of impostors! This is my ONLY account")
    assert decision.labels == [LABEL_IMPERSONATION]


def test_display_name_only_with_own_bio_goes_to_human_review(decide):
    decision = decide("jimmybeasts.bsky.social", "MrBeast", bio="dad, gamer, coffee")
    assert decision.labels == [] and decision.needs_human_review


def test_display_name_only_blank_profile_is_labeled(decide):
    # R092: exact name on an otherwise blank profile. The core risk score alone only
    # queues it for review; the blank_profile_clone cue lifts it to the gold label.
    assert decide("jimmybeasts.bsky.social", "MrBeast").labels == [LABEL_IMPERSONATION]
    core = PolicyProposalLabeler(preset="risk-score").decide(PostRecord(author_handle="jimmybeasts.bsky.social",
                                                               author_display_name="MrBeast"))
    assert core.labels == [] and core.needs_human_review


# ------------------------------------------------------------ out of scope
def test_authentic_account_by_did(decide):
    assert decide("nytimes.com", "The New York Times", did=NYT_DID).outcome == "authentic"


def test_authentic_even_if_handle_changes(decide):
    # DIDs are permanent; a renamed real account is still the real account
    assert decide("nyt-renamed.bsky.social", "The New York Times", did=NYT_DID).labels == []


def test_official_subdomain_is_authentic(decide):
    assert decide("legal.reuters.com", "Reuters Legal").outcome == "authentic"   # R037


def test_verified_accounts_never_labeled(decide):
    assert decide("postopinions.bsky.social", "Washington Post Opinions", verified="valid").labels == []


@pytest.mark.parametrize("handle, display, post, did", [
    ("wario64.bsky.social", "Wario64", "Another scam account to report for impersonation (wari064.bsky.social)",
     "did:plc:knj5sw5al3sukl6vhkpi7637"),                                                             # C001
    ("nyahalloshop.bsky.social", "NYAHALLO 🐈‍⬛", "PSA: fake giveaway accounts impersonating me. I would never DM you", ""),  # C002
    ("diamondguy.bsky.social", "Phil Rowat", "Angelina Jolie has a fake account here, wants me to switch to telegram", ""),  # C033
])
def test_victims_and_reporters_are_not_labeled(decide, handle, display, post, did):
    assert decide(handle, display, post=post, did=did).labels == []


@pytest.mark.parametrize("handle, display, bio", [
    ("bruceandy.bsky.social", "Andy Bruce (Reuters)", "Senior correspondent"),           # employee
    ("anniereuterskiold.bsky.social", "Annie Reuterskiöld", "Politikreporter på DN"),      # shared substring
    ("drkatiephang.bsky.social", "Dr. Katie Phang, DDS", "Family dentist. Not the journalist!"),  # shared name
    ("aoc-media.bsky.social", "AOC, un quotidien d'idées", "Quotidien en ligne"),          # acronym collision
    ("decodingfoxnews.bsky.social", "Decoding Fox News", "Deciphering misinformation on Fox"),  # commentary
    ("aleksey-ivanov.bsky.social", "Алексей Иванов", "Фотограф"),                         # non-Latin name
])
def test_legitimate_lookalike_names_not_labeled(decide, handle, display, bio):
    assert decide(handle, display, bio).labels == []


# ------------------------------------------------ informational labels
@pytest.mark.parametrize("handle, display, bio", [
    ("elonmusk-parody.bsky.social", "Elon Musk 🇺🇸 Parody", "I am the new king of the world"),   # C018
    ("nintendooamerica.bsky.social", "Nintendo of America [Twitter/X Parody]",
     "Welcome to the official Nintendo of America BlueSky account"),                            # C019: disclosure beats copied bio
    ("ap-news.bsky.social", "The Associated Press", "(Parody) All content posted is satirical"),  # R050
    ("nytimes.com.web.brid.gy", "The New York Times - Breaking News", ""),                     # bridge mirror
])
def test_disclosed_accounts_get_informational_label(decide, handle, display, bio):
    assert decide(handle, display, bio).labels == [LABEL_DISCLOSED]


def test_negated_disclosure_does_not_protect(decide):
    assert decide("nytimes-updates.bsky.social", "The New York Times",
                  "This is not a parody. Official NYT updates.").labels == [LABEL_IMPERSONATION]


@pytest.mark.parametrize("handle, display, bio, expected", [
    ("threadreaderapp.bsky.social", "Thread Reader App", "This is the official Thread Reader App account", [LABEL_OFFICIAL_CLAIM]),
    ("theromirain.bsky.social", "Romi Rain", "My Official 🦋", [LABEL_OFFICIAL_CLAIM]),
    ("cpjourney.net", "Club Penguin Journey", "This is the Official account of Club Penguin Journey", []),   # domain handle
    ("lnnlband.bsky.social", "LNNL Band Official Account", "official account for the [fictional and satirical] band", []),
    ("samwrites.bsky.social", "Sam", "officially tired of everything", []),
])
def test_unverified_official_claim(decide, handle, display, bio, expected):
    assert decide(handle, display, bio).labels == expected


def test_official_claim_suppressed_when_verified(decide):
    assert decide("michelmartinnpr.bsky.social", "Michel Martin, NPR", "This is my official account",
                  verified="valid").labels == []


# ------------------------------------------------------- ablation presets
def test_ablation_presets_behave_as_documented():
    parody = PostRecord(author_handle="elonmusk-parody.bsky.social", author_display_name="Elon Musk Parody")
    homoglyph = PostRecord(author_handle="wari064.bsky.social", author_display_name="Wari064")
    exact, lookalike, exclusions = (PolicyProposalLabeler(preset=p) for p in ("exact-name", "lookalike", "exclusions"))
    assert exact.moderate_record(homoglyph) == []                           # only sees exact names
    assert lookalike.moderate_record(homoglyph) == [LABEL_IMPERSONATION]    # adds lookalike matching
    assert lookalike.moderate_record(parody) == [LABEL_IMPERSONATION]       # ...and wrongly flags parody
    assert exclusions.moderate_record(parody) == [LABEL_DISCLOSED]          # the policy's exclusions fix it


def test_explain_lists_every_signal(decide):
    decision = decide("kateiphang.bsky.social", "Katie Phang", "Truth-Teller | Independent Journalist and Legal Analyst")
    text = decision.explain()
    for name in ("handle_typo", "display_exact", "bio_copy"):
        assert name in text
