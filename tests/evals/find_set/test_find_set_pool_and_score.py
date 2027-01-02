"""The find test set's replay, pool, page, grades and score, on an invented set (v1-e43-t01)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

import pytest
from tests.evals.find_set import pool as pools
from tests.evals.find_set.grades import READS_FILE, import_grades, latest_grades
from tests.evals.find_set.grading_page import GRADES, QUESTION, page_for
from tests.evals.find_set.invented_set import saved_search
from tests.evals.find_set.pool import add_rows, make_pool, row_id
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.saved_search import Rankings, SavedSearch, Version, ranking_config, replayed
from tests.evals.find_set.score import report_lines, score_sentence, smallest_difference, summed
from tests.evals.find_set.stopping import Stop

SECRET: Final = b"s" * 32
CONFIG: Final = ranking_config(Path(__file__).resolve().parents[3])[0]


def replays(*numbers: int) -> list[tuple[SavedSearch, Rankings]]:
    return [(saved, replayed(saved, CONFIG)) for saved in map(saved_search, numbers)]


def keys(pool: dict[str, Any], number: int, group: str) -> set[str]:
    return {row["key"] for row in pool["rows"] if (row["number"], row["group"]) == (number, group)}


def test_the_completed_replay_has_the_answers_of_the_calls_asked_again() -> None:
    saved = saved_search(1)

    ran, completed = (replayed(saved, CONFIG, version) for version in (Version.AS_IT_RAN, Version.COMPLETED))

    assert (len(ran.articles), len(completed.articles)) == (30, 35)
    assert len(ran.firsts) == 1 and len(completed.firsts) == 2
    assert completed == replayed(saved, CONFIG), "a second replay gives the same orders"


def test_the_pool_is_two_rounds_and_a_doubtful_sentence_starts_with_todays_ten() -> None:
    """Sentence 1 is ordinary, 4 is doubtful, 11 is Policy: the events take turns."""
    searches = replays(1, 4, 11)
    pool = make_pool(searches, frozenset({4}), SECRET)
    ranked = searches[0][1]
    first = {*ranked.today[:10], *ranked.providers[:5], *ranked.sentence[:5], *ranked.firsts}

    assert first - set(ranked.today), "another way's row from outside today's twenty is in the pool too"
    assert (keys(pool, 1, "one"), keys(pool, 1, "two")) == (first, set(ranked.today) - first)
    doubtful = searches[1][1]
    assert keys(pool, 4, "one") == set(doubtful.today[:10])
    others = {*doubtful.today, *doubtful.providers[:5], *doubtful.sentence[:5], *doubtful.firsts}
    assert keys(pool, 4, "rest") == others - set(doubtful.today[:10])
    assert [number == 11 for number in pool["order"]] == [False, True, False]


def test_round_two_is_cut_from_rank_twenty_upwards_and_the_pool_never_passes_its_most(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    whole = make_pool(replays(1, 2), frozenset(), SECRET)
    monkeypatch.setattr(pools, "MOST_ROWS", len(whole["rows"]) - 3)

    cut = make_pool(replays(1, 2), frozenset(), SECRET)

    assert (len(cut["rows"]), cut["left_out"]) == (len(whole["rows"]) - 3, 3)
    gone = {row["id"] for row in whole["rows"]} - {row["id"] for row in cut["rows"]}
    second = sorted((row for row in whole["rows"] if row["group"] == "two"), key=lambda row: row["place"])
    assert sorted(row["place"] for row in whole["rows"] if row["id"] in gone) == [
        row["place"] for row in second[-3:]
    ]
    monkeypatch.setattr(pools, "MOST_ROWS", 5)
    with pytest.raises(Stop, match="round one alone"):
        make_pool(replays(1, 2), frozenset(), SECRET)


def test_the_page_holds_no_rank_source_or_link_and_a_later_sitting_only_what_nobody_graded() -> None:
    """The coach approved the question and the four lines on 2026-12-29, word for word."""
    searches = replays(1, 4)
    pool = make_pool(searches, frozenset({4}), SECRET)
    _, page = page_for(pool, graded={}, typed={})

    given = page.partition('id="data">')[2].partition("</script>")[0]
    assert {name for one in json.loads(given)["sentences"] for name in one} == {
        "n", "text", "one", "two", "rest", "type",
    }  # fmt: skip
    assert {name for one in json.loads(given)["sentences"] for row in one["one"] for name in row} == {
        "id", "title", "outlet", "date", "snippet",
    }  # fmt: skip
    assert [name for _, name in json.loads(given)["types"]] == [
        "Uniqueness", "Link", "Internal link", "Impact", "Answers", "Kritik", "None of these",
    ]  # fmt: skip
    assert "zqlink" not in page
    assert QUESTION == "From what you see here, would you open this to cut a card for this sentence?"
    assert GRADES == {
        3: "I'd open this first. It looks like it says just what the sentence says",
        2: "I'd open it. It probably supports the sentence, or a good part of it",
        1: "Right subject, but I don't expect a card for this sentence from it",
        0: "No use for this sentence: another subject, or it argues the other side",
    }

    held = {row["key"] for row in pool["rows"]}
    new = [key for key in searches[0][1].providers if key not in held][:2]
    more = add_rows(pool, {1: searches[0]}, [(1, new[0]), (1, new[1]), (1, searches[0][1].today[0])], SECRET)
    _, later = page_for(more, graded={row_id(SECRET, 1, new[0]): 2}, typed={"1": "link"})

    shown = json.loads(later.partition('id="data">')[2].partition("</script>")[0])
    [sentence] = shown["sentences"]
    assert [row["id"] for row in sentence["one"]] == [row_id(SECRET, 1, new[1])]
    assert (sentence["two"], sentence["rest"], sentence["type"]) == ([], [], False)


def test_recall_and_ndcg_by_hand() -> None:
    """Written by hand. Graded 3, 2, 2 and 0; the order puts the 2 first, an ungraded row second, the 3
    third, and one 2 nowhere. DCG = 3/log2(2) + 0 + 7/log2(4) = 6.5; the best order is 7 + 3/log2(3) +
    3/log2(4) = 10.39279; so 0.62543. Two of the three relevant rows are in the top 20."""
    grades = {"a": 3, "b": 2, "c": 2, "d": 0}
    score = score_sentence(["b", "new", "a", "d"], grades)

    assert score is not None
    assert (score.recall, score.ndcg) == (pytest.approx(2 / 3), pytest.approx(0.62543, abs=1e-5))
    assert (score.ungraded_top_10, score.ungraded_top_20) == (1, 1)
    assert score_sentence(["a"], {"a": 1}) is None, "a sentence with no 2 or 3 has nothing to find"

    rows = summed({1: score, 4: None, 11: None}, {1: "LD", 4: "LD", 11: "POLICY"})
    assert [(row["event"], row["scored"], row["nothing_to_find"]) for row in rows] == [
        ("LD", 1, 1),
        ("POLICY", 0, 1),
        ("all", 1, 2),
    ]
    text = "\n".join(report_lines("tuning", "completed", rows))
    assert "0.625 (shows nothing alone, lower bound: 1 ungraded)" in text
    assert "| Policy | 0 | 1 | none scored | none scored |" in text
    assert "no finds run yet" in text
    assert smallest_difference(11, 0.17) == pytest.approx(2.228 * 0.17 / 11**0.5)


def test_a_grade_changed_after_a_score_was_read_needs_a_reason_and_keeps_both_versions(
    tmp_path: Path,
) -> None:
    folder = PrivateFolder(tmp_path / "set")
    pool = make_pool(replays(1), frozenset(), SECRET)
    first, second, *_ = [row["id"] for row in pool["rows"]]
    folder.write_json("pages.json", ["p"])

    def bring(grades: dict[str, Any], *, reason: str | None = None, page: str = "p") -> tuple[int, int]:
        saved = {"format": "find-grades/1", "page": page, "grades": grades, "card_types": {"1": "link"}}
        version, changed = import_grades(folder, json.dumps(saved).encode(), pool, reason=reason, at="now")
        return version.version, changed

    with pytest.raises(Stop, match="another page"):
        bring({first: 3}, page="made-up")
    with pytest.raises(Stop, match="not 0, 1, 2 or 3"):
        bring({first: 4})
    assert bring({first: 3}) == (1, 0)
    assert bring({first: 3}) == (1, 0), "the same file twice adds no version"
    kept = latest_grades(folder)
    assert kept is not None
    folder.write_json(READS_FILE, [{"digest": kept.digest}])
    assert bring({second: 1}) == (2, 0), "a second sitting adds rows, with no reason asked"
    kept = latest_grades(folder)
    assert kept is not None and kept.grades == {first: 3, second: 1}
    folder.write_json(READS_FILE, [{"digest": kept.digest}])
    with pytest.raises(Stop, match="1 grades changed after a score was read"):
        bring({first: 0})
    assert bring({first: 0}, reason="pressed the wrong key") == (3, 1)
    assert folder.read_json("grades/version-2.json")["grades"][first] == 3
    assert folder.read_json("grades/version-3.json")["reason"] == "pressed the wrong key"
