"""How many input tokens four card calls can use, measured on the saved calls (`v1-e42-t25`).

The budget guard counts one token for each UTF-8 byte of a call's variables, which no tokenizer exceeds. On a
long article in English that is about four times the real count, so it refused very long articles for money
they would not cost. For the calls in :data:`MEASURED_TOKENS_PER_BYTE`, and one repair of each,
:func:`measured_input_bound` counts instead:

* :data:`WORDING_TOKENS` for what the variables leave out: the prompt's wording, the system prompt and the
  schema;
* the call's measured rate for each byte of text like the text that was measured;
* one token for each other byte: the JSON around the text, a repair's list of problems, and every piece of
  text that is not ordinary English.

**What was measured, on 2026-12-28.** 1,068 saved calls of these four kinds, 380 of them distinct, all on
Sonnet 4.6. The real count was at most 67% of this bound. The session report of `v1-e42-t25` has the figures.

**It can be passed**, which one token a byte plus the wording could not. The guard then says so in the log,
and counts what the call really cost. What that may do to a cut's limit is in ADR-0021 (2).

**Text like what was measured** is judged in pieces of about :data:`PIECE_CHARACTERS` characters, so a table
in an article pays for itself alone. A piece is ordinary English when its letters, spaces and commonest words
are as frequent as in prose. Its words of more than :data:`LONGEST_WORD` characters, such as addresses, are
left out of that test and pay one token a byte. So does every piece that fails the test.

**To add a call, or a new version or model of one,** measure the saved calls first and take the figure to the
PM. A version that is not listed keeps one token a byte.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Iterator, Mapping
from decimal import Decimal
from types import MappingProxyType
from typing import Final

from debate_core.application.budget import InputBound
from debate_core.application.structured_output import REPAIR_PROMPT_ID
from debate_core.domain.model_contracts import ModelPrompt

__all__ = [
    "MEASURED_REPAIR",
    "MEASURED_TOKENS_PER_BYTE",
    "WORDING_TOKENS",
    "compact_bytes",
    "measured_input_bound",
]

MEASURED_TOKENS_PER_BYTE: Final[Mapping[tuple[str, str], Decimal]] = MappingProxyType(
    {
        ("card.select@1.1.0", "anthropic.claude-sonnet-4-6"): Decimal("0.35"),
        ("card.markup@2.0.0", "anthropic.claude-sonnet-4-6"): Decimal("0.65"),
    }
)
"""The measured calls, each by its prompt, version and model, and the most tokens a byte of its English
takes. A markup's text is cut into numbered sentences and words, so it takes more."""

MEASURED_REPAIR: Final = "model.repair@1.0.0"
"""The repair that was measured. It has the rate of the call it repairs, and only when that call is listed."""

WORDING_TOKENS: Final = 6_000
"""The most the wording, the system prompt and the schema take. The highest measured was 2,172."""

PIECE_CHARACTERS: Final = 2_000
LONGEST_WORD: Final = 30
MOST_NOT_ASCII: Final = 0.03
FEWEST_LETTERS: Final = 0.65
FEWEST_SPACES: Final = 0.12
FEWEST_COMMON_WORDS: Final = 0.2
"""What a piece's characters, and its words, must be for it to count as English: shares of the whole."""

_COMMON: Final = (
    "the of and to in a is that for it as was with be by on not are this have from or an which at has but "
    "their its will would can more than they we he been were who if his her had may these about when there "
    "so what"
)
COMMON_WORDS: Final = frozenset(_COMMON.split())
_LABEL: Final = re.compile(r"\[P\d+(?:\.S\d+)?\]|(?<!\S)\d+\|")
"""What a request puts before a paragraph, a sentence or a word: `[P3.S2]` or `14|`."""
_WORD: Final = re.compile(r"[A-Za-z]+")


def compact_bytes(value: object) -> int:
    """How many UTF-8 bytes `value` is as compact JSON: what the guard counts."""
    return len(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def measured_input_bound(prompt: ModelPrompt, model_id: str) -> InputBound | None:
    """The most input tokens `prompt` was measured to use on `model_id`; None for a call nobody measured."""
    call = measured = f"{prompt.prompt_id}@{prompt.prompt_version}"
    if prompt.prompt_id == REPAIR_PROMPT_ID:
        repaired = prompt.variables.get("failed_prompt")
        if call != MEASURED_REPAIR or not isinstance(repaired, str):
            return None
        call, measured = f"{call} of {repaired}", repaired
    rate = MEASURED_TOKENS_PER_BYTE.get((measured, model_id))
    if rate is None:
        return None
    english = sum(_english_bytes(value) for value in prompt.variables.values() if isinstance(value, str))
    other = compact_bytes(prompt.variables) - english
    return InputBound(call=call, tokens=WORDING_TOKENS + math.ceil(rate * english) + other)


def _english_bytes(text: str) -> int:
    """How many of `text`'s bytes, as the guard counts them, are in pieces of ordinary English."""
    total = 0
    for piece in _pieces(text):
        words = _LABEL.sub("", piece).split()
        if _is_english(" ".join(word for word in words if len(word) <= LONGEST_WORD)):
            total += _escaped_bytes(piece) - sum(_escaped_bytes(w) for w in words if len(w) > LONGEST_WORD)
    return total


def _pieces(text: str) -> Iterator[str]:
    """`text` in pieces of at most :data:`PIECE_CHARACTERS`, each cut after a space or a line's end."""
    start = 0
    while start < len(text):
        end = min(len(text), start + PIECE_CHARACTERS)
        if end < len(text):
            space = max(text.rfind(" ", start, end), text.rfind("\n", start, end))
            if space > start:
                end = space + 1
        yield text[start:end]
        start = end


def _is_english(text: str) -> bool:
    words = _WORD.findall(text)
    if not words:
        return False
    not_ascii = sum(not character.isascii() for character in text)
    letters = sum(character.isascii() and character.isalpha() for character in text)
    common = sum(word.lower() in COMMON_WORDS for word in words)
    return (
        not_ascii <= MOST_NOT_ASCII * len(text)
        and letters >= FEWEST_LETTERS * len(text)
        and text.count(" ") >= FEWEST_SPACES * len(text)
        and common >= FEWEST_COMMON_WORDS * len(words)
    )


def _escaped_bytes(text: str) -> int:
    """`text`'s bytes inside a JSON string, without the quotes around it."""
    return compact_bytes(text) - 2
