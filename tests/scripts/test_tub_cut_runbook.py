"""The cut worker's runbook: its order, its Wednesday refusals and what it never touches (`v1-e42-t08`, ac5).

`docs/runbooks/cut-worker.md` is what the operator pastes, for dev and then prod. Its blocks are read out
of it here, and those that change something are run with every tool stubbed: on a Wednesday none may reach
Terraform or AWS, and on another day each must do what its step says.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from textwrap import dedent
from typing import Any

import boto3
import pytest
from moto import mock_aws
from tests.scripts.stub_calls import clear_calls, read_calls, write_stub

from debate_core.application.budget import budget_day
from debate_core.integrations.cut_jobs.tub_activity import DynamoDbUsageCounts

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = REPO_ROOT / "docs" / "runbooks" / "cut-worker.md"
DIGEST = "sha256:" + "ab" * 32
TUESDAY, WEDNESDAY = "2", "3"
PILOT_LINES = 'evidence_search_deployer_user_names = ["x"]\nevidence_search_accounts_user_names = ["x"]\n'


def blocks() -> list[str]:
    return re.findall(r"^```bash\n(.*?)^```$", RUNBOOK.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)


def first(environment: str, *words: str) -> int:
    """Where the first block for `environment` that holds every one of `words` is."""
    for number, block in enumerate(blocks()):
        if all(word in block for word in (*words, environment)):
            return number
    raise AssertionError(f"no block for {environment} holds {words}")


def order(environment: str) -> list[int]:
    return [
        first(environment, "plan -input=false", "-out=cut-worker.tfplan"),
        first(environment, "apply -input=false cut-worker.tfplan"),
        first(environment, f"store_cut_worker_key {environment} openalex-key"),
        first(environment, f"store_cut_worker_key {environment} api-data-gov-key"),
        first(environment, f"tub_cut_deploy.sh {environment} --dry-run"),
        first(environment, f"tub_cut_deploy.sh {environment}\n"),
        first(environment, "DIGEST=", f"envs/{environment}/owner.auto.tfvars"),
        first(environment, "plan -input=false", "-out=cut-worker-function.tfplan"),
        first(environment, "apply -input=false cut-worker-function.tfplan"),
        first(environment, f"tub_cut_deploy.sh {environment} --read-back"),
    ]


def test_the_runbook_gives_the_order_for_dev_and_then_for_prod() -> None:
    dev, prod = order("dev"), order("prod")

    assert dev == sorted(dev)
    assert prod == sorted(prod)
    assert dev[-1] < prod[0]


def test_the_runbook_says_first_that_no_step_redeploys_the_tub() -> None:
    after_the_title = RUNBOOK.read_text(encoding="utf-8").split("\n# ", 1)[1].split("\n\n")[1]

    assert after_the_title.startswith("**No step here redeploys the tub's own function")


def test_no_block_deploys_or_updates_the_tubs_own_function() -> None:
    for block in blocks():
        assert "scripts/tub_deploy.sh" not in block
        assert not re.search(r"--function-name debate-(dev|prod)-tub(?!-cut)", block)
        assert not re.search(r"--repository-name debate-(dev|prod)-tub(?!-cut)", block)


def test_no_block_applies_without_a_plan_somebody_has_read() -> None:
    applies = [block for block in blocks() if re.search(r"terraform\b.* apply\b", block)]

    assert len(applies) == 7
    for block in applies:
        assert re.search(
            r"apply -input=false (cut-worker(-function)?|cutting-access|ninety-days|site-use)\.tfplan",
            block,
        )
        assert " plan -" not in block


@pytest.fixture
def pasted(tmp_path: Path) -> Pasted:
    return Pasted(tmp_path)


class Pasted:
    """One block, pasted into a shell whose `terraform`, `aws` and `date` are stubs."""

    def __init__(self, root: Path) -> None:
        self.checkout = root / "checkout"
        self.stubs = root / "stubs"
        self.stubs.mkdir()
        self.call_dir = root / "calls"
        for environment in ("dev", "prod"):
            directory = self.checkout / "infrastructure" / "envs" / environment
            directory.mkdir(parents=True)
            (directory / "tub_cut.tf").touch()
            for name in ("cut-worker", "cut-worker-function"):
                (directory / f"{name}.tfplan").touch()
            self.tfvars(environment).write_text(PILOT_LINES, encoding="utf-8")
        (self.checkout / "scripts").mkdir()
        write_stub(self.checkout / "scripts", "tub_cut_deploy.sh", "")
        write_stub(self.stubs, "terraform", "")
        write_stub(self.stubs, "aws", "echo 111122223333\n")
        self.calls: list[list[str]] = []

    def tfvars(self, environment: str) -> Path:
        return self.checkout / "infrastructure" / "envs" / environment / "owner.auto.tfvars"

    def run(self, block: str, *, weekday: str = TUESDAY, **environment: str) -> str:
        (self.stubs / "date").write_text(
            f'#!/bin/bash\n[ "$TZ" = America/Chicago ] && echo {weekday}\n', encoding="utf-8"
        )
        (self.stubs / "date").chmod(0o755)
        clear_calls(self.call_dir)
        bash = shutil.which("bash")
        assert bash
        completed = subprocess.run(
            [bash, "-c", block],
            capture_output=True,
            text=True,
            cwd=self.checkout,
            env={
                "PATH": f"{self.stubs}:/usr/bin:/bin",
                "WT": str(self.checkout),
                "MAIN_WT": str(self.checkout),
                "STUB_CALL_DIR": str(self.call_dir),
                **environment,
            },
            timeout=30,
        )
        self.calls = [call for call in read_calls(self.call_dir) if call[0] != "date"]
        return completed.stdout + completed.stderr


DEFINES_AN_APPLY = ("cutting_access_apply() (", "ninety_days_apply() (", "site_use_apply() (")


def changing_blocks() -> list[str]:
    """The blocks that apply, or point the function at another image, without the deploy script's refusal.

    The three that only define a function are tested by running it: `cutting_access_apply` in
    `tests/docs/test_cutting_access_runbook.py`, and `ninety_days_apply` and `site_use_apply` below.
    """
    return [
        block
        for block in blocks()
        if re.search(r"terraform\b.* apply\b|update-function-code", block)
        and not block.startswith(DEFINES_AN_APPLY)
    ]


def test_the_runbooks_changing_blocks_are_the_four_applies_and_the_rollback() -> None:
    assert len(changing_blocks()) == 5


@pytest.mark.parametrize("number", range(5))
def test_a_block_that_changes_something_stops_on_a_wednesday(pasted: Pasted, number: int) -> None:
    block = changing_blocks()[number]

    said = pasted.run(block, weekday=WEDNESDAY)

    assert "STOP: it is Wednesday" in said
    assert pasted.calls == []
    pasted.run(block, weekday=TUESDAY)
    assert pasted.calls != []


def test_a_key_is_not_stored_on_a_wednesday(pasted: Pasted) -> None:
    [store] = [block for block in blocks() if block.startswith("store_cut_worker_key() {")]

    said = pasted.run(f"{store}\nstore_cut_worker_key dev openalex-key", weekday=WEDNESDAY)

    assert "STOP: it is Wednesday" in said
    assert pasted.calls == []


THE_WORKERS_KEY = "sk-ant-" + "made-up-for-a-test"
THE_COMMAND_LINES_KEY = "sk-ant-" + "the-command-lines-own"


@pytest.mark.parametrize(
    ("typed", "name", "says"),
    [
        (THE_WORKERS_KEY, "anthropic-key", ""),
        ("another-services-key", "anthropic-key", "STOP: a Claude Console key starts with"),
        (THE_COMMAND_LINES_KEY, "anthropic-key", "STOP: that is the command line's key"),
        ("another-services-key", "openalex-key", ""),
    ],
    ids=["the-workers-own", "another-services", "the-command-lines", "a-search-key"],
)
@pytest.mark.parametrize("held_in", ["dev.env", "prod.env"])
def test_the_workers_claude_key_is_a_claude_key_and_not_the_command_lines(
    pasted: Pasted, tmp_path: Path, typed: str, name: str, says: str, held_in: str
) -> None:
    [store] = [block for block in blocks() if block.startswith("store_cut_worker_key() {")]
    (tmp_path / ".debate-research").mkdir()
    (tmp_path / ".debate-research" / held_in).write_text(f"A_KEY={THE_COMMAND_LINES_KEY}\n", encoding="utf-8")
    (tmp_path / "typed").write_text(f"{typed}\n", encoding="utf-8")
    (tmp_path / "files").mkdir()

    said = pasted.run(
        f"{store}\nstore_cut_worker_key dev {name}".replace("/dev/tty", str(tmp_path / "typed")),
        HOME=str(tmp_path),
        TMPDIR=str(tmp_path / "files"),
    )

    assert says in said
    assert ("STOP" in said, len(pasted.calls)) == (bool(says), 0 if says else 1), said
    assert typed not in said
    assert not any(typed in word for call in pasted.calls for word in call)
    assert not list((tmp_path / "files").iterdir())


def test_the_key_is_stored_after_its_limit_and_checked_from_the_worker() -> None:
    section = RUNBOOK.read_text(encoding="utf-8").split("\n## The Anthropic key", 1)[1].split("\n## ", 1)[0]
    for environment in ("dev", "prod"):
        steps = [
            section.index(words)
            for words in (
                f"cutting_access_plan {environment}\n",
                f"cutting_access_apply {environment}\n",
                f"`web-cuts-{environment}`, **Set limit**",
                f"store_cut_worker_key {environment} anthropic-key\n",
                f"tub_cut_deploy.sh {environment} --check-anthropic-key\n",
            )
        ]
        assert steps == sorted(steps)


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_an_apply_applies_the_saved_plan_of_its_own_environment(pasted: Pasted, environment: str) -> None:
    pasted.run(blocks()[order(environment)[1]])

    assert pasted.calls == [
        [
            "terraform",
            f"-chdir=infrastructure/envs/{environment}",
            "apply",
            "-input=false",
            "cut-worker.tfplan",
        ]
    ]


@pytest.mark.parametrize("override", ["DEBATE_ENV", "TF_VAR_tub_cut_image_digest", "TF_DATA_DIR"])
def test_a_plan_or_apply_stops_on_a_leftover_override(pasted: Pasted, override: str) -> None:
    for number in (0, 1, 7, 8):
        said = pasted.run(blocks()[order("dev")[number]], **{override: "x"})

        assert "STOP: a DEBATE_ or Terraform override" in said
        assert pasted.calls == []


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_digest_goes_in_once_and_the_plan_wants_it(pasted: Pasted, environment: str) -> None:
    put, plan = (blocks()[order(environment)[number]] for number in (6, 7))
    assert "does not hold the digest line once" in pasted.run(plan)

    assert "STOP: DIGEST is not" in pasted.run(put)
    assert pasted.tfvars(environment).read_text(encoding="utf-8") == PILOT_LINES
    named = re.sub(r"DIGEST='[^']*'", f"DIGEST='{DIGEST}'", put)
    assert f'tub_cut_image_digest = "{DIGEST}"' in pasted.run(named)
    assert "STOP: owner.auto.tfvars already names" in pasted.run(named)

    assert pasted.tfvars(environment).read_text(encoding="utf-8").count(DIGEST) == 1
    pasted.run(plan)
    assert [call[2] for call in pasted.calls][:2] == ["init", "plan"]


def test_a_plan_without_the_tubs_two_lines_stops(pasted: Pasted) -> None:
    pasted.tfvars("dev").write_text("", encoding="utf-8")

    assert "STOP: owner.auto.tfvars lacks the tub's two lines" in pasted.run(blocks()[order("dev")[0]])
    assert pasted.calls == []


# The 90 days and the permission taken away, in dev (`v1-e42-t23`, ac6) ----------------------------

THE_TUBS_ROLE = Path("infrastructure/modules/evidence_search/main.tf")
THE_BUCKET = Path("infrastructure/modules/tub_cut/result_bucket.tf")
THE_FUNCTIONS_ROLE = "module.evidence_search.aws_iam_role_policy.function"
THE_FILES_EXPIRY = "module.tub_cut.aws_s3_bucket_lifecycle_configuration.results"
PLANS = r"""
directory="${1#-chdir=}"
[ "$2" = plan ] && echo secret > "$directory/${5#-out=}" && echo 'Plan: some changes.'
[ "$2" = "${FAILS:-}" ] && exit 1
[ "$2" = show ] && cat plan.json
exit 0
"""


def function(name: str) -> str:
    """One function of the runbook, without the lines after it that call it."""
    [block] = [block for block in blocks() if block.startswith(f"{name}() (\n")]
    return block[: block.rindex("\n)\n") + 3]


@pytest.fixture
def keeping(pasted: Pasted) -> Pasted:
    """A checkout that holds this task, and a `terraform` whose plan is the two changes expected."""
    for file in (THE_TUBS_ROLE, THE_BUCKET):
        (pasted.checkout / file).parent.mkdir(parents=True)
        shutil.copy(REPO_ROOT / file, pasted.checkout / file)
    pasted.tfvars("dev").write_text(f'{PILOT_LINES}tub_cut_image_digest = "{DIGEST}"\n', encoding="utf-8")
    write_stub(pasted.stubs, "terraform", PLANS)
    will_change(pasted, {THE_FUNCTIONS_ROLE: "policy", THE_FILES_EXPIRY: "rule"})
    return pasted


def will_change(pasted: Pasted, attributes: dict[str, str]) -> None:
    """Each address with the one attribute that changes, or with none for a resource to be made."""
    changes = [
        {"address": address, "change": {"actions": ["update"], "before": {name: 1}, "after": {name: 2}}}
        if name
        else {"address": address, "change": {"actions": ["create"], "before": None, "after": {"name": 1}}}
        for address, name in attributes.items()
    ]
    (pasted.checkout / "plan.json").write_text(json.dumps({"resource_changes": changes}), encoding="utf-8")


def run_ninety_days(pasted: Pasted, step: str, **environment: str) -> tuple[str, bool]:
    """What one of the two functions says, and whether a saved plan is left."""
    here = f"{pasted.checkout}/"
    said = pasted.run(
        f"{function(f'ninety_days_{step}')}\nninety_days_{step}".replace("/tmp/", here), **environment
    )
    saved = pasted.checkout / "infrastructure" / "envs" / "dev" / "ninety-days.tfplan"
    return said, saved.exists()


def test_the_ninety_days_plan_is_kept_only_when_it_is_the_two_changes_and_is_applied_once(
    keeping: Pasted,
) -> None:
    said, saved = run_ninety_days(keeping, "plan")
    assert ("OK: the two changes expected and no other." in said, saved) == (True, True), said

    said, saved = run_ninety_days(keeping, "apply")
    assert ("OK: applied." in said, saved) == (True, False), said
    assert keeping.calls == [
        ["terraform", "-chdir=infrastructure/envs/dev", "apply", "-input=false", "ninety-days.tfplan"]
    ]
    assert "STOP: there is no saved plan" in run_ninety_days(keeping, "apply")[0]


@pytest.mark.parametrize(
    "attributes",
    [
        {THE_FUNCTIONS_ROLE: "policy"},
        {THE_FUNCTIONS_ROLE: "policy", THE_FILES_EXPIRY: "rule", "module.tub_cut.x": "policy"},
        {THE_FUNCTIONS_ROLE: "policy", THE_FILES_EXPIRY: "bucket"},
        {},
    ],
    ids=["one-missing", "one-too-many", "another-attribute", "nothing"],
)
def test_any_other_plan_for_the_ninety_days_stops_and_is_not_kept(
    keeping: Pasted, attributes: dict[str, str]
) -> None:
    will_change(keeping, attributes)

    said, saved = run_ninety_days(keeping, "plan")

    assert "STOP: this is not the plan expected" in said
    assert ("OK:" in said, saved) == (False, False)


@pytest.mark.parametrize("fails", ["plan", "show"])
def test_a_ninety_days_plan_that_fails_leaves_no_saved_plan(keeping: Pasted, fails: str) -> None:
    said, saved = run_ninety_days(keeping, "plan", FAILS=fails)

    assert ("STOP: the " in said, "OK:" in said, saved) == (True, False, False), said


def test_the_ninety_days_blocks_reach_no_terraform_when_they_should_not(keeping: Pasted) -> None:
    for step in ("plan", "apply"):
        (keeping.checkout / "infrastructure" / "envs" / "dev" / "ninety-days.tfplan").touch()
        said = run_ninety_days(keeping, step, TF_VAR_environment="prod")[0]
        assert ("STOP: a DEBATE_ or Terraform override" in said, keeping.calls) == (True, [])


@pytest.mark.parametrize(
    ("file", "text"),
    [(THE_TUBS_ROLE, 'sid = "DeleteACutJob"'), (THE_BUCKET, 'id = "erase-results-after-seven-days"')],
    ids=["the-tub-still-deletes", "seven-days"],
)
def test_a_checkout_with_half_of_the_ninety_days_is_refused_before_a_plan(
    keeping: Pasted, file: Path, text: str
) -> None:
    (keeping.checkout / file).write_text(text, encoding="utf-8")

    assert "STOP: this checkout does not hold v1-e42-t23" in run_ninety_days(keeping, "plan")[0]
    assert keeping.calls == []


@pytest.mark.parametrize("step", ["plan", "apply"])
def test_the_ninety_days_blocks_stop_on_a_wednesday(keeping: Pasted, step: str) -> None:
    said = keeping.run(f"{function(f'ninety_days_{step}')}\nninety_days_{step}", weekday=WEDNESDAY)

    assert ("STOP: it is Wednesday" in said, keeping.calls) == (True, [])


# The table of how the site is used (`v1-e42-t30`, ac7), and what shares its plan: prod's read of dev
# (`v1-e42-t29`), debaters' feature requests (`v1-e42-t31`) and their reviews (`v1-e42-t32`) -------------

THE_ACTIVITY_TABLE = Path("infrastructure/modules/evidence_search/activity_table.tf")
THE_TABLE = "module.evidence_search.aws_dynamodb_table.activity"
THE_ACCOUNTS = "module.evidence_search.aws_ssoadmin_permission_set"
THE_FUNCTION = "module.evidence_search.aws_lambda_function.pilot"
THE_COACHS_POLICY = f"{THE_ACCOUNTS}_inline_policy.accounts[0]"
Given = dict[str, list[str]]
"""By address, what a plan adds there: the names of statements, or of the function's settings."""
READ_OF_DEV: Given = {THE_FUNCTIONS_ROLE: ["ReadDevsTeamTotalsOnly"], THE_FUNCTION: ["TUB_CUT_DEV_TABLE"]}
COUNTS_OF_USE: Given = {
    THE_FUNCTIONS_ROLE: ["CountHowTheSiteIsUsedAndReadTheCounts"],
    THE_COACHS_POLICY: ["EraseARemovedAccountsCountsOfUse"],
    THE_FUNCTION: ["TUB_ACTIVITY_TABLE"],
}
FEATURE_REQUESTS: Given = {
    THE_FUNCTIONS_ROLE: [
        "KeepListMarkAndDeleteFeatureRequests",
        "KeepWhatFindsAnAccountsFeatureRequests",
        "CountADebatersFeatureRequestsOfADay",
    ],
    THE_COACHS_POLICY: [
        "FindARemovedAccountsFeatureRequests",
        "EraseARemovedAccountsFeatureRequests",
        "RefuseARemovedAccountsFeatureRequests",
    ],
    THE_FUNCTION: ["TUB_FEATURE_REQUESTS"],
}
REVIEWS: Given = {
    THE_FUNCTIONS_ROLE: [
        "KeepListAndDeleteReviews",
        "KeepWhatFindsAnAccountsReviews",
        "AskADebaterForAReviewOnlyOnceInThirtyDays",
    ],
    THE_COACHS_POLICY: [
        "FindARemovedAccountsReviews",
        "EraseARemovedAccountsReviews",
        "RefuseARemovedAccountsReviews",
    ],
    THE_FUNCTION: ["TUB_REVIEWS"],
}


