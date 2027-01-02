"""What debaters send the coach, in the table of what the site is used for: feature requests (`v1-e42-t31`)
and reviews of the site (`v1-e42-t32`).

Both are kept in the same way, each under partition keys of its own, which begin with its `_KIND`:

| `pk` | `sk` | What it is |
|---|---|---|
| `<kind>` | `<time sent>#<id>` | the one that was sent, with its words, the account and the username |
| `<kind>#OF#<account>` | the same | nothing: it finds an account's |

Here is what is done to either: the coach's list and delete, and the erasure of a removed account's. How one
is sent is its own module's. Nothing reaches a log, and an error names the operation, the table and AWS's
code alone.
"""

# The job table's own helpers, which this package shares: a key, a transaction and a safe error.
# pyright: reportPrivateUsage=false

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, ClassVar, Protocol

from debate_core.application.errors import StoreUnavailable
from debate_core.integrations.cut_jobs import DynamoDbClient, _composed, _transacted, _translated

__all__ = ["Item", "KeptForTheCoach"]

type Item = Mapping[str, Mapping[str, Any]]


class _Sent(Protocol):
    @property
    def key(self) -> str: ...

    @property
    def account(self) -> str: ...


class KeptForTheCoach[One: _Sent](ABC):
    """One kind of what debaters send. The role that signs says what may be done to it."""

    _KIND: ClassVar[str]
    _CALLED: ClassVar[str]
    """What one is called in an error."""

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

    @abstractmethod
    def _of(self, item: Item, key: str, sent_at: datetime) -> One:
        """The one that `item` holds. A `KeyError` or `ValueError` says that this build cannot read it."""

    # The coach's --------------------------------------------------------------------------------------

    def newest(self, limit: int, *, before: str | None = None) -> tuple[One, ...]:
        """One read. DynamoDB answers with 1 MB at the most, and a page of the longest is under half of
        that."""
        after = {} if before is None else {"ExclusiveStartKey": self._key(before)}
        with self._asking("Query") as client:
            answer = client.query(
                TableName=self._table,
                KeyConditionExpression="pk = :kind",
                ExpressionAttributeValues={":kind": {"S": self._KIND}},
                ConsistentRead=True,
                ScanIndexForward=False,
                Limit=limit,
                **after,
            )
        return tuple(map(self._read, answer["Items"]))

    def _one(self, key: str) -> One | None:
        """A `Query` for the one key, so that the role needs no other way to read."""
        with self._asking("Query") as client:
            answer = client.query(
                TableName=self._table,
                KeyConditionExpression="pk = :kind AND sk = :this",
                ExpressionAttributeValues={":kind": {"S": self._KIND}, ":this": {"S": _sort(key)}},
                ConsistentRead=True,
            )
        return next(map(self._read, answer["Items"]), None)

    def _delete(self, one: One) -> None:
        both = (self._key(one.key), self._finder_key(one.account, one.key))
        with self._asking("TransactWriteItems") as client:
            _transacted(
                client,
                [{"Delete": {"TableName": self._table, "Key": key}} for key in both],
                sleep=self._sleep,
            )

    # Erasing an account's -----------------------------------------------------------------------------

    def _keys_of(self, account: str) -> tuple[str, ...]:
        found: list[str] = []
        more: dict[str, Any] = {}
        while True:
            with self._asking("Query") as client:
                answer = client.query(
                    TableName=self._table,
                    KeyConditionExpression="pk = :theirs",
                    ExpressionAttributeValues={":theirs": {"S": self._finders(account)}},
                    ConsistentRead=True,
                    **more,
                )
            found.extend(item["sk"]["S"].replace("#", "-") for item in answer["Items"])
            if not answer.get("LastEvaluatedKey"):
                return tuple(found)
            more = {"ExclusiveStartKey": answer["LastEvaluatedKey"]}

    def erase(self, account: str, key: str) -> None:
        for one in (self._key(key), self._finder_key(account, key)):
            with self._asking("DeleteItem") as client:
                client.delete_item(TableName=self._table, Key=one)

    # The calls ----------------------------------------------------------------------------------------

    def _kept_writes(
        self, one: One, ends: Mapping[str, Any], **held: Mapping[str, Any]
    ) -> list[dict[str, Any]]:
        """The two writes that keep one: itself with what it `held`, and what finds it."""
        items = (
            {**self._key(one.key), "account": {"S": one.account}, **held, "expires_at": ends},
            {**self._finder_key(one.account, one.key), "expires_at": ends},
        )
        return [{"Put": {"TableName": self._table, "Item": item}} for item in items]

    def _read(self, item: Item) -> One:
        try:
            sort = item["sk"]["S"]
            sent_at = datetime.strptime(sort.partition("#")[0], "%Y%m%dT%H%M%S%fZ").replace(tzinfo=UTC)
            return self._of(item, sort.replace("#", "-"), sent_at)
        except (KeyError, ValueError):
            raise StoreUnavailable("Query", self._table, f"a {self._CALLED} this build cannot read") from None

    @contextmanager
    def _asking(self, operation: str) -> Generator[DynamoDbClient]:
        """The client, for one call whose failure is translated."""
        with _translated(operation, self._table, self._profile):
            with self._lock:
                if self._built is None:
                    self._built = self._build()
                client = self._built
            yield client

    def _key(self, key: str) -> dict[str, Any]:
        return _composed(self._KIND, _sort(key))

    def _finders(self, account: str) -> str:
        return f"{self._KIND}#OF#{account}"

    def _finder_key(self, account: str, key: str) -> dict[str, Any]:
        return _composed(self._finders(account), _sort(key))


def _sort(key: str) -> str:
    """The key as the table sorts it: an address can't hold a `#`."""
    return key.replace("-", "#")
