# Session report: v1-e39-t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows

| | |
|---|---|
| Task | `v1-e39-t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows` — The first search after a cold start stays under 8 seconds as the index grows |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows` |
| Session status | PARTIAL: format 5 built, proved on dev's index and documented; ac3 is the operator's after the merge, so the Goal stays InProgress <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**PARTIAL: built, proved and documented; ac3 waits for the operator after the merge, so the Goal stays
InProgress.**

The PM ruled on the proposal on 2026-12-21: format 5 with a search half and a card half (Q2 A), no threads
(Q4 A), the card half loaded on demand (Q5 A). It is built test-first: 52 tests failed against the skeleton
first, and all 21 planted breaks in the integrity checks are caught. The two halves carry one index id and
are published, swapped and pruned as a pair. Each object keeps its sha256 on the function and both
digests at publish. A missing or failed card half refuses only a card page, copy or download, never a
search. The suppression list and the shrink guard act on the whole index, and the function reads formats
1 to 5.

**On dev's index** (`ff205f4a3c8344b2`, 2026-12-22), the finished code's proof answered all 798
searches, 81,944 cards and 678,171 occurrences exactly as the published file does. The search half
measures 528 MB of SQLite (360.6 MB zstd), the card half 107 MB (49.8 MB). By `v1-e39-t33`'s estimate the
first search's wait with the cold start goes from 7.60 s to about **5.02 s**, and crosses 8 s at
**3.057 GB** of today's layout, around **2027-06-21** at 64 MB a week. That is past Q1's 3.04 GB
(2027-06-20), so the PM's condition for returning to threads first is not met, but the margin is one day
and 0.03 s ([the measurement](#format-5-measured-on-devs-index-2026-12-22)). Only ac3, dev's format 5
round after the deploys, measures the wait itself.

**Before format 5 is deployed to an environment** (the runbook's "Moving the index to format 5"):
`v1-e39-t37`'s apply there, because SQLITE_BYTES_WARNING's 2.8 GB relies on 10,240 MB of storage.
Wednesday 2026-12-23's format 4 round and the Q3 gate as the PM ruled it. Then the function, then the run
image. GZIP_BYTES_WARNING is untouched (`v1-e39-t36`). No deploy, push or PR by the session.

## Proposal (before building)

### How it was measured, 2026-12-21

* **The object:** dev's current index, `ff205f4a3c8344b2`, format 3, published by the Wednesday run of
  2026-12-16. It is the same object `v1-e39-t32` and `v1-e39-t33` measured, so their figures apply to it
  as they are. The operator fetched it to `/tmp/t35-index`. The object's sha256 and the SQLite file's
  sha256 both matched the pointer. It holds 81,944 documents and 678,171 occurrences (273,390 on
  2026-10-20).
* **Dev has no format 4 index yet,** so `v1-e39-t33`'s ac2 is not measured. Every function figure below
  is `v1-e39-t33`'s estimate method, anchored on round two's parts on dev's function. Dev's format 4 round
  replaces the anchor when it exists.
* **Where:** the operator's Mac, in the worktree's virtual environment (SQLite 3.51.1, `backports.zstd`).
  The Mac was shared with other sessions (load average 58 at the start, 4 to 14 while measuring), so the
  decoder is timed by CPU time, not wall clock. Three runs each; the medians are used.
* **What ran:** each smaller layout was made from the published file into a new file: its tables
  rewritten, the FTS5 index's four shadow tables copied byte for byte, then `VACUUM`. It was compressed by
  the repository's own `compress_object` (format 4, zstd level 9), and the object decoded three times.
  The method costs nothing: the first layout, the published file less one index, came out at exactly the
  published bytes less that index's pages. Today's file compressed to 411,339,470 bytes, `v1-e39-t33`'s
  figure to the byte.
* **Nothing from the index was printed:** counts, sizes and times only. The scripts are
  [below](#the-measurement-scripts).

### Where today's 1.35 GB goes

From SQLite's `dbstat` and the columns' byte lengths, in MB:

| Part | MB | Share | What reads it |
|---|---:|---:|---|
| `documents.text` | 421.3 | 31.2% | Snippets, the card page |
| `search_data` (the FTS5 index) | 257.6 | 19.1% | Every search |
| `documents.formatting_spans` | 219.3 | 16.3% | The card page |
| `occurrences` | 146.3 | 10.8% | A search's representative, the card page, downloads |
| `documents.read_aloud` | 105.9 | 7.8% | The card page. It is `read_aloud_text(text, formatting_spans)`, and both are stored |
| `occurrences_by_source` (its index) | 51.8 | 3.8% | **Nothing.** No statement of the reader or the function uses it |
| `documents.font_size_spans` | 32.0 | 2.4% | The card page |
| `documents.cite` | 26.7 | 2.0% | The card page |
| The rest of `documents` (tag, keys, filters, counts) and its record overhead | 80.0 | 5.9% | Searches |
| The `(caselist, cluster_id)` index, `search_docsize`, the rest | 8.2 | 0.6% | Searches, the card page |

* **There is no trigram data.** The index never had a trigram table: `v1-e39-t13` measured one and it was
  not adopted.
* **Free space inside pages is small:** 65 MB of unused bytes in all, so a page size change would not help.
* **The occurrences repeat their source's fields.** 678,171 rows hold 33,495 distinct (source, disclosure)
  pairs. Within a pair, every column is the same except `completeness` (44 pairs differ) and `provenance`,
  the flag that the first five occurrences of a document keep their school, team, tournament and round. When
  `provenance` is 0, exactly ten columns are empty: side, school, team code, tournament, round, the four camp
  columns and the OpenEv id.

### The growth

The weekly sync records hold no index sizes, so the growth comes from the index itself: each document's
`first_seen`. At today's 16,467 bytes a document:

| Weeks | Documents a week | MB a week |
|---|---:|---:|
| The last six (2026-11-09 to 2026-12-15) | 3,989 | 65.7 |
| The fall, 2026-09-07 to 2026-12-15 (15 weeks) | 4,795 | 79.0 |

Occurrences add bytes to documents already there as well, so these are lower bounds. The figures below use
the spec's **64 MB a week** and show **80 MB a week** beside it. At those rates today's layout reaches:

| Date | At 64 MB a week | At 80 MB a week |
|---|---:|---:|
| 2027-04-25, after the TOC | 2.53 GB | 2.82 GB |
| **2027-06-20, after the NSDA national tournament, when disclosure stops** | **3.04 GB** | **3.46 GB** |
| 2027-07-31, the site's season end (`seasonEnd`) | 3.42 GB | 3.93 GB |

### The estimate

`v1-e39-t33`'s method, with each part scaled by what drives it:

* reading the object and its sha256: 2.636 ms per MB of object (round two: 886 + 434 ms for 500.7 MB);
* unzstd: `v1-e39-t33`'s 2,322 ms for today's object, times the layout's decode CPU over today's 1.340 s;
* file writes: 1.136 ms per MB of SQLite (round two: 1,533 ms for 1,349 MB);
* the manifest and the open, 76 ms; the query and the rest of the request, 300 ms; the cold start, 2,280 ms.

A layout's wait grows with the index in proportion to today's layout, so "8 s at" is the size of
**today's layout** at which it crosses, the figure the weekly run reports and the growth above uses. Its
date is at 64 MB a week from 2026-12-17, then at 80.

**The network floor.** The serial estimate assumes the bucket delivers faster than the function works,
as it does today. With threads, or once the work per MB is small, a load cannot be shorter than the object
takes to arrive: at the raised quota of 1,250 Mbps (156 MB/s) and, if a single stream does not reach it,
at 625 Mbps. Round two cannot tell which: its 10.6 s load needed only 47 MB/s. Dev's format 4 round will
show it in its *reading the object* part.

### The options, on today's index

**(b) A smaller index, the same content.** Each row adds to the one above. In b1 to b5 no search result,
card or occurrence changes; this was proved, not argued, under [the proof](#the-proof-that-nothing-a-student-sees-changes).

| Layout | SQLite MB | zstd MB | Decode CPU (s) | Load | First search | With the cold start | 8 s at | Date, 64 / 80 MB a week | Network floor, 1,250 / 625 Mbps |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| Today, format 4 | 1,349.3 | 411.3 | 1.340 | 5.02 | 5.32 | **7.60** | 1.46 GB | 2026-12-29 / 12-26 | 2.63 / 5.27 |
| b1: no `occurrences_by_source` | 1,297.6 | 406.6 | 1.346 | 4.95 | 5.25 | 7.53 | 1.48 GB | 2026-12-31 / 12-28 | 2.60 / 5.20 |
| b2: and no stored `read_aloud` | 1,191.3 | 397.3 | 1.342 | 4.80 | 5.10 | 7.38 | 1.53 GB | 2027-01-05 / 01-01 | 2.54 / 5.09 |
| b3: and occurrences by source | 1,068.7 | 384.5 | 1.288 | 4.54 | 4.84 | 7.12 | 1.62 GB | 2027-01-15 / 01-09 | 2.46 / 4.92 |
| b4: and compact formatting spans | 917.3 | 358.8 | 1.019 | 3.83 | 4.13 | **6.41** | 1.92 GB | 2027-02-17 / 02-05 | 2.30 / 4.59 |
| b5: and text and spans compressed row by row | 630.2 | 411.3 | 0.600 | 2.92 | 3.22 | **5.50** | 2.54 GB | 2027-04-26 / 03-31 | 2.63 / 5.27 |

What each step is, and what it saves:

* **b1, drop `occurrences_by_source`:** -51.8 MB of SQLite, -4.7 MB of zstd. It is never read.
* **b2, `read_aloud` not stored:** -106.3 MB and -9.3 MB. The function computes it on the card page with the
  build's own `read_aloud_text`, from the stored text and spans. On today's index all 81,944 documents give
  back the stored value exactly, at 0.26 ms each. The FTS5 index still holds its words: the full-text
  table's content becomes a view that gives the text and leaves the other three columns empty, which only
  a snippet of the text ever reads.
* **b3, occurrences by source:** -122.6 MB and -12.8 MB. A `sources` table holds each (source, disclosure)
  pair's fields once (33,495 rows). An occurrence keeps its document, ordinal, location, `completeness` and
  `provenance`, and the ten provenance fields are read as empty when its `provenance` is 0, as they are
  stored today. Grows best: occurrences grew 2.5 times since October, documents 1.8.
* **b4, compact spans:** -151.4 MB and -25.8 MB. `[["UNDERLINE",0,15],["HIGHLIGHT",9,22,"cyan"]]` becomes
  one letter per kind, each start as the step from the last, and the length. All 81,944 documents' spans
  come back as the same JSON, to the byte.
* **b5, row compression:** -287.0 MB of SQLite, and **+52.6 MB** of zstd: compressed rows do not compress
  again, so the object is back at today's 411 MB. It pays because decoding and writing follow the SQLite
  bytes, not the object's. A snippet and a card decompress their own row: 1.6 ms more at the 95th
  percentile of a 60-result search, on the Mac.
* **Not offered, a smaller FTS5 index:** without positions (`detail=column`) it is 97.0 MB, not 257.6, but
  a quoted phrase could no longer be searched. That changes results, so it is a figure, not an option.

**(c) A split index.**

* **By caselist or event, loaded on demand** (as the earlier seasons are). The search form defaults to
  *Any event* and *Any caselist*, so a default first search needs every part, and waits what it waits
  today. Ranking would change too: FTS5 weighs a word by how rare it is in its own table, so a word's
  weight would differ part by part, and merging their orders is not today's order. Only a first search
  filtered to one event gains: policy (with the camp files) is 49.8% of the text and spans, LD 28.6%, PF
  21.6%. **Not recommended.**
* **By recency** (say, the last eight weeks, 38% of today's documents): the same two problems. **Not
  recommended.**
* **c3: by what a page reads, on demand.** The *search half* holds what a search reads: the FTS5 index,
  each document's keys, filters, tag, short cite, text and counts, and each document's representative
  occurrence with its source. The *card half* holds what only a card page, a copy or a download reads: the
  cite, spans, font sizes, completeness, last seen, and every occurrence. The first search loads the search
  half only. The first card page, copy or download on an environment also loads the card half. The same
  798 searches as below give the same rows from the search half alone.

| Layout | SQLite MB | zstd MB | Decode CPU (s) | Load | First search | With the cold start | 8 s at | Date, 64 / 80 MB a week | Network floor, 1,250 / 625 Mbps |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| c3 on b4, the search half | 764.9 | 306.4 | 0.880 | 3.28 | 3.58 | 5.86 | 2.25 GB | 2027-03-25 / 03-06 | 1.96 / 3.92 |
| c3 on b4, the card half | 184.8 | 49.5 | 0.171 | 0.71 | | | | | 0.32 / 0.63 |
| **c3 on b5, the search half** | 509.9 | 354.5 | 0.458 | 2.38 | 2.68 | **4.96** | **3.12 GB** | **2027-06-29 / 05-21** | 2.27 / 4.54 |
| c3 on b5, the card half | 128.9 | 56.6 | 0.127 | 0.59 | | | | | 0.36 / 0.72 |

The card half's load is what an environment's first card page adds today: 0.6 to 0.7 s, and 1.2 to 1.5 s at
3.04 GB. A card page as an environment's very first request waits for both halves, about 3.0 s today against
5.0 s now.

**(a) Threads** that overlap reading, decoding and writing. The function has about 1.16 CPUs, so threads
mostly overlap the waits. `v1-e39-t33` measured 5% with one hash, and estimated 14% at best:

| Threads on | With the cold start, 5% / 14% | 8 s at, 5% / 14% | Date at 64 MB a week, 5% / 14% |
|---|---|---|---|
| Today, format 4 | 7.34 / 6.89 | 1.54 / 1.70 GB | 2027-01-06 / 01-24 |
| b4 | 6.22 / 5.87 | 2.02 / 2.23 GB | 2027-02-28 / 03-23 |
| c3 on b4 | 5.69 / 5.40 | 2.37 / 2.62 GB | 2027-04-07 / 05-04 |
| c3 on b5 | 4.84 / 4.63 | 3.29 / 3.63 GB | 2027-07-17 / 08-23 |

More memory would give threads more CPUs (Lambda gives about 2.3 at 4,096 MB), but ADR-0019 (a) 1 fixes
2,048 MB, Terraform is outside this task's packages, and the load would then wait on the network floor
above. It is not offered here; Q4 keeps it as the next step after a measurement.

### What each option does to the rest

| | Search results | Integrity checks | Shrink guard | Suppression list | Swap storage | Weekly run |
|---|---|---|---|---|---|---|
| (a) Threads | None | The same three; the refusal paths run across threads and need their own tests | None | None | None | None |
| (b) b1 to b4 | **None (proved)** | The same: the object's sha256 and both sizes on the function, zstd's checksum, both sha256s at publish | None: it compares the manifests' documents store by store, which do not change | None: each occurrence's source digest and disclosure, the two values the list is checked against, are read from `sources` and are the same (proved) | 32% smaller | Format 5. The writer lays out the new tables; publish and the function as today |
| (b) b5 | **None (proved)** | As b1 to b4, and each compressed row's own zstd frame | None | None | 53% smaller | As b4; compressing the object takes 3.2 s, not 5.6 |
| (c) by caselist or recency | **Changed order and counts**, a PM ruling | One more object per part | Per part | Every part reads the one list | About today's | One file and object per part |
| (c3) search and card halves | **None (proved)**; a first card page waits 0.6 to 0.7 s more | Each half's object checked as today's one is; publish checks both digests of both halves | None: one manifest, its counts as today | Searches and counts read the search half's representatives; the card page, copy and download read the card half's occurrences; the same list | 30% (b4) or 53% (b5) smaller than today | Two files and two objects, both uploaded and checked before the manifest and the pointer |

Every format change ships as format 4 did: the function first, then the run image, then a Wednesday run
publishes it. The function keeps reading formats 1 to 4, the earlier seasons' indexes stay on their format
until each is rebuilt, and the runbook's rollback check moves to 5.

### The storage line comes first

ADR-0019 (c) 6 puts the line at about 2 GB of SQLite for a same-size swap in 4,096 MB of `/tmp`. Since
`v1-e39-t18`, an environment that served a search of an earlier season also holds that season's index
(t18 estimated up to 0.90 GB). At a weekly swap an environment can then hold the live index, the incoming
one and the season's:

| Layout | `/tmp` full at, no season held | With a season held |
|---|---|---|
| Today | 2.15 GB (2027-03-14) | **1.70 GB (2027-01-24)** |
| b4 | 3.16 GB (2027-07-02) | 2.71 GB (2027-05-14) |
| c3 on b4, both halves | 3.05 GB (2027-06-21) | 2.60 GB (2027-05-02) |
| b5, or c3 on b5 | 4.6 GB (December 2027) | 4.1 GB (October 2027) |

The season rows assume a season's index is rebuilt in the same layout. With a season held, today's layout
fills `/tmp` at about the weekly warning's own 1.7 GB (`SQLITE_BYTES_WARNING`), set on 2026-10-22 before
seasons were held. When the disk is full the incoming file is refused and deleted, and the environment
keeps serving the old index while every recheck downloads again. Today's index is 1.35 GB, so this is
about five weeks out, and a format 5 is unlikely to be published on dev and prod before then.

### Questions for the PM

**Q1. Which size must stay under 8 s?** The spec says the end of the 2026-27 season at 64 MB a week.
* (A) **3.04 GB, at 2027-06-20**, after the national tournament, when disclosure stops. **Recommended:**
  no caselist grows after it, and the season's caselists leave the default index when the next season
  starts.
* (B) 3.42 GB, the site's season end of 31 July.
* (C) 2.53 GB at the TOC, with the rest planned in the spring.

**Q2. Which change?**
* (A) **Format 5: b1 to b5 with the search and card halves (c3 on b5).** About 4.96 s with the cold start
  today; 8 s at about 3.12 GB, around 2027-06-29 at 64 MB a week (2027-05-21 at 80). `/tmp` lasts into the
  next season. No result changes and no check is dropped. **Recommended:** it is the only option estimated
  to reach Q1 (A). Q3 is the risk in it.
* (B) Format 5 without the halves (b1 to b5): one object, a simpler holder. 5.50 s; 8 s at 2.54 GB, around
  2027-04-26. A second step would be needed in the spring.
* (C) b1 to b4 only: 6.41 s; 8 s at 1.92 GB, around 2027-02-17.
* (D) Threads only: 8 s at 1.54 to 1.70 GB, in January.

**Q3. Row compression and the network.** Row compression makes the search half's object larger (354.5 MB
against 306.4) and its work smaller, so which half is faster depends on how fast the bucket delivers to one
environment, which nothing has measured. Dev's format 4 round cannot settle it: a 5.0 s load of 411 MB needs
only 82 MB/s. The search half's load, by the bucket's speed:

| The bucket delivers | 78 MB/s (625 Mbps) | 100 MB/s | 125 MB/s | 156 MB/s (1,250 Mbps) |
|---|---:|---:|---:|---:|
| Search half of b4 | 3.93 s | 3.28 s | 3.28 s | 3.28 s |
| Search half of b5 | 4.54 s | 3.54 s | 2.84 s | 2.38 s |

Row compression is faster above about 108 MB/s and slower below it, by at most 0.6 s.
* (A) **Build it in.** **Recommended:** it gains up to 0.9 s where it wins, loses at most 0.6 s where it
  loses, and halves `/tmp` either way. Format 5's round under ac3 measures the bucket's speed in its
  *reading the object* part. If the load waits on the bucket, the next step is reading the object in
  parallel ranges, not another layout.
* (B) Leave it out: the smaller object, the safer choice if the bucket gives under about 100 MB/s.

**Q4. Threads.**
* (A) **Not in this change.** Measure format 5 on dev with t32's blocks (ac3), and add threads, or ask for
  more memory, only if that round is over 8 s or the growth runs at 80 MB a week. **Recommended:** at most
  5 to 14% here, and they would make the halves' refusal paths harder to get right.
* (B) In this change.

**Q5. The card half's wait.** An environment's first card page, copy or download loads the card half: about
0.6 to 0.7 s today and 1.2 to 1.5 s at 3.04 GB, under 8 s even with a cold start.
* (A) **Load it on demand with no extra line on the page. Recommended.**
* (B) Show "Loading the card..." while it loads, as an earlier season's first search does.

**Q6. `/tmp` before format 5 arrives.** With a season held, today's layout fills it at about 1.70 GB,
around 2027-01-24.
* (A) **A stopgap now, outside this task:** raise the function's ephemeral storage from 4,096 to 10,240 MB.
  It is one Terraform value, fixed by ADR-0019 (a) 1, applied by the operator; it costs a few cents a
  month at the pilot's use. **Recommended**, filed by the PM as its own E39 task.
* (B) Rely on format 5 reaching dev and prod before late January.
* (C) Let an environment drop a held season's index before it downloads a new current one.

**Q7. The weekly warning.** `SQLITE_BYTES_WARNING`, 1.7 GB, was set for two copies with no season held, in
today's layout.
* (A) **Set it in this change to the storage line of the new layout with a season held**, and say so in
  ADR-0019 (c) 6. `GZIP_BYTES_WARNING` is not touched (`v1-e39-t36`). **Recommended.**
* (B) Leave it as it is.

**Q8. The scope.** The spec's packages cover the change, as `v1-e39-t33`'s did, except three test-side places
t33 also needed: `debate_core.testing` (the published index the tests share), `tests/architecture` and
`tests/scripts`.
* (A) **Widen the spec to those three. Recommended.**
* (B) Keep the spec, and record them as deviations.

**Q9. The copy of the index.** Under policy versions 1.18 and 1.19 a restored working copy lasts the
length of its step, and this step, the proposal's measuring, is done.
* (A) **Delete it now, and fetch it again to measure the finished code on it**, as `v1-e39-t33` did.
  **Recommended.**
* (B) Keep it until the build is measured.

### The PM's rulings of 2026-12-21

* **Q1: A.** 3.04 GB, at 2027-06-20, must stay under 8 s with the cold start.
* **Q2: A.** Format 5, with the search and card halves. Conditions: both halves carry one index id and
  are published and swapped as a pair; each object keeps its integrity checks (the object's sha256 on the
  function, both digests at publish); a failed or missing card half gives a clear refusal on the card page
  and never breaks search; the suppression list and the shrink guard act on the whole index; the function
  reads formats 1 to 5. The proof on 798 searches, 81,944 cards and 678,171 occurrences is kept as a
  repeatable check.
* **Q3: A,** on one condition: Wednesday 2026-12-23's run should publish format 4, and the operator then
  measures `v1-e39-t33`'s round. If that round shows the bucket under about 108 MB/s, the session stops and
  brings Q3 back before format 5 is published.
* **Q4: A.** No threads in this change.
* **Q5: A.** The card half loads on demand, with no extra line on the page.
* **Q6: A.** The PM files the ephemeral storage task (4,096 to 10,240 MB) separately; no Terraform here.
* **Q7: A.** `SQLITE_BYTES_WARNING` is set to the new layout's storage line with a season held.
  `GZIP_BYTES_WARNING` stays with `v1-e39-t36`, and the run record's `gzip_bytes` is the sum of the two
  objects.
* **Q8: A.** `debate_core.testing`, `tests/architecture` and `tests/scripts` added to the spec's
  `constraints.packages` by this session (a comment above the list records the ruling).
* **Q9: A.** The operator deletes the copy now; the fetch block comes again when the finished code is ready
  to measure.
* The acceptance criteria are unchanged. ADR-0019 (c) 7 is corrected, and the runbook says the order:
  the function first, then the run image. Tests are shown failing first. The whole affected set runs to
  the end before the report and after any sync. No deploys; no pull request.

### The PM's rulings of 2026-12-21, Q10 to Q12

Asked once the build and its documents were done, before the real-index measurement:

* **Q10: A.** The copy of the index from the proposal is deleted now, and the proof fetches afresh. The
  report records that the copy outlived Q9's ruling (below, [the copy](#the-copy-that-outlived-q9)), and
  the proof's own copy is deleted in the same sitting, after a stop too.
* **Q11: A, with one case tightened.** The object's bytes over the whole load are a lower bound on the
  bucket's speed. At or above 108 MB/s, go on. Below it with *reading the object* the largest part, stop
  and bring Q3 back. Below it with another part largest, go on only if *reading the object* is under a
  quarter of the load, else bring the parts line to the PM. The runbook says so, and why the reading time
  alone is not the bucket's speed.
* **Q12: B.** `v1-e40-t16`'s prod publish is running on the same Mac: its restore from the dev bucket (15
  to 20 GB) tonight, a full index build and the prod upload tomorrow. It does not change dev's
  `current.json`, but it takes the network, the CPU and the disk. The proof runs only when none of its
  steps and no pytest job is running, and the Lambda image is pulled in the same window. Dev's index is
  `ff205f4a3c8344b2` until Wednesday's 06:00 CT run replaces it with format 4; a proof not run by Tuesday
  night waits for that run and uses the new index.
* **The deviation** (`scripts/first_search_wait.py` also prints the size at which 8 s is reached):
  accepted, with the old line kept.
* **The order:** format 5's deploy to dev waits for `v1-e39-t37`'s dev apply, since the 2,800,000,000
  warning needs 10,240 MB; the runbook says so ahead of the function's deploy. If `v1-e39-t37` merges
  first, sync and run the whole affected set again.
* **The risk:** one day of estimated margin is not a pass. If the real index puts the crossing before
  2027-06-20, the figures and Q4's threads go to the PM before the report.

### The copy that outlived Q9

Q9 ruled the proposal's copy deleted on 2026-12-21. It was not: on 2026-12-21 at 22:24 `/tmp/t35-index`
still held **9.1 GB**: the published object (500,731,041 bytes), its decompressed SQLite file
(1,349,345,280 bytes), a zstd copy (411,339,470 bytes), the pointer, the manifest, the 24 run records and
the measured layouts. Its files were written between 20:38 and 20:56 that day. The session had sent the
delete block at the end of the proposal and did not ask whether it had run. **Deleted at
2026-12-22T04:32:05Z** (22:32 CT on 2026-12-21) by the operator's run of the delete block (Q10); `ls`
then reported `No such file or directory`. `rm -r` stopped once to ask about the read-only SQLite file,
and the operator answered yes; the proof's delete block uses `rm -rf` on its one fixed path.

### A correction found while planning the build

**The search half needs every occurrence, not only each document's representative.** The proposal's
search half held the representatives alone. But a search under a suppression list, as every search on the
function is, reads all of a result's occurrences to count the files and teams that survive the list
(`EvidenceSearchService._hit`, `surviving_counts`). So in the build every occurrence and every source go
in the search half, and the card half holds only what a card page alone reads: the cite, the spans, the
font sizes, the completeness and the last-seen date. The normalized occurrences and sources are small, so
the search half grows by about 18 MB of SQLite (16.1 + 7.6 MB in all, against 1.9 + 3.6 MB of
representatives), and the card half shrinks by as much. By the same estimate that moves the wait with the
cold start from about 4.96 s to about 5.0 s, and the 8 s crossing from 3.12 GB to about 3.05 GB: still at
Q1's 3.04 GB, with almost no margin. The finished code is measured on the real index before the report,
and these figures are replaced by that measurement.

### The proof that nothing a student sees changes

Run on the Mac against the published file, read-only:

* **Searches:** the reader's own `MATCH_STATEMENT` and `COUNT_STATEMENT` on the published file, against the
  same statements adapted to the layout's tables. 399 expressions drawn from the index's own vocabulary
  (200 single terms spread across document frequency, 100 pairs of terms, 99 two-word phrases), each with no
  filter and with event, side and first-seen filters: **798 searches, 197,139 rows, every row the same**,
  order and snippet included. The same on b3, on b3 compressed by row, and on both search halves.
* **Cards:** every document's fields as `DOCUMENT_STATEMENT` returns them, with `read_aloud` recomputed:
  **81,944 the same, 0 different**, on b3 and on b3 compressed by row.
* **Occurrences:** every occurrence as `OCCURRENCES_STATEMENT` returns it: **678,171 the same, 0
  different**, on b3 and on b3 compressed by row.
* **Spans:** b4's compact spans decoded back to the stored JSON: **81,944 the same, 0 different.**

### Format 5 measured on dev's index, 2026-12-22

The operator fetched dev's index again in a quiet window (no `v1-e40-t16` step and no pytest job
running) and ran the finished code's proof on it:
`scripts/search_index_format_five_proof.py`, which builds format 5 with the repository's own writer and
compares it with the published file. The index was `ff205f4a3c8344b2`, format 3, `.gz`, with both
digests matching the pointer. The proof took 235.5 s (192.4 s user, 32.5 s system) and exited 0.

* **Nothing a student sees changes:** 798 searches, 81,944 cards and 678,171 occurrences, all the same,
  0 different (197,139 rows compared).
* **Sizes:**

| File | SQLite bytes | zstd bytes | Decode CPU (s), one run |
|---|---:|---:|---:|
| Published, as format 4 | 1,349,345,280 | 411,339,470 | 2.700 |
| Search half | 528,052,224 | 360,643,953 | 0.940 |
| Card half | 107,184,128 | 49,848,714 | 0.126 |

The decode times are one run each, under `process_time`, and the published file's 2.700 s is twice the
proposal's three-run median of 1.340 s for the same object. So each half's unzstd is scaled by its ratio
to format 4's **in the same run**: the search half's 0.348 matches the proposal's 0.342 for its search
half. The card half's 0.047 is half its proposal ratio, so the card half is given as a range.

**By `v1-e39-t33`'s estimate on these sizes** ([model.py](#the-measurement-scripts), with 2.700 s as the
decode baseline):

| | Read and sha256 | unzstd | Writes | Load | First search | With the cold start | 8 s at | Date, 64 / 80 MB a week |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Format 4 | 1.08 | 2.32 | 1.53 | 5.02 | 5.32 | 7.60 | 1.46 GB | 2026-12-29 / 12-26 |
| **Format 5, search half** | 0.95 | 0.81 | 0.60 | **2.44** | 2.74 | **5.02** | **3.057 GB** | **2027-06-21** / 05-15 |
| Format 5, card half, on demand | 0.13 | 0.11 to 0.22 | 0.12 | 0.44 to 0.55 | | | | |

"8 s at" is in today's layout, as the weekly run reports it; in format 5's own bytes it is about
1.44 GB, both halves together.

**Against Q1:** the crossing is 3.057 GB, against 3.04 GB at 2027-06-20, so it is **not before
2027-06-20**, and the PM's condition for going back with Q4's threads before the report is not met. The
margin is what the proposal estimated: about 17 MB, one day at 64 MB a week, and 0.03 s (7.97 s at
3.04 GB). It is an estimate on measured sizes, not a measured wait. Only dev's format 5 round (ac3)
measures the wait. **Q4's conditions stand as ruled:** threads come back if that round is over 8 s, or if
the index grows at 80 MB a week, which would put the crossing at 2027-05-15. With threads at the measured
5% the crossing would be 3.22 GB (2027-07-09), and at t33's optimistic 14% it would be 3.55 GB (2027-08-15).

### The measurement scripts

Run with the worktree's `.venv/bin/python -I`, each under `scripts/hard_stop.py 115`, from a scratch folder
outside the repository; every file they wrote was under `/tmp/t35-index`. `anatomy.py` (the `dbstat` and
column table above) and the `first_seen` count are plain `SELECT`s of counts and lengths, not repeated here.

<details><summary>variant.py: one layout, from the published file</summary>

```python
"""Build one smaller layout of a search index from the published file, for measuring only.

variant.py <source.sqlite> <out.sqlite> [--drop-source-index] [--no-read-aloud] [--normalize]
           [--compact-spans] [--row-zstd] [--part search|card]

The FTS5 index is copied shadow table by shadow table, so its bytes, and every rank it gives, are the
published file's. Prints sizes only."""

