"""`scripts/measure_rebuild_scaling.py`, on synthetic stores built in a temporary directory.

The real run is the operator's, over the dev data directory (`v1-e31-t10`, Goal criterion ac1). What
it is held to here, by the PM's ruling of 2026-11-06:

* **It is read-only.** Over a store holding its aggregates, no file is added, removed or changed,
  by bytes or modification time, and the table it would have written has the store's own SHA-256:
  the rebuild it times is the one the store was built by.
* **It prints counts, seconds and shares only.** No invented word of any card, no tag, cite, path,
  school or team appears in what it prints.
* **Its component counts are the ones worked out by hand** for small dependency graphs, including a
  short body whose both-end holders are bounded as a stock phrase.
* **A new body is one first seen in its week, among the sources the directory places**
  (`v1-e31-t39`): weeks the manifests list and the directory never parsed count for nothing, and a
  week that lists every stored source again makes none of them new.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import measure_rebuild_scaling as script  # noqa: E402

SEED = 7


def tree(root: Path) -> dict[str, tuple[str, int]]:
    """Every file under `root`: its SHA-256 and modification time; directories with neither."""
    found: dict[str, tuple[str, int]] = {}
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_file():
            found[relative] = (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_mtime_ns)
        else:
            found[relative] = ("directory", 0)
    return found


@pytest.fixture
def built_store(tmp_path: Path) -> Path:
    asyncio.run(script.build_synthetic_store(tmp_path, 24, SEED, aggregates=True))
    return tmp_path


def test_real_mode_reads_the_store_and_writes_nothing(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = tree(built_store)
    assert any(name.endswith("occurrences.jsonl") for name in before)

    assert script.main(["real", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST]) == 0

    assert tree(built_store) == before
    printed = capsys.readouterr()
    result = json.loads(printed.out)
    assert result["table_equals_the_stores"] is True
    assert result["sources"] == 24
    assert result["version"] == script.SYNTHETIC_PARSER_VERSION
    assert json.loads(printed.err) == {"rebuild_seconds": result["rebuild_seconds"]}


def test_the_phases_add_up_to_the_rebuild(built_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    script.main(["real", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST])
    result = json.loads(capsys.readouterr().out)
    phases = result["phases_seconds"]
    assert set(phases) == {
        "read_documents",
        "fingerprints",
        "body_words",
        "cut_index",
        "minhash",
        "band_pairs_and_jaccard",
        "joins_of_copies",
        "cut_step",
        "finding_what_is_reached",
        "components",
        "linking",
        "writing",
        "state_read",
        "state_made",
        "state_write",
        "plan_ordering_and_rest",
    }
    assert sum(phases.values()) == pytest.approx(result["rebuild_seconds"], abs=0.1)
    assert all(seconds >= 0 for name, seconds in phases.items() if name != "plan_ordering_and_rest")
    assert phases["minhash"] > 0


def test_nothing_printed_is_a_word_of_a_card_a_path_or_a_name(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    script.main(["real", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST])
    script.main(["synthetic", "--sources", "24", "--seed", str(SEED), "--components"])
    printed = capsys.readouterr()
    text = printed.out + printed.err
    vocabulary = set(script.SyntheticCorpus(SEED).words)
    words = {word.lower() for word in re.findall(r"[A-Za-z]+", text)}
    assert not words & vocabulary
    for forbidden in ("Invented", "School", "Team", "round-", ".docx", "claim", "Quarterly", "…"):
        assert forbidden not in text


def manifests(root: Path) -> list[Path]:
    return sorted((root / "objects" / "manifests" / script.SYNTHETIC_CASELIST).glob("*.jsonl"))


def counted(root: Path, capsys: pytest.CaptureFixture[str], *options: str) -> dict[str, Any]:
    arguments = ["real", "--data-dir", str(root), "--caselist", script.SYNTHETIC_CASELIST, *options]
    assert script.main(arguments) == 0
    return json.loads(capsys.readouterr().out)


def bodies_by_hand(root: Path) -> dict[str, str]:
    """Each distinct full body's first week, from the store's own table: no code of the script's."""
    directory = root / "parsed" / script.SYNTHETIC_CASELIST / script.SYNTHETIC_PARSER_VERSION
    first: dict[str, str] = {}
    for line in (directory / "occurrences.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["completeness"] == "FULL":
            body = row["exact_fingerprint"]
            first[body] = min(first.get(body, row["snapshot"]), row["snapshot"])
    return first


def test_a_weeks_new_bodies_are_those_first_seen_in_it(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    first = Counter(bodies_by_hand(built_store).values())
    weeks = counted(built_store, capsys)["components"]["weeks"]
    assert list(weeks) == [path.stem for path in manifests(built_store)][-4:]
    assert {week: count["new_bodies"] for week, count in weeks.items()} == {
        week: first[week] for week in weeks
    }
    assert all(count["new_bodies"] > 0 for count in weeks.values())


def test_a_week_listed_and_never_parsed_is_not_the_newest_week(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The Mac's store on 2026-11-06: its manifests ran a week past its newest parsed directory, both new
    sets were that week's sources, and both counted no new body."""
    before = counted(built_store, capsys)["components"]
    newest = manifests(built_store)[-1]
    row = json.loads(newest.read_text(encoding="utf-8").splitlines()[0])
    unparsed = [{**row, "sha256": f"{number:064x}", "path": f"n/{number}.docx"} for number in range(1, 6)]
    later = newest.with_name("2026-12-29.jsonl")
    later.write_text("".join(json.dumps(one) + "\n" for one in unparsed), encoding="utf-8")

    after = counted(built_store, capsys)["components"]

    assert after["last_share"]["new_bodies"] > 0
    assert after["sources_listed_and_not_placed"] == 5
    assert before["sources_listed_and_not_placed"] == 0
    timeless = {"seconds", "sources_listed_and_not_placed"}
    assert {k: v for k, v in after.items() if k not in timeless} == {
        k: v for k, v in before.items() if k not in timeless
    }


def test_weeks_that_list_every_stored_source_again_make_none_of_them_new(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    before = counted(built_store, capsys)["components"]["weeks"]
    listed = ""
    for path in manifests(built_store):
        listed += path.read_text(encoding="utf-8")
        path.write_text(listed, encoding="utf-8")
    assert counted(built_store, capsys)["components"]["weeks"] == before


def test_from_state_places_from_the_stores_state_and_counts_the_same(
    built_store: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    # A state is used only under the markers it was made with, and the synthetic store has its own.
    monkeypatch.setattr(script, "default_ellipsis_markers", lambda: script.SYNTHETIC_MARKERS)
    full = counted(built_store, capsys)
    before = tree(built_store)
    placed = counted(built_store, capsys, "--from-state")
    assert tree(built_store) == before
    assert full["path"] == ["rebuilt in full (NO_STATE), 24 placed sources read"]
    assert placed["path"] == ["placed from the placement state, 0 of 24 placed sources read"]
    assert placed["table_equals_the_stores"] is True
    assert placed["phases_seconds"]["minhash"] == placed["phases_seconds"]["read_documents"] == 0
    assert placed["phases_seconds"]["state_read"] > 0
    for counts in (full, placed):
        del counts["components"]["seconds"]
    assert placed["components"] == full["components"]


def test_from_state_needs_no_per_source_file(
    built_store: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    """A copy whose restore stopped part-way still holds the aggregates and the state, which are enough."""
    monkeypatch.setattr(script, "default_ellipsis_markers", lambda: script.SYNTHETIC_MARKERS)
    whole = counted(built_store, capsys, "--from-state")
    directory = built_store / "parsed" / script.SYNTHETIC_CASELIST / script.SYNTHETIC_PARSER_VERSION
    shutil.rmtree(directory / "sha256")

    part = counted(built_store, capsys, "--from-state")

    assert part["path"] == ["placed from the placement state, 0 of 24 placed sources read"]
    assert part["table_equals_the_stores"] is True
    for counts in (whole, part):
        del counts["components"]["seconds"]
    assert part["components"] == whole["components"]


def test_from_state_refuses_a_state_the_rebuild_would_not_use(built_store: Path) -> None:
    # Stamped under the synthetic markers, read under the default ones: the rebuild would be a full one.
    with pytest.raises(SystemExit, match="the rebuild does not use this directory's placement state"):
        script.main(
            ["real", "--from-state", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST]
        )


def test_synthetic_mode_prints_one_line_per_size(capsys: pytest.CaptureFixture[str]) -> None:
    assert script.main(["synthetic", "--sources", "12", "24", "--seed", str(SEED)]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [json.loads(line)["sources"] for line in lines] == [12, 24]
    assert all("components" not in json.loads(line) for line in lines)


# ------------------------------------------------------------------------------------------------
# The component counts, worked out by hand
# ------------------------------------------------------------------------------------------------


def test_a_week_reaches_the_stored_components_its_new_bodies_join() -> None:
    # Stored: {a, b} joined, {c}, {e}. The new body d joins c. So the week re-clusters c and d: 2 of 5.
    edges = script.DependencyEdges(joining=frozenset({("a", "b"), ("c", "d")}), both_ends={})
    counted = script.reached(edges, {"a", "b", "c", "d", "e"}, {"d"}, bound_stock_phrases=False)
    assert counted == {
        "stored_components": 3,
        "largest_stored_components": [2, 1, 1],
        "components_reached": 1,
        "bodies_to_recluster": 2,
        "share_of_bodies_to_recluster": 0.4,
    }


def test_a_new_body_holding_both_ends_of_a_stored_short_body_reaches_it() -> None:
    # s is short; the new body n holds both its ends, and joins nothing. s's component is reached.
    edges = script.DependencyEdges(joining=frozenset({("s", "t")}), both_ends={"s": ("n",)})
    counted = script.reached(edges, {"s", "t", "n", "u"}, {"n"}, bound_stock_phrases=False)
    assert counted["components_reached"] == 1
    assert counted["bodies_to_recluster"] == 3  # n, and s with t


def test_a_stock_phrase_bound_drops_a_saturated_short_bodys_edges() -> None:
    # Ten holders, each its own component, hold both ends of the short body s: with the bound, s's
    # too-common count cannot fall to eight, so its edges go and every holder stays a component of
    # its own. Without it, s joins all ten: one component of eleven.
    holders = tuple(f"h{number:02d}" for number in range(10))
    edges = script.DependencyEdges(joining=frozenset(), both_ends={"s": holders})
    members = {"s", *holders}
    bounded = script.components(edges, members, bound_stock_phrases=True)
    every = script.components(edges, members, bound_stock_phrases=False)
    assert len({bounded.find(member) for member in members}) == 11
    assert len({every.find(member) for member in members}) == 1


def test_nine_holders_are_not_a_stock_phrase() -> None:
    # Nine components can still fall to eight clusters other than s's own, so the edges stay.
    holders = tuple(f"h{number}" for number in range(9))
    edges = script.DependencyEdges(joining=frozenset(), both_ends={"s": holders})
    members = {"s", *holders}
    bounded = script.components(edges, members, bound_stock_phrases=True)
    assert len({bounded.find(member) for member in members}) == 1


def test_the_incremental_steps_place_a_week_from_the_state_and_its_table_is_the_full_rebuilds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`v1-e31-t10`, ac3's measurement: forty sources, the last two a new week."""
    data_dir = tmp_path / "store"
    for step in ("prepare", "week", "full"):
        assert (
            script.main(
                [
                    "incremental",
                    step,
                    "--sources",
                    "40",
                    "--seed",
                    str(SEED),
                    "--new-share",
                    "0.05",
                    "--data-dir",
                    str(data_dir),
                ]
            )
            == 0
        )
    prepare, week, full = (json.loads(line) for line in capsys.readouterr().out.splitlines())

    assert prepare["path"] == ["rebuilt in full (NO_STATE), 38 placed sources read"]
    assert week["parsed_this_run"] == 2
    assert week["path"] == ["placed from the placement state, 2 of 40 placed sources read"]
    assert full["path"] == ["rebuilt in full (TURNED_OFF), 40 placed sources read"]
    assert full["table_equals_the_weeks"] is True
    assert full["state_equals_the_weeks"] is True
    assert week["distinct_full_bodies_signed"] < full["distinct_full_bodies_signed"]
    assert week["state_bytes"] > 0


def test_replay_places_the_last_weeks_from_the_state_before_each_and_writes_nothing(
    built_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """`v1-e31-t39`: 24 sources, two a week; a week's new bodies are counted by hand from the table."""
    before = tree(built_store)
    arguments = ["replay", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST]

    assert script.main([*arguments, "--weeks", "3"]) == 0

    assert tree(built_store) == before
    text = capsys.readouterr().out
    result = json.loads(text)
    first = bodies_by_hand(built_store)
    weeks = sorted(set(first.values()))[-3:]
    assert [week["until"] for week in result["weeks"]] == weeks
    assert [week["bodies_signed"] for week in result["weeks"]] == [
        sum(seen == week for seen in first.values()) for week in weeks
    ]
    assert all(
        week["path"][0].startswith("placed from the placement state, 2 of") for week in result["weeks"]
    )
    assert 0 < result["weeks"][-1]["share_of_bodies_clustered"] < 1
    assert result["whole"]["path"][0].startswith("rebuilt in full (NO_STATE)")
    assert result["whole"]["share_of_bodies_clustered"] == 1
    assert result["last_table_equals_the_wholes"] and result["last_state_equals_the_wholes"]
    assert result["whole"]["table_equals_the_stores"] and result["weeks"][-1]["table_equals_the_stores"]
    vocabulary = set(script.SyntheticCorpus(SEED).words)
    assert not {word.lower() for word in re.findall(r"[A-Za-z]+", text)} & vocabulary


def test_replay_refuses_more_weeks_than_the_store_has_before_its_first(built_store: Path) -> None:
    arguments = ["replay", "--data-dir", str(built_store), "--caselist", script.SYNTHETIC_CASELIST]

    with pytest.raises(SystemExit, match="first seen in 12 weeks"):
        script.main([*arguments, "--weeks", "12"])
