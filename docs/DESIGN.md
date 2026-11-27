# Design: components, challenges and what each one taught us

The labeler is a pipeline of components. Each challenge below forced one of them,
and the ablation measures what each contributes: every preset in
`ABLATION_PRESETS` (`policy_proposal_labeler.py`) adds one component to the one
before it, and `python evaluate.py` reproduces the table (`results/ablation.csv`,
`results/ablation_test.png`, `results/generalisation_fresh.png`).

Numbers are `possible-impersonation` precision / recall.

| Preset | Adds | Test P / R | Innocent accounts flagged (test) | Fresh-2 P / R (held out) |
|---|---|---|---|---|
| `exact-name` | Exact display-name match against the registry | 0.34 / 0.82 | 61 | 1.00 / 0.78 |
| `lookalike` | Lookalike matching: confusable skeletons, typo and brand + generic handles, near names | 0.28 / 0.97 | 95 | 0.52 / 0.89 |
| `exclusions` | The policy's exclusions: authentic DID or domain, verification, disclosure as its own label, victims' reports, `unverified-official-claim` | 0.88 / 0.97 | 5 | 0.64 / 0.89 |
| `risk-score` | Weighted risk score: bio copy, official claims, scam cues, links, invisible and mixed-script characters, punycode, churn; review band | 0.97 / 0.79 | 1 | 0.89 / 0.44 |
| `profile-cues` | Blank-profile clones, numbered staff squats, scam overrides a disclosure, overlay marks, misspelt and CJK disclosures, official-domain words | 1.00 / 0.92 | 0 | 0.92 / 0.61 |
| **`full`** | Extended cues: multilingual and informal disclosures, two-edit typos on long stems, official URLs as bait, short-bio copies, non-Latin text around a name; threshold 0.50 | **1.00 / 0.95** | **0** | **0.92 / 0.67** |

The exact-name baseline looks strong on fresh-2 only because fresh-2 is small and
its impostors mostly copy a celebrity's name exactly; on test it flags 61 innocent
accounts. The last column is the one we trust most (challenge 4).

## Challenge 1: the starting data had no impersonators
**Problem.** The handoff's 150 real posts contained 0 confirmed impersonators,
and many were victims *reporting* impersonation.
**Decision.** The unit of judgement is the **author account**, not "a post about
impersonation", and **report context is an explicit exclusion** so a victim's
"someone is impersonating me" is never used against them. To get positives we
searched the public API for each protected identity (`searchActors`) and found 31
real impostors among 191 lookalike accounts; synthetic cases are kept in a separate
source that is always reported apart.

## Challenge 2: matching is easy, deciding is hard
**Problem.** Lookalike matching alone catches almost every impersonator but makes
precision *worse* (0.34 → 0.28 on test): every parody, fan account, bridge,
employee ("Andy Bruce (Reuters)") and the real accounts themselves match.
**Decision.** The exclusions are written into the policy, then the code:
DID/domain authenticity, Bluesky verification, disclosure (multilingual and
handle-only), affiliation patterns and the report-context rule. Disclosed accounts
get their own informational label instead of silence, because Bluesky truncates
bios and hides the disclosure. Precision rises to 0.88.

