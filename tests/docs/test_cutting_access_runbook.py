"""The runbook's blocks that apply the coach's cutting permissions and check them (`v1-e42-t09`, ac8).

The functions are read out of `docs/runbooks/cut-worker.md` and run as the operator pastes them, with
`terraform`, `aws` and `date` stubbed and `/tmp` a folder of the test's own. A saved plan holds secrets in
the clear, so what is left behind matters as much as what is printed. The operator's shell is zsh, whose
traps differ from bash's, so the runs that end early are made in both.
"""

from __future__ import annotations

import json
import re
import shutil
import signal
import stat
import subprocess
from pathlib import Path

import pytest
from tests.scripts.stub_calls import clear_calls, read_calls, write_stub

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = REPO_ROOT / "docs" / "runbooks" / "cut-worker.md"
USER_POOL = Path("infrastructure/modules/evidence_search/user_pool.tf")
PARAMETERS = Path("infrastructure/modules/evidence_search/parameters.tf")
SPENDING = Path("packages/debate_core/src/debate_core/application/cut_jobs/spending.py")
THE_TUBS_NAMES = 'evidence_search_deployer_user_names = ["x"]\nevidence_search_accounts_user_names = ["x"]\n'
THE_WORKERS_IMAGE = f'tub_cut_image_digest = "sha256:{"ab" * 32}"\n'
TUESDAY, WEDNESDAY = "2", "3"

_MODULE = "module.evidence_search."
_ACCOUNTS = "aws_ssoadmin_permission_set"
EXPECTED = {
    _MODULE + "aws_cognito_user_group.card_cutting": {
        "actions": ["create"],
        "before": None,
        "after": {"name": "card-cutting"},
    },
    **{
        _MODULE + address: {"actions": ["update"], "before": {changed: 1}, "after": {changed: 2}}
        for address, changed in {
            "aws_iam_role_policy.function": "policy",
            "aws_lambda_function.pilot": "environment",
            f"{_ACCOUNTS}.accounts[0]": "description",
            f"{_ACCOUNTS}_inline_policy.accounts[0]": "inline_policy",
        }.items()
    },
}
COOKIE_KEYS = {"actions": ["update"], "before": {"value_wo_version": None}, "after": {"value_wo_version": 1}}

TERRAFORM = r"""
directory="$WORLD/checkout/${1#-chdir=}"
[ "$2" = plan ] && echo secret > "$directory/cutting-access.tfplan" && echo 'Plan: some changes.'
[ "$FAILS" = "interrupted-$2" ] && kill -INT 0
[ "$FAILS" = "$2" ] && exit 1
[ "$2" = show ] && cat "$WORLD/plan.json"
[ "$2" = apply ] && echo 'Apply complete!'
exit 0
"""

AWS = r"""
case "$*" in
  *get-caller-identity*) echo 'an-arn/AWSReservedSSO_DebateDevTubAccounts_1/x' ;;
  *'"SWITCH"'*) [ "$FAILS" = switch ] && echo AccessDeniedException && exit 254; echo None ;;
  *'"JOB#'*) echo "$ON_A_JOB"; [ "$ON_A_JOB" = None ] || exit 254 ;;
  *get-function*) echo 'an.ecr.address/debate-dev-tub-cut@sha256:abab' ;;
  *describe-images*imageDigest=sha256:abab*) echo "$BUILT_FROM" ;;
esac
exit 0
"""


def functions() -> str:
    """Every function of the runbook's section, without the line that runs one of them."""
    blocks = re.findall(r"^```bash\n(.*?)^```$", RUNBOOK.read_text("utf-8"), re.MULTILINE | re.DOTALL)
    defined = [block[: block.rindex("\n)\n") + 3] for block in blocks if re.match(r"cut\w+\(\) \(\n", block)]
    assert len(defined) == 4
    return "\n".join(defined)


