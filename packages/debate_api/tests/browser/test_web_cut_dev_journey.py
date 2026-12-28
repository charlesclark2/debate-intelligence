"""`scripts/web_cut_dev_journey.py` against the app in-process, in Chromium (`v1-e42-t05`).

The operator runs the journey on dev, signed in by hand. Here the same function drives the same pages,
served by this checkout's app, and the operator's part is played from the lines the script says: a `NOW`
line is answered by doing what it asks. The caps are dev's.

**What `v1-e42-t22` and `v1-e42-t23` add is not in this checkout.** :class:`PlannedTub` plays it, written from
their specs alone: a joined card a student can't save, a cut the student takes off their list, and the
coach's page of it. When each merges, its part of the stand-in goes, and these tests run on the real pages.

The journey must pass on that tub, and fail where the tub would be wrong. Nothing it says may hold a
sentence, a link, a word of a card, a name or an id.

Marked `slow`, as every browser suite is (working agreement 1): validate-dev's slow tier runs it.
"""

from __future__ import annotations

import base64
import html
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
from debate_core.domain import Card, VerificationStatus
from debate_core.testing.builders import build_card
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

JOINED: Final = (
    "This card joins two parts of the article that are far apart, with everything between them, so it can't "
    "be copied or downloaded. Cut it again and ask for one claim."
)
CANNOT_TELL: Final = (
    "This site can't tell whether this card joins two distant parts of the article, so it can't be copied or "
    "downloaded. Cut it again."
)
DOES_NOT_COUNT: Final = "This cut doesn't count as one of your cuts for the day."
LIMIT_WORDS: Final = "You've used today's cuts. You can cut again tomorrow."
OFF_WORDS: Final = "Your coach has turned off card cutting for now."

JOB_PATH: Final = re.compile(r"/cut/([0-9a-f]{32})")
SHORT_WAITS: Final = journey.Waits(operator=10, job=10, switch=1, page=5, between_looks=0.1)


@pytest.fixture(scope="module")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        launched = playwright.chromium.launch(channel="chromium")
        yield launched
        launched.close()


