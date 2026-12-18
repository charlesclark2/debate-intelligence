# Session report: v1-e09-t13-card-markup-for-sonnet-5-5

| | |
|---|---|
| Task | `v1-e09-t13-card-markup-for-sonnet-5-5` — A card.markup version written for Sonnet 5.5 underlines as a coach would, or markup stays on Sonnet 4.6 |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t13-card-markup-for-sonnet-5-5.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t13-card-markup-for-sonnet-5-5.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t13-card-markup-for-sonnet-5-5` |
| Session status | COMPLETE: built, synced, recorded on dev and held-out, compared; Q6 gives case M2, so dev's markup stays on the hybrid. Goal `Succeeded` |

## Summary

**The PM ruled on the proposal on 2026-12-15** (all eight questions A, with Q6 amended on selection;
[The PM's rulings](#the-pms-rulings-of-2026-12-15)), so ac1 passes. The build is done on this branch,
with every test written red first:

* `card.markup` 1.3.0, written from 1.1.0's text with the numeric targets, released and locked;
* the underline-share measure (`debate_core.evidence.underline_share`) and, from 1.3.0, one corrective
  `card.markup` call outside 25-60%, keeping the second answer only when it is nearer the band;
* `MAX_MARKUP_SPANS` 300, and the corrected `MarkupSpan.style` description and `SpanStyle` docstrings;
* the round summary counting a round before 1.3.0 against 100 spans;
* each card's first and kept share in the local detail file.

**After the sync** (v1-e09-t16 merged as PR #1045; this branch rebased onto it), the dev-only
`models.card_markup_version` setting is added in t16's pattern, unset in every profile, refused by prod,
read where `cut` builds its `CardSelector`, with its tests red first
([The dev-only setting](#the-dev-only-markup-version-setting-after-the-sync)).

**Dev is recorded** ([The dev recording](#the-dev-recording-2026-12-15)). Every one of its 51 calls
was answered by Sonnet 5.5. Selection holds: F1 0.561 against the hybrid's 0.530 on the same cards.
1.3.0 underlines about as densely as the coach (the median card at 1.05 times the coach's share, against
the hybrid's 1.53). Underline precision is 0.482 against the hybrid's 0.391, and highlight precision
0.334 against 0.212. **Underline recall barely moves:** 0.330 against the hybrid's 0.324 and Sonnet 4.6's
0.407, and Q6 needs 0.424412 on held-out. No difference on dev is resolved. On these figures held-out was
unlikely to meet Q6.

**Held-out is recorded and Q6 gives case M2: dev's markup stays on the hybrid**
([Held-out and Q6](#held-out-and-q6-2026-12-15), [docs/data/card-span-markup-candidates.md](../data/card-span-markup-candidates.md)).
On the 10 held-out cards, paired by article, the candidate against Sonnet 4.6 on 1.1.0:

* selection F1 0.608 against 0.535 (+0.073, +0.002 to +0.155, resolved);
* underline recall 0.329 against 0.424 (-0.096, -0.214 to +0.015, not resolved);
* underline precision 0.602 against 0.435 (+0.167, +0.043 to +0.295, resolved);
* highlight precision 0.310 against 0.166 (+0.144, +0.031 to +0.279, resolved);
* highlight recall 0.242 against 0.280 (-0.038, -0.136 to +0.057, not resolved).

Q6 needs underline recall of at least 0.424412, and the candidate's is 0.328706. Its other clauses hold:
selection F1 0.608 against the floor of about 0.559, 0 refused cards, unsupported text 0. 1.3.0 brings
Sonnet 5.5 to the coach's density and above Sonnet 4.6's precision, but not to Sonnet 4.6's recall.

**One fix before held-out, a second Deviation:** the harness named the run
`…__claude-sonnet-5-5+anthropic.claude-sonnet-4-6__dev` though Sonnet 4.6 answered nothing. It named
`model.repair` by its class route, not by the route a repair is sent on. The name is now the models the
calls are sent to (`b734657`); the committed reports' names are unchanged.

**The held-out recording was run twice in one sense, and counts once.** Its first attempt stopped at dev's
$10 daily limit after 12 calls, with no report. The operator re-ran it whole with the day's limit raised
to $15 for that one command (`DEBATE_MODELS__BUDGET_USD_DAILY=15`), and agreed that the run counts as
the one held-out recording ([Decisions](#decisions-and-assumptions)).

Every acceptance criterion passes, so the Goal is `Succeeded`.

**Where to look first:**

* **Prod's Sonnet 4.6 calls change in one way from the merge on** (the PM's ruling Q4): every markup
  call's schema now says "highlight: the words read aloud in the round; underline: the argument around
  and between them, not read aloud", and allows 300 spans where it allowed 100. Prod's prompt version
  (1.1.0), its route and `config/promoted.yaml` are unchanged, and 1.1.0 still tells the model 100.
* **Two changes to `scripts/run_card_span_eval.py`, Deviations 1 and 2:** its detail row gains one key,
  so that ruling Q1's shares are recorded; and a report's name now names a repair by the route it is sent
  on. The committed reports' names are unchanged.
* **Q6's selection floor:** the ruling quotes 0.568704 as the dev hybrid's held-out selection F1, but
  that is Sonnet 5.5 alone's. The hybrid's committed figure is 0.568758. The candidate's 0.607896 clears
  either floor, so the case does not depend on which was meant.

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

## The PM's rulings of 2026-12-15

Recorded as comments in the spec, above `constraints.packages`:

* **Q1: A.** The band is 25-60%, with each card's first and kept share recorded.
* **Q2: A.** 1.3.0 is written from 1.1.0's text as proposed.
* **Q3: A.** 300, fixed in the schema.
* **Q4: A.** The corrected style description is accepted; this report names it as a change prod's 4.6
  calls carry from the merge on (Summary).
* **Q5: A.** Select 1.1.0 and markup 1.3.0 are recorded fresh on 5.5 medium, dev once then held-out
  once. No harness change to how a candidate is recorded.
* **Q6: A, amended on selection.** Dev's markup moves to 1.3.0 on Sonnet 5.5 when, on held-out:
  underline recall >= 0.424412 (Sonnet 4.6's); selection F1 no more than 0.01 below the current dev
  hybrid's 0.568704 (markup must not cost selection, which the coach weights first); refused cards <=
  Sonnet 4.6's; unsupported text rate 0. If underline precision falls by more than 0.10, the PM rules
  first. Otherwise dev stays on the hybrid. Intervals are reported beside every point estimate.
* **Q7: A.** `container.py`, `test_cut_command.py` and `scripts/card_span_round_summary.py` join the
  packages; the dev-only `card_markup_version` setting is added unset, after the sync. Recording waits
  for t16's merge.
* **Q8: A.** The re-prompt's answer is kept only when it passes the guard and is nearer the band;
  otherwise the first. A card is never refused for its density.

## What was built

### `card.markup` 1.3.0 (`prompts/card/markup@1.3.0.md`)

1.1.0's text, with these changes only:

* "Underlining is usually less than half of the card." and "When a card would need more, underline
  longer runs." are gone;
* "Underline about 35 to 50 percent of the card's words", in phrase-length fragments ("about eight
  words is typical", "often dozens on a long card"), the connecting words between fragments unmarked;
* "Highlight about 10 to 20 percent of the card's words, picked out of the underlining one to four
  words at a time", still reading as the tag's claim and its reason;
* "Give at most 300 spans in all";
* no "Answer by calling the tool once.";
* the user turn takes two more variables, `earlier_spans` and `earlier_underline_percent`, both `null`
  on the first call. When set, it ends with "An earlier markup of this card underlined N percent of the
  card's words. A coach underlines about 35 to 50 percent. Mark the card up again from the start,
  following every rule above, so that the underlining comes nearer that range.", then the spans.

Released and locked (`prompts/prompts.lock.json`, body `7564e15c…`). `CARD_MARKUP_VERSION` stays 1.1.0.

### The underline-share check (`debate_core.evidence.underline_share`, `CardSelector`)

* `underline_share(markup, selection, numbered)`: the selection's words underlined over its words; a
  word is a run of non-whitespace inside one passage, counted when at least half its characters are
  underlined (t15's rule); None for a selection with no words. `distance_from_band` is 0 inside
  25-60%, edges included.
* `CardSelector.mark_up_measured` returns a `MarkupOutcome` (the kept answer, the first and kept
  shares, whether it re-asked); `mark_up` returns its kept answer, so `cut` and `CardService` are
  unchanged. From `MARKUP_SHARE_CHECK_FROM_VERSION` (1.3.0), outside the band it calls `card.markup`
  once more with the share as a whole percent (`round`) and the kept first answer's spans (after the snap
  and merge, offsets and style only). It keeps the second answer only when the guard accepts it and its
  share is strictly nearer the band; an unusable second answer (`ModelOutputError`) keeps the first.
  Earlier versions are asked once with exactly their old variables, so every committed baseline replays
  unchanged and `MARKUP_SNAP_AND_MERGE_REVISION` stays "1".

### The schema and the cap

* `MAX_MARKUP_SPANS` 300 (`selection_contract.py`), with its reason in the docstring.
* `MarkupSpan.style`: "highlight: the words read aloud in the round; underline: the argument around and
  between them, not read aloud. Every highlight lies inside an underline."
* `SpanStyle.UNDERLINE`: "The argument the read words sit in, around and between them; not read aloud."
  `SpanStyle.HIGHLIGHT`: "Read aloud in the round; always inside the underline."

### The harness

* `scripts/card_span_round_summary.py`: `span_counts` takes the round's markup version and counts
  against 100 before 1.3.0 and 300 from it (`MARKUP_SPANS_RAISED_IN`, compared as numbers).
* `tests/evals/card_spans/runner.py` keeps the selector's `MarkupOutcome`; `CardRun.underline_share`
  holds `first`, `kept` and `reprompted`; `scripts/run_card_span_eval.py`'s detail row writes it as
  `underline_share` (`null` before 1.3.0). A re-prompt is one more call in the card's `calls`, so the
  committed report needs no new key.
* The invented world can answer 1.3.0's corrective call (`InventedCard.reprompt_underline`,
  `LD_REPROMPTED_CARD`).

### The dev-only markup version setting (after the sync)

The PM's ruling Q7, in v1-e09-t16's pattern for `card_select_version`:

* `ModelSettings.card_markup_version: PromptVersion | None`, default unset (`settings.py`), and
  `_refuse_a_card_markup_version_in_prod` beside t16's select refusal: prod names the field both ways
  (`models.card_markup_version`, `DEBATE_MODELS__CARD_MARKUP_VERSION`) and says prod marks up with the
  version `config/promoted.yaml` pins.
* `config/profiles/dev.toml`: a comment under `card_select_version` saying the setting stays unset until
  the held-out recording passes Q6, and is then set with card.markup's route. No value is set.
* debate_cli's `container.py`: `_card_markup_version`, read where `cut` builds its `CardSelector`;
  unset is `CARD_MARKUP_VERSION` (1.1.0), and a version no prompt file registers is refused before
  anything is fetched or asked.
* `test_factory.py`'s pinned list of model settings gains the name, with the same note as t16's: it says
  which version dev's cut asks, never how it is answered.

| Tests | Red (before the setting existed) | Green |
|---|---|---|
| `test_card_markup_version_setting.py` (new, 8), the three new cut tests, `test_factory.py`'s settings pin, t16's three select cut tests | 9 failed, 6 passed: pydantic refused the unknown name (`Extra inputs are not permitted`) and the pin lacked it. The six that passed hold what is already true: t16's three cut tests, the cut with no markup version marking up with 1.1.0, prod still refusing a select version, and the manifest's 1.1.0 pin | 15 passed; with the whole of the four files, `100 passed in 10.37s` |

Mutants (each alone on the committed `31e3f82`, the files restored with `git checkout HEAD --`):

| Mutant | Result |
|---|---|
| Prod's refusal not called | CAUGHT (1 failed) |
| The container ignores the setting | CAUGHT (2 failed) |
| The version not passed to the `CardSelector` | CAUGHT (2 failed) |
| No registry check before the cut | CAUGHT (`test_a_card_markup_version_no_prompt_file_registers_is_refused_before_any_fetch_or_call`) |
| Prod's refusal names the select field | CAUGHT (1 failed) |

### Evidence

Every count below is from a run on this branch; each expected value is worked out by hand from the
invented paragraphs in the test's docstring.

| Tests | Red (against a skeleton) | Green |
|---|---|---|
| `test_underline_share.py` (measure, band) | 12 failed, 3 passed: the skeleton returned 0.0 for every share and every distance, and 0 is right for the three in-band distances | 15 passed |
| `test_markup_underline_share_reprompt.py` (re-prompt) | 14 failed, 5 passed: the skeleton never re-asked, which the first call's null variables, the as-far answer, the two earlier versions and a provenance check happen to satisfy. The provenance check was then replaced by one the skeleton fails (a second answer repaired once and kept, `repair_attempted` true; it asserts four calls where the skeleton makes two) | 19 passed |
| `test_markup_contract_for_sonnet_5_5.py` (cap, wording, 1.3.0) | 5 failed, 4 passed: 301 spans was already refused at 100, and the three prompt-text tests pass because 1.3.0 had to exist for the registry to load (written before these tests) | 9 passed |
| `test_round_summary.py` (span limit by version) | 6 failed, 27 passed: the skeleton ignored the version and counted against 300, which the three 1.3.0 cases expect | 33 passed |
| `test_card_span_runner.py`, the two share tests | 2 failed (the detail had no `underline_share`); the call counts (3 and 2) already held | 2 passed |

Each red command: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <file> -q -n 0
-p no:cacheprovider`.

