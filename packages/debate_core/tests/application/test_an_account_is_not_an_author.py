"""A site's account name is never the author (v1-e09-t64; the PM's rulings of 2026-12-27).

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

from debate_core.application.citation_service import CitationResolution, CitationService, format_cite
from debate_core.application.cite_choice import CiteChooser
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Article
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
URL: Final = "https://ferry.example/work/silt"
SITE: Final = "Harbor Tides"
TITLE: Final = "Silt Rises in the Harbor"
TEXT: Final = (
    "Silt has risen in the harbor for nine years, and the port authority says that dredging it again would "
    "cost more than the ferries that depend on the channel have earned in the whole of that time.",
    "The channel closed twice in the spring, when the ferries could not turn at low water, and the harbor "
    "master has asked for a second survey before anybody decides whether the dredgers come back.",
)
OTHERS_TITLE: Final = '<a href="/work/channel"><h3>Why a River Changes Its Course</h3></a>'
THEIR_LINK: Final = '<a href="/by/mara-quell">Mara Quell</a>'
AUTHOR_LINK: Final = '<a rel="author" href="/by/mara-quell">Mara Quell</a>'
CITED: Final = "<h3>How to cite this page</h3><p>Quell, M. (2026). {}. Harbor Tides.</p>"


def person(name: str, **more: Any) -> dict[str, Any]:
    return {"@type": "Person", "name": name, **more}


def body(name: str) -> dict[str, Any]:
    return {"@type": "Organization", "name": name}


def page(
    *authors: dict[str, Any] | str, meta: str = "", under: str = "", after: str = "", site: str = SITE,
    more: dict[str, Any] | None = None, title: str = TITLE,
) -> bytes:  # fmt: skip
    """A page whose typed data names `authors` and whose author tag names `meta`, with `under` between its
    title and its text, and `after` the text."""
    article = {"@type": "Article", "headline": title, "author": list(authors), **(more or {})}
    tag = f'<meta name="author" content="{meta}">' if meta else ""
    return (
        f'<html><head><meta charset="utf-8"><title>{title}</title>{tag}'
        f'<meta property="og:site_name" content="{site}">'
        f'<script type="application/ld+json">{json.dumps(article)}</script></head><body>'
        f"<nav><a href='/'>Home</a></nav><main><h1>{title}</h1>{under}"
        f"{''.join(f'<p>{paragraph}</p>' for paragraph in TEXT)}{after}</main></body></html>"
    ).encode()


def resolve(
    raw: bytes, *answers: Any, url: str = URL, crossref: bool = False
) -> tuple[CitationResolution, list[dict[str, Any]]]:
    """The cite of `raw`, `cite.choose` giving `answers`, or off when there are none; and what it saw."""
    router = ScriptedModelRouter(answers)
    chooser = None
    if answers:
        registry = PromptRegistry.load(REPOSITORY / "prompts")
        chooser = CiteChooser(guard=StructuredOutputGuard(router, registry))

    async def scenario() -> CitationResolution:
        world = CitationWorld()
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            doi_metadata=world.doi_client if crossref else None,
            chooser=chooser,
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000064", canonical_url=url, title=url)
        )
        return await service.resolve(
            article, await world.add_snapshot(article, raw, url, text="\n\n".join(TEXT))
        )

    return asyncio.run(scenario()), [dict(call.prompt.variables) for call in router.calls]


def credited(raw: bytes, **how: Any) -> tuple[tuple[str, ...] | None, bool]:
    authors = resolve(raw, **how)[0].citation.authors
    return authors.value, authors.verified


def note(account: str) -> str:
    return (
        f'The page names no writer, only the account "{account}" that posted it. '
        "Find out who wrote it before you use this card."
    )


NOBODY: Final = (None, False)
WEBSITE: Final = "<script type='application/ld+json'>{}</script>".format(
    json.dumps({"@graph": [{"@type": "WebSite", "publisher": {"@id": "#us"}}, {**body(SITE), "@id": "#us"}]})
)
"""Typed data that names the site's publisher by `@id`, as most sites write it."""


# --------------------------------------------------------------------------------------------
# What stays exactly as it was
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    ["Quell", "AFP", "马拉", "mara quell", "O'Quell", "de Quell", "Harbor Staff", "Staff", "Editor",
     "Contributor", "Harbor Institute", "openHarbor", "Guest Moderator", "Ad Min"],
)  # fmt: skip
@pytest.mark.parametrize("where", ["typed data", "author tag", "byline"])
def test_a_name_that_is_no_account_stays_the_verified_author(name: str, where: str) -> None:
    raw = {
        "typed data": page(person(name)),
        "author tag": page(meta=name),
        "byline": page(under=f'<p class="byline">By {name}</p>'),
    }[where]

    assert credited(raw) == ((name,), True)


