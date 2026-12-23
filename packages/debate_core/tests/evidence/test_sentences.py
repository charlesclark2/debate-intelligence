"""How a paragraph is split into the sentences `card.markup` 2.0.0 names (v1-e09-t18, the PM's ruling Q1).

Every expected split below is written by hand on invented text. Together they pin what sentence rule
version 1 does. The rule is part of the prompt's contract: a change that moves any of these splits needs
a new :data:`SENTENCE_RULE_VERSION` and a new `card.markup` version, not a new expectation here.
"""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from debate_core.evidence.sentences import SENTENCE_RULE_VERSION, split_sentences, split_words


def _split(text: str) -> list[str]:
    return [text[start:end] for start, end in split_sentences(text)]


def test_the_rule_is_version_1() -> None:
    assert SENTENCE_RULE_VERSION == "1"


@pytest.mark.parametrize(
    "sentences",
    [
        pytest.param(["Tariffs rose.", "Prices followed."], id="two-sentences"),
        pytest.param(["Will it hold?", "It must!", "It did."], id="question-and-exclamation"),
        pytest.param(["Tariffs rose in 2019.", "Prices followed."], id="a-year-before-the-stop"),
        pytest.param(["Costs fell by half.", "12 ports closed."], id="a-number-starts-the-next"),
        pytest.param(["They waited\u2026", "Nothing came."], id="ellipsis-before-a-capital"),
        # Abbreviations
        pytest.param(["Dr. Marlow and Sen. Ortiz met Gov. Pell.", "They agreed."], id="titles"),
        pytest.param(["Acme Corp. Holdings sued.", "It lost."], id="company"),
        pytest.param(["The firm (Acme Corp.) Harbor Unit sued.", "It lost."], id="company-in-brackets"),
        pytest.param(["It sued Acme Corp.12", "Pell lost."], id="note-number-after-a-company"),
        pytest.param(["The U.S. Senate voted.", "It passed."], id="dotted-initials"),
        pytest.param(["It opened at 9 a.m. Tuesday.", "Few came."], id="a.m."),
        pytest.param(["Farms, mills, etc. Were counted."], id="etc-is-unsure-so-not-split"),
        pytest.param(["See No. 14 and Fig. 3 for this.", "Both agree."], id="abbreviation-before-a-number"),
        pytest.param(["The answer was no.", "The panel moved on."], id="the-word-no-ends-a-sentence"),
        pytest.param(["On Jan. 6 and Sept. 11 it met.", "It adjourned."], id="months"),
        # Initials
        pytest.param(["J. K. Alder wrote it.", "Few read it."], id="spaced-initials"),
        pytest.param(["J.K. Alder wrote it.", "Few read it."], id="joined-initials"),
        # Decimals
        pytest.param(["Growth hit 3.5 percent.", "It then fell to 1.25."], id="decimals"),
        pytest.param(["It cost $3.5 Million in all.", "Taxes paid it."], id="decimal-before-a-capital"),
        pytest.param(["Section 2.1 The Harbor Plan is short."], id="section-number"),
        # Citations
        pytest.param(["Alder et al. (2020) disagree.", "So does Pell."], id="et-al"),
        pytest.param(
            ["Ports failed (Alder, 2020, p. 4).", "Rail did not."], id="parenthesis-before-the-stop"
        ),
        pytest.param(["Pell v. Alder settled it.", "Nobody appealed."], id="case-name"),
        # Quotations
        pytest.param(["\u201cWe will not.\u201d", "The mayor left."], id="curly-quotation"),
        pytest.param(['"We will not."', "The mayor left."], id="straight-quotation"),
        pytest.param(["\u201cWill you?\u201d she asked.", "He nodded."], id="quotation-goes-on"),
        pytest.param(["The mayor paused.", "\u201cWe will not.\u201d"], id="opening-quotation"),
        pytest.param(["(It failed twice.)", "Then it worked."], id="closing-bracket"),
        # Footnote numbers after the stop
        pytest.param(["Exports doubled.12", "Imports fell."], id="note-number"),
        pytest.param(["Exports doubled.[12][13]", "Imports fell."], id="bracketed-notes"),
        pytest.param(["Exports doubled.[4, 7]", "Imports fell."], id="bracketed-list-of-notes"),
        pytest.param(["\u201cExports doubled.\u201d12", "Imports fell."], id="note-after-a-quotation"),
        pytest.param(["Exports doubled.\u00b9\u00b2", "Imports fell."], id="superscript-note"),
        pytest.param(["Exports doubled in 2020.12 Imports fell."], id="note-or-decimal-is-unsure"),
        # Headings and lists
        pytest.param(["The Case for Dredging"], id="heading"),
        pytest.param(["1. Build the seawall first."], id="numbered-item"),
        pytest.param(["12. Build the seawall.", "Then dredge."], id="numbered-item-of-two-sentences"),
        pytest.param(["iv. Build the seawall."], id="roman-item"),
        pytest.param(["b. Build the seawall."], id="lettered-item"),
        pytest.param(["\u2022 Build the seawall"], id="bullet"),
        # A stop that ends nothing
        pytest.param(["The approx. forty tugs left."], id="lower-case-goes-on"),
        pytest.param(["Visit harbor.example.org Today for maps."], id="a-dot-inside-a-word"),
        pytest.param(["The plan ( cf. (the annex) ) held."], id="lower-case-behind-a-bracket"),
    ],
)
def test_a_paragraph_splits_where_written_here(sentences: list[str]) -> None:
    assert _split(" ".join(sentences)) == sentences


def test_only_the_paragraph_given_is_read() -> None:
    """A sentence never crosses the break: the text around the paragraph changes nothing."""
    text = "One. Two\n\nthree. Four."

    assert split_sentences(text, 0, 8) == ((0, 4), (5, 8))
    assert split_sentences(text, 10, 22) == ((10, 16), (17, 22))


def test_space_at_the_edges_belongs_to_no_sentence() -> None:
    assert split_sentences("  One.   Two.  ") == ((2, 6), (9, 13))


def test_a_blank_paragraph_has_no_sentence() -> None:
    assert split_sentences("   ") == ()


def test_a_word_is_a_run_with_no_space() -> None:
    text = "The so-called  \u201ctreaty,\u201d 3.5% done"

    assert [text[a:b] for a, b in split_words(text, 0, len(text))] == [
        "The",
        "so-called",
        "\u201ctreaty,\u201d",
        "3.5%",
        "done",
    ]
    assert split_words(text, 4, 13) == ((4, 13),)


_PIECES = st.sampled_from(
    [
        *"aBz19",
        ".",
        "!",
        "?",
        "\u2026",
        " ",
        "  ",
        "\n",
        "\u00a0",
        '"',
        "\u201d",
        ")",
        "(",
        "[1]",
        "Mr",
        "U.S.",
        "no",
    ]
)


@given(st.lists(_PIECES, max_size=40).map("".join))
def test_every_word_is_in_exactly_one_sentence_in_order(text: str) -> None:
    """So every word has a number, and a sentence edge is never inside a word."""
    words = [word for start, end in split_sentences(text) for word in split_words(text, start, end)]

    assert words == list(split_words(text, 0, len(text)))
