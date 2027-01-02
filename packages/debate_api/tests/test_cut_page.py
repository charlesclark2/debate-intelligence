"""The Cut a card page: the form, a job's own page, its card, Copy card, the Word file and the removal.

`v1-e42-t04`. Every sentence, article and account is made up. The routes' gate, limits and refusals are
`test_cut_job_routes.py`'s, and what a browser does is `browser/test_cut_page_in_chromium.py`'s.
"""

from __future__ import annotations

import html
import re
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, Final

import pytest

from debate_core.application import cite_choice
from debate_core.application.cut_jobs import page_words
from debate_core.application.cut_jobs.choices import CutChoices, what_a_card_type_shows
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutStage, failure_message
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.domain import Card, Citation, CitationField, CitationFieldSource, VerificationStatus
from debate_core.domain.citation import DatedCredential
from debate_core.evidence.card_types import CardType
from debate_core.evidence.manifest import SnapshotReference
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind, Uncheckable
from debate_core.testing.builders import build_card, build_citation, build_source_snapshot
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH

from .page_parts import card_parts
from .test_cut_job_routes import SENTENCE, TOPICS, UNTYPED, WORD_FILE, OpenCutting, as_answered

HOSTILE: Final = "<script>alert(1)</script> \"quoted\" & 'more'"
TYPED: Final = CutChoices(
    topics=TOPICS, card_types=(CardType.LINK, CardType.IMPACT), sent_to=ModelCompany.AMAZON
)
BY_ANTHROPIC: Final = CutChoices(topics=TOPICS, card_types=(), sent_to=ModelCompany.ANTHROPIC)
CARD_PATHS: Final = ("", "/status", "/copy", "/card.docx")


@pytest.fixture
def cutting(auth_world: Any) -> OpenCutting:
    return OpenCutting(auth_world)


def verified(**changes: Any) -> Card:
    return build_card(verification_status=VerificationStatus.VERIFIED, **changes)


def confirmed_cite(**changes: Any) -> Citation:
    """A cite with every part confirmed but those in `changes`."""
    read_on = CitationField[datetime](value=FAKE_EPOCH, source=CitationFieldSource.RETRIEVAL, verified=True)
    return build_citation(verified=True).evolve(accessed_at=read_on, **changes)


def long_card() -> Card:
    text = "\n".join(f"Paragraph {number} says quarries close early in windy years." for number in range(900))
    return verified(evidence_text=text, evidence_end_offset=len(text))


def card_of(count: int) -> Card:
    """A verified card of `count` words."""
    text = " ".join(["quarry"] * count)
    return verified(evidence_text=text, evidence_end_offset=len(text))


def markup(cutting: OpenCutting, path: str, status: int = 200) -> str:
    answer = cutting.world.browser.get(path)
    assert answer.status_code == status, answer.text
    return str(answer.text)


def words(page: str) -> str:
    """What a page's `main` says, its tags gone and its white space one space each."""
    main = page.split('<main id="main">', 1)[1].split("</main>", 1)[0]
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", main)).split()).replace(" .", ".")


def card_text(page: str) -> str:
    """The card's own words as its page shows them, line ends included."""
    shown = page.split('<div class="card-text">', 1)[1].split("</div>", 1)[0]
    return html.unescape(re.sub(r"<[^>]+>", "", shown.replace("<br>", "\n")))


def finished(cutting: OpenCutting, card: Card | None = None, **end: Any) -> str:
    """The path of a finished job of debater.one's, who is in the browser."""
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.end(job_id, card=card or verified(), **end)
    return f"/cut/{job_id}"


# ------------------------------------------------------------------------------------------------
# The form
# ------------------------------------------------------------------------------------------------


def test_the_cut_page_takes_a_sentence_a_link_and_a_topic_and_its_form_starts_a_job(
    cutting: OpenCutting,
) -> None:
    session = cutting.student("debater.one")

    page = markup(cutting, "/cut")

    assert '<form method="post" action="/cut"' in page
    names = re.findall(r'<(?:input|textarea|select)\b[^>]*\bname="([^"]+)"', page)
    assert names == ["token", "sentence", "link", "topic"]
    assert re.findall(r'<option value="([^"]*)"', page) == ["", *(topic.topic_id for topic in TOPICS)]
    token = re.search(r'name="token" value="([^"]+)"', page)
    assert token is not None
    assert token[1] not in markup(cutting, "/cut"), "each form is a new cut"
    assert cutting.submit(session, token=token[1]).status_code == 202


@pytest.mark.parametrize(
    ("promoted", "does"),
    [
        (None, "An AI model chooses the passage and writes the tag."),
        (
            "1.1.0",
            "An AI model chooses the passage, writes the tag, and looks in the article for the author's "
            "credentials.",
        ),
    ],
)
def test_the_cut_page_says_what_the_ai_does_and_what_not_to_type(
    cutting: OpenCutting, monkeypatch: pytest.MonkeyPatch, promoted: str | None, does: str
) -> None:
    """The second is the coach's of 2026-12-31, and is said only once the worker does it (`v1-e42-t10`)."""
    monkeypatch.setattr(cite_choice, "PROMOTED_CITE_CHOOSE_VERSION", promoted)
    cutting.student("debater.one")

    said = words(markup(cutting, "/cut"))

    assert f"or uses the one you link. {does} The card's words are then checked" in said
    assert "Check the card and its cite yourself before you use them." in said
    assert "Don't type anyone's name, and don't paste another team's card." in said
    assert "If a card looks wrong, tell your coach." in said
    assert "Each one stays on your list for 7 days." not in said, "there is nothing on it yet"


