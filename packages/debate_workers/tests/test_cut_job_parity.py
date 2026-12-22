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
from debate_core.integrations import bedrock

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


@pytest.mark.parametrize("page", [None, NEWS_PAGE, THINK_TANK_PAGE, JOURNAL_PDF])
def test_a_cut_job_cuts_the_card_find_cuts(
    cut_world: CutWorkerWorld, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, page: str | None
) -> None:
    """On every page found together, and on each page found alone: a report, a news page, a PDF with a DOI."""
    cut_world.providers.only_page = page
    cut_world.queue()
    cut_world.run()
    workers_calls = list(cut_world.bedrock.calls)
    manifest = cut_world.results.read_manifest(JOB_ID)
    assert manifest is not None
    cut_world.bedrock.calls.clear()

    give_the_cli_the_workers_settings(monkeypatch, tmp_path / "data")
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
    out = tmp_path / "bundle.docx"
    result = CliRunner().invoke(
        create_app(), ["find", SENTENCE, "--topic", TOPIC, "--cards", "1", "--output", str(out)]
    )

    assert result.exit_code == 0, result.output
    assert cut_world.bedrock.calls == workers_calls
    (workers_card,) = json.loads(manifest)["cards"]
    cli_card = json.loads(out.with_name("bundle.manifest.json").read_text(encoding="utf-8"))["cards"][0]
    assert workers_card["verification_status"] == "VERIFIED"
    assert comparable(workers_card) == comparable(cli_card)
