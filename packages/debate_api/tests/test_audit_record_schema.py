"""The committed audit-record schema and the code that writes records, held together (`v1-e39-t07`, ac2).

`docs/data/tub-audit-record.schema.json` is what a reader of the 400-day audit log is promised. The
drift half checks it against :mod:`debate_core.application.tub.audit` from both sides, from
hand-written expectations: the actions, the fields, the card pattern. The forbidden half builds a
record for every action, the way the code that writes it does, after an event full of things a
record must never hold (a fixture school, team code, query, URL, token, username, email address
and card text), and shows none of them in it. The schema refuses each forbidden field by name.

`conftest.FakeAuditSink` also validates every record the app writes in any test of this package.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import UTC, date, datetime
from functools import cache
from pathlib import Path
from typing import Any, Final

import pytest
from jsonschema import Draft202012Validator, ValidationError

from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.coach import CuttingControl
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutCost, CutJobEnd
from debate_core.application.cut_jobs.runner import CutJobRunner, CutPipeline
from debate_core.application.cut_jobs.service import CutJobService, CutRequest
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.application.cut_jobs.stops import CutStops
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.cut_jobs.team_spending import TeamSpending
from debate_core.application.ports.tub import DirectoryAccount
from debate_core.application.tub.access_audit import AccessAuditService
from debate_core.application.tub.accounts import AccountAdministration
from debate_core.application.tub.audit import (
    CARD_REFERENCE_PATTERN,
    MAX_DOWNLOAD_CARDS,
    AuditAction,
    AuditRecord,
)
from debate_core.application.tub.feature_requests import RequestSent
from debate_core.application.tub.identity import Role, TemporaryPassword
from debate_core.application.tub.removal import AccountRemoval
from debate_core.application.tub.request_pages import CoachsRequests, RequestSending
from debate_core.application.tub.review_pages import CoachsReviews, ReviewAnswering
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage_page import SiteUsage
from debate_core.domain import VerificationStatus
from debate_core.domain.landscape_pages import LandscapePage
from debate_core.evidence.manifest import (
    MANIFEST_VERSION,
    CardManifest,
    SnapshotReference,
    serialize_manifest,
)
from debate_core.testing.builders import build_card, build_citation, build_source_snapshot
from debate_core.testing.fakes.cut_jobs import (
    InMemoryCutJobStore,
    InMemoryCutResultStore,
    RecordingCutWorkerStarter,
)
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests
from debate_core.testing.fakes.reviews import InMemoryReviews
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

AUDIT_RECORD_SCHEMA: Final = (
    Path(__file__).resolve().parents[3] / "docs" / "data" / "tub-audit-record.schema.json"
)
NOW: Final = datetime(2026, 11, 2, 15, 0, tzinfo=UTC)
SUBJECT: Final = "0f1e2d3c-4b5a-6978-8796-a5b4c3d2e1f0"
"""A synthetic pool subject, in the UUID shape Cognito gives one."""
COACH_SUBJECT: Final = "1a2b3c4d-5e6f-7081-92a3-b4c5d6e7f809"

ACTIONS: Final = (
    "account-added",
    "accounts-listed",
    "account-reset",
    "account-disabled",
    "account-enabled",
    "account-removed",
    "email-second-factor-allowed",
    "email-second-factor-withdrawn",
    "card-cutting-allowed",
    "card-cutting-withdrawn",
    "cutting-turned-on",
    "cutting-turned-off",
    "backup-email-added",
    "backup-email-removed",
    "authenticator-registered",
    "session-ended-no-second-factor",
    "searched",
    "card-viewed",
    "card-copied",
    "cards-downloaded",
    "landscape-viewed",
    "cut-requested",
    "cut-finished",
    "cut-copied",
    "cut-downloaded",
    "student-cuts-listed",
    "student-cut-viewed",
    "one-students-cuts-listed",
    "cut-spending-viewed",
    "usage-counts-viewed",
    "student-cutting-stopped",
    "student-cutting-given-back",
    "feature-requests-viewed",
    "feature-request-marked-done",
    "feature-request-deleted",
    "reviews-viewed",
    "review-deleted",
)
FIELDS: Final = {
    "format_version",
    "time",
    "action",
    "actor_role",
    "actor_subject",
    "account_subject",
    "count",
    "cards",
    "caselist",
    "snapshot",
    "page",
    "cut_job",
    "cut_input",
    "cut_outcome",
    "cut_cost_microusd",
    "cut_cost_unknown",
    "cut_past_limit",
    "feature_request",
    "review",
}

# What the event around a record held, every one of which a record must never hold.
SCHOOL, TEAM, QUERY = "Maple Grove", "QX", "zephyr Maple Grove QX"
URL: Final = "https://tub.example.test/search?q=zephyr+Maple+Grove+QX"
TOKEN: Final = "refresh-synthetic-0123456789"
USERNAME, EMAIL = "debater.audited", "debater.audited@example.test"
CARD_TEXT: Final = "Zephyr winds raise granite costs."
IP_ADDRESS: Final = "203.0.113.7"
FORBIDDEN_VALUES: Final = (SCHOOL, TEAM, QUERY, URL, TOKEN, USERNAME, EMAIL, CARD_TEXT, IP_ADDRESS, "zephyr")
FORBIDDEN_FIELDS: Final = (
    "query",
    "q",
    "url",
    "path",
    "token",
    "refresh_token",
    "name",
    "username",
    "email",
    "school",
    "team_code",
    "text",
    "card_text",
    "ip",
    "ip_address",
    "filters",
    "cursor",
    "sentence",
    "link",
    "title",
    "tag",
    "words",
    "helped",
)
CARDS: Final = (f"hsld26/{1:064x}", f"openev/{3:064x}")


def schema() -> dict[str, Any]:
    return json.loads(AUDIT_RECORD_SCHEMA.read_text(encoding="utf-8"))


@cache
def audit_record_validator() -> Draft202012Validator:
    Draft202012Validator.check_schema(schema())
    return Draft202012Validator(schema())


# ------------------------------------------------------------------------------------------------
# Drift: the schema and the code say the same thing
# ------------------------------------------------------------------------------------------------


def test_audit_schema_is_a_valid_draft_2020_12_schema_that_allows_no_other_field() -> None:
    audit_record_validator()
    committed = schema()
    assert committed["additionalProperties"] is False
    assert set(committed["properties"]) == FIELDS
    assert committed["required"] == ["format_version", "time", "action", "actor_role"]


def test_audit_schema_names_every_action_the_code_has_and_no_other() -> None:
    assert tuple(schema()["properties"]["action"]["enum"]) == ACTIONS
    assert tuple(action.value for action in AuditAction) == ACTIONS


def test_audit_record_has_exactly_the_schemas_fields() -> None:
    assert {"format_version"} | {field.name for field in dataclasses.fields(AuditRecord)} == FIELDS


def test_audit_schema_names_every_landscape_page_kind_the_code_has_and_no_other() -> None:
    assert schema()["properties"]["page"]["enum"] == [
        "caselists",
        "report",
        "report-part",
        "report-argument",
        "school-view",
        "school",
        "team",
        "position",
    ]
    assert [page.value for page in LandscapePage] == schema()["properties"]["page"]["enum"]


def test_audit_schema_names_a_card_as_the_code_does() -> None:
    cards = schema()["properties"]["cards"]
    assert cards["items"]["pattern"] == CARD_REFERENCE_PATTERN == "^(?:[a-z]+[0-9]{2}|openev)/[0-9a-f]{64}$"
    assert cards["maxItems"] == MAX_DOWNLOAD_CARDS == 30
    assert schema()["properties"]["format_version"] == {"const": 1}
    assert schema()["properties"]["actor_role"]["enum"] == [role.value for role in Role]


# ------------------------------------------------------------------------------------------------
# Every action, as the code that writes it builds it
# ------------------------------------------------------------------------------------------------


class Directory:
    """One synthetic account, for the coach's commands."""

    def __init__(self) -> None:
        self.account = DirectoryAccount(
            username=USERNAME, subject=SUBJECT, groups=frozenset({"student"}), enabled=True
        )

    def create(self, username: str, temporary_password: TemporaryPassword) -> str:
        return SUBJECT

    def has_group(self, group: str) -> bool:
        return True

    def add_to_group(self, username: str, group: str) -> None: ...

    def remove_from_group(self, username: str, group: str) -> None: ...

    def get(self, username: str) -> DirectoryAccount:
        return self.account

    def list_accounts(self) -> Sequence[DirectoryAccount]:
        return [self.account]

    def set_temporary_password(self, username: str, temporary_password: TemporaryPassword) -> None: ...

    def remove_authenticator(self, username: str) -> None: ...

    def sign_out_everywhere(self, username: str) -> None: ...

    def disable(self, username: str) -> None: ...

    def enable(self, username: str) -> None: ...

    def delete(self, username: str) -> None: ...


