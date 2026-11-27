"""Individual detection signals used by the impersonation labeler.

Each public ``*_signal`` function looks at one aspect of an account and
returns a :class:`Signal` (or ``None``). Signals come in three kinds:

* ``resemblance``: the account looks like a protected identity
  (lookalike handle, copied display name, copied bio).
* ``deception``: the account adds cues that make deception more likely or
  more harmful (claims to be official, scam language, redirect links,
  invisible characters, mixed scripts, punycode, identity churn).
* ``context``: facts that change *which* label applies (disclosure of
  parody/fan/bot status, the post is a report about impersonation).

Weights come from :class:`policy_proposal_labeler.LabelerConfig`, so these
functions stay free of magic numbers and can be ablated one at a time.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Pattern, Sequence, Tuple

from identity_text import (within_edits, basic_normalize, decode_punycode_labels, extract_domains,
                           find_suspicious_invisibles, handle_core, mixed_script_tokens,
                           segment_into_words, similarity, skeleton, skeleton_tokens,
                           strip_invisibles, within_one_edit, damerau_levenshtein)
from reference_registry import ReferenceIdentity


@dataclass(frozen=True)
class Signal:
    """One piece of evidence behind a labeling decision."""

    name: str
    weight: float
    detail: str
    kind: str  # "resemblance" | "deception" | "context"

    def __str__(self) -> str:
        sign = f"+{self.weight:.2f}" if self.weight else " 0.00"
        return f"{sign}  {self.name:<24} {self.detail}"


# --------------------------------------------------------------------------
# Lexicon
# --------------------------------------------------------------------------
def _lexicon_text(text: str) -> str:
    """Normalisation used before regex matching: NFKC (folds 𝐏𝐚𝐫𝐨𝐝𝐲 and
    fullwidth letters), strip invisibles, casefold. Diacritics are kept so
    multilingual phrases (``não oficial``) still match."""
    return unicodedata.normalize("NFKC", strip_invisibles(text or "")).casefold()


class Lexicon:
    """Compiled phrase lists from ``config/lexicons.json``."""

    def __init__(self, raw: Dict[str, List[str]], profile_cues: bool = True, extended_cues: bool = True):
        """``profile_cues`` / ``extended_cues`` add the lists whose keys end in
        ``_profile`` / ``_extended`` (extended cues build on the profile cues)."""
        self.raw = raw
        self.profile_cues = profile = profile_cues or extended_cues
        self.extended_cues = extended = extended_cues
        self.patterns: Dict[str, List[Pattern[str]]] = {}
        for key in ("disclosure_patterns", "disclosure_negations", "official_claim_patterns",
                    "official_claim_exclusions", "display_claim_patterns", "scam_cue_patterns",
                    "report_context_patterns"):
            sources = list(raw.get(key, [])) + (list(raw.get(f"{key}_profile", [])) if profile else []) \
                + (list(raw.get(f"{key}_extended", [])) if extended else [])
            self.patterns[key] = [re.compile(_lexicon_text(p), re.IGNORECASE) for p in sources]
        self.fuzzy_disclosure_words: Tuple[str, ...] = tuple(raw.get("fuzzy_disclosure_words_profile", [])) if profile else ()
        generic = list(raw.get("generic_affixes", [])) + (list(raw.get("generic_affixes_profile", [])) if profile else []) \
            + (list(raw.get("generic_affixes_extended", [])) if extended else [])
        if extended:
            generic = [w for w in generic if w not in set(raw.get("generic_affixes_remove_extended", []))]
        self.generic_affixes: Tuple[str, ...] = tuple(generic)
        self.redirect_domains: Tuple[str, ...] = tuple(raw.get("redirect_domains", []))
        self.bridge_suffixes: Tuple[str, ...] = tuple(raw.get("bridge_handle_suffixes", []))
        self.pds_suffixes: Tuple[str, ...] = tuple(raw.get("pds_handle_suffixes", []))
        self.handle_disclosure_substrings: Tuple[str, ...] = tuple(raw.get("handle_disclosure_substrings", []))
        self.handle_disclosure_suffixes: Tuple[str, ...] = tuple(raw.get("handle_disclosure_suffixes", []))
        # Words that may surround a brand name without changing who it names
        # ("Elon Musk Parody", "MrBeastFans"): generic words + disclosure words.
        self.neutral_affixes: Tuple[str, ...] = self.generic_affixes + tuple(raw.get("disclosure_affixes", []))

    @classmethod
    def from_json(cls, path: Path | str, profile_cues: bool = True, extended_cues: bool = True) -> "Lexicon":
        with open(path, encoding="utf-8") as handle:
            return cls(json.load(handle), profile_cues=profile_cues, extended_cues=extended_cues)

    def first_match(self, key: str, text: str) -> Optional[str]:
        """Return the first phrase from list ``key`` found in ``text``."""
        normalised = _lexicon_text(text)
        stripped = basic_normalize(text)
        for pattern in self.patterns[key]:
            match = pattern.search(normalised) or pattern.search(stripped)
            if match:
                return match.group(0).strip()
        return None

    def all_matches(self, key: str, text: str) -> List[str]:
        normalised = _lexicon_text(text)
        found = []
        for pattern in self.patterns[key]:
            match = pattern.search(normalised)
            if match:
                found.append(match.group(0).strip())
        return found

    def remove_matches(self, key: str, text: str) -> str:
        normalised = _lexicon_text(text)
        for pattern in self.patterns[key]:
            normalised = pattern.sub(" ", normalised)
        return normalised


# --------------------------------------------------------------------------
# Resemblance signals
# --------------------------------------------------------------------------
def _affixes_ok(piece: str, vocabulary: Sequence[str]) -> bool:
    return piece == "" or segment_into_words(piece, vocabulary) is not None


def _token_windows(core_skel: str, token_skel: str, allow_typo: bool,
                   allow_typo2: bool = False) -> Iterable[Tuple[int, int, int]]:
    """Yield (start, end, distance) windows of ``core_skel`` that match the
    token exactly or (if ``allow_typo``) within one edit."""
    start = core_skel.find(token_skel)
    while start != -1:
        yield start, start + len(token_skel), 0
        start = core_skel.find(token_skel, start + 1)
    if allow_typo:
        for width in (len(token_skel) - 1, len(token_skel) + 1, len(token_skel)):
            for begin in range(0, max(0, len(core_skel) - width) + 1):
                window = core_skel[begin:begin + width]
                if window != token_skel and within_one_edit(window, token_skel):
                    yield begin, begin + width, 1
    if allow_typo2 and len(token_skel) >= 10:
        for width in range(len(token_skel) - 2, len(token_skel) + 3):
            for begin in range(0, max(0, len(core_skel) - width) + 1):
                window = core_skel[begin:begin + width]
                if window != token_skel and within_edits(window, token_skel, 2) \
                        and not within_one_edit(window, token_skel):
                    yield begin, begin + width, 2


def handle_resemblance_signal(handle: str, entity: ReferenceIdentity, lexicon: Lexicon,
                              weights: Dict[str, float], allow_lookalikes: bool = True) -> Optional[Signal]:
    """Does the handle copy one of the entity's handle stems?

    Match types, strongest first:
      * ``homoglyph``: equal after confusable folding but not before
        (``wari064`` ~ ``wario64``, ``nintendoamerlca``).
      * ``typo``: one edit away (``kateiphang``, ``mrbeastt``), stems >= 6 chars.
      * ``exact``: the stem itself (``nintendoamerica.bsky.social``).
      * ``brand_affix``: stem + generic words (``nytimes-news``, ``cnnbreaking``,
        ``blueskysupport4705``, ``officialnintendo``).
    """
    decoded, _ = decode_punycode_labels(handle)
    core, _kind = handle_core(decoded, lexicon.pds_suffixes, lexicon.bridge_suffixes)
    found = [s for s in (_handle_variant_resemblance(handle, v, entity, lexicon, weights, allow_lookalikes)
                         for v in _core_variants(core)) if s is not None]
    exact = [s for s in found if s.name in _EXACT_TYPES]
    pool = exact or found
    return max(pool, key=lambda s: s.weight) if pool else None


def _core_variants(core: str) -> List[str]:
    """The handle core as typed, plus a version without leading/trailing
    digit runs. Digits are confusable-folded inside a skeleton (4 -> a), which
    would otherwise hide ``blueskysupport4705`` = stem + serial number."""
    compact = re.sub(r"[^0-9a-z]", "", basic_normalize(core))
    variants = [core]
    trimmed = re.sub(r"^\d+|\d+$", "", re.sub(r"[-_.]?\d+$", "", compact))
    if trimmed and trimmed != compact:
        variants.append(trimmed)
    return variants


def _entity_domain_words(entity: ReferenceIdentity) -> Tuple[str, ...]:
    """Labels of the entity's own official domains (``substack`` for
    katiephang.substack.com): neutral around that entity's stem."""
    words = []
    for domain in entity.official_domains:
        for label in domain.split(".")[:-1]:
            if len(label) >= 3:
                words.append(label)
    return tuple(words)


