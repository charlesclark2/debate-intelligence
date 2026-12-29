"""Every gap a golden card leaves on its saved page is seen, and one of the article's own text is refused.

`v1-e09-t69`. Every page, card and PDF here is made up. The words of a gap never reach the terminal or a
file of the corpus: `HIDDEN` stands in every gap that holds words, and the tests look for it.
"""

from __future__ import annotations

import io
import json
import re
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_gaps as gaps  # noqa: E402
import golden_snapshots as snaps  # noqa: E402
import import_golden_card as golden  # noqa: E402
import label_golden_card as label  # noqa: E402
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes  # noqa: E402
from tests.golden.snapshot_world import World, build_world, card, envelope, tree  # noqa: E402
from tests.golden.synthetic_team_files import FILLER  # noqa: E402

RUNNING, HEADING, FURNITURE, PUNCTUATION = (
    gaps.GapKind.RUNNING_TEXT,
    gaps.GapKind.HEADING,
    gaps.GapKind.FURNITURE,
    gaps.GapKind.PUNCTUATION,
)
HIDDEN = "Quorvexalind"

# ------------------------------------------------------------------------------------------------
# What a gap is, on a web page
# ------------------------------------------------------------------------------------------------

BEFORE = f"The first passage says that {FILLER}."
AFTER = f"The second passage says that nobody planned for it, and {FILLER}."
SENTENCE = f"Its owner, {HIDDEN}, closed four of its oldest plants before the winter began."


def _of_page(html: str, *between: str) -> tuple[gaps.Gap, ...]:
    """The gaps of a card that holds the paragraphs before and after `html`, whose text is `between`."""
    text = "\n\n".join([BEFORE, *between, AFTER])
    raw = f"<html><body><article><p>{BEFORE}</p>{html}<p>{AFTER}</p></article></body></html>".encode()
    segments = [[0, len(BEFORE)], [text.index(AFTER), len(text)]]
    return gaps.find_gaps(gaps.SavedPage(raw, "text/html", text), segments)


def _kinds(html: str, *between: str) -> tuple[gaps.GapKind, ...]:
    (gap,) = _of_page(html, *between)
    return gap.kinds


@pytest.mark.parametrize(
    ("html", "words", "kind"),
    [
        ("<h3>{}</h3>", f"What {HIDDEN} did next", HEADING),
        ("<h2><span>{}</span></h2>", f"What {HIDDEN} did next", HEADING),
        ("<p><strong>{}</strong></p>", f"What {HIDDEN} did next", HEADING),
        ('<p><span style="font-weight: 700">{}</span></p>', f"What did {HIDDEN} do next?", HEADING),
        ("<figure><img src='a.png'><figcaption>{}</figcaption></figure>", SENTENCE, FURNITURE),
        ("<div class='wp-caption-text'>{}</div>", SENTENCE, FURNITURE),
        (
            "<ul><li><div class='imgbox'><img src='a.png'><p>{}</p></div></li></ul>",
            f"{HIDDEN} / Agency",
            FURNITURE,
        ),
        ("<div class='footnotes'><p>{}</p></div>", SENTENCE, FURNITURE),
        ("<div class='share'><p>{}</p></div>", f"Send {HIDDEN} to a friend", FURNITURE),
        ("<div id='advert'><p>{}</p></div>", SENTENCE, FURNITURE),
        ("<p class='related'><a href='https://a.example/b'>{}</a></p>", f"Why {HIDDEN} closed", FURNITURE),
        ("<footer><p>{}</p></footer>", f"The {HIDDEN} Review", FURNITURE),
        ("<p>{}</p>", "* * *", PUNCTUATION),
    ],
)
def test_a_block_the_page_marks_as_something_else_is_that(html: str, words: str, kind: gaps.GapKind) -> None:
    assert _kinds(html.format(words), words) == (kind,)


