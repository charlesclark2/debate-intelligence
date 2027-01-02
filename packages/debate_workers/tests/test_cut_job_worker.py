"""One cut job through the worker as it is deployed: its settings, wiring and AWS adapters (`v1-e42-t02`).

`cut_worker_world.py` says what is recorded and what is scripted. What the job's rules are is tested in
debate_core (`test_cut_job_runner.py`); here is what only the whole worker can show.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import sys
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any

import httpx
import pytest
from tests.fixtures.card.card_world import paragraphs_of
from tests.fixtures.card.every_page_router import EVERY_PAGE_MARKUP
from tests.fixtures.http.cassettes import transport_with_page
from tests.fixtures.pdf_pages.journal_pages import DECLARES_A_PDF, HELP, PDF_ADDRESS, VIEWER, article_page

from debate_core.application import card_selection
from debate_core.application.card_selection import CARD_SELECT_TYPED_VERSION
from debate_core.application.cut_jobs.record import UNKNOWN_COST, CutCost, CutFailure, CutJob, CutState
from debate_core.application.cut_jobs.runner import WEB_CUT_OWNER_ID
from debate_core.application.cut_jobs.spending import (
    RESERVED_MICROUSD,
    WEB_CUT_CAPS,
    CutCaps,
    CutRefusal,
    job_day,
)
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.find_stages import FindLine
from debate_core.application.structured_output import REPAIR_PROMPT_ID, REPAIR_PROMPT_VERSION
from debate_core.domain import Card, VerificationStatus
from debate_core.evidence.card_types import CardType
from debate_core.evidence.docx_manifest_part import embedded_manifest_bytes
from debate_core.evidence.manifest import CardManifest
from debate_core.integrations.models.measured_input import MEASURED_REPAIR, MEASURED_TOKENS_PER_BYTE
from debate_core.retrieval.passage_check import PassageCounts
from debate_core.testing.contracts.cut_job_store import ACCOUNT, OTHER_ACCOUNT, a_cut_job
from debate_core.testing.virtual_time import run_in_virtual_time
from debate_workers.worker_logging import configure_worker_logging

from .cut_worker_world import (
    API_DATA_GOV_KEY,
    API_DATA_GOV_PARAMETER,
    BUCKET,
    EVERY_WORD,
    JOB_ID,
    NEWS_PAGE,
    NOW,
    OPENALEX_KEY,
    OPENALEX_PARAMETER,
    PAYWALLED_PAGE,
    REPOSITORY_ROOT,
    SENTENCE,
    TABLE,
    TOPIC,
    CutWorkerWorld,
)

sys.path.insert(0, str(REPOSITORY_ROOT / "scripts"))

import add_up_finds  # noqa: E402

DOCUMENT, MANIFEST = f"jobs/{JOB_ID}/card.docx", f"jobs/{JOB_ID}/card.json"
CARD_CALLS = ["card.select", "card.markup"]
CITE_CALL = "cite.choose"


def prompts(world: CutWorkerWorld) -> list[str]:
    return [call.prompt.split("@")[0] for call in world.bedrock.calls]


def cost_of(job: CutJob) -> int | None:
    assert job.cost is not None
    return job.cost.microusd


def the_card(world: CutWorkerWorld) -> Card:
    manifest = world.results.read_manifest(JOB_ID)
    assert manifest is not None
    (card,) = CardManifest.model_validate_json(manifest).cards
    return card


# ------------------------------------------------------------------------------------------------
# A sentence, and a link
# ------------------------------------------------------------------------------------------------


def test_a_cut_job_from_a_sentence_keeps_a_verified_card(cut_world: CutWorkerWorld) -> None:
    cut_world.queue()

    job = cut_world.run()

    assert (job.state, job.failure) == (CutState.DONE, None)
    assert job.passage == PassageCounts(), "the card was compared with its page, and lacks nothing"
    assert job.every_word_underlined is False, "judged with the second question off, as the worker has it"
    assert job.joins_distant_parts is False
    card = the_card(cut_world)
    assert card.verification_status is VerificationStatus.VERIFIED
    assert card.owner_id == WEB_CUT_OWNER_ID
    assert cut_world.stored_files() == [DOCUMENT, MANIFEST]
    assert prompts(cut_world) == ["search.claim", *CARD_CALLS, CITE_CALL]
    assert cut_world.pages.unrecorded == []


def test_a_cut_job_from_a_link_cuts_that_page_and_searches_nothing(cut_world: CutWorkerWorld) -> None:
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert job.state is CutState.DONE
    assert the_card(cut_world).verification_status is VerificationStatus.VERIFIED
    assert prompts(cut_world) == [*CARD_CALLS, CITE_CALL]
    assert cut_world.providers.requests == []
    assert SENTENCE in cut_world.bedrock.calls[0].variables


def test_a_web_cut_leaves_nothing_out_between_its_passages(cut_world: CutWorkerWorld) -> None:
    """The second paragraph's first sentence and the third's first: the card is both paragraphs whole."""
    cut_world.bedrock.selection = {
        "passages": [
            {"first_paragraph": 2, "last_paragraph": 2, "start_offset": 0, "end_offset": 108},
            {"first_paragraph": 3, "last_paragraph": 3, "start_offset": 0, "end_offset": 94},
        ],
        "tag": {
            "text": "Waiting has a price",
            "argument_role": "link",
            "need_alignment": "direct",
            "confidence": 0.8,
        },
        "rationale": "Both say the wait is long.",
        "confidence": 0.75,
    }
    cut_world.queue(link=NEWS_PAGE)

    cut_world.run()

    card = the_card(cut_world)
    second, third = paragraphs_of("news-article")[1:3]
    assert (card.evidence_text, card.omitted_ranges) == (f"{second}\n\n{third}", ())
    assert card.verification_status is VerificationStatus.VERIFIED


def test_a_cut_job_of_a_guided_card_type_selects_with_the_promoted_typed_version(
    cut_world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v1-e09-t34. With none promoted, as today, no type is offered and such a job ends before any call."""
    monkeypatch.setattr(card_selection, "CARD_SELECT_TYPED_VERSION", "1.4.0")
    cut_world.queue(link=NEWS_PAGE, card_type=CardType.LINK)

    assert cut_world.run().state is CutState.DONE
    assert [call.prompt for call in cut_world.bedrock.calls][:2] == ["card.select@1.4.0", "card.markup@2.0.0"]