class Sink:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []

    def record(self, record: AuditRecord) -> None:
        self.records.append(record)


def session() -> Session:
    return Session(
        subject=SUBJECT,
        username=USERNAME,
        role=Role.STUDENT,
        email_second_factor=False,
        started_at=NOW,
        last_seen_at=NOW,
        revalidated_at=NOW,
        csrf_token="csrf-synthetic",
        refresh_token=TOKEN,
    )


def every_action() -> dict[str, AuditRecord]:
    """One record per action. The coach's twelve and the four access records come from the code that
    writes them; the student's four account records are built as `account_page.py` and `sign_in.py`
    build theirs (the actor's own subject, as actor and account), since driving those flows here
    would only repeat `v1-e39-t05`'s tests, whose records `FakeAuditSink` already validates."""
    sink = Sink()
    accounts = AccountAdministration(
        directory=Directory(),
        audit=sink,
        clock=lambda: NOW,
        stops=InMemoryCutJobStore,
        new_password=lambda: TemporaryPassword("Synthetic-pass-1"),
    )
    accounts.add(USERNAME, Role.STUDENT)
    accounts.list()
    accounts.reset(USERNAME)
    accounts.disable(USERNAME)
    accounts.enable(USERNAME)
    AccountRemoval(
        directory=Directory(),
        jobs=InMemoryCutJobStore(),
        results=InMemoryCutResultStore(),
        counts=InMemoryUsageCounts(),
        requests=InMemoryFeatureRequests(),
        reviews=InMemoryReviews(),
        audit=sink,
        clock=lambda: NOW,
    ).remove(USERNAME)
    accounts.set_email_second_factor(USERNAME, allowed=True)
    accounts.set_email_second_factor(USERNAME, allowed=False)
    accounts.give_cutting(USERNAME)
    accounts.take_cutting_back(USERNAME)
    switch = CuttingControl(switch=InMemoryCutJobStore(), audit=sink, clock=lambda: NOW)
    switch.turn(on=True)
    switch.turn(on=False)
    access = AccessAuditService(audit=sink, clock=lambda: NOW)
    access.searched(session(), 7)
    access.card_viewed(session(), "hsld26", f"{1:064x}")
    access.card_copied(session(), "hsld26", f"{1:064x}")
    access.cards_downloaded(session(), [("hsld26", f"{1:064x}"), ("openev", f"{3:064x}")])
    access.landscape_viewed(session(), LandscapePage.SCHOOL, "hspolicy26", date(2026, 10, 20))
    for action in (
        AuditAction.BACKUP_EMAIL_ADDED,
        AuditAction.BACKUP_EMAIL_REMOVED,
        AuditAction.AUTHENTICATOR_REGISTERED,
        AuditAction.SESSION_ENDED_NO_SECOND_FACTOR,
    ):
        sink.record(
            AuditRecord(
                time=NOW,
                action=action,
                actor_role=Role.STUDENT,
                actor_subject=SUBJECT,
                account_subject=SUBJECT,
            )
        )
    cut_job_records(sink)
    feature_request_records(sink)
    review_records(sink)
    return {record.action.value: record for record in sink.records}


