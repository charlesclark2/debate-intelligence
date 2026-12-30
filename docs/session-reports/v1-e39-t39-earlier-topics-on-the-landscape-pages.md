# Session report: v1-e39-t39-earlier-topics-on-the-landscape-pages

| | |
|---|---|
| Task | `v1-e39-t39-earlier-topics-on-the-landscape-pages` — The landscape pages keep each earlier topic's last report |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t39-earlier-topics-on-the-landscape-pages.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t39-earlier-topics-on-the-landscape-pages.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t39-earlier-topics-on-the-landscape-pages` |
| Session status | PARTIAL: a proposal, waiting for the PM's ruling. No product code is written |

## Summary

This is the proposal the spec asks for first. **I recommend reading each stored report's own `Topic` row**, from
its first 8 KB, and keeping the answer until that file changes. With 60 stored reports that adds about 0.4 to 1.1
seconds to the first load, and it needs no new grant. An index beside the reports would be faster, but it would stop
the annual purge or need a new grant. The topics' names can come from a file the site's image already holds.

**Look first at:**

1. **The task needs two more packages**, `debate_core.arguments` and `debate_core.integrations` (question 2).
2. **De-extinction's last stored report is an early one, and prod has none.** Dev's is the week of 2026-12-01, and the
   topic ran to 2026-12-21. The copy command refuses that report. One new report in dev would mend both (question 7).
3. **Any removal that touches a caselist deletes the school views of its earlier topics too**, and only the newest
   is made again (question 6).

