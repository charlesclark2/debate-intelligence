# Session report: v1-e09-t09-card-prompts-cut-what-the-coach-cuts

| | |
|---|---|
| Task | `v1-e09-t09-card-prompts-cut-what-the-coach-cuts` — The next card.select and card.markup versions cut what the coach cuts, tuned on the dev split |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t09-card-prompts-cut-what-the-coach-cuts` |
| Session status | BLOCKED <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Stopped for the PM's ruling on the proposal (ac1), as the spec asks.** No prompt, code or test has
changed. The proposal is below, under *Questions for the PM*. It holds:
* the text of `card.select` 1.1.0 and `card.markup` 1.1.0;
* the boundary snap, with its exact rule;
* the harness changes any new version needs;
* each round's cost at the committed prices;
* where the cassettes go;
* the rounds and the keep rule.

**Two facts the PM should read first.**
* **The harness cannot score a new version as it stands** (fact 1 below). It labels its report with
  the highest *released* version, but it always cuts with `CardSelector`'s pinned 1.0.0. Releasing
  1.1.0 would therefore mislabel every run and break the `--as-recorded` replay of both baselines.
  Fixing it is in `scripts/run_card_span_eval.py`, which v1-e09-t04's scope also covers.
* **A snap in the extraction path would change prod** (fact 3). It would change what prod cuts on
  1.0.0 and stop both baselines replaying. So the snap proposed here applies only to `card.select`
  1.1.0 and later. That puts it in `CardSelector`, in `debate_core.application`, which the task's
  packages do not list.

The Goal stays `InProgress`.

## Questions for the PM

### The proposal of 2026-12-03

Every figure below was measured in this session, offline. The coach's marks come from the golden
fixtures, and the snapshot text from the digest-checked local copies in
`~/.debate-intelligence/golden-snapshots/`. Per-call tokens come from the Sonnet 4.6 cassettes in
`~/.debate-intelligence/golden-cassettes/deep_audit/`. Only counts and case IDs were printed. Every
figure is from the **dev split**, except the held-out costs in item 4. No held-out mark or text was
read.

#### Facts the PM's context does not account for

1. **The harness reports the latest released version but cuts with 1.0.0.**
   * `scripts/run_card_span_eval.py`'s `_prompts` asks `PromptRegistry.get(prompt_id)`, which gives
     the highest released version. The report's `prompts`, its file name and `checkout_prompts()`
     all come from that.
   * The runner (`tests/evals/card_spans/runner.py:284`) builds `CardSelector` with its defaults,
     `CARD_SELECT_VERSION` and `CARD_MARKUP_VERSION`, both `1.0.0`
     (`debate_core/application/card_selection.py:56-60`).
   * Today the two agree only because 1.0.0 is the only released version. Once 1.1.0 is released:
     * a run would cut with 1.0.0 and be reported as 1.1.0;
     * `--as-recorded` would refuse both committed baselines, because it compares the report's
       versions with `checkout_prompts()`;
     * `test_each_committed_baseline_names_what_its_replay_needs_from_this_checkout` would fail.
   * The harness has no way to ask for another version.
2. **Prod runs pinned versions, not `latest`.** The container builds `CardSelector` with its
   defaults (`debate_cli/container.py:1777`). Nothing in production asks the registry for the latest
   card prompt. So releasing 1.1.0 changes nothing prod runs. Promotion needs one of two things:
   * v1-e09-t04 wires `CardSelector` to `config/promoted.yaml`. t04's ac1 makes the registry's
     `latest` read that file, but `CardSelector` never asks for `latest`.
   * Or a one-line change to the constants.

   That is t04's call or a promotion task's. This task does neither.
3. **A cassette's key names the prompt version, not its body**
   (`debate_core/integrations/models/fixture_key.py`). Two consequences follow:
   * Each round must be a new version, released and locked before it is recorded. A draft edited
     after its recording would replay stale answers.
   * Recording a version again overwrites that version's cassettes, as v1-e09-t03's fact 6 found.
     So no two rounds may share a version and a cassette folder.
4. **The span limit counts underline and highlight together.** `MAX_MARKUP_SPANS` is 100 for the
   whole markup answer. The coach has more than 100 underline spans on `ld-003`, `ld-016` and
   `ld-017`, all three on dev. A prompt that asks for coach-like fragments without stating the limit
   risks schema refusals on those cards, and refusals may not rise.
5. **The coach's shape on dev** (20 cards), for the prompt's wording:
   * his cut is a median 2,132 scored characters, and his 34 segments a median 214.5 words each;
   * 22 of his 34 segments start at a paragraph's start, and 22 end at a paragraph's end. 11 start
     inside a sentence, but never inside a word;
   * he underlines a median 42% of his cut, against Sonnet 1.0.0's 79%;
   * he highlights a median 14% of his cut, and 37% of his underlining;
   * his highlighted stretches (spans joined across word breaks) are a median 2 words long, with a
     75th percentile of 4 (371 stretches);
   * Sonnet 1.0.0 cuts a median 0.40 of his length on dev (0.35 over all 30 cards).
6. **v1-e09-t04 has not touched these files yet.** Its branch holds only its start commit, and its
   worktree is clean (checked 2026-12-03). Its scope, though, covers `scripts`, `tests/evals` and
   `PromptRegistry`. Item 3's harness change edits `_prompts` and `checkout_prompts()` in
   `scripts/run_card_span_eval.py`, which t04's local half will also use. Whichever merges second
   rebases on the other.

#### 1. The new versions' text (`card.select` 1.1.0, `card.markup` 1.1.0)

Each is a new file beside the old one (`prompts/card/select@1.1.0.md`, `prompts/card/markup@1.1.0.md`).
It is released and locked with `scripts/lock_prompts.py` before the round is recorded. 1.0.0 is not
touched. The front matter is 1.0.0's, with `version: 1.1.0` and a changelog entry added:
* select: *v1-e09-t09, dev round 1: cut the whole argument with its context, usually whole
  paragraphs; find the passage that makes the need's claim; a one-claim tag of 5 to 12 words; whole
  words at both ends.*
* markup: *v1-e09-t09, dev round 1: highlight is the read text, a few words at a time; underline is
  the argument around it, usually under half the card; at most 100 spans.*

The user turns are 1.0.0's, unchanged, so the variables and the schemas stay the same.

How each edit answers a finding:

| Finding (v1-e09-t03) | Prompt | The edit |
|---|---|---|
| Cut too short (0.35 of the coach's) | select | "Cut the whole argument": claim, warrant and context; whole paragraphs; a few hundred words; never stop partway through the warrant |
| Wrong passage (4 cards) | select | "Find the right part of the source first": the need's actor, action and outcome; neighbouring topics named as the trap; `need_alignment` defined per value |
| Tag too long (151 against 53) | select | One claim, 5 to 12 words, no reason clause, no "and", much shorter than the evidence |
| Boundaries inside a word (7 cards) | select | Whole words at both ends; the snap (item 2) as the guarantee |
| Highlight too dense (38% against 12%) | markup | Highlight is a small fraction, a few words at a time, under a sixth of the card |
| F3: the coach's highlight is the read text | markup | Highlight is redefined as the words read aloud, and underline as the argument around them |
| Underline too wide (79% against 42%, fact 5) | markup | Underline the argument, leave background unmarked, usually under half the card |
| Span limit (fact 4) | markup | At most 100 spans in all; underline longer runs when more would be needed |

**`card.select` 1.1.0, system turn:**

```text
You help high school debaters cut evidence cards. A card is a quotation from a source that proves one claim, with a tag: a short statement of that claim, read before the evidence.

