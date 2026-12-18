"""A .docx reduced to what a reader sees, and two of them compared without printing their text.

`v1-e09-t02-docx-golden-tests`, node `structure-extractor`. The golden DOCX tests
(`tests/golden/test_docx_goldens.py`) and the operator's `scripts/label_golden_card.py
--render-expected --check` both compare documents through this module, never byte for byte: a zip
member's timestamp or python-docx's attribute order changes the bytes and nothing a reader sees.

## The structure

:func:`extract` reads a package with the standard library alone and keeps:

* **the paragraphs**, in document order, each with its style (the `w:pStyle`, or the styles part's
  default paragraph style), that style's name, its outline level (the paragraph's own, or the first
  one its style chain sets), its text (`w:t`, a tab as `\\t`, a break as `\\n`), and its **formatted
  ranges**;
* **a formatted range** is a stretch `[start, end)` of the paragraph's text, in characters, whose runs
  all look the same: character style, bold, underline, highlight colour, size in half-points, colour
  and font, each the value Word would show. A property is the run's own, else its character style
  chain's, else its paragraph style chain's, else the document defaults'. Adjacent runs that look the
  same are one range, so splitting a run without changing how it looks is no difference, and moving a
  boundary by one character is;
* **the package's part names**, and **the embedded card manifest**, parsed as JSON
  (:mod:`debate_core.evidence.docx_manifest_part`), or `None` when there is none.

## The comparison never prints text

:func:`differences` lists where two structures part, in reading order, at most `limit` of them:
paragraph index (from 0), run range, property, and both values. The golden cases' text is evidence,
CI logs are public, and a failure is read in CI's log, so **no difference ever carries text** (the
PM's ruling of 2026-12-02). Where two texts differ it gives both lengths and the first character
offset at which they part; where two manifest strings differ, the same. Style ids, colours, sizes and
part names are the renderer's own words and are printed. The structures' `repr` leaves out their
text, so an assertion over them prints none either.
"""

from __future__ import annotations

import io
import json
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Final
from xml.etree import ElementTree

from debate_core.evidence.docx_manifest_part import NoEmbeddedManifest, embedded_manifest_bytes

__all__ = [
    "DEFAULT_LIMIT",
    "Difference",
    "DocumentStructure",
    "FormattedRange",
    "ParagraphStructure",
    "RunFormat",
    "describe",
    "differences",
    "extract",
]

_W: Final = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_FALSE_VALUES: Final = frozenset({"0", "false", "off"})

DEFAULT_LIMIT: Final = 20
"""How many differences a comparison lists before it stops: past the first few, they are echoes."""


@dataclass(frozen=True)
class RunFormat:
    """How a stretch of text looks: each property as Word would show it."""

    character_style: str | None
    bold: bool
    underline: str | None
    highlight: str | None
    size_half_points: int | None
    color: str | None
    font: str | None


_FORMAT_PROPERTIES: Final = (
    "character_style",
    "bold",
    "underline",
    "highlight",
    "size_half_points",
    "color",
    "font",
)


@dataclass(frozen=True)
class FormattedRange:
    """Characters `[start, end)` of a paragraph's text, all formatted alike."""

    start: int
    end: int
    format: RunFormat


@dataclass(frozen=True)
class ParagraphStructure:
    style_id: str | None
    style_name: str | None
    outline_level: int | None
    text: str = field(repr=False)
    ranges: tuple[FormattedRange, ...] = field(repr=False)


@dataclass(frozen=True)
class DocumentStructure:
    parts: tuple[str, ...]
    paragraphs: tuple[ParagraphStructure, ...] = field(repr=False)
    manifest: Any = field(repr=False)


# --------------------------------------------------------------------------------------------
# Reading
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Style:
    style_type: str
    name: str | None
    based_on: str | None
    outline_level: int | None
    run: dict[str, Any]


def _value(element: ElementTree.Element | None) -> str | None:
    return None if element is None else element.get(f"{_W}val")


def _run_properties(rpr: ElementTree.Element | None) -> dict[str, Any]:
    """The properties `rpr` itself sets; a property it leaves unset is absent."""
    if rpr is None:
        return {}
    found: dict[str, Any] = {}
    if (style := rpr.find(f"{_W}rStyle")) is not None:
        found["character_style"] = _value(style)
    if (bold := rpr.find(f"{_W}b")) is not None:
        found["bold"] = (_value(bold) or "true").lower() not in _FALSE_VALUES
    if (underline := rpr.find(f"{_W}u")) is not None:
        value = _value(underline)
        found["underline"] = None if value in (None, "none") else value
    if (highlight := rpr.find(f"{_W}highlight")) is not None:
        value = _value(highlight)
        found["highlight"] = None if value in (None, "none") else value
    if (size := rpr.find(f"{_W}sz")) is not None and _value(size) is not None:
        found["size_half_points"] = int(_value(size) or 0)
    if (color := rpr.find(f"{_W}color")) is not None:
        found["color"] = _value(color)
    if (fonts := rpr.find(f"{_W}rFonts")) is not None and fonts.get(f"{_W}ascii") is not None:
        found["font"] = fonts.get(f"{_W}ascii")
    return found


