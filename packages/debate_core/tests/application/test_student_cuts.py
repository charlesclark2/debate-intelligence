"""The coach's reads of every student's cuts: whom they serve, what they show, and that they are recorded
first (`v1-e42-t23`).

The clock is set throughout. Every account, sentence and card is made up. What the pages say is
`packages/debate_api/tests/test_coach_cut_pages.py`'s, and what removing an account takes from here is
`tub/test_removing_an_account_and_its_cutting.py`'s.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta

import pytest

from debate_core.application.cite_answers import CiteAnswers, GapAnswer
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJobEnd, CutState
from debate_core.application.cut_jobs.student_cuts import (
    CUTS_ON_A_PAGE,
    StudentCut,
    StudentCuts,
    StudentCutsPage,
)
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.domain import CitationField, CitationFieldSource, VerificationStatus
from debate_core.domain.card import Card
from debate_core.evidence.manifest import (
    MANIFEST_VERSION,
    CardManifest,
    SnapshotReference,
    serialize_manifest,
)
from debate_core.testing.builders import build_card, build_citation, build_source_snapshot
from debate_core.testing.contracts.cut_job_store import a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore, InMemoryCutResultStore

ONE, TWO, COACH = "student-one", "student-two", "the-coach"
NOW = datetime(2027, 3, 20, 18, 0, tzinfo=UTC)
DAY, INSTANT = timedelta(days=1), timedelta(milliseconds=1)
LINK = "https://example.org/zephyr-private"


class Audit:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self.failing = False

    def record(self, record: AuditRecord) -> None:
        if self.failing:
            raise StoreUnavailable("PutLogEvents", "the audit log", "told to fail")
        self.records.append(record)


class World:
    def __init__(self) -> None:
        self.jobs, self.results, self.audit = InMemoryCutJobStore(), InMemoryCutResultStore(), Audit()
        self.now = NOW
        self.asked = 0
        self.cuts = StudentCuts(
            jobs=self.jobs, results=self.results, audit=self.audit, clock=lambda: self.now
        )

    def ask(
        self,
        at: datetime,
        *,
        owner: str = ONE,
        role: Role = Role.STUDENT,
        username: str | None = "zephyrine.one",
        link: str | None = None,
    ) -> str:
        self.asked += 1
        job_id = f"{self.asked:032x}"
        self.jobs.places.clear()
        reserve(
            self.jobs,
            a_cut_job(job_id, owner=owner, owner_role=role, username=username, created_at=at, link=link),
        )
        return job_id

    def end(
        self,
        job_id: str,
        *,
        card: Card | None = None,
        failure: CutFailure | None = None,
        joins: bool | None = None,
        gaps: tuple[str, ...] = (),
    ) -> None:
        if card is not None:
            manifest = CardManifest(
                manifest_version=MANIFEST_VERSION,
                generated_at=NOW,
                cards=(card,),
                snapshots=(SnapshotReference.of(build_source_snapshot()),),
            )
            self.results.write(job_id, manifest=serialize_manifest(manifest), document=b"PK")
        at = self.jobs.jobs[job_id].created_at
        self.jobs.claim(job_id, claim_id="c", now=at)
        end = CutJobEnd(at=at, cost=CutCost(1), failure=failure, joins_distant_parts=joins, cite_gaps=gaps)
        assert self.jobs.finish(self.jobs.jobs[job_id], claim_id="c", end=end)

    def page(self, before: date | None = None) -> StudentCutsPage:
        return self.cuts.page(subject=COACH, role=Role.COACH, before=before)

    def listed(self, before: date | None = None) -> list[str]:
        return [cut.job_id for cut in self.page(before).cuts]

    def cut(self, job_id: str) -> StudentCut | None:
        return self.cuts.cut(job_id, subject=COACH, role=Role.COACH)

    def recorded(self) -> list[tuple[str, Role, str | None, str | None]]:
        return [
            (one.action.value, one.actor_role, one.actor_subject, one.cut_job) for one in self.audit.records
        ]


@pytest.fixture
def world() -> World:
    return World()


def verified_card() -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED)


# ------------------------------------------------------------------------------------------------
# Which cuts
# ------------------------------------------------------------------------------------------------


def test_the_coach_lists_every_students_cuts_newest_first_and_no_coachs(world: World) -> None:
    earliest = world.ask(NOW - 5 * DAY, owner=TWO)
    latest = world.ask(NOW - timedelta(minutes=5), owner=TWO, username="zephyrine.two")
    middle = world.ask(NOW - timedelta(hours=2))
    coachs = world.ask(NOW - timedelta(hours=1), owner=COACH, role=Role.COACH, username="the.coach")

    assert world.listed() == [latest, middle, earliest]
    assert world.cut(coachs) is None
    assert [cut.student for cut in world.page().cuts] == ["zephyrine.two", "zephyrine.one", "zephyrine.one"]


def test_a_cut_is_the_coachs_to_see_until_ninety_days_after_it_was_asked_for(world: World) -> None:
    job_id = world.ask(NOW)
    asked_later_that_day = world.ask(NOW + timedelta(hours=1))

    for after in (7 * DAY, 90 * DAY - INSTANT):
        world.now = NOW + after
        assert job_id in world.listed()
        assert world.cut(job_id) is not None

    world.now = NOW + 90 * DAY
    assert world.listed() == [asked_later_that_day], "on the last day, hour by hour"
    assert world.cut(job_id) is None
    world.now = NOW + 91 * DAY
    assert world.listed() == []
    assert set(world.jobs.jobs) == {job_id, asked_later_that_day}, "whatever the table still holds"


@pytest.mark.parametrize("text", ["", "..", "a" * 31, "A" * 32])
def test_a_student_cut_id_of_the_wrong_shape_never_reaches_the_table_or_the_audit(
    world: World, text: str
) -> None:
    assert world.cut(text) is None
    assert (world.jobs.calls, world.audit.records) == ([], [])


def test_the_list_gives_whole_days_until_it_has_enough_and_older_pages_have_the_rest_once_each(
    world: World,
) -> None:
    """A page's reads are bounded by its own cuts, however many the 90 days hold."""
    asked = [
        world.ask(NOW - timedelta(days=back, minutes=number), owner=(ONE, TWO)[number % 2])
        for back in (0, 1, 30, 89)
        for number in range(CUTS_ON_A_PAGE - 5)
    ]
    world.jobs.calls.clear()

    first = world.page()
    assert first.before is not None
    reads = world.jobs.calls.count("read")
    second = world.page(first.before)

    assert [cut.job_id for cut in (*first.cuts, *second.cuts)] == asked
    assert len(first.cuts) == reads == 2 * (CUTS_ON_A_PAGE - 5), "the first day alone is not enough"
    assert second.before is None
    assert world.jobs.calls.count("jobs_of") == 2 * 4, "one question for each account and day that has cuts"


