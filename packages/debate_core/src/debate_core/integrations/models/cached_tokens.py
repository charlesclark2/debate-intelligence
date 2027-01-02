"""The cached prompt tokens a provider reports, counted as input and warned of (v1-e05-t26).

No call here asks a provider to cache its prompt. Both providers report cached tokens apart from a
call's plain input tokens, so one that cached a prompt unasked would leave its tokens out of the
input count, and its cost out of the usage log and the budget. A router adds
:func:`cached_input_tokens` to the input it reports instead.

**The cost is then an estimate.** The usage line has one input count and the pricing file one input
price. A token read from a cache is billed at a small part of that price, so it is counted too high.
A token written to one is billed above it, 1.25 times for five minutes and twice for an hour, so it is
counted too low. The warning is what says that a logged cost is out.
"""

from __future__ import annotations

import logging
from typing import Final

__all__ = ["cached_input_tokens"]

logger = logging.getLogger(__name__)

_WARNED: Final[set[str]] = set()
"""The models this process has warned about."""


def cached_input_tokens(model_id: str, *, read: int | None, written: int | None) -> int:
    """The cached tokens a call to `model_id` reported, `None` as 0; the first of a model's is warned of.

    The warning names the model and the counts, and nothing of the request.
    """
    cached = (read or 0) + (written or 0)
    if cached and model_id not in _WARNED:
        _WARNED.add(model_id)
        logger.warning(
            "%s reported cached tokens, which no call here asks for: %d read and %d written, "
            "counted as input at the input price",
            model_id,
            read or 0,
            written or 0,
        )
    return cached
