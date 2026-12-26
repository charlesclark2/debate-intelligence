"""The promotion gate refuses a report that did not measure what prod would run (v1-e09-t47).

* A typed `card.select` pin whose version guides a card type that no scored golden case of that pin's own
  report has. The types are read from the version's own text.
* A named card report made with the whole-sentence step where prod runs without it, or the other way round.

The `coach-approved` label clears neither, and neither is asked of main's baseline. The invented repository is
`test_compare_evals_golden_versions`'s on version 2 of its golden set, with a made-up `card.select` 9.0.0.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest
from tests.scripts import test_compare_evals_golden_versions as golden_versions
from tests.scripts.test_compare_evals import (
    CANDIDATE,
    CURRENT,
    REPO_ROOT,
    REPORTS,
    ce,
    gate,
    lock,
    manifest,
    summary_of,
)
from tests.scripts.test_compare_evals_typed_select import (
    TYPED_CANDIDATE,
    TYPED_DIGEST,
    typed_manifest,
)

from debate_core.application.card_selection import guided_card_types, takes_card_type
from debate_core.application.settings import load_settings
from debate_core.integrations.models.prompt_registry import PromptRegistry

MADE_UP = "9.0.0"
TEXT_FILE = f"prompts/card/select@{MADE_UP}.md"
CHANGES = [ce.PROMOTED_FILE, TYPED_CANDIDATE]
UNRELATED = ["docs/README.md"]
LABELS = [(), (ce.COACH_APPROVED_LABEL,)]
LABEL_IDS = ["no-label", "coach-approved"]
STEP_ON = "[models]\ncard_markup_whole_sentences = true\n"
STEP_OFF = "[models]\ncard_markup_whole_sentences = false\n"


HELD_OUT_SPLIT = json.dumps(
    {"cases": {"ld-901": "held-out", "pf-901": "held-out", "policy-901": "dev", "policy-902": "dev"}}
).encode()
"""Version 2's split here: a typed version needs a held-out case of each type it guides (v1-e09-t65)."""
HELD_OUT_VERSIONS = copy.deepcopy(golden_versions.VERSIONS)
HELD_OUT_VERSIONS["versions"]["2"]["split_digest"] = hashlib.sha256(HELD_OUT_SPLIT).hexdigest()


def on_version_2(**figures: Any) -> dict[str, Any]:
    return golden_versions.on_version_2(split_digest=hashlib.sha256(HELD_OUT_SPLIT).hexdigest(), **figures)


def on_2_already(**files: Any) -> dict[str, Any]:
    split = {ce.SPLIT_FILE: HELD_OUT_SPLIT, ce.GOLDEN_SETS_FILE: json.dumps(HELD_OUT_VERSIONS)}
    return golden_versions.on_2_already(**{CURRENT: on_version_2()} | split | files)


def guidance(*types: str) -> str:
    """A template's block for `types`, in the shape the committed versions have."""
    named = ", ".join(f'"{name}"' for name in types)
    return (
        f"{{% if card_type in ({named},) -%}}\nCard type: {{{{ card_type }}}}. "
        f'{{% if card_type == "{types[0]}" %}}First.{{% else %}}Another.{{% endif %}}\n\n{{% endif -%}}\n'
    )


def prompt_text(block: str, version: str = MADE_UP) -> str:
    """A whole prompt file, which the registry loads too."""
    return (
        f"---\nprompt_id: card.select\nversion: {version}\nstatus: released\n"
        "task_class: complex_reasoning\n"
        "output_schema: debate_core.evidence.selection_contract.CardSelection\nowner: invented\n"
        f"changelog:\n  - version: {version}\n    date: 2026-12-26\n    summary: Invented.\n---\n"
        f"Need: {{{{ research_need }}}}\n\n{block}Source:\n{{{{ numbered_snapshot }}}}\n"
    )


def row(*case_ids: str, refused: bool = False) -> dict[str, Any]:
    """One card as a report lists it; a refused one still has scores, all 0."""
    return {
        "case_ids": list(case_ids),
        "refused": ["MODEL_OUTPUT_INVALID"] if refused else [],
        "unsupported": [],
        "scores": {"selection_f1": 0.0 if refused else 0.5},
    }


ROWS = (row("ld-901"), row("pf-901"), row("policy-901", "policy-902"))
NO_KRITIK = {"ld-901": "link", "pf-901": "impact", "policy-901": "answers", "policy-902": "answers"}
ONE_KRITIK = NO_KRITIK | {"pf-901": "kritik"}