@pytest.mark.parametrize(
    ("html", "words"),
    [
        ("<p>{}</p>", SENTENCE),
        # As short as a heading, with nothing on the page that says it is one.
        ("<p>{}</p>", f"{HIDDEN} said no"),
        ("<p><strong>{}</strong></p>", f"{HIDDEN} said no."),
        ("<p><strong>{}</strong></p>", " ".join([HIDDEN] * 13)),
        ("<p><b>Not</b> {}</p>", f"Not {HIDDEN} after all"),
        ("<ul><li><b>{}</b></li></ul>", f"What {HIDDEN} did next"),
        ("<h4>{}</h4>", SENTENCE),
        ("<blockquote>{}</blockquote>", SENTENCE),
        ("<div class='imgbox'><img src='a.png'><p>{}</p></div>", SENTENCE),
        ("<div class='imgbox'><p>{}</p></div>", f"{HIDDEN} / Agency"),
        ("<div class='related'><p>{}</p></div>", SENTENCE),
        ("<div class='ad-free'><p>{}</p></div>", SENTENCE),
        ("<div class='has-caption'><p>{}</p></div>", SENTENCE),
        # A box named for what stands beside the article, with 151 words of it inside.
        ("<div class='share'><p>{}</p></div>", " ".join([HIDDEN] * 151)),
    ],
)
def test_a_block_the_page_does_not_clearly_mark_is_running_text(html: str, words: str) -> None:
    assert _kinds(html.format(words), words) == (RUNNING,)


def test_a_name_on_a_box_that_also_holds_the_cards_text_says_nothing() -> None:
    text = "\n\n".join([BEFORE, SENTENCE, AFTER])
    raw = f"<body><div class='share'><p>{BEFORE}</p><p>{SENTENCE}</p><p>{AFTER}</p></div></body>".encode()
    segments = [[0, len(BEFORE)], [text.index(AFTER), len(text)]]

    (gap,) = gaps.find_gaps(gaps.SavedPage(raw, "text/html", text), segments)

    assert gap.kinds == (RUNNING,)


def test_a_gap_the_script_cannot_place_is_running_text() -> None:
    title = f"What {HIDDEN} did next"
    assert _kinds("<h3>Something else entirely</h3>", title) == (RUNNING,)  # the page does not hold it
    text = f"{BEFORE}\n\n{title}\n\n{AFTER}"
    segments = [[0, len(BEFORE)], [text.index(AFTER), len(text)]]
    for raw, content_type in ((b"", None), (text.encode(), "text/plain"), (b"%PDF-1.7 cut short", None)):
        (gap,) = gaps.find_gaps(gaps.SavedPage(raw, content_type, text), segments)
        assert gap.kinds == (RUNNING,)


def test_running_text_beside_anything_else_is_running_text_and_two_other_kinds_are_both_named() -> None:
    title, credit = f"What {HIDDEN} did next", f"{HIDDEN} / Agency"
    heading, caption = f"<h3>{title}</h3>", f"<figcaption>{credit}</figcaption>"

    assert _kinds(f"{heading}<p>{SENTENCE}</p>", title, SENTENCE) == (RUNNING,)
    assert _kinds(f"{caption}{heading}", credit, title) == (HEADING, FURNITURE)


@pytest.mark.parametrize(
    ("whole", "gap", "kind"),
    [
        ("They planned . . . for a decade.", " . . .", PUNCTUATION),
        ("They planned … for a decade.", " …", PUNCTUATION),
        ("They did not plan for a decade.", " not", RUNNING),
        ("They cut 20% of it in a decade.", "%", RUNNING),
        ("They planned [3] for a decade.", " [3]", RUNNING),
    ],
)
def test_part_of_a_paragraph_is_running_text_unless_it_is_punctuation(
    whole: str, gap: str, kind: gaps.GapKind
) -> None:
    text = f"{BEFORE} {whole}"
    at = len(BEFORE) + 1 + whole.index(gap)
    raw = f"<body><h3>{text}</h3></body>".encode()

    (found,) = gaps.find_gaps(
        gaps.SavedPage(raw, "text/html", text), [[0, at], [at + len(gap) + 1, len(text)]]
    )

    assert (found.start, found.characters, found.kinds) == (at, len(gap) + 1, (kind,))


# ------------------------------------------------------------------------------------------------
# What a gap is, in a PDF
# ------------------------------------------------------------------------------------------------

BODY = [
    "The operator measured demand for ten years and found that the",
    "reserve margin fell faster than any planner had forecast, and so",
    "it asked each of the four states for the money to build lines",
    "that would carry wind power out of the plains to the coast in",
    "time for the winter, when the demand for heat is at its peak",
    "and the old plants fail, which the states had known all along.",
]


