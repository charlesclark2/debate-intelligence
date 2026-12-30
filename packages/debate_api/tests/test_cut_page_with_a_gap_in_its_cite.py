"""The pages of a cut whose card has a gap in its cite: how a person fills it in, what is refused until they
do, and that no page has the value the site could not confirm (`v1-e42-t26`, `v1-e42-t27`, the coach's words
of 2026-12-28).

Each card here still holds what the page guessed, which the worker takes out before it stores one
(`packages/debate_core/tests/application/test_cut_job_on_a_page_with_a_gap_in_its_cite.py`): no page may show
it even then. Every name, title and date is made up.
"""

from __future__ import annotations

import html
import io
import logging
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final
from urllib.parse import quote_plus

import docx
import pytest

from debate_core.domain import Card, CitationField, CitationFieldSource, VerificationStatus
from debate_core.testing.builders import build_card, build_citation
from debate_core.testing.docx_builder import build_docx, paragraph_xml, run_xml

from .test_cut_job_routes import OpenCutting, as_answered
from .test_cut_page import finished, markup, words

CHECKED: Final = (
    "An AI model chose this passage and wrote the tag. The card's words were checked against the article. "
)
UNFINISHED_FIRST: Final = CHECKED + (
    "The cite is not finished, so this card can't be copied or downloaded yet. The rest of the cite may be "
    "wrong, so check all of it."
)
JOINED_FIRST: Final = CHECKED + (
    "The cite is not finished, and the rest of it may be wrong, so check all of it before you use this card."
)
NOT_YET: Final = (
    "This card's cite is not finished, so it can't be copied or downloaded yet. Fill in the missing parts on "
    "its page."
)
ASK_YOUR_COACH: Final = "If you aren't sure, ask your coach."
COACH_CAN_SEE: Final = "Your coach can see what you type here for 90 days."
LOOK: Final = "Not confirmed. Look for it in the article."
ALL_FOUR: Final = ("authors", "title", "publication", "published_at")
GUESSES: Final[dict[str, CitationField[Any]]] = {
    "authors": CitationField[tuple[str, ...]](
        value=("Zephyrine Quarrel",), source=CitationFieldSource.HEURISTIC, raw="by Zephyrine Quarrel"
    ),
    "title": CitationField[str](value="Gusts Over Slate", source=CitationFieldSource.HEURISTIC, raw="Gusts"),
    "publication": CitationField[str](value="The Slate Bugle", source=CitationFieldSource.HEURISTIC),
    "published_at": CitationField[datetime](
        value=datetime(1987, 3, 5, tzinfo=UTC), source=CitationFieldSource.HEURISTIC, raw="05/03/1987"
    ),
}
VALUES: Final = ("Zephyrine", "Quarrel", "Gusts", "Bugle", "1987", "March 5", " 87 ", "05/03")
MARKS: Final = {
    "authors": "[ADD AUTHOR]",
    "title": "[ADD TITLE]",
    "publication": "[ADD PUBLICATION]",
    "published_at": "[ADD DATE]",
}


@pytest.fixture
def cutting(auth_world: Any) -> OpenCutting:
    return OpenCutting(auth_world)


def guessing(*gaps: str) -> Card:
    cite = build_citation().evolve(**{name: GUESSES[name] for name in gaps})
    return build_card(verification_status=VerificationStatus.UNVERIFIED, citation=cite)


def finished_with(cutting: OpenCutting, *gaps: str, role: str = "student", joins: bool = False) -> str:
    """The path of debater.one's finished cut, whose file has the marks where the worker's has them."""
    cutting.world.login.add_account("debater.one", role)
    marks = "; ".join(MARKS[name] for name in gaps)
    paragraphs = (run_xml("A tag"), run_xml("Short") + run_xml(f" [{marks}]"), run_xml("The card's text"))
    cutting.document = build_docx("".join(map(paragraph_xml, paragraphs)))
    return finished(cutting, guessing(*gaps), cite_gaps=gaps, joins_distant_parts=joins)


def save(cutting: OpenCutting, path: str, typed: Mapping[str, str], username: str = "debater.one") -> Any:
    session = cutting.student(username)
    encoded = {name: quote_plus(value) for name, value in typed.items()}
    return cutting.world.post(f"{path}/cite", encoded, csrf_token=session.csrf_token)


def seen_by_the_coach(cutting: OpenCutting, path: str) -> tuple[str, str]:
    """The cut's own page and its student's list, as the coach has them."""
    cutting.coach()
    student = cutting.jobs.jobs[path.removeprefix("/cut/")].owner
    return tuple(  # type: ignore[return-value]
        markup(cutting, one)
        for one in (f"/coach{path.replace('/cut/', '/cuts/')}", f"/coach/debaters/{student}")
    )


