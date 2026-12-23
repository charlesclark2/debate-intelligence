# Session report: v1-e09-t37-the-golden-set-has-a-version-2

| | |
|---|---|
| Task | `v1-e09-t37-the-golden-set-has-a-version-2` — The golden set has a version 2, with five held-out cards repaired |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t37-the-golden-set-has-a-version-2.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t37-the-golden-set-has-a-version-2.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t37-the-golden-set-has-a-version-2` |
| Session status | COMPLETE: every criterion passes. The pull request's CI must be green before the merge <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The golden set is at version 2, version 1 is frozen, and no tool compares a score across the two.** All five
repairs are in, and everything is built and tested. On 2026-12-23 the coach confirmed all five cards and the operator
ran the render check, which closes ac2, so the Goal is Succeeded.

* **The committed reports are untouched.** `git diff origin/dev -- tests/evals/baselines` is empty. All 11 that
  replayed before still do, now against the frozen version 1.
* **The gate refuses a comparison across versions,** and has one way past it: a promotion that moves only the
  baseline. No card change can reach `main` until that promotion, which needs a recording of about $2.04.
* **Rescored:** `ld-007`'s repair raises underline recall for all 21 saved answers, by 0.06 to 0.60. `pf-001`'s
  changes little. That is the labels' effect, not a model's.
* **`v1-e09-t18` can record once this merges.** Its recording block needs no change. Its comparison block needs one
  ([below](#what-v1-e09-t18-must-use)).

## Build, step 1: the repairs

Ruled on 2026-12-22: Q1 to Q11 all A, with conditions. The spec on this branch carries them.

**The first four:** `ld-007`, `pf-001`, `pf-003` and `pf-021`, applied by a new command,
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

## Build, step 2: the versions

**The replacement, `ld-019`, is in, and `ld-011` is retired.** It has 429 words, the nine approved underlines, the
cite as the coach approved it, and `selection_origin: tool-cut`. The team file's cite had a cutter's mark inside its
closing bracket, where the importer's own rule does not look. It is removed, and the `repair` command refuses a cite
with one there.

| Part | What was built |
|---|---|
| Q1: version 1 | `golden_sets/version-1/`: offsets, needs, snapshot digests, split and types. No evidence text, no cite. `test_golden_versions.py` holds the three files byte for byte |
| Q2: the list | `golden_sets/versions.json`: both digests of each version, and `current`. `golden_set_digest()` is `v1-e09-t18`'s, unchanged. `GOLDEN_SETS` now reads this file, because the gate must read the same list and cannot import the module |
| Q3: names | `__golden-2` after the split's name and before `__sample-N`. The harness refuses an unlisted set, and refuses to write over another version's report |
| Q4: the reports | `--as-recorded` and the paired comparison read the version a report was scored on |
| Q6: the gate | Refuses a candidate not on the head's current set and split, and a baseline on another version. The baseline-only promotion is the way past |
| Q8: the floors | `golden_set_version` (none means 1) and `ruled: {by, date}`. Floors of another version are shown, not applied, and stop a card change |
| Q9: the cite set | Reads the frozen version 1, and `cite_gold.json` says so. A replay reproduces the committed deterministic report exactly |
| ac5's figure | Reports and comparisons on version 2 print held-out selection F1 without `ld-019`, "for information only" |
| ac6 | `tests/evals/card_spans/label_effect.py`, and [`docs/data/golden-set-versions.md`](../data/golden-set-versions.md) |

**CI now sees a label change.** Before this task it called 11 reports reproducible whatever the labels said. A committed
card that `versions.json` does not list now fails a test.

### What `v1-e09-t18` must use

* **Its recording block (block 2): no change.** Its own check reads `version 2` from this branch, and the harness
  names the reports by itself. `--reuse` with `v1-e09-t17`'s answers asks card.select again only for `pf-003`,
  `pf-021` and `ld-019`.
* **The names it will write:**
  `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-4` (then
  5 and 6), and the same with `card.markup-2.0.0`.
* **Its comparison block (block 3) needs `__golden-2` in `Z`,** or it looks for files that are not there:

```zsh
T=${HOME}/.debate-intelligence/t18-spans-by-id
A="card.select-1.4.0+card.markup"
Z="claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample"
B=(); for N in 4 5 6; do B+=(--baseline ${T}/reports/${A}-1.1.0__${Z}-${N}.json --candidate ${T}/reports/${A}-2.0.0__${Z}-${N}.json); done
uv run --frozen scripts/compare_card_span_reports.py --markup-formats --detail ${T}/detail --snapshots ${HOME}/.debate-intelligence/golden-snapshots "${B[@]}"
```

* It compares its new samples with each other only. A comparison with `v1-e09-t17`'s committed reports is refused:
  they are version 1's.

### Tests shown failing first

| Tests | Red run | Why it failed |
|---|---|---|
| The frozen version and the list | 5 failed | The repaired cards' digest was not version 1's |
| Versions in reports, the comparison and ac5 | 14 failed | A version 2 run wrote over the version 1 report |
| The gate | 50 failed | Against a gate that enforced nothing: a label-only change passed |
| The labels' effect | 3 failed | With its three guards removed |

**19 planted breaks, 19 caught,** each at an assertion about the refusal: 12 in the gate and the `compare` command, 7
in the harness, the comparison and the report. They include comparing across versions, a card change riding with the
baseline, a provider left out of the match, a missing card, an edited old version, floors of another version applied,
and the tool cut kept in ac5's figure.

## Proposal

As written before the rulings. Where a ruling differs (`ld-019`'s season is 2026-27), the ruling is what was built.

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
| `the-golden-set-has-a-version-2` | Done | |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the PM rules on the proposal before any code | PASS | Proposal in `b6166d4`; Q1 to Q11 ruled 2026-12-22; first code in `4805dda` |
| ac2: the five repairs are in the fixtures | PASS | **The coach confirmed all five cards as they appear in Word** (`ld-007`, `pf-001`, `pf-003`, `pf-021`, `ld-019`; 2026-12-23). **The operator ran** `label_golden_card.py --render-expected --check` → `rendered and compared 31, differ 0, not rendered 0` (2026-12-23). 31 of 31 cases verified and reproduced; the golden, scrub and split tests pass |
| ac3: versions, digests and refusals | PASS | `test_golden_versions.py`, `test_golden_versions_in_reports.py`, `test_compare_evals_golden_versions.py`, each shown failing first (above) |
| ac4: every committed report replays or is pinned | PASS | `--as-recorded` on the 11: `this replay reproduces …` 11 times, in 28 s. The other 20 keep their pinned reasons. The diff against `origin/dev` for `tests/evals/baselines` is 0 lines. `config/promoted.yaml` keeps naming the version 1 report (Q7 A) |
| ac5: the tool cut is recorded and the extra figure printed | PASS | `ld-019/case.json` has `selection_origin: tool-cut`; report and comparison tests, shown failing first |
| ac6: rescoring, and the recordings still needed | PASS | `python -m tests.evals.card_spans.label_effect --card ld-007 --card pf-001`: 21 saved answers for each card, each reproducing its committed counts first. [The page](../data/golden-set-versions.md) has the change per card and the recordings with costs |
| Node: Golden set version 2 tests pass | PASS | `pytest tests/golden tests/evals/card_spans tests/scripts -k "golden or card_span or compare_evals"` → `1111 passed in 41.35s` |

### Checks run

By the PM's rule for this task, only the test files for the changed code were run here, slow ones included.

| Check | Result |
|---|---|
| `tests/golden`, `tests/evals`, the four `tests/scripts` files and the six `debate_core` files that read this code, with `-m "not live"` | `1959 passed in 21.78s` |
| `tests/docs`, `tests/specs`, `tests/config` | `462 passed in 5.18s` |
| `ruff format --check .`; `ruff check .` | `2526 files already formatted`; `All checks passed!` |
| `pyright`, whole project | `0 errors, 0 warnings, 0 informations` |
| `lint-imports` | `24 kept, 0 broken` |
| `scripts/validate_specs.py` | `OK: 777 files, 42 epics, 712 tasks, 23 releases` |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions`, `check_thin_handlers.py` | OK |
| `compare_evals.py gate`, `origin/main` against this branch | `Prompt promotion: pass`, nothing compared, with the note that `main`'s baseline is version 1's |

