# Session report: v1-e42-t11-the-cut-worker-selects-with-a-newer-prompt

| | |
|---|---|
| Task | `v1-e42-t11-the-cut-worker-selects-with-a-newer-prompt` — The cut worker refuses card.select 1.1.0 and runs the newer version in dev and prod |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t11-the-cut-worker-selects-with-a-newer-prompt.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t11-the-cut-worker-selects-with-a-newer-prompt.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t11-the-cut-worker-selects-with-a-newer-prompt` |
| Session status | PARTIAL: ac5 is built. ac2 found one card that does not fit, and stops for the PM |

## Summary

**One golden card does not fit the $0.75: `pf-014`. This needs the PM's ruling, and nothing was changed for it.** Its first
`card.select` call fits. If that answer fails its checks and needs its one repair, the guard needs $0.863 and refuses. The
other 39 cards fit ([the arithmetic](#the-budget-for-what-prod-runs-today)).

**ac5 is built.** A web card's Word file now has exactly Copy card's cite, with no "[... unverified]" mark. The command line's
files are unchanged to the byte. The stored card, its status and its page still say which fields are not confirmed.

**The runbook has one list for the deploys:** cutting off, the tub, the worker, the check, cutting on. Its check now also says
what the deployed worker selects with. Two places said that the worker goes first, and a third listed it first. All three are corrected.

**ac1, ac3 and ac4 are open, and the task stays InProgress.** The PM said not to build ac1 and ac4 yet. ac3 is the operator's
deploys, which wait for `v1-e42-t13`'s pins. ac2 is done only for what prod runs today, and is worked out again for those pins.

## The budget, for what prod runs today

**What was asked.** Whether one cut, with its search and its repairs, stays inside $0.75 by the budget guard's own worst case
for each call. Prod runs `card.select` 1.1.0 and `card.markup` 2.0.0 on Sonnet 4.6, and `search.claim` 1.0.0 on Haiku 4.5.

**How the guard decides.** Before each call it adds two things, and refuses the call if they pass $0.75: what the job has
really spent so far, and the most this call could cost. The most is one token for each byte of the request's variables, plus
the route's whole answer allowance of 16,384 tokens ($0.246 on Sonnet 4.6).

**How it was worked out.** The three committed reports of this state (golden set version 3, samples 1 to 3) were replayed from
their saved answers, with no model call, and each reproduced its report. Every call was priced by `RoutePricing`, the code the
guard asks, on `config/model_routing.prod.yaml`. Then each card was walked through the guard's rule:

- The search counts at its own worst case, $0.0486: the reading and its repair, for a sentence of 300 two-byte characters, on the
  dearest topic. There are no saved web readings to use instead.
- A first answer counts at what the saved one cost.
- Every call is given a repair, whether or not the saved answer needed one. The repair's worst case is the real repair request
  with ten problems of the longest kind.
- A repair that was not saved counts, for the calls after it, at the longest saved answer of its kind: 614 tokens for a
  selection, 2,335 for a markup.

**The result: `pf-014` does not fit, and no other card fails.**

| `pf-014`, step | Spent before it | This call's worst case | Needed | Fits $0.75 |
|---|---|---|---|---|
| First `card.select` | $0.049 | $0.663 | $0.712 | Yes |
| Its repair, if needed | $0.164 | $0.699 | **$0.863** | **No** |
| The same repair, for a cut from a link (no search) | $0.115 | $0.699 | **$0.814** | **No** |

- **It is only the repair.** `pf-014`'s saved answer needed none, and that cut finishes at $0.143 without its search. In
  `v1-e09-t49` its answer on 1.1.1 did need one.
- **What a student would get:** the cut ends with "This cut reached its spending limit before a card was finished." It counts as
  one of the student's cuts, at about $0.12 to $0.16. No card is made, and nothing wrong is shown.
- **It is about the article's length.** By the same sums, a selection's repair stops fitting when the request passes about
  105,000 bytes for a sentence and 117,000 for a link. `pf-014`'s is 139,087. The next longest golden card's is 76,378.

**Three limits of this result:**

1. **If a repair also cost its whole worst case, 11 cards would not fit** at a later call: `ld-007`, `ld-017`, `pf-003`,
   `pf-014`, `pf-021`, `pf-022`, `pf-027`, `pf-033`, `policy-003`, `policy-005` and `policy-015`. That needs a repair answer of
   16,384 tokens, and the longest saved answer is 2,335. The answer allowance of the four card calls alone is $0.98, so no card
   could pass that test for every call.
2. **It is one article.** A sentence's job may go on to a second and third article inside the same $0.75, and has less left each time.
3. **27 of the 40 cards hold one saved answer, used in all three samples.** The other 13 were recorded for each.

**`dev` has moved since this branch started.** `v1-e09-t73` added one more question, `card.select_again`, but prod refuses that
setting, so these figures do not change. It must be counted if the web worker is ever given it.

Each figure is the most of the three samples. "Needs" is what the guard compares with $0.75, search included. The markup
columns suppose that the selection was repaired.

| Card | Saved cost, no search | First selection needs | Its repair needs | Markup needs | Its repair needs |
|---|---|---|---|---|---|
| `pf-014` | $0.143 | $0.712 | **$0.863** | $0.548 | $0.606 |
| `policy-005` | $0.078 | $0.524 | $0.622 | $0.430 | $0.477 |
| `ld-007` | $0.093 | $0.506 | $0.603 | $0.441 | $0.504 |
| `pf-021` | $0.123 | $0.459 | $0.549 | $0.494 | $0.593 |
| `pf-022` | $0.055 | $0.440 | $0.516 | $0.388 | $0.434 |
| `policy-015` | $0.048 | $0.396 | $0.464 | $0.372 | $0.419 |
| `ld-009` | $0.100 | $0.387 | $0.453 | $0.381 | $0.436 |
| `pf-027` | $0.083 | $0.376 | $0.444 | $0.406 | $0.488 |
| `policy-003` | $0.058 | $0.364 | $0.429 | $0.377 | $0.437 |
| `pf-033` | $0.101 | $0.361 | $0.425 | $0.441 | $0.544 |
| `pf-003` | $0.065 | $0.354 | $0.418 | $0.382 | $0.449 |
| `ld-017` | $0.102 | $0.351 | $0.415 | $0.425 | $0.531 |
| `ld-024` | $0.060 | $0.352 | $0.414 | $0.371 | $0.437 |
| `ld-006` | $0.048 | $0.325 | $0.380 | $0.357 | $0.416 |
| `pf-024` | $0.058 | $0.321 | $0.376 | $0.370 | $0.440 |
| `pf-011` | $0.047 | $0.322 | $0.376 | $0.354 | $0.413 |
| `ld-021` | $0.053 | $0.322 | $0.376 | $0.363 | $0.429 |
| `policy-002` and `policy-016` | $0.083 | $0.328 | $0.375 | $0.375 | $0.444 |
| `ld-016` | $0.032 | $0.322 | $0.375 | $0.343 | $0.388 |
| `ld-022` | $0.045 | $0.318 | $0.372 | $0.352 | $0.409 |
| `pf-001` | $0.088 | $0.318 | $0.371 | $0.361 | $0.418 |
| `ld-003` | $0.039 | $0.316 | $0.369 | $0.344 | $0.396 |
| `pf-004` | $0.049 | $0.313 | $0.366 | $0.348 | $0.411 |
| `pf-010` | $0.035 | $0.314 | $0.365 | $0.339 | $0.389 |
| `pf-008` | $0.056 | $0.319 | $0.365 | $0.340 | $0.387 |
| `ld-020` | $0.042 | $0.313 | $0.364 | $0.346 | $0.403 |
| `policy-006` | $0.040 | $0.310 | $0.363 | $0.342 | $0.396 |
| `ld-015` | $0.038 | $0.310 | $0.362 | $0.344 | $0.397 |
| `policy-022` | $0.041 | $0.309 | $0.361 | $0.343 | $0.399 |
| `policy-014` | $0.030 | $0.310 | $0.361 | $0.337 | $0.383 |
| `pf-035` | $0.053 | $0.308 | $0.360 | $0.352 | $0.420 |
| `ld-023` | $0.043 | $0.309 | $0.360 | $0.350 | $0.408 |
| `policy-020` | $0.086 | $0.306 | $0.359 | $0.347 | $0.401 |
| `policy-018` | $0.042 | $0.307 | $0.358 | $0.344 | $0.401 |
| `pf-026` | $0.048 | $0.305 | $0.358 | $0.351 | $0.413 |
| `policy-021` | $0.041 | $0.304 | $0.357 | $0.347 | $0.402 |
| `ld-013` | $0.033 | $0.304 | $0.354 | $0.336 | $0.386 |
| `ld-019` | $0.038 | $0.303 | $0.353 | $0.341 | $0.395 |
| `policy-019` | $0.053 | $0.303 | $0.352 | $0.335 | $0.383 |
| `policy-011` | $0.036 | $0.301 | $0.352 | $0.338 | $0.388 |

### The question for the PM

**What should happen to an article as long as `pf-014`'s, whose repair the guard would refuse?** The budget stays $0.75 in each.

- **A. Accept it for now, and work it out again for `v1-e42-t13`'s pins (recommended).** Cutting is off in prod and no student has
  it, so nobody can meet this state. At Sonnet 5.6's price, with the same request and token counts, that repair would need
  $0.591 and fit. That is an estimate: the pinned prompt and its real token counts will differ.
- **B. Give `card.select` and its repair a smaller answer allowance.** At 2,048 tokens, over three times the longest saved
  selection, `pf-014`'s repair needs $0.648 and fits. This is a change of cap, which this session may not make, and it would
  need measuring.
- **C. Refuse an article that long before any model is called,** with a plain reason. It costs the student nothing, but it also
  refuses cuts like `pf-014`'s, whose saved answer needed no repair.

## What was built

- **The Word file** (`debate_core.evidence`, `debate_core.application`). `ExportService.export_docx` takes `marks_cite`, on by
  default, and only the cut worker's runner turns it off. The renderer then writes the cite with nothing after it. It leaves out
  every mark, "[... cleared by student]" too, which no web card can have, because the ruling is that the file's cite is the copy's.
- **What `v1-e42-t04` asked the worker for:** nothing for its page. The page reads the stored card's own flags. Its one request
  was that this task leave the marks out, and be allowed `debate_core.evidence` to do it.
- **The runbook** ([the order](../runbooks/cut-worker.md#the-order-of-the-deploys)). An apply or a key that a change needs goes
  between "cutting off" and the tub. The trial cut and *A new image, later* now point to the one list.
- **The check** ([`cut_worker_commit`](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from)) reads, from the
  deployed commit, the `card.select` versions and the model they go to. With 1.1.0 alone it ends `STOP:` for prod and
  `NOT FOR STUDENTS:` for dev. This is the operator's check only. The worker itself still starts with 1.1.0, because ac1 is not built.
- **Corrected:** ADR-0021 (7) 4 and `prompt-promotion.md` said the worker goes first, and the runbook's trial cut listed it first.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-cut-worker-selects-with-a-newer-pro` | Partly done | ac5 and the runbook. The refusals and the deploys are open |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the worker refuses to start on 1.1.0 or on part of the pins | NOT RUN | Not built, on the PM's word. The state it must require is `v1-e42-t13`'s, which does not exist yet |
| ac2, a cut stays inside $0.75, or what does not is named | NOT RUN | For what prod runs today: `pf-014` does not fit, and this stops for the PM. The criterion asks for `v1-e09-t78`'s costs, so it is worked out again |
| ac3, the deploys and prod's permissions | NOT RUN | The operator's, after `v1-e42-t13`'s pins. This session deployed and applied nothing |
| ac4, a job with no type, or one not guided, is refused | NOT RUN | Not built, on the PM's word. No typed version is pinned |
| ac5, the web's Word file has Copy card's cite; the command line's file and the stored flags do not change | PASS | See the next table |
| Node: worker's select version checks pass | PASS | `pytest packages/debate_workers/tests -k "cut or settings"` → 168 passed, in two halves by file (89 and 79). Run whole while the affected set was running, it was stopped at 110 seconds with no result |

