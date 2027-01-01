"""One pipeline: the worker cuts the card `debate-research find` cuts (`v1-e42-t02`, ADR-0021 (1)).

The worker's composition root wires the CLI's services a second time, since one delivery package may not
import another. So a setting or stage could go missing from one of them. Here the same sentence, on the same
recorded pages and the same scripted Bedrock, goes through both real composition roots: every model call must
match in its route, prompt version and variables, and the two cards must match in every field a run does not
number for itself. The CLI runs with the worker's own `config/cut_worker.toml` values, given as `DEBATE_*`.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path
from typing import Any, Final

import httpx
import pytest
from typer.testing import CliRunner

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_core.evidence.docx_manifest_part import embedded_manifest_bytes
from debate_core.integrations import bedrock

from .arxiv_paper import ABSTRACT, PDF_LINK, ROBOTS, arxiv_transport
from .cover_sheet_paper import PAPER_LINK, cover_sheet_transport
from .cut_worker_world import (
    API_DATA_GOV_KEY,
    JOB_ID,
    JOURNAL_PDF,
    NEWS_PAGE,
    OPENALEX_KEY,
    REPOSITORY_ROOT,
    SENTENCE,
    THINK_TANK_PAGE,
    TOPIC,
    CutWorkerWorld,
)

ULID: Final = re.compile(r"[0-9A-HJKMNP-TV-Z]{26}")
"""An id a run makes for itself: a card's, a span's, a snapshot's, and the owner's."""


def comparable(value: Any) -> Any:
    """`value` without its run's own ids and times."""
    if isinstance(value, dict):
        fields: dict[str, Any] = value
        return {name: comparable(inner) for name, inner in fields.items() if not name.endswith("_at")}
    if isinstance(value, list):
        items: list[Any] = value
        return [comparable(inner) for inner in items]
    return "an id" if isinstance(value, str) and ULID.fullmatch(value) else value


