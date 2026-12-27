"""The promotion gate and the golden set's versions (v1-e09-t37, the PM's rulings Q2 A, Q6 A and Q8 A of
2026-12-22).

* No score on one version is compared with a score on another, by the gate or by `compare`.
* The gate fails closed: a missing versions file, an unknown version or a digest no version has is a refusal.
* A baseline-only promotion moves main's baseline to the head's version and carries no card change.
* Floors from another version are shown and never applied; a card change waits for floors of the current one,
  and new floors need a PM ruling, by name and date, in the file.

The invented repository is `test_compare_evals`'s, with a version 2 of its golden set: three cards in four
cases, a new split file, and main still promoting a report of version 1.
"""

from __future__ import annotations

import copy
import hashlib
import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest
import yaml
from tests.scripts.test_compare_evals import (
    CANDIDATE,
    CURRENT,
    DIGESTS,
    GOLDEN_SET,
    MODEL,
    OTHER_MODEL,
    SPLIT_DIGEST,
    THRESHOLDS,
    ce,
    gate,
    invented_report,
    lock,
    manifest,
    routing,
    summary_of,
    tree_files,
)

GOLDEN_2 = "2a" * 32
SPLIT_2 = json.dumps(
    {"cases": {"ld-901": "dev", "pf-901": "held-out", "policy-901": "dev", "policy-902": "dev"}}
).encode()
SPLIT_2_DIGEST = hashlib.sha256(SPLIT_2).hexdigest()
VERSIONS: dict[str, Any] = {
    "format": "card-span-golden-sets/1",
    "current": 2,
    "versions": {
        "1": {"golden_set": GOLDEN_SET, "split_digest": SPLIT_DIGEST},
        "2": {"golden_set": GOLDEN_2, "split_digest": SPLIT_2_DIGEST},
    },
}
RULED = "    golden_set_version: 2\n    ruled: {by: the PM, date: 2026-12-30}\n"
FLOORS_OF_2 = THRESHOLDS.replace("  event_floors:\n", "  event_floors:\n" + RULED)
ONLY_THE_REPORT = [ce.PROMOTED_FILE, CANDIDATE, ce.GOLDEN_SETS_FILE, ce.SPLIT_FILE]


def prod(**changes: Any) -> str:
    """Prod's routing file with every route field a report records; `changes` override the card class's."""
    document = yaml.safe_load(routing())
    document["routes"]["complex_reasoning"] |= {
        "inference_profile": f"us.{MODEL}",
        "region": "us-east-1",
        **changes,
    }
    return yaml.safe_dump(document)


def on_version_2(**figures: Any) -> dict[str, Any]:
    """What main promotes, scored on version 2: every card, the repair prompt and the provider recorded."""
    figures = {"repair": "1.0.0", "split_digest": SPLIT_2_DIGEST, **figures}
    report = invented_report(**figures)
    report["run"]["golden_set"] = GOLDEN_2
    report["route"] |= {"provider": "bedrock", "effort": None}
    report["cards"] = [
        {"case_ids": list(case_ids), "refused": [], "unsupported": []}
        for case_ids in (("ld-901",), ("pf-901",), ("policy-901", "policy-902"))
    ]
    return report


def main_tree(**files: Any) -> dict[str, Any]:
    """main as it stands when version 2 is promoted: its baseline is a version 1 report."""
    return tree_files(**{ce.PROD_ROUTING_FILE: prod(), **files})


def head_tree(**files: Any) -> dict[str, Any]:
    """The head: version 2 of the set, and by default main's own report named still."""
    return main_tree(
        **{ce.GOLDEN_SETS_FILE: json.dumps(VERSIONS), ce.SPLIT_FILE: SPLIT_2, CURRENT: invented_report()}
        | files
    )


def baseline_only(report: dict[str, Any] | None = None, /, **files: Any) -> dict[str, Any]:
    """A head that changes only the report named, to one of what main promotes, on version 2."""
    return head_tree(
        **{ce.PROMOTED_FILE: manifest(report=CANDIDATE), CANDIDATE: report or on_version_2()} | files
    )


def on_2_already(**files: Any) -> dict[str, Any]:
    """main after its baseline moved: version 2 of the set, a version 2 baseline and version 2's floors."""
    return head_tree(**{CURRENT: on_version_2(), ce.THRESHOLDS_FILE: FLOORS_OF_2} | files)


