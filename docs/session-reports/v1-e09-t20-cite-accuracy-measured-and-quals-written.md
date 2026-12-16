# Session report: v1-e09-t20-cite-accuracy-measured-and-quals-written

| | |
|---|---|
| Task | `v1-e09-t20-cite-accuracy-measured-and-quals-written` — Cite accuracy is measured, dates come from htmldate, and quals are written from the author's bio |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t20-cite-accuracy-measured-and-quals-written.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t20-cite-accuracy-measured-and-quals-written.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t20-cite-accuracy-measured-and-quals-written` |
| Session status | PROPOSAL: waiting for the PM's rulings and the coach's answers. Nothing is built; the Goal stays `InProgress` |

## Summary

This is the proposal the task starts with. No code, test, prompt or fixture has changed, and no model
was called. Everything below comes from reading the repository and from one read-only offline
measurement on the operator's Mac (method in [What was measured](#what-was-measured-for-it)).

**What the measurement says.** Today's cite was scored against a draft gold that I wrote by hand from
each team cite. That gold is not confirmed by the coach yet, so every figure is provisional:

* author 0.66 (first author right on 20 of 30 cards), date 0.78, title 0.86, publication 0.73;
* quals 0.08: the cite has quals on 4 of 30 cards, and the team wrote quals on 25;
* an equal-weight cite score of 0.62.

**The proposal:**

* **A cite metric** over a hand-written, coach-confirmed gold file. Each of the five fields is scored
  per card, with stated rules for name order, date precision and near-misses.
* **htmldate as a date of last resort** on HTML pages. On these pages it fills 2 of 3 missing dates,
  agrees with all 24 dates the page already states, and gives no wrong date. PDFs get their own date
  candidates, because htmldate reads only HTML.
* **One model call per cut card, `cite.choose` 1.0.0, on `high_volume` (Haiku 4.5).** It answers only
  candidate numbers and offsets into the page's own byline and bio text, never free text. Every field
  it changes is unverified.
* **Recording costs pennies.** About $0.10 for the dev split and $0.05 for held-out, each capped at
  $1, which leaves t17's share of dev's $10 a day intact.

**What to look at first:**

1. [Q1](#questions-for-the-pm): 14 of the 31 committed golden cites still end in what look like
   debaters' names or initials, in `expected.json` and `team-card.docx`. The repository is public.
   This is outside this task; it needs a decision now.
2. Q5 and Q6: how a field a model touched is recorded. It is never verified either way. The choice
   is between a new source value (a change to the published card schema) and the existing
   `heuristic`.
3. Q8, scope: any change to what `cut` produces needs `debate_cli`'s container. That file is outside
   this task's packages.

## Proposal for the PM's ruling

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

## Questions for the PM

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

## Questions for the coach (quals style)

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
| `cite-accuracy-measured-and-quals-written` (Cites measured) | Not started | Waiting for the rulings above |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the cite metric scores each field on the golden cards by tests shown failing first, and the current pipeline's score is recorded in docs/data | NOT RUN | Proposal stage. The provisional offline estimate above (cite score 0.623) is against an unconfirmed draft gold and is not the recorded score. |
| ac2: htmldate dates and model-written quals raise the metric on dev by the paired comparison (operator records), quals always flagged unverified | NOT RUN | Proposal stage; needs the operator's recordings |
| Node: `uv run pytest packages/debate_core/tests -k "cite or citation"` | NOT RUN | Proposal stage |

## Files changed

* `docs/session-reports/v1-e09-t20-cite-accuracy-measured-and-quals-written.md`: this proposal.

## Deviations from the spec

None yet. Q8 asks for the scope the proposal needs beyond `constraints.packages`.

## Decisions and assumptions

* **The measurement read the local snapshot copies read-only**, in seconds, with no model and no
  network, as t15's accepted Deviation 2 did. Its script and draft gold stayed in the scratchpad, and
  its figures are provisional until the coach confirms the gold.
* **Title and publication are left to deterministic rules.** The spec's model step chooses authors
  and dates and writes quals. Publication misses stay measured, as the PDFs, the non-Latin site name
  and the missing `og:site_name` do. They are a candidate for a later step.
* **The source research file `platform/card-cutting-accuracy-research.md` is not in the repository.**
  The operator gave its finding in the task prompt, and the measurement above confirms each part:
  * cites are built without a model and never measured;
  * the golden cites are typed by hand;
  * most news and think-tank cites lack quals;
  * PDFs get no date.

## Operator follow-ups

None yet. The recording blocks come after the build (section 5 gives their plan and costs).

## Follow-up work

* **Q1, the cutter marks in 14 committed golden cites**, belongs to an E09 fix of
  `import_golden_card.py`'s scrub.
* **Publication** on non-Latin site names, re-hosted pages and pages with no `og:site_name` (`ld-013`,
  `ld-017`, `pf-024`, `pf-033`, `pf-035`).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
