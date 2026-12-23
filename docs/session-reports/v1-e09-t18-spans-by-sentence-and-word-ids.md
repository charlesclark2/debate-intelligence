# Session report: v1-e09-t18-spans-by-sentence-and-word-ids

| | |
|---|---|
| Task | `v1-e09-t18-spans-by-sentence-and-word-ids` — The model names sentences and words by id, not character offsets |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t18-spans-by-sentence-and-word-ids.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t18-spans-by-sentence-and-word-ids.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t18-spans-by-sentence-and-word-ids` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The new format is built, and nothing has been recorded.** `card.markup` 2.0.0 shows the model each sentence with
a label and each word with its number. The model answers with those numbers, and code turns them into offsets.
Whether it underlines better is not known yet: no model has been asked.

* **The design** is [ADR-0022](../adr/0022-the-model-names-sentences-and-words-by-id.md), accepted with the PM's
  rulings of 2026-12-22.
* **Dev and prod are unchanged.** Both still mark up with 1.1.0. No golden card, label, routing file or
  promotion changed.
* **The recording** costs about $3.70 for three samples. It must wait for `v1-e09-t37`, and the command refuses to
  start before that.
* **The golden set digest** now covers each card's type as well, as the PM ruled later on 2026-12-22. See
  [The golden set digest](#the-golden-set-digest).

**What is open,** in the order the PM set:

1. This task merges with `--partial`, after PM review.
2. `v1-e09-t37` merges. It uses the digest here as it is.
3. This task resumes: the operator records three samples of both arms, and the session compares them (ac2).

The Goal stays InProgress until then.

## How each ruling is met

| Ruling | What was built |
|---|---|
| Q1: own splitter, versioned | `debate_core/evidence/sentences.py`, rule version 1. 2.0.0 is bound to it, and `CardSelector` refuses to start on another rule. All the cases named in the ruling are tested |
| Q2: spec amended | Done, with the 0 of 140 and 17 of 170 figures |
| Q3: the model never counts | Each word is printed with its own number, such as `4\|treaty`. A number that was not shown goes to the one repair, then the card is refused. It is never moved to a near one |
| Q4: wording stays | "Usually less than half" and the highlight lines are 1.1.0's, word for word. The comparison prints each card's underlined share for both arms and the coach |
| Q5: reuse unchanged cards only | `--reuse` copies an answer only when the whole question is the same, so a new tag or article is asked again. See [Same passages](#both-arms-mark-up-the-same-passages) and [Cost](#cost) |
| Q6: six conditions fixed first | `tests/evals/card_spans/markup_format_rule.py`, committed before any recording. See [The six conditions](#the-six-conditions) |
| Q7, and the ruling after it: digest | `tests/evals/card_spans/golden_set.py`, card types included. The comparison refuses a mix of golden sets or of splits |
| Q8: four paths | Added to the spec. `config/profiles/dev.toml` is not touched |

## The golden set digest

**Where it lives:** `golden_set_digest(cases, types)` in `tests/evals/card_spans/golden_set.py`, tested by
`test_golden_set.py` beside it. Nothing else in the repository defines one. `types` is what
`read_card_types()` returns.

**What it covers,** for every distinct card in the corpus, whichever split a run scores:

* the tag, read as `research_need` in `case.json`, which is what the model is asked;
* the card's type (`card_type` in `card_types.json`);
* the article's text (`normalized_text_sha256`);
* the coach's selection (`segments` in `expected.json`);
* the coach's underlining, with touching or overlapping spans joined.

**The tag and the need are the same in all 31 cases.** `test_every_golden_card_s_tag_is_its_research_need`
fails if any case's ever differ.

**What it leaves out:** the case id, highlighting, the cite, span purposes, whether the coach has confirmed the
type, how often a card is repeated, and the split.

**The split keeps its own digest** in every report (`run.split_digest`). `compare_card_span_reports.py` stops with
exit 2 when either digest differs between two reports. It also stops when it is given `--detail` for a golden set
this checkout does not hold. All 31 committed reports name one split, so none is newly refused.

**What `v1-e09-t37` does with it:**

1. Changes the cards, and the types file for the replacement.
2. Adds `2: "<digest>"` to `GOLDEN_SETS`. The test
   `test_the_committed_corpus_is_the_last_version_listed` fails until it does.

Each new report carries the digest as `run.golden_set`. A report without one counts as version 1, whose digest
now starts `7c53dca5`. No committed report carried the earlier value.

**One change in behaviour.** Every run now reads the card types file, because its report names the set. Until now a
run on a `card.select` version that takes no type never opened it. Such a run still gives the model no type, and
the types need not be confirmed. If the file cannot be read, or leaves out a case, the run stops before it asks
the model anything.

## Both arms mark up the same passages

**All 90 cuts are identical.** This was shown offline, on the 30 cards and `v1-e09-t17`'s three samples, using the
same commands the operator will run:

1. The baseline step reused all 196 recorded answers and asked the model nothing.
2. The new arm reused the same 90 cuts. A stand-in answered `card.markup` 2.0.0, underlining each passage's first
   sentence.
3. The comparison read both: the same passages on 90 cuts, different on 0.

`v1-e09-t25`'s edge move happens in code before markup is asked, at every version, so it cannot separate them.
The comparison repeats this check on the real recording and names any cut that differs.

**Selection F1 can still differ between the arms.** A refused card scores 0 on everything, so an arm with fewer
refusals gets a higher selection F1 on the same cuts. In the rehearsal that alone was +0.030. It is not an effect
of the format, and `v1-e09-t38` will score those selections separately.

## Cost

**Input tokens per card:** about 1,460 more than 1.1.0's 2,563, or $0.004. The largest card adds about 5,200.
This is an estimate: no tokenizer was run. It assumes 3 tokens for each word number, over a mean of 427 words
shown. At 2 tokens it would be about 1,030.

| What is recorded | Basis | Three samples |
|---|---|---|
| New format, the 27 unchanged cards | The baseline's own markup and repair cost, plus the word numbers | $2.88 |
| Changed cards: new cuts, and markup in both arms | `ld-011`, `pf-003` and `pf-021` as recorded, at their old articles' lengths | $0.84 |
| Baseline, the 27 unchanged cards | Reused | $0 |
| **Total** | | **About $3.70** |

* Per changed card, for all three samples: `pf-003` $0.19, `pf-021` $0.30, and `ld-011`'s place $0.35. The
  replacement article's length is not known here, so that last figure is a guess at its old length.
* Both arms share each new cut, as they must to mark up the same passages. So a changed card needs three new
  cuts, not six.
* All of it fits within dev's $10 for one day. The caps are $1.50 and $2 a sample.

## The six conditions

They are judged only on the whole golden set with three samples of every card in both arms. Otherwise the
comparison says they are not judged, and why.

| Clause | Holds when |
|---|---|
| 1 | Underline F1 is up, and its 95% interval is above zero |
| 2 | Underline F1 is above the baseline's with each sentence finished in code, on the same cards. The interval is printed beside it |
| 3 | Underline recall is not resolved worse |
| 4 | The held-out difference in underline F1 is not below zero |
| 5 | At most 0.55 of stretches of 15 words or more end mid-sentence |
| 6 | At most 3 of 90 cuts are refused, and no card holds unsupported text |

If clause 2 fails, the output names finishing each sentence in code as the fallback. Nothing here moves dev.

**The new code reproduces the proposal's figures** on `v1-e09-t17`'s recordings, on version 1 labels:

| Underlining | Stretches | End mid-sentence | Of 15 words or more, end mid-sentence | Underline F1 |
|---|---|---|---|---|
| Coach | 477 | 0.616 | 0.292 | |
| Baseline | 326 | 0.840 | 0.847 | 0.359 |
| Baseline, sentences finished in code | 272 | 0.000 | 0.000 | 0.410 (+0.029 to +0.075 on the baseline) |

**Underline precision is now paired with an interval** in every comparison, which replaces the cancelled
`v1-e09-t27`.

## What was measured for the proposal

All of it is offline, from the version 1 labels and the recordings on the operator's Mac. Only counts were printed.
These figures used a prototype of the sentence rule.

### Where the model's edges land

First `card.markup` answers, before any snap, underline spans only. "Counted" leaves out a start of 0 and an
end at the paragraph's end.

| Model and version | Answers | Counted starts on a word edge | Counted ends on a word edge |
|---|---|---|---|
| Sonnet 4.6, 1.1.0 (dev and prod) | 310 | 353 of 951 (0.37) | 536 of 1,687 (0.32) |
| Sonnet 5.5, 1.3.0 | 49 | 411 of 473 (0.87) | 361 of 477 (0.76) |
| A random position in the same articles | | 0.34 | 0.34 |

* All 894 of Sonnet 4.6's starts at 0 are right, because nothing is counted. Its ends are what break.
* Its ends are hardly aimed at sentence ends either: 0.35 fall within 25 characters of one, against 0.29 for a
  random position in the same paragraphs.
* **Still inferred:** that ids will make it mark the sentences it now misses. This shows it cannot say where a
  mark goes, not that it knows where the mark should go.

### Where a stretch ends

A stretch is underlining joined across spaces. It ends mid-sentence when a letter or digit is left between
its end and its sentence's end.

| Underlining | Stretches | End mid-sentence | Of stretches of 15 words or more | Median words |
|---|---|---|---|---|
| The coach's golden cards | 477 | 0.62 | 0.29 | 8 |
| Dev, typed cuts (1.4.0 with 1.1.0 markup, 3 samples) | 326 | 0.84 | 0.85 | 27 to 31 |
| Sonnet 5.5 on 1.3.0 | 355 | 0.59 | 0.39 | 8 |

**The plain rate is a poor target.** The coach's own stretches end mid-sentence 62% of the time, because most
are phrases: 385 of 477 sit inside one sentence. The rate on stretches of 15 words or more separates a
deliberate phrase from a sentence cut short, so it is the one proposed for the rule.

### What each unit could say at best

The coach's own underlining, rewritten in each unit and scored against itself (30 cards):

| Unit | Precision | Recall | F1 | Worst card |
|---|---|---|---|---|
| Word ids | 0.991 | 0.998 | 0.994 | 0.98 |
| Whole sentences, marked when half or more is underlined | 0.843 | 0.874 | 0.854 | 0.60 |

### What finishing each sentence in code would do

On dev's typed cuts (90 cuts), running each stretch on to its sentence's end moves underline F1 from 0.359 to
0.410: +0.051 (+0.029 to +0.075). Precision does not fall (0.439 to 0.442). It agrees with the PM's audit: a
small, real gain. Of the coach's underlining inside those cuts that the tool missed, 72% is in sentences it
never touched, which no such fix can reach.

### How often `card.select` counts

| Version | Recorded answers | With any counted offset |
|---|---|---|
| 1.4.0 (typed cuts) | 140 | 0 |
| 1.2.0 (untyped cuts) | 170 | 17 |

Since `v1-e09-t25`, code moves a cut's outer edges to its paragraphs' edges anyway.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `spans-by-sentence-and-word-ids` | Built, tests pass | Its Goal waits for the recording (ac2) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal and its ADR are ruled on by the PM before any code | PASS | Three commits in this order: the proposal and draft ADR-0022 (`789879f`); the PM's rulings of 2026-12-22 in the spec and the ADR (`8074ef5`); the first code (`5ce0ed8`) |
| ac2: the ruled contract holds by tests shown failing first, and its paired comparison is in docs/data | NOT RUN | The first half holds: the contract's tests failed first, and pass (below). The comparison needs the operator's recording, which waits for `v1-e09-t37` |
| Node: Id-based spans tests pass | PASS | `pytest packages/debate_core/tests -k "snapshot or selection or markup"` → 1,086 passed in 28 s |

## Checks run

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Never finished, and one failure is unidentified.** See [What is left to CI](#what-is-left-to-ci) |
| The test files for the changed code, after the last sync: `debate_core/tests/evidence`, `integrations/models`, the card tests in `tests/application`, the cut job and worker tests that use the selector, `tests/evals/card_spans`, `tests/golden`, `tests/architecture`, and the prompt lock, `compare_evals` and card span run tests in `tests/scripts` | 4,806 passed in 78 s |
| The same files with `-m slow` | 1 skipped: `test_docx_renderer.py`'s, which needs LibreOffice. It is not installed on this Mac |
| `.venv/bin/ruff format --check .` and `.venv/bin/ruff check .` | 2,519 files formatted; all checks passed |
| `.venv/bin/pyright` (whole project) | 0 errors |
| `.venv/bin/lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py`, `scripts/lock_prompts.py --check` | OK; the lock matches |
| `scripts/validate_specs.py` | OK: 777 files, 42 epics, 712 tasks, 23 releases |
| `scripts/docs_index.py --check-descriptions`, `scripts/check_links.py`, `scripts/check_command_blocks.py` | OK |
| `v1-e09-t17`'s three 1.4.0 reports replayed with `--as-recorded` | Each one reproduces, so 1.x answers, repairs and scores are unchanged |

### What is left to CI

**The pull request's `ci` must be green before the merge.** All 904 test files are affected, about 27,800 tests,
because the root `conftest.py` reaches `card_selection.py`. No run of them finished here inside 600 seconds:

| Run | On | Stopped at | Passed | Failed |
|---|---|---|---|---|
| 1 | The finished code, before the sync | 85% | 23,404 | 0 |
| 2 | After the sync that brought `v1-e42-t02` | About 67% | 18,645 | **1, not identified** |
| 3 | After a second sync, which brought documents only | 21% | 6,041 | 0 |

Two runs before the digest change stopped at 19% and 84%, with no failure.

* **The failure in run 2 is not explained.** The limit stopped pytest before it printed the test's name. It came about
  35% of the way through. The 88 test files nearest that point passed when rerun (2,533 tests), but tests are dealt
  out of order, so it may be in another file. Run 3 logged names, and stopped too early to settle it. It could be a
  real failure or one caused by the Mac's load. If `ci` is red, start here.
* **Not run on the synced code by name:** the rest of `debate_core`, `debate_api` and `debate_cli`, the smoke and
  integration tests, and every slow test outside the files above.
* **No more full runs were made here,** on the PM's rule for this task of 2026-12-22.

**Shown failing first,** against skeletons that did nothing:

* The splitter: 34 failed, 13 passed. The 13 are cases where nothing should be split.
* The labelled contract: 41 failed, 4 passed.

* The card types in the digest: with the type accepted and ignored, 3 failed and 16 passed.
* The split check: 4 failed. The check of a detail against another types file: 1 failed.

**The rest of the comparison's tests were not shown failing first.** They were written after the code. Planted breaks stand in
for that:

* 18 in the comparison, its rule and the digest: 17 were caught. The survivor read the wrong arm for clause 2;
  a test was added, and it is now caught.
* 6 for the card types and the split, planted in the digest, the comparison, the run script, a golden card's tag
  and the types file: all were caught.
* 17 in the splitter, resolver and selector: 16 were caught. The survivor accepted a mismatched sentence rule.
  A test was added for it, but that break was not planted again.

## Files changed

**In `debate_core.application`, where `v1-e42-t02` works:** `card_selection.py` only.

**In `debate_core.evidence`:** new `sentences.py`, `labelled_markup_contract.py` and `labelled_passages.py`;
`selection_guard.py` gains two problem types and can name a problem by its label.

**Prompts:** new `prompts/card/markup@2.0.0.md`, and its line in `prompts.lock.json`.

**Files `v1-e09-t37` also changes,** with the size of the edit here:

| File | Edit |
|---|---|
| `tests/evals/card_spans/report.py` | 13 lines: two optional `run` keys |
| `scripts/run_card_span_eval.py` | About 60 lines: `--reuse`, those two keys, and the types file read for the digest |
| `scripts/compare_card_span_reports.py` | About 75 lines: the digest and split checks, underline precision, `--markup-formats` |
| `invented_corpus.py` | About 20 lines: every invented world has a types file |
| `test_compare_card_span_reports.py`, `test_card_type_guidance_samples.py` | A pinned set and a world's types; one test replaced |
| `runner.py`, the committed baselines, `docs/data` | None |

**New in `tests/evals/card_spans/`:** `golden_set.py`, `reused_answers.py`, `sentence_ends.py`,
`markup_format_rule.py`, `markup_formats.py`, and a test file for each. No case id is written into any of them.

**Documents:** ADR-0022, the ADR index, the task spec and this report.

## Deviations from the spec

* **`card.select` does not change,** where the spec first described sentence ids for it. The PM ruled so (Q2), and
  the spec is amended.
* **`test_a_version_that_reads_no_type_never_reads_the_card_types_file` (`v1-e09-t17`) is replaced.** It pinned that
  an untyped run never opens the types file, which the digest now needs. Its replacement checks what an untyped
  run does with the file.

## Decisions and assumptions

* **Either word number may be left out alone.** The mark then runs from the sentence's start, or to its end. The
  proposal had both or neither.
* **A numbered word includes its punctuation.** Marking the last word of a sentence also marks its full stop, which
  the scorer counts as one character. The effect on a score is tiny.
* **The new samples are numbered 4 to 6.** `v1-e09-t17`'s committed reports hold 1 to 3 under the same names, so
  nothing committed can be overwritten. The unchanged cards' baseline answers in samples 4 to 6 are its 1 to 3.
* **The PM's audit figures are quoted, not checked.** The 85 cuts and the 24 re-underlined cards were not read here.

## Operator follow-ups

These wait for the merges, in order: this branch with `--partial`, then `v1-e09-t37`.

### 1. Resume this task

Run this once `v1-e09-t37` is on `dev` and this task's first worktree is closed with `scripts/task finish --partial`.
It makes a new worktree at the same path, from `dev`, so it holds version 2 of the golden set. Its session tests the
merged code before anything is recorded.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
git pull --ff-only
scripts/task resume v1-e09-t18-spans-by-sentence-and-word-ids
```

