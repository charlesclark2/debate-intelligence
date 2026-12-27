"""The golden DOCX regression suite (`v1-e09-t02-docx-golden-tests`, the PM's ruling of 2026-12-02).

For every golden case, with no snapshot and no model call:

* **the replay**: the card `expected.docx` records is rendered again by today's renderer and its
  structure compared with `expected.docx`'s (`tests/golden/golden_replay.py`,
  `tests/golden/docx_structure.py`). Any renderer change shows here, naming the case, paragraph
  index, run range, property and both values, never text;
* **the consistency check**: that recorded card agrees with `expected.json` and `case.json`, in
  offsets, digests and ids.

The chain upstream of the renderer (snapshot → evidence → card → verdict) is the operator's
`scripts/label_golden_card.py --render-expected --check`. What the corpus never reaches is
`packages/debate_core/tests/evidence/test_docx_renderer.py`'s (`tests/golden/README.md`).

No assertion here compares a structure or a text with `==`: pytest would print both on failure, and
CI's log is public. Failures go through :func:`pytest.fail` with :func:`describe`'s text-free lines.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from tests.golden import golden_replay
from tests.golden.docx_structure import describe, differences, extract

from debate_core.domain import Card
from debate_core.evidence import docx_renderer, run_segmentation
from debate_core.evidence.format_profile import ResolvedFormatProfile

REPO_ROOT = Path(__file__).resolve().parents[2]
CASES = golden_replay.golden_cases()
#: A case whose evidence has highlighted, underlined and condensed ranges: the stale render's case.
HIGHLIGHTED_CASE = "ld-003"
#: A case whose first underline stands alone and does not start at the card's first word, so that shifting it
#: by a character moves one end of one run by one.
UNDERLINED_MID_TEXT = "ld-006"


@pytest.fixture(scope="module")
def profile() -> ResolvedFormatProfile:
    return golden_replay.render_profile()


# --------------------------------------------------------------------------------------------
# Every golden case
# --------------------------------------------------------------------------------------------


def test_golden_case_renders_as_its_expected_docx(golden_case: Path, profile: ResolvedFormatProfile) -> None:
    try:
        _, found = golden_replay.replay_differences(golden_case, profile)
    except golden_replay.ReplayRefused as refused:
        pytest.fail(str(refused), pytrace=False)
    if found:
        pytest.fail(
            f"{golden_case.name}/expected.docx no longer matches today's renderer:\n"
            f"{describe(golden_case.name, found)}\n"
            "If the change is intended: uv run pytest tests/golden --update-goldens, and the coach "
            "reviews the rewrite (tests/golden/README.md).",
            pytrace=False,
        )


def test_golden_case_agrees_with_its_expected_json_and_case_json(golden_case: Path) -> None:
    problems = golden_replay.consistency_problems(golden_case)
    if problems:
        pytest.fail("\n".join(problems), pytrace=False)


def test_the_corpus_reaches_tag_cite_and_evidence_styles_underline_highlight_and_the_manifest(
    profile: ResolvedFormatProfile,
) -> None:
    """ac1's coverage, as rules read off the renderer's layout, so the suite cannot quietly cover less."""
    layout = profile.profile
    assert CASES, "no golden case found"
    highlighted = 0
    for case_dir in CASES:
        structure = extract((case_dir / golden_replay.EXPECTED_RENDER).read_bytes())
        where = f"{case_dir.name}"
        assert [(p.style_id, p.outline_level) for p in structure.paragraphs] == [
            ("Heading4", 3),
            ("Normal", None),
            ("Normal", None),
            ("Normal", None),
        ], f"{where}: tag, banner, cite, evidence"
        banner, cite, evidence = structure.paragraphs[1:]
        assert {r.format.color for r in banner.ranges} == {layout.unverified_banner_color}, where
        assert cite.ranges[0].format.character_style == "Style13ptBold", where
        sizes = {r.format.size_half_points for r in evidence.ranges}
        assert sizes == {layout.evidence_base_half_points, layout.condensed_half_points}, where
        assert any(r.format.underline == "single" for r in evidence.ranges), where
        for found in evidence.ranges:
            if found.format.highlight is not None:
                assert found.format.highlight == layout.highlight_color, where
                assert found.format.underline == "single", f"{where}: a highlight outside the underlining"
        highlighted += any(r.format.highlight for r in evidence.ranges)
        assert structure.manifest is not None, f"{where}: no manifest part"
        assert "customXml/item1.xml" in structure.parts, where
    assert highlighted > 0


# --------------------------------------------------------------------------------------------
# ac2: one underline span shifted by one character in the renderer
# --------------------------------------------------------------------------------------------


def test_a_span_shifted_by_one_character_in_the_renderer_fails_naming_case_paragraph_and_run_range(
    monkeypatch: pytest.MonkeyPatch, profile: ResolvedFormatProfile
) -> None:
    real_layout = run_segmentation.lay_out_evidence

    def shifted(card: Card) -> tuple[run_segmentation.EvidencePiece, ...]:
        spans = list(card.spans)
        first = next(i for i, s in enumerate(spans) if s.style.value == "underline")
        span = spans[first]
        spans[first] = span.model_copy(
            update={"start_offset": span.start_offset + 1, "end_offset": span.end_offset + 1}
        )
        return real_layout(card.model_copy(update={"spans": tuple(spans)}))

    monkeypatch.setattr(docx_renderer, "lay_out_evidence", shifted)
    case_dir = golden_replay.FIXTURES_DIR / UNDERLINED_MID_TEXT
    _, found = golden_replay.replay_differences(case_dir, profile)
    assert found, "the shifted span went unnoticed"
    first = found[0]
    match = re.fullmatch(r"paragraph 3, run (\d+) \[(\d+), (\d+)\)", first.where)
    assert match is not None, f"the first difference is not in a run of the evidence: {first}"
    assert first.what == "range"
    expected_range = [int(n) for n in re.findall(r"\d+", first.expected)]
    actual_range = [int(n) for n in re.findall(r"\d+", first.actual)]
    assert sorted(abs(a - b) for a, b in zip(expected_range, actual_range, strict=True)) == [0, 1]
    assert describe(case_dir.name, found).startswith(f"{case_dir.name}: paragraph 3, run ")


# --------------------------------------------------------------------------------------------
# Planted problems: a stale render, a relabel, a render from another case, a verdict
# --------------------------------------------------------------------------------------------


def _copy_cases(tmp_path: Path, *case_ids: str) -> Path:
    corpus = tmp_path / "golden_cards"
    for case_id in case_ids:
        shutil.copytree(golden_replay.FIXTURES_DIR / case_id, corpus / case_id)
    return corpus


def _rewrite_member(document: bytes, member: str, change: tuple[str, str]) -> bytes:
    """`document` with the first match of `change[0]` in `member` replaced; asserts there was one."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(document)) as source, zipfile.ZipFile(buffer, "w") as target:
        for info in source.infolist():
            content = source.read(info)
            if info.filename == member:
                text, count = re.subn(change[0], change[1], content.decode("utf-8"), count=1)
                assert count == 1, f"nothing to change in {member}"
                content = text.encode("utf-8")
            target.writestr(info, content)
    return buffer.getvalue()


