# Session report: v1-e09-t41-cites-come-from-the-page-that-states-them

| | |
|---|---|
| Task | `v1-e09-t41-cites-come-from-the-page-that-states-them` — A cite comes from the page that states it: arXiv papers, report PDFs, and authors the model may not overwrite |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t41-cites-come-from-the-page-that-states-them.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t41-cites-come-from-the-page-that-states-them` |
| Session status | PARTIAL: ruled on 2026-12-24; being built |

## Summary

The proposal was ruled on by the PM on 2026-12-24: P1 to P9 as recommended, and the sources of the second
evaluation set stay out of this public repository. This report therefore names cases by number only. The key,
the gold and the first draft of this report, with the sources, are on the operator's Mac, outside every checkout.

## What the replay showed

Method: scratch scripts outside the repo, with the network blocked, read the local dev store without writing
to it. They ran today's harvester on the stored bytes of the 13 pages behind the coach's 14 cards of 2026-12-23.

| Cases | Kind of page | Cause confirmed |
|---|---|---|
| 05, 07 | arXiv HTML | The page states no author in any form the harvester reads. Case 07's date was an "Accessed" date from its reference list, found by htmldate. |
| 06 | repository record | The names were replaced with link text. The harvester's byline reader made that candidate, and the model picked it by number, which nothing checked. |
| 09 | arXiv abstract page | The page also gives a journal DOI, so Crossref supplied the journal version's authors, name and date. The model went back to the preprint's authors and date, and the journal's name stayed. |
| 13 | arXiv PDF | The file's `/Author` property names someone page 1 does not. |
| 11 | report PDF | No title or author property. Page 1 has the title in its largest type and a "By" line. Its month was missed because it is in capitals. |
| 10, 12 | news sites | The cXense tag names the right authors and JSON-LD does not. It was also right on a third stored page. |

## The rulings (PM, 2026-12-24)

| Question | Ruling |
|---|---|
| P1 | A field code reads from an arXiv abstract page is verified, when the platform retrieved both pages and the abstract page states the link's own arXiv id. |
| P2, C2 | The publication is `arXiv:<id>`, never the journal, with no DOI lookup. The date is the first submission's only. |
| P3 | Abstract pages are kept in a store beside the Crossref cache. No snapshot changes. |
| P4 | The model may drop a verified author without naming anyone new. The result is unverified. |
| P5 | The cXense tag outranks JSON-LD for authors, below Crossref. |
| P6 | "Last, First" names are turned round when a cite is printed. The stored value does not change. |
| P7 | A PDF's `/Author` is used only when page 1 states that surname. |
| P8 | `cite.choose` stays at 1.0.0. The scorer gains `--model-mode fill`. |
| P9 | arXiv cites for students' web cuts are a later task. |
| P10, C6 | The sources stay out of the repository. The gold stays on the Mac, and CI does not score the set. |
| C3 | More than ten authors print as the first plus "et al." |
| C4, C5 | Settled, in the private gold. |
| C1 | Open: the coach still has to confirm the marked values that are not from arXiv. No final score on this set until then. |

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
