"""`card.markup` 2.0.0: sentences and words named by number, resolved to offsets in code (v1-e09-t18).

ADR-0022 and the PM's rulings of 2026-12-22. The model is shown a label on each sentence and a number on
every word it can name; it answers with those numbers; code turns them into the offsets the guard, the
merge and the card already take. An id that was not shown goes to the repair and is never guessed.

Every offset below is counted by hand from the invented paragraphs, and every expected slice is written
out (`docs/process/working-agreements.md` section 6).
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest
from hypothesis import given
from hypothesis import strategies as st
from pydantic import ValidationError

from debate_core.application import card_selection
from debate_core.application.card_selection import (
    MARKUP_SENTENCE_RULES,
    CardSelector,
    markup_snap_and_merge_revision,
)
from debate_core.application.model_errors import ModelOutputError
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import AccessStatus, ProvenanceMode
from debate_core.evidence.labelled_markup_contract import LabelledMarkup, LabelledSpan
from debate_core.evidence.labelled_passages import LabelledPassages
from debate_core.evidence.numbered_snapshot import NumberedSnapshot
from debate_core.evidence.selection_contract import (
    CardSelection,
    GeneratedCardSelection,
    MarkupSpan,
    MarkupSuggestion,
)
from debate_core.evidence.selection_guard import SnapshotWords, markup_problems
from debate_core.evidence.sentences import SENTENCE_RULE_VERSION
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySnapshotStore

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[4]

# P1, 39 characters. S1: "The"0-3 "ferry"4-9 "failed."10-17
# S2: "Dr."18-21 "Ames"22-26 "blamed"27-33 "rust."34-39
P1: Final = "The ferry failed. Dr. Ames blamed rust."
# P2, 61 characters. S1: "Tides"0-5 "rose"6-10 "twice."11-17
# S2: "Crews"18-23 "rowed"24-29 "home,"30-35 "cold"36-40 "and"41-44 "late."45-50
# S3: "None"51-55 "sank."56-61
P2: Final = "Tides rose twice. Crews rowed home, cold and late. None sank."
# P3, 18 characters: "The"0-3 "Harbor"4-10 "Reopens"11-18
P3: Final = "The Harbor Reopens"
PARAGRAPHS: Final = {1: P1, 2: P2, 3: P3}
SOURCE: Final = "\n\n".join(PARAGRAPHS.values())
SOURCE_WORDS: Final = ("ferry", "blamed", "rust", "Tides", "Crews", "rowed", "Reopens")
NEED: Final = "Old boats are unsafe"

RENDERED: Final = """\
[P1.S1] 1|The 2|ferry 3|failed.
[P1.S2] 1|Dr. 2|Ames 3|blamed 4|rust.

