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
from unittest.mock import MagicMock

import pytest
from tests.evals.find_set import recorder as recorders
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.recorder import Recorder, refuse_to_start
from tests.evals.find_set.saved_search import Version, load_searches, search_name
from tests.evals.find_set.split import Sentence
from tests.evals.find_set.stopping import Stop

from debate_cli.commands import search as search_command
from debate_core.application.settings import load_settings
from debate_core.application.skipped_queries import NOT_ASKED_REASON, SkipReason
from debate_core.domain.discovery import ProviderOutcome
from debate_core.integrations.discovery import semantic_scholar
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
    """Written by hand, from each source's pace since v1-e43-t12: Crossref is asked one query a second and
    Semantic Scholar one every 2 s, a find its reading's four and `search --auto-cut` the coach's seven link
    templates."""
    monkeypatch.setattr(search_command, "_run", run_in_virtual_time)

    def at_their_paces(queries: Sequence[str]) -> list[tuple[str, str, float]]:
        paces = (("crossref", 1.0), ("semantic_scholar", 2.0))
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


@pytest.mark.parametrize(
    ("asked_for", "statuses", "waited"),
    [("2", [429, 200, 200, 200, 429], 5.0), ("20", [429], 20.0), ("600", [429], 60.0)],
)
def test_a_failed_call_is_asked_again_after_the_wait_the_source_asked_for_up_to_a_minute(
    paced: PacedProviders, folder: PrivateFolder, asked_for: str, statuses: list[int], waited: float
) -> None:
    """Crossref refuses its first request at 0.25 s and asks for a wait. A wait of 2 s leaves the search time
    for its own second try (v1-e43-t12), last in line and here refused too; a longer one leaves none. The
    recorder's first further try comes five seconds after the search ended, or when the wait is over, or a
    minute later at most."""
    paced.crossref_statuses, paced.retry_after = list(statuses), asked_for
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


@pytest.mark.parametrize(
    ("sent_later", "reason", "tries", "missing"),
    [
        (True, NOT_ASKED_REASON, [(None,)] * 4, {}),
        (False, NOT_ASKED_REASON, [(SkipReason.NOT_ASKED,) * 3] * 4, {"semantic_scholar": 4}),
        (False, "1 of 9 feeds did not answer", [], {}),
    ],
    ids=["then sent", "never sent", "answered in part"],
)
def test_a_call_never_sent_is_asked_again_and_named_and_an_answer_in_part_is_left(
    paced: PacedProviders,
    folder: PrivateFolder,
    monkeypatch: pytest.MonkeyPatch,
    sent_later: bool,
    reason: str,
    tries: list[tuple[SkipReason | None, ...]],
    missing: dict[str, int],
) -> None:
    """The adapter answers a call whose turn comes too late "ok", partial, with a reason. Every one of
    Semantic Scholar's calls in the search gets such an answer, and those of the recorder's further tries too
    unless they are `sent_later`."""
    provider = semantic_scholar.SemanticScholarProvider
    in_time = provider._send_within  # pyright: ignore[reportPrivateUsage]
    waits: list[float] = []

    def send_within(self: semantic_scholar.SemanticScholarProvider) -> float:
        return in_time(self) if sent_later and waits else -1.0

    async def noted(seconds: float) -> None:
        waits.append(seconds)  # the recorder waits first before a further try, so the search is over
        await recorders.asyncio.sleep(seconds)

    monkeypatch.setattr(provider, "_send_within", send_within)
    monkeypatch.setattr(semantic_scholar, "NOT_ASKED_REASON", reason)

    recorder(folder, [], sleep=noted).record([ONE], commit="c")

    [saved] = load_searches(folder, [1])
    assert {one.outcome for one in saved.statuses} == {ProviderOutcome.OK}
    assert ([one.tries for one in saved.asked_again], saved.missing()) == (tries, missing)


def test_a_later_paste_fills_what_is_missing_and_changes_nothing_else(
    paced: PacedProviders, finding: Seams, folder: PrivateFolder
) -> None:
    """The reading is scripted once, so a second model call would fail the test. Crossref fails once and
    answers when asked again, in the first paste; Semantic Scholar refuses until the last."""
    said: list[str] = []
    later = thursday() + timedelta(hours=3)

    def paste(**changed: Any) -> tuple[bytes, int]:
        """The saved file after one more paste, and how many requests the paste sent."""
        paced.sent = []
        assert recorder(folder, said, **changed).record([ONE], commit="c") == []
        return folder.read_bytes("searches/01.json") or b"", len(paced.sent)

    async def stopped(_: float) -> None:
        raise RuntimeError("stopped")

    paced.crossref_statuses, paced.semantic_scholar_statuses = [500], [429] * 99
    first, _ = paste()
    [ran] = load_searches(folder, [1])
    assert ran.missing() == {"semantic_scholar": 4}
    refused, sent = paste(now=lambda: later)
    assert sent > 0 and refused == first, "asked again, still refused: the file is as it was"

    paced.semantic_scholar_statuses = []
    with pytest.raises(ExceptionGroup):
        paste(sleep=stopped)
    assert folder.read_bytes("searches/01.json") == first
    folder.write_json("pool.json", {})
    with pytest.raises(Stop, match="nothing is searched again"):
        paste()
    assert paced.sent == [], "the page is built"
    (folder.path / "pool.json").unlink()

    filled, sent = paste(now=lambda: later)
    assert sent == 4 and paced.times("crossref") == [], "the missing calls alone"
    [now] = load_searches(folder, [1])
    assert now.missing() == {}
    before_the_new_answers = first.partition(b'"asked_again"')[0]
    assert len(before_the_new_answers) > 1000 and filled.startswith(before_the_new_answers)
    assert now.model_copy(update={"asked_again": ran.asked_again}) == ran
    assert now.asked_again[0] == ran.asked_again[0], "Crossref's answer, already there"
    assert {one.at for one in now.asked_again[1:]} == {later}, "when each new answer came"
    assert [len(one.tries) for one in now.asked_again] == [1, 4, 4, 4, 4], "the first paste's tries are kept"
    assert said[-1] == "sentence 1: 4 of 4 missing calls answered; calls still missing: none"

    assert paste() == (filled, 0), "nothing is missing, so nobody is asked"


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
    from tests.evals.find_set.invented_set import saved_search, sentences_file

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

    folder.write_bytes("sentences.json", sentences_file(15))
    for number in range(1, 16):
        saved = saved_search(number, still_missing=number == 7)
        folder.write_bytes(search_name(number), saved.model_dump_json().encode())
    monkeypatch.setattr(script, "Recorder", lambda *_, **__: MagicMock())
    monkeypatch.setattr(script, "load_settings", lambda **_: load_settings())
    monkeypatch.setenv(script.MODEL_MODE_VARIABLE, "")  # the script sets it, and this puts it back
    assert script.main(["--set", str(folder.path)]) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == [
        "calls still missing: crossref 1 of 15, openalex 0 of 15",
        "RECORDED: every sentence is saved",
    ]
