# Session report: v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed

| | |
|---|---|
| Task | `v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed` — A cutter's mark written as a bare word or initials after a cite's closing bracket is scrubbed from the golden cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed` |
| Session status | IN PROGRESS: PM rulings received 2026-12-17 (Q2 still open); waiting for the coach's case-by-case confirmation (ac1) <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The session stopped at the proposal, as ac1 requires: no code, test or fixture has changed yet.
Every ending below is given by its shape and case ID only. No suspected mark's text is written here
or anywhere else in the repository.

A widened rule, tried in a scratch copy only, strips 13 of the 14 endings and no other committed
golden cite. The 14th, ld-011, is a capitalised word inside the closing bracket. The rule strips it
only if the coach calls it a mark and the PM accepts the wider shape (Q2). Each ending is in exactly
three tracked files: the case's `expected.json`, `team-card.docx` and `expected.docx`. No committed
card-span or cite report changes, and the cassettes v1-e09-t17 records do not change, because no
model request carries the team cite.

**What the coach does next:** fill in the last column of the table under
[The 14 endings](#the-14-endings-for-the-coach-to-confirm). The PM ruled on Q1, Q3 and Q4 on
2026-12-17 ([PM rulings](#pm-rulings-2026-12-17)). Q2 depends on the coach's call on ld-011.

## Proposal for the coach's confirmation (ac1)

### How the endings were measured

All of these were read-only and run in the session. Each printed shapes, lengths, counts, yes/no
answers and file paths, never the text.

* **Shape.** Each cite is `expected.json`'s `full_cite`. Its ending is written with every letter
  replaced by its class and length: `<low7>` is a 7-letter lower-case word, `<CAPS2>` two capitals,
  `<Cap7>` a capitalised 7-letter word, and `9` a digit.
* **Team card against `expected.json`.** The parser's reading of each `team-card.docx` cite
  (`import_golden_card.team_card`) equals `expected.json`'s `full_cite` in all 31 cases.
* **Where the text is.** The last 22 characters of each of the 14 cites were searched for in every
  tracked file, including every part of every `.docx` (raw XML and text without tags). Each was
  found in exactly three files, all in its own case folder: `expected.json`, `team-card.docx`
  (`word/document.xml`) and `expected.docx` (`word/document.xml`). They are not in `case.json`,
  the manifest part of `expected.docx` (`customXml/item1.xml`), `split.json`, `card_types.json`,
  `tests/evals/cites/cite_gold.json`, any report or any other fixture.
* **Is the word elsewhere in the cite, and is it a dictionary word?** Both answered yes/no only. The
  dictionary is `/usr/share/dict/words`, lower-case entries only, so proper nouns do not count. This
  is a session check and is not shipped, because CI has no dictionary.

### The 14 endings, for the coach to confirm

"Rule" names the part of the widened rule (next section) that removes the ending. "Cite then ends"
is the end of the cite after removal. **Coach** is the column the coach fills in: *mark* or *not a
mark*.

| Case | Where the ending sits | Shape of the ending | Rule | Cite then ends | Coach |
|---|---|---|---|---|---|
| ld-003 | directly after the cite's closing `)`, with no space | `//` then `<low11>-<low2>` (a hyphenated lower-case pair; not elsewhere in the cite; the long word is not a dictionary word) | 1: `//` mark (today's rule stops at 5 letters) | `…/)` | |
| ld-006 | after the closing `)` and a space | `<low3>-\|<low3>\|`: two 3-letter lower-case words joined by `-\|` and closed by `\|` | 2: words after a bracket | `…/)` | |
| ld-009 | after `]` and a space; the bracket ends with the link | one `<low5>` word. It is an ordinary dictionary word and is not elsewhere in the cite | 2 | `…]` | |
| ld-011 | **inside** the closing `]`, after the link and a comma | one `<Cap7>` word, not elsewhere in the cite and not a dictionary word | 3, only with Q2 A (a capitalised word inside the bracket) | link, then `]` | |
| pf-004 | after `]` and a space; the bracket ends with an access date `99-99-9999` | one `<low7>` word | 2 | `… 99-99-9999]` | |
| pf-008 | after the link (no bracket), a space and `//` | `//<low7>` | 1 (today's rule stops at 5 letters) | the link | |
| pf-010 | after `]` (access date) and a space | one `<low6>` word | 2 | `… 99-99-9999]` | |
| pf-011 | after `]` (access date) and a space | `<CAPS2> + <low4>`: two capitals, a plus sign, a lower-case word | 2 | `… 9-9-9999]` | |
| pf-021 | **inside** the closing `]`, after the link and a comma | `<low2> + <low2>`: two 2-letter lower-case words joined by a plus sign | 3 | link, then `]` | |
| pf-024 | **inside** the closing `]`, after the link and a space | `//<low2>`, a space and one emoji | 3 (the emoji goes with the mark) | link, then `]` | |
| pf-026 | after `]` (access date) and a space | one `<low7>` word | 2 | `… 99-99-9999]` | |
| pf-027 | after `]` (access date) and a space | one `<low4>` word | 2 | `… 99-99-9999]` | |
| pf-035 | after `]` (the bracket ends with a year) and a space | one `<low6>` word | 2 | `…, 9999]` | |
| policy-015 | after the closing `)` and a space | one `<low3>` word | 2 | `…/)` | |

For ld-009, the dictionary match can mean either reading: an ordinary word typed after the cite, or a
name that is also a word. Only the coach can tell.

### Other committed golden cases the widened rule would touch

**None.** Under the widened rule the other 17 cases keep their cites unchanged (ld-007, ld-013,
ld-015, ld-016, ld-017, pf-001, pf-003, pf-014, pf-022, pf-033, policy-002, policy-003, policy-005,
policy-006, policy-011, policy-014, policy-016), with Q2 A or without it. Their cites end in a link,
`/)`, `/ ]`, a date or year inside the bracket, or a date behind three capitals inside the bracket.
In ld-013, pf-001, pf-014 and pf-022 those three capitals are the same token in all four cases, which
span LD and PF, and they always come before a date. That makes them an access-date label, a cite's
own convention, so the rule keeps them.

### The widened rule

`strip_cutter_mark` keeps everything it removes today (its existing tests stay as they are) and adds
three shapes. In each shape a *mark word* is a lower-case word of up to 15 letters or up to 4
capitals. A capitalised word such as a publication's name is never a mark word, except under Q2 A.

1. **A `//` or `\\` mark of up to three words of up to 15 letters**, which may be hyphenated. It
   must come after a space or a closing bracket or parenthesis, at the cite's end, and may be
   followed by an emoji. Today's `//` rule stops at 5 letters. Requiring a space or a bracket before
   the slashes means a link's own `//` is never read as a mark.
2. **One to three mark words after the cite's closing `]` or `)`**, at the cite's end. They may be
   joined by spaces, `+`, `&`, `|`, `-` or `/`, may be wrapped in `|`, and may be followed by an
   emoji. Today's rule takes only two to four capitals here.
3. **One to three mark words inside the closing `]`**, after a link or a full date (`9-9-99`,
   `9/9/9999`). They may follow a comma, a semicolon, a space or `//`, and may be followed by an
   emoji. Only the mark is removed. The `]` and everything before the mark stay.

**What is never removed:**

* Every word in `NOT_CUTTER_MARKS` (file types, wires, countries, agencies), as today.
* A short list of a cite's own lower-case words: `accessed`, `archived`, `online`, `edited`,
  `modified`, `cont`, `continued`, `emphasis`, `original`, `added`, `omitted`, `brackets`,
  `gendered`, `language`, `translated`, `trans`, `updated`, `pdf`, `html`.
* Any ending that contains a common English function word of three or more letters (`and`, `the`,
  `that`, `this`, `with`, `from`, …). This exclusion was added after the measurement below.

**False positives, measured with the prototype:**

| Corpus | Size | Removed by the widened rule but not by today's |
|---|---|---|
| Committed golden cites outside the 14 | 17 | 0 |
| Cards in every other `.docx` under `tests/fixtures` (synthetic) | 21 cites | 0 |
| Cite-like string literals in `packages/*/tests` and `tests` (a bracket holding a year or a link) | 99 | 1 before the function-word exclusion, 0 after. The one was a synthetic body sentence ending in two lower-case words after `]` |

**The remaining risk:** a real cite whose own text ends in lower-case words after its bracket would
lose them at import. Each import prints how many marks it removed, and the coach attests every card,
so such a loss would be seen at the import that caused it.

### How the change would be made (after the coach's confirmation and the PM's rulings)

Each step is written red first: the new tests are shown failing before the code that passes them.

1. **The rule.**
   * `scripts/import_golden_card.py`: `strip_cutter_mark` keeps its signature. It finds the mark's
     character range through a new helper.
   * `build_excerpt` removes that range across the cite paragraph's runs. Today it can only cut the
     tail of the paragraph, and rule 3 removes text before the `]`.
   * Tests on made-up cites: one per confirmed shape, plus cites whose own endings are kept. The
     kept cases include a capitalised publication after the bracket, a listed word, a function-word
     ending and a link's `//`.
2. **A cite check in `check`.**
   * `import_golden_card.py check` also fails when a case's `expected.json` cite, its
     `team-card.docx` cite or its `expected.docx` cite still ends in a mark under the rule.
   * It prints the case ID and the file, never the text. This is what ac2's "finds no confirmed mark
     left" checks.
   * It fails on the 13 (or 14) cases until they are re-scrubbed, and on their `expected.docx` until
     those are regenerated, so it also checks the regeneration.
3. **The re-scrub.**
   * A new subcommand, `import_golden_card.py scrub-cites`, is a dry run without `--execute`.
   * For each case it removes the mark from `team-card.docx`'s cite paragraph. Only
     `word/document.xml` is rewritten, and every other part stays byte-identical. It also removes
     the mark from `expected.json`'s `full_cite`, with the file's existing formatting kept so its
     diff is one line.
   * It refuses a case unless the re-read team card is still one card with the same body text and
     formatting spans, and its cite equals the scrubbed cite.
   * It prints case IDs and counts.
   * No span, offset, segment, snapshot record, `split.json` or `card_types.json` is touched.
4. **The regeneration.** Each confirmed case's `expected.docx` is regenerated (Q4), then
   `label_golden_card.py --render-expected --check` and `tests/golden/test_docx_goldens.py` are
   run.
5. **Documentation.** The importer's docstring and `tests/fixtures/golden_cards/README.md` describe
   the widened rule.

### Whether committed card-span or cite reports change

**No**, for either kind:

* **Card prompts.** No card prompt reads the cite: `prompts/card` has no cite variable. The card-span
  eval (`scripts/run_card_span_eval.py`) uses `full_cite` only to render its output `.docx`
  (`_cite_text`, `_render`). So no recorded request changes, v1-e09-t17's cassettes stay valid, and
  `docs/data/card-span-*.md` does not move.
* **The cite eval.** It scores against `tests/evals/cites/cite_gold.json`, which was written by hand
  and holds no mark. It never reads `expected.json`'s cite, so `docs/data/cite-accuracy.md` does not
  move.
* **The other golden tests.** `test_docx_goldens.py` replays each `expected.docx` with
  `expected.json`'s cite. A case's two files must therefore change in the same commit as each
  other, which is why step 4 comes before any push.

**Baseline for step 4.** A read-only `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python
scripts/label_golden_card.py --render-expected --check` against the local snapshots gave
`rendered and compared 31, differ 0, not rendered 0` (4.8 s). Nothing upstream of the renderer has
drifted, so regenerating changes only the scrubbed cases' cite paragraph.

## Questions for the PM

Paste-ready for the PM:

```text
v1-e09-t22 questions (session report, "Proposal for the coach's confirmation")

Facts: a widened strip_cutter_mark (prototype, scratch only) strips 13 of the 14 endings and no other
committed golden cite (17 others unchanged); ld-011 (a capitalised word inside the closing bracket,
after the link) needs a wider shape. Each ending is in exactly expected.json, team-card.docx and
expected.docx of its own case. No prompt carries the team cite: no card-span or cite report and no
t17 cassette changes. Baseline: label_golden_card.py --render-expected --check gives 31 compared,
differ 0.

Q1. Test location. The spec lists tests/scripts and runs `uv run pytest tests/scripts -k golden`,
    but the importer's tests are tests/golden/test_import_golden_card.py and
    tests/golden/test_fixture_scrubbed.py; `tests/scripts -k golden` selects 4 unrelated tests
    (test_task_restart.py).
  A (recommended): amend constraints.packages to add tests/golden (its README too) and the node's
     criterion to `uv run pytest tests/golden/test_import_golden_card.py
     tests/golden/test_fixture_scrubbed.py tests/golden/test_docx_goldens.py`.
  B: put the new tests in tests/scripts/test_golden_cutter_marks.py so the criterion as written
     selects them; the importer's tests then live in two places.
  Why A: the tests sit beside the ones they extend, and the criterion then runs the replay check
  that ties expected.docx to expected.json.

Q2. ld-011, if the coach calls it a mark: one capitalised word inside the closing bracket after the
    link and a comma, not elsewhere in the cite.
  A (recommended if it is a mark): rule 3 also takes one capitalised word in that position (inside
     the bracket, after a link or a full date). It touches no other golden cite (0 of 30). Cost: a
     publication or site name typed after the link inside the bracket would be stripped on a later
     import (the import's count and the coach's attestation show it).
  B: the rule stays lower-case/initials only; scrub-cites takes ld-011 as a named one-case
     exception. `check` then cannot see that shape in a later import.
  C: leave ld-011 (if the coach says it is not a mark, this is the answer anyway).

Q3. Marks inside the closing bracket (pf-021, pf-024, and ld-011 under Q2 A). The spec names this
    shape ("initials inside the closing bracket after the URL or the accessed date"); the
    operator's brief says "change only the cite text after the closing bracket".
  A (recommended): remove only the mark and keep the `]` and everything before it; the change is
     still only the cite's trailing mark (the forbidden list's wording).
  B: leave the inside-bracket marks unchanged in this task.
  Why A: the spec asks for it, and B leaves two or three cases public.

Q4. Who regenerates expected.docx. The spec marks it (operator). It runs in about 5 s, against the
    snapshots already on the operator's Mac, and writes only the worktree; the session ran the
    read-only --check this way already.
  A (recommended): the session runs `label_golden_card.py --render-expected` and `--check` itself
     (agreement 2: a step a spec calls operator-run that needs none of the three may be run by the
     session, and said so in Deviations); the coach still reviews every changed expected.docx in
     the pull request.
  B: the operator runs the block in the report's Operator follow-ups.
  Why A: one round trip fewer, same command, same snapshots; the check proves the result either way.

FYI, proceeding unless told otherwise: the new subcommand is `scrub-cites` (dry run without
--execute); `check` gains the cite check ac2 describes; cite_gold.json holds no mark, so nothing
to sync with t20; history is not rewritten (the coach's call).

Reply with: Q1 A/B, Q2 A/B/C, Q3 A/B, Q4 A/B.
```

