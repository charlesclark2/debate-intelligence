"""The promotion manifest, `config/promoted.yaml` (v1-e09-t04-prompt-promotion-gate, the PM's ruling 1).

Two halves. The manifest's own shape, on invented text. Then the committed manifest against the
repository: every call site's version constant equals its pin, every pin is a released and locked
version on the class its lock entry declares, and every class is routed by prod to the model and
`max_tokens` the manifest records. A promotion is one pull request that changes a pin and its constant
together; these tests refuse either alone. A newer version released into the lock and not promoted
(v1-e09-t09's) leaves them passing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from debate_core.application.card_selection import (
    CARD_MARK_AGAIN_VERSION,
    CARD_MARKUP_VERSION,
    CARD_SELECT_TYPED_VERSION,
    CARD_SELECT_VERSION,
)
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID, PROMOTED_CITE_CHOOSE_VERSION
from debate_core.application.claim_reading import CLAIM_PROMPT_ID, CLAIM_PROMPT_VERSION
from debate_core.application.landscape_block_stage import CLASSIFY_BLOCK_PROMPT_ID, CLASSIFY_BLOCK_VERSION
from debate_core.application.landscape_model_stage import (
    CLASSIFY_POSITION_PROMPT_ID,
    CLASSIFY_POSITION_VERSION,
)
from debate_core.application.query_expansion import EXPAND_PROMPT_ID, EXPAND_PROMPT_VERSION
from debate_core.application.structured_output import REPAIR_PROMPT_ID, REPAIR_PROMPT_VERSION
from debate_core.domain.model_contracts import TaskClass
from debate_core.evidence.selection_contract import (
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
)
from debate_core.integrations.models.errors import PromptRegistryError
from debate_core.integrations.models.promotion_manifest import PROMOTION_MANIFEST_PATH, PromotionManifest
from debate_core.integrations.models.prompt_lock import LockedVersion, PromptLock
from debate_core.integrations.models.routing_policy import RoutingPolicy

REPO_ROOT = Path(__file__).resolve().parents[5]
MANIFEST = REPO_ROOT / PROMOTION_MANIFEST_PATH
LOCK = REPO_ROOT / "prompts" / "prompts.lock.json"
PROD_ROUTING = REPO_ROOT / "config" / "model_routing.prod.yaml"

SELECT_DIGEST = "a" * 64
MARKUP_DIGEST = "b" * 64

INVENTED = """\
format: 1
task_classes:
  complex_reasoning:
    model_id: invented.model-large
    max_tokens: 4096
    prompts:
      card.select: 1.0.0
      card.markup: 1.0.0
    golden_evaluation:
      harness: card_spans
      prompts: [card.select, card.markup]
      report: tests/evals/baselines/card_spans/invented.json
  high_volume:
    model_id: invented.model-small
    max_tokens: 512
    prompts:
      search.expand: 2.1.0
  embeddings:
    model_id: invented.embedder
    prompts: {}
