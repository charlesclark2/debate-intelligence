"""Late disclosures counted on a synthetic store (`v1-e32-t51`).

The store is planted with :class:`~debate_core.testing.landscape_store.PlantedCaselist`: an older LD topic
whose range ends on 2026-10-31, and a newer one whose range starts on 2026-11-06 with one tournament entry
(`Harbor City Classic`, spelling `harborcity`) for the snapshot of 2026-11-03, as `topics.yaml` has
Florida Blue Key. Snapshots are weekly Tuesdays: 2026-10-27, 2026-11-03, 2026-11-10. Every school,
team code, tournament, tag and heading is invented. Each expected count is written by hand from what the
test plants.
"""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.landscape_late_disclosures import (
    GroupCheck,
    LateDisclosureCount,
    LateDisclosuresCannotBeCounted,
    TopicWords,
    WordClass,
    count_late_disclosures,
)
from debate_core.application.landscape_seeding import SeedReading, read_seed_sources, read_topic_disclosures
from debate_core.application.ports.parsed_store import DocumentRecord, SourceOutcome
from debate_core.application.ports.suppression import ReasonCode, SuppressionAction, SuppressionEntry
from debate_core.domain.landscape import LateDisclosures, OtherTopicFiles, TopicMap
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.testing.fakes.suppression import InMemoryAppendOnlyRecord, empty_suppression_list
from debate_core.testing.landscape_store import PlantedCard, PlantedCaselist

CASELIST = "synthld26"
OLD = "ld-sample-old-topic"
NEW = "ld-sample-new-topic"
OCT_27, NOV_03, NOV_10 = "2026-10-27", "2026-11-03", "2026-11-10"
WORDS = TopicWords(topic=("de-extinct",), other=("space col", "coloniz"))

NEW_WORDS = (PlantedCard(("1AC", "De-extinction harms"), tag="De-extinction diverts conservation"),)
OLD_WORDS = (PlantedCard(("1AC", "Space colonization good"), tag="Colonize Mars now"),)
BOTH_WORDS = (PlantedCard(("1NC", "De-extinction"), tag="Space colonization trades off"),)
NO_WORDS = (PlantedCard(("1AC", "Framework"), tag="Util is the standard"),)


def path(school: str, code: str, side: str, tournament: str, round_number: int) -> str:
    return f"{school}/{code}/{school}-{code}-{side}-{tournament}-Round {round_number}.docx"


def topics(*, key: bool = False, check_words: bool = False, set_apart: bool = False) -> TopicMap:
    old_words = (
        {"check_words": ["space col", "coloniz"], "label": "Space colonization"} if check_words else {}
    )
    new_words = {"check_words": ["de-extinct"]} if check_words else {}
    return TopicMap.model_validate(
        {
            "schema_version": 1,
            "topics": [
                {
                    "id": OLD,
                    "event": "LD",
                    **old_words,
                    "caselists": [{"caselist": CASELIST, "from": "2026-09-01", "to": "2026-10-31"}],
                },
                {
                    "id": NEW,
                    "event": "LD",
                    **new_words,
                    "caselists": [
                        {
                            "caselist": CASELIST,
                            "from": "2026-11-06",
                            "to": "2026-12-31",
                            "late_disclosures_on_earlier_topic": key,
                        }
                    ],
                    "tournaments": [
                        {
                            "caselist": CASELIST,
                            "name": "Harbor City Classic",
                            "spellings": ["harborcity"],
                            "from": NOV_03,
                            "to": NOV_03,
                            "earlier_topic_files_set_apart": set_apart,
                        }
                    ],
                },
            ],
        }
    )


def local(data_dir: Path) -> LocalEvidence:
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
    return LocalEvidence(
        objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
    )


async def count(
    planted: PlantedCaselist,
    snapshot: str = NOV_10,
    *,
    topic_map: TopicMap | None = None,
    suppression: RecordedSuppressionList | None = None,
    version: str | None = None,
    words: TopicWords | None = WORDS,
) -> LateDisclosureCount:
    return await count_late_disclosures(
        store=LocalParsedStore(planted.data_dir),
        local=local(planted.data_dir),
        suppression=suppression or empty_suppression_list(),
        topic_map=topic_map or topics(),
        caselist=CASELIST,
        snapshot=date.fromisoformat(snapshot),
        words=words,
        version=version,
    )


