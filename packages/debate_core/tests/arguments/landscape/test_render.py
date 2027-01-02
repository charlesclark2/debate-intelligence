"""The landscape report's files against hand-written golden files (`v1-e32-t03`, `v1-e32-t10`, `v1-e32-t04`).

`tests/fixtures/landscape/golden/` was written by hand from the synthetic caselist's table, never by
running the renderer (working agreement 6), and so was the third window's `expected_trends.csv`. The
scan reads every school, team code and tournament the fixture's disclosures name, and the paths they
were filed under, and finds none in the circuit-wide files; the school view names schools and team
codes and nothing more, but the link to each team's openCaselist page (`v1-e32-t18`), which no
circuit-wide file carries.

report.md's affirmative sections, then its negative ones, then those of neither side (`v1-e32-t20`).
The fixture of the report before that reorder, and the test that held every section of the reordered
report to it, were removed by `v1-e32-t16` on the PM's ruling of 2026-10-25: the reorder was proven, and
the golden report.md still pins every byte.
"""

from __future__ import annotations

import csv
import dataclasses
import random
import re
from datetime import date
from pathlib import Path
from typing import Final

import pytest

from debate_core.application.landscape_report import (
    CIRCUIT_WIDE_FILES,
    SCHOOL_VIEW_FILES,
    LandscapeReportBundle,
    LandscapeReportInputs,
    LandscapeReportService,
)
from debate_core.application.landscape_scan import scan_report
from debate_core.application.landscape_staleness import STALE_BANNER_HEADING
from debate_core.arguments.landscape.render import (
    IMPACT_CARD_COLUMNS,
    POSITION_COLUMNS,
    SCHOOL_COLUMNS,
    SCHOOL_ROUND_COLUMNS,
    TOP_CARD_COLUMNS,
    TREND_COLUMNS,
    header_metadata,
    render_impact_cards_csv,
    render_markdown,
    render_school_rounds_csv,
    render_schools_markdown,
    render_top_cards_csv,
)
from debate_core.domain.landscape import PositionSide
from debate_core.domain.landscape_report import LandscapeReport, LeadInSource, TopCard
from debate_core.domain.landscape_schools import RoundStance, SchoolRound, SchoolRow, SchoolSide
from debate_core.testing.landscape_report import (
    SYNTHETIC_REPORT_DATE,
    SYNTHETIC_THIRD_SNAPSHOT,
    read_synthetic_caselist,
    read_topic_change_caselist,
    synthetic_staleness,
)

REPO = Path(__file__).resolve().parents[5]
FIXTURE = REPO / "tests" / "fixtures" / "landscape" / "synthetic_caselist"
GOLDEN = REPO / "tests" / "fixtures" / "landscape" / "golden"
TOPIC_CHANGE = REPO / "tests" / "fixtures" / "landscape" / "topic_change_caselist"
FILES = (
    "report.md",
    "positions.csv",
    "top_cards.csv",
    "impact_cards.csv",
    "trends.csv",
    "schools.csv",
    "school_rounds.csv",
    "schools.md",
)
CSV_FILES = (
    "positions.csv",
    "top_cards.csv",
    "impact_cards.csv",
    "trends.csv",
    "schools.csv",
    "school_rounds.csv",
)


def _bundle(
    *, report_date: date = SYNTHETIC_REPORT_DATE, archives_awaiting_download: int = 0
) -> LandscapeReportBundle:
    staleness = synthetic_staleness(
        report_date=report_date, archives_awaiting_download=archives_awaiting_download
    )
    return LandscapeReportService().bundle(read_synthetic_caselist(FIXTURE), staleness)


@pytest.mark.parametrize("name", FILES)
def test_rendering_the_fixture_matches_the_golden_file(name: str) -> None:
    assert _bundle().files[name] == (GOLDEN / name).read_text(encoding="utf-8")


def test_the_bundle_is_the_circuit_wide_files_and_the_school_view() -> None:
    assert sorted(_bundle().files) == sorted(FILES) == sorted((*CIRCUIT_WIDE_FILES, *SCHOOL_VIEW_FILES))


def test_rendering_the_same_inputs_twice_in_any_order_is_byte_identical() -> None:
    first = _bundle().files
    inputs = read_synthetic_caselist(FIXTURE)
    shuffler = random.Random(20261023)
    for _ in range(3):
        shuffled = dataclasses.replace(
            inputs,
            classifications=tuple(shuffler.sample(list(inputs.classifications), len(inputs.classifications))),
            disclosures=tuple(shuffler.sample(list(inputs.disclosures), len(inputs.disclosures))),
            cards=tuple(shuffler.sample(list(inputs.cards), len(inputs.cards))),
        )
        assert LandscapeReportService().bundle(shuffled, synthetic_staleness()).files == first


def test_a_scan_of_the_output_finds_no_team_code_school_tournament_or_path_from_the_disclosures() -> None:
    disclosures = read_synthetic_caselist(FIXTURE).disclosures
    codes = {one.team_code for one in disclosures}
    schools = {one.school for one in disclosures}
    names = schools | {one.tournament for one in disclosures if one.tournament}
    paths = {one.source_path for one in disclosures}
    assert len(codes) == 8
    files = _bundle().files
    for name in CIRCUIT_WIDE_FILES:
        text = files[name]
        found = {code for code in codes if re.search(rf"(?<![A-Za-z0-9]){code}(?![A-Za-z0-9])", text)}
        found |= {one for one in names | paths if one.casefold() in text.casefold()}
        found |= {one.split()[0] for one in schools if one.split()[0].casefold() in text.casefold()}
        assert not found, f"{name} names {sorted(found)}"


