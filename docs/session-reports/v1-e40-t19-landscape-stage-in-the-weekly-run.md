# Session report: v1-e40-t19-landscape-stage-in-the-weekly-run

| | |
|---|---|
| Task | `v1-e40-t19-landscape-stage-in-the-weekly-run` — The weekly cloud run builds the landscape reports, counted for cost first |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t19-landscape-stage-in-the-weekly-run.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t19-landscape-stage-in-the-weekly-run.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t19-landscape-stage-in-the-weekly-run` |
| Session status | COMPLETE: built and tested as ruled, every operator count recorded, and the PM's 2026-12-03 phase-seconds addition built; ruling 2's bound for hspolicy26 is recorded from the first dev cloud week, as ac1 now says <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The weekly cloud run now builds the landscape reports.** In bucket mode the run's landscape stage takes
each caselist the run parsed to the end, through these steps:
1. It restores the caselist's classification cache and scan acceptances from the run's bucket.
2. It fetches the raw sources the volume lacks.
3. It runs `landscape report` under `--model-mode none`. The run is built with no model stage, so it
   places only what the cache lacks.
4. It publishes when every scan hit is accepted. Otherwise it holds the publish, and the run's details
   and alert email give the count and the runbook, never a hit.
5. It saves the state, the review queue and the placements listing back.

A save that would lose cache entries is refused unless a taxonomy move explains them, and the move's
replaced entries are counted. Every skip has a current reason; the stale `v1-e32-t05` one is gone.

**Around the stage:**
* `landscape state seed` copies the Mac's state up once, and refuses a seeded bucket without `--replace`.
* `landscape review fetch` copies the coach's files down, read-only.
* A hand report from a restored copy restores the bucket's state and saves it back.
* `scripts/stamp_build.py` bundles `config/landscape/` but `released.yaml`.
* `caselist.build_landscape_reports` turns the stage off.
* Each caselist's run details keep the seconds of its raw-source fetch, text-cache refill, placement and
  publish or hold, and its total (the PM's ruling of 2026-12-03), so a cloud week shows its refill.

**Testing.** Red first: 53 of the 64 new tests failed against a skeleton that refused nothing (`d96685e`),
and the 6 phase-seconds tests all failed against a skeleton that recorded no seconds (`f62c8f6`). 27
planted breaks were all caught, among them a card classified twice, a model call, the stale reason
restored and the refill timed over the wrong span.

**The operator's counts are all in** (2026-11-30 and 2026-12-03, [below](#operator-counts-ruling-8-as-they-come-in)).
* **Ruling 8's stops held.** On the Mac, a cold hspolicy26 run took 22.2 minutes at a 1.58 GiB peak, and
  hsld26 took 3.3 minutes at 0.64 GiB.
* **The weekly placement load:**
  * hspolicy26: 10,005, 23,835 and about 4,296 new keys for 2026-11-17, 11-24 and 12-01;
  * hsld26: 15,076 in its first week, then 2,019, 14,564 and 604.

**The Goal is Succeeded**, under ac1 as the PM amended it on 2026-12-03.
* **Ruling 2's refill bound.** It holds for hsld26 (about 92 s). For hspolicy26 the Mac's evidence put
  it between about 7 and 22 minutes, so the PM moved the measurement to the first dev cloud week that
  runs the stage after the seed. That week's details now hold the refill's seconds, and the runbook reads
  them.
* **Ruling 8's 30 minutes covers the weekly stage only.** A cold run is bounded by the run's 6-hour
  deadline. The cold Fargate estimate for hspolicy26, 22 to 45 minutes, is recorded as an estimate, not a
  stop. Every weekly run refills the text caches, so a weekly run's time is close to the cold run's, not
  below it ([judged below](#judged-against-the-rulings)).
* **hsld26's first LD report is published** (the operator, 2026-12-03, snapshot 2026-12-01), and both
  restored copies are deleted.

The seed and the image deploy follow the merge, on days the PM names, and the first cloud week's phase
seconds are read after them (Operator follow-ups 2 to 4).

**The PM should look first at** Decisions 1 and 2: the raw-source fetch, which the ruling did not name,
and a hand dry run in bucket mode now signing in to read the bucket's state.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `landscape-stage-in-the-weekly-run` | Built; its criterion passes | ac1's counts and proposal (2026-11-25), the PM's ruling the same day, the red run against `d96685e`, the build in `3765dc4`, `9b95785` and `f08e7c1`, 21 planted breaks; ac1's operator counts (2026-11-30, 2026-12-03); the phase seconds, red against `f62c8f6`, built in `d5169ab`, 6 planted breaks |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: counts first, sent to the PM before building | PARTIAL | [Counts](#counts-ac1-2026-11-25) and the proposal, committed in `a2b6da1` before any code, and ruled on by the PM on 2026-11-25. Measured: hspolicy26 2026-10-20 to 2026-11-10, the cache, the prices, the image, the state, the skip reasons |
| ac1: the operator's remaining counts (hspolicy26 2026-11-17 and 2026-11-24, hsld26 2026-11-10 to 2026-11-24, the stage's time and peak memory), recorded before the report closes (ruling 8) | PASS (as amended 2026-12-03) | Run by the operator on 2026-11-30 and 2026-12-03 and recorded in [Operator counts](#operator-counts-ruling-8-as-they-come-in). Ruling 8's stops are not passed: 1,335 s and 1.58 GiB for hspolicy26, 196 s and 0.64 GiB for hsld26. Ruling 2's refill bound is met for hsld26 (about 92 s). For hspolicy26, ac1 as amended records it from the first dev cloud week after the seed: the stage keeps each phase's seconds in the run's details (`d5169ab`), and Operator follow-ups 2 reads them. The cold Fargate estimate, 22 to 45 minutes, is an estimate, not a stop |
| ac2: as ruled, by tests shown failing first: the stage runs in the weekly run, classifies only what the cache lacks, publishes the reports, and its skip reason is current | PASS | Red: [Red run](#red-run), 53 of 64 failing against `d96685e`, each for its reason. Green: the 73 new tests pass, the 6 phase-seconds tests among them (red against `f62c8f6`, [Red run](#red-run)). In particular `test_the_cloud_run_publishes_the_report_and_keeps_the_landscape_state_in_the_bucket` and `test_a_second_cloud_week_places_only_what_the_bucket_cache_lacks` run through `caselist pull` on moto; `test_the_second_week_on_a_fresh_volume_places_nothing_the_cache_holds` gives `misses 0` on a fresh volume; the skip reasons each have a test; `test_no_run_gives_the_stale_reason_of_a_service_that_has_not_shipped`. Planted breaks: 21 of 21 caught ([Planted breaks](#planted-breaks)) |
| Node: Weekly landscape stage tests pass (`uv run pytest packages/debate_core/tests/application -k landscape`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application -k landscape` → `580 passed in 15.98s` (after the phase seconds; `575 passed` before them) |

## Counts (ac1, 2026-11-25)

Every read here was read-only, from the dev data directory and this worktree at `e70778f`. No AWS call
was made. Names of schools, teams and files are left out. Taxonomy versions and topic ids are given.

### 1. What a weekly stage would place, per caselist and week

The run's caselists are `sync_caselists = ["hsld26", "hspolicy26", "hspf26"]` (dev profile). Backfiles
(`hspolicy25` and the rest) are never in a weekly plan, and `openev` is not a sync caselist.

**hspolicy26** (`policy-2026-27-nhi`), from the four bundles published by hand, each report's own header:

| Snapshot | Taxonomy | Parser | Cards | New since the week before | Counted | Rounds |
|---|---|---|---:|---:|---:|---:|
| 2026-10-20 | 1.4.0 | docx-6 | 126,681 | | 63,494 | 4,352 |
| 2026-10-27 | 1.4.0 | docx-7 | 139,491 | +12,810 | 69,589 | 4,895 |
| 2026-11-03 | 1.5.0 | docx-9 | 168,728 | +29,237 | 86,236 | 5,853 |
| 2026-11-10 | 1.5.1 | docx-9 | 184,074 | +15,346 | 93,452 | 6,434 |
| 2026-11-17 | | | not measured | | | |
| 2026-11-24 | | | not measured | | | |

**The cache, against which "new" is counted:** hspolicy26's classification cache holds **151,684 results,
all under taxonomy 1.5.1**, written 2026-11-12 by the 2026-11-10 republish. A result's key is the topic,
the taxonomy version, the digest of the coach's decisions on the item's headings, the prompt version
(`none`) and the item's fingerprint. Items that read alike share one key, which is why there are fewer
keys than cards and sections. So in a week with no taxonomy bump and no new decision, the stage places only
that week's new keys, at most the week's new cards (+12,810 to +29,237 above). In a week with a
taxonomy bump it places every key of the topic again, as 2026-11-03 (1.4.0 to 1.5.0) and 2026-11-10 (1.5.0
to 1.5.1) did. A new decision on a heading re-places only the items under that heading. That is
classify-once as the cache defines it. A placement is the deterministic matcher, with no model call.

**hsld26** (`ld-2026-nov-dec-de-extinction`, taxonomy 1.0.0, from 2026-11-06, with a tournament entry on
2026-11-03): not measured. The data directory has no hsld26 classification cache, so the stage's first
week places every item. Operator follow-ups 1 counts 2026-11-10, 2026-11-17 and 2026-11-24.

