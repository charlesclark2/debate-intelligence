"""The cut worker's settings: one committed file, and nothing from the process's environment (`v1-e42-t02`).

`config/cut_worker.toml` is the same in dev and prod (the PM's ruling of 2026-12-22, Q6). It is not read
through :func:`~debate_core.application.settings.load_settings`, which lays `DEBATE_*` variables and a
`.env` over a profile: a variable that turned `http.strict_links` off would let a student's link lead
somewhere it may not. :func:`load_cut_worker_settings` gives the file's values to
:class:`~debate_core.application.settings.Settings`, whose constructor reads no environment, and adds only
what a job brings: its data directory and the provider keys.

It then refuses a file that loosens what ADR-0021 fixes. The check runs when the worker starts, so a bad
file fails the deploy's read-back and never reaches a job. That every route is Bedrock's is checked by the
worker's composition root, which loads the routing file.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from pydantic import BaseModel, SecretStr, ValidationError

from debate_core.application.settings import (
    ConfigurationError,
    Environment,
    HttpSettings,
    ModelSettings,
    ProviderSettings,
    SearchProviderName,
    Settings,
    StorageSettings,
)
from debate_core.domain.model_contracts import ModelProvider
from debate_core.domain.refused_link_hosts import REFUSED_LINK_HOSTS

__all__ = ["CUT_WORKER_PROVIDERS", "CUT_WORKER_SETTINGS_PATH", "MAX_PAGE_BYTES", "load_cut_worker_settings"]

CUT_WORKER_SETTINGS_PATH: Final = Path("config") / "cut_worker.toml"

CUT_WORKER_PROVIDERS: Final = frozenset(
    {
        SearchProviderName.OPENALEX,
        SearchProviderName.CROSSREF,
        SearchProviderName.FEDERAL_REGISTER,
        SearchProviderName.GOVINFO,
    }
)
"""The search providers a web cut may ask (ADR-0021 (3))."""

MAX_PAGE_BYTES: Final = 5 * 1024 * 1024
"""ADR-0021 (4): the most a worker downloads of one page."""

_SECTIONS: Final = frozenset({"http", "providers", "models"})
_DRAFT_PROMPTS: Final = (
    "card_select_version",
    "card_select_typed_version",
    "card_markup_version",
    "card_markup_whole_sentences",
    "card_mark_again_version",
    "card_select_again_version",
    "cite_choose_version",
)


def load_cut_worker_settings(
    root: Path,
    *,
    data_dir: Path,
    openalex_api_key: SecretStr | None = None,
    api_data_gov_key: SecretStr | None = None,
    anthropic_api_key: SecretStr | None = None,
) -> Settings:
    """The settings in `root`'s `config/cut_worker.toml`, for a job that keeps its files in `data_dir`.

    `root` holds `config/` and `prompts/`: the image's own copy, or a source checkout. Raises
    :class:`ConfigurationError` for a file that is missing, does not read, or loosens ADR-0021's rules.
    """
    path = root / CUT_WORKER_SETTINGS_PATH
    try:
        written = tomllib.loads(path.read_text(encoding="utf-8"))
        unknown = sorted(written.keys() - _SECTIONS)
        if unknown:
            raise _refused(unknown[0], "is not a section of this file")
        http = _section(HttpSettings, "http", written.get("http", {}))
        providers = _section(ProviderSettings, "providers", written.get("providers", {}))
        models = _section(ModelSettings, "models", _anchored(written.get("models", {}), root))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise ConfigurationError(
            f"the cut worker's settings file did not read: {type(error).__name__}",
            field=str(CUT_WORKER_SETTINGS_PATH),
        ) from error
    _check_links(http)
    _check_providers(providers)
    _check_models(models)
    keyed = providers.model_copy(
        update={
            "openalex_api_key": openalex_api_key,
            "api_data_gov_key": api_data_gov_key,
            "anthropic_api_key": anthropic_api_key,
        }
    )
    return Settings(
        environment=Environment.PROD,
        storage=StorageSettings(data_dir=data_dir),
        http=http,
        providers=keyed,
        models=models,
    )


def _section[SectionT: BaseModel](section: type[SectionT], name: str, values: Mapping[str, Any]) -> SectionT:
    try:
        return section.model_validate(values)
    except ValidationError as error:
        # Pydantic's own message quotes the value it refused, which could be a key somebody pasted.
        where = ".".join((name, *(str(part) for part in error.errors()[0]["loc"])))
        raise _refused(where, "has a value the setting does not take") from None


def _anchored(models: Mapping[str, Any], root: Path) -> dict[str, Any]:
    """`models` with its routing file under `root`, as a committed profile's is under its checkout."""
    routing_file = models.get("routing_file")
    return {**models, "routing_file": root / routing_file} if isinstance(routing_file, str) else dict(models)


def _check_links(http: HttpSettings) -> None:
    if not http.strict_links:
        raise _refused("http.strict_links", "must be true: a web cut follows links students give")
    missing = sorted(set(REFUSED_LINK_HOSTS) - set(http.refused_hosts))
    if missing:
        raise _refused("http.refused_hosts", f"leaves out {', '.join(missing)}")
    if http.max_response_bytes > MAX_PAGE_BYTES:
        raise _refused("http.max_response_bytes", f"is over ADR-0021's {MAX_PAGE_BYTES} bytes")


def _check_providers(providers: ProviderSettings) -> None:
    others = sorted(set(providers.enabled) - CUT_WORKER_PROVIDERS)
    if others or not providers.enabled:
        raise _refused("providers.enabled", f"may name only {', '.join(sorted(CUT_WORKER_PROVIDERS))}")
    for name, field in type(providers).model_fields.items():
        if getattr(providers, name) is not None and "SecretStr" in str(field.annotation):
            raise _refused(
                f"providers.{name}", "is a secret or a person's address, and this file is committed"
            )


def _check_models(models: ModelSettings) -> None:
    if models.provider is not ModelProvider.BEDROCK:
        raise _refused("models.provider", "must be bedrock")
    if models.aws_profile is not None:
        raise _refused("models.aws_profile", "must not be set: the worker signs with its own role")
    if models.budget_usd_per_run is None:
        raise _refused("models.budget_usd_per_run", "must be set: a job has a spending limit")
    for name in _DRAFT_PROMPTS:
        if getattr(models, name) not in (None, False):
            raise _refused(f"models.{name}", "must not be set: a web cut runs the promoted prompts")


def _refused(field: str, reason: str) -> ConfigurationError:
    return ConfigurationError(
        f"the cut worker cannot start: {field} {reason}", field=field, source=str(CUT_WORKER_SETTINGS_PATH)
    )