def _pdf(foot: list[tuple[str, float]], top: list[tuple[str, float]], *, headers: bool) -> tuple[bytes, str]:
    """Two pages, three lines of the article's 12 point type on each, and the snapshot's text of them.

    `foot` stands under the first page's lines and `top` over the second's, each a line and its size.
    """
    lines = [
        [DrawnLine(text, 72, 700 - 14 * n, 12) for n, text in enumerate(BODY[page * 3 :][:3])]
        for page in (0, 1)
    ]
    first = [*lines[0], *(DrawnLine(text, 72, 100 - 11 * n, size) for n, (text, size) in enumerate(foot))]
    second = [*(DrawnLine(text, 72, 760 - 14 * n, size) for n, (text, size) in enumerate(top)), *lines[1]]
    if headers:
        first.insert(0, DrawnLine(f"The {HIDDEN} Review 11", 72, 760, 9))
    text = "\n".join(line.text for line in [*first, *second])
    return pdf_bytes([first, second]), text


def _of_pdf(
    foot: list[tuple[str, float]], top: list[tuple[str, float]], *, headers: bool = False
) -> gaps.Gap:
    raw, text = _pdf(foot, top, headers=headers)
    left_out = text.index(BODY[2]) + len(BODY[2])
    segments = [[text.index(BODY[0]), left_out], [text.index(BODY[3]), text.index(BODY[5]) + len(BODY[5])]]
    (gap,) = gaps.find_gaps(gaps.SavedPage(raw, "application/pdf", text), segments)
    assert gap.characters == text.index(BODY[3]) - left_out
    return gap


NOTE = [
    (f"3 See the {HIDDEN} report, which gives the figures for", 9.0),
    ("each of the four states by year.", 9.0),
]
HEADER = (f"The {HIDDEN} Review 12", 9.0)


def test_a_footnote_and_the_next_pages_header_are_page_furniture() -> None:
    assert _of_pdf(NOTE, [HEADER], headers=True).kinds == (FURNITURE,)
    assert _of_pdf(NOTE, []).kinds == (FURNITURE,)
    # In the article's own type, a header is told by standing on another page too.
    assert _of_pdf([], [(HEADER[0], 12.0)], headers=True).kinds == (FURNITURE,)


def test_a_line_in_larger_type_is_a_heading() -> None:
    assert _of_pdf([], [(f"What {HIDDEN} did next", 16.0)]).kinds == (HEADING,)


@pytest.mark.parametrize(("times", "kind"), [(1, HEADING), (2, RUNNING)])
def test_a_passage_a_pdf_holds_twice_has_no_one_place(times: int, kind: gaps.GapKind) -> None:
    passage = [*((text, 12.0) for text in BODY[:3]), (f"What {HIDDEN} did next", 16.0)]
    passage += [(text, 12.0) for text in BODY[3:]]
    page = [DrawnLine(text, 72, 740 - 16 * n, size) for n, (text, size) in enumerate(passage * times)]
    text = "\n".join(line.text for line in page)
    left_out, end = text.index(BODY[2]) + len(BODY[2]), text.index(BODY[5]) + len(BODY[5])
    segments = [[0, left_out], [text.index(BODY[3]), end]]

    (gap,) = gaps.find_gaps(gaps.SavedPage(pdf_bytes([page]), "application/pdf", text), segments)

    assert gap.kinds == (kind,)


@pytest.mark.parametrize(
    ("foot", "top"),
    [
        ([], [(f"The {HIDDEN} plan was the first to be refused by a state", 12.0)]),
        # A quotation set small: at the foot of the page, but no note's mark opens it.
        (
            [
                (f"The {HIDDEN} plan is dead, and nobody in this state will", 9.0),
                ("miss it when it is gone.", 9.0),
            ],
            [],
        ),
        # A note's mark and small type, with the article's own line under it.
        ([*NOTE, (f"The {HIDDEN} plan was refused by a state that year", 12.0)], []),
        # Small type at the top of a page where no other page has any.
        ([], [(f"The {HIDDEN} plan is dead", 9.0)]),
        (NOTE, [(f"The {HIDDEN} plan was the first to be refused by a state", 12.0)]),
    ],
)
def test_a_line_of_a_pdf_that_place_and_type_do_not_explain_is_running_text(
    foot: list[tuple[str, float]], top: list[tuple[str, float]]
) -> None:
    assert _of_pdf(foot, top).kinds == (RUNNING,)


def test_a_line_of_the_article_where_the_other_page_has_its_header_is_running_text() -> None:
    line = (f"The {HIDDEN} plan was the first to be refused by a state", 12.0)
    assert _of_pdf([], [line], headers=True).kinds == (RUNNING,)


