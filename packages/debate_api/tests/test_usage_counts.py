"""How the site is used: which answer counts what, that counting changes no answer, and the coach's page
(`v1-e42-t30`).

How long a page waits for a count, and when counting pauses, are
`packages/debate_core/tests/application/tub/test_usage_counting.py`'s. Which days and debaters the page has
is `test_usage_page.py`'s beside it, and who is let in is `test_coach_cut_pages.py`'s. Every name and number
is made up.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import date, timedelta
from typing import Any, Final

import pytest

from debate_api.cookies import SESSION_COOKIE
from debate_api.state import UsageServices
from debate_core.application.tub import usage_counting
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import UsageCount
from debate_core.application.tub.usage_counting import UsageCounting
from debate_core.application.tub.usage_page import SiteUsage
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

from .test_coach_cut_pages import USAGE, main_of, rows, verified, words
from .test_cut_job_routes import SENTENCE as CUT_SENTENCE
from .test_cut_job_routes import OpenCutting, as_answered

DEBATER: Final = "debater.one"
ZEPHYR: Final = "/search?q=zephyr&event=LD"
SECTION: Final = (
    "How the site is used Sign-ins and searches, and cards opened, added to the cart, copied and downloaded."
)
TOP: Final = (
    "The last 30 days. This page shows counts, not which cards or what anyone searched for. Opening the same "
    "card twice counts twice. A debater who hasn't signed in for 90 days is not listed."
)
TOLD: Final = (
    "Your coach can see how often you sign in and search, and how many cards you open, add to the cart, copy "
    "and download. Your coach sees the counts here, not which cards or what you searched for."
)


def count_use_of(world: Any) -> InMemoryUsageCounts:
    """Give `world`'s services counts in memory. The app made next counts in them."""
    store = InMemoryUsageCounts()
    world.services = replace(
        world.services,
        usage=UsageServices(
            counting=UsageCounting(store=store, clock=world.clock),
            page=SiteUsage(counts=store, audit=world.audit, clock=world.clock),
        ),
    )
    return store


class Site:
    """Every page of the tub over the fakes, cutting included, with its counts in memory."""

    def __init__(self, world: Any, *, counted: bool = True) -> None:
        self.world = world
        self.store = count_use_of(world) if counted else InMemoryUsageCounts()
        self.cutting = OpenCutting(world)
        self.session: Session = self.cutting.student(DEBATER)
        self.cut = self.cutting.submitted(self.session)
        self.cutting.end(self.cut, card=verified())

    @property
    def today(self) -> date:
        return self.world.clock().date()

    def counts(self) -> dict[str, int]:
        return {one.value: number for each in self.store.by_day.values() for one, number in each.items()}

    def get(self, path: str, **headers: str) -> Any:
        return self.world.browser.get(path, headers=headers)

    def sign_in(self, username: str = DEBATER, path: str = "/") -> Any:
        """The whole sign-in, from a browser that is signed out. A new session comes of it, or none yet."""
        self.world.browser.cookies.clear()
        answer = self.world.sign_in(username, path)
        self.session = self.world.session_cookie() or self.session
        return answer

    def link(self, path: str, words_of_the_link: str) -> str:
        """The address of a link on a page."""
        [found] = re.findall(rf'<a href="([^"]*)"[^>]*>{words_of_the_link}</a>', self.get(path).text)
        return str(found).replace("&amp;", "&")

    def cart_added(self, body: dict[str, str] | None = None) -> Any:
        return self.world.post("/cart/added", body, csrf_token=self.session.csrf_token)


