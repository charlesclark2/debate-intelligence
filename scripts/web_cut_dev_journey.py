"""Web cutting's signed-in journey on dev, run by the operator, and its record (`v1-e42-t05`).

validate-dev checks with no account that nothing under `/cut` answers without a session
(`tests/smoke/cloud`). What only a signed-in student and the coach see is checked here, in two Chromium
windows this script opens. **The operator signs in by hand in each**, on managed login's own page: in the
first as a made-up student who has been granted cutting, in the second as the coach. Nothing here holds a
password, an authenticator's seed or a session: each window's profile is new, and both are deleted when the
script ends. The operator types every sentence and link in the window too, so none is in a command, in the
shell's history or in this repository.

`docs/runbooks/evidence-search.md` ("The web-cutting journey on dev") says when each command runs, and has
every block around them. It needs a tub and a worker that hold `v1-e42-t22` and `v1-e42-t23`.

``journey [--base-url URL]``
    The student cuts from a sentence and from a link, copies and downloads a card, and cuts on until the
    day's limit closes the form. The coach opens the student's cut, the student takes it off their list, and
    the coach still sees it. Then the operator turns cutting off, and the student is refused.
    **These are real cuts, and they cost money:** the first line printed says the most they can cost.
``record AUDIT_JSON WORKER_LOG_JSON --card-select VERSION [--card-select-typed VERSION]``
    Reads two files that `aws logs filter-log-events --output json` wrote, the audit log's and the cut
    worker's, over the time of one journey, and prints the table for
    `docs/data/web-cutting-dev-journey.md`. It makes no AWS call. Where each number comes from:

    * **outcome and cost**: the job's `cut-finished` audit record;
    * **time**: from its `cut-requested` record to its `cut-finished` one, in whole seconds, so waiting for
      the worker to start is in it;
    * **articles tried**: the worker's `reading-article` lines for the job, one for each article asked for;
    * **of those, no text to cut**: the ones no `cutting` line follows before the next article or the end;
    * **refused to the worker's address**: nothing the worker writes says it, so the table says so. A refused
      article is one of those with no text to cut, and so are a paywalled, a missing and an unreadable one;
    * **the card.select version**: the operator gives it, as `cut_worker_commit dev` in the cut worker's
      runbook printed it.

**What is printed** is steps, counts, codes, seconds and dollars. Never a sentence, a link, a title, a word of
a card, an account's name or an id, and what a page said is never quoted: a failed step says which of the
known messages it was. An error from the browser is named by its type alone, because its text can hold a
page's.

Exit status: 0 when every step was seen; 1 when one failed or was not seen; 2 when `record` cannot read what
it was given.

`packages/debate_api/tests/browser/test_web_cut_dev_journey.py` runs the journey against the app in-process,
and `tests/scripts/test_web_cut_dev_journey_record.py` reads hand-written log events.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import tempfile
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tub_dev_journey import (  # noqa: E402
    DEV_PILOT_URL,
    STEP_TIMEOUT_MS,
    JourneyFailed,
    Say,
    download_docx,
    origin_of,
    press_copy_card,
    read_clipboard,
    step,
    wait_for_sign_in,
)

from debate_core.application.cut_jobs.spending import (  # noqa: E402
    RESERVED_MICROUSD,
    SUBMISSIONS_AN_HOUR,
    WEB_CUT_CAPS,
    CutRefusal,
    refusal_message,
)

if TYPE_CHECKING:  # pragma: no cover - Playwright is imported only by the command that drives a browser
    from playwright.sync_api import BrowserContext, Dialog, Page

DEV_CAPS: Final = WEB_CUT_CAPS["dev"]

MOST_CUTS: Final = SUBMISSIONS_AN_HOUR - 1
"""The most cuts one run asks for: the hour's requests, less the one that shows the limit's refusal."""

ADR_COST_PER_JOB_USD: Final = 0.10
"""ADR-0021's planning figure for one job, which the record stands beside."""

ALL_SEEN: Final = 0
NOT_ALL_SEEN: Final = 1
UNREADABLE: Final = 2

_JOB_URL: Final = re.compile(r"/cut/[0-9a-f]{32}")


def usd(microusd: int) -> str:
    return f"${microusd / 1_000_000:.2f}"