import argparse
import json
import sqlite3
import time

from backports import zstd

ap = argparse.ArgumentParser()
ap.add_argument("source")
ap.add_argument("out")
ap.add_argument("--drop-source-index", action="store_true")
ap.add_argument("--no-read-aloud", action="store_true")
ap.add_argument("--normalize", action="store_true")
ap.add_argument("--compact-spans", action="store_true")
ap.add_argument("--row-zstd", action="store_true")
ap.add_argument("--part", choices=["search", "card"])
a = ap.parse_args()
t0 = time.time()

MASKED = (
    "side",
    "school",
    "team_code",
    "tournament",
    "round",
    "camp",
    "camp_year",
    "camp_event",
    "camp_file_title",
    "openev_id",
)
SOURCE_COLS = ("caselist", "snapshot", "last_snapshot", "attributed") + MASKED

c = sqlite3.connect(a.out, isolation_level=None)
for p in ("PRAGMA page_size = 4096", "PRAGMA journal_mode = OFF", "PRAGMA synchronous = OFF"):
    c.execute(p)
c.execute(f"ATTACH 'file:{a.source}?mode=ro&immutable=1' AS src")
c.execute("BEGIN")

EMPH = {}


def compact_spans(stored: str) -> str:
    out, prev = [], 0
    for item in json.loads(stored):
        e = EMPH.setdefault(item[0], str(len(EMPH)))
        start, end = item[1], item[2]
        piece = f"{e}{start - prev},{end - start}"
        if len(item) == 4:
            piece += "," + item[3]
        out.append(piece)
        prev = start
    return ";".join(out)


