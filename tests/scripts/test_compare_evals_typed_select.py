"""The promotion gate and a typed `card.select` version beside the untyped one (v1-e09-t34, the PM's rulings
of 2026-12-24).

* Each pin has a report of its own, and each report passes main's thresholds alone.
* The first typed pin is compared with main's untyped report; a later one with main's typed report.
* A pin that did not change is matched and not compared. The markup, the repair and the route are both pins'.
* A typed pin is a card change: it waits for main's baseline to be on the head's golden set.
* An untyped pin on a version that reads types needs a report cut without them.

With no typed pin anywhere the gate is `test_compare_evals.py`'s, unchanged. The invented repository is that
file's, with `card.select` 1.4.0 released.
"""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

import pytest
from tests.scripts import test_compare_evals as untyped_gate
from tests.scripts import test_compare_evals_golden_versions as golden_versions
from tests.scripts.test_compare_evals import (
    CANDIDATE,
    CURRENT,
    GOLDEN_VERSIONS,
    REPORTS,
    ce,
    gate,
    lock,
    manifest,
    summary_of,
    tree_files,
)

from debate_core.application import card_selection
from debate_core.application.structured_output import ASKS_AGAIN
from debate_core.evidence.explanations import LONG_EXPLANATION_REVISION

TYPED = "1.4.0"
TYPED_DIGEST = "7" * 64
TYPED_CURRENT = f"{REPORTS}/typed-current.json"
TYPED_CANDIDATE = f"{REPORTS}/typed-candidate.json"
CHANGES = [ce.PROMOTED_FILE, CANDIDATE, TYPED_CANDIDATE]
NO_TYPE, A_TYPE = "#### Cuts with no type", "#### Cuts with a type"
UNCHANGED = "Unchanged from main"


SPLIT = json.dumps({"cases": {"ld-901": "dev", "pf-901": "held-out"}}).encode()
SPLIT_DIGEST = hashlib.sha256(SPLIT).hexdigest()
"""Version 1's split here. The gate reads which golden cases are held-out from it (v1-e09-t65)."""


def with_split(versions: dict[str, Any]) -> str:
    """The versions file, version 1 having `SPLIT`."""
    document = copy.deepcopy(versions)
    document["versions"]["1"]["split_digest"] = SPLIT_DIGEST
    return json.dumps(document)


def select_text(version: str) -> str:
    """A `card.select` file that guides link and no other type."""
    return (
        f"---\nprompt_id: card.select\nversion: {version}\n---\n"
        '{% if card_type == "link" %}Card type: link.{% endif %}\n'
    )


TYPED_FILES: dict[str, Any] = {
    **{f"prompts/card/select@{version}.md": select_text(version) for version in (TYPED, "1.5.0")},
    ce.CARD_TYPES_FILE: {"cases": {"ld-901": {"card_type": "link"}, "pf-901": {"card_type": "link"}}},
}
"""The typed versions' text, and the types of the golden cases their reports score."""


def scored(report: dict[str, Any], *cards: tuple[str, ...]) -> dict[str, Any]:
    """`report` with a scored row for each of `cards`."""
    report["cards"] = [
        {"case_ids": list(card), "refused": [], "unsupported": [], "scores": {"selection_f1": 0.5}}
        for card in cards
    ]
    return report


def invented_report(**figures: Any) -> dict[str, Any]:
    report = untyped_gate.invented_report(**{"split_digest": SPLIT_DIGEST, **figures})
    return scored(report, ("ld-901",), ("pf-901",))


def on_version_2(**figures: Any) -> dict[str, Any]:
    report = golden_versions.on_version_2(**figures)
    return scored(report, ("ld-901",), ("pf-901",), ("policy-901", "policy-902"))


def main_tree(**files: Any) -> dict[str, Any]:
    split = {ce.SPLIT_FILE: SPLIT, ce.GOLDEN_SETS_FILE: with_split(GOLDEN_VERSIONS)}
    return golden_versions.main_tree(**TYPED_FILES | split | {CURRENT: invented_report()} | files)


def head_tree(**files: Any) -> dict[str, Any]:
    versions = {ce.GOLDEN_SETS_FILE: with_split(golden_versions.VERSIONS)}
    return golden_versions.head_tree(**TYPED_FILES | versions | {CURRENT: invented_report()} | files)


