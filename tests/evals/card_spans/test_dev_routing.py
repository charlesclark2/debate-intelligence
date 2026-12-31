"""Dev's card cutting follows the PM's rulings on the committed held-out figures (v1-e09-t12, v1-e09-t16).

v1-e09-t12's rule, on the held-out split's macro means against the version 1 report v1-e09-t11 promoted
(Sonnet 4.6): the hybrid (card.select on Sonnet 5.5, card.markup and model.repair on Sonnet 4.6) goes to dev
when its selection F1 is at least Sonnet 4.6's and its underline recall is no more than 0.10 below. The
committed reports put it in case H2: selection F1 0.569 against 0.535, underline recall 0.350 against
0.424, 0.074 below. So dev's routing file gives card.select a route of its own on Sonnet 5.5, and every
class route stays where it was.

v1-e09-t16's rule, on held-out selection F1 against that hybrid, paired by article (t15's bootstrap, seed
20261215): a candidate moves dev's select prompt when it improves with the interval above zero. card.select
1.2.0 at effort high does (+0.089, +0.010 to +0.172, 10 cards), and the PM ruled the move on 2026-12-15,
provisionally: dev cuts with 1.2.0 (config/profiles/dev.toml) at effort high, the route that candidate was
measured on. Prod, prod routing and config/promoted.yaml do not move.

v1-e09-t13's rule (the PM's ruling Q6 of 2026-12-15), on held-out macro means: dev's markup moves to
card.markup 1.3.0 on Sonnet 5.5 only when its underline recall is at least Sonnet 4.6's, its selection F1 no
more than 0.01 below the hybrid's, its refused cards no more than Sonnet 4.6's and its unsupported text rate
0. The committed candidate's underline recall is 0.329 against 0.424, so it does not (case M2): dev's markup
stayed on 1.1.0 on Sonnet 4.6, with no card.markup route.

v1-e09-t18's six conditions (markup_format_rule.py) held on 2026-12-23 for card.markup 2.0.0 on Sonnet 4.6
against 1.1.0, over three samples of typed cuts, and the PM ruled that day that dev marks up every cut with
2.0.0 (config/profiles/dev.toml). The route did not change.

v1-e09-t45's reading of v1-e09-t26's seven conditions (markup_choice_rule.py) held on 2026-12-25 for
card.markup 2.2.0 on Sonnet 5.6 at effort medium, its underlining grown to whole sentences in code, against
2.0.0 on Sonnet 4.6. The PM ruled that day that dev marks up every cut so, on a route of its own. Prod does
not move.
"""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path
from typing import Any, Final

from debate_core.application.errors import OutputProblem
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.model_contracts import Effort, ModelPrompt, ModelProvider, RenderedPrompt, TaskClass
from debate_core.evidence.selection_contract import CardSelection
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy, routed_prompt_id

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402

CONFIG: Final = REPO_ROOT / "config"
REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
SONNET_4_6_REPORT: Final = REPORTS / "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json"
HYBRID_REPORT: Final = (
    REPORTS / "card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6.json"
)
DEV_SELECT_REPORT: Final = (
    REPORTS / "card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6.json"
)
"""The candidate the PM moved dev to on 2026-12-15 (v1-e09-t16): card.select 1.2.0 on Sonnet 5.5 at high."""
MARKUP_CANDIDATE_REPORT: Final = REPORTS / "card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5.json"
"""v1-e09-t13's candidate: card.select 1.1.0 and card.markup 1.3.0, both on Sonnet 5.5 at medium."""
SELECTION_ALLOWANCE: Final = 0.01
"""How far below the hybrid's held-out selection F1 the markup candidate's may be (v1-e09-t13, Q6)."""
UNDERLINE_ALLOWANCE: Final = 0.10
"""How far below Sonnet 4.6's the hybrid's held-out underline recall may be and still go to dev (the PM's
ruling of 2026-12-12 for a hybrid whose selection F1 holds)."""


def _held_out(report: Path) -> dict[str, Any]:
    return json.loads(report.read_text(encoding="utf-8"))["aggregates"]["held-out"]["overall"]["macro"]


def test_the_committed_held_out_figures_put_the_hybrid_in_case_h2() -> None:
    """The rule's inputs are the committed reports, not numbers typed here; the case is H2, not H1."""
    hybrid, sonnet_4_6 = _held_out(HYBRID_REPORT), _held_out(SONNET_4_6_REPORT)

    assert hybrid["selection_f1"] >= sonnet_4_6["selection_f1"]
    drop = sonnet_4_6["underline_recall"] - hybrid["underline_recall"]
    assert 0.02 < drop <= UNDERLINE_ALLOWANCE
    assert round(drop, 3) == 0.074


