# Session report: v1-e09-t02-docx-golden-tests

| | |
|---|---|
| Task | `v1-e09-t02-docx-golden-tests` — Golden DOCX regression tests |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t02-docx-golden-tests.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t02-docx-golden-tests.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t02-docx-golden-tests` |
| Session status | COMPLETE |

## Summary

The golden corpus's DOCX output is locked by structural regression tests, built to the PM's ruling of
2026-12-02. This report names cases by ID and gives counts and offsets only, never a card's text.

* **The extractor** (`tests/golden/docx_structure.py`) reduces a `.docx` to:
  * paragraphs, each with its style, outline level and text;
  * formatted ranges: `[start, end)` with character style, bold, underline, highlight, size, colour
    and font, each as Word would show it;
  * the part names and the embedded manifest.

  It compares two such structures without ever printing text.
* **CI checks, with no snapshot,** in `tests/golden/test_docx_goldens.py`, for each of the 31 cases:
  * **the replay.** The card recorded in `expected.docx` is rendered again by today's renderer and
    compared structurally.
  * **the consistency check.** That recorded card must agree with `expected.json` and `case.json`
    in offsets, digests and ids.
* **The local check is structural too.** `scripts/label_golden_card.py --render-expected --check`
  still renders from the snapshots, but now compares structure instead of bytes, through the same
  extractor and diff.
* **`--update-goldens`** rewrites `expected.docx` only, by replay, and is a usage error when `CI` is
  set.

**For the PM to look at first:**
* the consistency check found that in 4 cases the team's tag ends with a space, which the domain's
  tag type strips (Decisions);
* the affected set did not fit in one 115-second run, and was run as two runs plus its slow tier
  (Before the report).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `structure-extractor` | Done | `tests/golden/docx_structure.py`. Its tests are in `test_docx_structure.py`, on invented packages written by hand. |
| `golden-comparison` | Done | `tests/golden/test_docx_goldens.py`: replay and consistency for each case, the ac2 test, and planted problems. Helper module: `tests/golden/golden_replay.py`. |
| `update-flow` | Done | `tests/golden/conftest.py` (`--update-goldens`, plus a hidden `--golden-fixtures` that the update flow's own tests point at a copy), and `tests/golden/README.md`. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: all golden cases pass structural comparison, covering tag, cite and evidence styles, underline and highlight ranges, and the manifest part | PASS | **CI path:** `uv run pytest tests/golden/test_docx_goldens.py` → `84 passed in 3.47s`. That is 31 replays and 31 consistency checks, plus `test_the_corpus_reaches_tag_cite_and_evidence_styles_underline_highlight_and_the_manifest`, which holds every case to the layout's rules: tag Heading4 at outline level 3, banner in the banner colour, cite opening in `Style13ptBold`, evidence at the base and condensed sizes with underlined ranges, every highlight cyan and inside the underlining, manifest part present. **Local path:** `uv run scripts/label_golden_card.py --snapshots ~/.debate-intelligence/golden-snapshots --render-expected --check` → `rendered and compared 31, differ 0, not rendered 0` (2.4 s). |
| ac2: shifting one underline span by one character in the renderer fails with a diff naming the case, paragraph index and run range | PASS, both ways (ruling of 2026-12-02) | **CI test:** `test_a_span_shifted_by_one_character_in_the_renderer_fails_naming_case_paragraph_and_run_range` wraps `lay_out_evidence` and replays `ld-003`, and passes. **Planted mutant in `docx_renderer.py`** (the first underline span of every card shifted by one character; applied, run, reverted, never committed): the CI path failed on **31 of 31** cases (`31 failed, 53 deselected in 0.84s`), and the local `--check` reported `rendered and compared 31, differ 31, not rendered 0`, exit 1. Sample lines, identical on both paths: `ld-003: paragraph 3, run 0 [0, 24): range expected [0, 24), got [0, 25)` and `policy-016: paragraph 3, run 0 [0, 23): range expected [0, 23), got [0, 1)`. |
| ac3: `uv run pytest tests/golden --update-goldens` rewrites expected files locally and refuses when `CI=true` | PASS | **With `CI` unset:** `env -u CI uv run pytest tests/golden --update-goldens` → `no expected.docx rewritten: every replay matches`, `330 passed in 4.76s`, exit 0, tree clean. **With `CI=true`:** → `ERROR: --update-goldens refuses to run with CI='true': ...`, exit 4 (usage error), tree clean. **A rewrite, on a copy, in a subprocess:** `test_pytest_update_goldens_rewrites_and_prints_each_case_and_its_diff_without_text` → `rewrote ld-003/expected.docx`, a `ld-003: paragraph 3, run N ...` line, no tag or evidence printed, and the result matches the committed render. |
| ac4: the golden suite runs in the default CI job in under 60 seconds | PASS | No `slow` or `live` mark: `pytest tests/golden/test_docx_goldens.py tests/golden/test_docx_structure.py -m "not slow and not live" --collect-only` → `117 tests collected`, every test. **One process:** `117 passed in 3.24s`. **The slowest test** is the update subprocess at 1.16 s. The PR's `test` parts list the runner's figure. |
| Node `structure-extractor`: `uv run pytest tests/golden/test_docx_structure.py` | PASS | `33 passed in 2.12s` |
| Node `golden-comparison`: `uv run pytest tests/golden/test_docx_goldens.py` | PASS | `84 passed in 3.47s` |
| Node `update-flow`: `uv run pytest tests/golden -k update_goldens` | PASS | `15 passed in 3.65s` |

### Red run, then green

* **The new suite, against a do-nothing skeleton.** The skeleton had the real dataclasses and
  conftest wiring, but its `extract` returned an empty structure, `differences` found nothing,
  `replay` returned the committed file, and the consistency check and CI guard refused nothing:
  * `pytest tests/golden/test_docx_structure.py tests/golden/test_docx_goldens.py` →
    **47 failed, 70 passed in 3.64s**, every failure an assertion;
  * the 70 passes were the 62 per-case replay and consistency tests, which a skeleton that finds
    nothing passes vacuously (the mutants below show they bite), the 5 allowed-`CI` values, and 3
    tests an empty skeleton satisfies: no difference between equal documents, no manifest read as
    `None`, and dataclass equality.

  Then the real modules: **117 passed.**
* **The label script's two new tests** (structure, not bytes; where a render differs, without
  text), against the byte comparison: **2 failed, 2 passed**, both on assertions (`assert 1 == 0`
  after a repack, and no paragraph line). Then green; `tests/golden` in all: 330 passed.
* **The first green run found 4 cases** (`ld-017`, `pf-004`, `pf-021`, `policy-005`) whose
  recorded tag is not `expected.json`'s (Decisions).

### Planted breaks

Each mutant was applied to the committed file, run at `-n 0` against the tests that cover it, and
restored with `git checkout HEAD --`. The tree was clean after the set. All failures below are
assertion failures; none is a crash. The spans mutant was rechecked with `--tb=short` and fails at
`assert len(problems) == 1`.

| Planted break (PM's list in bold) | Result |
|---|---|
| **The extractor drops a run property:** highlight | CAUGHT, 6 failed: the highlight property test, the stale-render tests and the corpus-rule test. **The 31 replays all passed**, which is the masking the ruling foresaw: the extractor's own tests are what catch it. |
| The extractor drops size | CAUGHT, 19 failed |
| The extractor ignores the character style chain | CAUGHT, 4 failed (the character-style-chain property, the text-and-ranges test, the corpus rules) |
| The comparison skips run formats | CAUGHT, 5 failed (the property difference, the stale render, both update tests) |
| **A span shifted by one character in the renderer** | CAUGHT on both paths, 31 of 31 (ac2 above) |
| **A stale render after a relabel:** the consistency check skips spans | CAUGHT, 1 failed: `test_a_relabel_left_unrendered_is_named_by_the_consistency_check` |
| The consistency check skips the envelope | CAUGHT, 1 failed: `test_a_relabel_that_moves_a_segment_is_named_by_the_consistency_check` |
| **A diff that prints paragraph text:** a text difference shows the text | CAUGHT, 5 failed (`a difference printed paragraph or manifest text`, 4 cases, plus the manifest test) |
| A manifest string difference prints the strings | CAUGHT, 5 failed, the same tests |
| **`--update-goldens` writing when `CI=true`:** `ci_refusal` never refuses | CAUGHT, 8 failed: every refused value, the direct writes-nothing test, and the subprocess usage-error test |
| The conftest skips its CI guard (`update_goldens` keeps its own) | CAUGHT, 1 failed: the subprocess exits with an internal error instead of the usage error, and still writes nothing |
| `update_goldens` skips its own guard (the conftest keeps its own) | CAUGHT, 1 failed: `test_update_goldens_writes_nothing_when_ci_is_true` |

That is 12 planted breaks, all caught. No Hypothesis property is involved, so working agreement 8's
database rule has nothing to apply to.

### Before the report

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py --run --slow` (bounded at 115 s) | **Stopped at the bound twice, both times at 95% with no failure.** The selection itself took 22 s, and Spotlight's indexer took load to 30-60 during these runs. The list it chose is 66 of 791 test files. |
| the same 66 files, by `pytest` directly from the saved list, CI's markers (`-m "not slow and not live"`), in two runs | 65 files: **2,839 passed in 99.84s**, exit 0. The partition proof alone, `tests/scripts/test_ci_workflow_test_job.py`: **25 passed in 25.25s**. |
| the slow tier: `scripts/ci_slow_tests.py --test-files <the 66>`, as the PR's `slow-tests` job runs it | exit 0. No slow test to run among them, apart from the 4 left to validate-dev. |
| `tests/golden` | 330 passed |
| `ruff format --check .` / `ruff check .` | 2182 files already formatted / All checks passed |
| `uv run --frozen pyright` (whole project, after the last format) | 0 errors, 0 warnings, 0 informations |
| `lint-imports` / `check_thin_handlers.py` | 20 kept, 0 broken / 74 handlers within 25 statements |
| `check_links.py` / `check_command_blocks.py --base origin/dev` | 3967 links OK / no `#` comments in 747 blocks |
| `uv run scripts/validate_specs.py` (phase Succeeded) | OK: 692 files, 41 epics, 629 tasks, 22 releases |