def typed_lock() -> str:
    document = json.loads(lock())
    released = document["prompts"]["card.select"]
    for version in (TYPED, "1.5.0"):
        released[version] = released["1.0.0"] | {"body_sha256": TYPED_DIGEST}
    return json.dumps(document)


def typed_manifest(version: str | None = TYPED, report: str | None = TYPED_CURRENT, **changes: Any) -> str:
    """`manifest` with a typed pin and its report; either left out when None."""
    text = manifest(**changes)
    if version is not None:
        text = text.replace(
            "    golden_evaluation:\n",
            f"    typed_prompts:\n      card.select: {version}\n    golden_evaluation:\n",
        )
    if report is not None:
        text = text.replace("  high_volume:\n", f"      typed_report: {report}\n  high_volume:\n", 1)
    return text


def typed_report(version: str = TYPED, **figures: Any) -> dict[str, Any]:
    return invented_report(select=version, digests={("card.select", version): TYPED_DIGEST}, **figures)


def tree(**files: Any) -> dict[str, Any]:
    split = {ce.SPLIT_FILE: SPLIT, ce.GOLDEN_SETS_FILE: with_split(GOLDEN_VERSIONS)}
    return tree_files(
        **TYPED_FILES | split | {ce.LOCK_FILE: typed_lock(), CURRENT: invented_report()} | files
    )


def with_typed(**files: Any) -> dict[str, Any]:
    """main once a typed version is promoted: both pins, each with its report."""
    return tree(**{ce.PROMOTED_FILE: typed_manifest(), TYPED_CURRENT: typed_report(), **files})


def parts(result: Any) -> tuple[str, str]:
    """The summary's part on cuts with no type, and its part on cuts with one."""
    _, _, rest = result.summary.partition(NO_TYPE)
    untyped, _, typed = rest.partition(A_TYPE)
    assert untyped and typed, result.summary
    return untyped, typed


# The first typed pin --------------------------------------------------------------------------------


def first_typed_pin(**figures: Any) -> Any:
    head = tree(
        **{
            ce.PROMOTED_FILE: typed_manifest(report=TYPED_CANDIDATE),
            TYPED_CANDIDATE: typed_report(**figures),
            ce.CARD_TYPES_FILE: {"cases": {"ld-901": {"card_type": "link"}, "pf-901": {"card_type": "link"}}},
        }
    )
    return gate(head, tree(), CHANGES)


def test_the_first_typed_pin_passes_against_main_s_untyped_report_and_the_summary_shows_both_pins() -> None:
    result = first_typed_pin(held_out=(0.41, 0.31))

    assert result.passed, result.summary
    summary = summary_of(result)
    assert "card.select 1.0.0" in summary
    assert "for a known card type, card.select 1.4.0" in summary
    assert "for a known card type, no version of its own" in summary, "what main promotes"
    untyped, typed = parts(result)
    assert UNCHANGED in untyped and "#### Gated rules" not in untyped
    assert f"Candidate: `{TYPED_CANDIDATE}`, matched." in typed
    assert f"`{CURRENT}`" in typed and "main promotes no typed version yet" in " ".join(typed.split())
    assert "| 0.400 | 0.410 |" in typed
    assert "by card type: link 2. No other type is measured." in typed


@pytest.mark.parametrize(
    ("figures", "named"),
    [
        ({"held_out": (0.37, 0.30)}, "selection_f1 on held-out"),
        ({"refused_whole": 1}, "refused cards on all rose from 0 to 1"),
        (
            {"events_whole": {"Policy": (0.45, 0.35), "LD": (0.45, 0.19), "PF": (0.45, 0.35)}},
            "LD's underline",
        ),
        ({"unsupported_cards": 1}, "unsupported cards"),
    ],
    ids=["a-regression", "a-refusal", "an-event-floor", "unsupported-text"],
)
def test_a_typed_report_that_breaks_a_rule_fails_whatever_the_untyped_one_does(
    figures: dict[str, Any], named: str
) -> None:
    result = first_typed_pin(**figures)

    assert not result.passed
    [problem] = [line for line in result.summary.splitlines()[:8] if line.startswith("* ")]
    assert problem.startswith("* Cuts with a type: ") and named in problem


# What moves is compared, and what does not is matched ----------------------------------------------


