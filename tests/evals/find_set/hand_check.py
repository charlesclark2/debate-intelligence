"""The hand check of the pages the run said were closed: one question a page, asked of the coach (v1-e43-t02).

A page is one the run classed `PAYWALLED` or `BLOCKED`, once however many sentences found it. What is shown
is its title, as a link, and the question. Which class the tool gave is neither on the page nor in its source,
and the order says nothing of it either.

**Why the page is served and not opened from the disk.** It is read in a Chrome Incognito window, so that its
links open signed out, and Chrome forgets what a page kept there once the last such window closes. So each
answer goes to this command as it is given, and is in the private folder before the page counts it. The
command listens on this Mac alone, at an address with a random part that no other page can know.

The page is also written to the private folder, as it was last served.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import threading
from collections import Counter
from collections.abc import Callable, Mapping
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Final, cast, override

from tests.evals.find_set.find_run import Outcome
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.stopping import Stop

from debate_core.application.find_stages import ArticleStage

__all__ = ["ANSWERS", "CHECKED_CLASSES", "QUESTION", "HandCheck", "class_counts", "serve"]

QUESTION: Final = "Can you read the whole article here, without paying or signing in?"
"""The PM's words, 2027-01-01."""
YES: Final = "yes"
ANSWERS: Final = ((YES, "Yes"), ("no", "No"), ("gone", "The page is gone"))
CHECKED_CLASSES: Final = {ArticleStage.PAYWALL: "PAYWALLED", ArticleStage.BLOCKED: "BLOCKED"}

PAGE_FILE: Final = "hand-check/page.html"
GIVEN_FILE: Final = "hand-check/given.json"
"""The answers as they are given."""
IMPORTED_FILE: Final = "hand-check/imported.json"
_TEMPLATE: Final = Path(__file__).with_name("hand_check.html")


class HandCheck:
    """The pages to check, and the answers given so far, in the run's private folder."""

    def __init__(self, folder: PrivateFolder, outcomes: Mapping[int, Outcome], secret: bytes) -> None:
        self._folder = folder
        self._lock = threading.Lock()
        self.pages: dict[str, dict[str, Any]] = {}
        """Each page by its id, with its link, its title and the classes the run gave it."""
        ids: dict[str, str] = {}
        for outcome in outcomes.values():
            for article in outcome.articles:
                if article["stage"] not in CHECKED_CLASSES:
                    continue
                names = (article["key"], article["url"])
                page = next((ids[name] for name in names if name in ids), None)
                if page is None:
                    told = f"hand check {article['key']}".encode()
                    page = hmac.new(secret, told, hashlib.sha256).hexdigest()[:16]
                    self.pages[page] = {"url": article["url"], "title": article["title"], "classes": set()}
                ids.update(dict.fromkeys(names, page))
                self.pages[page]["classes"].add(article["stage"])

    def given(self) -> dict[str, str]:
        """The answers to these pages so far."""
        kept = cast(dict[str, str], self._folder.read_json(GIVEN_FILE) or {})
        return {page: answer for page, answer in kept.items() if page in self.pages}

    def answer(self, page: object, answer: object) -> None:
        """Keep one answer, in place of an earlier one. It is on the disk when this returns."""
        if page not in self.pages or answer not in dict(ANSWERS):
            raise Stop("that is no answer to a page of the check")
        with self._lock:
            self._folder.write_json(GIVEN_FILE, {**self.given(), cast(str, page): cast(str, answer)})

    def html(self) -> bytes:
        """The page with the answers given so far, kept in the private folder too."""
        data = {
            "question": QUESTION,
            "choices": ANSWERS,
            "pages": [
                {"id": page, "url": self.pages[page]["url"], "title": self.pages[page]["title"]}
                for page in sorted(self.pages)
            ],
            "answers": self.given(),
        }
        written = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
        page = _TEMPLATE.read_text(encoding="utf-8").replace("@@DATA@@", written).encode("utf-8")
        self._folder.write_bytes(PAGE_FILE, page)
        return page

    def take_in(self, at: str) -> dict[str, dict[str, int]]:
        """Keep the answers as the check's own; each class's counts."""
        given = self.given()
        if set(given.values()) - set(dict(ANSWERS)):
            raise Stop("the answers kept are not ones the page offers")
        left = len(self.pages) - len(given)
        if left:
            raise Stop(f"{left} of {len(self.pages)} pages have no answer yet; paste the hand check's block")
        counts = {
            name: dict(
                Counter(given[page] for page, its in self.pages.items() if stage.value in its["classes"])
            )
            for stage, name in CHECKED_CLASSES.items()
        }
        self._folder.write_json(IMPORTED_FILE, {"at": at, "counts": counts, "pages": len(self.pages)})
        return counts


def class_counts(folder: PrivateFolder) -> dict[str, Any] | None:
    """The imported check's counts, or None before the import."""
    return cast(dict[str, Any] | None, folder.read_json(IMPORTED_FILE))


# ------------------------------------------------------------------------------------------------
# Serving it
# ------------------------------------------------------------------------------------------------

_HEADERS: Final = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
}
_LONGEST_BODY: Final = 1000


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    @override
    def handle_error(self, request: Any, client_address: Any) -> None:
        """An error's own words could hold a link, so nothing is printed: the page says it was not kept."""


def serve(check: HandCheck, open_window: Callable[[str], None]) -> None:
    """Serve the page to the window `open_window` opens, until the coach presses Finish there."""
    place, finished = f"/{secrets.token_urlsafe(24)}/", threading.Event()

    class Handler(BaseHTTPRequestHandler):
        @override
        def log_message(self, format: str, *args: Any) -> None:
            """A request's line has the random part of the address, so none is printed."""

        def _is_ours(self, path: str) -> bool:
            host = f"127.0.0.1:{server.server_port}"
            if self.path == place + path and self.headers.get("Host") == host:
                return True
            self._say(HTTPStatus.NOT_FOUND)
            return False

        def _say(self, status: HTTPStatus, body: bytes = b"") -> None:
            self.send_response(status)
            for name, value in _HEADERS.items():
                self.send_header(name, value)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self._is_ours(""):
                self._say(HTTPStatus.OK, check.html())

        def do_POST(self) -> None:
            what = self.path.rpartition("/")[2]
            if what not in ("answer", "finish") or not self._is_ours(what):
                return
            try:
                length = min(int(self.headers.get("Content-Length") or 0), _LONGEST_BODY)
                body = json.loads(self.rfile.read(length))
                if what == "answer":
                    check.answer(body["id"], body["answer"])
            except (Stop, ValueError, KeyError, TypeError, OSError):
                self._say(HTTPStatus.BAD_REQUEST)
                return
            self._say(HTTPStatus.NO_CONTENT)
            if what == "finish":
                finished.set()

    server = _Server(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        open_window(f"http://127.0.0.1:{server.server_port}{place}")
        finished.wait()
    finally:
        server.shutdown()
        server.server_close()
