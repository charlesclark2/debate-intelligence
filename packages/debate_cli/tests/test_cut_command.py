"""`debate-research cut`, offline, through Typer's runner, the real app and the real composition root.

Everything is the production wiring (`v1-e06-t06`): the polite HTTP fetcher, the extractors and the
access classifier, ArticleService, CardService with the production selector and structured-output
guard, CitationService, the evidence verifier, ExportService with the DOCX renderer, the SQLite file
and the blob store, in a data directory of each test's own. Three seams are replaced, each by its
container name:

* `article_fetch_transport`: v1-e04-t06's :class:`~tests.fixtures.http.cassettes.ReplayTransport`
  over the committed cassettes, which answers from them and sends nothing;
* `crossref_transport`: v1-e06-t01's respx-backed `CrossrefAnswers`, which answers only the DOIs a
  test serves and keeps every request, so no lookup leaves;
* `card_model_router`, only where a test says so: a counting wrapper, or scripted answers for a
  refused markup or a refused call. Otherwise the container builds the `test` profile's router, the
  fixture fake over the committed `tests/fixtures/model_outputs/`.

Expected values are written by hand: the tag is the committed `card.select` answer's, the cite is
`tests/fixtures/citation/news-article.expected.json`'s with this test's clock as the accessed date,
the evidence is P2 and P3 whole, though the committed answer names P2's first sentence and all of P3
(v1-e09-t43: a cut leaves nothing out between its first and last word), and the underlined
passages are the committed `card.markup` answer's offsets read off t04's paragraphs by hand.
"""

from __future__ import annotations

import gc
import hashlib
import io
import json
import re
import sqlite3
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import docx
import httpx
import pytest
import yaml
from tests.fixtures.card.card_world import (
    MODEL_OUTPUTS,
    NEWS_ARGUMENT,
    NEWS_NEED,
    CountingRouter,
    paragraphs_of,
)
from tests.fixtures.citation.citation_world import CrossrefAnswers
from tests.fixtures.http.cassettes import (
    Cassette,
    Interaction,
    ReplayTransport,
    cassette_names,
    load_cassette,
    transport_with_page,
)
from tests.fixtures.pdf_pages.journal_pages import DECLARES_A_PDF, HELP, PDF_ADDRESS, VIEWER, article_page
from typer.testing import CliRunner, Result

from debate_cli.app import create_app
from debate_cli.container import ServiceContainer
from debate_cli.exit_codes import ExitCode
from debate_cli.presenters import card_notes
from debate_core.application import card_selection
from debate_core.application.errors import (
    ModelAccessDenied,
    ModelRequestRejected,
    ModelTimedOut,
    ProviderRateLimited,
    ProviderUnavailable,
)
from debate_core.application.ports.model_router import ModelRouter
from debate_core.evidence.docx_manifest_part import read_embedded_manifest_bytes

# Imported here, before pytest-socket is armed: urllib3 (through trafilatura) probes for IPv6 with a
# socket when it is first imported, which the container would otherwise do inside a test.
from debate_core.integrations import html_extractor as html_extractor
from debate_core.integrations.models.fake_router import FakeModelRouter
from debate_core.integrations.models.promotion_manifest import PromotionManifest
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.retrieval.passage_check import MissingText, PassageCheck, TextKind, Uncheckable
from debate_core.testing.fakes.model_router import ScriptedModelRouter

from .model_mode_hints import FAKE_HINT, LIVE_MODE_HINT, RECORD_HINT
from .robots_answers import (
    REFUSED_PAGE,
    ROBOTS_ANSWERS,
    RobotsAnswer,
    says_only_what_is_known,
    transport_answering,
)

runner = CliRunner()

REPO_ROOT: Final = Path(__file__).resolve().parents[3]

NOW: Final = datetime(2026, 10, 26, 15, 0, tzinfo=UTC)
"""The container's clock in every test: the retrieval time, so the cite's accessed date."""

NEWS_URL: Final = (
    "https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away?utm_source=newsletter"
)
NEWS_CANONICAL: Final = "https://www.dailymeridian.example/science/2026/09/14/mammoth-revival-years-away"
PAYWALLED_URL: Final = "https://www.harborreview.example/politics/2026/10/inside-the-tariff-talks"

TAG: Final = "Each delay in reviving the mammoth costs living elephants funding"
"""The committed `card.select` answer's tag for the news article."""
SHORT_CITE: Final = "Whitfield 26"
FULL_CITE: Final = (
    'Whitfield 26 [Dana Whitfield; "Scientists Say Mammoth Revival Is Years Away"; The Daily Meridian; '
    f"September 14, 2026; {NEWS_CANONICAL}; accessed October 26, 2026]"
)
EVIDENCE: Final = (
    "The delay follows two years of failed attempts to grow edited elephant embryos to term in surrogate "
    "animals. The company said the setbacks were biological, not financial, and that its funding remained "
    "secure.\n\nConservation biologists who have criticized the project said the timeline was never "
    "realistic. “Every year this slips, the money raised for it is money that did not go to elephants "
    "that are alive now,” said Priya Ramaswamy, who studies elephant populations and was not involved "
    "in the work."
)
UNDERLINED: Final = [
    "failed attempts to grow edited elephant embryos to term",
    "the timeline was never realistic.",
    "the money raised for it is money that did not go to elephants that are alive now,”",
]
"""P2 31-86, P3 61-94 and P3 119-201: the words the committed `card.markup` answer numbers, with their
punctuation, read off t04's paragraphs."""
EVIDENCE_WORD: Final = "surrogate"
"""A word of the evidence that is in neither the tag nor the cite: no stdout may contain it."""

STAGES: Final = ["fetch", "extract", "select", "verify", "export"]

REFUSED_MARKUP: Final[dict[str, Any]] = {
    "spans": [
        {
            "paragraph": 3,
            "first_sentence": 2,
            "last_sentence": 2,
            "first_word": 5,
            "last_word": 21,
            "style": "highlight",
            "purpose": "impact",
        }
    ],
    "rationale": "The highlight carries the lost funding.",
}
"""A highlight with no underline beneath it, which the markup guard refuses (v1-e06-t02's e2e test)."""
UNVERIFIED_BANNER: Final = (
    "UNVERIFIED — not a finished card: MODEL_OUTPUT_INVALID, EVIDENCE_UNVERIFIED, CARD_INCOMPLETE"
)
"""Each failure's code, then the verifier's code it carries, once each (ExportService, `v1-e06-t04`)."""


def committed_selection() -> dict[str, Any]:
    """The committed `card.select` answer for the news article."""
    path = next((MODEL_OUTPUTS / "card.select").glob("8b97ab1d*.json"))
    output: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))["output"]
    return output


@dataclass
class Seams:
    """What each container the app builds is given in place of the network and, if set, the model."""

    transport: ReplayTransport
    router: ModelRouter | None = None
    crossref: CrossrefAnswers = field(default_factory=CrossrefAnswers)
    expected_lookups: list[str] = field(default_factory=list[str])
    """The Crossref requests a test expects, in order; none unless it says so."""


