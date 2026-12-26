"""An answer whose only fault is an explanation over 1,000 characters is kept, its explanation shortened in
code; an answer with any other fault as well is repaired as before (v1-e09-t62).

`card.select` and `card.markup` both explain themselves in `rationale`, which nothing scores. A repair is a
second call that chooses the evidence afresh, so it is spent on a real fault only. The article is invented,
and every expected explanation and location is written out by hand.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Final, cast

import pytest
from pydantic import BaseModel, JsonValue

from debate_core.application.card_selection import CardSelector
from debate_core.application.errors import InvalidModelOutput, OutputProblem
from debate_core.application.model_errors import ModelOutputError
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard, repair_prompt
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelRequest,
    ModelResponse,
    TaskClass,
)
from debate_core.evidence.card_types import CardType
from debate_core.evidence.explanations import shorten_explanation
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.models.errors import MissingFixtureError
from debate_core.integrations.models.fixture_key import fixture_key
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.received_answer import hand_over_answer
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

PROMPTS: Final = Path(__file__).resolve().parents[4] / "prompts"
NEED: Final = "Night buses keep shift workers employed"
PARAGRAPHS: Final = (
    "The council met on Tuesday.",
    "Night buses carry bakers to work before dawn, and without one a baker soon loses the job.",
    "The meeting ended at nine.",
)
COPIED: Final = "Night buses carry bakers to work before dawn, and without one a baker"
"""Thirteen words of paragraph 2: one more than an explanation may repeat."""

SENTENCE: Final = "These words give the reason that the need asks us."
"""Fifty characters, so N of them, one space apart, are 51 x N - 1."""


def _sentences(count: int) -> str:
    return " ".join([SENTENCE] * count)


LONG: Final = _sentences(21)
"""1,070 characters. Nineteen sentences, 968 characters, fit in 1,000; twenty, 1,019, do not."""
SHORTENED: Final = _sentences(19)

TOO_LONG: Final = {
    "loc": ["rationale"],
    "type": "string_too_long",
    "msg": "String should have at most 1000 characters",
}
"""The one problem a repair is told of for such an answer, before this rule and with it."""

LENGTH_ALONE: Final = OutputProblem(
    loc=("rationale",), type="string_too_long", msg="String should have at most 1000 characters"
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


@pytest.fixture
async def loaded() -> LoadedSnapshot:
    service = SnapshotService(
        blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
    )
    text = "\n\n".join(PARAGRAPHS)
    snapshot = await service.create(
        article_id="0ART0000000000000000000062",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/night-buses",
        retrieved_at=FixedClock().now(),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


def _selection(paragraph: int = 2, rationale: str = "It ties the bus to the job.", **changes: Any) -> Any:
    tag = {
        "text": "Late transport keeps people in jobs",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.7,
    }
    return {
        "passages": [
            {
                "first_paragraph": paragraph,
                "last_paragraph": paragraph,
                "start_offset": 0,
                "end_offset": None,
            }
        ],
        "tag": {**tag, **changes.pop("tag", {})},
        "rationale": rationale,
        "confidence": 0.7,
        **changes,
    }


def _span(first_word: int, last_word: int) -> dict[str, JsonValue]:
    return {
        "paragraph": 2,
        "first_sentence": 1,
        "last_sentence": 1,
        "first_word": first_word,
        "last_word": last_word,
        "style": "underline",
        "purpose": None,
    }


def _markup(*words: tuple[int, int], rationale: str = "It keeps the service itself.", **changes: Any) -> Any:
    spans = [_span(*pair) for pair in words or ((1, 3),)]
    return {"spans": spans, "rationale": rationale, **changes}


def _offsets(rationale: str) -> Any:
    """The answer of `card.markup` 1.1.0, which names characters: "Night buses car", inside a word."""
    span = {"paragraph": 2, "start_offset": 0, "end_offset": 15, "style": "underline", "purpose": None}
    return {"spans": [span], "rationale": rationale}


def _asked(router: ScriptedModelRouter) -> list[str]:
    return [call.prompt.prompt_id for call in router.calls]


def _told(router: ScriptedModelRouter) -> object:
    """The problems the last call, a repair, was sent."""
    return router.calls[-1].prompt.variables["problems"]


def _selector(router: ModelRouter, registry: PromptRegistry, **options: Any) -> CardSelector:
    return CardSelector(StructuredOutputGuard(router, registry), **options)


# --------------------------------------------------------------------------------------------
# Only too long: kept, with no second call
# --------------------------------------------------------------------------------------------


async def test_a_selection_whose_only_fault_is_a_long_explanation_is_kept_as_answered(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    router = ScriptedModelRouter([_selection(rationale=LONG), _selection(3)])
    as_answered = await _selector(ScriptedModelRouter([_selection()]), registry).select(loaded, NEED)

    kept = await _selector(router, registry).select(loaded, NEED)

    assert _asked(router) == ["card.select"]
    assert kept.selection.rationale == SHORTENED
    assert kept.selection.model_copy(update={"rationale": "It ties the bus to the job."}) == (
        as_answered.selection
    )
    assert kept.rationale_shortened_from == 1070
    assert kept.metadata.repair_attempted is False
    assert as_answered.rationale_shortened_from is None
    assert "rationale_shortened_from" not in as_answered.model_dump(mode="json")


@pytest.mark.parametrize(
    ("version", "answer", "marked"),
    [
        pytest.param("2.0.0", _markup(rationale=LONG), (0, 17), id="by-number"),
        pytest.param("1.1.0", _offsets(LONG), (0, 17), id="by-offset-and-widened-to-whole-words"),
    ],
)
async def test_a_markup_whose_only_fault_is_a_long_explanation_is_kept_as_answered(
    registry: PromptRegistry, loaded: LoadedSnapshot, version: str, answer: Any, marked: tuple[int, int]
) -> None:
    router = ScriptedModelRouter([_selection(), answer])
    selector = _selector(router, registry, markup_version=version)

    kept = await selector.mark_up(loaded, await selector.select(loaded, NEED), NEED)

    assert _asked(router) == ["card.select", "card.markup"]
    assert [(span.start_offset, span.end_offset) for span in kept.markup.spans] == [marked]
    assert kept.markup.rationale == SHORTENED
    assert kept.rationale_shortened_from == 1070


async def test_a_repair_s_own_answer_is_kept_too_so_no_card_is_lost_for_length(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    router = ScriptedModelRouter([_selection(9), _selection(rationale=LONG)])

    kept = await _selector(router, registry).select(loaded, NEED)

    assert _asked(router) == ["card.select", "model.repair"]
    assert kept.selection.passages[0].first_paragraph == 2
    assert kept.selection.rationale == SHORTENED
    assert kept.metadata.repair_attempted is True


# --------------------------------------------------------------------------------------------
# Any other fault as well: repaired as before, and told what it was told before
# --------------------------------------------------------------------------------------------

EXTRA_KEY: Final = {
    "loc": ["evidence_text"],
    "type": "extra_forbidden",
    "msg": "Extra inputs are not permitted",
}
LONG_TAG: Final = {
    "loc": ["tag", "text"],
    "type": "string_too_long",
    "msg": "String should have at most 300 characters",
}


@pytest.mark.parametrize(
    ("answer", "told"),
    [
        pytest.param(_selection(rationale=f"{COPIED}. {LONG}"), [TOO_LONG], id="copies-inside-the-limit"),
        pytest.param(
            _selection(rationale=f"{SHORTENED} {COPIED}."), [TOO_LONG], id="copies-across-the-limit"
        ),
        pytest.param(_selection(rationale=f"{LONG} {COPIED}."), [TOO_LONG], id="copies-past-the-limit"),
        pytest.param(
            _selection(rationale=LONG, tag={"text": COPIED}), [TOO_LONG], id="copies-in-the-tag-as-well"
        ),
        pytest.param(_selection(9, rationale=LONG), [TOO_LONG], id="a-paragraph-the-article-lacks"),
        pytest.param(
            _selection(rationale=LONG, evidence_text="None."), [EXTRA_KEY, TOO_LONG], id="another-key"
        ),
        pytest.param(
            _selection(rationale=LONG, tag={"text": "a " * 151}), [LONG_TAG, TOO_LONG], id="a-long-tag"
        ),
        pytest.param(_selection(rationale="x" * 1001), [TOO_LONG], id="no-whole-word-to-keep"),
    ],
)
async def test_a_selection_with_any_other_fault_is_repaired_as_before(
    registry: PromptRegistry, loaded: LoadedSnapshot, answer: Any, told: list[Any]
) -> None:
    router = ScriptedModelRouter([answer, _selection(3)])

    repaired = await _selector(router, registry).select(loaded, NEED)

    assert _asked(router) == ["card.select", "model.repair"]
    assert _told(router) == told
    assert repaired.selection.passages[0].first_paragraph == 3
    assert repaired.metadata.repair_attempted is True
    assert repaired.rationale_shortened_from is None


@pytest.mark.parametrize(
    "answer",
    [
        pytest.param(_markup(rationale=f"{LONG} {COPIED}."), id="copies-past-the-limit"),
        pytest.param(_markup((1, 99), rationale=LONG), id="a-word-it-was-not-shown"),
        pytest.param(_markup((1, 3), (2, 4), rationale=LONG), id="spans-that-overlap"),
    ],
)
async def test_a_markup_with_any_other_fault_is_repaired_as_before(
    registry: PromptRegistry, loaded: LoadedSnapshot, answer: Any
) -> None:
    router = ScriptedModelRouter([_selection(), answer, _markup((4, 5))])
    selector = _selector(router, registry)

    repaired = await selector.mark_up(loaded, await selector.select(loaded, NEED), NEED)

    assert _asked(router) == ["card.select", "card.markup", "model.repair"]
    assert _told(router) == [TOO_LONG]
    assert [span.start_offset for span in repaired.markup.spans] == [18]
    assert repaired.rationale_shortened_from is None


async def test_a_card_is_refused_when_its_repair_is_too_long_and_copies_the_article(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    copying = _selection(rationale=f"{LONG} {COPIED}.")
    router = ScriptedModelRouter([copying, copying])

    with pytest.raises(ModelOutputError) as refused:
        await _selector(router, registry).select(loaded, NEED)

    assert [(problem.loc, problem.type) for problem in refused.value.problems] == [
        (("rationale",), "string_too_long")
    ]


async def test_the_rule_can_be_left_out_to_replay_a_report_made_before_it(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    router = ScriptedModelRouter([_selection(rationale=LONG), _selection(3)])

    selected = await _selector(router, registry, shortens_explanations=False).select(loaded, NEED)

    assert _asked(router) == ["card.select", "model.repair"]
    assert selected.selection.passages[0].first_paragraph == 3


# --------------------------------------------------------------------------------------------
# Saved answers: the rule reaches one recorded problem, and nothing saved is written again
# --------------------------------------------------------------------------------------------


class _LiveRouter(ScriptedModelRouter):
    """Hands record mode each answer as received, before validating it, as the real routers do."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if self._responses:
            hand_over_answer(cast(JsonValue, self._responses[0]))
        return await super().generate_structured(task_class, prompt, schema, params)