### 2. Record three samples of both arms

About $3.70 and roughly 25 minutes, never on a Wednesday. The time is an estimate. For each sample it records the
baseline's changed cards, then the new format, and replays both. Everything goes under
`~/.debate-intelligence/t18-spans-by-id/`, and nothing in the repository changes.

**Success:** `sample 4 exit=0`, `sample 5 exit=0` and `sample 6 exit=0`. Paste back everything it prints.

* **`STOP`** says why, and no further call is made. Today it stops because the golden set is still version 1.
* **`exit=1`:** a card quoted text its source does not hold. Paste it and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted,** run the same block again. Answers already recorded are reused, not paid for twice.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t18-spans-by-sentence-and-word-ids
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t18-spans-by-sentence-and-word-ids
T=${HOME}/.debate-intelligence/t18-spans-by-id
Q=${HOME}/.debate-intelligence/t17-type-guidance-synced
G=$(uv run --frozen --project ${W} python -c 'from tests.evals.card_spans.card_types import read_card_types; from tests.evals.card_spans.corpus import FIXTURES_DIR, read_corpus; from tests.evals.card_spans.golden_set import golden_set_digest, golden_set_name; print(golden_set_name(golden_set_digest(read_corpus(FIXTURES_DIR), read_card_types())))')
if [ "$(date +%u)" = 3 ]; then
  echo "STOP: no recording on a Wednesday"
