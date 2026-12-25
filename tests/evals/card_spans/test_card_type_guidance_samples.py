"""The oracle experiment's runs over the invented corpus, offline (v1-e09-t17).

card.select 1.4.0 reads the card's type. In the experiment the type is the coach's, from the card types
file, never guessed (the spec's forbidden list), and a version that reads no type is given none: the
baseline, 1.2.0, cuts exactly as dev does. Every card is recorded three times per arm, each sample into
its own cassette root, because a cassette's key is the call and three samples of one card are one call.
A sample's report and detail are named `<name>__sample-<N>` (the PM's ruling Q4 A), so the paired
comparison sees three reports per arm, and it refuses an arm holding two reports of one name, which it
would otherwise read as one sample.
"""

from __future__ import annotations

import dataclasses
import json
import shutil
import sys
from collections.abc import Callable, Coroutine
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.card_spans.card_types import read_card_types
from tests.evals.card_spans.corpus import read_corpus
from tests.evals.card_spans.golden_set import golden_set_digest
from tests.evals.card_spans.invented_corpus import (
    LD_CARD,
    PF_CARD,
    REPO_ROOT,
    InventedWorld,
    build_invented_world,
    record_versions,
)

from debate_core.application import card_selection
from debate_core.evidence.card_types import CardType

if str(REPO_ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))

import compare_card_span_reports as comparison  # noqa: E402
import run_card_span_eval as harness  # noqa: E402

GUIDED: Final = ("1.4.0", "1.1.0")
UNGUIDED: Final = ("1.2.0", "1.1.0")
BOTH_DEV: Final = {"ld-901": "dev", "pf-901": "dev"}
TYPES: Final = {"ld-901": "link", "pf-901": "impact"}
PINNED: Final = ("1.1.0", "1.1.0")
GUIDED_STEM: Final = "card.select-1.4.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"
UNGUIDED_STEM: Final = "card.select-1.2.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev"
PINNED_STEM: Final = "card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6"
"""Samples are named the same whatever the version: their tests run on 1.2.0, the baseline arm's."""


def _options(versions: tuple[str, str], *extra: str) -> tuple[str, ...]:
    return ("--select-version", versions[0], "--markup-version", versions[1], *extra)


def _world(root: Path, versions: tuple[str, str] = GUIDED, *, confirmed: bool = True) -> InventedWorld:
    return build_invented_world(
        root, (LD_CARD, PF_CARD), BOTH_DEV, versions=versions, card_types=TYPES, confirmed=confirmed
    )


type Seen = dict[str, CardType | None]


def _spy_on_selection(monkeypatch: pytest.MonkeyPatch) -> Seen:
    """The type each research need's card.select call was given, by need; installed after the world is
    recorded, so only the harness's own calls are seen."""
    seen: Seen = {}
    original: Callable[..., Coroutine[Any, Any, Any]] = card_selection.CardSelector.select

    async def select(
        self: card_selection.CardSelector, loaded: Any, research_need: str, card_type: CardType | None = None
    ) -> Any:
        seen[research_need] = card_type
        return await original(self, loaded, research_need, card_type)

    monkeypatch.setattr(card_selection.CardSelector, "select", select)
    return seen


# --------------------------------------------------------------------------------------------
# The coach's type, given to a version that reads one
# --------------------------------------------------------------------------------------------


