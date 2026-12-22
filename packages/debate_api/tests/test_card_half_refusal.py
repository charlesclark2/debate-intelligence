"""A card half that cannot be loaded refuses the card, clearly, and never the search (`v1-e39-t35`).

The PM's ruling Q2 of 2026-12-21: on a format 5 index the card page, Copy card and the download read
the card half, which the function fetches on the first card an environment shows; if that half is
missing, damaged or another index's, those three answer `503` with a sentence that says the search
still works, and the results page goes on answering. Through the real app, with the conftest worlds'
invented corpus; the card half's object is taken out of the in-memory bucket before any card is asked.
"""

from __future__ import annotations

from typing import Any, Final

import pytest

CARDS_UNAVAILABLE_HEADING: Final = "Cards are not available right now"
CARDS_UNAVAILABLE: Final = (
    "The search still works, but this card could not be loaded. Try again in a few minutes."
)
DOWNLOAD_UNAVAILABLE: Final = (
    "The search still works, but the cards could not be loaded for a download. Try again in a few minutes."
)


def without_card_half(world: Any) -> Any:
    del world.index_source.objects[world.index.card_object_key]
    return world


@pytest.fixture
def student(search_world: Any) -> Any:
    search_world.signed_in_student()
    return without_card_half(search_world)


def test_a_card_page_without_its_card_half_answers_503_and_says_the_search_still_works(student: Any) -> None:
    response = student.browser.get(student.card_path("featured"))

    assert response.status_code == 503
    assert CARDS_UNAVAILABLE_HEADING in response.text and CARDS_UNAVAILABLE in response.text
    assert "Search is not available right now" not in response.text
    assert [record.action.value for record in student.audit.records] == []


def test_copy_card_without_its_card_half_answers_503_with_the_same_sentence(student: Any) -> None:
    response = student.browser.get(student.card_path("featured") + "/copy")

    assert response.status_code == 503
    assert response.json() == {"message": CARDS_UNAVAILABLE}


def test_the_results_page_answers_while_the_card_half_cannot_be_loaded(student: Any) -> None:
    student.browser.get(student.card_path("featured"))

    response = student.browser.get("/search?q=zephyr")

    assert response.status_code == 200
    assert student.card_path("featured") in response.text


def test_a_download_without_the_card_half_answers_503_and_says_the_search_still_works(
    download_world: Any,
) -> None:
    download_world.signed_in_student()
    student = without_card_half(download_world)

    response = student.download("download")

    assert response.status_code == 503
    assert response.json() == {"message": DOWNLOAD_UNAVAILABLE}
    assert student.built == []
