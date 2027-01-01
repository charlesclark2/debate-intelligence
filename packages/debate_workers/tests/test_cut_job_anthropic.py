"""A cut job whose card prompts are routed to Anthropic, through the whole worker (`v1-e42-t14`).

The routing file here is the production one with two prompt routes added, which no committed file has yet.
Anthropic's own SDK is the real one: :class:`AnthropicStandIn` answers beneath it, at the network's edge.
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
from typing import Any, Final

import httpx2
import pytest
from tests.fixtures.card.every_page_router import EVERY_PAGE_SELECTION

from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutCost, CutFailure, CutJob, CutState
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, Tally, job_day
from debate_core.application.settings import ConfigurationError
from debate_workers import cut_handler
from debate_workers.container import CutWorker
from debate_workers.worker_logging import configure_worker_logging

from .cut_worker_world import (
    ANTHROPIC_KEY,
    ANTHROPIC_PARAMETER,
    API_DATA_GOV_PARAMETER,
    ENVIRONMENT,
    EVERY_WORD,
    JOB_ID,
    NEWS_PAGE,
    OPENALEX_PARAMETER,
    REPOSITORY_ROOT,
    SENTENCE,
    TOPIC,
    CutWorkerWorld,
)

SELECT_ROUTE: Final = """
  card.select:
    provider: anthropic_api
    model_id: claude-sonnet-5-6
    max_tokens: 16384
    timeout_seconds: 600
    effort: high
"""
MARKUP_ROUTE: Final = SELECT_ROUTE.replace("card.select", "card.markup").replace("high", "medium")
CARD_ROUTES: Final = "\nprompt_routes:" + SELECT_ROUTE + MARKUP_ROUTE

READING_COST: Final = 1_650
"""The sentence's reading on Bedrock's Haiku 4.5: 1,000 tokens in at $1.10 a million, 100 out at $5.50."""
CITE_COST: Final = READING_COST
"""The question about the author's credentials, on the same Haiku 4.5 (`v1-e42-t10`)."""
CALL_COST: Final = 3_000
"""One card call on Claude Sonnet 5.6: 1,000 tokens in at $2 a million, 100 out at $10."""

ONE_ARTICLE: Final = ["https://www.dailymeridian.example/robots.txt", NEWS_PAGE]
"""What is fetched when the first article a search finds is the only one tried."""


def files_routed(tmp_path: Path, routes: str = CARD_ROUTES, **replaced: tuple[str, str]) -> dict[str, str]:
    """The function's environment, over a copy of its files whose routing file ends with `routes`."""
    root = tmp_path / "files"
    for name in ("config", "prompts"):
        shutil.copytree(REPOSITORY_ROOT / name, root / name)
    routing = root / "config" / "model_routing.prod.yaml"
    text = routing.read_text(encoding="utf-8")
    for old, new in replaced.values():
        assert old in text
        text = text.replace(old, new)
    routing.write_text(text + routes, encoding="utf-8")
    return {**ENVIRONMENT, "TUB_CUT_FILES_ROOT": str(root)}


@pytest.fixture
def routed(cut_world: CutWorkerWorld, tmp_path: Path) -> CutWorker:
    """A worker whose two card prompts go to Anthropic, with a key stored."""
    cut_world.set_parameter(ANTHROPIC_PARAMETER, ANTHROPIC_KEY)
    return cut_world.worker(environment=files_routed(tmp_path))


def queue(world: CutWorkerWorld, **changes: Any) -> CutJob:
    """A job the tub told its student goes to Anthropic."""
    return world.queue(sent_to=ModelCompany.ANTHROPIC, **changes)


def refused(status: int, kind: str, text: str = "synthetic", **fields: Any) -> httpx2.Response:
    """An error as the Messages API writes one."""
    body = {"type": "error", "error": {"type": kind, "message": text, **fields}, "request_id": "req_0002"}
    return httpx2.Response(status, json=body, headers={"request-id": "req_0002"})


def tally(world: CutWorkerWorld) -> Tally:
    team, _ = world.jobs.team_day(job_day(world.stored().created_at))
    return team


# ------------------------------------------------------------------------------------------------
# A card, and what it cost
# ------------------------------------------------------------------------------------------------


