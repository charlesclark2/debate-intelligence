"""Clustering only what new bodies reach gives what clustering everything gives (`v1-e31-t39`, ac2).

:func:`~debate_core.evidence.placed_components.place_bodies` is given bodies in batches, each time with
where it placed the ones before, and after every batch its answer is compared with three others: its own
for the same bodies all at once; the clusters of the clusterer as `v1-e31-t10` found it
(:mod:`.near_duplicates_at_start`); and the components worked out pair by pair from the definition in
the module's docstring, with that older index and no lookup table.

Every word here is invented. Each body's fingerprint is a digest of its text and a drawn number, so which
body is the smallest, and so names a cluster, is as good as random.
"""

from __future__ import annotations

import hashlib
import itertools
import random
from array import array
from collections.abc import Mapping, Sequence
from typing import Final

import pytest
from hypothesis import HealthCheck, event, given, settings
from hypothesis import strategies as st

import debate_core.evidence.placed_components as placed_components
from debate_core.evidence.near_duplicates import (
    LSH_BANDS,
    LSH_ROWS_PER_BAND,
    MAX_CONTAINER_CLUSTERS,
    MINHASH_PERMUTATIONS,
    SHORT_BODY_SHINGLES,
    BodyWords,
    CutIndex,
    NearDuplicateThresholds,
)
from debate_core.evidence.placed_components import BodyPlace, place_bodies

from . import near_duplicates_at_start as before

WORDS: Final = tuple(f"word{number}" for number in range(400))


def passage(seed: int, length: int) -> list[str]:
    chosen = random.Random(seed)
    return [chosen.choice(WORDS) for _ in range(length)]


class Store:
    """Bodies placed a batch at a time, as a caselist's weeks are."""

    def __init__(self, thresholds: NearDuplicateThresholds | None = None) -> None:
        self.thresholds = thresholds
        self.bodies: dict[str, str] = {}
        self.signatures: dict[str, array[int]] = {}
        self.places: dict[str, BodyPlace] = {}

    def add(self, batch: Mapping[str, str]) -> None:
        """Place `batch` beside the bodies before it. The words are numbered afresh each time, so no
        number means what it meant in the batch before."""
        self.bodies |= batch
        self.places = place_bodies(
            BodyWords(self.bodies), self.signatures, self.thresholds, stored=self.places
        )

    def clusters(self) -> dict[str, str]:
        return {fingerprint: place.cluster for fingerprint, place in self.places.items()}

    def components(self) -> dict[str, str]:
        return {fingerprint: place.component for fingerprint, place in self.places.items()}

    def check(self) -> None:
        signatures: dict[str, array[int]] = {}
        assert self.places == place_bodies(BodyWords(self.bodies), signatures, self.thresholds)
        assert self.signatures == signatures
        limits = self.thresholds or NearDuplicateThresholds()
        at_start = before.NearDuplicateThresholds(jaccard=limits.jaccard, containment=limits.containment)
        assert self.clusters() == before.cluster_near_duplicates(self.bodies, at_start)
        assert self.components() == components_by_definition(self.bodies, at_start)


def components_by_definition(
    bodies: Mapping[str, str], limits: before.NearDuplicateThresholds
) -> dict[str, str]:
    """The components as the module's docstring defines them, every pair asked each question."""
    index = before.CutIndex(bodies, limits)
    signatures = {
        fingerprint: before.minhash_signature(index.shingle_texts(fingerprint)) for fingerprint in bodies
    }

    def depend(left: str, right: str) -> bool:
        if not index.size(left) or not index.size(right):
            return False
        if index.holds(left, right) or index.holds(right, left):
            return True
        for cut, holder in ((left, right), (right, left)):
            if (
                index.size(cut) < SHORT_BODY_SHINGLES
                and index.size(holder) >= index.size(cut)
                and all(end in index.sets[holder] for end in index.ends[cut])
            ):
                return True
        rows = [signatures[left][band * 4 : band * 4 + 4] for band in range(32)]
        others = [signatures[right][band * 4 : band * 4 + 4] for band in range(32)]
        return (
            any(one == other for one, other in zip(rows, others, strict=True))
            and before.jaccard(index.sets[left], index.sets[right]) >= limits.jaccard
        )

    component = {fingerprint: fingerprint for fingerprint in bodies}
    for left, right in itertools.combinations(sorted(bodies), 2):
        if depend(left, right) and component[left] != component[right]:
            kept, gone = sorted((component[left], component[right]))
            component = {one: kept if name == gone else name for one, name in component.items()}
    return component