def test_the_scan_finds_a_team_code_planted_in_a_tag() -> None:
    planted = _with_tag(_bundle().report, "As XX said")
    assert re.search(r"(?<![A-Za-z0-9])XX(?![A-Za-z0-9])", render_top_cards_csv(planted, {}))


def test_the_csv_columns_are_the_specs() -> None:
    files = _bundle().files
    for name, columns in (
        ("positions.csv", POSITION_COLUMNS),
        ("top_cards.csv", TOP_CARD_COLUMNS),
        ("impact_cards.csv", IMPACT_CARD_COLUMNS),
    ):
        rows = list(csv.reader(line for line in files[name].splitlines() if not line.startswith("#")))
        assert tuple(rows[0]) == columns
    assert POSITION_COLUMNS == (
        "position_id",
        "label",
        "kind",
        "rounds",
        "teams",
        "aff_rounds",
        "neg_rounds",
        "first_seen_snapshot",
        "is_new",
        "share_of_teams",
    )
    assert {
        "teams_reading",
        "tag",
        "short_cite",
        "source_object_key",
        "element_index",
        "provenance_mode",
    } <= set(TOP_CARD_COLUMNS)
    # v1-e32-t14, the PM's ruling of 2026-10-25: scenario and internal_link_tag only, no card-above column.
    assert (*TOP_CARD_COLUMNS, "scenario", "internal_link_tag") == IMPACT_CARD_COLUMNS


def test_a_stale_report_starts_with_the_banner_and_its_csvs_say_stale_true() -> None:
    files = _bundle(report_date=date(2026, 9, 25)).files
    assert files["report.md"].startswith(STALE_BANNER_HEADING)
    assert "2026-09-15, 10 day(s) before this report" in files["report.md"].splitlines()[0]
    assert "| Data freshness | Stale: the newest snapshot is 2026-09-15, 10 day(s) old" in files["report.md"]
    for name in CSV_FILES:
        assert "# stale=true\n" in files[name]
        assert "# snapshot_age_days=10\n" in files[name]


def test_a_cap_bound_run_makes_a_fresh_report_stale() -> None:
    files = _bundle(archives_awaiting_download=2).files
    assert files["report.md"].startswith(STALE_BANNER_HEADING)
    assert "# archives_awaiting_download=2\n" in files["positions.csv"]
    assert files["positions.csv"].count("# stale=true\n") == 1


def test_a_current_report_has_no_banner_and_says_stale_false() -> None:
    files = _bundle().files
    assert files["report.md"].startswith("# Argument landscape: synthpolicy26 through 2026-09-15\n")
    assert all("# stale=false\n" in files[name] for name in CSV_FILES)


def _with_tag(report: LandscapeReport, tag: str) -> LandscapeReport:
    first: TopCard = report.top_cards[0]
    return report.model_copy(
        update={"top_cards": (first.model_copy(update={"tag": tag}), *report.top_cards[1:])}
    )


def test_report_md_lists_impact_and_chain_cards_only_and_points_to_top_cards_csv() -> None:
    """The coach's reviews of 2026-10-24: no most-read cards in report.md, the impact cards instead, and
    (`v1-e32-t14`) each position's link chain and what leads into each impact."""
    files = _bundle().files
    report = _bundle().report
    shown = {card.tag for card in (*report.impact_cards, *report.chain_cards)}
    shown |= {card.internal_link_tag for card in report.impact_cards}
    shown |= {card.card_above_tag for card in report.impact_cards}
    for card in (*report.top_cards, *report.impact_cards, *report.chain_cards):
        assert card.source_object_key not in files["report.md"]
        assert card.tag is None or card.tag in shown or card.tag not in files["report.md"]
    for card in report.top_cards:
        assert card.source_object_key in files["top_cards.csv"]
    for card in report.impact_cards:
        assert card.source_object_key in files["impact_cards.csv"]
        assert (
            f"| {card.rank} | {card.teams_reading} | {card.tag} | {card.short_cite} |" in files["report.md"]
        )
    assert "most-read cards are in `top_cards.csv`" in files["report.md"]


def test_each_kind_says_how_many_of_its_documents_carry_no_labelled_impact() -> None:
    files = _bundle().files
    # a3 and b5 carry v1-e32-t14's impact cards (README, "Scenarios and link chains").
    assert "Advantage documents with no labelled impact: 3 of 6 (50.0%)." in files["report.md"]
    assert "DA documents with no labelled impact: 2 of 6 (33.3%)." in files["report.md"]
    assert "# no_labelled_impact_advantage=3/6\n# no_labelled_impact_da=2/6\n" in files["impact_cards.csv"]


def _named_by(report: LandscapeReport, **sources: LeadInSource) -> LandscapeReport:
    """`report` with the rows keyed `<position id>__<rank>` named by these sources, set by hand."""
    rows = tuple(
        row.model_copy(update={"named_by": sources[key]})
        if (key := f"{row.position_id.replace('-', '_')}__{row.rank}") in sources
        else row
        for row in report.impact_cards
    )
    return report.model_copy(update={"impact_cards": rows})


