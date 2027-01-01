"""The box that asks a debater to review the site, and the coach's list of reviews (`v1-e42-t32`).

Which day a debater is asked on, and that a slow or failed look asks nobody, are
`packages/debate_core/tests/application/tub/test_reviews.py`'s, and the keyboard is the browser tests'. Who is
let in is `test_coach_cut_pages.py`'s. Every name and review is made up; the sentences are the coach's of
2026-12-28.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Any, Final

import pytest

from debate_api.app import create_app
from debate_api.state import ReviewServices
from debate_core.application.tub.review_asking import ReviewAsking
from debate_core.application.tub.review_pages import CoachsReviews, ReviewAnswering
from debate_core.application.tub.usage import UsageCount
from debate_core.testing.fakes.reviews import InMemoryReviews
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

from .test_coach_cut_pages import REQUESTS, REVIEWS, words
from .test_cut_job_routes import as_answered
from .test_feature_requests import DEBATER, OTHER_DEBATER, PLANTED
from .test_feature_requests import Site as SiteWithRequests

REVIEW, NOT_NOW, SENT = "/review", "/review/not-now", "/review/sent"
BOX: Final = (
    "How is this site working for you? Has it helped you prepare in the last month? A lot Some A little "
    "Not at all What should we fix or add first? (optional) Don't type anyone's name. Your coach reads the "
    "answers and can see that they came from you. Send Not now"
)
THANKS: Final = "Thank you. Your coach will read this."
NOT_SENT: Final = "Your review wasn't sent. Try again in a minute."
NOT_OPEN: Final = "The requests and reviews can't be opened right now. Try again in a minute."


def ask_for_reviews_in(world: Any) -> tuple[InMemoryReviews, InMemoryUsageCounts]:
    """Give `world`'s services reviews in memory, and the days of use they go by. The app made next asks."""
    store, days = InMemoryReviews(), InMemoryUsageCounts()
    world.services = replace(
        world.services,
        reviews=ReviewServices(
            asking=ReviewAsking(store=store, days=days, clock=world.clock),
            answering=ReviewAnswering(store=store, clock=world.clock),
            coachs=CoachsReviews(store=store, audit=world.audit, clock=world.clock),
        ),
    )
    return store, days


class Site(SiteWithRequests):
    """The tub over the fakes, with its requests and reviews in memory."""

    def __init__(self, world: Any) -> None:
        super().__init__(world)
        self.reviews, self.days = ask_for_reviews_in(world)
        world.app = create_app(world.services)
        world.browser = world.new_browser()

    def has_used_it(self, username: str = DEBATER) -> None:
        """On three days, the last of them today."""
        for back in range(3):
            day = self.world.clock().date() - timedelta(days=back)
            self.days.count_day(self.as_(username).subject, day, UsageCount.SEARCHES, 1)

    def asking(self, username: str = DEBATER) -> str:
        """The box's hidden id, from a search page that has the box."""
        self.has_used_it(username)
        found = set(re.findall(r'name="asking" value="([0-9a-f]{32})"', self.main("/", username)))
        assert len(found) == 1, found
        return str(found.pop())

    def answer(self, helped: str = "some", typed: str = "", username: str = DEBATER) -> Any:
        return self.post(REVIEW, username, asking=self.asking(username), helped=helped, words=typed)

    def reviewed(self, helped: str = "some", typed: str = "", username: str = DEBATER) -> str:
        """The key of a review that was just sent, a minute after the one before."""
        self.world.clock.advance(timedelta(minutes=1))
        assert self.answer(helped, typed, username).json() == {"message": THANKS, "sent": True}
        return max(self.reviews.kept)


@pytest.fixture
def site(every_surface_world: Any) -> Site:
    return Site(every_surface_world)


# ------------------------------------------------------------------------------------------------
# The box
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("page", ["/", "/search?q=zephyr"])
def test_the_box_is_the_last_thing_on_one_search_page_in_the_coachs_words(site: Site, page: str) -> None:
    site.has_used_it()

    first, second = site.main(page, DEBATER), site.main(page, DEBATER)

    assert words(first) == f"{words(second)} {BOX}"
    assert "autofocus" not in first and "<dialog" not in first