## Files changed

* **`tests/golden/`** (new):
  * `docx_structure.py`: the extractor and the text-free comparison;
  * `golden_replay.py`: replay, the consistency check, the CI guard and the update;
  * `conftest.py`: `--update-goldens`, the hidden `--golden-fixtures`, and the per-case
    parametrization;
  * `test_docx_structure.py` and `test_docx_goldens.py`;
  * `README.md`: what CI and the operator check, what the corpus never reaches, reading a failure,
    rewriting goldens and the coach's review.
* **`tests/golden/test_label_golden_card.py`:** two tests for the structural `--check`.
* **`scripts/label_golden_card.py`:**
  * `--check` compares structure through `tests/golden/docx_structure.py` and prints the
    differences, never text;
  * `_cite_text` is now the public `cite_text`, so the replay renders the cite exactly as the
    script does;
  * the docstring says what `--check` covers that CI does not.
* **`tests/fixtures/golden_cards/README.md`:** the paragraph on what CI checks and how renders are
  regenerated (Deviation 2).
* **`plan_specs/.../t02-docx-golden-tests.yaml`:** phase Succeeded.

Not changed: the renderer, anything in `debate_core`, and every committed `expected.docx` and
`expected.json`.

## Deviations from the spec

1. **CI does not render from the snapshots; it replays the card that each `expected.docx` records**
   (*ruled 2026-12-02, items 1 to 6*). A render needs the snapshot's text, which CI does not have.
   The manifest embedded in `expected.docx` holds the whole card, and replaying it from all 31
   manifests gave 31 of 31 byte-identical renders (a measurement, not a test). Chain upstream of
   the renderer stays the operator's `--check`. **The PM amends in the next batch:**
   * the description's "Tests render every golden case with the current renderer";
   * ac3: it rewrites by replay, with no snapshot;
   * the update-flow node's "expected.docx/structure JSON" becomes "expected.docx" (ruling (e) A:
     no structure JSON).