class _Styles:
    def __init__(self, styles_xml: bytes | None) -> None:
        self.by_id: dict[str, _Style] = {}
        self.default_paragraph: str | None = None
        self.defaults: dict[str, Any] = {}
        if styles_xml is None:
            return
        root = ElementTree.fromstring(styles_xml)
        self.defaults = _run_properties(root.find(f"{_W}docDefaults/{_W}rPrDefault/{_W}rPr"))
        self.defaults.pop("character_style", None)
        for element in root.iter(f"{_W}style"):
            style_id = element.get(f"{_W}styleId")
            if style_id is None:
                continue
            style_type = element.get(f"{_W}type") or "paragraph"
            level = _value(element.find(f"{_W}pPr/{_W}outlineLvl"))
            run = _run_properties(element.find(f"{_W}rPr"))
            run.pop("character_style", None)
            self.by_id[style_id] = _Style(
                style_type=style_type,
                name=_value(element.find(f"{_W}name")),
                based_on=_value(element.find(f"{_W}basedOn")),
                outline_level=None if level is None else int(level),
                run=run,
            )
            if style_type == "paragraph" and element.get(f"{_W}default") in ("1", "true"):
                self.default_paragraph = style_id

    def chain(self, style_id: str | None) -> Iterator[_Style]:
        seen: set[str] = set()
        while style_id is not None and style_id not in seen and style_id in self.by_id:
            seen.add(style_id)
            style = self.by_id[style_id]
            yield style
            style_id = style.based_on


def _resolved(name: str, layers: Sequence[dict[str, Any]], default: Any) -> Any:
    for layer in layers:
        if name in layer:
            return layer[name]
    return default


def _run_text(run: ElementTree.Element) -> str:
    pieces: list[str] = []
    for child in run:
        if child.tag == f"{_W}t":
            pieces.append(child.text or "")
        elif child.tag == f"{_W}tab":
            pieces.append("\t")
        elif child.tag in (f"{_W}br", f"{_W}cr"):
            pieces.append("\n")
    return "".join(pieces)


def _paragraph(paragraph: ElementTree.Element, styles: _Styles) -> ParagraphStructure:
    ppr = paragraph.find(f"{_W}pPr")
    style_id = _value(None if ppr is None else ppr.find(f"{_W}pStyle")) or styles.default_paragraph
    paragraph_chain = list(styles.chain(style_id))
    own_level = _value(None if ppr is None else ppr.find(f"{_W}outlineLvl"))
    outline_level = (
        int(own_level)
        if own_level is not None
        else next((s.outline_level for s in paragraph_chain if s.outline_level is not None), None)
    )
    paragraph_layers = [style.run for style in paragraph_chain]
    text: list[str] = []
    ranges: list[FormattedRange] = []
    offset = 0
    for run in paragraph.iter(f"{_W}r"):
        piece = _run_text(run)
        if not piece:
            continue
        own = _run_properties(run.find(f"{_W}rPr"))
        character_style = own.get("character_style")
        layers = [own, *(s.run for s in styles.chain(character_style)), *paragraph_layers, styles.defaults]
        look = RunFormat(
            character_style=character_style,
            bold=_resolved("bold", layers, False),
            underline=_resolved("underline", layers, None),
            highlight=_resolved("highlight", layers, None),
            size_half_points=_resolved("size_half_points", layers, None),
            color=_resolved("color", layers, None),
            font=_resolved("font", layers, None),
        )
        end = offset + len(piece)
        if ranges and ranges[-1].format == look and ranges[-1].end == offset:
            ranges[-1] = FormattedRange(ranges[-1].start, end, look)
        else:
            ranges.append(FormattedRange(offset, end, look))
        text.append(piece)
        offset = end
    style = styles.by_id.get(style_id) if style_id is not None else None
    return ParagraphStructure(
        style_id=style_id,
        style_name=None if style is None else style.name,
        outline_level=outline_level,
        text="".join(text),
        ranges=tuple(ranges),
    )


def extract(document: bytes) -> DocumentStructure:
    """The structure of the .docx `document`."""
    with zipfile.ZipFile(io.BytesIO(document)) as package:
        names = tuple(sorted(package.namelist()))
        styles = _Styles(package.read("word/styles.xml") if "word/styles.xml" in names else None)
        body = ElementTree.fromstring(package.read("word/document.xml"))
    try:
        manifest: Any = json.loads(embedded_manifest_bytes(document))
    except NoEmbeddedManifest:
        manifest = None
    paragraphs = tuple(_paragraph(p, styles) for p in body.iter(f"{_W}p"))
    return DocumentStructure(parts=names, paragraphs=paragraphs, manifest=manifest)


