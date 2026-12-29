"""The coach's reads of students' cuts: the debaters, one debater's cuts and one cut; whom they serve, what
they show, and that they are recorded first (`v1-e42-t23`, `v1-e42-t28`).

The clock is set throughout. Every account, sentence and card is made up. What the pages say is
`packages/debate_api/tests/test_coach_cut_pages.py`'s, and what removing an account takes from here is
`tub/test_removing_an_account_and_its_cutting.py`'s.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, timedelta

import pytest

from debate_core.application.cite_answers import CiteAnswers, GapAnswer
from debate_core.application.cut_jobs.record import (
    NO_COST,
    UNKNOWN_COST,
    CutCost,
    CutFailure,
    CutJobEnd,
    CutState,
)
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, Tally
from debate_core.application.cut_jobs.student_cuts import (
    CUTS_ON_A_PAGE,
    Debater,
    StudentCut,
    StudentCuts,
    StudentCutsPage,
)
from debate_core.application.cut_jobs.usage import CutUsageService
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
        cost: CutCost = CutCost(1),  # noqa: B008 - frozen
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
        end = CutJobEnd(at=at, cost=cost, failure=failure, joins_distant_parts=joins, cite_gaps=gaps)
        assert self.jobs.finish(self.jobs.jobs[job_id], claim_id="c", end=end)

    def debaters(self) -> tuple[Debater, ...]:
        return self.cuts.debaters(subject=COACH, role=Role.COACH)

    def page(self, account: str = ONE, before: date | None = None) -> StudentCutsPage | None:
        return self.cuts.page(account, subject=COACH, role=Role.COACH, before=before)

    def lines(self, account: str = ONE, before: date | None = None) -> tuple[StudentCut, ...]:
        page = self.page(account, before)
        return page.cuts if page else ()

    def listed(self, account: str = ONE, before: date | None = None) -> list[str]:
        return [cut.job_id for cut in self.lines(account, before)]

    def cut(self, job_id: str) -> StudentCut | None:
        return self.cuts.cut(job_id, subject=COACH, role=Role.COACH)

    def recorded(self) -> list[tuple[str, Role, str | None, str | None, str | None]]:
        return [
            (one.action.value, one.actor_role, one.actor_subject, one.account_subject, one.cut_job)
            for one in self.audit.records
        ]


@pytest.fixture
def world() -> World:
    return World()


def verified_card() -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED)


# ------------------------------------------------------------------------------------------------
# Which debaters, and what each cut and spent
# ------------------------------------------------------------------------------------------------


def test_every_debater_with_a_cut_still_kept_is_listed_by_name_and_no_coach_is(world: World) -> None:
    """Also one whose last cut is older than the days that are counted: with zeros, and not left out."""
    world.ask(NOW - 89 * DAY, owner=TWO, username="Zephyrine.two")
    world.ask(NOW - 2 * DAY)
    removed = world.ask(NOW - DAY)
    world.jobs.take_off_the_list(removed, at=NOW)
    world.ask(NOW - DAY, owner="student-three", username=None)
    world.ask(NOW, owner=COACH, role=Role.COACH, username="the.coach")

    debaters = world.debaters()

    whole = RESERVED_MICROUSD
    assert debaters == (
        Debater(ONE, "zephyrine.one", 2, 2, 2 * whole, NOW - DAY),
        Debater(TWO, "Zephyrine.two", 0, 0, 0, NOW - 89 * DAY),
        Debater("student-three", None, 1, 1, whole, NOW - DAY),
    )
    assert "zephyr" not in repr(debaters).lower()
    assert [len(world.listed(one.account)) for one in debaters] == [2, 1, 1], "each leads to its cuts"
    assert (world.page(COACH), world.page("nobody")) == (None, None)


def test_a_debaters_figures_are_the_tallies_tub_cutting_usage_reads_whatever_became_of_each_cut(
    world: World,
) -> None:
    """The note under the table, cut by cut: whether it counts toward the daily limit, and what it adds."""
    card, whole = verified_card(), RESERVED_MICROUSD
    ends: list[tuple[dict[str, object], int, int]] = [
        ({"card": card, "joins": False, "cost": CutCost(80_000)}, 1, 80_000),
        ({"card": card, "joins": True, "cost": CutCost(90_000)}, 0, 90_000),
        ({"failure": CutFailure.LIMIT_REACHED, "cost": CutCost(750_000)}, 0, 750_000),
        ({"failure": CutFailure.NO_ARTICLE_FOUND, "cost": NO_COST}, 0, 0),
        ({"failure": CutFailure.INTERNAL_ERROR, "cost": UNKNOWN_COST}, 1, whole),
        ({}, 1, whole),
    ]
    for number, (end, counted, cost) in enumerate(ends):
        account = f"student-{number}"
        job_id = world.ask(NOW - number * DAY, owner=account)
        if end:
            world.end(job_id, **end)  # type: ignore[arg-type]
        (debater,) = [one for one in world.debaters() if one.account == account]
        assert (debater.cuts, debater.counted, debater.cost_microusd) == (1, counted, cost), end
    world.ask(NOW, owner=COACH, role=Role.COACH)

    used: dict[str, tuple[int, int]] = {}
    for day in CutUsageService(world.jobs).usage(date(2027, 2, 19), date(2027, 3, 20)):
        for one in day.accounts:
            cuts, cost = used.get(one.account, (0, 0))
            used[one.account] = cuts + one.cuts, cost + one.cost_microusd

    used.pop(COACH)
    listed = {one.account: (one.counted, one.cost_microusd) for one in world.debaters()}
    assert listed == {"student-3": (0, 0), **used}, "usage leaves out a day on which nothing counts"


def test_the_thirty_days_and_the_ninety_are_chicagos_and_no_debater_is_listed_whose_cuts_are_gone(
    world: World,
) -> None:
    """The clocks change inside the thirty days. The tallies are kept long after the cuts."""
    first_counted = datetime(2027, 2, 19, 6, tzinfo=UTC)
    before, on = world.ask(first_counted - INSTANT), world.ask(first_counted)

    (debater,) = world.debaters()
    assert (debater.cuts, debater.counted, debater.cost_microusd) == (1, 1, RESERVED_MICROUSD)
    assert world.listed() == [on, before]

    world.now = first_counted + 90 * DAY - INSTANT
    (debater,) = world.debaters()
    assert (debater.cuts, debater.last_cut, world.listed()) == (0, first_counted, [on])
    world.now += INSTANT
    assert (world.debaters(), world.listed()) == ((), [])
    assert world.jobs.team_day(date(2027, 2, 19))[1] == {ONE}


def test_the_list_of_debaters_reads_one_job_and_the_tallies_of_the_days_each_cut_on(world: World) -> None:
    """However many cuts there are: `v1-e42-t28`'s report gives the figures for the whole team."""
    tallies: list[tuple[str, date]] = []
    read = world.jobs.account_day

    def counted(account: str, day: date) -> Tally:
        tallies.append((account, day))
        return read(account, day)

    world.jobs.account_day = counted  # type: ignore[method-assign]
    for back in (0, 0, 0, 5, 29, 30, 60):
        world.ask(NOW - back * DAY)
    world.ask(NOW - 60 * DAY, owner=TWO)
    world.ask(NOW, owner=COACH, role=Role.COACH)
    world.jobs.calls.clear()

    world.debaters()

    assert world.jobs.calls.count("read") == 3
    assert world.jobs.calls.count("jobs_of") == 4, "a second question for the one with no cut in 30 days"
    assert sorted(tallies) == [(ONE, date(2027, *day)) for day in ((2, 19), (3, 15), (3, 20))]