@pytest.mark.parametrize("on", [True, False], ids=["the-form", "turned-off"])
def test_the_cut_page_says_above_the_form_every_time_what_the_coach_can_see(
    cutting: OpenCutting, on: bool
) -> None:
    """The coach's words of 2026-12-27 (`v1-e42-t23`)."""
    finished(cutting)
    cutting.jobs.on = on

    page = markup(cutting, "/cut")

    said = words(page)
    assert (
        "Your coach can see everything you cut here: your sentence, your link and the card. Your coach can "
        "see it for 90 days, even if you take it off your list. Use this for debate work only."
    ) in said
    assert "Each one stays on your list for 7 days." in said
    assert "only to you" not in said
    if on:
        assert page.index("Your coach can see everything") < page.index("data-tub-cut-form")


@pytest.mark.parametrize(
    ("choices", "there", "not_there"),
    [(UNTYPED, "Amazon", "Anthropic"), (BY_ANTHROPIC, "Anthropic", "Amazon")],
    ids=["bedrock", "anthropic"],
)
def test_the_cut_page_names_the_company_of_the_route_in_force(
    cutting: OpenCutting, choices: CutChoices, there: str, not_there: str
) -> None:
    cutting.student("debater.one")
    cutting.choices = choices

    said = words(markup(cutting, "/cut"))

    assert f"Your sentence and the article are sent to {there}, which runs the AI" in said
    assert ("keeps nothing" in said, "30 days" in said) == (there == "Amazon", there == "Anthropic")
    assert not_there not in said


def test_the_cut_page_has_no_type_picker_where_no_typed_prompt_is_pinned(cutting: OpenCutting) -> None:
    cutting.student("debater.one")

    page = markup(cutting, "/cut")

    assert 'name="type"' not in page
    assert "ritik" not in page and "type of card" not in page.lower()