"""


def parse(text: str = INVENTED) -> PromotionManifest:
    return PromotionManifest.parse(text, source="invented/promoted.yaml")


# The manifest's shape ----------------------------------------------------------------------------


def test_a_manifest_gives_each_class_its_model_and_pins_and_each_prompt_its_promoted_version() -> None:
    manifest = parse()

    assert set(manifest.classes) == {TaskClass.COMPLEX_REASONING, TaskClass.HIGH_VOLUME, TaskClass.EMBEDDINGS}
    card = manifest.classes[TaskClass.COMPLEX_REASONING]
    assert (card.model_id, card.max_tokens) == ("invented.model-large", 4096)
    assert card.golden_evaluation is not None
    assert card.golden_evaluation.prompts == ("card.select", "card.markup")
    assert card.golden_evaluation.report == "tests/evals/baselines/card_spans/invented.json"
    assert manifest.classes[TaskClass.EMBEDDINGS].max_tokens is None
    assert manifest.pins == {"card.select": "1.0.0", "card.markup": "1.0.0", "search.expand": "2.1.0"}
    assert manifest.version_of("search.expand") == "2.1.0"
    assert manifest.version_of("landscape.classify_block") is None


@pytest.mark.parametrize(
    ("change", "named"),
    [
        (("format: 1", "format: 2"), "format"),
        (("    max_tokens: 512\n", "    max_tokens: 512\n    temperature: 0.2\n"), "temperature"),
        (("  embeddings:", "  summarising:"), "summarising"),
        (("search.expand: 2.1.0", "search.expand: 2.1"), "search.expand"),
        (("search.expand: 2.1.0", "search.expand: latest"), "search.expand"),
        (("search.expand: 2.1.0", "Search Expand: 2.1.0"), "Search Expand"),
        (("harness: card_spans", "harness: parser"), "harness"),
        (("    model_id: invented.embedder\n", ""), "model_id"),
    ],
    ids=[
        "another-format",
        "an-unknown-key",
        "an-unknown-task-class",
        "a-yaml-number-for-a-version",
        "latest-for-a-version",
        "an-invalid-prompt-id",
        "another-harness",
        "no-model",
    ],
)
def test_a_manifest_that_is_not_one_is_refused_naming_the_file_and_what_is_wrong(
    change: tuple[str, str], named: str
) -> None:
    old, new = change
    assert old in INVENTED

    with pytest.raises(PromptRegistryError) as caught:
        parse(INVENTED.replace(old, new, 1))

    assert "invented/promoted.yaml" in str(caught.value)
    assert named in str(caught.value)


def test_a_prompt_pinned_twice_in_one_class_is_refused_rather_than_the_last_pin_winning() -> None:
    text = INVENTED.replace(
        "      search.expand: 2.1.0\n", "      search.expand: 2.1.0\n      search.expand: 2.2.0\n"
    )

    with pytest.raises(PromptRegistryError, match=r"search\.expand"):
        parse(text)


def test_a_prompt_pinned_under_two_classes_is_refused_naming_both() -> None:
    text = INVENTED.replace(
        "      search.expand: 2.1.0\n", "      search.expand: 2.1.0\n      card.select: 1.0.0\n"
    )

    with pytest.raises(PromptRegistryError) as caught:
        parse(text)

    assert "card.select" in str(caught.value)
    assert "complex_reasoning" in str(caught.value)
    assert "high_volume" in str(caught.value)


def test_a_golden_evaluation_of_a_prompt_its_class_does_not_pin_is_refused() -> None:
    text = INVENTED.replace("      card.markup: 1.0.0\n", "", 1)

    with pytest.raises(PromptRegistryError, match=r"card\.markup"):
        parse(text)


@pytest.mark.parametrize("text", ["", "- format: 1\n", "format: [1\n"], ids=["empty", "a-list", "not-yaml"])
def test_text_that_is_not_a_yaml_mapping_is_refused(text: str) -> None:
    with pytest.raises(PromptRegistryError, match="invented/promoted.yaml"):
        parse(text)


def test_reading_a_missing_manifest_is_refused_naming_the_path(tmp_path: Path) -> None:
    with pytest.raises(PromptRegistryError, match="promoted.yaml"):
        PromotionManifest.read(tmp_path / "promoted.yaml")


# Consistency with the lock and the routing file, on invented files ------------------------------


def invented_lock(**extra: LockedVersion) -> PromptLock:
    versions: dict[tuple[str, str], LockedVersion] = {
        ("card.select", "1.0.0"): LockedVersion(SELECT_DIGEST, "x.Select", TaskClass.COMPLEX_REASONING),
        ("card.markup", "1.0.0"): LockedVersion(MARKUP_DIGEST, "x.Markup", TaskClass.COMPLEX_REASONING),
        ("search.expand", "2.1.0"): LockedVersion("c" * 64, "x.Expand", TaskClass.HIGH_VOLUME),
    }
    for key, locked in extra.items():
        prompt_id, version = key.split("@")
        versions[(prompt_id, version)] = locked
    return PromptLock(versions)


def invented_routing(**changes: dict[str, Any]) -> RoutingPolicy:
    routes: dict[str, dict[str, Any]] = {
        "complex_reasoning": {
            "provider": "bedrock",
            "model_id": "invented.model-large",
            "max_tokens": 4096,
            "region": "us-east-1",
            "timeout_seconds": 30,
        },
        "high_volume": {
            "provider": "bedrock",
            "model_id": "invented.model-small",
            "max_tokens": 512,
            "region": "us-east-1",
            "timeout_seconds": 30,
        },
        "embeddings": {
            "provider": "bedrock",
            "model_id": "invented.embedder",
            "region": "us-east-1",
            "timeout_seconds": 30,
        },
    }
    for task_class, fields in changes.items():
        if fields:
            routes[task_class] = {
                **routes.get(
                    task_class, {"provider": "bedrock", "region": "us-east-1", "timeout_seconds": 30}
                ),
                **fields,
            }
        else:
            del routes[task_class]
    return RoutingPolicy.model_validate({"version": 1, "routes": routes})


def test_a_manifest_that_agrees_with_the_lock_and_the_routing_file_has_no_problems() -> None:
    assert parse().consistency_problems(lock=invented_lock(), routing=invented_routing()) == ()


def test_a_newer_released_version_left_unpromoted_is_no_problem() -> None:
    """v1-e09-t09 releases card.select and card.markup 1.1.0 into the lock; nothing pins them yet."""
    lock = invented_lock(
        **{
            "card.select@1.1.0": LockedVersion("d" * 64, "x.Select", TaskClass.COMPLEX_REASONING),
            "card.markup@1.1.0": LockedVersion("e" * 64, "x.Markup", TaskClass.COMPLEX_REASONING),
        }
    )

    manifest = parse()

    assert manifest.consistency_problems(lock=lock, routing=invented_routing()) == ()
    assert manifest.version_of("card.select") == "1.0.0"


@pytest.mark.parametrize(
    ("manifest_text", "lock", "routing", "named"),
    [
        (
            INVENTED.replace("search.expand: 2.1.0", "search.expand: 2.2.0"),
            invented_lock(),
            invented_routing(),
            "search.expand",
        ),
        (
            INVENTED.replace(
                "      card.markup: 1.0.0\n", "      card.markup: 1.0.0\n      model.repair: 1.0.0\n"
            ),
            invented_lock(),
            invented_routing(),
            "model.repair",
        ),
        (
            INVENTED,
            invented_lock(
                **{"search.expand@2.1.0": LockedVersion("c" * 64, "x.Expand", TaskClass.COMPLEX_REASONING)}
            ),
            invented_routing(),
            "search.expand",
        ),
        (
            INVENTED,
            invented_lock(
                **{"search.rewrite@1.0.0": LockedVersion("f" * 64, "x.Rewrite", TaskClass.HIGH_VOLUME)}
            ),
            invented_routing(),
            "search.rewrite",
        ),
        (
            INVENTED,
            invented_lock(),
            invented_routing(complex_reasoning={"model_id": "invented.other"}),
            "invented.other",
        ),
        (INVENTED, invented_lock(), invented_routing(high_volume={"max_tokens": 1024}), "1024"),
        (INVENTED, invented_lock(), invented_routing(rerank={"model_id": "invented.reranker"}), "rerank"),
        (INVENTED, invented_lock(), invented_routing(embeddings={}), "embeddings"),
    ],
    ids=[
        "a-pin-the-lock-does-not-hold",
        "a-pin-of-an-unreleased-prompt",
        "a-pin-under-another-class-than-its-lock-entry",
        "a-locked-prompt-nothing-pins",
        "another-model-in-prod",
        "another-max-tokens-in-prod",
        "a-class-prod-routes-the-manifest-lacks",
        "a-class-the-manifest-has-prod-does-not-route",
    ],
)
def test_each_disagreement_with_the_lock_or_the_routing_file_is_a_problem_naming_it(
    manifest_text: str, lock: PromptLock, routing: RoutingPolicy, named: str
) -> None:
    problems = parse(manifest_text).consistency_problems(lock=lock, routing=routing)

    assert len(problems) == 1, problems
    assert named in problems[0]


# Prompts released for evaluation only (v1-e09-t46) ------------------------------------------------

EVALUATION_ONLY = "evaluation_only: [card.look]\n"
LOOK = {"card.look@1.0.0": LockedVersion("9" * 64, "x.Look", TaskClass.COMPLEX_REASONING)}


def test_a_prompt_released_for_evaluation_only_needs_no_pin_and_is_not_promoted() -> None:
    manifest = parse(INVENTED + EVALUATION_ONLY)

    assert manifest.consistency_problems(lock=invented_lock(**LOOK), routing=invented_routing()) == ()
    assert manifest.version_of("card.look") is None


def test_the_list_excuses_only_the_prompt_it_names() -> None:
    lock = invented_lock(
        **LOOK, **{"search.rewrite@1.0.0": LockedVersion("f" * 64, "x.Rewrite", TaskClass.HIGH_VOLUME)}
    )

    [problem] = parse(INVENTED + EVALUATION_ONLY).consistency_problems(lock=lock, routing=invented_routing())

    assert "search.rewrite" in problem


def test_a_listed_prompt_the_lock_does_not_hold_is_a_problem() -> None:
    """A misspelt name, or one whose prompt was never released, would otherwise excuse nothing and say so
    nowhere."""
    [problem] = parse(INVENTED + EVALUATION_ONLY).consistency_problems(
        lock=invented_lock(), routing=invented_routing()
    )

    assert "card.look is listed under evaluation_only" in problem


def test_a_prompt_both_pinned_and_listed_for_evaluation_only_is_refused() -> None:
    """Production sends a pinned prompt, so the list would be untrue."""
    with pytest.raises(PromptRegistryError, match=r"search\.expand is pinned under high_volume and listed"):
        parse(INVENTED + "evaluation_only: [search.expand]\n")


def test_the_committed_list_is_the_steps_an_evaluation_records_and_the_position_summaries(
    committed: PromotionManifest,
) -> None:
    """Each name here is a prompt no production call may send, so adding one is a ruling."""
    assert committed.evaluation_only == {
        "card.extend",
        "card.trim",
        "card.select_again",
        "landscape.position_summary",
    }


# A typed card.select version beside the untyped one (v1-e09-t34) ----------------------------------

TYPED_PIN = "    typed_prompts:\n      card.select: 1.4.0\n"
TYPED_REPORT = "      typed_report: tests/evals/baselines/card_spans/typed.json\n"
TYPED = INVENTED.replace("    golden_evaluation:\n", TYPED_PIN + "    golden_evaluation:\n").replace(
    "invented.json\n", "invented.json\n" + TYPED_REPORT
)
TYPED_LOCK = invented_lock(
    **{
        "card.select@1.3.0": LockedVersion("d" * 64, "x.Select", TaskClass.COMPLEX_REASONING),
        "card.select@1.4.0": LockedVersion("e" * 64, "x.Select", TaskClass.COMPLEX_REASONING),
    }
)


def test_a_typed_pin_is_read_beside_the_untyped_one_and_agrees_with_the_lock() -> None:
    manifest = parse(TYPED)

    assert manifest.typed_version_of("card.select") == "1.4.0"
    assert manifest.version_of("card.select") == "1.0.0"
    assert manifest.consistency_problems(lock=TYPED_LOCK, routing=invented_routing()) == ()
    assert parse().typed_version_of("card.select") is None


@pytest.mark.parametrize(
    ("old", "new", "named"),
    [
        (TYPED_REPORT, "", "typed_report"),
        (TYPED_PIN, "", "typed_report"),
        ("      card.select: 1.4.0\n", "      card.markup: 1.4.0\n", "card.markup"),
        ("card.select: 1.4.0", "card.select: 1.3.0", "reads no card type"),
        ("card.select: 1.4.0", "card.select: 1.5.0", "not a released version"),
    ],
    ids=[
        "no-typed-report",
        "a-typed-report-and-no-pin",
        "a-prompt-that-reads-no-type",
        "a-version-that-reads-no-type",
        "an-unreleased-version",
    ],
)
def test_a_typed_pin_without_what_it_needs_is_refused_naming_it(old: str, new: str, named: str) -> None:
    assert old in TYPED
    try:
        problems = parse(TYPED.replace(old, new)).consistency_problems(
            lock=TYPED_LOCK, routing=invented_routing()
        )
    except PromptRegistryError as refused:
        problems = (str(refused),)

    assert len(problems) == 1, problems
    assert named in problems[0]


def test_a_build_released_before_typed_pins_refuses_a_manifest_that_holds_one() -> None:
    """The PM's ruling 1: format stays 1 because no released build misreads the new keys in silence. This is
    a class as v1.1.0-dev.597 reads it; v1.0.0 has no manifest."""

    class ReleasedClass(BaseModel):
        model_config = ConfigDict(extra="forbid", frozen=True)

        model_id: str
        max_tokens: int | None = None
        prompts: dict[str, str] = {}
        prompt_routes: dict[str, Any] = {}
        golden_evaluation: Any = None

    ReleasedClass.model_validate(yaml.safe_load(INVENTED)["task_classes"]["complex_reasoning"])
    with pytest.raises(ValidationError, match="typed_prompts"):
        ReleasedClass.model_validate(yaml.safe_load(TYPED)["task_classes"]["complex_reasoning"])


# Prompt routes: a prompt prod gives a route of its own (v1-e09-t30) ------------------------------

SELECT_ROUTE: dict[str, Any] = {
    "provider": "anthropic_api",
    "model_id": "claude-model-select",
    "max_tokens": 4096,
    "timeout_seconds": 600,
    "effort": "high",
}
RECORDED = INVENTED.replace(
    "    golden_evaluation:\n",
    "    prompt_routes:\n"
    "      card.select:\n"
    "        provider: anthropic_api\n"
    "        model_id: claude-model-select\n"
    "        max_tokens: 4096\n"
    "        effort: high\n"
    "    golden_evaluation:\n",
    1,
)
"""INVENTED, with card.select's own route recorded under the class that pins it."""