[P2.S1] 1|Tides 2|rose 3|twice.
[P2.S2] 1|Crews 2|rowed 3|home, 4|cold 5|and 6|late.
[P2.S3] 1|None 2|sank."""


def span(
    paragraph: int,
    sentences: tuple[int, int],
    words: tuple[int | None, int | None] = (None, None),
    style: str = "underline",
) -> dict[str, Any]:
    return {
        "paragraph": paragraph,
        "first_sentence": sentences[0],
        "last_sentence": sentences[1],
        "first_word": words[0],
        "last_word": words[1],
        "style": style,
        "purpose": None,
    }


def answer(
    *spans: Mapping[str, Any], rationale: str = "The marks keep the cause of the loss."
) -> dict[str, Any]:
    return {"spans": list(spans), "rationale": rationale}


def labelled(*spans: Mapping[str, Any]) -> LabelledMarkup:
    return LabelledMarkup.model_validate(answer(*spans))


def selection_of(*passages: tuple[int, int, int, int | None]) -> CardSelection:
    """A selection of `(first paragraph, start, last paragraph, end)` passages."""
    return CardSelection.model_validate(
        {
            "passages": [
                {"first_paragraph": first, "last_paragraph": last, "start_offset": start, "end_offset": end}
                for first, start, last, end in passages
            ],
            "tag": {
                "text": "Neglected ferries sink",
                "argument_role": "link",
                "need_alignment": "direct",
                "confidence": 0.7,
            },
            "rationale": "It names the cause.",
            "confidence": 0.7,
        }
    )


FIRST_TWO: Final = ((1, 0, 2, None),)
GAP_IN_P2_S2: Final = ((2, 0, 2, 29), (2, 41, 2, 61))
"""Two passages of P2: to the end of "rowed", then from "and". "home, cold" is in neither."""


@pytest.fixture(scope="module")
def loaded() -> LoadedSnapshot:
    async def create_and_load() -> LoadedSnapshot:
        service = SnapshotService(
            blobs=InMemorySnapshotStore(), clock=FixedClock(), id_generator=SequentialIdGenerator("SNAP")
        )
        snapshot = await service.create(
            article_id="0ART0000000000000000000001",
            raw_bytes=SOURCE.encode("utf-8"),
            extracted_text=SOURCE,
            canonical_url="https://invented.example/ferries",
            retrieved_at=datetime(2026, 12, 22, 9, 0, tzinfo=UTC),
            extractor_version="invented-extractor/1",
            provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED,
            access_status=AccessStatus.ACCESSIBLE,
        )
        return await service.load(snapshot)

    made = asyncio.run(create_and_load())
    assert made.normalized.text == SOURCE
    return made


@pytest.fixture(scope="module")
def numbered(loaded: LoadedSnapshot) -> NumberedSnapshot:
    return NumberedSnapshot(loaded.normalized)


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY_ROOT / "prompts")


def marked(markup: MarkupSuggestion | None) -> list[str]:
    assert markup is not None
    return [PARAGRAPHS[part.paragraph][part.start_offset : part.end_offset] for part in markup.spans]


# =============================================================================================
# The contract
# =============================================================================================


def test_the_answer_holds_numbers_enums_and_a_rationale_only() -> None:
    assert set(LabelledSpan.model_fields) == {
        "paragraph",
        "first_sentence",
        "last_sentence",
        "first_word",
        "last_word",
        "style",
        "purpose",
    }
    assert set(LabelledMarkup.model_fields) == {"spans", "rationale"}


@pytest.mark.parametrize(
    ("changed", "location", "kind"),
    [
        ({"text": "Copied."}, "text", "extra_forbidden"),
        ({"paragraph": 0}, "paragraph", "greater_than_equal"),
        ({"first_sentence": 0}, "first_sentence", "greater_than_equal"),
        ({"last_sentence": 0}, "last_sentence", "greater_than_equal"),
        ({"first_word": 0}, "first_word", "greater_than_equal"),
        ({"last_word": 0}, "last_word", "greater_than_equal"),
    ],
)
def test_a_span_refuses_text_and_numbers_below_one(changed: dict[str, Any], location: str, kind: str) -> None:
    with pytest.raises(ValidationError) as raised:
        LabelledMarkup.model_validate(answer({**span(1, (1, 1), (1, 1)), **changed}, span(1, (1, 1))))

    assert [(error["loc"], error["type"]) for error in raised.value.errors()] == [
        (("spans", 0, location), kind)
    ]


def test_the_limits_and_the_style_s_meaning_are_the_released_contract_s() -> None:
    sent = LabelledMarkup.model_json_schema()["properties"]
    before = MarkupSuggestion.model_json_schema()["properties"]

    assert (sent["spans"]["minItems"], sent["spans"]["maxItems"]) == (1, 300)
    assert sent["rationale"] == before["rationale"]
    assert LabelledSpan.model_fields["style"].description == MarkupSpan.model_fields["style"].description


# =============================================================================================
# What the model is shown
# =============================================================================================


def test_every_sentence_has_its_label_and_every_word_its_number(numbered: NumberedSnapshot) -> None:
    passages = LabelledPassages(numbered, selection_of(*FIRST_TWO))

    assert passages.render() == RENDERED
    assert passages.passages() == "- [P1.S1] to [P2.S3]"


def test_only_what_the_passages_hold_is_shown_and_it_keeps_its_numbers(numbered: NumberedSnapshot) -> None:
    passages = LabelledPassages(numbered, selection_of(*GAP_IN_P2_S2))

    assert passages.render() == (
        "[P2.S1] 1|Tides 2|rose 3|twice.\n[P2.S2] 1|Crews 2|rowed\n\n"
        "[P2.S2] 5|and 6|late.\n[P2.S3] 1|None 2|sank."
    )
    assert passages.passages() == "- [P2.S1] to [P2.S2]\n- [P2.S2] to [P2.S3]"


def test_a_word_a_passage_cuts_through_is_not_shown(numbered: NumberedSnapshot) -> None:
    """From "row|ed" (27) to "col|d" (39): only "home," is whole."""
    passages = LabelledPassages(numbered, selection_of((2, 27, 2, 39)))

    assert passages.render() == "[P2.S2] 3|home,"


def test_touching_passages_are_shown_as_the_one_the_guard_joins(numbered: NumberedSnapshot) -> None:
    passages = LabelledPassages(numbered, selection_of((2, 0, 2, 18), (2, 18, 2, 61)))

    assert passages.passages() == "- [P2.S1] to [P2.S3]"


# =============================================================================================
# From an answer to offsets
# =============================================================================================


@pytest.mark.parametrize(
    ("asked", "expected"),
    [
        pytest.param(span(1, (2, 2)), "Dr. Ames blamed rust.", id="one-whole-sentence"),
        pytest.param(
            span(2, (1, 2)), "Tides rose twice. Crews rowed home, cold and late.", id="two-sentences"
        ),
        pytest.param(span(2, (2, 2), (2, 4)), "rowed home, cold", id="a-phrase"),
        pytest.param(span(2, (2, 2), (5, 5)), "and", id="one-word"),
        pytest.param(
            span(2, (1, 3), (3, 1)), "twice. Crews rowed home, cold and late. None", id="over-sentences"
        ),
        pytest.param(span(2, (2, 2), (4, None)), "cold and late.", id="to-the-sentence-s-end"),
        pytest.param(span(2, (2, 2), (None, 2)), "Crews rowed", id="from-the-sentence-s-start"),
    ],
)
def test_a_span_marks_the_words_its_numbers_name(
    numbered: NumberedSnapshot, asked: dict[str, Any], expected: str
) -> None:
    resolved = LabelledPassages(numbered, selection_of(*FIRST_TWO)).resolve(labelled(asked))

    assert resolved.problems == ()
    assert marked(resolved.markup) == [expected]


def test_order_style_purpose_and_rationale_are_kept(numbered: NumberedSnapshot) -> None:
    given_answer = LabelledMarkup.model_validate(
        answer({**span(2, (2, 2)), "purpose": "impact"}, span(1, (1, 1), (2, 3), "highlight"))
    )

    resolved = LabelledPassages(numbered, selection_of(*FIRST_TWO)).resolve(given_answer).markup

    assert resolved is not None
    assert [
        (one.paragraph, one.start_offset, one.end_offset, one.style.value, one.purpose)
        for one in resolved.spans
    ] == [(2, 18, 50, "underline", "impact"), (1, 4, 17, "highlight", None)]
    assert resolved.rationale == "The marks keep the cause of the loss."


@pytest.mark.parametrize(
    ("asked", "location", "kind", "message"),
    [
        pytest.param(
            span(9, (1, 1)),
            ("spans", 1, "paragraph"),
            "label_not_shown",
            "span 1 names paragraph 9, which is not shown",
            id="no-such-paragraph",
        ),
        pytest.param(
            span(3, (1, 1)),
            ("spans", 1, "paragraph"),
            "label_not_shown",
            "span 1 names paragraph 3, which is not shown",
            id="a-paragraph-outside-the-card",
        ),
        pytest.param(
            span(1, (3, 2)),
            ("spans", 1, "first_sentence"),
            "label_not_shown",
            "span 1 names [P1.S3], which is not shown; paragraph 1 shows sentences 1 to 2",
            id="no-such-first-sentence",
        ),
        pytest.param(
            span(1, (1, 4)),
            ("spans", 1, "last_sentence"),
            "label_not_shown",
            "span 1 names [P1.S4], which is not shown; paragraph 1 shows sentences 1 to 2",
            id="no-such-last-sentence",
        ),
        pytest.param(
            span(1, (2, 2), (5, None)),
            ("spans", 1, "first_word"),
            "label_not_shown",
            "span 1 names word 5 of [P1.S2], which is not shown; [P1.S2] shows words 1 to 4",
            id="no-such-first-word",
        ),
        pytest.param(
            span(1, (1, 1), (1, 4)),
            ("spans", 1, "last_word"),
            "label_not_shown",
            "span 1 names word 4 of [P1.S1], which is not shown; [P1.S1] shows words 1 to 3",
            id="no-such-last-word",
        ),
        pytest.param(
            span(2, (3, 1)),
            ("spans", 1),
            "reversed_range",
            "span 1 ends in sentence 1, before it starts in sentence 3",
            id="sentences-reversed",
        ),
        pytest.param(
            span(2, (2, 2), (4, 2)),
            ("spans", 1),
            "reversed_range",
            "span 1 ends at word 2 of [P2.S2], before it starts at word 4",
            id="words-reversed",
        ),
    ],
)
def test_a_number_that_was_not_shown_is_a_problem_and_never_the_nearest_one(
    numbered: NumberedSnapshot, asked: dict[str, Any], location: tuple[Any, ...], kind: str, message: str
) -> None:
    resolved = LabelledPassages(numbered, selection_of(*FIRST_TWO)).resolve(labelled(span(1, (1, 1)), asked))

    assert resolved.markup is None
    assert [(one.loc, one.type.value, one.msg) for one in resolved.problems] == [(location, kind, message)]


def test_every_wrong_number_is_named_at_once(numbered: NumberedSnapshot) -> None:
    resolved = LabelledPassages(numbered, selection_of(*FIRST_TWO)).resolve(
        labelled(span(1, (1, 1), (7, 8)), span(9, (1, 1)))
    )

    assert [one.loc for one in resolved.problems] == [
        ("spans", 0, "first_word"),
        ("spans", 0, "last_word"),
        ("spans", 1, "paragraph"),
    ]


def test_a_word_in_the_gap_between_two_passages_was_not_shown(numbered: NumberedSnapshot) -> None:
    resolved = LabelledPassages(numbered, selection_of(*GAP_IN_P2_S2)).resolve(
        labelled(span(2, (2, 2), (3, 6)))
    )

    assert [one.msg for one in resolved.problems] == [
        "span 0 names word 3 of [P2.S2], which is not shown; [P2.S2] shows words 1 to 2, 5 to 6"
    ]


_TEXT = st.text(alphabet="ab. A\u201d1?", min_size=1, max_size=30).filter(lambda text: text.strip() != "")


@given(data=st.data())
def test_every_number_shown_resolves_to_the_word_it_is_shown_before(data: st.DataObject) -> None:
    """Read back from the rendering itself: no word the model can name is unnumbered or misnumbered."""
    from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
    from debate_core.evidence.snapshot_text import SnapshotText

    source = "\n\n".join(data.draw(st.lists(_TEXT, min_size=1, max_size=3)))
    normalized = normalize(source, NORMALIZER_VERSION)
    text = SnapshotText.from_normalized(normalized)
    snapshot = NumberedSnapshot(text)
    if not snapshot.paragraph_count:
        return
    passages = LabelledPassages(snapshot, selection_of((1, 0, snapshot.paragraph_count, None)))
    shown: list[tuple[int, int, int, str]] = []
    for line in passages.render().splitlines():
        if line:
            label, *words = line.split(" ")
            paragraph, sentence = (int(part[1:]) for part in label.strip("[]").split("."))
            for numbered_word in words:
                number, _, word = numbered_word.partition("|")
                shown.append((paragraph, sentence, int(number), word))
    assert [word for *_, word in shown] == normalized.text.split()
    for paragraph, sentence, number, word in shown:
        one = labelled(span(paragraph, (sentence, sentence), (number, number)))
        resolved = passages.resolve(one).markup
        assert resolved is not None
        start, end = snapshot.span_range(resolved.spans[0])
        assert normalized.text[start:end] == word


# =============================================================================================
# Through the selector
# =============================================================================================


def _selected(
    loaded: LoadedSnapshot, registry: PromptRegistry, selection: CardSelection
) -> GeneratedCardSelection:
    """`selection` as a stored one, with the provenance of a scripted call; its passages as given."""
    router = ScriptedModelRouter([selection])
    selector = CardSelector(StructuredOutputGuard(router, registry), select_version="1.0.0")
    generated = asyncio.run(selector.select(loaded, NEED))
    return generated.evolve(selection=selection)


def _mark_up(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    answers: Sequence[Mapping[str, Any]],
    *,
    passages: tuple[tuple[int, int, int, int | None], ...] = FIRST_TWO,
    version: str = "2.0.0",
    whole_sentences: bool = False,
) -> tuple[MarkupSuggestion, ScriptedModelRouter]:
    selected = _selected(loaded, registry, selection_of(*passages))
    router = ScriptedModelRouter(list(answers))
    selector = CardSelector(
        StructuredOutputGuard(router, registry), markup_version=version, whole_sentences=whole_sentences
    )
    return asyncio.run(selector.mark_up(loaded, selected, NEED)).markup, router


def test_2_0_0_is_sent_the_labels_and_its_answer_is_kept_as_offsets(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    markup, router = _mark_up(
        loaded, registry, [answer(span(2, (2, 2)), span(2, (2, 2), (4, 6), "highlight"))]
    )

    (call,) = router.calls
    assert (call.prompt.prompt_id, call.prompt.prompt_version) == ("card.markup", "2.0.0")
    assert call.prompt.variables == {
        "research_need": NEED,
        "tag": "Neglected ferries sink",
        "passages": "- [P1.S1] to [P2.S3]",
        "numbered_passages": RENDERED,
    }
    assert isinstance(markup, MarkupSuggestion)
    assert [(s.paragraph, s.start_offset, s.end_offset, s.style.value) for s in markup.spans] == [
        (2, 18, 50, "underline"),
        (2, 36, 50, "highlight"),
    ]


def _problems_sent(router: ScriptedModelRouter) -> str:
    repair = router.calls[1].prompt
    assert repair.prompt_id == "model.repair"
    return str(repair.variables)


def test_an_unknown_number_is_repaired_once_and_the_repair_is_kept(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    markup, router = _mark_up(
        loaded, registry, [answer(span(1, (2, 2), (1, 9))), answer(span(1, (2, 2), (1, 4)))]
    )

    assert len(router.calls) == 2
    assert "span 0 names word 9 of [P1.S2], which is not shown; [P1.S2] shows words 1 to 4" in _problems_sent(
        router
    )
    assert marked(markup) == ["Dr. Ames blamed rust."]


def test_an_unknown_number_in_the_repair_too_refuses_the_card(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    with pytest.raises(ModelOutputError) as refused:
        _mark_up(loaded, registry, [answer(span(1, (2, 2), (1, 9))), answer(span(1, (2, 2), (1, 5)))])

    assert not [word for word in SOURCE_WORDS if word in str(refused.value)]


def test_a_whole_sentence_over_a_gap_between_passages_is_refused_by_its_labels(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """[P2.S2] whole runs over "home, cold", which no passage holds: the guard's own check, in ids."""
    markup, router = _mark_up(
        loaded,
        registry,
        [answer(span(2, (2, 2))), answer(span(2, (2, 2), (1, 2)))],
        passages=GAP_IN_P2_S2,
    )

    assert (
        "span 0 ([P2.S2] word 1 to [P2.S2] word 6) is not wholly inside one selected passage"
        in _problems_sent(router)
    )
    assert "offset" not in str(router.calls[1].prompt.variables["problems"])
    assert marked(markup) == ["Crews rowed"]