def test_a_cut_job_sends_its_card_prompts_to_anthropic_and_its_reading_and_cite_to_bedrock(
    cut_world: CutWorkerWorld, routed: CutWorker
) -> None:
    queue(cut_world)

    job = cut_world.run(routed)

    assert (job.state, job.cost) == (CutState.DONE, CutCost(READING_COST + 2 * CALL_COST + CITE_COST))
    assert [call.prompt.split("@")[0] for call in cut_world.bedrock.calls] == ["search.claim", "cite.choose"]
    sent = [json.loads(request.content) for request in cut_world.anthropic.requests]
    assert [body["output_config"]["effort"] for body in sent] == ["high", "medium"]
    spent = tally(cut_world)
    assert (spent.cuts, spent.committed_microusd) == (1, READING_COST + 2 * CALL_COST + CITE_COST)
    assert spent.anthropic_microusd == 2 * CALL_COST, "and Bedrock's part is on the AWS bill"


# ------------------------------------------------------------------------------------------------
# Each way a call can fail
# ------------------------------------------------------------------------------------------------

DECLINED: Final = httpx2.Response(
    200,
    json={
        "id": "msg_0003",
        "type": "message",
        "role": "assistant",
        "model": "claude-sonnet-5-6",
        "content": [],
        "stop_reason": "refusal",
        "stop_sequence": None,
        "stop_details": {"type": "refusal", "category": "cyber", "explanation": "a made-up explanation"},
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    },
)
ORGANIZATION_LIMIT: Final = refused(
    400,
    "invalid_request_error",
    "You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC.",
)
WORKSPACE_LIMIT: Final = refused(
    400,
    "invalid_request_error",
    "You have reached your specified workspace API usage limits. You will regain access on 2027-01-01 at "
    "00:00 UTC.",
)
REWORDED_LIMIT: Final = refused(
    400, "invalid_request_error", "Your specified API usage limits have been reached."
)
SPENT_CAP: Final = refused(
    429,
    "rate_limit_error",
    "You have reached your API usage limits: your organization has crossed its monthly API usage threshold, "
    "set based on your organization's API tier. You will regain access on 2027-01-01 at 00:00 UTC.",
    details={"error_code": "enforced_spend_limit_reached"},
)


@dataclass(frozen=True)
class Failing:
    """One row of the table: what Anthropic answers, and what must come of it."""

    reply: httpx2.Response | Exception
    outcome: CutFailure
    sent: int = 1
    """How many requests the failed call is: three when it is retried."""
    cost: int | None = 0
    """What the failed call itself costs, or None when nobody can know."""


ROWS: Final[Mapping[str, Failing]] = {
    "declined": Failing(DECLINED, CutFailure.MODEL_DECLINED, cost=CALL_COST),
    "our-organizations-limit": Failing(ORGANIZATION_LIMIT, CutFailure.MODEL_LIMIT_REACHED),
    "our-workspaces-limit": Failing(WORKSPACE_LIMIT, CutFailure.MODEL_LIMIT_REACHED),
    "a-reworded-limit": Failing(REWORDED_LIMIT, CutFailure.MODEL_UNAVAILABLE),
    "the-accounts-own-cap": Failing(SPENT_CAP, CutFailure.MODEL_LIMIT_REACHED),
    "billing": Failing(refused(402, "billing_error"), CutFailure.MODEL_LIMIT_REACHED),
    "rate-limit": Failing(refused(429, "rate_limit_error"), CutFailure.MODEL_UNAVAILABLE, sent=3),
    "outage": Failing(refused(529, "overloaded_error"), CutFailure.MODEL_UNAVAILABLE, sent=3, cost=None),
    "no-connection": Failing(httpx2.ConnectError("refused"), CutFailure.MODEL_UNAVAILABLE, cost=None),
    "timeout": Failing(httpx2.ReadTimeout("no answer"), CutFailure.TOOK_TOO_LONG, cost=None),
    "bad-key": Failing(refused(401, "authentication_error"), CutFailure.MODEL_NOT_SET_UP),
    "key-not-allowed": Failing(refused(403, "permission_error"), CutFailure.MODEL_NOT_SET_UP),
    "a-bad-request": Failing(refused(400, "invalid_request_error"), CutFailure.MODEL_UNAVAILABLE),
    "no-such-model": Failing(refused(404, "not_found_error"), CutFailure.MODEL_UNAVAILABLE),
    "too-large": Failing(refused(413, "request_too_large"), CutFailure.MODEL_UNAVAILABLE),
}

in_each_row = pytest.mark.parametrize("row", ROWS.values(), ids=ROWS)


