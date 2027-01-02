"""The coach's pages of students' web cuts, from Coach down to one cut: who is let in, what they say, and
that each opening is recorded before the page is sent (`v1-e42-t23`, `v1-e42-t28`).

Every student, sentence and article is made up. Which cuts are read, and how, is
`packages/debate_core/tests/application/test_student_cuts.py`'s.
"""

from __future__ import annotations

import html
import logging
import re
from dataclasses import replace
from datetime import timedelta
from typing import Any, Final

import pytest
from fastapi.routing import APIRoute

from debate_api.access import Access, RouteAccess
from debate_core.application.cut_jobs.record import (
    MAX_SENTENCE_CHARACTERS,
    CutCost,
    CutFailure,
    failure_message,
)
from debate_core.application.cut_jobs.spending import CutCaps
from debate_core.application.cut_jobs.student_cuts import CUTS_ON_A_PAGE
from debate_core.application.ports.cut_jobs import CutCreation
from debate_core.domain import Card, VerificationStatus
from debate_core.testing.builders import build_card, build_source_snapshot
from debate_core.testing.contracts.cut_job_store import ROOMY_CAPS, a_cut_job

from .page_parts import card_parts
from .test_cut_job_routes import SENTENCE, OpenCutting, as_answered

LIST: Final = "/coach/cuts"
DEBATERS: Final = "/coach/debaters"
SPENDING: Final = "/coach/spending"
USAGE: Final = "/coach/usage"
REQUESTS: Final = "/coach/requests"
REVIEWS: Final = "/coach/reviews"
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


def cuts_of(cutting: OpenCutting, job_id: str) -> str:
    """The path of the page of whoever asked for the cut."""
    return f"{DEBATERS}/{cutting.jobs.jobs[job_id].owner}"


def rows(page: str) -> list[list[str]]:
    """The table's rows, its headings first, each cell as words."""
    return [
        [words(cell) for cell in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row)]
        for row in re.findall(r"<tr>(.*?)</tr>", page)
    ]


def remove(cutting: OpenCutting, job_id: str, username: str = "debater.one") -> None:
    session = cutting.student(username)
    answer = cutting.world.post(f"/cut/{job_id}/delete", {}, csrf_token=session.csrf_token)
    assert answer.status_code == 200


# ------------------------------------------------------------------------------------------------
# Who is let in
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/coach",
        LIST,
        f"{LIST}/<job>",
        f"{LIST}/<job>/",
        f"{LIST}/<job>/copy",
        f"{DEBATERS}/<own>",
        DEBATERS,
        SPENDING,
        USAGE,
        REQUESTS,
        REVIEWS,
    ],
)
def test_a_student_is_refused_on_every_path_of_the_coachs_part_even_for_their_own_cut(
    cutting: OpenCutting, path: str
) -> None:
    """Also on one no route claims, so a route added there without its access is closed to students."""
    job_id = cut_by(cutting, "debater.one")
    cutting.jobs.calls.clear()
    cutting.world.audit.records.clear()

    own = cutting.jobs.jobs[job_id].owner
    answer = cutting.world.browser.get(path.replace("<job>", job_id).replace("<own>", own))

    assert answer.status_code == 403
    assert "For the coach only" in answer.text and SENTENCE not in answer.text
    assert (cutting.jobs.calls, cutting.world.audit.records) == ([], [])


