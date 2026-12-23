"""The cut worker's world, and the credentials moto signs with."""

from __future__ import annotations

import logging
from collections.abc import Iterator

import pytest
from moto import mock_aws
from tests.fixtures.moto_evidence_bucket import aws_region as aws_region
from tests.fixtures.moto_evidence_bucket import fake_aws_credentials as fake_aws_credentials

from .cut_worker_world import CutWorkerWorld


@pytest.fixture
def cut_world(fake_aws_credentials: None, aws_region: str) -> Iterator[CutWorkerWorld]:
    """One worker's AWS, recorded pages and scripted Bedrock."""
    with mock_aws():
        yield CutWorkerWorld()


@pytest.fixture
def own_root_logger() -> Iterator[logging.Logger]:
    """The root logger, put back as it was: the worker replaces its handlers for the whole process."""
    root = logging.getLogger()
    handlers, level, raising = list(root.handlers), root.level, logging.raiseExceptions
    yield root
    root.handlers[:] = handlers
    root.setLevel(level)
    logging.raiseExceptions = raising
    logging.captureWarnings(False)
