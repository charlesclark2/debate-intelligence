"""A finished job's card, read from the result the worker wrote (`v1-e42-t04`)."""

from __future__ import annotations

import logging

from debate_core.application.cut_jobs.finished_card import FinishedCard
from debate_core.application.cut_jobs.record import CutJob
from debate_core.application.ports.cut_jobs import CoachCutResults
from debate_core.domain import Card, VerificationStatus
from debate_core.evidence.manifest import CardManifest

__all__ = ["card_of"]

logger = logging.getLogger(__name__)


def card_of(results: CoachCutResults, job: CutJob) -> FinishedCard | None:
    """`job`'s one card, when it is VERIFIED, or is UNVERIFIED for exactly the parts of its cite that the
    job's record names as gaps (`v1-e42-t26`). None for a result that is missing or is anything else. Its cite
    holds what the job's owner answered for those gaps (`v1-e42-t27`).

    Whose job it is, is the caller's to have checked. Raises a
    :class:`~debate_core.application.errors.StoreError` when the result cannot be read just now.
    """
    content = results.read_manifest(job.job_id)
    if content is None:
        logger.warning("cut job %s is done and has no result", job.job_id)
        return None
    try:
        manifest = CardManifest.model_validate_json(content)
    except ValueError:
        # The library's message quotes the card, so only the fact is logged.
        logger.error("cut job %s has a result that does not read", job.job_id)
        return None
    cards, articles = manifest.cards, manifest.snapshots
    if (len(cards), len(articles)) != (1, 1) or not _is_what_the_record_says(cards[0], job.cite_gaps):
        logger.error("cut job %s has a result that is not the one card its record says", job.job_id)
        return None
    return FinishedCard.of(cards[0], articles[0], cite_gaps=job.cite_gaps, answers=job.cite_answers)


def _is_what_the_record_says(card: Card, cite_gaps: tuple[str, ...]) -> bool:
    """The worker names a gap only when the card's cite was all that failed, so the record speaks for the
    words, and the card here for its cite."""
    if not cite_gaps:
        return card.verification_status is VerificationStatus.VERIFIED
    return (
        card.verification_status is VerificationStatus.UNVERIFIED
        and card.citation.unverified_fields == cite_gaps
    )