def released() -> str:
    document = json.loads(lock())
    versions = document["prompts"]["card.select"]
    versions[MADE_UP] = versions["1.0.0"] | {"body_sha256": TYPED_DIGEST}
    return json.dumps(document)


def typed_report(rows: tuple[dict[str, Any], ...] = ROWS, **run: Any) -> dict[str, Any]:
    report = on_version_2(select=MADE_UP, digests={("card.select", MADE_UP): TYPED_DIGEST})
    report["cards"] = list(rows)
    report["run"] |= run
    return report


def typed_head(
    block: str = guidance("link", "kritik"),
    types: dict[str, str] = NO_KRITIK,
    report: dict[str, Any] | None = None,
    **files: Any,
) -> dict[str, Any]:
    """A head that pins the made-up version for the cuts of a known type."""
    return on_2_already(
        **{
            ce.LOCK_FILE: released(),
            ce.PROMOTED_FILE: typed_manifest(MADE_UP, TYPED_CANDIDATE),
            ce.CARD_TYPES_FILE: {"cases": {case: {"card_type": name} for case, name in types.items()}},
            TEXT_FILE: prompt_text(block),
            TYPED_CANDIDATE: report or typed_report(),
        }
        | files
    )


def problems_of(result: Any) -> list[str]:
    """The rules the summary says failed, under its first heading."""
    failed = result.summary.partition("Failed:\n")[2].partition("\n\n")[0]
    return [line.removeprefix("* ") for line in failed.splitlines()]


# A card type nothing measured ------------------------------------------------------------------------


@pytest.mark.parametrize("labels", LABELS, ids=LABEL_IDS)
def test_a_typed_pin_that_guides_a_type_its_report_has_no_case_of_is_refused(labels: tuple[str, ...]) -> None:
    result = gate(typed_head(), on_2_already(), CHANGES, labels)

    assert not result.passed
    [problem] = problems_of(result)
    assert problem.startswith("Cuts with a type: ")
    assert f"card.select {MADE_UP} guides kritik, and `{TYPED_CANDIDATE}`" in problem
    assert "cases of that type in the golden set and a new report" in problem
    assert "a version that does not guide it" in problem
    assert "Verdict: **FAIL**." in result.summary.partition("#### Cuts with a type")[2]


def test_a_typed_pin_passes_once_every_type_it_guides_has_one_case_and_the_count_is_shown() -> None:
    result = gate(typed_head(types=ONE_KRITIK), on_2_already(), CHANGES)

    assert result.passed, result.summary
    assert "by card type: answers 2, kritik 1, link 1." in summary_of(result)


@pytest.mark.parametrize(
    ("types", "rows"),
    [
        (ONE_KRITIK, (ROWS[0], row("pf-901", refused=True), ROWS[2])),
        (ONE_KRITIK, (ROWS[0], {**row("pf-901"), "scores": {}}, ROWS[2])),
        (NO_KRITIK | {"ld-101": "kritik"}, (*ROWS, row("ld-101"))),
        (ONE_KRITIK, (ROWS[0], ROWS[2])),
    ],
    ids=["refused", "no-score", "a-card-of-the-separate-set", "only-the-untyped-report-scores-it"],
)
def test_what_does_not_count_as_a_case(types: dict[str, str], rows: tuple[dict[str, Any], ...]) -> None:
    head = typed_head(types=types, report=typed_report(rows))
    untyped = on_version_2()
    untyped["cards"] = list(ROWS)

    result = gate(head | {CURRENT: json.dumps(untyped)}, on_2_already(), CHANGES)

    assert not result.passed
    assert any(f"card.select {MADE_UP} guides kritik" in problem for problem in problems_of(result))


@pytest.mark.parametrize("changed", [["prompts/README.md"], UNRELATED], ids=["nothing-moved", "unrelated"])
def test_a_typed_pin_already_on_main_is_refused_all_the_same(changed: list[str]) -> None:
    result = gate(typed_head(), typed_head(), changed)

    assert not result.passed
    [problem] = problems_of(result)
    assert f"card.select {MADE_UP} guides kritik" in problem


