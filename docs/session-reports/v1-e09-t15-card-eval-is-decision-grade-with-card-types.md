# Session report: v1-e09-t15-card-eval-is-decision-grade-with-card-types

| | |
|---|---|
| Task | `v1-e09-t15-card-eval-is-decision-grade-with-card-types` — The card-span evaluation reports paired confidence intervals, an extraction-miss metric and a per-type breakdown |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t15-card-eval-is-decision-grade-with-card-types.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t15-card-eval-is-decision-grade-with-card-types.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t15-card-eval-is-decision-grade-with-card-types` |
| Session status | COMPLETE: every criterion passes; the coach confirmed the card types on 2026-12-14 |

## Summary

`scripts/compare_card_span_reports.py` compares two recorded card span reports card by card. For
each metric it gives the mean difference with a 95% bootstrap interval, resampled by article from a
fixed seed (20261215), and it averages several samples per card where an arm holds them. Beside the
existing metrics, none of which changed, it adds:

* token-level selection and underline F1;
* underline F1;
* the underline-ratio diagnostic;
* extraction miss;
* a breakdown by card type, with the model's own `argument_role` guess scored against the type.

Each golden case has a `card_type` in `tests/evals/card_spans/card_types.json`, confirmed by the
coach on 2026-12-14: 26 proposals as they stood and five changed (Card types, below).

**The comparison** of the committed 1.1.0 hybrid with Sonnet 4.6 is recorded in
`docs/data/card-span-paired-comparison.md`. No model was called. Nothing is resolved:

* held-out selection F1 0.569 against 0.535 is +0.034, with an interval of -0.028 to +0.116;
* on all 30 cards it is +0.022 (-0.054 to +0.099);
* underline recall is down 0.071 to 0.080, its interval just reaching past 0.

**Where to look first:**

* **The card types** (below) are the coach's. The model's own role guess names the coach's type on
  11 of the 21 cards it has a role for, in both arms, and never guesses `internal_link`.
* **Extraction miss is 0 on every golden card by construction**, which matters for v1-e09-t21
  (Questions for the PM).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-eval-is-decision-grade-with-card-ty` (Decision-grade eval) | Done | Red run first (57 failed, 7 passed), then green. 13 mutants, all caught (one after a test was added). The comparison of the committed reports is in docs/data. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the paired comparison, extraction-miss, underline-ratio and token-level F1 are computed by tests on invented reports shown failing first, and the comparison of the committed 1.1.0 hybrid and 4.6 held-out reports is in docs/data with its CI | PASS | **Red run** against a skeleton whose functions return empty or zero values: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans/test_paired_comparison.py tests/evals/card_spans/test_card_diagnostics.py tests/evals/card_spans/test_card_types.py tests/evals/card_spans/test_compare_card_span_reports.py -q -n 0` → `57 failed, 7 passed`. The 7 that passed check constants (the six types and their roles; the minimum run equals the labeller's) or a value the skeleton happens to return (two not-resolved cases, a zero share, a None rate, the no-op coverage check). **Green**, same command → `64 passed`, then `67 passed` with the three tests added after mutants. Every expected value is worked out by hand from invented scores, an invented sentence and the invented corpus's paragraphs. **docs/data**: `docs/data/card-span-paired-comparison.md`, with the hybrid against Sonnet 4.6's held-out report (as named), and against its split-all report (like for like, 30 cards). Each run took about 15 s; a second run gave byte-identical output. |
| ac2: every golden case carries a card_type the coach confirmed (operator), and the report breaks selection and underline scores down by type, with the argument_role agreement | PASS | **The coach confirmed every type on 2026-12-14** in this session: "I approve all of the 6 card types", with five changes to the flagged proposals (Card types, below). Every case in `card_types.json` is `confirmed: true`, and the committed file test passes (`test_the_committed_file_types_every_golden_case_and_no_other`, in `243 passed` below). **The breakdown**: both comparisons rerun on the confirmed types print "10 of 10" and "30 of 30 cards' types confirmed by the coach", with selection and underline P/R/F1 and token F1 per type, and the argument_role agreement: 11 of 21 nameable cards (0.524) in both arms on all 30; 4 of 9 and 3 of 9 on held-out. Both outputs are recorded in `docs/data/card-span-paired-comparison.md` (`7305c00`). |
| Node: `uv run pytest tests/evals/card_spans` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest tests/evals/card_spans` → `243 passed in 21.19s` (after the confirmation) |