def _handle_variant_resemblance(handle: str, core: str, entity: ReferenceIdentity, lexicon: Lexicon,
                                weights: Dict[str, float], allow_lookalikes: bool) -> Optional[Signal]:
    vocabulary = lexicon.neutral_affixes + (_entity_domain_words(entity) if lexicon.profile_cues else ())
    core_basic = re.sub(r"[^0-9a-z]", "", basic_normalize(core))
    core_skel = skeleton(core)
    candidates: List[Signal] = []
    for token in entity.handle_tokens:
        token_skel = skeleton(token)
        token_basic = re.sub(r"[^0-9a-z]", "", basic_normalize(token))
        if not token_skel:
            continue
        short = len(token_skel) < 5
        allow_typo = allow_lookalikes and len(token_skel) >= 6
        token_best: Optional[Signal] = None
        best_distance = 0
        for start, end, distance in _token_windows(core_skel, token_skel, allow_typo, allow_typo and lexicon.extended_cues):
            if distance and token_best is not None:
                break  # an exact occurrence already explains this stem; ignore fuzzier windows
            prefix, suffix = core_skel[:start], core_skel[end:]
            if short and prefix:  # short stems (cnn, bbc, npr) must lead the handle
                continue
            if not (_affixes_ok(prefix, vocabulary) and _affixes_ok(suffix, vocabulary)):
                continue
            has_affix = bool(prefix or suffix)
            if distance == 0 and token_basic and token_basic in core_basic:
                match_type = "brand_affix" if has_affix else "exact"
            elif distance == 0:
                if not allow_lookalikes:
                    continue
                match_type = "homoglyph"
            else:
                match_type = "typo"
            weight = weights[f"handle_{match_type}"] if distance < 2 else weights.get("handle_typo2", 0.35)
            if token_best is None or weight > token_best.weight:
                edits = " (2 edits)" if distance >= 2 else ""
                token_best = Signal(f"handle_{match_type}", weight,
                                    f"handle '{handle}' ~ stem '{token}' of {entity.entity_id}{edits}", "resemblance")
                best_distance = distance
        if token_best is not None:
            candidates.append((len(token_skel), token_best, best_distance))
    return _most_specific(candidates)


