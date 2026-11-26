# Session report: v1-e32-t66-a-block-is-classified-from-its-tags-in-order

| | |
|---|---|
| Task | `v1-e32-t66-a-block-is-classified-from-its-tags-in-order` — A block of cards the matcher left unplaced is classified as a whole from its tags in order, scored on the coach's labels |
| Spec | [`plan_specs/v1/e32-argument-landscape/t66-a-block-is-classified-from-its-tags-in-order.yaml`](../../plan_specs/v1/e32-argument-landscape/t66-a-block-is-classified-from-its-tags-in-order.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t66-a-block-is-classified-from-its-tags-in-order` |
| Session status | PARTIAL: the proposal is measured and written, and the session has stopped for the PM's ruling (step 2 of the PM's rewritten premise of 2026-11-25). No code was written. The Goal stays InProgress <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The PM's ruling of 2026-11-25 rewrote this task's premise (Deviation 1), and the session followed it to its
stop line. The deliverable is the proposal below. It carries:
* the block's definition, with counts;
* the prompt, a new id `landscape.classify_block` 1.0.0, drafted in full;
* the batch shape;
* the cost of one first-sample record run at `config/model_pricing.yaml`'s prices;
* how a block's answer is scored per card;
* where `ClassificationKey` gains the model.

**The block is t65's deciding section**, measured with t65's own code. The count script imports
`scripts/count_block_inheritance.py`'s `read_cards` and `block_members(level="nearest", placed="counted")`, and it
reproduces t65's published totals exactly. Where no section over a card holds a placed card, the proposal
falls back to the whole document. The first sample's 47 labelled cards come out as:
* 4 placed by their headings;
* 43 left for review, each in a block of its own: 30 with a deciding section, 13 with none.

**Cost of one first-sample record run on `deep_audit` (Claude Sonnet 4.6):**
* **Every card of each block that is left for review asked (recommended):** about **$2.47**, or $4.95 if every
  call needed a repair. That is 43 blocks showing 998 cards, 693 cards asked, in 37 calls.
* **Only the labelled cards asked:** about **$0.25**, in 3 calls.

No model, network or AWS call was made. The holdout was not read: neither its labels nor its rows file was
opened. Nothing was committed but this report. The relay prompt for the PM is at the end of
[Decisions and assumptions](#the-relay-prompt-for-the-pm).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-block-is-classified-from-its-tags-in-o` (Block classification) | NOT STARTED | Waiting for the PM's ruling on the proposal (ac1). The rewritten premise's step 3 builds only what one first-sample record run needs, after the ruling. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on by the PM before code | NOT RUN (waiting) | The proposal and the relay prompt are below. No code was written. |
| ac2: the holdout's per-card score is recorded against 0.85, scans clean, on by default only if met | NOT RUN | Under the rewritten premise, the holdout is read only if a first-sample round reaches 0.85 (step 4). Nothing has been recorded yet. |
| Node criterion: `uv run pytest packages/debate_core/tests -k "block and classif"` | NOT RUN | There are no tests yet: nothing is built before the ruling. |

## Files changed

* `docs/session-reports/v1-e32-t66-a-block-is-classified-from-its-tags-in-order.md`: this report, with the
  proposal and its counts.

Nothing else. The draft prompt is quoted below rather than committed under `prompts/`, so no prompt file goes
in before the ruling. The two measurement scripts are in the session's scratchpad (Deviation 3).

## The measurement (2026-11-25, read-only, counts only)

What was read: hspolicy26 at snapshot 2026-11-03 from this Mac's store, version directory
`2026.10.27-docx-7`, taxonomy `policy-2026-27-nhi` 1.5.1, the coach's overrides, no cache and no model. That is
3,825 sources. The first sample is `v1-e32-t21`'s rows file and the coach's labelled CSV. The CSV was read only
to know which rows are labelled, through the same reader t65 used (`read_coach_sample`, refusing a rows file
marked holdout). No label was used or printed.

* **The count script** was run twice, with identical counts: 102.0 s and 108 s wall-clock, each bounded by
  `scripts/hard_stop.py 115`.
  * It places every card with the matcher, exactly as t65's script does.
  * Each card left for review gets its deciding section from `block_members(card, ..., "nearest", "counted")`.
  * Each first-sample block is rendered as the draft prompt input, scrubbed as the per-card stage scrubs
    (`card_tag` for tags, `normalize_source_heading` then `sent_headings` for headings), only to count its
    characters.
* **The calibration script** rendered every kept `landscape.classify_position` cassette's recorded variables
  with the prompt registry and paired the characters with the recorded tokens. It read character and token
  counts only, and took 1 s. Holdout recordings (taxonomy 1.5.1) sit in the same cassette directories, so their
  counts were read too: answer counts, characters and tokens only, never an answer. Only the first sample's own
  recordings were used for the fit (Deviation 4).

### The cross-check against t65

| | t65's data document | This count |
|---|---|---|
| Cards | 126,681 | 126,681 |
| Counted / keyword / decided / unplaced | 64,661 / 1,329 / 4,888 / 55,803 | 64,661 / 1,329 / 4,888 / 55,803 |
| Left for review | 57,132 | 57,132 |
| With a deciding section (nearest, counted): agree + disagree | 15,673 + 25,180 = 40,853 | 40,853 |
| Nothing placed in any section over the card | 16,279 | 16,279 |

### Blocks across hspolicy26

A block is the cards in file order whose raw heading path starts with the deciding section's path.

| | Deciding section | Fallback: the document | Fallback: the card's own section |
|---|---|---|---|
| Cards left for review covered | 40,853 | 16,279 | 16,279 |
| Blocks | 3,962 | 979 | 3,176 |
| Cards per block: mean, median, p90, max | 24.4, 22, 44, 139 | 18.2, 17, 29, 78 | 5.3, 4, 12, 37 |
| Cards asked per block (left for review): mean, median, p90, max | 10.3, 9, 21, 53 | 16.6, 16, 27, 72 | 5.1, 3, 12, 37 |
| Blocks of one card | 0 | 10 | 861 |
| Blocks in more than one stretch of the file | 19 | 0 | 43 |

* **Where the deciding section is:** for 29,726 cards a section further out than the card's own; for 10,990
  the document itself (some card anywhere in the file is placed, none nearer); and for 137 the card's own
  section.
* **Blocks by size** (deciding): 2 cards 25; 3 to 5 227; 6 to 10 454; 11 to 20 1,010; 21 to 50 1,957; 51 to
  100 282; over 100 7.
* **A section can be split in the file.** The store keys a section by its raw heading path, so two headings
  written alike far apart (`OFF` twice) make one section: 19 deciding blocks are in more than one stretch. The
  parser gives no block boundaries (t65's data document), so this is the closest the store comes.
* **In all:** 4,941 blocks would cover all 57,132 cards left for review, under the recommended document fallback.
  No full-caselist cost is given: it was not computed block by block.

### Blocks on the first sample

47 labelled, all 47 found. 4 are placed by their headings, and the pipeline scores them on that, as
`v1-e32-t43` does. That leaves 43 for review. **No two labelled cards share a block**, so there are 43
blocks, one per card.

* 30 have a deciding section: 27 a section further out than their own, 3 the document.
* 13 have none: nothing in their file is placed.

| First sample, document fallback | Every card left for review asked (recommended) | Labelled cards only |
|---|---|---|
| Blocks | 43 | 43 |
| Cards shown | 998 (mean 23.2, median 22, max 68) | 998 |
| Cards asked | 693 (mean 16.1, median 16, max 35) | 43 |
| Blocks asking more than 20 (split over calls) | 11 | 0 |
| Prompt input per block: characters, mean and max | 3,022 and 9,988 | 2,690 and 9,239 |
| Estimated tokens per block, mean and max | 692 and 2,286 | 616 and 2,115 |
| Calls (shape below) | 37 | 3 |
| Input / output tokens, estimated | 414,658 / 81,913 | 56,794 / 5,083 |
| **Cost at the committed prices** | **$2.47** ($4.95 if every call were repaired) | **$0.25** ($0.49) |

With the card's own section as the fallback instead, the first sample has 874 cards shown and 589 asked in
31 calls, costing $2.08. One of its blocks is a single card, which shows the model less than the per-card stage
did: one tag and no excerpt. Labelled cards only would cost $0.24.

**CP and plan texts on the first sample.** 3 of the 43 blocks hold a card whose tag opens a shell: a CP or plan
text label, an interpretation or uniqueness, by t65's `opens_a_shell`. Those tags are sent as tags. In 1 block,
the analytic-text cache (`v1-e32-t11`) places a CP text, an analytic paragraph the parsed store does not keep,
within the block's stretch of the file. That cache was read at parser `2026.11.03-docx-9` and the store at
`docx-7`, so the location is matched by paragraph index across two parser versions. Across hspolicy26 the
cache holds 332 CP texts.

### How the cost was computed

* **Prices:** `config/model_pricing.yaml`, `anthropic.claude-sonnet-4-6` (dev's `deep_audit` route),
  $0.003 per 1,000 input tokens and $0.015 per 1,000 output tokens, as of 2026-10-27.
* **Input:** the first sample's three 1.3.1 recordings on `deep_audit` at taxonomy 1.5.0 (20, 20 and 7 cards).
  Their items JSON is 19,377, 20,110 and 7,059 characters, for 14,592, 14,775 and 11,788 input tokens. A line
  through them gives **0.2289 tokens per character** of the cards' JSON, and **about 10,100 fixed tokens per
  call**: the system prompt with the positions list, and the tool's schema.
  * The draft's system prompt is 26,850 characters, against 1.3.1's 28,190, so 1.3.1's fixed count is kept.
    That is a slight overestimate.
  * The same arithmetic gives $0.208 for the whole 1.3.1 first-sample recording (43,165 and 5,235 tokens),
    which is the cost recorded in the evaluation document.
* **Output:** **118.2 tokens per answer**, from the same three recordings (5,556 output tokens over 47 answers).
* **A repair** re-sends a call. The upper figure assumes every call is repaired. 1.3.1's recording repaired 2
  of 3 calls, for rationales over 280 characters.
* **Calls:** blocks packed first-fit, largest first, to at most 20 cards asked per call. A block asking more
  than 20 is split across calls of up to 20 asked cards each, every call showing the whole block.

## The proposal

### 1. The block

For a card the matcher left for review (unplaced, or placed by a tag keyword alone under the threshold), the
block is **every card in file order within its deciding section**: the deepest section over the card that holds
a card counted at or above the threshold. That is t65's `nearest` with `counted` placements, which can be the
document itself. **Where no section over the card holds one (16,279 cards, 13 of the first sample), the block is
the whole document.** In those files nothing is placed at all, so the document is the deciding section's
natural limit. The card's own section would leave 861 blocks of one card each (one on the first sample) with
less to read than the per-card stage had.

* **What the model sees of a block:**
  * the block's own headings, outermost first, normalized and scrubbed as the per-card stage's are, and whether
    the block sits under an answer heading;
  * then each card in file order: its tag, scrubbed as the per-card stage's tags are; its headings below the
    block's, when they change from the card before; and an item label when it is asked about;
  * a CP or plan text as written, where one is in the block (point 4 of the relay).
* **What it never sees:** an evidence body, an excerpt, a cite, a school, a team code, a team name, a debater
  name, a file side or a placement.
  * **Placements:** the matcher's placements of the block's other cards are not shown. t65 measured that
    inheriting them is never right: 0 of 19, 0 of 10 and 0 of 14.
  * **Excerpts:** the per-card stage sent a 120-word excerpt and a 12-word cite; this sends neither.
* **Each card asked about takes the block's answer for that card:** a position id or none, a stance, a
  confidence and a rationale, judged by the per-card stage's `judge` (unknown id, an echo of 12 or more words, no
  position). A block answers only the cards left for review; the other cards are context.

### 2. The prompt: `landscape.classify_block` 1.0.0, its own id

* **Why its own id, not a classify_position 2.0.0.** The variables differ (blocks, not items), and one id per
  stage keeps its cassettes in their own directory and its cache lines apart. A version bump of one stage then
  never drops the other's results. Under a shared id, the per-card stage's `answer_schema(version)` and the
  rule "a prompt bump misses only MODEL results" would have to tell two stages apart by version number.
* **Its answers:** the per-card stage's schema, `ModelStancedPositionAnswers` (item, position id or null,
  stance, confidence, rationale), so `judge`, the stance rule, the own-side rule and the evaluation's scoring
  are reused unchanged.
* **Its guidance:**
  * 1.3.1's rules, carried over: the stance, an advantage against a disadvantage, answers against defences,
    kritik and counterplan cards, null;
  * new, on order: how CP, DA, K, advantage and T blocks read in sequence, and that a card belongs to the shell
    it follows, not the one before it;
  * new, on context: cards without a label are context only.
* **Task class** `high_volume`. The evaluation records it on `deep_audit`, as 1.3.1's 0.684 was, through the
  same route stand-in (`--route deep_audit`).
* **The draft in full**, for the PM to amend before it is committed:

```text
---
prompt_id: landscape.classify_block
version: 1.0.0
status: draft
task_class: high_volume
output_schema: debate_core.domain.landscape_classification.ModelStancedPositionAnswers
owner: v1-e32-argument-landscape
changelog:
  - version: 1.0.0
    date: 2026-11-25
    summary: >-
      First version (v1-e32-t66), a draft for the PM's ruling. Takes a topic's positions and one or more
      blocks of a disclosed file: a block's headings, and its cards' headings below them and tags in file
      order, with a counterplan's or plan's text as written where the block holds one. No evidence, cite,
      school, team code, team name or debater name. Answers, per labelled card, a position id or none, a
      stance, a confidence and a short rationale, as landscape.classify_position 1.3.1 does.
---
<!-- system -->
You sort high school debate evidence into the arguments a debate topic's teams read, for a coach who wants to know which arguments are being run.

Debaters disclose the files they read in rounds. A file is cut into blocks under headings, and each block into cards: a tag (the claim, written by the debater), a cite and the evidence. Many headings are just "1NC", "Off", "Links" or "Impacts" and say nothing. You will see blocks whose headings did not identify the argument of some of their cards. You see no evidence and no cite: only the headings and the tags, in the order the file reads them.

A block is read in order, and its order tells you its argument. A counterplan's block reads its text, then its solvency and its net benefit. A disadvantage's block reads uniqueness, then the link, the internal link and the impact. A kritik's block reads its links, its impact, its alternative and its framework. An affirmative's advantage reads its inherency or uniqueness, its internal links, its impact and the plan's solvency. A topicality block reads an interpretation, a violation, its standards and voters. So a card's argument is usually the argument its block is building, at its place in that order: read the cards before and after it.

The topic's arguments are listed as positions. Each has an id, a kind, a label, a side and a description:
- aff: an affirmative plan. advantage: a reason the plan is good.
- da: a disadvantage, a reason the plan is bad. cp: a counterplan, an alternative to the plan.
- k: a kritik, a critique of the affirmative's assumptions. t: a topicality argument. theory: an argument about the rules of debate.
- Its side says which team reads it: aff for the affirmative, neg for the negative, both for either.
- Its description says in one line what the argument claims. Use it to tell apart positions whose labels sound alike.
A position with a parent is a narrower version of its parent; choose it only when the card is read for that narrower version.

Each block lists its cards in file order. A card with an item label is one you answer; a card without one is there to show you the block, and you never answer it. A card's headings are shown when they change from the card before it, from outermost to innermost, below the block's own headings.

For each labelled card, choose the argument it is read as in this block, not the subject it is about, and its stance toward that argument:
- The stance is reads when the card makes the position's own argument, and answers when the other side reads the card against the position.
- One block can hold more than one argument: a 1NC block lists several off-case positions one after another, each opening with its own shell (a counterplan's text, a disadvantage's uniqueness or link, a topicality interpretation). A labelled card belongs to the shell it follows, not to the one before it.
- An advantage and a disadvantage about the same subject are different positions, and neither stands for the other.
- A card that answers a position belongs to the position it answers, with the stance answers, never to the answering side's own case.
- A card that defends a position against the other side's answers to it reads the position: a negative's card answering the affirmative's answers to its own disadvantage, counterplan or kritik, or an affirmative's card answering the negative's answers to its own advantage. Its stance is reads, even under an answer heading.
- When a block is under an answer heading and the card does not defend the position the headings name, it answers that position: stance answers.
- A kritik's or a counterplan's card belongs to a kritik or a counterplan even when it reads as general. Choose a named one only when the block argues its theory or its text, as its description says; otherwise choose the kind's generic position, whose description says it fits no named position of that kind.
- Answer null only when no listed position fits, or when nothing in the block says which position the card serves. Never invent an id: use only the ids listed.

Give a confidence from 0 to 1: how likely your position and stance are the ones the coach would choose. Use 0.9 or more only when the block's headings or tags name the argument; use less than 0.6 when you are choosing between positions or guessing.

Write the rationale in your own words, in at most 280 characters, one or two short sentences: what in the block points to the argument, described, not quoted. A rationale longer than 280 characters makes the whole answer unusable. Never copy a phrase from a tag or a heading into the rationale.

Answer every labelled card exactly once, naming it by its item label, by calling the tool once.

The positions on this topic, taxonomy version {{ taxonomy_version }}:

{{ positions }}
<!-- user -->
The blocks, as a JSON list. Each has its headings from outermost to innermost, whether it sits under an answer heading, and its cards in file order: each card's tag, its headings below the block's when they change, and its item label when you answer it. All text is lowercased and punctuation is removed, and names of schools, teams and tournaments were taken out.

{{ blocks }}
```

### 3. The batch shape

* A call holds **whole blocks, up to 20 cards asked**. Twenty answers are about 2,400 output tokens, inside
  `deep_audit`'s 16,384, as the per-card stage's 20 are.
* A block asking more than 20 cards is **split across calls of up to 20 asked each, every call showing the
  whole block** (11 of the first sample's 43 blocks).
* **No cap on a block's size is needed.** The largest first-sample block, 68 cards, is about 2,300 tokens. The
  largest in the caselist is 139 cards, about 4,000 tokens if its tags are as long as the sample's.

### 4. Scoring: per card, on the coach's existing labels

* **As `landscape evaluate` scores the pipeline** (`v1-e32-t43`): the 4 cards the headings place surely are
  scored on that placement, and each of the 43 others on its block's answer for it.
* Counted means placed at or above the review threshold, 0.6. Right means the label's position, or its second
  label, with its stance (`scored_stance`, with the own-side rule). A card labelled `none` that is placed
  counts against.
* The bar reads the pipeline's correct over counted against **0.85**, with the 95% Wilson interval and the
  coverage beside it. The model-alone score and the stratum-weighted score stay reported, as now.
* **The comparison is not like for like.** The per-card stage's 26 of 38 (0.684) was recorded at snapshot
  2026-10-20 and taxonomy 1.5.0. Kept recordings at 1.5.0 do not replay at 1.5.1 (`v1-e32-t53`). So a
  same-day per-card recording at 1.5.1 beside the block run, about $0.21, would make the comparison fair
  (point 5 of the relay).

### 5. The reuse condition: the key gains the model

* **Where the key changes.** `ClassificationKey` (`application/ports/classification_store.py`) gains two
  trailing fields with defaults: `prompt_id` and `model_id`, each `"none"` by default.
  * `CachedClassification.key` derives them from the entry's own result: `result.prompt_id` and
    `result.model_id`, or `"none"`. No field is added to a cache line, so every line on disk reads as before.
  * **Deterministic entries** (`prompt_version none`, no model) key exactly as today, `none` and `none`, so
    stage one's lookups and hits are unchanged.
  * **Existing MODEL lines** already carry their model id and prompt id in their result, so they are keyed
    under them. They are found only by a stage asking with the same prompt id, version and model.
* **The lookups** in `application/position_classification.py`:
  * the MODEL lookup replaces `prompt_version`, `prompt_id` and `model_id` with the stage's;
  * the pruning that drops "any other prompt version" drops only lines of the same prompt id under another
    version, so the per-card stage's and the block stage's lines never drop each other's.
* **A block answer's fingerprint** is a digest of the card's fingerprint and the block's sent input. The same
  card read in another block, or in the same block after a tag changes, is a miss. Today the fingerprint is the
  card's headings and tag alone, which would wrongly share one answer between blocks.
* **The stage must know its model before it asks.** `ModelClassificationStage` (and the block stage) take the
  route's `model_id`. The container reads it from the routing file, through the same route stand-in.
  That is in `packages/debate_cli/src/debate_cli/container.py`, outside the task's packages (Deviation 5).
* **Prod and dev.** No path today reads another machine's classification cache: each data directory keeps its
  own. With the key, any later copying of dev's cache into prod is reused only where topic, taxonomy version,
  override digest, prompt id and version, model id and fingerprint all match prod's own lookup.
* **A gap this closes now.** Today a MODEL result is keyed by prompt version alone. When the routing file's
  `high_volume` model changes (`v1-e41-t20` moves the routes to the 5.x models), the next report would reuse the
  old model's cached answers as if the new model had given them. The proposal is to land the key change in this
  task's build whether or not the block stage meets the bar.

### 6. What would be built after the ruling (step 3 only)

* **`debate_core.arguments.landscape.blocks`** (pure): the deciding section, the document fallback, and the
  block's prompt input. Tests on planted synthetic documents with hand-worked blocks and inputs, including the
  holdout refusal.
* **`prompts/landscape/classify_block.md`** 1.0.0, as ruled.
* **`debate_core.application`:** a block stage beside the per-card one, reusing the guard, `judge`, the stance
  rule and the scans. The evaluation path asks it about the labelled cards' blocks and scores them per card.
  The scan reads the block prompt's own cassettes, and its repair cassettes, filed under the caselist.
* **A record command** for the operator: a `--blocks` flag on `landscape evaluate` (Deviation 6).
* **The key change** (point 5).
* **Nothing wired into `landscape report`** before a round reaches 0.85 on the first sample.

## Deviations from the spec

1. **The premise is rewritten by the PM's ruling of 2026-11-25; the PM amends the spec in the next batch.**
   * The spec's first sentence, "Where v1-e32-t65's inheritance leaves a block unplaced", is void: t65 closed
     with no inheritance.
   * The block is now the deciding section in file order, with a fallback proposed with counts.
   * The go/no-go is on the first sample: at most three operator-recorded prompt rounds, each against 0.85.
   * The holdout is read only if a round reaches the bar (step 4), and the stage is on by default only if the
     holdout meets it.
   * `ClassificationKey` gains the model.

   This session did steps 1 and 2 and stopped. ac1 and ac2 stand as written. The node criterion's tests do not
   exist yet.
2. **The counts were run by the session, not the operator.** They are read-only, counts only, and finished in
   102 to 108 s, under the 115-second bound (working agreement 2). t65's runs were handed to the operator, at 61
   to 93 s.
3. **The measurement scripts are not committed.** They are in the session's scratchpad (`counts/count_blocks.py`,
   `counts/calibrate_tokens.py`), because `scripts/` is outside the task's packages. After the ruling, the block
   builder goes into `debate_core.arguments.landscape` with tests, and the counts can be reproduced from it.
   If the PM wants the counts reproducible before that, committing the script under `scripts/` is the PM's to
   allow.
4. **The calibration read the holdout's cassettes' counts.** The cassette directories hold the holdout's 1.3.1
   recordings (taxonomy 1.5.1) beside the first sample's. The calibration printed, for every cassette, its
   number of answers, its characters and its tokens. That is no answer, label, row or text. The fit uses only the
   first sample's own recordings, and nothing was tuned. A later session estimating cost should filter by
   taxonomy version first.
5. **The key change needs `packages/debate_cli/src/debate_cli/container.py`.** The stage has to know its route's
   model id before its lookup. The container builds the stage from the routing file, which `debate_core.application`
   cannot read. `debate_cli/src` is not in `constraints.packages` (its tests are), so this is the PM's to allow.
6. **The record command needs `debate_cli/src` too**: a `--blocks` flag on `landscape evaluate` and its container
   wiring. The alternative is a script under `scripts/`, which would rebuild the container's record, budget and
   usage wiring by hand. Both are outside the packages, and the PM's context named this case.
7. **The policy citation.** The PM's context and the spec cite policy 1.23 for sending a CP's text as written.
   Version 1.23 is the per-school rounds view. The rules on CP and plan texts are version 1.13 (a report may
   quote them) and version 1.22 (a session may see them). A model prompt is governed by Model provider use,
   through the router. The per-card stage already sends tags and evidence excerpts, so this stage sends less.
   The PM to confirm which version the spec should cite.

## Decisions and assumptions

* **The snapshot: 2026-11-03**, the one t65 and the holdout were read at, where all 47 labelled cards are found.
  The first sample's own recordings were at 2026-10-20. The documents are the same, but their disclosing teams,
  and so the scrub and the own-side rule, can differ.
* **The deciding section counts only placements at or above the threshold** (`counted`), as t65's chosen rule
  did. Counting keyword placements too would widen it.
* **The route: `deep_audit`** (Claude Sonnet 4.6), the route of the 0.684 the hypothesis is measured against.
* **The scrub** is the per-card stage's own, applied to every tag and heading of the block. A model prompt input
  holds no evidence body, cite, school, team code, team name or debater name. The scans read the block prompt's
  inputs and cassettes as they read the per-card stage's.
* **Asking every card of a block that is left for review** is what the stage would do in a run, so the
  evaluation measures the stage that would ship. The labelled card alone is cheaper, but it measures a call shape
  no run makes.

### The relay prompt for the PM

```text
v1-e32-t66 (a block is classified from its tags in order): steps 1-2 of your ruling of 2026-11-25 done; stopped for your ruling before code. No model, network or AWS call; the holdout not read; counts only.

Facts (all measured 2026-11-25 on this Mac's store: hspolicy26 at 2026-11-03, 2026.10.27-docx-7, taxonomy 1.5.1; the session's report has every table):
- The count reuses t65's own read_cards and block_members(nearest, counted) and reproduces t65's totals exactly: 126,681 cards, 57,132 left for review, 40,853 with a deciding section, 16,279 with none.
- Caselist: deciding-section blocks 3,962 covering 40,853 cards (24.4 cards per block, median 22, max 139; 10.3 asked per block). With none: 16,279 cards; as the document, 979 blocks (18.2 cards, max 78); as the card's own section, 3,176 blocks, 861 of them a single card. 19 deciding blocks lie in more than one stretch of the file (the store keys a section by its raw path).
- First sample (v1-e32-t21): 47 labelled, all found; 4 placed by headings (scored on them, as t43); 43 left for review, each in its own block: 30 with a deciding section (27 further out than their own section, 3 the document), 13 with none.
- First-sample blocks under the document fallback: 998 cards shown, 693 left for review asked (11 blocks ask more than 20), largest block 68 cards, about 2,300 tokens. 3 blocks hold a tag opening a shell; 1 holds an analytic CP text the t11 cache places (cache at docx-9, store at docx-7).
- Cost of one first-sample record run on deep_audit (Sonnet 4.6, $0.003/$0.015 per 1k from config/model_pricing.yaml; 0.2289 tokens per character plus 10,100 per call and 118 output tokens per answer, fitted on the first sample's own 1.3.1 deep_audit cassettes, the same arithmetic gives their recorded $0.208): every card left for review asked, 37 calls, about $2.47 ($4.95 if every call were repaired); labelled cards only, 3 calls, about $0.25.

Recommendations, each for your ruling:
1. The block: the deciding section in file order (t65's nearest, counted), and where none, the whole document (nothing in that file is placed). Not the card's own section: 861 single-card blocks would show less than the per-card stage did.
2. Its own prompt id, landscape.classify_block 1.0.0, in classify_position 1.3.1's stanced answer schema; draft in full in the report, for amendment. It sends the block's headings and each card's tag in file order (headings below the block's when they change), item labels on the cards asked; never an excerpt, cite, school, team code, team name, debater name, file side or placement (t65: inherited placements were never right).
3. Batch shape: whole blocks, up to 20 cards asked per call; a block asking more than 20 split across calls, each showing the whole block. Ask every card of the block left for review (the run's shape, $2.47), not only the labelled one ($0.25). Your call between them.
4. CP or plan texts: tags that are CP or plan texts are sent as tags (3 of 43 blocks). An analytic CP text (1 of 43 blocks) needs t11's source reader at run time, a re-read of the block's documents: recommend leaving it out of round one, and adding it in a later round only if the score is near the bar. Or rule it in.
5. The record run: snapshot 2026-11-03, taxonomy 1.5.1, deep_audit. The 0.684 was at 2026-10-20 and taxonomy 1.5.0 and does not replay at 1.5.1, so recommend recording per-card 1.3.1 beside it at 1.5.1 on the same day (about $0.21) for a like-for-like comparison. Yes or no.
6. The key: ClassificationKey gains prompt_id and model_id (defaults "none"), derived from each cached result's own prompt_id and model_id; no field added to a cache line, so deterministic entries (prompt_version none) and existing MODEL lines key as before. A block answer's fingerprint digests the card's fingerprint with the block's sent input. Pruning drops only lines of the same prompt id under another version. Recommend landing it in this task whatever the block score: today a MODEL result is keyed by prompt version alone, so a routing-file model change (v1-e41-t20) would reuse the old model's answers. It needs debate_cli/src/debate_cli/container.py to give the stage its route's model id: outside the packages, yours to allow.
7. The record command: a --blocks flag on landscape evaluate, in debate_cli/src (command and container), outside the packages; or a script under scripts/ that rebuilds the record, budget and usage wiring. Recommend the flag. Yours to allow.
8. The spec cites policy 1.23 for the CP text; 1.23 is the per-school rounds view. CP and plan texts are 1.13 (reports) and 1.22 (sessions); a model prompt is Model provider use. Which should the amended spec cite?
9. The count scripts are in the session's scratchpad, not committed (scripts/ is outside the packages). Commit one under scripts/ now, or reproduce the counts from the block builder after the ruling (recommended).

Reply with: a ruling on 1 to 9 and any amendment to the draft prompt; then the session builds only step 3 and hands the operator the record block, for you to authorize (not on a Wednesday).
```

## Checks run (2026-11-25)

Only this report changed, besides the phase commit that started the task, so no code check applies (no ruff,
pyright or import contract has anything new to read).
* **The affected set:** `scripts/hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` chose 49
  of 786 test files, the always-run list for a report-only change. It stopped at its 115-second limit past 97%
  with no failure printed: every progress mark was a pass. The machine's load average was about 13 at the
  end. It is over two minutes, so it is left to the pull request's `ci` (agreement 10).
* `uv run scripts/validate_specs.py`: OK, 690 files.
* `uv run scripts/check_command_blocks.py --base origin/dev`: OK, 743 shell blocks, this report among them.
* `uv run scripts/docs_index.py --check-descriptions`: OK, 73 documents.
* **The spec against `origin/dev`:** it matches apart from the phase. This was the local ref, not fetched: the
  session makes no network call.

## Operator follow-ups

None yet. The first-sample record run's block comes after the PM's ruling and the build. The PM authorizes it,
and it is never run on a Wednesday.

## Follow-up work

* **The cache key and a routing model change** (point 5 above): today a MODEL result is reused under another
  model. If the PM rules the key change out of this task, it belongs with `v1-e41-t20` (routes to the 5.x
  models), before that task changes a model.
* **A cost estimate filters cassettes by taxonomy first**: the holdout's cassettes sit beside the first sample's
  (Deviation 4).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