# --------------------------------------------------------------------------------------------
# journey: what is on dev today
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Waits:
    """How long the script waits for a person or a job, in seconds."""

    operator: int = 900
    job: int = 1_680
    """A job is over, one way or the other, 27 minutes after it was asked for: 11 waiting, 16 running."""
    switch: int = 900
    page: int = 30
    between_looks: float = 5.0


@dataclass(frozen=True, slots=True)
class Window:
    """One signed-in browser window."""

    page: Page
    context: BrowserContext


class Ended(Enum):
    """How a cut ended, as its page shows it."""

    CARD = "a card"
    NO_CARD = "no card"
    JOINED = "a joined card"
    CANNOT_TELL = "a card the site can't judge"


@dataclass(frozen=True, slots=True)
class StudentCut:
    """One cut of this run. Its words are kept only to know the cut again, and are not in its `repr`."""

    number: int
    from_link: bool
    ended: Ended
    path: str = field(repr=False)
    sentence: str = field(repr=False)
    tag: str = field(repr=False)
    opening: str = field(repr=False)
    """The first words of the card's text."""

    @property
    def name(self) -> str:
        return f"cut {self.number}, from a {'link' if self.from_link else 'sentence'}"


class Seen:
    """Says each step, and remembers what the run was to show and did not."""

    def __init__(self, say: Say) -> None:
        self.say = say
        self.missing: list[str] = []

    def step(self, name: str, passed: bool, why: str) -> None:
        step(self.say, name, passed, why)

    def not_seen(self, name: str, why: str) -> None:
        """A step this run could not show, without anything being wrong. The run is not complete."""
        self.missing.append(name)
        self.say(f"NOT SEEN {name}: {why}")


def _in_time(wait: Callable[[], object]) -> bool:
    """Whether what `wait` waits for came. A wait that runs out is a step's failure, not the browser's."""
    from playwright.sync_api import TimeoutError as BrowserTimeout

    try:
        wait()
    except BrowserTimeout:
        return False
    return True


def _one_line(text: str | None) -> str:
    return " ".join((text or "").split())


def _why_refused(words: str) -> str:
    """Which known refusal `words` are, so that a page's own text is never printed."""
    now = datetime.now(UTC)
    for refusal, said in (
        (CutRefusal.TURNED_OFF, "cutting is off"),
        (CutRefusal.ACCOUNT_DAY, "the day's cuts are used"),
        (CutRefusal.ALREADY_RUNNING, "a cut is running"),
        (CutRefusal.TEAM_DAY, "the team's day is used"),
        (CutRefusal.TEAM_MONTH, "the team's month is used"),
        (CutRefusal.TEAM_BUSY, "other cuts are running"),
    ):
        if words.startswith(refusal_message(refusal, now)):
            return said
    if words.startswith(f"You've asked for {SUBMISSIONS_AN_HOUR} cuts this hour."):
        return "the hour's requests are used"
    if words.startswith("You have a cut running."):
        return "a cut is running"
    return "something else" if words else "nothing"


def _open_form(page: Page, origin: str, seen: Seen) -> str | None:
    """Go to Cut a card. Why it offers no form, or None when it does."""
    answer = page.goto(f"{origin}/cut")
    status = answer.status if answer else None
    if status != 200:
        seen.step(
            "Cut a card opens",
            False,
            f"it answered {status}: the account has not been granted cutting, it was granted less than five "
            "minutes ago, or the window is signed out",
        )
    if page.locator("[data-tub-cut-form]").count() == 1:
        return None
    return _why_refused(_one_line(page.locator("main p.notice").last.text_content()))


def _fill_a_spare_form(context: BrowserContext, origin: str) -> Page:
    """A form loaded while cuts are left, filled with made-up words and not sent.

    Sent later, it shows that the site refuses a cut and does not only hide its form.
    """
    spare = context.new_page()
    spare.goto(f"{origin}/cut")
    spare.locator("#sentence").fill("This made-up sentence checks that the site refuses a cut")
    spare.locator("#topic").select_option(index=1)
    types = spare.locator('.cut-form input[name="type"]')
    if types.count():
        types.first.check()
    return spare