def routing_with(prompt_routes: dict[str, dict[str, Any]]) -> RoutingPolicy:
    document = invented_routing().model_dump(mode="json")
    return RoutingPolicy.model_validate(document | {"prompt_routes": prompt_routes})


def test_a_manifest_gives_each_recorded_prompt_route_and_none_when_it_records_none() -> None:
    route = parse(RECORDED).prompt_routes["card.select"]

    assert (route.provider, route.model_id, route.max_tokens, route.effort) == (
        "anthropic_api",
        "claude-model-select",
        4096,
        "high",
    )
    assert dict(parse().prompt_routes) == {}


def test_a_manifest_that_records_prod_s_prompt_routes_has_no_problems() -> None:
    routing = routing_with({"card.select": SELECT_ROUTE})

    assert parse(RECORDED).consistency_problems(lock=invented_lock(), routing=routing) == ()


@pytest.mark.parametrize(
    ("manifest_text", "prompt_routes", "named"),
    [
        (INVENTED, {"card.select": SELECT_ROUTE}, ("card.select", "does not record")),
        (INVENTED, {"search.expand": SELECT_ROUTE}, ("search.expand", "does not record")),
        (INVENTED, {"cite.choose": SELECT_ROUTE}, ("cite.choose", "does not record")),
        (RECORDED, {}, ("card.select", "does not give it")),
        (
            RECORDED,
            {"card.select": SELECT_ROUTE | {"provider": "claude_platform_aws", "region": "us-east-1"}},
            ("card.select", "provider", "claude_platform_aws"),
        ),
        (
            RECORDED,
            {"card.select": SELECT_ROUTE | {"model_id": "claude-other"}},
            ("model_id", "claude-other"),
        ),
        (RECORDED, {"card.select": SELECT_ROUTE | {"max_tokens": 8192}}, ("max_tokens", "8192")),
        (RECORDED, {"card.select": SELECT_ROUTE | {"effort": "medium"}}, ("effort", "medium")),
        (RECORDED, {"card.select": SELECT_ROUTE | {"effort": None}}, ("effort", "None")),
    ],
    ids=[
        "prod-routes-a-card-prompt-the-manifest-does-not-record",
        "prod-routes-another-prompt-the-manifest-does-not-record",
        "prod-routes-a-prompt-nothing-pins",
        "the-manifest-records-a-route-prod-does-not-have",
        "another-provider",
        "another-model",
        "another-max-tokens",
        "another-effort",
        "no-effort-in-prod",
    ],
)
def test_each_disagreement_with_prod_s_prompt_routes_is_a_problem_naming_it(
    manifest_text: str, prompt_routes: dict[str, dict[str, Any]], named: tuple[str, ...]
) -> None:
    problems = parse(manifest_text).consistency_problems(
        lock=invented_lock(), routing=routing_with(prompt_routes)
    )

    assert len(problems) == 1, problems
    assert all(name in problems[0] for name in named), problems


