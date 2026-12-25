# Session report: v1-e09-t34-a-typed-select-version-can-be-promoted

| | |
|---|---|
| Task | `v1-e09-t34-a-typed-select-version-can-be-promoted` — A typed card.select version can be promoted to prod beside the untyped one |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t34-a-typed-select-version-can-be-promoted.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t34-a-typed-select-version-can-be-promoted.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t34-a-typed-select-version-can-be-promoted` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal, waiting for the PM's ruling.** No code, ADR, runbook, prompt or setting has changed, and no model
was called.

* **A typed pin alone does not make web cutting safe to turn on.** Most routes to a card give no type, and those cuts
  stay on the untyped pin, `card.select` 1.1.0.
* **"Newer than 1.1.0" is not enough either.** On prod's model, Sonnet 4.6, 1.2.0 still cut 8 of 20 cards as several
  passages, and 4 of them grew by more than 3,000 characters when joined. 1.1.0 had 9 and 5 on the same 20 cards.
* **What stopped it in 1.4.0 is one rule,** "cut the card as one continuous passage". 1.4.0 shows that rule only when
  the card has one of five types. With no type it reads exactly as 1.2.0.
* **The shortest safe path is a small new untyped version,** 1.1.0 plus that rule, on prod's present model. It needs
  neither this task nor `v1-e09-t35`. It still needs prod's baseline moved to golden set version 2 first.

The Goal stays `InProgress`: ac2 to ac5 wait for the ruling.

## Proposal

### Questions for the PM

| # | Question | Recommendation |
|---|---|---|
| 1 | How does the manifest record a typed pin? | **Two new optional keys,** `typed_prompts` and `golden_evaluation.typed_report`. `MANIFEST_FORMAT` stays 1 |
| 2 | What ties prod to the pin, and does prod still refuse the setting? | **A second constant, `CARD_SELECT_TYPED_VERSION`, `None` today,** held to the pin by a test. Prod and the cut worker keep refusing the setting |
| 3 | Which evidence does a typed pin need? | **Its own report, passing every one of main's thresholds.** A first typed pin is compared with main's untyped report |
| 4 | What does the gate's summary show? | **Both pins, and a separate verdict and table for each** |
| 5 | Which commands cut typed, and how does the page know? | **`cut --type` and `search --auto-cut`, for the five guided types.** The page asks one function in `debate_core` |
| 6 | Where does a kritik cut go? | **To the untyped pin.** Today it goes to the typed version, and no golden card measures that |
| 7 | How does web cutting get off 1.1.0? | **A new task: `card.select` 1.1.1, which is 1.1.0 plus the one-passage rule** |
| 8 | May this task also change `debate_workers`? | **Yes, for two lines of wiring and their tests.** It is not in the spec's packages |

### 1. The manifest

```yaml
  complex_reasoning:
    prompts:
      card.select: 1.1.0
    typed_prompts:
      card.select: 1.4.0
    golden_evaluation:
      report: tests/evals/baselines/card_spans/<untyped report>.json
      typed_report: tests/evals/baselines/card_spans/<typed report>.json
