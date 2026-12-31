#!/usr/bin/env python3
"""Asks for the free copies that six saved finds already name, and prints counts alone (v1-e43-t05).

    .venv/bin/python scripts/count_free_copies.py --dry-run
    .venv/bin/python scripts/count_free_copies.py --execute

`--dry-run` prints how many copies it would ask for, and sends nothing. `--execute` asks for them. The coach
runs it, once the PM has read this file. No session and no test runs it live.

**Group A** is the copies at another address whose main page a find tried and could not read: 19 on
2026-12-30. If the store and the reports no longer give 19, it says how many they give and stops. **Group B**
is every other copy at another address among those finds' first 20 results. An address in both is in A alone.
Only copies are asked for, never a main page.

**Not asked (the PM's ruling 3).** After a block or a robots rule, a copy is asked for only at another site.
When the site that refused isn't known, because the main link only leads on to it, the copy isn't asked for.
Neither is one already recorded as closed. Each stays in its group's count. A copy that leads back to the site
that refused ends there, before that site is asked.

**Every request goes through the product's fetcher:** public addresses, refused hosts, robots rules, the wait
between two requests to a host, size, redirects and the access check. Each copy gets one try and 60 seconds.

**Read** means that the product's own rules found a whole article: an accessible page that is not a short one
(`is_short_page`). **The right article** also shows the article's title, as `is_the_title` compares it with
the text's own lines and with the titles the cite reader finds.

**The dev store is only read.** Its file is copied to a temporary folder, and the copy is opened there. The
fetcher's records and pages go to that folder too. It is deleted at the end, also after a stop or an error. So
a site that refuses here is not marked closed in the store.

**What it prints is counts.** An error prints its kind and a line number of this file, and none of its words.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import shutil
import signal
import sqlite3
import sys
import tempfile
import warnings
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final, Protocol
from urllib.parse import urlsplit

from debate_cli import package_version
from debate_core.application.article_fetch import ArticleFetch
from debate_core.application.article_service import ArticleService, InvalidSourceUrl
from debate_core.application.batch_cut_service import (
    KNOWN_INACCESSIBLE,
    BatchEntry,
    BatchEntryStatus,
    is_short_page,
)
from debate_core.application.federated_dedupe import MergedCandidate, merge_candidates
from debate_core.application.find_stages import ArticleStage, stage_of, why_no_usable_answer
from debate_core.application.settings import ArticleSettings, HttpSettings, load_settings
from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import AccessStatus, new_id
from debate_core.domain.discovery import ProviderStatus
from debate_core.domain.refused_link_hosts import REFUSED_LINK_HOSTS
from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.http_fetcher import HttpArticleFetcher
from debate_core.integrations.local import FsSnapshotStore, SqliteArticleRepository, SqliteDatabase
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.integrations.page_pdf import SHORT_TEXT_CHARACTERS
from debate_core.integrations.pdf_extractor import PdfExtractor
from debate_core.retrieval import InvalidUrlError, canonicalize_url, registrable_domain
from debate_core.retrieval.citation_harvest import combine_candidates, harvest_page
from debate_core.retrieval.extraction import ContentTypeDispatcher, DocumentKind, document_kind_of
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.page_title import is_the_title, letters, the_title_line, title_forms

FINDS: Final[Mapping[str, bool]] = {
    "01M9VT6BNQECJV7V30GSK9XZKW": True,
    "01MA376WSCZXV4D8NXXJNBS8YY": False,
    "01MAGZ2MWQKVG7PJ556CHGX79X": True,
    "01MAGZ3JVEEECFR95DGY7SERFX": True,
    "01MAGZ4J31W5H0EHJBNSBC4MCS": True,
    "01MB2WEYX5P2R9QN5EY8C7KF44": True,
}
"""The six finds by the store's own ids, and whether each has a saved report. The one with none is read from
what the store recorded of its results in the hour after its search."""

COPIES_IN_A: Final = 19
SECONDS_FOR_A_COPY: Final = 60.0
AT_ONCE: Final = 4
"""How many copies are asked for at the same time. The fetcher still waits between two requests to a host."""

REPORT_FOLDERS: Final = (Path("~/Documents/debate/cuts"), Path("~/Desktop"))
LEADS_ON: Final = frozenset({"doi.org", "handle.net"})
"""Sites whose links only lead on to another one, so a refusal behind such a link names no site."""
NAMED_BY_THE_BUILD: Final = frozenset({"openalex", "crossref"})
"""The sources whose copies the build would use (the PM's ruling 7)."""

SITE_NOT_KNOWN: Final = "the site that refused isn't known"
SAME_SITE: Final = "it is on the site that refused"
KNOWN_CLOSED: Final = "it is already recorded as closed"
NOT_A_LINK: Final = "it is not a link that can be asked for"


class Stop(Exception):
    """Ends the script with words that hold nothing private."""


class Fetcher(Protocol):
    """What :class:`HttpArticleFetcher` gives this script. A test gives a fake one."""

    async def fetch_once(self, url: str) -> FetchResult: ...

    async def aclose(self) -> None: ...


type MakeFetcher = Callable[[HttpSettings], Fetcher]


@dataclass(frozen=True, slots=True)
class Copy:
    """A free copy a find names. Its `repr` leaves out what is private."""

    group: str
    address: str
    key: str
    title: str
    source: str
    not_asked: str | None
    refused_site: str | None
    """The site that refused the main page, which the copy may not lead back to."""

    def __repr__(self) -> str:
        return f"Copy(group={self.group!r})"


@dataclass(frozen=True, slots=True)
class Ended:
    """What became of one copy that was asked for."""

    right: bool = False
    pdf: bool = False
    read: bool = False
    how: str = ""
    """How it ended, when it is not the right article."""


# ------------------------------------------------------------------------------------------------
# The copies the finds name
# ------------------------------------------------------------------------------------------------


def copies_named(store: Path, reports: Mapping[str, Any], finds: Mapping[str, bool]) -> list[Copy]:
    """Both groups' copies, each address once and A's first. `store` is a copy of the dev store's file."""
    connection = sqlite3.connect(store)
    try:
        if connection.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise Stop("the store was being written to while it was copied; run this again")
        articles = {
            article["article_id"]: article
            for (document,) in connection.execute("SELECT document FROM articles")
            for article in [json.loads(document)]
        }
        found: list[Copy] = []
        for find, has_report in finds.items():
            if has_report and find not in reports:
                raise Stop("a find's saved report is missing from the report folders")
            found += _copies_of(connection, find, reports.get(find) if has_report else None, articles)
    finally:
        connection.close()
    once: dict[str, Copy] = {}
    for copy in sorted(found, key=lambda copy: copy.group):
        once.setdefault(copy.key, copy)
    return list(once.values())


def _copies_of(
    connection: sqlite3.Connection, find: str, report: Any, articles: Mapping[str, Any]
) -> list[Copy]:
    statuses = [
        ProviderStatus.model_validate_json(document)
        for (document,) in connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (find,)
        )
    ]
    first_20 = [
        articles[article_id]
        for (article_id,) in connection.execute(
            'SELECT article_id FROM search_results WHERE search_id = ? AND "rank" <= 20', (find,)
        )
        if article_id in articles
    ]
    if report is not None:
        tried = {_key(entry["url"]): entry["access_status"] for entry in report["entries"]}
    else:
        search = connection.execute("SELECT document FROM searches WHERE search_id = ?", (find,)).fetchone()
        if search is None:
            raise Stop("the store no longer holds one of the finds")
        began = datetime.fromisoformat(json.loads(search[0])["created_at"])
        tried = _tried_in_the_hour_after(began, first_20)
    by_address = {article["canonical_url"]: article for article in articles.values()}
    addresses = {article["canonical_url"] for article in first_20}
    dois = {article["identifiers"].get("doi") for article in first_20} - {None}
    results = [result for status in statuses if status.response for result in status.response.results]
    copies: list[Copy] = []
    for merged in merge_candidates(results):
        among_first = merged.canonical_url in addresses or merged.identifiers.doi in dois
        unread = tried.get(merged.canonical_url, "ACCESSIBLE") != "ACCESSIBLE"
        if merged.open_access_url is None or not (among_first or unread):
            continue
        if _key(merged.open_access_url) == merged.canonical_url:
            continue
        main = tried.get(merged.canonical_url) or _recorded(by_address, merged.canonical_url)
        recorded = _recorded(by_address, _key(merged.open_access_url))
        copies.append(_copy("A" if unread else "B", merged, merged.open_access_url, main, recorded))
    return copies


