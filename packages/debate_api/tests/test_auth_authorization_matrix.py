"""The authorization matrix (v1-e39-t05 ac1 and ac6): every route, both roles, every session state.

The landscape pages (v1-e39-t17) are in it: a student and a coach alike may read them (data-use
policy 1.16), and every other session state is refused.

The cutting routes (`v1-e42-t02`) are in it twice: closed, as every function without their settings has
them, and open, with and without the coach's grant (`v1-e42-t09`).

Each route is asked for as a student and as a coach, with a session that is valid, expired,
idle, tampered, sealed under keys the app does not hold, sealed as another cookie, or absent. Only
the four session-free routes answer without a valid session, and a coach route refuses a student.

The route list here is checked against the app's own routes, so a route added without a row in
:data:`ROUTE_REQUESTS` fails :func:`test_the_matrix_covers_every_route_the_app_serves`.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any, Final

import pytest
from fastapi.routing import APIRoute

from debate_api.access import SESSION_FREE_PATHS, Access, RouteAccess
from debate_api.configuration import CookieKeys
from debate_api.cookies import SESSION_COOKIE, SIGN_IN_COOKIE, CookieSealer
from debate_api.routes import ROUTE_ACCESS
from debate_core.domain import VerificationStatus
from debate_core.testing.builders import build_card
from debate_core.testing.contracts.cut_job_store import a_cut_job

from .test_cut_job_routes import FORM, OpenCutting


@pytest.fixture
def world(every_surface_world: Any) -> Any:
    """This file's world: every surface at once (`v1-e39-t20`)."""
    return every_surface_world


@dataclass(frozen=True)
class RouteRequest:
    method: str
    path: str
    """The route's path as the app registers it."""
    url: str
    """What is asked for: the path with its parameters filled in."""
    data: dict[str, str] | None = None


def _script_url(world: Any) -> str:
    return world.app.state.pilot.app_script.path


TOPIC_ROUTE: Final = "/landscape/{caselist}/topics/{topic}"
EARLIER_TOPIC: Final = "/landscape/madeupld26/topics/ld-2026-nov-dec-comets"
"""An earlier topic's last report (`v1-e39-t39`), made up in `conftest.py`."""

A_REQUEST: Final = "20261230T180503250000Z-0123456789abcdef0123456789abcdef"
"""A feature request's key (`v1-e42-t31`), and a review's has the same form (`v1-e42-t32`)."""

