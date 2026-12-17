# Session report: v1-e09-t23-committed-reports-pin-compares-the-markup-answer-schema

| | |
|---|---|
| Task | `v1-e09-t23-committed-reports-pin-compares-the-markup-answer-schema` — The committed-reports pin compares the markup answer schema a repair carries, and the reports it then marks are replayed or re-recorded |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t23-committed-reports-pin-compares-the-markup-answer-schema.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t23-committed-reports-pin-compares-the-markup-answer-schema.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t23-committed-reports-pin-compares-the-markup-answer-schema` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The pin now compares the answer schema a repair carries, and the 13 committed reports it marks are
records that do not replay from this checkout** (the PM's rulings of 2026-12-17, A on Q1 to Q5).

* **Each report records what its repairs carried.** A run writes `run.repair_schemas`: for each
  prompt it repaired, the SHA-256 of the `json_schema` its `model.repair` calls carried, measured from
  the calls themselves.
* **The harness compares it first.** `--as-recorded` refuses a report whose repairs carried another
  schema than this checkout's, before any replay, naming the prompt and both digests. `--write-replayed`
  is refused with it.
* **The pin has three states:** reproduces, a record replayed beside it, and a record that does not
  replay from this checkout, with its reason.
* **15 committed reports carry the key,** each value measured by replaying the report with the new
  harness; the test's expected digests are written by hand from the cassette table.
* **Four reproduce and 13 are records** (the table below). The 13 include t16's 1.2.0-high and
  `config/promoted.yaml`'s 1.1.0 report. Nothing was re-recorded and no model was called.

**Evidence.**

* **Red first.** 3 recording tests failed on the old harness, and 30 pin and refusal tests failed on a
  schema-blind skeleton, t16's 1.2.0-high among them (ac1).
* **Planted changes.** `MAX_MARKUP_SPANS` 300 → 301, and a reworded `style` description, each flip
  t13's pin.
* **Mutants.** 7 run: 6 caught at once; the seventh, a refused repair left unrecorded, survived, and a
  new test now catches it.
* **The affected set** ran to the end under 600 s: `4900 passed, 2 xfailed`, and its slow tests
  passed.

**For the PM first:** I proposed writing the key into 14 reports, but 15 made a repair, and all 15
carry it (Deviation 1).

## Proposal for the PM (2026-12-16, before any build)

### What was checked, offline

Every committed report was replayed with `--as-recorded` from its own cassette root on this Mac, with
its detail written to the session's scratchpad, outside every checkout. No model was called and
nothing under `~/.debate-intelligence` or the checkout was written. Each run was bounded by
`scripts/hard_stop.py 115` and took 2 to 16 s. The load average was 91 from other work on the Mac,
so the runs went one at a time. Three runs per report:

1. **This checkout** (`f0a5fbc`, dev at `0e28c0a` plus the start commit):
   `scripts/run_card_span_eval.py --as-recorded <report> --cassettes <root> --detail <scratchpad>`.
2. **This checkout, with only `MarkupSuggestion`'s JSON schema swapped for the pre-t13 one.** A
   scratch wrapper outside the checkout replaces `MarkupSuggestion.model_json_schema` with the schema
   of `54f73ad`, then runs the same command.
3. **The tree of `54f73ad`**, from a `git archive` in the scratchpad, with `debate_core` imported from
   that archive (`PYTHONPATH`, asserted on `debate_core.__file__`), and the same cassettes.

**Which schemas changed, by digest.** The SHA-256 of each answer schema's JSON text, exactly as
`repair_prompt` puts it in a repair's `json_schema` variable, at every commit that could change it:

| Tree | `CardSelection` | `MarkupSuggestion` |
|---|---|---|
| `c7d93c6` (the contract, 2026-10-25) | `d2012ad0437e…` | `c55a434a52fc…` |
| `54f73ad` (dev before t13's merge) | `d2012ad0437e…` | `c55a434a52fc…` |
| `97363ab` (t13: 300 spans, style wording) | `d2012ad0437e…` | `cb8da6363a67…` |
| `4b37c2d`, `6725806` (before and after t20's enum change) | `d2012ad0437e…` | `cb8da6363a67…` |
| this checkout | `d2012ad0437e…` | `cb8da6363a67…` |

`selection_contract.py` has had only those two commits. `CardSelection`'s schema has never changed,
and `MarkupSuggestion`'s changed once, at t13.

**What each root's repairs carried, measured from the cassettes.** A repair cassette holds the
request's variables, `json_schema` among them. The table counts each root's `model.repair` cassettes
by the prompt they repair and that schema's digest:

| Cassette root (`~/.debate-intelligence/…`) | card.select repairs | card.markup repairs |
|---|---|---|
| `golden-cassettes/complex_reasoning` (Haiku 4.5, 1.0.0) | 8, `d2012a…` | none |
| `golden-cassettes/deep_audit` (Sonnet 4.6, 1.0.0) | 6, `d2012a…` | 4, `c55a43…` |
| `golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0` | 7, `d2012a…` | 5, `c55a43…` |
| `golden-cassettes-card-prompts/card.select-1.2.0+card.markup-1.2.0` | 3, `d2012a…` | 6, `c55a43…` |
| `sonnet-5-5-effort-medium/cassettes` | none | none |
| `hybrid-select-5-5-medium/cassettes` | none | 5, `c55a43…` |
| `t13-markup-1.3.0-sonnet-5-5-medium/cassettes` | none | 4, `cb8da6…` |
| `t16-select-candidates/select-1.2.0-medium/cassettes` | 1, `d2012a…` | 3, `c55a43…` |
| `t16-select-candidates/select-1.2.0-high/cassettes` | none | 5, `c55a43…` |
| `t16-select-candidates/select-1.3.0-medium/cassettes` | none | 7, `c55a43…` |
| `t16-select-candidates/select-1.3.0-high/cassettes` | none | 6, `c55a43…` |

### Every committed report

"Pinned" is `COMMITTED_REPORTS_REPRODUCE` today. "Proposed" is the recommendation (Q4 A, Q5 A).

| Report (`tests/evals/baselines/card_spans/`) | Pinned | This checkout | Old markup schema swapped in | Tree of `54f73ad` | Proposed |
|---|---|---|---|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | True | **reproduces** (0) | reproduces (0) | reproduces (0) | reproduces: its 8 repairs are card.select's |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6` (promoted) | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay (Q5) |
| `…anthropic.claude-sonnet-4-6__dev` | False | **stops** (2) | replayed to the end (0) | replayed to the end (0) | record, does not replay |
| `…anthropic.claude-sonnet-4-6__dev__replayed` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `…anthropic.claude-sonnet-4-6__held-out` | False | **stops** (2) | replayed to the end (0) | replayed to the end (0) | record, does not replay |
| `…anthropic.claude-sonnet-4-6__held-out__replayed` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` | False | **stops** (2) | replayed to the end (0) | replayed to the end (0) | record, does not replay |
| `…1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev` | True | **reproduces** (0) | reproduces (0) | reproduces (0) | reproduces: no repair |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5` | True | **reproduces** (0) | reproduces (0) | reproduces (0) | reproduces: no repair |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` (the 1.1.0 hybrid) | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5` (t13) | True | **reproduces** (0) | **stops** (2) | not at that commit | reproduces: recorded on t13's schema |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` (dev's) | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | True | **stops** (2) | reproduces (0) | reproduces (0) | record, does not replay |

