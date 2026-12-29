"""Who a cite credits when its page names an editor, or nobody (v1-e09-t59; the PM's rulings of 2026-12-26).

Each page is invented, and goes through :meth:`CitationService.resolve` as a retrieved page does. "Off" is a
service with no chooser, as on the web worker; "asked" scripts what `cite.choose` answers.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.citation.citation_world import JOURNAL_DOI, CitationWorld

from debate_core.application.citation_service import CitationResolution, CitationService
from debate_core.application.cite_choice import CiteChooser
from debate_core.application.credited_authors import ISSUER_NOTE
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Article
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.retrieval.person_names import reads_as_a_person
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
URL: Final = "https://harbor.example/work/tides"
TITLE: Final = "Silt Rises in the Harbor"
FIRST: Final = (
    "Silt has risen in the harbor for nine years, and the port authority says that dredging it again would "
    "cost more than the ferries that depend on the channel have earned in the whole of that time."
)
SECOND: Final = (
    "The channel closed twice in the spring, when the ferries could not turn at low water, and the harbor "
    "master has asked for a second survey before anybody decides whether the dredgers come back."
)
SITE: Final = "Harbor Institute"


def page(
    *, title: str = TITLE, named: str = "Dana Pike", under: str = "", after: str = "", beside: str = "",
    head: str = "", site: str = SITE,
) -> bytes:  # fmt: skip
    """A page whose metadata names `named`, with `under` between its title and its text, `after` the text and
    `beside` the article."""
    meta = f'<meta name="author" content="{named}">' if named else ""
    return (
        f'<html><head><title>{title}</title><meta property="og:title" content="{title}">'
        f'<meta property="og:site_name" content="{site}">{meta}{head}</head><body>'
        f"<nav><a href='/'>Home</a></nav><main><h1>{title}</h1>{under}<p>{FIRST}</p><p>{SECOND}</p>{after}"
        f"</main>{beside}</body></html>"
    ).encode()


def published_by(name: str, kind: str = "Organization", article: str = "Article") -> str:
    """Typed data that names the site's publisher, by `@id` as most sites write it."""
    nodes = [
        {"@type": article, "headline": ""},
        {"@type": "WebSite", "publisher": {"@id": "#body"}},
        {"@type": kind, "@id": "#body", "name": name},
    ]
    return f'<script type="application/ld+json">{json.dumps({"@graph": nodes})}</script>'


def resolve(
    raw: bytes, *answers: Any, url: str = URL, closing: tuple[str, ...] = (), crossref: bool = False
) -> tuple[CitationResolution, list[dict[str, Any]]]:
    """The cite of `raw`, `cite.choose` giving `answers`, or off when there are none; and what it saw."""
    router = ScriptedModelRouter(answers)

    async def scenario() -> CitationResolution:
        world = CitationWorld()
        guard = StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY / "prompts"))
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            doi_metadata=world.doi_client if crossref else None,
            chooser=CiteChooser(guard=guard) if answers else None,
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000059", canonical_url=url, title=url)
        )
        text = "\n\n".join((FIRST, SECOND, *closing))
        return await service.resolve(article, await world.add_snapshot(article, raw, url, text=text))

    return asyncio.run(scenario()), [dict(call.prompt.variables) for call in router.calls]


def credited(resolution: CitationResolution) -> tuple[tuple[str, ...] | None, bool]:
    return resolution.citation.authors.value, resolution.citation.authors.verified


# --------------------------------------------------------------------------------------------
# An editor is not an author (ac2)
# --------------------------------------------------------------------------------------------


def test_the_authors_under_the_title_are_cited_in_place_of_the_editor_the_metadata_names() -> None:
    raw = page(
        head='<script type="application/ld+json">{"@type": "Article", "author": {"@type": "Person", '
        '"name": "Dana Pike", "jobTitle": "Managing Editor"}}</script>',
        under="<h4><a href='/9'>March 2026, Volume 9, Issue 3</a></h4>"
        "<p>Authors:</p><p>Mara Quell, Tobin Asher</p>",
        after="<p>Mara Quell is a hydrologist at Saltmarsh University.</p>",
    )

    off, _ = resolve(raw)
    asked, (shown,) = resolve(raw, {})

    for citation in (off.citation, asked.citation):
        assert citation.authors.value == ("Mara Quell", "Tobin Asher")
        assert (citation.authors.source, citation.authors.verified) == (CitationFieldSource.BYLINE, False)
        assert citation.author_credentials.value is None, "the editor's job is nobody's credential"
        assert "authors" in citation.unverified_fields
    assert shown["authors"].splitlines()[0] == "1. Mara Quell; Tobin Asher (byline)"
    assert "2. Dana Pike" in shown["authors"], "the metadata's name stays for the model to weigh"
    assert "about Mara Quell: Mara Quell is a hydrologist at Saltmarsh University." in shown["regions"]