def model_move(report: dict[str, Any], **files: Any) -> dict[str, Any]:
    return on_2_already(
        **{
            ce.PROD_ROUTING_FILE: prod(model_id=OTHER_MODEL, inference_profile=f"us.{OTHER_MODEL}"),
            ce.PROMOTED_FILE: manifest(model=OTHER_MODEL, report=CANDIDATE),
            CANDIDATE: report,
        }
        | files
    )


MOVED = [ce.PROD_ROUTING_FILE, ce.PROMOTED_FILE, CANDIDATE]


# No score crosses from one version to another ----------------------------------------------------


def test_a_card_change_on_version_2_is_not_compared_with_a_version_1_baseline() -> None:
    """Every figure is the same, so only the refusal can fail it."""
    head = model_move(on_version_2(model=OTHER_MODEL))
    main = main_tree(**{ce.THRESHOLDS_FILE: FLOORS_OF_2})

    result = gate(head, main, MOVED)

    assert not result.passed
    assert (
        f"main's baseline `{CURRENT}` was scored on version 1 of the golden set and `{CANDIDATE}` on "
        "version 2" in summary_of(result)
    )
    assert "baseline-only promotion" in summary_of(result)
    assert "#### Gated rules" not in result.summary


def test_a_label_change_alone_with_the_same_split_file_is_refused_too() -> None:
    """The split file says nothing of it: this is what the gate let through before."""
    versions = copy.deepcopy(VERSIONS)
    versions["versions"]["2"]["split_digest"] = SPLIT_DIGEST
    same_split = {ce.GOLDEN_SETS_FILE: json.dumps(versions), ce.SPLIT_FILE: tree_files()[ce.SPLIT_FILE]}
    head = model_move(on_version_2(model=OTHER_MODEL, split_digest=SPLIT_DIGEST), **same_split)
    main = main_tree(**{ce.THRESHOLDS_FILE: FLOORS_OF_2})

    result = gate(head, main, MOVED)

    assert not result.passed
    assert "was scored on version 1 of the golden set" in summary_of(result)


def test_a_candidate_of_an_older_version_than_the_head_s_does_not_match() -> None:
    report = on_version_2(model=OTHER_MODEL)
    report["run"]["golden_set"] = GOLDEN_SET

    result = gate(model_move(report), on_2_already(), MOVED)

    assert not result.passed
    assert "run.golden_set is version 1's, not version 2's, the head's current one" in summary_of(result)


def test_a_card_change_between_two_version_2_reports_is_compared_as_before() -> None:
    held = gate(model_move(on_version_2(model=OTHER_MODEL)), on_2_already(), MOVED)
    dropped = gate(model_move(on_version_2(model=OTHER_MODEL, held_out=(0.30, 0.30))), on_2_already(), MOVED)

    assert held.passed, held.summary
    assert not dropped.passed
    assert "selection_f1 on held-out" in dropped.summary


def test_the_compare_command_refuses_two_versions_and_a_set_no_version_has(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for path, content in on_2_already().items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_bytes(content if isinstance(content, bytes) else content.encode())
    unlisted = on_version_2()
    unlisted["run"]["golden_set"] = "e" * 64
    other_split = on_version_2(split_digest="e" * 64)
    for name, report in {
        "first": invented_report(),
        "second": on_version_2(),
        "unlisted": unlisted,
        "other-split": other_split,
    }.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(report))
    monkeypatch.chdir(tmp_path)

    def compared(baseline: str, candidate: str) -> tuple[int, str]:
        status = ce.main(["compare", "--baseline", f"{baseline}.json", "--candidate", f"{candidate}.json"])
        return status, capsys.readouterr().err

    assert compared("second", "second") == (0, "")
    status, message = compared("first", "second")
    assert (status, "version 1" in message, "version 2" in message) == (2, True, True)
    status, message = compared("unlisted", "unlisted")
    assert (status, "no version" in message) == (2, True)
    status, message = compared("second", "other-split")
    assert (status, "split" in message) == (2, True)


# The gate fails closed ---------------------------------------------------------------------------