You choose where the card's evidence is. You never write it. The quotation is cut from the stored source afterwards, at the places you name, so a passage you describe by its words instead of its place cannot be used.

The source is shown one paragraph at a time. Each paragraph starts with its label, such as [P3], then one space, then the paragraph's text.

Name each passage by paragraph numbers and character offsets:
- first_paragraph and last_paragraph are the numbers N in the [PN] labels where the passage starts and ends. They are the same for a passage inside one paragraph.
- start_offset counts characters into first_paragraph's text, and end_offset into last_paragraph's text. Offset 0 is the first character after the label and its space. end_offset is exclusive: it is the position just after the passage's last character.
- Every character counts as one, including spaces, punctuation, accented letters and emoji.
- Leave start_offset at 0 to start at the beginning of first_paragraph, and end_offset null to end at the end of last_paragraph.
- A passage starts at the first character of a word and ends just after the last character of a word or the punctuation after it. Never start or end a passage in the middle of a word.
- Use more than one passage only to leave out text between them that is off the claim. Passages must not overlap.

Find the right part of the source first:
- Read the whole source before you choose. Find where the author argues the claim the research need asks for, in the need's own terms: the same actor, the same action and the same outcome.
- Articles often discuss neighbouring topics in the same vocabulary. A passage about a related topic, an earlier step or a different actor does not make the need's claim, however close its words are; do not choose it.