def test_the_card_above_an_impact_is_never_called_its_internal_link() -> None:
    """`v1-e32-t14`, the PM's ruling: a fact about the file, in report.md only. `v1-e32-t25` marks it."""
    files = _bundle().files
    above = "Single payer cuts administrative costs"
    shown = render_markdown(
        _named_by(
            _bundle().report,
            costs_advantage__1=LeadInSource.CARD_ABOVE,
            spending_da__3=LeadInSource.INTERNAL_LINK,
        )
    )
    assert f"* Rank 1: {above} (card above)\n" in shown
    assert f"{above} (internal link)" not in shown
    assert "* Rank 3: Deficits spike interest rates (internal link)\n" in shown
    rows = list(
        csv.DictReader(line for line in files["impact_cards.csv"].splitlines() if not line.startswith("#"))
    )
    costs = next(row for row in rows if row["position_id"] == "costs-advantage" and row["rank"] == "1")
    assert costs["internal_link_tag"] == ""
    assert above not in files["impact_cards.csv"]
    labelled = next(row for row in rows if row["position_id"] == "spending-da" and row["rank"] == "3")
    assert labelled["internal_link_tag"] == "Deficits spike interest rates"


def test_each_named_row_is_marked_with_its_source_and_escaped_as_a_cell() -> None:
    """`v1-e32-t25`: the name, escaped as every quoted tag is, then its source in brackets."""
    report = _bundle().report
    first = report.impact_cards[0].model_copy(
        update={"card_above_tag": "Costs | fall *fast*\nunder_plan", "named_by": LeadInSource.CARD_ABOVE}
    )
    shown = render_markdown(report.model_copy(update={"impact_cards": (first, *report.impact_cards[1:])}))
    assert "* Rank 1: Costs \\| fall \\*fast\\* under\\_plan (card above)\n" in shown


def test_a_tag_in_an_impact_row_is_escaped_in_markdown_and_exact_in_the_csv() -> None:
    report = _bundle().report
    tag = "Costs | fall *fast*\nunder_plan"
    first = report.impact_cards[0].model_copy(update={"tag": tag})
    changed = report.model_copy(update={"impact_cards": (first, *report.impact_cards[1:])})
    assert r"| 1 | 1 | Costs \| fall \*fast\* under\_plan | Okafor 25 |" in render_markdown(changed)
    rendered = render_impact_cards_csv(changed, {})
    rows = list(csv.reader(line for line in rendered.splitlines(keepends=True) if not line.startswith("#")))
    assert rows[1][IMPACT_CARD_COLUMNS.index("tag")] == tag


def test_markdown_escapes_what_would_break_a_table_in_a_label() -> None:
    report = _bundle().report
    first = report.positions[0].model_copy(update={"label": "Single | payer *now*\nwith_plan"})
    row = next(
        line
        for line in render_markdown(
            report.model_copy(update={"positions": (first, *report.positions[1:])})
        ).splitlines()
        if "(`single-payer-aff`)" in line
    )
    assert row.startswith(r"| Single \| payer \*now\* with\_plan (`single-payer-aff`) |")
    assert row.count(" | ") == 7


def test_the_csv_keeps_a_tag_exact_and_writes_no_tag_as_empty() -> None:
    tag = "Costs | fall *fast*\nunder_plan [1] <b>"
    rows = list(
        csv.reader(render_top_cards_csv(_with_tag(_bundle().report, tag), {}).splitlines(keepends=True)[1:])
    )
    assert rows[1][TOP_CARD_COLUMNS.index("tag")] == tag
    report = _bundle().report
    untagged = report.top_cards[0].model_copy(update={"tag": None, "short_cite": None})
    blank = report.model_copy(update={"top_cards": (untagged, *report.top_cards[1:])})
    rows = list(csv.reader(render_top_cards_csv(blank, {}).splitlines()[1:]))
    assert (rows[1][TOP_CARD_COLUMNS.index("tag")], rows[1][TOP_CARD_COLUMNS.index("short_cite")]) == ("", "")


def test_markdown_counts_carry_thousands_separators_and_the_csv_does_not() -> None:
    report = _bundle().report
    large = report.model_copy(
        update={"header": report.header.model_copy(update={"cards": 126681, "cards_placed": 60987})}
    )
    assert "| Classification coverage | 60,987 of 126,681 cards (48.1%);" in render_markdown(large)
    assert "# coverage_cards=60987/126681\n" in render_top_cards_csv(large, header_metadata(large))


