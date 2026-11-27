#!/usr/bin/env python3
"""Deceptive-impersonation labeler for Bluesky (CS 5342 Assignment 3, Group 5).

Policy (see docs/POLICY.md for the full text and examples)
----------------------------------------------------------
An account is in scope when it (1) reproduces identity cues of a protected
person or organisation in our reference registry, (2) a reasonable user
could be misled about who operates it, and (3) it does not clearly disclose
that it is unofficial. Parody, fan, commentary, bot/mirror accounts that
disclose, people who merely share a name, employees stating their employer,
and victims *reporting* impersonation are out of scope.

The labeler judges the post's **author account** (with the post as extra
context) and returns at most one of three hedged labels:

``possible-impersonation``
    Lookalike of a protected identity + enough deception evidence, no
    disclosure, not the authentic or a Bluesky-verified account.
``disclosed-unofficial``
    Mentions/mimics a protected identity but discloses parody, fan, bot,
    mirror or unofficial status. Informational badge: it surfaces a
    disclosure that is often hidden in a truncated bio.
``unverified-official-claim``
    Claims "official" status but is not a protected identity, has no
    domain handle and no Bluesky verification. Informational only.

Usage
-----
Offline, one account (no network)::

    python policy_proposal_labeler.py --handle nytimes-news.bsky.social \
        --display-name "NY Times" --explain

Live, one post URL (public API, read only)::

    python policy_proposal_labeler.py --url https://bsky.app/profile/<handle>/post/<rkey> --explain

Programmatic::

    labeler = PolicyProposalLabeler()
    labeler.moderate_record(PostRecord(author_handle=..., ...))  # -> List[str]
    labeler.moderate_post(url)                                    # -> List[str] (live)
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from identity_text import handle_core, decode_punycode_labels
from reference_registry import ReferenceIdentity, ReferenceRegistry
from signals import (Lexicon, Signal, bio_copy_signal, disclosure_signal, display_resemblance_signal,
                     handle_claim_signal, handle_resemblance_signal, identity_churn_signal,
                     invisible_char_signal, mentions_entity, mixed_script_signal, new_account_signal,
                     official_claim_signal, official_url_reference_signal, punycode_signal, report_context_signal, scam_cue_signal,
                     suspicious_link_signal)

ROOT = Path(__file__).resolve().parent
DEFAULT_REGISTRY = ROOT / "config" / "reference_identities.csv"
DEFAULT_LEXICON = ROOT / "config" / "lexicons.json"

LABEL_IMPERSONATION = "possible-impersonation"
LABEL_DISCLOSED = "disclosed-unofficial"
LABEL_OFFICIAL_CLAIM = "unverified-official-claim"
ALL_LABELS = (LABEL_IMPERSONATION, LABEL_DISCLOSED, LABEL_OFFICIAL_CLAIM)


# ==========================================================================
# Configuration and ablation presets (the presets are used by evaluate.py)
# ==========================================================================
DEFAULT_WEIGHTS: Dict[str, float] = {
    # resemblance (how much the account looks like a protected identity)
    "handle_homoglyph": 0.45,
    "handle_typo": 0.40,
    "handle_exact": 0.35,
    "handle_brand_affix": 0.30,
    "display_exact": 0.40,
    "display_homoglyph": 0.45,
    "display_brand_generic": 0.30,
    "display_near": 0.25,
    "bio_copy": 0.25,
    # deception cues (how likely / harmful the deception is)
    "official_claim": 0.15,
    "scam_cue": 0.20,
    "lookalike_link": 0.15,
    "redirect_link": 0.10,
    "invisible_chars": 0.15,
    "mixed_script": 0.15,
    "punycode_handle": 0.15,
    "identity_churn": 0.10,
    "new_account": 0.05,
    # profile cues
    "blank_profile_clone": 0.15,
    "platform_staff_squat": 0.20,
    # extended cues
    "handle_typo2": 0.35,
    "official_url_reference": 0.10,
}


@dataclass(frozen=True)
class LabelerConfig:
    """All tunable knobs. The defaults are the deployed labeler; ``ABLATION_PRESETS``
    below switch components off to measure what each one contributes."""

    name: str = "full"
    weights: Dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))
    # minimum resemblance before any identity label is considered
    min_resemblance: float = 0.30
    # total risk (resemblance + deception cues) needed for possible-impersonation
    impersonation_threshold: float = 0.50
    # risk in [review_floor, threshold) is queued for human review (not labeled)
    review_floor: float = 0.40
    # components
    exact_name_only: bool = False       # baseline: only an exact display-name copy counts
    lookalike_matching: bool = True     # homoglyph / typo / near-name matching
    use_exclusions: bool = True         # authentic DID/domain, verification, disclosure, report context
    use_deception_cues: bool = True     # official claims, scam cues, links, unicode tricks
    use_bio_copy: bool = True
    emit_secondary_labels: bool = True  # disclosed-unofficial / unverified-official-claim
    # profile cues: blank-profile clones, numbered staff-handle squats, a scam overriding a
    # token disclosure, official-domain words in handles, overlay marks, misspelt and CJK
    # disclosures, wider generic vocabulary
    profile_cues: bool = True
    # extended cues: multilingual and informal disclosures, two-edit typos on long stems,
    # short-bio copies, official URLs used as bait, non-Latin text around a Latin name,
    # regional edition codes
    extended_cues: bool = True


_CORE_ONLY = dict(profile_cues=False, extended_cues=False, impersonation_threshold=0.55)

# Each preset adds one component to the one before it; "full" is the deployed labeler.
# Thresholds are the ones chosen on development data for each component set.
ABLATION_PRESETS: Dict[str, LabelerConfig] = {
    # baseline: exact display-name copy of a protected identity, nothing else
    "exact-name": LabelerConfig(name="exact-name", exact_name_only=True, lookalike_matching=False,
                                use_exclusions=False, use_deception_cues=False, use_bio_copy=False,
                                emit_secondary_labels=False, **{**_CORE_ONLY, "impersonation_threshold": 0.30}),
    # + lookalike handle/name matching (confusables, typos, brand + generic words)
    "lookalike": LabelerConfig(name="lookalike", use_exclusions=False, use_deception_cues=False, use_bio_copy=False,
                               emit_secondary_labels=False, **{**_CORE_ONLY, "impersonation_threshold": 0.30}),
    # + the policy's exclusions (authentic / verified / domain accounts, disclosure as its own
    #   label, victims' reports, unverified-official-claim)
    "exclusions": LabelerConfig(name="exclusions", use_deception_cues=False, use_bio_copy=False,
                                **{**_CORE_ONLY, "impersonation_threshold": 0.30}),
    # + weighted risk score: bio copy and core deception cues
    "risk-score": LabelerConfig(name="risk-score", **_CORE_ONLY),
    # + profile cues
    "profile-cues": LabelerConfig(name="profile-cues", extended_cues=False, impersonation_threshold=0.55),
    # + extended cues = the deployed labeler
    "full": LabelerConfig(),
}
DEFAULT_PRESET = "full"


# ==========================================================================
# Input / output records
# ==========================================================================
@dataclass
class PostRecord:
    """Everything the labeler needs about one post and its author.

    Only ``author_handle`` is required; missing fields just mean the related
    signals cannot fire.
    """

    author_handle: str
    author_did: str = ""
    author_display_name: str = ""
    author_bio: str = ""
    post_text: str = ""
    post_uri: str = ""
    bsky_verified: str = ""            # "valid" if Bluesky/trusted-verifier verified, else "none"/"unknown"
    account_created_at: str = ""       # ISO timestamp
    post_created_at: str = ""          # ISO timestamp
    handle_history: Sequence[str] = ()  # previous handles (from the PLC audit log)
    case_id: str = ""

    @classmethod
    def from_row(cls, row: Dict[str, str]) -> "PostRecord":
        """Build from a ``data.csv`` row (see README for the schema)."""
        history = [h for h in (row.get("handle_history") or "").split("|") if h.strip()]
        return cls(
            author_handle=(row.get("author_handle") or "").strip(),
            author_did=(row.get("author_did") or "").strip(),
            author_display_name=row.get("author_display_name") or "",
            author_bio=row.get("author_bio") or "",
            post_text=row.get("post_text") or "",
            post_uri=row.get("post_uri") or row.get("url") or "",
            bsky_verified=(row.get("bsky_verified") or "").strip().lower(),
            account_created_at=row.get("account_created_at") or "",
            post_created_at=row.get("post_created_at") or "",
            handle_history=history,
            case_id=row.get("case_id") or "",
        )

    def account_age_days(self) -> Optional[float]:
        try:
            created = datetime.fromisoformat(self.account_created_at.replace("Z", "+00:00"))
            posted = datetime.fromisoformat(self.post_created_at.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            return None
        return (posted - created).total_seconds() / 86400.0


@dataclass
class Decision:
    """The labeler's verdict plus the evidence trail behind it."""

    labels: List[str]
    outcome: str                      # authentic | verified | impersonation | disclosed | official_claim | review | no_match
    risk_score: float = 0.0
    resemblance_score: float = 0.0
    matched_entity: Optional[str] = None
    signals: List[Signal] = field(default_factory=list)
    needs_human_review: bool = False

    def explain(self) -> str:
        lines = [f"labels: {self.labels or '[]'}   outcome: {self.outcome}   "
                 f"risk={self.risk_score:.2f} resemblance={self.resemblance_score:.2f}"
                 + (f"   entity={self.matched_entity}" if self.matched_entity else "")
                 + ("   [human review queue]" if self.needs_human_review else "")]
        lines += [f"    {signal}" for signal in self.signals]
        return "\n".join(lines)


