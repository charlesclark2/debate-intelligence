"""A cut job's three AWS services: the job table, the result bucket and the worker's start (`v1-e42-t02`).

ADR-0021 (1). The tub's function and the cut worker each build these over their own role, which is what
says which of the calls each may make (`v1-e42-t08`).

* :class:`DynamoDbCutJobStore`, the job table. Creating and ending a job are transactions of one write,
  so `v1-e42-t03` can put its spending reservation in the same one.
* :class:`S3CutResultStore`, one card's manifest and `.docx` under `jobs/<job id>/`.
* :class:`LambdaCutWorkerStarter`, an asynchronous invoke whose payload is the job's id and nothing else.

**Nothing here reaches a log.** botocore writes each request's parameters to its own logger at DEBUG,
and one of them is the student's sentence, so every call runs under
:func:`~debate_core.integrations.secrets_manager.quiet_wire_log`. An error names the operation, the
service and AWS's code, never a value.

**Where requests go.** Only to AWS: the clients are built with `ignore_configured_endpoint_urls`, and
with no profile, since both functions sign with their role.
"""

from __future__ import annotations

from collections.abc import Generator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Final, Protocol, cast

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from debate_core.application.cut_jobs.record import (
    QUEUED_LIMIT,
    CutCost,
    CutFailure,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    is_job_id,
)
from debate_core.application.errors import StoreAccessDenied, StoreCredentialsExpired, StoreUnavailable
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_types import CardType
from debate_core.integrations.secrets_manager import quiet_wire_log

__all__ = [
    "RESULT_PREFIX",
    "DynamoDbClient",
    "DynamoDbCutJobStore",
    "LambdaClient",
    "LambdaCutWorkerStarter",
    "ResultBucketClient",
    "S3CutResultStore",
    "build_dynamodb_client",
    "build_lambda_client",
    "build_result_bucket_client",
]

RESULT_PREFIX: Final = "jobs/"
"""Where a job's two files are kept, which is all either role may touch in the bucket."""

_CONFIG: Final = {
    "connect_timeout": 5,
    "read_timeout": 10,
    "retries": {"total_max_attempts": 3, "mode": "standard"},
}

_MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
"""A manifest of one card is some tens of kilobytes; one past this is not one."""

_DOCX_TYPE: Final = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

type _Item = Mapping[str, Mapping[str, Any]]


# ------------------------------------------------------------------------------------------------
# The clients: the calls this module makes, as boto3 spells them
# ------------------------------------------------------------------------------------------------


class DynamoDbClient(Protocol):
    """The three DynamoDB calls a cut job makes."""

    def get_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def update_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def transact_write_items(self, **arguments: Any) -> Mapping[str, Any]: ...


class ResultBucketClient(Protocol):
    """The two S3 calls a cut's result needs."""

    def get_object(self, **arguments: Any) -> Mapping[str, Any]: ...

    def put_object(self, **arguments: Any) -> Mapping[str, Any]: ...


class LambdaClient(Protocol):
    """The one Lambda call that starts the worker."""

    def invoke(self, **arguments: Any) -> Mapping[str, Any]: ...


def build_dynamodb_client(*, region: str) -> DynamoDbClient:
    """A DynamoDB client signed with the function's role."""
    return cast(DynamoDbClient, _client("dynamodb", region))


def build_result_bucket_client(*, region: str) -> ResultBucketClient:
    """An S3 client signed with the function's role."""
    return cast(ResultBucketClient, _client("s3", region))


def build_lambda_client(*, region: str) -> LambdaClient:
    """A Lambda client signed with the function's role."""
    return cast(LambdaClient, _client("lambda", region))


def _client(service: str, region: str) -> object:
    # The botocore-stubs installed here do not list ignore_configured_endpoint_urls (as in
    # debate_core.integrations.sns), and no boto3-stubs package covers these services.
    config = Config(ignore_configured_endpoint_urls=True, **_CONFIG)  # pyright: ignore[reportCallIssue, reportArgumentType]
    session: Any = boto3.session.Session(region_name=region)
    return session.client(service, config=config)


# ------------------------------------------------------------------------------------------------
# The job table
# ------------------------------------------------------------------------------------------------