def test_the_committed_held_out_reports_meet_t16_s_rule_for_card_select_1_2_0_at_high() -> None:
    """The move's input is the committed reports, paired by article as t15 pairs them, not typed numbers."""
    result = comparison.compare_reports([HYBRID_REPORT], [DEV_SELECT_REPORT], split="held-out")
    selection = result["paired"]["selection_f1"]

    assert result["cards"] == 10
    assert selection["difference"] > 0
    assert selection["low"] > 0
    assert round(selection["difference"], 3) == 0.089


def test_dev_cuts_with_the_card_select_version_the_moved_candidate_was_measured_with() -> None:
    profile = tomllib.loads((CONFIG / "profiles" / "dev.toml").read_text(encoding="utf-8"))
    measured = json.loads(DEV_SELECT_REPORT.read_text(encoding="utf-8"))
    versions = {prompt["prompt_id"]: prompt["version"] for prompt in measured["prompts"]}

    assert profile["models"]["card_select_version"] == versions["card.select"] == "1.2.0"
    assert versions["card.markup"] == "1.1.0"


def test_dev_routing_sends_card_selection_on_the_route_the_moved_candidate_was_measured_on() -> None:
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    candidate = json.loads(DEV_SELECT_REPORT.read_text(encoding="utf-8"))

    assert {one for one in policy.prompt_routes if one.startswith("card.")} == {"card.select", "card.markup"}
    select = policy.prompt_routes["card.select"]
    assert (select.provider, select.model_id, select.max_tokens, select.timeout_seconds, select.effort) == (
        ModelProvider.ANTHROPIC_API,
        "claude-sonnet-5-5",
        16384,
        600,
        Effort.HIGH,
    )
    assert (select.inference_profile, select.region, select.temperature) == (None, None, None)
    measured = candidate["prompt_routes"]["card.select"]
    assert {name: measured[name] for name in ("model_id", "provider", "max_tokens", "effort")} == {
        "model_id": select.model_id,
        "provider": select.provider.value,
        "max_tokens": select.max_tokens,
        "effort": select.effort.value,
    }


def test_each_card_prompt_s_repair_goes_on_that_prompt_s_own_route() -> None:
    """A repair goes on the route of the call it repairs (v1-e09-t16): card.select's repair is answered by
    Sonnet 5.5, as card.select is, and card.markup's by Sonnet 5.6, as card.markup is (v1-e09-t45)."""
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
    assert repair_route("card.markup") == "claude-sonnet-5-6"


def test_a_repair_with_no_route_of_its_own_and_the_class_stay_where_the_hybrid_was_measured() -> None:
    """model.repair has no route of its own, and complex_reasoning's is still Sonnet 4.6 (v1-e09-t12)."""
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    route = policy.for_prompt("model.repair").resolve(TaskClass.COMPLEX_REASONING)

    assert (route.provider, route.model_id, route.inference_profile, route.max_tokens, route.effort) == (
        ModelProvider.BEDROCK,
        "anthropic.claude-sonnet-4-6",
        "us.anthropic.claude-sonnet-4-6",
        16384,
        None,
    )
    for report in (HYBRID_REPORT, DEV_SELECT_REPORT):
        measured = json.loads(report.read_text(encoding="utf-8"))
        assert measured["route"]["model_id"] == "anthropic.claude-sonnet-4-6", report.name
        assert measured["route"]["provider"] == "bedrock", report.name


def test_every_prompt_route_names_a_registered_prompt() -> None:
    """A misspelt key would route nothing, silently: each must be a prompt this checkout registers."""
    registered = {prompt.spec.prompt_id for prompt in PromptRegistry.load(REPO_ROOT / "prompts").prompts}
    for name in ("model_routing.dev.yaml", "model_routing.prod.yaml", "model_routing.example.yaml"):
        assert set(RoutingPolicy.load(CONFIG / name).prompt_routes) <= registered, name


def test_prod_routing_has_no_prompt_route() -> None:
    """The promotion manifest does not read prompt routes yet (follow-up work): prod has none."""
    assert RoutingPolicy.load(CONFIG / "model_routing.prod.yaml").prompt_routes == {}


def _held_out_overall(report: Path) -> dict[str, Any]:
    return json.loads(report.read_text(encoding="utf-8"))["aggregates"]["held-out"]["overall"]


