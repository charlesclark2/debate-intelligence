"""A cut job's three AWS services: the job table, the result bucket and the worker's start (`v1-e42-t02`).

ADR-0021 (1). The tub's function and the cut worker each build these over their own role, which is what
says which of the calls each may make (`v1-e42-t08`).

* :class:`DynamoDbCutJobStore`, the job table. A job is created in one transaction with its spending
  reservation, and ended in one with its settlement (`v1-e42-t03`).
* :class:`S3CutResultStore`, one card's manifest and `.docx` under `jobs/<job id>/`.
* :class:`LambdaCutWorkerStarter`, an asynchronous invoke whose payload is the job's id and nothing else.

**Nothing here reaches a log.** botocore writes each request's parameters to its own logger at DEBUG,
and one of them is the student's sentence, so every call runs under
:func:`~debate_core.integrations.secrets_manager.quiet_wire_log`. An error names the operation, the
service and AWS's code, never a value.

**Where requests go.** Only to AWS: the clients are built with `ignore_configured_endpoint_urls`. Both
functions sign with their role and name no profile. The coach's commands (`v1-e42-t09`) sign with
`debate-<env>-tub-accounts`, and an expired login says how to sign in again.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any, Final, Protocol, cast

import boto3
from botocore.config import Config
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    ConnectTimeoutError,
    CredentialRetrievalError,
    EndpointConnectionError,
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    SSOTokenLoadError,
    TokenRetrievalError,
    UnauthorizedSSOTokenError,
)

from debate_core.application.budget import CalendarMonth
from debate_core.application.cite_answers import CiteAnswers, GapAnswer, StatedDate
from debate_core.application.cite_gaps import GAP_MARKS
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    QUEUED_LIMIT,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutJob,
    CutJobEnd,
    CutStage,
    CutState,
    is_job_id,
)
from debate_core.application.cut_jobs.spending import (
    LONGEST_JOB,
    RESERVED_MICROUSD,
    SUBMISSIONS_AN_HOUR,
    TALLY_LIFETIME,
    CutCaps,
    CutRefusal,
    Settlement,
    Tally,
    job_day,
    job_month,
    reserved_at_anthropic,
    settlement_of,
    submission_hour,
    team_refusal,
)
from debate_core.application.errors import (
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreProfileNotConfigured,
    StoreUnavailable,
)
from debate_core.application.ports.cut_jobs import CardsCounted, CutCreation, CutWorkerNotStarted
from debate_core.application.tub.identity import Role
from debate_core.evidence.card_types import CardType
from debate_core.integrations.aws_session import AwsSession
from debate_core.integrations.secrets_manager import quiet_wire_log
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind, Uncheckable

__all__ = [
    "OWNER_INDEX",
    "RESULT_PREFIX",
    "DynamoDbClient",
    "DynamoDbCutJobStore",
    "DynamoDbTeamMonths",
    "LambdaClient",
    "LambdaCutWorkerStarter",
    "ResultBucketClient",
    "S3CutResultStore",
    "build_dynamodb_client",
    "build_lambda_client",
    "build_result_bucket_client",
    "build_team_months_client",
]

logger = logging.getLogger(__name__)

RESULT_PREFIX: Final = "jobs/"
"""Where a job's two files are kept, which is all either role may touch in the bucket."""

_CONFIG: Final = {
    "connect_timeout": 5,
    "read_timeout": 10,
    "retries": {"total_max_attempts": 3, "mode": "standard"},
}

OWNER_INDEX: Final = "owner-created-at"
"""The table's one index: each job's keys by its owner and when it was made (`modules/tub_cut`)."""

_JOB_PARTITION: Final = "JOB#"

_NO_END: Final = datetime(9999, 1, 1, tzinfo=UTC)
"""Until when a stop shuts the account's place: a moment no cut is asked for after."""

_PLACE_TRIES: Final = 5
"""How often an account's place is read again when a cut of its own changed it. It has one at a time."""

_COLLISION_WAITS: Final = (0.05, 0.1, 0.2, 0.4)
"""Seconds before a transaction that met another on the same item is sent again."""

_NEVER_SENT: Final = (EndpointConnectionError, ConnectTimeoutError, NoCredentialsError)
"""botocore's errors for a request that reached nothing."""

_MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
"""A manifest of one card is some tens of kilobytes; one past this is not one."""

_MAX_DOCUMENT_BYTES: Final = 4 * 1024 * 1024
"""Far past any card's .docx, which is text and one compressed manifest. The tub's function answers with
at most 6 MB, and a file is a third larger inside its answer."""

_EPOCH: Final = datetime(1970, 1, 1, tzinfo=UTC)

_DOCX_TYPE: Final = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

type _Item = Mapping[str, Mapping[str, Any]]


# ------------------------------------------------------------------------------------------------
# The clients: the calls this module makes, as boto3 spells them
# ------------------------------------------------------------------------------------------------


class DynamoDbClient(Protocol):
    """The DynamoDB calls a cut job makes, and the two more that removing an account does."""

    def get_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def update_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def transact_write_items(self, **arguments: Any) -> Mapping[str, Any]: ...

    def query(self, **arguments: Any) -> Mapping[str, Any]: ...

    def delete_item(self, **arguments: Any) -> Mapping[str, Any]: ...


class ResultBucketClient(Protocol):
    """The S3 calls a cut's result needs."""

    def get_object(self, **arguments: Any) -> Mapping[str, Any]: ...

    def put_object(self, **arguments: Any) -> Mapping[str, Any]: ...

    def delete_object(self, **arguments: Any) -> Mapping[str, Any]: ...


class LambdaClient(Protocol):
    """The one Lambda call that starts the worker."""

    def invoke(self, **arguments: Any) -> Mapping[str, Any]: ...


def build_dynamodb_client(
    *, region: str, profile: str | None = None, session: AwsSession | None = None
) -> DynamoDbClient:
    """A DynamoDB client signed with the function's role, or on the coach's Mac with `profile`. Each client
    here is made from `session` when its caller shares one (`v1-e39-t44`), in place of both."""
    return cast(DynamoDbClient, _client("dynamodb", region, profile=profile, session=session))


