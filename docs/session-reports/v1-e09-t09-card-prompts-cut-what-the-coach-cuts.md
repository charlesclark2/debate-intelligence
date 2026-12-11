# Session report: v1-e09-t09-card-prompts-cut-what-the-coach-cuts

| | |
|---|---|
| Task | `v1-e09-t09-card-prompts-cut-what-the-coach-cuts` — The next card.select and card.markup versions cut what the coach cuts, tuned on the dev split |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t09-card-prompts-cut-what-the-coach-cuts` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Built, as the PM ruled on 2026-12-03 (1A 2A 3A 4 modified 5A 6A).** Round 1's record block is
handed over below, and the session stops there.
* **New prompt versions.** `card.select` 1.1.0 and `card.markup` 1.1.0 carry the ruled text, in
  `prompts/card/select@1.1.0.md` and `markup@1.1.0.md`. Both are released and locked; 1.0.0 is
  untouched.
* **The selection snap.** It widens a passage to whole words and joins passages that then meet
  (`debate_core.evidence.word_edges`). It runs in `CardSelector.select` from `card.select` 1.1.0 on,
  before `card.markup` is asked. A 1.0.0 selection is used as answered, and markup spans are never
  touched.
* **The harness.** It now cuts with the versions it is told (`--select-version`,
  `--markup-version`, defaulting to the pinned 1.0.0). Its report names those versions and
  `model.repair`. `--as-recorded` cuts with the report's own versions, and the local detail counts
  the boundaries each card's snap moved.
* **The round summary.** `scripts/card_span_round_summary.py` prints the keep rule's verdict and the
  five shape targets, as counts and case IDs only.

**Evidence.**
* **Red, then green.** 59 failed, 28 passed and 6 errors against skeletons (`4e0a7e8`); 144 passed
  at `c041d38`.
* **Planted breaks.** All 12 were caught on assertions, the PM's five among them.
* **Both committed baselines still replay** with `--as-recorded` from the real local cassettes,
  with 1.1.0 in the checkout, and the committed files are byte-identical.
* **No call-site version constant or `config/promoted.yaml` changed.** Prod keeps cutting with 1.0.0.

**Round 1 is recorded and kept (2026-12-04).** The operator recorded `card.select` 1.1.0 and
`card.markup` 1.1.0 on the dev split. The replay reproduces the recording, and the Sonnet 4.6
baseline still reproduces as recorded. On dev:
* macro selection F1 rose from 0.3619 to 0.5146;
* pooled read-text completeness rose from 0.3585 to 0.4097;
* `unsupported_text_rate` stayed 0, with no refusals;
* it took 46 calls and 6 repairs, for $0.99.

The round's report is committed at `6093a0b`.

**Round 2 is ready to record (the PM's ruling B, 2026-12-04).**
* `card.select` 1.2.0 and `card.markup` 1.2.0 carry the proposed text with the PM's wording. Both
  are released and locked (`33b96d4`); 1.0.0 and 1.1.0 are untouched, and no prod constant changed.
* The round summary now also lists, with `--kept`:
  * every dev card's F1 against the kept round's, as improved, unchanged or dropped, which names
    `ld-016`, `pf-010`, `policy-003`, `pf-026` and `pf-027` among the 20;
  * the most markup spans on any card, and the cards at the 100-span limit;
  * the round's calls, repairs and cost.
* **Tests.** The summary's new tests ran red first (7 failed over skeletons, `96844a5`), then green
  (`6868b49`). 8 planted breaks were then run against them. One got through, because the invented
  world gives the baseline and the round the same markup; it is caught by a test added at
  `d9fff8f`.
* Round 2's block, with the PM's usage check, is under *Operator follow-ups*. It is the day's
  second and last recording.

**Round 2 was recorded and not kept (2026-12-04, `4b3ed3b`).**
* **The figures, on dev:**
  * selection F1 0.4578, against 0.5146 for round 1 and 0.3619 for the baseline;
  * read-text completeness 0.3127, below round 1's 0.4097 and below the baseline's 0.3585;
  * 2 cards refused (`pf-004`, `pf-008`);
  * 49 calls, 9 repairs, $1.07.
* **Round 1 (1.1.0) stays the candidate.** Tuning stops (ruling B, item 6). 1.2.0 stays released and
  is never promoted.
* **Both refusals were overlapping underline spans** that the repair did not fix. Even without them,
  1.2.0 is behind 1.1.0 on the other 18 cards. See *The rounds' results*.
* **Next.** The held-out block for 1.1.0, recorded once on a later day, and the coach's review of
  round 1's five lowest dev cards, are under *Operator follow-ups*.

**1.1.0's held-out split was recorded once (2026-12-07).** It was recorded after the folder check
was fixed (see *Deviations from the spec*). Its report is committed; see *The rounds' results*.
* 10 cards (11 cases), 0 refused, `unsupported_text_rate` 0.
* Selection F1, macro: 0.5349, against the baseline's held-out 0.3213.
* Read-text completeness, pooled: 0.3866, against 0.3144.
* All 10 held-out cards improved on the baseline.
* 26 calls, 6 repairs, $1.04, against the $0.82 estimated.
* The held-out replay, round 1's dev report and the Sonnet 4.6 baseline all reproduce.
* Nothing was tuned on it.

**The PM accepted held-out as the final measurement (2026-12-07).** 1.1.0 is the version proposed for
promotion through v1-e09-t04's gate; nothing here promotes it. See *The PM's ruling on held-out*.

**The Goal stays `InProgress`.** ac3's last part is the coach's review of round 1's five lowest dev
cards.

## Questions for the PM

### Round 2: `card.select` 1.2.0 and `card.markup` 1.2.0 (ruled 2026-12-04: B, see *The PM's ruling on round 2*)

Every figure below is from round 1's **dev** cards. They were measured offline from the local detail,
the golden fixtures and the digest-checked snapshot copies. Only counts and case IDs were printed. No
held-out mark, text or score was read.

#### Round 1's dev result

| | Coach | Baseline (1.0.0) | Round 1 (1.1.0) |
|---|---|---|---|
| Macro selection F1 | | 0.3619 | **0.5146** |
| Pooled read-text completeness | | 0.3585 | **0.4097** |
| `unsupported_text_rate` / refusals | | 0 / 0 | 0 / 0 |
| Tag, median scored characters | 52.5 | 147.0 | 61.5 |
| Cut, median share of the coach's | 1 | 0.40 | 0.54 |
| Highlight, median share of the cut | 0.14 | 0.39 | 0.28 |
| No overlap with the coach's cut | | `ld-009` `pf-022` `pf-027` | `pf-022` |
| A boundary inside a word | none | `ld-016` `pf-027` `policy-015` | none (the snap moved 1, on `ld-016`) |

Verdict: **KEPT**. Recall gained the most. Of the 20 dev cards, 13 rose in F1 and 4 were unchanged
(`pf-004`, `pf-022`, `pf-024` and `policy-006`). 3 fell:
* `ld-016` fell from 0.111 to 0.107;
* `pf-010` fell from 0.165 to 0.151;
* `policy-003` fell from 0.458 to 0.321. Its cut went from 2,174 to 4,217 scored characters against
  the coach's 2,613.

#### What round 1 still gets wrong, on dev

1. **The cut starts too late.** Across the 20 cards, the model's cut leaves out 38,480 of the
   coach's scored characters:
   * **51% (19,452) lies before the model's first passage.** Nine cards miss 700 or more there:
     `pf-022`, `ld-016`, `pf-010`, `pf-008`, `ld-003`, `policy-003`, `pf-004`, `policy-006` and
     `ld-006`.
     The model starts at the sentence that states the claim; the coach starts with the setup.
   * 11% (4,209) lies after the model's last passage.
2. **The cut skips the middle of the argument.** The other 38% (14,819) of the missed characters
   sit in gaps between the model's passages:
   * The model leaves gaps on 9 cards: `ld-017` skips 8,778 scored characters, `pf-033` 12,289,
     `pf-027` 6,138, `pf-024` 4,385 and `ld-016` 3,372.
   * The coach cuts one continuous segment on 12 of the 20.
   * The three cards with the lowest selection precision that still overlap the coach's cut all
     join passages across a gap: `pf-027` (0.14), `policy-003` (0.26) and `pf-026` (0.36).
3. **The cut is still short.** The model's median cut is 280 words (quartiles 156, 280 and 426);
   the coach's is 397 (254, 397 and 746). The coach's median cut is 0.49 of the source.
   * By paragraphs touched, the model's median is 4.5 and the coach's 7.
   * 1.1.0's "two to five paragraphs" is about where the model stops.
4. **The read text is outside the selection or not underlined.** Read-text completeness counts a
   coach read stretch as covered when the model **underlines** at least 80% of it; highlighting does
   not count. Of the coach's 371 read stretches:
   * 152 are covered;
   * 144 lie outside the model's selection, so items 1 to 3 cover those;
   * 75 lie inside the selection but are not covered, and **64 of those 75 have no underline at
     all**. The model underlines some sentences whole and leaves others in the argument blank. Its
     median underline is 0.52 of its cut, against the coach's 0.42 of his, so the issue is where the
     underline goes, not how much of it there is.
5. **The highlight is in long runs.** The coach reads a median of **2 words** per stretch: 135
   stretches are one word, 136 are two or three, 48 are four or five, and 52 are six or more. The
   model's highlighted runs have a median of **11 words**: 123 of its 135 are six words or more.
   This is not in the keep rule, but it is the shape target behind "highlight share 0.28 against
   0.14".

The tag (61.5 against 52.5 scored characters) and the boundaries (none inside a word) are on target,
so their text does not change.

#### The proposed text

The user turns, the offsets rules, the argument-role, need-alignment, tag and rationale paragraphs,
and the span-format rules are 1.1.0's, word for word. Only the passages bullet and the *Cut the
whole argument* section of `card.select` change, and only *How much to mark* and the span-limit
line of `card.markup`.

**`card.select` 1.2.0**, the changed lines.

In the offsets list, 1.1.0's

> - Use more than one passage only to leave out text between them that is off the claim. Passages must not overlap.

becomes

> - Cut one passage. Use a second only to leave out a paragraph or a few sentences in the middle of the argument that are off the claim, never to join pieces from different parts of the source. Passages must not overlap.

and *Cut the whole argument* becomes

```text
Cut the whole argument, as one stretch of the source:
- A card carries the claim, the author's reasons and evidence for it (its warrant), and the context a listener needs to follow them: who or what the claim is about, and the facts the reasoning starts from. One sentence that states the claim is not a card.
- Start where the author starts building the argument: the paragraph that introduces the problem, the actor or the facts the reasoning starts from. The sentence that states the claim most plainly is usually in the middle of a card, not at its start.
- Keep going to the end of the argument, through each reason, each piece of evidence and the consequence the author draws from them. Stop where the author turns to a different point, not at the first sentence that states the claim.
- Prefer whole paragraphs. Start at the beginning of a paragraph and end at the end of one, unless that paragraph's opening or closing sentences are off the claim; then start at the beginning of a sentence and end at the end of a sentence.
- A finished card usually runs to 250 to 750 words, often around half of the source. Cut less only when the source makes the whole argument in fewer words, and never stop partway through the warrant.
```

**`card.markup` 1.2.0**, the changed lines.

1.1.0's span-limit line

> - Give at most 100 spans in all, underline and highlight together. When a card would need more, underline longer runs.

becomes

> - Give at most 100 spans in all, underline and highlight together. When a card would need more, underline longer runs and highlight fewer pieces.

and *How much to mark* becomes

```text
How much to mark:
- Underline through the whole argument. In each sentence that carries the claim, a reason, a piece of evidence or the impact, underline the words that carry it. Do not underline some sentences whole and leave other sentences of the argument with nothing underlined. Leave background, examples that repeat the point and asides unmarked. Underlining is usually less than half of the card.
- Highlight one to three words at a time. A debater reads a card as many short pieces picked out of many sentences, not as whole clauses; a highlighted run of more than five words in a row is rare.
- Highlight a few words in most of the underlined sentences, so that the highlighted words, read in order with nothing else, make the tag's claim and give its reason. In all, highlight a small fraction of the card, usually under a sixth of its words.
- Never highlight a whole sentence or a whole clause, and never the whole card.
- Start and end each span on a whole word unless you mean to read only part of a word.
```

**The risks, so the PM can weigh them.**
* **Precision may fall.** A longer, earlier-starting cut can overshoot the coach's short cards. On
  dev those are `pf-026` (642 scored characters) and `pf-027` (766). "Cut less only when the
  source makes the whole argument in fewer words" stays. The rule against scattered passages also
  works against the overshoot on `pf-027` and `pf-033`, so the net effect is not computed. The
  round measures it. Round 1 already lowered `policy-003`: its cut nearly doubled.
* **The 100-span limit.** Shorter highlight runs mean more spans. On the longest card (`ld-017`,
  43 paragraphs in the coach's cut) the coach has 36 read stretches. The limit is unchanged, the
  overflow line now says to highlight fewer pieces, and an answer over 100 is repaired as before.
  Round 1's 6 repairs are on 5 cards; their reasons are not in the detail.
* **The tag and the snap do not change**, and neither does any prod constant.

#### Cost and limits

Round 1 cost **$0.99** (46 calls; 192,256 input and 27,697 output tokens). A longer cut makes the
markup call's input longer and its answer carry more spans, so round 2 should cost more. It has not
been computed. `--max-cost 3` caps the recording, as in round 1.

Round 1 was recorded on 2026-12-04, so round 2 on the same day would be that day's second and last
recording (ruling 4). The block's spend check still applies.

#### What happens on authorization

The session:
1. writes `prompts/card/select@1.2.0.md` and `prompts/card/markup@1.2.0.md` with the text above (or
   the PM's changes to it);
2. releases and locks them with `scripts/lock_prompts.py`;
3. runs the harness's tests and the lock check;
4. commits.

The operator then pastes round 2's block (under *Operator follow-ups*). Until step 2 is done, the
block stops at "this checkout has no card.select 1.2.0", before any call. Round 2 is kept only by
the keep rule against the baseline, and it replaces round 1 only by beating it on both figures. The
block passes `--kept` with round 1's report, so the summary prints that comparison too.

**Reply with:** A, authorize 1.2.0 as written (recommended); B, authorize it with changes the PM
names; or C, stop at round 1 and go to the held-out recording and the coach's review.

### The proposal of 2026-12-03 (ruled the same day: see *The PM's ruling*)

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

## The PM's ruling (2026-12-03)

`1A 2A 3A 4 (modified) 5A 6A`, restated:
* **1A.** The new versions as written, released and locked before their round is recorded.
* **2A.** The snap as specified, and `debate_core.application` added to the packages (written into
  the spec as the PM's amendment). No call-site version constant and no `config/promoted.yaml`
  change: a promotion of 1.1.0 is a later pull request through v1-e09-t04's gate.
* **3A.** The version options; `--as-recorded` on the report's own versions; the round summary; and,
  as v1-e09-t04 asked, `model.repair` with its version and body digest in a new report's prompts.
  A committed baseline without it is not an error.
* **4, modified.** `DEBATE_MODELS__BUDGET_USD_DAILY=5` on the record command line only, with
  `--max-cost 3` per recording, and at most two recordings in a day. Never on a Wednesday. Each block
  prints the day's spend first and stops if it is over $2.
* **5A.** A fresh cassettes root per round.
* **6A.** Rounds 1.1.0, 1.2.0 and 1.3.0 under the keep rule. Each next round's text is written from
  the previous round's dev summary, and the PM authorizes it before it is recorded.

**A correction to the proposal's item 4.** It said dev's monthly limit was $50, copied from
v1-e09-t03's report. The dev profile's limit is **$100** (`debate-research --json config show` and
`usage`, 2026-12-03), as v1-e09-t08's report also says. Nothing else in the costs changes.

## The PM's ruling on round 2 (2026-12-04)

**B: authorize 1.2.0, with changes.** Restated:
1. **`card.select`.** Prefer one continuous passage, from where the author begins building the
   argument to where they turn to another point. Leave out a stretch only when it is off the
   argument (an aside, a different point, a long example). Usually 250 to 750 words; when the
   source's argument is shorter than 250 words, cut the argument and do not pad. Never more than
   the argument.
2. **`card.markup`.** Underline through every sentence of the argument. Highlight 1 to 3 words at a
   time, chosen so the highlighted words, read in order, make a grammatical sentence that states
   the claim and its warrant. Do not highlight outside the underline.
3. **Unchanged:** the tag rules, the snap, every prod version constant. 1.2.0 is written, released
   and locked as before. Nothing is promoted.
4. **The recording.** Before the block, read `debate-research usage` on dev, and stop and wait if
   under $3.00 is left today or this month. Same settings as round 1
   (`DEBATE_MODELS__BUDGET_USD_DAILY=5`, `--max-cost 3`). It is the day's second and last
   recording.
5. **What counts as better.** 1.2.0 is kept only if it beats round 1 on both selection F1 and
   read-text completeness, with unsupported text still 0 and refusals not up. Otherwise 1.1.0 stays
   the candidate. Either way the summary reports:
   * each card against round 1, naming `ld-016`, `pf-010`, `policy-003`, `pf-026` and `pf-027`;
   * the most spans on any card, and whether any card met the 100-span limit;
   * cost and repairs.
6. **Then stop tuning.** No round 3 without a new ruling. Held-out is recorded once, for the kept
   version only, then the coach's review. Counts and card IDs only, as before.

**How it is written.**
* **The text.** `card.select` 1.2.0's offsets bullet and *Cut the whole argument* section, and
  `card.markup` 1.2.0's *How much to mark* section, are the proposal's with the PM's wording in
  place of the proposal's:
  * "Prefer one continuous passage… such as an aside, a different point or a long example";
  * "When the source's argument is shorter than 250 words, cut the argument and do not pad it.
    Never cut more than the argument" (the proposal's "often around half of the source" is
    dropped);
  * "Underline through every sentence of the argument";
  * "…they make a grammatical sentence that states the card's claim and its warrant";
  * "Highlight only inside the underline".

  The span-limit line ("…and highlight fewer pieces") is the proposal's.
* **Item 5's rule is the summary's existing `--kept` comparison.** A round replaces the kept one
  only when it is kept against the baseline itself, which needs unsupported text 0 and no refused
  card, and it beats the kept round on both figures. Round 1 refused no card, so "refusals not up"
  and "no refusals" are the same test here.
* **Item 5's lists are new in the summary.**
  * The per-card line compares selection F1 and prints every dev card, so the five named cards
    always appear.
  * "Unchanged" is exact equality: both figures come from the same counts on the same card.
  * A card's spans are its accepted `card.markup` answer's underlines and highlights together, the
    count the schema caps at 100. An answer over the cap is refused by the schema and repaired, so
    the repair count is reported beside it.
* **Item 4's check is in the block.** It reads `debate-research --json usage` with the record
  line's daily limit ($5) and prints the day's and the month's spend and what is left. It stops
  when under $3 is left on either, or when the figures cannot be read. At $5 a day, "under $3 left
  today" is the same as "over $2 spent", which was ruling 4's rule.

## The PM's ruling on held-out (2026-12-07)

1. **Held-out is accepted as the final measurement.** 1.1.0 holds on unseen cards and matches dev,
   with no sign of overfitting. 1.1.0 is the version proposed for promotion through v1-e09-t04's
   gate. Nothing in this task promotes it.
2. **The markup regression within the cut is a known cost, not a blocker.** The coach's priority was
   a cut of the right length and a short tag. It is named in *Follow-up work* as the target for the
   next markup version.
3. **The folder-check fix is accepted as a deviation.** It is recorded under *Deviations from the
   spec*, with its tests.
4. **The underline merge is approved for filing.** The PM files it as its own p2 task in the next
   batch. It is not built here; it stays in *Follow-up work*, with the repair counts from both
   rounds.
5. **ac3.** The coach is reviewing the five lowest dev cards. His verdicts are recorded per card ID,
   in his words with no quoted text, and then the report is finished. The Goal stays `InProgress`
   until then.

## The rounds' results

Every figure is from the **dev** split, in counts and case IDs, except the held-out section at the
end. No held-out mark, text or score was read while tuning; held-out was recorded and read once,
after tuning stopped.

| | Baseline (1.0.0) | Round 1 (1.1.0) | Round 2 (1.2.0) |
|---|---|---|---|
| Selection F1, macro | 0.3619 | **0.5146** | 0.4578 |
| Read-text completeness, pooled | 0.3585 | **0.4097** | 0.3127 |
| `unsupported_text_rate` | 0 | 0 | 0 |
| Refused cards | 0 | 0 | 2 (`pf-004`, `pf-008`) |
| Tag, median scored characters (coach 52.5) | 147.0 | 61.5 | 67.0 |
| Cut, median share of the coach's | 0.40 | 0.54 | 0.54 |
| Highlight, median share of the cut (coach 0.14) | 0.39 | 0.28 | 0.24 |
| No overlap with the coach's cut | `ld-009` `pf-022` `pf-027` | `pf-022` | `pf-022` `pf-027` |
| Most markup spans on a card | | 39 (`ld-017`) | 30 (`ld-017`); none at 100 |
| Calls, repairs, cost | 70, 10, $1.66 (all 31 cases) | 46, 6, $0.99 | 49, 9, $1.07 |
| Verdict | | **KEPT** | NOT KEPT; does not replace round 1 |

**Round 2 against round 1, card by card (selection F1).**
* **Improved (6):** `ld-006`, `ld-016` (0.107 to 0.363), `ld-017`, `pf-010` (0.151 to 0.293),
  `pf-033`, `policy-003` (0.321 to 0.390).
* **Unchanged (9):** `ld-003`, `ld-009`, `ld-013`, `pf-011`, `pf-022`, `pf-024`, `pf-026`,
  `policy-006`, `policy-011`. Each chose the same passages as in round 1; only their markup differs.
* **Dropped (5):**
  * `pf-004`, refused;
  * `pf-008`, refused;
  * `pf-027`, from 0.244 to 0: the cut no longer overlaps the coach's;
  * `policy-014`, from 0.362 to 0.344;
  * `policy-015`, from 0.820 to 0.385.

**Why round 2 lost.**
1. **The refusals.** Both are `MODEL_OUTPUT_INVALID` from `card.markup`. Each first answer had
   overlapping underline spans (`overlapping_same_style`), and each repair answer still had one, so
   the guard refused the card. The two cards hold 48 of the coach's 371 read stretches; round 1
   covered 26 of them, round 2 none. This was measured by running the guard's own `markup_problems`
   on the recorded repair answers, against the selection each card used.
2. **The other 18 cards are also behind.**
   * Covered read stretches fell from 126 to 116, mostly on `pf-027` (17 to 0).
   * Macro F1 on the 18 fell from 0.5134 to 0.5086.
   * Against what 1.2.0 asked for, the model underlined less in all (16,995 to 14,574 scored
     characters), and cut less (34,500 to 31,876).
3. **Overlapping underline spans are the most common reason for a markup repair.**
   * In round 2 they caused 4 of the 6 `card.markup` repairs (`pf-004`, `pf-008`, `ld-016`,
     `policy-003`).
   * In round 1 they appeared in 2 of its 4 (`ld-009`, `pf-027`).
   * The other repairs were:
     * rationales over 1,000 characters (`ld-017` and `pf-033` in `card.select`, `pf-027` in
       `card.markup`);
     * a tag answered in the wrong shape (`pf-008`);
     * an offset out of bounds (`ld-009`);
     * in round 1, two rationales quoting 12 consecutive words of the source, caught by the
       evidence-integrity check.

### Held-out, the kept version (1.1.0), recorded once (2026-12-07)

Read after tuning stopped, and never tuned on. The baseline column is the Sonnet 4.6 baseline's own
held-out figures.

| | Baseline (1.0.0) | 1.1.0 |
|---|---|---|
| Selection F1, macro | 0.3213 | **0.5349** |
| Read-text completeness, pooled | 0.3144 | **0.3866** |
| `unsupported_text_rate` | 0 | 0 |
| Refused cards | 0 | 0 |
| Calls, repairs, cost | (within the baseline's 70, 10, $1.66) | 26, 6, $1.04 |

* **Card by card (selection F1), all 10 improved:** `ld-007`, `ld-011` (0 to 0.354), `ld-015`,
  `pf-001`, `pf-003`, `pf-014`, `pf-021`, `pf-035`, `policy-002` (with `policy-016`), `policy-005`.
* **Held-out tracks dev.** F1 0.5349 on held-out against 0.5146 on dev. Completeness 0.3866
  against 0.4097.
* **The gain comes from recall, as on dev.** Macro selection recall rose from 0.2414 to 0.5338,
  with precision about level (0.7790 to 0.7308).
* **Within the cut, markup is less exact than the baseline's.** Underline recall within the
  selection fell from 0.8120 to 0.5943. Highlight precision fell from 0.2567 to 0.1645. Coverage of
  the coach's read text still rose, because far more of it is now inside the cut.
* **Cost.** $1.04 against the $0.82 estimated, with 6 repairs on 26 calls.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-prompts-cut-what-the-coach-cuts` | Built; round 1 kept, round 2 not kept, tuning stopped; held-out recorded; the coach's review open | Its criterion passes (below). The rounds, the held-out recording and the coach's review are ac3's, the operator's. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with each round's cost, is ruled on by the PM before any prompt or code changes | PASS | Proposal committed at `ff7ac9f`, with no prompt, code or test changed. The PM ruled 2026-12-03 (above). The first prompt or code change came after, at `914e511` (the spec amendment) and `4e0a7e8`. |
| ac2: the new versions (and the snap, if ruled) hold by tests on the invented corpus shown failing first, the old versions unchanged and still replayable | PASS | **Red** at `4e0a7e8`, against skeletons (`word_edges` returning its input, the version options ignored, the summary empty): 59 failed, 28 passed, 6 errors (the summary fixture's own assertion). Of the 59, 19 are `FileNotFoundError`: each test looked for the 1.0.0-named report, and the skeleton named every 1.0.0 run `card.select-1.1.0…` (fact 1, shown live). **Green** at `c041d38`: 144 passed over the four files. **Old versions unchanged:** `git diff origin/dev -- prompts/card/select.md prompts/card/markup.md` is empty; the lock diff removes no line; `lock_prompts.py --check` → exit 0. **Old versions replayable, real corpus, offline:** `run_card_span_eval.py --as-recorded <report>` for each committed baseline → "this replay reproduces <report>", exit 0. Haiku: 30 cards, 67 calls, 8 repairs. Sonnet: 70 calls, 10 repairs. Each took about 3 s, and each committed file's SHA-1 was the same before and after. |
| ac3: the operator's dev rounds scored against the Sonnet 4.6 baseline, the kept round raises dev F1 and read-text completeness with `unsupported_text_rate` 0, its held-out score recorded once, the coach's review of its five lowest dev cards | NOT RUN | The operator's and the coach's; no session makes a real model call. **Round 1 recorded and kept** (2026-12-04, `6093a0b`): dev F1 0.3619 → 0.5146, completeness 0.3585 → 0.4097, `unsupported_text_rate` 0, no refusals. **Round 2 recorded, not kept** (2026-12-04, `4b3ed3b`): F1 0.4578, completeness 0.3127, 2 refused. 1.1.0 stays the candidate and tuning stops (ruling B). **Held-out recorded once** (2026-12-07): F1 0.3213 → 0.5349, completeness 0.3144 → 0.3866, 0 refused, `unsupported_text_rate` 0, all 10 cards improved, $1.04; not tuned on. Open: the coach's review of round 1's five lowest dev cards. |
| Node: `uv run pytest tests/evals/card_spans` | PASS | `uv run pytest tests/evals/card_spans` → 114 passed in 5.44 s. |

**The snap's tests** (`packages/debate_core/tests/evidence/test_word_edges.py`, 30) count every offset by
hand on an invented three-paragraph source:
* a start, an end, and both inside a word;
* an answer already on word edges returned unchanged;
* no crossing of a space, punctuation or a paragraph break;
* a passage across paragraphs;
* an apostrophe and a hyphen left alone;
* a null end kept null;
* overlapping and touching passages joined, and passages a paragraph break separates kept apart;
* the moved-boundary count.

Through `CardSelector`:
* 1.1.0 snaps before the markup call, whose `passages` variable shows the snapped offsets;
* 1.0.0 is used exactly as answered;
* a markup span inside a word is never moved, at either version.

**The harness's tests** (`test_card_span_runner.py`, 15 new or changed) run on the invented corpus:
* a run cuts with the versions it names, and names them, `model.repair` included, with each body
  digest checked against `prompts.lock.json`;
* a run asked for 1.1.0 over 1.0.0 cassettes stops (exit 2) rather than reporting a version it did
  not cut;
* a version the checkout lacks is refused by name;
* the snapped card scores 59 scored characters at 1.1.0 and 56 at 1.0.0, with the snap counting 2
  and 0 moved boundaries;
* a round replays `--as-recorded` on its own versions, and a version option contradicting the
  report is refused;
* a report naming no `model.repair` still replays, and one whose `model.repair` digest differs is
  refused;
* a round recorded into its own root leaves the baseline's cassettes byte-identical.

**The summary's tests** (`test_round_summary.py`, 20):
* the keep rule's strict rises, and the cases unsupported text or a refusal fails;
* a later round replacing a kept one only on both figures;
* an end-to-end run over a 1.0.0 baseline and a 1.1.0 round, every figure by hand;
* a detail written before the snap read as "not recorded";
* the printed text holding no invented word;
* a missing detail stopping with exit 2.

**Planted breaks**, each applied alone to the committed code (`c041d38`), with the four test files
run and the file restored from `HEAD`. All 12 were caught, each on an assertion. Under PM 5, one of
the five catching tests also raised `IndexError`, reading the third prompt the break had removed.

| Planted break | Caught by |
|---|---|
| PM 1: the snap applied to a 1.0.0 selection (`_snaps` always true) | 5, including `test_a_card_select_1_0_0_selection_is_used_exactly_as_answered` and `test_the_same_answer_at_1_0_0_is_cut_as_answered_and_the_snap_moves_nothing` |
| PM 2: the snap moving a markup span (spans widened in `mark_up`) | `test_a_markup_span_inside_a_word_is_never_moved[1.0.0, 1.1.0]` |
| PM 3a: a widening that crosses a space (any boundary not between two spaces counted as inside a word) | 26, including `test_a_widening_stops_at_the_word_s_edge_and_never_crosses_a_space` |
| PM 3b: a widening that crosses a paragraph (a start that reaches 0 moved into the paragraph before) | `test_a_widening_never_leaves_the_paragraph_the_model_named`, `test_passages_a_paragraph_break_still_separates_are_not_joined` |
| PM 4: `--as-recorded` ignoring the report's versions (the pinned ones used) | `test_a_round_replays_as_recorded_on_its_own_versions` |
| PM 5: `model.repair` missing from a new report | 5, including `test_a_run_cuts_with_the_versions_it_names_and_reports_them` and the committed-baseline test |
| Passages that meet after widening not joined | the overlap and touch tests |
| The snap computed but the answer's passages kept | 5, including `test_card_select_1_1_0_s_passages_are_snapped_before_the_markup_call_is_asked` |
| The run reporting the registry's latest version again (fact 1) | 30 |
| A version option that contradicts the report let through | `test_a_version_option_that_contradicts_the_report_is_refused[both]` |
| The keep rule keeping a tie | 6, including the equal-F1 and equal-completeness cases |
| The snap count read from the snapped selection, not the answer | `test_the_detail_counts_the_boundaries_each_card_s_snap_moved`, `test_the_shape_targets_are_counted_on_the_round_s_dev_cards` |

**Planted breaks in the round summary's additions (ruling B)**, each applied alone to `6868b49`'s
`scripts/card_span_round_summary.py`, with `test_round_summary.py` run against it:

| Planted break | Caught by |
|---|---|
| An unchanged card counted as improved (`>=`) | 3, including the hand-written improved, unchanged and dropped case and the printed `pf-901 … unchanged` line |
| A card the kept round has not got let through | `test_a_card_the_kept_round_has_not_got_stops_the_comparison`. It fails with a bare `KeyError` where the test expects the named `SetupError`. |
| The 100-span limit needing more than 100 (`>`) | `test_a_card_s_spans_are_its_underlines_and_highlights_and_the_limit_is_named` |
| Highlights left out of the span count | 4, including the 60 + 40 = 100 case and the invented world's 3 on `pf-901` |
| Repairs read as calls | 4, including `test_the_spans_and_the_run_s_calls_repairs_and_cost_are_counted` at its assertion |
| Only the first of two tied cards named as the most | the 60 + 40 case (`ld-017` and `pf-004` tied) |
| Only dropped cards printed against the kept round | the printed `ld-901 … improved` line |
| The baseline's detail counted for the round's spans | **not caught at first**: the invented world gives both runs the same markup. Caught by `test_the_spans_are_counted_on_the_round_s_detail_not_the_baseline_s`, added at `d9fff8f`. |

**The new summary lines on the real corpus**, run offline on round 1 with the 1.0.0 baseline as
`--kept`: 13 improved, 4 unchanged and 3 dropped (`ld-016`, `pf-010`, `policy-003`), matching the
hand tally. The most spans on any card was 39, on `ld-017`, with none at the limit; 46 calls, 6
repairs, 0.99 USD.

**The round summary on the real corpus**, run offline with the Sonnet 4.6 baseline as its own round
(counts and IDs only). It agrees with v1-e09-t03's measurements on dev:
* tag a median 147.0 scored characters against the coach's 52.5;
* cut 0.40 of the coach's;
* highlight 0.39 of the cut against the coach's 0.14;
* no overlap on `ld-009`, `pf-022` and `pf-027`;
* a boundary inside a word on `ld-016`, `pf-027` and `policy-015`;
* verdict NOT KEPT, as a tie must be.

**Checks before this report**, at `c041d38`'s code (load average 5 to 9 from other sessions):

| Check | Result |
|---|---|
| `uv run --frozen ruff format --check .` / `ruff check .` | clean / All checks passed |
| `uv run --frozen pyright` (whole project, after the last format) | 0 errors, 0 warnings, 0 informations |
| `uv run --frozen lint-imports` | Contracts: 20 kept, 0 broken |
| `uv run --frozen python scripts/check_thin_handlers.py` | OK: 76 handlers within 25 statements |
| `uv run scripts/validate_specs.py` | OK: 696 files, 41 epics, 633 tasks, 22 releases |
| `uv run scripts/lock_prompts.py --check` | exit 0 |
| `uv run scripts/affected_tests.py --run --slow` under `hard_stop.py 115` | 166 test files chosen. Stopped at the 115-second limit at 49% (exit 124), with no failure or error mark in its 45 progress lines. Over two minutes, so per agreement 10 the pull request's CI runs it. |
| The changed code's test directories and the tests naming a card prompt, `-m "not live"`: `packages/debate_core/tests/evidence`, `…/integrations/models`, `test_card_service.py`, `test_card_service_e2e.py`, `test_batch_cut_service.py`, `test_budget.py`, `tests/evals/card_spans`, `test_prompt_spec.py`, `tests/scripts/test_lock_prompts.py` | 2810 passed, 1 skipped (LibreOffice absent) in 22 s |
| The always-run list and the cut surface: `tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`, `tests/smoke/test_cut_smoke.py`, `tests/smoke/test_cli_smoke.py`, `test_cut_command.py`, `tests/scripts/test_stamp_build.py`, `test_export_service.py` | 558 passed in 47 s |
| `-m slow` over the changed test files | none there (no tests ran) |

## Files changed

* `prompts/card/select@1.1.0.md`, `prompts/card/markup@1.1.0.md`, `prompts/prompts.lock.json`: the
  new versions, released and locked (ruling 1A).
* `packages/debate_core/src/debate_core/evidence/word_edges.py`: the snap, a pure function (ruling 2A).
* `packages/debate_core/src/debate_core/application/card_selection.py`: `SELECTION_SNAP_FROM_VERSION`
  (1.1.0), and `select` snapping from that version on. Nothing else in `CardSelector`; the pinned
  versions are unchanged.
* `scripts/run_card_span_eval.py`: the version options, `model.repair` in the prompts,
  `--as-recorded` on the report's own versions, and the snap count in the local detail (ruling 3A). From
  2026-12-07, the folder check before a recording also reads a refused answer's model (see *Deviations
  from the spec*).