elif [ "${G}" != "version 2" ]; then
  echo "STOP: this checkout holds golden set [${G}], not version 2; v1-e09-t37 must merge and this branch be synced first"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  for N in 1 2 3; do
    M=$((N + 3))
    O=${T}/offsets-sample-${M}/cassettes
    L=${T}/labels-sample-${M}/cassettes
    B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=3.50 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${M}: dev has under 3.50 USD left today or in the month to date [${B}]"; break
    fi
    echo "sample ${M}: dev budget left ${B#* } USD"
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    V=(); [ -d ${L}/complex_reasoning ] && V=(--reuse ${L})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split all --select-version 1.4.0 --sample ${M} --detail ${T}/detail)
    "${R[@]}" --markup-version 1.1.0 --model-mode record --max-cost 1.50 "${P[@]}" --reuse ${Q}/guided-sample-${N}/cassettes --cassettes ${O} && "${R[@]}" --markup-version 1.1.0 --cassettes ${O} --reports ${T}/reports && "${R[@]}" --markup-version 2.0.0 --model-mode record --max-cost 2 "${V[@]}" --reuse ${O} --cassettes ${L} && "${R[@]}" --markup-version 2.0.0 --cassettes ${L} --reports ${T}/reports
    X=$?
    echo "sample ${M} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

