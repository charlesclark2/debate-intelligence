"""The tub's look is the team website's, and stays so (`v1-e39-t40`).

The tub is deployed without the website, so it carries its own copies of the website's colors and logo.
These tests read the website's own files and fail when a copy differs. They also hold what the shared
frame does on every page: the menu, and a script and stylesheet served without their comments.

What only a browser shows is in `browser/test_tub_look_in_chromium.py`.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import replace
from importlib.resources import files
from pathlib import Path
from typing import Any, Final

import pytest

from debate_api.pages import load_app_script, load_app_stylesheet, load_logo

SITE: Final = Path(__file__).resolve().parents[3] / "site"
TOKENS: Final = SITE / "src" / "styles" / "tokens.css"
WEBSITE_LOGO: Final = SITE / "public" / "brand" / "wfb-mark-white-knockout.png"
STATIC: Final = files("debate_api").joinpath("static")
STYLESHEET: Final = STATIC.joinpath("app.css").read_text()

FROM_THE_WEBSITE: Final = {
    "--white": "--color-surface",
    "--navy": "--color-brand-navy",
    "--accent": "--color-brand-accent",
    "--light": "--color-brand-light",
    "--warm": "--color-brand-warm",
    "--tint": "--color-surface-panel",
    "--line": "--color-border",
    "--muted": "--color-text-body",
    "--edge": "--color-text-muted",
    "--focus": "--color-focus-ring",
}
"""Each color the tub takes from the website, app.css's name for it and then tokens.css's."""

THE_TUBS_OWN: Final = {
    "--text",
    "--problem",
    "--problem-tint",
    "--label",
    "--label-edge",
    "--label-tint",
    "--found",
}
"""Colors the website has none of: a card's words, a refusal, the label on a card, and a found word."""


def colors(css: str) -> dict[str, str]:
    """The first `:root` block's names, each with the color it comes to."""
    block = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL).split(":root {", 1)[1].split("}", 1)[0]
    written = dict(re.findall(r"(--[\w-]+):\s*([^;]+);", block))

    def resolved(value: str) -> str:
        named = re.fullmatch(r"var\((--[\w-]+)\)", value)
        return resolved(written[named.group(1)]) if named else value.lower()

    return {name: resolved(value) for name, value in written.items()}


def test_the_tubs_colors_are_the_websites_and_each_is_named_once() -> None:
    tub, site = colors(STYLESHEET), colors(TOKENS.read_text())

    assert {name: tub[name] for name in FROM_THE_WEBSITE} == {
        name: site[token] for name, token in FROM_THE_WEBSITE.items()
    }
    assert set(tub) == set(FROM_THE_WEBSITE) | THE_TUBS_OWN
    # A color anywhere else is a card's own: the classes debate_core.domain.search_card_html writes.
    elsewhere = STYLESHEET.split(":root {", 1)[1].split("}", 1)[1]
    rules = re.findall(r"([^{}]+)\{[^{}]*#[0-9a-fA-F]{3,8}\b[^{}]*\}", re.sub(r"/\*.*?\*/", "", elsewhere))
    assert [rule.strip() for rule in rules if not re.match(CARD_CLASS, rule.strip())] == []


def test_the_cut_pages_take_every_color_from_app_css_by_its_name() -> None:
    """`cut.css` is a second stylesheet: a color written there as a number would keep to nothing."""
    css = re.sub(r"/\*.*?\*/", "", STATIC.joinpath("cut.css").read_text(), flags=re.DOTALL)
    # What a rule that paints says, beside a length and a color's name in app.css.
    painted = re.findall(r"[{;]\s*((?:color|background|border|outline|box-shadow)[\w-]*):\s*([^;}]+)", css)
    others = {
        (rule, word)
        for rule, value in painted
        if not rule.endswith(("radius", "width"))
        for word in re.sub(r"var\(--[\w-]+\)", "", value).split()
        if not re.fullmatch(r"[\d.]+(?:px|rem)?|solid|inset", word)
    }

    assert len(painted) >= 5 and others == set()
    assert "--" not in re.sub(r"var\(--[\w-]+\)", "", css), "it names no color of its own"
    assert set(re.findall(r"var\((--[\w-]+)\)", css)) <= set(colors(STYLESHEET))


CARD_CLASS: Final = r"\.card-(?:undertag|analytic|highlight-\w+)$"