@pytest.mark.parametrize(
    ("files", "named"),
    [
        ({TEXT_FILE: prompt_text("Card type: {{ card_type }}.\n")}, "types its text does not name"),
        (
            {TEXT_FILE: prompt_text('{% if card_type != "link" %}Guidance.{% endif %}\n')},
            'card_type != "link"',
        ),
        ({TEXT_FILE: prompt_text(guidance("link"), "9.1.0")}, "no file under `prompts/card`"),
    ],
    ids=["every-type", "a-test-it-cannot-read", "no-text-of-this-version"],
)
def test_a_typed_pin_whose_types_cannot_be_listed_is_refused(files: dict[str, Any], named: str) -> None:
    result = gate(typed_head(**files), on_2_already(), CHANGES)

    assert not result.passed
    [problem] = problems_of(result)
    assert MADE_UP in problem and named in problem


def test_a_repository_with_no_prompt_text_at_all_is_said_to_be_unchecked() -> None:
    """The earlier typed tests' invented repository has none, and those tests are not edited."""
    without_text = {path: text for path, text in typed_head().items() if path != TEXT_FILE}

    result = gate(without_text, on_2_already(), CHANGES)

    assert result.passed, result.summary
    assert "the card types the typed version guides were not checked" in summary_of(result)


# The same types as the selector -----------------------------------------------------------------------


def committed_typed_versions() -> list[tuple[str, Path]]:
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    return [
        (prompt.spec.version, prompt.path)
        for prompt in registry.prompts
        if prompt.spec.prompt_id == "card.select" and takes_card_type(prompt.spec.version)
    ]


@pytest.mark.parametrize(
    ("version", "path"),
    committed_typed_versions(),
    ids=[version for version, _ in committed_typed_versions()],
)
def test_the_gate_reads_the_types_the_selector_does_from_each_committed_version(
    version: str, path: Path
) -> None:
    """The script renders no template: it reads the text a second time, and this ties the two."""
    guided = guided_card_types(PromptRegistry.load(REPO_ROOT / "prompts"), version)

    assert ce.guided_types(path.read_text(encoding="utf-8")) == {str(name) for name in guided} != set()


@pytest.mark.parametrize(
    "block",
    [
        guidance("link", "kritik"),
        '{% if card_type == "kritik" %}{% if card_type in ("link", "kritik") %}Both.{% endif %}{% endif %}\n',
        '{% if card_type == "link" %}\n{% else %}{% endif %}\n',
        '{% if card_type == "link" %}A.{% elif card_type in ["impact"] %}B.{% else %}A.{% endif %}\n',
        "{# {% if card_type == \"kritik\" %} #}{%- if card_type == 'link' -%} A {%- endif -%}\n",
        "{% if card_type == \"link\" %}{{ 'x' }}{% endif %}"
        "{% if card_type == 'impact' %}{{ card_type }}{% endif %}\n",
    ],
    ids=["a-kritik-paragraph", "nested", "white-space", "same-text-as-none", "comments", "expressions"],
)
def test_the_gate_reads_the_types_the_selector_does_from_a_made_up_version(
    block: str, tmp_path: Path
) -> None:
    (tmp_path / "card").mkdir()
    text = prompt_text(block)
    (tmp_path / "card" / f"select@{MADE_UP}.md").write_text(text, encoding="utf-8")

    guided = guided_card_types(PromptRegistry.load(tmp_path), MADE_UP)

    assert ce.guided_types(text) == {str(name) for name in guided}


# The whole-sentence step -------------------------------------------------------------------------------


def candidate(**run: Any) -> dict[str, Any]:
    report = on_version_2(select="1.1.0")
    report["run"] |= run
    return report


def untyped_head(profile: str | None, **run: Any) -> dict[str, Any]:
    """A head that moves the untyped pin, its report's run holding `run`, with prod's profile at `profile`."""
    return on_2_already(
        **{
            ce.PROMOTED_FILE: manifest(select="1.1.0", report=CANDIDATE),
            CANDIDATE: candidate(**run),
            ce.PROD_PROFILE_FILE: profile,
        }
    )


@pytest.mark.parametrize("labels", LABELS, ids=LABEL_IDS)
@pytest.mark.parametrize(
    ("run", "profile", "made", "prod"),
    [
        ({"whole_sentences": True}, None, "true", "false"),
        ({"whole_sentences": True}, "[models]\nbudget_usd_daily = 7.0\n", "true", "false"),
        ({"whole_sentences": True}, STEP_OFF, "true", "false"),
        ({}, STEP_ON, "false", "true"),
        ({"whole_sentences": False}, STEP_ON, "false", "true"),
    ],
    ids=["no-profile", "not-in-the-profile", "off", "on-and-no-field", "on-and-false"],
)
def test_a_report_made_the_other_way_than_prod_cuts_is_refused(
    run: dict[str, Any], profile: str | None, made: str, prod: str, labels: tuple[str, ...]
) -> None:
    result = gate(untyped_head(profile, **run), on_2_already(), [ce.PROMOTED_FILE, CANDIDATE], labels)

    assert not result.passed
    [problem] = problems_of(result)
    assert f"`{CANDIDATE}`" in problem
    assert f"run.whole_sentences is {made}" in problem
    assert f"models.card_markup_whole_sentences is {prod}" in problem
    assert "Name a report made" in problem


