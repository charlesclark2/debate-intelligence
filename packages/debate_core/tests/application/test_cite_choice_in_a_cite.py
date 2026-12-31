"""`cite.choose` inside :meth:`CitationService.resolve`: asked about a retrieved page (v1-e09-t20).

The service shows the chooser the cite the rules derived, every harvested candidate, and regions cut
from the page and the snapshot's text; what it changes is named on the resolution, with the call that
changed it, or why it fell open. Text a user supplied is never shown to it. A service with no chooser
resolves the cite as before. Every page is invented; the router is scripted.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.citation.citation_world import CitationWorld

from debate_core.application import citation_service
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
    *answers: Any,
    provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED,
    chooser: bool = True,
    page: bytes = PAGE,
    credentials_only: bool = False,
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
            credentials_only=credentials_only,
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000002", canonical_url=URL, title=URL)
        )
        content_type = (
            "text/html; charset=utf-8" if provenance is ProvenanceMode.PUBLISHER_RETRIEVED else None
        )
        loaded = await world.add_snapshot(article, page, URL, provenance, content_type)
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


# ------------------------------------------------------------------------------------------------
# Whatever fails, the card keeps its harvested cite (v1-e42-t10)
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("breaks", ["cite_regions", "the model's client", "date_the_credentials"])
def test_an_unexpected_error_in_the_step_keeps_the_harvested_cite_and_logs_its_type_alone(
    breaks: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """Before the model is asked, by the model's own client, and after its answer was read."""
    plain, _ = resolve(chooser=False)
    broken = ValueError("Silt is rising in the harbor.")

    if breaks != "the model's client":
        works = getattr(citation_service, breaks)
        answers = iter([broken])

        def fails_once(*args: Any, **named: Any) -> Any:
            for error in answers:
                raise error
            return works(*args, **named)

        monkeypatch.setattr(citation_service, breaks, fails_once)
    caplog.set_level(logging.DEBUG)

    resolution, _ = resolve(broken if breaks == "the model's client" else GOOD)

    assert resolution.citation == plain.citation
    assert resolution.chosen_fields == ()
    assert (resolution.choice_code, resolution.choice_model) == ("VALUE_ERROR", None)
    logged = [f"{line.getMessage()} {line.exc_info} {line.__dict__}" for line in caplog.records]
    assert any("ValueError" in line for line in logged)
    assert not any("Silt" in line for line in logged)


def test_a_cite_step_that_is_cancelled_is_cancelled(monkeypatch: pytest.MonkeyPatch) -> None:
    def cancelled(*_: object, **__: object) -> None:
        raise asyncio.CancelledError

    monkeypatch.setattr(citation_service, "cite_regions", cancelled)

    with pytest.raises(asyncio.CancelledError):
        resolve(GOOD)


# ------------------------------------------------------------------------------------------------
# The credentials alone (v1-e42-t10)
# ------------------------------------------------------------------------------------------------


def article(*, head: str = "", body: str = "", title: str = "Silt") -> bytes:
    return (
        f"<html><head><title>{title}</title>{head}</head><body><h1>{title}</h1>{body}"
        "<p>Silt is rising in the harbor.</p></body></html>"
    ).encode()


QUELL: Final = '<meta name="author" content="Mara Quell">'
BOTH: Final = QUELL + '<meta name="author" content="Tobin Asher">'
DATED: Final = (
    '<meta property="article:published_time" content="2024-06-10T08:00:00Z">'
    '<script type="application/ld+json">{"@type": "Article", "datePublished": "2024-06-03"}</script>'
)
BIOS: Final = (
    '<div class="byline">By Mara Quell and Tobin Asher</div>'
    "<p>Mara Quell is a senior fellow at the Tidewater Institute.</p>"
    "<p>Ilse Brandt is a professor of hydrology at Saltmarsh University.</p>"
)


def region_of(words: str, page: bytes) -> int:
    """The number of the first region that holds `words`, as `cite.choose` is shown them."""
    _, router = resolve({}, page=page)
    listed = str(router.calls[0].prompt.variables["regions"]).split("\n[")
    return next(number for number, region in enumerate(listed, start=1) if words in region)