### 3. For the session that resumes: compare them

Offline, about a minute. The output holds counts, scores and case ids only. It goes into `docs/data`, and the six
conditions' result goes to the PM.

```zsh
T=${HOME}/.debate-intelligence/t18-spans-by-id
A="card.select-1.4.0+card.markup"
Z="claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample"
B=(); for N in 4 5 6; do B+=(--baseline ${T}/reports/${A}-1.1.0__${Z}-${N}.json --candidate ${T}/reports/${A}-2.0.0__${Z}-${N}.json); done
uv run --frozen scripts/compare_card_span_reports.py --markup-formats --detail ${T}/detail --snapshots ${HOME}/.debate-intelligence/golden-snapshots "${B[@]}"
```

## Follow-up work

* **`v1-e09-t37`:** use `golden_set.py` as it is. The PM is correcting its spec, which describes a wider digest.
* **`v1-e09-t26`:** it already waits for this task. If the new format wins, its candidates start from 2.0.0.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-22

**Notes:** Reviewed from the report. Accepted for a `--partial` merge: the code only, no recordings. ac1 passes. ac2's first half holds, and its comparison stays open until `v1-e09-t37` has merged and the operator has recorded, so the Goal stays InProgress.

* **The rulings are met as listed** (Q1-8, and the later ruling on the digest). `golden_set_digest()` is the one digest `v1-e09-t37` uses. The split keeps its own.
* **Accepted:** the replaced `v1-e09-t17` test, since the digest needs the types file on every run; either word number left out alone; a numbered word holding its punctuation; samples numbered 4 to 6.
* **The full test set is left to CI by the PM's rule of 2026-12-22.** The pull request's `ci` must be green before the merge. The one failure of run 2 is unidentified, so a red `ci` is read for it first. It is not to be put down to load without the test's name.
* **When this task resumes,** before any recording: plant the mismatched sentence rule break again and record that its new test catches it; test the merged code on golden set version 2; and replace the cost estimate for `ld-011`'s place, which is `ld-019` in version 2, with one from the real article's length.
* **The six conditions stand as committed.** They are not changed after a recording. Selection F1 differences between the arms are not read as an effect of the format.
* **Nothing moves dev or prod** without a later PM ruling.

