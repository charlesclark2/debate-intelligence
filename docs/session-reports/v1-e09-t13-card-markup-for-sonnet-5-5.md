# Session report: v1-e09-t13-card-markup-for-sonnet-5-5

| | |
|---|---|
| Task | `v1-e09-t13-card-markup-for-sonnet-5-5` — A card.markup version written for Sonnet 5.5 underlines as a coach would, or markup stays on Sonnet 4.6 |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t13-card-markup-for-sonnet-5-5.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t13-card-markup-for-sonnet-5-5.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t13-card-markup-for-sonnet-5-5` |
| Session status | IN PROGRESS: stopped for the PM's ruling on the proposal (ac1). No prompt or code written yet. |

## Summary

ac1 comes first: the proposal below must be ruled on by the PM before any prompt is written. It covers
five things:

* the numeric targets for a new `card.markup` 1.3.0;
* the deterministic underline-share check, with one corrective re-prompt when the share falls outside
  25-60%;
* the `MarkupSpan.style` schema description and the `SpanStyle` docstrings;
* `MAX_MARKUP_SPANS`;
* the rule for moving dev's markup route.

Eight questions for the PM are at the end, in one paste-ready block.

**Where to look first:**

* **The coach's own cards fall outside the 25-60% band on 11 of 30 cards.** Measured from the golden
  fixtures, the coach underlines a median 40% of a card, with quartiles of 22% and 49%. A band check on
  coach-like markup would therefore re-prompt about a third of cards (Q1).
* **Recording has to wait for v1-e09-t16 to merge.** t16 sends a repair on the route of the call it
  repairs. Without it, a markup repair in the candidate would be answered by Sonnet 4.6 on Bedrock.

The prerequisites v1-e09-t12 and v1-e09-t15 are `Succeeded`
(`uv run scripts/validate_specs.py --require-succeeded <task>`).

## Proposal for the PM's ruling (ac1)

### What was measured for it

All figures below are counts and shares. No article text was read or quoted.

* **The coach's marks** come from the golden fixtures' `expected.json`: span offsets only, over each
  case's `segments` (the card's text). There are 31 cases on 30 cards: `policy-002` and `policy-016`
  are one card. Same-style runs that touch, or have at most one character between them, are joined.
  The shares are by characters, a close stand-in for words.

  | Coach, per card | Median | Quartiles | Range |
  |---|---|---|---|
  | Underlined share of the card | 0.40 | 0.22 / 0.49 | 0.05 (`pf-010`) to 0.71 (`pf-026`) |
  | Highlighted share of the card | 0.11 | 0.05 / 0.18 | 0 (`ld-007`, `pf-024`) to 0.37 (`pf-027`) |
  | Underline + highlight runs | 22 | | 1 to 133; over 100 on `ld-016` (105) and `ld-017` (133) |
  | Runs per 1,000 characters | 10.2 | | max 24.3 |
  | Length of one underline run | 49 characters (about 8 words) | 18 / 107 characters | |
  | Length of one highlight run | 13 characters (about 2 words) | 7 / 23 characters | |

* **Cards outside the band:**

  | Band | Coach cards below | Coach cards above | Coach cards outside |
  |---|---|---|---|
  | 25-60% (the spec's) | 8 (`ld-006`, `ld-017`, `pf-001`, `pf-003`, `pf-008`, `pf-010`, `pf-021`, `policy-002`/`016`) | 3 (`ld-007`, `pf-026`, `pf-027`) | 11 of 30 |
  | 20-65% | 5 (`pf-003`, `pf-008`, `pf-010`, `pf-021`, `policy-002`/`016`) | 2 (`pf-026`, `pf-027`) | 7 of 30 |

  The low ones are mostly long cards. `pf-021` is the longest card at 27,921 characters, and the coach
  underlined 12% of it. The shares are measured over the coach's own card, while the check would
  measure the model's share of the model's selection, which runs shorter. Sonnet 5.5's median
  selection is 280 words against the coach's 397 (t16's spec). So the coach figures only give the
  order of magnitude.
* **Sonnet 5.5 on 1.1.0** (from v1-e09-t12): a median 15% underlined at medium effort, in 2.7 underline
  spans a card. Sonnet 4.6 underlines 49%, in 6.9 spans a card. Held-out underline recall is 0.162
  against 0.424.
* **Replay is safe from the schema changes.** A cassette's key covers the prompt id, version,
  variables and the schema's dotted name (`fixture_key.py`), not the schema's content. Raising the cap
  or rewording a description leaves every committed cassette and baseline replaying.
* **The descriptions reach the provider.** Both the Bedrock router (`inputSchema`) and the Claude
  router (`json_schema`) send `model_json_schema()`, field descriptions included.

### 1. `card.markup` 1.3.0: numeric targets

* **Base: 1.1.0, the promoted and compared wording**, so that the measured difference is the targets
  and the re-prompt and nothing else (Q2). 1.2.0's changes are not carried over. It was tuned on
  Sonnet 4.6, and its dev round moved the selection prompt at the same time.
* **Removed:** "Underlining is usually less than half of the card." and "When a card would need more,
  underline longer runs." Sonnet 5.5 reads these two sentences as a ceiling.
* **Added, in concrete numbers:**
  * Underline about 35-50% of the card's words, as phrase-length fragments: most runs a few words to
    a clause (the coach's median run is about 8 words), and many of them. A long card has dozens.
  * Leave connective filler between fragments unmarked rather than underlining whole sentences.
  * Highlight about 10-20% of the words, one to four words at a time, all inside the underline. Read
    in order, the highlighted words make the claim and its reason, as 1.1.0 already says.
* **The span limit in the text** follows the cap: "at most 300 spans".
* **The last line:** "Answer by calling the tool once." is dropped. Sonnet 5.5 is called on the Claude
  API's `json_schema` path, where there is no tool; t16 drops the same line for `card.select` 1.3.0.
* **Status:** `released` and locked in `prompts/prompts.lock.json` before any recording.
  `CARD_MARKUP_VERSION` stays 1.1.0, so prod and `cut` are unchanged.

### 2. The deterministic underline-share check and one corrective re-prompt

* **The measure**, in `debate_core.evidence`, a pure function: the share of the selection's words that
  are underlined. It is measured on the answer as kept, after the snap and merge. A word counts as
  underlined when at least half its characters are, t15's word rule. The words come from
  `SnapshotWords`, as the guard counts them.
* **The band:** 25-60% inclusive, as the spec says (Q1 offers 20-65%). Inside the band, nothing
  happens.
* **Outside it, one corrective re-prompt.** This is a second `card.markup` 1.3.0 call. The template
  takes two variables that are `null` on the first call:
  * `earlier_spans`: the first answer's spans as paragraph, offsets and style, with no text;
  * `earlier_underline_percent`: the measured share as a whole number.

  A `{% if %}` block then says that the earlier markup below underlined N% of the card's words, that a
  coach underlines about 35-50%, and asks the model to mark the card up again. It is the same prompt
  id, so it takes `card.markup`'s route (Sonnet 5.5 in the candidate) and the same fail-closed guard,
  with its own one repair. It is never a `model.repair` problem. A guard problem repairs and then
  refuses the card, and a card must never be refused for its density.
* **Which answer is kept** (Q8): the re-prompt's answer when it passes the guard and its share is nearer
  the band than the first's (distance 0 inside the band). Otherwise the first answer is kept, and the
  first answer has already passed every check. When the re-prompt is unusable (`ModelOutputError` after
  its repair), the first answer is kept. Any other error, such as budget, provider or timeout,
  propagates as it does today. The rule is deterministic and adds at most one call per card.
* **Gated by version:** it runs only from `card.markup` 1.3.0
  (`MARKUP_SHARE_CHECK_FROM_VERSION = "1.3.0"` beside `MARKUP_SNAP_AND_MERGE_FROM_VERSION`). So
  1.0.0-1.2.0 behave exactly as now, every committed baseline replays unchanged, and
  `MARKUP_SNAP_AND_MERGE_REVISION` stays "1".
* **Recorded without a new report key** (t15's deviation 3: a new key stops every committed baseline
  replaying). A re-prompt is one more call in the card's `calls`, so re-prompts per card are `calls`
  minus 2 minus `repairs`. The local detail file adds each card's first share, kept share and whether
  it was re-prompted. docs/data gives the counts.
* **Tests:** fake fixtures, red first, covering:
  * a share inside the band, which makes no second call;
  * a share below and above the band, each making one;
  * the nearer answer kept, and the farther answer not kept;
  * an unusable re-prompt, which keeps the first answer;
  * 1.1.0, which never re-prompts;
  * the exact band edges.

### 3. The schema fix

* `MarkupSpan.style`'s description changes from "Underline (read aloud) or highlight (emphasised)" to
  say: highlight is the words read aloud in the round; underline is the argument around and between
  them, not read aloud.
* `SpanStyle.UNDERLINE`'s docstring changes from "Read aloud in the round" to: the words that carry the
  argument around the highlighted ones. `HIGHLIGHT`'s changes from "Emphasised within the underlined
  text" to: read aloud in the round, always inside the underline.
* **A prod effect to rule on (Q4).** The description is sent with every markup call's schema, so prod's
  Sonnet 4.6 calls on 1.1.0 send the corrected sentence from the merge on. It removes a contradiction
  with the prompt's own system text, but it is a change to what prod sends, and it is not measured. A
  replay cannot measure it, because the key ignores the schema's content. No routing, version or
  `config/promoted.yaml` changes.

### 4. `MAX_MARKUP_SPANS`: 100 to 300, fixed (Q3)

* 300 is 2.3 times the coach's largest card (133 runs). It covers the densest coach card (24.3 runs per
  1,000 characters) up to about 12,000 characters of selection.
* A limit relative to card length is not recommended. A JSON schema's `maxItems` is fixed, so a
  relative limit would be a guard check, and a guard problem repairs and then refuses the card. That
  would turn a long answer into a refusal.
* Output fits: 300 spans at about 35 tokens each is about 10,500 tokens, under the 16,384
  `max_tokens` of the Sonnet 5.5 route.
* **Effects:** prod's 4.6 calls on 1.1.0 are still told "at most 100" in their prompt, but the schema
  now accepts up to 300. An answer of 101 to 300 spans, which was repaired or refused before, now
  passes. Every committed cassette holds at most 100 spans and replays unchanged.
  `scripts/card_span_round_summary.py`'s "at limit" column reads the constant, so it would report
  earlier rounds against 300. That script is outside this task's packages (Q7).

### 5. The candidate, the recording and dev's markup route

* **The candidate:**
  * `card.select` 1.1.0 on Sonnet 5.5 (anthropic_api, effort medium), dev's select route today;
  * `card.markup` 1.3.0 on Sonnet 5.5 through a `prompt_routes: card.markup` entry: anthropic_api,
    effort medium, max_tokens 16384, timeout 600, the select route's values;
  * its repairs on the same route, by t16's "a repair goes on the route of the call it repairs".

  One candidate, at one effort. A second one (say 1.3.1) only by the PM's ruling after the dev figures.
* **Recording** (Q5). This is the operator's work, after t16 merges and this branch syncs. Dev is
  recorded once, then held-out once, each capped at $3, from the main checkout, with blocks in t12's
  form: no Wednesday, no `DEBATE_` override, a Bedrock check only if anything still routes there.
  * In record mode every call goes to the model, so the candidate's selections are a fresh Sonnet 5.5
    sample, not the hybrid's recorded ones. In t12, the two separate held-out recordings of 5.5's
    select at medium gave selection F1 0.568704 and 0.568758, so the sample is stable.
  * Estimated cost: dev $1.0-1.6, held-out $0.5-0.9. Sonnet 5.5 alone on 1.1.0 cost $0.867 and $0.68;
    the new prompt asks for about three times the underline spans, plus re-prompts.
* **The comparison** uses `scripts/compare_card_span_reports.py`: paired bootstrap by article, seed
  20261215, `--split held-out`. The baseline is Sonnet 4.6's promoted report
  `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json` (split all, snap-and-merge
  revision 1, like for like with the candidate). It reports:
  * underline recall, precision and F1;
  * highlight precision and recall;
  * selection F1 and token F1;
  * the underline ratio, by type.

  A second comparison against the hybrid (dev's current state) goes beside it. Both go in
  `docs/data/card-span-paired-comparison.md`, or a new markup page if the PM prefers.
* **The rule for dev's markup route** (Q6). Held-out macro means, read from the candidate's committed
  report against the baseline's held-out rows:

  | Case | Condition | Dev's markup |
  |---|---|---|
  | M1, move | underline recall ≥ 0.424412 (4.6's) **and** selection F1 ≥ 0.534882 (4.6's) **and** refused cards ≤ 4.6's **and** unsupported text rate 0 | `card.markup` 1.3.0 on Sonnet 5.5 |
  | M2, stay | any of those fails | unchanged: 1.1.0 on Sonnet 4.6 (the hybrid) |

  The rule reads point estimates, not intervals. On 10 held-out cards the intervals are about ±0.08
  (t15), so a rule that waits for a resolved interval would never move. The intervals are reported
  beside the figures. Underline precision and highlight do not gate, with one exception: if M1 holds
  but underline precision falls by more than 0.10, the PM rules before the move, since that is
  over-underlining.
* **The move, when M1 holds,** is one commit:
  * `config/model_routing.dev.yaml` gains the `card.markup` prompt route;
  * `config/profiles/dev.toml` sets a dev-only `card_markup_version = "1.3.0"`. The setting follows
    t16's pattern: added unset first, read where `cut` builds its `CardSelector`, in debate_cli's
    container.

  `test_dev_routing.py` computes the case from the committed reports, and a test holds the version and
  the route together: markup on 5.5 only at 1.3.0, and 1.3.0 only on 5.5. Prod routing,
  `config/promoted.yaml` and `CARD_MARKUP_VERSION` (1.1.0) are untouched in every case. Under M2,
  1.3.0, the check and the schema fix still land, and nothing in dev's or prod's cutting changes,
  apart from the schema text in Q4.

### Order of work after the ruling

1. Build on this branch, with tests red first:
   * the schema fix and the cap;
   * the share measure and the re-prompt;
   * 1.3.0 registered and locked.
2. After t16 merges into dev: `scripts/task sync`. Then add the dev-only markup setting, left unset,
   since t16 changes the same settings and container code. Run the affected set again.
3. Hand the operator the dev recording block, then, after its result, the held-out block, once.
4. Commit the replays and the comparison, apply the rule, and move dev or leave it.

`settings.py` reaches the root conftest, so after step 2 the affected set may be near the whole suite
and may meet the 600-second bound. The report will say how far it got.

## Questions for the PM

Paste-ready for the PM:

```text
v1-e09-t13 questions (session report, Proposal for the PM's ruling)

Q1. The underline-share band for the one corrective re-prompt.
  A (recommended): 25-60% as the spec says, with each card's first and kept share recorded so the
     band can be retuned from data.
  B: 20-65%.
  Measured: the coach's own cards fall outside 25-60% on 11 of 30 (8 below, mostly long cards; 3
  above) and outside 20-65% on 7 of 30. The check measures the model's share of its own, shorter
  selection, and its job is to catch Sonnet 5.5's median 15%, which both bands catch.
  Why A: it is the coach-approved band, and the kept answer is the one nearer the band, so a
  re-prompt never replaces an in-band answer.

