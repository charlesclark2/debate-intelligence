"""The cut job's routes, closed as on a function without their settings, and open.

The pages are `test_cut_page.py`'s.
"""

from __future__ import annotations

import base64
import json
import queue
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from pathlib import Path
from typing import Any, Final, cast

import boto3
import pytest
from botocore.exceptions import InvalidRegionError
from fastapi.routing import APIRoute

import debate_api.container as container
from debate_api.access import Access, RouteAccess
from debate_api.app import PRIVATE_NO_STORE, create_app
from debate_api.configuration import ConfigurationMissing
from debate_api.cookies import ENROLMENT_COOKIE, SESSION_COOKIE, session_payload
from debate_api.cutting import Cutting, may_cut
from debate_api.routes import ROUTE_ACCESS
from debate_api.state import PilotServices
from debate_core.application.cut_jobs.choices import CutChoices, TopicChoice
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJobEnd, CutStage, CutState
from debate_core.application.cut_jobs.service import CutJobService
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS, CutCaps
from debate_core.application.cut_jobs.stops import CutStops
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.cut_jobs.team_spending import TeamSpending
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage_counting import UsageCounting
from debate_core.domain import Card, SourceSnapshot, VerificationStatus
from debate_core.evidence.manifest import (
    MANIFEST_VERSION,
    CardManifest,
    SnapshotReference,
    serialize_manifest,
)
from debate_core.retrieval.passage_check import PassageCounts
from debate_core.testing.builders import build_card, build_source_snapshot
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)

from .test_search_pages_seasons import REQUIRED_ENVIRONMENT

