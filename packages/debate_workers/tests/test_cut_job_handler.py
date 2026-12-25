"""The cut worker's Lambda entry point, over the real worker (`v1-e42-t02`)."""

from __future__ import annotations

import logging
import traceback
from collections.abc import Iterator
from io import StringIO
from typing import Any

import pytest

from debate_core.application.cut_jobs.record import CutState
from debate_core.application.errors import StoreUnavailable
from debate_workers import cut_handler
from debate_workers.container import CutWorker
from debate_workers.cut_handler import NOT_CLAIMED, CutWorkerFailed, handler
from debate_workers.worker_logging import configure_worker_logging

from .cut_worker_world import ENVIRONMENT, JOB_ID, NEWS_PAGE, PAYWALLED_PAGE, SENTENCE, CutWorkerWorld


@pytest.fixture
def written(own_root_logger: logging.Logger) -> StringIO:
    """What the process's log holds: the handler's own configuration finds this one in place."""
    stream = StringIO()
    configure_worker_logging(stream)
    return stream


@pytest.fixture
def deployed(
    cut_world: CutWorkerWorld, monkeypatch: pytest.MonkeyPatch, written: StringIO
) -> Iterator[list[str]]:
    """The function as Terraform sets it up, over `cut_world`; the list holds one entry per worker built."""
    for name, value in ENVIRONMENT.items():
        monkeypatch.setenv(name, value)
    built: list[str] = []

    def build(configuration: Any) -> CutWorker:
        built.append(configuration.table)
        return CutWorker(configuration, cut_world.seams())

    monkeypatch.setattr(cut_handler, "CutWorker", build)
    _forget_the_worker()
    yield built
    _forget_the_worker()


def _forget_the_worker() -> None:
    cut_handler._worker.cache_clear()  # pyright: ignore[reportPrivateUsage]


@pytest.mark.parametrize(("link", "outcome"), [(NEWS_PAGE, "DONE"), (PAYWALLED_PAGE, "ARTICLE_NOT_READABLE")])
def test_the_cut_job_handler_runs_the_job_it_is_given(
    cut_world: CutWorkerWorld, deployed: list[str], link: str, outcome: str
) -> None:
    cut_world.queue(link=link)

    assert handler({"job_id": JOB_ID}, None) == {"outcome": outcome}
    assert handler({"job_id": JOB_ID}, None) == {"outcome": NOT_CLAIMED}

    assert cut_world.stored().state is (CutState.DONE if outcome == "DONE" else CutState.FAILED)
    assert deployed == ["cut-jobs-test"], "one worker for the whole process"


@pytest.mark.parametrize(
    "event",
    [
        {},
        {"job_id": ""},
        {"job_id": None},
        {"job_id": "../" + JOB_ID},
        {"job_id": JOB_ID + "\n"},
        {"id": JOB_ID},
    ],
)
def test_an_event_that_names_no_cut_job_starts_the_worker_and_runs_nothing(
    cut_world: CutWorkerWorld, deployed: list[str], event: dict[str, object]
) -> None:
    cut_world.queue()

    assert handler(event, None) == {"outcome": NOT_CLAIMED}

    assert cut_world.stored().state is CutState.QUEUED
    assert len(deployed) == 1, "the deploy's read-back must prove that the image starts"


def test_a_cut_job_handler_that_fails_raises_and_logs_no_word_of_why(
    deployed: list[str], monkeypatch: pytest.MonkeyPatch, written: StringIO
) -> None:
    async def fail(self: CutWorker, job_id: str) -> None:
        raise StoreUnavailable("UpdateItem", SENTENCE, NEWS_PAGE)

    monkeypatch.setattr(CutWorker, "run", fail)

    with pytest.raises(CutWorkerFailed) as raised:
        handler({"job_id": JOB_ID}, None)

    # What Lambda's runtime prints: the whole chain.
    printed = "".join(traceback.format_exception(raised.value)) + written.getvalue()
    assert "StoreUnavailable at test_cut_job_handler.py" in printed
    assert (raised.value.__context__, raised.value.__cause__) == (None, None)
    for word in (SENTENCE, NEWS_PAGE):
        assert word not in str(raised.value) + written.getvalue()


def test_a_cut_job_handler_whose_settings_are_missing_says_so_by_type_alone(
    deployed: list[str], monkeypatch: pytest.MonkeyPatch, written: StringIO
) -> None:
    monkeypatch.delenv("TUB_CUT_TABLE")

    with pytest.raises(CutWorkerFailed, match="ConfigurationError at configuration.py"):
        handler({"job_id": JOB_ID}, None)

    assert "ConfigurationError" in written.getvalue()


def test_the_cut_jobs_log_keeps_only_the_workers_own_lines(written: StringIO) -> None:
    logging.getLogger("httpx").warning("GET %s", NEWS_PAGE)
    logging.getLogger("debate_core.integrations.http_fetcher").error("a host")
    logging.getLogger("debate_workers_elsewhere").error("a look-alike")
    try:
        raise ValueError(SENTENCE)
    except ValueError:
        logging.getLogger("debate_workers.container").exception("a line of the worker's")

    assert written.getvalue() == "ERROR debate_workers.container: a line of the worker's\n"