@pytest.mark.parametrize(
    ("foreground", "background", "ratio", "least"),
    [
        ("--white", "--navy", 12.71, 4.5),
        ("--light", "--navy", 6.51, 4.5),
        ("--navy", "--white", 12.71, 4.5),
        ("--navy", "--tint", 11.02, 4.5),
        ("--accent", "--white", 8.04, 4.5),
        ("--accent", "--tint", 6.97, 4.5),
        ("--muted", "--white", 6.94, 4.5),
        ("--muted", "--tint", 6.01, 4.5),
        # A warning on a finished cut: its words, and the link and the small note in them.
        ("--text", "--label-tint", 16.22, 4.5),
        ("--accent", "--label-tint", 7.49, 4.5),
        ("--muted", "--label-tint", 6.46, 4.5),
        # Lines, not words: a field's edge, the bar under the part of a report that is open, and a
        # warning's edge on each side of it.
        ("--edge", "--white", 4.31, 3.0),
        ("--warm", "--white", 4.18, 3.0),
        ("--label-edge", "--white", 6.33, 3.0),
        ("--label-edge", "--label-tint", 5.90, 3.0),
    ],
)
def test_each_pair_of_the_tubs_colors_has_the_contrast_the_website_states(
    foreground: str, background: str, ratio: float, least: float
) -> None:
    """The ratios are written from tokens.css's own table, but for the pairs with a color the website has
    none of. The focus ring is navy on white and on the tint, and light on navy."""

    def luminance(color: str) -> float:
        channels = [int(color[at : at + 2], 16) / 255 for at in (1, 3, 5)]
        linear = [one / 12.92 if one <= 0.04045 else ((one + 0.055) / 1.055) ** 2.4 for one in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    tub = colors(STYLESHEET)
    darker, lighter = sorted((luminance(tub[foreground]), luminance(tub[background])))

    measured = (lighter + 0.05) / (darker + 0.05)
    assert round(measured, 2) == ratio and measured >= least


def test_the_logo_is_a_copy_of_the_websites_served_at_its_hash(auth_world: Any) -> None:
    """A new logo on the website fails this. Make the copy again from the website's file, 147 by 88
    pixels, white with its transparency in sixteen steps so that it stays about 2 KB, look at it on
    navy, and write the new file's SHA-256 here."""
    assert hashlib.sha256(WEBSITE_LOGO.read_bytes()).hexdigest() == (
        "f5c98fc6948356bb341701d05ca1a69d0eedb81c2324241e32176a273cbe367a"
    )
    logo = load_logo()
    assert logo.content[:8] == b"\x89PNG\r\n\x1a\n" and len(logo.content) < 2_100
    assert [int.from_bytes(logo.content[at : at + 4]) for at in (16, 20)] == [147, 88]

    served = auth_world.new_browser().get(logo.path)

    assert (served.status_code, served.content) == (200, logo.content)
    assert served.headers["content-type"] == "image/png"
    assert served.headers["cache-control"] == "public, max-age=31536000, immutable"


def test_the_script_and_stylesheet_are_served_without_their_comments_and_nothing_else_is_gone() -> None:
    """The browser suite holds the other half for the stylesheet: a browser reads the same rules in both."""
    css, script = load_app_stylesheet().content.decode(), load_app_script().content.decode()
    source = STATIC.joinpath("app.js").read_text()

    assert "/*" in STYLESHEET and "/*" not in css
    assert "".join(css.split()) == "".join(re.sub(r"/\*.*?\*/", "", STYLESHEET, flags=re.DOTALL).split())
    kept = [line for line in source.splitlines() if not line.lstrip().startswith("//")]
    assert len(kept) < len(source.splitlines()) and script.splitlines() == kept
    # Text over several lines could hold a line that only looks like a comment. The script has none.
    assert all(line.count("`") % 2 == 0 for line in source.splitlines())


MENU: Final = {
    "/": "Search",
    "/landscape": "Landscape",
    "/account": "Your account",
    "/coach": "Coach",
}


def menu_of(page: str) -> str:
    return page.split("<ul>", 1)[1].split("</header>", 1)[0]


@pytest.mark.parametrize("path", list(MENU))
def test_the_menu_marks_the_page_it_is_on_and_ends_with_the_team_website(auth_world: Any, path: str) -> None:
    auth_world.login.add_account("coach.one", "coach")
    auth_world.use_session(auth_world.session_for("coach.one"))

    menu = menu_of(auth_world.browser.get(path).text)

    assert re.findall(r'aria-current="page">([^<]+)<', menu) == [MENU[path]]
    links = re.findall(r"<li><a [^>]*>([^<]+)</a></li>", menu)
    assert links == ["Search", "Landscape", "Your account", "Coach", "Team website"]
    website = '<li><a href="https://example.test/">Team website</a></li>\n</ul>\n<form'
    assert website in menu, "a plain link, just before Sign out"


@pytest.mark.parametrize(
    ("origin", "website"),
    [
        ("https://tub.wfbdebate.com", "https://wfbdebate.com/"),
        ("https://tub.dev.wfbdebate.com", "https://dev.wfbdebate.com/"),
        ("https://search.wfbdebate.com", None),
        ("https://tub.", None),
    ],
)
def test_the_team_website_is_the_tubs_own_host_without_its_first_word(
    auth_world: Any, origin: str, website: str | None
) -> None:
    configured = replace(auth_world.services.configuration, public_origin=origin)

    assert configured.team_website == website


def test_a_host_that_is_not_the_tubs_has_no_team_website_link(auth_world: Any) -> None:
    from debate_api.app import create_app

    configured = replace(auth_world.services.configuration, public_origin="https://search.example.test")
    auth_world.app = create_app(replace(auth_world.services, configuration=configured))
    auth_world.browser = auth_world.new_browser()
    auth_world.signed_in_student()

    assert "Team website" not in auth_world.browser.get("/").text
