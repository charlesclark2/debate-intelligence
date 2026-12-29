"""`scripts/web_cut_dev_journey.py` against the app in-process, in Chromium (`v1-e42-t05`).

The operator runs the journey on dev, signed in by hand. Here the same function drives the same pages,
served by this checkout's app, and the operator's part is played from the lines the script says: a `NOW`
line is answered by doing what it asks. The caps are dev's.

Every page and every refusal is the app's own. :class:`PlannedTub` ends each cut as the worker would, and
spoils a page only where a test plants a fault. The sentences below are the approved ones, written out, so
that a page and the script can't change one together.

The journey must pass on that tub, and fail where the tub would be wrong. Nothing it says may hold a
sentence, a link, a word of a card or of what was typed into a cite, a name or an id. What a good run says is
the list in the runbook, line for line.

Marked `slow`, as every browser suite is (working agreement 1): validate-dev's slow tier runs it.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import Browser, Request, sync_playwright

from debate_core.application.cut_jobs.record import CutCost, CutFailure
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.domain import Card, CitationField, VerificationStatus
from debate_core.testing.builders import build_card, build_citation
from debate_core.testing.docx_builder import build_docx, paragraph_xml, run_xml

from ..test_cut_job_routes import TOPICS, OpenCutting
from .test_tub_dev_journey import InProcess

REPOSITORY: Final = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPOSITORY / "scripts"))

import web_cut_dev_journey as journey  # noqa: E402

pytestmark = pytest.mark.slow

STUDENT: Final = "debater.one"
COACH: Final = "the.coach"
SENTENCE: Final = "Granite quarries close early in windy years"
LINK: Final = "https://quarry-news.example/granite"
TAG: Final = "Granite output doesn't recover & stays down"

TYPED_AUTHORS: Final = "Una Marsh; Ivo Reed"

JOINED: Final = (
    "This card joins two parts of the article that are far apart, with everything between them, so it can't "
    "be copied or downloaded. Cut it again and ask for one claim."
)
CANNOT_TELL: Final = (
    "This site can't tell whether this card joins two distant parts of the article, so it can't be copied or "
    "downloaded. Cut it again."
)
DOES_NOT_COUNT: Final = "This cut doesn't count as one of your cuts for the day."
UNFINISHED: Final = (
    "This card's cite is not finished, so it can't be copied or downloaded yet. Fill in the missing parts on "
    "its page."
)
LIMIT_WORDS: Final = "You've used today's cuts. You can cut again tomorrow."
OFF_WORDS: Final = "Your coach has turned off card cutting for now."

SHORT_WAITS: Final = journey.Waits(operator=10, job=10, switch=1, page=5, between_looks=0.1)


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        launched = playwright.chromium.launch(channel="chromium")
        yield launched
        launched.close()


@dataclass
class PlannedTub:
    """The app, with one planted fault, and the worker's part."""

    world: Any
    plan: list[str]
    """How each cut ends, in order: `card`, `gap`, `joined`, `untold`, `failed` or `failed free`."""
    fault: str = ""
    a_day: int = WEB_CUT_CAPS["dev"].account_day_cuts
    """How many cuts the account has in a day. A fault that shows only after the limit needs one."""
    removed: set[str] = field(default_factory=set)
    """The jobs the app took off the student's list."""
    started: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        caps = replace(WEB_CUT_CAPS["dev"], account_day_cuts=self.a_day)
        if self.fault == "the limit is on the page alone":
            caps = WEB_CUT_CAPS["prod"]
        self.cutting = OpenCutting(self.world, caps=caps)
        self.cutting.starter.start = self._work  # type: ignore[method-assign]

    def _work(self, job_id: str) -> None:
        self.started.append(job_id)
        if self.plan and self.plan[0] != "later":
            self.finish(job_id, self.plan.pop(0))

    def finish(self, job_id: str, ending: str) -> None:
        cutting = self.cutting
        if ending.startswith("failed"):
            cost = CutCost(0) if ending == "failed free" else CutCost(70_000)
            cutting.end(job_id, failure=CutFailure.ARTICLE_NOT_READABLE, cost=cost)
            return
        cutting.document = b"not a Word file" if self.fault == "the file is no Word file" else WORD_FILE
        if ending == "gap":
            cutting.document = UNFINISHED_FILE
            cutting.end(job_id, card=CARD_WITH_A_GAP, cost=CutCost(90_000), cite_gaps=GAPS)
            return
        joins = {"joined": True, "untold": None}.get(ending, False)
        cutting.end(job_id, card=CARD, cost=CutCost(90_000), joins_distant_parts=joins)
        if ending == "joined" and self.fault == "a joined card is counted":
            for key, tally in list(cutting.jobs.tallies.items()):
                if key[0] == cutting.jobs.jobs[job_id].owner:
                    cutting.jobs.tallies[key] = replace(tally, cuts=tally.cuts + 1)

    # The student's pages ---------------------------------------------------------------------

    def student_page(self, path: str, status: int, headers: dict[str, str], body: bytes) -> bytes:
        if path.endswith("/copy") and status == 200 and self.fault == "the copy is another card's":
            return json.dumps({"html": "<p>Another</p>", "text": "Another"}).encode()
        if path.endswith("/copy") and status == 200 and self.fault == "the copy has another cite":
            return body.replace(b"added by hand", b"found")
        if not headers.get("content-type", "").startswith("text/html"):
            return body
        said = body.decode()
        if path == "/cut":
            return self._form(said).encode()
        for old, new in STUDENTS_PAGE_FAULTS.get(self.fault, ()):
            said = said.replace(old, new)
        return said.encode()

    def _form(self, said: str) -> str:
        if self.fault == "the form has the coach's words":
            said = said.replace(
                "Your coach can see everything you cut here",
                "This site shows your own cuts only to you, for 7 days",
            )
        if self.fault == "the list calls an unfinished card ready":
            said = said.replace("Card ready, cite not finished", "Card ready")
        if self.fault == "the list doesn't say what was added":
            said = said.replace("Card ready, you added part of the cite", "Card ready")
        if self.fault == "a removed cut stays listed":
            for job_id in self.removed:
                said = said.replace("</main>", f'<a href="/cut/{job_id}">A cut</a></main>')
        closed = None
        if self.fault == "the limit is on the page alone" and self.started:
            closed = LIMIT_WORDS
        if self.fault == "the switch is on the page alone" and self.switched_off:
            closed = OFF_WORDS
        if self.fault == "removing gives a cut back" and self.removed:
            said = said.replace("</main>", "<form data-tub-cut-form></form></main>")
        if closed:
            said = re.sub(r"<form [^>]*data-tub-cut-form.*?</form>", "", said, flags=re.S)
            said = re.sub(r'<p class="notice">.*?</p>', "", said, flags=re.S)
            said = said.replace("<h2>Your recent cuts", f'<p class="notice">{closed}</p><h2>Your recent cuts')
        if self.fault == "the site does not say it is removed":
            said = said.replace("The cut is off your list.", "")
        return said

    switched_off: bool = False

    def switch_off(self) -> None:
        self.switched_off = True
        if self.fault != "the switch is on the page alone":
            self.cutting.jobs.turn(on=False, at=self.world.clock())

    # The coach's pages -----------------------------------------------------------------------

    def coachs_page(self, path: str, status: int, headers: dict[str, str], body: bytes) -> bytes:
        if not path.startswith(("/coach/cuts/", "/coach/debaters/")):
            return body
        said = body.decode()
        if self.fault == "the coach is not told of the removal" and path.startswith("/coach/cuts/"):
            said = said.replace("Removed from the student's list.", "")
        if self.fault == "the coach's list doesn't name the gap" and path.startswith("/coach/debaters/"):
            said = said.replace("Cite gap:", "")
        if self.fault == "the coach has another cite":
            said = said.replace("added by hand", "found")
        if self.fault == "the coach can copy":
            said = said.replace("</main>", "<button>Copy card</button></main>")
        return said.encode()


