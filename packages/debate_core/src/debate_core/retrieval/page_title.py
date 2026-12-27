"""Whether a line of a page is its title (v1-e09-t42; its own module since v1-e09-t71)."""

from __future__ import annotations

import unicodedata
from collections.abc import Sequence

__all__ = ["folded", "is_the_title", "letters", "title_forms"]


def folded(text: str) -> str:
    """`text` without accents, in one case, its apostrophes alike."""
    without = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return "".join(c for c in without if not unicodedata.combining(c)).casefold()


def letters(text: str) -> str:
    return "".join(c for c in folded(text) if c.isalnum())


def title_forms(title: str) -> tuple[str, ...]:
    """`title`, and without the site's name metadata often adds ("Silt Rises | Harbor News")."""
    return title, *(title.rpartition(mark)[0] for mark in (" | ", " - ", " – ", " — ") if mark in title)


def is_the_title(line: str, forms: Sequence[str]) -> bool:
    return any(line == form or (len(form) >= 20 and line.startswith(form[:60])) for form in forms if form)
