# Session report: v1-e31-t39-incremental-placement-by-dependency-components

| | |
|---|---|
| Task | `v1-e31-t39-incremental-placement-by-dependency-components` — A weekly rebuild re-clusters only the dependency components the week's new bodies reach |
| Spec | [`plan_specs/v1/e31-debate-file-parsing/t39-incremental-placement-by-dependency-components.yaml`](../../plan_specs/v1/e31-debate-file-parsing/t39-incremental-placement-by-dependency-components.yaml) |
| Epic / release | `v1-e31-debate-file-parsing` / `v1.1` |
| Branch | `task/v1-e31-t39-incremental-placement-by-dependency-components` |
| Session status | PARTIAL: built, tested and checked on the real store; ac4 is the operator's after the merge <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A weekly rebuild now clusters only the dependency components its new bodies reach, and leaves every other
body where the last run put it. The tables and the placement state are byte for byte a full rebuild's. On
the 2,000-source synthetic store a 5% week takes **6.17 s against 49.95 s for a full rebuild, 0.12** (ac3
asks for under 0.25); the same week took 13.95 s before. Each caselist is rebuilt in full once a calendar
month.

**On the real hspolicy26 store** the week of 2026-12-15 is placed in **67.55 s, against about 187.5 s
before this task: 120 s, 64%, less**. A week three times its size saves less, about 40 to 50%. The last
table and state equal those of placing everything at once, and the table is the store's own. The copy used
for this is deleted.

**Still to come:** ac4, after the merge.

## The PM's rulings of 2026-12-19

| Question | Ruling | Where it is |
|---|---|---|
| 1. Go ahead | Yes | `placed_components.py` |
| 2. Re-link every abbreviated card each week | Yes; a deviation, recorded below | `CardPlacer.placements` |
| 3. Leave out the stock-phrase bound | Yes; a deviation, recorded below | `_components`, `_components_reached` |
| 4. Number the state's words in sorted order | Yes | `CardPlacer.state` |
| 5. A scheduled full rebuild | **One per caselist per month**, not "none"; keep the CI test on the clusters | `FullRebuildReason.MONTHLY`; `test_clusters_are_pinned_to_the_fingerprint_version.py` |
| 6. One full rebuild on the first run after release | Yes, and no reader for old states | `PLACEMENT_STATE_SCHEMA_VERSION = 2` |
| 7. Keep the restored copy | Only until the new placement is checked on it; deleted before the merge, the deletion recorded here | Operator follow-up C |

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

## The proposal, as ruled on (written before any code)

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
| `incremental-placement-by-dependency-comp` | Done | Built to the rulings above, and checked on the real store |

## How it was shown

**Red first.** Against a join-only skeleton (new bodies placed, no stored component clustered again) 13
tests fail: both properties over batches, both over weeks, and the hand-worked merge, split, rename and
too-common cases. With words numbered as met, as before, both properties over weeks fail on the state's
bytes. Without the month check three fail.

**What the properties generate** (Hypothesis, share of cases, invalid ones included):

| Property | Cases | What happened to bodies or cards placed before |
|---|---|---|
| Batches, the clusterer alone | 400 | moved to another cluster 32%; a cluster split 14%; two merged 2%; two components merged 32%; a component left alone 52% |
| Weeks of related cards, the whole rebuild | 150 | moved 77%; a cluster split 43%; two merged 24% |
| Weeks, removals, stops, versions, thresholds, months | 200 | placed from the state 39%; removal 38%; new month 35%; state deleted 32%; version change 25%; threshold change 18%; stopped elsewhere 16% |

After every step the tables equal the rebuild's from before `v1-e31-t10`, and the tables **and the state**
equal this build's own full rebuild. The components are also worked out pair by pair from their
definition, with the clusterer as `v1-e31-t10` found it.

**Mutants**, each with a new empty Hypothesis database: 21 on the component rules, the state's checks and
the month, all caught; 13 on the clusterer's own rules against the pinned corpus alone, all caught. In
the first round four of the first group and two of the second survived. Five got a case each. The sixth
changed how a body of under five words was searched for, and that code was then removed.