def test_plan_text_and_team_carry_identifications_have_labels() -> None:
    """`v1-e32-t09`'s two methods, as the method table names them."""
    from debate_core.application.landscape_report import round_id
    from debate_core.domain.caselist import Side
    from debate_core.domain.landscape_report import AffAssignment

    inputs = read_synthetic_caselist(FIXTURE)
    aff_rounds = sorted({round_id(one) for one in inputs.disclosures if one.side is Side.AFF})
    aff_id = next(one.id for one in inputs.taxonomy.positions if one.kind.value == "aff")
    assigned = dataclasses.replace(
        inputs,
        aff_assignments=(
            AffAssignment(round_id=aff_rounds[0], position_id=aff_id, method="PLAN_TEXT"),
            AffAssignment(round_id=aff_rounds[1], position_id=aff_id, method="TEAM_CARRY"),
        ),
    )
    report = LandscapeReportService().bundle(assigned, synthetic_staleness()).files["report.md"]
    assert "| The round's plan text names the aff (`PLAN_TEXT`) | 1 |" in report
    assert "| The team's other rounds name the aff (`TEAM_CARRY`) | 1 |" in report


# ------------------------------------------------------------------------------------------------
# Trends and the school view (`v1-e32-t04`)
# ------------------------------------------------------------------------------------------------


def _files(inputs: LandscapeReportInputs) -> dict[str, str]:
    staleness = synthetic_staleness(caselist=inputs.caselist, newest_snapshot=inputs.through)
    return LandscapeReportService().bundle(inputs, staleness).files


def _csv_rows(text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(line for line in text.splitlines() if not line.startswith("#")))


def _metadata(text: str) -> dict[str, str]:
    return dict(line[2:].split("=", 1) for line in text.splitlines() if line.startswith("# "))


def test_the_third_windows_trends_csv_matches_the_hand_computed_expected_file() -> None:
    """ac1, on the three-snapshot fixture."""
    files = _files(read_synthetic_caselist(FIXTURE, through=SYNTHETIC_THIRD_SNAPSHOT))
    body = [line for line in files["trends.csv"].splitlines(keepends=True) if not line.startswith("#")]
    assert "".join(body) == (FIXTURE / "expected_trends.csv").read_text(encoding="utf-8")
    assert _metadata(files["trends.csv"])["held_back_by_team_floor"] == "8"


def test_the_third_windows_report_lists_its_rising_and_falling_positions() -> None:
    report = _files(read_synthetic_caselist(FIXTURE, through=SYNTHETIC_THIRD_SNAPSHOT))["report.md"]
    rising = report.split("## Rising\n", 1)[1].split("## Falling", 1)[0]
    falling = report.split("## Falling\n", 1)[1].split("## Unclassified", 1)[0]
    assert rising.index("(`cap-k`, k): 25.0% to 100.0%") < rising.index("(`innovation-advantage`, advantage)")
    assert "(+75.0 points), 1 team to 3" in rising
    assert (
        "(`costs-advantage`, advantage): 75.0% to 0.0% of the week's affirmative teams (-75.0 points)"
        in falling
    )
    assert "Held back by the team floor: 8 positions" in falling
    assert "* Courts CP (`courts-cp`, cp): 1 team, 33.3% of the week's negative teams" in report


def test_a_first_snapshot_writes_all_new_with_no_previous_share_or_delta() -> None:
    """ac2."""
    files = _files(read_synthetic_caselist(FIXTURE, through=date(2026, 9, 8)))
    rows = _csv_rows(files["trends.csv"])
    assert rows
    assert {row["trend_label"] for row in rows} == {"NEW"}
    assert {(row["previous_teams"], row["previous_share"], row["delta_points"]) for row in rows} == {
        ("", "", "")
    }
    assert (
        "This is the caselist's first weekly window on this topic: every position read is NEW"
        in files["report.md"]
    )
    assert files["report.md"].count("No trend is drawn: there is no earlier window on this topic") == 2


def test_a_topic_change_draws_no_trend_and_the_report_says_the_topic_changed() -> None:
    """ac3."""
    files = _files(read_topic_change_caselist(TOPIC_CHANGE))
    rows = _csv_rows(files["trends.csv"])
    assert [(row["position_id"], row["trend_label"], row["delta_points"]) for row in rows] == [
        ("restored-ecosystems-contention", "NEW", ""),
        ("biopower-k", "NEW", ""),
    ]
    metadata = _metadata(files["trends.csv"])
    assert (metadata["topic_changed_from"], metadata["previous_window"]) == (
        "synthetic-ld-jul-aug on 2026-08-25",
        "",
    )
    assert (
        "The topic changed: the previous snapshot, 2026-08-25, is on synthetic-ld-jul-aug. A trend never "
        "compares two topics, so this is the first window of synthetic-ld-sep-oct here"
    ) in files["report.md"]
    assert (
        "The snapshot before, 2026-08-25, is on synthetic-ld-jul-aug, so no trend is drawn |"
        in files["report.md"]
    )


def test_a_report_short_of_a_full_topic_cycle_says_so_on_its_face() -> None:
    files = _files(read_topic_change_caselist(TOPIC_CHANGE))
    face = files["report.md"].split("## About this report", 1)[0]
    assert (
        "**Short history.** The data covers 1 weekly window on this topic, 2026-08-26 to 2026-09-01, of a "
        "topic that runs 2026-09-01 to 2026-10-31: less than a full topic cycle."
    ) in face
    assert _metadata(files["trends.csv"])["full_topic_cycle"] == "false"


def test_a_report_over_a_full_topic_cycle_has_no_short_history_notice() -> None:
    inputs = read_synthetic_caselist(FIXTURE, through=SYNTHETIC_THIRD_SNAPSHOT)
    files = _files(dataclasses.replace(inputs, topic_range=(date(2026, 9, 2), date(2026, 9, 28))))
    assert "Short history" not in files["report.md"]
    assert _metadata(files["trends.csv"])["full_topic_cycle"] == "true"