def feature_request_records(sink: Sink) -> None:
    """A request whose words and username are what a record may not hold, listed, marked and deleted."""
    store = InMemoryFeatureRequests()
    sending = RequestSending(store=store, clock=lambda: NOW)
    typed = f"{CARD_TEXT} {URL} {QUERY} {EMAIL}"
    assert sending.send(session(), form_token="synthetic-token-0003", typed=typed) is RequestSent.SENT
    coachs = CoachsRequests(store=store, audit=sink, clock=lambda: NOW)
    (listed,) = coachs.page(subject=COACH_SUBJECT, role=Role.COACH).requests
    assert (listed.username, listed.words) == (USERNAME, typed)
    assert coachs.mark_done(listed.key, subject=COACH_SUBJECT, role=Role.COACH)
    assert coachs.delete(listed.key, subject=COACH_SUBJECT, role=Role.COACH)


def review_records(sink: Sink) -> None:
    """A review whose words, answer and username are what a record may not hold, listed and deleted."""
    store, asking = InMemoryReviews(), "0" * 31 + "7"
    assert store.ask(SUBJECT, asking, at=NOW)
    typed = f"{CARD_TEXT} {URL} {QUERY} {EMAIL}"
    ReviewAnswering(store=store, clock=lambda: NOW).send(
        session(), asking=asking, helped="not-at-all", typed=typed
    )
    coachs = CoachsReviews(store=store, audit=sink, clock=lambda: NOW)
    (listed,) = coachs.page(subject=COACH_SUBJECT, role=Role.COACH).reviews
    assert (listed.username, listed.words) == (USERNAME, typed)
    assert coachs.delete(listed.key, subject=COACH_SUBJECT, role=Role.COACH)


