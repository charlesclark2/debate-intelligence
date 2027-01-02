<!-- docs-index: Promoting a prompt version or a model: config/promoted.yaml, the candidate's replay report, the prompt-promotion check on pull requests into main, its thresholds and the coach-approved label -->
# Runbook: promoting a prompt version or a model

A newer model, or a better-sounding prompt, is never enough on its own (architecture §10, §16). What
production runs is pinned in [`config/promoted.yaml`](../../config/promoted.yaml). Each promotion or
hotfix pull request into `main` runs the **`prompt-promotion`** check
([`.github/workflows/prompt-promotion.yml`](../../.github/workflows/prompt-promotion.yml)). The check
compares the candidate's golden evaluation with main's (v1-e09-t04).

The golden snapshots and the recorded cassettes stay on the operator's machine, because the repository
is public. So CI never runs the harness. The work is split in two halves:

* **On the operator's Mac:** record the candidate with
  [`scripts/run_card_span_eval.py`](../../scripts/run_card_span_eval.py) (v1-e09-t03), replay it, and
  commit the replay's report into `tests/evals/baselines/card_spans/`.
* **In CI:** [`scripts/compare_evals.py`](../../scripts/compare_evals.py) reads committed JSON and
  YAML only. It needs no snapshot, no cassette and no credential.

## What production runs: `config/promoted.yaml`

The file has one entry for every class that `config/model_routing.prod.yaml` routes. Each entry holds:

* its model and `max_tokens`, which must equal the prod routing file's;
* each prompt version that a call site sends on it;
* `typed_prompts`, when a second `card.select` version is pinned for the cuts whose card type is known
  (v1-e09-t34). No entry has it today, so prod cuts every card with the one version;
* `prompt_routes`, when prod gives one of those prompts a route of its own (v1-e09-t30). No entry has it
  today, because prod gives no prompt one.

A recorded prompt route holds the provider, model, `max_tokens` and effort, under the class that pins the
prompt. An example, for a card.select route:

```yaml
  complex_reasoning:
    prompt_routes:
      card.select:
        provider: anthropic_api
        model_id: claude-sonnet-5-5
        max_tokens: 16384
        effort: high
```

`PromotionManifest.consistency_problems` fails when a prompt route is in only one of the two files or any of
the four fields differ, and the manifest is refused when a class records a route for a prompt it does not
pin.

`complex_reasoning` also names its golden evaluation's `report`. That is the committed replay report
that measures the promoted state.

* **A newer version in `prompts/prompts.lock.json` is not used until it is promoted.** Every call site
  sends its version constant, and
  `packages/debate_core/tests/integrations/models/test_promotion_manifest.py` ties each constant to
  its pin. `PromptRegistry.get(prompt_id, PROMOTED)` resolves through the file.
* **Promoting a version is one pull request into `dev`.** It changes the pin and the call site's
  constant together, and the test refuses either one alone. For a card prompt, the same pull request
  also names the candidate's report under `golden_evaluation.report`.
* **Moving a model** is the routing files plus the pin's `model_id` and `max_tokens`, in one pull
  request.