* `tests/evals/card_spans/runner.py`: `PromptVersions` passed to `CardSelector` and the guard; the
  answered selection kept, to count the snap's moves.
* `tests/evals/card_spans/report.py`: the file name carries the two card prompts only
  (`STEM_PROMPT_IDS`), so a round's report is named as its cassette root is.
* `scripts/card_span_round_summary.py`: the round summary (ruling 3A). From ruling B, it also lists
  each card against the kept round, the span count, and the run's calls, repairs and cost.
* `prompts/card/select@1.2.0.md`, `prompts/card/markup@1.2.0.md`, `prompts/prompts.lock.json`:
  round 2's versions, released and locked (ruling B).
* The committed round reports: `tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev.json` and `.md` (round 1), and `…card.select-1.2.0+card.markup-1.2.0…__dev.json` and `.md` (round 2). Also 1.1.0's held-out report, `…card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json` and `.md`.
* `tests/evals/card_spans/invented_corpus.py`: worlds recorded at named versions, a second root
  (`record_versions`), and the LD card answering inside two words.
* Tests: `packages/debate_core/tests/evidence/test_word_edges.py` (new),
  `tests/evals/card_spans/test_round_summary.py` (new), `tests/evals/card_spans/test_card_span_runner.py`.
* `plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml`: the PM's
  amendment (ruling 2), and the status, `InProgress`.
