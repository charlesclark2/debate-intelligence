"""`tub cutting` and `tub users remove` (`v1-e42-t09` ac3 and ac5), over the job table's stand-in.

The real commands, composition root and services run here. The job table and result bucket are the
in-memory ones, which answer to the DynamoDB store's own contract, and the pool and the audit log are small
stand-ins: what each adapter sends AWS is tested with it.

Every username, subject and sentence is synthetic.
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner, Result

import debate_core.integrations.cloudwatch_audit as cloudwatch_audit
import debate_core.integrations.cognito as cognito
import debate_core.integrations.cut_jobs as cut_jobs
from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJobEnd
from debate_core.application.errors import NotFound, StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.tub import DirectoryAccount
from debate_core.application.tub.audit import AuditRecord
from debate_core.testing.contracts.cut_job_store import ACCOUNT, OTHER_ACCOUNT, a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore

POOL = "us-east-1_SyntheticPool"
NAME = "debater.one"
DAY = datetime(2026, 12, 21, 18, 0, tzinfo=UTC)
SENTENCE = "Autonomous weapons lower the threshold for war"

REPO_ROOT = Path(__file__).resolve().parents[4]
SAYS_WHAT_THE_COACH_READS = (
    "docs/adr/0021-students-cut-a-card-on-the-tub.md",
    "docs/guides/evidence-search-accounts.md",
    "docs/runbooks/cut-worker.md",
    "infrastructure/modules/evidence_search/README.md",
    "infrastructure/modules/evidence_search/pilot_access.tf",
    "packages/debate_cli/src/debate_cli/commands/tub_cutting.py",
)

runner = CliRunner()


class Pool:
    """The pool's administrative API, with one student in it."""

    def __init__(self) -> None:
        self.accounts = {NAME: DirectoryAccount(NAME, ACCOUNT, frozenset({"student"}), True)}
        self.changes: list[str] = []
        self.failing = False

    def get(self, username: str) -> DirectoryAccount:
        if username not in self.accounts:
            raise NotFound("account", username)
        return self.accounts[username]

    def list_accounts(self) -> Sequence[DirectoryAccount]:
        if self.failing:
            raise StoreUnavailable("ListUsers", "the pool", "told to fail")
        return list(self.accounts.values())

    def sign_out_everywhere(self, username: str) -> None:
        self.changes.append("sign-out")

    def disable(self, username: str) -> None:
        self.changes.append("disable")

    def delete(self, username: str) -> None:
        self.changes.append("delete")
        del self.accounts[username]


class Pilot:
    """What the commands reach, and what they asked the composition root to reach it with."""

    def __init__(self) -> None:
        self.pool = Pool()
        self.jobs, self.results = InMemoryCutJobStore(), InMemoryCutResultStore()
        self.records: list[AuditRecord] = []
        self.reached: list[dict[str, Any]] = []

    def record(self, record: AuditRecord) -> None:
        self.records.append(record)

    def cut(
        self,
        job_id: str,
        *,
        owner: str = ACCOUNT,
        at: datetime = DAY,
        cost: int | None = 50_000,
        failure: CutFailure | None = None,
        past_limit: bool = False,
    ) -> None:
        """A finished cut; one that is still running when `cost` is None."""
        job = reserve(self.jobs, a_cut_job(job_id, owner=owner, created_at=at, past_limit=past_limit))
        self.jobs.claim(job_id, claim_id="c", now=at)
        if cost is not None:
            self.results.write(job_id, manifest=b"{}", document=b"PK")
            self.jobs.finish(job, claim_id="c", end=CutJobEnd(at=at, cost=CutCost(cost), failure=failure))


@pytest.fixture
def pilot(monkeypatch: pytest.MonkeyPatch) -> Pilot:
    made = Pilot()

    def reached(answer: object) -> Any:
        def build(*_client: object, **named: Any) -> object:
            made.reached.append({name: value for name, value in named.items() if name != "client"})
            return answer

        return build

    for module, client in (
        (cognito, "build_cognito_admin_client"),
        (cloudwatch_audit, "build_logs_client"),
        (cut_jobs, "build_dynamodb_client"),
        (cut_jobs, "build_result_bucket_client"),
    ):
        monkeypatch.setattr(module, client, reached(object()))
    monkeypatch.setattr(cognito, "CognitoAccountDirectory", reached(made.pool))
    monkeypatch.setattr(cloudwatch_audit, "CloudWatchAuditSink", reached(made))
    monkeypatch.setattr(cut_jobs, "DynamoDbCutJobStore", reached(made.jobs))
    monkeypatch.setattr(cut_jobs, "S3CutResultStore", reached(made.results))
    monkeypatch.delenv("TUB_USER_POOL_ID", raising=False)
    return made