def a_plan(*tasks: Given, table: bool, was_there: str = "as it was", memory: int = 2048) -> dict[str, Any]:
    """A saved plan's JSON: the four changes every one of these tasks makes, with what each adds.

    `memory` is what the function gets, which had 2,048 MB (`v1-e39-t44`)."""

    def policy(address: str, given: tuple[Given, ...], what: str) -> str:
        names = [name for task in given for name in task.get(address, [])]
        there = {"Sid": "WasThere", "Resource": what}
        return json.dumps({"Statement": [there, *({"Sid": name} for name in names)]})

    def settings(given: tuple[Given, ...]) -> list[dict[str, dict[str, str]]]:
        names = ["WAS_THERE", *(name for task in given for name in task.get(THE_FUNCTION, []))]
        return [{"variables": dict.fromkeys(names, "x")}]

    changes: dict[str, dict[str, Any]] = {
        address: {
            "actions": ["update"],
            "before": {attribute: policy(address, (), "as it was")},
            "after": {attribute: policy(address, tasks, was_there)},
        }
        for address, attribute in ((THE_FUNCTIONS_ROLE, "policy"), (THE_COACHS_POLICY, "inline_policy"))
    }
    changes[THE_FUNCTION] = {
        "actions": ["update"],
        "before": {"environment": settings(()), "memory_size": 2048},
        "after": {"environment": settings(tasks), "memory_size": memory},
    }
    changes[f"{THE_ACCOUNTS}.accounts[0]"] = {
        "actions": ["update"],
        "before": {"description": 1},
        "after": {"description": 2},
    }
    if table:
        changes[THE_TABLE] = {"actions": ["create"], "before": None, "after": {"name": "x"}}
    return {"resource_changes": [{"address": name, "change": change} for name, change in changes.items()]}


