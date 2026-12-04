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

**The Goal stays `InProgress`.** ac3 is the operator's and the coach's: up to three dev rounds, the
kept round's held-out recording, and the coach's review. Today's dev spend was already $2.19 at
22:00 on 2026-12-03, so round 1's block stops if pasted today. Run it on another day that is not a
Wednesday.

## Questions for the PM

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

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-prompts-cut-what-the-coach-cuts` | Built; rounds open | Its criterion passes (below). The rounds, the held-out recording and the coach's review are ac3's, the operator's. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, with each round's cost, is ruled on by the PM before any prompt or code changes | PASS | Proposal committed at `ff7ac9f`, with no prompt, code or test changed. The PM ruled 2026-12-03 (above). The first prompt or code change came after, at `914e511` (the spec amendment) and `4e0a7e8`. |
| ac2: the new versions (and the snap, if ruled) hold by tests on the invented corpus shown failing first, the old versions unchanged and still replayable | PASS | **Red** at `4e0a7e8`, against skeletons (`word_edges` returning its input, the version options ignored, the summary empty): 59 failed, 28 passed, 6 errors (the summary fixture's own assertion). Of the 59, 19 are `FileNotFoundError`: each test looked for the 1.0.0-named report, and the skeleton named every 1.0.0 run `card.select-1.1.0…` (fact 1, shown live). **Green** at `c041d38`: 144 passed over the four files. **Old versions unchanged:** `git diff origin/dev -- prompts/card/select.md prompts/card/markup.md` is empty; the lock diff removes no line; `lock_prompts.py --check` → exit 0. **Old versions replayable, real corpus, offline:** `run_card_span_eval.py --as-recorded <report>` for each committed baseline → "this replay reproduces <report>", exit 0. Haiku: 30 cards, 67 calls, 8 repairs. Sonnet: 70 calls, 10 repairs. Each took about 3 s, and each committed file's SHA-1 was the same before and after. |
| ac3: the operator's dev rounds scored against the Sonnet 4.6 baseline, the kept round raises dev F1 and read-text completeness with `unsupported_text_rate` 0, its held-out score recorded once, the coach's review of its five lowest dev cards | NOT RUN | The operator's and the coach's. Round 1's block is under *Operator follow-ups*; no session makes a real model call. |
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
  `--as-recorded` on the report's own versions, and the snap count in the local detail (ruling 3A).
* `tests/evals/card_spans/runner.py`: `PromptVersions` passed to `CardSelector` and the guard; the
  answered selection kept, to count the snap's moves.
* `tests/evals/card_spans/report.py`: the file name carries the two card prompts only
  (`STEM_PROMPT_IDS`), so a round's report is named as its cassette root is.
* `scripts/card_span_round_summary.py`: the round summary (ruling 3A).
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

## Follow-up work

* **Promotion of a kept version** needs v1-e09-t04's gate to tie `CardSelector`'s pinned versions to
  `config/promoted.yaml` (ruling 2). Nothing here promotes.
* **The harness's DOCX for a refused card** (v1-e09-t03's addendum) is still open, for the PM to place.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
