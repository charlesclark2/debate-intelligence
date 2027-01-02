"""The Cut a card pages: the form, a job's own page, its card's copy and file (`v1-e42-t04`, ADR-0021 (6)).

`GET /cut` is the form with the student's recent cuts. `GET /cut/{job_id}` is one job: its progress while it
runs, why it failed, or its card with the article it came from. `cut.js` asks for the job's status every
three seconds and loads the page again when the job is over, so the card is written in one place.

A web card's page is not a disclosed card's. It never says "Disclosed evidence": it says that an AI model
chose the passage and wrote the tag, that the words were checked against the article, and that the student
checks the cite, and it names each part of the cite nobody confirmed. Credentials that a model wrote are said
to be a model's (`v1-e42-t10`), and the form says that a model looks for them once it does. What the check for
missing text found is a warning above Copy card and the download, and so is a card cut from what may be only
the article's abstract (`v1-e09-t70`), one with every word underlined, and one of more than 750 words
(`v1-e42-t15`). All of these are on the page alone: the copy holds the tag, the cite and the text, and the
file is the one the worker wrote, with the cite finished where a person finished it.
The whole card is always shown and copied, whatever its length. A copy and a download are each recorded
before the card or the file is sent, and one that cannot be recorded is not sent.

A student's card that joins two distant parts of the article, and one whose record does not say whether it
does, has its whole text on its page and no Copy card or download. Both addresses refuse it with the page's
own sentence (`v1-e42-t22`), which on a joined one stands in place of the two warnings about using or trimming
the card. The coach's own cut has both buttons and every warning. Anyone can still select the text by hand.

A card whose cite has a gap (`v1-e42-t26`, `v1-e42-t27`, the coach's words of 2026-12-28) has a mark in the
cite, in the place of each part nobody could confirm. Its page begins by saying that the cite is not
finished. Where the two buttons would be it has the form for those parts (:mod:`debate_api.cite_form`), and
both addresses refuse until each one is answered. Then the page, the copy and the file have the same cite,
which says what was added by hand, and so does the table of the article. A student's joined card has the
mark and no form. The list says how the cite stands, and "you added part of the cite" only when something
was typed in (`v1-e42-t05`, the coach's words of the same day). The value the site could not confirm is on no
page, and no page says there was one.

Once a limit of the coach's own is reached (`v1-e42-t18`), the coach's form stays where the environment
allows one more cut: it says which limit, what the day's cuts came to, and has a box to tick for that one
cut. The box is in the form before that too, hidden and disabled, so that a refusal can show it with nothing
typed lost (`cut.js`). A student's page has none of it, and no dollar figure.

Both pages say that the coach can see the cut, the form above itself every time (`v1-e42-t23`, the coach's
words of 2026-12-27). To a coach they say instead that the site shows these cuts only to them (`v1-e42-t26`),
by the session's role. What the coach sees of a student's is :mod:`debate_api.coach_cut_pages`'s.

The sentences that change with the route, the card or its failure are `debate_core`'s
(:mod:`~debate_core.application.cut_jobs.page_words`), and the rest are the templates'.
"""

from __future__ import annotations

import secrets
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Final, cast

from fastapi import Request, Response
from fastapi.responses import HTMLResponse, JSONResponse

from debate_api.cite_form import cite_form
from debate_api.copy_card import copied_card
from debate_api.cutting import open_cutting
from debate_api.download import DOCX_MEDIA_TYPE
from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_api.usage_counts import count_use
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.cut_jobs.choices import card_type_name, what_a_card_type_shows
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.page_words import (
    ADDED_BY_THE_READER,
    ADDED_BY_THE_STUDENT,
    ARTICLE_GIVES_NONE,
    CITE_NOT_FINISHED,
    LOOK_IN_THE_ARTICLE,
    cite_check_words,
    coach_gives_none_words,
    every_word_underlined_words,
    gap_card_words,
    joined_card_words,
    kept_back_words,
    long_card_words,
    missing_text_words,
    no_credentials_words,
    own_limits_words,
    progress_words,
    short_text_words,
    what_removing_leaves,
    what_the_ai_does,
    where_the_text_goes,
)
from debate_core.application.cut_jobs.record import (
    MAX_LINK_CHARACTERS,
    MAX_SENTENCE_CHARACTERS,
    CutState,
    KeptBack,
    failure_message,
)
from debate_core.application.cut_jobs.service import CardKeptBack, CiteNotFinished, CutDesk
from debate_core.application.cut_jobs.spending import CutRefusal, refusal_message
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import UsageCount
from debate_core.domain.search_card_html import render_card_html

