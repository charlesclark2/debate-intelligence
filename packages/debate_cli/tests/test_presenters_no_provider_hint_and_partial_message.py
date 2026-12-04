"""The no-provider hint and the partial message, as `search` and `daily` print them (v1-e07-t24).

Each outcome is a real search: the service's fan-out over stand-in providers. `debate_core` decides which
hint fits and which providers count; these tests check the words:

* `NO_PROVIDER_ENABLED`'s hint: none when every selected provider is enabled but unbuilt and each line
  names its cure; without `providers.enabled` when they are all enabled but a line names no cure; naming
  only the providers not enabled when some are not enabled and some unbuilt; as before otherwise. The
  code, the exit and the JSON's `hint` key stay (`hint` is null when there is none);
* `SEARCH_PARTIAL`'s message counts and names only the providers `partial_providers` counts, for
  `search` and for `daily`. The uncounted ones stay in the footer, `providers` and `reasons`.

Every expected message, hint and line is written by hand (working agreement 6).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Any, Final

from debate_cli.exit_codes import ExitCode, exit_code_for_search
from debate_cli.output import CommandFailure
from debate_cli.presenters.daily_presenter import digest_failure, digest_payload, exit_code_for_digest
from debate_cli.presenters.search_presenter import outcome_failure, search_payload
from debate_core.application.digest_service import Digest, DigestWindow
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.federated_search import FederatedSearchService, SearchTopics
from debate_core.application.federated_search_types import SearchOutcome, SearchRequest
from debate_core.application.ports.providers import SearchProvider
from debate_core.domain.daily_preset import DailyPair, DailyPreset
from debate_core.domain.discovery import ProviderHealth, ProviderQuery, ProviderResponse
from debate_core.testing.builders import build_candidate_result
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemorySearchRepository
from debate_core.testing.fakes.providers import FakeSearchProvider
from debate_core.testing.virtual_time import run_in_virtual_time

NHI: Final = "policy-2026-27-nhi"
OTHER_TOPIC: Final = "politics-test-topic"
TOPICS: Final = SearchTopics(
    known=(NHI, OTHER_TOPIC),
    providers={NHI: frozenset({"federal_register", "govinfo"}), OTHER_TOPIC: frozenset()},
)
UNBUILT_WITH_A_CURE: Final = {
    "govinfo": "govinfo: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY)",
    "semantic_scholar": (
        "semantic_scholar: no Semantic Scholar key (DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY)"
    ),
}
RSS_WITHOUT_A_CURE: Final = {"rss": "rss: no feed file for this environment"}

SEARCH_HINT_AS_BEFORE: Final = (
    "Name enabled providers with --providers, or enable them in providers.enabled "
    "(config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED)."
)
DAILY_HINT_AS_BEFORE: Final = (
    "Enable the preset's providers in providers.enabled (config/profiles/<env>.toml, or "
    "DEBATE_PROVIDERS__ENABLED)."
)

S2_LINE: Final = (
    "semantic_scholar: not configured: not counted as partial: no Semantic Scholar key "
    "(DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY); request one through the form on Semantic Scholar's "
    "API page, semanticscholar.org/product/api"
)
GOVINFO_UNCOUNTED_LINE: Final = (
    "govinfo: not configured: not counted as partial: no api.data.gov key "
    "(DEBATE_PROVIDERS__API_DATA_GOV_KEY); get a free key at api.data.gov/signup to ask GovInfo"
)


class ProvidersOnHand:
    """The `DiscoveryProviders` port: `providers` built, `not_configured` enabled but unbuilt."""

    def __init__(self, *providers: SearchProvider, unbuilt: Mapping[str, str] = UNBUILT_WITH_A_CURE) -> None:
        self._providers = providers
        self._unbuilt = dict(unbuilt)

    @property
    def providers(self) -> tuple[SearchProvider, ...]:
        return self._providers

    @property
    def not_configured(self) -> dict[str, str]:
        return self._unbuilt

    def health(self) -> tuple[ProviderHealth, ...]:
        return ()


class FailingRss:
    name = "rss"

    async def search(self, query: ProviderQuery) -> ProviderResponse:
        raise ProviderUnavailable("rss", "HTTP 500")


def outcome_of(providers: ProvidersOnHand, request: SearchRequest) -> SearchOutcome:
    service = FederatedSearchService(
        providers,
        InMemorySearchRepository(),
        clock=FixedClock(),
        ids=SequentialIdGenerator("SRCH"),
        topics=TOPICS,
    )
    return run_in_virtual_time(service.search(request))


def named(*providers: str, topic_id: str | None = NHI) -> SearchRequest:
    return SearchRequest(query="health insurance", topic_id=topic_id, providers=providers)


def openalex_and_failing_rss() -> ProvidersOnHand:
    return ProvidersOnHand(
        FakeSearchProvider("openalex", default_results=(build_candidate_result(provider="openalex"),)),
        FailingRss(),
    )


def nothing_asked(outcome: SearchOutcome) -> CommandFailure:
    assert exit_code_for_search(outcome) is ExitCode.DOMAIN_FAILURE
    failure = outcome_failure(outcome, search_payload(outcome), ExitCode.DOMAIN_FAILURE)
    assert (failure.code, failure.exit_code) == ("NO_PROVIDER_ENABLED", ExitCode.DOMAIN_FAILURE)
    return failure


# --------------------------------------------------------------------------------------------
# search: the hint when no provider was asked
# --------------------------------------------------------------------------------------------


def test_no_provider_asked_search_gives_no_hint_when_every_provider_is_unbuilt_and_names_its_cure() -> None:
    """A keyless Semantic Scholar, the settings' only selection: the line above says to get a key, and
    no hint says to enable what is enabled."""
    failure = nothing_asked(outcome_of(ProvidersOnHand(), SearchRequest(query="health insurance")))

    assert failure.message == f"no provider was asked:\n  {S2_LINE}"
    assert failure.hint is None


def test_no_provider_asked_search_gives_no_hint_for_two_named_providers_each_unbuilt_with_its_cure() -> None:
    failure = nothing_asked(outcome_of(ProvidersOnHand(), named("govinfo", "semantic_scholar")))

    assert failure.hint is None


def test_no_provider_asked_search_hint_drops_providers_enabled_when_every_provider_is_enabled() -> None:
    """GovInfo and rss are enabled, unbuilt; rss's line names no cure, so the hint is due, without the
    clause that would have them enabled again."""
    outcome = outcome_of(
        ProvidersOnHand(unbuilt={**UNBUILT_WITH_A_CURE, **RSS_WITHOUT_A_CURE}), named("govinfo", "rss")
    )

    failure = nothing_asked(outcome)

    assert failure.message == (
        "no provider was asked:\n"
        "  govinfo: not configured: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY); "
        "get a free key at api.data.gov/signup to ask GovInfo\n"
        "  rss: not configured: no feed file for this environment"
    )
    assert failure.hint == "Name enabled providers with --providers."


def test_no_provider_asked_search_hint_names_only_the_provider_not_enabled_beside_one_unbuilt() -> None:
    failure = nothing_asked(outcome_of(ProvidersOnHand(), named("govinfo", "gdelt")))

    assert failure.message == (
        "no provider was asked:\n"
        "  govinfo: not configured: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY); "
        "get a free key at api.data.gov/signup to ask GovInfo\n"
        "  gdelt: not configured: not enabled in settings (providers.enabled); enable it in providers.enabled"
    )
    assert failure.hint == (
        "Name enabled providers with --providers, or enable gdelt in providers.enabled "
        "(config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED)."
    )


def test_no_provider_asked_search_hint_names_each_provider_not_enabled_in_the_order_asked() -> None:
    failure = nothing_asked(outcome_of(ProvidersOnHand(), named("google_news", "semantic_scholar", "gdelt")))

    assert failure.hint == (
        "Name enabled providers with --providers, or enable google_news, gdelt in providers.enabled "
        "(config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED)."
    )


def test_no_provider_asked_search_hint_is_as_before_when_every_provider_is_not_enabled() -> None:
    failure = nothing_asked(outcome_of(ProvidersOnHand(), named("gdelt", "google_news")))

    assert failure.hint == SEARCH_HINT_AS_BEFORE


def test_no_provider_asked_search_hint_is_as_before_with_a_provider_off_its_topic() -> None:
    outcome = outcome_of(
        ProvidersOnHand(), named("federal_register", "semantic_scholar", topic_id=OTHER_TOPIC)
    )

    assert nothing_asked(outcome).hint == SEARCH_HINT_AS_BEFORE


def test_no_provider_asked_search_hint_is_as_before_when_settings_select_none() -> None:
    failure = nothing_asked(outcome_of(ProvidersOnHand(unbuilt={}), SearchRequest(query="health insurance")))

    assert failure.message == "no provider was asked: no provider is enabled; enable one in providers.enabled"
    assert failure.hint == SEARCH_HINT_AS_BEFORE


# --------------------------------------------------------------------------------------------
# search: the partial message
# --------------------------------------------------------------------------------------------


def test_search_partial_message_counts_and_names_only_the_providers_partial_providers_counts() -> None:
    """GovInfo and Semantic Scholar are uncounted: out of the message's count and names, still in the
    panel's lines and in `providers` with their reasons."""
    outcome = outcome_of(openalex_and_failing_rss(), SearchRequest(query="health insurance", topic_id=NHI))
    assert exit_code_for_search(outcome) is ExitCode.SEARCH_PARTIAL
    payload = search_payload(outcome)

    failure = outcome_failure(outcome, payload, ExitCode.SEARCH_PARTIAL)

    assert (failure.code, failure.exit_code) == ("SEARCH_PARTIAL", ExitCode.SEARCH_PARTIAL)
    assert failure.message == "1 of 2 providers did not answer in full: rss (error)"
    assert failure.panel_details == {
        "openalex": "ok, 1 result",
        "rss": "error: HTTP 500",
        "govinfo": GOVINFO_UNCOUNTED_LINE.removeprefix("govinfo: "),
        "semantic_scholar": S2_LINE.removeprefix("semantic_scholar: "),
    }
    providers: list[dict[str, Any]] = payload["providers"]  # type: ignore[assignment]
    assert [(entry["provider"], entry["outcome"]) for entry in providers] == [
        ("openalex", "ok"),
        ("rss", "error"),
        ("govinfo", "not configured"),
        ("semantic_scholar", "not configured"),
    ]
    assert failure.details == payload