ROUTE_REQUESTS: list[RouteRequest] = [
    RouteRequest("GET", "/healthz", "/healthz"),
    RouteRequest("GET", "/static/{digest}/{name}", "<script>"),
    RouteRequest("GET", "/auth/callback", "/auth/callback?code=synthetic-code&state=synthetic-state"),
    RouteRequest("GET", "/signed-out", "/signed-out"),
    RouteRequest("POST", "/auth/sign-out", "/auth/sign-out", {}),
    RouteRequest("GET", "/account/authenticator", "/account/authenticator"),
    RouteRequest("POST", "/account/authenticator", "/account/authenticator", {"code": "424242"}),
    RouteRequest("GET", "/", "/"),
    RouteRequest("GET", "/search", "/search?q=zephyr&event=LD"),
    RouteRequest("GET", "/cards/{caselist}/{cluster_id}", "<card featured>"),
    RouteRequest("GET", "/cards/{caselist}/{cluster_id}/copy", "<card featured>/copy"),
    RouteRequest("POST", "/download", "/download", {"cards": f"hsld26/{27:064x}"}),
    RouteRequest("POST", "/cart/added", "/cart/added", {}),
    RouteRequest("GET", "/feature-request", "/feature-request"),
    RouteRequest("POST", "/feature-request", "/feature-request", {"request": "synthetic"}),
    RouteRequest("GET", "/feature-request/sent", "/feature-request/sent"),
    RouteRequest("POST", "/review", "/review", {"helped": "some"}),
    RouteRequest("GET", "/review", "/review"),
    RouteRequest("POST", "/review/not-now", "/review/not-now", {}),
    RouteRequest("GET", "/review/not-now", "/review/not-now"),
    RouteRequest("GET", "/review/sent", "/review/sent"),
    RouteRequest("GET", "/account", "/account"),
    RouteRequest("POST", "/account/email", "/account/email", {"email": "debater.one@example.test"}),
    RouteRequest("POST", "/account/email/verify", "/account/email/verify", {"code": "135790"}),
    RouteRequest("POST", "/account/email/remove", "/account/email/remove", {}),
    RouteRequest("GET", "/landscape", "/landscape"),
    RouteRequest("GET", "/landscape/{caselist}", "/landscape/synthpolicy26"),
    RouteRequest("GET", "/landscape/{caselist}/report/{part}", "/landscape/synthpolicy26/report/negative"),
    RouteRequest(
        "GET",
        "/landscape/{caselist}/report/{part}/{position_id}",
        "/landscape/synthpolicy26/report/negative/invented-da",
    ),
    RouteRequest("GET", "/landscape/{caselist}/schools", "/landscape/synthpolicy26/schools"),
    RouteRequest(
        "GET", "/landscape/{caselist}/schools/{school}", "/landscape/synthpolicy26/schools/ashgrove"
    ),
    RouteRequest(
        "GET",
        "/landscape/{caselist}/schools/{school}/{team}",
        "/landscape/synthpolicy26/schools/birch-hollow-2/ef",
    ),
    RouteRequest(
        "GET",
        "/landscape/{caselist}/positions/{position_id}",
        "/landscape/synthpolicy26/positions/invented-da",
    ),
    RouteRequest(
        "GET",
        "/landscape/{caselist}/positions/{position_id}/{number}",
        "/landscape/synthpolicy26/positions/invented-da/2",
    ),
    RouteRequest("GET", TOPIC_ROUTE, EARLIER_TOPIC),
    RouteRequest("GET", f"{TOPIC_ROUTE}/report/{{part}}", f"{EARLIER_TOPIC}/report/affirmative"),
    RouteRequest(
        "GET",
        f"{TOPIC_ROUTE}/report/{{part}}/{{position_id}}",
        f"{EARLIER_TOPIC}/report/affirmative/comet-aff",
    ),
    RouteRequest("GET", f"{TOPIC_ROUTE}/schools", f"{EARLIER_TOPIC}/schools"),
    RouteRequest("GET", f"{TOPIC_ROUTE}/schools/{{school}}", f"{EARLIER_TOPIC}/schools/larkspur"),
    RouteRequest("GET", f"{TOPIC_ROUTE}/schools/{{school}}/{{team}}", f"{EARLIER_TOPIC}/schools/larkspur/qx"),
    RouteRequest("GET", f"{TOPIC_ROUTE}/positions/{{position_id}}", f"{EARLIER_TOPIC}/positions/comet-aff"),
    RouteRequest(
        "GET", f"{TOPIC_ROUTE}/positions/{{position_id}}/{{number}}", f"{EARLIER_TOPIC}/positions/comet-aff/2"
    ),
    RouteRequest("GET", "/coach", "/coach"),
    RouteRequest("GET", "/coach/cuts", "/coach/cuts"),
    RouteRequest("GET", "/coach/cuts/{job_id}", "/coach/cuts/0123456789abcdef0123456789abcdef"),
    RouteRequest(
        "POST", "/coach/cuts/{job_id}/stop", "/coach/cuts/0123456789abcdef0123456789abcdef/stop", {}
    ),
    RouteRequest(
        "POST", "/coach/cuts/{job_id}/give-back", "/coach/cuts/0123456789abcdef0123456789abcdef/give-back", {}
    ),
    RouteRequest("GET", "/coach/spending", "/coach/spending"),
    RouteRequest("GET", "/coach/usage", "/coach/usage"),
    RouteRequest("GET", "/coach/requests", "/coach/requests"),
    RouteRequest("POST", "/coach/requests/{key}/done", f"/coach/requests/{A_REQUEST}/done", {}),
    RouteRequest("POST", "/coach/requests/{key}/delete", f"/coach/requests/{A_REQUEST}/delete", {}),
    RouteRequest("POST", "/coach/reviews/{key}/delete", f"/coach/reviews/{A_REQUEST}/delete", {}),
    RouteRequest("GET", "/coach/debaters/{account}", "/coach/debaters/0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"),
    RouteRequest("POST", "/cut", "/cut", {"sentence": "synthetic"}),
    RouteRequest("GET", "/cut", "/cut"),
    RouteRequest("GET", "/cut/{job_id}", "/cut/0123456789abcdef0123456789abcdef"),
    RouteRequest("GET", "/cut/{job_id}/status", "/cut/0123456789abcdef0123456789abcdef/status"),
    RouteRequest("GET", "/cut/{job_id}/copy", "/cut/0123456789abcdef0123456789abcdef/copy"),
    RouteRequest("GET", "/cut/{job_id}/card.docx", "/cut/0123456789abcdef0123456789abcdef/card.docx"),
    RouteRequest("POST", "/cut/{job_id}/cite", "/cut/0123456789abcdef0123456789abcdef/cite", {"title": "A"}),
    RouteRequest("POST", "/cut/{job_id}/delete", "/cut/0123456789abcdef0123456789abcdef/delete", {}),
]