# ------------------------------------------------------------------------------------------------
# The four commands, on a card shaped like ld-025
# ------------------------------------------------------------------------------------------------

LINK = "https://www.brookings.edu/articles/two-passages"
#: Two passages, article text between them, and no mark.
CARD_BODY = (f"The first passage {FILLER} {{warrant}}.", f"The second passage {FILLER} {{warrant}}.")
PASSAGES = [body.replace("{warrant}", "the warrant the card is read for") for body in CARD_BODY]
BETWEEN = [SENTENCE, f"No {HIDDEN} state had planned for it."]
TODAY = date(2026, 12, 28)


@dataclass
class Coach:
    """What the coach types at each question, and the questions."""

    answers: list[str]
    monkeypatch: pytest.MonkeyPatch

    def at_the_terminal(self, *answers: str, is_a_terminal: bool = True) -> None:
        typed = io.StringIO("".join(f"{answer}\n" for answer in answers))
        typed.isatty = lambda: is_a_terminal  # type: ignore[method-assign]
        self.monkeypatch.setattr(sys, "stdin", typed)


@pytest.fixture
def coach(monkeypatch: pytest.MonkeyPatch) -> Coach:
    one = Coach([], monkeypatch)
    one.at_the_terminal(is_a_terminal=False)
    return one