def quals(author: int, text: str, region: int) -> dict[str, Any]:
    return {"author": author, "quals": text, "regions": [region]}


def test_the_credentials_alone_are_taken_from_an_answer_that_changes_the_author_and_the_date() -> None:
    """The answer drops one confirmed author, adds a person nobody confirmed and picks another date."""
    page = article(head=BOTH + DATED, body=BIOS)
    hers, theirs = region_of("senior fellow", page), region_of("professor of hydrology", page)
    answer = {
        "author_names": [{"region": theirs, "name": "Ilse Brandt"}, {"region": hers, "name": "Mara Quell"}],
        "date_candidate": 2,
        "quals": [
            quals(1, "professor of hydrology at Saltmarsh University", theirs),
            quals(2, "senior fellow at the Tidewater Institute", hers),
        ],
    }
    plain, _ = resolve(chooser=False, page=page)
    everything, _ = resolve(answer, page=page)

    resolution, _ = resolve(answer, page=page, credentials_only=True)

    assert everything.chosen_fields == ("authors", "author_credentials", "published_at")
    assert resolution.chosen_fields == ("author_credentials",)
    credentials = resolution.citation.author_credentials
    assert credentials.value == "Mara Quell, senior fellow at the Tidewater Institute"
    assert (credentials.source, credentials.verified) == (CitationFieldSource.MODEL, False)
    without = {
        "author_credentials": plain.citation.author_credentials,
        "credentials_dated": plain.citation.credentials_dated,
    }
    assert resolution.citation.evolve(**without) == plain.citation


PAST: Final = "<p>Mara Quell was a hydrologist at Harbor Institute until 2015.</p>"


@pytest.mark.parametrize(
    ("written", "shown"),
    [
        pytest.param("hydrologist at Harbor Institute", "former hydrologist at Harbor Institute", id="past"),
        pytest.param("professor at Harbor Institute", None, id="a word the page never says"),
    ],
)
def test_the_credentials_alone_are_held_to_every_rule_of_a_whole_answer(
    written: str, shown: str | None
) -> None:
    page = article(head=QUELL, body=PAST)
    answer = {"quals": [quals(1, written, region_of("hydrologist", page))]}

    whole, _ = resolve(answer, answer, page=page)
    alone, _ = resolve(answer, answer, page=page, credentials_only=True)

    assert alone.citation.author_credentials.value == shown
    assert alone.citation == whole.citation


SITE: Final = '<meta property="og:site_name" content="Harbor Institute">'


@pytest.mark.parametrize(
    "page",
    [
        pytest.param(
            article(
                head='<meta name="author" content="Dana Editor">',
                body="<p>By Mara Quell</p>" + PAST,
            ),
            id="nobody confirmed it",
        ),
        pytest.param(
            article(
                head='<script type="application/ld+json">{"@type": "Article", "author": '
                '{"@type": "Organization", "name": "Harbor Institute"}}</script>'
            ),
            id="an organization",
        ),
        pytest.param(
            article(
                head='<script type="application/ld+json">{"@type": "Article", "author": {"@type": "Person", '
                '"name": "Mara Quell", "jobTitle": "hydrologist"}}</script>',
                body=PAST,
            ),
            id="credentials in the metadata",
        ),
        pytest.param(article(head=SITE, title="Harbor Institute Open Letter on Tides"), id="nobody named"),
    ],
)
def test_the_credentials_alone_are_asked_for_only_when_a_confirmed_person_has_none(page: bytes) -> None:
    """The last is a statement `cite.choose`, asked about the whole cite, leaves to the organization."""
    plain, _ = resolve(chooser=False, page=page)
    _, asked = resolve({}, page=page)

    resolution, router = resolve({}, page=page, credentials_only=True)

    assert (len(asked.calls), len(router.calls)) == (1, 0)
    assert (resolution.citation, resolution.author_note) == (plain.citation, plain.author_note)
