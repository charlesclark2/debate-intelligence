# Session report: v1-e31-t39-incremental-placement-by-dependency-components

| | |
|---|---|
| Task | `v1-e31-t39-incremental-placement-by-dependency-components` — A weekly rebuild re-clusters only the dependency components the week's new bodies reach |
| Spec | [`plan_specs/v1/e31-debate-file-parsing/t39-incremental-placement-by-dependency-components.yaml`](../../plan_specs/v1/e31-debate-file-parsing/t39-incremental-placement-by-dependency-components.yaml) |
| Epic / release | `v1-e31-debate-file-parsing` / `v1.1` |
| Branch | `task/v1-e31-t39-incremental-placement-by-dependency-components` |
| Session status | IN PROGRESS: proposal with the PM <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Waiting for the PM's rulings.** The measurement is fixed, the operator's figures are in, and the
proposal is below. No placement code is written: ac1 wants the rulings first.

## The measurement, fixed

`scripts/measure_rebuild_scaling.py real` counted 0 new bodies for both its new sets on the Mac's
hspolicy26 on 2026-11-06. The spec's guess, a weekly manifest naming every stored source, is not the
cause: each source was already dated by its earliest snapshot, and a synthetic store whose every week
names every source counts correctly.

The cause reproduced here is that **the new sets were chosen from every source the manifests list, not
from those the directory holds**. The newest sources listed were never parsed into the directory
measured, so no body was theirs. The Mac's manifests fit this: they run to 2026-11-03, one week past
`2026.10.27-docx-7`. It is not confirmed on that store: the operator's run measured a copy of the
cloud's hspolicy26 instead, where the only sources listed and not placed are the 96 unsupported ones.

| Synthetic store, 200 sources | Newest week: sources, new bodies | Last 5%: sources, new bodies |
|---|---|---|
| As built | 13, 182 | 10, 146 |
| Every week names every stored source | 13, 182 | 10, 146 |
| A later week listed, never parsed | 20, **0** | 11, **0** |

Now only placed sources count, and a body is new in the week it is first seen. The script also counts
each of the last four weeks, gives the share of words reached, and with `--from-state` places from the
store's own state, as a weekly run does (`21c0a27`). Against the old script four of its tests fail:
the unparsed-week test at `assert 0 > 0`, the others because the output or option did not exist.

## The proposal, for the PM's rulings (before any code)

Figures marked *prototype* come from a scratch script that is not committed. Real figures are from
records already in `docs/`.

### (a) How components are found and stored

Two distinct full bodies depend on each other when:

1. their MinHash bands pair them and their Jaccard is at the threshold;
2. one holds the other, confirmed; or
3. one is short and the other holds both its ends, which is what its too-common count reads.

Clusters form only along 1 and 2, and every decision about a body reads only bodies joined to it by 1,
2 or 3. So clustering one component alone gives what clustering the whole store gives it.

A weekly run would:

1. Sign the new bodies, as now.
2. Find their edges: stored signatures looked up in the new bodies' bands; stored bodies' ends looked up
   in the new bodies; new bodies' ends looked up in one pass over the stored words; each then confirmed.
3. Re-cluster the new bodies and every stored component they reach. Every other body keeps its stored
   cluster.
4. Link every abbreviated card again, make every row and write the table and state whole, as now.

**The state gains three values per body**: its cluster, its component (named by its smallest
fingerprint) and its shingle count. Sources are only ever added to a usable state, so components only
grow or merge.

### (b) What forces a full rebuild

Everything that does today: the setting off; no state (a new version directory, or a removal deleted
it); an unreadable or inconsistent state; another parser, profile or fingerprint version; other rules;
a source stopped, reinstated or removed. Three things are added:

* **The state's layout becomes version 2**, so each caselist rebuilds in full once on the first run
  after release.
* **The rules digest takes in the thresholds and every clusterer limit.** Today it leaves them out
  because every card is placed again each week. With stored clusters, a changed limit must not be mixed
  with old ones.
* **A stored cluster or component that is not named by its own smallest member** makes the state
  unreadable.

**The risk this adds.** Stage 1 corrects itself, because it places every card every week. Stage 2 does
not: a clusterer change merged without a `FINGERPRINT_VERSION` bump would leave old clusters in place. A
test would pin the clusters of a fixed synthetic corpus to the version, so such a change fails CI.

### (c) How the result is proved equal to a full rebuild

* **The clusterer alone:** a property over generated bodies split into old and new. Clusters and
  components by this route equal those of clustering everything.
