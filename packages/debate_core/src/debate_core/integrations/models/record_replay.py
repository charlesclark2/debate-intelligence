"""Record a real router's answers once, then replay them for every test and eval after.

:class:`RecordReplayModelRouter` wraps a real `ModelRouter` (the Bedrock adapter of
v1-e05-t02-bedrock-adapter) and does one of three things, chosen by the run's
:class:`~debate_core.integrations.models.model_mode.ModelMode` and nothing else:

* **replay** (the default): serve each call from its cassette. A call with no cassette is a
  :class:`~debate_core.integrations.models.errors.MissingFixtureError` naming the prompt and the key.
  The real router is not even held in this mode, so nothing can fall back to it.
* **record**: make the real call, then write the request and the response to a cassette, scrubbed
  by :func:`~debate_core.integrations.models.redaction.redact`. An answer the real router refused
  as :class:`~debate_core.application.errors.InvalidModelOutput` is written too (below). A
  developer opts in with `DEBATE_MODEL_MODE=record` or `--model-mode record`, with credentials; it
  is refused when `CI=true`, so CI never records.
* **live**: make the real call and write nothing.

## Cassettes

One pretty-printed JSON file per call, committed under `tests/fixtures/model_cassettes/` and read in
review like any other diff (`tests/fixtures/model_cassettes/README.md`):

| Call | File | Key (`debate_core.integrations.models.fixture_key`) |
|---|---|---|
| `generate_structured` | `<prompt_id>/<key>.json` | `fixture_key(request)` |
| `embed` | `_embed/<key>.json` | `embedding_key(texts)` |
| `rerank` | `_rerank/<key>.json` | `rerank_key(query, documents)` |

A cassette holds the call, its key, the whole request and the whole response. The key does not
cover a structured call's task class or parameters, so replay compares the recorded request with
the call's in full, and a call that differs in either is an unrecorded call, not a near miss.

A structured call's recorded request is compared as a parsed
:class:`~debate_core.domain.model_contracts.ModelRequest`, not as JSON (v1-e05-t09). A field the
cassette lacks takes its default, so a cassette recorded before an optional parameter was added to
`ModelParams` still replays a call that leaves it unset, and needs no hand edit; a call that sets it,
or a recorded value that differs from the call's, is still an unrecorded call. A recorded request
that does not parse, a parameter this build does not know among them, is a
:class:`~debate_core.integrations.models.errors.FixtureFileError`: record it again.

A replayed response is the recorded one with its route marked as provider `fake` and no region or
inference profile, because no model was reached. The recorded model id is kept: it says which
model's answer is being replayed. Its output is validated strictly, as every router's is
(:func:`~debate_core.application.structured_output.validate_model_output`); a hand-written cassette
with `"output": null` replays an answer that never called the schema's tool (v1-e05-t05, ac5).

## The caselists a cassette answered (v1-e32-t31)

A cassette recorded or replayed inside
:func:`~debate_core.application.cassette_filing.filed_under` names that caselist in a top-level
`caselists` list, sorted, beside the fields above. The landscape's model stage opens it for the
caselist it runs on. The caselist is not part of the key or of the match: an identical card in two
caselists is one call and one cassette, and a call whose recorded values differ is unrecorded under
any caselist. So the list is a set, which grows:

* **record** writes the caselists the file at that key already named, plus this one. The key covers
  the prompt's variables, the card excerpts among them, so every caselist that named the old file holds
  the cards the new one answers;
* **replay** adds the caselist to a cassette that does not name it yet, rewriting the file with the
  same writer as a recording (pretty-printed, fsynced, renamed into place) and every other value as it
  was. A replay inside no caselist, or for one already named, writes nothing; live mode writes nothing.

A cassette with no `caselists` was recorded before this task, or outside any caselist (every committed
cassette): it replays as before, and is **unattributed** to the per-caselist listing and delete
(:func:`~debate_core.application.cassette_filing.delete_caselist_cassettes`), which never delete it.
A `caselists` that is not a list of caselist slugs is a
:class:`~debate_core.integrations.models.errors.FixtureFileError`. The cassette's format stays 1: a
build before this one checks the format, the call, the key, the request and the response, and reads
past a field it does not know, so it replays a cassette this build wrote.

## A refused answer (v1-e05-t10)

When the real router raises `InvalidModelOutput`, record mode writes the answer the router handed
it (:mod:`~debate_core.integrations.models.received_answer`) under the call's key, as any recording
is, and raises the error on. Its response holds what the model said and why it was refused::

    {"model_id": "...", "output": {...} or null, "problems": [{"loc": [...], "msg": "...", "type": "..."}],
     "prompt_id": "...", "prompt_version": "...", "usage": {...} or null}

`output` is the tool's input, or `null` when the model never called the tool. `problems` and
`usage` are the error's. A cassette with `problems` replays as that same error, its problems,
model id and usage included, so the structured-output guard sends the same repair request and finds
the repair's own cassette. One recorded problem is not final: an answer refused only for the length of
its explanation is returned, not refused, when the guard asks for that rule
(:class:`~debate_core.application.structured_output.LongExplanation`, v1-e09-t62). The cassette is not
rewritten. An answer the rule keeps while recording is written as any answer is, its explanation whole.
Replay logs nothing and costs nothing: the usage recorder sits inside it.

Nothing is written for a provider error, a budget refusal, a call that never reached the provider,
or an invalid answer the router did not hand over, since record mode has no answer to write for it.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, cast

from pydantic import BaseModel, JsonValue, TypeAdapter, ValidationError

from debate_core.application.cassette_filing import CassetteFiling, filing_caselist, is_caselist_slug
from debate_core.application.durable_files import fsync_directory
from debate_core.application.errors import InvalidModelOutput, OutputProblem
from debate_core.application.model_errors import describe_problems
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import validate_model_output, validate_refused_answer
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    ResolvedRoute,
    TaskClass,
)
from debate_core.domain.prompt_spec import is_prompt_id
from debate_core.integrations.models._recorded_files import (
    read_json_object,
    safe_directory_name,
    write_pretty_json,
)
from debate_core.integrations.models.errors import (
    FixtureFileError,
    MissingFixtureError,
    RecordingRefusedError,
)
from debate_core.integrations.models.fake_router import FAKE_TIMEOUT_SECONDS, FIXTURE_EPOCH
from debate_core.integrations.models.fixture_key import (
    FIXTURE_KEY_LENGTH,
    embedding_key,
    fixture_key,
    rerank_key,
)
from debate_core.integrations.models.model_mode import (
    CI_VARIABLE,
    MODEL_MODE_VARIABLE,
    ModelMode,
    running_in_ci,
)
from debate_core.integrations.models.received_answer import receiving_answer
from debate_core.integrations.models.redaction import redact

__all__ = [
    "CASSETTE_FORMAT",
    "DEFAULT_CASSETTE_DIRECTORY",
    "CassetteDirectory",
    "RecordReplayModelRouter",
    "RecordedCall",
    "refuse_recording_in_ci",
]

DEFAULT_CASSETTE_DIRECTORY: Final = Path("tests/fixtures/model_cassettes")
"""Where cassettes are committed, relative to the repository root."""

CASSETTE_FORMAT: Final = 1
"""Version of a cassette's own shape. Bumped only by a change that breaks existing cassettes."""