@pytest.mark.parametrize(
    ("under", "authors"),
    [
        pytest.param("<p>By Mara Quell and Tobin Asher</p>", ("Mara Quell", "Tobin Asher"), id="by"),
        pytest.param(
            "<div>By</div><div>Mara Quell</div><div>, </div><div>Tobin Asher</div>",
            ("Mara Quell", "Tobin Asher"),
            id="a line for each piece",
        ),
        pytest.param(
            "<p>Authors:</p><ul><li>Mara Quell</li><li>Tobin Asher</li></ul><p>Share</p>",
            ("Mara Quell", "Tobin Asher"),
            id="a line for each author",
        ),
        pytest.param(
            "<p>Written by: Mara Quell, PhD, and Tobin de la Cruz | March 3, 2026</p>",
            ("Mara Quell", "Tobin de la Cruz"),
            id="letters after a name, and a date set off",
        ),
        pytest.param("<p>By Mara Quell, Staff Writer</p>", ("Mara Quell",), id="a role after the name"),
        pytest.param(
            "<p>By Mara Quell</p><p>Introduction</p><p>By Ines Reed, Director</p>",
            ("Mara Quell",),
            id="whoever introduces it is no author",
        ),
    ],
)
def test_each_form_of_author_line_is_read(under: str, authors: tuple[str, ...]) -> None:
    assert credited(resolve(page(under=under))[0]) == (authors, False)


RELATED: Final = '<div class="author">By Mara Quell</div>'


@pytest.mark.parametrize(
    ("named", "arrangement"),
    [
        pytest.param("Dana Pike", {"under": "<p>Authors: Staff</p>"}, id="staff"),
        pytest.param("Dana Pike", {"under": "<p>By Port Marsh Newsroom</p>"}, id="a newsroom"),
        pytest.param("Dana Pike", {"under": "<p>By Mara Quell2</p>"}, id="a footnote's number"),
        pytest.param("Dana Pike", {"under": "<p>By Mara Quell and Staff</p>"}, id="a person and staff"),
        pytest.param("Dana Pike", {"under": "<p>By Associated Press</p>"}, id="a news agency"),
        pytest.param("Dana Pike", {"under": "<p>By Mara Quell and Port Union</p>"}, id="a person and a body"),
        pytest.param("Dana Pike", {"under": "<p>By September 14, 2026</p>"}, id="a date"),
        pytest.param("Dana Pike", {"under": "<p>By Mara Quell View Profile</p>"}, id="a link's text"),
        pytest.param(
            "Dana Pike", {"under": "<p>By Harbor Weekly</p>", "site": "The Harbor Weekly"}, id="the site"
        ),
        pytest.param(
            "Dana Pike", {"under": "<p>By Mara Quell, Fellow, Port Marsh</p>"}, id="a place after a role"
        ),
        pytest.param("Dana Pike", {"beside": f"<aside>{RELATED}</aside>"}, id="a sidebar after the article"),
        pytest.param("Dana Pike", {"under": f"<aside>{RELATED}</aside>"}, id="a sidebar under the title"),
        pytest.param(
            "Dana Pike",
            {"under": f'<div class="related-posts">{RELATED}</div>'},
            id="a box of related articles",
        ),
        pytest.param(
            "Dana Pike",
            {"under": f"<h3><a href='/x'>Ferries Stop</a></h3>{RELATED}"},
            id="another article's title before it",
        ),
        pytest.param(
            "Dana Pike",
            {"under": f"<p><a href='/x'>Ferries Stop for the Spring</a></p>{RELATED}"},
            id="another article's title that is no heading",
        ),
        pytest.param("Dana Pike", {"after": "<p>By Mara Quell</p>"}, id="after the text"),
        pytest.param("Robert Quell", {"under": "<p>By Bob Quell</p>"}, id="a nickname"),
        pytest.param("R. Quell", {"under": "<p>By Mara Quell</p>"}, id="an initial"),
    ],
)
def test_a_line_that_may_not_name_the_articles_authors_leaves_the_metadata_standing(
    named: str, arrangement: dict[str, str]
) -> None:
    assert credited(resolve(page(named=named, **arrangement))[0]) == ((named,), True)