@in_each_row
def test_a_cut_job_whose_first_call_fails_at_anthropic_ends_there(
    cut_world: CutWorkerWorld, routed: CutWorker, row: Failing
) -> None:
    """Every later request would be answered, so a repair or a second article would make a card."""
    cut_world.anthropic.replies = [row.reply] * row.sent
    queue(cut_world, link=NEWS_PAGE)

    job = cut_world.run(routed)

    assert job.failure is row.outcome
    assert len(cut_world.anthropic.requests) == row.sent
    assert cut_world.bedrock.calls == [], "nothing goes to another model or provider"
    assert job.cost == CutCost(row.cost)
    assert_settled(cut_world, row, before=0, before_at_anthropic=0)


@in_each_row
def test_a_cut_job_whose_later_call_fails_at_anthropic_counts_and_starts_no_other_article(
    cut_world: CutWorkerWorld, routed: CutWorker, row: Failing
) -> None:
    """The sentence was read and a passage chosen, both paid for. The search found more articles."""
    cut_world.anthropic.replies = [None, *[row.reply] * row.sent]
    queue(cut_world)

    job = cut_world.run(routed)

    assert job.failure is row.outcome
    assert len(cut_world.anthropic.requests) == 1 + row.sent
    assert len(cut_world.bedrock.calls) == 1, "the reading, and nothing after it"
    assert cut_world.pages.requested == ONE_ARTICLE
    before = READING_COST + CALL_COST
    assert job.cost == CutCost(None if row.cost is None else before + row.cost)
    assert_settled(cut_world, row, before=before, before_at_anthropic=CALL_COST)


def assert_settled(world: CutWorkerWorld, row: Failing, *, before: int, before_at_anthropic: int) -> None:
    """The team's day holds the job's real cost, the whole reservation, or nothing at all."""
    spent = tally(world)
    unknown = row.cost is None
    total = RESERVED_MICROUSD if row.cost is None else before + row.cost
    at_anthropic = RESERVED_MICROUSD if row.cost is None else before_at_anthropic + row.cost
    assert (spent.cuts, spent.committed_microusd) == (1 if total else 0, total)
    assert (spent.at_full_price, spent.held_microusd) == (int(unknown), 0)
    assert spent.anthropic_microusd == at_anthropic
    assert spent.declined == int(row.outcome is CutFailure.MODEL_DECLINED)


def test_a_cut_job_sends_anthropic_nothing_past_its_spending_limit(
    cut_world: CutWorkerWorld, routed: CutWorker
) -> None:
    """60,000 tokens out are $0.60, and the next call could cost another $0.16."""
    dear = {"input_tokens": 1000, "output_tokens": 60_000}
    cut_world.anthropic.replies = [cut_world.anthropic.answer(EVERY_PAGE_SELECTION, usage=dear)]
    queue(cut_world)

    job = cut_world.run(routed)

    assert (job.failure, job.cost) == (CutFailure.LIMIT_REACHED, CutCost(READING_COST + 602_000))
    assert len(cut_world.anthropic.requests) == 1
    assert cut_world.pages.requested == ONE_ARTICLE
    spent = tally(cut_world)
    assert (spent.cuts, spent.committed_microusd) == (0, READING_COST + 602_000)
    assert spent.anthropic_microusd == 602_000


@pytest.mark.parametrize("name", ["declined", "our-workspaces-limit", "bad-key", "timeout", "a-bad-request"])
def test_a_cut_job_keeps_its_card_when_the_second_question_about_it_fails(
    cut_world: CutWorkerWorld, routed: CutWorker, name: str
) -> None:
    """v1-e09-t58's question, which prod's pin asks (v1-e09-t68). Its first markup underlined every word."""
    row = ROWS[name]
    cut_world.anthropic.replies = [None, cut_world.anthropic.answer(EVERY_WORD), row.reply]
    queue(cut_world, link=NEWS_PAGE)

    job = cut_world.run(routed)

    assert (job.state, job.failure) == (CutState.DONE, None)
    assert len(cut_world.anthropic.requests) == 3
    asked, asked_again = (json.loads(sent.content) for sent in cut_world.anthropic.requests[1:])
    assert asked_again["output_config"] == asked["output_config"], "on the underlining's route"
    assert job.cost == CutCost(None if row.cost is None else 2 * CALL_COST + row.cost + CITE_COST)
    assert tally(cut_world).declined == 0, "it made a card"


