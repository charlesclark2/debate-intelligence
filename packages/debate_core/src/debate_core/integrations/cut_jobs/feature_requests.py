"""Debaters' feature requests, in the table of what the site is used for (`v1-e42-t31`).

The cut worker has no permission on `debate-<env>-tub-activity`
(:mod:`~debate_core.integrations.cut_jobs.tub_activity`). Three kinds of item, each with an expiry:

| `pk` | `sk` | What it is | Kept |
|---|---|---|---|
| `REQUESTS` | `<time sent>#<id>` | the words, the account and username, and `done` once it is | 365 days |
| `REQUESTS#OF#<account>` | the same | nothing: it finds an account's requests | 365 days |
| `REQUESTS#DAYS` | `DAY#<day>#<account>` | the ids of what was sent that day, `sent` | 2 days |

An item of the third kind may be a removed account's **mark** instead: `account_removed`, and an expiry.

**The day's item holds the ids, and not only how many,** so that the write which counts a request can also
see that the same form was sent before. A later part may add attributes to a request, such as an issue's
number: this one reads only its own, and changes none it doesn't know.

Nothing reaches a log, and an error names the operation, the table and AWS's code alone.
"""

# The job table's own helpers, which this package shares: a key, an expiry, a transaction and a safe error.
# pyright: reportPrivateUsage=false

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.feature_requests import FeatureRequest, RequestSent, day_count_ends
from debate_core.integrations.cut_jobs import (
    DynamoDbClient,
    _code,
    _composed,
    _expiry,
    _transacted,
    _translated,
)

__all__ = ["DynamoDbFeatureRequests"]

_REQUESTS: Final = "REQUESTS"
_DAYS: Final = "REQUESTS#DAYS"

type _Item = Mapping[str, Mapping[str, Any]]


