"""Web cutting's signed-in journey on dev, run by the operator, and its record (`v1-e42-t05`).

validate-dev checks with no account that nothing under `/cut` answers without a session
(`tests/smoke/cloud`). What only a signed-in student and the coach see is checked here, in two Chromium
windows this script opens. **The operator signs in by hand in each**, on managed login's own page: in the
first as a made-up student who has been granted cutting, in the second as the coach. Nothing here holds a
password, an authenticator's seed or a session: each window's profile is new, and both are deleted when the
script ends. The operator types every sentence and link in the window too, so none is in a command, in the
shell's history or in this repository.

`docs/runbooks/evidence-search.md` ("The web-cutting journey on dev") says when each command runs, and has
every block around them, and names the tasks that dev's tub and worker must hold.

``journey [--base-url URL]``
    The student cuts from a sentence and from a link, copies and downloads a card, and cuts on until the
    day's limit closes the form. The link is to a page whose date or author can't be confirmed, so that its
    card comes with a gap in its cite: nobody can save it until the operator fills the gap in. The coach
    opens the student's cut, the student takes it off their list, and the coach still sees it. Then the
    operator turns cutting off, and the student is refused.
    **These are real cuts, and they cost money:** the first line printed says what they are held to.
``record AUDIT_JSON WORKER_LOG_JSON --card-select VERSION [--card-select-typed VERSION]``
    Reads two files that `aws logs filter-log-events --output json` wrote, the audit log's and the cut
    worker's, over the time of one journey, and prints the table for
    `docs/data/web-cutting-dev-journey.md`. It makes no AWS call. Where each number comes from:

    * **outcome and cost**: the job's `cut-finished` audit record;
    * **time**: from its `cut-requested` record to its `cut-finished` one, in whole seconds, so waiting for
      the worker to start is in it;
    * **articles tried**: the worker's `reading-article` lines for the job, one for each article asked for;
    * **of those, no text to cut**: the ones no `cutting` line follows before the next article or the end;
    * **refused to the worker's address**: the worker's line for an article that gave no text has its access
      status, and these are the ones whose status is `BLOCKED`. Every other status is counted under the table
      by its code. A worker from before this task's second part writes no such line, and the record then says
      that the reason isn't known, never 0;
    * **the card.select version**: the operator gives it, as `cut_worker_commit dev` in the cut worker's
      runbook printed it.

**What is printed** is steps, counts, codes, seconds and dollars. Never a sentence, a link, a title, a word of
a card, what was typed into a cite, an account's name or an id, and what a page said is never quoted: a
failed step says which of the known messages it was. An error from the browser is named by its type alone,
because its text can hold a page's.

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

from debate_core.application.citation_service import NO_AUTHOR_GIVEN, NO_DATE_GIVEN  # noqa: E402
from debate_core.application.cite_answers import CiteAnswers, GapAnswer, StatedDate  # noqa: E402
from debate_core.application.cite_gaps import GAP_MARKS, YEAR_MARK, added_by_hand_note  # noqa: E402
from debate_core.application.cut_jobs.page_words import (  # noqa: E402
    ADDED_BY_THE_READER,
    ADDED_BY_THE_STUDENT,
    ARTICLE_GIVES_NONE,
    CITE_NOT_FINISHED,
    LOOK_IN_THE_ARTICLE,
    coach_cite_gap_words,
    coach_gives_none_words,
    gap_card_words,
    joined_card_words,
    kept_back_words,
)
from debate_core.application.cut_jobs.record import KeptBack  # noqa: E402
from debate_core.application.cut_jobs.spending import (  # noqa: E402
    RESERVED_MICROUSD,
    SUBMISSIONS_AN_HOUR,
    WEB_CUT_CAPS,
    CutRefusal,
    refusal_message,
)

if TYPE_CHECKING:  # pragma: no cover - Playwright is imported only by the command that drives a browser
    from playwright.sync_api import BrowserContext, Dialog, Locator, Page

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
    GAP = "a card with a gap in its cite"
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

    @property
    def coachs_path(self) -> str:
        return self.path.replace("/cut/", "/coach/cuts/")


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
        ended = _which_card(page)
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


def _copy_and_download(
    student: Window, cut: StudentCut, origin: str, downloads: Path, seen: Seen, *, before: str = ""
) -> tuple[str, str]:
    """The card on the student's page goes to the clipboard and to a Word file. The words of both, to check
    and never to say; `before` begins each step's name."""
    page = student.page
    said = press_copy_card(page)
    seen.step(f"{before}Copy card", said.startswith("Copied."), "the page did not say that it was copied")
    copied = _one_line(read_clipboard(page, student.context, origin)["text"])
    seen.step(f"{before}the copy holds the card", cut.tag in copied, "the copied text has no tag")
    name, document = download_docx(page, page.get_by_role("link", name="Download .docx"), downloads)
    text = html.unescape(re.sub(r"<[^>]*>", "", document))
    seen.step(
        f"{before}download",
        name.endswith(".docx") and bool(cut.tag) and all(word in text for word in cut.tag.split()),
        "the file is not a .docx with the card's tag in it",
    )
    return copied, text


