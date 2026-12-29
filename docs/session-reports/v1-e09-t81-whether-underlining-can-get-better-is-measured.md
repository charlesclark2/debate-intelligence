# Session report: v1-e09-t81-whether-underlining-can-get-better-is-measured

| | |
|---|---|
| Task | `v1-e09-t81-whether-underlining-can-get-better-is-measured` — Whether underlining can still get better is measured on the longer cuts, starting with a free count |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t81-whether-underlining-can-get-better-is-measured.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t81-whether-underlining-can-get-better-is-measured.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t81-whether-underlining-can-get-better-is-measured` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## Step 1: the rule, written before the count

**The question.** If a sentence were underlined only when at least two of three saved answers mark it, would the
underlining be closer to the coach's?

**What gain counts, ruled by the PM on 2026-12-28.** The vote is worth a recording later only if all four hold, against
the mean of the three single answers on the same cuts:

1. The mean underlining F1 is at least 0.03 higher, with precision and recall read by sentence as the committed reports do.
2. The mean recall is no more than 0.02 lower.
3. F1 on LD cards is not lower.
4. The gain does not rest on one card: with the best card left out, F1 is still higher.

If one fails, asking the model several times is ruled out. The rule does not change after a figure is seen.

**How I read it, settled before any figure of this count existed:**

* **The answers.** Samples 4 to 6 of `card.markup` 2.2.0 on Sonnet 5.6 at medium, with whole sentences and the second
  question, on version 3's dev cards. Each must first replay to its committed report.
* **The cards.** A card counts only when its three samples hold the same cut, compared by the characters they hold. With
  fewer than 15 cards the count stops.
* **"By sentence as the committed reports do".** Those reports grow every underline to its whole sentence and then score
  its characters, so the four conditions are read that way. The coach often underlines part of a sentence, so I also give
  precision and recall counted in sentences, where a sentence is the coach's when any of it is underlined. That second
  reading decides nothing. If it would give another verdict, it goes to the PM as a question.
* **The listed further findings stay in.** `v1-e09-t54` left 28 sentences out of some of its figures. The committed reports
  do not, so this count does not.
* **A mark.** An answer marks a sentence when its underlining touches any word of it. The vote underlines that sentence whole.
* **A refused answer** marks nothing and scores 0, as in the committed reports. If only its markup was refused, its card
  still counts, and both other answers must agree for a sentence to be underlined. A refused selection has no cut, so its
  card does not count.
* **The mean of the single answers.** Each answer is scored alone, F1 included. A card is the mean of its three, and every
  card counts the same.
* **Rounding.** Each difference is taken from the unrounded means, rounded to three decimals, then held against its limit.
* **The best card** is the one whose F1 the vote raises most.
* **Longer cards** are `v1-e09-t54`'s 14, where the coach's own cut has 412 words or more. The others are shorter.
* **Condition 3 is read however many LD cards are left.** A row of fewer than 8 cards is still called no result by itself.

**What I had already seen.** `v1-e09-t54`'s report counts sentences marked by at least two of the three samples, on all 27
cards. It gives no F1 for a vote and no comparison with the single answers.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
