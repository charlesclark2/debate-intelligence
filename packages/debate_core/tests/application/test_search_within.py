"""Searching within a saved search: a local filter over a `search --save` file (v1-e08-t27).

The rule, as the spec and the PM's context of 2026-12-03 give it: a saved result is kept when its
title holds every word typed, or when one of its subjects holds every word typed. Words are t15's
(:func:`debate_core.application.search_narrowing.words`): runs of letters and digits, compared
ignoring case, so a hyphen or an apostrophe, straight or curly, splits a word. Kept results keep
their saved rank and their saved order. A file whose results carry no subjects matches titles only.

Every saved document below is written by hand, and every expected rank is read off it by hand
(working agreement 6). Each rule has a case its nearest wrong rule answers differently: "any word"
keeps more than "every word" on `invented mammoth`, a re-sort by title or a renumbering changes
`invented`'s ranks, part of a word matches nothing (`vanish`), and a subject's words never combine with
the title's.
"""

from __future__ import annotations

import copy
from typing import Any, Final

import pytest

from debate_core.application.federated_dedupe import merge_group
from debate_core.application.search_within import (
    NotASavedSearch,
    NoWordsToMatch,
    SavedSearch,
    read_saved_search,
    result_subjects,
    within,
)
from debate_core.domain.discovery import CandidateResult, Subject, SubjectScheme

KEYWORD: Final = SubjectScheme.OPENALEX_KEYWORD


def subject(name: str) -> dict[str, Any]:
    return {"name": name, "scheme": "openalex_keyword", "id": "https://openalex.org/keywords/" + name}


def saved_result(rank: int, title: str, *subjects: str) -> dict[str, Any]:
    """One result as `search --save` writes it, with the keys a reader of this module looks at and a
    few it must leave alone. `subjects` is left out when there are none, as the writer leaves it out."""
    result: dict[str, Any] = {
        "rank": rank,
        "provider_order": rank,
        "score": 1.0 / rank,
        "title": title,
        "url": f"https://journal.example.org/invented/{rank}",
        "publication": "Invented Journal",
        "published_at": "2024-03-01T00:00:00+00:00",
        "source_type": "SCHOLARLY",
        "explanation": "placeholder",
    }
    if subjects:
        result["subjects"] = [subject(name) for name in subjects]
    return result


SAVED: Final[dict[str, Any]] = {
    "search_id": "01KAZ0000000000000000000T7",
    "query": "de-extinction",
    "status": "COMPLETE",
    "results": [
        saved_result(
            1, "Reviving lost species: an invented ledger of costs", "conservation ethics", "animal welfare"
        ),
        saved_result(
            2, "Duties to the vanished: a placeholder essay", "conservation ethics", "nature's value"
        ),
        saved_result(3, "Invented ecologies after the mammoth’s return", "woolly mammoth", "reintroduction"),
        saved_result(4, "Who speaks for the resurrected animal", "animal welfare", "human-animal relations"),
        saved_result(5, "Mourning the passenger pigeon: an invented elegy"),
        saved_result(
            6, "A made-up field report on genetic rescue", "genetic rescue", "biodiversity conservation"
        ),
    ],
    "narrowing": [],
}
"""Six results; the fifth carries no subjects. Rank 3's title has a curly apostrophe."""


def saved(document: dict[str, Any] | None = None) -> SavedSearch:
    return read_saved_search(copy.deepcopy(SAVED if document is None else document))


def without_subjects() -> dict[str, Any]:
    """The same search as a build before v1-e08-t27 saved it: no result carries `subjects`."""
    document = copy.deepcopy(SAVED)
    for result in document["results"]:
        result.pop("subjects", None)
    return document


def kept_ranks(document: SavedSearch, typed: str) -> list[int]:
    return [result.rank for result in within(document, typed).kept]


# ------------------------------------------------------------------------------------------------
# Which results are kept
# ------------------------------------------------------------------------------------------------


def test_within_keeps_a_result_whose_title_holds_the_word() -> None:
    assert kept_ranks(saved(), "mourning") == [5]


def test_within_keeps_a_result_on_its_subject_alone() -> None:
    """No title holds `conservation` or `ethics`: ranks 1 and 2 are kept on their subject."""
    assert kept_ranks(saved(), "conservation ethics") == [1, 2]


def test_within_keeps_nothing_for_a_word_in_neither_title_nor_subject() -> None:
    match = within(saved(), "cloning")

    assert (match.kept, match.of) == ((), 6)


def test_within_needs_every_word_not_any_word() -> None:
    """Only rank 3's title holds both words. With any word, ranks 1 and 5 (`invented`) would join."""
    assert kept_ranks(saved(), "invented mammoth") == [3]


def test_within_does_not_combine_a_titles_words_with_a_subjects() -> None:
    """Rank 4's subject `human-animal relations` holds both of `animal relations`, so rank 4 is kept.
    Its title holds `resurrected` and its subject `animal welfare` holds `welfare`, but no one of them
    holds both, so `resurrected welfare` keeps nothing."""
    assert kept_ranks(saved(), "animal relations") == [4]
    assert kept_ranks(saved(), "resurrected welfare") == []


