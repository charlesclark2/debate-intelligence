# Session report: v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0

| | |
|---|---|
| Task | `v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0` — card.select 1.1.1, which cuts one passage, is measured with card.markup 2.0.0 on prod's model |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t49-card-select-1-1-1-measured-with-markup-2-0-0.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t49-card-select-1-1-1-measured-with-markup-2-0-0.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t49-card-select-1-1-1-measured-with-markup-2-0-0` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The pair does not pass the promotion gate, so nothing is pinned.** `card.select` 1.1.1 with `card.markup` 2.0.0 passed the
five conditions on the dev cards. On all 30 cards the gate fails it on two rules, both on selection F1: the held-out cards fell
from 0.688 to 0.600 (at most 0.020 lower is allowed), and LD is at 0.653, under its floor of 0.66. Both rules score only the
cut, which is `card.select`'s part. Underline recall passes everywhere, and the coach accepts the underlining for students'
cuts. Two held-out cards were answered with several passages, both by a repair.

**The PM ruled on 2026-12-25: nothing is pinned.** `card.select` 1.1.1 stays released, locked and unpinned. No pin, route,
constant, named report or threshold changed. The PM files the follow-up, `card.markup` 2.0.0 on prod's own cuts, as a new task.

## The dev cards' result (2026-12-25)

**All five conditions hold.** The 20 dev cards were recorded once by the operator, with `card.select` 1.1.1 and
`card.markup` 2.0.0 on prod's route, for $1.03. The replay reproduces the recording. The held-out cards were
not recorded until the PM had read this.

| | Asks | `v1-e09-t48` | The pair | Holds |
|---|---|---|---|---|
| 1 | No card answered with several passages (the answer used) | 8 of 20 | 0 of 20 | yes |
| 2 | No unsupported text | 0 | 0 | yes |
| 3 | No more cards refused | 0 | 0 | yes |
| 4 | Selection F1 at most 0.02 lower | 0.538 | 0.557 | yes |
| 5 | Underline recall at most 0.02 lower | 0.321 | 0.471 | yes |

`pf-024`'s first answer named two passages. It was refused for quoting the article in its rationale, and its repair named one.
The rule counts the answer that is used, so condition 1 holds.

**The model underlines about twice as much of a cut as the coach does.** Precision did not rise with recall.

| Mean per card | `v1-e09-t48` | The pair |
|---|---|---|
| Share of a cut underlined | 0.396 | 0.639 |
| The coach's share of those same cuts | 0.307 | 0.321 |
| The coach's share of the coach's own cuts | 0.393 | 0.393 |
| Cards over three quarters underlined | 2 of 20 | 7 of 20 |
| Cards underlined more than the coach underlined the same cut | 13 of 20 | 19 of 20 |
| Underline precision | 0.424 | 0.419 |

**The cuts are shorter.**

| | `v1-e09-t48` | The pair |
|---|---|---|
| Selection precision | 0.733 | 0.790 |
| Selection recall | 0.597 | 0.503 |
| Cut length in scored characters: median, mean, longest | 1,638, 3,425, 14,919 | 1,484, 1,963, 7,620 |
| Grew by more than 3,000 characters when joined | 4 | 0 |
| Cost of a card: average, dearest | $0.055, $0.113 | $0.051, $0.092 |

Selection F1 rose on 7 cards, fell on 5 and did not move on 8. Its mean rests on a few large moves: `pf-033` +0.539 and
`policy-015` +0.411, against `ld-017` -0.712 and `pf-024` -0.483.

**LD may fail the gate's floor.** The floor is 0.66 on selection F1 over all 9 LD cards. The 6 dev ones average 0.615
(0.713 in `v1-e09-t48`), so the 3 held-out ones must average 0.751 or more. In `v1-e09-t48` they averaged 0.730.

## The coach reads the underlining first (the PM's ruling B, 2026-12-25)

