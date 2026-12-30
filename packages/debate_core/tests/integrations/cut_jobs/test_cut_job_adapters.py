"""The cut job's table, bucket and worker start, on moto (`v1-e42-t02`).

Both job stores are held to one contract here. The rest is what only the AWS ones have: the table's
layout, which `v1-e42-t08`'s Terraform is written against, the answers AWS gives when it refuses, and the
rule that no log line and no error holds what the student typed.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, cast

import boto3
import pytest
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    NoCredentialsError,
    ReadTimeoutError,
    SSOTokenLoadError,
    UnauthorizedSSOTokenError,
)
from moto import mock_aws

from debate_core.application.budget import CalendarMonth
from debate_core.application.cite_answers import CiteAnswers, GapAnswer, StatedDate
from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    failure_message,
)
from debate_core.application.cut_jobs.service import CutJobService, CutRefused, CutRequest
from debate_core.application.cut_jobs.spending import LONGEST_JOB, WEB_CUT_CAPS, CutRefusal, Tally
from debate_core.application.errors import (
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreError,
    StoreProfileNotConfigured,
    StoreUnavailable,
)
from debate_core.application.ports.cut_jobs import CutCreation, CutWorkerNotStarted
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_types import CardType
from debate_core.integrations import cut_jobs
from debate_core.integrations.cut_jobs import (
    DynamoDbCutJobStore,
    DynamoDbTeamMonths,
    LambdaCutWorkerStarter,
    S3CutResultStore,
    build_dynamodb_client,
    build_lambda_client,
    build_result_bucket_client,
    build_team_months_client,
)
from debate_core.testing.contracts.cut_job_store import (
    ACCOUNT,
    CREATED_AT,
    DAY,
    JOB_ID,
    OTHER_ACCOUNT,
    ROOMY_CAPS,
    CutJobStoreContract,
    SwitchedCutJobStore,
    a_cut_job,
    reserve,
)
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)

REGION = "us-east-1"
TABLE = "debate-test-tub-cut"
BUCKET = "debate-test-tub-cut-results-moto"
DONE = CutJobEnd(at=CREATED_AT + timedelta(minutes=3), cost=CutCost(5))
EXPIRED_LOGIN = ClientError({"Error": {"Code": "ExpiredTokenException", "Message": "m"}}, "Any")


@pytest.fixture
def moto_account(fake_aws_credentials: None) -> Iterator[None]:
    with mock_aws():
        yield


@pytest.fixture
def table(moto_account: None) -> Any:
    """The table with the keys and the one index the Terraform gives it."""
    resource: Any = boto3
    made = resource.resource("dynamodb", region_name=REGION).create_table(
        TableName=TABLE,
        KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "sk", "AttributeType": "S"},
            {"AttributeName": "owner", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "N"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "owner-created-at",
                "KeySchema": [
                    {"AttributeName": "owner", "KeyType": "HASH"},
                    {"AttributeName": "created_at", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "KEYS_ONLY"},
            }
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    return made


@pytest.fixture
def dynamodb_store(table: Any) -> DynamoDbCutJobStore:
    return DynamoDbCutJobStore(build_dynamodb_client(region=REGION), table=TABLE)


class TestInMemoryCutJobStore(CutJobStoreContract):
    @pytest.fixture
    def store(self) -> SwitchedCutJobStore:
        return InMemoryCutJobStore()


class TestDynamoDbCutJobStore(CutJobStoreContract):
    @pytest.fixture
    def store(self, dynamodb_store: DynamoDbCutJobStore) -> SwitchedCutJobStore:
        return dynamodb_store


def test_a_cut_job_is_one_item_with_its_expiry_ninety_days_on(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    reserve(dynamodb_store, a_cut_job(link="https://example.org/a"))

    (item,) = [item for item in table.scan()["Items"] if "owner" in item]

    assert (item["pk"], item["sk"]) == (f"JOB#{JOB_ID}", "JOB")
    assert int(item["expires_at"]) == int((CREATED_AT + timedelta(days=90)).timestamp())
    assert int(item["created_at"]) == round(CREATED_AT.timestamp() * 1000)
    assert set(item) == {
        "pk",
        "sk",
        "job_id",
        "owner",
        "owner_role",
        "sentence",
        "link",
        "topic_id",
        "state",
        "created_at",
        "expires_at",
        "username",
    }


class OneRequestAtATime:
    """A DynamoDB client whose requests are each whole, as the service's are for one item, and whose callers
    all finish their first request before any sends a second.

    moto checks a condition and then writes, with nothing held between, so two threads can both pass. The
    lock gives it the service's rule. The barrier is the worst order for a claim made of two requests.
    """

    def __init__(self, client: Any, callers: int) -> None:
        self._client = client
        self._whole = threading.Lock()
        self._first_done = threading.Barrier(callers, timeout=30)
        self._asked = threading.local()

    def __getattr__(self, name: str) -> Any:
        def ask(**request: Any) -> Any:
            first = not hasattr(self._asked, "before")
            self._asked.before = True
            try:
                with self._whole:
                    return getattr(self._client, name)(**request)
            finally:
                if first:
                    self._first_done.wait()

        return ask


def test_two_deliveries_at_once_give_the_cut_job_to_one(dynamodb_store: DynamoDbCutJobStore) -> None:
    reserve(dynamodb_store, a_cut_job())
    deliveries = 4
    client = cast(Any, OneRequestAtATime(build_dynamodb_client(region=REGION), deliveries))
    store = DynamoDbCutJobStore(client, table=TABLE)

    def deliver(number: int) -> bool:
        return store.claim(JOB_ID, claim_id=f"claim-{number}", now=CREATED_AT) is not None

    with ThreadPoolExecutor(deliveries) as workers:
        claimed = list(workers.map(deliver, range(deliveries)))

    assert claimed.count(True) == 1


class AllReserveAtOnce:
    """A DynamoDB client whose callers all stand at their first transaction before any is sent.

    So each has read all it will read, and each transaction is then whole, as the service's are.
    """

    def __init__(self, client: Any, callers: int, before_any: Callable[[], None] | None = None) -> None:
        self._client = client
        self._whole = threading.Lock()
        self._ready = threading.Barrier(callers, before_any, timeout=30)
        self._asked = threading.local()

    def __getattr__(self, name: str) -> Any:
        def ask(**request: Any) -> Any:
            if name == "transact_write_items" and not hasattr(self._asked, "before"):
                self._asked.before = True
                self._ready.wait()
            with self._whole:
                return getattr(self._client, name)(**request)

        return ask


class _Audit:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    def record(self, record: AuditRecord) -> None:
        self.records.append(record)


@pytest.mark.parametrize(
    ("accounts", "refusal"),
    [((ACCOUNT, OTHER_ACCOUNT), CutRefusal.TEAM_BUSY), ((ACCOUNT, ACCOUNT), CutRefusal.ALREADY_RUNNING)],
    ids=["two-students-for-the-teams-last-dollars", "one-student-in-two-tabs"],
)
def test_two_web_cut_submissions_at_once_reserve_what_is_left_once(
    dynamodb_store: DynamoDbCutJobStore, accounts: tuple[str, str], refusal: CutRefusal
) -> None:
    """Two students press Cut together, with $1.25 of the team's day left in dev and $0.75 a cut."""
    spent = reserve(dynamodb_store, a_cut_job("e" * 32, owner="an-earlier-student"))
    dynamodb_store.claim(spent.job_id, claim_id="c", now=CREATED_AT)
    dynamodb_store.finish(spent, claim_id="c", end=CutJobEnd(at=CREATED_AT, cost=CutCost(750_000)))

    answers, started = _two_press_cut_at_once(accounts, Role.STUDENT)

    assert refusal in answers
    assert [answer for answer in answers if answer is not refusal] == started
    team, _ = dynamodb_store.team_day(DAY)
    assert (team.cuts, team.committed_microusd) == (2, 1_500_000)


