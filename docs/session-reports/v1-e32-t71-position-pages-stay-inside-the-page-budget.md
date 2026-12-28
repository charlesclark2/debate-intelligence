# Session report: v1-e32-t71-position-pages-stay-inside-the-page-budget

| | |
|---|---|
| Task | `v1-e32-t71-position-pages-stay-inside-the-page-budget` — A position's page in the school view is split before it passes the page budget, with every team kept |
| Spec | [`plan_specs/v1/e32-argument-landscape/t71-position-pages-stay-inside-the-page-budget.yaml`](../../plan_specs/v1/e32-argument-landscape/t71-position-pages-stay-inside-the-page-budget.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t71-position-pages-stay-inside-the-page-budget` |
| Session status | PARTIAL: ac6 is the operator's, after a deploy |

## Summary

A position whose page would send more than 115,200 bytes is now on several linked pages, each at or under
that, with every team on exactly one. The cut is made where the site cuts `schools.md`, so a deploy of the
tub mends every stored report. `schools.md` and `report.md` do not change, and a position under the limit
keeps its one page, byte for byte.

ac1 to ac5 pass. **ac6 is the operator's**, after a deploy, so the Goal stays `InProgress` and the task
closes as partial.

**Look first at:**

1. **A position's table is in order of rounds, not grouped by school**, and it has no school headings. So a
   school whose teams read the position a different number of rounds can be on two pages, as its rows are
   already apart in the one long table. A page still ends between two rows of different schools.
2. **The page never gave a count of teams.** A position on several pages now gives it, on its first.
3. **The deploy that ac6 needs also carries `v1-e42-t11`**, if dev's tub does not have it yet. That changes
   the order of the deploy (Operator follow-ups).

The report's own parts are not split. `v1-e32-t69`'s operator measured the heaviest at 103,098 bytes, under
115,200.

## Size of each page

Every figure includes the 28,672 bytes allowed for the frame. All schools and teams are made up.

| Made-up position | As one page | Its pages |
|---|---|---|
| At the limit, 425 rows | 115,200 | One page, 115,200 |
| One byte over, 425 rows | 115,201 | 114,582 and 30,225 |
| **The heaviest real one's size**, 580 rows | 146,051 | 114,949 and 60,708 |
| **Twice that**, 1,301 rows | 292,102 | 114,557, 114,897, 114,391 and 36,687 |
| A school too long for a page, 1,562 rows | 295,993 | 114,646, 114,874, 114,878 and 40,898 |

What the site really sends is a little less than each figure, because its frame is smaller than the
allowance. The tests check both.

## What a reader sees

* **Addresses.** `/landscape/<caselist>/positions/<position id>` is the first page. The rest are the same
  address with `/2`, `/3` and on, the way a team's page is under its school's.
* **On each page:** the position as the heading, *Page 2 of 4.*, and the links *Previous: page 1 of 4* and
  *Next: page 3 of 4*, above the table and again below it. The browser tab says the page too.
* **On the first page only:** *1,301 teams in all.* and `v1-e32-t69`'s line.
* **When one school's rows run onto a next page,** that page opens with *&lt;school&gt;, continued from page 1.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `position-pages-stay-inside-the-page-bud` (Position pages) | Done | Its command passes: 229 passed in 47.6 s |

## Acceptance criteria

The new tests are in `packages/debate_api/tests/test_landscape_pages_split_positions.py`. **Red first:** with
the limit, the fields and the route in place and nothing cut, 7 failed at their assertions and 1 passed, the
not-found test. **Then 8 passed.** Two planted breaks show that the eighth test can fail: accepting `02`, and
serving `/1`.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: both sizes in pages of 115,200 or less as the site sends them; under the limit, one page as before | PASS | Three cases of `test_a_long_position_is_sent_in_pages_inside_the_limit_…` weigh each response with its script and stylesheet. `test_a_position_at_the_limit_keeps_its_one_page_and_one_byte_more_makes_two` compares the kept page with the uncut one. `test_landscape_pages_golden.py` passes with no golden page changed |
| ac2: put back together, every row once and in order | PASS | The same three cases compare the pages' rows with the uncut table, on both sizes and the long school. They also check where each page ends |
| ac3: today's address is the first page, every link and anchor lands, a page that does not exist is not found | PASS | One test follows every link from `/landscape` and checks that each anchor is on its page. Another asks for 14 pages that do not exist, among them `0`, `1`, `02`, `+2`, `2.0` and a full-width `２`: all 404, no audit record |
| ac4: ended sessions refused in the matrix, the same audit record | PASS | The new address is a row of `test_auth_authorization_matrix.py` and of `test_exposure.py`. The first and second page write the same record, compared whole, and a record that can't be written stops the page |
| ac5: the run's and the site's figures agree on every page; the runbook says what an older image names | PASS | Each body the site sends has exactly the bytes `measure_school_view` gives. The note is in `landscape-report-from-the-cloud-run.md`, step 3, under `pages_over_budget` |
| ac6: the coach reads the heaviest position's pages, and none is over on the newest policy report | NOT RUN | The operator's and the coach's, after a deploy of dev's tub, not on a Wednesday. The block is below |

**A middle page in Chromium**, at three screen sizes: no serious accessibility or contrast fault, no sideways
scroll, both link lists found by their names, and *Next* and *Previous* followed by keyboard. 3 passed.

**Planted breaks.** Fourteen, each caught at an assertion. They include the limit off by one, the links or
the first page's words left out of the weight, characters counted for bytes, a school or a team parted
needlessly, a link to `/1`, and later pages not measured. Two were missed at first, the first page's words
and the *continued* line. The long-school case was made heavier until both failed.

### Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 303 of 967 test files: 9,151 passed in 477 s, then 62 slow tests passed in 63 s, exit 0 |
| `ruff format --check .`, `ruff check .` | Passed |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/validate_specs.py`, `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |

**Left to the pull request's CI:** `tests/smoke` and the CLI's `bucket_mode` tests. No file in either
changed.

## Files changed

* **`packages/debate_core/src/debate_core`:** `domain/landscape_pages.py` has the limit, beside the budget.
  `arguments/landscape/pages.py` makes the cut. `application/landscape_page_sizes.py` weighs each page.
* **`packages/debate_api/src/debate_api`:** the new address in `landscape_pages.py` and `routes.py`, and the
  page's place in the title of `landscape_piece.html`. No stylesheet or script changed.
* **`packages/debate_api/tests`:** one new file, one browser test, and a row each in the matrix and exposure
  tests.
* **`docs`:** the two landscape runbook passages and the page-budget paragraph of `landscape-taxonomy.md`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 7 tests with 11 cases, and the new address in two existing tests (14 matrix cases) | 0 | About 6 fast and 5 slow |

The matrix cases are access control, one for each role and state of a session.

## Deviations from the spec

1. **"Its heading is repeated".** A position's table has no school headings: each row names its school. So
   the *continued* line does that job, and only when one school's run of rows is parted.
2. **No anchor moves, so none is redirected.** Only table rows go to later pages, and a row has no anchor.
   Today the one link to a position is in the school view's contents, and it goes to the first page. The
   report, school and team pages link to no position.

## Decisions and assumptions

* **One team too long for a page** is kept whole on a page of its own, by test, and the measure names it once
  it passes the budget. A real one can't come near: a team has at most one row for each side of a position.
* **Pages are filled in order**, so the last can be short: one byte over the limit gives pages of 421 and 4
  rows. Even pages would move teams between addresses each week.
* **The added words are in the page's body**, not its frame, so the run weighs them exactly.
* **The run's list names such a page** `invented-da, page 2 of 3`. Its kind is still `position`, in the audit
  record too.
* **A section that is not some text and then one table stays one page.** No report writes one.

## Operator follow-ups

### ac6: measure the newest policy report, after dev's tub is deployed

**First, the deploy.** It is step 8 of [the runbook](../runbooks/evidence-search.md), from `tub-deploy-dev`
at the new `origin/dev`. Dev also holds `v1-e42-t11`, which changes the prompt that web cuts use. If dev's
tub does not have it yet, step 8's order applies: turn cutting off, deploy the tub, then the cut worker. **The
PM says which before the deploy.**

**Then this block.** It finds and reads the newest report as the site does and measures it with the site's
own code. It prints the report's date, kinds, counts and bytes, and no school, team or position. It changes
nothing in the bucket and keeps no copy. Last, it opens the heaviest position on the dev tub in your browser.
It stops on a Wednesday in Chicago, and on a checkout without this task (`STOP: ImportError`). I ran it here
against a made-up bucket.

**Operator command** (expected runtime under a minute, after the sign-in)
Where: your Mac, in a new terminal window

```bash
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/tub-deploy-dev"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday in Chicago, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif ! cd "$WT"; then echo "STOP: no worktree at ${WT}"; elif ! aws sso login --profile debate-dev-evidence; then echo "STOP: the sign-in failed"; else .venv/bin/python - <<'PY'
import asyncio
import subprocess
import sys
from datetime import UTC, datetime

sys.excepthook = lambda kind, *_: print(f"STOP: {kind.__name__}")

import boto3

from debate_core.application.landscape_page_sizes import measure_school_view
from debate_core.application.tub.landscape_pages import LandscapeShelf
from debate_core.arguments.landscape.pages import position_href, render_report, render_school_view
from debate_core.domain.landscape_pages import PAGE_FRAME_ALLOWANCE, POSITION_PAGE_LIMIT
from debate_core.integrations.s3 import S3EvidenceObjectStore

CASELIST = "hspolicy26"
client = boto3.Session(profile_name="debate-dev-evidence", region_name="us-east-1").client("s3")
store = S3EvidenceObjectStore(bucket="debate-dev-evidence-a7508de8", client=client)
shelf = LandscapeShelf(store, prepare=lambda bundle: bundle, clock=lambda: datetime.now(UTC))
bundle = asyncio.run(shelf.bundles())[CASELIST].prepared
if bundle.school_view_markdown is None:
    print("STOP: the newest policy report has no school view")
    sys.exit(1)

sizes = {}
for page in measure_school_view(bundle.school_view_markdown, CASELIST).pages:
    sizes.setdefault(f"{page.kind.value} pages", []).append(page.bytes)
parts = render_report(bundle.report_markdown, CASELIST).parts
sizes["report parts"] = [len(one.body_html.encode()) + PAGE_FRAME_ALLOWANCE for one in parts]
print(f"newest policy report: {bundle.snapshot}")
over = 0
for kind, found in sizes.items():
    past = sum(size > POSITION_PAGE_LIMIT for size in found)
    over += past
    print(f"{kind}: {len(found):,}, the heaviest {max(found, default=0):,} bytes, over {POSITION_PAGE_LIMIT:,}: {past}")

kinds = render_school_view(bundle.school_view_markdown, CASELIST).kinds
positions = [(one, *one.later_pages) for kind in kinds for one in kind.positions]
heaviest = max(positions, key=lambda pages: sum(len(page.body_html.encode()) for page in pages))
print(f"positions: {len(positions)}, on more than one page: {sum(len(pages) > 1 for pages in positions)}")
print(f"the heaviest position: {len(heaviest)} pages of {[len(page.body_html.encode()) + PAGE_FRAME_ALLOWANCE for page in heaviest]} bytes")
print("DONE, none over" if not over else "DONE, SOME OVER")
subprocess.run(["open", "https://tub.dev.wfbdebate.com" + position_href(CASELIST, heaviest[0].path)], check=False)
PY
fi
```

Success looks like `over 115,200: 0` on every line, `on more than one page` above zero, and
`DONE, none over`. Send the PM all the lines, or the line that starts `STOP`.

**Then the coach**, signed in on the page it opened, goes from page to page to the last one and back. Each
page says which it is, and the first gives the count of teams.

### Until the next run image

The weekly run may name a policy position as over the budget, though the site no longer sends that page. It
is harmless, and no image is needed for it.

## Follow-up work

None.


## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, partial, at e115c71. `ac1` to `ac5` pass. `ac6` is the operator's and the coach's, after the next deploy of dev's tub.

Checked by the PM, joined with dev on 2026-12-28:

* The tests of the web API, of core's arguments and domain, and of the specs and docs pass (6,877), and so do 17 slow browser tests. The rest is CI's, which must be green.
* **Nine faults planted, all caught:** the limit off by one, the page's frame left out of the weight, a row lost, characters counted for bytes, a school parted with no need, a link to `/1`, the address `/02` accepted, later pages left out of the measure, and the new addresses open to someone signed out.
* The diff holds no real school, team or student.

**The three notes, ruled:**

1. **A school may be on more than one page.** Accepted. The table is in order of rounds, so a school's teams never stood together, and the spec's "between two schools" can only mean between rows of different schools. "Continued from page 1" is right where one school's run of rows is parted. Sorting by school would change what every reader sees now, and it isn't wanted.
2. **The count of teams on the first page.** Accepted. The spec asks for it, and it tells a reader that the first page is not the whole list. A position on one page stays as it is.
3. **The deploy.** This goes out in the one dev deploy that follows v1-e42-t23 and v1-e42-t26, and needs none of its own: cutting off, the tub, then the cut worker. The `ac6` block runs after it, and not on a Wednesday.

It merges in either order with v1-e42-t05. The one runbook they share merges cleanly.
