# Session report: v1-e40-t54-bucket-mode-tests-reuse-botocore-sessions

| | |
|---|---|
| Task | `v1-e40-t54-bucket-mode-tests-reuse-botocore-sessions` — The bucket-mode tests spend less CPU on botocore sessions and moto's version listing |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t54-bucket-mode-tests-reuse-botocore-sessions.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t54-bucket-mode-tests-reuse-botocore-sessions.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t54-bucket-mode-tests-reuse-botocore-sessions` |
| Session status | COMPLETE |

## Summary

**The bucket-mode folder takes half the time it did: 109 s to 51 s of wall time and 936 s to 449 s of CPU
time, the means of two runs each way, run alternately, with the same 359 tests passing.** Every
botocore session a test opens now reads the service models through one loader for the test process.
The loader is handed over through botocore's own public hooks (`botocore.register_initializer` and
`Session.register_component`). No session or client is shared: each world still opens its own, with its
own credentials, profile, endpoint and event hooks, and a new test shows that none of them passes from
one world to the next.

**The spec's second cause is no longer worth fixing.** moto's version listing is 0.6% of the folder's
CPU time (2.4 of 415 s), and at most 0.23 s in any one test. So no test's objects or listings were
changed, and the only set-up that changed is the shared world fixture. No product code changed.

**One question for the PM** (below): moto reloads its S3 URL module twice for every request, now 8% of
the folder's CPU time. Only a private name reaches it, so it is left as it is.

## What was measured before any change

The folder, run alone under the machine's one-run lock: `359 passed in 232.45s`, 234.1 s of wall time
and 1,184.8 s of CPU (817.9 user, 366.9 system), in one run, not split. The Mac's one-minute load
averaged 25 (23 to 30), with no other session holding the lock: Spotlight's indexer and desktop apps
were busy. The before-and-after figures below were therefore taken again, alternately.

**The three slowest tests of that run**, each run alone in one process (`-n 0`), with timers on each
cause. Each figure is thread CPU time, exclusive of the causes nested in it:

| Cause | Parse still owed after a removal (`the-owed-weeks-only-unparsed-source`) | Run sent SIGTERM at `download` | Run killed after its first bucket write |
|---|---|---|---|
| CPU time, all causes | 3.72 s | 2.81 s | 2.64 s |
| botocore reading its service models | 1.08 s (29%) | 0.69 s (25%) | 0.64 s (24%) |
| Python's garbage collection | 0.47 s (13%) | 0.51 s (18%) | 0.58 s (22%) |
| botocore building and sending requests | 0.37 s (10%) | 0.34 s (12%) | 0.30 s (11%) |
| moto answering requests, other than the next two rows | 0.28 s (7%) | 0.25 s (9%) | 0.22 s (8%) |
| moto reloading its S3 URL module | 0.14 s (4%) | 0.12 s (4%) | 0.11 s (4%) |
| moto copying the bucket for a version listing | 0.04 s (1%), 19 listings | none | none |
| The rest: the commands, the parse, YAML, SQLite, opening sessions and clients | 1.34 s (36%) | 0.90 s (32%) | 0.79 s (30%) |

* **The spec's first cause stands** and is the largest single one.
* **The second does not.** These tests make 0 to 32 version listings, and the folder's heaviest user
  makes 61, for 0.23 s of its 3.60 s.
* **Garbage collection was mostly the first cause again.** The service models read for each session are
  hundreds of thousands of objects, which every full collection walks. With one loader it fell to 0.13,
  0.13 and 0.08 s in the same three tests, with no setting changed.

## Before and after

On the operator's Mac (11 cores), `-n auto`, the same 359 test ids in every run, all passing. The
before and after runs alternate, each alone under the one-run lock. The after runs leave out the new
test file, so that both sides are the same tests.

| Run | Wall time | CPU time (user + system) | One-minute load, mean (range) |
|---|---|---|---|
| Before, first pair | 117.5 s | 960.2 s (687.7 + 272.6) | 34 (9 to 82) |
| After, first pair | 51.0 s | 451.3 s (376.1 + 75.3) | 56 (46 to 70) |
| Before, second pair | 101.5 s | 910.9 s (670.8 + 240.1) | 33 (26 to 43) |
| After, second pair | 51.7 s | 447.3 s (375.2 + 72.1) | 29 (22 to 43) |

The finished folder, with the two new tests: `361 passed in 79.12s`, 487.1 s of CPU, at a mean load of
47. CPU time is the steadier figure; wall time moves with what else the Mac is doing.

**The five slowest tests** of the second pair, in seconds under `-n auto`:

