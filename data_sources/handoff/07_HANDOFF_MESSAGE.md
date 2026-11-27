# Team message (English)

Hi everyone! I've organized the Member 1 data collection and annotation handoff for Assignment 3. The package includes 150 real Bluesky posts retrieved through the public API, the enriched metadata, a reviewer-ready CSV, 19 impersonation report/warning leads, reference-profile leads, an annotation protocol, a source-check log, and the enrichment/validation scripts.

Important distinction: the 150 posts are real, but they are **not** 150 verified impersonation cases. Many posts are by authentic accounts or are reports *about* impersonation. There are currently no independently confirmed positive impersonator-author examples, and the ground-truth fields intentionally remain blank pending independent review.

Could Member 3 confirm the expected CSV fields and whether the labeler classifies the post author/account or the post content? Could Member 2 independently review the candidate cases and agree on the annotation rubric? We'll need corroborated positive cases or a clearly separated synthetic stress-test set before computing meaningful precision and recall.

For now, please use `01_data_for_annotation.csv` for review and `00_original_data_enriched.csv` as the unmodified API output. `06_DATA_STATUS_AND_HANDOFF.md` explains every file and the remaining steps.