def cut_job_records(sink: Sink) -> None:
    """A cut asked for with a sentence and a link, and finished: the tub's record and the worker's. Then one
    whose card, article and request all hold what a record may not, copied and downloaded, and listed and
    opened by the coach."""
    jobs, results, worker = InMemoryCutJobStore(), InMemoryCutResultStore(), RecordingCutWorkerStarter()
    jobs.on = True
    service = CutJobService(
        jobs=jobs,
        results=results,
        worker=worker,
        audit=sink,
        clock=lambda: NOW,
        caps=WEB_CUT_CAPS["dev"],
        choices=lambda: CutChoices(topics=(), card_types=(), sent_to=ModelCompany.AMAZON),
    )
    asked = CutRequest(
        submission_token="synthetic-token-0001", sentence=CARD_TEXT, topic_id="ld-2027", link=URL
    )
    service.submit(asked, subject=SUBJECT, username=USERNAME, role=Role.STUDENT)

    @asynccontextmanager
    async def refuses_to_open(**_: object) -> AsyncGenerator[CutPipeline]:
        raise RuntimeError(f"{CARD_TEXT} {URL}")
        yield

    runner = CutJobRunner(
        jobs=jobs,
        results=InMemoryCutResultStore(),
        audit=sink,
        clock=lambda: NOW,
        open_pipeline=refuses_to_open,
    )
    asyncio.run(runner.run(worker.started[0]))

    job_id = service.submit(
        replace(asked, submission_token="synthetic-token-0002"),
        subject=SUBJECT,
        username=USERNAME,
        role=Role.STUDENT,
    )
    card = build_card(
        verification_status=VerificationStatus.VERIFIED,
        tag=CARD_TEXT,
        evidence_text=CARD_TEXT,
        evidence_end_offset=len(CARD_TEXT),
        citation=build_citation(title=CARD_TEXT, canonical_url=URL),
    )
    manifest = CardManifest(
        manifest_version=MANIFEST_VERSION,
        generated_at=NOW,
        cards=(card,),
        snapshots=(SnapshotReference.of(build_source_snapshot(canonical_url=URL)),),
    )
    results.write(job_id, manifest=serialize_manifest(manifest), document=CARD_TEXT.encode())
    jobs.claim(job_id, claim_id="a-claim", now=NOW)
    end = CutJobEnd(at=NOW, cost=CutCost(104_000), joins_distant_parts=False)
    jobs.finish(jobs.jobs[job_id], claim_id="a-claim", end=end)
    copied = service.copy(job_id, subject=SUBJECT, role=Role.STUDENT)
    assert copied is not None and copied.text == CARD_TEXT
    assert service.document(job_id, subject=SUBJECT, role=Role.STUDENT) == CARD_TEXT.encode()
    students = StudentCuts(jobs=jobs, results=results, audit=sink, clock=lambda: NOW)
    (debater,) = students.debaters(subject=COACH_SUBJECT, role=Role.COACH)
    page = students.page(debater.account, subject=COACH_SUBJECT, role=Role.COACH)
    assert debater.username == USERNAME and page is not None and len(page.cuts) == 2
    spending = TeamSpending(jobs=jobs, audit=sink, clock=lambda: NOW, environment="dev")
    (row,) = spending.page(subject=COACH_SUBJECT, role=Role.COACH).rows
    assert (row.username, row.cuts) == (USERNAME, 1), "the one that failed for nothing isn't counted"
    counts = InMemoryUsageCounts()
    counts.signed_in(SUBJECT, USERNAME, NOW.date())
    [used] = (
        SiteUsage(counts=counts, audit=sink, clock=lambda: NOW)
        .page(subject=COACH_SUBJECT, role=Role.COACH)
        .debaters
    )
    assert used.username == USERNAME
    opened = students.cut(job_id, subject=COACH_SUBJECT, role=Role.COACH)
    assert opened is not None and (opened.student, opened.sentence) == (USERNAME, CARD_TEXT)
    stops = CutStops(jobs=jobs, audit=sink, clock=lambda: NOW)
    assert stops.stop(job_id, subject=COACH_SUBJECT, role=Role.COACH)
    assert stops.give_back(job_id, subject=COACH_SUBJECT, role=Role.COACH)