def _send_spare_form(spare: Page) -> str:
    """Send it. Why it was refused, or "it started a cut"."""
    spare.evaluate('() => { document.querySelector(".cut-form [data-tub-message]").textContent = ""; }')
    spare.locator(".cut-form button[type=submit]").click()
    spare.wait_for_function(
        """() => {
            const place = document.querySelector(".cut-form [data-tub-message]");
            return !place || place.textContent !== "";
        }""",
        timeout=STEP_TIMEOUT_MS,
    )
    if spare.locator(".cut-form").count() == 0:
        return "it started a cut"
    return _why_refused(_one_line(spare.locator(".cut-form [data-tub-message]").text_content()))


def _wait_until_over(page: Page, waits: Waits) -> None:
    page.wait_for_function(
        """() => document.readyState === "complete" && document.querySelector("main h1")
            && !document.querySelector("[data-tub-cut-status]")""",
        timeout=waits.job * 1000,
    )


def _read_ended_cut(page: Page, number: int, origin: str, seen: Seen) -> StudentCut:
    """The finished cut on `page`."""
    from_link = page.get_by_text("From the link you gave:").count() > 0
    is_card = page.locator("article.card").count() == 1
    ended = Ended.NO_CARD
    if is_card:
        ended = _joined_or_not(page)
    else:
        heading = _one_line(page.locator("main h1").first.text_content())
        seen.step(f"cut {number} ended", heading == "No card was cut", "its page shows no card and no reason")
    cut = StudentCut(
        number=number,
        from_link=from_link,
        ended=ended,
        path=page.url.removeprefix(origin).partition("?")[0],
        sentence=_one_line(page.locator('main h2:text-is("What you asked for") + p').text_content()),
        tag=_one_line(page.locator("#card-tag").text_content()) if is_card else "",
        opening=_one_line(page.locator(".card-text").text_content())[:80] if is_card else "",
    )
    seen.step(f"{cut.name}: {ended.value}", True, "")
    return cut


def _copy_and_download(student: Window, cut: StudentCut, origin: str, downloads: Path, seen: Seen) -> None:
    """The card on the student's page goes to the clipboard and to a Word file."""
    page = student.page
    said = press_copy_card(page)
    seen.step("Copy card", said.startswith("Copied."), "the page did not say that it was copied")
    copied = _one_line(read_clipboard(page, student.context, origin)["text"])
    seen.step("the copy holds the card", cut.tag in copied, "the copied text has no tag")
    name, document = download_docx(page, page.get_by_role("link", name="Download .docx"), downloads)
    text = html.unescape(document)
    seen.step(
        "download",
        name.endswith(".docx") and bool(cut.tag) and all(word in text for word in cut.tag.split()),
        "the file is not a .docx with the card's tag in it",
    )


def _cut_until_the_form_closes(
    student: Window, origin: str, downloads: Path, seen: Seen, waits: Waits
) -> tuple[list[StudentCut], StudentCut | None, str | None]:
    """Every cut of the run, the one that was copied, and why the form closed, or None when it did not."""
    page = student.page
    cuts: list[StudentCut] = []
    saved: StudentCut | None = None
    closed: str | None = None
    while closed is None and len(cuts) < MOST_CUTS:
        kind = (
            "from ONE SENTENCE, with the link left empty"
            if all(cut.from_link for cut in cuts)
            else "from ONE LINK to a public article, with a sentence"
            if not any(cut.from_link for cut in cuts)
            else "from a sentence or a link, as you like"
        )
        page.bring_to_front()
        seen.say(
            f"NOW, in the student's window: cut {len(cuts) + 1}, {kind}. Use words of your own with no name "
            "in them, choose the topic and the kind of card, and press Cut a card. Then wait: a cut takes a "
            "few minutes, and never more than 27."
        )
        started = _in_time(
            lambda: page.wait_for_url(
                lambda url: _JOB_URL.fullmatch(url.removeprefix(origin)) is not None,
                timeout=waits.operator * 1000,
            )
        )
        number = len(cuts) + 1
        seen.step(f"cut {number} started", started, f"no cut began in {waits.operator // 60} minutes")
        over = _in_time(lambda: _wait_until_over(page, waits))
        seen.step(f"cut {number} is over", over, f"it was still running after {waits.job // 60} minutes")
        cut = _read_ended_cut(page, number, origin, seen)
        cuts.append(cut)
        if cut.ended in {Ended.JOINED, Ended.CANNOT_TELL}:
            _check_a_joined_card(page, cut, seen)
        elif cut.ended is Ended.CARD:
            offered = _offers_to_save(page)
            seen.step(f"{cut.name}: it can be saved", offered == (1, 1), "a button is missing")
            if saved is None:
                _copy_and_download(student, cut, origin, downloads, seen)
                saved = cut
        closed = _open_form(page, origin, seen)
    return cuts, saved, closed