@pytest.fixture
def seams(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Seams]:
    for name in [name for name in __import__("os").environ if name.startswith("DEBATE_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("DEBATE_ENV", "test")
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    # robots.txt and the page are two requests to one host; the polite interval would sleep between them.
    monkeypatch.setenv("DEBATE_HTTP__PER_HOST_INTERVAL_SECONDS", "0")
    seams = Seams(ReplayTransport(load_cassette(name) for name in cassette_names()))
    build = ServiceContainer.__init__

    def with_seams(self: ServiceContainer, **arguments: Any) -> None:
        build(self, **arguments)
        self.override("article_fetch_transport", seams.transport)
        self.override("crossref_transport", httpx.MockTransport(seams.crossref.handle))
        self.override("clock", lambda: NOW)
        if seams.router is not None:
            self.override("card_model_router", seams.router)

    monkeypatch.setattr(ServiceContainer, "__init__", with_seams)
    yield seams
    assert seams.transport.unrecorded == [], "a request no cassette recorded"
    assert [str(request.url) for request in seams.crossref.requests] == seams.expected_lookups


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def out(tmp_path: Path) -> Path:
    return tmp_path / "out.docx"


class LeavesTheCiteAsItIs(CountingRouter):
    """The committed answers, and for `cite.choose`, which has none, an answer that changes nothing."""

    cite: Mapping[str, Any] = {}

    async def generate_structured(self, task_class: Any, prompt: Any, schema: Any, params: Any = None) -> Any:
        inner = ScriptedModelRouter([self.cite]) if prompt.prompt_id == "cite.choose" else self.inner
        return await inner.generate_structured(task_class, prompt, schema, params)


def cut(*arguments: str, json_output: bool = False) -> Result:
    return runner.invoke(create_app(), [*(["--json"] if json_output else []), "cut", *arguments])


def cut_news(out: Path, *options: str, json_output: bool = False) -> Result:
    return cut(
        NEWS_URL,
        "--need",
        NEWS_NEED,
        "--argument",
        NEWS_ARGUMENT,
        "--format",
        "team-default",
        "--output",
        str(out),
        *options,
        json_output=json_output,
    )


def envelope(result: Result) -> dict[str, Any]:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, f"--json must print exactly one line on stdout, got: {result.stdout!r}"
    document: dict[str, Any] = json.loads(lines[0])
    return document


def stored_cards(data_dir: Path) -> list[dict[str, Any]]:
    """Every card row in the data directory's SQLite file."""
    gc.collect()
    database = data_dir / "debate.sqlite3"
    if not database.exists():
        return []
    with sqlite3.connect(f"file:{database}?mode=ro", uri=True) as connection:
        return [json.loads(row[0]) for row in connection.execute("SELECT document FROM cards")]


@dataclass(frozen=True)
class ReadParagraph:
    style_id: str
    text: str
    underlined: list[str]
    """Each stretch of consecutive runs in the underline character style, joined."""


def read_paragraphs(path: Path) -> list[ReadParagraph]:
    document = docx.Document(io.BytesIO(path.read_bytes()))
    paragraphs: list[ReadParagraph] = []
    for paragraph in document.paragraphs:
        stretches: list[str] = []
        previous = False
        for run in paragraph.runs:
            properties = run.element.rPr
            style = (
                properties.rStyle.val if properties is not None and properties.rStyle is not None else None
            )
            underlined = style == "StyleUnderline"
            if underlined and previous:
                stretches[-1] += run.text
            elif underlined:
                stretches.append(run.text)
            previous = underlined
        style = paragraph.style
        assert style is not None
        paragraphs.append(ReadParagraph(style.style_id, paragraph.text, stretches))
    return paragraphs


def embedded_manifest(path: Path) -> dict[str, Any]:
    manifest: dict[str, Any] = json.loads(read_embedded_manifest_bytes(path))
    return manifest


# --------------------------------------------------------------------------------------------
# The help
# --------------------------------------------------------------------------------------------


def test_the_help_documents_every_option_and_exit_code() -> None:
    result = runner.invoke(create_app(), ["cut", "--help"])

    assert result.exit_code == ExitCode.OK
    for option in ("--need", "--argument", "--format", "--output", "--json"):
        assert option in result.stdout
    for line in (
        "0  the card is VERIFIED",
        "1  could not run, nothing saved",
        "2  usage error",
        "3  PAYWALLED, BLOCKED, ROBOTS_DISALLOWED, NOT_FOUND",
        "4  the card is UNVERIFIED",
    ):
        assert line in result.stdout


# --------------------------------------------------------------------------------------------
# A verified card: exit 0, and the .docx (ac1)
# --------------------------------------------------------------------------------------------


def test_a_verified_card_exit_code_is_0_and_the_docx_holds_tag_cite_underlined_evidence_and_manifest(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    result = cut_news(out)

    assert result.exit_code == ExitCode.OK, result.output
    paragraphs = read_paragraphs(out)
    assert [(p.style_id, p.text) for p in paragraphs[:2]] == [("Heading4", TAG), ("Normal", FULL_CITE)]
    assert paragraphs[2].underlined == UNDERLINED
    assert len(paragraphs) == 3, "a VERIFIED card has no banner"

    [card] = stored_cards(data_dir)
    manifest = embedded_manifest(out)
    [embedded] = manifest["cards"]
    assert (embedded["card_id"], embedded["verification_status"]) == (card["card_id"], "VERIFIED")
    assert (embedded["tag"], embedded["evidence_text"], embedded["format_profile"]) == (
        TAG,
        EVIDENCE,
        "team-default",
    )
    assert embedded["omitted_ranges"] == [], "the model named two passages; the card leaves nothing out"
    assert [snapshot["snapshot_id"] for snapshot in manifest["snapshots"]] == [embedded["snapshot_id"]]
    assert card["card_id"] in result.stdout


@pytest.mark.parametrize(
    ("most_joined", "most_words", "touching", "says_joined", "says_words"),
    [
        (101, 750, False, True, False),
        (102, 750, False, False, False),
        (102, 10, False, True, True),
        (102, 10, True, False, True),
    ],
)
def test_a_cut_says_it_is_long_by_what_joining_its_passages_kept_or_by_its_words(
    seams: Seams,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    most_joined: int,
    most_words: int,
    touching: bool,
    says_joined: bool,
    says_words: bool,
) -> None:
    """P2's second sentence and the paragraph break are 102 characters between the answer's passages.

    Touching, the passages are P2 and P3 whole: only the break's 2 characters lie between them, which the
    row leaves out and `--json` keeps.
    """
    assert card_notes.MANY_CHARACTERS_JOINED == 3000, "the PM's ruling of 2026-12-23"
    monkeypatch.setattr(card_notes, "MANY_CHARACTERS_JOINED", most_joined)
    monkeypatch.setattr(card_notes, "LONG_CARD_WORDS", most_words)
    if touching:
        monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.1.0")
        whole = [
            {"first_paragraph": number, "last_paragraph": number, "start_offset": 0, "end_offset": None}
            for number in (2, 3)
        ]
        _, markup = one_paragraph_and_every_word_of_it()
        seams.router = ScriptedModelRouter([committed_selection() | {"passages": whole}, markup, {}] * 2)

    person = cut_news(tmp_path / "person.docx")
    script = envelope(cut_news(tmp_path / "script.docx", json_output=True))["data"]

    words = len(EVIDENCE.split())
    assert ("characters lie between the passages" in shown(person)) is says_joined
    assert ("102 characters" in shown(person)) is says_joined
    assert (f"This card is {words} words long" in shown(person)) is says_words
    assert person.stdout.count("Long cut") == (1 if says_joined or says_words else 0)
    assert script.get("characters_joined") == (2 if touching else 102 if says_joined else None)
    assert script.get("card_words") == (words if says_words else None)


@pytest.mark.parametrize(
    ("alignment", "says"),
    [
        ("direct", None),
        ("partial", "This card proves only part of what you asked for."),
    ],
)
def test_a_card_that_falls_short_of_its_need_says_so_on_the_screen_and_in_json_only_how(
    seams: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, alignment: str, says: str | None
) -> None:
    """The need is shown beside the tag, each on one line and as typed. A script gets neither."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.1.0")
    selection, markup = one_paragraph_and_every_word_of_it()
    selection["tag"] |= {"need_alignment": alignment, "text": "Revival [on loan]\ncosts elephants"}
    markup["spans"][0]["end_offset"] = 40
    seams.router = ScriptedModelRouter([selection, markup, {}] * 2)
    need = "revival [always]\n\x1b[31mcosts elephants"

    person, script = (
        cut(NEWS_URL, "--need", need, "--output", str(tmp_path / f"{as_json}.docx"), json_output=as_json)
        for as_json in (False, True)
    )

    assert person.exit_code == script.exit_code == ExitCode.OK, person.output
    said = (
        f"{says} You asked for: “revival [always] [31mcosts elephants”. "
        "The card's tag: “Revival [on loan] costs elephants”."
    )
    assert (said in shown(person)) is (says is not None)
    assert ("Need" in shown(person)) is (says is not None)
    data = envelope(script)["data"]
    assert data["status"] == "VERIFIED"
    assert data.get("need_support") == (None if says is None else {"alignment": alignment})
    assert "elephants" not in json.dumps(data)
    for as_json in (False, True):
        path = tmp_path / f"{as_json}.docx"
        assert "asked for" not in "\n".join(paragraph.text for paragraph in read_paragraphs(path))
        assert not {"need_support", "need_shortfall"} & set(embedded_manifest(path)["cards"][0])


def test_an_answer_that_does_not_support_the_need_cuts_no_card_and_says_what_to_do(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    selection, _ = one_paragraph_and_every_word_of_it()
    selection["tag"] |= {"need_alignment": "tangential"}
    seams.router = ScriptedModelRouter([selection] * 2)

    person, script = cut_news(out), cut_news(out, json_output=True)

    said = "The article does not support what you asked for. Reword the need, or try another article."
    assert person.exit_code == script.exit_code == ExitCode.DOMAIN_FAILURE, person.output
    assert said in " ".join(person.stderr.replace("│", " ").split())
    error = envelope(script)["error"]
    assert (error["code"], error["message"]) == ("EVIDENCE_DOES_NOT_SUPPORT_NEED", said)
    assert not out.exists()
    assert stored_cards(data_dir) == []


def test_an_author_with_no_credentials_is_named_beside_the_card_and_never_in_it(
    seams: Seams, tmp_path: Path
) -> None:
    """The news page says nothing of its author's work, and the model is scripted to change nothing."""
    seams.router = LeavesTheCiteAsItIs(FakeModelRouter(MODEL_OUTPUTS))
    person = cut_news(tmp_path / "person.docx")
    script = cut_news(tmp_path / "script.docx", json_output=True)

    shown = " ".join(re.sub(r"[│┃|]", " ", person.stdout).split())
    assert "none were found for Dana Whitfield: no page read for this cite states one" in shown
    assert envelope(script)["data"]["authors_without_credentials"] == ["Dana Whitfield"]
    for name in ("person.docx", "script.docx"):
        assert "none were found" not in "\n".join(p.text for p in read_paragraphs(tmp_path / name))
        assert "without_credentials" not in json.dumps(embedded_manifest(tmp_path / name))


PROMOTION: Final = (
    "The laboratory keeps nine elephants [on loan] at a site it does not name, and none has ever carried "
    "an embryo for longer than a month."
)
"""Prose in a box the page calls a promotion, set between the evidence's two paragraphs: the extractor does
not put it in the text, so the passage goes past it."""


def news_with_a_promotion() -> Iterator[Cassette]:
    after = b'</p>\n    <div class="ad-slot ad-inline">'
    box = f'</p><aside class="promo"><p>{PROMOTION}</p></aside><div class="ad-slot ad-inline">'.encode()
    return news_with(after, box)


def news_with(before: bytes, after: bytes) -> Iterator[Cassette]:
    for name in cassette_names():
        cassette = load_cassette(name)
        if name == "news-article":
            assert cassette.page is not None and before in cassette.page.body
            page = replace(cassette.page, body=cassette.page.body.replace(before, after))
            answers = (page if answer is cassette.page else answer for answer in cassette.interactions)
            cassette = replace(cassette, interactions=tuple(answers))
        yield cassette


def shown(result: Result) -> str:
    return " ".join(re.sub(r"[│┃|]", " ", result.stdout).split())


class NamesTheReportersRole(LeavesTheCiteAsItIs):
    cite: Mapping[str, Any] = {"quals": [{"author": 1, "quals": "Science Correspondent", "regions": [1]}]}


def test_an_old_role_has_its_year_in_the_word_file_and_a_line_that_asks_for_a_check(
    seams: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.1.0")
    seams.router = NamesTheReportersRole(FakeModelRouter(MODEL_OUTPUTS))
    recent = cut_news(tmp_path / "recent.docx")
    assert "as of" not in recent.stdout

    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "another"))
    seams.transport = ReplayTransport(news_with(b"2026-09-14T", b"2018-03-04T"))
    person = cut_news(tmp_path / "person.docx")
    script = cut_news(tmp_path / "script.docx", json_output=True)

    assert "Dana Whitfield's role is as of 2018. Check whether it is current." in shown(person)
    # The address still says 2026, so the date is not verified, and neither is the card.
    data = envelope(script)["error"]["details"]
    assert data["credentials_as_of"] == [{"author": "Dana Whitfield", "year": 2018}]
    assert "credentials_undated" not in data
    document = "\n".join(paragraph.text for paragraph in read_paragraphs(tmp_path / "person.docx"))
    assert "[Dana Whitfield, Science Correspondent (as of 2018); " in document
    assert "Check whether" not in document
    (card,) = embedded_manifest(tmp_path / "person.docx")["cards"]
    assert card["citation"]["author_credentials"]["value"] == "Science Correspondent"


def test_a_card_that_leaves_out_part_of_its_article_says_so_beside_its_credentials_row_and_never_in_the_docx(
    seams: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    whole = cut_news(tmp_path / "whole.docx")
    assert "Left out" not in whole.stdout and "Not checked" not in whole.stdout
    assert "passage_check" not in envelope(cut_news(tmp_path / "whole.docx", json_output=True))["data"]

    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "another"))
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.1.0")
    seams.router = LeavesTheCiteAsItIs(FakeModelRouter(MODEL_OUTPUTS))
    seams.transport = ReplayTransport(news_with_a_promotion())
    person = cut_news(tmp_path / "person.docx")
    script = cut_news(tmp_path / "script.docx", json_output=True)

    assert (
        "This card may leave out part of the article between its first and last words. The page has 1 piece "
        "of text there that the card lacks, 134 characters (text that may not be the article's: 134). The "
        "first starts “The laboratory keeps nine elephants [on loan] at…”. Do not read "
        "this card in a round until you have checked it against the article."
    ) in shown(person)
    assert "none were found for Dana Whitfield" in shown(person)
    data = envelope(script)["data"]
    assert data["status"] == "VERIFIED"
    assert data["authors_without_credentials"] == ["Dana Whitfield"]
    assert data["passage_check"] == {
        "missing": [{"kind": "UNCLEAR", "pieces": 1, "characters": len(PROMOTION)}],
        "uncheckable": None,
    }
    assert "elephants" not in script.stdout.replace(NEWS_NEED, "")
    whole_card, warned = (read_paragraphs(tmp_path / name) for name in ("whole.docx", "person.docx"))
    assert warned == whole_card


def test_text_that_is_the_articles_is_said_to_be_left_out_with_how_much_of_each_kind(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    lacking = PassageCheck(
        missing=(
            MissingText(TextKind.HEADING, 5, "Costs"),
            MissingText(TextKind.TABLE, 40, "North 4.2"),
            MissingText(TextKind.TABLE, 30, "South 9.6"),
            MissingText(TextKind.FORMULA, 6, "By the state's own count, each of the oldest walls would cost"),
            MissingText(TextKind.RAISED_NUMBER, 1, "a rise of 1.05"),
        )
    )
    monkeypatch.setattr(PageTextPassageCheck, "check", lambda *_, **__: lacking)

    assert (
        "This card leaves out part of the article between its first and last words. The page has 3 pieces of "
        "text there that the card lacks, 75 characters (a table: 70, a heading: 5). The first starts "
        "“Costs”. The page has 1 formula and 1 raised number inside this passage that the card leaves out or "
        "may show wrongly, such as 104 for 10 to the 4th power. The first comes after “count, each of the "
        "oldest walls would cost”. Do not read this card in a round"
    ) in shown(cut_news(out))


def test_a_card_from_a_pdf_says_it_could_not_be_compared_and_names_a_raised_number_too(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    check = PassageCheck(
        missing=(MissingText(TextKind.RAISED_NUMBER, 1, "By the state's own count, the towns have lost 10"),),
        uncheckable=Uncheckable.NOT_A_WEB_PAGE,
    )
    monkeypatch.setattr(PageTextPassageCheck, "check", lambda *_, **__: check)

    assert (
        "This card could not be compared with its article: it was cut from a PDF or from pasted text, not "
        "from a web page. It may leave out part of the article between its first and last words. The page "
        "has 1 raised number inside this passage that the card leaves out or may show wrongly, such as 104 "
        "for 10 to the 4th power. The first comes after “state's own count, the towns have lost 10”. Do not "
        "read this card in a round until you have checked it against the article."
    ) in shown(cut_news(out))
    assert envelope(cut_news(out, json_output=True))["data"]["passage_check"] == {
        "missing": [{"kind": "RAISED_NUMBER", "pieces": 1, "characters": 1}],
        "uncheckable": "NOT_A_WEB_PAGE",
    }


def test_a_card_from_a_short_text_beside_a_pdf_says_it_may_be_only_an_abstract_and_never_in_the_docx(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    said = (
        "This card was cut from a short text on the article's page, which may be only its abstract. The "
        "whole article is in a PDF."
    )
    assert said not in shown(cut_news(out))
    monkeypatch.setattr(
        PageTextPassageCheck, "check", lambda *_, **__: PassageCheck(may_be_only_an_abstract=True)
    )

    result = cut_news(out)

    assert result.exit_code == ExitCode.OK, result.output
    assert said in shown(result)
    assert said not in " ".join(paragraph.text for paragraph in read_paragraphs(out))
    assert envelope(cut_news(out, json_output=True))["data"]["may_be_only_an_abstract"] is True


def test_the_embedded_manifest_verifies_against_the_stored_snapshot(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    assert cut_news(out).exit_code == ExitCode.OK
    manifest = tmp_path / "manifest.json"
    manifest.write_bytes(read_embedded_manifest_bytes(out))

    result = runner.invoke(create_app(), ["verify", str(manifest)])

    assert result.exit_code == ExitCode.OK, result.output


@pytest.mark.parametrize("profile", ["team-default", "flow", "plain"])
def test_every_shipped_format_profile_writes_the_card(seams: Seams, tmp_path: Path, profile: str) -> None:
    out = tmp_path / f"{profile}.docx"

    result = cut(
        NEWS_URL, "--need", NEWS_NEED, "--argument", NEWS_ARGUMENT, "--format", profile, "--output", str(out)
    )

    assert result.exit_code == ExitCode.OK, result.output
    assert embedded_manifest(out)["cards"][0]["format_profile"] == profile


JOURNAL_PDF_URL: Final = "https://journal.synthetic-conservation.example/doi/pdf/10.5555/jscs.2026.0012"
JOURNAL_DOI: Final = "10.5555/jscs.2026.0012"
JOURNAL_FULL_CITE: Final = (
    "Okonkwo-Hale and Lindqvist 26 [Rhea Okonkwo-Hale and Tomas Lindqvist (Rhea Okonkwo-Hale, Department of "
    'Ecology, University of Synthetic Studies); "Moral Hazard and the Return of Lost Species"; Journal of '
    f"Synthetic Conservation Studies; April 20, 2026; {JOURNAL_PDF_URL}; accessed October 26, 2026]"
)
"""`tests/fixtures/citation/open-access-pdf.expected.json`'s full cite: every field from Crossref's answer."""
JOURNAL_SELECTION: Final[dict[str, Any]] = {
    "passages": [{"first_paragraph": 13, "last_paragraph": 13, "start_offset": 0, "end_offset": None}],
    "tag": {
        "text": "Revival funding cannot replace habitat protection",
        "argument_role": "link",
        "need_alignment": "direct",
        "confidence": 0.8,
    },
    "rationale": "Paragraph 13 concludes that revival is no replacement for protection.",
    "confidence": 0.75,
}
JOURNAL_MARKUP: Final[dict[str, Any]] = {
    "spans": [
        {
            "paragraph": 13,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 1,
            "last_word": 7,
            "style": "underline",
            "purpose": "claim",
        }
    ],
    "rationale": "The underline is the conclusion.",
}
"""P13 whole, underlined by its seven words: "De-extinction is not a substitute for conservation."."""


def test_a_journal_pdf_is_cited_from_crossref_through_the_file_cache_and_asked_once(
    seams: Seams, data_dir: Path, tmp_path: Path
) -> None:
    seams.crossref.serve(JOURNAL_DOI, "works-10.5555-jscs.2026.0012.json")
    seams.expected_lookups = [f"https://api.crossref.org/works/{JOURNAL_DOI}"]
    seams.router = ScriptedModelRouter([JOURNAL_SELECTION, JOURNAL_MARKUP, {}] * 2)
    first, again = tmp_path / "first.docx", tmp_path / "again.docx"

    results = [cut(JOURNAL_PDF_URL, "--need", NEWS_NEED, "--output", str(path)) for path in (first, again)]

    assert [result.exit_code for result in results] == [ExitCode.OK, ExitCode.OK], results[0].output
    for path in (first, again):
        paragraphs = read_paragraphs(path)
        assert (paragraphs[1].text, paragraphs[2].underlined) == (
            JOURNAL_FULL_CITE,
            ["De-extinction is not a substitute for conservation."],
        )
    assert [path.name for path in (data_dir / "crossref").iterdir()] != [], "the answer is kept on disk"


ARXIV_LINK: Final = "https://arxiv.org/html/2403.98765"
ARXIV_ABSTRACT: Final = "https://arxiv.org/abs/2403.98765"
ARXIV_SENTENCE: Final = (
    "Small models counted the tides of nine harbors as well as the gauges did, and they cost a tenth as much."
)
ARXIV_COPY: Final = (
    "<!DOCTYPE html><html><head><title>Counting Tides with Small Models</title></head><body><article>"
    + f"<h1>Counting Tides with Small Models</h1><p>{ARXIV_SENTENCE}</p>"
    + "".join(
        f"<p>Harbor {number} kept its own gauge for the whole of the trial, and the two counts of its tides "
        "were compared each month by a person who had not seen either one before.</p>"
        for number in range(1, 10)
    )
    + "</article></body></html>"
)
ARXIV_ABSTRACT_PAGE: Final = """<!DOCTYPE html><html><head><title>[2403.98765] Counting Tides</title>
<meta name="citation_title" content="Counting Tides with Small Models" />
<meta name="citation_author" content="Quell, Mara" /><meta name="citation_author" content="Asher, Tobin" />
<meta name="citation_arxiv_id" content="2403.98765" /></head><body><h2>Submission history</h2>
<strong>[v1]</strong> Mon, 4 Mar 2024 09:10:11 UTC (88 KB)</body></html>"""
ARXIV_SELECTION: Final[dict[str, Any]] = {
    **JOURNAL_SELECTION,
    "passages": [{"first_paragraph": 2, "last_paragraph": 2, "start_offset": 0, "end_offset": None}],
}
ARXIV_MARKUP: Final[dict[str, Any]] = {
    "spans": [
        {
            "paragraph": 2,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 1,
            "last_word": 8,
            "style": "underline",
            "purpose": "claim",
        }
    ],
    "rationale": "The underline is the finding.",
}
"""An invented paper's copy, its abstract page, and the scripted answers that cut its first sentence."""


def arxiv_answers(abstract_status: int) -> ReplayTransport:
    """arXiv answering the paper's HTML copy, and its abstract page with `abstract_status`."""
    html = (("content-type", "text/html; charset=utf-8"),)
    pages = (
        ("https://arxiv.org/robots.txt", 200, "User-agent: *\nAllow: /\n"),
        (ARXIV_LINK, 200, ARXIV_COPY),
        (ARXIV_ABSTRACT, abstract_status, ARXIV_ABSTRACT_PAGE),
    )
    interactions = tuple(
        Interaction("GET", url, status, html, body.encode(), None) for url, status, body in pages
    )
    return ReplayTransport([Cassette("arxiv", "preprint", ARXIV_LINK, "invented", interactions)])


def test_an_arxiv_link_is_cited_from_its_abstract_page_asked_for_once_by_the_commands_own_fetcher(
    seams: Seams, tmp_path: Path
) -> None:
    seams.transport = arxiv_answers(200)
    seams.router = ScriptedModelRouter([ARXIV_SELECTION, ARXIV_MARKUP, {}] * 2)
    first, again = tmp_path / "first.docx", tmp_path / "again.docx"

    results = [cut(ARXIV_LINK, "--need", NEWS_NEED, "--output", str(path)) for path in (first, again)]

    assert [result.exit_code for result in results] == [ExitCode.OK, ExitCode.OK], results[0].output
    assert [read_paragraphs(path)[1].text for path in (first, again)] == [
        'Quell and Asher 24 [Mara Quell and Tobin Asher; "Counting Tides with Small Models"; '
        f"arXiv:2403.98765; March 4, 2024; {ARXIV_LINK}; accessed October 26, 2026]"
    ] * 2
    assert seams.transport.requested == ["https://arxiv.org/robots.txt", ARXIV_LINK, ARXIV_ABSTRACT]


def test_an_arxiv_link_whose_abstract_page_is_refused_is_still_cut_and_the_reason_says_so(
    seams: Seams, out: Path
) -> None:
    seams.transport = arxiv_answers(403)
    seams.router = ScriptedModelRouter([ARXIV_SELECTION, ARXIV_MARKUP])

    result = cut(ARXIV_LINK, "--need", NEWS_NEED, "--output", str(out), json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    [reason] = envelope(result)["error"]["details"]["reasons"]
    assert reason["reason"] == "CITATION_UNVERIFIED"
    assert reason["detail"].endswith("; arXiv's abstract page could not be read: arxiv.org answered HTTP 403")
    assert out.exists()


HARBOR_LINK: Final = "https://harbor.example/work/tides"
"""An invented site's address for the page above, with a head of each test's own."""


def cut_harbors_page(seams: Seams, out: Path, title: str, head: str, *, json_output: bool = False) -> Result:
    """`cut` of ARXIV_COPY as Harbor Institute published it, `cite.choose` changing nothing."""
    page = ARXIV_COPY.replace("Counting Tides with Small Models", title).replace("</head>", f"{head}</head>")
    html = (("content-type", "text/html; charset=utf-8"),)
    interactions = (
        Interaction(
            "GET", "https://harbor.example/robots.txt", 200, html, b"User-agent: *\nAllow: /\n", None
        ),
        Interaction("GET", HARBOR_LINK, 200, html, page.encode(), None),
    )
    seams.transport = ReplayTransport([Cassette("harbor", "report", HARBOR_LINK, "invented", interactions)])
    seams.router = ScriptedModelRouter([ARXIV_SELECTION, ARXIV_MARKUP, {}])
    return cut(HARBOR_LINK, "--need", NEWS_NEED, "--output", str(out), json_output=json_output)


def test_a_card_with_more_than_three_authors_says_whose_credentials_were_looked_for_and_never_in_the_docx(
    seams: Seams, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.1.0")
    names = ("Mara Quell", "Tobin Asher", "Ines Reed", "Dana Pike")
    head = "".join(f'<meta name="citation_author" content="{name}">' for name in names)

    person = cut_harbors_page(seams, tmp_path / "person.docx", "Tides", head)
    script = cut_harbors_page(seams, tmp_path / "script.docx", "Tides", head, json_output=True)

    said = "4 authors. Credentials are looked for only for the first three."
    assert said in shown(person)
    assert envelope(script)["error"]["details"]["credentials_limit"] == {"authors": 4, "first": 3}
    for name in ("person.docx", "script.docx"):
        paragraphs = [p.text for p in read_paragraphs(tmp_path / name)]
        assert any("Quell et al." in text for text in paragraphs)
        assert not any("looked for" in text for text in paragraphs)
        assert "credentials_limit" not in json.dumps(embedded_manifest(tmp_path / name))


def test_a_card_from_an_organizations_own_statement_says_what_to_check(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "1.1.0")
    head = '<meta property="og:site_name" content="Harbor Institute">'

    result = cut_harbors_page(seams, out, "Harbor Institute Statement on Tides", head, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    [reason] = envelope(result)["error"]["details"]["reasons"]
    assert reason["detail"].endswith(
        "; The page names no writer. The cite names the organization that published it: check that it is "
        "theirs."
    )
    assert any(p.text.startswith("Harbor Institute ") for p in read_paragraphs(out))


def test_progress_names_each_stage_in_order_on_stderr(seams: Seams, out: Path) -> None:
    result = cut_news(out)

    assert result.exit_code == ExitCode.OK, result.output
    words = [line.split()[0] for line in result.stderr.splitlines() if line.strip()]
    assert [word for word in words if word in STAGES] == STAGES
    for stage in STAGES:
        assert stage not in [line.split()[0] for line in result.stdout.splitlines() if line.strip()]


# --------------------------------------------------------------------------------------------
# A source that cannot be retrieved: exit 3, nothing written (ac2)
# --------------------------------------------------------------------------------------------


def test_a_paywalled_url_exit_code_is_3_with_its_status_and_canonical_url_and_no_docx(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    counting = CountingRouter(FakeModelRouter(MODEL_OUTPUTS))
    seams.router = counting

    result = cut(PAYWALLED_URL, "--need", NEWS_NEED, "--output", str(out))

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    assert "PAYWALLED" in result.stderr
    assert PAYWALLED_URL in result.stderr.replace("\n", "").replace("│", "").replace(" ", "")
    assert not out.exists()
    assert stored_cards(data_dir) == []
    assert counting.calls == [], "no model is asked about a source that cannot be cut"


@pytest.mark.parametrize(
    ("url", "status"),
    [
        ("https://www.northwindpost.example/world/2026/10/ferry-strike-ends", "BLOCKED"),
        ("https://www.closed-stacks.example/archive/2026/water-rights-ruling", "ROBOTS_DISALLOWED"),
        ("https://www.prairiedispatch.example/news/2026/10/county-fair-moved", "NOT_FOUND"),
    ],
)
def test_every_other_retrieval_status_exit_code_is_3_and_writes_nothing(
    seams: Seams, data_dir: Path, out: Path, url: str, status: str
) -> None:
    result = cut(url, "--need", NEWS_NEED, "--output", str(out), json_output=True)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    error = envelope(result)["error"]
    assert (error["code"], error["exit_code"], error["details"]["access_status"]) == (
        "SOURCE_NOT_ACCESSIBLE",
        3,
        status,
    )
    assert error["details"]["canonical_url"] == url
    assert not out.exists()
    assert stored_cards(data_dir) == []


@pytest.mark.parametrize("answer", ROBOTS_ANSWERS)
def test_cut_and_fetch_say_which_robots_case_kept_the_page_from_being_fetched(
    seams: Seams, out: Path, answer: RobotsAnswer
) -> None:
    for command, sentence in (
        (["cut", REFUSED_PAGE, "--need", NEWS_NEED, "--output", str(out)], answer.in_cut),
        (["fetch", REFUSED_PAGE], answer.elsewhere),
    ):
        seams.transport = transport_answering(answer)

        result = runner.invoke(create_app(), ["--json", *command])

        error = envelope(result)["error"]
        assert error["message"].startswith(f"ROBOTS_DISALLOWED: {sentence}"), error["message"]
        assert error["message"].endswith(f"({answer.reason})")
        assert says_only_what_is_known(answer, error["message"] + error["hint"])
        if command[0] == "cut":
            unreachable = answer.reason == "robots_unreachable"
            assert ("The same command asks the site again." in error["hint"]) is unreachable
        # What is fetched, the status and the exit code are the same in all three.
        assert set(seams.transport.requested) == {"https://www.closed-stacks.example/robots.txt"}
        assert (result.exit_code, error["code"]) == (ExitCode.RETRIEVAL_FAILURE, "SOURCE_NOT_ACCESSIBLE")
        assert error["details"]["access_status"] == "ROBOTS_DISALLOWED"
    assert not out.exists()


JOURNAL_URL: Final = "https://www.meadow-studies.example/article/view/12"


@pytest.mark.parametrize(
    ("status_code", "body", "said"),
    [
        (202, b"", "The site accepted the request but sent no document. Open the link in a browser"),
        (200, b"", "The site accepted the request but sent no document. Open the link in a browser"),
        (200, b"<p>One moment, please. Loading the article.</p>", "The site sent a page with almost no text"),
    ],
    ids=["202 empty", "200 empty", "200 with a line"],
)
def test_a_response_with_no_article_in_it_says_so_in_plain_words_and_asks_no_model(
    seams: Seams, out: Path, status_code: int, body: bytes, said: str
) -> None:
    seams.router = counting = CountingRouter(FakeModelRouter(MODEL_OUTPUTS))
    seams.transport = transport_with_page(JOURNAL_URL, body, status_code=status_code)

    result = cut(JOURNAL_URL, "--need", NEWS_NEED, "--output", str(out), json_output=True)

    assert result.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["message"].startswith(f"ERROR: {said}")
    assert "transport or server" not in result.output
    assert counting.calls == []
    assert not out.exists()


@pytest.mark.parametrize("head", [DECLARES_A_PDF, ""], ids=["declares its address", "only shows it"])
def test_a_page_that_shows_its_article_as_a_pdf_is_refused_with_the_pdfs_declared_address_and_asks_no_model(
    seams: Seams, data_dir: Path, out: Path, head: str
) -> None:
    seams.router = counting = CountingRouter(FakeModelRouter(MODEL_OUTPUTS))
    seams.transport = transport_with_page(JOURNAL_URL, article_page(VIEWER + HELP, head=head))
    declared = PDF_ADDRESS if head else None

    result = cut(JOURNAL_URL, "--need", NEWS_NEED, "--output", str(out), json_output=True)
    on_screen = cut(JOURNAL_URL, "--need", NEWS_NEED, "--output", str(out))
    fetched = runner.invoke(create_app(), ["fetch", JOURNAL_URL, "--json"])

    assert result.exit_code == on_screen.exit_code == ExitCode.RETRIEVAL_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["message"] == (
        "ERROR: This page shows its article as a PDF, so there is no article text here to cut. Open the PDF "
        "and run `cut` again with the PDF's own link."
    )
    assert error["details"].get("pdf_link") == declared
    flat = on_screen.stderr.replace("\n", "").replace("│", "").replace(" ", "")
    assert (f"pdf_link:{PDF_ADDRESS}" in flat) is (declared is not None)
    assert PDF_ADDRESS not in fetched.output, "only cut prints it"
    assert counting.calls == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# An UNVERIFIED card: exit 4, every reason, the banner (ac3)
# --------------------------------------------------------------------------------------------


def test_an_unverified_card_exit_code_is_4_with_each_reason_printed_and_the_banner_in_the_docx(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    seams.router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])

    result = cut_news(out)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    for code in ("MODEL_OUTPUT_INVALID", "EVIDENCE_UNVERIFIED", "CARD_INCOMPLETE"):
        assert code in result.stderr
    assert "card.markup@2.0.0 was refused" in result.stderr
    paragraphs = read_paragraphs(out)
    assert UNVERIFIED_BANNER in [p.text for p in paragraphs]
    [card] = stored_cards(data_dir)
    assert card["verification_status"] == "UNVERIFIED"
    assert embedded_manifest(out)["cards"][0]["verification_status"] == "UNVERIFIED"


def test_an_unverified_card_under_json_exit_code_is_4_with_the_reasons_in_the_error(
    seams: Seams, out: Path
) -> None:
    seams.router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    document = envelope(result)
    assert (document["status"], document["data"]) == ("error", None)
    error = document["error"]
    assert (error["code"], error["exit_code"]) == ("CARD_UNVERIFIED", 4)
    details = error["details"]
    assert details["status"] == "UNVERIFIED"
    assert [(reason["reason"], reason["verifier_code"]) for reason in details["reasons"]] == [
        ("MODEL_OUTPUT_INVALID", None),
        ("EVIDENCE_UNVERIFIED", "CARD_INCOMPLETE"),
    ]
    assert details["output"] == str(out)
    assert EVIDENCE_WORD not in result.stdout


# --------------------------------------------------------------------------------------------
# --json: one object on stdout, progress on stderr (ac4)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("placement", ["before the command", "after it"])
def test_json_writes_one_object_to_stdout_and_progress_to_stderr(
    seams: Seams, data_dir: Path, out: Path, placement: str
) -> None:
    result = cut_news(out, json_output=True) if placement == "before the command" else cut_news(out, "--json")

    assert result.exit_code == ExitCode.OK, result.output
    document = envelope(result)
    assert (document["status"], document["command"], document["error"]) == ("ok", "cut", None)
    data = document["data"]
    [card] = stored_cards(data_dir)
    assert (data["card_id"], data["status"], data["reasons"]) == (
        card["card_id"],
        "VERIFIED",
        [],
    )
    assert (data["output"], data["format_profile"]) == (str(out), "team-default")
    assert data["source"]["canonical_url"] == NEWS_CANONICAL
    assert [call["prompt_id"] for call in data["model_calls"]] == ["card.select", "card.markup"]
    manifest = data["manifest"]
    assert manifest["card_ids"] == [card["card_id"]]
    assert manifest["manifest_version"] == embedded_manifest(out)["manifest_version"]
    assert [snapshot["snapshot_id"] for snapshot in manifest["snapshots"]] == [card["snapshot_id"]]
    events = [json.loads(line) for line in result.stderr.splitlines() if line.strip()]
    assert [event["event"] for event in events] == STAGES
    assert {event["command"] for event in events} == {"cut"}
    assert EVIDENCE_WORD not in result.stdout


# --------------------------------------------------------------------------------------------
# A cut that could not run: nothing saved, no card id (ac5 and the PM's exit-code ruling)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("failure", "code", "exit_code"),
    [
        (ModelAccessDenied("bedrock", "planted-model", "no credentials"), "MODEL_ACCESS_DENIED", 1),
        (
            ModelRequestRejected("bedrock", "planted-model", "ValidationException", "temperature refused"),
            "MODEL_REQUEST_REJECTED",
            1,
        ),
        (ProviderUnavailable("bedrock"), "PROVIDER_UNAVAILABLE", 3),
        (ProviderRateLimited("bedrock", "throttled"), "PROVIDER_RATE_LIMITED", 3),
    ],
)
def test_a_model_call_that_failed_exit_code_is_its_own_and_saves_and_writes_nothing(
    seams: Seams, data_dir: Path, out: Path, failure: Exception, code: str, exit_code: int
) -> None:
    seams.router = ScriptedModelRouter([failure])

    result = cut_news(out, json_output=True)

    assert result.exit_code == exit_code, result.output
    error = envelope(result)["error"]
    assert (error["code"], error["exit_code"]) == (code, exit_code)
    assert not out.exists()
    assert stored_cards(data_dir) == []


def test_a_need_no_model_answer_was_recorded_for_exit_code_is_1_and_saves_nothing(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    result = cut(NEWS_URL, "--need", "an answer nobody recorded", "--output", str(out), json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    assert envelope(result)["error"]["code"] == "MISSING_FIXTURE_ERROR"
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# models.card_select_version: the card.select version a cut runs (v1-e09-t16, the PM's Q2 ruling)
# --------------------------------------------------------------------------------------------


def prompts_called(router: ScriptedModelRouter) -> list[str]:
    return [f"{call.prompt.prompt_id}@{call.prompt.prompt_version}" for call in router.calls]


def test_a_cut_with_no_card_select_version_set_selects_with_the_promoted_1_1_0(
    seams: Seams, out: Path
) -> None:
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out)

    assert prompts_called(router)[:2] == ["card.select@1.1.0", "card.markup@2.0.0"]


def test_a_cut_with_a_card_select_version_set_selects_with_it_and_marks_up_as_before(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "1.3.0")
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out)

    assert prompts_called(router)[:2] == ["card.select@1.3.0", "card.markup@2.0.0"]


def test_a_card_select_version_no_prompt_file_registers_is_refused_before_any_fetch_or_call(
    seams: Seams, data_dir: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "9.9.9")
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.card_select_version" in error["message"]
    assert "card.select" in error["message"]
    assert "9.9.9" in error["message"]
    assert router.calls == []
    assert seams.transport.requested == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# --type and models.card_select_typed_version: the card type a cut is cut for (v1-e09-t17, the PM's
# rulings Q18 A and Q19 A of 2026-12-17)
# --------------------------------------------------------------------------------------------

TYPED_VERSION: Final = "1.4.0"
"""The card.select version dev's profile selects a typed cut with: the one the go was measured on."""


def select_call(router: ScriptedModelRouter) -> tuple[str, dict[str, Any]]:
    """The version and variables of the cut's one card.select call."""
    [call] = [call for call in router.calls if call.prompt.prompt_id == "card.select"]
    return call.prompt.prompt_version, dict(call.prompt.variables)


def cut_for(out: Path, argument: str, *options: str, json_output: bool = False) -> Result:
    return cut(
        NEWS_URL,
        "--need",
        NEWS_NEED,
        "--argument",
        argument,
        "--output",
        str(out),
        *options,
        json_output=json_output,
    )


@pytest.fixture
def typed_version_set(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> Seams:
    """`seams`, with dev's typed version set after it has cleared every inherited DEBATE_ variable."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_TYPED_VERSION", TYPED_VERSION)
    return seams


@pytest.mark.parametrize("card_type", ["uniqueness", "link", "internal-link", "impact", "answers"])
@pytest.mark.usefixtures("typed_version_set")
def test_a_cut_with_type_selects_with_the_typed_version_given_that_card_type(
    seams: Seams, out: Path, card_type: str
) -> None:
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out, "--type", card_type)

    version, variables = select_call(router)
    assert version == TYPED_VERSION
    assert variables["card_type"] == card_type


@pytest.mark.parametrize("argument", ["cap-k", "Cap K", "capitalism-k"])
@pytest.mark.usefixtures("typed_version_set")
def test_a_cut_for_a_kritik_argument_selects_with_the_untyped_version(
    seams: Seams, out: Path, argument: str
) -> None:
    """The typed version has no kritik paragraph yet (the PM's ruling 6 on v1-e09-t34)."""
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_for(out, argument)

    version, variables = select_call(router)
    assert version == "1.1.0"
    assert "card_type" not in variables


@pytest.mark.usefixtures("typed_version_set")
def test_a_cut_with_no_type_selects_with_the_version_it_uses_today_with_no_card_type(
    seams: Seams, out: Path
) -> None:
    """Free-text --need and an --argument the taxonomy does not know give no type (Q19 A)."""
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out)

    version, variables = select_call(router)
    assert version == "1.1.0"
    assert "card_type" not in variables


def test_a_cut_with_type_and_no_typed_version_set_sends_no_card_type(seams: Seams, out: Path) -> None:
    """Q18 A: unset sends no type, so a build whose settings name none (prod's) cuts as it always did."""
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out, "--type", "link")

    version, variables = select_call(router)
    assert version == "1.1.0"
    assert "card_type" not in variables


@pytest.mark.parametrize(("options", "selects_with"), [(("--type", "link"), "1.4.0"), ((), "1.1.0")])
def test_a_prod_cut_of_a_known_type_selects_with_the_manifest_s_typed_pin_and_any_other_does_not(
    seams: Seams,
    out: Path,
    monkeypatch: pytest.MonkeyPatch,
    options: tuple[str, ...],
    selects_with: str,
) -> None:
    """v1-e09-t34. A call site sends its constant, so a promotion moves the pin and the constant together."""
    document = yaml.safe_load((REPO_ROOT / "config" / "promoted.yaml").read_text(encoding="utf-8"))
    card = document["task_classes"]["complex_reasoning"]
    card["typed_prompts"] = {"card.select": "1.4.0"}
    card["golden_evaluation"]["typed_report"] = "tests/evals/baselines/card_spans/typed.json"
    promoted = PromotionManifest.parse(yaml.safe_dump(document))
    monkeypatch.setattr(card_selection, "CARD_SELECT_TYPED_VERSION", promoted.typed_version_of("card.select"))
    monkeypatch.setenv("DEBATE_ENV", "prod")
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out, *options)

    assert select_call(router)[0] == selects_with


@pytest.mark.parametrize("card_type", ["uniqueness", "link", "internal-link", "impact", "answers"])
@pytest.mark.parametrize("json_output", [False, True])
@pytest.mark.usefixtures("typed_version_set")
def test_a_type_a_kritik_argument_contradicts_is_a_usage_error_before_any_fetch_or_call(
    seams: Seams, data_dir: Path, out: Path, card_type: str, json_output: bool
) -> None:
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_for(out, "cap-k", "--type", card_type, json_output=json_output)

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    said = " ".join(result.output.split())
    assert "--type" in said
    assert f"--type {card_type}" in said
    assert "kritik" in said
    assert router.calls == []
    assert seams.transport.requested == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


def test_an_unknown_type_is_a_usage_error_naming_the_types(seams: Seams, out: Path) -> None:
    result = cut_news(out, "--type", "inherency")

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert "internal-link" in result.output
    assert seams.transport.requested == []


@pytest.mark.parametrize(
    ("configured", "why"),
    [("9.9.9", "which no prompt file registers"), ("1.2.0", "reads no card type")],
)
def test_a_card_select_typed_version_that_cannot_select_a_typed_card_is_refused_before_any_fetch_or_call(
    seams: Seams, data_dir: Path, out: Path, monkeypatch: pytest.MonkeyPatch, configured: str, why: str
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_TYPED_VERSION", configured)
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.card_select_typed_version" in error["message"]
    assert f"card.select@{configured}" in error["message"]
    assert why in error["message"]
    assert router.calls == []
    assert seams.transport.requested == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# models.card_markup_version: the card.markup version a cut runs (v1-e09-t13, the PM's Q7 ruling)
# --------------------------------------------------------------------------------------------


def test_a_cut_with_no_card_markup_version_set_marks_up_with_the_promoted_2_0_0(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_SELECT_VERSION", "1.2.0")
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out)

    assert prompts_called(router)[:2] == ["card.select@1.2.0", "card.markup@2.0.0"]


def test_a_cut_with_a_card_markup_version_set_marks_up_with_it_and_selects_as_before(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.3.0")
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP])
    seams.router = router

    cut_news(out)

    assert prompts_called(router)[:2] == ["card.select@1.1.0", "card.markup@1.3.0"]


FIRST_SENTENCE_PHRASE: Final[dict[str, Any]] = {
    "rationale": "The underline carries the warrant.",
    "spans": [
        {
            "paragraph": 3,
            "first_sentence": 1,
            "last_sentence": 1,
            "first_word": 9,
            "last_word": 13,
            "style": "underline",
            "purpose": "claim",
        }
    ],
}
"""A card.markup 2.x answer that underlines five words of P3's first sentence."""


@pytest.mark.parametrize(
    ("whole_sentences", "underlined"),
    [
        ("false", ["the timeline was never realistic."]),
        (
            "true",
            [
                "Conservation biologists who have criticized the project said the timeline "
                "was never realistic."
            ],
        ),
    ],
)
def test_a_cut_underlines_the_whole_sentence_only_with_the_setting_on(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch, whole_sentences: str, underlined: list[str]
) -> None:
    """v1-e09-t45: `models.card_markup_whole_sentences` reaches the document a student gets."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "2.2.0")
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_WHOLE_SENTENCES", whole_sentences)
    seams.router = ScriptedModelRouter([committed_selection(), FIRST_SENTENCE_PHRASE])

    cut_news(out)

    assert [text for paragraph in read_paragraphs(out) for text in paragraph.underlined] == underlined


def test_whole_sentences_with_a_markup_version_that_names_none_is_refused_before_any_fetch_or_call(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.3.0")
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_WHOLE_SENTENCES", "true")
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.card_markup_whole_sentences" in error["message"]
    assert "card.markup@1.3.0" in error["message"]
    assert (router.calls, seams.transport.requested) == ([], [])


def test_a_markup_version_written_for_whole_sentences_is_refused_with_them_off_before_any_fetch_or_call(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v1-e09-t54: card.markup 2.3.0 tells the model that code underlines each sentence it names whole."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "2.3.0")
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_WHOLE_SENTENCES", "false")
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.card_markup_whole_sentences" in error["message"]
    assert "card.markup@2.3.0" in error["message"]
    assert (router.calls, seams.transport.requested) == ([], [])


def test_a_card_markup_version_no_prompt_file_registers_is_refused_before_any_fetch_or_call(
    seams: Seams, data_dir: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "9.9.9")
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.card_markup_version" in error["message"]
    assert "card.markup" in error["message"]
    assert "9.9.9" in error["message"]
    assert router.calls == []
    assert seams.transport.requested == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# models.card_mark_again_version: a card with every word underlined (v1-e09-t58)
# --------------------------------------------------------------------------------------------


def one_paragraph_and_every_word_of_it() -> tuple[dict[str, Any], dict[str, Any]]:
    """A selection of the article's third paragraph, and a card.markup 1.x answer underlining all of it."""
    selection = committed_selection() | {
        "passages": [{"first_paragraph": 3, "last_paragraph": 3, "start_offset": 0, "end_offset": None}]
    }
    whole = {"paragraph": 3, "start_offset": 0, "end_offset": len(paragraphs_of("news-article")[2])}
    markup = {
        "rationale": "All of it carries the warrant.",
        "spans": [whole | {"style": "underline", "purpose": None}],
    }
    return selection, markup


@pytest.mark.parametrize("json_output", [False, True], ids=["table", "json"])
def test_a_card_still_wholly_underlined_after_the_second_question_is_written_and_says_so(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch, json_output: bool
) -> None:
    """The card is delivered and its exit code is a finished card's; the coach is told to choose."""
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARKUP_VERSION", "1.1.0")
    monkeypatch.setenv("DEBATE_MODELS__CARD_MARK_AGAIN_VERSION", "1.0.0")
    selection, every_word = one_paragraph_and_every_word_of_it()
    router = ScriptedModelRouter([selection, every_word, every_word, {}])
    seams.router = router

    result = cut_news(out, json_output=json_output)

    assert result.exit_code == ExitCode.OK, result.output
    assert prompts_called(router) == [
        "card.select@1.1.0",
        "card.markup@1.1.0",
        "card.mark_again@1.0.0",
        "cite.choose@1.1.0",
    ]
    assert out.exists()
    if json_output:
        assert envelope(result)["data"]["every_word_underlined"] is True
    else:
        assert "Every word of this card is underlined" in " ".join(result.output.replace("│", " ").split())


EVERY_SENTENCE: Final[dict[str, Any]] = {
    "rationale": "All of it carries the warrant.",
    "spans": [
        {
            "paragraph": 3,
            "first_sentence": 1,
            "last_sentence": 2,
            "first_word": None,
            "last_word": None,
            "style": "underline",
            "purpose": None,
        }
    ],
}
"""A card.markup 2.x answer that underlines P3 whole."""

TIMED_OUT: Final = ModelTimedOut("bedrock", "a-model", "the call timed out")


@pytest.mark.parametrize(
    ("second", "asked", "every_word"),
    [
        ([FIRST_SENTENCE_PHRASE], ["card.mark_again@1.0.0"], False),
        ([TIMED_OUT], ["card.mark_again@1.0.0"], True),
        ([REFUSED_MARKUP, TIMED_OUT], ["card.mark_again@1.0.0", "model.repair@1.0.0"], True),
    ],
    ids=["answered", "time-runs-out", "time-runs-out-in-its-repair"],
)
def test_a_prod_cut_asks_again_from_its_pin_and_keeps_the_first_card_when_the_time_runs_out(
    seams: Seams,
    data_dir: Path,
    out: Path,
    monkeypatch: pytest.MonkeyPatch,
    second: list[Any],
    asked: list[str],
    every_word: bool,
) -> None:
    """v1-e09-t68. The only time limit on the command line is a call's own. The cite is asked about after it,
    at prod's pin too (v1-e42-t10)."""
    monkeypatch.setenv("DEBATE_ENV", "prod")
    selection, _ = one_paragraph_and_every_word_of_it()
    router = ScriptedModelRouter([selection, EVERY_SENTENCE, *second, {}])
    seams.router = router

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.OK, result.output
    assert prompts_called(router) == [
        "card.select@1.1.0",
        "card.markup@2.0.0",
        *asked,
        "cite.choose@1.1.0",
    ]
    assert out.exists()
    assert envelope(result)["data"].get("every_word_underlined", False) is every_word
    [card] = stored_cards(data_dir)
    underlined = [(span["start_offset"], span["end_offset"]) for span in card["spans"]]
    assert (underlined == [(0, len(paragraphs_of("news-article")[2]))]) is every_word


@pytest.mark.parametrize("setting", ["card_mark_again_version", "card_select_again_version"])
def test_a_second_question_no_prompt_file_registers_is_refused_before_any_fetch_or_call(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch, setting: str
) -> None:
    monkeypatch.setenv(f"DEBATE_MODELS__{setting.upper()}", "9.9.9")
    router = ScriptedModelRouter([])
    seams.router = router

    error = envelope(cut_news(out, json_output=True))["error"]

    assert error["code"] == "CONFIGURATION_ERROR"
    assert f"models.{setting}" in error["message"]
    assert (router.calls, seams.transport.requested) == ([], [])


# --------------------------------------------------------------------------------------------
# cite.choose at the version config/promoted.yaml pins (v1-e42-t10), or at dev's
# models.cite_choose_version (v1-e09-t20, the PM's Q8 ruling)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("setting", "asked"), [(None, "1.1.0"), ("1.0.0", "1.0.0")], ids=["pin", "setting"])
def test_a_cut_asks_the_pinned_cite_choose_or_the_one_set_for_the_cite_after_the_markup(
    seams: Seams,
    data_dir: Path,
    out: Path,
    monkeypatch: pytest.MonkeyPatch,
    setting: str | None,
    asked: str,
) -> None:
    """The cite is resolved after the card is marked up; an empty answer agrees with the harvested cite,
    so no field of the stored card's cite comes from the model."""
    if setting is not None:
        monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", setting)
    router = ScriptedModelRouter([committed_selection(), REFUSED_MARKUP, REFUSED_MARKUP, {}])
    seams.router = router

    cut_news(out)

    assert prompts_called(router) == [
        "card.select@1.1.0",
        "card.markup@2.0.0",
        "model.repair@1.0.0",
        f"cite.choose@{asked}",
    ]
    assert router.calls[3].prompt.variables["url"] == NEWS_URL
    (card,) = stored_cards(data_dir)
    sources = {field["source"] for field in card["citation"].values() if isinstance(field, dict)}
    assert sources and "model" not in sources


def test_a_cite_choose_version_no_prompt_file_registers_is_refused_before_any_fetch_or_call(
    seams: Seams, data_dir: Path, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODELS__CITE_CHOOSE_VERSION", "9.9.9")
    router = ScriptedModelRouter([])
    seams.router = router

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "CONFIGURATION_ERROR"
    assert "models.cite_choose_version" in error["message"]
    assert "cite.choose@9.9.9" in error["message"]
    assert router.calls == []
    assert seams.transport.requested == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# A refusal under the replay default names live mode (v1-e06-t09, the PM's amendment of 2026-11-14)
# --------------------------------------------------------------------------------------------


@pytest.fixture
def on_bedrock(seams: Seams, monkeypatch: pytest.MonkeyPatch) -> Seams:
    """`seams` on a real provider, as on a coach's installed build, with no model mode chosen (the
    `DEBATE_*` sweep cleared `DEBATE_MODEL_MODE`): the container builds the replay router over an
    empty `<data dir>/cards/model-cassettes/`, and nothing can reach a model."""
    monkeypatch.setenv("DEBATE_MODELS__PROVIDER", "bedrock")
    return seams


def flattened(text: str) -> str:
    """`text` with the panel's borders gone and every run of whitespace one space."""
    return " ".join(text.replace("│", " ").replace("╭", " ").replace("╰", " ").split())


@pytest.mark.usefixtures("on_bedrock")
def test_a_cut_refused_under_the_replay_default_names_live_mode_in_its_hint_and_saves_nothing(
    seams: Seams, data_dir: Path, out: Path
) -> None:
    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "MISSING_FIXTURE_ERROR"
    assert error["message"].startswith("no recorded answer for prompt card.select@")
    assert error["message"].endswith(f". {LIVE_MODE_HINT}")
    assert "DEBATE_MODEL_MODE=record" not in error["message"]
    assert not out.exists()
    assert stored_cards(data_dir) == []


@pytest.mark.usefixtures("on_bedrock")
def test_a_cut_refused_under_the_replay_default_prints_the_live_mode_hint_in_its_panel(
    seams: Seams, out: Path
) -> None:
    result = cut_news(out)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    printed = flattened(result.stderr)
    assert "MISSING_FIXTURE_ERROR" in printed
    assert LIVE_MODE_HINT in printed
    assert "DEBATE_MODEL_MODE=record" not in printed


@pytest.mark.usefixtures("on_bedrock")
def test_a_cut_refused_under_a_replay_chosen_with_debate_model_mode_keeps_the_record_hint(
    seams: Seams, out: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("DEBATE_MODEL_MODE", "replay")

    result = cut_news(out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert error["code"] == "MISSING_FIXTURE_ERROR"
    assert error["message"].endswith(f". {RECORD_HINT}")
    assert "DEBATE_MODEL_MODE=live" not in error["message"]


def test_a_cut_refused_by_the_fixture_fake_keeps_the_fakes_own_hint(seams: Seams, out: Path) -> None:
    result = cut(NEWS_URL, "--need", "an answer nobody recorded", "--output", str(out), json_output=True)

    error = envelope(result)["error"]
    assert error["code"] == "MISSING_FIXTURE_ERROR"
    assert error["message"].endswith(f". {FAKE_HINT}")
    assert "DEBATE_MODEL_MODE=live" not in error["message"]


# --------------------------------------------------------------------------------------------
# Usage errors: exit 2, nothing fetched
# --------------------------------------------------------------------------------------------


def test_an_unknown_format_profile_exit_code_is_2_names_the_profiles_and_fetches_nothing(
    seams: Seams, out: Path
) -> None:
    result = cut(NEWS_URL, "--need", NEWS_NEED, "--format", "fancy", "--output", str(out))

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert "flow, plain, team-default" in result.stderr.replace("\n", " ")
    assert seams.transport.requested == []
    assert not out.exists()


def test_a_cut_without_a_need_exit_code_is_2(seams: Seams, out: Path) -> None:
    result = cut(NEWS_URL, "--output", str(out))

    assert result.exit_code == ExitCode.USAGE_ERROR, result.output
    assert seams.transport.requested == []


# --------------------------------------------------------------------------------------------
# --from-paste: a card cut from the user's own stored copy (v1-e06-t08)
# --------------------------------------------------------------------------------------------

PASTED_TEXT: Final = "\n\n".join(paragraphs_of("news-article"))
"""t04's hand-written paragraphs of the news article, as a coach would paste their library copy.

The model is shown only the numbered text and the need, so the committed answers for the news article
answer for this copy too: the same tag, evidence and underlines as a publisher-retrieved cut."""
PASTED_FULL_CITE: Final = (
    f"[no author] 26 [September 14, 2026; {NEWS_CANONICAL}; accessed October 26, 2026; user-supplied text]"
)
"""By the citation rules (v1-e06-t01): a pasted copy holds no markup, so only its URL is read. The date
is the URL path's, the URL and accessed date the platform's record of what the user said, and nothing
names an author, title or publication (`fetch --paste` titles the article with its URL, which is never
taken as a title). The short cite falls back to "[no author]"; the note says whose text it is."""
PASTED_CITE_MARKS: Final = (
    "[author unverified] [title unverified] [publication unverified] [date unverified] [URL unverified] "
    "[accessed date unverified]"
)
"""The renderer's mark for each cite field shown unverified, or required and missing, in cite order
(v1-e06-t04): the credentials are neither shown nor required, so they have none."""
PASTED_CITE_FIELDS: Final = ["authors", "title", "publication", "published_at", "canonical_url"]
"""Every required cite field: none is verified for user-supplied text, missing or not."""
PASTED_BANNER: Final = "UNVERIFIED — not a finished card: CITATION_UNVERIFIED"


def paste(url: str, tmp_path: Path) -> dict[str, Any]:
    """Store `PASTED_TEXT` for `url` as the coach does, `fetch --paste`; the stored snapshot's summary."""
    pasted = tmp_path / "library-copy.txt"
    pasted.write_text(PASTED_TEXT, encoding="utf-8")
    result = runner.invoke(
        create_app(),
        ["--json", "fetch", "--paste", str(pasted), "--source-url", url, "--i-have-lawful-access"],
    )
    assert result.exit_code == ExitCode.OK, result.output
    snapshot: dict[str, Any] = envelope(result)["data"]["snapshot"]
    assert snapshot["provenance_mode"] == "USER_SUPPLIED"
    return snapshot


def cut_pasted(url: str, out: Path, *options: str, json_output: bool = False) -> Result:
    return cut(
        url,
        "--need",
        NEWS_NEED,
        "--argument",
        NEWS_ARGUMENT,
        "--output",
        str(out),
        "--from-paste",
        *options,
        json_output=json_output,
    )


def test_the_help_documents_from_paste_and_the_exit_code_for_no_pasted_copy() -> None:
    result = runner.invoke(create_app(), ["cut", "--help"])

    assert result.exit_code == ExitCode.OK
    flat = " ".join(result.stdout.split())
    assert "--from-paste" in flat
    assert "fetch --paste" in flat
    assert "no copy stored with fetch --paste" in flat


def test_a_card_cut_from_a_stored_pasted_copy_is_user_supplied_and_nothing_is_fetched(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    pasted = paste(NEWS_URL, tmp_path)

    result = cut_pasted(NEWS_URL, out, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    assert seams.transport.requested == [], "cutting from a pasted copy asks no publisher"
    details = envelope(result)["error"]["details"]
    assert details["source"] == {
        "requested_url": NEWS_URL,
        "canonical_url": NEWS_CANONICAL,
        "access_status": "UNKNOWN",
        "provenance_mode": "USER_SUPPLIED",
        "fetched": False,
        "snapshot_id": pasted["snapshot_id"],
        "snapshot_reused": True,
    }
    [card] = stored_cards(data_dir)
    assert (card["provenance_mode"], card["snapshot_id"]) == ("USER_SUPPLIED", pasted["snapshot_id"])
    assert EVIDENCE_WORD not in result.stdout


def test_a_card_nobody_could_compare_with_its_page_says_so_and_why(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    paste(NEWS_URL, tmp_path)

    person, script = cut_pasted(NEWS_URL, out), cut_pasted(NEWS_URL, out, json_output=True)

    assert (
        "This card could not be compared with its article: it was cut from a PDF or from pasted text, not "
        "from a web page. It may leave out part of the article between its first and last words. Do not read "
        "this card in a round until you have checked it against the article."
    ) in shown(person)
    assert envelope(script)["error"]["details"]["passage_check"] == {
        "missing": [],
        "uncheckable": "NOT_A_WEB_PAGE",
    }


def test_a_card_cut_from_a_pasted_copy_is_unverified_for_its_cite_alone(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    paste(NEWS_URL, tmp_path)

    result = cut_pasted(NEWS_URL, out, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    details = envelope(result)["error"]["details"]
    assert details["status"] == "UNVERIFIED"
    assert [(r["reason"], r["verifier_code"], r["fields"]) for r in details["reasons"]] == [
        ("CITATION_UNVERIFIED", "CITATION_UNVERIFIED", PASTED_CITE_FIELDS)
    ]
    paragraphs = read_paragraphs(out)
    assert [(p.style_id, p.text) for p in paragraphs[:3]] == [
        ("Heading4", TAG),
        ("Normal", PASTED_BANNER),
        ("Normal", f"{PASTED_FULL_CITE} {PASTED_CITE_MARKS}"),
    ]
    assert paragraphs[3].underlined == UNDERLINED
    assert len(paragraphs) == 4
    [embedded] = embedded_manifest(out)["cards"]
    assert (embedded["evidence_text"], embedded["verification_status"]) == (EVIDENCE, "UNVERIFIED")


def test_the_manifest_of_a_card_cut_from_a_pasted_copy_records_user_supplied_and_references_that_copy(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    pasted = paste(NEWS_URL, tmp_path)

    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    manifest = embedded_manifest(out)
    [embedded] = manifest["cards"]
    assert (embedded["provenance_mode"], embedded["snapshot_id"]) == ("USER_SUPPLIED", pasted["snapshot_id"])
    assert manifest["snapshots"] == [
        {
            "snapshot_id": pasted["snapshot_id"],
            "sha256": hashlib.sha256(PASTED_TEXT.encode("utf-8")).hexdigest(),
            "normalized_text_hash": pasted["normalized_text_hash"],
            "normalizer_version": pasted["normalizer_version"],
            "extractor_version": "user-supplied-text-1",
            "retrieved_at": "2026-10-26T15:00:00Z",
            "canonical_url": NEWS_CANONICAL,
        }
    ]


def test_verify_finds_a_card_cut_from_a_pasted_copy_true_to_that_copy_and_unverified_for_its_cite_alone(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    paste(NEWS_URL, tmp_path)
    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    result = runner.invoke(create_app(), ["--json", "verify", str(out)])

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    [card] = envelope(result)["error"]["details"]["cards"]
    assert (card["status"], card["reason_codes"]) == ("UNVERIFIED", ["CITATION_UNVERIFIED"])


def test_the_paste_progress_says_the_stored_copy_answered_and_nothing_was_fetched(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    paste(NEWS_URL, tmp_path)

    result = cut_pasted(NEWS_URL, out, json_output=True)

    events = [json.loads(line) for line in result.stderr.splitlines() if line.strip()]
    assert [event["event"] for event in events] == STAGES
    [fetched] = [event for event in events if event["event"] == "fetch"]
    assert (fetched["data"]["fetched"], fetched["data"]["provenance_mode"]) == (False, "USER_SUPPLIED")


def test_a_paywalled_source_can_be_pasted_and_cut_from_the_paste_as_the_fetch_hint_says(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    fetched = runner.invoke(create_app(), ["--json", "fetch", PAYWALLED_URL])
    assert fetched.exit_code == ExitCode.RETRIEVAL_FAILURE, fetched.output
    hint = envelope(fetched)["error"]["hint"]
    assert "--paste" in hint
    assert f"cut {PAYWALLED_URL} --from-paste" in hint
    requested = list(seams.transport.requested)
    pasted = paste(PAYWALLED_URL, tmp_path)

    result = cut_pasted(PAYWALLED_URL, out, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    assert seams.transport.requested == requested, "the cut asked the publisher nothing"
    details = envelope(result)["error"]["details"]
    assert [reason["reason"] for reason in details["reasons"]] == ["CITATION_UNVERIFIED"]
    [card] = stored_cards(data_dir)
    assert (card["provenance_mode"], card["snapshot_id"]) == ("USER_SUPPLIED", pasted["snapshot_id"])


@pytest.mark.parametrize("stored", ["nothing", "only the publisher's snapshot"])
def test_from_paste_with_no_pasted_copy_stored_exits_1_with_the_fetch_paste_hint_and_fetches_nothing(
    seams: Seams, data_dir: Path, out: Path, stored: str
) -> None:
    counting = CountingRouter(FakeModelRouter(MODEL_OUTPUTS))
    seams.router = counting
    if stored == "only the publisher's snapshot":
        assert runner.invoke(create_app(), ["fetch", NEWS_URL]).exit_code == ExitCode.OK
    requested = list(seams.transport.requested)

    result = cut_pasted(NEWS_URL, out, json_output=True)

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    error = envelope(result)["error"]
    assert (error["code"], error["exit_code"]) == ("NO_USER_SUPPLIED_COPY", 1)
    assert error["details"]["canonical_url"] == NEWS_CANONICAL
    assert f"fetch --paste FILE --source-url '{NEWS_URL}' --i-have-lawful-access" in error["hint"]
    assert seams.transport.requested == requested, "no fetch stands in for a missing pasted copy"
    assert counting.calls == []
    assert not out.exists()
    assert stored_cards(data_dir) == []


# --------------------------------------------------------------------------------------------
# --from-paste with cite fields stated at `fetch --paste` (v1-e06-t12)
# --------------------------------------------------------------------------------------------

STATED_OPTIONS: Final = (
    "--title",
    "Mammoth Money and the Elephants Left Waiting",
    "--author",
    "Mara Okonkwo-Lindqvist",
    "--author",
    "Teodor Brannigan",
    "--date",
    "2026-09-15",
    "--publication",
    "The Synthetic Science Weekly",
)
"""Invented cite fields, as a coach states them from their library copy."""
STATED_FULL_CITE: Final = (
    "Okonkwo-Lindqvist and Brannigan 26 [Mara Okonkwo-Lindqvist and Teodor Brannigan; "
    '"Mammoth Money and the Elephants Left Waiting"; The Synthetic Science Weekly; September 15, 2026; '
    f"{NEWS_CANONICAL}; accessed October 26, 2026; user-supplied text]"
)
"""By the citation rules (v1-e06-t01) with the stated fields in place of the derived ones: the first
two authors' last names, the authors joined with "and", the title quoted, the stated
date (not the URL path's 14th), then the URL, the accessed date and whose text it is."""
STATED_FIELDS: Final = ("authors", "title", "publication", "published_at")


def paste_stating(url: str, tmp_path: Path, *options: str) -> dict[str, Any]:
    """`PASTED_TEXT` stored for `url` with `fetch --paste` and `options`; the stored snapshot's summary."""
    pasted = tmp_path / "library-copy.txt"
    pasted.write_text(PASTED_TEXT, encoding="utf-8")
    result = runner.invoke(
        create_app(),
        ["--json", "fetch", "--paste", str(pasted), "--source-url", url, "--i-have-lawful-access", *options],
    )
    assert result.exit_code == ExitCode.OK, result.output
    snapshot: dict[str, Any] = envelope(result)["data"]["snapshot"]
    return snapshot


def cite_paragraph(out: Path) -> str:
    """The card's cite line, as written: the third paragraph, after the tag and the banner."""
    paragraphs = read_paragraphs(out)
    assert [(p.style_id, p.text) for p in paragraphs[:2]] == [("Heading4", TAG), ("Normal", PASTED_BANNER)]
    return paragraphs[2].text


def test_a_card_cut_from_a_paste_with_stated_fields_shows_them_in_its_cite_and_unverified_for_it_alone(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    paste_stating(NEWS_URL, tmp_path, *STATED_OPTIONS)

    result = cut_pasted(NEWS_URL, out, json_output=True)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    details = envelope(result)["error"]["details"]
    assert details["status"] == "UNVERIFIED"
    assert [(r["reason"], r["verifier_code"], r["fields"]) for r in details["reasons"]] == [
        ("CITATION_UNVERIFIED", "CITATION_UNVERIFIED", PASTED_CITE_FIELDS)
    ]
    assert cite_paragraph(out) == f"{STATED_FULL_CITE} {PASTED_CITE_MARKS}"
    assert read_paragraphs(out)[3].underlined == UNDERLINED


def test_the_card_and_manifest_cut_from_a_paste_record_each_stated_field_unverified(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    paste_stating(NEWS_URL, tmp_path, *STATED_OPTIONS)

    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    [card] = stored_cards(data_dir)
    [embedded] = embedded_manifest(out)["cards"]
    for recorded in (card, embedded):
        assert recorded["verification_status"] == "UNVERIFIED"
        citation = recorded["citation"]
        assert [
            name for name, value in citation.items() if isinstance(value, dict) and value.get("verified")
        ] == []
        assert citation["authors"]["value"] == ["Mara Okonkwo-Lindqvist", "Teodor Brannigan"]
        assert {name: citation[name]["source"] for name in STATED_FIELDS} == dict.fromkeys(
            STATED_FIELDS, "heuristic"
        )
        assert citation["published_at"]["value"] == "2026-09-15T00:00:00Z"


def test_verify_finds_a_card_cut_from_a_paste_with_stated_fields_unverified_for_its_cite_alone(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    paste_stating(NEWS_URL, tmp_path, *STATED_OPTIONS)
    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    result = runner.invoke(create_app(), ["--json", "verify", str(out)])

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    [card] = envelope(result)["error"]["details"]["cards"]
    assert (card["status"], card["reason_codes"]) == ("UNVERIFIED", ["CITATION_UNVERIFIED"])


def test_a_paste_stored_again_with_no_cite_options_is_cut_with_the_fields_stated_before(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    first = paste_stating(NEWS_URL, tmp_path, *STATED_OPTIONS)
    again = paste_stating(NEWS_URL, tmp_path)
    assert again["snapshot_id"] == first["snapshot_id"]

    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    assert cite_paragraph(out) == f"{STATED_FULL_CITE} {PASTED_CITE_MARKS}"


def test_a_paste_stored_again_with_other_cite_options_is_cut_with_exactly_those(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path
) -> None:
    paste_stating(NEWS_URL, tmp_path, *STATED_OPTIONS)
    newer = paste_stating(NEWS_URL, tmp_path, "--author", "Teodor Brannigan")

    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    [card] = stored_cards(data_dir)
    assert card["snapshot_id"] == newer["snapshot_id"]
    assert cite_paragraph(out) == (
        f"Brannigan 26 [Teodor Brannigan; September 14, 2026; {NEWS_CANONICAL}; accessed October 26, 2026; "
        f"user-supplied text] {PASTED_CITE_MARKS}"
    ), "the newest copy's fields alone: no title or publication carried over, the URL path's date"


# --------------------------------------------------------------------------------------------
# A stated year or month: printed and exported at its precision in every profile (v1-e06-t13)
# --------------------------------------------------------------------------------------------

STATED_BEFORE_THE_DATE: Final = (
    'Mara Okonkwo-Lindqvist and Teodor Brannigan; "Mammoth Money and the Elephants Left Waiting"; '
    "The Synthetic Science Weekly"
)
STATED_AFTER_THE_DATE: Final = f"{NEWS_CANONICAL}; accessed October 26, 2026; user-supplied text"
DATED_CITES: Final = {
    "2025": f"Okonkwo-Lindqvist and Brannigan 25 [{STATED_BEFORE_THE_DATE}; 2025; {STATED_AFTER_THE_DATE}]",
    "2024-11": (
        f"Okonkwo-Lindqvist and Brannigan 24 [{STATED_BEFORE_THE_DATE}; November 2024; "
        f"{STATED_AFTER_THE_DATE}]"
    ),
    "2026-09-15": STATED_FULL_CITE,
}
"""The cite for `STATED_OPTIONS` with each `--date`, written by hand. A year prints as the year alone and a
month as its name and year, never a day; the short cite's two digits are the year at any precision. The
day is t12's cite unchanged. Every committed profile prints the same text: a profile sizes the cite and
never words it (`config/format_profiles/`)."""
DATED_PRECISIONS: Final = {"2025": "year", "2024-11": "month", "2026-09-15": None}
DATED_VALUES: Final = {
    "2025": "2025-01-01T00:00:00Z",
    "2024-11": "2024-11-01T00:00:00Z",
    "2026-09-15": "2026-09-15T00:00:00Z",
}


def stating_date(date_text: str) -> tuple[str, ...]:
    """`STATED_OPTIONS` with `date_text` as the `--date`."""
    options: list[str] = list(STATED_OPTIONS)
    options[options.index("--date") + 1] = date_text
    return tuple(options)


@pytest.mark.parametrize("profile", ["team-default", "flow", "plain"])
@pytest.mark.parametrize("date_text", list(DATED_CITES), ids=["year", "month", "day"])
def test_a_stated_year_month_or_day_date_prints_at_its_precision_in_every_profiles_docx(
    seams: Seams, out: Path, tmp_path: Path, profile: str, date_text: str
) -> None:
    paste_stating(NEWS_URL, tmp_path, *stating_date(date_text))

    result = cut_pasted(NEWS_URL, out, "--format", profile)

    assert result.exit_code == ExitCode.CARD_UNVERIFIED, result.output
    assert cite_paragraph(out) == f"{DATED_CITES[date_text]} {PASTED_CITE_MARKS}"
    assert embedded_manifest(out)["cards"][0]["format_profile"] == profile


@pytest.mark.parametrize("date_text", list(DATED_CITES), ids=["year", "month", "day"])
def test_a_stated_date_is_stored_on_the_card_and_in_its_manifest_at_its_precision(
    seams: Seams, data_dir: Path, out: Path, tmp_path: Path, date_text: str
) -> None:
    paste_stating(NEWS_URL, tmp_path, *stating_date(date_text))

    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    [card] = stored_cards(data_dir)
    [embedded] = embedded_manifest(out)["cards"]
    for recorded in (card, embedded):
        citation = recorded["citation"]
        assert citation["published_at"]["value"] == DATED_VALUES[date_text]
        assert citation["published_at"]["raw"] == date_text
        assert citation.get("published_at_precision") == DATED_PRECISIONS[date_text]
        assert "published_at_precision" in citation or DATED_PRECISIONS[date_text] is None


def test_verify_finds_a_card_with_a_stated_year_unverified_for_its_cite_alone(
    seams: Seams, out: Path, tmp_path: Path
) -> None:
    paste_stating(NEWS_URL, tmp_path, *stating_date("2025"))
    assert cut_pasted(NEWS_URL, out).exit_code == ExitCode.CARD_UNVERIFIED

    result = runner.invoke(create_app(), ["--json", "verify", str(out)])

    assert result.exit_code == ExitCode.DOMAIN_FAILURE, result.output
    [card] = envelope(result)["error"]["details"]["cards"]
    assert (card["status"], card["reason_codes"]) == ("UNVERIFIED", ["CITATION_UNVERIFIED"])