row_zstd = zstd.ZstdCompressor(level=9) if a.row_zstd else None


def big(value):
    return zstd.compress(value.encode(), level=9) if row_zstd else value


c.create_function("compact_spans", 1, compact_spans, deterministic=True)
c.create_function("big", 1, big, deterministic=True)

search_part = a.part == "search"
card_part = a.part == "card"

# documents
doc_cols = [
    "doc_id INTEGER PRIMARY KEY",
    "caselist TEXT NOT NULL",
    "cluster_id TEXT NOT NULL",
    "event TEXT NOT NULL",
    "camp TEXT",
    "tag TEXT",
    "cite TEXT",
    "short_cite TEXT",
    "read_aloud TEXT",
    "text",
    "completeness TEXT",
    "formatting_spans",
    "font_size_spans TEXT",
    "sides TEXT",
    "first_seen TEXT",
    "last_seen TEXT",
    "file_count INTEGER",
    "team_count INTEGER",
    "occurrence_count INTEGER",
]
names = [d.split()[0] for d in doc_cols]
drop = set()
if a.no_read_aloud:
    drop.add("read_aloud")
if search_part:
    drop |= {"cite", "read_aloud", "completeness", "formatting_spans", "font_size_spans", "last_seen"}
if card_part:
    drop |= {
        "caselist",
        "cluster_id",
        "event",
        "camp",
        "tag",
        "short_cite",
        "read_aloud",
        "text",
        "sides",
        "first_seen",
        "file_count",
        "team_count",
        "occurrence_count",
    }