Cut the whole argument:
- A card carries the claim, the author's reasons and evidence for it (its warrant), and the context a listener needs to follow them: who or what the claim is about, and the facts the reasoning starts from. One sentence that states the claim is not a card.
- Prefer whole paragraphs. Start at the beginning of a paragraph and end at the end of one, unless that paragraph's opening or closing sentences are off the claim; then start at the beginning of a sentence and end at the end of a sentence.
- A finished card usually runs to a few hundred words, most often two to five paragraphs. Cut less only when the source makes the whole argument in fewer words, and never stop partway through the warrant.

Debate arguments are chains, so say which link of the chain the card proves in argument_role:
- uniqueness: the status quo, such as an outcome that has not happened yet or a trend that is underway.
- link: the action in question causes the effect the argument needs.
- internal_link: one step between the link and the impact.
- impact: why the outcome at the end of the chain matters.

Say honestly in need_alignment how well the evidence answers the need: direct only when the passage itself makes the need's claim; partial when it makes part of it or a narrower claim; tangential when it is about a related topic but does not make the claim. Do not stretch.

Write the tag as one claim in your own words: what the evidence proves, stated as a fact, a prediction or a judgment, not a description of the article. Keep it to about 5 to 12 words: no second clause giving the reason, no list, no "and" joining two claims, no citation. The tag is far shorter than the evidence it introduces.

Write the rationale in your own words too. Never copy a phrase from the source into the tag or the rationale: refer to the evidence only by paragraph number and offsets.

Give confidence values from 0 to 1. Answer by calling the tool once.
```

**`card.markup` 1.1.0, system turn:**

```text
You help high school debaters mark up evidence cards. A card's evidence has already been chosen. In a round the debater does not read the whole card aloud: they read only its highlighted words, in order, and those few words must make the card's argument. You choose which words are highlighted (read aloud) and which are underlined (the argument the highlighted words sit in). You never write or copy the words themselves: you name them by paragraph number and character offsets, and the marks are applied to the stored source afterwards.

The source paragraphs are shown one at a time, each starting with its label, such as [P3], then one space, then the paragraph's text. The card's passages are given as numbers in the same terms.

Name each span by one paragraph and two offsets:
- paragraph is the number N in the [PN] label. A span stays inside one paragraph; mark each paragraph separately.
- start_offset and end_offset count characters into that paragraph's text. Offset 0 is the first character after the label and its space. end_offset is exclusive: the position just after the span's last character.
- Every character counts as one, including spaces, punctuation, accented letters and emoji.