## Resumed 2026-12-23: recorded and compared on golden set version 2

The operator recorded the three samples, the PM ruled on the dev move, and this session made it.

## Summary

**The new format is measured, and dev now marks up every cut with card.markup 2.0.0,** by the PM's ruling of
2026-12-23. The model names sentences and words by number instead of counting characters. Prod and
`config/promoted.yaml` do not move, and nothing is open in this task.

* **All six conditions fixed before the recording hold.** Underline F1 rises from 0.381 to 0.490: +0.110 (+0.075 to
  +0.146), on the same passages in all 90 cuts. Held-out gains +0.097.
* **The gain is in recall,** 0.375 to 0.585. Precision does not fall. The cost is the same.
* **Open finding, not a pass: it underlines too much,** 0.55 of a cut on average against the coach's 0.35. Part of the
  gain comes from that. `v1-e09-t26` takes it on, starting from 2.0.0.
* **Only typed cuts were measured.** Cuts whose type is not known get 2.0.0 unmeasured, by the same ruling.
* **To go back,** delete `card_markup_version` from `config/profiles/dev.toml`. Dev returns to 1.1.0.

The full comparison is in `docs/data/card-span-markup-by-number.md`.

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal and its ADR are ruled on by the PM before any code | PASS | Three commits in this order: the proposal and draft ADR-0022 (`789879f`); the PM's rulings of 2026-12-22 (`8074ef5`); the first code (`5ce0ed8`) |
| ac2: the ruled contract holds by tests shown failing first, and its paired comparison is in docs/data; dev moves only on the ruled rule | PASS | The contract's tests were shown failing first, and the last planted break is caught. The comparison is in `docs/data/card-span-markup-by-number.md`. All six conditions hold, and dev moved on the PM's ruling of 2026-12-23 |
| Node: Id-based spans tests pass | PASS | `pytest packages/debate_core/tests -k "snapshot or selection or markup"`: 1,087 passed on golden set version 2 |

## Operator follow-ups

Nothing is left to run.

* **Record three samples of both arms:** done, 2026-12-23. All three exited 0, for $3.20 in 13 minutes.
* **Compare them:** done, 2026-12-23. All six conditions hold.

## The resumed session in detail

### The recording and the comparison

All three samples exited 0. The recording cost **$3.20** and took **13 minutes**, against the $3.50 and 15 to 20
minutes estimated. This session replayed all six reports again, and each reproduced. Both arms marked up the same
passages on all 90 cuts.

| Condition | Asks | Result | Holds |
|---|---|---|---|
| 1 | Underline F1 up, its interval above zero | +0.110 (+0.075 to +0.146) | yes |
| 2 | Underline F1 above the baseline's with each sentence finished in code | +0.063 (+0.035 to +0.093) | yes |
| 3 | Underline recall not resolved worse | +0.210 (+0.164 to +0.258) | yes |
| 4 | Held-out underline F1 difference not below zero | +0.097 (+0.048 to +0.150) | yes |
| 5 | At most 0.55 of stretches of 15 words or more end mid-sentence | 0.127 | yes |
| 6 | At most 3 cuts refused, and no unsupported text | 1 refused, 0 unsupported | yes |

The conditions are as committed on 2026-12-22. Selection F1 differs by +0.023, which is refused cards scoring 0 and not
an effect of the format.