* This report.

## Deviations from the spec

* **`debate_core.application` is changed**, by the PM's amendment written into the spec (ruling 2):
  `card_selection.py` alone.
* **v1-e09-t04 overlap.** v1-e09-t04's branch had touched neither `scripts/run_card_span_eval.py`
  nor `tests/evals/card_spans` when this report was written (its branch holds its start commit only).
* **The harness's folder check before a recording is fixed** (accepted by the PM, 2026-12-07,
  item 3). The spec did not name this change; the held-out recording needed it.
  * **What was wrong.** The check, added by v1-e09-t08, stops a recording into a folder that holds
    another model's answers. It read every cassette's `response.route.model_id`. A refused answer,
    the shape v1-e05-t10 records when the guard refuses an answer before a repair, names its model
    at `response.model_id` and has no route.
  * **How it showed.** Round 1's folder holds two refused answers (one `card.select`, one
    `card.markup`, both Sonnet 4.6), so the first held-out paste stopped at `KeyError('route')`.
    That was before any call: usage read 0.00 spent, and nothing was recorded.
  * **The fix.** The check now reads a refused answer's model. A refused answer that names no model
    stops the recording, since it may be another model's.
  * **Why I missed it.** Before the recording I had checked only that round 1 replays from its
    folder, and a replay does not run this check.
  * **Tests**, in `tests/evals/card_spans/test_card_span_runner.py`:
    * `test_a_refused_answer_from_the_route_s_model_does_not_stop_a_recording_into_its_folder`;
    * `test_a_refused_answer_from_another_model_still_stops_the_recording`;
    * `test_a_refused_answer_that_names_no_model_stops_the_recording`.
  * **Red, then green.** All three failed at `KeyError('route')` at `3eb7b6b`, and passed at
    `234286c`, beside the existing `test_a_recording_never_overwrites_another_model_s_answers_in_a_route_folder`.
  * **Checks.** A mutant dropping the no-model stop was caught. Offline, the check now lets Sonnet 4.6
    record into round 1's folder and still refuses Haiku 4.5 there. `tests/evals/card_spans`: 125
    passed.

