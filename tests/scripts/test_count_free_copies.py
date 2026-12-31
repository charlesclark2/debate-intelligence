"""`scripts/count_free_copies.py` on made-up finds, with the fetcher faked (v1-e43-t05).

The store is a real one, made by the product's own repositories. Every site, title and sentence is invented.
"""

from __future__ import annotations

import asyncio
import gc
import json
import logging
import subprocess
import sys
import tempfile
import warnings
from collections.abc import Callable, Iterator, Mapping
from datetime import timedelta
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import DrawnLine, pdf_bytes

from debate_core.application.settings import ArticleSettings, HttpSettings
from debate_core.domain import AccessStatus, ArticleIdentifiers
from debate_core.domain.discovery import CandidateResult
from debate_core.integrations.local import (
    SqliteArticleRepository,
    SqliteDatabase,
    SqliteSearchRepository,
)
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.testing.builders import (
    build_article,
    build_candidate_result,
    build_provider_status,
    build_search,
    build_search_result,
    readable_id,
)
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH
from debate_core.testing.fakes.providers import FakeArticleFetcher

REPO_ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import count_free_copies  # noqa: E402

WITH_REPORT: Final = readable_id("SEARCHA")
WITHOUT_REPORT: Final = readable_id("SEARCHB")
FINDS: Final = {WITH_REPORT: True, WITHOUT_REPORT: False}
PRIVATE: Final = ("harbor", "tidewater", "silt", "quell", ".example", "http")
"""No word of a made-up address, title or find may be printed."""

SENTENCE: Final = "The harbor office measured the river bed again and found that the channel had lost depth. "
YEARS: Final = [f"In {year} {SENTENCE[0].lower()}{SENTENCE[1:]}" for year in range(1950, 1990)]
"""No two alike, because the extractor leaves out a paragraph it has already kept."""
WHOLE: Final = "".join(f"<p>{''.join(YEARS[at : at + 5])}</p>" for at in range(0, 40, 5))


def page(title: str, body: str = WHOLE) -> bytes:
    head = f"<html><head><title>{title}</title></head>"
    return f"{head}<body><article><h1>{title}</h1>{body}</article></body></html>".encode()


class Finds:
    """Two made-up finds in a real store, one of them with its report."""

    def __init__(self, folder: Path) -> None:
        self.data, self.reports = folder / "data", folder / "reports"
        self.data.mkdir()
        (self.reports / "find").mkdir(parents=True)
        self.results: dict[str, list[tuple[CandidateResult, AccessStatus, bool]]] = {
            find: [] for find in FINDS
        }
        self.entries: list[dict[str, Any]] = []
        self.recorded: dict[str, AccessStatus] = {}

    def add(
        self,
        name: str,
        *,
        main: str | None = None,
        copy: str | None = None,
        tried: AccessStatus | None = None,
        find: str = WITH_REPORT,
        source: str = "openalex",
        among_first: bool = True,
    ) -> str:
        """A result titled for `name`, and the address of its free copy."""
        url = main or f"https://{name}.example/article"
        address = copy or f"https://{name}-copy.example/article"
        result = build_candidate_result(
            provider=source, title=f"Silt and the {name} river", url=url, identifiers=ArticleIdentifiers()
        ).evolve(open_access_url=address)
        self.results[find].append((result, tried or AccessStatus.UNKNOWN, among_first))
        if tried is not None and find == WITH_REPORT:
            self.entries.append({"url": url, "access_status": tried.value, "details": ["harbor words"]})
        return address

    @property
    def store(self) -> Path:
        return self.data / "debate.sqlite3"

    def save(self) -> None:
        asyncio.run(self._save())
        report = {"search_id": WITH_REPORT, "entries": self.entries, "claim": "Quell says silt rises"}
        (self.reports / "find" / "report.json").write_text(json.dumps(report))

    async def _save(self) -> None:
        with SqliteDatabase.open(self.data) as database:
            articles, searches = SqliteArticleRepository(database), SqliteSearchRepository(database)
            made = 0
            for find, results in self.results.items():
                await searches.save(build_search(search_id=find))
                ranked = []
                for result, tried, among_first in results:
                    made += 1
                    article = build_article(
                        article_id=readable_id("ART", made),
                        canonical_url=result.url,
                        title=result.title,
                        identifiers=result.identifiers,
                        # The one with a report is read from it, so its store says nothing of the find.
                        access_status=tried if find == WITHOUT_REPORT else AccessStatus.UNKNOWN,
                        updated_at=FAKE_EPOCH + timedelta(minutes=10),
                    )
                    await articles.save(article)
                    if among_first:
                        ranked.append(
                            build_search_result(
                                search_id=find, article_id=article.article_id, rank=len(ranked) + 1
                            )
                        )
                await searches.save_results(find, ranked)
                await searches.save_provider_statuses(
                    find,
                    [
                        build_provider_status(provider=source, results=tuple(of_it))
                        for source in ("openalex", "semantic_scholar")
                        if (of_it := [one for one, _, _ in results if one.provider == source])
                    ],
                )
            for number, (address, status) in enumerate(self.recorded.items(), start=1):
                await articles.save(
                    build_article(
                        article_id=readable_id("CASE", number),
                        canonical_url=address,
                        identifiers=ArticleIdentifiers(),
                        access_status=status,
                    )
                )


