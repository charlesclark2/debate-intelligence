"""Whether an address is a writer's own page (v1-e09-t72; its own module since v1-e09-t91).

:func:`folder_of` says which folder of the site a person's page is in, when an address is that person's page:
it is on the same site, and ends in the surname. :data:`WRITERS` are folders for writers alone, and
:data:`ANYBODY` those that hold a site's other people too.
"""

from __future__ import annotations

import re
from typing import Final
from urllib.parse import unquote, urljoin, urlsplit

from debate_core.retrieval.page_title import letters
from debate_core.retrieval.page_tree import Element
from debate_core.retrieval.person_names import name_words
from debate_core.retrieval.public_suffix import registrable_domain

__all__ = ["ANYBODY", "WRITERS", "folder_of", "links_to_its_writer", "on_the_same_site"]

WRITERS: Final = frozenset(
    ("author", "authors", "by", "contributor", "contributors", "writer", "writers", "staff", "columnist")
    + ("columnists", "reporter", "reporters", "bio", "bios", "expert", "experts")
)
ANYBODY: Final = frozenset(("people", "person", "persons", "profile", "profiles", "team"))


def _site(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    return registrable_domain(host) or host


def on_the_same_site(first: str, second: str) -> bool:
    """Whether two addresses are on one site: the same registrable domain."""
    return bool(_site(first)) and _site(first) == _site(second)


def folder_of(address: str, name: str, url: str) -> str | None:
    """The folder of writers, else of anybody, that `address` is in, when it is `name`'s page on this site."""
    linked = urljoin(url, address)
    if not address or not on_the_same_site(linked, url):
        return None
    *folders, page = [part for part in unquote(urlsplit(linked).path).split("/") if part] or [""]
    surname = letters(name_words(name)[-1])
    if not letters(re.sub(r"\.\w{2,5}$", "", page)).endswith(surname):
        return None
    kinds = [folder.lower() for folder in folders]
    return next((kind for known in (WRITERS, ANYBODY) for kind in kinds if kind in known), None)


def links_to_its_writer(link: Element, name: str, url: str) -> bool:
    """Whether `link`, on the page retrieved from `url`, opens the page of the writer called `name`: one in
    a folder for writers alone."""
    return folder_of(link.get("href"), name, url) in WRITERS