Checks before the report (all after the last code change):

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit both times**, so the rest is left to the pull request's `ci` (the second of the two cases the ruling names; the branch touches no shared test ground). First run: choosing the set took 96.1 s (`114 of 841 test files ... from 13 changed files`); the `not slow` pass ran 4,159 tests on 11 workers to about 97%, no failure and no error, at load 37 to 46. **Rerun after the coach's confirmation** (`7305c00`): choosing took 61.7 s (same 114 files); 4,096 tests to about 97%, no failure and no error, at load 28 to 31. The slow pass was not reached either time. |
| The parts of that set this branch can reach, by name (first run): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/architecture tests/specs tests/docs/test_check_links.py tests/scripts/test_check_command_blocks.py tests/scripts/test_docs_index.py tests/scripts/test_compare_evals.py -n 4 -m "not live"` | `582 passed in 41.63s` |
| After the confirmation, the parts its last commit reaches: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/docs/test_check_links.py tests/scripts/test_check_command_blocks.py tests/scripts/test_docs_index.py tests/scripts/test_compare_evals.py tests/specs -q` | `316 passed in 7.27s` |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans -n 0 -m slow` | `243 deselected`: the card span files hold no slow test |
| `uv run --frozen ruff format --check .` | `2342 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen pyright` (the whole project, as CI) | `0 errors, 0 warnings, 0 informations` (2 min 10 s) |
| `uv run --frozen pyright` on the 8 new files (outside pyright's include list, so CI does not check them) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | `All 78 indexed documents under docs/ have a description` |
| `uv run --frozen python scripts/check_command_blocks.py` | `OK: no '#' comments in 773 shell code blocks in 290 Markdown files` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4214 relative links and anchors in 756 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 725 files, 41 epics, 662 tasks, 22 releases` |

### Mutants

13 mutants, each applied alone, its covering test files run at `-n 0`, and the file restored with
`git checkout HEAD --` (the tree was clean after each run). No property-based tests are involved, so
agreement 8's Hypothesis database does not arise.

| Mutant | Result |
|---|---|
| The bootstrap resamples cards, not articles | CAUGHT (`{0, 1/3, 1}` instead of `{0, 2/3, 1}`) |
| Unpaired: arms resampled apart | CAUGHT (interval 0.1 to 0.6 instead of 0.1 to 0.1) |
| Percentile by nearest rank | CAUGHT |
| Resolved when the interval only touches 0 | CAUGHT |
| A card's first sample only, not the mean | CAUGHT |
| The arm-holds-its-own-replay refusal off | CAUGHT |
| The split filter ignored | CAUGHT |
| A word counts only when more than half is marked | CAUGHT |
| A short run after a miss accepted as found | CAUGHT |
| Answers cards counted as roles the model missed | CAUGHT |
| A duplicate pair confirmed when either case is | CAUGHT |
| The detail file not checked against its report's scores | CAUGHT |
| A refused card scored on its detail's marks | SURVIVED, then CAUGHT by `test_a_refused_card_scores_zero_in_words_whatever_its_detail_holds` (`c4d3544`) |

## Card types, confirmed by the coach

The session proposed one type per case from its tag (the research need) and nothing else; the
research file was not available to it. Types: uniqueness, link, internal-link, impact, answers,
kritik. No case looked like a kritik card. A duplicate pair (`policy-002`, `policy-016`) carries one
type.

The coach (the operator) confirmed them on 2026-12-14: "I approve all of the 6 card types", with
answers on the six the session flagged as least certain. Five of those changed; `policy-015` stayed
answers, with the coach's note that its type depends on which safeguards the card is about. The
session read "approve all" as confirming the other 25 proposals as they stood.

