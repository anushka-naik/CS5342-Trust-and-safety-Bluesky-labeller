# Fresh-2: the held-out estimate

Fresh-2 is 64 real accounts for six protected identities whose lookalikes had not been
sampled before (Taylor Swift, Coinbase, Angelina Jolie, ProPublica, Lizzo, Google).

| Step | When (UTC) | Record |
|---|---|---|
| Labeler frozen (rules, lexicons, weights, threshold 0.50) | 2026-11-27 03:00 | |
| Accounts collected with `searchActors` and labelled with the DATA.md rubric | 2026-11-27 03:01 to 03:04 | `data_sources/fresh2_lookalike_candidates.csv` |
| File fingerprinted, before any run | 2026-11-27 03:04 | SHA-256 `40214de0…44d4` in `data_sources/fresh2_lookalike_candidates.sha256` |
| Scored once, every preset | 2026-11-27 03:05 | `results/errors_fresh2.md`, `results/ablation.csv` |

No rule, word list, weight or threshold was changed in response to fresh-2.
The decisions from that run (case id, label, review flag for all 64 accounts) have the
SHA-256 fingerprint

    7701a599314705c5a1b804df06ff7915a451afc0282a18ae887ee31df6ca98dc

and `tests/test_pipeline.py::test_fresh2_decisions_match_the_frozen_run` checks that the
submitted code still produces exactly those decisions.