@pytest.mark.parametrize(
    ("run", "profile"),
    [({}, None), ({}, STEP_OFF), ({"whole_sentences": False}, None), ({"whole_sentences": True}, STEP_ON)],
    ids=["neither", "off-and-no-field", "false", "both"],
)
def test_a_report_made_as_prod_cuts_passes(run: dict[str, Any], profile: str | None) -> None:
    result = gate(untyped_head(profile, **run), on_2_already(), [ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary


def test_the_typed_pin_s_report_is_held_to_it_too() -> None:
    head = typed_head(types=ONE_KRITIK, report=typed_report(whole_sentences=True))

    result = gate(head, on_2_already(), CHANGES)

    [problem] = problems_of(result)
    assert problem.startswith(f"Cuts with a type: `{TYPED_CANDIDATE}`")
    assert "run.whole_sentences is true" in problem


@pytest.mark.parametrize("changed", [["prompts/README.md"], UNRELATED, [ce.PROD_PROFILE_FILE]])
def test_the_setting_turned_on_alone_is_refused_whatever_else_the_diff_holds(changed: list[str]) -> None:
    result = gate(on_2_already(**{ce.PROD_PROFILE_FILE: STEP_ON}), on_2_already(), changed)

    assert not result.passed
    [problem] = problems_of(result)
    assert f"`{CURRENT}`" in problem and "models.card_markup_whole_sentences is true" in problem


def test_main_s_baseline_is_asked_neither() -> None:
    """main's reports are what they are: a head that names one made as prod cuts is not refused for them."""
    baseline = on_version_2()
    baseline["run"]["whole_sentences"] = True
    typed_main = typed_head(report=typed_report(whole_sentences=True)) | {CURRENT: json.dumps(baseline)}
    head = untyped_head(None)

    result = gate(head, typed_main, [ce.PROMOTED_FILE, CANDIDATE])

    assert result.passed, result.summary


def test_a_report_made_the_other_way_is_not_offered_or_listed_as_one_that_matches() -> None:
    other = f"{REPORTS}/other.json"
    unmatched = untyped_head(None) | {CANDIDATE: json.dumps(on_version_2())}

    listed = gate(
        untyped_head(None) | {other: json.dumps(candidate(whole_sentences=True))}, on_2_already(), CHANGES
    )
    offered = gate(unmatched | {other: json.dumps(candidate(whole_sentences=True))}, on_2_already(), CHANGES)

    assert listed.passed and other not in listed.summary
    assert not offered.passed and other not in offered.summary


@pytest.mark.parametrize(
    "profile",
    ['[models]\ncard_markup_whole_sentences = "yes"\n', "models = 1\n", "[models\n"],
    ids=["not-true-or-false", "no-models-table", "not-toml"],
)
def test_a_prod_profile_that_does_not_settle_the_step_is_refused(profile: str) -> None:
    result = gate(untyped_head(profile), on_2_already(), [ce.PROMOTED_FILE, CANDIDATE])

    assert not result.passed
    assert ce.PROD_PROFILE_FILE in result.summary


@pytest.mark.parametrize("committed", [True, False], ids=["the-committed-profile", "a-profile-without-it"])
def test_the_gate_reads_prod_s_setting_as_the_settings_resolve_it(
    committed: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The script holds the default a second time, because it cannot load the settings."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("HOME", str(tmp_path))
    text = (REPO_ROOT / ce.PROD_PROFILE_FILE).read_text(encoding="utf-8") if committed else ""
    (tmp_path / "prod.toml").write_text(text, encoding="utf-8")
    settings = load_settings(
        environment="prod",
        profile_dir=tmp_path,
        env_file=tmp_path / "no.env",
        overrides={"storage": {"data_dir": str(tmp_path / "data")}},
    )

    read = ce.prod_whole_sentences(ce.FilesInMemory({ce.PROD_PROFILE_FILE: text}))

    assert read is settings.models.card_markup_whole_sentences