**Mutants** (12, each applied alone to the committed tree, its covering file run at `-n 0`, the file
restored with `git checkout HEAD --`; no Hypothesis test is involved, so agreement 8 does not arise):

| Mutant | Result |
|---|---|
| The band's low edge outside it | CAUGHT (7 failed) |
| Only a share below the band re-asked | CAUGHT (3 failed) |
| The second answer always kept | CAUGHT (2 failed) |
| A tie keeps the second answer | CAUGHT (`test_a_second_answer_as_far_from_the_band_is_not_kept`) |
| An unusable re-prompt not caught | CAUGHT (`test_an_unusable_second_answer_keeps_the_first_and_the_card`) |
| The percent floored, not rounded | CAUGHT (3 failed) |
| The earlier spans not sent | CAUGHT (2 failed) |
| The check from 1.1.0 | CAUGHT (both earlier-version cases) |
| Half a word not enough | CAUGHT |
| Highlights counted as underline | CAUGHT |
| A passage edge does not end a word | SURVIVED, then CAUGHT once the test underlined only the clipped "o" (`4c113a3`) |
| The summary's versions compared as text | CAUGHT (`1.10.0`) |

### The dev recording (2026-12-15)

The operator ran the setup and dev blocks on 2026-12-15 (a Tuesday). The three lines pasted back:
`record exit=0`, `20 cards (20 cases), 51 calls, 3 repairs, unsupported_text_rate 0.000`, and `cost
$2.1226 (252270 input, 161803 output tokens); dev macro over 20 cards: selection F1 0.561, underline
recall 0.330, read-text completeness 0.355; 0 refused`. The run also printed `structured output failed
validation` three times, as many as the run's repairs.

