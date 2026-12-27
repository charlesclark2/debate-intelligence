"""A formula or a raised number on a made-up page is kept in its place, or the check names it (v1-e09-t75).

The markups are the ones a page may write a formula in, and the ones the stored pages hold: each stands in
one sentence, and the sentence is written out by hand as a person reads it. The check's tests write the
snapshot's text by hand too, as the older extractor left it, so they do not run the extractor.
"""

from __future__ import annotations

from typing import Final

import pytest

from debate_core.integrations.formula_text import CannotSay, tex_in_plain_text
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.retrieval.passage_check import TextKind

from .test_html_extractor_set_off_text import CLOSING, OPENING, article_with, extracted

POWER: Final = "<msup><mn>10</mn><mn>4</mn></msup>"
ANNOTATION: Final = '<annotation encoding="application/x-tex">10^{4}</annotation>'
NOTED: Final = f"<math><semantics>{POWER}{ANNOTATION}</semantics></math>"
DRAWN: Final = "<mjx-math><mjx-msup><mjx-mn><mjx-c class='mjx-c31'></mjx-c></mjx-mn></mjx-msup></mjx-math>"

MARKUPS: Final = {
    "MathML": f"<math>{POWER}</math>",
    "MathML with a TeX note": NOTED,
    "KaTeX": (
        f'<span class="katex"><span class="katex-mathml">{NOTED}</span>'
        '<span class="katex-html" aria-hidden="true"><span>1</span><span>0<span>4</span></span></span></span>'
    ),
    "MathJax 2": (
        '<span class="MathJax_Preview"></span><span class="MathJax" id="MathJax-Element-1-Frame"><nobr>'
        '<span class="math"><span class="mn">10</span><span class="mn">4</span></span></nobr></span>'
        '<script type="math/tex" id="MathJax-Element-1">10^4</script>'
    ),
    "MathJax 3 with its copy for screen readers": (
        f'<mjx-container class="MathJax" jax="CHTML">{DRAWN}<mjx-assistive-mml><math>{POWER}</math>'
        "</mjx-assistive-mml></mjx-container>"
    ),
    "MathJax drawn by the site, its TeX a label": (
        '<span class="mjpage"><span class="mjx-chtml"><span class="mjx-math" aria-label="10^{4}">'
        '<span class="mjx-mrow" aria-hidden="true"><span>10</span><span>4</span></span></span></span></span>'
    ),
    "a picture with its words": '<img src="/f.png" alt="10^4">',
    "a script": '<script type="math/tex">10^4</script>',
    "typed TeX": r"\(10^4\)",
    "a raised number": "10<sup>4</sup>",
}


@pytest.mark.parametrize("markup", MARKUPS)
def test_extract_writes_a_formula_once_and_in_its_place(markup: str) -> None:
    sentence = f"<p>The study counted {MARKUPS[markup]} people who live below the wall today.</p>"
    assert extracted(article_with(sentence)) == (
        *OPENING,
        "The study counted 10^4 people who live below the wall today.",
        *CLOSING,
    )


def test_extract_keeps_a_formula_on_a_line_of_its_own() -> None:
    block = (
        "<p>The cost over nine years is found this way.</p>"
        "<div><math display='block'><mi>c</mi><mo>=</mo><mn>9</mn><mi>x</mi></math></div>"
    )
    assert extracted(article_with(block)) == (
        *OPENING,
        "The cost over nine years is found this way.",
        "c = 9x",
        *CLOSING,
    )