_EXACT_TYPES = ("handle_exact", "handle_brand_affix")


def _most_specific(candidates: List[Tuple]) -> Optional[Signal]:
    """Pick the explanation that covers the longest stem; on ties prefer an
    exact occurrence. ``nintendoamerica`` is the stem itself (not a typo of
    the shorter stem ``nintendona``), while ``nintendoamerlca`` is a homoglyph
    of the full stem rather than ``nintendo`` + a misspelt word."""
    if not candidates:
        return None
    # A two-edit match is the weakest evidence: it only wins when nothing closer fits.
    close = [c for c in candidates if len(c) < 3 or c[2] < 2]
    pool = close or candidates
    return max(pool, key=lambda c: (c[0], c[1].name in _EXACT_TYPES, c[1].weight))[1]


def _drop_leading_the(tokens: Sequence[str]) -> List[str]:
    tokens = list(tokens)
    return tokens[1:] if tokens and tokens[0] == "the" else tokens


def display_resemblance_signal(display_name: str, entity: ReferenceIdentity, lexicon: Lexicon,
                               weights: Dict[str, float], allow_lookalikes: bool = True) -> Optional[Signal]:
    """Does the display name present itself *as* the entity?

    * ``display_exact``: same name after normalisation (and, if lookalikes are
      allowed, after confusable folding).
    * ``display_brand_generic``: the name plus only generic words
      ("Reuters Today", "CNN | LIVE", "Nintendo of America Official").
    * ``display_near``: >= 0.85 similar to a long name ("Washington Posts").
    Affiliation patterns like "Andy Bruce (Reuters)" do NOT match because
    the extra tokens (a personal name) are not generic.
    """
    if not (display_name or "").strip():
        return None
    if lexicon.extended_cues:
        for domain in entity.official_domains:
            if domain and _cites_domain(display_name, domain):
                return Signal("display_brand_generic", weights["display_brand_generic"],
                              f"display '{display_name}' presents the official address {domain}", "resemblance")
        latin_only = _strip_nonlatin_blocks(display_name)
        if latin_only.strip() and latin_only != display_name:
            inner = display_resemblance_signal(latin_only, entity, lexicon, weights, allow_lookalikes)
            if inner is not None:
                return Signal(inner.name, inner.weight, inner.detail + " (other-script text ignored)", inner.kind)
    disp_tokens = _drop_leading_the(skeleton_tokens(display_name))
    disp_skel = "".join(disp_tokens)
    disp_basic = re.sub(r"\W", "", " ".join(_drop_leading_the(basic_normalize(display_name).split())))
    if not disp_skel:
        return None
    best: Optional[Signal] = None

    def consider(name: str, weight: float, detail: str) -> None:
        nonlocal best
        if best is None or weight > best.weight:
            best = Signal(name, weight, detail, "resemblance")

    for name, name_tokens in zip(entity.all_names, entity.name_token_lists):
        name_tokens = _drop_leading_the(name_tokens)
        name_skel = "".join(name_tokens)
        name_basic = re.sub(r"\W", "", " ".join(_drop_leading_the(basic_normalize(name).split())))
        if not name_skel:
            continue
        if disp_skel == name_skel:
            if disp_basic == name_basic and lexicon.profile_cues and _marks_added(display_name, name):
                consider("display_homoglyph", weights["display_homoglyph"],
                         f"display '{display_name}' is '{name}' with added accents/overlay marks")
            elif disp_basic == name_basic:
                consider("display_exact", weights["display_exact"], f"display '{display_name}' == '{name}'")
            elif allow_lookalikes:
                consider("display_homoglyph", weights["display_homoglyph"],
                         f"display '{display_name}' looks like '{name}' (confusable characters)")
            continue
        # brand + generic words, token-wise or concatenated (e.g. "NYTimesNews")
        n = len(name_tokens)
        for i in range(0, len(disp_tokens) - n + 1):
            if disp_tokens[i:i + n] == name_tokens:
                rest = disp_tokens[:i] + disp_tokens[i + n:]
                if rest and all(_affixes_ok(tok, lexicon.neutral_affixes) for tok in rest):
                    consider("display_brand_generic", weights["display_brand_generic"],
                             f"display '{display_name}' = '{name}' + generic words")
        if disp_skel != name_skel and name_skel in disp_skel and len(name_skel) >= 4:
            start = disp_skel.find(name_skel)
            if _affixes_ok(disp_skel[:start], lexicon.neutral_affixes) and _affixes_ok(disp_skel[start + len(name_skel):], lexicon.neutral_affixes):
                consider("display_brand_generic", weights["display_brand_generic"],
                         f"display '{display_name}' = '{name}' + generic words")
        if allow_lookalikes and len(name_skel) >= 8 and similarity(disp_skel, name_skel) >= 0.85:
            consider("display_near", weights["display_near"],
                     f"display '{display_name}' is {similarity(disp_skel, name_skel):.2f} similar to '{name}'")
    return best


