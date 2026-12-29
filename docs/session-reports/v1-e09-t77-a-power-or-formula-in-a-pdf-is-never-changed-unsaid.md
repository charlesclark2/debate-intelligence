# Session report: v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid

| | |
|---|---|
| Task | `v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid` — A power or a formula in a PDF is never lost or changed without a word |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t77-a-power-or-formula-in-a-pdf-is-never-changed-unsaid` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## The study

Read only, with no request. The dev article store and the two golden folders hold **38 different PDFs**. The prod store has none. PDFs are
named here by the first four characters of their SHA-256.

I opened no held-out card, label or score. The PDFs behind `ld-007` and `pf-014` were read as pages, like the other 36.

### 1. The cause on pypdf 7.4.2

It still holds. Made-up PDFs, one per way of raising the "8" of 10⁸:

| How the page raises it | What our reader gives | Named |
|---|---|---|
| The pen moves up, smaller type | `108` | no |
| The font's own rise, smaller type | `108` | no |
| Either, with no smaller type | `108` | no |
| The pen moves up and a little to the right | `10 8` | no |
| A stacked fraction, 25 over 48 | `25 48` | no |
| An ordinal's `th`, a lowered number | `4th`, `CO2`, as they should be | |

* The spec's `10 8` came from the wider gap in its example, not from moving the pen. On exact widths pypdf 6.21.2 gives `108` too.
* **pypdf drops the font's rise altogether**, and it hides a move that comes with no change of type size. The new reader has to look for
  both itself.
* No stored PDF uses the font's own rise. It is built and tested on made-up PDFs only.

### 2. Raised numbers on the stored PDFs

I read every one that is not after a word or punctuation, and every one the rule writes or names.

| What it stands after | Written with `^` | Named | Left alone |
|---|---|---|---|
| 10 | 49 | 10 | 0 |
| Another number | 0 | 12 | 16 |
| A year, a day, a label, a price | 0 | 17 | 0 |
| Brackets around a sum | 3 | 8 | 1 |
| Other brackets | 0 | 14 | 24 |
| A symbol | 0 | 0 | 0 |
| One letter or a sign | 0 | 18 | 3 |
| A word or punctuation | 0 | 0 | 3,566 |
| **All** | **52** | **79** | **3,610** |

* **The 52 written are all powers.** 49 are powers of ten and three are squares of a sum. They are in 7575 (25), 6687 (21), bf48 (3),
  1395 (2) and e699 (1).
* **The 79 named** are 46 notes, 32 powers and one part of a stacked fraction.
* **The 44 left alone that are not after a word** are notes, or parts of tables and citations.
* Ordinals' endings, stars and daggers are not numbers, and are left alone: 415 of them.

### 3. The rule

A raised number is one whose line sits 0.12 to 0.85 of the type size above the text before it, in smaller type, or in the same type if it
touches that text and is at least 0.3 up.

* **Written with `^`** only when all of this holds:
  * It touches 10, a decimal, brackets around a sum, or a symbol.
  * It has a sign, as in `10^-6`, or it is a whole number from 2 up that cannot be one of the document's notes.
  * It can be a note when the notes do not count up in order, when a line on its page or the next opens with its number, or when it falls
    in the count of notes around it.
* **Left alone** when it goes on the document's count of notes, or stands after a word or punctuation. This is `v1-e09-t75`'s own rule.
* **Left as it is, and named,** in every other case after a number, a bracket, a symbol, a letter or a sign.

**Its two kinds of error, on all 38 PDFs:**

| Error | Count |
|---|---|
| A note written as a power | **0 of 52** |
| A power not written, but named | 32 of 84 |
| A power neither written nor named | 0 found |

The 32 are powers the page does not settle: seven `R²` in 1395 and two in e699; eleven in e699 whose font gives a raised 2 as `%`; four in caa6,
which numbers its notes out of order; five in 7575, where a note has the same number nearby; two sums in 1395; and one 10⁰ in 6687.

**One guard costs two of them.** A note's text can open the page after its number, so the rule looks there too. Without that, two more
10⁴ in 7575 would be written. I kept the guard, because a note written as a power must be 0.

### 4. Stacked formulas

There are **10, in 2 of the 38 PDFs**: seven in e699 and three in 7575.

* **By place alone they cannot be told apart.** Text over text beside other text matches about 14,600 places, most of them tables.
* **By their bar they can.** The rule asks for a drawn bar no more than an em wider than what is over and under it, both centred on it, and
  text beside it at its height. It is wrong **0 times** on the 38 PDFs. The nearest wrong one, an underlined list item, has a bar 5.7 ems too wide.
* **One of the ten has no bar:** a sum with its limits. The rule cannot see it.

So a stacked formula with a bar is named, and never written. One with no bar is not found.

### 5. The cards already cut

35 of the 203 cards in the dev store are cut from PDFs. The list is made with the finished check: see [the coach's list](#the-coachs-list).

### How the four conditions came out

| Condition | Result |
|---|---|
| (a) No note's number is written as a power | **Holds.** 0 of 52, read by hand |
| (b) Nothing but raised numbers changes | **Holds.** Reading a page this way gives the same text, byte for byte, on 38 of 38. The finished reader is compared again below |
| (c) What the page does not settle is left and named | **Holds.** 79 named, none guessed |
| (d) No choice the coach has not made | **Holds.** The sentences of `v1-e09-t75` are enough |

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