The five conditions stand as committed. The 10 held-out cards stay unrecorded until the coach has answered and the PM says
go. If the coach's last answer is no, nothing more is recorded or pinned, and the PM rules on what follows. The answers do
not change the pass rule or its result.

The page was made from the saved dev answers, with no model call. It holds article text, so it stays on the operator's Mac,
outside the repository. It shows 8 dev cards and no held-out card:

| Card | Why it is in | Model's share of the cut | Coach's share of the same cut | Coach's share of the coach's own cut |
|---|---|---|---|---|
| `policy-006` | Policy's highest share | 95% | 58% | 45% |
| `policy-015` | Policy's median | 79% | 57% | 57% |
| `ld-017` | LD's highest share, and the largest fall in selection F1 | 83% | 33% | 23% |
| `ld-009` | Nearest LD's median | 58% | 42% | 42% |
| `pf-022` | PF's highest share | 100% | 0% | 54% |
| `pf-004` | PF's median | 58% | 39% | 41% |
| `pf-024` | The second largest fall | 55% | 51% | 47% |
| `pf-026` | The next largest fall, since `ld-017` was already in | 71% | 0% | 72% |

* **A tie in LD.** `ld-006` and `ld-009` are equally near LD's median. `ld-009` was taken because more of it is underlined.
* **On `pf-022` and `pf-026`** the model and the coach cut different passages, with no text in common.

### The coach's answers, as given (2026-12-25)

**"Is this underlining acceptable for students' cuts, yes or no?" Yes.**

"Would you read this underlining in a round as it is, after light trimming, or not at all?"

| Card | Answer | Note |
|---|---|---|
| `policy-006` | After light trimming | "I would absolutely trim it, but also our own highlighting of it after the trim would work too." |
| `policy-015` | As it is | "The underlining from the model is good. And we would highlight it down a bit more rather than trimming." |
| `ld-017` | After light trimming | |
| `ld-009` | After light trimming | |
| `pf-022` | After light trimming | "The model underlined every word which shouldn't be the case ever." |
| `pf-004` | After light trimming | |
| `pf-024` | As it is | |
| `pf-026` | As it is | "I would just highlight the card down a bit." |

"Is the model's passage a usable card for this need?" `ld-017`: Yes. `pf-024`: Yes.

So 3 cards as they are, 5 after light trimming and none refused. The PM then gave the go for the held-out cards (2026-12-25).

## The held-out recording stopped partway (2026-12-25)

**It stopped on its own $1.00 cap, with $0.43 spent. No held-out card was scored until all ten were finished.**

* **Saved:** 12 answers. `ld-007`, `ld-015`, `ld-019`, `pf-001` and `pf-003` are finished. `pf-014`'s first `card.select`
  answer is saved too: its rationale ran past 1,000 characters, so it needs a repair.
* **Not asked:** `pf-014`'s repair and markup, and all of `pf-021`, `pf-035`, `policy-002` and `policy-005`.
* **Why:** the budget guard admits a call only when its worst case fits under the cap. `pf-014`'s article is 132,519
  characters, so its repair could have cost up to $0.69, and $0.57 was left. The session proposed the $1.00 cap from the
  expected cost and did not work out that worst case.

**The PM ruled A: continue the same recording** (2026-12-25). The 12 saved answers are reused as they are, `pf-014`'s refused
one included, and no card is scored before all ten are finished.

**The cap for the rest is $2.00.** The guard's own pricing was run on every call still to be made, repairs included, from
sizes alone. "Needs" is that call's worst case plus what the calls before it are likely to have cost.

| Every call repaired, and cuts of up to | The most any call needs |
|---|---|
| 8,000 characters | $1.54 |
| 16,000 characters, about double the longest dev cut | $1.59 |
| The whole article, on every card | $2.34 |

So $1.25 could refuse a normal run. $2.00 could not: only whole-article cuts with every call repaired would pass it.