```

* **The format number stays 1.** Both keys are optional, and a file without them means what it means today. `v1-e09-t30`
  added `prompt_routes` the same way. An older checkout refuses the unknown key instead of ignoring it.
* **The manifest and the gate refuse a typed pin** that is not released, reads no card type (before 1.4.0), belongs to a
  prompt the class does not pin, or has no `typed_report`. A `typed_report` without a pin is refused too.

### 2. The constant and the setting

* `CARD_SELECT_TYPED_VERSION` sits beside `CARD_SELECT_VERSION` in `card_selection.py`. A test refuses the pin or the
  constant changed alone, as one does for every other prompt.
* **The setting stays dev's trial.** Dev uses `models.card_select_typed_version` when it is set and the constant
  otherwise. Prod's settings and `config/cut_worker.toml` go on refusing it.
* **How I read ac3:** a cut follows the constant, not the YAML file, as every call site does today. The test therefore
  sets the constant and the fixture manifest together.

### 3. The evidence

Each report is judged alone. Nothing is averaged, and the untyped rules do not change.

| What the promotion changes | Typed report | Untyped report |
|---|---|---|
| Adds the first typed pin | Compared with main's **untyped** report | Unchanged, not compared |
| Typed version only | Compared with main's typed report | Unchanged, not compared |
| Untyped version only | Must still match, not compared | Compared with main's, as today |
| `card.markup`, the repair prompt or a route | New report, compared | New report, compared |
| Removes the typed pin | None needed; the summary says so | Unchanged |
| A new golden set version | Both baselines move together, in a baseline-only promotion | The same |

* **Why main's untyped report is the first baseline:** it measures what a typed cut gets in prod today, on the same 30
  cards.
* **The cost to know about:** once a typed pin exists, every markup or model change needs two recordings, about $4
  instead of $2.
* **One hole to close, which tightens the gate.** The harness always gives 1.4.0 the cards' types. If somebody pinned
  1.4.0 as the *untyped* version, the gate would accept a report made with types, though untyped cuts would run without
  them. I propose that the gate refuse an untyped pin on a version that reads types, unless its report says that no
  types were given. The harness gets an option for such a run, and the report a field.
* **Refusals are a real risk for 1.4.0.** Prod's baseline refused no card, so one refusal fails the gate. Of the nine
  committed 1.4.0 reports on all 30 cards, five refused one or two.

**What golden set version 2 means for a first typed pin.** Main's baseline is on version 1, and the gate never compares
two versions. So:

1. Prod's 1.1.0 is recorded on version 2 and promoted by itself, with the PM's new floors.
2. **The typed pin must not reach dev before that promotion is on main.** A baseline-only promotion fails if it carries
   any card change, and I would count a typed pin as one.
3. Only then can a second promotion carry the typed pin, with a version 2 report on prod's routes.
4. **`v1-e09-t39` would make a version 3.** It should finish before the first recording or wait until the last of these
   promotions is on main. Otherwise the reports are recorded again.

### 4. The summary

* The first line names both pins, for example `card.select 1.1.0, typed 1.4.0; main promotes 1.1.0, no typed version`.
* Then two headed parts, **Cuts with no type** and **Cuts with a type**. Each gives its report, its baseline, pass or
  fail, today's table and its own list of other matching reports. An unchanged part is one line.
* For a first typed pin, a sentence says that its baseline is main's untyped report.
* A line says that no kritik card is measured, so kritik cuts use the untyped version.
* With no typed pin at the head or on main, the summary is what it is today.

### 5. Which cuts are typed

| Route to a card | Typed in prod, once a pin exists |
|---|---|
| `cut --type` with uniqueness, link, internal-link, impact or answers | Yes |
| `search --auto-cut` with a `--need` of one of those names | Yes |
| A web cut whose student chose one of those types | Yes |
| `cut` with no `--type`, `find`, `daily --auto-cut`, a web cut with no type | No |
| Kritik, by `--type` or by its argument | No (question 6) |

* **The page.** One function in `debate_core` returns the types on offer: the five when the constant is set, none
  otherwise. `v1-e42-t04` passes it to `CutJobService`, which already takes the types and refuses any other, and shows
  the picker when the list is not empty.
* **The worker** passes the same list to its pipeline and the constant to its selector. Those are the two lines of
  question 8. The job record already carries a type.
* **Deploy the worker before the tub.** An older worker refuses a typed job before any model call, so nothing is spent,
  but the student sees a failure.
* **Kritik.** 1.4.0 has no kritik guidance and shows the model 1.2.0's text for it. In prod that would move kritik cuts
  from 1.1.0 to unmeasured wording. In dev nothing changes but the version recorded with the card. One existing selector
  test changes its kritik case; it is not a gate test.

### Getting a newer version to the cut worker

The worker uses the promoted versions in dev and in prod ([ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md) (7)).
Dev's own 1.2.0 and 1.4.0 are settings, and the worker refuses them.

| | Dev worker | Prod worker |
|---|---|---|
| **Untyped** | The pin and `CARD_SELECT_VERSION` change in one pull request into dev. Then the image is built from dev and deployed | The same commit passes the gate into main. Then the image is built from a main worktree and deployed |
| **Typed** | The same, with the typed pin and its constant, then the tub | The same, then the tub |

No gate runs on a pull request into dev. The dev worker can therefore run a pin the gate has not yet passed, so its
report should be read before that merge.

**What the saved answers show,** from `v1-e09-t43`'s counts (its branch, not on dev yet):

| `card.select` | Model | Cards | Cut as several passages | Grew by over 3,000 characters |
|---|---|---|---|---|
| 1.1.0 | Sonnet 4.6, prod's | 30 | 16 | 8 |
| 1.1.0 | Sonnet 4.6 | 20 (dev split) | 9 | 5 |
| 1.2.0 | Sonnet 4.6 | the same 20 | 8 | 4 |
| 1.2.0 | Sonnet 5.6, high | the same 20 | 14 | 7 |
| 1.4.0 with types | Sonnet 5.5 and 5.6 | all 12 reports | 0 | 0 |
| 1.4.0 | Sonnet 4.6 | never measured | | |

1.2.0 was also worse than 1.1.0 on Sonnet 4.6: selection F1 0.458 against 0.515 on those 20 cards, with 2 refusals
against none. That run used `card.markup` 1.2.0 as well, so the refusals may be the markup's.

**The shortest safe path (question 7):**

1. The v1.1.0 promotion finishes. `v1-e09-t26` and then `v1-e09-t43` merge.
2. A new task releases `card.select` 1.1.1 on dev **without pinning it**: 1.1.0's text plus the one-passage rule. Its
   number is below 1.4.0, so the code sends it no type and today's harness measures it as it is.
3. The operator records two things on Sonnet 4.6, with `v1-e09-t43` in the checkout, since joining changes what the
   markup is asked:
   * 1.1.0 on version 2, the new baseline: about $2;
   * 1.1.1 on the dev split, about $1, and if no card there has several passages, once on held-out, about $1.
4. A baseline-only promotion carries the baseline and the floors. It needs the coach's `coach-approved` label, because
   the floors would travel with new files under `prompts/card/`: 1.1.1's and `v1-e09-t26`'s.
5. **Only once that is on main,** 1.1.1 is pinned on dev, and the dev worker is deployed. **Web cutting in dev can then be turned on.**
6. The next promotion passes the gate, and the prod worker is deployed from main. **Then prod's can.**

* **What could go wrong:** nobody has measured the rule on Sonnet 4.6. Step 3's dev split answers that for about $1.
* **If 1.1.1 still cuts several passages or fails the gate,** the fallback is a limit in the worker: a cut whose join
  adds more than a set number of characters fails with a plain message. That costs the student a cut.
* **It also helps the coach's CLI in prod:** `find`, `daily --auto-cut` and an untyped `cut` use the same pin.
* **A typed-only path is possible and longer.** It needs this task, a recording of 1.4.0 on Sonnet 4.6, and a page where
  the type is *required*, which reverses `v1-e42-t04`'s optional type. A student with a kritik could not cut.

### What depends on `v1-e09-t35`

Questions 1, 2, 4, 5 and 6 do not. Neither does the path above, which stays on prod's present provider and model.

* **Which reports can serve a typed pin.** All nine 1.4.0 reports on 30 cards ran on Sonnet 5.5 through the Claude API.
  * Prod stays on Sonnet 4.6, or moves to Sonnet 5.5 on Bedrock: a new recording, about $2.
  * Prod uses the Claude API or Claude Platform on AWS: the model matches, so the three with `card.markup` 2.0.0 on
    version 2 could serve, if prod also promotes that markup.
* **One route for both versions.** A route belongs to a prompt, so typed and untyped `card.select` always share a model.
* **One set of pins or two.** If the CLI and the web end up on different models, the web needs its own pins, both kinds,
  and its own constants. I would build one set now and leave the second to `v1-e09-t35`'s build task.
* **Its question 6 should change if question 7 here is accepted.** It would measure `card.markup` 2.0.0 with 1.1.0. With
  1.1.1 coming, measure it with 1.1.1, or that recording is out of date when it is made.
* **Shared documents.** That task proposes a new ADR and a pointer from ADR-0021 (7). This one would rewrite (7) 3 and 4
  and add a runbook section. I edit neither before the ruling.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-typed-select-version-can-be-promoted` | Proposed; waiting for the ruling | Nothing is built |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal answers the five questions with a recommendation each, and the PM rules before any code | NOT RUN | The [proposal](#proposal) is written; the ruling is the PM's |
| ac2: the manifest, its consistency check and the gate accept a typed pin with the ruled evidence and refuse one without | NOT RUN | Follows the ruling |
| ac3: a prod cut of a known type uses the typed pin, and prod is unchanged with the committed manifest | NOT RUN | Follows the ruling. The gate for this branch against `origin/main` (`8803d27`) passes today: `uv run scripts/compare_evals.py gate` → exit 0, "Card selection's promoted state is unchanged" |
| ac4: the docstring in `tests/scripts/test_compare_evals.py` | NOT RUN | Follows the ruling |
| ac5: ADR-0021 (7) and the runbook | NOT RUN | Follows the ruling |

## Files changed

* This report. The task's spec changed only in its phase, set to `InProgress` when the task started.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None yet. Question 8 asks for a package the spec does not list.

## Decisions and assumptions

* **Read, not run:** the counts of several passages are `v1-e09-t43`'s, and `v1-e09-t35`'s options are its proposal's. I
  read both on their branches on 2026-12-24. Scores, refusals and costs are from the committed reports.
* **Costs are estimates** from the 1.1.0 report on Sonnet 4.6: $2.04 for 30 cards and $0.99 for the dev split. Joined
  cuts are longer, so new recordings may cost somewhat more.

## Operator follow-ups

None. Every recording above waits for the ruling.

## Follow-up work

* **`card.select` 1.1.1,** if question 7 is accepted: a new E09 task for the PM to file.
* **`docs/runbooks/prompt-promotion.md` should say** that the version 2 baseline is recorded from a checkout with
  `v1-e09-t43`. I would add it with ac5.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
