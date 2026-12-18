# Session report: v1-e05-t22-the-day-may-spend-what-the-month-has-accrued

| | |
|---|---|
| Task | `v1-e05-t22-the-day-may-spend-what-the-month-has-accrued` — A day may spend what the month has accrued, under a $10 backstop, in place of a fixed daily cap |
| Spec | [`plan_specs/v1/e05-model-router/t22-the-day-may-spend-what-the-month-has-accrued.yaml`](../../plan_specs/v1/e05-model-router/t22-the-day-may-spend-what-the-month-has-accrued.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t22-the-day-may-spend-what-the-month-has-accrued` |
| Session status | COMPLETE |

## Summary

The fixed daily caps (dev $2, prod $3) are replaced by a month-to-date allowance under a $10 daily
backstop, as the PM ruled on 2026-12-03. `BudgetGuard` now checks four limits in order: the run, the
day's backstop (`per-day`), the month (`per-month`) and the month-to-date allowance
(`month-to-date`, `budget_usd_monthly x d / N` on the America/Chicago calendar). Each check counts
the call's ceiling and the calls in flight, and a call that lands exactly on a limit is made. A
refusal names the limit that stopped the call and its figures, then the accrued allowance, the month's spend and
the backstop. `models.budget_usd_daily` keeps its name and is now the backstop, 10.0 in dev and
prod, committed and built in; `DAILY_BUDGET_BACKSTOP_USD` replaces `DEV_DAILY_BUDGET_CAP_USD`.
`usage` shows the backstop, the month, what the month had accrued by the end of the date shown,
and, for today only, what remains under each. The usage log format and the AWS budget are
unchanged. **Look first at** the reading of ruling 1 under Decisions (with no month set, `backstop_usd`
still carries the backstop), and at the affected set: it is the whole selection, and the
application test directory did not fit the 115-second bound under the machine's load. Both are left
to the pull request's `ci` check.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-day-may-spend-what-the-month-has-acc` (Month-to-date allowance) | Done | Proposal ruled by the PM; tests written by hand on the 2026 calendar and run red against a no-accrual skeleton (commit `d199e8c`), then the guard, settings, profiles, `usage`, docs, smoke and canary. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 — the proposal is ruled on by the PM before code | PASS | Proposal stopped for ruling; PM ruling of 2026-12-03 approved it with eight points, all applied (Decisions below). No code was written before it. |
| ac2 — on a hand-worked calendar (day 1, mid-month with carry-forward, last day, a 30- and a 31-day month) a call is admitted or refused exactly by the four limits, the refusal names the limit and the figures, and the $10 backstop holds against a large carried-forward balance, by tests shown failing first | PASS | **Red** (skeleton: allowance = the whole month, new error fields left `None`): `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/application/test_budget.py -n 0 -q --tb=line` → `21 failed, 61 passed`, every failure an assertion (`DID NOT RAISE BudgetExceededError` ×6, `None` where the accrued allowance, the month's spend or the backstop was expected, wrong message text, the allowance table). `usage`: `... pytest packages/debate_cli/tests/test_usage_command.py -n 0` → `7 failed, 13 passed`, all on the new `limits` values and rows. **Green**: `test_budget.py` → `98 passed`; `test_usage_command.py` → `20 passed`. Cases: day 1 of October ($3.2258 accrued; $0.22 made, $0.23 refused `month-to-date`); 17 September ($56.6667; a $3.50 call on a day already at $6 made; $2 on $55 refused `month-to-date`); 30 September and 31 October (whole $100; $0.25 onto $99.75 lands exactly and is made, more refused `per-month`; 30 October's $96.7742 refuses what the 31st admits); 28 October ($90.3226 accrued, $5 spent: $5 lands the day on $10.00 and is made, $6 refused `per-day`, and admitted with no backstop); exact landings on $50.00 (100 x 15/30) and $10.00 (31 x 10/31); calls in flight against the allowance and the backstop; the allowance read on Chicago's date on a UTC machine; a $62/$60/$93/$100 month fully accrued exactly on the last day of 28-, 29-, 30- and 31-day months. |
| Node: Month-to-date allowance tests pass (`uv run pytest packages/debate_core/tests/application/test_budget.py`) | PASS | `.venv/bin/python scripts/hard_stop.py 115 uv run pytest packages/debate_core/tests/application/test_budget.py` → `98 passed in 3.04s`. |

**Other checks run before the report**

* Changed test files together: `test_budget.py`, `test_settings_environments.py`, `test_settings.py`, `test_usage_command.py`, `test_config_command.py`, `test_version.py`, `tests/smoke/test_usage_smoke.py`, `test_cli_smoke.py`, `test_live_canary.py` → `301 passed in 16.56s` (the canary's one test is `live` and is deselected by the default markers, as in CI).
* Always-run list, model integrations and the changed CLI tests: `pytest packages/debate_core/tests/integrations/models packages/debate_cli/tests/test_usage_command.py packages/debate_cli/tests/test_version.py packages/debate_cli/tests/test_config_command.py tests/architecture tests/specs packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py packages/debate_cli/tests/test_container_factories.py -m "not slow and not live"` → first `2 failed, 1055 passed in 30.59s` (`test_config_command.py`'s dev/prod budgets, still $2/$3; fixed in `ef8c4d0`), then `31 passed` for that file.
* The smoke check that `usage --json` carries the backstop and the accrued allowance was shown failing against the previous `usage.py` (`git show 8ad0362:...usage.py`) → `1 failed, 3 passed` on the `limits` value, then restored → `4 passed`.
* **Affected set**: `uv run scripts/affected_tests.py` → `806 of 806 test files (100.0%) chosen ... from 23 changed files`. The root conftest imports `application/settings.py`, which changed. That is the whole selection, so the session did not run it; the pull request's `ci` check runs it (agreement 10).
* **The application test directory did not fit the bound.** `packages/debate_core/tests/application` (255 files) was stopped by `hard_stop.py` at 115 s twice: with the list above at 26%, and alone at 39%. The load averages were 12–24 from other work on the machine. Its budget and settings files passed on their own (above). Running the directory in bounded chunks was refused by the session's permission check as too close to running the suite in parts, so the rest of the directory is left to `ci`.
* No changed test file holds a `slow` test, so there was no `-m slow` run.
* Mutation (scoped to `budget.py`, `test_budget.py` only, six mutants): allowance read on the machine's day instead of Chicago's → 1 failed; month-to-date checked before the month → 7 failed; allowance accruing at the start of the day (d − 1) → 23 failed; month's spend reported without calls in flight → 2 failed; month-to-date check dropped → 7 failed; **dividing before multiplying survived at first** (every exact figure in the tests agrees either way). Then `test_on_a_month_s_last_day_the_whole_month_has_accrued_exactly` was added ($62 / 29 x 29 is `61.99999999999999`), and it fails 3 cases under that mutant. No Hypothesis property is involved.
* `uv run --frozen ruff format --check .` → `2235 files already formatted`; `uv run --frozen ruff check .` → `All checks passed!`; `uv run --frozen pyright` (whole project, as CI runs it) → `0 errors, 0 warnings, 0 informations` (also after the last format, before this commit); `uv run --frozen lint-imports` → `Contracts: 20 kept, 0 broken.`; `uv run --frozen python scripts/check_thin_handlers.py` → `76 ... handlers within 25 statements`; `uv run --frozen python scripts/check_command_blocks.py` → OK; `uv run --frozen python scripts/docs_index.py --check-descriptions` → `All 74 indexed documents ... have a description`; `uv run scripts/validate_specs.py` (after setting the phase) → `OK: 697 files, 41 epics, 634 tasks, 22 releases`.

## Files changed

* `packages/debate_core/src/debate_core/application/budget.py`: `budget_day`, `month_to_date_allowance` (multiply before divide), `CalendarMonth.days`; the guard's fourth limit and check order; `BudgetExceededError.accrued_usd`, `month_spent_usd`, `backstop_usd` and the longer message; module docs.
* `packages/debate_core/src/debate_core/application/settings.py`: `DAILY_BUDGET_BACKSTOP_USD = 10.0` in place of `DEV_DAILY_BUDGET_CAP_USD`; both built-in profiles' `budget_usd_daily`; the two settings descriptions; `MONTHLY_MODEL_BUDGET_CEILING_USD`'s docstring.
* `packages/debate_core/src/debate_core/integrations/models/factory.py`: module docstring only.
* `packages/debate_cli/src/debate_cli/commands/usage.py`: the backstop, monthly-limit and accrued rows with today's remainders; `limits` in `--json` gains `accrued_usd`, `accrued_through`, `daily_remaining_usd`, `monthly_remaining_usd`, `accrued_remaining_usd`.
* `config/profiles/dev.toml`, `config/profiles/prod.toml`: `budget_usd_daily = 10.0` and its comment; `config/model_routing.{dev,prod}.yaml`: header comments.
* Tests: `test_budget.py` (calendar section; month tests that met the allowance first moved to the month's last day; the Sonnet 4.6 card test now against $10), `test_settings_environments.py`, `test_settings.py`, `test_usage_command.py`, `test_config_command.py`, `test_version.py`, `tests/smoke/test_usage_smoke.py` (new check), `test_cli_smoke.py`, `test_live_canary.py`.
* Docs: `docs/process/branching-and-environments.md` (the environment table's model-spend row and the "Model spend" paragraph), `docs/runbooks/bedrock-access.md`, `docs/runbooks/aws-account-baseline.md`, `docs/guides/daily-digests.md`; `.env.example`.

## Deviations from the spec

* **`docs/guides/daily-digests.md`** is outside `constraints.packages` (`docs/guides`). It gained one sentence on the allowance, as ruling 7 directed.
* **`.env.example`** is outside `constraints.packages`. Its commented example stated `2.0` as the daily ceiling; it now states `10.0` and calls it the backstop, as ruling 7 directed.
* **`config/model_routing.dev.yaml` and `config/model_routing.prod.yaml`** comments named the $2 daily budget. They are under `config` (in the packages list); listed here only because the spec named the profiles, not the routing files.
* **v1-e01-t09 ac4's "budget differs" no longer holds.** `test_config_command.py` and `test_version.py` pinned dev and prod as differing in data directory, routing file *and* daily budget, to catch a build that read the other environment's profile. Both budgets are now $10, so those tests rely on the data directory and routing file, which still differ. This follows from ruling 1; it is listed so the PM sees an older task's criterion narrowed.

## Decisions and assumptions

* **Ruling 1, "the new error fields are None" with no monthly budget.** I read this as applying to the month's figures: `accrued_usd` and `month_spent_usd` are `None` when `budget_usd_monthly` is unset. `backstop_usd` is the backstop whenever `budget_usd_daily` is set, and `None` only when it is not; reporting `None` for a $10 backstop that just refused the call would misstate it. The message says "no monthly budget is set, so nothing accrues" or "no daily backstop is set" as the case may be. If the ruling meant all three, it is a one-line change in `_refuse_past_a_limit`.
* **The message keeps its old text when none of the new fields is given** (a run limit only, or the error constructed by older callers such as `batch_cut_service` tests), so existing refusals read as before.
* **The allowance multiplies before it divides**, so every evenly divided month and every last day is exact (ruling 4); no epsilon.
* **`usage` labels**: `Daily backstop`, `Daily backstop remaining`, `Monthly limit`, `Monthly limit remaining`, `Accrued by YYYY-MM-DD (day d of N)`, `Accrued remaining`. Remainders never go below zero (the test profile's $0 backstop with spend shows `0.0000`). "Today" is the machine's local date, as `usage` already reads it; without `--date` the allowance's day is Chicago's, as the guard's is. `accrued_through` is always the date the allowance is read for, even when no month is set.
* **Existing month tests** that put $49.50 to $49.9999 against a $50 month on 17 September now meet the month-to-date allowance ($28.33) first. Those that asserted `per-month` were moved to 30 September, where the allowance is the whole month. The rest still name `per-month`, because the month is checked first.

## Operator follow-ups

None.

## Follow-up work

* The live canary's `budget_usd_daily <= 10.0` check runs only in validate-dev (`live`). No session can run it, and it is not one of this task's criteria.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-04

**Notes:**

Accepted. ac1 and ac2 pass, and the Goal is `Succeeded`.

* **It is built to the ruling of 2026-12-03, all eight points.**
  * `BudgetGuard` checks run, day, month and month-to-date, in that order.
  * The allowance is `monthly x d / N` on Chicago's date, multiplied before it is divided, with no
    epsilon.
  * `budget_usd_daily` keeps its name as the $10 backstop in both profiles, committed and built in.
  * `DAILY_BUDGET_BACKSTOP_USD` replaces the dev-only constant.
  * The refusal names the limit and its figures, and `usage` shows today's remainders only.
* **The PM checked the diff.**
  * 24 files, all inside the packages or the deviations the ruling directed (`docs/guides/daily-digests.md`, `.env.example`).
  * Both profiles read `budget_usd_daily = 10.0` and `budget_usd_monthly = 100.0`; nothing is above the coach's ceiling.
  * The usage log and the AWS budget are untouched.
* **The evidence.**
  * Red against a no-accrual skeleton: 21 failed in `test_budget.py` and 7 in `test_usage_command.py`, all at assertions.
  * Green: 98 and 20 passed.
  * The changed test files together: 301 passed.
  * The `usage --json` smoke check was shown failing against the previous command.
  * Lint, format, whole-project pyright, import contracts, thin handlers, the docs checks and `validate_specs` are clean.
* **The mutation run did its job.** Dividing before multiplying survived at first. The session added
  the last-day test across 28- to 31-day months ($62 / 29 x 29 is not $62), and the mutant now fails it.
* **The decisions, ruled.**
  * Ruling 1, read as the month's figures only: accepted. `backstop_usd` carries the backstop whenever one is set, because a refusal must not report `None` for the limit that refused it.
  * The old message text when no new field is given: accepted.
  * The usage labels, and remainders floored at zero: accepted.
  * The month tests moved to the month's last day: accepted.
* **v1-e01-t09 ac4's "budget differs" is narrowed: accepted.** It follows directly from the ruling.
  The config-show and version tests still tell dev from prod by the data directory and the routing
  file, which is what ac4 guards against.
* **The affected set is the whole selection, and it runs in the pull request's `ci` (agreement 10).**
  The application directory ran past the 115-second bound under a load of 12 to 24, which came from the
  operator's index builds on the same machine. That is not a fault in the change. Its budget and
  settings files passed on their own.
* **Operator, after the merge:**
  * Confirm that validate-dev, with the live canary's new `<= 10.0` check, is green on `dev`. If it
    fails, bring it to the PM.
  * Once a build with this change is installed, a recording day in dev is also limited by the
    month-to-date allowance. Read `usage` before an e09-t09 recording.

scripts/task pr