**It finished on the second run** (exit 0). The 12 saved answers were reused and 14 were asked for: 4 of `card.select`, 5 of
`card.markup` and 5 repairs. The first run cost $0.43 and the second $0.62, **$1.06 for the ten cards**. No question was asked twice.

## All 30 cards, and the gate (2026-12-25)

One cassettes root holds both recordings. The replay of split `all` from it made
[the committed report](../../tests/evals/baselines/card_spans/card.select-1.1.1+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2.md),
with no model call. The gate was run on it locally in two ways: `compare_evals.py compare` against prod's baseline with main's
thresholds, and `compare_evals.py gate` in a scratch clone whose `config/promoted.yaml` named the pair. Both exit 1 with the same
two failures.

| Gate rule | Asks | Prod's baseline (`v1-e09-t48`) | The pair | Result |
|---|---|---|---|---|
| Unsupported text, 30 cards | 0 | 0 | 0 | pass |
| Refused cards, 30 cards | no more than 0 | 0 | 0 | pass |
| **Selection F1, held-out** | at most 0.020 lower | 0.688 | 0.600 | **FAIL** |
| Underline recall, held-out | at most 0.020 lower | 0.425 | 0.580 | pass |
| Policy selection F1 | 0.61 or more | 0.667 | 0.723 | pass |
| Policy underline recall | 0.36 or more | 0.414 | 0.665 | pass |
| **LD selection F1** | 0.66 or more | 0.718 | 0.653 | **FAIL** |
| LD underline recall | 0.31 or more | 0.364 | 0.559 | pass |
| PF selection F1 | 0.41 or more | 0.465 | 0.444 | pass |
| PF underline recall | 0.27 or more | 0.321 | 0.395 | pass |

### What moved

**On held-out, three cards fell, one rose and six did not move.**

| Card | Baseline | The pair | Paragraphs, baseline | Paragraphs, the pair |
|---|---|---|---|---|
| `pf-001` | 0.475 | 0.000 | 4 and 11-13, joined | 4-5 |
| `policy-005` | 1.000 | 0.642 | 6 | 6-7 |
| `pf-014` | 0.922 | 0.794 | 448-456 | 449-456 (its first answer: 445-456) |
| `policy-002` | 0.917 | 1.000 | 8-28, joined | 2-28, joined |

**LD's miss is one card.** `ld-017` fell 0.712: 1.1.0 named seven passages that joined into a cut holding all of the coach's long one, and
1.1.1 named only the first of them, paragraphs 1-3. The three held-out LD cards were cut exactly as before.

| LD card | Split | Selection F1, `v1-e09-t48` | The pair | Underline recall, `v1-e09-t48` | The pair |
|---|---|---|---|---|---|
| `ld-003` | dev | 0.310 | 0.310 | 0.070 | 0.154 |
| `ld-006` | dev | 0.885 | 0.827 | 0.436 | 0.729 |
| `ld-007` | held-out | 0.899 | 0.899 | 0.374 | 0.862 |
| `ld-009` | dev | 0.995 | 0.995 | 0.326 | 0.707 |
| `ld-013` | dev | 1.000 | 1.000 | 0.800 | 0.950 |
| `ld-015` | held-out | 0.437 | 0.437 | 0.419 | 0.737 |
| `ld-016` | dev | 0.181 | 0.363 | 0.058 | 0.085 |
| `ld-017` | dev | 0.904 | 0.192 | 0.269 | 0.144 |
| `ld-019` | held-out | 0.853 | 0.853 | 0.521 | 0.660 |
| Mean | | 0.718 | 0.653 | 0.364 | 0.559 |

### Two held-out cards were answered with several passages

Both answers came from a repair, though a repair is given the whole prompt again, 1.1.1's rule included. Both grew by more than
3,000 characters when joined.