def checked(counted: LateDisclosureCount) -> dict[str, GroupCheck]:
    assert counted.check is not None
    return counted.check


@pytest.fixture
def planted(tmp_path: Path) -> PlantedCaselist:
    return PlantedCaselist(tmp_path, CASELIST)


@pytest.mark.anyio
async def test_a_late_disclosure_names_a_spelling_first_seen_before_the_topics_range(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "early", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    planted.source(
        "new-a", NEW_WORDS, disclosures=[(NOV_10, path("Alder", "AbCd", "Aff", "Pinecrest Open", 1))]
    )
    planted.source(
        "new-b", NEW_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Neg", "Pinecrest Open", 1))]
    )

    counted = await count(planted)

    assert counted.topic_id == NEW
    assert counted.range_from == date(2026, 11, 6)
    assert counted.first_seen_through == date(2026, 10, 27)
    assert counted.newest_snapshot == date(2026, 11, 10)
    assert (counted.disclosures, counted.sources) == (3, 3)
    assert (counted.late_disclosures, counted.late_sources, counted.late_spellings) == (1, 1, 1)
    assert counted.late_share == pytest.approx(1 / 3)
    assert counted.late_by_first_seen == {OCT_27: 1}


@pytest.mark.anyio
async def test_a_spelling_first_seen_in_the_last_snapshot_before_the_range_is_late(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "shared", OLD_WORDS, disclosures=[(NOV_03, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source("late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "LakesideOpen", 2))])

    counted = await count(planted)

    assert counted.first_seen_through == date(2026, 11, 3)
    assert counted.late_disclosures == 1
    assert counted.late_by_first_seen == {NOV_03: 1}


@pytest.mark.anyio
async def test_the_topics_own_tournament_entry_spellings_are_not_late(planted: PlantedCaselist) -> None:
    planted.source(
        "entry", NEW_WORDS, disclosures=[(NOV_03, path("Alder", "AbCd", "Aff", "Harbor City Classic", 1))]
    )
    planted.source(
        "entry-late",
        NEW_WORDS,
        disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Harbor City Classic", 5))],
    )
    planted.source(
        "round-robin", NEW_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Aff", "Harbor City RR", 1))]
    )

    counted = await count(planted)

    assert counted.entry_spellings == ("harborcity",)
    assert counted.late_disclosures == 0
    assert counted.entry_spelling_disclosures == 2
    assert checked(counted)["tournament entry spellings"].disclosures[WordClass.TOPIC_ONLY] == 2


@pytest.mark.anyio
async def test_a_disclosure_naming_no_tournament_is_never_late(planted: PlantedCaselist) -> None:
    planted.source("early", OLD_WORDS, disclosures=[(OCT_27, "Alder/AbCd/Alder-AbCd-Round 1.docx")])
    planted.source("unnamed", OLD_WORDS, disclosures=[(NOV_10, "Brook/EfGh/Brook-EfGh-Round 2.docx")])

    counted = await count(planted)

    assert (counted.disclosures, counted.no_tournament, counted.late_disclosures) == (1, 1, 0)
    assert checked(counted)["other"].disclosures[WordClass.OTHER_ONLY] == 1


@pytest.mark.anyio
async def test_a_spelling_seen_earlier_only_in_a_suppressed_file_is_not_late(
    planted: PlantedCaselist,
) -> None:
    removed = planted.source(
        "removed", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "later", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    planted.source("kept", OLD_WORDS, disclosures=[(OCT_27, path("Cedar", "IjKl", "Aff", "Quarry Open", 1))])
    planted.source(
        "kept-late", OLD_WORDS, disclosures=[(NOV_10, path("Dune", "MnOp", "Neg", "Quarry Open", 2))]
    )
    entry = SuppressionEntry(
        action=SuppressionAction.SUPPRESS,
        sha256=removed,
        recorded_at=datetime(2026, 11, 1, tzinfo=UTC),
        reason=ReasonCode.REQUESTED_BY_TEAM,
        request_id="RM-2026-01",
    )
    record = InMemoryAppendOnlyRecord(lines=[entry.model_dump_json()])

    counted = await count(planted, suppression=RecordedSuppressionList(record))

    assert (counted.disclosures, counted.late_disclosures, counted.late_by_first_seen) == (2, 1, {OCT_27: 1})


@pytest.mark.anyio
async def test_the_topic_word_check_classes_each_group_by_its_sources_tags_and_headings(
    planted: PlantedCaselist,
) -> None:
    for name, school in (("a", "Alder"), ("b", "Brook")):
        planted.source(
            f"seen-{name}", OLD_WORDS, disclosures=[(OCT_27, path(school, "AbCd", "Aff", "Lakeside Open", 1))]
        )
    planted.source(
        "late-space", OLD_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Neg", "Lakeside Open", 3))]
    )
    planted.source(
        "late-both", BOTH_WORDS, disclosures=[(NOV_10, path("Dune", "MnOp", "Neg", "Lakeside Open", 4))]
    )
    planted.source(
        "late-unparsed",
        (),
        disclosures=[(NOV_10, path("Elm", "QrSt", "Aff", "Lakeside Open", 5))],
        outcome=SourceOutcome.FAILED,
    )
    planted.source(
        "new-twice",
        NEW_WORDS,
        disclosures=[
            (NOV_10, path("Alder", "AbCd", "Aff", "Pinecrest Open", 1)),
            (NOV_10, path("Brook", "EfGh", "Aff", "Pinecrest Open", 2)),
        ],
    )
    planted.source(
        "new-none", NO_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Neg", "Pinecrest Open", 1))]
    )

    counted = await count(planted)

    late, other = checked(counted)["late"], checked(counted)["other"]
    assert late.sources == {
        "topic words only": 0,
        "both": 1,
        "other topic words only": 1,
        "neither": 0,
        "not parsed": 1,
    }
    assert other.sources == {
        "topic words only": 1,
        "both": 0,
        "other topic words only": 0,
        "neither": 1,
        "not parsed": 0,
    }
    assert other.disclosures["topic words only"] == 2
    assert (counted.disclosures, counted.sources) == (6, 5)


@pytest.mark.anyio
async def test_a_disclosure_another_topics_entry_takes_is_off_the_topic_but_in_the_shares_whole(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "early", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    planted.source("seen", OLD_WORDS, disclosures=[(OCT_27, path("Cedar", "IjKl", "Aff", "Quarry Open", 1))])
    planted.source("taken", OLD_WORDS, disclosures=[(NOV_10, path("Dune", "MnOp", "Neg", "Quarry Open", 2))])
    with_entry = topics().model_dump(by_alias=True)
    with_entry["topics"][0]["tournaments"] = [
        {
            "caselist": CASELIST,
            "name": "Lakeside Open",
            "spellings": ["lakeside"],
            "from": date(2026, 11, 10),
            "to": date(2026, 12, 31),
        }
    ]

    counted = await count(planted, topic_map=TopicMap.model_validate(with_entry))

    assert (counted.disclosures, counted.off_topic, counted.late_disclosures) == (2, 1, 1)
    assert counted.late_share == 0.5


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("snapshot", "why"),
    [
        (NOV_03, "no topic's range covers"),
        ("2026-11-17", "holds no manifest"),
    ],
)
async def test_a_snapshot_no_range_covers_or_the_store_lacks_is_refused(
    planted: PlantedCaselist, snapshot: str, why: str
) -> None:
    planted.source(
        "entry", NEW_WORDS, disclosures=[(NOV_03, path("Alder", "AbCd", "Aff", "Harbor City Classic", 1))]
    )
    planted.source(
        "new", NEW_WORDS, disclosures=[(NOV_10, path("Alder", "AbCd", "Aff", "Pinecrest Open", 1))]
    )

    with pytest.raises(LateDisclosuresCannotBeCounted, match=why):
        await count(planted, snapshot)


@pytest.mark.anyio
async def test_a_version_the_store_lacks_is_refused(planted: PlantedCaselist) -> None:
    planted.source(
        "new", NEW_WORDS, disclosures=[(NOV_10, path("Alder", "AbCd", "Aff", "Pinecrest Open", 1))]
    )

    with pytest.raises(LateDisclosuresCannotBeCounted, match="no version"):
        await count(planted, version="2026.01.01-docx-1")


def test_the_check_needs_a_word_on_each_side() -> None:
    with pytest.raises(ValueError, match="needs a word"):
        TopicWords(topic=("de-extinct",), other=())
    with pytest.raises(ValueError, match="needs a word"):
        TopicWords(topic=("--",), other=("coloniz",))


def test_the_check_matches_words_by_letters_and_digits_without_case() -> None:
    assert WORDS.classify(["DE EXTINCTION is unethical"]) is WordClass.TOPIC_ONLY
    assert WORDS.classify(["Space-Colonization"]) is WordClass.OTHER_ONLY
    assert WORDS.classify(["Deextinction", "colonizing Mars"]) is WordClass.BOTH
    assert WORDS.classify(["Util", "Kant"]) is WordClass.NEITHER


@pytest.mark.anyio
async def test_the_json_holds_counts_and_no_tournament_school_code_path_tag_or_heading(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "seen-1", OLD_WORDS, disclosures=[(OCT_27, path("Alder Ridge", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "seen-2", OLD_WORDS, disclosures=[(OCT_27, path("Brookfield", "EfGh", "Neg", "Lakeside Open", 1))]
    )
    planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Alder Ridge", "AbCd", "Neg", "Lakeside Open", 2))]
    )
    planted.source(
        "only-one", OLD_WORDS, disclosures=[(OCT_27, path("Cedarvale", "IjKl", "Aff", "Quarry Scrimmage", 1))]
    )
    planted.source(
        "only-one-late",
        OLD_WORDS,
        disclosures=[(NOV_10, path("Cedarvale", "IjKl", "Neg", "Quarry Scrimmage", 2))],
    )

    text = json.dumps((await count(planted)).as_json()).casefold()

    for withheld in ("alder", "brookfield", "cedarvale", "abcd", "efgh", "ijkl", "round", ".docx"):
        assert withheld not in text
    for tournament in ("lakeside", "quarry", "scrimmage"):
        assert tournament not in text
    for card in OLD_WORDS:
        assert card.tag is not None and card.tag.casefold() not in text
        assert all(heading.casefold() not in text for heading in card.section_path)
    assert '"spellings": 2' in text
    assert '"share": 0.0' not in text


@pytest.mark.anyio
async def test_with_the_ranges_key_on_the_late_disclosures_are_counted_and_moved_to_the_earlier_topic(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "early", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    planted.source(
        "new", NEW_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Aff", "Pinecrest Open", 1))]
    )

    moved = await count(planted, topic_map=topics(key=True))
    counted_here = await count(planted)

    for one in (moved, counted_here):
        assert (one.disclosures, one.late_disclosures, one.off_topic) == (2, 1, 0)
        assert (one.earlier_topic_id, one.topic_id) == (OLD, NEW)
    assert (moved.moved, moved.as_json()["moved_to"]) == (True, OLD)
    assert (counted_here.moved, counted_here.as_json()["moved_to"]) == (False, None)


@pytest.mark.anyio
async def test_without_words_given_the_check_reads_each_topics_check_words(planted: PlantedCaselist) -> None:
    planted.source(
        "early", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    planted.source(
        "new", NEW_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Aff", "Pinecrest Open", 1))]
    )

    from_config = await count(planted, topic_map=topics(key=True, check_words=True), words=None)
    unchecked = await count(planted, topic_map=topics(key=True), words=None)

    assert from_config.check is not None
    assert from_config.check["late"].sources[WordClass.OTHER_ONLY] == 1
    assert from_config.check["other"].sources[WordClass.TOPIC_ONLY] == 1
    assert from_config.for_the_report() == LateDisclosures(
        snapshot=date(2026, 11, 10),
        range_from=date(2026, 11, 6),
        earlier_topic="Space colonization",
        moved=True,
        disclosures=2,
        late=1,
        late_sources=1,
        this_topic_only=0,
        earlier_topic_only=1,
    )
    assert unchecked.check is None and unchecked.as_json()["topic_word_check"] is None
    assert unchecked.for_the_report().this_topic_only is None
    assert unchecked.for_the_report().earlier_topic == OLD


@pytest.mark.anyio
async def test_a_caselist_with_no_earlier_topic_has_no_late_disclosure_count(
    planted: PlantedCaselist,
) -> None:
    planted.source(
        "one", NEW_WORDS, disclosures=[(NOV_10, path("Alder", "AbCd", "Aff", "Pinecrest Open", 1))]
    )
    only_one = TopicMap.model_validate(
        {
            "schema_version": 1,
            "topics": [
                {
                    "id": NEW,
                    "event": "LD",
                    "caselists": [{"caselist": CASELIST, "from": "2026-09-01", "to": "2026-12-31"}],
                }
            ],
        }
    )

    with pytest.raises(LateDisclosuresCannotBeCounted, match="with an earlier topic's range before it"):
        await count(planted, topic_map=only_one)


@pytest.mark.anyio
async def test_seeding_with_the_key_on_reads_no_late_disclosure_on_the_newer_topic(
    planted: PlantedCaselist,
) -> None:
    early = planted.source(
        "early", OLD_WORDS, disclosures=[(OCT_27, path("Alder", "AbCd", "Aff", "Lakeside Open", 1))]
    )
    late = planted.source(
        "late", OLD_WORDS, disclosures=[(NOV_10, path("Brook", "EfGh", "Neg", "Lakeside Open", 2))]
    )
    entry = planted.source(
        "entry", NEW_WORDS, disclosures=[(NOV_10, path("Cedar", "IjKl", "Neg", "Harbor City Classic", 3))]
    )
    new = planted.source(
        "new", NEW_WORDS, disclosures=[(NOV_10, path("Dune", "MnOp", "Aff", "Pinecrest Open", 1))]
    )

    async def sources(topic_id: str, map_: TopicMap) -> list[str]:
        reading = await read_seed_sources(
            store=LocalParsedStore(planted.data_dir),
            local=local(planted.data_dir),
            suppression=empty_suppression_list(),
            topic=map_.topic(topic_id),
            caselist=CASELIST,
            through=date(2026, 11, 10),
            topic_map=map_,
        )
        return sorted(source.sha256 for source in reading.sources)

    assert await sources(NEW, topics(key=True)) == sorted([entry, new])
    assert await sources(OLD, topics(key=True)) == sorted([early, late])
    assert await sources(NEW, topics()) == sorted([late, entry, new])
    assert await sources(OLD, topics()) == [early]


# ------------------------------------------------------------------------------------------------
# Files on the earlier topic from an entry's tournament are set apart (`v1-e32-t67`)
# ------------------------------------------------------------------------------------------------


def plant_a_tournament_on_two_topics(planted: PlantedCaselist) -> dict[str, str]:
    """Harbor City Classic, the entry's tournament, with files on either topic, on both and on neither."""
    harbor, lakeside = "Harbor City Classic", "Lakeside Open"
    files = {
        "varsity": (NEW_WORDS, NOV_03, "Alder", harbor),
        "novice": (OLD_WORDS, NOV_03, "Brook", harbor),
        "both": (BOTH_WORDS, NOV_03, "Cedar", harbor),
        "neither": (NO_WORDS, NOV_03, "Dune", harbor),
        "elsewhere": (OLD_WORDS, NOV_03, "Fern", lakeside),
        "novice-late": (OLD_WORDS, NOV_10, "Elm", "2026 Harbor City"),
        "other-tournament": (OLD_WORDS, NOV_10, "Grove", "Pinecrest Open"),
    }
    return {
        name: planted.source(name, cards, disclosures=[(day, path(school, "AbCd", "Aff", tournament, 1))])
        for name, (cards, day, school, tournament) in files.items()
    }


async def read_new_topic(planted: PlantedCaselist, map_: TopicMap, through: str) -> SeedReading:
    return await read_seed_sources(
        store=LocalParsedStore(planted.data_dir),
        local=local(planted.data_dir),
        suppression=empty_suppression_list(),
        topic=map_.topic(NEW),
        caselist=CASELIST,
        through=date.fromisoformat(through),
        topic_map=map_,
    )


@pytest.mark.anyio
async def test_a_keyed_entrys_file_holding_only_the_earlier_topics_words_is_set_apart_that_week_and_later(
    planted: PlantedCaselist,
) -> None:
    files = plant_a_tournament_on_two_topics(planted)
    keyed = topics(check_words=True, set_apart=True)

    first = await read_new_topic(planted, keyed, NOV_03)
    later = await read_new_topic(planted, keyed, NOV_10)

    stay = [files["varsity"], files["both"], files["neither"]]
    assert sorted(one.sha256 for one in first.sources) == sorted(stay)
    assert sorted(one.source_sha256 for one in first.disclosures) == sorted(stay)
    assert first.other_topic_files == OtherTopicFiles(
        other_topic="Space colonization", files=4, set_apart=1, both_topics=1, neither_topic=1
    )
    (week,) = first.tournament_entry_snapshots
    assert (week.disclosures_on_topic, week.disclosures, week.names_withheld) == (3, 5, True)

    assert sorted(one.sha256 for one in later.sources) == sorted([*stay, files["other-tournament"]])
    assert sorted(one.source_sha256 for one in later.disclosures) == sorted(
        [*stay, files["other-tournament"]]
    )
    assert later.other_topic_files is not None
    assert (later.other_topic_files.files, later.other_topic_files.set_apart) == (5, 2)


@pytest.mark.anyio
@pytest.mark.parametrize("through", [NOV_03, NOV_10])
async def test_a_landscape_copy_scans_against_the_disclosures_the_report_was_made_from(
    planted: PlantedCaselist, through: str
) -> None:
    """`v1-e32-t72`: a wider set could stop the copy on a hit the publish never found."""
    plant_a_tournament_on_two_topics(planted)
    planted.source(
        "unparsed",
        (),
        disclosures=[(NOV_03, path("Heath", "AbCd", "Aff", "Harbor City Classic", 2))],
        outcome=SourceOutcome.FAILED,
    )
    keyed = topics(check_words=True, set_apart=True)
    report = await read_new_topic(planted, keyed, through)
    store = LocalParsedStore(planted.data_dir)
    entries = await store.read_entries(CASELIST, report.version)
    asked: list[str] = []

    async def document(sha256: str) -> DocumentRecord | None:
        asked.append(sha256)
        return await store.read_document(CASELIST, report.version, sha256)

    found = await read_topic_disclosures(
        local=local(planted.data_dir),
        suppression=empty_suppression_list(),
        topic=keyed.topic(NEW),
        caselist=CASELIST,
        through=date.fromisoformat(through),
        topic_map=keyed,
        parsed={entry.source_sha256 for entry in entries if entry.outcome is SourceOutcome.PARSED},
        document=document,
    )

    assert found == report.disclosures
    assert report.other_topic_files is not None
    assert len(asked) == report.other_topic_files.files, "only the files whose words decide are read"


@pytest.mark.anyio
async def test_an_entry_without_the_key_sets_no_file_apart(planted: PlantedCaselist) -> None:
    files = plant_a_tournament_on_two_topics(planted)

    reading = await read_new_topic(planted, topics(check_words=True), NOV_10)

    assert {one.sha256 for one in reading.sources} == set(files.values()) - {files["elsewhere"]}
    assert reading.other_topic_files is None
    (week,) = reading.tournament_entry_snapshots
    assert week.names_withheld is False and "names_withheld" not in week.model_dump()