def will_be(pasted: Pasted, plan: dict[str, Any]) -> None:
    (pasted.checkout / "plan.json").write_text(json.dumps(plan), encoding="utf-8")


@pytest.fixture
def main_checkout(keeping: Pasted) -> Pasted:
    """The same checkout on `main`, with prod's settings and the plan either environment expects."""
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=keeping.checkout, check=True)
    shutil.copy(keeping.tfvars("dev"), keeping.tfvars("prod"))
    shutil.copy(REPO_ROOT / THE_ACTIVITY_TABLE, keeping.checkout / THE_ACTIVITY_TABLE)
    will_be(keeping, a_plan(COUNTS_OF_USE, table=True))
    return keeping


def run_site_use(pasted: Pasted, step: str, environment: str, **settings: str) -> tuple[str, bool]:
    """What one of the two functions says, and whether a saved plan is left."""
    name = f"site_use_{step}"
    command = f"{function(name)}\n{name} {environment}".replace("/tmp/", f"{pasted.checkout}/")
    said = pasted.run(command, **settings)
    return said, (pasted.checkout / f"infrastructure/envs/{environment}/site-use.tfplan").exists()


@pytest.mark.parametrize("environment", ["dev", "prod"])
@pytest.mark.parametrize(
    ("tasks", "table", "says"),
    [
        ([COUNTS_OF_USE], True, "five changes expected and no other. This plan is for v1-e42-t30 alone."),
        ([FEATURE_REQUESTS], False, "four changes expected and no other. This plan is for v1-e42-t31 alone."),
        (
            [COUNTS_OF_USE, FEATURE_REQUESTS],
            True,
            "five changes expected and no other. This plan is for v1-e42-t30 and v1-e42-t31 together.",
        ),
        ([REVIEWS], False, "four changes expected and no other. This plan is for v1-e42-t32 alone."),
        (
            [FEATURE_REQUESTS, REVIEWS],
            False,
            "four changes expected and no other. This plan is for v1-e42-t31 and v1-e42-t32 together.",
        ),
        (
            [COUNTS_OF_USE, FEATURE_REQUESTS, REVIEWS],
            True,
            "five changes expected and no other. "
            "This plan is for v1-e42-t30, v1-e42-t31 and v1-e42-t32 together.",
        ),
    ],
    ids=["the-counts", "feature-requests", "both", "reviews", "requests-and-reviews", "all-three"],
)
def test_the_plan_is_named_for_every_task_it_holds_and_applied_once(
    main_checkout: Pasted, environment: str, tasks: list[Given], table: bool, says: str
) -> None:
    """The counts' plan and the plan of both change the same five resources: only this line tells them
    apart (`v1-e42-t31`, ruling 8)."""
    will_be(main_checkout, a_plan(*tasks, table=table))

    said, saved = run_site_use(main_checkout, "plan", environment)
    assert (f"OK: the {says}" in said, saved) == (True, True), said

    said, saved = run_site_use(main_checkout, "apply", environment)
    assert ("OK: applied." in said, saved) == (True, False), said
    root = f"-chdir=infrastructure/envs/{environment}"
    assert main_checkout.calls == [["terraform", root, "apply", "-input=false", "site-use.tfplan"]]
    assert "STOP: there is no saved plan" in run_site_use(main_checkout, "apply", environment)[0]