* **`policy-002`** (the same card as `policy-016`). Its first answer kept the rule: one passage, paragraphs 2-28. It was refused
  for quoting 17 words of the article in its rationale. The repair named 2-11 and 28, leaving out 5,470 characters: the
  article's sections on other risks and on cost, and most of its conclusion. That text is off the claim, so 1.1.0's kept
  line ("only to leave out text between them that is off the claim") fits what the repair did. Joined, the cut is the
  first answer's again, and it scores 1.000.
* **`pf-021`**. Its first answer named paragraphs 16, 28 and 34, while its rationale said the paragraphs between them had to be
  included. It was refused for a rationale over 1,000 characters. The repair named 16 and 34, leaving out 16,779 characters:
  background history and other disputes. The kept line fits the repair, but not the first answer, which stated the rule and
  still listed three passages. Joined, the cut is the same as `v1-e09-t48`'s and scores the same, 0.246.

Over all 30 cards, 28 first answers named one passage (17 for 1.1.0). The two that did not are `pf-021` and `pf-024`. One
sample cannot show that the kept line is the cause. Several passages cost no selection F1 on held-out.

### Every figure beside the version 2 baseline

Means per card; "→" goes from `v1-e09-t48` to the pair.

| | Dev, 20 cards | Held-out, 10 cards | All 30 |
|---|---|---|---|
| Selection F1 | 0.538 → 0.557 | 0.688 → 0.600 | 0.588 → 0.572 |
| Selection precision | 0.733 → 0.790 | 0.767 → 0.673 | 0.744 → 0.751 |
| Selection recall | 0.597 → 0.503 | 0.763 → 0.699 | 0.652 → 0.568 |
| Underline recall | 0.321 → 0.471 | 0.425 → 0.580 | 0.356 → 0.507 |
| Underline precision | 0.424 → 0.419 | 0.553 → 0.489 | 0.467 → 0.442 |
| Refused cards | 0 → 0 | 0 → 0 | 0 → 0 |
| Answered with several passages | 8 → 0 | 4 → 2 | 12 → 2 |
| Grew by more than 3,000 characters when joined | 4 → 0 | 2 → 2 | 6 → 2 |
| Cut length, median (scored characters) | 1,638 → 1,484 | 2,982 → 2,134 | 1,983 → 1,651 |
| Cut length, mean | 3,425 → 1,963 | 4,082 → 3,888 | 3,644 → 2,605 |
| Cut length, longest | 14,919 → 7,620 | 15,631 → 15,631 | 15,631 → 15,631 |
| Cost of a card, average | $0.055 → $0.051 | $0.068 → $0.106 | $0.059 → $0.070 |
| Cost of a card, dearest | $0.113 → $0.092 | $0.134 → $0.256 | $0.134 → $0.256 |

**For `v1-e42-t11`: the dearest card cost $0.2563.** It is `pf-014`, whose article is 132,519 characters and whose first answer
needed a repair, so the article was sent twice. It cost $0.1342 in `v1-e09-t48`, without one.

### The density risk, beside underline recall

No gate rule checks how much is underlined, and more underlining raises recall by itself. Precision did not rise with it.

| | Dev | Held-out | All 30 |
|---|---|---|---|
| Underline recall | 0.321 → 0.471 | 0.425 → 0.580 | 0.356 → 0.507 |
| Share of a cut the model underlined | 0.396 → 0.639 | 0.303 → 0.471 | 0.365 → 0.583 |
| The coach's share of those same cuts | 0.307 → 0.321 | 0.361 → 0.328 | 0.325 → 0.323 |
| The coach's share of the coach's own cuts | 0.393 | 0.352 | 0.379 |
| Cards underlined more than the coach underlined the same cut | 13 → 19 of 20 | 5 → 9 of 10 | 18 → 28 of 30 |
| Cards over three quarters underlined | 2 → 7 | 0 → 1 | 2 → 8 |
| **Cards with every word underlined** | 0 → 1 (`pf-022`) | 0 → 0 | 0 → 1 |