def _tried_in_the_hour_after(began: datetime, results: Sequence[Any]) -> dict[str | None, str]:
    return {
        article["canonical_url"]: article["access_status"]
        for article in results
        if article["access_status"] != "UNKNOWN"
        and timedelta(0) <= datetime.fromisoformat(article["updated_at"]) - began <= timedelta(hours=1)
    }


def _recorded(by_address: Mapping[str, Any], key: str | None) -> str:
    article = by_address.get(key) if key is not None else None
    return article["access_status"] if article is not None else "UNKNOWN"


def _copy(group: str, merged: MergedCandidate, address: str, main: str, recorded: str) -> Copy:
    refused = main in (AccessStatus.BLOCKED, AccessStatus.ROBOTS_DISALLOWED)
    main_site, key = _site(merged.url), _key(address)
    if key is None:
        not_asked = NOT_A_LINK
    elif refused and (main_site is None or main_site in LEADS_ON):
        not_asked = SITE_NOT_KNOWN
    elif refused and _site(address) == main_site:
        not_asked = SAME_SITE
    elif recorded in KNOWN_INACCESSIBLE:
        not_asked = KNOWN_CLOSED
    else:
        not_asked = None
    return Copy(
        group=group,
        address=address,
        key=key or address,
        title=merged.title,
        source=(merged.field_sources.get("open_access_url") or "").lower(),
        not_asked=not_asked,
        refused_site=main_site if refused else None,
    )