def _recorder(folder: Path, answer: Any) -> RecordReplayModelRouter:
    live = _LiveRouter([answer], model_id="invented-model")
    return RecordReplayModelRouter(live, mode=ModelMode.RECORD, cassette_dir=folder, environ={})


def _replayer(folder: Path) -> RecordReplayModelRouter:
    return RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=folder)


async def _save_as_before_the_rule(folder: Path, asked: ModelRequest, answer: Any) -> Path:
    """Saves `answer` to `asked` as a recording made before the rule did: refused, with its problems."""
    with pytest.raises(InvalidModelOutput):
        await _recorder(folder, answer).generate_structured(asked.task_class, asked.prompt, CardSelection)
    [saved] = folder.rglob("*.json")
    document = json.loads(saved.read_text(encoding="utf-8"))
    document["response"]["usage"] = {"input_tokens": 900, "output_tokens": 260, "latency_ms": 310.0}
    saved.write_text(json.dumps(document), encoding="utf-8")
    return saved


async def _first_request(registry: PromptRegistry, loaded: LoadedSnapshot) -> ModelRequest:
    router = ScriptedModelRouter([_selection()])
    await _selector(router, registry).select(loaded, NEED)
    return router.calls[0]


async def test_an_answer_saved_before_the_rule_is_kept_on_replay_and_its_file_is_untouched(
    registry: PromptRegistry, loaded: LoadedSnapshot, tmp_path: Path
) -> None:
    saved = await _save_as_before_the_rule(
        tmp_path, await _first_request(registry, loaded), _selection(rationale=LONG)
    )
    before = saved.read_bytes()

    kept = await _selector(_replayer(tmp_path), registry).select(loaded, NEED)

    assert kept.selection.rationale == SHORTENED
    assert kept.rationale_shortened_from == 1070
    assert (kept.metadata.model_id, kept.metadata.repair_attempted) == ("invented-model", False)
    assert [path.read_bytes() for path in tmp_path.rglob("*.json")] == [before]