**Every call went to Sonnet 5.5.** This was read from the recorded cassettes' answering routes, model
ids and token counts only, in the operator's root:

| Prompt | Calls | Route | Input / output tokens | Cost at Sonnet 5.5's prices |
|---|---|---|---|---|
| card.select 1.1.0 | 20 | anthropic_api `claude-sonnet-5-5`, medium | 150420 / 6454 | $0.3654 |
| card.markup 1.3.0 | 28 (20 first, 8 re-prompts) | the same | 89184 / 134914 | $1.5275 |
| model.repair (all three of card.markup 1.3.0) | 3 | the same | 12666 / 20435 | $0.2297 |

The report's own `answered_by` is `["claude-sonnet-5-5"]`. The cost was over the $1.0 to $1.6 estimate:
1.3.0's markup answers ran to about 4800 output tokens a call.

**The replay reproduces the recording.** It was replayed offline under the name the recording was made
with, before the naming fix, with reports into a scratch folder:
`card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6__dev: this replay
reproduces the recording`. After `b734657` the same replay is named
`card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5__dev`, and its `measurements()` equal the first
replay's.

**Dev, macro over the 20 cards**, from the replayed report and the committed reports' dev aggregates:

| Who | Selection F1 | Underline P | Underline R | Underline R within the selection | Highlight P | Highlight R | Read-text completeness | Refused |
|---|---|---|---|---|---|---|---|---|
| Candidate: 1.3.0 on Sonnet 5.5 | 0.561 | 0.482 | 0.330 | 0.546 | 0.334 | 0.232 | 0.355 | 0 |
| The hybrid: 1.1.0 on Sonnet 4.6 | 0.530 | 0.391 | 0.324 | 0.632 | 0.212 | 0.219 | 0.339 | 0 |
| Sonnet 4.6 alone | 0.515 | 0.383 | 0.407 | 0.662 | 0.179 | 0.221 | 0.452 | 0 |
| Sonnet 5.5 alone on 1.1.0 | 0.534 | 0.635 | 0.157 | 0.301 | 0.520 | 0.120 | 0.220 | 0 |

