# Session report: v1-e09-t17-card-type-guidance-oracle-experiment

| | |
|---|---|
| Task | `v1-e09-t17-card-type-guidance-oracle-experiment` — Cutting guidance chosen by card type is tested with the coach's labels before it is wired to --need |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t17-card-type-guidance-oracle-experiment.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t17-card-type-guidance-oracle-experiment.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t17-card-type-guidance-oracle-experiment` |
| Session status | BLOCKED: stopped at the proposal, as the brief asks. Nothing is built until the coach approves the guidance text and the PM rules on the questions below. <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This session stopped at the proposal the brief asked for, and has built nothing. It has made no model
call, written no prompt file and changed no code. The proposal has four parts:

* **The `card_type_guidance` block:** one paragraph per card type, ready for the coach to correct
  ([The proposed guidance](#the-proposed-guidance)). The block goes on card.select 1.2.0, which dev
  cuts with at effort high. It is new version **1.4.0**: 1.2.0's text exactly, plus the block, which
  is chosen by the coach's type for each card.
* **The experiment's design:** how the 3 samples per card are recorded and paired
  ([Samples and pairing](#samples-and-pairing)). Building it needs one fix first:
  `scripts/compare_card_span_reports.py` keys an arm's reports by file name, so three samples that
  share a name would silently count as one.
* **The cost:** about $10.54 over three recording days, $3.51 a day
  ([Cost and schedule](#cost-and-schedule)).
* **Seven questions for the PM**, each with lettered options and a recommendation, plus the items
  the coach is asked to approve ([Questions for the PM](#questions-for-the-pm)).

**Look at this first: the research's uniqueness figure does not match the committed reports.**
The spec cites the research as finding uniqueness at selection F1 .19 on both models. Under the
coach-confirmed types (v1-e09-t15), the committed reports put uniqueness at:

* 0.266 for Sonnet 5.5 alone on 1.1.0;
* 0.446 for the hybrid;
* 0.507 for Sonnet 4.6 on 1.1.0;
* 0.591 for 1.2.0 at high, the candidate this block goes on.

Under 1.2.0 at high, the weakest type is **link** (0.441), not uniqueness
([What the labels show](#what-the-labels-show-by-type)). The research file is not in the
repository, so this session could not reconcile the two. One likely cause: the research's figure was
taken before the coach moved three cards between uniqueness and answers on 2026-12-14. The proposal
therefore leans on t15's labels for every type, and on the research's finding for uniqueness.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-type-guidance-oracle-experiment` (Type guidance tested) | Not started | Waiting for the coach's approval of the guidance text and the PM's rulings. The proposal is below. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach approves the per-type guidance text (operator), and the oracle experiment's paired result, overall and per type, is in docs/data (operator records) | NOT RUN | The guidance text is proposed below and waits for the coach. No recording has been made. |
| ac2: if it goes, the type reaches card.select from --need and --argument for both search --auto-cut and cut, with the no-type fallback, by tests shown failing first; if not, the report says why and nothing is wired | NOT RUN | Depends on ac1's result. |
| Node: `uv run pytest packages/debate_core/tests -k "card_type or select"` | NOT RUN | No code yet. |

The checks run before this report are listed under
[Checks before the report](#checks-before-the-report).

## What the labels show, by type

**Where these figures come from.** Every number below is a score, a count or a paragraph index from:

* the committed reports;
* the golden fixtures' `expected.json` (the coach's selection offsets);
* the snapshot copies' paragraph boundaries;
* the local detail of t16's card.select 1.2.0-at-high recording
  (`~/.debate-intelligence/t16-select-candidates/select-1.2.0-high/detail`).

No card or article text is quoted. The reads were made read-only from a scratch script outside the
repository, in seconds each, as t15's and t16's sessions did.

**Selection F1 by type** (`uv run --frozen scripts/compare_card_span_reports.py`, committed reports
only, all 30 cards, the coach's confirmed types):

| Type | n | 4.6, 1.1.0 | 5.5 alone, 1.1.0 | hybrid 1.1.0 | 1.2.0 at high (selection P / R) |
|---|---|---|---|---|---|
| uniqueness | 3 | 0.507 | 0.266 | 0.446 | **0.591** (0.667 / 0.543) |
| link | 6 | 0.344 | 0.274 | 0.398 | **0.441** (0.875 / 0.400) |
| internal-link | 5 | 0.702 | 0.517 | 0.615 | **0.754** (0.972 / 0.715) |
| impact | 7 | 0.526 | 0.392 | 0.559 | **0.608** (0.980 / 0.527) |
| answers | 9 | 0.540 | 0.298 | 0.620 | **0.703** (0.805 / 0.722) |

**Where 1.2.0 at high starts and stops, against the coach.** These are **dev cards only** (20). The
guidance is drafted from these, as 1.3.0 was. The script's output also printed the held-out rows, so
the session has seen them, but no sentence of the draft rests on them.

* **Uniqueness, 1 dev card** (`pf-027`). The coach's cut starts at the article's first paragraph and
  runs 141 words. The model starts at paragraph 16 of 48, cuts 4.3 times the coach's length, and
  scores F1 0. This is the research's finding: the coach cuts the status-quo lede, and the model looks
  for the claim. The other two uniqueness cards are held-out.
* **Link, 4 dev cards** (`ld-003`, `ld-016`, `pf-004`, `pf-008`). The coach starts at paragraph 1, 1,
  2 and 6. The model starts later on all 4 (paragraphs 9, 5, 5 and 14). It cuts 0.10 to 0.60 of the
  coach's length; the coach's cuts are 625 to 1,096 words. **Link cards are long and start early, and
  the model starts at the effect.**
* **Internal-link, 3 dev cards.**
  * `ld-006`: the coach starts at paragraph 1, the model at paragraph 7, with 0.55 of the coach's
    length.
  * `ld-013`: an exact match.
  * `pf-011`: the model starts one paragraph early, with 1.16 of the length.
* **Impact, 4 dev cards** (`ld-017`, `pf-024`, `pf-033`, `policy-014`). The model starts at the
  coach's paragraph on all 4, but stops early on all 4: 0.11, 0.43, 0.74 and 0.22 of the coach's
  length. The coach's cuts are 351 to 2,024 words. **Impact cards run on through the consequence.**
* **Answers, 8 dev cards.** No single pattern:
  * the model starts later on 3, at the same paragraph on 4, and earlier on 1;
  * it cuts shorter on 4 and longer on 3.

  The answers paragraph rests on the type's definition (t15's rule) more than on a measured pattern.
* **Kritik:** no golden card, so no figure.

## The proposed guidance

### Where the block goes

**One prompt.** card.select **1.4.0** is 1.2.0's text exactly, system message included, plus one new
variable, `card_type`, and one block in the user message, between the research need and the source:

```text
Research need: {{ research_need }}
{% if card_type %}
Card type: {{ card_type }}. <the paragraph for that type, from the six below>
{% endif %}
The source:

{{ numbered_snapshot }}
```

* **The six paragraphs live in the prompt file**, as one Jinja `if`/`elif` over the six type ids. They
  are locked with the prompt, as every prompt's text is. There is no separate prompt per type
  (forbidden), and no guidance text in code.
* **The type is always given, never guessed.** The model guessing the type is forbidden. In the
  oracle experiment the type is the coach's, from `tests/evals/card_spans/card_types.json`. Once
  wired, it comes from `--need` and `--argument`.
* **The block's place.** It sits in the user message, not the system message. The system message
  then stays the same for every card, and the only difference between the two arms is the block.
* **The type ids** are t15's: `uniqueness`, `link`, `internal-link`, `impact`, `answers`, `kritik`.
* **argument_role.** With the type known, the paragraph tells the model which role to answer for the
  four types the role enum names. For answers and kritik, which the enum cannot name, the model
  names the link the answer or criticism is aimed at. Question 6 offers the other choice.

### The six paragraphs, for the coach to correct

The coach is asked to approve or correct each paragraph. Selection matters most to the coach, so
every paragraph is about where the cut starts and stops. Underlining and highlighting are
card.markup's, and t13 owns markup ("The markup block follows v1-e09-t13"), so no paragraph speaks to
them. They are still measured and reported.

**Uniqueness** (133 words). This draft rests on the research's finding and one dev card.

> This is a uniqueness card. It proves what is true now: the state of things before the plan or the
> other side's action, such as an outcome that has not happened yet or a trend that is underway. A
> debater cuts it from where the source reports the present, and in a news story or a report that is
> usually the opening: the first paragraphs, which say what is happening, what has just happened and
> which way things are going. Start there, even when a later paragraph states the need's claim more
> plainly. Stop where the source turns from describing the present to predicting, explaining causes
> or recommending. When the description of the present is short, the card is short: do not pad it
> with the argument that follows. In argument_role, answer uniqueness.

**Link** (113 words). This draft rests on 4 dev cards: the model starts later and cuts 0.10 to 0.60
of the coach's length.

> This is a link card. It proves that the action the need names, such as a policy, a law or a
> decision, causes the effect the debater's argument needs. A debater cuts it long: from where the
> source introduces the action, what it does and whom it affects, through each step by which it
> produces the effect, to the effect itself. Start where the source first describes the action,
> which is often near the top of the article, not at the sentence that names the effect. Run through
> the whole mechanism: a passage that states the effect without showing how the action causes it is
> not a link card. In argument_role, answer link.

**Internal-link** (95 words). This draft rests on the type's definition and `ld-006`'s late start.

> This is an internal-link card. It proves one step in the middle of a chain: that one effect leads
> to the next. A debater cuts it from where the source sets up the cause the step starts from,
> through the author's reasoning, to the consequence. Both ends of the step belong in the card: a
> passage that describes only the cause, or only the consequence, does not prove the step. Start
> where the source introduces the cause, which is often several paragraphs before the sentence that
> states the step most plainly. In argument_role, answer internal_link.

**Impact** (96 words). This draft rests on 4 dev cards: the model starts in the right place on all 4
and stops early on all 4.

> This is an impact card. It proves why the outcome at the end of the chain matters: how bad it is,
> how many it reaches, how fast and how likely. A debater cuts it through the whole consequence: from
> where the source introduces the outcome, through each way the author says it escalates or spreads,
> to the worst result the author describes. Do not stop at the first sentence that says the outcome
> is harmful: the paragraphs after it, which say how far it goes, are usually why the card is read.
> In argument_role, answer impact.

**Answers** (123 words). This draft rests on the type's definition: the dev cards show no single
pattern. The sentence about setting up the opposing view is a guess for the coach to confirm or cut.

> This is an answers card. It responds to an argument the other side makes: it shows that the
> argument's claim is false, that its cause does not lead to its effect, that the effect is small or
> unlikely, or that it runs the other way. The need says which claim is answered. Cut where the
> author argues against that claim: start where the author sets up the view they answer, when they
> do, so a listener knows what is being refuted, and run through every reason and piece of evidence
> the author gives against it. A passage that only states the view, or agrees with it, is not an
> answers card. In argument_role, name the link of the chain the answer is about.

**Kritik** (91 words). This draft has no golden card, so the experiment cannot test it (question 5).

> This is a kritik card. It criticizes the assumptions behind the other side's argument: how it
> frames the problem, the values it relies on or the language it uses. A debater cuts the author's
> theory together with its application: where the author names the assumption, why it is wrong or
> harmful, and what follows from it. Kritik authors build their argument over many paragraphs: keep
> the reasoning whole rather than cutting the one sentence that states the conclusion. In
> argument_role, name the link of the chain the criticism is aimed at.

## Samples and pairing

**The two arms.** Both run dev's configuration: card.select on Sonnet 5.5 at effort high, and
card.markup 1.1.0 on Sonnet 4.6 (Bedrock). They differ only in the select version:

* **guidance:** card.select 1.4.0, with each card's type from `card_types.json`;
* **baseline:** card.select 1.2.0, with no block.

**Three samples, three roots.** A cassette's key is the prompt, its version, its variables and the
schema (`fixture_key.py`). Three samples of one card would share a key, so each sample is its own
recording into its own folder, `~/.debate-intelligence/t17-card-type-guidance/<arm>-sample-<N>/`, with
cassettes and detail. Each recording covers all 30 cards (`--split all`).

**Pairing** uses t15's `scripts/compare_card_span_reports.py`, given three `--baseline` and three
`--candidate` reports:

* each card's score in an arm is the mean of its 3 samples;
* the difference is the guidance mean less the baseline mean, card by card;
* the 95% interval comes from 10,000 resamples of the articles, seed 20261215;
* it gives the by-type rows from the coach's types, for selection and for underline.

docs/data gets the result for all 30 cards, which the rule reads. It also gets dev and held-out
separately.

**A fix is needed before the comparison can read samples.** `compare_card_span_reports.py` builds
each arm as `{path.name: report}` (line 252). Its detail lookup also finds a report's detail by the
report's stem, taking the first folder that holds one (line 126). Three recordings of one
configuration get the same file name, so today the arm would silently keep one sample, and every
sample would read the same detail. t15 tested several samples only with invented reports of
different names. The proposed fix:

* the harness names a sample's report `<name>__sample-<N>`;
* the comparison refuses an arm that holds two reports of one name.

Both are tested red first, and both are in `scripts/` (question 4).

**What the guidance arm records.** Each card's report row needs the type it was cut for. A new report
key breaks the whole-dict pins and the replays of committed baselines (t15's Deviation 3). So the
type is not written into the report: the version (1.4.0) says the arm is guided, and the types come
from `card_types.json` at the commit that recorded it.

## Cost and schedule

The cost is from t16's recording of 1.2.0 at high, which cost **$1.7506 for all 30 cards**: dev
$1.1075 and held-out $0.6431, select and markup together.

* **The block adds** at most about 190 input tokens to a select call (133 words for uniqueness, the
  longest). At $0.002 per 1,000 input tokens, that is under $0.0004 a call, or **about $0.01 per
  30-card sample**. A guidance sample is therefore about $1.762 ($1.7506 plus $0.0114).
* **Option A, the recommended one** (3 fresh baseline samples): 3 × $1.762 + 3 × $1.7506 =
  **$10.54**.
* **Option B** (t16's recording as baseline sample 1, plus 2 fresh): 3 × $1.762 + 2 × $1.7506 =
  **$8.79**.
* **Longer cuts cost more at markup.** Allowing 20% more for that, A could reach about $12.6.
* **The cap:** each recording is capped at `--max-cost 3`.

**Schedule.** Dev refuses a call past $10 in a day, so the recordings run as **one pair a day over
three days**: one guidance sample and one baseline sample, about $3.51 (at most about $4.20). Each
day alternates which arm goes first, so both arms see the same model on the same day. No recording
runs on a Wednesday.

**Time.** t16's dev recordings took 8 to 20 minutes and held-out about half that, so a 30-card
recording takes about 15 to 30 minutes, and a pair 30 to 60 minutes. t13 is recording card.markup on
dev beside this task, against the same $10 a day (question 3).

## What happens after the approvals

These steps follow the coach's approval and the PM's rulings, in order. Each step's tests fail first.

1. **card.select 1.4.0**, written as 1.2.0 plus the approved block, and locked with
   `scripts/lock_prompts.py`. A test pins that its text, with no type, renders exactly as 1.2.0 does.
2. **A `CardType` of the six ids in `debate_core.evidence`.** `CardSelector.select` takes an
   optional type, and sends `card_type` only to a version whose template reads it.
3. **The harness** passes the coach's type for a guided version, names samples (question 4), and the
   comparison refuses an arm with two reports of one name.
4. **The operator's recordings**, one block per day, three days, each with t16's guards: not on a
   Wednesday, no `DEBATE_` override in the shell, the dev Bedrock session present, and the $3 cap.
5. **The session's replays and comparison**, then the paired result in docs/data, and the rule.
6. **Only on a go: the wiring.** The type comes from:
   * `--need`'s taxonomy need in the da/advantage family, whose needs are exactly uniqueness, link,
     internal-link, impact and answers;
   * `--argument`'s family, where `k` is kritik;
   * an optional `--type` on `cut`;
   * today's prompt when no type is known (question 7).

   Framework, theory and cp needs name no card type, so they take the fallback. The setting that
   names the guided version on dev joins t16's `models.card_select_version` pattern, and prod
   refuses it.

v1-e09-t13 is changing `container.py` beside this task. The wiring step expects to sync with it there,
and stays out of the markup prompts.

## Questions for the PM

The coach (as the operator) approves the guidance text; the PM rules on the rest. Paste-ready:

```text
v1-e09-t17 questions (session report, Questions for the PM). Nothing is built until these come back.

For the coach: the guidance text (ac1's approval)
  The six paragraphs are in the report under "The six paragraphs, for the coach to correct".
  For each: approve, or give the correction. Three points the session is least sure of:
  C1. Uniqueness: do you start at the article's opening (the lede) even when a later paragraph states
      the claim more plainly? The draft says yes, from the research and dev card pf-027.
  C2. Answers: do you include where the author sets up the view they refute? The draft says "when
      they do"; the dev cards show no single pattern, so this is a guess.
  C3. Kritik: is the paragraph right? No golden card is a kritik card, so nothing will test it (Q5).

Q1. What counts as "overall selection F1 improves" (the go rule)?
  A: as the spec reads: the mean difference over all 30 cards, each card the mean of its 3 samples,
     is above 0, and no type's mean is worse by more than 0.05.
  B (recommended): A, plus underline F1 over all 30 not resolved worse (its interval not wholly
     below 0).
  C: t16's rule: improves with its interval above 0; when the interval spans 0, the PM rules if no
     type is worse by more than 0.05.
  Why B: this decides whether to build the wiring, not a promotion, which the gate still decides
  later. At 30 cards a real gain of a few hundredths may not resolve, so C could stop a block that
  helps. Underlining matters to the coach second, so a selection gain that costs underline should
  not go.

Q2. Baseline samples: where do 1.2.0 at high's 3 samples come from?
  A (recommended): 3 fresh recordings, one on each recording day beside a guidance sample. About
     $10.54 in all, $3.51 a day.
  B: t16's 1.2.0-high recording as sample 1, plus 2 fresh. About $8.79, but sample 1 is from other
     days (t16's dev and held-out were recorded on different days) than every guidance sample.
  Why A: pairing by day keeps day-to-day drift out of the difference, for $1.75.

Q3. Sharing dev's $10 a day with v1-e09-t13's markup recordings.
  A (recommended): t17 records one pair a day (about $3.51, at most about $4.20). On a day t13 also
     records, the operator runs t17's block only when t13's planned spend plus $4.20 stays under $10.
  B: t17 and t13 never record on the same day.
  Why A: it is the fastest, and a day's total stays under the cap with margin. Each block also
  stops at its own $3 cap.

Q4. Scope: the sample fix is in scripts/, outside the spec's packages.
    scripts/run_card_span_eval.py has to name a sample's report <name>__sample-<N>, and
    scripts/compare_card_span_reports.py has to refuse an arm that holds two reports of one name.
    Today it keys an arm by file name (line 252), so three samples would silently count as one.
  A (recommended): add both scripts to constraints.packages, as t16's Q1 ruling did for the harness.
  B: keep the scripts unchanged; each sample's reports are copied under distinct names by hand
     before comparing.
  Why A: B relies on hand steps to keep a silent collapse from happening, and the collapse would
  give an experiment with 1 sample that reads like 3.

Q5. Kritik: no golden card, so the oracle cannot test its paragraph.
  A (recommended): 1.4.0 carries the five tested paragraphs, and a kritik type renders no block (the
     fallback) until labelled kritik cards exist.
  B: ship the kritik paragraph untested, used only when --argument's family is k.
  Why A: nothing measured says it helps, and the go rule cannot see it.

Q6. argument_role when the type is given.
  A (recommended): the paragraph tells the model the role for uniqueness, link, internal-link and
     impact. For answers and kritik the model names the link the answer or criticism is aimed at.
  B: leave 1.2.0's role instructions alone, and the model still guesses its role.
  Why A: the spec forbids the model guessing the type it is cut for. A guessed role beside a given
  type can only disagree with it. The t15 role-agreement figure becomes trivial for the guided arm;
  the session will say so in docs/data.

Q7. Only on a go: what "today's prompt when no type is known" means in the wiring.
  A (recommended): call the version cut already uses (dev's models.card_select_version, 1.2.0;
     otherwise the promoted 1.1.0) unchanged. A cut with no type sends exactly today's request and
     replays today's cassettes.
  B: call 1.4.0 with card_type null. The rendered text equals 1.2.0's, but the version and key are
     new, so every no-type cut needs new cassettes.
  Why A: a no-type cut stays byte-identical to today, and prod is untouched either way.

Also for the PM: the spec cites the research's uniqueness F1 as .19 on both models. Under the coach's
confirmed types the committed reports give 0.266 to 0.591, and link (0.441) is 1.2.0-high's weakest
type. If section 5 of the research is pasted into the session, the uniqueness paragraph can be
checked against it before the coach reads it.
```

## Checks before the report

The branch changes this report and the spec's phase (from the task's start commit). No code has
changed.

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, at `81dfe2c`, run to the end | `2382 passed in 235.35s`; `Affected set: 49 test files, pytest exited 0 after 243 s.`; `Slow tests: none of the selected files holds one this run takes.` (5 min 22 s in all, at load about 23) |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 777 shell code blocks in 298 Markdown files (1 session reports changed since origin/dev)` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4232 relative links and anchors in 766 Markdown files` |

ruff, pyright and lint-imports are not run: no Python file changed.

## Files changed

* **`docs/session-reports/v1-e09-t17-card-type-guidance-oracle-experiment.md`**: this proposal.
* **The task spec**: its Goal phase, set to `InProgress` by the task's start commit.

No prompt, code, config, fixture or test changed.

## Deviations from the spec

None so far. Question 4 asks for a scope amendment (`scripts/`) before the build.

## Decisions and assumptions

* **The research file is not in the repository.** The proposal uses the spec's summary of its
  section 5, and t15's labels and the committed reports for every figure.
* **The draft rests on dev-card figures.** Held-out rows were printed by the same read, but no
  sentence of the draft rests on them, as 1.3.0's figures came from dev alone.
* **1.4.0 is 1.2.0 plus the block, with nothing else changed**, so the experiment measures the block
  alone. 1.3.0 is not the base: dev cuts with 1.2.0 at high by the PM's ruling of 2026-12-15.
* **Markup is untouched.** The guidance is about selection, and the markup block follows t13.

## Operator follow-ups

None yet. The recording blocks are written after the coach's approval and the PM's rulings, one per
day for three days.

## Follow-up work

* **`compare_card_span_reports.py` collapses same-named reports in an arm** without a word (line 252),
  and finds every same-named report's detail in the first folder that holds one (line 126). This task
  fixes it if question 4 is ruled A. Otherwise it belongs to E41.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