The coach's own words for the usual amount are "about half". The model is over that on dev and near it on held-out. The
every-word count is reported, not judged: no card is refused or shortened for it.

## The PM's decision (2026-12-25)

**Nothing is pinned.** The result stands as read: held-out selection F1 and LD's selection F1 failed. There is no second
recording and no floor is lowered. The coach had accepted the underlining for students' cuts the same day; with no pin, there is
nothing more for the coach to agree to in this task.

**Why 1.1.1 failed.** It answers with one passage on 28 of 30 cards, but the single passage loses argument that 1.1.0's joined
passages held:

| Card | Split | Selection recall, 1.1.0 → 1.1.1 | Selection precision, 1.1.0 → 1.1.1 | What happened |
|---|---|---|---|---|
| `ld-017` | dev | 1.000 → 0.106 | 0.825 → 1.000 | Only the first of seven passages was kept |
| `pf-001` | held-out | 0.591 → 0.000 | 0.397 → 0.000 | The passage holding the coach's text was dropped |
| `policy-005` | held-out | 1.000 → 1.000 | 1.000 → 0.473 | Nothing was lost: a paragraph the coach left out was added |

The ruling names `policy-005` with the other two. Its score fell for the opposite reason: 1.1.0 had cut one passage there, the
coach's own, and 1.1.1 kept all of it and cut one paragraph more.

## For the follow-up: the saved card.select answers

`card.markup` 2.0.0 on prod's own `card.select` 1.1.0 cuts can reuse **all 36 saved `card.select` answers: 30 first answers and 6
repairs**, covering all 30 cards. They are on the operator's Mac, from `v1-e09-t48`'s recording:

* First answers: `~/.debate-intelligence/prod-baseline-golden-2/cassettes/complex_reasoning/card.select/`
* Repairs: `~/.debate-intelligence/prod-baseline-golden-2/cassettes/complex_reasoning/model.repair/`. That folder also holds
  `card.markup` 1.1.0's 7 repairs, which cannot be reused.

This was tested offline with `--reuse` on that cassettes root, `--select-version 1.1.0`, `--markup-version 2.0.0` and
`config/model_routing.prod.yaml`, with a stand-in for the model. All 36 were reused, and the only calls left were the 30 of
`card.markup`, before any repairs. It holds while the golden set stays at version 2 and `card.select` 1.1.0's route, answer schema
and repair prompt do not change.

Each file is named by its key; the first 12 characters are given.

| Card | First answer | Repair |
|---|---|---|
| `ld-003` | `9d0349681539` |  |
| `ld-006` | `0cb8851d1b10` |  |
| `ld-007` | `8b2c9319f6ca` |  |
| `ld-009` | `85c981e7b706` | `3a9ae45cd932` |
| `ld-013` | `a62b08d329aa` |  |
| `ld-015` | `05baead8d335` |  |
| `ld-016` | `06b49ca6d95a` |  |
| `ld-017` | `c0a7ac90797d` | `c6bb9612c118` |
| `ld-019` | `562ec9112b52` |  |
| `pf-001` | `9d8120e345c9` |  |
| `pf-003` | `1ca6be76d20d` | `64a2c602abfc` |
| `pf-004` | `ddb9920dddcd` |  |
| `pf-008` | `caa1c054b08f` | `af537676ac5a` |
| `pf-010` | `3fb0b638b223` |  |
| `pf-011` | `3c299131984b` |  |
| `pf-014` | `ea283d23a3dd` |  |
| `pf-021` | `548287f8dee4` |  |
| `pf-022` | `2476aefe8bb0` |  |
| `pf-024` | `1d0dece026c0` |  |
| `pf-026` | `95ceabc80155` |  |
| `pf-027` | `bf293ba9aae6` | `2d45cab85aa3` |
| `pf-033` | `74a0f7d03151` |  |
| `pf-035` | `cb2153939370` |  |
| `policy-002`, `policy-016` | `a13183142a9d` | `2b932099d812` |
| `policy-003` | `350035b4bacd` |  |
| `policy-005` | `ad8fdf52270f` |  |
| `policy-006` | `87da943626d4` |  |
| `policy-011` | `6a70827e28c1` |  |
| `policy-014` | `393457615798` |  |
| `policy-015` | `e1ad6ce668b7` |  |

