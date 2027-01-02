import pytest

from debate_core.retrieval.robots_words import robots_sentence


@pytest.mark.parametrize("reason", [None, "a_reason_from_a_later_version"])
def test_a_robots_refusal_with_no_reason_this_version_knows_claims_neither_case(reason: str | None) -> None:
    assert robots_sentence(reason) == (
        "The site's robots rules forbid this page, or they could not be read, so it was not fetched"
    )