def cite_in_the_file(document: bytes) -> str:
    return docx.Document(io.BytesIO(document)).paragraphs[1].text


TYPED: Final[dict[str, dict[str, str]]] = {
    "authors": {"authors": "Una Marsh"},
    "title": {"title": "Silt Rises"},
    "publication": {"publication": "Harbor Tides"},
    "published_at": {"year": "2019", "month": "11"},
}
SHOWN: Final = {
    "authors": "Una Marsh",
    "title": "Silt Rises",
    "publication": "Harbor Tides",
    "published_at": "November 2019",
}
LABELS: Final = {
    "authors": {
        "Author": "Full name, as the article gives it. Put a semicolon between two authors.",
        "This is an organization, not a person": "",
        "The article names no author": "",
    },
    "title": {"Title": "As the article gives it."},
    "publication": {"Publication": "The newspaper, journal or site that published it."},
    "published_at": {
        "Year": "Add the month and the day if the article gives them.",
        "Month": "Add the month and the day if the article gives them.",
        "Day": "Add the month and the day if the article gives them.",
        "The article gives no date": "",
    },
}
"""Each field's label, and the help it is read out with, by the part it answers."""


def fields_of(page: str) -> dict[str, tuple[str, str]]:
    """By its label, each field of the cite's form: its help, and the part whose problem it is read with."""
    form = page.split("data-tub-cite-form>", 1)[1].split("</form>", 1)[0]
    helps = dict(re.findall(r'<p id="([^"]+)" class="help">([^<]*)</p>', form))
    parts = dict(re.findall(r'<p id="([^"]+)" class="field-problem" data-tub-cite-problem="([^"]+)">', form))
    labels = dict(re.findall(r'<label for="([^"]+)">([^<]+)</label>', form))
    fields: dict[str, tuple[str, str]] = {}
    for field in re.findall(r"<(?:input|select)\b[^>]*>", form):
        name, read = (re.findall(rf'{which}="([^"]+)"', field)[0] for which in (" id", "aria-describedby"))
        (part,) = [parts[one] for one in read.split() if one in parts]
        fields[labels[name]] = ("".join(helps[one] for one in read.split() if one in helps), part)
    return fields


@pytest.mark.parametrize(
    "gaps", [*((name,) for name in ALL_FOUR), ALL_FOUR], ids=["author", "title", "publication", "date", "all"]
)
def test_a_cut_is_copied_and_downloaded_once_its_student_fills_in_every_gap_in_its_cite(
    cutting: OpenCutting, gaps: tuple[str, ...], caplog: pytest.LogCaptureFixture
) -> None:
    """Before and after, on every page and at both addresses. No answer and no log line has the value the
    site could not confirm, and no log line or audit record has a word that was typed."""
    caplog.set_level(logging.DEBUG)
    path = finished_with(cutting, *gaps)
    cutting.world.audit.records.clear()
    browser, answers = cutting.world.browser, dict[str, str]()

    page, listed = markup(cutting, path), markup(cutting, "/cut")
    refused = [browser.get(path + more) for more in ("/copy", "/card.docx")]
    said = words(page)
    assert (
        said.index(UNFINISHED_FIRST) < said.index("[ADD ") < said.index(LOOK) < said.index("Finish the cite")
    )
    assert said.count(LOOK) == len(gaps) and ASK_YOUR_COACH in said and COACH_CAN_SEE in said
    assert "Check the cite yourself before you use this card." not in said
    assert "data-tub-copy=" not in page and "/card.docx" not in page and "Save the cite" in said
    wanted = {label: (help_, part) for part in gaps for label, help_ in LABELS[part].items()}
    assert fields_of(page) == wanted
    assert "Card ready, cite not finished." in words(listed)
    assert [answer.status_code for answer in refused] == [403, 403]
    assert refused[0].json() == {"message": NOT_YET} and NOT_YET in words(refused[1].text)
    assert cutting.world.audit.records == []
    seen = seen_by_the_coach(cutting, path)
    for shown in map(words, seen):
        assert "The student has not added" in shown and "Card ready, cite not finished" in shown
    answers |= {"page": page, "list": listed, "copy": refused[0].text, "file": refused[1].text}
    answers |= {"coach's page": seen[0], "coach's list": seen[1]}

    saved = save(cutting, path, {name: value for part in gaps for name, value in TYPED[part].items()})

    assert saved.json() == {"location": path}
    page, listed = markup(cutting, path), markup(cutting, "/cut")
    copied, file = browser.get(f"{path}/copy"), browser.get(f"{path}/card.docx")
    seen = seen_by_the_coach(cutting, path)
    said, cite = words(page), copied.json()["text"].splitlines()[1]
    assert f"{CHECKED}You added the " in said and "Check the whole cite before you use this card." in said
    assert "data-tub-copy=" in page and "/card.docx" in page and "Change what you added" in said
    for part in gaps:
        assert f"{SHOWN[part]} Added by you, not confirmed" in said
        assert f"{SHOWN[part]} Added by the student, not confirmed" in words(seen[0])
    assert cite in said and cite in words(seen[0]) and cite_in_the_file(file.content) == cite
    assert all(SHOWN[part] in cite for part in gaps) and cite.endswith("added by hand, not confirmed]")
    assert "[ADD" not in said + cite and LOOK not in said
    assert "Card ready, you added part of the cite." in words(listed)
    for shown in map(words, seen):
        assert re.search(r"Added by the student on [A-Z][a-z]+ \d+, not confirmed\.", shown)
        assert "cite not finished" not in shown and "erified" not in shown
    assert "erified" not in said + cite
    answers |= {"page after": page, "list after": listed, "copy after": copied.text, "save": saved.text}
    answers |= {"coach's page after": seen[0], "coach's list after": seen[1], "log": caplog.text}
    assert [(where, value) for where, text in answers.items() for value in VALUES if value in text] == []
    records = "".join(record.to_json() for record in cutting.world.audit.records)
    assert [name for name in ("copied", "downloaded") if f'"cut-{name}"' in records] == [
        "copied",
        "downloaded",
    ]
    kept_out = [value for part in gaps for value in SHOWN[part].split()]
    assert [value for value in kept_out if value in caplog.text + records] == []