def test_no_other_page_has_the_box_or_uses_up_the_asking(site: Site) -> None:
    site.has_used_it()
    opened = [
        *("/account", "/feature-request", "/landscape", "/cards/hsld26/" + "0" * 64, "/no-such-page"),
        *("/search?q=zephyr&event=chess", "/search?q=zephyr&cursor=stale", "/coach"),
    ]
    for path in opened:
        assert "data-tub-review" not in site.get(path, DEBATER).text
    ahead = site.world.browser.get("/", headers={"sec-purpose": "prefetch;prerender"})
    assert "data-tub-review" not in ahead.text
    assert site.reviews.calls == []

    assert site.asking()


def test_an_answer_or_not_now_waits_thirty_days_in_every_browser(site: Site) -> None:
    for act in (
        lambda asking: site.post(REVIEW, DEBATER, asking=asking, helped="a-lot"),
        lambda asking: site.post(NOT_NOW, DEBATER, asking=asking),
    ):
        asking = site.asking()
        site.world.clock.advance(timedelta(hours=1))
        assert act(asking).status_code == 200
        for wait in (timedelta(0), timedelta(days=30, minutes=-1)):
            site.world.clock.advance(wait)
            site.world.browser = site.world.new_browser()
            assert "data-tub-review" not in site.main("/", DEBATER)
        site.world.clock.advance(timedelta(minutes=1))


PLAIN: Final = {"sec-fetch-site": "same-origin"}
"""What a browser sends with a plain form of the site's own page."""


def test_without_javascript_the_box_is_answered_or_refused_and_has_no_field_for_words(site: Site) -> None:
    """Its forms are plain ones, and a browser sends neither a hidden nor a disabled field."""
    site.has_used_it()
    page = site.main("/", DEBATER)
    asking = str(re.findall(r'name="asking" value="([0-9a-f]{32})"', page)[0])
    assert re.findall(r'<form [^>]*method="(\w+)" action="(/review[^"]*)"', page) == [
        ("get", REVIEW),
        ("get", NOT_NOW),
    ]
    assert re.search(r"<div [^>]*hidden>\s*<label for=\"review-words\">", page)
    assert re.search(r"<textarea [^>]*disabled></textarea>", page)

    put_off = site.get(f"{NOT_NOW}?asking={asking}", DEBATER, **PLAIN)
    assert (put_off.status_code, put_off.headers["location"]) == (303, "/")
    assert site.reviews.calls[-1] == "not_now"
    sent = site.get(f"{REVIEW}?asking={asking}&helped=a-little", DEBATER, **PLAIN)
    assert (sent.status_code, sent.headers["location"]) == (303, SENT)
    [kept] = site.reviews.kept.values()
    assert (kept.username, kept.helped.words, kept.words) == (DEBATER, "A little", "")
    assert words(site.main(SENT, DEBATER)) == f"How is this site working for you? {THANKS} Back to the search"


@pytest.mark.parametrize(
    ("change", "headers"),
    [
        ("&words=quillwort", PLAIN),
        ("&helped=very", PLAIN),
        ("", {"sec-fetch-site": "cross-site"}),
        ("", {}),
    ],
    ids=["with-words", "no-such-answer", "from-another-site", "an-address-typed-in"],
)
def test_an_address_that_no_box_sends_keeps_no_review(
    site: Site, change: str, headers: dict[str, str]
) -> None:
    asking = site.asking()

    answer = site.get(f"{REVIEW}?asking={asking}&helped=some{change}", DEBATER, **headers)

    assert answer.status_code == 400 and NOT_SENT in words(answer.text)
    assert "quillwort" not in answer.text and site.reviews.kept == {}


def test_a_coach_is_never_asked_and_sends_nothing(site: Site) -> None:
    site.has_used_it("the.coach")
    unknown = as_answered(site.get("/no-such-page"))

    assert "data-tub-review" not in site.main("/")
    for path in (SENT, REVIEW, NOT_NOW):
        assert as_answered(site.get(path)) == unknown
    for path in (REVIEW, NOT_NOW):
        assert site.post(path, asking="0" * 32, helped="some").status_code == 404
    assert site.reviews.calls == []


