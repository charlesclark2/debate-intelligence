# Session report: v1-e40-t27-store-sync-leaves-the-run-state-alone

| | |
|---|---|
| Task | `v1-e40-t27-store-sync-leaves-the-run-state-alone` — store sync never moves reports/sync/, so a push of pulled copies cannot overwrite the run's lock or state files |
| Spec | [`plan_specs/v1/e40-cloud-caselist-run/t27-store-sync-leaves-the-run-state-alone.yaml`](../../plan_specs/v1/e40-cloud-caselist-run/t27-store-sync-leaves-the-run-state-alone.yaml) |
| Epic / release | `v1-e40-cloud-caselist-run` / `v1.8` |
| Branch | `task/v1-e40-t27-store-sync-leaves-the-run-state-alone` |
| Session status | COMPLETE |

## Summary

`store sync` now plans every key under `reports/sync/` as `skipped`, with a new skip kind,
`run_lock_and_state`. That covers the run lock, the state files under `reports/sync/state/` (the
backfile ledger among them) and the landscape state under `reports/sync/landscape/`. It holds for
pull and push, in bucket and local mode, and on either side. A key that is only at the destination is
skipped too, never `would_delete`, the same as `manifests/_run-state/` and `parsed/`. The table gets
a `RUN LOCK AND STATE: <n> object(s) under reports/sync/ …` line, which gives the count only, never a
key name. A push after a pull now leaves the bucket's lock and state files with the same bytes, entity
tags and version counts, tested against moto. A new test reads `main.tf` as text and holds the
Terraform literal `run_lock_key` equal to `RUN_LOCK_KEY`. It also checks that the deny's resource
still names that literal.

The red run showed the bug end to end in bucket mode. The pulled lock copy overwrote the lease the
push itself held, so the push ended with "this runner's lease was taken over". moto has no bucket
policy; on AWS the deny from `v1-e40-t07` refuses that write instead.