def test_no_path_of_the_coachs_part_can_be_given_to_anyone_else(cutting: OpenCutting) -> None:
    routes = RouteAccess()
    one, ones = f"{LIST}/{{job_id}}", f"{DEBATERS}/{{account}}"
    for path in ("/coach", LIST, one, ones, SPENDING, USAGE, REQUESTS, REVIEWS, "/coach/anything"):
        assert routes.access_of(path) is Access.COACH
        with pytest.raises(ValueError, match="cannot be"):
            routes.register(path, Access.SIGNED_IN)
    for path in ("/coaching", "/cards/coach"):
        assert routes.access_of(path) is Access.SIGNED_IN
        with pytest.raises(ValueError, match="cannot be"):
            routes.register(path, Access.COACH)

    served = [route for route in cutting.world.app.routes if isinstance(route, APIRoute)]
    methods = {route.path: route.methods for route in served if route.path.startswith("/coach")}
    kept = (f"{REQUESTS}/{{key}}/done", f"{REQUESTS}/{{key}}/delete", f"{REVIEWS}/{{key}}/delete")
    changes = (f"{one}/stop", f"{one}/give-back", *kept)
    pages = ("/coach", LIST, one, ones, SPENDING, USAGE, REQUESTS)
    assert methods == dict.fromkeys(pages, {"GET"}) | dict.fromkeys(changes, {"POST"})


def test_while_cutting_is_closed_the_coach_finds_no_page_of_cuts_and_no_link_to_one(auth_world: Any) -> None:
    auth_world.login.add_account("the.coach", "coach")
    auth_world.use_session(auth_world.session_for("the.coach"))

    unknown = as_answered(auth_world.browser.get("/no-such-page"))
    for path in (LIST, f"{LIST}/{'0' * 32}", f"{DEBATERS}/anyone", SPENDING):
        assert as_answered(auth_world.browser.get(path)) == unknown
    landing = auth_world.browser.get("/coach").text
    assert LIST not in landing and SPENDING not in landing and "<h2" not in landing


# ------------------------------------------------------------------------------------------------
# From Coach to the debaters, to one debater's cuts, to a cut
# ------------------------------------------------------------------------------------------------


def test_the_coach_goes_from_the_landing_page_to_a_debater_to_a_cut_and_back_up(cutting: OpenCutting) -> None:
    job_id = cut_by(cutting, "debater.one")
    theirs = cuts_of(cutting, job_id)
    down = {"/coach": LIST, LIST: theirs, theirs: f"{LIST}/{job_id}"}
    up = {
        LIST: ("/coach", "Back to Coach"),
        SPENDING: ("/coach", "Back to Coach"),
        theirs: (LIST, "Back to What debaters cut"),
        f"{LIST}/{job_id}": (theirs, "Back to this debater's cuts"),
    }

    for path, leads_to in down.items():
        assert f'href="{leads_to}"' in main_of(cutting, path)
        assert "debater.one" not in path + leads_to, "an address has the opaque id"
    for path, back in up.items():
        (link,) = re.findall(r'aria-label="Back"><a href="([^"]+)">([^<]+)</a></nav>', main_of(cutting, path))
        assert (link[0], html.unescape(link[1])) == back
        assert '<a href="/coach" aria-current="page">Coach</a>' in cutting.world.browser.get(path).text

    landing = main_of(cutting, "/coach")
    assert landing.count("<h2") == landing.count("<section") == 2, "no place for a section still to come"
    assert f'href="{SPENDING}"' in landing
    assert "What debaters cut See each debater's cuts from the last 90 days, and what they cost." in words(
        landing
    )
    assert words(landing).endswith(
        "Spending and cards What web cuts cost this month, what is left, and how many cards the team has cut."
    )