The numbers in brackets are exit codes. Every "stops" is `stopped: MissingFixtureError: no recorded
answer for prompt model.repair@1.0.0` at that root's `model.repair/<key>.json`. "Replayed to the end"
is a snap-and-merge record (v1-e09-t10): it is replayed, not compared, and then compared with its
`__replayed` report. t13's report going red when the old schema is swapped in is the planted change
working in the other direction: its repairs carry t13's schema.

**Nothing can simply be replayed.** "Replay it (where no repair is involved)" covers only the four
that already reproduce, and they need nothing. Each of the other 13 made at least one card.markup
repair, so each must either be re-recorded or pinned as a record (Q4).

### How the pin compares the schema (Q1, Q2, recommended A)

* **The report records what its repairs carried.** `run.repair_schemas` maps each prompt the run
  repaired (`card.select`, `card.markup`) to the SHA-256 of the `json_schema` text its `model.repair`
  calls carried. `CountingRouter` measures it from each repair request's own variables and never
  recomputes it, so a replay writes the recording's value. The key is written only when the run made
  a repair, as `sample` and `replay_of` are, so no run key set pinned elsewhere moves.
* **The harness compares it.** `RecordedReplay` reads the key. This checkout's digest for a prompt is
  taken from `structured_output.repair_prompt` itself, on the prompt's registered output schema, so
  the formula exists only once. A new `replays_from_this_checkout(recorded)` is true when every
  recorded digest equals this checkout's.