class DynamoDbCutJobStore:
    """:class:`~debate_core.application.ports.cut_jobs.CutJobStore` on one DynamoDB table."""

    def __init__(self, client: DynamoDbClient, *, table: str) -> None:
        self._client = client
        self._table = table

    def create(self, job: CutJob) -> bool:
        put = {
            "TableName": self._table,
            "Item": _item_of(job),
            "ConditionExpression": "attribute_not_exists(pk)",
        }
        with self._translated("TransactWriteItems"):
            return self._transacted([{"Put": put}])

    def read(self, job_id: str) -> CutJob | None:
        with self._translated("GetItem"):
            answer = self._client.get_item(TableName=self._table, Key=_key(job_id), ConsistentRead=True)
        item = answer.get("Item")
        return self._job(item) if item else None

    def claim(self, job_id: str, *, claim_id: str, now: datetime) -> CutJob | None:
        if not is_job_id(job_id):
            return None
        with self._translated("UpdateItem"):
            try:
                answer = self._client.update_item(
                    TableName=self._table,
                    Key=_key(job_id),
                    UpdateExpression="SET #state = :running, claim_id = :claim, started_at = :now",
                    ConditionExpression="#state = :queued AND created_at > :oldest",
                    ExpressionAttributeNames={"#state": "state"},
                    ExpressionAttributeValues={
                        ":running": {"S": CutState.RUNNING.value},
                        ":queued": {"S": CutState.QUEUED.value},
                        ":claim": {"S": claim_id},
                        ":now": _moment(now),
                        ":oldest": _moment(now - QUEUED_LIMIT),
                    },
                    ReturnValues="ALL_NEW",
                    ReturnValuesOnConditionCheckFailure="ALL_OLD",
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise
                # A claim whose answer was lost is sent again by botocore, and finds itself.
                held: _Item = refused.response.get("Item") or {}
                if held.get("claim_id") != {"S": claim_id}:
                    return None
                return self._job(held)
        return self._job(answer["Attributes"])

    def record_stage(self, job_id: str, *, claim_id: str, stage: CutStage) -> None:
        with self._translated("UpdateItem"):
            try:
                self._client.update_item(
                    TableName=self._table,
                    Key=_key(job_id),
                    UpdateExpression="SET stage = :stage",
                    ConditionExpression="#state = :running AND claim_id = :claim",
                    ExpressionAttributeNames={"#state": "state"},
                    ExpressionAttributeValues={
                        ":stage": {"S": stage.value},
                        ":running": {"S": CutState.RUNNING.value},
                        ":claim": {"S": claim_id},
                    },
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    def finish(self, job_id: str, *, claim_id: str, end: CutJobEnd) -> bool:
        return self._end(
            job_id,
            end,
            condition="#state = :before AND claim_id = :claim",
            values={":before": {"S": CutState.RUNNING.value}, ":claim": {"S": claim_id}},
        )

    def fail_unstarted(self, job_id: str, *, end: CutJobEnd) -> bool:
        return self._end(
            job_id, end, condition="#state = :before", values={":before": {"S": CutState.QUEUED.value}}
        )

    def _end(self, job_id: str, end: CutJobEnd, *, condition: str, values: Mapping[str, Any]) -> bool:
        written = _end_attributes(end)
        update = {
            "TableName": self._table,
            "Key": _key(job_id),
            "UpdateExpression": "SET " + ", ".join(f"#{name} = :{name}" for name in written),
            "ConditionExpression": condition,
            "ExpressionAttributeNames": {f"#{name}": name for name in written},
            "ExpressionAttributeValues": {**{f":{name}": value for name, value in written.items()}, **values},
        }
        with self._translated("TransactWriteItems"):
            return self._transacted([{"Update": update}])

    def _transacted(self, writes: Sequence[Mapping[str, Any]]) -> bool:
        """Make `writes` together; False when the first one's condition refused them.

        boto3 gives each transaction its own token, so one that is sent again is not made twice.
        """
        try:
            self._client.transact_write_items(TransactItems=writes)
        except ClientError as refused:
            reasons = cast("Sequence[Mapping[str, Any]]", refused.response.get("CancellationReasons") or [{}])
            if reasons[0].get("Code") == "ConditionalCheckFailed":
                return False
            raise
        return True

    def _job(self, item: _Item) -> CutJob:
        try:
            return _job_of(item)
        except (KeyError, ValueError, TypeError):
            raise StoreUnavailable("GetItem", self._table, "a record this build cannot read") from None

    @contextmanager
    def _translated(self, operation: str) -> Generator[None]:
        with _translated(operation, self._table):
            yield


def _key(job_id: str) -> dict[str, Any]:
    return {"pk": {"S": f"JOB#{job_id}"}, "sk": {"S": "JOB"}}


def _moment(at: datetime) -> dict[str, str]:
    """An instant, in whole milliseconds since 1970."""
    return {"N": str(round(at.timestamp() * 1000))}


def _item_of(job: CutJob) -> dict[str, Any]:
    """A job as it is first written. `expires_at` is the table's TTL attribute, in whole seconds."""
    item: dict[str, Any] = {
        **_key(job.job_id),
        "job_id": {"S": job.job_id},
        "owner": {"S": job.owner},
        "owner_role": {"S": job.owner_role.value},
        "sentence": {"S": job.sentence},
        "topic_id": {"S": job.topic_id},
        "state": {"S": job.state.value},
        "created_at": _moment(job.created_at),
        "expires_at": {"N": str(int(job.expires_at.timestamp()))},
    }
    if job.link is not None:
        item["link"] = {"S": job.link}
    if job.card_type is not None:
        item["card_type"] = {"S": job.card_type.value}
    return item


def _end_attributes(end: CutJobEnd) -> dict[str, Any]:
    written: dict[str, Any] = {
        "state": {"S": end.state.value},
        "finished_at": _moment(end.at),
        "cost_unknown": {"BOOL": not end.cost.known},
    }
    if end.cost.microusd is not None:
        written["cost_microusd"] = {"N": str(end.cost.microusd)}
    if end.failure is not None:
        written["failure_code"] = {"S": end.failure.value}
    return written


def _job_of(item: _Item) -> CutJob:
    def text(name: str) -> str | None:
        return str(item[name]["S"]) if name in item else None

    def moment(name: str) -> datetime | None:
        return datetime.fromtimestamp(int(item[name]["N"]) / 1000, UTC) if name in item else None

    created_at = moment("created_at")
    if created_at is None:
        raise KeyError("created_at")
    card_type, stage, failure = text("card_type"), text("stage"), text("failure_code")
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
        failure=CutFailure(failure) if failure is not None else None,
        cost=cost,
    )


# ------------------------------------------------------------------------------------------------
# The result bucket and the worker's start
# ------------------------------------------------------------------------------------------------


class S3CutResultStore:
    """:class:`~debate_core.application.ports.cut_jobs.CutResultStore` on one private bucket."""

    def __init__(self, client: ResultBucketClient, *, bucket: str) -> None:
        self._client = client
        self._bucket = bucket

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        with _translated("PutObject", self._bucket):
            for name, body, kind in (
                ("card.docx", document, _DOCX_TYPE),
                ("card.json", manifest, "application/json"),
            ):
                self._client.put_object(
                    Bucket=self._bucket, Key=f"{RESULT_PREFIX}{job_id}/{name}", Body=body, ContentType=kind
                )

    def read_manifest(self, job_id: str) -> bytes | None:
        """The manifest, or None when there is none.

        S3 answers "no such key" only to a role that may list the bucket. The tub's may not, so to it a
        missing result is an access refusal, raised as a store error.
        """
        with _translated("GetObject", self._bucket):
            try:
                answer = self._client.get_object(
                    Bucket=self._bucket, Key=f"{RESULT_PREFIX}{job_id}/card.json"
                )
            except ClientError as refused:
                if _code(refused) in {"NoSuchKey", "404"}:
                    return None
                raise
            with answer["Body"] as body:
                content = bytes(body.read(_MAX_MANIFEST_BYTES + 1))
        if len(content) > _MAX_MANIFEST_BYTES:
            raise StoreUnavailable("GetObject", self._bucket, "a result longer than one card")
        return content


class LambdaCutWorkerStarter:
    """:class:`~debate_core.application.ports.cut_jobs.CutWorkerStarter` by an asynchronous invoke."""

    def __init__(self, client: LambdaClient, *, function: str) -> None:
        self._client = client
        self._function = function

    def start(self, job_id: str) -> None:
        if not is_job_id(job_id):
            raise ValueError("not a job id")
        with _translated("Invoke", self._function):
            answer = self._client.invoke(
                FunctionName=self._function,
                InvocationType="Event",
                Payload=f'{{"job_id": "{job_id}"}}'.encode(),
            )
        if answer.get("StatusCode") != 202:
            raise StoreUnavailable("Invoke", self._function, "an answer that is not Accepted")


# ------------------------------------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------------------------------------

_DENIED: Final = frozenset({"AccessDenied", "AccessDeniedException"})
_NOT_SIGNED_IN: Final = frozenset({"ExpiredToken", "ExpiredTokenException", "UnrecognizedClientException"})


def _code(error: ClientError) -> str:
    return str(error.response.get("Error", {}).get("Code", ""))


@contextmanager
def _translated(operation: str, resource: str) -> Generator[None]:
    """Run one AWS call: nothing of it in botocore's logs, and its failure as a `StoreError`."""
    try:
        with quiet_wire_log():
            yield
    except ClientError as error:
        code = _code(error)
        if code in _DENIED:
            raise StoreAccessDenied(operation, resource) from error
        if code in _NOT_SIGNED_IN:
            raise StoreCredentialsExpired(hint=None) from error
        raise StoreUnavailable(operation, resource, code or "an unknown response") from error
    except BotoCoreError as error:
        raise StoreUnavailable(operation, resource, type(error).__name__) from error