**Paired, by article, seed 20261215, dev split**, from `scripts/compare_card_span_reports.py --split dev`:

| Against | Metric | Baseline | Candidate | Difference | 95% interval | Resolved |
|---|---|---|---|---|---|---|
| The hybrid | Selection F1 | 0.530 | 0.561 | +0.030 | -0.033 to +0.100 | no |
| The hybrid | Underline R | 0.324 | 0.330 | +0.006 | -0.115 to +0.137 | no |
| The hybrid | Underline F1 | 0.324 | 0.335 | +0.012 | -0.066 to +0.094 | no |
| Sonnet 4.6 | Selection F1 | 0.515 | 0.561 | +0.046 | -0.037 to +0.130 | no |
| Sonnet 4.6 | Underline R | 0.407 | 0.330 | -0.076 | -0.224 to +0.070 | no |
| Sonnet 4.6 | Underline F1 | 0.339 | 0.335 | -0.003 | -0.076 to +0.074 | no |

**Underline density, the median card:** the coach underlines 0.416 of the selection. The candidate
underlines 0.395, 1.049 times the coach's share on the same card. The hybrid underlines 0.496 (1.527
times) and Sonnet 4.6 alone 0.535 (1.446 times).

**The share check (Q1), from the local detail, as counts:**

* First answers: median share 0.280. 8 of 20 were below 25%, 12 inside the band, none above.
* All 8 were re-asked, and all 8 second answers were nearer the band and kept. 6 of them land inside
  25-60%; 2 stay below.
* Kept answers: median 0.377. 18 of 20 are inside the band and 2 below.
* The re-asked cases: ld-009, pf-004, pf-011, pf-024, pf-026, pf-027, policy-003, policy-014.

**What it says.** 1.3.0 more than doubles Sonnet 5.5's own underline recall on 1.1.0 (0.157 to 0.330),
at near the coach's density and with better precision than either 4.6 arm. But within the selection it
finds fewer of the coach's underlined words than 4.6 (0.546 against 0.662). At the same density, it
underlines different words from the coach more often than 4.6 does. Q6's recall bar is 4.6's, so dev
predicts M2. The rule is read on held-out, and Q5 rules one held-out recording.

### Held-out and Q6 (2026-12-15)

**The first attempt stopped.** It printed `stopped: BudgetExceededError: model call to claude-sonnet-5-5
refused: the per-day budget is $10.0000, $9.8328 is already spent or held, $0.1672 remains, and this
call could cost up to $0.4420`, then `record exit=2`. The month stood at $20.1149 of a $48.3871
allowance. Before the stop it had recorded 12 calls into the root (5 card.select, 7 card.markup), and it
wrote no report.

**The override.** The settings document that an operator may raise `models.budget_usd_daily` through
`DEBATE_MODELS__BUDGET_USD_DAILY` on their own machine (`DAILY_BUDGET_BACKSTOP_USD`'s docstring). I
checked offline that the harness's settings, with its own `--max-cost` override, read daily 15.0,
monthly 100.0 and per run 3.0. The block set the variable on the recording command only, so its check
for `DEBATE_` overrides exported in the shell still ran. The day could not pass $12.83.

**The run.** The operator ran it at about 22:45 on Tuesday 2026-12-15. It printed: `structured output
failed validation` once, then `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5__held-out: 10
cards (11 cases), 26 calls, 1 repairs, unsupported_text_rate 0.000`, then `cost $1.3457 (249103 input,
84753 output tokens); held-out macro over 10 cards: selection F1 0.608, underline recall 0.329, read-text
completeness 0.355; 0 refused`, then `record exit=0`.

**Replays** (offline, reports into a scratch folder):

* `--split held-out`: `this replay reproduces the recording`.
* `--split all`: `30 cards (31 cases), 77 calls, 4 repairs, unsupported_text_rate 0.000`, `cost $3.4683`,
  and `answered_by` `["claude-sonnet-5-5"]`. It is committed as
  `tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json` and
  `.md`, and listed in `COMMITTED_REPORTS_REPRODUCE`.

**The comparisons**, every metric with its interval, are in
[docs/data/card-span-markup-candidates.md](../data/card-span-markup-candidates.md). They are paired by
article, seed 20261215, held-out, against Sonnet 4.6 on 1.1.0 and against the hybrid.
`compare_card_span_reports.py` prints intervals for selection F1, underline recall and underline F1. For
underline precision, highlight precision and recall, underline recall within the selection and read-text
completeness, a scratch script ran the same `compare_reports` with its metric list widened. The script
itself is unchanged.

**The share check on held-out:**

* First answers: 5 of 10 below 25%, 5 inside, 0 above; median 0.229.
* All 5 below were re-asked and their second answers kept; 3 land inside the band.
* Kept answers: median 0.303.
* The re-asked cases: ld-007, pf-001, pf-014, pf-021, policy-002/policy-016.

**Q6 applied:**

| Clause | Needed | Candidate | Holds |
|---|---|---|---|
| Underline recall at least Sonnet 4.6's | ≥ 0.424412 | 0.328706 | **no** |
| Selection F1 no more than 0.01 below the dev hybrid's | ≥ 0.558758 (or 0.558704 on the ruling's quoted figure) | 0.607896 | yes |
| Refused cards no more than Sonnet 4.6's | ≤ 0 | 0 | yes |
| Unsupported text rate | 0 | 0 | yes |
| Underline precision down by more than 0.10 (the PM rules first) | | up 0.167 | does not arise |

**Case M2.** Dev's routing file gets no card.markup route, and `models.card_markup_version` stays unset.
`tests/evals/card_spans/test_dev_routing.py` gains two tests:

* `test_the_committed_held_out_figures_put_card_markup_1_3_0_in_case_m2` reads every clause from the
  committed reports.
* `test_under_case_m2_dev_marks_up_as_the_hybrid_does` holds dev's routing and profile to that case.

Each was shown failing on a planted M1 move, applied alone to the committed `9289804` and restored with
`git checkout HEAD --`:

* `card_markup_version = "1.3.0"` in dev.toml: 1 failed, the M2 test.
* A card.markup route on Sonnet 5.5 in dev's routing file: 4 failed, the M2 test and t16's three
  markup-and-repair route tests.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-markup-for-sonnet-5-5` (Markup for Sonnet 5.5) | Done | Built and tested; its test command passes. Recorded on dev and held-out, compared, and Q6 applied: case M2, dev's markup unchanged. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on by the PM before any prompt is written | PASS | The proposal was committed (`898bdf8`) before any prompt; the PM's rulings of 2026-12-15 are in the spec (`54f73ad`) and above; the prompt came after (`97363ab`). |
| ac2: the candidate is registered and locked, recorded on dev by the operator, and compared against 4.6 on 1.1.0 by underline recall and precision and highlight, with dev's markup route moved only on the ruled rule | PASS | Registered and locked (`test_card_markup_1_3_0_is_registered_released_and_locked`). The operator recorded dev and held-out once each on 2026-12-15, and both replays reproduce. Compared against Sonnet 4.6 on 1.1.0 by underline recall, precision and F1, highlight precision and recall, and selection F1, every metric with its paired interval ([docs/data/card-span-markup-candidates.md](../data/card-span-markup-candidates.md)). Q6 applied from the committed reports: case M2, so dev's markup route did not move (`test_dev_routing.py`, `10 passed`). |
| Node: `uv run pytest packages/debate_core/tests -k markup` | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests -k markup -q -n 4` → `185 passed in 33.35s` before the sync; `210 passed in 8.77s` after it and the setting |

Checks after the sync and the setting (after the last code change, `31e3f82`): see
[Checks after the sync](#checks-after-the-sync). The table below is the run before the sync (after
`4c113a3`), kept as it was:

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit**, so the rest is left to the pull request's `ci` (the second of the two cases agreement 10 names; the branch touches no shared test ground). `846 of 846 test files (100.0%) chosen in 27.6 s from 17 changed files`: `SpanStyle`'s docstrings are in `debate_core/domain/enums.py`, which `debate_core.domain` imports, so every test file is reached. The `not slow` pass reached 98% with no failure and no error; the slow pass was not reached. The machine's load was 12 to 16 from other work during the runs after it. |
| The parts the change reaches most directly, by name: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans tests/specs tests/architecture packages/debate_cli/tests/test_cut_command.py -q -n 8 -m "not slow and not live"` | `653 passed in 16.91s` |
| Same, `packages/debate_core/tests/integrations/models` | `682 passed in 3.60s` |
| Same, `packages/debate_core/tests/application/test_card*.py` and `test_markup*.py` | `125 passed in 5.91s` |
| Same, `packages/debate_core/tests/evidence packages/debate_core/tests/domain packages/debate_core/tests/integrations/models/test_prompt_lock.py packages/debate_core/tests/application/test_card_service.py` (`-n 6`) | `3357 passed in 16.73s` |
| Same, `tests/integration/test_e2e_failures.py tests/smoke/test_cut_smoke.py tests/smoke/test_cli_smoke.py` (`-m "not live"`, slow included) | `38 passed in 16.83s` |
| Slow tests of the card files: `tests/evals/card_spans packages/debate_core/tests/evidence packages/debate_cli/tests/test_cut_command.py -m slow` | `1 skipped`: the LibreOffice renderer check, one of the four left to validate-dev |
| `uv run --frozen ruff format --check .` | `2352 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4218 relative links and anchors in 760 Markdown files` |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 773 shell code blocks in 293 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |

### Checks after the sync

After the sync onto dev with v1-e09-t16 (PR #1045) and the setting (`31e3f82`):

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit** (`hard_stop: stopped the run at its 600-second limit`), so the rest is left to the pull request's `ci`: the second of the two cases agreement 10 names, since the branch touches no shared test ground. `851 of 851 test files (100.0%) chosen in 28.1 s from 23 changed files`: `settings.py` reaches the root conftest and `enums.py` every file. On 11 workers over 25833 items, the `not slow` pass reached 96% with no failure and no error. The slow pass was not reached. The machine's load was 5 to 7 at the start. |
| By name, what the setting and the sync reach: `test_doctor.py`, `test_container_factories.py`, `test_version.py`, `test_settings.py`, `test_settings_environments.py`, `test_dev_routing.py`, `tests/smoke/test_cut_smoke.py`, `test_cut_command.py`, both version-setting files, `packages/debate_core/tests/integrations/models`, the re-prompt tests (`-n 6 -m "not live"`) | `1046 passed in 31.64s` |
| `tests/evals/card_spans` (`-n 6 -m "not live"`) | `266 passed in 5.14s` |
| `uv run --frozen ruff format --check .` | `2364 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run --frozen pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4231 relative links and anchors in 767 Markdown files` |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 780 shell code blocks in 299 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |

### Final checks, after held-out (on `9eab3d9`)

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit** again, so the rest is left to the pull request's `ci`: the second case of agreement 10, since the branch touches no shared test ground. `851 of 851 test files (100.0%) chosen in 28.9 s from 27 changed files`. On 11 workers over 25843 items, the `not slow` pass reached 96% with no failure and no error. The slow pass was not reached. The load was 3 to 5 at the end. |
| `tests/evals/card_spans` by name (`-n 6 -m "not live"`), after the report was listed | `275 passed in 5.96s` |
| `tests/evals/card_spans/test_dev_routing.py` | `10 passed in 0.33s` |
| `uv run --frozen ruff format --check .` | `2366 files already formatted` |
| `uv run --frozen ruff check .` | `All checks passed!` |
| `uv run --frozen lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `uv run --frozen python scripts/check_thin_handlers.py` | `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run --frozen pyright` (whole project) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4237 relative links and anchors in 769 Markdown files` |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 781 shell code blocks in 301 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` |

