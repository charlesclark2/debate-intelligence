"""The data-use policy's leave to send a card to a model, as a command reads it.

Taken by `landscape report`, `landscape evaluate` and `landscape summary-test`. It lived in
:mod:`debate_cli.commands.landscape` until `v1-e32-t70`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from debate_cli.exit_codes import ExitCode
from debate_cli.output import CommandFailure
from debate_core.application.landscape_model_stage import POLICY_QUESTION, model_use_gate

__all__ = ["POLICY_FILE", "policy_refusal"]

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
