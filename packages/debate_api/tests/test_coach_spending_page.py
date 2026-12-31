"""The coach's page of what web cuts cost: its words, its rows, dev beside prod, and that it is recorded
before it is sent (`v1-e42-t29`).

Every account and figure is made up, and every limit is read from `WEB_CUT_CAPS`. How the figures are found
is `packages/debate_core/tests/application/test_team_spending.py`'s, and who is let in is
`test_coach_cut_pages.py`'s.
"""

from __future__ import annotations

import logging
from typing import Any

import pytest

from debate_core.application.budget import CalendarMonth
from debate_core.application.cut_jobs.page_words import dollars
from debate_core.application.cut_jobs.record import CutCost
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS, Tally
from debate_core.application.cut_jobs.spending_words import DEV_IS_UNREAD, cards_words, limits_words
from debate_core.application.ports.cut_jobs import CardsCounted

from .test_coach_cut_pages import SPENDING, cut_by, main_of, rows, verified, words
from .test_cut_job_routes import OpenCutting

NOVEMBER = CalendarMonth(2026, 11)
"""The month of the tests' clock."""


@pytest.fixture
def cutting(auth_world: Any) -> OpenCutting:
    return OpenCutting(auth_world)


def month_line(environment: str, spent: int) -> str:
    cap = WEB_CUT_CAPS[environment].team_month_microusd
    limit = dollars(cap).removesuffix(".00")
    where = f"{environment.capitalize()}, November"
    return f"{where}: {dollars(spent)} spent, {dollars(cap - spent)} left of {limit}."


def test_prods_spending_page_has_both_months_the_cards_and_a_row_for_everyone_who_cut(
    cutting: OpenCutting,
) -> None:
    cutting.end(cut_by(cutting, "debater.two"), card=verified(), cost=CutCost(104_001))
    cut_by(cutting, "debater.one")
    gone = cut_by(cutting, "debater.gone")
    cutting.end(gone, card=verified(), joins_distant_parts=True, cost=CutCost(91_999))
    cutting.jobs.delete_job(gone)
    cutting.submitted(cutting.coach(), sentence="A+cut+of+the+coach+alone")
    cutting.dev.tallies[(None, NOVEMBER)] = Tally(committed_microusd=1_200_000)

    page = main_of(cutting, SPENDING)

    assert rows(page) == [
        ["Debater", "Cuts this month", "Cost this month", "Cuts left today"],
        ["debater.one", "1", "$0.75", "1"],
        ["debater.two", "1", "$0.11", "1"],
        ["Removed accounts", "0", "$0.09", "–"],
        ["Coaches", "1", "$0.75", "–"],
    ]
    above, below = page.split("<table", 1)[0], page.split("</table>", 1)[1]
    today = cutting.world.clock().date()
    lines = [month_line("prod", 1_700_000), month_line("dev", 1_200_000), cards_words(CardsCounted(1, today))]
    assert words(above) == f"Back to Coach Spending and cards {' '.join(lines)}"
    assert words(below) == limits_words(WEB_CUT_CAPS["prod"])


def test_when_dev_cannot_be_read_the_spending_page_says_so_and_shows_prod(cutting: OpenCutting) -> None:
    cutting.dev.failing = {"team_month"}
    cutting.end(cut_by(cutting, "debater.one"), card=verified(), cost=CutCost(100_000))

    said = words(main_of(cutting, SPENDING))

    assert f"{month_line('prod', 100_000)} {DEV_IS_UNREAD} Cards cut on this site since" in said
    assert "Dev, November" not in said and "debater.one 1 $0.10" in said


def test_devs_spending_page_has_devs_month_alone_and_says_when_nobody_has_cut(auth_world: Any) -> None:
    """Cutting is off here, which is said only under a table."""
    cutting = OpenCutting(auth_world, caps=WEB_CUT_CAPS["dev"], environment="dev")
    cutting.jobs.on = False

    page = main_of(cutting, SPENDING)

    assert "<table" not in page
    assert words(page) == (
        f"Back to Coach Spending and cards {month_line('dev', 0)} {cards_words(None)} "
        f"No cuts yet this month. {limits_words(WEB_CUT_CAPS['dev'])}"
    )


def test_the_spending_page_says_under_its_table_that_cutting_is_off_and_nothing_when_that_cannot_be_read(
    cutting: OpenCutting,
) -> None:
    cut_by(cutting, "debater.one")
    while_on = main_of(cutting, SPENDING)

    cutting.jobs.on = False
    while_off = main_of(cutting, SPENDING)
    cutting.jobs.failing = {"is_on"}
    unread = main_of(cutting, SPENDING)

    said = "Cutting is turned off right now, so nobody can start a cut, whatever this table says is left."
    assert while_off == while_on.replace("</table>\n", f"</table>\n<p>{said}</p>\n") != while_on
    assert unread == while_on


def test_opening_the_spending_page_is_recorded_before_it_is_sent_and_no_username_is_kept_anywhere(
    cutting: OpenCutting, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    cut_by(cutting, "debater.one")
    coach = cutting.coach()
    cutting.world.audit.records.clear()
    caplog.clear()

    main_of(cutting, SPENDING)

    (record,) = cutting.world.audit.records
    assert (record.action.value, record.actor_subject) == ("cut-spending-viewed", coach.subject)
    assert "debater.one" not in caplog.text + record.to_json()
    for broken in ("audit", "table"):
        cutting.world.audit.failing = broken == "audit"
        cutting.jobs.failing = {"team_month"} if broken == "table" else set()
        page = main_of(cutting, SPENDING, 503)
        assert words(page).startswith("Spending and cards Spending can't be opened right now. Try again in a")
        assert "debater.one" not in page and "$" not in page