# ------------------------------------------------------------------------------------------------
# The key
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "stored",
    [
        "placeholder: not a key (docs/runbooks/cut-worker.md)",
        "  ",
        None,
        "two\nlines",
        "a kéy",
    ],
    ids=["placeholder", "blank", "missing", "two-lines", "not-ascii"],
)
def test_a_cut_job_that_needs_a_key_nobody_stored_ends_before_it_spends(
    cut_world: CutWorkerWorld, routed: CutWorker, stored: str | None
) -> None:
    if stored is None:
        cut_world.ssm.delete_parameter(Name=ANTHROPIC_PARAMETER)
    else:
        cut_world.set_parameter(ANTHROPIC_PARAMETER, stored)
    queue(cut_world)

    assert_not_set_up(cut_world, cut_world.run(routed))


def test_a_cut_job_on_a_function_that_names_no_key_ends_before_it_spends(
    cut_world: CutWorkerWorld, tmp_path: Path
) -> None:
    """The function as Terraform had it before v1-e42-t14's apply."""
    environment = files_routed(tmp_path)
    del environment["TUB_CUT_ANTHROPIC_KEY_PARAMETER"]
    queue(cut_world)

    assert_not_set_up(cut_world, cut_world.run(cut_world.worker(environment=environment)))


def assert_not_set_up(world: CutWorkerWorld, job: CutJob) -> None:
    assert (job.failure, job.cost) == (CutFailure.MODEL_NOT_SET_UP, CutCost(0))
    assert (world.anthropic.requests, world.bedrock.calls, world.pages.requested) == ([], [], [])
    assert world.providers.requests == []
    spent = tally(world)
    assert (spent.cuts, spent.committed_microusd, spent.anthropic_microusd) == (0, 0, 0)