def test_a_cut_job_asks_again_from_prods_pin_about_a_card_with_every_word_underlined(
    cut_world: CutWorkerWorld,
) -> None:
    """v1-e09-t68, on prod's committed routes: the same model answers again."""
    cut_world.bedrock.markup, cut_world.bedrock.marked_again = EVERY_WORD, EVERY_PAGE_MARKUP
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert (job.state, job.every_word_underlined) == (CutState.DONE, False)
    _, first, second, _cite = cut_world.bedrock.calls
    assert (first.prompt, second.prompt) == ("card.markup@2.0.0", "card.mark_again@1.0.0")
    assert second.model == first.model


def test_a_cut_jobs_document_holds_the_card_its_manifest_names(cut_world: CutWorkerWorld) -> None:
    cut_world.queue(link=NEWS_PAGE)
    cut_world.run()

    document = cut_world.s3.get_object(Bucket=BUCKET, Key=DOCUMENT)["Body"].read()

    embedded = embedded_manifest_bytes(document)
    (card,) = CardManifest.model_validate_json(embedded).cards
    assert card.card_id == the_card(cut_world).card_id


@pytest.mark.parametrize(
    ("link", "failure"),
    [
        (PAYWALLED_PAGE, CutFailure.ARTICLE_NOT_READABLE),
        ("https://www.dailymeridian.example:8443/science", CutFailure.LINK_NOT_ALLOWED),
        ("https://reader:hunter2@www.dailymeridian.example/science", CutFailure.LINK_NOT_ALLOWED),
        ("https://opencaselist.com/hsld26", CutFailure.LINK_NOT_ALLOWED),
        ("https://openev.debatecoaches.org/2026", CutFailure.LINK_NOT_ALLOWED),
        ("https://www.tabroom.com/index", CutFailure.LINK_NOT_ALLOWED),
        ("https://tub.wfbdebate.com/", CutFailure.LINK_NOT_ALLOWED),
        ("https://wfbdebate.org./", CutFailure.LINK_NOT_ALLOWED),
        ("http://169.254.169.254/latest/meta-data/", CutFailure.LINK_NOT_ALLOWED),
        ("http://localhost/", CutFailure.LINK_NOT_ALLOWED),
    ],
    ids=[
        "paywalled",
        "odd-port",
        "credentials",
        "opencaselist",
        "openev",
        "tabroom",
        "the-tub",
        "the-teams-site-with-a-trailing-dot",
        "an-address-inside-aws",
        "localhost",
    ],
)
def test_a_cut_job_whose_link_may_not_be_read_ends_with_its_reason_and_no_model_call(
    cut_world: CutWorkerWorld, link: str, failure: CutFailure
) -> None:
    cut_world.queue(link=link)

    job = cut_world.run()

    assert (job.state, job.failure) == (CutState.FAILED, failure)
    assert cut_world.bedrock.calls == []
    assert cut_world.stored_files() == []
    if failure is CutFailure.LINK_NOT_ALLOWED:
        assert cut_world.pages.requested == []


