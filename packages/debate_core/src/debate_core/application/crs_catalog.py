"""The CRS catalog refresh, as the CLI sees it: what `debate-research crs refresh` runs (v1-e07-t12).

The refresh itself is the Congress.gov adapter's
(:class:`~debate_core.integrations.discovery.crs_reports.CrsCatalogRefresh`), built by the composition
root; a delivery package reaches it through :class:`CrsCatalogRefreshing` and reads its
:class:`CatalogRefreshSummary`, so no command imports an adapter.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

__all__ = ["CatalogRefreshSummary", "CrsCatalogRefreshing"]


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


class CrsCatalogRefreshing(Protocol):
    """Fills the CRS catalog, or catches it up; owns its HTTP client until :meth:`aclose`."""

    async def refresh(self) -> CatalogRefreshSummary: ...

    async def aclose(self) -> None: ...