def give_the_cli_the_workers_settings(monkeypatch: pytest.MonkeyPatch, data_dir: Path) -> None:
    for name in [name for name in os.environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_MODEL_MODE", "live")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(data_dir))
    monkeypatch.setenv("DEBATE_MODELS__PROVIDER", "bedrock")
    monkeypatch.setenv("DEBATE_PROVIDERS__OPENALEX_API_KEY", OPENALEX_KEY)
    monkeypatch.setenv("DEBATE_PROVIDERS__API_DATA_GOV_KEY", API_DATA_GOV_KEY)
    written = tomllib.loads((REPOSITORY_ROOT / "config" / "cut_worker.toml").read_text(encoding="utf-8"))
    for section, values in written.items():
        for name, value in values.items():
            text = value if isinstance(value, str) else json.dumps(value)
            monkeypatch.setenv(f"DEBATE_{section.upper()}__{name.upper()}", text)


def give_the_cli_the_workers_outside(
    cut_world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch, data_dir: Path
) -> None:
    """The worker's settings, pages, providers and scripted Bedrock, under the CLI's own composition root."""
    give_the_cli_the_workers_settings(monkeypatch, data_dir)
    monkeypatch.setattr(bedrock, "bedrock_router_factory", cut_world.bedrock.factory)
    build = ServiceContainer.__init__

    def with_seams(self: ServiceContainer, **arguments: Any) -> None:
        build(self, **arguments)
        # The test profile's $0 a day would refuse every live call; no variable can say "no limit".
        models = self.settings.models.model_copy(update={"budget_usd_daily": None})
        self.override("settings", self.settings.model_copy(update={"models": models}))
        self.override("clock", lambda: cut_world.now)
        self.override("article_fetch_transport", cut_world.pages)
        self.override("crossref_transport", httpx.MockTransport(cut_world.crossref.handle))
        self.override("discovery_transport", httpx.MockTransport(cut_world.providers.handle))

    monkeypatch.setattr(ServiceContainer, "__init__", with_seams)


@pytest.mark.parametrize(
    ("page", "asks_for_credentials"),
    [(None, True), (NEWS_PAGE, True), (THINK_TANK_PAGE, False), (JOURNAL_PDF, False)],
)
def test_a_cut_job_cuts_the_card_find_cuts(
    cut_world: CutWorkerWorld,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    page: str | None,
    asks_for_credentials: bool,
) -> None:
    """On every page found together, and on each page found alone: a report, a news page, a PDF with a DOI.

    `find` asks `cite.choose` about every cite, and the worker only for a confirmed author's credentials
    (v1-e42-t10). The report's and the PDF's cites give it none to ask about, and no other call differs."""
    cut_world.providers.only_page = page
    cut_world.queue()
    cut_world.run()
    workers_calls = list(cut_world.bedrock.calls)
    manifest = cut_world.results.read_manifest(JOB_ID)
    assert manifest is not None
    cut_world.bedrock.calls.clear()

    give_the_cli_the_workers_outside(cut_world, monkeypatch, tmp_path / "data")
    out = tmp_path / "bundle.docx"
    result = CliRunner().invoke(
        create_app(), ["find", SENTENCE, "--topic", TOPIC, "--cards", "1", "--output", str(out)]
    )

    assert result.exit_code == 0, result.output
    finds_calls = list(cut_world.bedrock.calls)
    assert finds_calls[-1].prompt == "cite.choose@1.1.0"
    assert workers_calls == (finds_calls if asks_for_credentials else finds_calls[:-1])
    (workers_card,) = json.loads(manifest)["cards"]
    cli_card = json.loads(out.with_name("bundle.manifest.json").read_text(encoding="utf-8"))["cards"][0]
    assert workers_card["verification_status"] == "VERIFIED"
    assert comparable(workers_card) == comparable(cli_card)


def cut_both_ways(
    cut_world: CutWorkerWorld, link: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Any, dict[str, Any], dict[str, Any], list[str]]:
    """The worker's job, its card and the `cut` command's for the same `link`, and the worker's requests."""
    cut_world.queue(link=link)
    job = cut_world.run()
    workers_requests = list(cut_world.pages.requested)
    manifest = cut_world.results.read_manifest(JOB_ID)
    assert manifest is not None
    cut_world.pages.requested.clear()

    give_the_cli_the_workers_outside(cut_world, monkeypatch, tmp_path / "data")
    out = tmp_path / "card.docx"
    result = CliRunner().invoke(create_app(), ["cut", link, "--need", SENTENCE, "--output", str(out)])

    assert result.exit_code == 0, result.output
    (workers_card,) = json.loads(manifest)["cards"]
    embedded = embedded_manifest_bytes(out.read_bytes())
    assert embedded is not None
    (cli_card,) = json.loads(embedded)["cards"]
    return job, workers_card, cli_card, workers_requests


def the_same_cite(workers_card: dict[str, Any], cli_card: dict[str, Any]) -> dict[str, tuple[Any, bool]]:
    """What the two cards' cite says and whether it is verified, once every field is seen to be the same."""
    workers_cite, cli_cite = workers_card["citation"], cli_card["citation"]
    # When each run fetched the PDF. No other field may differ, `published_at` among them.
    assert workers_cite.pop("accessed_at") and cli_cite.pop("accessed_at")
    assert workers_cite == cli_cite
    return {
        name: (workers_cite[name]["value"], workers_cite[name]["verified"])
        for name in ("authors", "title", "publication", "published_at")
    }


def test_a_cut_job_cites_an_arxiv_pdf_as_the_cut_command_cites_it(
    cut_world: CutWorkerWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e42-t33`: both read the paper's abstract page, and every field of the two cites is the same."""
    cut_world.pages = arxiv_transport()
    job, workers_card, cli_card, workers_requests = cut_both_ways(cut_world, PDF_LINK, tmp_path, monkeypatch)
    assert the_same_cite(workers_card, cli_card) == {
        "authors": (["Mara Quell", "Tobin Asher"], True),
        "title": ("Counting Tides with Small Models", True),
        "publication": ("arXiv:2403.98765v2", True),
        "published_at": ("2024-03-04T00:00:00Z", True),
    }
    assert (workers_card["verification_status"], job.cite_gaps) == ("VERIFIED", ())
    assert workers_requests == cut_world.pages.requested == [ROBOTS, PDF_LINK, ABSTRACT]


def test_a_cut_job_cites_a_pdf_with_a_cover_sheet_as_the_cut_command_cites_it(
    cut_world: CutWorkerWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`v1-e09-t88`: both take the cite from the cover, and neither the upload's folder nor the file's day."""
    cut_world.pages = cover_sheet_transport()
    job, workers_card, cli_card, _ = cut_both_ways(cut_world, PAPER_LINK, tmp_path, monkeypatch)
    assert the_same_cite(workers_card, cli_card) == {
        "authors": (["Mara Quell", "Tobin Asher"], True),
        "title": ("Counting Tides with Small Models", True),
        "publication": ("Harbor Journal of Tides", True),
        "published_at": ("2018-01-01T00:00:00Z", True),
    }
    assert (workers_card["verification_status"], job.cite_gaps) == ("VERIFIED", ())
