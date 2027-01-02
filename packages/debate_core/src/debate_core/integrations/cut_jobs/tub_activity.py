"""The table of what the site is used for, `debate-<env>-tub-activity` (`v1-e42-t30`).

A table of its own, which the cut worker has no permission on. Debaters' feature requests (`v1-e42-t31`) and
their reviews of the site (`v1-e42-t32`) are in it too, under partitions of their own.

| `pk` | `sk` | What it is | Kept |
|---|---|---|---|
| `USAGE#DAYS` | `DAY#<day>#<account>` | one debater's six counts for a day | 90 days |
| `USAGE#DEBATERS` | `<account>` | the username, and the day of the last sign-in | 90 days |
| `USAGE#TEAM` | `MONTH#<month>` | the team's six, and the first day counted; no name | 400 days |

An item of the first two kinds may be a removed account's **mark** instead: `account_removed`, an expiry two
days on, and nothing else. A count is only ever added where there is none.

It is here beside the job table because it is spoken to in the same way: nothing reaches a log, and an error
names the operation, the table and AWS's code alone.
"""

# The job table's own helpers, which this package shares: a client, a key, an expiry and a safe error.
# pyright: reportPrivateUsage=false

from __future__ import annotations

import threading
import time
from collections import Counter
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager
from datetime import date, datetime
from typing import Any, Final, Protocol, cast

from botocore.exceptions import ClientError

from debate_core.application.budget import CalendarMonth
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.usage import (
    DayOfUse,
    DebaterSeen,
    MonthOfUse,
    UsageCount,
    day_ends,
    month_ends,
)
from debate_core.integrations.aws_session import AwsSession
from debate_core.integrations.cut_jobs import _client, _code, _composed, _expiry, _translated

__all__ = [
    "IDLE_SECONDS",
    "ActivityClient",
    "DynamoDbUsageCounts",
    "build_activity_client",
    "build_activity_eraser_client",
]

IDLE_SECONDS: Final = 20.0
"""A connection unused for this long is not used again. The other end may have closed it while Lambda had the
function frozen, and a count is sent once, so one sent into it would be lost."""

_DAYS: Final = "USAGE#DAYS"
_DEBATERS: Final = "USAGE#DEBATERS"
_TEAM: Final = "USAGE#TEAM"

_STILL_THERE: Final = "attribute_not_exists(account_removed)"

type _Item = Mapping[str, Mapping[str, Any]]


class ActivityClient(Protocol):
    """The DynamoDB calls the counts need. The tub makes the first two, and `tub users remove` the others."""

    def update_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def query(self, **arguments: Any) -> Mapping[str, Any]: ...

    def delete_item(self, **arguments: Any) -> Mapping[str, Any]: ...

    def close(self) -> None: ...


def build_activity_client(*, region: str, session: AwsSession | None = None) -> ActivityClient:
    """The function's client. A page may be waiting: a second to connect, a second to answer, and no second
    try, which could count twice."""
    return cast(
        ActivityClient,
        _client(
            "dynamodb",
            region,
            session=session,
            connect_timeout=1,
            read_timeout=1,
            retries={"total_max_attempts": 1},
        ),
    )


def build_activity_eraser_client(*, region: str, profile: str) -> ActivityClient:
    """The coach's client, for `tub users remove`. Each of its calls may be made twice."""
    return cast(ActivityClient, _client("dynamodb", region, profile=profile))


