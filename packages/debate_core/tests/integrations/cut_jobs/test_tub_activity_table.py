"""The table of the site's counts, on moto and on a client that answers as the service can (`v1-e42-t30`).

Terraform's own tests hold who may do what to it (`infrastructure/modules/evidence_search/tests`).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any, cast

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from debate_core.application.errors import StoreAccessDenied, StoreUnavailable
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.identity import Role
from debate_core.application.tub.usage import UsageCount
from debate_core.application.tub.usage_page import SiteUsage
from debate_core.integrations.cut_jobs.tub_activity import (
    IDLE_SECONDS,
    ActivityClient,
    DynamoDbUsageCounts,
    build_activity_client,
)
from debate_core.testing.contracts.tub_usage import DAY, DEBATER, UsageCounts, UsageCountsContract
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

REGION, TABLE = "us-east-1", "debate-test-tub-activity"


class Asked:
    """Passes each call on and keeps what it was, or answers it with what the test gives."""

    def __init__(self, client: Any = None, answers: list[Any] | None = None) -> None:
        self._client, self._answers = client, answers or []
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def __getattr__(self, name: str) -> Any:
        def ask(**request: Any) -> Any:
            self.calls.append((name, request))
            if self._client is not None:
                return getattr(self._client, name)(**request)
            answer: Any = self._answers.pop(0) if self._answers else {}
            if isinstance(answer, Exception):
                raise answer
            return answer

        return ask


@pytest.fixture
def table(fake_aws_credentials: None) -> Iterator[Any]:
    """The table with the keys the Terraform gives it."""
    with mock_aws():
        resource: Any = boto3
        yield resource.resource("dynamodb", region_name=REGION).create_table(
            TableName=TABLE,
            KeySchema=[
                {"AttributeName": "pk", "KeyType": "HASH"},
                {"AttributeName": "sk", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[{"AttributeName": name, "AttributeType": "S"} for name in ("pk", "sk")],
            BillingMode="PAY_PER_REQUEST",
        )


@pytest.fixture
def client(table: Any) -> Asked:
    return Asked(build_activity_client(region=REGION))


def counts_on(client: Asked, **settings: Any) -> DynamoDbUsageCounts:
    return DynamoDbUsageCounts(lambda: cast(ActivityClient, client), table=TABLE, **settings)


class TestInMemoryUsageCounts(UsageCountsContract):
    @pytest.fixture
    def counts(self) -> UsageCounts:
        return InMemoryUsageCounts()


class TestDynamoDbUsageCounts(UsageCountsContract):
    @pytest.fixture
    def counts(self, client: Asked) -> UsageCounts:
        return counts_on(client)


def ends(year: int, month: int, day: int) -> int:
    """Midnight in Chicago, in winter."""
    return int(datetime(year, month, day, 6, tzinfo=UTC).timestamp())


def test_each_usage_item_holds_a_number_or_a_day_and_ends_90_or_400_days_after_it_began(
    client: Asked, table: Any
) -> None:
    """The whole of every item, so that nothing else is in one: no card, no search and no time of day."""
    counts = counts_on(client)
    counts.count_day(DEBATER, date(2026, 11, 10), UsageCount.SIGN_INS, 1)
    counts.signed_in(DEBATER, "debater.one", date(2026, 11, 10))
    counts.count_month(date(2026, 11, 10), UsageCount.SIGN_INS, 1)

    def held() -> list[dict[str, Any]]:
        return sorted(table.scan()["Items"], key=lambda item: str(item["pk"] + item["sk"]))

    day = {"pk": "USAGE#DAYS", "sk": f"DAY#2026-11-10#{DEBATER}", "expires_at": ends(2027, 2, 8)}
    line = {"pk": "USAGE#DEBATERS", "sk": DEBATER, "expires_at": ends(2027, 2, 8)}
    month = {
        "pk": "USAGE#TEAM",
        "sk": "MONTH#2026-11",
        "first_day": "2026-11-10",
        "sign_ins": 1,
        "expires_at": ends(2027, 12, 6),
    }
    assert held() == [
        day | {"sign_ins": 1},
        line | {"username": "debater.one", "last_sign_in": "2026-11-10"},
        month,
    ]

    counts.mark_removed(DEBATER, [date(2026, 11, 10)], until=datetime(2026, 11, 12, 6, tzinfo=UTC))

    mark = {"account_removed": True, "expires_at": ends(2026, 11, 12)}
    assert held() == [day | mark, line | mark, month]


def test_the_page_makes_three_reads_for_15_debaters_and_30_days_and_no_scan(client: Asked) -> None:
    counts = counts_on(client)
    for number in range(15):
        counts.signed_in(f"account-{number}", f"debater.{number:02}", DAY)
        for back in range(30):
            counts.count_day(f"account-{number}", DAY - timedelta(days=back), UsageCount.SEARCHES, 1)
    for month in range(1, 13):
        counts.count_month(date(2026, month, 1), UsageCount.SEARCHES, 1)
    client.calls.clear()

    class NoLog:
        def record(self, record: object) -> None: ...

    page = SiteUsage(
        counts=counts, audit=cast(AuditSink, NoLog()), clock=lambda: datetime(2026, 12, 29, 18, tzinfo=UTC)
    ).page(subject="the-coach", role=Role.COACH)

    assert [row.counts[UsageCount.SEARCHES] for row in page.debaters] == [30] * 15
    assert len(page.months) == 12
    assert [name for name, _ in client.calls] == ["query"] * 3


def test_a_read_of_usage_counts_that_was_cut_off_goes_on_from_there() -> None:
    """DynamoDB answers with 1 MB at the most, and says where it stopped."""

    def one_debater(account: str) -> dict[str, Any]:
        return {"sk": {"S": account}, "username": {"S": account}, "last_sign_in": {"S": "2026-12-29"}}

    stopped = {"pk": {"S": "USAGE#DEBATERS"}, "sk": {"S": "a"}}
    client = Asked(
        answers=[
            {"Items": [one_debater("a")], "LastEvaluatedKey": stopped},
            {"Items": [], "LastEvaluatedKey": stopped},
            {"Items": [one_debater("b")]},
        ]
    )

    assert [one.account for one in counts_on(client).debaters()] == ["a", "b"]
    assert [request.get("ExclusiveStartKey") for _, request in client.calls] == [None, stopped, stopped]


def test_a_usage_count_is_sent_once_within_seconds_and_never_into_a_connection_left_idle(
    fake_aws_credentials: None,
) -> None:
    config = cast(Any, build_activity_client(region=REGION)).meta.config
    assert (config.connect_timeout, config.read_timeout) == (1, 1)
    assert config.retries["total_max_attempts"] == 1

    seconds, client = [0.0], Asked()
    counts = counts_on(client, monotonic=lambda: seconds[0])
    for passed in (0, IDLE_SECONDS, IDLE_SECONDS + 1, 1):
        seconds[0] += passed
        counts.count_month(DAY, UsageCount.COPIED, 1)

    assert [name for name, _ in client.calls] == ["update_item"] * 2 + ["close"] + ["update_item"] * 2


def test_a_refused_usage_count_says_nothing_of_whose_it_was_in_its_error_or_any_log(
    caplog: pytest.LogCaptureFixture, client: Asked
) -> None:
    caplog.set_level(logging.DEBUG)
    counts_on(client).signed_in(DEBATER, "debater.one", DAY)
    refused = ClientError({"Error": {"Code": "AccessDeniedException", "Message": DEBATER}}, "UpdateItem")

    with pytest.raises(StoreAccessDenied) as said:
        counts_on(Asked(answers=[refused])).count_day(DEBATER, DAY, UsageCount.COPIED, 1)
    with pytest.raises(StoreUnavailable, match="a count this build cannot read"):
        counts_on(Asked(answers=[{"Items": [{"sk": {"S": "debater.one"}}]}])).debaters()

    logged = json.dumps([str(vars(record)) for record in caplog.records])
    for whose in (DEBATER, "debater.one"):
        assert whose not in str(said.value) + logged
