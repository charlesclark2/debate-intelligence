"""`cite.choose` inside :meth:`CitationService.resolve`: asked about a retrieved page (v1-e09-t20).

The service shows the chooser the cite the rules derived, every harvested candidate, and regions cut
from the page and the snapshot's text; what it changes is named on the resolution, with the call that
changed it, or why it fell open. Text a user supplied is never shown to it. A service with no chooser
resolves the cite as before. Every page is invented; the router is scripted.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Final

from tests.fixtures.citation.citation_world import CitationWorld

from debate_core.application.citation_service import CitationResolution, CitationService
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID, CiteChooser
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Article, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
URL: Final = "https://tidewater.example/briefs/harbor-dredging"
PAGE: Final = b"""<html><head><meta name="author" content="Dana Editor"></head><body>
<div class="byline">By Mara Quell</div><p>Silt is rising in the harbor.</p>
<div class="author-bio"><p>Mara Quell is a senior fellow at the Tidewater Institute.</p></div>
</body></html>"""
GOOD: Final[dict[str, Any]] = {
    "author_candidate": 2,
    "quals": [{"author": 1, "quals": "senior fellow at the Tidewater Institute", "regions": [3]}],
}


def resolve(
    *answers: Any, provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED, chooser: bool = True
) -> tuple[CitationResolution, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)

    async def scenario() -> CitationResolution:
        world = CitationWorld(with_crossref=False)
        guard = StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY / "prompts"))
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            chooser=CiteChooser(guard=guard) if chooser else None,
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000002", canonical_url=URL, title=URL)
        )
        content_type = (
            "text/html; charset=utf-8" if provenance is ProvenanceMode.PUBLISHER_RETRIEVED else None
        )
        loaded = await world.add_snapshot(article, PAGE, URL, provenance, content_type)
        return await service.resolve(article, loaded)

    return asyncio.run(scenario()), router


def test_the_chooser_is_shown_the_pages_candidates_and_regions_and_its_choice_is_the_cite() -> None:
    resolution, router = resolve(GOOD)

    (call,) = router.calls
    assert call.prompt.prompt_id == CITE_CHOOSE_PROMPT_ID
    variables = call.prompt.variables
    assert variables["url"] == URL
    assert variables["authors"] == "1. Dana Editor (meta_tag)\n2. Mara Quell (heuristic)"
    assert variables["dates"] == "(none)"
    listed = variables["regions"]
    assert isinstance(listed, str)
    regions = listed.split("\n")
    # The bio's words are the third region's, so it is not listed again.
    assert regions[:3] == [
        "[1] byline: By Mara Quell",
        "[2] about Mara Quell: Mara Quell is a senior fellow at the Tidewater Institute.",
        regions[2],
    ]
    # The snapshot's own text closes the regions.
    assert regions[-1].startswith(f"[{len(regions)}] closing: Funders have committed large sums")

    citation = resolution.citation
    assert (citation.authors.value, citation.authors.source, citation.authors.verified) == (
        ("Mara Quell",),
        CitationFieldSource.MODEL,
        False,
    )
    assert citation.author_credentials.value == "senior fellow at the Tidewater Institute"
    assert resolution.chosen_fields == ("authors", "author_credentials")
    assert (resolution.choice_warning, resolution.choice_code) == (None, None)
    assert resolution.choice_model is not None
    assert resolution.choice_model.prompt_id == CITE_CHOOSE_PROMPT_ID


def test_a_choice_that_falls_open_keeps_the_rules_cite_and_says_why() -> None:
    resolution, _ = resolve(ProviderUnavailable("bedrock", "unreachable"))
    plain, _ = resolve(chooser=False)

    assert resolution.citation == plain.citation
    assert resolution.chosen_fields == ()
    assert resolution.choice_code == "PROVIDER_UNAVAILABLE"
    assert resolution.choice_warning == (
        "the model could not be asked; the cite keeps its harvested values (PROVIDER_UNAVAILABLE)"
    )
    assert resolution.choice_model is None


def test_a_service_with_no_chooser_resolves_as_before() -> None:
    resolution, router = resolve(chooser=False)

    assert router.calls == []
    assert resolution.citation.authors.value == ("Dana Editor",)
    assert resolution.citation.authors.source is CitationFieldSource.META_TAG
    assert (resolution.chosen_fields, resolution.choice_warning, resolution.choice_model) == ((), None, None)


def test_text_a_user_supplied_is_never_shown_to_the_chooser() -> None:
    resolution, router = resolve(provenance=ProvenanceMode.USER_SUPPLIED)

    assert router.calls == []
    assert resolution.chosen_fields == ()
    assert resolution.choice_warning is None
