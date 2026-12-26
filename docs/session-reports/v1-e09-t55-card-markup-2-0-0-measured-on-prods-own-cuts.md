# Session report: v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts

| | |
|---|---|
| Task | `v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts` — card.markup 2.0.0 is measured on the cuts prod makes today, and the coach reads the underlining before any pin |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t55-card-markup-2-0-0-measured-on-prods-own-cuts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t55-card-markup-2-0-0-measured-on-prods-own-cuts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t55-card-markup-2-0-0-measured-on-prods-own-cuts` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**`card.markup` 2.0.0 is pinned on `card.select` 1.1.0's cuts.** On prod's own cuts it passed the gate on all 30 cards and raised
held-out underline recall from 0.425 to 0.579. The coach read nine dev cards and accepted the underlining, and the PM ruled for the
pin, all on 2026-12-25. The pin, its constant and the named report moved together. `card.select` stays at 1.1.0, and no route,
threshold or released prompt changed.

* **Look at this first:** `policy-015`, a dev card, is the one card of 30 with every word underlined. The coach's rule is that this
  should never happen, so it is [a follow-up](#follow-up-work) for the next `card.markup` version.
* **It costs a little more:** $0.068 a card on average against $0.059, and $0.167 for the dearest against $0.134.

## What the pin reaches

* **The coach's command line in prod,** at the next promotion to `main` and the build made from it. Until then prod underlines
  with 1.1.0.
* **The web cut worker,** at its next deploy, in dev or in prod. It reads the same constant.
* **No student.** Nobody has web cutting yet; it waits for `v1-e42-t11`.
* **Dev's command line does not change.** It has used 2.0.0 since `v1-e09-t18`.

## The result (2026-12-25)

One recording, one sample: 38 answers reused, 28 `card.markup` calls and 2 repairs asked, exit 0. It cost **$0.96** against the
$4.50 cap, in 3 minutes. The replay reproduces it with
no call and made
[the committed report](../../tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.md).
The gate was run once, by the committed rule.

| Gate rule | Asks | Prod's baseline | 2.0.0 | Result |
|---|---|---|---|---|
| Unsupported text, and refused cards, 30 cards | 0, and no more | 0 and 0 | 0 and 0 | pass |
| Selection F1, held-out | at most 0.020 lower | 0.688 | 0.688 | pass |
| Underline recall, held-out | at most 0.020 lower | 0.425 | 0.579 | pass |
| Policy selection F1, underline recall | 0.61, 0.36 or more | 0.667, 0.414 | 0.667, 0.462 | pass |
| LD selection F1, underline recall | 0.66, 0.31 or more | 0.718, 0.364 | 0.718, 0.578 | pass |
| PF selection F1, underline recall | 0.41, 0.27 or more | 0.465, 0.321 | 0.465, 0.495 | pass |

Means per card; "→" goes from prod's baseline to 2.0.0.

| | Dev, 20 cards | Held-out, 10 cards | All 30 |
|---|---|---|---|
| Underline recall | 0.321 → 0.478 | 0.425 → 0.579 | 0.356 → 0.512 |
| Underline precision | 0.424 → 0.437 | 0.553 → 0.554 | 0.467 → 0.476 |
| Share of a cut the model underlined | 0.396 → 0.549 | 0.303 → 0.407 | 0.365 → 0.502 |
| The coach's share of those same cuts | 0.307 | 0.361 | 0.325 |
| The coach's share of the coach's own cuts | 0.393 | 0.352 | 0.379 |
| Cards underlined more than the coach underlined the same cut | 13 → 16 | 5 → 6 | 18 → 22 |
| Cards over three quarters underlined | 2 → 5 | 0 → 0 | 2 → 5 |
| **Cards with every word underlined** | 0 → 1 (`policy-015`) | 0 → 0 | 0 → 1 |
| Cost of a card, average | $0.055 → $0.061 | $0.068 → $0.081 | $0.059 → $0.068 |
| Cost of a card, dearest | $0.113 → $0.167 (`pf-033`) | $0.134 → $0.143 (`pf-014`) | $0.134 → $0.167 |

* **`policy-015`:** the model underlined 100% of a 111-word cut, and the coach 55% of the same text. Prod's 1.1.0 underlined 49%.
* **Policy gains least.** Its underline recall rose 0.048 and its precision fell from 0.633 to 0.547. On its two held-out cards
  recall fell from 0.391 to 0.382, because `policy-002` fell from 0.306 to 0.202.

## The coach's page

It holds article text, so it stays on the operator's Mac. The committed rule chose its nine cards, all dev:

| Card | Why it is in | Model's share of the cut | Coach's share of the same cut |
|---|---|---|---|
| `policy-015` | Every word underlined; Policy's highest share | 100% | 55% |
| `policy-006` | Nearest Policy's median | 91% | 58% |
| `ld-016` | LD's highest share | 76% | 31% |
| `ld-006` | Nearest LD's median | 54% | 28% |
| `ld-017` | One of the three longest dev cuts | 24% | 19% |
| `pf-008` | PF's highest share | 78% | 26% |
| `pf-026` | Nearest PF's median | 51% | 16% |
| `pf-033` | One of the three longest dev cuts | 10% | 4% |
| `pf-027` | One of the three longest dev cuts | 17% | 5% |

### The coach's answers, as given (2026-12-25)

**"Is this underlining acceptable for the cuts prod makes today, yes or no?" Yes.**

"Would you read this underlining in a round as it is, after light trimming, or not at all?"

| Card | Answer | Note |
|---|---|---|
| `policy-015` | After light trimming | |
| `policy-006` | After light trimming | |
| `ld-016` | Not at all | "I would take the full coach cut because it just selects much more context of the article." |
| `ld-006` | As it is | |
| `ld-017` | As it is | |
| `pf-008` | After light trimming | |
| `pf-026` | As it is | |
| `pf-033` | As it is | |
| `pf-027` | As it is | |

So 5 cards as they are, 3 after light trimming and 1 not at all.

* **`ld-016`'s "not at all" is about the cut, not the underlining.** `card.select` 1.1.0 cut 537 characters where the coach cut
  5,411. Prod makes the same cut today and this task does not change it. It is a case for `v1-e09-t56`.
* **`policy-015`,** the card with every word underlined, was named at the top of the page. The coach would trim it lightly.

## The PM's ruling, and the pin (2026-12-25)

**A: pin `card.markup` 2.0.0,** because the gate passed on all 30 cards and the coach said yes.

* **On dev's current code.** The branch was synced onto `57e2496`, which holds `v1-e09-t46`. Its `evaluation_only` entry for
  `card.extend` is kept.
* **The named report still replays with no call,** after the sync and again after the pin: 30 cards, 68 answers read, none missing.
* **Its cuts are still `v1-e09-t48`'s.** Selection F1, precision and recall, and the three counts behind them, are equal on every
  one of the 30 cards.
* **None of the three can move alone.** Putting back only the pin fails 3 tests, only the constant 1, and only the report 2.
* **The real gate passes.** `compare_evals.py gate` against `origin/main` (`d769ba4`) exits 0, with the named report matched and
  compared with `main`'s baseline.

## The rule, before any recording

It is [`tests/evals/card_spans/prods_cuts_rule.py`](../../tests/evals/card_spans/prods_cuts_rule.py), first committed in
`4d4d953` (`64361f3` before the sync). A pin needs all three, in this order:

1. **The gate.** `compare_evals.py compare` against the report `main` promotes (`v1-e09-t48`'s), under `main`'s thresholds,
   passes on all 30 cards. If it fails, nothing moves and the coach is not asked.
2. **The coach's reading,** on a page of dev cards kept outside the repository. A fixed rule chooses the cards: every dev card
   with every word underlined, the three longest dev cuts (`pf-033`, `ld-017`, `pf-027`), and in each event the most
   underlined card and the one nearest the median. A no from the coach means nothing moves.
3. **The PM's ruling,** after both.

Every card with every word underlined is named before the coach answers, a held-out one by its id alone. That does not fail
the gate, and no card is refused or shortened for it. A report whose cuts or selection scores are not the baseline's is refused.

## What is reused, and what is left to ask

Counted offline on copies of the saved answers, with a stand-in for the model.

| | Needed | Reused | Left to ask |
|---|---|---|---|
| `card.select` 1.1.0, first answers | 30 | 30, from `v1-e09-t48` | 0 |
| `card.select` 1.1.0, repairs | 6 | 6, from `v1-e09-t48` | 0 |
| `card.markup` 2.0.0, first answers | 30 | 2, from `v1-e09-t49` (`ld-015`, `ld-019`) | 28 |
| `card.markup` 2.0.0, repairs | Not known before the run | 0 | 0 to 28 |

**On 11 more cards `v1-e09-t49` marked up the same cut, but with another tag.** `card.markup` is sent the tag that
`card.select` wrote, and 1.1.1 worded it differently from 1.1.0. So those answers are to another question, and a cassette's
key covers the tag. The command asks these 11 again, on prod's own tags.

**The PM ruled A on 2026-12-25: ask them again.** Another tag is another question, not a second sample. Only identical requests
are reused: the 36 `card.select` answers and the 2 `card.markup` ones.

## The worst case, and the cap

**The PM approved the $4.50 cap on 2026-12-25,** for one sample: 28 first calls and their repairs. Its command
stops before the first call unless the day and the month to date each have $4.50 left. If
it stops partway, the operator pastes the output before anything runs again, and the saved answers are kept.

**The operator raised dev's $10 daily limit to $20 for this one command** (2026-12-25), so it may run that day. The PM had set
2026-12-26 or later because the month-to-date allowance is tight. That allowance is unchanged, and the command still checks it. The PM's own budget
ruling for that evening arrived after the recording had finished, so it changed nothing here.

**The cap is $4.50. The expected cost is $0.80 to $1.00.** The guard admits a call only when what is spent plus that call's
worst case fits under the cap. Its worst case is the route's full 16,384 output tokens plus the call's size. "Needs" is the
most any call needs at the moment it is asked, on top of what the calls before it cost.

| If | The run costs | It needs a cap of |
|---|---|---|
| No answer needs a repair, and answers are of the usual length (860 tokens) | $0.81 | $1.04 |
| All 28 need a repair, at the usual length | $1.92 | $2.17 |
| All 28 need a repair, and every answer is as long as `v1-e09-t49`'s longest (1,586 tokens) | $2.54 | $2.79 |
| All 28 need a repair, and every answer is twice that long | $3.88 | $4.10 |
| Every answer and every repair runs to the route's limit | $14.97 | $15.00 |

* **$4.50 covers the first four.** Only runaway answers on most of the cards reach it. In `v1-e09-t49`, 3 of 30 markups needed a repair.
* **No cap covers the last.** It is over dev's $10 daily limit.
* **The guard's worst cases add up to $15.94:** $7.46 for the 28 first calls and $8.48 for their repairs. The largest single one is
  $0.365, `pf-021`'s repair.

The guard's worst case for each call, repairs sized with ten long problems each:

| Card | Split | `v1-e09-t49`'s answer | First call | Its repair |
|---|---|---|---|---|
| `ld-003` | dev | Same cut, another tag | $0.252 | $0.288 |
| `ld-006` | dev | Another cut | $0.261 | $0.297 |
| `ld-007` | held-out | Same cut, another tag | $0.262 | $0.298 |
| `ld-009` | dev | Same cut, another tag | $0.257 | $0.293 |
| `ld-013` | dev | Same cut, another tag | $0.253 | $0.290 |
| `ld-015` | held-out | Reused | | |
| `ld-016` | dev | Another cut | $0.249 | $0.286 |
| `ld-017` | dev | Another cut | $0.316 | $0.353 |
| `ld-019` | held-out | Reused | | |
| `pf-001` | held-out | Another cut | $0.269 | $0.306 |
| `pf-003` | held-out | Same cut, another tag | $0.251 | $0.287 |
| `pf-004` | dev | Another cut | $0.258 | $0.294 |
| `pf-008` | dev | Another cut | $0.252 | $0.288 |
| `pf-010` | dev | Another cut | $0.250 | $0.286 |
| `pf-011` | dev | Same cut, another tag | $0.259 | $0.296 |
| `pf-014` | held-out | Another cut | $0.263 | $0.299 |
| `pf-021` | held-out | Same cut, another tag | $0.329 | $0.365 |
| `pf-022` | dev | Another cut | $0.249 | $0.285 |
| `pf-024` | dev | Another cut | $0.276 | $0.313 |
| `pf-026` | dev | Another cut | $0.262 | $0.298 |
| `pf-027` | dev | Another cut | $0.307 | $0.343 |
| `pf-033` | dev | Another cut | $0.328 | $0.364 |
| `pf-035` | held-out | Same cut, another tag | $0.264 | $0.300 |
| `policy-002`, `policy-016` | held-out | Another cut | $0.282 | $0.318 |
| `policy-003` | dev | Same cut, another tag | $0.263 | $0.299 |
| `policy-005` | held-out | Another cut | $0.251 | $0.287 |
| `policy-006` | dev | Same cut, another tag | $0.252 | $0.289 |
| `policy-011` | dev | Another cut | $0.251 | $0.287 |
| `policy-014` | dev | Same cut, another tag | $0.249 | $0.285 |
| `policy-015` | dev | Another cut | $0.250 | $0.286 |

**The command was rehearsed offline** with the stand-in: it reused 38 answers, asked for 28, and the replay's cuts and selection
scores equalled the baseline's on all 30 cards.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `card-markup-2-0-0-measured-on-prods-own` | Done | Recorded, gated, read by the coach, ruled on by the PM, and pinned |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 the rule and the worst case come first | PASS | Rule in `4d4d953`, worst case and cap in `0430c9e`, both before the recording. The rule file has not changed since the recording |
| ac2 one report of 30 cards, replayed with no call, on `v1-e09-t48`'s cuts | PASS | `run_card_span_eval.py --as-recorded` → "this replay reproduces", exit 0. `test_the_committed_report_is_on_the_cuts_of_prods_baseline` passes. [What was reused](#what-is-reused-and-what-is-left-to-ask) |
| ac3 the gate's result and the figures | PASS | [The result](#the-result-2026-12-25) |
| ac4 the reading and the ruling are dated, and the three moved together | PASS | [The answers](#the-coachs-answers-as-given-2026-12-25), [the ruling](#the-pms-ruling-and-the-pin-2026-12-25) and the pin's commit, `28ded98` |
| Node: the promotion manifest and card span tests, `-k "promot or committed"` | PASS | 265 passed |

**Other checks**

| Check | Result |
|---|---|
| Affected set, `--run --slow` | 356 files: `11401 passed, 2 xfailed in 468.34s`. Then its 12 slow tests: 11 passed and 1 failed, on a hand count of mine left at 1.1.0's value (`test_e2e_failures.py`, government PDF, 21 for 25). Corrected, and the 12 slow tests run again: `12 passed`, exit 0. The 356 files were not run again |
| `tests/smoke/test_cut_smoke.py`, by name, on this checkout | 12 passed |
| `pyright`, whole project | 0 errors |
| `ruff check`, `ruff format --check` | clean |
| `lint-imports`, `check_thin_handlers.py` | 24 kept, 0 broken; 81 handlers within the limit |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |

**Left to CI:** the rest of `tests/smoke`, the cut smoke test on an installed build, and the CLI's `bucket_mode` tests.

## Files changed

* **The pin:** `config/promoted.yaml` and `card_selection.py`'s `CARD_MARKUP_VERSION`.
* **The measurement:** the rule and its tests, the committed report (`.json`, `.md`), and the runner's list of committed reports.
* **Test answers, now by word number:** the two saved fake answers for the news article, the shared `every_page_router.py` and
  `invented_corpus.py`, and the tests that script their own. The offset format keeps its tests, which now name 1.1.0.
* **`tests/smoke/test_cut_smoke.py`:** its own 2.0.0 answer is gone, since the saved one is 2.0.0.
* **Seven DOCX digests,** in `test_export_docx.py` and `test_export_service.py`, measured again
  ([why that is safe](#decisions-and-assumptions)).
* **Text that had become false:** `config/profiles/dev.toml`'s comment, the promotion runbook, two `docs/data` pages and one line of
  ADR-0021.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 5 cases in `test_prods_cuts_rule.py`: a card with every word underlined is named and a held-out one never reaches the page; a failed gate moves nothing; the committed report is on prod's cuts; a report on other cuts is refused (2 cases) | 0 | About 0.2 |

Four tests that named the old version were renamed. The new report also joins the existing checks of every committed report.

## Deviations from the spec

* **"The very same cut" is read as the very same request** (the PM's ruling, 2026-12-25). The spec reuses `v1-e09-t49`'s answer
  wherever it marked up the same cut. On 11 cards the cut is the same and the tag sent with it is not, so they are asked again.

* **Files outside `constraints.packages`.** The pin made 1.1.0's scripted answers wrong wherever a test cuts a card with the default
  version. So the change reaches `packages/debate_cli/tests`, `packages/debate_workers/tests`, `tests/fixtures`, `tests/integration`
  and `tests/smoke`, and one line of `docs/adr/0021`. `v1-e09-t11` needed the same and the PM amended its spec. This spec is not
  amended.

## Decisions and assumptions

* **The DOCX digests were measured again only after a check.** The same renderer, given cards cut at 1.1.0, still wrote all seven old
  digests. For 2.0.0 the documents' text is identical. What differs is where underlining and highlighting stop, since a numbered word brings its
  punctuation with it, and the versions, offsets and item id recorded in the file.
* **Dev's `card_markup_version = "2.0.0"` stays.** It now names the pinned version, so it changes nothing. Deleting it no longer
  goes back to 1.1.0, and its comment and the data page now say so.
* **A harness run that names no version now marks up with 2.0.0.** A comparison with an older recording has to name
  `--markup-version 1.1.0`.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **No card with every word underlined,** for the next `card.markup` version. On `policy-015` 2.0.0 underlined all of a 111-word
  cut, where the coach underlined 55%. Four more dev cards are over three quarters underlined.
* **`ld-016`'s cut,** for `v1-e09-t56`: 537 characters against the coach's 5,411.
* **Dev's $10 daily limit.** The operator wants development to always override it (2026-12-25). It is pinned at $10 in
  `config/profiles/dev.toml`, by a test and in `docs/process/branching-and-environments.md`, so changing it is a task of its own.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:**

**ACCEPTED (complete).** Read at `3f2ec29`, after the coach's yes and the PM's ruling A of 2026-12-25.

What I checked:

* **The three moved together.** `config/promoted.yaml`'s pin, `CARD_MARKUP_VERSION` and the named report are the only things that change what prod does. In the source code that constant is the only line changed. `card.select`, the routes, the thresholds and the released prompts are as they were.
* **The report is on prod's own cuts.** Its selection counts and scores equal `v1-e09-t48`'s on all 30 cards. I worked out the averages again: held-out underline recall 0.425 to 0.579, dev 0.321 to 0.478, nothing refused and no unsupported text. The gate passes against `main`. The replay needs the saved answers on the operator's Mac, so for that I rely on the session's run.
* **The seven documents.** I wrote each one before and after the change and compared them part by part. The text is identical in all seven. In six the marking now takes in closing punctuation (a full stop, and a comma with its quotation mark). In the seventh, the bundle, only the recorded versions and the id made from them differ. The renderer did not change, so a 1.1.0 card is still written as before.
* **The web cut worker** marks up with 2.0.0 from its next deploy, by the same constant, and a test of a whole cut job says so.
* **Dev's `card_markup_version` line** names the pinned version and changes nothing. It may stay: `v1-e09-t45` sets it to 2.2.0 next.
* **On today's dev (`7af5b9f`) it merges with no conflict.** 12,701 tests passed there. The 2 that failed are about my machine and not this change. The count corrected at the end is right: its file, the other integration tests and the cut smoke test pass, slow ones included.
* **Nothing private is in the branch.** The new report holds counts, scores, ids and kinds of source.

Rulings on what is left:

* **The files outside the spec's list are accepted as a deviation,** as for `v1-e09-t11`. None should move out: each held an answer or a statement that the pin made wrong.
* **`policy-015`, underlined whole, goes to `v1-e09-t54`,** and `ld-016`'s cut to `v1-e09-t56`.