* **The whole rebuild:** Stage 1's property over generated weeks, extended so that after every step the
  index, failures file, table **and state** equal a full rebuild's of the same store, byte for byte, and
  the tables equal the pre-`v1-e31-t10` oracle's. Steps: merges, splits, renames across components,
  removals, a source stopped elsewhere, a version change, a threshold change. Each kind's share of cases
  is reported.
* **Directed cases worked by hand** for a merge, a split by a second witness, a rename, and a short body
  that becomes too common.
* **Red first** against a join-only skeleton, then about 20 mutants on the component rules, each with an
  empty Hypothesis database (agreement 8).
* **At scale:** several weeks in a row on the 2,000-source store, then table and state SHA-256 against a
  full rebuild. ac4 does the same on the real store.

*Prototype:* on the 1,000- and 2,000-source stores' last week, the clusters equal a full clustering's.
Those weeks moved 162 and 339 stored bodies to another cluster, so joining new bodies to old clusters
would be wrong.

### (d) The time it should save

**Synthetic, 2,000 sources, a 5% week** (12.7% of bodies reached), this Mac, 2026-12-18:

| | Seconds | Of the full rebuild |
|---|---|---|
| This build's full rebuild | 51.57 | |
| A week today | 13.95, of which clustering 9.93 | 0.27 |
| Clustering by components, *prototype* | 2.39 | |
| A week by components, projected | about 6.7 | **about 0.13**, against ac3's 0.25 |

**The real store, measured by the operator on 2026-12-19** (blocks A and B below).

hspolicy26 as the run of 2026-12-16 left it: 8,418 placed sources, 275,615 cards, 52,383 distinct full
bodies of 45,875,231 words. Placed from its state on the Mac in **247.36 s**, with the store's own table
as the result. **Clustering is 233.70 s of it, 94%**: `CutIndex` 71.03, band pairs 46.29, joins of copies
13.69, the cut step 102.69. Linking took 1.16 s and writing 7.30 s.

| Week | New sources | New bodies | Bodies to re-cluster | Their words |
|---|---|---|---|---|
| 2026-11-24 | 853 | 4,639 | 26.4% | 30.8% |
| 2026-12-01 | 143 | 908 | 8.9% | 10.9% |
| 2026-12-08 | 1,074 | 4,995 | 27.6% | 33.0% |
| 2026-12-15 | 361 | 1,372 | 12.6% | 15.7% |

* Before the last week there were 30,415 components, the largest of 685, 266 and 211 bodies (405, 148 and
  95 at 29,866 bodies in November).
* **The stock-phrase bound changes nothing**: every figure is the same with it and without it.

The parse stage of 2026-12-16, from the run's own log:

| Part | Seconds | Of the stage |
|---|---|---|
| Parsing the week's 1,060 sources | 92.5 | 9% |
| Planning | 5.7 | 1% |
| **Rebuilding and uploading, three caselists** | **928.9** (230.8, 400.8, 297.3) | **90%** |

The second caselist, 400.8 s, is hspolicy26 by its 365 sources.

**What this says about the saving.**

* Clustering hspolicy26 took 4.2 times November's 55.7 s for 1.75 times the bodies. The proposal first
  assumed 100 to 130 s here, so its estimate of 150 to 250 s saved was too low. Some of the growth may be
  a busier Mac: writing the table also took 4.3 times as long, for 2.2 times the rows.
* The log does not separate clustering from the upload. If it is 60 to 85% of the 928.9 s, and a week
  saves 65 to 80% of it, the saving is **roughly 350 to 600 s, a third to over half of the stage**.
* That is still an estimate. Large components cost more per body and are reached more often, so a real
  week could save less than its share of bodies suggests.

### (e) Questions for the PM

1. **Go ahead?** Recommended: yes. Both conditions first proposed are met: weeks reach 9 to 28% of bodies,
   under the 40% line, and rebuilding and uploading are 90% of the stage.
2. **Re-link every abbreviated card each week, instead of partitioning linking by cite key?**
   Recommended: yes. Linking is 1.16 s of 247 s on the real store. Partitioning it, and storing each card's
   placement, adds rules that can be wrong to save about a second. The spec names both, so this needs a
   ruling.
3. **Leave out the stock-phrase bound?** Recommended: yes. It changes no figure on the real store, and
   without it the rule is simpler: with it, a merge elsewhere can make a dropped edge count again. The spec
   names the bound, so this needs a ruling.
