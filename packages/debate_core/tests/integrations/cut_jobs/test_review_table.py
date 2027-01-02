"""Debaters' reviews of the site in the table, on moto and on a client that answers as the service can
(`v1-e42-t32`).

Terraform's own tests hold who may do what to it (`infrastructure/modules/evidence_search/tests`). What a
review shares with a feature request, such as the reading of every page, is
`test_feature_request_table.py`'s.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from botocore.exceptions import ClientError

from debate_core.application.errors import StoreAccessDenied, StoreUnavailable
from debate_core.integrations.cut_jobs import DynamoDbClient, build_dynamodb_client
from debate_core.integrations.cut_jobs.reviews import DynamoDbReviewAsker, DynamoDbReviews
from debate_core.testing.contracts.reviews import (
    ASKED_AT,
    DEBATER,
    Reviews,
    ReviewsContract,
    a_review,
    asked_and_sent,
)
from debate_core.testing.fakes.reviews import InMemoryReviews

from .test_tub_activity_table import REGION, TABLE, Asked, counts_on, table

__all__ = ["table"]


class BothStores(DynamoDbReviews):
    """The two over the one table, as one store."""

    def __init__(self, client: Asked) -> None:
        super().__init__(lambda: cast(DynamoDbClient, client), table=TABLE, sleep=lambda _seconds: None)
        self._asker = DynamoDbReviewAsker(counts_on(client), table=TABLE)

    def last_asked(self, account: str) -> datetime | None:
        return self._asker.last_asked(account)

    def ask(self, account: str, asking: str, *, at: datetime) -> bool:
        return self._asker.ask(account, asking, at=at)


@pytest.fixture
def client(table: Any) -> Asked:
    return Asked(build_dynamodb_client(region=REGION))


class TestInMemoryReviews(ReviewsContract):
    @pytest.fixture
    def store(self) -> Reviews:
        return InMemoryReviews()


class TestDynamoDbReviews(ReviewsContract):
    @pytest.fixture
    def store(self, client: Asked) -> Reviews:
        return BothStores(client)


def test_each_item_of_a_review_ends_after_a_year_and_only_one_has_its_words(
    client: Asked, table: Any
) -> None:
    """The whole of every item, and every call that was made: none of them a scan."""
    store, one = BothStores(client), a_review(1, sent_at=ASKED_AT)
    asked_and_sent(store, one)
    assert {name for name, _ in client.calls} == {"update_item", "transact_write_items"}

    def held() -> list[dict[str, Any]]:
        return sorted(table.scan()["Items"], key=lambda item: str(item["pk"]))

    sort = f"20261231T180503250000Z#{1:032x}"
    year_on = {"expires_at": int(datetime(2027, 12, 31, 18, 5, 3, tzinfo=UTC).timestamp())}
    asked = {"pk": "REVIEWS#ASKED", "sk": DEBATER}
    moment = {"asked_at": int(ASKED_AT.timestamp() * 1000)}
    assert held() == [
        {"pk": "REVIEWS", "sk": sort, "account": DEBATER, "username": "debater.one"}
        | {"helped": "a-little", "words": one.words}
        | year_on,
        asked | moment | {"asking": f"{1:032x}", "answered": True} | year_on,
        {"pk": f"REVIEWS#OF#{DEBATER}", "sk": sort} | year_on,
    ]

    store.mark_removed(DEBATER, until=ASKED_AT)
    assert held()[1] == asked | {"account_removed": True, "expires_at": int(ASKED_AT.timestamp())}


def test_a_debaters_page_reads_the_one_item_of_theirs(client: Asked) -> None:
    store = BothStores(client)
    store.ask(DEBATER, "a" * 32, at=ASKED_AT)
    client.calls.clear()

    store.last_asked(DEBATER)

    ((name, asked),) = client.calls
    assert (name, asked["KeyConditionExpression"]) == ("query", "pk = :kind AND sk = :this")
    assert asked["ExpressionAttributeValues"] == {":kind": {"S": "REVIEWS#ASKED"}, ":this": {"S": DEBATER}}


def test_an_answer_that_met_another_write_is_sent_again(client: Asked) -> None:
    """DynamoDB cancels one of two that touch the same item, and says nothing of its condition."""
    store, one = BothStores(client), a_review(1)
    store.ask(DEBATER, one.key[-32:], at=ASKED_AT)
    passing_on = client._client  # pyright: ignore[reportPrivateUsage]

    class Colliding:
        collided = False

        def transact_write_items(self, **request: Any) -> Any:
            if not self.collided:
                self.collided = True
                reasons = [{"Code": "TransactionConflict"}, {"Code": "None"}, {"Code": "None"}]
                raise ClientError(
                    cast(
                        Any,
                        {"Error": {"Code": "TransactionCanceledException"}, "CancellationReasons": reasons},
                    ),
                    "TransactWriteItems",
                )
            return passing_on.transact_write_items(**request)

    assert BothStores(Asked(Colliding())).send(one)
    assert list(store.newest(50)) == [one]


def test_a_refused_review_says_nothing_of_its_words_answer_or_sender_in_its_error_or_any_log(
    caplog: pytest.LogCaptureFixture, client: Asked
) -> None:
    caplog.set_level(logging.DEBUG)
    one = a_review(1)
    asked_and_sent(BothStores(client), one)
    denied = ClientError(
        {"Error": {"Code": "AccessDeniedException", "Message": one.words}}, "TransactWriteItems"
    )

    with pytest.raises(StoreAccessDenied) as said:
        BothStores(Asked(answers=[denied])).send(one)
    unreadable = {"sk": {"S": one.key.replace("-", "#")}, "words": {"S": one.words}}
    with pytest.raises(StoreUnavailable, match="a review this build cannot read") as unread:
        BothStores(Asked(answers=[{"Items": [unreadable]}])).newest(1)

    told = json.dumps([str(vars(record)) for record in caplog.records]) + str(said.value) + str(unread.value)
    for private in ("A made-up", DEBATER, one.username, one.helped.value, repr(one.words)):
        assert private not in told + repr(one).replace(one.key, "")