class DynamoDbFeatureRequests:
    """:class:`~debate_core.application.ports.feature_requests.RequestSender`, `RequestsForTheCoach` and
    `RequestEraser` on the one table. The role that signs says which of them it may be."""

    def __init__(
        self,
        client: Callable[[], DynamoDbClient],
        *,
        table: str,
        profile: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._build = client
        """Called once, by the first to need it: building a client takes a cold start's own time."""
        self._built: DynamoDbClient | None = None
        self._lock = threading.Lock()
        self._table = table
        self._profile = profile
        self._sleep = sleep

    # Sending ------------------------------------------------------------------------------------------

    def send(self, request: FeatureRequest, *, day: date, most: int) -> RequestSent:
        identity = request.key.rpartition("-")[2]
        ends = _expiry(request.ends)
        counted = {
            "Update": {
                "TableName": self._table,
                "Key": _day_key(request.account, day),
                "UpdateExpression": "SET expires_at = :expires ADD sent :one",
                "ConditionExpression": (
                    "attribute_not_exists(account_removed) AND "
                    "(attribute_not_exists(sent) OR (size(sent) < :most AND NOT contains(sent, :id)))"
                ),
                "ExpressionAttributeValues": {
                    ":expires": _expiry(day_count_ends(day)),
                    ":one": {"SS": [identity]},
                    ":id": {"S": identity},
                    ":most": {"N": str(most)},
                },
                "ReturnValuesOnConditionCheckFailure": "ALL_OLD",
            }
        }
        kept = {
            **_request_key(request.key),
            "account": {"S": request.account},
            "username": {"S": request.username},
            "words": {"S": request.words},
            "expires_at": ends,
        }
        finder = {**_finder_key(request.account, request.key), "expires_at": ends}
        with self._asking("TransactWriteItems") as client:
            refused = _transacted(
                client,
                [counted, *({"Put": {"TableName": self._table, "Item": item}} for item in (kept, finder))],
                sleep=self._sleep,
            )
        if not refused:
            return RequestSent.SENT
        today = refused[0]
        if "account_removed" in today:
            return RequestSent.ACCOUNT_REMOVED
        if identity in today.get("sent", {}).get("SS", ()):
            return RequestSent.SENT
        return RequestSent.NO_MORE_TODAY

    # The coach's --------------------------------------------------------------------------------------

    def newest(self, limit: int, *, before: str | None = None) -> tuple[FeatureRequest, ...]:
        """One read. DynamoDB answers with 1 MB at the most, and a page of the longest requests is under
        half of that."""
        after = {} if before is None else {"ExclusiveStartKey": _request_key(before)}
        with self._asking("Query") as client:
            answer = client.query(
                TableName=self._table,
                KeyConditionExpression="pk = :kind",
                ExpressionAttributeValues={":kind": {"S": _REQUESTS}},
                ConsistentRead=True,
                ScanIndexForward=False,
                Limit=limit,
                **after,
            )
        return tuple(map(self._read, answer["Items"]))

    def request(self, key: str) -> FeatureRequest | None:
        """A `Query` for the one key, so that the role needs no other way to read."""
        with self._asking("Query") as client:
            answer = client.query(
                TableName=self._table,
                KeyConditionExpression="pk = :kind AND sk = :this",
                ExpressionAttributeValues={":kind": {"S": _REQUESTS}, ":this": {"S": _sort(key)}},
                ConsistentRead=True,
            )
        return next(map(self._read, answer["Items"]), None)

    def mark_done(self, key: str) -> None:
        with self._asking("UpdateItem") as client:
            try:
                client.update_item(
                    TableName=self._table,
                    Key=_request_key(key),
                    UpdateExpression="SET done = :yes",
                    ConditionExpression="attribute_exists(pk)",
                    ExpressionAttributeValues={":yes": {"BOOL": True}},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    def delete(self, request: FeatureRequest) -> None:
        both = (_request_key(request.key), _finder_key(request.account, request.key))
        with self._asking("TransactWriteItems") as client:
            _transacted(
                client,
                [{"Delete": {"TableName": self._table, "Key": key}} for key in both],
                sleep=self._sleep,
            )

    # Erasing an account's -----------------------------------------------------------------------------

    def requests_of(self, account: str) -> tuple[str, ...]:
        found: list[str] = []
        more: dict[str, Any] = {}
        while True:
            with self._asking("Query") as client:
                answer = client.query(
                    TableName=self._table,
                    KeyConditionExpression="pk = :theirs",
                    ExpressionAttributeValues={":theirs": {"S": _finders(account)}},
                    ConsistentRead=True,
                    **more,
                )
            found.extend(item["sk"]["S"].replace("#", "-") for item in answer["Items"])
            if not answer.get("LastEvaluatedKey"):
                return tuple(found)
            more = {"ExclusiveStartKey": answer["LastEvaluatedKey"]}

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        for day in days:
            with self._asking("UpdateItem") as client:
                client.update_item(
                    TableName=self._table,
                    Key=_day_key(account, day),
                    UpdateExpression="SET account_removed = :yes, expires_at = :expires REMOVE sent",
                    ExpressionAttributeValues={":yes": {"BOOL": True}, ":expires": _expiry(until)},
                )

    def erase(self, account: str, key: str) -> None:
        for one in (_request_key(key), _finder_key(account, key)):
            with self._asking("DeleteItem") as client:
                client.delete_item(TableName=self._table, Key=one)

    # The calls ----------------------------------------------------------------------------------------

    def _read(self, item: _Item) -> FeatureRequest:
        try:
            sort = item["sk"]["S"]
            return FeatureRequest(
                key=sort.replace("#", "-"),
                sent_at=datetime.strptime(sort.partition("#")[0], "%Y%m%dT%H%M%S%fZ").replace(tzinfo=UTC),
                account=item["account"]["S"],
                username=item["username"]["S"],
                words=item["words"]["S"],
                is_done=item.get("done", {}).get("BOOL", False),
            )
        except (KeyError, ValueError):
            raise StoreUnavailable("Query", self._table, "a request this build cannot read") from None

    @contextmanager
    def _asking(self, operation: str) -> Generator[DynamoDbClient]:
        """The client, for one call whose failure is translated."""
        with _translated(operation, self._table, self._profile):
            with self._lock:
                if self._built is None:
                    self._built = self._build()
                client = self._built
            yield client


def _sort(key: str) -> str:
    """The key as the table sorts it: an address can't hold a `#`."""
    return key.replace("-", "#")


def _request_key(key: str) -> dict[str, Any]:
    return _composed(_REQUESTS, _sort(key))


def _finders(account: str) -> str:
    return f"REQUESTS#OF#{account}"


def _finder_key(account: str, key: str) -> dict[str, Any]:
    return _composed(_finders(account), _sort(key))


def _day_key(account: str, day: date) -> dict[str, Any]:
    return _composed(_DAYS, f"DAY#{day.isoformat()}#{account}")