* **`--as-recorded` refuses a mismatch before it replays** (exit 2), naming the prompt, both digests
  and what to do. Today the same run fails part-way, at the first repair, with a bare
  `MissingFixtureError`. `--write-replayed` is refused too, because its replay could not finish
  either.
* **The pin gets a third state.** `COMMITTED_REPORTS_REPRODUCE`'s values change from a bool to one of:
  * reproduces;
  * a record, replayed beside it (today's `False`: another snap and merge);
  * a record that does not replay from this checkout, with its reason.

  The parametrized pin test asserts the harness's decision for each committed report. A new test
  asserts that `--as-recorded` refuses each "does not replay" report up front.
* **The committed reports get the key** (Q2 A). 14 of the 17 made a repair; the three Sonnet 5.5
  medium reports without one get no key. The values are measured with the new harness: a replay of
  each report, with the old schema swapped in where it needs it, writes its `repair_schemas` to the
  scratchpad, and only that key is copied into the committed JSON. The `.md` files do not change. The
  test's expected digests are written by hand from the cassette table above (agreement 6), not read
  back from the reports.

### Tests, red first, and the planted change

* **Red on today's tree (ac1).** Set the pin to the truth for the 13. Today's harness ignores the
  schema, so t16's 1.2.0-high parameter, and the other 9 pinned True, fail; the three snap-and-merge
  records already pinned False fail as well, because their pin value becomes the third state. The new refusal test fails too, because today's harness
  replays instead of refusing.
* **Invented worlds** (`invented_corpus.py`, no real cassette). For card.markup, and again for
  card.select:
  * a recording whose answer is repaired writes `run.repair_schemas`, with the right prompt and
    digest;
  * a run with no repair writes no key;
  * with the schema monkeypatched after the recording, `--as-recorded` refuses with the named
    digests;
  * with the schema unchanged, the replay reproduces.
* **Planted schema change.** On a scratch commit, `MAX_MARKUP_SPANS` 300 → 301 flips the pin test for
  t13's 1.3.0 report, the one that reproduces with card.markup repairs on today's schema. It does not
  flip the Haiku and Sonnet 5.5 reports, which carry no markup repair. The commit is then dropped.
  A second plant, a reworded `MarkupSpan.style` description, does the same.

### Re-recording costs (Q4 B to D), computed

One recording re-records every report cut from its cassettes. Costs are the recordings' own
`totals.cost_usd`.

| Recording | Reports it covers | Cost |
|---|---|---|
| card.select 1.0.0 on Sonnet 4.6, `deep_audit`, all | 1 | $1.6608 |
| 1.1.0 on Sonnet 4.6, all (was dev $0.9922 + held-out $1.0441) | 5: promoted, dev, held-out and the two `__replayed` | $2.0363 |
| 1.2.0+1.2.0 on Sonnet 4.6, dev | 2: the record and its `__replayed` | $1.0724 |
| 1.1.0 hybrid, all | 1 | $1.5636 |
| t16 1.2.0 medium / 1.2.0 high / 1.3.0 medium / 1.3.0 high | 1 each | $1.4577 / $1.7506 / $1.5750 / $1.6176 |
| **All eight** | 13 | **$12.7340** |

* **Fill-in (Q4 D).** All 41 pre-t13 markup repairs were answered by Sonnet 4.6: 149,003 input and
  55,304 output tokens, which is $0.4470 + $0.8296 = **$1.2766** at `config/model_pricing.yaml`'s
  rates. A fill-in asks the same requests with the new schema, so its cost should be close to this.
* **Days.** Under dev's $10 day, all eight need two days. They could start Friday 2026-12-18 at the
  earliest, sharing days with t17's Days 2 and 3 and with t20, never on a Wednesday.

### Files the build would touch (all inside the spec's packages)

* `tests/evals/card_spans/runner.py`: `CallRecord` gets the repair's schema digest.
* `tests/evals/card_spans/report.py`: `RunInfo.repair_schemas`, written only when set.
* `scripts/run_card_span_eval.py`: `RecordedReplay.repair_schemas`, this checkout's digest from
  `repair_prompt`, `replays_from_this_checkout`, the up-front refusal, and the docstring's account of
  committed reports.
* `tests/evals/card_spans/test_card_span_runner.py`: the pin's three states, the refusal test and the
  invented-world tests.
* `tests/evals/baselines/card_spans/*.json`: `run.repair_schemas` in the 14 reports that made a repair.
  Nothing else in them changes.
* `docs/data/card-span-committed-reports.md` (new): each committed report, whether it replays from
  dev, and why not. It also says that a figure recorded before 2026-12-15 measured card.markup under
  the pre-t13 schema wording (Q3).
* No prompt, version, route, effort, routing file, `selection_contract.py` or `config/promoted.yaml`
  change, and no other task's spec.

### For the PM

```text
v1-e09-t23, proposal before the build (report: "Proposal for the PM").

Finding: 13 of the 17 committed card span reports no longer replay from dev, not only t16's
1.2.0-high. Every one stops at its first card.markup repair (MissingFixtureError, model.repair@1.0.0).
10 of them are pinned as reproducing, among them config/promoted.yaml's 1.1.0 report, the 1.1.0
hybrid whose selection F1 t26's threshold quotes, and dev's 1.2.0-high. The cause is t13's MarkupSuggestion schema
alone: with only that schema swapped back, all 13 replay at this checkout, and all 16 pre-t13 reports
replay from 54f73ad (dev before t13). CardSelection's schema has never changed. These four reproduce:
Haiku 1.0.0 (its repairs are all card.select's), Sonnet 5.5's dev and all (no repairs), and t13's
1.3.0 (recorded on the new schema).

Q1. How the pin compares the schema.
  A (recommended): each report records run.repair_schemas, the SHA-256 of the json_schema text its
     model.repair calls carried, for each prompt repaired (card.select, card.markup), measured from
     the calls. The harness compares it with what this checkout's repair would carry, --as-recorded
     refuses a mismatch up front naming both digests, and the pin gains a third state, "a record that
     does not replay from this checkout", with its reason.
  B: the same, for card.markup's schema only (the spec's words).
  C: read the schema from the cassettes. They live on the operator's Mac, so CI's pin test could not.
  Why A: card.select's repair carries CardSelection's schema the same way. A costs nothing more, and
  no report flips on it today.

Q2. The fingerprints of the 17 committed reports.
  A (recommended): write run.repair_schemas into the 14 that made a repair. The values come from
     replaying each with the new harness; the test's expected digests are written by hand from the
     cassette table. Nothing else in those files changes, and no .md changes.
  B: leave the committed JSON as it is and keep a table of name to schemas in the test. The harness
     cannot refuse these reports up front, so a replay still stops part-way.
  Why A: the harness, not only the test, can then say why a report does not replay.

Q3. Haiku 1.0.0 and Sonnet 5.5's dev and all replay, but their card.markup answers were given under
    the pre-t13 schema wording (the key ignores the schema's content; only a repair carries it).
  A (recommended): they reproduce (the pin is about replay). docs/data says once that figures
     recorded before 2026-12-15 measured markup under the old wording; that is true of all 16.
  B: mark them too. That needs each recording's schema where no repair recorded it, inferred from
     the recording's date. And "replay it" would re-commit a replay that carries the new fingerprint
     while measuring the old wording.
  Why A: the fingerprint stays measured, never inferred, and no report claims a wording it did not
  measure.

Q4. The 13 that do not replay (none can simply be replayed: each made a card.markup repair).
  A (recommended): pin all 13 as records that do not replay from this checkout, with the reason: their
     markup repairs carry the answer schema from before v1-e09-t13, and they replay from 54f73ad
     (verified for each). $0. Comparisons and the gate read the reports' figures, never a replay, so
     nothing that reads them changes. t17's three 1.2.0-high baseline samples (from Thursday, new
     schema) become the current-schema measurement of dev's configuration. t26 decides whether it
     records a fresh hybrid to compare against.
  B: re-record all eight recordings (operator): $12.73 at their recorded costs, two dev days from
     Friday 2026-12-18, sharing days with t17's Days 2-3 and t20. Every figure moves, so docs/data's
     t13, t15 and t16 comparisons, and the rulings made on them, would be redone.
  C: re-record only the two in use: dev's 1.2.0-high ($1.75) and the 1.1.0 hybrid ($1.56), $3.31 on
     one day from Friday; pin the other 11 as records. t17's samples already duplicate 1.2.0-high.
  D: a "fill-in" mode that replays what answers and records only the 41 unanswered markup repairs
     (Sonnet 4.6; $1.28 if the requests cost what they did). It needs a new harness mode and leaves
     each report's answers recorded on two dates. Figures move on the repaired cards only.
  Why A: no figure a ruling rests on moves, and no dev day goes to it. t28's relabel will re-score only
  the four that replay, and pin the rest as records, which its ac2 already allows.

Q5. config/promoted.yaml's report (1.1.0 on Sonnet 4.6, split all, $2.04 to re-record).
  A (recommended): pin it as a record that does not replay, and leave it un-recorded. The gate
     compares the head's report with its figures and never replays it. The next promoted state's
     report is recorded on the new schema anyway.
  B: re-record it. That also covers dev, held-out and the two __replayed reports, but changes the
     promoted baseline's figures, so docs and the gate's comparison move.
  Why A: the promotion baseline stays the measurement that was ruled on.

Not asked: no prompt, version, route, effort or contract changes; no model call; nothing re-recorded
before a ruling, and anything ruled re-recorded runs Friday or later.
```

### The PM's rulings (2026-12-17)

* **Q1: A.** `run.repair_schemas`, the SHA-256 of the `json_schema` each prompt's `model.repair` calls
  carried, for card.select and card.markup, measured from the calls. `--as-recorded` refuses a
  mismatch up front, naming both digests. The pin gains a third state, "a record that does not
  replay from this checkout", with its reason.
* **Q2: A.** The key is written into the 14 reports that made a repair, with values from a replay
  by the new harness. The test's expected digests are written by hand from the cassette table.
  Nothing else in those files changes.
* **Q3: A.** Haiku 1.0.0 and Sonnet 5.5's dev and all reports reproduce. docs/data says once that
  figures recorded before 2026-12-15 measured markup under the old wording.
* **Q4: A.** All 13 are pinned as records that do not replay from this checkout, with the reason:
  their markup repairs carry the schema from before v1-e09-t13, and they replay from `54f73ad`,
  verified for each. Nothing is re-recorded.
  * **t17's 1.2.0-high baseline samples** (card.select 1.2.0 on Sonnet 5.5 at high, card.markup
    1.1.0 on Sonnet 4.6, from Thursday 2026-12-17, on the new schema) become the current-schema
    measurement of dev's configuration. The committed 1.2.0-high report stays a record of the
    measurement t16's ruling was made on.
  * **t26 decides** whether to record a fresh 1.1.0 hybrid on the new schema to compare its
    candidates against, or to compare against the committed record.
