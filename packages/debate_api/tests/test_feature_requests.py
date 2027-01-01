"""A debater's feature request, from the form to the coach's list (`v1-e42-t31`).

What a request may hold, the fifty on a page and the year are
`packages/debate_core/tests/application/tub/test_feature_requests.py`'s, and two sends at once are the
table's own test's. Every name and request is made up, and the sentences are the coach's of 2026-12-30.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import replace
from datetime import timedelta
from typing import Any, Final, cast
from urllib.parse import quote_plus

import pytest

from debate_api.app import create_app
from debate_api.state import RequestServices
from debate_core.application.tub.request_pages import CoachsRequests, RequestSending
from debate_core.application.tub.sessions import Session
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests

from .test_coach_cut_pages import REQUESTS, words
from .test_cut_job_routes import as_answered

FORM: Final = "/feature-request"
SENT: Final = "/feature-request/sent"
DEBATER, OTHER_DEBATER = "debater.one", "debater.two"
FORM_WORDS: Final = (
    "Request a feature What would you like this site to do? Don't type anyone's name or paste a card. Your "
    "coach reads every request and can see that it came from you. Your coach may post the idea, without your "
    "name, on the public page where work on this site is tracked. Send to your coach"
)
NOT_OPEN: Final = "The requests can't be opened right now. Try again in a minute."


def take_requests_in(world: Any) -> InMemoryFeatureRequests:
    """Give `world`'s services feature requests in memory. The app made next takes them."""
    store = InMemoryFeatureRequests()
    world.services = replace(
        world.services,
        requests=RequestServices(
            sending=RequestSending(store=store, clock=world.clock),
            coachs=CoachsRequests(store=store, audit=world.audit, clock=world.clock),
        ),
    )
    return store


class Site:
    """The tub over the fakes, with its requests in memory."""

    def __init__(self, world: Any) -> None:
        self.world, self.store = world, take_requests_in(world)
        world.app = create_app(world.services)
        world.browser = world.new_browser()

    def as_(self, username: str) -> Session:
        """That account's session, now in the browser."""
        role = "coach" if username == "the.coach" else "student"
        if username not in self.world.login.accounts:
            self.world.login.add_account(username, role)
        return cast(Session, self.world.use_session(self.world.session_for(username)))

    def get(self, path: str, username: str = "the.coach", **headers: str) -> Any:
        self.as_(username)
        return self.world.browser.get(path, headers=headers)

    def main(self, path: str, username: str = "the.coach") -> str:
        answer = self.get(path, username)
        assert answer.status_code == 200, answer.text
        return str(answer.text).split('<main id="main">', 1)[1].split("</main>", 1)[0]

    def post(self, path: str, username: str = "the.coach", **fields: str) -> Any:
        encoded = {name: quote_plus(value) for name, value in fields.items()}
        return self.world.post(path, encoded, csrf_token=self.as_(username).csrf_token)

    def token(self, username: str = DEBATER) -> str:
        """The hidden one of a form that was just opened."""
        [token] = re.findall(r'name="token" value="([^"]+)"', self.main(FORM, username))
        return str(token)

    def send(self, typed: str, username: str = DEBATER, token: str | None = None) -> Any:
        return self.post(FORM, username, token=token or self.token(username), request=typed)

    def sent(self, typed: str, username: str = DEBATER) -> str:
        """The key of a request that was just sent, a minute after the one before."""
        self.world.clock.advance(timedelta(minutes=1))
        assert self.send(typed, username).json() == {"location": SENT}
        return max(self.store.kept)


@pytest.fixture
def site(auth_world: Any) -> Site:
    return Site(auth_world)


# ------------------------------------------------------------------------------------------------
# Who
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("which", ["the-list", "an-older-page", "mark-as-done", "delete"])
@pytest.mark.parametrize("whose", [DEBATER, OTHER_DEBATER], ids=["their-own", "anothers"])
def test_a_debater_opens_no_list_and_acts_on_no_request_not_even_their_own(
    site: Site, which: str, whose: str
) -> None:
    key = site.sent("A made-up idea", whose)
    kept = dict(site.store.kept)
    site.store.calls.clear()
    site.world.audit.records.clear()

    answer = {
        "the-list": lambda: site.get(REQUESTS, DEBATER),
        "an-older-page": lambda: site.get(f"{REQUESTS}?before={key}", DEBATER),
        "mark-as-done": lambda: site.post(f"{REQUESTS}/{key}/done", DEBATER),
        "delete": lambda: site.post(f"{REQUESTS}/{key}/delete", DEBATER),
    }[which]()

    assert answer.status_code == 403
    assert "For the coach only" in answer.text and "idea" not in answer.text
    assert (site.store.kept, site.store.calls, site.world.audit.records) == (kept, [], [])


def test_no_page_of_a_debaters_shows_a_request_theirs_or_anothers(site: Site) -> None:
    site.sent("Mine is a quillwort", DEBATER)
    site.sent("Theirs is a quillwort", OTHER_DEBATER)
    site.store.calls.clear()

    for path in ("/", FORM, SENT, "/account"):
        assert "quillwort" not in site.get(path, DEBATER).text
    assert site.store.calls == [], "and none is read"