**The pinned corpus** is 1,357 invented bodies on both sides of each limit of the cut step. Moving any of
those limits a little changes its digest.

## The figures (ac3)

2,000 synthetic sources, the last 100 a new week, this Mac, 2026-12-19. `incremental prepare`, `week`, `full`:

| | Full rebuild | The week | The week before this task (2026-12-18) |
|---|---|---|---|
| Rebuild | 49.95 s | **6.17 s (0.12)** | 13.95 s (0.27 of its own 51.57 s) |
| Reading documents, fingerprints | 12.16 | 0.62 | |
| Signing new bodies | 26.28 (20,829) | 1.09 (851) | |
| Finding what is reached | | 0.74 | |
| Clustering and naming components | 9.16 | 1.25 | |
| Linking | 0.41 | 0.42 | |
| Reading, making and writing the state | 0.50 | 0.93 | |
| Writing the table, ordering and the rest | 1.42 | 1.12 | |

`table_equals_the_weeks` and `state_equals_the_weeks` are both true. **Four weeks in a row** on the same
store (`replay --weeks 4`) clustered 20.5%, 21.0%, 20.1% and 12.7% of the bodies in 5.3 to 6.7 s each, and
the last table and state equal those of placing everything at once. Reading a week's documents is not in
those seconds.

## The saving on the real store (ruling 7)

Block C, run by the operator on 2026-12-21: hspolicy26 as the run of 2026-12-16 left it, its last two weeks
placed one after the other by components, and everything placed at once.

| | Week of 2026-12-08 | Week of 2026-12-15 | Everything at once |
|---|---|---|---|
| New sources, new bodies | 1,074, 4,995 | 361, 1,372 | |
| Bodies clustered | 14,070 of 51,011, 27.6% | 6,613 of 52,383, 12.6% | 52,383 |
| **Seconds** | **102.58** | **67.55** | **182.88** |
| Signing new bodies | 18.11 | 4.60 | 0 (all signatures stored) |
| Finding what is reached | 8.97 | 5.88 | |
| Clustering and naming components | 62.52 | 44.55 | 167.85 |
| Linking, writing, state, ordering | 12.97 | 12.53 | 15.03 |
| Peak memory | 1.19 GB | 1.28 GB | 1.16 GB |

* **It is right on the real store.** `last_table_equals_the_wholes` and `last_state_equals_the_wholes` are
  true, and the last table's SHA-256 is `a7c768ab…a99de`, the one the cloud run wrote and ac4 of `v1-e31-t10`
  recorded. The shares of bodies clustered are those block A foresaw.
* **The week of 2026-12-15.** Before this task a week placed everything and signed its new bodies:
  182.88 + 4.60 = 187.5 s. Now it takes 67.55 s, **0.36 of that**.
* **The week of 2026-12-08.** Placing everything as of that week was not timed. It took 149.23 s a week earlier and
  182.88 s a week later, so the week would have cost 167 to 201 s. It saves 65 to 98 s, 39 to 49%.
* **ac3's 0.12 is not the weekly saving.** It compares a week with a full rebuild, which also reads every
  document and signs every body. A week did neither before this task.
* **What it means for the parse stage, an estimate.** Finding and clustering fall by 70% in the smaller week and by 47
  to 57% in the larger. If they are 60 to 85% of the 928.9 s that rebuilding and uploading took, and the other
  two caselists are like this one, a run saves **roughly 260 to 550 s of its 1,027 s**. The proposal's 350 to
  600 s was somewhat high. ac4 gives the real figure.
* Seconds are compared only within this run: block A's placing of the same store took 247.36 s on 2026-12-19.

