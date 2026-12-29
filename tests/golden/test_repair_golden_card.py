"""`import_golden_card.py repair`: a coach's approved repair, applied to a case's own card.

Everything is invented and built under `tmp_path` (`tests/golden/snapshot_world.py`). The repair
names stretches; the words written are always the source page's or the card's own. Every expected
value is written by hand from the invented page (working agreement 6).
"""

from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snaps  # noqa: E402
import import_golden_card as golden  # noqa: E402
import label_golden_card as label  # noqa: E402
from tests.golden.snapshot_world import (  # noqa: E402
    PAGE,
    SEGMENTS,
    SENTINEL,
    WARRANT,
    World,
    build_world,
    card,
    coach_approves_gaps,
    envelope,
    tree,
)
from tests.golden.synthetic_team_files import FILLER  # noqa: E402

from debate_core.domain.style_profile import RunEmphasis  # noqa: E402
from debate_core.integrations.docx_parser import DebateDocxParser  # noqa: E402

LINK = "https://www.brookings.edu/articles/accessible-grid"
NEW_LINK = "https://www.reuters.com/world/new-grid"
NEW_CITE = f'Adeyemi 25 [Bola Adeyemi (reporter); "A grid report"; Reuters; {NEW_LINK}; accessed 3-4-2026]'

