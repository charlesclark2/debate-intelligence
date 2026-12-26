"""The card.select candidates v1-e09-t16 measures on Sonnet 5.5: each registered, released and locked.

* `1.3.0`, new: 1.1.0 with the coach's real length and start point in concrete terms, a need's debater
  shorthand, "think the problem through before answering", and no "call the tool" line, since the
  json_schema path the Claude router takes has no tool.
* `1.2.0`, as released in v1-e09-t09: its wording re-tested on 5.5, unchanged.

* `1.1.1`, v1-e09-t49's, for prod's Sonnet 4.6: 1.1.0 with 1.4.0's one-passage rule added, and nothing else.

The first two are measured against the 1.1.0 hybrid by v1-e09-t15's paired comparison. The figures 1.3.0
states are the dev split's coach cards (median 397 words, quartiles about 250 and 750; nearly every card
starts at a paragraph's start), never held-out's.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Final

import pytest

from debate_core.application.card_selection import SELECTION_SNAP_FROM_VERSION, SELECTION_TASK_CLASS
from debate_core.evidence.selection_contract import CARD_SELECT_PROMPT_ID, CardSelection
from debate_core.integrations.models.prompt_registry import PromptRegistry

REPO_ROOT: Final = Path(__file__).resolve().parents[4]
PROMPTS: Final = REPO_ROOT / "prompts"
CANDIDATES: Final = ("1.3.0", "1.2.0", "1.1.1")
"""The card.select versions measured as candidates against the promoted 1.1.0, highest first."""


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS)


def _system(registry: PromptRegistry, version: str) -> str:
    rendered = registry.render(
        registry.prompt(
            CARD_SELECT_PROMPT_ID,
            {"research_need": "a need", "numbered_snapshot": "[P1] text"},
            version=version,
        )
    )
    assert rendered.system is not None
    return rendered.system


@pytest.mark.parametrize("version", CANDIDATES)
def test_each_select_candidate_is_released_and_locked_with_its_body(
    registry: PromptRegistry, version: str
) -> None:
    prompt = registry.get(CARD_SELECT_PROMPT_ID, version)
    lock = json.loads((PROMPTS / "prompts.lock.json").read_text(encoding="utf-8"))

    assert prompt.spec.status.value == "released"
    assert prompt.schema is CardSelection
    assert prompt.spec.task_class is SELECTION_TASK_CLASS
    assert lock["prompts"][CARD_SELECT_PROMPT_ID][version]["body_sha256"] == prompt.body_sha256


@pytest.mark.parametrize("version", CANDIDATES)
def test_each_select_candidate_s_selections_are_snapped_to_whole_words(version: str) -> None:
    assert tuple(map(int, version.split("."))) >= tuple(map(int, SELECTION_SNAP_FROM_VERSION.split(".")))


def test_select_1_3_0_states_the_coach_s_length_in_words_and_paragraphs(registry: PromptRegistry) -> None:
    system = _system(registry, "1.3.0")

    assert "250 to 750 words" in system
    assert "about 400 words is typical" in system
    assert "seven or more of the source's numbered paragraphs" in system
    assert "two to five paragraphs" not in system, "1.1.0's length, which cut short"


def test_select_1_3_0_says_where_the_coach_starts_and_to_look_back_before_choosing(
    registry: PromptRegistry,
) -> None:
    system = _system(registry, "1.3.0")

    assert "Start where the author begins building the argument" in system
    assert "almost always start a card at the beginning of a paragraph" in system
    assert "read back through the paragraphs before it" in system


def test_select_1_3_0_reads_a_need_s_debater_shorthand(registry: PromptRegistry) -> None:
    system = _system(registry, "1.3.0")

    assert '"---turns case"' in system
    assert '"2."' in system
    assert "Leave the numbering aside" in system


def test_select_1_3_0_says_to_think_before_answering_and_names_no_tool(registry: PromptRegistry) -> None:
    system = _system(registry, "1.3.0")

    assert "Think the problem through before you answer" in system
    assert "tool" not in system.lower()
    assert "tool" in _system(registry, "1.1.0").lower(), "1.1.0 says to call the tool once"


def test_select_1_3_0_keeps_1_1_0_s_rules_for_offsets_tags_and_quoting(registry: PromptRegistry) -> None:
    """Only the length, the start, the shorthand, the thinking and the tool line change."""
    old = _system(registry, "1.1.0")
    new = _system(registry, "1.3.0")
    kept = [
        line
        for line in old.splitlines()
        if line.startswith(
            (
                "- first_paragraph",
                "- start_offset",
                "- A passage starts",
                "Write the tag",
                "Write the rationale",
            )
        )
        or "Never copy a phrase" in line
        or line.startswith("- Use more than one passage")
    ]

    assert len(kept) == 6
    for line in kept:
        assert line in new.splitlines(), line


def _body(version: str) -> str:
    return (PROMPTS / "card" / f"select@{version}.md").read_text(encoding="utf-8").split("---\n", 2)[2]


def test_select_1_1_1_is_1_1_0_with_1_4_0_s_one_passage_rule_and_nothing_else() -> None:
    """Protects the measurement: any other change would be scored as the rule's. 1.4.0 opens the rule with
    "Whatever the type", and 1.1.1 is sent no type, so those words alone are left out."""
    (rule,) = (line for line in _body("1.4.0").splitlines() if "cut the card as one continuous" in line)
    added = "Cut" + rule.removeprefix("Whatever the type, cut")

    before, after = _body("1.1.1").split(added + "\n\n")
    assert before + after == _body("1.1.0")
    assert before.endswith("Research need: {{ research_need }}\n\n")
