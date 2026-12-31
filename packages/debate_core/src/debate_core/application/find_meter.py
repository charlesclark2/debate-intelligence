"""How long each part of a find takes and what its model calls cost, measured from outside (v1-e43-t02).

A command that wants its figures starts a :class:`FindMeter` with :func:`measuring`. Everything a find runs
through says what it is doing in a `with working_on(...)` block, and each recorded model call's cost goes to
:func:`cost_of_a_call`. With no meter started, as in `cut` and `daily --auto-cut`, each of them does nothing.

* **Seconds.** Whatever runs in one task is one piece of work, and says one :class:`Work` at a time. Two
  articles worked on at once are two pieces, and each moment is shared equally by the pieces running then.
  A moment when nothing runs is :attr:`Work.REST`'s. So the parts add up to the time that passed.
* **Dollars.** A call's cost goes to the work it was made in. :class:`MeasuredModel` says which that is, from
  the call's prompt, and a repair is the work of the prompt it repairs. A call whose cost nobody knows makes
  that work's cost unknown, never 0.

**Measuring never changes what it measures.** Nothing here raises: a meter that fails says so
(:meth:`FindMeter.finished` gives None), and the find goes on. An error raised inside a `with` block passes
through as it was.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar, Token
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType, TracebackType
from typing import Final

from pydantic import BaseModel

from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID
from debate_core.application.claim_reading import CLAIM_PROMPT_ID
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.query_expansion import EXPAND_PROMPT_ID
from debate_core.application.structured_output import repaired_prompt_id
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.selection_contract import (
    CARD_EXTEND_PROMPT_ID,
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
    CARD_TRIM_PROMPT_ID,
)

__all__ = [
    "WORK_OF_PROMPT",
    "FindMeter",
    "Measured",
    "MeasuredModel",
    "Work",
    "cost_of_a_call",
    "measuring",
    "working_on",
]


class Work(StrEnum):
    """What a find spends its time and money on. Values are stable: they are written into each find's line."""

    READING = "reading"
    """The sentence read into queries, or the query expanded by a model."""
    SEARCHING = "searching"
    OPENING = "opening"
    """An article asked for and its text taken out."""
    CHOOSING = "choosing"
    """The passage chosen."""
    MARKING = "marking"
    """The underlining and the highlighting."""
    CITE = "cite"
    CHECKING = "checking"
    """The rest of a cut: the card checked and saved."""
    WRITING = "writing"
    """The files."""
    REST = "the_rest"


WORK_OF_PROMPT: Final = MappingProxyType(
    {
        CLAIM_PROMPT_ID: Work.READING,
        EXPAND_PROMPT_ID: Work.READING,
        CARD_SELECT_PROMPT_ID: Work.CHOOSING,
        CARD_SELECT_AGAIN_PROMPT_ID: Work.CHOOSING,
        CARD_EXTEND_PROMPT_ID: Work.CHOOSING,
        CARD_TRIM_PROMPT_ID: Work.CHOOSING,
        CARD_MARKUP_PROMPT_ID: Work.MARKING,
        CARD_MARK_AGAIN_PROMPT_ID: Work.MARKING,
        CITE_CHOOSE_PROMPT_ID: Work.CITE,
    }
)
"""The work each prompt's calls are. A prompt that is not here is :attr:`Work.REST`'s."""


@dataclass(frozen=True, slots=True)
class Measured:
    """What one find's meter read. The seconds add up to the time from its start to its end."""

    seconds: dict[Work, float]
    usd: dict[Work, float | None]
    """None for work with a call whose cost is unknown."""
    prompts: dict[str, tuple[str, ...]]
    """Each prompt asked, a repair among them, with its versions."""
    models: tuple[str, ...]
    """The models that answered."""


@dataclass(slots=True, eq=False)
class _Piece:
    """What one task of the find is doing now."""

    work: Work