kept = [(d, n) for d, n in zip(doc_cols, names) if n not in drop]
expr = {
    "text": "big(text)",
    "formatting_spans": "big(compact_spans(formatting_spans))"
    if a.compact_spans
    else "big(formatting_spans)",
}
c.execute("CREATE TABLE documents (" + ", ".join(d for d, _ in kept) + ")")
c.execute(
    "INSERT INTO documents SELECT "
    + ", ".join(expr.get(n, n) for _, n in kept)
    + " FROM src.documents ORDER BY doc_id"
)
if not card_part:
    c.execute("CREATE UNIQUE INDEX documents_key ON documents (caselist, cluster_id)")

# occurrences
reps = " WHERE ordinal = 0" if search_part else ""
if a.normalize:
    c.execute(
        "CREATE TABLE sources (source_id INTEGER PRIMARY KEY, source_sha256 TEXT NOT NULL, disclosure TEXT, "
        + ", ".join(SOURCE_COLS)
        + ")"
    )
    c.execute(
        "INSERT INTO sources (source_sha256, disclosure, "
        + ", ".join(SOURCE_COLS)
        + ") SELECT source_sha256, disclosure, "
        + ", ".join(f"max({x})" for x in SOURCE_COLS)
        + f" FROM src.occurrences{reps} GROUP BY source_sha256, disclosure "
        "ORDER BY source_sha256, disclosure"
    )
    c.execute("CREATE INDEX sources_key ON sources (source_sha256, disclosure)")
    c.execute(
        "CREATE TABLE occurrences (doc_id INTEGER NOT NULL, ordinal INTEGER NOT NULL, source_id INTEGER NOT NULL, "
        "first_element_index INTEGER, last_element_index INTEGER, completeness TEXT NOT NULL, provenance INTEGER NOT NULL, "
        "PRIMARY KEY (doc_id, ordinal)) WITHOUT ROWID"
    )
    c.execute(
        "INSERT INTO occurrences SELECT o.doc_id, o.ordinal, s.source_id, o.first_element_index, o.last_element_index, "
        f"o.completeness, o.provenance FROM src.occurrences AS o JOIN sources AS s ON s.source_sha256 = o.source_sha256 "
        f"AND s.disclosure IS o.disclosure{reps.replace('ordinal', 'o.ordinal')} ORDER BY o.doc_id, o.ordinal"
    )
    c.execute("DROP INDEX sources_key")
else:
    schema = c.execute("SELECT sql FROM src.sqlite_schema WHERE name = 'occurrences'").fetchone()[0]
    c.execute(schema)
    c.execute(f"INSERT INTO occurrences SELECT * FROM src.occurrences{reps} ORDER BY doc_id, ordinal")
    if not a.drop_source_index:
        c.execute("CREATE INDEX occurrences_by_source ON occurrences (source_sha256)")

# the FTS5 index, copied as it is
if not card_part:
    content = "documents"
    if a.no_read_aloud or search_part or a.row_zstd:
        content = "search_content"
        c.execute(
            "CREATE VIEW search_content AS SELECT doc_id, tag, NULL AS cite, NULL AS read_aloud, text FROM documents"
        )
    c.execute(
        "CREATE VIRTUAL TABLE search USING fts5(tag, cite, read_aloud, text, "
        f"content='{content}', content_rowid='doc_id', tokenize='porter unicode61 remove_diacritics 2')"
    )
    for shadow in ("search_data", "search_idx", "search_docsize", "search_config"):
        c.execute(f"DELETE FROM {shadow}")
        c.execute(f"INSERT INTO {shadow} SELECT * FROM src.{shadow}")
