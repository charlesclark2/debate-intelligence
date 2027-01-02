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
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner, Result

import debate_core.integrations.cloudwatch_audit as cloudwatch_audit
import debate_core.integrations.cognito as cognito
import debate_core.integrations.cut_jobs as cut_jobs
import debate_core.integrations.cut_jobs.feature_requests as feature_requests
import debate_core.integrations.cut_jobs.reviews as reviews
import debate_core.integrations.cut_jobs.tub_activity as tub_activity
from debate_cli.app import create_app
from debate_cli.exit_codes import ExitCode
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJobEnd
from debate_core.application.errors import NotFound, StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.tub import DirectoryAccount
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.removal import (
    COUNTS_NEED_THEIR_APPLY,
    REQUESTS_NEED_THEIR_APPLY,
    REVIEWS_NEED_THEIR_APPLY,
)
from debate_core.testing.contracts.cut_job_store import ACCOUNT, OTHER_ACCOUNT, a_cut_job, reserve
from debate_core.testing.contracts.feature_requests import a_request, sent
from debate_core.testing.contracts.reviews import a_review, asked_and_sent
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests
from debate_core.testing.fakes.reviews import InMemoryReviews
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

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

    def add_to_group(self, username: str, group: str) -> None:
        self.changes.append(f"add {group}")
        account = self.accounts[username]
        self.accounts[username] = replace(account, groups=account.groups | {group})

    def remove_from_group(self, username: str, group: str) -> None:
        self.changes.append(f"remove {group}")
        account = self.accounts[username]
        self.accounts[username] = replace(account, groups=account.groups - {group})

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
        self.counts = InMemoryUsageCounts()
        self.requests = InMemoryFeatureRequests()
        self.reviews = InMemoryReviews()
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
    monkeypatch.setattr(tub_activity, "DynamoDbUsageCounts", reached(made.counts))
    monkeypatch.setattr(feature_requests, "DynamoDbFeatureRequests", reached(made.requests))
    monkeypatch.setattr(reviews, "DynamoDbReviews", reached(made.reviews))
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
        "In prod, or before any student has cutting, that check must also end in OK",
    ):
        assert part in message
    assert "card.select" not in message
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
# One student: the grant, beside a coach's stop on the site (`v1-e42-t24`)
# ------------------------------------------------------------------------------------------------

STOPPED_AT = datetime(2026, 12, 31, 3, 0, tzinfo=UTC)
"""9 PM on December 30 in Chicago."""


def test_giving_cutting_never_says_a_stopped_student_can_cut_and_ends_the_stop_only_when_asked(
    pilot: Pilot,
) -> None:
    of_the_pool = ("--env", "dev", "--pool-id", POOL)
    pilot.jobs.stop_cutting(ACCOUNT, at=STOPPED_AT)

    def gives(*words: str) -> str:
        result = tub("users", "cutting", NAME, *words, *of_the_pool, json_output=False)
        assert result.exit_code == ExitCode.OK, result.output
        return " ".join(result.stdout.split())

    def listed() -> tuple[str, Any]:
        [account] = data(tub("users", "list", *of_the_pool))["accounts"]
        table = tub("users", "list", *of_the_pool, json_output=False).stdout
        [row] = [line for line in table.splitlines() if NAME in line]
        return re.split(r"\s*[│|]\s*", row.strip("│| "))[-1], account["cutting_stopped"]

    assert gives("on") == (
        f"Gave cutting to {NAME}. It still can't cut: a coach stopped its cutting on the site on "
        "December 30, 2026, and that stop stands. To end it, press Give cutting back on one of its cuts "
        "on the site, or run: "
        f"debate-research tub users cutting {NAME} on --end-stop --env dev --pool-id {POOL}"
    )
    assert data(tub("users", "cutting", NAME, "on", *of_the_pool))["cutting_stopped"] is True
    assert listed() == ("stopped", True)
    gives("off")
    assert listed() == ("no", None)
    assert pilot.jobs.stops == {ACCOUNT: STOPPED_AT}, "neither on nor off touches it"
    pilot.records.clear()

    assert "The stop a coach made on the site is ended too." in gives("on", "--end-stop")

    assert (pilot.jobs.stops, listed()) == ({}, ("yes", False))
    assert [(one.action.value, one.account_subject) for one in pilot.records[:2]] == [
        ("card-cutting-allowed", ACCOUNT),
        ("student-cutting-given-back", ACCOUNT),
    ]
    assert "stop" not in gives("on").replace("stops everyone", "")
    refused = tub("users", "cutting", NAME, "off", "--end-stop", *of_the_pool)
    assert refused.exit_code == ExitCode.USAGE_ERROR


