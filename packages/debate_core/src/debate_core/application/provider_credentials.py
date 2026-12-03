"""What each enabled discovery provider has to search with, for `doctor --providers` (`v1-e41-t22`).

One row per enabled provider: whether its key or the contact email is set, which layer set it, and
what a search does without it. Never a value: a row names a source label such as
`user-env:~/.debate-research/dev.env`, and a blank value counts as missing, as the adapters treat it.
Nothing here fails. A provider without its credential still searches, or is reported as not
configured, and that is a fact about the machine rather than a fault in the installation.

The rows also say whether the per-user credentials file was read, so that a person who wrote one
can see it was found.

**Over HTTP** (v1-e07-t20, the PM's amendment of 2026-11-12). When a person's credentials file turns on
`providers.semantic_scholar_insecure_http` and Semantic Scholar is built (enabled, with its key), its key
is sent unencrypted. :func:`providers_asked_over_http` says so, and :func:`over_http_warning` is the
sentence `doctor --providers`, a search's footer and their JSON give: "Semantic Scholar asked over HTTP:
the key is sent unencrypted".
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from pydantic import SecretStr

from debate_core.application.settings import (
    ENV_NESTED_DELIMITER,
    ENV_PREFIX,
    ProviderSettings,
    SearchProviderName,
    Settings,
    display_user_path,
    user_credentials_file,
)

__all__ = [
    "CredentialsFileState",
    "OverHttpNotice",
    "ProviderCredentialReport",
    "ProviderCredentialRow",
    "missing_credential_cure",
    "over_http_warning",
    "provider_credential_report",
    "providers_asked_over_http",
]


@dataclass(frozen=True, slots=True)
class ProviderCredentialRow:
    """One enabled provider: its credential's variable, whether it is set and where from, and a sentence."""

    provider: str
    label: str
    credential: str | None
    is_set: bool | None
    source: str | None
    summary: str

    def as_json(self) -> dict[str, str | bool | None]:
        return {
            "provider": self.provider,
            "label": self.label,
            "credential": self.credential,
            "set": self.is_set,
            "source": self.source,
            "summary": self.summary,
        }


@dataclass(frozen=True, slots=True)
class CredentialsFileState:
    """The per-user credentials file for this environment, as a person reads it, and whether it was read."""

    path: str | None
    state: str

    def as_json(self) -> dict[str, str | None]:
        return {"path": self.path, "state": self.state}


@dataclass(frozen=True, slots=True)
class OverHttpNotice:
    """A provider asked over plain HTTP, its key sent unencrypted, and the sentence that says so."""

    provider: str
    warning: str

    @classmethod
    def of(cls, provider: str) -> OverHttpNotice:
        return cls(provider=provider, warning=over_http_warning(provider))

    def as_json(self) -> dict[str, str]:
        return {"provider": self.provider, "warning": self.warning}


@dataclass(frozen=True, slots=True)
class ProviderCredentialReport:
    """The credentials file's state, one row per enabled provider in the providers' declared order, and
    the providers asked over plain HTTP."""

    credentials_file: CredentialsFileState
    enabled: tuple[ProviderCredentialRow, ...]
    asked_over_http: tuple[OverHttpNotice, ...] = ()

    def as_json(self) -> dict[str, object]:
        return {
            "credentials_file": self.credentials_file.as_json(),
            "enabled": [row.as_json() for row in self.enabled],
            "asked_over_http": [notice.as_json() for notice in self.asked_over_http],
        }


@dataclass(frozen=True, slots=True)
class _Words:
    """What a provider's row says: its label, its credential's field, and the sentence either way."""

    label: str
    field: str | None = None
    when_set: str = ""
    when_missing: str = ""
    cure: str | None = None
    """What gives the provider its credential, as a search's footer says it after the missing one."""


_KEYLESS: Final = "no key needed"
_NO_ADAPTER: Final = "no adapter in this build"
_SEMANTIC_SCHOLAR_CURE: Final = (
    "request one through the form on Semantic Scholar's API page, semanticscholar.org/product/api"
)
"""Semantic Scholar is not configured without a key (v1-e07-t20): the PM's words of 2026-11-12."""