STUDENTS_PAGE_FAULTS: Final = {
    "a joined card keeps its buttons": [("</article>", "<button>Copy card</button></article>")],
    "a joined card says nothing of the day": [("This cut doesn&#39;t count", "This cut counts")],
    "the site asks in other words": [('data-tub-confirm="', 'data-tub-confirm="Really? ')],
    "the cite has no mark": [("[ADD DATE]", "2020")],
    "the finished cite has no note": [("; author added by hand, not confirmed", "")],
}
CARD: Final[Card] = build_card(verification_status=VerificationStatus.VERIFIED, tag=TAG)
WORD_FILE: Final = build_docx(paragraph_xml(run_xml(TAG)))
GAPS: Final = ("authors", "published_at")
CARD_WITH_A_GAP: Final[Card] = build_card(
    verification_status=VerificationStatus.UNVERIFIED,
    tag=TAG,
    citation=build_citation().evolve(**dict.fromkeys(GAPS, CitationField[Any]())),
)
UNFINISHED_FILE: Final = build_docx(
    paragraph_xml(run_xml(TAG))
    + paragraph_xml(run_xml("Short") + run_xml(" [[ADD AUTHOR]; [ADD DATE]]"))
    + paragraph_xml(run_xml("The card's text"))
)


class PlannedPilot(InProcess):
    """One signed-in window on :class:`PlannedTub`."""

    def __init__(self, tub: PlannedTub, browser: Browser, username: str, groups: tuple[str, ...]) -> None:
        self.tub = tub
        page = tub.coachs_page if username == COACH else tub.student_page
        super().__init__(tub.world, browser, page, username=username, groups=groups)

    def answer(self, request: Request) -> tuple[int, dict[str, str], bytes]:
        path, tub = urlsplit(request.url).path, self.tub
        self.cookie = request.all_headers().get("cookie", "")
        as_json, as_html = {"content-type": "application/json"}, {"content-type": "text/html; charset=utf-8"}
        if path.startswith("/coach/cuts/") and tub.removed and tub.fault == "the coach loses a removed cut":
            return 404, as_json, b'{"detail":"Not Found"}'
        job_id, _, rest = path.removeprefix("/cut/").partition("/")
        if job_id in tub.removed and tub.fault == "the student opens a removed cut":
            return 200, as_html, b"<!doctype html><title>One cut</title><main><h1>Your card</h1></main>"
        if tub.fault == f"{rest} is given out":
            return 200, as_json, b"{}"
        status, headers, body = super().answer(request)
        if rest == "delete" and status == 200:
            tub.removed.add(job_id)
        if rest == "" and b" download>" in body:
            body = self._with_the_file_in_its_link(f"{path}/card.docx", body)
        return status, headers, body

    def _with_the_file_in_its_link(self, file_path: str, page: bytes) -> bytes:
        """Chromium cancels a link's download when Playwright's routing answers it, so the link holds what
        the app answers at its address, under the name the app gives."""
        self.client.cookies.clear()
        answer = self.client.get(file_path, headers={"cookie": self.cookie})
        name = re.search(r'filename="([^"]+)"', answer.headers["content-disposition"])
        assert answer.status_code == 200 and name is not None
        file = WORD_FILE if self.tub.fault == "the file has another cite" else answer.content
        held = f"data:application/octet-stream;base64,{base64.b64encode(file).decode()}"
        return page.replace(
            f'href="{file_path}" download>'.encode(), f'href="{held}" download="{name[1]}">'.encode()
        )


