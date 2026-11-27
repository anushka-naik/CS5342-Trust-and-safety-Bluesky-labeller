"""Unicode-aware text helpers for comparing Bluesky identities.

Everything in this module is pure (no I/O, no network) and uses only the
Python standard library, so it can be unit-tested in isolation.

Key ideas
---------
* ``skeleton(text)`` maps a string to a canonical "visual skeleton": two
  strings that *look* alike on screen (``wari064`` / ``wario64``,
  ``Тhe New York Тimes`` with Cyrillic Т, ``ＣＮＮ``) get the same skeleton.
  This is a compact, hand-curated subset of Unicode TR39 confusables that
  covers the substitutions seen in our data plus the most common Cyrillic,
  Greek, small-cap and digit lookalikes.
* ``find_suspicious_invisibles`` flags zero-width / filler characters but
  ignores the *legitimate* uses inside emoji sequences (ZWJ in 🐈‍⬛, tag
  characters in the Welsh flag 🏴󠁧󠁢󠁷󠁬󠁳󠁿, variation selectors).
* ``mixed_script_tokens`` flags single words that mix Latin with Cyrillic or
  Greek letters (a classic homoglyph trick) while leaving names written
  entirely in one non-Latin script alone (fairness requirement).
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Tuple

# --------------------------------------------------------------------------
# Invisible / filler characters
# --------------------------------------------------------------------------
_INVISIBLE_RANGES: Tuple[Tuple[int, int], ...] = (
    (0x00AD, 0x00AD),  # soft hyphen
    (0x034F, 0x034F),  # combining grapheme joiner
    (0x061C, 0x061C),  # Arabic letter mark
    (0x115F, 0x1160),  # Hangul fillers
    (0x17B4, 0x17B5),  # Khmer inherent vowels (render empty)
    (0x180E, 0x180E),  # Mongolian vowel separator
    (0x200B, 0x200F),  # ZWSP, ZWNJ, ZWJ, LRM, RLM
    (0x202A, 0x202E),  # bidi embeddings / overrides
    (0x2060, 0x2064),  # word joiner, invisible operators
    (0x2066, 0x2069),  # bidi isolates
    (0x3164, 0x3164),  # Hangul filler
    (0xFEFF, 0xFEFF),  # zero-width no-break space
    (0xFFA0, 0xFFA0),  # half-width Hangul filler
    (0xE0000, 0xE007F),  # tag characters (legit only inside flag emoji)
)
_ZWJ = 0x200D
_BLACK_FLAG = 0x1F3F4
_VARIATION_SELECTORS = set(range(0xFE00, 0xFE10))


_INVISIBLE_SET = frozenset(cp for lo, hi in _INVISIBLE_RANGES for cp in range(lo, hi + 1))


def _is_invisible(cp: int) -> bool:
    return cp in _INVISIBLE_SET


def _is_emoji_like(ch: str) -> bool:
    """Rough emoji test: symbol categories plus the main emoji blocks."""
    cp = ord(ch)
    return (
        unicodedata.category(ch) in ("So", "Sk")
        or 0x1F000 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x1F3FB <= cp <= 0x1F3FF
        or cp in _VARIATION_SELECTORS
    )


def find_suspicious_invisibles(text: str) -> List[str]:
    """Return the code points (as ``U+XXXX``) of invisible characters that are
    *not* part of a legitimate emoji sequence.

    >>> find_suspicious_invisibles("NYAHALLO 🐈‍⬛")
    []
    >>> find_suspicious_invisibles("Katie​Phang")
    ['U+200B']
    """
    found: List[str] = []
    chars = list(text or "")
    in_flag_sequence = False
    for i, ch in enumerate(chars):
        cp = ord(ch)
        if cp == _BLACK_FLAG:
            in_flag_sequence = True
            continue
        if 0xE0000 <= cp <= 0xE007F and in_flag_sequence:
            if cp == 0xE007F:  # CANCEL TAG closes the flag
                in_flag_sequence = False
            continue
        in_flag_sequence = False
        if not _is_invisible(cp):
            continue
        if cp == _ZWJ:
            prev_ch = chars[i - 1] if i > 0 else ""
            next_ch = chars[i + 1] if i + 1 < len(chars) else ""
            if prev_ch and next_ch and _is_emoji_like(prev_ch) and _is_emoji_like(next_ch):
                continue
        found.append(f"U+{cp:04X}")
    return found


@lru_cache(maxsize=65536)
def strip_invisibles(text: str) -> str:
    """Remove every invisible/filler character (including legitimate emoji
    joiners): used only for *comparison*, never for display."""
    return "".join(ch for ch in (text or "") if not _is_invisible(ord(ch)))


# --------------------------------------------------------------------------
# Confusable characters -> canonical skeleton characters
# --------------------------------------------------------------------------
_CONFUSABLE_SOURCE = {
    # Cyrillic lower/upper
    "а": "a", "А": "a", "в": "b", "В": "b", "е": "e", "Е": "e", "ё": "e", "к": "k", "К": "k",
    "м": "m", "М": "m", "н": "h", "Н": "h", "о": "o", "О": "o", "р": "p", "Р": "p", "с": "c", "С": "c",
    "т": "t", "Т": "t", "у": "y", "У": "y", "х": "x", "Х": "x", "і": "i", "І": "i", "ј": "j", "Ј": "j",
    "ѕ": "s", "Ѕ": "s", "ԁ": "d", "һ": "h", "ԛ": "q", "ԝ": "w", "ӏ": "l", "Ӏ": "l", "ո": "n", "ս": "u",
    "ь": "b", "п": "n", "г": "r",
    # Greek
    "α": "a", "Α": "a", "β": "b", "Β": "b", "ε": "e", "Ε": "e", "ζ": "z", "Ζ": "z", "η": "n", "Η": "h",
    "ι": "i", "Ι": "i", "κ": "k", "Κ": "k", "μ": "u", "Μ": "m", "ν": "v", "Ν": "n", "ο": "o", "Ο": "o",
    "ρ": "p", "Ρ": "p", "τ": "t", "Τ": "t", "υ": "u", "Υ": "y", "χ": "x", "Χ": "x", "ω": "w",
    # Small capitals and IPA letters NFKC leaves alone
    "ᴀ": "a", "ʙ": "b", "ᴄ": "c", "ᴅ": "d", "ᴇ": "e", "ꜰ": "f", "ɢ": "g", "ʜ": "h", "ɪ": "i", "ᴊ": "j",
    "ᴋ": "k", "ʟ": "l", "ᴍ": "m", "ɴ": "n", "ᴏ": "o", "ᴘ": "p", "ʀ": "r", "ꜱ": "s", "ᴛ": "t", "ᴜ": "u",
    "ᴠ": "v", "ᴡ": "w", "ʏ": "y", "ᴢ": "z", "ı": "i", "ɑ": "a", "ɡ": "g", "ɩ": "i", "ℓ": "l",
    # Digits and ASCII symbols commonly used as letters
    "0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s", "|": "l", "!": "l",
    # i / l / I are visually interchangeable in many fonts: collapse them
    "i": "l",
}
_MULTI_CHAR_CONFUSABLES = (("rn", "m"), ("vv", "w"))


def _fold_char(ch: str) -> str:
    return _CONFUSABLE_SOURCE.get(ch, ch)


@lru_cache(maxsize=65536)
def basic_normalize(text: str) -> str:
    """NFKC + invisible stripping + casefold + diacritic removal.

    Does NOT apply confusable mapping, so it preserves the difference between
    ``wario64`` and ``wari064``. Used to tell "exact" from "lookalike".
    """
    text = unicodedata.normalize("NFKC", strip_invisibles(text or ""))
    text = text.casefold()
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


@lru_cache(maxsize=65536)
def skeleton(text: str) -> str:
    """Visual skeleton: lowercase ASCII-ish letters/digits only.

    >>> skeleton("wari064") == skeleton("wario64")
    True
    >>> skeleton("Тhe New York Тimes") == skeleton("The New York Times")
    True
    """
    text = basic_normalize(text)
    folded = "".join(_fold_char(ch) for ch in text)
    folded = basic_normalize(folded)  # fold again: mapped chars may decompose
    folded = "".join(ch for ch in folded if ch.isalnum())
    for src, dst in _MULTI_CHAR_CONFUSABLES:
        folded = folded.replace(src, dst)
    return folded


@lru_cache(maxsize=65536)
def _word_tokens_cached(text: str) -> Tuple[str, ...]:
    return tuple(_word_tokens_uncached(text))


def word_tokens(text: str) -> List[str]:
    """Split a display name into normalised word tokens, also splitting
    camelCase (``NYTimesTipBot`` -> ``ny times tip bot``)."""
    return list(_word_tokens_cached(text or ""))


def _word_tokens_uncached(text: str) -> List[str]:
    text = strip_invisibles(text or "")
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", text)
    text = basic_normalize(text)
    return [tok for tok in re.split(r"[^\w]+", text) if tok]


@lru_cache(maxsize=65536)
def _skeleton_tokens_cached(text: str) -> Tuple[str, ...]:
    return tuple(s for s in (skeleton(tok) for tok in word_tokens(text)) if s)


def skeleton_tokens(text: str) -> List[str]:
    """Like :func:`word_tokens` but each token is reduced to its skeleton."""
    return list(_skeleton_tokens_cached(text or ""))


# --------------------------------------------------------------------------
# Script analysis (homoglyph detection without penalising non-Latin names)
# --------------------------------------------------------------------------
def _script_of(ch: str) -> Optional[str]:
    if not ch.isalpha():
        return None
    try:
        name = unicodedata.name(ch)
    except ValueError:
        return None
    for script in ("LATIN", "CYRILLIC", "GREEK", "ARMENIAN", "CHEROKEE"):
        if name.startswith(script):
            return script
    return "OTHER"


def mixed_script_tokens(text: str) -> List[str]:
    """Return words that mix Latin letters with Cyrillic/Greek/Armenian/Cherokee
    letters inside the same token. Pure-Cyrillic or pure-Greek words are fine.

    >>> mixed_script_tokens("Тhe New York")   # Cyrillic Т + Latin he
    ['Тhe']
    >>> mixed_script_tokens("Алексей Иванов")
    []
    """
    suspicious = []
    for token in re.split(r"[\s\W_]+", unicodedata.normalize("NFKC", strip_invisibles(text or ""))):
        scripts = {s for s in (_script_of(ch) for ch in token) if s and s != "OTHER"}
        if "LATIN" in scripts and len(scripts) > 1:
            suspicious.append(token)
    return suspicious


# --------------------------------------------------------------------------
# Handles
# --------------------------------------------------------------------------
def decode_punycode_labels(handle: str) -> Tuple[str, bool]:
    """Decode any ``xn--`` labels of a handle. Returns (decoded, had_punycode)."""
    labels = (handle or "").lower().split(".")
    decoded, changed = [], False
    for label in labels:
        if label.startswith("xn--"):
            try:
                decoded.append(label[4:].encode("ascii").decode("punycode"))
                changed = True
                continue
            except (UnicodeError, ValueError):
                pass
        decoded.append(label)
    return ".".join(decoded), changed


def handle_core(handle: str, pds_suffixes: Iterable[str], bridge_suffixes: Iterable[str]) -> Tuple[str, str]:
    """Return ``(core, kind)`` for a handle.

    ``core`` is the user-chosen part: ``wari064`` for ``wari064.bsky.social``,
    ``nytimes-news`` for ``nytimes-news.com``, ``reuters.com`` for the trick
    handle ``reuters.com.bsky.social``. ``kind`` is ``pds`` (hosting-provider
    subdomain), ``bridge`` (Bridgy Fed / mirror bot) or ``domain`` (self-owned
    domain handle).
    """
    handle = (handle or "").lower().strip().lstrip("@")
    for suffix in bridge_suffixes:
        if handle.endswith(suffix):
            return handle[: -len(suffix)], "bridge"
    for suffix in pds_suffixes:
        if handle.endswith(suffix):
            return handle[: -len(suffix)], "pds"
    labels = handle.split(".")
    if len(labels) >= 2:
        # drop the TLD (and a second-level like .co.uk / .com.au)
        drop = 2 if len(labels) >= 3 and labels[-2] in ("co", "com", "org", "net", "ac", "gov") and len(labels[-1]) == 2 else 1
        return ".".join(labels[:-drop]), "domain"
    return handle, "domain"


def handle_is_under_domain(handle: str, domain: str) -> bool:
    """True if ``handle`` equals ``domain`` or is a subdomain of it."""
    handle, domain = (handle or "").lower(), (domain or "").lower()
    return bool(domain) and (handle == domain or handle.endswith("." + domain))


# --------------------------------------------------------------------------
# String distance
# --------------------------------------------------------------------------
def damerau_levenshtein(a: str, b: str) -> int:
    """Optimal-string-alignment distance (insert, delete, substitute,
    transpose adjacent). ``kateiphang`` vs ``katiephang`` == 1."""
    if a == b:
        return 0
    len_a, len_b = len(a), len(b)
    if not len_a:
        return len_b
    if not len_b:
        return len_a
    prev_prev = None
    prev = list(range(len_b + 1))
    for i in range(1, len_a + 1):
        cur = [i] + [0] * len_b
        for j in range(1, len_b + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if prev_prev is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                cur[j] = min(cur[j], prev_prev[j - 2] + 1)
        prev_prev, prev = prev, cur
    return prev[len_b]


def within_edits(a: str, b: str, k: int) -> bool:
    """``damerau_levenshtein(a, b) <= k`` with a length check, a character-count
    bound and an early-exit banded DP, so the distance-2 typo search stays cheap.
    Exact: it returns the same answer as computing the full distance."""
    if abs(len(a) - len(b)) > k:
        return False
    if a == b:
        return True
    # each edit changes the multiset of characters by at most 2
    counts: Dict[str, int] = {}
    for ch in a:
        counts[ch] = counts.get(ch, 0) + 1
    for ch in b:
        counts[ch] = counts.get(ch, 0) - 1
    if sum(abs(v) for v in counts.values()) > 2 * k:
        return False
    big = k + 1
    len_b = len(b)
    prev_prev = None
    prev = [j if j <= k else big for j in range(len_b + 1)]
    for i in range(1, len(a) + 1):
        cur = [big] * (len_b + 1)
        cur[0] = i if i <= k else big
        lo, hi = max(1, i - k), min(len_b, i + k)
        row_min = cur[0]
        for j in range(lo, hi + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            if prev_prev is not None and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                v = min(v, prev_prev[j - 2] + 1)
            cur[j] = v if v <= k else big
            if cur[j] < row_min:
                row_min = cur[j]
        if row_min > k:
            return False
        prev_prev, prev = prev, cur
    return prev[len_b] <= k


def within_one_edit(a: str, b: str) -> bool:
    """Linear-time test for ``damerau_levenshtein(a, b) <= 1`` (insertion,
    deletion, substitution or one adjacent transposition)."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        diffs = [i for i in range(la) if a[i] != b[i]]
        if len(diffs) == 1:
            return True
        return len(diffs) == 2 and diffs[1] == diffs[0] + 1 and a[diffs[0]] == b[diffs[1]] and a[diffs[1]] == b[diffs[0]]
    if la > lb:
        a, b, la, lb = b, a, lb, la
    i = 0
    while i < la and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def similarity(a: str, b: str) -> float:
    """1 - normalised edit distance, in [0, 1]."""
    if not a and not b:
        return 1.0
    return 1.0 - damerau_levenshtein(a, b) / max(len(a), len(b))