SESSION_FREE = {"/healthz", "/static/{digest}/{name}", "/auth/callback", "/signed-out"}
COACH_ONLY = {
    "/coach",
    "/coach/cuts",
    "/coach/cuts/{job_id}",
    "/coach/cuts/{job_id}/stop",
    "/coach/cuts/{job_id}/give-back",
    "/coach/debaters/{account}",
    "/coach/spending",
    "/coach/usage",
    "/coach/requests",
    "/coach/requests/{key}/done",
    "/coach/requests/{key}/delete",
    "/coach/reviews/{key}/delete",
}
CLOSED = {path for path, access in ROUTE_ACCESS.items() if access is Access.CUTTING}
"""Not there for anyone on a function without web cutting's settings, which this file's world is. The last
section opens them."""
PENDING_ENROLMENT_ONLY = {"/account/authenticator"}
"""A full session is sent to `/account` from these (PM ruling (d), 2026-10-20)."""


def send(world: Any, request: RouteRequest, csrf_token: str | None) -> Any:
    url = _script_url(world) if request.url == "<script>" else request.url
    if "<card featured>" in url:
        url = url.replace("<card featured>", world.card_path("featured"))
    if request.method == "GET":
        return world.browser.get(url)
    return world.post(url, request.data, csrf_token=csrf_token or "no-session-token")


def sent_to_sign_in(response: Any) -> bool:
    return response.status_code == 302 and response.headers["location"].startswith(
        "https://auth.tub.example.test/oauth2/authorize?"
    )


def refused_by_the_gate(response: Any) -> bool:
    """A redirect to managed login, or a 401 or 403: what the gate answers instead of the route."""
    return sent_to_sign_in(response) or response.status_code in {401, 403}


# --------------------------------------------------------------------------------------------
# The sessions a browser can hold
# --------------------------------------------------------------------------------------------


def valid(world: Any, username: str) -> str | None:
    return world.sealed_session(world.session_for(username))


def expired(world: Any, username: str) -> str | None:
    """Twelve hours since sign-in, though seen a minute ago and just revalidated."""
    session = world.session_for(username)
    now = world.clock()
    return world.sealed_session(
        replace(
            session,
            started_at=now - timedelta(hours=12),
            last_seen_at=now - timedelta(minutes=1),
            revalidated_at=now - timedelta(minutes=1),
        )
    )


def idle(world: Any, username: str) -> str | None:
    """An hour without a request."""
    session = world.session_for(username)
    now = world.clock()
    return world.sealed_session(
        replace(session, started_at=now - timedelta(hours=2), last_seen_at=now - timedelta(minutes=60))
    )


def tampered(world: Any, username: str) -> str | None:
    """One character of the ciphertext changed."""
    sealed = world.sealed_session(world.session_for(username))
    position = len(sealed) // 2
    swapped = "A" if sealed[position] != "A" else "B"
    return sealed[:position] + swapped + sealed[position + 1 :]


def foreign_keys(world: Any, username: str) -> str | None:
    """A well-formed session sealed under keys this app does not hold."""
    other = CookieSealer(CookieKeys(current=os.urandom(32), previous=os.urandom(32)))
    return world.sealed_session(world.session_for(username), sealer=other)


