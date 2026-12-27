# Session report: v1-e09-t58-a-card-with-every-word-underlined-is-asked-again

| | |
|---|---|
| Task | `v1-e09-t58-a-card-with-every-word-underlined-is-asked-again` — A card that comes back with every word underlined is marked up once more by the model |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t58-a-card-with-every-word-underlined-is-asked-again.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t58-a-card-with-every-word-underlined-is-asked-again.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t58-a-card-with-every-word-underlined-is-asked-again` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**A card that comes back with every word underlined is now asked about once more in dev.** The PM turned it on there on 2026-12-26, after
the six second answers passed the rule and the coach saw both cards. Prod and the web worker still refuse the setting. ac1 to ac3 are closed. ac4,
prod's report and pin, is open and waits for `v1-e09-t67`.

* **The result, at the rule's limit:** five of six second answers leave words without underlining. `policy-015` went from 100% underlined to 38.9%, and `pf-010` from
  100% to 86.8% in two answers of three. The third is the only one above 90%, at 100%.
* **The coach says yes to asking again.** They would read `policy-015`'s second answer as it is, and see no difference on `pf-010`.
* **A job that runs out of time during the second question now delivers the finished first card.** The web's page does not yet say that every word is underlined: see
  [what ac4 still needs](#what-ac4-still-needs-in-order).
* **All 41 committed reports that replay still reproduce** with dev's setting on.
* **`v1-e09-t63` has nothing to record on dev because of it:** in `v1-e09-t39`'s three dev samples, none of the 81 cards came back with every word underlined.

The operator made the six calls, for about $0.10. The session made none. The phase stays `InProgress` for ac4.

## The result: six second answers, 2026-12-26

[`every_word_rule.py`](../../tests/evals/card_spans/every_word_rule.py) was run once on the six, and passed.

| Condition | Result |
|---|---|
| No unsupported text | 0 of 6 cards have any |
| Every kept answer passes the guard | 0 of 6 refused, and no answer needed a repair |
| At least five of the six leave words without underlining | 5 of 6 |

| Card | Answer | Underlined | Precision | Recall | Kept |
|---|---|---|---|---|---|
| `policy-015` | first | 100% | 0.545 | 0.399 | |
| | second, 1 | 38.9% | 0.848 | 0.242 | yes |
| | second, 2 | 38.9% | 0.848 | 0.242 | yes |
| | second, 3 | 38.9% | 0.848 | 0.242 | yes |
| `pf-010` | first | 100% | 0.113 | 0.508 | |
| | second, 1 | 86.8% | 0.130 | 0.508 | yes |
| | second, 2 | **100%** | 0.113 | 0.508 | no: the first is delivered whole, and `cut` says so |
| | second, 3 | 86.8% | 0.130 | 0.508 | yes |

**Above 90%, for the coach:** `pf-010`'s second answer 2, at 100%.

What the numbers do not show on their own:

* **There are two results here, not five.** The three answers on `policy-015` underline the same characters, and so do the two kept on `pf-010`.
* **`policy-015` lost underlining the coach has.** The second answer leaves its first 467 characters bare and underlines all the rest. The coach underlined 55% of
  the same text, some of it in the part left bare, so recall fell from 0.399 to 0.242.
* **`pf-010` hardly changed.** The second answer leaves out one sentence, the last. The coach underlined 11% of the same text.
* **Dev's own pair has not been asked.** All six are card.markup 2.0.0 on Sonnet 4.6, which is prod's. Dev marks up with 2.2.0 on Sonnet 5.6. None of
  that pair's 60 saved answers on the dev cards underlines every word, so there is none to ask about again.

Each second answer cost $0.014 on `policy-015` and $0.020 on `pf-010`, about $0.10 for the six against the $3.30 cap. All six reports reproduce with
`--as-recorded`.

**The coach's page** is on the operator's Mac, because it holds the article text:
`~/.debate-intelligence/t58-second-answers/coach-page/every-word-underlined-before-and-after.html`. For each card it shows the first answer, the second and the
coach's own underlining of the same text, says which answer underlined everything again, and asks seven short questions.

### The coach's answers, 2026-12-26

| Question | `policy-015` | `pf-010` |
|---|---|---|
| Would you read the first answer's underlining in a round? | After light trimming | After light trimming |
| Would you read the second answer's? | **As it is** | After light trimming |
| Which would you rather a student got? | **The second** | No difference |

"When every word of a card is underlined, should the tool ask the model once more?" **Yes.** They added no notes.

## What the PM approved

### 1. The note's words

The second question is the first request, unchanged, then a blank line and this
([`prompts/card/mark_again.md`](../../prompts/card/mark_again.md)):

> A previous answer to this request underlined every word of the card. A card has to choose what is read. Mark the card up again.

It names no share and holds nothing from the first answer or from any card.

### 2. The pass rule

Committed in [`every_word_rule.py`](../../tests/evals/card_spans/every_word_rule.py) before any recording. The six
second answers pass when all three hold:

1. No card has unsupported text.
2. Every kept answer passes the guard: no card is refused.
3. At least five of the six leave words without underlining.

It prints each second answer's share, precision and recall beside the first answer's. It refuses reports with
another cut, route, prompt version or golden set. The first answers it compares with:

| Card | First answer from | Underlined | Precision | Recall |
|---|---|---|---|---|
| `policy-015` | prod's cuts (`v1-e09-t55`) | 100% | 0.545 | 0.399 |
| `pf-010` | dev's cuts, sample 4 (`v1-e09-t18`) | 100% | 0.113 | 0.508 |

### 3. `ld-009`, sample 4, at no cost

card.markup 2.2.0 on Sonnet 5.6, all 20 dev cards replayed with the whole-sentence step and the new check on:

| | Underlined | Precision | Recall |
|---|---|---|---|
| As the model answered | 67% | 0.528 | 0.536 |
| After the step, as committed | 100% | 0.420 | 0.634 |
| With the check on | 67% | 0.528 | 0.536 |

The other 19 cards score exactly as in the committed whole-sentence report, and no card needed a second question. This run's report is not
committed: its name would put it among `v1-e09-t45`'s samples, which other pages list by pattern.

### 4. The recording and its cap

Six runs, one second question each, on Sonnet 4.6. Every first answer is reused.

| | A run | All six |
|---|---|---|
| Expected, if a second answer is as long as the first and needs no repair | $0.016 to $0.017 | about $0.10 |
| The budget guard's worst case: the question, then its one repair | $0.545 (`policy-015`), $0.547 (`pf-010`) | $3.28 |
| **The cap asked for** | **$0.55** | **$3.30** |

The worst case is all 16,384 output tokens on both calls, with ten long problems in the repair. The six cost
about $0.10.

### 5. A cut on the web, against its $0.75

Prod's route and prompts, from the promoted report's 30 cards and the saved requests of its 20 dev cards:

| | Today | With the second question |
|---|---|---|
| An average card | $0.064 | about $0.093 |
| The dearest card | $0.143 | at most about $0.22 |

* **It is made or skipped, never over.** The guard's worst case for the question is $0.26 to $0.34, so it is asked while the job has
  spent no more than about $0.41. Past that it is refused, and the first answer is delivered whole.
* **One article always has room** at these costs.
* **With three articles in a job, an extra call can crowd out a later one.** That needs several fully underlined, dear cards in one job. The
  measured rate on prod's cuts is 1 card in 30.

## The PM's rulings of 2026-12-26

1. **The note, the rule and the cap of $0.55 a run ($3.30 for the six) stand as written above.** None changes after the first recording.
2. **`card.mark_again` is in `evaluation_only`** in `config/promoted.yaml`. No pin, named report or dev setting changed.
3. **When a job's time runs out during the second question or its repair, the finished first card is delivered whole** and the coach is told that every word is
   underlined. Built since: see [when a job runs out of time](#when-a-job-runs-out-of-time).
4. **The six are reported with each one's underlined share,** and any above 90% is named for the coach, since the rule passes an answer with a single word left.

Later the same day, on the result:

5. **The check goes on in dev,** for whatever card.markup dev uses, in dev's profile only.
6. **ac4 comes in this order:** the time limit now; prod's report after `v1-e09-t67`, on version 3; the pin after that report passes the gate, with its own go.
7. **This branch merges after the promotion and before `v1-e09-t39`.**

## When a job runs out of time

A web job starts no model call with under two minutes left before minute 14, and cuts off one still running then. Either used to lose a finished card if it happened
during the second question. Now the first card is kept whole, and the job ends as done. A first call that runs out of time still ends the cut, as before.

* **How:** the job's `CutTookTooLong` is now a kind of `OutOfTimeError`, which the selector treats as it treats a refusal by the budget.
* **What it costs:** a question cut off part-way may still be billed, so that job's cost is recorded as unknown, as for any call cut off.
* **What the coach is told:** the card's result says that every word is underlined, and `cut` prints it. **The web's job record and page do not carry it yet.** Nothing on the web can reach this today.

## Dev, with the setting on

* **Committed reports:** all 41 that replay from this checkout reproduce, `--as-recorded`, with `card_mark_again_version = "1.0.0"` in `config/profiles/dev.toml`. A replay reads its
  prompts from the report and not from the profile, so the setting cannot move one.
* **`v1-e09-t63` records nothing on dev because of it.** `v1-e09-t39`'s three samples of dev's state (4, 5 and 6, on version 3's 27 dev cards) were replayed with the check on:

| Sample | Cards | Every word underlined by the model | Whole sentences left off |
|---|---|---|---|
| 4 | 27 | 0 | 1, `ld-009` |
| 5 | 27 | 0 | 0 |
| 6 | 27 | 0 | 0 |

`ld-009` in sample 4 is the one card whose score moves: precision 0.420 to 0.528, recall 0.634 to 0.536, at no cost. If `v1-e09-t63`'s candidate has the check on, its
three reports are made again from those saved answers with `--mark-again-version 1.0.0`. These replays were made in a scratch copy with `v1-e09-t39`'s branch merged in, and are not committed.

## What ac4 still needs, in order

1. **`v1-e09-t67` puts version 3's baseline and floors on `main`.** Its promotion may carry no card pin.
2. **The web says when every word is underlined.** A web job's record keeps no such fact, so its page cannot show the warning `cut` prints. It touches the job
   record's store and the page in `debate_api`, which are outside this task's packages. The PM decides where it is built. It has to be in before the pin.
3. **Prod's state is reported again on version 3,** all 41 cards, from prod's saved sample 1, so that only second questions are asked. The PM approves the block and its cap then.
   * **On the dev cards that is two cards, not one:** `policy-015` and `ld-013`. The held-out cards were not looked at, so the block has to allow for more.
   * **`policy-015`'s question is already answered.** Its request on version 3 is the same one, so any of the three saved answers would replay. The PM decides
     whether one is reused, and which. I suggest answer 1, chosen by its number and not its score.
4. **The pin,** once that report passes the gate, with its own go: the prompt's pin, its constant and the named report together, and `card.mark_again` off `evaluation_only`.

**Saved folders ac4 needs. Nobody should delete them,** all under `~/.debate-intelligence/` on the operator's Mac:

| Folder | Holds |
|---|---|
| `t39-golden-3/prod-state/sample-1/cassettes` | Prod's first answers on version 3, sample 1. The report `v1-e09-t39` made of them replays from this folder alone |
| `t58-second-answers/` | The six second answers, and the coach's page. The six committed reports replay from it |
| `golden-snapshots/` | The article text every replay reads |

`t58-routing-of-pf-010/`, `t62-long-explanations/` and `t18-spans-by-id/` made the six, and are needed only to record such answers again.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-card-with-every-word-underlined-is-as` | PASS | Its command passes. The Goal's ac4 is open |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: asked about once, for both formats; one word left is not asked; the first is delivered whole otherwise, and `cut` says so | PASS | `test_markup_every_word_underlined.py`, run before the code: 16 failed, 7 passed. Now 28 pass, with the time limit's three. `cut`'s row and JSON key: `test_a_card_still_wholly_underlined_after_the_second_question_is_written_and_says_so` |
| ac2: the step is left off when it would fill the cut; a full answer is asked about first; `ld-009` scores as before the step; committed reports still replay | PASS | The same file, the [`ld-009` replay](#3-ld-009-sample-4-at-no-cost), and `--as-recorded` on every committed report that replays from dev: 41 of 41 reproduce, the six new ones among them, with dev's setting on |
| ac3: wording and rule committed, six answers recorded and read once, the coach has seen both cards, the PM has ruled | PASS | The wording and rule were committed first, the six recorded, and [the rule run once: passed](#the-result-six-second-answers-2026-12-26). [The coach answered on both cards](#the-coachs-answers-2026-12-26). The PM ruled on 2026-12-26 that it goes on in dev |
| ac4: prod's report passes the gate with the saved answers reused, and the pin moves with it | NOT RUN | It waits for `v1-e09-t67`, by the PM's ruling. [What it still needs](#what-ac4-still-needs-in-order). Its time limit is built: the new tests failed first, 4 failed and 78 passed, and now pass |
| Node: `uv run pytest packages/debate_core/tests/application tests/evals/card_spans -k markup` | PASS | 400 passed in 36 s |

Other checks:

| Check | Result |
|---|---|
| Affected set: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped by its 600-second limit at 99%,** after the last code change: 27,643 passed, 2 failed as expected, none failed. Not reached: the last 1% and the slow tests. The run before the recording ended: 18,465 passed, then 42 slow tests |
| After the coach's answers: the changed files' tests, `cut`'s, the web worker's settings and dev's routing | 280 passed |
| `tests/smoke/test_cut_smoke.py`, with dev's setting on | 12 passed |
| After the recording, the tests that read the committed reports: `tests/evals/card_spans`, `test_compare_evals.py`, `test_promotion_manifest.py`, `test_cut_command.py` | 911 and 302 passed |
| The six new reports, `--as-recorded` from the operator's cassettes | 6 of 6 reproduce |
| `ruff format --check`, `ruff check`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py`, `validate_specs.py` | All pass |
| 19 deliberate breaks of the new code, each run against the new tests | All 19 caught |
| Left to CI, which must be green before the merge | The rest of the stopped run, by working agreement 10: the last 1% and the slow tests. Also `tests/smoke` (`test_cut_smoke.py` was run by name) and the CLI's `bucket_mode` tests |

## How the second question goes with a repair and a shortened explanation

* **A repair of the first answer comes first.** The check looks only at an accepted answer, whether it was accepted at once or after its one repair.
* **So does the shortening of a long explanation** (`v1-e09-t62`). Such an answer is kept with no call, then checked like any other.
* **The second answer follows the same rules.** It may be repaired once, and a too-long explanation in it is shortened. If its repair fails too, the first
  answer is delivered.
* **The second question is never followed by another.** At most a card's markup takes four calls: the first, its repair, the second, its repair.
* **card.markup 1.3.x is not asked.** It already asks its own second question about its share.
* **Whole sentences come last,** judged on the answer kept.

## Files changed

* **`prompts/card/mark_again.md`,** its lock, and `config/promoted.yaml`: the note, released. In `promoted.yaml` it is listed for the evaluation alone, since prod does not ask it.
* **`debate_core`:** the second question in `card_selection.py`; the every-word check in `underline_share.py`; the guard lets this one prompt answer in
  another prompt's schema; it and its repair take card.markup's route, in the router and the budget; the dev-only setting `models.card_mark_again_version`;
  `OutOfTimeError` in `errors.py`, which the web job's time limit now raises. Nearly every module reads `errors.py`, so the affected set grew from 18,465 tests to over 27,000.
* **`config/profiles/dev.toml`:** the setting, on.
* **`debate_cli`:** passes the setting on, and `cut` tells the coach with a table row and the JSON key `every_word_underlined`.
* **`scripts/run_card_span_eval.py` and `tests/evals/card_spans`:** `--mark-again-version`, `--only-card` for a run that marks up, the counts in each report, and the pass rule.
* **The six reports** in `tests/evals/baselines/card_spans`, their pins in `test_card_span_runner.py`, and their rows in
  [`card-span-committed-reports.md`](../data/card-span-committed-reports.md).

`cut` says: "Every word of this card is underlined, so nothing on it says what to read. Choose what you will read, and take the underline off the rest, before
you use the card in a round."

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 64 | 1 | about 6 |

More than 25 because the check decides which underlining a student gets, and it touches spending: 28 cover the selector and the card's record, 1 a whole web job that runs out of time, 13 the recording and the pass rule, 9 the
check itself, 5 the setting, 4 routes and prices, and 4 the command. The one removed pinned a refusal of `--only-card` that no longer exists.

## Deviations from the spec

* **`packages/debate_workers/tests/test_cut_job_settings.py` has one added case.** The package is not on the spec's list. The web worker refuses dev-only settings, and this pins the new one.
* **`pf-010`'s routing file is on the operator's Mac, not in the repository:** `~/.debate-intelligence/t58-routing-of-pf-010/`. It is dev's file without card.markup's own route, because
  dev has since moved card.markup to Sonnet 5.6. Its routes were checked equal to the first answer's report. `v1-e09-t45` did the same.

## Decisions and assumptions

* **"Every word" means every letter and digit of the cut.** A full stop or a dash left alone does not count as a word left without underlining.
* **One switch turns on both halves.** With it off, a step that fills a cut still does, so the committed reports replay.
* **A recording stops if the budget or the provider refuses a second question.** `cut` delivers the first card then, but a report of it would score an answer no model gave.
* **Golden set version 3 (`v1-e09-t39`) had not merged into dev** when the six were recorded, on 2026-12-26. `v1-e09-t66`, which cleaned 13 golden cites, had: it leaves the set at
  version 2 with the same digest, so it does not touch these answers.

## Operator follow-ups

* **Done, 2026-12-26:** the six recordings. The command is in this report at commit `b7a872b`.
* **Done, 2026-12-26:** the coach's page, answered.
* **Keep the saved folders** listed under [what ac4 still needs](#what-ac4-still-needs-in-order).
* **Merge this branch after the promotion and before `v1-e09-t39`.** The two change the same lines of `docs/data/card-span-committed-reports.md` and
  `tests/evals/card_spans/test_card_span_runner.py`, so `v1-e09-t39`'s sync will stop there. Both lists of reports stay, and the counts are added up.
* **To turn it off in dev:** delete `card_mark_again_version` from `config/profiles/dev.toml`.
* **Later, in this order:** ac4's steps above. No command is ready to run yet.

## Follow-up work

* **The web's warning that every word is underlined,** before prod's pin: step 2 of [what ac4 still needs](#what-ac4-still-needs-in-order).
* **Two more saved dev answers underline every word,** beside the three the spec names: `pf-022` on card.select 1.1.1's cuts, and `ld-009` in sample 4 of
  card.markup 2.2.0 on Sonnet 4.6. Neither pair is in use. They could be asked about later, at about $0.02 each.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, partial, at `dd6823a`. ac1 to ac3 pass. **Only ac4 is open**: prod's report and pin, which wait for `v1-e09-t67`.

* **The result holds.** The rule was committed before the recording, and nothing it depends on changed after the prompt was released. Run again by the reviewer on the six reports, it passes with this report's figures. It passes at its limit, five of six, and the kept answers are the same within each card, so it is two results and not five.
* **At most one second question.** The first request is sent unchanged with the note after it. The answer and its one repair are never followed by another question, and code takes no underline away. The first card is delivered whole when the second answer is no better, unusable or refused.
* **The time limit works both ways.** The reviewer ran a web job whose second question was not started, and one whose question was cut off part-way. Both end as done with the first card, and the second records its cost as unknown. Taking the new code out fails three tests.
* **The setting is on in dev's profile only.** Prod refuses it, and the web worker reads its own file and refuses it too. Dev's own pair, card.markup 2.2.0 on Sonnet 5.6, has not been asked yet.
* **Tests:** the reviewer ran the whole affected set to its end, slow tests included: 27,660 and 41 passed. 86 tests failed in the first part with 4 errors, and 3 of the slow ones. All are in files this branch does not change, and they fail the same way on dev in the reviewer's container. So the pull request's CI must be green on them: the install, deploy and browser tests above all.
* **The replays from saved answers** are the session's word: those answers are on the operator's Mac.

**The PM's rulings of 2026-12-26 on the two questions:** the web's warning that every word is underlined is a task of its own, finished before prod's pin. Prod's report may reuse `policy-015`'s saved answer 1.

**It merges before `v1-e09-t39`,** whose sync keeps both lists of reports and counts again.
