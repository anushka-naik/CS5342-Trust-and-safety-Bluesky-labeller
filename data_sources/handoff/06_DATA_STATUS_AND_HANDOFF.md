# CS 5342 Assignment 3 — Member 1 Handoff

## Status
**Ready for team handoff, NOT finished ground-truth benchmark.** This package was assembled from the user's locally API-enriched CSV and prior review sheets. No fresh live Bluesky API checks were performed during this consolidation.

## Counts (programmatically checked)
- API-retrieved posts: **150/150**; original file reports complete post text for **150/150**.
- Unique source URLs: **150**; distinct author DIDs: **56**.
- Report/warning leads extracted: **19**.
- Reviewer/adjudicated `policy_ground_truth`: **0/150**; all **150** remain blank by design.
- Confirmed positive impersonator-author records: **0**.

## Review categories — NOT final truth labels
- impersonation_report_source: 19
- identity_claim_to_check: 10
- context_or_negative_candidate: 117
- parody_or_disclosure: 4

## Contents and intended use
- `00_original_data_enriched.csv`: original 150 API-enriched posts returned by the user's Python run. **Raw source of truth**; preserve unchanged.
- `01_data_for_annotation.csv`: normalized 150-row reviewer worksheet with blank label columns. **Send to Member 2 for independent review and Member 3 for input-schema alignment.**
- `02_impersonation_leads.csv`: 19 reported/warning incidents; not verified perpetrator examples.
- `03_externally_checked_sources.csv`: 6 selective source checks with caveats; these checks do not constitute full review of 150 records.
- `04_reference_profiles_unverified.csv`: 18 reference profile leads from the earlier collection; not a validated canonical identity dataset. Confirm current DID/handle and authoritative website before use.
- `05_annotation_protocol.md`: proposed policy interpretation and independent double-labeling workflow.
- `enrich_from_bluesky_api.py`: original API enrichment code. Reads initial link file, **not** a complete impersonation classifier or labeler.
- `validate_dataset.py`: offline validation utility for this handoff, requiring standard Python only.
- `07_HANDOFF_MESSAGE.md`: ready-to-send English message to teammates.

## What Member 1 has completed
1. Collected the source URL list and successfully fetched 150 posts via Bluesky API on a local computer.
2. Preserved API post content, author DID, handles, bio and metadata.
3. Performed content-topic triage and extracted report leads, separating reporting authors from alleged impersonators.
4. Prepared an annotation protocol and reviewer-ready worksheet with supporting evidence fields.

## What is NOT finished
1. No direct, independently corroborated positive suspect-account examples in this corpus.
2. No independent pair of reviewers has assigned and adjudicated 150 actor-level ground-truth labels.
3. `reference_profiles` has not been fully checked against official identity evidence.
4. These real posts are heavily skewed toward mainstream publishers/official content; they are not a balanced or representative detection benchmark.

## Required next work and owner
- **Member 1 + Member 3**: confirm unit of analysis (author-account vs post) and required CSV schema. The assignment's CSV-fed post moderation interface must be respected.
- **Member 1 + Member 2**: independently review candidate negatives, annotate clear cases, resolve disagreements, leave unknowns `ambiguous`/out of binary evaluation.
- **Team**: acquire verified suspect account evidence; if unavailable, add disclosed *synthetic positive stress tests in a separate file* (teacher permits synthetic) rather than falsely claiming real positives.
- **Member 2**: compute precision/recall only after an independently adjudicated test set exists and is split by account, not random repeated posts.

## Important interpretation
**An actual post reporting impersonation is not itself impersonation.** Label definitions must make explicit whether the system labels posts *about* impersonation or the suspected perpetrator's account. `api_status=retrieved` demonstrates successful retrieval, not verification of a claimed identity or of a policy violation.