def test_a_prompt_route_of_a_prompt_its_class_does_not_pin_is_refused() -> None:
    text = RECORDED.replace(
        "      card.select:\n        provider", "      search.expand:\n        provider", 1
    )

    with pytest.raises(PromptRegistryError, match=r"complex_reasoning.*search\.expand"):
        parse(text)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("        provider: anthropic_api\n", ""),
        ("        model_id: claude-model-select\n", ""),
        ("provider: anthropic_api", "provider: elsewhere"),
        ("effort: high", "effort: enormous"),
        ("        effort: high\n", "        effort: high\n        temperature: 0.2\n"),
    ],
    ids=["no-provider", "no-model", "an-unknown-provider", "an-unknown-effort", "an-unknown-key"],
)
def test_a_recorded_prompt_route_that_is_not_one_is_refused_naming_the_prompt(old: str, new: str) -> None:
    assert old in RECORDED

    with pytest.raises(PromptRegistryError, match=r"prompt_routes\.card\.select"):
        parse(RECORDED.replace(old, new, 1))


# The committed manifest -------------------------------------------------------------------------


@pytest.fixture(scope="module")
def committed() -> PromotionManifest:
    return PromotionManifest.read(MANIFEST)


def test_the_committed_manifest_agrees_with_the_committed_lock_and_prod_routing_file(
    committed: PromotionManifest,
) -> None:
    assert (
        committed.consistency_problems(lock=PromptLock.read(LOCK), routing=RoutingPolicy.load(PROD_ROUTING))
        == ()
    )


