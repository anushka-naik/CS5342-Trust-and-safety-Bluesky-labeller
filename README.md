# Bluesky impersonation labeler: CS 5342 Assignment 3

**Group 5:** Melody Huang (yh2353), Heloise Wu (pw532), Huiying Zhan (hz764), Anushka Naik (an645)

An automated moderator for **deceptive impersonation** on Bluesky, built from
our Assignment 2 policy proposal. It looks at a post's author account and
returns one of three hedged labels:

| Label | Meaning |
|---|---|
| `possible-impersonation` | Looks like a protected person/organisation (lookalike handle, copied name or bio) with enough deception evidence, no disclosure, and is not the real or a verified account. |
| `disclosed-unofficial` | Mimics a protected identity but discloses parody / fan / bot / mirror / unofficial status. An informational badge that surfaces a disclosure Bluesky's UI often truncates. |
| `unverified-official-claim` | Says it is "official", but has no domain handle and no Bluesky verification. Informational. |

Every decision comes with an **evidence trail** (`--explain`) listing each
signal and its weight. Policy: [`docs/POLICY.md`](docs/POLICY.md).

## Results at a glance (51 protected identities)

`possible-impersonation` (the accusatory label) on each split:

| Split | Scored | Precision | Recall | Labeled or sent to review | Accuracy (4 labels) |
|---|---|---|---|---|---|
| **fresh-2: new identities, collected after the labeler was frozen, scored once** | 60 | **0.92** | **0.67** | **0.89** | 0.82 |
| test (same collection as dev) | 202 | 1.00 | 0.95 | 1.00 | 0.99 |
| fresh-1 (new identities; also used to design the extended cues) | 143 | 0.90 | 0.74 | 0.89 | 0.87 |

Fresh-2 is the honest estimate for accounts nobody has looked at
([`results/fresh2_protocol.md`](results/fresh2_protocol.md)). The ablation shows why we
measured it: the core risk score alone reaches 0.79 recall on test but only 0.44 on
fresh-2; the profile and extended cues raise that to 0.67 at higher precision
([`docs/DESIGN.md`](docs/DESIGN.md), challenge 4).

**Independent check:** of 273 real accounts whose Bluesky moderation label we saw,
Bluesky labels 20 `impersonation`; **none of them is an account we called
legitimate**, and the labeler labels or queues 17 of the 20 (`tools/external_validation.py`).

Also: synthetic only P 1.00 / R 0.98; red team 24/24 (a robustness check, see DESIGN.md).
About 4 ms per decision, 2 MB peak memory, 0 network calls offline (over 16M accounts/day on one core in the 10k scale test).
Full numbers: `results/metrics.json`.

---

## Quick start (no installs needed)

Requires **Python 3.9+**. The labeler and evaluation use only the standard
library. `pytest` and `matplotlib` are optional (tests, charts).

```bash
cd bluesky-impersonation-labeler

# 1. Label one account offline and see why
python policy_proposal_labeler.py --handle kateiphang.bsky.social \
    --display-name "Katie Phang" --bio "Truth-Teller | Independent Journalist and Trial Lawyer" --explain

# 2. Run the labeler on the held-out test split (the demo script)
python test_labeler.py                       # every case, gold vs predicted
python test_labeler.py --show errors --explain

# 3. Reproduce every number in the report (about 1 to 2 min): metrics, ablation, threshold sweep, efficiency, charts
python evaluate.py

# 4. Stress test: emit ~530 label events (dry run) + 10,000-account scale test (about 5 min)
python stress_test.py                        # add --accounts 2000 for a quick run

# 5. Unit + integration tests (140 tests, about 3 s)
python -m pytest -q

# 6. Independent check of our labels against Bluesky's own moderation labels
python tools/external_validation.py
```