def test_only_the_pin_that_changed_is_compared_and_with_its_own_report_on_main() -> None:
    typed_moved = tree(
        **{
            ce.PROMOTED_FILE: typed_manifest("1.5.0", TYPED_CANDIDATE),
            TYPED_CANDIDATE: typed_report("1.5.0", held_out=(0.55, 0.45)),
        }
    )
    main = with_typed(**{TYPED_CURRENT: typed_report(held_out=(0.60, 0.50))})
    untyped_moved = with_typed(
        **{
            ce.PROMOTED_FILE: typed_manifest(select="1.1.0", report=TYPED_CURRENT).replace(
                CURRENT, CANDIDATE
            ),
            CANDIDATE: invented_report(select="1.1.0"),
        }
    )

    dropped = gate(typed_moved, main, CHANGES)
    assert not dropped.passed, "0.55 is above main's untyped 0.40 and 5 points under its typed 0.60"
    assert "Cuts with a type: selection_f1 on held-out (macro) fell from 0.600 to 0.550" in summary_of(
        dropped
    )
    assert UNCHANGED in parts(dropped)[0]

    held = gate(untyped_moved, with_typed(), CHANGES)
    assert held.passed, held.summary
    untyped, typed = parts(held)
    assert f"Baseline: `{CURRENT}`" in untyped and UNCHANGED in typed


def test_a_markup_change_needs_a_new_report_for_each_pin() -> None:
    files = {
        ce.PROMOTED_FILE: typed_manifest(report=TYPED_CANDIDATE, markup="1.1.0").replace(CURRENT, CANDIDATE),
        CANDIDATE: invented_report(markup="1.1.0"),
    }
    both = gate(with_typed(**files, **{TYPED_CANDIDATE: typed_report(markup="1.1.0")}), with_typed(), CHANGES)
    untyped_alone = gate(with_typed(**files, **{TYPED_CANDIDATE: typed_report()}), with_typed(), CHANGES)
    dropped = typed_report(markup="1.1.0", held_out=(0.30, 0.30))
    in_place = files | {ce.PROMOTED_FILE: files[ce.PROMOTED_FILE].replace(TYPED_CANDIDATE, TYPED_CURRENT)}
    written_over = gate(with_typed(**in_place, **{TYPED_CURRENT: dropped}), with_typed(), CHANGES)

    assert both.passed, both.summary
    assert all("#### Gated rules" in part for part in parts(both))
    assert not written_over.passed, "a report written over main's, under its name, is compared all the same"
    assert "Cuts with a type: selection_f1 on held-out" in summary_of(written_over)
    assert not untyped_alone.passed
    assert "Cuts with a type: " in untyped_alone.summary
    assert "card.markup is 1.0.0 in the report; the head promotes 1.1.0" in summary_of(untyped_alone)


def test_a_card_step_added_is_compared_for_each_pin() -> None:
    """Both pins' cuts go through a further step (v1-e09-t56), so a typed report written over main's, with the
    step and a worse score, is compared and not only matched."""
    step = {"prompt_id": "card.recheck", "version": "1.0.0", "body_sha256": "2" * 64}
    untyped, typed = invented_report(), typed_report(held_out=(0.30, 0.30))
    for report in (untyped, typed):
        report["prompts"].append(step)
    promoted = typed_manifest().replace("card.markup: 1.0.0", "card.markup: 1.0.0\n      card.recheck: 1.0.0")
    head = with_typed(**{ce.PROMOTED_FILE: promoted, CURRENT: untyped, TYPED_CURRENT: typed})

    result = gate(head, with_typed(), CHANGES)

    assert not result.passed
    assert "Cuts with a type: selection_f1 on held-out" in summary_of(result)


def test_a_typed_pin_taken_out_needs_no_evidence_and_the_summary_says_it_went() -> None:
    result = gate(tree(), with_typed(), [ce.PROMOTED_FILE])

    assert result.passed, result.summary
    assert "takes the typed pin, 1.4.0, out" in " ".join(parts(result)[1].split())


# The golden set's versions --------------------------------------------------------------------------


def typed_on_2(**figures: Any) -> dict[str, Any]:
    return on_version_2(select=TYPED, digests={("card.select", TYPED): TYPED_DIGEST}, **figures)