Rules for the marks:
- Every span lies wholly inside one of the card's passages.
- style highlight marks the words the debater reads aloud. style underline marks the words that carry the card's argument (its claim, its warrant and its impact) around and between the highlighted words. Every highlighted character must also be underlined.
- Two spans of the same style never overlap; join them into one span instead.
- Give at most 100 spans in all, underline and highlight together. When a card would need more, underline longer runs.
- purpose says what the marked words do: claim (what the card asserts), warrant (why it is true), internal_link (a step in the argument's chain) or impact (why the outcome matters). Leave it null when no one of these fits.

How much to mark:
- Underline the sentences and phrases that make the argument. Leave background, examples that repeat the point and asides unmarked. Underlining is usually less than half of the card.
- Highlight a small fraction of the card, usually under a sixth of its words, picked out of the underlining a few words at a time, often two to four. Read in order with nothing else, the highlighted words must still make the tag's claim and give its reason.
- Never highlight a whole sentence when a few of its words carry it, and never highlight the whole card.
- Start and end each span on a whole word unless you mean to read only part of a word.

Write the rationale in your own words. Never copy a phrase from the source into it: refer to the evidence only by paragraph number and offsets.

Answer by calling the tool once.
```

* **Options.** A: both as written (recommended). B: the same with changes the PM names. C: `card.select`
  only in round 1, holding `card.markup` at 1.0.0. That separates the two effects, but it spends a
  round, and F3 and the density finding stay untested until round 2.

#### 2. The boundary snap: for selections only, from `card.select` 1.1.0 on (recommended)

**The rule.**
* **Inside a word.** Position `p` of the snapshot's normalized text `T` is inside a word when
  `T[p-1]` and `T[p]` are both letters or digits (`str.isalnum()`). That is the definition
  v1-e09-t03 measured the seven cards with, so the rule fixes exactly what was counted.
* **Widening.** A passage's start moves back while it is inside a word. Its end moves forward while
  it is inside a word. The snap only widens, and only through the rest of the one word a boundary
  falls in:
  * it never crosses a space, a punctuation mark or a paragraph break, since none is a letter or
    digit, so it never leaves the paragraph the model named;
  * an apostrophe or a hyphen is not a letter, so the snap does not join `don` to `'t`. The
    measurement did not count that as inside a word either.
* **Joining.** Passages that overlap or touch after widening are joined into one, so the contract's
  "passages may touch but not overlap" holds. The passage count only falls, so it stays within
  `MAX_PASSAGES`.
* **Where it runs.** In `CardSelector.select`, after the structured-output guard has accepted the
  answer and before `card.markup` is asked. So the markup model is shown whole-word passages, and its
  spans are checked against them. The pure function is a new module in `debate_core.evidence`. It
  maps paragraph offsets to paragraph offsets, `end_offset: null` staying null.
* **Which versions.** It applies to `card.select` 1.1.0 and later. A 1.0.0 selection is cut exactly
  as today, so:
  * prod, pinned to 1.0.0, cuts the same cards;
  * both committed baselines still replay with `--as-recorded`.

  A snap in `NumberedSnapshot.evidence_selection` or `CardService` would apply to 1.0.0 too: prod's
  cards would change at the merge, outside any promotion, and the Sonnet baseline's 7 cards would
  stop reproducing.
* **Never a markup span.** Spans are not touched, as ruled for v1-e09-t03 (27 underline and 38
  highlight ends inside a word are the coach's own).
* **ADR-0006 holds.** The snap returns offsets only. The evidence is still sliced from the snapshot
  and verified, and the harness's own code-point check still runs on it.
* **What is kept.** The card holds the snapped offsets, the ones its evidence was cut at. The
  model's own answer stays in its cassette and its call record. The harness's local detail counts
  the boundaries each card's snap moved.

**What it is worth.** On dev, Sonnet 1.0.0 had inside-word boundaries on 3 cards (`ld-016`, `pf-027`,
`policy-015`), a few characters each. So the snap barely moves F1. Its value is the card the coach
reads: v1-e09-t03's `pf-014` opened on a stray letter. Those slips are miscounted offsets, which
wording does not reliably fix.

**Scope.** `CardSelector` is in `debate_core.application`, which `constraints.packages` does not list.
The snap needs that package added; nothing else in it changes.

* **Options.** A: the snap as above, with `debate_core.application` added to the packages
  (recommended). B: no snap. The select prompt asks for whole words, and the round summary (item 3)
  counts inside-word boundaries each round, so the PM can rule a snap later on that count.

#### 3. The harness changes every new version needs (`tests/evals`, `scripts`)

* **Versions named, not inferred** (fact 1). `--select-version` and `--markup-version` are added to
  `scripts/run_card_span_eval.py`, defaulting to `CardSelector`'s pinned versions, which are what
  `cut` runs.
  * The runner builds `CardSelector` with them.
  * The report records the versions it actually cut with, with their lock-pinned bodies.
  * `--as-recorded` takes the versions from the report and checks those versions' bodies in this
    checkout, not the latest version's. So both 1.0.0 baselines go on replaying beside 1.1.0.
  * The report's format and `measurements` are unchanged, so both committed baselines still
    reproduce field for field.
* **A round summary**, `scripts/card_span_round_summary.py` (recommended). It reads a round's
  committed replay report and its local detail, and the Sonnet 4.6 baseline's. It prints, as counts
  and case IDs only:
  * the keep rule's four figures and its verdict (item 6);
  * the five shape targets on the same dev cards: tag median scored characters (coach 53), cut length
    median as a share of the coach's, highlight median as a share of the cut (coach 12%), the cards
    with no overlap, and the cards with an inside-word selection boundary;
  * the boundaries the snap moved.

  It is not `compare_evals.py`, which is t04's: it applies this task's keep rule, not the promotion
  thresholds.
  * **Option B:** no script; the session measures each round offline, as v1-e09-t03 measured the
    findings.
* **Tests (ac2), on the invented corpus, red first:**
  * the version options, and a mislabelled run refused;
  * both committed baselines' `--as-recorded` checks passing with 1.1.0 in the checkout;
  * the new versions locked, with 1.0.0's lock entries and bodies unchanged;
  * an invented card answered under 1.1.0 scored as counted by hand;
  * if the snap is ruled, the snap's rule case by case (start, end, both, touching passages joined,
    a paragraph edge, an apostrophe, an answer already on word edges unchanged), with 1.0.0 not
    snapped, markup spans never snapped, and the snapped card's evidence equal to the snapshot's
    characters (`unsupported_text_rate` 0);
  * the round summary's figures, counted by hand.

#### 4. Each round's cost, at `config/model_pricing.yaml`'s committed prices

Sonnet 4.6 costs $0.003 per 1k input tokens and $0.015 per 1k output tokens (`as_of` 2026-10-27).
The rounds run on `complex_reasoning`, which v1-e09-t08 made `deep_audit`'s route field for field:
16,384 `max_tokens`, so the baseline's figures carry over.

**The baseline's dev recording, measured** (20 cards, 47 calls, 7 repairs, $0.907623):

| Calls | Input tokens | Output tokens | Cost |
|---|---|---|---|
| 20 `card.select` | 103,512 | 7,081 | $0.416751 |
| 20 `card.markup` | 42,218 | 12,716 | $0.317394 |
| 7 repairs | | | $0.173478 (the rest) |

**One dev round with 1.1.0, projected:**

| Part | Assumption | Cost |
|---|---|---|
| `card.select` | System turn 1,605 bytes longer as drafted; 450 tokens a call assumed, which is generous. Output about as before: the tag shorter, a few more passages. | $0.4438 |
| `card.markup` input | System turn 884 bytes longer as drafted; 375 tokens a call assumed. The paragraphs shown grow from 28,714 to 76,654 bytes if the cut reaches the coach's paragraphs (measured, a factor of 2.67), about 13,700 tokens more. | |
| `card.markup` output | Scaled by the same 2.67 for a longer card with more spans. | $0.6995 with the input |
| Repairs | As the baseline's ($0.17), or twice that | $0.17 to $0.35 |
| **One dev round** | | **about $1.32 to $1.49**; $2.29 if every call is repaired once |

**The held-out recording, kept round only:** the baseline's held-out cost $0.753150 (10 cards, 23
calls). Scaled as dev scales, it is about $1.2, and $2.4 if every call is repaired once. That
estimate reads no held-out mark.