def test_the_debaters_are_listed_with_their_cuts_count_dollars_and_last_day(cutting: OpenCutting) -> None:
    """The words and the note are the coach's of 2026-12-29, exactly. The newest cuts are from 10 PM on
    December 12 in Chicago, which is December 13 in UTC."""
    old = cut_by(cutting, "debater.two")
    cutting.end(old, card=verified(), cost=CutCost(104_000))
    cutting.world.clock.advance(timedelta(days=40, hours=13))
    joined = cut_by(cutting, "debater.one")
    cutting.end(joined, card=verified(), cost=CutCost(91_000), joins_distant_parts=True)
    remove(cutting, joined)
    cutting.submitted(cutting.student("debater.one"), token="synthetic-token-0002")
    unnamed = a_cut_job("f" * 32, owner="subject-9", username=None, created_at=cutting.world.clock())
    assert cutting.jobs.create(unnamed, caps=ROOMY_CAPS) == CutCreation()
    cutting.submitted(cutting.coach(), sentence="A+cut+of+the+coach+alone")

    page = main_of(cutting, LIST)

    assert rows(page) == [
        [
            "Debater",
            "Cuts in the last 30 days",
            "Counted toward the daily limit",
            "Cost in the last 30 days",
            "Last cut",
        ],
        ["debater.one", "2", "1", "$0.85", "Dec 12"],
        ["debater.two", "0", "0", "$0.00", "Nov 2"],
        ["Username not recorded", "1", "1", "$0.75", "Dec 12"],
    ]
    above, below = page.split("<table", 1)[0], page.split("</table>", 1)[1]
    assert words(above).endswith(
        "Every debater with a cut from the last 90 days. A debater who has never cut a card isn't listed. "
        "The site records each time a coach opens this page, a debater's cuts or a single cut."
    )
    assert words(below) == (
        "Two kinds of cut don't count toward the daily limit, but their cost does: a card that joins two "
        "distant parts of an article, and a cut that its $0.75 limit stopped before a card was finished. "
        "A cut that failed before it cost anything doesn't count either. A cut that is still running, or "
        "whose cost isn't known, counts as $0.75. Cuts a debater removed from their own list are included."
    )
    assert "<h1>Username not recorded</h1>" in main_of(cutting, f"{DEBATERS}/subject-9")


def test_with_no_debaters_cut_kept_the_list_says_so(cutting: OpenCutting) -> None:
    cutting.submitted(cutting.coach())

    page = main_of(cutting, LIST)

    assert words(page).endswith("No debater has cut a card in the last 90 days.") and "<table" not in page


def test_one_debaters_page_has_their_cuts_newest_first_with_what_was_asked(cutting: OpenCutting) -> None:
    failed = cut_by(cutting, "debater.one", link="https%3A%2F%2Fexample.org%2Fa")
    cutting.end(failed, failure=CutFailure.NO_ARTICLE_FOUND)
    others = cut_by(cutting, "debater.two")
    cutting.world.clock.advance(timedelta(days=2))
    asked = {"sentence": HOSTILE.replace(" ", "+"), "token": "synthetic-token-0002"}
    joined = cut_by(cutting, "debater.one", **asked)
    cutting.end(joined, card=verified(), joins_distant_parts=True)
    remove(cutting, joined)

    page = main_of(cutting, cuts_of(cutting, failed))

    assert re.findall(rf'href="{LIST}/([0-9a-f]{{32}})"', page) == [joined, failed]
    said = words(page)
    assert "debater.one's cuts Every cut from the last 90 days, newest first." in said
    first, second = page.split("<li ")[1:]
    assert HOSTILE in words(first) and "<script" not in page
    assert "Card ready" in first and JOINED in words(first) and REMOVED in words(first)
    assert SENTENCE in second and "No card was cut" in second and "https://example.org/a" in second
    assert JOINED not in words(second) and REMOVED not in words(second)
    assert re.search(r"Asked for [A-Z][a-z]{2} \d+, \d+:\d\d [AP]M", words(second))
    assert others not in page and "debater.two" not in page


