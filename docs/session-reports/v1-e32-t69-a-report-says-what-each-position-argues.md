# Session report: v1-e32-t69-a-report-says-what-each-position-argues

| | |
|---|---|
| Task | `v1-e32-t69-a-report-says-what-each-position-argues` — A landscape report says in one line what each position argues |
| Spec | [`plan_specs/v1/e32-argument-landscape/t69-a-report-says-what-each-position-argues.yaml`](../../plan_specs/v1/e32-argument-landscape/t69-a-report-says-what-each-position-argues.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t69-a-report-says-what-each-position-argues` |
| Session status | COMPLETE |

## Summary

A landscape report now says in one line what each position argues: `What it argues: <the position's
description>`. In `report.md` the line is once under the position's first heading; in the school view it
opens the position's page. The text comes from the taxonomy the report was counted with, and nothing else
in the bundle changes, the CSVs included. The bundle scan reads every new line, and a school named in a
description stops the publish.

**Every criterion passes**, and the Goal is `Succeeded`. On the newest Policy report the lines add 7,955 bytes
to `report.md` and 10,978 to `schools.md`. Its heaviest page is 146,051 bytes, inside the budget of 153,600,
and its heaviest report part is 103,098, inside the 25% headroom.

**The PM should look first at three things:**

1. **The scan had a gap, now closed.** It reads `schools.md` for file paths only, because that file names
   schools on purpose. A CP, topicality or theory position can have its line in `schools.md` alone, so a
   school named there would have been published. That line is now read for every name.
2. **The first hspolicy26 report from an image with these lines is likely to be held, for 4 lines. hsld26 has
   none.** A word in a description that is also a team code, school or tournament is a hit, and every line is
   new, so no acceptance covers it. By the PM's ruling the held-week steps handle it, with no code change.
3. **20 descriptions read badly to a debater**, listed below for the coach. None was changed.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-report-says-what-each-position-argues` (Position lines) | Done | Its command passes: 398 passed. ac3's figures are the operator's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each position entry in `report.md` and each position page carries its description once, one without a description carries no line, nothing else changes, by tests shown failing first | PASS | `test_render_position_lines.py`, 3 tests. Red before the code: **3 failed**, each at its assertion (no line in `report.md`, none on a page, `report.md` unchanged). Then **3 passed**. The first test removes only the new lines from the new bundle and gets the old one, all eight files, byte for byte |
| ac2: the scan reads the new lines, and a planted school name stops the publish, by a test shown failing first | PASS | `test_a_school_named_in_a_positions_description_stops_the_publish`, 2 cases. Red before the code: **2 failed**. Red again with the lines printed and the scan as it was: **2 failed**, the CP case with no hit at all. Then **2 passed**: refused with `SCAN_HITS_NOT_ACCEPTED`, and the bucket empty |
| ac3: the bytes added to the newest policy report and its heaviest page, within the budget | PASS | Operator, 2026-12-26, on hspolicy26's stored report of 2026-12-15: `report.md` +7,955 bytes, `schools.md` +10,978; heaviest page a position page, 146,051 bytes with the lines and 145,933 without; budget 153,600, **kept**. Closed by the PM's ruling of that day |
| Node: `pytest packages/debate_core/tests -k "landscape and (render or report or scan)"` | PASS | `hard_stop.py 115 .venv/bin/python -m pytest -n 4 -q …` → **398 passed** in 36.5 s |
| An older stored report renders as it does now | PASS | `test_landscape_pages_golden.py` passes. No golden page or golden bundle file changed, and `pages.py` was not touched |

**Other checks.** The affected set, once, after the last code change: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → 358 of 944 test files, **10,493 passed**, then **45 slow tests passed**, exit 0. It left 61 files (585 tests, `tests/smoke` and `bucket_mode`) to the pull request's CI; I changed none of them. `ruff check` and `ruff format --check` on the whole
repository, `pyright packages/debate_core` (0 errors), `lint-imports` (every contract kept) and
`scripts/validate_specs.py` pass.

## Where the line goes in report.md

Every place `report.md` gives a position a heading of its own, in the order it prints them:

| Place | Heading | Kinds |
|---|---|---|
| Impact cards, under each kind's table, on whichever side the position is | `**Label** (id)`, with or without a labelled card | Advantages, DAs |
| Advantages by affirmative | `### Label (id)`, or `####` for a mechanism | Affs whose assigned rounds read an advantage |
| Counterplan texts | `**Label** (id)` | CPs with a quoted text |
| Kritik alternatives | `**Label** (id)` | Ks with a quoted alternative |
| Roles of the ballot | `**Label** (id)` | Ks with a quoted role of the ballot |
| Counterplan planks | `**Label** (id)` | CPs with a plank |

A position with several headings has the line at the first: a K with an alternative and a role of the
ballot has it under the alternative, and a CP with a text and planks under the text.

**Kritikal affirmatives** is a section heading, not a position's entry, so I left it alone. Its first
sentence already defines the kind, and `v1-e32-t68` works there. `kritikal-aff` gets the line if it has an
entry under Advantages by affirmative, and always on its page.

**Positions with only a table row** get their line on their page in the school view and no new heading:

| Topic (with the generic positions merged in) | Kinds that never have a heading | Positions |
|---|---|---|
| Policy, NHI | Topicality 8, theory 7 | 15 of 106 |
| LD, de-extinction | Contentions 9, criteria 3, topicality 1, aff 1 | 14 of 17 |
| LD, military AI | Criteria 5, topicality 3, theory 2, contention 1 | 11 of 51 |

De-extinction's one aff has none because its taxonomy has no advantage, so the report has no Advantages by
affirmative section. On that topic only `plants-pic` and the two Ks can have the line in `report.md`. In a
given week, an aff with no advantage read, a CP with no text or plank shown, and a K with no alternative
or role of the ballot shown are also rows only.

## The bytes added, on made-up bundles

Invented schools, teams, tags and texts, counted against the real taxonomies with every position read, so
each figure is close to the most the lines can add. The Policy bundle has 185 schools, 564 teams, about
15,400 round lines and 355 rows on its largest position page.

| Topic | Added to `report.md` | Added to `schools.md` |
|---|---|---|
| Policy, NHI | 8,706 bytes, 80 lines | 10,206 bytes, 94 lines |
| LD, military AI | 3,492 bytes, 40 lines | 4,449 bytes, 51 lines |
| LD, de-extinction | 282 bytes, 3 lines | 1,643 bytes, 17 lines |

Heaviest page of each kind on the Policy bundle, with the 28,672 bytes allowed for the frame, against the
budget of 153,600:

| Page | Without the lines | With them |
|---|---|---|
| Report, Negative part | 130,944 | 136,790 |
| Report, Affirmative part | 81,754 | 85,094 |
| Position | 118,635 | 118,761 |
| School, team, front page of the view, Neither side | 57,876 or less | the same |

A position page gains one line, at most about 230 bytes. The page to watch is the report's Negative part.
The made-up one is heavy on purpose: every CP and K shows its full set of texts.

## For the coach: descriptions that would read badly to a debater

I read all 172. Nothing here is changed. Any wording you approve is a taxonomy change of its own.

| Position | File | Today's words | Suggested | Why |
|---|---|---|---|---|
| `generic-k` | `generic` | A card clearly related to a kritik that does not fall under any of the named kritiks in this list. | A kritik other than the ones this report names on their own. | Speaks of a card and "this list", which a debater can't see |
| `generic-theory` | `generic` | A theory argument about the rules of debate that fits no listed theory position, read by either side. | A theory argument about the rules of debate, other than the ones this report names on their own. | Same: "no listed theory position" |
| `colonialism-k` | `generic` | The affirmative reproduces colonial relations between nations or peoples, beyond the settler state. | The affirmative reproduces colonial relations between nations or peoples. | "Beyond the settler state" is there to separate two positions, not to explain one |
| `trade` | `ld-2026-nov-dec-de-extinction` | Trade advantage which likely indicates that de-extinction efforts result in animal trade. | De-extinction leads to a trade in the animals it brings back. | A guess about how the heading is used ("likely indicates"), not a claim |
| `jurassic-park-aff` | `ld-2026-nov-dec-de-extinction` | A Jurassic Park aff about the negative effects of de-extinction. | Bringing back extinct species has harmful effects, argued through Jurassic Park. | Repeats the name and says what the case is about, not what it claims |
| `woolly-mammoth` | `ld-2026-nov-dec-de-extinction` | The woolly mammoth case for de-extinction, such as restoring tundra grassland. | Bringing back the woolly mammoth does good, such as restoring tundra grassland. | No claim: "the woolly mammoth case for de-extinction" |
| `psychoanalysis-k` | `ld-2026-nov-dec-de-extinction` | The wish to undo extinction is driven by desire, read through psychoanalysis; the alternative is psychoanalysis. | The wish to undo extinction is driven by desire; the alternative is psychoanalysis. | Says psychoanalysis twice |
| `korsgaard` | `ld-2026-nov-dec-de-extinction` | Korsgaard's constitutivist ethics as the standard, read on this topic by both sides. | Korsgaard's constitutivist ethics is the standard the round is weighed by. | "Read on this topic by both sides" is a filing note |
| `buddhism` | `ld-2027-jan-feb-military-ai` | A Buddhist ethic of interdependence, read by both sides. | A Buddhist ethic of interdependence is the standard the round is weighed by. | "Read by both sides" is a filing note |
| `palestine-aff` | `ld-2027-jan-feb-military-ai` | A case about AI targeting in Gaza. | AI targeting in Gaza shows that offensive military AI is immoral. | Names a subject, not a claim. Please check this is what the case argues |
| `single-payer-aff` | `policy-2026-27-nhi` | A plan for one public insurer that pays for everyone's care, with no narrower mechanism named. | A plan for one public insurer that pays for everyone's care. | "No narrower mechanism named" is the rule for filing a round here |
| `nhi-aff` | `policy-2026-27-nhi` | A plan that enacts the resolution's national health insurance as worded, with no narrower mechanism. | A plan that enacts national health insurance in the resolution's own words. | Same filing rule |
| `kritikal-aff` | `policy-2026-27-nhi` | An affirmative with a role of the ballot, an advocacy statement or a method and no plan text. | An affirmative that defends an advocacy or a method instead of a plan. | Reads as the test for finding one |
| `health-profiteering-advantage` | `policy-2026-27-nhi` | The plan ends profiteering in health care, read against teams that run the capitalism kritik. | The plan ends profiteering in health care. | Who to read it against is advice, not the claim |
| `pharma-advantage` | `policy-2026-27-nhi` | The plan lowers drug prices or changes the drug industry, as a benefit of the plan. | The plan lowers drug prices or changes the drug industry for the better. | "As a benefit of the plan" says nothing |
| `access-advantage` | `policy-2026-27-nhi` | The plan improves access to care, such as rural hospitals, clinics and providers. | The plan improves access to care, for example at rural hospitals and clinics. | "Access to care, such as rural hospitals" does not follow |
| `ai-da` | `policy-2026-27-nhi` | A politics-style DA: passing the plan costs the political capital or floor time Congress needs for AI regulation. | Passing the plan costs the political capital or floor time Congress needs for AI regulation. | "A politics-style DA" is a label, not the claim |
| `trump-k` | `policy-2026-27-nhi` | The affirmative's faith in a return to normal after Trump is the link: the US is consolidating into competitive authoritarianism, so clinging to the old system's rules is a catastrophic failure to plan. | Expecting a return to normal after Trump ignores that the US is becoming a competitive authoritarian state, so relying on the old system's rules is a failure to plan. | The longest, at 202 characters, and it explains its own link |
| `prescription-drug-coverage-aff` | `policy-2026-27-nhi` | A single payer plan centred on covering prescription drugs. | A single payer plan focused on covering prescription drugs. | British spelling ("centred") |
| `growth-advantage` | `policy-2026-27-nhi` | The plan raises the rate of economic growth, through productivity, entrepreneurship or labour mobility. | The plan raises the rate of economic growth, through productivity, entrepreneurship or labor mobility. | British spelling ("labour") |

## Files changed

- `debate_core/domain`: `Position.description`'s field text corrected; `LandscapeReport` carries
  `position_descriptions`, by id.
- `debate_core/application`: the report service fills it from the taxonomy it counted with; the bundle
  scan reads the new lines in `schools.md` for every name.
- `debate_core/arguments/landscape/render.py`: the lines.
- `docs/guides/landscape-taxonomy.md`: a section, "What each position argues", and the field's row.
- Tests: one new file, and one test in `test_landscape_run.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 4 functions, 5 cases | 0 | about 1.5 |

A mutant that repeats the line at every heading fails the "once, under its first heading" test.

## Deviations from the spec

1. **The scan is not where the PM's list says.** `arguments/landscape/scan_hits.py` is the model stage's
   name scan. The bundle's is `application/landscape_scan.py`, and that is the one changed.
2. **The text is on the report, by position id, not on the position rows.** A CP can have quoted texts and
   no row, and an aff can have a heading through its mechanism's rounds and no row. A field on the row
   would have left both without a line. The test covers both.

The PM's other findings held: 172 descriptions, none empty, the longest 202 characters (`trump-k`), and no
position deprecated.

## Decisions and assumptions

**The PM's rulings of 2026-12-26.** The ac3 block is approved. Reading the new line in `schools.md` for
every name stays. The likely scan hits are counted before an image is built, as an operator follow-up and
not part of ac3. The coach's wordings are a later taxonomy change, so none changed here.

**The PM's second rulings of 2026-12-26, at `00576d9`.** ac3 closes on the operator's output, since its words
are "within the page budget". The headroom is 25%, `HEADROOM = 0.25` in
`packages/debate_api/tests/test_landscape_pages.py`; the 10% was a mistake. The heaviest report part is
measured once more, and a part over 115,200 bytes goes to the new task and does not reopen ac3. It is
103,098 bytes with the lines and 98,610 without, so it is 12,102 under that limit (32.9% free). The PM
files a task to keep position pages inside the budget, before `v1-e32-t70`. The scan does not change.

### For the position-page task: how fast the heaviest page grows

hspolicy26's heaviest page, in bytes, with the 28,672 allowed for the frame:

| Snapshot | Heaviest page | Left under 153,600 | Source |
|---|---|---|---|
| 2026-11-10 | 117,097, the largest of any kind | 36,503 | `v1-e32-t57`, ac4 |
| 2026-12-15, as published | 145,933, a position page | 7,667 (5.0%) | The operator's block, 2026-12-26 |
| 2026-12-15, with these lines | 146,051, the same kind of page | 7,549 (4.9%) | The same block |

- **At least 28,836 bytes in five weeks, about 5,800 a week.** The November page's kind is not on record, so
  the largest position page was then 117,097 bytes or less, and position pages grew by at least that much.
- **At that pace the page passes the budget in one or two more weekly reports.** This is an estimate from two
  reports. A quiet week adds less, and a change to the page's layout between them is not taken out.
- **These lines are not the cause.** They add 118 bytes to that page.
- **A page over the budget is named, not stopped** (the PM's ruling of 2026-11-07, `v1-e32-t57`), so the
  report still publishes.
- `v1-e32-t70` would add a written summary to the same pages.

### Other decisions

- The line's opening words, `What it argues: `, are the same in both files. The scan knows the line in
  `schools.md` by them, and no other line of that file opens with them.
- No line in `report.md` explains the new lines, since nothing else in the bundle may change. The guide
  says the sentence is the platform's own.

**When it shows.** The lines reach the website only after a new weekly run image is built and applied. Dev
runs `v1.2.0-dev.42` now, which does not hold this. No image is asked for here. Published reports are not
made again.

## Operator follow-ups

### ac3: the bytes added and the heaviest page

Approved by the PM on 2026-12-26, and again that day with two lines added, which print the heaviest report
part. The block reads the two stored files of hspolicy26,
2026-12-15, from the dev bucket into memory, adds the lines there, and measures the pages with the
website's own code. It prints four lines: the bytes added, the heaviest page by kind (never its name), the
heaviest report part and the budget. It writes nothing to the bucket or the disk. It stops on a Wednesday, on a failed sign-in or
read, and if the stored report was counted with another taxonomy version than this checkout's. Run here
against a stand-in for `aws` and the made-up Policy bundle, it took 8 seconds and printed the figures
above, and its added lines equalled the renderer's byte for byte.

**Operator command** (expected runtime under a minute, after the sign-in)
Where: your Mac, in a new terminal window
```bash
WORKTREE="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t69-a-report-says-what-each-position-argues"
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif ! cd "$WORKTREE"; then echo "STOP: no worktree at ${WORKTREE}"; elif ! aws sso login --profile debate-dev-evidence; then echo "STOP: the sign-in failed"; else .venv/bin/python - <<'PY'
import re
import subprocess
import sys
from datetime import date
from pathlib import Path


def stop(why):
    print(f"STOP: {why}")
    sys.exit(1)


sys.excepthook = lambda kind, *_: print(f"STOP: {kind.__name__}")

from debate_core.application.landscape_page_sizes import measure_school_view
from debate_core.arguments.landscape.pages import render_report
from debate_core.arguments.landscape.render import ARGUES_LEAD, _argues_lines
from debate_core.domain.landscape_pages import PAGE_BUDGET, PAGE_FRAME_ALLOWANCE
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository

IN_REPORT = re.compile(r"(?:\*\*|#{3,4} ).*?\(`([a-z0-9-]+)`\)(?:: no labelled impact card\.|, a mechanism of .*)?(?:\*\*)?")
IN_SCHOOLS = re.compile(r"#### `([a-z0-9-]+)`")


def stored(name):
    key = f"s3://debate-dev-evidence-a7508de8/reports/landscape/hspolicy26/2026-12-15/{name}"
    read = subprocess.run(
        ["aws", "s3", "cp", "--only-show-errors", "--profile", "debate-dev-evidence", key, "-"],
        capture_output=True,
    )
    if read.returncode or not read.stdout:
        stop(f"{name} could not be read")
    return read.stdout.decode("utf-8")


def with_lines(text, heading, described):
    waiting, out, due = dict(described), [], None
    for line in text.split("\n"):
        out.append(line)
        if due is not None:
            out += _argues_lines(due)
            due = None
        elif found := heading.fullmatch(line):
            due = waiting.pop(found[1], None)
    return "\n".join(out)


def pages(report, schools):
    shown = render_report(report, "hspolicy26")
    sizes = [("report front page", len(shown.front_html.encode()) + PAGE_FRAME_ALLOWANCE)]
    sizes += [("report part", len(one.body_html.encode()) + PAGE_FRAME_ALLOWANCE) for one in shown.parts]
    sizes += [(one.kind.value, one.bytes) for one in measure_school_view(schools, "hspolicy26").pages]
    return max(sizes, key=lambda one: one[1])


def measure(report, schools):
    resolved = YamlTaxonomyRepository.load(Path("config/landscape")).resolve("hspolicy26", date(2026, 12, 15))
    taxonomy = resolved.taxonomy
    for fact in (f"| Topic | {taxonomy.topic_id} |", f"| Taxonomy version | {taxonomy.taxonomy_version} |"):
        if fact not in report.split("\n"):
            stop("the stored report was counted with another taxonomy than this checkout's")
    if any(line.startswith(ARGUES_LEAD) for line in f"{report}\n{schools}".split("\n")):
        stop("the stored report has the lines already")
    described = {one.id: one.description for one in taxonomy.active_positions if one.description.strip()}
    new_report = with_lines(report, IN_REPORT, described)
    new_schools = with_lines(schools, IN_SCHOOLS, described)
    added = [len(new.encode()) - len(old.encode()) for new, old in ((new_report, report), (new_schools, schools))]
    if not all(added):
        stop("no line was added, so the stored report is not in the shape expected")
    before, after = pages(report, schools), pages(new_report, new_schools)
    print(f"bytes added: report.md {added[0]:,}, schools.md {added[1]:,}")
    print(f"heaviest page: a {after[0]} page, {after[1]:,} bytes with the lines, {before[1]:,} without")
    part = lambda text: max(len(one.body_html.encode()) + PAGE_FRAME_ALLOWANCE for one in render_report(text, "hspolicy26").parts)
    print(f"heaviest report part: {part(new_report):,} bytes with the lines, {part(report):,} without")
    print(f"page budget: {PAGE_BUDGET:,} bytes, {'kept' if after[1] < PAGE_BUDGET else 'OVER THE BUDGET'}")


measure(stored("report.md"), stored("schools.md"))
PY
fi
```
Success looks like four lines, `bytes added`, `heaviest page`, `heaviest report part` and `page budget …
kept`. Send the PM all four. On a line starting `STOP`, send that instead.

**First result, run by the operator on 2026-12-26, before the two lines were added**

```text
bytes added: report.md 7,955, schools.md 10,978
heaviest page: a position page, 146,051 bytes with the lines, 145,933 without
page budget: 153,600 bytes, kept
```

**Second result, run by the operator on 2026-12-26, with the two lines**

```text
bytes added: report.md 7,955, schools.md 10,978
heaviest page: a position page, 146,051 bytes with the lines, 145,933 without
heaviest report part: 103,098 bytes with the lines, 98,610 without
page budget: 153,600 bytes, kept
```

### Count the likely scan hits, before an image is built

Not part of ac3. For each caselist with a report, the block takes the newest one, adds the lines in memory
and scans only them, with the run's own scan. It prints one line per caselist: how many new lines hold a
team code, school or tournament, and how many of those no acceptance covers. It prints no name, team code or
position id. It writes nothing to the bucket, leaves no copy, and stops on a Wednesday.

What the figures mean:

- **A position's line in `report.md` and its line in `schools.md` count as two**, as they do in the scan.
- **The two figures should be equal.** An acceptance remembers the hit's whole line, and no published
  report has these lines yet. The block still checks the acceptances in the bucket.
- **They can be a little high, never low, for that report.** The run looks for the names of parsed files
  only, less files set apart as another topic's. The block looks for those of every live disclosure on the
  topic up to the report's date.
- **A later week can add hits**, from new teams, new tournaments or positions the report did not have.
- **"Not counted" gives its reason**, and is not a zero. A note says when the stored report was counted with
  another taxonomy version; its lines are then this checkout's descriptions.

Rehearsed here against an in-memory S3 with invented bundles, manifests, a suppression list and an
acceptance. It printed the counts worked out separately (21 and 20 for Policy, 6 and 6 for LD), and the
bucket was the same before and after. Taking out the suppression filter, or the topic and date rule, changed
the counts. The added lines equalled the renderer's, byte for byte, on all three topics that have a taxonomy.

**Operator command** (expected runtime one to three minutes after the sign-in, an estimate: it reads every
weekly manifest of each caselist)

Where: your Mac, in a new terminal window

```bash
WORKTREE="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t69-a-report-says-what-each-position-argues"
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif ! cd "$WORKTREE"; then echo "STOP: no worktree at ${WORKTREE}"; elif ! aws sso login --profile debate-dev-evidence; then echo "STOP: the sign-in failed"; else .venv/bin/python - <<'PY'
import json
import re
import sys
from pathlib import Path


def stop(why):
    print(f"STOP: {why}")
    sys.exit(1)


sys.excepthook = lambda kind, *_: print(f"STOP: {kind.__name__}")

import boto3

from debate_core.application.caselist.landscape_state import SCAN_ACCEPTANCES_NAME, landscape_state_key
from debate_core.application.caselist.parse_sources import EnumeratedSource, _stored_rows, live_disclosures
from debate_core.application.caselist.path_parser import parse_disclosure_path
from debate_core.application.caselist.publish_plan import manifest_prefix, snapshot_of_manifest_key
from debate_core.application.caselist.suppression import PATH_HOLDS_KEY, SUPPRESSION_LIST_KEY
from debate_core.application.landscape_scan import ScanKind, pending_hits, scan_bundle
from debate_core.application.landscape_seeding import _disclosure
from debate_core.application.ports.evidence_store import ObjectInfo
from debate_core.application.ports.suppression import PathHoldEntry, SuppressionEntry, SuppressionState
from debate_core.application.tub.landscape_pages import newest_bundles
from debate_core.arguments.landscape.render import ARGUES_LEAD, _argues_lines
from debate_core.domain.landscape import first_seen_spellings
from debate_core.domain.landscape_pages import LANDSCAPE_PREFIX
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository

BUCKET = "debate-dev-evidence-a7508de8"
IN_REPORT = re.compile(r"(?:\*\*|#{3,4} ).*?\(`([a-z0-9-]+)`\)(?:: no labelled impact card\.|, a mechanism of .*)?(?:\*\*)?")
IN_SCHOOLS = re.compile(r"#### `([a-z0-9-]+)`")
NAMES = (ScanKind.TEAM_CODE, ScanKind.SCHOOL, ScanKind.TOURNAMENT)

s3 = boto3.Session(profile_name="debate-dev-evidence", region_name="us-east-1").client("s3")
topics = YamlTaxonomyRepository.load(Path("config/landscape"))


def listed(prefix):
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=prefix)
    return tuple(ObjectInfo(key=one["Key"], size=one["Size"]) for page in pages for one in page.get("Contents", ()))