The Goal stays `InProgress`, waiting for the ruling. The operator ran the listing on 2026-12-29: dev holds 7 reports and
prod none ([what each bucket holds](#what-each-bucket-holds)).

## The proposal

### 1. How a report's topic is known

| | Read each report's `Topic` row (recommended) | An index written at publish |
|---|---|---|
| Requests on a first load | One small read for each stored report but the newest | One |
| A rewritten report | Read again, alone, within five minutes | Wrong until its writer updates it |
| A removed report | Off the list within five minutes, with no read | Still named until its writer updates it |
| Reports already stored | Work as they are | Need a one-time fill in each environment |
| What must change | The site | The weekly run, the hand publish, the copy to prod, and the site |
| New grant | None. The role already has `s3:GetObject` on `reports/landscape/*`, which covers reading part of a file | See below |

**The index has no good place.** The role reads and lists only `reports/landscape/`. The annual purge stops at any
key there that is not `<caselist>/<date>/<known file>`, and a removal stops at an unknown file under a caselist it
reaches. Anywhere else needs a new grant, which is not allowed.

**What the first load costs.** Measured with made-up reports, the real S3 client and a stand-in for S3 on this Mac.
No record says how long S3 takes to answer the function, so I used two guesses, 30 and 100 ms a request.

| Stored reports, all caselists | Added reads | Added bytes | Added at 30 ms: one at a time / six at once | Added at 100 ms: one at a time / six at once |
|---|---|---|---|---|
| 10 | 8 | 66 KB | 0.28 s / 0.08 s | 0.84 s / 0.22 s |
| 30 | 28 | 229 KB | 0.98 s / 0.18 s | 2.94 s / 0.55 s |
| 60 | 58 | 475 KB | 2.15 s / 0.36 s | 6.19 s / 1.07 s |
| 120 | 118 | 967 KB | 4.28 s / 0.72 s | not run / 2.7 s, on a busy Mac |

* **I propose six reads at once.** An index would add one request, 0.03 or 0.1 s.
* **Today's own first load** took about 2.6 s in the same setup, nearly all of it rendering the two newest reports.
  The made-up school views are 1.5 and 0.8 MB, larger than the one `v1-e39-t17` measured (0.33 MB). The function's
  processor is slower than this Mac's.
* **After that:** a check every five minutes read nothing when nothing had changed, one row when one report was
  rewritten, and nothing when one was removed.
* **Opening an earlier topic** reads and renders that one report, about 1.3 s for a made-up LD report. It is dropped
  at the next five-minute check, so no old report is held longer than that.

* **Today's real number is small.** Dev holds 7 reports, so a first load would add 5 small reads. Prod holds none.

**Details of the rule**

* **8 KB is enough.** In a made-up header with every notice present and long, the row starts at byte 2,480.
* **A changed file is told by its key, size and time**, as `v1-e39-t17` does for the reports it holds. Our listing
  code does not carry the ETag, and adding it would change a widely used type for no gain.
* **Today's addresses do not wait for these reads.** If one fails, `/landscape` and the earlier topics answer 503, as
  the pages do now when the bucket fails.
* **A report whose row can't be read** is never listed as an earlier topic. If it is the newest, it shows as today
  under its caselist's name, and that caselist lists no earlier topics.

### 2. Where the name and event come from

**From `config/argument_taxonomy.yaml`, which the image already holds** for the Cut a card form. It has the same topic
ids as `topics.yaml`, with an event and a subject for each. It takes 0.06 s to read. The first letter is made a capital:

| Topic id | Shown as |
|---|---|
| `policy-2026-27-nhi` | Policy: National health insurance |
| `ld-2026-nov-dec-de-extinction` | LD: De-extinction |
| `ld-2027-jan-feb-military-ai` | LD: Artificial intelligence for offensive military operations |

* **An unknown topic shows its id**, with no event. If the file can't be read, every topic shows its id and the pages
  still work.
* **A test on the committed files** fails if a topic that can have a report is missing from this one.
* **The other choice is `topics.yaml`.** It has the shorter "Military AI", but no name for the policy topic, and the
  deploy script would have to add it to the image. `v1-e42-t36` will need it there too, so this can change later.

### 3. Which report stands for an earlier topic

**The one with the latest snapshot date that has a `report.md` on that topic.** The date is the one in the address, not
when the file was written, so publishing an old week again never makes it the last. Today's newest report is chosen the
same way.

* **This topic** is the topic of the caselist's newest report. So a topic whose dates are over stays there until the
  next topic's first report is published.
* **A week when two topics overlap** has one report for each caselist, on one topic, and its `Topic` row says which.
  LD's 2026-12-22 is such a week. Its report was written on 2026-12-26, so it is most likely on military AI.
  De-extinction's last report is then the one of 2026-12-01.
* **A topic that comes back** is This topic again, and is not also listed as earlier. When it ends again, its last
  report is the new one.

### 4. The addresses

Every address of today keeps its meaning: the caselist's newest report. The new ones put `/topics/<topic id>` after the
caselist:

| Today, the newest report | New, that topic's last report |
|---|---|
| `/landscape` | The same page, now with both lists |
| `/landscape/<caselist>` | `/landscape/<caselist>/topics/<topic id>` |
| `…/report/<part>` | `…/topics/<topic id>/report/<part>` |
| `…/schools` | `…/topics/<topic id>/schools` |
| `…/schools/<school>` | `…/topics/<topic id>/schools/<school>` |
| `…/schools/<school>/<team>` | `…/topics/<topic id>/schools/<school>/<team>` |
| `…/positions/<position id>` | `…/topics/<topic id>/positions/<position id>` |
| `…/positions/<position id>/2` and on | `…/topics/<topic id>/positions/<position id>/2` and on |

* **A new address always means that topic's last report.** If the topic comes back, a saved link shows its newest
  report, without the line that says it has ended.
* **Links inside a page stay on the same topic.** Reports are rendered with their addresses inside, so the renderer has
  to be told which kind it is making. Today's pages stay the same, byte for byte, and an existing test checks that.
* **Page weight.** The same code splits a long position, and it counts the longer links. On a made-up report, a position
  of two pages went from 114,215 and 67,473 bytes to 114,289 and 67,547, under 115,200. The front page of a school view
  with 200 schools went from 47,426 to 55,159, of 153,600.

### 5. A school view that has been deleted

The page says it is gone, within five minutes. The report itself stays, because the policy keeps it indefinitely. A
school's, team's or position's address then answers 404 with the same words, as today.

**Why no older week can take its place:**

1. The week is chosen by `report.md` alone. Whether it has a school view plays no part.
2. The school view is then looked up in that same week, by its own key. There is no second look.
3. I tried the rule on every arrangement of four weeks and two topics, with reports, school views and unfinished uploads
   present or missing: **8,192 checks, none wrong**. The same checks caught two planted faults: falling back to an older
   view (590 wrong) and skipping a week with no view (2,800 wrong). The build would keep this as a test.

**One limit.** If `report.md` itself were deleted, the week would not count as published and the one before would show,
as on today's pages. Neither a removal nor the annual purge deletes that file.

### 6. The copy from dev to prod

**An earlier topic's report in prod is found the same way.** The copy sends all eight files byte for byte, so the
`Topic` row goes with them, and `report.md` goes last. Prod's site has the same grants.

**But prod lists only what was published there, and today that is nothing.** The copy command can't bring dev's
de-extinction report over as it is: that report was written on 2026-12-03, and the command refuses one without the
"What it argues" lines, which `v1-e32-t69` added on 2026-12-26. Question 7 has the way round it.

### 7. The words, as drafts for the coach

| Where | Draft |
|---|---|
| First heading | This topic |
| Second heading | Earlier topics |
| A line in either list | LD: De-extinction (hsld26), through 2026-12-01: the report, positions by school |
| The same line, school view deleted | LD: De-extinction (hsld26), through 2026-12-01: the report. Its positions by school have been deleted. |
| Top of every page of an earlier topic | This topic has ended. This is the last report on it, through 2026-12-01. |
| The school view's page, once deleted | **Positions by school are gone.** The positions by school in this report, through 2026-12-01, have been deleted. An older week's are not shown in their place. |
| A page that is not in that report | That is not in this topic's last report |

With Policy and LD both listed, "Current topics" may read better than "This topic". The list says when a school view is
deleted because no link would lead to the page that says so.

### 8. The size of the build

* **Code:** the domain rule, the part of the site that holds reports, a read of a file's first bytes, the renderer's
  addresses, seven routes and six templates. About 250 lines. No Terraform, no run image and no change to the audit
  record.
* **Tests:** about 14 new test functions, shown failing first. The seven addresses also join the sign-in matrix, which
  adds about 98 short cases, one for each role and state of a session. I expect under 15 seconds in all.
* **Docs:** the landscape section of the evidence search runbook, and a line in the taxonomy guide.
* **My time:** under an hour, most of it test runs. Then one deploy of dev's tub, and the coach's look (ac5).

### 9. Questions for the PM

1. **Is the topic read from each report's own header?** I recommend yes, six at once, the first 8 KB.
2. **May the spec's packages gain `debate_core.arguments` and `debate_core.integrations`?** I recommend yes. The first
   holds the renderer that writes the links, as in `v1-e32-t71`. The second holds the S3 code, for reading part of a
   file.
3. **Do the names come from `config/argument_taxonomy.yaml`?** I recommend yes. It needs no change to the deploy, and
   debaters already see those words on the cut form.
4. **Is "last" the latest snapshot date, not the latest publish?** I recommend the snapshot date. The policy says "the
   last bundle published", which could be read either way.
5. **What happens to a past season's caselist?** Next September `hsld26` would still be under This topic, beside
   `hsld27`. I recommend that a caselist moves to Earlier topics once a later season's, with the same letters, has a
   report. Its address does not change.
6. **After a removal, are the school views of earlier topics made again?** I recommend no. The removal's plan names only
   the newest report to publish again, so the older ones stay deleted and the page says so.
7. **Is a de-extinction report of 2026-12-15 made in dev and copied to prod?** I recommend yes, if the coach still wants
   the topic. Dev's last one is of 2026-12-01, and 2026-12-15 is the last week wholly on it. A report made with today's
   build has the lines the copy needs, and prod's record says that it holds the weeks to 2026-12-15. It is an operator's
   step with the existing runbooks, and the build does not wait for it. Without it, dev shows 2026-12-01 and prod shows
   no de-extinction.
8. **What is the limit for the first load?** `ac4` points to `v1-e39-t17`, which recorded 494 ms but set no limit in
   seconds. I recommend this: with 60 stored reports and 30 ms a request, the topics add at most 1 second.
9. **Does the coach approve the words in section 7?** I recommend "Current topics" for the first heading, and the rest
   as drafted.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `earlier-topics-on-the-landscape-pages` | Not started | The spec forbids code before the PM's ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: stored snapshots by caselist and environment, the first load measured, an answer to each question, ruled on | NOT RUN | The listing is in, the first load is measured and each question has an answer. The PM's ruling is open |
| ac2: two topics listed by name, today's paths the newest, the earlier topic its last bundle | NOT RUN | After the ruling |
| ac3: sessions refused on every new route, a purged view said to be gone, the audit record | NOT RUN | After the ruling |
| ac4: first load and page weights within the limits | NOT RUN | After the ruling. Question 8 asks for the limit |
| ac5: a signed-in coach opens an earlier topic's last report in dev | NOT RUN | The operator's and the coach's, after a deploy |
| Node: `pytest packages/debate_api/tests packages/debate_core/tests -k landscape_pages` | NOT RUN | No code to test |

### Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 57 test files: 1,811 passed in 331 s. Its 2 files of slow tests had none to run. Exit 0 |
| `ruff check .`, `ruff format --check .`, `lint-imports` | Passed; 24 kept, 0 broken |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| `pyright` | Not run: no Python file changed |

**Left to the pull request's CI:** `tests/smoke` and the CLI's `bucket_mode` tests. No file in either changed.

The measuring scripts were scratch files and are not committed. No live request, AWS call or model call was made.

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

1. **Two packages are missing from `constraints.packages`** (question 2). I did not edit the spec.
2. **A file's time and size are used in place of its ETag**, which the spec offers as one way to weigh (section 1).

## Decisions and assumptions

* **Policy 1.28 is on dev**, which now has version 1.33, so that condition for the merge is met.
* **`v1-e32-t71` is on dev**, so the split positions the spec waits for are there.

## Operator follow-ups

### What each bucket holds

**Done.** The operator ran the block below on 2026-12-29:

| Bucket | Caselist | Snapshot | Report written | School view | Files |
|---|---|---|---|---|---|
| Dev | hsld26 | 2026-12-01 | 2026-12-03 | Yes | 8 |
| Dev | hsld26 | 2026-12-22 | 2026-12-26 | Yes | 8 |
| Dev | hspolicy26 | 2026-10-20 | 2026-10-27 | Yes | 7 |
| Dev | hspolicy26 | 2026-10-27 | 2026-10-31 | Yes | 7 |
| Dev | hspolicy26 | 2026-11-03 | 2026-11-06 | Yes | 8 |
| Dev | hspolicy26 | 2026-11-10 | 2026-11-12 | Yes | 8 |
| Dev | hspolicy26 | 2026-12-15 | 2026-12-17 | Yes | 8 |
| Prod | none | | | | |

No other key is under the prefix in either. The 7-file weeks are from before `school_rounds.csv` was added, and the
pages don't read that file. **Weeks are missing:** hsld26 has none of 2026-12-08 or 2026-12-15, and hspolicy26 none
from 2026-11-17 to 2026-12-08. The listing doesn't say why.

It lists the stored snapshots in dev and then prod, by caselist, and changes nothing. It prints dates, counts and
whether each week has its report and school view: no school, team or account number. A bucket that can't be read gives a
`STOP` line and the other is still read. I ran it here under zsh with a made-up `aws` command, not against a bucket.

**Operator command** (expected runtime under a minute, after the two sign-ins)
Where: your Mac, in any terminal window

```bash
for E in dev prod; do
  echo "== ${E}"
  if ! aws sso login --profile "debate-${E}-evidence" > /dev/null 2>&1; then
    echo "STOP: the ${E} sign-in failed"
  elif ! LISTED=$(aws s3api list-objects-v2 --no-cli-pager --region us-east-1 --profile "debate-${E}-evidence" --bucket "debate-${E}-evidence-a7508de8" --prefix reports/landscape/ --query 'Contents[].[Key,LastModified]' --output json 2> /dev/null); then
    echo "STOP: the ${E} bucket could not be listed"
  else
    printf '%s' "$LISTED" | python3 -I -c '
import json, re, sys
weeks, other = {}, 0
for key, written in json.loads(sys.stdin.read() or "null") or []:
    found = re.fullmatch(r"reports/landscape/([a-z]+[0-9]{2})/([0-9]{4}-[0-9]{2}-[0-9]{2})/([a-z_]+[.](?:md|csv))", key)
    if found:
        weeks.setdefault(found[1], {}).setdefault(found[2], {})[found[3]] = written[:10]
    else:
        other += 1
for caselist, found in sorted(weeks.items()):
    whole = [day for day in found if "report.md" in found[day]]
    print(f"{caselist}: {len(found)} snapshot(s), {len(whole)} with a report")
    for day, files in sorted(found.items()):
        report = files.get("report.md")
        said = f"report written {report}" if report else "NO REPORT"
        view = "yes" if "schools.md" in files else "NO"
        print(f"  {day}  {said}  school view {view}  {len(files)} file(s)")
print(f"caselists: {len(weeks)}, other keys: {other}")
'
  fi
done
```

Success looks like `== dev` and `== prod`, each with a line for every caselist, a line for every week under it, and a
last line that begins `caselists:`. `caselists: 0` in prod means that no landscape report is stored there. Send the PM
all the lines.

The listing can't say which topic a week is on, because only the report itself does. That 2026-12-01 is on de-extinction
comes from the record in `v1-e40-t19`'s report, and that 2026-12-22 is on military AI is inferred from its date.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
