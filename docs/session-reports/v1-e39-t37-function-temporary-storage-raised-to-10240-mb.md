# Session report: v1-e39-t37-function-temporary-storage-raised-to-10240-mb

| | |
|---|---|
| Task | `v1-e39-t37-function-temporary-storage-raised-to-10240-mb` — The tub function has 10,240 MB of temporary storage, so a weekly swap fits with a season index held |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t37-function-temporary-storage-raised-to-10240-mb.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t37-function-temporary-storage-raised-to-10240-mb.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t37-function-temporary-storage-raised-to-10240-mb` |
| Session status | PARTIAL: built, with ac3 and ac4 left to the operator |

## Summary

The module now gives the tub function 10,240 MB of ephemeral storage instead of 4,096, with its Terraform
test changed first and shown failing. ADR-0019 (a) 1, (c) 6 and (g) have dated amendments: with
`hspolicy25`'s index held, a weekly swap used to fill the storage at 1.71 GB of current index and now
does at 4.93 GB. The added cost is about $0.002 a month. The evidence-search runbook has dev's plan,
apply, read-back and search, and says when prod's apply goes.

**The phase stays InProgress:** ac3 (dev's apply, before 2027-01-20) and ac4 (prod, at the next promotion)
are the operator's, so this is a `--partial` pull request. **One thing for the PM:** two docstrings in
`search_index_refresh.py` still say 4,096 MB, because the brief limits that file to the warning's sentence.
`v1-e39-t35`, **not merged on 2026-12-21**, already rewrites both on its branch.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `function-temporary-storage-raised` | Done | `bash scripts/terraform_checks.sh` → exit 0, `All Terraform checks passed.` |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the module's test asserts 10,240 MB, the rest unchanged, red first; the checks pass | PASS | **Red**, the test changed and `main.tf` not: `scripts/terraform_checks.sh` → exit 1, `1 check(s) failed`, only `function_has_the_settings_adr_0019_gives_it` ("... 10,240 MB of /tmp, 30 s, reserved concurrency 10."), `21 passed, 1 failed`. **Green**, after `main.tf`: exit 0, `All Terraform checks passed.` The same assertion still holds 2,048 MB, 30 s and concurrency 10 |
| ac2: the named places state 10,240 MB, with the held season and the size that fills it | PASS | ADR-0019 (a) 1 and (c) 6, the module's README, `docs/data/search-index.md`, `docs/runbooks/caselist-scheduled-sync.md` and the warning's sentence. The sentence's test was red first (2 failed, 3 passed), then green (5 passed) |
| ac2: no line outside a dated history note gives 4,096 MB as the live figure | **FAIL on two docstrings**, by the brief | `search_index_refresh.py:74` (the module's docstring, inside its note on the 2026-10-22 ruling) and `:157` (`SQLITE_BYTES_WARNING`'s, citing `v1-e39-t14`). Closed when `v1-e39-t35` merges. See Deviations |
| ac3: dev's plan read by the PM, the apply, the read-back and a search | NOT RUN | Operator, before 2027-01-20 |
| ac4: prod's plan at the next promotion and its read-back | NOT RUN | Operator, at the next promotion |
| Node: Terraform checks pass | PASS | As ac1 |

### The storage working

10,240 MB is 10,737,418,240 bytes; 4,096 MB is 4,294,967,296. `hspolicy25`'s index is 878,616,576 bytes, the
largest of the four seasons `v1-e39-t18` measured, all of which dev offers.

| Swap | Peak bytes | Of 4,096 MB | Of 10,240 MB |
|---|---|---|---|
| 2026-12-17's index (1,349,345,280), no season held | 2,698,690,560 | 62.8% | 25.1% |
| The same, with `hspolicy25` held | 3,577,307,136 | 83.3% | 33.3% |

| Current index at which a same-size swap fills it | 4,096 MB | 10,240 MB |
|---|---|---|
| No season held | 2,147,483,648 | 5,368,709,120 |
| `hspolicy25` held | 1,708,175,360 | **4,929,400,832** |

At 64 MB a week from 2026-12-17, the last figure is about 55 weeks away. That is a straight line from two
months' growth in one format, not a forecast.

### The added cost

From the [Lambda pricing page](https://aws.amazon.com/lambda/pricing/), read 2026-12-21: $0.0000000309 for
every GB-second above the 512 MB included, 1 GB being 1,024 MB. The added storage is (10,240 − 4,096) ÷
1,024 = 6 GB. At ADR-0019 (g)'s 12,000 billed seconds a month: 12,000 × 6 × $0.0000000309 = **$0.0022 a
month**. If all 10 environments ran for a whole 30-day month: 2,592,000 × 10 × 6 × $0.0000000309 = $4.81 for
one function.

The price is the one in the page's worked example, which is for an x86 function. The page's x86 and Arm
price tables did not load in the text read, so the Arm price is not confirmed, and this function is arm64.
The ADR's table already used the same figure.

### Checks before the report

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at the 600-second limit**, exit 124 (`hard_stop: stopped the run at its 600-second limit`), while other work held the machine at a load of 23 to 31. It chose 374 of 880 test files, 9,241 tests; 8753 had passed and none had failed (94%), and the slow tests had not started |
| What that run left, the fast tests: the last 41 files of the selection, more than twice the tests left, and one more file (`hard_stop.py 570 pytest -n auto --dist worksteal ...`) | **1,559 passed** in 178 s. A first try beside the slow tests stopped at its 540-second limit with 1,551 passed and none failed; the rerun by name shows slow smoke tests (up to 30 s each), nothing hung |
| What it left, the slow tests: `scripts/ci_slow_tests.py` over all 374 files | **42 passed** in 43 s; the three that need LibreOffice or the Lambda base image are validate-dev's |
| So every part of the affected set was reached, but in pieces | The first run did not log test names, so only the pull request's `ci` shows it whole |
| `scripts/terraform_checks.sh` | `All Terraform checks passed.` |
| `ruff format --check .`, `ruff check .` | Clean |
| `pyright` (the whole project) | 0 errors |
| `lint-imports`; `scripts/check_thin_handlers.py` | 23 contracts kept, 0 broken; passed |
| `scripts/validate_specs.py` | OK: 768 files |
| `scripts/check_command_blocks.py`, `scripts/check_links.py`, `scripts/docs_index.py --check-descriptions` | Passed |
| The runbook's four blocks, in zsh, with stub `terraform` and `aws` commands | The plan block stops on a checkout without this task, a missing `owner.auto.tfvars` and a leftover `DEBATE_*`. Its last line names only `ephemeral_storage` for the right plan, and names a planted delete, create and timeout change. The apply block refuses on a Wednesday and runs on a Tuesday. No real plan was run |

`origin/dev` moved while they ran, by #1077 alone: eight plan specs and one session report, none of them
this task's. The branch was not synced for it. If it is synced before the pull request, agreement 10 asks
for the affected set again.

## Files changed

* **`infrastructure/modules/evidence_search`**: the setting, its test and the README's row.
* **`debate_core.application`**: the warning's sentence in `search_index_refresh.py`; `season_indexes.py`'s
  docstring, which gave 4,096 MB as the live figure and is not named in the spec.
* **`packages/debate_core/tests`**: the warning's test asks for "10,240 MB of ephemeral storage".
* **`docs/adr`**: three dated amendments to ADR-0019. Earlier amendments and (c) 7 are as written.
* **`docs/data`**: the storage section's table has a season column and shares of 10,240 MB.
* **`docs/runbooks`**: the new section, a line in Backfile seasons and two rows in What to record; the
  scheduled-sync runbook's figure.

## Deviations from the spec

1. **Two docstrings still say 4,096 MB**, so ac2's last clause is not met on this branch alone. The brief
   says to change only the storage figure in the warning's sentence in `search_index_refresh.py`. Both
   docstrings also give the 79% that belongs to `SQLITE_BYTES_WARNING`, which is `v1-e39-t35`'s. That
   branch (at `03c39ff`) rewrites both to 10,240 MB. My recommendation: leave them to it. If this task
   should close ac2 by itself, the PM can ask for the two figures here, at the cost of a merge conflict.

## Decisions and assumptions

* **ADR-0019 (g) has an amendment too.** Its cost table's "3.5 GB above the included 512 MB" is the old
  storage figure, and the spec asks for the added cost to be stated. The table is as written.
* **The storage table's old rows.** Its two 2026-10-22 projections (next week at 11.6%, and the 2.03 GB
  file that filled 4,096 MB) and the 1 GB allowance row gave way to the held-season rows. They remain in
  `v1-e39-t14`'s report.
* **The scheduled-sync runbook's 79%** became 40%: two copies of 1,700,000,000 bytes and `hspolicy25`'s index
  are 4,278,616,576 of 10,737,418,240. `v1-e39-t35` moves that line with its constant.
* **The apply block refuses on a Wednesday**, America/Chicago time, instead of only saying so.
* **4,096 MB outside `constraints.packages`:** no live figure was found. What remains is in finished tasks'
  specs (`v1-e39-t13`, `v1-e39-t14`), this task's own, `epic.yaml`'s line for it, and session reports.
* **With `v1-e39-t35`:** both branches edit the warning's sentence and one line of its test, so whichever
  syncs second has a small conflict there: take `v1-e39-t35`'s wording. Its new docstring says "against
  today's 4,096 MB", which stops being true once dev's apply is done.

## Operator follow-ups

All the blocks are in
[the evidence-search runbook](../runbooks/evidence-search.md#raising-the-functions-temporary-storage-to-10240-mb-v1-e39-t37),
to run after this branch has merged into `dev`, one at a time.

1. **Dev's plan** (about 1 minute). Success: `Plan: 0 to add, 1 to change, 0 to destroy.` and a last line of
   `module.evidence_search.aws_lambda_function.pilot update: ephemeral_storage`. Send the whole output to
   the PM and wait.
2. **Dev's apply** (about 1 minute), after the PM has read the plan, not on a Wednesday, before 2027-01-20.
   Success: `0 added, 1 changed, 0 destroyed`.
3. **The read-back and the searches** (a few minutes). Success: `10240 2048 30 Successful`, then `10`; results
   from a search with no season and from one with `hspolicy25`; both indexes' load lines in the app log. This
   closes ac3.
4. **Prod's apply**, with the next promotion's prod plan and before prod is given an earlier season, then the
   same read-back with `debate-prod-tub`. This closes ac4.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-21

**Notes:** Accepted for a partial merge. ac1 PASS, red first. ac2 PASS but for two docstrings in search_index_refresh.py, left on purpose: the brief limited that file to the warning's sentence, and v1-e39-t35 rewrites both, so ac2 closes when t35 merges. ac3 (dev's apply, before 2027-01-20) and ac4 (prod, at the next promotion) are the operator's, so the Goal stays InProgress. The PM recomputed the storage working and the added cost; they match. The Arm price is unconfirmed, and at about $0.002 a month it changes nothing. ADR-0019 (g)'s amendment and season_indexes.py's docstring are accepted. The affected set stopped at 600 seconds on a loaded machine and was finished in pieces with no failure; the PR's ci is the whole run and must be green before the merge. origin/dev has moved by #1077 and #1078, which hold plan specs and one session report only. So after the sync, by PM ruling, the session runs the spec checks, the docs checks, the Terraform checks and the warning's test, not the whole affected set again. v1-e39-t35's format 5 deploy waits for ac3's apply, and its docstring must not call 4,096 MB today's figure once that apply is done.

## Operator records (recorded by the PM, 2026-12-22)

Added by the PM. Nothing above is changed, and this section is not a review.

Dev's plan, apply and read-back, about 01:25 CT on 2026-12-22.

| Step | Result | Record |
|---|---|---|
| Dev's plan | read by the PM before the apply | 0 to add, 1 to change, 0 to destroy; `ephemeral_storage` on the pilot function the only change |
| Dev's apply | done | 0 added, 1 changed, 0 destroyed |
| The read-back | done | `10240 2048 30 Successful`, then `10` |
| The searches | loads seen, results not stated | Index `ff205f4a3c8344b2` loaded in 10.05 s (1,349,345,280 bytes) and `hspolicy25`'s `823a47c2588567f0` in 6.56 s (878,616,576 bytes) |

Each load line's directory held that index alone, so the two were in separate environments. The log
does not show one environment holding both, which ac3 does not ask for.

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac3: dev's plan, apply, read-back and a search | not run | PARTLY MET | The plan, the apply and 10,240 MB are recorded. A load follows a request, but the operator did not say what the pages showed, so *a search returns results* waits for one line from the operator |
| ac4: prod's plan and read-back | not run | not run | With the next promotion |

The Goal stays `InProgress`: ac3's last clause, ac2's two docstrings that `v1-e39-t35` rewrites, and
ac4.

## Operator records, continued (recorded by the PM, 2026-12-22)

Added by the PM. Nothing above is changed, and this section is not a review.

The operator confirmed that after the apply both searches on the dev tub showed results: one with no
season picked, and one with last season's Policy (`hspolicy25`). `v1-e39-t35` has merged (#1081).

| Criterion | Was | Now | Record |
|---|---|---|---|
| ac2: 10,240 MB stated as the live figure | two docstrings left to `v1-e39-t35` | PASS | `search_index_refresh.py` on `dev` at `5e88f506` states 10,240 MB in both; its one 4,096 MB is "before" the apply, which is history |
| ac3: dev's plan, apply, read-back and a search | PARTLY MET | PASS | The section above, and the operator's confirmation of both searches |
| ac4: prod's plan and read-back | not run | not run | With the next promotion |

The Goal stays `InProgress` for ac4 alone.

## Operator records, prod (recorded by the PM, 2026-12-25)

Added by the PM. Nothing above is changed, and this section is not a review.

Prod's apply went with `v1-e42-t08`'s first prod plan, from `main` at `f325570` after the promotion. The PM checked
the saved plan: on `module.evidence_search.aws_lambda_function.pilot` it changes `ephemeral_storage` from 4,096 to
10,240 and nothing else. The apply changed that function, and it reads back `10240` and `Successful`. The read-back
did not print the memory, the timeout or the concurrency, which the plan left unchanged.

| Criterion | Was | Now |
|---|---|---|
| ac4: prod's plan and read-back | not run | PASS |

ac1 to ac3 passed before, so the Goal is Succeeded. Prod may now be given an earlier season.