@dataclass
class PlannedTub:
    """The app, with `v1-e42-t22` and `v1-e42-t23` played on top, one planted fault, and the worker's part."""

    world: Any
    plan: list[str]
    """How each cut ends, in order: `card`, `joined`, `untold`, `failed` or `failed free`."""
    fault: str = ""
    a_day: int = WEB_CUT_CAPS["dev"].account_day_cuts
    """How many cuts the account has in a day. A fault that shows only after the limit needs one."""
    joined: dict[str, str] = field(default_factory=dict)
    """The jobs a student can't save, with what their page says."""
    removed: set[str] = field(default_factory=set)
    started: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        caps = replace(WEB_CUT_CAPS["dev"], account_day_cuts=self.a_day)
        if self.fault == "the limit is on the page alone":
            caps = WEB_CUT_CAPS["prod"]
        document = b"not a Word file" if self.fault == "the file is no Word file" else WORD_FILE
        self.cutting = OpenCutting(self.world, caps=caps, document=document)
        self.cutting.starter.start = self._work  # type: ignore[method-assign]

    def _work(self, job_id: str) -> None:
        self.started.append(job_id)
        if self.plan and self.plan[0] != "later":
            self.finish(job_id, self.plan.pop(0))

    def finish(self, job_id: str, ending: str) -> None:
        if ending.startswith("failed"):
            cost = CutCost(0) if ending == "failed free" else CutCost(70_000)
            self.cutting.end(job_id, failure=CutFailure.ARTICLE_NOT_READABLE, cost=cost)
            return
        self.cutting.end(job_id, card=CARD, cost=CutCost(90_000))
        if ending == "joined":
            self.joined[job_id] = f"{JOINED}</p><p>{DOES_NOT_COUNT}"
            if self.fault != "a joined card is counted":
                self._give_back(job_id)
        elif ending == "untold":
            self.joined[job_id] = CANNOT_TELL

    def _give_back(self, job_id: str) -> None:
        jobs = self.cutting.jobs
        for key, tally in list(jobs.tallies.items()):
            if key[0] == jobs.jobs[job_id].owner:
                jobs.tallies[key] = replace(tally, cuts=tally.cuts - 1)

    # The student's pages ---------------------------------------------------------------------

    def student_page(self, path: str, status: int, headers: dict[str, str], body: bytes) -> bytes:
        said = body.decode() if headers.get("content-type", "").startswith("text/html") else ""
        if path == "/cut" and said:
            return self._form(said).encode()
        found = JOB_PATH.fullmatch(path)
        if found is None or 'class="card"' not in said:
            if path.endswith("/copy") and self.fault == "the copy is another card's":
                return json.dumps({"html": "<p>Another</p>", "text": "Another"}).encode()
            return body
        job_id = found[1]
        if job_id in self.joined and self.fault != "a joined card keeps its buttons":
            words = self.joined[job_id]
            if self.fault == "a joined card says nothing of the day":
                words = JOINED
            said = re.sub(
                r'<div class="card-actions">.*?(?=<div class="card-text">)',
                f"<p>{words}</p>",
                said,
                flags=re.S,
            )
        elif job_id in self.joined:
            said = said.replace('<div class="card-actions">', f'<p>{JOINED} </p><div class="card-actions">')
            said = said.replace("</article>", f"<p>{DOES_NOT_COUNT}</p></article>")
        question = html.escape("Remove this cut from your list? You can't bring it back.")
        if self.fault == "the site asks in other words":
            question = "Sure?"
        return re.sub(
            r"<h2>Delete this cut</h2>.*?</form>",
            f'<form method="post" action="{path}/remove" data-tub-confirm="{question}">'
            '<button type="submit">Remove from my list</button><p data-tub-message role="status"></p></form>',
            said,
            flags=re.S,
        ).encode()

    def _form(self, said: str) -> str:
        if self.fault != "a removed cut stays listed":
            for job_id in self.removed:
                said = re.sub(
                    rf'<li class="result">\s*<p><a href="/cut/{job_id}">.*?</li>', "", said, flags=re.S
                )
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
        if self.removed and self.fault != "the site does not say it is removed":
            said = said.replace("</main>", "<p>The cut is off your list.</p></main>")
        return said

    switched_off: bool = False

    def switch_off(self) -> None:
        self.switched_off = True
        if self.fault != "the switch is on the page alone":
            self.cutting.jobs.turn(on=False, at=self.world.clock())

    # The coach's page ------------------------------------------------------------------------

    def coachs_page(self, job_id: str) -> str:
        job = self.cutting.jobs.jobs[job_id]
        if job_id in self.removed and self.fault == "the coach loses a removed cut":
            return "<main><h1>Not found</h1></main>"
        mark = job_id in self.removed and self.fault != "the coach is not told of the removal"
        saved = "<button>Copy card</button>" if self.fault == "the coach can copy" else ""
        return (
            f"<!doctype html><title>One cut</title><main><h1>{html.escape(TAG)}</h1>"
            f"<p>{html.escape(job.sentence)}</p>{saved}<div>{html.escape(CARD.evidence_text)}</div>"
            + ("<p>Removed from the student's list.</p>" if mark else "")
            + "</main>"
        )


CARD: Final[Card] = build_card(verification_status=VerificationStatus.VERIFIED, tag=TAG)
WORD_FILE: Final = build_docx(paragraph_xml(run_xml(TAG)))


class PlannedPilot(InProcess):
    """One signed-in window on :class:`PlannedTub`."""

    def __init__(self, tub: PlannedTub, browser: Browser, username: str, groups: tuple[str, ...]) -> None:
        self.tub = tub
        super().__init__(tub.world, browser, tub.student_page, username=username, groups=groups)

    def answer(self, request: Request) -> tuple[int, dict[str, str], bytes]:
        path, tub = urlsplit(request.url).path, self.tub
        self.cookie = request.all_headers().get("cookie", "")
        as_json, as_html = {"content-type": "application/json"}, {"content-type": "text/html; charset=utf-8"}
        if path.startswith("/coach/cuts/"):
            return 200, as_html, tub.coachs_page(path.removeprefix("/coach/cuts/")).encode()
        job_id, _, rest = path.removeprefix("/cut/").partition("/")
        if job_id in tub.removed and tub.fault != "the student opens a removed cut":
            return 404, as_json, b'{"detail":"Not Found"}'
        if rest == "remove":
            tub.removed.add(job_id)
            return 200, as_json, b'{"location":"/cut?done=removed"}'
        if job_id in tub.joined and rest in {"copy", "card.docx"} and tub.fault != f"a joined card's {rest}":
            return 404, as_json, json.dumps({"message": JOINED}).encode()
        status, headers, body = super().answer(request)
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
        held = f"data:application/octet-stream;base64,{base64.b64encode(answer.content).decode()}"
        return page.replace(
            f'href="{file_path}" download>'.encode(), f'href="{held}" download="{name[1]}">'.encode()
        )


