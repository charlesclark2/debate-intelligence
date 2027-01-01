"""The rules of the search pilot's landscape pages (`v1-e39-t17`, data-use policy 1.16, E39 gate item 11).

The pilot shows the newest published landscape bundle of each caselist, `report.md` and its per-school
view `schools.md`, to signed-in members. What is decided here holds whatever renders the pages:

* **Which pages there are** (:class:`LandscapePage`): the caselists, a caselist's report front page,
  one page per `#` part of it and one per argument (`v1-e39-t43`), its school view's front page, and
  one page per school, per team (`v1-e32-t57`: each `####` heading inside a school, the PM's ruling
  of 2026-11-07) and per position, or several for one past :data:`POSITION_PAGE_LIMIT`
  (`v1-e32-t71`; the PM's layout ruling of 2026-10-25, and the parts from the review of 2026-10-26,
  when one report page had reached 92% of ADR-0019's 150 KB). The page kind is all an audit record
  says of where a member was, never which part, argument, school or position.
* **Which bundle is the newest** (:func:`bundle_file`): a bundle is
  `reports/landscape/<caselist>/<snapshot>/<file>`, and `v1-e32-t03`'s run uploads `report.md` last,
  so a snapshot holding it is complete. The newest such snapshot is the one shown; a school view that
  a removal (`v1-e32-t13`) deleted from it is gone, and no older snapshot's is shown instead.
* **A heading's anchor** (:func:`heading_anchor`, :class:`Anchors`): GitHub's rule, as the report's own
  contents list writes it (:mod:`debate_core.arguments.landscape.render`), with `-2`, `-3` for a
  repeat on one page. A school's page is addressed by its heading's anchor, a position's and an
  argument's by the position's id.
* **Where a link may go** (:func:`landscape_link`): to a heading on the same page, or, in the school
  view only, to a team's openCaselist page that
  :func:`~debate_core.domain.search_source_links.team_page_url` would build itself from the bundle's
  own caselist and the school and team code in the link's path (policy 1.14). Anything else is text.
"""

from __future__ import annotations

import re
from collections.abc import Container
from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum
from typing import Final

from debate_core.domain.caselist import CASELIST_SLUG_PATTERN
from debate_core.domain.landscape import POSITION_ID_PATTERN
from debate_core.domain.search_source_links import OPENCASELIST_ORIGIN, team_page_url

__all__ = [
    "LANDSCAPE_HOLD",
    "PAGE_BUDGET",
    "PAGE_FRAME_ALLOWANCE",
    "POSITION_PAGE_LIMIT",
    "LANDSCAPE_PREFIX",
    "REPORT_FILE",
    "SCHOOL_VIEW_FILE",
    "Anchors",
    "BundleFile",
    "LandscapeLink",
    "LandscapePage",
    "PageSize",
    "LandscapePageSizes",
    "bundle_file",
    "heading_anchor",
    "is_position_id",
    "landscape_link",
]

LANDSCAPE_HOLD: Final = timedelta(minutes=5)
"""The longest a function holds a bundle before reading the bucket again (gate item 11)."""

LANDSCAPE_PREFIX: Final = "reports/landscape/"
"""Where the bundles are, as `debate_core.application.landscape_bundle_files.REPORTS_PREFIX` says."""

PAGE_BUDGET: Final = 150 * 1024
"""ADR-0019 (b) 1: a page, its script and its stylesheet, at most 153,600 bytes sent."""

POSITION_PAGE_LIMIT: Final = PAGE_BUDGET * 3 // 4
"""115,200 bytes: the budget less the quarter the landscape pages keep free (the PM's review of
2026-10-26). A position whose page would send more, its frame allowance included, is cut into several
pages (`v1-e32-t71`), each at or under it."""

PAGE_FRAME_ALLOWANCE: Final = 28 * 1024
"""What a landscape page sends besides its body, allowed for: the site's header and the page's own
chrome, with its headings, then the pilot's script and stylesheet (`v1-e32-t57`, the PM's ruling of
2026-11-07, Q4). 26,611 bytes on the synthetic page measured that day; a `debate_api` test holds every
page kind, with a long heading, at or under it, and fails first when the assets outgrow it."""

REPORT_FILE: Final = "report.md"
SCHOOL_VIEW_FILE: Final = "schools.md"

_CASELIST: Final = re.compile(CASELIST_SLUG_PATTERN)
_POSITION_ID: Final = re.compile(POSITION_ID_PATTERN)
_SNAPSHOT: Final = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
_NOT_IN_ANCHOR: Final = re.compile(r"[^\w\- ]")
_FRAGMENT: Final = re.compile(r"^#([\w-]+)$")
_TEAM_PAGE_PREFIX: Final = f"{OPENCASELIST_ORIGIN}/"
_UNNAMED_ANCHOR: Final = "section"


class LandscapePage(StrEnum):
    """Which landscape page a member opened: all an audit record says of where they were."""

    CASELISTS = "caselists"
    REPORT = "report"
    REPORT_PART = "report-part"
    REPORT_ARGUMENT = "report-argument"
    """One argument of the report, under the part that lists it (`v1-e39-t43`)."""
    SCHOOL_VIEW = "school-view"
    SCHOOL = "school"
    TEAM = "team"
    """One team's rounds, under its school (`v1-e32-t57`)."""
    POSITION = "position"
    """A position's page, or any one of its pages when it has several (`v1-e32-t71`)."""


