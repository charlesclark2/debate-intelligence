"""The cite metric, field by field, on invented cites (v1-e09-t20, the PM's ruling of 2026-12-15, Q3).

Every expected score is worked out by hand in the comment beside it, from the invented names and
titles the test writes. Nothing here reads a golden case.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest
from tests.evals.cites.gold import CiteGold
from tests.evals.cites.metrics import (
    CardScores,
    Integrity,
    author_score,
    corpus_cite_score,
    date_score,
    fold,
    integrity,
    publication_score,
    quals_score,
    quals_unstated,
    score_card,
    surname,
    title_score,
    token_f1,
)

from debate_core.domain import Citation, CitationField, CitationFieldSource
from debate_core.domain.enums import DatePrecision

DAY, MONTH, YEAR = DatePrecision.DAY, DatePrecision.MONTH, DatePrecision.YEAR


def person(*authors: str) -> CiteGold:
    return CiteGold("ld-901", authors, "2026-03-14", "Tidal power and the grid", ("Coastal Review",), ())


def organization(name: str, *aliases: str) -> CiteGold:
    return CiteGold(
        "ld-902",
        (name,),
        "2026",
        "Report",
        ("Harbor Institute",),
        (),
        organization=True,
        author_aliases=aliases,
    )


# --------------------------------------------------------------------------------------------
# Folding and words
# --------------------------------------------------------------------------------------------


def test_folding_reads_entities_and_drops_accents_case_and_punctuation() -> None:
    assert fold("Isn&#8217;t  Café—Energy+Leader!") == "isn t cafe energy leader"
    assert fold("No, Taiwan isn’t") == fold("no taiwan isn't") == "no taiwan isn t"
    assert fold("台北時報") == ""


def test_token_f1_counts_repeated_words_and_is_zero_when_either_side_is_empty() -> None:
    # gold 5 words, got 8 sharing the 5: precision 5/8, recall 1, F1 = 10/13
    gold = ["breaking", "encryption", "or", "breaking", "democracy"]
    assert token_f1(gold, [*gold, "context", "by", "trf"]) == pytest.approx(10 / 13)
    # "breaking" once in got: 4 in common; P = 4/4, R = 4/5, F1 = 8/9
    assert token_f1(gold, ["breaking", "encryption", "or", "democracy"]) == pytest.approx(8 / 9)
    assert token_f1(gold, []) == token_f1([], gold) == 0.0


# --------------------------------------------------------------------------------------------
# Author
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Olivia A. Garard", "garard"),
        ("Garard, Olivia", "garard"),
        ("Garard, O. A.", "garard"),
        ("Brian Blase, PhD", "blase"),
        ("Martin Luther King Jr.", "king"),
        ("Ambassador Mark A. Green", "green"),
        ("jackson-diianni", "diianni"),
        ("Lydia O'Neal", "neal"),
        ("", ""),
    ],
)
def test_a_surname_is_the_last_word_or_the_word_before_the_comma(name: str, expected: str) -> None:
    assert surname(name) == expected


def test_author_f1_is_over_surnames_whatever_their_order_and_first_names() -> None:
    gold = person("Liviu Horovitz", "Elisabeth Suh")
    # one of two: P = 1, R = 1/2, F1 = 2/3; the first is right
    assert author_score(gold, ("Liviu Horovitz",)) == (pytest.approx(2 / 3), True)
    # both, the other way round and surname first: F1 1, the first is wrong
    assert author_score(gold, ("Suh, Elisabeth", "L. Horovitz")) == (1.0, False)
    assert author_score(person("Georgina Gustin"), ("Vernon Loeb",)) == (0.0, False)
    assert author_score(gold, None) == (0.0, False)
    assert author_score(gold, ()) == (0.0, False)


def test_an_organization_matches_its_name_or_an_alias_at_an_f1_of_four_fifths() -> None:
    gold = organization("Harbor Institute for Tidal Studies", "HITS")
    assert author_score(gold, ("Harbor Institute for Tidal Studies",)) == (1.0, True)
    assert author_score(gold, ("Hits",)) == (1.0, True)
    # 5 words against 5, 4 shared: P = R = 4/5, F1 = 4/5, which counts
    assert author_score(gold, ("Harbor Institute for Tidal Research",)) == (1.0, True)
    # 4 shared of 5 gold words, got 7: P = 4/7, R = 4/5, F1 = 2/3 < 4/5
    assert author_score(gold, ("The Harbor Institute for Tidal Research Group",)) == (0.0, False)
    # a person who made the file is not the organization; the second name is
    assert author_score(gold, ("Kowal, Edda", "HITS")) == (1.0, False)


# --------------------------------------------------------------------------------------------
# Date
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("gold", "day", "precision", "expected"),
    [
        ("2024-08-12", date(2024, 8, 12), DAY, 1.0),
        ("2024-08-12", date(2024, 8, 13), DAY, 0.5),
        ("2024-08-12", date(2024, 9, 12), DAY, 0.5),
        ("2024-08-12", date(2024, 8, 1), MONTH, 0.5),
        ("2024-08-12", date(2024, 1, 1), YEAR, 0.5),
        ("2024-08-12", date(2023, 8, 12), DAY, 0.0),
        ("2024-08-12", None, DAY, 0.0),
        ("2024-08", date(2024, 8, 30), DAY, 1.0),
        ("2024-08", date(2024, 8, 1), MONTH, 1.0),
        ("2024-08", date(2024, 9, 1), DAY, 0.5),
        ("2024-08", date(2024, 1, 1), YEAR, 0.5),
        ("2022", date(2022, 10, 12), DAY, 1.0),
        ("2022", date(2022, 1, 1), YEAR, 1.0),
        ("2022", date(2021, 12, 31), DAY, 0.0),
    ],
)
def test_a_date_scores_at_the_golds_precision(
    gold: str, day: date | None, precision: DatePrecision, expected: float
) -> None:
    assert date_score(gold, day, precision) == expected


# --------------------------------------------------------------------------------------------
# Title and publication
# --------------------------------------------------------------------------------------------


def test_a_title_scores_its_word_f1_and_whether_it_is_the_same() -> None:
    gold = "No, Taiwan isn’t spending enough on defense"
    assert title_score(gold, "No, Taiwan isn&#8217;t spending enough on defense") == (1.0, True)
    suffixed = title_score(
        "Breaking encryption or breaking democracy?",
        "Breaking encryption or breaking democracy? | Context by TRF",
    )
    assert suffixed == (pytest.approx(10 / 13), False)
    assert title_score(gold, None) == (0.0, False)


@pytest.mark.parametrize(
    ("publication", "expected"),
    [
        ("The Yale Review of International Studies", 1.0),
        ("Yale Review of International Studies", 1.0),
        ("YALE REVIEW OF INTERNATIONAL STUDIES.", 1.0),
        ("Yale Review", 0.0),
        ("The Yale Review of International Studies News", 0.0),
        ("耶鲁国际研究评论", 0.0),
        (None, 0.0),
    ],
)
def test_a_publication_is_one_of_the_golds_names_a_leading_the_aside(
    publication: str | None, expected: float
) -> None:
    assert publication_score(("Yale Review of International Studies", "YRIS"), publication) == expected


def test_a_publication_alias_counts_as_the_name() -> None:
    assert publication_score(("Yale Review of International Studies", "YRIS"), "yris") == 1.0


# --------------------------------------------------------------------------------------------
# Quals
# --------------------------------------------------------------------------------------------


def test_quals_score_the_share_of_key_phrases_found_as_whole_words() -> None:
    keys = (("senior fellow",), ("tidal policy program", "tidal program"))
    assert quals_score(keys, "a senior fellow and co-director of the Tidal Policy Program") == 1.0
    assert quals_score(keys, "Senior Fellow, Harbor Institute") == 0.5
    assert quals_score(keys, "director of the Tidal Program") == 0.5
    assert quals_score(keys, "fellow") == 0.0
    assert quals_score(keys, None) == 0.0
    assert quals_score(keys, "") == 0.0
    # "usc" inside "music" is not the word
    assert quals_score((("usc",),), "writes on music") == 0.0
    assert quals_score((("investing com",),), "reporter for Investing.com") == 1.0


def test_quals_are_not_scored_where_the_gold_has_none() -> None:
    assert quals_score((), "a senior fellow") is None
    assert quals_score((), None) is None


# --------------------------------------------------------------------------------------------
# A card
# --------------------------------------------------------------------------------------------


def text_field(value: str, source: CitationFieldSource = CitationFieldSource.JSON_LD) -> CitationField[str]:
    return CitationField[str](value=value, source=source, verified=False, raw=value)


def test_a_card_is_scored_field_by_field_on_the_day_its_cite_prints() -> None:
    gold = CiteGold(
        "pf-901",
        ("Noor Haddad",),
        "2023-07-14",
        "The tide tables, revised",
        ("Harbor Times",),
        (("staff writer",), ("harbor times",)),
    )
    citation = Citation(
        authors=CitationField[tuple[str, ...]](
            value=("Noor Haddad",), source=CitationFieldSource.BYLINE, verified=True, raw="By Noor Haddad"
        ),
        # 16:00 UTC on the 13th is the 14th where the page was published, and the 14th is what prints
        published_at=CitationField[datetime](
            value=datetime(2023, 7, 13, 16, 0, tzinfo=UTC),
            source=CitationFieldSource.JSON_LD,
            verified=True,
            raw="2023-07-14T00:00:00+08:00",
        ),
        title=text_field("The tide tables, revised | Harbor Times"),
        publication=text_field("Harbor Times", CitationFieldSource.OPENGRAPH),
        author_credentials=CitationField[str](
            value="staff writer at the Harbor Gazette",
            source=CitationFieldSource.MODEL,
            raw="cite.choose@1.0.0: region 1",
        ),
    )
    scores = score_card(gold, citation)
    # title: 4 gold words, 6 got, 4 shared: P = 2/3, R = 1, F1 = 4/5; quals: 1 of 2 phrases
    assert scores == CardScores(
        author=1.0,
        first_author=True,
        date=1.0,
        title=pytest.approx(0.8),  # pyright: ignore[reportArgumentType]
        title_exact=False,
        publication=1.0,
        quals=0.5,
        quals_present=True,
        quals_words=6,
        integrity=Integrity(),
    )
    # (1 + 1 + 0.8 + 1 + 0.5) / 5
    assert scores.cite_score == pytest.approx(0.86)


def test_a_card_whose_gold_has_no_quals_averages_four_fields() -> None:
    gold = CiteGold("pf-902", ("Noor Haddad",), "2023", "Tides", ("Harbor Times",), ())
    scores = score_card(gold, Citation(title=text_field("Tides")))
    # author 0, date 0, title 1, publication 0; quals not scored, and none present
    assert (scores.quals, scores.quals_present, scores.quals_words) == (None, False, None)
    assert scores.cite_score == pytest.approx(0.25)


def test_a_models_field_must_be_unverified_and_name_its_prompt() -> None:
    named = CitationField[str](
        value="staff writer", source=CitationFieldSource.MODEL, raw="cite.choose@1.0.0: region 1"
    )
    unnamed = CitationField[str](
        value="staff writer", source=CitationFieldSource.MODEL, raw="written from the bio"
    )
    # A verified model field cannot be built; one read past validation is still counted.
    verified = CitationField[str].model_construct(
        value="Harbor Times",
        source=CitationFieldSource.MODEL,
        verified=True,
        raw="cite.choose@1.0.0: candidate 2",
    )
    assert integrity(Citation(author_credentials=named)) == Integrity()
    assert integrity(Citation(author_credentials=unnamed)) == Integrity(model_unnamed=1)
    assert integrity(Citation.model_construct(publication=verified, author_credentials=unnamed)) == Integrity(
        model_verified=1, model_unnamed=1
    )
    harvested = CitationField[str](value="Harbor Times", source=CitationFieldSource.META_TAG, verified=True)
    assert integrity(Citation(publication=harvested)) == Integrity()


def test_quals_the_named_page_does_not_state_are_counted() -> None:
    page = "Mara Quell reported from Saltmarsh. Division of Tidal Research, Harbor Institute."
    assert quals_unstated("former reporter at the Harbor Institute", page) == ()
    assert quals_unstated("chief economist at Harbor Bank", page) == ("chief", "economist", "bank")

    written = CitationField[str](
        value="economist", source=CitationFieldSource.MODEL, raw="cite.choose@1.1.0: quals from region 1"
    )
    harvested = CitationField[str](value="economist", source=CitationFieldSource.BYLINE, raw="economist")
    assert integrity(Citation(author_credentials=written), page) == Integrity(quals_unstated=1)
    assert integrity(Citation(author_credentials=harvested), page) == Integrity()


def test_the_corpus_cite_score_is_the_mean_of_the_five_field_means() -> None:
    assert corpus_cite_score(
        {"author": 0.5, "date": 1.0, "title": 1.0, "publication": 0.0, "quals": 0.5}
    ) == pytest.approx(0.6)
    # a field no card has is left out: (0.5 + 1 + 1 + 0) / 4
    assert corpus_cite_score(
        {"author": 0.5, "date": 1.0, "title": 1.0, "publication": 0.0, "quals": None}
    ) == pytest.approx(0.625)