@pytest.mark.parametrize(
    "name",
    ["Associated Press", "Canadian Press", "Agence France-Presse", "Al Jazeera", "Al Jazeera English"]
    + ["Deutsche Welle", "Human Rights Watch", "Amnesty International", "Doctors Without Borders"]
    + ["Médecins Sans Frontières", "American Red Cross", "World Bank", "Port Union", "Popular Demand"]
    + ["Sponsored Content", "World Health Organization", "Washington Post", "Dow Jones"],
)
def test_a_body_whose_name_looks_like_a_persons_is_nobody(name: str) -> None:
    assert not reads_as_a_person(name)


@pytest.mark.parametrize("name", ["Al Marsh", "Jared Cross", "Ines Post", "Tobin Jones", "Mara World"])
def test_a_person_who_shares_a_word_with_such_a_body_is_one(name: str) -> None:
    assert reads_as_a_person(name)


@pytest.mark.parametrize(
    ("organization", "line", "expected"),
    [
        ("The Associated Press", "Associated Press", ("The Associated Press", True)),
        ("Al Jazeera Media Network", "Al Jazeera", ("Al Jazeera Media Network", True)),
        ("Human Rights Watch Inc", "Human Rights Watch", ("Human Rights Watch Inc", True)),
        ("Saltmarsh Voices Inc", "Saltmarsh Voices", ("Saltmarsh Voices Inc", True)),
        ("The Saltmarsh Voices", "Upper Saltmarsh Voices", ("The Saltmarsh Voices", True)),
        (SITE, "Mara Quell", ("Mara Quell", True)),
    ],
    ids=["an agency", "a network", "a body", "a name we do not know", "the longer on the line", "a person"],
)
def test_a_typed_organization_gives_way_to_a_person_and_never_to_its_own_name(
    organization: str, line: str, expected: tuple[str, bool]
) -> None:
    author = {"@type": "Article", "author": {"@type": "Organization", "name": organization}}
    head = f'<script type="application/ld+json">{json.dumps(author)}</script>'

    resolution, _ = resolve(page(named="", head=head, under=f"<p>By {line}</p>"))

    assert credited(resolution) == ((expected[0],), expected[1])
    assert resolution.citation.authors_are_organizations is (expected[0] == organization)


@pytest.mark.parametrize(
    ("named", "after", "expected"),
    [
        pytest.param(
            "Mara Quell",
            "<p>Mara Quell is the editor of Silt Review.</p>",
            (("Mara Quell",), True),
            id="an author who edits something",
        ),
        pytest.param(
            "Mara Quell; Dana Pike",
            "<p>Dana Pike is the editor of Silt Review.</p>",
            (("Mara Quell", "Dana Pike"), False),
            id="one the line leaves out stays, unverified",
        ),
        pytest.param(
            "Mara Quell; Tobin Asher; Dana Pike",
            "<p>Edited by Dana Pike</p>",
            (("Mara Quell", "Tobin Asher"), False),
            id="only the one the page labels its editor goes",
        ),
        pytest.param(
            "Mara Quell; Tobin Pike",
            "<p>Managing Editor:</p><p>Dana Pike</p>",
            (("Mara Quell", "Tobin Pike"), False),
            id="an editor's namesake stays",
        ),
    ],
)
def test_nobody_the_metadata_names_beside_an_author_is_dropped_but_a_labelled_editor(
    named: str, after: str, expected: tuple[tuple[str, ...], bool]
) -> None:
    assert credited(resolve(page(named=named, under="<p>By Mara Quell</p>", after=after))[0]) == expected


JOURNAL_TITLE: Final = "Moral Hazard and the Return of Lost Species"
"""The title Crossref's invented answer gives, so that the page's author line is under it."""


def test_crossref_and_arxivs_abstract_page_come_before_the_author_line() -> None:
    line = "<p>By Dana Pike</p>"
    journal = page(
        title=JOURNAL_TITLE, named="", under=line, head=f'<meta name="citation_doi" content="{JOURNAL_DOI}">'
    )
    abstract = page(
        named="",
        under=line,
        head='<meta name="citation_author" content="Quell, Mara"><meta name="citation_arxiv_id" '
        f'content="2403.98765"><meta name="citation_title" content="{TITLE}">',
    )

    deposited, _ = resolve(journal, crossref=True)
    preprint, _ = resolve(abstract, url="https://arxiv.org/abs/2403.98765")

    assert credited(deposited) == (("Rhea Okonkwo-Hale", "Tomas Lindqvist"), True)
    assert credited(preprint) == (("Mara Quell",), True)