## PM rulings (2026-12-17)

Quoted from the PM's message:

* **Q1: A.** "Add tests/golden (and its README) to constraints.packages; the node's criterion
  becomes uv run pytest tests/golden/test_import_golden_card.py tests/golden/test_fixture_scrubbed.py
  tests/golden/test_docx_goldens.py. Record it as a deviation." The session wrote this into the
  task spec, with a `# PM ruling` comment above each changed entry, and `validate_specs.py` passes.
* **Q2: open.** The ruling arrived with both choices still in brackets: A if ld-011 is a mark (rule 3
  also takes one capitalised word inside the bracket after a link or a full date), C if it is not
  (leave it). It follows the coach's call on ld-011.
* **Q3: A.** "Remove only the mark; keep the ] and everything before it."
* **Q4: A.** "The session runs label_golden_card.py --render-expected and --check itself, recorded
  under Deviations; the coach reviews every changed expected.docx in the PR."
* **FYI items accepted:** `scrub-cites` (a dry run without `--execute`), the cite check in `check`,
  and no history rewrite.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cutters-mark-after-the-cites-bracket-is-scrubbed` (Cutter mark scrubbed) | IN PROGRESS | Stopped at the proposal; waiting for the coach's confirmation (ac1) and the PM's rulings. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach confirms which of the 14 endings are marks, as shapes and case IDs, before any change | NOT RUN | Waiting for the coach: the table above has the coach's column empty. |
| ac2: `strip_cutter_mark` removes each confirmed shape and keeps a cite's own text (made-up cites, red first); `check` passes and finds no confirmed mark | NOT RUN | Waits on ac1. |
| ac3: confirmed cases re-scrubbed, no span, offset or snapshot changed; `expected.docx` regenerated and reviewed by the coach (operator) | NOT RUN | Waits on ac1 and Q4. |
| Node: Cutter mark scrubbed tests pass (`uv run pytest tests/scripts -k golden`) | NOT RUN | Waits on ac1. As written it selects 4 unrelated tests (Q1). |

## Files changed

* `docs/session-reports/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.md`: this
  proposal.

## Deviations from the spec

* **Test location (PM ruling Q1 A, 2026-12-17).** `constraints.packages` gains `tests/golden`. The
  node's criterion becomes `uv run pytest tests/golden/test_import_golden_card.py
  tests/golden/test_fixture_scrubbed.py tests/golden/test_docx_goldens.py`, in place of
  `uv run pytest tests/scripts -k golden`, which selected 4 unrelated tests.
* **Who regenerates `expected.docx` (PM ruling Q4 A, 2026-12-17).** ac3 marks the regeneration
  (operator). The session runs `label_golden_card.py --render-expected` and `--check` itself, under
  working agreement 2: the run takes about 5 s, reads the snapshots already on the operator's Mac
  and writes only the worktree. The coach still reviews every changed `expected.docx` in the pull
  request.

## Decisions and assumptions

* The prototype rule lives in the session's scratch folder only, so ac1's "before any change" holds:
  this commit changes the report alone.
* Shapes describe a token by its case class and length. They do not say which letters are capital
  beyond that, and they give no letter of a suspected mark.

## Operator follow-ups

None: the PM chose Q4 A, so the session runs these itself. The blocks are kept for reference. They
were needed only under Q4 B, and only after the session has committed the re-scrub. Each step takes a
few seconds.

First, a read-only check. Expect `differ` to equal the number of cases the coach confirmed, each
listed as `expected.docx differs`, and every other case to be unchanged:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed
uv run scripts/label_golden_card.py --render-expected --check
```

Stop if a case the coach did not confirm is listed. Otherwise regenerate, check again, and list what
changed:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed
uv run scripts/label_golden_card.py --snapshots ~/.debate-intelligence/golden-snapshots --render-expected
uv run scripts/label_golden_card.py --render-expected --check
git status --short tests/fixtures/golden_cards
```

**What success looks like:**

* `rendered 31, differ 0, not rendered 0`, then `rendered and compared 31, differ 0, not rendered 0`.
* `git status` lists only `M` lines for the confirmed cases' `expected.docx`.

Paste the output back into the session, which commits the files.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