| Case | Tag | Proposed type | Confirmed type |
|---|---|---|---|
| `ld-003` | Expanding the EITC is a disaster for the already cash strapped IRS---turns case---harker in yellow | link | link |
| `ld-006` | Independently, deep sea mining obliterates tuna populations | impact | **internal-link** |
| `ld-007` | Colonization risks causing suffering for extraterrestrial sentient life. | impact | impact |
| `ld-009` | ‘Living wage’ applies to everyone. The aff doesn’t. | answers | answers |
| `ld-011` | Judicial independence high now. | uniqueness | uniqueness |
| `ld-013` | Helium 3 provides key REEs and renewable energy back on earth. | internal-link | internal-link |
| `ld-015` | Single payer lowers pharma prices | link | link |
| `ld-016` | Rapidly increases coal production. | link | link |
| `ld-017` | Successful invasion causes extinction from a litany of crises. | impact | impact |
| `pf-001` | 3. T: Without commitments to Taiwan, the US can strengthen allied commitments | answers | answers |
| `pf-003` | Piracy in the Strait of Hormuz risks reducing SLOCS | internal-link | internal-link |
| `pf-004` | China’s investment of Africa consistently traps countries in debt, causing financial troubles and widespread instability. | link | link |
| `pf-008` | Unfortunately, perception of US support kills Taiwanesne self-defense - politicians use US presence to justify other spending | link | link |
| `pf-010` | People don’t trust the government to use data | uniqueness | **answers** |
| `pf-011` | Selloffs cause Middle East war. | internal-link | internal-link |
| `pf-014` | China needs absolute certainty and will indefinitely delay invasion | answers | **uniqueness** |
| `pf-021` | Xi has to respond --- Lai’s rhetoric decks legitimacy and causes secessionist chaos while harming perceptions of China in Taiwan. | link | link |
| `pf-022` | No country dares recklessly start conflict now | uniqueness | **answers** |
| `pf-024` | People of color will be targeted. Professor Friedman of the University of Southern California notes that | impact | impact |
| `pf-026` | 4. Cartels aren’t dependent on the US | answers | answers |
| `pf-027` | Alliances are strong even after Trump’s victory. | uniqueness | uniqueness |
| `pf-033` | Extinction. | impact | impact |
| `pf-035` | Circumventing encryption threatens democracy through bulk surveillance | link | **internal-link** |
| `policy-002` | Isolationism increases the risk of global nuclear conflict | impact | impact |
| `policy-003` | No existential risk from engineered pathogens – too many barriers and no data supports it | answers | answers |
| `policy-005` | Power vacuums cause nuke wars. | impact | impact |
| `policy-006` | Claims of a Mortality gap from lack of insurance are based on a small study, a larger study over a longer time period disprove it. | answers | answers |
| `policy-011` | Fundamentals check and their causality is empirically wrong. | answers | answers |
| `policy-014` | Tens of thousands of people die every year due to coverage gaps in healthcare | impact | impact |
| `policy-015` | Safeguards are empirically ineffective | answers | answers |
| `policy-016` | Isolationism increases the risk of global nuclear conflict | impact | impact |

The session flagged six as least certain, where the tag alone does not settle it; the coach's
answer follows each:

* `pf-014`: answers, or uniqueness ("will delay invasion" now). Coach: uniqueness.
* `pf-010`, `pf-022`: uniqueness, or answers. Coach: answers, both.
* `pf-035`: link, or impact. Coach: internal-link.
* `ld-006`: impact, or link. Coach: internal-link.
* `policy-015`: answers, or internal-link. Coach: answers ("depends on what safeguards it is talking
  about").

On the 30 cards: 3 uniqueness, 6 link, 5 internal-link, 7 impact, 9 answers, no kritik.

## Files changed

* **`tests/evals/card_spans/`**:
  * `paired_comparison.py`: pairing two arms, samples per card, the clustered bootstrap, the
    percentile interval;
  * `card_diagnostics.py`: token-level counts and scores, underline F1, the underline ratio,
    extraction miss, role agreement, the breakdown by type;
  * `card_types.py` and `card_types.json`: the card types, all confirmed by the coach, and how they
    are read;
  * four test files, one per module and one for the script.
* **`scripts/compare_card_span_reports.py`**: the command. It reads committed reports, and
  optionally the local detail and snapshots, and prints Markdown. Once every type is confirmed it no
  longer calls the rest "proposals" (`test_a_comparison_whose_types_are_all_confirmed_calls_none_a_proposal`).
* **`docs/data/card-span-paired-comparison.md`**: the comparison of the hybrid with Sonnet 4.6.
* **`docs/runbooks/prompt-promotion.md`**: a new section, "Reading a difference: the paired
  comparison".

Not changed: `tests/evals/card_spans/metrics.py`, `report.py` and `runner.py`, any committed report,
any golden fixture, `config/`, `prompts/`.

## Deviations from the spec

1. **`card_type` is a field of each case in `tests/evals/card_spans/card_types.json`, not of each
   case's `case.json`.** The spec and ruling 5 say "a new field" on each golden case.
   `tests/fixtures/golden_cards/` is outside the task's `constraints.packages`, and its structure
   tests and `import_golden_card.py check` read `case.json`. The file sits beside `split.json` and
   works the same way: it names exactly the corpus's cases, and a test fails when it does not. Moving
   the field into `case.json` later is mechanical, if the PM prefers it there. *Ruled A by the PM,
   2026-12-14 (Q1): it stays in `card_types.json`, with no golden fixture changes.*
2. **Token-level F1, the argument_role agreement and extraction miss read more than the committed
   reports.** Ruling 1 says to work only from the committed reports. Those reports hold character
   counts only: no offsets, no text, no role. So these three measures also read the local detail each
   recorded replay wrote (the model's offsets and role) and the golden snapshot copies, read-only, on
   the operator's Mac. No model was called, and no cassette was replayed. Each read is seconds over
   files the operator has, which agreement 2 lets a session run itself, as v1-e09-t09's round summary
   and v1-e09-t12's replays did. Without these folders the script still gives every report-only
   measure.
3. **The breakdown by type is in the comparison's output and in docs/data, not in
   `run_card_span_eval.py`'s report** (ac2's "the report"). A new key in that report would stop every
   committed baseline from replaying. `--as-recorded` and a recording's replay compare
   `measurements(report)`, everything but `run`, with the committed report (`run_card_span_eval.py`
   lines 787, 804, 814). Ruling 1 keeps the new measures beside the old ones, so they live in the new
   script.

## Decisions and assumptions

* **Which reports are compared.** The spec names "the 1.1.0 hybrid and 4.6 held-out reports", so the
  first comparison pairs the hybrid's split-all report (its held-out rows) with
  `…anthropic.claude-sonnet-4-6__held-out.json`. That report was cut before the markup snap and merge
  (revision none), the hybrid after it (revision 1). Its selection figures are the same as the
  snapped replay's; its underline figures are not like for like. So the record adds a second
  comparison: the hybrid against 4.6's split-all report, both at revision 1, on all 30 cards.
* **Several samples per card.** An arm is one or more reports. A card an arm holds more than once is
  scored as the mean of its samples, and the bootstrap resamples articles over those card means. An
  arm that holds a report and its own replay (`run.replay_of`) is refused: a replay reads the same
  answers again. Every committed report is a single recording, so each comparison in docs/data has
  one sample per card.
* **Clusters.** A card's article is its first case's `normalized_text_sha256` from `case.json`. The
  31 cases are 30 cards from 30 articles, so today's clusters are the cards. The clustering is tested
  on invented cards that share an article.
* **The interval.** 10,000 resamples, the 2.5th and 97.5th percentiles interpolated linearly
  between ranks, and seed 20261215 (the day the task was filed). "Resolved" means the interval
  excludes 0.
* **A word counts as marked when at least half its characters are.** Coach spans and snapped model
  spans are whole words, so the rule mostly decides only a model passage cut mid-word before 1.1.0's
  snap. The test pins both sides of it (2 of 4 is in, 1 of 4 is out).
* **Extraction miss looks for the coach's text anywhere in the snapshot**, in the comparison form the
  labeller matched in, in runs of whole words. A run of fewer than 4 words that is not a whole
  stretch of the card counts as missing, as the labeller refuses one (`MINIMUM_UNMARKED_WORDS`,
  pinned equal by a test). The coach's text is read from `team-card.docx` as the labeller reads it.
  Its scored characters match each report's `selection_coach` on 29 of 30 cards; `ld-007` differs by
  8, from the comparison form's folding.
* **The role agreement** scores only the four types the model has a role for (`ArgumentRole`:
  uniqueness, link, internal_link, impact). Answers and kritik cards are counted apart, never as
  misses, and a test pins the mapping to the contract's enum.
* **Underline F1** is new beside the existing underline P and R, from the same counts. It is
  computed here and never written into a report.

## Operator follow-ups

1. **Done: the coach confirmed each card type** on 2026-12-14. The session set each case's
   `card_type` and `confirmed: true` in `tests/evals/card_spans/card_types.json`, reran the two
   comparisons (about 15 seconds each) and recorded their output in
   `docs/data/card-span-paired-comparison.md`. Nothing is left for the operator. The commands, for a
   rerun from this task's worktree on the operator's Mac:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t15-card-eval-is-decision-grade-with-card-types
```

```bash
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json --candidate tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json --split held-out --detail ~/.debate-intelligence/golden-eval --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

```bash
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json --candidate tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json --detail ~/.debate-intelligence/golden-eval --detail ~/.debate-intelligence/hybrid-select-5-5-medium/detail --snapshots ~/.debate-intelligence/golden-snapshots
```

**The operator ran both commands on 2026-12-14, before the coach's confirmation.** They reproduced
`docs/data/card-span-paired-comparison.md`: every row the session checked matched, including both
selection F1 and underline recall rows, the underline ratio, the by-type cells and the extraction miss
totals. Both read "0 of 10" and "0 of 30 cards' types confirmed by the coach", since no case was
confirmed then. The session's reruns after the confirmation read "10 of 10" and "30 of 30 cards'
types confirmed by the coach."; only the by-type and role rows changed, as the types did.

## Follow-up work

* **v1-e09-t21 cannot show "better overall" on today's corpus.** Extraction miss is 0 on all 30
  cards (0 of 118,560 coach characters). The labeller refuses any card whose text its snapshot lacks,
  and t01 retired those cases (13; round 3's five lacked 134 to 3,208 characters each). Their team
  cards were never committed. See Questions.
* **The model never guesses `internal_link`** (0 of the coach's 5 internal-link cards, in both
  arms), and its role vocabulary cannot name answers or kritik cards: it guesses `link` for 5 of the 9
  answers cards and `uniqueness` for 4.
  This bears on v1-e09-t17 (cutting guidance chosen by card type).
* **A noise floor.** `~/.debate-intelligence/noise-recording-2026-12/` holds a second recording of
  Sonnet 4.6's 1.0.0 held-out cards. As a second sample beside the committed 1.0.0 report, it would
  show how far one configuration moves between two recordings. It is not committed, so this session
  left it alone (ruling 1). It may suit t16 or t17.

## Questions for the PM

Paste-ready for the PM:

```text
v1-e09-t15 questions (session report, Questions for the PM)

Q1. Where does card_type live?
  A (recommended): keep tests/evals/card_spans/card_types.json beside split.json, one entry per case
     with confirmed true/false. No golden fixture changes; a test fails when it does not name exactly
     the corpus's cases.
  B: move it into each case.json under tests/fixtures/golden_cards/ (outside t15's packages; the
     structure tests and import_golden_card.py check read those files).
  Why A: same pattern as the split, no fixture churn, and the confirmation flag has an obvious home.

Q2. v1-e09-t21's ac2 ("extraction miss no worse for any card and better overall") cannot be met:
    extraction miss is 0 on all 30 golden cards by construction (the labeller refuses, and t01
    retired, any case whose text its snapshot lacks).
  A (recommended): amend t21 ac2 to "no worse for any card" on the golden corpus, and add a recall
     measure t21 can improve, such as the retired cases re-imported as extraction-only cases (team
     card plus snapshot, no labels) by the operator, since the team files are local.
  B: keep ac2 and re-import the 13 retired-for-not-labelling cases first (operator work, coach
     attestation per card).
  C: drop extraction miss from t21's gate and measure recall on recorded pages only.
  Why A: it keeps the gate honest about what today's corpus can show, and lets t21 still measure a gain.

Q3. ac2's coach confirmation: the proposals are in the report's "Card type proposals" table. Shall the
    task merge --partial on ac2, as t01 did on its sign-off?
```

### PM rulings of 2026-12-14

* **Q1: A.** `card_type` lives in `tests/evals/card_spans/card_types.json` beside `split.json`, one
  entry per case with a `confirmed` true/false flag. A test fails unless the file names exactly the
  corpus's cases (`test_the_committed_file_types_every_golden_case_and_no_other`, already on the
  branch). No golden fixture changes. Nothing on the branch changed for this ruling.
* **Q2: A.** The PM amends v1-e09-t21's ac2 in the next batch to "extraction miss no worse for any
  golden card". The amendment adds a recall measure t21 can improve, on extraction-only cases (team
  card plus snapshot, no labels) that the operator re-imports from the local team files. The
  0-by-construction finding stands as recorded above, and this task does not edit t21.