@dataclass(frozen=True, slots=True)
class PageSize:
    """One page of a bundle as the report measures it (`v1-e32-t57`): its body's bytes and the frame."""

    kind: LandscapePage
    page: str
    """A school, a team code, a part's heading or a position id; empty for the view's front page. One of a
    position's several pages also says which: `invented-da, page 2 of 3` (`v1-e32-t71`)."""
    body_bytes: int
    school: str | None = None
    """A team's school; `None` for any other page."""

    @property
    def bytes(self) -> int:
        """What the page sends with its script and stylesheet, at most: its body and the frame allowance."""
        return self.body_bytes + PAGE_FRAME_ALLOWANCE


@dataclass(frozen=True, slots=True)
class LandscapePageSizes:
    """Every page the pilot cuts from a bundle's `schools.md` (`v1-e32-t57`), and each list and argument it
    cuts from `report.md` (`v1-e39-t43`), measured against the budget.

    A page is over the budget when it would send the budget's bytes or more: the budget test holds a page
    under it. The report names those and goes on (the PM's ruling of 2026-11-07, Q2).
    """

    pages: tuple[PageSize, ...] = ()
    budget: int = PAGE_BUDGET

    @property
    def over_budget(self) -> tuple[PageSize, ...]:
        return tuple(page for page in self.pages if page.bytes >= self.budget)

    @property
    def largest(self) -> PageSize | None:
        return max(self.pages, key=lambda page: page.bytes, default=None)

    @property
    def largest_position(self) -> PageSize | None:
        """Recorded each week, so the position pages' growth is on record (the PM's ruling, Q3)."""
        positions = [page for page in self.pages if page.kind is LandscapePage.POSITION]
        return max(positions, key=lambda page: page.bytes, default=None)


@dataclass(frozen=True, slots=True)
class BundleFile:
    """One file of a published bundle, read from its key."""

    caselist: str
    snapshot: date
    name: str


def bundle_file(key: str) -> BundleFile | None:
    """`reports/landscape/<caselist>/<snapshot>/<file>` read apart, or `None` for any other key."""
    if not key.startswith(LANDSCAPE_PREFIX):
        return None
    parts = key.removeprefix(LANDSCAPE_PREFIX).split("/")
    if len(parts) != 3:
        return None
    caselist, snapshot, name = parts
    if _CASELIST.match(caselist) is None or _SNAPSHOT.match(snapshot) is None or not name:
        return None
    try:
        return BundleFile(caselist=caselist, snapshot=date.fromisoformat(snapshot), name=name)
    except ValueError:
        return None


def heading_anchor(text: str) -> str:
    """A heading's anchor as GitHub writes it: lower case, punctuation dropped, spaces as hyphens."""
    return _NOT_IN_ANCHOR.sub("", text.strip().lower()).replace(" ", "-") or _UNNAMED_ANCHOR


class Anchors:
    """The anchors of one page: a heading's own, then `-2`, `-3` for each repeat (the PM's ruling)."""

    def __init__(self) -> None:
        self._taken: set[str] = set()

    def add(self, text: str) -> str:
        base = heading_anchor(text)
        anchor, repeat = base, 1
        while anchor in self._taken:
            repeat += 1
            anchor = f"{base}-{repeat}"
        self._taken.add(anchor)
        return anchor

    def __contains__(self, anchor: object) -> bool:
        return anchor in self._taken


def is_position_id(text: str) -> bool:
    """Whether `text` is a taxonomy position id, the only thing a position page is addressed by."""
    return _POSITION_ID.match(text) is not None


class LandscapeLink(StrEnum):
    """What a link in a bundle may be. Any other link is shown as its text."""

    SAME_PAGE = "same-page"
    """A heading on the page it is on."""
    TEAM_PAGE = "team-page"
    """A team's openCaselist page, in the school view, opened in a new tab with no opener or referrer."""
    TEAM_ROUNDS = "team-rounds"
    """On a school's page, the heading of one of that school's teams, which is the team's own page
    (`v1-e32-t57`): the link goes to that page instead."""


def landscape_link(
    href: str,
    *,
    caselist: str,
    anchors: Anchors,
    team_pages: bool,
    team_rounds: Container[str] = frozenset(),
) -> LandscapeLink | None:
    """What the link to `href` may be on a page of `caselist`'s bundle, or `None` to show it as text.

    A team page is allowed only where `team_pages` is (the school view), and only when the rule that
    builds one gives back exactly `href` from the bundle's own caselist and the link's school and team
    code: another caselist, another origin, a query, a fragment or an extra segment gives `None`. A
    fragment naming one of `team_rounds`, the anchors in the file of this school's team headings, is the
    team's page.
    """
    fragment = _FRAGMENT.match(href)
    if fragment is not None:
        if fragment.group(1) in team_rounds:
            return LandscapeLink.TEAM_ROUNDS
        return LandscapeLink.SAME_PAGE if fragment.group(1) in anchors else None
    if not team_pages or not href.startswith(_TEAM_PAGE_PREFIX):
        return None
    # Rebuilt from the bundle's own caselist, so a link on another caselist never equals it.
    parts = href.removeprefix(_TEAM_PAGE_PREFIX).split("/")
    if len(parts) != 3:
        return None
    return LandscapeLink.TEAM_PAGE if team_page_url(caselist, parts[1], parts[2]) == href else None