## Challenge 3: what counts as "enough" evidence
**Problem.** With exclusions alone, 5 innocent accounts on test are still accused,
e.g. PEI's local newspaper *The Guardian* and the pun account "Washington Posts".
**Decision.** Resemblance and deception cues are weighted and summed; a display
name alone (0.40) is not enough. Scores between 0.40 and the threshold go to a
**human review queue** (A2's two-reviewer step) instead of being labeled.
**Trade-off we accept.** The exclusions-only preset has a higher test F1 (0.93 vs
0.87 for the core risk score), but a false accusation harms a real person, while
a miss can still be caught in review.

**Red team.** We then wrote 24 adversarial cases to break the core risk score
(`tools/generate_redteam_cases.py`). It made 0 false accusations and missed 5:
a one-word "parody" bio on a credential-phishing account; spaced letters "N P R"
and combining overlays "C̷N̷N̷"; a fake "Bluesky Verification" account; the domain
embedding `katiephang-substack.com`; and a Japanese "(ファン)" fan disclosure. These
became the **profile cues**: a scam cue overrides a token disclosure, overlay marks
count as a homoglyph, a copied name on a blank profile adds a `blank_profile_clone`
cue, official-domain words are used in handle segmentation, and CJK fan markers
joined the lexicon. The full labeler gets 24/24, but because these cases shaped the
design, the red team is a robustness check, not a held-out estimate.

## Challenge 4: does it generalise to accounts nobody has looked at?
**Problem.** Dev and test come from the same search queries for the same 15
identities, so a good test score could still be overfitting to those queries.
**Method.** We collected two **fresh** sets for identities whose lookalikes were not
in the main collection. For each: collect with `searchActors`, label every account
with the DATA.md rubric, write the file's SHA-256 (`data_sources/*.sha256`), freeze
the labeler, then score once. `test_fresh_sets_match_their_fingerprints` checks the
files were not edited afterwards.

**Fresh-1** (165 accounts, 18 identities such as Mark Hamill, Binance, Ledger and ABC
News) showed the gap: the core risk score fell from 0.79 recall on test to **0.26**,
and the profile cues reached 0.53. Its misses fell into five classes:
1. *Disclosures in other languages or informal English*: "fã site", "Club de Fans",
   "biggest fan", "(fake acct)", "fictional MUN simulation", "no está afiliado".
2. *Crypto-wallet phishing*: Ledger clones with two typos (`ledgrlivwalet`) whose bios
   cite the real `ledger.com/start` as bait.
3. *Display-name copies on blank profiles* (`Mark Hamill` on `m-arkbsky`).
4. *Same-name organisations* (Politicon, "The Atlantics", a person named Stephen V. King).
5. *Registry sub-brands* ("NASA Earth" is real; "thenasaearth" with a blank bio is not).

Classes 1 to 3 became the **extended cues**, as general rules rather than
case-specific patches: a multilingual disclosure lexicon, two-edit typos only for
stems of 10+ letters, an official-URL-as-bait cue, removing non-Latin text around a
Latin name before matching, and short-bio copy matching. Classes 4 and 5 need
knowledge the registry does not have, so they are left to the review queue. The
threshold of 0.50 was chosen on all development data pooled (dev, test, red team,
fresh-1): P 0.97, R 0.90; 0.55 lost about 2 points of recall for under 1 point of
precision.

Because fresh-1 shaped the extended cues, it is development data for the full
labeler. **Fresh-2** (64 accounts for Taylor Swift, Coinbase, Angelina Jolie,
ProPublica, Lizzo and Google) was collected and fingerprinted after the labeler was
frozen and scored once (`results/fresh2_protocol.md`):

| Preset | PI precision | PI recall | Label or review | DU recall | Accuracy |
|---|---|---|---|---|---|
| `risk-score` | 0.89 | 0.44 | 0.89 | 0.53 | 0.72 |
| `profile-cues` | 0.92 | 0.61 | 0.89 | 0.53 | 0.77 |
| **`full`** | **0.92** | **0.67** | **0.89** | **0.67** | **0.82** |

The gains are real but smaller on new data than on the data that motivated them:
recall on fresh-2 is 50% higher than the core risk score's, at higher precision, and
**89% of fresh-2 impostors are labeled or queued for a human**.

## Challenge 5: are our own labels right?
**Problem.** Our gold labels were drafted by us, so the evaluation is only as good as
our judgement.
**Response.** We compared them with the `impersonation` labels Bluesky's own
moderation service shows on 273 real accounts (`tools/external_validation.py`).
Bluesky labels 20; our gold labels for those are 13 impostors, 4 disclosed parodies
and 3 ambiguous empty squats, and **none legitimate**. The 4 disagreements are
parodies that disclose in only one field: Bluesky's guidelines want both name and
bio, while our policy accepts one clear disclosure and answers with the
`disclosed-unofficial` badge. We keep our rule (a badge is proportionate, and Bluesky
applies its own rule inconsistently) and list a strict mode as a next step. The
check also resolved one ambiguous row (R076) whose truncated bio hid a parody
disclaimer.

## Bugs found by error analysis and tests
* **Digit serials hid squats.** `blueskysupport4705`, `mrbeast61`, `cnn-news-24` had
  zero resemblance because the confusable map turned "4705" into letters.
  Fix: also match the handle with trailing digit runs removed.
* **"Official merch drop!" read as an official-account claim.** Fix: "starts/ends with
  official" patterns apply to display names only.
* **Fuzzy matches beat exact ones.** `nintendoamerica` (the stem itself) scored as a
  typo of `nintendona`, and a two-edit match on the longer stem `nintendoofamerica`
  could outrank an exact one. Fix: the closest match wins, then the longest stem,
  then exact over fuzzy. Found by unit tests; no label or review decision changed.
* **Substring domains.** `stephenking.com.br` matched the official `stephenking.com`.
  Fix: whole-domain matching.
* **Annotation error.** R172 relabelled (DATA.md §4).

## Performance
Profiling showed time going to range-scanned invisible-character checks,
re-normalising the word list on every call, and full edit-distance matrices.
Caching pure functions, a linear "within one edit" check and a bounded, early-exit
"within k edits" check (both fuzz-tested against the full distance) give about
**4 ms per decision** with 51 identities (`results/metrics.json`).

## What the full labeler still gets wrong (fresh-2, left unfixed)
* *Name copy plus a short bio of its own* ("Angelina Jolie", "life fast, die tomorrow").
  Score 0.40, so it goes to review, not a label: a real namesake looks the same.
* *Third-person fan and news pages in Portuguese* ("Galeria de fotos da Taylor Swift"):
  the disclosure is grammatical (talking *about* her), not a keyword.
  Next: a third-person detector.
* *Lures without a strong lookalike*: `lizzobeetiing` ("private page... follow up fans"),
  a fake Coinbase help desk (`coinbasebalance`). Next: romance and support-scam cues.
* *False accusations are near-names*: "Taylor Swift News" (a media-literacy account) and,
  on dev, `@boogie`, one letter from "google" plus a link, exactly at 0.50.
  Next: short stems need more than one typo plus a link.
* *Empty brand+digit squats* that Bluesky's moderators label (`angelinajolie1101`); our
  rubric marks them ambiguous. Next: an optional strict squatting rule.
