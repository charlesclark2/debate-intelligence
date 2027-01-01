"""A framework card is not an impact: it prints in a row of its own (`v1-e32-t75`).

A card that says how to compare impacts, or which ethics to judge by, sits under the position because the
team filed it there. By the PM's rulings of 2027-01-01 it fills no impact row, chain role or
impact_cards.csv row, and names no rank; it stays in the position's counts and in top_cards.csv; and a
team's own Impact heading over it wins. `tests/fixtures/landscape/framework_cards/` was written by hand
from the synthetic caselist (that directory's README.md), before any code. Every tag here is made up.
"""

from __future__ import annotations

import csv
import dataclasses
from pathlib import Path

import pytest
import yaml

from debate_core.application.landscape_report import LandscapeReportInputs, LandscapeReportService
from debate_core.arguments.landscape.impacts import is_framework_tag
from debate_core.arguments.landscape.link_chains import SubHeading, card_roles
from debate_core.arguments.landscape.render import FIXED_LINES
from debate_core.domain.landscape import PositionKind, Taxonomy
from debate_core.domain.landscape_report import ChainRole, LandscapeReport, LeadInSource
from debate_core.testing.landscape_report import read_synthetic_caselist, synthetic_staleness

LANDSCAPE = Path(__file__).resolve().parents[5] / "tests" / "fixtures" / "landscape"
FRAMEWORK = LANDSCAPE / "framework_cards"
SECTIONS = ("#### Advantages: impact cards", "#### Disadvantages: impact cards")


def _with_tags(tags: dict[tuple[str, int], str]) -> LandscapeReportInputs:
    """The synthetic caselist with these tags, by file and paragraph."""
    inputs = read_synthetic_caselist(LANDSCAPE / "synthetic_caselist")
    cards = tuple(
        card.model_copy(update={"tag": tags.get((card.source_sha256[:2], card.element_index), card.tag)})
        for card in inputs.cards
    )
    return dataclasses.replace(inputs, cards=cards)


def _edited() -> LandscapeReportInputs:
    edits = yaml.safe_load((FRAMEWORK / "edits.yaml").read_text(encoding="utf-8"))
    return _with_tags({(one["file"], one["element_index"]): one["tag"] for one in edits["cards"]})


def _report(inputs: LandscapeReportInputs) -> LandscapeReport:
    return LandscapeReportService().build(inputs, synthetic_staleness())


def _files(inputs: LandscapeReportInputs) -> dict[str, str]:
    return LandscapeReportService().bundle(inputs, synthetic_staleness()).files


def _split(report_md: str) -> tuple[str, str]:
    """report.md's two impact-card sections, and everything else."""
    kept: list[str] = []
    sections: list[str] = []
    inside = False
    for line in report_md.splitlines(keepends=True):
        if line.startswith(SECTIONS):
            inside = True
        elif inside and line.startswith(("### ", "## ", "# ")):
            inside = False
        (sections if inside else kept).append(line)
    return "".join(sections), "".join(kept)


def test_framework_cards_print_in_their_own_row_by_the_hand_written_golden() -> None:
    sections, rest = _split(_files(_edited())["report.md"])
    assert sections == (FRAMEWORK / "impact_sections.md").read_text(encoding="utf-8")
    # The Innovation advantage's framework tag holds a school's word: its cell is empty, and counted.
    _, base_rest = _split((LANDSCAPE / "golden" / "report.md").read_text(encoding="utf-8"))
    assert rest == base_rest.replace("0 in the impact cards", "1 in the impact cards")


def test_framework_cards_are_not_in_impact_cards_csv() -> None:
    expected = (FRAMEWORK / "impact_cards.csv").read_text(encoding="utf-8")
    assert _files(_edited())["impact_cards.csv"] == expected


