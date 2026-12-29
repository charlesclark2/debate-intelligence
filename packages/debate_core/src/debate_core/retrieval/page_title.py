"""Whether a line of a page is its title (v1-e09-t42; its own module since v1-e09-t71)."""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

__all__ = ["folded", "is_the_title", "letters", "the_title_line", "title_forms", "without_accents"]


def without_accents(text: str) -> str:
    """`text` without accents, its apostrophes alike."""
    without = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(c for c in without if not unicodedata.combining(c))


def folded(text: str) -> str:
    """:func:`without_accents`, in one case."""
    return without_accents(text).casefold()


def letters(text: str) -> str:
    return "".join(c for c in folded(text) if c.isalnum())


def title_forms(title: str) -> tuple[str, ...]:
    """`title`, and without the site's name metadata often adds ("Silt Rises | Harbor News")."""
    return title, *(title.rpartition(mark)[0] for mark in (" | ", " - ", " – ", " — ") if mark in title)


def is_the_title(line: str, forms: Sequence[str]) -> bool:
    return any(line == form or (len(form) >= 20 and line.startswith(form[:60])) for form in forms if form)


def the_title_line(blocks: Sequence[str], title: str | None) -> int | None:
    """Which of `blocks` is the title: the last place the first half of the page sets it as a line."""
    wanted = [letters(part) for part in title_forms(title or "")]
    if not any(wanted):
        return None
    longest = len(title or "") + 80
    places = [
        index
        for index, block in enumerate(blocks[: max(len(blocks) // 2, 40)])
        if len(block) <= longest and is_the_title(letters(block), wanted)
    ]
    return places[-1] if places else None
