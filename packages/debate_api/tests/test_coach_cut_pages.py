"""The coach's pages of every student's web cuts: who is let in, what they say, and that each opening is
recorded before the page is sent (`v1-e42-t23`).

Every student, sentence and article is made up. Which cuts are read, and how, is
`packages/debate_core/tests/application/test_student_cuts.py`'s.
"""

from __future__ import annotations

import html
import re
from datetime import timedelta
from typing import Any, Final

import pytest
from fastapi.routing import APIRoute

from debate_api.access import Access, RouteAccess
from debate_core.application.cut_jobs.record import CutFailure, failure_message
from debate_core.application.ports.cut_jobs import CutCreation
from debate_core.domain import Card, VerificationStatus
from debate_core.testing.builders import build_card, build_source_snapshot
from debate_core.testing.contracts.cut_job_store import ROOMY_CAPS, a_cut_job

from .test_cut_job_routes import SENTENCE, OpenCutting, as_answered

LIST: Final = "/coach/cuts"
JOINED: Final = "Joined card: the student can't copy or download it."
REMOVED: Final = "Removed from the student's list."
HOSTILE: Final = "<script>alert(1)</script> is a sentence"


@pytest.fixture
def cutting(auth_world: Any) -> OpenCutting:
    return OpenCutting(auth_world)


def verified(**changes: Any) -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED, **changes)


def main_of(cutting: OpenCutting, path: str, status: int = 200) -> str:
    """The page's own part, as markup. The coach is signed in again, as the clock may have moved."""
    cutting.coach()
    answer = cutting.world.browser.get(path)
    assert answer.status_code == status, answer.text
    return str(answer.text).split('<main id="main">', 1)[1].split("</main>", 1)[0]