CUT_OFF: Final[dict[str, object]] = {
    "loc": [],
    "type": "unfinished_answer",
    "msg": "the model stopped with 'max_tokens'",
}


@pytest.mark.parametrize("problems", [[CUT_OFF], [TOO_LONG, CUT_OFF]], ids=["alone", "beside-the-length"])
async def test_a_saved_answer_cut_off_at_the_token_limit_still_goes_to_its_repair(
    registry: PromptRegistry, loaded: LoadedSnapshot, tmp_path: Path, problems: list[Any]
) -> None:
    """Its recorded problems are replayed as recorded, though its explanation is too long as well."""
    asked = await _first_request(registry, loaded)
    saved = await _save_as_before_the_rule(tmp_path, asked, _selection(rationale=LONG))
    document = json.loads(saved.read_text(encoding="utf-8"))
    document["response"]["problems"] = problems
    saved.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(MissingFixtureError, match="model.repair"):
        await _selector(_replayer(tmp_path), registry).select(loaded, NEED)


async def test_a_caller_with_no_rule_is_refused_the_saved_long_answer_as_before(
    registry: PromptRegistry, loaded: LoadedSnapshot, tmp_path: Path
) -> None:
    asked = await _first_request(registry, loaded)
    await _save_as_before_the_rule(tmp_path, asked, _selection(rationale=LONG))

    with pytest.raises(InvalidModelOutput) as refused:
        await _replayer(tmp_path).generate_structured(asked.task_class, asked.prompt, CardSelection)

    assert refused.value.problems == (LENGTH_ALONE,)