def another_cookie(world: Any, username: str) -> str | None:
    """A session's fields sealed as the sign-in cookie: the cookie name is authenticated too."""
    return world.sealed_session(world.session_for(username), name=SIGN_IN_COOKIE)


def absent(world: Any, username: str) -> str | None:
    return None


NOT_A_SESSION: list[Callable[[Any, str], str | None]] = [
    expired,
    idle,
    tampered,
    foreign_keys,
    another_cookie,
    absent,
]


def with_cookie(world: Any, value: str | None) -> None:
    if value is not None:
        world.browser.cookies.set(SESSION_COOKIE, value, domain="tub.example.test")


@pytest.fixture(params=["student", "coach"])
def signed_up(request: pytest.FixtureRequest, world: Any) -> tuple[Any, str]:
    username = f"{request.param}.one"
    world.login.add_account(username, request.param)
    return world, username


# --------------------------------------------------------------------------------------------
# The matrix
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("route", ROUTE_REQUESTS, ids=lambda route: f"{route.method} {route.path}")
@pytest.mark.parametrize("session_state", NOT_A_SESSION, ids=lambda state: state.__name__)
def test_without_a_valid_session_only_the_four_session_free_routes_answer(
    signed_up: tuple[Any, str], route: RouteRequest, session_state: Callable[[Any, str], str | None]
) -> None:
    world, username = signed_up
    with_cookie(world, session_state(world, username))

    response = send(world, route, csrf_token=None)

    if route.path in SESSION_FREE:
        assert not refused_by_the_gate(response), (response.status_code, response.headers.get("location"))
    elif route.method == "GET":
        assert sent_to_sign_in(response), (response.status_code, response.headers.get("location"))
    else:
        assert response.status_code == 401
        assert response.json() == {"message": "You are signed out. Sign in again.", "location": "/"}


@pytest.mark.parametrize("route", ROUTE_REQUESTS, ids=lambda route: f"{route.method} {route.path}")
def test_with_a_valid_session_every_route_answers_but_coach_and_enrolment_routes_refuse(
    signed_up: tuple[Any, str], route: RouteRequest
) -> None:
    world, username = signed_up
    session = world.use_session(world.session_for(username))

    response = send(world, route, csrf_token=session.csrf_token)

    if route.path in COACH_ONLY and session.role.value == "student":
        assert response.status_code == 403
        assert "For the coach only" in response.text
    elif route.path in PENDING_ENROLMENT_ONLY and route.method == "GET":
        assert (response.status_code, response.headers.get("location")) == (303, "/account")
    elif route.path in PENDING_ENROLMENT_ONLY:
        assert response.status_code == 403
        assert response.json()["location"] == "/account"
    elif route.path in CLOSED:
        assert (response.status_code, response.json()) == (404, {"detail": "Not Found"})
    else:
        assert not refused_by_the_gate(response), (response.status_code, response.text[:200])


# --------------------------------------------------------------------------------------------
# The cutting routes, once they are open (v1-e42-t09 ac5)
# --------------------------------------------------------------------------------------------

CUTTING_ROUTES = [request for request in ROUTE_REQUESTS if ROUTE_ACCESS[request.path] is Access.CUTTING]
WHO_CUTS = [("coach", False, True), ("student", True, True), ("student", False, False)]
"""A role, whether the coach gave the account cutting, and so whether the routes exist for it."""


@dataclass(frozen=True)
class OpenToSomeone:
    cutting: OpenCutting
    username: str

    def send(self, route: RouteRequest, csrf_token: str | None) -> Any:
        """The route asked for as someone it exists for would: a whole form, and a job of their own."""
        world = self.cutting.world
        subject = world.login.accounts[self.username].subject
        job = a_cut_job("0123456789abcdef0123456789abcdef", owner=subject, created_at=world.clock())
        self.cutting.jobs.jobs[job.job_id] = job
        card = build_card(verification_status=VerificationStatus.VERIFIED)
        if route.path == "/cut/{job_id}/cite":
            card = card.evolve(verification_status=VerificationStatus.UNVERIFIED)
            self.cutting.end(job.job_id, card=card, cite_gaps=("title",))
        else:
            self.cutting.end(job.job_id, card=card)
        self.cutting.jobs.calls.clear()
        asked = replace(route, data=FORM) if route.path == "/cut" and route.method == "POST" else route
        return send(world, asked, csrf_token)