def test_a_cut_job_whose_link_shows_its_article_as_a_pdf_says_so_and_calls_no_model(
    cut_world: CutWorkerWorld,
) -> None:
    link = "https://www.meadow-studies.example/article/view/12"
    cut_world.pages = transport_with_page(link, article_page(VIEWER + HELP, head=DECLARES_A_PDF))
    cut_world.queue(link=link)

    job = cut_world.run()

    assert (job.state, job.failure) == (CutState.FAILED, CutFailure.ARTICLE_IN_PDF)
    assert cut_world.bedrock.calls == []
    assert PDF_ADDRESS not in cut_world.pages.requested, "the page's own link is not followed"


# ------------------------------------------------------------------------------------------------
# Once, and on Bedrock alone
# ------------------------------------------------------------------------------------------------


def test_a_second_delivery_of_a_cut_job_reads_no_key_searches_nothing_and_calls_no_model(
    cut_world: CutWorkerWorld,
) -> None:
    cut_world.queue()
    first = cut_world.run()
    asked = (len(cut_world.bedrock.calls), len(cut_world.providers.requests), len(cut_world.pages.requested))

    parameters = Watched(cut_world.ssm)

    second = cut_world.run(cut_world.worker(ssm=parameters))

    assert second == first
    assert parameters.called == []
    assert asked == (
        len(cut_world.bedrock.calls),
        len(cut_world.providers.requests),
        len(cut_world.pages.requested),
    )
    assert len(cut_world.audit_records()) == 1


class Watched:
    """An AWS client that works, and keeps the name of each call made on it. One that failed instead would
    stop the run before the spending this looks for."""

    def __init__(self, client: Any) -> None:
        self._client = client
        self.called: list[str] = []

    def __getattr__(self, name: str) -> Any:
        self.called.append(name)
        return getattr(self._client, name)


def test_a_cut_jobs_every_call_goes_to_a_production_route_signed_with_the_workers_own_role(
    cut_world: CutWorkerWorld,
) -> None:
    cut_world.queue()
    cut_world.run()

    assert cut_world.bedrock.profiles
    assert set(cut_world.bedrock.profiles) == {None}
    production = (REPOSITORY_ROOT / "config" / "model_routing.prod.yaml").read_text(encoding="utf-8")
    assert all(call.model in production for call in cut_world.bedrock.calls)


# ------------------------------------------------------------------------------------------------
# What it cost
# ------------------------------------------------------------------------------------------------