* **Q5: A.** `config/promoted.yaml`'s 1.1.0 report is pinned as a record that does not replay, and
  is not re-recorded.
* Every test is shown red first. The whole affected set runs to the end, under
  `hard_stop.py 600 … affected_tests.py --run --slow`, before the report and after any sync. No
  push and no pull request.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `committed-reports-pin-compares-the-markup-answer-schema` | DONE | Built in the order below, each part shown red first; the node's command passes: `uv run pytest tests/evals/card_spans -k committed_report` → `49 passed in 3.02s` |

**How it was built, in commit order:**

| Commit | What |
|---|---|
| `90d3179` | The proposal (above), before any build |
| `7baa570` | Recording tests, red; invented cards learn a selection repair and a markup repair that answer |
| `eb83a10` | A run records `run.repair_schemas` (`CallRecord.repair_schema`, `RunInfo.repair_schemas`, one printed line per prompt) |
| `8f2258c` | `run.repair_schemas` written into the 15 committed reports that made a repair, measured by replay |
| `e86ea47` | Pin and refusal tests, red, on a skeleton whose comparison is schema-blind (`ReplayState`, `checkout_repair_schema`) |
| `cfc218c` | The comparison and the up-front refusal |
| `3c0e239` | The harness's docstring |
| `e6fe8a9` | A test for a repair whose answer was refused, from the surviving mutant |
| `5b877d3` | `docs/data/card-span-committed-reports.md` |
| `7d6bc5b` | The pin's long report names built from three named stems (line length) |
| `e715ba9` | Goal Succeeded |

