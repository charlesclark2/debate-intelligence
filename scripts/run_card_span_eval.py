#!/usr/bin/env python3
"""SKELETON: the card span evaluation's entry point, for the red run (v1-e09-t03)."""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))


def main(argv: Sequence[str] | None = None, *, card_seam: Callable[[Any, Any], Any] | None = None) -> int:
    return 0


if __name__ == "__main__":
    sys.exit(main())
