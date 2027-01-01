"""The runbook's blocks that apply the coach's cutting permissions and the cut worker's third key, and check
them (`v1-e42-t09`, ac8; `v1-e42-t14`, ac5; prod's one plan with `v1-e42-t23`'s in it, ac6, and
`v1-e42-t30`'s, `v1-e42-t31`'s and `v1-e42-t32`'s).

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
THE_WORKERS_KEYS = Path("infrastructure/modules/tub_cut/parameters.tf")
THE_TUBS_STATEMENTS = Path("infrastructure/modules/evidence_search/main.tf")
THE_ACTIVITY_TABLE = Path("infrastructure/modules/evidence_search/activity_table.tf")
SPENDING = Path("packages/debate_core/src/debate_core/application/cut_jobs/spending.py")
THE_TUBS_NAMES = 'evidence_search_deployer_user_names = ["x"]\nevidence_search_accounts_user_names = ["x"]\n'
THE_WORKERS_IMAGE = f'tub_cut_image_digest = "sha256:{"ab" * 32}"\n'
TUESDAY, WEDNESDAY = "2", "3"

_MODULE = "module.evidence_search."
_ACCOUNTS = "aws_ssoadmin_permission_set"


def _policy(*given: str) -> str:
    return json.dumps({"Statement": [{"Sid": name} for name in ("WasThere", *given)]})


def _settings(*given: str) -> list[dict[str, dict[str, str]]]:
    return [{"variables": dict.fromkeys(("WAS_THERE", *given), "x")}]


THE_COACHS_PERMISSIONS: dict[str, dict[str, object]] = {
    _MODULE + "aws_cognito_user_group.card_cutting": {
        "actions": ["create"],
        "before": None,
        "after": {"name": "card-cutting"},
    },
    **{
        _MODULE + address: {"actions": ["update"], "before": {changed: before}, "after": {changed: after}}
        for address, changed, before, after in (
            ("aws_iam_role_policy.function", "policy", _policy(), _policy("SubmitACutJob")),
            ("aws_lambda_function.pilot", "environment", _settings(), _settings("TUB_CUT_TABLE")),
            (f"{_ACCOUNTS}.accounts[0]", "description", 1, 2),
            (f"{_ACCOUNTS}_inline_policy.accounts[0]", "inline_policy", _policy(), _policy("SetTheSwitch")),
        )
    },
}
THE_KEY = {
    'module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]': {
        "actions": ["create"],
        "before": None,
        "after": {"type": "SecureString"},
    },
    **{
        "module.tub_cut." + address: {"actions": ["update"], "before": {changed: 1}, "after": {changed: 2}}
        for address, changed in {
            "aws_iam_role_policy.worker": "policy",
            "aws_lambda_function.worker[0]": "environment",
        }.items()
    },
}
THE_NINETY_DAYS = {
    "module.tub_cut.aws_s3_bucket_lifecycle_configuration.results": {
        "actions": ["update"],
        "before": {"rule": 1},
        "after": {"rule": 2},
    }
}
THE_TABLE_OF_USE = {
    _MODULE + "aws_dynamodb_table.activity": {"actions": ["create"], "before": None, "after": {"name": "x"}}
}
"""All that `v1-e42-t30` adds to the nine: its other four changes, `v1-e42-t29`'s two and the four of each
of `v1-e42-t31` and `v1-e42-t32` are to resources that are among them."""
_THE_TUBS = ("ReadDevsTeamTotalsOnly", "CountHowTheSiteIsUsedAndReadTheCounts")
_THE_TUBS_REQUESTS = (
    "KeepListMarkAndDeleteFeatureRequests",
    "KeepWhatFindsAnAccountsFeatureRequests",
    "CountADebatersFeatureRequestsOfADay",
)
_THE_COACHS_REQUESTS = (
    "FindARemovedAccountsFeatureRequests",
    "EraseARemovedAccountsFeatureRequests",
    "RefuseARemovedAccountsFeatureRequests",
)
_THE_TUBS_REVIEWS = (
    "KeepListAndDeleteReviews",
    "KeepWhatFindsAnAccountsReviews",
    "AskADebaterForAReviewOnlyOnceInThirtyDays",
)
_THE_COACHS_REVIEWS = (
    "FindARemovedAccountsReviews",
    "EraseARemovedAccountsReviews",
    "RefuseARemovedAccountsReviews",
)


def all_of_prods(
    tubs: tuple[str, ...], coachs: tuple[str, ...], settings: tuple[str, ...]
) -> dict[str, dict[str, object]]:
    """Prod's ten changes, with what the later tasks give in the resources they share."""
    given = {
        "aws_iam_role_policy.function": ("policy", _policy("SubmitACutJob", *tubs)),
        "aws_lambda_function.pilot": ("environment", _settings("TUB_CUT_TABLE", *settings)),
        f"{_ACCOUNTS}_inline_policy.accounts[0]": ("inline_policy", _policy("SetTheSwitch", *coachs)),
    }
    return (
        THE_COACHS_PERMISSIONS
        | {
            _MODULE + address: THE_COACHS_PERMISSIONS[_MODULE + address] | {"after": {changed: after}}
            for address, (changed, after) in given.items()
        }
        | THE_KEY
        | THE_NINETY_DAYS
        | THE_TABLE_OF_USE
    )


