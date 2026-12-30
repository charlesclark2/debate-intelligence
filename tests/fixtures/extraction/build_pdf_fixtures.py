"""Synthetic PDFs for the PDF extractor (`v1-e04-t04-content-extraction`).

Nothing here is a real publication. The journal, the article, its authors and its figures are
invented, so the fixture can be committed and redistributed without a licence question. The PDF is
written by the small writer below, with no PDF library, so the bytes are the same on every machine
and the layout is exactly what this file says it is.

`uv run python tests/fixtures/extraction/build_pdf_fixtures.py` rewrites `journal-article.pdf` beside
this file. `test_pdf_extractor.py` checks that the committed file is what this builder produces, so
the two cannot drift; the expected output, `journal-article.expected.json`, is written by hand from
the lines below (working agreement 6), never from the extractor.

## The journal article

Three US Letter pages (612 x 792 pt), Helvetica in WinAnsiEncoding, one text-showing operation per
line, every line starting at the left margin (x = 72) unless it opens a paragraph, which is indented
(x = 90). Headings, the title and the byline are set apart by a larger gap instead.

* Page 1 opens with a masthead line that appears on no other page, so it is body text.
* Pages 2 and 3 open with the running header `RUNNING_HEADER`.
* Every page ends with the running footer `RUNNING_FOOTER` and then `Page N of 3`.
* Page 2's first body line is the short heading `2. Methods`, page 3's third line is
  `4. Conclusion` and its last body line is a one-off date line, all inside the three-line edge
  zones a running header or footer is looked for in. Each appears once, so each is body text.
* The paragraph that ends page 2 continues on page 3, broken inside `envi-|ronmental`.

## The line-end hyphens

Thirteen lines end in a hyphen, each followed by a line that continues the same paragraph. Which
are broken words and which are real hyphens is known here, because this file is where the words
were written:

| Break | Really | Evidence elsewhere in the body |
|---|---|---|
| `extinc-` / `tion` | broken word | `extinction` twice |
| `de-` / `extinction` | compound | `De-extinction` twice |
| `well-` / `intentioned` | compound | none |
| `conser-` / `vation` | broken word | `conservation` twice |
| `2019-` / `2024` | year range | (digits) |
| `long-` / `term` | compound | `long-term` twice |
| `co-` / `operation` | either spelling | `cooperation` once and `co-operation` once |
| `bio` + soft hyphen / `diversity` | broken word | (U+00AD, a discretionary hyphen) |
| `popu-` / `lations` | broken word | `populations` three times |
| `cost-` / `effective` | compound | `cost-effective` once |
| `resur-` / `rection` | broken word | none |
| `envi-` / `ronmental` (across pages 2 and 3) | broken word | `environmental` once |
| `Okonkwo-` / `Hale` | compound name | `Okonkwo-Hale` once, in the byline |

A refusal fixture is the same writer with `encrypted=True`, which adds a standard security handler
dictionary to the trailer. The page content is left readable on purpose: the extractor must refuse
on the marker alone, before it reads a word.

## The government report (`v1-e09-t05`)

Two pages from the Federal Office of Synthetic Wildlife, the invented agency of t04's press release,
for the end-to-end suite's `cut` of a government PDF. The same layout rules, with no line-end hyphen,
no DOI and no byline, so the cite has no author to verify. `GOVERNMENT_HEADER` opens both pages and
`GOVERNMENT_FOOTER` and `Page N of 2` close them, so all three are removed. What is left is six
paragraphs, written by hand in `gov-annual-report.expected.json`: the title (16 pt), the summary
(indented, four lines), the `Findings` heading (11 pt), the findings (indented, two lines), and on
page 2 the outlook (indented, after a sentence end, four lines, so that the page's median line
spacing is one line step) and the issuing line (after a gap).

## Words drawn in pieces (`v1-e41-t45`)

Two one-line pages, `letters_moved_apart_pdf` and `letters_moved_together_pdf`, each with a word a PDF
library can read as two. Real reports are set both ways, and pypdf 6.21.2 read "econ omy" in each. Both also
hold a true word gap drawn as a move, with no space character, so a reader that joins every piece fails too.

## Raised numbers and stacked fractions (`v1-e09-t77`)

`PiecedLine` draws one line in pieces, some of them raised or lowered, by moving the pen or by the font's own
rise (`Ts`). Each piece starts exactly where the one before it ends, by Helvetica's widths, unless it asks for
a gap: a PDF library reads a gap as a space. `Bar` is a drawn line, as between the two parts of a fraction.
"""

