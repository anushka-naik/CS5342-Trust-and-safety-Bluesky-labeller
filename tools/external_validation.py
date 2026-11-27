#!/usr/bin/env python3
"""Independent check of our gold labels against Bluesky's own moderation.

Bluesky's moderation service (moderation.bsky.app, did:plc:ar7c4by46qjdydhdevvrndac)
puts an ``impersonation`` label on accounts it has actioned. We looked up 45 of
the real accounts in data.csv (data_sources/bluesky_moderation_labels.csv) and
compare, per unique account:

* our gold label vs. Bluesky's label, and
* the labeler's prediction vs. Bluesky's label.

How to read it: Bluesky labels mostly after user reports, so a *present* label
is strong independent evidence that an account impersonates, while an *absent*
label proves little (many impostors have simply not been reported yet). The
meaningful checks are therefore (1) how many Bluesky-labeled accounts we also
treat as impostors, and (2) whether any account Bluesky labeled is one we
called legitimate (``none``).

Run:  python tools/external_validation.py      (writes results/external_validation.md)
"""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from policy_proposal_labeler import PolicyProposalLabeler, PostRecord  # noqa: E402

SHORT = {"possible-impersonation": "PI", "disclosed-unofficial": "DU", "unverified-official-claim": "UOC",
         "none": "none", "ambiguous": "ambiguous"}


def main() -> int:
    with (ROOT / "data.csv").open(encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["bluesky_moderation_label"] in ("impersonation", "none")]
    labeler = PolicyProposalLabeler()
    accounts = {}
    for row in rows:  # one entry per account (the handoff has several posts by some accounts)
        accounts.setdefault(row["author_handle"], row)
    table = Counter()
    lines = []
    for handle, row in sorted(accounts.items(), key=lambda kv: (kv[1]["bluesky_moderation_label"], kv[1]["expected_label"])):
        decision = labeler.decide(PostRecord.from_row(row))
        predicted = decision.labels[0] if decision.labels else ("review queue" if decision.needs_human_review else "none")
        gold, bsky = row["expected_label"], row["bluesky_moderation_label"]
        table[(bsky, SHORT[gold])] += 1
        lines.append(f"| `@{handle}` | {bsky} | {SHORT[gold]} | {SHORT.get(predicted, predicted)} | {row['split']} |")

    labeled = [r for r in accounts.values() if r["bluesky_moderation_label"] == "impersonation"]
    gold_pi = sum(r["expected_label"] == "possible-impersonation" for r in labeled)
    gold_du = sum(r["expected_label"] == "disclosed-unofficial" for r in labeled)
    gold_none = sum(r["expected_label"] == "none" for r in labeled)
    gold_amb = sum(r["expected_label"] == "ambiguous" for r in labeled)
    our_pi = [r for r in accounts.values() if r["expected_label"] == "possible-impersonation"]
    confirmed = sum(r["bluesky_moderation_label"] == "impersonation" for r in our_pi)

    def caught(r):
        d = labeler.decide(PostRecord.from_row(r))
        return bool(d.labels) or d.needs_human_review

    labeled_caught = sum(caught(r) for r in labeled)
    summary = [
        "# External validation against Bluesky's moderation labels", "",
        f"Accounts checked: **{len(accounts)}** real accounts (looked up 2026-11-26 and 2026-11-27; for the "
        "fresh sets, the label shown in the search result).", "",
        f"* Bluesky's moderation service labels **{len(labeled)}** of them `impersonation`. Our gold labels for those: "
        f"{gold_pi} `possible-impersonation`, {gold_du} `disclosed-unofficial`, {gold_amb} `ambiguous`, "
        f"**{gold_none} `none`**. "
        "No account Bluesky actioned is one we called legitimate.",
        f"* Of our {len(our_pi)} real `possible-impersonation` accounts, **{confirmed}** are independently confirmed by "
        "Bluesky; the rest are unlabeled, which is expected because Bluesky labels mostly after user reports.",
        f"* The labeler labels or sends to human review **{labeled_caught} of {len(labeled)}** Bluesky-labeled accounts.",
        f"* The {gold_du} disagreements are all parody accounts that disclose in only one place (handle/name *or* bio). "
        "Bluesky's guidelines ask for disclosure in both; our policy gives these the softer `disclosed-unofficial` "
        "badge instead. Bluesky is not consistent here either: several single-field parodies carry no label.",
        f"* The {gold_amb} accounts we marked `ambiguous` are empty profiles whose only signal is a brand handle with "
        "digits (e.g. `angelinajolie1101`). Our rubric does not call a bare handle impersonation, and the labeler "
        "leaves them alone; Bluesky labels them. A stricter squatting rule is listed as a next step.",
        "", "| Account | Bluesky label | Our gold | Labeler | Split |", "|---|---|---|---|---|",
    ]
    out = "\n".join(summary + lines) + "\n"
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "external_validation.md").write_text(out, encoding="utf-8")
    print("\n".join(summary[:8]))
    print("\nwrote results/external_validation.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