**ac5, part by part.** The new tests were run against an option that did nothing, and failed on the cite:

| Part | Evidence |
|---|---|
| A web card with unconfirmed credentials | `test_a_web_cards_word_file_has_copy_cards_cite_when_a_field_is_not_confirmed`. Red: the file's cite ended `[credentials unverified]`. Green: it equals the page's cite |
| The same card, exported as the command line does | The same test: that file's cite still ends `[credentials unverified]` |
| The stored card | The same test: it is VERIFIED, and its unconfirmed fields are still `author_credentials` |
| Banner, status and embedded record | `test_a_card_whose_cite_is_not_marked_differs_in_its_cite_alone`: every other paragraph and the embedded manifest are equal. Red the same way |
| The command line's file, unchanged | A VERIFIED card with two marks and an UNVERIFIED one with one were rendered by the code before this branch and by this branch: the same SHA-256 for each. The two pinned digests in `test_export_service.py` pass unchanged |

## Checks run

| Check | Result |
|---|---|
| Affected set, `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Did not finish.** Stopped at its 600-second limit at about 91%, on a busy machine (load 30 to 35). 7,686 tests had passed and none had failed. The rest is left to the pull request's CI |
| `ruff format --check`, `ruff check` | Pass |
| `pyright` on both packages and the changed script test | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/validate_specs.py` | OK |
| `check_command_blocks.py`, `check_links.py` | OK |
| The runbook's check, pasted into zsh with `aws` stubbed, on this branch's commit | Dev: `NOT FOR STUDENTS:`. Prod: `STOP:` |

