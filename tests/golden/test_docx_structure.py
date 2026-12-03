"""`tests/golden/docx_structure.py`: what the extractor reads, and what a difference prints.

Every document here is written by hand as WordprocessingML in `tmp_path`-free bytes, and every
expectation is read off that XML by hand (working agreement 6). These tests are what keep the golden
comparison honest: the golden suite compares the extractor's reading of two documents, so a property
the extractor stopped reading would vanish from both sides and pass there. Here it fails.

The text is invented.
"""

from __future__ import annotations

import io
import json
import re
import zipfile

import pytest
from tests.golden.docx_structure import (
    DEFAULT_LIMIT,
    Difference,
    DocumentStructure,
    FormattedRange,
    ParagraphStructure,
    RunFormat,
    describe,
    differences,
    extract,
)

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MANIFEST_NAMESPACE = "urn:debate-intelligence:manifest:v1"

STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
  <w:docDefaults><w:rPrDefault><w:rPr>
    <w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/>
  </w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>
  <w:style w:type="paragraph" w:styleId="Heading4">
    <w:name w:val="heading 4"/><w:basedOn w:val="Normal"/>
    <w:pPr><w:outlineLvl w:val="3"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Analytic">
    <w:name w:val="Analytic"/><w:basedOn w:val="Heading4"/><w:rPr><w:color w:val="1F3864"/></w:rPr>
  </w:style>
  <w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont">
    <w:name w:val="Default Paragraph Font"/>
  </w:style>
  <w:style w:type="character" w:styleId="StyleUnderline">
    <w:name w:val="Style Underline"/><w:basedOn w:val="DefaultParagraphFont"/>
    <w:rPr><w:b w:val="0"/><w:u w:val="single"/></w:rPr>
  </w:style>
  <w:style w:type="character" w:styleId="Emphasis">
    <w:name w:val="Emphasis"/><w:basedOn w:val="StyleUnderline"/>
    <w:rPr><w:b/><w:rFonts w:ascii="Georgia"/></w:rPr>
  </w:style>
  <w:style w:type="character" w:styleId="Plain">
    <w:name w:val="Plain"/><w:rPr><w:u w:val="none"/></w:rPr>
  </w:style>