**Left to the pull request's CI:** `scripts/affected_tests.py` chooses 316 of 909 test files for this branch, and 250 of
them were not run here. No application code under `packages/` changed. They are:

* 51 in `tests/scripts`, 35 in `tests/smoke`, and 15 in `tests/architecture`, `tests/cli`, `tests/fixtures`,
  `tests/infrastructure` and `tests/integration`;
* 56 in `packages/debate_cli/tests`, 88 in `packages/debate_core/tests` and 5 in `packages/debate_workers/tests`.

CI must be green before the merge.

## Files changed

| Path | Change |
|---|---|
| `tests/fixtures/golden_cards/` | Four cards repaired, `ld-011` out, `ld-019` in, `INDEX.md`, and the README's versions and exception |
| `tests/evals/card_spans/golden_sets/` | New: `versions.json` and the frozen `version-1/` |
| `tests/evals/card_spans/` | `golden_set.py`, `corpus.py`, `report.py`, `runner.py` (one line), `split.json`, `card_types.json`; new `label_effect.py` and two test files; two test files updated |
| `scripts/compare_evals.py` | The versions, the baseline-only promotion, the floors' version and ruling |
| `scripts/run_card_span_eval.py`, `scripts/compare_card_span_reports.py` | Read a report's own version; names; refusals; ac5's figure |
| `scripts/import_golden_card.py`, `scripts/golden_snapshots.py` | The `repair` command; the `selection_origin` key |
| `scripts/run_cite_eval.py`, `tests/evals/cites/` | The cite set reads version 1 and says so |
| `config/promoted.yaml` | A comment only |
| `docs/data/`, `docs/runbooks/prompt-promotion.md` | The new page, the committed-reports page, and how the baseline moves |
| `tests/golden/`, `tests/scripts/` | Tests for the repair command and the gate |
| The spec and this report | The rulings, the two added paths, the digest's wording |

