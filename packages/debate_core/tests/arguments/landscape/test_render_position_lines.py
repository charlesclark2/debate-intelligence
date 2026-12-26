"""What each position argues, in one line, under its heading in report.md and on its page (`v1-e32-t69`).

The synthetic caselist's taxonomy has no description, so its bundle, which `test_render.py` pins, has no
such line. Here every position of it but one is given an invented description, and every affirmative
round is assigned to a mechanism of an aff no round reads itself. The headings expected are written by
hand from the golden report.md and the assignment.
"""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import Final

from debate_core.application.landscape_counts import round_id
from debate_core.application.landscape_report import LandscapeReportInputs, LandscapeReportService
from debate_core.arguments.landscape.pages import render_school_view
from debate_core.domain.caselist import Side
from debate_core.domain.landscape import Position
from debate_core.domain.landscape_report import AffAssignment
from debate_core.testing.landscape_report import read_synthetic_caselist, synthetic_staleness

FIXTURE: Final = (
    Path(__file__).resolve().parents[5] / "tests" / "fixtures" / "landscape" / "synthetic_caselist"
)
UNDESCRIBED: Final = "hospital-closures-da"
HEADED_IN_REPORT: Final = [
    "costs-advantage",
    "innovation-advantage",
    "single-payer-aff",
    "public-option-aff",
    "spending-da",
    "election-da",
    "provider-strikes-da",
    "states-cp",
    "courts-cp",
    "cap-k",
]
"""The described positions with a heading in report.md, by their first one: the impact blocks (with and
without a card), the aff and its mechanism, then the texts. No card is read under single-payer-aff or
courts-cp, so neither has a table row. states-cp heads its planks too, and cap-k its alternatives and its
roles of the ballot. nhi-t and condo-bad have a table row alone."""
PAGES: Final = {
    "spending-da",
    "election-da",
    "provider-strikes-da",
    "states-cp",
    "cap-k",
    "nhi-t",
    "public-option-aff",
    "costs-advantage",
    "innovation-advantage",
    "condo-bad",
}
"""The described positions with a page of their own in the school view."""


def _inputs(*, described: bool) -> LandscapeReportInputs:
    inputs = read_synthetic_caselist(FIXTURE)

    def changed(one: Position) -> Position:
        update: dict[str, object] = {}
        if one.id == "public-option-aff":
            update["parent"] = "single-payer-aff"
        if described and one.id != UNDESCRIBED:
            update["description"] = f"An invented claim, *{one.id}*."
        return one.model_copy(update=update)

    taxonomy = inputs.taxonomy.model_copy(
        update={"positions": tuple(changed(one) for one in inputs.taxonomy.positions)}
    )
    rounds = sorted({round_id(one) for one in inputs.disclosures if one.side is Side.AFF})
    return dataclasses.replace(
        inputs,
        taxonomy=taxonomy,
        aff_assignments=tuple(
            AffAssignment(round_id=one, position_id="public-option-aff", method="PLAN_TEXT") for one in rounds
        ),
    )


def _files(*, described: bool) -> dict[str, str]:
    return dict(LandscapeReportService().bundle(_inputs(described=described), synthetic_staleness()).files)


def _line(position_id: str) -> str:
    return rf"What it argues: An invented claim, \*{position_id}\*."


def test_only_the_new_lines_are_added_and_the_csvs_do_not_change() -> None:
    before, after = _files(described=False), _files(described=True)

    for name, text in after.items():
        kept = re.sub(r"(?m)^What it argues: .*\n\n", "", text)
        assert kept == before[name], name
        assert (text != before[name]) is name.endswith(".md"), name


def test_report_md_says_what_each_headed_position_argues_once_under_its_first_heading() -> None:
    lines = _files(described=True)["report.md"].splitlines()

    said = [number for number, line in enumerate(lines) if line.startswith("What it argues: ")]
    assert [lines[number] for number in said] == [_line(one) for one in HEADED_IN_REPORT]
    for number, position_id in zip(said, HEADED_IN_REPORT, strict=True):
        headings = [
            index for index, line in enumerate(lines) if re.match(rf"(\*\*|#+ ).*\(`{position_id}`\)", line)
        ]
        assert headings[0] == number - 2, position_id


def test_a_position_page_opens_with_what_it_argues_and_one_with_no_description_does_not() -> None:
    view = render_school_view(_files(described=True)["schools.md"], "synthpolicy26")

    bodies = {one.path: one.body_html for kind in view.kinds for one in kind.positions}
    assert set(bodies) == {*PAGES, UNDESCRIBED}
    for position_id in PAGES:
        line = f"<p>What it argues: An invented claim, *{position_id}*.</p>\n"
        assert bodies[position_id].startswith(line), position_id
        assert bodies[position_id].count("What it argues") == 1, position_id
    assert "What it argues" not in bodies[UNDESCRIBED]
