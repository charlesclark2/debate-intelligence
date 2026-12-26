"""What a page says about one of its authors, and the two pages it may link to (v1-e09-t42).

Every page, name, institution and address is invented. Each shape is one a stored card's page has: a bio at
the end, a role under the byline, a paper's labelled affiliations, a site's JSON-LD.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Final

import pytest
from tests.fixtures.citation.time_limit import within

from debate_core.retrieval.author_notes import (
    MAX_NOTE_CHARS,
    SourcePage,
    author_link,
    author_notes,
    bylined_names,
    full_text_link,
    names_in_full,
    read_page,
    under_the_title,
    unstated_words,
)

URL: Final = "https://news.harbor.example/2026/silt"
MARA: Final = "Mara Quell"
TOBIN: Final = "Tobin Asher"


def said(blocks: Sequence[str], name: str = MARA, others: Sequence[str] = (), **more: object) -> list[str]:
    return [note.text for note in author_notes(SourcePage(tuple(blocks)), name, others, **more)]  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("blocks", "expected"),
    [
        pytest.param(
            ["Mara Quell is a fellow at Harbor Institute. She previously ran its Tide Lab. Silt rose."],
            "Mara Quell is a fellow at Harbor Institute. She previously ran its Tide Lab.",
            id="a bio, up to where it stops being about them",
        ),
        pytest.param(
            ["Mara Quell, Ph.D., (she/her) teaches hydrology.", "Quell also edits Silt Review."],
            "Mara Quell, Ph.D., (she/her) teaches hydrology. Quell also edits Silt Review.",
            id="a bio over two paragraphs",
        ),
        pytest.param(
            ["By Mara Quell / Staff reporter"], "Mara Quell, Staff reporter", id="a role after a byline"
        ),
        pytest.param(["Mara Quell", "Senior Editor, Harbor News"], "Mara Quell, Senior Editor, Harbor News",
                     id="a role on the line under the name"),
        pytest.param(["By Ambassador Mara Quell"], "Ambassador Mara Quell", id="a title before the name"),
        pytest.param(["CHAIR", "Prof. Mara Quell, Harbor University"],
                     "CHAIR Prof. Mara Quell, Harbor University", id="a role heading over the name"),
        pytest.param(["By Mara Quell, Harbor News"], "Mara Quell, Harbor News", id="an outlet alone"),
    ],
)  # fmt: skip
def test_a_passage_about_the_author_is_a_note(blocks: list[str], expected: str) -> None:
    assert said(blocks) == [expected]


@pytest.mark.parametrize(
    "block",
    [
        pytest.param("“Silt is rising,” Mara Quell told Ines Reed, chief economist at Harbor Bank.",
                     id="someone the author spoke to"),
        pytest.param("Ines Reed, chief economist at Harbor Bank, disagrees with Mara Quell.",
                     id="someone named before the author"),
        pytest.param("Doran Quell is chief economist at Harbor Bank.", id="a namesake"),
        pytest.param("Quellmann is chief economist at Harbor Bank.", id="a surname that only begins alike"),
        pytest.param("President Reed signs the harbor bill", id="a headline that opens with an office"),
    ],
)  # fmt: skip
def test_a_passage_about_someone_else_is_none(block: str) -> None:
    assert said([block]) == []
    assert said(["By Mara Quell", block]) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("Mara Quell reports that Dana Pike, chief economist at Tide Bank, agreed.", [],
                     id="what the author reports"),
        pytest.param("Mara Quell reports that the chief economist at Tide Bank agreed.", [],
                     id="what the author reports of someone unnamed"),
        pytest.param("Mara Quell wrote to Dana Pike. She is chief economist at Tide Bank.", [],
                     id="she, after someone the author wrote to"),
        pytest.param("Mara Quell has known Dana Pike since 2010. She is chief economist at Tide Bank.",
                     ["Mara Quell has known Dana Pike since 2010."], id="she, after someone else is named"),
        pytest.param("Mara Quell works with Dana Pike, chief economist at Tide Bank.", [],
                     id="a role beside another name"),
        pytest.param("Mara Quell reported from Ohio, where economist Dana Pike of Tide Bank agreed.", [],
                     id="a role before another name"),
        pytest.param("Mara Quell, who spoke to Dana Pike, chief economist at Tide Bank, agreed.", [],
                     id="a role beside another name, in what is set beside the author's"),
        pytest.param("Mara Quell and Tobin Asher are friends. She is chief economist at Tide Bank.",
                     ["Mara Quell and Tobin Asher are friends."], id="she, after two authors"),
        pytest.param("Mara Quell edits Silt Review. She interviewed Dana Pike, chief economist at Tide Bank.",
                     ["Mara Quell edits Silt Review. She"], id="the author's own work, up to someone else"),
    ],
)  # fmt: skip
def test_another_persons_role_is_not_the_authors(text: str, expected: list[str]) -> None:
    assert said([text], MARA, [TOBIN]) == expected
    paragraphs = [f"{sentence}." for sentence in text.removesuffix(".").split(". ")]
    assert "economist" not in " ".join(said(paragraphs, MARA, [TOBIN]))


@pytest.mark.parametrize(
    "bio",
    [
        "Mara Quell is a contributor to Harbor News. She is a fellow at Tide Institute.",
        "Mara Quell covers Capitol Hill. She is an editor.",
        "Mara Quell is a fellow at Harbor Watch, director of its Tide Lab. She edits Silt Review.",
        "Mara Quell has written for Silt Weekly and Tide Times. She is a reporter.",
        "Mara Quell and Tobin Asher are fellows at Tide Institute. They study silt.",
        "Mara Quell is an editor at Harbor News. She drafted Tide Directive Nine. She has a PhD in silt.",
    ],
)
def test_an_institutions_name_does_not_end_a_bio(bio: str) -> None:
    assert said([bio], MARA, [TOBIN]) == [bio]


def test_author_at_a_site_is_no_note_and_leaves_what_else_is_said() -> None:
    assert said(["Mara Quell, Author at Harbor News"]) == []
    assert said(["Mara Quell is an author at Harbor News. She is a fellow at Port Museum."]) == [
        "She is a fellow at Port Museum."
    ]
    both = "Mara Quell is an author at Harbor News and a fellow at Port Museum."
    assert said([both]) == [both], "a sentence that states a role too is kept"


CROWD: Final = tuple(
    f"Ana{a}{b}{c} Zed{a}{b}{c}"
    for a in "abcdefghijklmno"
    for b in "abcdefghijklmn"
    for c in "abcdefghijklmn"
)


@pytest.mark.parametrize(
    ("blocks", "others"),
    [
        pytest.param(["MARA QUELL, PROFESSOR OF LAW AT THE UNIVERSITY OF OHIO, AND TOBIN ASHER"], (),
                     id="a byline in capitals"),
        pytest.param(["MARA QUELL STAFF WRITER FOR THE HARBOR NEWS TODAY AND ALL WEEK LONG"], (),
                     id="a line in capitals"),
        pytest.param(["By Mara Quell NEWS EDITOR AND CHIEF WRITER AT THE HARBOR POST"], (),
                     id="a role in capitals"),
        pytest.param(["Dr " * 20_000 + "x"], (), id="a title over and over"),
        pytest.param(["Mara Quell is an editor. " + "A. B. C. " * 8000], (), id="a list of initials"),
        pytest.param(["Mara Quell is an editor. " * 6000], (), id="6,000 mentions"),
        pytest.param(["Mara Quell is an editor. " * 40 + "Silt rose. " * 400_000], (),
                     id="a very long paragraph that opens with a bio"),
        pytest.param(["Mara Quell is an editor. " * 50, "Silt and Quell x " * 8000], (),
                     id="a long paragraph after a bio"),
        pytest.param(["Mara Quell, " + ", ".join(CROWD)], CROWD, id="3,000 authors"),
        pytest.param([f"Mara Quell is editor {number}." for number in range(10_000)], (), id="10,000 bios"),
    ],
)  # fmt: skip
def test_no_page_stalls_the_reading(blocks: list[str], others: Sequence[str]) -> None:
    with within(5):
        said(blocks, MARA, others)
        bylined_names(SourcePage(("Silt Rises", *blocks)), "Silt Rises", unnamed=True, closing=blocks[-1:])
        bylined_names(SourcePage(("About the author", *blocks)), None, unnamed=False)


def test_two_people_in_one_sentence_each_get_it_and_a_shared_byline_is_split() -> None:
    joint = "Mara Quell and Tobin Asher are researchers in the Tide Division."
    assert said([joint], MARA, [TOBIN]) == [joint]
    assert said([joint], TOBIN, [MARA]) == [joint]

    signed = "Mara Quell, professor of hydrology at Harbor University and Tobin Asher, PhD candidate"
    assert said([signed], MARA, [TOBIN]) == ["Mara Quell, professor of hydrology at Harbor University"]
    assert said([signed], TOBIN, [MARA]) == ["Tobin Asher, PhD candidate"]


def test_a_papers_affiliations_stop_at_the_next_author() -> None:
    blocks = [
        "Mara Quell",
        "Affiliation:",
        "Harbor Institute",
        "Tobin Asher",
        "Affiliation: Saltmarsh College",
    ]
    run_together = ["Mara Quell* Affiliation: Harbor Institute Email: m@harbor.example Tobin Asher2 "
                    "Affiliation: Saltmarsh College"]  # fmt: skip

    assert said(["Mara Quell Affiliation: Harbor Institute", *blocks[3:]], MARA, [TOBIN]) == [
        "Mara Quell. Affiliation: Harbor Institute"
    ]
    assert said(run_together, MARA, [TOBIN]) == ["Mara Quell. Affiliation: Harbor Institute"]
    assert said(run_together, TOBIN, [MARA]) == ["Tobin Asher. Affiliation: Saltmarsh College"]


def test_only_a_sole_author_speaks_at_the_end_of_the_text() -> None:
    closing = ["I am a student at Harbor University."]
    assert said(["Silt rose."], closing=closing) == closing
    assert said(["Silt rose."], MARA, [TOBIN], closing=closing) == []


def test_a_first_name_alone_is_the_author_only_on_their_own_page() -> None:
    blocks = ["Mara is a reporter at Harbor News."]
    assert said(blocks) == []
    assert said(blocks, their_own_page=True) == blocks


def test_notes_with_a_role_come_first_each_once_and_none_is_longer_than_the_limit() -> None:
    long = "Mara Quell is a reporter. " + "She writes about silt. " * 60
    notes = author_notes(
        SourcePage(("Mara Quell is from Saltmarsh.", long, "Mara Quell is a reporter.")), MARA
    )

    assert [note.states_role for note in notes] == [True, False]
    assert len(notes[0].text) <= MAX_NOTE_CHARS


def html(body: str, *people: Mapping[str, object], head: str = "") -> bytes:
    ld = "".join(f'<script type="application/ld+json">{json.dumps(person)}</script>' for person in people)
    return f"<!DOCTYPE html><html><head>{head}{ld}</head><body>{body}</body></html>".encode()


def page(body: str, *people: Mapping[str, object], url: str = URL, head: str = "") -> SourcePage:
    read = read_page(html(body, *people, head=head), content_type="text/html", url=url)
    assert read is not None
    return read


def test_a_json_ld_person_gives_job_employer_and_description_to_their_own_name_only() -> None:
    article = {
        "@type": "NewsArticle",
        "author": {
            "@type": "Person",
            "name": "Mara Quell",
            "jobTitle": "Harbor editor",
            "worksFor": {"@type": "Organization", "name": "Harbor News"},
            "description": "<p>Covers tides &amp; silt.</p>",
        },
        "editor": {"@type": "Person", "name": "Ines Reed", "jobTitle": "Managing editor"},
    }
    read = page("<p>Silt rose.</p>", article)

    (note,) = author_notes(read, MARA)
    assert note.text == "Mara Quell: Harbor editor; Harbor News; Covers tides & silt."


def test_a_page_is_read_line_by_line_and_a_pdf_is_not_read() -> None:
    read = page("<div>By <b>Mara\nQuell</b><br>Staff reporter</div><script>Mara Quell is a spy.</script>")
    assert read.blocks == ("By Mara Quell", "Staff reporter")
    assert read_page(b"%PDF-1.7", content_type="application/pdf", url=URL) is None


def test_the_byline_is_the_one_under_the_title() -> None:
    lines = ("Silt Rises", "By Mara Quell and Tobin Asher March 3, 2026", "By Ines Reed wrote elsewhere")
    read = SourcePage(("By Doran Pike", *lines[:2], "Silt rose."))

    assert bylined_names(read, "Silt Rises | Harbor News", unnamed=False) == (MARA, TOBIN)
    assert under_the_title(read, "Silt Rises") == "By Mara Quell and Tobin Asher March 3, 2026 / Silt rose."
    assert (bylined_names(read, None, unnamed=False), under_the_title(read, "Another title")) == ((), None)


def test_a_signature_or_an_author_box_names_the_author() -> None:
    signed = "Mara Quell, Professor of Hydrology at Harbor University and Tobin Asher, PhD candidate"
    quoted = "Ines Reed, chief economist at Harbor Bank, said the silt would rise."
    empty = SourcePage(("Silt rose.",))
    assert bylined_names(empty, None, unnamed=False, closing=[signed]) == (MARA, TOBIN)
    assert bylined_names(empty, None, unnamed=False, closing=[quoted]) == ()

    box = SourcePage(("About the author", "Mara Quell is a hydrologist at Harbor Institute."))
    assert bylined_names(box, None, unnamed=False) == (MARA,)


def test_a_sentence_under_the_title_names_the_author_only_of_a_source_that_names_nobody() -> None:
    read = SourcePage(("Silt Rises", "Mara Quell is legal director of Harbor Watch."))
    assert bylined_names(read, "Silt Rises", unnamed=True) == (MARA,)
    assert bylined_names(read, "Silt Rises", unnamed=False) == ()


@pytest.mark.parametrize(
    ("link", "read"),
    [
        pytest.param('<a href="/by/mara-quell">Mara Quell</a>', "https://news.harbor.example/by/mara-quell",
                     id="their name, on the site"),
        pytest.param('<a href="https://www.harbor.example/by/9">By Mara Quell</a>',
                     "https://www.harbor.example/by/9", id="another host of the same site"),
        pytest.param('<a href="https://social.example/mara">Mara Quell</a>', None, id="another site"),
        pytest.param('<a href="/by/doran-quell">Doran Quell</a>', None, id="another person of the surname"),
        pytest.param('<a href="/2025/quell">Mara Quell on tides</a>', None, id="a headline that names them"),
        pytest.param('<a href="/search?q=quell">Mara Quell</a>', None, id="a search"),
        pytest.param('<a href="/2026/silt#top">Mara Quell</a>', None, id="the page itself"),
        pytest.param('<a href="/">Mara Quell</a>', None, id="the front page"),
        pytest.param('<a href="mailto:mara@harbor.example">Mara Quell</a>', None, id="an e-mail"),
    ],
)  # fmt: skip
def test_only_a_link_with_the_authors_own_name_on_the_same_site_is_theirs(
    link: str, read: str | None
) -> None:
    assert author_link(page(f"<p>{link}</p>"), MARA, URL) == read


def test_a_json_ld_persons_own_address_is_their_page() -> None:
    person = {"@type": "Person", "name": MARA, "url": "https://news.harbor.example/by/9"}
    assert author_link(page("", person), MARA, URL) == "https://news.harbor.example/by/9"
    assert author_link(page("", person), TOBIN, URL) is None


def test_the_full_text_is_the_abstract_pages_own_link() -> None:
    abstract = "https://arxiv.org/abs/2403.98765"
    links = (
        '<a href="/html/2403.11111v1">HTML</a><a href="/pdf/2403.98765v2">PDF</a>'
        '<a href="/html/2403.98765v2">HTML</a>'
    )
    assert full_text_link(page(links, url=abstract), abstract) == "https://arxiv.org/html/2403.98765v2"
    copy = "https://arxiv.org/html/2403.98765v2"
    assert full_text_link(page(links, url=copy), copy) is None, "the copy itself is the full text"

    tag = '<meta name="citation_fulltext_html_url" content="/article/9/full">'
    assert full_text_link(page("", head=tag), URL) == "https://news.harbor.example/article/9/full"
    pdf = '<meta name="citation_pdf_url" content="/article/9.pdf">'
    assert full_text_link(page("", head=pdf), URL) is None


@pytest.mark.parametrize(
    ("name", "text", "named"),
    [
        (MARA, "Posts by MARA QUELL", True),
        ("Quell, Mara", "Mara T. Quell writes here", True),
        ("José Peña", "Jose Pena", True),
        (MARA, "Posts by M. Quell", False),
        (MARA, "Mara Quellmann", False),
        ("Quell", "Quell", False),
    ],
)
def test_a_name_in_full_is_the_first_name_and_the_surname(name: str, text: str, named: bool) -> None:
    assert names_in_full(name, text) is named


@pytest.mark.parametrize(
    ("credential", "text", "unstated"),
    [
        pytest.param("fellow at the Harbor Institute", "a fellow, Harbor Institute", (), id="stated"),
        pytest.param("reporter covering tides", "She reported this and covers the tide.", (), id="endings"),
        pytest.param("former Ph.D. candidate", "previously a PhD candidate", (), id="a past role"),
        pytest.param("researcher at Harbor Institute", "Affiliation: Harbor Institute", ("researcher",),
                     id="a role added to an institution"),
        pytest.param("researcher", "Division of Tidal Research", ("researcher",), id="a role made of a noun"),
        pytest.param("editor since 2019", "editor since 2018", ("2019",), id="a number"),
    ],
)  # fmt: skip
def test_a_credential_may_use_only_what_the_text_states(
    credential: str, text: str, unstated: tuple[str, ...]
) -> None:
    assert unstated_words(credential, text) == unstated