# ==========================================================================
# The labeler
# ==========================================================================
class PolicyProposalLabeler:
    """Labels Bluesky posts whose authors may be impersonating a protected identity."""

    def __init__(self, registry_path: Path | str = DEFAULT_REGISTRY, lexicon_path: Path | str = DEFAULT_LEXICON,
                 config: Optional[LabelerConfig] = None, preset: Optional[str] = None, client=None):
        if config is None:
            config = ABLATION_PRESETS[preset or DEFAULT_PRESET]
        self.config = config
        self.registry = ReferenceRegistry.from_csv(registry_path)
        self.lexicon = Lexicon.from_json(lexicon_path, profile_cues=config.profile_cues,
                                         extended_cues=config.extended_cues)
        self._client = client  # BlueskyPublicClient, created lazily for live mode

    # ----------------------------------------------------------------- API
    def moderate_post(self, url: str) -> List[str]:
        """Starter-code compatible entry point: fetch a post by URL from the
        public Bluesky API and return the labels to emit (``[]`` if none)."""
        return self.decide(self.fetch_record(url)).labels

    def moderate_record(self, record: PostRecord) -> List[str]:
        """Offline entry point: label an already-collected record."""
        return self.decide(record).labels

    def fetch_record(self, url: str) -> PostRecord:
        if self._client is None:
            from bluesky_client import BlueskyPublicClient
            self._client = BlueskyPublicClient()
        return self._client.fetch_post_record(url)

    # ------------------------------------------------------------- decision
    def decide(self, record: PostRecord) -> Decision:
        """Apply the policy to one record. Pure function of record + config."""
        cfg, weights = self.config, self.config.weights
        context: List[Signal] = []

        # Step 1: authenticity (exclusion). The real account and official
        # sub-accounts on verified domains never get identity labels.
        if cfg.use_exclusions:
            authentic = self.registry.authentic_entity(record.author_did, record.author_handle)
            if authentic is not None:
                return Decision([], "authentic", matched_entity=authentic.entity_id,
                                signals=[Signal("authentic_account", 0.0, f"DID/domain belongs to {authentic.entity_id}", "context")])
            if record.bsky_verified == "valid":
                return Decision([], "verified", signals=[Signal("bluesky_verified", 0.0,
                                "account carries a valid Bluesky / trusted-verifier badge", "context")])

        # Step 2: resemblance to each protected identity; keep the best.
        entity, resemblance_signals = self._best_resemblance(record)
        resemblance = sum(s.weight for s in resemblance_signals)

        # Step 3: context signals (disclosure, report language).
        disclosure = disclosure_signal(record.author_display_name, record.author_bio, record.author_handle, self.lexicon) \
            if cfg.use_exclusions else None
        report = report_context_signal(record.post_text, self.lexicon) if cfg.use_exclusions else None
        context += [s for s in (disclosure, report) if s]

        # Step 4: deception cues.
        cues = self._deception_cues(record, entity, post_is_report=report is not None) if cfg.use_deception_cues else []
        if cfg.profile_cues and entity is not None:
            cues += self._profile_cues(record, entity, resemblance_signals)
        risk = resemblance + sum(s.weight for s in cues)
        all_signals = resemblance_signals + cues + context
        entity_id = entity.entity_id if entity else None

        # A disclosure does not excuse fraud: a strong lookalike that also runs a scam
        # script ("parody" bio + "DM us your recovery code") is treated as undisclosed.
        if (cfg.profile_cues and disclosure is not None and entity is not None
                and resemblance >= 0.6 and any(c.name == "scam_cue" for c in cues)):
            all_signals.append(Signal("disclosure_overridden", 0.0,
                                      "disclosure ignored: strong lookalike running scam content", "context"))
            disclosure = None

        # Step 5: label selection.
        mentions = entity is not None or self._any_mention(record) is not None
        if disclosure is not None and cfg.emit_secondary_labels and (resemblance >= cfg.min_resemblance or mentions):
            mention_entity = entity_id or self._any_mention(record)
            return Decision([LABEL_DISCLOSED], "disclosed", risk, resemblance, mention_entity, all_signals)

        if entity is not None and resemblance >= cfg.min_resemblance and disclosure is None:
            if risk >= cfg.impersonation_threshold:
                return Decision([LABEL_IMPERSONATION], "impersonation", risk, resemblance, entity_id, all_signals)
            if risk >= cfg.review_floor:
                return Decision([], "review", risk, resemblance, entity_id, all_signals, needs_human_review=True)

        if cfg.emit_secondary_labels and not mentions and disclosure is None:
            claim = self._official_claim(record, post_is_report=report is not None)
            if claim is not None and not self._has_own_domain_handle(record.author_handle):
                extra = [] if any(x.name == "official_claim" for x in all_signals) else [claim]
                return Decision([LABEL_OFFICIAL_CLAIM], "official_claim", claim.weight, 0.0, None,
                                all_signals + extra)

        return Decision([], "no_match" if entity is None else "below_threshold", risk, resemblance, entity_id, all_signals)

    # -------------------------------------------------------------- helpers
    def _best_resemblance(self, record: PostRecord):
        """Return (entity, signals) for the entity the account most resembles."""
        cfg, weights = self.config, self.config.weights
        best_entity: Optional[ReferenceIdentity] = None
        best_signals: List[Signal] = []
        best_score = 0.0
        for entity in self.registry:
            signals: List[Signal] = []
            display = display_resemblance_signal(record.author_display_name, entity, self.lexicon, weights,
                                                 allow_lookalikes=cfg.lookalike_matching)
            if cfg.exact_name_only:
                # baseline: only an exact display-name match counts
                signals = [display] if display is not None and display.name == "display_exact" else []
            else:
                handle = handle_resemblance_signal(record.author_handle, entity, self.lexicon, weights,
                                                   allow_lookalikes=cfg.lookalike_matching)
                signals = [s for s in (handle, display) if s]
                if signals and cfg.use_bio_copy:
                    bio = bio_copy_signal(record.author_bio, entity, weights, short_bios=cfg.extended_cues)
                    if bio:
                        signals.append(bio)
            score = sum(s.weight for s in signals)
            if score > best_score:
                best_entity, best_signals, best_score = entity, signals, score
        return best_entity, best_signals

    def _profile_cues(self, record: PostRecord, entity: ReferenceIdentity,
                      resemblance_signals: List[Signal]) -> List[Signal]:
        """Cues from the shape of the profile rather than its text."""
        weights, cues = self.config.weights, []
        names = {s.name for s in resemblance_signals}
        blank = not (record.author_bio or "").strip()
        if blank and names & {"display_exact", "display_homoglyph"}:
            # Namesakes and fans describe themselves; clones of a famous name usually don't.
            cues.append(Signal("blank_profile_clone", weights["blank_profile_clone"],
                               f"copies {entity.entity_id}'s name with an empty bio", "deception"))
        if self.config.extended_cues:
            ref = official_url_reference_signal({"display name": record.author_display_name, "bio": record.author_bio,
                                                 "post": record.post_text}, entity, weights["official_url_reference"])
            if ref is not None:
                cues.append(ref)
        handle_sig = next((s for s in resemblance_signals if s.name.startswith("handle_")), None)
        core, _ = handle_core(record.author_handle, self.lexicon.pds_suffixes, self.lexicon.bridge_suffixes)
        if (entity.category == "platform" and handle_sig is not None and blank
                and not (record.author_display_name or "").strip() and any(ch.isdigit() for ch in core)):
            cues.append(Signal("platform_staff_squat", weights["platform_staff_squat"],
                               f"numbered '{core}' squat on a {entity.entity_id} staff identity", "deception"))
        return cues

    def _any_mention(self, record: PostRecord) -> Optional[str]:
        for entity in self.registry:
            if mentions_entity(record.author_display_name, record.author_handle, entity, self.lexicon):
                return entity.entity_id
        return None

    def _deception_cues(self, record: PostRecord, entity: Optional[ReferenceIdentity], post_is_report: bool) -> List[Signal]:
        weights = self.config.weights
        profile_texts = {"display name": record.author_display_name, "bio": record.author_bio}
        post_texts = {} if post_is_report else {"post": record.post_text}
        cues = [
            self._official_claim(record, post_is_report) or handle_claim_signal(record.author_handle, self.lexicon, weights["official_claim"]),
            scam_cue_signal({**{"bio": record.author_bio}, **post_texts}, self.lexicon, weights["scam_cue"]),
            suspicious_link_signal({**profile_texts, **post_texts}, entity, self.lexicon,
                                   weights["redirect_link"], weights["lookalike_link"]),
            invisible_char_signal(record.author_display_name, record.author_handle, weights["invisible_chars"]),
            mixed_script_signal(record.author_display_name, record.author_handle, weights["mixed_script"]),
            punycode_signal(record.author_handle, weights["punycode_handle"]),
            identity_churn_signal(record.handle_history, weights["identity_churn"]),
            new_account_signal(record.account_age_days(), weights["new_account"]),
        ]
        return [c for c in cues if c is not None]

    def _official_claim(self, record: PostRecord, post_is_report: bool) -> Optional[Signal]:
        texts = {"display name": record.author_display_name, "bio": record.author_bio}
        if not post_is_report:
            texts["post"] = record.post_text
        return official_claim_signal(texts, self.lexicon, self.config.weights["official_claim"])

    def _has_own_domain_handle(self, handle: str) -> bool:
        decoded, _ = decode_punycode_labels(handle)
        _core, kind = handle_core(decoded, self.lexicon.pds_suffixes, self.lexicon.bridge_suffixes)
        return kind == "domain"


