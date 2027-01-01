"""A web card's credentials, written by `cite.choose` while a version is promoted (`v1-e42-t10`, ac2 and ac3).

The step's own rules are tested in debate_core, and so is every way it can fail in a job
(`test_cut_job_runner.py`). Here is what only the whole worker can show: that it is wired to take the
credentials alone from the article alone, which model it asks, and that no cut passes its $0.75. The article
is made up. A test sets the promoted version itself, so that it holds with and without the pin.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.http.cassettes import transport_with_page

from debate_core.application import citation_service, cite_choice
from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import UNKNOWN_COST, CutJob, CutState
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD
from debate_core.application.errors import ProviderUnavailable
from debate_core.domain import Card, CitationFieldSource
from debate_core.domain.model_contracts import ModelPrompt
from debate_core.evidence.manifest import CardManifest

from .cut_worker_world import (
    ANTHROPIC_KEY,
    ANTHROPIC_PARAMETER,
    BUCKET,
    ENVIRONMENT,
    JOB_ID,
    TABLE,
    CutWorkerWorld,
)
from .test_cut_job_anthropic import CARD_ROUTES, files_routed

HAIKU: Final = "anthropic.claude-haiku-4-5-20251001-v1:0"
ARTICLE: Final = "https://tidewater.example/briefs/harbor-dredging"
ROBOTS: Final = "https://tidewater.example/robots.txt"
PAGE: Final = b"""<!DOCTYPE html><html><head><title>Silt Rises in Quarry Harbor</title>
<meta name="author" content="Mara Quell"><meta property="og:site_name" content="Tidewater Briefs">
<meta property="og:title" content="Silt Rises in Quarry Harbor">
<meta property="article:published_time" content="2019-06-10T08:00:00Z">
<script type="application/ld+json">{"@type": "Article", "datePublished": "2019-06-03"}</script></head>
<body><article>
<h1>Silt Rises in Quarry Harbor</h1>
<div class="byline">By <a rel="author" href="/people/mara-quell">Mara Quell</a></div>
<p>Dredging crews left Quarry Harbor in the spring, and the channel has grown shallower every month since.</p>
<p>Every ship that waits outside the harbor for a high tide loses a day of trade. The port counted forty such
days last winter, and it expects more of them this year.</p>
<p>The harbor board meets again in the autumn to choose between a new channel and a smaller port.</p>
<p>Neither choice is cheap. A new channel needs four years of digging, and a smaller port sends the largest
ships up the coast to a rival that has already deepened its own berths.</p>
<p>The board asked for one more survey of the silt before it votes, and the survey starts in the first week of
September, when the summer ferries stop running and the crews can work through the day.</p>
<p>Mara Quell is a senior fellow at the Tidewater Institute.</p>
</article></body></html>"""
CREDENTIALS: Final = "senior fellow at the Tidewater Institute"


def states(quals: str) -> Any:
    """An answer that gives the author `quals`, names the region of the page that has them, and picks another
    of the page's dates than the cite's own."""

    def answer(prompt: ModelPrompt) -> dict[str, Any]:
        regions = str(prompt.variables["regions"]).split("\n[")
        [number, *_] = [place for place, text in enumerate(regions, start=1) if CREDENTIALS in text]
        return {
            "date_candidate": 2,
            "quals": [{"author": 1, "quals": quals, "regions": [number]}],
        }

    return answer


GOOD: Final = states(CREDENTIALS)
REFUSED: Final = states("professor of hydrology at Saltmarsh University")
"""Words the article never says, so the answer is repaired once and then left out."""


@pytest.fixture
def world(cut_world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch) -> CutWorkerWorld:
    """The worker with the step turned on, and one article to cut."""
    monkeypatch.setattr(cite_choice, "PROMOTED_CITE_CHOOSE_VERSION", "1.1.0")
    cut_world.pages = transport_with_page(ARTICLE, PAGE)
    cut_world.bedrock.cite = GOOD
    return cut_world


def cut(world: CutWorkerWorld) -> tuple[CutJob, Card]:
    """The article's job, on an empty table, and its card."""
    world.dynamodb.delete_item(TableName=TABLE, Key={"pk": {"S": f"JOB#{JOB_ID}"}, "sk": {"S": "JOB"}})
    world.queue(link=ARTICLE)
    job = world.run()
    return job, manifest_of(world).cards[0]


def manifest_of(world: CutWorkerWorld) -> CardManifest:
    stored = world.results.read_manifest(JOB_ID)
    assert stored is not None
    return CardManifest.model_validate_json(stored)


def cite_calls(world: CutWorkerWorld) -> list[str]:
    """The model of every call after the card's own two."""
    chosen, marked, *cite = world.bedrock.calls
    assert (chosen.prompt, marked.prompt) == ("card.select@1.1.0", "card.markup@2.0.0")
    return [f"{call.prompt} on {call.model}" for call in cite]