def tub(*words: str, json_output: bool = True) -> Result:
    return runner.invoke(create_app(), [*(["--json"] if json_output else []), "tub", *words])


def data(result: Result) -> dict[str, Any]:
    assert result.exit_code == ExitCode.OK, result.output
    return json.loads(result.stdout)["data"]


# ------------------------------------------------------------------------------------------------
# The switch
# ------------------------------------------------------------------------------------------------


def test_cutting_is_off_until_it_is_turned_on_and_each_turn_is_recorded(pilot: Pilot) -> None:
    turns = (["status"], ["on", "--worker-checked"])
    said = [data(tub("cutting", *words, "--env", "dev"))["cutting"] for words in turns]
    assert (said, pilot.jobs.on) == (["off", "on"], True)

    said = [data(tub("cutting", *words, "--env", "dev"))["cutting"] for words in (["status"], ["off"])]
    assert (said, pilot.jobs.on) == (["on", "off"], False)

    assert [record.action.value for record in pilot.records] == ["cutting-turned-on", "cutting-turned-off"]


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_cutting_is_not_turned_on_until_the_coach_says_the_worker_was_checked(
    pilot: Pilot, environment: str
) -> None:
    result = tub("cutting", "on", "--env", environment, "--profile", "another profile")

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert (pilot.jobs.on, pilot.records, pilot.reached) == (False, [], [])
    message = json.loads(result.stdout)["error"]["message"]
    for part in (
        "nothing was changed",
        "docs/runbooks/cut-worker.md, 'Which commit the deployed worker is from'",
        "v1-e42-t03",
        "v1-e09-t43",
        "In prod, or before any student has cutting, it must also select as v1-e42-t11 requires, "
        "never with card.select 1.1.0",
    ):
        assert part in message
    assert message.endswith(
        f"debate-research tub cutting on --env {environment} --profile 'another profile' --worker-checked"
    )


def test_no_text_says_that_the_coachs_credentials_cannot_read_a_cut() -> None:
    """The commands never read one, but a delete written by hand could return one (ADR-0021)."""
    claims = re.compile(
        r"(read no|reads no|not read a|not read any) (job|cut|sentence)|tallies but no sentence",
        re.IGNORECASE,
    )
    texts = {
        name: " ".join((REPO_ROOT / name).read_text("utf-8").split()) for name in SAYS_WHAT_THE_COACH_READS
    }

    assert {name: claims.findall(text) for name, text in texts.items() if claims.search(text)} == {}
    assert [name for name, text in texts.items() if "written by hand could return" not in text] == []


def test_the_cutting_commands_reach_their_own_environment_as_its_accounts_profile(pilot: Pilot) -> None:
    tub("cutting", "off", "--env", "prod")

    assert {reached["profile"] for reached in pilot.reached} == {"debate-prod-tub-accounts"}
    named = {name: value for reached in pilot.reached for name, value in reached.items()}
    assert (named["table"], named["log_group"]) == ("debate-prod-tub-cut", "debate-prod-tub-audit")


# ------------------------------------------------------------------------------------------------
# What it cost
# ------------------------------------------------------------------------------------------------