def test_a_coach_has_no_form_and_sends_nothing(site: Site) -> None:
    unknown = as_answered(site.get("/no-such-page"))

    assert as_answered(site.get(FORM)) == as_answered(site.get(SENT)) == unknown
    assert site.post(FORM, token="a-made-up-token-1", request="An idea").status_code == 404
    assert FORM not in site.get("/account").text
    assert site.store.calls == []


def test_before_its_apply_the_site_shows_nothing_of_requests_and_has_none_of_their_pages(
    auth_world: Any,
) -> None:
    key = f"20261230T180503250000Z-{1:032x}"
    for username, role in ((DEBATER, "student"), ("the.coach", "coach")):
        auth_world.login.add_account(username, role)
        session = auth_world.use_session(auth_world.session_for(username))
        unknown = as_answered(auth_world.browser.get("/no-such-page"))
        for path in (FORM, SENT, *([REQUESTS] if role == "coach" else [])):
            assert as_answered(auth_world.browser.get(path)) == unknown
        for path in (
            FORM,
            *([f"{REQUESTS}/{key}/done", f"{REQUESTS}/{key}/delete"] if role == "coach" else []),
        ):
            assert auth_world.post(path, {}, csrf_token=session.csrf_token).status_code == 404
        for path in ("/", "/account", *(["/coach"] if role == "coach" else [])):
            page = auth_world.browser.get(path).text
            assert FORM not in page and REQUESTS not in page and "Request a feature" not in page


# ------------------------------------------------------------------------------------------------
# The debater's form
# ------------------------------------------------------------------------------------------------


def test_a_debater_goes_from_the_menu_to_the_form_and_sends_a_request(site: Site) -> None:
    menu = f'<li><a href="{FORM}">Request a feature</a></li>'
    assert menu in site.get("/", DEBATER).text
    assert menu.replace('">', '" aria-current="page">', 1) in site.get(FORM, DEBATER).text
    assert words(site.main(FORM, DEBATER)) == FORM_WORDS

    key = site.sent("Sort my cuts\r\nby topic")

    kept = site.store.kept[key]
    assert (kept.username, kept.words, kept.is_done) == (DEBATER, "Sort my cuts\nby topic", False)
    assert words(site.main(SENT, DEBATER)) == "Request a feature Sent. Your coach will read it."


def test_one_form_pressed_twice_sends_one_request_and_a_changed_one_is_another(site: Site) -> None:
    token = site.token()
    for _ in range(2):
        assert site.send("An idea", token=token).json() == {"location": SENT}
        site.world.clock.advance(timedelta(seconds=30))
    assert [one.words for one in site.store.kept.values()] == ["An idea"]

    site.send("Another idea", token=token)
    assert [one.words for one in site.store.kept.values()] == ["An idea", "Another idea"]


def test_the_sixth_of_a_day_is_refused_until_the_next_day_in_chicago(site: Site) -> None:
    """The clock starts on a Monday morning."""
    for number in range(5):
        site.sent(f"Idea {number}")

    sixth = site.send("One more")
    assert sixth.status_code == 429
    assert sixth.json() == {"message": "You've sent 5 requests today. You can send more tomorrow."}
    assert site.sent("Someone else's", OTHER_DEBATER)

    site.world.clock.advance(timedelta(days=1))
    site.sent("One more")
    assert len(site.store.kept) == 7


@pytest.mark.parametrize(
    ("typed", "broken", "status", "says"),
    [
        ("  ", False, 400, "Type your request first, in up to 2,000 characters."),
        ("a" * 2001, False, 400, "Type your request first, in up to 2,000 characters."),
        ("€" * 40_000, False, 400, "Type your request first, in up to 2,000 characters."),
        ("An idea", True, 503, "Your request wasn't sent. Try again in a minute."),
    ],
    ids=["empty", "too-long", "far-too-long", "the-table-is-down"],
)
def test_a_request_that_is_not_sent_says_why(
    site: Site, typed: str, broken: bool, status: int, says: str
) -> None:
    site.store.failing = {"send"} if broken else set()

    answer = site.send(typed)

    assert (answer.status_code, answer.json(), site.store.kept) == (status, {"message": says}, {})


# ------------------------------------------------------------------------------------------------
# The coach's list
# ------------------------------------------------------------------------------------------------