async def test_a_kept_answer_is_recorded_with_the_explanation_whole_and_replays_the_same(
    registry: PromptRegistry, loaded: LoadedSnapshot, tmp_path: Path
) -> None:
    recorded = await _selector(_recorder(tmp_path, _selection(rationale=LONG)), registry).select(loaded, NEED)
    [saved] = tmp_path.rglob("*.json")
    response = json.loads(saved.read_text(encoding="utf-8"))["response"]

    replayed = await _selector(_replayer(tmp_path), registry).select(loaded, NEED)

    assert response["output"]["rationale"] == LONG
    assert "problems" not in response
    assert (replayed.selection, replayed.rationale_shortened_from) == (recorded.selection, 1070)


# --------------------------------------------------------------------------------------------
# The request: each pinned prompt asks what it asked before the rule, under the same key
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("prompt_id", "version", "asked", "repair"),
    [
        (
            "card.select",
            "1.1.0",
            ("25cab335de3bb260d60b2aa425698453fc09e2dc4a08cb14397a9f545a456e37", "282ee057f38a14a1"),
            ("7f9358ec74ac8007c5896c51975d6dad1d0d4b258fdf5fc9d08a830e5120fb2f", "8ad07b9844bc21d6"),
        ),
        (
            "card.select",
            "1.2.0",
            ("a89d11329ceaa8d4e7149c138ecc04e0f76df1daa083034b1a6dba9246a53c21", "90cf9183aa9de914"),
            ("4e37ffcc8b66c0b41dcf4c4701acb0cde83227920c297066dfdbddb80bd82c1e", "92271d19c2bc0286"),
        ),
        (
            "card.select",
            "1.4.0",
            ("0cfb88fd1f6375354eb5061ca39c705f95f1187c218d7830103283b6d3a329be", "9d517e5c644bd0c2"),
            ("0d2d3f1d34e05b5c3c0bb7df6a34ed04c36028b08daf22c64305e58aeb4c93d6", "23129bfa7b9a430b"),
        ),
        (
            "card.markup",
            "2.0.0",
            ("c12e39a9fa5a5ed8d67b1de1811f2d5f47432ce8ad5a4af37fd8355a637f3829", "48a6eb10128a0dc8"),
            ("233666e004ae0b4fe387b76d1950bebe3522f914ed521843e311974626cb4f0d", "c1f894a94cf7bb25"),
        ),
        (
            "card.markup",
            "2.2.0",
            ("d6b92306f82eb749790e9381b38e79aa7f588b6a3b79c521e7fec10ecc3778a6", "d3899fc40d12d214"),
            ("2c75ff11e93ee7b5d77e5941a244894c7913b7ee84833926b5dddf5ca9b22274", "5a1f53fb155d4757"),
        ),
    ],
)
def test_each_pinned_prompt_sends_the_request_and_the_key_it_sent_before_the_rule(
    registry: PromptRegistry, prompt_id: str, version: str, asked: tuple[str, str], repair: tuple[str, str]
) -> None:
    """The keys and the digests of what is sent (system text, user text and schema) were taken at 702d0fa,
    before the rule was written; each second pair is the repair's, told of the length alone."""
    schema = registry.get(prompt_id, version).schema
    variables: dict[str, JsonValue] = {"research_need": NEED}
    if prompt_id == "card.select":
        variables["numbered_snapshot"] = "[P1] Buses run."
        if version == "1.4.0":
            variables["card_type"] = CardType.LINK.value
    else:
        variables |= {
            "tag": "Late transport keeps jobs",
            "passages": "- [P1.S1] to [P1.S1]",
            "numbered_passages": "[P1.S1] 1|Buses 2|run.",
        }
    prompt = ModelPrompt(prompt_id=prompt_id, prompt_version=version, variables=variables)
    told = (LENGTH_ALONE,)

    def sent(prompt: ModelPrompt) -> tuple[str, str]:
        rendered = registry.render(prompt)
        body = [rendered.system, rendered.user, schema.model_json_schema()]
        text = json.dumps(body, sort_keys=True, ensure_ascii=False)
        request = ModelRequest.build(TaskClass.COMPLEX_REASONING, prompt, schema)
        return fixture_key(request), hashlib.sha256(text.encode()).hexdigest()[:16]

    assert sent(prompt) == asked
    assert sent(repair_prompt(prompt, registry.render(prompt), schema, told)) == repair


# --------------------------------------------------------------------------------------------
# What is cut from an explanation
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("explanation", "limit", "shortened"),
    [
        ("One bus runs. Two stop. Three wait.", 24, "One bus runs. Two stop."),
        ("One bus runs. Two stop. Three wait.", 23, "One bus runs. Two stop."),
        ("One bus runs. Two stop. Three wait.", 22, "One bus runs."),
        ("One bus runs and two more stop", 14, "One bus runs"),
        ("One bus runs and two more stop", 12, "One bus runs"),
        ("One bus runs and two more stop", 11, "One bus"),
        ("  One bus runs. Two stop.", 16, "One bus runs."),
        ("Omnibuses run", 8, None),
    ],
)
def test_an_explanation_is_cut_at_its_last_whole_sentence_or_else_its_last_whole_word(
    explanation: str, limit: int, shortened: str | None
) -> None:
    assert shorten_explanation(explanation, limit) == shortened