def text(key, may_be_missing=False):
    try:
        return s3.get_object(Bucket=BUCKET, Key=key)["Body"].read().decode("utf-8")
    except s3.exceptions.NoSuchKey:
        if may_be_missing:
            return ""
        raise


def rows(key):
    return [line for line in text(key, may_be_missing=True).split("\n") if line.strip()]


def with_lines(markdown, heading, described):
    waiting, out, due = dict(described), [], None
    for line in markdown.split("\n"):
        out.append(line)
        if due is not None:
            out += _argues_lines(due)
            due = None
        elif found := heading.fullmatch(line):
            due = waiting.pop(found[1], None)
    return "\n".join(out)


def on_topic(caselist, snapshot, topic_id, state):
    topic_map, found = topics.topic_map(), {}
    topic = topic_map.topic(topic_id)
    for info in listed(manifest_prefix(caselist)):
        day = snapshot_of_manifest_key(caselist, info.key)
        if day is None:
            continue
        for digest, row in _stored_rows(info.key, caselist, day, text(info.key).splitlines()):
            found.setdefault(digest, []).append(row)
    if not found:
        stop("a caselist with a report has no weekly manifest")
    live = []
    for digest, held in found.items():
        one = EnumeratedSource(caselist, digest, held[0][1], held[0][2], None, tuple(sorted(row[0] for row in held)))
        live += [(digest, each) for each in live_disclosures(one, state)]
    tournaments = {one.path: parse_disclosure_path(one.path, event=topic.event).tournament for _, one in live}
    first_seen = first_seen_spellings((one.provenance_date, tournaments[one.path]) for _, one in live)
    kept = {}
    for digest, one in live:
        if one.path in kept or one.provenance_date > snapshot:
            continue
        resolved = topic_map.resolve_disclosure(
            caselist, one.provenance_date, tournaments[one.path], first_seen=first_seen
        )
        if resolved is not None and resolved.topic_id == topic_id:
            kept[one.path] = _disclosure(caselist, digest, one, topic)
    return list(kept.values())