_NONLATIN_BLOCK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af\u0600-\u06ff\u0900-\u097f\u0e00-\u0e7f]+")


def _strip_nonlatin_blocks(text: str) -> str:
    """Remove runs of CJK, kana, Hangul, Arabic, Devanagari or Thai (scripts with no
    Latin lookalikes) so '币安Binance华语' is read as 'Binance'. Cyrillic and Greek
    are kept, because they are the homoglyph scripts."""
    return _NONLATIN_BLOCK.sub(" ", text or "")


def _marks_added(display_name: str, name: str) -> bool:
    """True if the display name carries combining marks/accents that the real
    name does not have (``C̷N̷N̷``, ``Ñintendo of América``)."""
    def marks(text: str) -> int:
        return sum(1 for ch in unicodedata.normalize("NFKD", text or "") if unicodedata.combining(ch))
    return marks(display_name) > marks(name)


def mentions_entity(display_name: str, handle: str, entity: ReferenceIdentity, lexicon: Lexicon) -> bool:
    """Weaker test used only for the ``disclosed-unofficial`` label: does the
    account name the entity anywhere in its display name or handle stem?"""
    disp_tokens = skeleton_tokens(display_name)
    for name_tokens in entity.name_token_lists:
        name_tokens = _drop_leading_the(name_tokens)
        n = len(name_tokens)
        if n and any(disp_tokens[i:i + n] == list(name_tokens) for i in range(len(disp_tokens) - n + 1)):
            return True
    decoded, _ = decode_punycode_labels(handle)
    core, _ = handle_core(decoded, lexicon.pds_suffixes, lexicon.bridge_suffixes)
    core_skel = skeleton(core)
    disp_skel = "".join(disp_tokens)
    for token_skel in entity.handle_token_skeletons:
        if len(token_skel) >= 5 and (token_skel in core_skel or token_skel in disp_skel):
            return True
        if len(token_skel) < 5 and core_skel.startswith(token_skel):
            return True
    return False