class World:
    """A checkout that may apply dev, and the stubbed tools."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.checkout, self.stubs, self.tmp = root / "checkout", root / "stubs", root / "the-tmp-folder"
        self.directory = self.checkout / "infrastructure" / "envs" / "dev"
        for directory in (self.stubs, self.tmp, self.directory, (self.checkout / USER_POOL).parent):
            directory.mkdir(parents=True)
        shutil.copy(REPO_ROOT / USER_POOL, self.checkout / USER_POOL)
        (self.checkout / PARAMETERS).write_text("  value_wo_version = 1\n")
        self.tfvars = self.directory / "owner.auto.tfvars"
        self.tfvars.write_text(THE_TUBS_NAMES + THE_WORKERS_IMAGE)
        self.saved = self.directory / "cutting-access.tfplan"
        self.plan(EXPECTED)
        write_stub(self.stubs, "terraform", TERRAFORM)
        write_stub(self.stubs, "aws", AWS)
        (self.stubs / "date").write_text('#!/bin/bash\n[ "$TZ" = America/Chicago ] && echo "$WEEKDAY"\n')
        (self.stubs / "date").chmod(0o755)
        self.calls: list[str] = []

    def plan(self, changes: dict[str, dict[str, object]]) -> None:
        resources = [{"address": address, "change": change} for address, change in changes.items()]
        (self.root / "plan.json").write_text(json.dumps({"resource_changes": resources}))

    def run(self, command: str, *, shell: str = "bash", weekday: str = TUESDAY, **environment: str) -> str:
        clear_calls(self.root / "calls")
        program = shutil.which(shell)
        if program is None:
            pytest.skip(f"{shell} is not installed here; the operator's Mac has it, and the bash case ran")
        completed = subprocess.run(
            [
                program,
                *(["-f"] if shell == "zsh" else []),
                "-c",
                f"{functions()}\n{command}".replace("/tmp/", f"{self.tmp}/"),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=self.checkout,
            env={
                "PATH": f"{self.stubs}:/usr/bin:/bin",
                "WORLD": str(self.root),
                "STUB_CALL_DIR": str(self.root / "calls"),
                "WEEKDAY": weekday,
                "FAILS": "",
                "ON_A_JOB": "",
                "BUILT_FROM": "",
                **environment,
            },
            timeout=60,
            start_new_session=True,
            preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL),
        )
        self.calls = [" ".join(call) for call in read_calls(self.root / "calls")]
        return completed.stdout


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


BOTH_SHELLS = pytest.mark.parametrize("shell", ["bash", "zsh"])


@BOTH_SHELLS
def test_the_expected_plan_is_kept_for_the_pm_where_only_the_coach_can_read_it(
    world: World, shell: str
) -> None:
    world.saved.touch(0o644)

    said = world.run("cutting_access_plan dev", shell=shell)

    assert "OK: the five changes expected and no other." in said
    assert stat.S_IMODE(world.saved.stat().st_mode) == 0o600
    [text] = world.tmp.iterdir()
    assert stat.S_IMODE(text.stat().st_mode) == 0o600
    assert not list(world.checkout.rglob("*.json"))


@pytest.mark.parametrize(
    "changes",
    [
        EXPECTED | {"module.evidence_search.aws_ssm_parameter.cookie_keys": COOKIE_KEYS},
        dict(list(EXPECTED.items())[1:]),
        EXPECTED
        | {
            "module.evidence_search.aws_lambda_function.pilot": {
                "actions": ["update"],
                "before": {"environment": 1, "image_uri": 1},
                "after": {"environment": 2, "image_uri": 2},
            }
        },
        {},
    ],
    ids=["the-cookie-keys-too", "no-group", "the-tubs-image-too", "nothing"],
)
def test_any_other_plan_stops_and_is_not_kept(world: World, changes: dict[str, dict[str, object]]) -> None:
    world.plan(changes)

    said = world.run("cutting_access_plan dev")

    assert "STOP: this is not the plan expected" in said
    assert "OK:" not in said
    assert not world.saved.exists()


@BOTH_SHELLS
@pytest.mark.parametrize("fails", ["plan", "show", "interrupted-plan", "interrupted-show"])
def test_a_plan_that_fails_or_is_interrupted_leaves_no_saved_plan(
    world: World, fails: str, shell: str
) -> None:
    said = world.run("cutting_access_plan dev", shell=shell, FAILS=fails)

    assert "STOP:" in said
    assert "OK:" not in said
    assert not world.saved.exists()


@BOTH_SHELLS
@pytest.mark.parametrize(
    ("fails", "ends"),
    [("", "OK: applied."), ("apply", "STOP: the apply did not finish."), ("interrupted-apply", "")],
)
def test_the_saved_plan_and_its_text_are_deleted_however_the_apply_ends(
    world: World, fails: str, ends: str, shell: str
) -> None:
    world.run("cutting_access_plan dev")

    said = world.run("cutting_access_apply dev", shell=shell, FAILS=fails)

    assert ends in said
    assert world.calls == [
        "terraform -chdir=infrastructure/envs/dev apply -input=false cutting-access.tfplan"
    ]
    assert not world.saved.exists()
    assert not list(world.tmp.iterdir())


def test_neither_block_reaches_terraform_when_it_should_not(world: World) -> None:
    world.run("cutting_access_plan dev")
    for command in ("cutting_access_plan dev", "cutting_access_apply dev"):
        assert "STOP: it is Wednesday" in world.run(command, weekday=WEDNESDAY)
        assert world.calls == []
        world.saved.touch()
        assert "STOP: a DEBATE_ or Terraform override" in world.run(command, TF_VAR_environment="prod")
        assert world.calls == []
        world.saved.touch()
        assert "from a main worktree" in world.run(command.replace("dev", "prod"))
        assert world.calls == []
    world.saved.unlink()
    assert "STOP: there is no saved plan" in world.run("cutting_access_apply dev")
    assert world.calls == []


@pytest.mark.parametrize(
    ("file", "text", "stop"),
    [
        (USER_POOL, "", "does not hold v1-e42-t09"),
        (PARAMETERS, "", "older than v1-e39-t38"),
        (Path("infrastructure/envs/dev/owner.auto.tfvars"), THE_WORKERS_IMAGE, "lacks the tub's two lines"),
        (Path("infrastructure/envs/dev/owner.auto.tfvars"), THE_TUBS_NAMES, "cut worker's digest line"),
    ],
)
def test_a_checkout_that_would_change_something_else_is_refused_before_a_plan(
    world: World, file: Path, text: str, stop: str
) -> None:
    (world.checkout / file).write_text(text)

    said = world.run("cutting_access_plan dev")

    assert "STOP: " in said
    assert stop in said
    assert world.calls == []


@pytest.mark.parametrize(
    ("fails", "on_a_job", "ends"),
    [
        ("", "An error occurred (AccessDeniedException)", "OK: a job's record is refused"),
        ("", "None", "STOP: a job's record may be read, and must not be"),
        ("", "Could not connect to the endpoint URL", "STOP: the second read failed for another reason"),
        ("switch", "An error occurred (AccessDeniedException)", "STOP: the switch could not be read"),
    ],
    ids=["as-ruled", "a-job-is-readable", "no-connection", "no-grant-yet"],
)
def test_the_read_back_passes_only_on_one_allowed_and_one_refused_read(
    world: World, fails: str, on_a_job: str, ends: str
) -> None:
    said = world.run("cutting_access_read_back dev", FAILS=fails, ON_A_JOB=on_a_job)

    assert ends in said.splitlines()[-1]
    assert all("--profile debate-dev-tub-accounts" in call for call in world.calls)


def test_the_deployed_commit_passes_only_when_it_holds_the_code_that_reads_the_switch(world: World) -> None:
    def git(*arguments: str) -> str:
        identity = ["-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false"]
        done = subprocess.run(
            ["git", *identity, *arguments], cwd=world.checkout, check=True, capture_output=True, text=True
        )
        return done.stdout.strip()

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "before")
    older = git("rev-parse", "HEAD")
    (world.checkout / SPENDING).parent.mkdir(parents=True)
    (world.checkout / SPENDING).write_bytes((REPO_ROOT / SPENDING).read_bytes())
    git("add", str(SPENDING))
    git("commit", "-q", "-m", "after")
    newer = git("rev-parse", "HEAD")

    for built_from, ends in {
        newer: "OK: that commit holds v1-e42-t03",
        older: "STOP: that commit is older than v1-e42-t03",
        f"{newer}-uncommitted-20261224T000000Z": "STOP: that is not a commit alone",
        "ab" * 20: "STOP: this checkout does not have that commit",
    }.items():
        said = world.run("cut_worker_commit dev", BUILT_FROM=built_from)
        assert f"built from {built_from}" in said
        assert ends in said
