# Session report: v1-e09-t20-cite-accuracy-measured-and-quals-written

| | |
|---|---|
| Task | `v1-e09-t20-cite-accuracy-measured-and-quals-written` — Cite accuracy is measured, dates come from htmldate, and quals are written from the author's bio |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t20-cite-accuracy-measured-and-quals-written.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t20-cite-accuracy-measured-and-quals-written.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t20-cite-accuracy-measured-and-quals-written`, synced onto `dev` at `dac524a` (t17's merge) on 2026-12-16 |
| Session status | PARTIAL: built and checked; ac2 waits for the operator's recordings (dev first), which cannot run on a Wednesday. The session recommends a `--partial` close; the Goal stays `InProgress` |

## Summary

Everything the rulings of 2026-12-15 asked a session to do is built, tested red first and checked. What
is left is the operator's two recordings of `cite.choose` 1.0.0, dev first and then held-out, and the
comparison that rules ac2. No model was called.

* **ac1 passes.** The cite metric scores author, date, title, publication and quals against the
  coach-confirmed gold. Its tests failed first against a skeleton (53 failed, 8 passed), then passed
  (61). Today's pipeline scores **0.630** on the 30 golden cards, recorded in
  [`docs/data/cite-accuracy.md`](../data/cite-accuracy.md).
* **The deterministic arm is wired into `cut`:** htmldate, a PDF's metadata, month dates, and the
  harvester fixes. It raises the cite score to **0.672**, paired +0.043 [+0.013, +0.083] on all 30 cards.
  The date field goes from 0.783 to 0.900. It fails ac2's rule only on (d): quals are present on 4
  cards, as before, because quals are the model step's work.
