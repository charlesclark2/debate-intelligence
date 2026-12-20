"""Clustering only what new bodies reach: the dependency components of the near-duplicate clusterer.

`v1-e31-t39`, by the PM's rulings of 2026-12-19.
:func:`~debate_core.evidence.near_duplicates.cluster_near_duplicates` clusters every body it is given,
and a weekly rebuild used to give it every body of the caselist: 234 of the 247 seconds a rebuild of
`hspolicy26` took on 2026-12-19. :func:`place_bodies` is given the same bodies with where an earlier
run placed the older ones, and clusters only the new ones and the older ones they can move. The result
is the same.

## What a cluster depends on

Two bodies **depend on each other** when:

1. the MinHash bands pair them and their Jaccard similarity is at the threshold;
2. one holds the other, confirmed (:meth:`~debate_core.evidence.near_duplicates.CutIndex.holds`); or
3. one is short and the other, at least as large, holds both its end shingles, confirmed or not: what
   :func:`~debate_core.evidence.near_duplicates.too_common` counts.

A **component** is every body reached from one by any run of these, and is named by its smallest
fingerprint. Two bodies are joined in one cluster only along 1 or 2. Whether they are depends on their
own words, on the clusters of the bodies joined to them by 1, 2 or 3, and on which bodies of those
clusters overlap, which is a property of two bodies. So everything a decision reads is in the
component of the body it is about, and the rounds of the cut step go on in one component whatever
happens in another. Clustering a component alone therefore gives what clustering everything gives it,
and a cluster is always inside one component.

## What a new body changes

Whether two bodies depend on each other is a property of those two alone, so a new body takes away no
dependency between older ones: components only grow and merge. A component no new body depends on is
the same component it was, and its clusters are the ones it had. Every other older component is
clustered again, whole: a new body can move an older one to another cluster, join two clusters, or take
a cut out of the one it was in, so joining new bodies to the clusters found before would be wrong.

So finding the reached components needs only the dependencies between a new body and an older one
(:func:`_components_reached`). It may name one component too many at the cost of time, and never one too
few. The components and clusters of what is reached are then worked out as they are for a whole
caselist, by the same code.

Nothing is ever taken out here. A caselist that has lost a body is clustered whole: the rebuild does not
use what it kept (:mod:`debate_core.application.ports.placement_state`).
"""

from __future__ import annotations

from array import array
from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Mapping, MutableMapping
from dataclasses import dataclass
from typing import Final

from debate_core.evidence.near_duplicates import (
    LSH_BANDS,
    LSH_ROWS_PER_BAND,
    SHINGLE_SIZE,
    SHORT_BODY_SHINGLES,
    BodyWords,
    CutIndex,
    NearDuplicateThresholds,
    ShingleSets,
    cluster_indexed_bodies,
    confirms_a_cut,
    end_shingles,
    jaccard,
    signature_of,
)

__all__ = ["BodyPlace", "place_bodies"]

#: Bytes of one word's number, and of one band of a signature: both unsigned 32-bit values.
_NUMBER_BYTES: Final = 4
_BAND_BYTES: Final = 4 * LSH_ROWS_PER_BAND


@dataclass(frozen=True, slots=True)
class BodyPlace:
    """Where one body was placed."""

    cluster: str
    """Its cluster: the smallest fingerprint in it."""
    component: str
    """Its dependency component (this module's docstring): the smallest fingerprint in it."""
    shingles: int
    """How many distinct shingles it has, so that a later run compares sizes without its words."""


def place_bodies(
    words: BodyWords,
    signatures: MutableMapping[str, array[int]],
    thresholds: NearDuplicateThresholds | None = None,
    *,
    stored: Mapping[str, BodyPlace] | None = None,
) -> dict[str, BodyPlace]:
    """Where every body of `words` goes, clustering only what the bodies not in `stored` reach.

    `stored` is what this function gave, under the same thresholds, for the bodies of `words` less the
    new ones; without it every body is new. `signatures` holds the stored bodies' MinHash signatures,
    and each body signed here is added to it. The result is the same with `stored` as without.
    """
    stored = stored or {}
    limits = thresholds or NearDuplicateThresholds()
    if not all(fingerprint in words for fingerprint in stored):
        raise ValueError("a body placed before is not among the bodies")
    places = dict(stored)
    new = [fingerprint for fingerprint in words if fingerprint not in stored]
    if not new:
        return places
    sizes = {fingerprint: place.shingles for fingerprint, place in stored.items()}
    again = set(new)
    if stored:
        for fingerprint in new:
            sizes[fingerprint] = len(set(words.shingles_of(fingerprint)))
            if sizes[fingerprint] and fingerprint not in signatures:
                signatures[fingerprint] = signature_of(words, fingerprint)
        reached = _components_reached(new, words, signatures, limits, stored, sizes)
        again.update(fingerprint for fingerprint, place in stored.items() if place.component in reached)

    part = BodyWords.from_numbers(
        {fingerprint: words[fingerprint] for fingerprint in again}, words.vocabulary
    )
    index = CutIndex(None, limits, words=part, sizes=sizes)
    clusters, similar = cluster_indexed_bodies(index, signatures=signatures)
    components = _components(index, similar)
    for fingerprint in index.fingerprints:
        places[fingerprint] = BodyPlace(
            clusters[fingerprint], components[fingerprint], index.size(fingerprint)
        )
    return places


