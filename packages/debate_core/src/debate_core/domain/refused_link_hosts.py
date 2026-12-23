"""The hosts a student's link may never lead to, by name (ADR-0021 (4), `v1-e42-t02`).

A student's link is fetched by the cut worker (E42). ADR-0021 refuses a few public hosts by name:
the caselists and OpenEv, whose files the platform holds under their own policy and never cuts as
articles; Tabroom, whose pages name students; and the team's own sites.

:data:`REFUSED_LINK_HOSTS` is that list, once, for both places that check it: the article fetcher
at every hop, through `http.refused_hosts` in the worker's settings, and the tub when a link is
submitted (`v1-e42-t03`). The CLI's settings name no host, so nothing the coach fetches changes.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Final

__all__ = ["REFUSED_LINK_HOSTS", "is_refused_link_host"]

REFUSED_LINK_HOSTS: Final = (
    "opencaselist.com",
    "opencaselist.paperlessdebate.com",
    "debatecoaches.org",
    "tabroom.com",
    "wfbdebate.com",
    "wfbdebate.org",
)
"""Each refused host, with every subdomain of it: OpenCaselist (its site, API and OpenEv pages), its
older address, the NDCA's site with its older caselist and OpenEv addresses, Tabroom, and the team's."""


def _labels(host: str) -> list[str]:
    return host.strip().rstrip(".").casefold().split(".")


def is_refused_link_host(host: str, refused: Iterable[str] = REFUSED_LINK_HOSTS) -> bool:
    """Whether `host` is one of `refused` or a subdomain of one.

    Whole labels are compared, ignoring case and a trailing dot, so `api.tabroom.com.` is refused with
    `tabroom.com` and `nottabroom.com` is not.
    """
    labels = _labels(host)
    return any(labels[-len(named) :] == named for named in map(_labels, refused))
