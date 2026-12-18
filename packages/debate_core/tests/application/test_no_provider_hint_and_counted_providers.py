"""The no-provider hint fits each provider's state, and the partial count names only what counts (v1-e07-t24).

v1-e07-t23 gave every provider missing configuration its cure, on its own line, and left the providers
missing only configuration out of the status and out of :func:`partial_providers`. Two messages still
disagreed with it, and this task makes `debate_core` decide both:

1. **When no provider was asked**, :func:`no_provider_advice` says which hint still fits after the
   providers' own lines. Every selected provider enabled but unbuilt, each line with its cure (a
   keyless GovInfo or Semantic Scholar): no hint. Enabled but unbuilt, a line without a cure: the hint
   without its `providers.enabled` clause. Some not enabled and some unbuilt: the clause names the ones
   not enabled. Every one not enabled, one off its topic, or none selected: the hint as before.
2. **When a search is partial**, :func:`counted_providers` names the providers the status counts, so the
   message's "N of M" counts what :func:`partial_providers` counts.

The outcome records which selected providers settings do not enable and which they enable but could not
build (`not_enabled`, `unbuilt`), as it records `uncounted`. Expected values are written by hand
(working agreement 6).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, date, datetime
from typing import Final

from debate_core.application.digest_service import Digest, DigestWindow
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.federated_search import (
    FederatedSearchService,
    NoProviderAdvice,
    NoProviderHint,
    SearchTopics,
    counted_providers,
    no_provider_advice,
    partial_providers,
)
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
"""An enabled provider this build could not build, whose credentials words name no cure: no provider of
this build is one (only GovInfo and Semantic Scholar are ever unbuilt, and both have a cure), so a
stand-in registry makes one."""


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


def advice_for(outcome: SearchOutcome) -> NoProviderAdvice:
    return no_provider_advice(
        outcome.provider_statuses, not_enabled=outcome.not_enabled, unbuilt=outcome.unbuilt
    )


def named(*providers: str, topic_id: str | None = NHI) -> SearchRequest:
    return SearchRequest(query="health insurance", topic_id=topic_id, providers=providers)


def openalex_and_failing_rss() -> ProvidersOnHand:
    return ProvidersOnHand(
        FakeSearchProvider("openalex", default_results=(build_candidate_result(provider="openalex"),)),
        FailingRss(),
    )


# --------------------------------------------------------------------------------------------
# What the outcome records: the selected providers not enabled, and those enabled but unbuilt
# --------------------------------------------------------------------------------------------


def test_no_provider_asked_records_each_named_provider_as_not_enabled_or_unbuilt_in_selection_order() -> None:
    outcome = outcome_of(ProvidersOnHand(), named("govinfo", "gdelt", "semantic_scholar", "google_news"))

    assert (outcome.not_enabled, outcome.unbuilt) == (
        ("gdelt", "google_news"),
        ("govinfo", "semantic_scholar"),
    )


def test_no_provider_asked_records_a_provider_off_its_topic_as_neither() -> None:
    """federal_register is off politics-test-topic: neither settings' gap, so in neither list."""
    outcome = outcome_of(
        ProvidersOnHand(), named("federal_register", "semantic_scholar", topic_id=OTHER_TOPIC)
    )

    assert (outcome.not_enabled, outcome.unbuilt) == ((), ("semantic_scholar",))


def test_a_search_that_asked_providers_records_no_built_provider_as_not_enabled_or_unbuilt() -> None:
    """The settings' selection, no topic: openalex and rss built; GovInfo, off every search with no topic,
    is not selected; Semantic Scholar is selected and unbuilt."""
    outcome = outcome_of(openalex_and_failing_rss(), SearchRequest(query="health insurance"))

    assert (outcome.not_enabled, outcome.unbuilt) == ((), ("semantic_scholar",))


def test_a_presets_providers_not_enabled_and_unbuilt_are_recorded_as_a_named_search_records_them() -> None:
    request = SearchRequest(
        query="health insurance", topic_id=NHI, providers=("gdelt", "govinfo"), providers_named=False
    )
    outcome = outcome_of(ProvidersOnHand(), request)

    assert (outcome.not_enabled, outcome.unbuilt) == (("gdelt",), ("govinfo",))


PRESET: Final = DailyPreset(
    name="politics",
    label="Politics",
    description="An invented preset for this test.",
    queries=("health insurance", "medicare for all"),
    pairs=(DailyPair(argument="politics-da", need="uniqueness"),),
    providers=("gdelt", "govinfo"),
)