@pytest.mark.parametrize("before", [date(2027, 3, 21), date(2030, 1, 1)])
def test_a_page_before_a_day_that_has_not_come_is_the_newest_one(world: World, before: date) -> None:
    job_id = world.ask(NOW)
    assert world.listed(before) == [job_id]


@pytest.mark.parametrize("before", [date.min, date(2026, 12, 20)])
def test_a_page_before_the_ninety_days_is_empty(world: World, before: date) -> None:
    world.ask(NOW - 89 * DAY)
    assert world.page(before) == StudentCutsPage(())


def test_a_cut_asked_for_either_side_of_chicagos_midnight_is_listed_once(world: World) -> None:
    """On the day the clocks change, which is 23 hours long."""
    midnights = [datetime(2027, 3, 14, 6, tzinfo=UTC), datetime(2027, 3, 15, 5, tzinfo=UTC)]
    asked = [world.ask(at + step) for at in midnights for step in (-INSTANT, timedelta(0))]

    assert world.listed() == asked[::-1]


def test_a_cut_an_index_still_names_after_it_was_erased_is_left_out(world: World) -> None:
    gone, kept = world.ask(NOW), world.ask(NOW)
    del world.jobs.jobs[gone]

    def still_names_both(account: str, **bounds: datetime | None) -> tuple[str, ...]:
        return gone, kept

    world.jobs.jobs_of = still_names_both

    assert world.listed() == [kept]


# ------------------------------------------------------------------------------------------------
# What they show
# ------------------------------------------------------------------------------------------------


def test_the_coach_opens_a_students_cut_with_its_card_and_the_list_opens_no_card(world: World) -> None:
    card = verified_card()
    job_id = world.ask(NOW, link=LINK)
    world.end(job_id, card=card, joins=False)

    (line,) = world.page().cuts
    assert world.results.calls == ["write"]
    cut = world.cut(job_id)

    assert cut is not None and cut.card is not None
    assert (cut.student, cut.asked_at, cut.link, cut.state) == ("zephyrine.one", NOW, LINK, CutState.DONE)
    assert cut.sentence == line.sentence == "Autonomous weapons lower the threshold for war"
    assert (cut.card.tag, cut.card.text) == (card.tag, card.evidence_text)
    assert line.card is None


@pytest.mark.parametrize(
    ("joins", "marked"), [(True, True), (False, False), (None, False)], ids=["joined", "not", "no-answer"]
)
def test_a_cut_is_marked_joined_only_where_its_record_says_so(
    world: World, joins: bool | None, marked: bool
) -> None:
    job_id = world.ask(NOW)
    world.end(job_id, card=verified_card(), joins=joins)

    cut = world.cut(job_id)

    assert cut is not None and cut.card is not None
    assert (cut.is_joined, world.page().cuts[0].is_joined) == (marked, marked)