def _word_ngrams(text: str, n: int) -> set:
    tokens = skeleton_tokens(text)
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def bio_copy_signal(bio: str, entity: ReferenceIdentity, weights: Dict[str, float], ngram: int = 4,
                    min_shared: int = 2, short_bios: bool = False) -> Optional[Signal]:
    """Bio shares >= ``min_shared`` word ``ngram``s with the entity's real bio.
    N-gram overlap tolerates truncation and small edits."""
    if not bio or not entity.canonical_bio:
        return None
    if short_bios:
        cand, real = set(skeleton_tokens(bio)), set(skeleton_tokens(entity.canonical_bio))
        if 0 < len(real) <= 6 and cand and any(len(t) >= 6 for t in cand & real):
            overlap = len(cand & real) / len(cand | real)
            if cand <= real or overlap >= 0.6:
                return Signal("bio_copy", weights["bio_copy"],
                              f"short bio matches {entity.entity_id}'s real bio ({overlap:.0%} word overlap)", "resemblance")
    shared = _word_ngrams(bio, ngram) & _word_ngrams(entity.canonical_bio, ngram)
    if len(shared) >= min_shared:
        return Signal("bio_copy", weights["bio_copy"],
                      f"bio shares {len(shared)} word {ngram}-grams with {entity.entity_id}'s real bio",
                      "resemblance")
    return None