* **Giving a prompt a route of its own in prod** is the prod routing file's `prompt_routes` plus the
  manifest's, in one pull request. For a card prompt it also names a report recorded on that route
  ([below](#promoting-a-card-prompt-route)).

* **Releasing a prompt for an evaluation only** is its name in `evaluation_only`, a list beside the classes
  ([below](#prompts-released-for-evaluation-only)).
* **Pinning a typed version** is `typed_prompts`, `golden_evaluation.typed_report` and the constant
  `CARD_SELECT_TYPED_VERSION`, in one pull request ([below](#promoting-a-typed-cardselect-version)).

### Prompts released for evaluation only

A prompt has to be released and locked before it is recorded, and every locked prompt has to be pinned. A new prompt that
production does not send yet has no pin to give, so it is named in `evaluation_only` (v1-e09-t46):

```yaml
evaluation_only: [card.extend, card.trim, card.select_again, landscape.card_role, landscape.position_summary]
```

* **A name on the list needs no pin,** in any of its versions. A locked prompt that is neither pinned nor listed still fails
  `test_promotion_manifest.py`.
* **It cannot be pinned as well.** The manifest is refused, because production sends what is pinned.
* **The lock must hold it.** A misspelt name fails.
* **`PromptRegistry.get(prompt_id, PROMOTED)` refuses it,** as it does any prompt with no pin.
* **The `prompt-promotion` check does not read the list.** Adding a name moves nothing in production, so the check compares
  nothing and names nothing. A copy of the file on `main` without the key is read as before.
* **Adding a name needs the PM's ruling,** and a test holds the committed list. Promoting the prompt is a pin, and the same
  pull request takes its name off the list. `v1-e09-t68` did that for `card.mark_again`.

## Making the candidate's report

The candidate is the promoted state the pull request proposes: the card prompt versions, and
`complex_reasoning`'s model, `max_tokens` and temperature. The operator records it on the **whole
corpus** (`--split all`). The recording goes into a cassettes root that holds no other model's answers,
because the harness refuses one that does (v1-e09-t08). Then the operator replays it. The replay's
report is the one committed. `scripts/run_card_span_eval.py --help` documents the options, including
the route, the cassettes root and the prompt versions.

**A report for the check is made with `--mark-again-version 1.0.0`,** in the recording and in the replay. Since
`v1-e09-t68` prod asks `card.mark_again` once about a card that comes back with every word underlined, and the check
refuses a report that does not record it, a typed one included. The harness asks it only when told to, although its
`card.select` and `card.markup` versions default to the pins.

**The harness reads `config/model_routing.dev.yaml` unless told otherwise.** Since v1-e09-t12, dev
gives `card.select` a route of its own: Sonnet 5.5 on the first-party Claude API, at effort high since
v1-e09-t16 (dev cuts with card.select 1.2.0 on it, `config/profiles/dev.toml`). Since v1-e09-t45, dev gives
`card.markup` one too: Sonnet 5.6 at effort medium. The harness takes the
card prompt versions from its own options, not from dev's profile: with none given it uses the versions
`config/promoted.yaml` pins (card.select 1.1.0). So the commands below record and replay card.select
1.1.0 and card.markup 2.0.0 on those routes; add `--select-version 1.2.0 --markup-version 2.2.0 --whole-sentences --mark-again-version 1.0.0` to measure dev as it cuts, and replay the
committed 1.1.0 hybrid (effort medium) with `--as-recorded` and its report. A recording needs the Claude
key, which dev reads from `~/.debate-research/dev.env` since v1-e05-t25, or from the `.env` of the checkout
it starts in ([claude-api-provider.md](claude-api-provider.md#a-prompt-on-a-route-of-its-own-prompt_routes)).
The hybrid's report names both models. Prod routes no prompt on its own route today, so
`config/promoted.yaml` names no such report; the gate matches one once prod has the same routes (step 7,
v1-e09-t30). To measure a candidate whose every prompt
goes on `complex_reasoning`'s route, add `--routing-file config/model_routing.prod.yaml`, or a copy
of dev's file without `prompt_routes`.

Recording needs the dev Bedrock profile and `--max-cost`. It may run on any day, Wednesdays included: it
writes only to the operator's Mac, and so does cutting cards (the PM's ruling of 2026-12-23). What still
never runs on a Wednesday, the weekly cloud run's day, is a write to a bucket, a Terraform plan or apply, a
deploy, a change to the cloud run, a promotion or a tag. The recording, which calls the model:

```bash
uv run scripts/run_card_span_eval.py --split all --mark-again-version 1.0.0 --model-mode record --max-cost 5
```

The replay, which makes no calls and writes the report:

```bash
uv run scripts/run_card_span_eval.py --split all --mark-again-version 1.0.0
```

**A candidate recorded split by split needs no new recording.** v1-e09-t09 recorded card prompts
1.1.0 on dev and, later, once on held-out, both into one cassettes root, and committed a report per
split (`__dev`, `__held-out`). The gate needs a report of split `all`, and a replay of `all` from that
root makes no call: the dev and held-out cards' answers are both there. v1-e09-t11 made the promoted
1.1.0 report this way:

```bash
uv run scripts/run_card_span_eval.py --split all --select-version 1.1.0 --markup-version 1.1.0 --cassettes ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0
```

Its card rows and its dev and held-out aggregates must equal the per-split reports'; when they do,
the replay reproduces both recordings. A card missing from the root stops the replay ("no recorded
answer"); that card then needs recording, under the held-out rule below.

**A report's name says which golden set it was scored on.** On version 2 it holds `__golden-2`, before any
`__sample-N`; version 1's reports have no such part. The harness adds it by itself, refuses a set that
[`versions.json`](../../tests/evals/card_spans/golden_sets/versions.json) does not list, and never writes over
a report of another version (v1-e09-t37).

**A report says how it treated an answer that was only too long.** Since v1-e09-t62 an answer of `card.select` or
`card.markup` whose one fault is an explanation over 1,000 characters is kept, and code shortens the explanation.
Before, it was repaired: a second call that chose the evidence afresh.

* The report's `run.long_explanations` names the rule's revision and counts those answers. A report with no such key was
  made before the rule. Both are replayed as they were made by `--as-recorded`.
* A report that kept any is named `<name>__explanations-shortened`, before any `__sample-N`. No replay writes over a
  report made the other way.
* **The comparison says so when its two reports differ in this,** with both counts, and when a report was not made with the
  checkout's revision. It is a note under the table and fails nothing, so read it before crediting a prompt with a change in score.
* **A report the head names must be made with the checkout's revision** (v1-e09-t65,
  [step 9](#what-the-check-does)). `main`'s baseline may lack the rule or have another revision: that stays the note.
* Changing what the rule keeps or how it shortens raises `LONG_EXPLANATION_REVISION`, in
  `debate_core/evidence/explanations.py` and in `scripts/compare_evals.py`. A test ties the two. **The same pull request
  must name a new report made with the new revision,** and a new typed report when a typed version is pinned. Otherwise
  the check refuses every promotion that follows.

Before committing, check that every string value in the report is an ID, enum, digest, version or
date, as v1-e09-t03 did. Then commit the `.json` and the `.md`, and name the `.json` in
`config/promoted.yaml`.

The held-out split is never tuned on. A candidate's held-out cards are recorded once. A candidate that
fails is not recorded again in the hope of passing.

## What the check does

On every pull request into `main`, and on a dispatch of any branch:

1. **Nothing relevant changed.** When the diff from `main` touches none of these paths, the check
   passes and says so:
   * `prompts/`;
   * `config/model_routing.*.yaml`;
   * `config/promoted.yaml`;
   * `config/eval_thresholds.yaml`;
   * `tests/evals/baselines/card_spans/`;
   * `tests/evals/card_spans/golden_sets/versions.json` and `tests/evals/card_spans/split.json`.

   The refusals of step 9 are checked even then.
2. **The head is consistent.** The head's `config/promoted.yaml` must agree with the head's prod
   routing file and lock.
3. **Classes with no golden evaluation** are `high_volume`, `deep_audit`, `embeddings`, `rerank`, and
   `model.repair` inside `complex_reasoning`. These are **gated by name only**: the summary lists each
   change to their models or pins, and the check passes them. For `cite.choose`, the coach's sample of ten cards
   decides instead ([the promotion's first step](dev-to-main-promotion.md#the-coachs-sample-before-main-pins-a-new-citechoose)).

   **No other prompt pinned under `complex_reasoning` is** (v1-e09-t56). It is a further step of cutting a card,
   so step 4 holds it to what it holds `card.select` and `card.markup` to: every report the manifest names
   must record it, at its pin and its locked body. This is checked even when the pull request leaves card
   selection as `main` has it. Adding, moving or taking out such a step is a card change. A prompt on
   `evaluation_only` has no pin, so it needs no report.
4. **Card selection.** When the card prompts' pins, `complex_reasoning`'s prod route, a card prompt's
   or `model.repair`'s own prod route (step 7), the repair prompt or the named report differ from main's, the report the head names must **match** the head's
   promoted state:
   * it is a replay of split `all`;
   * it was scored on the head's **current golden set and split**, by both digests in `versions.json`
     (v1-e09-t37). A missing file, a version it does not know or a digest it does not list fails;
   * `card.select`, `card.markup` and any further step the head pins are at the head's pins, with the lock's
     body digests, and the report records no prompt the head does not pin;
   * `model.repair`, when the report records it, is at its pin with its digest. A report without it is
     matched on the two card prompts, and the summary says `model.repair` is unchecked. When
     `model.repair` itself changed, a report that does not record it fails;
   * `route.model_id`, `max_tokens` and `temperature` (and `effort`) equal prod's
     `complex_reasoning`. The route's name, inference profile and region are ignored, which is why the
     Sonnet 4.6 baseline, recorded on `deep_audit`'s route, matches;
   * each card prompt's own route, and `model.repair`'s, is in both the report and prod's file or in
     neither, with the same `model_id`, `max_tokens`, `temperature` and `effort` (v1-e09-t30);
   * `answered_by` is the models those routes send card.select and card.markup to: with no prompt route,
     `complex_reasoning`'s one model. `model.repair`'s own model may be there too, only when the report shows
     a repair that goes to it (`run.repair_schemas`).

   A baseline scored on another version of the golden set fails too, with nothing compared, and the summary
   names both versions. [Moving the baseline](#moving-the-baseline-to-a-new-golden-set) is the way past it.

   A missing or unmatched report fails. The failure names what differs, names any committed report
   that would match, and gives the harness commands above.
5. **The comparison.** The matched candidate is compared with the report that **main's**
   `config/promoted.yaml` names, read from main, under **main's** `config/eval_thresholds.yaml`. So a
   pull request can neither rewrite its own baseline nor loosen its own thresholds. The job summary
   holds the table: baseline, candidate and change for every metric, split and event, with the gated
   rows marked. Below it the summary lists every other committed report that matches the same promoted
   state, with pass or fail and why. The verdict is the named report's alone: recordings of one state can
   differ, so read the list before trusting one that passes.
6. **A first promotion.** When `main` has no `config/promoted.yaml`, the candidate must still match.
   The absolute rules gate it (unsupported text and the event floors), with no 2-point comparison and
   no refusal comparison, and the summary says so.
7. **Prompt routes** (v1-e09-t14). A prod routing file's `prompt_routes` give a prompt a route of its own,
   and its repair goes there too ([claude-api-provider.md](claude-api-provider.md#a-prompt-on-a-route-of-its-own-prompt_routes)).
   The summary lists each under **Prompt routes in `config/model_routing.prod.yaml`**, with the class route
   it takes the place of, main's route for the same prompt (`none`, `the same`, or main's) and the
   provider. For any prompt `complex_reasoning` pins the check fails unless:
   * the head's `config/promoted.yaml` records that route;
   * the report it names records the prompt on the same route (step 4).

   The provider is not compared with the report's: it decides the key and the data handling, not what was
   measured. A difference is shown. Bedrock's model ids carry an `anthropic.` prefix, so a recording on the
   first-party Claude API never matches a Bedrock route. A prompt route for any other prompt is gated by name
   only here, and `test_promotion_manifest.py` holds it to the manifest.

8. **A typed `card.select` version** (v1-e09-t34). When the head or main pins one, the summary's first line
   names both pins, and card selection has two parts: **Cuts with no type** and **Cuts with a type**. Each has
   its own report, baseline and verdict, and **both must pass**. With no typed pin on either side, nothing in the
   check differs from steps 1 to 7.

9. **A report that did not measure what prod would run** (v1-e09-t47, v1-e09-t65). Four refusals, on every pull request
   and for every report the head names. `main`'s baseline is asked none of them, and **no label clears any,
   `coach-approved` included**.

   | Refused | What clears it |
   |---|---|
   | A typed pin whose version guides a card type that no scored **held-out** case of **its own report** has. The refusal names the version and each such type, and says whether the type has no scored case at all or only dev ones | Held-out cases of that type in the golden set and a new report, or a version that does not guide the type |
   | A typed pin whose version has no file under `prompts/card`, also when that folder holds no file at all | That version's released file, or a typed pin whose file is there |
   | A named report whose `run.long_explanations` does not name this checkout's revision of the rule for long explanations. No field is no revision, and a named report that is not there is refused too. The refusal names the report and both revisions | A report made with this checkout's rule, named in `config/promoted.yaml` |
   | A named report whose `run.whole_sentences` is not what prod runs, in either direction. The refusal names the report and both values | A report made the way prod underlines |

   * **The types come from the version's own text,** never from a list. The check reads `card_type == "..."` and
     `card_type in (...)`. A version that tests the type another way, or guides types it does not name, is refused too,
     because its types cannot be listed.
   * **Whether a case is held-out comes from the head's `split.json`,** never from the report's own rows.
   * **Not a case:** a card the report lists as refused, and a card outside the golden set's split file, such as one of
     `v1-e09-t24`'s separate kritik set. The kritik paragraph was drafted from those cards.
   * **A type with one held-out case passes.** The summary's typed part prints the golden set's cases by type, then the
     scored held-out cases of the report by type and the types with only dev ones. Read how thin a type is.
   * **What prod runs** is `models.card_markup_whole_sentences` in `config/profiles/prod.toml`, or the settings' default
     (off) when the file does not name it. A report without the field was made without the step. Prod's settings refuse
     the step today, so every report made with it is refused.

### Promoting a card prompt route

**Which provider** ([ADR-0023](../adr/0023-which-provider-runs-the-card-prompts-in-prod.md), 2026-12-24):

| | Until a candidate passes the gate | After one passes |
|---|---|---|
| The coach's command line | Sonnet 4.6 on Bedrock | The Claude API. Bedrock instead, if AWS has granted the Sonnet 5.5 quota by then |
| Web cutting | Sonnet 4.6 on Bedrock | The same. It never follows the command line to another provider |

Prod has no prompt route today. Matching a hybrid report does not make it pass: on 2026-12-21 every
committed hybrid report of split `all` failed the held-out underline rule against main's baseline. A
promotion needs all of these:

1. **A report that passes under main's thresholds.** A threshold change has to reach `main` in an earlier
   promotion ([below](#changing-thresholds-the-coach-approved-label)).
2. **A provider prod can call.** Neither works today:
   * **The Claude API:** prod has no key yet. `~/.debate-research/prod.env` may hold one since `v1-e09-t50`. The coach
     creates it, in its own Console workspace with its own spend limit, only when a route is ready to use it
     ([the steps](claude-api-provider.md#prods-key-only-when-a-route-is-ready-to-use-it)).
   * **Bedrock:** the account's Sonnet 5.5 quota is 0 in all three regions, and AWS closed the requests to raise it (read
     2026-12-25). The Bedrock grant
     (`infrastructure/modules/bedrock_access`) and the cut worker's role read the routing files' class routes only.
3. **The web on its own routing file and prompt pins, merged first,** if the route leaves Bedrock. Today the cut worker
   reads `config/model_routing.prod.yaml` and refuses to start when any route in it is not Bedrock's, so web cutting would
   stop.
4. **One pull request into `dev`** with prod's `prompt_routes`, the manifest's pin, `prompt_routes` and
   report, and the call site's version constant.

`packages/debate_core/tests/integrations/models/test_prod_routes_hold.py` lets a prompt and its repair leave
the class's route only when the manifest records it, and holds every other call to its class's. Whatever the manifest
records, it lets only `card.select`, `card.markup`, `card.mark_again` and their repairs leave Bedrock (`v1-e09-t50`).
`card.select_again` takes `card.select`'s route, so promoting it beside a Claude route needs a ruling first.

### The next card promotions, in order

The PM's ruling of 2026-12-24 (`v1-e09-t35`, question 6). Both run on Sonnet 4.6 on Bedrock, so they need no new
provider, key or policy, and they reach the command line and web cutting together.

1. **After v1.1.0, prod's baseline moves to version 2 of the golden set,** promoted by itself
   ([below](#moving-the-baseline-to-a-new-golden-set)). **Done on 2026-12-25** (#1131). The set is at version 3 since
   2026-12-26, and `main`'s baseline is too (`v1-e09-t67`, #1180).
2. **card.select 1.1.1 with card.markup 2.0.0 failed the gate on 2026-12-25** (`v1-e09-t49`), and nothing is pinned.
   Held-out selection F1 fell from 0.688 to 0.600, and LD came to 0.653, under its floor of 0.66. Both are the cut's.
   Underline recall passed everywhere.
3. **card.markup 2.0.0 is pinned by itself, on prod's own card.select 1.1.0 cuts** (`v1-e09-t55`, 2026-12-25). It
   passed the gate on all 30 cards, the coach accepted the underlining and the PM ruled for the pin. **On `main` since
   2026-12-26** (#1169). It reaches the coach's prod command line at the next stable build, and the cut worker at its
   next deploy in dev or prod.
4. **A card.select that cuts one passage and passes on Sonnet 4.6** is looked for (`v1-e09-t56`). LD debaters
   don't wait for it: the coach chose on 2026-12-29 that they start on 1.1.0 (`v1-e42-t11`).
5. **card.mark_again 1.0.0 is pinned beside them** (`v1-e09-t68`, 2026-12-28), the second question about a card that comes
   back with every word underlined. It passed the gate on one sample, and the pass is narrow: 3 of 40 cards were asked
   about, and held-out underline recall fell 1.3 of the 2 points it may, all of it on `policy-022`. It reaches `main` in
   the next promotion, then the coach's prod command line at the next stable build and the cut worker at its next deploy.

**Read the underlining density beside any result with card.markup 2.0.0.** On the 30 golden cards it underlined 0.58 of a
cut on average in `v1-e09-t49`, where the coach underlined 0.32 of the same cuts and calls about half of a card usual. More
underlining raises recall, which the gate checks, and no gate rule checks the amount. A pass alone does not show better
underlining, so the coach reads it before a pin.

**Work out the cap from the worst case.** The budget guard admits a call only when its worst case fits under what is left,
so a cap set from the expected cost can stop a recording partway, as `v1-e09-t49`'s did.

## Promoting a typed card.select version

A version of `card.select` from 1.4.0 on reads the card's type. It can be pinned beside the untyped version, and
then cuts the cards whose type is known: `cut --type`, `search --auto-cut` for a need that names a type, and a
web cut with a type chosen. Every other cut keeps the untyped pin. So does a cut of a type the version has no
paragraph for, which for 1.4.0 is **kritik**.

**What has to happen first.** The check never compares two versions of the golden set, so `main`'s baseline and floors
have to be on the set's current version, which is version 3 since 2026-12-26. Version 3's baseline and
floors are on `main` since that day (`v1-e09-t67`, #1180), which meets steps 1 and 2. In this order:

1. The baseline moves to version 3, in a baseline-only promotion
   ([below](#moving-the-baseline-to-a-new-golden-set)). No typed pin may be on `dev` when that promotion is
   made: a typed pin is a card change, and a baseline-only promotion carries none.
2. Floors for version 3, with the PM's ruling, are on `main`. They can travel in the same promotion.
3. No newer version of the golden set lands on `dev` before the typed pin has reached `main`. A new version needs
   both baselines made again.

**Then the typed report.** It is recorded on prod's routing file and at the pinned `card.markup`, and the harness
gives each golden card its type. The recording calls the model. Nobody has recorded 1.4.0 on prod's model: expect
about $2.40. Prod's state, on 1.1.0, cost about $2.37 for version 3's 40 cards.

```zsh
uv run scripts/run_card_span_eval.py --split all --routing-file config/model_routing.prod.yaml --select-version 1.4.0 --markup-version 2.0.0 --mark-again-version 1.0.0 --model-mode record --max-cost 4 --cassettes ~/.debate-intelligence/typed-select-1.4.0/cassettes
```

The replay makes no calls, and writes the report to commit:

```zsh
uv run scripts/run_card_span_eval.py --split all --routing-file config/model_routing.prod.yaml --select-version 1.4.0 --markup-version 2.0.0 --mark-again-version 1.0.0 --cassettes ~/.debate-intelligence/typed-select-1.4.0/cassettes
```

**Then one pull request into `dev`** with three things: the two keys below, `CARD_SELECT_TYPED_VERSION` in
`debate_core.application.card_selection`, and the report. A test refuses the pin or the constant alone, and the
manifest refuses a typed pin with no report.

```yaml
  complex_reasoning:
    typed_prompts:
      card.select: 1.4.0
    golden_evaluation:
      typed_report: tests/evals/baselines/card_spans/<the typed report>.json
```

Merging it into `dev` makes the next web deploy in `dev` offer types too. The tub and the cut worker are deployed in
[one order](cut-worker.md#the-order-of-the-deploys), with cutting off: a worker without the pin refuses a job that names a
type.

**What each report is compared with.** Both reports are always on the head's golden set, and main's thresholds
apply to each alone.

| What changed since main | Cuts with no type | Cuts with a type |
|---|---|---|
| A first typed pin | Matched, not compared | Compared with main's **untyped** report |
| The typed version only | Matched, not compared | Compared with main's typed report |
| The untyped version only | Compared with main's untyped report | Matched, not compared |
| `card.markup`, the repair prompt or a route | New report, compared | New report, compared |
| The typed pin is taken out | As before | No evidence needed |
| A new version of the golden set | Both baselines move together, in a baseline-only promotion | The same |

* **A type with no scored held-out golden card is refused** (v1-e09-t47, v1-e09-t65,
  [step 9](#what-the-check-does)). The golden set has no held-out kritik case: version 3's one kritik, `ld-020`, is on
  dev. So a version that guides kritik, such as 1.5.0, cannot be pinned until the set has a held-out one and the typed
  report scores it. 1.4.0 does not guide kritik.
* **An untyped pin on 1.4.0 or later** needs a report cut with no types, because an untyped cut sends that version
  other text. Add `--no-card-types` to both commands; the report is named `<name>__no-types`.
* **Prod still refuses `models.card_select_typed_version`.** That setting is dev's trial, and there it goes before
  the pin.

## Moving the baseline to a new golden set

**Done for version 3 on 2026-12-26** (`v1-e09-t67`, #1180): its baseline and floors are on `main`, so a card change can
be promoted again. For the next version, from the merge of the new baseline into `dev` until its promotion merges:

* **No card change can be promoted,** because `main`'s baseline is the older version's.
* **No card pin, card route or repair prompt changes on `dev`,** typed pins included. A baseline-only promotion that
  carries one fails.
* **No further file goes under `prompts/card/`.** One beside the new floors needs the `coach-approved` label
  ([below](#changing-thresholds-the-coach-approved-label)), even when nothing pins it. #1180 needed it for
  `mark_again.md` (`v1-e09-t58`).

Version 2's moved on 2026-12-25 (`v1-e09-t48`, #1131). The steps stay here for the next version.

**When a card promotion needs this.** The check never compares two versions, so while `main`'s baseline is on an older
version than the set, it refuses every change to a card prompt, its route or its repair prompt. A promotion that
changes none of them passes, and the summary says which version the baseline is on.

**Version 3's recording** (`v1-e09-t39`, 2026-12-26). Three samples of card.select 1.1.0 and card.markup 2.0.0 on Sonnet
4.6, for **$2.10**. Only the changed and added cards were asked, and the other 27 hold their saved version 2 answers. **The
baseline is sample 1,** which the PM fixed before any score was seen. It is not recorded again, and no other sample takes
its place. Since `v1-e09-t68` the report named holds the same answers and three second answers. Its figures are in
[golden-set-versions.md](../data/golden-set-versions.md#prods-state-cardselect-110-and-cardmarkup-200-on-sonnet-46).

**Version 2's recording** (`v1-e09-t48`, 2026-12-25). It cost **$1.78**: all 30 cards, one sample, card.select
and card.markup 1.1.0 on Sonnet 4.6. The saved version 1 answers could not be reused, because their
repairs carried an answer schema that has changed since.

**When** (the PM's ruling of 2026-12-24): after v1.1.0 is tagged, from a checkout that has `v1-e09-t43`. That task joins a
cut's passages into one before card.markup sees them, so a recording made without it asks different questions from the
ones the tool now asks.

1. **The operator records what `main` runs,** on `main`'s pins and prod's routing file, into a new cassettes root,
   on any day. The commands below are version 2's, for card.markup 1.1.0; put in the versions `main`'s
   `config/promoted.yaml` pins, `card.mark_again`'s by `--mark-again-version` included, and a new cassettes root. Use a checkout that has v1-e09-t43. It joins a selection's passages into one, which
   changes what `card.markup` is asked, so a baseline recorded without it would not replay.

```zsh
uv run scripts/run_card_span_eval.py --split all --routing-file config/model_routing.prod.yaml --select-version 1.1.0 --markup-version 1.1.0 --model-mode record --max-cost 3 --cassettes ~/.debate-intelligence/prod-baseline-golden-2/cassettes
```

   Then the replay, which makes no calls and writes the report to commit:

```zsh
uv run scripts/run_card_span_eval.py --split all --routing-file config/model_routing.prod.yaml --select-version 1.1.0 --markup-version 1.1.0 --cassettes ~/.debate-intelligence/prod-baseline-golden-2/cassettes
```

2. **One pull request into `dev`** commits the report and names it under `golden_evaluation.report`. The PM's new
   floors can travel with it (below).
3. **A baseline-only promotion carries it to `main`.** The check compares no scores. It passes only when:
   * `main` and the head have the same card pins, prompt bodies, routes and repair prompt. **Any card change in the
     same promotion fails,** so the new prompt or model needs a second one;
   * the report is on the head's current golden set and split, and covers every card once;
   * it matches `main`'s pins, repair prompt and routes exactly, the provider, inference profile, region and effort
     included;
   * no card is missing, refused or unsupported;
   * once a typed version is pinned, all of this holds for the typed report too.

   The summary says the baseline moved, from which report to which.
4. **The next promotion can change a card,** compared on the new version on both sides.

## The thresholds: `config/eval_thresholds.yaml`

These are the PM's rulings of 2026-12-03, and of 2026-12-26 for the event floors.

| Rule | Split and aggregate | Value |
|---|---|---|
| `unsupported_text_rate`, and no unsupported card | every split | 0 |
| Refused cards may not rise | `all` | the baseline's count |
| Selection F1 and underline recall may drop at most | held-out, macro (mean per card) | 2 points (0.02) |
| Event floors, selection F1 / underline recall | `all`, macro | Policy 0.68 / 0.52, LD 0.70 / 0.53, PF 0.50 / 0.48 |

* **Why held-out.** v1-e09-t09 tunes on dev. On `all`, dev gains can hide held-out losses: dev +5
  points and held-out −6 comes out at +1.3 on `all`.
* **Why macro.** A pooled figure follows the longest cards. On held-out, `pf-021` held 42% of the coach's selected
  characters in version 1 of the golden set. In version 3 `pf-003` and `policy-002` hold 38% between them.
* **The floors** are prod's version 3 baseline of 2026-12-26 (sample 1 of `v1-e09-t39`'s three) less 5 points, rounded
  down. They stay fixed when the baseline moves.
* **A sound candidate can fall under a floor by chance.** On version 2, card.select 1.4.0 with card.markup 1.1.0 scored
  0.707, 0.721 and 0.596 on LD's selection F1 in its three recordings, and that floor was 0.66. A candidate that fails on
  LD alone goes to the PM with its per-card scores. It is not recorded again in the hope of passing, and no floor is
  lowered to fit it. All three samples of prod's state clear version 3's floors.
* **The 2-point rule can fail by chance too.** Prod's own third version 3 sample is 2.4 points under the first on held-out
  underline recall. The PM kept the rule on 2026-12-26.
* **The floors belong to one version of the golden set,** `event_floors.golden_set_version`: version 3 on `dev`
  and on `main` since 2026-12-26. Against a report on another version the check
  shows them and does not apply them. It refuses a card change until `main`'s floors are the current version's. The file records the PM's ruling
  on them: `ruled: {by: <who>, date: <YYYY-MM-DD>}`. Changed floors without a new ruling are refused.
* **One held-out card is a thirteenth of the macro mean.** So a 2-point drop is one card losing 0.26 F1.
  The gate is meant to be conservative: a false fail is acceptable, a false pass is not.

## Changing thresholds: the `coach-approved` label

A change to `config/eval_thresholds.yaml` takes effect from the promotion **after** the one that
carries it, because the check reads main's thresholds.

A promotion whose diff from `main` changes the thresholds **and** a card prompt or
`complex_reasoning`'s model (a card prompt's own prod route included) fails unless the pull request carries the label **`coach-approved`**.
"A card prompt" means a card pin, typed or not, or any file under `prompts/card/`.

* **Only Charlie applies `coach-approved`**, after the coach has agreed to the threshold change. The
  check re-runs when the label is added or removed.
* The label does not switch the thresholds to the head's. Main's still gate the promotion.
* The label is for thresholds only. It clears no other refusal, those of [step 9](#what-the-check-does) included.

## Making the check required

Make it required only after the PM has read the demonstration runs (v1-e09-t04's session report).
This is a change in the GitHub UI: Settings → Rules → Rulesets → **protect-main** → Require status
checks to pass → add **`prompt-promotion`**. To confirm it, read back the rules that apply to `main`:

```bash
gh api repos/charlesclark2/debate-intelligence/rules/branches/main --jq '.[] | select(.type == "required_status_checks") | .parameters.required_status_checks[].context'
```

The list should show `prompt-promotion` beside `ci`, `promotion-source`, `back-merge` and
`validate-dev`.

## Running it locally

Run the same comparison the job runs, against your local copy of `main`, from a checkout:

```bash
git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main
uv run scripts/compare_evals.py gate --main-ref refs/remotes/origin/main --head-ref HEAD
```

Compare two committed reports of one golden set version under the committed thresholds. It exits 1 when a rule
fails, and 2 when the two reports are of different versions or of one that is not listed (`--golden-sets`,
the committed `versions.json` by default):

```bash
uv run scripts/compare_evals.py compare --baseline tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json --candidate tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json
```

## Reading a difference: the paired comparison

The gate compares macro means against a 2-point tolerance. A mean over 10 held-out cards moves by
more than that by chance alone, so before a prompt or model change is judged better, compare the two
committed reports card by card (`v1-e09-t15`). The script pairs the cards both reports hold, gives
each metric's mean difference with a 95% bootstrap interval resampled by article from a fixed seed,
and calls a difference resolved only when its interval excludes 0. It reads committed reports alone
and calls no model. It refuses reports of two golden set versions, and on version 2 it also prints held-out
selection F1 without the one card whose selection is a tool's cut (`ld-019`), for information only:

```bash
uv run scripts/compare_card_span_reports.py --baseline tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json --candidate tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json
```

Add `--split held-out` for the held-out cards alone. On the operator's Mac, add the local detail
folders the two replays wrote (`--detail`, once per folder) and `--snapshots
~/.debate-intelligence/golden-snapshots` for token-level F1, the model's `argument_role` guess against
each card's type, and extraction miss. Give `--baseline` or `--candidate` more than once to pool
several recordings of one configuration: each card is then scored as the mean of its samples. A
replay of a recording is not a second sample, and the script refuses an arm that holds both. It
prints scores, counts, card types and case IDs only. `docs/data/card-span-paired-comparison.md` holds
the comparison of the 1.1.0 hybrid with Sonnet 4.6.