# ==========================================================================
# Command line
# ==========================================================================
def _parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", help="bsky.app post or profile URL (live mode, public API)")
    parser.add_argument("--handle", help="author handle (offline mode)")
    parser.add_argument("--did", default="", help="author DID")
    parser.add_argument("--display-name", default="")
    parser.add_argument("--bio", default="")
    parser.add_argument("--text", default="", help="post text")
    parser.add_argument("--verified", default="", help="'valid' if the account is Bluesky-verified")
    parser.add_argument("--history", default="", help="previous handles separated by |")
    parser.add_argument("--preset", default=DEFAULT_PRESET, choices=list(ABLATION_PRESETS),
                        help="ablation preset (default: the full labeler)")
    parser.add_argument("--explain", action="store_true", help="print the evidence trail")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _parse_args(argv)
    labeler = PolicyProposalLabeler(preset=args.preset)
    if args.url:
        record = labeler.fetch_record(args.url)
    elif args.handle:
        record = PostRecord(author_handle=args.handle, author_did=args.did, author_display_name=args.display_name,
                            author_bio=args.bio, post_text=args.text, bsky_verified=args.verified,
                            handle_history=[h for h in args.history.split("|") if h])
    else:
        print("Provide --url (live) or --handle (offline). See --help.", file=sys.stderr)
        return 2
    decision = labeler.decide(record)
    print(decision.explain() if args.explain else decision.labels)
    return 0


if __name__ == "__main__":
    sys.exit(main())