class Fetchers:
    """Makes the fake fetchers, and keeps what each was made with and asked for."""

    def __init__(self, pages: Mapping[str, tuple[bytes, str]] | None = None) -> None:
        self.pages = pages or {}
        self.made: list[tuple[HttpSettings, FakeArticleFetcher]] = []
        self.before: Callable[[str], Any] | None = None

    def __call__(self, http: HttpSettings) -> count_free_copies.Fetcher:
        answers = FakeArticleFetcher()
        for address, (body, content_type) in self.pages.items():
            answers.add(address, body, content_type=content_type)
        self.made.append((http, answers))
        outer = self

        class Fake:
            async def fetch_once(self, url: str) -> FetchResult:
                if outer.before is not None:
                    await outer.before(url)
                return await answers.fetch(url)

            async def aclose(self) -> None:
                pass

        return Fake()

    @property
    def asked(self) -> list[str]:
        return [url for _, answers in self.made for url in answers.requested_urls]


@pytest.fixture
def finds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Finds]:
    temporary = tmp_path / "temporary"
    temporary.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temporary))
    yield Finds(tmp_path)
    logging.disable(logging.NOTSET)


def run(
    finds: Finds, fetchers: Fetchers, *, in_a: int, execute: bool = True
) -> tuple[int, dict[str, list[int]], str]:
    """The exit code, the table's rows by their label, and everything printed."""
    said: list[str] = []
    code = count_free_copies.without_private_words(
        lambda: count_free_copies.count(
            store=finds.store,
            report_folders=[finds.reports],
            http=HttpSettings(per_host_interval_seconds=0),
            limits=ArticleSettings(),
            execute=execute,
            make_fetcher=fetchers,
            say=said.append,
            finds=FINDS,
            copies_in_a=in_a,
        ),
        said.append,
    )
    text = "\n".join(said)
    rows = {
        line[:48].strip(): [int(cell) for cell in line[48:].split()]
        for line in text.splitlines()
        if line[48:].strip() and line[48:].replace(" ", "").isdigit()
    }
    return code, rows, text


def assert_nothing_private(text: str) -> None:
    assert [word for word in PRIVATE if word in text.casefold()] == []


def test_a_copy_is_in_group_a_when_a_find_could_not_read_its_main_page_and_each_address_is_in_one_group(
    finds: Finds,
) -> None:
    shared = finds.add("one", tried=AccessStatus.ERROR)
    finds.add("two", tried=AccessStatus.ERROR, find=WITHOUT_REPORT)
    finds.add("three", tried=AccessStatus.ACCESSIBLE)
    finds.add("four", source="semantic_scholar")
    finds.add("five", copy=shared)
    finds.add("six", copy="https://six.example/article")
    finds.add("seven", among_first=False)
    finds.save()

    code, rows, _ = run(finds, fetchers := Fetchers(), in_a=2, execute=False)

    assert (code, rows["copies at another address"]) == (0, [2, 2, 1])
    assert rows["would be asked for"] == [2, 2, 1]
    assert (fetchers.made, list((finds.data.parent / "temporary").iterdir())) == ([], [])


def test_a_copy_is_not_asked_for_on_a_site_that_refused_or_may_have_and_stays_in_the_count(
    finds: Finds,
) -> None:
    finds.add("one", main="https://doi.org/10.5555/one", tried=AccessStatus.BLOCKED)
    finds.add("two", copy="https://files.two.example/copy", tried=AccessStatus.ROBOTS_DISALLOWED)
    closed = finds.add("three", tried=AccessStatus.ERROR)
    finds.recorded[closed] = AccessStatus.PAYWALLED
    elsewhere = finds.add("four", main="https://www.four.example/article", tried=AccessStatus.BLOCKED)
    after_an_error = finds.add("five", main="https://doi.org/10.5555/five", tried=AccessStatus.ERROR)
    finds.save()

    code, rows, text = run(finds, fetchers := Fetchers(), in_a=5)

    assert code == 0
    assert rows["copies at another address"][0] == 5
    assert rows["not asked"][0] == 3
    assert rows["the site that refused isn't known"][0] == 1
    assert rows["it is on the site that refused"][0] == 1
    assert rows["it is already recorded as closed"][0] == 1
    assert sorted(fetchers.asked) == sorted([elsewhere, after_an_error])
    refused = {answers.requested_urls[0]: http.refused_hosts for http, answers in fetchers.made}
    assert "four.example" in refused[elsewhere]
    assert "four.example" not in refused[after_an_error]
    assert all("tabroom.com" in hosts for hosts in refused.values())
    assert text.splitlines()[-1] == "Group A, read and the right article: 0 of 5"