def test_the_trend_and_school_csv_columns_are_the_specs() -> None:
    files = _bundle().files
    assert list(_csv_rows(files["trends.csv"])[0]) == list(TREND_COLUMNS)
    assert {"weekly_teams", "weekly_share", "previous_share", "delta_points", "trend_label"} <= set(
        TREND_COLUMNS
    )
    assert SCHOOL_COLUMNS == ("school", "team_code", "side", "position_id", "rounds", "team_page")
    assert list(_csv_rows(files["schools.csv"])[0]) == list(SCHOOL_COLUMNS)


def test_school_rounds_csv_has_the_rulings_columns_one_row_per_team_position_and_round() -> None:
    """`v1-e32-t54`, the PM's ruling of 2026-11-06: stance spelled `reads` or `AT` as on the page."""
    bundle = _bundle()
    assert SCHOOL_ROUND_COLUMNS == (
        "school",
        "team_code",
        "position_id",
        "stance",
        "side",
        "tournament",
        "round",
        "snapshot",
        "rounds_in_file",
        "team_page",
    )
    rows = _csv_rows(bundle.files["school_rounds.csv"])
    assert list(rows[0]) == list(SCHOOL_ROUND_COLUMNS)
    assert len(rows) == len(bundle.schools.round_lines) == 36
    assert {row["stance"] for row in rows} == {"reads", "AT"}
    assert rows[4] == {
        "school": "Ashgrove Fictional",
        "team_code": "XX",
        "position_id": "spending-da",
        "stance": "AT",
        "side": "aff",
        "tournament": "Imaginary Classic",
        "round": "R1",
        "snapshot": "2026-09-15",
        "rounds_in_file": "2",
        "team_page": "",
    }
    assert {row["team_page"] for row in rows if row["school"] == "Birchmoor"} == {
        f"{BIRCHMOOR_PAGE}/QQ",
        f"{BIRCHMOOR_PAGE}/ZZ",
    }


def _hand_round(**changes: object) -> SchoolRound:
    line = {
        "school": "Maple Grove",
        "team_code": "QX",
        "position_id": "spending-da",
        "stance": RoundStance.READS,
        "side": SchoolSide.NEG,
        "tournament": "Quillfeather Invitational",
        "round_label": "Round 4",
        "snapshot": date(2026, 9, 15),
        "rounds_in_file": 1,
        "answers_only": False,
    }
    return SchoolRound.model_validate({**line, **changes})


def test_a_school_round_line_escapes_what_it_shows_as_disclosed_and_says_what_was_not_disclosed() -> None:
    """A label that would start a list or emphasis in Markdown shows as written; the CSV holds it raw."""
    bundle = _bundle()
    lines = (
        _hand_round(tournament="2. Birchwater_Open", round_label="*Doubles*"),
        _hand_round(tournament=None, round_label=None, stance=RoundStance.AT, side=SchoolSide.AFF),
        _hand_round(position_id="cap-k", rounds_in_file=3, round_label="- Octas"),
    )
    view = bundle.schools.model_copy(update={"rows": (), "round_lines": lines})
    text = render_schools_markdown(view, bundle.report)
    block = text.split("### Maple Grove\n", 1)[1].split("\n## ", 1)[0]
    assert block == (
        "\nNo team of this school read a counted position.\n\n"
        "Each team's rounds, on a page of its own:\n\n"
        "- QX: [round by round](#qx), no openCaselist page\n\n"
        "#### QX\n\n"
        "- `spending-da`\n"
        "  - 2\\. Birchwater\\_Open, \\*Doubles\\*, neg, reads\n"
        "  - no tournament disclosed, no round disclosed, aff, AT\n"
        "- `cap-k`\n"
        "  - Quillfeather Invitational, \\- Octas, neg, reads (one file for 3 rounds)\n"
    )
    rows = _csv_rows(render_school_rounds_csv(view, {}))
    assert [(row["tournament"], row["round"]) for row in rows] == [
        ("2. Birchwater_Open", "*Doubles*"),
        ("", ""),
        ("Quillfeather Invitational", "- Octas"),
    ]