@dataclass
class Operator:
    """Reads what the script says, and does what a `NOW` line asks."""

    tub: PlannedTub
    student: PlannedPilot
    coach: PlannedPilot
    says_none: bool = False
    """Whether the operator says that the article gives neither missing part, and types nothing."""
    said: list[str] = field(default_factory=list)

    def __call__(self, line: str) -> None:
        self.said.append(line)
        if line.startswith("NOW, in the student's window: finish the cite"):
            self._finish_the_cite()
        elif line.startswith("NOW, in the student's window: cut "):
            self._ask_for_a_cut(with_link="from ONE LINK" in line)
        elif line.startswith("NOW, in another terminal: turn cutting off"):
            self.tub.switch_off()

    def _ask_for_a_cut(self, *, with_link: bool) -> None:
        page = self.student.page
        page.get_by_label("Your sentence").fill(SENTENCE)
        if with_link:
            page.get_by_label("Link to an article").fill(LINK)
        page.get_by_label("Topic").select_option(TOPICS[0].topic_id)
        page.locator("main").get_by_role("button", name="Cut a card").click()
        if self.tub.plan and self.tub.plan[0] == "later":
            page.locator("[data-tub-cut-status]").wait_for()
            self.tub.plan.pop(0)
            self.tub.finish(self.tub.started[-1], self.tub.plan.pop(0))

    def _finish_the_cite(self) -> None:
        page = self.student.page
        if self.says_none:
            page.get_by_label("The article names no author").check()
        else:
            page.get_by_label("Author", exact=True).fill(TYPED_AUTHORS)
        page.get_by_label("The article gives no date").check()
        page.get_by_role("button", name="Save the cite").click()

    @property
    def steps(self) -> list[str]:
        return [line for line in self.said if line.startswith(("PASS", "FAIL", "NOT SEEN"))]


type Run = Callable[..., tuple[Operator, list[str]]]


