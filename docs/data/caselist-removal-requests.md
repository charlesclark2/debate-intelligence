<!-- docs-index: The register of caselist and OpenEv removal requests, one row per request id; no school, team code, filename or name -->
# Caselist removal requests

The register of takedown requests handled under the
[data-use policy](../policies/caselist-data-use.md#removal), kept by the operator as step 1 and step
10 of the [removal runbook](../runbooks/caselist-removal.md) say. One row per request id.

**No school name, team code, filename or personal name goes here**, or in the commit that changes
this file. The register is a count-and-code record: the identifying details stay in the operator's
mailbox. The machine-readable record (request id, date, reason code, environment, sha256 values and
counts) is the removal log the `remove` command writes, on the operator's machine at
`<data_dir>/suppression/removal-log.jsonl` and in each bucket at
`manifests/_suppression/removal-log.jsonl`.

Real requests are numbered from `RM-<year>-01`. Ids from `RM-<year>-90` up are kept for operator
exercises, so an exercise never takes a number a requester was given.

## Requests

| Request id | Received | Requester category | Reason code | Scope | Outcome |
|---|---|---|---|---|---|
| `RM-2026-90` | 2026-10-01 | None: an operator exercise, not a request | `POLICY` | One synthetic team, all snapshots, in the synthetic caselist `testcl26`; dev only | **Completed in dev on 2026-10-01** (v1-e30-t07 real-IAM exercise, on commit `9ede19e`); see the note below |
| `RM-2026-91` | 2026-11-07 | None: an operator exercise, not a request | `POLICY` | One synthetic file of the journey's seed (Quillfern Academy) in the synthetic caselist `testcl26`; dev only | **Completed in dev on 2026-11-07** (`v1-e39-t10`'s journey, J7, by `v1-e30-t33`'s removal from dev.380) |
| `RM-2026-92` | 2026-12-28 | None: an operator exercise, not a request | `POLICY` | One synthetic file in the synthetic caselist `testcl26`; prod only | **Completed in prod on 2026-12-28** (item 9 of the promotion list, for `v1-e39-t10`); see the note below |
| `RM-2026-93` | 2027-01-01 | None: an operator exercise, not a request | `POLICY` | One synthetic file in the synthetic caselist `testcl26`, whose card was in prod's search; prod only | **Completed in prod on 2027-01-01** (for `v1-e39-t10` ac2); see the note below |

### `RM-2026-90`: the 2026-10-01 dev exercise on synthetic data

This proved the takedown end to end under the real `EvidenceRemoval` profile, which moto cannot
test (session report `docs/session-reports/v1-e30-t07-source-removal.md`). It used only the
repository's synthetic fixtures (`tests/fixtures/caselist/build_synthetic_archives.py`). No real
disclosure was involved, and no one is waiting for a confirmation.

- **Result.** The removal log holds one `COMPLETED` entry, which is the run whose counts are
  below. Everything was synthetic; nothing was left in place except as shared.
  - **Removed:** 3 sources, everywhere.
  - **Withdrawn, not removed:** 1 source shared with another synthetic team. Only this team's copies
    were withdrawn; the file was kept for the other holder.
  - **This machine:** 16 records and 3 files deleted.
  - **Bucket:** 7 object versions deleted.
  - **Manifests:** 8 rewritten without 42 rows.
  - **Suppression list:** 5 entries appended (3 whole-file, 2 for this team's paths to the shared
    file).
- **Snapshots affected:** 2026-09-01 to 2026-09-22 (4).
- **Prod:** not run. This is an exercise; the policy's dev-then-prod order applies to real requests.
- **The next archive:** the 2026-09-29 import reported `SUPPRESSED 4`. The publish that followed
  uploaded none of it, and `caselist status` agreed.
- **An earlier attempt the same day:** it stopped before changing anything. The takedown profile's
  read of a removal log that did not exist yet was refused; that was fixed in `d26cb32`. That
  attempt deleted nothing, appended nothing, and wrote no log entry. So the dev log holds only the
  completed run's entry.
- **Permanent entries.** The dev suppression list and removal log now hold these 5 entries and that
  1 entry permanently, because both are append-only. They name only synthetic sha256 values. No
  `unsuppress` is planned: the synthetic files have no reason to come back.

### `RM-2026-92`: the 2026-12-28 prod exercise on synthetic data

This proved the takedown in prod under its real removal profile. Three made-up files were published to
prod under `testcl26`, snapshot 2026-10-27, and one was removed. No real disclosure was involved, and no
one is waiting for a confirmation.

- **Result.** `DONE in prod`, with every count equal to the dry run's.
  - **Bucket:** 6 object versions deleted. None is left under `raw/` or `parsed/`.
  - **Manifests:** 1 rewritten without 1 row.
  - **Aggregates:** 2 rewritten in place without 3 rows (1 in `index`, 2 in `occurrences`), and nothing
    rebuilt. Read back afterwards, neither names the file.
  - **Placement states:** 1 deleted, so the next parse of that directory writes a new one.
  - **Suppression list:** 1 whole-file entry appended, and 1 entry that holds the removed path.
- **The closing `caselist status`** found no version of a removed file, and no manifest or aggregate
  version older than the removal. It also ended with `CASELIST_DRIFT`, because the files were published
  from a separate folder and this machine holds no manifest of that snapshot. That is expected here.
- **Not shown by it:** the card leaving the search. `testcl26` was not put in prod's search index, so
  there was no card to look for. So the data-use policy's first gate item for the search pilot, which asks
  for that in dev and in prod, stays open for prod (`v1-e39-t10`) until `RM-2026-93`, below. Dev's journey of 2026-11-07 showed it
  there (`RM-2026-91`).
- **Permanent entries.** Prod's suppression list and removal log keep these entries, because both are
  append-only. They name only synthetic values.

### `RM-2026-93`: the 2027-01-01 prod exercise with a card in the search

This showed what `RM-2026-92` could not: a removed card leaving prod's search. An index that also held
one made-up card was put in prod for the exercise. No real disclosure was involved, and no one is
waiting for a confirmation.

- **Before.** The coach found the card by search on the live site, and copied and downloaded it.
- **Result.** `DONE in prod`: 5 object versions deleted, 1 manifest rewritten without 1 row, 2
  aggregates rewritten without 2 rows, 1 suppression entry and 1 entry that holds the path appended.
- **The card left the site.** Afterwards the coach could not copy or download it from a page that was
  already open. After a reload it was not in the search, and a search for it did not list it. By the
  coach's memory the look was a few minutes after the removal. The exact time was not written down.
- **A rebuilt index no longer holds it:** 0 rows of the removed file. The week's own index, without the
  synthetic caselist, was then put back, and the older indexes were deleted.
- **Permanent entries.** As for `RM-2026-92`, and they name only synthetic values.
