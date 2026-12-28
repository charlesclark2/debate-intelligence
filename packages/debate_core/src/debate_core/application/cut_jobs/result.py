"""A finished job's card, read from the result the worker wrote (`v1-e42-t04`)."""

from __future__ import annotations

import logging

from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.ports.cut_jobs import CoachCutResults
from debate_core.domain import VerificationStatus
from debate_core.evidence.manifest import CardManifest

__all__ = ["verified_card"]

logger = logging.getLogger(__name__)


def verified_card(results: CoachCutResults, job_id: str) -> FinishedCard | None:
    """The job's one card, when it is VERIFIED; None for a result that is missing or is anything else.

    Whose job it is, is the caller's to have checked. Raises a
    :class:`~debate_core.application.errors.StoreError` when the result cannot be read just now.
    """
    content = results.read_manifest(job_id)
    if content is None:
        logger.warning("cut job %s is done and has no result", job_id)
        return None
    try:
        manifest = CardManifest.model_validate_json(content)
    except ValueError:
        # The library's message quotes the card, so only the fact is logged.
        logger.error("cut job %s has a result that does not read", job_id)
        return None
    cards, articles = manifest.cards, manifest.snapshots
    if (len(cards), len(articles)) != (1, 1) or (
        cards[0].verification_status is not VerificationStatus.VERIFIED
    ):
        logger.error("cut job %s has a result that is not one verified card", job_id)
        return None
    return FinishedCard.of(cards[0], articles[0])