@pytest.fixture
def run(auth_world: Any, browser: Browser, tmp_path: Path) -> Iterator[Run]:
    """Runs the journey on a tub whose cuts end as `plan` says. Gives the operator, and what was not seen."""
    windows: list[InProcess] = []

    def go(
        *plan: str,
        fault: str = "",
        a_day: int = WEB_CUT_CAPS["dev"].account_day_cuts,
        groups: tuple[str, ...] = ("student", "card-cutting"),
        says_none: bool = False,
    ) -> Any:
        tub = PlannedTub(auth_world, list(plan), fault, a_day)
        student = PlannedPilot(tub, browser, STUDENT, groups)
        coach = PlannedPilot(tub, browser, COACH, ("coach",))
        windows.extend((student, coach))
        operator = Operator(tub, student, coach, says_none)
        seen = journey.Seen(operator)
        for window in (student, coach):
            window.page.set_default_timeout(10_000)
            window.page.goto(window.origin + "/")

        def open_coach() -> journey.Window:
            return journey.Window(coach.page, coach.context)

        try:
            journey.run_journey(
                journey.Window(student.page, student.context),
                open_coach,
                student.origin + "/",
                tmp_path,
                seen,
                SHORT_WAITS,
            )
        except journey.JourneyFailed:
            assert operator.said[-1].startswith("FAIL ")
        return operator, seen.missing

    yield go
    for window in windows:
        window.close()


def the_runbooks_list() -> list[str]:
    """What step 6 of the runbook says a good run prints, between the sign-in and the last line."""
    runbook = (REPOSITORY / "docs/runbooks/evidence-search.md").read_text(encoding="utf-8")
    journeys = runbook.split("## The web-cutting journey on dev", 1)[1].split("\n### 7 ", 1)[0]
    (listed,) = [block for block in journeys.split("```") if block.startswith("text\nPASS")]
    lines = listed.splitlines()[1:]
    assert lines[-1] == "journey: every step passed"
    return lines[:-1]


def test_a_good_run_says_what_the_runbook_lists_and_no_word_of_a_cut(
    run: Run, auth_world: Any, tmp_path: Path
) -> None:
    operator, missing = run("later", "card", "gap", "card")

    said = [line for line in operator.said if not line.startswith("NOW")]
    assert said == the_runbooks_list()
    assert missing == []
    assert len(operator.tub.started) == 3, "the forms sent to be refused started nothing"
    assert list(tmp_path.iterdir()) == [], "the downloaded files are deleted"

    subjects = [account.subject for account in auth_world.login.accounts.values()]
    for secret in (
        SENTENCE,
        LINK,
        TAG,
        CARD.evidence_text[:20],
        "Marsh",
        "Reed",
        STUDENT,
        COACH,
        *operator.tub.started,
        *subjects,
    ):
        assert secret not in "\n".join(operator.said)


def test_a_joined_card_is_kept_from_the_student_and_gives_the_days_cut_back(run: Run) -> None:
    operator, missing = run("card", "joined", "card", "gap")

    joined = "PASS cut 2, from a link: "
    assert [line for line in operator.steps if line.startswith(joined)] == [
        f"{joined}{step}"
        for step in (
            "a joined card",
            "the worker says whether a card is joined",
            "a joined card has no button to save it",
            "a joined card says that it doesn't count",
            "the site refuses a joined card's copy",
            "the site refuses a joined card's file",
        )
    ]
    assert "PASS a joined card gives the day's cut back" in operator.steps
    asked = [line for line in operator.said if line.startswith("NOW, in the student's window: cut ")]
    assert ["from ONE LINK" in line for line in asked] == [False, True, True, True]
    assert "PASS cut 4, from a link: the coach's page has the finished cite" in operator.steps
    assert missing == []


def test_a_cite_whose_missing_parts_the_article_does_not_give_is_listed_as_ready(run: Run) -> None:
    operator, _ = run("gap", a_day=1, says_none=True)

    listed = "PASS cut 1, from a sentence: the student's list says how the cite was finished"
    assert listed in operator.steps
    assert "PASS cut 1, from a sentence: the coach's page has the finished cite" in operator.steps


def test_the_scripts_sentences_are_the_approved_ones() -> None:
    assert (journey.JOINED_WORDS, journey.CANNOT_TELL_WORDS) == (JOINED, CANNOT_TELL)
    assert (journey.DOES_NOT_COUNT_WORDS, journey.CITE_NOT_FINISHED) == (DOES_NOT_COUNT, UNFINISHED)