def test_each_team_is_a_heading_under_its_school_listed_with_its_two_links_by_its_anchor_in_the_file() -> (
    None
):
    """`v1-e32-t57`: a team's rounds go under a `####` heading of its own, and its school lists it with a
    link to that heading and its openCaselist page. The anchor counts every heading of the file in order,
    as the pilot's does: a team code that repeats another heading's anchor takes `-2`, then `-3`."""
    bundle = _bundle()
    lines = (
        _hand_round(school="Ab", team_code="AB"),
        _hand_round(school="Larkspur", team_code="AB", side=SchoolSide.AFF, position_id="cap-k"),
        _hand_round(school="Larkspur", team_code="CD", stance=RoundStance.AT, answers_only=True),
        _hand_round(school="Marsh End", team_code="AB", stance=RoundStance.AT, answers_only=True),
    )
    rows = (
        SchoolRow(school="Ab", team_code="AB", side=SchoolSide.NEG, position_id="spending-da", rounds=1),
        SchoolRow(school="Larkspur", team_code="AB", side=SchoolSide.AFF, position_id="cap-k", rounds=1),
    )
    view = bundle.schools.model_copy(update={"rows": rows, "round_lines": lines})
    text = render_schools_markdown(view, bundle.report)
    by_school = text.split("## By school\n", 1)[1].split("\n## By position", 1)[0]
    assert by_school.split("\n\n", 1)[1] == (
        "### Ab\n\n"
        "| Team code | Side | Position | Rounds |\n|---|---|---|---|\n"
        "| AB | neg | `spending-da` | 1 |\n\n"
        "Each team's rounds, on a page of its own:\n\n"
        "- AB: [round by round](#ab-2), [openCaselist](https://opencaselist.com/synthpolicy26/Ab/AB)\n\n"
        "#### AB\n\n"
        "- `spending-da`\n"
        "  - Quillfeather Invitational, Round 4, neg, reads\n\n"
        "### Larkspur\n\n"
        "| Team code | Side | Position | Rounds |\n|---|---|---|---|\n"
        "| AB | aff | `cap-k` | 1 |\n\n"
        "Each team's rounds, on a page of its own:\n\n"
        "- AB: [round by round](#ab-3), [openCaselist](https://opencaselist.com/synthpolicy26/Larkspur/AB)\n"
        "- CD: [round by round](#cd), [openCaselist](https://opencaselist.com/synthpolicy26/Larkspur/CD)\n\n"
        "#### AB\n\n"
        "- `cap-k`\n"
        "  - Quillfeather Invitational, Round 4, aff, reads\n\n"
        "#### CD\n\n"
        "- `spending-da` (answers only)\n"
        "  - Quillfeather Invitational, Round 4, neg, AT\n\n"
        "### Marsh End\n\n"
        "No team of this school read a counted position.\n\n"
        "Each team's rounds, on a page of its own:\n\n"
        "- AB: [round by round](#ab-4), no openCaselist page\n\n"
        "#### AB\n\n"
        "- `spending-da` (answers only)\n"
        "  - Quillfeather Invitational, Round 4, neg, AT\n"
    )
    assert "Team page" not in by_school, "a school's table has no team page column"
    assert "| School | Team code | Side | Rounds | Team page |" in text, "a position's table keeps it"


def test_a_team_in_the_table_with_no_round_line_is_still_listed_with_its_openCaselist_link() -> None:
    """The table lost its team page column (`v1-e32-t57`), so the list is the only place a team's link
    is: a team with rows and, against the counts' rule, no line is listed all the same."""
    bundle = _bundle()
    rows = (SchoolRow(school="Larkspur", team_code="AB", side=SchoolSide.NEG, position_id="cap-k", rounds=1),)
    view = bundle.schools.model_copy(update={"rows": rows, "round_lines": ()})
    text = render_schools_markdown(view, bundle.report)

    assert (
        "- AB: [round by round](#ab), [openCaselist](https://opencaselist.com/synthpolicy26/Larkspur/AB)\n"
        in text
    )
    assert "\n#### AB\n" in text


def test_the_school_view_carries_no_debater_name_tag_cite_or_path() -> None:
    """ac4: names planted where a team's own words could carry them never reach the view's files."""
    inputs = read_synthetic_caselist(FIXTURE)
    names = ("Jordan Ellis", "Priya Natarajan")
    cards = tuple(
        card.model_copy(update={"tag": f"{names[0]} 1AC", "short_cite": names[1], "headings": names})
        for card in inputs.cards
    )
    paths = tuple(
        one.evolve(source_path=one.source_path.replace(".docx", "-JordanEllis.docx"))
        for one in inputs.disclosures
    )
    files = _files(dataclasses.replace(inputs, cards=cards, disclosures=paths))
    for name in SCHOOL_VIEW_FILES:
        assert files[name] == (GOLDEN / name).read_text(encoding="utf-8")
        for planted in (*names, "JordanEllis", ".docx"):
            assert planted not in files[name]
    for card in read_synthetic_caselist(FIXTURE).cards:
        for name in SCHOOL_VIEW_FILES:
            assert card.tag is None or card.tag not in files[name]
            assert card.short_cite is None or card.short_cite not in files[name]


def test_only_the_school_view_names_schools_and_team_codes() -> None:
    files = _bundle().files
    disclosures = read_synthetic_caselist(FIXTURE).disclosures
    for name in SCHOOL_VIEW_FILES:
        assert all(one.school in files[name] for one in disclosures)
        assert all(
            re.search(rf"(?<![A-Za-z0-9]){one.team_code}(?![A-Za-z0-9])", files[name]) for one in disclosures
        )
        assert not any(one.source_path in files[name] for one in disclosures)
    # The PM's ruling of 2026-10-24 keeps schools.csv to school plus team code; policy 1.23 adds the
    # tournament and round beside each position in schools.md and school_rounds.csv (v1-e32-t54) alone.
    tournaments = {one.tournament for one in disclosures if one.tournament}
    for name in ("schools.md", "school_rounds.csv"):
        assert {tournament for tournament in tournaments if tournament in files[name]} == {
            "Fictional Invitational",
            "Imaginary Classic",
        }
    for name in ("schools.csv", *CIRCUIT_WIDE_FILES):
        assert not any(tournament in files[name] for tournament in tournaments), name
        assert "round by round" not in files[name], name


