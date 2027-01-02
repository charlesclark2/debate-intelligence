"""Whether a page gives an author's role as past, and which year its bio is as of (v1-e09-t52).

Every name, place and sentence is invented.
"""

from __future__ import annotations

import pytest

from debate_core.retrieval.author_notes import HiddenJob, SourcePage
from debate_core.retrieval.credential_dates import (
    Said,
    names_a_former_job,
    names_only_past_roles,
    roles_as_the_page_dates_them,
    without_former_jobs,
    year_of_the_bio,
)

RESEARCHER = "researcher at the Harbor Institute"
WAS = "Mara Quell was a researcher at the Harbor Institute."
IS = "Mara Quell is a researcher at the Harbor Institute."


@pytest.mark.parametrize(
    ("credentials", "article", "linked", "written"),
    [
        pytest.param(RESEARCHER, Said(IS), None, RESEARCHER, id="present"),
        pytest.param(RESEARCHER, Said(WAS), None, f"former {RESEARCHER}", id="past"),
        pytest.param(f"former {RESEARCHER}", Said(WAS), None, f"former {RESEARCHER}", id="said once"),
        pytest.param(
            RESEARCHER,
            Said("Mara Quell has served as a researcher at the Harbor Institute since 2015."),
            None,
            RESEARCHER,
            id="has served since",
        ),
        pytest.param(
            "editor at Tide News",
            Said("Mara Quell is an editor at Tide News. Before that they were a researcher at Saltmarsh."),
            None,
            "editor at Tide News",
            id="another job is the past one",
        ),
        pytest.param(
            RESEARCHER,
            Said("Mara Quell. Researcher, Harbor Institute"),
            None,
            RESEARCHER,
            id="a title no sentence dates",
        ),
        pytest.param(RESEARCHER, Said(WAS), Said(IS), RESEARCHER, id="present on their own page"),
        pytest.param(RESEARCHER, Said(IS), Said(WAS), f"former {RESEARCHER}", id="past on their own page"),
        pytest.param(
            RESEARCHER,
            Said(WAS, "Mara Quell. Researcher, Harbor Institute"),
            None,
            f"former {RESEARCHER}",
            id="the bio shown says past, the hidden data gives a title",
        ),
        pytest.param(
            "researcher at Tide News",
            Said("Mara Quell covers the tides. They were a researcher at Saltmarsh College."),
            None,
            None,
            id="a past job elsewhere, put at the place the author works now",
        ),
        pytest.param(
            "researcher",
            Said("Mara Quell. Researcher\nMara Quell was a researcher at Saltmarsh College."),
            None,
            None,
            id="a title that names no place, and a past job at one",
        ),
        pytest.param(
            "head of tides at Tide News, researcher at the Harbor Institute",
            Said(f"Mara Quell is head of tides at Tide News. {WAS}"),
            None,
            "head of tides at Tide News, former researcher at the Harbor Institute",
            id="one role of two",
        ),
    ],
)
def test_a_role_the_page_gives_as_past_is_marked_former_and_one_nobody_can_tell_is_dropped(
    credentials: str, article: Said, linked: Said | None, written: str | None
) -> None:
    assert roles_as_the_page_dates_them(credentials, article, linked) == written


@pytest.mark.parametrize(
    ("credentials", "only_past"),
    [
        (f"former {RESEARCHER}", True),
        ("professor emerita of tides at Saltmarsh College", True),
        (RESEARCHER, False),
        (f"former {RESEARCHER}, now an editor at Tide News", False),
        ("Harbor Institute", False),
    ],
)
def test_only_a_credential_with_no_present_role_stays_true_in_any_year(
    credentials: str, only_past: bool
) -> None:
    assert names_only_past_roles(credentials, Said()) is only_past


BIO = "Mara Quell is a senior fellow at the Harbor Institute."


@pytest.mark.parametrize(
    ("blocks", "year"),
    [
        pytest.param((BIO,), None, id="nothing but the bio"),
        pytest.param((BIO, "Bio updated May 2021"), 2021, id="a date printed for the bio"),
        pytest.param(
            (f"{BIO} This bio was last updated in 2016.",), 2016, id="printed, and before the article"
        ),
        pytest.param(
            (f"{BIO} Their book Silt came out in 2020, and Low Water in 2022.",), 2022, id="the latest"
        ),
        pytest.param((f"{BIO} Their book Silt came out in 2015.",), None, id="a year before the article's"),
        pytest.param((f"{BIO} They hold a grant until 2031, won in 2020.",), 2020, id="after the fetch"),
        pytest.param((BIO, "Bio updated May 2031"), None, id="a date printed for the bio, after the fetch"),
        pytest.param((f"{BIO} Their book Low Water is forthcoming in 2022.",), None, id="a book to come"),
        pytest.param((BIO, "Page updated May 2021"), None, id="a date printed for the page"),
        pytest.param((BIO, "Silt rose in 2022, the port says."), None, id="a year in the article"),
    ],
)
def test_a_bio_is_as_of_the_date_it_prints_or_the_latest_year_it_names_after_the_article(
    blocks: tuple[str, ...], year: int | None
) -> None:
    found = year_of_the_bio(SourcePage(blocks), "Mara Quell", (BIO,), published=2018, fetched=2026)
    assert found == year


def test_a_former_job_is_told_from_the_same_persons_others_in_the_hidden_data() -> None:
    mara = "Mara Quell"
    jobs = (
        HiddenJob(mara, "Researcher", ("Harbor Institute",), ""),
        HiddenJob(mara, "Researcher", ("Port College",), ""),
        HiddenJob(mara, "Editor", ("Tide News",), ""),
    )
    page = SourcePage((WAS,), jobs=jobs)

    assert names_a_former_job("Researcher, Harbor Institute", page, mara, ())
    assert not names_a_former_job("Researcher, Port College", page, mara, ())
    assert not names_a_former_job("Editor, Tide News", page, mara, ())
    unplaced = SourcePage((WAS,), jobs=(HiddenJob(mara, "Researcher", (), ""), jobs[2]))
    assert names_a_former_job("Researcher", unplaced, mara, ())


@pytest.mark.parametrize(
    ("shown", "title", "description", "left"),
    [
        pytest.param(
            "was editor at Harbor News until 2015. She is editor again.",
            "Editor",
            "",
            "Editor; Harbor News",
            id="a job they hold again",
        ),
        pytest.param(
            "was deputy editor at Harbor News.", "Editor", "", "Editor; Harbor News", id="a lower job there"
        ),
        pytest.param(
            "was editor at Harbor News until 2015.",
            "",
            "Mara Quell is editor at Harbor News. She sails.",
            "Harbor News; She sails.",
            id="a sentence of the description",
        ),
    ],
)
def test_what_the_hidden_data_keeps_beside_a_past_job_in_the_bio(
    shown: str, title: str, description: str, left: str
) -> None:
    """Three rules of v1-e09-t101 that no test held (v1-e09-t102)."""
    job = HiddenJob("Mara Quell", title, ("Harbor News",), description)
    page = SourcePage((f"Mara Quell {shown}",), people=((job.name, job.said),), jobs=(job,))

    assert without_former_jobs(page, "Mara Quell", ()).people == (("Mara Quell", left),)
