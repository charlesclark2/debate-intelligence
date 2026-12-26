"""The AWS bill, from Cost Explorer: what `usage --month --aws` calls hosting (`v1-e05-t27`).

**Two requests, $0.01 each**, for the month's whole UTC days so far: the charges by our `Environment` tag and
service, and by the same tag and usage type. Together they sort every charge once:

* **Models**, whatever their tag: a service named after a model, `... (Amazon Bedrock Edition)`, or Titan's
  one usage type under Amazon Bedrock itself. A new model's service is counted from its first charge.
* **Hosting**: every other charge tagged `Environment` = dev, prod or shared, and the untagged Fargate charge.
  AWS bills our weekly cloud run's Fargate task with no tag, so that one is **matched, not proved**: by the
  usage types our task has, ARM in us-east-1. Another project using the same would be counted as ours.
* **Everything else**, by service: some of it could be ours.

A second page of an answer is refused rather than left out, since what is missing would read as nothing.

The profile is the operator's `debate-dev`, which may already read Cost Explorer; nothing is granted here.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any, Final, Protocol, cast

import boto3
from botocore.exceptions import (
    BotoCoreError,
    ClientError,
    CredentialRetrievalError,
    NoCredentialsError,
    PartialCredentialsError,
    ProfileNotFound,
    SSOTokenLoadError,
    TokenRetrievalError,
    UnauthorizedSSOTokenError,
)

from debate_core.application.errors import (
    DomainError,
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreProfileNotConfigured,
    StoreUnavailable,
)
from debate_core.application.month_spending import AwsBill, AwsBillReader

__all__ = ["CostExplorerBill", "CostExplorerClient", "build_cost_explorer_client"]

OUR_ENVIRONMENTS: Final = frozenset({"dev", "prod", "shared"})
"""The values our resources' `Environment` tag takes."""

MODEL_SERVICE_ENDING: Final = "(Amazon Bedrock Edition)"
"""How a Claude or Cohere model's own service is named on the bill."""

BEDROCK_SERVICE: Final = "Amazon Bedrock"
TITAN_USAGE_TYPE: Final = "USE1-TitanEmbeddingV2-Text-input-tokens"
"""Titan's embeddings, which bill under :data:`BEDROCK_SERVICE`. That service's others are not ours."""

FARGATE_SERVICE: Final = "Amazon Elastic Container Service"
FARGATE_USAGE_TYPE_STARTS: Final = ("USE1-Fargate-ARM-", "USE1-Fargate-EphemeralStorage-")
"""The usage types the weekly cloud run's task is billed under: ARM, in us-east-1."""

_OPERATION: Final = "GetCostAndUsage"
_THE_BILL: Final = "the AWS bill"
_EXPIRED_CODES: Final = frozenset(
    {"ExpiredToken", "ExpiredTokenException", "UnrecognizedClientException", "InvalidClientTokenId"}
)
_A_CENT_S_TENTH: Final = 0.001


class CostExplorerClient(Protocol):
    """The one call this module makes of boto3's `ce` client."""

    def get_cost_and_usage(self, **request: Any) -> Mapping[str, Any]: ...


def build_cost_explorer_client(*, profile: str) -> CostExplorerClient:
    """A Cost Explorer client signed with `profile`. Cost Explorer has one endpoint, in us-east-1."""
    try:
        session = boto3.session.Session(profile_name=profile, region_name="us-east-1")
    except ProfileNotFound as error:
        raise StoreProfileNotConfigured(profile, setting="--aws-profile") from error
    return cast(CostExplorerClient, session.client("ce"))  # pyright: ignore[reportUnknownMemberType]