### The PM's ruling on the dev move, 2026-12-23

**A: dev moves to card.markup 2.0.0, for every cut.** The options put to the PM were A, the coach reading some of the new
cards first (B), and waiting for `v1-e09-t26` (C).

**The change** is one line in `config/profiles/dev.toml`: `card_markup_version = "2.0.0"`. The route does not change.

**Only typed cuts were measured.** Every recorded cut had its card type. Dev also cuts cards whose type is not known,
with card.select 1.2.0. Those get 2.0.0 unmeasured, by this ruling.

**It does not reach the cloud cut worker,** which reads `config/cut_worker.toml` and runs prod's promoted prompts in dev
too.

**To go back,** delete that one line. Dev returns to 1.1.0. This was tried: every version and route resolved as before
the move, and the cut smoke passed. Two tests pin the setting and change with it. An installed dev build keeps its
setting until a newer one is installed.

### Open finding: it underlines too much

No condition measured density, so nothing here passed it.

* **0.55 of a cut is underlined on average,** against the coach's 0.35 and the baseline's 0.37.
* **Over half of the cut on 17 of 30 cards, and over three quarters on 5.** The baseline does so on 7 and 1.
* **Part of the gain in F1 comes from underlining more.** On the 86 cuts neither arm refused, underlining every word
  would score 0.448. The new format scores 0.492 and the baseline 0.394.
* **`v1-e09-t26` takes this on,** and its candidates start from 2.0.0. The coach has not yet said how much of a card to
  underline (its ac2).

Highlighting changed as well. It is reported and judges nothing.

### Prod does not change, and the prompt gate passes

| Check | Result |
|---|---|
| Prod's resolved versions and routes, before and after | Identical: card.select 1.1.0, card.markup 1.1.0, no typed version, no `cite.choose`, no prompt route, and the same five class routes |
| Dev's, before and after | One difference: card.markup 1.1.0 becomes 2.0.0 |
| `config/promoted.yaml`, `eval_thresholds.yaml`, `model_routing.prod.yaml`, `profiles/prod.toml`, `model_routing.dev.yaml`, `cut_worker.toml` | Not changed by this branch |
| `compare_evals.py gate`, this branch against `origin/main` (`8803d27`) | `Prompt promotion: pass`, exit 0. "Card selection's promoted state is unchanged: nothing to compare" |
| The same, on a trial merge of this branch with `origin/dev` (`8b6047c`), which is what Friday's promotion would carry | `pass`, exit 0. The merge has no conflict |

**The gate also prints a note, which is not from this change:** `main`'s baseline is of golden set version 1, so no card
change can be promoted to prod until a baseline-only promotion moves it. `dev` alone prints the same.

### The PM's ruling on Wednesdays, 2026-12-23

* **A recording that writes only to the operator's Mac may run on any day,** Wednesdays included, starting with this
  one. There was no unwritten reason for the old rule. It protects the weekly caselist cloud run, whose Terraform module
  has no Bedrock access.
* **The rule stays** for anything that writes to a bucket, applies Terraform, deploys, changes the cloud run, promotes to
  `main` or tags.
* **Cutting cards on a Wednesday is allowed,** and is meant to stay that way.

So the block below is the first session's without its day check, and nothing else in it changed. It replaces that one.
The PM corrects the runbooks and specs that repeat the old rule.

### The mismatched sentence rule, planted again

`CardSelector` was changed to accept a `card.markup` version bound to another sentence rule than this build's. The file
was then restored, with the same SHA-256 as before.

| Run of `test_labelled_markup.py` | Result |
|---|---|
| With the break | 1 failed, 45 passed. `test_a_version_shown_with_another_rule_than_this_build_s_is_refused_before_any_call`: `DID NOT RAISE ValueError` |
| Restored | 46 passed |

This closes the one gap the first session's report left.

### The merged code on version 2

| Check | Result |
|---|---|
| `pytest packages/debate_core/tests -k "snapshot or selection or markup"` | 1,087 passed |
| `pytest tests/evals/card_spans tests/golden`, and the `tests/scripts` files for `compare_evals`, the prompt lock, the promotion workflow and the card span run, with `-m "not live"` | 1,123 passed |
| The recording block, rehearsed (below) | Exit 0 on all three samples |
| The comparison block, on the rehearsal's reports | Exit 0. The same passages on 90 cuts, different on 0, and all six conditions judged |

### The recording block, rehearsed

The first session's block was run unedited, and then the new one below. Around them, for the rehearsals only:

* a scratch home folder, so the real budget log and `~/.debate-intelligence/t18-spans-by-id/` were not touched;
* every socket blocked, and a stand-in that answered in place of both models;
* a stand-in `aws` for the sign-in check, and for the first block a stand-in `date`.

**The new block,** with the real date, a Wednesday:

| Case | What it did |
|---|---|
| Everything in place | `sample 4 exit=0`, `sample 5 exit=0`, `sample 6 exit=0`. Every replay reproduced its recording |
| A `DEBATE_` setting in the shell | `STOP`, naming it |
| No AWS session | `STOP`, with the sign-in command |
| Golden set version 1 | `STOP`, naming the version |
| $3.49 of budget left | `STOP before sample 4` |

**The first session's block:**