def test_search_partial_message_counts_a_named_provider_not_configured() -> None:
    outcome = outcome_of(openalex_and_failing_rss(), named("openalex", "rss", "govinfo", "gdelt"))

    failure = outcome_failure(outcome, search_payload(outcome), ExitCode.SEARCH_PARTIAL)

    assert failure.message == (
        "3 of 4 providers did not answer in full: rss (error), govinfo (not configured), "
        "gdelt (not configured)"
    )


# --------------------------------------------------------------------------------------------
# daily
# --------------------------------------------------------------------------------------------

DAY: Final = date(2026, 9, 17)


def digest_of(providers: ProvidersOnHand, *preset_providers: str) -> Digest:
    preset = DailyPreset(
        name="politics",
        label="Politics",
        description="An invented preset for this test.",
        queries=("health insurance",),
        pairs=(DailyPair(argument="politics-da", need="uniqueness"),),
        providers=preset_providers,
    )
    request = SearchRequest(
        query="health insurance", topic_id=NHI, providers=preset_providers, providers_named=False
    )
    return Digest(
        preset=preset,
        day=DAY,
        window=DigestWindow(),
        since=datetime(2026, 9, 17, tzinfo=UTC),
        until=datetime(2026, 9, 18, tzinfo=UTC),
        groups=(),
        outcomes=(outcome_of(providers, request),),
        listed_before=0,
        feed_topics=(),
    )