def test_a_guided_version_is_given_each_card_s_coach_type(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    world = _world(tmp_path)
    seen = _spy_on_selection(monkeypatch)

    assert harness.main(world.cli_arguments(*_options(GUIDED))) == 0

    assert seen == {LD_CARD.need: CardType.LINK, PF_CARD.need: CardType.IMPACT}
    assert (world.reports / f"{GUIDED_STEM}.json").is_file()


def test_a_version_that_reads_no_type_is_given_none(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    world = _world(tmp_path, UNGUIDED)
    seen = _spy_on_selection(monkeypatch)

    assert harness.main(world.cli_arguments(*_options(UNGUIDED))) == 0

    assert seen == {LD_CARD.need: None, PF_CARD.need: None}


def test_a_guided_version_is_cut_with_no_type_when_told_to_and_its_report_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What the promotion gate asks of an untyped pin on a version that reads types (v1-e09-t34): the text an
    untyped cut sends, in a report of its own beside the typed one, which it does not write over."""
    world = _world(tmp_path)
    assert harness.main(world.cli_arguments(*_options(GUIDED))) == 0
    typed = world.reports / f"{GUIDED_STEM}.json"
    typed_bytes = typed.read_bytes()
    root = record_versions(dataclasses.replace(world, card_types={}), tmp_path / "no-types", GUIDED)
    seen = _spy_on_selection(monkeypatch)

    options = ("--cassettes", str(root), "--no-card-types")
    assert harness.main(world.cli_arguments(*_options(GUIDED, *options))) == 0

    assert seen == {LD_CARD.need: None, PF_CARD.need: None}
    untyped = world.reports / f"{GUIDED_STEM}__no-types.json"
    assert json.loads(untyped.read_text(encoding="utf-8"))["run"]["card_types"] == "none"
    assert "card_types" not in json.loads(typed_bytes)["run"]
    assert typed.read_bytes() == typed_bytes
    as_recorded = ("--as-recorded", str(untyped), "--cassettes", str(root))
    assert harness.main(world.cli_arguments(*as_recorded)) == 0
    assert harness.main(world.cli_arguments(*_options(UNGUIDED, "--no-card-types"))) == 2


def test_a_guided_run_replays_only_the_type_it_was_recorded_with(tmp_path: Path) -> None:
    """The type is part of the call: cassettes recorded with the coach's types do not answer others."""
    world = _world(tmp_path)
    swapped = {"ld-901": "impact", "pf-901": "link"}
    assert world.card_types_file is not None
    world.card_types_file.write_text(
        json.dumps(
            {
                "format": "card-span-card-types/1",
                "cases": {
                    case_id: {"card_type": kind, "confirmed": True} for case_id, kind in swapped.items()
                },
            }
        ),
        encoding="utf-8",
    )

    assert harness.main(world.cli_arguments(*_options(GUIDED))) == 2
    assert not world.reports.exists()


def test_a_guided_run_refuses_a_type_the_coach_has_not_confirmed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, confirmed=False)

    assert harness.main(world.cli_arguments(*_options(GUIDED))) == 2

    error = capsys.readouterr().err
    assert "not confirmed" in error
    assert "ld-901" in error
    assert "pf-901" in error
    assert not world.reports.exists()


def test_a_guided_run_refuses_a_card_types_file_that_does_not_cover_the_corpus(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path)
    assert world.card_types_file is not None
    document = json.loads(world.card_types_file.read_text(encoding="utf-8"))
    del document["cases"]["pf-901"]
    world.card_types_file.write_text(json.dumps(document), encoding="utf-8")

    assert harness.main(world.cli_arguments(*_options(GUIDED))) == 2

    assert "pf-901" in capsys.readouterr().err
    assert not world.reports.exists()


def test_a_version_that_reads_no_type_reads_the_file_for_its_golden_set_alone(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The baseline cuts as dev does, on types no coach has confirmed too; but its report names the golden
    set, which the types are part of, so a file that cannot be read stops the run (v1-e09-t18)."""
    world = _world(tmp_path, UNGUIDED, confirmed=False)
    assert world.card_types_file is not None
    assert harness.main(world.cli_arguments(*_options(UNGUIDED))) == 0
    digest = golden_set_digest(read_corpus(world.fixtures), read_card_types(world.card_types_file))
    report = json.loads((world.reports / f"{UNGUIDED_STEM}.json").read_text(encoding="utf-8"))
    assert report["run"]["golden_set"] == digest
    capsys.readouterr()

    world.card_types_file.write_text("not a card types file", encoding="utf-8")

    assert harness.main(world.cli_arguments(*_options(UNGUIDED))) == 2
    assert "card types file" in capsys.readouterr().err


# --------------------------------------------------------------------------------------------
# Samples
# --------------------------------------------------------------------------------------------


def test_a_sample_s_report_and_detail_are_named_for_it_and_its_run_records_it(tmp_path: Path) -> None:
    world = _world(tmp_path, UNGUIDED)

    assert harness.main(world.cli_arguments(*_options(UNGUIDED, "--sample", "2"))) == 0

    stem = f"{UNGUIDED_STEM}__sample-2"
    assert sorted(path.name for path in world.reports.iterdir()) == [f"{stem}.json", f"{stem}.md"]
    assert (world.detail / stem / "detail.json").is_file()
    report = json.loads((world.reports / f"{stem}.json").read_text(encoding="utf-8"))
    assert report["run"]["sample"] == 2


def test_a_run_that_is_not_a_sample_has_no_sample_in_its_name_or_run(tmp_path: Path) -> None:
    world = _world(tmp_path, UNGUIDED)

    assert harness.main(world.cli_arguments(*_options(UNGUIDED))) == 0

    report = json.loads((world.reports / f"{UNGUIDED_STEM}.json").read_text(encoding="utf-8"))
    assert "sample" not in report["run"]


@pytest.mark.parametrize("number", ["0", "-1"])
def test_a_sample_is_numbered_from_one(
    tmp_path: Path, number: str, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, UNGUIDED)

    assert harness.main(world.cli_arguments(*_options(UNGUIDED, "--sample", number))) == 2

    assert "--sample" in capsys.readouterr().err
    assert not world.reports.exists()


def test_each_sample_replays_from_its_own_root_against_its_own_recording(tmp_path: Path) -> None:
    """Three samples, three cassette roots: each replay finds its own recording by its sample's name."""
    world = _world(tmp_path, UNGUIDED)
    for number in (1, 2, 3):
        root = record_versions(world, tmp_path / f"sample-{number}", UNGUIDED)
        options = _options(UNGUIDED, "--cassettes", str(root), "--sample", str(number))
        recorded = world.detail / f"{UNGUIDED_STEM}__sample-{number}" / "record-report.json"
        recorded.parent.mkdir(parents=True, exist_ok=True)
        assert harness.main(world.cli_arguments(*options)) == 0
        shutil.copyfile(world.reports / f"{UNGUIDED_STEM}__sample-{number}.json", recorded)

        assert harness.main(world.cli_arguments(*options)) == 0

    assert sorted(path.name for path in world.reports.glob("*.json")) == [
        f"{UNGUIDED_STEM}__sample-{number}.json" for number in (1, 2, 3)
    ]


def test_a_sample_s_report_replays_as_recorded_under_its_own_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = _world(tmp_path, UNGUIDED)
    assert harness.main(world.cli_arguments(*_options(UNGUIDED, "--sample", "3"))) == 0
    stem = f"{UNGUIDED_STEM}__sample-3"
    report = world.reports / f"{stem}.json"
    shutil.rmtree(world.detail)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0

    assert f"{stem}: this replay reproduces {report}" in capsys.readouterr().out
    assert sorted(path.name for path in world.detail.iterdir()) == [stem], "the detail of sample 3, by name"
    assert harness.main(world.cli_arguments("--as-recorded", str(report), "--sample", "1")) == 2


# --------------------------------------------------------------------------------------------
# Both arms record on today's answer schemas (Day 1 on the synced code, 2026-12-17)
# --------------------------------------------------------------------------------------------

SELECTION_SCHEMA: Final = "d2012ad0437ec219d840e5c1c2ffb3ec80d5c2080f0b988329151ee670498a2d"
"""`CardSelection`'s schema as a repair carries it (v1-e09-t23's cassette table): 1.4.0's is 1.2.0's."""
MARKUP_SCHEMA_SINCE_T13: Final = "cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007"
"""`MarkupSuggestion`'s schema as a repair carries it since v1-e09-t13 (v1-e09-t23's cassette table)."""


def test_both_arms_repairs_carry_the_answer_schemas_this_checkout_s_repairs_carry() -> None:
    """The guided arm's card.select 1.4.0 adds a variable, not a schema: its repairs carry 1.2.0's."""
    assert harness.checkout_repair_schema("card.select", GUIDED[0]) == SELECTION_SCHEMA
    assert harness.checkout_repair_schema("card.select", UNGUIDED[0]) == SELECTION_SCHEMA
    assert harness.checkout_repair_schema("card.markup", GUIDED[1]) == MARKUP_SCHEMA_SINCE_T13


@pytest.mark.parametrize(("versions", "stem"), [(GUIDED, GUIDED_STEM), (UNGUIDED, UNGUIDED_STEM)])
def test_a_sample_of_either_arm_that_repaired_both_prompts_is_pinned_as_reproducing(
    tmp_path: Path, versions: tuple[str, str], stem: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """A sample recorded on the synced code is what v1-e09-t23's pin lists as reproducing: its report
    names today's schemas for both prompts' repairs, and it replays as recorded from this checkout."""
    repaired = dataclasses.replace(PF_CARD, repair_selection=True, repair_markup=True)
    world = build_invented_world(tmp_path, (LD_CARD, repaired), BOTH_DEV, versions=versions, card_types=TYPES)
    assert harness.main(world.cli_arguments(*_options(versions, "--sample", "1"))) == 0
    report = world.reports / f"{stem}__sample-1.json"
    document = json.loads(report.read_text(encoding="utf-8"))
    assert document["totals"]["repairs"] == 2
    assert document["run"]["repair_schemas"] == {
        "card.markup": MARKUP_SCHEMA_SINCE_T13,
        "card.select": SELECTION_SCHEMA,
    }
    assert harness.replay_state(harness.recorded_replay(report)) is harness.ReplayState.REPRODUCES
    shutil.rmtree(world.detail)
    capsys.readouterr()

    assert harness.main(world.cli_arguments("--as-recorded", str(report))) == 0
    assert f"{stem}__sample-1: this replay reproduces {report}" in capsys.readouterr().out


# --------------------------------------------------------------------------------------------
# The paired comparison's arms
# --------------------------------------------------------------------------------------------


def _two_sample_arms(tmp_path: Path) -> tuple[InventedWorld, list[Path], list[Path]]:
    world = _world(tmp_path, UNGUIDED)
    baseline = []
    for number in (1, 2):
        assert (
            harness.main(world.cli_arguments(*_options(UNGUIDED, "--split", "all", "--sample", str(number))))
            == 0
        )
        baseline.append(world.reports / f"{UNGUIDED_STEM.removesuffix('__dev')}__sample-{number}.json")
    root = record_versions(world, tmp_path / "pinned", PINNED)
    candidate = []
    for number in (1, 2):
        options = _options(PINNED, "--cassettes", str(root), "--split", "all", "--sample", str(number))
        assert harness.main(world.cli_arguments(*options)) == 0
        candidate.append(world.reports / f"{PINNED_STEM}__sample-{number}.json")
    return world, baseline, candidate


def test_an_arm_of_differently_named_samples_is_compared_sample_by_sample(tmp_path: Path) -> None:
    world, baseline, candidate = _two_sample_arms(tmp_path)
    assert world.card_types_file is not None

    result = comparison.compare_reports(
        baseline, candidate, fixtures=world.fixtures, card_types=world.card_types_file
    )

    selection = result["paired"]["selection_f1"]
    assert selection["cards"] == 2
    assert tuple(selection["baseline_samples"]) == (2, 2)
    assert tuple(selection["candidate_samples"]) == (2, 2)


def test_an_arm_holding_two_reports_of_one_name_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Two samples copied out under one name would be read as one: the comparison refuses the arm."""
    world, baseline, candidate = _two_sample_arms(tmp_path)
    assert world.card_types_file is not None
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    same_name = elsewhere / candidate[0].name
    shutil.copyfile(candidate[1], same_name)

    arguments = [
        *("--baseline", str(baseline[0]), "--baseline", str(baseline[1])),
        *("--candidate", str(candidate[0]), "--candidate", str(same_name)),
        *("--fixtures", str(world.fixtures), "--card-types", str(world.card_types_file)),
    ]
    assert comparison.main(arguments) == 2

    error = capsys.readouterr().err
    assert "candidate" in error
    assert candidate[0].name in error