class DynamoDbUsageCounts:
    """:class:`~debate_core.application.ports.tub_usage.UsageCounter`, `UsageReader` and `UsageEraser` on the
    one table. The role that signs says which of them it may be."""

    def __init__(
        self,
        client: Callable[[], ActivityClient],
        *,
        table: str,
        profile: str | None = None,
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._build = client
        """Called once, by the first to need it: building a client takes a cold start's own time."""
        self._built: ActivityClient | None = None
        self._lock = threading.Lock()
        self._table = table
        self._profile = profile
        self._monotonic = monotonic
        self._last_used = monotonic()

    # Counting -----------------------------------------------------------------------------------------

    def connect(self) -> None:
        """Ask for a month there never is, which the reading of the counts already allows."""
        with self._asking("Query") as client:
            client.query(**self._one_kind(_TEAM, since="MONTH#none"))

    def count_day(
        self, account: str, day: date, what: UsageCount, by: int, *, most: int | None = None
    ) -> bool:
        condition, values = _STILL_THERE, {":expires": _expiry(day_ends(day)), ":by": {"N": str(by)}}
        if most is not None:
            condition += " AND (attribute_not_exists(#count) OR #count < :most)"
            values[":most"] = {"N": str(most)}
        return self._updated(
            _day_key(account, day),
            UpdateExpression="SET expires_at = :expires ADD #count :by",
            ConditionExpression=condition,
            ExpressionAttributeNames={"#count": what.value},
            ExpressionAttributeValues=values,
        )

    def signed_in(self, account: str, username: str, day: date) -> None:
        self._updated(
            _composed(_DEBATERS, account),
            UpdateExpression="SET username = :username, last_sign_in = :day, expires_at = :expires",
            ConditionExpression=_STILL_THERE,
            ExpressionAttributeValues={
                ":username": {"S": username},
                ":day": {"S": day.isoformat()},
                ":expires": _expiry(day_ends(day)),
            },
        )

    def count_month(self, day: date, what: UsageCount, by: int) -> None:
        month = CalendarMonth.containing(day)
        self._updated(
            _composed(_TEAM, f"MONTH#{month.isoformat()}"),
            UpdateExpression=(
                "SET expires_at = :expires, first_day = if_not_exists(first_day, :day) ADD #count :by"
            ),
            ExpressionAttributeNames={"#count": what.value},
            ExpressionAttributeValues={
                ":expires": _expiry(month_ends(month)),
                ":day": {"S": day.isoformat()},
                ":by": {"N": str(by)},
            },
        )

    # Reading ------------------------------------------------------------------------------------------

    def debaters(self) -> tuple[DebaterSeen, ...]:
        with self._readable():
            return tuple(
                DebaterSeen(
                    item["sk"]["S"], item["username"]["S"], date.fromisoformat(item["last_sign_in"]["S"])
                )
                for item in self._all(_DEBATERS)
            )

    def days(self, *, since: date) -> tuple[DayOfUse, ...]:
        found: list[DayOfUse] = []
        with self._readable():
            for item in self._all(_DAYS, since=f"DAY#{since.isoformat()}"):
                _, day, account = item["sk"]["S"].split("#", 2)
                found.append(DayOfUse(account, date.fromisoformat(day), _counts_of(item)))
        return tuple(found)

    def days_used(self, account: str, *, since: date) -> int:
        """A day is found by its date before its account, so this reads everyone's, and is answered with their
        keys alone: under 100 KB for 15 debaters and 90 days."""
        found = self._all(_DAYS, since=f"DAY#{since.isoformat()}", ProjectionExpression="sk, account_removed")
        return sum(item["sk"]["S"].split("#", 2)[2] == account for item in found)

    def months(self) -> tuple[MonthOfUse, ...]:
        found: list[MonthOfUse] = []
        with self._readable():
            for item in self._all(_TEAM):
                first = date.fromisoformat(item["first_day"]["S"])
                found.append(MonthOfUse(CalendarMonth.containing(first), first, _counts_of(item)))
        return tuple(found)

    # Erasing ------------------------------------------------------------------------------------------

    def delete_day(self, account: str, day: date) -> None:
        with self._asking("DeleteItem") as client:
            client.delete_item(TableName=self._table, Key=_day_key(account, day))

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        emptied = ", ".join(("username", "last_sign_in", *(one.value for one in UsageCount)))
        for key in (*(_day_key(account, day) for day in days), _composed(_DEBATERS, account)):
            self._updated(
                key,
                UpdateExpression=f"SET account_removed = :yes, expires_at = :expires REMOVE {emptied}",
                ExpressionAttributeValues={":yes": {"BOOL": True}, ":expires": _expiry(until)},
            )

    # The calls ----------------------------------------------------------------------------------------

    def _updated(self, key: Mapping[str, Any], **update: Any) -> bool:
        """Make one write; False when its condition refused it."""
        with self._asking("UpdateItem") as client:
            try:
                client.update_item(TableName=self._table, Key=key, **update)
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise
                return False
        return True

    def _one_kind(self, partition: str, *, since: str) -> dict[str, Any]:
        return {
            "TableName": self._table,
            "KeyConditionExpression": "pk = :kind AND sk >= :since",
            "ExpressionAttributeValues": {":kind": {"S": partition}, ":since": {"S": since}},
            "ConsistentRead": True,
        }

    def _all(self, partition: str, *, since: str = "0", **settings: str) -> list[_Item]:
        """Every item of one kind but a removed account's mark, however many answers it takes."""
        found: list[_Item] = []
        more: dict[str, Any] = {}
        while True:
            with self._asking("Query") as client:
                answer = client.query(**self._one_kind(partition, since=since), **settings, **more)
            found.extend(item for item in answer["Items"] if "account_removed" not in item)
            if not answer.get("LastEvaluatedKey"):
                return found
            more = {"ExclusiveStartKey": answer["LastEvaluatedKey"]}

    @contextmanager
    def _asking(self, operation: str) -> Generator[ActivityClient]:
        """The client, with a connection that was not left idle, for one call whose failure is translated."""
        with _translated(operation, self._table, self._profile):
            with self._lock:
                if self._built is None:
                    self._built = self._build()
                elif self._monotonic() - self._last_used > IDLE_SECONDS:
                    self._built.close()
                self._last_used = self._monotonic()
                client = self._built
            yield client

    @contextmanager
    def _readable(self) -> Generator[None]:
        try:
            yield
        except (KeyError, ValueError):
            raise StoreUnavailable("Query", self._table, "a count this build cannot read") from None


def _day_key(account: str, day: date) -> dict[str, Any]:
    return _composed(_DAYS, f"DAY#{day.isoformat()}#{account}")


def _counts_of(item: _Item) -> Counter[UsageCount]:
    return Counter({one: int(item[one.value]["N"]) for one in UsageCount if one.value in item})