from __future__ import annotations

import zlib
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

PAGE_WIDTH: Final = 612
PAGE_HEIGHT: Final = 792
LEFT_MARGIN: Final = 72.0
PARAGRAPH_INDENT: Final = 90.0

RUNNING_HEADER: Final = "Okonkwo-Hale and Lindqvist \u00b7 Moral Hazard and the Return of Lost Species"
RUNNING_FOOTER: Final = "Synthetic open-access test fixture, CC BY 4.0, not a real publication"
MASTHEAD: Final = "Journal of Synthetic Conservation Studies \u00b7 Volume 12 (2026)"

JOURNAL_ARTICLE_FILE: Final = Path(__file__).with_name("journal-article.pdf")

GOVERNMENT_HEADER: Final = "Habitat Protection Grants \u00b7 Fiscal Year 2026"
GOVERNMENT_FOOTER: Final = "Federal Office of Synthetic Wildlife, a synthetic test fixture, not a real agency"
GOVERNMENT_REPORT_FILE: Final = Path(__file__).with_name("gov-annual-report.pdf")


@dataclass(frozen=True)
class DrawnLine:
    """One line of text as the writer draws it: its words, where its baseline starts, its size."""

    text: str
    x: float
    y: float
    size: float


@dataclass(frozen=True)
class MovedText:
    """Text drawn by one `TJ`: strings, and between them moves in thousandths of the type size.

    A negative move sets the next string further right, a positive one draws it back to the left.
    """

    parts: tuple[str | float, ...]
    x: float
    y: float
    size: float


@dataclass(frozen=True)
class SetOff:
    """A piece of a line that stands above it, or below it when `up` is negative. In points."""

    text: str
    up: float = 4.0
    size: float = 6.0
    gap: float = 0.0
    """How far from the piece before it."""


@dataclass(frozen=True)
class PiecedLine:
    """One line drawn piece by piece."""

    parts: tuple[str | SetOff, ...]
    x: float
    y: float
    size: float
    by_rise: bool = False
    """Whether the font's own rise sets a piece off, and not a move of the pen."""
    turned: bool = False
    """Whether the line runs up the page."""


@dataclass(frozen=True)
class Bar:
    """A thin line drawn from (`x`, `y`) to the right."""

    x: float
    y: float
    width: float


@dataclass(frozen=True)
class PlacedWords:
    """One line whose pieces are each placed by themselves, as macOS writes a PDF (v1-e09-t93).

    A number is a gap before the next piece, in parts of the type size. The PDF holds no space for it.
    """

    parts: tuple[str | float | SetOff, ...]
    x: float
    y: float
    size: float


type Drawn = DrawnLine | MovedText | PiecedLine | PlacedWords | Bar

_HELVETICA: Final = dict(
    zip(
        map(chr, range(32, 127)),
        (
            278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278, *[556] * 10,
            278, 278, 584, 584, 584, 556, 1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556,
            833, 722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
            333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556, 556, 556, 333,
            500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584,
        ),
        strict=True,
    )
)  # fmt: skip
"""How wide Helvetica's printable ASCII is, in thousandths of the type size (Adobe's font metrics)."""


_HELVETICA_SIGNS: Final = {"\u2013": 556, "\u00d7": 584}


def width_of(text: str, size: float) -> float:
    return sum((_HELVETICA | _HELVETICA_SIGNS)[character] for character in text) * size / 1000


