"""Rendering the pilot's pages, and serving its script, stylesheet and logo (ADR-0019 (a) 5 and (b) 1).

Pages are Jinja templates from this package, autoescaped. Every page loads exactly one script,
`/static/<digest>/app.js`, one stylesheet, `/static/<digest>/app.css` (`v1-e39-t06`), and one image, the
team's logo, `/static/<digest>/mark.png` (`v1-e39-t40`). The digest is the first 16 hex characters of the
served file's SHA-256: the path changes whenever the file does, so each can be cached for a year
(`public, max-age=31536000, immutable`) while every page stays `private, no-store`. None holds data, and
each is the same for every viewer, which is why `/static/` needs no session.

The stylesheet is a file because the edge's `default-src 'self'` refuses inline styles as it
refuses inline script: no page carries a `style` attribute or a `<style>` element.

app.css and app.js are served without their comments (`v1-e39-t40`): both count against every page's
budget, and against the landscape pages' smaller frame allowance. They are taken out here, as the files
are read, so the deployed build does it too and the files in the repository keep them.

The logo is `site/public/brand/wfb-mark-white-knockout.png` at 147 by 88 pixels, its white in sixteen
steps of transparency. `test_tub_look.py` holds the website's file it was made from, and says how.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from importlib.resources import files
from typing import Final

import jinja2
import segno
from fastapi.responses import HTMLResponse

from debate_core.application.card_download import DOWNLOAD_POCKET_DEFAULT, DOWNLOAD_POCKET_MAX_LENGTH
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import PendingEnrolment, Session

__all__ = [
    "IMMUTABLE",
    "PageRenderer",
    "StaticAsset",
    "load_app_script",
    "load_app_stylesheet",
    "load_cut_script",
    "load_cut_stylesheet",
    "load_logo",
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
    """The pilot's script, read from this package once, without its whole-line comments."""
    script = _script("app.js")
    return replace(script, content=_without_comment_lines(script.content.decode()).encode())


def load_app_stylesheet() -> StaticAsset:
    """The pilot's stylesheet, read from this package once, without its comments and spare whitespace."""
    stylesheet = _stylesheet("app.css")
    return replace(stylesheet, content=_without_comments(stylesheet.content.decode()).encode())


def load_cut_script() -> StaticAsset:
    """The Cut a card pages' own script (`v1-e42-t04`), which no other page loads: every page's weight
    counts against ADR-0019 (b) 1's budget, and a landscape page's against a smaller allowance."""
    return _script("cut.js")


def load_cut_stylesheet() -> StaticAsset:
    """The Cut a card pages' own styles, for the same reason."""
    return _stylesheet("cut.css")


def load_logo() -> StaticAsset:
    """The team's logo in the header, white for the navy it sits on."""
    return StaticAsset("mark.png", _packaged("mark.png"), media_type="image/png")


def _without_comment_lines(script: str) -> str:
    """`script` without the lines that are only a `//` comment. app.js has no text over several lines
    that could hold such a line."""
    return re.sub(r"^[ \t]*//.*\n", "", script, flags=re.MULTILINE)


def _without_comments(stylesheet: str) -> str:
    """`stylesheet` without its comments, and without the whitespace no rule needs: around `{`, `}`, `;` and
    `,`, and after a colon. app.css has no quoted text with a comment's marks or such a space in it."""
    kept = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", stylesheet, flags=re.DOTALL))
    return re.sub(r" ?([{};,]) ?", r"\1", kept).replace(": ", ":").strip()


def _script(name: str) -> StaticAsset:
    return StaticAsset(name, _packaged(name), media_type="text/javascript; charset=utf-8")


def _stylesheet(name: str) -> StaticAsset:
    return StaticAsset(name, _packaged(name), media_type="text/css; charset=utf-8")


def _packaged(name: str) -> bytes:
    return files("debate_api").joinpath("static", name).read_bytes()


def qr_code_svg(uri: str) -> str:
    """`uri` as an inline SVG QR code: presentation attributes only, so the page's CSP allows it. The unit
    makes segno write a `viewBox` too, without which a narrow screen would cut the code, not shrink it."""
    return segno.make(uri, error="m").svg_inline(scale=5, border=4, unit="px")


_PLACES: Final = {
    "search.html": "search",
    "landscape.html": "landscape",
    "landscape_report.html": "landscape",
    "landscape_report_part.html": "landscape",
    "landscape_argument.html": "landscape",
    "landscape_school_view.html": "landscape",
    "landscape_piece.html": "landscape",
    "landscape_team.html": "landscape",
    "cut.html": "cut",
    "cut_job.html": "cut",
    "account.html": "account",
    "feature_request.html": "feature-request",
    "review_sent.html": "search",
    "coach.html": "coach",
    "coach_cut.html": "coach",
    "coach_cuts.html": "coach",
    "coach_debater.html": "coach",
    "coach_spending.html": "coach",
    "coach_usage.html": "coach",
    "coach_requests.html": "coach",
}
"""The part of the site each page is in: the menu's link to it is marked as the current page, and the
stylesheet can name it. A card is found from two places, so no link is marked on its page."""


class PageRenderer:
    """Renders a template with what every page needs: the script, stylesheet and logo, the team website's
    address (`v1-e39-t40`), which part of the site the page is in, who is signed in, how
    many cards the download cart holds (`v1-e39-t08`), the default and longest pocket name a
    download takes (`v1-e39-t24`), whether to link the Cut a card page (`v1-e42-t04`), whether the
    reader's use of the site is counted (`v1-e42-t30`), and whether to link the feature request form
    (`v1-e42-t31`)."""

    def __init__(
        self,
        *,
        app_script: StaticAsset,
        app_stylesheet: StaticAsset,
        cut_script: StaticAsset,
        cut_stylesheet: StaticAsset,
        logo: StaticAsset,
        team_website: str | None,
        cart_cap: int,
        may_cut: Callable[[Session], bool],
        counts_use: bool,
        takes_requests: bool,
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
        self._logo = logo
        self._team_website = team_website
        self._cart_cap = cart_cap
        self._may_cut = may_cut
        self._counts_use = counts_use
        self._takes_requests = takes_requests

    def render(
        self,
        template: str,
        *,
        holder: Session | PendingEnrolment | None = None,
        status_code: int = 200,
        **context: object,
    ) -> HTMLResponse:
        is_debater = isinstance(holder, Session) and holder.role is Role.STUDENT
        page = self._environment.get_template(template).render(
            app_js=self._app_script.path,
            app_css=self._app_stylesheet.path,
            cut_js=self._cut_script.path,
            cut_css=self._cut_stylesheet.path,
            logo=self._logo.path,
            team_website=self._team_website,
            here=_PLACES.get(template),
            csrf_token=holder.csrf_token if holder is not None else None,
            username=holder.username if holder is not None else None,
            role=holder.role.value if holder is not None else None,
            signed_in=isinstance(holder, Session),
            may_cut=isinstance(holder, Session) and self._may_cut(holder),
            is_counted=self._counts_use and is_debater,
            may_request=self._takes_requests and is_debater,
            cart_cap=self._cart_cap,
            pocket_default=DOWNLOAD_POCKET_DEFAULT,
            pocket_max_length=DOWNLOAD_POCKET_MAX_LENGTH,
            **context,
        )
        return HTMLResponse(page, status_code=status_code)