* **The model step `cite.choose` 1.0.0 is built.** It runs on `high_volume`, which is Haiku 4.5 on
  Bedrock. It chooses among the harvested author and date candidates, or reads the author's name in a
  region of the page. It writes quals as a short paraphrase (the coach's C1 B) that every capitalized
  word and number of which must stand in the regions it cites.
  * Every field it changes has the new source `model` (Q5), which the domain refuses to mark verified.
  * Any failure leaves the harvested cite.
  * The prompt is a draft, and it reaches `cut` only through `models.cite_choose_version`, a dev-only
    setting. Every profile leaves it unset, and prod refuses it.
* **Recording costs pennies.** About $0.06 for the 20 dev cards (capped at $0.50) and $0.03 for the 10
  held-out cards (capped at $0.25), out of dev's $10 a day shared with t17. The dev block is
  [below](#the-operators-recording-blocks-dev-first-one-at-a-time). It cannot run today, a Wednesday.
* **The whole affected selection was not run**, because the script refuses it. This task edits
  `packages/debate_core/pyproject.toml`, which it calls shared test ground, and the settings model,
  which reaches the root conftest (864 of 864 files). Under agreement 10 that run is the pull request's
  `ci`. In its place I ran every test file that imports a changed module, plus the architecture and
  spec tests, to the end under the 600-second bound, before and after the sync
  ([Checks](#checks-run-before-this-report)).

**Recommended: a partial close (`scripts/task pr --partial`), 2026-12-16.** The operator ran the dev
recording block today, and it stopped before any call: "STOP: no recording on a Wednesday". The build
is done, tested and checked, and holding it in a worktree until Thursday gains nothing:

* **What merges, and what it changes:**
  * **The deterministic arm is wired into `cut` in every environment**, as Q8 A ruled. A cut's
    cite can now take its date from htmldate, a PDF's `/Title`, `/Author` and month dates, or a URL's
    `/YYYY/MM/`. It names each author of a `;`-joined meta tag, and reads JSON-LD entities as
    characters. Each new value is a heuristic and is never verified. On the golden cards this takes
    the cite score from 0.630 to 0.672, with no field falling.
  * **The `model` source in the domain and the three published schemas.** No build produces it: only
    `models.cite_choose_version` can, and that setting is unset in every profile and refused in prod.
    So no card or manifest carries it yet (Deviation 3).
  * **`cite.choose` 1.0.0 as a draft**, unlocked and unpinned, and the eval's `--choose` step. Prod
    routing and `config/promoted.yaml` are unchanged.
* **What stays open, with the Goal `InProgress`:**
  * ac2: the dev recording, then held-out, then the replay of all 30 cards and `--compare`;
  * turning the setting on in `config/profiles/dev.toml` if the rule passes.

  ac2 is NOT RUN below.
* **How it resumes:** `scripts/task resume` recreates this worktree's path, and the dev block runs
  from it unchanged from Thursday 2026-12-17. The cassettes go to `~/.debate-intelligence/t20-cite-choose`,
  outside every checkout. The resumed session then:
  1. writes the held-out block after reading dev's result;
  2. replays all 30 cards, commits the reports and runs `--compare`;
  3. records the result in docs/data, and sets the dev setting only if ac2's rule passes.

**What to look at first:**

1. [Deviations](#deviations-from-the-spec), especially two:
   * the coach's C1 B changed the design from spans to a checked paraphrase;
   * two published schemas outside the listed packages were regenerated with the new source value.
2. ac2's rule: [the recording blocks](#the-operators-recording-blocks-dev-first-one-at-a-time) and what
   the session does after them.

## The rulings of 2026-12-15, and how each was applied

| Ruling | Applied as |
|---|---|
| C1 B: quals are a short paraphrase a model writes | `CiteChoice.quals` is text of at most 30 words, checked: every word with a capital letter or a digit (a possessive 's aside) must stand in a region the quals cite, and the code refuses the answer otherwise. A field nothing on the page states stays missing (the spec's forbidden "invented with no harvested source"). |
| C2 A: role and institution, about 20 words | the prompt asks for about 20; the check refuses more than 30 |
| C3 A: up to three authors, "; " | at most 3 quals; several authors print as "Name, quals; Name, quals" in author order |
| C4 A: a later role as the page states it | the prompt takes the role as stated; quals are never verified |
| C5: the gold confirmed | `tests/evals/cites/cite_gold.json`, every entry `confirmed`; three readings are noted under Deviations |
| Q1 A: the scrub fix is the PM's own task | the gold copies no cutter mark; the 14 cases' fixtures are untouched |
| Q2 A, Q3 A | the gold file and the metric as proposed |
| Q4 A | htmldate is the last resort on pages, `heuristic`, fast search, original date, no date after the retrieval day. PDFs get `/Title`, `/Author`, their first page's dates and their creation month. |
| Q5 A | `CitationFieldSource.MODEL`: never verified, and a non-empty `raw` that names the prompt version is required. The three published schemas carrying the enum are regenerated, and a build before this one refuses a card or a DOCX manifest that carries `model` ([Deviations](#deviations-from-the-spec)). It stays dev-only, because only the dev-only setting can produce it. |
| Q6 A | a field the model changes becomes `model`, unverified; a choice that agrees changes nothing |
| Q7 A | `task_class: high_volume`, Haiku 4.5 on Bedrock; no routing change |
| Q8 A | the packages added to the spec with the rulings as comments; the deterministic arm wired into `cut`; `cite.choose` behind `models.cite_choose_version`, unset everywhere |
| Q9 A | the harvester fixes test-first, scored as the deterministic arm |
| Q10 A | `tests/evals/cites/comparison.py` applies (a) to (d) on all 30 cards; `--compare` prints held-out beside it |

## What was built

Commit IDs are on this branch after its sync onto `dev` at `dac524a`.

| Commit | What |
|---|---|
| `63bb247` | the rulings in the spec, and the packages Q8 adds |
| `95570c3` | `CitationFieldSource.MODEL`: never verified, raw required; three schemas regenerated |
| `ff644a2` | the gold the coach confirmed, and the metric (`tests/evals/cites/gold.py`, `metrics.py`) |
| `d560d0a` | the eval: runner (the platform's own `CitationService` on each snapshot copy), report, paired comparison with ac2's rule, `scripts/run_cite_eval.py` |
| `ee004b8` | today's score, 0.630, in docs/data (ac1) |
| `3ad159d` | the deterministic arm, wired into `cut`. A `PageMetadataReader` port, with htmldate in `html_extractor` and the PDF's metadata in `pdf_extractor`. A month channel for a URL's `/YYYY/MM/` and a PDF's months. A meta author tag split on ";". JSON-LD entities read as characters. |
| `de86ffa` | the deterministic arm's score, 0.672, in docs/data |
| `8457fd1`, `d8fd165`, `29e6e2b` | `cite.choose` 1.0.0 (draft). `retrieval/cite_regions.py` cuts the regions. `application/cite_choice.py` holds the schema, its checks, and how an answer is applied. `CitationService` gains an optional chooser that falls open. |
| `ec664b8` | `models.cite_choose_version`: dev-only, unset, refused in prod. When it is set, `cut`'s `CitationService` gets a `CiteChooser` on the card guard. |
| `05b2eae` | the eval's model step: `--choose`, replay by default, record with `--max-cost` |
| `29d3d41` | htmldate in debate_core's `extraction` extra and in both extraction import contracts |
| `dc6a9fb` | the model step's design, size and cost in docs/data |
| `795ca4d` | `cite_choose_version` in `test_factory.py`'s pinned list of model settings |
| `2b2ff4c` | the two committed reports re-run at their rebased commits after the sync: every score and source is unchanged, and only the commit stamps change |

## The figures

All 30 golden cards, from [`docs/data/cite-accuracy.md`](../data/cite-accuracy.md):

| Arm | Cite score | Author | Date | Title | Publication | Quals | Quals present | Integrity |
|---|---|---|---|---|---|---|---|---|
| baseline (today) | 0.630 | 0.689 | 0.783 | 0.869 | 0.733 | 0.077 | 4 | 0 |
| deterministic | 0.672 | 0.722 | 0.900 | 0.926 | 0.733 | 0.077 | 4 | 0 |
| + `cite.choose` 1.0.0 | waiting for the recordings | | | | | | | |

The proposal's ceiling estimate, the gold's quals phrases found near the author's name on the page,
was 0.80 for quals. The model step is where that gain would come from.

**ac2's rule on the deterministic arm**, as `--compare` prints it:
* (a) passes: +0.043 [+0.013, +0.083];
* (b) passes: no field falls;
* (c) passes: every integrity count is 0;
* (d) fails: quals present on 4 → 4 cards.

So the rule can tell the deterministic arm from the model step, and the model step's arm must add
quals to pass.

**The model step's size on the golden cards**, measured offline with a scripted stand-in that agrees
with every cite. The score stays at 0.672, as it must.
* every card gets one call;
* 3 to 8 regions a call (median 4);
* prompts of 2,464 to 7,723 characters (mean 4,022);
* 4 cards offer a second author candidate, and 3 offer a third date.

**Cost** at `config/model_pricing.yaml`'s Haiku 4.5 prices ($0.001 in, $0.005 out per 1,000 tokens):
* about 1,500 input and up to 300 output tokens a call: about $0.003, or $0.004 with a repair;
* about $0.06 for dev and $0.03 for held-out;
* in a cut, about $0.004 a card beside card.select and card.markup.

## Tests written red first

Each set was run against a skeleton that refuses nothing or answers nothing, then made green.

| Tests | Red | Green | The red-run passes, explained |
|---|---|---|---|
| domain: the `model` source (`test_citation.py`, `test_enums.py`) | 5 failed, 33 passed | 38 | the 33 are the files' existing tests |
| the metric and the gold (`tests/evals/cites/test_cite_metrics.py`, `test_cite_gold.py`) | 53 failed, 8 passed | 61 | the 8 expect the skeleton's zero or empty answer |
| the eval harness (runner, report, comparison, script) | 28 failed, 62 passed | 90 | the one new pass: an empty report holds no page text |
| the deterministic arm (`test_page_metadata_readers.py`, `test_page_metadata_in_a_cite.py`, `test_month_dates_and_split_authors.py`) | 14 failed, 23 passed | 37 (neighbours 1205 passed) | the pass: a user's text is not read, which a reader-free skeleton also satisfies |
| `cite.choose` (`test_cite_regions.py`, `test_cite_choice.py`, `test_cite_choice_in_a_cite.py`) | 63 failed, 8 passed | 71 | the 8 are cases where doing nothing is the right answer |
| the setting and `cut` (`test_cite_choose_version_setting.py`, three in `test_cut_command.py`) | 9 failed, 9 passed | 86 with the card.select and card.markup setting tests beside them | not itemized at the time |
| the eval's model step (`test_run_cite_eval.py`) | 8 failed, 12 passed | 102 in `tests/evals/cites` | 4 option-refusal cases passed only because argparse refused the options as unknown |

Two tests were added after mutants: the 30-word quals boundary, and a name's region at the boundary
(region 5 of 4). In the `cut` test with the setting on, the recorded calls are `card.select@1.1.0`, `card.markup@1.1.0`,
`model.repair@1.0.0` and `cite.choose@1.0.0`, in that order: the cite is resolved after the markup.
With the setting unset, `cut` makes no `cite.choose` call.

**Mutants on `cite.choose`'s rules: 20 of 20 caught.** Each was planted in the source and run against
the three test files:

| Caught | Mutant |
|---|---|
| ✓ | authors take the offer's source, not `model` |
| ✓ | old credentials kept when the authors change |
| ✓ | no out-of-range author candidate check |
| ✓ | a candidate and names both allowed |
| ✓ | a region out of range allowed for a name (caught as an `IndexError` at the line the guard protects) |
| ✓ | digits allowed in a name |
| ✓ | a surname alone allowed |
| ✓ | no out-of-range date candidate check |
| ✓ | quals allowed for an organization |
| ✓ | an author's quals given twice allowed |
| ✓ | quals regions out of range allowed (caught as an `IndexError`, as above) |
| ✓ | the quals length off by one |
| ✓ | quals checked against every region, not the cited ones |
| ✓ | numbers in quals unchecked |
| ✓ | a date the cite holds counts as changed |
| ✓ | a chosen day is the UTC day, not the stated day |
| ✓ | one author's quals printed like several |
| ✓ | the choice asked of a user's own text |
| ✓ | a region already held is kept again |
| ✓ | the regions' total ignored |

At first two survived:
* **"the opening and closing paragraphs overlap" was an equivalent mutant.** A region already held is
  left out anyway, so I removed the rule (`29e6e2b`).
* **"a name's region off by one" survived because the test sat away from the boundary.** I moved it to
  region 5 of 4.

Two of the catches crash rather than misbehave. Each crashes at the line the removed guard protects,
so the guard is what the test depends on.

## Checks run before this report

On this branch synced onto `dev` at `dac524a`, before this report's commit, except where a row says otherwise.

| Check | Command | Result |
|---|---|---|
| The node's command | `uv run pytest packages/debate_core/tests -k "cite or citation"` | 1445 passed, 2 xfailed (37.8 s before the sync; 77.3 s after it, on a loaded machine) |
| The affected set | `uv run scripts/affected_tests.py --run --slow` | refused: "The whole selection is affected: packages/debate_core/pyproject.toml is shared test ground. CI runs it on the pull request; a session does not (working agreement 10)." Before the pyproject edit (`--head` at the commit before it), it selected 864 of 864 files (100%), because the root conftest imports the settings model. |
| In its place: every test importing a changed module, plus `tests/architecture` and `tests/specs`, CI markers then the slow tier, as `--run --slow` runs them, under `hard_stop.py 600` | the 152 paths, run through `affected_tests`' own `CI_MARKERS` and `run_slow_tests` | before the sync: 1 failed, 6310 passed in 277 s. The failure was `test_factory.py`'s pinned list of model settings, fixed in `795ca4d`, then 48 passed with its neighbours. Slow tier: 1 file, no slow items, passed. **After the sync** (154 paths, with t17's two `card_selection` test files): 6349 passed in 279 s, no failure; slow tier: 1 file, no slow items, passed |
| Format | `ruff format --check .` | 2399 files already formatted |
| Lint | `ruff check .` | all checks passed |
| Types | `pyright` (whole project, as CI) | 0 errors, 0 warnings, under a 300-second bound. At 115 s it was stopped while another worktree's test run held the load near 50. |
| Imports | `lint-imports` | 22 contracts kept, 0 broken. A planted `import htmldate` in `debate_core.retrieval` breaks "The extraction libraries stay inside…" with this task's edit, and is kept without it. |
| Specs | `uv run scripts/validate_specs.py` | OK: 727 files, 41 epics, 664 tasks, 22 releases |
| Docs | `check_command_blocks.py`, `check_links.py`, `check_thin_handlers.py` | no `#` comments in 779 blocks in 304 files, this report included (`--base origin/dev`); 4278 links and anchors; 79 handlers within 25 statements (before the sync) |
| After the sync, the reports reproduce | both arms run again from detached checkouts of `d560d0a` and `3ad159d` | every score and source identical; only the commit stamp changes (`2b2ff4c`) |
| The dry replay of the model step | `scripts/run_cite_eval.py --choose 1.0.0 --split dev` with an empty cassette root | exit 2: "cite.choose fell open for a reason other than a refused answer (MISSING_FIXTURE_ERROR on 20 card(s)); no report is written". With a missing root it says "no cassettes under …: record them first". The recording router builds offline from the worktree and calls nothing. |

## The operator's recording blocks (dev first, one at a time)

**Dev's daily budget.** Dev's $10 a day is shared with t17, whose recording days have cost about $3.55
each, under caps of $6. This block is capped at **$0.50** and expected to cost about **$0.06**. The
budget guard refuses a call past dev's $10, or past the cap. A refused call stops the run with exit 2
and writes no report, so nothing is half-scored. If t17 records the same day, run this block after
t17's.

**Dev split, 20 cards: about $0.06 (cap $0.50), about 1 to 2 minutes.** Run it on any day but a
Wednesday, in a new terminal, from this task's worktree. It stops before any call in these cases:
* on a Wednesday;
* when a `DEBATE_` override is set;
* when there is no dev Bedrock session.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t20-cite-accuracy-measured-and-quals-written
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; else uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.0.0 --split dev --choose 1.0.0 --model-mode record --max-cost 0.5; echo "record exit=$?"; fi
```

**What success looks like:** three figure lines, then a `report:` line, then `record exit=0`. The first
figure line begins `cite.choose-1.0.0__dev: cite score`, and the next two are indented `dev:` and
`held-out:` lines.

* The cassettes go to `~/.debate-intelligence/t20-cite-choose`, outside every checkout, because they
  hold page text.
* The report goes to `tests/evals/baselines/cites/cite.choose-1.0.0__dev.json`, scores only. Leave it
  in place; the session replays and commits.
* `exit=1` means a model-written field shows as verified or does not name its prompt. Paste it.
* `exit=2` means the run stopped before scoring, and the line above says why.

**Paste back** the figure lines and the `record exit=` line only, never the detail file.

**Held-out, 10 cards: about $0.03 (cap $0.25).** Its block is written here after the session has read
dev's result, one block at a time. It runs into the same cassette root.

**After both,** the session does three things, offline:
1. It replays `--split all` from the cassettes into `cite.choose-1.0.0__all.json`.
2. It runs `--compare tests/evals/baselines/cites/baseline__all.json
   tests/evals/baselines/cites/cite.choose-1.0.0__all.json`, which applies ac2's rule.
3. It records the result and the spend from dev's usage log in docs/data.

Only if the rule passes does the session set `cite_choose_version = "1.0.0"` in
`config/profiles/dev.toml`, as the PM's Q8 ruling has it. Releasing and locking the prompt is the PM's
call then, because the promotion manifest refuses a released prompt that prod does not pin. If the rule
fails, the session sets nothing, and the PM decides on a 1.0.1, Sonnet 5.5 among the options (Q7).

## The proposal, as the PM and the coach ruled on it (kept for the record)

The proposal of 2026-12-15 follows as written, before any build. [The rulings](#the-rulings-of-2026-12-15-and-how-each-was-applied) say what each answer changed. The figures in it are the provisional ones against a draft gold. Where the build departs from it, [Deviations](#deviations-from-the-spec) says so: the coach's C1 B, the draft prompt, the fall-open on budget errors and the revised cost.

### What was measured for it

A scratch script, kept in the session's scratchpad and not committed, read each golden case's local
snapshot copy in `~/.debate-intelligence/golden-snapshots/`, read-only, as t15 did (its Deviation 2):

* `harvest_page` on the raw bytes, then `resolve_citation` with the snapshot's provenance
  (`PUBLISHER_RETRIEVED`), exactly as `CitationService.resolve` does for a cut;
* Crossref only from the local cache `~/.debate-research/dev/crossref/`. One golden page states a DOI
  (`pf-027`); it is not cached, so that card was resolved from the page. Its title, date and
  publication are already right;
* htmldate 1.11.0 (already installed: trafilatura 2.3.1 depends on it), run on each HTML page with
  `original_date=True`, once without and once with `extensive_search`;
* pypdf's document information, XMP dates and first-page date strings for the three PDFs;
* for quals, whether the gold's key phrases occur within a window of the author's name in the page's
  visible text (600 characters after the name, 400 before). That is a ceiling for quals picked from
  the page's own words.

Sockets were blocked in the process, so nothing could reach the network. One run took 2.8 s. No page
text is quoted here; only scores, sources and case IDs. 30 cards: `policy-016` is `policy-002`'s
card and is left out.

**Today's cite, provisional** (the draft gold, before the coach's review):

| Field | Score | Detail |
|---|---|---|
| Author (F1 over surnames) | 0.656 | first author right on 20 of 30 |
| Date (1 / 0.5 / 0, rules below) | 0.783 | 23 right, 1 half, 6 missing: the 3 PDFs, `pf-004`, `pf-033`, `pf-035` |
| Title (token F1) | 0.861 | exact on 21 of 30 |
| Publication (exact up to aliases) | 0.733 | 22 of 30 |
| Quals (key-phrase recall) | 0.080 | over the 25 cards whose gold has quals; the cite has quals on 4 cards, and on 2 of them they hold every key phrase |
| **Cite score** (mean of the five) | **0.623** | |

**Where today's cite goes wrong**, by cause:

* **PDFs get nothing** (`ld-007`, `ld-009`, `pf-014`): no author, date, title or publication. For a PDF,
  `harvest_url` reads only the URL. pypdf's `/Title` and `/Author` name `ld-007`'s title and author
  correctly, but the cite never reads them. `ld-009`'s `/Author` is the person who made the file, so a
  PDF's metadata cannot simply win.
* **The wrong author wins by precedence.** JSON-LD names an editor or an account handle while the
  byline names the writer: `ld-006` (JSON-LD names an editor, the meta tag and byline name the writer),
  `pf-024`, `policy-002`, and `ld-017` (the publication's name in Chinese as the author).
* **The byline is on the page but not in the snapshot text.** trafilatura drops bylines, so for
  `ld-017`, `ld-006`, `ld-015` and `policy-003` the author's name is in the raw page and not in the
  extracted text. The byline and bio region therefore has to be cut from the raw page's visible text.
* **Small harvester faults:**
  * a JSON-LD headline keeps an HTML entity (`pf-008`, `&#8217;`);
  * one meta author tag holds "A; B" as one name (`pf-027`);
  * an author is given as a URL slug (`policy-014`, scored right on surname, printed wrong).
* **Quals are almost never found.** Only an element classed as a bio, or JSON-LD's `jobTitle` or
  `affiliation`, counts. Within the window around the author's name in the visible text, the gold's
  key phrases are found on 18 of 23 HTML cards, half on `pf-027`, and none on `ld-015`, `ld-017`,
  `policy-003` or `policy-006`. That is a ceiling of 0.804, against 0.080 today.

**htmldate on the same pages:**

| | Dates right | Wrong | Notes |
|---|---|---|---|
| Today | 23 + 1 half of 30 | 0 | |
| htmldate where the page states a date (24 HTML pages) | gives the day the cite prints on all 24 | 0 | including the two where the stated day is not the UTC day (`ld-015`, `ld-017`) |
| htmldate where today has none (3 HTML pages) | 2 (`pf-004`, `pf-035`) | 0 | `pf-033`: none |
| the same with `extensive_search` | 2 | 1 | `pf-033`: a 2006 date for a 2015 page |
| **Today + htmldate as last resort** | **date 0.850** | 0 | |

### 1. The cite metric

**The gold.** It goes in a new file, `tests/evals/cites/cite_gold.json`, one entry per golden card,
beside the card-span eval and in the same pattern as t15's `card_types.json`. Each entry holds:

* the authors, in order, and whether they are an organization;
* the date as `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, at the precision a coach would print;
* the title;
* the publication, with any aliases it goes by;
* the quals' key phrases: one to three per author, the role and the institution;
* a note, and `confirmed: true` once the coach confirms it.

I write each entry by hand from the team cite (agreement 6), never from the pipeline. Where the team
cite does not settle a field, the note says so and the coach rules. A test fails unless the file names
exactly the corpus's cards. The team's cutter marks are never copied.

**Scoring, per card and per field, each in [0, 1]:**

* **Author: F1 over the authors' surnames.**
  * Names are compared after folding accents, case and punctuation.
  * "Last, First" is read surname first, and initials or a missing middle name do not matter. So name
    order and "Olivia Garard" against "Olivia A. Garard" count in full; a title such as "Ambassador"
    is ignored.
  * An organization matches when its words overlap the gold's or an alias's at 0.8 F1 or more.
  * Beside it, a diagnostic counts the cards whose first author is right, because that is the short
    cite's name.
* **Date: 1, 0.5 or 0, at the gold's precision.**
  * The pipeline's date is read as the day the cite prints (`_stated_day`), not the UTC instant.
  * 1: it agrees at the gold's precision. A finer date that agrees counts in full (gold `2022`, cite
    2022-10-12).
  * 0.5: the year is right but the month or day is wrong, or the cite is coarser than the gold.
  * 0: the year is wrong, or there is no date.
  * Day and month order never arises: the gold is written in ISO form by hand.
* **Title: token F1 over the words.** Case, quotes, dashes, punctuation and HTML entities are folded.
  A site-name suffix costs precision, as it should. A diagnostic counts exact matches.
* **Publication: 1 or 0.** It counts 1 when the value equals the gold or one of its hand-written
  aliases, after folding and dropping a leading "The". Otherwise it counts 0; there is no partial
  credit, since an alias list covers the legitimate variants.
* **Quals: recall of the gold's key phrases, as folded substrings.** Cards whose gold has no quals are
  left out of the mean.
  * Recall, not F1 against the team's text: the team's quals range from one word to a paragraph, so
    F1 would reward copying verbosity.
  * Length is a diagnostic, not a penalty: the median words per author and the longest. What length
    is right is the coach's question (C2).
  * Quals written where the gold has none are counted, and not scored.
* **Cite score: the mean of the five field means**, equal weights. Every field is reported beside it.
* **Integrity counts, which must be zero:**
  * a field a model touched shown as verified;
  * a model-written field whose text is not the page's own characters;
  * a field filled with no harvested source.

  Tests assert each of them, and the report prints them.

**Comparisons** use t15's paired bootstrap by article, seed 20261215, imported as it is. The
card-span eval's scoring is not touched (t17 is measuring with it).

### 2. htmldate, for pages, and dates for PDFs

* **It goes where lxml already lives:** a new port in `debate_core.application.ports`, for example a
  `PageDateReader`. The adapter goes in `debate_core.integrations.html_extractor`, which the import
  contracts already allow lxml and trafilatura.
  * `htmldate` joins the forbidden list of the contract "The extraction libraries stay inside the HTML
    and PDF extractors".
  * It is declared in debate_core's `extraction` extra. It is already in `uv.lock` at 1.11.0, so the
    lock changes only by that declaration.
* **The citation service calls it on the raw bytes at resolve time**, as `harvest_page` is called. So
  it works for every snapshot already stored, the golden ones included, and nothing new is stored at
  fetch time.
* **It is a candidate of last resort.** Its date is used only when no explicit source states one. It
  is recorded as `heuristic`, with `raw` naming htmldate and its version, so it is never verified.
  Measured: wherever both answer, it agrees with the explicit date, so ranking it higher would change
  nothing today and would only add risk.
* **Settings, for determinism and safety:**
  * `original_date=True` and `extensive_search=False` (the extensive search's one extra answer was
    wrong);
  * `max_date` set to the snapshot's retrieval day, not today, so a replay gives the same answer on
    any later day;
  * no URL is ever passed to be fetched.
* **PDFs: htmldate does not read PDFs.** A second adapter method, in `integrations.pdf_extractor`
  where pypdf already is, offers heuristic candidates:
  * the document information's `/Title`, `/Author` and `/CreationDate`;
  * the month-and-year strings on the first page;
  * a year and month in the URL's path, at month precision. Today's URL rule takes only a whole date,
    so `pf-014`'s `/2022/02/` is unused.

  On the three golden PDFs these candidates hold:
  * `pf-014`: the gold month, from the first page, the URL and the creation date;
  * `ld-009`: the gold month, beside a later one;
  * `ld-007`: a year that differs from the team's. The journal's first page and the team's issue date
    disagree, which is flagged for the coach.

  Where the candidates conflict, the model step chooses.

### 3. Deterministic harvester fixes the measurement found

These are small and in `debate_core.retrieval`, inside the packages. Each would be written test-first
and measured as its own arm, so its gain is not credited to the model:

* unescape HTML entities in JSON-LD strings (`pf-008`);
* split a meta author tag on ";" (`pf-027`, the second author);
* a URL-slug author ("first-last") as a candidate's printed name in words (`policy-014`);
* a PDF's `/Title` and `/Author` as heuristic candidates (`ld-007`).

### 4. The model step: `cite.choose` 1.0.0

**What it is shown** (never the card's evidence; this is metadata):

* each author candidate and each date candidate, numbered, with its source (JSON-LD, meta tag,
  byline, htmldate, PDF metadata, first page...). A model never sees a value it can return as text;
* **the byline and bio regions, numbered**, each the page's own visible text. They are cut by code,
  deterministically, from the raw page:
  * each "By ..." line;
  * a window around each occurrence of a candidate author's surname;
  * the harvested bio elements;
  * the last three paragraphs of the snapshot text.

  The regions are capped at about 6,000 characters in all. For a PDF they are the first page's text
  and the last page's.

**What it answers**, in a Pydantic schema the structured-output guard enforces:

* `authors`: for each author, in order, either a candidate number or a span (region number, start,
  end) that names the person;
* `date`: a candidate number, or none;
* `quals`: for each author, at most two spans of a region, which the code joins.

There is no field for free text, so it cannot write a name, a date or a qualification. It can only
point at one the page states. This also keeps "model output may contain offsets and metadata, never
quoted evidence text".

**What the code does with the answer:**

* It checks every number and span: in range, non-empty, snapped to whole words, with a length cap.
  It takes each value from the page's characters.
* **A field where the model agrees with the rule's choice is unchanged:** same source, same
  verification.
* **A field the model changes is never verified** (Q5, Q6). Neither are the quals, ever.
  `author_credentials` is not a required field, so quals never change a card's status.
* **A field the model leaves empty keeps today's value.** A field nothing on the page states stays
  missing. The model cannot fill it, because it can only point.
* An answer the guard cannot use after its one repair leaves today's deterministic cite. Budget,
  provider and timeout errors propagate as they do for any call. **A card is never refused for its
  cite.**

**Prompt, route and cost:**

* **Prompt:** `prompts/cite/choose.md`, `prompt_id: cite.choose`, version 1.0.0, released and locked
  in `prompts/prompts.lock.json` before any recording. `task_class: high_volume`. The output schema
  lives in `debate_core.application` (a `CiteChoice` model), as `search.claim`'s does. The system turn
  asks for numbers and spans only, never text, and says that answering none is correct when the page
  does not say.
* **Route:** `high_volume` is Haiku 4.5 on Bedrock (`us.anthropic.claude-haiku-4-5-20251001-v1:0`) in
  dev and in prod. No routing change.
* **Cost:**
  * per call, about 2,400 input tokens (instructions 700, candidates 200, regions up to 1,500) and
    150 to 300 output tokens. At `config/model_pricing.yaml`'s Haiku 4.5 prices ($0.001 in, $0.005
    out per 1,000), that is about $0.004;
  * with a repair on one call in five, about $0.10 for the 20 dev cards and $0.05 for the 10
    held-out cards;
  * in production, about $0.004 a cut card, beside card.select and card.markup's $0.05 or so;
  * Q7 offers Sonnet 5.5 instead, at about twice the cost.

### 5. The operator's recording plan

The runner is a new entry script: `scripts/run_cite_eval.py` (Q8), or a module under
`tests/evals/cites/`. It needs no card.select or card.markup call. For each golden card it:

* loads the snapshot copy;
* harvests the candidates, runs htmldate and the PDF reader, and cuts the regions;
* calls `cite.choose` through the router in record or replay mode;
* resolves the cite and scores it.

The cassettes hold the rendered prompt, which contains page text, so they stay on the operator's
machine under `~/.debate-intelligence/t20-cite-choose-1.0.0/`, as the card-span cassettes do.
Committed: the reports, which hold scores only, under `tests/evals/baselines/cites/`, and the record
in `docs/data/cite-accuracy.md`. The baseline arm and the deterministic arm (htmldate and the fixes)
call no model, so they need no recording and the session runs them.

| Block | When | Cost estimate | Cap |
|---|---|---|---|
| Dev split, once (20 cards) | after the prompt is locked and the tests pass | about $0.10 (Haiku 4.5) | `--max-cost 1` |
| Held-out, once (10 cards) | after the dev result is read and the prompt frozen | about $0.05 | `--max-cost 1` |

* **Shared budget:** both together are about 2% of dev's $10 a day, so they fit beside t17's
  recordings on the same day.
* **Each block is in t13's form:** it refuses a Wednesday and any `DEBATE_` override, and prints
  `record exit=`.
* **Bedrock needs the dev AWS profile**, as t12's Sonnet 4.6 recordings did. The exact blocks come
  after the build, with a dry replay against an empty root shown failing first, as t13 did.
* **Held-out is recorded once per prompt version.** If dev's result calls for a 1.0.1, that is a new
  dev recording, about $0.10.

### 6. The comparison, and when ac2 passes

* **Three arms on the same cards:**
  * the baseline: today, deterministic;
  * the deterministic arm: htmldate, the PDF candidates and the harvester fixes;
  * the candidate: the deterministic arm plus `cite.choose`.

  Each difference is reported per field and for the cite score, with t15's paired interval.
* **Tuning happens on the dev split only.** Held-out is recorded once and read once.
* **Proposed rule for ac2** ("htmldate dates and model-written quals raise the metric"). On held-out,
  with all 30 cards reported beside it:
  * (a) the candidate's cite score is above the baseline's, with the paired interval's lower bound
    above 0 on all 30 cards;
  * (b) no field's mean falls by more than 0.02;
  * (c) every integrity count is 0;
  * (d) quals are present on more cards than today.

  Point estimates gate; intervals are reported beside every figure. Ten held-out cards alone gave
  t15 selection-F1 intervals about ±0.08 wide, so (a) uses all 30, where a quals gain of the size the ceiling
  allows would resolve.
* **What I expect, as a range to check against, not a promise:**
  * date from 0.78 to about 0.85 to 0.93;
  * author from 0.66 to about 0.80 to 0.87;
  * quals from 0.08 to about 0.5 to 0.7;
  * a cite score from 0.62 to about 0.75 to 0.80.

### 7. Scope

Inside the packages:

* `debate_core.application`: the citation service, the ports, the `CiteChoice` schema;
* `debate_core.retrieval`: the regions, the harvester fixes;
* `debate_core.integrations`: the htmldate and PDF adapters;
* `prompts`;
* `packages/debate_core/tests`, `tests/evals`, `tests/fixtures` (invented pages for the tests);
* `docs/data`;
* `pyproject.toml` (the import contract) and `uv.lock`.

Not inside, and needed (Q8):

* **`debate_core.domain` and `packages/debate_core/schemas/card.schema.json`.** Under either answer to
  Q5, the source enum's docstring, which is exported into the published card schema, says "a model is
  never a source". That sentence and architecture §8's wording must change with this task.
* **`packages/debate_core/pyproject.toml`**, for htmldate in the `extraction` extra. The spec's
  `pyproject.toml` may mean only the root file.
* **`scripts/run_cite_eval.py`**, unless the runner lives under `tests/evals/cites/`.
* **For `cut` to use any of this, `packages/debate_cli/src/debate_cli/container.py`**, the only place
  `CitationService` is built. A dev-only switch for the model step also needs the settings model and
  `config/profiles/dev.toml`, t16's pattern. The settings model reaches the root conftest, so the
  affected set becomes the whole selection.

### Order of work after the rulings

1. **The metric (ac1):**
   * the gold file, sent to the coach for confirmation;
   * the scoring module and its tests on invented cites, red first against a skeleton, then green;
   * today's score from the session's offline run, in `docs/data/cite-accuracy.md`.
2. **The deterministic arm:**
   * the date port and the htmldate and PDF adapters, test-first on invented pages;
   * the four harvester fixes;
   * the arm's score in docs/data.
3. **The model step:**
   * the schema, the regions, the service's choice step with its fallbacks, and `cite.choose`
     1.0.0, locked;
   * tests on the fake router: agree, override, out-of-range answers, an unusable answer, never
     verified, never free text;
   * mutants on the provenance rules.
4. **Recording:** the dev block, then held-out, then the comparison and the rule.
5. **The wiring Q8 allows.** Then the affected set to the end, under 600 s, and the report.

## Questions for the PM (answered 2026-12-15)

Paste-ready for the PM:

```text
v1-e09-t20 questions (session report, Proposal for the PM's ruling)

Q1. URGENT, outside this task. 14 of the 31 committed golden cases still end their team cite in what
    look like debaters' names or initials after the closing bracket: ld-003, ld-006, ld-009,
    ld-011, pf-004, pf-008, pf-010, pf-011, pf-021, pf-024, pf-026, pf-027, pf-035, policy-015. They
    are in expected.json's cite and in team-card.docx; the repository is public.
    import_golden_card.py's strip_cutter_mark catches "//JS"-style marks, not a bare word after "]".
  A (recommended): the PM files an E09 fix task now: widen the rule, re-scrub the 14 cases, the
     operator regenerates expected.docx, the coach reviews. t20's gold file never copies the marks
     either way.
  B: t20 strips them from expected.json only (team-card.docx and expected.docx keep them).
  C: leave them; the coach attested each card was reviewed for names.

Q2. The gold. tests/evals/cites/cite_gold.json, one entry per card, written by hand by the session
    from each team cite, with confirmed true/false per entry; the coach confirms every entry. 16
    entries carry a note where the team cite does not settle a field (the report's table).
  A (recommended): as above, the pattern of card_types.json.
  B: parse the team cites automatically (the 31 cites follow many layouts, and several omit the
     publication or the year; not reliable).
  Why A: hand-written expectations (agreement 6), and the coach decides the unclear ones.

Q3. The scoring rules (report, "1. The cite metric").
  A (recommended): author F1 over folded surnames, first author as a diagnostic; date 1/0.5/0 at the
     gold's precision on the printed day; title token F1; publication exact up to hand-written
     aliases; quals as recall of 1-3 hand-written key phrases per author; the cite score is the equal
     mean of the five; integrity counts must be 0.
  B: exact match on every field (no partial credit; quals as present/absent).
  Why A: it separates "nearly right" (a day off, a site-name suffix) from "wrong", which is where the
  fixes act.

Q4. htmldate.
  A (recommended): pages only, as a date of last resort when no explicit source states one, recorded
     heuristic (never verified), extensive_search off, max_date = the retrieval day. PDFs get their own
     heuristic candidates (document info, first-page month-year, URL year-month) in pdf_extractor.
  B: htmldate ranked above explicit metadata.
  C: extensive_search on.
  Measured: htmldate gives the cite's own day on all 24 dated HTML pages and fills 2 of 3 undated
  ones; extensive search added one wrong date (2006 for 2015) and no right one.

Q5. How a field a model touched is recorded. Never verified either way.
  A (recommended): a new CitationFieldSource value, model, that the domain refuses to mark verified
     (as it refuses heuristic); raw names the prompt version and the candidate or span. Clear and
     machine-checkable. Cost: debate_core.domain and card.schema.json change, and an older build
     refuses a card or DOCX manifest carrying the new value (dev-only at first, so the exposure is dev
     testers' files read by prod builds).
  B: record it as heuristic, with the same raw. No schema value added, every build reads it; but a
     model's choice and a URL-slug guess look alike except in raw.
  Either way, the enum's docstring ("a model is never a source", exported into card.schema.json) and
  architecture §8's wording change.

Q6. A model's pick that differs from the rule's.
  A (recommended): the field becomes unverified, even when the picked value is an explicit candidate
     (a meta tag, a byline). A pick that agrees with the rule changes nothing.
  B: a pick of an explicit candidate keeps that candidate's verification.
  Measured: among today's candidates this affects one golden card (ld-006: a verified wrong author
  becomes an unverified right one). With byline spans, three more (ld-017, pf-024, policy-002).
  Why A: "verified" today means an explicit source stated it and a fixed rule chose it.

Q7. Route for cite.choose 1.0.0.
  A (recommended): task_class high_volume, Haiku 4.5 on Bedrock in dev and prod; no routing change.
     About $0.10 (dev split) and $0.05 (held-out) to record, $0.004 a cut card.
  B: a dev prompt route to Sonnet 5.5 (anthropic_api), about twice the cost, and a change to
     config/model_routing.dev.yaml (outside the packages).
  Why A: it is a pointing task over short text; B stays available as a 1.0.1 candidate if dev's quals
  are poor.

Q8. Scope. Needed beyond constraints.packages: debate_core.domain and
    packages/debate_core/schemas/card.schema.json (Q5's docstring and value), packages/debate_core/
    pyproject.toml (htmldate in the extraction extra), and scripts/run_cite_eval.py.
  A (recommended): add those; wire htmldate, the PDF candidates and the harvester fixes into cut now
     (packages/debate_cli/src/debate_cli/container.py and its tests); wire cite.choose into dev's cut
     only after ac2's rule passes, behind a dev-only setting left unset first (t16's pattern: the
     settings model, config/profiles/dev.toml; the affected set then becomes the whole selection).
  B: measure only in this task (the eval wires everything); wiring into cut is a follow-up task.
  C: as A, but cite.choose wired into dev's cut unconditionally.

Q9. The four deterministic harvester fixes found (JSON-LD entities, ";"-joined meta authors, URL-slug
    author names, PDF /Title and /Author as heuristic candidates).
  A (recommended): in this task, test-first, scored as the deterministic arm so the model gets no
     credit for them.
  B: a follow-up task.

Q10. The rule for ac2 ("raise the metric on dev, by the paired comparison"). I read "on dev" as dev's
     configuration, measured with tuning on the dev split and the result on held-out and all 30.
  A (recommended): pass when (a) the candidate's cite score is above the baseline's with the paired
     interval's lower bound above 0 on all 30 cards, held-out reported beside it; (b) no field's mean
     falls by more than 0.02; (c) every integrity count is 0; (d) quals are present on more cards.
  B: the same on the dev split's 20 cards only.
  C: on held-out only (10 cards; intervals about +/-0.08 wide, so likely unresolved).
```

### The gold entries the coach must settle

I would write these entries from the team cite, and the team cite does not settle them. The other 14
cards' team cites state each field plainly.

| Case | Field | What the team cite says | Proposed gold |
|---|---|---|---|
| `ld-006` | publication | none | Inside Climate News (the quals and URL name it) |
| `ld-007` | date | January 2021 | 2021-01; the PDF's first page and creation date say 2020 (online first) |
| `ld-009` | date, quals | no year; quals name meeting participants | 2024-02 (the meeting); no quals (an organization) |
| `ld-011` | publication | "No Publication" | The Federalist Society's review (the page's own) |
| `ld-013` | date | 2025 in the short cite, 1/16/26 in the cite | 2026-01-16? The page states 2026-01-14 |
| `pf-004` | publication | none | Wilson Center |
| `pf-008` | publication | none | Washington Examiner |
| `pf-010` | author | a misspelt surname with no first name | The page names a different author; coach to rule |
| `pf-011` | publication | none | Carnegie Endowment for International Peace |
| `pf-024` | publication | "News and Events" | USC Dornsife (the page's section is "News and Events") |
| `pf-026` | quals | a role the author held later | none, or the team's later role? |
| `pf-033` | publication | a symposium; the page is a re-host | the symposium |
| `pf-035` | publication, date | none; year only | Context (Thomson Reuters Foundation); 2022 |
| `policy-003` | publication | none | Reflective Altruism (the page's site name) |
| `policy-005` | date | Fall 2024 | 2024 |
| `policy-015` | publication, title | written testimony to a congressional committee | Paragon Health Institute; the testimony's own title |

## Questions for the coach (answered 2026-12-15)

The coach approves these. Paste-ready:

```text
v1-e09-t20: how should quals read?

C1. Whose words?
  A (recommended): the page's own words, picked from the byline or the author's bio: the platform
     points at them and copies them, and never writes a qualification itself.
  B: a short paraphrase of the bio, which a model would write (harder to check, and could add
     something the page does not say).

C2. How long?
  A (recommended): the role and the institution, about 20 words an author at most, as in "senior
     fellow and co-director of the Nuclear Policy Program at the Carnegie Endowment".
  B: the bio's whole sentence or two, as several team cites do.

C3. Which authors?
  A (recommended): each author's quals, up to three authors, joined with "; ".
  B: the first author's only.

C4. A bio that states a later role (a page that shows the author's current job, not the one they held
    when they wrote).
  A (recommended): use it as the page states it; the cite marks every quals as unchecked anyway.
  B: leave quals out when the page cannot say they were true at the time.

C5. Please confirm the 16 gold entries in the table "The gold entries the coach must settle", and the
    other 14 cards' cites as their team cites state them.
```

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `cite-accuracy-measured-and-quals-written` (Cites measured) | Built; ac2 open | Its command passes (1445 passed, 2 xfailed). ac2 waits for the operator's recordings. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the cite metric scores each field on the golden cards by tests shown failing first, and the current pipeline's score is recorded in docs/data | PASS | Red against a skeleton: 53 failed, 8 passed (the 8 expect the skeleton's zero or empty answer). Green: 61 passed. `uv run scripts/run_cite_eval.py --arm baseline --split all` gives cite score 0.630 (author 0.689, date 0.783, title 0.869, publication 0.733, quals 0.077). It is recorded in [`docs/data/cite-accuracy.md`](../data/cite-accuracy.md), with the report in `tests/evals/baselines/cites/baseline__all.json`. |
| ac2: htmldate dates and model-written quals raise the metric on dev by the paired comparison (operator records), quals always flagged unverified | NOT RUN | Needs the operator's recordings of `cite.choose` 1.0.0 ([the blocks](#the-operators-recording-blocks-dev-first-one-at-a-time)). The dev block was run on 2026-12-16 and stopped before any call (a Wednesday). Left open for a `--partial` close. Two parts are shown so far. The htmldate half: the deterministic arm raises the cite score +0.043 [+0.013, +0.083], with the date field going from 0.783 to 0.900, but it fails the rule's (d). The flag half: a quals the model writes is source `model`, which the domain refuses to mark verified (tests and mutants above). |
| Node: `uv run pytest packages/debate_core/tests -k "cite or citation"` | PASS | 1445 passed, 2 xfailed, before and after the sync |

## Files changed

* **The domain:**
  * `domain/enums.py`: `CitationFieldSource.MODEL`, and the docstring that said a model is never a
    source;
  * `domain/citation.py`: `model` is refused as verified, and its `raw` is required;
  * the three schemas that publish the enum.
* **The deterministic arm:**
  * `application/ports/page_metadata.py`;
  * `integrations/page_metadata.py`, `integrations/html_extractor.py` (htmldate) and
    `integrations/pdf_extractor.py` (`/Title`, `/Author`, first-page dates, the creation month);
  * `retrieval/citation_harvest.py`: the month channel, the meta author split, JSON-LD entities, and
    `page_text`;
  * `retrieval/extraction.py`.
* **The model step:**
  * `retrieval/cite_regions.py`;
  * `application/cite_choice.py`;
  * `application/citation_service.py`, which gains the optional chooser;
  * `prompts/cite/choose.md`, a draft.
* **The setting:**
  * `application/settings.py`: `models.cite_choose_version`, refused in prod;
  * `config/profiles/dev.toml`: a comment only, so the setting stays unset;
  * `packages/debate_cli/src/debate_cli/container.py`: `_cite_chooser`, and one guard shared by the
    selector and the citation service.
* **Tests:**
  * debate_core's new tests, listed in the red-run table;
  * `test_roundtrip.py`;
  * `test_factory.py`'s pinned list;
  * debate_cli's `test_cut_command.py`;
  * the two pinned integration lists, `test_doctor.py` and `test_installation.py`, which gain
    `page_metadata`.
* **The eval:**
  * `tests/evals/cites/`: the gold, the metric, the runner, the report, the comparison, the invented
    pages and their tests;
  * `scripts/run_cite_eval.py`;
  * the two committed reports.
* **Packaging:**
  * `packages/debate_core/pyproject.toml`: htmldate in the `extraction` extra;
  * the root `pyproject.toml`: htmldate in both extraction import contracts;
  * `uv.lock`: 2 lines.
* **Docs:** `docs/data/cite-accuracy.md`, the spec (the rulings and packages), and this report.

## Deviations from the spec

1. **The coach's C1 B changed the model step from spans to a checked paraphrase.** The proposal had
   the model answer only candidate numbers and offsets, so it could never write text. Under C1 B it
   writes quals of at most 30 words, and code checks them:
   * every word with a capital letter or a digit must stand in a region the quals cite;
   * names must be whole runs of words in the region they cite;
   * no quals for an organization.

   So a quals can hold a lower-case word the page does not use ("former", "scholar"), but not a name,
   an institution or a figure the page does not state. The spec forbids "a cite field invented with no
   harvested source". Quals are written only from cited regions of the harvested page, and a field
   nothing states stays missing. CLAUDE.md's evidence rule is untouched: the regions are metadata
   regions, the bylines and bios, and the model writes no evidence text.
2. **Two schemas outside `constraints.packages` were regenerated:** `citation.schema.json` and
   `source_snapshot.schema.json`, beside the listed `card.schema.json`. All three publish the source
   enum, and the schema tests require each to match the model.
3. **Q5's consequence, as the PM asked:** a build before this one refuses a card, or a DOCX manifest,
   that carries a field with source `model`, because its enum does not know the value. Only the
   dev-only setting can produce one, and it is unset everywhere. So until it is turned on, no card
   carries `model`. After that, a dev tester's file read by an older or prod build is refused whole.
4. **Three gold entries are readings the coach's confirmation did not settle in words:**
   * `pf-010`: the page's author, A.W. Geiger, in place of the team's misspelt surname;
   * `ld-013`: the cite's 2026-01-16, where the page states 01-14;
   * `pf-026`: the team's later role, under C4 A.

   Each entry's `note` says so.
5. **The URL-slug author fix (Q9's third) was dropped.** `policy-014` already scores 1 on its author,
   because the metric compares surnames, so the fix would change no score. Only the printed name
   would change, and that is left for a later task.
6. **`ld-009`'s cite now names a person.** The PDF's `/Author` is the file's maker, not the ILO. Its
   score was 0 and stays 0, and the field is a heuristic, so it is unverified. This is recorded in
   docs/data.
7. **The step falls open on budget refusals too.** The proposal said budget and provider errors would
   propagate. As built, `CiteChooser` falls open on an invalid answer, a budget refusal or any domain
   error, including a missing cassette. Only a `ConfigurationError` propagates. A card is never refused
   for its cite, and the eval stops with no report on any fall-open but a refused answer, so a scored
   run is never the harvested cite under the model's name.
8. **The prompt is a draft, unlocked and unpinned.** The proposal said "released and locked before
   any recording". The promotion manifest test refuses a released prompt that `config/promoted.yaml`
   does not pin, and pinning it for prod is outside this task and against Q8. Drafts are fetched by
   their exact version, so the recordings and the dev setting both name 1.0.0.
9. **The cite call is not added to the card's `generated_by`.** It is budgeted, recorded and logged
   like the card's calls, and the spend tally reads the usage log. `generated_by` lists the calls that
   produced the card's text.
10. **The region rule for overlapping opening and closing paragraphs was removed.** It was an
    equivalent mutant: a region already held is left out anyway.
11. **The affected set: a targeted run in place of the whole selection.** The script refuses the
    whole selection (see [Checks](#checks-run-before-this-report)).
12. **The committed reports' commit stamps name this branch's commits.** `d560d0a` and `3ad159d` will
    not be on `dev` after a squash merge. docs/data names them the same way. A later reader can
    reproduce a report from the merged code, where the scores are the same.

## Decisions and assumptions

* **Region cutting reads the raw page, not the snapshot text.** trafilatura drops bylines (the
  proposal's finding), so `page_text` re-parses the raw bytes and keeps bylines and bios apart. It
  puts spaces at block boundaries, so "author" and "Mara" do not glue together. The harvester's own
  text is unchanged.
* **The cite is resolved after the markup in `cut`,** as it was before. `cite.choose` is the card's
  last call, on the same guard, so the run's cap covers it.
* **A date the model picks is printed on the stated day.** It is stored at UTC midnight of that day,
  so a cite prints the day the page states, as the metric scores it.
* **The eval reads the local snapshot copies read-only,** as t15's accepted Deviation 2 did. The
  Crossref cache is the only DOI source, so it fetches nothing.

## Operator follow-ups

1. **The dev recording block** ([above](#the-operators-recording-blocks-dev-first-one-at-a-time)): about
   $0.06, capped at $0.50, from Thursday 2026-12-17, on a day the budget leaves $0.50. Tried on
   Wednesday 2026-12-16: it printed "STOP: no recording on a Wednesday" and made no call. After a
   `--partial` finish, `scripts/task resume` recreates the worktree it runs from.
2. **The held-out block**, written after dev's result is read: about $0.03, capped at $0.25.
3. **The whole selection runs on the pull request's `ci`** (agreement 10). It is not handed off as a
   command.

## Follow-up work

* **The cutter marks in 14 committed golden cites** go to the PM's own E09 task (Q1 A).
* **Publication** on non-Latin site names, re-hosted pages and pages with no `og:site_name`: `ld-013`,
  `ld-017`, `pf-024`, `pf-033`, `pf-035`.
* **htmldate can take a page's modified date** where `article:modified_time` is its only metadata.
  This was seen on an invented page, never on the golden ones.
* **The URL-slug author's printed name** (`policy-014`), per Deviation 5.
* **If dev's quals are poor:** a 1.0.1, with Sonnet 5.5 as the PM's named candidate (Q7).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (as a partial close)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-16. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* ac1 PASS. The deterministic arm wired into cut per Q8 A (+0.043 [+0.013, +0.083], no field falls)
  is accepted; ac2 stays open for the operator's dev then held-out recordings of cite.choose 1.0.0.
* Deviations 1-12 CONFIRMED.
  * 1: C1 B's checked paraphrase is what the coach ruled.
  * 3: acceptable while models.cite_choose_version is unset everywhere; before it is set in dev, the
    report names the exposure again.
  * 7: falling open on a budget refusal is accepted because the eval refuses to score any fall-open.
  * 8: the draft prompt is released and locked by the PM only if ac2 passes.
  * 11: the whole selection is left to the PR's CI under agreement 10.
* Recording runs on a non-Wednesday, after t17's recording that day when both run, within dev's $10.
* Commit, leave the Goal InProgress.

## Resumed 2026-12-17: today's dev checked for recording, and the dev block

| | |
|---|---|
| Branch | `task/v1-e09-t20-cite-accuracy-measured-and-quals-written`, recreated by `scripts/task resume` from `origin/dev` at `a074dc0` (t29's merge) |
| Session status | COMPLETE: both recordings made, ac2's rule passes, dev's profile names `cite.choose` 1.0.0, and the Goal is `Succeeded` ([the result](#held-out-recorded-2026-12-17-ac2s-rule-passes-and-devs-cut-asks-citechoose-100)). Not to be merged before Friday 2026-12-18's promotion; nothing pushed, no pull request |

### Summary

Nothing in `cite.choose`'s path changed since t20 merged, so the dev block runs today as written on
2026-12-16, with three guards added. No model was called, and no code changed in this session.

* **The sync was a no-op.** The worktree was recreated from `origin/dev`'s tip, `a074dc0`, which
  already holds every merge since t20's (`55adfea`): v1-e08-t32 (#1050), t22 (#1052), the PM's spec
  batch (#1053), v1-e39-t31 (#1054), t14 (#1055), t23 (#1056), v1-e39-t32 (#1057) and t29 (#1058).
  `git log HEAD..origin/dev` is empty.
* **`cite.choose` 1.0.0 still records on today's dev.**
  * The answer schema its repair carries is unchanged: its SHA-256 is `b3327e22…` both on t20's merged
    tree and today.
  * The recording router the operator's command builds was built here offline, with sockets blocked
    and no call. It routes to Haiku 4.5 on Bedrock, caps the run at $0.50, and creates no cassette folder.
  * The dry replay still stops before scoring, and the deterministic arm reproduces its committed
    report card for card.
* **`run.repair_schemas` is not written by a cite run.** t23 added it to the card-span eval
  (`scripts/run_card_span_eval.py`, `tests/evals/card_spans/report.py`). The cite eval has its own
  report and never imports the card-span runner. This does not block recording: what such a field would
  pin, `CiteChoice`'s schema, is the same as when t20 merged. If that schema ever changes, a repaired
  call's cassette stops replaying, and the run stops with exit 2 and writes no report; it is never
  scored under the wrong schema. The digest can also be added later by replay, as t23 did for its 15
  reports ([For the PM](#for-the-pm-2026-12-17)).
* **Expected cost: about $0.06, capped at $0.50.** t17's Day 1, recording as this was written, is
  about $3.55 and capped at $6. So today's total is expected near $3.6, and at most $6.50 by the caps,
  under dev's $10. The block reads dev's usage before calling and stops unless $0.50 is left.
* **The affected set ran to the end** under the 600-second bound: 1928 passed and 1 failed. The failure
  is a test that requires this report to read ACCEPTED, and this section's empty PM review makes it
  read PENDING; the PM's verdict clears it ([Checks](#checks-run-on-2026-12-17)).

### `cite.choose` 1.0.0 on today's dev: what was checked

Each row was run on this branch at `a074dc0`, offline.

| Check | How | Result |
|---|---|---|
| Nothing on the path changed since t20 merged | `git diff --stat 55adfea HEAD --` over `cite_choice.py`, `citation_service.py`, `debate_core/retrieval`, `prompts`, `integrations/models`, `settings.py`, `budget.py`, `config/profiles`, `config/model_pricing.yaml`, `tests/evals/cites`, `tests/fixtures/golden_cards`, the card-span split and corpus reader | One file changed: t14's new `integrations/models/prompt_route_findings.py`, which `doctor` reads and the eval does not import. Two other changes reach the path. `structured_output.py` changed its log lines only (v1-e08-t32). `config/model_routing.dev.yaml` changed in a comment only (t14). t22 merged its proposal and spec only, so the golden fixtures are as t20 left them. |
| The schema a repair carries | SHA-256 of `json_schema` as `repair_prompt` renders it for `CiteChoice` (t23's `carried_schema` form), on `git archive 55adfea` and on today's tree | `b3327e223cfd3783cf35bf51645320b130fe7b9d80c2d76f23cfb3d0d55b06ab` on both |
| The operator's recording router | a scratch script calls `run_cite_eval._recording_router` with the block's own arguments, with `socket.connect`, `getaddrinfo` and `create_connection` refusing, and no `DEBATE_` variable set | `RecordReplayModelRouter` built. Prompt `cite.choose` 1.0.0, draft, `high_volume`. Environment dev, run cap $0.50, daily $10.0, `cite_choose_version` unset. Route: Bedrock, `anthropic.claude-haiku-4-5-20251001-v1:0` through `us.anthropic.claude-haiku-4-5-20251001-v1:0`, `max_tokens` 2048. No cassette folder created. |
| The dry replay | `run_cite_eval.py --arm cite.choose-1.0.0 --split dev --choose 1.0.0` with an empty cassette folder and a scratch `--reports` | exit 2: "cite.choose fell open for a reason other than a refused answer (MISSING_FIXTURE_ERROR on 20 card(s)); no report is written". As on 2026-12-16. |
| The comparison's base still reproduces | `run_cite_eval.py --arm deterministic --split all` into scratch folders, compared key by key with the committed `deterministic__all.json` | `format`, `cards`, `summary` and `by_split` identical; only `run.commit` differs (`3ad159d` → `a074dc0`). Cite score 0.672, integrity 0. |
| The node's command | `uv run pytest packages/debate_core/tests -k "cite or citation"` (as `.venv/bin/python -m pytest … -n auto` under `hard_stop.py 115`) | 1445 passed, 2 xfailed in 50.4 s |
| The cite eval and the guard | `tests/evals/cites` and `test_structured_output.py`, under `hard_stop.py 115` | 164 passed in 13.4 s |
| The setting and `cut` | `test_cite_choose_version_setting.py` and debate_cli's `test_cut_command.py`, under `hard_stop.py 115` | 71 passed in 5.2 s |
| No cassette exists yet | `ls ~/.debate-intelligence/t20-cite-choose` | no such folder |

A repaired answer now prints one WARNING line, "structured output failed validation and was repaired"
(v1-e08-t32), where it printed two lines before. The block's description of a successful run says so.

### Today's spend, read from dev's usage log

`env DEBATE_ENV=dev debate-research --json usage` reads `~/.debate-research/dev/usage/` locally. On
Thursday 2026-12-17 it showed:

* **00:37 CST:** $2.40 in 80 calls, all of them t17's Day 1: card.select on Sonnet 5.5, card.markup
  and model.repair on Sonnet 4.6. `guided-sample-1` started at 00:27 and `baseline-sample-1` at 00:36,
  under `~/.debate-intelligence/t17-type-guidance-synced/`.
* **A few minutes later:** $3.25 spent, with $6.75 left of the day and of the month's accrued allowance,
  and t17's baseline sample still running.

| | Expected | Cap |
|---|---|---|
| t17's Day 1, both samples (t17's report: $1.57 + $1.99 on the first Day 1) | about $3.55 | $6 (two `--max-cost 3`) |
| This dev block, 20 calls of about 1,500 tokens in and up to 300 out at Haiku 4.5's prices | about $0.06 | $0.50 |
| **The day** | **about $3.6** | **$6.50**, under dev's $10 |

### The operator's dev recording block (today, after t17's Day 1)

**Run it after t17's Day 1 block has printed both of its `record exit=` lines.** It costs about $0.06,
capped at $0.50, and takes about 1 to 2 minutes. Use a new terminal, with this task's worktree recreated
by `scripts/task resume`, and run it today, Thursday.

It stops before any call in each of these cases:
* on a Wednesday;
* when a `DEBATE_` override is set in the shell;
* while a card-span recording (t17's) is still running;
* when the dev report of `cite.choose` 1.0.0 already exists (dev is recorded once);
* without a dev Bedrock session;
* when dev's usage cannot be read, or less than $0.50 is left of the day or of the month's accrued
  allowance.

The usage read sets `DEBATE_ENV=dev` for that one command only.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t20-cite-accuracy-measured-and-quals-written
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif pgrep -f run_card_span_eval.py >/dev/null; then echo "STOP: a card-span recording (t17's) is still running; wait for its record exit= lines"; elif [ -e tests/evals/baselines/cites/cite.choose-1.0.0__dev.json ]; then echo "STOP: the dev split of cite.choose 1.0.0 is already recorded"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif ! env DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json, sys; d = json.load(sys.stdin)["data"]; day = d["totals"]["estimated_cost_usd"] or 0; left = min(d["limits"]["daily_remaining_usd"], d["limits"]["accrued_remaining_usd"]); print(f"dev usage: {day:.2f} USD spent today; {left:.2f} USD left of the day and of the month accrued"); sys.exit(0 if left >= 0.5 else 1)'; then echo "STOP: dev usage could not be read, or under 0.50 USD is left of the day or the month"; else uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.0.0 --split dev --choose 1.0.0 --model-mode record --max-cost 0.5; echo "record exit=$?"; fi
```

**What success looks like,** in order:
* a `dev usage:` line;
* perhaps a few WARNING lines, "structured output failed validation and was repaired", one for each
  answer a repair saved (normal);
* three figure lines: the first begins `cite.choose-1.0.0__dev: cite score`, and the next two are
  indented `dev:` and `held-out:` lines;
* a `report:` line;
* `record exit=0`.

A line "cite.choose fell open; the cite keeps its harvested values" means one answer was refused even
after its repair. That card is scored as harvested and counted; the run goes on.

* `exit=1`: a model-written field shows as verified, or does not name its prompt. Paste the lines.
* `exit=2`: the run stopped before scoring, and the line above it says why. No report is written.
  A call the budget refused is one such stop.

**Paste back:**
* the `dev usage:` line;
* the three figure lines;
* the `record exit=` line;
* how many `fell open` lines there were, if any.

Never paste the detail file. Leave the report where it is written,
`tests/evals/baselines/cites/cite.choose-1.0.0__dev.json`. The cassettes go to
`~/.debate-intelligence/t20-cite-choose`, outside every checkout.

**Then the session, offline:**
* replays the dev split from the cassettes, to check the recording reproduces;
* reads `cite.choose`'s spend from dev's usage log;
* applies the bar below, and writes the held-out block only if dev clears it.

### When dev's result warrants held-out

The rule in ac2 is judged on all 30 cards against the baseline. Before that, held-out is read once per
prompt version, so it is recorded only for a prompt dev shows working. The bar is judged on the 20 dev
cards, paired by card, against the deterministic arm on the same cards: the same code without
`cite.choose`. That arm's dev figures are cite score 0.691, quals 0.118, and quals present on 3 of 20.
Held-out is recorded only if all four hold:

1. the recording exits 0, so every integrity count is 0;
2. quals are present on more than 3 of the 20 dev cards;
3. the dev cite score is above 0.691;
4. no field's dev mean falls more than 0.02 below the deterministic arm's (author 0.733, date 0.900,
   title 0.952, publication 0.750, quals 0.118).

These are ac2's (a) to (d) applied to dev alone, against the arm that already holds htmldate. If dev
clears the bar, the held-out block (about $0.03, capped at $0.25) is written here, one block at a time,
and can run the same day within the $10. If dev misses the bar, no held-out is recorded: the session
records dev's result in docs/data, and the PM decides on a 1.0.1, with Sonnet 5.5 among the options
(Q7). `config/profiles/dev.toml` is set only after ac2's rule passes on all 30, as before.

### Checks run on 2026-12-17

On this branch at `a074dc0`, with this section the only change.

| Check | Command | Result |
|---|---|---|
| The affected set, to the end | `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | ran to the end: 32 test files, **1 failed, 1928 passed** in 63.9 s (pytest exit 1 after 65 s); slow tier: none of the selected files holds a slow test this run takes. The one failure is this report's empty PM review, explained below. |
| The checks in the section above | as listed there | all as listed |
| Docs | `check_command_blocks.py`, `check_links.py` | no `#` comments in 795 blocks in 306 files, this report included (`--base origin/dev`); 4359 links and anchors in 783 files |
| Specs | `uv run scripts/validate_specs.py` | OK: 740 files, 41 epics, 677 tasks, 22 releases |

**What the affected set covers.** For a change to this report alone it selects 32 of 870 test
files (3.7%): `tests/architecture`, `tests/specs`, the docs and scripts checks, and the CLI's wiring
tests. None reaches the cite code. That code is unchanged since t20's merge, and it was checked
above by the node's command and the cite tests. Ruff, pyright and lint-imports were not run, because
no code changed.

**The one failure, `test_task_restart.py::test_an_existing_accepted_report_still_reads_accepted[v1-e09-t20-cite-accuracy-measured-and-quals-written]`,
is this report's empty PM review, and the PM's verdict clears it.**
* The test takes every report whose first `**Verdict:**` line is ACCEPTED, and requires it to read
  ACCEPTED by today's rule, which reads the last verdict.
* This report's first review is ACCEPTED (2026-12-16). Its last is the new, empty one the brief requires,
  so it reads PENDING.
* Shown with `task_helper.report_verdict`: PENDING as committed, ACCEPTED with the last review's
  verdict filled in.
* Rerun by name (`-n 0` under `hard_stop.py 115`): `1 failed, 459 passed`, the same single case.

It is the same for any resumed report while its new review is pending. `scripts/task pr` opens no pull
request until that last verdict is ACCEPTED, so the pull request's `ci` reads it passing. The test is
outside this task's packages, so it is not changed here.

### Acceptance criteria, 2026-12-17

| Criterion | Status | Evidence |
|---|---|---|
| ac1 | PASS (2026-12-16, unchanged) | The deterministic arm's report reproduces from today's dev, as above. The baseline's committed report is not re-run: its code is the pre-t20 pipeline. |
| ac2 | PASS | Both splits recorded by the operator, all 30 replayed, `--compare` against the baseline: "ac2's rule passes", +0.113 [+0.064, +0.164], quals on 4 → 18 cards, integrity 0, every model-written quals `model` and unverified ([the result](#held-out-recorded-2026-12-17-ac2s-rule-passes-and-devs-cut-asks-citechoose-100)). |
| Node: `uv run pytest packages/debate_core/tests -k "cite or citation"` | PASS | 1445 passed, 2 xfailed |

The Goal stays `InProgress`.

### For the PM, 2026-12-17

Updated after both recordings. The held-out bar in the first version of this relay was applied as
written: dev cleared it, and held-out was recorded. One question is left, and it blocks nothing.
Paste-ready:

```text
v1-e09-t20, resumed 2026-12-17 (after both recordings; ac2's rule passes)

1. run.repair_schemas for the cite eval. A cite run does not write it (t23 added it to the card-span
   eval only). CiteChoice's schema is unchanged since t20 first merged (SHA-256 b3327e22... on both),
   and a later change stops a replay with exit 2 rather than mis-scoring it. 11 of the 30 recorded
   answers were repaired, so the committed cite.choose reports do depend on it.
  A (recommended): a follow-up: the cite report gains run.repair_schemas test-first, and the three
     committed cite.choose-1.0.0 reports get it by replay, as t23 did for its 15. Nothing waits on it.
  B: this task, before its pull request (tests/evals/cites and run_cite_eval.py; one more round).
  C: leave the cite eval without it.

For information, no question:
* cite.choose 1.0.0 is still a draft. Releasing and locking it is yours (Deviation 8); prod never asks
  it until config/promoted.yaml pins it.
* Deviation 3's exposure is named again in the report before the dev setting merges, as asked.
* The repair rate (11 of 30) is where a 1.0.1 would start, if you want one.
```

### Dev recorded, 2026-12-17: the result, and the held-out block

**The operator ran the dev block after t17's Day 1.** Before it, dev's usage showed $3.57 spent
today and $6.43 left. Eight answers printed "structured output failed validation and was repaired",
and none fell open. It ended `record exit=0`:

```text
cite.choose-1.0.0__dev: cite score 0.773 (author 0.883, date 0.900, title 0.952, publication 0.750, quals 0.382) on 20 cards; first author right on 18, quals on 14; integrity 0
```

**Checked offline by the session:**

| Check | Command | Result |
|---|---|---|
| The recording replays | `run_cite_eval.py --arm cite.choose-1.0.0 --split dev --choose 1.0.0` (replay) into scratch folders, compared key by key with the recorded report | `format`, `cards`, `summary`, `by_split` identical; `run.choose` identical but for `model_mode`. Integrity 0. |
| What the model did | the report's `run.choose` | Every answer came from `anthropic.claude-haiku-4-5-20251001-v1:0`. Nothing fell open. The model changed quals (`author_credentials`) on 13 cards and authors on 4. |
| Paired, against the deterministic arm on the same 20 cards | `run_cite_eval.py --arm deterministic --split dev` (scratch), then `--compare` it with `cite.choose-1.0.0__dev.json` | cite score (each card's own) 0.710 → 0.785, **+0.075 [+0.027, +0.130]**; author **+0.150 [+0.017, +0.300]**; date, title and publication +0.000; quals **+0.265 [+0.059, +0.471]** on 17 cards; quals present on **3 → 14** cards; `--compare` exit 0 |
| The spend | `env DEBATE_ENV=dev debate-research --json usage`, the Haiku rows | `cite.choose` 20 calls, $0.0574; `model.repair` 8 calls, $0.0368: **$0.094**, under the $0.50 cap. The day: $3.66, $6.34 left. |

**The bar for held-out is cleared on all four:**
1. exit 0, integrity 0;
2. quals on 14 of 20 cards, against 3;
3. dev cite score 0.773, against 0.691;
4. no field falls: author 0.733 → 0.883, quals 0.118 → 0.382, and date, title and publication unchanged.

That is not ac2 itself, which is judged on all 30 cards against the baseline.

**Two things to know before held-out:**
* **8 of the 20 answers needed a repair (40%).** Every repair was saved. The spend was $0.094 against
  the $0.06 estimate, which counted a repair on about one call in five. Why the first answers failed
  is in the detail file on this machine, and is read before a 1.0.1, if one comes.
* **The prompt is unchanged since dev.** Held-out is recorded once, on the same draft 1.0.0, and read once.

**The held-out block: 10 cards, about $0.05 (cap $0.25), about a minute.** At dev's rate it is about
$0.0047 a card. Run it from the same worktree, today or on any day but a Wednesday. It records into the
same cassette root.

It stops before any call in each of these cases:
* on a Wednesday;
* when a `DEBATE_` override is set;
* while a card-span recording is running;
* when the dev report is missing (dev comes first);
* when the held-out report already exists (held-out is recorded once);
* without a dev Bedrock session;
* when less than $0.25 is left of the day or of the month's accrued allowance.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t20-cite-accuracy-measured-and-quals-written
if [ "$(date +%u)" = 3 ]; then echo "STOP: no recording on a Wednesday"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'; elif pgrep -f run_card_span_eval.py >/dev/null; then echo "STOP: a card-span recording is still running; wait for its record exit= lines"; elif [ ! -e tests/evals/baselines/cites/cite.choose-1.0.0__dev.json ]; then echo "STOP: the dev report of cite.choose 1.0.0 is missing; dev is recorded first"; elif [ -e tests/evals/baselines/cites/cite.choose-1.0.0__held-out.json ]; then echo "STOP: the held-out split of cite.choose 1.0.0 is already recorded"; elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"; elif ! env DEBATE_ENV=dev uv run --frozen debate-research --json usage | python3 -I -c 'import json, sys; d = json.load(sys.stdin)["data"]; day = d["totals"]["estimated_cost_usd"] or 0; left = min(d["limits"]["daily_remaining_usd"], d["limits"]["accrued_remaining_usd"]); print(f"dev usage: {day:.2f} USD spent today; {left:.2f} USD left of the day and of the month accrued"); sys.exit(0 if left >= 0.25 else 1)'; then echo "STOP: dev usage could not be read, or under 0.25 USD is left of the day or the month"; else uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.0.0 --split held-out --choose 1.0.0 --model-mode record --max-cost 0.25; echo "record exit=$?"; fi
```

**What success looks like,** in order:
* a `dev usage:` line;
* perhaps a few "was repaired" warnings;
* two figure lines: the first begins `cite.choose-1.0.0__held-out: cite score`, the second is an indented
  `held-out:` line;
* a `report:` line;
* `record exit=0`.

`exit=1` and `exit=2` mean what they meant for dev.

**Paste back** the `dev usage:` line, both figure lines, the `record exit=` line, and how many `fell
open` lines there were, if any.

**Then the session, offline:**
1. replays all 30 cards into `cite.choose-1.0.0__all.json` and commits it;
2. runs `--compare tests/evals/baselines/cites/baseline__all.json tests/evals/baselines/cites/cite.choose-1.0.0__all.json`, which applies ac2's rule;
3. records the result and the spend in `docs/data/cite-accuracy.md`.

Only if the rule passes does it set `cite_choose_version = "1.0.0"` in `config/profiles/dev.toml`,
naming Deviation 3's exposure again as the PM's review of 2026-12-16 asked. The prompt's release and
lock stay the PM's call.

**Committed now:** `tests/evals/baselines/cites/cite.choose-1.0.0__dev.json`, the recorded report.
It holds scores, sources and counts only. Its `run.commit` is this branch's `14e8ffa`.
With it committed, `tests/evals/cites` and `tests/evals/card_spans` pass: 435 passed in 8.6 s, under
`hard_stop.py 115`.

### Held-out recorded, 2026-12-17: ac2's rule passes, and dev's cut asks `cite.choose` 1.0.0

**The operator ran the held-out block.** Before it, dev's usage showed $3.66 spent today and $6.34
left. Three answers printed "was repaired", and none fell open. It ended `record exit=0`:

```text
cite.choose-1.0.0__held-out: cite score 0.701 (author 0.700, date 0.900, title 0.874, publication 0.700, quals 0.333) on 10 cards; first author right on 7, quals on 4; integrity 0
```

pypdf also printed four "fontTools is required to fully parse the encoding of a CFF Type1 font"
warnings for one held-out PDF. The replay prints the same four, and its report is identical to the
recording, so they change nothing the eval reads.

**Checked offline, then committed:**

| Check | Command | Result |
|---|---|---|
| Held-out replays | `run_cite_eval.py --arm cite.choose-1.0.0 --split held-out --choose 1.0.0` (replay) into scratch folders, compared with the recorded report | exit 0; `format`, `cards`, `summary`, `by_split` identical. `run.choose`: Haiku 4.5, nothing fell open, quals changed on 4 cards. |
| All 30, replayed | `run_cite_eval.py --arm cite.choose-1.0.0 --split all --choose 1.0.0` | exit 0: cite score **0.749** (author 0.822, date 0.900, title 0.926, publication 0.733, quals 0.365); first author right on 25, quals on 18; integrity 0. Committed as `cite.choose-1.0.0__all.json` (`2975561`). |
| **ac2's rule** | `run_cite_eval.py --compare tests/evals/baselines/cites/baseline__all.json tests/evals/baselines/cites/cite.choose-1.0.0__all.json` | **"ac2's rule passes"**, exit 0. Cite score 0.648 → 0.761, **+0.113 [+0.064, +0.164]** on 30 cards. Author +0.133 [+0.033, +0.256], date +0.117 [+0.017, +0.233], title +0.056 [+0.000, +0.146], publication 0, quals +0.288 [+0.135, +0.462] on 26. Quals present on **4 → 18** cards. |
| Held-out beside it | the same comparison on the 10 held-out cards of each report | against the baseline: +0.140 [+0.060, +0.220]. Against the deterministic arm: +0.060 [+0.000, +0.120], quals the only gain. Quals present 1 → 4. `--compare`'s "quals present" line reads the whole report's summary, so on these cut-down copies it prints 4 → 18; the held-out figure is `by_split`'s. |
| The model's own share | `--compare` of `deterministic__all.json` with `cite.choose-1.0.0__all.json` | +0.070 [+0.032, +0.113] on 30 cards; author +0.100 [+0.011, +0.211]; quals +0.288; date, title and publication 0 |
| Card by card | each report's `cards`, deterministic against `cite.choose` | No card's field score falls. Authors changed on 4 cards. Quals changed on 17: 10 hit the gold, 5 miss it, 2 have no gold. 11 cards whose gold has quals still have none ([docs/data](../data/cite-accuracy.md#citechoose-100-recorded-ac2s-rule-passes)). |
| Spend | `env DEBATE_ENV=dev debate-research --json usage`, the Haiku rows | `cite.choose` 30 calls, $0.0876; `model.repair` 11 calls, $0.0495. **$0.137 for both recordings**: dev $0.094, held-out $0.043. About $0.0046 a card. Dev's day stood at $3.70 after both, t17's Day 1 included. |

**Quals are always flagged unverified,** the second half of ac2. Every one of the 17 cards whose quals
the model wrote carries quals with source `model` and `verified: false`, and every integrity count is 0.
On three of them (`ld-011`, `ld-013`, `ld-016`) the rules had harvested quals and marked them verified,
and the model's rewrite took the mark away, as Q6 A rules. `author_credentials` is not a required
field, so no card's status changes.

**A repair rate to note.** 11 of 30 answers needed a repair (dev 8 of 20, held-out 3 of 10), against
the one in five the estimate assumed, and every repair saved its answer. It doubles the calls on those
cards and is where a 1.0.1 would start. It is not ac2's question.

**The setting, as Q8 A rules: `cite_choose_version = "1.0.0"` in `config/profiles/dev.toml` (`a8375a7`).**
* `test_cite_choose_version_setting.py`'s "every profile leaves it unset" became two tests: dev asks
  1.0.0, and prod and test leave it unset. Shown red first against the unset profile:
  `1 failed, 7 passed`, failing on `assert None == '1.0.0'`. Then green.
* With the profile set, these pass: that file, `test_card_select_version_setting.py`,
  `test_settings_environments.py`, `tests/evals/card_spans/test_dev_routing.py`, `test_factory.py` and
  debate_cli's `test_cut_command.py`. 154 passed in 14.7 s under `hard_stop.py 115`.
* ruff format and check, and pyright on the changed test file: clean, 0 errors.
* Prod's settings still refuse the setting, as before.

**Deviation 3's exposure, named again, as the PM's review of 2026-12-16 asked before the setting is
set in dev.** Once this merges into `dev`, every card a dev build cuts asks `cite.choose`. Its cite then
carries the source `model` on any field the model changed: quals on most cards, an author on some.
* A build from before v1-e09-t20's first merge into `dev` (`55adfea`, 2026-12-16) does not know the value
  `model`. It refuses such a card, or a DOCX manifest carrying one, whole.
* Friday's promotion (v1-e09-t29) merges `dev` into `main`, and `dev` already holds `55adfea`. t29's
  ruling holds t17 and t20 until after Friday's validate-dev reading. So by the time this setting can
  reach `dev`, `main`'s builds know the value too.
* What stays exposed is any installed build older than `55adfea`: a tester's dev install not yet
  updated, or a prod install not yet moved to the promoted build. Either refuses a dev cut file that
  carries `model`.
* This rests on t29's runbook as written on 2026-12-17. If the promotion moves to Tuesday 12-22
  (t29's fallback), this branch waits with it.

**What a dev cut costs now:** one more call a card, about $0.005 with repairs at today's rate, beside
card.select and card.markup's $0.05 or so.

**Left to the PM, outside ac2:** releasing and locking the prompt (Deviation 8). Until then it stays a
draft, and `config/promoted.yaml` pins no version of it, so prod never asks it.

### Checks on the final tree, 2026-12-17

On this branch at `bfe0f1c`: the three `cite.choose` reports, docs/data, the dev profile line and its
test. After that only this report changed.

| Check | Command | Result |
|---|---|---|
| The affected set, first run | `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 287 of 870 test files (33.0%), because the profile change reaches every test that loads dev's profile. 8,925 tests on 11 workers. **Stopped at the 600-second bound** (exit 124) at about 99%, with the slow tier not begun. The machine's load rose from 25 to 41 during it, from other work. One `F` at about 77%, unnamed because the run was stopped. |
| The affected set, run again once the load fell to 9 | the same command | **1 failed, 8922 passed, 2 xfailed** in 563.6 s: the main tier ran to the end. The one failure is `test_task_restart.py::test_an_existing_accepted_report_still_reads_accepted[v1-e09-t20-…]`, this report's empty PM review, [as above](#checks-run-on-2026-12-17). The slow tier began with about 35 s left and was stopped at 600 s. |
| The slow tier, alone | `affected_tests.run_slow_tests` over the same 287 files, from a scratch driver, under `hard_stop.py 600` | 2 test files; **1 passed** in 18.8 s; pytest exit 0. |
| The setting's tests | `test_cite_choose_version_setting.py` against the unset profile, then the set one | red `1 failed, 7 passed` (`assert None == '1.0.0'`), then green; 154 passed with its neighbours |
| Format, lint, types | `ruff format`, `ruff check`, `pyright` on the changed test file | unchanged, all passed, 0 errors. No other Python changed. |
| Docs | `check_command_blocks.py --base origin/dev`, `check_links.py`, after this report's last edit | no `#` comments in 796 blocks in 306 files; 4363 links and anchors in 783 files |
| Specs | `uv run scripts/task_helper.py set-phase v1-e09-t20-cite-accuracy-measured-and-quals-written Succeeded`, then `uv run scripts/validate_specs.py` | OK: 740 files, 41 epics, 677 tasks, 22 releases |

**Two departures from agreement 10, both forced by the bound:**
* The affected set ran twice, not once. The first run was stopped by the bound under another session's
  load, and it could not name its one failure.
* The slow tier ran apart from the main tier. Together the two need about 585 s, so in one run the
  slow tier was the part the bound cut.

Every test the set selects has now run to the end. The only failure is the one the PM's verdict
clears.

### Acceptance criteria, final

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cite metric scores each field on the golden cards by tests shown failing first, and the current pipeline's score is recorded in docs/data | PASS | 2026-12-16, unchanged; the deterministic arm's report reproduces from today's dev |
| ac2: htmldate dates and model-written quals raise the metric on dev, by the paired comparison (operator records), with quals always flagged unverified | **PASS** | `--compare baseline__all.json cite.choose-1.0.0__all.json`: "ac2's rule passes", exit 0. Cite score +0.113 [+0.064, +0.164] on 30 cards (held-out beside it: +0.140 [+0.060, +0.220]). Date +0.117 (htmldate's share). Quals +0.288 [+0.135, +0.462]. Quals present 4 → 18. No field falls, integrity 0. All 17 model-written quals have source `model`, unverified. Recorded in [docs/data](../data/cite-accuracy.md#citechoose-100-recorded-ac2s-rule-passes). The dev setting is on, as Q8 A rules. |
| Node: `uv run pytest packages/debate_core/tests -k "cite or citation"` | PASS | 1445 passed, 2 xfailed, before the setting and again after it (16.8 s) |

**The Goal is `Succeeded`.** Every criterion has passed, and no criterion waits on a recording, a
device or a sign-off. Releasing the prompt is the PM's own call, outside the criteria (Deviation 8).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* ac1 and ac2 PASS: --compare baseline__all vs cite.choose-1.0.0__all, "ac2's rule passes", +0.113
  [+0.064, +0.164]; quals present 4 -> 18; no field falls; integrity 0; all 17 model-written quals
  source model, unverified. Node passes (1445 passed, 2 xfailed).
* Dev setting cite_choose_version = "1.0.0" accepted per Q8 A, with Deviation 3's exposure as restated.
  The branch merges only after Friday's promotion (v1-e09-t29) validate-dev reading.
* Q1 (resumed): A. Follow-up for the next PM batch: the cite report gains run.repair_schemas
  test-first; the three committed cite.choose-1.0.0 reports get it by replay.
* The prompt stays a draft (Deviation 8); release/lock and a 1.0.1 aimed at the repair rate (11 of 30)
  are deferred to the PM.
* The two departures from agreement 10 (two affected-set runs; slow tier run apart) accepted; every
  selected test has run to the end.
* Commit. Don't push or open a PR.
