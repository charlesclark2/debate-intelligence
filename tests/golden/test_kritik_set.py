"""The kritik set's two allowances: small breaks in a card, and one source the coach copied by hand.

`v1-e09-t24`, the PM's rulings of 2026-12-24. **A break** (Q2 A, Q3 A) is a place where the card and its
article differ, such as a footnote marker the page prints and the card does not. A card that exact
matching refuses is labelled through its breaks, as one passage, when each is at most 12 compared
characters a side and holds no letters but the word "Footnote". `expected.json` lists every one, and
`check --snapshots` accepts those and no others. **The hand copy** (Q1 A) is the Lancaster manuscript,
which robots.txt disallows: only this set takes it, and the main golden set still refuses it.

Everything is invented and built on `tests/golden/snapshot_world.py`. Each page and card below is written
by hand, and so is each break's length.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snaps  # noqa: E402
import import_golden_card as golden  # noqa: E402
import label_golden_card as label  # noqa: E402
from tests.evals.card_spans.card_types import read_card_types  # noqa: E402
from tests.evals.card_spans.corpus import read_corpus  # noqa: E402
from tests.evals.card_spans.golden_set import golden_set_digest  # noqa: E402
from tests.evals.card_spans.split import SplitCase, assign_split, read_split  # noqa: E402
from tests.golden.snapshot_world import (  # noqa: E402
    FILLER,
    SENTINEL,
    WARRANT,
    World,
    build_world,
    card,
    envelope,
)

from debate_core.domain import AccessStatus, ProvenanceMode  # noqa: E402

LINKS = {
    "marked": "https://www.brookings.edu/articles/marked-grid",
    "longest": "https://www.rand.org/pubs/longest-grid.html",
    "too-long": "https://www.cfr.org/article/too-long-grid",
    "worded": "https://www.csis.org/analysis/worded-grid",
}
#: One publisher's own symbols for a footnote number, as a card copied from its page holds them.
SYMBOLS = "\uf649\uf643"
START, END = f"{SENTINEL} preamble the card leaves out.\n\n", "\n\nA closing line the card leaves out."

#: Each card's body and the page's own words for it.
CARDS = {
    # Symbols where the page has "Footnote 12" (2 against 10); a marker before a word that starts with the
    # marker's own first letters (0 against 10); and a hyphen only the page has (0 against 1).
    "marked": (
        f"Plain words {FILLER}{SYMBOLS} {{warrant}} and more belief for the winter season of the "
        "over-all plan.",
        f"Plain words {FILLER}Footnote 12 {WARRANT} and more beliefFootnote 13 for the winter season of the "
        "over--all plan.",
    ),
    # Exactly 12 characters: "Footnote" and four digits.
    "longest": (
        f"Plain words {FILLER} {{warrant}} to end.",
        f"Plain words {FILLER}Footnote 1234 {WARRANT} to end.",
    ),
    # 13 characters.
    "too-long": (
        f"Plain words {FILLER} {{warrant}} to end.",
        f"Plain words {FILLER}Footnote 12345 {WARRANT} to end.",
    ),
    # Three characters, and the card says the opposite of its article.
    "worded": (
        f"Plain words {FILLER} {{warrant}} so the grid will fail this winter.",
        f"Plain words {FILLER} {WARRANT} so the grid will not fail this winter.",
    ),
}


def _page(name: str) -> str:
    return START + CARDS[name][1] + END


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> World:
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    cards = [card(name, LINKS[name], (body,)) for name, (body, _) in CARDS.items()]
    built = build_world(tmp_path, [("2026-2027", "LD", cards)], LINKS, "golden_cards_kritik")
    for name, link in LINKS.items():
        snapshot = built.store_page(link, _page(name).encode(), _page(name))
        built.report(name, envelope(link, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    assert built.record("--execute") == 0
    capsys.readouterr()
    return built


def _label(world: World) -> int:
    return label.main(["--snapshots", str(world.snapshots), "--fixtures", str(world.fixtures)])


def _expected_path(world: World, name: str) -> Path:
    return world.fixtures / world.case_for(name) / golden.EXPECTED_NAME


def _expected(world: World, name: str) -> dict[str, Any]:
    path = _expected_path(world, name)
    assert path.is_file(), f"{name} is not labelled"
    return json.loads(path.read_text(encoding="utf-8"))


def _at(name: str, words: str) -> list[int]:
    start = _page(name).index(words)
    return [start, start + len(words)]


def _break(bounds: list[int], card_characters: int) -> dict[str, int]:
    return {"start": bounds[0], "end": bounds[1], "card_characters": card_characters}


def test_a_card_with_small_breaks_is_one_passage_and_every_break_is_listed(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _label(world)

    out = capsys.readouterr().out
    expected = _expected(world, "marked")
    hyphen = _page("marked").index("--") + 1
    assert expected["segments"] == [_at("marked", CARDS["marked"][1])]
    assert expected["spans"] == [
        {"start": start, "end": end, "style": style, "purpose": None}
        for start, end in [_at("marked", WARRANT)]
        for style in ("highlight", "underline")
    ]
    assert expected["breaks"] == [
        _break(_at("marked", "Footnote 12"), 2),
        _break(_at("marked", "Footnote 13"), 0),
        _break([hyphen, hyphen + 1], 0),
    ]
    assert snaps.expected_structure_problems(expected, world.case_for("marked"), kritik=True) == []
    lines = out.splitlines()
    first = next(
        n for n, line in enumerate(lines) if line.startswith(f"{world.case_for('marked')}: 1 segments")
    )
    lengths = [line.partition(": ")[2].split(" at ")[0] for line in lines[first + 1 : first + 4]]
    assert lengths == [
        "2 characters of the card, 10 of the article",
        "0 characters of the card, 10 of the article",
        "0 characters of the card, 1 of the article",
    ]
    assert SENTINEL not in out and "belief" not in out


def test_twelve_characters_is_accepted_and_thirteen_is_refused_with_its_length(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _label(world)

    assert _expected(world, "longest")["breaks"] == [_break(_at("longest", "Footnote 1234"), 0)]
    assert not _expected_path(world, "too-long").exists()
    refused = [line for line in capsys.readouterr().out.splitlines() if world.case_for("too-long") in line]
    assert len(refused) == 1 and "0 characters of the card, 13 of the article" in refused[0]


def test_a_break_that_holds_a_word_is_refused_however_short(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    """Length alone would accept a card that dropped the article's "not"."""
    _label(world)

    assert not _expected_path(world, "worded").exists()
    refused = [line for line in capsys.readouterr().out.splitlines() if world.case_for("worded") in line]
    assert len(refused) == 1 and "0 characters of the card, 3 of the article" in refused[0]
    assert "holds letters" in refused[0]