def _store(world: World, between: list[str], opening: str = "An opening line.") -> str:
    paragraphs = [opening, PASSAGES[0], *between, PASSAGES[1], "A closing line."]
    raw = (
        "<html><body><article>" + "".join(f"<p>{one}</p>" for one in paragraphs) + "</article></body></html>"
    )
    text = "\n\n".join(paragraphs)
    snapshot = world.store_page(LINK, raw.encode(), text)
    world.report("two", envelope(LINK, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    return text


@pytest.fixture
def world(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, coach: Coach) -> World:
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    layout = (("2026-2027", "LD", [card("two", LINK, CARD_BODY)]),)
    return build_world(tmp_path, layout, {"two": LINK})


def _record(world: World, *extra: str) -> int:
    folders = ["--fetches", world.fetches, "--store", world.store, "--snapshots", world.snapshots]
    arguments = ["record", *map(str, folders), "--fixtures", str(world.fixtures), *extra]
    return golden.main(arguments, today=TODAY)


def _label(world: World) -> int:
    return label.main(["--snapshots", str(world.snapshots), "--fixtures", str(world.fixtures)], today=TODAY)


def _case(world: World) -> dict[str, Any]:
    return json.loads((world.fixtures / "ld-001" / golden.CASE_NAME).read_text(encoding="utf-8"))


def _change_case(world: World, **changes: Any) -> None:
    case = {**_case(world), **changes}
    text = json.dumps({key: value for key, value in case.items() if value is not None})
    (world.fixtures / "ld-001" / golden.CASE_NAME).write_text(text, encoding="utf-8")


def _the_gap(text: str) -> tuple[int, int]:
    start = text.index(PASSAGES[0]) + len(PASSAGES[0])
    return start, text.index(PASSAGES[1]) - start


def _line(text: str, kind: str = "the author's running text") -> str:
    start, characters = _the_gap(text)
    return f"gap: ld-001: {characters} characters at {start}-{start + characters}: {kind}"


def test_a_card_that_leaves_out_article_text_with_no_mark_gets_no_label(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    """Shaped like `ld-025`, which was labelled in two parts with no warning."""
    _store(world, BETWEEN)
    coach.at_the_terminal("yes")
    _record(world, "--execute")
    coach.at_the_terminal(is_a_terminal=False)
    _change_case(world, approved_gaps=None)

    status = _label(world)

    assert not (world.fixtures / "ld-001" / golden.EXPECTED_NAME).exists()
    assert status == 1


def test_a_card_with_an_unapproved_gap_does_not_become_a_case_when_it_meets_its_page(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _store(world, BETWEEN)
    before = tree(world.fixtures)
    capsys.readouterr()

    assert _record(world) == 0  # the dry run asks nobody
    assert f"{_line(text)}, not approved by the coach\n" in capsys.readouterr().out
    for answers, is_a_terminal in (
        ((), False),
        (("yes",), False),
        (("no",), True),
        (("ld-001",), True),
        ((), True),
    ):
        coach.at_the_terminal(*answers, is_a_terminal=is_a_terminal)
        assert _record(world, "--execute") == 1
        out = capsys.readouterr().out
        assert f"{_line(text)}, not approved by the coach\n" in out
        assert f"not recorded: 1\n  ld-001: {gaps.LabelProblem.RUNNING_TEXT_LEFT_OUT.value}\n" in out
        assert HIDDEN not in out
        assert tree(world.fixtures) == before
        assert not world.snapshots.exists()


def test_the_coachs_approval_of_the_gap_is_recorded_without_its_text_and_not_asked_again(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _store(world, BETWEEN)
    start, characters = _the_gap(text)
    coach.at_the_terminal("yes")
    capsys.readouterr()

    assert _record(world, "--execute") == 0

    out = capsys.readouterr().out
    assert out.count("Type yes") == 1
    assert f"ld-001: the card leaves out {characters} characters" in out
    assert f"{_line(text)}, approved by the coach on 2026-12-28\n" in out
    assert _case(world)["approved_gaps"] == [
        {"start": start, "characters": characters, "approved_on": "2026-12-28"}
    ]
    assert snaps.case_structure_problems(_case(world), "ld-001") == []

    coach.at_the_terminal(is_a_terminal=False)
    case = (world.fixtures / "ld-001" / golden.CASE_NAME).read_bytes()
    assert _label(world) == 0
    assert world.check() == 0
    out += capsys.readouterr().out
    assert out.count(f"{_line(text)}, approved by the coach on 2026-12-28\n") == 3
    assert (world.fixtures / "ld-001" / golden.CASE_NAME).read_bytes() == case
    assert HIDDEN not in out
    assert not any(HIDDEN.encode() in content for content in tree(world.fixtures).values())


@pytest.mark.parametrize(("start_moves", "size_changes"), [(1, 0), (0, 1), (-3, 3)])
def test_an_approval_stops_counting_when_the_gap_moves_or_its_size_changes(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str], start_moves: int, size_changes: int
) -> None:
    start, characters = _the_gap(_store(world, BETWEEN))
    coach.at_the_terminal("yes")
    assert _record(world, "--execute") == 0
    old = {"start": start + start_moves, "characters": characters + size_changes, "approved_on": "2026-12-01"}
    _change_case(world, approved_gaps=[old])

    coach.at_the_terminal(is_a_terminal=False)
    assert _label(world) == 1
    assert not (world.fixtures / "ld-001" / golden.EXPECTED_NAME).exists()

    coach.at_the_terminal("yes")
    assert _label(world) == 0
    assert _case(world)["approved_gaps"] == [
        {"start": start, "characters": characters, "approved_on": "2026-12-28"}
    ]


def test_an_approval_does_not_outlive_its_page_even_where_place_and_size_are_the_same(
    world: World, coach: Coach
) -> None:
    _store(world, BETWEEN)
    coach.at_the_terminal("yes")
    assert _record(world, "--execute") == 0
    _store(world, [BETWEEN[0].replace("four", "nine"), BETWEEN[1]])

    coach.at_the_terminal(is_a_terminal=False)

    assert _record(world, "--execute") == 1


def test_each_gap_is_approved_on_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(snaps, "_checkouts", lambda repository: [REPO_ROOT.resolve()])
    body = (*CARD_BODY, f"The third passage {FILLER} {{warrant}}.")
    world = build_world(tmp_path, (("2026-2027", "LD", [card("two", LINK, body)]),), {"two": LINK})
    third = body[2].replace("{warrant}", "the warrant the card is read for")
    paragraphs = [PASSAGES[0], SENTENCE, PASSAGES[1], f"No {HIDDEN} state had planned for it.", third]
    raw = "<body>" + "".join(f"<p>{one}</p>" for one in paragraphs) + "</body>"
    snapshot = world.store_page(LINK, raw.encode(), "\n\n".join(paragraphs))
    world.report("two", envelope(LINK, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    capsys.readouterr()

    coach.at_the_terminal("yes", "no")
    assert _record(world, "--execute") == 1
    out = capsys.readouterr().out
    assert (out.count("Type yes"), out.count(", approved by"), out.count(", not approved by")) == (2, 1, 1)
    assert "approved_gaps" not in _case(world)

    coach.at_the_terminal("yes", "yes")
    assert _record(world, "--execute") == 0
    assert len(_case(world)["approved_gaps"]) == 2


def test_the_check_prints_every_gap_and_is_not_clean_with_an_unapproved_one(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _store(world, BETWEEN)
    coach.at_the_terminal("yes")
    assert (_record(world, "--execute"), _label(world)) == (0, 0)
    _change_case(world, approved_gaps=None)
    before = tree(world.fixtures)
    coach.at_the_terminal("yes")
    capsys.readouterr()

    assert world.check() == 1

    out = capsys.readouterr().out
    assert f"{_line(text)}, not approved by the coach\n" in out
    assert f"snapshot: ld-001: {gaps.LabelProblem.RUNNING_TEXT_LEFT_OUT.value}\nNOT CLEAN" in out
    assert "Type yes" not in out
    assert HIDDEN not in out
    assert tree(world.fixtures) == before


def test_a_gap_that_is_not_running_text_is_printed_and_passes_unasked(
    world: World, coach: Coach, capsys: pytest.CaptureFixture[str]
) -> None:
    title = f"What {HIDDEN} did next"
    text = "\n\n".join([PASSAGES[0], title, PASSAGES[1]])
    raw = f"<body><p>{PASSAGES[0]}</p><h3>{title}</h3><p>{PASSAGES[1]}</p></body>".encode()
    snapshot = world.store_page(LINK, raw, text)
    world.report("two", envelope(LINK, "ACCESSIBLE", snapshot_id=snapshot.snapshot_id))
    capsys.readouterr()

    assert (_record(world, "--execute"), _label(world), world.check()) == (0, 0, 0)

    out = capsys.readouterr().out
    assert out.count(f"{_line(text, 'a heading')}\n") == 3
    assert HIDDEN not in out
    assert (_case(world)["omission_cut"], "approved_gaps" in _case(world)) == (False, False)


def test_a_repair_that_leaves_article_text_out_is_refused_with_its_whole_file(
    world: World, coach: Coach, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    text = _store(world, BETWEEN)
    coach.at_the_terminal("yes")
    assert (_record(world, "--execute"), _label(world)) == (0, 0)
    first = {"case_id": "ld-001", "selection": {"from": "The first passage", "through": "is read for."}}
    more = {"case_id": "ld-001", "append": {"from": "The second passage", "through": "over a decade"}}
    path = tmp_path / "approved.json"

    def repair(one: dict[str, Any], *extra: str) -> int:
        path.write_text(json.dumps({"format": golden.REPAIR_FORMAT, "repairs": [one]}), encoding="utf-8")
        folders = ["--snapshots", str(world.snapshots), "--fixtures", str(world.fixtures)]
        return golden.main(["repair", "--approved", str(path), *folders, *extra], today=TODAY)

    coach.at_the_terminal(is_a_terminal=False)
    assert (repair(first, "--execute"), _label(world)) == (0, 0)
    assert "approved_gaps" not in _case(world)  # the card has no gap now, so no approval either
    before = tree(world.fixtures)
    capsys.readouterr()

    assert repair(more) == 0
    assert repair(more, "--execute") == 1
    out = capsys.readouterr().out
    assert out.count(f"{_line(text)}, not approved by the coach\n") == 2
    assert f"refused ld-001: {gaps.LabelProblem.RUNNING_TEXT_LEFT_OUT.value}\n" in out
    assert HIDDEN not in out
    assert tree(world.fixtures) == before

    coach.at_the_terminal("yes")
    assert repair(more, "--execute") == 0
    assert [(one["start"], one["characters"]) for one in _case(world)["approved_gaps"]] == [_the_gap(text)]


@pytest.mark.parametrize(
    "approvals",
    [
        [],
        [{"start": 4, "characters": 9, "approved_on": "2026-12-28", "text": "the words"}],
        [{"start": "the words", "characters": 9, "approved_on": "2026-12-28"}],
        [{"start": 4, "characters": 9, "approved_on": "the words"}],
    ],
)
def test_a_recorded_approval_holds_a_place_a_size_and_a_date_and_nothing_else(
    world: World, coach: Coach, approvals: list[dict[str, Any]]
) -> None:
    _store(world, BETWEEN)
    coach.at_the_terminal("yes")
    _record(world, "--execute")

    problems = snaps.case_structure_problems({**_case(world), "approved_gaps": approvals}, "ld-001")

    assert len(problems) == 1 and re.search("approved_gaps|approved gap", problems[0])