RAISED: Final = {
    "after a number": ("grew by 1.05<sup>8</sup> over that time", "grew by 1.05^8 over that time"),
    "after a symbol": ("a spread of \u03c3<sup>2</sup> a year", "a spread of \u03c3^2 a year"),
    "of ten, a price": ("a loss of $10<sup>9</sup> a year", "a loss of $10^9 a year"),
    "with a note after it": (
        'grew by 1.05<sup>8</sup><sup><a href="#fn5">5</a></sup> over that time',
        "grew by 1.05^8 5 over that time",
    ),
    "below zero": ("a chance of 10<sup>-4</sup> a year", "a chance of 10^-4 a year"),
    "after a sum in brackets": ("a chance of (0.99)<sup>1000</sup> now", "a chance of (0.99)^1000 now"),
    "a sum with a letter in brackets": ("a cost of (1 + r)<sup>8</sup> now", "a cost of (1 + r)^8 now"),
    "a difference in brackets": ("a cost of (1 - 0.1)<sup>8</sup> now", "a cost of (1 - 0.1)^8 now"),
    # A whole number and a fraction, which is no power.
    "a mixed fraction": ("rose 5<sup>3</sup>/<sub>4</sub> feet", "rose 5 3/4 feet"),
    "a mixed fraction with a fraction's slash": (
        "rose 5<sup>3</sup>&frasl;<sub>4</sub> feet",
        "rose 5 3/4 feet",
    ),
    "a mixed fraction with a division slash": (
        "rose 5<sup>1</sup>\u2215<sub>2</sub> feet",
        "rose 5 1/2 feet",
    ),
    "a mixed fraction in parts": (
        "rose 5<span><sup>3</sup></span><span>/</span><span><sub>4</sub></span> feet",
        "rose 5 3/4 feet",
    ),
    "a mixed fraction with a note after it": (
        'rose 5<sup>1</sup>/<sub>2</sub><sup><a href="#n7">7</a></sup> feet',
        "rose 5 1/2 7 feet",
    ),
    "a fraction alone": ("rose <sup>3</sup>/<sub>4</sub> of a foot", "rose 3/4 of a foot"),
    # What is not a power, or may not be one, stays as it was.
    "a note after a year": (
        "found by the state (2020).<sup>3</sup> It held",
        "found by the state (2020).3 It held",
    ),
    "a note after a word": ("the work ended.<sup>12</sup> It held", "the work ended.12 It held"),
    "an ordinal": ("on the 4<sup>th</sup> of May", "on the 4th of May"),
    "a lowered number": ("the CO<sub>2</sub> it holds", "the CO2 it holds"),
    "a letter's": ("an R<sup>2</sup> of 0.9 there", "an R2 of 0.9 there"),
    "one after words in brackets": ("the town (Ellis)<sup>3</sup> paid", "the town (Ellis)3 paid"),
    "one after a price": ("cost $1,000<sup>2</sup> each", "cost $1,0002 each"),
    "the next note, after a number": (
        "ended.<sup>2</sup> It held 90<sup>3</sup> or more",
        "ended.2 It held 903 or more",
    ),
}


@pytest.mark.parametrize("raised", RAISED)
def test_extract_writes_a_raised_number_as_a_power_only_when_it_is_one_in_a_formula(raised: str) -> None:
    on_page, read = RAISED[raised]
    sentence = "The engineers wrote that it {} for the older of the two levees."
    assert extracted(article_with(f"<p>{sentence.format(on_page)}</p>")) == (
        *OPENING,
        sentence.format(read),
        *CLOSING,
    )


EMPTY: Final = {
    **{tag: f"<{tag}></{tag}>" for tag in ("b", "em", "i", "strong", "span")},
    "two together": "<b></b><i></i>",
    "a drawing in a span": "<span><svg viewBox='0 0 1 1'><path d='M0 0'></path></svg></span>",
}


@pytest.mark.parametrize("empty", EMPTY)
def test_extract_loses_and_splits_nothing_at_an_empty_tag_beside_a_formula_or_not(empty: str) -> None:
    sentence = f"<p>The older wall {EMPTY[empty]} held for nine years after that flood.</p>"
    kept = "The older wall held for nine years after that flood."
    assert extracted(article_with(sentence)) == (*OPENING, kept, *CLOSING)


SUM: Final = (
    "<math><mfrac><munderover><mo>&sum;</mo><mi>i</mi><mi>n</mi></munderover>"
    "<mrow><mi>a</mi><mo>+</mo><mi>b</mi></mrow></mfrac></math>"
)
BEFORE: Final = "The whole cost, by the state's own count, is"


def named(on_page: str, kept: str) -> list[tuple[TextKind, str]]:
    """What the check names of a sentence with `on_page` in it, kept as `kept`, and the words it gives."""
    text = "\n\n".join((*OPENING, f"{BEFORE} {kept} for each house.", *CLOSING))
    page = article_with(f"<p>{BEFORE} {on_page} for each house.</p>")
    check = PageTextPassageCheck().check(
        page.encode(), content_type="text/html", text=text, start=0, end=len(text)
    )
    assert check.uncheckable is None
    return [(one.kind, one.opening) for one in check.missing]