## For `v1-e42-t11`: the facts only

The PM and the coach decide which versions the worker uses. All 30 golden cards, one recording each, on Sonnet 4.6 on Bedrock:

| | `card.select` 1.1.0 + `card.markup` 1.1.0 | `card.select` 1.1.1 + `card.markup` 2.0.0 |
|---|---|---|
| Cards answered with several passages, then joined | 12 | 2 |
| Of those, grew by more than 3,000 characters | 6 | 2 |
| Which grew | `ld-017`, `pf-021`, `pf-024`, `pf-027`, `pf-033`, `policy-002` | `pf-021`, `policy-002` |
| Cuts over 8,000 scored characters | 4 | 1 |
| Longest cuts (scored characters) | `pf-021` 15,631; `pf-033` 14,919; `ld-017` 13,012 | `pf-021` 15,631; `policy-002` 7,973; `pf-027` 7,620 |
| Dearest cards | `pf-014` $0.1342; `pf-021` $0.1200; `ld-009` $0.1133 | `pf-014` $0.2563; `pf-021` $0.1803; `ld-007` $0.1608 |
| Average cost of a card | $0.0593 | $0.0695 |

These costs are for the cut alone, repairs included, and not for the search before it.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `card-select-1-1-1-measured-with-markup` | Done: measured, and nothing pinned | Its check passes. The pair fails the gate, so no pin, constant or named report moved. |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The PM approved the text and the pass rule before the first recording. `test_select_1_1_1_is_1_1_0_with_1_4_0_s_one_passage_rule_and_nothing_else` passes. The rule (`tests/evals/card_spans/one_passage_rule.py`) was committed in `cf527e2` and has not changed since. |
| ac2 | PASS | The dev result was read against the rule and recorded in `afbd0ac`: all five hold. One cassettes root holds dev and held-out, and the split `all` report is committed in `0b1abef`. |
| ac3 | PASS | "Every figure beside the version 2 baseline" and "The density risk, beside underline recall" above. The dearest card cost $0.2563. |
| ac4 | PASS | "The PM's decision (2026-12-25)" above: nothing is pinned. The coach's answers are recorded with the same date. Dev's pins, constants and named report have not moved: `git diff origin/dev...HEAD -- config packages/*/src` is empty. |
| Node check | PASS | `pytest test_promotion_manifest.py test_card_select_candidates.py`, run with the pass rule's tests → 87 passed |

## Files changed

* **`prompts/`:** `card/select@1.1.1.md`, and its entry in `prompts.lock.json`.
* **`tests/evals/card_spans/`:** the pass rule and its tests; the runner now records how many passages each card's answer named
  and how many characters joining added; the two new reports are in the lists of committed reports.
* **`tests/evals/baselines/card_spans/`:** the pair's reports for the dev cards and for all 30.
* **`scripts/run_card_span_eval.py`:** writes those two counts to the local detail file, never to a committed report.
* **`packages/debate_core/tests/application/test_card_select_candidates.py`:** 1.1.1 as a candidate, and the test of its one difference.
* **`packages/debate_core/tests/evidence/test_paragraph_edges.py`:** 1.1.1 in the list of released versions.
* **`docs/data/`:** the two reports and the counts in `card-span-committed-reports.md`; why 1.1.1 is unpinned in
  `card-span-select-candidates.md`.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 22 cases from 5 new tests and the new versions and reports in existing ones | 0 | Under 1 for the new tests |

### Checks run