def _versions(edit: Callable[[dict[str, Any]], None]) -> str:
    document = copy.deepcopy(VERSIONS)
    edit(document)
    return json.dumps(document)


@pytest.mark.parametrize(
    ("versions", "named"),
    [
        pytest.param(None, "is missing", id="no-versions-file"),
        pytest.param("{", "not valid JSON", id="not-json"),
        pytest.param(_versions(lambda d: d.update(current=3)), "version 3", id="current-unknown"),
        pytest.param(_versions(lambda d: d.pop("current")), "current", id="no-current"),
        pytest.param(_versions(lambda d: d.update(format="other")), "format", id="another-format"),
        pytest.param(_versions(lambda d: d["versions"]["2"].pop("golden_set")), "version 2", id="no-digest"),
        pytest.param(
            _versions(lambda d: d["versions"]["1"].update(golden_set="b" * 64)),
            "version 1",
            id="version-1-edited",
        ),
        pytest.param(
            _versions(lambda d: d["versions"]["2"].update(split_digest="b" * 64)),
            "split.json",
            id="split-file-not-the-version-s",
        ),
    ],
)
def test_a_versions_file_that_does_not_settle_the_head_s_set_is_a_refusal(
    versions: str | None, named: str
) -> None:
    result = gate(
        model_move(on_version_2(model=OTHER_MODEL), **{ce.GOLDEN_SETS_FILE: versions}), on_2_already(), MOVED
    )

    assert not result.passed
    assert named in summary_of(result)


@pytest.mark.parametrize("where", ["candidate", "baseline"])
def test_a_report_of_a_set_no_version_has_is_a_refusal(where: str) -> None:
    unlisted = {"candidate": on_version_2(model=OTHER_MODEL), "baseline": on_version_2()}
    unlisted[where]["run"]["golden_set"] = "e" * 64

    result = gate(model_move(unlisted["candidate"]), on_2_already(**{CURRENT: unlisted["baseline"]}), MOVED)

    assert not result.passed
    assert "eeeeeeeeeeee" in summary_of(result)


# A baseline-only promotion -----------------------------------------------------------------------


def test_a_baseline_only_promotion_passes_compares_nothing_and_says_why_the_baseline_moved() -> None:
    """The new figures are far under main's: on other cards, so no rule reads the difference, and main's own
    are not even shown."""
    main = main_tree(**{CURRENT: invented_report(held_out=(0.777, 0.666), refused_whole=0)})

    result = gate(
        baseline_only(on_version_2(held_out=(0.10, 0.10), whole=(0.20, 0.15))), main, ONLY_THE_REPORT
    )

    assert result.passed, result.summary
    summary = summary_of(result)
    assert (
        f"A baseline-only promotion: main's baseline moves from `{CURRENT}`, scored on version 1 of the "
        f"golden set, to `{CANDIDATE}`, on version 2"
    ) in summary
    assert "not compared" in summary
    assert "0.777" not in summary and "0.666" not in summary


def _of(**figures: Any) -> dict[str, Any]:
    return on_version_2(**figures)


def _edited(edit: Callable[[dict[str, Any]], object]) -> dict[str, Any]:
    report = on_version_2()
    edit(report)
    return report


