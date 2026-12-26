"""card.select 1.6.0 to 1.8.0: worked examples of where a card starts and stops, by card type (v1-e09-t19).

Each version adds one thing to the one before, so a recording can say which change did what:

* **1.6.0** is 1.4.0 with the coach's uniqueness rule.
* **1.7.0** adds three examples to a typed card's prompt, the type's own and two that every type gets, and
  the coach's rule that an answers card stops once the claim is answered.
* **1.8.0** changes one line: a card is as long as the argument it holds.

Every example is an invented article, so no card can be shown one made from itself or from its own
article. What holds that here is that no example shares four words in a row with any golden card's need, tag
or cite. The articles are not in the repository, so the same count against them is a local step.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Final

import pytest
from pydantic import JsonValue

from debate_core.domain.model_contracts import ModelPrompt, RenderedPrompt
from debate_core.evidence.card_types import CardType
from debate_core.evidence.selection_contract import CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.prompt_registry import PromptRegistry

REPO_ROOT: Final = Path(__file__).resolve().parents[4]
GOLDEN_CARDS: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"
BASELINE: Final = "1.4.0"
UNIQUENESS_ALONE: Final = "1.6.0"
EXAMPLES: Final = "1.7.0"
EXAMPLES_AND_LENGTH: Final = "1.8.0"

ITS_OWN: Final = {
    CardType.UNIQUENESS: "Example: a uniqueness card starts at the first claim it uses",
    CardType.LINK: "Example: a link card starts where the action is introduced",
    CardType.INTERNAL_LINK: "Example: an internal-link card proves the middle step of an argument",
    CardType.IMPACT: "Example: an impact card holds every consequence in the run",
    CardType.ANSWERS: "Example: an answers card stops once the other side is answered",
}
SHARED: Final = (
    "Example: the article proves two claims, and the need asks for the first",
    "Example: the card is short, and more support comes much later",
)
OPENING: Final = "Three worked examples follow. Their articles are invented."
RUN_THROUGH_EVERY_REASON: Final = (
    "Run through every reason and piece of evidence the author gives against the claim."
)
STOP_ONCE_ANSWERED: Final = (
    "Run through every new reason the author gives against the claim, with the evidence that proves it, and "
    "stop once the claim is answered, even when the next paragraphs are more examples of the same proof."
)
USUAL_LENGTH: Final = (
    "- A finished card usually runs to 250 to 750 words. When the source's argument is shorter than 250 "
    "words, cut the argument and do not pad it. Never cut more than the argument, and never stop partway "
    "through the warrant."
)
AS_LONG_AS_ITS_ARGUMENT: Final = (
    "- A card is as long as the argument it holds. Some are a single paragraph of about sixty words, and "
    "some run section after section past a thousand. Do not pad a short argument, and do not stop a long "
    "one because it is getting long. Never cut more than the argument, and never stop partway through the "
    "warrant."
)
WORDS_IN_A_ROW: Final = 4


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPO_ROOT / "prompts")


def _render(registry: PromptRegistry, version: str, card_type: CardType | None) -> RenderedPrompt:
    variables: dict[str, JsonValue] = {
        "research_need": "Harbor DA link: dredging cuts closes the channel to cargo",
        "numbered_snapshot": "[P1] One invented paragraph.\n\n[P2] Another invented paragraph.",
        "card_type": None if card_type is None else card_type.value,
    }
    return registry.render(
        ModelPrompt(prompt_id=CARD_SELECT_PROMPT_ID, prompt_version=version, variables=variables)
    )


def _paragraphs(rendered: RenderedPrompt) -> list[str]:
    return rendered.user.split("\n\n")


def _examples(rendered: RenderedPrompt) -> list[str]:
    return [one for one in _paragraphs(rendered) if one.startswith("Example: ")]


# --------------------------------------------------------------------------------------------
# Which examples a card is shown
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("version", [EXAMPLES, EXAMPLES_AND_LENGTH])
@pytest.mark.parametrize("card_type", list(ITS_OWN))
def test_a_typed_card_is_shown_its_type_s_example_and_then_the_two_every_type_gets(
    registry: PromptRegistry, version: str, card_type: CardType
) -> None:
    """They stand between the rules and the source, after the words that say they are invented."""
    paragraphs = _paragraphs(_render(registry, version, card_type))
    [opening] = [at for at, one in enumerate(paragraphs) if one.startswith(OPENING)] or [-1]

    assert [one.splitlines()[0] for one in paragraphs[opening + 1 : opening + 4]] == [
        ITS_OWN[card_type],
        *SHARED,
    ]
    assert paragraphs[opening - 1].startswith("Whatever the type, cut the card as one continuous passage")
    assert paragraphs[opening + 4] == "The source:"


# --------------------------------------------------------------------------------------------
# What each version changes, and nothing else
# --------------------------------------------------------------------------------------------


def test_the_uniqueness_paragraph_starts_a_card_at_the_first_claim_it_uses_in_1_6_0(
    registry: PromptRegistry,
) -> None:
    """The coach's rule from pf-014, in the words approved on 2026-12-26."""
    before = _render(registry, BASELINE, CardType.UNIQUENESS).user
    after = _render(registry, UNIQUENESS_ALONE, CardType.UNIQUENESS).user

    assert "Start the card at the first coherent part of the article" in before
    assert "Start the card at the first coherent part of the article" not in after
    assert (
        "Start the card where the source makes the first claim, or gives the first warrant, that the card "
        "uses, with enough context before it for the card to read on its own."
    ) in after
    assert "not a heading, a caption or a byline" in after