def test_before_its_apply_the_site_asks_nobody_and_says_nothing_of_reviews(auth_world: Any) -> None:
    site = SiteWithRequests(auth_world)
    for username in (DEBATER, "the.coach"):
        unknown = as_answered(site.get("/no-such-page", username))
        assert as_answered(site.get(SENT, username)) == unknown
        assert site.post(REVIEW, username, asking="0" * 32, helped="some").status_code == 404
        assert "data-tub-review" not in site.main("/", username)
    assert site.post(f"{REVIEWS}/20261230T180503250000Z-{1:032x}/delete").status_code == 404
    assert site.get(f"{REQUESTS}?reviews_before=20261230T180503250000Z-{1:032x}").status_code == 404
    assert "eview" not in site.main("/coach") + site.main(REQUESTS)


@pytest.mark.parametrize(
    ("change", "broken", "status"),
    [
        ({"helped": ""}, False, 400),
        ({"helped": "very"}, False, 400),
        ({"asking": "0" * 32}, False, 400),
        ({"words": "a" * 2001}, False, 400),
        ({"words": "€" * 40_000}, False, 400),
        ({}, True, 503),
    ],
    ids=["no-answer", "no-such-answer", "another-asking", "too-long", "far-too-long", "the-table-is-down"],
)
def test_a_review_that_is_not_kept_says_so(
    site: Site, change: dict[str, str], broken: bool, status: int
) -> None:
    form = {"asking": site.asking(), "helped": "some", "words": ""} | change
    site.reviews.failing = {"send"} if broken else set()

    answer = site.post(REVIEW, DEBATER, **form)

    assert (answer.status_code, answer.json(), site.reviews.kept) == (status, {"message": NOT_SENT}, {})


def test_a_debater_answers_only_the_box_of_their_own(site: Site) -> None:
    asking = site.asking()

    assert site.post(REVIEW, OTHER_DEBATER, asking=asking, helped="some").status_code == 400
    assert site.reviews.kept == {}


# ------------------------------------------------------------------------------------------------
# The coach's list
# ------------------------------------------------------------------------------------------------


def test_the_coach_reads_the_reviews_under_the_requests_and_deletes_one(site: Site) -> None:
    assert words(site.main("/coach")).endswith(
        "Requests and reviews What debaters asked for, and what they think of the site."
    )
    empty = "Back to Coach Requests and reviews Requests No requests yet. Reviews No reviews yet."
    assert words(site.main(REQUESTS)) == empty
    older, newer = site.reviewed("a-lot"), site.reviewed("not-at-all", "A dark page\r\n", OTHER_DEBATER)
    site.world.audit.records.clear()

    # The world's clock starts at 9:00 on November 2 in Chicago.
    question = "Has it helped you prepare in the last month?"
    listed = (
        f"{question} Not at all What should we fix or add first? A dark page debater.two · Nov 2, 9:02 AM "
        f"Delete {question} A lot debater.one · Nov 2, 9:01 AM Delete"
    )
    assert words(site.main(REQUESTS)) == empty.replace("No reviews yet.", listed)
    confirm = "Delete this review? You can&#39;t bring it back."
    assert site.main(REQUESTS).count(f'data-tub-confirm="{confirm}"') == 2

    assert site.post(f"{REVIEWS}/{newer}/delete").json() == {"location": REQUESTS}
    assert "dark" not in site.main(REQUESTS) and list(site.reviews.kept) == [older]
    for gone in (newer, "not-a-key"):
        assert site.post(f"{REVIEWS}/{gone}/delete").status_code == 404
    deleted = [one for one in site.world.audit.records if one.review is not None]
    assert [(one.action.value, one.review) for one in deleted] == [("review-deleted", newer[-32:])]