Live mode (needs internet; read-only public API, no login):
```bash
python policy_proposal_labeler.py --url https://bsky.app/profile/kateiphang.bsky.social/post/3lxnkxsagdk2x --explain   # real impostor
python policy_proposal_labeler.py --url https://bsky.app/profile/nytimes.com --explain                                # the real NYT
python test_labeler.py --split test --live --limit 15     # re-fetch real cases and label them
python stress_test.py --live 20                            # measure HTTP calls/latency per post
```
Emitting real labels needs `pip install atproto python-dotenv` and a `.env`; see
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md). The default emitter is a dry run that writes
`results/emitted_labels_dryrun.jsonl`.

## Files

### Implementation
| File | Purpose |
|---|---|
| `policy_proposal_labeler.py` | **Main labeler.** `PolicyProposalLabeler` with `moderate_post(url)` (starter-code interface, live) and `moderate_record(record)` (offline); `decide()` returns a `Decision` with labels, risk score and evidence. Also `LabelerConfig` (defaults = the deployed labeler), `ABLATION_PRESETS` (`--preset`), and a CLI. |
| `signals.py` | One function per detection signal: handle and display-name resemblance, bio copy, disclosure, report context, official claims, scam cues, suspicious links, invisible characters, mixed scripts, punycode, identity churn. |
| `identity_text.py` | Unicode tools: confusable "skeletons" (wari064 = wario64, Cyrillic Т = T), invisible-character detection that allows emoji joiners and flags, mixed-script detection that never penalises non-Latin names, punycode, handle parsing, edit distance. |
| `reference_registry.py` | Loads the protected-identity registry and decides authenticity (DID, official domain or subdomain). |
| `bluesky_client.py` | Read-only public API client (standard library) for live mode: profile, post, PLC handle history; counts HTTP requests. |
| `label.py` | Emitters: `DryRunEmitter` (JSONL) and `OzoneEmitter` (real `emitEvent` via atproto, lazy import); `label_post()` helper as in the starter code. |
| `config/reference_identities.csv` | 51 protected identities: names, aliases, handle stems, canonical DID, official domains, real bio, evidence. |
| `config/lexicons.json` | Editable phrase lists (keys ending `_profile` / `_extended` belong to those components, so the ablation can switch them off): disclosure (multilingual), negations, official claims and exclusions, scam cues, report language, generic words, redirect domains, bridge suffixes. |

### Data
| File | Purpose |
|---|---|
| `data.csv` | **The dataset: 674 annotated cases** (570 real, 80 synthetic, 24 red team) with gold labels, rationales and a dev/test/redteam/fresh1/fresh2 split. Schema below. |
| `build_dataset.py` | Rebuilds `data.csv` from `data_sources/` (deterministic, split by account DID). |
| `data_sources/handoff/` | Member 1's original handoff: 150 API-retrieved posts, leads, protocol, enrichment script (unchanged). |
| `data_sources/handoff_ground_truth.csv` | Our gold labels for the 150 handoff posts. |
| `data_sources/real_lookalike_candidates.csv` | 191 real accounts found via `searchActors`, with gold labels and rationale. |
| `data_sources/fresh1_lookalike_candidates.csv`, `fresh2_lookalike_candidates.csv` | The two fresh sets (165 and 64 real accounts for identities not in the main collection), each with a `.sha256` written before the labeler ran on it. |
| `data_sources/synthetic_cases.csv`, `redteam_cases.csv` | Generated by `tools/generate_synthetic_cases.py` and `tools/generate_redteam_cases.py`. |
| `docs/DATA.md` | Collection method, annotation rubric, adjudication, split design. |