@pytest.mark.parametrize(
    ("later", "says"),
    [
        ([FEATURE_REQUESTS], "v1-e42-t29, v1-e42-t30 and v1-e42-t31 together."),
        ([FEATURE_REQUESTS, REVIEWS], "v1-e42-t29, v1-e42-t30, v1-e42-t31 and v1-e42-t32 together."),
    ],
    ids=["feature-requests", "reviews-too"],
)
def test_only_prods_plan_may_hold_the_read_of_dev(
    main_checkout: Pasted, later: list[Given], says: str
) -> None:
    will_be(main_checkout, a_plan(READ_OF_DEV, COUNTS_OF_USE, *later, table=True))

    said, saved = run_site_use(main_checkout, "plan", "prod")
    assert (f"This plan is for {says}" in said, saved) == (True, True), said

    said, saved = run_site_use(main_checkout, "plan", "dev")
    assert ("STOP: this is not the plan expected" in said, saved) == (True, False)


MEMORY_ALONE: dict[str, Any] = {
    "resource_changes": [
        {
            "address": THE_FUNCTION,
            "change": {
                "actions": ["update"],
                "before": {"memory_size": 2048},
                "after": {"memory_size": 4096},
            },
        }
    ]
}


@pytest.mark.parametrize("environment", ["dev", "prod"])
@pytest.mark.parametrize(
    ("plan", "says"),
    [
        (a_plan(REVIEWS, table=False, memory=4096), "v1-e42-t32 and v1-e39-t44."),
        (
            a_plan(COUNTS_OF_USE, FEATURE_REQUESTS, REVIEWS, table=True, memory=4096),
            "v1-e42-t30, v1-e42-t31 and v1-e42-t32 and v1-e39-t44.",
        ),
        (MEMORY_ALONE, "v1-e39-t44 alone."),
    ],
    ids=["with-reviews", "with-all-three", "alone"],
)
def test_the_functions_new_memory_goes_along_and_is_named(
    main_checkout: Pasted, environment: str, plan: dict[str, Any], says: str
) -> None:
    will_be(main_checkout, plan)

    said, saved = run_site_use(main_checkout, "plan", environment)

    assert (f"This plan is for {says}" in said, saved) == (True, True), said