# --------------------------------------------------------------------------------------------
# An organization's own statement (ac3)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("title", "site", "head"),
    [
        pytest.param("Tidal Power Open Letter: Port Researchers | Harbor Institute", SITE, published_by(SITE),
                     id="typed data names the publisher"),
        pytest.param("Harbor Institute’s Joint Statement on Tides", SITE, "", id="the title names it"),
        pytest.param("HICE position on tides", "Harbor Institute for Coastal Energy", "", id="its initials"),
        pytest.param("Press Release: Statement by the Harbor Institute on Tides", SITE, "", id="by it"),
        pytest.param("Our Position on Tidal Power", SITE, published_by(SITE), id="our position"),
        pytest.param("The HICE Position", "Harbor Institute for Coastal Energy", "", id="its position"),
        pytest.param("Harbor Institute Open Letter on Tides", SITE, "", id="its name before a letter"),
        pytest.param("Joint Open Letter on Tides", SITE, published_by(SITE), id="a neutral word before one"),
        pytest.param("Open Letter to the Port Union from Harbor Institute", SITE, "", id="from it"),
    ],
)  # fmt: skip
def test_an_organizations_own_statement_is_cited_to_it_unverified(title: str, site: str, head: str) -> None:
    resolution, (shown,) = resolve(page(title=title, named="", site=site, head=head), {})

    assert shown["authors"] == "(none)"
    assert credited(resolution) == ((site,), False)
    assert resolution.citation.authors_are_organizations
    assert resolution.author_note == ISSUER_NOTE


LETTER: Final = "Open Letter on Tidal Power"


@pytest.mark.parametrize(
    ("title", "more"),
    [
        pytest.param("Silt Rises | Harbor Institute", {}, id="an ordinary title with the site's name"),
        pytest.param(
            "Open Letter on Tides | Harbor Institute", {"head": ""}, id="only the site's name ties it"
        ),
        pytest.param(
            "Open Letter on Tides | HICE",
            {"head": "", "site": "Harbor Institute for Coastal Energy"},
            id="only its initials at the end tie it",
        ),
        pytest.param("HI Open Letter on Tides", {"head": ""}, id="two letters are no initials"),
        pytest.param("The Bank’s Statement Was a Mistake", {}, id="an article about a statement"),
        pytest.param("The Statement on Tides Misses the Point", {}, id="another"),
        pytest.param("Why We Signed the Open Letter", {}, id="an article about a letter"),
        pytest.param("Statement by Mara Quell on Tidal Power", {}, id="a person's, by"),
        pytest.param("Mara Quell: Statement on Tidal Power", {}, id="a person's, named first"),
        pytest.param("Statement of Senator Quell", {}, id="a person's, of"),
        pytest.param("Port Union’s Statement on Tides", {}, id="another body's, possessive"),
        pytest.param("Port Union Statement on Tides", {}, id="another body's, named first"),
        pytest.param("Open Letter from the Port Union", {}, id="another body's, from"),
        pytest.param("Statement by Harbor Institute and Port Union", {}, id="shared with another body"),
        pytest.param("Red Cross: Statement on Tides", {}, id="another body's, before a colon"),
        pytest.param("Press Release: Statement by Port Union", {}, id="another body's, after a colon"),
        pytest.param(
            "Open Letter to the Harbor Institute from coastal scientists",
            {},
            id="a letter to it, from others",
        ),
        pytest.param("Open Letter to Our Friends at Harbor Institute", {}, id="a letter to it"),
        pytest.param(
            "Open Letter on Tides from coastal scientists", {}, id="others', from, in small letters"
        ),
        pytest.param("Statement on Tides, by coastal mayors", {}, id="others', by, in small letters"),
        pytest.param("Scientists Open Letter on Tides", {}, id="others', before a letter"),
        pytest.param(
            "Saltmarsh Voices Open Letter on Tides", {}, id="a body's we do not know, before a letter"
        ),
        pytest.param("Port Union Open Letter", {}, id="another body's letter on nothing said"),
        pytest.param("Ferry Workers Open Letter", {}, id="others' letter on nothing said"),
        pytest.param("Statement on Tides, Signed by 40 Mayors", {}, id="signed by others"),
        pytest.param("Statement on Tides, Signed by Harbor Institute", {}, id="signed by it among others"),
        pytest.param("Harbor Institute position for director", {}, id="a job"),
        pytest.param("Harbor Institute position in the market", {}, id="a place in a market"),
        pytest.param("The Position on Tidal Power", {}, id="any use of position"),
        pytest.param(LETTER, {"head": published_by(SITE, article="NewsArticle")}, id="a news article"),
        pytest.param(
            LETTER, {"head": published_by(SITE, kind="NewsMediaOrganization")}, id="a news publisher"
        ),
        pytest.param(LETTER, {"under": "<p>By Staff</p>"}, id="a byline that names nobody"),
        pytest.param(LETTER, {"after": '<div class="author-bio"><p>She swims.</p></div>'}, id="a bio"),
        pytest.param(LETTER, {"after": "<h3>About the author</h3>"}, id="an author's heading"),
    ],
)
def test_a_page_that_may_be_somebody_elses_is_not_cited_to_its_site(title: str, more: dict[str, str]) -> None:
    arrangement = {"head": published_by(SITE), **more}

    resolution, _ = resolve(page(title=title, named="", **arrangement), {})

    assert (credited(resolution), resolution.author_note) == ((None, False), None)


