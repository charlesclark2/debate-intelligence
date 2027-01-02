# Session report: v1-e43-t09-a-find-says-which-card-type-it-wants

| | |
|---|---|
| Task | `v1-e43-t09-a-find-says-which-card-type-it-wants` — A find tells the cutter which type of card the sentence wants |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t09-a-find-says-which-card-type-it-wants.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t09-a-find-says-which-card-type-it-wants.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t09-a-find-says-which-card-type-it-wants` |
| Session status | COMPLETE, closed as a recorded miss: the rule's type was the coach's in 8 of 20 sentences, so `find` stays untyped <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The count was made on 2027-01-02, and neither way passed.** The rule's type was the coach's in 8 of 20 sentences, and 10
of the 17 types it would have told the cutter were wrong. So `find` stays as it is, and step 3 is not built.
[The count's result](#the-counts-result-2027-01-02) has the figures. The rest of this summary is step 1 as it was handed
over, before the count.

**Step 1 is built: the shared rule, and a command that counts how often it matches the coach.** `find` still cuts as it
did. No prompt, pin or setting changed. **The count has not been run on the coach's sentences,** and I didn't open their
folder.

- **The rule:** `find_card_type` and `search_card_type` now share one function, so what is counted is what would be built.
- **The count:** `scripts/find_test_set.py count-card-types`. It follows [the PM's rulings](#the-pms-rulings-of-2026-12-31)
  and prints counts alone.
- **The spec:** ac3 holds both ways to pass, and the packages are wider.

**What happens next:** the PM reviews this, and the operator runs [the count](#the-count-for-the-operator). If a way
passes, step 3 connects the type to `find`. If neither does, `find` stays as it is.

**For the PM to know:**
- **zsh would save the `--group` numbers in its history file.** The operator's blocks turn the history off around the
  count.
- **Run the count before this worktree is removed** and before v1-e43-t18 changes the needs. The block stops otherwise.
- **The count can be made now.** v1-e43-t01's report says that all 20 sentences have a saved search and a card type.

## The PM's rulings of 2026-12-31

The PM accepted the proposal with two changes, before any count. These are the rulings:

1. **One shared rule** under `search_card_type` and a new `find_card_type(taxonomy, argument, need)`, which gives none
   when either is missing.
2. **The nine rows of [part 5](#5-the-count)** decide right, wrong and missing.
3. **All the sentences that have a saved search and a card type from the coach** are counted, by event and never by part.
4. **One bar over both events:** 85%, rounded up, 17 of 20. LD and Policy are shown beside it.
5. **A second way to pass:** at least 12 sentences told a type, and at most 1 of those wrong. For fewer than 20 sentences
   the 12 is 60% rounded up, and the 1 stays. Nothing else passes, and no single type is kept on its own.
6. **Prod:** once a typed version is pinned, `find` in prod uses the types with no switch. That promotion's report says so
   in a line.
7. **Changed:** a need with no type is not said to be "not a card type", because solvency is a kind of card to a debater.
   In step 3 it gets the same sentence as an unguided type: `Card type: none used. This looks like a solvency card, and the
   cutter has no instructions for those yet.` The report's key still tells the two apart.
8. **Two steps,** and the packages gain `scripts`, `tests/evals`, `tests/scripts` and `tests/smoke`.
9. **Kritiks and counterplans on LD** wait for the count.

**For the command, the PM also ruled:**
- It prints the table, how many sentences were told a type, how many of those were wrong, which way passed, and the types
  that didn't match, with no split by event in that last line.
- It prints no sentence, number, title or link. It asks no model or source, and writes nothing in the private folder.
- `--group` counts some sentences on their own. Their numbers are never printed, logged or kept.
- It prints the grades' version and digest, and the taxonomy's version.
- It stops in part 5's three cases, and says how many sentences are affected and not which.

## The count, for the operator

**The PM gives the operator the real numbers for `--group` privately.** They never go into a chat, a file or this report.
The `1 2 3` below are made up.

Paste these three blocks one at a time, in the same Terminal window. The first turns off zsh's history, so that the
numbers are not saved:

```bash
fc -p
```

Put the real numbers in the place of `1 2 3`, then run:

```bash
if ! cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t09-a-find-says-which-card-type-it-wants; then echo "STOP: the worktree is not there; nothing was counted"
elif ! git diff --quiet 8eb13b7e40 -- scripts/find_test_set.py tests/evals/find_set/card_types.py packages/debate_core/src/debate_core/application/card_type_choice.py config/argument_taxonomy.yaml; then echo "STOP: the count is not the one the PM read; nothing was counted"
else .venv/bin/python scripts/find_test_set.py count-card-types --read-at 8eb13b7e40 --group 1 2 3
fi
```

Then turn the history on again:

```bash
fc -P
```

- **Time and cost:** seconds, $0. It is safe to run again, and a stop leaves nothing behind.
- **Success:** the last line starts with `Not right:`. The line that says which way passed is above it.
- **A stop** starts with `STOP` and counts nothing.
- **Send back everything it prints.** It holds counts only.
- **Without `--group`,** the same count prints without the group's line.
- **Rehearsed** in zsh as written, on an invented folder of 20 sentences: it counted, and with another commit's name it
  stopped. I also checked that a line typed between `fc -p` and `fc -P` is not in the history file.

**What it prints,** on an invented set of 15 sentences (from the test):

```text
Card types, 15 sentences
Grades version 1, digest <64 characters>
Taxonomy 1.8.0

          right  wrong  missing   of
