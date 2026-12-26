"""Three more refusals of the promotion gate (v1-e09-t65, the PM's rulings of 2026-12-26).

* A card report the head names that was not made with this checkout's rule for long explanations.
* A typed `card.select` pin in a repository with no file under `prompts/card`.
* A typed pin that guides a type its own report has no scored held-out case of.

No label clears any of them, and main's baseline is asked none. The invented repository is
`test_compare_evals_unmeasured_reports`'s.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from tests.scripts.test_compare_evals import CANDIDATE, CURRENT, REPO_ROOT, REPORTS, ce, gate, manifest
from tests.scripts.test_compare_evals_typed_select import TYPED_CANDIDATE
from tests.scripts.test_compare_evals_unmeasured_reports import (
    CHANGES,
    LABEL_IDS,
    LABELS,
    MADE_UP,
    NO_KRITIK,
    ONE_KRITIK,
    ROWS,
    TEXT_FILE,
    UNRELATED,
    candidate,
    guidance,
    on_2_already,
    on_version_2,
    problems_of,
    row,
    typed_head,
    typed_report,
)

THIS_RULE = {"rule": ce.LONG_EXPLANATION_REVISION, "shortened": 2}
NOT_THIS_RULE = [None, {"rule": "0", "shortened": 2}, {"shortened": 2}, "1"]
NOT_THIS_RULE_IDS = ["no-field", "another-revision", "no-revision-in-it", "not-a-mapping"]
UNTYPED_CHANGES = [ce.PROMOTED_FILE, CANDIDATE]
UNMOVED = [["prompts/README.md"], UNRELATED]


def made(report: dict[str, Any], rule: Any = THIS_RULE) -> dict[str, Any]:
    """`report` as made with `rule`; None is a report made before there was one."""
    run = {name: value for name, value in report["run"].items() if name != "long_explanations"}
    return report | {"run": run if rule is None else run | {"long_explanations": rule}}


def text_of(files: dict[str, Any]) -> dict[str, Any]:
    """`files` as text, so that no fixture they pass through adds to a report."""
    return {path: json.dumps(value) if isinstance(value, dict) else value for path, value in files.items()}


def main_repository(rule: Any = None) -> dict[str, Any]:
    """main, whose baseline was made before the rule unless `rule` says otherwise."""
    return on_2_already(**text_of({CURRENT: made(on_version_2(), rule)}))


def untyped_head(rule: Any = THIS_RULE, **files: Any) -> dict[str, Any]:
    """A head that moves the untyped pin and names a report made with `rule`."""
    promoted = manifest(select="1.1.0", report=CANDIDATE)
    named = {ce.PROMOTED_FILE: promoted, CANDIDATE: made(candidate(), rule)}
    return on_2_already(**text_of({CURRENT: made(on_version_2())} | named | files))


def head_with_type(
    rule: Any = THIS_RULE, types: dict[str, str] = ONE_KRITIK, rows: Any = ROWS, **files: Any
) -> dict[str, Any]:
    """A head that pins the made-up version for the cuts of a known type; both its reports have the rule."""
    named = {CURRENT: made(on_version_2()), TYPED_CANDIDATE: made(typed_report(rows), rule)}
    return typed_head(types=types) | text_of(named | files)


# The rule for long explanations ----------------------------------------------------------------------


@pytest.mark.parametrize("labels", LABELS, ids=LABEL_IDS)
@pytest.mark.parametrize("rule", NOT_THIS_RULE, ids=NOT_THIS_RULE_IDS)
def test_a_named_report_not_made_with_this_checkout_s_rule_is_refused(
    rule: Any, labels: tuple[str, ...]
) -> None:
    result = gate(untyped_head(rule), main_repository(), UNTYPED_CHANGES, labels)

    assert not result.passed
    [problem] = problems_of(result)
    assert problem.startswith(f"`{CANDIDATE}` was not made with this checkout's rule for long explanations")
    assert ("revision 0" if rule == NOT_THIS_RULE[1] else "no revision") in problem
    assert f"this checkout's is revision {ce.LONG_EXPLANATION_REVISION}" in problem
    assert "What clears this is a report made with this checkout's rule" in problem


@pytest.mark.parametrize("rule", [None, {"rule": "0", "shortened": 2}], ids=["no-field", "another-revision"])
def test_a_baseline_not_made_with_it_is_noted_and_never_refused(rule: Any) -> None:
    result = gate(untyped_head(), main_repository(rule), UNTYPED_CHANGES)

    assert result.passed, result.summary
    assert "**which these two reports treat differently**" in result.summary


@pytest.mark.parametrize("rule", NOT_THIS_RULE[:2], ids=NOT_THIS_RULE_IDS[:2])
def test_the_typed_pin_s_report_is_held_to_the_rule_too(rule: Any) -> None:
    result = gate(head_with_type(rule), main_repository(), CHANGES)

    assert not result.passed
    [problem] = problems_of(result)
    assert problem.startswith(f"Cuts with a type: `{TYPED_CANDIDATE}` was not made with this checkout's rule")


@pytest.mark.parametrize("changed", UNMOVED, ids=["nothing-moved", "unrelated"])
def test_both_named_reports_are_held_to_it_whatever_the_diff_holds(changed: list[str]) -> None:
    head = head_with_type(None, **{CURRENT: made(on_version_2(), None)})

    result = gate(head, head, changed)

    assert not result.passed
    untyped, typed = problems_of(result)
    assert CURRENT in untyped and "no revision" in untyped
    assert TYPED_CANDIDATE in typed and "no revision" in typed


def test_a_named_report_that_is_not_there_is_refused_when_nothing_else_moved() -> None:
    head = {path: text for path, text in main_repository(THIS_RULE).items() if path != CURRENT}

    result = gate(head, main_repository(THIS_RULE), [CURRENT])

    assert not result.passed
    [problem] = problems_of(result)
    assert f"`{CURRENT}` is missing" in problem


def test_a_report_made_without_the_rule_is_not_offered_or_listed_as_one_that_matches() -> None:
    other = {f"{REPORTS}/other.json": json.dumps(made(candidate(), None))}
    unmatched = {CANDIDATE: json.dumps(made(on_version_2()))}

    listed = gate(untyped_head() | other, main_repository(), UNTYPED_CHANGES)
    offered = gate(untyped_head() | unmatched | other, main_repository(), UNTYPED_CHANGES)

    assert listed.passed and "other.json" not in listed.summary
    assert not offered.passed and "other.json" not in offered.summary


def test_the_committed_manifest_names_reports_made_with_this_checkout_s_rule() -> None:
    evaluation = ce.yaml.safe_load((REPO_ROOT / ce.PROMOTED_FILE).read_text(encoding="utf-8"))[
        "task_classes"
    ][ce.CARD_CLASS]["golden_evaluation"]
    named = [evaluation[name] for name in ("report", "typed_report") if name in evaluation]

    assert named
    for path in named:
        run = json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))["run"]
        assert run["long_explanations"]["rule"] == ce.LONG_EXPLANATION_REVISION


# A repository with no card prompt files --------------------------------------------------------------


@pytest.mark.parametrize("labels", LABELS, ids=LABEL_IDS)
@pytest.mark.parametrize("changed", [CHANGES, *UNMOVED], ids=["a-first-pin", "nothing-moved", "unrelated"])
def test_a_typed_pin_in_a_repository_with_no_card_prompt_file_is_refused(
    changed: list[str], labels: tuple[str, ...]
) -> None:
    head = {path: text for path, text in head_with_type().items() if path != TEXT_FILE}

    result = gate(head, main_repository() if changed == CHANGES else head, changed, labels)

    assert not result.passed
    [problem] = problems_of(result)
    assert f"typed card.select {MADE_UP} has no file under `prompts/card`" in problem
    assert "What clears this is " in problem
    assert "were not checked" not in result.summary


def test_a_repository_with_no_card_prompt_file_and_no_typed_pin_passes() -> None:
    assert gate(untyped_head(), main_repository(), UNTYPED_CHANGES).passed


# A held-out case of each type ------------------------------------------------------------------------

DEV_KRITIK = NO_KRITIK | {"policy-901": "kritik"}
HELD_OUT_REFUSED = (ROWS[0], row("pf-901", refused=True), ROWS[2])


@pytest.mark.parametrize("labels", LABELS, ids=LABEL_IDS)
@pytest.mark.parametrize(
    ("types", "rows", "says"),
    [
        (DEV_KRITIK, ROWS, "kritik has only dev ones"),
        (DEV_KRITIK | {"pf-901": "kritik"}, HELD_OUT_REFUSED, "kritik has only dev ones"),
        (ONE_KRITIK, HELD_OUT_REFUSED, "kritik has no scored case at all"),
        (NO_KRITIK, ROWS, "kritik has no scored case at all"),
    ],
    ids=["dev-only", "dev-and-a-refused-held-out", "a-refused-held-out", "none"],
)
def test_a_typed_pin_that_guides_a_type_with_no_scored_held_out_case_is_refused(
    types: dict[str, str], rows: Any, says: str, labels: tuple[str, ...]
) -> None:
    result = gate(head_with_type(types=types, rows=rows), main_repository(), CHANGES, labels)

    assert not result.passed
    [problem] = problems_of(result)
    assert f"typed card.select {MADE_UP} guides kritik, and `{TYPED_CANDIDATE}`" in problem
    assert says in problem
    assert "link" not in problem
    assert "What clears this is held-out cases of that type in the golden set and a new report" in problem


def test_each_type_is_said_to_have_no_case_or_only_dev_ones() -> None:
    text = typed_head(guidance("answers", "kritik", "link"))[TEXT_FILE]

    result = gate(head_with_type(types=NO_KRITIK, **{TEXT_FILE: text}), main_repository(), CHANGES)

    [problem] = problems_of(result)
    assert f"card.select {MADE_UP} guides answers, kritik" in problem
    assert "answers has only dev ones" in problem and "kritik has no scored case at all" in problem


def test_the_split_file_and_not_the_report_says_which_case_is_held_out() -> None:
    rows = tuple(card | {"split": "held-out"} for card in ROWS)

    result = gate(head_with_type(types=DEV_KRITIK, rows=rows), main_repository(), CHANGES)

    assert not result.passed
    assert "kritik has only dev ones" in result.summary


@pytest.mark.parametrize("changed", UNMOVED, ids=["nothing-moved", "unrelated"])
def test_a_typed_pin_already_on_main_needs_the_held_out_case_too(changed: list[str]) -> None:
    head = head_with_type(types=DEV_KRITIK)

    result = gate(head, head, changed)

    assert not result.passed
    assert "kritik has only dev ones" in result.summary


def test_the_summary_counts_the_held_out_cases_the_rule_asks_for() -> None:
    result = gate(head_with_type(), main_repository(), CHANGES)

    assert result.passed, result.summary
    typed = " ".join(result.summary.partition("#### Cuts with a type")[2].split())
    assert "Scored held-out cases, of which a typed version needs one of each type it guides" in typed
    assert ": kritik 1, link 1." in typed
    assert "Only dev ones: answers." in typed


def test_card_select_1_4_0_has_a_held_out_golden_case_of_each_of_its_five_types() -> None:
    """The committed set and version. Were a type's last held-out card retired, 1.4.0 could not be pinned."""

    def cases(path: str) -> dict[str, Any]:
        return json.loads((REPO_ROOT / path).read_text(encoding="utf-8"))["cases"]

    split, types = cases(ce.SPLIT_FILE), cases(ce.CARD_TYPES_FILE)
    held_out = {types[case]["card_type"] for case, name in split.items() if name == "held-out"}
    text = Path(REPO_ROOT / "prompts/card/select@1.4.0.md").read_text(encoding="utf-8")
    guided = ce.guided_types(text)

    assert len(guided) == 5
    assert guided <= held_out