### The red runs

* **Recording, on the old harness** (`7baa570`): `.venv/bin/python scripts/hard_stop.py 115
  .venv/bin/python -m pytest tests/evals/card_spans/test_repair_schemas.py -q -n 0 --tb=line` →
  `3 failed, 1 passed`.
  * Each failure is at its `run.repair_schemas` assertion (`assert None == {...}`), after the card's
    repair count had held.
  * The pass is the "no repair, no key" test, which the old harness meets by writing nothing. A mutant
    that writes the key empty is caught by it (below).
* **Pin and refusal, on the schema-blind skeleton** (`e86ea47`): the same command over
  `test_repair_schemas.py` and `test_card_span_runner.py`, `-k "committed_report or repair_schema or
  refused or replays or reproduces or checkout_s"` → `30 failed, 61 passed`. All are assertions:
  * **13** at `test_which_committed_reports_reproduce_from_this_checkout`: 10 `REPRODUCES is
    DOES_NOT_REPLAY`, among them **t16's 1.2.0-high (ac1)**, and 3 `RECORD is DOES_NOT_REPLAY`, the
    snap-and-merge records.
  * **13** at the committed-report refusal's message assertion. They exit 2 on the missing folder the
    test names, not on the schema.
  * **4** invented-world refusals. Two exit 0 where 2 is wanted. The changed-schema test and the
    `--write-replayed` test exit 2 at `MissingFixtureError`, without the message.