def test_a_highlight_with_no_underline_is_still_refused(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    bad = answer(span(1, (1, 1)), span(1, (2, 2), (2, 2), "highlight"))
    _, router = _mark_up(loaded, registry, [bad, answer(span(1, (1, 1)))])

    assert "highlight span 1 ([P1.S2] word 2 to [P1.S2] word 2) is not wholly underlined" in _problems_sent(
        router
    )


def test_a_first_answer_that_overlaps_itself_is_repaired_and_a_repair_that_does_is_joined(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """The PM's ruling B of 2026-12-10 (v1-e09-t10), as from 1.1.0: only the naming differs."""
    overlapping = answer(span(2, (2, 2), (1, 3)), span(2, (2, 2), (3, 5)))
    markup, router = _mark_up(loaded, registry, [overlapping, overlapping])

    assert len(router.calls) == 2
    assert marked(markup) == ["Crews rowed home, cold and"]


def test_quoted_source_text_is_refused_with_the_other_problems(
    registry: PromptRegistry, loaded: LoadedSnapshot
) -> None:
    quoting = answer(
        span(1, (2, 2), (1, 9)),
        rationale="It says tides rose twice crews rowed home cold and late none sank the harbor",
    )
    _, router = _mark_up(loaded, registry, [quoting, answer(span(1, (2, 2)))])

    sent = str(router.calls[1].prompt.variables["problems"])
    assert "consecutive words of this field are the snapshot's own words" in sent
    assert "name evidence by its labels only" in sent
    assert "names word 9 of [P1.S2]" in sent


def test_the_share_is_neither_measured_nor_asked_about_again(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    """One word of 18 is far under 1.3.0's 25%: 2.0.0 comes from 1.1.0, whose answer is taken as it is."""
    selected = _selected(loaded, registry, selection_of(*FIRST_TWO))
    router = ScriptedModelRouter([answer(span(1, (1, 1), (2, 2)))])
    selector = CardSelector(StructuredOutputGuard(router, registry), markup_version="2.0.0")

    outcome = asyncio.run(selector.mark_up_measured(loaded, selected, NEED))

    assert len(router.calls) == 1
    assert (outcome.first_share, outcome.kept_share, outcome.reprompted) == (None, None, False)


# =============================================================================================
# Versions
# =============================================================================================


def test_2_0_0_keeps_the_snap_and_merge_revision() -> None:
    assert markup_snap_and_merge_revision("2.0.0") == "1"


def test_every_labelled_markup_version_is_bound_to_a_sentence_rule_this_checkout_has(
    registry: PromptRegistry,
) -> None:
    """The splitter's version is part of the prompt's contract (the PM's ruling Q1)."""
    versions = [
        version
        for version in (one.spec.version for one in registry.prompts if one.spec.prompt_id == "card.markup")
        if registry.get("card.markup", version).schema is LabelledMarkup
    ]

    assert versions == ["2.0.0", "2.1.0", "2.2.0", "2.3.0"]
    assert MARKUP_SENTENCE_RULES == {"2.0.0": "1", "2.1.0": "1", "2.2.0": "1", "2.3.0": "1"}
    assert {MARKUP_SENTENCE_RULES[version] for version in versions} == {SENTENCE_RULE_VERSION}


@pytest.mark.parametrize("version", ["2.0.1", "2.99.0", "3.0.0"])
def test_a_later_version_with_no_sentence_rule_is_refused_before_any_call(
    registry: PromptRegistry, version: str
) -> None:
    with pytest.raises(ValueError, match=f"card.markup {version} names no sentence rule"):
        CardSelector(StructuredOutputGuard(ScriptedModelRouter(), registry), markup_version=version)


def test_2_0_0_is_released_and_locked_and_changes_only_how_a_place_is_named(registry: PromptRegistry) -> None:
    before = registry.get("card.markup", "1.1.0")
    after = registry.get("card.markup", "2.0.0")
    kept = (
        "Underlining is usually less than half of the card.",
        "- Highlight a small fraction of the card, usually under a sixth of its words, picked out of the "
        "underlining a few words at a time, often two to four.",
        "- Never highlight a whole sentence when a few of its words carry it, and never highlight the whole "
        "card.",
        "- Give at most 100 spans in all, underline and highlight together.",
    )

    assert after.spec.is_released
    assert after.variables == before.variables
    for prompt in (before, after):
        body = (REPOSITORY_ROOT / "prompts/card" / f"markup@{prompt.spec.version}.md").read_text(
            encoding="utf-8"
        )
        assert [line for line in kept if line not in body] == []
    body = (REPOSITORY_ROOT / "prompts/card/markup@2.0.0.md").read_text(encoding="utf-8").split("---\n", 2)[2]
    assert "offset" not in body


def test_2_3_0_changes_only_how_much_to_underline_and_names_no_share_for_it(registry: PromptRegistry) -> None:
    """v1-e09-t54: the highlight lines, the labels and the answer are 2.2.0's, and "around half" is gone."""

    def parts(version: str) -> tuple[str, list[str], str]:
        text = (REPOSITORY_ROOT / f"prompts/card/markup@{version}.md").read_text(encoding="utf-8")
        before, section = text.split("---\n", 2)[2].split("How much to mark:\n")
        lines, after = section.split("\n\n", 1)
        return before, lines.splitlines(), after

    (before, old, after), (new_before, new, new_after) = parts("2.2.0"), parts("2.3.0")
    highlight = [line for line in old if "ighlight" in line]

    assert (new_before, new_after) == (before, after)
    assert [line for line in new if "ighlight" in line] == highlight
    underlining = " ".join(line for line in new if "ighlight" not in line).lower()
    assert re.findall(r"\d|%|percent|half|third|quarter|share|quota", underlining) == []
    assert registry.get("card.markup", "2.3.0").spec.is_released


def test_2_3_0_is_refused_before_any_call_unless_underlines_grow_to_whole_sentences(
    registry: PromptRegistry,
) -> None:
    """v1-e09-t54: it tells the model that each sentence it names is underlined whole."""
    guard = StructuredOutputGuard(ScriptedModelRouter(), registry)

    with pytest.raises(ValueError, match=r"card\.markup 2\.3\.0 .* whole sentences"):
        CardSelector(guard, markup_version="2.3.0")
    CardSelector(guard, markup_version="2.3.0", whole_sentences=True)
    CardSelector(guard, markup_version="2.2.0")


def test_a_version_shown_with_another_rule_than_this_build_s_is_refused_before_any_call(
    registry: PromptRegistry, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(card_selection, "MARKUP_SENTENCE_RULES", {"2.0.0": "2"})

    with pytest.raises(ValueError, match="sentence rule 2, and this build splits by rule 1"):
        CardSelector(StructuredOutputGuard(ScriptedModelRouter(), registry), markup_version="2.0.0")


# =============================================================================================
# Underlining grown to whole sentences, off unless a selector is told to (v1-e09-t45)
# =============================================================================================


@pytest.mark.parametrize(
    ("spans", "passages", "expected"),
    [
        pytest.param(
            [span(2, (2, 2), (2, 3))], FIRST_TWO, ["Crews rowed home, cold and late."], id="a-phrase"
        ),
        pytest.param(
            [span(2, (1, 2), (3, 2))],
            FIRST_TWO,
            ["Tides rose twice. Crews rowed home, cold and late."],
            id="a-phrase-across-two-sentences",
        ),
        pytest.param(
            [span(2, (2, 2), (1, 2)), span(2, (2, 2), (4, 4))],
            FIRST_TWO,
            ["Crews rowed home, cold and late."],
            id="two-phrases-in-one-sentence",
        ),
        pytest.param([span(1, (2, 2))], FIRST_TWO, ["Dr. Ames blamed rust."], id="already-whole"),
        pytest.param(
            [span(1, (1, 1), (2, 2)), span(1, (2, 2), (3, 3))],
            FIRST_TWO,
            ["The ferry failed.", "Dr. Ames blamed rust."],
            id="neighbours-stay-two",
        ),
        pytest.param(
            [span(2, (2, 2), (2, 2)), span(2, (2, 2), (6, 6))],
            GAP_IN_P2_S2,
            ["Crews rowed", "and late."],
            id="never-past-the-cut-s-edge",
        ),
        pytest.param(
            [span(2, (2, 2), (2, 3)), span(2, (2, 2), (3, 3), "highlight")],
            FIRST_TWO,
            ["Crews rowed home, cold and late.", "home,"],
            id="the-highlight-stays",
        ),
    ],
)
def test_an_underline_grows_to_the_whole_of_each_sentence_it_marks(
    loaded: LoadedSnapshot,
    registry: PromptRegistry,
    spans: list[dict[str, Any]],
    passages: tuple[tuple[int, int, int, int | None], ...],
    expected: list[str],
) -> None:
    """Every slice is the snapshot's own text at the grown offsets, and the guard still accepts them."""
    markup, _ = _mark_up(
        loaded, registry, [answer(*spans)], passages=passages, version="2.2.0", whole_sentences=True
    )

    assert marked(markup) == expected
    numbered = NumberedSnapshot(loaded.normalized)
    words = SnapshotWords(loaded.normalized.text)
    assert markup_problems(markup, selection_of(*passages), numbered, words) == ()


def test_an_underline_is_kept_as_answered_unless_the_selector_is_told_to_grow_it(
    loaded: LoadedSnapshot, registry: PromptRegistry
) -> None:
    markup, _ = _mark_up(loaded, registry, [answer(span(2, (2, 2), (2, 3)))], version="2.2.0")

    assert marked(markup) == ["rowed home,"]
    with pytest.raises(ValueError, match=r"card\.markup 1\.1\.0 names no sentence"):
        CardSelector(
            StructuredOutputGuard(ScriptedModelRouter([]), registry),
            markup_version="1.1.0",
            whole_sentences=True,
        )