Left to the pull request's CI: the last 9% of the affected set, `tests/smoke` and `packages/debate_cli/tests/bucket_mode`.

## Files changed

- `debate_core.evidence`: the option on a card to render, and the renderer that reads it.
- `debate_core.application`: the export service passes it on, and the cut runner asks for it.
- `docs/runbooks`, `docs/adr`: the order of the deploys, the check, and the rule for the Word file's cite.
- Tests: the cut runner's, the renderer's and the runbook's.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 3 (7 cases) | 0 | About 6.5 |

## Deviations from the spec

- **Started before its prerequisites were done,** as the PM ruled on 2026-12-27.
- **A test outside the task's packages changed,** `tests/scripts/test_tub_cut_runbook.py`, because it runs the runbook's check.

## Decisions and assumptions

- **Items 1 to 3 were finished after `pf-014` was found.** The stop was read as "do nothing about the budget": no ruling on it
  can change the Word file or the order of the deploys.
- **The pricing scripts are not committed.** They were used once, and the table above holds what they found.

## Operator follow-ups

None now. The deploys of ac3 wait for the PM.

## Follow-up work

- **`v1-e42-t11`, still to build on the PM's word:** ac1 and ac4, then ac2 again for the pinned state.
- **Older words in two documents.** The cut-worker runbook and ADR-0021 (7) 1 still say the better selection comes from
  `v1-e09-t56`. The spec now names `v1-e09-t78` and `v1-e42-t13`. They are left for when ac3 marks the condition as met.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted as partial, at 9a22c2e: ac5, the runbook's order of deploys, and the budget sums for what prod runs today. ac1, ac3 and ac4 stay open, and the task stays InProgress.