@pytest.mark.parametrize(
    ("prompt_id", "call_site_version"),
    [
        (CARD_SELECT_PROMPT_ID, CARD_SELECT_VERSION),
        (CARD_MARKUP_PROMPT_ID, CARD_MARKUP_VERSION),
        (CARD_MARK_AGAIN_PROMPT_ID, CARD_MARK_AGAIN_VERSION),
        (REPAIR_PROMPT_ID, REPAIR_PROMPT_VERSION),
        (CLASSIFY_POSITION_PROMPT_ID, CLASSIFY_POSITION_VERSION),
        (CLASSIFY_BLOCK_PROMPT_ID, CLASSIFY_BLOCK_VERSION),
        (EXPAND_PROMPT_ID, EXPAND_PROMPT_VERSION),
        (CLAIM_PROMPT_ID, CLAIM_PROMPT_VERSION),
    ],
)
def test_every_call_site_sends_the_version_the_manifest_promotes(
    committed: PromotionManifest, prompt_id: str, call_site_version: str
) -> None:
    """A pin changed without its constant, or a constant without its pin, fails here."""
    assert committed.version_of(prompt_id) == call_site_version, (
        f"{prompt_id}: the call site sends {call_site_version}, config/promoted.yaml promotes "
        f"{committed.version_of(prompt_id)}; a promotion changes both in one pull request"
    )