def test_a_stale_school_view_starts_with_the_banner() -> None:
    files = _bundle(report_date=date(2026, 9, 25)).files
    assert files["schools.md"].startswith(STALE_BANNER_HEADING)
    assert "# stale=true\n" in files["schools.csv"]


BIRCHMOOR_PAGE = "https://opencaselist.com/synthpolicy26/Birchmoor"


def test_no_circuit_wide_file_carries_a_link_and_the_school_view_does() -> None:
    """`v1-e32-t18`: policy 1.14 allows the team-page link in the school view and nowhere else."""
    files = _bundle().files
    for name in CIRCUIT_WIDE_FILES:
        assert "opencaselist" not in files[name].casefold(), name
        assert not re.search(r"https?:|www\.", files[name]), name
    for name in SCHOOL_VIEW_FILES:
        assert f"{BIRCHMOOR_PAGE}/QQ" in files[name]
        assert f"{BIRCHMOOR_PAGE}/ZZ" in files[name]


def test_the_scan_still_reads_the_school_view_for_paths_only_and_finds_nothing() -> None:
    """The run scans the bundle so; a team-page link is no path, so the school view has no hit."""
    files = _bundle().files
    disclosures = read_synthetic_caselist(FIXTURE).disclosures
    assert "\n#### XX\n" in files["schools.md"], "`v1-e32-t57`: the team pages are in what is scanned"
    assert scan_report(files, disclosures, school_view_files=SCHOOL_VIEW_FILES) == ()
    named = scan_report({name: files[name] for name in SCHOOL_VIEW_FILES}, disclosures)
    assert {hit.file for hit in named} == set(SCHOOL_VIEW_FILES)


def test_the_scan_takes_school_rounds_csv_as_a_school_view_and_would_flag_its_lines_anywhere_else() -> None:
    """`v1-e32-t54`: the bundle scan's exclusions reach the new file; renamed, its lines are hits."""
    files = _bundle().files
    disclosures = read_synthetic_caselist(FIXTURE).disclosures
    assert "school_rounds.csv" in SCHOOL_VIEW_FILES
    assert scan_report(files, disclosures, school_view_files=SCHOOL_VIEW_FILES) == ()
    elsewhere = {"positions.csv": files["school_rounds.csv"]}
    hits = scan_report(elsewhere, disclosures, school_view_files=SCHOOL_VIEW_FILES)
    assert hits and {hit.file for hit in hits} == {"positions.csv"}


def test_a_team_code_that_is_not_one_address_word_gets_no_link_and_is_counted() -> None:
    inputs = read_synthetic_caselist(FIXTURE)
    disclosures = tuple(
        one.evolve(team_code="Q-Q") if one.team_code == "QQ" else one for one in inputs.disclosures
    )
    files = _files(dataclasses.replace(inputs, disclosures=disclosures))
    counted = (
        "1 of 8 team codes link to their openCaselist page; 7 do not: 6 whose school is not one address "
        "word, 1 whose team code is not one address word"
    )
    assert f"| Team pages | {counted} |" in files["schools.md"]
    assert f"# team_pages={counted}\n" in files["schools.csv"]
    assert "| Birchmoor | Q-Q | neg | 1 | none |" in files["schools.md"]
    assert f"| Birchmoor | ZZ | neg | 1 | [openCaselist]({BIRCHMOOR_PAGE}/ZZ) |" in files["schools.md"]
    assert "| Q-Q | neg | `cap-k` | 1 |\n" in files["schools.md"]
    assert "- Q-Q: [round by round](#q-q), no openCaselist page\n" in files["schools.md"]
    assert f"- ZZ: [round by round](#zz), [openCaselist]({BIRCHMOOR_PAGE}/ZZ)\n" in files["schools.md"]
    assert _team_page_cells(files["schools.md"], "## By school") == _team_page_cells(
        files["schools.md"], "## By position"
    )
    rows = [row for row in _csv_rows(files["schools.csv"]) if row["school"] == "Birchmoor"]
    assert {(row["team_code"], row["team_page"]) for row in rows} == {
        ("Q-Q", ""),
        ("ZZ", f"{BIRCHMOOR_PAGE}/ZZ"),
    }
    assert "opencaselist" not in "".join(files[name] for name in CIRCUIT_WIDE_FILES).casefold()


_TEAM_ITEM: Final = re.compile(r"^- (\S+): \[round by round\]\(#[\w-]+\), (.+)$")


def _team_page_cells(text: str, section: str) -> dict[tuple[str, str], set[str]]:
    """Each team's team page in one `##` section of schools.md, keyed by school and team code.

    By school (`v1-e32-t57`), a team's item in the list under its school's `###` heading, with "no
    openCaselist page" read as the by-position tables' `none`; by position, a table row names both.
    """
    body = text.split(f"{section}\n", 1)[1].split("\n## ", 1)[0]
    cells: dict[tuple[str, str], set[str]] = {}
    school = ""
    for line in body.splitlines():
        if line.startswith("### "):
            school = line.removeprefix("### ")
        if section == "## By school":
            item = _TEAM_ITEM.match(line)
            if item is not None:
                cell = "none" if item[2] == "no openCaselist page" else item[2]
                cells.setdefault((school, item[1]), set()).add(cell)
            continue
        if not line.startswith("| ") or line.startswith("| School |"):
            continue
        row = [cell.strip() for cell in line.strip("|").split("|")]
        cells.setdefault((row[0], row[1]), set()).add(row[-1])
    return cells