EVERY_ACTION: Final = every_action()
CUT: Final[dict[str, Any]] = {
    "action": AuditAction.CUT_REQUESTED,
    "cut_job": "0" * 32,
    "cut_input": "link",
}
FINISHED: Final[dict[str, Any]] = {
    **CUT,
    "action": AuditAction.CUT_FINISHED,
    "cut_outcome": "DONE",
    "cut_cost_microusd": 5,
}
OPENED: Final[dict[str, Any]] = {
    "action": AuditAction.STUDENT_CUT_VIEWED,
    "actor_role": Role.COACH,
    "cut_job": "0" * 32,
}
STOP: Final[dict[str, Any]] = {
    "action": AuditAction.STUDENT_CUTTING_GIVEN_BACK,
    "actor_role": Role.COACH,
    "account_subject": SUBJECT,
}
DELETED: Final[dict[str, Any]] = {
    "action": AuditAction.FEATURE_REQUEST_DELETED,
    "actor_role": Role.COACH,
    "feature_request": "0" * 32,
}
REVIEW_DELETED: Final[dict[str, Any]] = {
    "action": AuditAction.REVIEW_DELETED,
    "actor_role": Role.COACH,
    "review": "0" * 32,
}
LISTED: Final[dict[str, Any]] = {
    "action": AuditAction.ONE_STUDENTS_CUTS_LISTED,
    "actor_role": Role.COACH,
    "account_subject": SUBJECT,
}


def test_audit_every_action_has_a_record() -> None:
    assert sorted(EVERY_ACTION) == sorted(ACTIONS)


@pytest.mark.parametrize("action", ACTIONS)
def test_audit_every_actions_record_meets_the_schema_and_holds_no_forbidden_value(action: str) -> None:
    line = EVERY_ACTION[action].to_json()
    record = json.loads(line)

    audit_record_validator().validate(record)
    assert set(record) <= FIELDS
    assert not set(record) & set(FORBIDDEN_FIELDS)
    for value in FORBIDDEN_VALUES:
        assert value.lower() not in line.lower(), value


def test_audit_the_access_records_carry_exactly_their_fields() -> None:
    shapes = {action: set(json.loads(EVERY_ACTION[action].to_json())) for action in ACTIONS[-21:]}

    common = {"format_version", "time", "action", "actor_role", "actor_subject"}
    assert shapes == {
        "searched": common | {"count"},
        "card-viewed": common | {"cards"},
        "card-copied": common | {"cards"},
        "cards-downloaded": common | {"cards"},
        "landscape-viewed": common | {"caselist", "snapshot", "page"},
        "cut-requested": common | {"cut_job", "cut_input"},
        **dict.fromkeys(
            ("cut-finished", "cut-copied", "cut-downloaded"),
            common | {"cut_job", "cut_input", "cut_outcome", "cut_cost_microusd"},
        ),
        "student-cuts-listed": common,
        "student-cut-viewed": common | {"cut_job"},
        "one-students-cuts-listed": common | {"account_subject"},
        "cut-spending-viewed": common,
        "usage-counts-viewed": common,
        "student-cutting-stopped": common | {"account_subject"},
        "student-cutting-given-back": common | {"account_subject"},
        "feature-requests-viewed": common,
        "feature-request-marked-done": common | {"feature_request"},
        "feature-request-deleted": common | {"feature_request"},
        "reviews-viewed": common,
        "review-deleted": common | {"review"},
    }
    assert json.loads(EVERY_ACTION["landscape-viewed"].to_json())["page"] == "school"
    assert json.loads(EVERY_ACTION["cards-downloaded"].to_json())["cards"] == list(CARDS)


def test_audit_a_coachs_cut_job_past_the_limit_says_so_and_any_other_says_nothing() -> None:
    """`v1-e42-t18`: so a record from before it reads as within the limit."""
    past = AuditRecord(
        time=NOW, actor_role=Role.COACH, actor_subject=COACH_SUBJECT, **{**CUT, "cut_past_limit": True}
    )

    written = json.loads(past.to_json())

    audit_record_validator().validate(written)
    assert written["cut_past_limit"] is True
    assert "cut_past_limit" not in json.loads(EVERY_ACTION["cut-requested"].to_json())


def test_audit_a_cut_job_of_unknown_cost_says_so_and_gives_no_number() -> None:
    record = AuditRecord(
        time=NOW,
        actor_role=Role.STUDENT,
        actor_subject=SUBJECT,
        **{**FINISHED, "cut_cost_microusd": None, "cut_cost_unknown": True},
    )

    written = json.loads(record.to_json())

    audit_record_validator().validate(written)
    assert written["cut_cost_unknown"] is True
    assert "cut_cost_microusd" not in written


# ------------------------------------------------------------------------------------------------
# What the schema refuses
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("field", FORBIDDEN_FIELDS)
def test_audit_schema_refuses_a_record_with_a_forbidden_field(field: str) -> None:
    record = json.loads(EVERY_ACTION["searched"].to_json())
    record[field] = QUERY

    with pytest.raises(ValidationError):
        audit_record_validator().validate(record)