@pytest.mark.parametrize("name", ["openferry", "harbortides"], ids=["another", "the site"])
@pytest.mark.parametrize("tagged", [False, True], ids=["alone", "in the author tag too"])
def test_an_organization_that_typed_data_names_stays_in_lower_case(name: str, tagged: bool) -> None:
    assert credited(page(body(name), meta=name if tagged else "")) == ((name,), True)


@pytest.mark.parametrize("name", ["mara-quell", "mara.quell", "mara_quell", "mara-quéll", "maraquell"])
@pytest.mark.parametrize(
    "shown",
    [
        pytest.param({"under": '<p><a href="/by/{}">Mara Quell</a></p>'}, id="a link to that login's page"),
        pytest.param({"under": '<p><a rel="author" href="/p/7">Mara Quell</a></p>'}, id="an author link"),
        pytest.param({"under": '<p class="byline">Mara Quell</p>'}, id="a byline"),
        pytest.param({"bio": "Mara Quell, a hydrologist, writes on silt."}, id="a typed bio"),
    ],
)
def test_a_login_the_page_spells_out_as_a_person_stays_the_verified_author(
    name: str, shown: dict[str, str]
) -> None:
    bio = {"description": shown["bio"]} if "bio" in shown else {}

    raw = page(person(name, **bio), under=shown.get("under", "").format(name))

    assert credited(raw) == ((name,), True)


def test_a_byline_with_by_before_the_full_name_spells_it_out_too() -> None:
    raw = page(person("mara-quell"), under='<p class="byline">By Mara Quell</p>')

    assert credited(raw) == (("mara-quell",), True)


def test_a_writers_own_address_is_not_the_name_of_a_site() -> None:
    raw = page(person("maraquell"), under='<p><a href="/by/maraquell">Mara Quell</a></p>')

    assert credited(raw, url="https://maraquell.example/silt") == (("maraquell",), True)


# --------------------------------------------------------------------------------------------
# What is an account
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "account"),
    [
        *((name, name) for name in ("admin", "Admin", "ADMIN", "site-admin", "Site Admin", "Guest Author")),
        ("Posted by admin", "admin"),
        ("Submitted by: Web Admin", "Web Admin"),
        ("Published by mquell", "mquell"),
        ("Uploaded by mquell", "mquell"),
        ("mquell", "mquell"),
        ("harbortides", "harbortides"),
        pytest.param("tide", "tide", id="a limit: a pen name in lower case"),
        pytest.param("openferry", "openferry", id="a limit: an untyped organization in lower case"),
    ],
)
@pytest.mark.parametrize("where", ["typed data", "author tag", "byline"])
def test_an_account_gives_no_author_and_the_note_quotes_it(name: str, account: str, where: str) -> None:
    raw = {
        "typed data": page(person(name)),
        "author tag": page(meta=name),
        "byline": page(under=f'<p class="byline">{name}</p>'),
    }[where]

    resolution, _ = resolve(raw)

    citation = resolution.citation
    assert (citation.authors.value, citation.authors.verified) == NOBODY
    assert "authors" in format_cite(citation, provenance_mode=resolution.provenance_mode).missing_fields
    assert resolution.author_note == note(account)


@pytest.mark.parametrize(
    "shown",
    [
        pytest.param(f'<div class="comments">{AUTHOR_LINK}</div>', id="a comment"),
        pytest.param("<p>Thanks go to Mara Quell for her map.</p>", id="a sentence"),
        pytest.param(f"<p>Thanks go to {THEIR_LINK}.</p>", id="a link in a sentence"),
        pytest.param(f"<ul><li>{OTHERS_TITLE}{AUTHOR_LINK}</li></ul>", id="another article's box"),
        pytest.param(f"<nav>{AUTHOR_LINK}</nav>", id="a menu"),
        pytest.param(f"<p>{THEIR_LINK}</p>", id="a link away from the title"),
        pytest.param('<h2><a href="/work/7">Mara Quell</a></h2>', id="a heading that links elsewhere"),
    ],
)  # fmt: skip
def test_a_full_name_that_stands_anywhere_else_saves_no_login(shown: str) -> None:
    assert credited(page(person("mara-quell"), after=shown)) == NOBODY


