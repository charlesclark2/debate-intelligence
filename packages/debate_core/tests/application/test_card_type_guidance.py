"""card.select 1.4.0: 1.2.0 with the coach's guidance for the card's type, given, never guessed (v1-e09-t17).

1.4.0 is 1.2.0's text exactly, with one block in the user turn between the research need and the
source when the card's type is one of the five tested types: the coach-approved paragraph for that
type, then the coach's rule for every type (one continuous passage of whole paragraphs). With no type,
and for kritik, which no golden card tests yet (the PM's ruling Q12 A of 2026-12-15), it renders
exactly as 1.2.0 does.

`CardSelector` sends the type only to a version whose template reads it. Since the PM's ruling Q18 A
(2026-12-17) a cut whose type is known selects with `models.card_select_typed_version` when it is set,
and an untyped cut with the version it uses today; unset, no type is sent. A typed version that reads
no type is refused when the selector is built, before any call.
"""

from __future__ import annotations

import asyncio
import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

import pytest
from pydantic import JsonValue

from debate_core.application import card_selection
from debate_core.application.card_selection import (
    CARD_TYPE_FROM_VERSION,
    SELECTION_TASK_CLASS,
    CardSelector,
    offered_card_types,
    takes_card_type,
)
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.domain.model_contracts import ModelPrompt, RenderedPrompt
from debate_core.evidence.card_types import CardType
from debate_core.evidence.selection_contract import CARD_SELECT_PROMPT_ID, CardSelection
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

pytestmark = pytest.mark.anyio

REPO_ROOT: Final = Path(__file__).resolve().parents[4]
PROMPTS: Final = REPO_ROOT / "prompts"
GUIDED: Final = "1.4.0"
UNGUIDED: Final = "1.2.0"
NEED: Final = "Harbor DA link: dredging cuts closes the channel to cargo"
SNAPSHOT: Final = "[P1] One invented paragraph.\n\n[P2] Another invented paragraph."
TESTED: Final = (
    CardType.UNIQUENESS,
    CardType.LINK,
    CardType.INTERNAL_LINK,
    CardType.IMPACT,
    CardType.ANSWERS,
)
OPENING: Final = {
    CardType.UNIQUENESS: "This is a uniqueness card. It proves where things stand and where they are heading",
    CardType.LINK: "This is a link card. It proves that the action the need names",
    CardType.INTERNAL_LINK: "This is an internal-link card. It proves one step in the middle of a chain",
    CardType.IMPACT: "This is an impact card. It proves why the outcome at the end of the chain matters",
    CardType.ANSWERS: "This is an answers card. It responds to an argument the other side makes",
}
"""The first words of each tested type's coach-approved paragraph."""
ROLE: Final = {
    CardType.UNIQUENESS: "In argument_role, answer uniqueness.",
    CardType.LINK: "In argument_role, answer link.",
    CardType.INTERNAL_LINK: "In argument_role, answer internal_link.",
    CardType.IMPACT: "In argument_role, answer impact.",
    CardType.ANSWERS: "In argument_role, name the link of the chain the answer is about.",
}
"""How each paragraph names the role (the PM's ruling Q6 A): the type's own, or for answers the link."""
WHOLE_PARAGRAPHS: Final = (
    "Whatever the type, cut the card as one continuous passage of whole paragraphs: start at the "
    "beginning of a paragraph (start_offset 0) and end at the end of a paragraph (end_offset null), "
    "never partway through either, even when a paragraph's opening or closing sentences are off the "
    "claim. When what the card needs is in paragraphs 1, 3 and 7, cut paragraphs 1 to 7, every "
    "paragraph between them included."
)
"""The coach's rule for every type (C5, and CQ2's answer of 2026-12-15)."""