# ------------------------------------------------------------------------------------------------
# Generated batches
# ------------------------------------------------------------------------------------------------

FEW_WORDS: Final = WORDS[:40]


@st.composite
def related_texts(draw: st.DrawFn) -> list[list[str]]:
    """Passages, and bodies cut from them, copied with words changed, or run from one into another."""
    passages = [
        passage(seed, length)
        for seed, length in draw(
            st.lists(st.tuples(st.integers(0, 10_000), st.integers(8, 110)), min_size=1, max_size=3)
        )
    ]
    texts = [list(one) for one in passages]
    for _ in range(draw(st.integers(2, 9))):
        source = draw(st.sampled_from(passages))
        start = draw(st.integers(0, len(source) // 2))
        end = draw(st.integers(min(start + 4, len(source)), len(source)))
        piece = source[start:end] or source[:1]
        kind = draw(st.sampled_from(("cut", "cut", "whole, changed", "whole, changed", "changed", "joined")))
        if kind == "whole, changed":
            piece = list(source)
        if kind.endswith("changed"):
            for _ in range(draw(st.integers(1, 3))):
                piece[draw(st.integers(0, len(piece) - 1))] = draw(st.sampled_from(FEW_WORDS))
        elif kind == "joined":
            piece = piece + draw(st.sampled_from(passages))
        texts.append(piece)
    if draw(st.booleans()):
        texts.append([])  # a body with no words: no shingle, no signature, alone
    return texts


@st.composite
def stock_phrase_texts(draw: st.DrawFn) -> list[list[str]]:
    """A short body, perhaps one or two bodies that hold it, and about as many bodies opening and closing
    with its first and last words as make it too common to compare."""
    opening, middle, closing = passage(1, 6), passage(2, draw(st.integers(2, 30))), passage(3, 6)
    short = [*opening, *middle, *closing]
    texts = [short]
    for number in range(draw(st.integers(0, 2))):
        texts.append([*passage(100 + number, 40), *short, *passage(200 + number, 40)])
    holders = draw(st.integers(MAX_CONTAINER_CLUSTERS - 2, MAX_CONTAINER_CLUSTERS + 3))
    for number in range(holders):
        texts.append([*opening, *passage(300 + number, draw(st.integers(60, 90))), *closing])
    # A copy of a holder: two in one cluster count once.
    if draw(st.booleans()):
        texts.append([*texts[-1], *passage(400, 4)])
    return texts


@st.composite
def batches(draw: st.DrawFn) -> list[dict[str, str]]:
    texts = draw(st.one_of(related_texts(), related_texts(), stock_phrase_texts()))
    salt = draw(st.integers(0, 10_000))
    spelled = {" ".join(text) for text in texts}
    named = {hashlib.sha256(f"{salt} {text}".encode()).hexdigest(): text for text in sorted(spelled)}
    batch_of = {fingerprint: draw(st.integers(0, 2)) for fingerprint in sorted(named)}
    found = [
        {fingerprint: named[fingerprint] for fingerprint, batch in batch_of.items() if batch == number}
        for number in range(3)
    ]
    return [batch for batch in found if batch]


def label(was: Store, now: Store, batch: Mapping[str, str]) -> None:
    """Say what the batch did to the bodies placed before it."""
    old, new = was.clusters(), now.clusters()
    pairs = list(itertools.combinations(sorted(old), 2))
    if any(old[left] != old[right] and new[left] == new[right] for left, right in pairs):
        event("a batch merged two clusters")
    if any(old[left] == old[right] and new[left] != new[right] for left, right in pairs):
        event("a batch split a cluster")
    if any(new[one] != old[one] for one in old):
        event("a batch moved an older body to another cluster")
    components_before, components = was.components(), now.components()
    if any(
        components_before[left] != components_before[right] and components[left] == components[right]
        for left, right in pairs
    ):
        event("a batch merged two components")
    reached = {components[one] for one in batch}
    if any(components[one] not in reached for one in old):
        event("a batch left a component alone")


@settings(max_examples=400, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(batches())
def test_after_every_batch_the_places_are_those_of_placing_everything(
    generated: list[dict[str, str]],
) -> None:
    store = Store()
    for batch in generated:
        was = Store()
        was.places = dict(store.places)
        store.add(batch)
        label(was, store, batch)
        store.check()


@settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.too_slow])
@given(batches(), st.sampled_from((0.5, 0.95)), st.sampled_from((0.6, 1.0)))
def test_the_places_are_those_of_placing_everything_at_other_thresholds(
    generated: list[dict[str, str]], jaccard: float, containment: float
) -> None:
    store = Store(NearDuplicateThresholds(jaccard=jaccard, containment=containment))
    for batch in generated:
        store.add(batch)
        store.check()


# ------------------------------------------------------------------------------------------------
# One case of each thing a new body does, worked by hand
# ------------------------------------------------------------------------------------------------

A: Final = passage(11, 100)
CUT: Final = A[30:60]
#: Holds the cut among words of its own: 26 of its 96 shingles are A's, 0.27, so A and B do not overlap.
B: Final = [*passage(12, 35), *CUT, *passage(13, 35)]


def named(**texts: Sequence[str]) -> dict[str, str]:
    """Each text under a fingerprint that sorts as its name does."""
    return {name: " ".join(words) for name, words in texts.items()}


def placed(*weeks: Mapping[str, str]) -> Store:
    store = Store()
    for batch in weeks:
        store.add(batch)
        store.check()
    return store


def test_a_new_copy_of_two_bodies_merges_their_clusters() -> None:
    far = list(A)
    far[20], far[50], far[80] = "one", "two", "three"  # 81 of 111 shingles: no copy of A
    between = list(A)
    between[50], between[80] = "two", "three"  # a copy of each
    store = placed(named(b=A, c=far))
    assert store.clusters() == {"b": "b", "c": "c"}

    store = placed(named(b=A, c=far), named(d=between))

    assert store.clusters() == {"b": "b", "c": "b", "d": "b"}


def test_a_second_body_that_holds_a_cut_takes_it_out_of_the_first() -> None:
    assert placed(named(a=A, c=CUT)).clusters() == {"a": "a", "c": "a"}

    store = placed(named(a=A, c=CUT), named(b=B))

    assert store.clusters() == {"a": "a", "b": "b", "c": "c"}
    assert set(store.components().values()) == {"a"}


def test_a_new_body_of_a_smaller_fingerprint_renames_the_cluster_and_the_component() -> None:
    store = placed(named(b=A, c=A[:95]), named(a=[*A, "more"]))

    assert store.clusters() == store.components() == {"a": "a", "b": "a", "c": "a"}


def stock(number: int) -> list[str]:
    """A body of 70 words of its own that opens and closes as the cut does, and does not hold it."""
    return [*CUT[:6], *passage(500 + number, 70), *CUT[-6:]]


def test_new_bodies_that_only_open_and_close_like_a_cut_make_it_too_common() -> None:
    """Nine other clusters hold both its ends, over the limit of eight, and it leaves A: none of them is
    joined to it or holds it, so only the third dependency says it must be looked at again."""
    others = {f"s{number}": " ".join(stock(number)) for number in range(MAX_CONTAINER_CLUSTERS)}
    first = named(a=A, c=CUT) | dict(itertools.islice(others.items(), MAX_CONTAINER_CLUSTERS - 1))
    assert placed(first).clusters()["c"] == "a"  # A's and seven others' clusters: eight, not over

    store = placed(first, {"s7": others["s7"]})

    assert store.clusters()["c"] == "c"


def test_a_new_short_body_joins_the_components_of_all_that_open_and_close_like_it() -> None:
    store = placed(named(p=stock(1), q=stock(2)))
    assert store.components() == {"p": "p", "q": "q"}

    store = placed(named(p=stock(1), q=stock(2)), named(r=CUT))

    assert store.components() == {"p": "p", "q": "p", "r": "p"}
    assert store.clusters() == {"p": "p", "q": "q", "r": "r"}


@pytest.mark.parametrize("cut_first", [True, False])
def test_the_longest_short_body_depends_on_all_that_open_and_close_like_it(cut_first: bool) -> None:
    """59 shingles is short and 60 is not."""
    for length, component in ((SHORT_BODY_SHINGLES + 3, "p"), (SHORT_BODY_SHINGLES + 4, "r")):
        cut = passage(31, length)
        weeks = [named(r=cut), named(p=[*cut[:5], *passage(32, 80), *cut[-5:]])]

        store = placed(*(weeks if cut_first else reversed(weeks)))

        assert store.components()["r"] == component


def test_a_larger_new_body_holding_a_stored_one_reaches_it_and_a_smaller_one_held() -> None:
    """Each direction of containment, with bodies too unlike in size for any band to pair them."""
    long = passage(21, 900)
    assert placed(named(b=long[400:520]), named(a=long)).clusters() == {"a": "a", "b": "a"}
    assert placed(named(a=long), named(b=long[400:520])).clusters() == {"a": "a", "b": "a"}


def test_two_bodies_of_the_same_few_words_are_found() -> None:
    """Fewer words than a shingle takes: the body's one shingle is all of it, and only a body of the same
    words holds it. Punctuation keeps two fingerprints of one text apart."""
    store = placed({"b": "word1 word2 word3", "c": "word1 word2 word3 word4"}, {"a": "word1, word2 word3."})

    assert store.clusters() == {"a": "a", "b": "a", "c": "c"}


def test_only_the_components_reached_are_clustered_again(monkeypatch: pytest.MonkeyPatch) -> None:
    indexed: list[list[str]] = []

    class Recorded(CutIndex):
        def __init__(self, *args: object, **kwargs: object) -> None:
            super().__init__(*args, **kwargs)  # type: ignore[arg-type]
            indexed.append(self.fingerprints)

    apart = {f"z{number}": " ".join(passage(600 + number, 80)) for number in range(5)}
    store = Store()
    store.add(named(a=A, c=CUT) | apart)
    monkeypatch.setattr(placed_components, "CutIndex", Recorded)

    store.add(named(b=B))
    assert indexed == [["a", "b", "c"]]
    store.add({})
    assert len(indexed) == 1, "with nothing new, nothing is clustered"

    monkeypatch.undo()
    store.check()


def test_a_body_placed_before_and_now_gone_is_refused() -> None:
    """Taking a body out can split a component, which this never looks for: the caller places afresh."""
    store = placed(named(a=A, c=CUT))

    with pytest.raises(ValueError, match="not among the bodies"):
        place_bodies(BodyWords(named(c=CUT)), {}, stored=store.places)


def test_a_shingle_is_found_only_where_a_word_begins() -> None:
    """Word numbers are four bytes each, and the bytes of a run of them can occur across their edges."""
    shingle = array("I", [1] * 5).tobytes()
    across = array("I", [256] * 6).tobytes()
    assert shingle in across

    has = placed_components._has_shingle  # pyright: ignore[reportPrivateUsage]

    assert not has(across, shingle)
    assert has(across + shingle, shingle)
    fewer = array("I", [1] * 3).tobytes()
    assert has(fewer, fewer)
    assert not has(shingle, fewer), "a body of five words has no shingle of three"


def test_a_new_and_a_stored_body_are_paired_by_any_one_band() -> None:
    """Signatures that agree on the four values of one band alone, each band in turn, and on three of
    them; a body with no words has no signature and is paired with nothing."""
    signature = array("I", range(MINHASH_PERMUTATIONS))
    paired = placed_components._paired_by_bands  # pyright: ignore[reportPrivateUsage]
    for band in range(LSH_BANDS):
        other = array("I", range(1000, 1000 + MINHASH_PERMUTATIONS))
        at = slice(band * LSH_ROWS_PER_BAND, (band + 1) * LSH_ROWS_PER_BAND)
        other[at] = signature[at]
        assert paired(["new"], ["old", "empty"], {"new": signature, "old": other}) == [("new", "old")]
        other[at.start] += 1
        assert paired(["new"], ["old"], {"new": signature, "old": other}) == []
