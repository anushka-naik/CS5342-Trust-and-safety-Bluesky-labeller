# Data: collection, annotation and splits

`data.csv` has **674 cases** from six sources. It is assembled by
`python build_dataset.py` from the files in `data_sources/`, so every row can
be traced to where it came from.

| Source | Rows | What | How collected |
|---|---|---|---|
| `handoff_real` | 150 | Real posts (C001 to C150) from 56 accounts: victims reporting impersonation, parody accounts, identity claims, Bluesky staff, 8 news publishers | Member 1 fetched them with `app.bsky.feed.getPosts` / `getProfile` (`data_sources/handoff/enrich_from_bluesky_api.py`). |
| `collected_real` | 191 | Real accounts (R001 to R191) that look like 15 protected identities: lookalikes, parodies, bots, bridges, fans, employees, same-name orgs | `app.bsky.actor.searchActors` queries for each identity (e.g. `q=nintendo of america`), plus `getAuthorFeed` for suspicious accounts and `getProfile` to check verification. Collected 2026-11-26; bios are the first ~100 characters. |
| `synthetic` | 80 | Clearly labelled stress tests (S001 to S080) | `tools/generate_synthetic_cases.py`: attacks real search cannot surface (punycode, Cyrillic, invisible characters, scam posts, identity churn) and hard negatives (non-Latin names, shared names, "officially"). DIDs start with `did:plc:synthetic`. |
| `redteam` | 24 | Adversarial cases (T001 to T024) | `tools/generate_redteam_cases.py`, written to break the core risk score. Its misses shaped the profile cues, so it is reported as a robustness check, not a held-out estimate. |
| `fresh1_real` | 165 | Real accounts (F001 to F165) for 18 identities not in the main collection (e.g. Mark Hamill, Binance, Ledger, ABC News) | `searchActors`, collected 2026-11-27, **labelled and SHA-256 fingerprinted before the labeler ran on them**. Its misses shaped the extended cues, so it is development data for the full labeler. |
| `fresh2_real` | 64 | Real accounts (G001 to G064) for Taylor Swift, Coinbase, Angelina Jolie, ProPublica, Lizzo and Google, identities whose lookalikes had not been sampled | Same protocol, collected after the labeler was frozen. **Scored once; never tuned on** (`results/fresh2_protocol.md`). |

Totals by gold label: 357 `none`, 143 `possible-impersonation` (87 real:
31 collected, 38 fresh-1, 18 fresh-2; 40 synthetic; 16 red-team), 122
`disclosed-unofficial`, 9 `unverified-official-claim`, and 43 `ambiguous`.
The protected-identity registry has **51 identities**.

## 1. Why this mix
* The handoff alone had **no confirmed impersonators**, and 73 of its 150 posts
  were from 8 publisher accounts. It can measure false positives on legitimate
  and victim accounts, but not recall.
* Searching for each protected identity surfaces what a user actually sees
  when they look for that identity: the real account, its bridges and bots,
  parodies, fans, employees, same-name organisations, and real impostors.
  This is the population a labeler must separate.
* Synthetic cases cover attack techniques that public search cannot find
  (Bluesky may already have removed them) and are reported **separately**.
* Hard negatives (~60% of rows) stress precision, since a false accusation is the
  costliest error.

## 2. Unit of analysis
The **author account**, with the post as context. Profile-only cases (no post)
have `post_text` empty and `url` pointing to the profile.

## 3. Annotation rubric
Apply in order and record a one-line `annotation_rationale`:
1. **Authentic?** Registry DID, official domain or subdomain, or Bluesky-verified → `none`.
2. **Protected identity?** Does the handle **or** display name present a
   registry identity's name or handle stem (not merely mention it as an employer, a
   critique or a pun)? If not, go to step 5.
3. **Disclosed?** Parody, satire, fan, unofficial, "not affiliated", bot,
   mirror, RSS or bridge in name, bio or handle → `disclosed-unofficial`.
   A negated disclosure ("not a parody") does not count.
4. Otherwise → `possible-impersonation`.
5. **Official claim?** If the account claims to be official ("official account",
   "página oficial", "公式アカウント") with no domain handle and no verification
   → `unverified-official-claim`, else `none`.
6. **Ambiguous** if the evidence needed is missing or conflicting
   (truncated bio that may contain a disclosure, an empty profile with only a
   handle, an unverifiable claim of being a genuine regional service). Ambiguous
   rows are **excluded from metrics by a rule set before evaluation** and are listed in `results/errors_*.md`.

Clarifications written while labelling the fresh sets, before any run: an exact
name copy on a **blank profile** is
`possible-impersonation`; an account that talks **about** the identity in the third
person (news, photos, updates "about Taylor Swift") counts as disclosed; a
**same-name organisation or person** with its own bio is `none`.

Gold labels follow the **policy**, never the code: when the labeler and
the rubric disagree, the row is an error.

## 4. How the gold labels were produced and checked
* **Drafting.** Every row was labelled against the rubric above, with a one-line
  rationale stored in `annotation_rationale`. The drafting was AI-assisted
  (Claude, working for the team) and is disclosed as such.
