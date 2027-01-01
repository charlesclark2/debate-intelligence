"""Debaters' reviews of the site, in the table of what the site is used for (`v1-e42-t32`).

The cut worker has no permission on `debate-<env>-tub-activity`
(:mod:`~debate_core.integrations.cut_jobs.tub_activity`). Three kinds of item, each with an expiry:

| `pk` | `sk` | What it is | Kept |
|---|---|---|---|
| `REVIEWS` | `<time sent>#<id>` | the answer, the words if any, the account and the username | 365 days |
| `REVIEWS#OF#<account>` | the same | nothing: it finds an account's reviews | 365 days |
| `REVIEWS#ASKED` | `<account>` | when it was last asked, with which id, and whether that was answered | 365 days |

An item of the third kind may be a removed account's **mark** instead: `account_removed`, and an expiry.

Every write to the third kind has a condition on what is there, so no order of two windows' writes can ask
twice or keep two reviews for one asking. Nothing reaches a log, and an error names the operation, the table
and AWS's code alone.
"""

# The job table's own helpers, which this package shares: a key, an expiry, a moment and a transaction.
# pyright: reportPrivateUsage=false

from __future__ import annotations

from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.reviews import ASKED_AGAIN_AFTER, REVIEWS_KEPT, Helped, SiteReview
from debate_core.integrations.cut_jobs import _code, _composed, _expiry, _moment, _moment_of, _transacted
from debate_core.integrations.cut_jobs.kept_for_the_coach import Item, KeptForTheCoach
from debate_core.integrations.cut_jobs.tub_activity import DynamoDbUsageCounts

__all__ = ["DynamoDbReviewAsker", "DynamoDbReviews"]

_ASKED: Final = "REVIEWS#ASKED"
_STILL_THERE: Final = "attribute_not_exists(account_removed)"


class DynamoDbReviewAsker:
    """:class:`~debate_core.application.ports.reviews.ReviewAsker`, over the counts' own connection: a page is
    waiting. That one is opened as the function starts, is never one that was left idle, gives up within
    seconds and tries nothing twice."""

    def __init__(self, counts: DynamoDbUsageCounts, *, table: str) -> None:
        self._counts = counts
        self._table = table

    def last_asked(self, account: str) -> datetime | None:
        with self._counts._asking("Query") as client:
            answer = client.query(
                TableName=self._table,
                KeyConditionExpression="pk = :kind AND sk = :this",
                ExpressionAttributeValues={":kind": {"S": _ASKED}, ":this": {"S": account}},
                ConsistentRead=True,
            )
        try:
            return next((_moment_of(one["asked_at"]) for one in answer["Items"] if "asked_at" in one), None)
        except (KeyError, ValueError):
            raise StoreUnavailable("Query", self._table, "an asking this build cannot read") from None

    def ask(self, account: str, asking: str, *, at: datetime) -> bool:
        with self._counts._asking("UpdateItem") as client:
            try:
                client.update_item(
                    TableName=self._table,
                    Key=_asked_key(account),
                    UpdateExpression=(
                        "SET asked_at = :now, asking = :asking, expires_at = :expires REMOVE answered"
                    ),
                    ConditionExpression=(
                        f"{_STILL_THERE} AND (attribute_not_exists(asked_at) OR asked_at <= :long_ago)"
                    ),
                    ExpressionAttributeValues={
                        **_from_now(at),
                        ":asking": {"S": asking},
                        ":long_ago": _moment(at - ASKED_AGAIN_AFTER),
                    },
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise
                return False
        return True


class DynamoDbReviews(KeptForTheCoach[SiteReview]):
    """:class:`~debate_core.application.ports.reviews.ReviewTaker`, `ReviewsForTheCoach` and `ReviewEraser` on
    the one table. The role that signs says which of them it may be."""

    _KIND = "REVIEWS"
    _CALLED = "review"

    def send(self, review: SiteReview) -> bool:
        asking = {"S": review.key.rpartition("-")[2]}
        answered = {
            "Update": {
                "TableName": self._table,
                "Key": _asked_key(review.account),
                "UpdateExpression": "SET asked_at = :now, expires_at = :expires, answered = :yes",
                "ConditionExpression": (
                    f"{_STILL_THERE} AND asking = :asking AND attribute_not_exists(answered)"
                ),
                "ExpressionAttributeValues": {
                    **_from_now(review.sent_at),
                    ":asking": asking,
                    ":yes": {"BOOL": True},
                },
                "ReturnValuesOnConditionCheckFailure": "ALL_OLD",
            }
        }
        words = {"words": {"S": review.words}} if review.words else {}
        kept = self._kept_writes(
            review,
            _expiry(review.ends),
            username={"S": review.username},
            helped={"S": review.helped.value},
            **words,
        )
        with self._asking("TransactWriteItems") as client:
            refused = _transacted(client, [answered, *kept], sleep=self._sleep)
        return not refused or (refused[0].get("asking") == asking and "answered" in refused[0])

    def not_now(self, account: str, asking: str, *, at: datetime) -> None:
        with self._asking("UpdateItem") as client:
            try:
                client.update_item(
                    TableName=self._table,
                    Key=_asked_key(account),
                    UpdateExpression="SET asked_at = :now, expires_at = :expires",
                    ConditionExpression=(
                        f"{_STILL_THERE} AND asking = :asking AND attribute_not_exists(answered)"
                    ),
                    ExpressionAttributeValues={**_from_now(at), ":asking": {"S": asking}},
                )
            except ClientError as refused:
                if _code(refused) != "ConditionalCheckFailedException":
                    raise

    def review(self, key: str) -> SiteReview | None:
        return self._one(key)

    def delete(self, review: SiteReview) -> None:
        self._delete(review)

    def reviews_of(self, account: str) -> tuple[str, ...]:
        return self._keys_of(account)

    def mark_removed(self, account: str, *, until: datetime) -> None:
        with self._asking("UpdateItem") as client:
            client.update_item(
                TableName=self._table,
                Key=_asked_key(account),
                UpdateExpression=(
                    "SET account_removed = :yes, expires_at = :expires REMOVE asked_at, asking, answered"
                ),
                ExpressionAttributeValues={":yes": {"BOOL": True}, ":expires": _expiry(until)},
            )

    def _of(self, item: Item, key: str, sent_at: datetime) -> SiteReview:
        return SiteReview(
            key=key,
            sent_at=sent_at,
            account=item["account"]["S"],
            username=item["username"]["S"],
            helped=Helped(item["helped"]["S"]),
            words=item["words"]["S"] if "words" in item else "",
        )


def _asked_key(account: str) -> dict[str, Any]:
    return _composed(_ASKED, account)


def _from_now(at: datetime) -> dict[str, Any]:
    return {":now": _moment(at), ":expires": _expiry(at + REVIEWS_KEPT)}