def test_a_debaters_page_links_to_older_cuts_and_an_address_of_no_day_or_debater_is_no_page(
    cutting: OpenCutting,
) -> None:
    asked = [f"{number:032x}" for number in range(39)]
    for number, job_id in enumerate(asked):
        at = cutting.world.clock() - timedelta(days=number // 13)
        job = a_cut_job(job_id, owner="subject-1", created_at=at)
        cutting.jobs.places.clear()
        assert cutting.jobs.create(job, caps=ROOMY_CAPS) == CutCreation()

    first = main_of(cutting, f"{DEBATERS}/subject-1")
    (older,) = re.findall(rf'<a href="({DEBATERS}/subject-1\?before=[0-9-]+)">Older cuts</a>', first)
    second = main_of(cutting, older)

    listed = re.findall(rf'href="{LIST}/([0-9a-f]{{32}})"', first + second)
    assert (len(listed), set(listed)) == (39, set(asked))
    assert "Older cuts" not in second
    coach = cutting.coach()
    nothing = as_answered(cutting.world.browser.get("/no-such-page"))
    for path in ("subject-1?before=yesterday", "subject-1?before=2020-01-01", "nobody", coach.subject):
        assert as_answered(cutting.world.browser.get(f"{DEBATERS}/{path}")) == nothing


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
    assert card_parts(page) == [
        "card-tag",
        "card-cite-line",
        "card-text",
        "The article it came from",
        "article-facts",
    ]
    body = page.split('<div class="card-text">', 1)[1].split("</div>", 1)[0]
    assert html.unescape(re.sub(r"<[^>]+>", "", body.replace("<br>", "\n"))) == card.evidence_text
    assert not re.search(r"data-tub-copy|download>|/copy|\.docx|/delete", page), "it gives nothing away"
    assert re.findall(r'<form[^>]* action="([^"]+)"', page) == [f"{LIST}/{job_id}/stop"]
    assert cutting.jobs.jobs == before


def test_a_cuts_coach_page_has_no_mark_where_nothing_calls_for_one(cutting: OpenCutting) -> None:
    """Also for a card whose record does not say whether it joins two parts."""
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, card=verified(), joins_distant_parts=None)

    for path in (cuts_of(cutting, job_id), f"{LIST}/{job_id}"):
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
# Stopping one student's cutting, and giving it back (`v1-e42-t24`)
# ------------------------------------------------------------------------------------------------

STOPPED: Final = (
    "Your coach has stopped card cutting for your account. You can still search. Talk to your coach."
)


def press(cutting: OpenCutting, job_id: str, button: str) -> Any:
    """What the coach is answered on pressing a button of the cut's page."""
    coach = cutting.coach()
    return cutting.world.post(f"{LIST}/{job_id}/{button}", {}, csrf_token=coach.csrf_token)


def test_a_coach_stops_a_student_who_is_signed_in_and_only_a_coach_gives_it_back(search_world: Any) -> None:
    """The student's session is the one from before the stop throughout, and is never renewed."""
    cutting = OpenCutting(search_world)
    session = cutting.student("debater.one")
    job_id = cutting.submitted(session)
    path = f"{LIST}/{job_id}"
    asks = "Stop this student's cutting? They can't start another cut until a coach gives it back."
    assert f'data-tub-confirm="{asks}"'.replace("'", "&#39;") in main_of(cutting, path)
    cutting.world.audit.records.clear()

    assert press(cutting, job_id, "stop").json() == {"location": path}

    said = words(main_of(cutting, path))
    assert "A coach stopped this student's cutting on November 2, 2026." in said
    assert "Give cutting back" in said and "Stop cutting" not in said
    cutting.world.use_session(session)
    cutting.jobs.calls.clear()
    form = cutting.world.browser.get("/cut").text
    assert cutting.jobs.calls.count("stopped_since") == 1, "one read more"
    assert "<form" not in form.split('<main id="main">', 1)[1]
    assert f"{STOPPED} Your cut that is running will finish." in words(form)
    cutting.end(job_id, card=verified())
    assert "running" not in words(cutting.world.browser.get("/cut").text.split("<h2>", 1)[0])
    refused = cutting.submit(session, token="synthetic-token-0002")
    assert (refused.status_code, refused.json()) == (409, {"message": STOPPED})
    assert cutting.starter.started == [job_id]
    assert cutting.world.browser.get(f"/cut/{job_id}/copy").status_code == 200, "the card is theirs"
    found = cutting.world.browser.get("/search?q=zephyr")
    assert found.status_code == 200 and 'href="/cards/' in found.text

    assert press(cutting, job_id, "give-back").json() == {"location": path}

    cutting.world.use_session(session)
    assert cutting.submit(session, token="synthetic-token-0003").status_code == 202
    coach, account = cutting.coach().subject, cutting.jobs.jobs[job_id].owner
    stops = [one for one in cutting.world.audit.records if "student-cutting" in one.action.value]
    assert [(one.action.value, one.actor_subject, one.account_subject) for one in stops] == [
        ("student-cutting-stopped", coach, account),
        ("student-cutting-given-back", coach, account),
    ]


