"""The find test set's recorder over the real container, on virtual time, with nothing live (v1-e43-t01).

The seams are `test_find_command.py`'s: Crossref and Semantic Scholar over a scripted transport that notes
when each request is sent, and a scripted reading. The sentences here are invented.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.find_set import recorder as recorders
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.recorder import Recorder, refuse_to_start
from tests.evals.find_set.saved_search import Version, load_searches
from tests.evals.find_set.split import Sentence
from tests.evals.find_set.stopping import Stop

from debate_cli.commands import search as search_command
from debate_core.application.settings import load_settings
from debate_core.domain.discovery import ProviderOutcome
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.virtual_time import run_in_virtual_time

from . import test_search_command as search_tests
from .ceiling_spending_bedrock import live, usage_records
from .test_find_command import FOUR_QUERIES, FOUR_READING, MILITARY_AI, QUERIES, SENTENCE, find_into
from .test_find_command import finding as finding  # noqa: F401 - a fixture
from .test_find_command import paced as paced  # noqa: F401 - a fixture
from .test_search_command import PacedProviders, Seams, search
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import data_dir as data_dir  # noqa: F401 - a fixture
from .test_search_command import live_cutting as live_cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import record_find_searches as script  # noqa: E402

ONE: Final = Sentence(1, "LD", MILITARY_AI, False, SENTENCE)
TWO: Final = Sentence(2, "LD", MILITARY_AI, False, "Swarms of small drones make any truce harder to keep")
TUESDAY: Final = datetime(2026, 12, 30, 5, 59, tzinfo=UTC)
"""A minute before midnight in Chicago, on a Tuesday; already Wednesday in UTC."""


def thursday() -> datetime:
    """`test_search_command.py`'s clock, moved off the Wednesday it stands on."""
    return search_tests.virtual_clock() + timedelta(days=1)