4. **Make the state's bytes the same whichever way it was built?** Today word numbers follow the order
   words were met, so a week's state and a full rebuild's differ in bytes. Recommended: number words in
   sorted order at each write, so ac2's "byte for byte" is literal. *Prototype:* 0.24 s at 2,000 sources,
   a few seconds at most for hspolicy26.
5. **No scheduled full rebuild?** Recommended: none. The pinned corpus test, the checks on reading and
   ac4's comparison cover the risk in (b), and the setting forces one by hand. The alternative is one full
   rebuild a month.
6. **One full rebuild per caselist on the first run after release?** Recommended: yes. Converting the old
   state would save one slow week and add a second reader to maintain.
7. **Keep the restored copy on the Mac until the new placement is checked on it?** Recommended: yes, then
   delete it. Before the merge, the operator would place the 2026-12-15 week by components over it and
   compare clusters and time with a whole clustering. That gives the real saving, and tests components of
   685 bodies, which no synthetic store has. Another restore could take over an hour and a half at the last
   one's rate. The data-use policy has such a copy deleted after its use, so the PM decides.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: new bodies counted as first seen, the real component sizes measured, the proposal ruled on | NOT RUN in full | The count is fixed (`21c0a27`); `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest -q -n 4 -p no:warnings tests/scripts/test_measure_rebuild_scaling.py` → `15 passed`. The sizes are measured (operator block A, 2026-12-19); the rulings are still to come |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

**A. The real component sizes (ac1).** Over a copy of hspolicy26 as the last run left it, because the
Mac's own store stops at `docx-7` with 3,869 sources.

*The restore, run 2026-12-19: stopped part-way, and enough.* It fetched about 100 files a minute, where
this report had expected five minutes for all of them. After 51 minutes the Mac slept on battery, and the
restore ended `STORE_UNAVAILABLE` with 4,290 of 8,514 per-source files. The copy does hold what the
measurement reads: the index (8,514 sources), the 23 weekly manifests, the state (266,862,592 bytes, as
recorded for the run of 2026-12-16) and `occurrences.jsonl` (SHA-256 `a7c768ab…a99de`, ac4's of
`v1-e31-t10`). So `--from-state` now reads the sources from the index, and refuses a state the rebuild
would not use. The copy has no suppression list, which a restore writes last;
`"table_equals_the_stores": true` shows that it made no difference.

Step 1, the measurement, **run 2026-12-19, `exit 0`; the figures are in (d)**. It reads the copy, writes nothing to it, makes no network call,
and prints counts, seconds, shares and week dates.

```bash
COPY="$HOME/.debate-research/components-copy-hspolicy26"
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e31-t39-incremental-placement-by-dependency-components && caffeinate -i .venv/bin/python scripts/measure_rebuild_scaling.py real --from-state --data-dir "$COPY" --caselist hspolicy26; echo "exit $?"
```

Success: a `rebuild_seconds` line, one JSON line, `exit 0`. `"path"` says `placed from the placement
state, 0 of N placed sources read`, and `"table_equals_the_stores"` is `true`.

Step 2, delete the copy, **not yet: question 7 decides when**:

```bash
COPY="$HOME/.debate-research/components-copy-hspolicy26"
case "$COPY" in "$HOME/.debate-research/components-copy-hspolicy26") rm -rf "$COPY" && echo "removed ${COPY}" ;; *) echo "STOP: ${COPY} is not this block's copy" ;; esac
rm -f /tmp/components-restore.json
```

**B. Where the 2026-12-16 parse stage's 1,027.1 s went. Run 2026-12-19; the figures are in (d).** Reads that run's step lines from its log and
changes nothing. Under a minute.

```bash
aws sso login --sso-session debate && aws logs filter-log-events --profile debate-dev-caselist-run-deployer --region us-east-1 --log-group-name debate-dev-caselist-run --start-time 1797422400000 --end-time 1797436800000 --filter-pattern '{ $.data.step = "parse" }' --output json | python3 -I -c 'import json, sys; rows = [(e["timestamp"], json.loads(e["message"])) for e in json.load(sys.stdin)["events"]]; [print(round((t - rows[0][0]) / 1000, 1), m["event"], m["data"].get("seconds"), json.dumps(m["data"].get("counts"))) for t, m in rows]; print("lines:", len(rows))'
```

Success: a start line, a progress line as each caselist's parsing begins and ends, an end line near 1,027
seconds, and `lines: 8` or more. The gap between a caselist's `"sources_left": 0` line and the next
caselist's first line is its rebuild and upload together.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