@dataclass
class Operator:
    """Reads what the script says, and does what a `NOW` line asks."""

    tub: PlannedTub
    student: PlannedPilot
    coach: PlannedPilot
    said: list[str] = field(default_factory=list)

    def __call__(self, line: str) -> None:
        self.said.append(line)
        if line.startswith("NOW, in the student's window"):
            self._ask_for_a_cut(with_link="from ONE LINK" in line)
        elif line.startswith("NOW, in the coach's window"):
            number = re.search(r"cut (\d) of this run", line)
            assert number is not None
            self.coach.page.goto(f"{self.coach.origin}/coach/cuts/{self.tub.started[int(number[1]) - 1]}")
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
    ) -> Any:
        tub = PlannedTub(auth_world, list(plan), fault, a_day)
        student = PlannedPilot(tub, browser, STUDENT, groups)
        coach = PlannedPilot(tub, browser, COACH, ("coach",))
        windows.extend((student, coach))
        operator = Operator(tub, student, coach)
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


def test_the_journey_passes_every_step_and_says_no_word_of_a_cut(
    run: Run, auth_world: Any, tmp_path: Path
) -> None:
    operator, missing = run("later", "card", "joined", "card", "card")

    assert operator.steps == [
        "PASS the first window is a student's",
        "PASS the form is open",
        "PASS cut 1 started",
        "PASS cut 1 is over",
        "PASS cut 1, from a sentence: a card",
        "PASS cut 1, from a sentence: it can be saved",
        "PASS Copy card",
        "PASS the copy holds the card",
        "PASS download",
        "PASS cut 2 started",
        "PASS cut 2 is over",
        "PASS cut 2, from a link: a joined card",
        "PASS cut 2, from a link: the worker says whether a card is joined",
        "PASS cut 2, from a link: a joined card has no button to save it",
        "PASS cut 2, from a link: a joined card says that it doesn't count",
        "PASS cut 2, from a link: the site refuses a joined card's copy",
        "PASS cut 2, from a link: the site refuses a joined card's file",
        "PASS cut 3 started",
        "PASS cut 3 is over",
        "PASS cut 3, from a sentence: a card",
        "PASS cut 3, from a sentence: it can be saved",
        "PASS cut 4 started",
        "PASS cut 4 is over",
        "PASS cut 4, from a sentence: a card",
        "PASS cut 4, from a sentence: it can be saved",
        "PASS the day's limit closes the form",
        "PASS the site refuses a cut past the limit",
        "PASS a joined card gives the day's cut back",
        "PASS the second window is the coach's",
        "PASS the coach opens the student's cut",
        "PASS the coach's page gives no copy and no file",
        "PASS the cut is still on the student's list",
        "PASS the student can remove the cut",
        "PASS the site says that the cut is removed",
        "PASS the site asks before it removes",
        "PASS the cut is off the student's list",
        "PASS the student can't open it again",
        "PASS the coach still sees the cut",
        "PASS the coach sees that it was removed",
        "PASS removing a cut gives none back",
        "PASS the coach's switch closes the form",
        "PASS the site refuses a cut while it is off",
    ]
    assert missing == []
    assert len(operator.tub.started) == 4, "the forms sent to be refused started nothing"
    assert list(tmp_path.iterdir()) == [], "the downloaded file is deleted"

    said = "\n".join(operator.said)
    subjects = [account.subject for account in auth_world.login.accounts.values()]
    for secret in (
        SENTENCE,
        LINK,
        TAG,
        CARD.evidence_text[:20],
        STUDENT,
        COACH,
        *operator.tub.started,
        *subjects,
    ):
        assert secret not in said


FAULTS: Final = [
    ("the copy is another card's", ["card"], "the copy holds the card"),
    ("the file is no Word file", ["card"], "download"),
    ("a joined card keeps its buttons", ["joined"], "cut 1, from a sentence: a joined card has no button"),
    ("a joined card says nothing of the day", ["joined"], "cut 1, from a sentence: a joined card says that"),
    ("a joined card's copy", ["joined"], "cut 1, from a sentence: the site refuses a joined card's copy"),
    (
        "a joined card's card.docx",
        ["joined"],
        "cut 1, from a sentence: the site refuses a joined card's file",
    ),
    ("the worker is older than v1-e42-t22", ["untold"], "cut 1, from a sentence: the worker says whether"),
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


@pytest.mark.parametrize(("fault", "plan", "failed_at"), FAULTS, ids=[fault for fault, _, _ in FAULTS])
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


def test_a_joined_card_that_was_counted_is_not_said_to_be_given_back(run: Run) -> None:
    _, missing = run("card", "joined", "card", fault="a joined card is counted")

    assert missing == ["a joined card gives the day's cut back"]