c.execute("CREATE TABLE index_info (key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)")
c.execute("INSERT INTO index_info SELECT * FROM src.index_info")
c.execute("COMMIT")
c.execute("DETACH src")
c.execute("VACUUM")
pages = c.execute("PRAGMA page_count").fetchone()[0]
by = dict(c.execute("SELECT name, sum(pgsize) FROM dbstat GROUP BY name").fetchall())
c.close()
print(
    json.dumps(
        {
            "out": a.out,
            "bytes": pages * 4096,
            "tables_mb": {
                k: round(v / 1e6, 1) for k, v in sorted(by.items(), key=lambda kv: -kv[1]) if v > 1e6
            },
            "seconds": round(time.time() - t0, 1),
        }
    )
)
```

</details>

<details><summary>measure.py: its object, and the decoder's CPU time</summary>

```python
"""Compress one SQLite file as format 4 does (the repo's own compress_object), and decode it three times.
Prints sizes and the decoder's CPU seconds; the decoded bytes are counted and dropped."""

import hashlib, json, os, sys, time
from pathlib import Path
from backports import zstd
from debate_core.integrations.local.search_index_object import compress_object

src = Path(sys.argv[1])
obj = Path(str(src) + ".zst")
if obj.exists():
    obj.unlink()
t = time.time()
compress_object(src, obj)
compress_s = time.time() - t
runs = []
for _ in range(3):
    d = zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max: 27})
    n = 0
    c0 = time.process_time()
    w0 = time.time()
    with obj.open("rb") as f:
        while chunk := f.read(1 << 20):
            n += len(d.decompress(chunk, 1 << 20))
            while not d.eof and not d.needs_input:
                n += len(d.decompress(b"", 1 << 20))
    runs.append((round(time.process_time() - c0, 3), round(time.time() - w0, 3)))
    assert d.eof and n == src.stat().st_size
print(
    json.dumps(
        {
            "sqlite": src.stat().st_size,
            "zst": obj.stat().st_size,
            "compress_s": round(compress_s, 1),
            "decode_cpu_s": [r[0] for r in runs],
            "decode_wall_s": [r[1] for r in runs],
        }
    )
)
if "--keep" not in sys.argv:
    obj.unlink()
```

</details>

<details><summary>compare.py: the proof</summary>

```python
"""Does a slim layout answer exactly as the published file does? compare.py <published> <variant> [--row-zstd]

Searches: the reader's own MATCH_STATEMENT and COUNT_STATEMENT on the published file, against the same
statements adapted to the variant's tables, for terms the index's own vocabulary gives (one term, two terms,
a two-word phrase), with and without filters; every row compared whole, snippet and order included.
Cards: every document's fields, read-aloud recomputed and spans decoded; every occurrence of every document.
Prints counts only."""

import json
import sqlite3
import sys

from backports import zstd

from debate_core.domain.search_index import decode_formatting_spans, read_aloud_text
from debate_core.integrations.local.search_index_reader import (
    COUNT_STATEMENT,
    DOCUMENT_STATEMENT,
    MATCH_STATEMENT,
    OCCURRENCES_STATEMENT,
)

published, variant = sys.argv[1], sys.argv[2]
row_zstd = "--row-zstd" in sys.argv
p = sqlite3.connect(f"file:{published}?mode=ro&immutable=1", uri=True)
v = sqlite3.connect(variant)
unbig = (lambda b: zstd.decompress(b).decode()) if row_zstd else (lambda s: s)
v.create_function("unbig", 1, unbig, deterministic=True)
if row_zstd:
    v.execute("DROP VIEW IF EXISTS search_content")
    v.execute(
        "CREATE VIEW search_content AS SELECT doc_id, tag, NULL AS cite, NULL AS read_aloud, unbig(text) AS text FROM documents"
    )

MASKED = (
    "side",
    "school",
    "team_code",
    "tournament",
    "round",
    "camp",
    "camp_year",
    "camp_event",
    "camp_file_title",
)
occ = (
    "o.doc_id, o.ordinal, s.caselist, s.source_sha256, s.disclosure, s.snapshot, s.last_snapshot, o.completeness, "
    "s.attributed, o.provenance, " + ", ".join(f"CASE WHEN o.provenance THEN s.{c} END" for c in MASKED)
)
join = (
    " FROM search JOIN documents AS d ON d.doc_id = search.rowid"
    " JOIN occurrences AS o ON o.doc_id = d.doc_id AND o.ordinal = 0 JOIN sources AS s ON s.source_id = o.source_id"
)
filters = MATCH_STATEMENT[MATCH_STATEMENT.index(" AND (:event") : MATCH_STATEMENT.index(" ORDER BY")]
V_MATCH = (
    "SELECT d.doc_id, d.caselist, d.cluster_id, d.event, d.camp, d.tag, d.short_cite, "
    "snippet(search, 3, :open, :close, :ellipsis, :tokens), d.file_count, d.team_count, "
    + occ
    + join
    + " WHERE search MATCH :expression AND rank MATCH :rank"
    + filters
    + " ORDER BY rank LIMIT :limit OFFSET :offset"
)
V_COUNT = (
    "SELECT d.doc_id, s.source_sha256, s.disclosure"
    + join
    + " WHERE search MATCH :expression AND search.rowid > :after"
    + filters
    + " ORDER BY search.rowid LIMIT :limit"
)