def build_team_months_client(*, region: str, session: AwsSession | None = None) -> DynamoDbClient:
    """A client for one read of another environment's table, which a page is waiting for: one second to
    connect, one to answer, and no second try (`v1-e42-t29`)."""
    return cast(
        DynamoDbClient,
        _client(
            "dynamodb",
            region,
            session=session,
            connect_timeout=1,
            read_timeout=1,
            retries={"total_max_attempts": 1},
        ),
    )


def build_result_bucket_client(
    *, region: str, profile: str | None = None, session: AwsSession | None = None
) -> ResultBucketClient:
    """An S3 client signed with the function's role, or on the coach's Mac with `profile`."""
    return cast(ResultBucketClient, _client("s3", region, profile=profile, session=session))


def build_lambda_client(*, region: str, session: AwsSession | None = None) -> LambdaClient:
    """A Lambda client signed with the function's role.

    It tries once. A second try that is refused would hide a first one that Lambda may have accepted,
    and whether a student's cut is given back rests on knowing which.
    """
    return cast(LambdaClient, _client("lambda", region, session=session, retries={"total_max_attempts": 1}))


def _client(
    service: str,
    region: str,
    *,
    profile: str | None = None,
    session: AwsSession | None = None,
    **changes: Any,
) -> object:
    # The botocore-stubs installed here do not list ignore_configured_endpoint_urls (as in
    # debate_core.integrations.sns), and no boto3-stubs package covers these services.
    config = Config(ignore_configured_endpoint_urls=True, **{**_CONFIG, **changes})  # pyright: ignore[reportCallIssue, reportArgumentType]
    if session is not None:
        return session.client(service, config=config)
    try:
        own: Any = boto3.session.Session(profile_name=profile, region_name=region)
    except ProfileNotFound:
        raise StoreProfileNotConfigured(profile, setting="--profile") from None
    return own.client(service, config=config)


# ------------------------------------------------------------------------------------------------
# The job table
# ------------------------------------------------------------------------------------------------


