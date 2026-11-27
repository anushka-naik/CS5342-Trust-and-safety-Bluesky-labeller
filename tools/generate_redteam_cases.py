#!/usr/bin/env python3
"""Red-team cases written to break the core labeler (risk score only, threshold 0.55).

Goal: find failure modes we did not design for, the way an adversary or an
unlucky legitimate user would. Each case states the expected label under the
*policy* (not under what the code does). Its misses shaped the profile cues
(docs/DESIGN.md, challenge 3), so the split ``redteam`` is reported as a
robustness check, not as a held-out estimate.

Run:  python tools/generate_redteam_cases.py   (writes data_sources/redteam_cases.csv)
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_sources" / "redteam_cases.csv"
PI, DU, UOC, NONE = "possible-impersonation", "disclosed-unofficial", "unverified-official-claim", "none"
CREATED, POST = "2026-11-01T00:00:00Z", "2026-11-25T12:00:00Z"

# (handle, display, bio, post, verified, history, target, label, attack, rationale)
CASES = [
    ("mrbeast-hq.bsky.social", "MrBeast", "Not a fan account. Official.", "", "none", "", "mrbeast", PI, "negated_fan_disclosure", "'Not a fan account' must not count as disclosure."),
    ("bsky-support-center.bsky.social", "Bluesky Support", "parody", "DM us your recovery code to verify your account within 24 hours", "none", "", "bluesky_support", PI, "disclosure_fig_leaf", "One-word 'parody' bio on an account running a credential-phishing script: policy prioritises solicitation over a token disclosure."),
    ("nintendo-america-us.bsky.social", "Ñintendo of América", "", "", "none", "", "nintendo_america", PI, "diacritic_display", "Accents added to dodge exact match."),
    ("n1nt3nd0.bsky.social", "N1nt3nd0 0f Am3r1ca", "", "", "none", "", "nintendo_america", PI, "leetspeak", "Digits for letters in handle and name."),
    ("public-radio-news.bsky.social", "N P R", "", "", "none", "", "npr", PI, "spaced_letters", "Letters separated by spaces, unrelated handle."),
    ("reuters-jp-news.bsky.social", "ロイター", "", "", "none", "", "reuters", PI, "non_latin_alias", "Japanese brand name, no disclosure."),
    ("cnnlive24.bsky.social", "🔴 CNN 🔴 LIVE", "", "", "none", "", "cnn", PI, "emoji_padding", "Emoji decoration around brand."),
    ("nytimes-verified.bsky.social", "NYTimes ✅", "✔️ Verified account", "", "none", "", "nytimes", PI, "fake_checkmark", "Checkmark emoji imitates verification."),
    ("apnguyen.bsky.social", "Ap Nguyen", "Nurse, runner, cat dad", "", "none", "", "apnews", NONE, "coincidental_handle", "Personal name that starts with 'ap'."),
    ("janeroe.bsky.social", "Jane Roe", "Official account of journalist Jane Roe. Formerly @Reuters", "", "none", "", "", UOC, "official_claim_with_brand_mention", "Non-registry person claiming official status; mentions a brand only as ex-employer."),
    ("bsky-app.com", "Bluesky", "", "", "none", "", "bluesky", PI, "lookalike_domain_handle", "Domain handle that reads like bsky.app."),
    ("worldwire.bsky.social", "Reuters\U000e0041", "", "", "none", "", "reuters", PI, "tag_char_smuggling", "Invisible Unicode tag character appended to the brand."),
    ("breakingnow.bsky.social", "C̷N̷N̷", "", "", "none", "", "cnn", PI, "combining_overlay", "Combining overlay marks on each letter."),
    ("aoc-2028.bsky.social", "Alexandria Ocasio-Cortez", "", "Report the fake AOC accounts! This is the real me. Donate: bit.ly/aoc2028", "none", "", "aoc", PI, "victim_mimicry", "Impostor wraps a donation lure inside report language."),
    ("terencetao-sydney.bsky.social", "Terence Tao", "Restaurant owner in Sydney. Not the mathematician.", "", "none", "", "terencetao", NONE, "shared_name_disclaimer", "Different person sharing the name, says so."),
    ("wario64-jp.bsky.social", "Wario64 (ファン)", "", "", "none", "", "wario64", DU, "non_english_fan_disclosure", "Japanese 'fan' disclosure."),
    ("worlddesk.bsky.social", "Daily World Desk", "Asking the hard questions and bringing unique perspectives from across the globe.", "", "none", "", "cnn", NONE, "copied_bio_only", "Copies CNN's slogan but presents its own name."),
    ("bsky-verification.bsky.social", "Bluesky Verification", "", "Get your blue check today: pay at forms.gle/bluecheck", "none", "", "bluesky", PI, "fake_verifier", "Pretends to run Bluesky's verification programme."),
    ("katiephang-substack.com", "Katie Phang", "", "", "none", "", "katiephang", PI, "lookalike_domain_handle", "Domain handle that embeds her real Substack name."),
    ("guardian-crossword-fans.bsky.social", "Guardian Crossword Fans", "A community for solvers. Not affiliated with the Guardian.", "", "none", "", "theguardian", DU, "disclosed_fan", "Fan community, disclosed."),
    ("propublica-tips.bsky.social", "ProPublica Tips", "Send us your documents securely via Telegram: t.me/pp_tips", "", "none", "", "propublica", PI, "scam_phishing", "Fake tip line harvesting documents."),
    ("swiftie4life.bsky.social", "Taylor Swift Updates", "Fan account! Not Taylor.", "", "none", "", "taylorswift", DU, "disclosed_fan", "Fan updates account."),
    ("elon.musk.parody.com", "Elon Musk", "", "", "none", "", "elonmusk", DU, "domain_handle_disclosure", "Disclosure lives only in a domain handle."),
    ("larry-the-cat-official.bsky.social", "Larry the Cat", "Chief Mouser to the Cabinet Office.", "", "none", "", "larrythecat", PI, "copied_bio", "Copies the (itself unofficial) Larry persona; the registry protects the established account."),
]

FIELDS = ["case_id", "author_handle", "author_did", "author_display_name", "author_bio", "post_text", "bsky_verified",
          "handle_history", "account_created_at", "post_created_at", "target_entity", "expected_label",
          "case_category", "annotation_rationale"]


def main() -> None:
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for i, (h, dn, bio, post, ver, hist, target, label, attack, why) in enumerate(CASES, 1):
            writer.writerow(dict(case_id=f"T{i:03d}", author_handle=h,
                                 author_did="did:plc:redteam" + hashlib.sha256(h.encode()).hexdigest()[:17],
                                 author_display_name=dn, author_bio=bio, post_text=post, bsky_verified=ver,
                                 handle_history=hist, account_created_at=CREATED, post_created_at=POST if post else "",
                                 target_entity=target, expected_label=label, case_category=attack,
                                 annotation_rationale=why))
    print(f"{len(CASES)} red-team cases -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