def test_a_team_reads_the_same_team_page_by_school_as_by_position() -> None:
    """`v1-e32-t23`: a team's team page by school is the by-position tables' cell (since `v1-e32-t57`, in
    the school's list of teams rather than in a column of its table)."""
    text = _bundle().files["schools.md"]
    by_school = _team_page_cells(text, "## By school")
    assert by_school == _team_page_cells(text, "## By position")
    assert len(by_school) == 8
    assert all(len(cells) == 1 for cells in by_school.values())
    assert by_school[("Birchmoor", "QQ")] == {f"[openCaselist]({BIRCHMOOR_PAGE}/QQ)"}
    assert by_school[("Ashgrove Fictional", "XX")] == {"none"}
    assert sum(cells == {"none"} for cells in by_school.values()) == 6


def test_the_by_position_section_follows_the_by_school_section() -> None:
    text = _bundle().files["schools.md"]
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert headings == ["## By school", "## By position"]


# ------------------------------------------------------------------------------------------------
# report.md's sides together (`v1-e32-t20`)
# ------------------------------------------------------------------------------------------------

PARTS = ("# Affirmative", "# Negative", "# Neither side")
_HEADING = re.compile(r"#{1,6} ")


def _sections(text: str) -> list[str]:
    """report.md cut before every heading: each section its heading line and the lines up to the next.

    The blank lines that separate a section from the next are not part of it, so the last section of
    the report, which has none, compares equal to itself anywhere else.
    """
    sections: list[list[str]] = []
    for line in text.splitlines(keepends=True):
        if _HEADING.match(line) or not sections:
            sections.append([])
        sections[-1].append(line)
    return ["".join(lines).rstrip("\n") for lines in sections]


def _heading(section: str) -> str:
    return section.split("\n", 1)[0]


def _anchor(heading: str) -> str:
    """A heading's link target as GitHub writes it: lower case, punctuation dropped, spaces as hyphens."""
    return re.sub(r"[^a-z0-9 _-]", "", heading.lower()).replace(" ", "-")


def test_report_md_reads_header_contents_affirmative_negative_then_neither_side() -> None:
    text = _bundle().files["report.md"]
    assert [line for line in text.splitlines() if re.match(r"#{1,2} ", line)] == [
        "# Argument landscape: synthpolicy26 through 2026-09-15",
        "## About this report",
        "## Contents",
        "# Affirmative",
        "## Affirmative positions",
        "## Advantages by affirmative",
        "# Negative",
        "## Negative positions",
        "## Counterplan texts, alternatives and roles of the ballot",
        "## Counterplan planks",
        "# Neither side",
        "## Overviews",
        "## New this week",
        "## Rising",
        "## Falling",
        "## Unclassified",
    ]


def test_the_contents_links_each_part_and_each_of_its_sections_to_its_heading() -> None:
    text = _bundle().files["report.md"]
    contents = next(section for section in _sections(text) if _heading(section) == "## Contents")
    links = re.findall(r"\[([^\]]+)\]\(#([^)]+)\)", contents)
    after_contents = text.split("## Contents\n", 1)[1]
    linked = [line.lstrip("#").strip() for line in after_contents.splitlines() if re.match(r"#{1,2} ", line)]
    assert [title for title, _ in links] == linked
    assert [anchor for _, anchor in links] == [_anchor(title) for title in linked]
    assert len(contents.splitlines()) == 2 + len(PARTS)


def test_a_part_with_no_section_has_no_heading_and_no_contents_line() -> None:
    report = _bundle().report
    bare = render_markdown(report.model_copy(update={"positions": (), "advantages_by_aff": None}))
    assert "# Affirmative" not in bare.splitlines()
    assert "](#affirmative)" not in bare
    neither = bare.split("# Neither side\n", 1)[1]
    assert neither.startswith("\n## Positions\n\nNo position was read in this range.\n")


def test_positions_either_side_reads_belong_to_neither_side() -> None:
    report = _bundle().report
    both = tuple(
        stats.model_copy(update={"side": PositionSide.BOTH}) if stats.position_id == "condo-bad" else stats
        for stats in report.positions
    )
    text = render_markdown(report.model_copy(update={"positions": both}))
    neither = text.split("# Neither side\n", 1)[1]
    assert neither.startswith("\n## Positions either side reads\n\n### Theory\n")
    assert "(`condo-bad`)" not in text.split("# Neither side\n", 1)[0]
    assert "](#positions-either-side-reads)" in text


@pytest.mark.parametrize("through", [date(2026, 9, 8), SYNTHETIC_THIRD_SNAPSHOT])
def test_every_window_of_the_fixture_has_the_three_parts_in_order(through: date) -> None:
    text = _files(read_synthetic_caselist(FIXTURE, through=through))["report.md"]
    lines = text.splitlines()
    assert [line for line in lines if line in (*PARTS, "## Contents")] == ["## Contents", *PARTS]