# The page layout: (kind, text) in drawing order. `gap` lines are set apart by extra space; `indent`
# lines open a paragraph at PARAGRAPH_INDENT; `line` lines continue at the left margin.
_PAGE_ONE: Final = (
    ("masthead", MASTHEAD),
    ("title", "Moral Hazard and the Return of Lost Species"),
    ("gap", "R. Okonkwo-Hale and T. Lindqvist"),
    ("heading", "Abstract"),
    ("indent", "De-extinction promises to reverse losses that conservation once treated as"),
    ("line", "final. We ask whether the promise creates a moral hazard: if extinction can"),
    ("line", "be undone, the urgency of protecting living populations may fade. We find"),
    ("line", "that the cost-effective path for most agencies remains habitat protection,"),
    ("line", "and that long-term funding for revival programs competes directly with it."),
    ("heading", "1. Introduction"),
    ("indent", "The idea of bringing back the woolly mammoth or the passenger pigeon has"),
    ("line", "moved from fiction to grant proposals. Proponents describe the work as extinc-"),
    ("line", "tion reversed, a correction of past harm. Critics answer that every dollar"),
    ("line", "spent on revival is a dollar not spent on species still here, and that de-"),
    ("line", "extinction risks becoming a well-"),
    ("line", "intentioned distraction from the slower work of conser-"),
    ("line", "vation. Between 2019-"),
    ("line", "2024 the three largest revival programs raised more than the annual budgets of"),
    ("line", "most regional wildlife agencies combined."),
)

_PAGE_TWO: Final = (
    ("header", RUNNING_HEADER),
    ("heading", "2. Methods"),
    ("indent", "We compared funding records for revival programs with records for habitat"),
    ("line", "protection in the same regions. Where the two drew on the same donors, we"),
    ("line", "counted a dollar for revival as a dollar withdrawn from protection, which"),
    ("line", "overstates the competition; a long-"),
    ("line", "term view would also count donors who give only because revival is exciting."),
    ("line", "Agencies that relied on co-"),
    ("line", "operation with private funders reported the sharpest declines, and the bio\u00ad"),
    ("line", "diversity they protect is concentrated in small popu-"),
    ("line", "lations that cannot wait for a revived species to arrive."),
    ("heading", "3. Results"),
    ("indent", "Protecting habitat remained the cost-"),
    ("line", "effective choice in every region we studied. The populations that recovered"),
    ("line", "fastest were those whose habitat was protected before decline set in, and the"),
    ("line", "cooperation of landowners mattered more than any single grant. Some agencies"),
    ("line", "describe their partnerships as co-operation between equals; others call it"),
    ("line", "dependence. Either way, the resur-"),
    ("line", "rection of a lost species does nothing for the envi-"),
)

_PAGE_THREE: Final = (
    ("header", RUNNING_HEADER),
    ("line", "ronmental conditions that caused its loss."),
    ("heading", "4. Conclusion"),
    ("indent", "De-extinction is not a substitute for conservation. The long-term health of"),
    ("line", "living populations depends on environmental protection that is funded before"),
    ("line", "a species is lost, not after. A well-funded revival program is no answer to"),
    ("line", "an extinction that cheaper protection could have prevented."),
    ("heading", "Acknowledgments"),
    ("indent", "We thank the agencies that shared their records, and colleagues of Okonkwo-"),
    ("line", "Hale at the regional office for comments on an early draft."),
    ("gap", "Received 3 March 2026; accepted 9 June 2026."),
)

_GOVERNMENT_PAGE_ONE: Final = (
    ("header", GOVERNMENT_HEADER),
    ("title", "Habitat Protection Grants: Annual Report to Congress"),
    ("indent", "This report describes the grants the Office made in fiscal year 2026 to"),
    ("line", "protect the habitat of species at risk. Forty-one grants went to state"),
    ("line", "agencies and eleven to tribal governments, and every grant required a"),
    ("line", "match of at least one dollar for every three the Office provided."),
    ("heading", "Findings"),
    ("indent", "Grants that protected habitat before a species declined cost less per"),
    ("line", "acre than grants made after a listing, in every region the Office serves."),
)

_GOVERNMENT_PAGE_TWO: Final = (
    ("header", GOVERNMENT_HEADER),
    ("indent", "The Office will publish the grant list for fiscal year 2027 in the spring,"),
    ("line", "with the match each grant requires and the acres it protects. Agencies that"),
    ("line", "apply before the end of the year will hear from the Office by March, and no"),
    ("line", "grant will be made for habitat that is already protected by another program."),
    ("gap", "Issued by the Federal Office of Synthetic Wildlife, September 2026."),
)

