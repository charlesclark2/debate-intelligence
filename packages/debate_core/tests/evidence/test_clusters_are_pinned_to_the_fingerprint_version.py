"""A change that moves a body to another cluster needs a new fingerprint version (`v1-e31-t39`).

The placement state keeps each body's cluster from one weekly run to the next, and the next run uses
them when the state's fingerprint version is its own. So a clusterer that places bodies otherwise under
the same version would leave last week's clusters beside its own, until the caselist's full rebuild of
the next month. The PM's ruling of 2026-12-19, item 5, asks for a test that fails instead.

:data:`PINNED` is a digest of where a fixed invented corpus is placed, by fingerprint version. The corpus
has bodies on both sides of every limit of the cut step, and a second test moves each limit a little and
checks that the digest changes: a corpus that a limit did not touch would pin nothing about it. The
limits are in the state's rules digest as well; how they are applied is what only this test holds.

**When this fails**, the change moved a body. If it was meant to, bump
:data:`~debate_core.evidence.fingerprints.FINGERPRINT_VERSION` and add the new version's digest here;
never replace the digest of a version a store may already hold.
"""

from __future__ import annotations

import hashlib
import json
import random
from functools import cache
from typing import Final

import pytest

import debate_core.evidence.near_duplicates as near_duplicates
import debate_core.evidence.placed_components as placed_components
from debate_core.evidence.fingerprints import FINGERPRINT_VERSION, fingerprint_text
from debate_core.evidence.near_duplicates import BodyWords, NearDuplicateThresholds
from debate_core.evidence.placed_components import place_bodies

PINNED: Final = {
    "card-fingerprint-v4": "62ccbe668e00d4ae49f3600fbba954bb7cde344a94536b87d18d3b8eb921c897",
}

WORDS: Final = tuple(f"invented{number}" for number in range(500))


def words(seed: int, length: int) -> list[str]:
    chosen = random.Random(seed)
    return [WORDS[int(chosen.random() * len(WORDS))] for _ in range(length)]


def article(number: int) -> list[str]:
    return words(1000 + number, 1200)


def changed(body: list[str], *positions: int) -> list[str]:
    return [f"changed{at}" if at in positions else word for at, word in enumerate(body)]


@cache
def corpus() -> tuple[tuple[str, str], ...]:
    """(fingerprint, text) of each body."""
    texts: list[list[str]] = []
    for number in range(8):
        source = article(number)
        card = source[100:400]
        texts.append(card)
        # Copies with one to eight words changed: either side of the Jaccard threshold at each length.
        for length in (40, 64, 66, 100, 160):
            body = source[500 : 500 + length]
            texts.append(body)
            for count in range(1, 9):
                texts.append(changed(body, *(int(length * (k + 0.5) / count) for k in range(count))))
        # Cuts of every size, some with a word changed in the middle or near an end.
        for length in (8, 12, 20, 28, 34, 45, 63, 64, 65, 90, 200):
            start = 100 + (number * 7) % (300 - length)
            cut = source[start : start + length]
            texts += [cut, changed(cut, length // 2), changed(cut, 4), changed(cut, 5)]
        # A cut with one word split in two, of 57 to 61 shingles: short and inside, or neither.
        texts += [
            [*source[100 : 100 + half], "split", "word", *source[101 + half : 160 + length]]
            for half, length in ((30, 0), (31, 1), (32, 2), (33, 3), (34, 4))
        ]
        # One body holding two passages of 66 shingles that share 14 to 28 of them, 0.21 to 0.42.
        holder, shared = words(1500 + number, 300), 14 + 2 * number
        texts += [holder, holder[100:170], holder[166 - shared : 236 - shared]]
        # A cut of 28 to 35 of its one holder's 296 shingles, 0.095 to 0.118.
        holder = words(1600 + number, 300)
        texts += [holder, holder[100 : 132 + number]]
        # Copies of copies, each a little further along: the first and the last share nothing, so which
        # of them join depends on the order they are tried in.
        moving = words(1700 + number, 260)
        texts += [moving[start : start + 100] for start in (0, 10, 18, 28, 34, 44, 53, 63, 70, 80, 90)]
        # A second body holding a cut, and one that holds two passages.
        texts.append([*words(2000 + number, 40), *source[150:200], *words(3000 + number, 40)])
        texts.append([*source[500:600], *source[800:900]])
    # Short bodies opening and closing like five to eleven others, one of which holds them.
    for holders in range(5, 12):
        short = words(4000 + holders, 24)
        texts += [short, [*words(4100 + holders, 30), *short, *words(4200 + holders, 30)]]
        for other in range(holders):
            middle = words(5000 + 100 * holders + other, 70)
            texts.append([*short[:6], *middle, *short[-6:]])
    # A cut of 28 words and its one holder, for each way one word may differ: changed, split, run
    # together, dropped, added; and two words changed, which is one too many.
    for number in range(6):
        holder = words(7000 + number, 150)
        one, two = holder[64:66]
        middle = (["x", two], ["x", "y", two], ["xy"], [two], [one, "x", two], ["x", "y"])[number]
        texts += [holder, [*holder[50:64], *middle, *holder[66:78]]]
    # One word dropped, and one added, with the fewest words after it that are enough.
    holder = words(7100, 150)
    texts += [holder, [*holder[50:72], *holder[73:78]]]
    holder = words(7101, 150)
    texts += [holder, [*holder[50:73], "x", *holder[73:78]]]
    texts += [words(6000, length) for length in (1, 3, 4, 5, 6)]
    spelled = [" ".join(text) for text in texts]
    # Words as a file has them: capitals, punctuation, and a word broken across a line.
    spelled += [text.replace(" ", ", ", 3).capitalize() + "." for text in spelled[::5]]
    spelled += [text.replace("invented", "inven- ted", 2) for text in spelled[::7]]
    return tuple({fingerprint_text(text): text for text in spelled}.items())


def digest_of_places() -> str:
    places = place_bodies(BodyWords(dict(corpus())), {}, NearDuplicateThresholds())
    rows = [(name, place.cluster, place.component, place.shingles) for name, place in sorted(places.items())]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def test_the_clusters_of_this_fingerprint_version_are_the_pinned_ones() -> None:
    assert FINGERPRINT_VERSION in PINNED, "a new fingerprint version: add the digest of its places"
    assert digest_of_places() == PINNED[FINGERPRINT_VERSION], (
        "bodies are clustered otherwise than this fingerprint version names: bump FINGERPRINT_VERSION "
        "and add the new version's digest, leaving this one"
    )


@pytest.mark.parametrize(
    ("limit", "value"),
    [
        ("SHORT_BODY_SHINGLES", near_duplicates.SHORT_BODY_SHINGLES - 1),
        ("SHORT_BODY_SHINGLES", near_duplicates.SHORT_BODY_SHINGLES + 1),
        ("MIN_CUT_SHARE", 0.09),
        ("MIN_CUT_SHARE", 0.11),
        ("MIN_OVERLAP_SHARE", 0.28),
        ("MIN_OVERLAP_SHARE", 0.32),
        ("MAX_CONTAINER_CLUSTERS", near_duplicates.MAX_CONTAINER_CLUSTERS - 1),
        ("MAX_CONTAINER_CLUSTERS", near_duplicates.MAX_CONTAINER_CLUSTERS + 1),
    ],
)
def test_the_corpus_tells_each_limit_from_its_neighbour(
    limit: str, value: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(near_duplicates, limit, value)
    if hasattr(placed_components, limit):
        monkeypatch.setattr(placed_components, limit, value)

    assert digest_of_places() != PINNED[FINGERPRINT_VERSION]
