<!-- docs-index: The student search pilot's SQLite FTS5 index: its schema, manifest and pointer, and the record of each full-store build -->
# The search pilot's index

What `debate-research tub index build` writes, column by column, and what `tub index publish` puts in
the bucket. This is the contract the pilot's function (`v1-e39-t03`, `v1-e39-t06`) and the weekly
refresh (`v1-e39-t09`) read the index by. Decision:
[ADR-0019](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md) (c). Spec:
[`v1-e39-t02`](../../plan_specs/v1/e39-evidence-search-pilot/t02-search-index-build.yaml). How to
build and publish one: [docs/guides/search-index.md](../guides/search-index.md).

## One build's files

```
<data_dir>/tub-index/<index id>/search-index.sqlite             the index, or its search half: SQLite 3, FTS5
<data_dir>/tub-index/<index id>/search-index.sqlite.zst         the same file as one zstd frame: what is published
<data_dir>/tub-index/<index id>/search-index-cards.sqlite       format 5's card half
<data_dir>/tub-index/<index id>/search-index-cards.sqlite.zst   the card half as one zstd frame
<data_dir>/tub-index/<index id>/manifest.json                   what the build is and was built from
```

An index of format 4 or earlier is one SQLite file and its object; from format 5 it is two
([below](#format-5-two-halves)). The **index id** is the first 16 hex characters of the SQLite file's
sha256, the search half's from format 5, which records the card half's sha256. The same store gives
the same bytes, built by the same SQLite and zstd library, so a rebuild of an unchanged store has the same
id. Published, the zstd object and the manifest go to
`reports/tub/search/<index id>/` and the pointer to `reports/tub/search/current.json`, last. A
rebuild with the published id writes only `reports/tub/search/<index id>/checked-against.json`, what it
was checked against, and leaves the object, the manifest and the pointer (`v1-e39-t19`)
([store layout](../architecture/evidence-store-layout.md#reportstubsearch-the-student-search-pilots-index)).

## What goes in

One **document** per card cluster with a surviving occurrence, under the running
`card-fingerprint-v4`. A cluster is one cluster id in one store (a caselist slug, or `openev`), read
from the occurrence table of the newest generation of the running parser version's directory. A
per-source file that no occurrence row names is never read. The suppression list applies: an
occurrence it stops is left out, and so is a caselist occurrence a path hold covers; a cluster left
with none is left out.

Each document's **representative** is the first of its surviving occurrences in this order, over
stored fields alone:

1. FULL, then ABBREVIATED, then CITE_ONLY;
2. attributed before unattributed: a caselist occurrence whose disclosure is on record, a camp
   occurrence whose release record is;
3. the latest last snapshot (a camp release by its year, then its name);
4. the smallest occurrence key: source sha256, first element index, disclosure digest, release.

The representative's tag, cite, text and formatting are the document's. They come from its source's
document record (`DocumentRecord.to_parsed_document`); the occurrence table carries no tag or cite.

### Only real cards

A cluster whose representative is no card is left out, with all its occurrences (`v1-e39-t12`, PM
ruling 2026-10-22, rule C). Both thresholds are one constant, `CARD_ONLY_RULE` in
`debate_core.application.search_index_build`:

| A representative is no card when | Reason recorded |
|---|---|
| Its completeness is CITE_ONLY: a tag and a cite with no evidence text | `cite_only` |
| Its full cite is empty or only whitespace, and its evidence text has fewer than **25** words, counted as whitespace-separated words (`str.split()`) | `no_cite_few_words` |

It is judged on the representative alone. For CITE_ONLY that is every member of the cluster, since
completeness leads the order above. For a card with no cite, another member may have one; reading
every member's card would change the representative order, so they are not read. The parser, the
parsed store and every fingerprint are untouched: this is the build's rule, and a rebuild with
another rule needs no re-parse.

The counts that led to it, over the dev index `767b9c7c056b80cb` (52,059 documents, 2026-10-22), are
in the [`v1-e39-t12` session report](../session-reports/v1-e39-t12-card-only-results.md#the-counts):
1,291 CITE_ONLY and 334 with no cite and under 25 words, 1,625 in all, at most 3.86% of a caselist.

**Where the count is.** What a build left out, by store and reason, is in its result:
`tub index build`'s table caption (`N left out as no card (A cite only, B with no cite and under
25 words)`) and its `--json` `data.not_cards_by_store`, and, for a weekly run that built, the stage's
reason and the run summary's `search_index.not_cards_by_store`. It is **not** in the manifest: the
deployed function reads the manifest with `extra="forbid"`, so a new field would make it refuse the
index (PM ruling 2026-10-22). A run that kept an index already built records `null`, and a weekly run
that finds the stores unchanged keeps the newest index whatever rule built it.

**What the second read costs.** The rule needs the card, which only the document record holds, so the
build reads the representatives' sources twice: once to judge each card, then to write the documents
kept, numbered among themselves. Timed read-only on the operator's Mac on 2026-10-22, one pass took
4.4 s for `openev` (5,846 documents, 95 sources) and 24.3 s for `hspf26` (11,393 documents, 2,133
sources), about 2.1 ms a document, so roughly 100 s more for the whole dev store's 52,059. The full
build is not re-timed here.

## Format 5: two halves

`v1-e39-t35`, the PM's rulings Q1 and Q2 of 2026-12-21, to keep the first search after a cold start
under 8 s through the season ([ADR-0019](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md)
(c) 7). The rows are format 4's; how they are laid out is not. **Nothing a student sees changes**: on
dev's index of 2026-12-16, 798 searches, 81,944 cards and 678,171 occurrences answer the same from both
formats, every row and snippet in order, and `scripts/search_index_format_five_proof.py` repeats that
check on any index of format 1 to 4
([the runbook](../runbooks/evidence-search.md#moving-the-index-to-format-5)).

**The search half**, `search-index.sqlite`, `PRAGMA application_id` `TUBS`, `user_version` 5, is what a
search reads, and the only file a first search waits for:

| Table | What changes from format 4 |
|---|---|
| `index_info` | A third key, `card_sqlite_sha256`: the card half's sha256, so the search half, whose sha256 makes the index id, names its card half. The reader attaches no card half with another digest |
| `documents` | Keeps `doc_id`, `caselist`, `cluster_id`, `event`, `camp`, `tag`, `short_cite`, `text`, `sides`, `first_seen` and the three counts. `text` is a blob: the text as UTF-8 in one zstd frame at level 9, with no checksum of its own (the object's covers it). `cite`, `read_aloud`, `completeness`, `formatting_spans`, `font_size_spans` and `last_seen` move to the card half, or, `read_aloud`, are stored nowhere |
| `sources` | New. `source_id`, then what occurrences share, once: `source_sha256`, `disclosure`, `caselist`, `snapshot`, `last_snapshot`, `attributed`, and the ten provenance columns, `side` to `openev_id`. A source file is one row; a camp file in two releases, or a disclosure listed again in other weeks, is a row for each. The provenance columns hold what the occurrences that keep provenance hold; the writer refuses rows that disagree |
| `occurrences` | `doc_id`, `ordinal`, `source_id`, `first_element_index`, `last_element_index`, `completeness` and `provenance`, `WITHOUT ROWID`. An occurrence with `provenance` 0 reads its source's provenance columns as null, as format 4 stored them. No index on a source's digest: nothing looked one up |
| `search` | The same four columns, tokenizer and ranking, over the view `search_content`, which gives the tag and the decompressed text and leaves `cite` and `read_aloud` empty. The FTS5 index still holds their words, written from the build's rows, so a search matches and ranks them as format 4's does; a snippet reads only the text |

The view calls `search_index_text`, a function the reader registers on its connection, so the search
half opened by the `sqlite3` shell can be read table by table, but not searched.

**The card half**, `search-index-cards.sqlite`, `PRAGMA application_id` `TUBC`, so no reader opens it as
an index, holds what only a card page, Copy card or a download reads: `index_info` (the format version
and the SQLite ceiling), and `card_documents`, one row per document by `doc_id`: `cite`,
`completeness`, `formatting_spans`, `font_size_spans` (format 4's JSON) and `last_seen`.
`formatting_spans` is the spans in a compact form, then one zstd frame: each span is its emphasis's
letter (`U` underline, `E` emphasis, `C` cite, `T` undertag, `A` analytic, `H` highlight, `B` bold, `S`
shrunk, `G` heading), its start as a step from the start before it, a comma and its length, and after
a highlight's, a comma and its colour, joined by `;`:
`[["UNDERLINE",0,15],["HIGHLIGHT",9,22,"cyan"]]` is `U0,15;H9,13,cyan`. The read-aloud text is
`read_aloud_text(text, spans)`, recomputed by the card page; the writer refuses a document whose
read-aloud text is not what that gives.

**Published,** each half is its own zstd object at level 9 with its checksum, the search half's first.
The manifest's `card_file` and `card_object`, and the pointer's three `card_` fields, name the card half;
both are absent before format 5. The function fetches the card half at an environment's first card
page, copy or download, and refuses that request, never a search, when it cannot
([ADR-0019](../adr/0019-student-search-pilot-stack-sign-in-and-hosting.md) (c) 3).

**Sizes, on dev's index of 2026-12-16** (1,349,345,280 SQLite bytes and 411,339,470 zstd bytes as
format 4), measured on 2026-12-22 by building format 5 from it with
[`scripts/search_index_format_five_proof.py`](../../scripts/search_index_format_five_proof.py):

| File | SQLite bytes | zstd bytes |
|---|---:|---:|
| Search half | 528,052,224 | 360,643,953 |
| Card half | 107,184,128 | 49,848,714 |
| Both | 635,236,352 | 410,492,667 |

The SQLite of both together is 47% of format 4's; the objects together are about format 4's, because
compressed rows do not compress again. A first search decodes and writes the search half alone, so its
load follows the search half's SQLite bytes, not the object's: about 5.0 s with the cold start by
`v1-e39-t33`'s estimate, against format 4's estimated 7.6 s. The same run answered all 798 searches,
81,944 cards and 678,171 occurrences exactly as the published file does.

## The schema, format version 4

Formats 1 to 4 are one file in this schema. Format 5's two halves are [above](#format-5-two-halves).

`PRAGMA user_version` is the format version, and `PRAGMA application_id` is `0x54554253`
(`TUBS`). **Format 4** (`v1-e39-t33`) has format 3's schema unchanged: it differs in the object the
file is published as, zstd at level 9 where formats 1 to 3 are gzip at level 6
([why](#format-4-the-measurement-before-it)). **Format 3** (`v1-e39-t16`) differs from format 2 in one thing: `occurrences` has an
`openev_id` column, the OpenEv id of a camp occurrence's file, which a camp card's page links to and
no full-text table holds ([below](#a-camp-files-openev-id-format-3)). **Format 2** (`v1-e39-t13`)
differs from format 1 in one thing: the `search` table's
tokenizer puts FTS5's `porter` stemmer in front of `unicode61`, so `grow`, `grows` and `growing` are
one token. Every other table, column and pragma is format 1's. A format 2 file is about 1.3% smaller
than the format 1 file of the same rows, because stemming leaves fewer distinct tokens
([format 2's measurement](#format-2-the-measurement-before-it)). The file uses no SQLite or FTS5 feature newer than **3.40.0**, the version the function's
Lambda image runs. Its journal mode is the rollback journal, never WAL. The writer builds it with no
journal and finishes with `VACUUM`, so it has no free pages.

### `index_info`

| Column | |
|---|---|
| `key` | `format_version`, `sqlite_feature_ceiling` |
| `value` | `3`, `3.40.0` |

### `documents`: one row per cluster

| Column | Type | Searchable | What it holds |
|---|---|---|---|
| `doc_id` | integer key | | The document's rank in (caselist, cluster id) order among the documents kept, from 1 |
| `caselist` | text | | Caselist slug, or `openev` |
| `cluster_id` | text | | The cluster id under `card-fingerprint-v4`. Unique with `caselist` |
| `event` | text | | `LD`, `POLICY` or `PF`: from the caselist slug, or the camp release |
| `camp` | text | | The camp, for an `openev` document; null otherwise |
| `tag` | text | **yes** | The representative's tag, exactly as written; null when the card has none |
| `cite` | text | **yes** | Its full cite, exactly as written, except for a cutter mark (`//JD`) at its end, which is removed |
| `short_cite` | text | | Its short cite (`Okonkwo 26`); null when unreadable |
| `read_aloud` | text | **yes** | The underlined or highlighted stretches of its evidence text, in order, joined by a space: `read_aloud_text(text, decode_formatting_spans(formatting_spans))` gives it again |
| `text` | text | **yes** | Its evidence text, exactly as written; empty for CITE_ONLY |
| `completeness` | text | | `FULL`, `ABBREVIATED` or `CITE_ONLY` |
| `formatting_spans` | text | | Its formatting spans in the parser's order, as compact JSON: `[emphasis, start, end]`, with the colour after a highlight's, as in `[["UNDERLINE",0,15],["HIGHLIGHT",9,22,"cyan"]]`. Offsets index into `text`, start inclusive, end exclusive. The parser's `rule_id` and `match_source` are not stored. `decode_formatting_spans` in `debate_core.domain.search_index` reads it back |
| `font_size_spans` | text | | Its font-size spans, as compact JSON `[start, end, half_points]`; `decode_font_size_spans` reads it back |
| `sides` | text | | JSON array of the sides its occurrences were disclosed on, sorted, `UNKNOWN` left out |
| `first_seen` | text | | Earliest first snapshot of its occurrences, `YYYY-MM-DD`; null for `openev` |
| `last_seen` | text | | Latest last snapshot of its occurrences; null for `openev` |
| `file_count` | integer | | Distinct sources among its occurrences |
| `team_count` | integer | | Distinct school and team code pairs among its occurrences' disclosures on record |
| `occurrence_count` | integer | | Its surviving occurrences |

### `occurrences`: every surviving occurrence, never searchable

Keyed on `(doc_id, ordinal)`; `ordinal` 0 is the representative, and the rest follow the order above.
Every occurrence keeps its `source_sha256` and `disclosure` digest, so the function can hide one a
newer suppression list stops (`v1-e39-t07`). Only the first `provenance_limit` keep who disclosed it
(`provenance` = 1); the rest have every provenance column null. Indexed by `source_sha256`.

| Column | What it holds |
|---|---|
| `doc_id`, `ordinal` | Which document, and where in the order |
| `caselist` | Caselist slug, or `openev` |
| `source_sha256` | The source the card was read from |
| `disclosure` | Digest of `<caselist>/<path>`; null for a camp file |
| `first_element_index`, `last_element_index` | Where the card is in its source |
| `snapshot`, `last_snapshot` | First and latest snapshot listing it; a release for a camp file |
| `completeness` | As parsed |
| `attributed` | 1 when its disclosure, or for a camp file its release record, is on record |
| `provenance` | 1 when the provenance columns below are kept |
| `side`, `school`, `team_code`, `tournament`, `round` | As disclosed, for a caselist occurrence with a disclosure on record |
| `camp`, `camp_year`, `camp_event`, `camp_file_title` | The camp release, for a camp occurrence; the title only with its release record |
| `openev_id` | Since format 3: the OpenEv id of a camp occurrence's file, as its release manifest records it; null for a caselist occurrence, and for a camp file whose manifest row carries no id |

### A camp file's OpenEv id (format 3)

The build reads each camp release's manifest, `manifests/openev/<year>-<event>.jsonl` in this
machine's evidence store (the cloud run restores every manifest from its run-state bundle before
it builds), and gives a camp occurrence the `openev_id` of the stored member row whose `sha256` is
its source. The id is on a row since `v1-e30-t14`: the pull writes it, and so does a hand import of
a file named `openev-<id>-...`. A file at two paths of one release has the smaller of its ids, the
first upload of those bytes. A row from before `v1-e30-t14`, a row with a null id, a release with no
manifest and a caselist occurrence give null. A manifest the importer did not write stops the
build (`SEARCH_INDEX_STORE_NOT_READY`, naming its key and line, never the line), rather than being
read as no ids. Like the camp release's other columns, the id is kept only with the provenance, for
the first `provenance_limit` occurrences.

The card page does not read this value since `v1-e39-t28`: the address `v1-e39-t16` built from it,
`https://opencaselist.com/openev/<id>`, is OpenEv's page for a year, not the file's (the operator's
check of 2026-10-31). It is kept for a later per-file link, which would need the file's path as well.
[The camp card's link](#the-camp-cards-link-to-openev) is built from the camp and year instead.

**How many have one, 2026-10-31.** Counted on the operator's Mac, read-only, counts only. The
`openev` store (`2026.10.20-docx-6`) holds 102 camp files with cards, all in `2026-policy`, from the
`v1-e30-t06` hand import of 2026-09-26. None of their 106 manifest rows has an `openev_id` key, since
they were written before `v1-e30-t14`. None is named `openev-<id>-...`, so `caselist
reimport-openev-metadata` would give them no id either, and the delivery record and the sync's run
records name no id for any of them. The `2026-ld` release's 2 rows were pulled on 2026-10-14 and are
named `openev-<id>-...`, so a re-import would give them ids, but both parsed `UNSUPPORTED`, with no
card. So **0 of the 102** camp files with cards get an id without a re-parse, and none gets one by any
other means the repository has. A camp file the pull imports from now on carries one. The cloud run's
store was seeded from this Mac at the cutover (2026-10-26) and was not counted here: that would be a
read of the bucket.

### The camp card's link to OpenEv

Since `v1-e39-t28` a camp card's page links to its camp's page on OpenEv,
`https://opencaselist.com/openev/<year>/<word>`, which lists each of the camp's files with its download
and sends a reader who is not signed in to openCaselist's sign-in page. The label, *Find on OpenEv*
with the camp and year, says it opens the camp's page, not the file. It is built by
`debate_core.domain.search_source_links` from the representative occurrence's `camp` and `camp_year`,
which every format holds, and from nothing else: never the title, the event, `openev_id` or the
request.

* **The word is the alias table's, not the stored camp.** `camp` is the importer's canonical name from
  `camp_aliases.yaml`, which is not OpenEv's own word for most camps. The table's `openev` section maps
  a canonical camp to OpenEv's word, filled only for camps whose page the operator has opened and seen
  list the camp's files. A camp with no word has no link, and so has `UNKNOWN`, whatever the table
  says. A camp whose canonical name gathers spellings OpenEv files as two camps is given no word,
  and so is a bare name that may be any of several: `Michigan`, since `v1-e30-t32` files OpenEv's
  three Michigan camps apart. Since `v1-e30-t31` a row the pull writes also keeps the listing's own
  word, `openev_camp_word` ([the camp release manifest](openev-release-manifest.md)). The index does
  not read it yet.
* **The year** links from 2013, the oldest year on OpenEv's sidebar, to the current season plus one
  (`debate_core.domain.season`: a season starts on 1 August, and a topic year's camp files arrive in
  June and July). An occurrence past the provenance limit has no camp, so no link.
* A disclosed card is unchanged, and the results page shows no link.

**The count, 2026-10-31.** Counted on the operator's Mac, read-only, counts only. The `openev` store's
102 camp files with cards, all `2026-policy`, are stored under 15 camp values. 14 are canonical names
from the table and the 15th is `UNKNOWN`. 12 are one word of letters and digits besides `UNKNOWN`.
Of the three camp pages the operator confirmed, only UTNIF's word is a stored value. With the table's
words as committed (UTNIF's alone), **2 of the 102** files link. The same 15 values are in all four
local indexes (formats 1 and 2).

**Michigan's three camps, 2026-11-01 (`v1-e30-t32`).** The table merged `Michigan7`, `Michigan
Classic`, `MNDI` and `Michigan National Debate Institute` into one camp, `Michigan`, which OpenEv files
as three: `MNDI`, `UM7` and `UMC`. It now files them as `MNDI`, `Michigan7` and `Michigan Classic`, each
with its word, and a bare `Michigan` stays `Michigan`, with no word. Counted on the operator's Mac,
read-only, counts only: 40 of the 102 stored camp files were `Michigan`, all `2026-policy`, each with one
manifest path and no camp folder, all in the release's `<title> - <camp> <year> <initials>` shape. 5 name
`Michigan Classic`, 1 names `MNDI`, and 34 name only a bare `Michigan`: none names `Michigan7`,
`Michigan 7`, the long MNDI name, `UM7` or `UMC`. Re-derived with the new table, the 40 become 34
`Michigan`, 5 `Michigan Classic` and 1 `MNDI`: 6 rows change camp and none its title. So **6** of
Michigan's 40 can link; the 34 bare names say nothing that tells the three camps apart.

Each place that holds a camp file's camp learns the new one this way. None needs a parser or
fingerprint version bump: the camp is in no fingerprint and in no parse's skip key, so no file is
parsed again for it.

| Where | How it learns the new camp |
|---|---|
| `caselist_camp_files` and the release manifest's rows | `caselist reimport-openev-metadata`, from the recorded paths: no download, no blob read |
| The parsed occurrence rows' `camp` | The next `caselist parse --caselist openev`, even one with nothing to parse: every run rebuilds the occurrence rows from the manifests' camps |
| The search index's `camp` column | The next index build: it takes an occurrence's camp from the row, and the rebuilt rows change the store's digest the index stage compares |
| A built file's sidecar | A file built after the rebuild; one built before keeps the camp it was built with |

The per-source parsed documents keep the camp they were parsed with, in each card's provenance, until a
`caselist parse --reparse`. Nothing that shows a camp card's camp reads them: the index, the built files
and the card page take it from the occurrence rows.

On the Mac's own store that is the route. Since the cutover dev's records are the cloud run's run-state
bundle, which only a pull, a backfile import and a removal save, and the re-import is none of them, so
dev's 40 files are not yet refiled (the session report of `v1-e30-t32` has the PM's question).

### `search`: the full-text index

```sql
CREATE VIRTUAL TABLE search USING fts5(tag, cite, read_aloud, text,
  content='documents', content_rowid='doc_id', tokenize='porter unicode61 remove_diacritics 2')
```

Format 1's was the same with `tokenize='unicode61 remove_diacritics 2'`. `porter` has been in FTS5
since FTS5 was added, and the Lambda image's SQLite 3.40.0 runs it: the slow replay of
`test_search_index_reader_sqlite_features.py` and the image check of
`test_search_index_sqlite_features.py` both build a format 2 index and query it in the image.

An external-content FTS5 table over the four searchable columns, so the text is stored once, in
`documents`. Its rowid is `doc_id`. Column weights for `bm25()` are the query's, not the index's
(`v1-e39-t03`). The `search_data`, `search_idx`, `search_docsize` and `search_config` tables are
FTS5's own.

## How the index is read

`EvidenceSearchService` in `debate_core.application.evidence_search` reads the index read-only and
immutable, through `SqliteSearchIndexReader` (`v1-e39-t03`). `occurrences` is read only by `doc_id`.

**A query is parsed, never handed to `MATCH` as typed.** `parse_query` in
`debate_core.domain.evidence_search` reads words, `"quoted phrases"`, a leading `-` that leaves a
word out, the `author:` and `tag:` prefixes, and since `v1-e39-t13` a trailing `*`, which makes a
**prefix term** (`grow*`, every word `grow` starts). Each becomes a quoted FTS5 phrase, and the only
operators in the expression are the ones the parser writes. A prefix needs at least three letters or
digits before its `*` (`MIN_PREFIX_CHARACTERS`), counted in its last word, since `a-bc*` is the phrase
`a bc*`: a query with a shorter one is not searched at all, and the page says so. A two-letter
prefix would read most of the index's terms.

**A passage** (`v1-e39-t13`) is the search form's *Search by passage*. `parse_passage` reads the
words as plain text, with no operators: the content words, each once, leaving out the stop words in
`PASSAGE_STOP_WORDS` and any word of one character, up to 40 (`MAX_PASSAGE_WORDS`; the page says when
more were dropped). A card must hold at least `DEFAULT_PASSAGE_SHARE_PERCENT`, 66 percent, of them,
rounded up: 2 of 3, 4 of 6, 27 of 40. The function's `TUB_PASSAGE_SHARE_PERCENT` changes the share.
Both limits and the stop words are constants in the parser, with their tests.

**The statements** are `SqliteSearchIndexReader`'s, and every value a student typed reaches them as a
bound parameter:

| Statement | What it asks |
|---|---|
| `MATCH_STATEMENT` | One window of a query's ranking: `search MATCH` the expression, ranked by `bm25()` with the weights in `RANKING_WEIGHTS` (tag 10, cite 6, read-aloud text 3, text 1), filtered on `documents`' stored columns, 20 to a page |
| `COUNT_STATEMENT` | How many documents the same expression matches under the same filters, by doc id with no rank, so FTS5 neither scores nor sorts (`v1-e39-t11`). It shares `_FILTERS`, the filters' SQL, with `MATCH_STATEMENT`, so a count can never filter differently from the results it counts |
| `PASSAGE_MATCH_STATEMENT` | A passage's window: its words ORed and ranked as above, kept to the documents matching at least the minimum of them (`v1-e39-t13`) |
| `PASSAGE_COUNT_STATEMENT` | A passage's count: `COUNT_STATEMENT` kept to the same documents |
| `DOCUMENT_STATEMENT`, `OCCURRENCES_STATEMENT` | One card, and its occurrences, by key |

FTS5 has no "at least so many of these words", so both passage statements begin with the same
recursive common table expression, `_SHARED_WORDS`. It splits the passage's words (each an FTS5
phrase the parser wrote) into rows, matches each against `search`, and keeps the doc ids found by
enough of them. The ranked statement then lets FTS5 sort every match of the OR itself and keeps
those ids afterwards, with `+d.doc_id IN shared`: without the `+`, SQLite drives FTS5 one candidate
rowid at a time and BM25's statistics are worked out again for each, 1.2 s against 35 ms for one
eight-word passage on the measurement index. Two words with one stem (`grow`, `growing`) each count.

**Formats 1, 2 and 3 are all read** (the PM's ruling of 2026-10-23, and `v1-e39-t16`), so the
function can be deployed before the first index of the format it writes is published, and search
never goes down for it. On formats 1 and 2 no camp card has an OpenEv link, since neither has the
column. On a format 1
index a plain search runs as it always did and the page says words are matched exactly as typed
until the next weekly update; a passage search is not run and the page says it is not available
until then; a prefix works. The holder refuses any other format, and a pointer, manifest and file
that disagree about the format, with a message: an index already loaded goes on serving, and with
none the page says search is not available. It never fails a query for it. The message names the
formats it reads: `its format version is not one this build reads, 1, 2 or 3`.

**The time budget has a known limit** (accepted by the PM, 2026-10-20). A search that runs past its
budget, 2 s by default, returns what it has fetched, flagged partial. SQLite's progress handler checks
the budget between virtual-machine instructions. FTS5 ranks and sorts every match inside one
instruction, before the first row comes back, and nothing in SQLite 3.40.0 can interrupt that sort.
So a search can overrun its budget by the length of that sort.

The times below were measured on the operator's Mac, not on the function. `v1-e39-t10` measures
query time on the Lambda function itself.

| Index | Queries | Warm p50 | Warm p95 | Warm max |
|---|---|---|---|---|
| The dev index `b9fd48d280ab1c71`, 46,658 documents | Twenty generic queries, 60 timed runs | under 4 ms | 12.1 ms | 207 ms (`the`, 45,948 matches) |
| Synthetic, 250,000 documents | Twenty queries over a skewed invented vocabulary, 60 timed runs | 69.1 ms | 341 ms | 421 ms |

**On the dev function** (`v1-e39-t13`'s operator follow-up 4, 2026-10-23, recorded by the PM): index
`4a9f6fa7c02391c2`, format 2, 50,434 documents, image `debate-dev-tub:a257c5a`. Warm `REPORT`
durations, each search matching 1,000 or more cards and returning 20 results, with no time-budget
notice: a plain word (the warm-up) 90.33 ms, a plain two-word search 85.80 ms, a nine-word passage
255.28 ms, a prefix 91.57 ms. `Max Memory Used` was 1,009 to 1,012 MB of 2,048 while serving
searches.
| The dev index `f29b81c276dd67c5`, format 1, 50,434 documents (2026-10-23) | The same twenty generic queries, 60 timed runs | 15.3 ms | 66.7 ms | 117.1 ms |
| Its format 2 measurement copy (2026-10-23) | The same twenty generic queries, 60 timed runs | 10.9 ms | 67.5 ms | 157.7 ms (`the`, 50,163 matches) |
| The same | Eleven generic passages, the last at 40 content words, 33 timed runs | 86.9 ms | 335.0 ms | 448.3 ms (the 40-word passage) |
| The same | Twelve prefixes, down to `pro*` and `con*`, 36 timed runs | 10.6 ms | 146.8 ms | 157.0 ms (`con*`) |

The 2026-10-23 rows were taken while other work loaded the Mac (load average about 5), so they are
upper bounds; the format 1 and format 2 rows were taken minutes apart under the same load. They come
from `test_evidence_search_scale.py`'s two operator checks, which print timings and counts only.

## Never searchable, never stored

* **School, team code, tournament and round** are in `occurrences` and in no FTS5 table, so no query
  can match them (the data-use policy's E39 gate item 8). A test builds an index whose fixture
  disclosures name a school, team code, tournament and round, and checks that a full-text query for
  each matches nothing.
* **A camp file title** (`camp_file_title`, the importer's title without extension, camp, year or lab
  initials) is stored for a camp card's provenance line and is in no FTS5 table either (PM ruling
  2026-10-20); a test checks that a word found only in one matches nothing.
* **A camp file's OpenEv id** (`openev_id`, format 3) is stored for the card page's link and is in no
  FTS5 table; a test checks that a query for an id's digits matches nothing, and that `search` has
  the four columns alone.
* **Never stored:** a cutter mark, a disclosure path or a caselist file name, a card's section
  headings and undertag, a name from a document body. The ports the build reads hold no path, and
  the cite's trailing cutter mark is removed before it is stored.

## The manifest

`manifest.json` is a `SearchIndexManifest`, validated by
[`search-index-manifest.schema.json`](search-index-manifest.schema.json), which is generated from the
model by `uv run scripts/export_search_index_schema.py` and checked against it by a test in every
run. It records the format version, the parser and fingerprint versions, the building SQLite version
and the 3.40.0 ceiling, the provenance limit, each store read (version directory, latest snapshot,
row count and a digest of its rows), the suppression list's digest, the counts, and the size and
sha256 of the SQLite file and of the compressed object, and from format 5 of the card half's file and
object (`card_file`, `card_object`). It holds no time, host or path. Its sizes as the weekly run reports
them, and as its warnings read them, are both halves' together.

The compressed object is `zstd_object`, with `zstd_level` 9, since format 4, and `gzip_object`, with
`gzip_level` 6, in formats 1 to 3. A manifest holds its own format's two keys and not the other's, so
an earlier format's manifest reads, and is written back, byte for byte.

## The pointer

`reports/tub/search/current.json`:

| Field | |
|---|---|
| `pointer_version` | `1` |
| `format_version` | The current index's format version |
| `index_id` | The current index's id |
| `manifest_key`, `manifest_sha256` | Its manifest, by key and digest |
| `object_key`, `object_sha256` | Its compressed object, by key and digest: `search-index.sqlite.zst` since format 4, `search-index.sqlite.gz` before |
| `sqlite_sha256` | The digest of the SQLite file the object decompresses to. The publish checks it; the function does not hash the file again (ADR-0019 (c) 3) |
| `card_object_key`, `card_object_sha256`, `card_sqlite_sha256` | Since format 5: the card half's object, by key and digest, and the digest of the SQLite file it decompresses to; absent before. The function refuses a pointer and a manifest that disagree on them |

`publish` refuses an index whose parser or fingerprint version is not the running build's, or whose
format version it does not write, before it uploads anything.

## Full-store builds

Each operator-run build of the whole store, recorded for the size ADR-0019 (c) 6 estimated (280 to
550 MB, 110 to 220 MB gzipped, with a revisit trigger at 400 MB gzipped until the PM's note of
2026-11-05 moved it to 800,000,000 bytes, the bandwidth quota having been raised). Counts only.

| Date | Parser | Spans stored | Stores | Documents | Occurrences | SQLite file | gzip object | Bytes per document (SQLite, gzip) | Build time | Peak memory |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-20 | `2026.10.18-docx-5` | As parser objects | hsld26 11,675; hspf26 10,365; hspolicy26 18,772; openev 5,846 | 46,658 | 273,390 | 1,483,825,152 bytes (1.48 GB) | 319,949,165 bytes (320 MB) | 31,802 and 6,857 | 233 s | 1.18 GB resident |
| 2026-10-20 | `2026.10.18-docx-5` | Compact | The same | 46,658 | 273,390 | 752,369,664 bytes (752 MB) | 281,749,702 bytes (282 MB) | 16,125 and 6,039 | 205 s | 1.14 GB resident |

Both builds read the same store: the dev data directory on the operator's Mac, latest snapshot
2026-10-13, built by SQLite 3.50.4. All 273,390 occurrence rows were read and indexed, with 0
suppressed, 0 clusters left out and every representative attributed; 115,140 occurrences keep their
provenance (limit 5). The Lambda image's SQLite 3.40.0 opened each read-only: `integrity_check` `ok`
and 46,658 documents.

**What changed between them.** The first build (index `5119ffd998e18ad9`) stored each formatting and
font-size span as a JSON object carrying the parser's `rule_id` and `match_source`. That was 805 MB,
54% of the file, at about 115 spans a document. The second (index `b9fd48d280ab1c71`, PM review
2026-10-20, question 4 (a)) stores them as compact arrays without those two fields, still format
version 1. Formatting spans fell from 805.3 to 128.5 MB and font sizes from 73.5 to 19.0 MB; nothing
else changed. The gzip object fell only 12%, because the repeated JSON keys had compressed well.

**Against ADR-0019 (c) 6, the second build.** The SQLite file, 752 MB, is 1.4 times the 550 MB
upper estimate and under the 0.9 GB the PM set as the line for an ADR note. It leaves 248 MB of the
1 GB the plan allows for the season, about 33% growth at today's 16,125 bytes a document. The gzip
object, 282 MB, is above the 110 to 220 MB estimate and below the 400 MB revisit trigger; at 78 MB/s
it downloads in about 3.6 s. A live copy and an incoming one at a weekly swap take 1.50 GB of the
4,096 MB of ephemeral storage the function had then.

Where the space goes in the second build, as a share of the 752 MB file (MB from SQLite's `dbstat`
and the columns' byte lengths, read-only):

| Part | MB | Share |
|---|---|---|
| `documents.text` | 241.4 | 32.1% |
| `search_data` (the FTS5 index) | 157.6 | 20.9% |
| `documents.formatting_spans` | 128.5 | 17.1% |
| `documents.read_aloud` | 60.8 | 8.1% |
| `occurrences` | 59.3 | 7.9% |
| `occurrences_by_source` (its index) | 20.8 | 2.8% |
| `documents.font_size_spans` | 19.0 | 2.5% |
| `documents.cite` | 15.5 | 2.1% |
| `documents.tag` | 4.1 | 0.5% |
| The `(caselist, cluster_id)` index, `short_cite`, `sides` and the FTS5 bookkeeping | 5.4 | 0.7% |

The `documents` table is 509.9 MB in all, 67.8%; the rest of it is page and record overhead.
`v1-e39-t09` can track growth against the 1 GB allowance by bytes per document.

## Format 4: the measurement before it

Taken by `v1-e39-t33` on 2026-12-19 in the pilot function's own image, arm64, on the operator's Mac,
held to the function's 1.16 vCPUs, before format 4 was adopted. The index is the one dev's function
loaded on 2026-12-17, `ff205f4a3c8344b2`: 1,349,345,280 SQLite bytes. Every run gave back the
manifest's sha256. Medians of three runs; the method and every figure are in
[the task's report](../session-reports/v1-e39-t33-the-first-searchs-wait-brought-under-8-seconds.md).

| Object | Bytes | Decompressed in (s) |
|---|---:|---:|
| gzip level 6, the standard library's zlib: formats 1 to 3 | 500,731,041 | 4.86 |
| The same object, zlib-ng | 500,731,041 | 2.70 |
| zstd level 3 | 468,090,895 | 1.51 |
| **zstd level 9, `backports.zstd`: format 4** | 411,339,470 | 1.65 |
| zstd level 12 | 404,252,225 | 1.44 |

The PM ruled for level 9 and `backports.zstd`, which is later Pythons' own
`compression.zstd` module, packaged for earlier ones.
Compressing at level 9 takes about 7 s and half a gibibyte in the run image with eight workers.

## Format 2: the measurement before it

Taken by `v1-e39-t13` on 2026-10-23, on the operator's Mac, before format 2 was adopted, as the PM
asked: counts and sizes only, every file in a scratch directory and none under
`~/.debate-research/<env>/tub-index/`. A trigram index for substring search was measured too, and is
**not adopted**: the forbidden list holds it for the PM's ruling on these numbers.

**How.** `tub index build --caselist hspf26 --caselist openev --out <scratch>` built a sample of
16,759 documents (11,000 and 5,759) in 80 s. Each variant was then made from a copy of that file by
dropping `search`, creating it with the variant's tokenizer, `rebuild`, `optimize` and `VACUUM`, as
the writer finishes, and gzipped at level 6. Made the same way with format 1's own tokenizer, the
copy came back at exactly the build's 243,744,768 bytes (gzip within 9 bytes), so the method costs
nothing. The trigram variant adds a second external-content FTS5 table, `tokenize='trigram'`, over
the same four columns. The format 2 variant was also made from a copy of the whole dev index,
`f29b81c276dd67c5`, which needs no extrapolation.

| Variant | Documents | SQLite bytes | gzip bytes | Bytes per document (SQLite, gzip) | FTS5 rebuild, optimize and `VACUUM` | gzip |
|---|---|---|---|---|---|---|
| Format 1, as built, sample | 16,759 | 243,744,768 | 91,532,520 | 14,544 and 5,462 | 80 s for the whole build | |
| Format 2 (`porter`), sample | 16,759 | 240,345,088 | 89,503,957 | 14,341 and 5,341 | 3.0 s | 7.1 s |
| Format 2 and a trigram table, sample | 16,759 | 546,205,696 | 309,378,714 | 32,592 and 18,460 | 16.8 s | 22.8 s |
| Format 1, the dev index `f29b81c276dd67c5` | 50,434 | 834,973,696 | 311,899,269 | 16,556 and 6,184 | 305 s for the whole build | |
| Format 2, made from it | 50,434 | 823,955,456 | 305,559,662 | 16,337 and 6,059 | 11.8 s | 20.9 s |

**The trigram table at the dev index's size.** The sample's documents are lighter than the whole
store's: the dev index holds 3.01 times the sample's documents and 3.30 times its indexed text (the
four searchable columns). Scaled by text, the sample's format 1 to format 2 change predicts the whole
format 2 file within 0.03% of what was measured; scaled by documents it misses format 1's own size by
12%. So the trigram table is scaled by text: its 305,860,608 bytes (219,874,757 gzipped) in the
sample become about 1,008 MB (725 MB gzipped), on top of format 2.

| At 50,434 documents | SQLite bytes | gzip bytes | Against 1,700,000,000 SQLite | Against 400,000,000 gzip | Two copies at a swap, of 4,294,967,296 |
|---|---|---|---|---|---|
| Format 1 today | 834,973,696 | 311,899,269 | 49% | 78% | 1,669,947,392 (38.9%) |
| Format 2, measured | 823,955,456 | 305,559,662 | 48% | 76% | 1,647,910,912 (38.4%) |
| Format 2 and trigram, scaled by text | about 1,832,000,000 | about 1,030,000,000 | **past it**, 108% | **past it, 2.6 times** | about 3,664,000,000 (85.3%) |
| The same, scaled by documents | about 1,644,000,000 | about 931,000,000 | 97% | **past it, 2.3 times** | about 3,287,000,000 (76.5%) |

Either way the trigram table puts the gzip object far past ADR-0019's 400,000,000-byte revisit
trigger, which would bring the promotion list's item 13, the Lambda bandwidth quota, forward at
once: about 13 s of download at the 625 Mbps cap instead of about 4 s. Format 2 itself is a little
smaller than format 1 on every count.

## The function's temporary storage while one index replaces another

**Since format 5 and `v1-e39-t18`** (`v1-e39-t35`, the PM's ruling Q7 of 2026-12-21 and its note): a
swap holds the old pair and the new one, and an environment that answered a search of an earlier
season holds that season's index beside them. The weekly stage warns at 2,800,000,000 SQLite bytes,
both halves together: three of that, 8,400,000,000 bytes, are 78% of the 10,240 MB of ephemeral storage
`v1-e39-t37` gives the function. **That line relies on `v1-e39-t37`'s apply:** against 4,096 MB it would
be past the storage itself. The working below is `v1-e39-t14`'s, for one file and 4,096 MB.

Worked out from `SearchIndexHolder`'s code (`debate_core.application.search_index_holder`) by
`v1-e39-t14`, 2026-10-22. It is not a measurement taken on the function: no log line records the
bytes on `/tmp`. Sizes are bytes; the function has 10,240 MB of ephemeral storage, 10,737,418,240
bytes, since `v1-e39-t37` (4,096 MB before it).

**What exists at once.** While an environment serves index A and the pointer names index B:

1. A's SQLite file stays in `/tmp/tub-index/`, open and serving, until the swap.
2. B's compressed object is never written to disk. `S3SearchIndexSource.stream_object` reads it in
   pieces over four connections and hands it on in order, 1 MiB at a time (`v1-e39-t44`), and the holder
   hashes and decompresses each chunk as it arrives, into
   `<B>-<uuid>.part`. That file grows to B's SQLite size.
3. Once the object's digest and both sizes check out, the `.part` file is made read-only and renamed to
   `.sqlite`. That is the same file, so nothing is copied.
4. The reader opens B, the holder swaps to it, and A's file is deleted at once, because no request
   holds A then: the refresh runs before a request takes its lease, and Lambda gives an environment
   one request at a time. A refused download deletes its `.part` file, and a new process deletes any
   `.sqlite` or `.part` file an earlier one left.

So, with no earlier season held, the peak is **A's SQLite file plus B's**, during step 2, and the
compressed object adds nothing. The holder never keeps more than one old index. Only a request still reading A at the swap would keep A
until it finishes, and the function never has one. The reader opens the file `mode=ro&immutable=1`,
so SQLite writes no journal beside it. SQLite's own temporary files for a large sort are not
counted here.

| Case | A's SQLite | B's SQLite | Season held | Peak | Share of 10,240 MB |
|---|---|---|---|---|---|
| 2026-10-22, B the same size as A | 839,438,336 | 839,438,336 | none | 1,678,876,672 | 15.6% |
| 2026-12-17, B the same size as A | 1,349,345,280 | 1,349,345,280 | none | 2,698,690,560 | 25.1% |
| **The same, with `hspolicy25` held** | 1,349,345,280 | 1,349,345,280 | 878,616,576 | 3,577,307,136 | 33.3% |
| The same, B a week's 64 MB larger | 1,349,345,280 | 1,413,345,280 | 878,616,576 | 3,641,307,136 | 33.9% |
| The swap that fills it, with `hspolicy25` held | 4,929,400,832 | 4,929,400,832 | 878,616,576 | 10,737,418,240 | 100.0% |
| The swap that fills it, with no season held | 5,368,709,120 | 5,368,709,120 | none | 10,737,418,240 | 100.0% |

**With an earlier season held** (`v1-e39-t37`, 2026-12-21). An environment also keeps the last earlier
season a student picked, one at a time (`v1-e39-t18`), and a swap of the current index leaves it in
place, so the peak is A's file, B's file and the season's. The largest season measured is `hspolicy25`,
878,616,576 bytes. Until `v1-e39-t37` the function had 4,096 MB, which that swap filled once A
reached 1,708,175,360 bytes. It now fills 10,240 MB when A reaches **4,929,400,832 bytes**, 3.7 times
2026-12-17's index.

The 11.6% of the week to 2026-10-22 is new documents: index `767b9c7c056b80cb` holds 52,059 of
them, 11.6% more than the 46,658 of 2026-10-20, at the same 16,125 SQLite bytes a document. At that
rate every week, the SQLite file passes `v1-e39-t09`'s 900,000,000-byte warning within the week (the
PM moved that warning to 1,700,000,000 on 2026-10-22, from this working),
ADR-0019's 1 GB allowance in about two, and fills the 4,096 MB of that date at a swap in about eight.
The gzip object,
314,054,035 bytes, passes the 400,000,000-byte revisit trigger in about three. Each weekly run's
growth is in its summary from `v1-e39-t14` on (`documents_growth`, `sqlite_bytes_growth`,
`gzip_bytes_growth`), so the rate can be read rather than assumed.