def test_the_coach_reads_cutting_spend_by_day_and_by_student(
    pilot: Pilot, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    pilot.cut("a" * 32, at=DAY - timedelta(days=1))
    pilot.cut("b" * 32, failure=CutFailure.MODEL_DECLINED)
    pilot.cut("c" * 32, owner=OTHER_ACCOUNT, cost=None, past_limit=True)
    words = ("cutting", "usage", "--from", "2026-12-01", "--to", "2026-12-22", "--env", "dev")

    used = data(tub(*words, "--pool-id", POOL))
    table = tub(*words, "--pool-id", POOL, json_output=False).stdout

    half_a_dime = {"cuts": 1, "cost_usd": 0.05, "at_full_price": 0, "declined": 0, "past_limit": 0}
    declined = {**half_a_dime, "declined": 1}
    running = {"cuts": 1, "cost_usd": 0.75, "at_full_price": 1, "declined": 0, "past_limit": 1}
    assert used["days"] == [
        {
            "day": "2026-12-20",
            **half_a_dime,
            "accounts": [{"account": ACCOUNT, "username": NAME, **half_a_dime}],
        },
        {
            "day": "2026-12-21",
            "cuts": 2,
            "cost_usd": 0.8,
            "at_full_price": 1,
            "declined": 1,
            "past_limit": 1,
            "accounts": [
                {"account": ACCOUNT, "username": NAME, **declined},
                {"account": OTHER_ACCOUNT, "username": None, **running},
            ],
        },
    ]
    assert used["total"] == {
        "cuts": 3,
        "cost_usd": 0.85,
        "at_full_price": 1,
        "declined": 1,
        "past_limit": 1,
    }
    assert NAME in table and "0.8500" in table and "Declined" in table and "Past limit" in table
    for text in (json.dumps(used), table, caplog.text):
        assert SENTENCE not in text
    assert NAME not in caplog.text
    assert pilot.records == [], "a report is no change, and its record would hold nothing"


@pytest.mark.parametrize("pool_named", [True, False], ids=["lookup-fails", "no-pool-named"])
def test_cutting_spend_is_printed_with_ids_when_no_name_is_found(pilot: Pilot, pool_named: bool) -> None:
    pilot.cut("a" * 32)
    pilot.pool.failing = True

    result = tub(
        *("cutting", "usage", "--from", "2026-12-01", "--to", "2026-12-22", "--env", "dev"),
        *(["--pool-id", POOL] if pool_named else []),
    )

    used = data(result)
    assert used["usernames_looked_up"] is False
    assert used["days"][0]["accounts"] == [
        {
            "account": ACCOUNT,
            "username": None,
            "cuts": 1,
            "cost_usd": 0.05,
            "at_full_price": 0,
            "declined": 0,
            "past_limit": 0,
        }
    ]
    assert "shown by id" in result.stderr


@pytest.mark.parametrize(
    "days",
    [
        ("2026-12-22", "2026-12-21"),
        ("2025-01-01", "2026-12-21"),
        ("yesterday", "2026-12-21"),
        ("2026-12-01", "12/21/2026"),
    ],
    ids=["backwards", "too-long", "first-in-words", "last-in-slashes"],
)
def test_cutting_spend_for_days_it_cannot_cover_is_a_usage_error(pilot: Pilot, days: tuple[str, str]) -> None:
    result = tub("cutting", "usage", "--from", days[0], "--to", days[1], "--env", "dev")

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert pilot.jobs.calls == []


# ------------------------------------------------------------------------------------------------
# Removing an account
# ------------------------------------------------------------------------------------------------

REMOVE = ("users", "remove", NAME, "--env", "dev", "--pool-id", POOL)


def test_removing_an_account_deletes_its_cutting_too(pilot: Pilot) -> None:
    pilot.cut("a" * 32)
    pilot.cut("b" * 32, owner=OTHER_ACCOUNT)

    assert data(tub(*REMOVE)) == {"username": NAME, "role": "student"}

    assert (list(pilot.jobs.jobs), list(pilot.results.manifests)) == (["b" * 32], ["b" * 32])
    assert pilot.pool.changes == ["sign-out", "disable", "delete"]
    named = {name: value for reached in pilot.reached for name, value in reached.items()}
    assert (named["table"], named["bucket"]) == ("debate-dev-tub-cut", "debate-dev-tub-cuts-a7508de8")
    assert {reached["profile"] for reached in pilot.reached} == {"debate-dev-tub-accounts"}


def test_removing_an_account_whose_cutting_is_running_prints_the_command_to_run_and_when(
    pilot: Pilot,
) -> None:
    pilot.cut("a" * 32, at=datetime.now(UTC), cost=None)

    result = tub(*REMOVE, "--profile", "another profile")

    assert result.exit_code == ExitCode.DOMAIN_FAILURE
    error = json.loads(result.stdout)["error"]
    assert error["message"].startswith("the removal is not finished, and nothing is deleted yet")
    assert error["hint"] == (
        f"After {error['details']['run_again_after']}, run: debate-research tub users remove {NAME} "
        f"--env dev --pool-id {POOL} --profile 'another profile'"
    )
    assert pilot.pool.changes == ["sign-out", "disable"]
    assert list(pilot.jobs.jobs) == ["a" * 32]


def test_before_the_apply_remove_changes_nothing_and_disable_needs_nothing_of_cutting(
    pilot: Pilot, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(_account: str) -> tuple[str, ...]:
        raise StoreAccessDenied("Query", "debate-dev-tub-cut", hint="the apply comes first")

    monkeypatch.setattr(pilot.jobs, "jobs_of", refused)

    result = tub(*REMOVE)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE
    error = json.loads(result.stdout)["error"]
    assert "nothing was changed" in error["message"]
    assert error["hint"].startswith("the apply comes first. Then run it again: debate-research tub users")
    assert (pilot.pool.changes, pilot.records) == ([], [])

    monkeypatch.delattr(cut_jobs, "build_dynamodb_client")
    monkeypatch.delattr(cut_jobs, "build_result_bucket_client")
    assert tub("users", "disable", NAME, "--env", "dev", "--pool-id", POOL).exit_code == ExitCode.OK
    assert pilot.pool.changes == ["sign-out", "disable"]
