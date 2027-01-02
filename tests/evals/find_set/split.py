"""The find test set's sentences and its fixed split into tuning and held-out (v1-e43-t01).

The coach's sentences are private: `sentences.json` in the private folder. `split.json` beside this file is
the public half: each sentence's number, event, part, doubtful mark and digest. It is written by
`scripts/find_test_set.py take-sentences` and committed before any search is recorded, and everything after
that reads it from the last commit.

The rule (the PM's ruling 1 of 2026-12-29). Sentences are ordered by the SHA-256 of
:data:`ORDER_PREFIX` + number. The first doubtful sentence in that order is held out; each event is then
filled up to :data:`HELD_OUT_PER_EVENT` held-out sentences with its first ones that are not doubtful. The
rest are for tuning. It reads numbers, events and doubtful marks, never a sentence.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, cast

from tests.evals.find_set.stopping import Stop

__all__ = [
    "DOUBTFUL",
    "EVENTS",
    "HELD_OUT",
    "SPLIT_PATH",
    "TUNING",
    "Sentence",
    "check_digests",
    "committed_split",
    "digest_of",
    "event_of",
    "held_out_numbers",
    "read_sentences",
    "split_document",
    "topic_of",
]

LD: Final = "LD"
POLICY: Final = "POLICY"
EVENTS: Final = (LD, POLICY)
TUNING: Final = "tuning"
HELD_OUT: Final = "held-out"

SIZES: Final = (15, 20)
DOUBTFUL: Final = frozenset({4, 7, 10, 15})
"""The sentences the PM marked as perhaps having no good evidence, before anything was searched."""
HELD_OUT_PER_EVENT: Final = 3
ORDER_PREFIX: Final = "v1-e43-t01 find set split, sentence "

SPLIT_PATH: Final = "tests/evals/find_set/split.json"
SPLIT_FORMAT: Final = "find-set-split/1"

_FIELDS: Final = {"number": int, "event": str, "topic_id": str, "doubtful": bool, "sentence": str}


@dataclass(frozen=True, slots=True)
class Sentence:
    """One of the coach's sentences. Its text is left out of its `repr`."""

    number: int
    event: str
    topic_id: str
    doubtful: bool
    text: str = field(repr=False)


def event_of(number: int) -> str:
    return LD if number <= 10 else POLICY


def topic_of(number: int) -> str:
    return "ld-2027-jan-feb-military-ai" if event_of(number) == LD else "policy-2026-27-nhi"


def read_sentences(content: bytes) -> tuple[Sentence, ...]:
    """The sentences in the private file's bytes, checked against the PM's ruling. Never quotes one."""
    try:
        document: Any = json.loads(content)
    except ValueError:
        raise Stop("the sentences file is not readable JSON") from None
    rows = cast(Any, document.get("sentences")) if isinstance(document, dict) else None
    if not isinstance(rows, list) or len(rows) not in SIZES:
        raise Stop('the sentences file must hold {"sentences": [...]} with 15 or 20 of them')
    sentences: list[Sentence] = []
    for place, row in enumerate(rows, start=1):
        if not isinstance(row, dict) or set(row) != set(_FIELDS):
            raise Stop(f"entry {place} of the sentences file does not have the five fields asked for")
        for name, kind in _FIELDS.items():
            if type(row[name]) is not kind:
                raise Stop(f"entry {place} of the sentences file has a wrong {name}")
        if not row["sentence"].strip():
            raise Stop(f"entry {place} of the sentences file has an empty sentence")
        sentences.append(
            Sentence(row["number"], row["event"], row["topic_id"], row["doubtful"], row["sentence"])
        )
    sentences.sort(key=lambda one: one.number)
    if [one.number for one in sentences] != list(range(1, len(rows) + 1)):
        raise Stop(f"the sentences are not numbered 1 to {len(rows)}, each once")
    for one in sentences:
        if one.event != event_of(one.number):
            raise Stop(f"sentence {one.number} is not {event_of(one.number)}, as the PM ruled")
        if one.topic_id != topic_of(one.number):
            raise Stop(f"sentence {one.number} does not have the topic the PM ruled")
        if one.doubtful != (one.number in DOUBTFUL):
            raise Stop(f"sentence {one.number}'s doubtful mark is not the committed one")
    return tuple(sentences)


def held_out_numbers(events: Mapping[int, str], doubtful: frozenset[int]) -> frozenset[int]:
    """The held-out sentences' numbers, by the rule in the module's docstring."""
    order = sorted(events, key=lambda n: hashlib.sha256(f"{ORDER_PREFIX}{n}".encode()).hexdigest())
    first_doubtful = next((number for number in order if number in doubtful), None)
    if first_doubtful is None:
        raise Stop("no sentence is marked doubtful, so the held-out part can't have one")
    held_out = {first_doubtful}
    for event in EVENTS:
        room = HELD_OUT_PER_EVENT - sum(events[number] == event for number in held_out)
        certain = [number for number in order if events[number] == event and number not in doubtful]
        if len(certain) < room:
            raise Stop(f"{event} has too few sentences that are not doubtful to hold {room} out")
        held_out.update(certain[:room])
    return frozenset(held_out)


def digest_of(sentence: Sentence, secret: bytes) -> str:
    """The sentence's digest, keyed by the private random value so a guessed sentence can't be tried."""
    document = json.dumps([sentence.number, sentence.event, sentence.topic_id, sentence.text])
    return hmac.new(secret, document.encode("utf-8"), hashlib.sha256).hexdigest()


def split_document(sentences: Sequence[Sentence], secret: bytes) -> dict[str, Any]:
    """What `split.json` holds."""
    held_out = held_out_numbers(
        {one.number: one.event for one in sentences},
        frozenset(one.number for one in sentences if one.doubtful),
    )
    return {
        "format": SPLIT_FORMAT,
        "sentences": [
            {
                "number": one.number,
                "event": one.event,
                "part": HELD_OUT if one.number in held_out else TUNING,
                "doubtful": one.doubtful,
                "digest": digest_of(one, secret),
            }
            for one in sentences
        ],
    }


def committed_split(repository: Path) -> dict[str, Any] | None:
    """`split.json` as the last commit holds it; None when it holds none. A changed copy is refused."""
    shown = subprocess.run(
        ["git", "-C", str(repository), "show", f"HEAD:{SPLIT_PATH}"], capture_output=True, check=False
    )
    if shown.returncode != 0:
        return None
    here = repository / SPLIT_PATH
    if not here.exists() or here.read_bytes() != shown.stdout:
        raise Stop(f"{SPLIT_PATH} is not the committed copy")
    return cast(dict[str, Any], json.loads(shown.stdout))


def check_digests(sentences: Sequence[Sentence], secret: bytes, split: Mapping[str, Any]) -> None:
    """Refuse sentences that are not the ones `split` was committed for, naming the numbers."""
    wanted = split_document(sentences, secret)["sentences"]
    committed = {row["number"]: row for row in split["sentences"]}
    different = [str(row["number"]) for row in wanted if committed.get(row["number"]) != row]
    if len(committed) != len(wanted) or different:
        named = ", ".join(different) or "their count"
        raise Stop(f"the private sentences are not the committed ones: {named}")