| Case | What it did |
|---|---|
| A Wednesday | `STOP: no recording on a Wednesday` |
| A `DEBATE_` setting in the shell | `STOP`, naming it |
| No AWS session | `STOP`, with the sign-in command |
| Thursday | `sample 4 exit=0`, `sample 5 exit=0`, `sample 6 exit=0`. Every replay reproduced its recording |
| Sample 4 again, with 12 of its new-format answers missing | Asked only for those 12 and one repair, then exit 0 |

* **For each sample it asked for** 3 new cuts and 3 baseline markups (`pf-003`, `pf-021`, `ld-019`), then 30 new-format
  markups, and repairs. Everything else came from `v1-e09-t17`'s answers.
* **The reports are named with `__golden-2`,** as `v1-e09-t37` said.
* **Not tested, because it needs a live call:** the AWS session, the Claude API key, and whether Sonnet 4.6 answers
  the new format well. The rehearsal's scores come from invented answers and mean nothing.

### Cost, with `ld-019` in place of `ld-011`

`ld-019`'s article has 429 words (2,542 characters) in 9 paragraphs. `ld-011`'s had 13,073 words. The input tokens
come from rates fitted to `v1-e09-t17`'s saved calls, which they match within 4%. The output tokens are those calls'
medians.

| `ld-019`, for one sample | Input tokens | Output tokens | Cost |
|---|---|---|---|
| The cut, on Sonnet 5.5 | 4,360 | 570 | $0.014 |
| Baseline markup, on Sonnet 4.6 | 2,510 | 630 | $0.017 |
| New-format markup, on Sonnet 4.6 | 4,010 | 630 | $0.022 |
| **One sample** | | | **$0.053** |

| Samples 4 to 6 | Cost |
|---|---|
| New format, the 27 unchanged cards | $2.88 |
| `pf-003` | $0.19 |
| `pf-021` | $0.30 |
| `ld-019` (it was $0.35 for `ld-011`) | $0.16 |
| **Total** | **About $3.50** |

* This replaces the first session's $3.70. `pf-003` and `pf-021` keep their articles, so their figures stand.
* **The $2.88 includes repairs at the baseline's rate,** $1.11 over all three samples. Three repairs that ran to
  about 17,000 output tokens made most of that. If the new format needs fewer repairs it costs less.
* It still assumes 3 tokens for each word number. The caps are unchanged: $1.50 and $2 a sample, $10.50 in all.
* **Dev's budget allows it.** On 2026-12-23 the block's own check read $10.00 left for the day and $23.02 in the month
  to date. The block needs $3.50 before each sample.

**Time: about 15 to 20 minutes,** where the first session said 25. `v1-e09-t17`'s samples took 5.5 to 9 seconds a call,
and this asks for about 120 calls. The block's own work adds a little over a minute.

### Checks run

**For the dev move:**

| Command | Result |
|---|---|
| With the line set and no test changed: 15 test files that read dev's settings or routes, 7 CLI test files, and the cut, search and daily smokes | 9 failed, as they should: the two tests that pin the setting, and 7 in the cut smoke, which had no recorded 2.0.0 answer |
| With the tests updated: the 15 files | 494 passed |
| The 7 CLI files, which needed no change | 364 passed |
| `tests/smoke/test_cut_smoke.py`, on the checkout and on a stamped, installed build of `261b643` | 12 passed on each |
| The search and daily smokes, which needed no change | Passed |
| With the line deleted again, to go back | The cut smoke passed. The two tests that pin the setting failed, as they should |
| On the finished files: `tests/docs tests/specs`, the two setting tests and the cut smoke | 358 passed |
| `ruff format --check .`; `ruff check .`; `pyright`, whole project; `lint-imports` | 2,541 files formatted; passed; 0 errors; 24 kept, 0 broken |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK |

**After the comparison, before the ruling:**

| Command | Result |
|---|---|
| `run_card_span_eval.py --as-recorded`, on the six committed reports | Each reproduces |
| The page's own comparison command, from the committed reports | The same figures; all six conditions hold |
| `pytest` on `tests/evals/card_spans`, the two `compare_evals` files, the promotion workflow and the promotion manifest | 821 passed |
| `pytest tests/docs tests/specs` | 327 passed |
| `ruff format --check .`; `ruff check .` | 2,541 files formatted; all checks passed |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK |

**Shown failing first:** with the six reports in place and not yet listed,
`test_every_committed_report_is_listed_with_whether_it_reproduces` failed.

**Left to the pull request's CI:** the rest of the affected set, on the PM's rule. No application code changed since the
merge. The branch is not synced with today's `dev`, which has changed the test tooling (`v1-e41-t39`).

### Files changed

| Path | Change |
|---|---|
| `docs/data/card-span-markup-by-number.md` | New: the comparison |
| `docs/data/card-span-committed-reports.md` | The six new reports: 37 in all, 17 of which reproduce |
| `tests/evals/baselines/card_spans/` | The six reports, each as JSON and Markdown: scores and counts only |
| `tests/evals/card_spans/test_card_span_runner.py` | Lists them, and the schema a 2.0.0 repair carries |
| `config/profiles/dev.toml` | `card_markup_version = "2.0.0"`, with the ruling and how to go back |
| `test_card_markup_version_setting.py`, `tests/evals/card_spans/test_dev_routing.py` | Pin dev on 2.0.0, on the route the samples were measured on; prod and test unset |
| `tests/smoke/test_cut_smoke.py` | Replays a 2.0.0 answer that marks the same words, and expects dev's version |
| The task spec | The ruling, the smoke test's path, and the Goal |
| This report | |

