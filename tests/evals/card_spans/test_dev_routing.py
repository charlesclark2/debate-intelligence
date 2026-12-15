"""Dev's card cutting follows the PM's rule of 2026-12-12 on the committed held-out figures (v1-e09-t12, ac2).

The rule, on the held-out split's macro means against the report config/promoted.yaml names (Sonnet 4.6):
the hybrid (card.select on Sonnet 5.5, card.markup and model.repair on Sonnet 4.6) goes to dev when its
selection F1 is at least Sonnet 4.6's and its underline recall is no more than 0.10 below; otherwise dev
stays on Sonnet 4.6. The committed reports put it in case H2: selection F1 0.569 against 0.535, underline
recall 0.350 against 0.424, 0.074 below. So dev's routing file gives card.select the route the hybrid
was measured on, and every class route stays where it was. Prod and config/promoted.yaml do not move.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import yaml

from debate_core.application.errors import OutputProblem
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.model_contracts import Effort, ModelPrompt, ModelProvider, RenderedPrompt, TaskClass
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy, routed_prompt_id

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
CONFIG: Final = REPO_ROOT / "config"
REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
PROMOTED_REPORT: Final = REPORTS / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json"
HYBRID_REPORT: Final = (
    REPORTS / "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json"
)
UNDERLINE_ALLOWANCE: Final = 0.10
"""How far below Sonnet 4.6's the hybrid's held-out underline recall may be and still go to dev (the PM's
ruling of 2026-12-12 for a hybrid whose selection F1 holds)."""


def _held_out(report: Path) -> dict[str, Any]:
    return json.loads(report.read_text(encoding="utf-8"))["aggregates"]["held-out"]["overall"]["macro"]


def test_the_committed_held_out_figures_put_the_hybrid_in_case_h2() -> None:
    """The rule's inputs are the committed reports, not numbers typed here; the case is H2, not H1."""
    hybrid, sonnet_4_6 = _held_out(HYBRID_REPORT), _held_out(PROMOTED_REPORT)
    promoted = yaml.safe_load((CONFIG / "promoted.yaml").read_text(encoding="utf-8"))
    assert promoted["task_classes"]["complex_reasoning"]["golden_evaluation"]["report"] == str(
        PROMOTED_REPORT.relative_to(REPO_ROOT)
    )

    assert hybrid["selection_f1"] >= sonnet_4_6["selection_f1"]
    drop = sonnet_4_6["underline_recall"] - hybrid["underline_recall"]
    assert 0.02 < drop <= UNDERLINE_ALLOWANCE
    assert round(drop, 3) == 0.074


def test_dev_routing_sends_card_selection_on_the_route_the_hybrid_was_measured_on() -> None:
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    hybrid = json.loads(HYBRID_REPORT.read_text(encoding="utf-8"))

    assert set(policy.prompt_routes) == {"card.select"}
    select = policy.prompt_routes["card.select"]
    assert (select.provider, select.model_id, select.max_tokens, select.timeout_seconds, select.effort) == (
        ModelProvider.ANTHROPIC_API,
        "claude-sonnet-5-5",
        16384,
        600,
        Effort.MEDIUM,
    )
    assert (select.inference_profile, select.region, select.temperature) == (None, None, None)
    measured = hybrid["prompt_routes"]["card.select"]
    assert {name: measured[name] for name in ("model_id", "provider", "max_tokens", "effort")} == {
        "model_id": select.model_id,
        "provider": select.provider.value,
        "max_tokens": select.max_tokens,
        "effort": select.effort.value,
    }


def test_card_select_s_repair_goes_on_card_select_s_route_and_markup_s_on_the_class_route() -> None:
    """A repair goes on the route of the call it repairs (v1-e09-t16): card.select's repair is answered by
    Sonnet 5.5, as card.select is; card.markup's by Sonnet 4.6, as the hybrid's five repairs were."""
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    rendered = RenderedPrompt(user="the request")
    problem = [OutputProblem(loc=(), type="missing", msg="invented")]

    def repair_route(failed: str) -> str:
        repair = repair_prompt(
            ModelPrompt(prompt_id=failed, prompt_version="1.1.0"), rendered, CardSelection, problem
        )
        routed = routed_prompt_id(repair, policy.prompt_routes.keys())
        return policy.for_prompt(routed).resolve(TaskClass.COMPLEX_REASONING).model_id

    assert repair_route("card.select") == "claude-sonnet-5-5"
    assert repair_route("card.markup") == "anthropic.claude-sonnet-4-6"


def test_markup_and_repair_stay_on_the_class_route_the_hybrid_was_measured_on() -> None:
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    hybrid = json.loads(HYBRID_REPORT.read_text(encoding="utf-8"))

    for prompt_id in ("card.markup", "model.repair"):
        route = policy.for_prompt(prompt_id).resolve(TaskClass.COMPLEX_REASONING)
        assert (route.provider, route.model_id, route.inference_profile, route.max_tokens, route.effort) == (
            ModelProvider.BEDROCK,
            "anthropic.claude-sonnet-4-6",
            "us.anthropic.claude-sonnet-4-6",
            16384,
            None,
        ), prompt_id
    assert hybrid["route"]["model_id"] == "anthropic.claude-sonnet-4-6"
    assert hybrid["route"]["provider"] == "bedrock"


def test_every_prompt_route_names_a_registered_prompt() -> None:
    """A misspelt key would route nothing, silently: each must be a prompt this checkout registers."""
    registered = {prompt.spec.prompt_id for prompt in PromptRegistry.load(REPO_ROOT / "prompts").prompts}
    for name in ("model_routing.dev.yaml", "model_routing.prod.yaml", "model_routing.example.yaml"):
        assert set(RoutingPolicy.load(CONFIG / name).prompt_routes) <= registered, name


def test_prod_routing_has_no_prompt_route() -> None:
    """The promotion manifest does not read prompt routes yet (follow-up work): prod has none."""
    assert RoutingPolicy.load(CONFIG / "model_routing.prod.yaml").prompt_routes == {}
