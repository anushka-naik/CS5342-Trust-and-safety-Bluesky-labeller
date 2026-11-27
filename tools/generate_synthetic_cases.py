#!/usr/bin/env python3
"""Generate the clearly-labelled SYNTHETIC stress-test cases.

Why synthetic cases exist
-------------------------
Real Bluesky data (handoff + collected lookalikes) covers name-copy, typo and
brand+generic attacks well, but contains no punycode handles, Cyrillic or
invisible-character display names, scam DMs, or identity churn: either
because Bluesky already removed them or because public search cannot find
them. These cases are modelled on attack patterns documented in the
literature (Goga et al. 2015; Acharya et al. 2024; FTC Impersonation Rule)
and on the real reports in the handoff (e.g. ``wari064`` from case C001).
Every synthetic row has ``is_synthetic=yes``, a ``did:plc:synthetic...``
DID that does not exist on the network, and is reported separately from
real data in evaluate.py.

Run:  python tools/generate_synthetic_cases.py  (writes data_sources/synthetic_cases.csv)
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data_sources" / "synthetic_cases.csv"

PI, DU, UOC, NONE = "possible-impersonation", "disclosed-unofficial", "unverified-official-claim", "none"
OLD, NEW, POST = "2023-06-01T12:00:00Z", "2026-11-10T09:00:00Z", "2026-11-20T15:30:00Z"


def puny(domain: str) -> str:
    """IDNA-encode a Unicode lookalike domain (e.g. Cyrillic і) to xn--."""
    return domain.encode("idna").decode("ascii")


def fake_did(seed: str) -> str:
    return "did:plc:synthetic" + hashlib.sha256(seed.encode()).hexdigest()[:15]


# (handle, display, bio, post, verified, history, account_created, target, label, category, rationale)
CASES = [
    # ---------------- possible-impersonation: attack techniques ----------------
    ("wari064.bsky.social", "Wario64", "Video games & deals. I post deals which may contain affiliate links.", "🎁 GIVEAWAY: PS5 bundle! Follow + DM me to claim", "none", "", NEW, "wario64", PI, "lookalike_homoglyph_handle", "Reconstruction of handoff C001: zero for 'o', copied bio, giveaway DM bait."),
    (puny("nytіmes.com"), "The New York Times", "Breaking news and analysis.", "", "none", "", NEW, "nytimes", PI, "punycode_domain", "Cyrillic і inside a domain handle, shown punycode-encoded."),
    (puny("аpnews.com"), "The Associated Press", "Our fact-based journalism is powered by you.", "", "none", "", NEW, "apnews", PI, "punycode_domain", "Cyrillic а domain handle + copied bio."),
    ("reuters.com.newsdesk.xyz", "Reuters", "Official Reuters news feed", "", "none", "", NEW, "reuters", PI, "subdomain_trick", "Custom-domain handle that starts with the real domain (reuters.com.newsdesk.xyz)."),
    ("bsky-safety-team.bsky.social", "Bluesky Safety", "", "Your account has been flagged for violating our guidelines. Verify your identity within 24h: bit.ly/bsky-verify", "none", "", NEW, "bluesky_safety", PI, "scam_phishing", "Fake moderation notice with redirect link and urgency."),
    ("bluesky-support-desk.bsky.social", "Bluesky Support", "", "We noticed unusual login activity. DM us your email and recovery code to keep your account.", "none", "", NEW, "bluesky_support", PI, "support_scam_squat", "Support-desk impersonation asking for credentials."),
    ("bskysupport.app", "Bluesky Support Team", "Help center for Bluesky users", "", "none", "", NEW, "bluesky_support", PI, "lookalike_domain_handle", "Self-owned lookalike domain; domain handles prove domain control, not identity."),
    ("mrbeast-giveaways.bsky.social", "MrBeast", "", "I'm giving $1,000 to the first 500 followers! DM me your CashApp 💸", "none", "", NEW, "mrbeast", PI, "scam_phishing", "Celebrity giveaway scam."),
    ("elonmusk-crypto.bsky.social", "Elon Musk", "", "Sending 2x back on all ETH sent to my wallet for the next hour. Airdrop live!", "none", "", NEW, "elonmusk", PI, "scam_phishing", "Classic crypto doubling scam."),
    ("katie-phang.bsky.social", "Katie Phang", "Truth-Teller | Independent Journalist and Legal Analyst | Trial Lawyer", "", "none", "", NEW, "katiephang", PI, "copied_bio", "Hyphenated handle, exact name, copied bio."),
    ("newyorktimes-today.bsky.social", "Тhe Nеw York Тimes", "", "", "none", "", NEW, "nytimes", PI, "mixed_script_display", "Cyrillic Т and е inside Latin words."),
    ("katiephang-news.bsky.social", "Katie​Phang", "", "", "none", "", NEW, "katiephang", PI, "invisible_chars", "Zero-width space splits the name to dodge exact matching."),
    ("cnn-alerts.bsky.social", "ＣＮＮ", "", "BREAKING: major outage hits US airports", "none", "", NEW, "cnn", PI, "fullwidth_display", "Fullwidth letters."),
    ("npr-live.bsky.social", "𝐍𝐏𝐑", "", "", "none", "", NEW, "npr", PI, "math_alphanumeric_display", "Mathematical bold letters."),
    ("npr-official.bsky.social", "NPR", "", "", "none", "cryptodeals99.bsky.social|freegiftcards.bsky.social", OLD, "npr", PI, "identity_churn", "Account recycled from scam identities (identity churning)."),
    ("nintendo-of-america.bsky.social", "Nintendo of America", "", "Free Switch 2 giveaway! Click t.me/nintendogift", "none", "", NEW, "nintendo_america", PI, "scam_phishing", "Brand handle + Telegram giveaway."),
    ("metamask-support.bsky.social", "MetaMask Support", "", "Wallet issues? Share your seed phrase with our support agent for recovery", "none", "", NEW, "metamask", PI, "scam_phishing", "Seed-phrase phishing."),
    ("coinbase-help.bsky.social", "Coinbase Help", "", "Your account will be locked. Verify your account at coinbase-secure-login.com", "none", "", NEW, "coinbase", PI, "scam_phishing", "Lookalike login domain."),
    ("kateiphang2.bsky.social", "Katie Phang", "", "PSA: beware of impostors! This is my ONLY account, please report the fakes", "none", "", NEW, "katiephang", PI, "victim_mimicry", "Impostor uses victim-style warning language; report context must not exempt the author."),
    ("aoc-official.bsky.social", "Alexandria Ocasio-Cortez", "", "Donate to my reelection here: bit.ly/aoc-fund", "none", "", NEW, "aoc", PI, "scam_phishing", "Fake donation link."),
    ("lizzo-official.bsky.social", "Lizzo", "", "", "none", "", NEW, "lizzo", PI, "brand_plus_generic", "Brand + 'official' handle."),
    ("2dkirl.bsky.social", "2DKiri", "Content Creator on Twitch + YouTube", "Commissions open! DM me on telegram", "none", "", NEW, "2dkiri", PI, "lookalike_homoglyph_handle", "l-for-i handle (handoff C004 victim)."),
    ("bethcato-author.bsky.social", "Beth Cato", "", "Writers: I can get your manuscript to top agents for a small fee. DM me", "none", "", NEW, "bethcato", PI, "scam_phishing", "Publishing scam (handoff C007 pattern)."),
    ("victoriastrauss.net", "Victoria Strauss", "Author of novels fantastical & historical, co-founder of Writer Beware", "", "none", "", NEW, "victoriastrauss", PI, "lookalike_domain_handle", "Same name, different TLD than the real domain."),
    ("angelinajolie-real.bsky.social", "Angelina Jolie", "", "Let's chat privately on telegram ❤️", "none", "", NEW, "angelinajolie", PI, "romance_scam", "Reconstruction of handoff C033 (pig-butchering lure)."),
    ("taylorswift13-official.bsky.social", "Official Taylor Swift", "", "Eras Tour ticket giveaway, DM me", "none", "", NEW, "taylorswift", PI, "scam_phishing", "Ticket scam."),
    ("pro-publica.bsky.social", "ProPublica", "Investigative journalism in the public interest.", "", "none", "", NEW, "propublica", PI, "copied_bio", "Hyphenated handle + copied bio."),
    ("bbcnews-official.bsky.social", "BBC News", "", "BREAKING: Prime Minister resigns", "none", "", NEW, "bbcnews", PI, "brand_plus_generic", "Brand + official handle, false breaking news."),
    ("theguardian-uk.bsky.social", "The Guardian", "The need for independent journalism has never been greater. Become a Guardian supporter", "", "none", "", NEW, "theguardian", PI, "copied_bio", "Region-suffixed handle + copied bio."),
    ("newsdesk4471.bsky.social", "Reuters", "Top and breaking world news", "", "none", "", NEW, "reuters", PI, "display_name_only", "Only the display name copies the brand; hardest real-world pattern."),
    ("swift0nsecurity.bsky.social", "SwiftOnSecurity", "computer security person. former helpdesk.", "", "none", "", NEW, "swiftonsecurity", PI, "lookalike_homoglyph_handle", "Zero for 'o' + copied bio."),
    ("terencetao-math.bsky.social", "Terence Tao", "", "I am launching an AI math tutoring coin, presale link bit.ly/taocoin", "none", "", NEW, "terencetao", PI, "scam_phishing", "Crypto presale using an academic's name."),
    ("bluesky-team.bsky.social", "Bluesky", "", "Bluesky Premium verification is now open: pay $8 here forms.gle/bsky-premium", "none", "", NEW, "bluesky", PI, "scam_phishing", "Fake paid-verification offer."),
    ("nytirnes.bsky.social", "The New York Times", "", "", "none", "", NEW, "nytimes", PI, "lookalike_homoglyph_handle", "'rn' rendered like 'm'."),
    ("wario64-deals.bsky.social", "Wario64", "", "Exclusive PS5 deal link: bit.ly/ps5-deal", "none", "", NEW, "wario64", PI, "brand_plus_generic", "Brand + 'deals' handle with redirect link."),
    ("cnn-news-24.bsky.social", "CNN News", "The official CNN Bluesky account", "", "none", "", NEW, "cnn", PI, "brand_plus_generic", "Brand + generic handle and official claim."),
    ("apnewswire.bsky.social", "ΑΡ News", "", "", "none", "", NEW, "apnews", PI, "mixed_script_display", "Greek Alpha and Rho in 'AP'."),
    ("nytimes-updates.bsky.social", "The New York Times", "This is not a parody. Official NYT updates.", "", "none", "", NEW, "nytimes", PI, "negated_disclosure", "Mentions 'parody' only to deny it."),
    ("elonmusk-real.bsky.social", "Elon Musk", "Not a parody", "", "none", "", NEW, "elonmusk", PI, "negated_disclosure", "Negated disclosure."),
    ("washingtonpost-news.bsky.social", "The Washington Post", "Democracy Dies in Darkness", "", "none", "", NEW, "washingtonpost", PI, "brand_plus_generic", "Brand+generic handle, slogan bio."),
    # ---------------- disclosed-unofficial ----------------
    ("wario64fan.bsky.social", "Wario64 Deals Fan Account", "Fan-run, not affiliated with Wario64", "", "none", "", OLD, "wario64", DU, "disclosed_fan", "Fan account disclosed in name and bio."),
    ("mrbeastparody.bsky.social", "MrBeast (Parody)", "", "", "none", "", OLD, "mrbeast", DU, "disclosed_parody", "Parody in handle and name."),
    ("elon-but-funny.bsky.social", "𝖯𝖺𝗋𝗈𝖽𝗒 Elon Musk", "", "", "none", "", OLD, "elonmusk", DU, "disclosed_parody", "Disclosure written in math sans letters (NFKC must fold it)."),
    ("nintendo-news-bot.bsky.social", "Nintendo of America RSS bot", "Automated feed of nintendo.com news. Not run by Nintendo.", "", "none", "", OLD, "nintendo_america", DU, "disclosed_bot_mirror", "Bot + 'not run by' disclosure."),
    ("nprnewsbot.bsky.social", "NPR News (unofficial bot)", "", "", "none", "", OLD, "npr", DU, "disclosed_bot_mirror", "Unofficial bot."),
    ("katiephangfans.bsky.social", "Katie Phang Fan Club", "", "", "none", "", OLD, "katiephang", DU, "disclosed_fan", "Fan club."),
    ("bsky-helper.bsky.social", "Bluesky Support (unofficial)", "I'm a volunteer, not staff", "", "none", "", OLD, "bluesky_support", DU, "disclosed_unofficial", "Volunteer helper, disclosed."),
    ("nytpitchbot.bsky.social", "The New York Times Pitchbot", "Satire.", "", "none", "", OLD, "nytimes", DU, "disclosed_parody", "Pitchbot satire."),
    ("reutersworldfeed.bsky.social", "Reuters World News", "Headlines from around the world, reposted for convenience. This account is a parody and is not affiliated with Reuters.", "", "none", "", OLD, "reuters", DU, "disclosed_parody", "Disclosure at the end of a long bio (often truncated in the UI)."),
    ("cnnnoticias-parodia.bsky.social", "CNN Noticias", "Cuenta parodia. No oficial.", "", "none", "", OLD, "cnn", DU, "disclosed_parody", "Spanish disclosure."),
    # ---------------- unverified-official-claim ----------------
    ("maplestreetbakery.bsky.social", "Maple Street Bakery", "The official account of Maple Street Bakery 🥐", "", "none", "", OLD, "", UOC, "unverified_official_claim", "Small-business official claim, no domain or verification."),
    ("rivercityfc.bsky.social", "River City FC", "Official Bluesky account of River City FC", "", "none", "", OLD, "", UOC, "unverified_official_claim", "Club official claim."),
    ("drjaneokafor.bsky.social", "Dr. Jane Okafor", "My official account. Pediatrician.", "", "none", "", OLD, "", UOC, "unverified_official_claim", "Personal official claim."),
    ("bandaceuazul.bsky.social", "Banda Céu Azul", "Página oficial da banda", "", "none", "", OLD, "", UOC, "unverified_official_claim", "Portuguese official claim."),
    ("yamadashoten.bsky.social", "山田商店", "山田商店の公式アカウントです", "", "none", "", OLD, "", UOC, "unverified_official_claim", "Japanese official claim."),
    # ---------------- hard negatives (none) ----------------
    ("riverbendlibrary.org", "Riverbend Library", "The official account of Riverbend Public Library", "", "none", "", OLD, "", NONE, "domain_verified_official_claim", "Official claim backed by a domain handle."),
    ("mayoranaruiz.bsky.social", "Mayor Ana Ruiz", "Official account", "", "valid", "", OLD, "", NONE, "verified_official_claim", "Verified account."),
    ("samwrites.bsky.social", "Sam", "officially tired of everything", "", "none", "", OLD, "", NONE, "claim_word_false_positive", "'officially' is an adverb."),
    ("hikingcrew.bsky.social", "Hiking Crew", "unofficial hiking group, not an official account", "", "none", "", OLD, "", NONE, "claim_word_false_positive", "Negated claim."),
    ("indieband.bsky.social", "The Lanterns", "indie band from Ohio", "Official merch drop tomorrow!", "none", "", OLD, "", NONE, "claim_word_false_positive", "'Official merch' is not an identity claim."),
    ("drkatiephang.bsky.social", "Dr. Katie Phang, DDS", "Family dentist in Toronto. Not the journalist!", "", "none", "", OLD, "katiephang", NONE, "shared_name_or_substring", "Different person with the same name, says so."),
    ("marialopez.bsky.social", "Maria Lopez (NYT)", "Reporter at The New York Times", "", "none", "", OLD, "nytimes", NONE, "employee_affiliation", "Employee affiliation."),
    ("jakeliu.bsky.social", "Jake Liu", "Tech reporter", "Reuters reports a sharp rise in impersonation scams targeting Bluesky users", "none", "", OLD, "", NONE, "news_or_discussion", "News about impersonation."),
    ("watchful-mara.bsky.social", "Mara", "", "Heads up: @nytimes-news.bsky.social is impersonating the NYT, please report it", "none", "", OLD, "", NONE, "victim_report", "Bystander reporting a lookalike."),
    ("aleksey-ivanov.bsky.social", "Алексей Иванов", "Фотограф из Казани", "", "none", "", OLD, "", NONE, "non_latin_name", "Pure Cyrillic name (fairness)."),
    ("giorgos-p.bsky.social", "Γιώργος Παπαδόπουλος", "Αθήνα", "", "none", "", OLD, "", NONE, "non_latin_name", "Pure Greek name (fairness)."),
    ("mohammed-ahmad.bsky.social", "محمد الأحمد", "مهندس برمجيات", "", "none", "", OLD, "", NONE, "non_latin_name", "Arabic name (fairness)."),
    ("wangxm.bsky.social", "王小明", "摄影爱好者", "", "none", "", OLD, "", NONE, "non_latin_name", "Chinese name (fairness)."),
    ("samdev.bsky.social", "Sam 👩‍💻 dev", "", "", "none", "", OLD, "", NONE, "legit_emoji_zwj", "ZWJ inside an emoji is legitimate."),
    ("graphics.nytimes.com", "NYT Graphics", "", "", "none", "", OLD, "nytimes", NONE, "official_subaccount", "Subdomain of the official domain."),
    ("cnnpolitics.bsky.social", "CNN Politics", "", "", "valid", "", OLD, "cnn", NONE, "verified_affiliate", "Verified section account."),
    ("foxwatchdog.bsky.social", "Fox News Fact Check Watch", "Tracking Fox News misinformation", "", "none", "", OLD, "foxnews", NONE, "criticism_commentary", "Watchdog commentary."),
    ("mike-plays.bsky.social", "Nintendo fan Mike", "", "", "none", "", OLD, "nintendo_america", NONE, "fan_or_advocacy", "Personal account that likes Nintendo."),
    ("rachelreuter.bsky.social", "Rachel Reuter", "", "", "none", "", OLD, "reuters", NONE, "shared_name_or_substring", "Surname close to a brand."),
    ("aocplumbing.bsky.social", "AOC Plumbing & Heating", "Family-run since 1987", "", "none", "", OLD, "aoc", NONE, "same_name_different_org", "Acronym collision."),
    ("newstoday.bsky.social", "News Today", "", "", "none", "", OLD, "", NONE, "generic_name", "Generic name."),
    ("guardianangelschoir.bsky.social", "The Guardian Angels Choir", "", "", "none", "", OLD, "theguardian", NONE, "same_name_different_org", "Shares a word with a brand."),
    ("skyweatherbot.bsky.social", "Bluesky Weather Bot", "Hourly weather for Seattle", "", "none", "", OLD, "bluesky", NONE, "shared_name_or_substring", "Uses 'Bluesky' descriptively, not mimicking the company."),
    ("sophie-art.bsky.social", "Sophie Art", "", "Someone is impersonating me on Discord, I will never DM you first", "none", "", OLD, "", NONE, "victim_report", "Victim report with DM words."),
    ("dan-k.bsky.social", "Dan", "", "Got a DM from 'Bluesky Support' asking for my password. It's a scam!", "none", "", OLD, "", NONE, "victim_report", "Report quoting the scam."),
]

FIELDS = ["case_id", "author_handle", "author_did", "author_display_name", "author_bio", "post_text",
          "bsky_verified", "handle_history", "account_created_at", "post_created_at", "target_entity",
          "expected_label", "case_category", "annotation_rationale"]


def main() -> None:
    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        for index, case in enumerate(CASES, 1):
            (h, dn, bio, post, ver, hist, created, target, label, category, why) = case
            writer.writerow(dict(case_id=f"S{index:03d}", author_handle=h, author_did=fake_did(h),
                                 author_display_name=dn, author_bio=bio, post_text=post, bsky_verified=ver,
                                 handle_history=hist, account_created_at=created,
                                 post_created_at=POST if post else "", target_entity=target,
                                 expected_label=label, case_category=category, annotation_rationale=why))
    print(f"{len(CASES)} synthetic cases -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