# --------------------------------------------------------------------------------------------
# Comparing
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Difference:
    """One place two structures part: where, which property, and both values, never text."""

    where: str
    what: str
    expected: str
    actual: str

    def __str__(self) -> str:
        return f"{self.where}: {self.what} expected {self.expected}, got {self.actual}"


def _texts(where: str, what: str, expected: str, actual: str) -> Difference:
    """Two texts that differ, as their lengths and the first offset at which they part."""
    parted = next(
        (index for index, (a, b) in enumerate(zip(expected, actual, strict=False)) if a != b),
        min(len(expected), len(actual)),
    )
    return Difference(
        where,
        what,
        f"{len(expected)} characters",
        f"{len(actual)} characters, first different at character {parted}",
    )


def _span(item: FormattedRange) -> str:
    return f"[{item.start}, {item.end})"


def _paragraph_differences(
    index: int, expected: ParagraphStructure, actual: ParagraphStructure
) -> Iterator[Difference]:
    where = f"paragraph {index}"
    for name in ("style_id", "style_name", "outline_level"):
        if getattr(expected, name) != getattr(actual, name):
            yield Difference(
                where, name.replace("_", " "), repr(getattr(expected, name)), repr(getattr(actual, name))
            )
    if expected.text != actual.text:
        yield _texts(where, "text", expected.text, actual.text)
    for number, (left, right) in enumerate(zip(expected.ranges, actual.ranges, strict=False)):
        at = f"{where}, run {number} {_span(left)}"
        if (left.start, left.end) != (right.start, right.end):
            # Every later run is shifted by this one; the first is the one to read.
            yield Difference(at, "range", _span(left), _span(right))
            return
        for name in _FORMAT_PROPERTIES:
            a, b = getattr(left.format, name), getattr(right.format, name)
            if a != b:
                yield Difference(at, name.replace("_", " "), repr(a), repr(b))
    if len(expected.ranges) != len(actual.ranges):
        yield Difference(where, "run count", str(len(expected.ranges)), str(len(actual.ranges)))


def _kind(value: Any) -> str:
    return type(value).__name__


def _manifest_differences(path: str, expected: Any, actual: Any) -> Iterator[Difference]:
    where = f"manifest {path}" if path else "manifest"
    if type(expected) is not type(actual):
        yield Difference(where, "type", _kind(expected), _kind(actual))
    elif isinstance(expected, dict):
        for key in sorted(set(expected) | set(actual)):
            child = f"{path}.{key}" if path else key
            if key not in actual:
                yield Difference(f"manifest {child}", "key", "present", "absent")
            elif key not in expected:
                yield Difference(f"manifest {child}", "key", "absent", "present")
            else:
                yield from _manifest_differences(child, expected[key], actual[key])
    elif isinstance(expected, list):
        for number, (a, b) in enumerate(zip(expected, actual, strict=False)):
            yield from _manifest_differences(f"{path}[{number}]", a, b)
        if len(expected) != len(actual):
            yield Difference(where, "length", str(len(expected)), str(len(actual)))
    elif isinstance(expected, str):
        if expected != actual:
            yield _texts(where, "text", expected, actual)
    elif expected != actual:
        yield Difference(where, "value", repr(expected), repr(actual))


def _all_differences(expected: DocumentStructure, actual: DocumentStructure) -> Iterator[Difference]:
    if expected.parts != actual.parts:
        missing = sorted(set(expected.parts) - set(actual.parts))
        extra = sorted(set(actual.parts) - set(expected.parts))
        yield Difference("package", "parts", f"also {missing}", f"also {extra}")
    for index, (left, right) in enumerate(zip(expected.paragraphs, actual.paragraphs, strict=False)):
        yield from _paragraph_differences(index, left, right)
    if len(expected.paragraphs) != len(actual.paragraphs):
        yield Difference(
            "document", "paragraph count", str(len(expected.paragraphs)), str(len(actual.paragraphs))
        )
    yield from _manifest_differences("", expected.manifest, actual.manifest)


def differences(
    expected: DocumentStructure, actual: DocumentStructure, *, limit: int = DEFAULT_LIMIT
) -> list[Difference]:
    """Where `actual` parts from `expected`, in reading order, at most `limit` places."""
    found: list[Difference] = []
    for difference in _all_differences(expected, actual):
        found.append(difference)
        if len(found) == limit:
            break
    return found


def describe(case_id: str, found: Sequence[Difference]) -> str:
    """`found` as lines a log can carry, each naming the case; the first is the first divergence."""
    lines = [f"{case_id}: {difference}" for difference in found]
    if len(found) >= DEFAULT_LIMIT:
        lines.append(f"{case_id}: (stopped after {len(found)} differences)")
    return "\n".join(lines)
