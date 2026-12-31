"""Debaters' feature requests in the table, on moto and on a client that answers as the service can
(`v1-e42-t31`).

Terraform's own tests hold who may do what to it (`infrastructure/modules/evidence_search/tests`).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from botocore.exceptions import ClientError

from debate_core.application.errors import StoreAccessDenied, StoreUnavailable
from debate_core.application.tub.feature_requests import RequestSent
from debate_core.integrations.cut_jobs import DynamoDbClient, build_dynamodb_client
from debate_core.integrations.cut_jobs.feature_requests import DynamoDbFeatureRequests
from debate_core.testing.contracts.feature_requests import (
    SENDER,
    SENT_AT,
    SENT_ON,
    FeatureRequests,
    FeatureRequestsContract,
    a_request,
    sent,
)
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests

from .test_tub_activity_table import REGION, TABLE, Asked, table

__all__ = ["table"]


@pytest.fixture
def client(table: Any) -> Asked:
    return Asked(build_dynamodb_client(region=REGION))


def requests_on(client: Asked) -> DynamoDbFeatureRequests:
    return DynamoDbFeatureRequests(
        lambda: cast(DynamoDbClient, client), table=TABLE, sleep=lambda _seconds: None
    )


class TestInMemoryFeatureRequests(FeatureRequestsContract):
    @pytest.fixture
    def store(self) -> FeatureRequests:
        return InMemoryFeatureRequests()


class TestDynamoDbFeatureRequests(FeatureRequestsContract):
    @pytest.fixture
    def store(self, client: Asked) -> FeatureRequests:
        return requests_on(client)


def test_each_item_of_a_request_ends_with_it_and_only_one_has_its_words(client: Asked, table: Any) -> None:
    """The whole of every item. A year from noon on December 30 in Chicago; the day's count, two days on."""
    store, one = requests_on(client), a_request(1, sent_at=SENT_AT)
    sent(store, one)

    def held() -> list[dict[str, Any]]:
        return sorted(table.scan()["Items"], key=lambda item: str(item["pk"]))

    sort = f"20261230T180503250000Z#{1:032x}"
    year_on = int(datetime(2027, 12, 30, 18, 5, 3, tzinfo=UTC).timestamp())
    request = {"pk": "REQUESTS", "sk": sort, "expires_at": year_on}
    day = {"pk": "REQUESTS#DAYS", "sk": f"DAY#2026-12-30#{SENDER}"}
    assert held() == [
        request | {"account": SENDER, "username": "debater.one", "words": one.words},
        day | {"sent": {f"{1:032x}"}, "expires_at": int(datetime(2027, 1, 1, 6, tzinfo=UTC).timestamp())},
        {"pk": f"REQUESTS#OF#{SENDER}", "sk": sort, "expires_at": year_on},
    ]

    store.mark_removed(SENDER, [SENT_ON], until=SENT_AT)
    assert held()[1] == day | {"account_removed": True, "expires_at": int(SENT_AT.timestamp())}


def test_two_sends_at_once_cannot_pass_five_and_the_one_that_collided_is_sent_again(client: Asked) -> None:
    """Each has met the other: DynamoDB makes one of the two and cancels the other, which says nothing of its
    condition. Sent again, it finds five."""
    store = requests_on(client)
    for number in range(4):
        sent(store, a_request(number))
    passing_on = client._client  # pyright: ignore[reportPrivateUsage]

    class Colliding:
        collided = False

        def transact_write_items(self, **request: Any) -> Any:
            if not self.collided:
                self.collided = True
                assert sent(store, a_request(5)) is RequestSent.SENT, "the other window's, which came first"
                reasons = [{"Code": "TransactionConflict"}, {"Code": "None"}, {"Code": "None"}]
                raise ClientError(
                    cast(
                        Any,
                        {"Error": {"Code": "TransactionCanceledException"}, "CancellationReasons": reasons},
                    ),
                    "TransactWriteItems",
                )
            return passing_on.transact_write_items(**request)

    assert sent(requests_on(Asked(Colliding())), a_request(6)) is RequestSent.NO_MORE_TODAY
    assert len(store.newest(50)) == 5


def test_the_coachs_list_is_one_read_of_one_key_and_no_scan(client: Asked) -> None:
    store = requests_on(client)
    sent(store, a_request(1))
    client.calls.clear()

    store.newest(51, before=a_request(2).key)

    ((name, asked),) = client.calls
    assert name == "query"
    assert (asked["KeyConditionExpression"], asked["Limit"], asked["ScanIndexForward"]) == (
        "pk = :kind",
        51,
        False,
    )
    assert asked["ExpressionAttributeValues"] == {":kind": {"S": "REQUESTS"}}


def test_every_page_of_an_accounts_requests_is_found() -> None:
    """DynamoDB answers with 1 MB at the most, and says where it stopped, also after an empty page."""
    stopped = {"pk": {"S": f"REQUESTS#OF#{SENDER}"}, "sk": {"S": "a#1"}}
    client = Asked(
        answers=[
            {"Items": [{"sk": {"S": "a#1"}}], "LastEvaluatedKey": stopped},
            {"Items": [], "LastEvaluatedKey": stopped},
            {"Items": [{"sk": {"S": "b#2"}}]},
        ]
    )

    assert requests_on(client).requests_of(SENDER) == ("a-1", "b-2")
    assert [request.get("ExclusiveStartKey") for _, request in client.calls] == [None, stopped, stopped]


def test_an_erasure_deletes_the_request_before_what_finds_it(client: Asked) -> None:
    """Stopped in between, the request is gone and its finder is there for the next run."""
    one = a_request(1)
    sent(requests_on(client), one)
    stopped = Asked(answers=[{}, ClientError({"Error": {"Code": "InternalServerError"}}, "DeleteItem")])

    with pytest.raises(StoreUnavailable):
        requests_on(stopped).erase(SENDER, one.key)

    deleted = [asked["Key"]["pk"]["S"] for _, asked in stopped.calls]
    assert deleted == ["REQUESTS", f"REQUESTS#OF#{SENDER}"]


def test_a_refused_request_says_nothing_of_its_words_or_sender_in_its_error_or_any_log(
    caplog: pytest.LogCaptureFixture, client: Asked
) -> None:
    caplog.set_level(logging.DEBUG)
    one = a_request(1)
    sent(requests_on(client), one)
    denied = ClientError(
        {"Error": {"Code": "AccessDeniedException", "Message": one.words}}, "TransactWriteItems"
    )

    with pytest.raises(StoreAccessDenied) as said:
        sent(requests_on(Asked(answers=[denied])), one)
    with pytest.raises(StoreUnavailable, match="a request this build cannot read") as unread:
        requests_on(Asked(answers=[{"Items": [{"sk": {"S": one.words}}]}])).newest(1)

    told = json.dumps([str(vars(record)) for record in caplog.records]) + str(said.value) + str(unread.value)
    for private in ("made-up idea", SENDER, one.username):
        assert private not in told


def test_a_later_builds_fields_of_a_request_are_left_as_they_are(client: Asked, table: Any) -> None:
    """The second part of `v1-e42-t31` may add an issue's number to a request. This build reads past it."""
    store, one = requests_on(client), a_request(1)
    sent(store, one)
    key = {"pk": "REQUESTS", "sk": one.key.replace("-", "#")}
    table.update_item(Key=key, UpdateExpression="SET issue = :n", ExpressionAttributeValues={":n": 1300})

    store.mark_done(one.key)

    assert [found.is_done for found in store.newest(50)] == [True]
    assert table.get_item(Key=key)["Item"]["issue"] == 1300
    assert store.requests_of(SENDER) == (one.key,)