def test_the_typed_card_select_constant_is_the_manifest_s_typed_pin(committed: PromotionManifest) -> None:
    """None on both sides until a typed version is promoted (v1-e09-t34)."""
    assert committed.typed_version_of(CARD_SELECT_PROMPT_ID) == CARD_SELECT_TYPED_VERSION


def test_the_promoted_cite_choose_constant_is_the_manifest_s_pin(committed: PromotionManifest) -> None:
    """None on both sides until a version is promoted (v1-e42-t10)."""
    assert committed.version_of(CITE_CHOOSE_PROMPT_ID) == PROMOTED_CITE_CHOOSE_VERSION


def test_every_prompt_the_manifest_pins_has_a_call_site_constant_tied_to_it(
    committed: PromotionManifest,
) -> None:
    tied = {
        CARD_SELECT_PROMPT_ID,
        CARD_MARKUP_PROMPT_ID,
        CARD_MARK_AGAIN_PROMPT_ID,
        REPAIR_PROMPT_ID,
        CLASSIFY_POSITION_PROMPT_ID,
        CLASSIFY_BLOCK_PROMPT_ID,
        EXPAND_PROMPT_ID,
        CLAIM_PROMPT_ID,
    }

    assert set(committed.pins) == tied


CARD_PROMOTION_REPORT = (
    "tests/evals/baselines/card_spans/"
    "card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__golden-3"
    "__explanations-shortened__sample-1.json"
)
"""The replay of split all that measures card.markup 2.0.0 on card.select 1.1.0's cuts, and card.mark_again
1.0.0 on the three it underlined whole, on Sonnet 4.6 and version 3 of the golden set (v1-e09-t68)."""