def _key(address: str) -> str | None:
    try:
        return canonicalize_url(address)
    except InvalidUrlError:
        return None


def _site(address: str) -> str | None:
    host = urlsplit(address).hostname
    return registrable_domain(host) if host else None


def saved_reports(folders: Sequence[Path]) -> dict[str, Any]:
    """The finds' reports in `folders`, by the find's id. Any other JSON file is passed over."""
    reports: dict[str, Any] = {}
    for folder in folders:
        root = folder.expanduser()
        # `find` writes its report in a folder of its own, and one of the six was moved to the Desktop.
        for path in sorted({*root.glob("*report.json"), *root.glob("*/*report.json")}):
            document = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(document, dict) and "search_id" in document and "entries" in document:
                reports[document["search_id"]] = document
    return reports


# ------------------------------------------------------------------------------------------------
# Asking for them
# ------------------------------------------------------------------------------------------------


class _Clock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class _Ids:
    def new_id(self) -> str:
        return new_id()


@dataclass(frozen=True, slots=True)
class _OneTry:
    """The product's fetcher, asked once for each copy: a failed or busy answer is final."""

    fetcher: Fetcher

    async def fetch(self, url: str) -> FetchResult:
        return await self.fetcher.fetch_once(url)


@dataclass(frozen=True, slots=True)
class Asking:
    """The product's own fetch, wired as `debate-research fetch` is, over a temporary store."""

    fetch: ArticleFetch
    articles: SqliteArticleRepository
    snapshots: SnapshotService

    @classmethod
    def over(
        cls, folder: Path, database: SqliteDatabase, fetcher: Fetcher, limits: ArticleSettings
    ) -> Asking:
        clock, ids = _Clock(), _Ids()
        articles = SqliteArticleRepository(database)
        snapshots = SnapshotService(blobs=FsSnapshotStore(folder), clock=clock, id_generator=ids)
        service = ArticleService(
            articles=articles,
            snapshots=snapshots,
            fetcher=_OneTry(fetcher),
            extractor=ContentTypeDispatcher(
                html=TrafilaturaExtractor(
                    minimum_characters=limits.html_fallback_minimum_characters,
                    max_bytes=limits.html_max_bytes,
                ),
                pdf=PdfExtractor(
                    max_bytes=limits.pdf_max_bytes,
                    max_pages=limits.pdf_max_pages,
                    max_stream_bytes=limits.pdf_max_stream_bytes,
                ),
            ),
            clock=clock,
            id_generator=ids,
            settings=limits,
            max_user_text_bytes=1,
        )
        return cls(
            ArticleFetch(articles=service, snapshots=snapshots, connection=fetcher), articles, snapshots
        )

    async def ask(self, copy: Copy, seconds: float) -> Ended:
        try:
            async with asyncio.timeout(seconds):
                # Refreshed, so that two copies of one article never answer for each other.
                report = await self.fetch.retrieve(copy.address, refresh=True)
        except TimeoutError:
            return Ended(how=f"took more than {seconds:g} seconds")
        except InvalidSourceUrl:
            return Ended(how="link not allowed")
        if report.snapshot is None:
            entry = BatchEntry(
                rank=1,
                url="",
                title="",
                status=BatchEntryStatus.SKIPPED,
                card_status=None,
                access_status=report.access_status,
                fetched=True,
                fetch=report,
            )
            stage = stage_of(entry)
            why = f": {why_no_usable_answer(entry)}" if stage is ArticleStage.NO_USABLE_ANSWER else ""
            return Ended(how=f"{stage.value}{why}")
        if is_short_page(report, SHORT_TEXT_CHARACTERS):
            return Ended(how="too short to be a whole article")
        snapshot = await self.articles.get_snapshot(report.snapshot.snapshot_id)
        loaded = await self.snapshots.load(snapshot)
        raw, kind = loaded.raw_bytes, snapshot.content_type
        address = snapshot.retrieved_url or snapshot.canonical_url
        candidates = combine_candidates(
            harvest_page(raw, content_type=kind, retrieved_url=address),
            PageMetadata().read(
                raw, content_type=kind, retrieved_url=address, retrieved_at=snapshot.retrieved_at
            ),
        )
        blocks = loaded.normalized.text.split("\n")
        if not shows_the_title(copy.title, [title.value for title in candidates.title], blocks):
            return Ended(read=True, how="read, but shows another title or none")
        return Ended(read=True, right=True, pdf=document_kind_of(raw, kind) is DocumentKind.PDF)


