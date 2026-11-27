# Bluesky Impersonation Labeler

An explainable, registry-based labeler that flags **deceptive impersonation** on
Bluesky. Built for CS 5342 / INFO 5320 (Trust and Safety), Assignment 3.

**Group 5:** Melody Huang (yh2353), Heloise Wu (pw532), Huiying Zhan (hz764), Anushka Naik (an645)

## Overview

The labeler judges a post's author account against a registry of 51 protected
people and organisations and emits at most one hedged label:

| Label | Applied when |
|---|---|
| `possible-impersonation` | The account resembles a protected identity (lookalike handle, copied name or bio), shows enough deception evidence, does not disclose, and is not the real or a verified account. |
| `disclosed-unofficial` | The account mimics a protected identity but discloses parody, fan, bot, mirror or unofficial status. |
| `unverified-official-claim` | The account claims to be "official" with no domain handle and no Bluesky verification. |

Every decision includes an **evidence trail** listing each signal and its weight
(`--explain`). The full policy is in [docs/POLICY.md](docs/POLICY.md).

## How it works

1. **Authenticity.** The real account (registry DID or official domain) and Bluesky-verified accounts are never labeled.
2. **Resemblance.** Handle, display name and bio are compared with each protected identity: exact, brand + generic word, typo and homoglyph matches (confusable skeletons such as `0`→`o` and Cyrillic letters).
3. **Context.** Multilingual, negation-aware disclosure detection; posts reporting impersonation are never held against the victim.
4. **Deception cues.** Official claims, scam phrases, lookalike or redirect links, invisible characters, mixed scripts, punycode, handle churn, account age and profile-shape cues.
5. **Decision.** Risk ≥ 0.50 → `possible-impersonation`; 0.40–0.50 → human review queue (no label).

## Results

`possible-impersonation` performance by split:

| Split | n | Precision | Recall | Labeled or queued | Accuracy (4-class) |
|---|---|---|---|---|---|
| **Fresh-2** (held out: new identities, scored once) | 60 | **0.92** | **0.67** | **0.89** | 0.82 |
| Test | 202 | 1.00 | 0.95 | 1.00 | 0.99 |
| Fresh-1 (new identities) | 143 | 0.90 | 0.74 | 0.89 | 0.87 |

Fresh-2 is the honest estimate of performance on unseen accounts
([protocol](results/fresh2_protocol.md)). Of 273 real accounts checked against
Bluesky's own moderation labels, Bluesky marks 20 as impersonation; none of them
were called legitimate in our gold labels, and the labeler labels or queues 17.

Offline, a decision takes about 4 ms with 2 MB peak memory and no network calls.
Full metrics are in [results/metrics.json](results/metrics.json); the analysis is in
[docs/DESIGN.md](docs/DESIGN.md) and the [report](Group5_A3_Report.pdf).

## Getting started

Requires **Python 3.9+**. The labeler and evaluation use only the standard library;
`pytest` and `matplotlib` are optional.

```bash
pip install -r requirements.txt   # optional: tests and charts

# Label one account and show the evidence
python policy_proposal_labeler.py --handle kateiphang.bsky.social \
    --display-name "Katie Phang" --bio "Truth-Teller | Independent Journalist and Trial Lawyer" --explain

# Run on the test split (gold vs. predicted)
python test_labeler.py --show errors --explain

# Reproduce all reported metrics, ablation and threshold sweep (~1 min)
python evaluate.py

# Stress test: dry-run label emission and scale test
python stress_test.py --accounts 2000

# Run the test suite
python -m pytest -q
```

**Live mode** (read-only public API, no login):

```bash
python policy_proposal_labeler.py --url https://bsky.app/profile/kateiphang.bsky.social/post/3lxnkxsagdk2x --explain
python test_labeler.py --split test --live --limit 15
```

Emitting real labels through Ozone requires `atproto`, `python-dotenv` and a `.env`
file; see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md). By default, labels are written
as a dry run to `results/emitted_labels_dryrun.jsonl`.

## Extending

- **Protect a new identity:** add a row to `config/reference_identities.csv` (prefer DID and official-domain evidence).
- **Add a phrase or language:** edit `config/lexicons.json`.
- **Add a signal:** implement it in `signals.py`, register its weight in `DEFAULT_WEIGHTS` and add tests.
- **Tune:** adjust `LabelerConfig` and evaluate on dev only (`python evaluate.py --split dev`). Keep test and fresh-2 for final numbers.

## Documentation

- [Policy](docs/POLICY.md): scope, definitions and examples
- [Design](docs/DESIGN.md): design decisions, ablation and error analysis
- [Data](docs/DATA.md): collection, annotation, splits and `data.csv` schema
- [Deployment](docs/DEPLOYMENT.md): running as a live Ozone labeler
- [Report](Group5_A3_Report.pdf) · [Slides](Group5_A3_Slides.pdf)