_EMBED_DIRECTORY: Final = "_embed"
_RERANK_DIRECTORY: Final = "_rerank"
_CASELISTS: Final = "caselists"
"""The top-level key naming the caselists a cassette was recorded or replayed for (v1-e32-t31)."""
_CASSETTE_NAME: Final = re.compile(rf"[0-9a-f]{{{FIXTURE_KEY_LENGTH}}}\.json")
_PROBLEMS: Final = "problems"
"""The response key that makes a cassette a refused answer's: why the real router refused it."""
_RECORDED_PROBLEMS: Final = TypeAdapter(tuple[OutputProblem, ...])
_HINT: Final = (
    f"Record it with {MODEL_MODE_VARIABLE}=record and credentials, outside CI "
    "(tests/fixtures/model_cassettes/README.md); replay never calls a real model."
)


@dataclass(frozen=True, slots=True)
class RecordedCall:
    """A cassette that matched a call: where it is, and the response it recorded, unvalidated."""

    path: Path
    response: dict[str, Any]


class CassetteDirectory:
    """Cassettes on disk: written scrubbed, read back only for the exact request they recorded."""

    def __init__(self, root: Path) -> None:
        self.root = root
        """The directory holding one subdirectory per prompt id, plus `_embed` and `_rerank`."""

    # Paths ------------------------------------------------------------------------------------

    def structured_path(self, request: ModelRequest) -> Path:
        """Where the cassette of a `generate_structured` call is filed."""
        return self.root / safe_directory_name(request.prompt.prompt_id) / f"{fixture_key(request)}.json"

    def embedding_path(self, texts: Sequence[str]) -> Path:
        """Where the cassette of an `embed` call is filed."""
        return self.root / _EMBED_DIRECTORY / f"{embedding_key(texts)}.json"

    def rerank_path(self, query: str, documents: Sequence[str]) -> Path:
        """Where the cassette of a `rerank` call is filed."""
        return self.root / _RERANK_DIRECTORY / f"{rerank_key(query, documents)}.json"

    # Filing by caselist -----------------------------------------------------------------------

    def filings(self) -> list[CassetteFiling]:
        """Every cassette under the directory, by name, with the caselists it names.

        Raises :class:`FixtureFileError` for a file that is not filed as a cassette is, or does not read.
        """
        if not self.root.is_dir():
            return []
        found: list[CassetteFiling] = []
        for path in sorted(self.root.glob("*/*.json")):
            name = path.relative_to(self.root).as_posix()
            try:
                self._filed(name)
            except ValueError as error:
                raise FixtureFileError(
                    path, "it is not filed as a cassette is, <prompt>/<key>.json"
                ) from error
            document = read_json_object(path)
            if document is not None:
                found.append(CassetteFiling(cassette=name, caselists=frozenset(_caselists(path, document))))
        return found

    def delete(self, cassette: str) -> None:
        """Delete the cassette named `cassette` (`<prompt>/<key>.json`)."""
        path = self._filed(cassette)
        path.unlink()
        fsync_directory(path.parent)

    def withdraw(self, cassette: str, caselist: str) -> None:
        """Take `caselist` off the caselists of the cassette named `cassette`, keeping all it recorded.

        Raises `ValueError` when no other caselist would be left: a cassette is deleted, not left
        unattributed.
        """
        path = self._filed(cassette)
        document = read_json_object(path)
        if document is None:
            raise FileNotFoundError(path)
        named = _caselists(path, document)
        remaining = [one for one in named if one != caselist]
        if len(remaining) == len(named):
            return
        if not remaining:
            raise ValueError(f"cassette {cassette} names no caselist but {caselist}; delete it instead")
        write_pretty_json(path, {**document, _CASELISTS: remaining})

    def _filed(self, cassette: str) -> Path:
        """The path of the cassette named `cassette`, or a `ValueError` for a name no cassette has."""
        directory, _, name = cassette.partition("/")
        known = directory in (_EMBED_DIRECTORY, _RERANK_DIRECTORY) or is_prompt_id(directory)
        if not (known and _CASSETTE_NAME.fullmatch(name)):
            raise ValueError(f"{cassette!r} names no cassette: one is <prompt>/<key>.json")
        return self.root / directory / name

    # Writing ----------------------------------------------------------------------------------

    def write_structured(self, request: ModelRequest, response: Mapping[str, JsonValue]) -> Path:
        """Write the cassette of a `generate_structured` call; `response` is its JSON form."""
        return self._write(
            "generate_structured", self.structured_path(request), request.model_dump(mode="json"), response
        )

    def write_embedding(self, texts: Sequence[str], response: Mapping[str, JsonValue]) -> Path:
        """Write the cassette of an `embed` call; `response` is its JSON form."""
        return self._write("embed", self.embedding_path(texts), {"texts": list(texts)}, response)

    def write_rerank(self, query: str, documents: Sequence[str], response: Mapping[str, JsonValue]) -> Path:
        """Write the cassette of a `rerank` call; `response` is its JSON form."""
        request: dict[str, JsonValue] = {"documents": list(documents), "query": query}
        return self._write("rerank", self.rerank_path(query, documents), request, response)

    # Reading ----------------------------------------------------------------------------------

    def read_structured(self, request: ModelRequest) -> RecordedCall:
        """The recorded response to `request`; :class:`MissingFixtureError` when nobody recorded it.

        The recorded request is compared parsed, so a field the cassette lacks takes its default.
        """
        return self._read(
            "generate_structured",
            self.structured_path(request),
            request.model_dump(mode="json"),
            prompt=request.prompt,
            as_recorded=_parsed_request,
        )

    def read_embedding(self, texts: Sequence[str]) -> RecordedCall:
        """The recorded response to embedding `texts`."""
        return self._read("embed", self.embedding_path(texts), {"texts": list(texts)})

    def read_rerank(self, query: str, documents: Sequence[str]) -> RecordedCall:
        """The recorded response to reranking `documents` for `query`."""
        request: dict[str, JsonValue] = {"documents": list(documents), "query": query}
        return self._read("rerank", self.rerank_path(query, documents), request)

    def _write(
        self, call: str, path: Path, request: Mapping[str, JsonValue], response: Mapping[str, JsonValue]
    ) -> Path:
        document: dict[str, JsonValue] = {
            "call": call,
            "cassette_format": CASSETTE_FORMAT,
            "key": path.stem,
            "request": dict(request),
            "response": dict(response),
        }
        caselists = _caselists_already_at(path)
        filing = filing_caselist()
        if filing is not None:
            caselists = sorted({*caselists, filing})
        if caselists:
            document[_CASELISTS] = list(caselists)
        write_pretty_json(path, redact(document))
        return path

    def _read(
        self,
        call: str,
        path: Path,
        request: Mapping[str, JsonValue],
        *,
        prompt: ModelPrompt | None = None,
        as_recorded: Callable[[Path, object], object] = lambda _path, value: value,
    ) -> RecordedCall:
        document = read_json_object(path)
        if document is None:
            raise self._missing(call, path, prompt)
        if document.get("cassette_format") != CASSETTE_FORMAT:
            raise FixtureFileError(path, f"it is not a format-{CASSETTE_FORMAT} cassette")
        if document.get("call") != call or document.get("key") != path.stem:
            raise FixtureFileError(path, f"it is not the {call} cassette filed under this key")
        caselists = _caselists(path, document)
        recorded_request = document.get("request")
        if as_recorded(path, recorded_request) != as_recorded(path, dict(request)):
            raise self._missing(
                call,
                path,
                prompt,
                detail=(
                    f"the cassette at this key recorded {recorded_request!r}; this call is {dict(request)!r}"
                ),
            )
        response = document.get("response")
        if not isinstance(response, dict):
            raise FixtureFileError(path, "it has no `response` object")
        filing = filing_caselist()
        if filing is not None and filing not in caselists:
            write_pretty_json(path, {**document, _CASELISTS: sorted({*caselists, filing})})
        return RecordedCall(path=path, response=dict(response))  # pyright: ignore[reportUnknownArgumentType]

    def _missing(
        self, call: str, path: Path, prompt: ModelPrompt | None, *, detail: str | None = None
    ) -> MissingFixtureError:
        return MissingFixtureError(
            call=call,
            key=path.stem,
            location=path,
            prompt_id=prompt.prompt_id if prompt is not None else None,
            prompt_version=prompt.prompt_version if prompt is not None else None,
            detail=detail,
            hint=_HINT,
        )


