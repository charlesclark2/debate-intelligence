# Session report: v1-e40-t19-landscape-stage-in-the-weekly-run

| | |
|---|---|
| Task | `v1-e40-t19-landscape-stage-in-the-weekly-run` — The weekly cloud run builds the landscape reports, counted for cost first |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t19-landscape-stage-in-the-weekly-run.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t19-landscape-stage-in-the-weekly-run.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t19-landscape-stage-in-the-weekly-run` |
| Session status | PARTIAL: ac1's counts and proposal are written; waiting on the operator's counts and the PM's ruling before any code <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This session did ac1 and nothing else: counts and a proposal, read-only, with no code. The counts it
could take came from the operator's dev data directory, read in place: hspolicy26's four local bundles,
the classification cache and the cloud run's 2026-11-05 details. Those cover 2026-10-20 to 2026-11-10.
The weeks after that, hsld26's counts and the stage's time and peak memory need a restore from the
bucket, so they are an operator measurement (Operator follow-ups 1). That measurement must not run on a
Wednesday, and today, 2026-11-25, is one. Two findings disagree with the brief. **Two topics have a
taxonomy, not one:** `topics.yaml` gives hsld26's de-extinction topic (2026-11-06 to 2026-12-31)
taxonomy `1.0.0`. And **v1-e32-t30's ruling keeps the text caches out of any bucket**, which decides part
of where the state can live. The cost is small either way: under $1 a month for a stage of up to half an
hour, and no model spend.

**The PM should look first at** the proposal's first question, where the state lives, which needs a
ruling whatever the operator's counts say.

The Goal stays **InProgress**. ac2 (the stage built as ruled) waits on the ruling, on v1-e32-t64's merge
and on a `scripts/task sync`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `landscape-stage-in-the-weekly-run` | In progress | ac1's counts and proposal written (below). Nothing built: the PM rules first, then t64 merges and the branch syncs |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: counts first (cards a weekly stage would classify per caselist, their cost at the committed prices, what the image lacks, where the state would live), sent to the PM before building | PARTIAL | [Counts](#counts-ac1-2026-11-25), committed before any code. Measured: hspolicy26 2026-10-20 to 2026-11-10, the cache, the prices, the image, the state, the skip reasons. Not measured yet: hspolicy26 after 2026-11-10, hsld26 on its new topic, the stage's time and memory (Operator follow-ups 1) |
| ac2: as ruled, by tests shown failing first: the stage runs in the weekly run, classifies only what the cache lacks, publishes the reports, and its skip reason when skipped is current | NOT RUN | Waits on the PM's ruling and t64's merge |
| Node: Weekly landscape stage tests pass (`uv run pytest packages/debate_core/tests/application -k landscape`) | NOT RUN | No code yet |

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

## Files changed

* `docs/session-reports/v1-e40-t19-landscape-stage-in-the-weekly-run.md`: this report (ac1's counts and
  proposal). No code.

## Deviations from the spec

1. **Two topics have a taxonomy.** The brief says only `policy-2026-27-nhi` has one, but `topics.yaml`
   gives `ld-2026-nov-dec-de-extinction` taxonomy `1.0.0` from 2026-11-06. So hsld26 is counted, and the
   stage would place hsld26 from its 2026-11-10 snapshot. The counts above report what the file says.
2. **The budget.** The brief sets the cost against "dev's $50 monthly budget". That is the dev profile's
   model-spend cap. ADR-0010's AWS budget for dev is $25. The cost is set against both.
3. **ac1 is partial.** The counts after 2026-11-10, hsld26's counts and the stage's time need a restore
   from the bucket, which is the operator's. They are Operator follow-ups 1, not run, because today is a
   Wednesday.

## Decisions and assumptions

* **hspolicy26's weekly counts come from its published bundles,** whose headers state the snapshot,
  taxonomy, parser, cards, counted cards and rounds. They are the runs as they happened, not a re-count.
* **"New against the cache" is stated as the cache's own rule,** not measured for 2026-10-20 to
  2026-11-10. Each published run wrote the cache, and the dry runs' lookups, hits and misses for those
  weeks were not kept. Operator follow-ups 1 measures it for the weeks after.
* **The stage's time is left as a table over measured prices,** not guessed. ADR-0020's Graviton factor
  is marked as the estimate it is.

## Operator follow-ups

1. **ac1's remaining counts: hspolicy26 after 2026-11-10 and hsld26 on its new topic, with the time and
   peak memory a stage would take.** These blocks are the runbook's steps 1, 2 and 5, unchanged, around
   one new block that runs a timed dry run per snapshot. A dry run asks no model and needs no sign-in. It
   writes only the dev data directory's plan-text and analytic-text caches, as the runbook's step 3 does
   (v1-e32-t30), and nothing in any bucket. Run it on any day but Wednesday, not while a cloud run holds
   the lock, and one caselist per pass in one terminal window. Expected runtime about 30 to 60 minutes
   for both:
   * the restores, 3 to 10 minutes each;
   * the parses, none to about 20 minutes, depending on what the bucket holds at docx-9;
   * the timed dry runs, about 5 to 12 minutes each for hspolicy26 and a few minutes each for hsld26;
   * the deletes, about a minute each.

   **The first pass: hspolicy26.** Pull the main checkout on `dev` first, as the runbook's
   [Before you start](../runbooks/landscape-report-from-the-cloud-run.md#before-you-start) says. This
   block is that section's check block with the snapshots added, so do not run the runbook's own block
   as well:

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
   Success is the runbook's: a dev tag, a count of 1 or more, `dev`, a count of 1 or more, a day that is
   not Wednesday, and 15 GB free or more. Then run the runbook's
   [step 1](../runbooks/landscape-report-from-the-cloud-run.md#1-restore-the-copy-with-the-caselists-raw-sources)
   and [step 2](../runbooks/landscape-report-from-the-cloud-run.md#2-parse-the-copy-with-this-build-into-the-copy)
   as written, in the same window, and stop where they say to stop. Then the timed dry runs:

   **Operator command** (expected runtime about 5 to 12 minutes a snapshot)
   Where: your Mac, in the same window
   ```bash
   if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else cd "$HOME" && for S in "${SNAPSHOTS[@]}"; do caffeinate -i /usr/bin/time -l -o "/tmp/landscape-time-${S}.txt" env DEBATE_ENV=dev debate-research --json landscape report --caselist "$CASELIST" --snapshot "$S" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --dry-run > "/tmp/landscape-count-${S}.json"; echo "snapshot ${S} exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; c = d.get("counts") or {}; k = (d.get("classification") or {}).get("cache") or {}; m = (d.get("classification") or {}).get("model") or {}; q = d.get("review_queue") or {}; t = d.get("text_caches") or {}; s = d.get("scan") or {}; w = open(sys.argv[2]).read().splitlines(); print("code", (e.get("error") or {}).get("code"), "snapshot", d.get("snapshot"), "parsed_version", d.get("parsed_version")); print("sources", c.get("sources"), "sections", c.get("sections"), "cards", c.get("cards"), "counted", c.get("cards_counted"), "rounds", c.get("rounds")); print("cache_lookups", k.get("lookups"), "hits", k.get("hits"), "misses", k.get("misses")); print("queue_rows", q.get("rows"), "queue_items", q.get("items")); print("text_caches", [((t.get(n) or {}).get("sources"), (t.get(n) or {}).get("cached"), (t.get(n) or {}).get("read")) for n in ("plan_texts", "analytic_texts")]); print("model_calls", d.get("model_calls"), "would_ask", m.get("would_ask")); print("scan_hits", len(s.get("hits") or []), "not_yet_accepted", s.get("not_yet_accepted")); print("real_seconds", [l.split()[0] for l in w if " real " in l][:1], "max_rss_bytes", [l.split()[0] for l in w if "maximum resident set size" in l][:1])' "/tmp/landscape-count-${S}.json" "/tmp/landscape-time-${S}.txt"; done; fi
   ```
   Success looks like, for each snapshot:
   * `snapshot … exit 0` and `code None`;
   * the snapshot named, and `parsed_version` starting `2026.11.03-docx-9`;
   * `sources`, `cards`, `cache_lookups` and `real_seconds` above zero;
   * `model_calls 0` and `would_ask 0`.

   `UNKNOWN_SNAPSHOT` for `2026-11-24` means the cloud run has not imported that week. Send what the other
   snapshot printed. If the dry run stops on `topics.yaml` before reading anything, the installed build is
   older than the configuration, as on 2026-11-06. Stop and tell me rather than switching to `uv run`.
   Send me the lines each snapshot printed. They hold counts, versions, seconds and bytes only. Then
   delete the copy with the runbook's
   [step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy), and this block's own
   files:

   **Operator command** (expected runtime a second)
   Where: your Mac, in the same window
   ```bash
   find /tmp -maxdepth 1 -type f \( -name 'landscape-count-*.json' -o -name 'landscape-time-*.txt' \) -print -delete | awk '{ print } END { print "deleted: " NR }'
   ```
   Success looks like `deleted:` followed by twice the number of snapshots.

   **The second pass: hsld26**, in a new window. The same blocks, starting with this one in place of the
   first:

   **Operator command** (expected runtime a few seconds)
   Where: your Mac, in a new terminal window
   ```bash
   CASELIST=hsld26
   SNAPSHOTS=(2026-11-10 2026-11-17 2026-11-24)
   COPY="$HOME/.debate-research/landscape-copy-${CASELIST}"
   CFG="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence/config/landscape"
   debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
   debate-research landscape report --help | grep -c -- '--restored-copy'
   git -C "$CFG" rev-parse --abbrev-ref HEAD
   grep -c -E "caselist: ${CASELIST}\$" "$CFG/topics.yaml"
   date +%A
   df -g "$HOME" | awk 'NR == 2 { print $4 " GB free" }'
   ```
   The `topics.yaml` count is 3 for hsld26, one for each of its topics.
   hsld26 has no classification cache, so `misses` will equal `cache_lookups`. A week's new items are the
   difference between one snapshot's lookups and the one before.

## Follow-up work

* **The review-order model does not stand.** It was trained under taxonomy 1.4.0, and the topic is now
  1.5.1, so every run's queue is in today's order. Retraining it is E32's (`v1-e32-t26`'s operator steps),
  not this task's. Until then the stage has nothing to carry for it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