_THE_COACHS = ("EraseARemovedAccountsCountsOfUse",)
_THE_SETTINGS = ("TUB_CUT_DEV_TABLE", "TUB_ACTIVITY_TABLE")
ALL_OF_PRODS = all_of_prods(
    (*_THE_TUBS, *_THE_TUBS_REQUESTS, *_THE_TUBS_REVIEWS),
    (*_THE_COACHS, *_THE_COACHS_REQUESTS, *_THE_COACHS_REVIEWS),
    (*_THE_SETTINGS, "TUB_FEATURE_REQUESTS", "TUB_REVIEWS"),
)
WITHOUT_REVIEWS = all_of_prods(
    (*_THE_TUBS, *_THE_TUBS_REQUESTS),
    (*_THE_COACHS, *_THE_COACHS_REQUESTS),
    (*_THE_SETTINGS, "TUB_FEATURE_REQUESTS"),
)
HALF_OF_REVIEWS = all_of_prods(
    (*_THE_TUBS, *_THE_TUBS_REQUESTS, *_THE_TUBS_REVIEWS),
    (*_THE_COACHS, *_THE_COACHS_REQUESTS),
    (*_THE_SETTINGS, "TUB_FEATURE_REQUESTS", "TUB_REVIEWS"),
)
WITHOUT_REQUESTS = all_of_prods(_THE_TUBS, _THE_COACHS, _THE_SETTINGS)
HALF_OF_REQUESTS = all_of_prods((*_THE_TUBS, *_THE_TUBS_REQUESTS), _THE_COACHS, _THE_SETTINGS)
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
        envs = self.checkout / "infrastructure" / "envs"
        for directory in (self.stubs, self.tmp, envs / "dev", envs / "prod"):
            directory.mkdir(parents=True)
        for file in (USER_POOL, THE_TUBS_STATEMENTS, THE_ACTIVITY_TABLE, THE_WORKERS_KEYS):
            (self.checkout / file).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO_ROOT / file, self.checkout / file)
        (self.checkout / PARAMETERS).write_text("  value_wo_version = 1\n")
        for environment in ("dev", "prod"):
            (envs / environment / "owner.auto.tfvars").write_text(THE_TUBS_NAMES + THE_WORKERS_IMAGE)
        self.saved = envs / "dev" / "cutting-access.tfplan"
        self.saved_for_prod = envs / "prod" / "cutting-access.tfplan"
        self.plan(THE_KEY)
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

    assert "OK: the three changes expected and no other." in said
    assert stat.S_IMODE(world.saved.stat().st_mode) == 0o600
    [text] = world.tmp.iterdir()
    assert stat.S_IMODE(text.stat().st_mode) == 0o600
    assert not list(world.checkout.rglob("*.json"))


def without(changes: dict[str, dict[str, object]], address: str) -> dict[str, dict[str, object]]:
    assert address in changes
    return {name: change for name, change in changes.items() if name != address}


