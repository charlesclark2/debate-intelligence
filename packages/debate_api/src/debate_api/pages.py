"""Rendering the pilot's pages, and serving its one script and one stylesheet (ADR-0019 (a) 5 and (b) 1).

Pages are Jinja templates from this package, autoescaped. Every page loads exactly one script,
`/static/<digest>/app.js`, and one stylesheet, `/static/<digest>/app.css` (`v1-e39-t06`), where the
digest is the first 16 hex characters of the file's SHA-256: the path changes whenever the file
does, so each can be cached for a year (`public, max-age=31536000, immutable`) while every page stays
`private, no-store`. Neither holds data, and both are the same for every viewer, which is why
`/static/` needs no session.

The stylesheet is a file because the edge's `default-src 'self'` refuses inline styles as it
refuses inline script: no page carries a `style` attribute or a `<style>` element.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files
from typing import Final

import jinja2
import segno
from fastapi.responses import HTMLResponse

from debate_core.application.card_download import DOWNLOAD_POCKET_DEFAULT, DOWNLOAD_POCKET_MAX_LENGTH
from debate_core.application.tub.sessions import PendingEnrolment, Session

__all__ = [
    "IMMUTABLE",
    "PageRenderer",
    "StaticAsset",
    "load_app_script",
    "load_app_stylesheet",
    "load_cut_script",
    "load_cut_stylesheet",
    "qr_code_svg",
]

IMMUTABLE: Final = "public, max-age=31536000, immutable"


@dataclass(frozen=True, slots=True)
class StaticAsset:
    """A static file and the content-hashed path it is served at."""

    name: str
    content: bytes
    media_type: str

    @property
    def digest(self) -> str:
        return hashlib.sha256(self.content).hexdigest()[:16]

    @property
    def path(self) -> str:
        return f"/static/{self.digest}/{self.name}"


def load_app_script() -> StaticAsset:
    """The pilot's script, read from this package once."""
    return _script("app.js")


def load_app_stylesheet() -> StaticAsset:
    """The pilot's stylesheet, read from this package once."""
    return _stylesheet("app.css")


def load_cut_script() -> StaticAsset:
    """The Cut a card pages' own script (`v1-e42-t04`), which no other page loads: every page's weight
    counts against ADR-0019 (b) 1's budget, and a landscape page's against a smaller allowance."""
    return _script("cut.js")


def load_cut_stylesheet() -> StaticAsset:
    """The Cut a card pages' own styles, for the same reason."""
    return _stylesheet("cut.css")


def _script(name: str) -> StaticAsset:
    return StaticAsset(name, _packaged(name), media_type="text/javascript; charset=utf-8")


def _stylesheet(name: str) -> StaticAsset:
    return StaticAsset(name, _packaged(name), media_type="text/css; charset=utf-8")


def _packaged(name: str) -> bytes:
    return files("debate_api").joinpath("static", name).read_bytes()


def qr_code_svg(uri: str) -> str:
    """`uri` as an inline SVG QR code: presentation attributes only, so the page's CSP allows it."""
    return segno.make(uri, error="m").svg_inline(scale=5, border=4, omitsize=False)


class PageRenderer:
    """Renders a template with what every page needs: the script and stylesheet, who is signed in, how
    many cards the download cart holds (`v1-e39-t08`), the default and longest pocket name a
    download takes (`v1-e39-t24`), and whether to link the Cut a card page (`v1-e42-t04`)."""

    def __init__(
        self,
        *,
        app_script: StaticAsset,
        app_stylesheet: StaticAsset,
        cut_script: StaticAsset,
        cut_stylesheet: StaticAsset,
        cart_cap: int,
        may_cut: Callable[[Session], bool],
    ) -> None:
        self._environment = jinja2.Environment(
            loader=jinja2.PackageLoader("debate_api", "templates"),
            autoescape=jinja2.select_autoescape(["html"]),
            undefined=jinja2.StrictUndefined,
        )
        self._app_script = app_script
        self._app_stylesheet = app_stylesheet
        self._cut_script = cut_script
        self._cut_stylesheet = cut_stylesheet
        self._cart_cap = cart_cap
        self._may_cut = may_cut

    def render(
        self,
        template: str,
        *,
        holder: Session | PendingEnrolment | None = None,
        status_code: int = 200,
        **context: object,
    ) -> HTMLResponse:
        page = self._environment.get_template(template).render(
            app_js=self._app_script.path,
            app_css=self._app_stylesheet.path,
            cut_js=self._cut_script.path,
            cut_css=self._cut_stylesheet.path,
            csrf_token=holder.csrf_token if holder is not None else None,
            username=holder.username if holder is not None else None,
            role=holder.role.value if holder is not None else None,
            signed_in=isinstance(holder, Session),
            may_cut=isinstance(holder, Session) and self._may_cut(holder),
            cart_cap=self._cart_cap,
            pocket_default=DOWNLOAD_POCKET_DEFAULT,
            pocket_max_length=DOWNLOAD_POCKET_MAX_LENGTH,
            **context,
        )
        return HTMLResponse(page, status_code=status_code)
