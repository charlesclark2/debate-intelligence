"""A rendered card's .docx with another cite, and every other byte of it as it was (`v1-e42-t27`).

A web cut's Word file is written by the worker, before the person who asked for it has typed in what its
cite lacks. The tub may read that file and may not write one, and its image does not hold the format profile
the file was rendered in. So the finished file is the worker's own, with its cite's text changed when it is
asked for: :func:`with_cite` rewrites the text of the two runs of the cite's paragraph and copies all the
rest. The card's words, their underlining, highlighting and sizes, the styles and the embedded manifest are
the same bytes.

**Where the cite is.** :func:`~debate_core.evidence.docx_renderer.render_cards_docx` writes a card with no
banner as its tag, its cite and its evidence, a paragraph each, and the cite as two runs: the short cite,
and the rest. A document of any other shape, or whose cite does not have the marks the caller says it has,
is refused with :class:`CiteNotReplaced`, and nothing is given.

**The manifest is not touched.** It still says that the card is UNVERIFIED and that nothing confirmed the
parts that were missing: their fields are empty, with the source `missing`. What a person typed is in the
cite's text alone, which says so itself.

This module uses only the standard library, so `debate_core.application` can call it without reaching a
document library, as with :mod:`debate_core.evidence.docx_manifest_part`.
"""

from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Sequence
from typing import Final
from xml.sax.saxutils import escape, unescape

from debate_core.evidence.card_rendering import CiteText

__all__ = ["CiteNotReplaced", "with_cite"]

_DOCUMENT_PART: Final = "word/document.xml"
_MAXIMUM_PART_BYTES: Final = 64 * 1024 * 1024
"""The largest document part this opens, uncompressed: far above any one card's."""

_PARAGRAPH: Final = re.compile(r"<w:p>.*?</w:p>", re.DOTALL)
_RUN: Final = re.compile(r"(<w:r>(?:<w:rPr>.*?</w:rPr>)?)(.*?)(</w:r>)", re.DOTALL)
_TEXT: Final = re.compile(r"<w:t(?: [^>]*)?>(.*?)</w:t>", re.DOTALL)
_CITE_PLACE: Final = 1
"""The cite is the paragraph after the tag, which is the document's first."""


class CiteNotReplaced(ValueError):
    """The document is not one card with the marks its cite was expected to have. Its message quotes
    nothing."""


def with_cite(document: bytes, cite: CiteText, *, marks: Sequence[str]) -> bytes:
    """`document`, a .docx of one card whose cite has every one of `marks`, with `cite` in its place.

    The same arguments give the same bytes. Raises :class:`CiteNotReplaced`."""
    try:
        package = zipfile.ZipFile(io.BytesIO(document))
    except zipfile.BadZipFile:
        raise CiteNotReplaced("the document is not a zip package") from None
    buffer = io.BytesIO()
    with package, zipfile.ZipFile(buffer, "w") as target:
        members = package.infolist()
        if [member.filename for member in members].count(_DOCUMENT_PART) != 1:
            raise CiteNotReplaced("the document has not one main part")
        for member in members:
            if member.filename != _DOCUMENT_PART:
                target.writestr(member, package.read(member))
                continue
            if member.file_size > _MAXIMUM_PART_BYTES:
                raise CiteNotReplaced("the document's main part is larger than a card's")
            text = package.read(member).decode("utf-8")
            target.writestr(member, _replaced(text, cite, marks).encode("utf-8"))
    return buffer.getvalue()


def _replaced(xml: str, cite: CiteText, marks: Sequence[str]) -> str:
    paragraphs = list(_PARAGRAPH.finditer(xml))
    if len(paragraphs) <= _CITE_PLACE:
        raise CiteNotReplaced("the document has no paragraph for a cite")
    place = paragraphs[_CITE_PLACE]
    said = "".join(unescape(text) for text in _TEXT.findall(place[0]))
    if len(_RUN.findall(place[0])) != 2 or not all(mark in said for mark in marks):
        raise CiteNotReplaced("the document's cite is not one with the marks it was expected to have")
    texts = iter((cite.short_cite, cite.cite_line))
    finished = _RUN.sub(lambda run: f"{run[1]}{_element(next(texts))}{run[3]}", place[0])
    return f"{xml[: place.start()]}{finished}{xml[place.end() :]}"


def _element(text: str) -> str:
    return f'<w:t xml:space="preserve">{escape(text)}</w:t>'
