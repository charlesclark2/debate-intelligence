"""Which prompt a `model.repair` call repairs: what its route is read from (v1-e09-t16).

A repair carries the failed call's prompt id and version (`failed_prompt`), so the router can send it to
the route of the prompt it repairs: card.select's repair goes where card.select went. Every other call, and
a repair that does not say what it repairs, names no repaired prompt.
"""

from __future__ import annotations

import pytest

from debate_core.application.errors import OutputProblem
from debate_core.application.structured_output import REPAIR_PROMPT_ID, repair_prompt, repaired_prompt_id
from debate_core.domain.model_contracts import ModelPrompt, RenderedPrompt
from debate_core.testing.contracts.model_router import ContractPassage

SELECT = ModelPrompt(prompt_id="card.select", prompt_version="1.3.0", variables={"research_need": "a need"})
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")


def test_a_repair_of_card_select_names_card_select() -> None:
    repair = repair_prompt(SELECT, RenderedPrompt(user="the request"), ContractPassage, [PROBLEM])

    assert repair.prompt_id == REPAIR_PROMPT_ID
    assert repaired_prompt_id(repair) == "card.select"


def test_a_call_that_is_not_a_repair_names_no_repaired_prompt() -> None:
    assert repaired_prompt_id(SELECT) is None


@pytest.mark.parametrize(
    "variables",
    [
        {},
        {"failed_prompt": None},
        {"failed_prompt": "card.select"},
        {"failed_prompt": "@1.0.0"},
        {"failed_prompt": ["card.select@1.3.0"]},
    ],
    ids=["missing", "null", "no-version", "no-id", "not-text"],
)
def test_a_repair_that_does_not_say_what_it_repairs_names_no_repaired_prompt(
    variables: dict[str, object],
) -> None:
    repair = ModelPrompt(prompt_id=REPAIR_PROMPT_ID, prompt_version="1.0.0", variables=variables)  # type: ignore[arg-type]

    assert repaired_prompt_id(repair) is None
