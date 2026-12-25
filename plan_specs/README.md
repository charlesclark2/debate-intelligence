# Plan specs

Every unit of work on the Debate Intelligence Platform is described by a
[PlanSpec](https://planspec.io/) document (`apiVersion: planspec.io/v1alpha1`) before
implementation starts. Specs are reviewed in pull requests like code, and
`scripts/validate_specs.py` enforces the rules below in CI.

## Hierarchy

```
Major version (V1 / V2 / V3)
└── Release (minor version, e.g. v1.1)          plan_specs/releases/v1.1.yaml   Goal + Gate + Plan
    └── Epic (belongs to exactly ONE release)    plan_specs/v1/e04-.../epic.yaml Goal + Plan
        └── Task                                 plan_specs/v1/e04-.../t02-*.yaml Goal + Plan
            └── Plan graph nodes (steps with typed acceptance criteria)
```

* **An epic never crosses a major version** and targets a single minor release. Every
  task in an epic ships in that epic's release.
* **Releases** are the incremental in-season drops. A release is done when all of its
  epics' Goals are `Succeeded`, a published stable release's CHANGELOG section lists them as
  complete, and its review Gate is approved. A release's label (`v1.4`) groups epics and is not a
  stable tag's number: see [Releases](../docs/process/branching-and-environments.md#releases).
* Tasks may depend on tasks from *earlier or the same* release in any epic, never on a
  later release.

## Naming

| Thing | `metadata.name` | File |
|---|---|---|
| Release | `release-v1-1` | `plan_specs/releases/v1.1.yaml` |
| Epic | `v1-e04-article-retrieval` | `plan_specs/v1/e04-article-retrieval/epic.yaml` |
| Task | `v1-e04-t02-http-fetcher` | `plan_specs/v1/e04-article-retrieval/t02-http-fetcher.yaml` |
| Task plan | `<task-name>-plan` | same file as the task Goal |

Epic numbers (E01–E28) are global and never reused.

## Labels (identical on every document in a file)

```yaml
labels:
  planspec.io/kind: task | epic | release
  debate/major-version: v1
  debate/release: v1.1
  debate/epic: v1-e04-article-retrieval   # not on releases
```

## Dependencies

* **Inside a task:** `Plan.spec.graph.nodes[].dependsOn` orders the steps.
* **Between tasks:** the task Goal lists prerequisites in
  `spec.context: [{kind: TaskRef, name: <task-name>, relation: dependsOn}]`. `scripts/task ready`
  and `scripts/task start` read only this list. A prerequisite that no task spec declares is never
  met: `ready` leaves its task out and says why, and `start` refuses it.
* **Inside an epic:** `epic.yaml`'s Plan draws the same prerequisites as a graph. Each Task node's
  `dependsOn` names exactly its task's `spec.context` prerequisites: a same-epic one through that
  task's node, a cross-epic one through an `External` node whose `inputs.goalRef` names it.
  `scripts/validate_specs.py` refuses a graph edge the context does not list, a context
  prerequisite the graph does not draw, an `External` node that names a task of the same epic or
  no task at all, and an `External` node whose task ships in a later release than the epic
  (`v1-e41-t07`).
* **Releases** reference their epics as `External` nodes and end in a review `Gate`.
* **A follow-up task names what it follows from.** A task the PM files from another task's findings
  lists that task in `spec.context`, together with every task its description says must come
  first. The epic's graph names the same prerequisites: a same-epic node, or an `External` node per
  cross-epic one (`v1-e41-t07` checks it). A follow-up whose prerequisite ships in a later release
  than the epic it would join goes to the current release's upkeep epic instead (E41, in v1.8), so
  delivery tooling found after v1.0 shipped no longer lands in E01.
* **Every unfinished task names its prerequisites, or says why it has none** (`v1-e41-t27`).
  `scripts/validate_specs.py` refuses a task Goal that is neither `Succeeded` nor `Cancelled` and has
  no `dependsOn` TaskRef in `spec.context`, unless `metadata.annotations` carries
  `debate/no-prerequisite` with the reason (the first task of a new epic, say). Name the task that
  built the code the task changes. The validator also warns, never refuses, when an unfinished task's
  description names another task id that its context does not list. It prints in full the warnings
  that name an unfinished task of the same or an earlier release, the most likely missing
  prerequisites, and only counts for a `Succeeded` one (a graph link that could be added) and for one
  of a later release or `Cancelled` (never a prerequisite). `--all-warnings` prints those in full too.
* **Waiting on something outside the repository is `Blocked`.** A task that waits on a quota, an
  operator's run in a later release or the coach's word has `status.phase: Blocked` and an amendment
  naming the condition; `scripts/task ready` lists only `Pending` and `Ready` tasks. The PM sets it
  back to `Pending` when the condition is met. V2's root tasks are held this way until Charlie starts
  V2 (2026-11-01).

## Acceptance criteria

Goal-level criteria describe observable outcomes. Every `Task` graph node carries at least
one typed, machine-checkable criterion:

| type | required fields |
|---|---|
| `artifact_exists` | `name`, `path` (optional `contentMatch`) |
| `test_passes` | `name`, `command`, `args` |
| `command_succeeds` | `name`, `command`, `args` |
| `endpoint_responds` | `name`, `url` (optional `method`, `expectedStatus`) |
| `custom` | `name` + a description of the manual/human check |

## Status lifecycle

`status.phase` on a task Goal: `Pending → Ready → InProgress → Succeeded` (or `Blocked`,
`Failed`, `Cancelled`). Update it in the same PR that completes the work. An epic Goal is
`Succeeded` only when each of its tasks is `Succeeded` or `Cancelled`, and a release Goal only when
each of its epics is: `scripts/validate_specs.py` refuses one marked `Succeeded` earlier
(`v1-e41-t07`). The epic Plan's criteria check each task with
`uv run scripts/validate_specs.py --require-succeeded <task-name>`.

## Repository conventions assumed by task criteria

* Python packages use a `src/` layout: `packages/<pkg>/src/<pkg>/...`, tests in
  `packages/<pkg>/tests/`. Cross-package tests live in `tests/`.
* Tooling: `uv`, `ruff`, `pyright`, `pytest` (+ `respx` for HTTP mocks), `import-linter`
  (`lint-imports`), `terraform` under `infrastructure/`, `pnpm` for `web/`.
* CI never makes live network or model calls; use recorded fixtures and the fake/replay
  ModelRouter.

## Smoke checks

Every task that adds or changes a user-facing surface (a CLI command, an API route, a web page,
a job type) includes a plan node that adds/updates its checks in `tests/smoke/` (V1) or
`tests/smoke/cloud/` (V2+). Those suites are what `validate-dev` runs before a promotion to
`main` — see [docs/process/branching-and-environments.md](../docs/process/branching-and-environments.md).

## Workflow

1. Pick a `Ready` task whose prerequisites are `Succeeded`.
2. Branch `task/<task-name>` from `dev`, set the Goal to `InProgress`.
3. Implement node by node; each node's criteria must pass before the next.
4. Open a PR **into `dev`** referencing the spec path; set the Goal to `Succeeded` in the PR.
   Work reaches `main` only through a validated `dev` → `main` promotion.
5. Scope changes are made by editing the spec in a PR — never silently.

Run `uv run scripts/validate_specs.py` (add `--status` for a roll-up) before pushing.
