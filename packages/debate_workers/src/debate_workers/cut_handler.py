"""The cut worker's Lambda entry point: `debate_workers.cut_handler.handler` (`v1-e42-t02`).

The tub's function invokes it asynchronously with `{"job_id": "<32 hex>"}` and nothing else (ADR-0021 (1)).
The worker is built on the first event a process handles, and its settings are checked then.

It answers with the job's outcome, or `not-claimed` for a job that is unknown, already claimed or too old,
which is how the deploy script proves that an image starts without paying for a model call. A failure
nobody expected is raised as :class:`CutWorkerFailed`, which names the exception's type and place alone:
Lambda's runtime prints what a handler raises, message and all.
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Mapping
from functools import cache
from typing import Final

from debate_core.application.cut_jobs.record import is_job_id
from debate_core.application.cut_jobs.runner import describe_failure
from debate_workers.configuration import CutWorkerConfiguration
from debate_workers.container import CutWorker
from debate_workers.worker_logging import configure_worker_logging

__all__ = ["ANTHROPIC_KEY_CHECK", "NOT_CLAIMED", "CutWorkerFailed", "handler"]

logger = logging.getLogger(__name__)

NOT_CLAIMED: Final = "not-claimed"
ANTHROPIC_KEY_CHECK: Final = "anthropic-key"
"""What the deploy script's `--check-anthropic-key` asks for, as `{"check": "anthropic-key"}`."""


class CutWorkerFailed(Exception):
    """The worker could not start, or could not try to claim its job."""


@cache
def _worker() -> CutWorker:
    return CutWorker(CutWorkerConfiguration.from_environment(os.environ))


def handler(event: Mapping[str, object], context: object) -> dict[str, str]:
    """Run the job `event` names to its end."""
    configure_worker_logging()
    try:
        worker = _worker()
        if event.get("check") == ANTHROPIC_KEY_CHECK:
            return {"anthropic": asyncio.run(worker.check_anthropic_key())}
        job_id = str(event.get("job_id", ""))
        job = asyncio.run(worker.run(job_id)) if is_job_id(job_id) else None
        if job is None:
            return {"outcome": NOT_CLAIMED}
        return {"outcome": job.failure.value if job.failure is not None else job.state.value}
    except Exception as problem:
        failure = describe_failure(problem)
    logger.error("the cut worker failed: %s", failure)
    # Raised outside the handler above, so it carries no other exception for the runtime to print.
    raise CutWorkerFailed(failure)