def test_a_digest_that_asked_no_provider_records_each_preset_provider_once_as_its_searches_did() -> None:
    def preset_search(query: str) -> SearchOutcome:
        request = SearchRequest(query=query, topic_id=NHI, providers=PRESET.providers, providers_named=False)
        return outcome_of(ProvidersOnHand(), request)

    digest = Digest(
        preset=PRESET,
        day=date(2026, 9, 17),
        window=DigestWindow(),
        since=datetime(2026, 9, 17, tzinfo=UTC),
        until=datetime(2026, 9, 18, tzinfo=UTC),
        groups=(),
        outcomes=(preset_search("health insurance"), preset_search("medicare for all")),
        listed_before=0,
        feed_topics=(),
    )

    assert (digest.not_enabled, digest.unbuilt) == (("gdelt",), ("govinfo",))


# --------------------------------------------------------------------------------------------
# The hint when no provider was asked
# --------------------------------------------------------------------------------------------


def test_no_provider_asked_with_every_provider_unbuilt_and_each_line_cured_needs_no_hint() -> None:
    """A keyless Semantic Scholar, the settings' only selection: its line names the key's cure."""
    outcome = outcome_of(ProvidersOnHand(), SearchRequest(query="health insurance"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NONE)


def test_no_provider_asked_with_two_named_providers_unbuilt_each_cured_needs_no_hint() -> None:
    outcome = outcome_of(ProvidersOnHand(), named("govinfo", "semantic_scholar"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NONE)


def test_no_provider_asked_with_every_provider_unbuilt_and_one_line_uncured_names_providers_only() -> None:
    """Enabled but unbuilt, so `enable them in providers.enabled` is wrong; no cure on rss's line, so a
    hint is still due: naming other providers."""
    outcome = outcome_of(
        ProvidersOnHand(unbuilt={**UNBUILT_WITH_A_CURE, **RSS_WITHOUT_A_CURE}), named("govinfo", "rss")
    )

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NAMED_PROVIDERS)


def test_no_provider_asked_with_one_provider_not_enabled_and_one_unbuilt_names_the_one_to_enable() -> None:
    outcome = outcome_of(ProvidersOnHand(), named("govinfo", "gdelt"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NOT_ENABLED_ONES, ("gdelt",))


def test_no_provider_asked_mixed_names_every_provider_not_enabled_in_selection_order() -> None:
    outcome = outcome_of(ProvidersOnHand(), named("google_news", "semantic_scholar", "gdelt"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NOT_ENABLED_ONES, ("google_news", "gdelt"))


def test_no_provider_asked_mixed_with_an_uncured_unbuilt_provider_still_names_the_one_to_enable() -> None:
    outcome = outcome_of(ProvidersOnHand(unbuilt=RSS_WITHOUT_A_CURE), named("rss", "gdelt"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.NOT_ENABLED_ONES, ("gdelt",))


def test_no_provider_asked_with_every_provider_not_enabled_keeps_the_hint_as_before() -> None:
    outcome = outcome_of(ProvidersOnHand(), named("gdelt", "google_news"))

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.SETTINGS, ("gdelt", "google_news"))


def test_no_provider_asked_with_a_provider_off_its_topic_keeps_the_hint_as_before() -> None:
    """Off its topic is neither gap v1-e07-t24 is about, so the hint stays as it was, beside an unbuilt
    provider too."""
    outcome = outcome_of(
        ProvidersOnHand(), named("federal_register", "semantic_scholar", topic_id=OTHER_TOPIC)
    )

    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.SETTINGS)


def test_no_provider_asked_with_none_selected_keeps_the_hint_as_before() -> None:
    outcome = outcome_of(ProvidersOnHand(unbuilt={}), SearchRequest(query="health insurance"))

    assert outcome.provider_statuses == ()
    assert advice_for(outcome) == NoProviderAdvice(NoProviderHint.SETTINGS)


# --------------------------------------------------------------------------------------------
# The providers a partial search counts
# --------------------------------------------------------------------------------------------


def test_search_partial_counts_only_the_providers_its_status_counts() -> None:
    """GovInfo and Semantic Scholar, uncounted, are not among the providers counted; rss is the one that
    did not answer in full."""
    outcome = outcome_of(openalex_and_failing_rss(), SearchRequest(query="health insurance", topic_id=NHI))
    assert outcome.uncounted == ("govinfo", "semantic_scholar")

    assert counted_providers(outcome.provider_statuses, uncounted=outcome.uncounted) == ("openalex", "rss")
    assert partial_providers(outcome.provider_statuses, uncounted=outcome.uncounted) == ("rss",)


def test_search_partial_counts_a_named_provider_not_configured() -> None:
    outcome = outcome_of(openalex_and_failing_rss(), named("openalex", "rss", "govinfo", "gdelt"))

    assert counted_providers(outcome.provider_statuses, uncounted=outcome.uncounted) == (
        "openalex",
        "rss",
        "govinfo",
        "gdelt",
    )
