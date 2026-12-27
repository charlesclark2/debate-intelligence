"""What a failed Claude call becomes: retried, or one of the port's errors. No SDK error leaves.

The ModelRouter port promises its callers the errors of :mod:`debate_core.application.errors` and
nothing else, so every error the Anthropic SDK raises, and every AWS credential failure met while
signing a Claude Platform on AWS call, is decided here, once. Both providers answer with the same
Messages API statuses, so one table serves them; only the hints differ.

Retried, attempts permitting, and raised as below when they run out:

* 429, except a spent limit's: :class:`~debate_core.application.errors.ProviderRateLimited`, carrying the
  wait the response's `Retry-After` asked for.
* 500 and above, 529 (overloaded) among them:
  :class:`~debate_core.application.errors.ModelUnavailableError`.

Never retried:

* 401 and 403, no usable AWS credentials, an AWS profile the config lacks:
  :class:`~debate_core.application.errors.ModelAccessDenied`, with a hint naming the setting.
* A spent limit (:func:`_is_spent_limit`):
  :class:`~debate_core.application.errors.ModelSpendLimitReached`.
* Every other 4xx (400, 404, 413, …):
  :class:`~debate_core.application.errors.ModelRequestRejected`.
* A timeout: :class:`~debate_core.application.errors.ModelTimedOut`.
* A connection that failed, a response the SDK could not read, anything else:
  :class:`~debate_core.application.errors.ModelUnavailableError`.

An error made from an answer carries its status and Anthropic's name for its kind (`http_status`,
`error_type`), which a log may hold where it may not hold the message (`v1-e42-t14`).

**Only what passes is retried**, as on Bedrock (:mod:`debate_core.integrations.bedrock.failures`).
A timeout is deliberately not retried: the model ran, the call may well have been billed, and a
second attempt would run, and bill, it again.
"""

from __future__ import annotations

import re
from typing import Final

import anthropic
from botocore.exceptions import (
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
    ModelAccessDenied,
    ModelRequestRejected,
    ModelSpendLimitReached,
    ModelTimedOut,
    ModelUnavailableError,
    ProviderError,
    ProviderRateLimited,
)
from debate_core.domain.model_contracts import ModelProvider
from debate_core.integrations.claude_platform.errors import API_KEY_VARIABLE, RUNBOOK

__all__ = [
    "RATE_LIMITED_STATUS",
    "api_message",
    "is_retried",
    "translate_claude_error",
    "translate_credential_error",
]

RATE_LIMITED_STATUS: Final = 429
"""The caller is over its rate, and is sent again; or its account's monthly cap is spent, and is not."""

SPENT_CAP_CODE: Final = "enforced_spend_limit_reached"
"""`error.details.error_code` of the 429 that says the account's own monthly cap is spent."""

OWN_LIMIT_WORDS: Final = "You have reached your specified"
"""How the message of the 400 begins that says a limit we set ourselves is spent, on the organization or on
a workspace. It comes with no code. Anthropic's rate-limits page gives the status, the type and these words
(read 2026-12-26), and this is the one message the program reads. Reworded, it is an ordinary refusal."""

_LOGIN_HINT: Final = "log in again: `aws sso login --profile` and the profile models.aws_profile names"
_HINTS: Final = {
    ModelProvider.ANTHROPIC_API: (
        f"the Claude API refused the key {API_KEY_VARIABLE} holds: check it in .env against the Claude "
        f"Console ({RUNBOOK})"
    ),
    ModelProvider.CLAUDE_PLATFORM_AWS: (
        "the role models.aws_profile signs with needs Claude Platform on AWS inference in the workspace "
        f"models.claude_workspace_id names, and an active Marketplace subscription ({RUNBOOK}); if the "
        f"session expired, {_LOGIN_HINT}"
    ),
}
_CREDENTIAL_ERRORS: Final = (
    UnauthorizedSSOTokenError,
    SSOTokenLoadError,
    TokenRetrievalError,
    NoCredentialsError,
    PartialCredentialsError,
    CredentialRetrievalError,
)
_MESSAGE_LIMIT: Final = 300
_KEY_SHAPE: Final = re.compile(r"sk-ant-[A-Za-z0-9_-]+")
"""Longest piece of a provider's own message an error repeats; enough to name the parameter refused."""


