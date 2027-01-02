<!-- docs-index: How accurate the platform's cites are on the golden cards, field by field (author, date, title, publication, quals), today and after each change (v1-e09-t20) -->
# Cite accuracy on the golden cards

Recorded by `v1-e09-t20-cite-accuracy-measured-and-quals-written`. Every figure comes from
`scripts/run_cite_eval.py`, which cites each golden card with the platform's own `CitationService`, from
its snapshot copy on the operator's Mac. That is how `debate-research cut` cites one. Crossref answers
only from the local DOI cache, so the eval fetches nothing. The committed reports hold scores and field
sources only, in `tests/evals/baselines/cites/`.

## The metric

The coach confirmed the gold on 2026-12-15 (`tests/evals/cites/cite_gold.json`). It has one entry per
golden case, 31 cases on 30 cards, written by hand from the team cites. The scoring is in
`tests/evals/cites/metrics.py`, under the PM's ruling of 2026-12-15 (Q2, Q3). Every score is per card
and per field, between 0 and 1. Text is compared after folding accents, case, punctuation and HTML
entities.

| Field | Score |
|---|---|
| author | F1 over surnames. Name order, initials and titles do not count. An organization matches at a word F1 of 0.8 or more against its name or an alias. |
| date | 1 when the cite's printed day agrees at the gold's precision. 0.5 when the year is right but the month or day is wrong or missing. 0 for the wrong year or no date. |
| title | Word F1. |
| publication | 1 when the cite's publication is the gold's or an alias, a leading "the" aside. Otherwise 0. |
| quals | The share of the gold's key phrases found in the quals. A card whose gold has no quals is left out. |

**The cite score** is the mean of the five field means. Beside it, the report counts:

* the cards whose first author is right;
* the cards whose title is exact;
* the cards with quals.

It also has three integrity counts that must be 0:

* a field a model chose or wrote shown as verified;
* such a field whose `raw` does not name its prompt;
* quals a model wrote whose named page does not state them (`v1-e09-t42`).

**The gold has changed since, on 2026-12-25, by the coach's rulings.** ld-017 accepts "staff reporter" as well as "staff
writer". ld-015 accepts "reporter" as well as "writer". The second set's case 02 takes the role its page states. None
of them changes a score of `v1-e09-t41`'s arm.

```sh
uv run scripts/run_cite_eval.py --arm baseline --split all
```

## Today's pipeline: the baseline

This is the pipeline as of `d560d0a`, before any change this task makes. The report is
`tests/evals/baselines/cites/baseline__all.json`.

| Cards | Cite score | Author | Date | Title | Publication | Quals | First author right | Quals present |
|---|---|---|---|---|---|---|---|---|
| all 30 | **0.630** | 0.689 | 0.783 | 0.869 | 0.733 | 0.077 (26 cards) | 21 | 4 |
| dev 20 | 0.669 | 0.733 | 0.825 | 0.917 | 0.750 | 0.118 | 15 | 3 |
| held-out 10 | 0.555 | 0.600 | 0.700 | 0.774 | 0.700 | 0.000 | 6 | 1 |

Every integrity count is 0, since no model takes part. The proposal's provisional 0.623 was scored
against a draft of the gold. The coach's confirmed gold moves it to 0.630.

### Where today's cite misses

* **No metadata at all: three PDFs and two pages** (ld-007, ld-009 and pf-014; pf-033 and pf-035).
  * The harvester reads no PDF metadata, so the three PDFs score 0 in every field.
  * pf-033 and pf-035 state neither an author nor a date in any form the harvester reads. They are
    left with only a title, read from the page's `<title>` or OpenGraph, with the author's or the
    site's name attached.
* **The wrong author candidate chosen** (ld-006, ld-017, pf-024, policy-002+016). In each, the page's
  JSON-LD names someone other than the writer:
  * ld-006: an editor;
  * ld-017: the paper's own name, in Chinese characters;
  * pf-024: a different person from the one the team cites;
  * policy-002+016: an account abbreviation.

  On ld-006 the right author is also among the harvested candidates.
* **An author missing:** pf-027's meta author tag holds both authors joined by ";", which is not split.
* **Dates:**
  * pf-004 states its date in no form the harvester reads, though htmldate finds it;
  * ld-013's JSON-LD date is two days before the date the team cites.
* **Publications:** ld-013, pf-033 and pf-035 state none the harvester reads. ld-017 and pf-024 state one
  that is not the gold's.
* **Titles** lose a little where the page's title carries a site name or a subtitle the team's does
  not, or the reverse: pf-010, pf-021, policy-015, pf-033 and pf-035.
* **Quals:** 4 cards of 30 have any. Three come from JSON-LD job titles (ld-011, ld-013, pf-010) and one
  from an author bio (ld-016). ld-011 and pf-010 have quals but no quals key in the gold, so of the 26
  cards scored on quals, 24 have none.

### Per card

Scores, then each field's source; `*` marks a verified field.

| Card | Split | Author | Date | Title | Publication | Quals | Cite score | Sources |
|---|---|---|---|---|---|---|---|---|
| ld-003 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| ld-006 | dev | 0 | 1 | 1 | 1 | 0 | 0.60 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| ld-007 | held-out | 0 | 0 | 0 | 0 | 0 | 0.00 | all missing (PDF) |
| ld-009 | dev | 0 | 0 | 0 | 0 | none | 0.00 | all missing (PDF) |
| ld-011 | held-out | 1 | 1 | 1 | 1 | none | 1.00 | json_ld\* json_ld\* json_ld\* opengraph\* json_ld\* |
| ld-013 | dev | 1 | 0.5 | 1 | 0 | 1 | 0.70 | json_ld\* json_ld\* json_ld\* missing json_ld\* |
| ld-015 | held-out | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| ld-016 | dev | 1 | 1 | 1 | 1 | 1 | 1.00 | byline\* json_ld\* json_ld\* opengraph\* byline\* |
| ld-017 | dev | 0 | 1 | 1 | 0 | 0 | 0.40 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| pf-001 | held-out | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| pf-003 | held-out | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-004 | dev | 1 | 0 | 1 | 1 | 0 | 0.60 | byline\* missing opengraph\* opengraph\* missing |
| pf-008 | dev | 1 | 1 | 1 | 1 | none | 1.00 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-010 | dev | 1 | 1 | 0.95 | 1 | none | 0.99 | json_ld\* json_ld\* json_ld\* json_ld\* json_ld\* |
| pf-011 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-014 | held-out | 0 | 0 | 0 | 0 | 0 | 0.00 | all missing (PDF) |
| pf-021 | held-out | 1 | 1 | 0.97 | 1 | 0 | 0.79 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-022 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-024 | dev | 0 | 1 | 1 | 0 | 0 | 0.40 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| pf-026 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | meta_tag\* json_ld\* json_ld\* opengraph\* missing |
| pf-027 | dev | 0.67 | 1 | 1 | 1 | 0 | 0.73 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| pf-033 | dev | 0 | 0 | 0.65 | 0 | 0 | 0.13 | missing missing heuristic missing missing |
| pf-035 | held-out | 0 | 0 | 0.77 | 0 | 0 | 0.15 | missing missing opengraph\* missing missing |
| policy-002+016 | held-out | 0 | 1 | 1 | 1 | 0 | 0.60 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| policy-003 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| policy-005 | held-out | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* opengraph\* missing |
| policy-006 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| policy-011 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| policy-014 | dev | 1 | 1 | 1 | 1 | 0 | 0.80 | json_ld\* json_ld\* json_ld\* json_ld\* missing |
| policy-015 | dev | 1 | 1 | 0.74 | 1 | 0 | 0.75 | json_ld\* json_ld\* json_ld\* opengraph\* missing |