@pytest.fixture
def site(every_surface_world: Any, monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    """With waits so long that a busy machine never gives up on a count."""
    monkeypatch.setattr(usage_counting, "PAGE_WAIT", 30.0)
    monkeypatch.setattr(usage_counting, "SIGN_IN_WAIT", 30.0)
    made = Site(every_surface_world)
    yield made
    made.store.go_on.set()


# ------------------------------------------------------------------------------------------------
# What counts
# ------------------------------------------------------------------------------------------------


def set_up_the_authenticator(site: Site) -> Any:
    world = site.world
    world.login.add_account("debater.new", "student", has_authenticator=False)
    page = site.sign_in("debater.new").headers["location"]
    token = re.search(r'name="tub-csrf" content="([^"]+)"', site.get(page).text)
    assert token is not None and site.store.calls == [], "no sign-in before the authenticator is set up"
    return world.post(page, {"code": world.good_authenticator_code}, csrf_token=token.group(1))


def follow(link: str, *, after: Callable[[Site], str]) -> Callable[[Site], Any]:
    """Follow the link of these words on the page that `after` gives, and count that request alone."""

    def act(site: Site) -> Any:
        address = site.link(after(site), link)
        site.store.by_day.clear()
        site.store.calls.clear()
        return site.get(address)

    return act


def second_page(site: Site) -> str:
    return site.link(ZEPHYR, "Next results")


def a_card_of_the_first_page(site: Site) -> str:
    opened = re.search(r'<h3 class="result-tag"><a href="([^"]+)">', site.get(ZEPHYR).text)
    assert opened is not None
    return opened.group(1).replace("&amp;", "&")


def card(name: str, end: str = "") -> Callable[[Site], Any]:
    return lambda site: site.get(site.world.card_path(name) + end)


SEARCHED, OPENED, COPIED = {"searches": 1}, {"cards_opened": 1}, {"copied": 1}
SIGNED_IN = {"sign_ins": 1}

WHAT_COUNTS: Final[dict[str, tuple[Callable[[Site], Any], int, dict[str, int], int]]] = {
    "a sign-in": (lambda site: site.sign_in(), 303, SIGNED_IN, 3),
    "a first sign-in, with the authenticator": (set_up_the_authenticator, 200, SIGNED_IN, 3),
    "the search page, before a search": (lambda site: site.get("/"), 200, {}, 0),
    "a search": (lambda site: site.get(ZEPHYR), 200, SEARCHED, 2),
    "a search loaded again": (lambda site: [site.get(ZEPHYR), site.get(ZEPHYR)][1], 200, {"searches": 2}, 4),
    "a changed filter": (
        lambda site: [site.get(ZEPHYR), site.get(f"{ZEPHYR}&side=NEG")][1],
        200,
        {"searches": 2},
        4,
    ),
    "a search that finds nothing": (lambda site: site.get("/search?q=quokka"), 200, SEARCHED, 2),
    "a search with no words in it": (lambda site: site.get("/search?q=..."), 200, {}, 0),
    "the next page of results": (
        lambda site: [site.get(ZEPHYR), site.get(site.link(ZEPHYR, "Next results"))][1],
        200,
        {"searches": 2},
        4,
    ),
    "First page": (follow("First page", after=second_page), 200, {}, 0),
    "Back to results": (follow("Back to results", after=a_card_of_the_first_page), 200, {}, 0),
    "a page the browser fetched ahead": (
        lambda site: site.get(ZEPHYR, **{"Sec-Purpose": "prefetch;prerender"}),
        200,
        {},
        0,
    ),
    "a card, from a link": (card("featured"), 200, OPENED, 2),
    "a card that is not there": (lambda site: site.get(f"/cards/hsld26/{'0' * 64}"), 404, {}, 0),
    "a card's copy": (card("featured", "/copy"), 200, COPIED, 2),
    "a card added to the cart": (Site.cart_added, 204, {"added_to_cart": 1}, 2),
    "a cart request that names a card": (lambda site: site.cart_added({"card": "x"}), 400, {}, 0),
    "a download of two cards": (
        lambda site: site.world.download("download", "camp download"),
        200,
        {"downloaded": 2},
        2,
    ),
    "a refused download": (lambda site: site.world.download("download", "picture"), 409, {}, 0),
    "a cut's page": (lambda site: site.get(f"/cut/{site.cut}"), 200, {}, 0),
    "a cut's copy": (lambda site: site.get(f"/cut/{site.cut}/copy"), 200, COPIED, 2),
    "a cut's download": (lambda site: site.get(f"/cut/{site.cut}/card.docx"), 200, {"downloaded": 1}, 2),
    "a landscape page": (lambda site: site.get("/landscape/synthpolicy26"), 200, {}, 0),
}


@pytest.mark.parametrize(("act", "status", "counts", "writes"), WHAT_COUNTS.values(), ids=WHAT_COUNTS)
def test_what_an_action_counts_and_how_many_writes_it_makes(
    site: Site, act: Callable[[Site], Any], status: int, counts: dict[str, int], writes: int
) -> None:
    answer = act(site)

    assert (answer.status_code, site.counts(), len(site.store.calls)) == (status, counts, writes)


def everything(site: Site) -> list[tuple[int, bytes, dict[str, str]]]:
    """Each action of a debater but the sign-in, whose address is new each time, and what was answered."""
    world, answers = site.world, []
    for answer in (
        site.get(ZEPHYR),
        site.get(world.card_path("download")),
        site.get(world.card_path("download") + "/copy"),
        site.cart_added(),
        world.download("download"),
        site.get(f"/cut/{site.cut}/copy"),
        site.get(f"/cut/{site.cut}/card.docx"),
    ):
        answers.append(as_answered(answer))
    return answers


@pytest.mark.parametrize("broken", ["it-refuses", "it-hangs"])
def test_when_the_counts_cannot_be_written_every_answer_is_the_same(
    site: Site, monkeypatch: pytest.MonkeyPatch, broken: str
) -> None:
    counted = everything(site)
    assert [status for status, _, _ in counted] == [200, 200, 200, 204, 200, 200, 200]
    assert sum(site.counts().values()) == 7

    if broken == "it-refuses":
        site.store.failing = {"count_day"}
    else:
        monkeypatch.setattr(usage_counting, "PAGE_WAIT", 0.01)
        monkeypatch.setattr(usage_counting, "SIGN_IN_WAIT", 0.01)
        site.store.go_on.clear()
    assert everything(site) == counted
    assert site.sign_in(DEBATER, "/account").headers["location"] == "/account"
    assert sum(site.counts().values()) == 7


def test_nothing_a_debater_does_puts_a_card_or_a_search_in_the_counts_the_audit_or_the_log(
    site: Site, caplog: pytest.LogCaptureFixture
) -> None:
    """The audit's records are the ones it had before anything was counted."""
    caplog.set_level(logging.DEBUG)
    site.world.audit.records.clear()
    site.sign_in()
    everything(site)
    site.store.failing = {"count_day"}
    site.get(ZEPHYR)

    recorded = Counter(record.action.value for record in site.world.audit.records)
    assert recorded == {
        "searched": 2,
        "card-viewed": 1,
        "card-copied": 1,
        "cards-downloaded": 1,
        "cut-copied": 1,
        "cut-downloaded": 1,
    }
    store = site.store
    kept = repr((store.by_day, store.by_month))
    logged = "\n".join(one.getMessage() for one in caplog.records if one.name.startswith("debate"))
    assert "a usage count was not written" in logged
    account = site.session.subject
    for said in (
        "zephyr",
        site.world.source_card("download").tag,
        site.world.card_reference("download"),
        CUT_SENTENCE,
        site.cut,
        DEBATER,
    ):
        assert said not in kept + logged, said
    assert account not in logged
    assert [one.username for one in store.by_account.values()] == [DEBATER]
    assert DEBATER not in repr(store.by_account), "nor in the repr a log might get"


def test_the_carts_answer_leaves_the_browser_signed_out_if_it_comes_after_sign_out(site: Site) -> None:
    """It is not waited for, so it may arrive last: a session cookie on it would undo the sign-out."""
    assert SESSION_COOKIE in site.get("/account").headers.get("set-cookie", "")
    assert "set-cookie" not in site.cart_added().headers


# ------------------------------------------------------------------------------------------------
# The coach's page
# ------------------------------------------------------------------------------------------------


def test_the_page_has_a_row_for_each_debater_and_the_teams_months(site: Site) -> None:
    for days_ago, username, searches in ((40, "zed", 50), (3, "zed", 1200), (0, "abe", 2)):
        day = site.today - timedelta(days=days_ago)
        site.store.signed_in(username, f"debater.{username}", day)
        for what, by in ((UsageCount.SIGN_INS, 1), (UsageCount.SEARCHES, searches), (UsageCount.COPIED, 3)):
            site.store.count_day(username, day, what, by)
            site.store.count_month(day, what, by)
    site.store.calls.clear()
    site.world.audit.records.clear()

    page = main_of(site.cutting, USAGE)

    assert site.store.calls == ["debaters", "days", "months"], "three reads"
    [record] = site.world.audit.records
    assert record.action.value == "usage-counts-viewed"
    names = ["Searches", "Cards opened", "Added to the cart", "Copied", "Downloaded"]
    last = [f"{day:%b} {day.day}" for day in (site.today, site.today - timedelta(days=3))]
    months = sorted({(site.today - timedelta(days=ago)).replace(day=1) for ago in (40, 3, 0)}, reverse=True)
    assert rows(page)[:4] == [
        ["Debater", "Sign-ins", "Last sign-in", *names],
        ["debater.abe", "1", last[0], "2", "0", "0", "3", "0"],
        ["debater.zed", "1", last[1], "1,200", "0", "0", "3", "0"],
        ["Month", "Sign-ins", *names],
    ]
    assert [row[0] for row in rows(page)[4:]] == [f"{month:%B %Y}" for month in months]
    assert sum(int(row[2].replace(",", "")) for row in rows(page)[4:]) == 1252
    assert words(page.split("<table", 1)[0]) == f"Back to Coach How the site is used {TOP}"


def test_in_its_first_month_the_page_says_when_counting_started_and_with_no_debater_it_says_so(
    site: Site,
) -> None:
    head = f"Back to Coach How the site is used {TOP}"
    assert words(main_of(site.cutting, USAGE)) == f"{head} No debater to list."

    site.sign_in()
    started = site.today
    site.world.clock.advance(timedelta(days=5))

    page = words(main_of(site.cutting, USAGE).split("<table", 1)[0])
    assert page == f"{head} Counting started {started:%B} {started.day}, {started.year}."


@pytest.mark.parametrize("broken", ["audit", "table"])
def test_the_page_is_not_sent_when_the_counts_or_its_record_cannot_be_reached(
    site: Site, broken: str
) -> None:
    site.sign_in()
    site.cutting.coach()
    site.world.audit.failing = broken == "audit"
    site.store.failing = {"days"} if broken == "table" else set()

    page = main_of(site.cutting, USAGE, 503)

    said = "How the site is used The counts can't be opened right now. Try again in a minute."
    assert words(page).startswith(said) and DEBATER not in page


@pytest.mark.parametrize("counted", [True, False], ids=["counting", "no-table"])
def test_the_section_and_the_debaters_sentence_are_there_only_while_the_function_counts(
    every_surface_world: Any, counted: bool
) -> None:
    site = Site(every_surface_world, counted=counted)

    for path in ("/", ZEPHYR, "/account"):
        assert words(site.get(path).text).count(TOLD) == counted, path
    assert site.cart_added().status_code == 204

    landing = main_of(site.cutting, "/coach")
    assert (SECTION in words(landing), f'href="{USAGE}"' in landing) == (counted, counted)
    assert site.get(USAGE).status_code == (200 if counted else 404)
    for path in ("/", "/account"):
        assert TOLD not in words(site.get(path).text), "a coach's own use is not counted"