def test_a_cut_jobs_cost_is_what_its_calls_came_to_at_the_committed_prices(cut_world: CutWorkerWorld) -> None:
    cut_world.queue(link=NEWS_PAGE)
    cheap = cost_of(cut_world.run())
    assert cheap is not None and cheap > 0
    (record,) = cut_world.audit_records()
    assert (record["cut_cost_microusd"], record["cut_outcome"]) == (cheap, "DONE")

    dearer = cost_when_billed(cut_world, input_tokens=2000, output_tokens=200)

    assert dearer == pytest.approx(cheap * 2, abs=2)


def test_a_cut_jobs_line_of_counts_has_the_dollars_the_job_cost_and_what_it_ran_with(
    cut_world: CutWorkerWorld, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="debate_core.application.cut_jobs")
    cut_world.queue()

    job = cut_world.run()

    ((said,),) = [re.findall(r"stages: (.+)", caplog.text)]
    line = FindLine.model_validate_json(said)
    usd = line.model_dump(mode="json")["usd"]
    assert {part for part, cost in usd["parts"].items() if cost} == {"reading", "choosing", "marking", "cite"}
    assert math.ceil(usd["command"] * 1_000_000 - 1e-6) == cost_of(job)
    assert (line.topic, line.outcome) == (TOPIC, "DONE")
    assert set(line.model_dump()["prompts"]) == {"search.claim", *CARD_CALLS, CITE_CALL}


def cost_when_billed(world: CutWorkerWorld, *, input_tokens: int, output_tokens: int) -> int | None:
    """The same job's cost on an empty table, with each call billed for other token counts."""
    world.dynamodb.delete_item(TableName=TABLE, Key={"pk": {"S": f"JOB#{JOB_ID}"}, "sk": {"S": "JOB"}})
    world.bedrock.input_tokens, world.bedrock.output_tokens = input_tokens, output_tokens
    world.queue(link=NEWS_PAGE)
    return cost_of(world.run())


def test_a_cut_job_stops_at_its_spending_limit(cut_world: CutWorkerWorld) -> None:
    # The first call is billed near the whole limit, so the next is refused before it is sent.
    cut_world.bedrock.output_tokens = 40_000
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert job.failure is CutFailure.LIMIT_REACHED
    assert prompts(cut_world) == ["card.select"]
    assert cut_world.stored_files() == []


# A call that uses more than its bound (`v1-e42-t25`). The page is short, so each card call may go out while
# less than about $0.45 is spent. A call of 100 tokens out costs $0.00165 beside its input.


def test_a_cut_jobs_call_past_its_bound_is_its_last_and_its_whole_cost_is_in_every_tally(
    cut_world: CutWorkerWorld,
) -> None:
    """500,000 tokens in are $1.65, over twice the cut's limit. No later cut starts where no $0.75 is left."""
    cut_world.bedrock.input_tokens = 500_000
    cost = 1_651_650
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert (job.failure, job.cost) == (CutFailure.LIMIT_REACHED, CutCost(cost))
    assert prompts(cut_world) == ["card.select"]
    day = job_day(cut_world.now)
    team, _ = cut_world.jobs.team_day(day)
    for tally in (team, cut_world.jobs.account_day(ACCOUNT, day)):
        assert (tally.committed_microusd, tally.held_microusd, tally.at_full_price) == (cost, 0, 0)

    def asked(owner: str, caps: CutCaps) -> CutRefusal | None:
        another = replace(a_cut_job("e" * 32, owner=owner), created_at=cut_world.now)
        return cut_world.jobs.create(another, caps=caps).refusal

    assert asked(ACCOUNT, WEB_CUT_CAPS["prod"]) is CutRefusal.ACCOUNT_DAY
    assert asked(OTHER_ACCOUNT, WEB_CUT_CAPS["dev"]) is CutRefusal.TEAM_DAY
    # The month is read by what still fits in it.
    roomy = replace(WEB_CUT_CAPS["prod"], team_month_microusd=cost + RESERVED_MICROUSD)
    short = replace(roomy, team_month_microusd=cost + RESERVED_MICROUSD - 1)
    assert asked(OTHER_ACCOUNT, short) is CutRefusal.TEAM_MONTH
    assert asked(OTHER_ACCOUNT, roomy) is None


