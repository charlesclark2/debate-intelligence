"""Counting far-apart passages on real needs: what is counted, what is asked twice, what is said (v1-e09-t73).

The needs and articles are invented, and a scripted router stands where the model would be.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import BaseModel
from tests.evals.card_spans import real_needs
from tests.evals.card_spans.invented_corpus import FETCHED_AT, REPO_ROOT, run

from debate_core.application.errors import ProviderUnavailable
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, ModelUsage, TaskClass
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

SONNET: Final = "anthropic.claude-sonnet-4-6"
NEED: Final = "Zebra levies fund lanterns"
"""In every need, so a line that quotes one is caught."""


def article(number: int, between: int) -> LoadedSnapshot:
    """Two short paragraphs with one of `between` characters, breaks included, lying between them."""
    paragraphs = [f"Opening claim {number}.", "a" * (between - 4), "Closing claim."]
    service = SnapshotService(
        blobs=InMemorySnapshotStore(),
        clock=FixedClock(FETCHED_AT),
        id_generator=SequentialIdGenerator(f"S{number}"),
    )
    snapshot = run(
        service.create(
            article_id=SequentialIdGenerator(f"A{number}").new_id(),
            raw_bytes=str(number).encode(),
            extracted_text="\n\n".join(paragraphs),
            canonical_url=f"https://invented.example/{number}",
            retrieved_at=FETCHED_AT,
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
            content_type="text/html",
        )
    )
    return run(service.load(snapshot))


def answer(*paragraphs: int, alignment: str = "direct") -> dict[str, Any]:
    return {
        "passages": [
            {"first_paragraph": at, "last_paragraph": at, "start_offset": 0, "end_offset": None}
            for at in paragraphs
        ],
        "tag": {
            "text": "A claim",
            "argument_role": "link",
            "need_alignment": alignment,
            "confidence": 0.7,
        },
        "rationale": "It states the claim.",
        "confidence": 0.7,
    }


class PricedRouter(ScriptedModelRouter):
    """A scripted router whose every answer is Sonnet 4.6's and cost $1.00."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        response = await super().generate_structured(task_class, prompt, schema, params)
        return response.model_copy(
            update={"usage": ModelUsage(input_tokens=333_333, output_tokens=0, latency_ms=1.0)}
        )


class World:
    """A folder with a plan, its articles, and `main` wired to a scripted model."""

    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch, gaps: dict[int, int]) -> None:
        self.folder = folder
        self.model = PricedRouter(model_id=SONNET)
        self.caps: list[float] = []
        needs = [{"number": number, "need": f"{NEED} {number}", "snapshot_id": "x"} for number in gaps]
        (folder / "plan.json").write_text(json.dumps({"format": "real-needs/1", "needs": needs}))
        articles = {number: article(number, gap) for number, gap in gaps.items()}

        async def load(*_: Any) -> dict[int, LoadedSnapshot]:
            return articles

        def recorder(cassettes: Path, cap: float) -> RecordReplayModelRouter:
            self.caps.append(cap)
            return RecordReplayModelRouter(
                self.model, mode=ModelMode.RECORD, cassette_dir=cassettes, environ={}
            )

        monkeypatch.setattr(real_needs, "_container", lambda: None)
        monkeypatch.setattr(real_needs, "_load", load)
        monkeypatch.setattr(real_needs, "_recorder", recorder)

    def ask(self, *answers: Any, cap: str = "20") -> int:
        for one in answers:
            self.model.enqueue(one)
        return real_needs.main(["ask", str(self.folder), "--max-cost", cap])


def test_only_a_cut_with_a_gap_past_the_distance_is_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The longest article is asked first. 5,000 characters is not over 5,000, passages named out of order
    are measured in the article's order, and an answer that supports nothing makes no cut to count."""
    world = World(tmp_path, monkeypatch, {1: 5000, 2: 5001, 3: 8001, 4: 8002, 5: 8003, 6: 8004})
    refused = answer(9)
    assert (
        world.ask(
            answer(2),
            refused,
            refused,
            answer(1, 3, alignment="tangential"),
            answer(3, 1),
            answer(1, 3),
            answer(1, 3),
        )
        == 0
    )
    said = capsys.readouterr().out
    assert "needs asked: 6" in said
    assert "answers refused after their repair: 1" in said
    assert "so no card: 1" in said
    assert "cuts: 4" in said
    assert "cuts whose answer named several passages: 3" in said
    assert "gap over 3,000: 3" in said
    assert "cuts with a largest gap over 5,000: 2" in said
    assert "cuts with a largest gap over 8,000: 1" in said
    assert "make no card and have a gap over 5,000: 1" in said
    assert "RULING: fewer than 4" in said
    assert NEED not in said
    assert "invented.example" not in said


def test_four_cuts_past_the_distance_go_on_to_the_second_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    world = World(tmp_path, monkeypatch, {number: 6000 + number for number in range(1, 5)})
    assert world.ask(*[answer(1, 3)] * 4) == 0
    assert "RULING: at least 4" in capsys.readouterr().out


def test_a_stopped_run_keeps_its_answers_and_their_cost_counts_against_the_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """The provider fails on the second of three needs. The next run asks the last two alone, with $1 less."""
    world = World(tmp_path, monkeypatch, {1: 100, 2: 200, 3: 300})
    assert world.ask(answer(1), ProviderUnavailable("down"), cap="3") == 2
    assert "stopped by ProviderUnavailable" in capsys.readouterr().out
    assert world.ask(answer(1), answer(1), cap="3") == 0
    assert len(world.model.calls) == 4
    assert world.caps == [3.0, pytest.approx(2.0, abs=0.01)]


def test_nothing_is_asked_once_the_answers_cost_the_whole_cap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = World(tmp_path, monkeypatch, {1: 100, 2: 200})
    assert world.ask(answer(1), ProviderUnavailable("down")) == 2
    asked = len(world.model.calls)
    assert world.ask(answer(1), cap="0.5") == 2
    assert len(world.model.calls) == asked


def test_a_folder_inside_the_repository_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    assert real_needs.main(["count", str(REPO_ROOT / "docs")]) == 2
    assert "outside every checkout" in capsys.readouterr().out