@pytest.mark.parametrize(
    "ending",
    ["Mara Quell", "— Mara Quell, Port Marsh", "Mara Quell is a hydrologist at Saltmarsh University."]
    + ["Human Rights Watch"],
)
def test_a_signed_statement_is_not_the_sites(ending: str) -> None:
    resolution, _ = resolve(
        page(title="Statement on Tides", named="", head=published_by(SITE), after=f"<p>{ending}</p>"),
        {},
        closing=(ending,),
    )

    assert resolution.citation.authors.value is None


def test_a_statement_keeps_no_author_where_the_step_is_off_or_fails_or_names_somebody() -> None:
    raw = page(
        title=LETTER, named="", head=published_by(SITE), after="<p>Mara Quell drafted this letter.</p>"
    )
    ending = ("Mara Quell drafted this letter.",)

    off, _ = resolve(raw, closing=ending)
    failed, _ = resolve(raw, ProviderUnavailable("bedrock", "unreachable"), closing=ending)
    _, (shown,) = resolve(raw, {}, closing=ending)
    region = next(line for line in shown["regions"].splitlines() if "drafted this letter" in line)
    number = int(region[1 : region.index("]")])
    named, _ = resolve(raw, {"author_names": [{"region": number, "name": "Mara Quell"}]}, closing=ending)

    assert (credited(off), off.author_note) == ((None, False), None)
    assert (credited(failed), failed.author_note) == ((None, False), None)
    assert failed.choice_code == "PROVIDER_UNAVAILABLE"
    assert (named.citation.authors.value, named.author_note) == (("Mara Quell",), None)


SIGNERS: Final = (
    "Mara Quell, Professor of Hydrology, Saltmarsh University",
    "Tobin Asher, Director, Port Museum",
    "Ines Reed, Engineer",
)


@pytest.mark.parametrize(
    ("heading", "people"),
    [
        pytest.param("Signed", SIGNERS[:2], id="under a heading"),
        pytest.param("", SIGNERS, id="one under another"),
    ],
)
def test_signers_are_neither_offered_nor_taken_as_the_authors(heading: str, people: tuple[str, ...]) -> None:
    listed = "".join(f"<p>{line}</p>" for line in (heading, *people))
    raw = page(title=LETTER, named="", head=published_by(SITE), after=listed)
    _, (shown,) = resolve(raw, {}, closing=people)
    region = next(line for line in shown["regions"].splitlines() if "Mara Quell" in line)
    number = int(region[1 : region.index("]")])

    resolution, calls = resolve(
        raw, {"author_names": [{"region": number, "name": "Mara Quell"}]}, {}, closing=people
    )

    assert shown["authors"] == "(none)"
    assert len(calls) == 2, "the answer that names a signer is refused, and asked for once more"
    assert credited(resolution) == ((SITE,), False)


# --------------------------------------------------------------------------------------------
# How many authors credentials are looked for (ac4)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("named", "after", "limit"),
    [
        ("Mara Quell; Tobin Asher; Ines Reed; Dana Pike", "", 4),
        ("Mara Quell; Tobin Asher; Ines Reed", "", None),
        (
            "Mara Quell; Tobin Asher; Ines Reed; Dana Pike",
            '<div class="author-bio"><p>Dana Pike is a fellow at Port Museum.</p></div>',
            None,
        ),
    ],
    ids=["four", "three", "a source gives the fourth's"],
)
def test_the_limit_on_credentials_is_told_only_where_it_applied(
    named: str, after: str, limit: int | None
) -> None:
    raw = page(named=named, after=after)

    asked, _ = resolve(raw, {})
    off, _ = resolve(raw)

    assert asked.authors_past_the_credentials_limit == limit
    assert off.authors_past_the_credentials_limit is None, "nothing looked, so nothing is said"