def _make_stale(case_dir: Path) -> None:
    """Take one highlight out of `case_dir`'s render, leaving its manifest as it was."""
    path = case_dir / golden_replay.EXPECTED_RENDER
    path.write_bytes(
        _rewrite_member(path.read_bytes(), "word/document.xml", (r'<w:highlight w:val="[a-z]+"/>', ""))
    )


def test_a_stale_render_fails_naming_the_case_and_the_run(
    tmp_path: Path, profile: ResolvedFormatProfile
) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    _make_stale(corpus / HIGHLIGHTED_CASE)
    _, found = golden_replay.replay_differences(corpus / HIGHLIGHTED_CASE, profile)
    assert found, "a render that lost a highlight passed"
    assert found[0].what in ("range", "highlight")
    assert found[0].where.startswith("paragraph 3, run ")


def test_a_relabel_left_unrendered_is_named_by_the_consistency_check(tmp_path: Path) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    path = corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_CARD
    expected = json.loads(path.read_text(encoding="utf-8"))
    span = expected["spans"][0]
    span["start"], span["end"] = span["start"] + 1, span["end"] + 1
    path.write_text(json.dumps(expected), encoding="utf-8")
    problems = golden_replay.consistency_problems(corpus / HIGHLIGHTED_CASE)
    assert len(problems) == 1
    assert re.fullmatch(
        rf"{HIGHLIGHTED_CASE}: span 0: expected\.json says \[\d+, \d+\) \w+ \(purpose None\), "
        r"the render records \[\d+, \d+\) \w+ \(purpose None\)",
        problems[0],
    ), problems[0]


def test_a_relabel_that_moves_a_segment_is_named_by_the_consistency_check(tmp_path: Path) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    path = corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_CARD
    expected = json.loads(path.read_text(encoding="utf-8"))
    expected["segments"][0][0] -= 1
    path.write_text(json.dumps(expected), encoding="utf-8")
    problems = golden_replay.consistency_problems(corpus / HIGHLIGHTED_CASE)
    assert any(p.startswith(f"{HIGHLIGHTED_CASE}: envelope:") for p in problems), problems
    assert any(p.startswith(f"{HIGHLIGHTED_CASE}: evidence length:") for p in problems), problems


def test_a_render_copied_from_another_case_is_named_by_the_consistency_check(tmp_path: Path) -> None:
    other = next(case.name for case in CASES if case.name != HIGHLIGHTED_CASE)
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    shutil.copyfile(
        golden_replay.FIXTURES_DIR / other / golden_replay.EXPECTED_RENDER,
        corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER,
    )
    problems = golden_replay.consistency_problems(corpus / HIGHLIGHTED_CASE)
    for what in ("card id", "snapshot id", "normalized text hash", "snapshot raw SHA-256", "tag"):
        assert any(p.startswith(f"{HIGHLIGHTED_CASE}: {what}:") for p in problems), what