@pytest.mark.parametrize(
    ("report", "named"),
    [
        pytest.param(_edited(lambda r: r["run"].pop("golden_set")), "run.golden_set", id="version-1-s-set"),
        pytest.param(_edited(lambda r: r["run"].update(golden_set="e" * 64)), "run.golden_set", id="no-set"),
        pytest.param(_of(split_digest=SPLIT_DIGEST), "run.split_digest", id="version-1-s-split"),
        pytest.param(_of(mode="record"), "run.mode", id="a-recording"),
        pytest.param(_of(split="held-out"), "run.split", id="held-out-alone"),
        pytest.param(_of(select="1.1.0"), "card.select", id="another-select-version"),
        pytest.param(_of(markup="1.1.0"), "card.markup", id="another-markup-version"),
        pytest.param(_of(digests={("card.select", "1.0.0"): "8" * 64}), "body_sha256", id="another-body"),
        pytest.param(_of(repair="1.1.0"), "model.repair", id="another-repair-version"),
        pytest.param(_of(repair=None), "model.repair", id="repair-not-recorded"),
        pytest.param(_of(model=OTHER_MODEL), "model_id", id="another-model"),
        pytest.param(_of(max_tokens=8192), "max_tokens", id="other-max-tokens"),
        pytest.param(_of(temperature=0.5), "temperature", id="another-temperature"),
        pytest.param(_edited(lambda r: r["route"].update(effort="high")), "effort", id="another-effort"),
        pytest.param(
            _edited(lambda r: r["route"].update(provider="anthropic_api")), "provider", id="another-provider"
        ),
        pytest.param(_edited(lambda r: r["route"].pop("provider")), "provider", id="no-provider-recorded"),
        pytest.param(_edited(lambda r: r["route"].update(region="eu-west-1")), "region", id="another-region"),
        pytest.param(
            _edited(lambda r: r["route"].update(inference_profile="eu.x")), "inference_profile", id="profile"
        ),
        pytest.param(
            _edited(lambda r: r.update(prompt_routes={"card.select": dict(r["route"])})),
            "prompt_routes.card.select",
            id="a-prompt-route-main-has-not",
        ),
        pytest.param(_of(answered_by=[OTHER_MODEL]), "answered_by", id="answered-by-another"),
        pytest.param(_edited(lambda r: r["cards"].pop(1)), "pf-901", id="a-card-missing"),
        pytest.param(
            _edited(lambda r: r["cards"][2]["case_ids"].remove("policy-902")),
            "policy-902",
            id="case-missing",
        ),
        pytest.param(
            _edited(lambda r: r["cards"][0]["case_ids"].append("ld-999")), "ld-999", id="a-card-too-many"
        ),
        pytest.param(_edited(lambda r: r["cards"].append(r["cards"][0])), "ld-901", id="a-card-twice"),
        pytest.param(
            _edited(lambda r: r["cards"][1].update(refused=["INVALID"])),
            "pf-901",
            id="card-failed",
        ),
        pytest.param(
            _edited(lambda r: r["cards"][1].update(unsupported=["TEXT_DIFFERS"])),
            "pf-901",
            id="bad-text",
        ),
        pytest.param(_of(unsupported_rate=0.05, unsupported_cards=1), "unsupported", id="unsupported-text"),
        pytest.param(_of(refused_whole=1), "refused", id="a-refusal-only-the-totals-hold"),
    ],
)
def test_a_baseline_only_promotion_is_refused_for(report: dict[str, Any], named: str) -> None:
    result = gate(baseline_only(report), main_tree(), ONLY_THE_REPORT)

    assert not result.passed
    failed = summary_of(result).split("Failed:")[1].split("Changed paths the gate reads")[0]
    assert named in failed


SELECT_ROUTE = {"provider": "bedrock", "model_id": MODEL, "max_tokens": 4096, "timeout_seconds": 600}


def _with_select_route(**changes: Any) -> dict[str, Any]:
    """Prod's routing file and the manifest, both giving card.select a route of its own."""
    route = SELECT_ROUTE | changes
    routes = yaml.safe_load(prod()) | {"prompt_routes": {"card.select": route}}
    promoted = yaml.safe_load(manifest(report=CANDIDATE))
    promoted["task_classes"]["complex_reasoning"]["prompt_routes"] = {
        "card.select": {name: route.get(name) for name in ("provider", "model_id", "max_tokens", "effort")}
    }
    return {ce.PROD_ROUTING_FILE: yaml.safe_dump(routes), ce.PROMOTED_FILE: yaml.safe_dump(promoted)}


def _report_on_select_route() -> dict[str, Any]:
    return _edited(lambda r: r.update(prompt_routes={"card.select": dict(SELECT_ROUTE)}))


def _lock_with_another_select_body() -> str:
    document = json.loads(lock())
    document["prompts"]["card.select"]["1.0.0"]["body_sha256"] = "8" * 64
    return json.dumps(document)