REPOSITORY: Final = Path(__file__).resolve().parents[3]
SENTENCE: Final = "Autonomous weapons lower the threshold for war"
FORM: Final = {
    "token": "synthetic-token-0001",
    "sentence": SENTENCE.replace(" ", "+"),
    "topic": "ld-2027-jan-feb-military-ai",
}
TOPICS: Final = (
    TopicChoice("ld-2027-jan-feb-military-ai", "LD: autonomous weapons"),
    TopicChoice("policy-2026-27-nhi", "Policy: national health insurance"),
)
UNTYPED: Final = CutChoices(topics=TOPICS, card_types=(), sent_to=ModelCompany.AMAZON)
WORD_FILE: Final = b"PK-a-synthetic-word-file"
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
    """Cutting deployed over the fakes, and turned on, with prod's caps unless a test names others."""

    world: Any
    choices: CutChoices = UNTYPED
    """What the form offers. A test sets a typed version, or the other company."""
    unreadable: bool = False
    caps: CutCaps = WEB_CUT_CAPS["prod"]
    document: bytes = WORD_FILE
    """The Word file the worker writes with a card."""
    environment: str = "prod"
    """Whose page of spending the coach has. Prod's reads `dev` too."""

    def __post_init__(self) -> None:
        self.jobs, self.dev = InMemoryCutJobStore(), InMemoryCutJobStore()
        self.jobs.on = True
        self.results = InMemoryCutResultStore()
        self.starter = RecordingCutWorkerStarter()
        service = CutJobService(
            jobs=self.jobs,
            results=self.results,
            worker=self.starter,
            audit=self.world.audit,
            clock=self.world.clock,
            caps=self.caps,
            choices=self._choices,
        )
        students = StudentCuts(
            jobs=self.jobs, results=self.results, audit=self.world.audit, clock=self.world.clock
        )
        stops = CutStops(jobs=self.jobs, audit=self.world.audit, clock=self.world.clock)
        spending = TeamSpending(
            jobs=self.jobs,
            audit=self.world.audit,
            clock=self.world.clock,
            environment=self.environment,
            dev=self.dev,
        )
        cutting = Cutting(
            jobs=service,
            may_cut=may_cut,
            students=students,
            stops=stops,
            spending=spending,
            choices=self._choices,
        )
        self.world.services = replace(self.world.services, cutting=cutting)
        self.world.app = create_app(self.world.services)
        self.world.browser = self.world.new_browser()

    def student(self, username: str, *, granted: bool = True) -> Session:
        """An account and its session, now in the browser."""
        if username not in self.world.login.accounts:
            self.world.login.add_account(username, "student")
        if granted:
            self.world.login.accounts[username].groups.add("card-cutting")
        return cast(Session, self.world.use_session(self.world.session_for(username)))

    def coach(self) -> Session:
        """The coach's session, now in the browser."""
        if "the.coach" not in self.world.login.accounts:
            self.world.login.add_account("the.coach", "coach")
        return cast(Session, self.world.use_session(self.world.session_for("the.coach")))

    def submit(self, session: Session, **changes: str) -> Any:
        return self.world.post("/cut", {**FORM, **changes}, csrf_token=session.csrf_token)

    def submitted(self, session: Session, **changes: str) -> str:
        """The id of a job the form just started."""
        return self.submit(session, **changes).json()["location"].removeprefix("/cut/")

    def end(
        self,
        job_id: str,
        *,
        card: Card | None = None,
        failure: CutFailure | None = None,
        passage: PassageCounts | None = None,
        article: SourceSnapshot | None = None,
        every_word_underlined: bool | None = None,
        cost: CutCost = CutCost(1),  # noqa: B008 - frozen
        joins_distant_parts: bool | None = False,
        cite_gaps: tuple[str, ...] = (),
    ) -> None:
        """What the worker does last: `card` cut from `article`, or `failure`."""
        if card is not None:
            manifest = CardManifest(
                manifest_version=MANIFEST_VERSION,
                generated_at=self.world.clock(),
                cards=(card,),
                snapshots=(SnapshotReference.of(article or build_source_snapshot()),),
            )
            self.results.write(job_id, manifest=serialize_manifest(manifest), document=self.document)
        self.jobs.claim(job_id, claim_id="a-claim", now=self.world.clock())
        end = CutJobEnd(
            at=self.world.clock(),
            cost=cost,
            failure=failure,
            passage=passage,
            every_word_underlined=every_word_underlined,
            joins_distant_parts=joins_distant_parts if failure is None else None,
            cite_gaps=cite_gaps,
        )
        self.jobs.finish(self.jobs.jobs[job_id], claim_id="a-claim", end=end)

    def _choices(self) -> CutChoices:
        if self.unreadable:
            raise StoreUnavailable("read", "prompts", "synthetic")
        return self.choices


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


RESOURCES: Final = {
    "TUB_CUT_TABLE": "debate-test-tub-cut",
    "TUB_CUT_RESULT_BUCKET": "debate-test-tub-cut-results",
    "TUB_CUT_WORKER_FUNCTION": "debate-test-tub-cut-worker",
}
CUT_CLIENTS: Final = (
    "build_dynamodb_client",
    "build_team_months_client",
    "build_result_bucket_client",
    "build_lambda_client",
)


@pytest.fixture
def deployed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., PilotServices]:
    """The function's own composition root, its clients stubbed, over what Terraform sets today and more."""
    keys = {
        name: base64.b64encode(bytes([n]) * 32).decode() for n, name in enumerate(("current", "previous"))
    }
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    for builder in (
        "build_ssm_client",
        "build_s3_client",
        "build_logs_client",
        "build_cognito_self_service_client",
        *CUT_CLIENTS,
    ):
        monkeypatch.setattr(container, builder, lambda **_named: object())
    monkeypatch.setattr(
        container,
        "read_secure_parameter",
        lambda _client, name: json.dumps(keys) if "cookie" in name else "synthetic-secret",
    )

    def build(**more: str) -> PilotServices:
        return container.build_pilot_services({**REQUIRED_ENVIRONMENT, **more})

    return build