class NamesAsked:
    """Parameter Store, and the name of each parameter it was asked for."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.names: list[str] = []

    def get_parameter(self, **arguments: Any) -> Any:
        self.names.append(arguments["Name"])
        return self._client.get_parameter(**arguments)


@pytest.mark.parametrize("stored", [None, "placeholder", ANTHROPIC_KEY], ids=["none", "placeholder", "key"])
def test_a_cut_job_on_todays_routes_never_asks_for_anthropics_key(
    cut_world: CutWorkerWorld, stored: str | None
) -> None:
    if stored is None:
        cut_world.ssm.delete_parameter(Name=ANTHROPIC_PARAMETER)
    else:
        cut_world.set_parameter(ANTHROPIC_PARAMETER, stored)
    parameters = NamesAsked(cut_world.ssm)
    cut_world.queue()

    job = cut_world.run(cut_world.worker(ssm=parameters))

    # 1,000 tokens in and 100 out: twice on Haiku 4.5, twice on Sonnet 4.6 at $3.30 and $16.50 a million.
    assert (job.state, job.cost) == (CutState.DONE, CutCost(READING_COST + 2 * 4_950 + CITE_COST))
    assert parameters.names == [OPENALEX_PARAMETER, API_DATA_GOV_PARAMETER]
    assert cut_world.anthropic.requests == []
    assert tally(cut_world).anthropic_microusd == 0


@pytest.mark.parametrize("name", [None, "bad-key", "declined"])
def test_no_cut_job_log_line_or_record_holds_the_key_or_what_anthropic_said(
    cut_world: CutWorkerWorld, routed: CutWorker, name: str | None, own_root_logger: logging.Logger
) -> None:
    """At debug level, where the SDK and botocore write whole requests and answers."""
    stream = StringIO()
    every_line = logging.StreamHandler(stream)
    configure_worker_logging(StringIO())
    own_root_logger.addHandler(every_line)
    own_root_logger.setLevel(logging.DEBUG)
    said = refused(401, "authentication_error", f"bad key {ANTHROPIC_KEY} qxzv")
    cut_world.anthropic.replies = [] if name is None else [said if name == "bad-key" else DECLINED]
    queue(cut_world, link=NEWS_PAGE)

    job = cut_world.run(routed)

    assert cut_world.anthropic.requests[0].headers["authorization"] == f"Bearer {ANTHROPIC_KEY}"
    stored = cut_world.dynamodb.scan(TableName="cut-jobs-test")["Items"]
    own_lines = [
        line for line in stream.getvalue().splitlines() if "debate_workers" in line or "cut job" in line
    ]
    written = json.dumps(cut_world.audit_records()) + json.dumps(stored) + repr(job) + "\n".join(own_lines)
    assert JOB_ID in written
    assert ANTHROPIC_KEY not in written + stream.getvalue()
    for word in ("qxzv", "made-up explanation", "cyber"):
        assert word not in written, word


def test_a_cut_jobs_log_says_how_anthropic_failed_by_status_and_type_alone(
    cut_world: CutWorkerWorld, routed: CutWorker, caplog: pytest.LogCaptureFixture
) -> None:
    cut_world.anthropic.replies = [refused(413, "request_too_large", "qxzv")]
    queue(cut_world, link=NEWS_PAGE)

    with caplog.at_level(logging.WARNING, logger="debate_core.application.cut_jobs"):
        cut_world.run(routed)

    (line,) = [message for message in caplog.messages if "413" in message]
    assert "request_too_large" in line
    assert "qxzv" not in "".join(caplog.messages)


@pytest.mark.parametrize(
    "kind", ["The article on qxzv is too long", "too_large\nqxzv"], ids=["words", "lines"]
)
def test_a_cut_jobs_log_leaves_out_an_anthropic_error_type_that_is_not_shaped_as_one(
    cut_world: CutWorkerWorld, routed: CutWorker, caplog: pytest.LogCaptureFixture, kind: str
) -> None:
    """A type is a word such as `request_too_large`. Any other text could repeat what was sent."""
    cut_world.anthropic.replies = [refused(413, kind)]
    queue(cut_world, link=NEWS_PAGE)

    with caplog.at_level(logging.WARNING, logger="debate_core.application.cut_jobs"):
        cut_world.run(routed)

    assert "a call to Anthropic failed: HTTP 413, no type" in caplog.messages
    assert "qxzv" not in caplog.text


# ------------------------------------------------------------------------------------------------
# The check of the key
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("stored", "reply", "answer", "sent"),
    [
        (ANTHROPIC_KEY, httpx2.Response(200, json={"data": [], "has_more": False}), "accepted", 1),
        (ANTHROPIC_KEY, refused(401, "authentication_error", "qxzv"), "refused", 1),
        (ANTHROPIC_KEY, refused(403, "permission_error", "qxzv"), "refused", 1),
        (ANTHROPIC_KEY, refused(529, "overloaded_error", "qxzv"), "not-reached", 1),
        (ANTHROPIC_KEY, httpx2.ConnectError("qxzv"), "not-reached", 1),
        ("placeholder", None, "no-key", 0),
        ("two\nlines", None, "no-key", 0),
    ],
    ids=["accepted", "refused", "not-allowed", "outage", "no-connection", "placeholder", "not-a-key"],
)
def test_the_key_check_answers_with_one_word_and_touches_no_cut_job(
    cut_world: CutWorkerWorld,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    own_root_logger: logging.Logger,
    stored: str,
    reply: httpx2.Response | Exception | None,
    answer: str,
    sent: int,
) -> None:
    """On today's routes, with cutting off, and with a table and a log that fail every call."""
    cut_world.set_parameter(ANTHROPIC_PARAMETER, stored)
    cut_world.anthropic.replies = [reply]
    worker = cut_world.worker(dynamodb=object(), s3=object(), logs=object())
    monkeypatch.setattr(cut_handler, "_worker", lambda: worker)
    # The handler replaces the root logger's handlers once: do it here, and let caplog listen beside it.
    configure_worker_logging(StringIO())
    own_root_logger.addHandler(caplog.handler)

    with caplog.at_level(logging.DEBUG, logger="debate_workers"):
        said = cut_handler.handler({"check": "anthropic-key"}, None)

    assert said == {"anthropic": answer}
    assert [(request.method, request.url.path) for request in cut_world.anthropic.requests] == [
        ("GET", "/v1/models")
    ] * sent
    logged = "\n".join(caplog.messages)
    for word in ("qxzv", ANTHROPIC_KEY, str(len(ANTHROPIC_KEY))):
        assert word not in logged


# ------------------------------------------------------------------------------------------------
# What may be routed there
# ------------------------------------------------------------------------------------------------

BEDROCK_READING: Final = (
    "provider: bedrock\n    model_id: anthropic.claude-haiku-4-5-20251001-v1:0\n"
    "    inference_profile: us.anthropic.claude-haiku-4-5-20251001-v1:0\n    region: us-east-1"
)