_WORDS: Final[dict[SearchProviderName, _Words]] = {
    SearchProviderName.OPENALEX: _Words(
        "OpenAlex",
        "openalex_api_key",
        "API key set ({source}): with a key",
        "no OpenAlex key: keyless (a lower daily allowance)",
        "set an OpenAlex key for a higher daily allowance",
    ),
    SearchProviderName.CROSSREF: _Words(
        "Crossref",
        "contact_email",
        "contact email set ({source}): Crossref's polite pool",
        "no contact email: Crossref's public pool",
        "set a contact email for Crossref's polite pool",
    ),
    SearchProviderName.SEMANTIC_SCHOLAR: _Words(
        "Semantic Scholar",
        "semantic_scholar_api_key",
        "API key set ({source}): asked at one request every 1.1 seconds",
        f"no Semantic Scholar key: Semantic Scholar not asked; {_SEMANTIC_SCHOLAR_CURE}",
        _SEMANTIC_SCHOLAR_CURE,
    ),
    SearchProviderName.RSS: _Words("RSS feeds"),
    SearchProviderName.GOOGLE_NEWS: _Words("Google News"),
    SearchProviderName.GDELT: _Words("GDELT"),
    SearchProviderName.FEDERAL_REGISTER: _Words("Federal Register"),
    SearchProviderName.GOVINFO: _Words(
        "GovInfo",
        "api_data_gov_key",
        "api.data.gov key set ({source})",
        "no GovInfo key: GovInfo not asked",
        "get a free key at api.data.gov/signup to ask GovInfo",
    ),
}
"""Every provider's words. The OpenAlex row gives no daily figure: those are OpenAlex's prices, not this
build's (the PM's ruling on `v1-e41-t22`, Q5). Semantic Scholar's row gives the adapter's own pace, one
request a second (v1-e07-t04), and without a key says it is not asked and how to get one: the shared
keyless pool refused every request on the operator's smoke of 2026-11-11, so no factory builds it without
one (v1-e07-t20)."""

PROVIDERS_WITHOUT_AN_ADAPTER: Final = frozenset({SearchProviderName.GDELT})
"""Names settings accept that this build has no adapter for: the composition root's discovery
factories (`debate_cli.container`) build every other one, and a search refuses these."""


def provider_credential_report(settings: Settings) -> ProviderCredentialReport:
    """The report for `settings`, which :func:`~debate_core.application.settings.load_settings` built.

    Settings that loaded have read the per-user file if it is there, or refused it, so "read" here
    means the file exists; `test` never reads one.
    """
    path = user_credentials_file(settings.environment)
    if path is None:
        credentials_file = CredentialsFileState(path=None, state="not read in the test environment")
    else:
        credentials_file = CredentialsFileState(
            path=display_user_path(path), state="read" if path.is_file() else "not there"
        )
    enabled = set(settings.providers.enabled)
    rows = tuple(_row(settings, name) for name in SearchProviderName if name in enabled)
    over_http = tuple(OverHttpNotice.of(name) for name in providers_asked_over_http(settings.providers))
    return ProviderCredentialReport(
        credentials_file=credentials_file, enabled=rows, asked_over_http=over_http
    )


def providers_asked_over_http(providers: ProviderSettings) -> tuple[str, ...]:
    """The providers these settings ask over plain HTTP: `semantic_scholar` when its opt-in is on and it is
    built, that is enabled and with a key that is not blank (v1-e07-t20); otherwise none."""
    key = providers.semantic_scholar_api_key
    built = SearchProviderName.SEMANTIC_SCHOLAR in providers.enabled and _is_set(key)
    return (
        (SearchProviderName.SEMANTIC_SCHOLAR.value,)
        if providers.semantic_scholar_insecure_http and built
        else ()
    )


def over_http_warning(provider: str) -> str:
    """`Semantic Scholar asked over HTTP: the key is sent unencrypted`: the PM's words of 2026-11-12."""
    try:
        label = _WORDS[SearchProviderName(provider)].label
    except ValueError:
        label = provider
    return f"{label} asked over HTTP: the key is sent unencrypted"


def _is_set(value: object) -> bool:
    """A credential is set when it is a secret whose value is not blank, as every adapter treats it."""
    return isinstance(value, SecretStr) and bool(value.get_secret_value().strip())


def _row(settings: Settings, name: SearchProviderName) -> ProviderCredentialRow:
    words = _WORDS[name]
    if name in PROVIDERS_WITHOUT_AN_ADAPTER or words.field is None:
        summary = _NO_ADAPTER if name in PROVIDERS_WITHOUT_AN_ADAPTER else _KEYLESS
        return ProviderCredentialRow(name.value, words.label, None, None, None, summary)
    is_set = _is_set(getattr(settings.providers, words.field))
    source = settings.field_sources.get(f"providers.{words.field}", "default")
    variable = f"{ENV_PREFIX}PROVIDERS{ENV_NESTED_DELIMITER}{words.field.upper()}"
    summary = words.when_set.format(source=source) if is_set else words.when_missing
    return ProviderCredentialRow(name.value, words.label, variable, is_set, source, summary)


def missing_credential_cure(provider: str) -> str | None:
    """What a person does to give `provider` the credential it lacks, or None when it needs none.

    `provider` is a settings name; one this build does not know needs nothing. A search names an
    enabled provider that is not configured with these words after its reason (v1-e07-t15).
    """
    try:
        name = SearchProviderName(provider)
    except ValueError:
        return None
    return _WORDS[name].cure