pf-027's DOI is not in the local Crossref cache, so its lookup counts as failed, and its page's own
metadata stands. No other card states a DOI.

## The deterministic arm: htmldate, a PDF's metadata, month dates and harvester fixes

This is the pipeline as of `3ad159d`, wired into `cut`. No model takes part. The report is
`tests/evals/baselines/cites/deterministic__all.json`.

What changed:

* **htmldate** reads a web page's original date, with its fast search only and no date after the day
  the page was retrieved.
* **A PDF's document information** (`/Title`, `/Author`), the dates its first page states, and its
  creation month.
* **A year and month in a URL's path** (`/2022/02/`), at month precision.
* **Two harvester fixes:** a meta author tag naming several people with ";" names each, and JSON-LD's
  HTML entities are read as characters.

Every new candidate is a heuristic. It is never verified, and it is used only where the page states
nothing better.

| Cards | Cite score | Author | Date | Title | Publication | Quals | First author right | Quals present |
|---|---|---|---|---|---|---|---|---|
| all 30 | **0.672** | 0.722 | 0.900 | 0.926 | 0.733 | 0.077 | 22 | 4 |
| dev 20 | 0.691 | 0.733 | 0.900 | 0.952 | 0.750 | 0.118 | 15 | 3 |
| held-out 10 | 0.635 | 0.700 | 0.900 | 0.874 | 0.700 | 0.000 | 7 | 1 |

Every integrity count is 0.

**Paired against the baseline**, card by card on all 30, with t15's bootstrap by article (seed
20261215):

| Score | Baseline | Deterministic | Difference | 95% interval |
|---|---|---|---|---|
| cite score, each card's own | 0.648 | 0.691 | +0.043 | [+0.013, +0.083] |
| author | 0.689 | 0.722 | +0.033 | [+0.000, +0.100] |
| date | 0.783 | 0.900 | +0.117 | [+0.017, +0.233] |
| title | 0.869 | 0.926 | +0.056 | [+0.000, +0.146] |
| publication | 0.733 | 0.733 | 0 | [0, 0] |
| quals (26 cards) | 0.077 | 0.077 | 0 | [0, 0] |

The cite score compared card by card is each card's own mean, averaged over the cards. A card whose
gold has no quals averages four fields there. So it differs from the headline, which is the mean of
the five field means.

The cite score's rise is resolved: its interval excludes 0. ac2's rule is not met by this arm, because
quals are present on 4 cards, as in the baseline. Quals are the model step's work.

### What changed, card by card

| Card | Change | Where from |
|---|---|---|
| pf-004 | date 0 → 1 | htmldate |
| pf-035 | date 0 → 1 | htmldate |
| pf-014 | date 0 → 1, at month precision | the URL's `/2022/02/` (the first page states the same month) |
| ld-007 | author 0 → 1, title 0 → 1; the date stays 0 | `/Author`, `/Title`. The first page states January 2020 and the team cites 2021-01, the disagreement the proposal flagged. |
| ld-009 | date 0 → 0.5, title 0 → 0.69 | The first page's first month is March 2024, the gold February 2024. `/Title` carries the meeting's place and dates. |
| pf-008 | no score change | The title now prints an apostrophe, not `&#8217;`. |

Two cautions:

* **ld-009's cite now names a person as its author.** `/Author` names the file's maker, where the gold
  is the ILO. Its author score was 0 before and is 0 now, but the cite prints a wrong name. It is
  marked unverified, like every heuristic.
* **htmldate can take a modified date for a published one.** An invented page whose only metadata is
  `article:modified_time`, beside a visible date, got the modified date. It did not happen on the
  golden pages. Wherever both htmldate and an explicit source state a date, they agree.

The meta author split names pf-027's second author in a candidate. The JSON-LD's single author still
ranks above it, so the score does not change until a step chooses between them.


## The model step: `cite.choose` 1.0.0

The step was built and tested offline on 2026-12-16, and recorded by the operator on 2026-12-17: dev's
20 cards first, then held-out's 10 ([its result](#citechoose-100-recorded-ac2s-rule-passes)). Since
ac2's rule passed, `models.cite_choose_version` was set to `1.0.0` in `config/profiles/dev.toml`, so dev's `cut`
asks it for every cite. Prod refuses the setting. The prompt is a draft (`prompts/cite/choose.md`), so
prod's promotion manifest pins no version of it; its release and lock are the PM's.

**What one call is shown,** for a page the platform retrieved:

* the cite the rules chose, as author candidate 1 and date candidate 1, then every other author and date
  candidate the page, htmldate and a PDF's metadata state, each once, with its source;
* up to 8 numbered **regions** of the source, about 6,000 characters in all, cut by code: each byline,
  each author bio, a window of about 400 characters either side of the first place the page names each
  candidate's surname, and the last three paragraphs of the stored text (for a PDF, the first three as
  well).

**What it may answer,** and what the code refuses after one repair:

* another author candidate by number, or the authors' full names as a region writes them, each a whole
  run of words in the region it cites, with no digit;
* another date candidate by number, taken at that candidate's precision;
* for up to three person authors, quals of at most 30 words, a paraphrase of the role and institution
  the cited regions state (the coach's ruling). Every word with a capital letter or a digit must stand
  in a region the quals cite. No quals for an organization.

A field the answer changes has the source `model` and is never verified, and its `raw` names the prompt
version and the candidate or regions it came from. A field it leaves alone keeps its source and
verification. A refused answer, an unreachable model or a budget refusal leaves the harvested cite.

**Its size on the golden cards,** measured offline with a stand-in that agrees with every cite (which
leaves the score at the deterministic 0.672, as it must): every one of the 30 cards gets one call;
3 to 8 regions a call (median 4); prompts of 2,464 to 7,723 characters, 4,022 on average, about 1,000
tokens of text plus the tool's schema. Only 4 cards offer a second author candidate and 3 a third date,
so most of what the step can add is quals (present on 4 cards today) and names read from a region.

**Cost on Haiku 4.5** (dev's `high_volume` route, worked out at $0.001 in and $0.005 out per 1,000 tokens; the
price is $0.0011 and $0.0055 since 2026-12-31, so add 10%): about
1,500 input and up to 300 output tokens a call, so about $0.003, and $0.004 with a repair. About $0.06
for the 20 dev cards and $0.03 for the 10 held-out cards; the recording blocks cap them at $0.50 and
$0.25.

**How it is scored:** `scripts/run_cite_eval.py --choose 1.0.0` replays the operator's cassettes (kept
outside every checkout, since they hold page text), and `--compare` applies ac2's rule (the PM's Q10)
against the baseline: on all 30 cards the cite score rises with its paired interval above 0, no
field's mean falls by more than 0.02, every integrity count is 0, and quals are present on more cards.
Only then is the setting turned on in `config/profiles/dev.toml`.

### `cite.choose` 1.0.0, recorded: ac2's rule passes