# --------------------------------------------------------------------------
# Context: disclosure and report language
# --------------------------------------------------------------------------
def disclosure_signal(display_name: str, bio: str, handle: str, lexicon: Lexicon) -> Optional[Signal]:
    """Is the account clearly labelled parody / fan / unofficial / bot /
    mirror? Checks display name, bio and handle. Negated disclosures
    ("not a parody anymore") do not count."""
    decoded, _ = decode_punycode_labels(handle)
    core, kind = handle_core(decoded, lexicon.pds_suffixes, lexicon.bridge_suffixes)
    if kind == "bridge":
        return Signal("disclosure", 0.0, f"bridge/mirror handle '{handle}'", "context")
    camel_split = " ".join(_split_camel(display_name))
    for field_name, text in (("display name", display_name), ("display name", camel_split), ("bio", bio)):
        if not text:
            continue
        cleaned = lexicon.remove_matches("disclosure_negations", text)
        hit = lexicon.first_match("disclosure_patterns", cleaned)
        if hit:
            return Signal("disclosure", 0.0, f"'{hit}' in {field_name}", "context")
    if lexicon.fuzzy_disclosure_words:
        for field_name, text in (("display name", display_name), ("bio", bio)):
            cleaned = lexicon.remove_matches("disclosure_negations", text or "")
            for token in re.findall(r"[^\W\d_]+", basic_normalize(cleaned)):
                if len(token) >= 6 and any(token != w and within_one_edit(token, w) for w in lexicon.fuzzy_disclosure_words):
                    return Signal("disclosure", 0.0, f"'{token}' (misspelt disclosure) in {field_name}", "context")
    core_compact = re.sub(r"[^0-9a-z]", "", basic_normalize(core))
    for word in lexicon.handle_disclosure_substrings:
        if word in core_compact and not ("not" + word) in core_compact.replace("notofficial", ""):
            return Signal("disclosure", 0.0, f"'{word}' in handle", "context")
    for word in lexicon.handle_disclosure_suffixes:
        if core_compact.endswith(word) and len(core_compact) > len(word):
            return Signal("disclosure", 0.0, f"handle ends with '{word}'", "context")
    return None


def _split_camel(text: str) -> List[str]:
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text or "")
    return re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", text).split()


def report_context_signal(text: str, lexicon: Lexicon) -> Optional[Signal]:
    """Is the post *about* impersonation (a warning or report)? Victims who
    post "someone is impersonating me, DM me only here" must not have their
    own words counted against them."""
    hit = lexicon.first_match("report_context_patterns", text or "")
    if hit:
        return Signal("report_context", 0.0, f"post discusses impersonation ('{hit}')", "context")
    return None


# --------------------------------------------------------------------------
# Deception cues
# --------------------------------------------------------------------------
def official_claim_signal(texts: Dict[str, str], lexicon: Lexicon, weight: float) -> Optional[Signal]:
    """Claims of official / verified / 'the real' status, after removing
    'unofficial', 'not official', 'officially' and similar."""
    for field_name, text in texts.items():
        if not text:
            continue
        cleaned = lexicon.remove_matches("official_claim_exclusions", text)
        hit = lexicon.first_match("official_claim_patterns", cleaned)
        if not hit and field_name == "display name":
            # "Nintendo of America Official", "Official Taylor Swift": only in names,
            # because in posts "Official merch drop!" is not an identity claim.
            hit = lexicon.first_match("display_claim_patterns", cleaned)
        if hit:
            return Signal("official_claim", weight, f"'{hit}' in {field_name}", "deception")
    return None


def handle_claim_signal(handle: str, lexicon: Lexicon, weight: float) -> Optional[Signal]:
    core, _ = handle_core(handle, lexicon.pds_suffixes, lexicon.bridge_suffixes)
    compact = re.sub(r"[^0-9a-z]", "", basic_normalize(core))
    for word in ("official", "oficial", "verified", "real"):
        if word in compact and "unofficial" not in compact and "notreal" not in compact:
            return Signal("official_claim", weight, f"'{word}' in handle", "deception")
    return None