def words(markup: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def cut_by(cutting: OpenCutting, username: str, **form: str) -> str:
    return cutting.submitted(cutting.student(username), **form)


def remove(cutting: OpenCutting, job_id: str, username: str = "debater.one") -> None:
    session = cutting.student(username)
    answer = cutting.world.post(f"/cut/{job_id}/delete", {}, csrf_token=session.csrf_token)
    assert answer.status_code == 200


# ------------------------------------------------------------------------------------------------
# Who is let in
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/coach", LIST, f"{LIST}/<job>", f"{LIST}/<job>/", f"{LIST}/<job>/copy"])
def test_a_student_is_refused_on_every_path_of_the_coachs_part_even_for_their_own_cut(
    cutting: OpenCutting, path: str
) -> None:
    """Also on one no route claims, so a route added there without its access is closed to students."""
    job_id = cut_by(cutting, "debater.one")
    cutting.jobs.calls.clear()
    cutting.world.audit.records.clear()

    answer = cutting.world.browser.get(path.replace("<job>", job_id))

    assert answer.status_code == 403
    assert "For the coach only" in answer.text and SENTENCE not in answer.text
    assert (cutting.jobs.calls, cutting.world.audit.records) == ([], [])


def test_no_path_of_the_coachs_part_can_be_given_to_anyone_else(cutting: OpenCutting) -> None:
    routes = RouteAccess()
    for path in ("/coach", LIST, f"{LIST}/{{job_id}}", "/coach/anything"):
        assert routes.access_of(path) is Access.COACH
        with pytest.raises(ValueError, match="cannot be"):
            routes.register(path, Access.SIGNED_IN)
    for path in ("/coaching", "/cards/coach"):
        assert routes.access_of(path) is Access.SIGNED_IN
        with pytest.raises(ValueError, match="cannot be"):
            routes.register(path, Access.COACH)

    served = [route for route in cutting.world.app.routes if isinstance(route, APIRoute)]
    methods = {route.path: route.methods for route in served if route.path.startswith("/coach")}
    assert methods == {"/coach": {"GET"}, LIST: {"GET"}, f"{LIST}/{{job_id}}": {"GET"}}, "read only"


def test_while_cutting_is_closed_the_coach_finds_no_page_of_cuts_and_no_link_to_one(auth_world: Any) -> None:
    auth_world.login.add_account("the.coach", "coach")
    auth_world.use_session(auth_world.session_for("the.coach"))

    unknown = as_answered(auth_world.browser.get("/no-such-page"))
    for path in (LIST, f"{LIST}/{'0' * 32}"):
        assert as_answered(auth_world.browser.get(path)) == unknown
    assert LIST not in auth_world.browser.get("/coach").text


# ------------------------------------------------------------------------------------------------
# The list
# ------------------------------------------------------------------------------------------------


def test_the_coachs_list_names_each_students_cuts_newest_first_with_what_was_asked(
    cutting: OpenCutting,
) -> None:
    failed = cut_by(cutting, "debater.one", link="https%3A%2F%2Fexample.org%2Fa")
    cutting.end(failed, failure=CutFailure.NO_ARTICLE_FOUND)
    cutting.world.clock.advance(timedelta(days=2))
    joined = cut_by(cutting, "debater.two", sentence=HOSTILE.replace(" ", "+"))
    cutting.end(joined, card=verified(), joins_distant_parts=True)
    cutting.submitted(cutting.coach(), sentence="A+cut+of+the+coach+alone")

    assert f'href="{LIST}">What debaters cut</a>' in main_of(cutting, "/coach")
    page = main_of(cutting, LIST)

    assert re.findall(rf'href="{LIST}/([0-9a-f]{{32}})"', page) == [joined, failed]
    said = words(page)
    assert "What debaters cut" in said
    assert (
        "Every debater's cuts from the last 90 days, newest first. The site records each time a coach opens "
        "this list or a cut."
    ) in said
    first, second = page.split("<li ")[1:]
    assert HOSTILE in words(first) and "<script" not in page
    assert "debater.two" in first and "Card ready" in first and JOINED in words(first)
    assert SENTENCE in second and "debater.one" in second and "No card was cut" in second
    assert "https://example.org/a" in second and JOINED not in words(second)
    assert re.search(r"Asked for [A-Z][a-z]{2} \d+, \d+:\d\d [AP]M", words(second))
    assert "coach alone" not in said and REMOVED not in said


def test_the_coachs_list_links_to_older_cuts_and_an_address_of_no_day_is_no_page(
    cutting: OpenCutting,
) -> None:
    asked = [f"{number:032x}" for number in range(39)]
    for number, job_id in enumerate(asked):
        at = cutting.world.clock() - timedelta(days=number // 13)
        job = a_cut_job(job_id, owner=f"subject-{number}", created_at=at)
        assert cutting.jobs.create(job, caps=ROOMY_CAPS) == CutCreation()

    first = main_of(cutting, LIST)
    (older,) = re.findall(rf'<a href="({LIST}\?before=[0-9-]+)">Older cuts</a>', first)
    second = main_of(cutting, older)

    listed = re.findall(rf'href="{LIST}/([0-9a-f]{{32}})"', first + second)
    assert (len(listed), set(listed)) == (39, set(asked))
    assert "Older cuts" not in second
    cutting.coach()
    assert as_answered(cutting.world.browser.get(f"{LIST}?before=yesterday")) == as_answered(
        cutting.world.browser.get("/no-such-page")
    )


# ------------------------------------------------------------------------------------------------
# One cut
# ------------------------------------------------------------------------------------------------


def test_a_cuts_coach_page_shows_who_asked_for_what_the_article_and_the_card_and_changes_nothing(
    cutting: OpenCutting,
) -> None:
    card = verified()
    job_id = cut_by(cutting, "debater.one", link="https%3A%2F%2Fexample.org%2Fa")
    cutting.end(job_id, card=card, joins_distant_parts=True)
    remove(cutting, job_id)
    before = dict(cutting.jobs.jobs)

    page = main_of(cutting, f"{LIST}/{job_id}")

    said = words(page)
    for shown in ("debater.one", SENTENCE, "https://example.org/a", card.tag, JOINED, REMOVED):
        assert shown in said
    assert card.citation.title.value is not None and card.citation.title.value in said
    assert build_source_snapshot().canonical_url in said
    body = page.split('<div class="card-text">', 1)[1].split("</div>", 1)[0]
    assert html.unescape(re.sub(r"<[^>]+>", "", body.replace("<br>", "\n"))) == card.evidence_text
    assert not re.search(r"<form|<button|data-tub|download>|/copy|\.docx|/delete", page), "it is read only"
    assert cutting.jobs.jobs == before


def test_a_cuts_coach_page_has_no_mark_where_nothing_calls_for_one(cutting: OpenCutting) -> None:
    """Also for a card whose record does not say whether it joins two parts."""
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, card=verified(), joins_distant_parts=None)

    for path in (LIST, f"{LIST}/{job_id}"):
        said = words(main_of(cutting, path))
        assert JOINED not in said and REMOVED not in said


def test_a_cuts_coach_page_says_why_there_was_no_card(cutting: OpenCutting) -> None:
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, failure=CutFailure.MODEL_DECLINED)

    page = main_of(cutting, f"{LIST}/{job_id}")

    assert failure_message(CutFailure.MODEL_DECLINED) in words(page)
    assert "card-text" not in page