@pytest.mark.parametrize(
    ("action", "change"),
    [
        pytest.param("card-viewed", {"cards": list(CARDS)}, id="a view of two cards"),
        pytest.param(
            "card-copied", {"cards": [f"hsld26/{1:064x} {SCHOOL}"]}, id="a card reference with words"
        ),
        pytest.param("card-viewed", {"count": 1}, id="a view with a count"),
        pytest.param("searched", {"cards": [CARDS[0]]}, id="a search naming a card"),
        pytest.param("searched", {"count": -1}, id="a negative count"),
        pytest.param("cards-downloaded", {"cards": [CARDS[0]] * 31}, id="a download of 31 cards"),
        pytest.param("account-added", {"cards": [CARDS[0]]}, id="an account change naming a card"),
        pytest.param("searched", {"actor_subject": f"{USERNAME} {EMAIL}"}, id="a subject with words"),
        pytest.param("searched", {"time": "2026-11-02 15:00"}, id="a time not in UTC seconds"),
        pytest.param("landscape-viewed", {"page": f"school {SCHOOL}"}, id="a landscape page naming a school"),
        pytest.param("landscape-viewed", {"page": "school/maple-grove"}, id="a landscape page with a path"),
        pytest.param(
            "landscape-viewed", {"page": "report-part negative"}, id="a report part naming its part"
        ),
        pytest.param("landscape-viewed", {"caselist": "hspolicy26 Maple Grove"}, id="a caselist with words"),
        pytest.param("landscape-viewed", {"snapshot": "last week"}, id="a snapshot that is no date"),
        pytest.param("landscape-viewed", {"cards": [CARDS[0]]}, id="a landscape page naming a card"),
        pytest.param("landscape-viewed", {"count": 3}, id="a landscape page with a count"),
        pytest.param("landscape-viewed", {"page": "caselists"}, id="the caselists naming a bundle"),
        pytest.param("searched", {"page": "report"}, id="a search naming a landscape page"),
        pytest.param("card-viewed", {"caselist": "hspolicy26"}, id="a card view naming a bundle"),
        pytest.param("cut-requested", {"cut_job": CARD_TEXT}, id="a cut job named by its words"),
        pytest.param("cut-requested", {"cut_input": URL}, id="a cut's input given whole"),
        pytest.param("cut-requested", {"cut_outcome": "DONE"}, id="a cut finished before it started"),
        pytest.param("cut-requested", {"cut_cost_unknown": True}, id="a cut costed before it started"),
        pytest.param("cut-requested", {"cut_past_limit": True}, id="a student's cut past the limit"),
        pytest.param("cut-requested", {"cards": [CARDS[0]]}, id="a cut naming a card of the store"),
        pytest.param("cut-finished", {"cut_outcome": f"No card for {CARD_TEXT}"}, id="an outcome in words"),
        pytest.param("cut-finished", {"cut_cost_unknown": True}, id="a cost both known and unknown"),
        pytest.param("cut-finished", {"cut_cost_microusd": -1}, id="a negative cost"),
        pytest.param("cut-finished", {"cut_cost_microusd": 0.5}, id="a cost in part units"),
        pytest.param("cut-finished", {"count": 1}, id="a cut with a count"),
        pytest.param("searched", {"cut_job": "0" * 32}, id="a search naming a cut job"),
        pytest.param("student-cuts-listed", {"cut_job": "0" * 32}, id="a list of cuts naming one"),
        pytest.param("student-cuts-listed", {"count": 3}, id="a list of cuts with a count"),
        pytest.param("student-cuts-listed", {"actor_role": "student"}, id="a student listing cuts"),
        pytest.param("student-cuts-listed", {"account_subject": SUBJECT}, id="a list naming one student"),
        pytest.param(
            "one-students-cuts-listed", {"account_subject": USERNAME}, id="one student's list by username"
        ),
        pytest.param("one-students-cuts-listed", {"cut_job": "0" * 32}, id="one student's list naming a cut"),
        pytest.param("one-students-cuts-listed", {"actor_role": "student"}, id="a student listing another's"),
        pytest.param("usage-counts-viewed", {"actor_role": "student"}, id="a student opening the counts"),
        pytest.param("usage-counts-viewed", {"count": 42}, id="the counts with a count"),
        pytest.param("usage-counts-viewed", {"account_subject": SUBJECT}, id="the counts naming a student"),
        pytest.param("cut-spending-viewed", {"actor_role": "student"}, id="a student opening the spending"),
        pytest.param("cut-spending-viewed", {"count": 42}, id="the spending with a figure"),
        pytest.param("cut-spending-viewed", {"account_subject": SUBJECT}, id="the spending naming a student"),
        pytest.param("student-cut-viewed", {"actor_role": "student"}, id="a student opening one"),
        pytest.param("student-cutting-stopped", {"actor_role": "student"}, id="a student stopping another"),
        pytest.param("student-cutting-stopped", {"cut_job": "0" * 32}, id="a stop naming a cut"),
        pytest.param("student-cutting-given-back", {"account_subject": USERNAME}, id="a stop by username"),
        pytest.param("student-cut-viewed", {"account_subject": SUBJECT}, id="a view naming the student"),
        pytest.param("student-cut-viewed", {"cut_input": "link"}, id="a view saying what was asked"),
        pytest.param("feature-requests-viewed", {"actor_role": "student"}, id="a student reading requests"),
        pytest.param("feature-requests-viewed", {"feature_request": "0" * 32}, id="a list naming a request"),
        pytest.param("feature-request-deleted", {"actor_role": "student"}, id="a student deleting one"),
        pytest.param("feature-request-deleted", {"account_subject": SUBJECT}, id="a deleted one's sender"),
        pytest.param("feature-request-deleted", {"count": 1}, id="a deletion with a count"),
        pytest.param("feature-request-marked-done", {"feature_request": CARD_TEXT}, id="one by its words"),
        pytest.param("searched", {"feature_request": "0" * 32}, id="a search naming a request"),
        pytest.param("reviews-viewed", {"actor_role": "student"}, id="a student reading reviews"),
        pytest.param("reviews-viewed", {"review": "0" * 32}, id="a list naming a review"),
        pytest.param("review-deleted", {"actor_role": "student"}, id="a student deleting a review"),
        pytest.param("review-deleted", {"account_subject": SUBJECT}, id="a deleted review's sender"),
        pytest.param("review-deleted", {"review": CARD_TEXT}, id="a review by its words"),
    ],
)
def test_audit_schema_refuses_a_record_out_of_shape(action: str, change: dict[str, Any]) -> None:
    record = {**json.loads(EVERY_ACTION[action].to_json()), **change}

    with pytest.raises(ValidationError):
        audit_record_validator().validate(record)