_BODY_SIZE: Final = 10.0
_LINE_STEP: Final = 14.0
_GAP: Final = 10.0
_FOOTER_Y: Final = 52.0
_PAGE_NUMBER_Y: Final = 40.0
_TOP_Y: Final = 760.0
_FIRST_BODY_Y: Final = 730.0


def lay_out(
    page: Sequence[tuple[str, str]], page_number: int, page_count: int, *, footer: str = RUNNING_FOOTER
) -> tuple[DrawnLine, ...]:
    """Place one page's lines, adding the running footer and the page number at the bottom."""
    lines: list[DrawnLine] = []
    y = _FIRST_BODY_Y
    for kind, text in page:
        if kind in {"masthead", "header"}:
            lines.append(DrawnLine(text, LEFT_MARGIN, _TOP_Y, 8.0))
            continue
        if kind == "title":
            y -= 2 * _GAP
            lines.append(DrawnLine(text, LEFT_MARGIN, y, 16.0))
            y -= 22.0
            continue
        if kind in {"gap", "heading"}:
            y -= _GAP
            lines.append(DrawnLine(text, LEFT_MARGIN, y, 11.0 if kind == "heading" else _BODY_SIZE))
            y -= _LINE_STEP + (_GAP if kind == "gap" else 0)
            continue
        x = PARAGRAPH_INDENT if kind == "indent" else LEFT_MARGIN
        lines.append(DrawnLine(text, x, y, _BODY_SIZE))
        y -= _LINE_STEP
    lines.append(DrawnLine(footer, LEFT_MARGIN, _FOOTER_Y, 8.0))
    lines.append(DrawnLine(f"Page {page_number} of {page_count}", LEFT_MARGIN, _PAGE_NUMBER_Y, 8.0))
    return tuple(lines)


def journal_article_pages() -> tuple[tuple[DrawnLine, ...], ...]:
    """The three pages of the journal article, laid out."""
    pages = (_PAGE_ONE, _PAGE_TWO, _PAGE_THREE)
    return tuple(lay_out(page, number, len(pages)) for number, page in enumerate(pages, start=1))


def journal_article_pdf(*, encrypted: bool = False) -> bytes:
    """The journal article as PDF bytes."""
    return pdf_bytes(journal_article_pages(), encrypted=encrypted)


def government_report_pages() -> tuple[tuple[DrawnLine, ...], ...]:
    """The two pages of the government report, laid out."""
    pages = (_GOVERNMENT_PAGE_ONE, _GOVERNMENT_PAGE_TWO)
    return tuple(
        lay_out(page, number, len(pages), footer=GOVERNMENT_FOOTER)
        for number, page in enumerate(pages, start=1)
    )


def government_report_pdf() -> bytes:
    """The government report as PDF bytes."""
    return pdf_bytes(government_report_pages())


def plain_pages_pdf(page_count: int) -> bytes:
    """`page_count` pages of one sentence each, different on every page: the page-count limit's sample."""
    pages = [
        (DrawnLine(f"Sentence {number} of a long synthetic report.", LEFT_MARGIN, _FIRST_BODY_Y, _BODY_SIZE),)
        for number in range(1, page_count + 1)
    ]
    return pdf_bytes(pages)


def long_compressed_page_pdf(*, keep_compressed_bytes: int | None = None) -> bytes:
    """One page of 50 distinct lines in a FlateDecode stream that expands to about 3,700 bytes.

    What the decompression limit is tested with, and, cut short, a truncated download.
    """
    lines = tuple(
        DrawnLine(
            f"Line {index} of a long page, about topic {index * 7919 % 1000}.",
            LEFT_MARGIN,
            740.0 - 14 * index,
            10.0,
        )
        for index in range(50)
    )
    return pdf_bytes([lines], compressed=True, keep_compressed_bytes=keep_compressed_bytes)