def run_cutting_access(pasted: Pasted, later: list[Given], memory: int) -> tuple[str, bool]:
    """What prod's first plan says when it holds the nine changes, `later` and this much memory."""
    modules = Path("infrastructure/modules")
    for path in ("evidence_search/user_pool.tf", "evidence_search/parameters.tf", "tub_cut/parameters.tf"):
        (pasted.checkout / modules / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(REPO_ROOT / modules / path, pasted.checkout / modules / path)
    shutil.copy(
        REPO_ROOT / modules / "evidence_search/main.tf", pasted.checkout / modules / "evidence_search/main.tf"
    )
    plan = a_plan(READ_OF_DEV, COUNTS_OF_USE, *later, table=True, memory=memory)
    for address, attribute in (
        ("module.evidence_search.aws_cognito_user_group.card_cutting", None),
        ('module.tub_cut.aws_ssm_parameter.provider_key["anthropic-key"]', None),
        ("module.tub_cut.aws_iam_role_policy.worker", "policy"),
        ("module.tub_cut.aws_lambda_function.worker[0]", "environment"),
        ("module.tub_cut.aws_s3_bucket_lifecycle_configuration.results", "rule"),
    ):
        change = (
            {"actions": ["create"], "before": None, "after": {"name": "x"}}
            if attribute is None
            else {"actions": ["update"], "before": {attribute: "a"}, "after": {attribute: "b"}}
        )
        plan["resource_changes"].append({"address": address, "change": change})
    will_be(pasted, plan)
    command = f"{function('cutting_access_plan')}\ncutting_access_plan prod".replace(
        "/tmp/", f"{pasted.checkout}/"
    )
    said = pasted.run(command)
    return said, (pasted.checkout / "infrastructure/envs/prod/cutting-access.tfplan").exists()


@pytest.mark.parametrize(
    ("memory", "ends"),
    [(2048, "and v1-e42-t32. Send"), (4096, "and v1-e42-t32. It holds v1-e39-t44's memory too. Send")],
)
def test_prods_first_plan_may_hold_the_functions_new_memory(
    main_checkout: Pasted, memory: int, ends: str
) -> None:
    said, saved = run_cutting_access(main_checkout, [FEATURE_REQUESTS, REVIEWS], memory)

    assert ("OK: the ten changes expected" in said, ends in said, saved) == (True, True, True), said


def test_prods_first_plan_with_any_other_memory_is_not_kept(main_checkout: Pasted) -> None:
    said, saved = run_cutting_access(main_checkout, [FEATURE_REQUESTS, REVIEWS], 3008)

    assert ("STOP: this is not the plan expected" in said, saved) == (True, False), said


def test_every_name_the_plans_are_told_apart_by_is_in_the_infrastructure() -> None:
    module = REPO_ROOT / "infrastructure" / "modules" / "evidence_search"
    code = "".join(path.read_text(encoding="utf-8") for path in module.glob("*.tf"))

    for task in (READ_OF_DEV, COUNTS_OF_USE, FEATURE_REQUESTS, REVIEWS):
        for name in (name for names in task.values() for name in names):
            assert re.search(rf"\b{name}\b", code), name
            assert f'"{name}"' in function("site_use_plan")
            assert f'"{name}"' in function("cutting_access_plan")
    megabytes = re.search(r"^ +function_memory_mb += (\d+)$", code, re.MULTILINE)
    assert megabytes is not None
    for name in ("site_use_plan", "cutting_access_plan"):
        assert f'["memory_size {megabytes[1]}"]' in function(name)


HALF: Given = {THE_FUNCTIONS_ROLE: FEATURE_REQUESTS[THE_FUNCTIONS_ROLE]}
HALF_OF_REVIEWS: Given = {name: REVIEWS[name] for name in (THE_FUNCTIONS_ROLE, THE_FUNCTION)}
A_SCAN: Given = {THE_FUNCTIONS_ROLE: ["ScanTheTable"]}
THE_WORKERS_ROLE = {
    "address": "module.tub_cut.aws_iam_role_policy.worker",
    "change": {"actions": ["update"], "before": {"policy": "{}"}, "after": {"policy": "{ }"}},
}


@pytest.mark.parametrize(
    "plan",
    [
        {
            "resource_changes": [
                *a_plan(COUNTS_OF_USE, table=True)["resource_changes"],
                THE_WORKERS_ROLE,
            ]
        },
        a_plan(COUNTS_OF_USE, table=False),
        a_plan(FEATURE_REQUESTS, table=True),
        a_plan(COUNTS_OF_USE, HALF, table=True),
        a_plan(FEATURE_REQUESTS, A_SCAN, table=False),
        a_plan(FEATURE_REQUESTS, table=False, was_there="*"),
        a_plan(FEATURE_REQUESTS, HALF_OF_REVIEWS, table=False),
        a_plan(REVIEWS, A_SCAN, table=False),
        a_plan(REVIEWS, table=False, was_there="*"),
        a_plan(REVIEWS, table=True),
        a_plan(REVIEWS, table=False, memory=3008),
        a_plan(table=False),
        {"resource_changes": []},
    ],
    ids=[
        "the-cut-workers-role-too",
        "the-counts-without-the-table",
        "feature-requests-with-a-new-table",
        "half-of-feature-requests",
        "a-permission-of-neither",
        "a-statement-that-was-there-changed",
        "half-of-reviews",
        "reviews-and-a-permission-of-no-task",
        "reviews-and-a-statement-that-was-there-changed",
        "reviews-with-a-new-table",
        "another-size-of-memory",
        "nothing-given",
        "nothing",
    ],
)
def test_any_other_plan_for_the_table_of_use_is_not_kept(main_checkout: Pasted, plan: dict[str, Any]) -> None:
    will_be(main_checkout, plan)

    said, saved = run_site_use(main_checkout, "plan", "prod")

    assert ("STOP: this is not the plan expected" in said, "OK:" in said, saved) == (True, False, False)


@pytest.mark.parametrize("step", ["plan", "apply"])
def test_the_table_of_use_reaches_no_terraform_when_it_should_not(main_checkout: Pasted, step: str) -> None:
    (main_checkout.checkout / "infrastructure/envs/prod/site-use.tfplan").touch()

    assert "STOP: it is Wednesday" in run_site_use(main_checkout, step, "prod", weekday=WEDNESDAY)[0]
    assert main_checkout.calls == []
    assert "Terraform override" in run_site_use(main_checkout, step, "prod", TF_VAR_environment="dev")[0]
    assert main_checkout.calls == []
    subprocess.run(["git", "checkout", "-q", "-b", "dev"], cwd=main_checkout.checkout, check=True)
    assert "from a main worktree" in run_site_use(main_checkout, step, "prod")[0]
    assert main_checkout.calls == []


def test_a_checkout_without_the_table_of_use_is_refused_before_a_plan(main_checkout: Pasted) -> None:
    (main_checkout.checkout / THE_ACTIVITY_TABLE).unlink()

    assert "STOP: this checkout does not hold v1-e42-t30" in run_site_use(main_checkout, "plan", "dev")[0]
    assert main_checkout.calls == []


def test_the_dev_checks_two_earlier_days_are_days_of_use_of_the_made_up_debater_alone(
    pasted: Pasted,
) -> None:
    """`v1-e42-t32`: a debater is asked after three different days, and the check takes ten minutes. What the
    block writes has to be what the tub counts."""
    write_stub(pasted.stubs, "aws", 'case "$*" in *" query "*) echo "$FOUND" ;; esac\n')
    name = "two_earlier_days_in_dev"
    [inside_a_step] = re.findall(
        rf"^   {name}\(\) \(\n.*?^   \)\n", RUNBOOK.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL
    )
    give = f"{dedent(inside_a_step)}{name}"

    said = pasted.run(f"{give} debater.trial", FOUND="a-made-up-account")

    _, *puts = pasted.calls
    items = [json.loads(call[call.index("--item") + 1]) for call in puts]
    assert "OK: debater.trial has two earlier days of use" in said
    with mock_aws():
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.create_table(
            TableName="activity",
            BillingMode="PAY_PER_REQUEST",
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[{"AttributeName": name, "AttributeType": "S"} for name in ("pk", "sk")],
        )
        for item in items:
            client.put_item(TableName="activity", Item=item)
        today = budget_day(datetime.now(UTC))
        counts = DynamoDbUsageCounts(lambda: client, table="activity")
        assert counts.days_used("a-made-up-account", since=today - timedelta(days=3)) == 2
        assert {one.day for one in counts.days(since=today - timedelta(days=3))} == {
            today - timedelta(days=1),
            today - timedelta(days=2),
        }
    assert all("expires_at" in item for item in items)

    for who, found in (("a.student", "x"), ("debater.trial", ""), ("debater.trial", "one two")):
        assert "STOP:" in pasted.run(f"{give} {who}", FOUND=found)
        assert not any("put-item" in call for call in pasted.calls)


@pytest.mark.parametrize(
    ("row", "files", "says"),
    [("None", "0", "GONE:"), ("JOB#x", "2", "THERE:"), ("None", "1", "THERE:"), ("JOB#x", "0", "THERE:")],
)
def test_a_trial_cut_is_gone_only_when_its_row_and_both_files_are(
    pasted: Pasted, row: str, files: str, says: str
) -> None:
    write_stub(pasted.stubs, "aws", f'[ "$1" = dynamodb ] && echo "{row}" || echo {files}\n')
    look = f"{function('what_a_job_left_in_dev')}\nwhat_a_job_left_in_dev"

    assert pasted.run(f"{look} {'a' * 32}").startswith(says)
    [table, bucket] = pasted.calls
    assert "--projection-expression" in table, "the row holds what a student typed"
    assert f"jobs/{'a' * 32}/" in bucket
    assert "STOP: that is not a job id" in pasted.run(f"{look} put-the-job-id-here")
    write_stub(pasted.stubs, "aws", "exit 254\n")
    assert "STOP: the table could not be read" in pasted.run(f"{look} {'a' * 32}")


def commit_check(pasted: Pasted, environment: str, files: dict[str, str]) -> str:
    """What the runbook's check says of a worker built from a commit that holds just `files`."""
    for name, text in files.items():
        path = pasted.checkout / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    identity = ["-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false"]
    for words in (["init", "-q"], ["add", *files], [*identity, "commit", "-q", "-m", "a build"]):
        subprocess.run(["git", *words], cwd=pasted.checkout, check=True, capture_output=True)
    built = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=pasted.checkout, check=True, capture_output=True, text=True
    ).stdout.strip()
    write_stub(
        pasted.stubs,
        "aws",
        f'case "$*" in *get-function*) echo an.address/x@{DIGEST} ;; *) echo {built} ;; esac\n',
    )
    return pasted.run(f"{function('cut_worker_commit')}\ncut_worker_commit {environment}")