def _offers_to_save(page: Page) -> tuple[int, int]:
    """How many Copy card buttons and download links the page has."""
    return (
        page.get_by_role("button", name="Copy card").count(),
        page.get_by_role("link", name=re.compile("^Download")).count(),
    )


def run_journey(
    student: Window,
    open_coach: Callable[[], Window],
    base_url: str,
    downloads: Path,
    seen: Seen,
    waits: Waits,
) -> None:
    """Everything after the student has signed in. Raises :class:`JourneyFailed` at the first wrong step."""
    origin = origin_of(base_url)
    page = student.page
    seen.step(
        "the first window is a student's",
        page.get_by_text("(coach)").count() == 0,
        "the coach is signed in there, and the coach's cuts are not a student's",
    )
    closed = _open_form(page, origin, seen)
    seen.step("the form is open", closed is None, f"it is closed: {closed}")
    spare = _fill_a_spare_form(student.context, origin)

    cuts, saved, closed = _cut_until_the_form_closes(student, origin, downloads, seen, waits)
    for wanted, there in (
        ("a cut from a sentence", any(not cut.from_link for cut in cuts)),
        ("a cut from a link", any(cut.from_link for cut in cuts)),
        ("a card copied and downloaded", saved is not None),
    ):
        if not there:
            seen.not_seen(wanted, f"none of this run's {len(cuts)} cuts was one")

    if closed is None:
        seen.not_seen(
            "the day's limit",
            f"{len(cuts)} cuts were asked for and the form is still open. A joined card, and a cut that "
            "failed at no cost, are given back",
        )
    else:
        seen.step(
            "the day's limit closes the form", closed == "the day's cuts are used", f"it says: {closed}"
        )
        refused = _send_spare_form(spare)
        seen.step(
            "the site refuses a cut past the limit",
            refused == "the day's cuts are used",
            f"it says: {refused}",
        )
        seen.say(f"The limit came after {len(cuts)} cuts.")
        _check_joined_cards_were_given_back(cuts, seen)

    if saved is None:
        seen.not_seen("the coach sees a cut the student removed", "there was no card to open")
    else:
        _check_the_coach_still_sees_a_removed_cut(student, open_coach, origin, saved, seen, waits)
        if closed is not None:
            still = _open_form(page, origin, seen)
            seen.step(
                "removing a cut gives none back", still == "the day's cuts are used", "the form is open again"
            )

    _check_the_switch(page, spare, origin, seen, waits)


def _check_the_switch(page: Page, spare: Page, origin: str, seen: Seen, waits: Waits) -> None:
    seen.say(
        "NOW, in another terminal: turn cutting off in dev, with the runbook's block. "
        "This window looks for it by itself."
    )
    until = time.monotonic() + waits.switch
    closed = _open_form(page, origin, seen)
    while closed != "cutting is off" and time.monotonic() < until:
        page.wait_for_timeout(waits.between_looks * 1000)
        closed = _open_form(page, origin, seen)
    seen.step(
        "the coach's switch closes the form",
        closed == "cutting is off",
        "the form is open" if closed is None else f"it says: {closed}",
    )
    refused = _send_spare_form(spare)
    seen.step("the site refuses a cut while it is off", refused == "cutting is off", f"it says: {refused}")


# --------------------------------------------------------------------------------------------
# journey: v1-e42-t22, a joined card can't be saved. NOT ON DEV when this was written: the words are its
# spec's, and how the page and the refusal hold them is read as loosely as the spec leaves it.
# Check this section again when v1-e42-t22 merges.
# --------------------------------------------------------------------------------------------

JOINED_WORDS: Final = (
    "This card joins two parts of the article that are far apart, with everything between them, so it can't "
    "be copied or downloaded. Cut it again and ask for one claim."
)
CANNOT_TELL_WORDS: Final = (
    "This site can't tell whether this card joins two distant parts of the article, so it can't be copied or "
    "downloaded. Cut it again."
)
DOES_NOT_COUNT_WORDS: Final = "This cut doesn't count as one of your cuts for the day."