def shows_the_title(title: str, stated: Sequence[str], blocks: Sequence[str]) -> bool:
    """Whether a page has `title` as a line of its text, or among the titles it states of itself."""
    wanted = [form for form in map(letters, title_forms(title)) if form]
    if any(is_the_title(letters(form), wanted) for own in stated for form in title_forms(own)):
        return True
    return the_title_line([block for block in blocks if block.strip()], title) is not None


async def ask_for(
    copies: Sequence[Copy],
    folder: Path,
    http: HttpSettings,
    limits: ArticleSettings,
    make_fetcher: MakeFetcher,
    say: Callable[[str], None],
) -> list[Ended]:
    """What became of each of `copies`, in their order.

    The copies whose main page's site refused come last, one at a time. Each has a fetcher of its own, which
    refuses that site at every redirect.
    """
    ended: dict[int, Ended] = {}

    async def one(index: int, asking: Asking) -> None:
        try:
            ended[index] = await asking.ask(copies[index], SECONDS_FOR_A_COPY)
        except Exception as error:
            ended[index] = Ended(how=f"this check failed: {type(error).__name__}")
        if len(ended) % 10 == 0:
            say(f"{len(ended)} of {len(copies)} done")

    places = asyncio.Semaphore(AT_ONCE)

    async def in_turn(index: int, asking: Asking) -> None:
        async with places:
            await one(index, asking)

    with SqliteDatabase.open(folder) as database:
        shared = Asking.over(folder, database, make_fetcher(_refusing(http)), limits)
        async with shared.fetch, asyncio.TaskGroup() as group:
            for index, copy in enumerate(copies):
                if copy.refused_site is None:
                    group.create_task(in_turn(index, shared))
        for index, copy in enumerate(copies):
            if copy.refused_site is not None:
                await asyncio.sleep(http.per_host_interval_seconds)
                own = Asking.over(folder, database, make_fetcher(_refusing(http, copy.refused_site)), limits)
                async with own.fetch:
                    await one(index, own)
    return [ended[index] for index in range(len(copies))]


def _refusing(http: HttpSettings, *sites: str) -> HttpSettings:
    return http.model_copy(update={"refused_hosts": (*http.refused_hosts, *REFUSED_LINK_HOSTS, *sites)})


# ------------------------------------------------------------------------------------------------
# The counts
# ------------------------------------------------------------------------------------------------

type Column = Callable[[Copy], bool]

COLUMNS: Final[tuple[tuple[str, Column], ...]] = (
    ("A", lambda copy: copy.group == "A"),
    ("B", lambda copy: copy.group == "B"),
    ("B, build's", lambda copy: copy.group == "B" and copy.source in NAMED_BY_THE_BUILD),
)
"""The last one is B's copies that OpenAlex and Crossref name, the only ones the build would use."""