class CostExplorerBill(AwsBillReader):
    """:class:`~debate_core.application.month_spending.AwsBillReader` over Cost Explorer."""

    def __init__(self, client: CostExplorerClient, *, profile: str) -> None:
        self._client = client
        self._profile = profile

    def bill(self, first: date, end: date) -> AwsBill:
        by_service = self._charges(first, end, "SERVICE")
        by_usage_type = self._charges(first, end, "USAGE_TYPE")

        titan = _of_usage_types(by_usage_type, (TITAN_USAGE_TYPE,))
        fargate = _of_usage_types(by_usage_type, FARGATE_USAGE_TYPE_STARTS).get("", 0.0)
        models = sum(titan.values())
        tagged = 0.0
        others: defaultdict[str, float] = defaultdict(float)
        for (tag, service), usd in by_service.items():
            if service.endswith(MODEL_SERVICE_ENDING):
                models += usd
                continue
            if service == BEDROCK_SERVICE:
                usd -= titan.get(tag, 0.0)
            if tag in OUR_ENVIRONMENTS:
                tagged += usd
                continue
            if service == FARGATE_SERVICE and not tag:
                usd -= fargate
            others[service] += usd
        return AwsBill(
            models_usd=models,
            hosting_tagged_usd=tagged,
            hosting_fargate_usd=fargate,
            others=tuple(
                sorted(
                    ((service, usd) for service, usd in others.items() if abs(usd) >= _A_CENT_S_TENTH),
                    key=lambda charge: (-charge[1], charge[0]),
                )
            ),
        )

    def _charges(self, first: date, end: date, dimension: str) -> dict[tuple[str, str], float]:
        """USD by `Environment` tag value, empty when there is none, and by `dimension`. One request."""
        try:
            answer = self._client.get_cost_and_usage(
                TimePeriod={"Start": first.isoformat(), "End": end.isoformat()},
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "TAG", "Key": "Environment"}, {"Type": "DIMENSION", "Key": dimension}],
            )
        except (BotoCoreError, ClientError) as error:
            raise self._translated(error) from error
        if answer.get("NextPageToken"):
            raise StoreUnavailable(_OPERATION, _THE_BILL, "the answer has more pages than this report reads")
        charges: defaultdict[tuple[str, str], float] = defaultdict(float)
        for period in cast(Sequence[Mapping[str, Any]], answer["ResultsByTime"]):
            for group in period["Groups"]:
                tag, name = group["Keys"]
                cost = group["Metrics"]["UnblendedCost"]
                if cost["Unit"] != "USD":
                    raise StoreUnavailable(_OPERATION, _THE_BILL, f"it is in {cost['Unit']}, not USD")
                charges[tag.removeprefix("Environment$"), name] += float(cost["Amount"])
        return dict(charges)

    def _translated(self, error: BaseException) -> DomainError:
        login = f"aws sso login --profile {self._profile}"
        if isinstance(error, ClientError):
            code = error.response.get("Error", {}).get("Code", "")
            if code in {"AccessDeniedException", "AccessDenied"}:
                return StoreAccessDenied(
                    _OPERATION, _THE_BILL, hint=f"the profile {self._profile} may not read Cost Explorer"
                )
            if code in _EXPIRED_CODES:
                return StoreCredentialsExpired(hint=login)
            return StoreUnavailable(_OPERATION, _THE_BILL, code or "an unknown response")
        if isinstance(
            error,
            UnauthorizedSSOTokenError
            | SSOTokenLoadError
            | TokenRetrievalError
            | NoCredentialsError
            | PartialCredentialsError
            | CredentialRetrievalError,
        ):
            return StoreCredentialsExpired(hint=login)
        return StoreUnavailable(_OPERATION, _THE_BILL, type(error).__name__)


def _of_usage_types(charges: Mapping[tuple[str, str], float], starts: tuple[str, ...]) -> dict[str, float]:
    """USD by tag value, of the usage types that start with one of `starts`."""
    found: defaultdict[str, float] = defaultdict(float)
    for (tag, usage_type), usd in charges.items():
        if usage_type.startswith(starts):
            found[tag] += usd
    return dict(found)
