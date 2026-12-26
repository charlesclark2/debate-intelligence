# Session report: v1-e09-t45-an-underlined-phrase-grows-to-its-sentence

| | |
|---|---|
| Task | `v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` — Code stretches the phrases Sonnet 5.6 underlines to whole sentences, tested once on held-out |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t45-an-underlined-phrase-grows-to-its-sentence.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t45-an-underlined-phrase-grows-to-its-sentence` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Dev now marks up with card.markup 2.2.0 on Sonnet 5.6 at effort medium, with whole sentences on,** by the PM's ruling of 2026-12-25. All seven conditions held on the
30 cards, read once. Against 2.0.0 on Sonnet 4.6, which dev used until now, underlining is more
precise (0.484 to 0.542), a little less complete (recall 0.585 to 0.551) and covers 48% of a card instead of 55%.

* **The coach's rule is broken once in 90 marked cards,** on dev: `ld-009`, sample 4. No held-out card has every word underlined. 2.0.0 also does it once in
  90 (`pf-010`, sample 4). v1-e09-t54 takes this on.
* **What the result does not show:** the F1 gain (0.006) is not clear of zero, ten held-out cards are few, and condition 5 holds at its limit, with two cards over three
  quarters underlined.
* **Cost and time a card:** the markup costs about the same ($0.031 against $0.030) and is slower, 12.5 seconds against 7.1.
* **Prod does not move.** Its route, `config/promoted.yaml` and its version constant are unchanged, and its settings refuse the new one.
* **How held-out was run:** samples 4 and 5 were recorded [before the PM's go](#held-out-samples-4-and-5-ran-before-the-go), and the PM ruled that they stand.
* **Whichever of this branch and v1-e09-t55 merges second** has [conflicts to resolve](#devs-version-prods-version-and-v1-e09-t55), none of them in prod's files.

## The seven conditions, read once on all 30 cards

Three samples a card: 20 dev cards and 10 held-out ones. "Now" is card.markup 2.0.0 on Sonnet 4.6, from the committed samples 4 to 6, which dev used until this ruling. "The step" is card.markup 2.2.0 on
Sonnet 5.6 at effort medium with whole sentences. The brackets are 95% paired intervals.

| | Condition | Now to the step | Holds |
|---|---|---|---|
| 1 | Underline precision is up, its interval above zero | 0.484 to 0.542: +0.057 (+0.019 to +0.097) | Yes |
| 2 | Underline F1 is not below | 0.490 to 0.497: +0.006 (-0.020 to +0.032) | Yes |
| 3 | Underline recall falls by at most 0.05 | 0.585 to 0.551: -0.034 (-0.070 to +0.004) | Yes |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.477 | Yes |
| 5 | At most 2 of 30 cards over three quarters underlined | 2, against 5 now | Yes, at the limit |
| 6 | On held-out, neither precision nor F1 is below | Precision 0.508 to 0.587: +0.079 (+0.001 to +0.167). F1 0.492 to 0.505: +0.012 (-0.035 to +0.060) | Yes |
| 7 | At most 3 cuts refused, and no unsupported text | 0 and 0 | Yes |

The averages behind them. The rows without the step are for information only and were never a second candidate.

| Cards | Underlining | Precision | Recall | F1 | Share underlined |
|---|---|---|---|---|---|
| Held-out, 10 | Now | 0.508 | 0.543 | 0.492 | 0.511 |
| | **The step** | **0.587** | **0.519** | **0.505** | **0.454** |
| | 5.6 without the step | 0.620 | 0.461 | 0.492 | 0.365 |
| All 30 | Now | 0.484 | 0.585 | 0.490 | 0.553 |
| | **The step** | **0.542** | **0.551** | **0.497** | **0.477** |
| | 5.6 without the step | 0.582 | 0.493 | 0.487 | 0.389 |

* **Held-out agrees with dev.** Precision and F1 are up and recall is down on both, so the idea was not only a fit to the 20 cards it was found on.
* **What is shown and what is not.** The precision gain is clear of zero. The F1 gain is not, and ten held-out cards are few.
* **Highlighting and the cuts are the same** with and without the step on all 90.

## Every card with every word underlined

Out of 90 marked cards for each: 30 cards, three samples.

| Underlining | Dev | Held-out | Over 0.90 but not every word |
|---|---|---|---|
| 2.0.0, what dev used until this | `pf-010`, sample 4 | None | `ld-017` samples 4 and 5 (0.98, 0.95), `pf-033` sample 4 (0.97) |
| Sonnet 5.6 before the step | None | None | None |
| Sonnet 5.6 after the step | `ld-009`, sample 4 (0.67 before) | None | `policy-002/policy-016`, sample 5 (0.93) |

2.0.0's 90 include one refused cut (`pf-024`, sample 6), which has no underlining to measure.

Cards over three quarters underlined on average, which condition 5 counts:

* **After the step:** `ld-009` (0.80) and `policy-002/policy-016` (0.86).
* **2.0.0 now:** `ld-013` (0.76), `ld-017` (0.92), `pf-033` (0.83), `pf-003` (0.79) and `policy-002/policy-016` (0.84).

## Cost and time a card

| | 2.0.0 on Sonnet 4.6, now | 2.2.0 on Sonnet 5.6, with the step |
|---|---|---|
| Markup, repairs included | $0.0300 | $0.0308 |
| Cut and markup together | $0.0581 | $0.0589 |
| Time for the markup, repairs included | 7.1 s | 12.5 s |
| Slowest first answer | 9.4 s | 21.9 s |
| Repairs in 90 cards | 11 | 0 |

The step runs in code and adds no model cost. The 30 held-out markups cost $0.95.

## The rule

In `LabelledPassages.grown_to_sentences`
([labelled_passages.py](../../packages/debate_core/src/debate_core/evidence/labelled_passages.py)). It runs once, after the model's answer is accepted.

> An underline starts at the first word of its first sentence and ends at the last word of its last sentence, as if the model had named those sentences whole.

| Case | What happens |
|---|---|
| A phrase across two sentences | Both sentences are underlined, as one underline |
| Two phrases in one sentence | One underline of the whole sentence |
| A sentence already underlined whole | Unchanged |
| Two neighbouring sentences, each with a phrase | Two underlines, one a sentence |
| A sentence the cut's edge runs through | Underlined to the edge and no further |
| Highlighting | Exactly where the model put it |
| The article's words | Never changed. Only the positions of the underlining move |

* **The sentences are the ones card.markup 2.2.0 was shown,** split by its own rule (version 1). A card.markup version that names no sentences is refused.
* **How to ask for it:** `CardSelector(whole_sentences=True)`, `--whole-sentences` in the evaluation, or `models.card_markup_whole_sentences` in dev, which is on since
  the PM's ruling. With a card.markup version that names no sentences, `cut` refuses the setting before it fetches or asks anything.
* **A report says so:** `run.whole_sentences` is written only when the step was on, and the report's name ends in `__whole-sentences`. `--as-recorded` reads it
  from the report and refuses the option on a report without it.

## Dev, on the three saved Sonnet 5.6 samples

20 cards, three samples each, against card.markup 2.0.0 on Sonnet 4.6. No model was called. The conditions and the baseline are unchanged.

| | Condition on dev | 2.0.0 to the step | Holds | Without the step |
|---|---|---|---|---|
| 1 | Underline precision is up | 0.473 to 0.519: +0.047 (+0.005 to +0.086) | Yes | 0.563 |
| 2 | Underline F1 is not below | 0.489 to 0.493: +0.003 (-0.030 to +0.035) | Yes | 0.484, missed |
| 3 | Underline recall falls by at most 0.05 | 0.606 to 0.567: -0.039 (-0.088 to +0.013) | Yes | 0.508, missed |
| 4 | Mean share 0.35 to 0.55, beside the coach's 0.50 | 0.489 | Yes | 0.401 |
| 5 | At most 1 of 20 cards over three quarters underlined | 1 (`ld-009`) | Yes | 0 |

* **Conditions 2 and 5 hold with almost no room.** The F1 gain is 0.003 and its interval spans zero, and one card is the most condition 5 allows.
* **These cards cannot confirm the rule,** because the idea was found on them. Held-out decides.
* **Checked on all 60:** the highlighting and the cut are the same with and without the step, and no underline got shorter. 57 of the 60 changed.

## How much of each card is underlined

By characters, spaces left out, as the conditions measure it. The averages are over three samples. Dev first:

| Card | 2.0.0 now | 5.6 before the step | 5.6 after | After, samples 4, 5, 6 | Every word underlined |
|---|---|---|---|---|---|
| ld-003 | 0.51 | 0.40 | 0.49 | 0.49, 0.49, 0.49 | |
| ld-006 | 0.52 | 0.31 | 0.44 | 0.33, 0.51, 0.47 | |
| **ld-009** | 0.55 | 0.54 | **0.80** | **1.00**, 0.77, 0.63 | **After the step, sample 4** (0.67 before) |
| ld-013 | 0.76 | 0.53 | 0.66 | 0.76, 0.61, 0.61 | |
| ld-016 | 0.40 | 0.24 | 0.37 | 0.32, 0.41, 0.40 | |
| ld-017 | 0.92 | 0.41 | 0.49 | 0.49, 0.49, 0.49 | |
| pf-004 | 0.53 | 0.26 | 0.35 | 0.34, 0.37, 0.34 | |
| pf-008 | 0.57 | 0.44 | 0.55 | 0.42, 0.48, 0.74 | |
| pf-010 | 0.68 | 0.52 | 0.56 | 0.88, 0.35, 0.46 | On 2.0.0 now, sample 4 |
| pf-011 | 0.58 | 0.36 | 0.38 | 0.38, 0.43, 0.33 | |
| pf-022 | 0.58 | 0.31 | 0.41 | 0.37, 0.44, 0.44 | |
| pf-024 | 0.43 | 0.31 | 0.40 | 0.34, 0.39, 0.46 | |
| pf-026 | 0.42 | 0.37 | 0.43 | 0.45, 0.45, 0.40 | |
| pf-027 | 0.40 | 0.34 | 0.40 | 0.39, 0.39, 0.42 | |
| pf-033 | 0.83 | 0.63 | 0.73 | 0.78, 0.74, 0.67 | |
| policy-003 | 0.43 | 0.33 | 0.44 | 0.50, 0.27, 0.55 | |
| policy-006 | 0.70 | 0.55 | 0.59 | 0.62, 0.59, 0.55 | |
| policy-011 | 0.62 | 0.48 | 0.58 | 0.56, 0.56, 0.63 | |
| policy-014 | 0.49 | 0.25 | 0.27 | 0.33, 0.15, 0.33 | |
| policy-015 | 0.55 | 0.43 | 0.44 | 0.45, 0.43, 0.42 | |

* **Before the step, no card has every word underlined.** After it, one does. In sample 4 the model marked a phrase in every sentence of `ld-009`.
* **2.0.0 does it too:** `pf-010`, sample 4.
* No other dev card is over 0.90 after the step.

Held-out, where no card has every word underlined in any column:

| Card | 2.0.0 now | 5.6 before the step | 5.6 after | After, samples 4, 5, 6 |
|---|---|---|---|---|
| ld-007 | 0.41 | 0.18 | 0.22 | 0.22, 0.20, 0.23 |
| ld-015 | 0.41 | 0.40 | 0.58 | 0.66, 0.57, 0.49 |
| ld-019 | 0.46 | 0.38 | 0.41 | 0.46, 0.40, 0.38 |
| pf-001 | 0.63 | 0.50 | 0.63 | 0.66, 0.65, 0.58 |
| pf-003 | 0.79 | 0.53 | 0.67 | 0.67, 0.67, 0.67 |
| pf-014 | 0.24 | 0.17 | 0.22 | 0.13, 0.33, 0.19 |
| pf-021 | 0.43 | 0.19 | 0.25 | 0.25, 0.25, 0.25 |
| pf-035 | 0.53 | 0.36 | 0.41 | 0.43, 0.39, 0.41 |
| policy-002/policy-016 | 0.84 | 0.64 | 0.86 | 0.88, 0.93, 0.77 |
| policy-005 | 0.36 | 0.30 | 0.31 | 0.31, 0.31, 0.31 |

## The held-out cap

The budget guard refuses a call when what the run has spent, plus the most that call could cost, is over the cap. One call can cost up to about $0.17 to $0.20.

| One sample of ten cards | Cap needed | Likely spend |
|---|---|---|
| Answers as long as on dev, none repaired | $0.50 | $0.35 |
| The same, the three longest cards repaired | $0.66 | $0.51 |
| The same, every card repaired | $0.93 | $0.77 |
| Every answer as long as the longest seen, every card repaired | **$1.11** | $0.95 |
| Every answer cut off at 16,384 tokens, every card repaired | $3.60 | $3.58 |

* **$1.00 leaves room for a normal run.** It falls short only when every card is repaired and every answer is as long as the longest seen. No answer in 60 on dev
  needed a repair.
* **Proposed, and accepted by the PM: $1.25,** which covers that case too. The last row is not worth a cap: it is a broken run, and it should stop.
* **How it was worked out:** the guard's own prices, the 60 saved dev answers, v1-e09-t26's five Sonnet 5.5 repairs, and the held-out cut lengths already in the
  committed 2.0.0 reports. No held-out text was opened. The longest held-out cut is 8,849 characters and the longest on dev is 3,911, so its figure is an estimate.

## Held-out samples 4 and 5 ran before the go

Charlie ran the block on 2026-12-25, from 21:24 to 21:29. The PM had not yet read the rule and the dev figures, so the go the spec asks for came late. The session had
put the runnable block in its message beside the warning to wait. It should have held the block back until the go.

* **The rule is the committed one.** `507aace` was committed at 21:16:41 Central. The model gave its first held-out answer at 21:24:34, and that file is dated
  21:24:45. No code, test, prompt or config file changed between that commit and the reading. After the sync the same commit is `bbea50b`, with its author date kept.
* **Recorded:** samples 4 and 5, ten cards each, `exit=0`, no repair, no refusal and no unsupported text. Sample 6 was not started: the block stopped because $3.96 was
  left, under its $4.25.
* **Which block:** the second version, with a daily limit of $30 and the normal monthly one. Each sample's cap was $1.25, which the PM accepted afterwards.
* **What the session had seen when the PM ruled:** the lines the block prints, which give each sample's selection F1, underline recall and read-text completeness, with
  and without the step. It had not opened the reports or answers, compared them with the baseline, or worked out any condition.
* **What this closed:** the rule could no longer change (the spec's forbidden list). That ended the session's proposal, made at the first stop, to leave a card's
  underlining as the model put it when growing would underline every word.

**The PM's ruling, 2026-12-25,** made from the rule and the dev figures, without having seen the held-out lines:

* Samples 4 and 5 stand, on condition that the first held-out answer is dated after `507aace`. It is, by 7 minutes 53 seconds.
* Sample 6 is recorded once. The cap is $1.25 for all three samples, because the worst likely run needs $1.11.
* The rule stays exactly as committed. Every card with every word underlined is reported before and after the step, on dev and held-out, beside 2.0.0's. The PM weighs it
  when ruling on dev, even if all seven conditions hold, because the coach's rule is that it must never happen.
* ac1's last 12 replays are finished before the result is read.

**Sample 6** was recorded after that ruling, once, from 21:44 to 21:46: `exit=0`, no repair, no refusal and no unsupported text. The conditions were read after it.

## Dev's move

**The PM's ruling, 2026-12-25: A.** Dev moves to card.markup 2.2.0 on Sonnet 5.6 at effort medium, with the whole-sentence step on. Dev only.

| What | Before | Now |
|---|---|---|
| `card_markup_version` in `config/profiles/dev.toml` | 2.0.0 | 2.2.0 |
| `card_markup_whole_sentences` in the same file (new setting) | Off | On |
| card.markup's route in `config/model_routing.dev.yaml` | complex_reasoning's, Sonnet 4.6 on Bedrock | Its own: Sonnet 5.6 on the Claude API, effort medium, 16,384 tokens, 600 seconds |
| A card.markup repair | Sonnet 4.6 | Sonnet 5.6, as every repair follows its call |

* **It takes effect** when a dev build made after the merge is installed. An installed build keeps the settings it was built with.
* **A dev cut now needs the Claude key for both calls.** It already needed it for card.select.
* **To go back:** [the data page](../data/card-span-whole-sentences.md#going-back-to-200) has the two edits.
* **The web cut worker refuses the setting,** as it refuses dev's other trial settings.

## Dev's version, prod's version, and v1-e09-t55

| | Version | Route |
|---|---|---|
| Dev | `config/profiles/dev.toml` | `config/model_routing.dev.yaml` |
| Prod | The pin in `config/promoted.yaml`, with `CARD_MARKUP_VERSION` in `card_selection.py` | `config/model_routing.prod.yaml` |

**No line that sets prod's version is touched here, and v1-e09-t55 touches no line that sets dev's.** Its branch (`28ded98`) moves prod's pin and the constant to 2.0.0. The two edit
`card_selection.py` in different places, and that merges cleanly.

A trial merge conflicts in six files, all comments, documents and tests. Whichever merges second keeps:

| File | What to keep |
|---|---|
| `config/profiles/dev.toml` | This branch's comment and both settings. v1-e09-t55 edits only the comment above `card_markup_version` |
| `test_card_markup_version_setting.py` | Dev on 2.2.0 with the step on (here), and the manifest at 2.0.0 (v1-e09-t55) |
| `test_cut_smoke.py` | v1-e09-t55 removes the answer by number that this branch now writes for 2.2.0. Keep it, for `DEV_MARKUP_VERSION`, beside v1-e09-t55's for 2.0.0 |
| `test_card_span_runner.py`, `card-span-committed-reports.md` | Both lists. The counts add up: 34 of 59 reproduce, 28 on golden set 2 |
| `card-span-markup-by-number.md` | Dev has left 2.0.0 (here), and prod is on it (v1-e09-t55) |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-underlined-phrase-grows-to-its-sente` | Done | The rule, the switch, the dev figures, the held-out reading and dev's move |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the rule is committed with tests shown failing first, before any held-out answer; its dev figures are here; with the step off every committed report still replays | PASS | `507aace`. Red first: 6 of the 7 rule cases and the evaluation's test failed against a step that did nothing. "Already whole" passed, as it should. Dev figures above. All 24 committed reports that can be replayed did so with the step off, and each reproduced: the 12 with dev cards only before the first stop, and the 12 with held-out cards after the PM's go and before any condition was read |
| ac2: the PM's go, three held-out samples, the seven conditions read once | PASS | The PM's go and ruling are [recorded](#held-out-samples-4-and-5-ran-before-the-go), including that samples 4 and 5 came before it. Three samples, each `exit=0`. [The seven conditions](#the-seven-conditions-read-once-on-all-30-cards) were read once, with `tests.evals.card_spans.markup_choice_rule` unchanged |
| ac3: the ruling on dev, or the step removed | PASS | All seven hold, so the report asked for the ruling, with the [cost and time a card](#cost-and-time-a-card). The PM ruled A, and [dev moved](#devs-move) |
| Node: `pytest tests/evals/card_spans packages/debate_core/tests/evidence -k "markup or sentence"` | PASS | 565 passed, after the last code change |

## Checks

| Command | Result |
|---|---|
| `pytest tests/evals/card_spans` | 644 passed |
| `pytest` on the labelled markup, paragraph edge, sentence and span merge tests | 180 passed |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports` | Clean. 24 contracts kept |
| Planted breaks in the rule: highlights grown too, only the end grown, only the start grown, phrases not joined, whole paragraph | 5 of 5 caught, each at its own assertion |
| The held-out block, rehearsed on dev with a one-cent cap | With no saved markup it is refused before any call. With the saved answers all three samples end `exit=0`, and every report equals the committed one or the dev replay |

After the sync onto dev (`2771c56`, with v1-e09-t46 in it):

| Command | Result |
|---|---|
| The three conflicts | Resolved as the PM said: both options, both docstrings and both arguments kept, and the suffix in `_stem` after `__no-types` and before the sample's |
| `run_card_span_eval.py --as-recorded` on the nine new reports, no model call | 9 of 9 reproduce. Compared with the reports the ruling was made on, every figure is the same and only the commit they name differs |
| `markup_choice_rule` on the committed reports | The same seven figures |
| Planted breaks in the setting, its two refusals, the worker's refusal, dev's two files and the report's name | 8 of 8 caught |
| `tests/smoke/test_cut_smoke.py`, by name | 12 passed. A dev build cuts with 2.2.0 and the step on, offline |
| `ruff format --check .`, `ruff check .`, `pyright` (whole project), `lint-imports`, `check_thin_handlers.py` | Clean. 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| The affected set, once: `scripts/affected_tests.py --run --slow` | 619 test files in 516 s: 19,289 passed, 3 failed. Slow tests: 42 passed. The 3 assumed that dev routes only card.select on its own. Fixed, and `test_compare_evals.py` and `test_stamp_build.py` rerun by name: 188 passed |

**Left to the pull request's CI, which must be green before the merge:**

* 236 test files that reach `settings.py` only through the root `conftest.py`.
* 61 files in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, of which `test_cut_smoke.py` was run here by name.

## Files changed

* **The rule and its switch:** `labelled_passages.py` and `card_selection.py` in `packages/debate_core`.
* **The setting:** `settings.py`, with prod's refusal, `cut_jobs/worker_settings.py`, and `debate_cli`'s `container.py`, which gives it to `cut`. `doctor.py`'s text names
  the new route.
* **Dev's move:** `config/profiles/dev.toml` and `config/model_routing.dev.yaml`. `config/candidate_routing.claude-5-6.yaml` changes only its comment.
* **The evaluation:** `scripts/run_card_span_eval.py`, `runner.py` and `report.py`.
* **Reports, in `tests/evals/baselines/card_spans/`:** nine, each JSON and Markdown. Three dev and three held-out with the step, and the three held-out as answered. They hold
  scores, counts, ids and digests, and no card text.
* **Documents:** [card-span-whole-sentences.md](../data/card-span-whole-sentences.md) is new. The three other card span pages and two runbooks follow the move. The command on
  v1-e09-t26's page is narrower, because its wildcard would have picked up the new dev reports.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6, in 13 cases. The rule: its seven cases, the switch being off, and one recording scored both ways. The setting: it reaches the document `cut` writes, a version with no sentences is refused, prod refuses it. One more case has the cut worker refuse it | 1: dev's 2.0.0 markup pin, replaced by one for the new version, route and step | About 1 |

## Deviations from the spec

* **Held-out samples 4 and 5 were recorded before the PM's go,** because the session showed a runnable block beside the warning to wait. The PM ruled afterwards, from
  the rule and the dev figures, that they stand. [What happened](#held-out-samples-4-and-5-ran-before-the-go).
* **Files outside the spec's packages.** Turning the step on in dev needs `debate_cli`'s `container.py`, so that file, `doctor.py`'s text and their tests changed, with one
  test case in `debate_workers`, two runbooks and `tests/smoke`. The PM's ruling asks for the move, and the spec's list does not name them.
* **A new setting.** The spec names none. It follows `card_markup_version`'s pattern: dev only, refused in prod.

## Decisions and assumptions

* **The 12 committed reports with held-out cards were replayed after the go.** A replay loads those cards' text, and the PM asked for nothing held-out to be opened before it.
* **The held-out block scores the same answers twice,** with the step and then without it, because the spec asks for both. The second is for information.
* **The committed reports were made again after the sync,** so that the commit they name is on this branch. Their figures are the ones the PM ruled on.
* **Untyped cuts move too.** Only typed cuts were measured, as when dev moved to 2.0.0.

## Operator follow-ups

None now. Sample 6 was the last recording, and its command was removed from this report so that it is not run twice.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **No card with every word underlined, for any card.markup version (v1-e09-t54, by the PM's ruling).** Nothing was built here. The known cases from these samples are `ld-009`,
  sample 4, with the step, and `pf-010`, sample 4, for 2.0.0.
* **If the step is ever proposed for prod:** the promotion gate (`scripts/compare_evals.py`) does not read `run.whole_sentences`, so it would accept a report made with the
  step for a prod that does not take it. No task has this yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:**

The task is met: one rule was fixed first, three held-out samples were read once, and all seven conditions hold. Checked at 4b21a5c.

* **The rule came first.** Its commit has an author date of 21:16:41 Central on 2026-12-25, and the first held-out answer is from 21:24:45. The rebase kept that date and changed neither the rule's code nor its tests: both are the same files as in 507aace. `markup_choice_rule.py` is the same as on dev.
* **The conditions recompute** from the six committed reports, figure for figure. The held-out reports without the step are for information only.
* **Prod refuses the new setting,** from its profile or a machine's own variable, and the web cut worker refuses it too. Prod's pin, route and profile are not changed here.
* **`container.py`** passes the setting to `cut`, and refuses it before any fetch or model call when the card.markup version names no sentences. A test reads the finished document with the setting on and off.
* **Not checked by me:** the replays without a model call. They need the saved answers on the operator's Mac, so they rest on this report.
* **On dev after `v1-e09-t55`** I rehearsed the sync. All six conflicts are comments, documents and tests, and are settled as this report says. In the smoke test, the committed answers now serve both card.markup versions. One line of `prompt-promotion.md` also follows prod's pin. About 11,900 tests passed there, slow ones included. The 1 that failed is about my machine and not this change.
* **Nothing private is in the branch.** The new reports hold counts, scores and ids.

Rulings on what is left:

* **The files outside the spec's list are accepted as a deviation.** Dev's move needs them.
* **A card with every word underlined goes to `v1-e09-t54`:** `ld-009` in one of three samples with the step.
* **The promotion gate does not read whether a report was made with the step on.** That has to be fixed before the step is proposed for prod.
