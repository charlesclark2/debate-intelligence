"""One cut job through the worker as it is deployed: its settings, wiring and AWS adapters (`v1-e42-t02`).

`cut_worker_world.py` says what is recorded and what is scripted. What the job's rules are is tested in
debate_core (`test_cut_job_runner.py`); here is what only the whole worker can show.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from datetime import timedelta
from io import StringIO
from pathlib import Path
from typing import Any

import httpx
import pytest
from tests.fixtures.card.card_world import paragraphs_of
from tests.fixtures.http.cassettes import transport_with_page
from tests.fixtures.pdf_pages.journal_pages import DECLARES_A_PDF, HELP, PDF_ADDRESS, VIEWER, article_page

from debate_core.application import card_selection
from debate_core.application.cut_jobs.record import UNKNOWN_COST, CutFailure, CutJob, CutState
from debate_core.application.cut_jobs.runner import WEB_CUT_OWNER_ID
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.settings import ConfigurationError
from debate_core.domain import Card, VerificationStatus
from debate_core.evidence.card_types import CardType
from debate_core.evidence.docx_manifest_part import embedded_manifest_bytes
from debate_core.evidence.manifest import CardManifest
from debate_core.retrieval.passage_check import PassageCounts
from debate_workers.worker_logging import configure_worker_logging

from .cut_worker_world import (
    API_DATA_GOV_KEY,
    API_DATA_GOV_PARAMETER,
    BUCKET,
    ENVIRONMENT,
    JOB_ID,
    NEWS_PAGE,
    OPENALEX_KEY,
    OPENALEX_PARAMETER,
    PAYWALLED_PAGE,
    REPOSITORY_ROOT,
    SENTENCE,
    TABLE,
    TOPIC,
    CutWorkerWorld,
)

DOCUMENT, MANIFEST = f"jobs/{JOB_ID}/card.docx", f"jobs/{JOB_ID}/card.json"
CARD_CALLS = ["card.select", "card.markup"]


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
    card = the_card(cut_world)
    assert card.verification_status is VerificationStatus.VERIFIED
    assert card.owner_id == WEB_CUT_OWNER_ID
    assert cut_world.stored_files() == [DOCUMENT, MANIFEST]
    assert prompts(cut_world) == ["search.claim", *CARD_CALLS]
    assert cut_world.pages.unrecorded == []


def test_a_cut_job_from_a_link_cuts_that_page_and_searches_nothing(cut_world: CutWorkerWorld) -> None:
    cut_world.queue(link=NEWS_PAGE)

    job = cut_world.run()

    assert job.state is CutState.DONE
    assert the_card(cut_world).verification_status is VerificationStatus.VERIFIED
    assert prompts(cut_world) == CARD_CALLS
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
    assert [call.prompt for call in cut_world.bedrock.calls] == ["card.select@1.4.0", "card.markup@2.0.0"]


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


def files_with(tmp_path: Path, **replaced: tuple[str, str]) -> dict[str, str]:
    """The function's environment, over a copy of `config/` and `prompts/` with parts of files replaced."""
    root = tmp_path / "files"
    for name in ("config", "prompts"):
        shutil.copytree(REPOSITORY_ROOT / name, root / name)
    for name, (old, new) in replaced.items():
        path = root / "config" / {"routing": "model_routing.prod.yaml", "settings": "cut_worker.toml"}[name]
        text = path.read_text(encoding="utf-8")
        assert old in text
        path.write_text(text.replace(old, new), encoding="utf-8")
    return {**ENVIRONMENT, "TUB_CUT_FILES_ROOT": str(root)}


@pytest.mark.parametrize(
    "route",
    [
        "provider: claude_platform_aws\n    model_id: claude-haiku-4-5\n    region: us-east-1",
        "provider: anthropic_api\n    model_id: claude-haiku-4-5",
    ],
    ids=["claude-platform-on-aws", "anthropic"],
)
def test_a_cut_job_worker_does_not_start_on_a_route_that_is_not_bedrocks(
    cut_world: CutWorkerWorld, tmp_path: Path, route: str
) -> None:
    cut_world.queue()
    bedrock = (
        "provider: bedrock\n    model_id: anthropic.claude-haiku-4-5-20251001-v1:0\n"
        "    inference_profile: us.anthropic.claude-haiku-4-5-20251001-v1:0\n    region: us-east-1"
    )
    environment = files_with(tmp_path, routing=(bedrock, route))

    with pytest.raises(ConfigurationError, match="runs on Bedrock alone"):
        cut_world.worker(environment=environment)

    assert cut_world.stored().state is CutState.QUEUED
    assert cut_world.bedrock.calls == []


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
    cut_world: CutWorkerWorld, link: str | None, broken: bool, own_root_logger: logging.Logger
) -> None:
    stream = StringIO()
    configure_worker_logging(stream)
    own_root_logger.setLevel(logging.DEBUG)
    if broken:
        # An error that quotes all of it, as a validation error or a bad response could.
        cut_world.bedrock.raises = RuntimeError(f"{SENTENCE} {NEWS_PAGE} mammoth surrogate")
    cut_world.queue(link=link)

    job = cut_world.run()

    written = (stream.getvalue() + json.dumps(cut_world.audit_records())).lower()
    assert JOB_ID in written
    assert ("runtimeerror" in written) is broken
    assert job.state is (CutState.FAILED if broken else CutState.DONE)
    for word in (
        SENTENCE.lower(),
        "autonomous",
        "threshold",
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