def test_the_card_class_promotes_its_three_card_prompts_and_the_report_that_measures_them(
    committed: PromotionManifest,
) -> None:
    """v1-e09-t68 adds card.mark_again alone: card.select stays at 1.1.0 (v1-e09-t11), card.markup at 2.0.0
    (v1-e09-t55) and model.repair at 1.0.0, and the model and max_tokens do not move."""
    card = committed.classes[TaskClass.COMPLEX_REASONING]

    assert dict(card.prompts) == {
        "card.select": "1.1.0",
        "card.markup": "2.0.0",
        "card.mark_again": "1.0.0",
        "model.repair": "1.0.0",
    }
    assert (card.model_id, card.max_tokens) == ("anthropic.claude-sonnet-4-6", 16384)
    assert card.golden_evaluation is not None
    assert card.golden_evaluation.prompts == ("card.select", "card.markup", "card.mark_again")
    assert card.golden_evaluation.report == CARD_PROMOTION_REPORT


def test_the_card_class_golden_report_measures_the_promoted_state(committed: PromotionManifest) -> None:
    card = committed.classes[TaskClass.COMPLEX_REASONING]
    assert card.golden_evaluation is not None
    report = json.loads((REPO_ROOT / card.golden_evaluation.report).read_text(encoding="utf-8"))
    lock = PromptLock.read(LOCK)
    route = RoutingPolicy.load(PROD_ROUTING).route_for(TaskClass.COMPLEX_REASONING)

    recorded = {p["prompt_id"]: p["version"] for p in report["prompts"]}
    assert {prompt_id: recorded.get(prompt_id) for prompt_id in card.golden_evaluation.prompts} == {
        prompt_id: card.prompts[prompt_id] for prompt_id in card.golden_evaluation.prompts
    }
    assert set(recorded) <= set(card.prompts), "nothing beside the class's own prompts"
    assert recorded.get(REPAIR_PROMPT_ID, card.prompts[REPAIR_PROMPT_ID]) == card.prompts[REPAIR_PROMPT_ID]
    for prompt in report["prompts"]:
        assert prompt["body_sha256"] == lock.versions[(prompt["prompt_id"], prompt["version"])].body_sha256
    assert (report["route"]["model_id"], report["route"]["max_tokens"], report["route"]["temperature"]) == (
        route.model_id,
        route.max_tokens,
        route.temperature,
    )
    assert report["run"]["mode"] == "replay"
    assert report["run"]["split"] == "all"