def digest_nothing_asked(digest: Digest) -> CommandFailure:
    assert exit_code_for_digest(digest) is ExitCode.DOMAIN_FAILURE
    failure = digest_failure(digest, {}, ExitCode.DOMAIN_FAILURE)
    assert (failure.code, failure.exit_code) == ("NO_PROVIDER_ENABLED", ExitCode.DOMAIN_FAILURE)
    return failure


def test_no_provider_asked_daily_gives_no_hint_when_every_preset_provider_is_unbuilt_with_its_cure() -> None:
    failure = digest_nothing_asked(digest_of(ProvidersOnHand(), "govinfo", "semantic_scholar"))

    assert failure.message == (
        f"no provider was asked, so no digest was written:\n  {GOVINFO_UNCOUNTED_LINE}\n  {S2_LINE}"
    )
    assert failure.hint is None


def test_no_provider_asked_daily_gives_no_hint_when_every_preset_provider_is_enabled_one_without_a_cure() -> (
    None
):
    """The digest's hint has only the `providers.enabled` clause, and every provider is enabled."""
    providers = ProvidersOnHand(unbuilt={**UNBUILT_WITH_A_CURE, **RSS_WITHOUT_A_CURE})

    assert digest_nothing_asked(digest_of(providers, "govinfo", "rss")).hint is None


def test_no_provider_asked_daily_hint_names_only_the_preset_provider_not_enabled_beside_one_unbuilt() -> None:
    failure = digest_nothing_asked(digest_of(ProvidersOnHand(), "gdelt", "govinfo"))

    assert failure.hint == (
        "Enable gdelt in providers.enabled (config/profiles/<env>.toml, or DEBATE_PROVIDERS__ENABLED)."
    )


def test_no_provider_asked_daily_hint_is_as_before_when_every_preset_provider_is_not_enabled() -> None:
    failure = digest_nothing_asked(digest_of(ProvidersOnHand(), "gdelt", "google_news"))

    assert failure.hint == DAILY_HINT_AS_BEFORE


def test_search_partial_message_of_a_digest_counts_and_names_only_the_counted_providers() -> None:
    digest = digest_of(openalex_and_failing_rss(), "openalex", "rss", "govinfo", "gdelt")
    assert digest.uncounted == ("govinfo", "gdelt")
    assert exit_code_for_digest(digest) is ExitCode.SEARCH_PARTIAL
    payload = digest_payload(digest)

    failure = digest_failure(digest, payload, ExitCode.SEARCH_PARTIAL)

    assert (failure.code, failure.exit_code) == ("SEARCH_PARTIAL", ExitCode.SEARCH_PARTIAL)
    assert failure.message == "1 of 2 providers did not answer in full: rss (error)"
    assert failure.panel_details == {
        "openalex": "ok, 1 result",
        "rss": "error: HTTP 500",
        "govinfo": GOVINFO_UNCOUNTED_LINE.removeprefix("govinfo: "),
        "gdelt": "not configured: not counted as partial: not enabled in settings (providers.enabled); "
        "enable it in providers.enabled",
    }
    providers: list[dict[str, Any]] = payload["providers"]  # type: ignore[assignment]
    assert [(entry["provider"], entry["outcome"]) for entry in providers] == [
        ("openalex", "ok"),
        ("rss", "error"),
        ("govinfo", "not configured"),
        ("gdelt", "not configured"),
    ]