## Decisions and assumptions

* **A new report's file name leaves out `model.repair`.** The report's `prompts` name all three, as
  v1-e09-t04 asked. The name carries `card.select` and `card.markup` only, so:
  * the committed baselines keep their names;
  * a round's report is named as ruling 5 names its cassette root.
* **`--as-recorded` replays with the report's own prompt list.** A baseline that names no
  `model.repair` runs the pinned repair version, and its replay report lists the same two prompts,
  so it reproduces field for field. Each listed prompt is checked against this checkout's body at
  that exact version, never at the latest.
* **The snap's count comes from the answer the model gave.** The runner keeps the last selection the
  model answered (the repair's, after a repair) and counts its boundaries inside a word when the
  selection the cut used differs from it. A 1.0.0 run therefore counts 0, and so does an answer
  already on word edges.
* **The snap sorts the passages only when it moves one.** An answer with no boundary inside a word is
  returned exactly as answered, its passage order included.
* **The summary's "inside a word"** is read from the passages the card was cut at (the local detail)
  and the snapshot text. For a round on 1.1.0 it is therefore 0 by construction; the boundaries the
  model put inside a word are the snap's moved count beside it.
* **The coach's figures are over the round's dev cards.** The coach's tag is `expected.json`'s.
* **No refusal of a draft version was built.** Released and locked before recording is how the
  rounds are run (ruling 1A). A draft version cannot be locked, and the replay records each body's
  digest.

## Operator follow-ups

### Round 1: `card.select` 1.1.0 and `card.markup` 1.1.0, dev split (authorized by the PM, 2026-12-03)

**Done, 2026-12-04.** It printed `dev spend today: 0 USD` and recorded the 20 dev cards (46 calls, 6
repairs, `unsupported_text_rate 0.000`). The replay reproduced the recording, and the Sonnet 4.6
baseline reproduced its committed report. The summary's verdict was KEPT. The round's two report
files are committed at `6093a0b`. The block is kept below as it was run.

**Before you paste.**
* **Not on a Wednesday**, which the block checks.
* **At most two recordings in a day** (ruling 4). The block cannot count them, so that is yours to
  confirm.
* **Not today.** The dev spend for 2026-12-03 was already $2.19 at 22:00, so the block stops if
  pasted today.

**What it does.** It records the 20 dev cards on `complex_reasoning` (Sonnet 4.6) into a fresh root
for this round:

    ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0/

Then, with no call, it:
1. replays the round, writing its report into `tests/evals/baselines/card_spans/`;
2. replays the Sonnet 4.6 baseline `--as-recorded`;
3. prints the round summary.

**It stops before any call** when:
* a `DEBATE_` variable is set in the shell;
* the worktree is not where it should be;
* it is a Wednesday;
* the `debate-dev-bedrock` profile is not logged in;
* the day's dev spend cannot be read, or is over $2.

It prints the day's spend first.

**The limits.** The daily limit is $5, on the record line only (ruling 4); `--max-cost 3` is the
binding cap on the recording; the monthly $100 stands.

**Expected runtime and cost.** About 40 calls, sequential: roughly 8 to 20 minutes, and about $1.32
to $1.49 ($2.29 if every call is repaired once).

Expected runtime ~8 to 20 min
Where: your Mac, in the task worktree
```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(pwd)" != "/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts" ]; then echo "STOP: not in the t09 worktree"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; no recording on a Wednesday"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; else SPENT=$(env DEBATE_ENV=dev uv run debate-research --json usage | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["totals"]["estimated_cost_usd"] or 0)'); echo "dev spend today: ${SPENT:-unreadable} USD"; if [ -z "$SPENT" ]; then echo "STOP: the day's dev spend could not be read"; elif ! python3 -I -c 'import sys; sys.exit(float(sys.argv[1]) > 2)' "$SPENT"; then echo "STOP: the day's dev spend is over 2 USD; record on another day"; else ROOT="$HOME/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0"; DEBATE_MODELS__BUDGET_USD_DAILY=5 uv run scripts/run_card_span_eval.py --model-mode record --max-cost 3 --select-version 1.1.0 --markup-version 1.1.0 --cassettes "$ROOT"; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --select-version 1.1.0 --markup-version 1.1.0 --cassettes "$ROOT"; uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json; uv run scripts/card_span_round_summary.py tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev.json; git status --short; fi; fi; fi
```

**Success looks like:**
* `dev spend today:` at most 2;
* the record line, `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev: 20 cards
  (20 cases), N calls, M repairs, unsupported_text_rate 0.000`;
* `…__dev: this replay reproduces the recording`;
* `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6: this replay reproduces
  tests/evals/baselines/card_spans/…sonnet-4-6.json`;
* the summary, ending in `boundaries the snap moved: …`;
* `git status` showing the round's two report files, `.json` and `.md`.

Paste all of it back. It holds counts, case IDs and file names, no article text.

**What goes back to the PM.** `BUDGET_EXCEEDED_ERROR`, `MODEL_ACCESS_DENIED`, a replay that does not
reproduce, or an `unsupported_text_rate` above 0 goes back to the PM before anything is run again. A
recording the guard stops partway is recorded again from the start, on a day with room.

**After it.**
1. The session commits the round's report.
2. It reads the dev summary and writes round 2's text (1.2.0) from the dev figures only.
3. It stops for the PM's authorization of round 2, whether round 1 is kept or not.

The held-out recording comes only for the kept round, after the last round.

### Round 2: `card.select` 1.2.0 and `card.markup` 1.2.0, dev split (authorized by the PM, 2026-12-04, ruling B)

**Done, 2026-12-04.**
* It printed `dev usage: today 0.99 of 5.00 USD spent, 4.01 left; this month 3.96 of 100.00 USD
  spent, 96.04 left` and recorded the 20 dev cards: 49 calls, 9 repairs, `unsupported_text_rate
  0.000`.
* Both replays reproduced. The verdict was NOT KEPT, and it does not replace round 1.
* The report is committed at `4b3ed3b`, and the figures are under *The rounds' results*.

The block is kept below as it was run.

**Before you paste.**
* **It is the day's second and last recording.** Round 1 was recorded on 2026-12-04, so if you
  paste on 2026-12-04, record nothing more that day. On a later day, that limit starts over.
* **Not on a Wednesday**, which the block checks.

**What it does.**
1. It reads `debate-research usage` on dev with the record line's $5 daily limit, and prints a line
   like `dev usage: today 0.99 of 5.00 USD spent, 4.01 left; this month 3.96 of 100.00 USD spent,
   96.04 left` (those were the figures at the session's last check, 2026-12-04).
2. **It stops and waits** if under $3 is left today or this month, or the figures cannot be read.
3. Otherwise it records the 20 dev cards with 1.2.0 into a fresh root,
   `~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.2.0+card.markup-1.2.0/`.
4. Then, with no call, it:
   * replays the round;
   * replays the Sonnet 4.6 baseline `--as-recorded`;
   * prints the summary against the baseline and against round 1 (`--kept`).

It also stops before any call if a `DEBATE_` variable is set, the worktree is wrong, or the
`debate-dev-bedrock` profile is not logged in.

**The limits.** As in round 1: $5 a day on the record line only, `--max-cost 3` on the recording,
and $100 a month.

**Expected runtime and cost.** About round 1's 46 calls, sequential: roughly 8 to 20 minutes. The
cost is likely above round 1's $0.99, because a longer cut makes the markup call longer; it is not
computed, and `--max-cost 3` caps it.

Expected runtime ~8 to 20 min
Where: your Mac, in the task worktree
```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(pwd)" != "/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts" ]; then echo "STOP: not in the t09 worktree"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; no recording on a Wednesday"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; elif ! env DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=5 uv run debate-research --json usage | python3 -I -c 'import json, sys; d = json.load(sys.stdin)["data"]; day = d["totals"]["estimated_cost_usd"] or 0; month = d["month"]["estimated_cost_usd"] or 0; dl = d["limits"]["daily_usd"]; ml = d["limits"]["monthly_usd"]; print(f"dev usage: today {day:.2f} of {dl:.2f} USD spent, {dl - day:.2f} left; this month {month:.2f} of {ml:.2f} USD spent, {ml - month:.2f} left"); sys.exit(0 if min(dl - day, ml - month) >= 3 else 1)'; then echo "STOP: the usage could not be read, or under 3 USD is left today or this month; wait"; else ROOT="$HOME/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.2.0+card.markup-1.2.0"; DEBATE_MODELS__BUDGET_USD_DAILY=5 uv run scripts/run_card_span_eval.py --model-mode record --max-cost 3 --select-version 1.2.0 --markup-version 1.2.0 --cassettes "$ROOT"; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --select-version 1.2.0 --markup-version 1.2.0 --cassettes "$ROOT"; uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json; uv run scripts/card_span_round_summary.py tests/evals/baselines/card_spans/card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev.json --kept tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev.json; git status --short; fi; fi
```

**Success looks like:**
* the `dev usage:` line with at least 3.00 left on both;
* `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev: 20 cards (20 cases), N
  calls, M repairs, unsupported_text_rate 0.000`;
* `…__dev: this replay reproduces the recording`;
* the baseline's `this replay reproduces tests/evals/baselines/card_spans/…sonnet-4-6.json`;
* the summary, with `against the kept round …: REPLACES IT` or `DOES NOT REPLACE IT`, the per-card
  list, the span line and the run line;
* `git status` showing the round's two report files.

Paste all of it back. It holds counts, case IDs and file names, no article text.

**What goes back to the PM.** These go back before anything is run again:
* `BUDGET_EXCEEDED_ERROR` or `MODEL_ACCESS_DENIED`;
* a replay that does not reproduce;
* an `unsupported_text_rate` above 0.

A recording the guard stops partway is recorded again from the start, on a day with room.

**After it** (ruling B, items 5 and 6):
1. The session commits round 2's report and reports the verdict with its lists.
2. Tuning stops. The kept version is 1.2.0 if it replaces round 1, otherwise 1.1.0.
3. The kept version's held-out block is the next hand-off, recorded once, on another day. Then the
   coach reviews the kept version's five lowest dev cards.

### Held-out: `card.select` 1.1.0 and `card.markup` 1.1.0, recorded once (ruling B, item 6)

**Done, 2026-12-07.** The first paste stopped at the folder check before any call; after the fix, the
second recorded and every replay reproduced. The figures are in *The rounds' results*.

**When.** On any day after 2026-12-04 that is not a Wednesday; the block checks both. Two
recordings were already made on 2026-12-04, and the ruling's limit is two a day.

**What it does.**
1. The same usage check as round 2: it stops and waits if under $3 is left today or this month.
2. It also stops if the held-out report already exists, because held-out is recorded once.
3. It records the held-out split's 11 cases (10 cards) with 1.1.0 into **round 1's own root**
   (ruling 5A), `~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0/`.
   The held-out cards' calls key differently from the dev ones, so nothing of round 1 is
   overwritten.
4. With no call, it:
   * replays held-out to write its report;
   * replays round 1's dev report `--as-recorded` from the same root, to show it still reproduces
     with held-out beside it (checked offline before the recording: it reproduces);
   * replays the Sonnet 4.6 baseline `--as-recorded`;
   * prints one line of held-out figures beside the baseline's held-out figures.

**Never tuned on.** Nothing is changed after held-out. Its figures are reported, and no prompt
version follows from them.

**Expected runtime and cost.** About 23 calls, so roughly 4 to 10 minutes. It should cost about
$0.82. That is the baseline's held-out cost ($0.75) scaled by round 1's dev cost against the
baseline's dev cost ($0.99 against $0.91). `--max-cost 3` caps it.

Expected runtime ~4 to 10 min
Where: your Mac, in the task worktree
```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts
if env | grep -q '^DEBATE_'; then echo "STOP: a DEBATE_ variable is set; unset it and paste again"; elif [ "$(pwd)" != "/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t09-card-prompts-cut-what-the-coach-cuts" ]; then echo "STOP: not in the t09 worktree"; elif [ "$(date +%u)" = "3" ]; then echo "STOP: it is Wednesday; no recording on a Wednesday"; elif [ "$(date +%F)" = "2026-12-04" ]; then echo "STOP: two recordings were made on 2026-12-04; record held-out on another day"; elif [ -e tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json ]; then echo "STOP: the held-out report already exists; held-out is recorded once"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null; then echo "STOP: the Bedrock profile is not logged in; log in and paste again"; elif ! env DEBATE_ENV=dev DEBATE_MODELS__BUDGET_USD_DAILY=5 uv run debate-research --json usage | python3 -I -c 'import json, sys; d = json.load(sys.stdin)["data"]; day = d["totals"]["estimated_cost_usd"] or 0; month = d["month"]["estimated_cost_usd"] or 0; dl = d["limits"]["daily_usd"]; ml = d["limits"]["monthly_usd"]; print(f"dev usage: today {day:.2f} of {dl:.2f} USD spent, {dl - day:.2f} left; this month {month:.2f} of {ml:.2f} USD spent, {ml - month:.2f} left"); sys.exit(0 if min(dl - day, ml - month) >= 3 else 1)'; then echo "STOP: the usage could not be read, or under 3 USD is left today or this month; wait"; else ROOT="$HOME/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0"; DEBATE_MODELS__BUDGET_USD_DAILY=5 uv run scripts/run_card_span_eval.py --split held-out --model-mode record --max-cost 3 --select-version 1.1.0 --markup-version 1.1.0 --cassettes "$ROOT"; R=$?; if [ "$R" = "2" ]; then echo "STOP: the recording stopped before scoring; paste the lines above"; else uv run scripts/run_card_span_eval.py --split held-out --select-version 1.1.0 --markup-version 1.1.0 --cassettes "$ROOT"; uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev.json --cassettes "$ROOT"; uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json; python3 -I -c 'import json, sys; r = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2])); o = r["aggregates"]["held-out"]["overall"]; p = b["aggregates"]["held-out"]["overall"]; t = r["totals"]; n = o["n"]; rf = o["refused"]; u = r["unsupported_text_rate"]; f = o["macro"]["selection_f1"]; bf = p["macro"]["selection_f1"]; c = o["micro"]["read_text_completeness"]; bc = p["micro"]["read_text_completeness"]; calls = t["calls"]; rep = t["repairs"]; cost = t["cost_usd"]; print(f"held-out, card.select and card.markup 1.1.0: {n} cards, {rf} refused, unsupported_text_rate {u:.3f}; selection F1 macro {f:.4f} (baseline {bf:.4f}); read-text completeness pooled {c:.4f} (baseline {bc:.4f}); {calls} calls, {rep} repairs, {cost:.2f} USD")' tests/evals/baselines/card_spans/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out.json tests/evals/baselines/card_spans/card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json; git status --short; fi; fi
```

**Success looks like:**
* the `dev usage:` line with at least 3.00 left on both;
* `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__held-out: 10 cards (11
  cases), N calls, M repairs, unsupported_text_rate 0.000`;
* `…__held-out: this replay reproduces the recording`;
* round 1's `…__dev: this replay reproduces tests/evals/baselines/card_spans/…__dev.json`;
* the baseline's `this replay reproduces …sonnet-4-6.json`;
* a `held-out, card.select and card.markup 1.1.0: …` line;
* `git status` showing the held-out report's `.json` and `.md`.

Paste all of it back. It holds counts, case IDs and file names, no article text. The same results as
before go back to the PM.

### The coach's review of round 1's five lowest dev cards (ac3)

Round 1's five lowest dev cards by selection F1 are in
`~/.debate-intelligence/golden-eval/card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev/lowest-f1/`.
Each card has an `expected.docx` (the coach's) and a `model.docx` (1.1.0's):
1. `pf-022` (F1 0.000);
2. `ld-016` (0.107);
3. `pf-010` (0.151);
4. `pf-027` (0.244);
5. `pf-008` (0.301).

The files hold article text, so they go to the coach directly and are never pasted into a session.
What comes back to the session is the coach's verdict per card ID, in his own words about the cut,
the tag and the markup, with no quoted article text. The session records it in this report.

**Done, 2026-12-10.** The coach's verdicts follow, in his words, as the operator relayed them. They
hold no quoted article text.
* **`pf-022`:** The wrong passage is underlined; the entirety of the paragraph that it found is all
  underlined; but the content of the card does sort of match the tag.
* **`ld-016`:** The card cut was significantly shorter than the expected card. The highlighting and
  underlining are also in the middle of some words. The tag is something we would read and the card
  technically matches the tag, but critical claims and warrants are missing.
* **`pf-010`:** This card is actually pretty well cut to be honest. While it's absolutely cutting
  different parts of the article, it still cut some of the right parts where the claims and warrants
  match the tag.
* **`pf-027`:** I would almost prefer the model's card over the expected card in this instance.
  There is still a little too much of the card that is underlined, but that's not terrible to be
  honest.
* **`pf-008`:** The highlighting of the card is not good on the model's side of things. Also, there
  is not enough of the article which has been cut to fully support the tag that the model assigned.
  It's only cut about a paragraph whereas the expected card is much longer in content.

**The PM's ruling (2026-12-10).** The verdicts confirm the measured gaps: cuts too short on `ld-016`
and `pf-008`, underlining too wide on `pf-022` and `pf-027`, and weak highlighting. They raise
nothing that blocks 1.1.0, which beats 1.0.0 on every figure and stays the version proposed for
promotion through v1-e09-t04's gate. Two items for the next `card.markup` version follow from them,
under *Follow-up work*.

## Follow-up work

* **Merge overlapping same-style underline spans deterministically** (approved for filing by the PM,
  2026-12-07; the PM files it as its own p2 task in the next batch, and it is not built here).
  * **The change.** Merge on offsets only, like the selection snap, before the guard, so the answer
    needs no repair call.
  * **Why.** Overlapping underline spans were the most common reason for a `card.markup` repair, on
    the dev split:
    * **Round 1 (1.1.0):** 6 repairs in all, 4 of them `card.markup`, 2 of those for overlapping
      spans (`ld-009`, `pf-027`). No card was refused.
    * **Round 2 (1.2.0):** 9 repairs in all, 6 of them `card.markup`, 4 of those for overlapping
      spans (`pf-004`, `pf-008`, `ld-016`, `policy-003`). The repair did not fix them on `pf-004`
      and `pf-008`, so those two cards were refused.
* **The next `card.markup` version: markup within the cut** (the PM's held-out ruling, item 2, a
  known cost of 1.1.0, not a blocker). On held-out, against the Sonnet 4.6 baseline:
  * underline recall within the selection fell from 0.8120 to 0.5943;
  * highlight precision fell from 0.2567 to 0.1645.

  1.1.0 bought a cut of the right length and a short tag, the coach's priority. The next markup
  version should win back underline and highlight accuracy inside the cut without giving that up.
  Round 2's attempt at markup (1.2.0) lost on dev and is not a base for it.
* **The next `card.markup` version: markup spans that start or end inside a word** (the coach's
  `ld-016` verdict; the PM's ruling of 2026-12-10). Counted offline from round 1's local detail and
  the digest-checked snapshot copies, on the 20 dev cards, by the snap's own `inside_word` rule.
  Only counts and case IDs were printed.
  * **1.1.0:** 100 of 131 underline spans and 127 of 142 highlight spans have an edge inside a word
    (underline 40 starts, 82 ends; highlight 82 starts, 96 ends). Every dev card has at least one.
    On `ld-016`, 2 of 3 underline spans and 3 of 4 highlight spans do.
  * **The 1.0.0 baseline, the same cards:** 44 of 86 underline and 69 of 88 highlight spans, on 19
    cards. So 1.1.0 did not cause it, but it has more such spans.
  * **The coach, the same cards:** 21 of 1,174 underline and 26 of 569 highlight spans, on 12 cards
    (7 underline spans on `ld-016`). These are the ones he ends inside a word on purpose.
  * **They are miscounted offsets.** Of the 300 inside-word edges, 260 are within 3 characters of
    the nearest word edge and all are within 6. They fall on both sides, with no constant shift, as
    the passages' slips did before the snap.
  * A markup snap is forbidden in this task ("Snapping a markup span"). The coach's 47 deliberate
    inside-word ends on these cards are what a snap would erase, so any such rule needs its own
    ruling.
* **The next `card.markup` version: whole-paragraph and over-wide underlining** (the coach's
  `pf-022` and `pf-027` verdicts; the PM's ruling of 2026-12-10). From round 1's committed dev
  report, in scored characters:
  * **`pf-022`** underlines its whole cut, 413 of 413, where the coach underlines 548 of his 1,019.
    It is the only dev card underlined whole. Three more are underlined over three quarters:
    `pf-026`, `pf-033` and `policy-006`.
  * **`pf-027`** underlines 2,701 characters, against the coach's 528. It covers all 528, but its cut
    is 5,502 characters against his 766.
  * 8 of the 20 dev cards underline more characters than the coach: `ld-006`, `ld-013`, `pf-010`,
    `pf-011`, `pf-026`, `pf-027`, `pf-033` and `policy-003`. The median underline is 0.52 of the
    cut, against the coach's 0.42 of his (*What round 1 still gets wrong*, item 4).

* **Promotion of 1.1.0**, the version the PM proposes for promotion (held-out ruling, item 1), goes
  through v1-e09-t04's gate, which ties `CardSelector`'s pinned versions to `config/promoted.yaml`
  (ruling 2). Nothing here promotes.
* **The harness's DOCX for a refused card** (v1-e09-t03's addendum) is still open, for the PM to place.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-07

**Notes:**

Accepted, merging with `scripts/task pr --partial`. The Goal stays `InProgress`: ac3's last part,
the coach's review of round 1's five lowest dev cards, is the coach's, which is the case `--partial`
is for. Merging now puts 1.1.0, the snap and the harness on `dev`, so v1-e09-t04's gate can promote
1.1.0 while the review is pending. The coach's verdicts are recorded when the task is restarted.

I read the branch against `origin/dev` (23 files; the worktree is clean at `8b01562`) as well as the
report.

1. **ac1 and ac2 pass.** The proposal (`ff7ac9f`) came before any prompt or code change. The new
   versions and the snap were red first (`4e0a7e8`), all 12 planted breaks were caught, and both
   committed baselines still replay byte for byte.
2. **Prod is untouched, as the spec requires.** `CARD_SELECT_VERSION` and `CARD_MARKUP_VERSION` are
   not in the diff, and neither is `config/` or `debate_cli`. The only constant added is
   `SELECTION_SNAP_FROM_VERSION`, so 1.0.0 selections are used as answered.
3. **ac3, apart from the coach's review, is met.** Round 1 was kept on dev (F1 0.3619 to 0.5146,
   completeness 0.3585 to 0.4097, 0 unsupported text, 0 refusals). Round 2 was not kept, by the keep
   rule. Held-out was recorded once and not tuned on (F1 0.3213 to 0.5349, completeness 0.3144 to
   0.3866, all 10 cards improved). The total spend across the three recordings was $3.10.
4. **Deviations accepted:** the `card_selection.py` change (ruling 2, written into the spec) and the
   folder-check fix (held-out ruling, item 3, red at `3eb7b6b`, green at `234286c`, mutant caught).
   The report says plainly why the first held-out attempt stopped. That is the right way to report it.
5. **1.2.0 stays released and locked, and is never promoted.** Its dev report is committed as the
   record of why.
6. **Follow-ups placed:** the underline merge goes into the next PM batch as a p2. The next
   `card.markup` version, which wins back markup accuracy inside the cut, is noted for after Blake.
   The DOCX for a refused card stays on the PM's list.

## Resumed 2026-12-10: the coach's review recorded, ac3 closed

**Session status: COMPLETE.** The Goal is `Succeeded`. `scripts/task resume` recreated the branch
from `origin/dev` at `b935834`. No code, prompt, test or committed report changed. This session
changed only this report and the spec's phase.

**What this session did.**
1. **Checked the merged state.** `tests/evals/card_spans` and the snap's tests passed, and the prompt
   lock check passed (below).
2. **Recorded the coach's verdicts** on round 1's five lowest dev cards (`pf-022`, `ld-016`, `pf-010`,
   `pf-027`, `pf-008`) under *The coach's review of round 1's five lowest dev cards (ac3)*, in his
   words as the operator relayed them on 2026-12-10, with the PM's ruling of the same day. They hold
   no quoted article text.
3. **Added two follow-ups for the next `card.markup` version**, as the PM ruled, under *Follow-up
   work*. Both were counted offline from round 1's local detail, its committed dev report and the
   digest-checked snapshot copies, printing counts and case IDs only:
   * **Markup spans that start or end inside a word.** On the 20 dev cards, 100 of 131 underline
     spans and 127 of 142 highlight spans have an edge inside a word, by the snap's `inside_word`
     rule. That includes 2 of 3 underline and 3 of 4 highlight spans on `ld-016`. The 1.0.0
     baseline had 44 of 86 and 69 of 88, and the coach 21 of 1,174 and 26 of 569. 260 of the 300
     inside-word edges are within 3 characters of a word edge, so these are miscounted offsets.
   * **Whole-paragraph and over-wide underlining.** `pf-022` underlines its whole cut, the only dev
     card that does. `pf-027` underlines 2,701 scored characters against the coach's 528. 8 of the
     20 dev cards underline more than the coach.
4. **Set the Goal to `Succeeded`**
   (`uv run scripts/task_helper.py set-phase v1-e09-t09-card-prompts-cut-what-the-coach-cuts Succeeded`).
   The Plan's phase stays `Pending`, as in t01's and t03's specs.

The counting scripts were scratch files outside the repo, as v1-e09-t03's and round 1's
measurements were. 1.1.0 is still not promoted, and no prod version constant changed.

### Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with each round's cost, is ruled on by the PM before any prompt or code changes | PASS | Unchanged from the first session (`ff7ac9f`, ruled 2026-12-03). |
| ac2: the new versions (and the snap) hold by tests on the invented corpus shown failing first, the old versions unchanged and still replayable | PASS | Unchanged from the first session. Re-checked on the merged code: `hard_stop.py 115 … pytest tests/evals/card_spans packages/debate_core/tests/evidence/test_word_edges.py` → 155 passed in 6.59 s; `uv run scripts/lock_prompts.py --check` → exit 0. |
| ac3: the dev rounds scored against the Sonnet 4.6 baseline, the kept round raising dev F1 and read-text completeness with `unsupported_text_rate` 0, its held-out score recorded once, and the coach's review of its five lowest dev cards | PASS | Rounds and held-out as in the earlier sections: round 1 kept (dev F1 0.3619 → 0.5146, completeness 0.3585 → 0.4097, unsupported 0, no refusals), round 2 not kept, held-out recorded once (F1 0.3213 → 0.5349, completeness 0.3144 → 0.3866). **The coach reviewed the five lowest dev cards** (2026-12-10). His verdicts are recorded per card ID, and the PM ruled that they raise nothing blocking 1.1.0. |
| Node: `uv run pytest tests/evals/card_spans` | PASS | `tests/evals/card_spans` → 125 passed, within the 155 above. |

### Checks before this report

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py` (after the phase change) | OK: 698 files, 41 epics, 635 tasks, 22 releases |
| `uv run scripts/check_command_blocks.py --base origin/dev` | OK: no `#` comments in 763 shell code blocks in 277 Markdown files (1 session report changed) |
| `uv run --frozen python scripts/docs_index.py --check-descriptions` | All 74 indexed documents under docs/ have a description |
| `uv run --frozen ruff format --check .` / `ruff check .` | 2258 files already formatted / All checks passed |
| `uv run --frozen lint-imports` | Contracts: 20 kept, 0 broken |
| pyright | Not run: no Python file changed, so no package was changed |
| `hard_stop.py 115 uv run scripts/affected_tests.py --run --slow` | 49 test files chosen, reached through the report and the spec. Stopped at the 115-second limit at about 96% of the fast tests (load average about 6 from other sessions), with no failure or error mark in the lines kept. Over two minutes, so per agreement 10 the pull request's CI runs it. |
| The tests for what changed, and the always-run list, `-m "not slow and not live"`: `tests/specs`, `tests/architecture`, `tests/scripts/test_validate_specs_{prerequisites,epic_graphs,missing_values}.py`, `test_check_command_blocks.py`, `test_docs_index.py`, `tests/docs/test_check_links.py`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py` | 602 passed in 21.80 s |

### Files changed

* `docs/session-reports/v1-e09-t09-card-prompts-cut-what-the-coach-cuts.md`: the coach's verdicts and
  the PM's ruling in the coach-review section, two items under *Follow-up work*, and this section.
* `plan_specs/v1/e09-v1-quality-pilot/t09-card-prompts-cut-what-the-coach-cuts.yaml`: the Goal's
  phase, `Succeeded`.

### Deviations from the spec

None this session. As the PM asked, the coach-review section and *Follow-up work*, both from earlier
sessions, were added to. Nothing in them was removed, and no PM review was touched.

### Operator follow-ups

None. The operator pushes the branch and runs `scripts/task pr` after the PM's review.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-10

**Notes:**

Accepted, phase `Succeeded`, plain `scripts/task pr`. This session changed only this report and the
spec's phase, and the worktree is clean.

1. **ac3 is closed.** The coach's five verdicts are recorded word for word with no article text, and
   the PM's ruling sits beside them. All three criteria now pass.
2. **The inside-word count is the most useful new finding, and I'm correcting one conclusion from it.**
   100 of 131 underline spans and 127 of 142 highlight spans in 1.1.0 have an edge inside a word.
   260 of the 300 such edges are within 3 characters of a word edge, so they are miscounted offsets,
   which is what the coach saw on `ld-016`. The report says a markup snap would erase the coach's 47
   deliberate inside-word ends. It would not: a snap runs on the model's answer before the guard, and
   the coach's spans are the golden fixtures it is scored against, which nothing snaps. The only cost
   is the small scoring difference on those 47 edges. So a markup snap does not need to wait for the
   next prompt version. The PM is amending v1-e09-t10, which already works at the same place in
   `CardSelector.mark_up`, to widen the model's markup spans to whole words before merging them.
3. **Underlining whole paragraphs or too widely** (`pf-022`, `pf-027`, 8 of 20 over the coach) stays
   for the next `card.markup` version, after Blake.