def is_retried(error: BaseException) -> bool:
    """Whether a call that failed with `error` should be sent again, attempts permitting."""
    if not isinstance(error, anthropic.APIStatusError):
        return False
    if _is_spent_limit(error):
        return False
    return error.status_code == RATE_LIMITED_STATUS or error.status_code >= 500  # noqa: PLR2004


def _is_spent_limit(error: anthropic.APIStatusError) -> bool:
    """Whether the account may spend no more: a limit we set, its own monthly cap, or its billing."""
    match error.status_code:
        case 400:
            message = error.api_message or ""
            return error.type == "invalid_request_error" and message.startswith(OWN_LIMIT_WORDS)
        case 402:
            return True
        case 429:
            return error.error_code == SPENT_CAP_CODE
        case _:
            return False


def translate_claude_error(
    error: BaseException,
    provider: ModelProvider,
    model_id: str,
    *,
    attempts: int = 1,
    retry_after_seconds: float | None = None,
) -> DomainError:
    """The port error for `error` on a call to `model_id` through `provider`.

    `attempts` is how many times the call was sent, named in the message of a failure that was
    retried; `retry_after_seconds` is the wait a 429 asked for, carried on the rate-limit error.
    Anything this module does not recognise becomes `ModelUnavailableError`, so that no SDK
    exception reaches a service.
    """
    name = provider.value
    if isinstance(error, anthropic.APIStatusError):
        failed = _of_status(error, provider, model_id, attempts, retry_after_seconds)
        failed.http_status, failed.error_type = error.status_code, error.type
        return failed
    if isinstance(error, anthropic.APITimeoutError):
        return ModelTimedOut(name, model_id, "the call timed out; it is not retried, as it may be billed")
    if isinstance(error, anthropic.APIConnectionError):
        return ModelUnavailableError(name, model_id, f"could not connect: {_short(error.message)}")
    if isinstance(error, _CREDENTIAL_ERRORS | ProfileNotFound):
        return translate_credential_error(error, provider, model_id)
    return ModelUnavailableError(name, model_id, f"{type(error).__name__}: {_short(str(error))}")


def _of_status(
    error: anthropic.APIStatusError,
    provider: ModelProvider,
    model_id: str,
    attempts: int,
    retry_after_seconds: float | None,
) -> ProviderError:
    """The port error for an answer that is not a 200."""
    name, status = provider.value, error.status_code
    code = error.error_code or error.type or str(status)
    message = api_message(error)
    after = f" after {attempts} attempts" if attempts > 1 else ""
    if _is_spent_limit(error):
        return ModelSpendLimitReached(name, model_id, code, message)
    if status == RATE_LIMITED_STATUS:
        return ProviderRateLimited(
            name, f"{model_id}: {code}{after}: {message}", retry_after_seconds=retry_after_seconds
        )
    if status >= 500:  # noqa: PLR2004
        return ModelUnavailableError(name, model_id, f"HTTP {status} {code}{after}: {message}")
    if status in {401, 403}:
        return ModelAccessDenied(name, model_id, f"HTTP {status} {code}: {message}", hint=_HINTS[provider])
    return ModelRequestRejected(name, model_id, code, message)


def translate_credential_error(error: BaseException, provider: ModelProvider, model_id: str) -> DomainError:
    """The port error for an AWS credential failure met before a Claude Platform on AWS call was sent."""
    if isinstance(error, ProfileNotFound):
        return ModelAccessDenied(
            provider.value,
            model_id,
            "the AWS profile models.aws_profile names is not defined in this machine's AWS config",
            hint=(
                "set models.aws_profile to a profile this machine's AWS config defines; it is not an "
                "expired session, and logging in changes nothing"
            ),
        )
    return ModelAccessDenied(provider.value, model_id, "no usable AWS credentials", hint=_LOGIN_HINT)


def api_message(error: anthropic.APIStatusError) -> str:
    """The API's own message for `error`, shortened, with anything shaped like a Claude key masked."""
    return _short(
        error.api_message or error.message or error.error_code or error.type or str(error.status_code)
    )


def _short(text: str) -> str:
    """`text` cut to a length an error message can repeat, with anything shaped like a key masked.

    No answer from the API is known to repeat a key; the mask is so that one which did would not put
    it in a log, a doctor table or a report.
    """
    flat = _KEY_SHAPE.sub("<key>", " ".join(text.split()))
    return flat if len(flat) <= _MESSAGE_LIMIT else flat[: _MESSAGE_LIMIT - 1] + "…"