class DynamoDbCutJobStore:
    """:class:`~debate_core.application.ports.cut_jobs.CutJobStore` on one DynamoDB table, and its
    :class:`~debate_core.application.ports.cut_jobs.CutSpendReader`.

    | `pk` | `sk` | What it is |
    |---|---|---|
    | `JOB#<job id>` | `JOB` | a job, the only item that holds what a student typed |
    | `SWITCH` | `CUTTING` | the coach's switch |
    | `HOLD#<account>` | `RUNNING` | the job that holds the account's one place, and until when |
    | `HOLD#<account>` | `STOP` | a coach's stop of the account, or that it ended; no time ends one |
    | `RATE#<account>` | `HOUR#<hour>` | its submissions in one clock hour |
    | `SPEND#ACCOUNT#<account>` | `DAY#<day>` | its day's tally |
    | `SPEND#TEAM` | `DAY#<day>`, `MONTH#<month>` | the team's; a day also names its accounts |
    | `CARDS` | `TEAM` | how many cards their owners can save, and since which day; it never expires |
    """

    def __init__(
        self,
        client: DynamoDbClient,
        *,
        table: str,
        profile: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._client = client
        self._table = table
        self._profile = profile
        self._sleep = sleep

    # The switch and the tallies ---------------------------------------------------------------------

    def is_on(self) -> bool:
        item = self._item(_SWITCH)
        return item is not None and item.get("on") == {"BOOL": True}

    def turn(self, *, on: bool, at: datetime) -> None:
        """Set the coach's switch."""
        with self._translated("UpdateItem"):
            self._client.update_item(
                TableName=self._table,
                Key=_SWITCH,
                UpdateExpression="SET #on = :on, changed_at = :at",
                ExpressionAttributeNames={"#on": "on"},
                ExpressionAttributeValues={":on": {"BOOL": on}, ":at": _moment(at)},
            )

    def account_day(self, account: str, day: date) -> Tally:
        return _tally_of(self._item(_account_day_key(account, day)) or {})

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        item = self._item(_team_day_key(day)) or {}
        return _tally_of(item), frozenset(item.get("accounts", {}).get("SS", ()))

    def team_month(self, month: CalendarMonth) -> Tally:
        return _tally_of(self._item(_team_month_key(month)) or {})

    def cards_counted(self) -> CardsCounted | None:
        item = self._item(_CARDS)
        if item is None:
            return None
        try:
            return CardsCounted(int(item["cards"]["N"]), date.fromisoformat(item["counted_since"]["S"]))
        except (KeyError, ValueError):
            raise StoreUnavailable("GetItem", self._table, "a count this build cannot read") from None

    def submissions_in_hour(self, account: str, now: datetime) -> int:
        item = self._item(_hour_key(account, submission_hour(now))) or {}
        return int(item["submissions"]["N"]) if "submissions" in item else 0

    def count_submission(self, account: str, now: datetime, *, past_limit: bool = False) -> bool:
        hour = submission_hour(now)
        key, counted = _hour_key(account, hour), "SET expires_at = :expires ADD submissions :one"
        values = {":expires": _expiry(hour + timedelta(days=1)), ":one": {"N": "1"}}
        with self._translated("UpdateItem"):
            if past_limit:
                answer = self._client.update_item(
                    TableName=self._table,
                    Key=key,
                    UpdateExpression=counted,
                    ExpressionAttributeValues=values,
                    ReturnValues="UPDATED_NEW",
                )
                return int(answer["Attributes"]["submissions"]["N"]) <= SUBMISSIONS_AN_HOUR
            try:
                self._client.update_item(
                    TableName=self._table,
                    Key=key,
                    UpdateExpression=counted,
                    ConditionExpression="attribute_not_exists(submissions) OR submissions < :most",
                    ExpressionAttributeValues={**values, ":most": {"N": str(SUBMISSIONS_AN_HOUR)}},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise
                return False
        return True

    # A coach's stop of one account --------------------------------------------------------------------

    def stopped_since(self, account: str) -> datetime | None:
        item = self._item(_stop_key(account))
        if item is None or item.get("stopped") == {"BOOL": False}:
            return None
        try:
            return _moment_of(item["changed_at"])
        except (KeyError, ValueError):
            raise StoreUnavailable("GetItem", self._table, "a stop this build cannot read") from None

    def stop_cutting(self, account: str, *, at: datetime) -> None:
        """Write the stop, and shut the account's place with it, in one step.

        The stop is what this build's `create` asks. The place is shut for a tub from before `v1-e42-t24`,
        which asks nothing else: at a deploy, or put back to that build. A cut that is running keeps its
        name in `held_before` and its time in `may_run_until`, where a removal looks for it.
        """
        for _ in range(_PLACE_TRIES):
            values = {":never": _moment(_NO_END)}
            if "held_by" in (self._item(_place_key(account)) or {}):
                shut = "SET held_before = held_by, may_run_until = busy_until, busy_until = :never"
                shut, unchanged = f"{shut} REMOVE held_by, expires_at", "attribute_exists(held_by)"
            else:
                shut, unchanged = (
                    "SET busy_until = :never REMOVE expires_at",
                    "attribute_not_exists(held_by)",
                )
            if self._stop_written(
                account, stopped=True, at=at, place=shut, unchanged=unchanged, values=values
            ):
                return
        raise StoreUnavailable("TransactWriteItems", self._table, "the account's cuts kept changing")

    def give_cutting_back(self, account: str, *, at: datetime) -> None:
        """End the stop, and open the place it shut: for the cut it was taken from, or for anyone's next.

        A place in any other state is not the stop's, such as one a removal holds, and is left as it is.
        """
        for _ in range(_PLACE_TRIES):
            place = self._item(_place_key(account)) or {}
            values = {":never": _moment(_NO_END)}
            opened = unchanged = None
            if place.get("busy_until") == values[":never"]:
                unchanged = "busy_until = :never"
                if "held_before" in place and "may_run_until" in place:
                    opened = "SET held_by = held_before, busy_until = may_run_until, expires_at = :expires"
                    over = _moment_of(place["may_run_until"])
                else:
                    opened, over = "SET busy_until = :over, expires_at = :expires", at
                    values[":over"] = _moment(over)
                opened += " REMOVE held_before, may_run_until"
                values[":expires"] = _expiry(over + timedelta(days=1))
            if self._stop_written(
                account, stopped=False, at=at, place=opened, unchanged=unchanged, values=values
            ):
                return
        raise StoreUnavailable("TransactWriteItems", self._table, "the account's cuts kept changing")

    def _stop_written(
        self,
        account: str,
        *,
        stopped: bool,
        at: datetime,
        place: str | None,
        unchanged: str | None,
        values: Mapping[str, Any],
    ) -> bool:
        """Set the stop, with the account's `place` if it is given; False when that was not `unchanged`."""
        writes: list[dict[str, Any]] = [
            {
                "Update": {
                    "TableName": self._table,
                    "Key": _stop_key(account),
                    "UpdateExpression": "SET stopped = :stopped, changed_at = :at",
                    "ExpressionAttributeValues": {":stopped": {"BOOL": stopped}, ":at": _moment(at)},
                }
            }
        ]
        if place is not None:
            writes.append(
                {
                    "Update": {
                        "TableName": self._table,
                        "Key": _place_key(account),
                        "UpdateExpression": place,
                        "ConditionExpression": unchanged,
                        "ExpressionAttributeValues": values,
                    }
                }
            )
        with self._translated("TransactWriteItems"):
            return not self._transacted(writes)

    def forget_stop(self, account: str, *, until: datetime) -> None:
        """Give the stop an expiry. The coach's command line may change this item and not delete it."""
        with self._translated("UpdateItem"):
            try:
                self._client.update_item(
                    TableName=self._table,
                    Key=_stop_key(account),
                    UpdateExpression="SET expires_at = :expires",
                    ConditionExpression="attribute_exists(pk)",
                    ExpressionAttributeValues={":expires": _expiry(until)},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    # The jobs --------------------------------------------------------------------------------------

    def create(self, job: CutJob, *, caps: CutCaps, instead_of: str | None = None) -> CutCreation:
        until = job.created_at + LONGEST_JOB
        put = {
            "TableName": self._table,
            "Item": _item_of(job),
            "ConditionExpression": "attribute_not_exists(pk)",
        }
        switched_on = {
            "TableName": self._table,
            "Key": _SWITCH,
            "ConditionExpression": "#on = :on",
            "ExpressionAttributeNames": {"#on": "on"},
            "ExpressionAttributeValues": {":on": {"BOOL": True}},
        }
        not_stopped = {
            "TableName": self._table,
            "Key": _stop_key(job.owner),
            "ConditionExpression": "attribute_not_exists(pk) OR stopped = :no",
            "ExpressionAttributeValues": {":no": {"BOOL": False}},
        }
        # A refusal is told apart by its place here, so what is added is added last.
        writes = [
            {"Put": put},
            {"ConditionCheck": switched_on},
            {"Update": self._place_taken(job, until, instead_of)},
            {
                "Update": self._reserved(
                    _account_day_key(job.owner, job_day(job.created_at)),
                    job,
                    limit_microusd=None if job.past_limit else caps.account_day_microusd,
                    most_cuts=None if job.past_limit else caps.account_day_cuts,
                )
            },
            {
                "Update": self._reserved(
                    _team_day_key(job_day(job.created_at)),
                    job,
                    limit_microusd=caps.team_day_microusd,
                    account=job.owner,
                )
            },
            {
                "Update": self._reserved(
                    _team_month_key(job_month(job.created_at)), job, limit_microusd=caps.team_month_microusd
                )
            },
            {"ConditionCheck": not_stopped},
        ]
        with self._translated("TransactWriteItems"):
            refused = self._transacted(writes)
        if not refused:
            return CutCreation()
        if 0 in refused:
            return CutCreation(already_there=True)
        if 1 in refused:
            return CutCreation(CutRefusal.TURNED_OFF)
        if 6 in refused:
            # Before the place, which a stop shuts too: no cut that is over gets a new one past a stop.
            return CutCreation(CutRefusal.STOPPED)
        if 2 in refused:
            return CutCreation(CutRefusal.ALREADY_RUNNING, running_job=refused[2].get("held_by", {}).get("S"))
        if 3 in refused:
            return CutCreation(CutRefusal.ACCOUNT_DAY)
        place, limit, used = (
            (4, caps.team_day_microusd, CutRefusal.TEAM_DAY)
            if 4 in refused
            else (5, caps.team_month_microusd, CutRefusal.TEAM_MONTH)
        )
        return CutCreation(
            team_refusal(_tally_of(refused[place]), limit_microusd=limit, now=job.created_at, used=used)
        )

    def _place_taken(self, job: CutJob, until: datetime, instead_of: str | None) -> dict[str, Any]:
        """The account's one running cut becomes `job`, if none is running."""
        free = "attribute_not_exists(pk) OR busy_until <= :now"
        values = {
            ":job": {"S": job.job_id},
            ":until": _moment(until),
            ":now": _moment(job.created_at),
            ":expires": _expiry(until + timedelta(days=1)),
        }
        if instead_of is not None:
            free += " OR held_by = :over"
            values[":over"] = {"S": instead_of}
        return {
            "TableName": self._table,
            "Key": _place_key(job.owner),
            "UpdateExpression": "SET held_by = :job, busy_until = :until, expires_at = :expires",
            "ConditionExpression": free,
            "ExpressionAttributeValues": values,
            "ReturnValuesOnConditionCheckFailure": "ALL_OLD",
        }

    def _reserved(
        self,
        key: Mapping[str, Any],
        job: CutJob,
        *,
        limit_microusd: int | None,
        most_cuts: int | None = None,
        account: str | None = None,
    ) -> dict[str, Any]:
        """One tally with `job`'s whole reservation on it, if that stays within the limits it is given."""
        until = job.created_at + LONGEST_JOB
        room: list[str] = []
        added = "cuts :one, committed :whole, held :whole, at_full_price :one"
        values: dict[str, Any] = {
            ":one": {"N": "1"},
            ":whole": {"N": str(RESERVED_MICROUSD)},
            ":until": _moment(until),
            ":expires": _expiry(until + TALLY_LIFETIME),
        }
        if limit_microusd is not None:
            room.append("(attribute_not_exists(committed) OR committed <= :room)")
            values[":room"] = {"N": str(limit_microusd - RESERVED_MICROUSD)}
        if most_cuts is not None:
            room.append("(attribute_not_exists(cuts) OR cuts < :most)")
            values[":most"] = {"N": str(most_cuts)}
        if account is not None:
            added += ", accounts :account"
            values[":account"] = {"SS": [account]}
        at_anthropic = reserved_at_anthropic(job.sent_to)
        if at_anthropic:
            added += ", anthropic :anthropic"
            values[":anthropic"] = {"N": str(at_anthropic)}
        if job.past_limit:
            added += ", past_limit :one"
        return {
            "TableName": self._table,
            "Key": key,
            "UpdateExpression": f"SET held_until = :until, expires_at = :expires ADD {added}",
            **({"ConditionExpression": " AND ".join(room)} if room else {}),
            "ExpressionAttributeValues": values,
            "ReturnValuesOnConditionCheckFailure": "ALL_OLD",
        }

    def read(self, job_id: str) -> CutJob | None:
        item = self._item(_key(job_id))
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

    def finish(self, job: CutJob, *, claim_id: str, end: CutJobEnd) -> bool:
        return self._end(
            job,
            end,
            condition="#state = :before AND claim_id = :claim",
            values={":before": {"S": CutState.RUNNING.value}, ":claim": {"S": claim_id}},
        )

    def fail_unstarted(self, job: CutJob, *, end: CutJobEnd) -> bool:
        return self._end(
            job, end, condition="#state = :before", values={":before": {"S": CutState.QUEUED.value}}
        )

    # What a student's removal does --------------------------------------------------------------------

    def take_off_the_list(self, job_id: str, *, at: datetime) -> None:
        """One attribute of a record that is there. An update would otherwise write a record that is gone."""
        with self._translated("UpdateItem"):
            try:
                self._client.update_item(
                    TableName=self._table,
                    Key=_key(job_id),
                    UpdateExpression="SET removed_at = :at",
                    ConditionExpression="attribute_exists(pk) AND attribute_not_exists(removed_at)",
                    ExpressionAttributeValues={":at": _moment(at)},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    # What finishing a card's cite does -----------------------------------------------------------------

    def keep_cite_answers(
        self, job_id: str, *, account: str, answers: CiteAnswers, asked_after: datetime
    ) -> bool:
        """One attribute, set whole, so that of two saves at once one stands and never half of each. The
        condition is the owner's and the gaps', so a record that is gone is never written again."""
        finished = _end_attributes(CutJobEnd(answers.at, UNKNOWN_COST, cite_gaps=answers.parts))
        with self._translated("UpdateItem"):
            try:
                self._client.update_item(
                    TableName=self._table,
                    Key=_key(job_id),
                    UpdateExpression="SET cite_answers = :answers",
                    ConditionExpression=(
                        "#owner = :account AND #state = :state AND failure_code = :failure "
                        "AND cite_gaps = :gaps AND created_at > :after AND attribute_not_exists(removed_at)"
                    ),
                    ExpressionAttributeNames={"#owner": "owner", "#state": "state"},
                    ExpressionAttributeValues={
                        ":answers": _answers_attribute(answers),
                        ":account": {"S": account},
                        ":state": finished["state"],
                        ":failure": finished["failure_code"],
                        ":gaps": finished["cite_gaps"],
                        ":after": _moment(asked_after),
                    },
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise
                return False
        return True

    # What removing an account does --------------------------------------------------------------------

    def jobs_of(
        self, account: str, *, since: datetime | None = None, before: datetime | None = None
    ) -> tuple[str, ...]:
        """Read from the owner index, whose items hold a job's keys and nothing a student typed.

        The index is sorted by when a job was made, so a bound is part of the question, and an account's
        older jobs are not read to leave them out.
        """
        asked, values = "#owner = :account", {":account": {"S": account}}
        first = {"N": "0"} if since is None else _moment(since)
        if before is not None:
            # Both ends count in a BETWEEN, and a moment is whole milliseconds.
            asked += " AND created_at BETWEEN :first AND :last"
            values |= {":first": first, ":last": _moment(before - timedelta(milliseconds=1))}
        elif since is not None:
            asked += " AND created_at >= :first"
            values[":first"] = first
        found: list[str] = []
        page: dict[str, Any] = {}
        while True:
            with self._translated("Query"):
                answer = self._client.query(
                    TableName=self._table,
                    IndexName=OWNER_INDEX,
                    KeyConditionExpression=asked,
                    ExpressionAttributeNames={"#owner": "owner"},
                    ExpressionAttributeValues=values,
                    **page,
                )
            found.extend(str(item["pk"]["S"]).removeprefix(_JOB_PARTITION) for item in answer["Items"])
            if not answer.get("LastEvaluatedKey"):
                return tuple(found)
            page = {"ExclusiveStartKey": answer["LastEvaluatedKey"]}

    def keep_from_cutting(self, account: str, *, now: datetime, until: datetime) -> datetime | None:
        """Take the account's one place for no job, so that `create` finds it held.

        What was read is what is replaced: a job made in between changes the place, and then it is read
        again. The place keeps until when its last job may run, for a removal that is run a second time.
        """
        for _ in range(_PLACE_TRIES):
            place = self._item(_place_key(account)) or {}
            held_by, was_running = place.get("held_by"), place.get("may_run_until")
            may_run_until = place.get("busy_until") if held_by else was_running
            values = {":until": _moment(until), ":expires": _expiry(until + timedelta(days=1))}
            sets = "SET busy_until = :until, expires_at = :expires"
            if may_run_until is not None:
                sets += ", may_run_until = :running"
                values[":running"] = dict(may_run_until)
            if held_by is not None:
                sets += " REMOVE held_by"
                unchanged = "held_by = :held AND busy_until = :running"
                values[":held"] = dict(held_by)
            elif was_running is not None:
                unchanged = "attribute_not_exists(held_by) AND may_run_until = :running"
            else:
                unchanged = "attribute_not_exists(held_by) AND attribute_not_exists(may_run_until)"
            with self._translated("UpdateItem"):
                try:
                    self._client.update_item(
                        TableName=self._table,
                        Key=_place_key(account),
                        UpdateExpression=sets,
                        ConditionExpression=unchanged,
                        ExpressionAttributeValues=values,
                    )
                except ClientError as refused:
                    if _code(refused) != "ConditionalCheckFailedException":
                        raise
                    continue
            over = _moment_of(may_run_until) if may_run_until is not None else None
            return over if over is not None and over > now else None
        raise StoreUnavailable("UpdateItem", self._table, "the account's cuts kept changing")

    def delete_job(self, job_id: str) -> None:
        with self._translated("DeleteItem"):
            self._client.delete_item(TableName=self._table, Key=_key(job_id))

    def _end(self, job: CutJob, end: CutJobEnd, *, condition: str, values: Mapping[str, Any]) -> bool:
        written = _end_attributes(end)
        ended = {
            "TableName": self._table,
            "Key": _key(job.job_id),
            "UpdateExpression": "SET " + ", ".join(f"#{name} = :{name}" for name in written),
            "ConditionExpression": condition,
            "ExpressionAttributeNames": {f"#{name}": name for name in written},
            "ExpressionAttributeValues": {**{f":{name}": value for name, value in written.items()}, **values},
        }
        place_given_up = {
            "TableName": self._table,
            "Key": _place_key(job.owner),
            "UpdateExpression": "SET busy_until = :over",
            "ConditionExpression": "held_by = :job",
            "ExpressionAttributeValues": {":over": _moment(end.at), ":job": {"S": job.job_id}},
        }
        settlement = settlement_of(end, job.sent_to, job.owner_role)
        settled = [
            {"Update": self._settled(key, settlement) | {"TableName": self._table}}
            for key in (
                _account_day_key(job.owner, job_day(job.created_at)),
                _team_day_key(job_day(job.created_at)),
                _team_month_key(job_month(job.created_at)),
            )
        ]
        writes = [{"Update": ended}, *settled]
        if end.gives_a_card_to(job.owner_role):
            writes.append({"Update": self._one_more_card(job_day(end.at))})
        with self._translated("TransactWriteItems"):
            refused = self._transacted([*writes, {"Update": place_given_up}])
            if refused and 0 not in refused:
                # Another job holds the account's place by now, so there is nothing to give up.
                refused = self._transacted(writes)
        return not refused

    def _one_more_card(self, day: date) -> dict[str, Any]:
        """The site's count of cards with one more on it (`v1-e42-t29`). The first writes the day it starts,
        and nothing here or elsewhere takes one off, or gives the item an expiry."""
        return {
            "TableName": self._table,
            "Key": _CARDS,
            "UpdateExpression": "SET counted_since = if_not_exists(counted_since, :day) ADD cards :one",
            "ExpressionAttributeValues": {":day": {"S": day.isoformat()}, ":one": {"N": "1"}},
        }

    @staticmethod
    def _settled(key: Mapping[str, Any], settlement: Settlement) -> dict[str, Any]:
        return {
            "Key": key,
            "UpdateExpression": (
                "ADD cuts :cuts, committed :committed, held :held, at_full_price :full, "
                "declined :declined, anthropic :anthropic"
            ),
            "ExpressionAttributeValues": {
                ":cuts": {"N": str(settlement.cuts)},
                ":committed": {"N": str(settlement.committed_microusd)},
                ":held": {"N": str(-RESERVED_MICROUSD)},
                ":full": {"N": str(settlement.at_full_price)},
                ":declined": {"N": str(settlement.declined)},
                ":anthropic": {"N": str(settlement.anthropic_microusd)},
            },
        }

    def _transacted(self, writes: Sequence[Mapping[str, Any]]) -> Mapping[int, _Item]:
        return _transacted(self._client, writes, sleep=self._sleep)

    def _item(self, key: Mapping[str, Any]) -> _Item | None:
        with self._translated("GetItem"):
            answer = self._client.get_item(TableName=self._table, Key=key, ConsistentRead=True)
        return cast("_Item | None", answer.get("Item"))

    def _job(self, item: _Item) -> CutJob:
        try:
            return _job_of(item)
        except (KeyError, ValueError, TypeError):
            raise StoreUnavailable("GetItem", self._table, "a record this build cannot read") from None

    @contextmanager
    def _translated(self, operation: str) -> Generator[None]:
        with _translated(operation, self._table, self._profile):
            yield


def _transacted(
    client: DynamoDbClient, writes: Sequence[Mapping[str, Any]], *, sleep: Callable[[float], None]
) -> Mapping[int, _Item]:
    """Make `writes` together, or none of them.

    Returns the places of those whose condition refused them, each with the item it met where the
    write asked for it; empty when all were made. DynamoDB also cancels a transaction that meets
    another on the same item, which says nothing about its conditions, so that one is sent again.
    boto3 gives each transaction its own token, so one that is sent again is not made twice.
    """
    for wait in (*_COLLISION_WAITS, None):
        try:
            client.transact_write_items(TransactItems=writes)
        except ClientError as error:
            reasons = cast("Sequence[Mapping[str, Any]]", error.response.get("CancellationReasons") or [])
            codes = [reason.get("Code") for reason in reasons]
            if "TransactionConflict" in codes and wait is not None:
                sleep(wait)
                continue
            refused = {
                place: cast(_Item, reasons[place].get("Item") or {})
                for place, code in enumerate(codes)
                if code == "ConditionalCheckFailed"
            }
            if not refused or "TransactionConflict" in codes:
                raise
            return refused
        return {}
    raise AssertionError("the last try returns or raises")


def _composed(partition: str, sort: str) -> dict[str, Any]:
    return {"pk": {"S": partition}, "sk": {"S": sort}}


_SWITCH: Final = _composed("SWITCH", "CUTTING")

_CARDS: Final = _composed("CARDS", "TEAM")
"""In a partition of its own, and not beside the team's totals, which prod's tub may read in dev."""


def _key(job_id: str) -> dict[str, Any]:
    return _composed(f"{_JOB_PARTITION}{job_id}", "JOB")


def _place_key(account: str) -> dict[str, Any]:
    """Where the account's one running cut is named."""
    return _composed(f"HOLD#{account}", "RUNNING")


def _stop_key(account: str) -> dict[str, Any]:
    """Where a coach's stop of the account is kept: beside its place, and never the place itself."""
    return _composed(f"HOLD#{account}", "STOP")


def _hour_key(account: str, hour: datetime) -> dict[str, Any]:
    return _composed(f"RATE#{account}", f"HOUR#{hour:%Y-%m-%dT%H}Z")


def _account_day_key(account: str, day: date) -> dict[str, Any]:
    return _composed(f"SPEND#ACCOUNT#{account}", f"DAY#{day.isoformat()}")


def _team_day_key(day: date) -> dict[str, Any]:
    return _composed("SPEND#TEAM", f"DAY#{day.isoformat()}")


def _team_month_key(month: CalendarMonth) -> dict[str, Any]:
    return _composed("SPEND#TEAM", f"MONTH#{month.isoformat()}")


def _expiry(at: datetime) -> dict[str, str]:
    """The table's TTL attribute, in whole seconds."""
    return {"N": str(int(at.timestamp()))}


def _tally_of(item: _Item) -> Tally:
    def number(name: str) -> int:
        return int(item[name]["N"]) if name in item else 0

    return Tally(
        cuts=number("cuts"),
        committed_microusd=number("committed"),
        held_microusd=number("held"),
        at_full_price=number("at_full_price"),
        held_until=(_moment_of(item["held_until"]) if "held_until" in item else None),
        declined=number("declined"),
        anthropic_microusd=number("anthropic"),
        past_limit=number("past_limit"),
    )


def _moment(at: datetime) -> dict[str, str]:
    """An instant, in whole milliseconds since 1970, cut short and never rounded up.

    A job reserves in the day it was made and settles in the day it reads back, so a moment before
    midnight must not come back as midnight. Integers throughout: a float would round it again.
    """
    return {"N": str((at - _EPOCH) // timedelta(milliseconds=1))}


def _moment_of(number: Mapping[str, Any]) -> datetime:
    return datetime.fromtimestamp(int(number["N"]) / 1000, UTC)


def _item_of(job: CutJob) -> dict[str, Any]:
    """A job as it is first written. Only a job has an `owner`, so the owner index lists jobs alone."""
    item: dict[str, Any] = {
        **_key(job.job_id),
        "job_id": {"S": job.job_id},
        "owner": {"S": job.owner},
        "owner_role": {"S": job.owner_role.value},
        "sentence": {"S": job.sentence},
        "topic_id": {"S": job.topic_id},
        "state": {"S": job.state.value},
        "created_at": _moment(job.created_at),
        "expires_at": _expiry(job.expires_at),
    }
    if job.link is not None:
        item["link"] = {"S": job.link}
    if job.card_type is not None:
        item["card_type"] = {"S": job.card_type.value}
    if job.sent_to is not None:
        item["sent_to"] = {"S": job.sent_to.value}
    if job.username is not None:
        item["username"] = {"S": job.username}
    if job.past_limit:
        # Only when it is so. An older build reads the attributes it knows by name, and this is not one.
        item["past_limit"] = {"BOOL": True}
    return item


def _end_attributes(end: CutJobEnd) -> dict[str, Any]:
    """`end` as the table holds it.

    A job whose card has a gap in its cite (`v1-e42-t26`) is DONE, and is written as a tub from before that
    task must read it: as a cut whose cite could not be confirmed. Such a tub does not know `cite_gaps`, and
    would call the card ready and then find none it may show. :func:`_job_of` reads the two together.
    """
    state, failure = end.state, end.failure
    if end.cite_gaps:
        state, failure = CutState.FAILED, CutFailure.CITE_NOT_CONFIRMED
    written: dict[str, Any] = {
        "state": {"S": state.value},
        "finished_at": _moment(end.at),
        "cost_unknown": {"BOOL": not end.cost.known},
    }
    if end.cost.microusd is not None:
        written["cost_microusd"] = {"N": str(end.cost.microusd)}
    if failure is not None:
        written["failure_code"] = {"S": failure.value}
    if end.passage is not None:
        written["passage_check"] = _passage_attribute(end.passage)
    if end.every_word_underlined is not None:
        written["every_word_underlined"] = {"BOOL": end.every_word_underlined}
    if end.joins_distant_parts is not None:
        written["joins_distant_parts"] = {"BOOL": end.joins_distant_parts}
    if end.cite_gaps:
        written["cite_gaps"] = {"L": [{"S": name} for name in end.cite_gaps]}
    return written


def _passage_attribute(passage: PassageCounts) -> dict[str, Any]:
    """Kinds and counts of what the card's passage goes past, by kind. No word of a page is in it."""
    short = {"may_be_only_an_abstract": {"BOOL": True}} if passage.may_be_only_an_abstract else {}
    counts = {
        one.kind.value: {"M": {"pieces": {"N": str(one.pieces)}, "characters": {"N": str(one.characters)}}}
        for one in passage.missing
    }
    if passage.uncheckable is None:
        return {"M": {"missing": {"M": counts}, **short}}
    missing = {"missing": {"M": counts}} if counts else {}
    return {"M": {"uncheckable": {"S": passage.uncheckable.value}, **missing, **short}}


def _passage_of(item: _Item) -> PassageCounts | None:
    """None when the job made no card, or its record is older than the check (v1-e09-t44).

    `may_be_only_an_abstract` is written only when it is so, and a record older than it (v1-e09-t70) has none.
    One that could not be checked has counts only for what a PDF's raised numbers gave (v1-e09-t77).
    """
    if "passage_check" not in item:
        return None
    kept = item["passage_check"]["M"]
    short = "may_be_only_an_abstract" in kept
    uncheckable = Uncheckable(kept["uncheckable"]["S"]) if "uncheckable" in kept else None
    missing: _Item = kept["missing"]["M"] if "missing" in kept else {}
    return PassageCounts(
        tuple(
            MissingCount(
                kind,
                pieces=int(missing[kind.value]["M"]["pieces"]["N"]),
                characters=int(missing[kind.value]["M"]["characters"]["N"]),
            )
            for kind in TextKind
            if kind.value in missing
        ),
        uncheckable=uncheckable,
        may_be_only_an_abstract=short,
    )


def _failure_of(code: str) -> CutFailure:
    """`code` as this build knows it. The worker may be newer than the tub, and a code the tub refused to
    read would take the student's whole page with it, so one it does not know is our own error."""
    try:
        return CutFailure(code)
    except ValueError:
        logger.warning("a cut job ended with a code this build does not know")
        return CutFailure.INTERNAL_ERROR


def _cite_gaps_of(item: _Item) -> tuple[str, ...]:
    """The parts of the card's cite its record names, in cite order; none on a record from before v1-e42-t26.

    None either when it names one this build has no mark for: its cut then reads as an older tub reads it."""
    named = {str(one["S"]) for one in item["cite_gaps"]["L"]} if "cite_gaps" in item else set[str]()
    return tuple(name for name in GAP_MARKS if name in named) if named <= GAP_MARKS.keys() else ()


def _answers_attribute(answers: CiteAnswers) -> dict[str, Any]:
    """What a person answered for each gap, by part, and when. A part they say the article lacks has
    `none`."""
    given: dict[str, Any] = {}
    for answer in answers.given:
        match answer.value:
            case None:
                kept: dict[str, Any] = {"none": {"BOOL": True}}
            case StatedDate(year=year, month=month, day=day):
                stated = {"year": year, "month": month, "day": day}
                kept = {name: {"N": str(number)} for name, number in stated.items() if number is not None}
            case str(text):
                kept = {"text": {"S": text}}
            case names:
                kept = {
                    "names": {"L": [{"S": name} for name in names]},
                    "organization": {"BOOL": answer.is_organization},
                }
        given[answer.part] = {"M": kept}
    return {"M": {"at": _moment(answers.at), "given": {"M": given}}}


def _answers_of(item: _Item, cite_gaps: tuple[str, ...]) -> CiteAnswers | None:
    """None on a record with none, which is any from before v1-e42-t27.

    None too when they are not ones this build reads, or not for exactly the record's gaps: the card then
    waits for them, and the page opens."""
    if "cite_answers" not in item:
        return None
    try:
        kept = item["cite_answers"]["M"]
        given = kept["given"]["M"]
        answers = CiteAnswers(
            tuple(_answer_of(part, given[part]["M"]) for part in GAP_MARKS if part in given),
            _moment_of(kept["at"]),
        )
        readable = answers.parts == cite_gaps and len(given) == len(cite_gaps)
    except (KeyError, ValueError, TypeError):
        # The error could quote what was typed, so only the fact is logged.
        readable, answers = False, None
    if not readable:
        logger.warning("a cut job's record has answers for its cite that this build does not read")
        return None
    return answers


def _answer_of(part: str, kept: Mapping[str, Mapping[str, Any]]) -> GapAnswer:
    if "none" in kept:
        return GapAnswer(part, None)
    if "year" in kept:
        month, day = (int(kept[name]["N"]) if name in kept else None for name in ("month", "day"))
        return GapAnswer(part, StatedDate(int(kept["year"]["N"]), month, day))
    if "names" in kept:
        names = tuple(str(one["S"]) for one in kept["names"]["L"])
        return GapAnswer(part, names, is_organization=bool(kept["organization"]["BOOL"]))
    return GapAnswer(part, str(kept["text"]["S"]))


def _job_of(item: _Item) -> CutJob:
    def text(name: str) -> str | None:
        return str(item[name]["S"]) if name in item else None

    def moment(name: str) -> datetime | None:
        return _moment_of(item[name]) if name in item else None

    created_at = moment("created_at")
    if created_at is None:
        raise KeyError("created_at")
    card_type, stage, failure = text("card_type"), text("stage"), text("failure_code")
    sent_to, cite_gaps = text("sent_to"), _cite_gaps_of(item)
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
        state=CutState(item["state"]["S"]) if not cite_gaps else CutState.DONE,
        stage=CutStage(stage) if stage is not None else None,
        claim_id=text("claim_id"),
        started_at=moment("started_at"),
        finished_at=moment("finished_at"),
        failure=_failure_of(failure) if failure is not None and not cite_gaps else None,
        cost=cost,
        passage=_passage_of(item),
        # A record older than v1-e42-t15 does not say.
        every_word_underlined=(
            bool(item["every_word_underlined"]["BOOL"]) if "every_word_underlined" in item else None
        ),
        # Nor does one older than v1-e42-t22 say this, which is never read as a no.
        joins_distant_parts=(
            bool(item["joins_distant_parts"]["BOOL"]) if "joins_distant_parts" in item else None
        ),
        cite_gaps=cite_gaps,
        sent_to=ModelCompany(sent_to) if sent_to is not None else None,
        # One older than v1-e42-t23 has no username, and no student could take it off a list.
        username=text("username"),
        removed_at=moment("removed_at"),
        cite_answers=_answers_of(item, cite_gaps),
        past_limit="past_limit" in item and bool(item["past_limit"]["BOOL"]),
    )


class DynamoDbTeamMonths:
    """:class:`~debate_core.application.ports.cut_jobs.TeamMonthReader` on another environment's table
    (`v1-e42-t29`). It can ask for a month of the team's and for no other item."""

    def __init__(self, client: DynamoDbClient, *, table: str) -> None:
        self._table = DynamoDbCutJobStore(client, table=table)

    def team_month(self, month: CalendarMonth) -> Tally:
        return self._table.team_month(month)


# ------------------------------------------------------------------------------------------------
# The result bucket and the worker's start
# ------------------------------------------------------------------------------------------------


class S3CutResultStore:
    """:class:`~debate_core.application.ports.cut_jobs.StudentCutResults` on one private bucket."""

    def __init__(self, client: ResultBucketClient, *, bucket: str, profile: str | None = None) -> None:
        self._client = client
        self._bucket = bucket
        self._profile = profile

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        with _translated("PutObject", self._bucket, self._profile):
            for name, body, kind in (
                ("card.docx", document, _DOCX_TYPE),
                ("card.json", manifest, "application/json"),
            ):
                self._client.put_object(
                    Bucket=self._bucket, Key=f"{RESULT_PREFIX}{job_id}/{name}", Body=body, ContentType=kind
                )

    def read_manifest(self, job_id: str) -> bytes | None:
        return self._read(job_id, "card.json", most=_MAX_MANIFEST_BYTES)

    def read_document(self, job_id: str) -> bytes | None:
        return self._read(job_id, "card.docx", most=_MAX_DOCUMENT_BYTES)

    def _read(self, job_id: str, name: str, *, most: int) -> bytes | None:
        """One of a job's two files, or None when there is none.

        S3 answers "no such key" only to a role that may list the bucket. The tub's may not, so to it a
        missing result is an access refusal, raised as a store error.
        """
        with _translated("GetObject", self._bucket, self._profile):
            try:
                answer = self._client.get_object(Bucket=self._bucket, Key=f"{RESULT_PREFIX}{job_id}/{name}")
            except ClientError as refused:
                if _code(refused) in {"NoSuchKey", "404"}:
                    return None
                raise
            with answer["Body"] as body:
                content = bytes(body.read(most + 1))
        if len(content) > most:
            raise StoreUnavailable("GetObject", self._bucket, "a result longer than one card")
        return content

    def delete(self, job_id: str) -> None:
        """Delete both files. S3 answers a file that is not there as one it deleted."""
        with _translated("DeleteObject", self._bucket, self._profile):
            for name in ("card.docx", "card.json"):
                self._client.delete_object(Bucket=self._bucket, Key=f"{RESULT_PREFIX}{job_id}/{name}")


class LambdaCutWorkerStarter:
    """:class:`~debate_core.application.ports.cut_jobs.CutWorkerStarter` by an asynchronous invoke."""

    def __init__(self, client: LambdaClient, *, function: str) -> None:
        self._client = client
        self._function = function

    def start(self, job_id: str) -> None:
        if not is_job_id(job_id):
            raise ValueError("not a job id")
        with _translated("Invoke", self._function):
            try:
                answer = self._client.invoke(
                    FunctionName=self._function,
                    InvocationType="Event",
                    Payload=f'{{"job_id": "{job_id}"}}'.encode(),
                )
            except (ClientError, *_NEVER_SENT) as error:
                if isinstance(error, ClientError) and not _refused_outright(error):
                    raise
                logger.warning("the cut worker was not started: %s", _code_of(error))
                raise CutWorkerNotStarted from error
        if answer.get("StatusCode") != 202:
            raise StoreUnavailable("Invoke", self._function, "an answer that is not Accepted")


# ------------------------------------------------------------------------------------------------
# Errors
# ------------------------------------------------------------------------------------------------

_DENIED: Final = frozenset({"AccessDenied", "AccessDeniedException"})
_NOT_SIGNED_IN: Final = frozenset({"ExpiredToken", "ExpiredTokenException", "UnrecognizedClientException"})


def _refused_outright(error: ClientError) -> bool:
    """Whether Lambda refused the request itself. A fault on its side leaves the start unknown."""
    return 400 <= int(error.response.get("ResponseMetadata", {}).get("HTTPStatusCode", 0)) < 500


def _code_of(error: ClientError | BotoCoreError) -> str:
    return _code(error) if isinstance(error, ClientError) else type(error).__name__


def _code(error: ClientError) -> str:
    return str(error.response.get("Error", {}).get("Code", ""))


_NO_LOGIN: Final = (
    CredentialRetrievalError,
    NoCredentialsError,
    PartialCredentialsError,
    SSOTokenLoadError,
    TokenRetrievalError,
    UnauthorizedSSOTokenError,
)


@contextmanager
def _translated(operation: str, resource: str, profile: str | None = None) -> Generator[None]:
    """Run one AWS call: nothing of it in botocore's logs, and its failure as a `StoreError`."""
    try:
        with quiet_wire_log():
            yield
    except ClientError as error:
        code = _code(error)
        if code in _DENIED:
            raise StoreAccessDenied(operation, resource, hint=_no_grant_hint(profile)) from error
        if code in _NOT_SIGNED_IN:
            raise StoreCredentialsExpired(hint=_login_hint(profile)) from error
        raise StoreUnavailable(operation, resource, code or "an unknown response") from error
    except _NO_LOGIN as error:
        raise StoreCredentialsExpired(hint=_login_hint(profile)) from error
    except BotoCoreError as error:
        raise StoreUnavailable(operation, resource, type(error).__name__) from error


def _login_hint(profile: str | None) -> str | None:
    return f"aws sso login --profile {profile}" if profile else None


def _no_grant_hint(profile: str | None) -> str | None:
    if profile is None:
        return None
    return (
        f"the profile {profile} is signed in but may not do this yet. Its permission comes with "
        "v1-e42-t09's apply in this environment (docs/runbooks/cut-worker.md)"
    )
