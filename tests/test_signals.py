"""Unit tests for signals.py (each signal in isolation)."""
import pytest

from policy_proposal_labeler import DEFAULT_LEXICON, DEFAULT_REGISTRY, DEFAULT_WEIGHTS
from reference_registry import ReferenceRegistry
from signals import (Lexicon, bio_copy_signal, disclosure_signal, display_resemblance_signal,
                     handle_resemblance_signal, official_claim_signal, report_context_signal, scam_cue_signal,
                     suspicious_link_signal)

LEX = Lexicon.from_json(DEFAULT_LEXICON)
REG = ReferenceRegistry.from_csv(DEFAULT_REGISTRY)
W = DEFAULT_WEIGHTS


@pytest.mark.parametrize("handle, entity, expected", [
    ("wari064.bsky.social", "wario64", "handle_homoglyph"),
    ("nintendoamerlca.bsky.social", "nintendo_america", "handle_homoglyph"),
    ("kateiphang.bsky.social", "katiephang", "handle_typo"),
    ("mrbeastt.bsky.social", "mrbeast", "handle_typo"),
    ("nintendoamerica.bsky.social", "nintendo_america", "handle_exact"),
    ("nytimes-news.bsky.social", "nytimes", "handle_brand_affix"),
    ("cnnbreaking.bsky.social", "cnn", "handle_brand_affix"),
    ("blueskysupport4705.bsky.social", "bluesky_support", "handle_exact"),   # digit serial stripped
    ("officialnintendo.bsky.social", "nintendo_america", "handle_brand_affix"),
    ("metamaskwalet.bsky.social", "metamask", "handle_typo"),                # one edit from stem 'metamaskwallet'
])
def test_handle_resemblance_types(handle, entity, expected):
    signal = handle_resemblance_signal(handle, REG.get(entity), LEX, W)
    assert signal is not None and signal.name == expected


@pytest.mark.parametrize("handle, entity", [
    ("nprightwhale.bsky.social", "npr"),       # 'npr' + non-generic remainder
    ("cnnibal.bsky.social", "cnn"),
    ("anniereuterskiold.bsky.social", "reuters"),
    ("thankyouaoc.bsky.social", "aoc"),        # short stem must lead the handle
])
def test_handle_resemblance_rejects_substrings(handle, entity):
    assert handle_resemblance_signal(handle, REG.get(entity), LEX, W) is None


def test_lookalike_matching_can_be_disabled():
    assert handle_resemblance_signal("wari064.bsky.social", REG.get("wario64"), LEX, W, allow_lookalikes=False) is None


@pytest.mark.parametrize("display, entity, expected", [
    ("The New York Times", "nytimes", "display_exact"),
    ("NY Times", "nytimes", "display_exact"),
    ("Тhe Nеw York Тimes", "nytimes", "display_homoglyph"),
    ("Washington Post Today", "washingtonpost", "display_brand_generic"),
    ("CNN | LIVE", "cnn", "display_brand_generic"),
])
def test_display_resemblance_types(display, entity, expected):
    signal = display_resemblance_signal(display, REG.get(entity), LEX, W)
    assert signal is not None and signal.name == expected


def test_near_name_is_only_weak_evidence():
    # 'Washington Posts' (a real personal pun account, R029) must stay below
    # the impersonation threshold on its own
    signal = display_resemblance_signal("Washington Posts", REG.get("washingtonpost"), LEX, W)
    assert signal is not None and signal.weight <= 0.30


@pytest.mark.parametrize("display, entity", [
    ("Andy Bruce (Reuters)", "reuters"),        # employee affiliation pattern
    ("Max Foster CNN", "cnn"),
    ("Decoding Fox News", "foxnews"),           # commentary
    ("ELON MUSK FOR JAIL", "elonmusk"),         # criticism
])
def test_display_resemblance_ignores_affiliation_and_commentary(display, entity):
    assert display_resemblance_signal(display, REG.get(entity), LEX, W) is None