2. **`tests/fixtures/golden_cards/README.md` is outside `constraints.packages`.** Its paragraph on
   what CI checks and how renders are regenerated was rewritten, as *allowed by the ruling of
   2026-12-02*. No other file outside `tests/golden` and `scripts` changed.
3. **`tests/golden/golden_replay.py` is not in any node's `outputs`.** It is inside
   `constraints.packages`, and holds what the comparison test and the conftest share.
4. **The session read the local snapshot folder** to measure, for the proposal and for ac2's local
   half. It did so only through `label_golden_card.py --render-expected --check`, which prints
   counts, case IDs and offsets. No test reads it.

## Decisions and assumptions

* **A formatted range is one look, not one XML run.** Adjacent runs that look the same are merged,
  so a split that changes nothing a reader sees is no difference. Moving a boundary by one
  character is a difference.
* **Each property is the value Word would show:** the run's own, then its character style chain,
  then its paragraph style chain, then the document defaults. A change to a style's definition
  therefore shows on every run that uses it.
* **What a failure prints:** at most 20 differences, in reading order, the first being the first
  divergence.
  * Within a paragraph, only the first moved range is listed, because every later one moves with it.
  * A text difference is two lengths and the first differing offset; a manifest string is the same.
  * The structures' `repr` omits their text.
  * The golden tests fail through `pytest.fail` with those lines, never through `==` on structures.