@pytest.fixture(autouse=True)
def off_wednesday(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> None:
    install = PacedProviders.install

    def on_thursday(self: PacedProviders, its: Seams, patch: pytest.MonkeyPatch) -> None:
        install(self, its, patch)
        its.clock = thursday

    monkeypatch.setattr(PacedProviders, "install", on_thursday)
    seams.clock = thursday


@pytest.fixture
def folder(tmp_path: Path) -> PrivateFolder:
    return PrivateFolder(tmp_path / "find-test-set")


def recorder(folder: PrivateFolder, said: list[str], **changed: Any) -> Recorder:
    given: dict[str, Any] = {
        "run": run_in_virtual_time,
        "now": thursday,
        "environ": {},
        "say": said.append,
        **changed,
    }
    settings = given.pop("settings", None) or load_settings()
    return Recorder(folder, REPO_ROOT, settings, **given)


# ------------------------------------------------------------------------------------------------
# The set measures what a find asks, and a find asks what it did (condition A)
# ------------------------------------------------------------------------------------------------


def test_find_and_auto_cut_ask_the_calls_they_did_and_the_recorder_asks_a_finds(
    paced: PacedProviders,
    finding: Seams,
    folder: PrivateFolder,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Written by hand, from each source's pace: Crossref is asked one query a second and Semantic Scholar
    one every 1.1 s, a find its reading's four and `search --auto-cut` the coach's seven link templates."""
    monkeypatch.setattr(search_command, "_run", run_in_virtual_time)

    def at_their_paces(queries: Sequence[str]) -> list[tuple[str, str, float]]:
        paces = (("crossref", 1.0), ("semantic_scholar", 1.1))
        return [(name, query, round(pace * i, 6)) for name, pace in paces for i, query in enumerate(queries)]

    def asked() -> list[tuple[str, str, float]]:
        sent, paced.sent = [(name, query, round(at, 6)) for name, query, at in paced.sent], []
        return sorted(sent, key=lambda one: (one[0], one[2]))

    needs = ("--argument", "politics-da", "--need", "link", "--providers", "crossref,semantic_scholar")
    search("health insurance", *needs, "--auto-cut", "1", "--output", str(tmp_path / "cut.docx"))
    assert asked() == at_their_paces(search_tests.POLITICS_LINK_QUERIES)
    find_into(tmp_path / "find.docx")
    a_find = asked()
    assert a_find == at_their_paces(FOUR_QUERIES)

    finding.router = ScriptedModelRouter([FOUR_READING])
    recorder(folder, []).record([ONE], commit="c")
    assert asked() == a_find


# ------------------------------------------------------------------------------------------------
# Failed calls asked again (ruling 3)
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("asked_for", "waited"), [("2", 5.0), ("20", 20.0), ("600", 60.0)])
def test_a_failed_call_is_asked_again_after_the_wait_the_source_asked_for_up_to_a_minute(
    paced: PacedProviders, folder: PrivateFolder, asked_for: str, waited: float
) -> None:
    """Crossref refuses its first request at 0.25 s and asks for a wait. The recorder's first further try
    comes five seconds after the search ended, or when the wait is over, or a minute later at most."""
    paced.crossref_statuses, paced.retry_after = [429], asked_for
    waits: list[float] = []

    async def noted(seconds: float) -> None:
        waits.append(seconds)
        await recorders.asyncio.sleep(seconds)

    recorder(folder, [], sleep=noted).record([ONE], commit="c")

    [saved] = load_searches(folder, [1])
    crossref = [one for one in saved.statuses if one.provider == "crossref"]
    assert crossref[0].outcome is ProviderOutcome.RATE_LIMITED
    if asked_for == "20":
        ended = max(at for _, _, at in paced.sent if at < 10) + paced.answer_seconds
        assert waits[0] == pytest.approx(20.25 - ended, abs=0.01)
    else:
        assert waits[0] == waited
    assert max(waits) <= 60.0
    if asked_for == "600":
        assert saved.missing() == {"crossref": 4}, "held past three tries: never sent, and named"
        assert len(paced.times("crossref")) == 1
    else:
        assert saved.missing() == {}
        assert [one.outcome for one in saved.answers(Version.COMPLETED)] == [ProviderOutcome.OK] * 8


def test_a_sentence_openalex_never_answered_is_not_saved_and_its_reading_is_not_paid_for_twice(
    finding: Seams, folder: PrivateFolder
) -> None:
    """OpenAlex is asked its two queries in one call, and asked again the same way. The third refusal opens
    its breaker, which this test's clock never closes, so the last further try sends nothing."""
    said: list[str] = []
    finding.providers.openalex_status = 503

    assert recorder(folder, said).record([ONE], commit="c") == [1]
    assert finding.providers.openalex_queries() == [search_tests.joined(*QUERIES)] * 3
    assert said == ["sentence 1: openalex did not answer; not saved, run again"]
    assert folder.names("searches/*") == []

    finding.providers.openalex_status = 200
    assert recorder(folder, said).record([ONE], commit="c") == [], "the reading was scripted once only"
    assert folder.names("searches/*") == ["searches/01.json"]


# ------------------------------------------------------------------------------------------------
# What it spends, and when it refuses (rulings 1 and 3, the blocks)
# ------------------------------------------------------------------------------------------------


def test_the_set_never_costs_more_than_its_limit_however_often_the_block_is_pasted(
    live_cutting: Seams, folder: PrivateFolder, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The model router the container builds, live, over the stand-in whose every call costs its ceiling."""
    monkeypatch.setattr(recorders, "NEEDED_SOURCE", "nobody")
    settings = live()(load_settings())
    live_cutting.live_models = lambda given: given  # so the recorder's own limit is the one that holds
    said: list[str] = []
    recorder(folder, said, settings=settings).record([ONE], commit="c")
    [reading] = usage_records(tmp_path / "data")
    cost = reading["estimated_cost_usd"]

    with pytest.raises(Stop, match=r"did not read sentence 2 \(BUDGET_EXCEEDED_ERROR\)"):
        recorder(folder, said, settings=settings, max_usd=cost * 1.5).record([ONE, TWO], commit="c")
    with pytest.raises(Stop, match="has spent its"):
        recorder(folder, said, settings=settings, max_usd=cost).record([ONE, TWO], commit="c")
    assert usage_records(tmp_path / "data") == [reading], "nothing more was paid for"
    assert folder.names("searches/*") == ["searches/01.json"]

    with pytest.raises(Stop, match=r"at most \$0.25"):
        recorder(folder, said, settings=settings, max_usd=0.26).record([ONE], commit="c")
    folder.write_json("pool.json", {})
    with pytest.raises(Stop, match="nothing is searched again"):
        recorder(folder, said).record([ONE, TWO], commit="c")


@pytest.mark.parametrize(
    ("now", "environ", "said"),
    [
        (TUESDAY.replace(hour=6, minute=0), {}, "Wednesday in Chicago"),
        (TUESDAY, {"DEBATE_ENV": "zqvalue"}, "unset DEBATE_ENV first"),
    ],
)
def test_a_recording_refuses_a_wednesday_in_chicago_and_any_debate_variable(
    now: datetime, environ: dict[str, str], said: str
) -> None:
    refuse_to_start(TUESDAY, {"PATH": "/bin"})
    with pytest.raises(Stop, match=said) as refused:
        refuse_to_start(now, environ)
    assert "zqvalue" not in str(refused.value)


def test_the_script_searches_nothing_before_the_split_is_committed_and_the_sentences_are_its_own(
    folder: PrivateFolder,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from tests.evals.find_set import split
    from tests.evals.find_set.invented_set import sentences_file

    for name in [name for name in recorders.os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    repository = tmp_path / "repository"
    (repository / "tests/evals/find_set").mkdir(parents=True)
    monkeypatch.setattr(script, "REPO_ROOT", repository)
    monkeypatch.setattr(script, "refuse_to_start", lambda *_: None)
    asked: list[object] = []
    monkeypatch.setattr(script, "Recorder", lambda *_, **__: asked.append(1))

    def git(*arguments: str) -> None:
        someone = ("-c", "user.name=t", "-c", "user.email=t@example.test")
        subprocess.run(["git", "-C", str(repository), *someone, *arguments], check=True, capture_output=True)

    def refusal() -> str:
        assert script.main(["--set", str(folder.path)]) == 2
        return capsys.readouterr().err

    folder.write_bytes("sentences.json", sentences_file(15))
    folder.write_bytes("random-value", b"s" * 32)
    git("init", "-q")
    written = split.split_document(split.read_sentences(sentences_file(15)), b"s" * 32)
    (repository / split.SPLIT_PATH).write_text(split.json.dumps(written))
    assert "split.json is not committed" in refusal()
    git("add", "-A")
    git("commit", "-qm", "split")
    (repository / split.SPLIT_PATH).write_text(split.json.dumps(written) + "\n")
    assert "is not the committed copy" in refusal()
    git("checkout", "--", ".")
    folder.write_bytes("sentences.json", sentences_file(15, sentence="Zqsentence, another one"))
    said = refusal()
    assert "not the committed ones: 4" in said and "zqsentence" not in said.casefold()
    assert asked == []