CORE = "packages/debate_core/src/debate_core"
SELECTION = f"{CORE}/application/card_selection.py"
JOINS_PASSAGES = {
    f"{CORE}/application/cut_jobs/spending.py": "",
    f"{CORE}/evidence/paragraph_edges.py": "def join_passages():\n",
}


@pytest.mark.parametrize(
    ("joins", "ends"),
    [(True, "OK: that commit holds v1-e09-t43"), (False, "STOP: that commit is older than v1-e09-t43")],
)
def test_a_deployed_worker_that_can_leave_text_out_does_not_pass_the_commit_check(
    pasted: Pasted, joins: bool, ends: str
) -> None:
    files = JOINS_PASSAGES if joins else {**JOINS_PASSAGES, f"{CORE}/evidence/paragraph_edges.py": ""}

    said = commit_check(pasted, "dev", files)

    assert "OK: that commit holds v1-e42-t03" in said
    assert ends in said


def pinned(select: str, typed: str) -> str:
    """The selector's own source with these two versions in it."""
    source = (REPO_ROOT / SELECTION).read_text(encoding="utf-8")
    for name, value in (
        (r"CARD_SELECT_VERSION: Final", f'"{select}"'),
        (r"CARD_SELECT_TYPED_VERSION: Final\[str \| None\]", typed),
    ):
        source, count = re.subn(rf"^({name}) = .*$", rf"\1 = {value}", source, flags=re.MULTILINE)
        assert count == 1
    return source


