# Session report: v1-e09-t17-card-type-guidance-oracle-experiment

| | |
|---|---|
| Task | `v1-e09-t17-card-type-guidance-oracle-experiment` — Cutting guidance chosen by card type is tested with the coach's labels before it is wired to --need |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t17-card-type-guidance-oracle-experiment.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t17-card-type-guidance-oracle-experiment.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t17-card-type-guidance-oracle-experiment` |
| Session status | PARTIAL: built per the PM's third-round rulings and the coach's approval, and Day 1 of three recorded (2026-12-15). card.select 1.4.0 carries the five tested paragraphs and the coach's whole-paragraph rule; kritik renders no block (Q12 A). ac1's paired result and ac2 stay open, so the session recommends a `--partial` close; the Goal stays InProgress. <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Q13 A (the PM, 2026-12-16): the three recording days start again on the synced code.** The sync
brought in t13's new markup answer schema, and Day 1's repairs no longer replay. Day 1 is recorded
again, from Thursday 2026-12-17, into `~/.debate-intelligence/t17-type-guidance-synced/`. The first
Day 1 stays outside the checkout as an uncompared record
([After the sync with dev](#after-the-sync-with-dev-2026-12-16-appended-after-the-pms-review)).

**Recommended: a partial close (`scripts/task pr --partial`), 2026-12-15; ACCEPTED 2026-12-16.** The
build is done, tested and checked. The recordings take three separate non-Wednesday days, and holding
the reviewed build in a worktree until then gains nothing:

* **What merges:** card.select 1.4.0 (locked), `CardType`, the selector's optional type, the
  harness's types and `--sample`, and the comparison's refusal. Nothing is wired: `cut` and
  `search --auto-cut` call the version they called before, with no type, and prod routing and
  `config/promoted.yaml` are unchanged. A merge changes no cut anyone makes.
* **What stays open, with the Goal InProgress:** ac1's paired result (Days 1 to 3 on the
  synced code, then the replays and the comparison into docs/data) and ac2 (the wiring, only on a go). Both are NOT RUN
  below.
* **How it resumes:** the operator runs one day's block at a time, each written into the report
  after the day before it. Each block runs from this worktree's path, which `scripts/task resume`
  recreates after a `--partial` finish. The recordings sit outside every checkout
  (`~/.debate-intelligence/t17-type-guidance-synced/`), so they survive the worktree's removal. Then `scripts/task resume` starts a session that
  replays the six recordings, commits the reports with their `COMMITTED_REPORTS_REPRODUCE` entries,
  writes the comparison into docs/data, applies Q1 B's rule, and wires the type on a go.
* **One check went to CI:** the affected set (849 of 849 files, through the root conftest's import
  of `settings.py`) was stopped by its 600-second bound at 97%, with no failure
  ([Checks before the report](#checks-before-the-report)).

**The first Day 1 (2026-12-15), with the coach's budget override, is an uncompared record (Q13 A):**
both recordings `record exit=0` and reproduced before the sync, but no longer replay after it. One
sample each: guidance selection F1 0.620, baseline 0.556, two cards refused in each arm
([Operator follow-ups](#operator-follow-ups)). They are not part of the comparison.

**Built (2026-12-15, after the PM's third round and the coach's approval).**

* **card.select 1.4.0** is 1.2.0's text exactly, plus one block in the user turn when the card's type
  is one of the five tested types. The block holds that type's coach-approved paragraph, then the
  coach's rule for every type. With no type, and for kritik, it renders byte for byte as 1.2.0
  (Q12 A). It is released and locked.
* **The rule for every type follows the coach's CQ2 answer:** the card is one continuous passage of
  whole paragraphs. When the claims are in paragraphs 1, 3 and 7, it is paragraphs 1 to 7. 28 of the
  coach's 30 cards already are, apart from gaps of 1 to 3 words
  ([The text 1.4.0 carries](#the-text-140-carries)).
* **`CardType`** is in `debate_core.evidence`. `CardSelector.select` takes an optional type, sends it
  to 1.4.0 (null when none is known), and refuses a type for an earlier version before any call.
* **The harness** gives a 1.4.0 run each card's confirmed coach type, and stops on an unconfirmed or
  missing one. A 1.2.0 run never opens the types file. `--sample N` names a recording, its report and
  its detail `<name>__sample-<N>` and records the sample in the report. The comparison refuses an arm
  holding two reports of one name (Q4 A).
* **Tests failed first, for their reasons**, in two stages, and 11 planted breaks are each caught
  ([Tests shown failing first](#tests-shown-failing-first-and-planted-breaks)). The plan node's
  command passes: `279 passed`.
* **Follow-ups for the next PM batch to file:** the kritik cards (Q12 A), the whole-paragraph start
  for untyped cuts (Q11 A), and `pf-003`'s label (CQ1) ([Follow-up work](#follow-up-work)).

The earlier rounds' summaries follow, and still hold where nothing above changes them.

**The kritik fetch (2026-12-15): 2 cards, short of 5, so the session stopped (Q10 A).**

* **Retrieved:** five of the ten sources (cards 3, 6, 7, 8, 9). Card 7's is the abstract only.
* **Matched by the golden labeller:** cards 8 and 9 only, and card 8 still needs the coach's
  attestation.
* **Refused by the labeller:** cards 3 and 6 hold 95-96% of the card's text, but the labeller stops
  at small breaks.
* **Not run:** Q9's Lancaster fetch would hit the same unreadable robots.txt as card 4's record page.

New Q12 asks the PM to choose: the recommendation is Q5's fallback, with five tested paragraphs and
kritik left to a follow-up ([What the fetch found](#what-the-fetch-found-2-cards-short-of-5-stopped-for-the-pm-q10-a)).

**The PM's second round (2026-12-15)** ruled Q8, Q9 and Q10 all A
([The PM's rulings](#the-pms-rulings-of-2026-12-15)):

* **Q8 A:** the kritik cards go into a separate set;
* **Q9 A:** the operator's fetch of the Lancaster manuscript PDF is under
  [Operator follow-ups](#operator-follow-ups);
* **Q10 A:** card 11 stays out unless the count is short of 5.

The spec carries all three as comments.

**The coach's lines in that round** came as the template's placeholders ("approved [or:
correction]"), not as answers. So **ac1's approval is still open.** The coach approves the third
draft, which follows the coach's later corrections C4 and C5, and answers CQ1 and CQ2. **Q11** waits
for the PM.

**Third draft (the coach's second round, 2026-12-15).** The coach reviewed the six paragraphs and
gave two corrections ([The coach's answers](#the-pms-rulings-of-2026-12-15)):

* **Uniqueness may predict.** A uniqueness card shows the status quo, and that includes where it is
  heading: whether a bill passes, who wins the midterms. The paragraph now says so, and stops where
  the source turns to what a new action would change, not where it turns to the future.
* **No card starts mid-paragraph.** One sentence now follows the paragraph of every type: the card
  starts at a paragraph's first word, even when the claim is in the middle of the paragraph.
  It overrides 1.2.0's own "unless" clause, which lets a card start at a sentence.

The rule matches the labels: 28 of the coach's 30 cards start at a paragraph's first word. One of
the two others, `pf-003`, starts after the first 59 words of its paragraph, and the coach is asked
about it. 1.2.0 at high starts mid-paragraph on 1 card of 30. The sentence reaches only typed cuts,
so new Q11 asks how the rule is made to hold for every cut.

The rest of this summary is the second draft's, and still holds.

The PM ruled on the first proposal on 2026-12-15
([The PM's rulings](#the-pms-rulings-of-2026-12-15)). The coach answered the three points about the
guidance text. This revision does four things, and still builds nothing: no prompt file, no code and
no model call.

* **The six paragraphs are revised** ([The guidance, revised](#the-guidance-revised-for-the-coachs-approval)):
  * **uniqueness:** by the coach's rule, start at the first coherent part of the article and give
    enough context, rather than "always the lede";
  * **answers:** include the author's setup of the view when it is present, and cut the card anyway
    when it is absent;
  * **kritik:** redrafted from how the coach cut the cards in the Foucault 1AC;
  * **every paragraph** is checked against the research's section 5, which the PM supplied.

  They wait for the coach's approval.
* **The spec carries the rulings.** Both scripts are now in `constraints.packages`, with the rulings
  as comments (Q4 A).
* **The kritik cards in the Foucault 1AC are assessed** ([Kritik golden cards](#kritik-golden-cards-from-the-coachs-foucault-1ac)):
  * **11 of its 12 cards pass the golden importer's rules.** The 12th has no link or DOI in its cite.
  * **Whether each source's full text can be had takes a live fetch,** which is the operator's. From
    the cites alone, 3 are likely retrievable, 5 depend on whether the article is open access, 2 need
    a different link, and 1 is likely paywalled.
  * **One operator block fetches all ten sources** without adding anything to the corpus.
* **Three new questions** cover how kritik cards join, the two cards from one article, and the card
  with no link ([Questions for the PM](#questions-for-the-pm)).

**The uniqueness figure.** The spec's .19 came from the research's own hand labels, which were made
before the coach confirmed the types (PM's note). Under the coach's confirmed types, the committed
reports put uniqueness between 0.266 and 0.591. **Link, at 0.441, is card.select 1.2.0 at high's
weakest type** ([What the labels show](#what-the-labels-show-by-type)).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `card-type-guidance-oracle-experiment` (Type guidance tested) | Built; Day 1 of 3 recorded | 1.4.0, the selector's type, the harness's types and samples, and the comparison's refusal are built and tested. The node's command passes. The experiment's result waits for the three days of recordings (ac1), and the wiring for a go (ac2). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach approves the per-type guidance text (operator), and the oracle experiment's paired result, overall and per type, is in docs/data (operator records) | NOT RUN (half met) | **The coach approved the third draft on 2026-12-15**, answered CQ1 and CQ2, and after the build approved 1.4.0's wording of CQ2; 1.4.0 carries the approved text with CQ2's rule ([The text 1.4.0 carries](#the-text-140-carries)). Day 1 is recorded and reproduces; the paired result needs Days 2 and 3 ([Operator follow-ups](#operator-follow-ups)), so it is not in docs/data yet. Left open for a `--partial` close. |
| ac2: if it goes, the type reaches card.select from --need and --argument for both search --auto-cut and cut, with the no-type fallback, by tests shown failing first; if not, the report says why and nothing is wired | NOT RUN | Depends on ac1's result. Nothing is wired: `cut` and `search --auto-cut` still call the version they used before, with no type. |
| Node: `uv run pytest packages/debate_core/tests -k "card_type or select"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests -k "card_type or select" -p no:cacheprovider` → `279 passed in 21.43s`. |

The checks run before this report are under [Checks before the report](#checks-before-the-report).

## The PM's rulings of 2026-12-15

| Question | Ruling | What it means here |
|---|---|---|
| Q1, the go rule | **B** | Go when all three hold: the mean selection F1 difference is above 0 (each card is the mean of its 3 samples); no type's mean is worse by more than 0.05; and underline F1 is not resolved worse (its interval is not wholly below 0). |
| Q2, baseline samples | **A** | 3 fresh recordings of 1.2.0 at high, one each recording day beside a guidance sample. |
| Q3, dev's $10 a day beside t13 | **A** | One pair a day. On a day t13 also records, the pair runs only while t13's planned spend plus $4.20 stays under $10. |
| Q4, scope | **A** | Both scripts are added to `constraints.packages`, with the rulings as comments above the list. |
| Q5, kritik | **amended** | With at least 5 kritik golden cards, kritik is a tested type: 1.4.0 carries six paragraphs, under the same go rule. Otherwise kritik renders no block, and its paragraph waits in this report. |
| Q6, argument_role | **A** | With the type given, the paragraph names the role. For answers and kritik, the model names the link the card is aimed at. |
| Q7, no type known | **A** | `cut` calls the version it uses today, unchanged. |

**The PM's second round, 2026-12-15:**

| Question | Ruling | What it means here |
|---|---|---|
| Q8, how kritik cards are added | **A** | A separate set, `tests/fixtures/golden_cards_kritik/`, with its own split and types files, grouped by article by t03's rule. The 30-card corpus, `split.json`, `card_types.json` and the committed reports stay unchanged. "Overall" stays the 30 cards, and kritik is judged as a type: its mean not worse by more than 0.05. The report and docs/data say that this experiment's kritik reading is in-sample, because the paragraph was drafted from these cards. |
| Q9, cards 4 and 5 | **A** | The operator fetches the Lancaster accepted-manuscript PDF ([block](#fetch-the-lancaster-accepted-manuscript-for-cards-4-and-5-q9-a)). If its snapshot holds both cards' text, both record that link as one article: one cluster, one split. |
| Q10, card 11 | **A** | Left out unless the count is short of 5. If it is short, the session stops and tells the PM. |

The same round's coach lines were the template's placeholders, not answers; ac1's approval stays open.

**The coach's answers on the guidance text** (ac1's approval, first round):

* **C1, uniqueness:** "usually start at the article's opening, but the real rule is start at the first
  coherent part of the article and give enough context for what the article is saying beyond the
  claims and warrants the card uses."
* **C2, answers:** include where the author sets up the view they refute when it is present. When it
  is absent, still cut the card: never reject the article for lacking it.
* **C3, kritik:** redraft from how the Foucault 1AC's cards are cut, and report which of them can
  become golden eval cards.

**The coach's answers on the second draft** (ac1's approval, second round, 2026-12-15):

* **C4, uniqueness may predict:** uniqueness should show the status quo, but a card that says it
  will continue into the future is not disqualified. An agenda politics DA's uniqueness predicts
  whether the bill passes or fails, and a midterms DA's predicts which party wins.
* **C5, every type:** no card starts in the middle of a paragraph. When the claim is in the middle
  of a paragraph, the card includes that paragraph's start.

**The PM's third round, and the coach's approval, 2026-12-15:**

| Question | Ruling | What it means here |
|---|---|---|
| Q12, kritik short of 5 | **A** | Q5's fallback: 1.4.0 carries the five tested paragraphs, kritik renders no block, and the kritik paragraph waits in this report. No kritik set in this task. The follow-up is written under [Follow-up work](#follow-up-work) for the next PM batch to file. |
| Q11, C5 for untyped cuts | **A** | A follow-up moves an untyped cut's start back to its paragraph's first word in code. Written under [Follow-up work](#follow-up-work) for the next PM batch. |

* **The coach approved the draft** (the third: uniqueness per C4, and the paragraph-start sentence).
* **CQ1, `pf-003`:** "should technically not start in the middle of a paragraph. If it does, that's my
  mistake." The label is left as it is in this task: it is a held-out golden label, and changing it
  changes every committed report's `pf-003` row. It is a follow-up.
* **CQ2:** a card never includes only part of a paragraph, and is one stretch: "if you want claims in
  paragraphs 1, 3, and 7 in a 10 paragraph article for one card, you need to cut the card as
  paragraphs 1-7." 1.4.0's rule for every type says so.

## What the labels show, by type

**Where these figures come from.** Every number below is a score, a count or a paragraph index from:

* the committed reports;
* the golden fixtures' `expected.json`, which hold the coach's selection offsets;
* the snapshot copies' paragraph boundaries;
* the local detail of t16's card.select 1.2.0-at-high recording.

No card or article text is quoted. The reads ran read-only, in seconds, from a scratch script
outside the repository.

**Selection F1 by type**, from the committed reports alone (`uv run --frozen
scripts/compare_card_span_reports.py`), over all 30 cards with the coach's confirmed types:

| Type | n | 4.6, 1.1.0 | 5.5 alone, 1.1.0 | hybrid 1.1.0 | 1.2.0 at high (selection P / R) |
|---|---|---|---|---|---|
| uniqueness | 3 | 0.507 | 0.266 | 0.446 | **0.591** (0.667 / 0.543) |
| link | 6 | 0.344 | 0.274 | 0.398 | **0.441** (0.875 / 0.400) |
| internal-link | 5 | 0.702 | 0.517 | 0.615 | **0.754** (0.972 / 0.715) |
| impact | 7 | 0.526 | 0.392 | 0.559 | **0.608** (0.980 / 0.527) |
| answers | 9 | 0.540 | 0.298 | 0.620 | **0.703** (0.805 / 0.722) |

**The research's table is not comparable with this one.** It labelled the cards from their tags:
4 uniqueness, 10 link, 2 internal-link, 7 impact and 7 answers. The coach's confirmed types differ:
3, 6, 5, 7 and 9. Its uniqueness .194 averages a different set of cards.

**Where 1.2.0 at high starts and stops, against the coach.** These are **dev cards only**, 20 of the
30. The guidance is drafted from them, as 1.3.0 was. The same read printed the held-out rows too, but
no sentence of the guidance rests on them.

* **Uniqueness, 1 dev card** (`pf-027`). The coach's cut starts at the article's first paragraph and
  runs 141 words. The model starts at paragraph 16 of 48, cuts 4.3 times the coach's length, and
  scores F1 0. This matches the research: the coach cuts the description of the present at the top,
  and the model looks for a claim.
* **Link, 4 dev cards.** The coach starts at paragraph 1, 1, 2 and 6, and the model later on all 4
  (paragraphs 9, 5, 5 and 14). The model cuts 0.10 to 0.60 of the coach's length; the coach's cuts
  are 625 to 1,096 words.
* **Internal-link, 3 dev cards.** One starts late and short: on `ld-006` the model starts at paragraph
  7 where the coach starts at 1, at 0.55 of the coach's length. One is an exact match, and one starts
  a paragraph early.
* **Impact, 4 dev cards.** The model starts at the coach's paragraph on all 4, and stops early on all
  4, at 0.11 to 0.74 of the coach's length. The coach's cuts are 351 to 2,024 words.
* **Answers, 8 dev cards.** No single pattern. The model starts later on 3, at the same paragraph on
  4 and earlier on 1; it cuts shorter on 4 and longer on 3.

## The guidance, revised for the coach's approval

### Where the block goes

This part is unchanged from the first proposal. card.select **1.4.0** is 1.2.0's text exactly,
system message included, with two additions: one new variable, `card_type`, and one block in the
user message, between the research need and the source:

```text
Research need: {{ research_need }}
{% if card_type %}
Card type: {{ card_type }}. <the paragraph for that type, from the six below>
<the paragraph-start sentence, the same for every type>
{% endif %}
The source:

{{ numbered_snapshot }}
```

* **Where the text lives.** The paragraphs are in the prompt file, as one Jinja `if`/`elif` over the
  type ids, and are locked with it. There is no prompt per type and no guidance text in code.
* **Where the type comes from.** It is always given and never guessed: in the experiment it is the
  coach's, from `card_types.json`, and once wired it comes from `--need` and `--argument`.
* **The type ids** are t15's: `uniqueness`, `link`, `internal-link`, `impact`, `answers` and `kritik`.
* **Kritik** renders a block only if Q5's condition is met.

### What changed from the first draft, and why

| Paragraph | Change | From |
|---|---|---|
| uniqueness | Starts at "the first coherent part of the article", which is usually its opening but not a heading, caption or byline. It gives enough context for what the article says beyond the card's own claims and warrants. It adds that description of the present is evidence, and to prefer the most recent facts with their dates. | C1. Section 5's uniqueness row: "Often the article's opening or news lede. Descriptive text counts. Prefer the most recent statement." |
| link | "showing how" became "showing why", for the *because*. | Section 5: "Must include the *because*, not only the claim." |
| internal-link | Adds "with the reasoning between them". | Section 5: "Both ends of the step (A leads to B) and the reasoning between them." |
| impact | "the whole escalation" "to the worst result … and its size", and not only the last, most dramatic sentence. | Section 5: "the escalation story through to the terminal outcome and its magnitude … not only the scary last sentence." |
| answers | Starts at the author's setup when it is present. When it is absent, the card is cut anyway and the absence is not counted against the source in need_alignment. | C2. Section 5: "The claim being refuted plus the author's reasons or data." |
| kritik | Redrafted from the coach's 11 linked cards (below): long, from the author's setup of the concept, through its application, to the author's own conclusion; a news example is cut as a report. | C3. Section 5: "assumptions, representations or logic … Usually longer academic paragraphs. Keep the theory that makes it a link, not only the conclusion." |

**The third draft's changes** (the coach's second round):

| Paragraph | Change | From |
|---|---|---|
| uniqueness | Proves where things stand *and where they are heading* without the plan, with predictions as examples: a bill passing or failing, a party winning an election, a trend continuing. A forecast of the status quo's own course belongs in the card. It prefers the most recent facts *and forecasts*. The stopping point moves: no longer where the source turns to predicting or explaining causes, but where it turns to what a new action would change, or to recommending one. | C4. Section 5 says "the status quo *now*"; C4 widens it, and the coach's answer wins where they differ. |
| every type | A new sentence after the type's paragraph: start at a paragraph's first word, even when the claim is mid-paragraph and the paragraph's opening sentences are off it. | C5. It overrides 1.2.0's system-message rule, "Start at the beginning of a paragraph … unless that paragraph's opening or closing sentences are off the claim; then start at the beginning of a sentence", for the start of a typed cut. |

**C5 against the labels and the model** (counts from the same read-only scratch script, on all 30
cards; no text printed):

* **The coach:** 28 of 30 cards start at a paragraph's first word in the snapshot.
  * `policy-011` (answers, dev) starts 2 words in, after a dateline, a dash included.
  * `pf-003` (internal-link, held-out) starts 59 words into a 144-word paragraph (the article's
    median is 132), after a sentence ends. So the snapshot did not run two paragraphs together.
    Its start is the one real exception, and the coach is asked about it.
* **1.2.0 at high** starts mid-paragraph on 1 card of 30 (`ld-003`, link, dev, 15 words in). Its
  later passages, 6 on 4 cards, all start at a paragraph's first word.
* **What C5 can move, then, is small:** the sentence makes an absolute rule hold rather than fixing a
  common miss.

**Checked against section 5.** Each paragraph now carries its section 5 row, apart from two choices:

* **Uniqueness follows C1 where the two differ:** "the first coherent part" replaces "the opening or
  news lede", and the lede stays as the usual case.
* **Section 5's markup column is left out.** It belongs to card.markup, which follows v1-e09-t13.

### The six paragraphs

**Uniqueness** (216 words; third draft, C4):

> This is a uniqueness card. It proves where things stand and where they are heading without the
> plan or the other side's action: current facts, a trend that is underway, and what the status quo
> will bring. Uniqueness often predicts: whether a bill will pass or fail, which party will win an
> election, whether a trend will continue. A forecast of the status quo's own course belongs in the
> card as much as a description of the present. Start the card at the first coherent part of the
> article, usually its opening paragraphs: the first stretch of prose that makes sense on its own, not
> a heading, a caption or a byline. Give the listener enough context to follow what the article is
> saying, beyond the claims and warrants the card itself relies on. The card does not need a sentence
> that argues a claim, so do not skip ahead to a later paragraph only because it states the need's
> claim more plainly. Prefer the most recent facts and forecasts the source gives, with their dates.
> Stop where the source turns from the status quo and its course to what a new action would change, or
> to recommending one. When that part is short, the card is short: do not pad it. In argument_role,
> answer uniqueness.

**Link** (113 words):

> This is a link card. It proves that the action the need names, such as a policy, a law or a
> decision, causes the effect the debater's argument needs. A debater cuts it long: from where the
> source introduces the action, what it does and whom it affects, through each step by which it
> produces the effect, to the effect itself. Start where the source first describes the action, which
> is often near the top of the article, not at the sentence that names the effect. Run through the
> whole mechanism: a passage that states the effect without showing why the action causes it is not
> a link card. In argument_role, answer link.

**Internal-link** (100 words):

> This is an internal-link card. It proves one step in the middle of a chain: that one effect leads
> to the next. A debater cuts it from where the source sets up the cause the step starts from, through
> the author's reasoning, to the consequence. Both ends of the step belong in the card, with the
> reasoning between them: a passage that describes only the cause, or only the consequence, does not
> prove the step. Start where the source introduces the cause, which is often several paragraphs
> before the sentence that states the step most plainly. In argument_role, answer internal_link.

**Impact** (104 words):

> This is an impact card. It proves why the outcome at the end of the chain matters: how bad it is,
> how many it reaches, how fast and how likely. A debater cuts it through the whole escalation: from
> where the source introduces the outcome, through each way the author says it escalates or spreads,
> to the worst result the author describes and its size. Do not stop at the first sentence that says
> the outcome is harmful, and do not cut only the last and most dramatic sentence: the chain between
> them is usually why the card is read. In argument_role, answer impact.

**Answers** (163 words):

> This is an answers card. It responds to an argument the other side makes: it shows that the
> argument's claim is false, that its cause does not lead to its effect, that the effect is small or
> unlikely, or that it runs the other way. The need says which claim is answered. Cut where the author
> argues against that claim. When the author sets up the view they answer, start there, so a listener
> knows what is being refuted. When the source does not set it up, start where the author's answer
> begins and cut the card all the same: a source is no weaker an answer for lacking the setup, so do
> not count its absence against it in need_alignment. Run through every reason and piece of evidence
> the author gives against the claim. A passage that only states the view, or agrees with it, is not
> an answers card. In argument_role, name the link of the chain the answer is about.

**Kritik** (166 words). It ships only under Q5's condition.

> This is a kritik card. It criticizes the assumptions, representations or logic that the other
> side's argument, or the system it defends, relies on. Most kritik evidence is academic theory, and a
> debater cuts it long, often a whole section of the author's argument. Start where the author sets up
> the idea, at the opening of a section or at the paragraph that introduces the concept or turns to
> it, not at the sentence that states the conclusion. Carry the theory through its application to the
> case at hand, which is what makes it a link, and stop at the author's own conclusion to that part of
> the argument. Leave out only a stretch that is off the argument. When the source is a news report
> the kritik uses as an example, cut it as a report: from where it begins to set out the facts the
> argument rests on, through those facts. In argument_role, name the link of the chain the criticism is
> aimed at.

**Every type: the paragraph-start sentence** (42 words; third draft, C5). It follows the type's
paragraph inside the block, so every typed cut gets it:

> Whatever the type, start the card at the beginning of a paragraph. When the sentence that matters
> is in the middle of a paragraph, the card still starts at that paragraph's first word, even when its
> opening sentences are off the claim.

### The text 1.4.0 carries

`prompts/card/select@1.4.0.md` holds the five tested paragraphs exactly as the coach approved them in
the third draft above. The kritik paragraph is not in it (Q12 A). The sentence for every type is the
third draft's, widened to the coach's CQ2 answer: whole paragraphs at both ends, and one stretch.

> Whatever the type, cut the card as one continuous passage of whole paragraphs: start at the
> beginning of a paragraph (start_offset 0) and end at the end of a paragraph (end_offset null), never
> partway through either, even when a paragraph's opening or closing sentences are off the claim.
> When what the card needs is in paragraphs 1, 3 and 7, cut paragraphs 1 to 7, every paragraph
> between them included.

It overrides two lines of 1.2.0's system message for a typed cut: "start at the beginning of a
sentence" when a paragraph's opening is off the claim, and "use more than one [passage] only to leave
out a stretch that is off the argument". **The coach approved the C5 sentence, and on 2026-12-15 approved
this wording of CQ2 as 1.4.0 carries it,** after the build. The wording is the session's, from the
coach's own words, so the coach read it before any recording: recorded answers are keyed to the
prompt's text, and a change would have been a new version.

**CQ2 against the coach's 30 cards** (the same read-only counts as C5's, no text printed):

* **One stretch from a paragraph's start to a paragraph's end:** 16 exactly. 12 more do so apart from
  gaps of 1 to 3 words, which the coach's cut steps over, most likely reference markers left out. So
  28 of 30 fit the rule in substance.
* **The two that do not are held-out:** `pf-003` (CQ1, the coach's own mistake) and `pf-014`, which
  leaves out 33 words once.
* **1.2.0 at high** cuts one stretch from a paragraph's start to a paragraph's end on 24 of 30.

**How a block renders** (tested in `packages/debate_core/tests/application/test_card_type_guidance.py`):

```text
Research need: <the need>

Card type: link. <the link paragraph>

<the rule for every type>

The source:

<the numbered source>
```

## Kritik golden cards from the coach's Foucault 1AC

**How the file was read.** The PM's file was read where it lies and never copied into the
repository. A scratch copy outside the repository (same SHA-256) was read two ways:

* by the golden importer's own `list` step (`scripts/import_golden_card.py list`, 1.4 s). It applies
  the corpus's rules and prints counts only;
* by the platform's DOCX parser, through the importer's `_parse`, for each card's length, paragraphs
  and formatting.

Nothing here quotes a card's text or tag. Each card is named by its order in the file.

### How the coach cuts them, which the kritik paragraph follows

* **The file:** an LD 1AC in two contentions plus an advocacy, with 12 cards.
  * 9 are academic: 8 journal articles and 1 essay on an open web journal.
  * 2 are news reports, used as examples (cards 2 and 12).
  * 1 has no link.
* **Long:** the 11 linked cards run 295 to 2,716 words, median **1,111**. The coach's dev cards in the
  golden corpus have a median of 397.
* **Where they start.** Every theory card starts where the author sets up the idea:
  * at a section's heading (card 6);
  * at a transition into the concept, such as "having shown X, I turn now to Y" (card 1);
  * at a topic sentence that introduces it (cards 4, 5, 7, 8, 9 and 10);
  * at a reference back to the argument so far (card 3).

  None starts at a sentence that states its conclusion. Card 12, a news report, starts at its
  article's lede. Card 2 starts where the report sets out its subject; whether that is the article's
  opening is checked against the snapshot after the fetch.
* **Where they end:** at the author's own concluding sentence for that part of the argument.
* **What is kept:** the theory and its application to the case (algorithmic targeting). Three cards
  (8, 9 and 10) leave stretches out with an omission mark.
* **Marking:** 24% to 67% of each card's text is underlined, and the 11 linked cards carry no
  highlighting.

**In-sample.** The kritik paragraph was drafted from all 11 of these cards, so in this experiment no
kritik card is independent of it, held-out or not.

### Which can become golden eval cards

A golden case needs four things:

* **The coach's attestation:** the importer asks the coach, by ID, whether the coach cut or re-cut the
  card and reviewed it for names.
* **The full source text in a snapshot.** `record` stores a snapshot for an ACCESSIBLE fetch and drops
  the case for any other status.
* **The labeller finding the card's text in that snapshot.** A stored abstract page fails here.
* **The link the importer records,** which is the cite's first `http` link, or its DOI as a
  `doi.org` link.

**Whether the full text can be had is a live fetch,** which the operator runs (the operator follow-up
below). The table gives what the cite alone shows. "Unknown" means the DOI resolves to the
publisher, which serves the full text only if the article is open access.

| Card | Source | Words, paragraphs | Link the importer records | Expected from the cite, and why |
|---|---|---|---|---|
| 1 | journal, Project MUSE | 749, 1 | `muse.jhu.edu` article page | **Likely not.** MUSE serves full text to subscribers. Expect PAYWALLED, or an abstract page the labeller cannot match. |
| 2 | news, +972 Magazine | 2,716, 38 | `972mag.com` article | **Likely yes:** an open magazine page. |
| 3 | journal, *Digital War* (Springer) | 1,345, 3 | `doi.org/10.1057/…` | Unknown: depends on open access. |
| 4 | journal, *Critical Studies on Security* | 1,110, 1 | `eprints.lancs.ac.uk` record page | **Not by this link:** the record page holds the abstract, and the accepted manuscript is a PDF linked from it. The card's text carries stray line numbers, as a line-numbered manuscript would, so the PDF's own link likely holds it (Q9). |
| 5 | the same article as card 4 | 396, 1 | the same record page | As card 4. Cards 4 and 5 are one article, so one cluster in the bootstrap and one split. |
| 6 | journal, *Ethics & International Affairs* (Cambridge) | 2,234, 10 | `doi.org/10.1017/…` | Unknown: depends on open access. |
| 7 | journal, *Review of International Studies* (Cambridge, 2008) | 1,111, 1 | `doi.org/10.1017/…` | Unknown, likely paywalled. |
| 8 | journal, *Perspectives on Politics* (Cambridge Core) | 576, 3, omission cut | `cambridge.org` article page | Unknown. The card's text carries Cambridge Core's reference-link residue, which suggests it was copied from that page's full text. **Its cite carries another cutter's mark than the coach's**, so it is in only if the coach answers that the coach cut or re-cut it. |
| 9 | essay, *transversal* (eipcp) | 1,162, 1, omission cut | `transversal.at` page | **Likely yes:** an open web journal. |
| 10 | journal, *European Journal of International Relations* (SAGE) | 1,141, 1, omission cut | `doi.org/10.1177/…` | Unknown: depends on open access. |
| 11 | journal | 6,386, 35 | none | **No.** The cite has no link or DOI, so the importer leaves it out ("no link or DOI in the cite") and nothing can fetch its source (Q10). |
| 12 | news, NBC News | 295, 7 | `nbcnews.com` article | **Likely yes:** an open news page. |

**What that adds up to:**

* **likely retrievable:** 3 cards (2, 9 and 12);
* **depends on open access:** 5 cards (3, 6, 7, 8 and 10), card 8 also on the coach's answer;
* **retrievable only by the PDF's link:** 2 cards from one article (4 and 5);
* **likely not:** 1 (card 1);
* **not a candidate:** 1 (card 11).

**Reaching Q5's 5 cards therefore needs at least two of the open-access five, or the manuscript PDF.**
The fetch settles it. After the fetch, the session checks each snapshot against its card's text
offline, as counts only, and brings the count to the PM before anything is imported.

### What the fetch found: 2 cards, short of 5 (stopped for the PM, Q10 A)

The operator ran the ten-source fetch on 2026-12-15. Its JSON reports are in
`~/.debate-intelligence/t17-kritik-fetches/`, and the snapshots are in the local dev store. The
session then ran two read-only checks:

* **The golden labeller's own matching** (`label_golden_card._align`, the step that writes a case's
  offsets), on each stored snapshot against its card, through `import_golden_card._parse`.
* **Where it refused, a word-run count:** the share of the card's 6-word runs that the snapshot
  holds anywhere, and how many times a run stops matching.

Both printed counts only. Nothing was imported, and no card or article text was printed.

| Card | Fetch | Snapshot | The labeller on the card's text |
|---|---|---|---|
| 1 | exit 3, ERROR: the page was a "verification required" page, 29 words | none | no snapshot |
| 2 | exit 3, BLOCKED: 403 with a Cloudflare challenge | none | no snapshot |
| 3 | exit 0, ACCESSIBLE | 16,821 words, 221 paragraphs | **Refused:** it matched the first 228 of the card's 7,664 characters, then lost its place. The snapshot holds 96% of the card's 6-word runs, but the card stops matching at 10 places. |
| 4, 5 | exit 3, ROBOTS_DISALLOWED: robots.txt on eprints.lancs.ac.uk could not be read (`robots_unreachable`), which the fetcher treats as a refusal | none | no snapshot |
| 6 | exit 0, ACCESSIBLE | 7,685 words, 76 paragraphs | **Refused:** it matched the first 620 of the card's 12,433 characters. The snapshot holds 95% of the card's 6-word runs, and the card stops matching at 22 places. |
| 7 | exit 0, ACCESSIBLE | 163 words, 2 paragraphs: the abstract | **Refused:** none of the card's text is in it. |
| 8 | exit 0, ACCESSIBLE | 11,714 words, 58 paragraphs | **Found:** 2 segments, no cut the cutter did not mark. The card starts at the first character of paragraph 14 of 58. It is still in only if the coach attests to it. |
| 9 | exit 0, ACCESSIBLE | 9,239 words, 60 paragraphs | **Found:** 5 segments, no cut the cutter did not mark. The card starts at the first character of paragraph 23 of 60. |
| 10 | exit 3, BLOCKED: 403 with a Cloudflare challenge (SAGE) | none | no snapshot |
| 12 | exit 3, PAYWALLED: Piano's metering script | none | no snapshot |

**The count is 2 (cards 8 and 9), and card 8 also needs the coach's attestation.** That is short of
Q5's 5, so the session stops here, as Q10 A asks. Card 11 is not added, and no kritik case is
imported.

**What the paths to 5 would take.** None is available within this task:

* **Cards 3 and 6** have their article's full text stored. The labeller refuses them because it
  needs every word of the card in the article's order, and the card stops matching at 10 and 22
  places. Only 2 and 1 of the cards' words are absent from the article entirely. So the breaks are
  most likely where the article's extracted text and the card differ in small ways, such as
  reference markers or citations kept on one side and not the other. Telling which would need the
  texts side by side, which the session does not print. Labelling them needs a change to the
  labeller, which is outside this task's packages.
* **Cards 4 and 5** depend on eprints.lancs.ac.uk's robots.txt. Its manuscript PDF is on the same
  host, so Q9's fetch is refused the same way while robots.txt cannot be read. Even with both
  cards, the count is 4.
* **Card 11** needs its link added to the coach's file, and a fetch of a source nothing has tried
  yet.

The question is the new Q12 under [Questions for the PM](#questions-for-the-pm).

### How they are added (Q8 A)

**Ruled A on 2026-12-15:** a separate kritik set. **This experiment's kritik reading is in-sample:**
the kritik paragraph was drafted from all 11 linked cards, these included, so its kritik row says
how well the paragraph fits the cards it came from. It does not say how the paragraph does on new
ones. docs/data will say the same beside the kritik row.

The reasoning behind the ruling:


**Committed baselines replay against the whole corpus.** The harness replays a committed report
against the current corpus and `split.json` (`scripts/run_card_span_eval.py`, line 772 on). A case
added to the 30-card corpus has no cassette in any committed report's folder. So adding kritik cases there would stop every committed `--split all` report from reproducing,
because the new cases have no recorded answers. That includes the report `config/promoted.yaml`
names. (The harness records the split's digest in a report, but does not check it on a replay.) The harness already takes `--fixtures`
and `--split-file`, so a separate kritik set needs no change to the gate's inputs.

**If every candidate gets in** (10 articles), t03's split rule gives these counts. The rule groups
cases by article, and holds out a third of the groups, rounded half up, within each (event, source
type) stratum:

* **LD journal:** 7 articles, 2 held out;
* **LD news:** 2 articles, 1 held out;
* **LD unknown:** 1 article (card 9), none held out.

That is **7 dev articles and 3 held-out**. With fewer cards, the same rule runs on the ones that get
in.

**The kritik set's cost is not computed yet.** It depends on each source's length, so the session
computes it from the snapshots after the fetch. Each card adds one select and one markup call to each
of the six recordings.

## Samples and pairing

The design is unchanged and ruled (Q1 B, Q2 A, Q4 A), and now built: `--sample N` names each
recording, and the comparison refuses an arm that holds two reports of one name.

**The two arms.** Both run dev's configuration: card.select on Sonnet 5.5 at effort high, and
card.markup 1.1.0 on Sonnet 4.6 (Bedrock). They differ only in the select version:

* **guidance:** card.select 1.4.0, with each card's type from `card_types.json`;
* **baseline:** card.select 1.2.0.

**Recording.** Each arm has three samples. Each sample is its own `--split all` recording into its own
folder, because a cassette's key is the prompt, its version, its variables and the schema, so samples
of one card would share a key. Each report is named `__sample-<N>`. There is no kritik set (Q12 A).

**Pairing.** `scripts/compare_card_span_reports.py` takes three reports per arm:

* each card is scored as the mean of its samples;
* the difference is taken card by card;
* the 95% interval comes from 10,000 resamples of the articles, seed 20261215;
* the by-type rows use the coach's types.

**The fix (Q4 A), built.** The comparison script keys an arm by report file name and finds a detail by
the report's stem. It now refuses an arm that holds two reports of one name, naming both paths.

**The type in a guided run.** The harness reads `card_types.json` only for a version that reads a
type. It requires the file to name exactly the corpus's cases, and every card cut to carry one
confirmed type. All 30 are confirmed (t15). A duplicate pair carries one type.

## Cost and schedule

The baseline is t16's recording of 1.2.0 at high: **$1.7506 for all 30 cards**, select and markup
together.

* **The block** adds at most about 408 input tokens to a call. The largest block is uniqueness's:
  216 words, plus the 70-word rule for every type and the 3-word "Card type" line, at the second
  draft's ratio of 240 tokens to 170 words. That is $0.000816 a call at $0.002 per 1,000 input
  tokens, or **at most $0.0245 per 30-card sample**. A guidance sample is therefore about $1.775.
* **The experiment on the 30 cards** (Q2 A): 3 × $1.775 + 3 × $1.7506 = **$10.58**.
* **Each day's pair** is $3.53, or $4.23 with 20% more allowed for longer cuts at markup. Q3's $4.20
  came from the first draft's shorter block, and the operator's check uses $4.23. There is no kritik
  set to add (Q12 A).
* **Schedule.** Three recording days, none a Wednesday, each recording capped at `--max-cost 3`.

## What happens after the approvals

1. **Done: card.select 1.4.0**, written as 1.2.0 plus the approved block and locked. A test pins that
   with no type, and with kritik, it renders exactly as 1.2.0 does.
2. **Done: a `CardType` in `debate_core.evidence`.** `CardSelector.select` takes an optional type,
   and sends `card_type` only to a version whose template reads it.
3. **Done: the harness and the comparison:** the coach's type for a guided version, sample names,
   and the refusal of two reports of one name.
4. **Dropped: the kritik set** (Q12 A).
5. **Next: the operator's recordings**, one block per day for three days, with t16's guards.
6. **The session's replays and comparison.** The result goes into docs/data, and the rule is applied.
7. **On a go, the wiring.** The type comes from:
   * `--need`'s need in the da/advantage family;
   * `--argument`'s family, where `k` is kritik;
   * an optional `--type` on `cut`;
   * no type: today's version (Q7 A).

v1-e09-t13 is changing `container.py` beside this task. The wiring expects to sync with it there, and
stays out of the markup prompts.

## Questions for the PM

**None open.** Q1 to Q12 are ruled, and the coach approved the third draft and answered CQ1 and CQ2.
The block below is the third round's relay, kept for the record.

```text
v1-e09-t17, third round (session report, Questions for the PM). Q1-Q7 were ruled on 2026-12-15,
Q8-Q10 (all A) in the PM's second round. Open: the coach's approval with CQ1 and CQ2, Q11 and Q12.

For the coach: the third draft (ac1's approval)
  Changed since your second-round corrections, both in the report under "The six paragraphs":
  - Uniqueness (C4): proves where things stand and where they are heading without the plan, with a
    bill passing or failing, a party winning an election and a trend continuing as examples. It
    stops where the source turns to what a new action would change, or to recommending one, no
    longer where it turns to the future.
  - Every type (C5): one sentence after the type's paragraph. The card starts at a paragraph's first
    word, even when the sentence that matters is mid-paragraph.
  Link, internal-link, impact, answers and kritik are unchanged from the second draft.
  Approve, or correct, the two changes. Two short questions on C5:
  CQ1. Your card pf-003 (internal-link, held-out) starts after the first 59 words of its
       paragraph, at a sentence. It is the one card of your 30 that does. Is that card an
       exception to C5, or should its label start at the paragraph's first word?
  CQ2. When a card is cut as more than one passage, does C5 apply to each passage's start, or only
       to the card's first? 1.2.0 already starts all 6 of its later passages at a paragraph.

Q8 (ruled A). How kritik golden cards are added, once the fetch shows at least 5 can be.
  A (recommended): a separate kritik set, tests/fixtures/golden_cards_kritik/, with its own split
     file (t03's rule, grouped by article: if all 10 articles get in, 7 dev and 3 held-out) and
     its own types file. It is recorded beside each sample with the harness's existing --fixtures
     and --split-file. The 30-card corpus, split.json, card_types.json and every committed report
     stay as they are. "Overall" in the go rule stays the 30 cards, comparable with t15 and t16,
     and kritik is judged as a type: its mean not worse by more than 0.05.
  B: as A, with every kritik card in dev. The kritik paragraph was drafted from all of them, so no
     kritik card is independent of it in this experiment.
  C: into the main corpus and split.json, by its "a later case is added by hand" clause. Every
     committed --split all report, the one config/promoted.yaml names included, then stops
     reproducing (the new cases have no recorded answers) until the harness learns to replay only
     a report's own cases.
  Why A: nothing the promotion gate reads changes, and the held-out kritik cards stay held out for
  later prompt work (t13's markup, t19's examples). Under A, this experiment's kritik reading is
  in-sample either way; the report will say so.

Q9 (ruled A). Cards 4 and 5 (one article) record the Lancaster EPrints record page, whose stored text is the
    abstract. The card's text carries a line-numbered manuscript's stray numbers.
  A (recommended): the operator opens the record page, copies the accepted manuscript PDF's link,
     and fetches it too. If its snapshot holds both cards' text, the two cases record that link.
     They form one article: one cluster, one split.
  B: leave both out.
  Why A: it is the likeliest way to two more cards after the open pages, at the cost of one fetch.

Q10 (ruled A). Card 11 has no link or DOI in its cite, so the importer leaves it out.
  A (recommended): leave it out, unless the count is short of 5.
  B: the coach adds its source link to the cite in their file now, and the session lists the file again.
  Why A: adding a link changes the coach's card file for one card that is 6,386 words long, about six
  times the others' median. It is worth that only if it decides whether kritik is tested.

Q11. C5 (no card starts mid-paragraph) reaches only typed cuts: the sentence is in the type's block,
     and an untyped cut sends 1.2.0 unchanged (Q7 A), whose rule lets a card start at a sentence.
  A (recommended): this experiment carries C5 in the block only, so it tests one change. A follow-up
     task makes it hold for every cut: CardSelector moves a cut's first passage back to its
     paragraph's first word. That moves offsets only, never text. Its effect on the 30 cards is
     measured by replaying recorded answers, with no model call. On 1.2.0 at high it moves 1 card,
     ld-003.
  B: the same move in this task, applied to both arms. The baseline is then no longer exactly what
     dev cuts with, and the change reaches every cut, untyped ones included, beyond this spec's
     scope.
  C: prompt only. Typed cuts follow C5, and untyped cuts keep 1.2.0's sentence-start allowance.
  Why A: the coach states C5 as absolute, and a prompt only makes it likely. Moving the start in code
  makes it certain, at no cost. Keeping it out of this experiment leaves the comparison measuring the
  guidance alone.

Q12. The kritik fetch (report, "What the fetch found"): 2 cards can be labelled, cards 8 and 9, and
     card 8 only with the coach's attestation. That is short of Q5's 5, so the session stopped
     (Q10 A).
     - Cards 3 and 6 have their full text stored. The labeller refuses them at small breaks: 10 and
       22 places, with 95-96% of the cards' 6-word runs in the article.
     - Cards 4 and 5: Lancaster's robots.txt could not be read, so Q9's PDF fetch would be refused
       the same way. Even with them, the count is 4.
     - Cards 1, 2, 10 and 12: verification page, Cloudflare challenge or paywall.
     - Card 7: the abstract only.
  A (recommended): Q5's fallback. 1.4.0 carries the five tested paragraphs, a kritik type renders
     no block, and the kritik paragraph waits in this report. No kritik set is added in this task.
     A follow-up task makes the labeller name and tolerate those breaks, re-tries Lancaster, and
     takes the coach's attestation for card 8. With 3, 6, 8 and 9 that is 4 cards; with 4 and 5,
     6. The kritik paragraph is tested once 5 are in.
  B: hold this task until that labeller change lands, then run the experiment with six paragraphs.
  C: add cards 8 and 9 now as a 2-card kritik set, recorded beside each sample but outside the go
     rule, as a reading only.
  Why A: the five-type experiment needs nothing from the kritik cards, and B holds it for a tool
  change outside this task's packages. Under C, two in-sample cards from two articles give no
  interval worth reading. The kritik paragraph was drafted from these cards anyway, so nothing
  measured is lost by waiting.
```

## Tests shown failing first, and planted breaks

**Stage 1, the selector** (at `e20e92f`: 1.4.0's file and `CardType` present, the selector unchanged,
`takes_card_type` answering False, no lock entry):
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
packages/debate_core/tests/application/test_card_type_guidance.py -q -n 0 --tb=line` →
`11 failed, 14 passed`. Each failure is for its reason:

* the lock has no 1.4.0 entry (1);
* `takes_card_type` answers False for 1.4.0 and 1.10.0 (2);
* 1.4.0 refuses a call with no `card_type`, `PromptRenderError: ... missing variable(s) card_type`
  (7: the six types and the null type);
* `DID NOT RAISE ValueError` for a type given to 1.2.0 (1).

The 14 that passed are the rendering tests, which need only the prompt file, and the checks that
1.2.0 is sent exactly what it was before.

**Stage 2, the harness and the comparison** (at `6fb632e`: the selector built, the harness's
options parsed and unused):
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest
tests/evals/card_spans/test_card_type_guidance_samples.py -q -n 0 --tb=line` → `10 failed, 4 passed`.

* the coach's type never reaches the call: the 1.4.0 replay stops, `assert 2 == 0` (1);
* no refusal of an unconfirmed type or an uncovered case: the message lacks "not confirmed" and
  `pf-901` (2);
* no sample: the report is named without `__sample-2`, sample 0 and -1 are accepted, and the
  sample-named reports the replay and comparison tests read do not exist (5);
* the comparison's arms of sample-named reports cannot be built (2).

The 4 that passed are guards that must hold either way: 1.2.0 is given no type, never opens the
types file, swapped types find no recorded answer, and a run that is not a sample names none.

A first stage-2 run had most failures for one shared reason (the guided world's calls unanswered),
so the sample and comparison tests were moved onto 1.2.0 and 1.1.0 worlds, where each fails for its
own (commit `Run the sample and comparison tests on unguided worlds`).

**Planted breaks**, one at a time, each test file run whole, restored with `git checkout HEAD --`
(a scratch script outside the repository):

| Break | Caught by |
|---|---|
| `takes_card_type` from after 1.4.0 | 8 failed: the version test, and 1.4.0 refusing the selector's own call |
| a type given to 1.2.0 dropped silently | `DID NOT RAISE ValueError` |
| `card_type` sent to every version | 1.2.0 refuses a variable its template never uses |
| the harness types a version that reads none | 8 failed: the 1.2.0 runs stop |
| a run cut for an unconfirmed type | `assert 0 == 2` |
| `--as-recorded` ignoring the report's sample | **survived at first**; the test now checks the replay's printed name and its detail folder, and catches it |
| no sample in the name | 5 failed |
| sample 0 accepted | `assert 0 == 2` |
| the comparison keeping two reports of one name | `assert 0 == 2` |
| the runner dropping the card's type | the 1.4.0 replay stops, `assert 2 == 0` |
| kritik rendering a block | the lock's digest, and kritik's render no longer 1.2.0's |

**One regression, fixed:** t16's `test_card_select_candidates.py` built its prompt at the registry's
latest card.select, which is now 1.4.0, and 1.4.0 needs `card_type`. Its helper now names the version
it renders. No production code asks for card.select's latest version (`git grep`).

## Checks before the report

The rows down to the build's ruff and pyright are the build's, at `85a9e4f`, after the last code
change. The rows after them are the earlier rounds', when only this report and the spec had changed.

| Check | Result |
|---|---|
| The build, at `85a9e4f`: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `849 of 849 test files (100.0%)` chosen: the root `conftest.py` imports `settings.py`, which names `card_selection.py`. Through an import, not shared test ground, so the script ran them: `11 workers [25808 items]`. **The 600-second bound stopped it at 97%** (`hard_stop: stopped the run at its 600-second limit`, exit 124), with 25,270 passed, no failure and no error printed, while other work on the Mac held the load average at 25 to 34. Under agreement 10 the rest goes to the pull request's `ci`; about 540 tests, which ones not known, had not reported. |
| The build's own tests: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_card_type_guidance.py tests/evals/card_spans/test_card_type_guidance_samples.py -q` | `39 passed` |
| The areas it changes: `tests/evals/card_spans`, the card-selection, candidate and model-integration tests, bounded at 115 s | `1135 passed, 5 failed`: the 5 were t16's `test_card_select_candidates.py`, whose helper rendered the latest card.select (now 1.4.0). With its helper naming its version: `9 passed` in that file. |
| The plan node's command | `279 passed in 21.43s` |
| `uv run --frozen ruff format --check .`; `uv run --frozen ruff check .` | `2362 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` (the whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports`; `scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run --frozen python scripts/lock_prompts.py --check` | exit 0 |
| `scripts/check_command_blocks.py --base origin/dev`; `scripts/check_links.py`; `uv run scripts/validate_specs.py` | `OK: no '#' comments in 782 shell code blocks in 299 Markdown files`; `OK: 4248 relative links and anchors in 767 Markdown files`; `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| After the kritik fetch, at `8f7749a`: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, run to the end | `49 of 847 test files (5.8%) chosen in 23.3 s from 2 changed files`; `2382 passed in 89.74s`; `Affected set: 49 test files, pytest exited 0 after 91 s.`; `Slow tests: none of the selected files holds one this run takes.` Doc checks: `OK: no '#' comments in 779 shell code blocks in 298 Markdown files`; `OK: 4238 relative links and anchors in 766 Markdown files`; `OK: 727 files, 41 epics, 664 tasks, 22 releases`. |
| The kritik snapshot checks: two read-only scratch scripts outside the repository (`label_golden_card._align` on each stored snapshot; a 6-word-run count where it refused), each bounded by `scripts/hard_stop.py 115` | Counts only, in [What the fetch found](#what-the-fetch-found-2-cards-short-of-5-stopped-for-the-pm-q10-a). The dev store's database was opened read-only, and its size and time were unchanged before and after. |
| The PM's second round, at `0169500`: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, run to the end | `49 of 847 test files (5.8%) chosen in 23.9 s from 2 changed files`; `2382 passed in 93.25s`; `Affected set: 49 test files, pytest exited 0 after 95 s.`; `Slow tests: none of the selected files holds one this run takes.` |
| The PM's second round: `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py`, `uv run scripts/validate_specs.py`; the Q9 block's link selection run offline on three made-up pages (one link, none, two) | `OK: no '#' comments in 779 shell code blocks in 298 Markdown files (1 session reports changed since origin/dev)`; `OK: 4236 relative links and anchors in 766 Markdown files`; `OK: 727 files, 41 epics, 664 tasks, 22 releases`; the spec's comments parse into no field. The link selection fetched on one link and printed `STOP:` on none and on two. |
| Third draft, at `f43cc5a`: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, run to the end | `49 of 847 test files (5.8%) chosen in 23.7 s from 2 changed files`; `2382 passed in 81.36s`; `Affected set: 49 test files, pytest exited 0 after 83 s.`; `Slow tests: none of the selected files holds one this run takes.` |
| Third draft: `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py`, `uv run scripts/validate_specs.py` | `OK: no '#' comments in 778 shell code blocks in 298 Markdown files (1 session reports changed since origin/dev)`; `OK: 4233 relative links and anchors in 766 Markdown files`; `OK: 727 files, 41 epics, 664 tasks, 22 releases` |
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, at `791932a`, run to the end | `49 of 847 test files (5.8%) chosen in 26.4 s from 2 changed files`; `1 failed, 2381 passed in 153.37s`; `Slow tests: none of the selected files holds one this run takes.` The failure was `tests/scripts/test_parts_collect_only_their_own_files.py::test_a_part_imports_only_its_own_files_and_every_file_the_deal_does_not_name[walked-2]`, a file this branch does not touch. Its inner pytest had printed `[100%] PASSED` for every test, but did not exit within the test's 60-second subprocess timeout (`TimeoutExpired`), while other work on the Mac kept the load at 7 to 15. |
| That test rerun by name: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest '…[walked-2]' -q -n 0` | `1 passed in 12.52s` |
| Its file: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/scripts/test_parts_collect_only_their_own_files.py -q` | `16 passed in 12.04s` |
| `uv run --frozen python scripts/check_command_blocks.py --base origin/dev` | `OK: no '#' comments in 778 shell code blocks in 298 Markdown files (1 session reports changed since origin/dev)` |
| `uv run --frozen python scripts/check_links.py` | `OK: 4232 relative links and anchors in 766 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 727 files, 41 epics, 664 tasks, 22 releases` after the spec edit; the parsed `constraints.packages` starts with the two scripts, and the comments are not in any parsed field |

Before the build, ruff, pyright and lint-imports were not run: no Python file had changed.

**The first round's run,** for the record, at `81dfe2c`: `2382 passed in 235.35s`, 49 test files,
`pytest exited 0 after 243 s`.

## Files changed

* **`prompts/card/select@1.4.0.md`** (new) and **`prompts/prompts.lock.json`** (its entry).
* **`packages/debate_core/src/debate_core/evidence/card_types.py`** (new): `CardType`.
* **`packages/debate_core/src/debate_core/application/card_selection.py`**:
  `CARD_TYPE_FROM_VERSION`, `takes_card_type`, and `select`'s optional type.
* **`scripts/run_card_span_eval.py`**: `--card-types`, `--sample`, the confirmed-type check, the
  sample's name and its record in the report.
* **`scripts/compare_card_span_reports.py`**: the refusal of two reports of one name in an arm.
* **`tests/evals/card_spans/runner.py`, `report.py`, `invented_corpus.py`**: the card's type through the
  runner, `run.sample` only when set, and invented worlds with card types.
* **Tests:** `packages/debate_core/tests/application/test_card_type_guidance.py` (new, 25),
  `tests/evals/card_spans/test_card_type_guidance_samples.py` (new, 14), and t16's
  `test_card_select_candidates.py` (its helper names its version).
* **This report, and the task spec:** the PM's rulings as comments; both scripts in
  `constraints.packages` (Q4 A).

No config, golden fixture, committed report, routing or `config/promoted.yaml` changed. `cut` and
`search --auto-cut` are unchanged. The PM's input files were read where they lie and not copied into
the repository.

## Deviations from the spec

None so far. The scope amendment for `scripts/` was ruled (Q4 A) and is in the spec.

* **Day 1 records above dev's $10 a day, by the coach's override (2026-12-15).** The PM's brief says
  the operator records within dev's $10 a day. Day 1's block, run as written, made no call: both
  recordings stopped at `BudgetExceededError` (per-day, $11.1785 of $10 already spent or held that
  day; the month $21.4606 of its $48.3871 accrued), each `exit=2`. The coach asked to override the
  cost to prove the experiment out. Day 1 runs again with `DEBATE_MODELS__BUDGET_USD_DAILY=18` on each
  recording command only: the supported operator override (`docs/process/branching-and-environments.md`,
  "Model spend"), checked offline to reach the harness's settings (`10.0` without it, `16.0` with a
  test value). $18 is the day's $11.18 plus two recordings at their `--max-cost 3`, with $0.82 to spare;
  `--max-cost 3` per run and the month-to-date allowance still hold. Nothing committed changes.
  **The PM confirmed it on 2026-12-16 as a one-time exception:** Days 2 and 3 run under dev's $10 day,
  shared with v1-e09-t20, by Q3's rule.

## Decisions and assumptions

* **The draft rests on dev-card figures**, the research's section 5 and the coach's answers.
  Held-out rows were printed by the same read, but no sentence rests on them. The exception is the
  kritik paragraph: it was drafted from all 11 linked kritik cards, as the PM asked (C3).
* **1.4.0 is 1.2.0 plus the block, with nothing else changed.**
* **Section 5's markup column is not in the block:** card.markup follows v1-e09-t13.
* **No live fetch by the session.** Whether a source's full text can be had is the operator's fetch.
  The table above is what the cites show.
* **A guided run cuts only for a confirmed type.** A proposed type is the session's guess, and the
  spec forbids cutting for a guessed type. All 30 are confirmed, so this refuses nothing today.
* **`select` refuses a type for a version that cannot read one,** rather than dropping it. A caller
  with a type and the wrong version learns so before any call. The wiring (ac2, on a go) chooses the
  version.
* **`CardService` carries no type yet.** In the experiment, the harness's selector wrapper gives the
  type to the call. Carrying it through `cut` and `search --auto-cut` is ac2's wiring.
* **`run.sample` is written only when set**, as `replay_of` and `prompt_routes` are, so no committed
  report changes and no pinned key set grows.
* **The CQ2 wording is the session's,** from the coach's own words, and locked in 1.4.0. The coach
  approved it as written on 2026-12-15, before any recording.

## Operator follow-ups

### Record the experiment: one pair a day, three days

**Q13 A (the PM, 2026-12-16): the three days record on the synced code,** on three separate days,
none a Wednesday, from Thursday 2026-12-17. Each block is written here after the day before it, one at
a time. They record into a new root, `~/.debate-intelligence/t17-type-guidance-synced/`, so the
first Day 1 in `~/.debate-intelligence/t17-type-guidance/` stays as it is: an uncompared record,
recorded on the markup schema before t13's merge.

**Day 1 on the synced code.** Thursday 2026-12-17 at the earliest. On the day, check what t20 has
recorded or plans to: run the block only while the day's total, t20's included, stays under dev's $10
with this pair's $4.23 added. The block also stops if Day 1 on the synced code is already recorded.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-1 ]; then echo "STOP: Day 1 on the synced code is already recorded"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance-synced; N=1; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; echo "guided sample ${N} record exit=$?"; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; echo "baseline sample ${N} record exit=$?"; fi
```

One block per day, never on a Wednesday. Each records one guidance sample (card.select 1.4.0,
the coach's types) and one baseline sample (1.2.0), all 30 cards each, on dev's routing: card.select
on Sonnet 5.5 at effort high, card.markup on Sonnet 4.6. Each recording is capped at `--max-cost 3`
and goes into its own cassette root under `~/.debate-intelligence/t17-type-guidance-synced/`
(the first Day 1's under `~/.debate-intelligence/t17-type-guidance/`), outside every checkout. Nothing is committed by them.

**Before each block (Q3 A):** dev's $10 day is shared with v1-e09-t20 (the PM's review of
2026-12-16; v1-e09-t13 before it). On a day t20 also records, run the block only while t20's planned
spend plus $4.23 stays under $10. No budget override: Day 1's was a one-time exception.

**What each takes.** About $1.78 a recording, $3.53 a pair. Expect roughly 12 to 30 minutes a
recording, from t16's 8 to 20 minutes for its 20 dev cards. Each block stops before any call on a
Wednesday, with a `DEBATE_` override set, or without a dev Bedrock session.

**What success looks like:** two `... record exit=0` lines, each after a line ending in the run's
cost and figures, such as `...__sample-1: cost $1.7... ; all macro over 30 cards: selection F1 ...`.
`exit=1` means a card quoted text its snapshot does not hold (paste it, with the lines before it).
`exit=2` means it stopped before scoring, and the line above says why. Paste back both figure lines
and both exit lines.

#### The first Day 1, on the markup schema before t13's merge (an uncompared record)

**Day 1 was refused by the day's budget** (2026-12-15: $11.1785 of $10 already spent or held), and
runs again with the coach's override, [under Deviations](#deviations-from-the-spec). The override is
set on each recording command only, so the block's own `DEBATE_` check still passes:

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance; N=1; DEBATE_MODELS__BUDGET_USD_DAILY=18 uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; echo "guided sample ${N} record exit=$?"; DEBATE_MODELS__BUDGET_USD_DAILY=18 uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; echo "baseline sample ${N} record exit=$?"; fi
```

**Day 1 recorded (2026-12-15, with the override).** Both recordings `record exit=0`. The session
replayed each offline into `~/.debate-intelligence/t17-type-guidance/replays`, outside every checkout,
and each printed `this replay reproduces the recording` (exit 0). Nothing is committed from a single
day; the reports are committed after the third.

| Sample 1 | Calls | Repairs | Cost | Selection F1 | Underline recall | Read-text completeness | Refused |
|---|---|---|---|---|---|---|---|
| guidance (1.4.0) | 66 | 6 | $1.5678 | 0.620 | 0.362 | 0.379 | 2 (`ld-009`, `pf-024`) |
| baseline (1.2.0) | 64 | 4 | $1.9852 | 0.556 | 0.271 | 0.306 | 2 (`ld-016`, `pf-026`) |

All macro over the 30 cards, `unsupported_text_rate 0.000` in both. One sample is not the result:
t16's recording of the same 1.2.0 high configuration scored selection F1 0.626 with no card refused,
so this baseline sample sits 0.070 below it, and two refused cards in each arm move a macro figure by
several hundredths. The ruled result is the paired comparison of three samples per arm (Q1 B, Q2 A).
The day's spend with both recordings is about $14.73 ($11.1785 before them, plus $3.5530).

**Day 1, as first written (refused by the day's budget):**

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance; N=1; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; echo "guided sample ${N} record exit=$?"; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; echo "baseline sample ${N} record exit=$?"; fi
```

**Days 2 and 3** are written here one at a time, after the day before them, into the synced root
(Q13 A). The blocks written for the first Day 1's root are withdrawn.

After the third day, the session replays each recording into its committed report (the replay
checks it reproduces the recording). It then runs the paired comparison into docs/data and applies
Q1 B's rule.

### Fetch the ten kritik sources (done 2026-12-15)

Run by the operator on 2026-12-15; the results are under
[What the fetch found](#what-the-fetch-found-2-cards-short-of-5-stopped-for-the-pm-q10-a). Kept for the
record; nothing more to run.

**What it does.** It fetches each linked card's source as the golden importer would record it, card
4's link once for both cards 4 and 5. Each page's snapshot goes into the dev store,
`~/.debate-research/dev`, which is local. Nothing is imported or labelled, and no case or fixture
changes. Outside every checkout it writes one JSON report per card, under
`~/.debate-intelligence/t17-kritik-fetches/`. The block stops before any fetch if a `DEBATE_`
override is set in the shell. It makes no model call, so the Wednesday rule does not apply.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else F=${HOME}/.debate-intelligence/t17-kritik-fetches; mkdir -p ${F}; for P in "01 https://muse.jhu.edu/article/39984" "02 https://www.972mag.com/lavender-ai-israeli-army-gaza/" "03 https://doi.org/10.1057/s42984-025-00105-7" "04 https://eprints.lancs.ac.uk/id/eprint/143765/" "06 https://doi.org/10.1017/S0892679423000291" "07 https://doi.org/10.1017/S0260210508008024" "08 https://www.cambridge.org/core/journals/perspectives-on-politics/article/power-to-kill-life-itself-michel-foucault-biopolitics-and-the-political-challenge-of-human-extinction/7454AF989D55CDD4ECE9F0751C835D2A" "09 https://transversal.at/transversal/0806/butler/en" "10 https://doi.org/10.1177/1354066112474479" "12 https://www.nbcnews.com/tech/tech-news/microsoft-ends-israel-military-units-access-cloud-service-rcna233723"; do N=${P%% *}; L=${P#* }; DEBATE_ENV=dev uv run --frozen debate-research fetch "${L}" --json > ${F}/card-${N}.json; echo "card ${N} exit $?"; done; fi
```

**What success looks like:** ten lines, `card 01 exit …` to `card 12 exit …`. Exit 0 means the page
was retrieved and stored. Exit 3 means it was not accessible, and the report gives the status. Any
mix of the two is a result: paste the ten lines back. A `STOP:` line means nothing was fetched.

The session then reads the ten reports and checks each stored snapshot against its card's text,
offline, as counts only. If fewer than 5 cards hold up, card 11 is not added: the session stops and
tells the PM (Q10 A).

### Fetch the Lancaster accepted manuscript for cards 4 and 5 (Q9 A)

**Not to run in this task.** The ten-source fetch found that robots.txt on eprints.lancs.ac.uk could
not be read, and the fetcher treats that as a refusal. The PDF is on the same host. By Q12 A it
belongs to the kritik follow-up, which may use this block.

**What it does.** It reads card 4's EPrints record page and takes the one PDF link of that record.
It then fetches that link, the way the first block fetches the ten sources. The snapshot goes into
the local dev store, and the JSON report goes to `card-04-05-manuscript.json` beside the others.
Nothing is imported. The block stops before any fetch in two cases:

* a `DEBATE_` override is set in the shell;
* the record page shows no PDF link, or more than one. It then prints what it found.

It makes no model call. Expect under a minute.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; else F=${HOME}/.debate-intelligence/t17-kritik-fetches; mkdir -p ${F}; L=$(curl -sL https://eprints.lancs.ac.uk/id/eprint/143765/ | grep -oE 'https://eprints\.lancs\.ac\.uk/id/eprint/143765/[^"<> ]+\.pdf' | sort -u); if [ "$(echo "${L}" | grep -c .)" != 1 ]; then echo "STOP: expected one PDF link on the record page, found:"; echo "${L}"; else echo "pdf ${L}"; DEBATE_ENV=dev uv run --frozen debate-research fetch "${L}" --json > ${F}/card-04-05-manuscript.json; echo "cards 04 05 exit $?"; fi; fi
```

**What success looks like:** a `pdf https://eprints.lancs.ac.uk/id/eprint/143765/….pdf` line, then
`cards 04 05 exit 0`.

* **Exit 3:** the PDF is not accessible, and the JSON gives the status.
* **A `STOP:` line:** nothing was fetched.

Paste back whatever it prints. If the snapshot holds both cards' text, cards 4 and 5 record that
link as one article (Q9 A).

## Follow-up work

* **`compare_card_span_reports.py` collapses same-named reports in an arm** without a word (line 252).
  This task fixes it, by Q4 A.
  Built in this task.

Four follow-up tasks, written for the next PM batch to file (the PM's third round, and the PM's note
after the sync):

```text
Kritik guidance is tested once five kritik golden cards are in (from v1-e09-t17, Q12 A)
  - The golden labeller names and tolerates small breaks between a card and its article: cards 3
    and 6 of the coach's Foucault 1AC hold 95-96% of their 6-word runs in their stored article, but
    stop matching at 10 and 22 places (likely reference markers). Say where each break is, by
    offset and length only, and accept a card whose breaks are each under a set length.
  - Retry the Lancaster record page and its accepted-manuscript PDF (cards 4 and 5, one article),
    once robots.txt on eprints.lancs.ac.uk can be read; the block is in t17's report.
  - Card 8 is added only on the coach's attestation (its cite carries another cutter's mark).
  - With 3, 6, 8 and 9 that is 4 cards; with 4 and 5, 6. Once 5 are in, as a separate kritik set
    (Q8 A), card.select gets the kritik paragraph waiting in t17's report and kritik is judged as a
    type under t17's go rule. Its reading is in-sample: the paragraph was drafted from these cards.

An untyped cut starts at its paragraph's first word (from v1-e09-t17, Q11 A)
  - CardSelector moves a cut's first passage back to its paragraph's first word (offsets only, never
    text), for every card.select version, so the coach's C5 holds where no type is given.
  - Measured by replaying recorded answers, with no model call: on 1.2.0 at high it moves 1 card of
    30 (ld-003, 15 words).
  - For the PM: the coach's CQ2 answer goes further (end at a paragraph's end; one stretch, so
    paragraphs 1, 3 and 7 are cut as 1 to 7). Whether the move covers that too is the PM's to say;
    on 1.2.0 at high, 24 of 30 cuts already fit it.

COMMITTED_REPORTS_REPRODUCE also compares the markup answer schema (from v1-e09-t17's sync, the PM's
note of 2026-12-16)
  - A model.repair request carries the failed answer's JSON schema, so a change to the markup
    answer's contract (v1-e09-t13: 300 spans, underline and highlight reworded) changes every repair's
    cassette key. Select and markup calls still replay.
  - t16's committed 1.2.0-high baseline no longer replays from dev since t13's merge (stops at its
    first markup repair), while COMMITTED_REPORTS_REPRODUCE pins it True: the check compares prompt
    bodies and the markup revision, not the schema. The other committed reports have not been checked.
  - Make the check compare the schema the report was recorded on, then replay or mark as records the
    reports it finds.

pf-003's golden label starts at its paragraph's first word (from v1-e09-t17, CQ1)
  - The coach's held-out pf-003 card starts 59 words into its paragraph; the coach says that is
    their mistake. Relabel it from the paragraph's start, with the coach.
  - Every committed card span report has a pf-003 row, so the relabel re-scores them: the task says
    how they are replayed or marked as records, as v1-e09-t10 did for the snap.
```

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (as a partial close)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-16. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* The build matches the rulings; nothing is wired, prod routing and `config/promoted.yaml` unchanged.
* The Day 1 daily-budget override ($18, coach-approved) is CONFIRMED as a one-time exception; Days 2
  and 3 run under dev's $10 day, shared with v1-e09-t20, per Q3's rule.
* The affected set stopped at 600 s at 97% with no failure; the rest goes to CI.
* ac1's paired result and ac2 stay open. The Goal stays InProgress.

## After the sync with dev (2026-12-16, appended after the PM's review)

The operator's `scripts/task sync` stopped twice on conflicts with v1-e09-t13's merge (`d6ed0d0`).
The session resolved both and the rebase finished (23 commits on `origin/dev`):

* **`card_selection.py`:** t13's `MARKUP_SHARE_CHECK_FROM_VERSION` and this task's
  `CARD_TYPE_FROM_VERSION` were added at the same place. Both are kept, and both are exported.
* **`scripts/run_card_span_eval.py`:** t13 renamed `_stem_model` to `stem_model`. The sample
  suffix now follows `stem_model`'s stem.

**Checks after the sync:**

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_card_type_guidance.py packages/debate_core/tests/application/test_card_select_candidates.py tests/evals/card_spans -q -p no:cacheprovider` | `325 passed in 7.18s` |
| `uv run --frozen python scripts/lock_prompts.py --check`; `ruff format --check .`; `ruff check .` | exit 0; `2371 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports`; `scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` |
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, after the sync | `853 of 853 test files (100.0%) chosen in 27.8 s from 14 changed files`, through the root conftest's import of `settings.py` as before: `11 workers [25889 items]`. **The 600-second bound stopped it at 98%** (exit 124), with 25,414 passed and no failure or error printed, at a load average of 20 to 42 from other work on the Mac. The rest goes to the pull request's `ci` (agreement 10). |

### Day 1 no longer replays from the synced branch

Day 1's two recordings were replayed again on the synced code, as before, into a folder outside
every checkout. Each stopped at its first markup repair with exit 2 and
`MissingFixtureError: no recorded answer for prompt model.repair@1.0.0`. Before the sync, both
reproduced.

**The cause is t13's change to the markup answer's schema, not this branch.** t13 raised
`MAX_MARKUP_SPANS` from 100 to 300 and reworded `MarkupSpan.style`'s description (highlight is now
"the words read aloud", underline "the argument around and between them"). A `model.repair` request
carries the answer's whole JSON schema as a variable, so every markup repair's cassette key changed.
The markup and select calls themselves still replay. This branch does not change
`selection_contract.py` (`git diff origin/dev HEAD` on it is empty).

**t16's committed baseline is affected the same way.** `--as-recorded` on
`card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json`, from
t16's cassettes and into a scratch folder, stopped at the same error (exit 2). That report is pinned as
reproducing in `COMMITTED_REPORTS_REPRODUCE`, and the pin test still passes: it compares prompt bodies
and the markup revision, not the repair's schema. The other committed reports were not checked.

**What it means for the experiment.**

* **The go rule reads underline F1** (Q1 B), and the schema the markup model sees now describes
  underline and highlight differently. A Day 1 recorded on the old schema and Days 2 and 3 on the new
  one would mix two markups in each arm.
* **Selection is unaffected:** card.select's calls carry no markup schema.
* **Each day's pair shares one schema,** so the arms stay balanced within a day either way.

**Q13 for the PM** is in the relay below. **Ruled A on 2026-12-16:** Day 1 is recorded again on the
synced code, and Days 1 to 3 record on three separate non-Wednesday days from Thursday 2026-12-17, each
day's total with t20's recordings under dev's $10. The first Day 1 stays outside the checkout, in
`~/.debate-intelligence/t17-type-guidance/`, as an uncompared record. Its replays before the sync
reproduced; the comparison does not read it. The new Day 1 block is under
[Record the experiment](#record-the-experiment-one-pair-a-day-three-days).

```text
v1-e09-t17, after the sync with dev (report: "After the sync with dev").

Q13. t13's merge changed the markup answer's schema (300 spans; underline/highlight reworded). A
     model.repair request carries that schema, so Day 1's markup repairs no longer replay from the
     synced branch (both recordings: MissingFixtureError on model.repair, exit 2). Selection calls
     are unaffected. Q1 B's go rule reads underline F1.
  A (recommended): re-record Day 1 on the synced code, so all three days share one schema. The old
     Day 1 stays outside the checkout as a record, uncompared. Cost: one more pair, about $3.55,
     under dev's $10 day shared with v1-e09-t20. Three non-Wednesday days from Thursday 2026-12-17.
  B: keep Day 1. Commit its reports as records that do not reproduce (pinned False), replayed from
     the pre-sync commit; Days 2 and 3 record on the new schema. Selection is comparable across days;
     the underline reading mixes two schemas, balanced across the arms within each day.
  Why A: the go rule's underline clause then reads one markup, and every committed report reproduces
  from the merged checkout, for $3.55.

Also for the PM, not this task's to fix: t16's committed 1.2.0-high baseline
(card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json) no
longer replays from dev since t13's merge, for the same reason, while COMMITTED_REPORTS_REPRODUCE
still pins it True: the pin compares prompt bodies and the markup revision, not the repair's schema.
A follow-up could add the markup schema to what the pin compares, and replay or re-record the
reports it then marks. The other committed reports were not checked.
```

## Resumed 2026-12-17: both arms confirmed on today's schema, and Day 1's block on the synced code

**Session status: COMPLETE.** This session checked that both arms record on
today's answer schemas, and wrote Day 1's block. The operator recorded Day 1 on the synced code on
2026-12-17, and both recordings reproduce offline. The PM then ruled Q14 A: the remaining days need
not be separate, so Day 2 records today with the baseline first, and Day 3 on Friday 2026-12-18 with
the guidance sample first. Day 2 was recorded on 2026-12-17 and reproduces offline. Q16 A then moved
Day 3 to the same day, under the PM's second and last one-time override, a $13 day. Day 3 was
recorded at 11:34 to 11:48 CST. The six samples are committed and pinned, and the paired comparison
is in docs/data. **Q1 B's rule says go** (+0.068 selection F1 over the 30 cards, not resolved). The
gain is the dev cards' (+0.117, resolved); held-out falls −0.029, from one uniqueness card. **ac1
passes** (the PM's ruling Q17 A). After the PM's rulings Q17 to Q19, **ac2 passes**: the card type
reaches card.select from `cut --type`, a kritik `cut --argument` and `search --auto-cut`'s argument
and need, through a dev-only `models.card_select_typed_version` (1.4.0) that prod refuses; untyped cuts
and `daily --auto-cut` are unchanged. The tests were run red first and every guard was shown failing
against a planted break. Every criterion passes, so the Goal is set to **Succeeded**. The affected set
is the whole default selection and is left to the pull request's `ci` (Deviations). Per the PM, this
branch does not merge before Friday's promotion; nothing is pushed.

### The sync

Nothing to sync. `scripts/task resume` created this branch from `origin/dev` at `412eb70`, t23's
merge (#1056). That commit already holds t14 (#1055), e39-t31 (#1054), e08-t32 (#1050), t22 (#1052) and
t20's partial (#1049). After `git fetch origin dev`, `git log HEAD..origin/dev` printed nothing.

### Both arms record on today's answer schemas

Since t23, every run writes `run.repair_schemas`: the SHA-256 of the answer schema each repaired
prompt's `model.repair` calls carried. The committed-reports pin has three states: reproduces; a
record, replayed beside it; and a record that does not replay from this checkout. Checked offline,
with no model call:

* **Dev's routing is unchanged:** card.select on anthropic_api `claude-sonnet-5-5` at effort high;
  card.markup and its repairs on bedrock `anthropic.claude-sonnet-4-6`. The day's two reports will be
  named `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1`
  and the same with `1.2.0`.
* **This checkout's repair schemas** (`checkout_repair_schema`):
  * card.select 1.2.0 and card.select 1.4.0 both carry `d2012ad0…8a2d`, `CardSelection`'s, unchanged
    since v1-e05-t06. 1.4.0 adds a variable, not a schema.
  * card.markup 1.1.0 carries `cb8da636…4007`, `MarkupSuggestion`'s since t13.
* **New tests** (`8fc0386`, in `tests/evals/card_spans/test_card_type_guidance_samples.py`):
  * one asserts the three digests above, written by hand from t23's cassette table;
  * one runs for each arm, over the invented corpus. With the card's selection and markup both
    repaired, a `--sample 1` run's report names both of today's digests, `replay_state` is
    `REPRODUCES`, and `--as-recorded` replays it and says it reproduces.

  `3 passed in 12.14s`.
* **The tests fail on a planted schema change.** `MAX_MARKUP_SPANS` 300 → 301 (t23's own planted
  change), on the committed tree: `3 failed`, each at a digest assertion. The checkout's
  `ec0fc3c4…` is not `cb8da636…` (line 253), and both arms' `run.repair_schemas` differ (line 268).
  The file was restored with `git checkout HEAD --`, and `git status` was clean.

**How the Day 1 to 3 reports will be pinned.** After Day 3, each recording is replayed from its
cassette root into `tests/evals/baselines/card_spans/`, and the six reports are committed. Each goes
into `COMMITTED_REPORTS_REPRODUCE` as `REPRODUCES`, and into `COMMITTED_REPORTS_REPAIR_SCHEMAS` with
the digests its repairs carried: `{}` for a sample with no repair (it then has no key). If either
schema changes on dev before then, the new test fails on the sync. That says the days would mix schemas
again, before anything is committed. A recording writes no report into the checkout: only
`record-report.json` in its detail folder, outside every checkout.

### Day 1's cost, with t20's dev recording

Dev's $10 day is shared with t20's dev recording, which the PM's review of t20 runs after t17's on a
day both record.

| Recording | Expected | Cap |
|---|---|---|
| t17 Day 1, guidance (card.select 1.4.0) | about $1.78 | `--max-cost 3` |
| t17 Day 1, baseline (card.select 1.2.0 at high) | about $1.78 | `--max-cost 3` |
| t20 dev split (cite.choose 1.0.0, Haiku 4.5) | about $0.06 ($0.10 with repairs) | `--max-cost 0.5` |
| **The day** | **about $3.61** | $6.50 at the caps |

The first Day 1's pair cost $3.5530 ($1.5678 and $1.9852), so the plan's $3.53 a pair holds. At
00:17 CST today, `DEBATE_ENV=dev debate-research --json usage` showed $0.00 spent today, $10.00 left
under the daily backstop and $29.83 under the month-to-date allowance. That only read the local usage
log. With no other dev spend, the day ends near $3.61 of $10, and at most $6.50 under the caps.

**The block checks the budget itself.** It reads `debate-research --json usage` and starts the pair
only while today's backstop and the month-to-date allowance both have at least $4.73 left: Q3's
$4.23 for the pair, plus t20's $0.50 cap. Tested against today's figures (`dev budget left before
the pair: 10.00 USD`), a short day (`short 4.50`) and a usage command that prints no JSON (stops).
Any other dev spend before the block, t13's or anyone's, counts against the $4.73.

### Operator: Day 1 on the synced code (Thursday 2026-12-17 or later, not a Wednesday)

Run it from this worktree, before t20's dev block when both record that day. It stops before any call
in any of these cases:

* on a Wednesday;
* with a `DEBATE_` override set in the shell;
* without a dev Bedrock session;
* if Day 1 on the synced code is already recorded;
* if dev has under $4.73 left today or in the month-to-date allowance.

It then records one guidance sample (card.select 1.4.0, the coach's types) and one baseline sample
(card.select 1.2.0), all 30 cards each, into `~/.debate-intelligence/t17-type-guidance-synced/`,
outside every checkout. There is no budget override (Day 1's was a one-time exception). Expect about
$3.55 and roughly 25 to 60 minutes for the two recordings.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-1 ]; then echo "STOP: Day 1 on the synced code is already recorded"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance-synced; N=1; B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | uv run --frozen --project ${W} python -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.73 else "short", f"{m:.2f}")'); if [ "${B%% *}" != ok ]; then echo "STOP: dev has under 4.73 USD left today or in the month-to-date allowance [${B}], the pair's 4.23 plus t20's 0.50 cap"; else echo "dev budget left before the pair: ${B:3} USD"; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; echo "guided sample ${N} record exit=$?"; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; echo "baseline sample ${N} record exit=$?"; fi; fi
```

**What success looks like:** a `dev budget left before the pair: … USD` line, then, for each recording:

* a line ending in its figures, such as
  `…__sample-1: cost $1.7… ; all macro over 30 cards: selection F1 …`;
* one `its repairs carried card.markup's answer schema cb8da636…` line, and one for card.select's
  `d2012ad0…`, for each prompt it repaired (none if it made no repair);
* `guided sample 1 record exit=0`, then `baseline sample 1 record exit=0`.

What the other lines mean:

* `exit=1`: a card quoted text its snapshot does not hold. Paste it, with the lines before it.
* `exit=2`: the run stopped before scoring, and the line above says why. A `per-day` refusal names
  the budget.
* A `STOP:` line: no call was made.

**Paste back:** the budget line, both figure lines, the `its repairs carried` lines and both exit
lines. The session then replays both recordings offline and writes Day 2's block, one day at a time
(Q13 A).

### Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach's approval, and the paired result in docs/data | PASS | The coach approved the guidance text on 2026-12-15. The paired result, overall and per type, is in [`docs/data/card-type-guidance-experiment.md`](../data/card-type-guidance-experiment.md): three samples per arm, all recorded on 2026-12-17 and committed ([Day 3, the six reports and the comparison](#day-3-recorded-the-six-reports-committed-and-the-comparison-go-by-q1-b)). |
| ac2: on a go, the type wired from `--need` and `--argument` with the no-type fallback; otherwise the report says why | NOT RUN | The result is a go by Q1 B. The wiring waits on the PM's rulings Q17 to Q19 (below): the held-out reading, which version a typed cut calls (a dev profile change outside the spec's packages), and how `cut`'s free-text `--argument` and `--need` give a type. Nothing is wired. |
| Node: `uv run pytest packages/debate_core/tests -k "card_type or select"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests -k "card_type or select" -p no:cacheprovider -q` → `287 passed in 41.57s` |

### Checks before the report

All after the last code change (`8fc0386`) and the report's first commit (`c34815f`).

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `42 of 869 test files (4.8%) chosen in 24.7 s from 2 changed files`; `11 workers [2195 items]`; **`1 failed, 2194 passed in 72.67s`**, ran to the end. `Slow tests: none of the selected files holds one this run takes.` |
| The one failure | `tests/scripts/test_task_restart.py::test_an_existing_accepted_report_still_reads_accepted[v1-e09-t17-card-type-guidance-oracle-experiment]`: `assert 'PENDING' == 'ACCEPTED'`. The test reads each report whose first verdict is ACCEPTED by the last-verdict rule. This report's last verdict is now the new, empty review's PENDING, which the resume brief requires. It passes once the PM's verdict is ACCEPTED. `task_helper.report_verdict` on this report reads `PENDING` as committed, and `ACCEPTED` with that one word changed. `scripts/task pr` refuses before then anyway, so the pull request's `ci` sees ACCEPTED. Not changed in code: t14's and e08-t32's reports were in the same state between their sessions and their reviews. |
| `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals/card_spans/test_card_type_guidance_samples.py -q -p no:cacheprovider -k "both_arms or either_arm"` | `3 passed in 12.14s`; with `MAX_MARKUP_SPANS` planted at 301, `3 failed` at the digest assertions |
| The plan node's command | `287 passed in 41.57s` |
| `uv run --frozen ruff format --check .`; `uv run --frozen ruff check .` | `2410 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` (the whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports`; `uv run --frozen python scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` |
| `uv run scripts/validate_specs.py` | `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `scripts/check_command_blocks.py --base origin/dev`; `scripts/docs_index.py --check-descriptions`; `scripts/check_links.py` | OK, no comments in 784 shell code blocks in 305 Markdown files, 1 session report changed since origin/dev; `All 82 indexed documents under docs/ have a description`; `OK: 4315 relative links and anchors in 780 Markdown files` |
| The Day 1 block | `zsh -n` parses it; the block in this report is byte-identical to the one tested; its budget gate was run alone, as above |

**After the sync with dev (2026-12-17, after Q14).** dev had moved to `a074dc0`: v1-e09-t29 (#1058,
the promotion runbook) and v1-e39-t32 (#1057). Neither touches a file of this task, and this task's
spec is unchanged on dev. `scripts/task sync` rebased the 5 commits cleanly, with no push: the branch
is not on origin.

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `42 of 870 test files (4.8%) chosen in 25.0 s from 2 changed files` (`test_card_type_guidance_samples.py` among them); `11 workers [2199 items]`; **`1 failed, 2198 passed in 95.19s`**, ran to the end. The one failure is the same expected one, `test_an_existing_accepted_report_still_reads_accepted[v1-e09-t17-…]`, which reads this report's PENDING review. `Slow tests: none of the selected files holds one this run takes.` |
| `ruff format --check .`; `ruff check .` | `2415 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` | `0 errors, 0 warnings, 0 informations` |
| `lint-imports`; `scripts/validate_specs.py` | `Contracts: 22 kept, 0 broken.`; `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `check_command_blocks.py --base origin/dev`; `check_links.py` | OK, no comments in 800 shell code blocks; `OK: 4356 relative links and anchors in 783 Markdown files` |

### Files changed

* `tests/evals/card_spans/test_card_type_guidance_samples.py`: the two tests above (3 cases).
* This report.

### Deviations

* **The recording days are no longer separate (the PM's ruling Q14 A, 2026-12-17).** Q13 A recorded
  Days 1 to 3 "on three separate non-Wednesday days". Q14 A drops "separate days" and keeps "a pair
  together": both arms of a day's pair are recorded back to back on the same day. Day 2 records on
  2026-12-17, the same day as Day 1, with the baseline first. Day 3 records on Friday 2026-12-18 with
  the guidance sample first, so the arms alternate. No backstop override; the block starts only with
  at least $4.73 left today. A recording refused at the backstop stops with no report, and is recorded
  again on the next non-Wednesday day into a fresh root. t20's dev recording runs after Day 2 today.
  No code, prompt, routing, spec or committed report changed.
* **Day 3 records on 2026-12-17 under a one-time daily backstop of $13 (the PM's ruling Q16 A,
  2026-12-17).** Q14 A had Day 3 on Friday 2026-12-18 under dev's $10 with no override. Q16 A moves it
  to the same day, guidance first, with `DEBATE_MODELS__BUDGET_USD_DAILY=13` set on the two recording
  commands only, never in the shell. The block starts only with at least $6.00 left under the
  override, and still refuses a `DEBATE_` override set in the shell. `--max-cost 3` holds per
  recording. **This is the PM's second and last one-time override; the $10 backstop holds for every
  later recording.** The first was Day 1's $18 of 2026-12-15.

### Day 1 on the synced code, recorded 2026-12-17

The operator ran the Day 1 block above between about 00:20 and 00:45 CST. It printed `dev budget left
before the pair: 10.00 USD`, then both recordings, each `record exit=0`:

| Sample 1 | Calls | Repairs | Cost | Selection F1 | Underline recall | Read-text completeness | Refused |
|---|---|---|---|---|---|---|---|
| guidance (1.4.0) | 63 | 3 | $1.9794 | 0.588 | 0.339 | 0.393 | 2 (`pf-001`, answers; `pf-004`, link) |
| baseline (1.2.0) | 67 | 7 | $1.5859 | 0.561 | 0.318 | 0.380 | 0 |

All macro over the 30 cards (31 cases), `unsupported_text_rate 0.000` in both. One sample per arm is
not the result; the ruled result is the paired comparison of three (Q1 B, Q2 A).

* **Both repaired only card.markup, on today's schema.** Each printed `its repairs carried
  card.markup's answer schema cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007`, and no
  card.select line.
* **The guided arm's two refusals are at card.markup.** Both are `MODEL_OUTPUT_INVALID` after a failed
  repair. A refused card.select repair would have recorded card.select's schema too (t23), and none
  is recorded. card.markup 1.1.0 is the same in both arms. The guided arm's card.select answers are
  what it marks up, though, so the refusals are not separable from the arm. A refused card scores 0 on
  every metric (`tests/evals/card_spans/metrics.py`), so they count against the guided arm's figures.
  The first Day 1, on the old schema, refused two cards in each arm, other cards each time.
* **Both reproduce offline.** Each was replayed from its cassette root into
  `~/.debate-intelligence/t17-type-guidance-synced/replays/`, outside every checkout:
  `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python scripts/run_card_span_eval.py --split all --select-version <1.4.0 or 1.2.0> --sample 1 --cassettes <root>/<guided or baseline>-sample-1/cassettes --detail <root>/detail --reports <root>/replays`.
  Each printed `this replay reproduces the recording`, with exit 0, and the same figures, calls,
  repairs and cost as the recording.
* **t23's pin would list both as reproducing.** On each replayed report, `replay_state` is
  `reproduces`, `run.repair_schemas` is `{"card.markup": "cb8da636…4007"}` and `run.sample` is 1.
  Nothing is committed from a single day; the six reports are committed after Day 3.
* **Spend.** The pair cost $3.5653 by the reports. Afterwards, at 00:45 CST,
  `debate-research --json usage` showed $3.5737 spent today by the usage log's estimate, $6.43 left
  under the daily backstop and $26.25 under the month-to-date allowance. t20's dev block ($0.50 cap)
  fits today.

### Q14: may the remaining days run on the same day as another? (ruled A, 2026-12-17)

The session asked after Day 1, because Day 2's first block refused to run on Day 1's day. The relay's
finding: the separate days came from dev's $10 daily backstop, since three pairs (about $10.6) do not
fit in one day (the original proposal's schedule and Q3 A: "it is the fastest"). The statistical reason,
Q2 A's "pairing by day keeps day-to-day drift out of the difference", needs each baseline sample
recorded beside its guidance sample, not the pairs on different days.

**The PM's ruling, 2026-12-17: Q14 A.** Drop "separate days" from Q13 A; keep "a pair together"
(both arms of a day's pair recorded back to back on the same day). Day 2 runs today, baseline first;
Day 3 runs Friday 2026-12-18, guidance first, so the arms alternate. Day 2's block is rewritten
without the same-day guard and keeps the budget check (start only with at least $4.73 left today).
The change is recorded under Deviations as the PM's ruling. No backstop override. If a call is
refused at the backstop, that recording stops with no report, and it is recorded again on the next
non-Wednesday day into a fresh root. t20's dev recording runs after Day 2 today. The branch is not
merged before Friday's promotion.

The first Day 2 block (written after Day 1, with a same-day guard and the guidance sample first) is
withdrawn. It was never run.

### Operator: Day 2 on the synced code (today, 2026-12-17; baseline first)

Run it from this worktree before t20's dev recording. It records the baseline sample (card.select
1.2.0) first. The guidance sample (1.4.0, the coach's types) runs only if the baseline exits 0, so a
pair is never left half recorded on one day.

It stops before any call in any of these cases:

* on a Wednesday;
* with a `DEBATE_` override set in the shell;
* without a dev Bedrock session;
* if Day 1 on the synced code is not recorded;
* if any of Day 2 is already recorded;
* if dev has under $4.73 left today or in the month-to-date allowance (the pair's $4.23 plus t20's
  $0.50 cap).

At 00:52 CST dev had $6.30 left today ($3.70 spent), so the check passes with $1.57 to spare. Expect about
$3.55 and 25 to 60 minutes. Today would then end near $7.25, and about $7.31 with t20's dev recording.

**How it was tested,** with no AWS or model call:

* It parses under `zsh -n` and holds no `#`.
* A copy with the STS check replaced by `true` and the two recordings by stubs ran the budget check
  against today's usage log (`dev budget left before the pair: 6.30 USD`):
  * with a baseline that exits 2, it printed `baseline sample 2 record exit=2` and `NOT RUN: the
    guidance sample, because the baseline exited 2; paste the lines above`;
  * with a baseline that exits 0, it ran the guidance stub.
* Against a stand-in root, it stopped with `STOP: Day 1 on the synced code is not recorded`, and,
  with `baseline-sample-2` present, `STOP: Day 2 on the synced code is already recorded, in part or
  whole`.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif [ ! -d ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-1 ] || [ ! -d ${HOME}/.debate-intelligence/t17-type-guidance-synced/baseline-sample-1 ]; then echo "STOP: Day 1 on the synced code is not recorded"; elif [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/baseline-sample-2 ] || [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-2 ]; then echo "STOP: Day 2 on the synced code is already recorded, in part or whole"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance-synced; N=2; B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | uv run --frozen --project ${W} python -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.73 else "short", f"{m:.2f}")'); if [ "${B%% *}" != ok ]; then echo "STOP: dev has under 4.73 USD left today or in the month-to-date allowance [${B}], the pair's 4.23 plus t20's 0.50 cap"; else echo "dev budget left before the pair: ${B:3} USD"; uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; E=$?; echo "baseline sample ${N} record exit=${E}"; if [ "${E}" != 0 ]; then echo "NOT RUN: the guidance sample, because the baseline exited ${E}; paste the lines above"; else uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; echo "guided sample ${N} record exit=$?"; fi; fi; fi
```

**What success looks like:**

* `dev budget left before the pair: … USD`;
* the baseline's figures line, any `its repairs carried …` lines, and `baseline sample 2 record exit=0`;
* the same for the guidance sample, ending in `guided sample 2 record exit=0`.

What the other lines mean:

* `exit=1` means a card quoted text its snapshot does not hold.
* `exit=2` means the run stopped before scoring, and the line above says why. A `per-day` refusal is
  the backstop. That recording is then recorded again on the next non-Wednesday day into a fresh root
  (Q14 A), and the session writes that block.
* A `NOT RUN:` line means the baseline did not exit 0, so the guidance sample was not started.
* A `STOP:` line means no call was made.

**Paste back** the budget line, both figures lines, the `its repairs carried` lines and both exit
lines (or the `NOT RUN:` line). The session then replays both and writes Day 3's block, guidance first,
for Friday.

### Day 2 on the synced code, recorded 2026-12-17

The operator ran the Day 2 block above at about 00:55 to 01:14 CST, baseline first. It printed `dev
budget left before the pair: 6.30 USD`, then both recordings, each `record exit=0`:

| Sample 2 | Calls | Repairs | Cost | Selection F1 | Underline recall | Read-text completeness | Refused |
|---|---|---|---|---|---|---|---|
| baseline (1.2.0) | 67 | 7 | $1.5831 | 0.524 | 0.322 | 0.359 | 2 (`ld-009`, answers; `pf-026`, answers) |
| guidance (1.4.0) | 67 | 7 | $1.6348 | 0.697 | 0.372 | 0.438 | 0 |

All macro over the 30 cards (31 cases), `unsupported_text_rate 0.000` in both.

* **Both repaired only card.markup, on today's schema** (`cb8da636…4007`), and no card.select repair
  was recorded. The baseline's two refusals are `MODEL_OUTPUT_INVALID` after a failed card.markup
  repair, as the guidance sample's two were on Day 1. Across the four synced samples, each arm has
  had one sample with two refused cards; every refusal so far is at card.markup.
* **Both reproduce offline.** Each was replayed into `~/.debate-intelligence/t17-type-guidance-synced/replays/`
  with the Day 1 command and `--sample 2`. Each printed `this replay reproduces the recording`, with
  exit 0. On each replayed report, `replay_state` is `reproduces`, `run.repair_schemas` is
  `{"card.markup": "cb8da636…4007"}`, and `run.sample` is 2.
* **Two samples per arm are not the result.** The macro figures so far are 0.588 and 0.697 for
  guidance, and 0.561 and 0.524 for the baseline. They are unpaired sample figures, and the two
  refusal-hit samples sit one in each arm. Q1 B's rule reads the per-card paired difference over three
  samples, each type's mean, and underline F1's interval. None of that is computed before Day 3.
* **Spend.** The pair cost $3.2179 by the reports. Afterwards, at 01:14 CST, `debate-research --json
  usage` showed $6.92 spent today, $3.08 left under the daily backstop and $22.90 under the
  month-to-date allowance. t20's dev recording ($0.50 cap) runs after Day 2 today (Q14 A) and fits.

### Operator: Day 3 on the synced code (Friday 2026-12-18; guidance first)

**Withdrawn by Q16 A (2026-12-17), never run.** Day 3 records today under a one-time override; the block
is under [Operator: Day 3, today](#operator-day-3-on-the-synced-code-today-2026-12-17-guidance-first-one-time-13-day).
The withdrawn block differed only in using dev's $10 day and a $4.73 check.

### Resumed again 2026-12-17, 11:08 CST: synced onto dev; Day 3 is next

The operator resumed the session with the brief for Day 2. **Day 2 was already recorded** (00:55 to
01:14 CST, above), and its block now stops with `STOP: Day 2 on the synced code is already recorded`.
So no Day 2 block was handed out. The next block is Day 3's, for Friday 2026-12-18, under
[Operator: Day 3](#operator-day-3-on-the-synced-code-friday-2026-12-18-guidance-first), unchanged.
`scripts/task resume` did not recreate the worktree: this session's 7 commits and all four recordings
(`~/.debate-intelligence/t17-type-guidance-synced/`) were in place.

**The sync.** dev had moved to `d1424f5`: v1-e09-t20 (#1059) and v1-e40-t53 (#1060). `scripts/task
sync` rebased the 7 commits cleanly, with no push, since the branch is not on origin. This task's spec
is unchanged on dev. The one change that could reach a recording is dev's profile, which now sets
`cite_choose_version = "1.0.0"` for `cut`. The card span harness builds its own `CitationService` with
no cite chooser (`tests/evals/card_spans/runner.py`), and nothing in `tests/evals/card_spans` or
`scripts/run_card_span_eval.py` names cite.choose. So Day 3 records exactly as Days 1 and 2 did.

| Check, after the sync | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `42 of 870 test files (4.8%) chosen in 26.1 s from 2 changed files`; `11 workers [2201 items]`; **`1 failed, 2200 passed in 94.56s`**, ran to the end. The one failure is the expected `test_an_existing_accepted_report_still_reads_accepted[v1-e09-t17-…]`, which reads this report's PENDING review. `Slow tests: none of the selected files holds one this run takes.` |
| `ruff format --check .`; `ruff check .` | `2417 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` | `0 errors, 0 warnings, 0 informations` |
| `lint-imports`; `scripts/validate_specs.py` | `Contracts: 22 kept, 0 broken.`; `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `DEBATE_ENV=dev debate-research --json usage` (the local log only) | $6.92 spent today, $3.08 left: Day 3's block would stop on its budget check today, as Q14 A's Friday schedule needs |

Per the PM, the branch is not merged before Friday's promotion.

### Q16: Day 3 today, under a one-time override (ruled A, 2026-12-17)

The session's relay found that Friday's date for Day 3 came only from the daily backstop. Dev had
$3.08 left today against a pair's $3.55 expected and $6.00 at its caps, with no statistical or cost
reason to wait.

**The PM's ruling, 2026-12-17: Q16 A.** Day 3 today, guidance first, with
`DEBATE_MODELS__BUDGET_USD_DAILY=13` set on the two recording commands only (never in the shell). The
block checks at least $6.00 left under the override, and still refuses a `DEBATE_` override set in the
shell; `--max-cost 3` per recording. It is recorded under Deviations as the PM's second and last
one-time override; the $10 backstop holds for every later recording. Then: the paired comparison, Q1 B's
go/no-go and the docs/data write-up; on a go, ac2's wiring test-first. The whole affected set runs to
the end before the report and after any sync. No merge before Friday's promotion.

**The override, checked offline at 11:32 CST** (local reads only, no model call):

* `debate-research --json usage` gives `daily 10.0`, $3.08 left without the override, and `daily 13.0`,
  $6.08 left with it. The month-to-date allowance has $22.90 left either way.
* The harness's own `load_settings(environment="dev", …)`, as `scripts/run_card_span_eval.py` calls it,
  gives `budget_usd_daily 10.0` without the override and `13.0` with it; `budget_usd_per_run` is 3.0
  either way.
* At $6.08, the block's check passes by $0.08: any other dev spend before it stops the block.

### Operator: Day 3 on the synced code (today, 2026-12-17; guidance first; one-time $13 day)

Run it from this worktree. It records the guidance sample (card.select 1.4.0, the coach's types)
first; the baseline (1.2.0) runs only if the guidance sample exits 0. It stops before any call in any
of these cases:

* on a Wednesday;
* with a `DEBATE_` override set in the shell (the override goes on the recording commands only);
* without a dev Bedrock session;
* if Day 2 on the synced code is not recorded;
* if any of Day 3 is already recorded;
* if dev has under $6.00 left under the one-time $13 day, or in the month-to-date allowance.

Expect about $3.55, a day total near $10.47, and at most $12.92 at the caps. It takes 25 to 60 minutes.

**How it was tested,** with no AWS or model call:

* It parses under `zsh -n` and holds no `#`.
* The override is set three times: on the usage read and on each recording.
* In a copy with the STS check replaced by `true` and each recording by a stub that prints the
  override it sees, run against the real usage log:
  * the budget line read `6.08 USD`;
  * both stubs saw `budget=13`, and afterwards the shell held no `DEBATE_` variable;
  * a guidance stub exiting 2 printed `NOT RUN: the baseline sample, because the guidance sample
    exited 2; paste the lines above`;
  * with the override exported in the shell, it stopped with `STOP: DEBATE_ overrides are set in this
    shell:` and the variable's name.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif [ ! -d ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-2 ] || [ ! -d ${HOME}/.debate-intelligence/t17-type-guidance-synced/baseline-sample-2 ]; then echo "STOP: Day 2 on the synced code is not recorded"; elif [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/guided-sample-3 ] || [ -e ${HOME}/.debate-intelligence/t17-type-guidance-synced/baseline-sample-3 ]; then echo "STOP: Day 3 on the synced code is already recorded, in part or whole"; else W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t17-card-type-guidance-oracle-experiment; R=${HOME}/.debate-intelligence/t17-type-guidance-synced; N=3; B=$(DEBATE_MODELS__BUDGET_USD_DAILY=13 DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | uv run --frozen --project ${W} python -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=6.00 else "short", f"{m:.2f}")'); if [ "${B%% *}" != ok ]; then echo "STOP: dev has under 6.00 USD left under the one-time 13 USD day or in the month-to-date allowance [${B}], the two recordings' 3.00 caps"; else echo "dev budget left before the pair, under the one-time 13 USD day: ${B:3} USD"; DEBATE_MODELS__BUDGET_USD_DAILY=13 uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.4.0 --sample ${N} --cassettes ${R}/guided-sample-${N}/cassettes --detail ${R}/detail; E=$?; echo "guided sample ${N} record exit=${E}"; if [ "${E}" != 0 ]; then echo "NOT RUN: the baseline sample, because the guidance sample exited ${E}; paste the lines above"; else DEBATE_MODELS__BUDGET_USD_DAILY=13 uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --model-mode record --max-cost 3 --split all --select-version 1.2.0 --sample ${N} --cassettes ${R}/baseline-sample-${N}/cassettes --detail ${R}/detail; echo "baseline sample ${N} record exit=$?"; fi; fi; fi
```

**What success looks like:**

* `dev budget left before the pair, under the one-time 13 USD day: … USD`;
* the guidance sample's figures line, any `its repairs carried …` lines, and `guided sample 3 record
  exit=0`;
* the same for the baseline, ending in `baseline sample 3 record exit=0`.

A `per-day` refusal now names the $13 day. It is re-recorded on the next non-Wednesday day into a fresh
root, under the $10 day (Q14 A, Q16 A).

**Paste back** the budget line, both figures lines, the `its repairs carried` lines and both exit lines
(or the `NOT RUN:` or `STOP:` line). The session then:

1. replays the six recordings into the committed reports and pins them;
2. runs the paired comparison into docs/data and applies Q1 B;
3. on a go, builds ac2's wiring test-first.

### Day 3 recorded, the six reports committed, and the comparison: go by Q1 B

**Day 3** ran at 11:34 to 11:48 CST, guidance first, under the one-time $13 day. It printed `dev
budget left before the pair, under the one-time 13 USD day: 6.08 USD`, then both recordings, each
`record exit=0`:

| Sample 3 | Calls | Repairs | Cost | Selection F1 | Underline recall | Read-text completeness | Refused |
|---|---|---|---|---|---|---|---|
| guidance (1.4.0) | 66 | 6 | $1.7910 | 0.624 | 0.353 | 0.407 | 1 (`ld-009`, answers) |
| baseline (1.2.0) | 68 | 8 | $1.7757 | 0.619 | 0.389 | 0.431 | 0 |

Both carried only card.markup's schema since t13 (`cb8da636…4007`), and both replayed offline and
reproduced. The day's usage log afterwards showed $10.49 spent, within the one-time $13, with $19.34
left in the month-to-date allowance. The six recordings cost $10.3499 together.

**The six reports, committed** (`df3eaf1`):

* Each was replayed from its cassette root into `tests/evals/baselines/card_spans/` (`…@high+anthropic.claude-sonnet-4-6__sample-1` to `-3`,
  for 1.4.0 and 1.2.0), with `--detail` on the recording's folder. Each printed `this replay
  reproduces the recording`, exit 0. They hold scores, counts and case IDs only.
* **Pinned as reproducing.** `COMMITTED_REPORTS_REPRODUCE` lists each as `REPRODUCES`, and
  `COMMITTED_REPORTS_REPAIR_SCHEMAS` gives each `{"card.markup": MARKUP_SCHEMA_SINCE_T13}`, by hand. 23
  committed reports now: 10 reproduce, 13 records.
* **Red first:** before the entries, `-k committed_report` gave `1 failed, 47 passed`, at the listing
  test, for the six unlisted files. After them: `60 passed`.
* **Planted:** one guidance sample's `repair_schemas` set to the pre-t13 digest gave `2 failed`: its
  state `DOES_NOT_REPLAY`, not `REPRODUCES`, and the wrong digest. It was restored with `git checkout
  HEAD --`.
* `docs/data/card-span-committed-reports.md` lists the six.

**The comparison** (`scripts/compare_card_span_reports.py`, three reports per arm, with the local
detail). It is written up in [`docs/data/card-type-guidance-experiment.md`](../data/card-type-guidance-experiment.md):

| Q1 B's clause | Measured | Holds |
|---|---|---|
| Mean selection F1 difference over the 30 cards above 0 | +0.068 (−0.015 to +0.145) | yes |
| No type's mean selection F1 worse by more than 0.05 | uniqueness −0.026 (the only one worse); link +0.090, internal-link +0.028, impact +0.165, answers +0.032 | yes |
| Underline F1 not resolved worse | +0.003 (−0.056 to +0.066) | yes |

**Go, by the rule as ruled.** The per-type figures were recomputed from the six reports, as each card's
mean of its samples, and match the script's.

**What the rule does not read, and the PM should:**

* **The gain is in-sample.** The guidance paragraphs were drafted from the 20 dev cards' figures (this
  report's "Decisions and assumptions"). On dev, selection F1 is +0.117 (+0.044 to +0.199), resolved.
  On the 10 held-out cards it is −0.029 (−0.217 to +0.107).
* **One card makes the held-out drop.** `pf-014`, a uniqueness card, falls −0.771. In two of its three
  guidance samples card.select cut an 8,849-character stretch that shares no character with the
  coach's 3,174-character card. The third shares 1,860 characters. Every baseline sample cut the
  coach's card (F1 1.0, 1.0, 0.970). The other nine held-out cards average +0.053, and eight of the ten
  are level or better. It is a case for the coach on the uniqueness paragraph ("start at the first
  coherent part of the article").
* **Answers' underline F1 falls 0.052** (0.430 to 0.378). The rule reads underline over the 30 only.
* **The underline density moves to the coach's:** 0.994 of the coach's against the baseline's 1.200.
* **Refusals:** three in the guidance arm and two in the baseline, each a failed card.markup repair.
  With them left out of each card's mean (a check, not the rule), dev is +0.122 and held-out −0.007.

**Checks after the six reports, the pin and the docs** (12:13 CST):

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `103 of 870 test files (11.8%) chosen in 24.8 s from 17 changed files`; `11 workers [4429 items]`; **`1 failed, 4426 passed, 2 xfailed in 100.62s`**, ran to the end. The one failure is the expected `test_an_existing_accepted_report_still_reads_accepted[v1-e09-t17-…]` (this report's PENDING review). Slow tests: `2 test files, pytest exited 0 after 15 s; passed.` |
| The plan node's command, `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests -k "card_type or select" -p no:cacheprovider -q` | `287 passed in 21.77s` |
| `ruff format --check .`; `ruff check .` | `2424 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` | `0 errors, 0 warnings, 0 informations` |
| `lint-imports`; `scripts/validate_specs.py` | `Contracts: 22 kept, 0 broken.`; `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `docs_index.py --check-descriptions`; `check_links.py`; `check_command_blocks.py --base origin/dev` | `All 84 indexed documents under docs/ have a description`; `OK: 4369 relative links and anchors in 791 Markdown files`; OK, no comments in 804 shell code blocks |

### What the wiring needs decided (Q17 to Q19, for the PM)

Building ac2 test-first turned up three things the spec does not settle. Each changes what is built,
so they go to the PM before the build. The relay below carries them; nothing is wired yet.

* **The held-out reading (Q17).** The rule says go. The out-of-sample split does not show the gain,
  though one card explains it.
* **Which version a typed cut calls, and where that is set (Q18).**
  * Q7 A keeps an untyped cut on today's version. Dev's `models.card_select_version` is 1.2.0; prod
    cuts with the promoted 1.1.0 and refuses that setting. Neither version reads a type, and
    `CardSelector` refuses a type for a version that cannot read one.
  * So a typed cut needs a version of its own. Making it reach card.select in dev means changing
    `config/profiles/dev.toml`, which is not in `constraints.packages`.
  * A typed cut in prod that called 1.4.0 would change what prod cuts without a promotion.
* **How `cut` gives a type (Q19).**
  * `cut --argument` and `cut --need` are free text: `--argument "Conservation DA"`, and `--need` the
    claim itself. Neither is a taxonomy id, so `cut --need` names no type.
  * `search --argument` and `--need` are taxonomy ids:
    * the DA and advantage family's needs are `uniqueness`, `link`, `internal-link`, `impact` and
      `answers`, the five tested types by name;
    * the kritik family's (`k`) are `link`, `impact`, `alternative`, `framework` and `answers`;
    * framework, theory and counterplan needs (`framework-good`, `interpretation`, `standards`,
      `voters`, `solvency`, `net-benefit`, `competition`) are not card types.

### The PM's rulings Q17 to Q19 (2026-12-17)

* **Q17 A.** Go, as Q1 B rules; ac1 passes. The held-out reading (−0.029; `pf-014` −0.771, the other nine
  +0.053) and answers' underline F1 (−0.052) are recorded in docs/data as known limits. The coach
  answered `pf-014`: a uniqueness card's "first coherent part of the article" begins where the first
  claim or warrant the card uses is made, not necessarily at the article's opening. That answer is
  recorded in docs/data. Revising 1.4.0's uniqueness paragraph to it is a follow-up for v1-e09-t19 or
  v1-e09-t25 in the PM's next batch, not this task.
* **Q18 A.** A new `models.card_select_typed_version`. Prod's settings refuse it, and unset sends no
  type. Dev's profile sets 1.4.0. `config/profiles/dev.toml` and `tests/smoke/test_cut_smoke.py` join
  `constraints.packages`.
* **Q19 A.** `search --auto-cut`: a kritik-family argument gives kritik; otherwise a need named for a
  card type gives that type; otherwise none. `cut`: a new `--type`; a kritik-family `--argument` gives
  kritik; free-text `--need` gives none; a `--type` that contradicts a kritik `--argument` exits 2.
  `daily --auto-cut` stays untyped.

Every test red first. Not merged before Friday's promotion; nothing pushed.

### docs/data: the known limits and the coach's answer (Q17 A)

[`docs/data/card-type-guidance-experiment.md`](../data/card-type-guidance-experiment.md) gains a
"Known limits" section with the two readings above, and the coach's answer on `pf-014`. Checked against
the recordings before it was written: guidance samples 1 and 3 cut characters 1,630 to 12,112 of
`pf-014`'s snapshot, near the article's opening; the coach's card and all three baseline cuts start at
character 124,605. The revision is left to t19 or t25, as ruled. Commit `6103c47`.

### ac2: the type reaches card.select from `cut` and `search --auto-cut`

What is built (commit `efe9db1`, then three test commits below):

* **`models.card_select_typed_version`** in `debate_core.application.settings`, refused in prod in
  v1-e09-t16's pattern (named both ways, with `config/promoted.yaml`). Dev's profile sets `"1.4.0"`
  beside `card_select_version = "1.2.0"`, which untyped cuts keep. The container refuses a typed
  version that no prompt file registers, or one that reads no type (`CONFIGURATION_ERROR`, exit 1,
  before any fetch or call).
* **`CardSelector`** takes `typed_select_version`. A cut with a type, when it is set, selects with that
  version and sends the type. Otherwise the select version selects, as before: it is sent the type
  only if it reads one (the eval harness's 1.4.0 arm), and a version that reads none is sent nothing.
  So with no typed version set, a type is sent nowhere. The earlier refusal of a type for a version
  that reads none is replaced by this rule (see Deviations). A typed version that reads no type
  raises `ValueError` when the selector is built.
* **`CutRequest.card_type`**, which CardService passes to `select`; **`BatchNeed.card_type`**, which
  each batch cut's request carries. The `CardSelecting` protocol's `select` takes the type; the eval
  harness's selector, which gives the run's type itself, and the two test fakes follow it.
* **`debate_core.application.card_type_choice`** holds Q19 A's two rules, on the taxonomy:
  `search_card_type` (kritik for an argument of kind `k`, else the need id when it names a card type,
  else None) and `cut_card_type` (kritik for an `--argument` the taxonomy resolves to a kritik by id
  or alias, else `--type`; `CardTypeContradiction` for any other `--type` with a kritik argument).
* **`search --auto-cut`** builds its need with the new `typed_batch_need`. `batch_need`, which daily's
  digest uses, stays untyped. The report and the JSON output are unchanged: the type reaches
  card.select only.
* **`cut --type TYPE`** (uniqueness, link, internal-link, impact, answers or kritik). The handler
  resolves the type before anything is fetched; a contradiction is a `--type` usage error (exit 2).
  The handler is 22 statements of 25.

#### The red run (against a skeleton that accepts everything and changes nothing)

The skeleton had the new names and fields: the setting with no prod refusal and not in dev's profile,
the selector's parameter unused, both rules answering "no type" and refusing nothing, `typed_batch_need`
returning `batch_need`, `--type` accepted and dropped, and the container passing no typed version.

`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 6 -q --tb=line -p no:cacheprovider <the 11 changed test files> -k "card_type or typed or kritik or untyped or no_setting_chooses or type_a_kritik or unknown_type or installed_with_its_options"`
→ **`75 failed, 71 passed, 1 error in 6.01s`**. Every failure was at the behaviour under test:

| Failures | Reason |
|---|---|
| 29 rule cases in `test_card_type_choice.py` | `assert None is <CardType.…>` (14 kritik, 8 needs named for a type, the typed need), the counterplan table, and `DID NOT RAISE CardTypeContradiction` (5) |
| 11 selector cases | 8 met the skeleton's old rule refusing a type at 1.1.0 or 1.2.0 (`ValueError: card.select 1.2.0 reads no card type`), the rule Q18 A replaces; 3 `DID NOT RAISE ValueError` for a typed version that reads none |
| 3 setting cases | `assert None == '1.4.0'` (dev's profile) and `DID NOT RAISE ConfigurationError` (prod, both ways) |
| 2 CardService and 1 batch case | `assert [None] == [<CardType.LINK…>]`, `[None, None] == [None, <CardType.LINK…>]` |
| 1 dev routing pin | `KeyError: 'card_select_typed_version'` (dev's profile names none) |
| 21 `cut` cases | 9 `assert '1.1.0' == '1.4.0'`; 10 contradictions not refused (the cut fetched); 2 typed versions not refused |
| 5 `search --auto-cut` cases | `assert {'1.1.0'} == {'1.4.0'}` |
| 2 smoke checks, and 1 teardown error | dev's profile names no typed version; the contradicted cut went on to fetch, which the network guard refused (the error is that guard's teardown check) |

One correction to that run: the 9 `cut` cases with `--type` failed for a second reason as well. Their
fixture set the typed version before the `seams` fixture cleared every `DEBATE_` variable. The fixture
now depends on `seams`, and those 9 cases, with the smoke check, were shown failing for the type alone
by the planted break `cut-drops-the-type` below.

20 new test functions (41 cases) passed on the skeleton, because they pin what the code already did:
an untyped cut unchanged, no type sent with no typed version set, daily untyped, needs and arguments
that give no type, `cut` keeping the `--type` it is given, an unknown `--type` refused, the setting's
parsing and profiles, the report unchanged. Each is shown failing below against a planted break of
its own rule, but one: `DEBATE_MODELS__CARD_SELECT_TYPED_VERSION` reaching the setting is
pydantic-settings' own plumbing, and every typed `cut` and `search` test sets the version through it.

#### Green

The same command after the implementation: **`146 passed in 5.72s`**. Every changed test file in
full: `757 passed in 22.64s` (the debate_core card, batch, setting and factory files,
`tests/evals/card_spans`, the `cut`, `daily` and `find` command tests and the cut smoke checks), and
`218 passed in 8.30s` (the `search` command, presenter and digest tests).

#### Planted breaks

Each break was one replacement in the committed code. The tests that should catch it ran with
`.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -n 6 -q --tb=line -p no:cacheprovider
<files> -k <selection>`, and the file was restored with `git checkout HEAD -- <file>`. Every catch is
an assertion failure; none is a crash.

| Break | Caught by | Result |
|---|---|---|
| `cut` drops the type (`card_type=None` in its request) | the 9 typed and kritik `cut` cases, and the smoke check | `10 failed`, `assert '1.1.0' == '1.4.0'`, and the smoke check's call list |
| The typed version selects untyped cuts too | the untyped selector case; `cut` with no type; `search` needs with no type (2); `daily` | `5 failed`, e.g. `assert ['1.4.0', '1.4.0'] == ['1.1.0', '1.1.0']` |
| With no typed version set, a typed cut still goes to 1.4.0 | the selector (2), `cut` and `search` cases with no typed version | `4 failed`, `assert '1.4.0' == '1.1.0'` |
| `batch_need` (daily's) is typed | the shared-need rule case; `daily` | `2 failed` |
| Every need gives a type (link by default) | the no-type needs (4), the counterplan table, `search` (2) | `7 failed`, `assert <CardType.LINK: 'link'> is None` |
| Every taxonomy argument is a kritik in `cut` | the non-kritik argument cases (3) | `3 failed`, `assert <CardType.KRITIK: 'kritik'> is None` |
| A request defaults to a type | the request default case | `1 failed` |
| Dev's untyped version moved to 1.4.0 | the setting case | `1 failed`, `assert '1.4.0' == '1.2.0'` |
| The typed version is any string | the setting's version case | `1 failed`, `DID NOT RAISE ConfigurationError` |
| The auto-cut report carries the type | the report key pin | `1 failed`, the key set |
| `cut` drops `--type` for a non-kritik argument | the rule's keep-the-given cases (14 that passed on the skeleton), the typed `cut` cases | `21 failed`, `assert None is <CardType.LINK: 'link'>` |
| `--type` takes any string | the unknown-type case | `1 failed`: the cut went on to fetch instead of exiting 2 |
| The test profile sets a typed version | the profile case | `1 failed`, `assert '1.4.0' is None` |

Two tests were strengthened by their breaks. The report test first compared a typed run with an
untyped one, which a key carrying the type in both would pass; it now pins the report's 21 keys whole
(`5502131`, after `23027b9`). The non-kritik `cut` case first checked a typed cut, so the break
failed it by refusing, not at an assertion; it now checks the untyped cut first (`d563569`).

### Acceptance criteria, after the wiring

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach's approval, and the paired result in docs/data | PASS | The PM's ruling Q17 A ("Go, as Q1 B rules; ac1 PASS"). The paired result, overall and per type, with its known limits and the coach's `pf-014` answer: [`docs/data/card-type-guidance-experiment.md`](../data/card-type-guidance-experiment.md). |
| ac2: on a go, the type reaches card.select from `--need` and `--argument` for `search --auto-cut` and `cut`, with the no-type fallback, by tests shown failing first | PASS | [ac2 above](#ac2-the-type-reaches-cardselect-from-cut-and-search---auto-cut): the red run (`75 failed, 71 passed, 1 error`), green (`146 passed`; the changed files in full `757 passed` and `218 passed`), and 13 planted breaks, each caught at an assertion. |
| Node: `uv run pytest packages/debate_core/tests -k "card_type or select"` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests -k "card_type or select" -p no:cacheprovider -q` → `365 passed in 18.38s` |

### Checks before the report

After the last code change (`d563569`; the commit after it changes a test docstring only).

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py` (listing only) | `872 of 872 test files (100.0%)`: the whole default selection. The root conftest imports `debate_core.application.settings`, which changed. **Not run:** agreement 10 says a session never runs the whole default selection, and that run is the pull request's `ci` (see Deviations). The same 872 come back for this branch with settings.py put back, because settings.py's field descriptions name `debate_core.application.card_selection`, which changed. |
| The files the changes reach directly, and the always-run list: 119 files (every test file that imports a changed module, the card world, the every-page router or the card span harness; every test that reads dev's profile or `ModelSettings`; `tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`, `test_container_factories.py`), `.venv/bin/python scripts/hard_stop.py 600 .venv/bin/python -m pytest -n auto -q -m "not slow and not live" <the 119>` | **`3067 passed in 187.51s`**, ran to the end |
| Their slow tests, by `affected_tests.run_slow_tests` (validate-dev's markers, the four left to it deselected), `hard_stop.py 115` | `12 passed in 9.87s`; `Slow tests: 4 test files, pytest exited 0 after 11 s; passed.` |
| `test_version.py`, `test_config_command.py`, `test_search_presenter_not_configured.py` (configuration shown) | `48 passed in 2.36s` |
| The plan node's command | `365 passed in 18.38s` |
| `uv run --frozen ruff format --check .`; `uv run --frozen ruff check .` | `2427 files already formatted`; `All checks passed!` |
| `.venv/bin/python scripts/hard_stop.py 300 uv run --frozen pyright` (the whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports`; `uv run --frozen python scripts/check_thin_handlers.py` | `Contracts: 22 kept, 0 broken.`; `OK: 79 CLI command and API route handlers within 25 statements` (`cut`: 22) |
| `uv run scripts/validate_specs.py` | `OK: 740 files, 41 epics, 677 tasks, 22 releases` |
| `docs_index.py --check-descriptions`; `check_links.py`; `check_command_blocks.py --base origin/dev` | `All 84 indexed documents under docs/ have a description`; `OK: 4372 relative links and anchors in 791 Markdown files`; OK, no comments in 804 shell code blocks |

`tests/scripts/test_task_restart.py::test_an_existing_accepted_report_still_reads_accepted[v1-e09-t17-…]`
still fails until the PM's verdict below reads ACCEPTED, as in the earlier runs of this session; it is
not among the 119.

### Files changed in the wiring

* `debate_core.application`: `card_type_choice.py` (new), `card_selection.py`, `card_types.py`,
  `card_service.py`, `batch_cut_service.py`, `settings.py`.
* `packages/debate_cli`: `commands/cut.py`, `search_auto_cut.py`, `container.py`.
* `config/profiles/dev.toml`: `card_select_typed_version = "1.4.0"`.
* Tests: `test_card_select_typed_version_setting.py` and `test_card_type_choice.py` (new);
  `test_card_type_guidance.py`, `test_card_service.py`, `test_batch_cut_service.py`, `test_factory.py`
  (the settings field pin); `test_cut_command.py`, `test_search_command.py`, `test_daily_command.py`;
  `tests/evals/card_spans/test_dev_routing.py`, `tests/evals/card_spans/runner.py` (its selector takes
  the protocol's new parameter); `tests/fixtures/card/every_page_router.py` (a `selections` list of
  each card.select prompt); `tests/smoke/test_cut_smoke.py`.
* `docs/data/card-type-guidance-experiment.md`; the spec (the PM's amendment); this report.

### Deviations in the wiring

* **The spec's packages gain `config/profiles/dev.toml` and `tests/smoke/test_cut_smoke.py`** (the PM's
  ruling Q18 A), with the rulings Q18 A and Q19 A written as comments above the list.
* **The selector no longer refuses a type for a version that reads none.** This task's earlier
  session made `CardSelector.select` raise `ValueError` for a type given to a version before 1.4.0.
  Q18 A's "unset sends no type" needs the opposite: with no typed version set (prod), a typed cut
  selects as it always did. The refusal moves to the selector's construction, for a typed version
  that reads no type, and the container refuses such a setting first. The test of the old refusal is
  replaced by the tests of the new rule.
* **The affected set before the report is the whole default selection, so it is left to the pull
  request's `ci`.** The PM asked for the affected set run to the end under 600 seconds. Agreement 10
  makes the whole selection CI's ("A session never runs the whole default selection"), and v1-e09-t16,
  which added a `ModelSettings` field too, left it the same way. In its place the 119 files the
  changes reach directly ran to the end, with their slow tests. A `ModelSettings` field cannot live
  anywhere but settings.py, so any task that adds one will meet this.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* ac1 PASS per Q17 A: go by Q1 B (selection F1 +0.068 [−0.015, +0.145]; no type worse than 0.05;
  underline not worse). The paired result, the known limits and the coach's `pf-014` answer are in
  `docs/data/card-type-guidance-experiment.md`.
* ac2 PASS: red 75 failed / 71 passed / 1 error on the skeleton, green 146 passed, the changed files in
  full 757 + 218 passed, 13 of 13 planted breaks caught. The node passes (365 passed).
* Deviations CONFIRMED: the packages gain `config/profiles/dev.toml` and
  `tests/smoke/test_cut_smoke.py` (Q18 A); the type refusal moves from `select()` to the selector's
  construction and the container (Q18 A's "unset sends no type"); the whole default selection is left
  to the pull request's `ci` (agreement 10), with the 119 directly reached files run to the end (3067
  passed) and their slow tests (12 passed).
* Day 3's one-time $13 override (Q16 A) is recorded; the $10 backstop holds for every later recording.
* Follow-ups are already filed in PM batch 2026-12-17b: the kritik set, the untyped cut's start in
  code, the `pf-003` label, and the `pf-014` uniqueness rule for v1-e09-t19 or v1-e09-t25.