def test_a_cut_whose_card_has_a_gap_names_it_and_one_whose_card_is_another_opens_none(world: World) -> None:
    """`v1-e42-t26`. The coach sees the marked cite the student saw, and no value."""
    cite = build_citation().evolve(
        title=CitationField[str](value="A Zephyr Guess", source=CitationFieldSource.HEURISTIC)
    )
    card = build_card(verification_status=VerificationStatus.UNVERIFIED, citation=cite)
    job_id, other = world.ask(NOW), world.ask(NOW)
    world.end(job_id, card=card, gaps=("title",))
    world.end(other, card=card, gaps=("authors",))

    cut, wrong = world.cut(job_id), world.cut(other)

    assert cut is not None and cut.card is not None
    assert (cut.state, cut.cite_gaps, cut.card.title) == (CutState.DONE, ("title",), None)
    assert '"[ADD TITLE]"' in cut.card.cite and "Zephyr Guess" not in cut.card.cite
    assert {line.job_id: line.cite_gaps for line in world.page().cuts}[job_id] == ("title",)
    assert cut.cite_answers is None

    answers = CiteAnswers((GapAnswer("title", "Slate"),), NOW)
    since = NOW - DAY
    assert world.jobs.keep_cite_answers(job_id, account=ONE, answers=answers, asked_after=since)
    world.jobs.take_off_the_list(job_id, at=NOW)
    world.now = NOW + 89 * DAY
    then = world.cut(job_id)
    assert then is not None and then.card is not None
    assert (then.is_removed, then.cite_answers, then.card.title) == (True, answers, "Slate"), "all 90 days"
    assert "Slate" not in repr(then)
    assert wrong is not None
    assert (wrong.state, wrong.failure, wrong.cite_gaps, wrong.card) == (
        CutState.FAILED,
        CutFailure.RESULT_MISSING,
        (),
        None,
    )


def test_a_cut_its_student_removed_is_marked_and_still_opens_with_its_card(world: World) -> None:
    job_id = world.ask(NOW)
    world.end(job_id, card=verified_card())
    before = world.cut(job_id)
    world.jobs.take_off_the_list(job_id, at=NOW)

    cut = world.cut(job_id)

    assert before is not None and not before.is_removed
    assert cut is not None and cut.card is not None
    assert (cut.is_removed, world.page().cuts[0].is_removed) == (True, True)


def test_a_cut_that_made_no_card_says_why_to_the_coach_too(world: World) -> None:
    failed, dead, missing = (world.ask(NOW - timedelta(hours=back)) for back in (3, 2, 1))
    world.end(failed, failure=CutFailure.NO_ARTICLE_FOUND)
    world.end(missing)

    shown = [world.cut(job_id) for job_id in (failed, dead, missing)]

    assert [(cut.state, cut.failure) for cut in shown if cut] == [
        (CutState.FAILED, CutFailure.NO_ARTICLE_FOUND),
        (CutState.FAILED, CutFailure.NEVER_STARTED),
        (CutState.FAILED, CutFailure.RESULT_MISSING),
    ]


def test_a_card_the_coach_cannot_be_shown_right_now_is_not_called_missing(world: World) -> None:
    job_id = world.ask(NOW)
    world.end(job_id, card=verified_card())
    world.results.failing = {"read_manifest"}

    cut = world.cut(job_id)

    assert cut is not None
    assert (cut.state, cut.card_unreadable, cut.card) == (CutState.DONE, True, None)


def test_a_cut_from_before_usernames_were_kept_is_listed_with_none(world: World) -> None:
    job_id = world.ask(NOW, username=None)

    assert [(cut.job_id, cut.student) for cut in world.page().cuts] == [(job_id, None)]


# ------------------------------------------------------------------------------------------------
# Recorded first
# ------------------------------------------------------------------------------------------------


def test_the_list_and_each_cut_the_coach_opens_are_recorded_with_the_coach_and_the_job_alone(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job_id = world.ask(NOW, link=LINK)
    world.end(job_id, card=verified_card())

    world.page()
    shown = world.cut(job_id)
    assert world.cut("f" * 32) is None, "and one that is not there is no access"

    assert world.recorded() == [
        ("student-cuts-listed", Role.COACH, COACH, None),
        ("student-cut-viewed", Role.COACH, COACH, job_id),
    ]
    assert shown is not None and shown.card is not None
    said = (caplog.text + "".join(one.to_json() for one in world.audit.records)).lower()
    for private in ("zephyr", "autonomous", shown.card.tag.lower(), str(shown.card.title).lower(), ONE):
        assert private not in said
    assert "zephyr" not in repr(shown).lower() and "autonomous" not in repr(shown).lower()


def test_a_list_or_a_cut_that_cannot_be_recorded_is_not_given(world: World) -> None:
    job_id = world.ask(NOW)
    world.audit.failing = True

    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.page()
    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.cut(job_id)


def test_no_students_session_is_given_a_cut_by_the_coachs_reads(world: World) -> None:
    """The routes refuse a student first. This is what stands behind them."""
    job_id = world.ask(NOW)

    with pytest.raises(ValueError, match="coach"):
        world.cuts.page(subject=ONE, role=Role.STUDENT)
    with pytest.raises(ValueError, match="coach"):
        world.cuts.cut(job_id, subject=ONE, role=Role.STUDENT)
    assert world.audit.records == []
