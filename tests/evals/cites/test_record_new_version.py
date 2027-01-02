"""The recording of a new `cite.choose` version stops before it spends, and says what the rule says
(v1-e09-t103). Every card, name and answer is invented and the model command is a small script, so nothing
is called."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from tests.evals.cites import record_new_version as recording
from tests.evals.cites.comparison import no_worse_verdict
from tests.evals.cites.hand_reports import BASE, baseline, report, row

THURSDAY = datetime(2027, 1, 7, 18, tzinfo=UTC)
STILL_WEDNESDAY_IN_CHICAGO = datetime(2027, 1, 7, 4, tzinfo=UTC)
ANSWER = {
    "response": {
        "route": {"model_id": "anthropic.claude-haiku-4-5-20251001-v1:0"},
        "usage": {"input_tokens": 2400, "output_tokens": 150},
    }
}


@pytest.mark.parametrize(
    ("changed", "failures"),
    [
        pytest.param({}, [], id="nothing changes"),
        pytest.param({"quals": 1.0}, [], id="one card's credentials gain"),
        pytest.param(
            {"quals": 0.0}, ["(a) the quals score falls by 0.167"], id="one card's credentials fall"
        ),
        pytest.param({"title": 0.73}, [], id="another field falls within the allowance"),
        pytest.param({"title": 0.7}, ["(b) title falls by 0.025, more than 0.02"], id="another field falls"),
        pytest.param({"integrity": 1}, ["(c) quals_unstated is 1 on the candidate, not 0"], id="integrity"),
    ],
)
def test_the_no_worse_rule_asks_for_no_fall_and_no_rise(changed: dict[str, Any], failures: list[str]) -> None:
    before = {**BASE, "quals": 0.5}

    def scored(unstated: int = 0, **first: float) -> dict[str, Any]:
        cards = [row("ld-901", "dev", {**before, **first}, quals_present=True, quals_unstated=unstated)]
        cards += [row(name, "dev", before, quals_present=True) for name in ("pf-901", "pf-903")]
        return report("one", [*cards, row("pf-902", "dev", {**before, "quals": None})])

    unstated = changed.pop("integrity", 0)
    assert list(no_worse_verdict(scored(), scored(unstated, **changed)).failures) == failures


@dataclass
class InventedSet:
    """Two cards with no answer at the new version until the command records one each."""

    folder: Path
    name: str = "golden"
    options: tuple[str, ...] = ()
    version: str = "1.2.0"
    cassettes: Path = field(init=False)

    def __post_init__(self) -> None:
        self.cassettes = self.folder

    def answers(self) -> set[Path]:
        return set(self.folder.iterdir())

    def replay(self) -> list[Any]:
        done = len(self.answers())
        return [
            SimpleNamespace(
                group=SimpleNamespace(case_ids=(case,)),
                resolution=SimpleNamespace(choice_code=None if number < done else "MISSING_FIXTURE_ERROR"),
            )
            for number, case in enumerate(("ld-901", "pf-901"))
        ]


@dataclass
class World:
    """One set, the committed report, and what the harness measures at each version."""

    folder: Path
    now: datetime = THURSDAY
    committed: dict[str, Any] = field(default_factory=baseline)
    at_start: dict[str, Any] = field(default_factory=baseline)
    new: dict[str, Any] = field(default_factory=baseline)
    web: dict[str, Any] = field(default_factory=lambda: _quals(0.6))
    said: str = "editor at Harbor News"

    def measure(self, arm: str, options: tuple[str, ...]) -> tuple[dict[str, Any], dict[str, Any]]:
        if "--web" in options:
            return (self.web if "--choose" in options else baseline()), {"cards": []}
        new = "1.2.0" in options
        cards = [
            {"case_ids": ["ld-901"], "cite": {"quals": self.said if new else None}, "raw": {"quals": None}}
        ]
        return (self.new if new else self.at_start), {"cards": cards}

    def run(self, *, records: int = 2, exit_code: int = 0, cap: str = "0.30") -> int:
        cassettes = self.folder / "cassettes"
        cassettes.mkdir(exist_ok=True)
        script = (
            f"import pathlib\nfolder = pathlib.Path({str(cassettes)!r})\n"
            f"start = len(list(folder.iterdir()))\nfor n in range(start, start + {records}):\n"
            f"    (folder / str(n)).write_text({json.dumps(ANSWER)!r})\nraise SystemExit({exit_code})"
        )
        one: Any = InventedSet(cassettes)
        return recording.main(
            ["1.2.0", "--max-cost", cap, "--to-read", str(self.folder / "read.md")],
            sets=[(one, self.committed)],
            command=(sys.executable, "-c", script),
            measure=self.measure,
            now=lambda: self.now,
        )

    @property
    def answers(self) -> int:
        return len(list((self.folder / "cassettes").iterdir()))


def _quals(score: float) -> dict[str, Any]:
    cards = [
        row(card["case_ids"][0], card["split"], {**BASE, "quals": score}, quals_present=True)
        for card in baseline()["cards"]
    ]
    return report("web", cards)


def _last(capsys: pytest.CaptureFixture[str]) -> str:
    return capsys.readouterr().out.splitlines()[-1]


def test_a_recording_says_its_calls_its_cost_and_which_credentials_to_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert World(tmp_path).run() == 0

    out = capsys.readouterr().out
    assert "editor at Harbor News" not in out
    assert out.splitlines()[-1].startswith("SUCCESS: 2 call(s), $0.0069; the counted lines pass; 1 card(s)")
    assert "ld-901" in (read := (tmp_path / "read.md").read_text()) and "editor at Harbor News" in read


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        pytest.param({"now": STILL_WEDNESDAY_IN_CHICAGO}, "Wednesday", id="a Wednesday"),
        pytest.param({"at_start": _quals(0.5)}, "starting figures", id="the code scores 1.1.0 differently"),
    ],
)
def test_nothing_is_asked_on_a_wednesday_or_from_another_starting_point(
    change: dict[str, Any], reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = World(tmp_path, **change)
    assert world.run() == recording.STOPPED
    said = _last(capsys)
    assert said.startswith("STOP: no call was made") and reason in said
    assert world.answers == 0


@pytest.mark.parametrize(
    ("change", "line"),
    [
        pytest.param(
            {"new": report("new", [{**card} for card in _quals(0.0)["cards"]]), "committed": _quals(0.5),
             "at_start": _quals(0.5)}, "golden (a)", id="the credentials fall"),
        pytest.param({"web": _quals(0.5)}, "web (e)", id="below the web's level"),
    ],
)  # fmt: skip
def test_a_miss_is_named_and_is_no_stop(
    change: dict[str, Any], line: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert World(tmp_path, **change).run() == 0
    said = _last(capsys)
    assert said.startswith("MISS: 2 call(s)") and line in said


@pytest.mark.parametrize(
    ("first", "reason"),
    [
        pytest.param(lambda world: world.run(records=1, exit_code=2), "exit code 2", id="the command fails"),
        pytest.param(lambda world: world.run(records=1), "still have no answer", id="one card is left"),
    ],
)
def test_after_a_stop_half_way_the_same_command_asks_only_what_is_left(
    first: Callable[[World], int], reason: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    world = World(tmp_path)
    assert first(world) == recording.STOPPED
    assert reason in _last(capsys) and world.answers == 1

    assert world.run(records=1) == 0
    assert "golden: 1 card(s) to ask" in capsys.readouterr().out
    assert world.run(records=0) == 0
    assert _last(capsys).startswith("SUCCESS: 0 call(s), $0.0000")


def test_a_spend_over_the_cap_stops(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert World(tmp_path).run(cap="0.005") == recording.STOPPED
    assert "over the cap" in _last(capsys)