@pytest.mark.parametrize("button", ["stop", "give-back"])
def test_a_student_can_stop_nobody_and_give_nothing_back(cutting: OpenCutting, button: str) -> None:
    job_id = cut_by(cutting, "debater.one")
    if button == "give-back":
        press(cutting, job_id, "stop")
    before = dict(cutting.jobs.stops)
    session = cutting.student("debater.one")
    cutting.jobs.calls.clear()
    cutting.world.audit.records.clear()

    answer = cutting.world.post(f"{LIST}/{job_id}/{button}", {}, csrf_token=session.csrf_token)

    assert answer.status_code == 403
    assert (cutting.jobs.stops, cutting.jobs.calls, cutting.world.audit.records) == (before, [], [])


@pytest.mark.parametrize("button", ["stop", "give-back"])
def test_a_coachs_own_account_cannot_be_stopped(cutting: OpenCutting, button: str) -> None:
    own = cutting.submitted(cutting.coach())
    cutting.world.audit.records.clear()

    for job_id in (own, "0" * 32, "not-an-id"):
        assert press(cutting, job_id, button).status_code == 404
    assert (cutting.jobs.stops, cutting.world.audit.records) == ({}, [])


@pytest.mark.parametrize(
    ("button", "broken", "stands", "says"),
    [
        ("stop", "table", False, "The stop could not be saved, so this student may still be able to cut."),
        ("stop", "audit", True, "This student's cutting is stopped, but the site's log could not record it."),
        (
            "give-back",
            "table",
            True,
            "Cutting could not be given back, so this student may still be stopped.",
        ),
        (
            "give-back",
            "audit",
            True,
            "Cutting could not be given back, so this student may still be stopped.",
        ),
    ],
)
def test_a_stop_is_made_before_it_is_recorded_and_ended_after(
    cutting: OpenCutting, button: str, broken: str, stands: bool, says: str
) -> None:
    job_id = cut_by(cutting, "debater.one")
    if button == "give-back":
        press(cutting, job_id, "stop")
    if broken == "audit":
        cutting.world.audit.failing = True
    else:
        cutting.jobs.failing = {"stop_cutting", "give_cutting_back"}

    answer = press(cutting, job_id, button)

    assert answer.status_code == 503 and answer.json()["message"].startswith(says)
    assert bool(cutting.jobs.stops) is stands


def test_while_a_stop_cannot_be_read_no_cut_starts_and_no_form_is_shown(cutting: OpenCutting) -> None:
    job_id = cut_by(cutting, "debater.one")
    session = cutting.student("debater.one")
    cutting.jobs.failing = {"stopped_since"}

    form = cutting.world.browser.get("/cut")

    assert form.status_code == 503 and "<form" not in form.text.split('<main id="main">', 1)[1]
    assert cutting.submit(session, token="synthetic-token-0002").status_code == 503
    assert cutting.starter.started == [job_id]
    assert "This student's cutting" not in words(main_of(cutting, f"{LIST}/{job_id}", 503))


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
    theirs = cuts_of(cutting, job_id)
    listed = theirs in main_of(cutting, LIST)

    expected = 404 if removed else students
    assert (own, on_their_list) == ([expected] * 3, expected == 200)
    for path in (theirs, f"{LIST}/{job_id}"):
        assert cutting.world.browser.get(path).status_code == coachs
    assert listed is (coachs == 200)


