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

from collections.abc import Sequence
from datetime import date, datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from debate_core.application.tub.feature_requests import FeatureRequest, RequestSent, day_count_ends
from debate_core.integrations.cut_jobs import _code, _composed, _expiry, _transacted
from debate_core.integrations.cut_jobs.kept_for_the_coach import Item, KeptForTheCoach

__all__ = ["DynamoDbFeatureRequests"]

_DAYS: Final = "REQUESTS#DAYS"


class DynamoDbFeatureRequests(KeptForTheCoach[FeatureRequest]):
    """:class:`~debate_core.application.ports.feature_requests.RequestSender`, `RequestsForTheCoach` and
    `RequestEraser` on the one table. The role that signs says which of them it may be."""

    _KIND = "REQUESTS"
    _CALLED = "request"

    def send(self, request: FeatureRequest, *, day: date, most: int) -> RequestSent:
        identity = request.key.rpartition("-")[2]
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
        kept = self._kept_writes(
            request, _expiry(request.ends), username={"S": request.username}, words={"S": request.words}
        )
        with self._asking("TransactWriteItems") as client:
            refused = _transacted(client, [counted, *kept], sleep=self._sleep)
        if not refused:
            return RequestSent.SENT
        today = refused[0]
        if "account_removed" in today:
            return RequestSent.ACCOUNT_REMOVED
        if identity in today.get("sent", {}).get("SS", ()):
            return RequestSent.SENT
        return RequestSent.NO_MORE_TODAY

    def request(self, key: str) -> FeatureRequest | None:
        return self._one(key)

    def mark_done(self, key: str) -> None:
        with self._asking("UpdateItem") as client:
            try:
                client.update_item(
                    TableName=self._table,
                    Key=self._key(key),
                    UpdateExpression="SET done = :yes",
                    ConditionExpression="attribute_exists(pk)",
                    ExpressionAttributeValues={":yes": {"BOOL": True}},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    def delete(self, request: FeatureRequest) -> None:
        self._delete(request)

    def requests_of(self, account: str) -> tuple[str, ...]:
        return self._keys_of(account)

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        for day in days:
            with self._asking("UpdateItem") as client:
                client.update_item(
                    TableName=self._table,
                    Key=_day_key(account, day),
                    UpdateExpression="SET account_removed = :yes, expires_at = :expires REMOVE sent",
                    ExpressionAttributeValues={":yes": {"BOOL": True}, ":expires": _expiry(until)},
                )

    def _of(self, item: Item, key: str, sent_at: datetime) -> FeatureRequest:
        return FeatureRequest(
            key=key,
            sent_at=sent_at,
            account=item["account"]["S"],
            username=item["username"]["S"],
            words=item["words"]["S"],
            is_done=item.get("done", {}).get("BOOL", False),
        )


def _day_key(account: str, day: date) -> dict[str, Any]:
    return _composed(_DAYS, f"DAY#{day.isoformat()}#{account}")