def letters_moved_apart_pdf() -> bytes:
    """ "The economy grew last year.", with "economy" in two pieces that touch: no gap is on the page.

    The letters of "econ" are set 0.4 pt apart. In Helvetica "The econ" is 41.69 pt wide at 10 pt, so with
    its four moves it ends 43.29 pt after the margin, where "omy" (18.89 pt) starts. "grew" starts one space
    (2.78 pt) after "omy" ends.
    """
    econ_ends = LEFT_MARGIN + 43.29
    pieces = (
        MovedText(("The e", -40, "c", -40, "o", -40, "n", -40), LEFT_MARGIN, _FIRST_BODY_Y, _BODY_SIZE),
        MovedText(("omy",), econ_ends, _FIRST_BODY_Y, _BODY_SIZE),
        MovedText(("grew last year.",), econ_ends + 18.89 + 2.78, _FIRST_BODY_Y, _BODY_SIZE),
    )
    return pdf_bytes([pieces])


def letters_moved_together_pdf() -> bytes:
    """ "The economy grew last year.", with "omy" drawn 1.4 pt back towards "econ", as kerning does.

    "grew" follows a move of one space's width to the right.
    """
    line = MovedText(
        ("The econ", 140, "omy", -278, "grew last year."), LEFT_MARGIN, _FIRST_BODY_Y, _BODY_SIZE
    )
    return pdf_bytes([(line,)])


# --------------------------------------------------------------------------------------------
# The writer: PDF 1.4, one standard Type 1 font, uncompressed content streams.
# --------------------------------------------------------------------------------------------


def _pdf_string(text: str) -> bytes:
    """`text` as a PDF literal string in WinAnsiEncoding (cp1252 for every character used here)."""
    encoded = text.encode("cp1252")
    escaped = encoded.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"(" + escaped + b")"


def _show(line: DrawnLine | MovedText) -> bytes:
    if isinstance(line, DrawnLine):
        return _pdf_string(line.text) + b" Tj"
    parts = (_pdf_string(part) if isinstance(part, str) else _number(part) for part in line.parts)
    return b"[" + b" ".join(parts) + b"] TJ"


def _drawn(line: Drawn) -> bytes:
    if isinstance(line, Bar):
        ends = _number(line.x + line.width)
        return b"%s %s m %s %s l S" % (_number(line.x), _number(line.y), ends, _number(line.y))
    if isinstance(line, PlacedWords):
        return b"\n".join(_placed_words(line))
    if isinstance(line, PiecedLine):
        pieces = b"BT " + b" ".join(_pieces(line)) + b" ET"
        turned = b"0 1 -1 0 %d 0 cm " % PAGE_WIDTH if line.turned else b""
        return b"q " + turned + pieces + b" Q"  # a rise still set at the line's end goes no further
    placed = b"BT /F1 %s Tf %s %s Td " % (_number(line.size), _number(line.x), _number(line.y))
    return placed + _show(line) + b" ET"


def _pieces(line: PiecedLine) -> Iterator[bytes]:
    """Each piece's type size, its place, and its text. A `Td` moves from where the last one led."""
    yield b"/F1 %s Tf %s %s Td" % (_number(line.size), _number(line.x), _number(line.y))
    moved_to, pen, up, size = line.x, line.x, 0.0, line.size
    for part in line.parts:
        piece = part if isinstance(part, SetOff) else SetOff(part, up=0.0, size=line.size)
        if piece.size != size:
            yield b"/F1 %s Tf" % _number(piece.size)
        pen += piece.gap
        if line.by_rise and piece.up != up:
            yield b"%s Ts" % _number(piece.up)
        if (not line.by_rise and piece.up != up) or piece.gap:
            yield b"%s %s Td" % (_number(pen - moved_to), _number(0.0 if line.by_rise else piece.up - up))
            moved_to = pen
        yield _pdf_string(piece.text) + b" Tj"
        pen, up, size = pen + width_of(piece.text, piece.size), piece.up, piece.size


def _placed_words(line: PlacedWords) -> Iterator[bytes]:
    """Each piece in a text object of its own, whose type is set after its place, at size 1 and scaled."""
    pen = line.x
    for part in line.parts:
        if isinstance(part, float | int):
            pen += part * line.size
            continue
        piece = part if isinstance(part, SetOff) else SetOff(part, up=0.0, size=line.size)
        size = _number(piece.size)
        place = b"%s 0 0 %s %s %s Tm" % (size, size, _number(pen), _number(line.y + piece.up))
        yield b"q BT " + place + b" /F1 1 Tf " + _pdf_string(piece.text) + b" Tj ET Q"
        pen += width_of(piece.text, piece.size)