def test_two_web_cuts_the_coach_chooses_past_the_limit_at_once_start_one(
    dynamodb_store: DynamoDbCutJobStore,
) -> None:
    """`v1-e42-t18`: $0.80 of the account's $1.50 is spent, and the site's day has room for one more."""
    spent = reserve(dynamodb_store, a_cut_job("e" * 32, owner_role=Role.COACH))
    dynamodb_store.claim(spent.job_id, claim_id="c", now=CREATED_AT)
    dynamodb_store.finish(spent, claim_id="c", end=CutJobEnd(at=CREATED_AT, cost=CutCost(800_000)))

    answers, started = _two_press_cut_at_once((ACCOUNT, ACCOUNT), Role.COACH, past_limit=True)

    assert CutRefusal.ALREADY_RUNNING in answers
    assert [answer for answer in answers if answer is not CutRefusal.ALREADY_RUNNING] == started
    team, _ = dynamodb_store.team_day(DAY)
    assert (team.cuts, team.committed_microusd, team.past_limit) == (2, 1_550_000, 1)


class _WithoutTheStop:
    """A DynamoDB client of a tub from before `v1-e42-t24`: its transactions ask nothing of a stop. Every
    other write of `create` is that build's, word for word."""

    def __init__(self) -> None:
        self._client = build_dynamodb_client(region=REGION)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._client, name)

    def transact_write_items(self, *, TransactItems: Sequence[Mapping[str, Any]]) -> Any:
        asked = [write for write in TransactItems if "'STOP'" not in str(write)]
        return self._client.transact_write_items(TransactItems=asked)


@pytest.mark.parametrize("running", [False, True], ids=["nothing-running", "a-cut-running"])
def test_a_tub_from_before_the_coachs_stop_starts_no_cut_for_a_stopped_student(
    dynamodb_store: DynamoDbCutJobStore, running: bool
) -> None:
    """`v1-e42-t24`: the moment of a deploy, and a tub put back to the build before it."""
    older = DynamoDbCutJobStore(cast(Any, _WithoutTheStop()), table=TABLE)
    dynamodb_store.turn(on=True, at=CREATED_AT)
    job = reserve(dynamodb_store, a_cut_job()) if running else None
    dynamodb_store.stop_cutting(ACCOUNT, at=CREATED_AT)

    def asks_the_older_tub(after: timedelta, instead_of: str | None = None) -> CutCreation:
        asked = a_cut_job("2" * 32, created_at=CREATED_AT + after)
        return older.create(asked, caps=ROOMY_CAPS, instead_of=instead_of)

    refused = CutCreation(CutRefusal.ALREADY_RUNNING)
    assert asks_the_older_tub(timedelta()) == refused, "no job is named, so none is put out of the place"
    if job is not None:
        older.claim(JOB_ID, claim_id="c", now=CREATED_AT)
        assert older.finish(job, claim_id="c", end=DONE), "it settles though its place is taken"
    assert asks_the_older_tub(timedelta(days=400), instead_of=JOB_ID) == refused

    dynamodb_store.give_cutting_back(ACCOUNT, at=DONE.at)

    assert asks_the_older_tub(timedelta(days=1)) == CutCreation()


