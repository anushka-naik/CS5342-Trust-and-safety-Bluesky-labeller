# Policy: deceptive impersonation on Bluesky

*CS 5342 Assignment 3, Group 5. This document is the policy the labeler
implements. Every rule below has at least one test in `tests/test_policy.py`.*

## 1. The harm

**Deceptive impersonation** is using another person's or organisation's
identity on Bluesky in a way likely to make users believe the account *is*,
*represents* or is *officially affiliated with* them when it is not
(Goga et al. 2015; FTC Impersonation Rule 16 CFR 461; Meta Account Integrity
policy; Bluesky Community Guidelines). Bluesky received roughly 14,680
impersonation reports in 2025 (Bluesky 2025 Transparency Report), and US
consumers lost $2.95B to impostor scams in 2024 (FTC Consumer Sentinel).

### Why Bluesky is specifically exposed
* **Handles are domains.** Anyone can register `nytimes-news.com` or
  `bskysupport.app` and use it as a handle. A domain handle proves control of
  a domain, not identity.
* **Display names are free text** and are what the feed shows first;
  handles are shown smaller, and bios are truncated.
* **Identity churn is cheap.** A DID can switch handles and names at any
  time, so an account with followers can be repurposed (Bluesky Safety calls
  this "identity churning").
* **Verification is partial.** Blue checks and Trusted Verifiers cover a
  small set of accounts; most legitimate accounts are unverified.

### How it spreads (ABC framework)
| | What we observed on Bluesky (real examples in `data.csv`) |
|---|---|
| **Actors** | Scammers targeting crypto/brand customers (`metamaskwalet`, `metamaskchromeext`); engagement farmers copying news brands (`nytimesusa`, `cnn-live`, `washingtontoday`); bulk squatters (`blueskysupport4705/9863/7276`); clone rings sharing a bio (`mrbeastyt` and `jimmydonaldson`, both "Bluesky Super Official CEO"). |
| **Behaviour** | Copy the display name exactly; register a lookalike handle (typo `kateiphang`, homoglyph `nintendoamerlca`, brand+word `cnnbreaking`); copy the real bio; repost the real account's posts to look active; DM victims or move them to Telegram (handoff C033: "Angelina Jolie" asking to chat on Telegram); sell squatted handles (`cnneconomia`: "page for sale R$20"). |
| **Content** | Giveaways, wallet "downloads" on `sites.google.com`, fake breaking news, donation links, and "official account" claims. Victims answer with warnings ("someone is impersonating me"), which are *not* the harm. |

## 2. Scope test

An account is **in scope** when all three hold:
1. It reproduces identity cues of a **protected identity** (an entry in
   `config/reference_identities.csv`): display name, handle stem, bio.
2. A reasonable user could be misled about who operates it.
3. It does **not** clearly disclose that it is unofficial.

Priority goes to accounts that also solicit money or credentials, push
links, or make statements on the identity's behalf.

**Protected identities** for the pilot are 51 people and organisations:
major news outlets, Bluesky's own staff accounts, scam-prone brands
(Coinbase, MetaMask, Binance, PayPal, Ledger, Nintendo), public figures, and the creators in Member 1's
handoff who reported being impersonated. Each entry records its canonical DID
(if it has a Bluesky account), official domains, names and handle stems.

## 3. Labels

The labeler judges the **author account** (the post is extra context) and
returns at most one label. Names are deliberately hedged.

| Label | Meaning shown to users | When it applies |
|---|---|---|
| `possible-impersonation` | "This account may be impersonating *X*." | In-scope account whose risk score (resemblance + deception cues) is ≥ 0.50. |
| `disclosed-unofficial` | "Unofficial / parody / fan / mirror of *X*." | Mentions or mimics a protected identity **and** discloses (in name, bio or handle; bridge/mirror handles count). Bluesky truncates bios, so this badge makes a hidden disclosure visible. |
| `unverified-official-claim` | "Claims to be official; not verified." | Claims official status, is **not** a protected identity or lookalike, has no domain handle and no Bluesky verification. |

Accounts scoring 0.40 to 0.50 are **not labeled** but go to a human review queue
(A2 design: two reviewers, documented criteria).