The operator recorded dev's 20 cards, then held-out's 10, on Thursday 2026-12-17, on dev's
`high_volume` route: Haiku 4.5 on Bedrock (`anthropic.claude-haiku-4-5-20251001-v1:0`). Both ended
`record exit=0`. The session replayed each split from the cassettes, offline, and got reports identical
to the recorded ones. It then replayed all 30 into `tests/evals/baselines/cites/cite.choose-1.0.0__all.json`.
The split reports sit beside it: `cite.choose-1.0.0__dev.json` and `cite.choose-1.0.0__held-out.json`.

| Cards | Cite score | Author | Date | Title | Publication | Quals | First author right | Quals present |
|---|---|---|---|---|---|---|---|---|
| all 30 | **0.749** | 0.822 | 0.900 | 0.926 | 0.733 | 0.365 | 25 | 18 |
| dev 20 | 0.773 | 0.883 | 0.900 | 0.952 | 0.750 | 0.382 | 18 | 14 |
| held-out 10 | 0.701 | 0.700 | 0.900 | 0.874 | 0.700 | 0.333 | 7 | 4 |

Every integrity count is 0. Nothing fell open. The model changed quals on 17 cards and authors on 4.
Every field it changed has the source `model` and is unverified, every quals included.

**Paired against the baseline** (ac2's rule, Q10), card by card, with t15's bootstrap by article (seed
20261215):

| Score | All 30 | Held-out 10 |
|---|---|---|
| cite score, each card's own | 0.648 → 0.761, **+0.113 [+0.064, +0.164]** | 0.575 → 0.715, +0.140 [+0.060, +0.220] |
| author | +0.133 [+0.033, +0.256] | +0.100 [+0.000, +0.300] |
| date | +0.117 [+0.017, +0.233] | +0.200 [+0.000, +0.500] |
| title | +0.056 [+0.000, +0.146] | +0.100 [+0.000, +0.300] |
| publication | 0 | 0 |
| quals | +0.288 [+0.135, +0.462] on 26 cards | +0.333 [+0.000, +0.667] on 9 cards |
| quals present | 4 → 18 | 1 → 4 |

**ac2's rule passes on all 30 cards:**
* (a) the cite score rises with its interval above 0;
* (b) no field falls;
* (c) every integrity count is 0;
* (d) quals are present on 18 cards, against 4.

**The model step's own share, against the deterministic arm** (the same code without `cite.choose`):

| Score | All 30 | Dev 20 | Held-out 10 |
|---|---|---|---|
| cite score, each card's own | +0.070 [+0.032, +0.113] | +0.075 [+0.027, +0.130] | +0.060 [+0.000, +0.120] |
| author | +0.100 [+0.011, +0.211] | +0.150 [+0.017, +0.300] | 0 |
| quals | +0.288 [+0.135, +0.462] | +0.265 [+0.059, +0.471] | +0.333 [+0.000, +0.667] |
| date, title, publication | 0 | 0 | 0 |

On held-out alone the step's own gain is quals only, and its interval reaches 0. Ten cards are too few
to resolve it, as the proposal expected; Q10 judges all 30 for that reason. The date and title gains
over the baseline are the deterministic arm's (htmldate, a PDF's metadata, the harvester fixes).

**Card by card, against the deterministic arm.** No card's field score falls.
* **Authors, 4 cards.** The model reads the writer's name from a byline region on `ld-006`, `pf-024`
  and `pf-033`, where the rules had picked an editor or the site. On `pf-027` it adds the second author.
* **Quals, 17 cards:**
  * 10 hit the gold's key phrases. 8 had no quals before: `ld-003`, `ld-006`, `pf-003`, `pf-004`,
    `pf-021`, `pf-024`, `policy-005`, and `pf-011` at half. 2 had quals the rules harvested, which the
    model rewrote and which still score 1: `ld-013` and `ld-016`.
  * 5 get quals that miss the gold's phrases: `pf-026` (the gold's later role, C4), `pf-027`, `pf-033`,
    `policy-006` and `policy-011`.
  * 2 get quals where the gold has none, which are counted and not scored: `pf-008`, and `ld-011`,
    whose harvested quals the model rewrote.
  * **On the three rewritten cards the quals lose their verification.** On `ld-011`, `ld-013` and
    `ld-016` the rules had taken quals from JSON-LD or a byline, verified. The model's rewrite is
    `model`, unverified, as Q6 A rules for any field the model changes. `author_credentials` is not a
    required field, so no card's status changes.
  * 11 cards whose gold has quals still have none: `ld-007`, `ld-015`, `ld-017`, `pf-001`, `pf-014`,
    `pf-022`, `pf-035`, `policy-002`, `policy-003`, `policy-014` and `policy-015`. Among them are the
    three PDFs, and the four pages the proposal found with no key phrase near the author's name.

**Repairs.** 11 of 30 answers needed one: 8 of dev's 20 and 3 of held-out's 10. Every repair was
saved, and none fell open. The prompt's first answers fail its checks often enough to double the
calls on those cards, which is where a 1.0.1 would start.

**Spend,** from dev's usage log (`debate-research --json usage`):

| | Calls | Cost |
|---|---|---|
| dev, 20 cards | 20 `cite.choose`, 8 `model.repair` | $0.094 |
| held-out, 10 cards | 10 `cite.choose`, 3 `model.repair` | $0.043 |
| **both** | 30 and 11; 98,360 tokens in, 7,740 out | **$0.137** |

That is about $0.0046 a card, repairs included, against the $0.004 estimated. Dev's day, with
v1-e09-t17's Day 1 recorded first, stood at $3.70 of its $10 after both.

## Cites from the page that states them (`v1-e09-t41`)

This is the pipeline as of `2c1a298`. What changed:

* **An arXiv link**, in any form and on ar5iv too, takes its authors, title and date from the paper's
  abstract page. The publication is `arXiv:<id>` and the date is the first submission's. A journal the
  page names is not used, and no DOI is looked up. These fields can be verified.
* **The `cXenseParse:author` tag** outranks a page's JSON-LD for the authors, below Crossref.
* **A report PDF's first page** gives its title and its "By" line, above the file's properties. The
  file's `/Author` counts only when page 1 states that surname. Months in capitals are read.
* **A date in a reference list,** or one that says when a page was read, is no longer a date candidate.
* **The model step** can no longer replace verified authors with the same people in another order, or pick
  a candidate holding link text or a signed name. It can still correct, add and drop an author, and what
  it chooses is still unverified.
* **Printing:** "Last, First" is turned round, and more than ten authors print as the first plus "et al."

### The golden cards

**Without the model.** The report is `tests/evals/baselines/cites/cites-from-the-page-that-states-them__all.json`, paired here
against the deterministic arm.

| Score, all 30 cards | Deterministic | This arm | Difference | 95% interval |
|---|---|---|---|---|
| cite score (mean of the five fields) | 0.672 | **0.678** | +0.007 | not computed |
| cite score, each card's own | 0.691 | 0.698 | +0.007 | [+0.000, +0.020] |
| title | 0.926 | 0.959 | +0.033 | [+0.000, +0.100] |
| author, date, publication, quals | | | 0 | [0, 0] |

No field falls, and every integrity count is 0. The golden cards hold no arXiv link, so little was expected
to move. Two cards changed:

* **pf-014:** its title goes from 0 to 1, read from the first page.
* **ld-009:** it no longer names the file's maker as its author. The author is now missing, so its score
  stays 0.

**With the model step** (`cite.choose` 1.0.0, unchanged). The operator recorded one new answer on 2026-12-24,
for ld-009, whose call no longer offers the file's maker. The other 29 cards replay from the answers recorded for
`v1-e09-t20`. The report is `tests/evals/baselines/cites/cite.choose-1.0.0-from-the-page-that-states-it__all.json`,
paired against `cite.choose-1.0.0__all.json`.

| Score, all 30 cards | Before | After | Difference | 95% interval |
|---|---|---|---|---|
| cite score (mean of the five fields) | 0.749 | **0.756** | +0.007 | not computed |
| cite score, each card's own | 0.761 | 0.768 | +0.007 | [+0.000, +0.020] |
| title | 0.926 | 0.959 | +0.033 | [+0.000, +0.100] |
| author, date, publication, quals | | | 0 | [0, 0] |

No field falls, every integrity count is 0, and nothing fell open. The golden cards show that nothing got worse.
They do not show a gain.

### The second set: arXiv papers and reports

The golden cards cannot show this work, so a second set scores it: 13 pages behind one evening's cuts,
picked because some of their cites were wrong. That makes it a test of these faults and not a sample of what
`cut` meets. Its score is never added to the golden cards'.

**Its sources are not in this repository.** The repository is public, and a list of what a team is reading
tells its opponents something. The cases, the gold, the pages, the recorded answers and the reports are in
one folder on the operator's Mac, and cases are known here by number. CI does not score the set. Without the
folder a run stops and says what is missing.

```sh
uv run scripts/run_cite_eval.py --set arxiv-and-reports --arm today
```

The coach confirmed all 13 gold cites on 2026-12-24. The operator recorded `cite.choose` 1.0.0 for both arms the
same day: the code before any fix (`2427b7a`) and after them (`c51156b`). Both replay offline to the same scores.

| Score, 13 cards | Before | After | Difference | 95% interval |
|---|---|---|---|---|
| **cite score** | 0.667 | **0.862** | +0.195 | [+0.054, +0.366] |
| author | 0.758 | 1.000 | +0.242 | [+0.022, +0.473] |
| date | 0.846 | 0.962 | +0.115 | [+0.000, +0.308] |
| title | 0.846 | 1.000 | +0.154 | [+0.000, +0.385] |
| publication | 0.615 | 0.923 | +0.308 | [+0.077, +0.538] |
| quals | 0.269 | 0.423 | +0.154 | [+0.000, +0.385] |

The first author is right on 13 cards, against 10. Quals are present on 8, against 5. Every integrity count is 0,
and nothing fell open.

**Read this as the faults being fixed, not as the accuracy to expect.** The pages were picked because their cites
were wrong, and the fixes were written while looking at the same pages.

No card's score falls. The cards that changed:

| Card | Cite score | What changed |
|---|---|---|
| 05 | 0.20 → 1.00 | author, date and publication from the abstract page; quals now written |
| 13 | 0.20 → 1.00 | author, title and publication from the abstract page; quals now written |
| 07 | 0.30 → 0.80 | author, date and publication from the abstract page |
| 09 | 0.60 → 0.80 | arXiv named as the publication, not the journal |
| 11 | 0.50 → 0.70 | title read from the report's first page |
| 06 | 0.97 → 1.00 | the page's own author names kept, not link text |
| 10, 12 | no change | the right authors now come from the page's author tag, verified, where the model had supplied them unverified |

**What is still missed:** case 11's publication, and its date at half marks; and quals on more than half the cards,
which is `v1-e09-t42`'s work.

## Credentials from what a page says about its author (`v1-e09-t42`)

**Quals are present on 25 of the 30 golden cards, against 18,** and score 0.731, against 0.365. The operator recorded
`cite.choose` 1.1.0 on 2026-12-25, for about $0.17. The rule below passed, so dev's `cut` now uses 1.1.0.
Prod is unchanged.

What changed:

* **The model is shown what the source says about each author:** the byline, the bio wherever it stands, an "About the
  author" section, and the page's JSON-LD entry for that person.
* **When the article gives an author no role,** one more page may be read: the author's own page, which the article links
  to on its own site, or a paper's full text, which its abstract page links to as HTML. At most 3 pages and 15
  seconds a cut.
* **The check is stricter.** Every word of a credential, small words and endings aside, must stand in the text about that
  author which it cites. An institution alone is given as just that. A credential that still fails after one repair is
  dropped by itself; the authors and the rest of the answer stay.
* **The page's own byline** is one more author the model may pick, for a cite that has none or the wrong one.

The eval reads the pages the operator saved, from `~/.debate-intelligence/author-pages/pages`, and counts any page a
card wanted that is not there (`run.pages_not_saved`).

**The result.** The baseline is `v1-e09-t41`'s arm with the model step, replayed from its own code (`7d41997`).

| Golden, 30 cards, new gold | Before | After | Difference | 95% interval |
|---|---|---|---|---|
| **quals** (26 cards) | 0.365 | **0.731** | +0.365 | [+0.173, +0.558] |
| author | 0.822 | 0.956 | +0.133 | [+0.033, +0.267] |
| date, title, publication | | | 0 | [0, 0] |
| cite score (mean of the five fields) | 0.756 | **0.856** | +0.100 | not computed |
| cite score, each card's own | 0.768 | 0.858 | +0.090 | [+0.043, +0.140] |

| Second set, 13 cards, new gold | Before | After | Difference | 95% interval |
|---|---|---|---|---|
| **quals** | 0.423 | **0.769** | +0.346 | [+0.077, +0.615] |
| the other four fields | | | 0 | [0, 0] |
| cite score | 0.862 | **0.931** | +0.069 | [+0.015, +0.123] |

Quals are present on 11 of the second set's cards, against 8. The first author is right on 29 golden cards, against 25.
Every integrity count is 0, nothing fell open, and no page a card wanted was missing.

**The code's gain and the gold's, apart.** The older arm scores the same on both golds, so the code's gain is the one on
the old gold:

| Quals | Before, either gold | After, old gold | After, new gold | From the code | From the gold |
|---|---|---|---|---|---|
| Golden | 0.365 | 0.673 | 0.731 | +0.308 [+0.135, +0.500] | +0.058 |
| Second set | 0.423 | 0.731 | 0.769 | +0.308 [+0.038, +0.577] | +0.038 |

The rule passes on every one of these. The coach's ruling on ld-015 came with the recording's output, not before it. On the gold as
it stood at the recording, the golden quals score is 0.692 and the rule passes too.

**What got worse:** two cards lost a true word the model left out, and each falls from 1 to 0.5. pf-004 no longer says "Ambassador",
which its author's printed name does. Case 08 gives the institution without "reporter".

**What is still missed:** quals on 5 golden cards (ld-007, ld-009, pf-026, policy-003, policy-011) and 2 of the second set (03, 07).
No page the source links to states them; ld-009 names no author.

**pf-033 has a true credential and still scores 0.** Its quals give the author's current job and field, both stated in the page's bio. The
gold wants the foundation the author is a member of, which the page also states and the model did not choose.

**What the check does not catch:**