</w:styles>"""


def _paragraph(runs: str, *, style: str | None = None, outline: int | None = None) -> str:
    properties = ""
    if style is not None:
        properties += f'<w:pStyle w:val="{style}"/>'
    if outline is not None:
        properties += f'<w:outlineLvl w:val="{outline}"/>'
    return f"<w:p><w:pPr>{properties}</w:pPr>{runs}</w:p>"


def _run(text: str, properties: str = "") -> str:
    return f'<w:r><w:rPr>{properties}</w:rPr><w:t xml:space="preserve">{text}</w:t></w:r>'


def _package(*paragraphs: str, manifest: object | None = None, extra_parts: tuple[str, ...] = ()) -> bytes:
    members = {
        "[Content_Types].xml": (
            '<?xml version="1.0"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'
        ),
        "word/document.xml": (
            f'<?xml version="1.0"?><w:document xmlns:w="{W}">'
            f"<w:body>{''.join(paragraphs)}</w:body></w:document>"
        ),
        "word/styles.xml": STYLES,
    }
    if manifest is not None:
        members["customXml/item1.xml"] = (
            f'<?xml version="1.0"?><manifest xmlns="{MANIFEST_NAMESPACE}">{json.dumps(manifest)}</manifest>'
        )
    for name in extra_parts:
        members[name] = "<x/>"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as package:
        for name, text in members.items():
            package.writestr(name, text)
    return buffer.getvalue()


def _look(**changes: object) -> RunFormat:
    """The look of a plain run in a Normal paragraph of these styles: Calibri, 22 half-points."""
    base: dict[str, object] = {
        "character_style": None,
        "bold": False,
        "underline": None,
        "highlight": None,
        "size_half_points": 22,
        "color": None,
        "font": "Calibri",
    }
    base.update(changes)
    return RunFormat(**base)  # type: ignore[arg-type]


# --------------------------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------------------------


def test_paragraph_styles_names_and_outline_levels_follow_the_style_chain() -> None:
    structure = extract(
        _package(
            _paragraph(_run("Tag words"), style="Heading4"),
            _paragraph(_run("Analytic words"), style="Analytic"),
            _paragraph(_run("Body words")),
            _paragraph(_run("Own level"), outline=1),
        )
    )
    assert [(p.style_id, p.style_name, p.outline_level) for p in structure.paragraphs] == [
        ("Heading4", "heading 4", 3),
        ("Analytic", "Analytic", 3),  # inherited from Heading4
        ("Normal", "Normal", None),  # no pStyle: the default paragraph style
        ("Normal", "Normal", 1),  # the paragraph's own level wins
    ]


def test_text_and_ranges_count_characters_with_tabs_and_breaks() -> None:
    runs = (
        _run("Alpha ")
        + '<w:r><w:rPr><w:rStyle w:val="StyleUnderline"/></w:rPr>'
        + "<w:t>beta</w:t><w:tab/><w:t>gamma</w:t></w:r>"
        + "<w:r><w:br/></w:r>"
        + _run("delta")
    )
    (paragraph,) = extract(_package(_paragraph(runs))).paragraphs
    assert paragraph.text == "Alpha beta\tgamma\ndelta"
    underlined = _look(character_style="StyleUnderline", underline="single")
    assert paragraph.ranges == (
        FormattedRange(0, 6, _look()),
        FormattedRange(6, 16, underlined),
        FormattedRange(16, 22, _look()),  # the break run and "delta" look alike: one range
    )


@pytest.mark.parametrize(
    ("properties", "paragraph_style", "expected"),
    [
        pytest.param("<w:b/>", None, _look(bold=True), id="bold-direct"),
        pytest.param('<w:b w:val="0"/>', "Heading4", _look(size_half_points=26), id="bold-off-beats-style"),
        pytest.param("", "Heading4", _look(bold=True, size_half_points=26), id="bold-from-paragraph-style"),
        pytest.param(
            '<w:rStyle w:val="StyleUnderline"/>',
            "Heading4",
            _look(character_style="StyleUnderline", underline="single", size_half_points=26),
            id="character-style-beats-paragraph-bold",
        ),
        pytest.param(
            '<w:rStyle w:val="Emphasis"/>',
            None,
            _look(character_style="Emphasis", bold=True, underline="single", font="Georgia"),
            id="character-style-chain",
        ),
        pytest.param('<w:u w:val="double"/>', None, _look(underline="double"), id="underline-direct"),
        pytest.param(
            '<w:rStyle w:val="StyleUnderline"/><w:u w:val="none"/>',
            None,
            _look(character_style="StyleUnderline"),
            id="underline-none-beats-style",
        ),
        pytest.param('<w:highlight w:val="cyan"/>', None, _look(highlight="cyan"), id="highlight"),
        pytest.param('<w:highlight w:val="none"/>', None, _look(), id="highlight-none"),
        pytest.param('<w:sz w:val="16"/>', None, _look(size_half_points=16), id="size-direct"),
        pytest.param("", "Heading4", _look(bold=True, size_half_points=26), id="size-from-paragraph-style"),
        pytest.param('<w:color w:val="FF0000"/>', None, _look(color="FF0000"), id="color-direct"),
        pytest.param(
            "", "Analytic", _look(bold=True, size_half_points=26, color="1F3864"), id="color-inherited"
        ),
        pytest.param('<w:rFonts w:ascii="Arial"/>', None, _look(font="Arial"), id="font-direct"),
    ],
)
def test_each_run_property_is_read_as_word_would_show_it(
    properties: str, paragraph_style: str | None, expected: RunFormat
) -> None:
    (paragraph,) = extract(_package(_paragraph(_run("Words", properties), style=paragraph_style))).paragraphs
    assert paragraph.ranges == (FormattedRange(0, 5, expected),)


def test_runs_that_look_alike_are_one_range_and_runs_that_differ_are_two() -> None:
    runs = _run("One ", '<w:sz w:val="16"/>') + _run("two ", '<w:sz w:val="16"/>') + _run("three")
    (paragraph,) = extract(_package(_paragraph(runs))).paragraphs
    assert paragraph.ranges == (
        FormattedRange(0, 8, _look(size_half_points=16)),
        FormattedRange(8, 13, _look()),
    )


def test_the_manifest_part_and_the_package_parts_are_read() -> None:
    manifest = {"manifest_version": 2, "cards": [{"card_id": "X", "spans": [1, 2]}]}
    structure = extract(_package(_paragraph(_run("Words")), manifest=manifest))
    assert structure.manifest == manifest
    assert structure.parts == (
        "[Content_Types].xml",
        "customXml/item1.xml",
        "word/document.xml",
        "word/styles.xml",
    )


def test_a_document_without_a_manifest_reads_as_none() -> None:
    assert extract(_package(_paragraph(_run("Words")))).manifest is None


def test_a_structures_repr_carries_no_text() -> None:
    structure = extract(_package(_paragraph(_run("Quokka marmalade")), manifest={"t": "Quokka"}))
    assert "Quokka" not in repr(structure)
    assert "Quokka" not in repr(structure.paragraphs[0])


# --------------------------------------------------------------------------------------------
# Comparing
# --------------------------------------------------------------------------------------------


def _one(
    *paragraphs: str, manifest: object | None = None, extra_parts: tuple[str, ...] = ()
) -> DocumentStructure:
    return extract(_package(*paragraphs, manifest=manifest, extra_parts=extra_parts))


def test_the_same_document_has_no_differences() -> None:
    document = _one(_paragraph(_run("Words"), style="Heading4"), manifest={"a": 1})
    assert differences(document, document) == []


def test_a_range_moved_by_one_character_names_the_paragraph_and_the_run_range() -> None:
    expected = _one(
        _paragraph(_run("Tag"), style="Heading4"),
        _paragraph(_run("Lead ") + _run("underlined", '<w:rStyle w:val="StyleUnderline"/>') + _run(" tail")),
    )
    actual = _one(
        _paragraph(_run("Tag"), style="Heading4"),
        _paragraph(_run("Lead u") + _run("nderlined ", '<w:rStyle w:val="StyleUnderline"/>') + _run("tail")),
    )
    assert [str(d) for d in differences(expected, actual)] == [
        "paragraph 1, run 0 [0, 5): range expected [0, 5), got [0, 6)"
    ]


def test_a_property_difference_names_the_property_and_both_values() -> None:
    expected = _one(_paragraph(_run("Words", '<w:highlight w:val="cyan"/>')))
    actual = _one(_paragraph(_run("Words", '<w:highlight w:val="yellow"/><w:sz w:val="16"/>')))
    assert differences(expected, actual) == [
        Difference("paragraph 0, run 0 [0, 5)", "highlight", "'cyan'", "'yellow'"),
        Difference("paragraph 0, run 0 [0, 5)", "size half points", "22", "16"),
    ]


def test_style_outline_level_and_paragraph_count_are_named() -> None:
    expected = _one(_paragraph(_run("A"), style="Heading4"), _paragraph(_run("B")))
    actual = _one(_paragraph(_run("A")))
    assert [str(d) for d in differences(expected, actual)] == [
        "paragraph 0: style id expected 'Heading4', got 'Normal'",
        "paragraph 0: style name expected 'heading 4', got 'Normal'",
        "paragraph 0: outline level expected 3, got None",
        "paragraph 0, run 0 [0, 1): bold expected True, got False",
        "paragraph 0, run 0 [0, 1): size half points expected 26, got 22",
        "document: paragraph count expected 2, got 1",
    ]


def test_a_manifest_value_is_printed_and_a_manifest_string_is_not() -> None:
    expected = _one(manifest={"cards": [{"start": 4, "evidence_text": "Wombat pancakes"}], "v": 2})
    actual = _one(manifest={"cards": [{"start": 5, "evidence_text": "Wombat pancakes!"}]})
    assert [str(d) for d in differences(expected, actual)] == [
        "manifest cards[0].evidence_text: text expected 15 characters, "
        "got 16 characters, first different at character 15",
        "manifest cards[0].start: value expected 4, got 5",
        "manifest v: key expected present, got absent",
    ]


def test_parts_added_or_removed_are_named() -> None:
    expected = _one(_paragraph(_run("A")))
    actual = _one(_paragraph(_run("A")), extra_parts=("customXml/item9.xml",))
    assert [str(d) for d in differences(expected, actual)] == [
        "package: parts expected also [], got also ['customXml/item9.xml']"
    ]


def test_the_comparison_stops_at_its_limit_and_says_so() -> None:
    many = _one(*(_paragraph(_run("A")) for _ in range(DEFAULT_LIMIT + 5)))
    other = _one(*(_paragraph(_run("A"), style="Heading4") for _ in range(DEFAULT_LIMIT + 5)))
    found = differences(many, other)
    assert len(found) == DEFAULT_LIMIT
    assert (
        describe("case-1", found).splitlines()[-1] == f"case-1: (stopped after {DEFAULT_LIMIT} differences)"
    )


# Distinctive invented words: if any of them reaches a message, text has leaked.
_LEAK_WORDS = ("Capybara", "lighthouse", "marzipan", "Zanzibar", "quietly", "orbit")


def _leaks(message: str) -> bool:
    lowered = message.lower()
    return any(word.lower() in lowered for word in _LEAK_WORDS)


@pytest.mark.parametrize(
    ("expected_text", "actual_text"),
    [
        pytest.param("Capybara lighthouse", "Capybara lighthouses", id="appended"),
        pytest.param("Capybara lighthouse", "marzipan Zanzibar", id="replaced"),
        pytest.param("quietly orbit", "", id="emptied"),
        pytest.param("", "quietly orbit", id="filled"),
    ],
)
def test_no_difference_ever_prints_paragraph_or_manifest_text(expected_text: str, actual_text: str) -> None:
    expected = _one(
        _paragraph(_run(expected_text), style="Heading4"),
        _paragraph(_run(expected_text, '<w:rStyle w:val="StyleUnderline"/>')),
        manifest={"cards": [{"tag": expected_text, "evidence_text": expected_text}]},
    )
    actual = _one(
        _paragraph(_run(actual_text), style="Heading4"),
        _paragraph(_run(actual_text, '<w:rStyle w:val="StyleUnderline"/>')),
        manifest={"cards": [{"tag": actual_text, "evidence_text": actual_text}]},
    )
    message = describe("case-1", differences(expected, actual))
    assert message, "the two documents differ, so there is something to report"
    # No assertion here compares the message to text, so a failure prints no text either.
    assert not _leaks(message), "a difference printed paragraph or manifest text"
    assert re.search(r"paragraph 0: text expected \d+ characters, got \d+ characters", message)


def test_describe_names_the_case_on_every_line() -> None:
    found = [Difference("paragraph 3, run 2 [4, 9)", "range", "[4, 9)", "[4, 10)")]
    assert (
        describe("ld-003", found) == "ld-003: paragraph 3, run 2 [4, 9): range expected [4, 9), got [4, 10)"
    )


def test_a_paragraph_structure_compares_by_what_a_reader_sees() -> None:
    a = ParagraphStructure("Normal", "Normal", None, "x", (FormattedRange(0, 1, _look()),))
    b = ParagraphStructure("Normal", "Normal", None, "x", (FormattedRange(0, 1, _look()),))
    assert a == b