@pytest.mark.parametrize(
    ("report", "files"),
    [
        pytest.param(
            _of(select="1.1.0"),
            {ce.PROMOTED_FILE: manifest(select="1.1.0", report=CANDIDATE)},
            id="select",
        ),
        pytest.param(
            _of(markup="1.1.0"),
            {ce.PROMOTED_FILE: manifest(markup="1.1.0", report=CANDIDATE)},
            id="markup",
        ),
        pytest.param(
            _of(repair="1.1.0"),
            {ce.PROMOTED_FILE: manifest(repair="1.1.0", report=CANDIDATE)},
            id="repair",
        ),
        pytest.param(
            _of(digests={("card.select", "1.0.0"): "8" * 64}),
            {ce.LOCK_FILE: _lock_with_another_select_body()},
            id="the-pinned-prompt-s-body",
        ),
        pytest.param(
            _of(model=OTHER_MODEL),
            {
                ce.PROD_ROUTING_FILE: prod(model_id=OTHER_MODEL, inference_profile=f"us.{OTHER_MODEL}"),
                ce.PROMOTED_FILE: manifest(model=OTHER_MODEL, report=CANDIDATE),
            },
            id="the-model",
        ),
        pytest.param(
            _edited(lambda r: r["route"].update(effort="high")),
            {ce.PROD_ROUTING_FILE: prod(effort="high")},
            id="the-effort",
        ),
        pytest.param(
            _edited(lambda r: r["route"].update(provider="anthropic_api")),
            {ce.PROD_ROUTING_FILE: prod(provider="anthropic_api")},
            id="the-provider",
        ),
        pytest.param(_report_on_select_route(), _with_select_route(), id="a-prompt-route"),
    ],
)
def test_a_card_change_in_the_same_promotion_fails_though_its_report_matches_it(
    report: dict[str, Any], files: dict[str, Any]
) -> None:
    result = gate(
        baseline_only(report, **files), main_tree(**{ce.THRESHOLDS_FILE: FLOORS_OF_2}), [*MOVED, ce.LOCK_FILE]
    )

    assert not result.passed
    assert "A baseline-only promotion:" not in result.summary
    assert "carries no card change" in summary_of(result)


def test_a_prompt_route_moved_in_a_baseline_only_promotion_fails() -> None:
    """main has the route already, and the head moves its provider alone: shown before, a change here."""
    moved = _edited(
        lambda r: r.update(prompt_routes={"card.select": SELECT_ROUTE | {"provider": "anthropic_api"}})
    )
    at_main = _with_select_route()
    at_main[ce.PROMOTED_FILE] = at_main[ce.PROMOTED_FILE].replace(CANDIDATE, CURRENT)

    kept = gate(
        baseline_only(_report_on_select_route(), **_with_select_route()),
        main_tree(**at_main),
        ONLY_THE_REPORT,
    )
    result = gate(
        baseline_only(moved, **_with_select_route(provider="anthropic_api")), main_tree(**at_main), MOVED
    )

    assert kept.passed, kept.summary
    assert not result.passed
    assert "carries no card change" in summary_of(result)


# Floors ------------------------------------------------------------------------------------------


def test_a_promotion_with_no_card_change_passes_while_the_floors_and_the_baseline_are_version_1_s() -> None:
    """This task's own promotion, and every one after it until a card changes."""
    result = gate(
        head_tree(), main_tree(), [ce.GOLDEN_SETS_FILE, ce.SPLIT_FILE, "prompts/search/expand@1.1.0.md"]
    )

    assert result.passed, result.summary
    assert "nothing to compare" in summary_of(result)
    assert "main's baseline is of version 1 of the golden set, and the head's set is version 2" in summary_of(
        result
    )


def test_a_card_change_waits_for_floors_of_the_head_s_version() -> None:
    """The report clears version 1's floors, which are shown and not applied."""
    main = on_2_already(**{ce.THRESHOLDS_FILE: THRESHOLDS})

    result = gate(
        model_move(on_version_2(model=OTHER_MODEL), **{ce.THRESHOLDS_FILE: THRESHOLDS}), main, MOVED
    )

    assert not result.passed
    assert "main's floors were taken from version 1 of the golden set" in summary_of(result)
    assert "floor 0.30 (macro), version 1's: not applied" in summary_of(result)


def test_floors_of_another_version_fail_nothing_themselves() -> None:
    low = dict.fromkeys(("Policy", "LD", "PF"), (0.10, 0.10))
    main = on_2_already(**{ce.THRESHOLDS_FILE: THRESHOLDS})

    result = gate(
        model_move(on_version_2(model=OTHER_MODEL, events_whole=low), **{ce.THRESHOLDS_FILE: THRESHOLDS}),
        main,
        MOVED,
    )

    assert "under its floor" not in result.summary