def test_a_byline_that_holds_more_than_the_full_name_saves_no_login_and_is_credited_itself() -> None:
    raw = page(person("mara-quell"), under='<p class="byline">Mara Quell, Dana Pike</p>')

    assert credited(raw) == (("Mara Quell", "Dana Pike"), True)


def test_a_title_that_is_the_full_name_saves_no_login() -> None:
    assert credited(page(person("mara-quell"), title="Mara Quell")) == NOBODY


@pytest.mark.parametrize(
    "bio",
    ["The work of Mara Quell.", "Mara Quells", "mara quell writes on silt.", "Dana Pike met Mara Quell."],
)
def test_a_typed_bio_that_does_not_open_with_the_full_name_saves_no_login(bio: str) -> None:
    assert credited(page(person("mara-quell", description=bio))) == NOBODY


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param({}, NOBODY, id="the site"),
        pytest.param({"site": "Ferry News", "more": {"isPartOf": body(SITE)}}, NOBODY, id="the publication"),
        pytest.param({"site": "Ferry News", "more": {"publisher": body(SITE)}}, NOBODY, id="the publisher"),
        pytest.param({"site": "Ferry News", "after": WEBSITE}, NOBODY, id="a publisher named by its id"),
        pytest.param(
            {"site": "Ferry News", "beside": body(SITE)},
            ((SITE,), True),
            id="an organization typed as an author",
        ),
    ],
)
def test_a_bodys_own_name_in_full_saves_no_login_and_takes_no_place(
    raw: dict[str, Any], expected: tuple[tuple[str, ...] | None, bool]
) -> None:
    """ "Harbor Tides" reads as a person's name."""
    link = '<p><a rel="author" href="/by/harbortides">Harbor Tides</a></p>'
    beside = [raw["beside"]] if "beside" in raw else []
    rest = {key: value for key, value in raw.items() if key != "beside"}

    assert credited(page(person("harbortides"), *beside, under=link, **rest)) == expected


# --------------------------------------------------------------------------------------------
# Who is credited then
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("line", ["", "<p>By Mara Quell</p>"], ids=["no author line", "an author line"])
def test_a_person_beside_an_account_keeps_the_status_they_have_today(line: str) -> None:
    raw = page(
        person("admin", jobTitle="Site Editor"),
        person("Mara Quell", jobTitle="Hydrologist"),
        under=line,
    )

    resolution, _ = resolve(raw)

    citation = resolution.citation
    assert (citation.authors.value, citation.authors.verified) == (("Mara Quell",), not line)
    assert citation.author_credentials.value == "Mara Quell, Hydrologist"
    assert resolution.author_note is None


@pytest.mark.parametrize(
    ("raw", "verified"),
    [
        pytest.param({"meta": "Mara Quell"}, True, id="the author tag"),
        pytest.param({"after": '<p class="byline">By Mara Quell</p>'}, False, id="a far byline"),
        pytest.param({"under": f"<p>{AUTHOR_LINK}</p>"}, True, id="an author link"),
        pytest.param({"under": "<p>By Mara Quell</p>"}, True, id="the author line"),
        pytest.param({"after": CITED.format(TITLE)}, True, id="how to cite"),
    ],
)  # fmt: skip
def test_the_person_the_page_names_elsewhere_is_credited_in_the_accounts_place(
    raw: dict[str, Any], verified: bool
) -> None:
    resolution, _ = resolve(page(person("admin", jobTitle="Site Editor"), **raw))

    authors = resolution.citation.authors
    assert authors.value in (("Mara Quell",), ("M. Quell",))
    assert authors.verified is verified
    assert resolution.citation.author_credentials.value is None
    assert resolution.author_note is None


def test_a_byline_that_names_no_person_does_not_take_the_accounts_place_and_the_model_still_sees_it() -> None:
    raw = page(person("admin"), under='<p class="byline">Harbor Desk</p>')

    off, _ = resolve(raw)
    asked, (shown,) = resolve(raw, {})

    for resolution in (off, asked):
        assert resolution.citation.authors.value is None
        assert resolution.author_note == note("admin")
    assert "Harbor Desk" in shown["authors"]
    assert "admin" not in shown["authors"]