@pytest.mark.parametrize(
    ("input_tokens", "asked", "failure", "cost"),
    [
        (130_000, CARD_CALLS, None, 861_300),
        (170_000, CARD_CALLS[:1], CutFailure.LIMIT_REACHED, 562_650),
    ],
    ids=["the-next-call-fits", "the-next-call-does-not"],
)
def test_a_cut_jobs_next_call_is_held_to_what_a_call_past_its_bound_really_spent(
    cut_world: CutWorkerWorld, input_tokens: int, asked: list[str], failure: CutFailure | None, cost: int
) -> None:
    """The first call is far past its bound and the job still under $0.75. By the bounds alone both would
    ask again. The last call a card needs may take the job over, and then it is DONE."""
    cut_world.bedrock.input_tokens = input_tokens
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert (prompts(cut_world), job.failure, job.cost) == (asked, failure, CutCost(cost))


def test_a_cut_job_is_refused_the_readings_repair_that_its_money_covers_only_without_the_wording(
    cut_world: CutWorkerWorld,
) -> None:
    """One query is too few, so the reading is repaired. $0.0241 is left of the $0.75. The repair was held at
    about $0.021 until `v1-e42-t41`, and is held at $0.0066 more with its wording."""
    cut_world.bedrock.reading = {"queries": ["autonomous weapons threshold for war"]}
    cut_world.bedrock.billed = {"search.claim": (659_400, 100)}
    cut_world.queue()

    job = cut_world.run()

    assert (prompts(cut_world), job.failure, job.cost) == (
        ["search.claim"],
        CutFailure.LIMIT_REACHED,
        CutCost(725_890),
    )


def test_every_card_call_a_cut_job_makes_has_a_measured_bound(cut_world: CutWorkerWorld) -> None:
    cut_world.queue()
    cut_world.run()

    asked = {(call.prompt, call.model) for call in cut_world.bedrock.calls if call.prompt[:11] in CARD_CALLS}
    assert {prompt[:11] for prompt, _ in asked} == set(CARD_CALLS)
    if CARD_SELECT_TYPED_VERSION is not None:
        asked |= {(f"card.select@{CARD_SELECT_TYPED_VERSION}", model) for _, model in asked}
    unlisted = {f"{prompt} on {model}" for prompt, model in asked - set(MEASURED_TOKENS_PER_BYTE)}
    unlisted |= {f"{REPAIR_PROMPT_ID}@{REPAIR_PROMPT_VERSION}"} - {MEASURED_REPAIR}
    assert not unlisted, (
        f"The web's cuts now ask {', '.join(sorted(unlisted))}, whose input tokens nobody has measured. The "
        "budget guard counts one token a byte for it and refuses very long articles again. Measure the saved "
        "calls first, as the report of v1-e42-t25 did: the real input tokens against the guard's bytes, for "
        "the call and its repair. Take the figure to the PM, then list it in measured_input.py."
    )


def test_a_cut_jobs_log_says_when_a_call_used_more_than_its_bound(
    cut_world: CutWorkerWorld, own_root_logger: logging.Logger
) -> None:
    """The reading of the sentence uses more than its variables' bytes here, and says nothing: its bound
    takes in the wording too (`v1-e42-t41`)."""
    stream = StringIO()
    configure_worker_logging(stream)
    cut_world.bedrock.input_tokens = 20_000
    cut_world.bedrock.billed = {CITE_CALL: (1_000, 100), "search.claim": (10_000, 100)}
    cut_world.queue()

    job = cut_world.run()

    assert job.state is CutState.DONE
    said = [line for line in stream.getvalue().splitlines() if line.startswith("WARNING")]
    assert [re.sub(r"bound \d+", "bound N", line) for line in said] == [
        "WARNING debate_core.application.budget: a model call used more input tokens than its bound: "
        f"{called} on anthropic.claude-sonnet-4-6, bound N, used 20000"
        for called in ("card.select@1.1.0", "card.markup@2.0.0")
    ]