SELECTION: Final[dict[str, JsonValue]] = {
    "passages": [{"first_paragraph": 1, "last_paragraph": 2, "start_offset": 0, "end_offset": None}],
    "tag": {
        "text": "Dredging cuts close the channel to cargo",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.8,
    },
    "rationale": "Paragraphs 1 and 2 set out the cut and its effect on the channel.",
    "confidence": 0.7,
}


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def _render(registry: PromptRegistry, version: str, card_type: str | None = None) -> RenderedPrompt:
    variables: dict[str, JsonValue] = {"research_need": NEED, "numbered_snapshot": SNAPSHOT}
    if takes_card_type(version):
        variables["card_type"] = card_type
    return registry.render(
        ModelPrompt(prompt_id=CARD_SELECT_PROMPT_ID, prompt_version=version, variables=variables)
    )


async def _loaded() -> LoadedSnapshot:
    service = SnapshotService(
        blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
    )
    text = "One invented paragraph.\n\nAnother invented paragraph."
    snapshot = await service.create(
        article_id="0ART0000000000000000000017",
        raw_bytes=text.encode("utf-8"),
        extracted_text=text,
        canonical_url="https://invented.example/harbor",
        retrieved_at=datetime(2026, 12, 15, 9, 0, tzinfo=UTC),
        extractor_version="invented-extractor/1",
        provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
        access_status=AccessStatus.ACCESSIBLE,
    )
    return await service.load(snapshot)


@pytest.fixture
def loaded() -> LoadedSnapshot:
    return asyncio.run(_loaded())


def _selector(router: ScriptedModelRouter, registry: PromptRegistry, version: str) -> CardSelector:
    return CardSelector(StructuredOutputGuard(router, registry), select_version=version)


# --------------------------------------------------------------------------------------------
# The prompt
# --------------------------------------------------------------------------------------------


def test_select_1_4_0_is_released_and_locked_with_its_body(registry: PromptRegistry) -> None:
    prompt = registry.get(CARD_SELECT_PROMPT_ID, GUIDED)
    lock = json.loads((PROMPTS / "prompts.lock.json").read_text(encoding="utf-8"))

    assert prompt.spec.status.value == "released"
    assert prompt.schema is CardSelection
    assert prompt.spec.task_class is SELECTION_TASK_CLASS
    assert prompt.variables == {"research_need", "numbered_snapshot", "card_type"}
    assert lock["prompts"][CARD_SELECT_PROMPT_ID][GUIDED]["body_sha256"] == prompt.body_sha256


@pytest.mark.parametrize("card_type", [None, CardType.KRITIK.value])
def test_select_1_4_0_with_no_tested_type_renders_exactly_as_1_2_0(
    registry: PromptRegistry, card_type: str | None
) -> None:
    """No type, or kritik, whose paragraph waits in the session report: no block at all."""
    assert _render(registry, GUIDED, card_type) == _render(registry, UNGUIDED)


@pytest.mark.parametrize("card_type", TESTED)
def test_select_1_4_0_gives_a_tested_type_its_paragraph_and_the_whole_paragraph_rule(
    registry: PromptRegistry, card_type: CardType
) -> None:
    guided = _render(registry, GUIDED, card_type.value)
    unguided = _render(registry, UNGUIDED)
    block = guided.user.removeprefix(f"Research need: {NEED}\n\n").removesuffix(
        f"\n\nThe source:\n\n{SNAPSHOT}"
    )
    type_paragraph, rule = block.split("\n\n")

    assert guided.system == unguided.system, "the block is in the user turn only"
    assert guided.user == f"Research need: {NEED}\n\n{block}\n\nThe source:\n\n{SNAPSHOT}"
    assert type_paragraph.startswith(f"Card type: {card_type.value}. {OPENING[card_type]}")
    assert type_paragraph.endswith(ROLE[card_type])
    assert rule == WHOLE_PARAGRAPHS
    others = [OPENING[other] for other in TESTED if other is not card_type]
    assert not any(opening in guided.user for opening in others), "one paragraph, the type's own"


def test_select_1_4_0_uniqueness_counts_a_forecast_of_the_status_quo(registry: PromptRegistry) -> None:
    """C4: uniqueness may predict (a bill passing, an election); it stops at what a new action changes."""
    user = _render(registry, GUIDED, CardType.UNIQUENESS.value).user

    assert "whether a bill will pass or fail, which party will win an election" in user
    assert "Stop where the source turns from the status quo and its course to what a new action" in user
    assert "describing the present to predicting" not in user, "the second draft's stopping point"


