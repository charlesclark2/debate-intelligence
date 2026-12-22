# Session report: v1-e09-t18-spans-by-sentence-and-word-ids

| | |
|---|---|
| Task | `v1-e09-t18-spans-by-sentence-and-word-ids` — The model names sentences and words by id, not character offsets |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t18-spans-by-sentence-and-word-ids.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t18-spans-by-sentence-and-word-ids.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t18-spans-by-sentence-and-word-ids` |
| Session status | PARTIAL: stopped at the proposal for the PM's ruling (ac1). No code is written. <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped at the proposal, as the task asks.** The draft decision is
[ADR-0022](../adr/0022-the-model-names-sentences-and-words-by-id.md), status Proposed. The eight questions
are under [Questions for the PM](#questions-for-the-pm).

* **The offsets are a cause, now measured.** Sonnet 4.6 marks cards up in dev and prod. When it has to
  count characters, its underline edges fall on a word edge no more often than a random position would:
  0.32 of ends, against 0.34 by chance.
* **Recommended:** `card.markup` 2.0.0 names labelled sentences and numbered words, and code turns them
  into the offsets every later step already uses. `card.select` does not change.
* **Inline tags break the evidence rule.** The model would write the evidence text out.
* **The "less than half" wording should stay with `v1-e09-t26`.** The golden cards cannot judge it: they are
  underlined at about 0.41, and the coach's 24 re-underlined cards appear to be much denser.
* **Cost:** about $3, up to $4.50, for three samples of the new format. The baseline is already recorded.

No model was called. No golden card, label, prompt, routing file or promotion changed.

## What was measured

All of it is offline, from the committed golden labels and the recordings on the operator's Mac. Only
counts were printed. The scratch scripts are not committed (`/private/tmp/claude-501/s/869632333011/scratchpad/`).
The figures use today's labels, before the repair of the five held-out cards, and a prototype of the
sentence rule below.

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

## Proposal

### 1. Sentence ids

`[P7.S3]` is sentence 3 of paragraph 7. The rule is the project's own, deterministic and versioned:

| Case | Rule | In the 30 golden articles |
|---|---|---|
| Paragraph break | Always ends a sentence. One that runs over a break is two ids, and is marked with two spans, as today | 162 paragraphs start in lower case |
| Heading, list item, caption | Its paragraph is one sentence when it has no closing punctuation inside it | 673 paragraphs have no closing punctuation |
| Abbreviation, initial, `U.S.`, `et al.` | A listed abbreviation or a single initial does not end a sentence. Nor does a full stop before a lower-case word | 708 such full stops |
| Quotation | Closing quote marks and brackets stay with the sentence they close | 224 |
| Citation or note number | `[12]` or a number straight after the full stop stays with that sentence | 490 |
| Unsure | Do not split. The model can still name part of a long sentence by its words | 25 of 5,414 sentences are over 80 words |

A wrong split never misquotes. It can only make a whole-sentence mark too long or too short.

### 2. `card.select`

No change. It names whole paragraphs, and code holds the cut to paragraph edges. Sentence ids would name
positions that code then moves. They would also change selection, and so blur what this comparison measures.
The spec asks for them, so this needs a ruling (Q2).

### 3. `card.markup`: word ids against inline tags

| | Word ids (recommended) | Passage returned with inline tags |
|---|---|---|
| **The evidence rule** | Fits. A word number is a place, as a paragraph number is | **Breaks it.** The answer is the evidence text. ADR-0006 and CLAUDE.md allow offsets, ids and metadata only |
| Accuracy at best | 0.994 | 1.0, only when the text comes back unchanged |
| Input tokens | About 3 more a word, roughly 1,300 a card (estimate) | As today |
| Output tokens | About as today (640 a card), or slightly more | The whole passage and its tags, roughly 600 to 800 for a typical card and 2,500 or more for the longest recorded cut |
| Cost a card, Sonnet 4.6 | About $0.004 more than today's $0.030 | Similar for short cards, more for long ones |
| How it fails | A wrong but valid number marks the wrong word. A number out of range is caught and repaired | One changed quote mark, dash or note number fails the match, so the card is repaired or refused. Loosening the match is the fuzzy matching ADR-0006 rejected |
| The guard | Unchanged | Needs an exemption from the 12-word quotation check |

The token figures for both new formats are estimates. No tokenizer was run.

**The answer's shape:** `paragraph`, `first_sentence`, `last_sentence`, `first_word` (or null), `last_word`
(or null), `style`, `purpose`.

### 4. Short phrases

With no words given, whole sentences are marked. With words given, the mark runs from the first word to the
last, both included. So a phrase is as easy to name as a sentence, and the default is no longer a cut-off
sentence. A mark on part of a word cannot be named; code has widened those since `v1-e09-t10`.

### 5. The "less than half" wording

It stays word for word in 2.0.0, so the measured difference is the format's alone. `v1-e09-t26` then changes
the wording on the winning format.

**The golden cards would punish a denser prompt.** On them the coach underlines a median 0.41 of the card. In
the PM's audit, 96.5% of the tool's underlining was kept and 48% of the final underlining was added, so the
coach ended with about 1.9 times what the tool marked. At the typed cuts' median share of 0.35 that would be
about 0.64 of the card. That last figure is inferred: the 24 cards' own shares were not measured here. `t26`
needs to know which density is the target before it is judged.

### 6. What keeps working

| Piece | How |
|---|---|
| Verification guard | Ids become offsets first, then `markup_problems` runs as it is. The evidence is still sliced from the snapshot |
| Golden mapping | Labels stay snapshot offsets. Nothing is relabelled |
| `v1-e09-t10`'s snap and merge | The snap finds nothing to move. The merge, and the repair of a first answer that overlaps, stay the same |
| `v1-e09-t25`'s paragraph edges | They apply to the cut before markup is asked, as now. If an untyped cut of several passages breaks inside a sentence, only the words inside the cut are shown |
| `v1-e09-t13`'s share check | Stays with 1.3.x. Today it runs for every version from 1.3.0 up, so it must be told that 2.0.0 is not one |
| Committed cassettes | A new version and a new answer type have new keys. `MarkupSuggestion`'s schema is not touched, so recorded repairs still match |

### 7. New versions

`card.markup` 2.0.0, with a new answer type beside `MarkupSuggestion`. Every released version stays as it is.
2.0.0 is 1.1.0's text with only the naming changed:

* **The label paragraph:** "Each sentence starts with its label, such as [P3.S2]. Each word in it is shown
  after its number in that sentence, such as 4|treaty. The labels, numbers and bars are not part of the source."
* **The span rules:** "paragraph and first_sentence are the numbers in the label where the span starts, and
  last_sentence is the sentence it ends in. Leave first_word and last_word null to mark whole sentences. To
  mark a phrase, give first_word, its first word's number in first_sentence, and last_word, its last word's
  number in last_sentence. Both words are included."
* **Removed:** the line about starting and ending on a whole word, which the format now guarantees.
* **"By paragraph number and character offsets"** becomes "by their labels" in the two places it appears, and the
  card's passages are listed by their first and last sentence labels.

The highlight lines are unchanged.

In `debate_core.application`, where `v1-e42-t02` is also working, one file changes: `card_selection.py`.

### 8. The measurement

**Both arms mark up the same recorded cuts.** `card.select`'s answers come from `v1-e09-t17`'s three 1.4.0
samples (Sonnet 5.5, high), replayed. Selection is then identical by construction, and none of its noise is
in the result.

| Arm | Markup | Model and effort | Samples | New cost |
|---|---|---|---|---|
| Offsets (baseline) | 1.1.0 | Sonnet 4.6, which takes no effort setting | 3, already recorded by `v1-e09-t17` | $0 |
| Offsets, sentences finished in code (reference) | 1.1.0 | The same answers | 3, computed | $0 |
| Word ids | 2.0.0 | Sonnet 4.6 | 3 new | About $1 each: $3, capped at $4.50 |

* **Price basis:** the baseline's markup and repairs cost $1.08, $0.72 and $0.88 for 30 cards. Word numbers
  add about $0.12.
* **Dev's $10 a day:** all three fit in one day with over half left. Never on a Wednesday.
* **Other models** stay with `v1-e09-t26`. Sonnet 5.5 counts better but thinks first: a median 4,092 output
  tokens an answer, against 646.
* **What it can resolve:** the free fix, on the same answers, has an interval of about 0.023 either side.
  `v1-e09-t17`'s comparison, where the cuts and the answers both differed, had about 0.061. This one should fall
  between, so a real gain under about 0.03 to 0.06 may not resolve.

**Reported for every arm:** underline precision, recall and F1, with paired intervals; the end-of-sentence
rates above, for the model and the coach; refusals and repairs; dev and held-out apart; and by card type.
Highlight scores are reported only.

**The repaired golden set.** Nothing is recorded until the PM says the set is settled.

* All arms are scored on the settled labels, the baseline by replaying its recorded answers.
* A card whose article or need changes has no recorded answer. Its cut and both arms are recorded again.
* Each new report names a digest of the labels it was scored on. The comparison refuses two arms whose digests
  differ, and reads a report with none as the old set.
* **For whoever repairs the cards:** 6 of the 11 committed reports that replay today hold held-out cards, so
  they will stop reproducing. `config/promoted.yaml`'s report is on the old set too, so the promotion gate
  would compare old scores with new ones.

## Questions for the PM

**Q1. How are sentences split?**
* **A (recommended):** the project's own rule in section 1, tested against hand-written expectations.
* **B:** a library such as pysbd. It is a new dependency, and its changes would change our prompts.

**Q2. Does `card.select` change in this task?**
* **A (recommended):** no. Please amend the spec's "so select names passages from sentence to sentence".
* **B:** yes, as a new version with three samples of its own, about $3 more. Typed cuts used no counted offset
  in 140 answers, so there is little for it to fix.

**Q3. How does markup name what to mark?**
* **A (recommended):** sentence ids, with word ids for a phrase.
* **B:** inline tags. This needs ADR-0006 and CLAUDE.md changed first.
* **C:** sentence ids only. Simpler, but it cannot say the coach's phrases, and it tops out at F1 0.85.

**Q4. Where does the "less than half" wording change?**
* **A (recommended):** in `v1-e09-t26`, which then waits for this result and builds on the winning format. Before
  it is judged, please ask the coach how much of a card should be underlined, and consider scoring it on the 24
  re-underlined cards as well.
* **B:** here, as a third arm: 2.1.0, the same but for that sentence. About $3 more. Word ids against offsets
  still gives the format's effect, and 2.1.0 against 2.0.0 the wording's. The golden cards may still mark it down
  for being denser.

**Q5. Is the baseline reused or recorded again?**
* **A (recommended):** reused: `v1-e09-t17`'s three samples, scored on the settled labels. $0.
* **B:** recorded again on the same days. About $2.70. It guards against the model having changed since
  2026-12-17, which nothing suggests.

**Q6. When does dev move?**
* **A (recommended):** when all of these hold over the 30 cards, and the PM then rules:
  1. underline F1 is up, with its interval above zero;
  2. underline F1 is above the free code fix's (0.410 on today's labels);
  3. underline recall is not resolved worse;
  4. the held-out difference in underline F1 is not below zero;
  5. of stretches of 15 words or more, at most 0.55 end mid-sentence, about halfway from 0.85 to the coach's 0.29;
  6. no more cards are refused than the baseline's 3 of 90, and unsupported text is 0.
* **B:** clauses 1 and 6 only.

If only clause 1 fails because the interval spans zero, the figures come to the PM to rule on. If the ids fail, the
free code fix is the fallback to rule on.

**Q7. Is the label digest the way to keep old and repaired scores apart?**
* **A (recommended):** yes, as in section 8, with the comparison refusing a mix.
* **B:** a rule in the docs only.

**Q8. May the task touch these files?** They are outside the spec's packages.
* **A (recommended):** yes, please add them:
  * `prompts/prompts.lock.json`, to lock 2.0.0;
  * `scripts/run_card_span_eval.py`, to replay the recorded cuts while it records markup;
  * `scripts/compare_card_span_reports.py`, for the end-of-sentence rates, underline precision and the digest
    check. Underline precision is `v1-e09-t27`'s, so that task would then be done or shrink;
  * `config/profiles/dev.toml`, only if the PM rules the move.
* **B:** no. The recording then needs another task first.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `spans-by-sentence-and-word-ids` | Not started | Waits for the ruling (ac1) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal and its ADR are ruled on by the PM before any code | NOT RUN | Both are written. The ruling is the PM's |
| ac2: the ruled contract holds by tests shown failing first, and its paired comparison is in docs/data | NOT RUN | Nothing is built before ac1. The recording also waits for the golden set to be settled |
| Node: Id-based spans tests pass | NOT RUN | No code yet |

## Checks run

| Command | Result |
|---|---|
| `.venv/bin/python scripts/validate_specs.py` | OK: 773 files, 42 epics, 708 tasks, 23 releases |
| `.venv/bin/python scripts/docs_index.py --check-descriptions` | all 86 indexed documents have a description |
| `.venv/bin/python scripts/check_links.py` | OK: 4,557 links in 812 files |
| `.venv/bin/python scripts/check_command_blocks.py` | OK |

The affected set was not run: only documents changed. It runs to the end before the final report.

## Files changed

* `docs/adr/0022-the-model-names-sentences-and-words-by-id.md`: the draft ADR.
* `docs/adr/README.md`: its index row, and 0023 as the next free number.
* This report.

## Deviations from the spec

* **Select keeps its paragraph numbers in the proposal,** where the spec describes sentence ids for it. Not acted
  on: Q2 asks for the ruling.

## Decisions and assumptions

* **Which mid-sentence rate.** The PM's audit counts every stretch. This report also counts stretches of 15 words or
  more, because the coach's own phrases end mid-sentence by design.
* **The PM's audit figures are quoted, not checked.** The 85 cuts and the 24 re-underlined cards were not read here.

## Operator follow-ups

None yet. The recording commands come after the ruling, the build and the settled golden set.

## Follow-up work

* **The golden-card repair:** 6 committed reports stop reproducing, and the promotion gate needs a baseline on the
  new labels (section 8).
* **`v1-e09-t26`:** its candidates are written on offsets. If ids win, it should start from 2.0.0.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
