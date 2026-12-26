# Session report: v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month

| | |
|---|---|
| Task | `v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month` — The platform plans to spend at most $400 a month in all, and one report shows the month so far against it |
| Spec | [`plan_specs/v1/e05-model-router/t27-the-platform-spends-at-most-400-dollars-a-month.yaml`](../../plan_specs/v1/e05-model-router/t27-the-platform-spends-at-most-400-dollars-a-month.yaml) |
| Epic / release | `v1-e05-model-router` / `v1.2` |
| Branch | `task/v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

### The bill reading (ac1), 2026-12-26

The operator read November 2026, the last full month, as `debate-admin` with six read-only Cost Explorer
requests. The amounts are not recorded here, because the repository is public. The bill's parts agreed
with its total.

* **Hosting is over the $13 estimate and inside $50.** With the lines November could not test added, it is
  also under the $35 at which the PM rules on the split, even if every untagged charge that could be ours is
  counted.
* **S3 is the line that is over its estimate.** The reading did not split it into storage, requests and
  transfer, so the cause is not known.
* **The encryption keys match:** the five in Terraform were all on the bill.
* **Lines November could not test:** the cut worker in both environments, the weekly landscape stage, and
  prod's search index in use.
* **The weekly run's Fargate charge carries no tag,** so a tag filter alone misses it. The environment
  budgets filter on that tag.
* **Most untagged spend is not ours.** Nothing in `infrastructure/` creates it.
* `debate-dev` can read Cost Explorer, so the report needs no admin profile.

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

### Where today's figures were found (the search, 2026-12-26, before any figure changed)

Searched the tracked files, less `plan_specs/`, earlier session reports and recorded JSON, for the two
constants, the two settings and the dollar amounts. Nothing below has changed yet.

* **Settings and config:** `application/settings.py` (both constants and their docstrings, the
  `budget_usd_daily` field text, both built-in profiles), `config/profiles/dev.toml` and `prod.toml`,
  `config/model_routing.dev.yaml` and `model_routing.prod.yaml` (header comments), `.env.example`.
* **Code text:** `application/cut_jobs/spending.py` (the module docstring and `WEB_CUT_CAPS`'s).
* **Process and runbooks:** `docs/process/branching-and-environments.md` (the environments table and
  "Model spend"), `docs/runbooks/claude-api-provider.md`, `docs/runbooks/aws-account-baseline.md` (the
  model budget's section, its plan check and its first reading), `docs/runbooks/bedrock-access.md`.
* **Terraform:** `modules/model_spend_budget` (`main.tf`, `README.md`, the test),
  `bootstrap/organization` (`variables.tf`, `terraform.tfvars.example`), `infrastructure/README.md`.
* **Decision records:** ADR-0021, by a dated amendment. ADR-0012, 0019, 0020 and 0023 quote the figures
  of their day as context.
* **Tests that pin them:** `test_settings_environments.py`, `test_budget.py` (the committed-route
  reservation test), `test_config_command.py`, `test_version.py`, `tests/smoke/test_cli_smoke.py`,
  `test_usage_smoke.py`, `test_live_canary.py`, `tests/docs/test_model_spend_budget_plan_check.py`.
* **Outside this task's packages:** `docs/guides/evidence-search-accounts.md` (one sentence) and
  `infrastructure/modules/static_site/variables.tf` (one description). Raised with the PM.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| | | |

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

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