def test_select_1_4_0_answers_cuts_a_source_that_does_not_set_up_the_view(registry: PromptRegistry) -> None:
    """C2: the setup when present; when absent, the card is cut anyway and not marked down for it."""
    user = _render(registry, GUIDED, CardType.ANSWERS.value).user

    assert "When the author sets up the view they answer, start there" in user
    assert "cut the card all the same" in user
    assert "do not count its absence against it in need_alignment" in user


def test_select_1_5_0_gives_kritik_its_paragraph_and_the_whole_paragraph_rule(
    registry: PromptRegistry,
) -> None:
    """v1-e09-t24: the paragraph the coach approved in v1-e09-t17, less the sentence that let a kritik card
    leave a stretch out (the PM's ruling Q4 A of 2026-12-24)."""
    block = (
        _render(registry, "1.5.0", CardType.KRITIK.value)
        .user.removeprefix(f"Research need: {NEED}\n\n")
        .removesuffix(f"\n\nThe source:\n\n{SNAPSHOT}")
    )
    paragraph, rule = block.split("\n\n")

    assert paragraph.startswith("Card type: kritik. This is a kritik card. It criticizes the assumptions,")
    assert paragraph.endswith("name the link of the chain the criticism is aimed at.")
    assert "Leave out only a stretch" not in paragraph
    assert rule == WHOLE_PARAGRAPHS


@pytest.mark.parametrize("card_type", [None, *(one.value for one in TESTED)])
def test_select_1_5_0_changes_nothing_but_kritik(registry: PromptRegistry, card_type: str | None) -> None:
    assert _render(registry, "1.5.0", card_type) == _render(registry, GUIDED, card_type)


# --------------------------------------------------------------------------------------------
# The selector
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("version", "reads"),
    [("1.0.0", False), ("1.2.0", False), ("1.3.0", False), (GUIDED, True), ("1.10.0", True)],
)
def test_a_select_version_reads_the_type_from_1_4_0_on(version: str, reads: bool) -> None:
    assert CARD_TYPE_FROM_VERSION == GUIDED
    assert takes_card_type(version) is reads


@pytest.mark.parametrize("card_type", list(CardType))
async def test_the_selector_sends_1_4_0_the_type_it_is_given(
    registry: PromptRegistry, loaded: LoadedSnapshot, card_type: CardType
) -> None:
    router = ScriptedModelRouter([SELECTION])

    await _selector(router, registry, GUIDED).select(loaded, NEED, card_type)

    [request] = router.calls
    assert request.prompt.prompt_version == GUIDED
    assert request.prompt.variables["card_type"] == card_type.value