class RecordReplayModelRouter:
    """A `ModelRouter` that records a real router's calls, replays them, or passes them through."""

    def __init__(
        self,
        delegate: ModelRouter | None,
        *,
        mode: ModelMode,
        cassette_dir: Path,
        environ: Mapping[str, str] | None = None,
    ) -> None:
        """Wrap `delegate` in `mode`, reading and writing cassettes under `cassette_dir`.

        `delegate` is the real router. Replay never holds it, so it may be `None` there; record
        and live need it. `environ` is where `CI` is read from, the process environment by default.

        Raises :class:`RecordingRefusedError` for record mode when `CI` is true, and
        `ConfigurationError` for record or live mode with no router to call.
        """
        if mode is ModelMode.RECORD:
            refuse_recording_in_ci(environ)
        if mode is not ModelMode.REPLAY and delegate is None:
            raise ConfigurationError(
                f"{mode.value} mode calls a real model router, and none was given", field="model_mode"
            )
        self.mode = mode
        """What this router does with each call."""
        self.cassettes = CassetteDirectory(cassette_dir)
        """Where cassettes are read from and written to."""
        self._delegate = None if mode is ModelMode.REPLAY else delegate

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        request = ModelRequest.build(task_class, prompt, schema, params)
        if self._delegate is None:
            return self._replay_structured(request, schema)
        if self.mode is not ModelMode.RECORD:
            return await self._delegate.generate_structured(task_class, prompt, schema, params)
        with receiving_answer() as received:
            try:
                response = await self._delegate.generate_structured(task_class, prompt, schema, params)
            except InvalidModelOutput as invalid:
                if received.received:
                    self.cassettes.write_structured(request, _refused_response(invalid, received.answer))
                raise
        self.cassettes.write_structured(request, response.model_dump(mode="json"))
        return response

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        if not texts or any(not text.strip() for text in texts):
            raise ValueError("embed needs at least one text, and no text may be blank")
        if self._delegate is None:
            return self._replay_embedding(texts)
        response = await self._delegate.embed(texts)
        if self.mode is ModelMode.RECORD:
            self.cassettes.write_embedding(texts, response.model_dump(mode="json"))
        return response

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        if not query.strip() or not documents:
            raise ValueError("rerank needs a query and at least one document")
        if self._delegate is None:
            return self._replay_rerank(query, documents)
        response = await self._delegate.rerank(query, documents)
        if self.mode is ModelMode.RECORD:
            self.cassettes.write_rerank(query, documents, response.model_dump(mode="json"))
        return response

    # Replay -----------------------------------------------------------------------------------

    def _replay_structured[OutputT: BaseModel](
        self, request: ModelRequest, schema: type[OutputT]
    ) -> ModelResponse[OutputT]:
        recorded = self.cassettes.read_structured(request)
        response = recorded.response
        if _PROBLEMS in response:
            refusal = _replayed_refusal(recorded, request.prompt)
            if refusal.model_id is None or refusal.usage is None:  # Too little recorded to answer with.
                raise refusal
            taken = validate_refused_answer(schema, response.get("output"), refusal)
            return _replayed_refused_answer(request, schema, taken, refusal.model_id, refusal.usage)
        route = _replayed_route(recorded, response.get("route"))
        usage = _validated(recorded, ModelUsage, response.get("usage"))
        prompt = request.prompt
        output = validate_model_output(schema, response.get("output"), prompt=prompt, model_id=route.model_id)
        return _validated(
            recorded,
            ModelResponse[schema],
            {
                "output": output,
                "route": route,
                "usage": usage,
                "prompt_id": prompt.prompt_id,
                "prompt_version": prompt.prompt_version,
                "provider_request_id": response.get("provider_request_id"),
                "invoked_at": response.get("invoked_at"),
            },
        )

    def _replay_embedding(self, texts: Sequence[str]) -> EmbeddingResponse:
        recorded = self.cassettes.read_embedding(texts)
        replayed = _validated(
            recorded,
            EmbeddingResponse,
            {**recorded.response, "route": _replayed_route(recorded, recorded.response.get("route"))},
        )
        if len(replayed.vectors) != len(texts):
            raise FixtureFileError(
                recorded.path, f"it holds {len(replayed.vectors)} vectors for {len(texts)} texts"
            )
        return replayed

    def _replay_rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        recorded = self.cassettes.read_rerank(query, documents)
        replayed = _validated(
            recorded,
            RerankResponse,
            {**recorded.response, "route": _replayed_route(recorded, recorded.response.get("route"))},
        )
        if sorted(result.index for result in replayed.results) != list(range(len(documents))):
            raise FixtureFileError(
                recorded.path, f"it does not rank each of the {len(documents)} documents once"
            )
        return replayed