def test_a_coachs_stop_is_one_item_that_no_time_ends(dynamodb_store: DynamoDbCutJobStore, table: Any) -> None:
    """The table erases what has an `expires_at`, so neither the stop nor the place it shuts may have one."""
    reserve(dynamodb_store, a_cut_job())

    def items_of_the_account() -> dict[str, set[str]]:
        found = [item for item in table.scan()["Items"] if item["pk"] == f"HOLD#{ACCOUNT}"]
        return {item["sk"]: set(item) - {"pk", "sk"} for item in found}

    dynamodb_store.forget_stop(ACCOUNT, until=CREATED_AT)
    assert items_of_the_account().keys() == {"RUNNING"}, "there was none to erase, and none is made"

    dynamodb_store.stop_cutting(ACCOUNT, at=CREATED_AT)
    kept = items_of_the_account()
    assert kept["STOP"] == {"stopped", "changed_at"}
    assert "expires_at" not in kept["RUNNING"]

    dynamodb_store.forget_stop(ACCOUNT, until=DONE.at)
    assert items_of_the_account()["STOP"] == {"stopped", "changed_at", "expires_at"}
    assert dynamodb_store.stopped_since(ACCOUNT) == CREATED_AT, "it stands until it is erased"


def test_a_stop_also_shuts_the_place_of_a_student_whose_cut_is_over_without_an_end(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    """The place an ended cut leaves has an `expires_at`. Erased with the stop still standing, it would be
    open again to a tub from before `v1-e42-t24`."""
    job = reserve(dynamodb_store, a_cut_job())
    dynamodb_store.claim(job.job_id, claim_id="claim", now=CREATED_AT)
    assert dynamodb_store.finish(job, claim_id="claim", end=DONE)

    def place() -> dict[str, Any]:
        return table.get_item(Key={"pk": f"HOLD#{ACCOUNT}", "sk": "RUNNING"})["Item"]

    assert "expires_at" in place()

    dynamodb_store.stop_cutting(ACCOUNT, at=DONE.at)

    assert "expires_at" not in place()


def test_a_stop_this_build_cannot_read_starts_no_cut(dynamodb_store: DynamoDbCutJobStore, table: Any) -> None:
    dynamodb_store.turn(on=True, at=CREATED_AT)
    table.put_item(Item={"pk": f"HOLD#{ACCOUNT}", "sk": "STOP", "stopped": "yes"})

    assert dynamodb_store.create(a_cut_job(), caps=ROOMY_CAPS) == CutCreation(CutRefusal.STOPPED)
    with pytest.raises(StoreUnavailable):
        dynamodb_store.stopped_since(ACCOUNT)


def test_two_web_cuts_asked_for_as_the_coach_stops_the_student_are_both_refused(
    dynamodb_store: DynamoDbCutJobStore,
) -> None:
    """`v1-e42-t24`. Each has read that there is no stop, and the coach's lands before either writes."""
    dynamodb_store.turn(on=True, at=CREATED_AT)

    def the_coach_presses_stop() -> None:
        dynamodb_store.stop_cutting(ACCOUNT, at=CREATED_AT)

    answers, started = _two_press_cut_at_once(
        (ACCOUNT, ACCOUNT), Role.STUDENT, before_either=the_coach_presses_stop
    )

    assert (answers, started) == ([CutRefusal.STOPPED] * 2, [])
    assert dynamodb_store.team_day(DAY) == (Tally(), frozenset())


def _two_press_cut_at_once(
    accounts: tuple[str, str],
    role: Role,
    *,
    past_limit: bool = False,
    before_either: Callable[[], None] | None = None,
) -> tuple[list[str | CutRefusal], list[str]]:
    """What each of two submissions in dev was answered, and the jobs a worker was started for."""
    client = cast(Any, AllReserveAtOnce(build_dynamodb_client(region=REGION), 2, before_either))
    worker = RecordingCutWorkerStarter()
    service = CutJobService(
        jobs=DynamoDbCutJobStore(client, table=TABLE),
        results=InMemoryCutResultStore(),
        worker=worker,
        audit=_Audit(),
        clock=lambda: CREATED_AT,
        caps=WEB_CUT_CAPS["dev"],
        choices=lambda: CutChoices(topics=(), card_types=(), sent_to=ModelCompany.AMAZON),
    )

    def press_cut(number: int) -> str | CutRefusal:
        asked = CutRequest(
            f"synthetic-token-{number}",
            "Zephyr winds raise granite costs",
            "ld-2027",
            past_limit=past_limit,
        )
        try:
            return service.submit(asked, subject=accounts[number], username=f"person.{number}", role=role)
        except CutRefused as refused:
            return refused.refusal

    with ThreadPoolExecutor(2) as people:
        return list(people.map(press_cut, range(2))), worker.started


def test_a_claim_sent_again_after_a_lost_answer_finds_itself(dynamodb_store: DynamoDbCutJobStore) -> None:
    reserve(dynamodb_store, a_cut_job())
    first = dynamodb_store.claim(JOB_ID, claim_id="same", now=CREATED_AT)

    assert first is not None
    assert dynamodb_store.claim(JOB_ID, claim_id="same", now=CREATED_AT) == first


def test_a_record_this_build_cannot_read_is_a_store_error_without_its_words(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    reserve(dynamodb_store, a_cut_job())
    table.update_item(
        Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"},
        UpdateExpression="SET stage = :later",
        ExpressionAttributeValues={":later": "a-stage-of-a-later-build"},
    )

    with pytest.raises(StoreUnavailable) as refused:
        dynamodb_store.read(JOB_ID)

    assert "later-build" not in str(refused.value)
    assert refused.value.__cause__ is None


def test_a_cut_job_that_ended_as_a_later_build_says_is_read_as_our_own_error(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    """A code the tub does not know must not take the student's whole page away (`v1-e42-t14`)."""
    job = reserve(dynamodb_store, a_cut_job())
    dynamodb_store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    end = CutJobEnd(CREATED_AT, CutCost(9), CutFailure.TOOK_TOO_LONG)
    assert dynamodb_store.finish(job, claim_id="first", end=end)
    table.update_item(
        Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"},
        UpdateExpression="SET failure_code = :later",
        ExpressionAttributeValues={":later": "A_CODE_OF_A_LATER_BUILD"},
    )

    read = dynamodb_store.read(JOB_ID)

    assert read is not None
    assert (read.state, read.failure, read.cost) == (CutState.FAILED, CutFailure.INTERNAL_ERROR, CutCost(9))


def test_a_tub_from_before_a_new_code_shows_its_cut_job_as_our_own_error(
    dynamodb_store: DynamoDbCutJobStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A worker of this build, and a tub that has no `CITE_NOT_CONFIRMED` (`v1-e42-t19`)."""
    job = reserve(dynamodb_store, a_cut_job())
    dynamodb_store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    end = CutJobEnd(CREATED_AT, CutCost(9), CutFailure.CITE_NOT_CONFIRMED)
    assert dynamodb_store.finish(job, claim_id="first", end=end)
    older = StrEnum("CutFailure", {one.name: one.value for one in CutFailure if one is not end.failure})
    monkeypatch.setattr(cut_jobs, "CutFailure", older)

    read = dynamodb_store.read(JOB_ID)

    assert read is not None and read.failure is not None
    assert failure_message(read.failure) == (
        "Something went wrong on our side. Try again, and tell your coach if it repeats."
    )


def test_a_cut_jobs_record_says_yes_or_no_of_its_underlining_and_its_joining_and_nothing_of_its_length(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    job = reserve(dynamodb_store, a_cut_job())
    dynamodb_store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    before = table.get_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"})["Item"]

    end = CutJobEnd(CREATED_AT, CutCost(9), every_word_underlined=True, joins_distant_parts=False)
    assert dynamodb_store.finish(job, claim_id="first", end=end)

    after = table.get_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"})["Item"]
    assert after.keys() - before.keys() == {
        "finished_at",
        "cost_unknown",
        "cost_microusd",
        "every_word_underlined",
        "joins_distant_parts",
    }
    assert (after["every_word_underlined"], after["joins_distant_parts"]) == (True, False)


GAPS = replace(DONE, cite_gaps=("authors", "published_at"), stopped_by=CutFailure.CUTTING_OFF)


def _finished_with_gaps(store: DynamoDbCutJobStore, table: Any) -> dict[str, Any]:
    """The table's record of a job whose card's cite has two gaps, ended by this build's worker."""
    job = reserve(store, a_cut_job())
    store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    assert store.finish(job, claim_id="first", end=GAPS)
    return dict(table.get_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"})["Item"])


def test_a_tub_from_before_gaps_were_marked_reads_such_a_cut_job_as_one_with_no_card(
    dynamodb_store: DynamoDbCutJobStore, table: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e42-t26`. It would call a DONE job's card ready, and then refuse to open one that is UNVERIFIED."""
    written = _finished_with_gaps(dynamodb_store, table)
    assert written["cite_gaps"] == ["authors", "published_at"], "their names alone"
    assert (written["state"], written["failure_code"]) == ("FAILED", "CITE_NOT_CONFIRMED")
    assert "stopped_by" not in written

    with monkeypatch.context() as older:
        older.setattr(cut_jobs, "_job_of", _job_of_before_the_coachs_view)
        there = dynamodb_store.read(JOB_ID)

    assert there is not None
    assert (there.state, there.failure) == (CutState.FAILED, CutFailure.CITE_NOT_CONFIRMED)
    here = dynamodb_store.read(JOB_ID)
    assert here is not None and (here.state, here.failure, here.cite_gaps) == (
        CutState.DONE,
        None,
        GAPS.cite_gaps,
    )


@pytest.mark.parametrize("change", ["REMOVE cite_gaps", "SET cite_gaps[1] = :later"], ids=["none", "unknown"])
def test_a_cut_job_record_with_no_gap_this_build_can_name_has_no_card(
    dynamodb_store: DynamoDbCutJobStore, table: Any, change: str
) -> None:
    """One from before `v1-e42-t26`, and one with a gap only a later build has a mark for."""
    _finished_with_gaps(dynamodb_store, table)
    later = {"ExpressionAttributeValues": {":later": "volume"}} if ":later" in change else {}
    table.update_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"}, UpdateExpression=change, **later)

    read = dynamodb_store.read(JOB_ID)

    assert read is not None
    assert (read.state, read.failure, read.cite_gaps) == (
        CutState.FAILED,
        CutFailure.CITE_NOT_CONFIRMED,
        (),
    )


ANSWERS = CiteAnswers(
    (GapAnswer("authors", ("Zephyrine Quarrel",)), GapAnswer("published_at", StatedDate(1987, 3))),
    CREATED_AT + timedelta(hours=1),
)


def _answer(store: DynamoDbCutJobStore, answers: CiteAnswers = ANSWERS) -> bool:
    since = CREATED_AT - timedelta(days=1)
    return store.keep_cite_answers(JOB_ID, account=ACCOUNT, answers=answers, asked_after=since)


def test_two_saves_of_a_cut_jobs_cite_at_once_leave_one_of_them_whole(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    """Each is one write of one attribute, so there is no moment with half of it."""
    before = _finished_with_gaps(dynamodb_store, table)
    client = cast(Any, OneRequestAtATime(build_dynamodb_client(region=REGION), 2))
    store = DynamoDbCutJobStore(client, table=TABLE)
    other = CiteAnswers((GapAnswer("authors", None), GapAnswer("published_at", None)), ANSWERS.at)

    def save(answers: CiteAnswers) -> bool:
        return _answer(store, answers)

    with ThreadPoolExecutor(2) as savers:
        assert list(savers.map(save, (ANSWERS, other))) == [True, True]

    read = dynamodb_store.read(JOB_ID)
    assert read is not None and read.cite_answers in (ANSWERS, other)
    after = table.get_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"})["Item"]
    assert {name for name in after if after[name] != before.get(name)} == {"cite_answers"}


def test_deleting_a_cut_job_erases_what_was_typed_for_its_cite(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    """As removing its owner's account does. No other item of the table has a word of it."""
    _finished_with_gaps(dynamodb_store, table)
    assert _answer(dynamodb_store)
    assert "Quarrel" in str(table.scan()["Items"])

    dynamodb_store.delete_job(JOB_ID)

    assert not _answer(dynamodb_store)
    assert "Quarrel" not in str(table.scan()["Items"])


def test_a_tub_from_before_a_cite_could_be_finished_reads_its_cut_job_with_the_gaps_still_open(
    dynamodb_store: DynamoDbCutJobStore, table: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e42-t27`. `v1-e42-t26`'s tub reads the attributes it knows by name, so not the answers."""
    _finished_with_gaps(dynamodb_store, table)
    before = dynamodb_store.read(JOB_ID)
    assert _answer(dynamodb_store)

    def not_read(item: object, cite_gaps: object) -> None: ...

    with monkeypatch.context() as older:
        older.setattr(cut_jobs, "_answers_of", not_read)
        there = dynamodb_store.read(JOB_ID)

    assert there == before and there is not None
    assert (there.state, there.unanswered_gaps) == (CutState.DONE, GAPS.cite_gaps)


@pytest.mark.parametrize(
    "change",
    [
        "REMOVE cite_answers.given.authors",
        "SET cite_answers.given.volume = cite_answers.given.authors",
        "SET cite_answers.given.published_at.#month = :far",
        "SET cite_answers.given = :far",
    ],
    ids=["one-missing", "one-too-many", "a-month-no-year-has", "another-shape"],
)
def test_answers_for_a_cut_jobs_cite_that_this_build_cannot_read_are_none(
    dynamodb_store: DynamoDbCutJobStore, table: Any, change: str, caplog: pytest.LogCaptureFixture
) -> None:
    """The page opens and asks again, and the card is given to nobody until then."""
    _finished_with_gaps(dynamodb_store, table)
    assert _answer(dynamodb_store)
    names = {"ExpressionAttributeNames": {"#month": "month"}} if "#month" in change else {}
    values = {"ExpressionAttributeValues": {":far": 13}} if ":far" in change else {}
    key = {"pk": f"JOB#{JOB_ID}", "sk": "JOB"}
    table.update_item(Key=key, UpdateExpression=change, **names, **values)

    read = dynamodb_store.read(JOB_ID)

    assert read is not None
    assert (read.state, read.cite_answers, read.unanswered_gaps) == (CutState.DONE, None, GAPS.cite_gaps)
    assert "does not read" in caplog.text and "Quarrel" not in caplog.text


def test_a_cut_job_record_with_a_fact_this_build_does_not_know_reads_as_it_would_without_it(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    """What a tub older than the worker does with a new record (`v1-e42-t15`)."""
    job = reserve(dynamodb_store, a_cut_job())
    dynamodb_store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    assert dynamodb_store.finish(job, claim_id="first", end=CutJobEnd(CREATED_AT, CutCost(9)))
    without = dynamodb_store.read(JOB_ID)
    table.update_item(
        Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"},
        UpdateExpression="SET a_fact_of_a_later_build = :later",
        ExpressionAttributeValues={":later": True},
    )

    assert without is not None and without.state is CutState.DONE
    assert dynamodb_store.read(JOB_ID) == without


def _job_of_before_the_coachs_view(item: Mapping[str, Any]) -> CutJob:
    """How a worker of commit `f1cdbc8`, the last before `v1-e42-t23`, reads a record: its own `_job_of`,
    kept word for word. The tub is deployed first, so that worker meets records of this build."""

    def text(name: str) -> str | None:
        return str(item[name]["S"]) if name in item else None

    def moment(name: str) -> datetime | None:
        return cut_jobs._moment_of(item[name]) if name in item else None  # pyright: ignore[reportPrivateUsage]

    created_at = moment("created_at")
    if created_at is None:
        raise KeyError("created_at")
    card_type, stage, failure = text("card_type"), text("stage"), text("failure_code")
    sent_to = text("sent_to")
    cost = None
    if "cost_unknown" in item:
        cost = CutCost(None if item["cost_unknown"]["BOOL"] else int(item["cost_microusd"]["N"]))
    return CutJob(
        job_id=str(item["job_id"]["S"]),
        owner=str(item["owner"]["S"]),
        owner_role=Role(item["owner_role"]["S"]),
        sentence=str(item["sentence"]["S"]),
        topic_id=str(item["topic_id"]["S"]),
        created_at=created_at,
        link=text("link"),
        card_type=CardType(card_type) if card_type is not None else None,
        state=CutState(item["state"]["S"]),
        stage=CutStage(stage) if stage is not None else None,
        claim_id=text("claim_id"),
        started_at=moment("started_at"),
        finished_at=moment("finished_at"),
        failure=cut_jobs._failure_of(failure) if failure is not None else None,  # pyright: ignore[reportPrivateUsage]
        cost=cost,
        passage=cut_jobs._passage_of(item),  # pyright: ignore[reportPrivateUsage]
        every_word_underlined=(
            bool(item["every_word_underlined"]["BOOL"]) if "every_word_underlined" in item else None
        ),
        joins_distant_parts=(
            bool(item["joins_distant_parts"]["BOOL"]) if "joins_distant_parts" in item else None
        ),
        sent_to=ModelCompany(sent_to) if sent_to is not None else None,
    )


def test_a_worker_from_before_the_coachs_view_runs_a_cut_job_this_tub_wrote_and_loses_nothing(
    dynamodb_store: DynamoDbCutJobStore, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = reserve(
        dynamodb_store,
        a_cut_job(
            link="https://example.org/a",
            sent_to=ModelCompany.AMAZON,
            owner_role=Role.COACH,
            past_limit=True,
        ),
    )
    with monkeypatch.context() as older:
        older.setattr(cut_jobs, "_job_of", _job_of_before_the_coachs_view)
        claimed = dynamodb_store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
        assert claimed is not None
        dynamodb_store.record_stage(JOB_ID, claim_id="first", stage=CutStage.CUTTING)
        assert dynamodb_store.finish(claimed, claim_id="first", end=DONE)
    known = replace(asked.claimed("first", CREATED_AT), username=None, past_limit=False)
    assert claimed == known, "all it knows of"

    dynamodb_store.take_off_the_list(JOB_ID, at=DONE.at)
    with monkeypatch.context() as older:
        older.setattr(cut_jobs, "_job_of", _job_of_before_the_coachs_view)
        removed = dynamodb_store.read(JOB_ID)

    now = dynamodb_store.read(JOB_ID)
    assert now is not None and (now.username, now.removed_at) == ("debater.one", DONE.at)
    assert now.past_limit, "nor does that worker's end take it off the record (`v1-e42-t18`)"
    assert removed == replace(now, username=None, removed_at=None, past_limit=False)


def test_a_cut_job_from_before_the_coachs_view_has_no_username_and_was_not_removed(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    job = reserve(dynamodb_store, a_cut_job())
    table.update_item(Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"}, UpdateExpression="REMOVE username")

    assert dynamodb_store.read(JOB_ID) == replace(job, username=None)


def _run_a_cut_job(store: DynamoDbCutJobStore, table: Any) -> list[Any]:
    """A job from its submission to a card its owner can save, and all the table then holds."""
    job = reserve(store, a_cut_job())
    store.claim(JOB_ID, claim_id="first", now=CREATED_AT)
    assert store.finish(job, claim_id="first", end=replace(DONE, joins_distant_parts=False))
    return sorted(table.scan()["Items"], key=lambda item: (item["pk"], item["sk"]))


def test_the_count_of_cards_is_one_item_more_with_no_name_and_no_expiry_beside_an_older_cut_job_worker(
    dynamodb_store: DynamoDbCutJobStore, table: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e42-t29`, the two orders of its deploys. A worker from before it ends a job without the count, so
    this tub's page has the spending and no card. This worker writes nothing else that such a tub's table did
    not hold, and a tub from before it asks for no item by the count's key."""

    def counts_no_card(_end: CutJobEnd, _role: Role) -> bool:
        return False

    with monkeypatch.context() as older:
        older.setattr(CutJobEnd, "gives_a_card_to", counts_no_card)
        without = _run_a_cut_job(dynamodb_store, table)
    assert dynamodb_store.cards_counted() is None
    assert dynamodb_store.team_month(CalendarMonth(2026, 12)).committed_microusd == 5
    for item in without:
        table.delete_item(Key={"pk": item["pk"], "sk": item["sk"]})

    counted_by: list[str] = []
    client = cast(Any, build_dynamodb_client(region=REGION))

    def writes_the_count(params: dict[str, Any], model: Any, **_: Any) -> None:
        if "'CARDS'" in str(params):
            counted_by.append(model.name)

    client.meta.events.register("before-parameter-build.dynamodb.*", writes_the_count)
    count, *others = _run_a_cut_job(DynamoDbCutJobStore(client, table=TABLE), table)

    assert count == {"pk": "CARDS", "sk": "TEAM", "cards": 1, "counted_since": "2026-12-22"}
    assert others == without
    assert counted_by == ["TransactWriteItems"], "with the job's end or not at all"


def test_another_environments_table_is_asked_once_for_the_teams_month_of_cut_jobs_and_for_nothing_else() -> (
    None
):
    """What prod's page asks of dev (`v1-e42-t29`). The same partition holds the team's days, which name
    accounts, and no policy can keep them apart, so this is what does."""
    asked: list[tuple[str, dict[str, Any]]] = []

    class Records:
        def __getattr__(self, name: str) -> Any:
            def ask(**request: Any) -> Any:
                asked.append((name, request))
                return {"Item": {"committed": {"N": "1200000"}}}

            return ask

    months = DynamoDbTeamMonths(cast(Any, Records()), table="debate-dev-tub-cut")

    assert months.team_month(CalendarMonth(2026, 12)).committed_microusd == 1_200_000

    [(name, request)] = asked
    assert (name, request["TableName"]) == ("get_item", "debate-dev-tub-cut")
    assert request["Key"] == {"pk": {"S": "SPEND#TEAM"}, "sk": {"S": "MONTH#2026-12"}}
    assert [name for name in dir(months) if not name.startswith("_")] == ["team_month"]


def test_a_page_waits_two_seconds_at_the_most_for_another_environments_cut_jobs(
    fake_aws_credentials: None,
) -> None:
    config = cast(Any, build_team_months_client(region=REGION)).meta.config

    assert (config.connect_timeout, config.read_timeout) == (1, 1)
    assert config.retries["total_max_attempts"] == 1


def test_a_cut_result_is_kept_as_two_files_under_its_job(moto_account: None) -> None:
    client = build_result_bucket_client(region=REGION)
    cast(Any, client).create_bucket(Bucket=BUCKET)
    results = S3CutResultStore(client, bucket=BUCKET)
    assert (results.read_manifest(JOB_ID), results.read_document(JOB_ID)) == (None, None)

    results.write(JOB_ID, manifest=b'{"cards": []}', document=b"PK-docx")

    assert results.read_manifest(JOB_ID) == b'{"cards": []}'
    assert results.read_document(JOB_ID) == b"PK-docx"
    listed = cast(Any, client).list_objects_v2(Bucket=BUCKET)["Contents"]
    assert sorted(entry["Key"] for entry in listed) == [
        f"jobs/{JOB_ID}/card.docx",
        f"jobs/{JOB_ID}/card.json",
    ]


def test_deleting_a_cut_result_takes_both_files_of_its_job_and_no_others(moto_account: None) -> None:
    client = build_result_bucket_client(region=REGION)
    cast(Any, client).create_bucket(Bucket=BUCKET)
    results = S3CutResultStore(client, bucket=BUCKET)
    for job_id in (JOB_ID, "f" * 32):
        results.write(job_id, manifest=b"{}", document=b"PK")

    results.delete(JOB_ID)
    results.delete(JOB_ID)

    listed = cast(Any, client).list_objects_v2(Bucket=BUCKET)["Contents"]
    assert sorted(entry["Key"] for entry in listed) == [
        f"jobs/{'f' * 32}/card.docx",
        f"jobs/{'f' * 32}/card.json",
    ]


def test_an_accounts_cut_jobs_are_read_to_the_last_page_of_the_owner_index() -> None:
    """A page left unread would be a student's sentences left behind."""
    pages: list[Mapping[str, Any]] = [
        {"Items": [{"pk": {"S": f"JOB#{'a' * 32}"}}], "LastEvaluatedKey": {"pk": {"S": "somewhere"}}},
        {"Items": [], "LastEvaluatedKey": {"pk": {"S": "further"}}},
        {"Items": [{"pk": {"S": f"JOB#{'b' * 32}"}}]},
    ]
    sent: list[dict[str, Any]] = []

    class Pages(_Answers):
        def query(self, **arguments: Any) -> Mapping[str, Any]:
            sent.append(arguments)
            return pages[len(sent) - 1]

    assert DynamoDbCutJobStore(Pages({}), table=TABLE).jobs_of(ACCOUNT) == ("a" * 32, "b" * 32)
    assert [request.get("ExclusiveStartKey") for request in sent] == [
        None,
        {"pk": {"S": "somewhere"}},
        {"pk": {"S": "further"}},
    ]
    assert {request["IndexName"] for request in sent} == {"owner-created-at"}


def test_a_cut_job_made_as_its_account_is_kept_from_cutting_is_waited_for(
    dynamodb_store: DynamoDbCutJobStore,
) -> None:
    """The submission lands after the removal has read the account's place and before it takes it."""
    dynamodb_store.turn(on=True, at=CREATED_AT)

    class SubmittedMeanwhile:
        def __init__(self) -> None:
            self._client: Any = build_dynamodb_client(region=REGION)
            self.submitted = False

        def __getattr__(self, name: str) -> Any:
            if name == "update_item" and not self.submitted:
                self.submitted = True
                assert dynamodb_store.create(a_cut_job(), caps=ROOMY_CAPS) == CutCreation()
            return getattr(self._client, name)

    removing = DynamoDbCutJobStore(cast(Any, SubmittedMeanwhile()), table=TABLE)

    may_run_until = removing.keep_from_cutting(ACCOUNT, now=CREATED_AT, until=CREATED_AT + timedelta(days=1))

    assert may_run_until == CREATED_AT + LONGEST_JOB


@pytest.mark.parametrize(
    "failure",
    [EXPIRED_LOGIN, SSOTokenLoadError(error_msg="m"), UnauthorizedSSOTokenError(), NoCredentialsError()],
    ids=["expired", "no-login", "login-expired", "no-credentials"],
)
def test_the_coachs_expired_login_says_how_to_sign_in_to_cutting(failure: Exception) -> None:
    client = _Answers(failure)

    for call in (
        DynamoDbCutJobStore(client, table=TABLE, profile="synthetic-accounts").is_on,
        lambda: S3CutResultStore(client, bucket=BUCKET, profile="synthetic-accounts").delete(JOB_ID),
    ):
        with pytest.raises(StoreCredentialsExpired) as expired:
            call()
        assert expired.value.hint == "aws sso login --profile synthetic-accounts"


def test_a_profile_this_machine_does_not_have_is_named_for_cutting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "config"))
    for build in (build_dynamodb_client, build_result_bucket_client):
        with pytest.raises(StoreProfileNotConfigured):
            build(region=REGION, profile="no-such-profile")


class _Answers:
    """A client whose every call gives one answer, or raises it, and is remembered."""

    def __init__(self, answer: Mapping[str, Any] | Exception) -> None:
        self._answer = answer
        self.sent: list[dict[str, Any]] = []

    def _call(self, **arguments: Any) -> Mapping[str, Any]:
        self.sent.append(arguments)
        if isinstance(self._answer, Exception):
            raise self._answer
        return self._answer

    get_item = update_item = transact_write_items = query = delete_item = _call
    get_object = put_object = delete_object = invoke = _call


def test_the_cut_worker_is_started_with_the_job_id_and_nothing_else() -> None:
    client = _Answers({"StatusCode": 202})

    LambdaCutWorkerStarter(client, function="debate-test-tub-cut").start(JOB_ID)

    (sent,) = client.sent
    assert (sent["FunctionName"], sent["InvocationType"]) == ("debate-test-tub-cut", "Event")
    assert json.loads(sent["Payload"]) == {"job_id": JOB_ID}


def test_a_cut_worker_start_that_is_not_accepted_is_an_error() -> None:
    with pytest.raises(StoreUnavailable):
        LambdaCutWorkerStarter(_Answers({"StatusCode": 200}), function="f").start(JOB_ID)
    with pytest.raises(ValueError, match="not a job id"):
        LambdaCutWorkerStarter(_Answers({"StatusCode": 202}), function="f").start('x", "sentence": "y')


def _refused(code: str) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": "arn:aws:iam::000000000000:role/x"}}, "Any")


def _answered(status: int, code: str = "AnyError") -> ClientError:
    return ClientError(
        {"Error": {"Code": code, "Message": "m"}, "ResponseMetadata": {"HTTPStatusCode": status}},  # pyright: ignore[reportArgumentType]
        "Invoke",
    )


@pytest.mark.parametrize(
    ("failure", "certain"),
    [
        (_answered(403, "AccessDeniedException"), True),
        (_answered(429, "TooManyRequestsException"), True),
        (EndpointConnectionError(endpoint_url="https://example.invalid"), True),
        (ConnectTimeoutError(endpoint_url="https://example.invalid"), True),
        (ReadTimeoutError(endpoint_url="https://example.invalid"), False),
        (ConnectionClosedError(endpoint_url="https://example.invalid"), False),
        (_answered(500, "ServiceException"), False),
    ],
    ids=["denied", "throttled", "no-connection", "no-connection-in-time", "no-answer", "cut-off", "a-fault"],
)
def test_only_a_cut_job_start_that_reached_nothing_or_was_refused_is_called_not_started(
    failure: Exception, certain: bool
) -> None:
    with pytest.raises(StoreError) as refused:
        LambdaCutWorkerStarter(_Answers(failure), function="f").start(JOB_ID)

    assert isinstance(refused.value, CutWorkerNotStarted) is certain


def test_a_cut_job_start_is_sent_once(fake_aws_credentials: None) -> None:
    """A second try that was refused would hide a first that was taken."""
    client = cast(Any, build_lambda_client(region=REGION))

    assert client.meta.config.retries["total_max_attempts"] == 1


def test_a_cut_job_that_met_another_at_the_table_is_written_on_the_next_try(
    dynamodb_store: DynamoDbCutJobStore,
) -> None:
    dynamodb_store.turn(on=True, at=CREATED_AT)
    waits: list[float] = []
    met = ClientError(
        {
            "Error": {"Code": "TransactionCanceledException", "Message": "m"},
            "CancellationReasons": [{"Code": "None"}, {"Code": "TransactionConflict"}],
        },  # pyright: ignore[reportArgumentType]
        "TransactWriteItems",
    )

    class MeetsAnotherOnce:
        def __init__(self) -> None:
            self._client: Any = build_dynamodb_client(region=REGION)

        def __getattr__(self, name: str) -> Any:
            if name == "transact_write_items" and not waits:
                return _Answers(met).transact_write_items
            return getattr(self._client, name)

    store = DynamoDbCutJobStore(cast(Any, MeetsAnotherOnce()), table=TABLE, sleep=waits.append)

    assert store.create(a_cut_job(), caps=ROOMY_CAPS) == CutCreation()
    assert len(waits) == 1
    assert store.team_day(DAY)[0].cuts == 1


@pytest.mark.parametrize(
    ("failure", "expected"),
    [
        (_refused("AccessDeniedException"), StoreAccessDenied),
        (_refused("ExpiredTokenException"), StoreCredentialsExpired),
        (_refused("ProvisionedThroughputExceededException"), StoreUnavailable),
        (_refused("TransactionCanceledException"), StoreUnavailable),
        (ConnectTimeoutError(endpoint_url="https://example.invalid"), StoreUnavailable),
    ],
    ids=["denied", "expired", "throttled", "cancelled-for-another-reason", "timed-out"],
)
def test_what_aws_refuses_a_cut_job_is_a_store_error(failure: Exception, expected: type[StoreError]) -> None:
    client = _Answers(failure)
    jobs = DynamoDbCutJobStore(client, table=TABLE)
    results = S3CutResultStore(client, bucket=BUCKET)

    for call in (
        lambda: jobs.create(a_cut_job(), caps=ROOMY_CAPS),
        lambda: jobs.read(JOB_ID),
        lambda: jobs.claim(JOB_ID, claim_id="c", now=CREATED_AT),
        lambda: jobs.finish(a_cut_job(), claim_id="c", end=DONE),
        lambda: jobs.fail_unstarted(a_cut_job(), end=DONE),
        lambda: results.write(JOB_ID, manifest=b"", document=b""),
        lambda: results.read_manifest(JOB_ID),
        jobs.is_on,
        lambda: jobs.count_submission("an-account", CREATED_AT),
        lambda: jobs.count_submission("an-account", CREATED_AT, past_limit=True),
        lambda: jobs.submissions_in_hour("an-account", CREATED_AT),
        lambda: jobs.team_day(DAY),
        lambda: jobs.team_month(CalendarMonth(2026, 12)),
        jobs.cards_counted,
        lambda: jobs.turn(on=True, at=CREATED_AT),
        lambda: jobs.jobs_of(ACCOUNT),
        lambda: jobs.take_off_the_list(JOB_ID, at=DONE.at),
        lambda: jobs.keep_from_cutting(ACCOUNT, now=CREATED_AT, until=DONE.at),
        lambda: _answer(jobs),
        lambda: jobs.delete_job(JOB_ID),
        lambda: results.delete(JOB_ID),
    ):
        with pytest.raises(expected) as refused:
            call()
        assert "arn:aws" not in str(refused.value)


def test_no_log_line_holds_what_the_student_typed(
    dynamodb_store: DynamoDbCutJobStore, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job = a_cut_job(link="https://example.org/a-private-link")

    reserve(dynamodb_store, job)
    dynamodb_store.claim(JOB_ID, claim_id="c", now=CREATED_AT)
    dynamodb_store.read(JOB_ID)
    assert dynamodb_store.finish(job, claim_id="c", end=GAPS)
    assert _answer(dynamodb_store)
    assert "Quarrel" not in repr(dynamodb_store.read(JOB_ID))
    dynamodb_store.take_off_the_list(JOB_ID, at=DONE.at)

    assert "Quarrel" not in caplog.text
    assert "Autonomous weapons" not in caplog.text
    assert "a-private-link" not in caplog.text
    assert "debater.one" not in caplog.text


def test_a_configured_endpoint_does_not_take_a_cut_jobs_calls(
    fake_aws_credentials: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_ENDPOINT_URL", "https://elsewhere.example")
    for client in (
        build_dynamodb_client(region=REGION),
        build_team_months_client(region=REGION),
        build_result_bucket_client(region=REGION),
        build_lambda_client(region=REGION),
    ):
        assert "elsewhere" not in cast(Any, client).meta.endpoint_url