### Deviations from the spec

None. `tests/smoke/test_cut_smoke.py` was added to the spec's packages under the PM's ruling, because it runs dev's
profile. No test was added: two were changed to the new version, and the smoke check gained a recorded answer.

### Decisions and assumptions

* **The six reports are committed,** as every earlier recording's were. They are the first on version 2, and
  `v1-e09-t26` can use them as its baseline.
* **The checks on refusals and density were made after the result was known.** They are labelled so on the page, and no
  condition reads them.

### The two operator blocks, as they were run

#### 1. Record three samples of both arms: done, 2026-12-23

Kept as it was run. About $3.50 and 15 to 20 minutes. This block replaces the first session's. Everything goes under
`~/.debate-intelligence/t18-spans-by-id/`, and nothing in the repository changes.

**Success:** `sample 4 exit=0`, `sample 5 exit=0` and `sample 6 exit=0`. Paste back everything it prints.

* **`structured output failed validation` is normal.** Saved answers that needed a repair print it again.
* **`STOP`** says why, and no further call is made.
* **`exit=1`:** a card holds text its source does not. Paste it and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted,** run the same block again. Answers already recorded are reused, not paid for twice.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t18-spans-by-sentence-and-word-ids
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t18-spans-by-sentence-and-word-ids
T=${HOME}/.debate-intelligence/t18-spans-by-id
Q=${HOME}/.debate-intelligence/t17-type-guidance-synced
G=$(uv run --frozen --project ${W} python -c 'from tests.evals.card_spans.card_types import read_card_types; from tests.evals.card_spans.corpus import FIXTURES_DIR, read_corpus; from tests.evals.card_spans.golden_set import golden_set_digest, golden_set_name; print(golden_set_name(golden_set_digest(read_corpus(FIXTURES_DIR), read_card_types())))')
if [ "${G}" != "version 2" ]; then
  echo "STOP: this checkout holds golden set [${G}], not version 2; v1-e09-t37 must merge and this branch be synced first"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  for N in 1 2 3; do
    M=$((N + 3))
    O=${T}/offsets-sample-${M}/cassettes
    L=${T}/labels-sample-${M}/cassettes
    B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=3.50 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before sample ${M}: dev has under 3.50 USD left today or in the month to date [${B}]"; break
    fi
    echo "sample ${M}: dev budget left ${B#* } USD"
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    V=(); [ -d ${L}/complex_reasoning ] && V=(--reuse ${L})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split all --select-version 1.4.0 --sample ${M} --detail ${T}/detail)
    "${R[@]}" --markup-version 1.1.0 --model-mode record --max-cost 1.50 "${P[@]}" --reuse ${Q}/guided-sample-${N}/cassettes --cassettes ${O} && "${R[@]}" --markup-version 1.1.0 --cassettes ${O} --reports ${T}/reports && "${R[@]}" --markup-version 2.0.0 --model-mode record --max-cost 2 "${V[@]}" --reuse ${O} --cassettes ${L} && "${R[@]}" --markup-version 2.0.0 --cassettes ${L} --reports ${T}/reports
    X=$?
    echo "sample ${M} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

#### 2. Compare them: done, 2026-12-23

Offline, about 15 seconds. `Z` now names golden set version 2.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t18-spans-by-sentence-and-word-ids
T=${HOME}/.debate-intelligence/t18-spans-by-id
A="card.select-1.4.0+card.markup"
Z="claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample"
B=(); for N in 4 5 6; do B+=(--baseline ${T}/reports/${A}-1.1.0__${Z}-${N}.json --candidate ${T}/reports/${A}-2.0.0__${Z}-${N}.json); done
uv run --frozen scripts/compare_card_span_reports.py --markup-formats --detail ${T}/detail --snapshots ${HOME}/.debate-intelligence/golden-snapshots "${B[@]}"
```

The page in `docs/data` has the same command on the committed reports.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-23

**Notes:** Accepted as complete, for a plain merge. Read from the report, with the settings, the comparison page, the fixed conditions and the committed reports checked on the branch.

* **All six conditions hold as fixed on 2026-12-22.** Underline F1 rises from 0.381 to 0.490 on the same passages, and long stretches that end mid-sentence fall to 0.127.
* **Dev moves to card.markup 2.0.0 for every cut,** by the ruling of 2026-12-23. Untyped cuts get it unmeasured. Prod, config/promoted.yaml and the cloud cut worker do not move.
* **Too much underlining is an open finding, not a pass:** 0.55 of a cut against the coach's 0.35. v1-e09-t26 takes it on, starting from 2.0.0, once the coach has said how much to underline.
* **The three conditions of the first review are met:** the sentence rule break was planted again and caught, the merged code was tested on golden set version 2, and ld-019's cost was estimated from its real length.
* **The pull request's ci must be green before the merge.** It runs what was left out here, on the synced branch. The unidentified failure of 2026-12-22 is read for first if ci is red.
* **The PM corrects** the runbooks and specs that still forbid Mac-only recordings on Wednesdays, and records this result in v1-e09-t26.
