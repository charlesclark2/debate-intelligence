"""The coach's pages of every student's web cuts: the list, and one cut (`v1-e42-t23`, ADR-0021 (6)).

`GET /coach/cuts` is a page of the list, newest first, and `?before=2026-12-20` an older one.
`GET /coach/cuts/{job_id}` is one student's cut: who asked and when, the sentence and any link, and the card
with the article it came from, or what the student was told when there was none.

**Only to look at.** Neither page has a form, a Copy card or a download, and no route here changes or gives
away anything. Both say where a card joins two distant parts, and where the student took the cut off their
list, and nothing where the record has no answer. Both name each part of the card's cite that nobody could
confirm (`v1-e42-t26`), and neither the value. Both say whether the student has answered for it
(`v1-e42-t27`), and one cut's own page shows what they typed.

**Who, and what is kept.** Every path under `/coach` is the coach's alone (:mod:`debate_api.access`). Each
opening is in the audit log before the page is sent, and a page that cannot be recorded is not sent: that is
:class:`~debate_core.application.cut_jobs.student_cuts.StudentCuts`'s, which these pages only show. On a
function without web cutting's settings neither page exists.
"""

from __future__ import annotations

from datetime import date
from typing import Final, cast

from fastapi import Request, Response

from debate_api.cut_pages import article_facts, asked_at, state_words
from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_core.application.cut_jobs.page_words import coach_cite_gap_words
from debate_core.application.cut_jobs.record import failure_message
from debate_core.application.cut_jobs.student_cuts import StudentCut
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.sessions import Session
from debate_core.domain.search_card_html import render_card_html

__all__ = ["student_cut_page", "student_cuts_page"]

_UNREACHABLE: Final = "Debaters' cuts can't be opened right now. Try again in a minute."


def student_cuts_page(request: Request) -> Response:
    """The newest cuts, or those from before the day the address names. An address of no day is no page."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    asked = request.query_params.get("before")
    try:
        before = date.fromisoformat(asked) if asked is not None else None
    except ValueError:
        return not_found()
    if cutting is None:
        return not_found()
    try:
        page = cutting.students.page(subject=session.subject, role=session.role, before=before)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request)
    return pilot_state(request).renderer.render(
        "coach_cuts.html",
        holder=session,
        cuts=[
            (
                cut,
                _state(cut),
                asked_at(cut.asked_at),
                _cite_gap(cut),
            )
            for cut in page.cuts
        ],
        older=page.before,
    )


def student_cut_page(job_id: str, request: Request) -> Response:
    """One student's cut. A coach's own, one past its 90 days and an id nobody has are no page."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        cut = cutting.students.cut(job_id, subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request)
    if cut is None:
        return not_found()
    card = cut.card
    return pilot_state(request).renderer.render(
        "coach_cut.html",
        holder=session,
        cut=cut,
        state=_state(cut),
        asked=asked_at(cut.asked_at),
        cite_gap=_cite_gap(cut),
        problem=failure_message(cut.failure) if cut.failure else None,
        card=card,
        card_html=render_card_html(card.runs) if card else None,
        article=article_facts(card, of_a_student=True) if card else (),
    )


def _state(cut: StudentCut) -> str:
    return state_words(cut.state, () if cut.cite_answers else cut.cite_gaps)


def _cite_gap(cut: StudentCut) -> tuple[str, ...]:
    return coach_cite_gap_words(cut.cite_gaps, cut.cite_answers, is_joined=cut.is_joined)


def _unreachable(request: Request) -> Response:
    return pilot_state(request).renderer.render(
        "refused.html",
        holder=_session(request),
        status_code=503,
        heading="What debaters cut",
        message=_UNREACHABLE,
    )


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