@pytest.mark.parametrize(
    "fields",
    [
        pytest.param({"action": AuditAction.CARD_VIEWED, "cards": CARDS}, id="a view of two cards"),
        pytest.param(
            {"action": AuditAction.CARD_COPIED, "cards": ("hsld26/Maple Grove",)}, id="a card with words"
        ),
        pytest.param({"action": AuditAction.SEARCHED}, id="a search with no count"),
        pytest.param(
            {"action": AuditAction.SEARCHED, "count": 3, "cards": CARDS[:1]}, id="a search naming a card"
        ),
        pytest.param(
            {"action": AuditAction.CARDS_DOWNLOADED, "cards": CARDS * 16}, id="a download of 32 cards"
        ),
        pytest.param(
            {"action": AuditAction.ACCOUNT_ADDED, "cards": CARDS[:1]}, id="an account change naming a card"
        ),
        pytest.param({"action": AuditAction.LANDSCAPE_VIEWED}, id="a landscape page of no kind"),
        pytest.param(
            {"action": AuditAction.LANDSCAPE_VIEWED, "page": LandscapePage.REPORT}, id="a report of no bundle"
        ),
        pytest.param(
            {
                "action": AuditAction.LANDSCAPE_VIEWED,
                "page": LandscapePage.SCHOOL,
                "caselist": "Maple Grove",
                "snapshot": date(2026, 10, 20),
            },
            id="a landscape page whose caselist is a school",
        ),
        pytest.param(
            {
                "action": AuditAction.LANDSCAPE_VIEWED,
                "page": LandscapePage.CASELISTS,
                "caselist": "hspolicy26",
                "snapshot": date(2026, 10, 20),
            },
            id="the caselists naming a bundle",
        ),
        pytest.param(
            {"action": AuditAction.SEARCHED, "count": 1, "page": LandscapePage.REPORT},
            id="a search naming a page",
        ),
        pytest.param({"action": AuditAction.CUT_REQUESTED, "cut_input": "link"}, id="a cut with no job"),
        pytest.param({**CUT, "cut_job": CARD_TEXT}, id="a cut job named by its words"),
        pytest.param({**CUT, "cut_job": "0" * 32 + "\n"}, id="a cut job with a line after it"),
        pytest.param({**CUT, "cut_input": URL}, id="a cut's input given whole"),
        pytest.param({**CUT, "cut_outcome": "DONE"}, id="a cut finished before it started"),
        pytest.param({**CUT, "cut_cost_unknown": True}, id="a cut costed before it started"),
        pytest.param({**CUT, "count": 1}, id="a cut with a count"),
        pytest.param({**CUT, "cut_past_limit": True}, id="a student's cut past the limit"),
        pytest.param(
            {**FINISHED, "actor_role": Role.COACH, "cut_past_limit": True}, id="a finished cut past the limit"
        ),
        pytest.param({**STOP, "actor_role": Role.STUDENT}, id="a student stopping another"),
        pytest.param({**STOP, "account_subject": USERNAME}, id="a stop by username"),
        pytest.param({**STOP, "account_subject": None}, id="a stop of nobody"),
        pytest.param(
            {**STOP, "action": AuditAction.STUDENT_CUTTING_STOPPED, "actor_subject": None},
            id="a stop by nobody named",
        ),
        pytest.param({**STOP, "cut_job": "0" * 32}, id="a stop naming a cut"),
        pytest.param({**STOP, "count": 1}, id="a stop with a count"),
        pytest.param({**FINISHED, "cut_outcome": None}, id="a finished cut with no outcome"),
        pytest.param({**FINISHED, "cut_outcome": CARD_TEXT}, id="an outcome in words"),
        pytest.param({**FINISHED, "cut_cost_microusd": None}, id="an unknown cost not said to be"),
        pytest.param({**FINISHED, "cut_cost_unknown": True}, id="a cost both known and unknown"),
        pytest.param({**FINISHED, "cut_cost_microusd": -1}, id="a negative cost"),
        pytest.param(
            {"action": AuditAction.SEARCHED, "count": 1, "cut_job": "0" * 32}, id="a search naming a cut"
        ),
        pytest.param({**OPENED, "actor_role": Role.STUDENT}, id="a student opening a cut as the coach"),
        pytest.param({**OPENED, "actor_subject": None}, id="a cut opened by nobody named"),
        pytest.param({**OPENED, "cut_job": None}, id="a cut opened and not named"),
        pytest.param({**OPENED, "cut_job": USERNAME}, id="a cut opened and named by its student"),
        pytest.param({**OPENED, "cut_input": "link"}, id="a cut opened and what was asked"),
        pytest.param({**OPENED, "account_subject": SUBJECT}, id="a cut opened and whose it is"),
        pytest.param({**OPENED, "action": AuditAction.STUDENT_CUTS_LISTED}, id="a list naming a cut"),
        pytest.param({**LISTED, "account_subject": None}, id="one student's list naming nobody"),
        pytest.param({**LISTED, "account_subject": USERNAME}, id="one student's list by username"),
        pytest.param({**LISTED, "cut_job": "0" * 32}, id="one student's list naming a cut"),
        pytest.param({**LISTED, "action": AuditAction.STUDENT_CUTS_LISTED}, id="a list naming one student"),
        pytest.param({**DELETED, "actor_role": Role.STUDENT}, id="a student deleting a request"),
        pytest.param({**DELETED, "actor_subject": None}, id="a request deleted by nobody named"),
        pytest.param({**DELETED, "feature_request": None}, id="a request deleted and not named"),
        pytest.param({**DELETED, "feature_request": CARD_TEXT}, id="a request named by its words"),
        pytest.param({**DELETED, "account_subject": SUBJECT}, id="a request deleted and whose it was"),
        pytest.param({**DELETED, "cut_job": "0" * 32}, id="a request deleted and a cut"),
        pytest.param({**DELETED, "count": 1}, id="a request deleted and a count"),
        pytest.param(
            {**DELETED, "action": AuditAction.FEATURE_REQUESTS_VIEWED}, id="a list naming a request"
        ),
        pytest.param({**REVIEW_DELETED, "actor_role": Role.STUDENT}, id="a student deleting a review"),
        pytest.param({**REVIEW_DELETED, "review": None}, id="a review deleted and not named"),
        pytest.param({**REVIEW_DELETED, "review": CARD_TEXT}, id="a review named by its words"),
        pytest.param({**REVIEW_DELETED, "account_subject": SUBJECT}, id="a review deleted and whose it was"),
        pytest.param({**REVIEW_DELETED, "action": AuditAction.REVIEWS_VIEWED}, id="a list naming a review"),
    ],
)
def test_audit_record_refuses_to_be_built_out_of_shape(fields: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        AuditRecord(**{"time": NOW, "actor_role": Role.STUDENT, "actor_subject": SUBJECT, **fields})
