"""The AWS bill sorted into models, hosting and the rest, over hand-made Cost Explorer answers (`v1-e05-t27`).

The amounts are invented. No request leaves the machine: the client is a hand-written one, but for the
missing profile, which boto3 refuses before it would ask anything.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError, UnauthorizedSSOTokenError

from debate_core.application.errors import (
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreError,
    StoreProfileNotConfigured,
    StoreUnavailable,
)
from debate_core.integrations.cost_explorer import CostExplorerBill, build_cost_explorer_client

FIRST, END = date(2026, 12, 1), date(2026, 12, 10)

BY_SERVICE = {
    ("", "Claude Sonnet 4.6 (Amazon Bedrock Edition)"): "30.00",
    ("", "Claude Sonnet 9.9 (Amazon Bedrock Edition)"): "8.00",  # a model nobody has listed yet
    ("", "Amazon Bedrock"): "1.50",  # Titan's 0.50, and 1.00 of another project's Nova
    ("dev", "Amazon Simple Storage Service"): "6.00",
    ("prod", "AWS Key Management Service"): "3.00",
    ("shared", "AWS Key Management Service"): "1.00",
    ("staging", "Amazon DynamoDB"): "2.00",  # another project's Environment tag
    ("", "Amazon Elastic Container Service"): "4.00",  # our ARM task's 2.75, and 1.25 of x86
    ("", "Amazon Elastic Compute Cloud - Compute"): "50.00",
    ("", "Amazon Simple Queue Service"): "0.0000004",
}
BY_USAGE_TYPE = {
    ("", "USE1-MP:USE1_InputTokenCount-Units"): "38.00",
    ("", "USE1-TitanEmbeddingV2-Text-input-tokens"): "0.50",
    ("", "USE1-NovaMicro-input-tokens"): "1.00",
    ("", "USE1-Fargate-ARM-vCPU-Hours:perCPU"): "2.00",
    ("", "USE1-Fargate-ARM-GB-Hours"): "0.50",
    ("", "USE1-Fargate-EphemeralStorage-GB-Hours"): "0.25",
    ("", "USE1-Fargate-vCPU-Hours:perCPU"): "1.25",
    ("", "BoxUsage:r6g.large"): "50.00",
    ("dev", "TimedStorage-ByteHrs"): "6.00",
}


def answer(charges: Mapping[tuple[str, str], str], **extra: str) -> dict[str, Any]:
    groups = [
        {"Keys": [f"Environment${tag}", name], "Metrics": {"UnblendedCost": {"Amount": usd, "Unit": "USD"}}}
        for (tag, name), usd in charges.items()
    ]
    return {"ResultsByTime": [{"Groups": groups}], **extra}


class HandClient:
    def __init__(self, **extra: str) -> None:
        self.requests: list[dict[str, Any]] = []
        self._extra = extra

    def get_cost_and_usage(self, **request: Any) -> Mapping[str, Any]:
        self.requests.append(request)
        by_service = request["GroupBy"][1]["Key"] == "SERVICE"
        return answer(BY_SERVICE if by_service else BY_USAGE_TYPE, **self._extra)


def test_every_charge_is_sorted_once_with_two_requests() -> None:
    client = HandClient()

    bill = CostExplorerBill(client, profile="debate-dev").bill(FIRST, END)

    assert bill.models_usd == pytest.approx(38.50)  # 30 + 8 + Titan's 0.50
    assert bill.hosting_tagged_usd == pytest.approx(10.00)  # 6 + 3 + 1
    assert bill.hosting_fargate_usd == pytest.approx(2.75)
    assert [(service, round(usd, 4)) for service, usd in bill.others] == [
        ("Amazon Elastic Compute Cloud - Compute", 50.0),
        ("Amazon DynamoDB", 2.0),
        ("Amazon Elastic Container Service", 1.25),
        ("Amazon Bedrock", 1.0),
    ]
    # Every charge in one place: the answer's own sum.
    parts = (bill.models_usd, bill.hosting_tagged_usd, bill.hosting_fargate_usd, *dict(bill.others).values())
    assert sum(parts) == pytest.approx(sum(float(usd) for usd in BY_SERVICE.values()), abs=0.001)
    assert len(client.requests) == 2
    assert {tuple(request["TimePeriod"].values()) for request in client.requests} == {
        ("2026-12-01", "2026-12-10")
    }


class RefusingClient:
    def __init__(self, error: Exception) -> None:
        self._error = error

    def get_cost_and_usage(self, **request: Any) -> Mapping[str, Any]:
        raise self._error


def refused(code: str) -> ClientError:
    message = "User: arn:aws:sts::111122223333:assumed-role/x is not authorized"
    return ClientError({"Error": {"Code": code, "Message": message}}, "GetCostAndUsage")


@pytest.mark.parametrize(
    ("client", "raised", "says"),
    [
        (RefusingClient(refused("AccessDeniedException")), StoreAccessDenied, "debate-dev may not read"),
        (
            RefusingClient(refused("ExpiredTokenException")),
            StoreCredentialsExpired,
            "aws sso login --profile",
        ),
        (RefusingClient(UnauthorizedSSOTokenError()), StoreCredentialsExpired, "aws sso login --profile"),
        (RefusingClient(refused("LimitExceededException")), StoreUnavailable, "LimitExceededException"),
        (HandClient(NextPageToken="more"), StoreUnavailable, "more pages"),
    ],
    ids=["not allowed", "expired", "signed out", "throttled", "a second page"],
)
def test_a_bill_that_cannot_be_read_whole_raises_and_names_no_account(
    client: Any, raised: type[StoreError], says: str
) -> None:
    with pytest.raises(raised, match=says) as caught:
        CostExplorerBill(client, profile="debate-dev").bill(FIRST, END)

    assert "111122223333" not in str(caught.value)


def test_a_profile_this_machine_does_not_have_is_named(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "none"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "none"))

    with pytest.raises(StoreProfileNotConfigured, match="'nobody', named by --aws-profile"):
        build_cost_explorer_client(profile="nobody")