def test_before_its_settings_are_deployed_nobody_reaches_a_web_cut_and_every_other_page_works(
    search_world: Any, deployed: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The deployed function until `v1-e42-t09`: no cut setting, and no permission on the job table.

    A client of any of web cutting's three services would fail there, so making one fails here.
    """

    world = search_world

    def not_permitted(**_named: object) -> object:
        raise AssertionError("the function has no permission for this yet")

    for builder in CUT_CLIENTS:
        monkeypatch.setattr(container, builder, not_permitted)
    world.services = replace(world.services, cutting=deployed().cutting)
    world.app = create_app(world.services)
    world.browser = world.new_browser()
    world.login.add_account("the.coach", "coach")
    world.login.add_account("debater.one", "student", "card-cutting")

    for username in ("the.coach", "debater.one"):
        session = world.use_session(world.session_for(username))
        for path in ("/cut", "/cut/0123456789abcdef0123456789abcdef/status"):
            assert as_answered(world.browser.get(path)) == as_answered(world.browser.get("/no-such-page"))
        assert world.post("/cut", FORM, csrf_token=session.csrf_token).status_code == 404
        for path in ("/", "/search?q=zephyr&event=LD", "/account", "/landscape", "/healthz"):
            assert world.browser.get(path).status_code == 200, path


def test_web_cuttings_clients_are_built_when_a_cut_page_first_asks_and_not_at_the_start(
    search_world: Any, deployed: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e39-t44`: sign-in and search need none of the four, and each takes a cold start's time to build."""
    built: list[str] = []

    class Empty:
        def get_item(self, **_named: object) -> dict[str, object]:
            return {}

    def building(builder: str) -> Callable[..., object]:
        def build(**_named: object) -> object:
            built.append(builder)
            return Empty()

        return build

    for builder in CUT_CLIENTS:
        monkeypatch.setattr(container, builder, building(builder))
    world = search_world
    world.services = replace(
        world.services, cutting=deployed(**RESOURCES, TUB_CUT_DEV_TABLE="debate-dev-tub-cut").cutting
    )
    world.app = create_app(world.services)
    world.browser = world.new_browser()
    world.login.add_account("the.coach", "coach")
    world.use_session(world.session_for("the.coach"))
    assert world.browser.get("/search?q=zephyr&event=LD").status_code == 200
    assert built == []

    for _ in range(2):
        assert world.browser.get("/cut/0123456789abcdef0123456789abcdef/status").status_code == 404

    assert built == ["build_dynamodb_client"]


@pytest.fixture
def starting(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Callable[..., PilotServices]:
    """The composition root with its real clients, which are built and never called: only Parameter
    Store's two answers are a test's."""
    keys = {
        name: base64.b64encode(bytes([n]) * 32).decode() for n, name in enumerate(("current", "previous"))
    }
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "synthetic")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "synthetic")
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setattr(
        container,
        "read_secure_parameter",
        lambda _client, name: json.dumps(keys) if "cookie" in name else "synthetic-secret",
    )
    return lambda **more: container.build_pilot_services({**REQUIRED_ENVIRONMENT, **RESOURCES, **more})