**The copy is deleted.** The operator ran step 3 after `exit 0` and it printed `removed`, at 01:21 on
2026-12-21; this session confirmed the folder is absent.

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: new bodies counted as first seen, the real component sizes measured, the proposal ruled on | PASS | The count is fixed (`21c0a27`); the sizes were measured by the operator (block A, 2026-12-19); the PM ruled on all seven questions on 2026-12-19, before any placement code |
| ac2: after every step the tables and state equal a full rebuild's, red first, mutants | PASS | `pytest packages/debate_core/tests/evidence/test_placed_components.py packages/debate_core/tests/application/test_caselist_parse_incremental_equivalence.py packages/debate_core/tests/application/test_caselist_parse_placement_state.py` → all pass; red runs and mutants above |
| ac3: a 5% week under a quarter of this build's full rebuild | PASS | 6.17 s of 49.95 s, 0.12; table and state equal |
| ac4: a weekly run by components and a by-hand full rebuild, equal tables (operator) | NOT RUN | After the merge: it needs a cloud run on the released build |
| Node: `uv run pytest packages/debate_core/tests -k "card_stats or rebuild or occurrence"` | PASS | 232 passed in 64 s |

### The affected set

609 test files. The single command (`hard_stop.py 600 affected_tests.py --run --slow`) **was stopped by its
600-second bound at 96%**, with no failure until then. So the same files ran to the end in three parts, one
after another, with the same markers: two halves, then the slow tests.

| Part | Result |
|---|---|
| First half | 8,502 passed, **1 failed**, 434 s |
| Second half | 8,534 passed, 2 expected failures, **2 failed**, 438 s |
| Slow tests, 8 files | passed, 30 s |

* **The failure in the first half was this task's, and is fixed** (`0cf87c4`).
  `compare_card_clusters.py --before-rules` runs an earlier commit's matching modules, and did not know of
  `placed_components.py`, so it ran today's against them. It now takes that module from the earlier commit
  too, or leaves it out where the commit has none. Two tests were added, and cards were placed under `dev` and three
  older commits, back to `card-fingerprint-v2`. The 47 test files this fix can affect then ran to the end:
  2,329 passed. The whole set was not run again after it.
* **The two in the second half are this Mac's, not the branch's.** Both read the parser evaluation's
  files through a path map kept outside the repository, and 13 of its 31 paths name a folder that has since
  been renamed. With a scratch copy of the map giving the new name, all 364 tests in `tests/evals/parser`
  pass. The operator then corrected the map (follow-up D), and all 364 pass with it. CI has
  no such map and skips both tests.

`ruff check`, `ruff format --check`, `pyright` (0 errors), `lint-imports` (22 kept, 0 broken),
`check_thin_handlers.py`, `validate_specs.py`, `check_links.py` and `check_command_blocks.py` pass.

## Files changed

* `debate_core/evidence/placed_components.py` (new): which stored components new bodies reach, and placing
  only those. `near_duplicates.py`: split so that both routes run the same clustering code.
* `debate_core/application/caselist_card_stats.py`, `caselist_parse.py`, `ports/placement_state.py`: the
  placer begins from stored places and makes the next state; every limit is in the rules digest; the
  monthly full rebuild.
* `debate_core/integrations/local/placement_state_file.py`: layout 2, and its checks on reading.
* `packages/debate_core/tests`: the properties, hand-worked cases and pinned corpus; `test_caselist_parse.py`'s
  stand-in for the first clusterer now gives places.
* `scripts/measure_rebuild_scaling.py` and its tests: the first-seen fix, `--from-state`, the new phases,
  and `replay`, which places a store's last weeks again, read-only.
* `scripts/compare_card_clusters.py` and its tests: `--before-rules` knows of the new module.
* `docs/data/parsed-card-store.md`: what a week clusters, and the monthly full rebuild.

## Deviations from the spec