## Deviations from the spec

* **The digest does not cover the split** (the PM's note of 2026-12-22). The spec on this branch says so.
* **The session made the renders and ran the rescoring;** the spec gives both to the operator. Both are offline and give
  the same result every time. The operator has since run the render check, with 0 differing.
* **`GOLDEN_SETS` is read from `versions.json`,** not written in `golden_set.py` as the last instruction says. Q2 A
  rules the file, and two lists could disagree. `golden_set_digest()` itself is unchanged.
* **`config/eval_thresholds.yaml` did not change.** I wrote a comment and `golden_set_version: 1` into it, and the gate
  then failed this branch against `main`: a diff that touches that file and any card prompt needs `coach-approved`, and
  `v1-e09-t18`'s new prompt is in the same promotion. I took it out. No key means version 1, and the runbook explains both keys.

## Decisions and assumptions

* **The frozen cases keep each article's public URL and digests,** which scoring needs to load the saved copy. They hold no
  evidence text and no cite.
* **The gate also runs on a change to `versions.json` or `split.json`,** so a promotion that changes only the labels is
  seen and noted.
* **"Failed card" in a baseline-only promotion** means one refused or with unsupported text.
* **A baseline-only promotion also compares the inference profile and region,** which a card promotion ignores: "exactly"
  is the ruling's word.
* **A frozen version's extraction miss is not counted,** because its Word files were not kept. The comparison says so.

## Operator follow-ups

The render check and the coach's confirmation of the five cards are done (2026-12-23, ac2).

**Merge order.** This merges before `v1-e09-t18` records anything.

No recording is needed now. The ones version 2 will need, with costs, are on
[the page](../data/golden-set-versions.md#recordings-version-2-still-needs).

## Follow-up work

* **A rewritten promoted report is not noticed by the gate.** If a pull request edits the bytes of the report `main`
  already names, at the same path, the gate calls the state unchanged. That was so before this task. A plain byte check
  would fail today, because `v1-e09-t25` added one run key to that file on `dev`. For the PM to place in `v1-e09`.
* **`v1-e09-t39` makes version 3.** The [corpus README](../../tests/fixtures/golden_cards/README.md#the-set-has-versions)
  has the steps, and `repair` and `label_effect.py` can be used again.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Reviewed from the report. All six criteria pass, ac2 by the coach's confirmation of the five cards and the operator's render check of 2026-12-23 (31 compared, 0 differ). The task closes complete.

* **Q1 to Q11 are built as ruled.** Version 1 is frozen, the committed reports are untouched, and the gate, the harness and the comparisons refuse to mix versions.
* **The deviations are accepted:** the digest leaves the split out, as ruled; `GOLDEN_SETS` read from `versions.json`, which Q2 A rules; the session's own renders and rescoring, since both repeat exactly; `eval_thresholds.yaml` unchanged, where no key means version 1.
* **The rescoring is the labels' effect.** It is not read as a model's gain anywhere.
* **The full test set is left to CI,** which must be green before the merge.
* **`v1-e09-t18` resumes after this merges,** with `__golden-2` in its comparison block as given here. It records on no Wednesday.
* **The PM files** the gate not noticing a rewritten promoted report at the same path (E09, P3).