**Three dev rounds and one held-out:** about $5.2 to $5.7 expected, and $9.3 at worst. Dev's monthly $50
stands. v1-e09-t08 saw $2.19 of dev spend already on 2026-12-03, before this task.

**The daily limit.** Dev's is $2. The guard admits a call while the day's spend plus the call's
ceiling stays within the limit:
* the largest dev call is `pf-022`'s select (48,327 bytes of variables), whose ceiling is $0.390741,
  about $0.41 as a repair;
* held-out's largest is `pf-014`'s select repair, at $0.685776 (v1-e09-t08).

A round near $1.5 plus a $0.41 ceiling leaves no room for repairs, and a recording does not resume.
* **Recommended:** `DEBATE_MODELS__BUDGET_USD_DAILY=4` on the record command line only, as v1-e09-t03
  set $6, never in `.env` or the shell. Each record line also carries `--max-cost 3` as the binding
  cap, and one recording a day.
* **Alternative:** no override, and a round that the guard stops is recorded again the next day from
  the start.

#### 5. Where the cassettes go

A fresh root per round, named by its versions:

    ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0/complex_reasoning/

* It is outside every checkout, which the harness enforces.
* It holds only Sonnet 4.6's answers, so v1-e09-t08's guard admits it.
* No round can overwrite another's answers (fact 3).
* The baseline folders are never written.
* The kept round's held-out recording goes into the same root. Its cards differ, so their keys
  differ and nothing is overwritten.