# terms from the vocabulary, spread over document frequency; never printed
p.execute("CREATE VIRTUAL TABLE temp.vocab USING fts5vocab(main, search, row)")
terms = [
    t
    for (t,) in p.execute(
        "SELECT term FROM temp.vocab WHERE doc >= 3 AND term GLOB '[a-z]*' ORDER BY doc DESC"
    )
]
step = max(1, len(terms) // 200)
picked = terms[::step][:200]
queries = [f'"{t}"' for t in picked]
queries += [f'"{a}" "{b}"' for a, b in zip(picked[::2], picked[1::2])]
queries += [f'"{a} {b}"' for a, b in zip(picked[1::2], picked[2::2])]
filter_sets = [
    dict(event=None, caselist=None, camp=None, side=None, first_seen=None),
    dict(event="POLICY", caselist=None, camp=None, side='"AFF"', first_seen="2026-10-01"),
]
base = dict(
    open="<b>", close="</b>", ellipsis="…", tokens=24, rank="bm25(8.0, 1.0, 3.0, 1.0)", limit=60, offset=0
)
same = differ = rows = 0
for q in queries:
    for f in filter_sets:
        args = dict(base, expression=q, **f)
        a = p.execute(MATCH_STATEMENT, args).fetchall()
        b = v.execute(V_MATCH, args).fetchall()
        ca = p.execute(COUNT_STATEMENT, dict(expression=q, after=0, limit=100000, **f)).fetchall()
        cb = v.execute(V_COUNT, dict(expression=q, after=0, limit=100000, **f)).fetchall()
        rows += len(a) + len(ca)
        if a == b and ca == cb:
            same += 1
        else:
            differ += 1
print("searches: same", same, "differ", differ, "rows compared", rows)

# every document's card fields
cols = [r[1] for r in v.execute("PRAGMA table_info(documents)")]
docs_same = docs_differ = 0
for row in p.execute("SELECT doc_id, caselist, cluster_id FROM documents"):
    want = p.execute(DOCUMENT_STATEMENT, row[1:]).fetchone()
    got = dict(zip(cols, v.execute("SELECT * FROM documents WHERE doc_id = ?", (row[0],)).fetchone()))
    text = unbig(got["text"])
    spans_stored = unbig(got["formatting_spans"])
    if ";" in spans_stored or (spans_stored and spans_stored[0].isdigit()):
        emph = {}
        raise SystemExit("decode the compact spans with the map the builder used")
    spans = decode_formatting_spans(spans_stored)
    rebuilt = (
        got["doc_id"],
        got["caselist"],
        got["cluster_id"],
        got["event"],
        got["camp"],
        got["tag"],
        got["cite"],
        got["short_cite"],
        read_aloud_text(text, spans),
        text,
        got["completeness"],
        spans_stored,
        got["font_size_spans"],
        got["sides"],
        got["first_seen"],
        got["last_seen"],
        got["file_count"],
        got["team_count"],
    )
    if rebuilt == want:
        docs_same += 1
    else:
        docs_differ += 1
print("documents: same", docs_same, "differ", docs_differ)

V_OCC = (
    "SELECT "
    + occ
    + ", o.first_element_index, o.last_element_index, CASE WHEN o.provenance THEN s.openev_id END"
    " FROM occurrences AS o JOIN sources AS s ON s.source_id = o.source_id ORDER BY o.doc_id, o.ordinal"
)
P_OCC = OCCURRENCES_STATEMENT.replace(" WHERE doc_id = ? ORDER BY ordinal", " ORDER BY doc_id, ordinal")
o_same = o_differ = 0
for a, b in zip(p.execute(P_OCC), v.execute(V_OCC)):
    if a == b:
        o_same += 1
    else:
        o_differ += 1
print("occurrences: same", o_same, "differ", o_differ)
```

</details>

<details><summary>model.py: every estimate in the tables</summary>

```python
"""t33's estimate, applied to each measured layout. Every constant is a measured figure:
round two's parts on dev's function (2026-12-17, mean of its two environments) and t33's format 4 estimate."""

from datetime import date, timedelta

MB = 1e6
PUBLISHED_SQLITE = 1349345280
READ_AND_OBJECT_SHA_MS_PER_MB = (886 + 434) / (500731041 / MB)  # reading + object sha256, per object MB
FN_UNZSTD_TODAY_MS = 2322  # t33: gunzip 6,830 ms x 0.34
MAC_DECODE_TODAY_S = 1.340  # this session, median, format 4 object of the same index
WRITES_MS_PER_MB = 1533 / (PUBLISHED_SQLITE / MB)
MANIFEST_OPEN_MS = 65 + 11
QUERY_MS, COLD_MS = 300, 2280
TARGET = 8000
STORAGE = 4096 * 1024 * 1024
SEASON_INDEX = 0.90e9  # t18's upper estimate of one earlier season's index, today's layout
GROWTH = {"64 MB/wk": 64e6, "80 MB/wk": 80e6}
START = date(2026, 12, 17)


def med(xs):
    return sorted(xs)[len(xs) // 2]


layouts = {  # name: (sqlite bytes, zst bytes, mac decode cpu runs)
    "today (format 4)": (1349345280, 411339470, [1.34, 1.338, 1.352]),
    "b1 no source index": (1297571840, 406603938, [1.332, 1.384, 1.346]),
    "b2 + no stored read_aloud": (1191313408, 397291659, [1.342, 1.471, 1.339]),
    "b3 + occurrences by source": (1068683264, 384540223, [1.276, 1.288, 1.316]),
    "b4 + compact spans": (917286912, 358778924, [1.019, 1.014, 1.03]),
    "b5 + per-row zstd": (630247424, 411342375, [0.6, 0.579, 0.627]),
    "c3 search half of b4": (764866560, 306363266, [0.897, 0.854, 0.88]),
    "c3 search half of b5": (509939712, 354533740, [0.45, 0.467, 0.458]),
    "c3 card half of b4": (184815616, 49533594, [0.18, 0.171, 0.17]),
    "c3 card half of b5": (128851968, 56570726, [0.143, 0.125, 0.127]),
}


def load_ms(sqlite, zst, runs):
    return (
        MANIFEST_OPEN_MS
        + READ_AND_OBJECT_SHA_MS_PER_MB * zst / MB
        + FN_UNZSTD_TODAY_MS * med(runs) / MAC_DECODE_TODAY_S
        + WRITES_MS_PER_MB * sqlite / MB
    )


def crossing(load_today, saving=0.0):
    slope = (
        (load_today - MANIFEST_OPEN_MS) * (1 - saving) / (PUBLISHED_SQLITE / 1e9)
    )  # ms per GB of today's layout
    return (TARGET - COLD_MS - QUERY_MS - MANIFEST_OPEN_MS) / slope


def when(gb, rate):
    return START + timedelta(weeks=(gb * 1e9 - PUBLISHED_SQLITE) / rate)


def floor_s(zst, mbps):
    return zst / (mbps / 8 * 1e6)


print(
    f"{'layout':30} {'SQLite MB':>9} {'zst MB':>7} {'load s':>6} {'first':>5} {'cold':>5} {'8 s at GB':>9} {'64/wk':>10} {'80/wk':>10} {'net floor 1250/625':>18}"
)
for name, (s, z, r) in layouts.items():
    L = load_ms(s, z, r)
    x = crossing(L)
    print(
        f"{name:30} {s / MB:9.1f} {z / MB:7.1f} {L / 1000:6.2f} {(L + QUERY_MS) / 1000:5.2f} {(L + QUERY_MS + COLD_MS) / 1000:5.2f} {x:9.2f} "
        f"{when(x, 64e6)!s:>10} {when(x, 80e6)!s:>10} {floor_s(z, 1250):8.2f}/{floor_s(z, 625):.2f}"
    )
print()
for name, saving in (
    ("threads, 1.16 vCPU, as measured (5%)", 0.05),
    ("threads, 1.16 vCPU, t33's optimistic 14%", 0.14),
):
    for base in ("today (format 4)", "b4 + compact spans", "c3 search half of b4", "c3 search half of b5"):
        L = load_ms(*layouts[base])
        x = crossing(L, saving)
        print(
            f"{name} on {base}: cold {(L * (1 - saving) + QUERY_MS + COLD_MS) / 1000:.2f} s, 8 s at {x:.2f} GB, {when(x, 64e6)} / {when(x, 80e6)}"
        )
print()
for name, (s, z, r) in layouts.items():
    if "card half" in name:
        continue
    parts = {
        "today (format 4)": 1,
        "c3 search half of b4": (764866560 + 184815616) / PUBLISHED_SQLITE,
        "c3 search half of b5": (509939712 + 128851968) / PUBLISHED_SQLITE,
    }
    ratio = parts.get(name, s / PUBLISHED_SQLITE)
    no_season = STORAGE / (2 * ratio) / 1e9
    with_season = (STORAGE / ratio - SEASON_INDEX) / 2 / 1e9
    print(
        f"storage {name:30} ratio {ratio:.3f}: full at {no_season:.2f} GB ({when(no_season, 64e6)}), with a season held {with_season:.2f} GB ({when(with_season, 64e6)})"
    )
print()
for rate in GROWTH.values():
    for end in (date(2027, 4, 25), date(2027, 6, 20), date(2027, 7, 31)):
        print(
            f"index at {end} at {rate / 1e6:.0f} MB/wk: {(PUBLISHED_SQLITE + rate * (end - START).days / 7) / 1e9:.2f} GB"
        )
```

</details>

### Seen on the way

* **`openev_id` is empty on every occurrence**, the camp occurrences with provenance included (7,855 rows
  with a camp, 0 with an OpenEv id). Format 3 (`v1-e39-t16`) added it so that a camp card's page links to
  OpenEv. See [follow-up work](#follow-up-work).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-first-searchs-wait-stays-under-8-s` | Done | Format 5 (the PM's Q2 A, with the search and card halves), built test-first. Its criterion passes: `uv run pytest packages/debate_api/tests packages/debate_core/tests -k "index_holder or cold or first_search or search_index"` → **486 passed** in 73.09 s (2026-12-21) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the proposal weighs threads, a smaller index and a split index with figures on today's index, says where each crosses 8 s, and is ruled on before any code | **PASS** | [The proposal](#proposal-before-building) (commit `ae39237`), measured on `ff205f4a3c8344b2`; ruled Q1 to Q9 on 2026-12-21 ([rulings](#the-pms-rulings-of-2026-12-21)), before the first line of code (`2f4d7e1`) |
| ac2, the ruled change built by tests shown failing first, with the index's integrity checks and the search's results as ruled; ADR-0019 (c) 7 says what the holder does | **PASS** | [Red, then green](#built-test-first); 21 of 21 planted breaks caught; [the proof on dev's index](#format-5-measured-on-devs-index-2026-12-22): 798 searches, 81,944 cards, 678,171 occurrences the same; ADR-0019 (c) 7 corrected (`d734a84`, figures `f981830`) |
| ac3, the first search's wait with the cold start on dev's function after the deploy, recorded beside t32's and t33's, under 8 s, with the size at which it crosses (operator records) | **NOT RUN** | Only after this branch merges: `v1-e39-t37`'s apply on dev, Wednesday's format 4 round and the Q3 gate, then the function and the run image deployed and a Wednesday run ([follow-ups](#operator-follow-ups)). No session can close it |
| Node: index load tests pass | **PASS** | 486 passed (above) |

**The Goal stays InProgress:** ac3 is the operator's, after the merge.

### Built test-first

* **Red** against the skeleton (`2f4d7e1`, format 5's names with format 4's behaviour):
  `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest <the new and changed tests>` →
  **52 failed, 49 passed, 17 errors** in 7.75 s. The round script's new line (`d734a84`), the same way:
  **7 failed, 10 passed**.
* **Green:** the same tests, all passing (656 in the targeted runs); the plan node's criterion, 486 passed.
* **Planted breaks:** 21, one at a time, each file restored byte for byte. All caught:

| Break | First failure |
|---|---|
| publish checks only the search half's object | `test_search_index_publish_refuses_a_card_object_the_manifest_does_not_record` |
| publish puts the search object's digest in the pointer's card field | `test_search_index_publish_writes_the_object_then_the_manifest_then_the_pointer` |
| a manifest's card half is not tied to format 5 | `test_a_manifest_records_a_card_half_from_format_five_and_never_before` |
| a pointer's card half is not tied to format 5 | `test_a_pointer_names_a_card_half_from_format_five_and_never_before` |
| compact spans step from the last end, not the last start | `test_compact_spans_read_back_to_the_same_spans_in_the_same_order` |
| the holder never checks an object's digest | `test_a_card_object_forged_to_its_sizes_is_refused_by_its_digest_alone` (added in `4728688`: on the first pass nothing caught it, because every tampered object also changed size) |
| a failed card half is fetched again at once | `test_a_failed_card_half_is_tried_again_after_the_recheck_interval_and_not_before` |
| a refused card half's file is left in the directory | `test_a_card_half_of_another_index_is_refused` |
| a pointer's card key is not checked | `test_a_pointer_whose_card_half_is_not_its_manifests_is_refused_before_anything_loads` |
| the manifest's card digests are not compared with the pointer's | the same, its other case |
| the reader attaches a card half the search half does not record | `test_the_reader_refuses_the_card_half_of_another_index` |
| the reader attaches any SQLite file as a card half | `test_the_reader_refuses_a_file_that_is_not_a_card_half_as_one` |
| format 5 reads provenance past the limit | `test_a_format_five_pair_answers_every_search_card_and_occurrence_as_format_four_does` |
| the writer lets a source's rows disagree | `test_the_writer_refuses_rows_of_one_source_that_a_shared_row_would_change` |
| the writer lets provenance past the limit through | the same, its other case |
| the writer stores any read-aloud text | `test_the_writer_refuses_a_read_aloud_text_its_spans_do_not_give` |
| the search half records another card half's digest | `test_the_search_half_records_the_card_halfs_sha256_so_its_id_names_the_pair` |
| a sources row is keyed by digest and disclosure alone | `test_the_writer_writes_format_five_as_a_search_half_and_a_card_half_beside_it`, at an assertion (it first crashed on a NOT NULL constraint, which is not a catch; the test now compares the rows) |
| a card without its card half says the search is unavailable | `test_a_card_page_without_its_card_half_answers_503_and_says_the_search_still_works` |
| the storage warning counts the search half alone | `test_index_stage_warns_past_each_of_adr_0019s_lines` |
| the prune plans around a pointer whose card object is not listed | `test_a_format_five_pointer_whose_card_object_is_not_listed_is_refused` |

### Checks before the report

Run on 2026-12-22 at HEAD after the measured figures went in:

| Check | Command | Result |
|---|---|---|
| The two SQLite 3.40 replays, in the function's base image | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest packages/debate_core/tests/integrations/local/test_search_index_sqlite_features.py packages/debate_core/tests/integrations/local/test_search_index_reader_sqlite_features.py -m slow -n 0` | **2 passed** in 13.84 s (image pulled 2026-12-22, created 2026-12-18) |
| Format | `uv run ruff format --check .` | 2,450 files already formatted |
| Lint | `uv run ruff check .` | All checks passed |
| Types, whole project as CI | `uv run --frozen pyright` | 0 errors, 0 warnings |
| Import contracts | `uv run lint-imports` | 23 kept, 0 broken |
| Thin handlers | `uv run python scripts/check_thin_handlers.py` | OK, 79 handlers within 25 statements |
| Specs | `uv run scripts/validate_specs.py` | OK: 764 files, 42 epics, 699 tasks, 23 releases |
| Command blocks | `uv run scripts/check_command_blocks.py --base origin/dev` | OK, 799 blocks in 315 files |
| Links | `uv run scripts/check_links.py` | OK, 4,505 links and anchors in 798 files |
| The whole affected set | see below | **524 files: 13,494 passed, 1 failed, fixed; slow step 43 passed after one fix** |

**The whole affected set, run to the end** (2026-12-22, 00:33 to 01:03 Central). **Corrected at the PM's
review:** it did not run after `v1-e40-t16`'s prod publish ended. The session saw that publish's
step 5 end at 00:33 and took it for the end of the publish, but step 6's uploads were running from 00:35,
for the whole run. No other pytest job was running. The results stand, since they passed under that
load:

1. `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` chose 524 of
   882 test files (13,495 tests) and was **stopped at its 600-second bound at 97%**, before the slow step.
   One `F` showed at about 10%, unnamed because the run was stopped before its summary.
2. So the same 524 files ran to the end in two halves, each under the bound, with CI's markers
   (`-n auto -m "not slow and not live"`), and then the script's own slow step (`run_slow_tests`) over the
   same list:
   * first 262 files: **1 failed, 5,453 passed** in 397 s.
     `test_search_pages_seasons.py::test_one_season_is_held_at_a_time` expected one file per held
     season, but under format 5 a season's card page also holds its card half. The test now says so,
     and also checks that the next season's search lets go of both halves. Planted break: with the card
     half's `unlink` and `_clear_leftovers` both disabled, it fails at that new assertion. With only the
     `unlink` disabled it passes, because the next holder's clearing deletes the file.
   * next 262 files: **8,041 passed** in 326 s.
   * slow step: **1 failed, 42 passed**.
     `test_evidence_search_scale.py::test_search_p95_on_a_synthetic_index_of_250000_documents` built
     synthetic cards whose read-aloud their spans did not give, which format 5's writer refuses. Each
     synthetic card now underlines its read-aloud stretch. Rerun: **43 passed** in 70 s (p95 231.5 ms on
     250,000 documents).
3. After the two fixes: both files again (24 passed), ruff, whole-project pyright (0 errors) and
   lint-imports (23 kept).

pytest's last-failed cache also named three `tests/integration/test_e2e_research.py` tests at 00:41, which
touch nothing this task changed. They passed alone, three times under 11 workers, and in the second half
above, so they are not counted as failures of this branch.

## Files changed

* **Format 5, `debate_core`:** the domain's card-half names, manifest and pointer fields and compact spans
  (`domain/search_index.py`); the writer (`integrations/local/search_index.py`), the reader with
  `attach_cards` (`search_index_reader.py`) and the object codec (`search_index_object.py`); the holder's
  card half on demand and `CardHalfUnavailable` (`application/search_index_holder.py`); build, publish,
  refresh and prune carrying the pair; the ports; `testing/search_index.py` (the published pair the tests
  share) and `testing/search_index_proof.py` (the proof, as a library).
* **The API:** `search_pages.py` and `download.py` refuse a card page, copy or download without its card
  half (503), and never a search.
* **The CLI:** `tub_index.py` reports both halves.
* **Scripts:** `scripts/search_index_format_five_proof.py` (new: the proof, repeatable on a real index);
  `scripts/first_search_wait.py` (the size at which 8 s is reached).
* **Tests:** new `test_search_index_format_five.py`, `test_search_index_holder_card_half.py`,
  `test_card_half_refusal.py`, `tests/scripts/test_search_index_format_five_proof.py`; the SQLite 3.40
  pins, the holder, publish, prune, stage, build and API tests changed for the pair; the smoke test
  builds, publishes and prunes a pair; `test_search_pages_seasons.py` and `test_evidence_search_scale.py`
  changed for format 5's halves and read-aloud check.
* **Docs:** ADR-0019 (c) 1, 2, 3 and 6 amended, (c) 7 corrected; `docs/runbooks/evidence-search.md`
  ("Moving the index to format 5": `v1-e39-t37`'s storage check and format 4's round with the Q3 gate
  first, then the function, then the run image); the cloud-run, scheduled-sync and removal runbooks;
  `docs/data/search-index.md` (format 5's two halves and the measured sizes), the manifest schema,
  `docs/data/evidence-search-pilot.md`, `docs/architecture/evidence-store-layout.md`,
  `docs/guides/search-index.md`.
* **The spec:** `constraints.packages` widened (Q8 A); the Goal's phase.
* **This report.**

## Deviations from the spec

* **`constraints.packages` widened** by `debate_core.testing`, `tests/architecture` and `tests/scripts`:
  the PM's ruling Q8 A, written into the spec with its comment.
* **The search half holds every occurrence and source**, not only each document's representative, as the
  proposal had it: a search under the suppression list counts every occurrence
  ([the correction](#a-correction-found-while-planning-the-build)). It cost about 18 MB of SQLite and one
  day of the proposal's margin, which the measurement confirms.
* **A `sources` row is one source, disclosure and snapshot** with its provenance, keyed by every column
  its rows share (`_SOURCE_KEY`), not by digest and disclosure alone: the parsed store gives a camp file
  one row per release with no disclosure, and a disclosure's rows may carry other last snapshots.
* **The compact spans name a heading `G`**, because `H` is a highlight.
* **FTS5's integrity check runs on a full-content copy** in the tests: format 5's content is a view that
  leaves cite and read-aloud empty, so the check compares the index with a copy holding every column
  (`test_search_index_full_text_index_is_the_one_its_full_content_builds`).
* **`ReaderStatements.count` is `result_count`**, since a `NamedTuple` field named `count` hides
  `tuple.count`.
* **The prune requires a format 5 pointer's card object in the listing** (`POINTER_NOT_IN_LISTING`
  otherwise), and publish returns the card object's key it wrote.
* **`scripts/first_search_wait.py` also prints the size at which 8 s is reached**, with its old 1.7 GB
  line kept: accepted by the PM on 2026-12-21.
* **Two runbook queries corrected on the way:** the removal check, which needs `sources` on format 5, and
  the Logs Insights load filter, which would also have matched the card half's line.
* **Two tests the affected set reached were changed for format 5**: the season page's "one season at a
  time" now counts a season's two halves, and the scale test's synthetic cards underline their
  read-aloud ([the affected set](#checks-before-the-report)). Neither changes what a student sees.
* **The copy of the index outlived Q9's ruling** by 2.5 hours ([the copy](#the-copy-that-outlived-q9)).

## Decisions and assumptions

* **"Trigram data" in the brief:** the index has none, so (b) weighs the tables and columns it has.
* **No dev measurement of format 4 exists** (dev's index is still format 3), so `v1-e39-t33`'s estimates
  are the anchor, as the spec allows.
* **The growth rate:** the spec's 64 MB a week, with 80 beside it, from the index's own `first_seen` dates,
  since the sync records carry no index sizes.
* **The season's end:** 2027-06-20, after the national tournament, offered to the PM as Q1.
* **The earlier season's index held beside a swap:** `v1-e39-t18`'s upper estimate of 0.90 GB, scaled to
  each layout as if rebuilt in it.

## Operator follow-ups

**Done, 2026-12-21:** dev's index fetched to `/tmp/t35-index` (the first fetch was deleted before it was
measured: the session had put the delete block in the same message, so it was fetched again).

**Done, 2026-12-22T04:32:05Z:** the proposal's copy deleted, 2.5 hours after Q9's ruling
([the copy](#the-copy-that-outlived-q9)).

**Done, 2026-12-22, in a quiet window (Q12):** dev's index fetched again and the proof run on it
([the measurement](#format-5-measured-on-devs-index-2026-12-22)). The proof's copy (about 4 GB) was
deleted in the same sitting at **2026-12-22T06:05:05Z**, after the proof had exited 0; `ls` then reported
`No such file or directory`. No copy of the index remains on the Mac.

**Done, 2026-12-22:** the Lambda base image pulled, `public.ecr.aws/lambda/python:3.12`, arm64, created
2026-12-18T06:40:50Z, digest `sha256:ac81fb445707cc12a7779355c6665683dbe1b52df528b67d87965cce11726fc1`.

**Still to do, after this branch merges (ac3; the runbook's [Moving the index to format
5](../runbooks/evidence-search.md#moving-the-index-to-format-5) has every command):**

1. `v1-e39-t37`'s apply on dev: the function's ephemeral storage must read `10240`.
2. Wednesday 2026-12-23's run publishes format 4. Measure `v1-e39-t33`'s round, then read the Q3 gate as
   the PM ruled it (Q11). Below the gate, stop and bring Q3 back before format 5 is published.
3. Deploy the function first, then the run image. A deploy is the operator's, never the session's.
4. The next Wednesday run publishes format 5. Then measure its round by `v1-e39-t32`'s blocks: the first
   search's wait with the cold start, beside t32's and t33's figures, under 8 s, with the size at which
   8 s is reached. Over 8 s, or growth at 80 MB a week, brings Q4's threads back to the PM.
5. Then set the Goal to Succeeded.

## Follow-up work

* **`openev_id` is empty on every occurrence of dev's index** (E39, after `v1-e39-t16`). 7,855 camp
  occurrences keep their provenance, and none has an OpenEv id, so no camp card's page can link to OpenEv.
  Format 3 added the column; either the build is not given the ids, or the camp store has none. Worth a
  look before format 5 copies the column into `sources`.
* **`/tmp` with an earlier season held** fills at about 1.70 GB of today's layout (Q6): filed by the PM as
  `v1-e39-t37` (ephemeral storage 4,096 → 10,240 MB). Format 5's deploy to an environment waits for its
  apply there; SQLITE_BYTES_WARNING's 2.8 GB relies on it.
* **Dev's format 5 round (ac3)** decides Q4: if it measures over 8 s with the cold start, or the index
  grows at 80 MB a week (the crossing would then be 2027-05-15), threads come back to the PM. At the
  measured 5% they move the crossing to 3.22 GB (2027-07-09).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-22

**Notes:**

Accepted as PARTIAL. ac1 and ac2 pass. ac3 is the operator's after the merge, so the Goal stays InProgress and the PR is opened with `--partial`. I reviewed this report, not the diff: the branch is not on origin.

* **The proof.** The operator's output, which I read on 2026-12-22, matches the report: 798 searches, 81,944 cards and 678,171 occurrences the same, 0 different, 197,139 rows compared, exit 0, and the same sizes.
* **The estimate.** I recomputed it from the measured sizes: 2.44 s load, 5.02 s with the cold start, 8 s at 3.057 GB (2027-06-21 at 64 MB a week, 2027-05-15 at 80), 7.97 s at 3.04 GB. All match. So does the threads row (3.22 and 3.55 GB) and the card half's 0.44 to 0.55 s.
* **The margin is inside the noise, and is not a pass of Q1.** The search half's decode ratio (0.348) comes from one run. At 0.355 the crossing is already 2027-06-19. The condition for coming back before the report was not met, so the build goes on, but nothing may cite 2027-06-21 as settled. ac3's measured round decides it: record the crossing recomputed from that round, and bring Q4's threads to the PM if it is before 2027-06-20, as well as if the wait is over 8 s or growth runs at 80 MB a week.
* **The deviations are accepted,** including every occurrence in the search half, the wider `sources` key, and the two tests changed for format 5.
* **The affected set in two halves is accepted** for this run: 5,454 + 8,041 is the 13,495 chosen, and the slow step passed after its fix.
* **One statement to correct.** The set did not run after `v1-e40-t16`'s prod publish ended. Step 5 ended at 00:33 Central, and step 6's uploads were running from 00:35. The results stand, since they passed under that load. Correct the sentence.

**Before the PR, by the session, in this order:**

1. Commit this verdict.
2. Sync with origin/dev. `v1-e39-t37` merged (#1079) and changed ADR-0019 (a) 1 and (c) 6, `docs/runbooks/evidence-search.md`, `docs/data/search-index.md`, `search_index_refresh.py`, `season_indexes.py` and `test_search_index_stage.py`. Keep both tasks' amendments. No text may give 4,096 MB as today's storage in the code or docs; dev's function itself reads 10,240 only after its apply. Bring any conflict that changes behaviour to the PM.
3. Run the whole affected set again to the end, the slow step included, in halves under the bound if it needs them. Start it only when the operator says the prod publish is finished.
4. Append the sync and the results to this report below this review, and commit. Do not push or open a PR.

**After the merge:** no format 5 deploy, and no format 5 build installed on the Mac, until `v1-e39-t37`'s dev apply and Wednesday's format 4 round with the Q3 gate (Q11) are done.

**Follow-ups:** the empty `openev_id` column goes to the PM's next batch, checked first against `v1-e39-t28`, which sends the link to the camp's page. The other two stay as written.

## After the PM's review: the sync and the affected set again (2026-12-22)

**The verdict** was committed first, as the review's list asks.

**The sync.** The operator ran `scripts/task sync v1-e39-t35-the-first-searchs-wait-stays-under-8-seconds-as-the-index-grows`
from origin/dev `66c8c04`, which has `v1-e39-t37` (#1079). The branch was not on origin, so nothing was
pushed. The rebase stopped four times, and the session resolved each in the worktree. None changes
behaviour, so none went to the PM:

| File | The two sides | Resolved |
|---|---|---|
| `packages/debate_core/tests/application/test_search_index_stage.py` | Both changed the warning test's cases: t37 kept 900,000,001 below the line, t35 moved it to 1,700,000,001; both pin "10,240 MB of ephemeral storage" | Both cases kept, each below the 2,800,000,000 line |
| `packages/debate_core/src/debate_core/application/search_index_refresh.py` | The SQLite warning's sentence: both say 10,240 MB; t35's counts both halves and a held season | t35's sentence (Q7) |
| `docs/adr/0019-student-search-pilot-stack-sign-in-and-hosting.md` (c) 6 | Two amendments of the same item | Both kept, t37's first |
| `docs/runbooks/caselist-scheduled-sync.md` | One paragraph on the SQLite line | One text: the 2.8 GB line now; t37's 1.7 GB at 40% of 10,240 MB in its history |

`docs/runbooks/evidence-search.md` and `docs/data/search-index.md` merged without a conflict, and both
tasks' sections are in them. Format 5's storage precondition now links to t37's apply section.

**The 4,096 MB rule.** Every mention of 4,096 MB in code and docs was checked. One gave it as today's
storage: this task's own `SQLITE_BYTES_WARNING` docstring ("against today's 4,096 MB"), now "against the
4,096 MB before it". ADR-0019 (a) 1 keeps t37's original figure with its 10,240 MB amendment beneath it,
as the ADR records changes. The others name the storage before t37, or a different 4096 altogether (page
sizes, byte limits, token counts).

**The corrected sentence** on when the first affected set ran is in
[the checks](#checks-before-the-report).

**The whole affected set, after the sync**, started when the operator said the prod upload was finished
(2026-12-22, 01:16 to 01:32 Central; load 4.8 at the start; the only other job was `v1-e40-t16`'s cleanup
deleting its publish directory). `uv run scripts/affected_tests.py` chose **524 of 884 test files**
from 61 changed files. The undivided command had passed its 600 s bound at 97% before, so the selection
ran as the PM accepted then: in two halves with CI's markers, each under the bound, then the script's
own slow step over the same files:

| Run | Command | Result |
|---|---|---|
| First 262 files | `.venv/bin/python scripts/hard_stop.py 600 .venv/bin/python -m pytest -n auto -m "not slow and not live" <files>` | **5,454 passed** in 448 s |
| Next 262 files | the same | **8,050 passed** in 370 s |
| Slow step | `affected_tests.run_slow_tests` over the 524 files, under `hard_stop.py 600` | **43 passed** in 91 s (9 files) |
| Format | `uv run ruff format --check .` | 2,456 files already formatted |
| Lint | `uv run ruff check .` | All checks passed |
| Types, whole project | `uv run --frozen pyright` | 0 errors, 0 warnings |
| Import contracts | `uv run lint-imports` | 23 kept, 0 broken |
| Thin handlers | `uv run python scripts/check_thin_handlers.py` | OK, 79 handlers |
| Specs, links, command blocks | `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK: 772 files; 4,542 links; 803 blocks |

**13,504 passed and 0 failed**, and the slow step passed: everything the branch reaches, after the sync.
Nothing was pushed and no PR was opened. The Goal stays InProgress (ac3).

### PM record, 2026-12-25: the gate before format 5 is GO

Not a review; nothing above is changed. Dev's format 4 round of 2026-12-24 loaded a 446,823,007-byte object in
7.45 s, about 60 MB/s. That is under 108 MB/s, with *unzstd* the largest part (4,185 ms) and *reading the object*
810 ms, under a quarter of the load, so Q11's rule says go on. Dev's function is deployed first, then the run
image, both after the promotion, and ac3's round follows the first weekly run that publishes format 5. Dev was about
26% slower than the estimates here, so the size and date at which the wait crosses 8 s are taken from that round. As a rough
figure from one round, a wait that much slower with format 5 too would be about 6.6 s today and would cross 8 s at
about 2.1 GB, near early March, not in June.

### PM record, 2026-12-25: format 5 on dev, steps 1 and 2 are done

Not a review; nothing above is changed. From the operator's output of that day.

| Step of [Moving the index to format 5](../runbooks/evidence-search.md#moving-the-index-to-format-5) | Result |
|---|---|
| Before step 1: 10,240 MB of storage | Met. The deploy block stops unless the function reads `10240`, and it went on; the figure itself was not pasted |
| Before step 1: format 4's round | GO, in the record above |
| 1: the deploy | PASS. `7d419977`, `debate-dev-tub@sha256:ff7a1e9e284f15927a0bc1da6af5e9768a6807c8d4e1407c8cf19ae2b7380b69`, `{"status":"ok"}` through CloudFront |
| 1: sign in, search, open a card | PASS. The operator signed in, searched and opened a card after the deploy |
| 2: the cloud run's image | PASS. `v1.2.0-dev.7`, also `7d419977`, applied ([the runbook's record](../runbooks/caselist-cloud-run.md#a-new-image-later)) |
| 2: the first run that publishes format 5 | Wednesday 2026-12-30's |
| 3: the round for ac3 | Not done |

The function and the image are one commit, so both are at format 5 and at one parser version; the runbook's format
check was left out for that reason. The Mac's everyday `debate-research` is `v1.2.0-dev.7` too, installed after the
function's deploy. The published index is still format 4. The Goal stays `InProgress` for ac3.

### PM record, 2026-12-25: prod's function reads format 5

Not a review; nothing above is changed. After `v1-e39-t37`'s prod apply, prod's function was deployed from `main` at
`f325570` and answers `/healthz`. The coach signed in, searched and opened a card. No format 5 index is published
to prod yet. ac3 is dev's round and is still open, so the Goal stays `InProgress`.
