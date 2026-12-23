# Session report: v1-e09-t37-the-golden-set-has-a-version-2

| | |
|---|---|
| Task | `v1-e09-t37-the-golden-set-has-a-version-2` — The golden set has a version 2, with five held-out cards repaired |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t37-the-golden-set-has-a-version-2.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t37-the-golden-set-has-a-version-2.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t37-the-golden-set-has-a-version-2` |
| Session status | PARTIAL: ruled 2026-12-22 (Q1 to Q11 all A); four of the five repairs are in; the fifth's cite is approved; waiting for `v1-e09-t18`'s code on `dev` <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Four of the five repairs are in the fixtures.** The fifth is built and its cite approved. It, and everything
on the shared files, waits for `v1-e09-t18`'s code on `dev`. No committed report, config file or shared file has
changed. The points below are the proposal's, as ruled on 2026-12-22.

* **The approved text matches its sources.** Every stretch was found once at the place it names, and both word
  counts (399 and 429) are right. Two things need the coach: a footnote inside `ld-007`'s last sentence (Q10), and
  the replacement card's event and cite (Q11).
* **Version 1 can be kept usable.** The 11 committed reports that replay today would still replay, against a frozen
  copy. Without one, comparisons of two version 1 reports that hold `ld-011` would stop working.
* **The gate needs a new step.** As it stands, once `split.json` changes no version 2 baseline can ever reach
  `main`: the first one would be compared with version 1's and refused (Q6).
* **Cost:** about $0.14 for dev's current baseline, and about $2.04 for prod's, which can wait (Q7).

## Build, step 1: the repairs

Ruled on 2026-12-22: Q1 to Q11 all A, with conditions. The spec on this branch carries them.

**In the fixtures:** `ld-007`, `pf-001`, `pf-003` and `pf-021`, applied by a new command,
`import_golden_card.py repair`. It reads the approved text from a file outside the repository, finds
each stretch exactly once or refuses the whole file, and writes only words the card or the saved page
already holds. The labels and renders were then made by the existing commands.

| Card | Result |
|---|---|
| `ld-007` | 3 underlines: the first paragraph's, and the 2 added. 2 removed. 30 words appended after an omission mark, the footnote skipped, the stray hyphen kept, not underlined |
| `pf-001` | 8 underlines removed, nothing else changed |
| `pf-003` | starts 59 words earlier, at its paragraph's first word; new tag; underlining unchanged |
| `pf-021` | 399 words; the 7 approved stretches and nothing else; new tag; its highlights inside the new cut unchanged |

* The other 27 cards' files did not change by a byte.
* `label_golden_card.py --render-expected --check`: `rendered and compared 31, differ 0, not rendered 0`.
* `import_golden_card.py check --snapshots`: 31 of 31 verified, 31 of 31 reproduced, `clean`.
* `tests/golden`, `tests/evals/card_spans`, `tests/evals/cites` and `test_compare_evals.py`: 1016 passed.
* **Names and marks.** None of the four cites changed. `pf-021`'s ending is one the coach ruled the
  cite's own text (`v1-e09-t22`, 2026-12-17), so it stays.
* The session made the renders. They are the same bytes every time, so the operator can confirm them
  with the `--check` command above.

**Not in yet:** `ld-011`'s retirement and its replacement, `ld-019`. The replacement was built in a
scratch copy: 429 words, the 9 approved underlines, no highlights, `selection_origin: tool-cut`.

* **The cite is approved** (coach, 2026-12-22), exactly as shown to them. The team file's cite had a
  cutter's mark inside its closing bracket, where the importer's own rule does not look; it is removed.
  The command refuses a cite with one there.
* **What holds it:** the swap changes `split.json` and `card_types.json`, which must name exactly the
  corpus's cases, and version 1's reports need the old ones. So it goes in with the frozen version 1,
  after the sync.

**Found on the way: CI does not see a label change.** `test_which_committed_reports_reproduce_from_this_checkout`
compares repair schemas and cuts, never the golden labels, so it still calls 11 reports reproducible. On
this branch the replay of the 1.2.0 Sonnet 5.6 held-out report exits 2, because `pf-003` and `pf-021` now
ask different questions. The frozen version 1 fixes the replay. The pin will also check the set each
report was scored on, so that CI fails on this in future.

## Proposal

### Already settled by the PM, 2026-12-22

* `v1-e09-t18` owns `golden_set_digest()` in `tests/evals/card_spans/golden_set.py`. It covers the tag, article,
  selection, underlining and card types. This task writes no second one.
* The split keeps its own digest, `run.split_digest`. A comparison is refused when either digest differs. This
  replaces the spec's wording that one digest also covers the split.
* **Merge order:** `v1-e09-t18`'s code merges first, with `--partial` and no recordings. This task then syncs, uses
  its function and merges. Only then does `v1-e09-t18` record.

A report that names no golden set is version 1.

### Part 1: freezing and naming

**Q1. Where is version 1 kept?**

* **A (recommended).** A folder, `tests/evals/card_spans/golden_sets/version-1/`, with three files:
  * `cases.json`: what scoring reads of each of the 31 cases (need, snapshot digests, offsets). About 100 KB, with no
    evidence text and no cite.
  * `split.json` and `card_types.json`: byte-for-byte copies, so the split digest stays the one all 31 reports record.

  A test holds the folder to version 1's digests. Whoever makes version 3 freezes version 2 the same way.
* **B.** A full second copy of the fixtures, Word files included. It adds 62 Word files that no score reads.
* **C.** No copy; version 1 is a git commit. Then comparing two version 1 reports fails here, because `ld-011` has no
  card type any more. The tests that hold `v1-e09-t36`'s result do exactly that.

**Q2. Where is each version's digest listed?** The gate runs with PyYAML alone, so it cannot import
`golden_set.py` or compute a digest.

* **A (recommended).** One small file, `golden_sets/versions.json`, with each version's golden set and split digests.
  `golden_set.py` reads its list from it instead of from a constant, and the gate reads the same file. A test checks
  the last entry against the committed cards. This is the only edit to `v1-e09-t18`'s module.
* **B.** Keep the constant. The gate then compares only what the two reports say, and cannot see that both were scored
  on a set older than the head's. A label-only change, as in `v1-e09-t39`, would slip through.

**Q3. What are version 2 reports called?** Today a version 2 report of an old configuration takes the same file name as
its version 1 report, and a replay would overwrite it.

* **A (recommended).** The name gains `__golden-2`, and the harness refuses to write over a report of another set.
  Version 1 names stay as they are.
* **B.** A subfolder per version. The gate and the tests list one folder, so more code changes.

### Part 2: the committed reports

**Q4. What happens to the 31 reports?** 11 replay today. 6 of those hold held-out cards.

* **A (recommended).** `--as-recorded` reads the set a report was scored on, so all 11 still replay and reproduce
  against version 1. The other 20 stay records, for the two reasons already on their page. The comparison script also
  reads the reports' own set, so version 1 can still be compared with version 1.
* **B.** Pin the 11 as records too, replayable only from an old commit. Less code, but nothing committed could then be
  checked from `dev`.

No report is edited in either.

**Q5. Which saved answers are rescored for `ld-007` and `pf-001`?** All 21 reports that hold them have saved answers on
the operator's Mac whose scores match the committed rows. That includes prod's, which no longer replays, because
rescoring needs only the saved offsets.

* **A (recommended).** All 21. The table shows, per card, the same answer under the old and the new label. It is
  titled as the labels' effect, never a model's.
* **B.** Only the 6 that replay.

### Part 3: `config/promoted.yaml` and the gate

**What happens today.** The gate compares only when a card pin, route, repair prompt or the named report changes.

* A promotion that carries this task and nothing else for card selection passes, with nothing compared.
* Any later card promotion is refused, because `main`'s baseline was measured on the old split.
* Naming a version 2 report to fix that counts as a change, so it is refused too.

**Whichever way Q6 goes, the gate will:**

* refuse a candidate that was not scored on the head's current set and split;
* refuse to compare two reports when either digest differs, naming both versions. `compare_evals.py compare` and the
  paired comparison refuse the same way.

**Q6. How does `main` get a version 2 baseline?**

* **A (recommended). A baseline-only promotion.** It is allowed only when `main` and the head have the same card pins,
  routes and repair prompt, and only the named report changed, to one on the newer set. Nothing is compared across
  versions. Unsupported text must be 0, and the summary says the baseline moved and why. Any card change in the same
  promotion fails, so a new prompt needs a second promotion.
* **B. One promotion carries both.** The pull request brings a version 2 report of what `main` runs and one of the
  candidate. It is faster, but a pull request then supplies the baseline it is judged against, which the gate exists
  to prevent.

**Q7. When is prod's baseline recorded?** It needs all 30 cards again: card.select and card.markup 1.1.0 on Sonnet 4.6,
one sample. The version 1 report cost $2.04. Its saved answers cannot be reused, since its repairs carried an older
answer schema.

* **A (recommended).** When a card promotion is first planned. None is today, and `v1-e09-t39` would make a baseline
  recorded now out of date. Until then `promoted.yaml` keeps naming the version 1 report, which is still a true record
  of what was promoted.
* **B.** Now, so that a promotion never waits for it.

**Q8. Do the floors still hold?** Not for LD and PF. They were taken from version 1 less 5 points, and one card can move
an event's mean by more than that.

| Event | Cards | Changed | The most one card can move the mean |
|---|---|---|---|
| Policy | 7 | 0 | unchanged, so its floor would hold |
| LD | 9 | 2 | 0.11 |
| PF | 14 | 3 | 0.07 |

The LD row assumes the replacement is an LD card (Q11).

* **A (recommended).** `eval_thresholds.yaml` names the set its floors came from; none means version 1. The gate shows
  floors from another set but does not apply them, and refuses a card change until floors for the current set are on
  `main`. The PM rules on the new floors once the version 2 baseline exists. They can travel with it in Q6 A's
  promotion.
* **B.** Keep applying them. That judges version 2 scores by version 1.
* **C.** Drop the floors. The gate loses its only absolute quality rule.

### Part 4: the cite set

**Q9. Does the cite set move to version 2?** A cite score reads only the article's page and the hand-written gold. Four
of the five repairs change neither, so the two versions differ by one card: `ld-011` or its replacement.

* **A (recommended).** It stays on version 1, read from the frozen copy, and `cite_gold.json` says so. `ld-011` was
  retired for its card, not its page. The five committed cite reports stay comparable with new ones, and nothing is
  recorded or written.
* **B.** It follows the cards. The coach confirms one new gold entry, `cite.choose` needs one new held-out recording,
  and cite comparisons across versions need refusing too.

### The repairs

**What was checked.** Read-only, against the saved copies, in the corpus's own matching form (curly quotes and joined
letters such as "ff" count as the plain ones):

| Card | Stretches | Result |
|---|---|---|
| `ld-007` | 2 to add, 2 to remove | all found once, in the paragraphs named |
| `pf-001` | 8 to remove | all found. Two of the words also occur once each without an underline, so only one place fits. Five stretches stay |
| `pf-003` | start moves | 59 words are added, to the paragraph's first word |
| `pf-021` | new cut, 7 stretches | 399 words, exactly two whole paragraphs; all 7 found once |
| replacement | new card, 9 stretches | 429 words; all 9 found once; the selection is the tool's own cut, unchanged |

**Q10 (coach). `ld-007`'s last sentence is interrupted by a footnote.** In the saved PDF text, a 58-word footnote sits
between where the card stops and the sentence's last 30 words.

* **A (recommended).** Skip the footnote. The card shows an omission mark there, then the 30 words to the period, not
  underlined. One of them keeps a stray hyphen that the PDF reader left in it, because evidence is always the saved
  text's own characters.
* **B.** Leave the card ending where it does now.
* **C.** Run straight through, which puts the footnote in the card.

**Q11 (coach). Three things about the replacement card:**

1. **LD or PF?** Recommended: LD, as `ld-019`, season 2025-26, so each event keeps its count.
2. **The full cite,** as it should print. The approval gives only the short form and the link.
3. **The attestation.** Every case must say the coach cut or re-cut the card and reviewed it for names. Recommended: the
   coach confirms it as re-underlined and reviewed, `case.json` adds `"selection_origin": "tool-cut"`, and the corpus
   README records the exception.

**Worth knowing about that card:** its selection is the whole saved article, so a model that selects everything scores
1.0 on it. The figure ac5 asks for, held-out selection F1 without it, is what shows this.

**How they go in.** A new `repair` command in `import_golden_card.py` reads the approved text from a file outside the
repository and changes `team-card.docx`. The existing labeller then makes the offsets, so the check that offsets
reproduce the coach's card still holds. `v1-e09-t39` can use the same command. The replacement uses the copy of the
article saved on 2026-12-18, the one its tool cut was made from.

### Recordings still needed

Nothing is recorded by this task's session. Costs are the same cards' costs in the committed reports. The replacement
is an estimate: its article is a third the length of `pf-001`'s, which costs about $0.035 without a repair.

| Baseline | Cards | Samples | About |
|---|---|---|---|
| Dev's: card.select 1.2.0 on Sonnet 5.5 at high (`v1-e09-t36`'s sample 4) | `pf-003` $0.04, `pf-021` $0.07, the replacement $0.03 | 1 | $0.14 |
| Typed: card.select 1.4.0 (`v1-e09-t17`'s three samples) | the same three | 3 | in `v1-e09-t18`'s own recording |
| Prod's: 1.1.0 on Sonnet 4.6 | all 30 | 1 | $2.04 (Q7) |

A markup repair can add up to about $0.17 to a card. Sonnet 5.6's arms were not chosen, so nothing is needed for them.

### Paths to add to the spec

* `scripts/golden_snapshots.py`: it lists the keys `case.json` may have, so ac5's new key fails without it.
* `scripts/run_cite_eval.py`: only under Q9 A, to read the frozen set.

### Order of work after the rulings

1. The five repairs and their Word renders, which touch nothing `v1-e09-t18` changes.
2. Sync once `v1-e09-t18`'s code is on `dev`.
3. The frozen set, the refusals, the gate and ac5's figure, each with its tests shown failing first.
4. Rescoring, the `docs/data` page and the runbook, then the whole affected set.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-golden-set-has-a-version-2` | Not started | Waits for the rulings |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the PM rules on the proposal before any code | NOT RUN | The proposal is above; no ruling yet |
| ac2: the five repairs are in the fixtures | NOT RUN | Not built. The approved text was checked against the saved copies (see "The repairs") |
| ac3: versions, digests and refusals | NOT RUN | Not built |
| ac4: every committed report replays or is pinned | NOT RUN | Not built |
| ac5: the tool cut is recorded and the extra figure printed | NOT RUN | Not built |
| ac6: rescoring, and the recordings still needed | NOT RUN | Not built. 21 of 21 reports have matching saved answers |
| Node: Golden set version 2 tests pass | NOT RUN | Not built |

## Files changed

This report only.

## Deviations from the spec

* **The digest does not cover the split.** The PM's note of 2026-12-22 replaces the spec's wording.
* **Two paths are missing from the spec's list.** See "Paths to add to the spec".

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
