"""A sentence's cut goes on past an article too long for its $0.75, in the whole worker (`v1-e42-t34`).

The walk's and the job's rules are tested in debate_core. Here is what only the whole worker can show: that it
is wired to go on, by the committed prices, through the real guard. The first page the search finds is made
up, and its words are no one's English, so the guard counts one token for each byte of them.
"""

from __future__ import annotations

import json
import logging
from io import StringIO
from typing import Any, Final

import pytest
from tests.fixtures.card.every_page_router import EVERY_PAGE_SELECTION
from tests.fixtures.http.cassettes import transport_with_page

from debate_core.application.cut_jobs.record import CutFailure, CutJob, CutState
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, job_day
from debate_core.application.find_stages import FindLine
from debate_workers.worker_logging import configure_worker_logging

from .cut_worker_world import JOB_ID, JOURNAL_PDF, NEWS_PAGE, TABLE, CutWorkerWorld

LONG_WORDS: Final = "Quarry silt ledger dredge mooring harbor tonnage berth shoal"


def page_of(paragraphs: int) -> bytes:
    """A made-up article of about 1,000 characters a paragraph."""
    said = "".join(f"<p>Entry {n} {' '.join([LONG_WORDS] * 16)}.</p>" for n in range(paragraphs))
    return (
        '<!DOCTYPE html><html><head><title>Ledger of Silt</title><meta name="author" content="Mara Quell">'
        '<meta property="og:site_name" content="Tidewater Briefs"></head>'
        f"<body><article><h1>Ledger of Silt</h1>{said}</article></body></html>"
    ).encode()


@pytest.fixture
def long_first(cut_world: CutWorkerWorld) -> CutWorkerWorld:
    """The first article a search finds needs about $0.77 for its first call. Two of the next give no text,
    and then comes a journal's short PDF."""
    cut_world.pages = transport_with_page(NEWS_PAGE, page_of(150))
    return cut_world


def item_of(world: CutWorkerWorld) -> dict[str, Any]:
    key = {"pk": {"S": f"JOB#{JOB_ID}"}, "sk": {"S": "JOB"}}
    return world.dynamodb.get_item(TableName=TABLE, Key=key)["Item"]


def run_again(world: CutWorkerWorld) -> CutJob:
    """A sentence's job on a table with no other, and the calls of it alone."""
    world.dynamodb.delete_item(TableName=TABLE, Key={"pk": {"S": f"JOB#{JOB_ID}"}, "sk": {"S": "JOB"}})
    world.bedrock.calls.clear()
    world.queue()
    return world.run()


def line_in(said: str) -> FindLine:
    (line,) = [one.split(": stages: ")[1] for one in said.splitlines() if ": stages: " in one]
    return FindLine.model_validate_json(line)


def test_a_sentences_cut_passes_over_an_article_too_long_and_gives_a_card_from_the_next(
    long_first: CutWorkerWorld, own_root_logger: logging.Logger
) -> None:
    """ac1. The too long one costs nothing, is counted in its own stage and not as one with no text, and
    leaves no word of itself in the log."""
    stream = StringIO()
    configure_worker_logging(stream)
    long_first.queue()

    job = long_first.run()

    assert (job.state, job.failure) == (CutState.DONE, None)
    manifest = long_first.results.read_manifest(JOB_ID)
    assert manifest is not None
    (card,) = json.loads(manifest)["cards"]
    assert JOURNAL_PDF in json.dumps(card["citation"])
    asked = [call.prompt.split("@")[0] for call in long_first.bedrock.calls]
    assert asked == ["search.claim", "card.select", "card.markup"], "no call for the first was sent"
    assert "Quarry" not in long_first.bedrock.calls[1].variables

    said = stream.getvalue()
    articles = line_in(said).model_dump(mode="json")["articles"]
    stages = articles["not_opened"] | {name: sum(of.values()) for name, of in articles["read"].items()}
    assert {name: count for name, count in stages.items() if count} == {
        "money_refused": 1,
        "paywall": 1,
        "robots_rule": 1,
        "card_verified": 1,
    }
    assert articles["tried"] == sum(stages.values()) == 4
    assert articles["found"] == articles["tried"] + articles["not_reached"]
    assert said.count("no text to cut") == 2, "the two that were not read, and not the too long one"
    for word in (*LONG_WORDS.split(), "Ledger of Silt", "dailymeridian", "synthetic-conservation", "://"):
        assert word.lower() not in said.lower(), word


def test_the_record_of_a_cut_that_passed_one_article_over_is_an_ordinary_ones(
    long_first: CutWorkerWorld,
) -> None:
    """ac4. The table has the same attributes with the same values, but for the times and the cost, as for a
    cut that had the PDF alone: so a tub of any age reads it as it reads that one."""
    assert run_again(long_first).state is CutState.DONE
    passed_over = item_of(long_first)

    long_first.providers.only_page = JOURNAL_PDF
    assert run_again(long_first).state is CutState.DONE
    ordinary = item_of(long_first)

    assert passed_over.keys() == ordinary.keys()
    differ = {name for name in ordinary if passed_over[name] != ordinary[name]}
    assert {name for name in differ if not name.endswith("_at") and name not in {"claim_id", "expires"}} == (
        set()
    ), "and nothing of the article passed over"


@pytest.mark.parametrize(
    ("tokens", "selects"), [(136_000, 2), (137_400, 1)], ids=["a-card-still-fits", "no-card-fits"]
)
def test_a_sentences_cut_goes_on_while_the_least_a_card_needs_is_left_and_then_ends_at_its_limit(
    long_first: CutWorkerWorld, tokens: int, selects: int
) -> None:
    """ac2. The PDF does not support the sentence, and its call leaves $0.2996 or $0.2949 of the
    $0.75. A card needs $0.2973. What the job ends as, and its count, are the spending limit's either way."""
    tangential = EVERY_PAGE_SELECTION["tag"] | {"need_alignment": "tangential"}
    long_first.bedrock.selection = {**EVERY_PAGE_SELECTION, "tag": tangential}
    long_first.bedrock.billed = {"card.select": (tokens, 0)}
    long_first.queue()

    job = long_first.run()

    assert (job.state, job.failure) == (CutState.FAILED, CutFailure.LIMIT_REACHED)
    assert [call.prompt for call in long_first.bedrock.calls].count("card.select@1.1.0") == selects
    tally, _ = long_first.jobs.team_day(job_day(long_first.now))
    assert job.cost is not None
    assert (tally.cuts, tally.committed_microusd) == (0, job.cost.microusd)
    if selects == 1:
        assert tally.committed_microusd <= RESERVED_MICROUSD
