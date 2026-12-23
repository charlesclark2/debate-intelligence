"""The CRS catalog refresh, as the CLI sees it: what `debate-research crs refresh` runs (v1-e07-t12).

The refresh itself is the Congress.gov adapter's
(:class:`~debate_core.integrations.discovery.crs_reports.CrsCatalogRefresh`), built by the composition
root; a delivery package reaches it through :class:`CrsCatalogRefreshing` and reads its
:class:`CatalogRefreshSummary`, so no command imports an adapter.

With `--details "<words>"` it also reads the details of the reports a search for those words matches
(v1-e07-t36, the PM's rulings of 2026-12-22): the API takes 10 seconds and more over an address the first
time it is asked, longer than a search can wait, so they are read ahead here and kept.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Final, Protocol

from debate_core.application.errors import DomainError

__all__ = [
    "MAX_DETAILS",
    "CatalogRefreshSummary",
    "CrsCatalogRefreshing",
    "DetailsProgress",
    "DetailsSummary",
    "TooManyReportsMatch",
]

MAX_DETAILS: Final = 200
"""The most reports one `--details` reads; words that match more are to be made narrower."""


class TooManyReportsMatch(DomainError):
    """The words match more reports than one run reads the details of, so it read none."""

    def __init__(self, words: str, matched: int) -> None:
        self.words = words
        self.matched = matched
        super().__init__(
            f'"{words}" matches {matched} reports, and at most {MAX_DETAILS} are read at once; '
            "give narrower words"
        )


@dataclass(frozen=True, slots=True)
class CatalogRefreshSummary:
    """What one refresh read and kept."""

    full: bool
    """Whether it listed everything (no catalog before) or only the updates since the catalog's date."""
    pages: int
    listed: int
    """Usable products read."""
    added: int
    changed: int
    reports: int
    """Products in the catalog after it."""
    updated_through: datetime | None
    """The newest update date read: where the next search's or refresh's update starts."""


@dataclass(frozen=True, slots=True)
class DetailsProgress:
    """How far reading the details has come: once before the first is asked, then after each."""

    matched: int
    """How many reports the words match, each of which is read."""
    already_held: int
    """How many of them had a saved detail before; those are read again."""
    read: int = 0
    failed: int = 0
    report: str | None = None
    """The report just read or failed; `None` before the first."""
    problem: str | None = None
    """Why it failed; `None` when it was read."""


@dataclass(frozen=True, slots=True)
class DetailsSummary:
    """What reading the details for some words came to."""

    words: str
    matched: int
    already_held: int
    read: int
    failed: tuple[str, ...]
    """The reports whose details could not be read; a detail held before is still held."""


class CrsCatalogRefreshing(Protocol):
    """Fills the CRS catalog, or catches it up; owns its HTTP client until :meth:`aclose`."""

    async def refresh(self) -> CatalogRefreshSummary: ...

    async def read_details(
        self, words: str, on_progress: Callable[[DetailsProgress], None]
    ) -> DetailsSummary: ...

    async def aclose(self) -> None: ...