LD            7      1        2   10
Policy        5      0        0    5
All          12      1        2   15

Told a type: 3 sentences, 1 of them wrong
The first way needs 13 right: not passed
The second way needs 9 told a type and at most 1 of them wrong: not passed
NEITHER WAY PASSED
The group, 5 sentences: told a type 3 (impact 1, link 2), told none 2
Not right: the coach impact, the rule none (2); the coach link, the rule impact (1)
```

**When it stops and counts nothing:**
- a sentence has no saved search that can be read, or no card type from the coach;
- a saved argument or need is not in today's taxonomy;
- the rule, the taxonomy, the script or the count differs from the commit the PM has read.

**The coach recorded the solvency sentences as "None of these".** So a type read for one of them counts as wrong, and no
type counts as right.

## The count's result, 2027-01-02

Added by the PM. The operator ran the command once, on all 20 sentences, at the commit the PM had read (`8eb13b7e40`).
Grades version 1, taxonomy 1.8.0.

| | Right | Wrong | Missing | Of |
|---|---|---|---|---|
| LD | 6 | 3 | 1 | 10 |
| Policy | 2 | 7 | 1 | 10 |
| **All** | 8 | 10 | 2 | 20 |

- **Told a type:** 17 sentences, 10 of them wrong.
- **The first way** needs 17 right, and 8 were. **The second** needs at most 1 wrong, and 10 were. **Neither passed.**
- **The sentences that were not right:**

| The coach | The rule | Sentences |
|---|---|---|
| answers | uniqueness | 3 |
| answers | impact | 2 |
| answers | none | 1 |
| internal link | uniqueness | 1 |
| internal link | none | 1 |
| link | impact | 1 |
| link | internal link | 1 |
| none of these | internal link | 1 |
| none of these | link | 1 |

**What it shows:**
- **No answer was read as an answer.** The coach called 6 of the 20 sentences answers, and the rule got none of them. Every
  family the model is offered has that need, so the list isn't what is missing. A likely cause, not tested: a sentence
  alone doesn't say which side the debater is on, and the same words can be one side's uniqueness and the other's answer.
- **Solvency:** 3 of the 20 are solvency, recorded as "None of these". The rule called one a link and one an internal link,
  and gave the third no type. That is v1-e43-t18's.
- **The coach called no sentence uniqueness or impact.** So all 4 uniqueness readings and all 3 impact readings were wrong,
  and this set can't say how well either is read when it is right.
- **Kritiks on LD:** the coach named none in this set, so ruling 9 files no task.
- **Twenty sentences are few,** but the miss is not close.

## The proposal

**This part is kept as the PM accepted it.** Where it differs from [the rulings](#the-pms-rulings-of-2026-12-31), such as
the words for a need with no type, the rulings hold.

### 1. From a reading to a type

**`find` can't call `search_card_type` as it is.** That function takes a search's expansion, which must have an
argument, a need and at least one expanded query. A find's reading may have no argument or need, and it is another
kind of object. The function only uses the argument and the need, so I propose:

- **`find_card_type(taxonomy, argument, need)`** in `card_type_choice.py`. It gives no type when either is missing.
- **One shared rule under both functions.** A kritik argument gives kritik. Otherwise a need named after a card type
  gives that type. Otherwise there is none.
- **The count uses the same function,** so what is counted is what would be built.

**Every family and need the model is offered** (taxonomy 1.8.0, read by running today's function on each pair):

| Family | Arguments offered, Policy | Arguments offered, LD | Need → type |
|---|---|---|---|
| Disadvantages and advantages | 9 | 12 | uniqueness, link, internal link, impact and answers → each its own type |
| Framing | 2 | 4 | answers → answers; framework good → **none** |
| Theory | 0 | 1 | answers → answers; interpretation, standards, voters → **none** |
| Counterplans | 5 | **0** | answers → answers; solvency, net benefit, competition → **none** |
| Kritiks | 10 | **0** | link, impact, alternative, framework, answers → all kritik |
| **In all** | 26 | 17 | |

Both LD topics are offered the same 17.

**Where a debater would expect a type and gets none, or gets one that isn't used:**

| A made-up sentence | What a debater expects | What the rule gives |
|---|---|---|
| "State governments can run the program as well as Congress can" | link, or no type | Counterplan solvency: none |
| "Acting through the states avoids the backlash in Congress" | link or impact | Counterplan net benefit: none |
| "The plan would close the gap in rural clinics" | link | The advantages have no solvency need. The model must pick link or name nothing |
| "The plan's language treats patients as costs" (Policy) | link or kritik | Kritik. Version 1.4.0 has no text for kritik, so the cut is untyped |
| "Markets have lifted more people out of poverty than any rival" (Policy, answering a kritik) | answers | Kritik, so untyped again |
| Any kritik or counterplan on LD | kritik, or a type | No such argument is offered. The model names nothing, or a wrong argument |
| An argument the taxonomy doesn't list for the topic | its type | None |

The LD gap can only give a missing type if the model names nothing. If it names a near argument instead, the type may
be wrong. Closing the gap changes what the model is asked, so it is not part of this task
([question 9](#questions-for-the-pm)).

### 2. What the model is told

`find` builds what a cut is for in one place, `find.py:187`. Only one field is added:

| | Today | Proposed |
|---|---|---|
| Argument | none | none |
| Need | the coach's sentence | the same |
| Block heading | the coach's sentence | the same |
| Card type | not set | the rule's type, or none |

- **The research need can't change.** It is built from the argument and the need alone (`card_types.py:130`).
- **The prompt gains one block and nothing else.** I rendered 1.2.0 and 1.4.0 for a made-up sentence. The system text
  is the same. For each of the five guided types, the user text is the same once the "Card type" block is removed.
  With no type, or with kritik, 1.4.0 renders exactly as 1.2.0.
- **Reading, searching and marking up don't see the type.** Only card.select gets it.
- **Cost:** in v1-e09-t17's recordings a typed card cost about half a cent more ($5.41 against $4.94 for 90 cards).

**What a right type is worth.** The gain of 0.068 in selection F1 had an interval of −0.015 to +0.145, and the ten
held-out cards showed none (−0.029). Those types were the coach's own. **Nobody has measured a wrong type.** The model
does follow the type it is told: it named the same role on 63 of 63 cards. So a wrong type is likely to steer a cut.

### 3. When there is no type

Each case is cut untyped, as today. The last column is the line that decides it.

| Case | What happens | Decided at |
|---|---|---|
| The reading fell open | It carries no argument and no need | `claim_reading.py:282` |
| It names no argument | Both stay empty. The model can't name only one of them | `claim_reading.py:253` |
| Its need has no type | The need isn't among the five named after a type | `card_type_choice.py:56` |
| The version in use doesn't guide the type | The untyped version selects, and no type is sent | `card_selection.py:683` |

For the first two, `find_card_type` needs one new line that returns no type. The last two exist and don't change.

### 4. Prod and the web

**Which version of card.select a cut gets today, and would get:**

| Cut | Dev | Prod |
|---|---|---|
| `find` today | 1.2.0, no type | 1.1.0, no type |
| `find` with a guided type | **1.4.0, with the type** | 1.1.0, no type |
| `find` with kritik or no type | 1.2.0, no type | 1.1.0, no type |
| A web cut, whatever the sentence | 1.1.0, no type | 1.1.0, no type |

**Why prod stays the same:**
1. `config/promoted.yaml` pins no typed version, so `CARD_SELECT_TYPED_VERSION` is `None` (`card_selection.py:134`).
   A test ties the two together.
2. Prod's settings refuse dev's `card_select_typed_version` (`settings.py:2136`).
3. With no typed version, no type counts as guided (`card_selection.py:385`), so 1.1.0 selects.
4. 1.1.0 doesn't read a type, so none is put in the request (`card_selection.py:432`).

**Why web cuts stay the same:**
1. The web's worker builds its own need, with the type the student named on the page (`runner.py:402`). It doesn't
   call `find` or the rule, and it doesn't read a type from the sentence.
2. It uses the promoted typed version only (`debate_workers/container.py:353`), which is `None`. Its settings refuse
   dev's (`worker_settings.py:57`).
3. Once a typed version is promoted, the page makes the student choose a type (`service.py:613`).

**What a later promotion would do.** On the day a typed version is pinned, `find` in prod would start to use the types
it reads, with no further step. That fits the spec. But the gate measures with the coach's types, not with types read
from a sentence. Prod reads sentences with the same model and prompt as dev, so this count would hold for prod too
([question 6](#questions-for-the-pm)).

### 5. The count

**What is compared.** For each sentence, the type the coach named on the grading page, and the type `find_card_type`
gives for the argument and need in the saved search. No model is called.

| The coach says | The rule gives | Counted as |
|---|---|---|
| One of the five guided types | the same type | right |
| One of the five guided types | another guided type | **wrong** |
| One of the five guided types | none, or kritik | **missing**: the cut is untyped, as today |
| Kritik | kritik | right |
| Kritik | a guided type | **wrong** |
| Kritik | none | **missing** |
| None of these | none | right |
| None of these | a guided type | **wrong** |
| None of these | kritik | **missing**: no match by name, and the cut is untyped |

So "wrong" means that the cutter is told something the coach didn't say. "Missing" means no match, with the cut as it
is today.

**Which sentences.** All 20, 10 LD and 10 Policy, with the held-out ones and those with nothing good to find. The rule
is fixed before the count, so nothing is tuned on them. The count prints LD, Policy and all, and not the two parts.

**The bar is 17 right of 20,** over both events together. An event alone has no bar, because one sentence there is 10
points. For another number of sentences, the bar is 85% rounded up:

| Sentences counted | 20 | 19 | 18 | 17 | 16 | 15 |
|---|---|---|---|---|---|---|
| Right needed | 17 | 17 | 16 | 15 | 14 | 13 |
| A rule that is right 75% of the time passes | **22%** | 11% | 14% | 16% | 20% | 24% |

**What 20 sentences can tell** (binomial, with the sentences independent of each other):

| The rule is really right | 65% | 70% | 75% | 80% | 85% | 90% | 95% |
|---|---|---|---|---|---|---|---|
| It passes 17 of 20 | 4% | 11% | **22%** | 41% | 65% | 87% | 98% |

So a pass is fair evidence against a rule at 65%, and weak evidence against one at 75%. A rule that is right exactly
85% of the time still fails 1 time in 3.

**What the command prints,** with made-up figures:

```text
Card types, 20 sentences, grades version 1
          right  wrong  missing  of
