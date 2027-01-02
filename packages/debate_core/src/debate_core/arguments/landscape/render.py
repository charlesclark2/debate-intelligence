"""The landscape report's files: report.md, positions.csv, top_cards.csv (`v1-e32-t03`), and the rest.

impact_cards.csv is `v1-e32-t10`'s; trends.csv and the school view's schools.csv and schools.md are
`v1-e32-t04`'s.

Pure and deterministic: the same :class:`~debate_core.domain.landscape_report.LandscapeReport`
renders to the same bytes, in the report's own order (positions by side, kind, teams, rounds and
id; cards by rank). Nothing here computes a count; the service did.

## The files

* **report.md** is for the weekly prep meeting: what the report was built from and how to read its
  numbers, the positions by side and kind, what is new since the previous snapshot, and what could
  not be counted. `v1-e34-t03`'s stale-data banner goes above it when the data is stale; the service
  puts it there. Of the cards, it lists only each advantage's and DA's impact cards, under its kind's
  table (`v1-e32-t10`): the coach's review of 2026-10-24 found the most-read cards of every position
  no help in a prep meeting, so they are in top_cards.csv only, and asked for the impacts instead. A
  position's most-read framework card, which says how to compare impacts, is the last row there, with no
  rank, and the chain roles with no card are one line under the chain (`v1-e32-t75`).
  When the run read the caselist's analytic texts (`v1-e32-t11`), it shows each CP's and K's top texts
  word for word, the teams reading each and what could not be shown, then each position's overview
  count, with no overview text. The texts are in report.md only, never beside a school or team code.
  Under each aff `v1-e32-t09` assigned rounds to, and each mechanism under it, it lists the advantages
  those rounds read, with their teams, the cut-off and what it hides, and the advantage reads of the
  affirmative rounds with no assigned aff (`v1-e32-t15`). No other file has them. Then the kritikal
  affirmatives (`v1-e32-t17`): the K-aff rounds by marker and by carry, the rounds the advantage guard
  refused, the K families the K-aff files' headings name, and the rounds still unidentified; the method
  table under Unclassified adds the refusals and the marker control. No marker's words are shown. The
  table also counts the rounds a plan text under `Thus` identifies (`v1-e32-t24`), with the K-aff carries
  refused for one and the rounds identified another way against one.
  After its header and a contents list, its sections come in three parts (`v1-e32-t20`, from the
  coach's read of 2026-10-25): **Affirmative** (the aff side's positions with their impact blocks, then
  the advantages by aff and the kritikal affirmatives), **Negative** (the negative's positions with
  theirs, then the CP texts, alternatives and roles of the ballot), and **Neither side** (positions
  either side reads, the overviews, which are counted on both sides, the trends and what could not be
  counted). A part with no section has no heading.
* **positions.csv** has the positions' rows for a spreadsheet, **top_cards.csv** each position's
  most-read cards, and **impact_cards.csv** each advantage's and DA's impact cards, with how many
  documents of each kind carry no labelled impact in its header block. **trends.csv** has each
  position read this week or the week before, with its weekly teams and shares, its delta and its
  label (`v1-e32-t04`). Each starts with a header block, one `# key=value` line per fact (the
  staleness hook's `stale=` among them), and then an ordinary CSV with a header row.
* report.md's **New this week**, **Rising** and **Falling** sections are the trends', and it says on
  its face when its windows span less than a full topic cycle, or when the topic changed.
* **schools.csv** and **schools.md** are the per-school view (`v1-e32-t04`): the only files that name
  a school or a team code, exactly as disclosed, and nothing more (`docs/policies/caselist-data-use.md`,
  "What a report may show"). They show position ids and counts only: no label, tag, cite or text. The
  circuit-wide files above name nobody, so the view is kept out of them. Since policy 1.14 they also
  link each team's public OpenCaselist page (`v1-e32-t18`), schools.csv in its `team_page` column and
  schools.md in a **Team page** column of both its **By school** tables (`v1-e32-t23`) and its
  **By position** section, which lists under each position, by kind, the teams that read it; a team's
  cell is the same in both. No circuit-wide file carries a link.
* Since policy 1.23 (`v1-e32-t54`) the school view also names, under each team's positions, the
  tournament, round and side of each round whose file holds it, as disclosed: in schools.md as a list
  under each school's table (bold lines and nested bullets, never headings, so the pilot's pages keep
  one page per school), and in **school_rounds.csv**, one row per team, position and round. schools.csv's
  columns are unchanged, and no circuit-wide file names a tournament or a round.

## What each position argues

Under a position's heading, one line opening :data:`ARGUES_LEAD` gives its description from the taxonomy
the report was counted with (`v1-e32-t69`): in report.md once, under the first heading the position has
(an impact block, an aff or a mechanism of "Advantages by affirmative", a CP's or a K's quoted texts, a
CP's planks), and in schools.md under its heading in **By position**, which opens its page. A table row
gets none, nor does a position with no description, and no CSV has the line. The sentence is the
platform's own, yet the bundle scan reads the line for every name, in schools.md too: it is no fixed line.

## The lines written word for word

Every line report.md writes word for word, with nothing from the caselist in it, is named once, in
:class:`_ReportLines` or as a line built from the renderer's own tables alone, and every circuit-wide
CSV's first line and header row too. :data:`FIXED_LINES` holds them by file for the bundle scan, which
passes over a tournament found in one of them (`v1-e32-t60`): the renderer and the scan read the same
text, so a change to the template changes both.

## What is written exactly, and what is escaped

A card's tag and short cite are written exactly as parsed in the CSV, but a tag holding a word of a
caselist school or team code, which the report left out (`v1-e32-t28`), is an empty cell there and in
report.md's tables. A position's label, an
impact card's tag and cite, and a quoted CP text, alternative or role of the ballot, in Markdown,
where a `|` would split a table cell and a `*` start emphasis, have those characters escaped with a
backslash and runs of whitespace made one space, so the cell shows the same text. Shares are
fractions to three places in the CSV and percentages to one place in Markdown, both rounded half up;
a delta is percentage points to one place, rounded half up, in both. Markdown writes counts with
thousands separators, the CSV without. A school or team code in schools.md is escaped
as a label is.
"""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction
from itertools import combinations, groupby
from types import MappingProxyType
from typing import Final

from debate_core.arguments.landscape.aff_assignment import (
    KRITIKAL_AFF_CARRY_METHOD,
    KRITIKAL_AFF_MARKER_METHOD,
    PLAN_TEXT_METHOD,
    TEAM_CARRY_METHOD,
    TRANSITION_PLAN_CARRY_METHOD,
    TRANSITION_PLAN_TEXT_METHOD,
)
from debate_core.domain.landscape import (
    LateDisclosures,
    OtherTopicFiles,
    PositionKind,
    PositionSide,
    TournamentEntrySnapshot,
)
from debate_core.domain.landscape_pages import Anchors
from debate_core.domain.landscape_report import (
    CHAIN_ROLES,
    IMPACT_KINDS,
    PLACED_CARD_METHOD,
    ChainCoverage,
    ChainRole,
    ImpactCard,
    ImpactCoverage,
    LandscapeReport,
    LeadInSource,
    PositionStats,
    SortedCards,
    TableTagsWithheld,
    TopCard,
)
from debate_core.domain.landscape_schools import RoundStance, SchoolRound, SchoolRow, SchoolView
from debate_core.domain.landscape_texts import (
    QUOTED_KINDS,
    AnalyticTextKind,
    CpPlanks,
    QuotedText,
    TextCoverage,
)
from debate_core.domain.landscape_trends import (
    WINDOW_DAYS,
    LandscapeTrends,
    TrendLabel,
    TrendRow,
    WeeklyTeams,
    window_start,
)
from debate_core.domain.search_source_links import NoTeamPage

__all__ = [
    "ARGUES_LEAD",
    "FIXED_LINES",
    "IMPACT_CARD_COLUMNS",
    "PLANK_TABLE_HEADER",
    "POSITION_COLUMNS",
    "SCHOOL_COLUMNS",
    "SCHOOL_ROUND_COLUMNS",
    "SORTED_BY_AI",
    "SORTED_IMPACT_CARD_COLUMNS",
    "SUMMARY_LEAD",
    "TOP_CARD_COLUMNS",
    "TREND_COLUMNS",
    "header_metadata",
    "render_impact_cards_csv",
    "render_markdown",
    "render_positions_csv",
    "render_school_rounds_csv",
    "render_schools_csv",
    "render_schools_markdown",
    "render_top_cards_csv",
    "render_trends_csv",
    "summary_line",
    "trend_metadata",
]

ARGUES_LEAD: Final = "What it argues: "
"""How a position's one-line description opens, in report.md and schools.md (`v1-e32-t69`). No other line
opens with it, which is how the bundle scan knows the line in the school view."""

SORTED_BY_AI: Final = "Sorted by AI"
"""Beside every role a model chose, wherever the report shows it (`v1-e32-t76`)."""
FRAMEWORK_ROW: Final = "Framework"
NO_LABELLED_CARD: Final = "No labelled card: "
NO_CARD_FOUND: Final = "No card found: "

SUMMARY_LEAD: Final = "**Written by AI from what teams disclosed. Check the files.** "
"""How a position's summary opens, in schools.md alone (`v1-e32-t70`): the PM's label, word for word. No other
line opens with it, which is how the bundle scan knows the line."""