**hspf26:** no week to place. Its one topic, `pf-2026-sep-oct-data-center-moratorium`, has no taxonomy and
ended 2026-10-31. `topics.yaml` puts no PF topic after it, so every snapshot from 2026-11-04 on is on no
topic (skip reasons 5 and 6 below).

### 2. What it adds, in cost and time

**Prices:** ADR-0020 (8) and its 2026-10-31 memory amendment, read 2026-10-22 and 2026-10-31. They are
$0.03237984 per vCPU-hour, $0.00356004 per GB-hour and $0.00011088 per GB-hour of storage above 20 GB.
At the committed task size (`run_task.tf`: 8 vCPU, 32,768 MiB, 100 GiB), that is **$0.3818 an hour,
$0.00636 a minute**. S3 is $0.005 per 1,000 PUT, $0.0004 per 1,000 GET and HEAD, and $0.023 per
GB-month (ADR-0010).

**The stage's time is not measured yet.** Operator follow-ups 1 times the same work on the Mac: a dry run
over a restored copy, whose second snapshot is a steady week (text caches already filled for the week
before). ADR-0020 (2) assumes a Graviton vCPU does about half an M3 Pro core's work (*estimate*). The
cost at any time it comes back with, at 4.3 runs a month:

| Stage time on Fargate | Per run | Per month |
|---|---:|---:|
| 5 min | $0.032 | $0.14 |
| 10 min | $0.064 | $0.27 |
| 15 min | $0.095 | $0.41 |
| 30 min | $0.191 | $0.82 |
| 60 min | $0.382 | $1.64 |

What decides where in that table it falls:

* **The text caches.** v1-e32-t30's ruling keeps the plan-text and analytic-text caches out of any bucket
  (question 2). Without them, every week reads every on-topic source's paragraphs again. The analytic
  texts' first fill took 551 s on the Mac (2026-10-24).
* **Raw sources.** A bucket-mode run fetches raw sources only as its parse needs them, and a report reads
  again, on every run, the sources holding a text it quotes. So the stage fetches the caselist's on-topic
  sources itself. That was 5,190 objects (1.48 GB) for hspolicy26 at 2026-11-03, about **$0.002 of GETs a
  run**. In-region time is not measured.
* **The run's own length.** The 2026-11-05 cloud run took 87 minutes from restore to retention, with four
  full parses, under a 6-hour deadline. Its volume peaked at 18.5 GB (17.4%) of 106.5 GB. The stage adds
  the sources above and its caches, about 2 GB.

**Storage and requests:**

* **State:** hspolicy26's state compresses to **8.77 MB** with gzip: the cache 8.28 MB, the text caches
  0.46 MB, the review queue 0.02 MB and the scan acceptances 0.008 MB. hsld26's is smaller. A year of
  weekly saves kept as versions is about 0.46 GB, about $0.01 a month by next autumn.
* **Bundles:** a published bundle was 4.43 MB (2026-11-10, eight files). A year of two caselists' weekly
  bundles is 0.46 GB, about $0.01 a month.
* **PUTs:** about 30 a run (eight bundle files a caselist and the state objects), about $0.0002.
* **Model:** $0. No model call is made, and no `prompts/` are read (item 3).