1. **Every abbreviated card is linked again each week.** The spec has linking partitioned by short-cite
   keys and each card's placement in the state. Linking is 1.16 s of a 247 s rebuild on the real store
   (the PM's ruling 2).
2. **Stock-phrase edges are not bounded.** The spec bounds them. On the real store the bound changed no
   figure (the PM's ruling 3).

## Decisions and assumptions

* **"Once a month" is the calendar month, UTC:** the caselist's first run of each month is the full one.
  The state carries the month, not a date, so a week's state can still equal a full rebuild's byte for byte.
  It also means **all followed caselists rebuild in full in the same run**, the first of the month. That run
  takes about as long as one before `v1-e31-t10` did, well inside its six-hour deadline.
* A full rebuild for any other reason (a removal, a new version) counts as the month's.
* The date is the service's own clock by default, so `debate_cli`, which is outside this task's packages, is
  unchanged.
* A state that holds a body no card has is now refused as damaged.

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

Step 2 was to delete the copy. It was gone when the rulings arrived (block C).

**C. The saving on the real store, and then the copy's deletion (ruling 7). Run 2026-12-21, all three steps
as expected; the figures are under "The saving on the real store".**

The copy that ruling 7 kept **was already gone**: `~/.debate-research` was last changed at 19:56 on
2026-12-19, before the rulings reached this session, and nothing this session ran touches it. The check
needs 27 or so of its files, not its 8,514 per-source ones, so step 1 fetches those alone. It is a new
working copy kept for one step, which the data-use policy allows, and step 3 deletes it.

Step 1, fetch the index, the table, the state and the weekly manifests: a few minutes, about 0.5 GB. It
only reads the bucket. Not on a Wednesday.

```bash
COPY="$HOME/.debate-research/components-copy-hspolicy26"
FROM="s3://debate-dev-evidence-a7508de8"
PARSED="parsed/hspolicy26/2026.11.03-docx-9"
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif [ -e "$COPY" ]; then echo "STOP: ${COPY} exists already"; else aws sso login --profile debate-dev-evidence && mkdir -p "$COPY/$PARSED" "$COPY/objects/manifests/hspolicy26" && aws s3 cp --only-show-errors --profile debate-dev-evidence "$FROM/$PARSED/index.jsonl" "$COPY/$PARSED/index.jsonl" && aws s3 cp --only-show-errors --profile debate-dev-evidence "$FROM/$PARSED/occurrences.jsonl" "$COPY/$PARSED/occurrences.jsonl" && aws s3 cp --only-show-errors --profile debate-dev-evidence "$FROM/$PARSED/placement-state.sqlite" "$COPY/$PARSED/placement-state.sqlite" && aws s3 cp --only-show-errors --recursive --exclude 'full/*' --profile debate-dev-evidence "$FROM/manifests/hspolicy26/" "$COPY/objects/manifests/hspolicy26/"; echo "exit $?"; du -sh "$COPY"; ls "$COPY/objects/manifests/hspolicy26" | wc -l; fi
```

Success: `exit 0`, about 0.5 GB, and 23 manifests or a few more.

Step 2, the check, in the same window: 6 to 10 minutes. It rewrites the old-layout state in the copy with a
one-off converter that is not committed, places everything at once, then the weeks of 2026-12-08 and
2026-12-15 by components. No network call; it prints counts, seconds, digests and week dates.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e31-t39-incremental-placement-by-dependency-components && .venv/bin/python /private/tmp/claude-501/s/934006413652/scratchpad/convert_old_state.py "$COPY/$PARSED/placement-state.sqlite" "$COPY/converted.sqlite" && caffeinate -i .venv/bin/python scripts/measure_rebuild_scaling.py replay --data-dir "$COPY" --caselist hspolicy26 --weeks 2 --state "$COPY/converted.sqlite"; echo "exit $?"
```

Success: a `"converted": true` line, one JSON line with `"last_table_equals_the_wholes": true` and
`"last_state_equals_the_wholes": true`, and `exit 0`. `"weeks_seconds"` against `"whole_seconds"` is the
saving.

Step 3, delete the copy, in the same window, once step 2 has ended with `exit 0`:

```bash
case "$COPY" in "$HOME/.debate-research/components-copy-hspolicy26") rm -rf "$COPY" && echo "removed ${COPY}" ;; *) echo "STOP: ${COPY} is not this block's copy" ;; esac
```

**B. Where the 2026-12-16 parse stage's 1,027.1 s went. Run 2026-12-19; the figures are in (d).** Reads that run's step lines from its log and
changes nothing. Under a minute.

```bash
aws sso login --sso-session debate && aws logs filter-log-events --profile debate-dev-caselist-run-deployer --region us-east-1 --log-group-name debate-dev-caselist-run --start-time 1797422400000 --end-time 1797436800000 --filter-pattern '{ $.data.step = "parse" }' --output json | python3 -I -c 'import json, sys; rows = [(e["timestamp"], json.loads(e["message"])) for e in json.load(sys.stdin)["events"]]; [print(round((t - rows[0][0]) / 1000, 1), m["event"], m["data"].get("seconds"), json.dumps(m["data"].get("counts"))) for t, m in rows]; print("lines:", len(rows))'
```

Success: a start line, a progress line as each caselist's parsing begins and ends, an end line near 1,027
seconds, and `lines: 8` or more. The gap between a caselist's `"sources_left": 0` line and the next
caselist's first line is its rebuild and upload together.

**D. The parser evaluation's path map named a renamed folder. Run 2026-12-21; it printed `13`.** Not this task's, but two
tests failed on this Mac until it was done. It keeps the old map beside the new one. A second.

```bash
cd "$HOME/.debate-intelligence" && cp -p parser-eval-paths.json parser-eval-paths.json.before-rename && sed -i '' 's#/2026-2027/LD Debate/#/2026-2027/LD-Debate/#g' parser-eval-paths.json && grep -c 'LD-Debate' parser-eval-paths.json
```

Success: `13`, and `tests/evals/parser` passes.

**E. ac4, after the merge: which weekly run counts.** The first run on the new build rebuilds in full (the
state's new layout), and so does the first run of each month. A run placed by components is the first one
after those. With Wednesday runs:

| The new build first runs on | First run placed by components |
|---|---|
| 2026-12-23 | 2026-12-30 |
| 2026-12-30 | 2027-01-13 (2027-01-06 is January's full rebuild) |

Then a by-hand full rebuild of the same store must give the same `occurrences.jsonl`.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

1. **The first run of a month rebuilds all followed caselists in full** (E31 or E40). If that run gets too
   long, the month could be staggered by caselist.
2. **`CutIndex` makes every shingle of a body it indexes twice** (E31), once to count and once to look the ends
   up. The stored shingle count saves the first for stored bodies only; a full rebuild still pays both.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-21

**Notes:** Built as ruled 2026-12-19 (Q1-4, Q6, Q7 A; Q5 monthly full rebuild). Deviations 1 and 2 are confirmed as ruled. Real store: tables and state equal to a whole placement, SHA a7c768ab…a99de, week of 12-15 at 67.55 s vs 187.5 s. The copy was deleted 12-21 01:21. The affected set ran to the end in three parts, and after fix 0cf87c4 its 47 dependent files re-ran (2,329 passed). That is accepted, and CI covers the whole selection. The 2 eval failures were the local path map, fixed (follow-up D). ac4 is open: if the build first runs 12-23, the components run is 12-30, otherwise 01-13, then a by-hand full rebuild must give the same occurrences.jsonl. Follow-ups (P3, E31): stagger the monthly full rebuild by caselist if the run grows; CutIndex shingles twice.

## After the review: two syncs with `dev`, 2026-12-21

The branch was synced twice with `scripts/task sync`, cleanly both times. No commit it brought in touches a
file this task changed. Commit ids changed: `21c0a27` above is now `e7eba3e`, and `0cf87c4` is `d8ea640`.

| Sync | What came in | Tests after it |
|---|---|---|
| To `7388fb1` | `v1-e39-t33` and its new dependency | **The whole affected set, to the end, in three parts:** 8,510, 8,546 (and 2 expected failures) and 43 passed; none failed |
| To `60bb914` | Spec files only | Every test file those specs can reach: 40 files, 2,235 passed. The whole set was started again but **did not finish** |

In the second whole run both halves were stopped by their 600-second bound at 97%, with no failure until then:
another session's tests were running on the same Mac. It was not repeated, because the Mac was on battery
with 20% left. The pull request's CI runs the whole selection.

`ruff`, `pyright`, `lint-imports` (23 kept), `check_links.py`, `check_command_blocks.py` and
`check_thin_handlers.py` pass on the first synced branch, and `validate_specs.py` on both (764 files now).

The PM has filed the two follow-ups as `v1-e31-t43` and `v1-e31-t44`.
