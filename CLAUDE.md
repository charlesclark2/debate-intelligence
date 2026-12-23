# Repo guide for Claude sessions

Read these before doing anything else:

* `docs/process/working-agreements.md`: light CI, hand the operator any command expected to run
  longer than ~2 minutes, where documentation goes, descriptive names (no A1/A2-style labels).
* `docs/process/task-workflow.md`: how a task goes from spec to merged PR.
* `docs/process/branching-and-environments.md`: `main` = production, `dev` = development.

Rules:

* You work in a task worktree on branch `task/<task-name>`. Commit there; never push, open PRs,
  merge, or touch `dev`/`main` yourself. The operator runs `scripts/task pr` after PM review.
* Work is specified in `plan_specs/` (PlanSpec v1alpha1). Read the assigned task spec, its
  `epic.yaml`, and `plan_specs/README.md` before editing code. Implement plan nodes in `dependsOn`
  order; a node is done only when its acceptance criteria pass.
* Never start a task whose `spec.context` prerequisites are not `Succeeded`; say so instead.
* Scope changes go into the spec (and the session report's Deviations section), never silently into code.
* Keep business logic in `packages/debate_core`; CLI/API/workers stay thin. No boto3, typer,
  fastapi or httpx imports in `debate_core/domain` or `debate_core/application`.
* Evidence integrity is absolute: model output may contain offsets/paragraph ids and metadata,
  never quoted evidence text; unverifiable cards are UNVERIFIED.
* Tests never hit the live network or real models: recorded fixtures and the fake/replay
  ModelRouter only.
* Never run the whole test suite, in one command or in parts: run the tests for what you change
  while working and, before the report, the test files for the code you changed, slow tests
  included. Until `v1-e41-t39` merges, leave the affected set to the pull request's CI, which must
  be green before the merge, and list in the report what you left to it (working agreement 10).
* Finish by setting the task Goal to `Succeeded`, running `uv run scripts/validate_specs.py`, and
  completing `docs/session-reports/<task-name>.md` (leave its PM review section alone).
  Don't regenerate `ROADMAP.md` or the table in `docs/README.md` in a task: a workflow refreshes
  both after every merge into `dev`, so parallel task PRs never conflict on them (`v1-e01-t16`). A
  new document under `docs/` starts with its one-line `<!-- docs-index: ... -->` comment.