@pytest.mark.parametrize("display, bio, handle", [
    ("Elon Musk 🇺🇸 Parody", "", "elonmusk-parody.bsky.social"),
    ("Nintendo of America (Unofficial)", "", "x.bsky.social"),
    ("Worst of the New York Times", "Not affiliated with the New York Times", "nytimes.wtf"),
    ("BBC News 中文 非官方", "", "bbcchinese.nzcow.com"),           # Chinese 'unofficial'
    ("Cññ chile", "Cuenta parodia de noticias", "cnnchile.bsky.social"),  # Spanish
    ("𝖯𝖺𝗋𝗈𝖽𝗒 Elon Musk", "", "x.bsky.social"),                  # math sans letters
    ("Fox news updates", "", "parodyfoxnews.bsky.social"),          # handle only
    ("NYTimesTipBot", "", "nytimestipbot.bsky.social"),             # camelCase bot
    ("The New York Times - Breaking News", "", "nytimes.com.web.brid.gy"),  # bridge
])
def test_disclosure_detected(display, bio, handle):
    assert disclosure_signal(display, bio, handle, LEX) is not None


@pytest.mark.parametrize("display, bio, handle", [
    ("Metamask Wallet Bro", "Im not a parody anymore", "metamaskbro.bsky.social"),
    ("The New York Times", "This is not a parody. Official NYT updates.", "nytimes-updates.bsky.social"),
    ("MrBeast", "Not a fan account. Official.", "mrbeast-hq.bsky.social"),
    ("The New York Times", "", "nytimesusa.bsky.social"),
])
def test_disclosure_negations_and_absence(display, bio, handle):
    assert disclosure_signal(display, bio, handle, LEX) is None


@pytest.mark.parametrize("text, claims", [
    ("This is the official Thread Reader App account", True),
    ("My Official 🦋", True),
    ("Página oficial do MrBeast", True),          # Portuguese
    ("山田商店の公式アカウントです", True),          # Japanese
    ("Welcome to the unofficial Nintendo account", False),
    ("officially out of the Twitter cesspool", False),   # real handoff post C040
    ("Not an official Fox account or affiliate", False),
    ("Official merch drop tomorrow!", False),
    ("Please follow the official Reuters account", False),
])
def test_official_claim(text, claims):
    assert (official_claim_signal({"bio": text}, LEX, 0.15) is not None) == claims


def test_display_only_claim_patterns():
    assert official_claim_signal({"display name": "Nintendo of America Official"}, LEX, 0.15) is not None
    assert official_claim_signal({"post": "Official merch drop tomorrow!"}, LEX, 0.15) is None


@pytest.mark.parametrize("post", [
    "Another scam account to report for impersonation (wari064.bsky.social)",
    "PSA: There's a couple of fake giveaway accounts impersonating me",
    "just letting y'all know please report and block this account, this is not me",
])
def test_report_context(post):
    assert report_context_signal(post, LEX) is not None


def test_scam_cues_and_links():
    assert scam_cue_signal({"post": "DM me your CashApp for the giveaway"}, LEX, 0.2) is not None
    assert scam_cue_signal({"post": "New episode of the podcast is out"}, LEX, 0.2) is None
    link = suspicious_link_signal({"bio": "news at Reuterstoday.com"}, REG.get("reuters"), LEX, 0.1, 0.15)
    assert link is not None and link.name == "lookalike_link"
    assert suspicious_link_signal({"bio": "see reuters.com/world"}, REG.get("reuters"), LEX, 0.1, 0.15) is None
    redirect = suspicious_link_signal({"post": "download https://sites.google.com/view/metamask"}, REG.get("metamask"), LEX, 0.1, 0.15)
    assert redirect is not None


def test_bio_copy_tolerates_truncation_and_edits():
    entity = REG.get("cnn")
    copied = "Asking the hard questions and bringing a unique perspective across the globe. This is CNN."
    assert bio_copy_signal(copied, entity, W) is not None              # real cnn-live.bsky.social bio
    assert bio_copy_signal("Asking the hard questions about cheese", entity, W) is None