def _content_stream(lines: Sequence[Drawn]) -> bytes:
    return b"\n".join(map(_drawn, lines)) + b"\n"


def _number(value: float) -> bytes:
    return (f"{value:.2f}".rstrip("0").rstrip(".")).encode("ascii")


_PLAIN_FONT: Final = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"


def font_with_widths(*, fixed_width: bool = False, encoding: bytes = b"/WinAnsiEncoding") -> bytes:
    """Helvetica with its letters' widths in the file. It has none for a space."""
    known = {letter.encode("cp1252")[0]: width for letter, width in (_HELVETICA | _HELVETICA_SIGNS).items()}
    widths = b" ".join(b"%d" % (known.get(code, 0) if code > 32 else 0) for code in range(32, 256))
    flags = 33 if fixed_width else 32
    return (
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding %s /FirstChar 32 /LastChar 255"
        b" /Widths [%s] /FontDescriptor << /Type /FontDescriptor /FontName /Helvetica /Flags %d >> >>"
    ) % (encoding, widths, flags)


def with_joined_letters(pdf: bytes) -> bytes:
    """`pdf` with its font storing "fi" as one character where the text has "{", and "ffi" where "|"."""
    plain = b"/Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding"
    joined = b"/Subtype /Type1 /BaseFont /Helvetica /Encoding<</Differences[123/fi/ffi]>>"
    return pdf.replace(plain, joined.ljust(len(plain)))  # the file's table of places counts its bytes


def pdf_bytes(
    pages: Sequence[Sequence[Drawn]],
    *,
    encrypted: bool = False,
    compressed: bool = False,
    keep_compressed_bytes: int | None = None,
    font: bytes = _PLAIN_FONT,
) -> bytes:
    """A PDF drawing each page's lines, deterministic for the same input.

    `compressed` writes each content stream with FlateDecode; `keep_compressed_bytes` then cuts each
    compressed stream to that many bytes, which is how a truncated download is simulated.
    """
    objects: list[bytes] = []
    font_id = 3
    first_page_id = 4
    page_ids = [first_page_id + 2 * index for index in range(len(pages))]
    objects.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = b" ".join(b"%d 0 R" % page_id for page_id in page_ids)
    objects.append(b"<< /Type /Pages /Kids [" + kids + b"] /Count %d >>" % len(pages))
    objects.append(font)
    for page_id, lines in zip(page_ids, pages, strict=True):
        objects.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] " % (PAGE_WIDTH, PAGE_HEIGHT)
            + b"/Resources << /Font << /F1 %d 0 R >> >> /Contents %d 0 R >>" % (font_id, page_id + 1)
        )
        stream = _content_stream(lines)
        if not compressed:
            objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"endstream")
            continue
        packed = zlib.compress(stream, 9)[:keep_compressed_bytes]
        objects.append(
            b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(packed) + packed + b"\nendstream"
        )
    encrypt_id = None
    if encrypted:
        objects.append(
            b"<< /Filter /Standard /V 1 /R 2 /P -3904 /O <"
            + b"28BF4E5E4E758A41" * 4
            + b"> /U <"
            + b"C4F4A9B2E7D5E5A6" * 4
            + b"> >>"
        )
        encrypt_id = len(objects)

    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += b"%d 0 obj\n" % number + body + b"\nendobj\n"
    xref_offset = len(output)
    output += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for offset in offsets:
        output += b"%010d 00000 n \n" % offset
    trailer = b"<< /Size %d /Root 1 0 R" % (len(objects) + 1)
    if encrypt_id is not None:
        trailer += (
            b" /Encrypt %d 0 R /ID [<00112233445566778899AABBCCDDEEFF> <00112233445566778899AABBCCDDEEFF>]"
            % (encrypt_id)
        )
    output += b"trailer\n" + trailer + b" >>\nstartxref\n%d\n%%%%EOF\n" % xref_offset
    return bytes(output)


def main() -> None:
    for path, body in (
        (JOURNAL_ARTICLE_FILE, journal_article_pdf()),
        (GOVERNMENT_REPORT_FILE, government_report_pdf()),
    ):
        path.write_bytes(body)
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