def test_the_cut_page_has_the_student_choose_a_type_where_types_are_offered(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")
    cutting.choices = TYPED

    page = markup(cutting, "/cut")
    radios = re.findall(r'<input\b[^>]*name="type"[^>]*>', page)

    assert [re.search(r'value="([^"]+)"', radio)[1] for radio in radios] == ["link", "impact"]  # type: ignore[index]
    assert all(" required" in radio and "checked" not in radio for radio in radios), "it suggests none"
    said = words(page)
    assert all(what_a_card_type_shows(offered) in said for offered in TYPED.card_types)
    assert "These types can't be cut here yet: uniqueness, internal link, answers, kritik." in said

    untyped = cutting.submit(session)
    kritik = cutting.submit(session, type="kritik")
    assert (untyped.status_code, untyped.json()) == (400, {"message": "Choose a card type."})
    assert kritik.status_code == 400 and "can't be cut here yet" in kritik.json()["message"]
    assert (cutting.jobs.jobs, cutting.jobs.submissions, cutting.jobs.tallies) == ({}, {}, {})
    assert cutting.submit(session, type="link").status_code == 202


@pytest.mark.parametrize(
    ("cut", "said"),
    [(0, "You have 2 cuts left today."), (1, "You have 1 cut left today.")],
)
def test_the_cut_page_counts_the_cuts_left_in_cuts(cutting: OpenCutting, cut: int, said: str) -> None:
    session = cutting.student("debater.one")
    for number in range(cut):
        cutting.end(cutting.submitted(session, token=f"synthetic-token-{number:04}"), card=verified())

    page = markup(cutting, "/cut")

    assert said in words(page)
    assert "$" not in page


def test_the_cut_page_takes_no_sentence_when_no_cut_would_be_accepted(cutting: OpenCutting) -> None:
    session = cutting.student("debater.one")

    def closed_saying(text: str) -> None:
        page = markup(cutting, "/cut")
        assert text in words(page)
        assert 'name="sentence"' not in page

    first = cutting.submitted(session)
    closed_saying("You have a cut running. Wait for it to finish before you start another.")
    cutting.end(first, card=None, failure=CutFailure.NO_VERIFIED_CARD)
    # Dead workers: each keeps its whole reservation.
    cutting.world.clock.advance(timedelta(minutes=1))
    for number in (2, 3):
        cutting.submit(session, token=f"synthetic-token-000{number}")
        cutting.world.clock.advance(timedelta(minutes=12))
    cutting.student("debater.one")
    closed_saying("You've used today's cuts. You can cut again tomorrow.")
    cutting.jobs.on = False
    closed_saying("Your coach has turned off card cutting for now.")


PAST_LIMIT: Final = re.compile(
    r"<div [^>]*data-tub-past-limit(?P<hidden> hidden)?>(?P<inside>.*?)</p>\n</div>", re.S
)


def cuts_made(cutting: OpenCutting, session: Any, count: int) -> None:
    for number in range(count):
        cutting.end(
            cutting.submitted(session, token=f"synthetic-token-{number:04}"),
            card=verified(),
            cost=CutCost(90_000),
        )


def test_the_cut_page_offers_the_coach_one_more_cut_only_once_a_limit_is_reached(auth_world: Any) -> None:
    """`v1-e42-t18`."""
    cutting = OpenCutting(auth_world, caps=WEB_CUT_CAPS["dev"])
    session = cutting.coach()
    cuts_made(cutting, session, 2)

    within = markup(cutting, "/cut")
    offered = PAST_LIMIT.search(within)
    assert offered is not None and offered["hidden"]
    assert " disabled" in offered["inside"], "a hidden box holds nothing up"
    assert "$" not in within and "limit of" not in within

    cutting.end(
        cutting.submitted(session, token="synthetic-token-0003"), card=verified(), cost=CutCost(90_000)
    )
    page = markup(cutting, "/cut")
    offered = PAST_LIMIT.search(page)
    assert offered is not None and not offered["hidden"]
    (box,) = re.findall(r'<input[^>]*name="past_limit"[^>]*>', offered["inside"])
    assert " required" in box and " disabled" not in box and " checked" not in box
    said = words(page)
    assert (
        "You have reached your limit of 3 cuts a day. So far today: 3 cuts counted and $0.27 spent. "
        "Cut one more card past my limit This is for one cut only. The limit on what a cut may cost and the "
        "site's money for the day and the month still hold."
    ) in said
    assert 'name="sentence"' in page and "You can cut again tomorrow" not in said


@pytest.mark.parametrize("who", ["student-in-dev", "student-in-prod", "coach-in-prod"])
def test_the_cut_page_at_the_limit_is_closed_with_no_choice_and_no_dollar_to_anyone_else(
    auth_world: Any, who: str
) -> None:
    role, _, environment = who.partition("-in-")
    cutting = OpenCutting(auth_world, caps=WEB_CUT_CAPS[environment])
    session = cutting.coach() if role == "coach" else cutting.student("debater.one")
    before = markup(cutting, "/cut")
    cuts_made(cutting, session, cutting.caps.account_day_cuts)

    page = markup(cutting, "/cut")

    assert "You've used today's cuts. You can cut again tomorrow." in words(page)
    assert 'name="sentence"' in before and 'name="sentence"' not in page
    for shown in (before, page):
        assert "past_limit" not in shown and "past-limit" not in shown and "$" not in shown


def test_the_cut_page_lists_the_students_own_recent_cuts_and_nobody_elses(cutting: OpenCutting) -> None:
    theirs = cutting.submitted(cutting.student("debater.two"), sentence="A+private+sentence")
    session = cutting.student("debater.one")
    failed = cutting.submitted(session, sentence="Basalt+is+cheap")
    cutting.end(failed, failure=CutFailure.NO_ARTICLE_FOUND)
    cutting.world.clock.advance(timedelta(minutes=1))
    done = cutting.submitted(session, token="synthetic-token-0002", sentence="Slate+%3Cb%3E+lasts")
    cutting.end(done, card=verified())

    page = markup(cutting, "/cut")

    assert re.findall(r'href="/cut/([0-9a-f]{32})"', page) == [done, failed]
    assert "Slate &lt;b&gt; lasts" in page
    assert "Card ready" in words(page) and "No card was cut" in words(page)
    assert theirs not in page and "private" not in page


def test_the_cut_page_is_linked_only_for_someone_who_may_cut(cutting: OpenCutting) -> None:
    link = '<a href="/cut">Cut a card</a>'
    cutting.student("debater.one")
    assert link in cutting.world.browser.get("/account").text
    cutting.student("debater.two", granted=False)
    assert link not in cutting.world.browser.get("/account").text


def test_cuts_on_a_topic_the_cut_page_no_longer_offers_go_on_as_before_and_an_open_form_is_accepted(
    cutting: OpenCutting,
) -> None:
    """`v1-e42-t36`: a topic leaves the form by its dates, and nothing else about it changes."""
    leaving, staying = TOPICS
    done = finished(cutting)
    session = cutting.world.session_cookie()
    waiting = cutting.submitted(session, token="synthetic-token-0002", topic=leaving.topic_id)

    cutting.choices = replace(UNTYPED, topics=(staying,))

    form = markup(cutting, "/cut")
    assert set(re.findall(r'href="(/cut/[0-9a-f]{32})"', form)) == {f"/cut/{waiting}", done}
    assert 'class="card-text"' in markup(cutting, done)
    for path in (f"{done}/copy", f"{done}/card.docx"):
        assert cutting.world.browser.get(path).status_code == 200
    assert "data-tub-cut-status" in markup(cutting, f"/cut/{waiting}")
    cutting.end(waiting, card=verified())
    assert 'class="card-text"' in markup(cutting, f"/cut/{waiting}")

    another = cutting.student("debater.two")
    assert re.findall(r'<option value="([^"]+)"', markup(cutting, "/cut")) == [staying.topic_id]
    sent = cutting.submit(another, token="synthetic-token-0003", topic=leaving.topic_id)
    assert sent.status_code == 202
    started = cutting.jobs.jobs[sent.json()["location"].removeprefix("/cut/")]
    assert started.topic_id == leaving.topic_id


@pytest.mark.parametrize("broken", ["choices", "table"])
def test_the_cut_page_that_cannot_be_built_says_to_try_again(cutting: OpenCutting, broken: str) -> None:
    session = cutting.student("debater.one")
    cutting.unreadable = broken == "choices"
    if broken == "table":
        cutting.jobs.failing.add("is_on")

    assert "Card cutting can't be reached right now. Try again in a minute." in words(
        markup(cutting, "/cut", 503)
    )
    assert cutting.submit(session).status_code == 503
    assert cutting.world.browser.get("/account").status_code == 200


# ------------------------------------------------------------------------------------------------
# A job's own page: running, failed
# ------------------------------------------------------------------------------------------------


def test_the_cut_pages_alone_load_their_own_script_and_styles_and_nothing_inline(
    cutting: OpenCutting,
) -> None:
    """A landscape page's allowance has no room for them (`v1-e32-t57`), so no other page carries them."""
    path = finished(cutting)
    state = cutting.world.app.state.pilot
    cut_assets = {state.cut_script.path, state.cut_stylesheet.path}

    for page in (markup(cutting, "/cut"), markup(cutting, path)):
        scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", page, re.DOTALL)
        assert re.findall(r'<script src="([^"]+)" defer>', page) == [
            state.app_script.path,
            state.cut_script.path,
        ]
        assert scripts == ["", ""] and "<style" not in page and " style=" not in page
        assert f'<link rel="stylesheet" href="{state.cut_stylesheet.path}">' in page
    account = markup(cutting, "/account")
    assert 'href="/cut"' in account and not [asset for asset in cut_assets if asset in account]
    code = state.cut_script.content.decode()
    assert re.findall(r"fetch\(([^,]+),", code) == ["path"]
    assert 'if (!path.startsWith("/") || path.startsWith("//"))' in code
    assert "://" not in code and "innerHTML" not in code


def test_a_running_jobs_cut_page_shows_its_progress_and_where_the_script_asks_again(
    cutting: OpenCutting,
) -> None:
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.jobs.claim(job_id, claim_id="a-claim", now=cutting.world.clock())
    cutting.jobs.record_stage(job_id, claim_id="a-claim", stage=CutStage.CHECKING)

    page = markup(cutting, f"/cut/{job_id}")

    assert f'data-tub-cut-status="/cut/{job_id}/status"' in page
    assert "Checking the card's words against the article." in words(page)
    assert SENTENCE in words(page)
    assert "/delete" not in page, "a running cut cannot be removed"


def test_a_cut_page_says_what_to_do_when_a_cut_reached_its_own_spending_limit(cutting: OpenCutting) -> None:
    """The coach's words of 2026-12-27, exactly (`v1-e42-t25`)."""
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.end(job_id, failure=CutFailure.LIMIT_REACHED)

    assert (
        "This cut reached its spending limit before a card was finished. That usually means the article is "
        "very long. Try a shorter article. If you gave a link, you can also show it to your coach."
    ) in words(markup(cutting, f"/cut/{job_id}"))


@pytest.mark.parametrize(
    "failure", [CutFailure.NO_ARTICLE_FOUND, CutFailure.MODEL_DECLINED, CutFailure.CITE_NOT_CONFIRMED]
)
def test_a_failed_jobs_cut_page_says_why_in_plain_words(cutting: OpenCutting, failure: CutFailure) -> None:
    job_id = cutting.submitted(cutting.student("debater.one"))
    cutting.end(job_id, failure=failure)

    page = markup(cutting, f"/cut/{job_id}")

    assert failure_message(failure) in words(page)
    assert failure.value not in page
    assert "data-tub-cut-status" not in page and "data-tub-copy=" not in page
    assert f'action="/cut/{job_id}/delete"' in page


# ------------------------------------------------------------------------------------------------
# The card
# ------------------------------------------------------------------------------------------------


def test_a_finished_jobs_cut_page_shows_the_card_and_the_article_it_came_from(cutting: OpenCutting) -> None:
    card = verified()
    article = build_source_snapshot(canonical_url="https://journal.example.org/methane?a=1&b=2")
    path = finished(cutting, card, article=article, passage=PassageCounts())

    page = markup(cutting, path)
    said = words(page)
    shown = FinishedCard.of(card, SnapshotReference.of(article))

    assert "An AI model chose this passage and wrote the tag." in said
    assert "The card's words were checked against the article." in said
    assert "Check the cite yourself before you use this card." in said
    for part in (shown.tag, shown.cite, shown.title, shown.publication, shown.authors, shown.published):
        assert part is not None and " ".join(part.split()) in said
    assert '<a href="https://journal.example.org/methane?a=1&amp;b=2" target="_blank" rel="noopener' in page
    assert " ".join(shown.text.split()) in said
    assert "Disclosed evidence" not in page
    assert f'data-tub-copy="{path}/copy"' in page and f'href="{path}/card.docx"' in page


CHECKED: Final = "An AI model chose this"
TAG_AND_CITE: Final = ["card-tag", "card-cite-line"]
TEXT_AND_ARTICLE: Final = ["card-text", "The article it came from", "article-facts"]
LACKING: Final = PassageCounts((MissingCount(TextKind.HEADING, 1, 30),), may_be_only_an_abstract=True)
WRITTEN: Final = CitationField[str](value="Keeper of stone", source=CitationFieldSource.MODEL, raw="its bio")


@pytest.mark.parametrize(
    ("role", "unsure", "end", "above", "about_the_cite"),
    [
        ("student", {}, {}, ["card-actions"], []),
        ("student", {"author_credentials": CitationField[str]()}, {}, ["card-actions"], ["no-credentials"]),
        (
            "coach",
            {"author_credentials": WRITTEN},
            {"passage": LACKING, "every_word_underlined": True, "joins_distant_parts": True},
            ["short-text", "missing-text", "joined", "every-word", "long-card", "card-actions"],
            ["cite-check"],
        ),
        ("student", {}, {"joins_distant_parts": True}, ["joined"], []),
        (
            "student",
            {"published_at": CitationField[datetime]()},
            {"passage": LACKING, "every_word_underlined": True, "cite_gaps": ("published_at",)},
            ["short-text", "missing-text", "every-word", "long-card", "Finish the cite", "cite-form"],
            [],
        ),
        (
            "student",
            {"published_at": CitationField[datetime]()},
            {"passage": LACKING, "cite_gaps": ("published_at",), "filled_in": {"no_date": "yes"}},
            ["short-text", "missing-text", "long-card", "card-actions", "cite-change"],
            [],
        ),
    ],
    ids=["plain", "no-credentials", "every-warning", "joined", "cite-to-finish", "cite-changed"],
)
def test_a_cut_page_has_every_warning_then_the_box_then_the_tag_the_cite_and_the_text_together(
    cutting: OpenCutting,
    role: str,
    unsure: dict[str, Any],
    end: dict[str, Any],
    above: list[str],
    about_the_cite: list[str],
) -> None:
    """`v1-e42-t42`. Nobody can copy a card before its page has shown every warning. The form that finishes
    a cite has the box's place."""
    status = VerificationStatus.UNVERIFIED if "cite_gaps" in end else VerificationStatus.VERIFIED
    card = card_of(751 if "passage" in end else 750).evolve(
        citation=confirmed_cite(**unsure), verification_status=status
    )
    cutting.world.login.add_account("debater.one", role)
    filled_in = end.get("filled_in")
    ended = {"passage": PassageCounts(), **{name: end[name] for name in end if name != "filled_in"}}
    path = finished(cutting, card, **ended)
    if filled_in:
        csrf_token = cutting.world.session_cookie().csrf_token
        assert cutting.world.post(f"{path}/cite", filled_in, csrf_token=csrf_token).status_code == 200

    page = markup(cutting, path)

    assert card_parts(page) == [CHECKED, *above, *TAG_AND_CITE, *about_the_cite, *TEXT_AND_ARTICLE]
    named = '<div class="card-actions" role="group" aria-labelledby="card-tag">'
    assert page.count(named) == page.count("data-tub-copy=") == above.count("card-actions")
    assert page.count("<h1") == 1


@pytest.mark.parametrize(
    ("source", "said"),
    [
        (
            CitationFieldSource.MODEL,
            "Check the author's credentials in the article. An AI model wrote them, and this site could not "
            "confirm them.",
        ),
        (
            CitationFieldSource.HEURISTIC,
            "Check the author's credentials. This site could not confirm them.",
        ),
    ],
    ids=["a-model", "no-model"],
)
def test_a_cut_page_names_the_parts_of_the_cite_to_check_and_the_copy_does_not(
    cutting: OpenCutting, source: CitationFieldSource, said: str
) -> None:
    """The credentials have a year in the cite, as the worker's have (`v1-e42-t10`)."""
    confirmed = confirmed_cite()
    written = CitationField[str](value="Professor of stone", source=source, raw="quals from the page's bio")
    dated = DatedCredential(credentials="Professor of stone", bio_year=2018)
    path = finished(
        cutting,
        verified(citation=confirmed.evolve(author_credentials=written, credentials_dated=(dated,))),
    )

    page = markup(cutting, path)

    assert said in words(page)
    assert page.count("Check the author") == 1
    copied = cutting.world.browser.get(path + "/copy").text
    assert "Professor of stone (as of 2018)" in copied and "Professor of stone (as of 2018)" in words(page)
    assert not [word for word in ("confirm", "Check the", "AI model", "unverified") if word in copied]
    whole = markup(cutting, finished(OpenCutting(cutting.world), verified(citation=confirmed)))
    assert "data-tub-cite-check" not in whole and "could not confirm" not in whole


def test_a_cut_page_says_no_credentials_were_found_and_the_card_is_given_without_saying_so(
    cutting: OpenCutting,
) -> None:
    """`v1-e42-t10`. The copy and the Word file are given, and neither has the line."""
    bare = verified(
        citation=build_citation(authors=("Mara Quell",)).evolve(author_credentials=CitationField[str]())
    )
    path = finished(cutting, bare)

    page = markup(cutting, path)

    said = (
        "This site found no credentials for the author. Look for them in the article, or look the author up."
    )
    assert said in words(page)
    copied, file = (cutting.world.browser.get(path + more) for more in ("/copy", "/card.docx"))
    assert (copied.status_code, file.status_code, file.content) == (200, 200, WORD_FILE)
    assert "Mara Quell" in copied.text and "credentials" not in copied.text
    whole = markup(cutting, finished(OpenCutting(cutting.world)))
    assert "data-tub-no-credentials" not in whole and "found no credentials" not in whole


def test_a_cut_page_says_so_where_the_article_named_no_author_or_date(cutting: OpenCutting) -> None:
    bare = verified().evolve(citation=Citation())
    said = words(markup(cutting, finished(cutting, bare)))

    assert said.count("Not found on the article's page") == 4


@pytest.mark.parametrize(
    ("passage", "said"),
    [
        (PassageCounts((MissingCount(TextKind.HEADING, 1, 30),)), "This card is missing 1 section heading"),
        (PassageCounts(uncheckable=Uncheckable.NOT_A_WEB_PAGE), "This card could not be checked"),
        (None, "This card was not checked for missing text."),
    ],
    ids=["missing", "could-not-be-checked", "not-checked"],
)
def test_a_cut_page_warns_of_missing_text_above_the_buttons_and_the_card_still_copies(
    cutting: OpenCutting, passage: PassageCounts | None, said: str
) -> None:
    path = finished(cutting, passage=passage)
    warned = cutting.world.browser.get(path + "/copy").json()

    page = markup(cutting, path)

    warning, copy = page.index("data-tub-missing-text"), page.index("data-tub-copy=")
    assert warning < page.index("Compare the card with the article before you use it.") < copy
    assert copy < page.index("card.docx")
    assert said in words(page)
    assert cutting.world.browser.get(path + "/card.docx").content == WORD_FILE
    whole = finished(OpenCutting(cutting.world), passage=PassageCounts())
    assert cutting.world.browser.get(whole + "/copy").json() == warned, "the warning is on the page alone"


def test_a_cut_page_says_a_card_may_be_from_an_abstract_and_an_older_record_says_nothing(
    cutting: OpenCutting,
) -> None:
    said = (
        "This card was cut from a short text on the article's page, which may be only its abstract. The "
        "whole article is in a PDF."
    )

    path = finished(cutting, passage=PassageCounts(may_be_only_an_abstract=True))

    page = markup(cutting, path)
    assert said in words(page)
    assert page.index("data-tub-short-text") < page.index("data-tub-copy=")
    assert "abstract" not in cutting.world.browser.get(path + "/copy").text
    for older in (PassageCounts(), None):
        assert "data-tub-short-text" not in markup(
            cutting, finished(OpenCutting(cutting.world), passage=older)
        )


EVERY_WORD_SAID: Final = "Every word of this card is underlined, so nothing on it shows what to read."


@pytest.mark.parametrize(
    ("every_word", "count", "warnings"),
    [
        (True, 750, ["every-word"]),
        (False, 750, []),
        (None, 750, []),
        (None, 751, ["long-card"]),
        (True, 1_234, ["every-word", "long-card"]),
    ],
    ids=["every-word", "a-word-bare-and-750-words", "older-record", "older-record-751-words", "both"],
)
def test_a_cut_page_warns_of_every_word_underlined_and_of_a_long_card(
    cutting: OpenCutting, every_word: bool | None, count: int, warnings: list[str]
) -> None:
    path = finished(cutting, card_of(count), passage=PassageCounts(), every_word_underlined=every_word)

    page = markup(cutting, path)

    above_the_buttons = page.split("data-tub-copy=", 1)[0]
    assert (
        re.findall(r'<p class="cut-warning" data-tub-(every-word|long-card)>', above_the_buttons) == warnings
    )
    said = words(page)
    assert (EVERY_WORD_SAID in said) is ("every-word" in warnings)
    assert (f"This card is {count:,} words long." in said) is ("long-card" in warnings)


JOINED_SAID: Final = {
    ("student", True): (
        "This card joins two parts of the article that are far apart, with everything between them, so it "
        "can't be copied or downloaded. Cut it again and ask for one claim."
    ),
    ("student", None): (
        "This site can't tell whether this card joins two distant parts of the article, so it can't be "
        "copied or downloaded. Cut it again."
    ),
    ("coach", True): (
        "This card joins two parts of the article that are far apart, with everything between them. Cut it "
        "again and ask for one claim."
    ),
}
GIVEN_BACK: Final = "This cut doesn't count as one of your cuts for the day."


def finished_for(cutting: OpenCutting, role: str, joins: bool | None, card: Card | None = None) -> str:
    """A finished cut of an account with `role`, now in the browser, that every other warning is true of."""
    cutting.world.login.add_account("debater.one", role)
    short = PassageCounts((MissingCount(TextKind.HEADING, 1, 30),), may_be_only_an_abstract=True)
    return finished(
        cutting, card or card_of(751), passage=short, every_word_underlined=True, joins_distant_parts=joins
    )


@pytest.mark.parametrize(
    ("role", "joins", "kept_back", "other_warnings"),
    [
        ("student", True, True, ["short-text", "missing-text", "cite-check"]),
        ("student", None, True, ["short-text", "missing-text", "every-word", "long-card", "cite-check"]),
        ("student", False, False, ["short-text", "missing-text", "every-word", "long-card", "cite-check"]),
        ("coach", True, False, ["short-text", "missing-text", "every-word", "long-card", "cite-check"]),
        ("coach", None, False, ["short-text", "missing-text", "every-word", "long-card", "cite-check"]),
    ],
    ids=["students", "students-unsaid", "students-other", "coachs", "coachs-unsaid"],
)
def test_a_cut_page_shows_a_card_that_joins_distant_parts_and_a_student_no_button(
    cutting: OpenCutting, role: str, joins: bool | None, kept_back: bool, other_warnings: list[str]
) -> None:
    card = card_of(751)
    path = finished_for(cutting, role, joins, card)

    page = markup(cutting, path)

    said = words(page)
    assert card_text(page) == card.evidence_text, "the whole card is shown"
    warned = re.findall(r'class="cut-warning" data-tub-([a-z-]+)>', page)
    expected = JOINED_SAID.get((role, joins))
    assert [name for name in warned if name != "joined"] == other_warnings
    assert ("joined" in warned) is (expected is not None)
    assert [text for text in JOINED_SAID.values() if text in said] == ([expected] if expected else [])
    assert (GIVEN_BACK in said) is ((role, joins) == ("student", True))
    there = [text in page for text in ("data-tub-copy=", "Copy card", "/copy", "card.docx", "Download .docx")]
    assert there == [not kept_back] * 5
    assert "It doesn't give you a cut back." in said


@pytest.mark.parametrize(("more", "action"), [("/copy", "cut-copied"), ("/card.docx", "cut-downloaded")])
@pytest.mark.parametrize("role", ["student", "coach"])
@pytest.mark.parametrize("joins", [True, None], ids=["yes", "unsaid"])
def test_a_typed_address_gives_a_cut_that_joins_distant_parts_to_the_coach_alone(
    cutting: OpenCutting, joins: bool | None, role: str, more: str, action: str
) -> None:
    card = verified()
    path = finished_for(cutting, role, joins, card)
    cutting.world.audit.records.clear()

    answer = cutting.world.browser.get(path + more)

    recorded = [record.action.value for record in cutting.world.audit.records]
    if role == "coach":
        assert (answer.status_code, recorded) == (200, [action])
        assert answer.content == WORD_FILE or answer.json()["text"].endswith(card.evidence_text)
        return
    assert (answer.status_code, recorded) == (403, [])
    expected = JOINED_SAID[role, joins]
    if more == "/copy":
        assert answer.json() == {"message": expected}
    else:
        assert expected in words(answer.text)
        assert "content-disposition" not in answer.headers
    assert WORD_FILE not in answer.content
    assert card.tag not in answer.text and card.evidence_text[:40] not in answer.text


def test_the_other_answers_about_a_cut_hold_no_part_of_its_card(cutting: OpenCutting) -> None:
    """The status, the list of recent cuts and the removal, of a card kept from its student (`v1-e42-t22`)."""
    card = verified()
    path = finished_for(cutting, "student", True, card)
    csrf_token = cutting.world.session_cookie().csrf_token

    status = cutting.world.browser.get(path + "/status")
    listed = markup(cutting, "/cut")
    removed = cutting.world.post(f"{path}/delete", {}, csrf_token=csrf_token)

    assert status.json() == {"final": True}
    assert path in listed and "Card ready" in words(listed)
    assert removed.json() == {"location": "/cut?done=removed"}
    for answer in (status.text, listed, removed.text):
        assert card.tag not in answer and card.evidence_text[:40] not in answer


def test_a_cut_cards_copy_and_file_are_the_same_with_and_without_its_page_warnings(
    cutting: OpenCutting, monkeypatch: pytest.MonkeyPatch
) -> None:
    card = card_of(751)
    given: list[tuple[Any, bytes]] = []
    for every_word, limit, warned in ((True, 750, 2), (False, 751, 0)):
        monkeypatch.setattr(page_words, "LONG_CARD_WORDS", limit)
        desk = OpenCutting(cutting.world)
        path = finished(desk, card, passage=PassageCounts(), every_word_underlined=every_word)
        assert len(re.findall("data-tub-(?:every-word|long-card)", markup(desk, path))) == warned
        given.append(
            (
                cutting.world.browser.get(path + "/copy").json(),
                cutting.world.browser.get(path + "/card.docx").content,
            )
        )

    assert given[0] == given[1]
    shown = FinishedCard.of(card, SnapshotReference.of(build_source_snapshot()))
    assert given[0][0]["text"] == "\n".join((shown.tag, shown.cite, shown.text))
    assert given[0][1] == WORD_FILE


def test_a_cut_page_has_no_warning_for_a_card_that_lacks_nothing(cutting: OpenCutting) -> None:
    page = markup(cutting, finished(cutting, passage=PassageCounts()))

    assert "data-tub-missing-text" not in page
    assert "missing" not in words(page)


def test_a_cut_pages_copy_and_file_hold_the_tag_the_cite_and_the_text_and_nothing_else(
    cutting: OpenCutting,
) -> None:
    card = verified(tag=f"Methane {HOSTILE}")
    path = finished(cutting, card)
    shown = FinishedCard.of(card, SnapshotReference.of(build_source_snapshot()))

    copied = cutting.world.browser.get(path + "/copy").json()
    file = cutting.world.browser.get(path + "/card.docx")

    assert copied.keys() == {"html", "text"}
    assert copied["text"] == "\n".join((shown.tag, shown.cite, shown.text))
    plain = html.unescape(re.sub(r"<[^>]+>", "", copied["html"].replace("<br>", "\n")))
    assert plain == shown.tag + shown.cite + shown.text
    assert "<script" not in copied["html"] and "<script>" not in markup(cutting, path)
    assert "text-decoration:underline" in copied["html"]
    assert (file.status_code, file.content) == (200, WORD_FILE)
    assert file.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument")
    assert re.fullmatch(r'attachment; filename="[a-z0-9-]+\.docx"', file.headers["content-disposition"])


def test_a_long_card_is_whole_on_its_cut_page_and_in_its_copy(cutting: OpenCutting) -> None:
    card = long_card()
    path = finished(cutting, card)

    page = markup(cutting, path)

    assert card_text(page) == card.evidence_text
    assert "<details" not in page
    assert cutting.world.browser.get(path + "/copy").json()["text"].endswith(card.evidence_text)


def test_an_unverified_cards_text_is_on_no_cut_page_and_in_no_file(cutting: OpenCutting) -> None:
    card = build_card(verification_status=VerificationStatus.UNVERIFIED)
    path = finished(cutting, card)

    answers = [cutting.world.browser.get(path + more) for more in CARD_PATHS]

    assert [answer.status_code for answer in answers] == [200, 200, 404, 404]
    assert failure_message(CutFailure.RESULT_MISSING) in words(answers[0].text)
    for answer in answers:
        assert card.evidence_text[:40] not in answer.text and card.tag not in answer.text
        assert WORD_FILE not in answer.content


def test_a_card_that_cannot_be_opened_right_now_has_a_cut_page_that_says_so(cutting: OpenCutting) -> None:
    path = finished(cutting)
    cutting.results.failing = {"read_manifest", "read_document"}

    page = markup(cutting, path, 503)

    assert "Your card can't be opened right now. Try again in a minute." in words(page)
    assert "data-tub-copy=" not in page and f'action="{path}/delete"' in page
    copied = cutting.world.browser.get(path + "/copy")
    assert (copied.status_code, copied.json()) == (
        503,
        {"message": "Your card can't be opened right now. Try again in a minute."},
    )
    markup(cutting, path + "/card.docx", 503)


def test_a_cut_page_copy_and_file_are_each_recorded_and_the_record_holds_none_of_the_cards_words(
    cutting: OpenCutting,
) -> None:
    card = verified()
    path = finished(cutting, card)
    cutting.world.audit.records.clear()
    markup(cutting, path)
    assert cutting.world.audit.records == [], "only what leaves the site is recorded"

    for more in ("/copy", "/card.docx"):
        assert cutting.world.browser.get(path + more).status_code == 200

    records = cutting.world.audit.records
    assert [record.action.value for record in records] == ["cut-copied", "cut-downloaded"]
    assert {record.cut_job for record in records} == {path.removeprefix("/cut/")}
    written = "".join(record.to_json() for record in records).lower()
    shown = FinishedCard.of(card, SnapshotReference.of(build_source_snapshot()))
    for said in (SENTENCE, shown.tag, shown.title, shown.authors, shown.publication, shown.link, shown.text):
        assert said is not None
        assert not [word for word in re.findall(r"[a-z]{4,}", said.lower()) if word in written], said


def test_a_cut_page_copy_or_file_that_cannot_be_recorded_is_not_given_and_says_so(
    cutting: OpenCutting,
) -> None:
    card = verified()
    path = finished(cutting, card)
    cutting.world.audit.failing = True

    copied = cutting.world.browser.get(path + "/copy")
    file = cutting.world.browser.get(path + "/card.docx")

    said = "Your card can't be opened right now. Try again in a minute."
    assert (copied.status_code, copied.json()) == (503, {"message": said})
    assert file.status_code == 503 and said in words(file.text)
    assert WORD_FILE not in file.content and card.tag not in file.text


# ------------------------------------------------------------------------------------------------
# Taking a cut off the list, and other people's jobs
# ------------------------------------------------------------------------------------------------


def test_a_student_takes_a_cut_off_their_list_and_it_is_gone_for_them_and_not_erased(
    cutting: OpenCutting,
) -> None:
    path = finished(cutting)
    job_id = path.removeprefix("/cut/")
    session = cutting.world.session_cookie()

    answer = cutting.world.post(f"{path}/delete", {}, csrf_token=session.csrf_token)

    assert (answer.status_code, answer.json()) == (200, {"location": "/cut?done=removed"})
    assert (
        list(cutting.jobs.jobs)
        == list(cutting.results.manifests)
        == list(cutting.results.documents)
        == [job_id]
    )
    listed = markup(cutting, "/cut?done=removed")
    assert "The cut is off your list." in words(listed) and path not in listed
    for more in CARD_PATHS:
        assert as_answered(cutting.world.browser.get(path + more)) == as_answered(
            cutting.world.browser.get("/no-such-page")
        )
    again = cutting.world.post(f"{path}/delete", {}, csrf_token=session.csrf_token)
    nobodys = cutting.world.post(f"/cut/{'0' * 32}/delete", {}, csrf_token=session.csrf_token)
    assert as_answered(again) == as_answered(nobodys)
    assert "synthetic" not in words(markup(cutting, "/cut?done=synthetic")), "a notice is one of ours"


def test_a_running_cut_and_a_store_that_does_not_answer_remove_nothing_and_say_so(
    cutting: OpenCutting,
) -> None:
    session = cutting.student("debater.one")
    job_id = cutting.submitted(session)
    path = f"/cut/{job_id}/delete"

    running = cutting.world.post(path, {}, csrf_token=session.csrf_token)
    cutting.end(job_id, card=verified())
    cutting.jobs.failing = {"take_off_the_list"}
    broken = cutting.world.post(path, {}, csrf_token=session.csrf_token)

    assert (running.status_code, running.json()) == (
        409,
        {"message": "This cut is still running. You can take it off your list once it finishes."},
    )
    assert (broken.status_code, broken.json()) == (
        503,
        {"message": "The cut could not be taken off your list right now. Try again in a minute."},
    )
    assert cutting.jobs.jobs[job_id].removed_at is None


@pytest.mark.parametrize(
    ("choices", "held"), [(UNTYPED, False), (BY_ANTHROPIC, True)], ids=["bedrock", "anthropic"]
)
def test_a_cut_page_says_who_sees_it_and_what_removing_it_leaves_with_the_coach_and_the_company(
    cutting: OpenCutting, choices: CutChoices, held: bool
) -> None:
    cutting.choices = choices
    path = finished(cutting)
    cutting.choices = BY_ANTHROPIC if choices is UNTYPED else UNTYPED

    page = markup(cutting, path)
    said = words(page)

    assert (
        "Your coach can see this cut. Other students can't. If something here looks wrong, tell your coach."
    ) in said
    assert (
        "This takes the cut off your list, and you won't be able to open it again. Your coach can still see "
        "it until 90 days after you asked for it. It doesn't give you a cut back."
    ) in said
    assert "Remove from my list</button>" in page
    assert 'data-tub-confirm="Remove this cut from your list? You can&#39;t bring it back."' in page
    assert "only to you" not in said and "elete this cut" not in page
    assert ("It does not delete the copy Anthropic may hold" in said) is held


STUDENTS_ALONE: Final = (
    "Your coach can see everything you cut here: your sentence, your link and the card. Your coach can see "
    "it for 90 days, even if you take it off your list. Use this for debate work only.",
    "If a card looks wrong, tell your coach.",
    "Your coach can see this cut. Other students can't. If something here looks wrong, tell your coach.",
    "Your coach can still see it until 90 days after you asked for it.",
)
COACHS_OWN: Final = (
    "This site shows your own cuts only to you, for 7 days. Use this for debate work only.",
    "This site shows this cut only to you.",
    "This takes the cut off your list, and you won't be able to open it again. It doesn't give you a cut "
    "back. It does not delete the copy Anthropic may hold",
)


@pytest.mark.parametrize("asked_as", ["student", "coach"])
@pytest.mark.parametrize(
    ("role", "held", "left_out"),
    [("student", STUDENTS_ALONE, COACHS_OWN), ("coach", COACHS_OWN, STUDENTS_ALONE)],
)
def test_the_cut_pages_tell_a_coach_that_nobody_else_is_shown_their_own_cuts(
    cutting: OpenCutting, asked_as: str, role: str, held: tuple[str, ...], left_out: tuple[str, ...]
) -> None:
    """`v1-e42-t26`, the coach's words of 2026-12-28. The session's role decides, not the one the cut was
    asked for in: an account can have been given the other since."""
    cutting.choices = BY_ANTHROPIC
    cutting.world.login.add_account("debater.one", asked_as)
    path = finished(cutting)
    cutting.world.login.accounts["debater.one"].groups = {role, "card-cutting"}
    cutting.student("debater.one")

    form, page = markup(cutting, "/cut"), markup(cutting, path)

    said = f"{words(form)}\n{words(page)}"
    assert [sentence for sentence in held if sentence not in said] == []
    assert [sentence for sentence in left_out if sentence in said] == []
    assert form.index(held[0][:30]) < form.index("data-tub-cut-form")


@pytest.mark.parametrize("reader", ["student", "coach"])
def test_someone_elses_cut_page_card_file_and_removal_answer_as_if_there_were_none(
    cutting: OpenCutting, reader: str
) -> None:
    path = finished(cutting)
    cutting.world.login.add_account("another.one", reader)
    session = cutting.student("another.one")
    cutting.results.calls.clear()

    nothing = as_answered(cutting.world.browser.get("/no-such-page"))
    for more in CARD_PATHS:
        assert as_answered(cutting.world.browser.get(path + more)) == nothing, more
    theirs = cutting.world.post(f"{path}/delete", {}, csrf_token=session.csrf_token)
    nobodys = cutting.world.post(f"/cut/{'0' * 32}/delete", {}, csrf_token=session.csrf_token)

    assert as_answered(theirs) == as_answered(nobodys)
    assert theirs.status_code == 404
    assert cutting.results.calls == [], "another student's files are never touched"
    assert cutting.jobs.jobs[path.removeprefix("/cut/")].removed_at is None