def test_only_a_whole_article_that_shows_the_title_is_the_right_one_and_the_store_is_left_as_it_was(
    finds: Finds, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(count_free_copies, "SECONDS_FOR_A_COPY", 2.0)
    right, pdf, short, another, slow, _missing = (
        finds.add(name, tried=AccessStatus.ERROR) for name in ("one", "two", "three", "four", "five", "six")
    )
    finds.add("seven")
    finds.save()
    lines = [DrawnLine("Silt and the two river", 72, 740, 18.0)]
    lines += [DrawnLine(said.strip(), 72, 700 - 14 * at, 10.0) for at, said in enumerate(YEARS)]
    fetchers = Fetchers(
        {
            right: (page("Silt and the one river"), "text/html"),
            pdf: (pdf_bytes([lines]), "application/pdf"),
            short: (page("Silt and the three river", f"<p>{''.join(YEARS[:10])}</p>"), "text/html"),
            another: (page("Tides of another coast"), "text/html"),
        }
    )

    async def hang(url: str) -> None:
        if url == slow:
            await asyncio.sleep(60)

    fetchers.before = hang
    before = {path: path.read_bytes() for path in finds.data.iterdir()}

    code, rows, text = run(finds, fetchers, in_a=6)

    assert code == 0, text
    assert {label: cells[0] for label, cells in rows.items()} == {
        "copies at another address": 6,
        "not asked": 0,
        "asked for": 6,
        "read": 3,
        "read and the right article": 2,
        "PDFs among those": 1,
        "too short to be a whole article": 1,
        "read, but shows another title or none": 1,
        "took more than 2 seconds": 1,
        "not_found": 1,
    }
    assert [rows["asked for"][1], rows["not_found"][1]] == [1, 1]
    assert text.splitlines()[-1] == "Group A, read and the right article: 2 of 6"
    assert_nothing_private(text)
    assert {path: path.read_bytes() for path in finds.data.iterdir()} == before
    assert list((finds.data.parent / "temporary").iterdir()) == []


def test_it_stops_before_asking_when_group_a_is_not_the_size_it_was(finds: Finds) -> None:
    finds.add("one", tried=AccessStatus.ERROR)
    finds.save()

    code, _, text = run(finds, fetchers := Fetchers(), in_a=19)

    assert (code, fetchers.made) == (1, [])
    assert text == "STOPPED: group A has 1 copies and not 19, so nothing was asked for"


@pytest.mark.parametrize("where", ["for one copy", "for the whole script", "a stop"])
def test_a_failure_prints_none_of_its_words_and_leaves_no_folder(
    finds: Finds, where: str, capfd: pytest.CaptureFixture[str]
) -> None:
    finds.add("one", tried=AccessStatus.ERROR)
    finds.save()

    async def fail(url: str) -> None:
        logging.getLogger("tidewater").error("harbor %s", url)
        warnings.warn(f"harbor {url}", stacklevel=1)
        if where == "a stop":
            raise KeyboardInterrupt
        raise RuntimeError(f"harbor {url}")

    fetchers = Fetchers()
    fetchers.before = fail
    if where == "for the whole script":
        (finds.reports / "find" / "report.json").write_text('{"claim": "Quell says silt rises"')

    code, rows, text = run(finds, fetchers, in_a=1)

    gc.collect()  # asyncio reports an error nobody took when its task is collected
    printed = capfd.readouterr()
    assert (printed.out, printed.err) == ("", "")
    assert_nothing_private(text)
    assert list((finds.data.parent / "temporary").iterdir()) == []
    if where == "for one copy":
        assert (code, rows["this check failed: RuntimeError"][0]) == (0, 1)
    elif where == "a stop":
        assert (code, text.splitlines()[-1].startswith("STOPPED by you")) == (130, True)
    else:
        assert (code, text.startswith("FAILED: JSONDecodeError, at line ")) == (1, True)


def test_a_whole_run_loads_no_model_code_and_shows_no_library_s_log_or_warning(tmp_path: Path) -> None:
    """With no model code there is no model to call. In a process of its own, since another test may have
    loaded some here, and pytest takes a log line and a warning before a person would see them."""
    code = """
import logging
import sys
import warnings
from pathlib import Path
from tests.scripts.test_count_free_copies import AccessStatus, Fetchers, Finds, page, run

finds = Finds(Path(sys.argv[1]))
address = finds.add("one", tried=AccessStatus.ERROR)
finds.save()
fetchers = Fetchers({address: (page("Silt and the one river"), "text/html")})
async def grumble(url):
    logging.getLogger("a.library").error("harbor %s", url)
    warnings.warn(f"harbor {url}")
fetchers.before = grumble
code, rows, _ = run(finds, fetchers, in_a=1)
model_code = ("debate_core.integrations.models", "debate_cli.container", "anthropic", "boto3")
loaded = [name for name in sys.modules if name.startswith(model_code)]
print(code, rows["read and the right article"][0], loaded)
"""
    ran = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
        timeout=60,
    )
    assert (ran.stdout.strip(), ran.stderr) == ("0 1 []", "")
