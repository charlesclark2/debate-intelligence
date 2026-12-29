"""The Cut a card pages: the form, a job's own page, its card's copy and file (`v1-e42-t04`, ADR-0021 (6)).

`GET /cut` is the form with the student's recent cuts. `GET /cut/{job_id}` is one job: its progress while it
runs, why it failed, or its card with the article it came from. `cut.js` asks for the job's status every
three seconds and loads the page again when the job is over, so the card is written in one place.

A web card's page is not a disclosed card's. It never says "Disclosed evidence": it says that an AI model
chose the passage and wrote the tag, that the words were checked against the article, and that the student
checks the cite, and it names each part of the cite nobody confirmed. What the check for missing text found
is a warning above Copy card and the download, and so is a card cut from what may be only the article's
abstract (`v1-e09-t70`), one with every word underlined, and one of more than 750 words (`v1-e42-t15`). All
of these are on the page alone: the copy holds the tag, the cite and the text, and the file is the one the
worker wrote.
The whole card is always shown and copied, whatever its length. A copy and a download are each recorded
before the card or the file is sent, and one that cannot be recorded is not sent.

A student's card that joins two distant parts of the article, and one whose record does not say whether it
does, has its whole text on its page and no Copy card or download. Both addresses refuse it with the page's
own sentence (`v1-e42-t22`), which on a joined one stands in place of the two warnings about using or trimming
the card. The coach's own cut has both buttons and every warning. Anyone can still select the text by hand.

A card whose cite has a gap (`v1-e42-t26`, the coach's words of 2026-12-28) has a mark in the cite, in the
place of each part nobody could confirm, and so have its copy and its file. Its page begins by saying that the
cite is not finished. Under the cite it says which parts to add and where to find them, but not on a student's
joined card. The list says that its cite is not finished. The value the site could not confirm is on no
page.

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

from debate_api.copy_card import copied_card
from debate_api.cutting import open_cutting
from debate_api.download import DOCX_MEDIA_TYPE
from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.cut_jobs.choices import card_type_name, what_a_card_type_shows
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.page_words import (
    LOOK_IN_THE_ARTICLE,
    cite_check_words,
    cite_gap_words,
    every_word_underlined_words,
    joined_card_words,
    kept_back_words,
    long_card_words,
    missing_text_words,
    progress_words,
    short_text_words,
    what_removing_leaves,
    where_the_text_goes,
)
from debate_core.application.cut_jobs.record import (
    MAX_LINK_CHARACTERS,
    MAX_SENTENCE_CHARACTERS,
    CutState,
    KeptBack,
    failure_message,
)
from debate_core.application.cut_jobs.service import CardKeptBack, CutDesk
from debate_core.application.cut_jobs.spending import CutRefusal, refusal_message
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.sessions import Session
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
        desk = cutting.jobs.desk(subject=session.subject)
    except StoreError:
        return _unreachable(request, _UNREACHABLE)
    return pilot_state(request).renderer.render(
        "cut.html",
        holder=session,
        notice=CUT_NOTICES.get(request.query_params.get("done", "")),
        closed=_why_closed(desk, pilot_state(request).services.clock()),
        running=f"/cut/{desk.running.job_id}" if desk.running else None,
        cuts_left=desk.cuts_left,
        token=secrets.token_urlsafe(24),
        topics=choices.topics,
        card_types=[
            (one.value, card_type_name(one), what_a_card_type_shows(one)) for one in choices.card_types
        ],
        types_not_offered=", ".join(card_type_name(one).lower() for one in choices.types_not_offered),
        where_the_text_goes=where_the_text_goes(choices.sent_to),
        sentence_limit=MAX_SENTENCE_CHARACTERS,
        link_limit=MAX_LINK_CHARACTERS,
        recent=[
            RecentCut(
                f"/cut/{cut.job_id}",
                cut.sentence,
                state_words(cut.state, cut.cite_gaps),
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
    # How to trim a card, choose what to read or finish its cite is no help with one that can't be saved.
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
        cite_gap=cite_gap_words(card.cite_gaps) if card and usable else None,
        cite_check=cite_check_words(card.unconfirmed) if card else None,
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
    except (StoreError, AccessNotRecorded):
        return JSONResponse({"message": _CARD_UNREADABLE}, status_code=503)
    if card is None:
        return not_found()
    copied = copied_card(card)
    return JSONResponse({"html": copied.html, "text": copied.text})


def cut_card_file(job_id: str, request: Request) -> Response:
    """The Word file the worker wrote for the reader's own finished card, byte for byte."""
    session = _session(request)
    try:
        document = open_cutting(request).jobs.document(job_id, subject=session.subject, role=session.role)
    except CardKeptBack as kept:
        return pilot_state(request).renderer.render(
            "refused.html",
            holder=session,
            status_code=403,
            heading="Your cut",
            message=kept_back_words(kept.why),
        )
    except (StoreError, AccessNotRecorded):
        return _unreachable(request, _CARD_UNREADABLE)
    if document is None:
        return not_found()
    return Response(
        document,
        media_type=DOCX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{_FILE_NAME}"'},
    )


def _why_closed(desk: CutDesk, now: datetime) -> str | None:
    """Why the form is not shown: a cut asked for now would only be refused."""
    if not desk.is_on:
        return refusal_message(CutRefusal.TURNED_OFF, now)
    if desk.running is not None:
        return "You have a cut running. Wait for it to finish before you start another."
    if desk.cuts_left == 0:
        return refusal_message(CutRefusal.ACCOUNT_DAY, now)
    return None


def article_facts(card: FinishedCard) -> tuple[tuple[str, str | None], ...]:
    """The article's own facts beside its link; None for one its page did not give. A gap in the cite says to
    look in the article, whatever the page gave (`v1-e42-t26`)."""

    def fact(name: str, value: str | None) -> str | None:
        return LOOK_IN_THE_ARTICLE if name in card.cite_gaps else value

    return (
        ("Title", fact("title", card.title)),
        ("Publication", fact("publication", card.publication)),
        ("Author", fact("authors", card.authors)),
        ("Date", fact("published_at", card.published)),
        ("Fetched on", f"{card.fetched_on:%B} {card.fetched_on.day}, {card.fetched_on.year}"),
    )


def state_words(state: CutState, cite_gaps: Sequence[str]) -> str:
    """How a job stands, for a list of them. A card with a gap in its cite is never only "ready"."""
    return _CITE_NOT_FINISHED if cite_gaps else _STATES[state]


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
