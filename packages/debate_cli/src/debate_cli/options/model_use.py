"""The data-use policy's leave to send a card to a model, as a command reads it.

Taken by `landscape report`, `landscape evaluate`, `landscape summary-test` and `landscape role-test`, whose
test of labelled cards has a sentence of its own in the policy (`v1-e32-t76`). It lived in
:mod:`debate_cli.commands.landscape` until `v1-e32-t70`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CommandFailure
from debate_core.application.landscape_model_stage import POLICY_QUESTION, model_use_gate

__all__ = ["LABELLED_CARDS_SENTENCE", "POLICY_FILE", "labelled_cards_refusal", "policy_refusal"]

POLICY_FILE: Final = Path("docs") / "policies" / "caselist-data-use.md"


def policy_refusal(root: Path | None) -> CommandFailure | None:
    """A live model run waits on the policy's open question 4: refused while the checkout at `root` leaves it
    open, or holds no policy to read."""
    policy = root / POLICY_FILE if root is not None else None
    reason = model_use_gate(
        policy.read_text(encoding="utf-8") if policy is not None and policy.is_file() else None
    )
    if reason is None:
        return None
    return CommandFailure(
        code="MODEL_USE_NOT_YET_ALLOWED",
        message=reason,
        exit_code=ExitCode.DOMAIN_FAILURE,
        details={"policy": str(POLICY_FILE), "open_question": POLICY_QUESTION},
        hint="Use --model-mode replay or none until the policy records the answer.",
    )


LABELLED_CARDS_SENTENCE: Final = (
    "To test the model (version 1.40), the same may be sent for at most 300 cards that teams did label, with "
    "the label's words taken out."
)
"""The policy's leave to send cards teams labelled, which the coach approved on 2027-01-01 (`v1-e32-t76`)."""


def labelled_cards_refusal(root: Path | None) -> CommandFailure | None:
    """The tests of a model that sorts cards send cards teams labelled: refused while the policy of the
    checkout at `root` does not hold :data:`LABELLED_CARDS_SENTENCE`, however its lines are wrapped."""
    refusal = policy_refusal(root)
    if refusal is not None or root is None:
        return refusal
    policy = " ".join((root / POLICY_FILE).read_text(encoding="utf-8").split())
    if LABELLED_CARDS_SENTENCE in policy:
        return None
    return CommandFailure(
        code="MODEL_USE_NOT_YET_ALLOWED",
        message="the data-use policy does not say that cards teams labelled may be sent to test the model",
        exit_code=ExitCode.DOMAIN_FAILURE,
        details={"policy": str(POLICY_FILE)},
        hint="Merge the policy's version 1.40 into this branch first.",
    )