def _joined_or_not(page: Page) -> Ended:
    said = _one_line(page.locator("main").text_content())
    if JOINED_WORDS in said:
        return Ended.JOINED
    return Ended.CANNOT_TELL if CANNOT_TELL_WORDS in said else Ended.CARD


def _check_a_joined_card(page: Page, cut: StudentCut, seen: Seen) -> None:
    """Neither button is there, and the site refuses the card's copy and its file with the same words."""
    seen.step(
        f"{cut.name}: the worker says whether a card is joined",
        cut.ended is Ended.JOINED,
        "it did not say, so the worker on dev is older than v1-e42-t22. Deploy it, then start again",
    )
    seen.step(
        f"{cut.name}: a joined card has no button to save it",
        _offers_to_save(page) == (0, 0),
        "a button is there",
    )
    seen.step(
        f"{cut.name}: a joined card says that it doesn't count",
        DOES_NOT_COUNT_WORDS in _one_line(page.locator("main").text_content()),
        "the page does not say it",
    )
    for what, ending in (("copy", "copy"), ("file", "card.docx")):
        answer: dict[str, Any] = page.evaluate(
            """async (path) => {
                const answer = await fetch(path, { credentials: "same-origin", cache: "no-store" });
                return { ok: answer.ok, body: await answer.text() };
            }""",
            f"{cut.path}/{ending}",
        )
        body = _one_line(html.unescape(answer["body"]))
        seen.step(
            f"{cut.name}: the site refuses a joined card's {what}",
            not answer["ok"] and JOINED_WORDS in body,
            "it was given out" if answer["ok"] else "it was refused in other words",
        )


def _check_joined_cards_were_given_back(cuts: Sequence[StudentCut], seen: Seen) -> None:
    """More cards than the day's limit show that a joined one did not count."""
    joined = sum(cut.ended is Ended.JOINED for cut in cuts)
    cards = sum(cut.ended is not Ended.NO_CARD for cut in cuts)
    if not joined:
        seen.say(
            "NOT SEEN a joined card: no card of this run joined two distant parts, which about one in five "
            "does. The run is complete without it, and v1-e42-t22's steps are still to be seen on dev."
        )
        return
    if cards > DEV_CAPS.account_day_cuts:
        seen.step("a joined card gives the day's cut back", True, "")
        return
    seen.not_seen(
        "a joined card gives the day's cut back",
        f"the form closed after {cards} cards, {joined} of them joined, so nothing shows it. Look at the "
        f"costs in the record: with less than {usd(DEV_CAPS.account_day_microusd - RESERVED_MICROUSD)} spent "
        "and no cut that cost nothing, the joined card was counted",
    )


# --------------------------------------------------------------------------------------------
# journey: v1-e42-t23, the student removes a cut and the coach still sees it. NOT ON DEV when this was
# written: the words are its spec's. The spec gives no address for the coach's pages, so the operator opens
# the cut there by hand, and the script knows it by its sentence, its tag and the start of its card.
# Check this section again when v1-e42-t23 merges.
# --------------------------------------------------------------------------------------------

COACH_LIST_NAME: Final = "What debaters cut"
REMOVE_BUTTON: Final = "Remove from my list"
REMOVE_QUESTION: Final = "Remove this cut from your list? You can't bring it back."
REMOVED_MESSAGE: Final = "The cut is off your list."
REMOVED_MARK: Final = "Removed from the student's list."

_SHOWS_THE_CUT: Final = """(words) => {
    const main = document.querySelector("main");
    const said = main ? main.textContent.split(/\\s+/).join(" ") : "";
    return document.readyState === "complete" && words.every((word) => said.includes(word));
}"""