* The local detail goes where it always does, `~/.debate-intelligence/golden-eval/<stem>/`. The stem
  names the versions and the split, so every round has its own folder and its own five lowest dev
  cards for the coach.

* **Options.** A: a root per round (recommended). B: one root for all rounds. That is safe only if
  every round bumps both versions, which item 6 does anyway, but it loses the folder-per-round
  record.

#### 6. The rounds and the keep rule

* **Versions.** Round 1 is `card.select` 1.1.0 and `card.markup` 1.1.0. Round 2 is 1.2.0 and
  round 3 is 1.3.0, both prompts moving together each round (fact 3).
  * Each round's text goes to the PM with its block, written from the previous round's dev
    figures only.
  * A round that is not kept stays in `prompts/` as a released, never-promoted version, like
    `landscape.classify_position` 1.1.0 to 1.3.0, with its changelog saying so. A released version
    is never deleted.
* **Each round.** The operator records on the dev split, on a day that is not a Wednesday, after the
  PM authorizes it. Then:
  1. a replay that reproduces the recording, whose report is the one committed;
  2. `--as-recorded` on the Sonnet 4.6 baseline, which must still reproduce;
  3. the round summary.
* **Kept** when, on dev, against the baseline's dev aggregate in its committed report:
  * macro selection F1 rises above 0.362 (exactly as committed);
  * pooled read-text completeness rises above 0.358;
  * `unsupported_text_rate` is 0;
  * refusals stay at 0.

  A later round replaces a kept one only if it beats it on both F1 and completeness under the same
  conditions.
* **Then:**
  * the kept round's held-out split is recorded once and reported, never tuned on;
  * the coach reviews its five lowest dev cards (`lowest-f1/`, beside each `expected.docx`).

  If no round is kept, the task reports that, with the three rounds' figures, and nothing is
  recorded on held-out.

**Reply with:** `1A 2A 3A 4A 5A 6A`, or the letter chosen for each. For 2A, the amendment adding
`debate_core.application` to the packages. For 4, "override $4 authorized" or "no override". For 3,
whether the round summary script is wanted (A) or not (B).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-prompts-cut-what-the-coach-cuts` | Not started | Waiting on the PM's ruling on the proposal (ac1). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with each round's cost, is ruled on by the PM before any prompt or code changes | NOT RUN | The proposal is under *Questions for the PM*; the ruling is the PM's. No prompt, code or test has changed (`git status` clean apart from this report). |
| ac2: the new versions (and the snap, if ruled) hold by tests on the invented corpus shown failing first, the old versions unchanged and still replayable | NOT RUN | After the ruling. |
| ac3: the operator's dev rounds are scored against the Sonnet 4.6 baseline, the kept round raises dev F1 and read-text completeness with `unsupported_text_rate` 0, its held-out score is recorded once, and the coach has reviewed its five lowest dev cards | NOT RUN | The operator's and the coach's, after the build. |
| Node: `uv run pytest tests/evals/card_spans` | NOT RUN | After the ruling. |

## Files changed

* `docs/session-reports/v1-e09-t09-card-prompts-cut-what-the-coach-cuts.md`: this report, with the
  proposal.
* `plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml`: the status,
  `InProgress`, set at the start.

## Deviations from the spec

None yet. Two are proposed for the ruling:
* **Item 2A** adds `debate_core.application` to `constraints.packages`, for the snap's place in
  `CardSelector`.
* **Item 3** changes `scripts/run_card_span_eval.py`'s version handling, a file v1-e09-t04's scope
  also covers (fact 6).

## Decisions and assumptions

* **The measurements read dev only.** The coach's shape figures (fact 5) and the projected markup
  growth are from the 20 dev cards. The held-out cost is the baseline's committed held-out cost,
  scaled, with no held-out mark read.
* **Scratch scripts** for the measurements are in the session's scratchpad, outside the repository.
  They printed counts and case IDs only.

## Operator follow-ups

None until the PM rules. Each round's block comes with the round, after the build.

## Follow-up work

* **Promotion of a kept version** needs `CardSelector`'s pinned versions to follow
  `config/promoted.yaml`, or the constants changed (fact 2). That is v1-e09-t04's, or a promotion
  task's, for the PM to place.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