## Files changed

* **`prompts/`**: `card/markup@1.3.0.md` (new), `prompts.lock.json` (1.3.0 locked).
* **`debate_core.evidence`**: `underline_share.py` (new); `selection_contract.py` (300 spans, the
  `style` description).
* **`debate_core.domain`**: `enums.py` (`SpanStyle`'s docstrings).
* **`debate_core.application`**: `card_selection.py` (`mark_up_measured`, `MarkupOutcome`,
  `MARKUP_SHARE_CHECK_FROM_VERSION`).
* **`packages/debate_core/tests`**: three new test files (the measure, the re-prompt, the contract).
* **`scripts/`**: `card_span_round_summary.py` (the limit by version); `run_card_span_eval.py` (one
  detail key; Deviations).
* **`tests/evals/card_spans/`**: `runner.py`, `invented_corpus.py` and the two test files.
* **`plan_specs/`**: this task's spec (the rulings, the packages).
* **After the sync:** `debate_core.application` `settings.py` (the setting and prod's refusal);
  `config/profiles/dev.toml` (a comment, no value); debate_cli's `container.py`
  (`_card_markup_version`); `packages/debate_cli/tests/test_cut_command.py` (three tests);
  `packages/debate_core/tests/application/test_card_markup_version_setting.py` (new);
  `packages/debate_core/tests/integrations/models/test_factory.py` (the settings pin).
* **After held-out:** `tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json`
  and `.md` (new); `docs/data/card-span-markup-candidates.md` (new); `tests/evals/card_spans/test_card_span_runner.py`
  (the report listed); `tests/evals/card_spans/test_dev_routing.py` (Q6's two tests).
* **After the dev recording:** `scripts/run_card_span_eval.py` (`stem_model`, public, names a repair by
  the route it is sent on; Deviation 2) and `tests/evals/card_spans/test_card_span_runner.py` (two tests,
  eight cases).

## Deviations from the spec

1. **`scripts/run_card_span_eval.py` is changed by one key**, outside the packages the PM's ruling Q7
   named. Ruling Q1 records each card's first and kept share, and the local detail file is written by
   that script's `_detail_row`, so it gains `underline_share` (`first`, `kept`, `reprompted`; `null`
   before 1.3.0). Nothing else in the script changes, and Q5's ruling (record the candidate fresh, no
   harness option to replay `card.select`) holds. Added to the spec's packages with a comment saying it
   is the session's addition, for the PM to confirm. t16 changes the same script elsewhere
   (`_write_detail`, the folder checks), not this function.

2. **`scripts/run_card_span_eval.py`'s report name changes for one case** (`b734657`), found in the dev
   recording. `stem_model` named `model.repair` by `prompt_routes.get("model.repair", route)`, the class
   route. Since v1-e09-t16 a repair is sent on the route of the call it repairs (`held_to`). The
   candidate puts both card prompts on Sonnet 5.5, so its name said `+anthropic.claude-sonnet-4-6`
   though 4.6 answered nothing. The name is now built from `held_to`'s routes, for the two card prompts
   and for a repair of each.
   * The committed reports' names, the hybrid's and t16's `@high` ones, are unchanged:
     `tests/evals/card_spans` passes whole (274), with its tests of every committed report.
   * Red first: 3 of 8 new cases failed on the name, and the 5 whose names must not change passed. The
     function was first made public with its behaviour unchanged, so the red run failed for the name and
     not on an import.
   * One mutant, repairs left out of the name, was CAUGHT.
   * Every test file that imports the script passes: `tests/evals/card_spans` (`274 passed in 6.20s`), and
     `tests/scripts/test_compare_evals.py` with `tests/scripts/test_run_card_span_eval_claude_routes.py`
     (`74 passed in 1.55s`). Afterwards `ruff format --check`, `ruff check`, whole-project `pyright` (0
     errors) and `validate_specs` passed. The affected set was not run again: it ran after the sync,
     and this change reaches only those files.
   * The file is in the spec's packages (Deviation 1); this is a second change to it, for the PM to
     confirm.

## Decisions and assumptions

* The coach figures are character shares over each golden card's `segments`, measured from the
  committed fixtures. The scratch script printed counts and case IDs only.
* The project file `platform/card-cutting-accuracy-research.md` that the spec cites is not in this
  repository or beside it, so the proposal rests on the spec's own figures, t12's report and the
  fixtures.
* **The percent given to the model** is `round(100 * share)`, Python's rounding; a share of 1/11 is sent
  as 9.
* **"Nearer the band" is strict.** A second answer exactly as far from the band as the first is not kept
  (ruling Q8 says nearer).
* **The re-prompt's spans are the kept first answer's**, after the snap and merge: what the card would
  have been cut with.
* **Errors other than `ModelOutputError`** on the second call (a budget refusal, a provider outage) are
  raised as from the first call. The proposal said so, and ruling Q8 is about an unusable answer.
* **The held-out recording counts once, though its first attempt made 12 calls.** That attempt stopped
  at dev's daily limit with no report, and its answers were never read. Record mode always calls the
  model and overwrites a cassette with the same request, so the second run re-asked those 12 calls. The
  operator agreed on 2026-12-15 that the second run is the one held-out recording; this is for the PM to
  confirm against the spec's "recording held-out more than once per candidate". 6 markup answers from the
  first attempt have requests the second run did not repeat, so they stay in the local cassette folder.
  No replay reads them: the root holds 83 answers and the split-all replay reads 77.
* **The daily limit was raised for one command only**, to $15, by the operator's decision, through the
  documented variable on the command line. No committed budget changed, and the monthly $100 held.
* **The session's replays wrote their local detail into the operator's root** (`detail/` beside the
  recordings), as the harness does by default. Their reports went to a scratch folder, and only the
  split-all report was committed.
* **The sync rebased this branch**, so the commits the sections above name were rewritten: the
  proposal is `898bdf8` (was `4ae28f7`), the rulings `54f73ad` (`ad0f64e`), the prompt `97363ab`
  (`84fdebe`), the round summary `386ab36` (`e8b7bf3`), the detail share `e1ca952` (`a87afa1`), the
  sharpened test `4c113a3` (`6254d8e`), the report `7b9d260` (`4ce320a`). The PM review keeps the old
  ones.
* **The recording blocks have no Bedrock check.** In the candidate's routing copy both card.select and
  card.markup have a prompt route on anthropic_api, and since t16 a `model.repair` call takes the route
  of the call it repairs (`routed_prompt_id`), so no call of the run reaches Bedrock. The harness still
  builds a Bedrock router for the file's task classes, and building it asks for no credentials.
* **The candidate's routing copy puts card.select back at effort medium.** Dev's routing file now has
  card.select at high (t16, the PM's provisional ruling); ruling Q5 records select 1.1.0 at medium, so
  that the candidate differs from the hybrid in markup only. The setup block's `sed` changes that one
  line, and the copy is printed to show it.
* **For the PM, before Q6 is applied:** dev now cuts with card.select 1.2.0 at high. If 1.3.0 meets Q6,
  moving dev's markup would put it beside a select version and effort it was not recorded with. The rule
  reads the candidate against the hybrid, as ruled; whether dev then needs a recording of the combination
  is the PM's call when the figures are in.
* **Two pyright errors in `tests/evals/card_spans/runner.py`** (line 265, `ParagraphRun.start` and
  `.end`) are on a line this task did not change; `tests/evals` is outside pyright's include list, so CI
  does not check it. Left alone.

## Operator follow-ups

**Nothing is outstanding.** The operator ran the setup, the dev block and the held-out block on
2026-12-15. The held-out block's first run stopped at the daily limit, and it was re-run with the
override below ([Held-out and Q6](#held-out-and-q6-2026-12-15)). The blocks are kept as they were run.

The held-out block as re-run, with the day's limit at $15 for this one command:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t13-card-markup-for-sonnet-5-5; D=${HOME}/.debate-intelligence/t13-markup-1.3.0-sonnet-5-5-medium; DEBATE_MODELS__BUDGET_USD_DAILY=15 uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.1.0 --markup-version 1.3.0 --routing-file ${D}/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

The blocks as first handed over:

**The recordings of ruling Q5:** card.select 1.1.0 and card.markup 1.3.0, both on Sonnet 5.5 at effort
medium, recorded fresh, dev once and then held-out once. There are three blocks: a setup, run once; the
dev recording; and, only after dev's result is back and read, the held-out recording. Each recording:

* runs from the main checkout, so the Claude API key in its `.env` is read and never copied, with this
  worktree's harness;
* stops before any call on a Wednesday or in a shell with a `DEBATE_` override;
* needs no AWS session: every call goes to the Claude API (Decisions and assumptions);
* is capped at $3 by `--max-cost`, under dev's $10 a day.

**What each run costs:** about $1.0 to $1.6 and 8 to 25 minutes for dev, and about $0.5 to $0.9 and 4 to
12 minutes for held-out. Sonnet 5.5 alone on 1.1.0 cost $0.867 and $0.68. 1.3.0 asks for about three
times the underline spans, and a card outside 25-60% gets one more markup call.

**What success looks like:** `record exit=0` after two lines: the counts line, and the line giving the
cost and the split's selection F1, underline recall and read-text completeness. Paste those three lines
back. A run that stops prints one `stopped:` line and exits 2; paste that instead. Never paste the
detail files: they hold card text.

### Setup, once (a few seconds)

This makes a copy of dev's routing file outside every checkout, in
`~/.debate-intelligence/t13-markup-1.3.0-sonnet-5-5-medium/`, with the pricing file beside it. In the
copy, card.select's effort is set back to medium and a `card.markup` prompt route is added on Sonnet
5.5, at the select route's values. It prints `card.select: anthropic_api claude-sonnet-5-5, effort
medium` and the same for `card.markup`. Running it twice gives the same file.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t13-card-markup-for-sonnet-5-5 && D=${HOME}/.debate-intelligence/t13-markup-1.3.0-sonnet-5-5-medium && mkdir -p ${D} && cp config/model_pricing.yaml ${D}/model_pricing.yaml && sed "s/^    effort: high$/    effort: medium/" config/model_routing.dev.yaml > ${D}/routing.yaml && printf '  card.markup:\n    provider: anthropic_api\n    model_id: claude-sonnet-5-5\n    max_tokens: 16384\n    timeout_seconds: 600\n    effort: medium\n' >> ${D}/routing.yaml && uv run --frozen python -c 'import sys; from pathlib import Path; from debate_core.integrations.models.routing_policy import RoutingPolicy; from debate_core.domain.model_contracts import TaskClass; policy = RoutingPolicy.load(Path(sys.argv[1])); [print(f"{prompt}: {route.provider.value} {route.model_id}, effort {route.effort.value if route.effort else None}") for prompt in ("card.select", "card.markup") for route in [policy.for_prompt(prompt).route_for(TaskClass.COMPLEX_REASONING)]]' ${D}/routing.yaml
```

I checked this offline in a scratch folder. The copy differs from dev's file in two places: card.select's
effort line, now medium, and the added card.markup route. It prints the two lines above. I then ran the
dev command's shape in replay mode against that empty root. It loaded the corpus, the split, both
versions and the routing copy, and stopped at `no cassettes for the complex_reasoning route …: record
them first`.

### Dev, once

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t13-card-markup-for-sonnet-5-5; D=${HOME}/.debate-intelligence/t13-markup-1.3.0-sonnet-5-5-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split dev --select-version 1.1.0 --markup-version 1.3.0 --routing-file ${D}/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### Held-out, once, only after dev's result is back

Dev's result is back and read ([The dev recording](#the-dev-recording-2026-12-15)), and the block
below is now the one to run. Since `b734657` its lines name the run
`card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5__held-out`, with no `+anthropic.claude-sonnet-4-6`.
Expect about $1.0 to $1.3 and 4 to 15 minutes: dev cost $2.12 for twice the cards. Dev's settings refuse
past $10 in a day, so add whatever else ran on dev that day. The block refuses a Wednesday, so run it
before midnight on a Tuesday or from Thursday on. Run it once: the spec allows
held-out once per candidate. It records into the same root as dev, so that `--split all` replays from
one root. If it fails, paste the failure and wait; it is not run again.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t13-card-markup-for-sonnet-5-5; D=${HOME}/.debate-intelligence/t13-markup-1.3.0-sonnet-5-5-medium; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split held-out --select-version 1.1.0 --markup-version 1.3.0 --routing-file ${D}/routing.yaml --cassettes ${D}/cassettes --detail ${D}/detail; echo "record exit=$?"; fi
```

### After the recordings: the session's own steps

These are not handed over. They are offline replays and reads of the local root, seconds each.

1. Replay each split against its recording, then commit the `--split all` replay as
   `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json`.
2. Read each card's first and kept underline share from the local detail, as counts and case IDs only.
3. Run `scripts/compare_card_span_reports.py --split held-out` against two baselines:
   * Sonnet 4.6's promoted report, on underline recall, precision and F1, highlight, and selection F1;
   * the 1.1.0 hybrid.

   Put both comparisons into docs/data, with the interval beside every point estimate.
4. Apply Q6. Under M1, unless the precision clause sends it to the PM first, move dev's markup in one
   commit: card.markup's prompt route in `config/model_routing.dev.yaml`, `card_markup_version =
   "1.3.0"` in dev.toml, and `test_dev_routing.py` holding the version and the route together. Under
   M2, nothing in dev's cutting changes.

## Follow-up work

* **A markup candidate aimed at recall, if the PM wants Sonnet 5.5 markup at all.** 1.3.0 fixed the
  density, but within the selection Sonnet 5.5 finds fewer of the coach's underlined words than
  Sonnet 4.6 (held-out 0.485 against 0.600). The first answers still fall under 25% on a third to a half
  of the cards. Two candidates would each need a new task, with held-out once each: effort high, or a
  1.3.1 that names what to underline inside each selected passage (the claim's warrant and the impact
  words). Neither is proposed here.
* **`compare_card_span_reports.py` prints intervals for three metrics.** Q6's "intervals beside every
  point estimate" needed a scratch widening for underline precision, highlight and read text. Adding
  those to `PAIRED_METRICS` (with a highlight-free card's `None` excluded) would make it the script's own
  table.
* **The six left-over answers** in the operator's local root can be deleted by hand. Nothing reads them.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (ac1 and the build; the sync, the dev setting and ac2's recordings are next, so no pull request yet)

**Reviewed by / date:** PM, 2026-12-15 (Chicago)

**Notes:**

* Checked against the worktree: clean tree, seven commits after the start; ac1's order holds (proposal `4ae28f7`, rulings `ad0f64e`, prompt `84fdebe`). Every changed path is in the amended packages. No live model call; prod's route, `CARD_MARKUP_VERSION` and `config/promoted.yaml` unchanged.
* The build matches the rulings: 1.3.0 from 1.1.0's text with the numeric targets, the underline-share measure and one corrective re-prompt in the 25-60% band, the answer nearer the band kept and a card never refused for density, 300 spans, the corrected style wording (prod's 4.6 calls carry it from the merge on, as ruled in Q4), each card's first and kept share in the detail.
* Deviation 1 CONFIRMED: `scripts/run_card_span_eval.py`'s one detail key stays in the packages. Expect it to meet t16's changes to the same script at the sync.
* Decisions accepted, including strict "nearer" and other errors on the second call raised as from the first.
* The affected set stopped at 600 s at 98% of the not-slow pass with no failure (every file reached via `enums.py`); the directly reached parts pass by name. Left to CI, as the report says. Run it again after the sync.
* Next, in order: t16 merges; `scripts/task sync`; the dev-only `card_markup_version` setting, unset, red first; the affected set again; the operator's two recording blocks, one at a time; the comparison into docs/data and Q6's rule applied; then a later review and plain `scripts/task pr`.
* The two pyright errors in `tests/evals/card_spans/runner.py` join the existing follow-up to put the eval files under pyright's include (E41, P3).

**Verdict:** ACCEPTED (final)

**Reviewed by / date:** PM, 2026-12-15 (Chicago)

**Notes:**

* Q6 applied correctly: case M2, so dev's markup stays on the hybrid. Either selection floor (0.568758 or the ruling's quoted 0.568704) gives the same case.
* Deviation 1 stays CONFIRMED. Deviation 2 CONFIRMED: `stem_model` names a repair by the route it is sent on.
* The held-out rerun counts as the one held-out recording: the first attempt stopped at the daily limit with no report, and its answers were never read. The one-command $15 daily override is accepted.
* The affected set stopped at 600 s at 96% of the not-slow pass with no failure; the rest is left to CI.
* Follow-ups for the next PM batch:
  * a recall-aimed markup candidate (effort high, or 1.3.1 naming what to underline in each passage), held-out once each, only if the PM files it;
  * `PAIRED_METRICS` widened to underline precision, highlight and read text;
  * the two `runner.py` pyright errors stay with the E41 P3 follow-up.
