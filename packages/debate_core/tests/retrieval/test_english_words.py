"""The American English word list that may settle a broken word (v1-e09-t95)."""

from __future__ import annotations

import hashlib
from importlib import resources

import pytest

from debate_core.retrieval.english_words import (
    AFFIX_FILE,
    HASH_FILE,
    LICENSE_FILE,
    WORD_FILE,
    is_a_word,
    words_in,
)

PACKAGE = resources.files("debate_core.retrieval")


def test_the_list_and_its_license_are_the_files_the_project_published() -> None:
    """The release hunspell-en_US-2020.12.07 of SCOWL. The digests are the PM's, of 2026-12-29."""
    published = {
        WORD_FILE: "f0b1a234bd178bdd01875b2a392a9647f888b8fe879f79c52aae62c2759b3647",
        AFFIX_FILE: "c7a8c4d08c29d237880844b1623099f59092602f189be38ce3912e457ff38bc1",
        LICENSE_FILE: "168b4c01cb841f766a72f310b065c04d09cff46376c37a81d799593ce751c371",
    }
    found = {name: hashlib.sha256(PACKAGE.joinpath(name).read_bytes()).hexdigest() for name in published}
    assert found == published
    pinned = "".join(f"{digest}  {name.removeprefix('data/')}\n" for name, digest in published.items())
    assert PACKAGE.joinpath(HASH_FILE).read_text(encoding="ascii") == pinned


@pytest.mark.parametrize(
    ("text", "is_one"),
    [
        *((word, True) for word in ("government", "governments", "Deescalate", "deescalation", "resign")),
        *((word, True) for word in ("simplified", "uncommonly", "disagreements", "town's", "town\u2019s")),
        # Names, a beginning that is no word, a letter, and halves of words.
        *((word, False) for word in ("america", "johnson", "de", "socio", "x", "ment", "strate", "")),
    ],
)
def test_a_word_is_one_with_its_endings_and_a_name_or_a_half_is_not(text: str, is_one: bool) -> None:
    assert is_a_word(text) is is_one


def test_each_flag_adds_its_endings_and_a_beginning_crosses_only_those_that_allow_it() -> None:
    affixes = """
PFX U Y 1
PFX U   0     un         .
SFX S Y 2
SFX S   y     ies        [^aeiou]y
SFX S   0     s          [^y]
SFX N N 1
SFX N   e     ion        e
"""
    dictionary = "5\ntidy/US\nlocate/UN\nParis/S\n1st/S\nof\n"
    assert words_in(dictionary, affixes) == {
        *("tidy", "tidies", "untidy", "untidies"),
        *("locate", "location", "unlocate"),
        "of",
    }