class FindMeter:
    """One find's seconds, dollars, prompts and models."""

    def __init__(self, monotonic: Callable[[], float] = time.monotonic) -> None:
        self._monotonic = monotonic
        self._seconds = dict.fromkeys(Work, 0.0)
        self._usd = dict.fromkeys(Work, 0.0)
        self._unknown: set[Work] = set()
        self._pieces: list[_Piece] = []
        self._prompts: dict[str, set[str]] = {}
        self._models: set[str] = set()
        self._failed = False
        self._last = 0.0
        try:
            self._last = monotonic()
        except Exception:
            self._failed = True

    def finished(self) -> Measured | None:
        """Everything until now, or None when any of the measuring failed."""
        try:
            self._share_out()
            if self._failed:
                return None
            return Measured(
                seconds=dict(self._seconds),
                usd={work: None if work in self._unknown else usd for work, usd in self._usd.items()},
                prompts={name: tuple(sorted(versions)) for name, versions in sorted(self._prompts.items())},
                models=tuple(sorted(self._models)),
            )
        except Exception:
            return None

    # What the functions below call. Each may raise, and they mark the meter as failed when it does.

    def failed(self) -> None:
        self._failed = True

    def begin(self, piece: _Piece) -> None:
        self._share_out()
        self._pieces.append(piece)

    def switch(self, piece: _Piece, work: Work) -> None:
        self._share_out()
        piece.work = work

    def end(self, piece: _Piece) -> None:
        self._share_out()
        self._pieces.remove(piece)

    def spend(self, work: Work, usd: float | None) -> None:
        if usd is None:
            self._unknown.add(work)
        else:
            self._usd[work] += usd

    def asked(self, prompt: ModelPrompt) -> None:
        self._prompts.setdefault(prompt.prompt_id, set()).add(prompt.prompt_version)

    def answered(self, model_id: str) -> None:
        self._models.add(model_id)

    def _share_out(self) -> None:
        """Give the time since the last change to what was running, in equal parts."""
        now = self._monotonic()
        passed, self._last = max(0.0, now - self._last), now
        if not self._pieces:
            self._seconds[Work.REST] += passed
        for piece in self._pieces:
            self._seconds[piece.work] += passed / len(self._pieces)


_METER: ContextVar[FindMeter | None] = ContextVar("find_meter", default=None)
_PIECE: ContextVar[_Piece | None] = ContextVar("find_piece_of_work", default=None)


@contextmanager
def measuring(meter: FindMeter) -> Generator[FindMeter]:
    """Give `meter` everything this task, and every task it starts, does until the block ends."""
    token, nothing_yet = _METER.set(meter), _PIECE.set(None)
    try:
        yield meter
    finally:
        _PIECE.reset(nothing_yet)
        _METER.reset(token)


class working_on:  # noqa: N801 - read as a statement: `with working_on(Work.CITE):`
    """Says what this task does until the block ends, and then what it did before is what it does again."""

    __slots__ = ("_before", "_meter", "_piece", "_token", "_work")

    def __init__(self, work: Work) -> None:
        self._work = work
        self._meter: FindMeter | None = None
        self._piece: _Piece | None = None
        self._before: Work | None = None
        self._token: Token[_Piece | None] | None = None

    def __enter__(self) -> None:
        self._meter = meter = _METER.get()
        if meter is None:
            return
        try:
            piece = _PIECE.get()
            if piece is None:
                piece = _Piece(self._work)
                meter.begin(piece)
                self._token = _PIECE.set(piece)
            else:
                self._before = piece.work
                meter.switch(piece, self._work)
            self._piece = piece
        except Exception:
            meter.failed()

    def __exit__(
        self, kind: type[BaseException] | None, error: BaseException | None, trace: TracebackType | None
    ) -> None:
        meter, piece = self._meter, self._piece
        if meter is None or piece is None:
            return
        try:
            if self._before is not None:
                meter.switch(piece, self._before)
            else:
                meter.end(piece)
        except Exception:
            meter.failed()
        finally:
            if self._token is not None:
                _PIECE.reset(self._token)


def cost_of_a_call(usd: float | None) -> None:
    """A model call made in this task cost `usd`; None when nobody knows what it cost."""
    meter = _METER.get()
    if meter is None:
        return
    try:
        piece = _PIECE.get()
        meter.spend(Work.REST if piece is None else piece.work, usd)
    except Exception:
        meter.failed()


class MeasuredModel:
    """A :class:`ModelRouter` whose calls say what work they are, and with which prompt and model."""

    def __init__(self, delegate: ModelRouter) -> None:
        self._delegate = delegate

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        meter = _METER.get()
        if meter is None:
            return await self._delegate.generate_structured(task_class, prompt, schema, params)
        work = Work.REST
        try:
            work = WORK_OF_PROMPT.get(repaired_prompt_id(prompt) or prompt.prompt_id, Work.REST)
            meter.asked(prompt)
        except Exception:
            meter.failed()
        with working_on(work):
            response = await self._delegate.generate_structured(task_class, prompt, schema, params)
        try:
            meter.answered(response.route.model_id)
        except Exception:
            meter.failed()
        return response

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._delegate.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._delegate.rerank(query, documents)