def count(bundle, state):
    resolved = topics.resolve(bundle.caselist, bundle.snapshot)
    if resolved is None or resolved.taxonomy is None:
        return "not counted, its topic has no taxonomy in this checkout"
    taxonomy = resolved.taxonomy
    report = text(bundle.report.key)
    if f"| Topic | {taxonomy.topic_id} |" not in report.split("\n"):
        return "not counted, its report is on another topic than this checkout gives it"
    described = {one.id: one.description for one in taxonomy.active_positions if one.description.strip()}
    files = {"report.md": with_lines(report, IN_REPORT, described)}
    if bundle.school_view is not None:
        files["schools.md"] = with_lines(text(bundle.school_view.key), IN_SCHOOLS, described)
    files = {
        name: "\n".join(line if line.startswith(ARGUES_LEAD) else "" for line in full.split("\n"))
        for name, full in files.items()
    }
    if any(ARGUES_LEAD not in one for one in files.values()):
        return "not counted, a file of its report took no line"
    disclosures = on_topic(bundle.caselist, bundle.snapshot, taxonomy.topic_id, state)
    if not disclosures:
        return "not counted, no disclosure is on its topic"
    scanned = scan_bundle(files, disclosures, school_view_files=("schools.md",))
    hits = [hit for hit in scanned.hits if hit.kind in NAMES]
    accepted = {
        hit["key"]
        for line in rows(landscape_state_key(bundle.caselist, SCAN_ACCEPTANCES_NAME))
        for hit in json.loads(line)["hits"]
    }
    holding = {(hit.file, hit.line_number) for hit in hits}
    waiting = {(hit.file, hit.line_number) for hit in pending_hits(hits, frozenset(accepted))}
    other = "" if f"| Taxonomy version | {taxonomy.taxonomy_version} |" in report.split("\n") else " (this checkout's taxonomy is another version than the report's)"
    return f"{len(holding)} new lines hold a team code, school or tournament, {len(waiting)} of them not accepted{other}"