def test_floors_of_the_head_s_version_are_applied() -> None:
    low = dict.fromkeys(("Policy", "LD", "PF"), (0.10, 0.10))

    result = gate(model_move(on_version_2(model=OTHER_MODEL, events_whole=low)), on_2_already(), MOVED)

    assert not result.passed
    assert "under its floor of 0.30" in result.summary


def _floors(**changes: Any) -> str:
    document = yaml.safe_load(FLOORS_OF_2)
    for name, value in changes.items():
        if value is None:
            del document["card_spans"]["event_floors"][name]
        else:
            document["card_spans"]["event_floors"][name] = value
    return yaml.safe_dump(document)


NEW_FLOOR = {"Policy": {"selection_f1": 0.25}, "LD": {"selection_f1": 0.25}, "PF": {"selection_f1": 0.25}}


def test_new_floors_with_the_pm_s_ruling_travel_with_the_baseline_they_came_from() -> None:
    head = baseline_only(**{ce.THRESHOLDS_FILE: FLOORS_OF_2})

    result = gate(head, main_tree(), [*ONLY_THE_REPORT, ce.THRESHOLDS_FILE])

    assert result.passed, result.summary


@pytest.mark.parametrize(
    ("at_main", "at_head", "named"),
    [
        pytest.param(THRESHOLDS, _floors(ruled=None), "ruled", id="no-ruling"),
        pytest.param(THRESHOLDS, _floors(ruled={"by": "the PM"}), "ruled", id="no-date"),
        pytest.param(THRESHOLDS, _floors(ruled={"by": " ", "date": "2026-12-30"}), "ruled", id="no-name"),
        pytest.param(THRESHOLDS, _floors(ruled={"by": "the PM", "date": "soon"}), "ruled", id="not-a-date"),
        pytest.param(THRESHOLDS, _floors(golden_set_version=3), "version 3", id="a-version-not-listed"),
        pytest.param(
            THRESHOLDS,
            _floors(golden_set_version=None, ruled=None, floors=NEW_FLOOR),
            "ruled",
            id="version-1-s-floors-lowered-with-no-ruling",
        ),
        pytest.param(FLOORS_OF_2, _floors(floors=NEW_FLOOR), "ruled", id="lowered-under-the-old-ruling"),
    ],
)
def test_new_floors_are_refused_without_a_ruling_of_their_own(at_main: str, at_head: str, named: str) -> None:
    head = head_tree(**{ce.THRESHOLDS_FILE: at_head})

    result = gate(head, main_tree(**{ce.THRESHOLDS_FILE: at_main}), [ce.THRESHOLDS_FILE])

    assert not result.passed
    assert named in summary_of(result)


# The committed files -----------------------------------------------------------------------------


def test_the_committed_baseline_and_floors_are_version_2_s_until_a_baseline_only_promotion_moves_them() -> (
    None
):
    root = Path(__file__).resolve().parents[2]
    versions = ce.parse_golden_sets((root / ce.GOLDEN_SETS_FILE).read_text(encoding="utf-8"))
    floors = ce.parse_thresholds((root / ce.THRESHOLDS_FILE).read_text(encoding="utf-8"))
    promoted = yaml.safe_load((root / ce.PROMOTED_FILE).read_text(encoding="utf-8"))
    report = promoted["task_classes"]["complex_reasoning"]["golden_evaluation"]["report"]

    assert (versions.current, floors.floors_version, floors.floors_ruled) == (
        3,
        2,
        ("the PM", date(2026, 12, 25)),
    )
    assert versions.version_of(json.loads((root / report).read_text(encoding="utf-8"))) == 2
    assert versions.split_digests[3] == hashlib.sha256((root / ce.SPLIT_FILE).read_bytes()).hexdigest()


def test_the_invented_lock_holds_what_the_invented_reports_ran() -> None:
    """A guard on this file: were the digests to drift, every refusal above would fail for that alone."""
    assert (
        json.loads(lock())["prompts"]["card.select"]["1.0.0"]["body_sha256"]
        == DIGESTS[("card.select", "1.0.0")]
    )