The affected set chose 405 of 834 test files (9,888 tests). It was stopped at its 600-second limit at
72%, with no failure before the stop, so the rest is left to the pull request's `ci`. The files
closest to the change were then run by name, and all pass (below). The PM should look first at
Deviations: two documents outside `constraints.packages` were edited, and four existing test example
keys were moved.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `store-sync-leaves-the-run-state-alone` (Run state left alone) | Done | Red tests committed first (`017a61e`), then the code (`0ba067d`), then the docs (`5b221ce`) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a bucket-mode and a local-mode `store sync`, pull and push, plan and move nothing under `reports/sync/` | PASS | Core (moto): `test_evidence_sync_leaves_the_run_state_alone.py` covers pull and push, destination-only keys either way, prefixes `reports/sync/`, `reports/sync/state/`, `reports/sync`, `reports/` and none, and every key from the code's own constants (`RUN_LOCK_KEY`, each `state_key`, `BACKFILE_LEDGER_KEY`, `SEEDED_MARKER_KEY`, a landscape key). CLI local mode: `commands/test_store.py::TestTheRunLockAndStateAreNotSynced`. CLI bucket mode and local mode on a seeded bucket: `bucket_mode/test_store_sync_leaves_the_run_state_alone.py`. Green: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <those four files and the main.tf test> -n 4` → `110 passed in 18.97s` |
| ac1: a push after a pull that copied it leaves the bucket's lock and state files as they were | PASS | Core, moto, versioned bucket: `test_a_push_after_a_pull_leaves_the_buckets_lock_and_state_files_exactly_as_they_were` and `test_a_push_of_the_copies_an_older_builds_pull_left_leaves_the_bucket_as_it_was` compare each key's bytes, entity tag and version count before and after. Red: 3 versions and a new entity tag where 2 and the old tag were expected. CLI bucket mode (seed, `store sync --pull --apply --prefix reports/`, a cloud run a week later, `store sync --apply --prefix reports/`): every state and landscape file keeps its entity tag; the only lock versions the push adds are its own take (`store sync --push`) and release; the lock ends `free`. Red: exit 1, "this runner's lease was taken over" |
| ac1: the dry run says what it left out | PASS | `RUN LOCK AND STATE: <n> object(s) under reports/sync/ left as they are on both sides. store sync never moves the weekly run's lock or its state: the run and its seed write them.` Pinned word for word, push and pull, in local mode (`test_a_dry_run_says_what_it_left_out_by_count_on_a_line_of_its_own`, which also checks that no state file's name is printed) and bucket mode. `--json`: `skipped_reasons.run_lock_and_state = {count, key_prefixes: ["reports/sync"]}` |
| ac1: `RUN_LOCK_KEY` and the Terraform literal are held equal by test | PASS | `packages/debate_core/tests/application/caselist/test_run_lock_key_is_the_bucket_policys.py`, 2 passed. Three planted breaks, each restored from HEAD, each failing for its own reason: the constant renamed → `main.tf sets run_lock_key to ['reports/sync/run-lock.json']; debate_core writes the lock at 'reports/sync/run-lock-v2.json'`; the Terraform literal renamed → the same message the other way round; the deny's `Resource` pointed at another key → `assert ['${aws_s3_bu...ld-lock.json'] == ['${aws_s3_bu...un_lock_key}']` |
| ac1: tests shown failing first | PASS | Against the code before the change, red commit `017a61e`. Core: `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <core file> <main.tf test> -n 4 --tb=line` → `38 failed, 2 passed in 5.18s` (the 2 are the main.tf tests, which held already and are shown failing by the planted breaks above). CLI: `… commands/test_store.py bucket_mode/test_store_sync_leaves_the_run_state_alone.py -n 4` → `8 failed, 62 passed in 18.32s`: every new test failed except the "no line when nothing is skipped" negative, and the 62 existing tests passed, including those with moved keys |
| Node criterion "Run state left alone tests pass": `uv run pytest packages/debate_core/tests -k evidence_sync` | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests -k evidence_sync -q` → `103 passed in 72.43s` |

**Mutants** (four, each committed code edited and restored with `git checkout HEAD --`, run against
the core file and the CLI class, 44 tests; no Hypothesis in these tests):

| Mutant | Result |
|---|---|
| `RUN_LOCK_AND_STATE_PREFIX` without its slash (`reports/sync`), which also skips `reports/sync-runs/` | caught: 8 failed, 36 passed (all of `test_no_filter_moves_anything_…_every_neighbour_still_moves`) |
| The planner's check removed | caught: 43 failed, 1 passed |
| The destination-only check removed (it would plan `would_delete`) | caught: 6 failed, 38 passed |
| The CLI line removed | caught: 3 failed, 41 passed |

**Checks before the report**

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `405 of 834 test files (48.6%) chosen in 47.4 s from 12 changed files`, 9,888 tests on 11 workers. **Stopped at its 600-second limit** at 72%. No failure and no error before the stop. The load average was 31.8 when it started, from other sessions on the machine. The `PluggyTeardownRaisedWarning … cannot send` lines are the workers being killed. The rest is left to the pull request's `ci`. This was not a shared-test-ground case. |
| The files closest to the change, by name, after the stopped run: `test_evidence_sync.py`, `test_evidence_sync_skip_reasons.py`, `test_evidence_sync_leaves_the_run_state_alone.py`, `test_store_sync_skips_parsed.py`, `test_caselist_sync_run_state.py`, `test_run_lock_key_is_the_bucket_policys.py`, `debate_cli/tests/commands/test_store.py`, `tests/smoke/test_store_cli.py` | `214 passed in 34.58s` |
| `bucket_mode/test_bucket_mode_lock.py` (every bucket writer, `store sync --push` among them, takes the lock) and the new bucket-mode file | `56 passed in 96.07s` |
| `tests/smoke/test_caselist_remove_smoke.py -k "sync or withh"` (pins `skipped_reasons.withheld_manifest`) | `1 passed in 24.59s` |
| `uv run ruff format` / `uv run ruff check` on `packages/debate_core packages/debate_cli` | `1206 files left unchanged` / `All checks passed!` |
| `uv run pyright` (whole project, as CI) | `0 errors, 0 warnings, 0 informations` |
| `uv run lint-imports` | `Contracts: 22 kept, 0 broken.` |
| `scripts/check_thin_handlers.py` | `OK: 78 CLI command and API route handlers within 25 statements` |
| `scripts/check_command_blocks.py`, `scripts/check_links.py` | `OK: no # comments in 766 shell code blocks …`, `OK: 4185 relative links and anchors in 750 Markdown files` |
| `uv run scripts/validate_specs.py` | `OK: 716 files, 41 epics, 653 tasks, 22 releases` |

The intermittent moto hang in `packages/debate_cli/tests/bucket_mode` filed as `v1-e40-t51` did not
happen in any run of this session. The stopped affected-set run was stopped by its time limit; nothing
in its output shows a hung test.

## Files changed

* `packages/debate_core/src/debate_core/application/evidence_sync.py`: `RUN_LOCK_AND_STATE_PREFIX`
  (`reports/sync/`), `SkipKind.RUN_LOCK_AND_STATE`, the check in the planner and in the
  destination-only path, and the module docstring ("Five things a sync never moves").
* `packages/debate_cli/src/debate_cli/commands/store.py`: the `RUN LOCK AND STATE` line under the
  table.
* `packages/debate_core/tests/application/test_evidence_sync_leaves_the_run_state_alone.py` (new, moto)
  and `packages/debate_core/tests/application/caselist/test_run_lock_key_is_the_bucket_policys.py`
  (new, reads `main.tf` as text).
* `packages/debate_cli/tests/commands/test_store.py`: a new class for local mode, and three example
  keys moved (see Deviations). `packages/debate_cli/tests/bucket_mode/test_store_sync_leaves_the_run_state_alone.py`
  (new): bucket mode, and local mode on a seeded bucket.
* `packages/debate_core/tests/application/test_evidence_sync.py`: one example key moved.
* `docs/runbooks/run-lock-conditional-writes.md`: a paragraph on what the deny does not cover (the
  state files), what now keeps a laptop's copies out, and the test that ties the key.
* `docs/guides/evidence-store-cli.md`, `docs/architecture/evidence-store-layout.md`: see Deviations.

## Deviations from the spec

1. **Two documents outside `constraints.packages` (which names `docs/runbooks` only) were edited.**
   Without the edit both would describe the old behaviour.
   * `docs/guides/evidence-store-cli.md` is the operator's guide to `store sync`. It lists every skip
     kind and every line under the table. The edit adds `run_lock_and_state` and the new line. It
     also adds the `run_state` kind, which `v1-e40-t04` left out of the guide.
   * `docs/architecture/evidence-store-layout.md` had one sentence saying what `store sync` skips; it
     now names `reports/sync/`.

   Revert either if the PM would rather they went in another task.
2. **Four existing test example keys moved off `reports/sync/`.** `test_evidence_sync.py`'s
   `REPORT_KEY` (`reports/sync/2026-09-15T06-00Z.json`) and three keys in
   `debate_cli/tests/commands/test_store.py` (`reports/sync/old.json` and `reports/sync/run.json`,
   in a `would_delete` count, a prefix filter and a `key_prefixes` pin) used `reports/sync/` as an
   ordinary report. This task makes it the run's state, so they now use `reports/hsld26/…` and the
   pinned prefix reads `reports/hsld`. The tests assert what they did before. They were changed in
   the red commit and passed there, before the code changed. The `store ls` test's
   `reports/sync/run.json` was left alone, because `ls` is unchanged.

## Decisions and assumptions

* **A new skip kind, not a wider `run_state`.** `run_state` is the bundle under
  `manifests/_run-state/`, which has its own rules and its own writers. A separate kind keeps the two
  apart in `--json`, and gives the line under the table its own count, as the ruling asks.
  `skipped_reasons` holds only the kinds a run has, so a reader that does not know the new kind sees
  it only when it occurs. No top-level `--json` key was added.
* **The whole prefix, with its slash.** That includes `reports/sync/landscape/` and the backfile
  ledger in `reports/sync/state/`, as the ruling says ("nothing under reports/sync/"). The slash
  keeps the run records under `reports/sync-runs/` and `reports/sync-run-details/` moving. The
  slash mutant shows that a test holds this.
* **The line appears on an apply too**, the same as the `PARSED STORE` line. It gives the count, the
  prefix and who writes it, and no key or file name.
* **A copy an older pull left in `<data_dir>/objects/reports/sync/` stays where it is, with no note.**
  The ruling asked for none. Nothing reads such a copy, and the push now skips it. The guide and the
  runbook say this.
* **moto has no bucket policy.** In the red run the stale lock copy took over the push's own lease.
  On AWS the deny would refuse that write instead. The tests say this in their docstrings.

## Operator follow-ups

None.

## Follow-up work

* `store get reports/sync/run-lock.json` with no `--output` still downloads into the local store at
  `objects/reports/sync/`, because `get` and `ls` are unchanged. With this task the copy goes nowhere,
  since the push skips it. Should `get` refuse that prefix into the store, or point to `--output`?
  That is the PM's call (E40).
* The illustrative key `reports/sync/2026-09-15T06-00Z.json`, described as "one scheduled sync run",
  is still in the docstrings of `debate_core/application/ports/evidence_store.py` and
  `debate_core/integrations/local/fs_object_store.py`. It is also the `EvidenceObjectStore` contract
  suite's `REPORT_KEY` (`debate_core/testing/contracts`). Run records live under `reports/sync-runs/`,
  and `reports/sync/` is now the run's state. That suite does not involve the sync, so it was left
  alone. It could move to a `reports/sync-runs/` key in any later E40 or E41 task.
* Optionally, a dry-run note for a stale `objects/reports/sync/` copy, as `STALE PARSED COPY` does
  for `parsed/`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-14

**Notes:**

Accepted. Commit this verdict, `scripts/task sync` (dev moved by the PM's batch 2026-12-14b, which
touches only specs and session reports), then plain `scripts/task pr`.

1. **Built as specified and as ruled.** Nothing under `reports/sync/` is planned or moved, pull or
   push, in either mode, on either side, and a destination-only key is skipped rather than deleted.
   The dry run gives a count-only line. A push after a pull leaves the lock and state files' bytes,
   entity tags and version counts unchanged on a versioned moto bucket. The red run showing the push's
   own lease taken over by a stale copy is the clearest proof of the bug. The main.tf test reads the
   Terraform as text and also pins the deny's resource, with three planted breaks. Four mutants,
   including the trailing slash that keeps `reports/sync-runs/` moving, are each caught.
2. **A new skip kind, `run_lock_and_state`: accepted.** It keeps it apart from `manifests/_run-state/`
   in `--json` and in the counts.
3. **Deviation 1, the guide and the layout doc: accepted.** Both would otherwise describe the old
   behaviour. The guide's added `run_state` kind fixes an older omission.
4. **Deviation 2, four example keys moved off `reports/sync/`: accepted.** They used the prefix as an
   ordinary report, which it no longer is. They were moved in the red commit and passed there, so the
   tests assert what they did before.
5. **The affected set** stopped at the 600-second bound at 72% with no failure, under a load average of
   about 32 from other sessions (agreement 10's second case). The nearest files, the bucket-mode lock
   tests and the remove smoke pin passed by name. The moto hang (v1-e40-t51) did not occur. Left to CI.
6. **Follow-ups the PM files (E40, p3):** `store get` of a `reports/sync/` key with no `--output`
   refuses or points to `--output`; the illustrative `reports/sync/…` key in the object-store port, the
   fs store and the contract suite moves to `reports/sync-runs/`. The optional stale-copy dry-run note
   is left out.
