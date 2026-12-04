"""prompt-promotion.yml, the gate's workflow (v1-e09-t04-prompt-promotion-gate, the PM's ruling 4).

It runs only on pull requests into main and on a dispatch, never on a pull request into dev and
never inside ci.yml's `ci`. A required check must report on every pull request into main, so it has
no paths filter: the job always runs and decides inside. It holds no secret and reads only committed
files, through `scripts/compare_evals.py` with nothing installed but PyYAML.
"""

from __future__ import annotations

import importlib.util
import json
import shlex
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = REPO_ROOT / ".github" / "workflows" / "prompt-promotion.yml"
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"
SCRIPT = REPO_ROOT / "scripts" / "compare_evals.py"
JOB = "prompt-promotion"


def workflow() -> dict[Any, Any]:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def job() -> dict[str, Any]:
    return workflow()["jobs"].get(JOB, {})


def steps() -> list[dict[str, Any]]:
    return job().get("steps", [])


def gate_step() -> dict[str, Any]:
    found = [step for step in steps() if "compare_evals.py gate" in str(step.get("run", ""))]
    assert len(found) == 1, steps()
    return found[0]


def test_it_runs_on_pull_requests_into_main_and_on_dispatch_and_nothing_else() -> None:
    triggers = workflow()[True]

    assert set(triggers) == {"pull_request", "workflow_dispatch"}
    assert triggers["pull_request"]["branches"] == ["main"]
    assert set(triggers["pull_request"]["types"]) == {
        "opened",
        "synchronize",
        "reopened",
        "labeled",
        "unlabeled",
    }


def test_it_has_no_paths_filter_so_the_required_check_always_reports() -> None:
    triggers = workflow()[True]

    for event in triggers.values():
        assert not {"paths", "paths-ignore", "branches-ignore"} & set(event or {})


def test_it_is_one_job_whose_name_is_the_required_check() -> None:
    assert list(workflow()["jobs"]) == [JOB]
    assert job()["name"] == JOB


def test_it_reads_contents_only_and_holds_no_secret_or_cloud_credential() -> None:
    text = json.dumps(workflow())  # the parsed workflow: its comments may name what it never does

    assert workflow()["permissions"] == {"contents": "read"}
    assert job()["permissions"] == {"contents": "read"}
    for forbidden in ("secrets.", "pull_request_target", "aws-actions", "id-token", "AWS_", "DEBATE_MODEL"):
        assert forbidden not in text, forbidden


def test_it_checks_out_full_history_without_the_token_and_fetches_main_as_it_is_now() -> None:
    [checkout] = [step for step in steps() if str(step.get("uses", "")).startswith("actions/checkout@")]
    names = [step.get("name") for step in steps()]

    assert checkout["with"] == {"persist-credentials": False, "fetch-depth": 0}
    [fetch] = [step for step in steps() if step.get("name") == "Fetch main"]
    assert fetch["run"] == "git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main"
    assert names.index("Fetch main") < names.index(gate_step()["name"])


def test_it_installs_nothing_but_the_scripts_own_dependencies() -> None:
    for step in steps():
        run = str(step.get("run", ""))
        assert "uv sync" not in run
        assert "pip install" not in run
    assert gate_step()["run"].startswith("uv run scripts/compare_evals.py gate")


def test_the_gate_step_passes_untrusted_values_through_env_and_writes_the_job_summary() -> None:
    step = gate_step()

    assert "${{" not in step["run"]
    assert step["env"] == {
        "HEAD_SHA": "${{ github.event.pull_request.head.sha || github.sha }}",
        "PR_LABELS": "${{ toJSON(github.event.pull_request.labels.*.name) }}",
    }
    assert '--summary-file "$GITHUB_STEP_SUMMARY"' in step["run"]


def test_the_gate_steps_arguments_are_ones_the_script_accepts() -> None:
    spec = importlib.util.spec_from_file_location("compare_evals_for_workflow", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    words = shlex.split(
        gate_step()["run"]
        .replace("$HEAD_SHA", "0123abc")
        .replace("$PR_LABELS", "[]")
        .replace("$GITHUB_STEP_SUMMARY", "/tmp/summary")
    )

    arguments = module.build_parser().parse_args(words[3:])

    assert (arguments.command, arguments.main_ref, arguments.head_ref) == (
        "gate",
        "refs/remotes/origin/main",
        "0123abc",
    )
    assert (arguments.labels_json, arguments.summary_file) == ("[]", Path("/tmp/summary"))


def test_ci_never_runs_the_gate() -> None:
    text = CI.read_text(encoding="utf-8")

    assert "compare_evals" not in text
    assert "prompt-promotion" not in text