@pytest.mark.parametrize(
    ("tag", "framework"),
    [
        # Framework: an ethics word, or a comparing phrase, anywhere past one leading number or letter.
        ("Extinction outweighs: future people count too", True),
        ("[2] Extinction outweighs---future people count too", True),
        ("2. Default to util in policy rounds", True),
        ("Even so, existential risks come first", True),
        ("Reducing x-risk outweighs every smaller harm", True),
        ("Probability first: small chances mislead judges", True),
        ("The aff wins under any framework", True),
        ("Moral uncertainty means we act", True),
        # Either: they weigh the position's own impact, so they stay what they were.
        ("Warming outweighs", False),
        ("Outweighs on timeframe: the harbor floods by spring", False),
        ("Magnitude: a port fire reaches the city", False),
        ("Probability is high: old wiring fails often", False),
        # Neither: a link, solvency, or a word that only holds one of the words.
        ("Savings outweigh the cost of new ferries", False),
        ("Extinction. Port fires spread", False),
        ("Future generations pay the harbor debt", False),
        ("Utility bills rise", False),
        ("Extinction is the first risk of a port fire", False),
        (None, False),
    ],
)
def test_the_words_that_make_a_framework_card(tag: str | None, framework: bool) -> None:
    assert is_framework_tag(tag) is framework


def test_an_impact_heading_over_a_framework_card_wins() -> None:
    tag = "Extinction outweighs: future people count too"
    advantage, da = PositionKind.ADVANTAGE, PositionKind.DA

    def roles(heading: str, kind: PositionKind) -> frozenset[ChainRole]:
        return card_roles((SubHeading(heading, answer=False),), ("position", heading), tag, kind)

    assert roles("port fires impact", da) == {ChainRole.IMPACT}
    assert roles("harms", advantage) == {ChainRole.IMPACT}
    # A DA's harms heading labels nothing, and no other role is a framework card's.
    assert roles("harms", da) == frozenset()
    assert roles("solvency", advantage) == frozenset()


def test_a_framework_card_stays_in_the_position_and_in_top_cards_csv() -> None:
    edited, unchanged = _report(_edited()), _report(_with_tags({}))
    assert edited.positions == unchanged.positions
    rows = csv.DictReader(
        line for line in _files(_edited())["top_cards.csv"].splitlines() if not line.startswith("#")
    )
    costs = {row["fingerprint"][:2]: row for row in rows if row["position_id"] == "costs-advantage"}
    # VV reads cluster 2 by its framework copy alone.
    assert costs["02"]["teams_reading"] == "4"
    assert costs["38"]["tag"] == "Default to util in every round"


def test_a_framework_card_never_names_a_rank_as_the_card_above() -> None:
    # `economic collapse` dropped, the Costs advantage's rank 1 has only the card above it, a1's paragraph 3.
    def named(above: str) -> LeadInSource | None:
        inputs = _with_tags({("a1", 3): above})
        document = inputs.taxonomy.model_dump()
        for one in document["positions"]:
            if one["id"] == "costs-advantage":
                one["not_scenarios"] = ["economic collapse"]
        report = _report(dataclasses.replace(inputs, taxonomy=Taxonomy.model_validate(document)))
        row = next(one for one in report.impact_cards if one.position_id == "costs-advantage")
        assert row.fingerprint[:2] == "02"
        return row.named_by

    assert named("Administrative costs crowd out care") is LeadInSource.CARD_ABOVE
    assert named("Default to util in every round") is None


def test_every_role_empty_prints_one_fixed_line_and_no_table() -> None:
    lines = _files(_with_tags({}))["report.md"].splitlines()
    start = lines.index("**Provider strikes DA** (`provider-strikes-da`): no labelled impact card.")
    assert lines[start + 1 : start + 4] == [
        "",
        "No labelled card: uniqueness, link, internal link, impact.",
        "",
    ]
    empty = [line for line in lines if line.startswith("No labelled card: ")]
    assert len(empty) == 5
    assert set(empty) <= FIXED_LINES["report.md"]
