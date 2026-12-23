"""The cut job's routes, closed as they are deployed and open as `v1-e42-t03` will open them."""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field, replace
from datetime import timedelta
from typing import Any, Final, cast

import pytest
from fastapi.routing import APIRoute

from debate_api.access import Access, RouteAccess
from debate_api.app import PRIVATE_NO_STORE, create_app
from debate_api.configuration import PilotConfiguration
from debate_api.cutting import Cutting
from debate_api.routes import ROUTE_ACCESS
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJobEnd, CutStage, CutState
from debate_core.application.cut_jobs.service import CutJobService
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session
from debate_core.domain import Card, VerificationStatus
from debate_core.evidence.manifest import (
    MANIFEST_VERSION,
    CardManifest,
    SnapshotReference,
    serialize_manifest,
)
from debate_core.testing.builders import build_card, build_source_snapshot
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)

SENTENCE: Final = "Autonomous weapons lower the threshold for war"
FORM: Final = {
    "token": "synthetic-token-0001",
    "sentence": SENTENCE.replace(" ", "+"),
    "topic": "ld-2027-jan-feb-military-ai",
}
CUT_PATHS: Final = [
    "/cut",
    "/cut/",
    "/cut/new",
    "/cut/status",
    "/cut/0123456789abcdef0123456789abcdef/status",
    "/cut/0123456789abcdef0123456789abcdef/status/",
    "/cut/0123456789abcdef0123456789abcdef/card",
    "/%63ut",
    "/cut%0A",
    "/cut%2Fanything",
    "/cut?sentence=a",
]
METHODS: Final = ["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]


@pytest.fixture
def world(auth_world: Any) -> Any:
    return auth_world


@dataclass
class OpenCutting:
    """Cutting opened over the fakes, for the accounts in `granted`."""

    world: Any
    granted: set[str] = field(default_factory=set[str])

    def __post_init__(self) -> None:
        self.jobs = InMemoryCutJobStore()
        self.results = InMemoryCutResultStore()
        self.starter = RecordingCutWorkerStarter()
        service = CutJobService(
            jobs=self.jobs,
            results=self.results,
            worker=self.starter,
            audit=self.world.audit,
            clock=self.world.clock,
        )
        cutting = Cutting(jobs=service, may_cut=self.may_cut)
        self.world.services = replace(self.world.services, cutting=cutting)
        self.world.app = create_app(self.world.services)
        self.world.browser = self.world.new_browser()

    def may_cut(self, session: Session) -> bool:
        return session.username in self.granted

    def student(self, username: str, *, granted: bool = True) -> Session:
        """An account and its session, now in the browser."""
        if username not in self.world.login.accounts:
            self.world.login.add_account(username, "student")
        if granted:
            self.granted.add(username)
        return cast(Session, self.world.use_session(self.world.session_for(username)))

    def submit(self, session: Session, **changes: str) -> Any:
        return self.world.post("/cut", {**FORM, **changes}, csrf_token=session.csrf_token)


@pytest.fixture
def cutting(world: Any) -> OpenCutting:
    return OpenCutting(world)


def as_answered(response: Any) -> tuple[int, bytes, dict[str, str]]:
    """Everything a browser can see of an answer but the session cookie, sealed afresh each time."""
    headers = {name: value for name, value in response.headers.items() if name != "set-cookie"}
    return response.status_code, response.content, headers


def send(world: Any, method: str, path: str, *, csrf_token: str | None) -> Any:
    headers = {"Origin": world.public_origin, "Sec-Fetch-Site": "same-origin"}
    if csrf_token is not None:
        headers["X-CSRF-Token"] = csrf_token
    return world.browser.request(method, path, headers=headers)


# ------------------------------------------------------------------------------------------------
# Closed: no path under /cut exists
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("role", ["student", "coach"])
@pytest.mark.parametrize("path", CUT_PATHS)
def test_while_closed_every_cut_job_path_answers_as_a_page_that_does_not_exist(
    world: Any, role: str, path: str
) -> None:
    world.login.add_account("someone", role)
    session = world.use_session(world.session_for("someone"))

    for method in METHODS:
        for csrf_token in (session.csrf_token, None):
            closed = as_answered(send(world, method, path, csrf_token=csrf_token))
            unknown = as_answered(send(world, method, "/no-such-page", csrf_token=csrf_token))
            assert closed == unknown, method
            assert closed[0] in {403, 404}, method
    assert send(world, "GET", path, csrf_token=None).status_code == 404


@pytest.mark.parametrize("path", ["/cut", "/cut/0123456789abcdef0123456789abcdef/status"])
def test_while_closed_a_cut_job_path_keeps_the_session_as_an_unknown_page_does(world: Any, path: str) -> None:
    world.signed_in_student()

    assert bool(world.browser.get(path).headers.get("set-cookie")) is bool(
        world.browser.get("/no-such-page").headers.get("set-cookie")
    )


def test_signed_out_a_cut_job_path_asks_for_a_sign_in_as_an_unknown_page_does(world: Any) -> None:
    for path in ("/cut", "/no-such-page"):
        page = world.browser.get(path)
        assert page.status_code == 302
        assert page.headers["location"].startswith(world.authorize_url)
        assert world.post(path, {}, csrf_token=None).status_code == 401


def test_no_environment_variable_opens_cut_jobs(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    """The function's own composition root, over an environment naming all a later task might."""
    import tempfile

    import debate_api.container as container

    from .test_search_pages_seasons import REQUIRED_ENVIRONMENT

    keys = {
        name: base64.b64encode(bytes([n]) * 32).decode() for n, name in enumerate(("current", "previous"))
    }
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    for builder in (
        "build_ssm_client",
        "build_s3_client",
        "build_logs_client",
        "build_cognito_self_service_client",
    ):
        monkeypatch.setattr(container, builder, lambda **_named: object())
    monkeypatch.setattr(
        container,
        "read_secure_parameter",
        lambda _client, name: json.dumps(keys) if "cookie" in name else "synthetic-secret",
    )
    switches = {
        name: value
        for value in ("on",)
        for name in (
            "TUB_CUTTING",
            "TUB_CUT",
            "TUB_CUT_ENABLED",
            "TUB_CUT_TABLE",
            "TUB_CUT_RESULT_BUCKET",
            "TUB_CUT_WORKER_FUNCTION",
            "DEBATE_CUTTING",
        )
    }

    services = container.build_pilot_services({**REQUIRED_ENVIRONMENT, **switches})

    assert services.cutting is None


def test_no_cut_job_setting_is_in_the_tubs_configuration() -> None:
    assert [name for name in PilotConfiguration.__dataclass_fields__ if "cut" in name.lower()] == []


@pytest.mark.parametrize("path", ["/cut", "/cut/", "/cut/anything/at/all", "/cut/{job_id}/status"])
def test_no_cut_job_path_falls_back_to_any_session(path: str) -> None:
    routes = RouteAccess()

    assert routes.access_of(path) is Access.CUTTING
    for access in Access:
        if access is not Access.CUTTING:
            with pytest.raises(ValueError, match="cannot be"):
                routes.register(path, access)


@pytest.mark.parametrize("path", ["/cutlery", "/cuts", "/", "/cards/cut", "/CUT"])
def test_a_path_that_only_looks_like_a_cut_jobs_is_left_alone(path: str) -> None:
    routes = RouteAccess()

    assert routes.access_of(path) is Access.SIGNED_IN
    with pytest.raises(ValueError, match="cannot be"):
        routes.register(path, Access.CUTTING)


def test_every_cut_job_route_says_so(world: Any) -> None:
    under_cut = {
        route.path
        for route in world.app.routes
        if isinstance(route, APIRoute) and route.path.startswith("/cut")
    }

    assert under_cut == {"/cut", "/cut/{job_id}/status"}
    assert {path for path, access in ROUTE_ACCESS.items() if access is Access.CUTTING} == under_cut


# ------------------------------------------------------------------------------------------------
# Open: only for an account given cutting
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", CUT_PATHS)
def test_an_account_not_given_cutting_finds_no_cut_job_page(cutting: OpenCutting, path: str) -> None:
    cutting.student("debater.one", granted=False)

    assert as_answered(cutting.world.browser.get(path)) == as_answered(
        cutting.world.browser.get("/no-such-page")
    )


def test_an_account_not_given_cutting_starts_no_cut_job(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one", granted=False)

    assert cutting.submit(session).status_code == 404
    assert (cutting.jobs.calls, cutting.starter.calls) == ([], [])


# ------------------------------------------------------------------------------------------------
# Starting one
# ------------------------------------------------------------------------------------------------


def test_a_cut_job_is_queued_for_the_student_who_asked(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")

    answer = cutting.submit(session, link="https%3A%2F%2Fexample.org%2Fa%3Fb%3D1")

    assert answer.status_code == 202
    job_id = answer.json()["job"]
    assert answer.json() == {"job": job_id}
    job = cutting.jobs.jobs[job_id]
    assert (job.owner, job.owner_role) == (session.subject, Role.STUDENT)
    assert (job.sentence, job.link, job.topic_id) == (SENTENCE, "https://example.org/a?b=1", FORM["topic"])
    assert (job.state, job.created_at) == (CutState.QUEUED, cutting.world.clock())
    assert cutting.starter.started == [job_id]


def test_the_same_form_sent_twice_is_one_cut_job(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")

    first, second = cutting.submit(session), cutting.submit(session)

    assert first.json() == second.json()
    assert len(cutting.jobs.jobs) == 1
    assert len(cutting.starter.calls) == 1


@pytest.mark.parametrize(
    "changes",
    [
        {"token": ""},
        {"token": "short"},
        {"sentence": ""},
        {"sentence": "a" * 301},
        {"topic": ""},
        {"link": "ftp%3A%2F%2Fexample.org%2Fa"},
        {"link": "https%3A%2F%2Fexample.org%2F" + "a" * 2_048},
        {"type": "IMPACT"},
        {"owner": "someone-else"},
        {"sentence": "a&sentence=b"},
        {"sentence": "%FF%FE"},
        {"sentence": "a" * 40_000},
    ],
    ids=[
        "no-token",
        "short-token",
        "no-sentence",
        "long-sentence",
        "no-topic",
        "ftp-link",
        "long-link",
        "a-type-not-offered",
        "an-unknown-field",
        "a-field-twice",
        "not-utf-8",
        "a-huge-body",
    ],
)
def test_a_form_no_cut_job_can_be_made_from_is_refused_and_not_repeated(
    cutting: OpenCutting, changes: dict[str, str]
) -> None:
    session = cutting.student("debater.one")

    answer = cutting.submit(session, **changes)

    assert answer.status_code == 400
    assert answer.json()["message"].startswith("That cut was not started: ")
    assert "example.org" not in answer.text and "aaaa" not in answer.text
    assert (cutting.jobs.jobs, cutting.starter.calls) == ({}, [])


@pytest.mark.parametrize("without", ["csrf", "origin"])
def test_a_cut_job_is_not_started_from_another_site(cutting: OpenCutting, without: str) -> None:
    session = cutting.student("debater.one")

    answer = cutting.world.post(
        "/cut",
        FORM,
        csrf_token=None if without == "csrf" else session.csrf_token,
        origin="https://elsewhere.example" if without == "origin" else cutting.world.public_origin,
    )

    assert answer.status_code == 403
    assert cutting.jobs.jobs == {}


@pytest.mark.parametrize("broken", ["create", "start"])
def test_a_cut_job_that_cannot_be_started_says_to_try_again(cutting: OpenCutting, broken: str) -> None:
    session = cutting.student("debater.one")
    (cutting.jobs if broken == "create" else cutting.starter).failing.add(broken)

    answer = cutting.submit(session)

    assert answer.status_code == 503
    assert answer.json() == {"message": "The cut could not be started. Try again in a minute."}


# ------------------------------------------------------------------------------------------------
# Reading one: only its owner
# ------------------------------------------------------------------------------------------------


def test_a_cut_jobs_status_follows_it_to_its_end(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")
    job_id = cutting.submit(session).json()["job"]
    status = f"/cut/{job_id}/status"
    known = {"job": job_id, "input": "sentence"}

    assert cutting.world.browser.get(status).json() == {**known, "state": "QUEUED"}

    cutting.jobs.claim(job_id, claim_id="a-claim", now=cutting.world.clock())
    cutting.jobs.record_stage(job_id, claim_id="a-claim", stage=CutStage.SEARCHING)
    assert cutting.world.browser.get(status).json() == {
        **known,
        "state": "RUNNING",
        "stage": CutStage.SEARCHING.value,
    }

    end = CutJobEnd(at=cutting.world.clock(), cost=CutCost(1), failure=CutFailure.NO_ARTICLE_FOUND)
    cutting.jobs.finish(job_id, claim_id="a-claim", end=end)
    ended = cutting.world.browser.get(status).json()
    assert (ended["state"], ended["failure"]) == ("FAILED", "NO_ARTICLE_FOUND")
    assert ended["message"]
    assert SENTENCE not in json.dumps(ended)


@pytest.mark.parametrize("verified", [True, False])
def test_a_finished_cut_jobs_status_carries_its_card_only_when_it_is_verified(
    cutting: OpenCutting, verified: bool
) -> None:
    job_id = cutting.submit(cutting.student("debater.one")).json()["job"]
    card = build_card(
        verification_status=VerificationStatus.VERIFIED if verified else VerificationStatus.UNVERIFIED
    )
    manifest = serialize_manifest(
        CardManifest(
            manifest_version=MANIFEST_VERSION,
            generated_at=cutting.world.clock(),
            cards=(card,),
            snapshots=(SnapshotReference.of(build_source_snapshot()),),
        )
    )
    cutting.results.write(job_id, manifest=manifest, document=b"PK")
    cutting.jobs.claim(job_id, claim_id="a-claim", now=cutting.world.clock())
    end = CutJobEnd(at=cutting.world.clock(), cost=CutCost(1))
    cutting.jobs.finish(job_id, claim_id="a-claim", end=end)

    answer = cutting.world.browser.get(f"/cut/{job_id}/status").json()

    if verified:
        assert answer["state"] == "DONE"
        assert Card.model_validate(answer["card"]) == card
    else:
        assert (answer["state"], answer["failure"]) == ("FAILED", CutFailure.RESULT_MISSING.value)
        assert "card" not in answer
        assert card.evidence_text not in json.dumps(answer)


def test_no_answer_about_a_cut_job_is_ever_stored(cutting: OpenCutting) -> None:
    """`test_exposure.py` asks the same of these routes closed, as they are until `v1-e42-t03`."""
    session = cutting.student("debater.one")
    queued = cutting.submit(session)
    refused = cutting.submit(session, sentence="")
    status = cutting.world.browser.get(f"/cut/{queued.json()['job']}/status")
    unknown = cutting.world.browser.get("/cut/0123456789abcdef0123456789abcdef/status")
    cutting.starter.failing.add("start")
    unstarted = cutting.submit(session, token="synthetic-token-0002")

    answers = [queued, refused, status, unknown, unstarted]
    assert [answer.status_code for answer in answers] == [202, 400, 200, 404, 503]
    assert {answer.headers["cache-control"] for answer in answers} == {PRIVATE_NO_STORE}


@pytest.mark.parametrize("reader", ["student", "coach"])
def test_someone_elses_cut_job_answers_exactly_as_one_that_does_not_exist(
    cutting: OpenCutting, reader: str
) -> None:
    job_id = cutting.submit(cutting.student("debater.one")).json()["job"]
    cutting.world.login.add_account("another.one", reader)
    cutting.student("another.one")

    theirs = as_answered(cutting.world.browser.get(f"/cut/{job_id}/status"))

    assert theirs == as_answered(cutting.world.browser.get(f"/cut/{'0' * 32}/status"))
    assert theirs == as_answered(cutting.world.browser.get("/cut/not-an-id/status"))
    assert theirs == as_answered(cutting.world.browser.get("/no-such-page"))
    assert theirs[0] == 404


def test_a_cut_job_past_its_seven_days_answers_as_one_that_does_not_exist(cutting: OpenCutting) -> None:
    job_id = cutting.submit(cutting.student("debater.one")).json()["job"]
    status = f"/cut/{job_id}/status"

    cutting.world.clock.advance(timedelta(days=7) - timedelta(seconds=1))
    cutting.student("debater.one")
    assert cutting.world.browser.get(status).status_code == 200

    cutting.world.clock.advance(timedelta(seconds=1))
    assert as_answered(cutting.world.browser.get(status)) == as_answered(
        cutting.world.browser.get("/no-such-page")
    )
    assert job_id in cutting.jobs.jobs, "the table still holds it"


def test_a_cut_job_that_cannot_be_read_is_not_called_missing(cutting: OpenCutting) -> None:
    job_id = cutting.submit(cutting.student("debater.one")).json()["job"]
    cutting.jobs.failing.add("read")

    answer = cutting.world.browser.get(f"/cut/{job_id}/status")

    assert answer.status_code == 503
    assert answer.json() == {"message": "The cut could not be looked up right now. Try again in a minute."}