def _components(index: CutIndex, similar: Iterable[tuple[str, str]]) -> dict[str, str]:
    """Each body of `index` to its component, `similar` being the pairs of the first dependency."""
    parent = {fingerprint: fingerprint for fingerprint in index.fingerprints}

    def find(fingerprint: str) -> str:
        root = fingerprint
        while parent[root] != root:
            root = parent[root]
        while parent[fingerprint] != root:
            parent[fingerprint], fingerprint = root, parent[fingerprint]
        return root

    def join(left: str, right: str) -> None:
        left, right = find(left), find(right)
        if left != right:
            parent[max(left, right)] = min(left, right)

    for left, right in similar:
        join(left, right)
    for cut in index.fingerprints:
        for holder in index.holding_both_ends(cut):
            join(cut, holder)
    # Last, because two bodies already in one component need no comparing.
    for cut in index.fingerprints:
        for holder in index.candidates(cut):
            if find(cut) != find(holder) and index.holds(holder, cut):
                join(cut, holder)
    return {fingerprint: find(fingerprint) for fingerprint in index.fingerprints}


def _components_reached(
    new: Collection[str],
    words: BodyWords,
    signatures: Mapping[str, array[int]],
    limits: NearDuplicateThresholds,
    stored: Mapping[str, BodyPlace],
    sizes: Mapping[str, int],
) -> set[str]:
    """The stored components holding a body that depends on a new one.

    What costs nothing beyond looking up is settled first, and two bodies are compared only while the
    older one's component is not yet reached.
    """
    reached: set[str] = set()
    ends = {
        fingerprint: pair
        for fingerprint, numbers in words.items()
        if (pair := end_shingles(numbers)) is not None
    }
    to_confirm: list[tuple[str, str, str]] = []
    """(cut, holder, the stored one of the two): the holder holds an end of the cut."""

    def meets(cut: str, holder: str, older: str, held: Collection[bytes]) -> None:
        if sizes[holder] < sizes[cut]:
            return
        if sizes[cut] < SHORT_BODY_SHINGLES and all(end in held for end in ends[cut]):
            reached.add(stored[older].component)
        else:
            to_confirm.append((cut, holder, older))

    # A new body inside a stored one.
    new_ends = {end for cut in new for end in ends.get(cut, ())}
    often = Counter(number for fingerprint in new for number in words[fingerprint])
    holders = _bodies_holding(new_ends, words, stored, often)
    for cut in new:
        held_by: defaultdict[str, set[bytes]] = defaultdict(set)
        for end in ends.get(cut, ()):
            for holder in holders.get(end, ()):
                held_by[holder].add(end)
        for holder, held in held_by.items():
            meets(cut, holder, holder, held)
    # A stored body inside a new one.
    cuts_with: defaultdict[bytes, list[str]] = defaultdict(list)
    for cut in stored:
        for end in set(ends.get(cut, ())):
            cuts_with[end].append(cut)
    for holder in new:
        held = cuts_with.keys() & words.shingles_of(holder)
        for cut in sorted({cut for end in held for cut in cuts_with[end]}):
            meets(cut, holder, cut, held)

    sets = ShingleSets(words)
    for one, older in _paired_by_bands(new, stored, signatures):
        component = stored[older].component
        if component not in reached and jaccard(sets[one], sets[older]) >= limits.jaccard:
            reached.add(component)
    for cut, holder, older in to_confirm:
        component = stored[older].component
        if component not in reached and confirms_a_cut(
            sets[cut], sets[holder], words[cut], words[holder], limits
        ):
            reached.add(component)
    return reached


def _paired_by_bands(
    new: Iterable[str], stored: Iterable[str], signatures: Mapping[str, array[int]]
) -> list[tuple[str, str]]:
    """Every (new body, stored body) whose signatures agree on every value of some band."""
    with_band: defaultdict[tuple[int, bytes], list[str]] = defaultdict(list)
    for fingerprint in new:
        for key in _bands(signatures.get(fingerprint)):
            with_band[key].append(fingerprint)
    return sorted(
        {
            (one, older)
            for older in stored
            for key in _bands(signatures.get(older))
            if key in with_band
            for one in with_band[key]
        }
    )


def _bands(signature: array[int] | None) -> list[tuple[int, bytes]]:
    if signature is None:
        return []
    values = signature.tobytes()
    return [(band, values[band * _BAND_BYTES : (band + 1) * _BAND_BYTES]) for band in range(LSH_BANDS)]


def _bodies_holding(
    ends: Iterable[bytes], words: BodyWords, among: Iterable[str], often: Mapping[int, int]
) -> dict[bytes, list[str]]:
    """The bodies of `among` that have each shingle of `ends`.

    Making every shingle of every stored body, to look `ends` up among them, is the slow way. One word
    of each is looked for instead, the one `often` counts fewest of, and a body is searched for a
    shingle only when it has that word. Which word is chosen changes the time and nothing else.
    """
    by_word: defaultdict[int, list[bytes]] = defaultdict(list)
    for end in ends:
        numbers = array("I")
        numbers.frombytes(end)
        by_word[min(numbers, key=lambda number: (often.get(number, 0), number))].append(end)
    looked_for = frozenset(by_word)
    found: defaultdict[bytes, list[str]] = defaultdict(list)
    for fingerprint in among:
        present = looked_for.intersection(words[fingerprint])
        if not present:
            continue
        held = words[fingerprint].tobytes()
        for word in present:
            for end in by_word[word]:
                if _has_shingle(held, end):
                    found[end].append(fingerprint)
    return found


def _has_shingle(numbers: bytes, shingle: bytes) -> bool:
    """Whether a body's word numbers have `shingle` as one of their shingles: a run of whole numbers, or,
    for one of fewer words than a shingle takes, the whole body."""
    if len(shingle) < SHINGLE_SIZE * _NUMBER_BYTES:
        return numbers == shingle
    at = numbers.find(shingle)
    while at >= 0 and at % _NUMBER_BYTES:
        at = numbers.find(shingle, at + 1)
    return at >= 0