def _check_the_coach_still_sees_a_removed_cut(
    student: Window,
    open_coach: Callable[[], Window],
    origin: str,
    cut: StudentCut,
    seen: Seen,
    waits: Waits,
) -> None:
    words = [cut.sentence, cut.tag, cut.opening]
    coach = open_coach().page
    seen.step(
        "the second window is the coach's",
        coach.get_by_text("(coach)").count() > 0,
        "the account signed in there is not a coach's",
    )
    seen.say(
        f"NOW, in the coach's window: open Coach, then {COACH_LIST_NAME}, then the made-up student's "
        f"cut {cut.number} of this run."
    )
    opened_it = _in_time(
        lambda: coach.wait_for_function(_SHOWS_THE_CUT, arg=words, timeout=waits.operator * 1000)
    )
    seen.step(
        "the coach opens the student's cut",
        opened_it,
        f"no page with its sentence, tag and card was opened in {waits.operator // 60} minutes",
    )
    seen.step(
        "the coach's page gives no copy and no file", _offers_to_save(coach) == (0, 0), "a button is there"
    )
    seen.step(
        "the cut is still on the student's list",
        REMOVED_MARK not in _one_line(coach.locator("main").text_content()),
        "the coach's page says it was removed before it was",
    )
    opened = coach.url

    page = student.page
    page.bring_to_front()
    page.goto(origin + cut.path)
    asked: list[str] = []

    def answer_yes(dialog: Dialog) -> None:
        asked.append(dialog.message)
        dialog.accept()

    remove = page.get_by_role("button", name=REMOVE_BUTTON)
    seen.step("the student can remove the cut", remove.count() == 1, "the button is not there")
    page.once("dialog", answer_yes)
    remove.click()
    told = page.get_by_text(REMOVED_MESSAGE, exact=True).first
    said_so = _in_time(lambda: told.wait_for(timeout=waits.page * 1000))
    seen.step("the site says that the cut is removed", said_so, "it did not, or in other words")
    seen.step(
        "the site asks before it removes", asked == [REMOVE_QUESTION], "it asked nothing, or in other words"
    )
    page.goto(f"{origin}/cut")
    listed = page.locator(f'main a[href="{cut.path}"]').count()
    seen.step("the cut is off the student's list", listed == 0, "it is still there")
    gone = page.goto(origin + cut.path)
    seen.step(
        "the student can't open it again",
        gone is not None and gone.status == 404,
        f"it answered {gone.status if gone else 'nothing'}",
    )

    coach.bring_to_front()
    coach.goto(opened)
    seen.step(
        "the coach still sees the cut", bool(coach.evaluate(_SHOWS_THE_CUT, words)), "it is gone there too"
    )
    seen.step(
        "the coach sees that it was removed",
        REMOVED_MARK in _one_line(coach.locator("main").text_content()),
        "the mark is not there",
    )


# --------------------------------------------------------------------------------------------
# record
# --------------------------------------------------------------------------------------------


class UnreadableLogs(ValueError):
    """The files are not two reads of one journey. The message holds no line of either."""


_STAGE_LINE: Final = re.compile(
    r"INFO debate_core\.application\.cut_jobs\.runner: cut job (?P<job>[0-9a-f]{32}): (?P<stage>[a-z-]+)"
)
_VERSION: Final = re.compile(r"\d+\.\d+\.\d+")
_OUTCOME: Final = re.compile(r"[A-Z][A-Z_]{1,39}")
NO_RECORD: Final = "no finished record"
REFUSED_UNKNOWN: Final = "can't be read today"


@dataclass(frozen=True, slots=True)
class RecordedCut:
    """One job of the student's, as counts and codes."""

    asked_with: str
    outcome: str
    cost_microusd: int | None
    """None when the cost is unknown, which the day's tally counts as the whole $0.75."""
    seconds: int | None
    articles_tried: int
    articles_without_text: int


def _messages(document: Any) -> list[str]:
    """The messages of one `filter-log-events` read, oldest first."""
    if not isinstance(document, dict) or not isinstance(document.get("events"), list):
        raise UnreadableLogs("no events list")
    found: list[tuple[int, int, str]] = []
    for place, raw in enumerate(document["events"]):
        timestamp = raw.get("timestamp") if isinstance(raw, dict) else None
        message = raw.get("message") if isinstance(raw, dict) else None
        if not isinstance(timestamp, int) or not isinstance(message, str):
            raise UnreadableLogs("an event without its time or message")
        found.append((timestamp, place, message.strip()))
    return [message for _, _, message in sorted(found)]


def _cut_records(audit: Any) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for message in _messages(audit):
        try:
            record = json.loads(message)
        except json.JSONDecodeError:
            raise UnreadableLogs("an audit line that is not a record") from None
        if not isinstance(record, dict) or "action" not in record:
            raise UnreadableLogs("an audit line that is not a record")
        if record["action"] in {"cut-requested", "cut-finished"}:
            records.append(record)
    return records