* **Q3: Yes.** ac2 waits on the coach's confirmation of the card type proposals, so the task closes
  with `scripts/task pr --partial`, as t01 did. The Goal stays `InProgress`. *Overtaken the same day:
  the coach confirmed every type, ac2 passes, and the Goal is `Succeeded`, so `--partial` is not
  needed.*

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-14

**Notes:**

* Validated against the worktree: clean tree at `399b6bf`, 13 files changed against dev, every one
  inside `constraints.packages` apart from this report and the spec's phase. No golden case's text or
  spans changed, no existing metric changed, and no model was called.
* ac1 PASS on the evidence (red 57 failed, 7 passed with each pass explained; green 67; 13 mutants
  caught; byte-identical reruns; the operator's own runs reproduced docs/data). ac2 PASS: the coach
  confirmed every card type on 2026-12-14 in the session, five changed as recorded. The Goal is
  `Succeeded`, so the close is a plain `scripts/task pr`, which overtakes the Q3 ruling.
* The result is the point of the task and is accepted as recorded: on held-out, the hybrid's
  selection F1 gain is +0.034 with a 95% interval of -0.028 to +0.116, so it is not resolved, and
  underline recall's loss nearly is. Future prompt changes (t16 onward) are judged by this script's
  paired interval.
* Deviation 1 (`card_types.json`): ruled A on 2026-12-14. Deviation 2 (reading the local replay
  detail and snapshots read-only on the operator's Mac): accepted, no model call and no cassette
  replay, and the report-only measures run without them. Deviation 3 (the by-type breakdown in the
  new script, not in `run_card_span_eval.py`'s report): accepted, it keeps every committed baseline
  replaying.
* Affected set: stopped at the 600-second limit twice, at about 97% with no failure, under machine
  load of 28 to 46. No shared test ground. Accepted, the rest goes to the pull request's `ci`.
* Follow-ups the PM files: the 8 new files are outside pyright's include list, so CI does not type
  check them (E41 P3); the model's role vocabulary has no `answers` or `kritik` and never guesses
  `internal_link`, carried to v1-e09-t17; the noise-floor second recording, offered to t16.
* Dev moved (PM batch 12-15b and the site back-merge) with no file in common. Close: commit this
  verdict, `scripts/task sync`, then `scripts/task pr`.
