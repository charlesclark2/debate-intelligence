<!-- docs-index: Layout and record shapes of the parsed card store that caselist parse writes -->
# The parsed card store

`debate-research caselist parse` turns the caselist and camp sources on this machine into a store
of parsed cards. E32 (the argument landscape), E33 (the file builder) and E34 (the scheduled sync)
read it, and `--publish` copies it to the environment's evidence bucket, where the V2 debate tub
indexes it. This page is for anyone writing one of those readers. The definition is
[`debate_core/application/ports/parsed_store.py`](../../packages/debate_core/src/debate_core/application/ports/parsed_store.py),
and where the two disagree, the code is right and this page needs fixing.

## Where it is

The same files at the same keys in two places:

| Where | Root |
|---|---|
| This machine | `<data_dir>/parsed/` (for the operator's store, `~/.debate-research/dev/parsed/`) |
| The evidence bucket for `DEBATE_ENV` | `parsed/` |

Under the root, one directory per caselist (`hsld26`, `hspolicy26`, `hspf26`, and `openev` for
camp files), and under that one directory per parser version:

```
parsed/hsld26/2026.09.20-docx-1/
    sha256/ab/cd/abcd…ef01.jsonl      one file per source: its entry, then its cards
    index.jsonl                        every source's entry, sorted by sha256
    failures.jsonl                     the entries of the sources that did not parse
    occurrences.jsonl                  every card, once per disclosure
    placement-state.sqlite             what placing each card reads of it (v1-e31-t10), below
parsed/openev/2026.09.20-docx-1/
    camp_paths.jsonl                   each camp row's live camp paths, as digests (v1-e33-t07)
```

The per-source files fan out by the first four hex characters of the digest, as the blob store
does, and are named for the digest. That name is what `caselist remove` deletes a parsed file by.

## Version directories

A version directory is named for the `parser_version` that wrote it. Two things make a new one
beside it, and neither touches the old one:

* **A parser version bump.** The new parser writes `parsed/<caselist>/<new parser_version>/`.
* **A re-parse under the same parser version.** `caselist parse --reparse`, or a change of the style
  profile's `profile_version` under the same parser, writes a new generation:
  `2026.09.20-docx-1_reparse-2`, then `_reparse-3`.

The current directory of a caselist is the newest generation of the parser version the reader
runs. Nothing ever writes into an older one again; the local adapter refuses to. An older one is
superseded, and is retired under the rule in [Retention](#retention).

`caselist parse --dry-run` says which directory a run would write, whether it would start it
(`new_version`), and which directory it supersedes (`superseded`): the newest one below it, of an
earlier parser version or an earlier generation, never one a newer build wrote. A caselist's first
parse starts a directory and supersedes nothing. Before `v1-e31-t16` a parser version bump was
reported as `new_version: false` and `superseded: null`.

A parser version is bumped whenever what the parser emits changes, and also when the only change
is that a file once refused is now read: a refusal is a recorded entry like any other, so under the
same version the skip key below would pass that file over for good.

| Parser version | What it read | Differs from the one before |
|---|---|---|
| `2026.09.20-docx-1` | The first full corpus, 2026-10-10 ([caselist-parse-report.md](caselist-parse-report.md)) | |
| `2026.10.10-docx-2` | The re-parse of 2026-10-11 | Reads 23 files refused for the words `system "` and `public '` in card text. Keeps a body paragraph guessed to be a cite in its card. Does not take a blank line in a heading style for a heading. Calls a card `ABBREVIATED` for the shape of a first-and-last-words disclosure, not for an ellipsis. Writes "no tag" as `null`, under record `schema_version` 2 (`v1-e31-t09`) |
| `2026.10.12-docx-3` | Written by the next `caselist parse` | Reads cites the two before it missed or misread ([caselist-parse-report.md](caselist-parse-report.md#cites-the-parser-missed-or-misread-v1-e31-t12)): a cite in the cite character style past 1,000 characters, a cite line longer than 400 characters that opens in bold or holds everything after its name and year in one bracket, and a cite written wholly inside a bracket. Does not take a line that opens with a word such as *In* and a year for a cite. Reads a guessed cite entry longer than 2,000 characters as body whatever its formatting. No field moved (`v1-e31-t12`) |
| `2026.10.18-docx-4` | Written by the next `caselist parse` | Reads a file whose compression ratio is over the limit only in a part the reader never opens, such as a page thumbnail. Reads a file whose text holds a raw character XML 1.0 forbids, each replaced by U+FFFD and counted in the document's `warnings` ([below](#a-character-xml-forbids-replaced-by-ufffd)). Files a CardMirror `.cmir` uploaded under another extension as `UNSUPPORTED` with `source_format` `CMIR`, not as a `NOT_A_ZIP` failure. No field added; `CMIR` is a new value of `source_format` (`v1-e31-t15`) |
| `2026.10.18-docx-5` | Written by the next `caselist parse` | Reads a cite behind a first name or a title, and a highlighted cite with a body below it, where a cite stands. Reads the cite and body rules through a paragraph style that maps to no unit (`Normal (Web)`, `List Paragraph`, …), never the heading rules. Holds a long guessed cite by its cite style only when the style marks a name and a year at its head. Reads `Okonkwo ‘26`, a left quote before the year, as a short cite, keeping the quote as written ([caselist-parse-report.md](caselist-parse-report.md#the-remaining-cite-shapes-v1-e31-t19)). No field moved (`v1-e31-t19`) |
| `2026.10.20-docx-6` | The re-parse of 2026-10-21 ([caselist-parse-report.md](caselist-parse-report.md#the-re-parse-to-docx-6-operator-run-after-the-merge)) | Reads a line above a cite that Word shows bold throughout as the tag of a card that had none (`v1-e31-t24`, with its four guards): 875 cards gain a tag, 150 cards above them lose a stray last paragraph, and 5 entries that were never cards become analytics. Written by the PM, 2026-10-22 |

## The skip key

A source is parsed once per **(source sha256, parser_version, profile_version)**. A run skips every
source whose key is already recorded in the current directory, so the same file disclosed in
fourteen weekly snapshots is one parse, and a second run over an unchanged store parses nothing.
A camp file and a caselist disclosure of the same bytes are parsed once in each store, because
each caselist's store stands alone: it is published under its own prefix and a removal reaches it
by caselist.

The fingerprint version is not part of the key. A change of it re-parses nothing: see
[Fingerprint versions](#fingerprint-versions).

## Every record

Every line of every file is one JSON object with sorted keys, and every one carries these fields:

| Field | What it is |
|---|---|
| `schema_version` | `2` in a record written now; `1` in every record of `2026.09.20-docx-1`. See [Schema versions](#schema-versions) |
| `record` | `source`, `document` or `occurrence` |
| `caselist` | The caselist slug, or `openev` |
| `snapshot` | `YYYY-MM-DD` for a caselist; `<year>-<event>` for an OpenEv release |
| `source_sha256` | The source file's SHA-256 |
| `parser_version` | The parser that read it, e.g. `2026.09.20-docx-1` |
| `profile_version` | The style profile it resolved through, e.g. `2026.09.20-verbatim-1` |
| `fingerprint_version` | The card matching rules, e.g. `card-fingerprint-v4`. What it says depends on the record: see [Fingerprint versions](#fingerprint-versions) |

### Schema versions

`schema_version` says which shape a record has. A reader that does not go through the Python
models (a `jq` line, a notebook, a later cloud reader) branches on it.

| Version | Written by | What differs |
|---|---|---|
| `1` | `2026.09.20-docx-1` | A stored card's `tag` is always a string. `""` means the file gave the card no tag |
| `2` | `2026.10.10-docx-2` and later (`v1-e31-t09`) | A stored card's `tag` is a string or `null`, and is never `""`. A reader that calls a string function on `tag` needs a null check. Nothing else moved: no field was added, removed or renamed |

A record keeps the version it was written with. The `2026.09.20-docx-1` directories stay version 1,
here and in both buckets, because nothing rewrites a version directory. `LocalParsedStore` and the
record models read both, and refuse a version they do not know and a version-2 document that says
"no tag" as `""`. The source and occurrence records have the same fields under both versions; they
carry 2 because one version covers a directory, so a reader checks one line rather than every
record kind.

### `source`: a line of `index.jsonl`, and the first line of a source's file

| Field | What it is |
|---|---|
| `snapshot` | The snapshot the source was parsed under: the earliest that disclosed it then |
| `source_format` | `DOCX`, `DOC`, `PDF` or `OTHER`, from the manifest; `CMIR` when the parser found CardMirror's native file under another extension (from `2026.10.18-docx-4`) |
| `byte_size` | The source's size in bytes |
| `outcome` | `PARSED`, `UNSUPPORTED` or `FAILED` |
| `reason` | Why it has no document; `null` when `PARSED` |
| `detail` | The parser's account of the reason, in limits and formats only |
| `cards` | How many cards its document holds |

`UNSUPPORTED` is a PDF, a legacy `.doc` or another format V1 stores without parsing. It is an
outcome, not a failure: PF alone discloses hundreds of PDFs. Its `reason` is `UNSUPPORTED_FORMAT`
and its `source_format` says which. A CardMirror `.cmir`, a gzip stream holding a JSON document, is
told by its first inflated byte and filed under `CMIR` whatever its name; the manifest still gives
the format its extension named.

`FAILED` has one of these reasons, each counted against the run's failure-rate threshold:

| Reason | Meaning |
|---|---|
| `MALFORMED_PACKAGE`, `NOT_A_ZIP`, `MISSING_DOCUMENT_PART`, `MALFORMED_XML` | A broken file |
| `TOO_LARGE`, `TOO_MANY_ENTRIES` | Oversized: more than 128 MiB uncompressed or 1,024 entries, counting every entry, read or not |
| `COMPRESSION_RATIO_EXCEEDED` | Shaped like a zip bomb: a part the parser opens expands more than 200-fold. From `2026.10.18-docx-4` a part it never opens is not judged |
| `MACRO_ENABLED` | A Word package carrying a VBA project |
| `ENCRYPTED` | Password-protected |
| `FORBIDDEN_XML_CONSTRUCT` | A part that declares a document type (`<!DOCTYPE`) or an entity, in any encoding. The words `SYSTEM` and `PUBLIC` in card text are not one |
| `TIMEOUT` | Still parsing at the per-file time limit |
| `WORKER_CRASHED` | The worker process died while parsing it |
| `PARSER_ERROR` | The parser raised instead of returning a failure: a parser bug |
| `SOURCE_INTEGRITY` | The local blob no longer hashes to its own name |
| `SOURCE_MISSING` | Named by a manifest, absent from this machine's blob store. The only failure the next run tries again |

A `.docm` file is stored as format `OTHER` and is `UNSUPPORTED`; `MACRO_ENABLED` is a file named
`.docx` that turns out to carry macros.

### `document`: the second line of a parsed source's file

| Field | What it is |
|---|---|
| `camp` | The OpenEv camp for a camp file; `null` for a disclosure |
| `document` | The source's `ParsedDocument` (`v1-e31-t03`), with two things left out |

What is left out of `document`:

* **`sections`**, every paragraph of the file, about 9,000 for a 300-page file. They are
  reproducible from the source bytes by the same parser version, and no reader needs them.
* **Every disclosure path**: the document's `source_path` and each card's `provenance.source_path`.
  See [What the store does not hold](#what-the-store-does-not-hold).

Everything else is there as `v1-e31-t03` defines it: each card's tag, cites, undertag, evidence
text, formatting and font-size spans as offsets into that text, completeness, match source,
confidence, rule ids, `UNVERIFIED` status and `FILE_IMPORT` provenance with its element range. A
reader in Python calls `DocumentRecord.to_parsed_document(path)` with a path from the manifests and
gets a validated `ParsedDocument` back.

#### A character XML forbids, replaced by U+FFFD

From `2026.10.18-docx-4`, a raw character XML 1.0 forbids in a part the parser reads (a C0 control
other than tab, line feed and carriage return, or U+FFFE or U+FFFF) is replaced one for one by
U+FFFD before the part is parsed. The PM decided it with Charlie on 2026-10-18; it is recorded in
`v1-e31-t15`'s spec. Nothing is deleted and every other character keeps its offset, so formatting
spans are where they were. A source that had any says how many in its document's `warnings`:

```text
4 character(s) XML 1.0 forbids were each replaced by U+FFFD; no other character moved
```

A forbidden character written as a character reference, `&#1;` and the like, is still
`MALFORMED_XML`. The first corpus parse had five such files, all CardMirror exports, with 66
characters between them, every one in evidence text.

#### A card with no tag

A file may give a card no tag. In a record that is **`"tag": null`**, and from `2026.10.10-docx-2`
on it is never an empty string. In Python it is **`card.tag is None`**, which `card.has_tag` also
says (`v1-e31-t14`); before that task the attribute held `""`.

`null` is not a parser failure to work around. What it means depends on the card's `completeness`:

| `tag` | `completeness` | What the file holds there | How to treat it |
|---|---|---|---|
| `null` | `CITE_ONLY` | A citation on its own: a source is named, with no claim and no text | A citation the file lists. Not an argument, and nothing to match a body against |
| `null` | `FULL` or `ABBREVIATED` | Evidence with a cite and no claim line above it | Either the file is written that way, or it is a second card under the tag of the card before it. Its `rule_ids` say which rule read its cite; a first rule beginning `heuristic-` was a guess |

In `2026.09.20-docx-1` the same thing was written as `"tag": ""`, and `to_parsed_document` reads
both. That directory also holds 15,528 such cards against 4,455 expected in the next, because
about 11,000 of them were not cards the file holds: a paragraph inside a card's body had been
read as the cite of a new one. A card whose `rule_ids` include
`assembly-cite-guess-inside-card-body:…` kept such a paragraph in its body.

**What each output says for a card with no tag**, as of `v1-e31-t14`. The task changed the
in-memory value and the JSON of the cards statistics. No stored record changed shape, so the
record `schema_version` stays 2 and nothing is re-parsed or rebuilt.

| Output | Says for no tag | Before `v1-e31-t14` |
|---|---|---|
| A stored card, in a per-source file's `document` record | `"tag": null` (`schema_version` 2) | the same since `v1-e31-t09`; `"tag": ""` under `schema_version` 1 |
| A line of `occurrences.jsonl` | nothing: an occurrence record has no `tag` field | the same |
| Any `ParsedCard` or `ParsedDocument` JSON, such as the files `caselist cards --parsed` reads | `"tag": null` | the same since `v1-e31-t09` |
| `ParsedCard.tag` in Python | `None` | `""` |
| `CardOccurrence.tag` in Python, and in its JSON | `None`, and `"tag": null` | `""` |
| `caselist cards --json`, a top cluster's `tag` | `null` | `""` |
| `caselist cards` table, the Tag column | `-`, as the Short cite column shows no short cite | an empty cell |

Every reader takes both spellings: `ParsedCard` and `CardOccurrence` read `""` and `null` alike as
`None`, so a version 1 record, or a file an earlier build wrote, reads as it did. A
`CardOccurrence` is built in memory by the cards statistics and is never stored. A reader of the
store takes a card's tag from its `document` record, and finds `null` there, or `""` in a
version 1 directory.

The cards statistics label a cluster with its most frequent (short cite, tag) and break a tie by
the smallest. No tag counts as `""` there, as it always did, so it sorts before every tag and a
tagged card's cluster keeps the label and the place it had
([`test_untagged_cards_keep_the_order_of_tagged_cards.py`](../../packages/debate_core/tests/application/test_untagged_cards_keep_the_order_of_tagged_cards.py)).

A heading in a card's `section_path` is never an empty string either. In `2026.09.20-docx-1`,
1,847 cards carry one, from a blank line in a heading style.

#### What `ABBREVIATED` means

From `2026.10.10-docx-2`, a card is `ABBREVIATED` when its body has the shape of a disclosure of
first and last words: **exactly one** ellipsis marker (`…`, `...`, `[…]`, `[...]` or `***`), words on
both sides of it, and **no more than twelve** on either side. A marker in the cite decides nothing.
A whole card whose text leaves something out, once or ten times, is `FULL`.

The bound was set from what a disclosure is, because the corpus has none to measure. Of the 22,053
card bodies that hold a marker, none has a single marker with 15 words or fewer on both sides, and
only 38 with a single marker are 60 words or shorter in all
([caselist-parse-report.md](caselist-parse-report.md#abbreviated-by-shape)). So over the corpus as
it stood on 2026-10-10 the new parser calls **no card** `ABBREVIATED`, where the first parse called
22,443 so. Expect the value to be rare, and treat a store with none as normal.

**In `2026.09.20-docx-1`, do not read `ABBREVIATED` as "first and last words only".** There it means
an ellipsis marker anywhere in the body or the cite, and 21,278 of its 22,443 `ABBREVIATED` cards
have a body longer than 1,000 characters.

#### What `CITE_ONLY` means, and a body that was filed as a cite

A card is `CITE_ONLY` when the file gives it a cite and no body: its `evidence_text` is empty and
nothing fingerprints it.

**In `2026.09.20-docx-1`, at least 2,451 of the 5,772 `CITE_ONLY` cards are not that.** The
classifier guesses that a paragraph holding an ellipsis and a name with a year is a cite entry, at
any length. When that paragraph was the first of a card's body, it was added to the cite, and a
card whose whole body is one paragraph was stored with thousands of characters in `full_cite` and
no evidence text.
From `2026.10.10-docx-2` such a paragraph opens the body
([caselist-parse-report.md](caselist-parse-report.md#a-cards-body-filed-as-its-cite)): 2,480 cards
gain evidence text, and `CITE_ONLY` falls from 4,731 to 2,254 over the same sources.

| A rule id on the card that begins | Says |
|---|---|
| `assembly-cite-guess-inside-card-body:` | A guessed cite inside an open body was kept in the body |
| `assembly-cite-guess-after-card-cite:` | A guessed cite straight after the card's cite, formatted as body, opened the body |
| `assembly-cite-guess-longer-than-a-cite:` | A guessed cite over 2,000 characters, the first thing under a tag and formatted as body, is the body. The card has no cite: `full_cite` is empty and `short_cite` is `null` |

The part after the colon is the guess that was overruled. A cite read from a cite *style* is never
re-read, at any length. From `2026.10.18-docx-5` a guess is held as a cite by a cite-style run only
when the style marks a name and a year at its head; on a phrase further in the style is emphasis,
and 25 such guesses over 2,000 characters are body (`v1-e31-t19`).

**Still expect a long `full_cite` now and then.** 460 `CITE_ONLY` cards hold a cite paragraph of
more than 100 words after the change. Most are a card written as one paragraph behind a bold name,
which the parser leaves as the file has it. A short wiki entry of a name, a year and a card's first
and last words is also still one cite paragraph, and its card is `CITE_ONLY`.

**From `2026.10.12-docx-3`**, a guessed cite entry over 2,000 characters with no cite style and no
name and year in its first 300 characters is body wherever a card is open, whatever its
formatting, under the same three rule ids. 220 more cards go from `CITE_ONLY` to `FULL`, and
`CITE_ONLY` is 2,025 over the same sources. A card whose only paragraph is a cite is `CITE_ONLY`
whatever shape the cite has: 14 such cards were stored `FULL` in `2026.10.10-docx-2`, with the
cite as their evidence text.

#### A card with no cite

A card may have a tag and a body and no cite: `full_cite` is `""` and `short_cite` is `null`. In
`2026.10.10-docx-2` that is 33,624 cards, 17% of the store, and for most of them the file does hold
a cite: a line under the tag that the parser read as nothing, or as the first paragraph of the
body. **In that directory, do not read an empty `full_cite` as "the file gives no source", and
expect the first paragraph of some `evidence_text` to be the card's cite.**

From `2026.10.12-docx-3` the parser reads 9,193 of those cites, and 24,431 tagged cards have none.
A rule id on a card says how its cite was read:

| A rule id on the card | Says |
|---|---|
| `verbatim-cite-run-style` | A paragraph of 1,000 characters or fewer with a run in the cite character style |
| `verbatim-cite-run-style-past-the-profile-bound` | A longer paragraph, to 4,000 characters, with the style on a name and a year at its head and no highlighting |
| `heuristic-cite-line-author-year` | A line of 400 characters or fewer that opens with a name and a year |
| `heuristic-cite-line-bold-author-year` | A line of 401 to 2,000 characters that opens in bold with a name and a year, with no highlighting |
| `heuristic-cite-line-bracketed` | A line of 401 to 2,000 characters: a name and a year, then one bracket to the end but for the cutter's signature |
| `assembly-bracketed-cite-before-the-body:…` | A paragraph wholly inside one bracket with a name and a year at its head, under a tag or under the card's cite and before any body. The part after the colon is what the classifier had called it |
| `heuristic-wiki-cite-entry` | A paragraph holding an ellipsis and a name with a year. A guess, and the least sure |
| `assembly-cite-behind-a-name-before-the-body:…` | From `2026.10.18-docx-5`: a line of 2,000 characters or fewer whose name and year start within 40 characters behind one to three capitalised words or a title, set in bold or followed by one bracket, under a tag or under the card's cite and before any body |
| `assembly-highlighted-cite-before-the-body:…` | From `2026.10.18-docx-5`: a highlighted paragraph with a cite's shape (a bold name and year at its head, everything after the year in one bracket, or the cite style on a name and year at its head), where a cite stands and with a body below it |
| `<rule>:verbatim-…` | From `2026.10.18-docx-5`: the rule before the colon read the paragraph through a paragraph style that maps to no unit, named after it. The same rule ids apply to body paragraphs |

A card still has no cite when the file gives it none, when its cite is on the tag line, or when
the line under its tag is a cite in a shape no rule takes. In `2026.10.12-docx-3` 7,200 such cards
had a name and a year a few words into that line, behind a first name or a title; from
`2026.10.18-docx-5` the parser reads that cite when it is set in bold or followed by one bracket,
and 19,544 tagged cards over the same sources have no cite.

**A short cite keeps its characters.** `Okonkwo ‘26` is matched as `Okonkwo ’26` and stored as
written, with its left quote: 9,602 cards hold such a short cite from `2026.10.18-docx-5`, none
before.

### `occurrence`: a line of `occurrences.jsonl`

One row per card per disclosure. A disclosure is one path holding one file's bytes: however many
weekly manifests list it, it is one row of each of its cards, from one parse, with the first and
the latest snapshot that list it. A path whose bytes change has a new SHA-256, so it is a new source
and a new disclosure. The same bytes under two paths, a team's `(1)` re-upload or a second team
disclosing the file, are two disclosures. A camp file has no disclosure: it is one row per card per
OpenEv release, and its two snapshot fields are that release.

| Field | What it is |
|---|---|
| `snapshot` | The first snapshot whose manifest lists this disclosure |
| `last_snapshot` | The latest such snapshot; equal to `snapshot` for a camp file |
| `disclosure` | SHA-256 of `<caselist>/<path>`, the disclosure's pseudonym; `null` for a camp file |
| `camp` | The camp for a camp file; `null` otherwise |
| `first_element_index`, `last_element_index` | The card's paragraphs in its document |
| `exact_fingerprint` | The card's exact fingerprint (`v1-e31-t04`). The same digest under every fingerprint version so far |
| `cluster_id` | Its cluster: the smallest exact fingerprint among the cluster's full cards, or among its abbreviated cards when no full card is in it. Comparable only between rows of one `fingerprint_version` |
| `membership` | How it got there: `NEAR_DUPLICATE`, `ABBREVIATED_LINK` or `UNLINKED`, below |
| `completeness` | `FULL`, `ABBREVIATED` or `CITE_ONLY` |

`membership`, from `card-fingerprint-v2`:

| Value | Meaning |
|---|---|
| `NEAR_DUPLICATE` | A full card, placed by its text |
| `ABBREVIATED_LINK` | An abbreviated or cite-only card placed by its link key (short cite, first and last words): in a full card's cluster, or, when no full card matches it, in a cluster of abbreviated cards of the same card. The second kind is new in `v2`, and its `cluster_id` is no full card's fingerprint |
| `UNLINKED` | An abbreviated or cite-only card that matched nothing, or two different cards. Its `cluster_id` is its own `exact_fingerprint` |

Who disclosed a card is a join, not a field: compute `sha256(f"{caselist}/{path}")` for each stored
row of the caselist's manifests and match it to `disclosure`. The digest is the same one the
removal suppression list records a withdrawn disclosure under.

**A camp row's camp paths (`v1-e33-t07`).** A camp row also carries, in memory,
`camp_path_disclosures`: the digest of `openev/<release>/<row path>` for each path its file is at in
its release, sorted, the digest a removal withdraws one camp path under (`v1-e30-t14`). Most files
are at one path; the same bytes uploaded under two OpenEv ids give two. The parse writes the digests
of the release's live paths, and a reader asks the suppression list about each: a camp row is
stopped when its source is suppressed as a whole or every one of its camp paths is withdrawn, before
any rebuild, and another release of the same file is not. The digests are **not** a key of
`occurrences.jsonl`. Every earlier build reads that file with a model that refuses an unknown key,
and refuses a record version it does not know, so a key there would make the table unreadable to
them (`v1.1.0-dev.200`, `v1.1.0-dev.251`). They are kept in `camp_paths.jsonl` beside the table,
below. A row read from a table with no such file beside it, or with one written for other bytes,
carries none, and only its whole source stops it, as before this task.

### `camp_path`: a line of `camp_paths.jsonl` (`openev` only)

One line per camp path of each camp file in each release the table has rows for, sorted by release,
source and digest, and only when the table has a camp row with a camp path; otherwise the file is
removed. It carries the six fields every record does, the release as `snapshot`, and:

| Field | What it is |
|---|---|
| `record` | `camp_path` |
| `camp_path_disclosure` | SHA-256 of `openev/<release>/<row path>`: the camp path's pseudonym, never the path |
| `occurrence_table_sha256` | SHA-256 of the `occurrences.jsonl` bytes it was written beside |

The local store gives the digests of the lines whose `occurrence_table_sha256` is the SHA-256 of the
table as read to that table's rows of the same release and source. A table rewritten since with
other rows has other bytes, so its rows get none. An earlier build's rebuild of the same rows writes
the same bytes (the rows carry no digest), so they keep the digests: a camp path withdrawn after it
still stops its release for this build's readers. A line this build cannot read (a later build's
shape) makes it give none at all. No earlier build opens the file. Like the
other aggregates it is rebuilt by every run and published after the per-source files; a removal
rewrites it with the rewritten table's digest (`v1-e30-t33`).

**What the span means.** A weekly archive is a window of about a week's editing activity, not the
whole caselist (`docs/data/caselist-backfill-2026-09.md`), so a manifest lists a path in the weeks
a team uploaded or touched it. `last_snapshot` is the latest week that happened, not proof that the
file is still on the caselist. A path missing from some weeks between its first and latest is
still one row. In the 2026-27 weekly manifests as imported on 2026-10-09, 91 to 93% of DOCX
disclosures are listed in one week only, and none in more than five.

## Fingerprint versions

`fingerprint_version` names the card matching rules: the normalization the exact fingerprint is
computed under, and the clustering and linking rules that decide which cards share a `cluster_id`
([`fingerprints.py`](../../packages/debate_core/src/debate_core/evidence/fingerprints.py) lists
each version and what it changed).

| Version | Since | Exact fingerprints | Cluster ids |
|---|---|---|---|
| `card-fingerprint-v1` | `v1-e31-t04` | | |
| `card-fingerprint-v2` | `v1-e31-t08` | the same as `v1` | changed: short cards and abbreviated disclosures that `v1` left apart now share clusters |
| `card-fingerprint-v3` | `v1-e31-t11` | the same as `v1` | changed for short cards only: a short cut inside nested copies of a card joins the smallest of them, and its size is compared with the smallest body that holds it. A long card's cluster changes only by gaining such a cut, which can give the cluster a smaller id |
| `card-fingerprint-v4` | `v1-e31-t20` | the same as `v1` | changed for long and short cards: a cut, long or short, joins the one cluster that holds it, found from either of its ends, where `v3` joined a long cut only when the banding paired the two. Every two bodies in a cluster overlap (share at least three-tenths of the smaller's five-word runs) or one holds the other: a body holding a cut and another passage the cut does not overlap is no witness for it, and no join puts two bodies that do not overlap in one cluster. A cut's own cluster counts among its witnesses, and a cut may be as little as a tenth of the body it joins (a quarter in `v3`). Clusters `v3` chained together through bodies holding several passages come apart; nested and overlapping copies come together |

**What the stamp says depends on the record.**

* **On an `occurrence`**, it is the version the row's `exact_fingerprint`, `cluster_id` and
  `membership` were computed under. Every row of one `occurrences.jsonl` carries the same version,
  because the file is rebuilt whole on every run.
* **On a `source` or a `document`**, in a per-source file or in `index.jsonl` and `failures.jsonl`,
  it is the version that was in force when the source was parsed, and nothing in the record depends
  on it. A parsed document holds cards as the parser read them: no fingerprint, no cluster id.
  These records are never rewritten, so after a version change they go on saying the old one,
  beside sources parsed since that say the new one. That is not staleness. The stamp is part of a
  per-source file's bytes, though, so two machines at different fingerprint versions write different
  per-source files for the same source bytes, and when both publish, the second meets the first's
  file in the bucket as `CHECKSUM_MISMATCH` and leaves it untouched (`v1-e29-t12`).

**Every build reads every version.** No code compares a row's `fingerprint_version` with its own:
the field is free text to the models, and the tools that read the table, such as
`scripts/compare_card_clusters.py`, report it. What differs between builds is what they *write*.
Every `caselist parse`, and the parse stage of every `caselist pull`, rebuilds the whole table of the
caselist it parses under the running build's version. So a build from before a version change
rewrites the table under the older version the next time it parses that caselist, and publishes it
where that run publishes. After a version change, reinstall the agent on a build that carries it
before its next scheduled run ([`caselist-scheduled-sync.md`](../runbooks/caselist-scheduled-sync.md#reinstalling-the-agent)).

**A version change re-parses nothing.** The skip key has no fingerprint version in it, and does not
need one: the only records a fingerprint version decides are the occurrence rows, and the next
`caselist parse` rewrites all of them under the new version from the per-source files it already
has. After that run no row carries a cluster id under an old version
(`test_a_rebuild_after_the_fingerprint_version_changed_leaves_no_old_stamp_on_a_new_cluster_id` in
[`test_caselist_parse.py`](../../packages/debate_core/tests/application/test_caselist_parse.py)).
`--publish` then uploads `occurrences.jsonl` alone, since no other file's bytes changed.

**Between the change and that run**, `occurrences.jsonl` still holds the old version's rows, which
say so. A reader compares the `fingerprint_version` of the occurrence rows it reads with the
version it was written for, and treats a mismatch as "rebuild first". It never mixes cluster ids
of two versions, and never keeps a `cluster_id` as a durable key: keep `exact_fingerprint`.

## What the store does not hold

No disclosure path, no school, no team code, no tournament or round label, and no cutter mark. A
disclosure path names a school and a team code, a team code is personal data about a minor, and the
data-use policy lists where such data may live: the local evidence store, the bucket's `manifests/`
prefix, a built file's provenance sidecar and the per-school landscape view
([caselist-data-use.md](../policies/caselist-data-use.md#personal-data)). The bucket's `parsed/`
prefix is not on that list. So the store is built without them, and what is published is exactly
what is on disk. The mapping from a team to what it disclosed stays in the manifests, where the
evidence-store layout puts it and where a removal rewrites it.

**The store must never gain a path, school, team code, tournament or round field** (PM ruling,
2026-10-10, which keeps the policy as it is). Keeping `parsed/` free of personal data means a
removal has fewer places to clean, and a leak of `parsed/` alone names nobody; a reader that needs
the team joins the manifests, which live under the same controls. `disclosure` is a pseudonym, not
anonymisation: anyone holding the manifests can recompute it. So is `camp_path_disclosure`, of a camp
path, which names no school or team. Two tests in
[`test_local_parsed_store.py`](../../packages/debate_core/tests/integrations/test_local_parsed_store.py)
hold the line. `test_no_record_has_a_field_for_a_path_school_team_tournament_or_round` checks the
record models' field names. `test_no_file_names_the_disclosure_path_or_anything_in_it` scans every
written file for a fixture path's school and team code. A change that needs either test changed
needs the policy changed first.

Card text, cites and headings are in the store: they are the evidence itself, and the `raw/` prefix
already holds the whole file.

## How the aggregates are kept

`index.jsonl`, `failures.jsonl` and `occurrences.jsonl`, and `camp_paths.jsonl` in `openev`, are
rebuilt from scratch at the end of every run, from the per-source files of the current directory (or
the placement state's copy of what placing reads of them, [above](#the-placement-state)), the local
manifests and the removal suppression list. Nothing is carried forward from the previous aggregate. Each aggregate leaves out a source the suppression list stops, and `occurrences.jsonl`
also leaves out each withdrawn disclosure, and each camp release whose every camp path is withdrawn
(`v1-e33-t07`), whether or not this machine's release manifest has been rewritten yet.

They also leave out each disclosure at a path a removal holds, in a snapshot the hold covers
(`v1-e31-t26`): a later upload at the removed file's path, which a build from before `v1-e30-t13`
imported. The rule is the publisher's own for a held manifest row (`publish_plan.stored_row_hold`),
asked of each disclosure. A source only held paths disclose is not parsed and has no row in any
aggregate; a source another live path discloses keeps its rows, less the held disclosure's
occurrence rows. A disclosure listed before the hold's date and again after it keeps a row spanning
the snapshots before. An earlier build may have parsed such a source into the current directory:
its per-source file stays there, out of every aggregate and never published, until the same removal
run again deletes it.

A source's file is written as its parse finishes, and every file is written to a temporary name and
renamed into place. A run stopped part-way leaves whole per-source files that the next run skips,
and aggregates that are either the previous run's or the next one's.

## The placement state

`placement-state.sqlite`, beside the aggregates since `v1-e31-t10`, holds what placing a card reads of
it, so that a weekly rebuild reads the documents of only the sources it added and signs only their new
bodies with MinHash. Since `v1-e31-t39` it also holds where each body was placed, so that the rebuild
clusters only the bodies the new ones reach. The occurrence table, and the state a run leaves, are the
full rebuild's, byte for byte.

| Table | One row per | What it holds |
|---|---|---|
| `meta` | stamp | the layout (`schema_version` 2), the parser, profile and fingerprint versions, a digest of the rules that decide its contents (the ellipsis markers, the fewest anchor words, the near-duplicate thresholds, and every limit of the clusterer and of MinHash), the month of the full rebuild it comes from, and the vocabulary, each word once in sorted order |
| `sources` | source it was built from, by SHA-256 | each card in the order the rebuild takes it: paragraph range, completeness, exact fingerprint, a full card's short-cite key, an abbreviated or cite-only card's link key, the words as numbers in the vocabulary |
| `bodies` | distinct full body, by exact fingerprint | its words as numbers and its 128 MinHash values, little-endian 32-bit; its cluster and its component, each named by its smallest member's fingerprint; and how many distinct shingles it has |

It holds card words, short-cite keys and digests only: no path, school, team, tag or full cite, nothing
`parsed/` does not already hold (the PM's ruling of 2026-11-06). Its sources are the ones the rebuild
places, so a source the suppression list stops is in no state written after the stop.

**What a week clusters.** Two bodies belong to one *component* when one near-duplicate decision can
depend on both: MinHash pairs them at the threshold, one holds the other, or one is short and the other
opens and closes with the same words. No decision reads past a component, so a run clusters again only
the components its new bodies belong to, and leaves every other body where it was. Every abbreviated and
cite-only card is linked again on every run. The rule, and why it gives the same clusters, is in
[`placed_components.py`](../../packages/debate_core/src/debate_core/evidence/placed_components.py).

**When it is used.** Only when it can be read whole, its versions and rules are the run's, its sources
are exactly the ones placed less the ones the run added, and its month is the run's (UTC). Anything else
is a full rebuild, which writes a new state, and the run's log line names the reason: `NO_STATE`,
`UNREADABLE` (a damaged one, or one of an earlier layout), `VERSIONS_DIFFER`, `RULES_DIFFER`,
`SOURCES_DIFFER` (a source stopped, reinstated or removed since), `MONTHLY` or `TURNED_OFF`. So deleting
it is always safe.

**Each caselist is rebuilt in full once a month**, by its first run of the calendar month, which logs
`MONTHLY`. A cluster kept from run to run would keep a mistake too, and this bounds how long
(the PM's ruling of 2026-12-19). A change to how bodies are clustered needs a new
`FINGERPRINT_VERSION`, which makes every caselist's next run a full one;
[`test_clusters_are_pinned_to_the_fingerprint_version.py`](../../packages/debate_core/tests/evidence/test_clusters_are_pinned_to_the_fingerprint_version.py)
fails when a change moves a body without one.

The setting
`parse.incremental_rebuild`, on by default, turns the state's use off; a rebuild then reads every
document and still writes a new state. For a by-hand full rebuild, set
`DEBATE_PARSE__INCREMENTAL_REBUILD=false` for that one command.

It is written fresh on every rebuild, never edited, so no deleted row survives in a free page. Its
measured sizes on synthetic stores, and the estimate for the real ones, are in `v1-e31-t10`'s session
report; what a week takes, and how much of a store it clusters, are in `v1-e31-t39`'s.

## A directory this machine refuses

If the operating system will not let this user read or write `<data_dir>/parsed`, or any directory
under the caselist and version a command asked for, the command stops with exit 3 and
`STORE_ACCESS_DENIED`, names "the parsed card store" and points at `storage.data_dir`. It never
treats a directory it could not read as holding nothing: a run that did would count every source
filed there as never parsed (`v1-e31-t09`). Another caselist's unreadable directory stops nothing.

## After a removal

`caselist remove --execute` (since `v1-e30-t33`, the PM's ruling of 2026-11-05), locally and in the
bucket:

* deletes every per-source file named for a removed digest, in every version directory, with every
  version;
* reaches, on each side, the version directories holding such a per-source file (or a withdrawn
  copy's), and nothing else: a directory's aggregates are built from its own per-source files alone.
  It rewrites each of their aggregates without the rows a rebuild after the removal would not write,
  every other line kept byte for byte, checked before it is written, and in the bucket purges every
  other version of it. `camp_paths.jsonl` is re-stamped with the rewritten table's digest. The
  survivors' `cluster_id` and `membership` stay as they were (the ruling's Q3): a cluster whose
  smallest fingerprint was a removed card's keeps that id until the caselist's next rebuild, as every
  reader already sees it right after a removal;
* deletes, instead, the aggregates of a reached directory retention has tagged, with every version,
  since a rewrite would be a new version the lifecycle never expires;
* deletes the placement state of each directory it reaches, here and in the bucket with every
  version, and never edits one (`v1-e31-t10`): it holds the removed source's words. The next
  `caselist parse` of that directory rebuilds it in full and writes a new one;
* records the aggregates it left clean or deleted beside the removal log, in
  `removal-aggregates.jsonl`, which `caselist status` counts residue by. A deleted placement state is
  recorded there too, so a build that carries `v1-e30-t33` but not `v1-e31-t10` refuses a record
  written after such a removal: run `caselist remove` and `caselist status --residue` from a build
  carrying `v1-e31-t10`.

Nothing is rebuilt afterwards, a backfile's tables included: the current directory always has its
aggregates. A removal by a build from before `v1-e30-t33` deleted every aggregate of every caselist it
touched, in every version directory, and left them absent until the next `caselist parse`, which readers
treat as "not built yet". A removal by a build from before `v1-e33-t07` leaves `camp_paths.jsonl`,
written for the table it deleted, so a table rebuilt without the removed rows has other bytes and
gets none of its digests.

## Publishing

`caselist parse --publish` copies the current version directory to
`parsed/<caselist>/<version>/` in the `DEBATE_ENV` bucket through the evidence-store port. Per-source
files go first and the aggregates last, so the bucket never holds an index naming a file it does
not hold. An object already in the bucket with the same SHA-256 is skipped, so a re-run uploads
nothing. A per-source file the bucket holds with a different checksum is reported and left alone; an
aggregate is replaced. The placement state goes with the aggregates and is replaced as one is, by
`--publish` and by `--publish-only` alike; `caselist restore-run-state` brings it back with the rest of
the directory, through the same digest check. Only the current version directory is ever published.

A per-source file is never sent when the suppression list stops its source, or when only paths a
removal holds disclose it (`v1-e31-t26`), read from this machine's manifests by the rule the
aggregates use. Either is counted `suppressed`. If an earlier build's `--publish` already sent such
a file, `caselist status` names it, under *HELD UPLOADS PARSED IN THE BUCKET*, by caselist, digest
prefix and request, and the same removal run again deletes it with every version.

## Retention

A superseded version directory is a full copy of the store that nothing reads or writes again, about
5.8 GB in each place. `debate-research caselist retire` lists the directories and retires the
superseded ones (`v1-e31-t16`); the procedure is
[parsed-store-retention.md](../runbooks/parsed-store-retention.md).

**Which directory is current.** In each place (this machine, the dev bucket, the prod bucket) and
for each caselist, every directory is judged against the parser version of the build that runs the
command, by the order the store sorts them in: parser version, then generation.

| Standing | Which directories | Retired? |
|---|---|---|
| `current` | The newest generation of this build's parser version | Never: the command refuses it |
| `newer_than_this_build` | A parser version after this build's, written by a newer build | Never by this build: the command refuses it |
| `superseded` | Every directory below the current one | On request, with a dry run and a confirmation |
| `not_yet_superseded` | An older directory in a place that has no directory of this build's parser version yet, such as a bucket the new directory has not been published to | No: that place would be left with nothing to read |

So a directory is retired in a bucket only once its successor has been published there.

**What retiring does.**

* **On this machine** the directory is deleted at once.
* **In a bucket** nothing is deleted by the command: the everyday permission set has no
  `s3:DeleteObject`, by design, and only a takedown deletes (PM ruling, 2026-10-15). Each current
  object of the directory is tagged `debate-retention=superseded`, and a lifecycle rule on
  `parsed/` expires what carries that tag. Expiry is counted from an object's creation, not its
  tagging, so the rule expires the tagged current version a day after creation, which for any
  directory worth retiring is the next daily lifecycle run, and then keeps it as a noncurrent
  version for a **30-day grace period** before deleting it. Until that first run,
  `caselist retire --bucket --restore` undoes it by setting the tag to `restored`. After it, and for
  the grace period, copying the noncurrent versions back does (amended by the PM, 2026-10-16: S3
  counts Expiration from creation, so the grace runs on noncurrent versions). Expiring a current
  version leaves a delete marker, which carries no tags; once the version behind it is deleted, a
  second rule on `parsed/`, by prefix alone, removes it. That rule removes only a marker with
  nothing behind it, and expires no object.

**Why 30 days, and why that agrees with the data-use policy.** The
[retention section](../policies/caselist-data-use.md#retention) sets an upper bound: parsed cards
are kept on the clock of their sources and deleted with them, and noncurrent versions expire after
365 days in prod and 30 in dev. Retiring a superseded directory early keeps within it. Every card
in the superseded directory is in the current directory too, read again from the same sources, and
those cards stay on their sources' clock. What is retired is derived, holds no personal data (see
[What the store does not hold](#what-the-store-does-not-hold)), and can be rebuilt from the sources
by the parser version that wrote it. Thirty days is the window dev already gives every superseded
version and the policy's dev exception names. It is four weekly pulls, which is long enough to
notice a reader that still needed the old directory. Prod's 365-day window exists to recover from
a bad publish of evidence, and a retired directory is not one: keeping it a year would hold a second
5.8 GB copy for no reader. The policy's table does not yet have a row for retired `parsed/`
directories; the session report of `v1-e31-t16` proposes one.

**Removal beats retention, as everywhere.** A `caselist remove --execute` during the grace period
deletes a removed source's per-source files, tagged or not, current and noncurrent, as it always has.

### Retired so far

Counts from the operator's runs (`docs/runbooks/parsed-store-retention.md`). Objects and bytes are
what the dry run listed; nothing else is recorded here.

The last column is the runbook's check of a bucket 32 days after the first lifecycle run: the
versions and the delete markers left under one caselist's `sha256/`, which should both be `0`.

| Directory | Place | Retired on | Objects | Bytes | Left after 32 days |
|---|---|---|---|---|---|
| `2026.09.20-docx-1` | this machine | 2026-10-11, by hand, before the command existed | not counted | about 5.8 GB | |
| `2026.09.20-docx-1` | dev bucket | 2026-10-17, tagged | 11,138 | about 6.2 GB | |
| `2026.09.20-docx-1` | prod bucket | not yet: `not yet superseded` (dry run 2026-11-03), until prod holds `docx-7` | 11,138 listed | about 6.2 GB | |
| `2026.10.10-docx-2` | this machine | 2026-10-17, deleted | 11,138 | about 6.3 GB | |
| `2026.10.10-docx-2` | dev bucket | 2026-10-17, tagged | 11,138 | about 6.3 GB | |
| `2026.10.10-docx-2` | prod bucket | not yet: `not yet superseded` (dry run 2026-11-03), until prod holds `docx-7` | 11,138 listed | about 6.3 GB | |
| `2026.10.12-docx-3` | dev bucket | 2026-10-20, tagged | 12,713 | about 7.5 GB (hsld26 4,973 objects, 2.5 GB; hspf26 4,440, 1.3 GB; hspolicy26 3,193, 3.5 GB; openev 107, 198.9 MB) | |
| `2026.10.12-docx-3` | this machine | 2026-10-20, deleted | 12,713 | about 7.5 GB | |
| `2026.10.12-docx-3` | prod bucket | not yet: the Terraform applied 2026-11-03; `not yet superseded` (dry run 2026-11-03), until prod holds `docx-7` | 12,713 listed | about 7.5 GB | |
| `2026.10.18-docx-5` | dev bucket | 2026-10-22, tagged | 12,713 | about 7.5 GB (hsld26 4,973 objects, 2.5 GB; hspf26 4,440, 1.3 GB; hspolicy26 3,193, 3.5 GB; openev 107, 200.7 MB) | |
| `2026.10.18-docx-5` | this machine | 2026-10-22, deleted | 12,713 | about 7.5 GB | |
| `2026.10.18-docx-5` | prod bucket | not yet: `not yet superseded` (dry run 2026-11-03), until prod holds the installed build's version, `docx-9` ([evidence-search runbook](../runbooks/evidence-search.md#promoting-the-pilot-to-prod), item 10) | 12,713 listed | about 7.5 GB | |
| `2026.10.20-docx-6` | dev bucket | 2026-11-05, tagged | 16,299 | about 9.8 GB (hsld26 6,417 objects, 3.3 GB; hspf26 5,429, 1.6 GB; hspolicy26 4,345, 4.7 GB; openev 108, 200.7 MB) | The first lifecycle run's check (2026-11-06): 10,000 expired (all of hsld26, 3,583 of hspf26), 6,299 still current and tagged (hspf26 1,846, hspolicy26 4,345, openev 108), queued under the same rule. Checked again 2026-11-08: all 16,299 expired. The 32-day check falls about 2026-12-08 |
| `2026.10.20-docx-6` | this machine | not yet: kept while `v1-e32-t49` replays the coach's sample from it | | | |
| `2026.10.20-docx-6` | prod bucket | not yet: as `docx-5`, after prod holds `docx-7` | 12,713 listed | about 7.5 GB | |

## Reading it from a shell

The store holds no personal data, so these are safe to run and to paste:

```bash
jq -r '.outcome' ~/.debate-research/dev/parsed/hsld26/2026.09.20-docx-1/index.jsonl | sort | uniq -c
jq -r '"\(.reason) \(.source_format)"' ~/.debate-research/dev/parsed/hsld26/2026.09.20-docx-1/failures.jsonl | sort | uniq -c
jq -r '.cluster_id' ~/.debate-research/dev/parsed/hsld26/2026.09.20-docx-1/occurrences.jsonl | sort -u | wc -l
jq -r '.fingerprint_version' ~/.debate-research/dev/parsed/hsld26/2026.09.20-docx-1/occurrences.jsonl | sort | uniq -c
```

The last line prints one version and the number of rows. Two versions would mean a half-written
file, which the atomic rename rules out.

Cards with no tag, by completeness, in a `2026.10.10-docx-2` directory (about a minute for a
caselist, because it reads every card):

```bash
find ~/.debate-research/dev/parsed/hsld26/2026.10.10-docx-2/sha256 -name '*.jsonl' -print0 | xargs -0 jq -r 'select(.record == "document") | .document.cards[] | select(.tag == null) | .completeness' | sort | uniq -c
```

`caselist parse --caselist hsld26 --failures` lists the failures with their disclosure paths, read
from the manifests. Those paths name schools and team codes: that listing is for the terminal, and
its output is never pasted into a report, a document, an issue or a commit.