def test_a_cut_job_whose_call_may_have_been_billed_has_an_unknown_cost(cut_world: CutWorkerWorld) -> None:
    cut_world.bedrock.raises = ProviderUnavailable("bedrock", "the answer never came")
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert (job.failure, job.cost) == (CutFailure.MODEL_UNAVAILABLE, UNKNOWN_COST)
    (record,) = cut_world.audit_records()
    assert record["cut_cost_unknown"] is True
    assert "cut_cost_microusd" not in record


# ------------------------------------------------------------------------------------------------
# The search providers, and their keys
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("topic", "government"),
    [
        (TOPIC, {"api.govinfo.gov"}),
        ("policy-2026-27-nhi", {"api.govinfo.gov", "www.federalregister.gov"}),
    ],
)
def test_a_cut_job_asks_its_topics_providers_with_the_keys_from_parameter_store(
    cut_world: CutWorkerWorld, topic: str, government: set[str]
) -> None:
    cut_world.queue(topic_id=topic)
    cut_world.run()

    assert cut_world.providers.hosts() == {"api.openalex.org", "api.crossref.org"} | government
    sent = {request.url.host: everything_in(request) for request in cut_world.providers.requests}
    assert OPENALEX_KEY in sent["api.openalex.org"]
    assert API_DATA_GOV_KEY in sent["api.govinfo.gov"]
    assert "mailto" not in "".join(sent.values())


def test_a_cut_job_on_a_topic_the_form_no_longer_offers_is_finished(cut_world: CutWorkerWorld) -> None:
    """De-extinction's last day is 2026-12-21. The form follows the dates (`v1-e42-t36`), the worker none."""
    cut_world.passed = datetime(2027, 1, 20, tzinfo=UTC) - NOW
    cut_world.queue(topic_id="ld-2026-nov-dec-de-extinction")

    assert cut_world.run().state is CutState.DONE


def everything_in(request: httpx.Request) -> str:
    """A request's address and headers, with the ones httpx masks when it prints them."""
    return f"{request.url} {dict(request.headers.items())}"


@pytest.mark.parametrize("value", ["placeholder", "  ", None], ids=["placeholder", "blank", "missing"])
def test_a_cut_job_goes_on_without_a_provider_key(
    cut_world: CutWorkerWorld, value: str | None, caplog: pytest.LogCaptureFixture
) -> None:
    for name in (OPENALEX_PARAMETER, API_DATA_GOV_PARAMETER):
        if value is None:
            cut_world.ssm.delete_parameter(Name=name)
        else:
            cut_world.set_parameter(name, value)
    cut_world.queue()

    with caplog.at_level(logging.WARNING, logger="debate_workers"):
        job = cut_world.run()

    assert job.state is CutState.DONE
    assert "api.govinfo.gov" not in cut_world.providers.hosts()
    sent = "".join(everything_in(request) for request in cut_world.providers.requests)
    assert not re.search("authorization|api[-_]key", sent)
    assert sum("provider key" in message for message in caplog.messages) == 2