def test_a_formula_plain_characters_cannot_say_is_left_out_whole_and_named_with_the_words_before_it() -> None:
    page = article_with(f"<p>{BEFORE} {SUM} for each house.</p>")
    assert extracted(page) == (*OPENING, f"{BEFORE} for each house.", *CLOSING)
    ((kind, before),) = named(SUM, "")
    assert kind is TextKind.FORMULA
    assert before.endswith(BEFORE)


@pytest.mark.parametrize(
    ("on_page", "kept", "kind"),
    [
        (MARKUPS["MathML"], "", TextKind.FORMULA),
        (MARKUPS["MathJax 2"], "104", TextKind.FORMULA),
        (MARKUPS["MathJax drawn by the site, its TeX a label"], "", TextKind.FORMULA),
        ("1.05<sup>8</sup>", "1.058", TextKind.RAISED_NUMBER),
        ("1.05<sup>8</sup>", "1.05", TextKind.RAISED_NUMBER),
        ("5<sup>3</sup>/<sub>4</sub>", "53/4", TextKind.RAISED_NUMBER),
        ("5<sup>1</sup>&frasl;<sub>2</sub>", "51\u20442", TextKind.RAISED_NUMBER),
        # Each may be a power or a note, so it is kept as it was and named.
        ("7 R<sup>2</sup>", "7 R2", TextKind.RAISED_NUMBER),
        ("half (Ellis)<sup>3</sup>", "half (Ellis)3", TextKind.RAISED_NUMBER),
        ("about $1,000<sup>2</sup>", "about $1,0002", TextKind.RAISED_NUMBER),
    ],
)
def test_a_formula_or_raised_number_an_older_snapshot_lost_or_changed_is_named(
    on_page: str, kept: str, kind: TextKind
) -> None:
    ((found, before),) = named(on_page, kept)
    assert found is kind
    assert BEFORE in before


@pytest.mark.parametrize(
    ("on_page", "kept"),
    [
        (NOTED, r"\(10^{4}\)"),
        (NOTED, "10^4"),
        ("10<sup>4</sup>", "10\u2074"),
        ("10<sup>4</sup>", "10^4"),
        ("5<sup>3</sup>/<sub>4</sub>", "5 3/4"),
        ("5<sup>3</sup>/<sub>4</sub>", "5\u00be"),
        ("5<sup>3</sup>/<sub>4</sub>", "5-3/4"),
        ("90<sup><a href='#fn4'>4</a></sup>", "904"),
        ("the 4<sup>th</sup> of it", "the 4th of it"),
        ("9 km<sup>2</sup>", "9 km2"),
    ],
)
def test_a_formula_or_raised_number_that_is_there_in_some_form_is_not_named(on_page: str, kept: str) -> None:
    assert named(on_page, kept) == []


UNCLEAR: Final = {
    **{
        f"after {before}": (f"{before}<sup>7</sup>", f"{before}7", 1)
        for before in (
            "half (45%)",
            "half (n = 45)",
            "half (p &lt; 0.05)",
            "half (3)",
            "half (1-2)",
            "half (+2.1)",
            "half (-4.5%)",
            "the vote (5-2)",
            "half (1.1, 1.4)",
            "the seven (G7)",
            "the jets (F-16)",
            "on September 11",
            "on Sept. 10",
            "in Figure 3",
            "in Fig. 3.2",
            "in Table 10",
            "on page 12",
            "under Article 5",
            "since 9/11",
            "since COVID-19",
        )
    },
    "a fraction raised whole": ("of 5<sup>3/4</sup>", "of 53/4", 1),
    "a fraction whose lower number is not lowered": ("of 5<sup>3</sup>/4", "of 53/4", 1),
    "a nought for a degree sign": ("of 90<sup>0</sup>F", "of 900F", 1),
    "in the middle of a count": (
        "low.<sup>10</sup> It had 40<sup>11</sup>, 60<sup>12</sup>, 80<sup>13</sup> more.<sup>14</sup> So it",
        "low.10 It had 4011, 6012, 8013 more.14 So it",
        3,
    ),
    "between two notes that are not next to it": (
        "low.<sup>10</sup> It had 60<sup>12</sup> more.<sup>14</sup> So it",
        "low.10 It had 6012 more.14 So it",
        1,
    ),
    "at the end of a count": (
        "low.<sup>10</sup> It had 40<sup>11</sup> and 60<sup>12</sup>",
        "low.10 It had 4011 and 6012",
        2,
    ),
}