def refuse_recording_in_ci(environ: Mapping[str, str] | None = None) -> None:
    """Raise :class:`RecordingRefusedError` when `CI` is true in `environ` (the process environment)."""
    if running_in_ci(environ):
        raise RecordingRefusedError(
            f"record mode is refused when {CI_VARIABLE}=true: CI replays cassettes and never "
            "records them. Record on a developer machine, with credentials, and commit the cassettes.",
            field="model_mode",
            source=f"env:{CI_VARIABLE}",
        )


def _refused_response(invalid: InvalidModelOutput, answer: JsonValue | None) -> dict[str, JsonValue]:
    """The cassette response of an answer the real router refused: what it said, and why it was refused."""
    return {
        "model_id": invalid.model_id,
        "output": answer,
        _PROBLEMS: [
            {"loc": list(problem.loc), "type": problem.type, "msg": problem.msg}
            for problem in invalid.problems
        ],
        "prompt_id": invalid.prompt_id,
        "prompt_version": invalid.prompt_version,
        "usage": invalid.usage.model_dump(mode="json") if invalid.usage is not None else None,
    }


def _replayed_refusal(recorded: RecordedCall, prompt: ModelPrompt) -> InvalidModelOutput:
    """The `InvalidModelOutput` the real router raised for the answer `recorded` holds, raised again.

    Its problems are the recorded ones, not the recorded output validated again: a router refuses
    some answers before validating them (a cut-off turn), and words some problems its own way (an
    answer with no tool call), and the repair request quotes the problems, so a replay that worded
    them differently would ask for a repair nobody recorded.
    """
    response = recorded.response
    try:
        problems = _RECORDED_PROBLEMS.validate_python(response.get(_PROBLEMS))
    except ValidationError as error:
        raise FixtureFileError(recorded.path, f"its recorded problems are not valid: {error}") from error
    model_id = response.get("model_id")
    if model_id is not None and not isinstance(model_id, str):
        raise FixtureFileError(recorded.path, "its recorded model id is not text or null")
    usage = response.get("usage")
    return InvalidModelOutput(
        prompt.prompt_id,
        prompt.prompt_version,
        describe_problems(problems),
        model_id=model_id,
        problems=problems,
        usage=_validated(recorded, ModelUsage, usage) if usage is not None else None,
    )