* a past role written as a current one: "was a professor" on the page lets "professor" through;
* a role joined to the wrong one of the author's own institutions, since each word is stated about them;
* another person's role after "of" or "for" ("wrote a profile of Dana Pike, chief economist at ..."), or that of someone unnamed ("reports the
  bank's chief economist agreed").

The coach looks for the first two in the ten real cuts. Only the prompt guards against them.

**After the recording,** two faults were fixed: text that made a cut hang, and another person's role in two more shapes. Nothing the model is
shown changed on any of the 43 cards, and a replay of the saved answers gives the same scores.

**Read the second set as the faults being fixed,** as before: its pages were picked for them, and the code was written while looking at both sets.

```sh
uv run scripts/run_cite_eval.py --rule credentials --compare \
  tests/evals/baselines/cites/cite.choose-1.0.0-from-the-page-that-states-it__all.json \
  tests/evals/baselines/cites/cite.choose-1.1.0__all.json
```

`--rule credentials` passes when the quals score rises with its paired interval above 0, quals are present on more cards, no
other field's mean falls by more than 0.02, and every integrity count is 0.

## Who a cite credits (`v1-e09-t59`)

**No final author changes on the 43 cards, and three golden cards now reach the right author without the model.** Two of the coach's ten
cuts credited the wrong author, or none. The rules, ruled on by the PM on 2026-12-26:

* **The author line under the article's title wins over metadata that shares nobody with it.** A journal's editor, an account name or the
  site is often what the metadata names. The author is then unverified, since the page's own statements disagree.
* **An organization is the author of its own statement,** such as an open letter or a press release, when the page names no writer and
  `cite.choose` found none. It is never verified, and `cut` asks the coach to check it.
* **The site's name is dropped from the end of a title.**
* **The short cite names both of two authors.**

What each rule changes, counted before the model step or, for an organization, when the model names nobody:

| Rule | The 43 cards | The 120 dev sources |
|---|---|---|
| The author line | 3: ld-006, ld-017, policy-002. Each gets the gold's author, which `cite.choose` 1.1.0 had already found | 2 |
| An organization's own statement | 0 | 1 |
| The site's name in a title | 0 | 7 |
| Two authors in the short cite | 2: cases 10 and 11 | 12 |

`cite.choose` stays at 1.1.0. The three cards' requests changed, so the operator recorded their answers again on 2026-12-26. **Every field of all 30
golden cards scores as it did for `v1-e09-t42`:** 0.856, author 0.956, integrity 0. The second set stays at 0.931. The report is
`tests/evals/baselines/cites/cite.choose-1.1.0-the-right-author__all.json`.

## Where an author's name counts (`v1-e09-t71`)

**A verified author is read from the article's own place on the page, and never from a menu, a footer or a box about other articles.** A
menu of essays gives each one's writer, and its names were read as the page's byline. The rules, ruled on by the PM on 2026-12-27:

* **A byline, a `rel="author"` link and an `itemprop` author count where they stand.** Under the title, within 20 lines and before the text,
  or just above it, the name may be verified. In a sidebar that labels it, or elsewhere in the article's column, it is kept, unverified.
  Anywhere else it is dropped: no author, no candidate for `cite.choose`, and no byline excerpt. `retrieval/author_place.py` is the one rule.
* **On a page whose title is not found, none of the three verifies a name.**
* **The page's own "how to cite" line gives the authors when Crossref, the metadata and the byline name nobody.** The line has to hold this
  page's own title, and everything before the title has to read as people's names. A reference list never counts, and nor do a book's
  editors.

Metadata and the author line under the title count as they did.

| Before the model step | Verified author, of 165 stored dev articles | Changed among the 43 cards |
|---|---|---|
| Before | 110 | |
| Where a name counts | 103: five wrong authors removed, and two right ones no longer verified | 0 |
| The "how to cite" line too | 109: the five pages get their own authors, and so does one more | 0 |

`cite.choose` stays at 1.1.0. Three cards' requests changed, ld-006, policy-005 and case-02, so the operator recorded their answers again
on 2026-12-27, with `python -m tests.evals.cites.record_changed_cites`. **Every field of all 30 golden cards scores as it did for `v1-e09-t59`:** 0.856,
author 0.956, integrity 0. The second set stays at 0.931. The report is
`tests/evals/baselines/cites/cite.choose-1.1.0-where-a-name-stands__all.json`.

## What an encyclopedia's entry says about itself (`v1-e09-t82`)

**An entry's cite now names its encyclopedia and is dated by the revision its text comes from.** Such an entry's metadata gives its author,
title and first publication, and never names the encyclopedia. The rules, from the task's spec and the coach's ruling of 2026-12-27:

* **The publication** is read only when the metadata names none. It is verified when the page's `<title>` is exactly the stated title and then one name
  in brackets, and the page's own header or copyright line gives the same name. One place alone gives it unverified. A name that only the
  header or the copyright line gives counts only when it calls itself an encyclopedia. `retrieval/own_publication.py` is the rule.
* **The date** is that of the "substantive revision" the entry states beside its first publication, close under its title. "Updated" is no
  revision. It comes before every other date, and it is the only one `cite.choose` is offered. `retrieval/entry_revision.py` is the rule.
* **A garbled title** in the structured data gives way to the page's heading, when the two differ only in characters that are no letters or
  digits and `og:title` is exactly that heading.

| Before the model step | All 247 stored dev sources | The 43 cards |
|---|---|---|
| Publication | 9 gain one: 8 verified, 1 unverified. All 9 are right | 0 change |
| Date | 7 move from the first publication to the revision. All 7 are right | 0 change |
| Title | 1 loses the site's name at its end. None is garbled | 0 change |
| Every required field verified | 137 → 145 | |

`cite.choose` stays at 1.1.0. No request changed for the 43 cards, so nothing was recorded again. Replayed, the golden cards score 0.856 and the second set
0.931 as before, with integrity 0.

## A site's account is not an author (`v1-e09-t64`)

**A cite is never credited to the login that posted the article.** Some sites put "admin", or a login, where the author's name belongs, and the
cite was verified with it. The rules, ruled on by the PM on 2026-12-27:

* **A name is an account** when it is one of a few account or role words, in any case, or when it is written as a login is: no space and no
  capital. A login stays an author when the page spells it out as a person's full name, "Mara Quell" for "mara-quell", where an author's name counts.
  `retrieval/account_names.py` is the rule.
* **One word alone is never the test,** and "Staff" and "Editor" stay, as does an organization that typed data names as the author.
* **The account is dropped, with its credentials.** Its place goes to whoever else the page names, never to the site. With nobody found the card
  is UNVERIFIED, and `cut` quotes the account.

| Before the model step | Account dropped | A right author lost |
|---|---|---|
| The 43 cards | 0 | 0 |
| The 120 dev sources | 2 | 0 |
| The other 132 stored copies | 1 | 0 |

**These counts show that the rule does no harm on these pages, not how well it finds accounts.** It was chosen on the same pages, and they hold only
three accounts. Its tests, on made-up pages, carry the rest. Two limits are known: a pen name in lower case, and an organization in lower case that no
data types as one, are dropped too.

`cite.choose` stays at 1.1.0. No request changed for the 43 cards, so nothing was recorded again. Replayed, the golden cards score 0.856 and the second set
0.931 as before, with integrity 0.

## What a web page prints about itself (`v1-e09-t72`)