def _moment(record: dict[str, Any]) -> datetime:
    return datetime.fromisoformat(record["time"])


def _articles(stages: Sequence[str]) -> tuple[int, int]:
    """How many articles were tried, and how many of them gave no text to cut."""
    cut: list[bool] = []
    for stage in stages:
        if stage == "reading-article":
            cut.append(False)
        elif stage == "cutting" and cut:
            cut[-1] = True
    return len(cut), cut.count(False)


def read_cuts(audit: Any, worker_log: Any) -> tuple[list[RecordedCut], int]:
    """The one student's cuts in the order they were asked for, and how many of a coach's were left out."""
    records = _cut_records(audit)
    requested = [record for record in records if record["action"] == "cut-requested"]
    students = [record for record in requested if record["actor_role"] == "student"]
    if len({record["actor_subject"] for record in students}) > 1:
        raise UnreadableLogs("cuts of more than one student: the times given are not one journey's alone")
    finished = {record["cut_job"]: record for record in records if record["action"] == "cut-finished"}
    stages: dict[str, list[str]] = {}
    for message in _messages(worker_log):
        if (line := _STAGE_LINE.fullmatch(message)) is not None:
            stages.setdefault(line["job"], []).append(line["stage"])
    return [_recorded(one, finished.get(one["cut_job"]), stages) for one in students], len(requested) - len(
        students
    )


def _recorded(
    asked: dict[str, Any], ended: dict[str, Any] | None, stages: dict[str, list[str]]
) -> RecordedCut:
    tried, without_text = _articles(stages.get(asked["cut_job"], []))
    outcome = ended["cut_outcome"] if ended else NO_RECORD
    if ended and _OUTCOME.fullmatch(outcome) is None:
        raise UnreadableLogs("an outcome that is not a code")
    return RecordedCut(
        asked_with="link" if asked["cut_input"] == "link" else "sentence",
        outcome=outcome,
        cost_microusd=ended.get("cut_cost_microusd") if ended else None,
        seconds=round((_moment(ended) - _moment(asked)).total_seconds()) if ended else None,
        articles_tried=tried,
        articles_without_text=without_text,
    )


def record_lines(cuts: Sequence[RecordedCut], coachs: int, select: str, typed: str | None) -> list[str]:
    """The table for `docs/data/web-cutting-dev-journey.md`, and the lines under it."""
    lines = [
        "| Cut | Asked with | Outcome | Cost | Seconds | Articles tried | Of those, no text to cut "
        "| Refused to the worker's address |",
        "|---:|---|---|---:|---:|---:|---:|---|",
    ]
    for number, cut in enumerate(cuts, start=1):
        cost = (
            f"unknown, counted as {usd(RESERVED_MICROUSD)}"
            if cut.cost_microusd is None
            else f"${cut.cost_microusd / 1_000_000:.4f}"
        )
        seconds = "unknown" if cut.seconds is None else str(cut.seconds)
        lines.append(
            f"| {number} | {cut.asked_with} | `{cut.outcome}` | {cost} | {seconds} | {cut.articles_tried} "
            f"| {cut.articles_without_text} | {REFUSED_UNKNOWN} |"
        )
    known = [cut.cost_microusd for cut in cuts if cut.cost_microusd is not None]
    unknown = len(cuts) - len(known)
    average = f"${sum(known) / len(known) / 1_000_000:.4f}" if known else "not known"
    for_a_type = f"{typed} for a cut with a card type" if typed else "none for a cut with a card type"
    lines += [
        "",
        f"card.select: {select}, and {for_a_type}.",
        f"Cuts: {len(cuts)}. Cost of the {len(known)} that say it: ${sum(known) / 1_000_000:.4f}, "
        f"{average} each, beside ADR-0021's ${ADR_COST_PER_JOB_USD:.2f}. Of unknown cost: {unknown}.",
        f"Articles tried: {sum(cut.articles_tried for cut in cuts)}. With no text to cut: "
        f"{sum(cut.articles_without_text for cut in cuts)}, which is the most that can have been refused to "
        "the worker's address.",
    ]
    if coachs:
        lines.append(f"Left out: {coachs} of a coach's.")
    return lines


# --------------------------------------------------------------------------------------------
# The two commands
# --------------------------------------------------------------------------------------------