async def test_the_selector_sends_1_4_0_a_null_type_when_none_is_known(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    router = ScriptedModelRouter([SELECTION])

    await _selector(router, registry, GUIDED).select(loaded, NEED)

    [request] = router.calls
    assert "card_type" in request.prompt.variables
    assert request.prompt.variables["card_type"] is None
    assert registry.render(request.prompt) == _render(registry, UNGUIDED)


async def test_the_selector_sends_a_version_that_reads_no_type_exactly_what_it_sent_before(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    router = ScriptedModelRouter([SELECTION])

    await _selector(router, registry, UNGUIDED).select(loaded, NEED)

    [request] = router.calls
    assert set(request.prompt.variables) == {"research_need", "numbered_snapshot"}


def _typed_selector(
    router: ScriptedModelRouter, registry: PromptRegistry, version: str, typed: str | None
) -> CardSelector:
    return CardSelector(
        StructuredOutputGuard(router, registry), select_version=version, typed_select_version=typed
    )


@pytest.mark.parametrize("card_type", TESTED)
async def test_a_typed_cut_selects_with_the_typed_version_and_sends_it_the_card_type(
    registry: PromptRegistry, loaded: LoadedSnapshot, card_type: CardType
) -> None:
    """The PM's ruling Q18 A: with `models.card_select_typed_version` set, a cut whose type is known is
    selected by that version, given the type."""
    router = ScriptedModelRouter([SELECTION])

    await _typed_selector(router, registry, UNGUIDED, GUIDED).select(loaded, NEED, card_type)

    [request] = router.calls
    assert request.prompt.prompt_version == GUIDED
    assert request.prompt.variables["card_type"] == card_type.value


async def test_a_kritik_cut_selects_with_the_untyped_version_until_the_typed_one_guides_kritik(
    registry: PromptRegistry, loaded: LoadedSnapshot, tmp_path: Path
) -> None:
    """The PM's rulings 5 and 6 on v1-e09-t34: which types a version guides is read from its own text, so a
    later version with a kritik paragraph selects a kritik card with nothing changed here."""
    router = ScriptedModelRouter([SELECTION])
    await _typed_selector(router, registry, UNGUIDED, GUIDED).select(loaded, NEED, CardType.KRITIK)
    [request] = router.calls
    assert request.prompt.prompt_version == UNGUIDED
    assert set(request.prompt.variables) == {"research_need", "numbered_snapshot"}

    later = (PROMPTS / "card" / "select@1.4.0.md").read_text(encoding="utf-8")
    later = later.replace("version: 1.4.0", "version: 9.0.0").replace(
        '"answers") -%}', '"answers", "kritik") -%}'
    )
    (tmp_path / "select@9.0.0.md").write_text(later, encoding="utf-8")
    shutil.copy(PROMPTS / "card" / "select@1.2.0.md", tmp_path)
    shutil.copytree(PROMPTS / "model", tmp_path / "model")
    router = ScriptedModelRouter([SELECTION])
    await _typed_selector(router, PromptRegistry.load(tmp_path), UNGUIDED, "9.0.0").select(
        loaded, NEED, CardType.KRITIK
    )
    [request] = router.calls
    assert request.prompt.prompt_version == "9.0.0"


def test_the_types_on_offer_are_the_promoted_typed_version_s_guided_ones_and_none_without_one(
    registry: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert offered_card_types(registry) == frozenset(), "no typed version is promoted"

    monkeypatch.setattr(card_selection, "CARD_SELECT_TYPED_VERSION", GUIDED)

    assert offered_card_types(registry) == frozenset(TESTED)


async def test_an_untyped_cut_selects_with_the_version_it_uses_today_unchanged_when_a_typed_one_is_set(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    """Q7 A: with no type, a cut calls the version it uses today, exactly as before."""
    router = ScriptedModelRouter([SELECTION])

    await _typed_selector(router, registry, UNGUIDED, GUIDED).select(loaded, NEED)

    [request] = router.calls
    assert request.prompt.prompt_version == UNGUIDED
    assert set(request.prompt.variables) == {"research_need", "numbered_snapshot"}


@pytest.mark.parametrize("version", ["1.1.0", UNGUIDED])
async def test_with_no_typed_version_set_a_card_type_is_sent_nowhere(
    registry: PromptRegistry, loaded: LoadedSnapshot, version: str
) -> None:
    """Q18 A: unset sends no type. Prod's cut, which may not set one, cuts a typed card as it always did."""
    router = ScriptedModelRouter([SELECTION])

    await _typed_selector(router, registry, version, None).select(loaded, NEED, CardType.LINK)

    [request] = router.calls
    assert request.prompt.prompt_version == version
    assert set(request.prompt.variables) == {"research_need", "numbered_snapshot"}


@pytest.mark.parametrize("typed", ["1.1.0", UNGUIDED, "1.3.0"])
def test_a_typed_version_that_reads_no_card_type_is_refused_before_any_call(
    registry: PromptRegistry, typed: str
) -> None:
    router = ScriptedModelRouter([SELECTION])

    with pytest.raises(ValueError, match=rf"card\.select {typed} reads no card type") as refused:
        _typed_selector(router, registry, UNGUIDED, typed)

    assert "1.4.0" in str(refused.value)
    assert router.calls == []


def test_the_card_types_are_the_research_s_six() -> None:
    assert [card_type.value for card_type in CardType] == [
        "uniqueness",
        "link",
        "internal-link",
        "impact",
        "answers",
        "kritik",
    ]