@pytest.mark.parametrize(
    ("changes", "whose"),
    [
        (ALL_OF_PRODS, "It holds v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32."),
        (WITHOUT_REVIEWS, "It holds v1-e42-t29, v1-e42-t30 and v1-e42-t31, and not v1-e42-t32."),
        (WITHOUT_REQUESTS, "It holds v1-e42-t29 and v1-e42-t30, and not v1-e42-t31 or v1-e42-t32."),
    ],
    ids=["with-reviews", "with-feature-requests", "without"],
)
def test_prods_one_plan_is_kept_and_named_for_the_tasks_whose_changes_it_holds(
    world: World, changes: dict[str, dict[str, object]], whose: str
) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=world.checkout, check=True)
    world.plan(changes)

    said = world.run("cutting_access_plan prod")

    assert f"OK: the ten changes expected and no other. {whose}" in said
    assert world.saved_for_prod.exists()
    assert not world.saved.exists()


def test_prod_is_not_planned_from_a_main_whose_tub_may_still_delete_a_cut(world: World) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=world.checkout, check=True)
    world.plan(ALL_OF_PRODS)
    (world.checkout / THE_TUBS_STATEMENTS).write_text('sid = "DeleteACutJob"')

    said = world.run("cutting_access_plan prod")

    assert "STOP: this main does not hold v1-e42-t23" in said
    assert world.calls == []


def test_an_older_main_without_the_table_of_use_is_sent_to_its_own_copy_of_the_plan(world: World) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=world.checkout, check=True)
    (world.checkout / THE_ACTIVITY_TABLE).unlink()

    assert "STOP: this main does not hold v1-e42-t30" in world.run("cutting_access_plan prod")
    assert world.calls == []


THE_ROLE = "module.tub_cut.aws_iam_role_policy.worker"
THE_TUBS_ROLE = _MODULE + "aws_iam_role_policy.function"
THE_TUB_REDEPLOYED = {
    _MODULE + "aws_lambda_function.pilot": {
        "actions": ["update"],
        "before": {"environment": _settings(), "image_uri": 1},
        "after": {"environment": _settings("TUB_CUT_TABLE"), "image_uri": 2},
    }
}


@pytest.mark.parametrize(
    ("environment", "changes"),
    [
        ("dev", without(THE_KEY, THE_ROLE)),
        ("dev", THE_KEY | {_MODULE + "aws_ssm_parameter.cookie_keys": COOKIE_KEYS}),
        ("dev", ALL_OF_PRODS),
        ("dev", THE_KEY | THE_NINETY_DAYS),
        ("dev", {}),
        ("prod", without(ALL_OF_PRODS, THE_TUBS_ROLE)),
        ("prod", ALL_OF_PRODS | {_MODULE + "aws_ssm_parameter.cookie_keys": COOKIE_KEYS}),
        ("prod", ALL_OF_PRODS | THE_TUB_REDEPLOYED),
        ("prod", HALF_OF_REQUESTS),
        ("prod", HALF_OF_REVIEWS),
        ("prod", THE_COACHS_PERMISSIONS | THE_KEY),
        ("prod", THE_COACHS_PERMISSIONS | THE_KEY | THE_NINETY_DAYS),
        ("prod", THE_KEY),
        ("prod", THE_COACHS_PERMISSIONS),
        ("prod", {}),
    ],
    ids=[
        "dev-one-missing",
        "dev-one-extra",
        "dev-with-prods-list",
        "dev-the-key-and-the-ninety-days",
        "dev-nothing",
        "prod-one-of-ten-missing",
        "prod-one-extra",
        "prod-the-tubs-image-too",
        "prod-half-of-feature-requests",
        "prod-half-of-reviews",
        "prod-without-the-ninety-days",
        "prod-the-nine-before-the-table-of-use",
        "prod-the-key-alone",
        "prod-the-coachs-permissions-alone",
        "prod-nothing",
    ],
)
def test_any_other_plan_stops_and_is_not_kept(
    world: World, environment: str, changes: dict[str, dict[str, object]]
) -> None:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=world.checkout, check=True)
    world.plan(changes)

    said = world.run(f"cutting_access_plan {environment}")

    assert "STOP: this is not the plan expected" in said
    assert "OK:" not in said
    assert not world.saved.exists()
    assert not world.saved_for_prod.exists()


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
        (THE_WORKERS_KEYS, "", "does not hold v1-e42-t14"),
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
