"""Which words the American English Hunspell list holds (v1-e09-t95).

**The list is three files in this package, never fetched:** `data/en_US.dic`, `data/en_US.aff` and
`data/README_en_US.txt`, unmodified from the release hunspell-en_US-2020.12.07 of SCOWL
(wordlist.sourceforge.net). The README is the license: use and distribution are free, and its notices must be
kept, so it ships beside the list. `data/en_US.sha256` pins all three in `shasum -a 256` format. A newer list
could change what a stored PDF reads as, so one comes only with a new version of the layout rules.

The `.dic` file holds words with flags, and the `.aff` file says which endings and beginnings each flag adds.
:func:`words_in` works out every word from both. Only words in small letters are kept: the list's names could
make a surname of two halves that are not one.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Iterator
from dataclasses import dataclass
from importlib import resources
from typing import Final

__all__ = ["AFFIX_FILE", "HASH_FILE", "LICENSE_FILE", "WORD_FILE", "is_a_word", "words_in"]

WORD_FILE: Final = "data/en_US.dic"
AFFIX_FILE: Final = "data/en_US.aff"
LICENSE_FILE: Final = "data/README_en_US.txt"
HASH_FILE: Final = "data/en_US.sha256"

_POSSESSIVES: Final = ("'s", "\u2019s")


def is_a_word(text: str) -> bool:
    """Whether the list has `text`, whatever its capitals; "town's" is one when "town" is."""
    word = text.lower()
    return word in _the_list() or (word.endswith(_POSSESSIVES) and word[:-2] in _the_list())


def words_in(dictionary: str, affixes: str) -> frozenset[str]:
    """Every word in small letters, two letters or more, that a Hunspell `.dic` and its `.aff` spell."""
    rules = _affix_rules(affixes)
    words: set[str] = set()
    for line in dictionary.splitlines()[1:]:  # the first line says how many there are
        word, _, flags = line.partition("/")
        beginnings = [rule for flag in flags for rule in rules.get(("PFX", flag), ())]
        endings = [rule for flag in flags for rule in rules.get(("SFX", flag), ())]
        spelled = [(word, True)]
        spelled += [(made, rule.crosses) for rule in endings if (made := rule.ends(word)) is not None]
        words.update(made for made, _ in spelled)
        for rule in beginnings:
            words.update(
                f"{rule.added}{made.removeprefix(rule.taken)}"
                for made, crosses in spelled
                if made == word or (crosses and rule.crosses)
            )
    return frozenset(word for word in words if len(word) > 1 and word.isalpha() and word.islower())


@functools.cache
def _the_list() -> frozenset[str]:
    """The bundled list's words, worked out once, the first time a word is asked for."""
    package = resources.files("debate_core.retrieval")
    dictionary, affixes = (package.joinpath(name).read_text("utf-8") for name in (WORD_FILE, AFFIX_FILE))
    return words_in(dictionary, affixes)


@dataclass(frozen=True, slots=True)
class _Affix:
    """One line of a flag's rule: what it takes off a word, what it adds, and to which words."""

    taken: str
    added: str
    wanted: re.Pattern[str]
    crosses: bool
    """Whether a word may have this ending and a beginning too."""

    def ends(self, word: str) -> str | None:
        if not word.endswith(self.taken) or self.wanted.search(word) is None:
            return None
        return f"{word.removesuffix(self.taken)}{self.added}"


def _affix_rules(affixes: str) -> dict[tuple[str, str], list[_Affix]]:
    """The rules of each flag, by "PFX" or "SFX" and the flag.

    A rule's first line is `SFX flag crosses how-many`, and each other `SFX flag taken added wanted`.
    """
    rules: dict[tuple[str, str], list[_Affix]] = {}
    crosses = False
    for kind, flag, *rest in _affix_lines(affixes):
        if (kind, flag) not in rules:
            crosses = rest[0] == "Y"
            rules[kind, flag] = []
            continue
        taken, added, wanted = ("" if one == "0" else one for one in rest)
        rules[kind, flag].append(
            _Affix(
                taken,
                added,
                re.compile(f"^{wanted}" if kind == "PFX" else f"{wanted}$"),
                crosses,
            )
        )
    return rules


def _affix_lines(affixes: str) -> Iterator[list[str]]:
    for line in affixes.splitlines():
        if line.startswith(("PFX ", "SFX ")):
            yield line.split()