# ------------------------------------------------------------------------------------------------
# Recorded before it is sent
# ------------------------------------------------------------------------------------------------


def test_each_page_of_cuts_the_coach_opens_is_recorded_by_opaque_id_and_no_username_is_kept_anywhere(
    cutting: OpenCutting, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job_id = cut_by(cutting, "debater.one")
    coach = cutting.coach()
    cutting.world.audit.records.clear()

    caplog.clear()
    theirs = cuts_of(cutting, job_id)

    for path in ("/coach", LIST, theirs, f"{LIST}/{job_id}", f"{DEBATERS}/nobody", f"{LIST}/{'0' * 32}"):
        cutting.world.browser.get(path)

    records = cutting.world.audit.records
    assert [(one.action.value, one.actor_subject, one.account_subject, one.cut_job) for one in records] == [
        ("student-cuts-listed", coach.subject, None, None),
        ("one-students-cuts-listed", coach.subject, theirs.removeprefix(f"{DEBATERS}/"), None),
        ("student-cut-viewed", coach.subject, None, job_id),
    ]
    assert "debater.one" not in caplog.text + "".join(one.to_json() for one in records)


@pytest.mark.parametrize("broken", ["audit", "table"])
@pytest.mark.parametrize("which", ["debaters", "debater", "cut"])
def test_a_page_of_cuts_that_cannot_be_recorded_or_read_is_not_sent(
    cutting: OpenCutting, broken: str, which: str
) -> None:
    job_id = cut_by(cutting, "debater.one")
    cutting.end(job_id, card=verified())
    if broken == "audit":
        cutting.world.audit.failing = True
    else:
        cutting.jobs.failing = {"read"}

    paths = {"debaters": LIST, "debater": cuts_of(cutting, job_id), "cut": f"{LIST}/{job_id}"}
    page = main_of(cutting, paths[which], 503)

    assert "Debaters' cuts can't be opened right now. Try again in a minute." in words(page)
    for private in (SENTENCE, "debater.one", verified().tag, job_id):
        assert private not in page


# ------------------------------------------------------------------------------------------------
# The page budget
# ------------------------------------------------------------------------------------------------


def test_the_whole_teams_ninety_days_and_a_debaters_longest_page_keep_the_page_budget(
    cutting: OpenCutting,
) -> None:
    """ADR-0019 (b) 1: under 150 KB with the script and stylesheets. Fifteen debaters is twice the team."""
    no_caps = CutCaps(10**12, 10**12, 10**12, 10**12)
    sentence, link = "s" * MAX_SENTENCE_CHARACTERS, "https://example.org/" + "a" * 2_000
    for number in range(15 * 90):
        owner, back = number % 15, number // 15
        job = replace(
            a_cut_job(f"{number:032x}", owner=f"subject-{owner}", username=f"debater.{owner}", link=link),
            created_at=cutting.world.clock() - timedelta(days=back) + timedelta(seconds=1),
            sentence=sentence,
        )
        cutting.jobs.places.clear()
        assert cutting.jobs.create(job, caps=no_caps) == CutCreation()

    debaters, theirs = main_of(cutting, LIST), main_of(cutting, f"{DEBATERS}/subject-1")

    assert len(rows(debaters)) == 1 + 15 and theirs.count("<li ") == CUTS_ON_A_PAGE
    state = cutting.world.app.state.pilot
    served = sum(len(one.content) for one in (state.app_script, state.app_stylesheet, state.cut_stylesheet))
    assert len(rows(main_of(cutting, SPENDING))) == 1 + 15
    for path in (LIST, f"{DEBATERS}/subject-1", SPENDING):
        assert len(cutting.world.browser.get(path).content) + served < 150 * 1024