POSITION_COLUMNS: Final = (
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
"""positions.csv's columns, in order (ac1)."""

TOP_CARD_COLUMNS: Final = (
    "position_id",
    "rank",
    "fingerprint",
    "teams_reading",
    "tag",
    "short_cite",
    "source_object_key",
    "element_index",
    "source_snapshot",
    "provenance_mode",
)
"""top_cards.csv's columns, in order (ac2)."""

IMPACT_CARD_COLUMNS: Final = (*TOP_CARD_COLUMNS, "scenario", "internal_link_tag")
SORTED_IMPACT_CARD_COLUMNS: Final = (*IMPACT_CARD_COLUMNS, "sorted_by", "internal_link_sorted_by")
"""impact_cards.csv's columns when a model sorted cards for the report (`v1-e32-t76`): `ai` beside a row, or
beside an internal link, whose role the model chose, and empty beside one a team labelled."""
"""impact_cards.csv's columns: a top card's, of the cluster's labelled copies (`v1-e32-t10`), then its
scenario and its labelled internal link's tag (`v1-e32-t14`), empty when that holds a word of a caselist
school or team code (`v1-e32-t25`). The card above it is report.md's only."""

TREND_COLUMNS: Final = (
    "position_id",
    "label",
    "kind",
    "weekly_teams",
    "weekly_share",
    "previous_teams",
    "previous_share",
    "delta_points",
    "trend_label",
    "held_back_by_team_floor",
)
"""trends.csv's columns, in order (`v1-e32-t04` ac1)."""

SCHOOL_COLUMNS: Final = ("school", "team_code", "side", "position_id", "rounds", "team_page")
"""schools.csv's columns, in order (`v1-e32-t04` ac4, as the PM's ruling of 2026-10-24 amended it, and
`v1-e32-t18`'s `team_page`: the team's openCaselist page, or empty)."""

SCHOOL_ROUND_COLUMNS: Final = (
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
"""school_rounds.csv's columns, in order (`v1-e32-t54`, the PM's ruling of 2026-11-06): one row per team,
position and round, the tournament and round as disclosed (empty when the filename gave none), `reads`
or `AT`, the snapshot the round was first seen in, and how many of the team's rounds the file holding
the position was disclosed for."""

_SCHOOL_ROUNDS_SHOWS: Final = (
    "school and team code as disclosed, the team's public openCaselist page, and beside each position the "
    "tournament, round and side of each round whose file holds it, as disclosed, never more "
    "(docs/policies/caselist-data-use.md, version 1.23); for the team only"
)
_SCHOOL_VIEW_SHOWS: Final = (
    "school and team code as disclosed, and the team's public openCaselist page, never more "
    "(docs/policies/caselist-data-use.md, version 1.14); for the team only"
)
_NO_TEAM_PAGE: Final = {
    NoTeamPage.UNREAD: "whose school or team code could not be read",
    NoTeamPage.CASELIST: "whose caselist is no address word",
    NoTeamPage.SCHOOL: "whose school is not one address word",
    NoTeamPage.TEAM_CODE: "whose team code is not one address word",
}
"""Why a team has no page link, as the school view counts it, in the order the rule checks."""
_BY_POSITION_SIDES: Final = (PositionSide.NEG, PositionSide.AFF, PositionSide.BOTH)
"""The by-position section's order (`v1-e32-t18`): the negative's DAs, CPs, Ks and Ts, then the aff's."""
_BY_POSITION_SIDE_PREFIXES: Final = {
    PositionSide.NEG: "",
    PositionSide.AFF: "Affirmative side: ",
    PositionSide.BOTH: "Either side: ",
}

_SIDE_HEADINGS: Final = {
    PositionSide.AFF: "Affirmative positions",
    PositionSide.NEG: "Negative positions",
    PositionSide.BOTH: "Positions either side reads",
}
_KIND_HEADINGS: Final = {
    PositionKind.AFF: "Affs",
    PositionKind.ADVANTAGE: "Advantages",
    PositionKind.DA: "Disadvantages",
    PositionKind.CP: "Counterplans",
    PositionKind.K: "Kritiks",
    PositionKind.T: "Topicality",
    PositionKind.THEORY: "Theory",
    PositionKind.VALUE: "Values",
    PositionKind.CRITERION: "Criteria",
    PositionKind.CONTENTION: "Contentions",
    PositionKind.RESPONSE: "Responses",
}
_IMPACT_NOUNS: Final = {PositionKind.ADVANTAGE: "Advantage", PositionKind.DA: "DA"}
"""How the line on documents with no labelled impact names each kind's documents."""
_METHOD_LABELS: Final = {
    PLACED_CARD_METHOD: "A card in the round placed under the aff",
    PLAN_TEXT_METHOD: "The round's plan text names the aff",
    TEAM_CARRY_METHOD: "The team's other rounds name the aff",
    KRITIKAL_AFF_MARKER_METHOD: "A file of the round holds a K-aff marker and no plan text",
    KRITIKAL_AFF_CARRY_METHOD: "The team's other rounds are assigned to the kritikal affirmative",
    TRANSITION_PLAN_TEXT_METHOD: (
        "The round's plan text under `Thus the plan`, `Thus plan` or `Thus` names the aff"
    ),
    TRANSITION_PLAN_CARRY_METHOD: "The team's other rounds name the aff by a plan text under `Thus`",
}
PLANK_TABLE_HEADER: Final = "| Solves | Rank | Teams | Plank |"
"""The header of a CP's plank table in report.md (`v1-e32-t16`), which the scan's section counts look for."""
_TEXT_KINDS: Final = {
    AnalyticTextKind.CP_TEXT: (
        "Counterplan texts",
        "a CP-text label (`Text:`, `CP Text`) or as the first `should` analytic of a block placed under a CP",
        "a CP",
    ),
    AnalyticTextKind.K_ALTERNATIVE: (
        "Kritik alternatives",
        "an alternative label (`Alt`, `The alternative is`)",
        "a K",
    ),
    AnalyticTextKind.ROLE_OF_THE_BALLOT: (
        "Roles of the ballot",
        "a role-of-the-ballot label (`Role of the ballot`, `ROB`, `The role of the ballot is`)",
        "a K",
    ),
}
"""Each quoted kind's heading, what finds it, and what it must be placed under (`v1-e32-t11`)."""
_TEXT_NOUNS: Final = {
    AnalyticTextKind.CP_TEXT: "CP text",
    AnalyticTextKind.K_ALTERNATIVE: "alternative",
    AnalyticTextKind.ROLE_OF_THE_BALLOT: "role of the ballot",
}
_ROLE_LABELS: Final = {
    ChainRole.UNIQUENESS: "Uniqueness",
    ChainRole.LINK: "Link",
    ChainRole.INTERNAL_LINK: "Internal link",
    ChainRole.IMPACT: "Impact",
    ChainRole.INHERENCY: "Inherency",
    ChainRole.SOLVENCY: "Solvency",
}
"""How report.md names each chain role (`v1-e32-t14`)."""
_MARKDOWN_SPECIAL: Final = re.compile(r"([\\`*_\[\]<>|])")
_WHITESPACE: Final = re.compile(r"\s+")
_NOT_IN_ANCHOR: Final = re.compile(r"[^\w\- ]")
_THOUSANDTH: Final = Decimal("0.001")
_TENTH: Final = Decimal("0.1")


class _ReportLines:
    """Every line report.md writes word for word, which is why the scan passes over it (`v1-e32-t60`).

    A line here carries nothing from the caselist: no position, tag, cite, count or team. The renderer
    writes each one from here and :data:`FIXED_LINES` hands them to the scan, so the two cannot drift. A
    line the template writes with a value in it is not here, and the scan reads it as it always has.
    """

    PROVENANCE_NOTE: Final = (
        "Every count comes from files teams disclosed to the caselist (FILE_IMPORT), not from evidence "
        "the platform has verified. No school, team or debater is named."
    )
    ABOUT_HEADING: Final = "## About this report"
    HOW_TO_READ_LEAD: Final = "How to read the numbers:"
    ROUNDS_BULLET: Final = (
        "* **Rounds** are disclosed rounds: one team, one side, one tournament round. A round reads a "
        "position when one of its cards is placed under it at or above the review threshold."
    )
    TEAMS_BULLET: Final = "* **Teams** are distinct teams, on any side."
    NEW_BULLET: Final = "* **New** means first disclosed after the previous snapshot."
    NEW_BULLET_FIRST_SNAPSHOT: Final = (
        "* **New** means first disclosed after the previous snapshot; this is the first, so "
        "nothing is marked new."
    )
    ANSWERS_BULLET: Final = (
        "* A card under an `AT:` heading answers a position and never counts as reading it, and so does "
        "a card placed under a position in a round on the other side: a `Midterms DA` block in an "
        "affirmative file is the 2AC answering it."
    )
    RUNS_THROUGH_BULLET: Final = (
        "* **What each impact runs through**, under its impact cards, names a rank by the first of these "
        "it has, marked with where the name came from: its **scenario**, heading words two or more teams "
        "use under the position (a `Scenario 1` heading's name, a named heading, or the words beside an "
        "impact or internal-link label, such as `Dome impact`), and where the coach has listed a position's "
        "scenarios only the coach's names, each with the teams of every heading listed under it; its "
        "**internal link**, the nearest card above it under the same position heading that a heading or its "
        "tag labels an internal link; its **link**, the nearest such card that a heading or its tag labels a "
        "link, never an answer such as `no link`, `link turn` or `non-unique`; and the **card above**: only "
        "the card that stands just before the impact in its block, which may not be its link. An impact or "
        "a framework card just before it names nothing. None is guessed. A rank with none of these is left "
        "out, since the table above already shows its tag, and each kind says how many were. A scenario "
        "name or a tag holding a word of a caselist school or team code is withheld, and the next one names "
        "the rank."
    )
    LINK_CHAIN_BULLET: Final = (
        "* **The link chain** of each advantage and DA is its most-read card for each role a team labelled, "
        "by a heading under the position or the tag's first words: uniqueness (`U`, `UQ`), link, internal "
        "link (`IL`) and impact, and for an advantage inherency and solvency. An `AT:` heading, a "
        "heading naming two roles, a framework card, and a card that answers the position or is read on the "
        "other side fill no role. The roles no team labelled are on one line under the table."
    )
    SORTED_BULLET: Final = (
        "* A role marked Sorted by AI was chosen by a model from the tag. Check the file. No team labelled "
        "that card. The impact cards, what each runs through and the link chains hold such cards beside the "
        "labelled ones, ranked together by teams, and the tag printed is the one the model was given. Where "
        "any team labelled a card, no model was asked: the role most teams gave it is every team's, with no "
        "mark."
    )
    CONTENTS_HEADING: Final = "## Contents"
    POSITIONS_HEADING: Final = "## Positions"
    NO_POSITION_READ: Final = "No position was read in this range."
    POSITION_TABLE_HEADER: Final = (
        "| Position | Rounds | Teams | Aff rounds | Neg rounds | Share of teams | First seen | New |"
    )
    IMPACT_TABLE_HEADER: Final = "| Rank | Teams | Tag | Cite | Scenario |"
    RUNS_THROUGH_LEAD: Final = "What each impact runs through:"
    LINK_CHAIN_LEAD: Final = "Link chain:"
    CHAIN_TABLE_HEADER: Final = "| Role | Teams | Tag | Cite |"
    ADVANTAGES_BY_AFF_HEADING: Final = "## Advantages by affirmative"
    NO_ADVANTAGE_UNDER_AN_AFF: Final = "No affirmative round assigned an aff reads an advantage."
    ADVANTAGE_TABLE_HEADER: Final = "| Advantage | Teams |"
    KRITIKAL_AFFS_HEADING: Final = "## Kritikal affirmatives"
    NO_KRITIKAL_ROUND: Final = "No affirmative round is assigned to it."
    NO_K_FAMILY: Final = "No K family is named in the K-aff files' headings."
    TEXTS_HEADING: Final = "## Counterplan texts, alternatives and roles of the ballot"
    TEXT_TABLE_HEADER: Final = "| Rank | Teams | Text |"
    PLANKS_HEADING: Final = "## Counterplan planks"
    NO_PLANK_PLACED: Final = "No plank was placed under a CP the team reads."
    NO_PLANK_SHOWN: Final = "None of them can be shown."
    OVERVIEWS_HEADING: Final = "## Overviews"
    OVERVIEWS_LEAD: Final = (
        "Counted, never quoted: data-use policy 1.13 does not list overviews, and the coach keeps it so "
        "(2026-10-24). Per position, the teams whose files hold an overview label (`Overview`, `O/V`, `OV`) "
        "under it, on each side."
    )
    NO_OVERVIEW_PLACED: Final = "No overview was placed under a position the team reads."
    OVERVIEW_TABLE_HEADER: Final = "| Position | Kind | Teams | Aff teams | Neg teams |"
    NEW_HEADING: Final = "## New this week"
    FIRST_SNAPSHOT: Final = "This is the caselist's first snapshot, so nothing is marked new."
    FIRST_WINDOW: Final = (
        "This is the caselist's first weekly window on this topic: every position read is NEW and none "
        "has a delta."
    )
    NO_POSITION_FIRST_READ: Final = "No position was first read on this topic in this week's window."
    NO_TREND_DRAWN: Final = "No trend is drawn: there is no earlier window on this topic to compare with."
    UNCLASSIFIED_HEADING: Final = "## Unclassified"
    UNCLASSIFIED_LEAD: Final = "What this report could not count:"
    METHODS_LEAD: Final = "How affirmative rounds were identified:"
    METHOD_TABLE_HEADER: Final = "| Method | Aff rounds |"
    TITLES_NOT_READ: Final = "The caselist's own round titles and cite entries are not read this season."
    """The PM's ruling of 2026-10-24 (`v1-e32-t09`): the site's round and cite titles are not taken."""


_PART_HEADINGS: Final = ("Affirmative", "Negative", "Neither side")
"""report.md's three parts, in order (`v1-e32-t20`)."""
_TREND_HEADINGS: Final = ("Rising", "Falling")
_CIRCUIT_WIDE_CSVS: Final = (
    ("positions", POSITION_COLUMNS),
    ("top_cards", TOP_CARD_COLUMNS),
    ("impact_cards", IMPACT_CARD_COLUMNS),
    ("trends", TREND_COLUMNS),
)
"""The circuit-wide CSVs, by the name their header block gives them, with their columns."""


def _part_heading(part: str) -> str:
    return f"# {part}"


def _side_heading(side: PositionSide) -> str:
    return f"## {_SIDE_HEADINGS[side]}"


def _kind_heading(kind: PositionKind) -> str:
    return f"### {_KIND_HEADINGS[kind]}"


def _impact_heading(kind: PositionKind) -> str:
    return f"#### {_KIND_HEADINGS[kind]}: impact cards"


def _no_card_line(roles: Sequence[ChainRole], sorted_too: bool) -> str:
    """The roles of a link chain with no card, in role order (`v1-e32-t75`). Once a model has sorted the
    unlabelled cards too, no card was found, labelled or not (`v1-e32-t76`)."""
    lead = NO_CARD_FOUND if sorted_too else NO_LABELLED_CARD
    return f"{lead}{', '.join(_ROLE_LABELS[role].lower() for role in roles)}."


def _no_card_lines() -> Iterator[str]:
    """Every such line a kind's roles can make."""
    for roles in CHAIN_ROLES.values():
        for count in range(1, len(roles) + 1):
            for chosen in combinations(roles, count):
                yield from (_no_card_line(chosen, sorted_too) for sorted_too in (False, True))


def _text_heading(kind: AnalyticTextKind) -> str:
    return f"### {_TEXT_KINDS[kind][0]}"


def _no_text_placed(kind: AnalyticTextKind) -> str:
    return f"No {_TEXT_NOUNS[kind]} was placed under {_TEXT_KINDS[kind][2]} the team reads."


def _trend_heading(heading: str) -> str:
    return f"## {heading}"


def _report_line(name: str) -> str:
    """A CSV's first line: the report it is."""
    return f"# report={name}"


def _column_row(columns: Sequence[str]) -> str:
    """A CSV's header row. Its columns are bare identifiers, which the CSV writer would quote none of."""
    return ",".join(columns)


FIXED_LINES: Final[Mapping[str, frozenset[str]]] = MappingProxyType(
    {
        "report.md": frozenset(
            {
                *(value for name, value in vars(_ReportLines).items() if name.isupper()),
                PLANK_TABLE_HEADER,
                *map(_part_heading, _PART_HEADINGS),
                *map(_side_heading, _SIDE_HEADINGS),
                *map(_kind_heading, _KIND_HEADINGS),
                *map(_impact_heading, IMPACT_KINDS),
                *_no_card_lines(),
                *map(_text_heading, QUOTED_KINDS),
                *map(_no_text_placed, QUOTED_KINDS),
                *map(_trend_heading, _TREND_HEADINGS),
            }
        ),
        **{
            f"{name}.csv": frozenset({_report_line(name), _column_row(columns)})
            for name, columns in _CIRCUIT_WIDE_CSVS
        },
        "impact_cards.csv": frozenset(
            {_report_line("impact_cards")}
            | {_column_row(columns) for columns in (IMPACT_CARD_COLUMNS, SORTED_IMPACT_CARD_COLUMNS)}
        ),
    }
)
"""Each circuit-wide file's fixed lines, by file name: the lines its template writes word for word.

The bundle scan passes over a tournament found in one of them, whole, in its own file
(`v1-e32-t60`, :mod:`debate_core.application.landscape_scan`). In report.md they are
:class:`_ReportLines` and the lines built from the renderer's own tables alone (a part's, side's or
kind's heading, the chain roles with no labelled card); in a CSV, its first line and its header row."""


def header_metadata(report: LandscapeReport) -> dict[str, str]:
    """The facts every CSV's header block records, in order; the staleness hook adds its own."""
    header = report.header
    return {
        "caselist": header.caselist,
        "snapshot": header.snapshot.isoformat(),
        "previous_snapshot": header.previous_snapshot.isoformat() if header.previous_snapshot else "",
        "topic_id": header.topic_id,
        "taxonomy_version": header.taxonomy_version,
        "overrides_digest": header.overrides_digest,
        "parser_version": header.parser_version,
        "prompt_version": header.prompt_version,
        "review_threshold": f"{header.review_threshold:g}",
        "coverage_cards": f"{header.cards_placed}/{header.cards}",
        "coverage_rounds": f"{header.rounds_with_a_read}/{header.rounds}",
        "share_of_teams_over": (
            f"teams disclosing on the position's side: aff {header.aff_teams}, neg {header.neg_teams}, "
            f"either side {header.teams}"
        ),
        "provenance_mode": header.provenance_mode.value,
    }


def render_positions_csv(report: LandscapeReport, metadata: Mapping[str, str]) -> str:
    """positions.csv: the header block, then one row per position read."""
    return _csv(
        metadata,
        "positions",
        POSITION_COLUMNS,
        (
            (
                stats.position_id,
                stats.label,
                stats.kind.value,
                str(stats.rounds),
                str(stats.teams),
                str(stats.aff_rounds),
                str(stats.neg_rounds),
                stats.first_seen_snapshot.isoformat(),
                "true" if stats.is_new else "false",
                _fraction(*stats.share_of_teams),
            )
            for stats in report.positions
        ),
    )


def render_top_cards_csv(report: LandscapeReport, metadata: Mapping[str, str]) -> str:
    """top_cards.csv: the header block, then each position's most-read cards by rank."""
    return _csv(metadata, "top_cards", TOP_CARD_COLUMNS, map(_card_row, report.top_cards))


def render_impact_cards_csv(report: LandscapeReport, metadata: Mapping[str, str]) -> str:
    """impact_cards.csv: the header block with each kind's unlabelled documents, then the impact cards."""
    impacts = {
        "impact_cards_per_position": str(report.header.impact_cards_per_position),
        **{
            f"no_labelled_impact_{one.kind.value}": f"{one.unlabelled_documents}/{one.documents}"
            for one in report.impact_coverage
        },
    }
    sorting = report.sorted_cards is not None
    return _csv(
        {**metadata, **impacts},
        "impact_cards",
        SORTED_IMPACT_CARD_COLUMNS if sorting else IMPACT_CARD_COLUMNS,
        (
            (
                *_card_row(card),
                card.scenario or "",
                card.internal_link_tag or "",
                *(map(_sorted_by, (card.sorted_by_ai, card.internal_link_sorted_by_ai)) if sorting else ()),
            )
            for card in report.impact_cards
        ),
    )


def _sorted_by(ai: bool) -> str:
    return "ai" if ai else ""


def _card_row(card: TopCard) -> tuple[str, ...]:
    return (
        card.position_id,
        str(card.rank),
        card.fingerprint,
        str(card.teams_reading),
        card.tag or "",
        card.short_cite or "",
        card.source_object_key,
        str(card.element_index),
        card.source_snapshot.isoformat(),
        card.provenance_mode.value,
    )


def _csv(
    metadata: Mapping[str, str], name: str, columns: Sequence[str], rows: Iterable[Sequence[str]]
) -> str:
    out = io.StringIO()
    out.write(f"{_report_line(name)}\n")
    for key, value in metadata.items():
        out.write(f"# {key}={_one_line(value)}\n")
    out.write(f"{_column_row(columns)}\n")
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


def render_markdown(report: LandscapeReport, trends: LandscapeTrends | None = None) -> str:
    """report.md, without the stale-data banner: the service passes it through the hook.

    The header, a contents list, then each part with a section (`v1-e32-t20`): the affirmative's, the
    negative's, and those of neither side. With `trends`, its new, rising and falling sections are
    theirs (`v1-e32-t04`); without, the new section is `v1-e32-t03`'s.
    """
    affirmative, negative, neither_side = _PART_HEADINGS
    argues = _Argues(report)
    # The parts are built in the order they are printed, so a position's first heading takes its line.
    parts = {
        affirmative: [
            *_positions_section(report, PositionSide.AFF, argues),
            *_advantages_section(report, argues),
            *_kritikal_section(report),
        ],
        negative: [
            *_positions_section(report, PositionSide.NEG, argues),
            *_texts_sections(report, argues),
            *_planks_section(report, argues),
        ],
        neither_side: [
            *_no_positions_section(report),
            *_positions_section(report, PositionSide.BOTH, argues),
            *_overviews_section(report),
            *(_new_section(report) if trends is None else _trend_sections(trends)),
            *_unclassified_section(report),
        ],
    }
    lines = _header_section(report, trends)
    lines += _contents_section(parts)
    for part, part_lines in parts.items():
        if part_lines:
            lines += [_part_heading(part), "", *part_lines]
    return "\n".join(lines).rstrip("\n") + "\n"


def _argues_lines(description: str | None) -> list[str]:
    """What a position argues, as a paragraph under its heading; nothing when it has no description."""
    return [f"{ARGUES_LEAD}{_cell(description)}", ""] if description else []


class _Argues:
    """What each position argues, given once: at the first heading that asks (`v1-e32-t69`)."""

    def __init__(self, report: LandscapeReport) -> None:
        self._waiting = dict(report.position_descriptions)

    def under(self, position_id: str) -> list[str]:
        return _argues_lines(self._waiting.pop(position_id, None))


def _contents_section(parts: Mapping[str, Sequence[str]]) -> list[str]:
    """One line per part with a section: its link, then each of its sections'."""
    lines = [_ReportLines.CONTENTS_HEADING, ""]
    for part, part_lines in parts.items():
        if part_lines:
            sections = ", ".join(
                f"[{line[3:]}](#{_anchor(line[3:])})" for line in part_lines if line.startswith("## ")
            )
            lines.append(f"* [{part}](#{_anchor(part)}): {sections}")
    return [*lines, ""]


def _anchor(heading: str) -> str:
    """A heading's link target as GitHub and most Markdown viewers write it."""
    return _NOT_IN_ANCHOR.sub("", heading.lower()).replace(" ", "-")


def _header_section(report: LandscapeReport, trends: LandscapeTrends | None = None) -> list[str]:
    header = report.header
    previous = header.previous_snapshot.isoformat() if header.previous_snapshot else "none (the first)"
    freshness = (
        f"Stale: the newest snapshot is {header.newest_snapshot.isoformat()}, "
        f"{header.snapshot_age_days} day(s) old (see the banner above)"
        if header.stale
        else f"Current: the newest snapshot is {header.newest_snapshot.isoformat()}, "
        f"{header.snapshot_age_days} day(s) old"
    )
    prompt = (
        f"{header.prompt_version} (deterministic classification, no model)"
        if header.prompt_version == "none"
        else header.prompt_version
    )
    return [
        f"# Argument landscape: {header.caselist} through {header.snapshot.isoformat()}",
        "",
        _ReportLines.PROVENANCE_NOTE,
        "",
        *_short_history(trends),
        *_part_of_a_week(trends),
        *_late_disclosures(header.late_disclosures),
        *_other_topic(header.other_topic_files),
        _ReportLines.ABOUT_HEADING,
        "",
        "| | |",
        "|---|---|",
        f"| Caselist | {header.caselist} |",
        f"| Snapshot | {header.snapshot.isoformat()} (previous: {previous}) |",
        *([f"| Weekly windows | {_windows_cell(trends)} |"] if trends is not None else []),
        f"| Topic | {header.topic_id} |",
        f"| Taxonomy version | {header.taxonomy_version} |",
        f"| Coach's overrides | {header.overrides_digest} |",
        f"| Parser version | {header.parser_version} |",
        f"| Prompt version | {prompt} |",
        f"| Classification coverage | {_of(header.cards_placed, header.cards, 'cards')}; "
        f"{_of(header.rounds_with_a_read, header.rounds, 'rounds')} |",
        f"| Review threshold | {header.review_threshold:g} |",
        f"| Disclosures counted | {header.rounds:,} rounds by {header.teams:,} teams: "
        f"{header.aff_rounds:,} aff rounds by {header.aff_teams:,} teams, "
        f"{header.neg_rounds:,} neg rounds by {header.neg_teams:,} teams |",
        f"| Data freshness | {freshness} |",
        "",
        _ReportLines.HOW_TO_READ_LEAD,
        "",
        _ReportLines.ROUNDS_BULLET,
        _ReportLines.TEAMS_BULLET,
        "* **Share of teams** is the teams that read a position on its own side, over the teams that "
        f"disclosed on that side through {header.snapshot.isoformat()}: {header.aff_teams:,} on the "
        f"affirmative, {header.neg_teams:,} on the negative, and all {header.teams:,} for a position either "
        "side reads.",
        _ReportLines.NEW_BULLET if header.previous_snapshot else _ReportLines.NEW_BULLET_FIRST_SNAPSHOT,
        _ReportLines.ANSWERS_BULLET,
        f"* Each position's {report.header.top_cards_per_position:,} most-read cards are in `top_cards.csv`, "
        "where near-duplicate copies of a card count as one card.",
        f"* **Impact cards**, under each advantage and DA, are up to {header.impact_cards_per_position:,} "
        "of its cards labelled as an impact, ranked by the teams reading them: a heading over the card says "
        "`impact` or `impacts` (not `no impact`, `impact defense` or `impact turn`) or `turns case`, or its "
        "tag opens with an impact word such as `extinction`, `existential` or `the impact`. Under an "
        "advantage, a heading saying `harms` or `harm` labels its impact too: debaters call that part of an "
        "advantage its impact. Only the labelled copies of a card count. An impact nobody labelled is not "
        "found, so each kind says how many of its documents carry no labelled impact. They are also in "
        "`impact_cards.csv`. The **Framework** row, last in the table, is the most-read card under the "
        "position that says how to compare impacts or which ethics to judge by: it is not an impact, so it "
        "has no rank.",
        _ReportLines.RUNS_THROUGH_BULLET,
        _ReportLines.LINK_CHAIN_BULLET,
        *_sorted_bullets(report.sorted_cards),
        _tags_left_empty(report.table_tags_withheld),
        *([_trends_bullet(trends)] if trends is not None else []),
        "",
    ]


def _sorted_bullets(counts: SortedCards | None) -> list[str]:
    """What the mark means, and what the model was asked (`v1-e32-t76`); nothing when it sorted no card."""
    if counts is None:
        return []
    return [
        _ReportLines.SORTED_BULLET,
        f"* The model (`{counts.model_id}`, prompt {counts.prompt_version}) gave a role to "
        f"{counts.given:,} of {_count(counts.asked, 'card')} asked about. On {counts.unlike_tags:,} of "
        "those asked, some team's tag shares under half its words with the one the model was given. "
        f"{_count(counts.labelled_cards, 'card')} took the role most teams gave. "
        f"{_count(counts.tied_cards, 'card')} had two roles tied and were left as their teams filed them.",
    ]


def _marked(name: str, sorted_by_ai: bool) -> str:
    return f"{name} ({SORTED_BY_AI})" if sorted_by_ai else name


def _tags_left_empty(withheld: TableTagsWithheld) -> str:
    """The header's line on the tags the tables withhold (`v1-e32-t28`), with how many per table."""
    return (
        "* **Tags left empty**: a tag holding a word of a caselist school or team code is withheld wherever "
        "the report quotes one. In the impact cards, the link chains, `top_cards.csv` and `impact_cards.csv` "
        "its cell is left empty and its row kept, with its rank, teams and cite: "
        f"{withheld.impact_cards:,} in the impact cards, {withheld.chain_cards:,} in the link chains and "
        f"{withheld.top_cards:,} in `top_cards.csv`. A tournament's words are not withheld: they are as "
        "often the topic's own words, and name no team without a team code."
    )


def _no_positions_section(report: LandscapeReport) -> list[str]:
    return [] if report.positions else [_ReportLines.POSITIONS_HEADING, "", _ReportLines.NO_POSITION_READ, ""]


def _positions_section(report: LandscapeReport, side: PositionSide, argues: _Argues) -> list[str]:
    """One side's positions by kind, with each advantage's and DA's impact block under its kind's table."""
    on_side = [stats for stats in report.positions if stats.side is side]
    if not on_side:
        return []
    lines = [_side_heading(side), ""]
    for kind, of_kind in groupby(on_side, key=lambda stats: stats.kind):
        lines += [
            _kind_heading(kind),
            "",
            _ReportLines.POSITION_TABLE_HEADER,
            "|---|---|---|---|---|---|---|---|",
        ]
        listed = list(of_kind)
        lines += [
            f"| {_cell(stats.label)} (`{stats.position_id}`) | {stats.rounds:,} | {stats.teams:,} | "
            f"{stats.aff_rounds:,} | {stats.neg_rounds:,} | {_percent(*stats.share_of_teams)} | "
            f"{stats.first_seen_snapshot.isoformat()} | {'yes' if stats.is_new else ''} |"
            for stats in listed
        ]
        lines.append("")
        if kind in IMPACT_KINDS:
            lines += _impact_block(report, kind, listed, argues)
    return lines


def _impact_block(
    report: LandscapeReport, kind: PositionKind, positions: Sequence[PositionStats], argues: _Argues
) -> list[str]:
    """Under an advantages or DAs table: its documents with no labelled impact, then each one's cards."""
    coverage = next(
        (one for one in report.impact_coverage if one.kind is kind),
        ImpactCoverage(kind=kind, documents=0, labelled_documents=0),
    )
    lines = [
        _impact_heading(kind),
        "",
        f"{_IMPACT_NOUNS[kind]} documents with no labelled impact: "
        f"{_of(coverage.unlabelled_documents, coverage.documents)}.",
        "",
    ]
    chains = next((one for one in report.chain_coverage if one.kind is kind), None)
    if chains is not None:
        lines += _chain_coverage_lines(kind, chains, report.sorted_cards is not None)
    for stats in positions:
        cards = [card for card in report.impact_cards if card.position_id == stats.position_id]
        framework = [card for card in report.framework_cards if card.position_id == stats.position_id]
        named = f"**{_cell(stats.label)}** (`{stats.position_id}`)"
        lines += [named if cards else f"{named}: no labelled impact card.", ""]
        lines += argues.under(stats.position_id)
        if cards or framework:
            lines += [_ReportLines.IMPACT_TABLE_HEADER, "|---|---|---|---|---|"]
            lines += [
                f"| {_marked(str(card.rank), card.sorted_by_ai)} | {card.teams_reading:,} | "
                f"{_cell(card.tag or '')} | {_cell(card.short_cite or '')} | {_cell(card.scenario or '')} |"
                for card in cards
            ]
            lines += [
                f"| {_marked(FRAMEWORK_ROW, card.sorted_by_ai)} | {card.teams_reading:,} | "
                f"{_cell(card.tag or '')} | {_cell(card.short_cite or '')} |  |"
                for card in framework
            ]
            lines.append("")
        lines += _lead_ins(cards)
        if chains is not None:
            lines += _chain_table(report, kind, stats.position_id)
    return lines


def _advantages_section(report: LandscapeReport, argues: _Argues) -> list[str]:
    """`v1-e32-t15`'s section: each assigned aff's and mechanism's top advantages, then what has no aff."""
    found = report.advantages_by_aff
    if found is None:
        return []
    lines = [
        _ReportLines.ADVANTAGES_BY_AFF_HEADING,
        "",
        "Under each aff, the advantages read in the affirmative rounds assigned to it (by the round's plan "
        "text or the team's other rounds), ranked by the teams reading them; the "
        f"{found.advantages_per_aff:,} the most teams read are shown. A round assigned to a mechanism counts "
        "under the mechanism and once under its aff. An advantage read in a round assigned to another aff is "
        "never counted under this one, and nothing is taken from an advantage's name.",
        "",
    ]
    if not found.affs:
        lines += [_ReportLines.NO_ADVANTAGE_UNDER_AN_AFF, ""]
    for one in found.affs:
        heading = f"{_cell(one.label)} (`{one.position_id}`)"
        lines += [
            f"#### {heading}, a mechanism of {_cell(one.mechanism_of_label)}"
            if one.mechanism_of_label is not None
            else f"### {heading}",
            "",
            *argues.under(one.position_id),
            f"{_count(one.rounds, 'assigned round')} by {_count(one.teams, 'team')}; "
            f"{one.advantage_teams:,} of the teams read an advantage.",
            "",
            _ReportLines.ADVANTAGE_TABLE_HEADER,
            "|---|---|",
        ]
        lines += [f"| {_cell(row.label)} (`{row.position_id}`) | {row.teams:,} |" for row in one.advantages]
        lines.append("")
        if one.more:
            noun = "advantage" if one.more == 1 else "advantages"
            lines += [f"And {one.more:,} more {noun}, read by {_count(one.more_teams, 'team')}.", ""]
    if found.without_advantages:
        listed = "; ".join(
            f"{_cell(one.label)} (`{one.position_id}`)"
            + (
                f", a mechanism of {_cell(one.mechanism_of_label)}"
                if one.mechanism_of_label is not None
                else ""
            )
            + f", {_count(one.rounds, 'round')}"
            for one in found.without_advantages
        )
        lines += [f"Assigned rounds with no advantage read: {listed}.", ""]
    unassigned = found.unassigned
    verb = "has" if unassigned.reads == 1 else "have"
    lines.append(
        f"{_count(unassigned.reads, 'advantage read')} in {_count(unassigned.rounds, 'affirmative round')}, "
        f"by {_count(unassigned.teams, 'team')}, {verb} no assigned aff."
    )
    if unassigned.placed_card_rounds:
        lines.append(
            f"A placed card identifies the aff of {unassigned.placed_card_rounds:,} of those rounds, and "
            "their advantages are not counted under it."
        )
    return [*lines, ""]


def _kritikal_section(report: LandscapeReport) -> list[str]:
    """`v1-e32-t17`'s group: the K-aff rounds by method, the guard's refusals, the families, what is left."""
    found = report.kritikal_affs
    if found is None:
        return []
    summary = report.unclassified
    lines = [
        _ReportLines.KRITIKAL_AFFS_HEADING,
        "",
        f"Affirmative rounds assigned to {_cell(found.label)} (`{found.position_id}`): a file of the round "
        "holds no plan text and a K-aff marker (a role of the ballot, an advocacy statement, `The 1AC is` or "
        "a method label), or the team's other rounds are assigned to it. A round whose plan text names an "
        "aff, or that another signal identifies, is not counted here. The markers are counted and never "
        "quoted.",
        "",
    ]
    if found.rounds:
        lines.append(
            f"{_count(found.rounds, 'affirmative round')} by {_count(found.teams, 'team')}: "
            f"{found.by_marker:,} by a marker in the round's own file, {found.by_carry:,} carried from the "
            "team's other rounds."
        )
    else:
        lines.append(_ReportLines.NO_KRITIKAL_ROUND)
    lines.append("")
    if found.refused_by_advantage == 1:
        lines.append(
            f"{found.refused_by_advantage:,} round was not carried into because its own file reads an "
            "advantage."
        )
    else:
        lines.append(
            f"{found.refused_by_advantage:,} rounds were not carried into because their own file reads an "
            "advantage."
        )
    lines.append("")
    if found.families:
        listed = "; ".join(
            f"{_cell(one.label)}, {_count(one.files, 'file')} ({_count(one.teams, 'team')})"
            for one in found.families
        )
        lines.append(
            "K families named in the K-aff files' headings, counted from their words and never placed: "
            f"{listed}."
        )
    else:
        lines.append(_ReportLines.NO_K_FAMILY)
    lines += [
        "",
        f"{_of(summary.aff_rounds_unidentified, summary.aff_rounds, 'affirmative rounds')} still have no "
        "identified aff.",
        "",
    ]
    return lines


def _chain_coverage_lines(kind: PositionKind, chains: ChainCoverage, sorted_too: bool) -> list[str]:
    """What a kind's scenarios, lead-ins and link chains could not see (`v1-e32-t14` ac3)."""
    rows = chains.impact_rows
    named = "; ".join(f"by {_NAMED_BY[one.source]}: {one.rows:,}" for one in chains.named_rows)
    gaps = ", ".join(
        f"{_ROLE_LABELS[gap.role].lower()} {gap.positions:,} of {chains.positions:,}"
        for gap in chains.roles_without_card
    )
    return [
        f"{_IMPACT_NOUNS[kind]} documents with no scenario heading and no role label: "
        f"{_of(chains.unstructured_documents, chains.documents)}.",
        "",
        f"* Impact rows: {rows:,}; with a scenario two or more teams name: {chains.rows_with_scenario:,}.",
        f"* Ranks named {named}; left out: {chains.rows_left_out:,}.",
        "* Scenario names withheld for holding a word of a caselist school or team code: "
        f"{chains.withheld_names:,}.",
        f"* Tags withheld for holding a word of a caselist school or team code: {chains.withheld_tags:,}.",
        f"* Positions with no {'card found' if sorted_too else 'labelled card'}, by role: {gaps}.",
        "",
    ]


_NAMED_BY: Final = {
    LeadInSource.SCENARIO: "a scenario",
    LeadInSource.INTERNAL_LINK: "an internal link",
    LeadInSource.LINK: "a link",
    LeadInSource.CARD_ABOVE: "the card above it",
}
"""How a kind's count of the rows each source names reads (`v1-e32-t25`)."""


def _lead_ins(cards: Sequence[ImpactCard]) -> list[str]:
    """The impact rows something names, each marked with its source (`v1-e32-t25`); nothing when none is."""
    named = [
        f"* Rank {card.rank}: {_cell(card.runs_through)} ({card.named_by.value}"
        f"{f', {SORTED_BY_AI}' if card.runs_through_sorted_by_ai else ''})"
        for card in cards
        if card.named_by is not None and card.runs_through is not None
    ]
    return [_ReportLines.RUNS_THROUGH_LEAD, "", *named, ""] if named else []


def _chain_table(report: LandscapeReport, kind: PositionKind, position_id: str) -> list[str]:
    """A position's most-read card per chain role, in role order, then the roles with none on one line; the
    line alone when no role has a card (`v1-e32-t75`)."""
    found = {card.role: card for card in report.chain_cards if card.position_id == position_id}
    lines: list[str] = []
    if found:
        lines += [_ReportLines.LINK_CHAIN_LEAD, "", _ReportLines.CHAIN_TABLE_HEADER, "|---|---|---|---|"]
        lines += [
            f"| {_marked(_ROLE_LABELS[role], found[role].sorted_by_ai)} | "
            f"{found[role].teams_reading:,} | {_cell(found[role].tag or '')} | "
            f"{_cell(found[role].short_cite or '')} |"
            for role in CHAIN_ROLES[kind]
            if role in found
        ]
        lines.append("")
    empty = [role for role in CHAIN_ROLES[kind] if role not in found]
    if empty:
        lines += [_no_card_line(empty, report.sorted_cards is not None), ""]
    return lines


def _texts_sections(report: LandscapeReport, argues: _Argues) -> list[str]:
    """`v1-e32-t11`'s negative section: each CP's and K's top texts word for word."""
    texts = report.texts
    if texts is None:
        return []
    coverage = {one.kind: one for one in texts.coverage}
    lines = [
        _ReportLines.TEXTS_HEADING,
        "",
        "The teams' own words, quoted as their files hold them (data-use policy 1.13), never beside a "
        "school or team code. A text belongs to the position its section is placed under: the nearest "
        "placed heading over its label, as a card is placed. A label under no placed heading is counted "
        "here and never placed by a guess. Texts worded alike are one text. Each CP and K shows the "
        f"{texts.texts_per_position:,} texts the most teams read, and how many more there are. A text naming "
        "a school of the caselist is withheld.",
        "",
    ]
    for kind in QUOTED_KINDS:
        _, found_by, under = _TEXT_KINDS[kind]
        one = coverage[kind]
        lines += [
            _text_heading(kind),
            "",
            f"Found by {found_by}: {one.labels:,} in {one.documents:,} files.",
            "",
            f"* Placed under {under} the team reads, and counted: {one.counted:,}.",
            _not_placed(one),
            "* Placed under another kind of position, as an answer, or in a round on the other side: "
            f"{one.elsewhere:,}.",
        ]
        if kind is AnalyticTextKind.CP_TEXT:
            lines.append(
                "* Left out by the actor guard (no actor in the 12 words before `should`): "
                f"{one.refused_by_guard:,}."
            )
        if one.withheld_texts:
            lines.append(f"* Withheld for naming a school: {_count(one.withheld_texts, 'text')}.")
        if one.unread:
            lines.append(f"* Could not be read again as they were read: {one.unread:,}.")
        lines.append("")
        shown = [position for position in texts.positions if position.kind is kind]
        if not shown:
            lines += [_no_text_placed(kind), ""]
        for position in shown:
            lines += [
                f"**{_cell(position.label)}** (`{position.position_id}`)",
                "",
                *argues.under(position.position_id),
                _ReportLines.TEXT_TABLE_HEADER,
                "|---|---|---|",
            ]
            lines += [line for row in position.texts for line in _text_rows(row)]
            lines.append("")
            if position.more is not None:
                more = position.more
                noun = "text" if more.texts == 1 else "texts"
                lines += [f"And {more.texts:,} more {noun}, read by {_count(more.teams, 'team')}.", ""]
    return lines


def _text_rows(row: QuotedText) -> list[str]:
    """A quoted text's rows: the text on its rank's row and, for a CP text shown whole (`v1-e32-t35`), each
    line under it on a row of its own, with no rank or teams. When fewer of the group's teams read the planks
    shown than its opening, the rank's row says how many do (the PM's review of 2026-10-31)."""
    first, *under = row.text.split("\n") if row.kind is AnalyticTextKind.CP_TEXT else [row.text]
    teams = f"{row.teams:,}"
    if under and row.text_teams is not None and row.text_teams < row.teams:
        teams += f" ({row.text_teams:,} with these planks)"
    return [f"| {row.rank} | {teams} | {_cell(first)} |", *(f"| | | {_cell(line)} |" for line in under)]


def _planks_section(report: LandscapeReport, argues: _Argues) -> list[str]:
    """`v1-e32-t16`'s negative section, after the CP texts: each CP's planks by the advantage they solve."""
    texts = report.texts
    if texts is None:
        return []
    one = next(found for found in texts.coverage if found.kind is AnalyticTextKind.CP_PLANK)
    lines = [
        _ReportLines.PLANKS_HEADING,
        "",
        "A CP's planks, quoted as its texts above are (data-use policy 1.13), never beside a school or team "
        "code. A CP text ending in a colon lists them in the paragraphs after it, up to the first card or "
        "heading, and a later `should` analytic past the actor guard, or a paragraph opening `Plank 2:`, "
        "`2.` or `Second,`, is one too. A plank solves each advantage its own words, a label just above it "
        'or a card under it name by an alias; one naming none is "solves: not named", never a guess. Each '
        f"CP shows, per advantage, the {texts.texts_per_position:,} planks the most teams read, and how many "
        "more there are. A plank naming a school of the caselist is withheld.",
        "",
        f"Found: {one.labels:,} in {one.documents:,} files.",
        "",
        f"* Placed under a CP the team reads, and counted: {one.counted:,}.",
        _not_placed(one),
        "* Placed under another kind of position, as an answer, or in a round on the other side: "
        f"{one.elsewhere:,}.",
        f"* Left out because their CP text fails the actor guard: {one.refused_by_guard:,}.",
        "* Labels naming the plank after them (a list paragraph that is only an advantage's alias): "
        f"{one.plank_labels:,}.",
        "* Cards under a plank saying `solves` with words no advantage's alias holds, counted and never "
        f"shown: {one.solves_other_words:,}.",
    ]
    if one.withheld_texts:
        lines.append(f"* Withheld for naming a school: {_count(one.withheld_texts, 'plank')}.")
    if one.unread:
        lines.append(f"* Could not be read again as they were read: {one.unread:,}.")
    lines.append("")
    if not texts.planks:
        return [*lines, _ReportLines.NO_PLANK_PLACED, ""]
    for planks in texts.planks:
        lines += [f"**{_cell(planks.label)}** (`{planks.position_id}`)", ""]
        lines += [*argues.under(planks.position_id), *_planks_table(planks)]
    return lines


def _overviews_section(report: LandscapeReport) -> list[str]:
    """`v1-e32-t11`'s overviews: counted on each side, never quoted."""
    texts = report.texts
    if texts is None:
        return []
    overview = next(one for one in texts.coverage if one.kind is AnalyticTextKind.OVERVIEW)
    lines = [
        _ReportLines.OVERVIEWS_HEADING,
        "",
        _ReportLines.OVERVIEWS_LEAD,
        "",
        f"Found: {overview.labels:,} in {overview.documents:,} files.",
        "",
        f"* Placed under a position the team reads, and counted: {overview.counted:,}.",
        _not_placed(overview),
        f"* Placed under an answer to a position: {overview.elsewhere:,}.",
        "",
    ]
    if not texts.overviews:
        return [*lines, _ReportLines.NO_OVERVIEW_PLACED, ""]
    lines += [_ReportLines.OVERVIEW_TABLE_HEADER, "|---|---|---|---|---|"]
    lines += [
        f"| {_cell(one.label)} (`{one.position_id}`) | {one.position_kind.value} | {one.teams:,} | "
        f"{one.aff_teams:,} | {one.neg_teams:,} |"
        for one in texts.overviews
    ]
    return [*lines, ""]


def _planks_table(planks: CpPlanks) -> list[str]:
    """One CP's planks under its texts: a row per plank shown, by the advantage it solves."""
    teams = _count(planks.teams, "team")
    summary = (
        f"Its planks: {planks.planks:,}, read by {teams}, by the advantage each solves. "
        "A plank naming two advantages is under each and counted once."
    )
    if planks.withheld:
        verb = "is" if planks.withheld == 1 else "are"
        summary += f" {planks.withheld:,} {verb} withheld for naming a school."
    lines = [summary, ""]
    if not planks.groups:
        return [*lines, _ReportLines.NO_PLANK_SHOWN, ""]
    lines += [PLANK_TABLE_HEADER, "|---|---|---|---|"]
    rest: list[str] = []
    for group in planks.groups:
        solves = _cell(group.label) if group.label is not None else "not named"
        lines += [f"| {solves} | {row.rank} | {row.teams:,} | {_cell(row.text)} |" for row in group.planks]
        if group.more is not None:
            noun = "plank" if group.more.texts == 1 else "planks"
            more_teams = _count(group.more.teams, "team")
            rest.append(f"* {solves}: and {group.more.texts:,} more {noun}, read by {more_teams}.")
    lines.append("")
    return [*lines, *rest, ""] if rest else lines


def _not_placed(coverage: TextCoverage) -> str:
    return (
        f"* Not placed: {coverage.unplaced:,} ({coverage.headings_place_nothing:,} under headings that place "
        f"nothing, such as `1NC` or `OFF`; {coverage.no_heading:,} under no heading)."
    )


def _new_section(report: LandscapeReport) -> list[str]:
    previous = report.header.previous_snapshot
    lines = [_ReportLines.NEW_HEADING, ""]
    if previous is None:
        return [*lines, _ReportLines.FIRST_SNAPSHOT, ""]
    new = [stats for stats in report.positions if stats.is_new]
    if not new:
        return [*lines, f"No position was first disclosed after {previous.isoformat()}.", ""]
    lines += [f"Positions first disclosed after {previous.isoformat()}:", ""]
    lines += [
        f"* {_cell(stats.label)} (`{stats.position_id}`, {stats.kind.value}): "
        f"{_count(stats.rounds, 'round')}, {_count(stats.teams, 'team')}"
        for stats in new
    ]
    return [*lines, ""]


def _short_history(trends: LandscapeTrends | None) -> list[str]:
    """The notice on the report's face when its windows span less than a full topic cycle (ADR-0016)."""
    if trends is None or trends.covers_full_topic_cycle:
        return []
    count = _count(len(trends.windows), "weekly window")
    span = f"{window_start(trends.windows[0]).isoformat()} to {trends.snapshot.isoformat()}"
    if trends.topic_from is None or trends.topic_to is None:
        cycle = "and the topic's dates are not known here, so it may cover less than a full topic cycle"
    else:
        cycle = (
            f"of a topic that runs {trends.topic_from.isoformat()} to {trends.topic_to.isoformat()}: less "
            "than a full topic cycle"
        )
    return [
        f"**Short history.** The data covers {count} on this topic, {span}, {cycle}. A trend here is one "
        "week's change against the week before, not a season's.",
        "",
    ]


def _part_of_a_week(trends: LandscapeTrends | None) -> list[str]:
    """The notice on the report's face when only a tournament entry puts its own snapshot on the topic."""
    partial = trends.partial(trends.snapshot) if trends is not None else None
    if partial is None:
        return []
    return [
        f"**Part of a week.** topics.yaml puts the {partial.snapshot.isoformat()} snapshot on this topic "
        f"only through {_entries(partial)}: this report reads "
        f"{partial.disclosures_on_topic:,} of the snapshot's {partial.disclosures:,} disclosures, "
        f"{'theirs on this topic' if partial.names_withheld else 'those the entry names'}, not the whole "
        "week.",
        "",
    ]


def _late_disclosures(late: LateDisclosures | None) -> list[str]:
    """The line beside "Part of a week" when the snapshot's range has an earlier topic, even at 0 (t51).

    It names no tournament: only how many disclosures name one first disclosed before this topic began.
    """
    if late is None:
        return []
    percent = _percent(late.late, late.disclosures)
    share = f"{late.late:,} of {late.disclosures:,} disclosures this week ({percent})"
    began = f"name a tournament first disclosed before this topic began on {late.range_from.isoformat()}"
    if late.moved:
        line = f"**Earlier topic:** {share} {began}, and are counted on {late.earlier_topic}, not here."
    else:
        line = f"**Late disclosures:** {share} {began}, and are counted here."
    if late.this_topic_only is not None and late.earlier_topic_only is not None and late.late_sources:
        files = f"Of their {_count(late.late_sources, 'file')}"
        if late.moved:
            line += (
                f" {files}, {late.this_topic_only:,} hold only this topic's words in tags and headings, and "
                f"{late.earlier_topic_only:,} only the earlier topic's."
            )
        else:
            line += (
                f" {files}, {late.earlier_topic_only:,} hold only the earlier topic's words in tags and "
                f"headings, and {late.this_topic_only:,} only this topic's."
            )
    return [line, ""]


def _other_topic(other: OtherTopicFiles | None) -> list[str]:
    """The "Other topic" group's one line, even at 0 (`v1-e32-t67`): counts only, no tournament or school."""
    if other is None:
        return []
    return [
        f"**Other topic:** {other.set_apart:,} of {_count(other.files, 'file')} from this topic's early "
        f"tournaments hold {other.other_topic}'s words in tags and headings and none of this topic's, and "
        "are in no position, team count or trend here. Files holding both topics' words "
        f"({other.both_topics:,}) or neither's ({other.neither_topic:,}) stay on this topic.",
        "",
    ]


def _partial_base(trends: LandscapeTrends) -> str:
    """The words a comparison adds when the previous window is a partial base; empty for a whole week."""
    partial = trends.partial(trends.previous_snapshot)
    if partial is None:
        return ""
    return (
        f", a partial base: only the {partial.disclosures_on_topic:,} of its {partial.disclosures:,} "
        f"disclosures {_entries_put(partial)} on this topic"
    )


def _entries(partial: TournamentEntrySnapshot) -> str:
    """The snapshot's tournament entries, by public name, or counted when their names are withheld."""
    if not partial.names_withheld:
        return f"its tournament entry ({_names(partial.tournaments)})"
    return f"its {_count(len(partial.tournaments), 'early tournament')}"


def _entries_put(partial: TournamentEntrySnapshot) -> str:
    several = partial.names_withheld and len(partial.tournaments) > 1
    return f"{_entries(partial)} {'put' if several else 'puts'}"


def _names(names: Sequence[str]) -> str:
    return ", ".join(names)


def _windows_cell(trends: LandscapeTrends) -> str:
    first = _window(trends.windows[0])
    on_topic = f"{len(trends.windows):,} on this topic, the first {first}"
    this_week = _window(trends.snapshot)
    if trends.topic_change is not None:
        change = trends.topic_change
        return (
            f"{on_topic}; this week's {this_week}. The snapshot before, "
            f"{change.previous_snapshot.isoformat()}, is on {change.previous_topic_id}, so no trend is drawn"
        )
    if trends.previous_snapshot is None:
        return f"{on_topic}; no earlier window to compare with"
    days = (trends.snapshot - trends.previous_snapshot).days
    gap = (
        ""
        if days == WINDOW_DAYS
        else f" (not the week before: {days - WINDOW_DAYS:,} day(s) between them are in no window)"
    )
    return (
        f"{on_topic}; this week's {this_week}, compared with {_window(trends.previous_snapshot)}"
        f"{_partial_base(trends)}{gap}"
    )


def _window(snapshot: date) -> str:
    return f"{window_start(snapshot).isoformat()} to {snapshot.isoformat()}"


def _trends_bullet(trends: LandscapeTrends) -> str:
    previous = trends.previous
    weekly = (
        f"this week {trends.weekly.aff_teams:,} on the affirmative and {trends.weekly.neg_teams:,} on the "
        "negative"
    )
    if previous is not None:
        weekly += f", the previous {previous.aff_teams:,} and {previous.neg_teams:,}"
    return (
        "* **Trends** compare this week's window with the previous one. A round counts in the week its file "
        "was first disclosed, whatever path it was later filed under, and a position's share is the teams "
        "that read it that week on its own side over the week's teams disclosing on that side: "
        f"{weekly}. **NEW** is read for the first time on this topic; **RISING** and **FALLING** moved by "
        f"at least {_points_text(trends.threshold_points)} points with at least "
        f"{_count(trends.minimum_teams, 'team')} reading it in one of the two weeks; everything else is "
        "**STEADY**. Every position's row is in `trends.csv`."
    )


def _trend_sections(trends: LandscapeTrends) -> list[str]:
    lines = [_ReportLines.NEW_HEADING, ""]
    new = trends.labelled(TrendLabel.NEW)
    if trends.topic_change is not None:
        change = trends.topic_change
        lines += [
            f"The topic changed: the previous snapshot, {change.previous_snapshot.isoformat()}, is on "
            f"{change.previous_topic_id}. A trend never compares two topics, so this is the first window "
            f"of {trends.topic_id} here: every position read is NEW and none has a delta.",
            "",
        ]
    elif trends.previous_snapshot is None:
        lines += [
            _ReportLines.FIRST_WINDOW,
            "",
        ]
    elif (partial := trends.partial(trends.previous_snapshot)) is not None:
        lines += [
            f"The previous window, {_window(partial.snapshot)}, is a partial base: it holds only the "
            f"{partial.disclosures_on_topic:,} of its {partial.disclosures:,} disclosures "
            f"{_entries_put(partial)} on this topic. Every delta below compares this "
            "week with that part of a week, not with a whole one.",
            "",
        ]
    if new:
        lines += [
            f"Positions first read on this topic in this week's window, {_window(trends.snapshot)}:",
            "",
        ]
        lines += [
            f"* {_cell(row.label)} (`{row.position_id}`, {row.kind.value}): "
            f"{_count(row.weekly_teams, 'team')}, {_percent(row.weekly_teams, row.weekly_disclosing)} of the "
            f"week's {_side_teams(row)}"
            for row in new
        ]
        lines.append("")
    else:
        lines += [_ReportLines.NO_POSITION_FIRST_READ, ""]
    for heading, label, direction in (
        (_TREND_HEADINGS[0], TrendLabel.RISING, "rose"),
        (_TREND_HEADINGS[1], TrendLabel.FALLING, "fell"),
    ):
        lines += [_trend_heading(heading), ""]
        if trends.previous_snapshot is None:
            lines += [_ReportLines.NO_TREND_DRAWN, ""]
            continue
        rows = sorted(trends.labelled(label), key=lambda row: (-abs(row.delta_points or 0), row.position_id))
        rule = (
            f"by at least {_points_text(trends.threshold_points)} points of the week's teams on its side, "
            f"with at least {_count(trends.minimum_teams, 'team')} reading it in one of the two weeks"
        )
        if not rows:
            lines += [f"No position {direction} {rule}.", ""]
        else:
            lines += [f"Positions that {direction} {rule}:", ""]
            lines += [f"* {_trend_line(row)}" for row in rows]
            lines.append("")
    if trends.held_back:
        lines += [
            f"Held back by the team floor: {_count(trends.held_back, 'position')} moved by "
            f"{_points_text(trends.threshold_points)} points or more, but fewer than "
            f"{_count(trends.minimum_teams, 'team')} read them in either week, so they are STEADY. Every "
            "position's row is in `trends.csv`.",
            "",
        ]
    return lines


def _trend_line(row: TrendRow) -> str:
    previous_teams = row.previous_teams or 0
    return (
        f"{_cell(row.label)} (`{row.position_id}`, {row.kind.value}): "
        f"{_percent(previous_teams, row.previous_disclosing or 0)} to "
        f"{_percent(row.weekly_teams, row.weekly_disclosing)} of the week's {_side_teams(row)} "
        f"({_signed_points(row.delta_points)} points), "
        f"{_count(previous_teams, 'team')} to {row.weekly_teams:,}"
    )


def _side_teams(row: TrendRow) -> str:
    if row.side is PositionSide.AFF:
        return "affirmative teams"
    if row.side is PositionSide.NEG:
        return "negative teams"
    return "teams"


def trend_metadata(trends: LandscapeTrends) -> dict[str, str]:
    """The facts trends.csv's header block adds to the report's, in order."""
    previous = trends.previous_snapshot
    full = trends.covers_full_topic_cycle
    return {
        "window": f"{window_start(trends.snapshot).isoformat()}/{trends.snapshot.isoformat()}",
        "previous_window": f"{window_start(previous).isoformat()}/{previous.isoformat()}" if previous else "",
        "windows_on_topic": str(len(trends.windows)),
        "first_window": f"{window_start(trends.windows[0]).isoformat()}/{trends.windows[0].isoformat()}",
        "topic_cycle": (
            f"{trends.topic_from.isoformat()}/{trends.topic_to.isoformat()}"
            if trends.topic_from and trends.topic_to
            else "unknown"
        ),
        "full_topic_cycle": "unknown" if full is None else ("true" if full else "false"),
        "topic_changed_from": (
            f"{trends.topic_change.previous_topic_id} on {trends.topic_change.previous_snapshot.isoformat()}"
            if trends.topic_change
            else ""
        ),
        "trend_threshold_points": _points_text(trends.threshold_points),
        "trend_minimum_teams": str(trends.minimum_teams),
        "weekly_share_over": _weekly_over(trends.weekly),
        "previous_share_over": _weekly_over(trends.previous) if trends.previous else "",
        "held_back_by_team_floor": str(trends.held_back),
    }


def _weekly_over(weekly: WeeklyTeams) -> str:
    return (
        "teams with a round first seen in the window, on the position's side: "
        f"aff {weekly.aff_teams}, neg {weekly.neg_teams}, either side {weekly.teams}"
    )


def render_trends_csv(trends: LandscapeTrends, metadata: Mapping[str, str]) -> str:
    """trends.csv: the report's header block and the trends', then one row per position (ac1)."""
    return _csv(
        {**metadata, **trend_metadata(trends)},
        "trends",
        TREND_COLUMNS,
        (
            (
                row.position_id,
                row.label,
                row.kind.value,
                str(row.weekly_teams),
                _fraction(row.weekly_teams, row.weekly_disclosing),
                "" if row.previous_teams is None else str(row.previous_teams),
                ""
                if row.previous_teams is None
                else _fraction(row.previous_teams, row.previous_disclosing or 0),
                _points_csv(row.delta_points),
                row.trend.value,
                "true" if row.held_back_by_team_floor else "false",
            )
            for row in trends.rows
        ),
    )


def render_schools_csv(view: SchoolView, metadata: Mapping[str, str]) -> str:
    """schools.csv: the header block, then one row per team, side and position (ac4)."""
    extra = {
        "shows": _SCHOOL_VIEW_SHOWS,
        "rounds_on_no_side": str(view.rounds_on_no_side),
        "rounds_with_no_team": str(view.rounds_with_no_team),
        "team_pages": _team_pages(view),
    }
    return _csv(
        {**metadata, **extra},
        "schools",
        SCHOOL_COLUMNS,
        (
            (
                row.school,
                row.team_code,
                row.side.value,
                row.position_id,
                str(row.rounds),
                view.team_page(row) or "",
            )
            for row in view.rows
        ),
    )


def render_school_rounds_csv(view: SchoolView, metadata: Mapping[str, str]) -> str:
    """school_rounds.csv: the header block, then one row per team, position and round (`v1-e32-t54`)."""
    return _csv(
        {**metadata, "shows": _SCHOOL_ROUNDS_SHOWS},
        "school_rounds",
        SCHOOL_ROUND_COLUMNS,
        (
            (
                line.school,
                line.team_code,
                line.position_id,
                line.stance.value,
                line.side.value,
                line.tournament or "",
                line.round_label or "",
                line.snapshot.isoformat(),
                str(line.rounds_in_file),
                view.team_page(line) or "",
            )
            for line in view.round_lines
        ),
    )


def render_schools_markdown(
    view: SchoolView, report: LandscapeReport, summaries: Mapping[str, str] | None = None
) -> str:
    """schools.md, without the stale-data banner: the per-school view, by school (ac4), then by position.

    `summaries` are the positions' summaries by id (`v1-e32-t70`), each printed on its position's own page and
    in no other file; a position with none reads as it did without them.
    """
    header = report.header
    left_out = (
        f"{_count(view.rounds_on_no_side, 'round')} on no readable side; "
        f"{_count(view.rounds_with_no_team, 'round')} whose path named no school or team code"
    )
    lines = [
        f"# Positions by school: {view.caselist} through {view.snapshot.isoformat()}",
        "",
        "This page names schools and team codes exactly as they were disclosed, links each team's public "
        "openCaselist page, and names under each team's positions the tournament, round and side of each "
        "round whose file holds it, as disclosed, and nothing more: no debater, and no text from anyone's "
        "files. It is for the team only, and stays on this machine and in the private bucket.",
        "",
        "Every count comes from files teams disclosed to the caselist (FILE_IMPORT), not from evidence the "
        "platform has verified. A row is a team's rounds on one side that the landscape report counts as "
        "reading the position.",
        "",
        "| | |",
        "|---|---|",
        f"| Caselist | {view.caselist} |",
        f"| Snapshot | {view.snapshot.isoformat()} |",
        f"| Topic | {header.topic_id} |",
        f"| Taxonomy version | {header.taxonomy_version} |",
        f"| Coach's overrides | {header.overrides_digest} |",
        f"| Schools | {view.schools:,}, with {_count(view.teams, 'team code')} |",
        f"| Team pages | {_team_pages(view)} |",
        f"| Round lines | {_round_lines_count(view)} |",
        f"| Left out | {left_out} |",
        "",
        "## By school",
        "",
        _ROUND_LINES_LEAD,
        "",
    ]
    if not view.rows and not view.round_lines:
        lines += ["No team read a counted position in this range.", ""]
    rows_of = {
        school: list(rows) for school, rows in groupby(view.rows, key=lambda row: row.school.casefold())
    }
    lines_of = {
        school: list(found)
        for school, found in groupby(view.round_lines, key=lambda line: line.school.casefold())
    }
    # Every heading of the file, in order, as the pilot anchors them: a team's link is its heading's.
    anchors = Anchors()
    anchors.add(_one_line(lines[0].removeprefix("# ")))
    anchors.add("By school")
    for school in sorted(
        rows_of.keys() | lines_of.keys(), key=lambda school: _school_order(school, rows_of, lines_of)
    ):
        listed = rows_of.get(school, [])
        shown = listed[0].school if listed else lines_of[school][0].school
        anchors.add(_one_line(shown))
        lines += [f"### {_cell(shown)}", ""]
        if listed:
            lines += ["| Team code | Side | Position | Rounds |", "|---|---|---|---|"]
            lines += [
                f"| {_cell(row.team_code)} | {row.side.value} | `{row.position_id}` | {row.rounds:,} |"
                for row in listed
            ]
        else:
            lines.append("No team of this school read a counted position.")
        lines.append("")
        lines += _school_teams(view, listed, lines_of.get(school, []), anchors)
    lines += _by_position_section(view, report, summaries or {})
    return "\n".join(lines).rstrip("\n") + "\n"


_ROUND_LINES_LEAD: Final = (
    "Under each school's table, its teams, each with a link to its openCaselist page, or a note that it "
    "has none, and a link to its rounds under its own heading. A team's rounds are one line per round "
    "under each position: the positions the team reads first, in the table's order, then those it only "
    "answers. Lines are newest snapshot first, and give the tournament and round exactly as the team's "
    "filename gave them, the round's side, "
    'and `reads`, or `AT` where the round\'s file answers the position. "One file for N rounds" marks a '
    "round whose file holding the position the team disclosed for N of its rounds, so those rounds may be "
    "one file disclosed again rather than N rounds that each read it."
)
_TEAM_LIST_LEAD: Final = "Each team's rounds, on a page of its own:"
_NOT_DISCLOSED: Final = {"tournament": "no tournament disclosed", "round": "no round disclosed"}
_LINE_START: Final = re.compile(r"^(\d+)([.)])|^([#+=-])")
"""What, starting a list item's text, CommonMark reads as a list marker or a heading."""


def _school_order(
    school: str, rows_of: Mapping[str, list[SchoolRow]], lines_of: Mapping[str, list[SchoolRound]]
) -> tuple[str, str]:
    shown = rows_of[school][0].school if school in rows_of else lines_of[school][0].school
    return (school, shown)


def _round_lines_count(view: SchoolView) -> str:
    at = sum(line.stance is RoundStance.AT for line in view.round_lines)
    return f"{len(view.round_lines):,}: {len(view.round_lines) - at:,} reads, {at:,} AT"


def _school_teams(
    view: SchoolView, rows: Sequence[SchoolRow], lines: Sequence[SchoolRound], anchors: Anchors
) -> list[str]:
    """One school's teams: a list linking each to its openCaselist page and its rounds, then each team's
    rounds under a `####` heading, its positions with a line per round (`v1-e32-t54`, `v1-e32-t57`).

    The pilot makes a page of each team's heading (the PM's ruling of 2026-11-07), so a school's page
    holds its table and this list, and a team's page its rounds. `anchors` is every heading of the file
    so far, so each link is to its team's heading wherever a team code repeats another heading."""
    by_team = {code: list(team) for code, team in groupby(lines, key=lambda line: line.team_code)}
    teams: dict[str, SchoolRow | SchoolRound] = {code: found[0] for code, found in by_team.items()}
    for row in rows:
        teams.setdefault(row.team_code, row)
    if not teams:
        return []
    links = [anchors.add(_one_line(code)) for code in teams]
    out = [_TEAM_LIST_LEAD, ""]
    for (code, first), anchor in zip(teams.items(), links, strict=True):
        url = view.team_page(first)
        page = "no openCaselist page" if url is None else f"[openCaselist]({url})"
        out.append(f"- {_item(code)}: [round by round](#{anchor}), {page}")
    out.append("")
    for code in teams:
        out += [f"#### {_cell(code)}", ""]
        for (position_id, answers_only), under in groupby(
            by_team.get(code, []), key=lambda line: (line.position_id, line.answers_only)
        ):
            out.append(f"- `{position_id}`" + (" (answers only)" if answers_only else ""))
            out += [f"  - {_round_line(line)}" for line in under]
        out.append("")
    return out


def _round_line(line: SchoolRound) -> str:
    tournament = _item(line.tournament) if line.tournament else _NOT_DISCLOSED["tournament"]
    played = _item(line.round_label) if line.round_label else _NOT_DISCLOSED["round"]
    mark = f" (one file for {line.rounds_in_file:,} rounds)" if line.rounds_in_file > 1 else ""
    return f"{tournament}, {played}, {line.side.value}, {line.stance.value}{mark}"


def _item(text: str) -> str:
    """`text` as a list item shows it: escaped as a cell is, and never read as a marker or a heading."""
    return _LINE_START.sub(
        lambda found: f"{found[1]}\\{found[2]}" if found[1] else f"\\{found[3]}", _cell(text)
    )


def _team_pages(view: SchoolView) -> str:
    """How many teams link to their page, and why the rest do not."""
    without = view.teams_without_team_page
    text = (
        f"{view.teams_with_team_page:,} of {_count(view.teams, 'team code')} link to their openCaselist page"
    )
    if not without:
        return text
    reasons = ", ".join(
        f"{without[reason]:,} {_NO_TEAM_PAGE[reason]}" for reason in NoTeamPage if without[reason]
    )
    return f"{text}; {without.total():,} do not: {reasons}"


def summary_line(summary: str) -> str:
    """A position's summary as its page prints it, after its label (`v1-e32-t70`)."""
    return f"{SUMMARY_LEAD}{_cell(summary)}"


def _summary_lines(summary: str | None) -> list[str]:
    return [summary_line(summary), ""] if summary else []


def _by_position_section(
    view: SchoolView, report: LandscapeReport, summaries: Mapping[str, str]
) -> list[str]:
    """Each position the view's teams read, by side and kind in the report's order, its teams by rounds."""
    lines = [
        "## By position",
        "",
        "The negative's positions by kind, then the affirmative side's, in the report's order. Under each, "
        "every team that read it, by rounds. A team's openCaselist page lists the rounds it disclosed, with "
        "their files; it is linked when the school and the team code are each one word of the page's "
        "address.",
        "",
    ]
    by_position: dict[str, list[SchoolRow]] = {}
    for row in view.rows:
        by_position.setdefault(row.position_id, []).append(row)
    read = [stats for stats in report.positions if stats.position_id in by_position]
    if not read:
        return [*lines, "No team read a counted position in this range.", ""]
    for side in _BY_POSITION_SIDES:
        for kind, of_kind in groupby(
            (stats for stats in read if stats.side is side), key=lambda one: one.kind
        ):
            lines += [f"### {_BY_POSITION_SIDE_PREFIXES[side]}{_KIND_HEADINGS[kind]}", ""]
            for stats in of_kind:
                rows = sorted(
                    by_position[stats.position_id],
                    key=lambda row: (
                        -row.rounds,
                        row.school.casefold(),
                        row.school,
                        row.team_code.casefold(),
                        row.team_code,
                        row.side.value,
                    ),
                )
                lines += [
                    f"#### `{stats.position_id}`",
                    "",
                    *_argues_lines(report.position_descriptions.get(stats.position_id)),
                    *_summary_lines(summaries.get(stats.position_id)),
                    "| School | Team code | Side | Rounds | Team page |",
                    "|---|---|---|---|---|",
                ]
                lines += [
                    f"| {_cell(row.school)} | {_cell(row.team_code)} | {row.side.value} | {row.rounds:,} | "
                    f"{_team_page_cell(view.team_page(row))} |"
                    for row in rows
                ]
                lines.append("")
    return lines


def _team_page_cell(url: str | None) -> str:
    return "none" if url is None else f"[openCaselist]({url})"


def _unclassified_section(report: LandscapeReport) -> list[str]:
    summary = report.unclassified
    threshold = f"{report.header.review_threshold:g}"
    lines = [
        _ReportLines.UNCLASSIFIED_HEADING,
        "",
        _ReportLines.UNCLASSIFIED_LEAD,
        "",
        f"* **Cards:** {_of(summary.unclassified_cards, summary.cards)}: "
        f"{summary.unplaced_cards:,} waiting in the review queue, {summary.below_threshold_cards:,} placed "
        f"below the review threshold ({threshold}).",
        f"* **Aff rounds with no identified aff:** "
        f"{_of(summary.aff_rounds_unidentified, summary.aff_rounds)}.",
        f"* **Neg rounds with no placed negative position:** "
        f"{_of(summary.neg_rounds_unplaced, summary.neg_rounds)}.",
    ]
    if summary.other_side_position_rounds:
        lines.append(
            f"* Counted as answers, not reads: {_count(summary.other_side_position_rounds, 'round')} that "
            "placed a card under a position of the other side, counted once per position."
        )
    if summary.decided_no_position_cards:
        lines.append(
            f"* Not counted and not queued: {_count(summary.decided_no_position_cards, 'card')} under "
            "headings the coach ruled name no position."
        )
    lines += [
        "",
        _ReportLines.METHODS_LEAD,
        "",
        _ReportLines.METHOD_TABLE_HEADER,
        "|---|---|",
    ]
    lines += [
        f"| {_METHOD_LABELS.get(one.method, one.method)} (`{one.method}`) | {one.rounds:,} |"
        for one in report.aff_identification
    ]
    lines.append(f"| Not identified | {summary.aff_rounds_unidentified:,} |")
    kritikal = report.kritikal_affs
    if kritikal is not None:
        lines += [
            "| Of those, the kritikal affirmative not carried in: the round's own file reads an advantage | "
            f"{kritikal.refused_by_advantage:,} |",
            f"| Identified another way, with a K-aff marker in a file of the round (a control: "
            f"{_count(kritikal.control_files, 'file')}) | {kritikal.control_rounds:,} |",
        ]
    transition = report.transition_plans
    if transition is not None:
        by_method = ", ".join(
            f"`{method}` {count:,}" for method, count in transition.control_by_method.items()
        )
        lines += [
            "| The kritikal affirmative not carried in: the round's own file holds a plan text under `Thus` "
            f"naming a policy aff | {transition.refused_kritikal_carry:,} |",
            "| Identified another way, with a plan text under `Thus` in a file of the round naming another "
            f"aff (a control{': ' + by_method if by_method else ''}) | {transition.control_rounds:,} |",
        ]
    lines += ["", _ReportLines.TITLES_NOT_READ, ""]
    return lines


def _cell(text: str) -> str:
    return _MARKDOWN_SPECIAL.sub(r"\\\1", _WHITESPACE.sub(" ", text).strip())


def _one_line(text: str) -> str:
    return _WHITESPACE.sub(" ", text).strip()


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}" if number == 1 else f"{number:,} {noun}s"


def _of(part: int, whole: int, noun: str = "") -> str:
    """`31 of 42 cards (73.8%)`, or without a noun `10 of 42 (23.8%)`."""
    counted = f"{whole:,} {noun}" if noun else f"{whole:,}"
    return f"{part:,} of {counted} ({_percent(part, whole)})"


def _percent(part: int, whole: int) -> str:
    if whole == 0:
        return "n/a"
    return f"{(Decimal(100 * part) / Decimal(whole)).quantize(_TENTH, rounding=ROUND_HALF_UP)}%"


def _points(delta: Fraction) -> Decimal:
    """A delta in points to one place, rounded half up; never `-0.0`."""
    rounded = (Decimal(delta.numerator) / Decimal(delta.denominator)).quantize(_TENTH, rounding=ROUND_HALF_UP)
    return rounded if rounded else Decimal("0.0")


def _points_csv(delta: Fraction | None) -> str:
    return "" if delta is None else str(_points(delta))


def _signed_points(delta: Fraction | None) -> str:
    if delta is None:
        return "n/a"
    rounded = _points(delta)
    return f"+{rounded}" if rounded > 0 else str(rounded)


def _points_text(points: Decimal) -> str:
    """A threshold as written: `5`, or `2.5`."""
    return f"{points.normalize():f}"


def _fraction(part: int, whole: int) -> str:
    if whole == 0:
        return ""
    return str((Decimal(part) / Decimal(whole)).quantize(_THOUSANDTH, rounding=ROUND_HALF_UP))