def test_each_list_links_to_its_own_older_page(site: Site) -> None:
    for number in range(51):
        site.reviewed(typed=f"Word {number:02}", username=f"debater.r{number}")
    site.sent("An idea")

    first = site.main(REQUESTS)
    [older] = re.findall(rf'<a href="({REQUESTS}\?reviews_before=[^"]+)">Older reviews</a>', first)
    second = site.main(older)

    shown = [re.findall(r"Word ([0-9]{2})", page) for page in (first, second)]
    assert shown == [[f"{number:02}" for number in range(50, 0, -1)], ["00"]]
    assert "An idea" in first and "An idea" not in second and "Older reviews" not in second
    key = older.partition("=")[2]
    assert "Word" not in site.main(f"{REQUESTS}?before={key}"), "older requests come without the reviews"
    for none in ("reviews_before=last-week", f"before={key}&reviews_before={key}"):
        assert site.get(f"{REQUESTS}?{none}").status_code == 404


@pytest.mark.parametrize("broken", ["table", "audit"])
def test_what_cannot_be_read_or_recorded_is_not_shown_or_deleted(site: Site, broken: str) -> None:
    key = site.reviewed(typed="A made-up idea")
    kept = dict(site.reviews.kept)
    site.world.audit.failing = broken == "audit"
    site.reviews.failing = {"newest", "delete"} if broken == "table" else set()

    page, deletion = site.get(REQUESTS), site.post(f"{REVIEWS}/{key}/delete")

    assert NOT_OPEN in words(page.text) and "idea" not in page.text
    assert deletion.json() == {"message": NOT_OPEN}
    assert (page.status_code, deletion.status_code, site.reviews.kept) == (503, 503, kept)


def test_a_debater_reads_and_deletes_no_review_not_even_their_own(site: Site) -> None:
    key = site.reviewed(typed="Mine is a quillwort")
    kept = dict(site.reviews.kept)

    for answer in (site.get(REQUESTS, DEBATER), site.post(f"{REVIEWS}/{key}/delete", DEBATER)):
        assert answer.status_code == 403 and "quillwort" not in answer.text
    for path in ("/", SENT, "/account"):
        assert "quillwort" not in site.get(path, DEBATER).text
    assert site.reviews.kept == kept


# ------------------------------------------------------------------------------------------------
# The words
# ------------------------------------------------------------------------------------------------


def test_a_reviews_words_are_escaped_for_the_coach_and_are_in_no_log_record_error_or_address(
    site: Site, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    asking, answers = site.asking(), list[Any]()
    session = site.as_(DEBATER)

    def did(act: Callable[[], Any]) -> Any:
        answers.append(act())
        return answers[-1]

    def sends(typed: str = PLANTED) -> Any:
        return site.post(REVIEW, DEBATER, asking=asking, helped="some", words=typed)

    site.reviews.failing = {"send", "not_now"}
    did(sends)
    did(lambda: site.post(NOT_NOW, DEBATER, asking=asking))
    site.reviews.failing = set()
    did(lambda: sends(PLANTED * 40))
    did(sends)
    [key] = site.reviews.kept
    listed = did(lambda: site.get(REQUESTS)).text
    assert "&lt;script&gt;alert(&#34;quillwort&#34;)&lt;/script&gt; &lt;b&gt;Rowan Sample&lt;/b&gt;" in listed
    assert listed.count("quillwort") == listed.count("Rowan") == 1, "in its own line and nowhere else"
    site.reviews.failing = {"newest", "delete"}
    did(lambda: site.get(REQUESTS))
    did(lambda: site.post(f"{REVIEWS}/{key}/delete"))
    site.reviews.failing = set()
    did(lambda: site.post(f"{REVIEWS}/{key}/delete"))

    others = "".join(one.text + str(one.headers) for one in answers if one.text != listed)
    addresses = "\n".join(str(one.request.url) for one in answers)
    logged = "\n".join(str(vars(one)) for one in caplog.records if one.name.startswith("debate"))
    recorded = [one.to_json() for one in site.world.audit.records]
    assert "a review was not sent" in logged and "a Not now was not kept" in logged
    assert any("review-deleted" in one for one in recorded)
    for private in ("quillwort", "Rowan", "Sample", "script&gt;"):
        assert private not in others + logged + "".join(recorded) + addresses, private
    for who in (DEBATER, session.subject):
        assert who not in logged + addresses + "".join(one for one in recorded if "review" in one), who