Checked by the PM, joined with `dev` at a16f0271: 9,958 tests of the worker and `debate_core`'s application and evidence passed, and so did the runbook, document and spec tests. One caselist bundle test failed; it fails the same way on `dev` without this change, only where SQLite wipes its free space. Three planted faults (the web file keeps its marks, the renderer ignores the setting, the command line loses its marks) were each caught. The runbook's order itself has no test, which is fine for a document. The budget table was read and its sums for `pf-014` were worked out again; the 40 replays were not repeated.

**The ruling on very long articles.** Nothing in this part changes for it. Option A is accepted for this merge only. Its reason, that cutting is off in prod, ends if students start on the version prod runs now. There is also a second case: by the same sums, a request over about 152,000 bytes for a sentence, or 168,000 for a link, is refused at the first `card.select` call, before the model is asked. Option C is refused, because it turns away articles that work. Option B is not needed: the guard counts a token for each byte, and the real count on `pf-014` was about one for every four. A separate task will bound the input by a measured figure with a margin. It keeps the $0.75 and the answer allowance and needs no recording.

**The deploy order.** It fits `v1-e42-t22`. One line does not fit `v1-e42-t23`: an apply goes before the tub here, but that task's apply takes a permission away from the tub, so it has to come after. `v1-e42-t23` changes the line. The check's STOP for `card.select` 1.1.0 in prod follows the ruling in force today, and the PM changes it only if the coach decides to start on that version.
