# Session report: v1-e32-t72-devs-finished-landscape-report-is-copied-to-prod

| | |
|---|---|
| Task | `v1-e32-t72-devs-finished-landscape-report-is-copied-to-prod` — One command copies dev's finished landscape report to prod, after checking that it was accepted |
| Spec | [`plan_specs/v1/e32-argument-landscape/t72-devs-finished-landscape-report-is-copied-to-prod.yaml`](../../plan_specs/v1/e32-argument-landscape/t72-devs-finished-landscape-report-is-copied-to-prod.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t72-devs-finished-landscape-report-is-copied-to-prod` |
| Session status | PARTIAL: ac6 is the operator's, after the merge and a release |

## Summary

Two commands copy one caselist's finished landscape report, eight files, from dev's bucket to prod's.
`landscape copy save` runs in dev: it checks the report and saves it beside the data directory. `landscape
copy upload` runs in prod: it checks again, uploads with `report.md` last, reads each file back and deletes
the saved copy. Each is a dry run without `--execute`, and the upload also needs `--confirm-prod`. The
runbook has the weekly order.

ac1 to ac5 pass. **ac6 is the operator's**, after the merge and a release, so the Goal stays `InProgress` and
the task closes as partial. No session command reached AWS, and nothing was written to prod.

**Look first at:**

1. **How a late removal is told, and what that can miss** (the next section).
2. **The affected run found two failures, both mine, now fixed** (Commands run).
3. **Five questions**, at the end of this report. The first is a sentence in the data-use policy.

**`v1-e32-t71` changes nothing in the eight stored files.** Its commit, `07be202`, changes how the site cuts
`schools.md` into pages. It does not touch `render.py`, which writes the files, or any golden report.

## How a removal after the report is told

**Two recorded times are compared.**

* **When the report was written:** the oldest write time of the three school views in dev's bucket. A removal
  deletes all three, so a report built again has newer ones. `report.md`'s own time would not do, because a
  publish leaves an unchanged file alone.
* **When a removal happened:** the recorded time of every entry on the suppression list and in the removal
  log. The first step reads dev's and the second reads prod's. The list is read too, because a removal that
  was killed partway is only there.

A removal counts as later unless it was recorded more than 15 minutes before the report. That is the margin
the removal code already allows for clocks. It is passed over only when a finished removal's own record names
other caselists alone.

**The second step also checks without clocks.** Every disclosure the report was made from must be in prod, by
its digest. A removal made in prod alone is caught there.

| It can miss | How likely |
|---|---|
| A report published by hand after the removal, from a working copy restored before it | Needs an old copy that the runbook says to delete |
| A takedown made outside the tool | Neither bucket records one |
| A removal in dev between the two steps | At most two hours, because an older saved copy is refused. The same removal made in prod is caught |
| A publish killed after the school views and before `report.md` | `report.md` would be the older one. It is circuit-wide and names no school |

**It can also stop for nothing.** If prod's removal is recorded after dev was already rebuilt without the
disclosure, the copy stops, and publishing in dev again uploads nothing. The runbook says to wait for the
next weekly report.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `devs-finished-landscape-report-is-copied` (Landscape copy) | Done | `-k landscape_copy` on the three files that hold matching tests: 37 passed in 32 s. The node's command collects both whole test folders, so I ran it on those files alone |

## Acceptance criteria

The core tests are in `test_landscape_copy.py`, the command's in `test_landscape_copy_command.py`. **Red
first:** with a skeleton that copied and checked nothing, 25 of the 26 core cases failed. The other says that
an earlier removal stops nothing, and a planted break fails it. Planted breaks also fail the removal cases
added or changed after that run. With no command registered, all 8 command tests failed, and so did the check
that lists every command.

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: eight files in prod byte for byte, `report.md` last, each read back; a second run uploads nothing | PASS | `test_both_steps_end_with_the_eight_files_in_prod_and_a_second_run_uploads_nothing`; a file that reads back differently stops before `report.md`; a dry run of either step writes nothing |
| ac2: one open scan hit is refused with the count and no word of it; passes once accepted | PASS | `test_an_open_scan_hit_stops_the_copy_until_its_acceptance_is_saved` on a report built by the real run. The command's test looks for the hit's words in the output and the log |
| ac3: every other stop, each with its own reason, prod unchanged | PASS | 10 cases for the first step, which has no way to reach prod, and the second step's cases, which compare prod's bucket before and after. The run lock is also held through the command |
| ac4: no school, team code or path printed or logged, `--json` included; the local copy gone after success, stop and interruption | PASS | The command's tests read the plain output, `--json` and the log. The interruptions are Control-C, a closed window and a request to stop |
| ac5: the runbook's weekly order | PASS | "The landscape reports, after the week's disclosures" in [caselist-cutover.md](../runbooks/caselist-cutover.md): five blocks, what each prints and a table of every stop. `zsh -n` is clean, and all five ran under zsh with made-up `aws` and `debate-research` commands. The last deleted only this command's copies |
| ac6: one real week of `hsld26` and `hspolicy26`, not on a Wednesday, and the live site shows it | NOT RUN | The operator's. The blocks are below |

**Planted breaks.** 20 in the code, each caught. They include the acceptances not read, the read-back not
compared, the suppression list or the log not read, Wednesday taken in UTC, and the margin doubled.

### Commands run

| Command | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | 244 of 976 test files: **2 failed**, 6,550 passed in 337 s; then 12 slow tests passed in 23 s |
| `pytest tests/docs/test_prod_publish_checks.py`, after the fix | 46 passed. With the deletion block's name pattern widened, 1 failed as it should |
| `pytest test_landscape_copy.py`, in one process | 27 passed in 2.9 s |
| `pytest test_landscape_copy_command.py` | 8 passed in 9.7 s |
| `pytest tests/smoke/test_landscape_smoke.py -k no_bucket` | 4 passed in 6.5 s |
| `ruff check .`, `ruff format --check .`, `pyright` on the whole project | Passed, 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `validate_specs.py`, `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK |

**The two failures** were in the runbook's own tests, which allowed one block with `rm -rf` in the hand-publish
section. My section adds a second. The tests now expect the two, and hold mine to its exact line, so it can
delete only this command's copies. The affected set was not run again, because only that test file changed
after it.

**Left to the pull request's CI:** the rest of `tests/smoke` and of the CLI's `bucket_mode` tests. The cases I
changed in both ran here.

## Files changed

* **`packages/debate_core/src/debate_core/application`:** `landscape_copy.py` is new and holds both steps.
  `landscape_seeding.py` now has one rule for which disclosures a report is made from, shared by the report
  and the copy's scan. The report's own behavior is unchanged, and its 86 tests passed on that commit alone.
* **`packages/debate_cli/src/debate_cli`:** `commands/landscape_copy.py` is new. The registry, the container
  and `bucket_lock.py` have small additions.
* **`docs/runbooks/caselist-cutover.md`:** the new section, and a line at the home move that says to delete it
  with the commands.
* **Tests:** two new files, and additions to four.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 39 cases: 37 in 16 new test functions, and 2 on an existing smoke test | 0 | About 16 |

That is over both limits because each stop needs its own test (ac3), and the stops guard removals and names.
Most of the seconds are the command's tests, which run the real command on made-up buckets.

## Deviations from the spec

1. **Five stops the spec does not list:** another topic than the report's, no saved copy, a saved copy over
   two hours old, a file that reads back differently, and a disclosure removed in prod alone. The read-back
   stop is the only one that can come after a write, so it alone can leave part of a week in prod. Running
   both steps again sends what differs.
2. **The check on prod's weeks covers every week behind the report**, not only its own week.
3. **An over-budget page is named by its kind and size, and a position also by its id.** A school's or team's
   page can't be named, because its name is a school.
4. **Two test files outside the task's packages changed:** `tests/smoke/test_landscape_smoke.py` and
   `tests/docs/test_prod_publish_checks.py`. Both check what this task adds to.

## Decisions and assumptions

* **Dev's lock is only read**, before the files and again after, so a run that starts in between stops the
  copy.
* **When dev has no parsed index for the report's parser**, the scan counts every disclosure. It can then find
  more hits than the publish did, never fewer.
* **An upload without `--confirm-prod` is a stop**, so it deletes the saved copy. A command in the wrong
  environment is refused before it looks at anything, and deletes nothing.
* **A process killed with `kill -9` leaves its copy.** The runbook's last block deletes it.
* **The AWS libraries' debug records can hold a path on the Mac**, never a school. The command turns no
  logging on, so nothing shows them.
* **No infrastructure change is needed.** By the Terraform, the everyday prod profile can already write the
  bucket, and the site can already read `reports/landscape/`.

## Operator follow-ups

### ac6: copy one real week to prod

**When.** After this task is merged and a dev release holds it, on Thursday or a later day before the next
Wednesday. The report must come from a weekly run image that carries `v1-e32-t69`. If it does not, the first
block stops with `LANDSCAPE_COPY_REPORT_HAS_NO_ARGUES_LINES`, and the copy waits for the next weekly run.

**The order.** Prepare, publish the week's disclosures, then four blocks for `hsld26`, the same four for
`hspolicy26`, the deletion, and a look at the site. Use one terminal window. A stop writes nothing to prod,
except `LANDSCAPE_COPY_READ_BACK_DIFFERS`. After any stop, look it up in
[the runbook's table](../runbooks/caselist-cutover.md#the-landscape-reports-after-the-weeks-disclosures) and
begin that caselist again at its first block.

**1. Prepare.** It brings the worktree up to date and installs the newest dev release.

**Operator command** (expected runtime ~3 min)
Where: your Mac, in a new terminal window

```bash
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/caselist-credentials-dev"
cd "$WT" || echo "STOP: the worktree is missing: $WT"
git fetch origin
git switch --detach origin/dev
TAG="$(gh release list --repo charlesclark2/debate-intelligence --limit 1 --json tagName --jq '.[0].tagName')"
git fetch origin tag "$TAG" --no-tags
if git cat-file -e "${TAG}:packages/debate_core/src/debate_core/application/landscape_copy.py"; then
  scripts/install_channel.sh "$TAG" 2>&1 | tail -5
else
  TAG=""
  echo "STOP: the newest release has no v1-e32-t72; wait for the one after its merge"
fi
```

Success ends with `Installed debate-research <version> from <tag> at <path>.`

**2. The week's disclosures to prod.** Follow steps 1, 2, 5 and 8 of
[the hand publish](../runbooks/caselist-cutover.md#until-the-promotion-prod-is-published-by-hand), in the same
window. Skip this if prod already holds the week.

**3. The first step, dry run, for `hsld26`.** Change `WEEK` to the snapshot that step 2 published.

**Operator command** (expected runtime ~1 to 3 min)
Where: the same window

```bash
WEEK=2026-12-29
CASELIST=hsld26
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(TZ=America/Chicago date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ -z "$CASELIST" ]] || ! printf '%s' "$WEEK" | grep -qE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'; then
  echo "STOP: set CASELIST and WEEK first"
elif [[ ! -f "${WT}/config/landscape/topics.yaml" ]]; then
  echo "STOP: no topics.yaml under WT"
else
  aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research landscape copy save --caselist "$CASELIST" --snapshot "$WEEK" --config-dir "${WT}/config/landscape"
  echo "exit $?"
fi
```

Success looks like eight files, each `SAVE`, `report.md` last, then `Nothing was saved.` and `exit 0`. Send
the PM any line that begins `Over the page budget`. It stops nothing.

**4. The first step, saving.**

**Operator command** (expected runtime ~1 to 3 min)
Where: the same window

```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(TZ=America/Chicago date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ -z "$CASELIST" ]] || ! printf '%s' "$WEEK" | grep -qE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'; then
  echo "STOP: set CASELIST and WEEK first"
elif [[ ! -f "${WT}/config/landscape/topics.yaml" ]]; then
  echo "STOP: no topics.yaml under WT"
else
  aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research landscape copy save --caselist "$CASELIST" --snapshot "$WEEK" --config-dir "${WT}/config/landscape" --execute
  echo "exit $?"
fi
```

Success looks like the same table, `Saved beside the data directory.` and `exit 0`. Go on within two hours.

**5. The second step, dry run.** It reads prod and writes nothing.

**Operator command** (expected runtime ~1 to 2 min)
Where: the same window

```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(TZ=America/Chicago date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ -z "$CASELIST" ]] || ! printf '%s' "$WEEK" | grep -qE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'; then
  echo "STOP: set CASELIST and WEEK first"
else
  aws sso login --profile debate-prod-evidence && cd "$HOME" && env DEBATE_ENV=prod debate-research landscape copy upload --caselist "$CASELIST" --snapshot "$WEEK"
  echo "exit $?"
fi
```

Success looks like eight files, each `UPLOAD` or `UNCHANGED`, then `Nothing was uploaded.` and `exit 0`.

**6. The second step, uploading. This writes to prod.**

**Operator command** (expected runtime ~1 to 3 min)
Where: the same window

```bash
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(TZ=America/Chicago date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ -z "$CASELIST" ]] || ! printf '%s' "$WEEK" | grep -qE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'; then
  echo "STOP: set CASELIST and WEEK first"
else
  aws sso login --profile debate-prod-evidence && cd "$HOME" && env DEBATE_ENV=prod debate-research landscape copy upload --caselist "$CASELIST" --snapshot "$WEEK" --execute --confirm-prod
  echo "exit $?"
fi
```

Success looks like `8 uploaded, 0 unchanged; each of the 8 read back the same, and the local copy is
deleted.` and `exit 0`.

**7. The same for `hspolicy26`.** Run the block below with the same `WEEK` as in 3, then blocks 4, 5 and 6
again as they are.

**Operator command** (expected runtime ~1 to 3 min)
Where: the same window

```bash
WEEK=2026-12-29
CASELIST=hspolicy26
PULL=$(pgrep -fl 'debate-research( --json)? caselist pull')
OVERRIDES=$(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')
if [[ -n "$PULL" || -n "$OVERRIDES" || "$(TZ=America/Chicago date +%u)" = 3 ]]; then
  echo "STOP: a pull is running, a DEBATE_ override is set, or it is Wednesday"
elif [[ -z "$CASELIST" ]] || ! printf '%s' "$WEEK" | grep -qE '^20[0-9]{2}-[0-9]{2}-[0-9]{2}$'; then
  echo "STOP: set CASELIST and WEEK first"
elif [[ ! -f "${WT}/config/landscape/topics.yaml" ]]; then
  echo "STOP: no topics.yaml under WT"
else
  aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research landscape copy save --caselist "$CASELIST" --snapshot "$WEEK" --config-dir "${WT}/config/landscape"
  echo "exit $?"
fi
```

Success looks as in 3.

**8. Delete any copy left behind.** Run it at the end of every path, after a stop too.

**Operator command** (expected runtime a second)
Where: any window

```bash
find "$HOME/.debate-research" -maxdepth 1 -type d \( -name 'landscape-to-prod-*' -o -name '.landscape-to-prod-*' \) -exec rm -rf {} +
echo "landscape copies left: $(find "$HOME/.debate-research" -maxdepth 1 -name '*landscape-to-prod-*' | wc -l | tr -d ' ')"
```

Success looks like `landscape copies left: 0`.

**9. Look at the site.** Within five minutes, sign in at `https://tub.wfbdebate.com/` and open the Landscape
page. Both caselists should show the snapshot in `WEEK`. Tell the PM the two snapshots and the `uploaded` line
of each caselist.

## Follow-up work

### Questions for the PM

1. **Should the data-use policy name this copy?** Its row for a working copy restored for a landscape report
   arguably covers it. **I recommend one added sentence**, which I have not made: "A landscape report's eight
   files, saved on the operator's machine between dev and prod, are kept for the length of the two steps and
   deleted at the end, after a stop too."
2. **Must prod hold every week behind a report, or only its own week?** Your spec says the week. **I recommend
   keeping every week**, because a removal in prod can only reach a disclosure prod knows. The cost is that a
   caselist with an old gap in prod can't be copied until it is filled.
3. **Is a page's kind and size enough to name an over-budget page?** **I recommend keeping it.** The dry run in
   the landscape runbook shows the page's name on the operator's own screen.
4. **Is two hours the right limit for a saved copy?** **I recommend keeping it.** The steps take minutes, and
   the limit bounds how long a removal in dev can go unseen.
5. **Should the gap left by a hand report from an old working copy be closed?** Comparing the rows of
   `school_rounds.csv` with the live disclosures could do it. **I recommend not building it**, because these
   commands go when the weekly run moves to prod.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, partial, at `66f34ef`. ac1 to ac5 pass. ac6 is the operator's, after the merge and a dev release that holds it.

**What was checked.**

- I read both steps, the shared rule for a report's disclosures, the runbook's section and the tests. I found no way for a removal that either environment has recorded, or a scan hit nobody accepted, to reach prod, beyond the gaps this report names.
- Joined with dev at `df9ab42`, which merges without a conflict: 3,275 related tests passed. Three failed, all from my own machine: two fail there without this task as well, and the Control-C test failed because my background run ignored that signal. It passes in every normal run. Ruff and pyright are clean.
- I planted 14 faults. The tests caught 12. The two they missed are gaps in the tests, not in the code: taking the newest school view's time in place of the oldest, and not entering prod's write guard before the upload. Neither needs a change now, because these commands are deleted when the weekly run moves to prod.

**A stopped upload.** For a week prod does not have yet, debaters keep seeing the older report, because the site lists a week only once `report.md` is there and that file goes last. A removal in prod finds a half-sent week's school views too. If a week already on the site is sent again and stops partway, its new school pages can stand beside its old report until both steps are run again. Both versions passed the checks, so that is acceptable.

**Answers to the five questions.**

1. Yes. The coach approved the sentence on 2026-12-28. It stays out of this pull request, because another task is changing the policy now. The next PM batch adds it, and it must be merged before the copy is first run.
2. Yes, every week behind the report. By the record of the hand publish of 2026-12-22 (`v1-e40-t16`), prod holds the weeks to 2026-12-15. So a report of 2026-12-29 needs the weeks of 2026-12-22 and 2026-12-29 published first. If one is missing, the copy stops and gives its date.
3. Yes, kind and size are enough.
4. Yes, two hours.
5. Leave the gap. It is written down.

**The added stops and the two test files outside the task's packages** are accepted. The hand publish's own steps 1 to 8 are unchanged.