# ------------------------------------------------------------------------------------------------
# Which cuts
# ------------------------------------------------------------------------------------------------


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
def test_an_id_of_the_wrong_shape_never_reaches_the_table_or_the_audit(world: World, text: str) -> None:
    assert (world.cut(text), world.page(f"debater.{text}")) == (None, None)
    assert (world.jobs.calls, world.audit.records) == ([], [])


def test_the_list_gives_whole_days_until_it_has_enough_and_older_pages_have_the_rest_once_each(
    world: World,
) -> None:
    """A page's reads are bounded by its own cuts, however many the 90 days hold."""
    asked = [
        world.ask(NOW - timedelta(days=back, minutes=number))
        for back in (0, 1, 30, 89)
        for number in range(CUTS_ON_A_PAGE - 5)
    ]
    world.jobs.calls.clear()

    first = world.page()
    assert first is not None and first.before is not None
    reads = world.jobs.calls.count("read")
    second = world.page(ONE, first.before)

    assert second is not None
    assert [cut.job_id for cut in (*first.cuts, *second.cuts)] == asked
    assert len(first.cuts) == 2 * (CUTS_ON_A_PAGE - 5), "the first day alone is not enough"
    assert reads == len(first.cuts) + 1
    assert second.before is None


@pytest.mark.parametrize("before", [date(2027, 3, 21), date(2030, 1, 1)])
def test_a_page_before_a_day_that_has_not_come_is_the_newest_one(world: World, before: date) -> None:
    job_id = world.ask(NOW)
    assert world.listed(ONE, before) == [job_id]


