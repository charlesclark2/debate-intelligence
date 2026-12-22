"""The cut job's table, bucket and worker start, on moto (`v1-e42-t02`).

Both job stores are held to one contract here. The rest is what only the AWS ones have: the table's
layout, which `v1-e42-t08`'s Terraform is written against, the answers AWS gives when it refuses, and the
rule that no log line and no error holds what the student typed.
"""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from typing import Any, cast

import boto3
import pytest
from botocore.exceptions import ClientError, ConnectTimeoutError
from moto import mock_aws

from debate_core.application.cut_jobs.record import CutCost, CutJobEnd
from debate_core.application.errors import (
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreError,
    StoreUnavailable,
)
from debate_core.application.ports.cut_jobs import CutJobStore
from debate_core.integrations.cut_jobs import (
    DynamoDbCutJobStore,
    LambdaCutWorkerStarter,
    S3CutResultStore,
    build_dynamodb_client,
    build_lambda_client,
    build_result_bucket_client,
)
from debate_core.testing.contracts.cut_job_store import CREATED_AT, JOB_ID, CutJobStoreContract, a_cut_job
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore

REGION = "us-east-1"
TABLE = "debate-test-tub-cut"
BUCKET = "debate-test-tub-cut-results-moto"
DONE = CutJobEnd(at=CREATED_AT + timedelta(minutes=3), cost=CutCost(5))


@pytest.fixture
def moto_account(fake_aws_credentials: None) -> Iterator[None]:
    with mock_aws():
        yield


@pytest.fixture
def table(moto_account: None) -> Any:
    """The table with the keys the Terraform gives it."""
    resource: Any = boto3
    made = resource.resource("dynamodb", region_name=REGION).create_table(
        TableName=TABLE,
        KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}, {"AttributeName": "sk", "KeyType": "RANGE"}],
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "sk", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    return made


@pytest.fixture
def dynamodb_store(table: Any) -> DynamoDbCutJobStore:
    return DynamoDbCutJobStore(build_dynamodb_client(region=REGION), table=TABLE)


class TestInMemoryCutJobStore(CutJobStoreContract):
    @pytest.fixture
    def store(self) -> CutJobStore:
        return InMemoryCutJobStore()


class TestDynamoDbCutJobStore(CutJobStoreContract):
    @pytest.fixture
    def store(self, dynamodb_store: DynamoDbCutJobStore) -> CutJobStore:
        return dynamodb_store


def test_a_cut_job_is_one_item_with_its_expiry_seven_days_on(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    dynamodb_store.create(a_cut_job(link="https://example.org/a"))

    item = table.scan()["Items"][0]

    assert (item["pk"], item["sk"]) == (f"JOB#{JOB_ID}", "JOB")
    assert int(item["expires_at"]) == int((CREATED_AT + timedelta(days=7)).timestamp())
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
    dynamodb_store.create(a_cut_job())
    deliveries = 4
    client = cast(Any, OneRequestAtATime(build_dynamodb_client(region=REGION), deliveries))
    store = DynamoDbCutJobStore(client, table=TABLE)

    def deliver(number: int) -> bool:
        return store.claim(JOB_ID, claim_id=f"claim-{number}", now=CREATED_AT) is not None

    with ThreadPoolExecutor(deliveries) as workers:
        claimed = list(workers.map(deliver, range(deliveries)))

    assert claimed.count(True) == 1


def test_a_claim_sent_again_after_a_lost_answer_finds_itself(dynamodb_store: DynamoDbCutJobStore) -> None:
    dynamodb_store.create(a_cut_job())
    first = dynamodb_store.claim(JOB_ID, claim_id="same", now=CREATED_AT)

    assert first is not None
    assert dynamodb_store.claim(JOB_ID, claim_id="same", now=CREATED_AT) == first


def test_a_record_this_build_cannot_read_is_a_store_error_without_its_words(
    dynamodb_store: DynamoDbCutJobStore, table: Any
) -> None:
    dynamodb_store.create(a_cut_job())
    table.update_item(
        Key={"pk": f"JOB#{JOB_ID}", "sk": "JOB"},
        UpdateExpression="SET stage = :later",
        ExpressionAttributeValues={":later": "a-stage-of-a-later-build"},
    )

    with pytest.raises(StoreUnavailable) as refused:
        dynamodb_store.read(JOB_ID)

    assert "later-build" not in str(refused.value)
    assert refused.value.__cause__ is None


def test_a_cut_result_is_kept_as_two_files_under_its_job(moto_account: None) -> None:
    client = build_result_bucket_client(region=REGION)
    cast(Any, client).create_bucket(Bucket=BUCKET)
    results = S3CutResultStore(client, bucket=BUCKET)
    assert results.read_manifest(JOB_ID) is None

    results.write(JOB_ID, manifest=b'{"cards": []}', document=b"PK-docx")

    assert results.read_manifest(JOB_ID) == b'{"cards": []}'
    listed = cast(Any, client).list_objects_v2(Bucket=BUCKET)["Contents"]
    assert sorted(entry["Key"] for entry in listed) == [
        f"jobs/{JOB_ID}/card.docx",
        f"jobs/{JOB_ID}/card.json",
    ]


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

    get_item = update_item = transact_write_items = get_object = put_object = invoke = _call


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
        lambda: jobs.create(a_cut_job()),
        lambda: jobs.read(JOB_ID),
        lambda: jobs.claim(JOB_ID, claim_id="c", now=CREATED_AT),
        lambda: jobs.finish(JOB_ID, claim_id="c", end=DONE),
        lambda: jobs.fail_unstarted(JOB_ID, end=DONE),
        lambda: results.write(JOB_ID, manifest=b"", document=b""),
        lambda: results.read_manifest(JOB_ID),
        lambda: LambdaCutWorkerStarter(client, function="f").start(JOB_ID),
    ):
        with pytest.raises(expected) as refused:
            call()
        assert "arn:aws" not in str(refused.value)


def test_no_log_line_holds_what_the_student_typed(
    dynamodb_store: DynamoDbCutJobStore, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job = a_cut_job(link="https://example.org/a-private-link")

    dynamodb_store.create(job)
    dynamodb_store.claim(JOB_ID, claim_id="c", now=CREATED_AT)
    dynamodb_store.read(JOB_ID)

    assert "Autonomous weapons" not in caplog.text
    assert "a-private-link" not in caplog.text


def test_a_configured_endpoint_does_not_take_a_cut_jobs_calls(
    fake_aws_credentials: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AWS_ENDPOINT_URL", "https://elsewhere.example")
    for client in (
        build_dynamodb_client(region=REGION),
        build_result_bucket_client(region=REGION),
        build_lambda_client(region=REGION),
    ):
        assert "elsewhere" not in cast(Any, client).meta.endpoint_url