| Before | s | After | s |
|---|---|---|---|
| `test_the_same_removal_run_again_from_another_data_directory_plans_it_and_suppresses_it` | 10.0 | the same test | 7.5 |
| `test_an_upload_a_backfile_import_refused_at_a_held_path_is_found_from_another_data_directory` | 9.1 | the same test | 6.8 |
| `test_the_two_steps_copy_a_week_to_prod_and_name_nobody` | 8.5 | `test_a_run_killed_after_its_nth_bucket_write_leaves_the_bucket_readable_by_the_next[2]` | 6.6 |
| `test_a_bucket_mode_removal_keeps_the_parse_owed_in_the_bucket_and_the_next_run_makes_it[another-source-of-the-owed-week]` | 8.4 | `test_a_run_sent_sigterm_at_a_stage_records_a_failure_releases_the_lock_and_the_next_finishes[publish]` | 5.9 |
| `test_a_bucket_mode_run_killed_after_its_publish_owes_the_parse_in_the_bucket_and_the_next_run_parses_it` | 8.0 | `test_a_run_killed_at_the_start_of_each_stage_leaves_the_bucket_readable_by_the_next[import]` | 5.8 |

In the first pair the slowest five took 14.7 to 18.8 s before and 3.9 to 4.1 s after.

**Where the time goes now**, over the whole folder (361 tests, 415 s of CPU measured inside the tests):
botocore building and sending 100,000 requests 21%, moto answering them 13%, moto reloading its URL
module 8%, garbage collection 8%, YAML 4%, building clients 4%, opening sessions 3%, reading service
models 1%, version listings 0.6%, and the commands' own work 37%.

## What it should save in CI (an estimate)

The PM's review of 2026-12-23 put this folder at 1,442 of the suite's 6,758 worker-seconds. CPU time fell
by 52% on the Mac, and user time alone, which leaves out macOS's slow directory reads, by 45%. The same
share there would be **about 650 to 750 worker-seconds, a tenth of the suite**: 20 to 23 s off each of eight
parts of four workers, if the folder's files are spread evenly. It is not measured on a runner.