@pytest.mark.parametrize("before", [date.min, date(2026, 12, 20)])
def test_a_page_before_the_ninety_days_asks_the_table_nothing(world: World, before: date) -> None:
    """DynamoDB refuses a range whose end is before its start."""
    world.ask(NOW - 89 * DAY)
    world.jobs.calls.clear()
    assert world.page(ONE, before) is None
    assert (world.jobs.calls, world.audit.records) == ([], [])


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
    del world.jobs.jobs[kept]
    assert (world.page(), world.debaters()) == (None, ())


# ------------------------------------------------------------------------------------------------
# What they show
# ------------------------------------------------------------------------------------------------


def test_the_coach_opens_a_students_cut_with_its_card_and_the_list_opens_no_card(world: World) -> None:
    card = verified_card()
    job_id = world.ask(NOW, link=LINK)
    world.end(job_id, card=card, joins=False)

    (line,) = world.lines()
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
    assert (cut.is_joined, world.lines()[0].is_joined) == (marked, marked)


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
    assert {line.job_id: line.cite_gaps for line in world.lines()}[job_id] == ("title",)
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
    assert (cut.is_removed, world.lines()[0].is_removed) == (True, True)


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


def test_a_debaters_page_is_named_by_the_newest_cut_that_keeps_a_username(world: World) -> None:
    """A cut from before it was kept has none, and is listed all the same."""
    old = world.ask(NOW - DAY, username=None)
    unnamed = world.page()
    new = world.ask(NOW)
    named = world.page()

    assert unnamed is not None and named is not None
    assert (unnamed.student, named.student) == (None, "zephyrine.one")
    assert [cut.job_id for cut in named.cuts] == [new, old]
    assert world.debaters()[0].username == "zephyrine.one"


# ------------------------------------------------------------------------------------------------
# Recorded first
# ------------------------------------------------------------------------------------------------


def test_each_opening_is_recorded_with_the_coach_and_the_opaque_id_of_what_was_opened_alone(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    job_id = world.ask(NOW, link=LINK)
    world.end(job_id, card=verified_card())

    world.debaters()
    world.page()
    shown = world.cut(job_id)
    assert (world.page("nobody"), world.cut("f" * 32)) == (None, None), "what is not there is no access"

    assert world.recorded() == [
        ("student-cuts-listed", Role.COACH, COACH, None, None),
        ("one-students-cuts-listed", Role.COACH, COACH, ONE, None),
        ("student-cut-viewed", Role.COACH, COACH, None, job_id),
    ]
    assert shown is not None and shown.card is not None
    said = (caplog.text + "".join(one.to_json() for one in world.audit.records)).lower()
    for private in ("zephyr", "autonomous", shown.card.tag.lower(), str(shown.card.title).lower()):
        assert private not in said
    assert "zephyr" not in repr(shown).lower() and "autonomous" not in repr(shown).lower()


def test_the_debaters_a_debaters_cuts_and_a_cut_that_cannot_be_recorded_are_not_given(world: World) -> None:
    job_id = world.ask(NOW)
    world.audit.failing = True

    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.debaters()
    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.page()
    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.cut(job_id)


def test_no_students_session_is_given_a_cut_by_the_coachs_reads(world: World) -> None:
    """The routes refuse a student first. This is what stands behind them."""
    job_id = world.ask(NOW)

    with pytest.raises(ValueError, match="coach"):
        world.cuts.debaters(subject=ONE, role=Role.STUDENT)
    with pytest.raises(ValueError, match="coach"):
        world.cuts.page(ONE, subject=ONE, role=Role.STUDENT)
    with pytest.raises(ValueError, match="coach"):
        world.cuts.cut(job_id, subject=ONE, role=Role.STUDENT)
    assert world.audit.records == []