def test_the_coach_goes_to_the_list_marks_one_as_done_and_deletes_one(site: Site) -> None:
    assert words(site.main("/coach")).endswith("Requests What debaters asked for.")
    assert f'href="{REQUESTS}"' in site.main("/coach")
    assert words(site.main(REQUESTS)) == "Back to Coach Requests No requests yet."
    older, newer = site.sent("Sort by topic"), site.sent("A dark page", OTHER_DEBATER)
    site.world.audit.records.clear()

    # The world's clock starts at 9:00 on November 2 in Chicago.
    both = "Mark as done Delete"
    listed = f"A dark page debater.two · Nov 2, 9:02 AM {both} Sort by topic debater.one · Nov 2, 9:01 AM"
    assert words(site.main(REQUESTS)) == f"Back to Coach Requests {listed} {both}"
    question = "Delete this request? You can&#39;t bring it back."
    assert site.main(REQUESTS).count(f'data-tub-confirm="{question}"') == 2

    assert site.post(f"{REQUESTS}/{older}/done").json() == {"location": REQUESTS}
    assert words(site.main(REQUESTS)) == f"Back to Coach Requests {listed} Done Delete"
    assert site.post(f"{REQUESTS}/{newer}/delete").json() == {"location": REQUESTS}
    assert "dark" not in site.main(REQUESTS)
    assert list(site.store.kept) == [older]

    for gone in (newer, newer.replace("Z-", "Z"), "not-a-key"):
        assert site.post(f"{REQUESTS}/{gone}/done").status_code == 404
        assert site.post(f"{REQUESTS}/{gone}/delete").status_code == 404
    changes = [one for one in site.world.audit.records if one.action.value != "feature-requests-viewed"]
    assert [(one.action.value, one.feature_request) for one in changes] == [
        ("feature-request-marked-done", older[-32:]),
        ("feature-request-deleted", newer[-32:]),
    ]


def test_the_list_links_to_older_requests_and_an_address_of_no_request_is_no_page(site: Site) -> None:
    for number in range(52):
        site.sent(f"Idea {number:02}", f"debater.{number // 5}")

    first = site.main(REQUESTS)
    [older] = re.findall(rf'<a href="({REQUESTS}\?before=[^"]+)">Older requests</a>', first)
    second = site.main(older)

    shown = [re.findall(r"Idea ([0-9]{2})", page) for page in (first, second)]
    assert shown == [[f"{number:02}" for number in range(51, 1, -1)], ["01", "00"]]
    assert "Older requests" not in second
    assert site.get(f"{REQUESTS}?before=last-week").status_code == 404


@pytest.mark.parametrize("broken", ["table", "audit"])
@pytest.mark.parametrize("which", ["the-list", "mark-as-done", "delete"])
def test_what_cannot_be_read_or_recorded_is_not_shown_or_done(site: Site, which: str, broken: str) -> None:
    key = site.sent("A made-up idea")
    kept = dict(site.store.kept)
    if broken == "audit":
        site.world.audit.failing = True
    else:
        site.store.failing = {"newest", "mark_done", "delete"}

    if which == "the-list":
        answer = site.get(REQUESTS)
        assert NOT_OPEN in words(answer.text) and "idea" not in answer.text
    else:
        answer = site.post(f"{REQUESTS}/{key}/{'done' if which == 'mark-as-done' else 'delete'}")
        assert answer.json() == {"message": NOT_OPEN}

    assert (answer.status_code, site.store.kept) == (503, kept)


# ------------------------------------------------------------------------------------------------
# The words
# ------------------------------------------------------------------------------------------------

PLANTED: Final = '<script>alert("quillwort")</script> <b>Rowan Sample</b> </textarea> & {{ 7 * 7 }}'
"""Markup, a made-up person's name and a marker word."""


def test_a_requests_words_are_escaped_on_every_page_and_are_in_no_log_record_error_or_address(
    site: Site, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    session, answers, addresses = site.as_(DEBATER), list[Any](), list[str]()

    def did(act: Callable[[], Any]) -> Any:
        answers.append(act())
        addresses.append(str(answers[-1].request.url))
        return answers[-1]

    did(lambda: site.send(PLANTED))
    [key] = site.store.kept
    listed = did(lambda: site.get(REQUESTS)).text
    escaped = (
        "&lt;script&gt;alert(&#34;quillwort&#34;)&lt;/script&gt; &lt;b&gt;Rowan Sample&lt;/b&gt; "
        "&lt;/textarea&gt; &amp; {{ 7 * 7 }}"
    )
    assert f'class="request-words">{escaped}</p>' in listed
    assert listed.count("quillwort") == listed.count("Rowan") == 1, "in its own line and nowhere else"

    site.store.failing = {"send", "newest", "delete"}
    did(lambda: site.send(PLANTED))
    did(lambda: site.get(REQUESTS))
    did(lambda: site.post(f"{REQUESTS}/{key}/delete"))
    site.store.failing = set()
    did(lambda: site.send(PLANTED * 40))
    did(lambda: site.post(f"{REQUESTS}/{key}/done"))
    did(lambda: site.post(f"{REQUESTS}/{key}/delete"))

    others = "".join(one.text + str(one.headers) for one in answers if one.text != listed)
    logged = "\n".join(str(vars(one)) for one in caplog.records if one.name.startswith("debate"))
    recorded = "\n".join(one.to_json() for one in site.world.audit.records)
    assert "a feature request was not sent" in logged and "feature-request-deleted" in recorded
    for private in ("quillwort", "Rowan", "Sample", "script&gt;"):
        assert private not in others + logged + recorded + "\n".join(addresses), private
    for who in (DEBATER, session.subject):
        assert who not in logged + "\n".join(addresses), who
        assert who not in "\n".join(one for one in recorded.split("\n") if "feature-request" in one)
