"""`RUN_LOCK_KEY` is the key the bucket policy's deny guards (`v1-e40-t27`).

`v1-e40-t07` put a deny in the evidence bucket's policy that refuses an unconditional `PutObject` of
the run lock, at `local.run_lock_key` in `infrastructure/modules/evidence_bucket/main.tf`. The code
writes the lock at :data:`~debate_core.application.caselist.run_lock.RUN_LOCK_KEY`. Nothing tied the
two together: a rename on either side would leave the deny guarding a key nobody writes, and every
test green. These tests read the Terraform as text, run no Terraform and reach no AWS, and fail when
the literal and the constant differ, or when the deny stops naming the literal.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

from debate_core.application.caselist.run_lock import RUN_LOCK_KEY

REPOSITORY: Final = Path(__file__).resolve().parents[5]
EVIDENCE_BUCKET_MODULE: Final = REPOSITORY / "infrastructure/modules/evidence_bucket/main.tf"

RUN_LOCK_KEY_LITERAL: Final = re.compile(r'^\s*run_lock_key\s*=\s*"(?P<key>[^"]*)"\s*$', re.MULTILINE)
DENY_STATEMENT: Final = re.compile(
    r'Sid\s*=\s*"DenyUnconditionalWritesOfTheRunLock"(?P<body>.*?)\n\s*\}\s*,', re.DOTALL
)


def main_tf() -> str:
    return EVIDENCE_BUCKET_MODULE.read_text(encoding="utf-8")


def test_the_terraform_literal_run_lock_key_is_run_lock_key() -> None:
    literals = [match.group("key") for match in RUN_LOCK_KEY_LITERAL.finditer(main_tf())]

    assert literals == [RUN_LOCK_KEY], (
        f"{EVIDENCE_BUCKET_MODULE.relative_to(REPOSITORY)} sets run_lock_key to {literals}; debate_core "
        f"writes the lock at {RUN_LOCK_KEY!r}. Change both, or the bucket policy guards the wrong key."
    )


def test_the_deny_guards_the_literal_and_only_it() -> None:
    """The deny's resource is the bucket's ARN and `local.run_lock_key`, so the literal is what it guards."""
    statements = [match.group("body") for match in DENY_STATEMENT.finditer(main_tf())]

    assert len(statements) == 1, "main.tf no longer has one DenyUnconditionalWritesOfTheRunLock statement"
    resources = re.findall(r'Resource\s*=\s*"(?P<resource>[^"]*)"', statements[0])
    assert resources == ["${aws_s3_bucket.evidence.arn}/${local.run_lock_key}"]