def test_a_manifest_that_is_not_unverified_is_refused_not_replayed(
    tmp_path: Path, profile: ResolvedFormatProfile
) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    path = corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER
    path.write_bytes(
        _rewrite_member(
            path.read_bytes(),
            "customXml/item1.xml",
            (r'"verification_status": ?"UNVERIFIED"', '"verification_status":"FAILED"'),
        )
    )
    with pytest.raises(golden_replay.ReplayRefused, match=rf"^{HIGHLIGHTED_CASE}: .* FAILED; every golden"):
        golden_replay.replay(corpus / HIGHLIGHTED_CASE, profile)


# --------------------------------------------------------------------------------------------
# --update-goldens (ac3)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("value", ["true", "TRUE", " true ", "1", "yes", "anything"])
def test_update_goldens_is_refused_for_every_ci_value_that_is_not_plainly_false(value: str) -> None:
    refusal = golden_replay.ci_refusal({"CI": value})
    assert refusal is not None
    assert refusal.startswith("--update-goldens refuses to run with CI=")


@pytest.mark.parametrize("environ", [{}, {"CI": ""}, {"CI": "0"}, {"CI": "false"}, {"CI": "No"}])
def test_update_goldens_is_allowed_when_ci_is_unset_or_false(environ: dict[str, str]) -> None:
    assert golden_replay.ci_refusal(environ) is None


def test_update_goldens_writes_nothing_when_ci_is_true(tmp_path: Path) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    _make_stale(corpus / HIGHLIGHTED_CASE)
    before = (corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes()
    with pytest.raises(golden_replay.ReplayRefused, match="^--update-goldens refuses to run with CI="):
        golden_replay.update_goldens(corpus, {"CI": "true"})
    assert (corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes() == before


def test_update_goldens_rewrites_only_stale_renders_by_replay(
    tmp_path: Path, profile: ResolvedFormatProfile
) -> None:
    current = next(case.name for case in CASES if case.name != HIGHLIGHTED_CASE)
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE, current)
    _make_stale(corpus / HIGHLIGHTED_CASE)
    current_before = (corpus / current / golden_replay.EXPECTED_RENDER).read_bytes()
    rewrites = golden_replay.update_goldens(corpus, {})
    assert [rewrite.case_id for rewrite in rewrites] == [HIGHLIGHTED_CASE]
    assert rewrites[0].found, "a rewrite carries the differences it fixed"
    assert golden_replay.replay_differences(corpus / HIGHLIGHTED_CASE, profile)[1] == []
    assert (corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes() == (
        golden_replay.FIXTURES_DIR / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER
    ).read_bytes()
    assert (corpus / current / golden_replay.EXPECTED_RENDER).read_bytes() == current_before


def _pytest_update_goldens(corpus: Path, *, ci: str | None) -> subprocess.CompletedProcess[str]:
    environ = {key: value for key, value in os.environ.items() if key != "CI"}
    if ci is not None:
        environ["CI"] = ci
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/golden/test_docx_goldens.py",
            "--update-goldens",
            "--golden-fixtures",
            str(corpus),
            "-k",
            "renders_as_its_expected_docx",
            "-n",
            "0",
            "-p",
            "no:cacheprovider",
            "-q",
        ],
        cwd=REPO_ROOT,
        env=environ,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def test_pytest_update_goldens_is_a_usage_error_that_writes_nothing_when_ci_is_true(tmp_path: Path) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    _make_stale(corpus / HIGHLIGHTED_CASE)
    before = (corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes()
    result = _pytest_update_goldens(corpus, ci="true")
    assert result.returncode == pytest.ExitCode.USAGE_ERROR, result.stdout[-2000:] + result.stderr[-2000:]
    assert "--update-goldens refuses to run with CI='true'" in result.stderr
    assert (corpus / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes() == before


def test_pytest_update_goldens_rewrites_and_prints_each_case_and_its_diff_without_text(
    tmp_path: Path,
) -> None:
    corpus = _copy_cases(tmp_path, HIGHLIGHTED_CASE)
    case_dir = corpus / HIGHLIGHTED_CASE
    _make_stale(case_dir)
    stale = extract((case_dir / golden_replay.EXPECTED_RENDER).read_bytes())
    result = _pytest_update_goldens(corpus, ci=None)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    assert f"rewrote {HIGHLIGHTED_CASE}/expected.docx" in result.stdout
    assert re.search(rf"^  {HIGHLIGHTED_CASE}: paragraph 3, run \d+ ", result.stdout, re.MULTILINE)
    assert "1 expected.docx rewritten: the coach reviews each in the pull request" in result.stdout
    assert "1 passed" in result.stdout
    leaked = any(
        len(paragraph.text) > 3 and paragraph.text in result.stdout + result.stderr
        for paragraph in (stale.paragraphs[0], stale.paragraphs[3])
    )
    assert not leaked, "the update printed the tag or the evidence"
    rewritten = extract((case_dir / golden_replay.EXPECTED_RENDER).read_bytes())
    committed = extract(
        (golden_replay.FIXTURES_DIR / HIGHLIGHTED_CASE / golden_replay.EXPECTED_RENDER).read_bytes()
    )
    assert differences(committed, rewritten) == []