state = SuppressionState.from_entries(
    [SuppressionEntry.model_validate_json(line) for line in rows(SUPPRESSION_LIST_KEY)],
    [PathHoldEntry.model_validate_json(line) for line in rows(PATH_HOLDS_KEY)],
)
bundles = newest_bundles(listed(LANDSCAPE_PREFIX))
if not bundles:
    stop("no caselist has a report")
for caselist, bundle in sorted(bundles.items()):
    print(f"{caselist}: {count(bundle, state)}")
print("DONE")
PY
fi
```

Success looks like one line per caselist and then `DONE`. Send the PM every line. Without `DONE` the count
is not complete; send the line starting `STOP`.

**Result, run by the operator on 2026-12-26**

| Caselist | New lines that hold a team code, school or tournament | Of those, not accepted |
|---|---|---|
| hsld26 | 0 | 0 |
| hspolicy26 | 4 | 4 |

It ended with `DONE`, and neither line noted another taxonomy version, so both reports were counted with
this checkout's descriptions. No other caselist has a report. The 4 are lines, not positions: one position
can have a line in each file. The block does not say which lines they are or whether a word is an ordinary
one, by design. Until they are accepted or reworded, a weekly hspolicy26 report that still has those
positions is held by the scan. The way through is the held-week steps of
[`landscape-report-from-the-cloud-run.md`](../runbooks/landscape-report-from-the-cloud-run.md): read each
hit in the terminal, and accept only if none names a team.

## Follow-up work

1. **The coach's wordings above** would be one taxonomy change, later, by the PM's ruling. The descriptions
   are also in the model stage's prompt, so that task should check what a new wording does to its recorded
   answers.
2. **Position pages inside the budget** are a task the PM files, before `v1-e32-t70`. Its figures are under
   "For the position-page task" above.
3. **One sentence in the code's own notes is narrower than the ruling.** `landscape_scan.py`'s docstring says a
   hit in one of these lines is answered by rewording the description. The held-week steps also allow
   accepting it when it names no team. It changes nothing the scan does, and no code changed after the PM's
   ruling, so it is left for the next task that edits the file.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, complete. The code was read at `d330772`; everything after it, up to `f527143`, is the report, the guide and the Goal's phase.

* **ac1:** with the new lines taken out, every file of the bundle is the same as before, and the CSVs do not change. `pages.py` is untouched, so a stored report renders as it did.
* **ac2:** every new line is scanned for each school, team code, tournament and path, in `schools.md` too. The line's opening words can only add checking, so nothing can use them to pass the scan. A description is always written on one line, so no part of it can fall outside.
* **ac3:** closed by the PM's ruling on the operator's figures of 2026-12-26. The heaviest page is 146,051 bytes of 153,600, and the heaviest report part is 103,098, inside the 25% headroom. The lines add 118 bytes to that heaviest page.
* **Both of the report's operator blocks have been run, and neither needs running again.** The reviewer ran the ac3 block's first version with a stand-in for `aws`: it only read, and its added lines equalled the renderer's.
* **Checked by the reviewer:** 2,340 landscape tests of `debate_core` pass, the type check of the changed code is clean, and the spec, link and command-block checks pass at `f527143`.

**What to expect:** nothing shows until a weekly run image with this change is built and applied. The first hspolicy26 report from it will probably be held for 4 lines. The held-week steps cover it: accept them only if none names a team.

**For later tasks:** position pages have 7,549 bytes left and need their own task before `v1-e32-t70`; the coach's 20 wordings; and `landscape_scan.py`'s docstring, which should say that a hit in one of these lines may also be accepted.