def scam_cue_signal(texts: Dict[str, str], lexicon: Lexicon, weight: float) -> Optional[Signal]:
    hits: List[str] = []
    for field_name, text in texts.items():
        for hit in lexicon.all_matches("scam_cue_patterns", text or ""):
            hits.append(f"'{hit}' in {field_name}")
    if hits:
        return Signal("scam_cue", weight, "; ".join(hits[:3]), "deception")
    return None


def suspicious_link_signal(texts: Dict[str, str], entity: Optional[ReferenceIdentity], lexicon: Lexicon,
                           weight_redirect: float, weight_lookalike: float) -> Optional[Signal]:
    """Links to URL shorteners / free hosting, or to a domain that contains
    the entity's name but is not one of its official domains
    (``reuterstoday.com``)."""
    best: Optional[Signal] = None
    for field_name, text in texts.items():
        for domain, _path in extract_domains(text):
            if entity is not None and not any(domain == d or domain.endswith("." + d) for d in entity.official_domains):
                domain_skel = skeleton(domain.rsplit(".", 1)[0])
                if any(len(tok) >= 4 and tok in domain_skel for tok in entity.handle_token_skeletons):
                    cand = Signal("lookalike_link", weight_lookalike,
                                  f"{field_name} links '{domain}', not an official {entity.entity_id} domain", "deception")
                    if best is None or cand.weight > best.weight:
                        best = cand
            if any(domain == r or domain.endswith("." + r) for r in lexicon.redirect_domains):
                cand = Signal("redirect_link", weight_redirect, f"{field_name} links via '{domain}'", "deception")
                if best is None or cand.weight > best.weight:
                    best = cand
    return best


def official_url_reference_signal(texts: Dict[str, str], entity: ReferenceIdentity, weight: float) -> Optional[Signal]:
    """A non-authentic lookalike that writes the entity's official address in its
    name or bio ('Ledger.com/start', 'Visit abcnews.go.com') borrows its authority."""
    for field_name, text in texts.items():
        for domain in entity.official_domains:
            if domain and _cites_domain(text, domain):
                return Signal("official_url_reference", weight, f"{field_name} cites {domain}", "deception")
    return None


def _cites_domain(text: str, domain: str) -> bool:
    """Whole-domain match: 'ledger.com/start' cites ledger.com, but
    'stephenking.com.br' does not cite stephenking.com."""
    pattern = r"(?<![a-z0-9.-])" + re.escape(domain.lower()) + r"(?![a-z0-9-]|\.[a-z])"
    return re.search(pattern, (text or "").lower()) is not None


def invisible_char_signal(display_name: str, handle: str, weight: float) -> Optional[Signal]:
    found = find_suspicious_invisibles(display_name) + find_suspicious_invisibles(handle)
    if found:
        return Signal("invisible_chars", weight, f"hidden characters {sorted(set(found))}", "deception")
    return None


def mixed_script_signal(display_name: str, handle: str, weight: float) -> Optional[Signal]:
    decoded, _ = decode_punycode_labels(handle)
    tokens = mixed_script_tokens(display_name) + mixed_script_tokens(decoded)
    if tokens:
        return Signal("mixed_script", weight, f"Latin mixed with Cyrillic/Greek in {tokens[:3]}", "deception")
    return None


def punycode_signal(handle: str, weight: float) -> Optional[Signal]:
    decoded, had_punycode = decode_punycode_labels(handle)
    if had_punycode:
        return Signal("punycode_handle", weight, f"'{handle}' decodes to '{decoded}'", "deception")
    return None


def identity_churn_signal(handle_history: Sequence[str], weight: float, min_changes: int = 2) -> Optional[Signal]:
    history = [h for h in handle_history if h]
    if len(history) >= min_changes:
        return Signal("identity_churn", weight, f"{len(history)} previous handles: {', '.join(history[:3])}", "deception")
    return None


def new_account_signal(age_days: Optional[float], weight: float, max_days: int = 30) -> Optional[Signal]:
    if age_days is not None and 0 <= age_days < max_days:
        return Signal("new_account", weight, f"account {age_days:.0f} days old at post time", "deception")
    return None
