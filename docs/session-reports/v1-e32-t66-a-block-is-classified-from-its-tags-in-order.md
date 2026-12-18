# Session report: v1-e32-t66-a-block-is-classified-from-its-tags-in-order

| | |
|---|---|
| Task | `v1-e32-t66-a-block-is-classified-from-its-tags-in-order` — A block of cards the matcher left unplaced is classified as a whole from its tags in order, scored on the coach's labels |
| Spec | [`plan_specs/v1/e32-argument-landscape/t66-a-block-is-classified-from-its-tags-in-order.yaml`](../../plan_specs/v1/e32-argument-landscape/t66-a-block-is-classified-from-its-tags-in-order.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t66-a-block-is-classified-from-its-tags-in-order` |
| Session status | COMPLETE: round one scored 0.512 on the first sample (per-card 1.3.1 beside it, for comparison: 0.692), under 0.70. By the PM's rulings of 2026-11-26 (4) and 2026-12-02 the rounds end, the stage stays off, the holdout stays unread, and the scores are recorded with the block cassettes' unclean scan stated (Deviation 11). The Goal is Succeeded, ac2 by its "if none does" branch <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The PM ruled on the proposal on 2026-11-25 ([quoted below](#the-pms-ruling-2026-11-25-as-received)), and this
session built what one first-sample record run needs. Nothing is wired into `landscape report`.

* **The block builder**, `debate_core.arguments.landscape.blocks`, as ruled:
  * the block is the deciding section in file order (t65's `nearest`, counted), or the whole document where
    nothing in the file is placed;
  * a section split in the file is one block, with a visible break between its stretches;
  * whole blocks go to a call, at most 20 cards asked per call, a larger block split across calls that each
    show it whole.
* **What a block sends:** only scrubbed tags and headings. A card in a block carries no cite, evidence or
  placement at all, only two flags that are never sent.
* **The prompt** `landscape.classify_block` 1.0.0, in 1.3.1's stanced schema, and its stage.
* **The key:** `ClassificationKey` gains `prompt_id` and `model_id`, read from each cached result. Both stages
  are looked up under the routing file's model for their route.
* **The commands:** `landscape evaluate --blocks` (first sample only) and `--max-cost`.

The builder reproduces every scratchpad count exactly (4,941 blocks, 19 in more than one stretch, the first
sample's 43 blocks showing 998 cards). The tests failed against a refuse-nothing skeleton before passing (27
failures), and ten planted breaks were each caught at an assertion, the PM's four among them.

**Round one: no-go** ([recorded below](#round-one-recorded-2026-11-26-replayed-2026-11-30)). The operator recorded
it on 2026-11-26, as authorized, and the session replayed both runs with no model call: every count and score
equals the recording's.
* **The block stage scored 21 of 41, 0.512,** against the bar of 0.85 ($2.53). The per-card 1.3.1 prompt
  beside it, for comparison, scored 27 of 39, 0.692 ($0.21).
* **Under 0.70, so no further rounds** (ruling 4): both scores are recorded in
  `docs/data/landscape-model-evaluation.md`, the stage stays off by default, and the holdout stays unread.
* **The block cassettes' scan is not clean, by one hit:** a word on the tournament list in one model rationale,
  which nothing the call sent held. The PM accepted recording the scores with it stated (2026-12-02,
  Deviation 11), and set a rule for any future model stage: scan every cached rationale and cassette, and let a
  hit block the stage.
* **The key change stays,** whatever the score (ruling 6).

No model, network or AWS call was made by the session; the round's calls are the operator's recording. The
holdout's labels and rows file were never opened.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-block-is-classified-from-its-tags-in-o` (Block classification) | DONE | Step 3 of the PM's ruling: everything one first-sample record run needs. Its criterion passes (rerun after the sync onto `f9e8513`: 21 passed). Round one was recorded and scored; no further round is built (ruling 4). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on by the PM before code | PASS | The proposal was committed in `45bdc8b` with no code. The PM's ruling of 2026-11-25 is quoted below. The first code commit (`a126121`) came after it. (Ids after the sync onto dev's `f9e8513`.) |
| ac2 (as amended 2026-11-25): replayed from the operator's recordings, with the input and cassette scans clean, the first sample's per-card score is recorded for each prompt round; if none meets 0.85, the holdout is not read and the stage stays off | PASS, by its "if none does" branch (PM, 2026-12-02) | Round one was replayed with `--model-mode replay` and no model call, and equals the recording: 21 / 41 = 0.512, per-card 1.3.1 beside it 27 / 39 = 0.692. Both are recorded in `docs/data/landscape-model-evaluation.md`, and ruling 4 ends the rounds under 0.70. The holdout is not read, and the stage is not wired into `landscape report`. Every scan is clean but the block cassettes', which keeps one hit in a model rationale. The PM accepted that departure on 2026-12-02 (Deviation 11). |
| Node criterion: `uv run pytest packages/debate_core/tests -k "block and classif"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests -k "block and classif" -q`: 21 passed in 14.27s (the two new block-classification files' 15 tests and 6 more the selection matches). |

## The PM's ruling (2026-11-25), as received

```text
PM ruling, v1-e32-t66, 2026-11-25.

1. Accepted: the block is the deciding section in file order (t65's nearest, counted). Where there is none, it's the whole document, in which nothing is placed. Not the card's own section. For the 19 deciding blocks in more than one stretch of the file, show both stretches in file order as one block, with a visible break between them, and count them in the report.

2. Accepted: its own prompt id, landscape.classify_block 1.0.0, in classify_position 1.3.1's stanced answer schema. It sends headings and tags in file order, with item labels on the cards asked. Never an excerpt, cite, school, team code, team name, debater name, file side or placement. No amendment to the draft from me, with one condition: the prompt keeps 1.3.1's way of declining. A card the block doesn't settle gets an answer under the threshold (to the queue), never a forced position. Say in the report where the draft does this.

3. The run's shape: ask every card of each block that is left for review, whole blocks, up to 20 cards asked per call. A block asking more than 20 is split across calls, each showing the whole block. Budget: the operator's record block sets a cap of $5 per round and stops at it. At most three rounds, so no more than $15 in all before the PM rules again.

4. Accepted: an analytic CP text is left out of round one, and a CP or plan text that is a tag is sent as a tag. Add the analytic text in a later round only if a round's score is within 0.05 of the bar, and ask the PM first.

5. Yes: record per-card 1.3.1 at taxonomy 1.5.1 beside round one, on the same day and snapshot (about $0.21). The bar stays absolute: the go/no-go is 0.85 on the first sample for the block stage, whatever the per-card score. The per-card score is for comparison only.

6. Accepted, and it lands in this task whatever the block score. ClassificationKey gains prompt_id and model_id (defaults "none"), derived from each cached result's own fields, with no field added to a cache line. Add a test that a deterministic entry's key and an existing MODEL line's key are unchanged, and that a routing-file model change misses the cache. debate_cli/src/debate_cli/container.py is allowed. So is debate_core.integrations if the store's key derivation needs it. Record both as Deviations citing this ruling.

7. Accepted: a --blocks flag on landscape evaluate. debate_cli src (the command and the container) is allowed, with the handler kept thin (scripts/check_thin_handlers.py). Same Deviation.

8. Cite the data-use policy's Model provider use section (conditions 1 and 2: only through the ModelRouter to Bedrock, with zero retention and no invocation logging). Version 1.22 covers what the session itself may see: tags, plan texts and CP texts. Drop 1.23, which is the per-school rounds view. The PM corrects the spec in the next batch.

9. Accepted: reproduce the counts from the block builder after the build, and record them in the report beside the scratchpad counts. They must match. No count script is committed.

10. Also: the input and cassette scans run on every recorded round before scoring. The holdout stays unread unless a round reaches 0.85 on the first sample. Hand the operator the record block for round one, and stop. The PM authorizes each round, never on a Wednesday.

Now build only step 3: the block builder, the prompt, the key change, the --blocks flag and its tests shown failing first, and the planted breaks. At least these breaks: an evidence body or cite in the input; a placement sent; the deterministic key changed; the budget cap ignored.
```

## The PM's ruling on round one (2026-11-26), as received

```text
PM ruling, v1-e32-t66 round one, 2026-11-26.

1. Authorized: round one as the report's record block gives it. --blocks on deep_audit at snapshot 2026-11-03, taxonomy 1.5.1, --max-cost 5, then per-card 1.3.1 beside it, same day and snapshot, --max-cost 1. Run from this task's worktree. The operator runs it after v1-e40-t19's timed dry runs have finished, never alongside them, because those runs measure their own time and peak memory.

2. Authorized: DEBATE_MODELS__BUDGET_USD_DAILY=6 on those two command lines only, never in .env or the shell. Dev's $2/day is the PM's ruling of 2026-10-27, and this run is authorized above it. The monthly $50 ceiling stands, and --max-cost 5 and 1 are the binding caps. Record it as Deviation 10 citing this ruling. No resumable recording is built.

3. Confirmed: each card left for review is asked about once, in its own block (the deepest deciding section, or the whole document), while every block is shown whole. That is classify-once. 667 asked in 47 calls, with 8 blocks split, is accepted. Record the 693 to 667 difference and why in the report.

4. Rounds two and three are conditional:
   - Round one at 0.85 or above on the first sample: no tuning. Wire the stage, then stop for the PM's authorization of the holdout's one record run.
   - Round one at 0.70 or above but under 0.85: build, as this task's next step, the card-by-card breakdown of the first sample to tune on (counts, label and answer ids, and tags only; no evidence, cite, school or team) and the terminal listing of the block cassettes' scan hits (the operator's terminal only, never pasted). Then propose round two's prompt edits and stop for the PM.
   - Round one under 0.70: no further rounds. The gap is too wide to close by tuning the prompt. Record both scores in docs/data/landscape-model-evaluation.md, leave the stage off by default and the holdout unread, and close the task on the record. ac2 is met by its "if none does" branch.

After the run: replay both recordings with no call, check that every scan entry is clean before scoring, and record both scores, with the per-card one marked "for comparison". A BUDGET_EXCEEDED_ERROR or MODEL_ACCESS_DENIED comes back to the PM before anything is run again.
```

## The PM's ruling on round one's scan (2026-12-02), as received

```text
PM ruling, v1-e32-t66 round one, 2026-12-02.

1. Option 1. Record both scores in docs/data/landscape-model-evaluation.md and close the task by ruling 4's under-0.70 branch:
   - the block stage, landscape.classify_block 1.0.0: 21/41 = 0.512 (model alone 17/37), coverage 0.872, refusals by code, 54 calls, $2.53;
   - per-card 1.3.1 at taxonomy 1.5.1, marked "for comparison": 27/39 = 0.692, coverage 0.830, $0.21.
   State the block cassettes' scan as unclean: one hit, in one model rationale of one call, a word on the tournament list that no sent tag, heading or position text held, and the prompt-input scan clean. This departs from ruling 10's "clean before scoring". The departure is accepted because the record holds counts only, rationales are never scored, and the stage stays off, so that cassette is never replayed or shipped. Record it as a Deviation citing this ruling.
   The cassette stays in the operator's local store, so the round can be reproduced. It falls under the purge runbook like any cassette. Nothing from it is committed, pasted or published.

2. Finding accepted. A model rationale can carry a name that no card sent. Write it in the data document's record as a rule for any future model stage: before a stage is turned on, the scan runs over every cached rationale and cassette, not only the inputs, and a hit blocks the stage. The PM carries it into E32's notes in the next batch. Nothing to build here.

Close-out:
- The stage stays off by default, and the holdout stays unread.
- Ruling 6's key change (prompt_id and model_id in ClassificationKey) stays merged, whatever the score.
- Set the Goal Succeeded, mark ac2 PASS by its "if none does" branch, complete the report, and stop for the PM's review.
```

## Round one: recorded 2026-11-26, replayed 2026-11-30

The operator ran the record block on Thursday 2026-11-26 (block cassettes from 18:38Z), and pasted back the
two JSON objects only. Neither run was stopped: no `BUDGET_EXCEEDED_ERROR`, no `MODEL_ACCESS_DENIED`, and
`interrupted` is null in both. On 2026-11-30 the session replayed both with `--model-mode replay` (no
model call, under `scripts/hard_stop.py 115`). Every count and score of each replay equals its recording's.

| | Block stage, `landscape.classify_block` 1.0.0 | Per-card 1.3.1, for comparison |
|---|---|---|
| Labelled / found | 47 / 47 | 47 / 47 |
| Cards asked / calls | 667 / 54 (47 planned, 7 repairs) | 47 / 4 |
| Model alone: correct / counted | 17 / 37 = 0.459 | 27 / 39 = 0.692 |
| **Pipeline: correct / counted (the bar, 0.85)** | **21 / 41 = 0.512** | **27 / 39 = 0.692** |
| Pipeline coverage | 0.872 (4 by headings) | 0.830 (4 by headings) |
| Labelled cards below 0.6 / refused / placed though labelled `none` | 4 / 1 / 1 | 6 / 2 / 2 |
| Refused, of every card asked | `BATCH_REFUSED` 12, `ECHOES_EVIDENCE` 1, `NO_POSITION` 16 | `ECHOES_EVIDENCE` 1, `NO_POSITION` 1 |
| Tokens in / out | 519,085 / 64,806 | 42,157 / 5,882 |
| Cost at committed prices ($0.003 / $0.015 per 1k) | $2.53 (estimated $2.73) | $0.21 (estimated $0.21) |

The block shape is the one proposed and built: 43 blocks, 998 cards shown, 667 asked, 47 calls planned,
8 blocks split across calls, none in more than one stretch; 43 labelled cards left for review, 4 placed by the
headings. Stderr printed `structured output failed validation` 8 times on the block run and once on the
per-card run.

**Ruling 4's band: under 0.70.** Both scores are under it. The per-card prompt also scores under it.

### The scans: the block cassettes' scan is not clean

| Scan | Block stage | Per-card 1.3.1 |
|---|---|---|
| Prompt inputs | 47 texts, no hit: clean | 3 texts, no hit: clean |
| Cassettes | 47 texts, **not clean**: 39 set aside (151 hits: 41 JSON key, 110 taxonomy), 1 kept | 12 texts, clean (11 set aside) |
| Repair cassettes | 7 texts, clean (226 hits set aside) | 5 texts, clean (5 set aside) |

The PM's ruling has every scan entry checked clean before scoring, so this is stated before the scores are
recorded anywhere else. The session found the kept hit with the scan's own listing
(`scan_hits.cassette_hits`) in-process. It printed counts by field, kind and mark, then yes/no answers, and
never the word:

* **One hit, in one cassette**, in a **model rationale** (1 of that call's 20 answers). It is a word on the
  **tournament** list and carries no mark: not a JSON key's name, not a taxonomy word, not a school or team code.
* **One word**, written by the model with a leading capital (not in capitals, so not an acronym), more than
  four letters.
* **Not a lower-case dictionary word, not a capitalized dictionary entry** (`/usr/share/dict/words`), and not a
  US state's name.
* **Not in what the call sent:** absent from that cassette's `blocks` (the scrubbed tags and headings) and from
  its `positions`, each compared as whole words after the scan's own normalization. The prompt-input scan agrees:
  no input held a hit.

So the model wrote a proper noun of its own that is also a disclosing team's tournament. The scorer never reads
rationales, so the hit changes no score. The cassette is in the operator's local store
(`~/.debate-research/dev/landscape/model-cassettes-deep_audit/landscape.classify_block/`), and nothing
committed or published holds it. The PM ruled on 2026-12-02 to record the scores with this stated (Deviation
11). The cassette stays in the store so the round can be reproduced, under the purge runbook like any
cassette.

## What was built (step 3)

### The block builder: `debate_core.arguments.landscape.blocks`

* **`read_block_cards`** places a source's cards with the matcher and keeps, per card, only what may be sent:
  * the tag, scrubbed as the per-card stage scrubs tags (`card_tag`);
  * one level per raw heading, normalized and scrubbed as the per-card stage sends headings
    (`sent_headings`);
  * two flags that are never sent: `counted` (placed at or above the threshold, which decides sections) and
    `left_for_review`.

  The card's cite and evidence are never read.
* **`document_blocks`** builds the blocks:
  * the deciding section is the longest prefix of the card's raw path that is a prefix of a counted card's
    path in the same document, or the document itself;
  * the block is every card under that prefix, in file order;
  * `breaks` marks where a later stretch of the file begins;
  * `asked` holds the cards whose block it is.
* **`block_input`** renders one block for the prompt:
  * the block's headings and answer flag;
  * then, per card: its tag; its headings below the block's, with an answer flag, when they change; and an
    item label when it is asked about;
  * `{"break": ...}` between stretches.
* **`block_calls`** packs whole blocks in file order, at most 20 cards asked per call, and splits a larger
  block across calls that each show it whole.
* **`block_card_fingerprint`** is what an answer is kept under: a digest of the card's fingerprint, its place
  in the block and the block's input without labels. The same card read in another block, or after a
  neighbour's tag changes, is another key.

### The stage, the prompt, the evaluation, the command

* **`BlockClassificationStage`** (`debate_core.application.landscape_block_stage`) reuses the per-card stage's
  pieces:
  * the guard, task class, policy and `filed_under`;
  * `judge`, so an unknown id, no position, or a rationale repeating 12 or more words of any tag of the block
    places nothing;
  * the batch records and `ModelStageOutcome`.

  A provider error stops it with what was answered. A budget refusal ends the run before the call is made.
* **The prompt:** `prompts/landscape/classify_block.md` 1.0.0, released and locked in
  `prompts/prompts.lock.json`. It is the accepted draft with five edits, all required by the rulings
  (Deviation 6).
* **The evaluation:**
  * `ask_labelled_blocks` and `evaluate_labelled_blocks` score through the existing `score_labelled_answers`,
    per card, with the pipeline, the stance and the own-side rule unchanged;
  * the scans read the block prompt's inputs, its cassettes and its repair cassettes (`scanned_repairs` now
    takes the prompt id);
  * `LandscapeModelEvaluationService.evaluate_blocks` refuses a rows file marked holdout.
* **The command:** `landscape evaluate --blocks`, with `data.blocks` giving the prompt id and the shape as
  counts. It refuses `--breakdown`, `--check-sample`, `--holdout-scan-hits` and `--holdout-*`
  (`BLOCKS_FIRST_SAMPLE_ALONE`). `--max-cost` holds any evaluation to a spend, as `search` does. The handler
  holds 15 statements (`scripts/check_thin_handlers.py`).
* **The container:**
  * `landscape_block_stage` builds the block stage on the same guard as `landscape_model_stage`, through one
    shared `_landscape_guard`: the same registry, router, budget run and usage log;
  * `_landscape_model_id` gives both stages the routing file's model for the classify task class, or for the
    `--route` standing in for it. The fake provider gets `none`.

### Where the prompt declines (the PM's ruling 2)

The prompt keeps 1.3.1's way of declining in two sentences, both carried from 1.3.1:
* **"Answer null only when no listed position fits, or when nothing in the block says which position the card
  serves. Never invent an id: use only the ids listed."** 1.3.1 has the same rule for one card. A null answer
  is judged a `NO_POSITION` refusal, which places nothing, so the matcher's unplaced result stands and the card
  stays in the review queue.
* **"Give a confidence ... use less than 0.6 when you are choosing between positions or guessing."** An answer
  under 0.6 is below the review threshold, so it is queued too.

`test_a_card_the_block_does_not_settle_goes_to_the_review_queue_never_to_a_forced_position` pins both paths. As
said before the build, the draft leaves out 1.3.1's "Never answer null for such a card" from the kritik and
counterplan bullet, so such a card the block does not settle may also be declined. The PM accepted the draft
unamended.

### The key (the PM's ruling 6)

* `ClassificationKey` gains `prompt_id` and `model_id`, each defaulting to `"none"` (`NO_MODEL`).
* `CachedClassification.key` reads them from the result. No field is added to a cache line.
* **Deterministic lines key exactly as before:** a hand-written line from before the change equals the
  five-field key.
* **An existing MODEL line keys under the prompt and model its result names.**
* **The lookup:** the model stage looks a card up under its prompt id, prompt version and route's model
  (`_model_key`). Pruning drops only its own prompt's lines under another version, and keeps every line
  written before, byte for byte.
* **A routing file naming another model** asks the model again about every card. No deterministic key moves:
  stage one's lookups are all hits (`test_model_a_routing_file_naming_another_model_misses_every_model_result_and_no_deterministic_one`).
* **A stage built without a model id** reuses no MODEL result, the fail-safe default. The report tests' stand-in
  stage now names its scripted model, as the container names its route's.

### The counts, reproduced from the builder (the PM's ruling 9)

`counts/count_from_builder.py` in the session's scratchpad (not committed) read hspolicy26 at 2026-11-03 through
the committed builder, in 61.2 s:

| | Scratchpad (before the build) | The builder |
|---|---|---|
| Cards; left for review | 126,681; 57,132 | 126,681; 57,132 |
| Blocks: deciding section, whole document, all | 3,962, 979, 4,941 | 3,962, 979, 4,941 |
| Cards asked: deciding, whole document | 40,853, 16,279 | 40,853, 16,279 |
| Cards shown, summed over blocks: deciding, whole document | 96,621, 17,855 | 96,621, 17,855 |
| Cards per deciding block: mean, median, max | 24.4, 22, 139 | 24.4, 22, 139 |
| Cards per whole-document block: mean, median, max | 18.2, 17, 78 | 18.2, 17, 78 |
| Blocks in more than one stretch: deciding, whole document | 19, 0 | 19, 0 |
| First sample: labelled cards asked in a block; blocks; cards shown | 43; 43; 998 | 43; 43; 998 |
| First sample: blocks in more than one stretch | 0 | 0 |
| First sample: cards asked | 693 (every card left for review in a labelled card's block) | **667** (each card in its own block only) |
| First sample: blocks split across calls | 11 | **8** |
| First sample: calls | 37 (packed largest first, estimated) | **47** (packed in file order, as built) |

Every count matches. The last three rows differ by design (Deviation 8): those rows were estimates under a
looser asking rule and a different packing, and the builder's are what a record run makes.

**Round one's cost, from the builder's 47 calls:**
* the calls' `blocks` inputs hold 178,966 characters;
* at 0.2289 tokens a character plus 10,100 a call, that is 515,665 input tokens, and 667 answers at 118.2 are
  78,839 output tokens;
* so **$2.73**, or $5.46 if every call were repaired, at $0.003 and $0.015 per 1,000.

The most answers in one call is 20, about 2,400 output tokens, inside `deep_audit`'s 16,384.

**A replay over the real store**, with no cassette, as a probe of the path:
`landscape evaluate --blocks --route deep_audit --snapshot 2026-11-03` read the store, built the first sample's
blocks, and stopped at the first call with `MISSING_FIXTURE_ERROR`, in 25.5 s. Nothing was written: no
`landscape.classify_block` cassette directory exists.

### Tests, red first

* **New test files:**
  * `packages/debate_core/tests/arguments/landscape/test_block_classification_blocks.py`: 10 tests, every block,
    input and call split written by hand;
  * `packages/debate_core/tests/application/test_block_classification_stage.py`: 5;
  * `packages/debate_cli/tests/test_landscape_evaluate_block_classification.py`: 9.
* **Added to `test_position_classification.py`:** 3 key tests.
* **The red run.** A refuse-nothing skeleton was appended to the seven changed source modules: blocks build
  nothing, the stage asks nothing, the key and lookup are the pre-task ones, the container names no model,
  `--max-cost` is not applied, and nothing is refused. The four test files then gave **27 failed, 56 passed**:
  * the 26 new tests that test new behaviour failed;
  * so did the existing `test_model_a_prompt_version_bump_asks_again_about_model_results_only`, under the old
    lookup with the new pruning;
  * the deterministic-line test passed, as it should: it pins behaviour that must not change.

  A first red run had passed the replay test vacuously (an empty run replays as empty). That test now also
  requires the one card asked, and it failed red the second time. The files were restored with
  `git checkout HEAD --` and the same files went green: **83 passed**.
* **The planted breaks** (`planted_breaks.py` in the scratchpad). Each break was applied to the committed file
  and run against the test files that should catch it, then restored, with `__pycache__` cleared and
  `PYTHONDONTWRITEBYTECODE=1`. The tree was clean after the run. Every break was caught, each at a test's
  assertion:

| Planted break | Caught by (failing tests) |
|---|---|
| A cite in the input: the short cite appended to each tag | 3: the source-reading test, the CLI recording's tag list, the CLI no-cite check |
| An evidence body in the input: each card's stored evidence added to its tag | 2: the CLI recording's tag list, the CLI no-evidence check |
| A placement sent: the matcher's position id appended to a placed card's tag | 2: the source-reading test's tags, the CLI recording's tag list |
| A placement sent: each card entry says whether it was placed | 4: the split-block and headings inputs, the key-set test, the CLI check |
| The deterministic key changed: a deterministic entry keyed under a prompt id | 12: every cache test, the deterministic-line test |
| The deterministic key changed: stage one looks up under a model | 11: every cache test |
| The budget cap ignored: `--max-cost` never applied | 1: the `--max-cost 0` test (status ok, the call made) |
| The budget cap ignored: the landscape guard built without the per-run limit | 1: the same test |
| The holdout read: the held-out rows file not refused | 1: the holdout refusal test |
| The model ignored: the container gives the stages no model | 1: the container's model-id test |

  The position-id break is caught by the exact-input assertions, not by the hyphenated-id check: the tag scrub
  turns `spending-da` into `spending da`.
* **The no-evidence test** plants a distinctive evidence body in every `neg-two` card of the synthetic store,
  so a block that sent one would show it. The cites it checks are the planted cards' own.

## Before the ruling: the measurement (2026-11-25, read-only, counts only)

This section and the next are the proposal as the PM ruled on it, kept unchanged. The build's own counts are [above](#the-counts-reproduced-from-the-builder-the-pms-ruling-9).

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

## Before the ruling: the proposal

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

## Files changed

* **`packages/debate_core/src/debate_core/arguments/landscape/blocks.py`** (new): the block builder, pure.
* **`packages/debate_core/src/debate_core/application/landscape_block_stage.py`** (new): the block stage.
* **`packages/debate_core/src/debate_core/application/landscape_model_evaluation.py`**: the block evaluation
  (`ask_labelled_blocks`, `evaluate_labelled_blocks`, `BlockShape`, `BlockEvaluation`), the service's
  `evaluate_blocks` with its holdout refusal, and the repair scan by prompt id.
* **`packages/debate_core/src/debate_core/application/ports/classification_store.py`**: `ClassificationKey`
  gains `prompt_id` and `model_id`, read from the result; `NO_MODEL`.
* **`packages/debate_core/src/debate_core/application/position_classification.py`**: the lookup under the
  stage's prompt and model (`_model_key`), pruning by prompt id, and written lines keyed by their own key.
* **`packages/debate_core/src/debate_core/application/landscape_model_stage.py`**: the stage's `model_id`.
* **`packages/debate_cli/src/debate_cli/container.py`**: `landscape_block_stage`, the shared
  `_landscape_guard`, `_landscape_model_id`, and the evaluation's block stage and block cassettes.
* **`packages/debate_cli/src/debate_cli/commands/landscape.py`**: `--blocks`, `--max-cost`,
  `_evaluate_blocks`, and the single-sample tail moved into `_evaluate_first_sample` to keep the handler thin.
  The module's documentation covers both options.
* **`prompts/landscape/classify_block.md`** (new) and **`prompts/prompts.lock.json`** (its entry).
* **Tests:**
  * the three new files above;
  * `test_position_classification.py`: the key tests, the shared `stage()` helper naming the scripted model,
    and `AnsweringRouter` taking a model;
  * `packages/debate_cli/tests/test_landscape_command.py`: its stand-in stage names its scripted model.
* **`docs/data/landscape-model-evaluation.md`**: the block stage's setup and counts, round one's scores (the
  per-card one for comparison), the no-go, the block cassettes' unclean scan as the PM accepted it, and the
  PM's rule for any future model stage.
* **This report.**

## Deviations from the spec

1. **The premise is rewritten by the PM's ruling of 2026-11-25; the PM amends the spec in the next batch.**
   * The spec's first sentence, "Where v1-e32-t65's inheritance leaves a block unplaced", is void: t65 closed
     with no inheritance.
   * The block is the deciding section in file order, or the whole document (ruling 1).
   * The go/no-go is on the first sample: at most three operator-recorded rounds, each against 0.85, and at
     most $15 before the PM rules again.
   * The holdout is read only if a round reaches the bar. The stage is on by default only if the holdout
     meets it.
   * `ClassificationKey` gains the model.

   ac1 and ac2 stand as written. **The PM amended the spec on dev in `f9e8513`** (PM batch 2026-11-25): the
   description and ac2 now say this. The branch was synced onto it with `scripts/task sync` on 2026-12-02.
2. **The counts were run by the session, not the operator.** They are read-only, counts only, and finished in
   61 to 108 s, under the 115-second bound (working agreement 2). t65's were handed to the operator.
3. **No count script is committed** (ruling 9). The scratchpad's `counts/count_blocks.py` (before the build)
   and `counts/count_from_builder.py` (after) gave the same counts, recorded above.
4. **The token calibration read the holdout's cassettes' counts.** Before the proposal, it printed every kept
   classify cassette's number of answers, characters and tokens: no answer, label, row or text. Only the first
   sample's own recordings were used for the fit. The holdout's cassettes sit in the same directories.
5. **`packages/debate_cli/src` was changed, as the PM's rulings 6 and 7 allow:**
   * `container.py`, for the stages' model id and the block stage;
   * `commands/landscape.py`, for `--blocks` and `--max-cost`, with the handler kept thin.

   No `debate_core.integrations` module needed a change: the store's key is derived in the port.
6. **The prompt differs from the accepted draft in five places**, each needed by the rulings:
   * `status` is `released`, and the version is locked;
   * the changelog says what was ruled;
   * one sentence on headings says each card's change of headings comes with whether one is an answer heading,
     and what a break is (ruling 1's visible break);
   * the answer-heading bullet reads "a block or a card", since a card's own headings below the block's can be
     answer headings, as 1.3.1's per-card flag was;
   * the user turn names the per-card answer flag and the break entry.

   Every other line is the draft's.
7. **`--max-cost` is new on `landscape evaluate`.** Ruling 3 sets a $5 cap per round in the operator's block,
   and the evaluation had no option for one. It is the same option `search` and `daily` take, applied the same
   way.
8. **A card is asked about only in its own block.** Ruling 3 reads "ask every card of each block that is left
   for review". The proposal's 693 counted every left-for-review card of a labelled card's block, including
   cards whose own deciding section is deeper and which are asked about there. Asking each card once, in its
   own block, gives each card one answer and one key. That is the only rule a landscape run could use without
   two answers for one card. The first sample asks about 667 cards. Calls are packed in file order, so cassette
   keys are stable: 47 calls, not the 37 of the proposal's largest-first estimate. The cost is $2.73, not
   $2.47.

   **Confirmed by the PM's ruling of 2026-11-26 (3):** classify-once. Each card left for review is asked
   about once, in its own block: the deepest deciding section, or the whole document. Every block is shown
   whole. The 693 to 667 difference is the 26 cards that sit in a labelled card's block but have a deeper
   deciding section of their own. Each of them is shown in the wider block and asked about only in its own,
   which a first-sample run asks only when a labelled card is in it. 667 asked in 47 calls, 8 blocks split,
   is accepted.
9. **The policy citation, as ruled (8).** The code and the evaluation document cite nothing beyond the
   per-card stage's existing gate (Model provider use, through the router). The PM corrects the spec's
   citation.
10. **Dev's daily model budget is below one round.** Dev is held to $2.00 a day by policy
    (`DEV_DAILY_BUDGET_CAP_USD`). Round one is estimated at $2.73, and the budget guard holds each call's
    ceiling, about $0.29 on `deep_audit`. So the record block sets `models.budget_usd_daily` to $6 for its two
    commands only (`DEBATE_MODELS__BUDGET_USD_DAILY=6` on each command line). That is round one's $5 cap plus
    the per-card run's $1.

    **Authorized by the PM's ruling of 2026-11-26 (2):**
    * the override goes on those two command lines only, never in `.env` or the shell;
    * dev's $2.00 a day is the PM's ruling of 2026-10-27, and this run is authorized above it;
    * the monthly $50 ceiling stands, and `--max-cost 5` and `--max-cost 1` are the binding caps;
    * no resumable recording is built (follow-up 3 is withdrawn).

    The round cost $2.74 in all ($2.53 and $0.21), under both caps.
11. **The block cassettes' scan is not clean, and the scores are recorded.** Ruling 10 (2026-11-25) and ac2
    ask for every scan clean before scoring. One block cassette keeps one hit: a word on the disclosing teams'
    tournament list, in one model rationale, which no tag, heading or positions text the call sent held. The
    prompt-input scan is clean. **Accepted by the PM's ruling of 2026-12-02 (1):** the record holds counts
    only, rationales are never scored, and the stage stays off, so that cassette is never replayed in a run or
    shipped. It stays in the operator's local store, so the round can be reproduced, and falls under the purge
    runbook. Nothing from it is committed, pasted or published.

## Decisions and assumptions

* **The snapshot: 2026-11-03**, as proposed: the snapshot of t65's counts and of the holdout. The per-card 1.3.1
  run beside it uses the same snapshot (ruling 5). The holdout's own record run recorded the first sample at
  2026-10-20, and those cassettes are not used.
* **The route: `deep_audit`** (Claude Sonnet 4.6), through `--route deep_audit`, as the proposal said.
* **A budget refusal ends the run;** it is not an interruption. The cassettes already recorded stay. A record
  rerun asks about every card again, so a round stopped by the cap is the PM's to re-authorize.
* **The echo check** reads every tag of the asked card's block. The model is sent no evidence, so the block's
  tags are all of a card's text it could copy.
* **The fake provider** gets the model id `none`, so nothing it answered is reused across runs. That costs
  nothing.
* **`--blocks` refuses `--breakdown`.** Ruling 3 builds only what one record run needs, so the round is
  scored, not broken down card by card (follow-up 1).

### The relay prompt for the PM (round one's scan)

```text
v1-e32-t66, round one, 2026-11-30: recorded 2026-11-26 by the operator, replayed by the session with no model call; every count and score of each replay equals its recording's. No budget stop, no access refusal. The holdout not read; counts only.

Scores on the first sample (bar 0.85, pipeline):
- Block stage, landscape.classify_block 1.0.0: 21/41 = 0.512 (model alone 17/37 = 0.459), coverage 0.872. 667 asked in 54 calls (47 planned + 7 repairs); refused of all asked: BATCH_REFUSED 12, NO_POSITION 16, ECHOES_EVIDENCE 1. $2.53 at committed prices.
- Per-card 1.3.1, for comparison: 27/39 = 0.692, coverage 0.830. $0.21.
Both under 0.70: your ruling 4's last band (no further rounds, stage off, holdout unread, close on the record).

One stop before I record the scores: your ruling has every scan entry checked clean before scoring, and the block cassettes' scan is not clean. Every other scan entry is (block prompt inputs and repairs; all three per-card entries).
- What keeps it: one hit, in one block cassette, in one model rationale (1 of that call's 20). A single word on the disclosing teams' tournament list, no mark (not a JSON key, not a taxonomy word).
- Judged without printing it: written with a leading capital, more than four letters, not an acronym, not a dictionary word in either case, not a US state's name. Not in that call's sent tags and headings, nor in its positions text; the prompt-input scan saw no hit at all. So the model wrote a proper noun of its own that coincides with a tournament.
- Where it is: the operator's local cassette store only. Nothing committed or published holds it. Rationales are never scored, so the score is the same whatever the word is.

For your ruling:
1. Recommended: record both scores in docs/data/landscape-model-evaluation.md with the block cassettes' scan stated as unclean (the counts above, and that the cards sent did not hold the word), and close the task by ruling 4's under-0.70 branch. Why: the hit cannot move a score, the stage stays off so nothing replays or ships that cassette, and the scan did its job by catching a word no input held.
   Or: hold the record until the operator has judged the word in their terminal. That needs the block cassettes' terminal hit listing (follow-up 2), built first, for a task that is closing.
   Or: the operator deletes that one cassette. Not recommended: the round could then not be replayed, and its record not reproduced.
2. A finding for the epic, no action asked: a rationale can carry a name no card sent. Any stage that is wired and caches rationales would carry it too, and the scan catches it only where it runs.
```

### The relay prompt for the PM (round one)

```text
v1-e32-t66 (a block is classified from its tags in order): step 3 of your ruling of 2026-11-25 is built; stopped at round one's record block, for your authorization. No model, network or AWS call by the session; the holdout not read; counts only.

Built (debate_core.arguments, application, prompts; debate_cli src as rulings 6 and 7 allow):
- The block builder: the deciding section in file order (t65's nearest, counted), the whole document where nothing is placed, a break between the stretches of a split section, whole blocks to a call with at most 20 cards asked, a larger block split across calls that each show it whole. A block's cards hold only scrubbed tags and headings: no cite, evidence or placement is ever read into them.
- landscape.classify_block 1.0.0, released and locked: your accepted draft plus five edits the rulings needed (the break, a per-card answer-heading flag in the system and user turns, "a block or a card" in the answer-heading bullet, the changelog, released status). It declines as 1.3.1 does: null ("nothing in the block says which position the card serves") goes to the queue as NO_POSITION, and under 0.6 is below the threshold.
- ClassificationKey gains prompt_id and model_id, read from each result, no field added to a line. Tests: a hand-written deterministic line keys as the five-field key; an existing MODEL line keys under its prompt and model; a routing-file model change asks again about every card and moves no deterministic key. The stages are looked up under the routing file's model for their route.
- landscape evaluate --blocks (first sample only; a holdout rows file refused) and --max-cost.
- Red run: 27 failed against a refuse-nothing skeleton, then 83 passed. Ten planted breaks, all caught at assertions: cite in the input, evidence in the input, a placement sent (two ways), the deterministic key changed (two ways), the budget cap ignored (two ways), the holdout read, the model ignored.
- Counts reproduced from the builder (ruling 9), all matching the scratchpad: 4,941 blocks (3,962 deciding, 979 whole-document), 57,132 cards asked, 19 deciding blocks in more than one stretch; first sample 43 blocks showing 998 cards.

For your ruling:
1. Authorize round one: --blocks on deep_audit at snapshot 2026-11-03, taxonomy 1.5.1, --max-cost 5, and per-card 1.3.1 beside it, same day and snapshot, --max-cost 1. Estimated $2.73 for the round (47 calls, 667 answers; $5.46 if every call were repaired) and about $0.21 for the per-card run. Not on a Wednesday; the block refuses one, and today, 2026-11-25, is one, so the earliest run is Thursday 2026-11-26.
2. Dev's daily model budget is $2.00 by policy (DEV_DAILY_BUDGET_CAP_USD), under one round. The record block sets models.budget_usd_daily to $6 for its two commands only (DEBATE_MODELS__BUDGET_USD_DAILY=6 on each command line): authorize that, or rule otherwise. Without it the guard would stop the round at about two thirds. The alternative is a recording that resumes across days (follow-up 3), which does not exist yet.
3. Confirm the asking rule: each card left for review is asked about once, in its own block. Your ruling 3's "every card of each block that is left for review" counted 693 in the proposal, including cards a deeper section decides, which are asked about in that block. As built: 667 asked, 8 blocks split across calls, 47 calls in file order.
4. Before a second round, --blocks needs a breakdown of the first sample card by card to tune on, and a terminal listing of the block cassettes' scan hits. Neither is built (only what one record run needs). File them as this task's next step if round one misses the bar.

The record block is in the report's Operator follow-ups, ready for the operator once you authorize it. After it runs, the session replays both recordings with no call and records the scores in docs/data/landscape-model-evaluation.md.
```

### The first relay prompt (the proposal, before the ruling)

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

## Checks run (2026-11-30 to 2026-12-02)

* **The replays** (2026-11-30): both runs with `--model-mode replay --route deep_audit` at 2026-11-03, under
  `scripts/hard_stop.py 115`, with no model call. Each JSON equals the operator's recording, count for count.
* **The kept hit** (2026-11-30): the scan's own `cassette_hits`, run in-process over the replay with a
  scratchpad script, printed counts by field, kind and mark, then yes/no answers only. No word was printed,
  written or kept.
* **The sync** (2026-12-02): `scripts/task sync` rebased the branch onto `origin/dev` `f9e8513` with no
  conflict. Dev's commit changed specs and documents only, not code.
* **After the sync:** the node criterion (21 passed) and the task's four test files (83 passed). No code has
  changed since the affected set, linters and pyright below, so they were not rerun. The affected set stays
  with the pull request's `ci`.
* **The close-out, with the Goal Succeeded:** `scripts/validate_specs.py` OK, 692 files;
  `tests/specs` 82 passed; `scripts/check_command_blocks.py --base origin/dev` OK, 745 shell blocks;
  `scripts/docs_index.py --check-descriptions` OK, 73 documents.

## Checks run (2026-11-25)

* **The node criterion:** `uv run pytest packages/debate_core/tests -k "block and classif"`, run as
  `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests -k "block and classif"`:
  21 passed.
* **The changed test files:** the three new files and `test_position_classification.py`, 83 passed.
  `test_landscape_command.py`: 135 passed, after its stand-in stage named its model. Before that fix, 3 cache
  tests failed: they had reused results without a model id.
* **The tests nearest the change:** the stage, the evaluation, stance and holdout reading, the arguments model
  stage, the 1.3.1 prompt diff, the landscape command and evaluate tests, the container factories, help
  rendering and the evaluate smoke test. All 15 files ran, 377 passed, and the 3 failures above were fixed.
* **The always-run list and the CLI's wiring:** `tests/architecture`, `tests/specs`,
  `test_container_factories.py`, `test_app.py` and `test_help_rendering.py`: 379 passed.
* **The affected set.** `uv run scripts/affected_tests.py --run --slow`, bounded by `scripts/hard_stop.py 115`,
  chose 319 files. It stopped at its limit past 54%, with one failure: `test_prompt_lock.py`, because the new
  released prompt was not in the lock. `uv run scripts/lock_prompts.py` added it, and `--check` passed. Two
  bounded reruns followed:
  * the 84 landscape, classification, evaluation, model-stage, smoke and integration files reached about 95%
    with no failure;
  * the other 235 reached 71% with no failure.

  The set is over two minutes, so it is left to the pull request's `ci` (agreement 10).
* **The real-store probe:** `--blocks --route deep_audit` in replay stopped at the first call with
  `MISSING_FIXTURE_ERROR`, as it should with no cassette, in 25.5 s, writing nothing.
* **Linters and checks:**
  * `ruff format --check packages prompts`: 1,218 files formatted;
  * `ruff check packages`: clean;
  * `pyright` (whole project): 0 errors;
  * `lint-imports`: 20 kept, 0 broken;
  * `scripts/check_thin_handlers.py`: OK, with `landscape evaluate` at 15 statements;
  * `scripts/lock_prompts.py --check`: OK;
  * `scripts/validate_specs.py`: OK, 690 files;
  * `scripts/check_command_blocks.py --base origin/dev`: OK, 745 shell blocks, this report's among them;
  * `scripts/docs_index.py --check-descriptions`: OK, 73 documents.
* **The spec against `origin/dev`:** it matches apart from the phase. This was the local ref, not fetched.

## Operator follow-ups

**Done: the operator ran this on 2026-11-26.** Nothing more is asked of the operator. It is kept as the record
of what ran.

**Round one, authorized by the PM's ruling of 2026-11-26 (1)** (expected runtime 15 to 25 minutes: 47 block
calls and 3 to 5 per-card calls on `deep_audit`). Two conditions on when it runs:
* **Only after `v1-e40-t19`'s timed dry runs have finished, and never alongside them:** those runs measure
  their own time and peak memory.
* **Not on a Wednesday:** the block refuses one.

Run it from this task's worktree, which holds the code until it merges. First go to it:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t66-a-block-is-classified-from-its-tags-in-order
```

The block stops before any model call if:
* a `DEBATE_` variable is set, it is Wednesday, or a `caselist pull` is running;
* the first sample's check fails, is marked holdout, or does not show the coach's labels of 2026-11-06 (by kind
  advantage 16, aff 1, cp 7, da 5, k 9, none 2, t 7; by stance answers 9, reads 36);
* the Bedrock profile is not logged in.

Otherwise it records the block stage, capped at $5, then the per-card stage at 1.3.1 beside it, capped at $1.
Each command line sets dev's daily limit to $6 for itself alone (Deviation 10). The cassettes go to
`model-cassettes-deep_audit/`, under `landscape.classify_block/` and `landscape.classify_position/`. Nothing is
published.

```bash
SAMPLE=~/Documents/debate/landscape-review/policy-2026-27-nhi-coach-sample-labelled.csv
ROWS=~/.debate-research/dev/landscape/local-classifier/hspolicy26/policy-2026-27-nhi-coach-sample.jsonl
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; the PM's rulings keep record runs off Wednesdays"; elif pgrep -f "caselist pull" >/dev/null; then echo "STOP: a caselist pull is running; wait for it to finish"; elif ! CHECK=$(uv run debate-research --json landscape evaluate --caselist hspolicy26 --snapshot 2026-11-03 --sample "$SAMPLE" --sample-rows "$ROWS" --check-sample); then echo "$CHECK"; echo "STOP: the sample check failed; paste its JSON and record nothing"; elif printf '%s\n' "$CHECK" | grep -qF '"holdout"'; then echo "STOP: that rows file is the holdout's; record nothing"; elif ! printf '%s\n' "$CHECK" | grep -qF '"by_label_kind": {"advantage": 16, "aff": 1, "cp": 7, "da": 5, "k": 9, "none": 2, "t": 7}' || ! printf '%s\n' "$CHECK" | grep -qF '"by_stance": {"answers": 9, "reads": 36}'; then echo "$CHECK"; echo "STOP: these are not the coach's labels of 2026-11-06; paste this JSON and nothing else"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock --no-cli-pager >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; else DEBATE_MODELS__BUDGET_USD_DAILY=6 uv run debate-research --json landscape evaluate --caselist hspolicy26 --snapshot 2026-11-03 --sample "$SAMPLE" --sample-rows "$ROWS" --blocks --model-mode record --route deep_audit --max-cost 5; DEBATE_MODELS__BUDGET_USD_DAILY=6 uv run debate-research --json landscape evaluate --caselist hspolicy26 --snapshot 2026-11-03 --sample "$SAMPLE" --sample-rows "$ROWS" --model-mode record --route deep_audit --max-cost 1; fi
```

**What to paste back: the two JSON objects, and nothing else.** They hold counts, ids and scores only.

* **The block run:**
  * `data.blocks` (or `error.details.blocks`): `blocks` 43, `cards_shown` 998, `cards_asked` 667,
    `calls_planned` 47, `labelled_left_for_review` 43, `labelled_placed_by_headings` 4;
  * `asked` 667, and `calls` 47 or more (repairs add calls);
  * `pipeline.accuracy` against `target` 0.85 is the bar;
  * the `scan` entries `prompt_inputs`, `cassettes` and `repair_cassettes` with `clean`.

  Exit 0 means the bar is met and every scan is clean. Exit 1 `EVALUATION_BELOW_BAR` carries the same counts
  in `error.details`.
* **The per-card run:** `asked` 47, its `pipeline`, and its scans, for comparison only.
* **A stop** before any answer (`MODEL_ACCESS_DENIED`), or partway (`BUDGET_EXCEEDED_ERROR`, the $5 cap):
  paste it, and do not run the block again before the PM has read it.

Then the session replays both recordings with no model call (`--blocks --route deep_audit`, and the per-card
evaluation on `--route deep_audit`, both at 2026-11-03). It checks that every scan entry is clean before
scoring, and records both scores in `docs/data/landscape-model-evaluation.md`, the per-card one marked "for
comparison". A `BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED` goes back to the PM before anything is run
again.

**What follows, by the PM's ruling of 2026-11-26 (4),** read on round one's pipeline score on the first
sample:
* **0.85 or above:** no tuning. Wire the stage, then stop for the PM's authorization of the holdout's one record
  run.
* **0.70 or above, under 0.85:** as this task's next step, build two things, propose round two's prompt edits,
  and stop for the PM:
  * the card-by-card breakdown of the first sample to tune on: counts, label and answer ids, and tags only, no
    evidence, cite, school or team;
  * the terminal listing of the block cassettes' scan hits, for the operator's terminal only and never
    pasted.
* **Under 0.70:** no further rounds. Both scores are recorded, the stage stays off by default, the holdout stays
  unread, and the task closes on the record: ac2 is met by its "if none does" branch.

## Follow-up work

1. ~~A breakdown for `--blocks`, before round two.~~ Not needed: round one scored under 0.70, so no round
   two (ruling 4).
2. ~~The scan's hit listing for block cassettes.~~ Not needed, for the same reason. The one kept hit was
   judged by counts and yes/no answers (Deviation 11).
3. ~~A recording that resumes.~~ Withdrawn: the PM's ruling of 2026-11-26 (2) authorizes round one above dev's
   daily cap, and builds no resumable recording.
4. **The routing change in `v1-e41-t20`.** That task moves the routes to the 5.x models, and with the new key
   it misses every cached MODEL result once, by design. Its report should expect the re-asking.
5. **The PM's rule for any future model stage (2026-12-02):** before a stage is turned on, the name scan runs
   over every cached rationale and cassette, not only the inputs, and a hit blocks the stage. It is written in
   `docs/data/landscape-model-evaluation.md`. The PM carries it into E32's notes; nothing is built here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-02

**Notes:**

Accepted. ac1, ac2 (by its "if none does" branch) and the node criterion pass, and the Goal is `Succeeded`.

* **The order was kept.** The proposal was committed with no code (`45bdc8b`), ruled on 2026-11-25, and the
  first code commit follows it. Round one was recorded only after the PM's authorization of 2026-11-26,
  after `v1-e40-t19`'s timed runs, under its caps: $2.74 in all.
* **The result is a clean no-go, and it is informative.**
  * Block context scored 21/41 = 0.512, below the per-card prompt's 27/39 = 0.692 on the same sample, day
    and taxonomy.
  * Most of the gap is declining, not wrong answers: 12 `BATCH_REFUSED` and 16 `NO_POSITION`.
  * Both are under 0.70, so ruling 4 ends the rounds. The holdout was never opened, and the stage stays off.
    V1's landscape ships deterministic.
* **The evidence.**
  * Red: 27 failed against a refuse-nothing skeleton. The deterministic-line test passed red, as a pin on
    unchanged behaviour should. The vacuous replay test was caught and tightened.
  * Ten planted breaks, the PM's four among them, were each caught at an assertion.
  * The builder reproduces every scratchpad count. The three rows that differ are explained by the
    classify-once rule the PM confirmed.
  * Both replays equal their recordings, count for count.
* **The scan departure is handled as ruled.** One hit sits in one rationale. It was judged by counts and
  yes/no answers without ever printing the word, and the cassette stays local (Deviation 11). The rule for
  any future model stage is written into the data document, and the PM carries it into E32's notes.
* **Deviations 1 to 11 are accepted.**
  * Deviation 4 (the token calibration read the holdout cassettes' counts) is acceptable: it read counts
    only, no answer, label or text, and the fit used the first sample's recordings alone.
  * Deviation 2 (the session ran its own read-only counts within the bound) is accepted.
* **The key change (ruling 6) stays.** Deterministic lines key exactly as before, and a routing-file model
  change misses every MODEL result by design. Follow-up 4 rightly tells `v1-e41-t20` to expect the
  re-asking.
* **The checks.** The affected set is left to the pull request's `ci` (agreement 10), with the prompt lock
  fixed and `--check` passing. **Merge on a green `ci`.**
* **The PM's batch:** `v1-e05-t14` loses its premise (no model stage in V1's landscape), and is cancelled
  or moved to V1.x. E32's notes gain the rationale-scan rule.

`scripts/task pr`