* **The tag is compared as the card holds it.** In `ld-017`, `pf-004`, `pf-021` and `policy-005`,
  the team's tag in `expected.json` ends with one space (two in `pf-021`). The domain's
  `NonEmptyText` strips edge whitespace, so the card holds the tag without it. The check therefore
  compares through `TypeAdapter(NonEmptyText)`, the domain's own rule, not through a `strip()`
  written here. `expected.json` is t01's file and is left as it is.
* **The replay's reason code is the ruled constant `CITATION_UNVERIFIED`.** The test first refuses
  any manifest that is not UNVERIFIED; a planted FAILED verdict is refused.
* **`CI` counts as set for any value except empty, `0`, `false` or `no`,** case and spaces ignored.
  This fails toward refusing.
* **The update writes once, in pytest's controlling process,** in `pytest_configure`, before xdist
  workers run. It rewrites only renders whose structure differs, so a current render keeps its
  bytes. The refusal is checked in two places, the conftest (a usage error) and `update_goldens`
  itself, and each has a planted break of its own.
* **The update flow's end-to-end tests run pytest in a subprocess against a copy**
  (`--golden-fixtures`), so a broken guard writes only to the copy. Each takes about 1 s.
* **A script imports a test helper.** `label_golden_card.py` imports
  `tests.golden.docx_structure`, as `import_golden_card.py` already imports `tests.evals.parser`,
  so the CI path and the local path share one comparison.

## Operator follow-ups

None. The local check and the update flow are documented in `tests/golden/README.md`; neither
needs a run for this task.

## Follow-up work

* **For a later card or renderer task, if wanted:** goldens for what the corpus never reaches (a
  VERIFIED card with no banner, interpolations, headings, the UNVERIFIED section, the `plain`
  profile). `tests/golden/README.md` says that `test_docx_renderer.py` covers them today.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-02

**Notes:**

Accepted. ac1 to ac4 and all three nodes pass, and the Goal is `Succeeded`.

* **Built as ruled.**
  * CI replays the card each `expected.docx` records, with no snapshot. The consistency check ties that
    card to `expected.json` and `case.json`.
  * The local `--check` keeps the snapshot chain, now structural through the same extractor and diff.
  * `--update-goldens` rewrites by replay only, and refuses when `CI` is set.
  * There is no structure JSON. Every failure prints ids, indexes, ranges, properties and lengths,
    never text, which matters because CI logs are public.
* **The evidence is strong.**
  * Red: 47 failed against a do-nothing skeleton. The 62 vacuous passes are named, and the mutants show
    they bite.
  * 12 planted breaks, the PM's five among them, were all caught at assertions.
  * The extractor-drops-highlight mutant passed every replay and was caught by the extractor's own
    tests and the corpus-rule test. That is exactly the masking the ruling foresaw, and the reason
    those tests exist.
  * ac2 was proven both ways, 31 of 31 cases on each path, with identical diff lines.
  * ac4: 117 tests in 3.24 s, far under 60 s.
* **The trailing-space finding is handled right.** Four team tags end in a space. The check compares
  through the domain's own `NonEmptyText` rule rather than a local `strip()`, and t01's files are left
  untouched.
* **The affected set ran in full.** The bounded run stopped at 95% twice under load. The same 66 files
  then ran directly in two runs, 2,839 passed, and the slow tier exited 0. That is complete evidence.
* **Deviations 1 to 4 are accepted.** The PM amends the description, ac3 and the update-flow node in the
  next batch (ruling (e) A). The fixtures README paragraph was allowed by the ruling.
* **Follow-up:** goldens for the paths the corpus never reaches stay with `test_docx_renderer.py` until a
  card or renderer task wants them. Nothing is filed now.

`scripts/task pr`