* **Affected set** (`scripts/affected_tests.py --run --slow`), on `b1f0c5b`: **7,349 passed, 0 failed, 2 expected failures** in 181 s,
  and the slow tests, 1 passed in 21 s. Only this section of the report changed after it.
* **An earlier run**, on `0b1abef`, had 1 failure: `test_every_released_card_select_version_is_covered_here`, whose list of released
  versions did not name 1.1.1. The list now does.
* **ruff, ruff format, pyright (0 errors), lint-imports (24 kept, 0 broken), `validate_specs.py`, links and command blocks:** clean.
* **Seven planted breaks** in the prompt, the rule and the passage count were all caught, before the first recording.
* **Left to the pull request's CI:** 6 files, 31 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. This task changed none of them.

## Deviations from the spec

* **The held-out recording took two runs.** The first stopped on the session's cap; the PM ruled that the same recording
  continue. Each question was still asked once.
* **`scripts/run_card_span_eval.py` is outside the listed packages.** Without its two lines nothing would show whether a card
  was answered with several passages, because cuts are joined before they are scored.

## Decisions and assumptions

* **1.1.0's line on several passages stays in 1.1.1** (the PM's ruling A, 2026-12-25).
* **Condition 1 counts the answer that is used,** not a refused first answer. That is what the committed rule reads.
* **The gate was run without a pin.** `compare` needs none; the `gate` run changed `config/promoted.yaml` only in a scratch clone.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **The next `card.markup` version never underlines every word.** The coach, on `pf-022`: "The model underlined every word which
  shouldn't be the case ever."
* **`card.markup` 2.0.0 with prod's `card.select` 1.1.0** has not been measured on prod's model. The PM is filing it. The cuts would be prod's own, so
  both selection rules would give the baseline's figures, and prod's saved `card.select` answers can be reused (`--reuse`).
  Measuring 1.1.1 with `card.markup` 1.1.0, which the spec offers, is not worth paying for: its cuts are these same cuts, so
  it fails the same two rules.
* **A repair can undo the one-passage rule.** `policy-002`'s first answer kept it and was refused only for its rationale; the repair
  then named two passages. This belongs to whoever next changes the repair prompt or `card.select`.
* **`v1-e42-t11`** (students' web cutting) was waiting for this pair. The PM and the coach decide its versions.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:**

* **Read:** `c5c59c5`. The task is complete although the pair failed: its criteria ask for a measurement, a decision with its date, and pins that move together or not at all.
* **The failure is confirmed.** The PM ran `compare_evals.py compare` on the two committed reports and got the same two failures: held-out selection F1 0.688 to 0.600, and LD's selection F1 0.653 under its floor of 0.66. The PM worked out the means, lengths, shares and costs again from the reports, and they match this report and `docs/data`.
* **Nothing moved.** No file under `config/` or in any package's source changed. `card.select` 1.1.1 is released and locked, no pin names it, and it differs from 1.1.0 in the one-passage rule alone.
* **The pass rule** was committed in `cf527e2`, before the first recording, and has not changed since.
* **The held-out recording's stop** on its $1.00 cap is recorded, with the PM's ruling to continue. Each question was asked once, and no card was scored before all ten were finished.
* **The correction on `policy-005` is accepted.** Its recall stayed at 1.000 and its precision fell; nothing was lost there. The dev cards show the same loss as `ld-017`: `pf-024`, `pf-026`, `pf-027` and `pf-033` also kept less of the coach's text than 1.1.0 did.
* **Tests:** 4,185 passed on a scratch merge with dev, the open PM batch and `v1-e09-t44`, with no conflict. The PM did not replay the recordings, which are on the operator's Mac.
* **Privacy:** no card or article text is quoted. The coach's own remarks are.
* **The follow-ups** are filed in the PM batch of 2026-12-26 (`v1-e09-t55` to `v1-e09-t57` and the changes to `v1-e42-t11`).