FAULTS: Final = [
    ("the copy is another card's", ["card"], "the copy holds the card"),
    ("the file is no Word file", ["card"], "download"),
    ("a joined card keeps its buttons", ["joined"], "cut 1, from a sentence: a joined card has no button"),
    ("a joined card says nothing of the day", ["joined"], "cut 1, from a sentence: a joined card says that"),
    ("copy is given out", ["joined"], "cut 1, from a sentence: the site refuses a joined card's copy"),
    ("card.docx is given out", ["joined"], "cut 1, from a sentence: the site refuses a joined card's file"),
    ("the worker is older than v1-e42-t22", ["untold"], "cut 1, from a sentence: the worker says whether"),
    ("the form has the coach's words", ["card"], "the form says that the coach sees the cuts"),
    ("the cite has no mark", ["gap"], "cut 1, from a sentence: its cite has a mark for each missing part"),
    ("copy is given out", ["gap"], "cut 1, from a sentence: the site refuses an unfinished card's copy"),
    ("card.docx is given out", ["gap"], "cut 1, from a sentence: the site refuses an unfinished card's file"),
    (
        "the list calls an unfinished card ready",
        ["gap"],
        "cut 1, from a sentence: the student's list says that the cite is not finished",
    ),
    (
        "the coach's list doesn't name the gap",
        ["gap"],
        "cut 1, from a sentence: the coach's list and page name the gap",
    ),
    (
        "the finished cite has no note",
        ["gap"],
        "cut 1, from a sentence: the cite says what was added by hand",
    ),
    ("the copy has another cite", ["gap"], "cut 1, from a sentence: the copy has the finished cite"),
    ("the file has another cite", ["gap"], "cut 1, from a sentence: the file has the finished cite"),
    (
        "the list doesn't say what was added",
        ["gap"],
        "cut 1, from a sentence: the student's list says how the cite was finished",
    ),
    ("the coach has another cite", ["gap"], "cut 1, from a sentence: the coach's page has the finished cite"),
    ("the limit is on the page alone", ["card"], "the site refuses a cut past the limit"),
    ("the coach can copy", ["card"], "the coach's page gives no copy and no file"),
    ("the site asks in other words", ["card"], "the site asks before it removes"),
    ("the site does not say it is removed", ["card"], "the site says that the cut is removed"),
    ("a removed cut stays listed", ["card"], "the cut is off the student's list"),
    ("the student opens a removed cut", ["card"], "the student can't open it again"),
    ("the coach loses a removed cut", ["card"], "the coach still sees the cut"),
    ("the coach is not told of the removal", ["card"], "the coach sees that it was removed"),
    ("removing gives a cut back", ["card"], "removing a cut gives none back"),
    ("the switch is on the page alone", ["card"], "the site refuses a cut while it is off"),
]


@pytest.mark.parametrize(
    ("fault", "plan", "failed_at"), FAULTS, ids=[f"{plan[0]}: {fault}" for fault, plan, _ in FAULTS]
)
def test_the_journey_stops_at_what_a_wrong_tub_does(
    run: Run, fault: str, plan: list[str], failed_at: str
) -> None:
    operator, _ = run(*plan, fault=fault, a_day=1)

    assert operator.said[-1].startswith(f"FAIL {failed_at}")


@pytest.mark.parametrize(
    ("groups", "failed_at"),
    [(("student",), "Cut a card opens: it answered 404"), (("coach",), "the first window is a student's")],
    ids=["not granted", "the coach"],
)
def test_the_journey_does_not_start_for_an_account_that_is_not_a_granted_student(
    run: Run, groups: tuple[str, ...], failed_at: str
) -> None:
    operator, _ = run(groups=groups)

    assert operator.said[-1].startswith(f"FAIL {failed_at}")
    assert operator.tub.started == []


def test_a_run_that_could_not_show_a_step_names_it_and_goes_on(run: Run) -> None:
    operator, missing = run(*["failed free"] * 5)

    assert missing == [
        "a card copied and downloaded",
        "the day's limit",
        "the coach sees a cut the student removed",
    ]
    assert operator.steps[-1] == "PASS the site refuses a cut while it is off"
    assert any(line.startswith("NOT SEEN a card with a gap in its cite: ") for line in operator.steps)


def test_a_joined_card_that_was_counted_is_not_said_to_be_given_back(run: Run) -> None:
    _, missing = run("card", "joined", "card", fault="a joined card is counted")

    assert missing == ["a joined card gives the day's cut back"]
