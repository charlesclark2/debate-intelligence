"""The operator's recording of changed cites stops on a surprise (v1-e09-t71). Every card and answer is
invented, and the model command is a small script, so nothing is called."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tests.evals.cites import record_changed_cites as recording

PRICED = "anthropic.claude-haiku-4-5-20251001-v1:0"


@dataclass
class InventedSet:
    """Two cards, `a` with an answer and `b` with none until the command records one."""

    folder: Path
    score: float = 1.0
    name: str = "golden"
    options: tuple[str, ...] = ()
    cassettes: Path = field(init=False)

    def __post_init__(self) -> None:
        self.cassettes = self.folder

    def answers(self) -> set[Path]:
        return set(self.folder.iterdir())

    def replay(self) -> list[Any]:
        return [
            _run("a", None, 1.0),
            _run("b", None if self.answers() else "MISSING_FIXTURE_ERROR", self.score),
        ]


def _run(case: str, code: str | None, score: float) -> Any:
    citation = SimpleNamespace(authors=SimpleNamespace(verified=True))
    return SimpleNamespace(
        group=SimpleNamespace(case_ids=(case,)),
        resolution=SimpleNamespace(choice_code=code, citation=citation),
        scores=SimpleNamespace(author=score),
    )


ANSWERED: dict[str, Any] = {"route": {"model_id": PRICED}}
REFUSED: dict[str, Any] = {"model_id": PRICED, "problems": []}


def record(
    folder: Path,
    *cases: str,
    score: float = 1.0,
    before: float | None = None,
    calls: int = 1,
    exit_code: int = 0,
    answered: Any = ANSWERED,
) -> int:
    answer = {"response": {**answered, "usage": {"input_tokens": 3000, "output_tokens": 400}}}
    script = (
        f"import pathlib\nfor n in range({calls}):\n"
        f"    pathlib.Path({str(folder)!r}, str(n)).write_text({json.dumps(answer)!r})\n"
        f"raise SystemExit({exit_code})"
    )
    one: Any = InventedSet(folder, score)
    report = folder.with_suffix(".json")
    cards = [] if before is None else [{"case_ids": ["b"], "scores": {"author": before}}]
    report.write_text(json.dumps({"cards": cards}))
    options = ["--max-cost", "0.10", "--before", str(report)]
    return recording.main([*cases, *options], sets=[one], command=(sys.executable, "-c", script))


@pytest.mark.parametrize("answered", [ANSWERED, REFUSED], ids=["an answer", "an answer refused"])
def test_a_recording_names_each_changed_case_its_calls_and_its_cost(
    answered: dict[str, Any], tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert record(tmp_path, "b", answered=answered) == 0

    said = capsys.readouterr().out.splitlines()
    assert "changed: b: author score 1.000, 1.000 before, verified" in said
    assert said[-1].startswith("SUCCESS: 1 call(s), $0.0055, ")
    assert said[-1].endswith("1 changed case(s): b")


@pytest.mark.parametrize(
    ("options", "reason", "answers"),
    [
        pytest.param({"cases": ("a",)}, "no call was made", 0, id="a card nobody named"),
        pytest.param({"exit_code": 2}, "ended with exit code 2", 1, id="the command fails"),
        pytest.param(
            {"calls": 3}, "made 3 calls for 1 card(s)", 3, id="more calls than a question and a repair"
        ),
        pytest.param({"calls": 0}, "still have no answer", 0, id="nothing recorded"),
        pytest.param({"score": 0.5}, "the author got worse on ['b']", 1, id="a card the last report lacks"),
        pytest.param(
            {"score": 0.5, "before": 2 / 3},
            "the author got worse on ['b']",
            1,
            id="a worse author than before",
        ),
    ],
)
def test_a_surprise_ends_in_one_line_that_says_stop(
    options: dict[str, Any], reason: str, answers: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert record(tmp_path, *options.pop("cases", ("b",)), **options) == recording.STOPPED

    last = capsys.readouterr().out.splitlines()[-1]
    assert last.startswith("STOP: ") and reason in last
    assert len(list(tmp_path.iterdir())) == answers


def test_an_author_that_scored_below_one_before_need_only_be_as_good(tmp_path: Path) -> None:
    assert record(tmp_path, "b", score=2 / 3, before=2 / 3) == 0