Q2. What 1.3.0 is written from.
  A (recommended): 1.1.0's text, minus the two ceiling sentences, plus the numeric targets
     (underline 35-50% in phrase-length runs, highlight 10-20% one to four words at a time, inside
     the underline), "at most 300 spans", and no "call the tool once" line.
  B: 1.2.0's text with the same changes.
  Why A: 1.1.0 is the baseline the comparison runs against, so the difference measured is the
  targets and the re-prompt alone.

Q3. MAX_MARKUP_SPANS.
  A (recommended): 300, fixed in the schema. It is 2.3x the coach's densest card (133 runs); prod's
     4.6 on 1.1.0 is still told 100 in its prompt.
  B: relative to card length. That cannot live in a JSON schema's maxItems, so it would be a guard
     check, and a guard problem refuses the card after its repair.

Q4. The MarkupSpan.style description is sent with every markup call's schema, so prod's Sonnet 4.6
    calls on 1.1.0 send the corrected sentence ("highlight is read aloud; underline is the argument
    around it") from the merge on. It is unmeasured; replay keys are unaffected.
  A (recommended): accept. It removes a contradiction with the prompt's own text, and nothing in
     routing, versions or promoted.yaml changes.
  B: hold the description unchanged and fix only the enum docstring (the spec's fix only half done).

Q5. Recording the candidate.
  A (recommended): record both prompts fresh (select 1.1.0 + markup 1.3.0, both on 5.5 medium), dev
     once then held-out once, as t12 did. No harness change. 5.5's select at medium gave held-out F1
     0.568704 and 0.568758 in two separate recordings, so the fresh selection sample is stable.
  B: a harness option that replays card.select from the hybrid's cassettes and records only
     card.markup. It isolates markup exactly and halves the cost, but needs
     debate_core.integrations.models and scripts/run_card_span_eval.py, which t16 is also changing.

Q6. The rule for dev's markup route (held-out macro, point estimates; intervals reported).
  A (recommended): move markup to 1.3.0 on Sonnet 5.5 when underline recall >= 0.424412 and
     selection F1 >= 0.534882 (both Sonnet 4.6's, promoted report), refused cards <= 4.6's, and
     unsupported text rate 0. If underline precision then falls by more than 0.10, the PM rules first.
     Otherwise dev stays on the hybrid.
  B: require the underline recall interval to exclude a loss (lower bound >= 0). With 10 held-out
     cards (about +/-0.08 wide) this would almost never move.

Q7. Scope, the same as t16's rulings: add packages/debate_cli/src/debate_cli/container.py and
    packages/debate_cli/tests/test_cut_command.py (the dev-only card_markup_version setting, added
    unset, set only with the route under M1). Optionally add scripts/card_span_round_summary.py, so
    its "at limit" column keeps 100 for versions before 1.3.0. Recording waits for t16's merge (a
    markup repair must go on markup's route), and the setting is added after the sync.
  A (recommended): yes to both.  B: the setting only; the summary script reads 300 for every round.

Q8. Which answer is kept after a re-prompt.
  A (recommended): the re-prompt's when it passes the guard and its share is nearer the band than the
     first's; otherwise the first, which already passed every check. An unusable re-prompt keeps the
     first answer, and the card is never refused for its density.
  B: always the re-prompt's when it passes the guard.
```

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-markup-for-sonnet-5-5` (Markup for Sonnet 5.5) | Not started | Waiting on the PM's ruling of the proposal (ac1). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on by the PM before any prompt is written | NOT RUN | The proposal is above; it waits on the PM's ruling. |
| ac2: the candidate is registered and locked, recorded on dev by the operator, and compared against 4.6 on 1.1.0 by underline recall and precision and highlight, with dev's markup route moved only on the ruled rule | NOT RUN | After the ruling, the build, t16's merge and the operator's recordings. |
| Node: `uv run pytest packages/debate_core/tests -k markup` | NOT RUN | Nothing built yet. |

## Files changed

* This report only.

## Deviations from the spec

None yet. The scope additions the proposal needs are in Q5 (option B only) and Q7.

## Decisions and assumptions

* The coach figures are character shares over each golden card's `segments`, measured from the
  committed fixtures. The scratch script printed counts and case IDs only.
* The project file `platform/card-cutting-accuracy-research.md` that the spec cites is not in this
  repository or beside it, so the proposal rests on the spec's own figures, t12's report and the
  fixtures.

## Operator follow-ups

None yet. The recording blocks follow the ruling and the build, one block at a time.

## Follow-up work

None yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