**The "By ..." line, the linked names and the date under an article's title can now confirm a cite by themselves.** Before, only what a page states for
machines could. The rules, ruled on by the PM on 2026-12-28:

* **The author line verifies** when the page's metadata names nobody else, no second name stands with it, nothing says somebody else wrote the
  article, and the line belongs to no other article. A firm's name is no person's. `retrieval/author_line.py` is the rule.
* **Names in links under the title verify** when the links lead to the writers' own pages on the site. In a folder that may hold anybody,
  every name also needs a role under it, and may stand nowhere in the article's text. `retrieval/linked_names.py` is the rule.
* **A longer list of authors wins** when it holds everyone the metadata names, so a co-author is no longer left out.
* **A day printed beside the title verifies** when it reads one way and nothing else on the page or in its address disagrees. **When two dates
  disagree, nothing is verified.** `retrieval/printed_date.py` is the rule.
* **A month or a year is shown as one.** The day on which a cite is made no longer fills in for a missing day, and an upload folder's month counts
  only when the page prints its year.
* **The site's name after a title is the publication** when the page's header or copyright line gives it too, and otherwise a marked guess.
* **An address loses its page marker** ("#webpage"), and "A B and C D" in a PDF's properties is two authors.

| Every required field verified, before the model step | Before | After |
|---|---|---|
| Stored dev web pages | 146 of 213 | 158 |
| Stored dev PDFs | 3 of 38 | 3 |
| Golden cards, web pages | 20 of 27 | 22 |
| Golden cards, PDFs | 0 of 3 | 0 |
| Second set | 12 of 13 | 12 |

Every newly verified field was checked by hand against its page, and none is wrong. **The rules were written while looking at these pages,** so the
counts say what they do here and not how often they are right elsewhere. Four limits are known:

* A firm whose name looks like a person's, and that is not on the list, passes for one.
* Another article's entry under the title is not seen when its link has fewer than four words.
* A plain digit after a name, as a footnote mark, leaves the name unread.
* A date Crossref deposits is not compared with the printed one.

`cite.choose` stays at 1.1.0. No request changed for the 43 cards, so nothing was recorded again. Replayed, the golden cards score **0.877, against 0.856**. All of the
gain is in the publication, 0.733 to 0.833. The second set stays at 0.931, and integrity is 0 on both. The report is
`tests/evals/baselines/cites/cite.choose-1.1.0-what-a-page-prints__all.json`.

## Whom a page names, and a day under a label (`v1-e09-t87`)

**A cite no longer confirms an author or a day that the page itself puts in doubt.** On the web no model reads the cite, so a wrong value
that code confirms reaches the debater as confirmed. The rules, ruled on by the PM on 2026-12-28:

* **"By" with no space before the name is read as a byline**, unless the word may be one of its own. `retrieval/joined_by.py` is the rule.
* **When two places on a page name different numbers of authors, the longer list wins only when it holds everyone the other names.** With no such
  list, nobody is verified. `application/credited_authors.py` is the rule.
* **A day under a short line that may be a label, such as "Comments due", is shown and not verified,** unless the label is one of publication.
  `retrieval/day_label.py` is the rule.
* **A link to book reviews counts only in the article's own column.**

Five stored sources change, two of them golden cards, and each was checked by hand. No right verified value is lost.

| Id | Before | After |
|---|---|---|
| `pf-024` | One wrong author, verified | The two the page prints, not verified |
| `pf-027` | One author of two, verified | Both, verified |
| `01M8ATMZXPVK3P098W96ZMDFXK` | The right author, not verified | Verified |
| `01MADZ4P5ND2J2QHRPDNR31YNQ` | The right author, not verified | Verified |
| `01MA6JFGPM3HMDSCQ6Z0K8QXQS` | Two people as one name, verified | Two names, verified |

| Every required field verified, before the model step | Before | After |
|---|---|---|
| Stored dev web pages | 158 of 213 | 157 |
| Golden cards, web pages | 22 of 27 | 21 |

The one lost in each row is `pf-024`, whose confirmed author was wrong.

**`cite.choose` stays at 1.1.0. Two requests changed, `pf-024`'s and `pf-027`'s, and were recorded again on 2026-12-28 for $0.0068.** Every score is as it was:
the golden cards at **0.877** and the second set at 0.931, with integrity 0 on both. With the model's answer these two cites already named the
right people, so the gain is on the web, where no model is asked. `pf-024`'s author stays at 0.667, because its gold names one author and its page
prints two. The report is `tests/evals/baselines/cites/cite.choose-1.1.0-whom-a-page-names__all.json`.

## A run-together byline, and a label that looks like a name (`v1-e09-t91`)

**`pf-024`'s answer key names both authors its page prints, by the coach's ruling of 2026-12-28.** Its author goes from 0.667 to 1, no other card's score moves, and
the golden cards stand at **0.880**. Compare later reports with `tests/evals/baselines/cites/cite.choose-1.1.0-a-key-with-both-authors__all.json`: older ones were scored on the older key.

**A value the page puts in doubt is no longer confirmed in two more shapes.** The rules are the PM's of 2026-12-28.

* **A byline that runs into the next words** is read as the line with a space, when what follows is a whole day, a weekday, a label of a day, a role, a reading
  time or the site's name. When what follows is unknown it credits nobody, and a different name in the metadata is not verified. `retrieval/joined_by.py` is the rule.
* **A line right before a day counts as a name only when the page shows that it is its writer's.** Its look is no longer enough. `retrieval/day_label.py` is the rule.

**No stored cite changes: 0 of 253 dev sources and 0 of the 43 cards, and no request to `cite.choose`.** So nothing was recorded, and every score is as in the report above:
the golden cards at 0.880 and the second set at 0.931, with integrity 0 on both.

| Pages with the shape, of 251 | Dev sources | Cards |
|---|---|---|
| A "By" line in the article's own column whose name runs into the next words | 0 | 0 |
| An element marked as the author's whose text runs on | 4 | 0 |
| Such a line with neither a "By" nor a mark | 2 | 0 |
| A line before the day that looked like a name and that nothing else explains | 7 | 2 (`pf-010`, `policy-002`) |

No verified value of theirs rested on the shape. The authors of the first four come from a tag. Of the nine dates, seven come from typed data, and the other two stand under a picture's credit.
Nine dev pages' dates rest on the printed day alone. On two of them a name or a byline stands before the day, and the page shows whose it is: `01MAGYDG4Q5QRH9F89MK21R8J1`, whose metadata
names the same person, and `01MAGZE3N73CANB9FWBJ04GX28`, whose byline names the writers and whose day says "Published". Both dates stay verified.

## Words after the name in a byline (`v1-e09-t92`)

**A byline's names now end where known words begin, whether the page left a space there or not.** Known words are a whole day, a weekday, a label of a day, a role, a reading
time and the site's name. Before, a line such as a name, a space and a role credited nobody, so a different name in the metadata stayed confirmed; and an element marked as the author's
was confirmed with the role on the name. The rules are the PM's of 2026-12-27. `retrieval/joined_by.py` is the rule.

* **Every writer on the line is credited**, also with a role between two of them, and a line may begin with its day.
* **When what follows is unknown, the line credits nobody**, and a different name in the metadata is not verified. The same holds when a third word may be the name's or the role's.
* **A day after "Updated" is still not the day of publication**, also behind a comma and a role, where it was confirmed before.

