# Session report: v1-e39-t39-earlier-topics-on-the-landscape-pages

| | |
|---|---|
| Task | `v1-e39-t39-earlier-topics-on-the-landscape-pages` — The landscape pages keep each earlier topic's last report |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t39-earlier-topics-on-the-landscape-pages.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t39-earlier-topics-on-the-landscape-pages.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t39-earlier-topics-on-the-landscape-pages` |
| Session status | PARTIAL: built and tested. ac5, the coach's look in dev, comes after the deploy |

## Summary

`/landscape` now lists **Current topics** and **Earlier topics** by name. An earlier topic's last report, and that
report's positions by school, are at new addresses under `/landscape/<caselist>/topics/<topic id>`. Every address of
today still shows the newest report, and its page is the same byte for byte.

**Only the tub has to be deployed.** There is no Terraform, no new grant, no change to the weekly run or to the copy to
prod, and nothing new in the bucket.

**Look first at:**

1. **The sample pages**, with made-up schools ([below](#sample-pages)).
2. **How change A is met.** A second lock was not enough. The function's shared pool has six threads, so six topic
   reads that hung would have stopped the newest reports too. The earlier topics now read on threads of their own.
3. **A fault that only a screenshot showed.** The line that a topic has ended pushed a report part's heading below its
   text on a wide screen. Two stylesheet rules mend it, and a browser test now covers it.

The affected run's slow part did not finish here, so the pull request's CI has to be green first
([commands](#commands-run)). The Goal stays `InProgress` for ac5, so this merges as partial. **I have no question for the PM.**

## How each ruling is met

The proposal the PM accepted, with its reasons and its tables, is this report at `c6efb87`.

| Change | How | The test that fails without it |
|---|---|---|
| A. A slow or failed read holds up nothing of today's | The topic rows and the earlier reports have a lock each and their own six threads. If the rows can't be read, `/landscape` and the earlier topics answer 503 | A read hangs until the test lets it go, while the newest report is opened, and again after five minutes |
| A. Two people opening one topic | The second waits for the first and gets the same pages | One read and one rendering counted |
| B. A past season | All of its topics are listed as earlier, at `/topics/` addresses. Today's address keeps its page | Today's pages compared with and without the later season |
| C. Five minutes from the read | An earlier report is read again five minutes after its read **began**, even if the listing shows no change. A failed check, or a read that itself takes five minutes, gives 503 | Six tests of the shelf |
| D. A bound on what is held | **Four reports**, the one being read included. The one unopened for longest makes room | Opens one more than fit |
| E. The topic id | Its shape is checked, then it is compared with the topics found. It reaches no key, log or message | A planted id is looked for in every key read, log line and page |
| F. Links stay on the topic | The renderer and the templates share one address for each report | Every link of a made-up topic is walked, with a position on several pages |
| G. The first 8 KB | Only lines that end inside it are read, and only the first table under "About this report" | Eight cut or misplaced rows |

**What the bound costs.** Four held reports of the size of a made-up policy report take about 12 MiB, and four of an LD
report about 6 MiB. Rendering one takes up to 111 MiB for a moment, as rendering a newest report does today. The
function has 2,048 MB.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `earlier-topics-on-the-landscape-pages` | Done, but for ac5 | Its command's tests pass; see ac2 to ac4 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: stored snapshots by caselist and environment, the first load measured, an answer to each question, ruled on | PASS | [The operator's listing](#what-each-bucket-holds), the proposal at `c6efb87`, and the PM's rulings of 2026-12-30 (UTC) |
| ac2: two topics listed by name, today's paths the newest, the earlier topic its last bundle and no older one, shown failing first | PASS | `test_landscape_pages_earlier_topics.py`, and `test_every_arrangement_of_four_weeks…`: 8,192 checks. [Red run](#shown-failing-first) |
| ac3: sessions refused on every new route, a purged view said to be gone within five minutes, the audit record | PASS | All seven routes are in `test_auth_authorization_matrix.py` and `test_exposure.py`. `test_a_deleted_school_view_is_said_to_be_gone…` and `test_a_view_of_an_earlier_topic_writes_the_same_record…` pass |
| ac4: the first load and each page's weight within the limits | PASS | [Figures below](#the-first-load-and-the-pages-weights) |
| ac5: a signed-in coach opens an earlier topic's last report in dev | NOT RUN | The operator's deploy and the coach's look, after the merge |

### The first load and the pages' weights

Made-up reports, the real S3 client, and a stand-in for S3 on this Mac that takes 30 ms a request. Medians of three.

| Stored reports | Newest reports, as today | Topics add | Limit | Then opening an earlier LD report |
|---|---|---|---|---|
| 7, as dev holds | 3.47 s | **0.04 s** (5 small reads) | 1 s | 1.20 s |
| 60 | 2.70 s | **0.36 s** (58 small reads) | 1 s | 0.94 s |

The heaviest page of each kind, with its script and stylesheet, on a made-up LD report with 160 schools and 320 teams:

| Page | Today's address | An earlier topic's | Limit |
|---|---|---|---|
| `/landscape` | 26,112 | the same page | 153,600 |
| Report | 27,235 | 27,582 | 153,600 |
| Part of the report | 58,813 | 59,052 | 153,600 |
| Positions by school, front page | 42,529 | 49,320 | 153,600 |
| School | 27,590 | 27,793 | 153,600 |
| Team | 27,392 | 27,559 | 153,600 |
| Position | 49,593 | 49,724 | 115,200 |

A made-up position with 3,000 other rows is split, and each of its pages stays under 115,200.

**The weekly report's own size check measures today's addresses.** An earlier topic's longer links make the front page
of its positions by school about a sixth heavier, which that check does not see.

### Sample pages

Made with `tests/fixtures/landscape/golden`, whose schools are invented. They are on this Mac and not in the repository.

**Operator command** (expected runtime seconds)
Where: the Mac this session ran on, in any terminal window

```bash
open /private/tmp/claude-501/s/905302902442/scratchpad/t39/sample-pages/*.html
```

Success looks like four browser tabs: `/landscape` with two current topics and one earlier one, the earlier report's
front page, its deleted positions by school, and `/landscape` after that deletion. Their links lead nowhere.

### Shown failing first

* **Red run.** With the new code in place but no report's topic recognized, which is the site as it was, 25 tests
  failed. All the tests of the list, the earlier pages and the shelf's reads were among them.
* **20 planted faults, one or more for each change.** Nineteen were caught at once. The other, a replaced report not
  noticed, passed because my test's clock was wrong. I corrected the test, and it now catches that fault.
* **The layout fault.** Without the two stylesheet rules the browser test fails at both laptop sizes.

### Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 234 test files: **7,770 passed** in 549 s. The 600-second limit then stopped the slow tests at 12 of 93, with none failed (exit 124). Other sessions were loading the Mac |
| The slow browser tests of the site's look and of the search pages, by name, since the stylesheet changed | 43 passed in 38 s. The one added after that passes at all three screen sizes |
| `ruff check .`, `ruff format --check .`, `pyright` (whole project), `lint-imports` | Passed; 0 errors; 24 kept, 0 broken |
| `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |

**Left to the pull request's CI:** `tests/smoke` and the CLI's `bucket_mode` tests, where no file changed, and
the slow tests that the limit cut off. Those must be green before the merge.

No live request, AWS call or model call was made, and no real bucket was read.

## Files changed

* **`debate_core.domain.landscape_topics`** (new): reads the topic row, tells a past season, gives a report's address.
* **`debate_core.application.tub.landscape_pages`**: which report is a topic's last, and how the earlier ones are read
  and held. `landscape_topic_names` (new) names them.
* **`debate_core.arguments.landscape.pages`**: the links take the report's address.
* **`debate_core.integrations.s3.earlier_reports`** (new): a file's first bytes, and threads of its own.
* **`debate_api`**: seven routes on the handlers of today, the templates, two stylesheet rules and the wiring.
* **Docs:** the evidence search runbook, the landscape taxonomy guide, `debate_api`'s README and the spec's amendment.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 34 test functions, and 98 cases in the sign-in matrix | 0 | About 5, and 4 more in the slow browser tests |

Three golden pages changed, all `/landscape` itself.

## Deviations from the spec

1. **Two packages joined `constraints.packages`**, as the PM ruled. The spec has a dated amendment.
2. **The stylesheet changed**, so its address in every page has a new digest, as after any change to it. The golden pages
   mask that digest, and otherwise only `/landscape` differs.

## Decisions and assumptions

* **A past season's newest report whose topic can't be read** stays under Current topics, by its caselist's name. It has
  no topic id, so it has no `/topics/` address to link to.
* **A current topic's own `/topics/` address** shows the newest report as today's address does, with today's links. A
  page that is not in it uses the new words.
* **A school view that is not there is said to be deleted**, in both lists. Every report in dev has one.
* **An earlier report's text is read again every five minutes while people use it**, about a second each time. That
  is the plain reading of change C.

## Operator follow-ups

After the merge, dev's tub is deployed with the runbook's
[usual steps](../runbooks/evidence-search.md#the-landscape-pages), and the coach opens **Landscape**, then an earlier
topic. In dev that is most likely LD: De-extinction, through 2026-12-01: its topic is in the report itself, which this
session has not read. Prod needs the same deploy but had no landscape report on 2026-12-29.

### What each bucket holds

The operator's listing of 2026-12-29. The block is in this report at `c6efb87`.

| Bucket | Caselist | Snapshots with a report | School views |
|---|---|---|---|
| Dev | hsld26 | 2026-12-01, 2026-12-22 | Both |
| Dev | hspolicy26 | 2026-10-20, 2026-10-27, 2026-11-03, 2026-11-10, 2026-12-15 | All five |
| Prod | none | | |

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, partial at 8627ff5. Only ac5 is open: the coach's look on dev after its next tub deploy. The PM read
the change against the seven rulings, A to G, and the seven approved wordings, and all are met. Joined with today's dev
(80a6e91, no clash), 5,455 tests of the tub, the landscape, the domain, the documents and the specs pass. So do 92 of the
API's 95 slow tests, which include the ones this task's own run did not reach. The other three are one search page test
at three screen sizes, which also fails on dev in the PM's container and is left to CI. ruff, pyright on the changed files,
the import contracts and the spec validation are clean. The coach looked at the four sample pages and says they look right.

The PM planted 14 faults, and the tests catch 12. The other two leave a second guard standing, so no page shows anything
wrong: without the shape check, a topic is still only looked up among the topics found; and a removed report that stays in
memory is still never served, because its files must match the newest listing.

Rulings on the deviations:
1. **The two stylesheet rules:** fine. They mend a fault this task's own line would have caused.
2. **A past season's report whose topic can't be read stays under Current topics by its caselist's name:** fine.
3. **The weekly size check doesn't count the longer links of earlier addresses:** fine, because the pages are far below
   the limit.
