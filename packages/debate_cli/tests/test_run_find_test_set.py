"""`scripts/run_find_test_set.py` over the invented set and the real container, nothing live (v1-e43-t02).

The set is in a git repository of its own. Every sentence, title, link, snippet, outlet and query in it has a
marked word, and every command here is checked to print none, however it ends. The sites are made up, and so
are the models' answers; a sentence's number says how its articles and its answers go.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from pydantic import BaseModel
from tests.evals.find_set.find_run import NEEDED_TASKS, FindRun, Outcome, load_outcomes, pins_of
from tests.evals.find_set.hand_check import HandCheck
from tests.evals.find_set.invented_set import MARKS, saved_search, sentences_file
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.stopping import Stop
from tests.fixtures.card.every_page_router import EveryPageRouter
from tests.fixtures.http.cassettes import load_cassette

from debate_core.application.errors import ProviderUnavailable
from debate_core.application.find_stages import FindLine
from debate_core.application.settings import load_settings
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.integrations import bedrock
from debate_core.integrations.models.factory import RealRouterFactory
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.virtual_time import run_in_virtual_time

from . import test_search_command as search_tests
from .ceiling_spending_bedrock import SpendsItsCeiling, live, usage_records
from .test_search_command import Seams
from .test_search_command import cutting as cutting  # noqa: F401 - a fixture
from .test_search_command import seams as seams  # noqa: F401 - a fixture

REPO_ROOT: Final = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import find_test_set  # noqa: E402
import run_find_test_set as script  # noqa: E402

ORDER: Final = [1, 11, 4, 13, 5, 6, 7, 9, 10, 2, 12, 3, 14, 8, 15]
"""The tuning sentences and then the held-out ones, LD and Policy in turn, by hand from the 15's split."""
REFUSED, OFF_THE_SUBJECT, PAID_AFTER_TWO = 11, 4, 1
"""Every site refuses this sentence's articles; this one's support nothing; this one's first two are shut."""


def thursday() -> datetime:
    return search_tests.virtual_clock() + timedelta(days=1)


class Sites(httpx.AsyncBaseTransport):
    """Every site of the invented set. `asked` has the sentence each article was asked for."""

    def __init__(self) -> None:
        self.asked: list[int] = []
        self.unrecorded: list[str] = []
        self.offline = False

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if self.offline:
            raise httpx.ConnectError("zqlink is not reached", request=request)
        if request.url.path == "/robots.txt":
            return httpx.Response(404, request=request)
        number = int(request.url.path.split("/")[2])
        self.asked.append(number)
        if number == REFUSED or (number == PAID_AFTER_TWO and self.asked.count(number) < 3):
            return httpx.Response(403 if number == REFUSED else 402, request=request)
        page = load_cassette("news-article").page
        assert page is not None
        return httpx.Response(200, headers={"content-type": "text/html"}, content=page.body, request=request)


class Answers(EveryPageRouter):
    """Cuts from every page, and says that sentence 4's support nothing. `before` runs at each call."""

    def __init__(self) -> None:
        super().__init__()
        self.needs: list[int] = []
        self.before: Callable[[], None] = lambda: None

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        self.before()
        if prompt.prompt_id == "card.select":
            (number,) = re.findall(r"number (\d+) says", str(prompt.variables["research_need"]))
            self.needs.append(int(number))
            self._tangential = frozenset({self._selections + 1} if int(number) == OFF_THE_SUBJECT else ())
        if prompt.prompt_id == "cite.choose":
            return await ScriptedModelRouter([{}]).generate_structured(task_class, prompt, schema, params)
        return await super().generate_structured(task_class, prompt, schema, params)


@dataclass
class World:
    repository: Path
    folder: Path
    data: Path
    seams: Seams
    sites: Sites
    answers: Answers
    capfd: pytest.CaptureFixture[str]
    now: list[datetime] = field(default_factory=lambda: [thursday()])
    environ: dict[str, str] = field(default_factory=dict[str, str])

    def run(self, *command: str) -> tuple[int, list[str]]:
        self.capfd.readouterr()
        code = script.main([*command, "--set", str(self.folder)])
        printed = "".join(self.capfd.readouterr())
        assert not [mark for mark in MARKS if mark in printed.casefold()], f"{command} printed a private word"
        return code, printed.splitlines()

    def execute(self, *options: str) -> tuple[int, list[str]]:
        return self.run("run", "--execute", *options)

    def git(self, *arguments: str) -> None:
        someone = ("-c", "user.name=t", "-c", "user.email=t@example.test")
        command = ["git", "-C", str(self.repository), *someone, *arguments]
        subprocess.run(command, check=True, capture_output=True)

    def file(self, name: str) -> Any:
        return json.loads((self.folder / "find-run" / name).read_bytes())

    def outcomes(self) -> list[int]:
        return sorted(int(path.stem) for path in (self.folder / "find-run/outcomes").glob("*.json"))