THE_CLASS_ROUTE = """routes:
  high_volume:
    model_id: a-reader
  complex_reasoning:
    model_id: the-class-model
"""
ITS_OWN_ROUTE = f"""{THE_CLASS_ROUTE}prompt_routes:
  card.markup:
    model_id: a-marker
  card.select:
    model_id: its-own-model
"""


@pytest.mark.parametrize(
    ("environment", "select", "typed", "routes", "selects", "ends"),
    [
        (
            "dev",
            "1.1.0",
            "None",
            THE_CLASS_ROUTE,
            "1.1.0 on the-class-model, and has no",
            "OK: the coach chose card.select 1.1.0",
        ),
        (
            "prod",
            "1.1.0",
            "None",
            THE_CLASS_ROUTE,
            "1.1.0 on the-class-model, and has no",
            "OK: the coach chose",
        ),
        (
            "dev",
            "1.0.0",
            "None",
            THE_CLASS_ROUTE,
            "1.0.0 on the-class-model, and has no",
            "NOT FOR STUDENTS:",
        ),
        ("prod", "1.0.0", "None", THE_CLASS_ROUTE, "1.0.0 on the-class-model, and has no", "STOP: "),
        ("prod", "1.1.0", '"9.0.0"', ITS_OWN_ROUTE, "1.1.0 on its-own-model, and with 9.0.0", "NEW VERSION:"),
        ("prod", "9.0.0", "None", ITS_OWN_ROUTE, "9.0.0 on its-own-model, and has no", "NEW VERSION:"),
        ("dev", "9.0.0", "None", "routes:\n", "", "STOP: what that commit selects with could not be read"),
    ],
    ids=[
        "the-coachs-choice-in-dev",
        "the-coachs-choice-in-prod",
        "an-older-version-in-dev",
        "an-older-version-in-prod",
        "a-typed-version-beside-it",
        "a-newer-version",
        "no-route",
    ],
)
def test_the_commit_check_says_what_the_deployed_worker_selects_with(
    pasted: Pasted, environment: str, select: str, typed: str, routes: str, selects: str, ends: str
) -> None:
    settings = (REPO_ROOT / "config" / "cut_worker.toml").read_text(encoding="utf-8")
    [routing_file] = re.findall(r'^routing_file = "(.+)"$', settings, re.MULTILINE)

    said = commit_check(
        pasted,
        environment,
        {
            **JOINS_PASSAGES,
            SELECTION: pinned(select, typed),
            "config/cut_worker.toml": settings,
            routing_file: routes,
        },
    )

    assert selects in said
    assert said.splitlines()[-1].startswith(ends)