FROM_A_SENTENCE: Final = "from ONE SENTENCE, with the link left empty"
FROM_A_LINK: Final = (
    "from ONE LINK to a public article whose date or author the site can't confirm (the runbook says how to "
    "choose one), with a sentence"
)
AS_YOU_LIKE: Final = "from a sentence or a link, as you like"


def _what_to_cut_next(cuts: Sequence[StudentCut]) -> str:
    """The first cut is from a sentence. The second is from a link whose card should have a gap in its cite,
    and so is each one after it until one has: the gap's step has no cut of its own."""
    if all(cut.from_link for cut in cuts):
        return FROM_A_SENTENCE
    if not any(cut.from_link for cut in cuts) or not any(cut.ended is Ended.GAP for cut in cuts):
        return FROM_A_LINK
    return AS_YOU_LIKE


def _cut_until_the_form_closes(
    student: Window, coach: CoachsWindow, origin: str, downloads: Path, seen: Seen, waits: Waits
) -> tuple[list[StudentCut], StudentCut | None, str | None]:
    """Every cut of the run, the one that was copied, and why the form closed, or None when it did not."""
    page = student.page
    cuts: list[StudentCut] = []
    saved: StudentCut | None = None
    closed: str | None = None
    while closed is None and len(cuts) < MOST_CUTS:
        number = len(cuts) + 1
        page.bring_to_front()
        seen.say(
            f"NOW, in the student's window: cut {number}, {_what_to_cut_next(cuts)}. Use words of your own "
            "with no name in them, choose the topic and the kind of card, and press Cut a card. Then wait: a "
            "cut takes a few minutes, and never more than 27."
        )
        started = _in_time(
            lambda: page.wait_for_url(
                lambda url: _JOB_URL.fullmatch(url.removeprefix(origin)) is not None,
                timeout=waits.operator * 1000,
            )
        )
        seen.step(f"cut {number} started", started, f"no cut began in {waits.operator // 60} minutes")
        over = _in_time(lambda: _wait_until_over(page, waits))
        seen.step(f"cut {number} is over", over, f"it was still running after {waits.job // 60} minutes")
        cut = _read_ended_cut(page, number, origin, seen)
        if cut.ended in {Ended.JOINED, Ended.CANNOT_TELL}:
            _check_a_joined_card(page, cut, seen)
        elif cut.ended is Ended.GAP:
            gaps = _check_an_unfinished_cite(page, cut, origin, seen)
            if not any(before.ended is Ended.GAP for before in cuts):
                _check_the_cite_is_finished(student, coach, cut, gaps, origin, downloads, seen, waits)
                saved = saved or cut
        elif cut.ended is Ended.CARD:
            offered = _offers_to_save(page)
            seen.step(f"{cut.name}: it can be saved", offered == (1, 1), "a button is missing")
            if saved is None:
                _copy_and_download(student, cut, origin, downloads, seen)
                saved = cut
        cuts.append(cut)
        closed = _open_form(page, origin, seen)
    return cuts, saved, closed


def _offers_to_save(page: Page) -> tuple[int, int]:
    """How many Copy card buttons and download links the page has."""
    return (
        page.get_by_role("button", name="Copy card").count(),
        page.get_by_role("link", name=re.compile("^Download")).count(),
    )