@pytest.fixture
def world(
    cutting: Seams,  # noqa: F811 - the imported fixture
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> World:
    repository, folder = tmp_path / "repository", tmp_path / "set"
    (repository / "config").mkdir(parents=True)
    (repository / "tests/evals/find_set").mkdir(parents=True)
    (repository / "docs/data").mkdir(parents=True)
    shutil.copy(REPO_ROOT / "config/federated_ranking.yaml", repository / "config")
    monkeypatch.setattr(find_test_set, "REPO_ROOT", repository)
    monkeypatch.setattr(script, "REPO_ROOT", repository)
    monkeypatch.setattr(script, "_settings", load_settings)
    monkeypatch.setenv("DEBATE_MODEL_MODE", "replay")  # the script sets it, and it is put back after
    cutting.clock = thursday
    cutting.articles = sites = Sites()  # pyright: ignore[reportAttributeAccessIssue]
    cutting.card_router = answers = Answers()
    made = World(repository, folder, tmp_path / "data", cutting, sites, answers, capfd)

    def find_run_of(*arguments: Any, **named: Any) -> FindRun:
        its = {"run": run_in_virtual_time, "now": lambda: made.now[0], "environ": made.environ}
        return FindRun(*arguments, **{**named, **its})

    monkeypatch.setattr(script, "FindRun", find_run_of)
    given = tmp_path / "sentences.json"
    given.write_bytes(sentences_file(15))
    made.git("init", "-qb", "base")
    assert find_test_set.main(["take-sentences", "--set", str(folder), "--from", str(given)]) == 0
    private = PrivateFolder(folder)
    digests: dict[str, str] = {}
    for number in range(1, 16):
        content = saved_search(number).model_dump_json().encode()
        private.write_bytes(f"searches/{number:02d}.json", content)
        digests[str(number)] = hashlib.sha256(content).hexdigest()
    baseline = repository / "tests/evals/find_set/baseline.json"
    baseline.write_text(json.dumps({"searches": digests}))
    for task in NEEDED_TASKS:
        made.git("commit", "-q", "--allow-empty", "-m", f"{task}-a-task: what it did (#1)")
    made.git("add", "-A")
    made.git("commit", "-qm", "The set")
    assert find_test_set.main(["build-page", "--set", str(folder)]) == 0
    rows = json.loads((folder / "pool.json").read_bytes())["rows"]
    grades = {row["id"]: 2 if row["number"] not in (REFUSED, 5) else 1 for row in rows}
    private.write_json(
        "grades/version-1.json", {"grades": grades, "card_types": {}, "reason": None, "changed": 0}
    )
    return made


# ------------------------------------------------------------------------------------------------
# From the dry run to the page
# ------------------------------------------------------------------------------------------------


def test_the_run_cuts_each_sentence_once_with_the_webs_stop_and_its_page_holds_counts_alone(
    world: World,
) -> None:
    code, printed = world.run("run", "--dry-run")
    assert (code, printed[-1]) == (0, "DRY RUN: nobody was asked anything")
    assert [int(one.split()[0]) for one in printed[1].split(", ") if one[0].isdigit()] == ORDER
    assert (world.sites.asked, world.answers.needs) == ([], [])

    code, printed = world.execute()

    assert (code, printed[-1]) == (0, "FINISHED: 15 of 15 finds")
    assert list(dict.fromkeys(world.sites.asked)) == ORDER
    asked, cut = Counter(world.sites.asked), Counter(world.answers.needs)
    assert (asked[REFUSED], cut[REFUSED]) == (10, 0), "a refused article is one of the ten"
    assert (asked[OFF_THE_SUBJECT], cut[OFF_THE_SUBJECT]) == (3, 3)
    assert (asked[PAID_AFTER_TWO], cut[PAID_AFTER_TWO]) == (3, 1)
    assert printed[-3] == "sentences with nothing to find: 1 of 2 finds ended with no verified card"
    line = world.file(f"outcomes/{REFUSED}.json")["line"]
    assert (line["ended"], line["articles"]["tried"], line["articles"]["not_reached"]) == (
        "ARTICLE_LIMIT_REACHED",
        10,
        10,
    )
    kept = [path for path in (world.folder / "find-run").rglob("*") if path.name != ".lock"]
    assert {stat.S_IMODE(path.stat().st_mode) for path in kept} == {0o600, 0o700}
    assert (world.folder / "find-run/cards/01.docx").exists()
    assert not (world.folder / "find-run/cards/04.docx").exists()
    assert not [path for path in kept if path.name.startswith(".store-")]
    assert {path.name for path in world.data.iterdir()} == {"usage"}, "dev's own store is not touched"

    before = (list(world.sites.asked), list(world.answers.needs))
    assert world.execute()[1][-1] == "FINISHED: 15 of 15 finds"
    assert (world.sites.asked, world.answers.needs) == before, "pasted twice"

    done = load_outcomes(PrivateFolder(world.folder / "find-run"))
    secret = (world.folder / "random-value").read_bytes()
    check = HandCheck(PrivateFolder(world.folder / "find-run"), done, secret)
    assert len(check.pages) == 12
    ids = sorted(check.pages, key=lambda page: check.pages[page]["url"])
    for page in ids[:-1]:
        check.answer(page, "no")
    taking = ("import-answers", "--copy", str(world.folder.parent / "copy"))
    assert world.run(*taking) == (
        2,
        ["STOP: 1 of 12 pages have no answer yet; paste the hand check's block"],
    )
    assert world.run("write-page")[1] == ["STOP: the hand check is not imported yet"]
    check.answer(ids[0], "gone")
    check.answer(ids[-1], "yes")
    code, printed = world.run(*taking)
    assert (code, printed[-1]) == (0, "IMPORTED: the answers are kept")
    assert (world.folder.parent / "copy/find-run/hand-check/imported.json").exists()

    assert world.run("write-page") == (0, ["WRITTEN: docs/data/find-stages.md, counts alone"])
    page = (world.repository / "docs/data/find-stages.md").read_text()
    assert page.startswith("<!-- docs-index: ")
    assert not [mark for mark in MARKS if mark in page.casefold()]
    rows = {label: cells for label, *cells in map(_cells, page.splitlines())}
    assert rows["**Tried**"] == ["28", "14", "14"]
    assert rows["The site refused the tool"] == ["10 (36%)", "0 (0%)", "10 (71%)"]
    assert rows["Behind a paywall"][0] == "2 (7%)"
    assert rows["Doesn't support the sentence"][0] == "0 + 3 (11%)"
    assert rows["Searching (recording)"] == ["0.0, 0.0"] * 3
    assert "The second part of v1-e09-t21 was not in." in page
    wrong = {name: rows[name] for name in ("PAYWALLED", "BLOCKED")}
    assert [int(wrong[name][0]) for name in wrong] == [2, 10]
    assert sorted(int(wrong[name][-1]) for name in wrong) == [0, 1]


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip("|").split("|")]