def opened(world: Any, role: str, granted: bool) -> OpenToSomeone:
    cutting = OpenCutting(world)
    world.login.add_account("someone", role, *(["card-cutting"] if granted else []))
    return OpenToSomeone(cutting, "someone")


@pytest.mark.parametrize("route", CUTTING_ROUTES, ids=lambda route: f"{route.method} {route.path}")
@pytest.mark.parametrize(
    ("role", "granted", "may_cut"), WHO_CUTS, ids=["coach", "student-given-it", "student-not-given-it"]
)
def test_once_open_a_cutting_route_exists_for_the_coach_and_for_a_student_given_it_alone(
    auth_world: Any, route: RouteRequest, role: str, granted: bool, may_cut: bool
) -> None:
    someone = opened(auth_world, role, granted)
    session = auth_world.use_session(auth_world.session_for("someone"))

    answer = someone.send(route, session.csrf_token)

    if may_cut:
        assert answer.status_code in {200, 202}, answer.text
        assert someone.cutting.jobs.calls != []
    else:
        assert (answer.status_code, answer.json()) == (404, {"detail": "Not Found"})
        assert someone.cutting.jobs.calls == []


@pytest.mark.parametrize("route", CUTTING_ROUTES, ids=lambda route: f"{route.method} {route.path}")
@pytest.mark.parametrize("session_state", NOT_A_SESSION, ids=lambda state: state.__name__)
def test_once_open_a_cutting_route_is_nothing_to_someone_given_it_without_a_valid_session(
    auth_world: Any, route: RouteRequest, session_state: Callable[[Any, str], str | None]
) -> None:
    someone = opened(auth_world, "student", granted=True)
    with_cookie(auth_world, session_state(auth_world, "someone"))

    answer = someone.send(route, csrf_token=None)

    assert sent_to_sign_in(answer) if route.method == "GET" else answer.status_code == 401
    assert someone.cutting.jobs.calls == []


def test_a_session_that_ended_is_cleared_from_the_browser(world: Any) -> None:
    world.login.add_account("debater.one", "student")
    with_cookie(world, expired(world, "debater.one"))

    response = world.browser.get("/account")

    assert sent_to_sign_in(response)
    cleared = [
        header for header in response.headers.get_list("set-cookie") if header.startswith(SESSION_COOKIE)
    ]
    assert cleared and all("Max-Age=0" in header for header in cleared)


def test_a_path_no_route_claims_needs_a_session_too(world: Any) -> None:
    world.login.add_account("debater.one", "student")

    assert sent_to_sign_in(world.browser.get("/no-such-page"))
    assert sent_to_sign_in(world.browser.get("/static-but-not-static"))

    world.use_session(world.session_for("debater.one"))
    assert world.browser.get("/no-such-page").status_code == 404


# --------------------------------------------------------------------------------------------
# Exactly four session-free routes
# --------------------------------------------------------------------------------------------


def test_the_matrix_covers_every_route_the_app_serves(world: Any) -> None:
    served = {
        (method, route.path)
        for route in world.app.routes
        if isinstance(route, APIRoute)
        for method in route.methods or ()
    }

    assert served == {(request.method, request.path) for request in ROUTE_REQUESTS}


def test_exactly_four_routes_are_session_free() -> None:
    public = {path for path, access in ROUTE_ACCESS.items() if access is Access.PUBLIC}

    assert public == SESSION_FREE
    assert {"/healthz", "/auth/callback", "/signed-out"} == SESSION_FREE_PATHS


@pytest.mark.parametrize("path", ["/", "/account", "/auth/sign-in", "/status", "/healthz/details", "/coach"])
def test_no_other_route_can_be_registered_as_session_free(path: str) -> None:
    with pytest.raises(ValueError, match="cannot be session-free"):
        RouteAccess().register(path, Access.PUBLIC)


def test_every_route_says_what_access_it_needs(world: Any) -> None:
    paths = {route.path for route in world.app.routes if isinstance(route, APIRoute)}

    assert paths == set(ROUTE_ACCESS)