__all__ = [
    "CUT_NOTICES",
    "article_facts",
    "asked_at",
    "cut_card_copy",
    "cut_card_file",
    "cut_form",
    "cut_job_page",
    "state_words",
]

CUT_NOTICES: Final = {"removed": "The cut is off your list."}
"""The form's notices, chosen by a fixed key: the page never repeats what a URL says."""

_UNREACHABLE_HEADING: Final = "Card cutting can't be reached"
_UNREACHABLE: Final = "Card cutting can't be reached right now. Try again in a minute."
_CARD_UNREADABLE: Final = "Your card can't be opened right now. Try again in a minute."
_FILE_NAME: Final = "cut-card.docx"

_STATES: Final = {
    CutState.QUEUED: "Running",
    CutState.RUNNING: "Running",
    CutState.DONE: "Card ready",
    CutState.FAILED: "No card was cut",
}
_CITE_NOT_FINISHED: Final = "Card ready, cite not finished"
_CITE_ADDED_TO: Final = "Card ready, you added part of the cite"


@dataclass(frozen=True, slots=True)
class RecentCut:
    """One line of the student's list."""

    href: str
    sentence: str = field(repr=False)
    state: str
    asked: str


def cut_form(request: Request) -> HTMLResponse:
    """The form, how many cuts are left today, and the student's own cuts of the last seven days."""
    session = _session(request)
    cutting = open_cutting(request)
    try:
        choices = cutting.choices()
        desk = cutting.jobs.desk(subject=session.subject, role=session.role)
    except StoreError:
        return _unreachable(request, _UNREACHABLE)
    return pilot_state(request).renderer.render(
        "cut.html",
        holder=session,
        notice=CUT_NOTICES.get(request.query_params.get("done", "")),
        closed=_why_closed(desk, pilot_state(request).services.clock()),
        running=f"/cut/{desk.running.job_id}" if desk.running else None,
        cuts_left=desk.cuts_left,
        may_go_past=desk.own_limits is not None,
        past_limit=own_limits_words(desk.own_limits) if desk.own_limits and desk.own_limits.reached else None,
        token=secrets.token_urlsafe(24),
        topics=choices.topics,
        card_types=[
            (one.value, card_type_name(one), what_a_card_type_shows(one)) for one in choices.card_types
        ],
        types_not_offered=", ".join(card_type_name(one).lower() for one in choices.types_not_offered),
        what_the_ai_does=what_the_ai_does(),
        where_the_text_goes=where_the_text_goes(choices.sent_to),
        sentence_limit=MAX_SENTENCE_CHARACTERS,
        link_limit=MAX_LINK_CHARACTERS,
        recent=[
            RecentCut(
                f"/cut/{cut.job_id}",
                cut.sentence,
                _CITE_ADDED_TO if cut.cite_added_to else state_words(cut.state, cut.unanswered_gaps),
                asked_at(cut.created_at),
            )
            for cut in desk.recent
        ],
    )


def cut_job_page(job_id: str, request: Request) -> Response:
    """The reader's own job. Any other id is a page that does not exist."""
    session = _session(request)
    try:
        job = open_cutting(request).jobs.view(job_id, subject=session.subject, role=session.role)
    except StoreError:
        return _unreachable(request, _UNREACHABLE)
    if job is None:
        return not_found()
    card = job.card
    problem = failure_message(job.failure) if job.failure else None
    # How to trim a card or choose what to read is no help with one that can't be saved.
    usable = card is not None and job.kept_back is not KeptBack.JOINS_DISTANT_PARTS
    return pilot_state(request).renderer.render(
        "cut_job.html",
        holder=session,
        status_code=503 if job.card_unreadable else 200,
        job=job,
        path=f"/cut/{job.job_id}",
        progress=None if job.state.is_final else progress_words(job.state, job.stage),
        problem=_CARD_UNREADABLE if job.card_unreadable else problem,
        card=card,
        card_html=render_card_html(card.runs) if card else None,
        article=article_facts(card) if card else (),
        gap_card=gap_card_words(card.answers, is_kept_back=job.kept_back is not None)
        if card and card.cite_gaps
        else None,
        cite_form=cite_form(job, session.role),
        cite_check=cite_check_words(card.unconfirmed, model_wrote_credentials=card.model_wrote_credentials)
        if card
        else None,
        no_credentials=no_credentials_words(card.no_credentials) if card else None,
        missing_text=missing_text_words(job.passage) if card else (),
        short_text=short_text_words(job.passage) if card else None,
        joined=joined_card_words(job.joins_distant_parts, job.kept_back) if card else (),
        every_word=every_word_underlined_words(job.every_word_underlined) if usable else None,
        long_card=long_card_words(card.words) if card and usable else None,
        removing_leaves=what_removing_leaves(job.sent_to),
    )