@pytest.mark.parametrize(
    ("routes", "replaced", "named"),
    [
        ("", (BEDROCK_READING, "provider: anthropic_api\n    model_id: claude-haiku-4-5"), "high_volume"),
        (
            "",
            (
                BEDROCK_READING,
                "provider: claude_platform_aws\n    model_id: claude-haiku-4-5\n    region: us-east-1",
            ),
            "high_volume",
        ),
        (CARD_ROUTES + SELECT_ROUTE.replace("card.select", "search.claim"), None, "search.claim"),
        (CARD_ROUTES + SELECT_ROUTE.replace("card.select", "model.repair"), None, "model.repair"),
        (CARD_ROUTES + SELECT_ROUTE.replace("card.select", "cite.choose"), None, "cite.choose"),
        (
            CARD_ROUTES.replace("anthropic_api", "claude_platform_aws\n    region: us-east-1", 1),
            None,
            "card.select",
        ),
    ],
    ids=[
        "a-whole-class",
        "a-class-on-aws",
        "another-prompt",
        "every-repair",
        "the-cite",
        "claude-platform-on-aws",
    ],
)
def test_a_cut_job_worker_does_not_start_on_a_route_it_may_not_have(
    cut_world: CutWorkerWorld, tmp_path: Path, routes: str, replaced: tuple[str, str] | None, named: str
) -> None:
    changes = {} if replaced is None else {"routing": replaced}

    with pytest.raises(ConfigurationError, match=named):
        cut_world.worker(environment=files_routed(tmp_path, routes, **changes))


# ------------------------------------------------------------------------------------------------
# The whole request
# ------------------------------------------------------------------------------------------------

OWNER: Final = "5f0c7a1e-0000-4000-8000-00000000beef"
NOT_THE_KEY: Final = {
    "host",
    "accept",
    "accept-encoding",
    "connection",
    "content-type",
    "content-length",
    "anthropic-version",
    "user-agent",
}


@pytest.mark.parametrize("link", [None, NEWS_PAGE], ids=["sentence", "link"])
def test_nothing_a_cut_job_sends_anthropic_says_who_asked(
    cut_world: CutWorkerWorld, routed: CutWorker, link: str | None
) -> None:
    """Each field of each request, a repair's among them. A field the SDK adds later fails this."""
    unusable = cut_world.anthropic.answer({"passages": []})
    cut_world.anthropic.replies = [unusable]
    queue(cut_world, owner=OWNER, link=link)

    job = cut_world.run(routed)

    assert job.state is CutState.DONE
    assert job.claim_id is not None
    assert len(cut_world.anthropic.requests) == 3, "the choice, its repair and the markup"
    for request in cut_world.anthropic.requests:
        assert str(request.url) == "https://api.anthropic.com/v1/messages"
        names = {name for name in request.headers if not name.startswith("x-stainless-")}
        assert names == {*NOT_THE_KEY, "authorization"}
        body = json.loads(request.content)
        assert set(body) == {"model", "max_tokens", "system", "messages", "output_config"}
        assert set(body["output_config"]) == {"format", "effort"}
        (message,) = body["messages"]
        assert (set(message), message["role"]) == ({"role", "content"}, "user")
        assert isinstance(message["content"], str)
        assert SENTENCE in message["content"]
        everything = f"{request.url} {list(request.headers.raw)} {request.content.decode()}"
        for word in (OWNER, "beef", JOB_ID, job.claim_id, TOPIC, "student", "coach", "dailymeridian"):
            assert word not in everything, word


def test_the_worst_a_cut_job_can_cost_at_anthropic_is_its_limit(
    cut_world: CutWorkerWorld, routed: CutWorker
) -> None:
    """Each call bills all it may write, and each first answer is unusable: four calls, all let through.
    Then the cite's, on Bedrock."""
    most = {"input_tokens": 1000, "output_tokens": 16_384}
    stand_in = cut_world.anthropic
    stand_in.input_tokens, stand_in.output_tokens = 1000, 16_384
    stand_in.replies = [stand_in.answer({"passages": []}, usage=most), None, stand_in.answer({}, usage=most)]
    queue(cut_world, link=NEWS_PAGE)

    job = cut_world.run(routed)

    assert (job.state, len(stand_in.requests)) == (CutState.DONE, 4)
    worst = 4 * (2_000 + 163_840) + CITE_COST
    assert job.cost == CutCost(worst)
    assert worst < RESERVED_MICROUSD


def test_two_cut_jobs_in_one_process_reach_anthropic(cut_world: CutWorkerWorld, routed: CutWorker) -> None:
    """Each runs in an event loop of its own, so a client kept from the first would be a closed one."""
    queue(cut_world, link=NEWS_PAGE)
    assert cut_world.run(routed).state is CutState.DONE
    second = "f" * 32
    queue(cut_world, link=NEWS_PAGE, job_id=second, owner=OWNER)

    asyncio.run(routed.run(second))

    job = cut_world.jobs.read(second)
    assert job is not None
    assert job.state is CutState.DONE