CITES = f"{CORE}/application/cite_choice.py"
WORKER = "packages/debate_workers/src/debate_workers/container.py"


@pytest.mark.parametrize(
    ("version", "wired", "said_of_credentials"),
    [
        ('"9.1.0"', True, "It looks for an author's credentials with cite.choose 9.1.0"),
        ("None", True, "It asks no model for an author's credentials"),
        ('"9.1.0"', False, "It asks no model for an author's credentials"),
        (None, True, "STOP: which cite.choose that commit asks could not be read"),
    ],
    ids=["promoted", "none-promoted", "a-worker-from-before", "unreadable"],
)
def test_the_commit_check_names_the_deployed_workers_version_of_cite_choose(
    pasted: Pasted, version: str | None, wired: bool, said_of_credentials: str
) -> None:
    """`v1-e42-t10`. The PM is still sent the line about the selection, which stays last but one."""
    source = (REPO_ROOT / CITES).read_text(encoding="utf-8")
    name = "PROMOTED_CITE_CHOOSE_VERSION: Final[str | None]"
    lines = [line for line in source.splitlines() if not line.startswith(name)]
    assert len(lines) == len(source.splitlines()) - 1
    worker = (REPO_ROOT / WORKER).read_text(encoding="utf-8")

    said = commit_check(
        pasted,
        "dev",
        {
            **JOINS_PASSAGES,
            SELECTION: pinned("1.1.0", "None"),
            CITES: "\n".join([*lines, *([] if version is None else [f"{name} = {version}"]), ""]),
            WORKER: worker if wired else worker.replace("chooser=", "no_chooser="),
            "config/cut_worker.toml": 'routing_file = "config/routes.yaml"\n',
            "config/routes.yaml": THE_CLASS_ROUTE,
        },
    ).splitlines()

    if version is None:
        assert said[-1].startswith(said_of_credentials)
    else:
        assert said[-3] == said_of_credentials
        assert said[-2].startswith("It selects with card.select 1.1.0")
