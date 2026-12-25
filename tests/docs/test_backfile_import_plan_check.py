"""What a hand-started backfile import relies on in the code (`v1-e40-t09`).

That the module and the roots declare no schedule but the login's and the run's, so nothing starts an
import on its own, and that the storage figure the module's tests hold is `v1-e34-t34`'s own estimate
for the largest backfile (`caselist_run.tftest.hcl` names this file for it).

The cases of the one-time plan check for the run-stopped alert's text were deleted by `v1-e41-t40`: the
alert was applied before the four imports of October and November 2026.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

from debate_core.application.caselist.backfile_import import space_needed

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = REPO_ROOT / "docs" / "runbooks" / "caselist-cloud-run.md"
MODULE = REPO_ROOT / "infrastructure" / "modules" / "caselist_run"
INFRASTRUCTURE = REPO_ROOT / "infrastructure"
SEASONS = REPO_ROOT / "docs" / "data" / "caselist-backfile-seasons.md"

LARGEST_REQUIRED_BYTES: Final = 32_750_091_060
"""hsld25's need with headroom, the figure the module's test holds the run's storage to."""


def terraform_files() -> list[Path]:
    return sorted(path for path in INFRASTRUCTURE.rglob("*.tf") if ".terraform" not in path.parts)


def test_no_schedule_but_the_logins_and_the_runs_is_declared_and_only_the_runs_passes_an_input() -> None:
    """A schedule that starts a backfile import would be a third schedule, an EventBridge rule with an
    ECS target, or an input (RunTask overrides) on one of the two. None exists. Since `v1-e40-t48` the
    run's schedule has the one input, the universal RunTask target's request, whose one override is the
    weekly pull's `--scheduled` (the module's `the_run_schedule_starts_its_pull_with_scheduled` pins it
    whole); `run_task.tf` still names no backfile."""
    schedules = {
        (path.relative_to(REPO_ROOT).as_posix(), name)
        for path in terraform_files()
        for name in re.findall(
            r'^resource "aws_scheduler_schedule" "(\w+)"', path.read_text(encoding="utf-8"), re.M
        )
    }
    assert schedules == {
        ("infrastructure/modules/caselist_run/login_task.tf", "login"),
        ("infrastructure/modules/caselist_run/run_task.tf", "run"),
    }
    inputs = [
        (path.relative_to(REPO_ROOT).as_posix(), line.strip())
        for path in terraform_files()
        for line in path.read_text(encoding="utf-8").splitlines()
        if re.match(r"^\s*input\s*=", line)
    ]
    assert inputs == [
        ("infrastructure/modules/caselist_run/run_task.tf", "input    = jsonencode(local.run_task_request)")
    ]
    for path in terraform_files():
        text = path.read_text(encoding="utf-8")
        assert "ecs_target" not in text, f"{path}: an EventBridge rule that starts a task"
        assert "backfile" not in text.lower() or path.name == "alerts.tf", f"{path} names a backfile"


def test_the_storage_figure_is_t34s_own_estimate_for_the_largest_backfile() -> None:
    """The four archives' sizes from docs/data, through `space_needed`, against the module's test and
    the runbook's table."""
    sizes = {
        slug: int(size.replace(",", ""))
        for slug, size in re.findall(
            r"^\| 20\d\d-\d\d \| `(hspolicy2[45]|hsld2[45])` \|[^\n]*\| ([\d,]+) \|$",
            SEASONS.read_text(encoding="utf-8"),
            re.M,
        )
    }
    assert set(sizes) == {"hspolicy25", "hsld25", "hspolicy24", "hsld24"}
    required = {slug: space_needed(size, free_bytes=0).required_bytes for slug, size in sizes.items()}

    assert max(required.values()) == required["hsld25"] == LARGEST_REQUIRED_BYTES
    tests = (MODULE / "tests" / "caselist_run.tftest.hcl").read_text(encoding="utf-8")
    assert f">= {LARGEST_REQUIRED_BYTES} + 5 * 1073741824 + 1 * 1073741824" in tests
    runbook = RUNBOOK.read_text(encoding="utf-8")
    for slug, size in sizes.items():
        assert re.search(rf"^\| \d \| `{slug}` \| [^|]+ \| {size} \| {required[slug]} \|$", runbook, re.M), (
            slug
        )