def test_a_cut_page_says_the_same_whether_or_not_what_was_typed_is_what_the_site_found(
    cutting: OpenCutting,
) -> None:
    """The guess is still on this card, as it never is on the worker's."""
    said: list[str] = []
    for name in ("Zephyrine Quarrel", "Una Marsh"):
        path = finished_with(cutting, "authors") if not said else said[0]
        assert save(cutting, path, {"authors": name}).json() == {"location": path}
        shown = markup(cutting, path) + "".join(seen_by_the_coach(cutting, path))
        cutting.student("debater.one")
        shown = re.sub(r'(name="tub-csrf" content=")[^"]+', r"\1", shown)
        said += [path] * (not said) + [shown.replace(name, "NAME").replace(name.split()[1], "LAST")]

    assert said[1] == said[2] and "LAST" in said[1]


def test_a_cut_whose_article_gives_no_author_and_no_date_is_given_with_a_cite_that_says_so(
    cutting: OpenCutting,
) -> None:
    path = finished_with(cutting, "authors", "published_at")

    assert save(cutting, path, {"no_author": "yes", "no_date": "yes"}).status_code == 200

    page, cite = (
        markup(cutting, path),
        cutting.world.browser.get(f"{path}/copy").json()["text"].splitlines()[1],
    )
    said = words(page)
    assert "[no author given; " in cite and "; no date; " in cite and "added by hand" not in cite
    assert cite in said and cite == cite_in_the_file(cutting.world.browser.get(f"{path}/card.docx").content)
    assert f"{CHECKED}Check the whole cite before you use this card." in said
    for name in ("The article names no author", "The article gives no date"):
        assert f"{name} Added by you, not confirmed" in said
    assert len(re.findall(r'type="checkbox"[^>]* checked>', page)) == 2
    coachs = words(seen_by_the_coach(cutting, path)[0])
    assert "Author The student says that the article names no author" in coachs
    assert "Date The student says that the article gives no date" in coachs
    cutting.student("debater.one")
    assert "Card ready. Asked for" in words(markup(cutting, "/cut")), "nothing was typed in"


@pytest.mark.parametrize(
    ("typed", "problems"),
    [
        (
            {"title": "Gusts"},
            {
                "authors": "Fill in the author, or say that the article names none.",
                "published_at": "Fill in the year, or say that the article gives no date.",
            },
        ),
        (
            {"title": "Gusts", "authors": "Una", "year": "2019", "month": "2", "day": "30"},
            {"published_at": "That isn't a date an article can have. Check it."},
        ),
        (
            {"title": "a" * 501, "authors": "Una", "year": "2019"},
            {"title": "That is too long, or has a character this site can't use. Type it again."},
        ),
        ({"title": "Gusts", "no_author": "yes", "no_title": "yes"}, None),
        ({"title": "Gusts", "publication": "Bugle", "no_author": "yes", "no_date": "yes"}, None),
        ({"title": "a" * 40_000}, None),
    ],
    ids=[
        "two-empty",
        "february-30",
        "too-long",
        "a-title-has-no-such-answer",
        "no-gap-there",
        "longer-than-the-form",
    ],
)
def test_a_cut_page_refuses_what_a_cite_may_not_say_with_a_sentence_for_each_part(
    cutting: OpenCutting, typed: dict[str, str], problems: dict[str, str] | None
) -> None:
    path = finished_with(cutting, "authors", "title", "published_at")

    answer = save(cutting, path, typed)

    refused = {"message": " ".join(problems.values()), "problems": problems} if problems else None
    assert answer.status_code == 400
    assert answer.json() == (refused or {"message": "Reload the page and try again."})
    assert cutting.world.browser.get(f"{path}/copy").status_code == 403