def table(copies: Sequence[Copy], ended: Mapping[str, Ended] | None) -> list[str]:
    """The counts, a line each. `ended` is by a copy's key, and None for a dry run."""

    def row(label: str, counted: Callable[[Copy], bool]) -> str:
        cells = (sum(1 for copy in copies if among(copy) and counted(copy)) for _, among in COLUMNS)
        return f"{label:<48}" + "".join(f"{cell:>12}" for cell in cells)

    def of(copy: Copy) -> Ended | None:
        return ended.get(copy.key) if ended is not None else None

    lines = [f"{'':<48}" + "".join(f"{name:>12}" for name, _ in COLUMNS)]
    lines.append(row("copies at another address", lambda copy: True))
    lines.append(row("not asked", lambda copy: copy.not_asked is not None))
    for reason in sorted({copy.not_asked for copy in copies if copy.not_asked is not None}):
        lines.append(row(f"  {reason}", lambda copy, reason=reason: copy.not_asked == reason))
    if ended is None:
        return [*lines, row("would be asked for", lambda copy: copy.not_asked is None)]
    lines.append(row("asked for", lambda copy: copy.not_asked is None))
    lines.append(row("read", lambda copy: (one := of(copy)) is not None and one.read))
    lines.append(row("read and the right article", lambda copy: (one := of(copy)) is not None and one.right))
    lines.append(row("  PDFs among those", lambda copy: (one := of(copy)) is not None and one.pdf))
    lines.append("how the rest ended")
    for how in sorted(Counter(one.how for one in ended.values() if not one.right)):
        lines.append(row(f"  {how}", lambda copy, how=how: (one := of(copy)) is not None and one.how == how))
    return lines


def count(
    *,
    store: Path,
    report_folders: Sequence[Path],
    http: HttpSettings,
    limits: ArticleSettings,
    execute: bool,
    make_fetcher: MakeFetcher,
    say: Callable[[str], None] = print,
    finds: Mapping[str, bool] = FINDS,
    copies_in_a: int = COPIES_IN_A,
) -> None:
    """The whole check. Everything it writes is in a folder that is gone when this returns or raises."""
    if not store.is_file():
        raise Stop("the dev store was not found")
    with tempfile.TemporaryDirectory(prefix="free-copies-") as directory:
        folder = Path(directory)
        for ending in ("", "-wal"):
            part = store.with_name(store.name + ending)
            if part.exists():
                shutil.copyfile(part, folder / f"finds.sqlite3{ending}")
        copies = copies_named(folder / "finds.sqlite3", saved_reports(report_folders), finds)
        in_a = sum(1 for copy in copies if copy.group == "A")
        if in_a != copies_in_a:
            raise Stop(f"group A has {in_a} copies and not {copies_in_a}, so nothing was asked for")
        if not execute:
            say("\n".join(table(copies, None)))
            say("DRY RUN: nothing was sent")
            return
        asked = [copy for copy in copies if copy.not_asked is None]
        fetched = folder / "fetched"
        fetched.mkdir()
        results = asyncio.run(ask_for(asked, fetched, http, limits, make_fetcher, say))
        ended = {copy.key: one for copy, one in zip(asked, results, strict=True)}
        say("\n".join(table(copies, ended)))
        right = sum(1 for copy in copies if copy.group == "A" and copy.key in ended and ended[copy.key].right)
        say(f"Group A, read and the right article: {right} of {in_a}")


def _product_fetcher(http: HttpSettings) -> Fetcher:
    return HttpArticleFetcher(http, version=package_version(), clock=_Clock())


def _stop_like_control_c(signum: int, frame: object) -> None:
    raise KeyboardInterrupt


def without_private_words(work: Callable[[], None], say: Callable[[str], None] = print) -> int:
    """Run `work`. However it ends, nothing private is said, in a message, a warning or a log line.

    Logging stays off afterwards: asyncio logs an error nobody took, with its words, when the process ends.
    """
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("ignore")
    try:
        work()
    except Stop as stop:
        say(f"STOPPED: {stop}")
        return 1
    except KeyboardInterrupt:
        say("STOPPED by you. The temporary folder is deleted. Run the same command again to start over.")
        return 130
    except Exception as error:
        line, trace = 0, error.__traceback__
        while trace is not None:
            if trace.tb_frame.f_code.co_filename == __file__:
                line = trace.tb_lineno
            trace = trace.tb_next
        say(
            f"FAILED: {type(error).__name__}, at line {line} of this script. The temporary folder is deleted."
        )
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--dry-run", action="store_true", help="count what would be asked for; send nothing")
    choice.add_argument("--execute", action="store_true", help="ask for the copies")
    arguments = parser.parse_args(argv)
    for number in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, _stop_like_control_c)

    def work() -> None:
        settings = load_settings(environment="dev")
        count(
            store=settings.storage.data_dir / "debate.sqlite3",
            report_folders=REPORT_FOLDERS,
            http=settings.http,
            limits=settings.articles,
            execute=arguments.execute,
            make_fetcher=_product_fetcher,
        )

    return without_private_words(work)


if __name__ == "__main__":
    sys.exit(main())