FIRST = PAGE.index(WARRANT)
SECOND = PAGE.rindex(WARRANT)
#: The page's second card paragraph, whole.
SECOND_PARAGRAPH = [PAGE.index("A second paragraph"), PAGE.index("\n\nA closing line")]


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> World:
    """One invented LD case, recorded and labelled: two paragraphs, each with an underlined warrant."""
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    links = {"accessible": LINK}
    built = build_world(tmp_path, (("2025-2026", "LD", [card("accessible", LINK)]),), links)
    snapshot = built.store_page(LINK)
    built.report("accessible", envelope(LINK, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    assert built.record("--execute") == 0
    assert _label(built) == 0
    assert _expected(built)["segments"] == SEGMENTS
    capsys.readouterr()
    return built


def _label(world: World) -> int:
    return label.main(
        ["--snapshots", str(world.snapshots), "--fixtures", str(world.fixtures)], approve=coach_approves_gaps
    )


def _expected(world: World, case_id: str = "ld-001") -> dict[str, Any]:
    return json.loads((world.fixtures / case_id / golden.EXPECTED_NAME).read_text(encoding="utf-8"))


def _case(world: World, case_id: str = "ld-001") -> dict[str, Any]:
    return json.loads((world.fixtures / case_id / golden.CASE_NAME).read_text(encoding="utf-8"))


def _repair(world: World, *repairs: dict[str, Any], execute: bool = True) -> int:
    path = world.root / "approved.json"
    path.write_text(
        json.dumps({"format": "golden-card-repair/1", "repairs": list(repairs)}), encoding="utf-8"
    )
    return golden.main(
        [
            "repair",
            "--approved",
            str(path),
            "--snapshots",
            str(world.snapshots),
            "--store",
            str(world.store),
            "--fixtures",
            str(world.fixtures),
            *(["--execute"] if execute else []),
        ],
        approve=coach_approves_gaps,
    )


def _ranges(world: World, style: str, case_id: str = "ld-001") -> list[list[int]]:
    return [[s["start"], s["end"]] for s in _expected(world, case_id)["spans"] if s["style"] == style]


def _stretch(text: str) -> list[int]:
    assert PAGE.count(text) == 1
    return [PAGE.index(text), PAGE.index(text) + len(text)]


# ------------------------------------------------------------------------------------------------
# Underlining
# ------------------------------------------------------------------------------------------------


def test_an_underline_is_added_and_another_removed_and_nothing_else_moves(world: World) -> None:
    before = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    only = ["Plain words", "after the cut.", "A second paragraph"]
    assert _repair(world, {"case_id": "ld-001", "underline": {"only": only}}) == 0
    change = {"add": ["and more"], "remove": [{"from": "after", "through": "cut."}]}
    assert _repair(world, {"case_id": "ld-001", "underline": change}) == 0
    assert _label(world) == 0
    after = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    assert before is not None and after is not None
    assert (after.evidence_text, after.tag) == (before.evidence_text, before.tag)
    assert _expected(world)["segments"] == SEGMENTS
    assert _ranges(world, "underline") == [
        _stretch("Plain words"),
        _stretch("and more"),
        _stretch("A second paragraph"),
    ]


def test_removing_a_word_takes_only_its_underlined_occurrence(world: World) -> None:
    """`A second paragraph` holds no underline and the filler's words stand twice: the underlined
    one is the one meant."""
    assert _repair(world, {"case_id": "ld-001", "underline": {"add": ["Plain words the regional"]}}) == 0
    assert _repair(world, {"case_id": "ld-001", "underline": {"remove": ["regional"]}}) == 0
    assert _label(world) == 0
    assert _ranges(world, "underline")[0] == _stretch("Plain words the")


def test_an_underlined_word_run_into_the_one_before_it_can_be_removed(world: World, tmp_path: Path) -> None:
    """A link's words sometimes lose the space before them. The underline's own edge is an edge."""
    path = world.fixtures / "ld-001" / golden.EXCERPT_NAME
    with zipfile.ZipFile(path) as archive:
        parts = [(name, archive.read(name)) for name in archive.namelist()]
    fused = [(name, data.replace(b"forecast </w:t>", b"forecast</w:t>")) for name, data in parts]
    assert fused != parts
    path.write_bytes(golden.write_package(fused))
    removal = {"from": "the warrant the card", "through": "is read for"}
    assert _repair(world, {"case_id": "ld-001", "underline": {"remove": [removal]}}) == 1  # two of them
    only_first = {"case_id": "ld-001", "selection": {"from": "Plain words", "through": "and more"}}
    assert _repair(world, only_first) == 0
    assert _repair(world, {"case_id": "ld-001", "underline": {"remove": [WARRANT]}}) == 0
    assert _label(world) == 0
    assert _ranges(world, "underline") == []


@pytest.mark.parametrize(
    ("text", "stretch", "found"),
    [
        ("killed for fun4. Then", "for fun", [(7, 14)]),
        ("killed for funds", "for fun", []),
        ("in 1992 or 92", "92", [(11, 13)]),
        ("a “quoted” word", '"quoted" word', [(2, 15)]),
    ],
)
def test_a_stretch_is_whole_words_and_a_footnote_number_ends_one(
    text: str, stretch: str, found: list[tuple[int, int]]
) -> None:
    assert golden._occurrences(text, stretch) == found


def test_only_replaces_the_whole_underlining_and_leaves_the_highlighting_runs(world: World) -> None:
    before = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    assert _repair(world, {"case_id": "ld-001", "underline": {"only": ["A second paragraph"]}}) == 0
    after = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    assert before is not None and after is not None

    def highlights(card: Any) -> list[tuple[int, int, str | None]]:
        return [
            (s.start_offset, s.end_offset, s.highlight_color)
            for s in card.formatting_spans
            if s.emphasis is RunEmphasis.HIGHLIGHT
        ]

    assert highlights(after) == highlights(before) and len(highlights(before)) == 2
    assert _label(world) == 0
    assert _ranges(world, "underline") == [_stretch("A second paragraph")]


# ------------------------------------------------------------------------------------------------
# The tag, and the words the card holds
# ------------------------------------------------------------------------------------------------


def test_a_new_tag_is_the_cards_tag_and_the_cases_research_need(world: World) -> None:
    tag = "Demand outruns supply---the margin can't hold"
    assert _repair(world, {"case_id": "ld-001", "tag": tag}) == 0
    assert _label(world) == 0
    assert (_expected(world)["tag"], _expected(world)["research_need"], _case(world)["research_need"]) == (
        tag,
        tag,
        tag,
    )
    assert f"| {tag} |" in (world.fixtures / golden.INDEX_NAME).read_text(encoding="utf-8")


def test_a_selection_cuts_the_card_down_and_keeps_its_underlining(world: World) -> None:
    repair = {
        "case_id": "ld-001",
        "selection": {"from": "A second paragraph", "through": "the card is read for.", "words": 30},
    }
    assert len(PAGE[slice(*SECOND_PARAGRAPH)].split()) == 30
    assert _repair(world, repair) == 0
    assert _label(world) == 0
    assert _expected(world)["segments"] == [SECOND_PARAGRAPH]
    assert _ranges(world, "underline") == [[SECOND, SECOND + len(WARRANT)]]
    assert (_case(world)["length_band"], _case(world)["omission_cut"]) == ("short", False)


def test_the_card_can_start_at_its_paragraphs_first_word(world: World) -> None:
    short = {
        "case_id": "ld-001",
        "selection": {"from": "found the reserve", "through": "and more", "words": 20},
    }
    assert _repair(world, short) == 0
    assert _label(world) == 0
    assert _repair(world, {"case_id": "ld-001", "start_at_paragraph": True}) == 0
    assert _label(world) == 0
    assert _expected(world)["segments"] == [SEGMENTS[0]]
    assert _ranges(world, "underline") == [[FIRST, FIRST + len(WARRANT)]]


def test_words_from_further_on_are_appended_after_an_omission_mark_not_underlined(world: World) -> None:
    short = {"case_id": "ld-001", "selection": {"from": "Plain words", "through": "and more", "words": 31}}
    assert _repair(world, short) == 0
    assert _label(world) == 0
    append = {"from": "A second paragraph the regional", "through": "over a decade"}
    assert _repair(world, {"case_id": "ld-001", "append": append}) == 0
    assert _label(world) == 0
    appended = f"A second paragraph {FILLER.partition(' and found')[0]}"
    assert _expected(world)["segments"] == [SEGMENTS[0], _stretch(appended)]
    assert _ranges(world, "underline") == [[FIRST, FIRST + len(WARRANT)]]
    assert _case(world)["omission_cut"] is True


def test_the_card_runs_on_unbroken_through_the_words_that_follow_it(world: World) -> None:
    """Into the next paragraph too, which holds no underline: the parser must still read it as the card's."""
    short = {"case_id": "ld-001", "selection": {"from": "Plain words", "through": "and more", "words": 31}}
    assert _repair(world, short) == 0
    assert _label(world) == 0
    extend = {"from": "words the cutter skipped", "through": "is read for.", "words": 37}
    assert _repair(world, {"case_id": "ld-001", "extend": extend}) == 0
    assert _label(world) == 0
    assert _expected(world)["segments"] == [[PAGE.index("Plain words"), SECOND_PARAGRAPH[1]]]
    assert _ranges(world, "underline") == [[FIRST, FIRST + len(WARRANT)]]
    card_now = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    assert card_now is not None and golden.OMISSION_MARK not in card_now.evidence_text
    assert _case(world)["omission_cut"] is False
    assert world.check() == 0


@pytest.mark.parametrize(
    ("extend", "reason"),
    [
        ({"from": "the cutter skipped", "through": "is read for."}, "REPAIR_NOT_ADJACENT"),
        ({"from": "A second paragraph", "through": "is read for."}, "REPAIR_NOT_ADJACENT"),
        ({"from": f"A {SENTINEL}", "through": "over a decade"}, "REPAIR_NOT_FOUND"),
        ({"from": "words the cutter", "through": "is read for.", "words": 36}, "REPAIR_WORD_COUNT"),
    ],
)
def test_a_card_is_not_extended_with_words_that_are_not_next_to_it(
    world: World, capsys: pytest.CaptureFixture[str], extend: dict[str, Any], reason: str
) -> None:
    short = {"case_id": "ld-001", "selection": {"from": "Plain words", "through": "and more"}}
    assert _repair(world, short) == 0
    assert _label(world) == 0
    before = tree(world.fixtures)
    capsys.readouterr()
    assert _repair(world, {"case_id": "ld-001", "extend": extend}) == 1
    assert getattr(golden, reason) in capsys.readouterr().out
    assert tree(world.fixtures) == before


# ------------------------------------------------------------------------------------------------
# Lines of the website that were pasted into the card
# ------------------------------------------------------------------------------------------------

SIGN_UP = "Sign up for the grid newsletter now!"
RELATED = "Why ports close Ada Okonkwo Read more"
CLOSING = "Share this story"
PASTED_BODY = (
    f"Plain words {FILLER} {{warrant}} and more {SIGN_UP} words the cutter skipped after the cut.",
    f"A second {RELATED} paragraph {FILLER} {{warrant}}. {CLOSING}",
)


@pytest.fixture
def pasted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> World:
    """One case, recorded and not labelled: its card is the page's words with three lines of the website."""
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    links = {"accessible": LINK}
    layout = (("2025-2026", "LD", [card("accessible", LINK, PASTED_BODY)]),)
    built = build_world(tmp_path, layout, links)
    snapshot = built.store_page(LINK)
    built.report("accessible", envelope(LINK, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    assert built.record("--execute") == 0
    assert _label(built) != 0
    capsys.readouterr()
    return built


def _without_the_closing_line(world: World) -> None:
    through = {"from": "Plain words", "through": f"{WARRANT}."}
    path = world.fixtures / "ld-001" / golden.EXCERPT_NAME
    with zipfile.ZipFile(path) as archive:
        parts = [(name, archive.read(name)) for name in archive.namelist()]
    path.write_bytes(
        golden.write_package([(name, data.replace(f" {CLOSING}".encode(), b"")) for name, data in parts])
    )
    now = golden.team_card(world.fixtures / "ld-001", DebateDocxParser())
    assert now is not None and now.evidence_text.endswith(through["through"])


def test_the_named_website_lines_come_out_and_the_marks_on_what_stays_do_not_move(pasted: World) -> None:
    _without_the_closing_line(pasted)
    before = golden.team_card(pasted.fixtures / "ld-001", DebateDocxParser())
    assert _repair(pasted, {"case_id": "ld-001", "website_lines": [SIGN_UP, RELATED]}) == 0
    after = golden.team_card(pasted.fixtures / "ld-001", DebateDocxParser())
    assert before is not None and after is not None

    def marked(one: Any) -> list[tuple[str, RunEmphasis, str | None]]:
        return [
            (one.evidence_text[s.start_offset : s.end_offset], s.emphasis, s.highlight_color)
            for s in one.formatting_spans
        ]

    assert marked(after) == marked(before) and len(marked(before)) == 4
    assert "  " not in after.evidence_text
    assert _label(pasted) == 0
    assert _expected(pasted)["segments"] == [[PAGE.index("Plain words"), SECOND_PARAGRAPH[1]]]
    warrants = [[FIRST, FIRST + len(WARRANT)], [SECOND, SECOND + len(WARRANT)]]
    assert _ranges(pasted, "underline") == _ranges(pasted, "highlight") == warrants
    assert pasted.check() == 0


@pytest.mark.parametrize(
    ("lines", "reason"),
    [
        pytest.param([SIGN_UP, "Register today"], "REPAIR_NOT_FOUND", id="a-line-the-card-does-not-hold"),
        pytest.param([SIGN_UP, RELATED, "decade"], "REPAIR_FOUND_TWICE", id="a-line-that-stands-twice"),
        pytest.param(
            [SIGN_UP, RELATED, "words the cutter skipped"],
            "REPAIR_LINE_ON_THE_PAGE",
            id="article-words",
        ),
        pytest.param([SIGN_UP], "REPAIR_NOT_ONE_PASSAGE", id="a-website-line-left-in"),
        pytest.param(
            [f"{SIGN_UP} words the cutter", RELATED],
            "REPAIR_NOT_ONE_PASSAGE",
            id="a-website-line-with-the-article-s-words",
        ),
        pytest.param([{"from": "Sign up", "through": "now!"}, RELATED], "REPAIR_MALFORMED", id="not-exact"),
        pytest.param([], "REPAIR_MALFORMED", id="no-line"),
    ],
)
def test_a_website_line_is_not_removed(
    pasted: World, capsys: pytest.CaptureFixture[str], lines: list[Any], reason: str
) -> None:
    _without_the_closing_line(pasted)
    before = tree(pasted.fixtures)
    assert _repair(pasted, {"case_id": "ld-001", "website_lines": lines}) == 1
    assert getattr(golden, reason) in capsys.readouterr().out
    assert tree(pasted.fixtures) == before


def test_a_line_at_the_cards_end_is_not_removed(pasted: World, capsys: pytest.CaptureFixture[str]) -> None:
    """The article's last words could go with it, and what is left would still be one passage of the page."""
    lines = [SIGN_UP, RELATED, f"the card is read for. {CLOSING}"]
    assert _repair(pasted, {"case_id": "ld-001", "website_lines": lines}) == 1
    assert golden.REPAIR_LINE_AT_THE_EDGE in capsys.readouterr().out


def test_removing_website_lines_is_a_repair_of_its_own(
    pasted: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _without_the_closing_line(pasted)
    both = {"website_lines": [SIGN_UP, RELATED], "underline": {"only": ["Plain words"]}}
    assert _repair(pasted, {"case_id": "ld-001"} | both) == 1
    assert golden.REPAIR_MALFORMED in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------
# A new case
# ------------------------------------------------------------------------------------------------


def _new_case(world: World, **changes: Any) -> dict[str, Any]:
    snapshot = world.store_page(NEW_LINK, page_bytes=b"<p>another page</p>")
    new = {
        "event": "LD",
        "season": "2026-27",
        "selection_origin": "tool-cut",
        "short_cite": "Adeyemi 25",
        "full_cite": NEW_CITE,
        "template": "ld-001",
        "snapshot_id": snapshot.snapshot_id,
        "coach_confirmed": True,
    }
    return {
        "new": new | changes,
        "tag": "A new tag",
        "selection": {"from": "Plain words", "through": "is read for.", "words": 68},
        "underline": {"only": ["words the cutter skipped"]},
    }


def test_a_card_whose_labels_are_stale_is_not_extended(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    short = {"case_id": "ld-001", "selection": {"from": "Plain words", "through": "and more"}}
    assert _repair(world, short) == 0
    further = {"from": "A second paragraph", "through": "is read for."}
    for key in ("append", "extend"):
        assert _repair(world, {"case_id": "ld-001", key: further}) == 1
        assert golden.REPAIR_NOT_LABELLED in capsys.readouterr().out


def test_a_new_case_is_the_source_text_with_the_coachs_underlining(world: World) -> None:
    assert _repair(world, _new_case(world)) == 0
    assert _label(world) == 0
    whole = [PAGE.index("Plain words"), SECOND_PARAGRAPH[1]]
    assert len(PAGE[slice(*whole)].split()) == 68
    expected, case = _expected(world, "ld-002"), _case(world, "ld-002")
    assert expected["segments"] == [whole]
    assert _ranges(world, "underline", "ld-002") == [_stretch("words the cutter skipped")]
    assert _ranges(world, "highlight", "ld-002") == []
    assert expected["cite"] == {"short_cite": "Adeyemi 25", "full_cite": NEW_CITE}
    assert (case["selection_origin"], case["season"], case["source_type"], case["candidate_id"]) == (
        "tool-cut",
        "2026-27",
        "news",
        None,
    )
    assert case["length_band"] == "short"
    assert snaps.case_structure_problems(case, "ld-002") == []
    assert world.check() == 0


def test_a_new_case_keeps_a_paragraph_per_underlined_one_and_condenses_the_rest(world: World) -> None:
    """The parser reads a paragraph with no underlining as no part of a card."""
    whole = {"from": f"A {SENTINEL}", "through": "A closing line the card leaves out."}
    repair = _new_case(world) | {"selection": whole, "underline": {"only": ["and more words", "A second"]}}
    assert _repair(world, repair) == 0
    assert _label(world) == 0
    assert _expected(world, "ld-002")["segments"] == [[0, len(PAGE)]]
    # Four source paragraphs, the middle two underlined: the first and last join a neighbour.
    assert _case(world, "ld-002")["length_band"] == "multi-paragraph"


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"coach_confirmed": False}, golden.REPAIR_NOT_CONFIRMED),
        ({"full_cite": NEW_CITE.replace("3-4-2026]", "3-4-2026 // CC QZX]")}, golden.REPAIR_CUTTER_MARK),
        ({"full_cite": NEW_CITE + " // CC QZX"}, golden.REPAIR_CUTTER_MARK),
        ({"selection_origin": "a guess"}, golden.REPAIR_MALFORMED),
    ],
)
def test_a_new_case_is_refused(
    world: World, capsys: pytest.CaptureFixture[str], changes: dict[str, Any], reason: str
) -> None:
    before = tree(world.fixtures)
    assert _repair(world, _new_case(world, **changes)) == 1
    assert reason in capsys.readouterr().out
    assert tree(world.fixtures) == before


def test_a_retired_number_is_not_given_again(world: World) -> None:
    golden.write_index(world.fixtures, retired=["ld-004"])
    assert _repair(world, _new_case(world)) == 0
    assert (world.fixtures / "ld-005").is_dir()


# ------------------------------------------------------------------------------------------------
# Refusals: nothing is guessed, and nothing is written
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("repair", "reason"),
    [
        ({"underline": {"add": ["measured demands over a decade"]}}, golden.REPAIR_NOT_FOUND),
        ({"underline": {"add": ["measured demand over a decade"]}}, golden.REPAIR_FOUND_TWICE),
        ({"underline": {"add": ["lain words"]}}, golden.REPAIR_NOT_FOUND),
        ({"underline": {"remove": ["Plain words"]}}, golden.REPAIR_NOT_FOUND),
        ({"underline": {"remove": [WARRANT]}}, golden.REPAIR_FOUND_TWICE),
        (
            {"selection": {"from": "A second paragraph", "through": "is read for.", "words": 29}},
            golden.REPAIR_WORD_COUNT,
        ),
        ({"selection": {"from": f"A {SENTINEL}", "through": "more"}}, golden.REPAIR_NOT_IN_CARD),
        ({"append": {"from": "Plain words", "through": "over a decade"}}, golden.REPAIR_NOT_FOUND),
        ({"start_at_paragraph": True}, golden.REPAIR_ALREADY_WHOLE),
        (
            {"start_at_paragraph": True, "selection": {"from": "Plain words", "through": "more"}},
            golden.REPAIR_MALFORMED,
        ),
        (
            {"append": {"from": "A closing", "through": "out."}, "extend": {"from": "A", "through": "out."}},
            golden.REPAIR_MALFORMED,
        ),
        ({"underlines": {}}, golden.REPAIR_MALFORMED),
        ({"case_id": "ld-009", "tag": "x"}, golden.REPAIR_UNKNOWN_CASE),
    ],
)
def test_a_repair_that_does_not_match_is_refused_and_the_whole_file_with_it(
    world: World, capsys: pytest.CaptureFixture[str], repair: dict[str, Any], reason: str
) -> None:
    before = tree(world.fixtures)
    good = {"case_id": "ld-001", "tag": "A tag that would have gone in"}
    assert _repair(world, good, {"case_id": "ld-001"} | repair) == 1
    out = capsys.readouterr().out
    assert reason in out
    assert "decade" not in out and SENTINEL not in out and "gone in" not in out
    assert tree(world.fixtures) == before


def test_a_dry_run_writes_nothing_and_says_so(world: World, capsys: pytest.CaptureFixture[str]) -> None:
    before = tree(world.fixtures)
    assert _repair(world, {"case_id": "ld-001", "tag": "Another tag"}, execute=False) == 0
    out = capsys.readouterr().out
    assert "dry run" in out and "ld-001" in out and "Another tag" not in out
    assert tree(world.fixtures) == before


def test_the_approved_text_is_never_read_from_inside_the_repository(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    assert golden.main(["repair", "--approved", str(REPO_ROOT / "approved.json")]) == 2
    assert "outside the repository" in capsys.readouterr().err