@pytest.mark.parametrize("unclear", UNCLEAR)
def test_a_raised_number_no_formula_there_would_hold_is_unchanged_and_named(unclear: str) -> None:
    on_page, kept, times = UNCLEAR[unclear]
    kept = kept.replace("&lt;", "<")
    page = article_with(f"<p>{BEFORE} {on_page} for each house.</p>")
    assert extracted(page) == (*OPENING, f"{BEFORE} {kept} for each house.", *CLOSING)
    assert [kind for kind, _ in named(on_page, kept)] == [TextKind.RAISED_NUMBER] * times


SILENT: Final = {
    "a note that runs a script": ('90<sup onclick="show(4)">4</sup>', "904"),
    "a note with a title": ('90<sup title="See the report.">4</sup>', "904"),
    "a note whose abbreviation has a title": ('90<sup><abbr title="See the report.">4</abbr></sup>', "904"),
    **{
        f"a note with {name}": (f'90<sup {name}="4">4</sup>', "904")
        for name in ("data-ref", "data-cite", "data-fn")
    },
    "a linked note after brackets": ('half (45%)<sup><a href="#n7">7</a></sup>', "half (45%)7"),
    "a linked note after a day": ('on September 11<sup><a href="#n4">4</a></sup>', "on September 114"),
    "a fraction with a space before it": ("5&nbsp;<sup>3</sup>/<sub>4</sub>", "5 3/4"),
    "square metres": ("1,200 m<sup>2</sup>", "1,200 m2"),
    "a weight for each square metre": ("9 kg/m<sup>2</sup>", "9 kg/m2"),
    "a degree sign": ("90<sup>o</sup>F", "90oF"),
}


@pytest.mark.parametrize("silent", SILENT)
def test_a_note_the_page_marks_a_unit_and_a_degree_are_unchanged_and_not_named_beside_a_formula(
    silent: str,
) -> None:
    on_page, kept = SILENT[silent]
    page = article_with(f"<p>{BEFORE} {on_page} for each house.</p>")
    assert extracted(page) == (*OPENING, f"{BEFORE} {kept} for each house.", *CLOSING)
    assert named(on_page, kept) == []


@pytest.mark.parametrize(
    ("label", "shown", "read", "joined"),
    [
        ("ten to the fourth", "10<sup>4</sup>", "10^4", "104"),
        ("m c squared", "mc<sup>2</sup>", "mc^2", "mc2"),
    ],
)
def test_text_with_only_a_formulas_role_is_read_when_its_label_cannot_be(
    label: str, shown: str, read: str, joined: str
) -> None:
    on_page = f'<span role="math" aria-label="{label}">{shown}</span>'
    page = article_with(f"<p>{BEFORE} {on_page} for each house.</p>")
    assert extracted(page) == (*OPENING, f"{BEFORE} {read} for each house.", *CLOSING)
    assert named(on_page, read) == []
    assert [kind for kind, _ in named(on_page, joined)] == [TextKind.RAISED_NUMBER]


@pytest.mark.parametrize(
    ("tex", "said"),
    [
        (r"\frac{\$5,000}{1.07^{10}}", "$5,000/1.07^10"),
        (r"\left(1+r\right)^t", "(1 + r)^t"),
        ("10^{n+1}", "10^(n+1)"),
        (r"3\times 10^{-4}", "3 \u00d7 10^-4"),
        # Each of these could be read as another formula in plain characters, or needs more than a line.
        ("10^45", None),
        (r"2\frac12", None),
        (r"\frac{a+b}{c}", None),
        (r"\sum_{i=1}^n x_i", None),
        (r"\unheardof{4}", None),
        ("{" * 5000 + "4" + "}" * 5000, None),
    ],
)
def test_a_formula_is_said_in_plain_characters_or_not_at_all(tex: str, said: str | None) -> None:
    if said is not None:
        assert tex_in_plain_text(tex) == said
        return
    with pytest.raises(CannotSay):
        tex_in_plain_text(tex)