def test_while_the_stops_cannot_be_read_cutting_is_not_given_and_the_list_says_so(pilot: Pilot) -> None:
    of_the_pool = ("--env", "dev", "--pool-id", POOL)
    pilot.pool.add_to_group(NAME, "card-cutting")
    pilot.pool.changes.clear()
    pilot.jobs.failing = {"stopped_since"}

    given = tub("users", "cutting", NAME, "on", *of_the_pool)
    listed = tub("users", "list", *of_the_pool)

    assert (given.exit_code, pilot.pool.changes) == (ExitCode.RETRIEVAL_FAILURE, [])
    assert data(listed)["accounts"][0]["cutting_stopped"] is None
    assert "may be stopped" in " ".join(listed.stderr.split())
    assert "yes, unless stopped" in tub("users", "list", *of_the_pool, json_output=False).stdout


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
    pilot.counts.signed_in(ACCOUNT, NAME, datetime.now(UTC).date())
    theirs, others = a_request(1, account=ACCOUNT), a_request(2, account=OTHER_ACCOUNT)
    for one in (theirs, others):
        sent(pilot.requests, one)
    asked_and_sent(pilot.reviews, a_review(1, account=ACCOUNT))
    kept = asked_and_sent(pilot.reviews, a_review(2, account=OTHER_ACCOUNT))

    assert data(tub(*REMOVE)) == {"username": NAME, "role": "student"}

    assert (pilot.counts.by_account, list(pilot.requests.kept)) == ({}, [others.key])
    assert list(pilot.reviews.kept.values()) == [kept]
    assert (list(pilot.jobs.jobs), list(pilot.results.manifests)) == (["b" * 32], ["b" * 32])
    assert pilot.pool.changes == ["sign-out", "disable", "delete"]
    tables = {reached["table"] for reached in pilot.reached if "table" in reached}
    [bucket] = [reached["bucket"] for reached in pilot.reached if "bucket" in reached]
    assert (tables, bucket) == (
        {"debate-dev-tub-cut", "debate-dev-tub-activity"},
        "debate-dev-tub-cuts-a7508de8",
    )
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


@pytest.mark.parametrize(
    ("store", "call", "hint"),
    [
        ("jobs", "jobs_of", "the apply comes first. Then run it again: debate-research tub users"),
        (
            "requests",
            "requests_of",
            f"{REQUESTS_NEED_THEIR_APPLY}. Then run it again: debate-research tub users",
        ),
        (
            "reviews",
            "reviews_of",
            f"{REVIEWS_NEED_THEIR_APPLY}. Then run it again: debate-research tub users",
        ),
        ("counts", "delete_day", f"{COUNTS_NEED_THEIR_APPLY}. Then run it again: debate-research tub users"),
    ],
)
def test_before_an_apply_remove_changes_nothing_and_disable_needs_nothing_of_what_it_erases(
    pilot: Pilot, monkeypatch: pytest.MonkeyPatch, store: str, call: str, hint: str
) -> None:
    def refused(*_: object) -> tuple[str, ...]:
        raise StoreAccessDenied("Query", "debate-dev-tub-cut", hint="the apply comes first")

    monkeypatch.setattr(getattr(pilot, store), call, refused)

    result = tub(*REMOVE)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE
    error = json.loads(result.stdout)["error"]
    assert "nothing was changed" in error["message"]
    assert error["hint"].startswith(hint)
    assert (pilot.pool.changes, pilot.records) == ([], [])

    monkeypatch.delattr(cut_jobs, "build_dynamodb_client")
    monkeypatch.delattr(cut_jobs, "build_result_bucket_client")
    monkeypatch.delattr(tub_activity, "DynamoDbUsageCounts")
    monkeypatch.delattr(feature_requests, "DynamoDbFeatureRequests")
    monkeypatch.delattr(reviews, "DynamoDbReviews")
    assert tub("users", "disable", NAME, "--env", "dev", "--pool-id", POOL).exit_code == ExitCode.OK
    assert pilot.pool.changes == ["sign-out", "disable"]


@pytest.mark.parametrize(
    "hint", [COUNTS_NEED_THEIR_APPLY, REQUESTS_NEED_THEIR_APPLY, REVIEWS_NEED_THEIR_APPLY]
)
def test_the_section_a_refused_remove_names_is_in_the_runbook(hint: str) -> None:
    [section] = re.findall(r'"([^"]+)" in docs/runbooks/cut-worker\.md', hint)

    assert f"\n## {section}" in (REPO_ROOT / "docs/runbooks/cut-worker.md").read_text(encoding="utf-8")