def test_the_start_builds_every_client_it_needs_from_one_aws_session(
    starting: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions: list[CountedSession] = []

    class CountedSession(boto3.session.Session):
        def __init__(self, **arguments: Any) -> None:
            super().__init__(**arguments)
            self.services: list[str] = []
            sessions.append(self)

        def client(self, service_name: Any, **arguments: Any) -> Any:  # type: ignore[override]
            self.services.append(service_name)
            return super().client(service_name, **arguments)

    monkeypatch.setattr(boto3.session, "Session", CountedSession)

    assert starting().cutting is not None

    [session] = sessions
    assert sorted(session.services) == ["cognito-idp", "logs", "s3", "ssm"]


@pytest.mark.parametrize(
    "wrong",
    [
        {"AWS_REGION": "not a region"},
        {"TUB_EVIDENCE_BUCKET": ""},
        {"TUB_PUBLIC_ORIGIN": "not an origin"},
        {"TUB_RESULT_COUNT_CAP": "many"},
        {"TUB_EARLIER_SEASONS": "not a season"},
    ],
    ids=lambda wrong: next(iter(wrong)),
)
def test_a_wrong_setting_still_stops_the_app_at_its_start_and_not_at_a_clients_first_use(
    starting: Callable[..., PilotServices], wrong: dict[str, str]
) -> None:
    """The region is the one setting web cutting's four clients are built from, and the clients that are
    still built at the start are built from it too."""
    with pytest.raises((ConfigurationMissing, InvalidRegionError)):
        starting(**wrong)


@pytest.mark.parametrize("unset", [None, *RESOURCES])
def test_a_web_cut_needs_all_three_settings_and_one_missing_stops_nothing_else(
    deployed: Callable[..., PilotServices], unset: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    services = deployed(**{name: value for name, value in RESOURCES.items() if name != unset})

    assert (services.cutting is not None) is (unset is None)
    assert [record.getMessage() for record in caplog.records if record.name.startswith("debate_api")] == (
        [] if unset is None else [f"web cutting stays closed: {unset} not set"]
    )


@pytest.mark.parametrize("name", [None, "debate-dev-tub-cut"], ids=["before-its-apply", "after-it"])
def test_prods_spending_page_reads_devs_cut_jobs_only_once_it_is_told_their_table(
    deployed: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    """`v1-e42-t29`. Without the name prod's cutting is open as it was, and no client is made for dev."""
    made: list[str] = []
    monkeypatch.setattr(container, "DynamoDbTeamMonths", lambda _client, table: made.append(table))
    given = {} if name is None else {"TUB_CUT_DEV_TABLE": name}

    services = deployed(**{**RESOURCES, "TUB_ENVIRONMENT": "prod", **given})

    assert services.cutting is not None
    assert made == ([] if name is None else [name])


@pytest.mark.parametrize("name", [None, "debate-dev-tub-activity"], ids=["before-its-apply", "after-it"])
def test_the_function_counts_how_the_site_is_used_only_once_it_is_told_the_table(
    deployed: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch, name: str | None
) -> None:
    """`v1-e42-t30`. Its first connection is asked for while it starts, by a read it is allowed anyway."""
    asked: queue.Queue[str] = queue.Queue()

    class Client:
        def query(self, *, TableName: str, **_named: object) -> dict[str, object]:  # noqa: N803
            asked.put(TableName)
            return {}

    monkeypatch.setattr(container, "build_activity_client", lambda **_named: Client())

    services = deployed(**({} if name is None else {"TUB_ACTIVITY_TABLE": name}))

    assert (services.usage is not None) is (name is not None)
    if name is not None:
        assert asked.get(timeout=30) == name


@pytest.mark.parametrize(
    ("given", "keeps"),
    [
        ({}, False),
        ({"TUB_ACTIVITY_TABLE": "debate-dev-tub-activity"}, False),
        ({"TUB_FEATURE_REQUESTS": "on"}, False),
        ({"TUB_ACTIVITY_TABLE": "debate-dev-tub-activity", "TUB_FEATURE_REQUESTS": "on"}, True),
    ],
    ids=["before-both-applies", "before-its-own", "with-no-table", "after-it"],
)
def test_the_function_keeps_feature_requests_only_once_its_own_apply_says_so(
    deployed: Callable[..., PilotServices],
    monkeypatch: pytest.MonkeyPatch,
    given: dict[str, str],
    keeps: bool,
) -> None:
    """`v1-e42-t31`. The table is there after `v1-e42-t30`'s apply, without the permission for requests."""
    monkeypatch.setattr(UsageCounting, "connect", lambda _counting: None)

    assert (deployed(**given).requests is not None) is keeps


def test_the_function_asks_for_reviews_only_once_their_own_apply_says_so(
    deployed: Callable[..., PilotServices], monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e42-t32`. The coach reads them on the requests' page, so they need that one too."""
    monkeypatch.setattr(UsageCounting, "connect", lambda _counting: None)
    table, requests = {"TUB_ACTIVITY_TABLE": "debate-dev-tub-activity"}, {"TUB_FEATURE_REQUESTS": "on"}
    reviews = {"TUB_REVIEWS": "on"}

    asks = [
        deployed(**given).reviews is not None
        for given in (table | requests, table | reviews, requests | reviews, table | requests | reviews)
    ]

    assert asks == [False, False, False, True]


def test_the_cut_form_follows_the_files_the_image_was_built_with(
    deployed: Callable[..., PilotServices],
) -> None:
    cutting = deployed(**RESOURCES, TUB_CUT_FILES=str(REPOSITORY)).cutting

    assert cutting is not None
    assert (cutting.choices().sent_to, bool(cutting.choices().topics)) == (ModelCompany.AMAZON, True)


def test_no_other_environment_variable_opens_cut_jobs(deployed: Callable[..., PilotServices]) -> None:
    named = ("TUB_CUTTING", "TUB_CUT", "TUB_CUT_ENABLED", "DEBATE_CUTTING")

    assert deployed(**dict.fromkeys(named, "on")).cutting is None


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

    assert under_cut == {
        "/cut",
        "/cut/{job_id}",
        "/cut/{job_id}/status",
        "/cut/{job_id}/copy",
        "/cut/{job_id}/card.docx",
        "/cut/{job_id}/cite",
        "/cut/{job_id}/delete",
    }
    assert {path for path, access in ROUTE_ACCESS.items() if access is Access.CUTTING} == under_cut


# ------------------------------------------------------------------------------------------------
# Open: only for an account given cutting (the routes themselves: test_auth_authorization_matrix.py)
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", CUT_PATHS)
def test_an_account_not_given_cutting_finds_no_cut_job_page(cutting: OpenCutting, path: str) -> None:
    cutting.student("debater.one", granted=False)

    assert as_answered(cutting.world.browser.get(path)) == as_answered(
        cutting.world.browser.get("/no-such-page")
    )


# ------------------------------------------------------------------------------------------------
# Starting one
# ------------------------------------------------------------------------------------------------


def test_a_cut_job_is_queued_for_the_student_who_asked(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")

    answer = cutting.submit(session, link="https%3A%2F%2Fexample.org%2Fa%3Fb%3D1")

    assert answer.status_code == 202
    location = answer.json()["location"]
    assert answer.json() == {"location": location}
    job_id = location.removeprefix("/cut/")
    job = cutting.jobs.jobs[job_id]
    assert (job.owner, job.owner_role, job.username) == (session.subject, Role.STUDENT, "debater.one")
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
    assert answer.json()["message"].endswith(".")
    assert "example.org" not in answer.text and "aaaa" not in answer.text
    assert (cutting.jobs.jobs, cutting.starter.calls) == ({}, [])


def test_a_web_cut_that_is_refused_says_why_and_a_seventh_in_the_hour_when_to_come_back(
    cutting: OpenCutting,
) -> None:
    session = cutting.student("debater.one")
    for _ in range(6):
        assert cutting.submit(session, link="https%3A%2F%2Fexample.org%3A8443%2Fa").status_code == 400

    seventh = cutting.submit(session)
    cutting.jobs.on = False
    turned_off = cutting.submit(session)

    assert seventh.status_code == 429
    assert seventh.json()["message"].startswith("You've asked for 6 cuts this hour. Try again at ")
    assert turned_off.status_code == 409
    assert turned_off.json() == {"message": "Your coach has turned off card cutting for now."}
    assert (cutting.jobs.jobs, cutting.starter.calls) == ({}, [])


def at_the_days_dollars(cutting: OpenCutting, session: Session) -> None:
    cutting.end(cutting.submitted(session), failure=CutFailure.NO_VERIFIED_CARD, cost=CutCost(800_000))


def test_the_coach_in_dev_is_refused_at_the_limit_and_starts_one_more_web_cut_by_choosing_it(
    world: Any,
) -> None:
    """`v1-e42-t18`. The refusal has what the page needs to offer the choice."""
    cutting = OpenCutting(world, caps=WEB_CUT_CAPS["dev"])
    session = cutting.coach()
    at_the_days_dollars(cutting, session)

    without_it = cutting.submit(session, token="synthetic-token-0002")
    chosen = cutting.submit(session, token="synthetic-token-0002", past_limit="yes")

    assert without_it.status_code == 409
    assert without_it.json() == {
        "message": "You've used today's cuts. You can cut again tomorrow.",
        "past_limit": "Your $1.50 a day has no room for another cut, which may cost up to $0.75. "
        "So far today: 1 cut counted and $0.80 spent.",
    }
    assert chosen.status_code == 202
    assert cutting.jobs.jobs[chosen.json()["location"].removeprefix("/cut/")].past_limit


@pytest.mark.parametrize("who", ["student-in-dev", "student-in-prod", "coach-in-prod"])
def test_a_web_cut_past_the_limit_is_answered_as_an_unknown_field_is_to_anyone_who_may_not_choose_it(
    world: Any, who: str
) -> None:
    """As it was before `v1-e42-t18`. A field that names a role changes nothing either."""
    role, _, environment = who.partition("-in-")
    cutting = OpenCutting(world, caps=WEB_CUT_CAPS[environment])
    session = cutting.coach() if role == "coach" else cutting.student("debater.one")
    at_the_days_dollars(cutting, session)
    before = (dict(cutting.jobs.jobs), dict(cutting.jobs.tallies), dict(cutting.jobs.submissions))

    chosen = cutting.submit(session, token="synthetic-token-0002", past_limit="yes")
    unknown = cutting.submit(session, token="synthetic-token-0002", another="yes")
    as_coach = cutting.submit(session, token="synthetic-token-0002", past_limit="yes", role="coach")

    assert as_answered(chosen) == as_answered(unknown) == as_answered(as_coach)
    assert (chosen.status_code, chosen.json()) == (400, {"message": "Reload the page and try again."})
    assert (cutting.jobs.jobs, cutting.jobs.tallies, cutting.jobs.submissions) == before


def test_a_web_cut_past_the_limit_from_an_account_not_given_cutting_finds_no_page(world: Any) -> None:
    cutting = OpenCutting(world, caps=WEB_CUT_CAPS["dev"])
    session = cutting.student("debater.one", granted=False)

    assert cutting.submit(session, past_limit="yes").status_code == 404
    assert (cutting.jobs.jobs, cutting.jobs.tallies, cutting.jobs.submissions) == ({}, {}, {})


def test_a_web_cut_given_or_taken_away_takes_effect_within_five_minutes(cutting: OpenCutting) -> None:
    cutting.student("debater.one", granted=False)
    groups = cutting.world.login.accounts["debater.one"].groups

    def finds_the_page() -> bool:
        cutting.world.clock.advance(timedelta(minutes=5))
        answer = cutting.world.browser.get(f"/cut/{'0' * 32}/status")
        # A job nobody has and a page nobody has look alike, so ask whether the table was read.
        assert answer.status_code == 404
        read = "read" in cutting.jobs.calls
        cutting.jobs.calls.clear()
        return read

    assert not finds_the_page()
    groups.add("card-cutting")
    assert finds_the_page()
    groups.discard("card-cutting")
    assert not finds_the_page()


def on_the_authenticator_page(cutting: OpenCutting, *, granted: bool) -> set[str]:
    """A new debater signed in as far as the site's own authenticator page. Returns the account's groups."""
    groups = ["student", *(["card-cutting"] if granted else [])]
    account = cutting.world.login.add_account("debater.new", *groups, has_authenticator=False)
    cutting.world.sign_in("debater.new")
    assert cutting.world.browser.get("/account/authenticator").status_code == 200
    return cast(set[str], account.groups)


def finish_the_authenticator_page(cutting: OpenCutting) -> None:
    world = cutting.world
    enrolment = world.sealer.open(ENROLMENT_COOKIE, world.browser.cookies.get(ENROLMENT_COOKIE))
    code = {"code": world.good_authenticator_code}
    answer = world.post("/account/authenticator", code, csrf_token=enrolment["csrf_token"])
    assert answer.status_code == 200


@pytest.mark.parametrize(
    ("at_sign_in", "at_the_end"),
    [(True, True), (False, False), (True, False), (False, True)],
    ids=["given", "never-given", "taken-back-on-the-page", "given-on-the-page"],
)
def test_an_enrolment_ends_with_the_web_cuts_the_account_has_then(
    cutting: OpenCutting, at_sign_in: bool, at_the_end: bool
) -> None:
    groups = on_the_authenticator_page(cutting, granted=at_sign_in)
    (groups.add if at_the_end else groups.discard)("card-cutting")
    asked_before = len(cutting.world.login.token_requests)

    finish_the_authenticator_page(cutting)

    # The right is read from the one answer that finishing the page always asked for.
    assert len(cutting.world.login.token_requests) == asked_before + 1
    assert cutting.world.browser.get("/cut").status_code == (200 if at_the_end else 404)
    assert ('href="/cut"' in cutting.world.browser.get("/account").text) is at_the_end


def test_web_cuts_taken_away_after_an_enrolment_are_gone_five_minutes_after_it(cutting: OpenCutting) -> None:
    groups = on_the_authenticator_page(cutting, granted=True)
    cutting.world.clock.advance(timedelta(minutes=10))
    finish_the_authenticator_page(cutting)
    groups.discard("card-cutting")

    cutting.world.clock.advance(timedelta(minutes=4, seconds=59))
    assert cutting.world.browser.get("/cut").status_code == 200
    cutting.world.clock.advance(timedelta(seconds=1))
    assert cutting.world.browser.get("/cut").status_code == 404


@pytest.mark.parametrize("more", [{}, {"card_cutting": True}], ids=["from-before", "claiming-the-right"])
def test_an_enrolment_cookie_opens_the_page_and_gives_no_web_cuts_by_itself(
    cutting: OpenCutting, more: dict[str, object]
) -> None:
    world = cutting.world
    account = world.login.add_account("debater.new", "student", has_authenticator=False)
    # Written out, so that a field the app comes to need cannot slip in: what the cookie held before.
    held = {
        "subject": account.subject,
        "username": "debater.new",
        "role": "student",
        "email_second_factor": False,
        "started_at": world.clock().timestamp(),
        "return_to": "/",
        "csrf_token": "synthetic-csrf-token",
        "refresh_token": world.login.issue_refresh_token("debater.new"),
        **more,
    }
    sealed = world.sealer.seal(ENROLMENT_COOKIE, held)
    changed = sealed[:-4] + ("A" if sealed[-4] != "A" else "B") + sealed[-3:]

    world.browser.cookies.set(ENROLMENT_COOKIE, changed, domain="tub.example.test")
    refused = world.browser.get("/account/authenticator")
    assert refused.status_code == 302 and refused.headers["location"].startswith(world.authorize_url)

    world.browser.cookies.clear()
    world.browser.cookies.set(ENROLMENT_COOKIE, sealed, domain="tub.example.test")
    assert world.browser.get("/account/authenticator").status_code == 200
    finish_the_authenticator_page(cutting)
    assert world.browser.get("/account").status_code == 200
    assert world.browser.get("/cut").status_code == 404


@pytest.mark.parametrize("granted", [True, False])
def test_a_sign_in_finds_whether_the_account_was_given_web_cuts(world: Any, granted: bool) -> None:
    world.login.add_account("debater.one", "student", *(["card-cutting"] if granted else []))

    world.sign_in("debater.one")

    assert world.session_cookie().card_cutting is granted


def test_a_session_from_before_web_cuts_stays_signed_in_without_them(world: Any) -> None:
    session = world.signed_in_student()
    older = {name: value for name, value in session_payload(session).items() if name != "card_cutting"}
    world.browser.cookies.set(
        SESSION_COOKIE, world.sealer.seal(SESSION_COOKIE, older), domain="tub.example.test"
    )

    assert world.browser.get("/account").status_code == 200
    assert not world.session_cookie().card_cutting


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
    cutting.starter.refuses = broken == "start"
    if broken == "create":
        cutting.jobs.failing.add("create")

    answer = cutting.submit(session)

    assert answer.status_code == 503
    assert answer.json() == {"message": "The cut could not be started. Try again in a minute."}


# ------------------------------------------------------------------------------------------------
# Reading one: only its owner
# ------------------------------------------------------------------------------------------------


def test_a_cut_jobs_status_follows_it_to_its_end_and_never_carries_a_card(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")
    job_id = cutting.submitted(session)
    status = f"/cut/{job_id}/status"

    assert cutting.world.browser.get(status).json() == {"final": False, "message": "Waiting to start."}

    cutting.jobs.claim(job_id, claim_id="a-claim", now=cutting.world.clock())
    cutting.jobs.record_stage(job_id, claim_id="a-claim", stage=CutStage.SEARCHING)
    assert cutting.world.browser.get(status).json() == {"final": False, "message": "Searching for articles."}

    cutting.end(job_id, card=build_card(verification_status=VerificationStatus.VERIFIED))
    assert cutting.world.browser.get(status).json() == {"final": True}


def test_no_answer_about_a_cut_job_is_ever_stored(cutting: OpenCutting) -> None:
    """`test_exposure.py` asks the same of these routes closed, as they are until `v1-e42-t09`."""
    session = cutting.student("debater.one")
    queued = cutting.submit(session)
    refused = cutting.submit(session, token="synthetic-token-0003", sentence="")
    status = cutting.world.browser.get(f"{queued.json()['location']}/status")
    unknown = cutting.world.browser.get("/cut/0123456789abcdef0123456789abcdef/status")
    running = cutting.submit(session, token="synthetic-token-0002")
    cutting.starter.refuses = True
    unstarted = cutting.submit(cutting.student("debater.two"))

    answers = [queued, refused, status, unknown, running, unstarted]
    assert [answer.status_code for answer in answers] == [202, 400, 200, 404, 409, 503]
    assert {answer.headers["cache-control"] for answer in answers} == {PRIVATE_NO_STORE}


@pytest.mark.parametrize("reader", ["student", "coach"])
def test_someone_elses_cut_job_answers_exactly_as_one_that_does_not_exist(
    cutting: OpenCutting, reader: str
) -> None:
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.world.login.add_account("another.one", reader)
    cutting.student("another.one")

    theirs = as_answered(cutting.world.browser.get(f"/cut/{job_id}/status"))

    assert theirs == as_answered(cutting.world.browser.get(f"/cut/{'0' * 32}/status"))
    assert theirs == as_answered(cutting.world.browser.get("/cut/not-an-id/status"))
    assert theirs == as_answered(cutting.world.browser.get("/no-such-page"))
    assert theirs[0] == 404


def test_a_cut_job_past_its_seven_days_answers_as_one_that_does_not_exist(cutting: OpenCutting) -> None:
    job_id = cutting.submitted(cutting.student("debater.one"))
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
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.jobs.failing.add("read")

    answer = cutting.world.browser.get(f"/cut/{job_id}/status")

    assert answer.status_code == 503
    assert answer.json() == {"message": "The cut could not be looked up right now. Try again in a minute."}