@pytest.mark.parametrize(
    ("stated", "name"),
    [
        pytest.param({}, SITE, id="the site"),
        pytest.param({}, "The Harbor Tides", id="the site with the"),
        pytest.param({"more": {"isPartOf": body("Ferry Review")}}, "Ferry Review", id="the publication"),
        pytest.param({"more": {"publisher": body("Ferry Trust")}}, "Ferry Trust", id="the publisher"),
        pytest.param({}, "Ferry", id="its address"),
    ],
)
def test_the_site_does_not_step_into_the_accounts_place(stated: dict[str, Any], name: str) -> None:
    raw = page(person("admin"), body(name), **stated)

    off, _ = resolve(raw)
    asked, (shown,) = resolve(raw, {})

    for resolution in (off, asked):
        assert resolution.citation.authors.value is None
        assert resolution.author_note == note("admin")
    assert name not in shown["authors"]


def test_another_organization_typed_as_an_author_stands_and_so_does_the_site_alone() -> None:
    beside = resolve(page(person("admin"), body("Harbor Institute")))[0]
    alone = resolve(page(body(SITE)))[0]

    for resolution, name in ((beside, "Harbor Institute"), (alone, SITE)):
        assert resolution.citation.authors.value == (name,)
        assert resolution.citation.authors.verified
        assert resolution.citation.authors_are_organizations
        assert resolution.author_note is None


def test_an_accounts_credentials_and_bio_go_with_it() -> None:
    raw = page(
        person("admin", jobTitle="Site Editor", affiliation=body(SITE)),
        after='<div class="author-bio"><p>admin posts the news of the harbor.</p></div>',
    )

    resolution, _ = resolve(raw)

    assert resolution.citation.author_credentials.value is None
    cite = format_cite(resolution.citation, provenance_mode=resolution.provenance_mode)
    assert cite.short_cite == "Harbor Tides ND"
    assert "admin" not in cite.full_cite


def test_the_bio_of_the_person_credited_is_read_past_the_accounts() -> None:
    raw = page(
        person("admin", jobTitle="Site Editor"),
        meta="Mara Quell",
        after='<div class="author-bio"><p>admin posts the news.</p><p>Mara Quell maps silt.</p></div>',
    )

    assert resolve(raw)[0].citation.author_credentials.value == "Mara Quell maps silt."


def test_an_account_named_below_the_author_changes_nothing_but_the_models_list() -> None:
    bio = '<div class="author-bio"><p>Mara Quell maps silt.</p></div>'
    raw = page(person("M. Quell"), meta="admin", under='<p class="byline">Mara Quell</p>', after=bio)

    resolution, (shown,) = resolve(raw, {})

    citation = resolution.citation
    assert (citation.authors.value, citation.authors.verified) == (("M. Quell",), True)
    assert citation.author_credentials.value == "Mara Quell maps silt."
    assert "admin" not in shown["authors"]


def test_crossrefs_authors_stand_without_the_accounts_credentials() -> None:
    raw = page(person("admin", jobTitle="Site Editor"), more={"identifier": JOURNAL_DOI})

    resolution, _ = resolve(raw, crossref=True)

    assert resolution.citation.authors.source is CitationFieldSource.CROSSREF
    assert resolution.citation.authors.verified
    assert "admin" not in (resolution.citation.author_credentials.value or "")
    assert resolution.author_note is None


def test_a_login_the_author_line_spells_out_gives_way_to_the_line_and_loses_nobody() -> None:
    raw = page(person("mara-quell"), person("Tobin Asher"), under="<p>By Mara Quell and Tobin Asher</p>")

    assert credited(raw) == (("Mara Quell", "Tobin Asher"), True)


def test_the_model_sees_the_lines_under_the_title_and_may_name_the_writer() -> None:
    raw = page(person("admin"), under="<p>Mara Quell, Saltmarsh University</p>")
    named = {"author_names": [{"name": "Mara Quell", "region": 1}]}

    resolution, calls = resolve(raw, named, {})

    assert "Mara Quell" in calls[0]["regions"]
    assert "admin" not in calls[0]["authors"]
    assert (resolution.citation.authors.value, resolution.citation.authors.verified) == (
        ("Mara Quell",),
        False,
    )
    assert resolution.author_note is None


def test_an_organizations_own_statement_is_not_credited_to_it_when_an_account_posted_it() -> None:
    title = "Harbor Tides Press Release: Ferries Return in May"
    raw = page(meta="admin", title=title, more={"author": [], "publisher": body(SITE)})

    resolution, _ = resolve(raw, {})

    assert resolution.citation.authors.value is None
    assert resolution.author_note == note("admin")
