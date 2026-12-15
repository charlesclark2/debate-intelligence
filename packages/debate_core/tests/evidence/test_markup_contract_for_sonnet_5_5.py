"""The markup contract for coach-style underlining: 300 spans, each style named right, 1.3.0 (v1-e09-t13).

The PM's rulings of 2026-12-15:

* Q3: `MAX_MARKUP_SPANS` is 300, fixed in the schema. The coach's densest golden card has 133 runs.
* Q4: `MarkupSpan.style`'s description and `SpanStyle`'s docstrings say what the prompts say: the
  highlighted words are read aloud, and the underline is the argument around them. The description is
  sent with every markup call's schema, so prod's Sonnet 4.6 calls carry it from the merge on.
* Q2: `card.markup` 1.3.0 is 1.1.0's text with numeric targets, without 1.1.0's two ceiling sentences or
  its tool line, and with the earlier answer's share and spans as two optional variables.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import ValidationError

from debate_core.domain import SpanStyle
from debate_core.domain.model_contracts import ModelPrompt
from debate_core.evidence.selection_contract import MAX_MARKUP_SPANS, MarkupSpan, MarkupSuggestion
from debate_core.integrations.models.prompt_lock import PromptLock
from debate_core.integrations.models.prompt_registry import PromptRegistry

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]
ENUMS: Final = REPOSITORY_ROOT / "packages" / "debate_core" / "src" / "debate_core" / "domain" / "enums.py"

STYLE_DESCRIPTION: Final = (
    "highlight: the words read aloud in the round; underline: the argument around and between them, "
    "not read aloud. Every highlight lies inside an underline."
)


def _spans(count: int) -> dict[str, Any]:
    return {
        "spans": [
            {"paragraph": 1, "start_offset": 2 * number, "end_offset": 2 * number + 1, "style": "underline"}
            for number in range(count)
        ],
        "rationale": "Many short fragments.",
    }


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def test_a_markup_answer_may_name_300_spans() -> None:
    assert MAX_MARKUP_SPANS == 300
    assert len(MarkupSuggestion.model_validate(_spans(300)).spans) == 300
    assert len(MarkupSuggestion.model_validate(_spans(101)).spans) == 101


def test_a_markup_answer_of_301_spans_is_refused() -> None:
    with pytest.raises(ValidationError) as raised:
        MarkupSuggestion.model_validate(_spans(301))

    assert [(error["loc"], error["type"]) for error in raised.value.errors()] == [(("spans",), "too_long")]


def test_the_schema_a_model_is_sent_allows_300_spans() -> None:
    assert MarkupSuggestion.model_json_schema()["properties"]["spans"]["maxItems"] == 300


def test_the_style_description_says_highlight_is_read_aloud_and_underline_is_not() -> None:
    assert MarkupSpan.model_fields["style"].description == STYLE_DESCRIPTION
    sent = MarkupSuggestion.model_json_schema()["$defs"]["MarkupSpan"]["properties"]["style"]
    assert sent["description"] == STYLE_DESCRIPTION


def _member_docstrings() -> dict[str, str]:
    tree = ast.parse(ENUMS.read_text(encoding="utf-8"))
    (enum,) = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "SpanStyle"]
    docstrings: dict[str, str] = {}
    for assigned, following in zip(enum.body, enum.body[1:], strict=False):
        if (
            isinstance(assigned, ast.Assign)
            and isinstance(following, ast.Expr)
            and isinstance(following.value, ast.Constant)
        ):
            (target,) = assigned.targets
            assert isinstance(target, ast.Name)
            docstrings[target.id] = str(following.value.value)
    return docstrings


def test_the_span_style_docstrings_say_the_same() -> None:
    assert [style.value for style in SpanStyle] == ["underline", "highlight"]
    assert _member_docstrings() == {
        "UNDERLINE": "The argument the read words sit in, around and between them; not read aloud.",
        "HIGHLIGHT": "Read aloud in the round; always inside the underline.",
    }


def test_card_markup_1_3_0_is_registered_released_and_locked(registry: PromptRegistry) -> None:
    prompt = registry.get("card.markup", "1.3.0")

    assert prompt.spec.is_released
    assert prompt.schema is MarkupSuggestion
    assert prompt.variables == {
        "research_need",
        "tag",
        "passages",
        "numbered_passages",
        "earlier_spans",
        "earlier_underline_percent",
    }
    lock = PromptLock.read(REPOSITORY_ROOT / "prompts" / "prompts.lock.json")
    assert ("card.markup", "1.3.0") in set(lock.versions)


def _rendered(registry: PromptRegistry, **earlier: Any) -> tuple[str, str]:
    variables: dict[str, Any] = {
        "research_need": "Dried oak lasts",
        "tag": "Dried oak holds its shape",
        "passages": "[]",
        "numbered_passages": "[P1] Dry oak holds its shape.",
        "earlier_spans": None,
        "earlier_underline_percent": None,
        **earlier,
    }
    rendered = registry.render(
        ModelPrompt(prompt_id="card.markup", prompt_version="1.3.0", variables=variables)
    )
    assert rendered.system is not None
    return rendered.system, rendered.user


def test_1_3_0_gives_numeric_targets_and_drops_1_1_0_s_ceilings(registry: PromptRegistry) -> None:
    system, _ = _rendered(registry)

    assert "Underline about 35 to 50 percent of the card's words." in system
    assert "Highlight about 10 to 20 percent of the card's words" in system
    assert "Give at most 300 spans in all, underline and highlight together." in system
    assert "less than half" not in system
    assert "longer runs" not in system
    assert "tool" not in system
    assert "100" not in system


def test_1_3_0_s_first_call_says_nothing_of_an_earlier_markup(registry: PromptRegistry) -> None:
    _, user = _rendered(registry)

    assert user.endswith("[P1] Dry oak holds its shape.")
    assert "earlier" not in user


def test_1_3_0_s_corrective_call_gives_the_measured_share_and_the_spans(registry: PromptRegistry) -> None:
    spans = '[{"paragraph": 1, "start_offset": 0, "end_offset": 7, "style": "underline"}]'
    _, user = _rendered(registry, earlier_spans=spans, earlier_underline_percent=17)

    assert "An earlier markup of this card underlined 17 percent of the card's words." in user
    assert "A coach underlines about 35 to 50 percent." in user
    assert user.endswith(spans)
