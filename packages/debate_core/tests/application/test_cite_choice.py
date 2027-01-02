"""`cite.choose`: a model picks a cite's author and date among those harvested, and writes quals (v1-e09-t20).

The chooser runs through the real structured-output guard and the committed prompt registry, on the
scripted router only. Every page, name, date and region is invented; the expected cites, prompt
variables, problems and warnings are written by hand (working agreement 6).
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest

from debate_core.application import cite_choice
from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.citation_service import resolve_citation
from debate_core.application.cite_choice import (
    CITE_CHOOSE_PROMPT_ID,
    CITE_CHOOSE_PROMPT_VERSION,
    AuthorOffer,
    ChoiceOutcome,
    CiteChoice,
    CiteChooser,
    CiteOffer,
    DateOffer,
    apply_choice,
    choice_problems,
    cite_chooser,
    cite_offer,
)
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Citation, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.domain.model_contracts import TaskClass
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested
from debate_core.retrieval.cite_regions import CiteRegion, RegionKind
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
ACCESSED: Final = datetime(2026, 12, 16, 12, 0, tzinfo=UTC)
URL: Final = "https://tidewater.example/briefs/harbor-dredging"

META: Final = CitationFieldSource.META_TAG
BYLINE: Final = CitationFieldSource.BYLINE
JSON_LD: Final = CitationFieldSource.JSON_LD
HEURISTIC: Final = CitationFieldSource.HEURISTIC
MODEL: Final = CitationFieldSource.MODEL

TENTH: Final = Harvested(datetime(2024, 6, 10, 9, 0, tzinfo=UTC), META, "2024-06-10T09:00:00Z")
THIRD: Final = Harvested(datetime(2024, 6, 3, tzinfo=UTC), HEURISTIC, "htmldate 1.11.0: 2024-06-03")
JUNE: Final = Harvested(datetime(2024, 6, 1, tzinfo=UTC), HEURISTIC, "2024/06")

CANDIDATES: Final = CitationCandidates(
    authors=(
        Harvested(("Dana Editor",), META, "Dana Editor"),
        Harvested(("Mara Quell",), BYLINE, "Mara Quell"),
    ),
    author_credentials=(Harvested("Dana Editor, managing editor", JSON_LD, "managing editor"),),
    title=(Harvested("Harbor Dredging Costs", META, "Harbor Dredging Costs"),),
    published_at=(TENTH, THIRD),
    published_months=(JUNE,),
)

REGIONS: Final = (
    CiteRegion(RegionKind.BYLINE, "By Mara Quell and Tobin Asher"),
    CiteRegion(
        RegionKind.BIO,
        "Mara Quell is a senior fellow at the Tidewater Institute and directs its Harbor Program.",
    ),
    CiteRegion(RegionKind.BIO, "Tobin Asher teaches hydrology at Saltmarsh University."),
    CiteRegion(RegionKind.CLOSING, "Silt rose 12 percent in 2023."),
)


def derived(candidates: CitationCandidates = CANDIDATES) -> Citation:
    return resolve_citation(
        candidates, None, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED, accessed_at=ACCESSED
    )


CITE: Final = derived()
OFFER: Final = cite_offer(CITE, CANDIDATES, REGIONS)


def answer(**fields: Any) -> CiteChoice:
    return CiteChoice.model_validate(fields)


def applied(**fields: Any) -> tuple[Citation, tuple[str, ...]]:
    return apply_choice(CITE, answer(**fields), OFFER, prompt_version="1.0.0")


# ------------------------------------------------------------------------------------------------
# The offer
# ------------------------------------------------------------------------------------------------


def test_the_offer_lists_the_cites_own_value_first_then_each_candidate_once() -> None:
    # The rules chose the meta tag's author and its tenth of June.
    assert (CITE.authors.value, CITE.authors.source, CITE.authors.verified) == (("Dana Editor",), META, True)
    assert (
        CiteOffer(
            authors=(
                AuthorOffer(("Dana Editor",), False, META, "Dana Editor"),
                AuthorOffer(("Mara Quell",), False, BYLINE, "Mara Quell"),
            ),
            dates=(
                DateOffer(TENTH.value, DatePrecision.DAY, META, "2024-06-10T09:00:00Z"),
                DateOffer(THIRD.value, DatePrecision.DAY, HEURISTIC, "htmldate 1.11.0: 2024-06-03"),
                DateOffer(JUNE.value, DatePrecision.MONTH, HEURISTIC, "2024/06"),
            ),
            regions=REGIONS,
        )
        == OFFER
    )


def test_an_organization_is_offered_as_one_and_a_cite_with_no_author_starts_with_the_candidates() -> None:
    organization = Harvested(("Tidewater Institute",), JSON_LD, "Tidewater Institute")
    candidates = CitationCandidates(organization_authors=(organization,))
    cite = derived(candidates)

    offer = cite_offer(
        cite.evolve(authors=Citation().authors, authors_are_organizations=False), candidates, ()
    )

    assert offer.authors == (AuthorOffer(("Tidewater Institute",), True, JSON_LD, "Tidewater Institute"),)
    assert offer.cite_has_authors is False
    assert cite_offer(cite, candidates, ()).authors == offer.authors
    assert cite_offer(cite, candidates, ()).cite_has_authors is True
    assert offer.dates == ()


def test_a_month_the_cite_holds_is_offered_first_at_its_precision() -> None:
    cite = derived(CitationCandidates(published_months=(JUNE,)))

    offer = cite_offer(cite, CitationCandidates(published_at=(THIRD,)), ())

    assert [(date.moment, date.precision) for date in offer.dates] == [
        (JUNE.value, DatePrecision.MONTH),
        (THIRD.value, DatePrecision.DAY),
    ]


# ------------------------------------------------------------------------------------------------
# Applying a checked answer
# ------------------------------------------------------------------------------------------------


def test_an_answer_that_agrees_changes_nothing() -> None:
    assert applied(author_candidate=1, date_candidate=1) == (CITE, ())
    assert applied() == (CITE, ())


def test_another_author_candidate_is_taken_from_the_model_never_verified() -> None:
    citation, fields = applied(author_candidate=2)

    assert fields == ("authors", "author_credentials")
    assert citation.authors.value == ("Mara Quell",)
    assert (citation.authors.source, citation.authors.verified) == (MODEL, False)
    assert citation.authors.raw == "cite.choose@1.0.0: author candidate 2 (byline: Mara Quell)"
    assert citation.authors_are_organizations is False
    # The managing editor's credentials described someone else: they go with him.
    assert citation.author_credentials.is_present is False
    # Nothing else moves, and what was verified stays verified.
    assert (citation.published_at, citation.title) == (CITE.published_at, CITE.title)
    assert citation.published_at.verified is True


@pytest.mark.parametrize(
    ("number", "moment", "precision", "raw"),
    [
        (2, datetime(2024, 6, 3, tzinfo=UTC), DatePrecision.DAY, "htmldate 1.11.0: 2024-06-03"),
        (3, datetime(2024, 6, 1, tzinfo=UTC), DatePrecision.MONTH, "2024/06"),
    ],
)
def test_another_date_candidate_is_taken_at_its_own_precision(
    number: int, moment: datetime, precision: DatePrecision, raw: str
) -> None:
    citation, fields = applied(date_candidate=number)

    assert fields == ("published_at",)
    assert (citation.published_at.value, citation.published_at_precision) == (moment, precision)
    assert (citation.published_at.source, citation.published_at.verified) == (MODEL, False)
    assert citation.published_at.raw == f"cite.choose@1.0.0: date candidate {number} (heuristic: {raw})"
    assert citation.authors == CITE.authors


def test_a_chosen_day_is_the_day_its_source_stated_not_the_utc_one() -> None:
    late = Harvested(datetime(2024, 6, 4, 3, 0, tzinfo=UTC), META, "2024-06-03T22:00:00-05:00")
    cite = derived(CitationCandidates(published_months=(JUNE,)))
    offer = cite_offer(cite, CitationCandidates(published_at=(late,), published_months=(JUNE,)), ())

    citation, _ = apply_choice(cite, answer(date_candidate=2), offer, prompt_version="1.0.0")

    assert citation.published_at.value == datetime(2024, 6, 3, tzinfo=UTC)


def test_names_a_region_states_are_the_authors() -> None:
    citation, fields = applied(
        author_names=[{"region": 1, "name": "Mara Quell"}, {"region": 3, "name": "Tobin  Asher"}]
    )

    assert fields == ("authors", "author_credentials")
    assert citation.authors.value == ("Mara Quell", "Tobin Asher")
    assert (citation.authors.source, citation.authors.verified) == (MODEL, False)
    assert citation.authors.raw == "cite.choose@1.0.0: regions 1, 3"
    one, _ = applied(author_names=[{"region": 1, "name": "Mara Quell"}])
    assert one.authors.raw == "cite.choose@1.0.0: region 1"


def test_one_authors_quals_are_the_quals_alone() -> None:
    citation, fields = applied(
        author_candidate=2,
        quals=[{"author": 1, "quals": "senior fellow at the Tidewater Institute", "regions": [2]}],
    )

    assert fields == ("authors", "author_credentials")
    assert citation.author_credentials.value == "senior fellow at the Tidewater Institute"
    assert (citation.author_credentials.source, citation.author_credentials.verified) == (MODEL, False)
    assert citation.author_credentials.raw == "cite.choose@1.0.0: quals from region 2"


def test_several_authors_quals_name_each_author_in_cite_order() -> None:
    citation, _ = applied(
        author_names=[{"region": 1, "name": "Mara Quell"}, {"region": 1, "name": "Tobin Asher"}],
        quals=[
            {"author": 2, "quals": "teaches hydrology at Saltmarsh University", "regions": [3]},
            {"author": 1, "quals": "senior fellow at the Tidewater Institute", "regions": [2, 1]},
        ],
    )

    assert citation.author_credentials.value == (
        "Mara Quell, senior fellow at the Tidewater Institute; "
        "Tobin Asher, teaches hydrology at Saltmarsh University"
    )
    assert citation.author_credentials.raw == "cite.choose@1.0.0: quals from regions 1, 2, 3"


def test_quals_for_the_cites_own_author_replace_its_credentials_and_leave_the_author_verified() -> None:
    citation, fields = applied(quals=[{"author": 1, "quals": "managing editor", "regions": [1]}])

    assert fields == ("author_credentials",)
    assert citation.authors == CITE.authors
    assert (citation.author_credentials.value, citation.author_credentials.source) == (
        "managing editor",
        MODEL,
    )


def test_the_prompt_version_is_named_in_raw() -> None:
    citation, _ = apply_choice(CITE, answer(author_candidate=2), OFFER, prompt_version="1.0.1")

    assert citation.authors.raw == "cite.choose@1.0.1: author candidate 2 (byline: Mara Quell)"


# ------------------------------------------------------------------------------------------------
# What an answer must satisfy
# ------------------------------------------------------------------------------------------------


def kinds(**fields: Any) -> list[tuple[tuple[str | int, ...], str]]:
    return [(tuple(problem.loc), problem.type) for problem in choice_problems(answer(**fields), OFFER)]


def test_a_region_about_one_author_counts_for_nobody_else() -> None:
    about = (
        CiteRegion(RegionKind.ABOUT, "Affiliation: Harbor Institute", about="Quell, Mara"),
        CiteRegion(
            RegionKind.UNDER_TITLE, "Silt Rises / By Tobin Asher, tides editor / Ines Reed is a diver"
        ),
    )
    _, two = two_authors()
    offer = replace(two, regions=about)

    def refused(author: int, quals: str, region: int) -> bool:
        found = choice_problems(
            answer(quals=[{"author": author, "quals": quals, "regions": [region]}]), offer
        )
        return [problem.type for problem in found] == ["not_said_of_the_author"]

    assert not refused(1, "Harbor Institute", 1)
    assert refused(2, "Harbor Institute", 1)
    assert not refused(2, "tides editor", 2)
    assert refused(1, "tides editor", 2)
    assert refused(2, "diver", 2)


def test_a_good_answer_has_no_problems() -> None:
    assert (
        kinds(
            author_candidate=2,
            date_candidate=3,
            quals=[
                {
                    "author": 1,
                    "quals": "Senior fellow at the Tidewater Institute's harbor program",
                    "regions": [2],
                }
            ],
        )
        == []
    )
    assert kinds(author_names=[{"region": 1, "name": "MARA QUELL"}]) == []
    thirty = {"author": 1, "quals": " ".join(["fellow"] * 30), "regions": [2]}
    assert kinds(author_candidate=2, quals=[thirty]) == []


NOT_SAID: Final = [(("quals", 0, "quals"), "not_said_of_the_author")]


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        pytest.param({"author_candidate": 3}, [(("author_candidate",), "out_of_range")], id="author 3 of 2"),
        pytest.param({"date_candidate": 4}, [(("date_candidate",), "out_of_range")], id="date 4 of 3"),
        pytest.param(
            {"author_candidate": 2, "author_names": [{"region": 1, "name": "Mara Quell"}]},
            [(("author_names",), "both_ways")],
            id="a candidate and names",
        ),
        pytest.param(
            {"author_names": [{"region": 5, "name": "Mara Quell"}]},
            [(("author_names", 0, "region"), "out_of_range")],
            id="region 5 of 4",
        ),
        pytest.param(
            {"author_names": [{"region": 1, "name": "Mara Que"}]},
            [(("author_names", 0, "name"), "not_in_region")],
            id="part of a word",
        ),
        pytest.param(
            {"author_names": [{"region": 2, "name": "Tobin Asher"}]},
            [(("author_names", 0, "name"), "not_in_region")],
            id="a name another region states",
        ),
        pytest.param(
            {"author_names": [{"region": 1, "name": "Quell"}]},
            [(("author_names", 0, "name"), "not_a_name")],
            id="a surname alone",
        ),
        pytest.param(
            {"author_names": [{"region": 1, "name": "Mara Quell and Tobin Asher"}]},
            [(("author_names", 0, "name"), "not_a_name")],
            id="two people as one name",
        ),
        pytest.param(
            {"author_names": [{"region": 4, "name": "percent in 2023"}]},
            [(("author_names", 0, "name"), "not_a_name")],
            id="a number",
        ),
        pytest.param(
            {"quals": [{"author": 2, "quals": "managing editor", "regions": [1]}]},
            [(("quals", 0, "author"), "out_of_range")],
            id="quals for author 2 of 1",
        ),
        pytest.param(
            {"quals": [{"author": 1, "quals": "managing editor", "regions": [5]}]},
            [(("quals", 0, "regions"), "out_of_range")],
            id="quals citing region 5 of 4",
        ),
        pytest.param(
            {
                "quals": [
                    {"author": 1, "quals": "senior fellow", "regions": [2]},
                    {"author": 1, "quals": "fellow", "regions": [2]},
                ],
                "author_candidate": 2,
            },
            [(("quals", 1, "author"), "repeated_author")],
            id="one author twice",
        ),
        pytest.param(
            {"quals": [{"author": 1, "quals": " ".join(["fellow"] * 31), "regions": [2]}]},
            [(("quals", 0, "quals"), "too_long")],
            id="31 words",
        ),
        pytest.param(
            {
                "author_candidate": 2,
                "quals": [
                    {"author": 1, "quals": "senior fellow at the Brookings Institution", "regions": [2]}
                ],
            },
            NOT_SAID,
            id="an institution no region states",
        ),
        pytest.param(
            {"author_candidate": 2, "quals": [{"author": 1, "quals": "fellow since 2019", "regions": [2]}]},
            NOT_SAID,
            id="a number no region states",
        ),
        pytest.param(
            {"author_candidate": 2, "quals": [{"author": 1, "quals": "researcher", "regions": [2]}]},
            NOT_SAID,
            id="a role in lower case no region states",
        ),
        pytest.param(
            {"author_candidate": 2, "quals": [{"author": 1, "quals": "teaches hydrology", "regions": [2]}]},
            NOT_SAID,
            id="a role only a region not cited states",
        ),
        pytest.param(
            {"author_candidate": 2, "quals": [{"author": 1, "quals": "teaches hydrology", "regions": [3]}]},
            NOT_SAID,
            id="a role a region gives to someone else",
        ),
        pytest.param(
            {
                "author_candidate": 2,
                "quals": [{"author": 1, "quals": "author at the Tidewater Institute", "regions": [2]}],
            },
            [(("quals", 0, "quals"), "author_at_a_site")],
            id="author at a site",
        ),
    ],
)
def test_an_answer_that_breaks_a_rule_is_refused(
    fields: dict[str, Any], expected: list[tuple[tuple[str | int, ...], str]]
) -> None:
    assert kinds(**fields) == expected


def two_authors(*others: tuple[str, ...]) -> tuple[Citation, CiteOffer]:
    """A cite with two verified authors, stated last name first, and the candidates in `others`."""
    candidates = CitationCandidates(
        authors=(
            Harvested(("Quell, Mara", "Asher, Tobin"), META, "citation_author"),
            *(Harvested(names, BYLINE, ", ".join(names)) for names in others),
        ),
        author_credentials=(Harvested("Mara Quell, director", BYLINE, "Mara Quell, director"),),
    )
    cite = derived(candidates)
    return cite, cite_offer(cite, candidates, REGIONS)


@pytest.mark.parametrize(
    "chosen",
    [
        pytest.param(("Tobin Asher", "Mara Quell"), id="another order"),
        pytest.param(("M. Quell", "Tobin R. Asher"), id="another spelling"),
    ],
)
def test_the_same_people_leave_verified_authors_as_they_were(chosen: tuple[str, ...]) -> None:
    """v1-e09-t41: choosing them again would drop the verified mark and correct nothing."""
    cite, offer = two_authors(chosen)

    assert apply_choice(cite, answer(author_candidate=2), offer, prompt_version="1.0.0") == (cite, ())


def test_quals_written_for_a_reordered_list_stay_with_their_person() -> None:
    cite, offer = two_authors(("Tobin Asher", "Mara Quell"))
    quals = [{"author": 1, "quals": "teaches hydrology at Saltmarsh University", "regions": [3]}]

    after, fields = apply_choice(cite, answer(author_candidate=2, quals=quals), offer, prompt_version="1.0.0")

    assert after.authors == cite.authors
    assert after.author_credentials.value == "Tobin Asher, teaches hydrology at Saltmarsh University"
    assert fields == ("author_credentials",)


@pytest.mark.parametrize(
    "names",
    [
        pytest.param(("+ Quell, Mara", "+ Reed, Ines"), id="a name with a sign"),
        pytest.param(("Mara Quell", "More by this author"), id="link text"),
        pytest.param(("Mara Quell", "InesReed"), id="a new one-word handle"),
        pytest.param(("Mara Quell and Ines Reed",), id="two people in one name"),
    ],
)
def test_a_listed_candidate_that_is_not_names_is_refused(names: tuple[str, ...]) -> None:
    _, offer = two_authors(names)

    assert [(tuple(p.loc), p.type) for p in choice_problems(answer(author_candidate=2), offer)] == [
        (("author_candidate",), "not_a_name")
    ]


@pytest.mark.parametrize(
    "names",
    [
        pytest.param(("Ines Reed",), id="a wrong author corrected"),
        pytest.param(("Mara Quell", "Tobin Asher", "Ines Reed"), id="a missing author added"),
        pytest.param(("Mara Quell",), id="an author dropped"),
    ],
)
def test_other_people_are_still_taken_unverified(names: tuple[str, ...]) -> None:
    cite, offer = two_authors(names)

    assert choice_problems(answer(author_candidate=2), offer) == []
    after, fields = apply_choice(cite, answer(author_candidate=2), offer, prompt_version="1.0.0")
    assert (after.authors.value, after.authors.source, after.authors.verified) == (names, MODEL, False)
    assert fields == ("authors", "author_credentials")


def test_an_organization_takes_no_quals_and_neither_does_a_cite_with_no_author() -> None:
    organization = Harvested(("Tidewater Institute",), JSON_LD, "Tidewater Institute")
    candidates = CitationCandidates(organization_authors=(organization,))
    organizations = cite_offer(derived(candidates), candidates, REGIONS)
    nobody = cite_offer(derived(CitationCandidates()), CitationCandidates(), REGIONS)
    quals = answer(quals=[{"author": 1, "quals": "senior fellow", "regions": [2]}])

    for offer in (organizations, nobody):
        assert [(tuple(p.loc), p.type) for p in choice_problems(quals, offer)] == [
            (("quals",), "no_person_author")
        ]


def test_an_answer_naming_no_author_keeps_a_cite_with_none_so_takes_no_quals() -> None:
    cite = derived(CANDIDATES).evolve(authors=Citation().authors)
    offer = cite_offer(cite, CANDIDATES, REGIONS)
    quals = answer(quals=[{"author": 1, "quals": "senior fellow", "regions": [2]}])

    assert [(tuple(p.loc), p.type) for p in choice_problems(quals, offer)] == [
        (("quals",), "no_person_author")
    ]
    assert apply_choice(cite, answer(), offer, prompt_version="1.0.0") == (cite, ())


def test_quals_are_checked_against_the_authors_the_answer_chose() -> None:
    two = [{"region": 1, "name": "Mara Quell"}, {"region": 1, "name": "Tobin Asher"}]
    second = {"author": 2, "quals": "teaches hydrology", "regions": [3]}

    assert kinds(author_names=two, quals=[second]) == []
    assert kinds(author_candidate=2, quals=[second]) == [(("quals", 0, "author"), "out_of_range")]


def test_a_problem_never_quotes_the_answer() -> None:
    problems = choice_problems(
        answer(quals=[{"author": 1, "quals": "senior fellow at the Brookings Institution", "regions": [2]}]),
        OFFER,
    )

    assert problems
    assert all("Brookings" not in problem.msg for problem in problems)


# ------------------------------------------------------------------------------------------------
# Asking the model
# ------------------------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


def chooser(prompts: PromptRegistry, *answers: Any) -> tuple[CiteChooser, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)
    return CiteChooser(guard=StructuredOutputGuard(router, prompts)), router


def choose(choosing: CiteChooser, offer: CiteOffer = OFFER, cite: Citation = CITE) -> ChoiceOutcome:
    return asyncio.run(choosing.choose(cite, offer, url=URL))


GOOD: Final[dict[str, Any]] = {
    "author_candidate": 2,
    "date_candidate": 2,
    "quals": [{"author": 1, "quals": "senior fellow at the Tidewater Institute", "regions": [2]}],
}


def test_the_prompt_is_sent_the_candidates_and_the_numbered_regions(prompts: PromptRegistry) -> None:
    choosing, router = chooser(prompts, GOOD)

    choose(choosing)

    (call,) = router.calls
    assert (call.prompt.prompt_id, call.prompt.prompt_version, call.task_class) == (
        CITE_CHOOSE_PROMPT_ID,
        CITE_CHOOSE_PROMPT_VERSION,
        TaskClass.HIGH_VOLUME,
    )
    assert call.prompt.variables == {
        "url": URL,
        "authors": "1. Dana Editor (meta_tag)\n2. Mara Quell (byline)",
        "dates": "1. 2024-06-10 (meta_tag)\n2. 2024-06-03 (heuristic)\n3. 2024-06 (heuristic)",
        "regions": (
            "[1] byline: By Mara Quell and Tobin Asher\n"
            "[2] bio: Mara Quell is a senior fellow at the Tidewater Institute and directs its Harbor "
            "Program.\n"
            "[3] bio: Tobin Asher teaches hydrology at Saltmarsh University.\n"
            "[4] closing: Silt rose 12 percent in 2023."
        ),
        "max_quals_words": 30,
        "max_authors_with_quals": 3,
    }


def test_from_1_2_0_the_model_is_told_to_write_the_higher_of_two_titles(prompts: PromptRegistry) -> None:
    """v1-e09-t103. What is asked before it stays word for word: 1.2.0 adds one line."""
    said = ("Mara Quell is a professor.", "Mara Quell is the Reed Distinguished Professor of Hydrology.")
    offer = replace(OFFER, regions=tuple(CiteRegion(RegionKind.BIO, text) for text in said))
    router = ScriptedModelRouter([GOOD])
    choosing = CiteChooser(guard=StructuredOutputGuard(router, prompts), prompt_version="1.2.0")

    choose(choosing, offer)

    asked = router.calls[0].prompt
    sent = prompts.render(asked)
    before = prompts.render(asked.model_copy(update={"prompt_version": "1.1.0"}))
    assert all(text in sent.user for text in said)
    assert sent.user == before.user
    told = set((sent.system or "").splitlines()) - set((before.system or "").splitlines())
    assert set((before.system or "").splitlines()) < set((sent.system or "").splitlines())
    assert [line.split(",")[0] for line in told] == ["- When the regions give one author two titles"]
    assert "write the higher or the fuller one" in told.pop()


def test_an_offer_with_several_names_an_organization_and_nothing_listed(prompts: PromptRegistry) -> None:
    offer = CiteOffer(
        authors=(
            AuthorOffer(("Mara Quell", "Tobin Asher"), False, BYLINE, "Mara Quell, Tobin Asher"),
            AuthorOffer(("Tidewater Institute",), True, JSON_LD, "Tidewater Institute"),
        ),
        dates=(),
        regions=REGIONS[:1],
    )
    choosing, router = chooser(prompts, {})

    choose(choosing, offer)

    variables = router.calls[0].prompt.variables
    assert (
        variables["authors"]
        == "1. Mara Quell; Tobin Asher (byline)\n2. Tidewater Institute (organization; json_ld)"
    )
    assert variables["dates"] == "(none)"


def test_the_models_choice_is_applied(prompts: PromptRegistry) -> None:
    choosing, _ = chooser(prompts, GOOD)

    outcome = choose(choosing)

    assert outcome.fields == ("authors", "author_credentials", "published_at")
    assert outcome.citation.authors.value == ("Mara Quell",)
    assert outcome.citation.author_credentials.value == "senior fellow at the Tidewater Institute"
    assert outcome.citation.published_at.value == datetime(2024, 6, 3, tzinfo=UTC)
    assert (outcome.warning, outcome.code) == (None, None)
    assert outcome.model is not None
    assert (outcome.model.prompt_id, outcome.model.prompt_version) == (CITE_CHOOSE_PROMPT_ID, "1.1.0")


def test_a_repaired_answer_is_applied(prompts: PromptRegistry) -> None:
    choosing, router = chooser(prompts, {"author_candidate": 7}, GOOD)

    outcome = choose(choosing)

    assert [call.prompt.prompt_id for call in router.calls] == [CITE_CHOOSE_PROMPT_ID, "model.repair"]
    assert outcome.citation.authors.value == ("Mara Quell",)
    assert outcome.model is not None and outcome.model.repair_attempted is True


REFUSED: Final = (
    "the model's choice did not validate after one repair; the cite keeps its harvested values "
    "(INVALID_MODEL_OUTPUT)"
)


@pytest.mark.parametrize(
    "bad",
    [
        pytest.param({"author_candidate": 7}, id="out of range"),
        pytest.param({"author_names": [{"region": 1, "name": "Brookings Fellow"}]}, id="an invented name"),
        pytest.param({"title": "Harbor Dredging Costs"}, id="a field it may not answer"),
        pytest.param({"evidence": "An invented sentence standing in for quoted text."}, id="evidence"),
    ],
)
def test_an_answer_refused_twice_keeps_the_harvested_cite(
    prompts: PromptRegistry, bad: dict[str, Any]
) -> None:
    choosing, router = chooser(prompts, bad, bad)

    outcome = choose(choosing)

    assert len(router.calls) == 2
    assert outcome == ChoiceOutcome(citation=CITE, warning=REFUSED, code="INVALID_MODEL_OUTPUT")


def test_quals_still_unstated_after_the_repair_are_left_out_and_the_rest_is_used(
    prompts: PromptRegistry,
) -> None:
    invented = {"author": 1, "quals": "former Ambassador to Norway", "regions": [2]}
    stated = {"author": 2, "quals": "teaches hydrology", "regions": [3]}
    names = [{"region": 1, "name": "Mara Quell"}, {"region": 1, "name": "Tobin Asher"}]
    both = {"author_names": names, "date_candidate": 2, "quals": [invented, stated]}
    choosing, router = chooser(prompts, both, both)

    outcome = choose(choosing)

    assert [call.prompt.prompt_id for call in router.calls] == [CITE_CHOOSE_PROMPT_ID, "model.repair"]
    assert outcome.citation.authors.value == ("Mara Quell", "Tobin Asher")
    assert outcome.citation.author_credentials.value == "Tobin Asher, teaches hydrology"
    assert outcome.fields == ("authors", "author_credentials", "published_at")
    assert (outcome.warning, outcome.code) == (None, None)


@pytest.mark.parametrize(
    ("failure", "warning", "code"),
    [
        pytest.param(
            ProviderUnavailable("bedrock", "unreachable"),
            "the model could not be asked; the cite keeps its harvested values (PROVIDER_UNAVAILABLE)",
            "PROVIDER_UNAVAILABLE",
            id="unreachable",
        ),
        pytest.param(
            ConfigurationError("the routing file names no high_volume route"),
            "the model could not be asked; the cite keeps its harvested values (CONFIGURATION_ERROR)",
            "CONFIGURATION_ERROR",
            id="no route",
        ),
        pytest.param(
            BudgetExceededError(
                limit_name="per-run", limit_usd=0.01, spent_usd=0.0, ceiling_usd=0.02, model_id="haiku"
            ),
            "the budget guard refused the choice; the cite keeps its harvested values "
            "(BUDGET_EXCEEDED_ERROR)",
            "BUDGET_EXCEEDED_ERROR",
            id="over --max-cost",
        ),
        pytest.param(
            UnpricedModelError("model-without-a-price", "no price"),
            "the budget guard refused the choice; the cite keeps its harvested values (UNPRICED_MODEL_ERROR)",
            "UNPRICED_MODEL_ERROR",
            id="unpriced",
        ),
    ],
)
def test_a_choice_the_model_cannot_give_keeps_the_harvested_cite(
    prompts: PromptRegistry, failure: Exception, warning: str, code: str
) -> None:
    choosing, router = chooser(prompts, failure)

    outcome = choose(choosing)

    assert len(router.calls) == 1
    assert outcome == ChoiceOutcome(citation=CITE, warning=warning, code=code)


def test_a_chooser_of_a_prompt_nobody_registered_is_refused_when_it_is_built(
    prompts: PromptRegistry,
) -> None:
    """A broken build stops the program at its start: once it runs, no failure costs a cite."""
    guard = StructuredOutputGuard(ScriptedModelRouter([]), prompts)

    with pytest.raises(ConfigurationError, match=r"cite\.choose"):
        CiteChooser(guard=guard, prompt_version="9.9.9")


@pytest.mark.parametrize(
    ("promoted", "configured", "asked"),
    [(None, None, None), ("1.1.0", None, "1.1.0"), ("1.1.0", "1.0.0", "1.0.0"), (None, "1.0.0", "1.0.0")],
)
def test_the_version_asked_is_the_configured_one_else_the_promoted_one_else_none(
    promoted: str | None,
    configured: str | None,
    asked: str | None,
    prompts: PromptRegistry,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(cite_choice, "PROMOTED_CITE_CHOOSE_VERSION", promoted)

    chooser = cite_chooser(StructuredOutputGuard(ScriptedModelRouter([]), prompts), configured=configured)

    assert (None if chooser is None else chooser.prompt_version) == asked


def test_a_promoted_version_no_prompt_file_has_is_refused_naming_the_pin(
    prompts: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cite_choice, "PROMOTED_CITE_CHOOSE_VERSION", "9.9.9")

    with pytest.raises(ConfigurationError, match=r"config/promoted\.yaml.*cite\.choose@9\.9\.9"):
        cite_chooser(StructuredOutputGuard(ScriptedModelRouter([]), prompts))


FELLOW: Final = "senior fellow at the Tidewater Institute"


@pytest.mark.parametrize(
    ("own", "named", "region"),
    [
        pytest.param(
            ("Mara Quell", "Tobin Asher"),
            ("Mara Quell",),
            CiteRegion(RegionKind.BYLINE, f"Mara Quell, Tobin Asher, {FELLOW}"),
            id="a role beside a co-author the answer leaves out",
        ),
        pytest.param(
            ("Jane Quell", "John Quell"),
            ("J. Quell",),
            CiteRegion(RegionKind.BIO, f"J. Quell is a {FELLOW}.", about="J. Quell"),
            id="a name two of the authors could have",
        ),
        pytest.param(
            ("J. Quell",),
            ("Jane Quell", "John Quell"),
            CiteRegion(RegionKind.BIO, f"Jane Quell, John Quell's aunt, is a {FELLOW}.", about="Jane Quell"),
            id="two people one of the authors could be",
        ),
    ],
)
def test_credentials_that_may_be_somebody_elses_are_not_taken_alone(
    own: tuple[str, ...], named: tuple[str, ...], region: CiteRegion, prompts: PromptRegistry
) -> None:
    """v1-e42-t10. Each answer passes when its own choice of author is taken with it."""
    candidates = CitationCandidates(authors=(Harvested(own, META, ", ".join(own)),))
    cite = derived(candidates)
    answer = {
        "author_names": [{"region": 1, "name": name} for name in named],
        "quals": [{"author": 1, "quals": FELLOW, "regions": [1]}],
    }

    def asked(*, credentials_only: bool) -> Citation:
        choosing, _ = chooser(prompts, answer)
        offer = cite_offer(cite, candidates, (region,))
        outcome = asyncio.run(choosing.choose(cite, offer, url=URL, credentials_only=credentials_only))
        assert outcome.warning is None
        return outcome.citation

    assert cite.authors.verified
    assert asked(credentials_only=False).author_credentials.is_present
    assert asked(credentials_only=True) == cite


def test_a_chooser_with_no_model_keeps_the_cite_and_says_so() -> None:
    outcome = choose(CiteChooser(guard=None))

    assert outcome == ChoiceOutcome(
        citation=CITE, warning="cite.choose is not configured; the cite keeps its harvested values"
    )


def test_nothing_to_choose_asks_nothing(prompts: PromptRegistry) -> None:
    choosing, router = chooser(prompts)
    alone = CitationCandidates(authors=CANDIDATES.authors[:1], published_at=(TENTH,))
    cite = derived(alone)

    outcome = choose(choosing, cite_offer(cite, alone, ()), cite)

    assert router.calls == []
    assert outcome == ChoiceOutcome(citation=cite)
