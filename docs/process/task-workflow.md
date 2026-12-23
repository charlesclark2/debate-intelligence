<!-- docs-index: `scripts/task`: start → session → PM review → PR → finish -->
# Task workflow: from spec to merged PR

Every piece of implementation work is one PlanSpec task, done by one Claude session in its own
git worktree, reviewed by the PM against its spec, and merged into `dev` through a pull request.
`scripts/task` automates each step. Branching and environments are described in
[branching-and-environments.md](branching-and-environments.md); the rules every session follows
are in [working-agreements.md](working-agreements.md).

## Roles

| Role | Who | Responsibilities |
|---|---|---|
| Operator | Charlie | Starts tasks, runs anything over ~2 minutes, opens and merges PRs, owns GitHub/AWS settings |
| Implementation session | Claude Code (VS Code extension by default), one per task, opened on the task's worktree | Implements the spec, runs the acceptance criteria, writes the session report, commits locally |
| PM | Claude in the project chat | Reviews the report and diff against the spec, records the verdict, maintains specs and roadmap |

## Lifecycle

```
scripts/task ready ──▶ scripts/task start <task> ──▶ session implements + writes report
                                                         │
                               scripts/task report <task> ▼  (hand to PM)
                                                   PM review ──CHANGES_REQUESTED──▶ scripts/task resume <task>
                                                         │ ACCEPTED
                                    scripts/task pr <task> ▼
                                   CI green, you squash-merge into dev
                                                         │
                                scripts/task finish <task> ▼  worktree + branches removed, local dev updated
```

### 1. Pick a task

```bash
scripts/task ready
```

Lists every `Pending` task on `origin/dev` whose prerequisites are all `Succeeded`, ordered by
release. Pick from the lowest release first. Tasks that are already started are hidden, because
`origin/dev` still records them as `Pending` until their PR merges. A task counts as started when a
local `task/<name>` branch exists or `origin/task/<name>` has been pushed. The footer shows how
many were hidden. `scripts/task ready --all` lists them too, marked `[started]`, and
`scripts/task list` shows the ones with a worktree on this machine.

### 2. Start it

```bash
scripts/task start v1-e01-t03-uv-workspace-tooling
```

This:

1. fetches `origin/dev` and creates a worktree at
   `../debate-intelligence-worktrees/<task>` on a new branch `task/<task>`. It refuses, creating
   nothing, if `origin/dev` already carries the task's session report: a task merged with
   `--partial` is restarted with `scripts/task resume` instead (see
   [Coming back to a partly merged task](#coming-back-to-a-partly-merged-task));
2. refuses (and cleans up) if any prerequisite is not `Succeeded` on `origin/dev` (`--force`
   overrides). That check is only as good as the list, so `scripts/validate_specs.py` refuses an
   unfinished task whose `spec.context` names no prerequisite, unless a `debate/no-prerequisite`
   annotation says why it has none. It warns, without refusing, about a task id the description
   names that the context does not list (`v1-e41-t27`;
   [plan_specs/README.md](../../plan_specs/README.md#dependencies) has both rules);
3. sets the task Goal's `status.phase` to `InProgress`, creates
   `docs/session-reports/<task>.md` from the [template](session-report-template.md), and commits both;
4. writes the kickoff prompt to `<worktree>/.task/prompt.md` (not committed);
5. opens the session, using the launcher chosen with `--launch` or `DEBATE_TASK_LAUNCHER`:
   * **`vscode` (default):** opens the worktree in a **new VS Code window** and copies the kickoff
     prompt to the clipboard. In that window, open Claude Code (Cmd+Esc), paste, press Enter.
     Check the window title is the task folder, not the main clone; the session must run
     inside the worktree.
   * **`terminal`:** runs `claude` in the worktree with the prompt already submitted.
   * **`none`** (or `--no-launch`): prints where the prompt is; `scripts/task prompt <task>`
     prints it again and copies it to the clipboard.

The VS Code launcher uses the `code` command if it's installed (VS Code Command Palette →
*Shell Command: Install 'code' command in PATH*); otherwise it falls back to `open -a`.

If any step fails after the worktree is created, `start` removes the worktree (with its `.task/`)
and the branch that run created, so running it again starts clean. It never removes a worktree or
branch that existed before it ran: it refuses before creating anything if either is already there.

Several tasks can run at once, one worktree each, as long as their prerequisites allow it.

### 3. The session works

The prompt tells the session which spec to execute, to implement the plan nodes in order, to
hand you any command that runs longer than about 2 minutes, to commit locally but never push,
and to finish by setting the phase to `Succeeded` and completing the session report.

It also tells the session never to run the whole test suite: CI runs what the pull request's changes
reach, and the whole suite on dev's push run after the merge
([working agreement 10](working-agreements.md#10-a-session-tests-what-it-changed-a-pull-request-what-it-reaches-and-dev-and-main-everything)).
Before the report the session runs the affected set once, with
`.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, which prints
and runs the test files the branch's changes can reach (`--explain` says why each one was chosen). It
leaves the two slowest groups, `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, to the pull
request's CI, which must be green before the merge. Only one such run goes at a time on your Mac: a
second session's run waits, says which worktree it is waiting for, and still gets its whole 600
seconds. When the branch changes shared test ground,
such as `pyproject.toml` or `uv.lock`, the script says the whole selection is affected and runs
nothing; if a whole-selection run before the pull request is warranted, the session hands it to you
as one operator command.

`scripts/task resume <task>` reopens the worktree in VS Code; continue the task's conversation
from Claude Code's past-conversations list. With `--launch terminal` it runs `claude --continue`.
For a task merged with `--partial` whose worktree is gone, the same command recreates it (see
[Coming back to a partly merged task](#coming-back-to-a-partly-merged-task)).

### 4. PM review

`scripts/task report` prints the report and copies it to the clipboard; `scripts/task review`
shows the task's commits and diffstat against `origin/dev`.

```bash
scripts/task report <task>
scripts/task review <task>
```

Give the report to the PM (paste it, or just name the task: the worktrees live under the
connected `debate-intelligence-tool` folder, so the PM can read the report and diff directly).
The PM checks the work against the spec: every Goal criterion and node criterion, scope,
architecture guardrails, and the working agreements. The PM then writes the **PM review**
section of the report:

* `ACCEPTED`: ready for a PR.
* `CHANGES_REQUESTED`: the notes list what to fix. Reopen the session (`scripts/task resume
  <task>`) and ask it to address the PM notes in the report; repeat the review.

The PM writes the verdict straight into the report file in the worktree but does not commit
it (the PM's shell can't run git against your worktrees). With `CHANGES_REQUESTED`, the
session commits the report along with its fixes. With `ACCEPTED`, `scripts/task pr` commits
the report for you (`PM review: ACCEPTED`) when it is the only uncommitted change.

**A later review is appended; no earlier review is ever renamed or edited.** `scripts/task` reads
the **last** `**Verdict:**` line in the report; earlier ones are history. So when work comes back
for review a second time, after `CHANGES_REQUESTED` or in a resumed task, the session adds its new
sections after everything already in the report and ends it with a new, empty **PM review** section
copied from the [template](session-report-template.md). The PM writes the new verdict there. Until
then that empty review's `PENDING` is what `scripts/task pr` reads, so an earlier `ACCEPTED` can never
open a pull request for work nobody has reviewed. (Before `v1-e01-t18` the check read the first
verdict, and two reports renamed an earlier label, to `**Verdict (first review):**` and
`**Verdict (first session):**`, to get past it. Those reports stay as they are; nobody renames a
label any more.)

If you move or rename the folder that holds the repo and worktrees, run `git worktree repair`
from the main clone, passing each worktree's new path. Worktrees store absolute paths.

### 5. Open the PR

```bash
scripts/task pr <task>
```

Refuses unless the worktree is clean, the report's last verdict is `ACCEPTED`, the spec phase is `Succeeded`,
and the branch contains the latest `origin/dev` (otherwise run `scripts/task sync <task>`). It
runs spec validation, pushes `task/<task>`, and opens a PR into `dev` whose body is built from
the report. With the GitHub CLI (`brew install gh`, then `gh auth login`) the PR is created
directly; without it the compare page opens in your browser with the body on the clipboard.

### 6. Merge

When the `ci` check is green, **squash-merge** the PR into `dev` on GitHub.

### 7. Close out

```bash
scripts/task finish <task>
```

Confirms the merge (through `gh`, or by checking that `origin/dev` records the task as
`Succeeded`), removes the worktree, deletes the local and remote `task/<task>` branches, prunes
worktree metadata, and fast-forwards your local `dev`. It refuses to delete uncommitted work
unless you pass `--force`. To throw a task away without merging: `scripts/task finish <task> --abandon`.

`scripts/task list` shows every open task worktree with its phase, PM verdict and PR state, so
nothing is left hanging.

## When a task is reviewed but not finished

Some tasks end with criteria no session can close: a keyboard walk, a sign-off, a run that needs
credentials or a device. The session's work is done and reviewed, the Goal is honestly
`InProgress`, and the branch still needs to merge - holding a reviewed branch in a worktree until a
human finds a free evening is how good work goes stale and how a worktree collects edits nobody
tracked.

`scripts/task pr <task> --partial` and `scripts/task finish <task> --partial` are for that case.
`--partial` relaxes only the `status.phase` check, and only from `Succeeded` to `InProgress`. It
does **not** relax the PM verdict, which must still be `ACCEPTED`, so it is never a way to merge an
unreviewed branch - only an unfinished one. It also refuses unless the report records what is still
open (`NOT RUN`, `PARTIAL`, `FAIL` or `NOT APPLICABLE` against a criterion), because a partially
merged task whose report does not say which criteria remain is indistinguishable from a finished
one six weeks later.

**The open items are read from the current session's part of the report only** (`v1-e01-t24`).
That part is found from the verdict lines `scripts/task` already reads (see
[PM review](#4-pm-review)):

* **One review, or none:** the whole report is current. This covers a first session's report, with
  anything the PM appends after its review, and a resumed report before the resumed session has
  appended its own empty review.
* **Two reviews or more:** the current part starts at the first `## ` heading after the
  last-but-one `**Verdict:**` line, where that review's section ends. It runs to the end of the
  report: the current session's sections, its review, and anything appended after that review.
  * The earlier review's notes, and a record the PM adds under it as a `###` heading, stay with the
    earlier review.
  * A `##` section after the earlier review is read with the current session's, whoever wrote it.
    To keep a record with the earlier review, add it under that review as a `###` heading, as
    v1-e01-t23's report does.

So a resumed session that leaves criteria open says so in its own sections. An earlier session's
`NOT RUN` does not count for it.

Because a partially merged task stays `InProgress` on `dev`, the phase cannot confirm the merge and
the squash commit breaks ancestry, so `finish --partial` confirms it by checking the session report
on `origin/dev` instead: its last verdict must be `ACCEPTED` and, while the task branch exists, it
must be the branch's report. A resumed task's earlier accepted report is on `dev` before its second
pull request merges, so `ACCEPTED` alone would confirm a merge that has not happened.

The verdict and the phase answer different questions, which is why they can disagree: the verdict
is the PM's review of the session's work, the phase is the Goal's completion. When the remaining
criteria are closed, set the phase to `Succeeded` in a small spec PR of its own.

## Coming back to a partly merged task

When a task merged with `--partial` needs another session, not just an operator run, restart it
with `resume`. After `finish --partial` the task has no worktree and no branch; it is still
`InProgress` on `origin/dev`, and its session report is there. Check first, which creates nothing:

```bash
scripts/task resume <task> --dry-run
```

Then restart it:

```bash
scripts/task resume <task>
```

It:

1. refuses, creating nothing, unless the task is `InProgress` on `origin/dev` with its report
   there and has no worktree, no local branch and no `origin/task/<task>` branch. A task that was
   never started is pointed at `start`; a branch left without a worktree is named, with the
   `git worktree add` that attaches it, and is not touched;
2. creates the worktree and a new branch `task/<task>` from `origin/dev`;
3. syncs the workspace venv (`uv sync --all-packages`);
4. writes `<worktree>/.task/prompt.md`, the kickoff prompt with a note that this is a resumed task:
   the session appends to the existing report and keeps every earlier PM review;
5. commits nothing: the phase is already `InProgress` and the report already exists, so the
   branch starts exactly at `origin/dev`;
6. opens the session the way `start` does. Give it the prompt and the PM's instructions for what
   this session is for.

As with `start`, a step that fails after the worktree is created removes the worktree and branch
that run created, so running it again starts clean.

The resumed session follows the rule in [PM review](#4-pm-review): it appends its own dated section,
for example `## Resumed 2026-10-08: <what this session did>`, after everything already in the
report, and ends the report with a new, empty **PM review**. Nothing already in the report is
overwritten, and no earlier review is renamed or edited. From there it is the ordinary path:
`scripts/task pr <task>` (with `--partial` again if criteria are still open, recorded in the resumed
session's own sections), merge, and
`scripts/task finish <task>` (or `finish --partial`).

## Keep your main checkout on `dev`

The main clone (`debate-intelligence-tool/debate-intelligence`) should stay on `dev` with no
local edits; all work happens in task worktrees. `scripts/task` lives on `dev`, and `finish`
fast-forwards that checkout for you.

## Conflicts a rebase will hand you

`scripts/task sync` rebases a task branch onto `origin/dev`. Four files conflict often, always for
the same reason - two tasks each added something, and neither removed anything. **The resolution is
always to keep both sides**, and picking one silently deletes another task's work.

| File | Why | What to do |
|---|---|---|
| `uv.lock` | Two tasks added dependencies | Never hand-merge. `git checkout --ours uv.lock && uv lock && git add uv.lock` - take dev's copy and regenerate against the merged `pyproject.toml`, which must be resolved first |
| `pyproject.toml`, `packages/*/pyproject.toml` | Two tasks added a dependency or an extra | Keep both entries with their comments, alphabetically. A wrong resolution here breaks `uv lock` with a TOML parse error |
| `**/__init__.py` | Two tasks exported something | Keep every import and every `__all__` entry from both sides, alphabetically. Ruff and pyright catch a missing import; a missing `__all__` entry passes both |
| `command_registry.py`, `container.py`, `test_app.py`, `tests/smoke/README.md` | Two tasks registered a command, a service or a smoke check | Keep both registrations. The three lists must agree: a service in `container.py` is a service in `test_app.py` |

Two rules learned the hard way:

* **A second conflict in a file you already resolved is the dangerous one.** `git add` during a
  rebase does not check for markers and `rebase --continue` does not either. Conflict markers
  reached `dev` once this way, inside a Markdown table in a module docstring, where Python parsed
  the file and 1,788 tests passed over it. The `check-merge-conflict` pre-commit hook now catches
  this, but only if the hook is installed: `uv run pre-commit install`, once per clone.
* **Run the suite after the rebase, not before.** A regenerated `uv.lock` can move a version.

## Changes that are not a task

`ROADMAP.md` and the table in `docs/README.md` are generated, and task sessions never regenerate
them. After every merge into `dev`, `.github/workflows/refresh-generated-files.yml` regenerates both
and keeps one pull request, **Refresh generated files**, open while either is stale. It dispatches
`ci` on its own branch, because a pull request the workflow opens starts no checks. Merge it like any
other change into `dev`, and always before a promotion (`v1-e01-t16`).

Process, documentation, or spec-only changes that no task spec covers follow the same path by
hand: a branch off `dev` (`docs/<slug>`, `specs/<slug>` or `tooling/<slug>`), a PR into `dev`, merge, delete the
branch. If the change is substantial, the PM writes a task spec for it first.