def _check_it_is_refused(page: Page, cut: StudentCut, words: str, whose: str, seen: Seen) -> None:
    """The card's copy and its file, asked for at their addresses, are each refused with `words`."""
    for what, ending in (("copy", "copy"), ("file", "card.docx")):
        answer: dict[str, Any] = page.evaluate(
            """async (path) => {
                const answer = await fetch(path, { credentials: "same-origin", cache: "no-store" });
                return { ok: answer.ok, body: await answer.text() };
            }""",
            f"{cut.path}/{ending}",
        )
        seen.step(
            f"{cut.name}: the site refuses {whose} {what}",
            not answer["ok"] and words in _one_line(html.unescape(answer["body"])),
            "it was given out" if answer["ok"] else "it was refused in other words",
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
    form = _one_line(page.locator("main").text_content())
    seen.step(
        "the form says that the coach sees the cuts",
        STUDENTS_FORM_WORDS in form,
        "it has the words for a coach's own cuts" if COACHS_FORM_WORDS in form else "it says neither",
    )
    coach = CoachsWindow(open_coach, origin, seen)
    spare = _fill_a_spare_form(student.context, origin)

    cuts, saved, closed = _cut_until_the_form_closes(student, coach, origin, downloads, seen, waits)
    for wanted, there in (
        ("a cut from a sentence", any(not cut.from_link for cut in cuts)),
        ("a cut from a link", any(cut.from_link for cut in cuts)),
        ("a card copied and downloaded", saved is not None),
    ):
        if not there:
            seen.not_seen(wanted, f"none of this run's {len(cuts)} cuts was one")
    if not any(cut.ended is Ended.GAP for cut in cuts):
        seen.say(
            "NOT SEEN a card with a gap in its cite: each cut of this run gave a card with its whole cite, a "
            "joined card or no card. The run is complete without it, and v1-e42-t26's and v1-e42-t27's steps "
            "are still to be seen on dev."
        )

    if closed is None:
        seen.not_seen(
            "the day's limit",
            still_open(len(cuts)),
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
        _check_the_coach_still_sees_a_removed_cut(student, coach, origin, saved, seen, waits)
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
# journey: a joined card can't be saved (v1-e42-t22)
# --------------------------------------------------------------------------------------------

JOINED_WORDS, DOES_NOT_COUNT_WORDS = joined_card_words(True, KeptBack.JOINS_DISTANT_PARTS)
CANNOT_TELL_WORDS: Final = kept_back_words(KeptBack.NOT_KNOWN)


def _which_card(page: Page) -> Ended:
    said = _one_line(page.locator("main").text_content())
    if JOINED_WORDS in said:
        return Ended.JOINED
    if CANNOT_TELL_WORDS in said:
        return Ended.CANNOT_TELL
    return Ended.GAP if _has_a_gap(page) else Ended.CARD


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
    _check_it_is_refused(page, cut, JOINED_WORDS, "a joined card's", seen)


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
# journey: a gap in a card's cite (v1-e42-t26), and the student who fills it in (v1-e42-t27)
#
# What the operator types is read from the page, to look for it in the copy, in the file and on the coach's
# page. It is never said.
# --------------------------------------------------------------------------------------------

LIST_NOT_FINISHED: Final = "Card ready, cite not finished"
LIST_ADDED_TO: Final = "Card ready, you added part of the cite"
LIST_READY: Final = "Card ready"
"""What the student's list says once every missing part was said to be missing from the article too."""

_ROWS: Final = {"authors": "Author", "title": "Title", "publication": "Publication", "published_at": "Date"}
"""The name of each part that can be a gap, in the page's table of the article."""

_NONE_GIVEN: Final = {"authors": NO_AUTHOR_GIVEN, "published_at": NO_DATE_GIVEN}

_READ_THE_FACTS: Final = """() => {
    const line = (text) => text.split(/\\s+/).filter(Boolean).join(" ");
    return [...document.querySelectorAll("article.card dl.article-facts > div")].map((row) => {
        const fact = row.querySelector("dd").cloneNode(true);
        const mark = fact.querySelector(".fact-mark");
        if (mark) mark.remove();
        const name = line(row.querySelector("dt").textContent);
        return [name, line(fact.textContent), mark ? line(mark.textContent) : ""];
    });
}"""


def _facts(page: Page) -> dict[str, tuple[str, str]]:
    """The card's table of the article: by cite field, what it says and what it says beside it."""
    rows = {name: (value, mark) for name, value, mark in page.evaluate(_READ_THE_FACTS)}
    return {part: rows.get(name, ("", "")) for part, name in _ROWS.items()}


def _cite(page: Page) -> str:
    return _one_line(page.locator("p.card-cite-line").text_content())


def _marks_in(cite: str) -> set[str]:
    return {mark for mark in (*GAP_MARKS.values(), YEAR_MARK) if mark in cite}


def _has_a_gap(page: Page) -> bool:
    """Whether anything on the page says so, so that a page that leaves one sign out is caught, not passed."""
    return (
        bool(_marks_in(_cite(page)))
        or any(value == LOOK_IN_THE_ARTICLE for value, _ in _facts(page).values())
        or page.get_by_role("heading", name="Finish the cite").count() > 0
    )


def _check_the_list(page: Page, cut: StudentCut, state: str, name: str, origin: str, seen: Seen) -> None:
    """What the student's list says of `cut`. The student's window is on the cut's page again after it."""
    page.goto(f"{origin}/cut")
    line = page.locator("main li.result").filter(has=page.locator(f'a[href="{cut.path}"]'))
    said = [_one_line(text) for text in line.locator("p.help").all_text_contents()]
    seen.step(
        f"{cut.name}: {name}",
        len(said) == 1 and said[0].startswith(f"{state}. Asked for "),
        "the cut is not on it" if not said else "it says something else of the cut",
    )
    page.goto(origin + cut.path)


def _check_an_unfinished_cite(page: Page, cut: StudentCut, origin: str, seen: Seen) -> tuple[str, ...]:
    """A card with a gap nobody has filled in can't be saved, and its page and the list say so. The gaps."""
    gaps = tuple(part for part, (value, _) in _facts(page).items() if value == LOOK_IN_THE_ARTICLE)
    seen.step(
        f"{cut.name}: its page says that the cite is not finished",
        gap_card_words(None, is_kept_back=False) in _one_line(page.locator("main").text_content()),
        "it does not, or in other words",
    )
    marks = {GAP_MARKS[part] for part in gaps} | ({YEAR_MARK} if "published_at" in gaps else set())
    seen.step(
        f"{cut.name}: its cite has a mark for each missing part",
        bool(gaps) and _marks_in(_cite(page)) == marks,
        "the marks in the cite are not the parts the page says to look for",
    )
    seen.say(f"Missing from the cite: {', '.join(_ROWS[part].lower() for part in gaps)}.")
    seen.step(
        f"{cut.name}: an unfinished card has no button to save it",
        _offers_to_save(page) == (0, 0),
        "a button is there",
    )
    _check_it_is_refused(page, cut, CITE_NOT_FINISHED, "an unfinished card's", seen)
    _check_the_list(
        page, cut, LIST_NOT_FINISHED, "the student's list says that the cite is not finished", origin, seen
    )
    return gaps


def _answers(gaps: Sequence[str], added: Sequence[str]) -> CiteAnswers:
    """Answers to `gaps` that make the pages' sentences: they name the parts, and never what was typed."""
    stand_ins = {"authors": ("A",), "title": "A", "publication": "A", "published_at": StatedDate(2000)}
    return CiteAnswers(
        tuple(GapAnswer(part, stand_ins[part] if part in added else None) for part in gaps), datetime.now(UTC)
    )


def _without_the_day(said: str) -> str:
    """The coach's note without its date, which is when the site kept the answer and not when it is read."""
    return re.sub(r" on [A-Z][a-z]+ \d{1,2}, not confirmed", ", not confirmed", said)


def _is_in(value: str, cite: str) -> bool:
    """Whether the cite has what the table shows. It joins two authors with "and", where the table has a
    comma, and of more than ten it names the first."""
    if "et al." in cite:
        value = value.partition(",")[0]
    return bool(value) and all(word.strip(",") in cite for word in value.split())


def _check_the_cite_is_finished(
    student: Window,
    coach: CoachsWindow,
    cut: StudentCut,
    gaps: Sequence[str],
    origin: str,
    downloads: Path,
    seen: Seen,
    waits: Waits,
) -> None:
    """The coach sees the gap, the operator fills it in, and then the same cite is everywhere."""
    page = student.page
    unfinished = list(coach_cite_gap_words(gaps, None, is_joined=False))
    named = coach.marks_of(cut) == unfinished
    coach.open(cut)
    seen.step(
        f"{cut.name}: the coach's list and page name the gap",
        named and coach.marks_on_the_page() == unfinished,
        "one of them does not, or in other words",
    )

    page.bring_to_front()
    seen.say(
        f"NOW, in the student's window: finish the cite of cut {cut.number}. Open the article from its link "
        "on the page, look for each missing part, and type it in, or say that the article gives none. Then "
        "press Save the cite."
    )
    kept = page.locator("details.cite-change")
    finished = _in_time(lambda: kept.wait_for(state="attached", timeout=waits.operator * 1000))
    seen.step(f"{cut.name}: the cite was saved", finished, f"it was not, in {waits.operator // 60} minutes")

    facts, cite = _facts(page), _cite(page)
    added = [part for part in gaps if facts[part][0] != ARTICLE_GIVES_NONE.get(part)]
    answers = _answers(gaps, added)
    seen.step(
        f"{cut.name}: its page says what was added by hand",
        gap_card_words(answers, is_kept_back=False) in _one_line(page.locator("main").text_content())
        and all(facts[part][1] == ADDED_BY_THE_READER for part in gaps),
        "it does not, or in other words",
    )
    seen.step(
        f"{cut.name}: the cite has what was filled in",
        not _marks_in(cite)
        and all(
            _is_in(facts[part][0], cite) if part in added else _NONE_GIVEN[part] in cite for part in gaps
        ),
        "a mark is still there, or a part is not",
    )
    seen.step(
        f"{cut.name}: the cite says what was added by hand",
        cite.endswith(f"; {added_by_hand_note(added)}]") if added else "added by hand" not in cite,
        "its note is not there, or names other parts",
    )
    seen.step(f"{cut.name}: it can be saved", _offers_to_save(page) == (1, 1), "a button is missing")
    copied, file = _copy_and_download(student, cut, origin, downloads, seen, before=f"{cut.name}: ")
    seen.step(f"{cut.name}: the copy has the finished cite", cite in copied, "it has another cite")
    seen.step(
        f"{cut.name}: the file has the finished cite",
        "".join(cite.split()) in "".join(file.split()),
        "it has another cite",
    )
    _check_the_list(
        page,
        cut,
        LIST_ADDED_TO if added else LIST_READY,
        "the student's list says how the cite was finished",
        origin,
        seen,
    )

    now_said = [_without_the_day(line) for line in coach_cite_gap_words(gaps, answers, is_joined=False)]
    listed = [_without_the_day(line) for line in coach.marks_of(cut)]
    coach.open(cut)
    theirs = _facts(coach.page)
    seen.step(
        f"{cut.name}: the coach's list and page say how it was finished",
        listed == now_said
        and [_without_the_day(line) for line in coach.marks_on_the_page()] == now_said
        and all(
            theirs[part]
            == (
                (facts[part][0], ADDED_BY_THE_STUDENT)
                if part in added
                else (coach_gives_none_words(part), "")
            )
            for part in gaps
        ),
        "one of them does not, or in other words",
    )
    seen.step(
        f"{cut.name}: the coach's page has the finished cite", _cite(coach.page) == cite, "it has another"
    )
    page.bring_to_front()


# --------------------------------------------------------------------------------------------
# journey: the coach's pages, and the cut a student takes off their list (v1-e42-t23, v1-e42-t26)
# --------------------------------------------------------------------------------------------

STUDENTS_FORM_WORDS: Final = (
    "Your coach can see everything you cut here: your sentence, your link and the card."
)
COACHS_FORM_WORDS: Final = "This site shows your own cuts only to you, for 7 days."
COACH_LIST_NAME: Final = "What debaters cut"
REMOVE_BUTTON: Final = "Remove from my list"
REMOVE_QUESTION: Final = "Remove this cut from your list? You can't bring it back."
REMOVED_MESSAGE: Final = "The cut is off your list."
REMOVED_MARK: Final = "Removed from the student's list."


class CoachsWindow:
    """The second window. The operator signs in there when the first step needs it, and once."""

    def __init__(self, open_window: Callable[[], Window], origin: str, seen: Seen) -> None:
        self._open_window = open_window
        self._origin = origin
        self._seen = seen
        self._window: Window | None = None

    @property
    def page(self) -> Page:
        if self._window is None:
            self._window = self._open_window()
            page = self._window.page
            self._seen.step(
                "the second window is the coach's",
                page.get_by_text("(coach)").count() > 0,
                "the account signed in there is not a coach's",
            )
            page.goto(f"{self._origin}/coach")
            self._seen.step(
                f"{COACH_LIST_NAME} is under Coach",
                page.locator('main a[href="/coach/cuts"]').all_text_contents() == [COACH_LIST_NAME],
                "the link is not there, or has another name",
            )
        return self._window.page

    def _line_of(self, cut: StudentCut) -> Locator:
        """The cut's line on its debater's page, reached again from What debaters cut (`v1-e42-t28`)."""
        page = self.page
        page.bring_to_front()
        page.goto(f"{self._origin}/coach/cuts")
        line = page.locator("main li.result").filter(has=page.locator(f'a[href="{cut.coachs_path}"]'))
        links = page.locator('main a[href^="/coach/debaters/"]')
        for debater in links.evaluate_all("(all) => all.map((one) => one.getAttribute('href'))"):
            page.goto(f"{self._origin}{debater}")
            if line.count():
                break
        return line

    def marks_of(self, cut: StudentCut) -> list[str]:
        """What its debater's page says of `cut` that calls for a coach's eye."""
        return [_one_line(said) for said in self._line_of(cut).locator(".cut-mark").all_text_contents()]

    def open(self, cut: StudentCut) -> bool:
        """Open `cut` from the list. Whether its own page came, with its sentence, tag and card."""
        line = self._line_of(cut)
        if line.count() != 1:
            return False
        with self.page.expect_navigation() as opening:
            line.locator(f'a[href="{cut.coachs_path}"]').click()
        answer = opening.value
        said = _one_line(self.page.locator("main").text_content()) if answer and answer.ok else ""
        return bool(said) and all(words in said for words in (cut.sentence, cut.tag, cut.opening))

    def marks_on_the_page(self) -> list[str]:
        return [_one_line(said) for said in self.page.locator("main .cut-mark").all_text_contents()]


def _check_the_coach_still_sees_a_removed_cut(
    student: Window, coach: CoachsWindow, origin: str, cut: StudentCut, seen: Seen, waits: Waits
) -> None:
    seen.step(
        "the coach opens the student's cut",
        coach.open(cut),
        "it is not in the list, or its page has no sentence, tag and card",
    )
    seen.step(
        "the coach's page gives no copy and no file",
        _offers_to_save(coach.page) == (0, 0),
        "a button is there",
    )
    seen.step(
        "the cut is still on the student's list",
        REMOVED_MARK not in coach.marks_on_the_page(),
        "the coach's page says it was removed before it was",
    )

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

    in_the_list = REMOVED_MARK in coach.marks_of(cut)
    seen.step("the coach still sees the cut", coach.open(cut), "it is gone there too")
    seen.step(
        "the coach sees that it was removed",
        in_the_list and REMOVED_MARK in coach.marks_on_the_page(),
        "the mark is not in the list and on the page",
    )


# --------------------------------------------------------------------------------------------
# record
# --------------------------------------------------------------------------------------------


class UnreadableLogs(ValueError):
    """The files are not two reads of one journey. The message holds no line of either."""


_STAGE_LINE: Final = re.compile(
    r"INFO debate_core\.application\.cut_jobs\.runner: cut job (?P<job>[0-9a-f]{32}): (?P<stage>[a-z-]+)"
)
_NO_TEXT_LINE: Final = re.compile(
    r"INFO debate_core\.application\.cut_jobs\.runner: cut job (?P<job>[0-9a-f]{32}): an article gave no "
    r"text to cut: (?P<status>[A-Z_]+), HTTP (?P<http>\d{3}|none)"
)
_VERSION: Final = re.compile(r"\d+\.\d+\.\d+")
_OUTCOME: Final = re.compile(r"[A-Z][A-Z_]{1,39}")
NO_RECORD: Final = "no finished record"
REFUSED: Final = "BLOCKED"
"""The access status of an article whose site refused the worker."""

type NoText = tuple[str, str]
"""Why one article gave no text to cut: its access status, and the HTTP status or `none`."""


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
    no_text: tuple[NoText, ...]
    """What the worker said of those articles, one for each that it said anything of."""

    @property
    def unexplained(self) -> int:
        """The articles without text whose reason the worker did not write."""
        return max(0, self.articles_without_text - len(self.no_text))

    @property
    def refused(self) -> str:
        """The table's cell. It is never 0 while a reason is missing."""
        known = sum(status == REFUSED for status, _ in self.no_text)
        if not self.unexplained:
            return str(known)
        return f"at least {known}, and {self.unexplained} not known" if self.no_text else "not known"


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
    no_text: dict[str, list[NoText]] = {}
    for message in _messages(worker_log):
        if (line := _STAGE_LINE.fullmatch(message)) is not None:
            stages.setdefault(line["job"], []).append(line["stage"])
        elif (line := _NO_TEXT_LINE.fullmatch(message)) is not None:
            no_text.setdefault(line["job"], []).append((line["status"], line["http"]))
    cuts = [
        _recorded(
            one, finished.get(one["cut_job"]), stages.get(one["cut_job"], []), no_text.get(one["cut_job"], [])
        )
        for one in students
    ]
    return cuts, len(requested) - len(students)


def _recorded(
    asked: dict[str, Any], ended: dict[str, Any] | None, stages: Sequence[str], no_text: Sequence[NoText]
) -> RecordedCut:
    tried, without_text = _articles(stages)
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
        no_text=tuple(no_text),
    )


def _with_http(lines: Sequence[NoText]) -> str:
    """How many, and the HTTP statuses among them: `2 (HTTP 403, 451)`."""
    statuses = ", ".join(sorted({http for _, http in lines}))
    return f"{len(lines)} (HTTP {statuses})" if lines else "0"


def _why_no_text(cuts: Sequence[RecordedCut]) -> list[str]:
    """What the worker said of the articles that gave no text, for the lines under the table."""
    said = [line for cut in cuts for line in cut.no_text]
    unexplained = sum(cut.unexplained for cut in cuts)
    if unexplained and not said:
        return [
            f"Refused to the worker's address: not known. The worker says of none of the {unexplained} why "
            "it gave no text, as one from before v1-e42-t05's log line does not."
        ]
    refused = [line for line in said if line[0] == REFUSED]
    lines = [
        f"Refused to the worker's address: {'at least ' if unexplained else ''}{_with_http(refused)}, "
        f"counting the articles whose status is {REFUSED}. A site that refuses every program looks the same "
        "as one that refuses this address. One that refuses its robots.txt is not among them: it is "
        "ROBOTS_DISALLOWED."
    ]
    others = sorted({status for status, _ in said} - {REFUSED})
    if others:
        counts = ", ".join(
            f"{code} {_with_http([line for line in said if line[0] == code])}" for code in others
        )
        lines.append(f"No text for another reason: {counts}.")
    if unexplained:
        lines.append(f"Reason not known: {unexplained}, of which the worker wrote nothing.")
    return lines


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
            f"| {cut.articles_without_text} | {cut.refused} |"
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
        f"{sum(cut.articles_without_text for cut in cuts)}.",
        *_why_no_text(cuts),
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
    """What a run is held to, from the limits in the code."""
    return (
        f"These are real cuts. Together they are held to {usd(DEV_CAPS.account_day_microusd)}: a cut "
        f"starts only while its whole {usd(RESERVED_MICROUSD)} still fits in the account's "
        f"{usd(DEV_CAPS.account_day_microusd)} a day. One call could pass that, once, by using more than its "
        f"measured bound. {DEV_CAPS.account_day_cuts} cuts cost about "
        f"${DEV_CAPS.account_day_cuts * 0.07:.2f} to ${DEV_CAPS.account_day_cuts * ADR_COST_PER_JOB_USD:.2f}."
    )


def still_open(cuts: int) -> str:
    """Why the day's limit was not seen, with each kind of cut that leaves a place in the day."""
    return (
        f"{cuts} cuts were asked for and the form is still open. A joined card, a cut that failed at no "
        "cost, and a cut with no card that reached its own spending limit, are given back"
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