def test_a_typed_pin_waits_until_main_s_baseline_is_on_the_head_s_golden_set() -> None:
    """main's baseline is version 1's, as it is today. Moving it and pinning a typed version together is a
    card change too, so the baseline goes first and alone."""
    head = head_tree(
        **{
            ce.LOCK_FILE: typed_lock(),
            ce.PROMOTED_FILE: typed_manifest(report=TYPED_CANDIDATE).replace(CURRENT, CANDIDATE),
            CANDIDATE: on_version_2(),
            TYPED_CANDIDATE: typed_on_2(),
        }
    )

    result = gate(head, main_tree(**{ce.LOCK_FILE: typed_lock()}), CHANGES)

    assert not result.passed
    summary = summary_of(result)
    assert "Move the baseline first, in a baseline-only promotion" in summary
    assert "this one changes typed card.select none → 1.4.0" in summary
    assert "#### Gated rules" not in result.summary


def test_both_baselines_move_to_a_new_golden_set_together() -> None:
    typed_main = {
        ce.LOCK_FILE: typed_lock(),
        ce.PROMOTED_FILE: typed_manifest(),
        TYPED_CURRENT: typed_report(),
    }
    moved = typed_main | {
        ce.PROMOTED_FILE: typed_manifest(report=TYPED_CANDIDATE).replace(CURRENT, CANDIDATE),
        CANDIDATE: on_version_2(),
        TYPED_CANDIDATE: typed_on_2(),
    }
    one_left = moved | {ce.PROMOTED_FILE: typed_manifest().replace(f" {CURRENT}", f" {CANDIDATE}")}

    both = gate(head_tree(**moved), main_tree(**typed_main), CHANGES)
    one = gate(head_tree(**one_left), main_tree(**typed_main), CHANGES)

    assert both.passed, both.summary
    assert both.summary.count("A baseline-only promotion: main's baseline moves") == 2
    assert not one.passed
    assert "Cuts with a type: " in one.summary
    assert "run.golden_set is version 1's, not version 2's" in summary_of(one)


# Which cuts a report measured ------------------------------------------------------------------------


@pytest.mark.parametrize(("without_types", "passes"), [(True, True), (False, False)])
def test_an_untyped_pin_on_a_version_that_reads_types_needs_a_report_cut_without_them(
    without_types: bool, passes: bool
) -> None:
    """An untyped cut sends that version no type, and its typed report measures other text."""
    report = typed_report()
    if without_types:
        report["run"]["card_types"] = "none"
    head = tree(**{ce.PROMOTED_FILE: manifest(select=TYPED, report=CANDIDATE), CANDIDATE: report})

    result = gate(head, tree(), CHANGES)

    assert result.passed is passes, result.summary
    assert ("--no-card-types" in result.summary) is not passes


def test_a_typed_pin_refuses_a_report_cut_without_types() -> None:
    report = typed_report()
    report["run"]["card_types"] = "none"
    head = tree(**{ce.PROMOTED_FILE: typed_manifest(report=TYPED_CANDIDATE), TYPED_CANDIDATE: report})

    result = gate(head, tree(), CHANGES)

    assert not result.passed
    assert "was cut with no card type" in summary_of(result)


# A manifest that does not hold together ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("promoted", "named"),
    [
        (typed_manifest(report=None), "names no typed_report"),
        (typed_manifest(version=None), "pins no typed version"),
        (typed_manifest("1.1.0"), "reads no card type"),
        (typed_manifest("1.6.0"), "not a released, locked version"),
        (typed_manifest().replace("card.select: 1.4.0", "card.cite: 1.4.0"), "card.cite"),
    ],
    ids=[
        "no-report",
        "a-report-and-no-pin",
        "reads-no-type",
        "unreleased",
        "a-prompt-the-class-does-not-pin",
    ],
)
def test_the_gate_refuses_a_typed_pin_without_what_it_needs(promoted: str, named: str) -> None:
    result = gate(tree(**{ce.PROMOTED_FILE: promoted, TYPED_CURRENT: typed_report()}), tree(), CHANGES)

    assert not result.passed
    assert named in summary_of(result)


def test_the_gate_reads_types_from_the_version_the_selector_does() -> None:
    """The script imports nothing of the workspace, so it holds the version a second time."""
    assert ce.CARD_TYPE_FROM_VERSION == card_selection.CARD_TYPE_FROM_VERSION


def test_the_gate_sends_a_second_question_where_the_router_does() -> None:
    assert ce.ASKS_AGAIN == ASKS_AGAIN


def test_the_gate_names_the_long_explanation_rule_the_selector_runs() -> None:
    """Held twice as the version above is: a report of another revision is said to be one."""
    assert ce.LONG_EXPLANATION_REVISION == LONG_EXPLANATION_REVISION