def segment_into_words(text: str, vocabulary: Iterable[str], fuzzy_min_len: int = 5) -> Optional[List[str]]:
    """Split ``text`` (already a skeleton) into vocabulary words and digit runs.

    Returns the list of pieces, or ``None`` if impossible. Words of length >=
    ``fuzzy_min_len`` may match with one typo (``walet`` ~ ``wallet``).
    Dynamic programming over prefixes; tiny inputs so O(n^2 * |V|) is fine.
    """
    return _segment_cached(text, tuple(vocabulary), fuzzy_min_len)


@lru_cache(maxsize=4096)
def _vocab_skeletons(vocabulary: Tuple[str, ...]) -> Tuple[str, ...]:
    return tuple(sorted({skeleton(v) for v in vocabulary if v}, key=len, reverse=True))


@lru_cache(maxsize=65536)
def _segment_cached(text: str, vocabulary: Tuple[str, ...], fuzzy_min_len: int) -> Optional[Tuple[str, ...]]:
    vocab = _vocab_skeletons(vocabulary)
    n = len(text)
    best: List[Optional[List[str]]] = [None] * (n + 1)
    best[0] = []
    for end in range(1, n + 1):
        for start in range(end):
            if best[start] is None:
                continue
            piece = text[start:end]
            ok = piece.isdigit()
            if not ok:
                for word in vocab:
                    if piece == word or (len(word) >= fuzzy_min_len and within_one_edit(piece, word)):
                        ok = True
                        break
            if ok:
                candidate = best[start] + [piece]
                if best[end] is None or len(candidate) < len(best[end]):
                    best[end] = candidate
    return tuple(best[n]) if best[n] is not None else None


_URL_RE = re.compile(r"(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})(/[^\s]*)?", re.IGNORECASE)


def extract_domains(text: str) -> List[Tuple[str, str]]:
    """Find ``(domain, path)`` pairs in free text (bios, posts)."""
    out = []
    for match in _URL_RE.finditer(text or ""):
        domain = match.group(1).lower()
        if "." in domain and not domain.replace(".", "").isdigit():
            out.append((domain, match.group(2) or ""))
    return out


def clear_caches() -> None:
    """Reset all memoisation caches (used by benchmarks for cold-start numbers)."""
    for fn in (strip_invisibles, basic_normalize, skeleton, _word_tokens_cached, _skeleton_tokens_cached,
               _vocab_skeletons, _segment_cached):
        fn.cache_clear()


def cache_entries() -> int:
    """Total number of memoised entries currently held."""
    return sum(fn.cache_info().currsize for fn in (strip_invisibles, basic_normalize, skeleton, _word_tokens_cached,
                                                     _skeleton_tokens_cached, _vocab_skeletons, _segment_cached))