**Against the budget:** at up to half an hour a week, the stage adds under $1 a month, about 2% of $50.
The $50 is the dev profile's `budget_usd_monthly`, the model-spend cap the BudgetGuard enforces, and the
stage spends nothing against it. ADR-0010's AWS budget for dev, as ADR-0012, 0019 and 0020 quote it, is
$25. The run is about $4.90 of that (ADR-0020's estimate), and the stage fits under either figure.
Dev's actual monthly spend was not read, since that needs AWS.

### 3. What the image lacks, by path

The image installs the stamped wheel, and `scripts/stamp_build.py` bundles profiles, routing, pricing, the
card format, three prompts and a few configuration files into `debate_cli/_bundled_config/`. It bundles
nothing of the landscape. The stage reads, through `YamlTaxonomyRepository.load(config_dir)` and the
report:

| Path | Read by the stage | In the image |
|---|---|---|
| `config/landscape/topics.yaml` | yes: topic and taxonomy for a caselist and snapshot | no |
| `config/landscape/taxonomies/` (`generic.yaml`, `policy-2026-27-nhi.yaml`, `ld-2026-nov-dec-de-extinction.yaml`) | yes | no |
| `config/landscape/overrides/` (the coach's decisions) | yes | no |
| `config/landscape/plan_texts/`, `analytic_texts/`, `kritikal_affs/`, `plan_mechanisms/` | yes | no |
| `config/landscape/released.yaml` | **no**: only `scripts/release_landscape_taxonomy.py` and the config test read it | no, and not needed |
| `prompts/` | **no**: under `--model-mode none` the model stage is never built (`ServiceContainer.landscape_model_stage` is called only for `replay` and `live`, and refuses an installed build anyway) | three other prompts only; none needed |

On the Mac, the 2026-10-30 proof run met the same gap (`--config-dir` was missing) and named the
checkout's configuration by hand.

### 4. Where each piece of state lives in bucket mode, and how the coach gets the files

By name, as the brief asks, with no paths:

| Piece | Today | What a weekly stage does with it |
|---|---|---|
| Classification cache | the Mac's data directory, 151,684 results | reads it all, and writes it when anything changed |
| Review queue | the Mac's data directory, read by the coach | writes it |
| Placements listing (t64) | not yet built | writes it |
| Plan-text and analytic-text caches | the Mac's data directory; t30 rules out any bucket | reads them, and writes what they lacked |
| Scan acceptances | the Mac's data directory | reads them; writes one only on an accepted digest, which no unattended run has |
| Review-order model | the Mac's data directory, trained under taxonomy 1.4.0 | reads it and refuses it, since it does not stand under 1.5.1. The queue stays in today's order, so there is nothing to carry |
| Model cassettes, usage log | the Mac's data directory | not touched under `none` |
| The bundle | the Mac's data directory; the bucket's landscape reports | writes it to the task's volume and publishes it |
| Cards, parsed store, manifests, run log, suppression list | the run's working copy | reads them, as `--restored-copy` does |

**How the coach gets the queue and listing today:** as files on the Mac, which the coach reads. The
decisions become the checkout's overrides through apply-decisions, and from there a pull request. In
the cloud the queue and listing are written on a volume that is deleted when the task stops. So they must
be saved somewhere the Mac can fetch them, and the decisions reach the run only in whatever carries the
overrides (item 3). The proposal below takes both in turn.

### 5. Skip reasons the stage could print, each current

| # | Reason | When | Today's fact behind it |
|---|---|---|---|
| 1 | The stale `no landscape service is installed (v1-e32-t05 has not shipped)` | **Removed.** t05 shipped and the run never wires it | `_NO_LANDSCAPE` in `caselist_sync.py` |
| 2 | turned off by a setting (if the PM wants one, as the parse stage has) | a run with the stage off | |
| 3 | the run is not in bucket mode | a local-mode pull on a Mac, whose report is `landscape report` | dev and prod run in bucket mode |
| 4 | nothing new was imported for this caselist | a run with no new snapshot of the caselist | today's run-wide reason, made per caselist |
| 5 | the caselist is on no topic at its snapshot | `NoTopicMapping` | hspf26 since 2026-11-04 |
| 6 | its topic has no taxonomy yet | `NoTopicMapping` | hsld26 in September and October; hspf26's only topic |
| 7 | no parsed source on the topic through the snapshot | `NothingToReport` | a topic's first week before any disclosure |
| 8 | the caselist's parse did not complete in this run | a parse failure, an exceeded threshold, a parse owed | a report over a half-parsed week would undercount |
| 9 | a backfile | `refuse_a_landscape` | never in a weekly plan, so it should not print; a guard only |

Two outcomes that are not skips: **publish held**, when the scan found hits no acceptance covers (the
bundle is not published, and the counts say how many hits, never their lines); and **failed**, when the
state could not be restored or saved, which is reported and does not fail the run, as today.

## Proposal (ac1), for the PM's ruling

1. **Where the state lives.** In the dev bucket, under the `reports/` prefix that the run role already
   writes (so no Terraform change), beside the run's state files, one set per caselist: the
   classification cache, the review queue, the placements listing and the scan acceptances. It is restored
   at the stage's start, for the caselists it will run, and saved after each caselist under the run lock.
   It is not in the run-state bundle, which is saved only when every snapshot is confirmed and holds school
   and team codes. A one-time seed copies the Mac's current files into the bucket, a dry run and then an
   execute in two blocks, so the first cloud week classifies only new cards. *Recommended*, because the
   bucket is already the run's record (ADR-0020 (3)), and this keeps one cache.
2. **The text caches.** (a) Not saved: each run refills them on the task's volume. t30's ruling stands, at
   an added time Operator follow-ups 1 measures. (b) Saved with the state in the bucket, if the PM amends
   t30's ruling. They hold derived fields and no evidence text. *Recommended: (a)*, unless the measured
   refill passes 15 minutes on the Mac.
3. **The image.** `scripts/stamp_build.py` bundles `config/landscape/` without `released.yaml`, and the
   stage reads the bundled copy. No `prompts/`. The coach's decisions then reach the run with the next
   image, deployed by the operator on a day the PM names, never a Wednesday. The alternative, a copy of
   the configuration published to the bucket, is more surface than V1 needs. *Recommended: the wheel.*
4. **The stage.** For each sync caselist with a snapshot imported this run and its parse complete: the
   report under `--model-mode none` over the working copy, with the state from item 1, published when
   every scan hit is accepted, and otherwise "publish held, N hits". The run's details get a per-caselist
   line of counts: cards, keys looked up, hits, misses, queue rows, published or held. A held publish
   (a) appears only in the run's details and log, or (b) also sends the run's alert email. *Recommended:
   (b)*, since nobody else will read it until the next hand check.
5. **The coach's files.** The stage saves the queue and the listing (item 1). A read-only command on the
   Mac, such as `landscape review fetch --caselist`, copies them to where the coach reads them today.
   apply-decisions is unchanged, `--execute` included.
6. **The hand runbook** (`landscape-report-from-the-cloud-run.md`). (a) Kept for a held or failed week,
   with its report restoring and saving the bucket's state like the stage, so the two never hold
   different caches. (b) Retired for any week the stage published, and the operator accepts a held
   week's hits by digest into the bucket's acceptances, for the next run to publish. *Recommended: (a)*,
   which keeps one path the operator already knows.
7. **Skip reasons** as listed in Counts, item 5: the stale reason removed, a test for each, the setting in
   reason 2 only if the PM wants it.
8. **Tests and planted breaks:** red against a skeleton first, then at least a card classified twice,
   a model call made, and the stale reason restored. All offline, with no model, network or AWS.
9. **Scope.** In `constraints.packages`: `debate_core.application` (the stage), `debate_core.integrations`
   (the bucket state store), `debate_cli` (wiring, the fetch command), `scripts` (`stamp_build.py`),
   `ops` (nothing, since the Dockerfile installs the wheel), tests, `tests/smoke` and `docs/runbooks`.
   Outside them, so a Deviation for the PM: the new keys' row in
   `docs/architecture/evidence-store-layout.md`.

**Reply with:** `1 yes/no`, `2 a/b`, `3 wheel/bucket`, `4 a/b`, `5 yes/no`, `6 a/b`, `2 skip setting
yes/no`, and whether to build before Operator follow-ups 1's counts or after.

### The PM's ruling (2026-11-25), as relayed

1. Yes. The state lives in the dev bucket under `reports/`, beside the run's state files and outside the
   run-state bundle, restored and saved under the run lock. Three guards come with it:
   * the seed from the Mac is one operator command, which refuses when the bucket already holds
     landscape state unless an explicit replace flag is given;
   * a save that would leave fewer cache entries than were restored is refused, unless the same run moved
     to a new taxonomy version and says how many entries it replaced;
   * the keys are relative to the run's environment.
   The report lists the cache's fields and confirms they hold no evidence text, cite, school, team code
   or path.
2. (a). The text caches refill on the volume each run. A measured refill over 15 minutes is stopped and
   reported.
3. The wheel bundles `config/landscape/` without `released.yaml`, and the report says why. Every run
   prints, and records in its details, the taxonomy version and overrides digest it placed with.
4. (b). A held publish goes in the run's details and the run's alert email, both with counts only: the
   number of unaccepted hits and the runbook to follow.
5. Yes. `landscape review fetch` is read-only to the bucket, and writes the queue and the listing to a
   local folder outside any checkout. apply-decisions is unchanged; the report says which snapshot its
   summary counts.
6. (a). The hand runbook stays for held weeks. Its report restores the bucket's state first and saves it
   back under the same lock.
7. Yes. A setting, on by default and read from the run's environment, turns the stage off. Skip reason 2
   names it.
8. Build now. The operator's remaining counts are recorded before the report closes. A stage over 30
   minutes, or over 16 GB peak memory, is stopped and reported.

Also ruled: a landscape failure must not cost the week's pull (the pull's state saves first; the failure
goes in the details and the alert). A test pins that a model call from the stage fails. "Classified a
second time" means the same cache key placed twice; a taxonomy bump's new keys are expected, and are
counted in the run's details. The layout row in `docs/architecture/evidence-store-layout.md` is an
accepted Deviation.

## What was built (ac2)

### The stage, per caselist

`debate_core.application.caselist.landscape_stage.WeeklyLandscapeStage`. `caselist pull` hands it the
caselists its parse stage parsed to the end in this run. For each one, in turn:
1. It restores the state from the bucket.
2. It fetches the live, parsable raw sources the volume lacks (`fetch_raw_sources`).
3. It runs the report.
4. It saves the state.

A caselist's failure is its own, and never the run's: the run-state bundle is saved after the publish
stage, before parse and landscape begin (pinned by `test_the_run_state_bundle_is_saved_before_the_stage_begins`).
Its stage line prints the taxonomy version and the first 12 characters of the overrides digest. The
run's details keep both whole, under a new key, `landscape`, written only when the stage ran:
* the snapshot, the topic, the counts and the cache's lookups, hits and misses;
* the entries restored, saved and replaced, and the taxonomy moves;
* the review queue's rows and the unaccepted hits;
* the files uploaded and unchanged, the model calls, the sources fetched and the error codes.

### Skip reasons, each current

| Reason | When |
|---|---|
| `the landscape stage is turned off (caselist.build_landscape_reports, set by DEBATE_CASELIST__BUILD_LANDSCAPE_REPORTS in the run's environment)` | the setting off (ruling 7) |
| `the landscape stage runs only in bucket mode, …; on this machine `landscape report` makes a report` | a local-mode pull |
| `this build carries no landscape configuration (config/landscape/)` | a build without the bundle |
| `<caselist>: the bucket holds no landscape state yet; seed it once from the Mac with `debate-research landscape state seed`` | before the seed |
| `nothing new was imported for <caselist>` | per caselist |
| `<caselist>'s parse did not finish in this run` | a parse that raised or passed its failure-rate threshold |
| `<caselist>: the parse stage is turned off, so this run parsed nothing to report` | parse off |
| `<caselist> on <date> is on no topic in topics.yaml` | hspf26 today |
| `<caselist> on <date> is on <topic>, which has no taxonomy yet` | a topic with no taxonomy |
| `<caselist>: the parsed store holds no source on its topic yet` | an empty topic |
| `<caselist> is a backfile, which has no landscape report` | a guard; never in a weekly plan |
| `no landscape stage is wired into this run` | the default when the composition root gives no reason (tests) |

### The state in the bucket (ruling 1)

The state lives under `reports/sync/landscape/`, which the run role already writes, so no Terraform
change is needed. It holds `seeded.json` and, per caselist, `<caselist>/classifications.jsonl`,
`<caselist>/scan-acceptances.jsonl` and `<caselist>/review/<topic>-review-queue.csv` and `-placements.csv`.
It sits outside the run-state bundle. The keys name no environment, and the bucket is the one `DEBATE_ENV`
names (`test_no_key_names_an_environment`). The three guards:

* **The seed** refuses a bucket holding the marker unless given `--replace`, and writes the marker last.
  A seed stopped part-way leaves a bucket no report restores from.
* **The shrink guard** compares per topic and taxonomy version. A save is refused when any entry outside
  a version the run moved off would be lost, so a move's new entries cannot hide another topic's loss.
  The first test of it found that a count of totals would have let it through.
* **The keys** are relative to the environment, as above.

**The cache's fields**, read from the Mac's 151,684 lines (all with the same keys):
* six fields: `item_fingerprint` (SHA-256), `override_digest`, `prompt_version`, `taxonomy_version`,
  `topic_id` and `result`;
* `result` holds `confidence`, `method`, `model_id`, `position_id`, `prompt_id`, `prompt_version`,
  `rationale`, `role` and `taxonomy_version`.

The rationales follow 307 templates. Every quoted string in them, 253 distinct, is a taxonomy alias or an
override heading in the committed `config/landscape/`; the one apparent exception was the word "coach's"
splitting a quote. So **the cache holds no evidence text, cite, school, team code or path**. The review
queue and listing hold normalized headings with counts, as they did on the Mac.

### The image (ruling 3)

`scripts/stamp_build.py` copies every `config/landscape/**/*.yaml` at its place into the wheel, but
`released.yaml`, and `check-wheels` requires `config/landscape/topics.yaml`. **Why `released.yaml` stays
out:** it is the release record of each taxonomy's ids. It is read by `scripts/release_landscape_taxonomy.py`
and `tests/config/test_landscape_released_ids.py` only, never by a report, so the run has no use for it.
`this_builds_landscape_config()` gives the stage the bundled copy, or in a checkout the one beside the
code. No `prompts/` is bundled for it.

### A held publish (ruling 4)

The details record `outcome: held` and `unaccepted_hits`. `notifications_for` sends a notice titled
"caselist pull held a landscape report", with counts and `follow docs/runbooks/landscape-report-from-the-cloud-run.md`.
A landscape-only failure's notice names the same runbook as its fix.

### The coach's files and the hand path (rulings 5 and 6)

* `landscape review fetch --caselist <c> --into <folder>` lists and gets only, and refuses a folder inside
  a checkout (`REVIEW_FOLDER_REFUSED`, exit 2).
* `landscape report --restored-copy` in bucket mode goes through `HandReport`. Once the bucket is seeded,
  the report restores the bucket's state into the data directory first, and a publish saves it back
  inside the run lock it already takes, even when the report raised after placing.
* `--json` gains `bucket_state`.

**apply-decisions** is unchanged. Its summary counts the newest weekly snapshot under its `--data-dir`,
by default the Mac's dev data directory. On 2026-11-25 that directory's newest hspolicy26 manifest is
2026-11-03, behind the bucket's weeks.

### Each phase's seconds (the PM's ruling of 2026-12-03)

* **The runner times its phases.** `LandscapeRunService` times the placement (the classifier, its cache
  read included), the text caches (the plan texts through the aff assignments, and the analytic texts)
  and the publish or hold, with an injectable timer (`time.perf_counter` by default). It returns them as
  `LandscapeRunResult.seconds`, a `LandscapeRunSeconds`.
* **The stage times the rest.** It times the raw-source fetch, and the caselist's total from its state's
  restore to its save. A failed fetch keeps its seconds and the total. A phase never reached is `None`.
* **The details keep them.** `LandscapeCaselistDetails` gains `fetch_seconds`, `text_caches_seconds`,
  `placement_seconds`, `publish_seconds` and `total_seconds`, rounded to the hundredth. These are seconds
  and counts, never a path or a name. Older builds read details with `extra="ignore"` and pass over them.
* **A cold run is visible** as `misses` equal or near to `lookups`, with its `total_seconds`.
* **The runbook reads them.** Its new section, [A week's phase seconds](../runbooks/landscape-report-from-the-cloud-run.md#a-weeks-phase-seconds),
  has a read-only block that flags a refill over 900 s and a landscape stage over 1,800 s.

## Red run

The tests were committed with a skeleton (`d96685e`) in which every new name existed and nothing was
wired, guarded, saved or bundled. That meant:
* the state's methods did nothing and refused nothing;
* the stage returned no report;
* the container wired no stage;
* the stale reason stayed;
* no details key or held notice was built;
* `stamp_build` bundled nothing.

`.venv/bin/python -m pytest <the eight new and changed files> -n 8 --tb=line` gave `53 failed, 220 passed,
7 errors`. The 7 errors were `test_pull_stage_lines.py` losing its `world` fixture to
`test_landscape_command.py`'s in one run, a known pitfall. Run apart, the bucket-mode files gave `14 failed,
59 passed`.

**Of the 64 new tests, 53 failed**, grouped by reason:
* assertions on counts, keys, reasons and outcomes;
* a skeleton stage returning no report (`not enough values to unpack`);
* `bucket_state` `null`;
* `DID NOT RAISE` for every guard.

In `test_landscape_stage_in_the_pull.py` all six failed at their first line, the Mac's pull still printing
the stale reason. The 3 changed stage-line pins failed too (26 lines, not 28).

**The 11 that passed**, and why:
* No-op cases a skeleton satisfies: a piece the bucket lacks leaves the local file; a fetch with nothing
  saved copies nothing; no `landscape` key without a stage; no alert after a published week; `bucket_state`
  null in local mode.
* Orders and behaviour that already existed: the bundle saved before the stage, and a raising stage
  failing only itself.
* Refusals the skeleton kept: the commands' environment refusals and their two smoke checks.
* The bundled-config smoke check, which in a source checkout reads the checkout's copy. It bites on
  validate-dev's installed build.

The three fetch tests came after the build. They are shown failing by planted breaks 19 to 21.

**The phase seconds (2026-12-03).** The 6 new tests were committed over a skeleton, `f62c8f6`, that took
the timer and carried the new fields but recorded no seconds: the runner's `seconds` None, no fetch or
total in the stage, and the details' rounding answering None. All 6 failed, each at its assertion with
`None` where seconds belong:
* `test_each_phase_records_the_seconds_it_took_and_the_total_holds_them_all`: `(None, None, None, None, None) == (3.0, 7.0, 5.0, 2.0, 17.0)`;
* `test_a_held_publish_records_its_seconds_as_the_publish_phase`: `(None, None, None) == (2.0, None, 14.0)`;
* `test_a_failed_fetch_keeps_its_seconds_and_the_caselists_total`: `(None, None) == (4.0, 4.0)`;
* `test_the_details_keep_each_phases_seconds_to_the_hundredth`: `(None, …) == (12.35, 601.0, 88.5, 4.0, 706.25)`;
* `test_a_failed_caselist_keeps_the_seconds_it_spent_and_no_phase_it_never_reached`: `(None, None) == (12.35, 706.25)`;
* `test_every_cloud_week_refills_the_text_caches_and_records_each_phases_seconds`: the phases not floats.

The skeleton's unused timings also gave pyright errors, as a skeleton does; the build, `d5169ab`, has none.

## Planted breaks

There were 21, each applied alone with its covering test files run, restored with `git checkout HEAD --`,
and the tree checked clean after each. The harness is `scratchpad/mutants.py`, and no Hypothesis property
is involved. Mutant 20 first printed MISSED because its expected test name was misspelt in the harness:
the intended test had failed on the suppressed digest it asked for. It was run again under the right name.

| # | Planted break | Caught by |
|---|---|---|
| 1 | **a card classified twice**: the restore skips the cache | `test_the_second_week_on_a_fresh_volume_places_nothing_the_cache_holds` |
| 2 | **a model call**: the stage asks for `replay` | `test_the_stage_asks_for_no_model_and_reaches_none` (the run's sentinel: "the weekly stage asked for the model stage (replay, 2000)") |
| 3 | a model stage wired into the stage's run | `test_the_stages_run_has_no_model_stage_and_refuses_a_model_mode` (the replay router's cassette lookup reached, not refused) |
| 4 | **the stale reason restored** | `test_no_run_gives_the_stale_reason_of_a_service_that_has_not_shipped` |
| 5 | the run-wide "nothing new was imported" restored | `test_a_caselist_with_nothing_new_is_not_handed_to_the_stage` |
| 6 | a half-parsed caselist handed to the stage | `test_a_caselist_whose_parse_did_not_finish_is_skipped_saying_so` |
| 7 | the shrink guard never refuses | `test_a_save_that_would_lose_cache_entries_is_refused_and_writes_nothing` |
| 8 | a move excuses another topic's loss | `test_a_move_explains_only_the_entries_of_the_version_it_left` |
| 9 | a second seed goes ahead | `test_a_second_seed_is_refused_and_writes_nothing` |
| 10 | a restore from a bucket never seeded | `test_a_restore_from_a_bucket_never_seeded_is_refused_and_writes_nothing` |
| 11 | the stage goes ahead on a bucket never seeded | `test_a_bucket_never_seeded_skips_every_caselist_naming_the_seed` |
| 12 | the seed's marker written first | `test_a_seed_stopped_part_way_leaves_a_bucket_no_report_restores_from` |
| 13 | a scan hit publishes anyway | `test_a_scan_hit_no_acceptance_covers_holds_the_publish_and_says_how_many` |
| 14 | a held publish sends no alert | `test_a_held_publish_is_in_the_details_and_the_alert_with_counts_and_the_runbook` |
| 15 | the hand report keeps the Mac's state only | `test_after_the_seed_a_publish_from_a_copy_restores_the_buckets_state_and_saves_it_back` |
| 16 | the setting ignored | `test_with_the_setting_off_the_stage_is_skipped_naming_the_setting` |
| 17 | `released.yaml` bundled | `test_stamp_bundles_the_landscape_configuration_at_its_place_but_not_released_yaml` |
| 18 | an environment in the keys | `test_no_key_names_an_environment` |
| 19 | the stage never fetches the raw sources | `test_the_raw_sources_are_fetched_before_the_report_and_counted` |
| 20 | a suppressed source asked for | `test_fetch_raw_sources_asks_for_every_live_source_and_never_a_suppressed_one` |
| 21 | the container wires no fetch | `test_the_stages_run_has_no_model_stage_and_refuses_a_model_mode` |
| 22 | the refill timer started after the plan texts | `test_each_phase_records_the_seconds_it_took_and_the_total_holds_them_all` (`7.0` read `0.0`) |
| 23 | placement and publish swapped in the stage's report | the same (`5.0` read `2.0`) |
| 24 | the total only the runner's phases, not restore to save | the same (`17.0` read `14.0`) |
| 25 | a failed fetch drops its seconds | `test_a_failed_fetch_keeps_its_seconds_and_the_caselists_total` |
| 26 | the details keep seconds unrounded | `test_the_details_keep_each_phases_seconds_to_the_hundredth` |
| 27 | a publish's seconds never measured | `test_each_phase_records_the_seconds_it_took_and_the_total_holds_them_all` (`2.0` read `None`) |

Breaks 22 to 27 were run on 2026-12-03 against `d5169ab`, each restored from `HEAD` after its run. Each
failed at an assertion, never a crash.

## Checks run before the report

**After the phase seconds (2026-12-03, through `be2450c`)**, each with `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest …`:
* `packages/debate_core/tests/application -k landscape` → `580 passed`;
* `packages/debate_core/tests/application/caselist` with the ten `test_caselist_sync*.py` and
  `test_sync_runs*.py` files → `2205 passed`;
* `packages/debate_cli/tests/commands`, `test_container_factories.py`, `test_stamp_build.py`,
  `test_landscape_smoke.py`, the always-run list and `tests/docs` → `1280 passed`;
* the 56 `packages/debate_cli/tests/test_*.py` files → `1205 passed`;
* all 22 `packages/debate_cli/tests/bucket_mode` files, in three batches → `149`, `78` and `113 passed`;
* `ruff check`, `ruff format --check` (2199 files), `lint-imports` (20 kept), `check_thin_handlers.py`,
  `check_command_blocks.py --base origin/dev`, `check_links.py` → clean; `pyright` over the whole project →
  `0 errors` (it first found 8 in the new test helper's `**{"timer": …}`, now passed by keyword);
* `affected_tests.py` → 796 files, effectively the whole suite through `settings.py` and `sync_runs.py`,
  so left to the pull request's `ci` (agreement 10);
* the runbook's new block: `zsh -n` passes, and its reader, run on a made-up record, printed both flags.

**After the sync onto `dev` at `11948d7` (2026-12-03)**, the commit ids in this report are the rebased ones.
The checks were run again, each with `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest …`:
* `packages/debate_core/tests/application -k landscape` → `575 passed`;
* `packages/debate_core/tests/application/caselist`, `test_caselist_sync.py` and
  `test_caselist_sync_landscape_stage.py` → `2093 passed`;
* `packages/debate_cli/tests/commands`, `test_container_factories.py`, `tests/scripts/test_stamp_build.py` and
  `tests/smoke/test_landscape_smoke.py` → `661 passed`;
* the always-run list with `tests/docs` → `619 passed`;
* the bucket-mode files `test_landscape_stage_in_the_pull.py` → `6`, `test_landscape_state_commands.py` →
  `6`, and `test_pull_stage_lines.py` with `test_bucket_mode_lock.py` → `61 passed`;
* `ruff check` and `ruff format --check` → clean (2199 files); `lint-imports` → `20 kept, 0 broken`;
  `check_thin_handlers.py` → `OK: 76`; `pyright` over the whole project → `0 errors`;
* `affected_tests.py` → 796 files, still left to the pull request's `ci`.

**Before the sync:**

* `uv run scripts/affected_tests.py` → 791 files. `settings.py` changed and the root conftest imports
  it, so the selection is effectively whole, over two minutes. Under agreement 10 it is left to the pull
  request's `ci`, with no hand-off.
* Within the bound instead, all with `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest … -n 8`:
  * `packages/debate_core/tests/application -k landscape` → `575 passed`;
  * `packages/debate_core/tests/application/caselist` → `2004 passed in 80.05s`;
  * the ten `test_caselist_sync*.py` and `test_sync_runs.py` files → `195 passed`, plus the optional-stages
    test fixed in `f08e7c1` (`test_caselist_sync.py` → `76 passed`);
  * the always-run list (`tests/architecture`, `tests/specs`, `test_app.py`, `test_help_rendering.py`,
    `test_container_factories.py`) with `tests/docs`, `tests/scripts/test_stamp_build.py` and
    `tests/smoke/test_landscape_smoke.py` → `705 passed`;
  * `packages/debate_cli/tests/commands` → `573 passed`;
  * twelve CLI files pinning config, version, installation, failure codes, the run log and notifiers →
    `175 passed`;
  * `test_landscape_command.py` → `139 passed`;
  * `packages/debate_core/tests/integrations/landscape` → `111 passed`;
  * every `packages/debate_cli/tests/bucket_mode` file, in batches before the fetch commit → `88`, `87` and
    `141 passed`;
  * the four bucket-mode files the later commits reach, after them → `73 passed`.
* No changed test file holds a slow test.
* `uv run --frozen ruff format --check .` → `2176 files already formatted`; `ruff check .` → `All checks passed!`.
* `.venv/bin/pyright packages/debate_core packages/debate_cli scripts/stamp_build.py tests/smoke/test_landscape_smoke.py
  tests/scripts/test_stamp_build.py` → `0 errors`.
* `uv run --frozen lint-imports` → `Contracts: 20 kept, 0 broken`. `scripts/check_thin_handlers.py` → `OK: 76
  … within 25 statements`.
* `scripts/check_command_blocks.py --base origin/dev` → `OK`; `scripts/check_links.py` → `OK: 3968`;
  `docs_index.py --check-descriptions` → `All 73 … have a description`.
* `uv run scripts/validate_specs.py` → `OK: 690 files, 41 epics, 627 tasks, 22 releases`.

## Files changed

* `debate_core/application/caselist/landscape_state.py` (new): the bucket state, the seed, the guards and
  the fetch of the coach's files.
* `debate_core/application/caselist/landscape_stage.py` (new): the stage, the raw-source fetch, the hand
  report and the wiring reasons.
* `debate_core/application/caselist_sync.py`: the per-caselist report types, the stage's eligibility and
  reasons, the parse's per-caselist record, and `no_landscape`.
* `debate_core/application/sync_runs.py`: the `landscape` details key, the held notice, and a
  landscape-only failure's fix.
* `debate_core/application/landscape_run.py`: `NoTopicMapping` carries its snapshot and topic.
* `debate_core/application/settings.py`: `caselist.build_landscape_reports`.
* `debate_core/integrations/landscape/classification_store.py`: `classification_cache_path` and
  `review_directory`.
* `debate_cli/container.py`: `landscape_bucket_state`, `landscape_hand_report`, `weekly_landscape_stage`,
  `landscape_run(model_stage_allowed=)`, and the pull's wiring.
* `debate_cli/commands/landscape_state.py` (new) and `command_registry.py`: `landscape state seed` and
  `landscape review fetch`.
* `debate_cli/commands/landscape.py`: the hand report and `bucket_state`.
* `debate_cli/options/landscape_config.py`: `this_builds_landscape_config`.
* `scripts/stamp_build.py`: bundles `config/landscape/` but `released.yaml`.
* Tests:
  * new: `test_landscape_state.py`, `test_landscape_stage.py`, `test_caselist_sync_landscape_stage.py`,
    `bucket_mode/test_landscape_stage_in_the_pull.py` and `bucket_mode/test_landscape_state_commands.py`;
  * added to: `test_landscape_command.py`, `test_stamp_build.py` and `tests/smoke/test_landscape_smoke.py`;
  * changed pins: `bucket_mode/test_pull_stage_lines.py`, `bucket_mode/test_bucket_mode_lock.py`,
    `test_container_factories.py`, `test_caselist_sync.py`, `caselist/test_pull_stage_lines.py` and
    `caselist/test_pull_run_record_is_read_by_every_build.py`.
* `docs/runbooks/landscape-report-from-the-cloud-run.md`: what lives in the bucket, the hand path over it,
  the seed and the coach's fetch.
* `docs/architecture/evidence-store-layout.md`: the `reports/sync/landscape/` row.
* The phase seconds (2026-12-03): `landscape_run.py` (`LandscapeRunSeconds`, the timer),
  `caselist/landscape_stage.py`, `caselist_sync.py` and `sync_runs.py` (the five seconds fields); tests
  added to `test_landscape_stage.py`, `test_caselist_sync_landscape_stage.py` and
  `bucket_mode/test_landscape_stage_in_the_pull.py`; the runbook's "A week's phase seconds".
* `plan_specs/v1/e40-cloud-caselist-run/t19-landscape-stage-in-the-weekly-run.yaml`: the PM's 2026-12-03
  amendment of the description and ac1, written as ruled.

## Deviations from the spec

1. **Two topics have a taxonomy** (accepted, the PM's ruling of 2026-11-25). `ld-2026-nov-dec-de-extinction`
   is at 1.0.0 beside `policy-2026-27-nhi`. The stage places both, and skips any caselist whose topic has
   none with a current reason.
2. **The budget** (accepted, the same ruling). Dev's AWS budget is ADR-0010's $25; the dev profile's $50
   is the model-spend cap.
3. **`docs/architecture/evidence-store-layout.md`** was outside `constraints.packages`. Its row for the new
   keys was written as the PM's ruling of 2026-11-25 accepted. The PM's amendment on dev added
   `docs/architecture`, and the branch carries it since the 2026-12-03 sync.
4. **ac1's measurement of ruling 2's bound for hspolicy26 moved** to the first dev cloud week after the
   seed (the PM's ruling of 2026-12-03). The session wrote the amendment into the spec's description and
   ac1, as the ruling directed (`be2450c`).
5. **The phase seconds** are scope the PM added on 2026-12-03 (Question 1, C), built in `d5169ab`.

## Decisions and assumptions

1. **The stage fetches the raw sources its volume lacks.** The ruling did not name this; ac1's count
   item 2 did ("the stage fetches the caselist's on-topic sources itself"). A cloud run's parse fetches only
   what it parses. A report reads raw bytes on every run, for its quoted texts and for the two text caches,
   which ruling 2 refills on each volume. Without the fetch the report would read an `unread` for every
   older source, and lose CP texts, plans and aff assignments. So the stage fetches every live, parsable
   source of the caselist with the parse's own `RunState.fetch_sources`, and never a source the suppression
   list stops. The count goes in the details (`sources_fetched`).
   In the bucket-mode test world the weekly archives are cumulative, so a volume holds every source after
   its import and the end-to-end count is 0. The fetch is shown by the stage's tests and the container check.
2. **A hand dry run over a copy, in bucket mode, now reads the bucket.** Once the bucket is seeded it
   restores the bucket's state into the data directory, which is the mirror of the record, and saves
   nothing back. Before the seed it reads the bucket's marker and goes on as before. So after this release
   such a dry run needs a sign-in. The runbook's dry run (`--publish --dry-run`) already signs in.
3. **Eligibility is "parsed to the end in this run".** That covers a caselist imported this run, one owed
   a parse, and one re-parsed in full after a parser bump. A caselist over the failure-rate threshold is
   not handed over: its report would count a half-parsed week.
4. **The stage's outcome.** It is `failed` if any caselist failed, with each failure's code in the details
   and `LANDSCAPE_REPORT_NOT_PUBLISHED` for a publish refused for a reason other than the scan. It is
   `completed` if any caselist was published or held, or reports were written, and `skipped` otherwise.
   Its failure is never in the run's `failure_codes`, so the run ends as it would have.
5. **A held caselist's state is still saved**, so what it placed is not placed again. The acceptance the
   operator records in the hand path is saved back, so the next weekly run publishes past those hits.
6. **`this_builds_landscape_config` in a checkout reads the configuration beside the code**, from any
   working directory, as `cut`'s prompts do.
7. **The bucket-mode test world** now runs the stage in every bucket-mode pull: it is wired, the bucket is
   not seeded, and it skips. Two stage-line pins gained its start and end lines, rather than turning the
   stage off in the shared fixture.
8. **Every Mac-side command keeps its guards**: not a Wednesday, no `DEBATE_` override, no running pull,
   a dry run before an execute (agreement 11), and the lock for the seed.

## Operator counts (ruling 8), as they come in

These are recorded here so the report keeps them; each block's command is in follow-up 1 below.

**hspolicy26, 2026-11-30 (a Monday).** Installed build `v1.1.0-dev.445`. Runbook step 1 fetched 6,923 raw
sources (1,929,118,365 bytes), the ones the 22 restored manifests name, with none suppressed. Step 2's dry
run found all 6,923 already parsed by `2026.11.03-docx-9` (`to_parse 0`), so the parse was skipped.

The counts block ran against the Mac's dev cache, which the 2026-11-10 republish last wrote (151,684 entries
under taxonomy 1.5.1). Model mode was `none`, and both runs were dry runs:

| Snapshot | Sources | Sections | Cards (counted) | Lookups | Hits | Misses | Model calls | Scan hits not accepted |
|---|---|---|---|---|---|---|---|---|
| 2026-11-17 | 5,987 | 74,942 | 195,758 (98,869) | 161,630 | 151,625 | 10,005 | 0 | 0 |
| 2026-11-24 | 6,840 | 87,001 | 225,464 (112,386) | 185,465 | 151,625 | 33,840 | 0 | 0 |

* **The 2026-11-17 week adds 10,005 keys** to the 2026-11-10 cache.
* **The 2026-11-24 week adds 23,835 more.** That week's extra misses equal its extra lookups, so every key
  the 2026-11-17 week placed comes back the next week. This is the reuse the bucket's cache gives the
  weekly stage.
* **Both weeks have the same hits.** This confirms the dry run saved nothing to the cache.
* **59 cached entries go unused by both weeks.** The save guard keeps them.
* **Nothing would be held.** Neither week has a scan hit waiting for acceptance.

**Wednesday 2026-12-02.** The guard stopped the cold run before anything ran.

**The PM's ruling, 2026-12-02, as relayed.** The Wednesday stop needed no ruling. For hsld26:
* **The 2026-12-01 week is measured if that night's run imports it.** It goes into the warm counts after
  2026-11-24, and the cold run reads it as the newest snapshot.
* **The operator then publishes from the same restored copy.** This is hsld26's first LD landscape report
  (snapshot 2026-12-01), made through the runbook's steps 3 and 4, before the copy is deleted.
* **The counts and the cold run come first.** The publish fills hsld26's classification cache, so the
  session tells the operator "counts done, publish now" once the cold run has printed. It holds the hsld26
  delete block until the operator says the publish is done.
* **The stop rules and closing steps stand as ruled.**

**Thursday 2026-12-03, installed build `v1.1.0-dev.445`.** The operator's lines, as the PM relayed them,
counts only. The scan's hits stayed in the operator's terminal.

**hspolicy26:**
* **Restore (runbook step 1).** `exit 0`; 23 manifests; `parsed_version` `2026.11.03-docx-9`; 7,184 parsed
  objects; 7,070 sources named and fetched, 1,968,204,199 bytes, none suppressed. A leftover copy from
  2026-11-30 was found and deleted first, and no other restored copy was on the Mac.
* **Parse dry run.** 7,070 sources, all skipped, `to_parse 0`, so no parse ran.
* **Cold run** (the newest snapshot, over the copy alone, with empty caches):
  * `exit 0`, `code None`, snapshot 2026-12-01;
  * 231,609 cards; 189,761 lookups, all misses;
  * text caches: plan texts 3,159 sources, all read; analytic texts 6,983, all read;
  * 0 model calls;
  * **1,334.99 s real (22.2 minutes)**, **1,700,216,832 bytes peak (1.58 GiB)**.
* **The copy deleted (step 5).** Restored copies 0.

**hsld26** (with 2026-12-01 added to the snapshots, as ruled on 2026-12-02):
* **Restore.** `exit 0`; 24 manifests; `2026.11.03-docx-9`; 10,008 parsed objects; 9,894 sources named and
  fetched, 1,296,658,522 bytes, none suppressed.
* **Parse dry run.** 9,894 sources, all skipped, `to_parse 0`.
* **Warm counts** against the dev data directory. hsld26 has no cache there, so every lookup misses. Each
  run gave `exit 0`, `code None`, `2026.11.03-docx-9` and 0 model calls.

  | Snapshot | Sources | Sections | Cards (counted) | Lookups = misses | Scan hits not accepted |
  |---|---|---|---|---|---|
  | 2026-11-10 | 1,386 | 5,883 | 20,871 (479) | 15,076 | 12 |
  | 2026-11-17 | 1,613 | 6,882 | 23,643 (520) | 17,095 | 2 |
  | 2026-11-24 | 2,911 | 12,720 | 45,277 (973) | 31,659 | 2 |
  | 2026-12-01 | 2,957 | 12,953 | 46,132 (989) | 32,263 | 1 |

  hsld26's report would be held each week until its hits are accepted. Ruling 4 covers this: the hold
  appears in the run's details and alert email, with counts only.
* **Cold run.** `exit 0`, `code None`, snapshot 2026-12-01; 46,132 cards; 32,263 lookups, all misses; text
  caches: plan texts 1,311 sources, all read; analytic texts 2,957, all read; 0 model calls;
  **195.54 s real (3.3 minutes)**, **686,587,904 bytes peak (0.64 GiB)**.
* **The copy is kept** for the operator's LD publish (runbook steps 3 and 4). Its delete block waits until
  the operator says the publish is done.

### Each week's placement load

How many keys each week adds, which is what a weekly stage with the bucket's cache would place:

| Week | hspolicy26 | hsld26 |
|---|---:|---:|
| 2026-11-10 | the cache before: 151,684 entries | 15,076 (its first week, with no cache) |
| 2026-11-17 | 10,005 | 2,019 |
| 2026-11-24 | 23,835 | 14,564 |
| 2026-12-01 | about 4,296 | 604 |

The hspolicy26 figures for 11-17 and 11-24 are cache misses. The others are differences between one
week's lookups and the week before. On hspolicy26 those two measures agreed exactly for 11-24. The
hspolicy26 figure for 12-01 comes from the cold run's 189,761 lookups against 11-24's 185,465, so it is
a difference, not a miss count.

### Judged against the rulings

**Ruling 8's stops: neither run passed them.**

| Caselist | Time (stop: 1,800 s) | Peak memory (stop: 16 GiB) |
|---|---|---|
| hspolicy26 | 1,335 s | 1.70 GB (1.58 GiB) |
| hsld26 | 196 s | 0.69 GB (0.64 GiB) |

**Ruling 2's 15-minute bound on the text-cache refill: met for hsld26; for hspolicy26 it cannot be shown
from this evidence. This is a stop for the PM.** I did not switch to (b), and I asked for no further
restore. What there is:
* **Nothing splits the refill from the rest of the run.**
  * The report's JSON has counts and no times.
  * No CLI log covers a landscape run.
  * hspolicy26's `/usr/bin/time` file was overwritten by hsld26's cold run, which used the same name, so
    its CPU time is lost.
* **hsld26's time file survives** on this Mac. Read for numbers only, it gives 195.54 s real, 652.89 s
  user and 10.21 s sys.
  * Assume the text caches fill on 6 processes and the rest runs on one core. The Mac's
    `parse.workers` default is 11 cores minus one, capped at 6.
  * Then real = W/6 + S and user = W + S, where W is the work done on the 6 processes and S is the
    single-core time. That gives W ≈ 549 s and S ≈ 104 s, so the refill took about **92 s** of the
    run's 196.
  * Even taking the whole run as refill, hsld26 is under 15 minutes.
* **For hspolicy26, two readings disagree:**
  * **By CPU work, about 7 minutes.** v1-e32-t11 measured about 980 s of CPU work across its workers
    for 3,825 analytic sources, which is 0.256 s a source. hsld26's split gives 0.129 s for each source
    read. hspolicy26's sources are 2.1 times larger on average (278 KB against 131 KB), so the two rates
    agree. hspolicy26 reads 6,983 sources for the analytic texts and 3,159 for the plan texts, which
    comes to about 2,600 s of CPU work. Spread perfectly over 6 processes, that is **7.2 minutes**.
  * **By measured time, 14 to 17 minutes.** The analytic texts alone took 551.1 s (2026-10-24) and
    458.9 s (2026-10-25) for 3,825 sources, on a Mac other work was loading. Scaled to 6,983 sources,
    that is **14.0 to 16.8 minutes** before the plan texts.
* **What this leaves.** The whole cold run, 22.2 minutes, caps the refill, but nothing measured sets a
  floor under the rest of the run. Even hsld26's split depends on its parallelism: anywhere from 3.3
  processes, where S is 0, to 6, where S is 104 s. So hspolicy26's refill is somewhere between about 7
  and 22 minutes, and "under 15" cannot be shown.

**On Fargate (estimates, ADR-0020 (2)).**
* **The assumption.** A Graviton vCPU does about half an M3 Pro core's work, so the task's 8 parse
  processes do about what the Mac's 6 do. The pooled refill would therefore take about as long as on
  the Mac, and the single-core part about twice as long. The cost is $0.3818 an hour, at 4.3 runs a
  month.
* **hsld26:** 92 s + 2 × 104 s, about **5.0 minutes**, **$0.032 a run**.
* **hspolicy26:** its split is not known, so the bounds are 22.2 minutes (if all of it were pooled) and
  44.5 minutes (if all of it were single-core).
  * With hsld26's single-core share (53%), it is **34.1 minutes**.
  * With the CPU-work refill estimate, it is **37.3 minutes**.
  * That is **$0.14 to $0.28 a run**.
* **Both caselists:** **27 to 50 minutes** a run, **$0.17 to $0.32** a run, **$0.75 to $1.35 a month**.
* **What these figures cover, corrected on 2026-12-03.** They are cold runs, in which every key is
  placed. As sent to the PM they said a weekly run takes these times or less. That was wrong. Under
  ruling 2 (a) every cloud run starts on a fresh volume and refills the text caches in full, so a weekly
  run is:
  * the whole refill, the same as the cold run's;
  * plus the raw-source fetch, which the cold runs on the Mac did not do (in-region time not measured);
  * plus the placement of that week's new keys (0.6 to 34 thousand, against 190 thousand cold);
  * plus the report's build and scan, the same as the cold run's.

  The only saving is placing the cached keys, whose share of the single-core time was not measured. So
  a weekly hspolicy26 stage on Fargate is estimated near the cold range, **22 to 45 minutes**, and the
  first dev cloud week's phase seconds will measure it.
* **Against ruling 8, as ruled on 2026-12-03.** Its 30 minutes covers the weekly stage only. A cold run,
  after a taxonomy move or a cache purge, is bounded by the run's 6-hour deadline, and the pull's state
  is saved before the stage. The cold Fargate estimate, **22 to 45 minutes**, is an estimate, not a stop.
* **Memory** is no concern: a 1.58 GiB peak in a 32 GiB task. With the 87-minute run of 2026-11-05, both
  caselists stay far inside the 6-hour deadline.

### The PM's ruling (2026-12-03), as relayed

**The hsld26 publish and delete.** The operator published hsld26's first LD landscape report from the
restored copy (runbook steps 3 and 4):
* snapshot 2026-12-01, taxonomy 1.0.0;
* `exit 0`, 0 model calls, 8 files uploaded, 0 unchanged, nothing refused;
* one scan hit, accepted by its digest after the coach read it;
* no page over budget; the largest was a position page at 38,336 bytes.

`released.yaml` was not modified; the PM writes the LD 1.0.0 lock in the next PM batch. Step 5 removed
the copy and the runbook's files: restored copies 0, restored before the marker 0.

**Question 1 (the hspolicy26 refill): C.** Option B was moot, the hsld26 copy being deleted.
* **The scope addition.** Per caselist, the run details keep the seconds of the text-cache refill, the
  raw-source fetch, the placement and the publish or hold, and the total, as counts and seconds only.
  Tests cover them, including one that pins the refill seconds present when the caches were empty.
  Built: [Each phase's seconds](#each-phases-seconds-the-pms-ruling-of-2026-12-03).
* **The report's weekly claim is corrected.** A weekly run is the full refill, the fetch and that week's
  new keys ([above](#judged-against-the-rulings)).
* **ac1 is amended.** Ruling 2's bound for hspolicy26 is recorded from the first dev cloud week that runs
  the stage, after the seed, and the stop moves to that record:
  * a refill over 15 minutes there has the PM open a follow-up task for ruling 2 (b), which saves the
    text caches with the state;
  * a weekly stage over 30 minutes is reported to the PM, with ruling 7's setting available.

  Written into the spec's ac1 and description (`be2450c`).
* **A new operator follow-up** reads the phase seconds from that week's details (Operator follow-ups 2).
* **Every block left for the operator** puts the caselist in its time files' names.

**Question 2: ruling 8's 30 minutes covers the weekly stage only.** A cold run, after a taxonomy move or
a cache purge, is bounded by the run's 6-hour deadline, and the pull's state saves first. The stage's
details show a cold run as the keys it placed (`misses` near `lookups`) and its `total_seconds`. The cold
Fargate estimate of 22 to 45 minutes is recorded as an estimate, not a stop.

## Operator follow-ups

1. **Done 2026-11-30 and 2026-12-03.** The counts are recorded
   [above](#operator-counts-ruling-8-as-they-come-in), the hsld26 LD report is published, and both copies
   and the runbook's files are deleted. Nothing here is to run again. The blocks below are kept for the
   record, with two changes made after they ran:
   * the cleanup block's `find -H`;
   * the caselist in every output file's name (`landscape-count-${CASELIST}-…`,
     `landscape-time-cold-${CASELIST}.txt`), as the PM ruled on 2026-12-03. Without it, hsld26's cold run
     overwrote hspolicy26's time file.

   **ac1's remaining counts (ruling 8), before the report closes.** These are hspolicy26's 2026-11-17 and
   2026-11-24 and hsld26's 2026-11-10 to 2026-11-24, with the stage's time and peak memory. Run them with
   the installed dev build you have, on any day but Wednesday, one caselist per pass, in one window. Expected
   runtime is about 40 to 75 minutes for both caselists.

   Each pass:
   * the setup block below;
   * the runbook's [step 1](../runbooks/landscape-report-from-the-cloud-run.md#1-restore-the-copy-with-the-caselists-raw-sources)
     and [step 2](../runbooks/landscape-report-from-the-cloud-run.md#2-parse-the-copy-with-this-build-into-the-copy)
     as written;
   * **the counts block**: a dry run per snapshot against your data directory's cache, giving the new keys
     each week;
   * **the cold block**: one dry run of the newest snapshot over the copy alone, with
     `DEBATE_STORAGE__DATA_DIR` naming the copy for that one command, as step 2 does. It starts, as a cloud
     volume does, with no text caches and no classification cache, so its seconds and peak memory are the
     stage's measure. Everything it writes is in the copy;
   * the runbook's [step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy) and the
     cleanup block.

   Stop and send me the lines if the cold run's `text_caches` reads take it over 15 minutes, its
   `real_seconds` pass 1800, or its `max_rss_bytes` pass 16 GB (17179869184). Ruling 8 says to report
   those, never to resize.

   **The hspolicy26 pass.** Pull the main checkout on `dev` first. The setup:

   **Operator command** (expected runtime a few seconds)
   Where: your Mac, in a new terminal window
   ```bash
   CASELIST=hspolicy26
   SNAPSHOTS=(2026-11-17 2026-11-24)
   COPY="$HOME/.debate-research/landscape-copy-${CASELIST}"
   CFG="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence/config/landscape"
   debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
   debate-research landscape report --help | grep -c -- '--restored-copy'
   git -C "$CFG" rev-parse --abbrev-ref HEAD
   grep -c -E "caselist: ${CASELIST}\$" "$CFG/topics.yaml"
   date +%A
   df -g "$HOME" | awk 'NR == 2 { print $4 " GB free" }'
   ```
   Success looks like a dev tag, a count of 1 or more, `dev`, a count of 1, a day that is not Wednesday,
   and 15 GB free or more. Then steps 1 and 2 of the runbook.

   The counts, against your dev data directory's cache:

   **Operator command** (expected runtime about 5 to 12 minutes a snapshot)
   Where: your Mac, in the same window
   ```bash
   if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && for S in "${SNAPSHOTS[@]}"; do env DEBATE_ENV=dev debate-research --json landscape report --caselist "$CASELIST" --snapshot "$S" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --dry-run > "/tmp/landscape-count-${CASELIST}-${S}.json"; echo "snapshot ${S} exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; c = d.get("counts") or {}; k = (d.get("classification") or {}).get("cache") or {}; print("code", (e.get("error") or {}).get("code"), "snapshot", d.get("snapshot"), "parsed_version", d.get("parsed_version")); print("sources", c.get("sources"), "sections", c.get("sections"), "cards", c.get("cards"), "counted", c.get("cards_counted")); print("cache_lookups", k.get("lookups"), "hits", k.get("hits"), "misses", k.get("misses")); print("model_calls", d.get("model_calls"), "not_yet_accepted", (d.get("scan") or {}).get("not_yet_accepted"))' "/tmp/landscape-count-${CASELIST}-${S}.json"; done; fi
   ```
   Success looks like, for each snapshot, `exit 0`, `code None`, `parsed_version` starting
   `2026.11.03-docx-9`, `cache_lookups` above zero and `model_calls 0`. `UNKNOWN_SNAPSHOT` for a date
   means the cloud run has not imported that week; send what the others printed.

   The cold run, the newest snapshot, over the copy alone:

   **Operator command** (expected runtime about 10 to 25 minutes)
   Where: your Mac, in the same window
   ```bash
   if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else cd "$HOME" && caffeinate -i /usr/bin/time -l -o /tmp/landscape-time-cold-${CASELIST}.txt env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json landscape report --caselist "$CASELIST" --config-dir "$CFG" --model-mode none --dry-run > /tmp/landscape-count-cold-${CASELIST}.json; echo "cold exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; c = d.get("counts") or {}; k = (d.get("classification") or {}).get("cache") or {}; t = d.get("text_caches") or {}; w = open(sys.argv[2]).read().splitlines(); print("code", (e.get("error") or {}).get("code"), "snapshot", d.get("snapshot")); print("cards", c.get("cards"), "cache_lookups", k.get("lookups"), "misses", k.get("misses")); print("text_caches", [((t.get(n) or {}).get("sources"), (t.get(n) or {}).get("read")) for n in ("plan_texts", "analytic_texts")]); print("model_calls", d.get("model_calls")); print("real_seconds", [l.split()[0] for l in w if " real " in l][:1], "max_rss_bytes", [l.split()[0] for l in w if "maximum resident set size" in l][:1])' /tmp/landscape-count-cold-${CASELIST}.json /tmp/landscape-time-cold-${CASELIST}.txt; fi
   ```
   Success looks like `cold exit 0`, `code None`, the newest snapshot, `misses` equal to `cache_lookups`
   (an empty cache), two `text_caches` pairs whose reads are above zero, `model_calls 0`, and a
   `real_seconds` and `max_rss_bytes`. Send me every line the blocks printed. They hold counts, versions,
   seconds and bytes only. Then step 5 of the runbook, and this cleanup:

   **Operator command** (expected runtime a second)
   Where: your Mac, in the same window
   ```bash
   find -H /tmp -maxdepth 1 -type f \( -name 'landscape-count-*.json' -o -name 'landscape-time-*.txt' \) -print -delete | awk '{ print } END { print "deleted: " NR }'
   ```
   Success looks like `deleted:` and a count above zero. On macOS `/tmp` is a link to `/private/tmp`,
   and `find` follows a link given as its starting point only with `-H`. Without it, the block printed
   `deleted: 0` on 2026-12-03 and left the files in place. Fixed here. The runbook's own step 5 already
   used `find -H` and named its files to `rm -f`, so it needed no change.

   **The hsld26 pass**, in a new window: the same blocks after this setup, whose `topics.yaml` count is 3.
   As the PM ruled on 2026-12-02, the order is the counts, then the cold run, then the operator's publish
   of snapshot 2026-12-01 through the runbook's steps 3 and 4, then step 5 and the cleanup.

   **Operator command** (expected runtime a few seconds)
   Where: your Mac, in a new terminal window
   ```bash
   CASELIST=hsld26
   SNAPSHOTS=(2026-11-10 2026-11-17 2026-11-24 2026-12-01)
   COPY="$HOME/.debate-research/landscape-copy-${CASELIST}"
   CFG="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence/config/landscape"
   debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
   debate-research landscape report --help | grep -c -- '--restored-copy'
   git -C "$CFG" rev-parse --abbrev-ref HEAD
   grep -c -E "caselist: ${CASELIST}\$" "$CFG/topics.yaml"
   date +%A
   df -g "$HOME" | awk 'NR == 2 { print $4 " GB free" }'
   ```
   hsld26 has no classification cache on the Mac, so each snapshot's `misses` equals its `cache_lookups`.
   A week's new keys are the difference between one snapshot's lookups and the one before.
   `UNKNOWN_SNAPSHOT` for 2026-12-01 means the 2026-12-02 run did not import that week.

2. **After the first dev cloud week that runs the stage, after the seed: read its phase seconds**
   (ac1 as amended on 2026-12-03). Run the runbook's [A week's phase seconds](../runbooks/landscape-report-from-the-cloud-run.md#a-weeks-phase-seconds)
   block, with a Mac build carrying this task, on a day that is not a Wednesday, and send the PM every
   line. hspolicy26's `refill` is ruling 2's measure:
   * `refill over 900` has the PM open the ruling 2 (b) follow-up task;
   * `over 1800` on the landscape stage is reported to the PM, with ruling 7's setting available.

   A week whose details hold `no landscape details` ran an image without the stage: read the next one.
3. **After the merge and the dev release: the seed.** Run the runbook's
   [Seed the bucket, once](../runbooks/landscape-report-from-the-cloud-run.md#seed-the-bucket-once): its
   dry run, then, after the PM reads the counts, its execute. It goes after the last hand publish and before
   the first weekly run whose image carries the stage, on a day that is not a Wednesday. Until it runs, that
   weekly run skips every caselist, naming the seed.
4. **The run's image.** The deploy of an image built from a release carrying this task is the operator's,
   on a day the PM names, never a Wednesday. No Terraform change: the setting defaults on and the task
   definition sets no new variable. After the first weekly run with it, follow-up 2 reads its `landscape`
   details, which hold counts and seconds only.
5. **For the coach:** the runbook's [The coach's review files](../runbooks/landscape-report-from-the-cloud-run.md#the-coachs-review-files)
   after a weekly run.

## Follow-up work

* **apply-decisions' summary counts the Mac's store** (ruling 5's question). Its counts come from the
  newest snapshot under `--data-dir`, by default the dev data directory, whose newest hspolicy26 manifest is
  2026-11-03. The proposal is that the runbook point `--data-dir` at a restored copy when the coach
  decides. The option already exists, so this needs no code, only a step in the taxonomy guide. It belongs
  to E32.
* **The review-order model does not stand.** It was trained under 1.4.0, so every queue keeps today's
  order. Retraining is E32's (`v1-e32-t26`).
* **A removal and the landscape state.** The queue's and listing's counts include a removed source until
  the next report rewrites them, as on the Mac. The bucket copy is rewritten every week. Whether
  `caselist remove` should rewrite them at once is a question for E29/E32, not built here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted for a full merge. The node passes, ac2 passes, and ac1 passes as amended on 2026-12-03. The
Goal is `Succeeded`.

* **The stage, as ruled on 2026-11-25.** It restores the state from the bucket, fetches what the volume
  lacks, places with no model, publishes or holds, and saves back. A landscape failure never costs the
  week's pull: the run-state bundle saves first, and a caselist's failure is its own. The three bucket
  guards (the seed marker written last, the per-version shrink guard, and keys with no environment) are
  each shown by a planted break. The first shrink-guard test catching a totals-only comparison is the
  kind of find planted breaks are for.
* **The PM's 2026-12-03 rulings are built as written.**
  * The five phase fields are in the details, rounded, counts and seconds only, and red against a
    skeleton first.
  * The empty-cache refill is pinned.
  * The weekly estimate is corrected: a weekly run is the full refill plus the fetch plus the week's new
    keys, so it is near the cold range, not below it.
  * ac1 and the description are amended as ruled.
  * The runbook's reader flags a refill over 900 s and a stage over 1,800 s. I checked its keys against
    `LandscapeCaselistDetails` and `caselist runs --remote`.
* **The cache holds no evidence text.** The six fields and the rationale audit (307 templates, 253 quoted
  strings, all of them taxonomy aliases or override headings) settle ruling 1's condition.
* **Decision 1, the raw-source fetch, is accepted.** Without it a report on a fresh volume would read
  `unread` for every older source. It never asks for a suppressed source (planted break 20). It costs
  about 2 GB of in-region reads a week for hspolicy26, inside the task's 100 GiB volume, and its seconds
  are now measured.
* **Decision 2 is accepted.** A bucket-mode hand dry run now signs in, and the runbook's dry run already
  does.
* **Decisions 3 to 8 are accepted.**
* **Deviations 1 to 5 are accepted.** Deviation 3 is resolved by the PM's amendment on `dev`.
* **The operator counts are recorded faithfully.** The hsld26 refill split (about 92 s) is honest about
  its assumption. The hspolicy26 bound, between about 7 and 22 minutes, is why the measurement moved to
  the first cloud week.
* **Two reporting nits, not blocking.**
  * Planted breaks' opening line still says "There were 21", and ac2's row says 21 of 21, while the
    table holds 27, all caught.
  * ac1's first row still reads PARTIAL. ac1 is met as a whole by its second row, as amended.
* **Into the PM's batch:**
  * the LD 1.0.0 lock in `released.yaml`;
  * the follow-up work (apply-decisions' `--data-dir` step to E32; `caselist remove` and the landscape
    files to E29/E32).
  * When the first cloud week reports, the PM records ruling 2's hspolicy26 refill. A refill over 900 s
    opens the ruling 2 (b) task.
* **The operator's order after the merge:**
  1. the dev release;
  2. the image deploy, on a day the PM names;
  3. the seed's dry run, then its execute after the PM reads the counts;
  4. the first Wednesday;
  5. follow-up 2's read.
  None of these on a Wednesday.
* **The checks.** The affected set is effectively the whole suite through `settings.py`, so it goes to
  the pull request's `ci`, per agreement 10. **Merge on a green `ci`.**

`scripts/task pr`