### Evaluation and tests
| File | Purpose |
|---|---|
| `test_labeler.py` | Starter-style runner: label each case, compare with gold, optional `--live` and `--emit`. Used for the video demo. |
| `evaluate.py` | All metrics (per-label P/R/F1, accuracy, bootstrap CIs, confusion matrix, by source/category), error reports with evidence trails, component ablation on dev/test/fresh1/fresh2, threshold sweep, efficiency, charts (incl. `generalisation_fresh.png`). |
| `stress_test.py` | Dry-run emission of every positive decision (532 events), 10k-account scale test, optional live network test. |
| `tests/` | 140 pytest tests: profile and extended cues on real accounts (`test_profile_and_extended_cues.py`), fingerprints of the fresh sets and the frozen fresh-2 decisions, Unicode tools, each signal, every policy rule (`test_policy.py`), dataset integrity and no account leakage, live mode with a fake network and with **real API responses replayed** (`test_live_replay.py`, `fixtures/live_api_replay.json`), emitters, and a regression guard on the reported metrics. |
| `tools/external_validation.py` | Compares our gold labels and the labeler's predictions with the `impersonation` labels Bluesky's own moderation service shows on 273 real accounts (`results/external_validation.md`). |
| `data_sources/bluesky_moderation_labels.csv` | Those Bluesky moderation labels (looked up 2026-11-26 and 27). |
| `tools/agreement.py` | Cohen's kappa for an optional human double-annotation pass. |
| `results/` | Generated outputs: `metrics.json`, `predictions.csv`, `errors_{dev,test,redteam,fresh1,fresh2}.md`, `fresh2_protocol.md` (how the held-out set was sealed and scored), `ablation.csv`, `threshold_sweep.csv`, `stress_test.json`, charts (`*.png`), `emitted_labels_dryrun.jsonl`. |

### Docs
`docs/POLICY.md` (policy, ABC analysis, 10 in/out-of-scope examples) ·
`docs/DESIGN.md` (design decisions, challenges, ablation, red-team findings) ·
`docs/DATA.md` · `docs/DEPLOYMENT.md` · `docs/VIDEO_SCRIPT.md` (timed script, one section per speaker) · `Group5_A3_Report.pdf` (the 2-page report) · `Group5_A3_Slides.pdf` (presentation slides)

## `data.csv` schema
`case_id` (C = handoff, R = collected real, F = fresh-1, G = fresh-2, S = synthetic, T = red team), `source`,
`is_synthetic`, `split` (dev/test/redteam/fresh1/fresh2), `url`, `post_uri`,
`author_handle`, `author_did`, `author_display_name`, `author_bio`, `post_text`,
`bsky_verified` (valid/none/unknown), `account_created_at`, `post_created_at`,
`handle_history` (|-separated), `target_entity` (registry id), `expected_label`
(one of the three labels, `none`, or `ambiguous`; ambiguous rows are excluded from metrics),
`case_category`, `annotation_rationale`, `bluesky_moderation_label`
(impersonation / none / unchecked / n/a for synthetic), `annotator_1_label`,
`annotator_2_label`, `adjudication_note`.

## How it works (one paragraph)
For each record the labeler (1) stops if the account is **authentic** (registry
DID, official domain) or **Bluesky-verified**; (2) scores **resemblance** to each
protected identity: handle stem match (exact / brand+generic words / typo / homoglyph,
via confusable skeletons), display-name match (exact / homoglyph / brand+generic /
near), and copied bio (shared word 4-grams); (3) checks **context**: disclosure
(multilingual, negation-aware, handle and bridge aware) and whether the post is a
report about impersonation (then post text is ignored); (4) adds **deception cues**:
official claims, scam phrases, lookalike or redirect links, invisible characters,
mixed scripts, punycode, identity churn, new account, and profile-shape cues
(blank-profile clones, numbered staff-handle squats, official URLs used as bait); (5) picks a label:
disclosed → `disclosed-unofficial` (unless strong scam cues override it);
risk ≥ 0.50 → `possible-impersonation`; 0.40 to 0.50 → human review queue (no label); an official claim with no protected
identity → `unverified-official-claim`.

## Extending it
* **Protect a new identity:** add a row to `config/reference_identities.csv`
  (prefer DID + official domain as evidence) and run `python -m pytest`.
* **New phrase or language:** edit `config/lexicons.json`; add a case to
  `tests/test_signals.py`.
* **New signal:** write a `*_signal` function in `signals.py` returning a `Signal`,
  add its weight to `DEFAULT_WEIGHTS`, call it in `_deception_cues`, and add tests.
* **Tune:** change `LabelerConfig` (weights, `impersonation_threshold`,
  `review_floor`) and re-run `evaluate.py --split dev`. Keep `test` and fresh-2 for the
  final number, and collect a new fresh set before claiming an improvement on new data.
