"""The form for the missing parts of a web card's cite, and what it sends (`v1-e42-t27`, ADR-0021 (6)).

A finished card whose cite has a gap has this form on its own page, for the person who asked for the cut: a
field for each part nobody could confirm and none for any other. Until every one is answered the page has no
Copy card and no download, and both addresses refuse. Once they are, the page has both, and the form again
under *Change what you added*, with what was typed. A student's joined card, which they may not take away,
has no form.

`POST /cut/{job_id}/cite` keeps the answers, all of them or none. The checks are `debate_core`'s
(:mod:`~debate_core.application.cite_answers`), and so are the words. A refusal is `400` with a sentence for
each part it is about, which `cut.js` puts beside that part's fields. The page is not loaded again, so they
keep what was typed. Any id but the reader's own is a page that does not exist, for a coach on a student's cut
too.

Like every form here it is sent by `app.js` with the session's token, and the app refuses one without it. What
was typed is in no log line here, and only the templates, which escape it, write it.
"""

from __future__ import annotations

import calendar
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final, cast

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from debate_api.cutting import form_fields, open_cutting
from debate_api.not_found import not_found
from debate_core.application.cite_answers import (
    ANSWER_FIELDS,
    MAX_TYPED_CHARACTERS,
    AnswersRefused,
    CiteAnswers,
    StatedDate,
)
from debate_core.application.cut_jobs.page_words import (
    answer_problem_words,
    finish_the_cite_words,
    kept_back_words,
)
from debate_core.application.cut_jobs.record import RELOAD_THE_PAGE, InvalidCutRequest
from debate_core.application.cut_jobs.service import CardKeptBack, CutJobView
from debate_core.application.errors import StoreError
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session

__all__ = ["CiteForm", "cite_form", "fill_in_cite"]

_FIELDS: Final = frozenset(name for names in ANSWER_FIELDS.values() for name in names)
_BODY_LIMIT: Final = 12 * sum(MAX_TYPED_CHARACTERS.values()) + 1_024
"""A character is at most four bytes, and each byte at most three once it is urlencoded."""

_NOT_SAVED: Final = "The cite could not be saved right now. Try again in a minute."


@dataclass(frozen=True, slots=True)
class CiteForm:
    """The form as `cite_form.html` writes it."""

    action: str
    said: tuple[str, ...]
    parts: tuple[str, ...]
    """The parts to answer, by cite field, in cite order."""
    typed: Mapping[str, str] = field(repr=False)
    """What each field holds, by :data:`~debate_core.application.cite_answers.ANSWER_FIELDS`' names; a field
    that is not here is empty, and a box is not ticked."""
    is_change: bool
    """Whether every part is answered already."""
    limits: Mapping[str, int] = field(default_factory=lambda: MAX_TYPED_CHARACTERS)
    months: tuple[str, ...] = tuple(calendar.month_name[1:])


def cite_form(job: CutJobView, role: Role) -> CiteForm | None:
    """The form for `job`'s page; None for a cite with no gap, and for a card its reader may not take away."""
    card = job.card
    if card is None or not card.cite_gaps or job.kept_back is not None:
        return None
    return CiteForm(
        action=f"/cut/{job.job_id}/cite",
        said=finish_the_cite_words(card.cite_gaps, to_coach=role is Role.COACH),
        parts=card.cite_gaps,
        typed=_typed(card.answers),
        is_change=not job.unanswered_gaps,
    )


async def fill_in_cite(request: Request, job_id: str) -> JSONResponse:
    """Keep what the reader typed for the gaps in the cite of their own card, and show its page again."""
    session = cast(Session, request.state.holder)
    typed = await form_fields(request, names=_FIELDS, limit=_BODY_LIMIT)
    if typed is None:
        return JSONResponse({"message": RELOAD_THE_PAGE}, status_code=400)
    try:
        kept = await run_in_threadpool(
            open_cutting(request).jobs.fill_in_cite, job_id, typed, subject=session.subject, role=session.role
        )
    except AnswersRefused as refused:
        problems = {part: answer_problem_words(part, problem) for part, problem in refused.problems.items()}
        said = " ".join(dict.fromkeys(problems.values()))
        return JSONResponse({"message": said, "problems": problems}, status_code=400)
    except InvalidCutRequest as refused:
        return JSONResponse({"message": refused.reason}, status_code=400)
    except CardKeptBack as kept_back:
        return JSONResponse({"message": kept_back_words(kept_back.why)}, status_code=403)
    except StoreError:
        return JSONResponse({"message": _NOT_SAVED}, status_code=503)
    return JSONResponse({"location": f"/cut/{job_id}"}) if kept else not_found()


def _typed(answers: CiteAnswers | None) -> dict[str, str]:
    """`answers` as the form's fields hold them."""
    typed: dict[str, str] = {}
    for answer in answers.given if answers else ():
        match answer.value:
            case None:
                typed["no_author" if answer.part == "authors" else "no_date"] = "yes"
            case StatedDate(year, month, day):
                typed |= {"year": str(year), "month": str(month or ""), "day": str(day or "")}
            case str(text):
                typed[answer.part] = text
            case names:
                typed["authors"] = "; ".join(names)
                typed["organization"] = "yes" if answer.is_organization else ""
    return typed