def test_a_web_card_has_the_credentials_its_article_states_once_a_version_is_promoted(
    world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch
) -> None:
    """ac2 and ac4. Nothing else in its cite changes, though the answer picks another date."""
    job, card = cut(world)

    written = card.citation.author_credentials
    assert (job.state, job.cite_gaps) == (CutState.DONE, ())
    assert (written.value, written.source, written.verified) == (
        CREDENTIALS,
        CitationFieldSource.MODEL,
        False,
    )
    assert cite_calls(world) == [f"cite.choose@1.1.0 on {HAIKU}"]
    shown = FinishedCard.of(card, manifest_of(world).snapshots[0])
    assert f"{CREDENTIALS} (as of 2019)" in shown.cite
    file = world.s3.get_object(Bucket=BUCKET, Key=f"jobs/{JOB_ID}/card.docx")["Body"].read()
    with zipfile.ZipFile(io.BytesIO(file)) as document:
        printed = document.read("word/document.xml").decode()
    assert "Tidewater Institute" in printed and "unverified" not in printed

    monkeypatch.setattr(cite_choice, "PROMOTED_CITE_CHOOSE_VERSION", None)
    world.bedrock.calls.clear()
    job_before, before = cut(world)

    assert (job_before.state, cite_calls(world)) == (CutState.DONE, [])
    assert before.citation.author_credentials.value is None
    without = {"author_credentials": before.citation.author_credentials, "credentials_dated": ()}
    kept = card.citation.evolve(**without, accessed_at=before.citation.accessed_at)
    assert kept == before.citation


def test_a_web_cut_asks_for_no_page_its_article_links_to_when_the_article_gives_no_credentials(
    world: CutWorkerWorld,
) -> None:
    """The byline links to the author's own page, which the coach's cut would read."""
    bare = PAGE.replace(f"<p>Mara Quell is a {CREDENTIALS}.</p>".encode(), b"")
    assert bare != PAGE
    world.pages = transport_with_page(ARTICLE, bare)
    world.bedrock.cite = None

    job, card = cut(world)

    assert (job.state, card.citation.author_credentials.value) == (CutState.DONE, None)
    assert world.pages.requested == [ROBOTS, ARTICLE]


@pytest.mark.parametrize("routes", ["", CARD_ROUTES], ids=["todays-routes", "card-prompts-at-anthropic"])
def test_a_web_cards_cite_and_its_repair_are_asked_only_of_amazons_haiku(
    world: CutWorkerWorld, tmp_path: Path, routes: str
) -> None:
    """On prod's committed routing file, which this fails for if it sends either anywhere else, and on that
    file once the card's own prompts go to Anthropic."""
    world.set_parameter(ANTHROPIC_PARAMETER, ANTHROPIC_KEY)
    environment = files_routed(tmp_path, routes) if routes else ENVIRONMENT
    world.bedrock.cite = REFUSED
    world.queue(link=ARTICLE, sent_to=ModelCompany.ANTHROPIC if routes else ModelCompany.AMAZON)

    job = world.run(world.worker(environment=environment))

    assert job.state is CutState.DONE
    cites = [call for call in world.bedrock.calls if not call.prompt.startswith("card.")]
    assert [(call.prompt.split("@")[0], call.model) for call in cites] == [
        ("cite.choose", HAIKU),
        ("model.repair", HAIKU),
    ]
    assert len(world.anthropic.requests) == (2 if routes else 0), "the card's own two"


@pytest.mark.parametrize(
    ("cite", "calls"),
    [(REFUSED, 2), (ProviderUnavailable("bedrock", "no answer"), 1), (None, 0)],
    ids=["refused-after-its-repair", "unavailable", "the-reader-breaks"],
)
def test_a_web_card_keeps_its_harvested_cite_when_the_step_fails(
    world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch, cite: Any, calls: int
) -> None:
    """ac2: the card is given all the same. A call that may have been billed leaves the cost unknown."""
    world.bedrock.cite = cite
    if cite is None:

        def breaks(*_: object, **__: object) -> None:
            raise ValueError("Every ship that waits")

        monkeypatch.setattr(citation_service, "cite_regions", breaks)

    job, card = cut(world)

    assert (job.state, job.failure, job.cite_gaps) == (CutState.DONE, None, ())
    assert len(cite_calls(world)) == calls
    assert (card.citation.authors.value, card.citation.authors.verified) == (("Mara Quell",), True)
    assert card.citation.author_credentials.value is None
    assert (job.cost == UNKNOWN_COST) is isinstance(cite, ProviderUnavailable)


@pytest.mark.parametrize(("left", "calls"), [(50_000, 2), (30_000, 1), (15_000, 0)])
def test_a_cut_near_its_limit_never_passes_it_for_its_credentials(
    world: CutWorkerWorld, left: int, calls: int
) -> None:
    """ac3. The card's own calls leave `left` millionths of a dollar of the $0.75. The cite call and its
    repair each bill all the answer they may write, and a call that might not fit is not sent."""
    world.bedrock.cite = REFUSED
    marking = 403_500 - left
    world.bedrock.billed = {
        "card.select": (105_000, 0),
        "card.markup": (marking * 10 // 33, 0),
        "cite.choose": (7_000, 2_048),
    }

    job, card = cut(world)

    assert (job.state, job.failure) == (CutState.DONE, None)
    assert card.citation.author_credentials.value is None
    assert len(cite_calls(world)) == calls
    assert job.cost is not None and job.cost.microusd is not None
    spent = RESERVED_MICROUSD - left + calls * 18_964
    assert job.cost.microusd == pytest.approx(spent, abs=3)
    assert job.cost.microusd <= RESERVED_MICROUSD