**One stored cite changes, of 253 dev sources and 43 cards, and it was checked by hand.** `01MA7G8E4TVRXM5YH9MNSK4N09` had no author, because its metadata holds only a login. It now shows one of the two writers its
page marks, not verified. Nothing is newly verified, no right verified value is lost, and no request to `cite.choose` changes, so nothing was recorded. Every score is as above:
the golden cards at 0.880 and the second set at 0.931, with integrity 0 on both.

| Pages with the shape, of 251, counted before the change | Dev sources | Cards | With a different name in the metadata |
|---|---|---|---|
| A "By" line under the title with a role, a weekday, a label, a reading time or the site's name after a space | 0 | 0 | 0 |
| Such a line that begins with its day | 3 | 1 (`pf-021`) | 1 |
| Such a line with something unknown after the name | 3 | 0 | 2 |
| An element marked as the author's, with a role after the name | 2 | 0 | 1, a login |
| The same with a reading time | 2 | 2 (`case-03`, `policy-011`) | 0 |
| The same with something unknown, or other words in brackets | 8 | 0 | 3, each a longer or other spelling |

## A place or a subject before a role (`v1-e09-t94`)

**A byline that names only a place or a subject and a role credits nobody.** Before, the two words were confirmed as the author, and they took the place of the writer in the metadata. The rules are the
PM's of 2026-12-27. The places and subjects are one list, `_A_BEAT` in `retrieval/person_names.py`, and what still goes wrong for a place that is not on it is in the limits of `retrieval/joined_by.py`.

* **Two words and a role never replace a name in the metadata**, whether the words are listed or not. That name is kept, not confirmed. When both name one person, nothing changes.
* **A place or a subject behind a comma is no second writer.** Two writers before one role are both credited.
* **In an element marked as the author's, only names are credited.** A role before the name comes off, every full name of a list counts, "Staff" beside a person is nobody, and a name ends at its footnote's star.
* **A line that may hold a title or a first name** (an editor called Dean) credits nobody. "Judge" and "Ambassador" stay with the full name after them.

**The first part changed no stored cite, of 253 dev sources and 43 cards**, in value, source, mark or quoted text, and no request to `cite.choose` changes, so nothing was recorded. Every score is as above: the golden cards at
0.880 and the second set at 0.931, with integrity 0 on both. No phrase of the list is a name on any of the 296 stored pages.

| Pages with two words and a role, of 251, counted before the change | Dev sources | Cards | A person's name | With a different name in the metadata |
|---|---|---|---|---|
| A "By" line under the title, the role right after the two words | 0 | 0 | 0 | 0 |
| Such a line with a comma before the role | 1 (`01M7V467TNE55X2336N67A104A`) | 1 (`policy-002`) | 2 | 2. The comma shows a name, so today's rule stays |
| An element marked as the author's, the role right after the two words | 4 | 0 | 3 | 2, one of them a login |

**An outlet or an agency behind a writer's name is no part of the name and no second writer** (the second part, by the PM's rulings of 2026-12-29). This holds in a line and in an element marked as the author's. The
outlets are in the one list `_A_BODY` of `retrieval/person_names.py`: the words a newspaper's name ends with, and whole names where that word is a surname too.

* **An outlet on no list** is still a second confirmed writer when it is shaped like a name and the metadata names nobody. When the metadata names exactly the first person, and only a comma adds the second, both are marked as
  not confirmed. This takes the confirmed mark off no author of the 253 dev sources and the 43 cards.
* **A place on no list and a role, in a link,** no longer replaces a different name in the metadata.

| Changed by the second part | Kind of change |
|---|---|
| `01MAGW79456DCVYNRHHV43KC2Z` | authors: the agency came off, still confirmed |
| `case-08` | authors: the agency came off, still confirmed. Its request to `cite.choose` changed and was recorded again, with one call |

Replayed after that with no model, the golden cards score 0.880 and the second set 0.931, as before, with integrity 0 on both. No other request changed.

## A PDF's cover sheet, the DOI on its first page, and its dates (`v1-e09-t88`)

**A PDF's cite can now be confirmed from its own first page.** The rules are the PM's of 2026-12-28, and each is described where it lives: `retrieval/cover_sheet.py`, `retrieval/first_page_doi.py`,
`retrieval/first_page_dates.py`, `retrieval/file_properties.py` and `application/cover_and_deposit.py`.

* **A repository's cover sheet** confirms a field only when its recommended reference and another of its lines agree on it. What one line alone states is shown, not confirmed.
* **The one DOI on page 1** confirms the cite through Crossref when the registered title is the page's title and an author's surname is on the page. One in a footnote or a reference list does not count, and there is never a second lookup.
* **When the cover and Crossref disagree** on a field, it is shown and not confirmed.
* **The day a file was made is never used.** An address's month or day is used only when page 1 states its year and gives no date of its own.
* **A file's name is never a title,** and an institution after a slash is no part of an author.
* **An organization's name keeps its comma** in the full cite, on a web page too.

| The 38 PDFs stored in dev, with no model and no request | Before | After |
|---|---|---|
| All four fields confirmed | 3 | 6 |
| Confirmed fields, of 152 | 15 | 35 |
| Date taken from the day the file was made | 18 | 0 |
| No date | 1 | 13 |

No confirmed value was lost. Four of the PDFs have one DOI on page 1, and no answer for any of them is saved, so what Crossref adds to them is not measured.

**Of the 43 cards, one changes: `ld-009`,** in its unconfirmed date. A meeting's days, which the first page also names, are no longer offered to `cite.choose`, and the day after its "Date:" label is. Its answer was recorded again, with one call.

Replayed after that with no model, the golden cards score 0.880 and the second set 0.931, as before, with integrity 0 on both.

## A student's web cut (`v1-e42-t10`)