@pytest.mark.parametrize("card_type", [None, *(one for one in CardType if one is not CardType.UNIQUENESS)])
def test_1_6_0_changes_no_example_type_but_uniqueness(
    registry: PromptRegistry, card_type: CardType | None
) -> None:
    assert _render(registry, UNIQUENESS_ALONE, card_type) == _render(registry, BASELINE, card_type)


@pytest.mark.parametrize("card_type", list(ITS_OWN))
def test_1_7_0_adds_the_examples_and_the_answers_rule_alone(
    registry: PromptRegistry, card_type: CardType
) -> None:
    before = _render(registry, UNIQUENESS_ALONE, card_type)
    after = _render(registry, EXAMPLES, card_type)
    paragraphs = _paragraphs(after)
    without = [one for one in paragraphs if not one.startswith(("Example: ", OPENING))]
    in_the_words_before = "\n\n".join(without).replace(STOP_ONCE_ANSWERED, RUN_THROUGH_EVERY_REASON)

    assert len(paragraphs) - len(without) == 4
    assert (STOP_ONCE_ANSWERED in after.user) is (card_type is CardType.ANSWERS)
    assert (after.system, in_the_words_before) == (before.system, before.user)


@pytest.mark.parametrize("version", [EXAMPLES, EXAMPLES_AND_LENGTH])
@pytest.mark.parametrize("card_type", [None, CardType.KRITIK])
def test_a_card_with_no_type_and_a_kritik_card_are_shown_no_example(
    registry: PromptRegistry, version: str, card_type: CardType | None
) -> None:
    """The PM's ruling 2 of 2026-12-26: they read exactly what 1.4.0 says."""
    assert _render(registry, version, card_type) == _render(registry, BASELINE, card_type)


@pytest.mark.parametrize("card_type", list(ITS_OWN))
def test_1_8_0_changes_the_line_on_length_and_keeps_every_example(
    registry: PromptRegistry, card_type: CardType
) -> None:
    before = _render(registry, EXAMPLES, card_type)
    after = _render(registry, EXAMPLES_AND_LENGTH, card_type)

    assert after.user == before.user
    assert before.system is not None
    assert before.system.count(USUAL_LENGTH) == 1
    assert after.system == before.system.replace(USUAL_LENGTH, AS_LONG_AS_ITS_ARGUMENT)


# --------------------------------------------------------------------------------------------
# What an example may hold
# --------------------------------------------------------------------------------------------


def _every_example(registry: PromptRegistry) -> dict[str, str]:
    shown = [one for card_type in ITS_OWN for one in _examples(_render(registry, EXAMPLES, card_type))]
    return {one.splitlines()[0]: one for one in shown}


def _runs(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower().replace("\u2019", "'"))
    return {tuple(words[at : at + WORDS_IN_A_ROW]) for at in range(len(words) - WORDS_IN_A_ROW + 1)}


def _golden_words() -> dict[str, str]:
    """Each golden card's need, tag and cite, dev and held-out. Read by the count below and never shown."""
    words: dict[str, str] = {}
    for expected in sorted(GOLDEN_CARDS.glob("*/expected.json")):
        card = json.loads(expected.read_text(encoding="utf-8"))
        cite = json.dumps(card.get("cite") or {}, ensure_ascii=False)
        words[expected.parent.name] = "\n".join((card["research_need"], card["tag"], cite))
    return words


def _made_from(example: str, golden: dict[str, str]) -> list[str]:
    """The golden cards `example` shares a run of words with: their ids alone, for a held-out card's words
    are not printed."""
    return [card for card, words in golden.items() if _runs(example) & _runs(words)]


def test_no_example_shares_its_words_with_a_golden_card(registry: PromptRegistry) -> None:
    """A card would otherwise be scored on a prompt that shows its own answer, dev and held-out alike."""
    examples, golden = _every_example(registry), _golden_words()

    assert set(examples) == {*ITS_OWN.values(), *SHARED}, "an example nobody has read"
    assert len(golden) >= 30
    assert {title: _made_from(text, golden) for title, text in examples.items()} == {
        title: [] for title in examples
    }


@pytest.mark.parametrize("card", ["policy-003", "pf-014"], ids=["dev", "held-out"])
def test_an_example_made_from_a_golden_card_is_found(card: str) -> None:
    golden = _golden_words()
    need = json.loads((GOLDEN_CARDS / card / "expected.json").read_text(encoding="utf-8"))["research_need"]

    assert card in _made_from(f"Example: a borrowed card\nResearch need: {need}\nThe article:", golden)


def test_each_example_s_card_is_one_run_of_the_paragraphs_it_lists(registry: PromptRegistry) -> None:
    """Its lines count every paragraph once, in order, and its card starts and ends at a line's edge."""
    for title, text in _every_example(registry).items():
        lines = [re.match(r"(\d+)(?: to (\d+))?: ", line) for line in text.splitlines()]
        listed = [(int(one[1]), int(one[2] or one[1])) for one in lines if one]
        card = re.search(r"^The card: paragraphs (\d+) to (\d+)\.$", text, re.MULTILINE)

        assert card is not None, title
        assert [first for first, _ in listed] == [1, *(last + 1 for _, last in listed[:-1])], title
        assert int(card[1]) in {first for first, _ in listed}, title
        assert int(card[2]) in {last for _, last in listed}, title