* **The hand-written schema test on the reports before the backfill**: with `eb83a10`'s reports
  checked out, `-k each_committed_report_records` → `15 failed, 2 passed`. The 15 are the reports
  that made a repair. The reports were restored with `git checkout HEAD --`, and `git status` was
  clean.

### The planted schema changes (ac1)

Each was planted in `selection_contract.py` on the committed tree, then run with
`… -m pytest tests/evals/card_spans -k committed_report`, then restored with `git checkout HEAD --`:

| Plant | Result |
|---|---|
| `MAX_MARKUP_SPANS: Final = 301` | `14 failed, 35 passed`: t13's 1.3.0 pin flips from reproduces to does not replay, and the 13 refusals fail on the checkout digest they name. The Haiku and Sonnet 5.5 pins hold: no markup repair |
| `style`'s description, "read aloud" → "spoken aloud" | `14 failed, 35 passed`, the same 14 |

### Mutants (7, on the new logic)

Each was applied to the committed tree and run against `test_repair_schemas.py` and
`test_card_span_runner.py` (`-n 4`), then restored from HEAD. The scratch script is outside the
checkout.

| Mutant | Result |
|---|---|
| The up-front refusal removed | CAUGHT (17 failed) |
| Repairs keyed by `model.repair`, not the prompt repaired | CAUGHT (5 failed) |
| The digest taken over the schema's name, not its text | CAUGHT (6 failed) |
| `repair_schemas` written when empty | CAUGHT (1 failed) |
| card.select's repairs never compared | CAUGHT (1 failed) |
| The report's recorded schemas not read | CAUGHT (30 failed) |
| A refused repair's schema not recorded | **SURVIVED**, then CAUGHT |