@contextmanager
def windows() -> Iterator[tuple[Callable[[], Window], Path]]:
    """Opens Chromium windows, each with a new profile, and a directory for downloads. All are deleted."""
    from playwright.sync_api import sync_playwright

    scratch = Path(tempfile.mkdtemp(prefix="web-cut-journey-"))
    opened: list[BrowserContext] = []
    try:
        with sync_playwright() as playwright:

            def open_one() -> Window:
                context = playwright.chromium.launch_persistent_context(
                    str(scratch / f"profile-{len(opened)}"), headless=False, accept_downloads=True
                )
                opened.append(context)
                return Window(context.pages[0] if context.pages else context.new_page(), context)

            try:
                yield open_one, scratch
            finally:
                for context in opened:
                    context.close()
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def what_it_can_cost() -> str:
    """The most a run can cost, from the limits in the code."""
    return (
        f"These are real cuts. Together they can cost at most {usd(DEV_CAPS.account_day_microusd)}: a cut "
        f"starts only while its whole {usd(RESERVED_MICROUSD)} still fits in the account's "
        f"{usd(DEV_CAPS.account_day_microusd)} a day. {DEV_CAPS.account_day_cuts} cuts cost about "
        f"${DEV_CAPS.account_day_cuts * 0.07:.2f} to ${DEV_CAPS.account_day_cuts * ADR_COST_PER_JOB_USD:.2f}."
    )


def _journey(base_url: str, say: Say) -> int:
    from playwright.sync_api import Error as BrowserError

    seen = Seen(say)
    say(what_it_can_cost())
    try:
        with windows() as (open_window, downloads):

            def signed_in(who: str) -> Window:
                window = open_window()
                say(f"NOW, in the window that opened: sign in as {who}.")
                wait_for_sign_in(window.page, base_url, say)
                return window

            student = signed_in("the made-up student")
            run_journey(student, lambda: signed_in("the coach"), base_url, downloads, seen, Waits())
    except JourneyFailed:
        return NOT_ALL_SEEN
    except BrowserError as problem:
        say(f"FAIL the browser: it stopped with {type(problem).__name__}, after the last line above")
        return NOT_ALL_SEEN
    if seen.missing:
        say(f"journey: nothing was wrong, and {len(seen.missing)} of its steps were not seen")
        return NOT_ALL_SEEN
    say("journey: every step passed")
    return ALL_SEEN


def _record(args: argparse.Namespace, say: Say) -> int:
    typed = args.card_select_typed or None
    for version in (args.card_select, typed):
        if version is not None and _VERSION.fullmatch(version) is None:
            say("STOP: a card.select version is three numbers with dots between them")
            return UNREADABLE
    try:
        audit, worker_log = (
            json.loads(path.read_text(encoding="utf-8")) for path in (args.audit, args.worker_log)
        )
        cuts, coachs = read_cuts(audit, worker_log)
    except UnreadableLogs as problem:
        say(f"STOP: {problem}")
        return UNREADABLE
    except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError) as problem:
        say(f"STOP: the two files could not be read as log events: {type(problem).__name__}")
        return UNREADABLE
    if not cuts:
        say("STOP: no student asked for a cut in these logs")
        return NOT_ALL_SEEN
    for line in record_lines(cuts, coachs, args.card_select, typed):
        say(line)
    if any(cut.outcome == NO_RECORD for cut in cuts):
        say("STOP: a cut has no finished record yet. Read both logs again in a minute")
        return NOT_ALL_SEEN
    return ALL_SEEN


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    journey = sub.add_parser("journey", help="the made-up student's and the coach's steps on dev")
    journey.add_argument("--base-url", default=DEV_PILOT_URL)
    record = sub.add_parser("record", help="the run's counts, from two log reads")
    record.add_argument("audit", type=Path, help="the audit log group's events, as JSON")
    record.add_argument("worker_log", type=Path, help="the cut worker's log group's events, as JSON")
    record.add_argument("--card-select", required=True, help="as cut_worker_commit dev printed it")
    record.add_argument("--card-select-typed", help="its version for a cut with a card type, or empty")
    return ap


def main(argv: list[str] | None = None, *, say: Say = print) -> int:
    args = build_parser().parse_args(argv)
    return _record(args, say) if args.command == "record" else _journey(args.base_url, say)


if __name__ == "__main__":
    sys.exit(main())