def _replayed_refused_answer[OutputT: BaseModel](
    request: ModelRequest, schema: type[OutputT], output: OutputT, model_id: str, usage: ModelUsage
) -> ModelResponse[OutputT]:
    """The response of an answer saved as refused that is kept now. A refusal records no route, request id
    or time, so the route holds the request's own values and the time is the fixtures' fixed one."""
    params = request.params
    return ModelResponse[schema](
        output=output,
        route=ResolvedRoute(
            task_class=request.task_class,
            provider=ModelProvider.FAKE,
            model_id=model_id,
            temperature=params.temperature,
            max_tokens=params.max_tokens,
            timeout_seconds=params.timeout_seconds or FAKE_TIMEOUT_SECONDS,
        ),
        usage=usage,
        prompt_id=request.prompt.prompt_id,
        prompt_version=request.prompt.prompt_version,
        invoked_at=FIXTURE_EPOCH,
    )


def _caselists(path: Path, document: Mapping[str, object]) -> list[str]:
    """The caselists `document` names, sorted; none for a cassette recorded before v1-e32-t31."""
    value = document.get(_CASELISTS)
    if value is None:
        return []
    named = cast(list[object], value) if isinstance(value, list) else None
    if named is None or not all(is_caselist_slug(one) for one in named):
        raise FixtureFileError(path, f"its `{_CASELISTS}` is not a list of caselist slugs")
    return sorted({str(one) for one in named})


def _caselists_already_at(path: Path) -> list[str]:
    """The caselists the file a recording replaces named: none when there is none, or it does not read."""
    try:
        document = read_json_object(path)
        return _caselists(path, document) if document is not None else []
    except FixtureFileError:
        return []


def _parsed_request(path: Path, value: object) -> ModelRequest:
    """A structured call's request as the value it means, every field it lacks at its default."""
    try:
        return ModelRequest.model_validate(value)
    except ValidationError as error:
        raise FixtureFileError(path, f"its recorded request is not valid: {error}") from error


def _replayed_route(recorded: RecordedCall, route: object) -> ResolvedRoute:
    """The recorded route, marked as answered offline: provider `fake`, no region, no profile."""
    original = _validated(recorded, ResolvedRoute, route)
    return original.model_copy(
        update={"provider": ModelProvider.FAKE, "region": None, "inference_profile": None}
    )


def _validated[ModelT: BaseModel](recorded: RecordedCall, model: type[ModelT], value: object) -> ModelT:
    try:
        return model.model_validate(value)
    except ValidationError as error:
        raise FixtureFileError(
            recorded.path, f"its recorded {model.__name__} is not valid: {error}"
        ) from error
