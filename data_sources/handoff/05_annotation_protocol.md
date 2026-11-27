# Annotation protocol (draft for team approval)

**Unit of analysis:** The candidate author account, with attached post as additional context. `positive` requires a deceptive identity claim about an identifiable reference person or organization; `negative` needs evidence of legitimate identity or lack of deceptive representation in the available context; `ambiguous` when evidence is insufficient.

## Before assigning a label

1. Open the record's `source_url`; inspect author handle, display name, bio and original post. Note the time of inspection.
2. Record the *specific real person/organization* allegedly impersonated and its reference handle or authoritative identity source.
3. Check claims of official affiliation, copied logos/avatars and suspicious links. Name/avatar similarity alone does **not** prove impersonation.
4. If the post **reports another account** engaging in impersonation, annotate the *reporting post* as `report_of_impersonation` for source-topic analysis, **not positive** for actor-level impersonation. To evaluate the alleged perpetrator, collect a separate profile/post record for that other account.
5. Respect clearly disclosed parody, satire, fan accounts and pseudonymity. Evaluate disclosures in both name and biography as required by the course proposal.
6. `positive`: independently corroborated direct misrepresentation of identity; `negative`: independently corroborated legitimate identity or explicit non-deceptive use; `ambiguous`: insufficient or conflicting evidence.
7. Store a short `annotation_reason`, independent `evidence_url`, and reviewers' IDs/date. Do not mark `positive` based on a third party's allegation alone.
8. Reviewers A and B annotate separately; adjudicate disagreements. Do not include ambiguous cases in binary metrics without a prespecified rule.

## Statistical warning

150 authentic posts that mostly come from established publishers cannot reliably estimate the recall of a system designed to detect impersonators: you need actual positive examples. Identity-level classification also requires avoiding account leakage when splitting datasets.
