"""Unit tests for identity_text.py (Unicode normalisation and string tools)."""
import random

import pytest

from identity_text import (damerau_levenshtein, decode_punycode_labels, extract_domains, find_suspicious_invisibles,
                           handle_core, handle_is_under_domain, mixed_script_tokens, segment_into_words, similarity,
                           skeleton, skeleton_tokens, within_one_edit, word_tokens)

PDS = (".bsky.social",)
BRIDGES = (".brid.gy", ".xmirror.bot")


@pytest.mark.parametrize("lookalike, original", [
    ("wari064", "wario64"),                      # digit zero for o (real report, handoff C001)
    ("nintendoamerlca", "nintendoamerica"),      # l for i (real account)
    ("Тhe New York Тimes", "The New York Times"),  # Cyrillic Т
    ("ＣＮＮ", "CNN"),                             # fullwidth
    ("𝐍𝐏𝐑", "NPR"),                               # mathematical bold
    ("ΑΡ News", "AP News"),                      # Greek Alpha / Rho
    ("nytirnes", "nytimes"),                     # rn looks like m
    ("Katie​Phang", "Katie Phang"),         # zero-width space
    ("Ñintendo", "Nintendo"),                    # diacritics
])
def test_skeleton_collapses_lookalikes(lookalike, original):
    assert skeleton(lookalike) == skeleton(original)


@pytest.mark.parametrize("a, b", [("reuters", "rueters"), ("cnn", "can"), ("Katie Phang", "Katie Porter")])
def test_skeleton_keeps_different_names_apart(a, b):
    assert skeleton(a) != skeleton(b)


def test_invisibles_flagged_but_emoji_sequences_allowed():
    assert find_suspicious_invisibles("Katie​Phang") == ["U+200B"]
    assert find_suspicious_invisibles("­Bluesky Support­") == ["U+00AD", "U+00AD"]
    assert find_suspicious_invisibles("NYAHALLO 🐈‍⬛") == []          # ZWJ inside an emoji (real handoff name)
    wales = "Unofficial BBC Wales Bot 🏴\U000e0067\U000e0062\U000e0077\U000e006c\U000e0073\U000e007f"
    assert find_suspicious_invisibles(wales) == []                          # tag characters inside a flag (real account)
    assert find_suspicious_invisibles("Reuters\U000e0041") == ["U+E0041"]   # tag char smuggled after text


def test_mixed_script_only_flags_mixed_words():
    assert mixed_script_tokens("Тhe New York") == ["Тhe"]
    for name in ("Алексей Иванов", "Γιώργος Παπαδόπουλος", "محمد الأحمد", "王小明", "José Núñez"):
        assert mixed_script_tokens(name) == [], name


def test_punycode_decoding():
    encoded = "nytіmes.com".encode("idna").decode()  # Cyrillic і
    decoded, changed = decode_punycode_labels(encoded)
    assert changed and decoded == "nytіmes.com"
    assert decode_punycode_labels("nytimes.com") == ("nytimes.com", False)


@pytest.mark.parametrize("handle, core, kind", [
    ("wari064.bsky.social", "wari064", "pds"),
    ("nytimes-news.com", "nytimes-news", "domain"),
    ("theguardian.com.au.web.brid.gy", "theguardian.com.au.web", "bridge"),
    ("google.xmirror.bot", "google", "bridge"),
    ("bbc.co.uk", "bbc", "domain"),
])
def test_handle_core(handle, core, kind):
    assert handle_core(handle, PDS, BRIDGES) == (core, kind)


def test_handle_is_under_domain():
    assert handle_is_under_domain("legal.reuters.com", "reuters.com")
    assert handle_is_under_domain("reuters.com", "reuters.com")
    assert not handle_is_under_domain("fakereuters.com", "reuters.com")
    assert not handle_is_under_domain("reuters.com.newsdesk.xyz", "reuters.com")


def test_edit_distance_and_fast_check_agree():
    assert damerau_levenshtein("kateiphang", "katiephang") == 1  # transposition
    assert damerau_levenshtein("mrbeastt", "mrbeast") == 1
    rng = random.Random(0)
    for _ in range(5000):
        a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
        b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 6)))
        assert within_one_edit(a, b) == (damerau_levenshtein(a, b) <= 1)
    assert similarity("washingtonposts", "washingtonpost") > 0.9


def test_segment_into_generic_words():
    vocab = ["news", "official", "live", "usa", "wallet"]
    assert segment_into_words("newsusa", vocab) is not None
    assert segment_into_words("4705", vocab) == ("4705",)
    assert segment_into_words("walet", vocab) is not None      # one typo allowed for long words
    assert segment_into_words("ightwhale", vocab) is None       # 'npr' + 'ightwhale' is not npr + generic


def test_word_tokens_split_camel_case():
    assert word_tokens("NYTimesTipBot") == ["ny", "times", "tip", "bot"]
    assert skeleton_tokens("MrBeastFans")[-1] == "fans"


def test_extract_domains():
    found = dict(extract_domains("Download here https://sites.google.com/view/x or Reuterstoday.com"))
    assert "sites.google.com" in found and "reuterstoday.com" in found