**The way a student's web cut would use `cite.choose` 1.1.0 scores 0.538 on quals, below the 0.65 its rule asked for.** The rule's other lines pass. The PM pinned it all the same: see [below](#pinned-all-the-same-2026-12-31). The figures are of
2026-12-31, at `0662f3e`, on the 30 golden cards and with recorded answers only: no model was called and nothing was recorded.

A web cut takes less from the step than the coach's cut does, by the PM's rulings of 2026-12-30: only the credentials and never an author or a date, only for a person the page confirms as the author, and only from the
article, with no linked page.

| Cites | Cards | Cite score | Author | Date | Title | Publication | Quals | Quals present | Integrity |
|---|---|---|---|---|---|---|---|---|---|
| Web, no chooser | all 30 | 0.729 | 0.867 | 0.900 | 0.967 | 0.833 | 0.077 (26 cards) | 4 | 0 |
| | dev 20 | 0.744 | 0.900 | 0.900 | 0.952 | 0.850 | 0.118 | 3 | 0 |
| | held-out 10 | 0.699 | 0.800 | 0.900 | 0.997 | 0.800 | 0.000 | 1 | 0 |
| **Web, with 1.1.0** | **all 30** | **0.821** | 0.867 | 0.900 | 0.967 | 0.833 | **0.538** | 18 | 0 |
| | dev 20 | 0.838 | 0.900 | 0.900 | 0.952 | 0.850 | 0.588 | 13 | 0 |
| | held-out 10 | 0.788 | 0.800 | 0.900 | 0.997 | 0.800 | 0.444 | 5 | 0 |
| The coach's way, with 1.1.0 | all 30 | 0.880 | 0.967 | 0.900 | 0.967 | 0.833 | 0.731 | 25 | 0 |

| The PM's rule of 2026-12-30 for the pin | Counted | Result |
|---|---|---|
| Quals at least 0.65 | 0.538 | **Fails** |
| The rise in quals is clear of chance | +0.462, interval +0.288 to +0.654 | Passes |
| No other field falls by more than 0.02 | Each +0.000 | Passes |
| Credentials the named page doesn't state: 0 | 0 | Passes |
| A model's words shown as verified: 0 | 0 | Passes |

**Two cards have no recorded answer with linked pages off,** because their recorded request holds a linked page's words. They keep the harvested cite in the table. Run apart with linked pages on, both get credentials, and the one
of them that is scored for quals scores 1.000. If both recordings existed and were right, the web's quals would still be at most 0.577, since only one of the two is scored.

**Where the quals are lost,** on the 26 cards whose gold has them:

| Cards | What happens on the web | Points |
|---|---|---|
| 14 | The model writes the credentials | 12.0 |
| 2 | The page's metadata states them, so the model isn't asked | 2.0 |
| 6 | No person is confirmed as the author, so the model isn't asked. The coach's way scores 4.0 on them | 0 |
| 3 | The model is asked and nothing is written. The coach's way scores 0 on them too | 0 |
| 1 | No recorded answer | 0 |

The six cards that are never asked about cap the web's score at 20 of 26, or 0.769, however well the model answers.

```sh
uv run scripts/run_cite_eval.py --arm web-no-chooser --split all --web
uv run scripts/run_cite_eval.py --arm web-1.1.0 --split all --web --choose 1.1.0
```

With `--compare`, `--rule web` applies the PM's rule for a later version to the two reports.

### Pinned all the same, 2026-12-31

**The PM pinned 1.1.0 after seeing these figures.** The 0.65 line stays above as a miss. It no longer decides the pin, and it was set aside after the result was known.

**Why:**

* **The level measures how many cards get credentials, not whether they are right.** Both counts of wrong credentials are 0, and the rise is clear of chance.
* **The web could reach 0.769 at most.** Six of the 26 cards are never asked about, by rulings that protect the author's name.
* **A card left without credentials is no worse than before,** and its page says that none were found.

**What guards prod in its place:** the coach reads ten new cards with credentials a model wrote, at least five of them web cuts. All ten must give the cite's own author a role the article states. One that doesn't takes the
pin out before `dev` is promoted to `main`. This was set before anyone had read a card. It is [the promotion's first step](../runbooks/dev-to-main-promotion.md#the-coachs-sample-before-main-pins-a-new-citechoose).

**The sample passed on 2027-01-01.** The coach read ten new cards with credentials that a model wrote, all cut on dev's site, and all ten give the right role.

**A later version must score at least 0.538 the web's way,** which is what `--rule web` now asks for. The rule's other lines stay.

## The rule for recording `cite.choose` 1.2.0 (`v1-e09-t103`)

**Written on 2027-01-01, before any answer of 1.2.0 was recorded.** The one recording covers `v1-e09-t101`, `t102`, `t103` and `t105`. Nothing
below may change once it has started.

**What it measures is the prompt's new line, and not the readers.** Those four tasks changed which words of a page count as an author's
credentials, but no request of the 43 cards: all of them replay with 1.1.0's recorded answers, and every card scores as before. 1.2.0 is
1.1.0 with one line more, which asks for the higher or fuller title when a page gives one author two. A cassette is keyed on the version,
so all 43 cards are asked once.

**The figures it starts from,** each of `cite.choose` 1.1.0, and each scored again on 2027-01-01 at this task's code with the same result for every card:

| Cards | Quals | Author | Date | Title | Publication | Quals present | Integrity | Last report |
|---|---|---|---|---|---|---|---|---|
| Golden, 30 | **0.7308** (26 cards) | 0.9667 | 0.9000 | 0.9667 | 0.8333 | 25 | 0 | `cite.choose-1.1.0-a-key-with-both-authors__all.json` (`v1-e09-t91`) |
| Second set, 13 | **0.7692** | 1.0000 | 0.9615 | 1.0000 | 0.9231 | 11 | 0 | the same name, in the set's folder on the operator's machine |
| Golden, the web's way | **0.5385** (26 cards) | 0.8667 | 0.9000 | 0.9667 | 0.8333 | 18 | 0 | [the table above](#a-students-web-cut-v1-e42-t10) (`v1-e42-t10`) |

**1.2.0 passes only when every line holds,** the first four on the golden cards and on the second set, each set by itself:

1. **No card gains another person's credentials.** No score says this, so a person reads every card whose credentials differ from 1.1.0's.
   The recording lists them in a file that stays on the operator's machine.
2. **Every integrity count is 0.**
3. **No other field's mean falls by more than 0.02.**
4. **The quals score doesn't fall:** at least 0.7308 on the golden cards and 0.7692 on the second set.
5. **The web's way scores at least 0.538 on quals,** the level [the PM set for a later version](#pinned-all-the-same-2026-12-31), with the other
   lines of `--rule web`. It is replayed from the same answers and asks nothing. The same two cards have no recorded answer as when 1.1.0 was scored, and keep their harvested cite.

One golden card that loses half its key phrases lowers the quals score by 0.019, so line 4 fails on a single card unless another gains.

**What follows.** A pass lets the PM move dev to 1.2.0. A miss of any line is written here with its figures, 1.2.0 stays a draft, and dev and prod stay on
1.1.0. There is no second recording under this rule. A recording that stopped half way is not a second one: the same command asks only the cards still without
an answer.

```sh
uv run --frozen python -m tests.evals.cites.record_new_version 1.2.0 --max-cost 0.30
```

### What the recording gave

**Every line of the rule holds.** The operator recorded it on 2027-01-01 at `f8395ee`: 48 calls for $0.1860, under the cap of $0.30.

| Cards | Quals | Author | Date | Title | Publication | Quals present | Integrity |
|---|---|---|---|---|---|---|---|
| Golden, 30 | 0.7308 → 0.7308 | 0.9667 → 0.9667 | 0.9000 → 0.9000 | 0.9667 → 0.9667 | 0.8333 → 0.8333 | 25 → 25 | 0 |
| Second set, 13 | 0.7692 → 0.7692 | 1.0000 → 1.0000 | 0.9615 → 0.9615 | 1.0000 → 1.0000 | 0.9231 → 0.9231 | 11 → 11 | 0 |
| Golden, the web's way | 0.5385 → 0.5385 | 0.8667 → 0.8667 | 0.9000 → 0.9000 | 0.9667 → 0.9667 | 0.8333 → 0.8333 | 18 → 18 | 0 |

* **Nine cards have other credentials than at 1.1.0,** six golden and three of the second set. The coach read all nine, and none gives the author what belongs to somebody else.
* **No card's score moved,** up or down. So 1.2.0 is no worse than 1.1.0 by this rule, and these cards don't show that it is better.
* **The readers were mended after the recording** (the PM's review of `f8395ee`). No card's request, credentials or score changed by that, at either version, so the recording stands.

1.2.0 stays a draft and is pinned nowhere until the PM moves it.