**How the survivor was closed.** Its first test used invented answers that the guard refuses. Those
never reach the router's refusal path, so the test passed under the mutant too. The test in `e6fe8a9`
instead files the repair's cassette as a refused answer (v1-e05-t10's shape, usage kept), which the
replay router raises. That test fails under the mutant (`assert None == {'card.markup': …}`) and
passes on HEAD.

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the pin's test fails on today's tree for t16's 1.2.0-high baseline, and passes once the schema is compared and that report is dealt with, by a test shown failing first and a planted schema change that flips it | PASS | **Red:** on the schema-blind skeleton (`e86ea47`), `test_which_committed_reports_reproduce_from_this_checkout[card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json]` failed at `assert <ReplayState.REPRODUCES> is <ReplayState.DOES_NOT_REPLAY>`, with 29 others ([The red runs](#the-red-runs)). **Green:** after `cfc218c`, `tests/evals/card_spans` → `333 passed`. **Planted:** `MAX_MARKUP_SPANS` 301, and a reworded `style` description, each flip t13's pin ([The planted schema changes](#the-planted-schema-changes-ac1)). **On the real cassettes:** `--as-recorded` on the 1.2.0-high report exits 2 before replaying, naming `c55a434a…` and `cb8da636…`; t13's report still prints `this replay reproduces` |
| ac2: every committed card span report is checked with --as-recorded and listed as reproduces, replayed, re-recorded (operator) or pinned as a record with its reason; the pin's test passes | PASS | All 17 were checked offline three ways ([Every committed report](#every-committed-report)), and again with the new harness to measure `repair_schemas`. **Listed:** 4 reproduce, and 13 are pinned as records that do not replay from this checkout, each with the reason `BEFORE_T13_MARKUP_SCHEMA`: their markup repairs carried the pre-v1-e09-t13 schema, and every call replays from `54f73ad`, verified for each. None replayed and none re-recorded (Q4 A, Q5 A). Listed in `COMMITTED_REPORTS_REPRODUCE` and `COMMITTED_REPORTS_THAT_DO_NOT_REPLAY`, and in `docs/data/card-span-committed-reports.md`. **The pin's test:** `uv run pytest tests/evals/card_spans -k committed_report` → `49 passed in 3.02s` |
| Node: `uv run pytest tests/evals/card_spans -k committed_report` | PASS | `49 passed in 3.02s` |

### Checks before the report

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, after the last code change | `121 of 868 test files (13.9%) chosen in 25.7 s from 24 changed files`; `4900 passed, 2 xfailed in 160.93s`; slow tests: `2 test files, pytest exited 0 after 20 s; passed` (`1 passed`). Exit 0, 211 s in all, **to the end** |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans -q -n 4` | `333 passed in 10.85s` |
| `uv run --frozen ruff format --check .`; `uv run --frozen ruff check .` | `2407 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` (whole project, after the last format) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports`; `uv run --frozen python scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `docs_index.py --check-descriptions`; `check_links.py`; `check_command_blocks.py --base origin/dev` | `All 82 indexed documents under docs/ have a description`; `OK: 4308 relative links and anchors in 779 Markdown files`; `OK: no '#' comments in 778 shell code blocks in 305 Markdown files (1 session reports changed since origin/dev)` |

## Files changed

* **`scripts/run_card_span_eval.py`.** New pieces:
  * `RecordedReplay.repair_schemas`, read from the report;
  * `ReplayState`, the pin's three states;
  * `checkout_repair_schema`, this checkout's digest, taken through `structured_output.repair_prompt`
    on the prompt's registered schema;
  * `repair_schema_mismatches`, `replays_from_this_checkout` and `replay_state`;
  * the up-front refusal in `_resolve_as_recorded`;
  * `_repair_schemas`, built from the run's calls;
  * one printed line per repaired prompt, and the docstring.
* **`tests/evals/card_spans/runner.py`.** `CallRecord.repair_schema` and `carried_schema`: the SHA-256
  of a repair request's own `json_schema` variable, refused answers included.
* **`tests/evals/card_spans/report.py`.** `RunInfo.repair_schemas`, written last in `run` and only
  when set.
* **`tests/evals/card_spans/invented_corpus.py`.** `InventedCard.repair_selection` and
  `repair_markup`, with `refused_markup_answer`: a repair that answers, for either prompt.
* **`tests/evals/card_spans/test_repair_schemas.py`** (new). Recording (5 tests), refusal (4), the two
  that still replay, and this checkout's digests.
* **`tests/evals/card_spans/test_card_span_runner.py`.** The pin is three-state, with
  `COMMITTED_REPORTS_THAT_DO_NOT_REPLAY` (each record's reason) and `COMMITTED_REPORTS_REPAIR_SCHEMAS`
  (hand-written). New tests: the schemas each report records, and the up-front refusal of the 13.
* **`tests/evals/baselines/card_spans/*.json`.** `run.repair_schemas` in the 15 reports that made a
  repair. Nothing else changes in them, and no `.md` changes.
* **`docs/data/card-span-committed-reports.md`** (new). Each committed report, whether it replays from
  dev and why, and Q3's sentence on figures recorded before 2026-12-15.
* **The spec's Goal** set to `Succeeded`, and this report.

**Not changed:** any prompt, version, route, effort or routing file; `selection_contract.py`;
`config/promoted.yaml`; any other task's spec.

## Deviations from the spec

1. **15 reports carry `run.repair_schemas`, not the 14 of Q2's ruling.**
   * My proposal said 14 because it counted three Sonnet 5.5 medium reports without a repair. There
     are two: dev and split-all. Their `totals.repairs` is 0, and every other report's is above 0.
   * The ruling's rule, "the reports that made a repair", gives 15, and that rule is what was applied.
   * The test checks it both ways: the key is present exactly when `totals.repairs > 0`.
2. **None of the 13 is "replayed".** The spec's outcomes are reproduces, replayed, re-recorded or
   pinned as a record. Each of the 13 made a card.markup repair on the old schema, so none can replay
   from this checkout, and the PM ruled them records (Q4 A, Q5 A).

## Decisions and assumptions

* **The pin's state for v1-e09-t09's three snap-and-merge records** (`__dev`, `__held-out`, and the
  1.2.0 `__dev`) moves from "a record, replayed beside it" to "does not replay". Their replayed reports
  beside them do not replay either. So the middle state pins no committed report today; the harness
  and its invented-world tests keep it.
* **The digest is of the text a repair sends,** measured from each `model.repair` request's
  `json_schema` variable. It is never recomputed from the schema class. This checkout's side is taken
  through `repair_prompt` itself, so the formula exists in one place.
* **A refused repair counts.** Its cassette is filed under the same schema-bearing key.
* **A report that names no `repair_schemas`,** one written before this task, replays exactly as before:
  nothing is compared, and the replay decides.
* **The refusal runs before any folder is read,** so CI can pin it on the committed reports without
  their cassettes.
* **The measurement that filled the 15 reports** ran on this Mac with a scratch wrapper outside the
  checkout. The wrapper swaps `MarkupSuggestion`'s schema back to `54f73ad`'s for the 13 that do not
  replay; it was used only to read the printed digests. Each value equals one of the three digests
  found in every repair cassette on the Mac.

## Operator follow-ups

None. Nothing was re-recorded (Q4 A, Q5 A), and every check above ran in the session.

## Follow-up work

* **`_figures_line` stops on a run whose cost is unknown** (E09 upkeep). A refused answer whose router
  reported no usage gives the run a `None` cost, and printing it raises `TypeError: unsupported format
  string passed to NoneType.__format__` after the report is written. It was seen with an invented
  cassette. No cassette on the Mac is known to lack usage; this was not checked across all of them.
  Not this task's.
* **v1-e09-t26** decides whether to record a fresh 1.1.0 hybrid on today's schema, or to compare
  against the committed record (Q4 A).
* **v1-e09-t28's relabel** can re-score only the four reports that replay. Its ac2 already allows
  pinning the other 13 as records.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* ac1 and ac2 PASS; the node's criterion passes (49 passed). Red runs, both planted schema changes and
  7 mutants (the survivor closed by e6fe8a9) accepted.
* Deviation 1 CONFIRMED: the ruling's rule ("the reports that made a repair") gives 15; the proposal's
  14 was a miscount. Deviation 2 CONFIRMED (Q4 A, Q5 A).
* Decisions accepted, including the three snap-and-merge records moving to does-not-replay.
* The affected set ran to the end (4900 passed, slow passed).
* Follow-up for the next PM batch: _figures_line raises on a run whose cost is unknown (E09 upkeep).