def test_the_operators_check_accepts_the_listed_breaks_and_no_others(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    _label(world)
    case_id = world.case_for("marked")
    capsys.readouterr()
    world.check()
    assert f"snapshot: {case_id}:" not in capsys.readouterr().out

    path, expected = _expected_path(world, "marked"), _expected(world, "marked")
    for changed in (expected["breaks"][1:], [], None):
        document = {**expected, "breaks": changed}
        if changed is None:
            del document["breaks"]
        path.write_text(json.dumps(document), encoding="utf-8")
        world.check()
        assert f"snapshot: {case_id}: {golden.NOT_REPRODUCED}" in capsys.readouterr().out


def test_the_main_set_takes_no_listed_break(world: World) -> None:
    """The ruling is for the kritik set only: the same case in another folder fails both checks."""
    _label(world)
    case_id = world.case_for("marked")
    main = world.fixtures.with_name("golden_cards")
    shutil.copytree(world.fixtures / case_id, main / case_id)

    assert golden.check_snapshots(world.fixtures, world.snapshots).evidence_reproduced == 2
    assert golden.check_snapshots(main, world.snapshots).problems == [(case_id, golden.NOT_REPRODUCED)]
    assert "breaks are the kritik set's only" in snaps.expected_structure_problems(
        _expected(world, "marked"), case_id
    )


def test_the_labeller_tries_breaks_in_the_kritik_set_only(
    world: World, capsys: pytest.CaptureFixture[str]
) -> None:
    """In another folder the same card is refused as exact matching refuses it, and nothing is written."""
    case_id = world.case_for("marked")
    main = world.fixtures.with_name("golden_cards")
    shutil.copytree(world.fixtures / case_id, main / case_id)

    status = label.main(["--snapshots", str(world.snapshots), "--fixtures", str(main)])

    lines = capsys.readouterr().out.splitlines()
    assert not (main / case_id / golden.EXPECTED_NAME).exists()
    assert status == 1
    assert re.fullmatch(
        rf"{case_id}: NOT LABELLED: a stretch of the card is not in the snapshot "
        r"\(stretch 1 of 1, \d+ of \d+ characters found\)",
        lines[0],
    )
    assert lines[1:] == ["labelled 0, not labelled 1"]


# ------------------------------------------------------------------------------------------------
# The source the coach copied by hand (Q1 A)
# ------------------------------------------------------------------------------------------------

RECORD_PAGE = "https://eprints.lancs.ac.uk/id/eprint/143765/"
MANUSCRIPT = "https://eprints.lancs.ac.uk/id/eprint/143765/1/Algorithmic_Warfare_preprint.pdf"
OTHER = "https://www.brookings.edu/articles/other-grid"


def _hand_copied(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, folder: str) -> World:
    """Two invented cards, each with a hand-copied report: one citing Lancaster's page, one another's."""
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    links = {"manuscript": RECORD_PAGE, "other": OTHER}
    cards = [card(name, link) for name, link in links.items()]
    built = build_world(tmp_path, [("2026-2027", "LD", cards)], links, folder)
    for name, url in (("manuscript", MANUSCRIPT), ("other", OTHER)):
        stored = built.store_page(url, provenance=ProvenanceMode.USER_SUPPLIED, status=AccessStatus.UNKNOWN)
        report = envelope(url, "UNKNOWN", snapshot_id=stored.snapshot_id, provenance="USER_SUPPLIED")
        built.report(name, {"status": "ok", "data": report["error"]["details"]})
    return built


def test_the_kritik_set_records_the_hand_copied_manuscript_and_no_other_hand_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = _hand_copied(tmp_path, monkeypatch, "golden_cards_kritik")
    case_id, other = world.case_for("manuscript"), world.case_for("other")

    world.record("--execute")

    case = json.loads((world.fixtures / case_id / golden.CASE_NAME).read_text(encoding="utf-8"))
    assert case["source_link"] == MANUSCRIPT
    assert case["snapshot"]["url"] == MANUSCRIPT
    assert (case["snapshot"]["provenance_mode"], case["snapshot"]["access_status"]) == (
        "USER_SUPPLIED",
        "UNKNOWN",
    )
    assert snaps.case_structure_problems(case, case_id, kritik=True) == []
    untouched = json.loads((world.fixtures / other / golden.CASE_NAME).read_text(encoding="utf-8"))
    assert "snapshot" not in untouched
    elsewhere = {**case, "snapshot": {**case["snapshot"], "url": OTHER}}
    assert "snapshot provenance_mode is not PUBLISHER_RETRIEVED" in snaps.case_structure_problems(
        elsewhere, case_id, kritik=True
    )


def test_the_main_golden_set_still_refuses_the_hand_copy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    kritik = _hand_copied(tmp_path / "kritik", monkeypatch, "golden_cards_kritik")
    main = _hand_copied(tmp_path / "main", monkeypatch, "golden_cards")
    case_id, copied = main.case_for("manuscript"), kritik.case_for("manuscript")

    kritik.record("--execute")
    main.record("--execute")

    assert "snapshot" not in json.loads(
        (main.fixtures / case_id / golden.CASE_NAME).read_text(encoding="utf-8")
    )
    case = json.loads((kritik.fixtures / copied / golden.CASE_NAME).read_text(encoding="utf-8"))
    assert "snapshot" in case
    assert "snapshot provenance_mode is not PUBLISHER_RETRIEVED" in snaps.case_structure_problems(
        case, copied
    )


def test_the_kritik_sets_case_numbers_never_meet_the_main_sets(world: World) -> None:
    """Both sets' saved pages share one folder, by case ID."""
    assert sorted(path.name for path in world.fixtures.iterdir() if path.is_dir()) == [
        "ld-101",
        "ld-102",
        "ld-103",
        "ld-104",
    ]


# ------------------------------------------------------------------------------------------------
# The committed set (ac2)
# ------------------------------------------------------------------------------------------------

COMMITTED = REPO_ROOT / "tests" / "fixtures" / snaps.KRITIK_SET_NAME


def test_the_committed_set_has_five_kritik_cards_and_the_rules_split() -> None:
    """Two cards cut from one article are on one side: the rule groups them by the article's digest."""
    cases = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(COMMITTED.glob("*/case.json"))]
    ids = [case["case_id"] for case in cases]
    types = read_card_types(COMMITTED / "card_types.json")

    assert len(cases) >= 5
    assert {case_id: one.card_type for case_id, one in types.items()} == dict.fromkeys(ids, "kritik")
    assert read_split(COMMITTED / "split.json") == assign_split(
        [
            SplitCase(
                case["case_id"],
                case["event"],
                case["source_type"],
                case["snapshot"]["normalized_text_sha256"],
            )
            for case in cases
        ]
    )


def test_the_committed_reports_are_scored_on_the_committed_set() -> None:
    """A repaired card or a changed type leaves `docs/data/kritik-guidance-experiment.md` on other cards."""
    reports = sorted((REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans_kritik").glob("*.json"))
    digest = golden_set_digest(read_corpus(COMMITTED), read_card_types(COMMITTED / "card_types.json"))

    assert len(reports) == 6
    assert {json.loads(path.read_text(encoding="utf-8"))["run"]["golden_set"] for path in reports} == {digest}