@pytest.mark.parametrize(
    ("seconds", "refusals", "crossref_asked", "said"),
    [
        (6.0, 0, 2, "crossref 2 answered"),
        (0.5, 1, 3, "crossref 1 answered, 1 answered on a second try"),
        (3600.0, 0, 2, "crossref 2 timed_out"),
    ],
    ids=["slow answers", "one 429", "no answers"],
)
def test_a_web_cuts_search_waits_for_crossref_within_its_fifteen_seconds(
    cut_world: CutWorkerWorld,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    seconds: float,
    refusals: int,
    crossref_asked: int,
    said: str,
) -> None:
    """The deployed wiring, on virtual time: a web cut asks two queries, and Crossref has no contact
    email, so one is open at a time. Slow answers get both (one before v1-e43-t12), a refused query is
    asked again, and a silent Crossref costs the search its 15 seconds and no more."""
    providers = cut_world.providers
    providers.crossref_seconds, providers.crossref_refusals = seconds, refusals
    started = cut_world.now
    pages_read_at: list[float] = []

    async def on_this_loop(call: Callable[..., Any], *arguments: Any, **named: Any) -> Any:
        return call(*arguments, **named)

    def clock() -> datetime:
        try:
            return started + timedelta(seconds=asyncio.get_running_loop().time())
        except RuntimeError:
            return started

    async def page(request: httpx.Request) -> httpx.Response:
        pages_read_at.append(asyncio.get_running_loop().time())
        return await cut_world.pages.handle_async_request(request)

    monkeypatch.setattr(asyncio, "to_thread", on_this_loop)
    cut_world.queue()
    worker = cut_world.worker(clock=clock, article_transport=httpx.MockTransport(page))
    with caplog.at_level(logging.INFO, logger="debate_core.application.cut_jobs"):
        run_in_virtual_time(worker.run(JOB_ID))

    assert cut_world.stored().state is CutState.DONE
    asked = [request for request in providers.requests if request.url.host == "api.crossref.org"]
    assert len(asked) == crossref_asked
    (line,) = [message for message in caplog.messages if "the search's calls" in message]
    assert said in line
    assert pages_read_at and pages_read_at[0] <= 15.0


def test_a_cut_job_no_provider_answers_says_the_search_is_down(cut_world: CutWorkerWorld) -> None:
    cut_world.providers.status = 400
    cut_world.queue()

    assert cut_world.run().failure is CutFailure.SEARCH_UNAVAILABLE


# ------------------------------------------------------------------------------------------------
# Nothing of the student's, or of the article's, in a log or an audit record
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("link", [None, NEWS_PAGE], ids=["sentence", "link"])
@pytest.mark.parametrize("broken", [False, True], ids=["done", "broken"])
def test_no_cut_job_log_line_or_audit_record_holds_a_word_of_the_job_or_its_card(
    cut_world: CutWorkerWorld,
    link: str | None,
    broken: bool,
    own_root_logger: logging.Logger,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Nor does what `scripts/add_up_finds.py` prints of the log, each job's line of counts read."""
    stream = StringIO()
    configure_worker_logging(stream)
    own_root_logger.setLevel(logging.DEBUG)
    if broken:
        # An error that quotes all of it, as a validation error or a bad response could.
        cut_world.bedrock.raises = RuntimeError(f"{SENTENCE} {NEWS_PAGE} mammoth surrogate")
    cut_world.queue(link=link)

    job = cut_world.run()

    saved = tmp_path / "log.json"
    saved.write_text(json.dumps({"events": [{"message": said} for said in stream.getvalue().splitlines()]}))
    assert add_up_finds.main(["--json", str(saved)]) == 0
    printed = capsys.readouterr()
    assert json.loads(printed.out)["web"]["ended"] == {"UNEXPECTED_ERROR" if broken else "COMPLETE": 1}
    records = json.dumps(cut_world.audit_records())
    written = "".join((stream.getvalue(), printed.out, printed.err, records)).lower()
    assert JOB_ID in written
    assert ("runtimeerror" in written) is broken
    assert job.state is (CutState.FAILED if broken else CutState.DONE)
    for word in (
        SENTENCE.lower(),
        "autonomous",
        "threshold",
        "escalation risk",
        "health insurance",
        "whitfield",
        "dailymeridian",
        "mammoth",
        "surrogate",
        "second paragraph",
        OPENALEX_KEY.lower(),
        API_DATA_GOV_KEY.lower(),
        "http",
    ):
        assert word not in written, word


def test_a_cut_jobs_directory_is_gone_when_it_ends(
    cut_world: CutWorkerWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    cut_world.queue()
    cut_world.run()

    assert list(tmp_path.iterdir()) == []


def test_a_cut_job_older_than_its_week_is_not_claimed(cut_world: CutWorkerWorld) -> None:
    cut_world.queue()
    cut_world.passed = timedelta(days=8)
    worker = cut_world.worker()

    cut_world.run(worker)

    assert cut_world.bedrock.calls == []
    assert cut_world.stored().state is CutState.QUEUED