def test_the_committed_held_out_figures_put_card_markup_1_3_0_in_case_m2() -> None:
    """Q6's inputs are the committed reports: every clause but underline recall holds, and that one fails."""
    candidate, sonnet_4_6 = _held_out_overall(MARKUP_CANDIDATE_REPORT), _held_out_overall(SONNET_4_6_REPORT)
    hybrid = _held_out(HYBRID_REPORT)
    measured = json.loads(MARKUP_CANDIDATE_REPORT.read_text(encoding="utf-8"))

    assert {prompt["prompt_id"]: prompt["version"] for prompt in measured["prompts"]}[
        "card.markup"
    ] == "1.3.0"
    assert measured["answered_by"] == ["claude-sonnet-5-5"]
    assert candidate["macro"]["selection_f1"] >= hybrid["selection_f1"] - SELECTION_ALLOWANCE
    assert candidate["refused"] <= sonnet_4_6["refused"]
    assert measured["unsupported_text_rate"] == 0
    assert candidate["macro"]["underline_recall"] < sonnet_4_6["macro"]["underline_recall"]
    assert (
        round(candidate["macro"]["underline_recall"], 3),
        round(sonnet_4_6["macro"]["underline_recall"], 3),
    ) == (
        0.329,
        0.424,
    )


HYBRID_MARKUP: Final = "anthropic.claude-sonnet-4-6"
"""card.markup's and model.repair's model in the hybrid, and in dev until v1-e09-t45."""
WHOLE_SENTENCES_SAMPLES: Final = tuple(
    REPORTS / "card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6"
    f"__{split}__golden-2__whole-sentences__sample-{n}.json"
    for split in ("dev", "held-out")
    for n in (4, 5, 6)
)
"""v1-e09-t45's three samples of the 30 golden cards, which the PM's ruling of 2026-12-25 was made on."""


def test_dev_marks_up_with_the_version_route_and_step_the_whole_sentence_samples_were_measured_on() -> None:
    """v1-e09-t45: card.markup 2.2.0 on Sonnet 5.6 at medium, its underlining grown to whole sentences."""
    policy = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml")
    models = tomllib.loads((CONFIG / "profiles" / "dev.toml").read_text(encoding="utf-8"))["models"]
    route = policy.prompt_routes["card.markup"]

    assert (route.model_id, route.effort, route.timeout_seconds) == ("claude-sonnet-5-6", Effort.MEDIUM, 600)
    for sample in WHOLE_SENTENCES_SAMPLES:
        measured = json.loads(sample.read_text(encoding="utf-8"))
        versions = {prompt["prompt_id"]: prompt["version"] for prompt in measured["prompts"]}
        assert models["card_markup_version"] == versions["card.markup"] == "2.2.0", sample.name
        assert models["card_markup_whole_sentences"] is measured["run"]["whole_sentences"] is True, (
            sample.name
        )
        recorded = measured["prompt_routes"]["card.markup"]
        assert {name: recorded[name] for name in ("provider", "model_id", "max_tokens", "effort")} == {
            "provider": route.provider.value,
            "model_id": route.model_id,
            "max_tokens": route.max_tokens,
            "effort": Effort.MEDIUM.value,
        }, sample.name


TYPED_SAMPLES: Final = tuple(
    REPORTS / f"card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+{HYBRID_MARKUP}__sample-{n}.json"
    for n in (1, 2, 3)
)
"""v1-e09-t17's guidance arm: card.select 1.4.0 at high, three samples, which the go was measured on."""


def test_dev_types_its_cuts_with_the_card_select_version_and_route_the_typed_go_was_measured_on() -> None:
    """v1-e09-t17 (the PM's rulings Q17 A and Q18 A of 2026-12-17): the guidance arm went by Q1 B, so a
    dev cut whose type is known selects with its version, on the route its samples were recorded on;
    an untyped cut keeps the version it had."""
    profile = tomllib.loads((CONFIG / "profiles" / "dev.toml").read_text(encoding="utf-8"))
    measured = [json.loads(sample.read_text(encoding="utf-8")) for sample in TYPED_SAMPLES]
    versions = [
        {prompt["prompt_id"]: prompt["version"] for prompt in report["prompts"]} for report in measured
    ]
    route = RoutingPolicy.load(CONFIG / "model_routing.dev.yaml").prompt_routes["card.select"]

    assert profile["models"]["card_select_typed_version"] == "1.4.0"
    assert [version["card.select"] for version in versions] == ["1.4.0"] * 3
    assert [version["card.markup"] for version in versions] == ["1.1.0"] * 3
    assert profile["models"]["card_select_version"] == "1.2.0"
    assert (route.model_id, route.effort) == ("claude-sonnet-5-5", Effort.HIGH)