def test_the_coachs_own_cut_and_an_id_nobody_has_are_no_page_of_a_students_cut(cutting: OpenCutting) -> None:
    own = cutting.submitted(cutting.coach())

    nothing = as_answered(cutting.world.browser.get("/no-such-page"))
    for job_id in (own, "0" * 32, "not-an-id"):
        assert as_answered(cutting.world.browser.get(f"{LIST}/{job_id}")) == nothing


# ------------------------------------------------------------------------------------------------
# One record, two readers
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("removed", [False, True], ids=["kept", "removed"])
@pytest.mark.parametrize(
    ("after", "students", "coachs"),
    [
        (timedelta(days=7) - timedelta(seconds=1), 200, 200),
        (timedelta(days=7), 404, 200),
        (timedelta(days=8), 404, 200),
        (timedelta(days=90) - timedelta(seconds=1), 404, 200),
        (timedelta(days=90), 404, 404),
        (timedelta(days=91), 404, 404),
    ],
    ids=["day-7", "seven-days-on", "day-8", "day-90", "ninety-days-on", "day-91"],
)
def test_one_cut_answers_its_student_for_seven_days_and_the_coach_for_ninety(
    cutting: OpenCutting, removed: bool, after: timedelta, students: int, coachs: int
) -> None:
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, card=verified())
    if removed:
        remove(cutting, job_id)
    cutting.world.clock.advance(after)

    cutting.student("debater.one")
    own = [cutting.world.browser.get(f"/cut/{job_id}{more}").status_code for more in ("", "/status", "/copy")]
    on_their_list = job_id in cutting.world.browser.get("/cut").text
    listed = job_id in main_of(cutting, LIST)

    expected = 404 if removed else students
    assert (own, on_their_list) == ([expected] * 3, expected == 200)
    assert cutting.world.browser.get(f"{LIST}/{job_id}").status_code == coachs
    assert listed is (coachs == 200)


# ------------------------------------------------------------------------------------------------
# Recorded before it is sent
# ------------------------------------------------------------------------------------------------


def test_each_page_of_cuts_the_coach_opens_is_recorded_with_the_coach_and_the_job(
    cutting: OpenCutting,
) -> None:
    job_id = cut_by(cutting, "debater.one")
    coach = cutting.coach()
    cutting.world.audit.records.clear()

    for path in ("/coach", LIST, f"{LIST}/{job_id}", f"{LIST}/{'0' * 32}"):
        cutting.world.browser.get(path)

    records = [(one.action.value, one.actor_subject, one.cut_job) for one in cutting.world.audit.records]
    assert records == [
        ("student-cuts-listed", coach.subject, None),
        ("student-cut-viewed", coach.subject, job_id),
    ]


@pytest.mark.parametrize("broken", ["audit", "table"])
@pytest.mark.parametrize("which", ["list", "cut"])
def test_a_page_of_cuts_that_cannot_be_recorded_or_read_is_not_sent(
    cutting: OpenCutting, broken: str, which: str
) -> None:
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, card=verified())
    if broken == "audit":
        cutting.world.audit.failing = True
    else:
        cutting.jobs.failing = {"read"}

    page = main_of(cutting, LIST if which == "list" else f"{LIST}/{job_id}", 503)

    assert "Debaters' cuts can't be opened right now. Try again in a minute." in words(page)
    for private in (SENTENCE, "debater.one", verified().tag, job_id):
        assert private not in page