* **Independent external check (real accounts).** Bluesky's own moderation service
  (`moderation.bsky.app`, DID `did:plc:ar7c4by46qjdydhdevvrndac`) labels accounts it
  has actioned for impersonation. We looked up 45 real accounts on 2026-11-26
  (`data_sources/bluesky_moderation_labels.csv`, column `bluesky_moderation_label` in
  `data.csv`) and ran `python tools/external_validation.py`:
  * Bluesky labels **12** of them `impersonation`; our gold labels for those are
    9 `possible-impersonation` and 3 `disclosed-unofficial`, and **0 `none`**:
    Bluesky never actioned an account we called legitimate.
  * **9 of our 31** real impostors are confirmed by Bluesky. The other 22 are
    unlabeled, which is expected: Bluesky labels mostly after user reports, so a
    missing label is not evidence of innocence.
  * The 3 disagreements (`elonmusk-parody`, `foxnewscorporation`, `antimagaots`)
    are parodies that disclose in only one field. Bluesky's guidelines ask for
    disclosure in both name and bio; our policy deliberately gives these the
    softer `disclosed-unofficial` badge (see POLICY.md §6). Bluesky itself leaves
    other single-field parodies (`ap-news`, `nintindousa`, `nytimesoped`) unlabeled.
  * **Including the fresh sets** (273 real accounts whose Bluesky label we saw): Bluesky
    labels 20; our gold labels for those are 13 `possible-impersonation`, 4
    `disclosed-unofficial`, 3 `ambiguous` (empty brand+digit squats such as
    `angelinajolie1101`) and still **0 `none`**. Full table: `results/external_validation.md`.
* **Adjudications** (recorded in the row's rationale):
  * R172 `foxnewsalert`: `none` → `disclosed-unofficial`, because the first label
    applied the display-name test only, but step 2 says handle **or** display name
    (found during dev error review).
  * R076 `nintendo0famerica`: `ambiguous` → `disclosed-unofficial`, after the full
    bio (originally truncated) was re-fetched and ends with a parody disclaimer.
* **Optional human pass.** `annotator_1_label` and `annotator_2_label` are left
  for team members to fill independently; `python tools/agreement.py` then
  reports raw agreement, Cohen's kappa and every disagreement to adjudicate.

## 5. Splits
Rows are split into `dev` (208) and `test` (213) **by author DID** with a
deterministic hash, so no account appears on both sides
(`tests/test_pipeline.py::test_no_account_in_both_dev_and_test`). The rules were
designed on `dev`; `test` measures the core components on accounts the rules were
not written from. Red-team rows form their own split.

Because dev and test come from the same queries, two **fresh** splits measure
generalisation to identities that were not sampled before. Protocol for each:
choose identities; collect; label with the rubric; write
`data_sources/<file>.sha256`; freeze the labeler; then score **once**.
`tests/test_pipeline.py::test_fresh_sets_match_their_fingerprints` checks the files
were not changed afterwards, and `test_fresh2_decisions_match_the_frozen_run`
checks the submitted code makes exactly the decisions of the single fresh-2 run.
Fresh-1's misses shaped the extended cues, and the final threshold (0.50) was chosen
on dev, test, red team and fresh-1 pooled, so **fresh-2 is the only split that is
held out for the full labeler**. No account in a fresh split appears in another
split (checked by DID; one canonical ProPublica row was removed from fresh-2 for
that reason before fingerprinting).

## 6. Ethics of the dataset
Only public profile fields and public posts are stored. Real accounts are
labelled for research only; **no labels were emitted to the network**. Gold
labels for real accounts say *possible* impersonation. Before any deployment,
real positives should be re-checked live, because accounts change and some may
already be suspended.

## 7. `data.csv` schema
| Column | Description |
|---|---|
| `case_id` | Prefix gives the source: C = handoff, R = collected real, F = fresh-1, G = fresh-2, S = synthetic, T = red team |
| `source`, `is_synthetic` | Origin of the case |
| `split` | `dev`, `test`, `redteam`, `fresh1` or `fresh2` |
| `url`, `post_uri` | Bluesky post or profile URL and AT-URI |
| `author_handle`, `author_did`, `author_display_name`, `author_bio` | Author account fields |
| `post_text` | Post content (empty for profile-level cases) |
| `bsky_verified` | `valid`, `none` or `unknown` |
| `account_created_at`, `post_created_at` | ISO timestamps |
| `handle_history` | Previous handles, `\|`-separated |
| `target_entity` | Registry id of the identity involved |
| `expected_label` | One of the three labels, `none`, or `ambiguous` (excluded from metrics) |
| `case_category`, `annotation_rationale` | Case type and the reason for the gold label |
| `bluesky_moderation_label` | `impersonation`, `none`, `unchecked`, or `n/a` for synthetic |
| `annotator_1_label`, `annotator_2_label`, `adjudication_note` | Annotation record |