**The recorded durations need no refresh by hand.** Dev's push run records them again after the merge
(`ci.yml`'s `test-durations` job). Until then, this pull request and the merge's own push run are dealt by
the old, heavier figures, so the parts holding these files will finish early. Nothing fails from that.

## Every test whose set-up changed

No test in the folder was edited, skipped, deselected or merged. All of them take the `world` fixture,
and that is the one set-up that changed, in two ways:

* **Its sessions share one loader.** A loader holds only the JSON files botocore and boto3 ship:
  operations, endpoints and retry rules. botocore already shares one between all the clients of a session.
  The commands still open the same sessions and clients and send the same requests to the same moto
  bucket, so each test asserts the same things about the same run.
* **Its body is now a context manager, `a_world`**, which the fixture opens in the test's own folder as
  before. That lets one test open two worlds in a row, whichever worker or order xdist picks.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `bucket-mode-tests-reuse-botocore-sessions` (Bucket-mode CPU) | Done | One loader per test process. "Page less" was not built: the measurement shows nothing to gain (Deviations). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the folder's wall time under `-n auto` falls, measured before and after on the same machine, with the same tests passing | PASS | 117.5 → 51.0 s and 101.5 → 51.7 s, 359 passed in each, identical test ids: `.venv/bin/python scripts/hard_stop.py 400 <lock and timing wrapper> .venv/bin/python -m pytest packages/debate_cli/tests/bucket_mode --ignore=<the new file> -n auto -q`. "Before" is the start commit's `conftest.py`. |
| Node criterion: `uv run pytest packages/debate_cli/tests/bucket_mode` | PASS | On the final code, under `hard_stop.py 400`: `361 passed in 79.12s`, exit 0. |
| A profile or a hook set in one test's world is not found in the next | PASS | `test_a_worlds_profile_endpoint_credentials_and_hooks_are_not_found_in_the_next`; the planted breaks are below. |
| Affected set before the report | PASS | `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` → `68 of 992 test files (6.9%) chosen`, `2270 passed in 128.68s`, no slow test selected, exit 0. A docstring in `bucket_mode/conftest.py` was added while it ran; that folder is not in the run, and the final folder run above came after it. |
| Whole-repo checks | PASS | `ruff format --check .` → `2884 files already formatted`; `ruff check .` → `All checks passed!`; `pyright packages/debate_cli` → `0 errors`; `lint-imports` → `24 kept, 0 broken`; `uv run scripts/validate_specs.py` → `OK: 903 files, 43 epics, 836 tasks, 24 releases`. |

**Left to the pull request's CI:** `tests/smoke`, which `--run` always leaves. `bucket_mode`, which it
leaves too, was run whole here.

### The guards, shown failing

The read-once test was red before the helper existed: the second world read 52 model files again. Then,
one break at a time in `one_botocore_loader.py`, each restored from the commit:

| Planted break | Result |
|---|---|
| boto3 sessions shared by profile | Isolation test fails: the first world's hook is called in the second. With that assertion taken out it fails on the endpoint, then on the access key, then on the profile only the first world has. |
| Clients shared by service and profile | Isolation test fails: the first world's hook is called 119 times. |
| Sessions may add to the shared loader's search path | Read-once test fails: four more folders in the second world. |
| Nothing shared | Read-once test fails: 52 files read again. |

The region assertion never failed by itself: `AWS_DEFAULT_REGION` outranks a profile's region in every
world, so it is a check of the second world's set-up and not of a leak.

## Files changed

* `packages/debate_cli/tests/one_botocore_loader.py` (new): the shared loader and the block that hands it
  to every session opened inside.
* `packages/debate_cli/tests/bucket_mode/conftest.py`: the world opens inside that block; its body is the
  context manager `a_world`; a new `open_world` fixture hands that to a test.
* `packages/debate_cli/tests/bucket_mode/test_worlds_share_only_botocores_service_models.py` (new).
* The task spec's Goal phase, and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 2 | 0 | 2.6 s under `-n auto` (1.4 s for the file run alone) |

## Deviations from the spec

* **"Page less" was not done.** The spec asks for fewer pages or objects where a test doesn't need them.
  Version listings are 0.6% of the folder's CPU time, so thinning a test's bucket would have changed what
  tests hold for no measurable gain.
* **The whole folder ran seven times**, not once. The first run and the one that split the CPU time by cause
  met very different loads (25 and 7), so two alternating pairs replaced them as the comparison. The last
  run is the node's command.

## Decisions and assumptions

* **One loader, not one session.** `test_container_factories.py` already shares a loader by replacing
  `botocore.session.create_loader`, a module attribute. The new helper uses the documented hook instead,
  and it also stops boto3 adding its data folder to the shared search path with every session. That test
  is left as it is.
* **`AWS_DATA_PATH` is not read by the shared loader.** The world removes every `AWS_*` variable first, and
  no CLI test sets it.
* **Garbage collection settings were left alone.** They would act on every test in the process, and most
  of that cost went with the repeated reads.

## Question for the PM

**May the bucket-mode world stop moto reloading its S3 URL module?** For each request moto's S3 backend
runs `importlib.reload` on `moto.s3.urls` twice, in case an environment variable
(`MOTO_S3_CUSTOM_ENDPOINTS`) has changed. That is 197,000 reloads and 34 of the folder's 415 s of CPU.
moto has no setting for it: the reload is in the private property `S3Backend._url_module`.

* **(a) Leave it. Recommended.** The folder already runs in about 50 s here, and a private patch can break
  silently at a moto upgrade.
* (b) Replace the property inside the world with one that returns the module without reloading it. It
  would save up to 8% of the folder's CPU, about 3 s of wall time here.

## Operator follow-ups

None.

## Follow-up work

* **A real command pays the same cost, a little.** Five S3 clients built one after another take 395 to
  477 ms of CPU with a loader each and 108 to 172 ms with one between them (three runs each, a fresh process
  each time): about 0.3 s a command. The change belongs in
  `packages/debate_core/src/debate_core/integrations/s3/client.py`, outside this task's packages, so no
  product code was changed.
* **Other moto tests open sessions the same way** and could take `sessions_share_one_loader`: fifteen CLI test
  files outside this folder, and four in `tests/smoke`, `test_caselist_remove_smoke.py` among them
  (`v1-e41-t23` is about that file). Their saving is not measured.
* **Working agreement 10's note on this folder is out of date.** It says 120 to 312 seconds and a
  400-second bound. It took 50 to 80 s here. One run at a much higher load could still pass 115 s, so the
  note should be reworded and not dropped.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. ac1 holds.

* **What I read:** the whole change. Only the reading of botocore's shipped files is shared. Sessions, clients, credentials, profiles, endpoints and hooks stay each world's own. No test's objects, listings or assertions changed, and no product code did.
* **What I measured:** on a Linux machine with four workers, once each way. Joined with dev at 7974c4e, all 361 tests passed in 186 seconds of wall time and 616 of CPU. Dev at f7016e6 without the change took 292 and 1,033 for its 359. That is 36% less wall time and 40% less CPU, a smaller gain than on the Mac but a clear one, so the saving in CI may come out below the report's estimate.
* **Faults planted:** three, and all were caught: sessions that change the shared search path, nothing shared, and one session shared by profile.
* **"Page less" was rightly left out:** version listings cost too little to matter. The rest of the suite is left to the pull request's CI, which must be green before the merge.

**Answer.** (a): leave moto's reload alone. Three seconds are not worth a patch of a private name.

**Follow-ups.** The loader for real commands, and for the other moto tests, may be filed as one P3 task. Working agreement 10's note on this folder is reworded in a PM batch.