def test_markup_typed_into_a_cuts_cite_is_plain_text_on_every_page_and_in_the_copy_and_the_file(
    cutting: OpenCutting,
) -> None:
    hostile = '"><script>alert(1)</script>&amp;<b>'
    path = finished_with(cutting, "title", "publication")

    assert save(cutting, path, {"title": hostile, "publication": hostile}).status_code == 200

    copied = cutting.world.browser.get(f"{path}/copy").json()
    file = cutting.world.browser.get(f"{path}/card.docx").content
    page = markup(cutting, path)
    shown = [page, copied["html"], *seen_by_the_coach(cutting, path)]
    assert [text for text in shown if "<script>alert" in text or "&amp;<b>" in text] == []
    cite = copied["text"].splitlines()[1]
    assert cite.count(hostile) == 2 and cite_in_the_file(file) == cite
    fields = re.findall(r'<input id="cite-(?:title|publication)"[^>]*? value="([^"]*)"', page)
    assert [html.unescape(value) for value in fields] == [hostile, hostile]


def test_only_who_asked_for_a_cut_may_fill_in_its_cite(cutting: OpenCutting) -> None:
    path = finished_with(cutting, "title")
    nobodys = as_answered(save(cutting, f"/cut/{'f' * 32}", {"title": "Gusts"}))
    asked = (save(cutting, path, {"title": "Gusts"}, "debater.two"),)
    cutting.world.login.add_account("the.coach", "coach")
    asked += (save(cutting, path, {"title": "Gusts"}, "the.coach"),)

    assert [as_answered(answer) for answer in asked] == [nobodys, nobodys] and nobodys[0] == 404
    assert cutting.jobs.jobs[path.removeprefix("/cut/")].cite_answers is None
    cutting.student("debater.one")
    assert "data-tub-cite-form" in markup(cutting, path)
    to_the_coach = seen_by_the_coach(cutting, path)[0].split('<main id="main">')[1].split("</main>")[0]
    assert not re.search(r"data-tub-cite-form|<input|<textarea|<select", to_the_coach)


@pytest.mark.parametrize("role", ["student", "coach"])
def test_a_joined_cuts_cite_is_finished_by_a_coach_and_by_no_student(cutting: OpenCutting, role: str) -> None:
    path = finished_with(cutting, "authors", "published_at", role=role, joins=True)
    is_coach = role == "coach"

    page = markup(cutting, path)
    saved = save(cutting, path, {"authors": "Una Marsh", "no_date": "yes"})

    said = words(page)
    assert ("data-tub-cite-form" in page) is is_coach and "Copy card" not in page
    assert (UNFINISHED_FIRST in said, JOINED_FIRST in said) == (is_coach, not is_coach)
    assert ASK_YOUR_COACH not in said and COACH_CAN_SEE not in said
    assert said.count(LOOK) == 2 and "[ADD AUTHOR] [ADD YEAR]" in said
    assert ("Card ready, you added part of the cite." in words(markup(cutting, "/cut"))) is is_coach
    given = [cutting.world.browser.get(path + more).status_code for more in ("/copy", "/card.docx")]
    assert (saved.status_code, given) == ((200, [200, 200]) if is_coach else (403, [403, 403]))
    if not is_coach:
        assert "far apart" in saved.json()["message"]
        for shown in map(words, seen_by_the_coach(cutting, path)):
            assert "This card is also joined, so the student is not asked to add them." in shown


def test_a_cut_with_a_gap_still_names_the_other_parts_of_its_cite_to_check(cutting: OpenCutting) -> None:
    """Credentials are never a gap: they show, and are named, as they are on a card with none."""
    written = CitationField[str](value="Keeper of stone", source=CitationFieldSource.MODEL, raw="its bio")
    card = guessing("published_at")
    card = card.evolve(citation=card.citation.evolve(author_credentials=written))

    said = words(markup(cutting, finished(cutting, card, cite_gaps=("published_at",))))

    assert "(Keeper of stone)" in said
    assert "Check the author's credentials" in said and "Check the author and" not in said


def test_a_cut_record_from_before_gaps_were_marked_opens_as_it_did(cutting: OpenCutting) -> None:
    """It names no gap, so an UNVERIFIED card under it is one nobody may be shown."""
    path = finished(cutting, guessing("published_at"))

    said = words(markup(cutting, path))

    assert "The card is no longer available. Cut it again." in said and "[ADD" not in said
    assert "Card ready, cite not finished" not in words(markup(cutting, "/cut"))