# ------------------------------------------------------------------------------------------------
# What a find does not do again, and what it may cost
# ------------------------------------------------------------------------------------------------


def test_the_limit_holds_over_every_paste_and_no_finished_sentence_is_paid_for_twice(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Every call costs the most it can. The first paste is killed inside its fourth sentence."""

    class Dear(SpendsItsCeiling):
        def __init__(self, policy: RoutingPolicy) -> None:
            super().__init__(policy)
            self._cards = world.answers

    def dear(registry: PromptRegistry) -> RealRouterFactory:
        return lambda policy, *, aws_profile: Dear(policy)

    monkeypatch.setattr(bedrock, "bedrock_router_factory", dear)
    world.seams.card_router = None
    world.seams.live_models = lambda settings: live(settings.models.budget_usd_per_run)(settings)
    asked = world.sites.handle_async_request

    async def killed(request: httpx.Request) -> httpx.Response:
        if len(world.outcomes()) == 3:
            raise KeyboardInterrupt
        return await asked(request)

    world.sites.handle_async_request = killed  # type: ignore[method-assign]
    code, printed = world.execute("--max-cost", "0.8")
    assert (code, printed[-1].startswith("STOP: stopped by hand.")) == (130, True)
    first = sum(call["estimated_cost_usd"] for call in usage_records(world.data))
    assert first > 0 and world.outcomes() == sorted(ORDER[:3])

    world.sites.handle_async_request = asked  # type: ignore[method-assign]
    code, printed = world.execute("--max-cost", "0.8")

    spent = sum(call["estimated_cost_usd"] for call in usage_records(world.data))
    assert code == 1 and printed[-1].startswith("STOPPED AT THE LIMIT: ")
    assert first < spent <= 0.8
    assert world.file("run.json")["refused_under_usd"] == 0.8
    done = world.outcomes()
    assert 3 < len(done) < 15
    runs = Counter(row["number"] for row in world.file("spend.json")["runs"])
    assert {runs[number] for number in done} <= {1, 2} and [runs[n] for n in ORDER[:3]] == [1, 1, 1]
    calls = len(usage_records(world.data))
    assert world.execute("--max-cost", "0.8")[1][-1].startswith("STOPPED AT THE LIMIT: ")
    assert len(usage_records(world.data)) == calls, "a third paste asks nothing"


def test_a_call_whose_price_never_came_counts_as_the_most_it_can_cost(world: World) -> None:
    def breaks() -> None:
        raise KeyboardInterrupt

    world.answers.before = breaks
    assert world.execute()[0] == 130
    (row,) = world.file("spend.json")["runs"]
    assert row["unseen_usd"] > 0.05
    world.answers.before = lambda: None

    code, printed = world.execute("--max-cost", str(row["unseen_usd"] * 1.9))

    assert (code, world.outcomes(), world.answers.needs) == (1, [], [])
    assert printed[-1].startswith("STOPPED AT THE LIMIT: 0 of 15")


def test_a_run_that_its_limit_refused_goes_on_only_under_a_higher_one(world: World) -> None:
    """A long article's call can be refused while there is still room for a short one's."""
    about = {"commit": "c", "tasks": {}, "pins": pins_of(load_settings()), "refused_under_usd": 1.5}
    PrivateFolder(world.folder / "find-run").write_json("run.json", about)

    assert world.execute("--max-cost", "1.5")[1][-1].startswith("STOPPED AT THE LIMIT: 0 of 15")
    assert world.sites.asked == []
    assert world.execute("--max-cost", "2")[1][-1] == "FINISHED: 15 of 15 finds"


@pytest.mark.parametrize("what", ["a model", "the network"])
def test_a_sentence_stopped_by_something_of_the_moment_is_cut_again_and_kept_out_of_the_figures(
    world: World, what: str
) -> None:
    def fails() -> None:
        raise ProviderUnavailable("bedrock", "zqsentence")

    if what == "a model":
        world.answers.before = fails
    else:
        world.sites.offline = True
    code, printed = world.execute()
    assert (code, printed[-1]) == (1, "NOT DONE: 0 of 15 finds; paste the same block again")
    assert printed[0].startswith("stopped: a model" if what == "a model" else "stopped: no site")
    assert (world.outcomes(), len(world.file("spend.json")["runs"])) == ([], 1), "the next ones are not begun"

    def one_sentence_is_enough() -> None:
        if world.outcomes():
            raise KeyboardInterrupt

    world.answers.before, world.sites.offline = one_sentence_is_enough, False
    assert world.execute()[0] == 130
    assert world.outcomes() == [1, 11]


# ------------------------------------------------------------------------------------------------
# What it refuses
# ------------------------------------------------------------------------------------------------


def _wednesday(world: World) -> None:
    world.now[0] = datetime(2027, 1, 6, 12, tzinfo=UTC)


def _a_variable(world: World) -> None:
    world.environ["DEBATE_MODELS__CARD_SELECT_VERSION"] = "1.1.0"


def _no_search(world: World) -> None:
    (world.folder / "searches/09.json").unlink()


def _another_search(world: World) -> None:
    (world.folder / "searches/09.json").write_text(saved_search(9, results=29).model_dump_json())


def _another_split(world: World) -> None:
    (world.repository / "tests/evals/find_set/split.json").write_text("{}")


def _no_grades(world: World) -> None:
    (world.folder / "grades/version-1.json").unlink()


def _a_task_missing(world: World) -> None:
    world.git("checkout", "-q", "--orphan", "another")
    world.git("commit", "-qm", "v1-e43-t12-a-task: alone")


def _other_pins(world: World) -> None:
    about = {"pins": {"card.select": "0.9.0"}, "refused_under_usd": None}
    PrivateFolder(world.folder / "find-run").write_json("run.json", about)


@pytest.mark.parametrize(
    ("breaks", "options", "said"),
    [
        (_wednesday, (), "it is Wednesday in Chicago"),
        (_a_variable, (), "unset DEBATE_MODELS__CARD_SELECT_VERSION first"),
        (_no_search, (), "no search is saved for sentences 9"),
        (_another_search, (), "the saved searches are not the committed baseline's: 9"),
        (_another_split, (), "split.json is not the committed copy"),
        (_no_grades, (), "no grades have been imported"),
        (_a_task_missing, (), "v1-e43-t13, v1-e04-t12, v1-e09-t103 must be in this checkout"),
        (_other_pins, (), "ran with other prompts or models"),
        (None, ("--max-cost", "3.01"), "the whole run may cost at most $3.00"),
    ],
)
def test_the_run_refuses_to_start(
    world: World, breaks: Callable[[World], None] | None, options: Sequence[str], said: str
) -> None:
    if breaks is not None:
        breaks(world)

    for how in ("--dry-run", "--execute"):
        code, printed = world.run("run", how, *options)
        assert code == 2 and said in printed[-1], printed
    assert (world.sites.asked, world.answers.needs) == ([], [])


def test_a_second_copy_is_refused_and_a_wednesday_that_begins_during_the_run_ends_it(world: World) -> None:
    with PrivateFolder(world.folder).only_one_command():
        code, printed = world.execute()
    assert code == 2 and "another command is using the private folder" in printed[-1]

    def midnight() -> None:
        if world.answers.needs.count(OFF_THE_SUBJECT) == 2:
            _wednesday(world)

    world.answers.before = midnight
    code, printed = world.execute()
    assert code == 2 and "it is Wednesday in Chicago" in printed[-1]
    assert world.outcomes() == sorted(ORDER[:3]), "the sentence under way is finished first"


# ------------------------------------------------------------------------------------------------
# The hand check
# ------------------------------------------------------------------------------------------------


def test_the_hand_checks_page_has_each_page_once_and_says_nothing_of_its_class(tmp_path: Path) -> None:
    def outcome(number: int, *articles: tuple[str, str]) -> Outcome:
        its = [
            {"stage": stage, "key": f"https://made-up.example/{name}", "title": f"Page {name}",
             "url": f"https://made-up.example/{name}?from={number}"}
            for name, stage in articles
        ]  # fmt: skip
        return Outcome.model_construct(
            number=number, event="LD", line=FindLine.model_construct(), articles=tuple(its)
        )

    done = {
        1: outcome(1, ("a", "paywall"), ("b", "blocked"), ("c", "card_verified"), ("d", "robots_rule")),
        2: outcome(2, ("a", "blocked"), ("e", "paywall")),
    }
    folder = PrivateFolder(tmp_path / "find-run")
    check = HandCheck(folder, done, b"s" * 32)

    html = check.html().decode()

    data = json.loads(html.partition('id="data">')[2].partition("</script>")[0])
    assert sorted(page["title"] for page in data["pages"]) == ["Page a", "Page b", "Page e"]
    assert {key for page in data["pages"] for key in page} == {"id", "url", "title"}
    assert not [word for word in ("paywall", "blocked", "refused") if word in html.casefold()]
    ids = {page["title"]: page["id"] for page in data["pages"]}
    with pytest.raises(Stop):
        check.answer(ids["Page a"], "perhaps")
    check.answer(ids["Page a"], "yes")
    again = HandCheck(folder, done, b"s" * 32)
    assert again.given() == {ids["Page a"]: "yes"}, "closing the window or the command loses nothing"
    again.answer(ids["Page b"], "no")
    again.answer(ids["Page e"], "gone")
    assert again.take_in("now") == {"PAYWALLED": {"yes": 1, "gone": 1}, "BLOCKED": {"yes": 1, "no": 1}}