## 4. Exclusions (never labeled `possible-impersonation`)
* **The authentic account**: DID equals the registry DID (even after a
  handle change), or the handle is an official domain or subdomain
  (`legal.reuters.com`).
* **Bluesky-verified accounts** (valid blue check or Trusted Verifier).
* **Disclosed** parody / fan / commentary / bot / mirror accounts (they get
  `disclosed-unofficial` instead), in any language we list ("fã site", "Club de Fans",
  "パロディ", "no está afiliado", "fake acct", "fictional"). Negated disclosures
  ("not a parody") do not count. **Exception:** a disclosure does not protect an
  account that strongly resembles the identity and also runs a scam (asks for crypto,
  credentials or a "claim" link): a one-word "parody" fig-leaf on a phishing account is
  still `possible-impersonation`.
* **Victims and reporters.** Report language in the post ("impersonating me",
  "please block and report") suppresses post-text cues, so a victim's own words
  are never used against them. Profile resemblance still counts, so an impostor
  cannot hide behind warning language.
* **Shared names, employees, commentary**: "Andy Bruce (Reuters)",
  "Annie Reuterskiöld", "Decoding Fox News", "ELON MUSK FOR JAIL".
* **Non-Latin names** are never penalised for their script; only words that
  *mix* Latin with Cyrillic/Greek letters count as a homoglyph signal.

## 5. Examples (real unless marked *synthetic*)

| # | Account | Label | Why |
|---|---|---|---|
| 1 | `@kateiphang.bsky.social` "Katie Phang", near-copy bio, reposts the real account | `possible-impersonation` | Transposed handle + exact name + copied bio. The real Katie Phang warned about impostors (handoff C029). |
| 2 | `@nintendona.bsky.social` "Nintendo of America", bio copied from Nintendo's X profile | `possible-impersonation` | Exact name, brand handle, copied official bio. Nintendo of America has no Bluesky account. |
| 3 | `@metamaskwalet.bsky.social` "MetaMask Wallet", post links a "download" on sites.google.com | `possible-impersonation` | Typo handle, product name, redirect link: wallet phishing. |
| 4 | `@bsky-safety-team.bsky.social` "Bluesky Safety": "verify within 24h: bit.ly/..." (*synthetic*) | `possible-impersonation` | Staff impersonation with urgency and a redirect link. |
| 5 | `@elonmusk-parody.bsky.social` "Elon Musk 🇺🇸 Parody" | `disclosed-unofficial` | Parody disclosed in handle and name. |
| 6 | `@nintendooamerica.bsky.social` "Nintendo of America [Twitter/X Parody]", bio says "official" | `disclosed-unofficial` | The disclosure in the name outweighs the copied bio. |
| 7 | `@theromirain.bsky.social` "My Official 🦋" | `unverified-official-claim` | Official claim, no domain, not verified. |
| 8 | `@wario64.bsky.social` (the real one): "Another scam account to report for impersonation (wari064)" | none | Authentic DID; victim report. |
| 9 | `@peiguardian.bsky.social` "The Guardian", PEI local news | none | Different real newspaper with the same name (goes to review, not labeled). |
| 10 | `@bruceandy.bsky.social` "Andy Bruce (Reuters)" | none | Employee affiliation pattern. |

## 6. Where we differ from Bluesky's own moderation
Bluesky's Community Guidelines ask parody accounts to disclose in **both** the display
name and the bio, and its moderation service labelled three single-field parodies in
our data as `impersonation` (`elonmusk-parody`, `foxnewscorporation`, `antimagaots`).
Our policy treats one clear disclosure as enough to avoid an accusation, and attaches
the `disclosed-unofficial` badge so the disclosure becomes visible wherever the post
appears. A stricter mode matching Bluesky's rule is a listed next step.

## 7. Known limits (see report §5)
Display-name-only copies and empty squats fall below the threshold by design
(they are queued for review). Name collisions ("The Guardian" in PEI and Swan
Hill) can receive the informational label. The registry must be curated:
anyone not in it cannot be protected, and adding entries is itself a
governance decision (§ ethics in the report).