def test_within_keeps_the_saved_rank_and_order() -> None:
    """`invented` is in ranks 1, 3 and 5's titles. Sorted by title they would be 3, 5, 1; renumbered,
    1, 2, 3."""
    match = within(saved(), "invented")

    assert [(result.rank, result.title) for result in match.kept] == [
        (1, "Reviving lost species: an invented ledger of costs"),
        (3, "Invented ecologies after the mammoth’s return"),
        (5, "Mourning the passenger pigeon: an invented elegy"),
    ]


def test_within_reads_the_saved_rank_not_the_files_order() -> None:
    document = copy.deepcopy(SAVED)
    document["results"].reverse()

    assert kept_ranks(saved(document), "invented") == [1, 3, 5]


def test_within_ignores_case() -> None:
    assert kept_ranks(saved(), "CONSERVATION Ethics") == [1, 2]


def test_within_splits_on_an_apostrophe_straight_or_curly() -> None:
    """`mammoth's` is the words `mammoth` and `s`. Rank 3's title writes it with a curly apostrophe;
    its subject `woolly mammoth` has no `s`, so the title keeps it. `nature's` finds rank 2's subject."""
    assert kept_ranks(saved(), "mammoth's") == [3]
    assert kept_ranks(saved(), "mammoth’s") == [3]
    assert kept_ranks(saved(), "nature's") == [2]
    assert kept_ranks(saved(), "natures") == []


def test_within_splits_on_a_hyphen_and_matches_whole_words() -> None:
    """`made-up` is two words, both in rank 6's title. `vanish` is part of rank 2's `vanished` and
    `conserv` part of `conservation` (ranks 1, 2 and 6's subjects), but neither is a word of them."""
    assert kept_ranks(saved(), "made up") == [6]
    assert kept_ranks(saved(), "vanished") == [2]
    assert kept_ranks(saved(), "vanish") == []
    assert kept_ranks(saved(), "conserv") == []


def test_within_refuses_typed_text_with_no_words() -> None:
    with pytest.raises(NoWordsToMatch):
        within(saved(), "' - !")


# ------------------------------------------------------------------------------------------------
# A file saved before results kept their subjects
# ------------------------------------------------------------------------------------------------


def test_within_an_older_file_matches_titles_only_and_says_so() -> None:
    older = saved(without_subjects())

    assert older.keeps_subjects is False
    assert kept_ranks(older, "mourning") == [5]
    assert kept_ranks(older, "conservation ethics") == []
    assert within(older, "mourning").by_subjects is False


def test_within_a_file_with_subjects_matches_on_them() -> None:
    assert saved().keeps_subjects is True
    assert within(saved(), "mourning").by_subjects is True


# ------------------------------------------------------------------------------------------------
# What is not a saved search
# ------------------------------------------------------------------------------------------------


def broken(change: str) -> object:
    document: Any = copy.deepcopy(SAVED)
    first = document["results"][0]
    if change == "list":
        return [document]
    if change == "no search id":
        del document["search_id"]
    elif change == "no query":
        del document["query"]
    elif change == "no results":
        del document["results"]
    elif change == "results not a list":
        document["results"] = {"1": first}
    elif change == "a result not an object":
        document["results"][0] = "rank 1"
    elif change == "no rank":
        del first["rank"]
    elif change == "rank a boolean":
        first["rank"] = True
    elif change == "rank zero":
        first["rank"] = 0
    elif change == "no title":
        del first["title"]
    elif change == "subjects not a list":
        first["subjects"] = "conservation ethics"
    elif change == "a subject without a name":
        first["subjects"] = [{"scheme": "openalex_keyword"}]
    return document


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("list", "it holds a JSON array, not a search object"),
        ("no search id", "it has no search_id"),
        ("no query", "it has no query"),
        ("no results", "it has no results list"),
        ("results not a list", "it has no results list"),
        ("a result not an object", "its result 1 is not an object"),
        ("no rank", "its result 1 has no rank"),
        ("rank a boolean", "its result 1 has no rank"),
        ("rank zero", "its result 1 has no rank"),
        ("no title", "its result 1 has no title"),
        ("subjects not a list", "its result 1's subjects are not a list of named subjects"),
        ("a subject without a name", "its result 1's subjects are not a list of named subjects"),
    ],
)
def test_within_refuses_a_document_that_is_not_a_saved_search(change: str, reason: str) -> None:
    with pytest.raises(NotASavedSearch) as refused:
        read_saved_search(broken(change))

    assert str(refused.value) == reason


# ------------------------------------------------------------------------------------------------
# A result's subjects, as search --save writes them
# ------------------------------------------------------------------------------------------------


def candidate(provider: str, *names: str) -> CandidateResult:
    return CandidateResult(
        provider=provider,
        title="Invented work",
        url="https://journal.example.org/invented/one",
        subjects=tuple(Subject(scheme=KEYWORD, name=name) for name in names),
    )


def test_a_results_subjects_for_within_are_every_members_once_ignoring_case() -> None:
    """A source two providers found carries both records' subjects, the first record's name for one
    both name, in the order the records list them."""
    merged = merge_group(
        [
            candidate("openalex", "Animal welfare", "cloning"),
            candidate("crossref", "animal welfare", "ethics"),
        ]
    )

    assert [item.name for item in result_subjects(merged)] == ["Animal welfare", "cloning", "ethics"]


def test_a_result_without_subjects_has_none_for_within() -> None:
    assert result_subjects(merge_group([candidate("openalex")])) == ()