def cut_card_copy(job_id: str, request: Request) -> JSONResponse:
    """The reader's own finished card as Copy card writes it to the clipboard."""
    session = _session(request)
    try:
        card = open_cutting(request).jobs.copy(job_id, subject=session.subject, role=session.role)
    except CardKeptBack as kept:
        return JSONResponse({"message": kept_back_words(kept.why)}, status_code=403)
    except CiteNotFinished:
        return JSONResponse({"message": CITE_NOT_FINISHED}, status_code=403)
    except (StoreError, AccessNotRecorded):
        return JSONResponse({"message": _CARD_UNREADABLE}, status_code=503)
    if card is None:
        return not_found()
    count_use(request, UsageCount.COPIED)
    copied = copied_card(card)
    return JSONResponse({"html": copied.html, "text": copied.text})


def cut_card_file(job_id: str, request: Request) -> Response:
    """The Word file the worker wrote for the reader's own finished card, byte for byte; for a card whose cite
    they finished, that file with their cite in it."""
    session = _session(request)
    try:
        document = open_cutting(request).jobs.document(job_id, subject=session.subject, role=session.role)
    except CardKeptBack as kept:
        return _not_given(request, kept_back_words(kept.why))
    except CiteNotFinished:
        return _not_given(request, CITE_NOT_FINISHED)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request, _CARD_UNREADABLE)
    if document is None:
        return not_found()
    count_use(request, UsageCount.DOWNLOADED)
    return Response(
        document,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{_FILE_NAME}"'},
    )


def _not_given(request: Request, message: str) -> HTMLResponse:
    return pilot_state(request).renderer.render(
        "refused.html", holder=_session(request), status_code=403, heading="Your cut", message=message
    )


def _why_closed(desk: CutDesk, now: datetime) -> str | None:
    """Why the form is not shown: a cut asked for now would only be refused."""
    if not desk.is_on:
        return refusal_message(CutRefusal.TURNED_OFF, now)
    if desk.is_stopped:
        stopped = refusal_message(CutRefusal.STOPPED, now)
        return f"{stopped} Your cut that is running will finish." if desk.running else stopped
    if desk.running is not None:
        return "You have a cut running. Wait for it to finish before you start another."
    if desk.cuts_left == 0 and desk.own_limits is None:
        return refusal_message(CutRefusal.ACCOUNT_DAY, now)
    return None


def article_facts(
    card: FinishedCard, *, of_a_student: bool = False
) -> tuple[tuple[str, str | None, str | None], ...]:
    """The article's own facts beside its link: a name, the fact, and what is said beside it. The fact is None
    for one its page did not give. A gap in the cite nobody has answered says to look in the article, whatever
    the page gave (`v1-e42-t26`). An answered one has what was typed and says who added it (`v1-e42-t27`), to
    the person themselves or, `of_a_student`, to a coach."""

    def fact(title: str, name: str, value: str | None) -> tuple[str, str | None, str | None]:
        answer = card.answers.of(name) if card.answers else None
        if answer is None:
            return (title, LOOK_IN_THE_ARTICLE if name in card.cite_gaps else value, None)
        if not answer.gives_none:
            return (title, value, ADDED_BY_THE_STUDENT if of_a_student else ADDED_BY_THE_READER)
        if of_a_student:
            return (title, coach_gives_none_words(name), None)
        return (title, ARTICLE_GIVES_NONE[name], ADDED_BY_THE_READER)

    fetched = f"{card.fetched_on:%B} {card.fetched_on.day}, {card.fetched_on.year}"
    return (
        fact("Title", "title", card.title),
        fact("Publication", "publication", card.publication),
        fact("Author", "authors", card.authors),
        fact("Date", "published_at", card.published),
        ("Fetched on", fetched, None),
    )


def state_words(state: CutState, unanswered_gaps: Sequence[str]) -> str:
    """How a job stands, for a list of them. A card with a gap nobody has answered is never only "ready"."""
    return _CITE_NOT_FINISHED if unanswered_gaps else _STATES[state]


def asked_at(moment: datetime) -> str:
    """`Dec 22, 9:05 AM`, in Chicago."""
    local = moment.astimezone(BUDGET_MONTH_ZONE)
    return f"{local:%b} {local.day}, {local:%I:%M %p}".replace(", 0", ", ")


def _unreachable(request: Request, message: str) -> HTMLResponse:
    return pilot_state(request).renderer.render(
        "refused.html",
        holder=_session(request),
        status_code=503,
        heading=_UNREACHABLE_HEADING,
        message=message,
    )


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
