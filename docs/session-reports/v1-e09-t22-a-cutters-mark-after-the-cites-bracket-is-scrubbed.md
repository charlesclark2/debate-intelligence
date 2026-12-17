# Session report: v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed

| | |
|---|---|
| Task | `v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed` — A cutter's mark written as a bare word or initials after a cite's closing bracket is scrubbed from the golden cards |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed` |
| Session status | COMPLETE, no change needed: the coach confirmed none of the 14 endings is a mark; Goal Succeeded under the PM's Q5 A ruling (2026-12-17) <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Outcome (2026-12-17): the coach confirmed, case by case, that none of the 14 endings is a
cutter's mark.** Every one is the cite's own text. So no shape is confirmed and the rule stays as it
is, and no fixture is re-scrubbed or regenerated. Q2 resolves to C (ld-011 is left as it is). The
branch changes only this report and the spec (Q1). The amended node command passes, `check` is
clean, and the whole affected set passed. The PM ruled Q5 A the same day: ac2 and ac3 were amended to record
that no case was confirmed and nothing changes. All three criteria pass, and the Goal is
`Succeeded`.

What follows is the proposal as the coach reviewed it. The session stopped there, as ac1 requires,
before any code, test or fixture changed.
Every ending below is given by its shape and case ID only. No suspected mark's text is written here
or anywhere else in the repository.

A widened rule, tried in a scratch copy only, strips 13 of the 14 endings and no other committed
golden cite. The 14th, ld-011, is a capitalised word inside the closing bracket. The rule strips it
only if the coach calls it a mark and the PM accepts the wider shape (Q2). Each ending is in exactly
three tracked files: the case's `expected.json`, `team-card.docx` and `expected.docx`. No committed
card-span or cite report changes, and the cassettes v1-e09-t17 records do not change, because no
model request carries the team cite.

The coach's answers are in the table's last column. The PM ruled on Q1, Q3 and Q4 on 2026-12-17
([PM rulings](#pm-rulings-2026-12-17)).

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
| ld-003 | directly after the cite's closing `)`, with no space | `//` then `<low11>-<low2>` (a hyphenated lower-case pair; not elsewhere in the cite; the long word is not a dictionary word) | 1: `//` mark (today's rule stops at 5 letters) | `…/)` | not a mark |
| ld-006 | after the closing `)` and a space | `<low3>-\|<low3>\|`: two 3-letter lower-case words joined by `-\|` and closed by `\|` | 2: words after a bracket | `…/)` | not a mark |
| ld-009 | after `]` and a space; the bracket ends with the link | one `<low5>` word. It is an ordinary dictionary word and is not elsewhere in the cite | 2 | `…]` | not a mark |
| ld-011 | **inside** the closing `]`, after the link and a comma | one `<Cap7>` word, not elsewhere in the cite and not a dictionary word | 3, only with Q2 A (a capitalised word inside the bracket) | link, then `]` | not a mark |
| pf-004 | after `]` and a space; the bracket ends with an access date `99-99-9999` | one `<low7>` word | 2 | `… 99-99-9999]` | not a mark |
| pf-008 | after the link (no bracket), a space and `//` | `//<low7>` | 1 (today's rule stops at 5 letters) | the link | not a mark |
| pf-010 | after `]` (access date) and a space | one `<low6>` word | 2 | `… 99-99-9999]` | not a mark |
| pf-011 | after `]` (access date) and a space | `<CAPS2> + <low4>`: two capitals, a plus sign, a lower-case word | 2 | `… 9-9-9999]` | not a mark |
| pf-021 | **inside** the closing `]`, after the link and a comma | `<low2> + <low2>`: two 2-letter lower-case words joined by a plus sign | 3 | link, then `]` | not a mark |
| pf-024 | **inside** the closing `]`, after the link and a space | `//<low2>`, a space and one emoji | 3 (the emoji goes with the mark) | link, then `]` | not a mark |
| pf-026 | after `]` (access date) and a space | one `<low7>` word | 2 | `… 99-99-9999]` | not a mark |
| pf-027 | after `]` (access date) and a space | one `<low4>` word | 2 | `… 99-99-9999]` | not a mark |
| pf-035 | after `]` (the bracket ends with a year) and a space | one `<low6>` word | 2 | `…, 9999]` | not a mark |
| policy-015 | after the closing `)` and a space | one `<low3>` word | 2 | `…/)` | not a mark |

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
* **Q2: C.** The ruling arrived with both choices in brackets, to follow the coach's call on
  ld-011. The coach called ld-011 not a mark, so C applies: leave it.
* **Q3: A.** "Remove only the mark; keep the ] and everything before it."
* **Q4: A.** "The session runs label_golden_card.py --render-expected and --check itself, recorded
  under Deviations; the coach reviews every changed expected.docx in the PR."
* **FYI items accepted:** `scrub-cites` (a dry run without `--execute`), the cite check in `check`,
  and no history rewrite.
* **Q5: A** (the ruling after the coach's confirmation, also 2026-12-17). "Amend ac2 and ac3 to say
  the coach confirmed no case as a mark (2026-12-17) and nothing changes; set the Goal Succeeded.
  The PR carries the report and the spec amendment only. Q2 resolves to C." The session amended both
  criteria in the spec, with a `# PM ruling` comment above them, and set the Goal `Succeeded`.

## The coach's confirmation (ac1, 2026-12-17)

The coach is also the operator. They read the 14 endings in their own terminal, from a read-only
command that printed the last 45 characters of each cite and wrote nothing. They replied by case ID
only:

* **Marks:** none.
* **Not marks:** ld-003, ld-006, ld-009, ld-011, pf-004, pf-008, pf-010, pf-011, pf-021, pf-024,
  pf-026, pf-027, pf-035, policy-015. The coach wrote pf-004 as "pf-0004", and the session reads it
  as pf-004, the only case with that number.

**What follows:**

* **No shape is confirmed.** `strip_cutter_mark` is not widened. Each part of the proposed rule
  would strip only endings the coach has now called cite text.
* **No fixture changes.** No case is re-scrubbed, no `expected.json`, `team-card.docx` or
  `expected.docx` changes, and so nothing is regenerated.
* **No report or recording moves.** No card-span or cite report changes, and no recording changes.
* **Nothing to sync.** `cite_gold.json` holds no mark and needs nothing.
* **Not built.** The `scrub-cites` subcommand and the cite check in `check` were accepted as FYI for
  the re-scrub. With nothing to re-scrub, they are not built. With today's rule, a cite check would
  pass on every case and could only fail on a hand edit.

## Question for the PM after the coach's confirmation

Paste-ready for the PM:

```text
v1-e09-t22, after the coach's confirmation (2026-12-17)

The coach confirmed, case by case, that none of the 14 endings is a cutter's mark (all are the
cites' own text). So no shape is confirmed: strip_cutter_mark is unchanged and no fixture is
re-scrubbed or regenerated. The branch holds only the session report and the Q1 spec amendment.
Q2 resolves to C. The amended node command passes (168 passed), import_golden_card.py check is
clean, and the affected set passed (49 files, 2389 passed, 125 s).

Q5. How the task closes. ac1 passes; ac2 ("removes each confirmed shape ... check finds no confirmed
    mark left") and ac3 ("the confirmed cases ... re-scrubbed ... expected.docx regenerated") have
    no confirmed case to act on.
  A (recommended): amend ac2 and ac3 to say none was confirmed and nothing changes; the session sets
     the Goal Succeeded and the PR carries the report and the spec amendment only.
  B: Cancelled, with the coach's confirmation as the reason (the report still merges).
  C: as A, plus tests on made-up cites that pin the 14 shapes as kept, so a later widening of the
     rule (the one t20's Q1 suggested) cannot strip them; red first against the prototype rule.
  Why A: the P1 concern is closed by the coach's own reading, and the report records it; C guards a
  rule nobody is changing.

Reply with: Q5 A/B/C.
```

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cutters-mark-after-the-cites-bracket-is-scrubbed` (Cutter mark scrubbed) | DONE, no change | The coach confirmed no ending is a mark, so the rule is unchanged and nothing is re-scrubbed. The node's amended criterion passes. The Goal is set `Succeeded` under Q5 A. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach confirms which of the 14 endings are marks, as shapes and case IDs, before any change | PASS | The coach's reply of 2026-12-17, by case ID: no marks, all 14 not marks ([the coach's confirmation](#the-coachs-confirmation-ac1-2026-12-17)). It came before any code or fixture change; the branch's only commits before it are the report and the spec. |
| ac2, as amended by Q5 A: the coach confirmed no case as a mark (2026-12-17), so `strip_cutter_mark` is unchanged; `import_golden_card.py check` passes on every golden case | PASS | `scripts/import_golden_card.py` is unchanged on the branch (`git diff --stat origin/dev...HEAD` lists the report and the spec only). `.venv/bin/python scripts/import_golden_card.py check` → `docx checked: 62, other files checked: 64`, `denylist: off`, `clean`. As first written, the criterion asked for a rule change tested red first; no shape was confirmed, so there was none to make. |
| ac3, as amended by Q5 A: the coach confirmed no case as a mark (2026-12-17), so no golden fixture changes | PASS | `git diff --stat origin/dev...HEAD -- tests/fixtures` prints nothing. No `expected.json`, `team-card.docx` or `expected.docx` was re-scrubbed or regenerated, and no span, offset or snapshot changed. |
| Node: Cutter mark scrubbed tests pass (amended by Q1 A: `uv run pytest tests/golden/test_import_golden_card.py tests/golden/test_fixture_scrubbed.py tests/golden/test_docx_goldens.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q` over the three files → `168 passed in 43.59s`. |

**Checks before the report:**

* **Affected set:** `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py
  --run --slow` → `2389 passed in 121.59s`, then "Affected set: 49 test files, pytest exited 0 after
  125 s" and "Slow tests: none of the selected files holds one this run takes". It ran to the end
  (2 min 31 s wall clock, at a load average near 6).
* **`uv run ruff format --check .`** → `2400 files already formatted`.
* **`uv run ruff check .`** → `All checks passed!`.
* **`uv run lint-imports`** → `Contracts: 22 kept, 0 broken.`
* **`uv run scripts/validate_specs.py`** → `OK: 739 files, 41 epics, 676 tasks, 22 releases`.
* **`uv run scripts/check_command_blocks.py --base origin/dev`** → OK.
* **Pyright:** not run, because no Python file changed.

**Dev:** it has moved only by the bot's refresh of `ROADMAP.md` and `docs/README.md` (`fbc677b`), so
the session did not sync.

## Files changed

* `docs/session-reports/v1-e09-t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.md`: this
  report, with the proposal, the PM's rulings and the coach's confirmation.
* `plan_specs/v1/e09-v1-quality-pilot/t22-a-cutters-mark-after-the-cites-bracket-is-scrubbed.yaml`:
  Q1 A (`tests/golden` in `constraints.packages`, and the node's criterion).

## Deviations from the spec

* **Test location (PM ruling Q1 A, 2026-12-17).** `constraints.packages` gains `tests/golden`. The
  node's criterion becomes `uv run pytest tests/golden/test_import_golden_card.py
  tests/golden/test_fixture_scrubbed.py tests/golden/test_docx_goldens.py`, in place of
  `uv run pytest tests/scripts -k golden`, which selected 4 unrelated tests.
* **Who regenerates `expected.docx` (PM ruling Q4 A, 2026-12-17).** This was ruled but never
  applied: with no case confirmed, nothing was regenerated.
* **ac2 and ac3 rewritten (PM ruling Q5 A, 2026-12-17).** As first written, they asked for a widened
  rule tested red first, a re-scrub of the confirmed cases and their `expected.docx` regenerated. They
  now record that the coach confirmed no case as a mark and that nothing changes.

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

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17 (written in by the session at the PM's instruction)

**Notes:** Q5 A. ac2 and ac3 are amended to say the coach confirmed no case as a mark (2026-12-17)
and nothing changes; the Goal is set Succeeded. The PR carries the report and the spec amendment
only. Q2 resolves to C.