LD            8      0        2  10
Policy        9      1        0  10
All          17      1        2  20
Needed: 17 right. Told a type: 15 sentences, 1 of them wrong.
Not right: the coach link, the rule none (2); the coach impact, the rule link (1)
```

The last line is over both events, with no sentence's number. It shows where the rule goes wrong, as the spec asks.

**When it stops and counts nothing:**
- a sentence has no saved search or no card type from the coach. It says how many;
- a saved argument or need is not in today's taxonomy;
- the rule or the taxonomy differs from the commit the PM has read.

**Limits of the count:**
- **The coach's type can change without a reason being asked.** v1-e43-t01's import asks for a reason when a grade
  changes after a score was read, but not when a card type does. So the report will record the grades version and its
  digest, and the first count decides.
- **A reading that fell open can't be seen here.** A saved search always has a model's reading. In real use, such finds
  are cut untyped, as today.
- **Each sentence was read once.** The model may read the same sentence differently another day.

### 6. Below the bar

**What stays off:** everything. `find` is not wired, prints no card type and cuts as it does today. No setting is
needed, because the wiring is built only after a pass.

**I advise against keeping only the types it gets right.** With 20 sentences, a type comes up about 3 or 4 times. A rule
that is right 75% of the time gets a type right 4 times of 4 in 32% of cases. Over five such types, at least one looks
perfect in 85% of cases. We would be picking by luck.

**I propose one second way to pass, fixed now.** Below 17, the whole rule still goes on in dev if both hold:
- the cutter is told a type for at least 12 sentences, and
- at most 1 of those types is wrong.

The reason is that a missing type changes nothing, and the LD gap makes missing types likely. What it does to the odds:

| The rule really is | Passes 17 of 20 | Passes either way |
|---|---|---|
| 75% right, 25% wrong | 22% | 22% |
| 75% right, 12.5% wrong, 12.5% missing | 22% | 35% |
| 60% right, 20% wrong, 20% missing | 2% | 7% |
| 71% right, 4% wrong, 25% missing | 13% | 80% |
| 75% right, 25% missing | 22% | 96% |

The odds assume that the coach names a guided type for every sentence. The price is the second row: a rule that is
wrong 1 time in 8 passes more often. As ac3 stands, only 17 of 20 passes, so this needs the PM's change to it
([question 5](#questions-for-the-pm)).

### 7. What `find` prints, for the coach to approve

One line is added after `Need:`, before anything is searched. For a made-up sentence:

```text
Argument: flash-war (Escalation and flash wars)
Need: link (Link)
Card type: link. The cutter is told this along with your sentence.
Queries: drone patrols border clashes | patrol drones escalation risk
```

| When | The line |
|---|---|
| A type is used | `Card type: link. The cutter is told this along with your sentence.` |
| The sentence could not be read | `Card type: none, because your sentence could not be read.` |
| No argument fits | `Card type: none, because no argument on this topic fits your sentence.` |
| The need has no type | `Card type: none, because Solvency is not a card type.` |
| No instructions for the type | `Card type: none used. This looks like a kritik card, and the cutter has no instructions for those yet.` |

In prod today, the last line would appear for every type, with that type's name. That is true there.

**The report** gets two keys under `claim`, beside the argument and need:
- `card_type`: the type the cutter was told, or null.
- `no_card_type`: null, or why there is none: `not_read`, `no_argument`, `need_has_no_type` or `type_not_guided`.

**The coach's guide** (`docs/guides/find-the-card.md`) now says that the argument and need don't change how cards are
cut. It would say instead:

> The need also gives the card's type, such as link or impact, when it has one. The cutter is told the type, so it
> knows what that kind of card should hold. Every card is still cut for your sentence. If the type is wrong, stop the
> find with Ctrl-C and word the sentence so that it says what the card should prove.

### 8. The build

**Step 1, after the ruling and v1-e43-t01's merge: the rule and the count.**

| File | Change |
|---|---|
| `application/card_type_choice.py` | `find_card_type`, and the rule shared with `search_card_type` |
| `scripts/find_test_set.py` | A command `count-card-types`, beside the set's other commands |
| `tests/evals/find_set/` | The count itself |

**Step 2: the operator runs the count,** and the PM reads it:

`.venv/bin/python scripts/find_test_set.py count-card-types`

- It doesn't exist yet. The paste-ready block comes with step 1, and will name the commit the PM has read.
- It runs in seconds and costs $0. It reads the private folder, prints counts only, and asks no model or source.
- It runs any time after v1-e43-t01's block 5, which brings the grades in.

**Step 3, only on a pass: the wiring.**

| File | Change |
|---|---|
| `commands/find.py` | The type on the need, the printed line and the report's two keys |
| `debate_cli/container.py` | One method that says which types the version in use guides, so the line is true |
| `batch_cut_service.py`, `claim_reading.py` | Their descriptions say that a find has no type. Words only |
| `docs/guides/find-the-card.md` | The words of part 7 |

**The tests:**

| Test | Before the change |
|---|---|
| The rule gives a reading what it gives a search, for every pair offered on LD and Policy, and none for an empty reading | fails |
| The count puts each of the nine rows of part 5 in its column, on a made-up set, and prints none of its words | fails |
| In dev's shape, every cut of a find is asked at 1.4.0 with the type and the same sentence, and the line and report say so | fails |
| In each of part 3's four cases, the cut is asked as today, and the report says why | fails on the report |
| With no typed version, as in prod, the requests are today's | passes, and is shown to fail on a planted fault |
| A web cut whose reading names a link, with no type from the student, is cut with no type | passes, and is shown to fail on a planted fault |

Two older tests list every key under `claim` and need the two new ones: `test_find_command.py` and
`tests/smoke/test_find_smoke.py`.

## Questions for the PM

1. **The rule.** The same one as `search --auto-cut`, through a shared function? *I recommend yes.*
2. **What counts as a match.** The nine rows of [part 5](#5-the-count), where a kritik that isn't used counts as
   missing and not as wrong? *I recommend yes:* the cutter isn't told it, so it can't hurt a card.
3. **Which sentences.** All 20, the held-out ones included, printed by event and not by part? *I recommend yes.* The
   rule is fixed first, and with 14 sentences the count would say even less.
4. **The bar by event.** One bar over both events, with LD and Policy shown beside it? *I recommend yes.* If one event
   does much worse, you still see it before the wiring is built.
5. **Below the bar.** Allow the second way to pass: at least 12 sentences told a type, at most 1 of them wrong?
   *I recommend yes,* with ac3 changed before the count is read. Otherwise everything stays off below 17, as the spec
   says. I don't recommend keeping single types in either case.
6. **Prod after a promotion.** May `find` in prod start using the types on the day a typed version is pinned?
   *I recommend yes,* with a line in that promotion's report. A separate switch would be one more setting to keep.
7. **The words** in [part 7](#7-what-find-prints-for-the-coach-to-approve). Will you put them to the coach?
   *I recommend approving them now,* so that step 3 doesn't wait.
8. **Two steps, and the files.** Build the count first, and the wiring only on a pass? The spec's packages would need
   `scripts`, `tests/evals`, `tests/scripts` and `tests/smoke`. *I recommend yes to both.*
9. **Kritiks and counterplans on LD.** Should the model be offered them? *I recommend waiting for the count.* If most
   LD misses come from there, it is a task of its own, because it changes how every LD sentence is read.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-find-says-which-card-type`: Card type in find | Closed as a miss | The rule and the count are built. Neither way passed, so `find` is not connected |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives the rule, when no type is passed, and the match on the test sentences, and the PM rules before any code | PASS | The proposal was committed at `b6a14a0`, and the PM ruled before the first code commit, `869f570`. The match is [the count](#the-counts-result-2027-01-02) |
| ac2 (as amended 2027-01-02): if a way of ac3 passes, `find` cuts with the type and says so; if neither does, it stays untyped | PASS | Neither passed. `git diff origin/dev` changes no file of `find` |
| ac3: one of the two ways passes, by event, or the change stays off | PASS, as a miss | 8 of 20 right; 17 told a type, 10 wrong. [By event](#the-counts-result-2027-01-02). The change stays off |
| ac4: prod's cuts and every web cut are unchanged, by tests | PASS | No cutting code, prompt or pin is changed, and the existing tests of `card_type_choice.py` pass |
| Node: `uv run pytest packages/debate_cli/tests -k find` | Left to the PR's CI | It checks step 3, which is not built. The affected set below ran the files of it that step 1 reaches |

## Files changed

- **The rule:** `application/card_type_choice.py`. `search_card_type` gives what it gave.
- **The count:** `tests/evals/find_set/card_types.py`, and the command in `scripts/find_test_set.py`.
- **Tests:** one new file, `tests/evals/find_set/test_find_set_card_types.py`, and two that grew.
- **The spec of this task:** ac3 and the packages. No other spec changed.
- **Documents:** one line in `docs/data/find-test-set.md`, and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 5 | 0 | about 1 |

**Shown failing first,** each on its own assertion, against a skeleton that decided nothing. The test of the two ways
was nine cases then. Seven of them failed, and two passed because the skeleton always answered "the first way". They
are one test now.

| Test | The fault it finds |
|---|---|
| A find's reading gives what a search gives, for every pair in the taxonomy, and none when it names nothing | The two rules drift apart |
| The nine rows | A mismatch lands in the wrong column |
| The two ways to pass, at 20 and 18 sentences | The bar is rounded down, or a second wrong type passes |
| The whole printed count, with and without `--group`, and the private folder unchanged | A number or a word is printed, the group changes the result, or something is written |
| Each stop | A stop names a sentence, repeats what was typed, or is skipped |

**Planted faults:** 13, one at a time in copies of the branch. 12 were caught. The 13th let a sentence with no card type
past. I made that test stricter, and it is now caught.

## Checks

| Check | Result |
|---|---|
| The changed files' tests | `77 passed` |
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `6359 passed in 433.83s`, then the slow tests, `12 passed in 24.53s`. Run on `8e3ae13`. After it, one test was made stricter, and its file was run again |
| `ruff format --check .`, `ruff check .` | pass |
| `pyright`, the whole project | 0 errors |
| `lint-imports` | `24 kept, 0 broken` |
| `scripts/check_thin_handlers.py` | OK, 122 handlers |
| `scripts/validate_specs.py` | `OK: 943 files, 43 epics, 876 tasks, 24 releases` |
| `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK, this report included |
| `scripts/docs_index.py --check-descriptions` | OK |

**Left to the pull request's `ci`:** `tests/smoke` and the command line's `bucket_mode` tests. None of them changed.

`scripts/find_test_set.py check-private-words`: the operator ran it on `198b17a`, and it ended in `CLEAN: 0 private words in
the branch`. The block that opens the pull request runs it again. Every sentence and number in this branch's code, tests and report is made up, or was public already.

## Deviations from the spec

None. Ruling 5 is in ac3. The spec's description still names only the first way, and a comment there says that ac3 holds.

## Decisions and assumptions

- **`--read-at` is an option I added.** The command needs the commit to make part 5's third check. The operator's block
  makes the same check before it starts the script.
- **The script's command line no longer repeats what it can't read.** Python's own message would quote a mistyped
  `--group` line, numbers included. This holds for all of the script's commands.
- **A sentence with no search or no card type stops the count.** Ruling 3 could also be read as leaving it out. I kept
  part 5's stop, as the PM's list asks. The 60% and 85% still work for a smaller set.
- **A kritik is never counted as told,** as in the nine rows. If a later version of card.select guides kritik, the rows
  need a new ruling.
- **The count takes no lock on the private folder,** because the lock writes a file there.

## Operator follow-ups

1. Before the push: `check-private-words`, which must end in `CLEAN`:

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t09-a-find-says-which-card-type-it-wants && .venv/bin/python scripts/find_test_set.py check-private-words
```

2. [The count](#the-count-for-the-operator): done on 2027-01-02.

## Follow-up work

- **The debater names the type in a find** (the PM files it): an option on `find`, as `cut --type` and the students' form have.
  Nothing is guessed.
- **v1-e43-t18, solvency:** it starts from the counts above.
- **v1-e43-t16, a find about now:** its rule can't take the need the model names as the card's type. See the counts.
- **v1-e43-t01's import** could ask for a reason when a card type changes after a count, as it does for a grade.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-02

**Notes:** Accepted as complete, and closed as a recorded miss. Read at `198b17a`. The Goal is Succeeded because the question was
answered: the type a find would read is wrong too often to tell the cutter.

**What I checked.** I read the rule, the count, the command and the spec against the rulings. Joined with today's dev, 489 tests
of the set, the command, the rule, the docs and the specs pass. I broke the code in 12 ways, and 11 made a test fail. The
twelfth is a gap in a test and not a fault: no test has a sentence with a missing search and every type present.

**The three questions:**
1. One sentence with no saved search or no type stops the whole count: keep it.
2. `--read-at`, and a command line that isn't repeated: keep both.
3. The count ran before the pull request, and its result is above. I added it, the criteria and the amended ac2 in this commit.

**What follows.** Step 3 is dropped, and with it the four lines and the guide's paragraph the coach had approved for it. No prompt
is changed to chase these 20 sentences: a better reading would then be measured on the sentences it was fitted to. The command
stays, so that v1-e43-t18 can count again. When it does, the new count is a second look at the same sentences, and says so.
