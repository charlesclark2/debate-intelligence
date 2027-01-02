<!-- docs-index: The student search pilot's evidence: early sessions, the promotion checklist, the beta and the go or no-go -->
# Student search pilot: what happened

The record of the student search pilot (E39, v1.7): who used it in which environment, as counts,
what the promotion to prod did, the coach's beta and the student pilot, and the decision for the
whole team. It never holds a name, a username, a quotation with an identity, or card text
(data-use policy, E39 gate items 8 and 9). `v1-e39-t10` laid out the tables below; the operator,
the coach and the PM fill them in. The PM started it on 2026-10-22 so that the early evidence is not
lost.

## Early evidence, before the beta

| Date | Environment | What happened | Recorded by |
|---|---|---|---|
| 2026-10-22 | dev | The coach gave **2** debaters dev accounts. Both signed in and searched on their own school Chromebooks, on the school's network, without help. This is the first sign that the school's web filter lets the pilot's hosts through, for dev's hostnames only. Their dev accounts are not carried to prod. | PM, from the coach's report |
| 2026-10-22 | dev | The weekly agent run `20261022T052044Z` published index `767b9c7c056b80cb`: 52,059 documents, 839,438,336 SQLite bytes, 314,054,035 gzip bytes. | PM |

## The card-only rule (`v1-e39-t12`)

The dev index's documents before and after the first index built with the card-only rule (CITE_ONLY,
or no cite and fewer than 25 words: [the rule](search-index.md#only-real-cards)), published by hand
as [the scheduled sync runbook](../runbooks/caselist-scheduled-sync.md#the-first-index-with-the-card-only-rule-v1-e39-t12-once)
says. The expected row is from the counts over the 2026-10-22 index; the measured rows are the
operator's (`v1-e39-t12` ac3).

| | Index | Date | hsld26 | hspf26 | hspolicy26 | openev | All |
|---|---|---|---:|---:|---:|---:|---:|
| Counted, before the rule | `767b9c7c056b80cb` | 2026-10-22 | 13,225 | 11,393 | 21,595 | 5,846 | 52,059 |
| Expected after it | | | 12,714 | 11,000 | 20,961 | 5,759 | 50,434 |
| Before, measured | `767b9c7c056b80cb` | 2026-10-22 | 13,225 | 11,393 | 21,595 | 5,846 | 52,059 |
| After, measured | `f29b81c276dd67c5` | 2026-10-22 | 12,714 | 11,000 | 20,961 | 5,759 | 50,434 |
| Left out as no card, measured | | | 511 | 393 | 634 | 87 | 1,625 |
| of which cite only | | | 366 | 297 | 558 | 70 | 1,291 |
| of which no cite, under 25 words | | | 145 | 96 | 76 | 17 | 334 |

Shares kept: 96.1%, 96.6%, 97.1% and 98.5%. The stores had not grown since the counts, so the
measured rows equal the expected row. Block 1 printed `OK: every store keeps 90% or more`; block 2,
a plain publish with no `--allow-shrink`, passed the shrink guard, and `current.json` names
`f29b81c276dd67c5`. Recorded by the PM from the operator's run of 2026-10-22.

## The promotion to prod

Each item of [the runbook's promotion list](../runbooks/evidence-search.md#promoting-the-pilot-to-prod),
ticked yes or no with its date, before the coach's beta (`v1-e39-t10` ac7).

| Item | Done | Date | Notes |
|---|---|---|---|
| 1. `dev` promoted to `main` | yes | 2026-11-03 | Promotion #810, `main` at `3f827613`; no commit on `main` that `dev` lacks |
| 2. Prod's `owner.auto.tfvars` checked | yes | 2026-11-03 | The deployer and accounts lines added, the check counting 2 |
| 3. Step 11 in full, nothing destroyed | yes | 2026-11-03 | 105 added, 6 changed, 0 destroyed over two passes, then `No changes`; settings, keys, the deploy and its checks ([the record](../runbooks/evidence-search.md#step-11--prod)) |
| 4. `v1-e29-t08`'s prod plan | yes | 2026-11-03 | Covered by step 11: the plan after it says `No changes` |
| 5. Prod's suppression list exists | yes | 2026-11-03 | It did not; created empty by the takedown role, 0 bytes, `aws:kms` |
| 6. A second promotion, carrying `2026.11.03-docx-9` | yes | 2026-12-18 | #1067, `main` at `a42b615` (`v1-e09-t29`) |
| 7. Prod's parsed store current | yes | 2026-12-22 | `docx-9` for the four stores, by `v1-e40-t16`'s hand publish: 30,311 objects, 0 failed, the weeks to 2026-12-15 |
| 8. Prod's first index published | yes | 2026-12-22 | `ff205f4a3c8344b2`, format 3, equal to dev's; the function at `docx-9` deployed first |
| 9. `v1-e39-t07`'s prod removal exercise | yes | 2026-12-28 | [`RM-2026-92`](caselist-removal-requests.md#rm-2026-92-the-2026-12-28-prod-exercise-on-synthetic-data): one synthetic file removed, 6 object versions deleted, 2 aggregates rewritten as the dry run planned, and no row or version of it left. This ticks the item's own check, the bucket and its tables. **A card leaving prod's search was shown on 2027-01-01** ([`RM-2026-93`](caselist-removal-requests.md#rm-2026-93-the-2027-01-01-prod-exercise-with-a-card-in-the-search)), so the data-use policy's first gate item is met for prod too (`v1-e39-t10` ac2) |
| 10. Superseded parsed directories retired in prod | yes | 2026-12-22 | 20 directories (`docx-1`, `-2`, `-3`, `-5` and `-6`, four caselists), 60,415 objects tagged, judged by a `docx-9` build (`v1-e31-t16`) |
| 11. The request to school IT | yes | 2026-12-26 | No request is owed: the coach says that school IT has already unblocked the tub on Chromebooks, checked during the pilot. The pilot's own check, on 2026-10-22, used dev's addresses. No record says that prod's were opened on one, so the beta's sign-in step checks that, and step 12's request is sent only if they are blocked |
| 12. The beta's prod accounts created | | | |
| 13. The Lambda bandwidth-quota request sent | yes | 2026-10-31 | Granted: `L-14320ECE` reads 1,250 Mbps (read 2026-11-05); case 179348693100944 closed 2026-11-04 |

## Dev's checks before the promotion

`validate-dev`'s `cloud` job and the operator's signed-in journey on dev
([the runbook](../runbooks/evidence-search.md#the-signed-in-journey-on-dev)), each with its date and
the commit dev ran. Yes or no, and the step that failed if one did.

| Check | Date | Dev's deployed commit | Passed | Notes |
|---|---|---|---|---|
| The dev cloud checks by hand (`5 passed`; `3 passed` before `v1-e42-t05`) | | | | |
| The journey (J6): every step `PASS` | 2026-11-05 | not read | yes | Index `ab5dd9d3ac95d07b` with the seed; build 1.1.0.dev342 |
| The removed card gone five minutes after `DONE` (J8) | | | not run | J7's dry run planned every caselist's aggregates; stopped by the PM before `--execute` (`v1-e30-t33`) |
| The seed out of dev's index (J9), shrink allowed for `testcl26` alone | 2026-11-05 | not read | yes | Index `e95f10c1a8fda754`, the stores as before the seed |

## Measured from the app log

The CloudWatch Logs Insights queries of
[the runbook](../runbooks/evidence-search.md#measuring-the-pilot-from-the-app-log-v1-e39-t10), over the
time range in the row (`v1-e39-t10` ac5). Times in milliseconds or seconds as the query gives them;
bytes as logged.

| Environment | Time range | Searches | Query p50 (ms) | Query p95 (ms) | Cold-start index loads | Index load (s), median and max | Init Duration (ms), median and max | Index loaded: SQLite bytes, gzip bytes | Peak `/tmp` across a replacement (bytes) |
|---|---|---:|---:|---:|---:|---|---|---|---:|
| dev | | | | | | | | | |
| prod, the coach's checks | 2026-12-28, from midnight Central to the reading | 7 | 39 | 356 | 1 | 10.53, 10.53 | 2472, 2775 | 1349345280, 500731041 (format 3) | no replacement |
| prod, the beta | | | | | | | | | |
| prod, the pilot | | | | | | | | | |

A replacement is a load line whose directory total is above its own SQLite bytes; with none in the
range, the peak column says *no replacement* rather than a number.

## The first search after a cold start

`v1-e39-t32`: what a student waits for on an environment's first search, against ADR-0019 (c) 7's
8 s (the PM's ruling of 2026-12-17: as written, though the index is past the 1 GB the band was set
at). Since the PM's ruling of 2026-12-19 (`v1-e39-t33`) the 8 s include the cold start in case (ii):
rounds 1 and 2 below were judged without it, and the fourth of those rows is over by 5.19 with it. Each row is one environment of one round of
[the runbook's procedure](../runbooks/evidence-search.md#the-first-search-after-a-cold-start-v1-e39-t32),
as `scripts/first_search_wait.py` prints it: case (i) the first search after sign-in, case (ii) a
search as a new environment's first request. Times in seconds unless marked; the load's parts in
milliseconds, from images with `v1-e39-t32`'s parts line; from `v1-e39-t33` on there is no *file
sha256*, and *gunzip* is *unzstd* for an index of format 4. For an index of format 5 (`v1-e39-t35`)
the SQLite and object bytes are the search half's, the file a first search waits for, and the round
also prints where the wait reaches 8 s (`8 s reached at about <n> GB of this SQLite file`): record it
beside the row, as `v1-e39-t35`'s ac3 asks. The DevTools column is tab 1's *Waiting for
server response* and total, in a Mac's Chrome.

| Round, date | Image digest | Case | Init Duration (ms) | SQLite bytes, gzip bytes | Index load | Load parts (ms): manifest, reading, gunzip, object sha256, file sha256, writes, open | Query (ms) | First search, against 8 s | With the cold start | Load per GB; at 1.7 GB, load and first search | DevTools (tab 1) |
|---|---|---|---:|---|---:|---|---:|---|---:|---|---|
| 1, 2026-12-17 06:03 UTC | `sha256:ef3f45026fbdda77190aad7b020b45ea53b56114c56b338a91b0ffd60d3b2fd6`, commit `0d81c542` (read 2026-12-17, before round two's deploy) | (i) | before the window | 1349345280, 500731041 | 11.39 | not in the log | 39 | 11.75, over by 3.75 | | 8.44 s; 14.35 and 14.71 | waiting 11.9 s; total not recorded |
| 1, 2026-12-17 06:03 UTC | the same | (ii) | 2501 | 1349345280, 500731041 | 10.94 | not in the log | 37 | 11.18, over by 3.18 | 13.68 | 8.11 s; 13.78 and 14.03 | (tab 2, not timed) |
| 2, 2026-12-17 23:29 UTC | `sha256:1782bf3a380e08353c2b0d0c206ae4bc802ff2d7d1b832adb5b74a46eadda888`, commit `d1424f5` | (i), but a card's page, not a search (a tab left on a card) | 2270, on an earlier request | 1349345280, 500731041 | 10.82 | 78, 1006, 6806, 409, 950, 1551, 20 | none | 11.09 (the card page), over by 3.09 | | 8.02 s; 13.63 and 13.90 | waiting 206 ms, a later search on an environment already loaded |
| 2, 2026-12-17 23:29 UTC | the same | (ii) | 2296 | 1349345280, 500731041 | 10.58 | 51, 765, 6853, 458, 937, 1515, 2 | 29 | 10.89, over by 2.89 | 13.19 | 7.84 s; 13.33 and 13.64 | (not timed) |
| 3, 2026-12-25 01:50 UTC | not recorded; index format 4 | (i) | 2350, on an earlier request | 1458192384, 446823007 | 7.66 | 54, 1004, 4203, 336, none, 2062, 3 | 38 | 8.00, over by 0.00 | | 5.25 s; 8.93 and 9.27 | not recorded |
| 3, 2026-12-25 01:50 UTC | the same | (ii) | 2372 | 1458192384, 446823007 | 7.45 | 78, 810, 4185, 323, none, 2049, 1 | 36 | 7.69 | 10.07, over by 2.07 | 5.11 s; 8.69 and 11.30 with the cold start | not recorded |

**Prod, 2026-12-28: over the 8 s target.** This is not a round. It is the one first search in the
coach's own checks that day, read afterwards, so there is no case (ii). Prod's function was deployed
from `main` at `f325570` and reads format 5, and the index it served was still `ff205f4a3c8344b2`,
format 3, published by hand on 2026-12-22.

| Environment | Case | Init Duration (ms) | SQLite bytes, gzip bytes | Index load | Load parts (ms): manifest, reading, gunzip, object sha256, writes, open | Query (ms) | First search, against 8 s |
|---|---|---:|---|---:|---|---:|---:|
| prod | (i) | 2775, on an earlier request | 1349345280, 500731041 | 10.53 | 107, 1041, 6987, 364, 2031, 4 | 39 | 10.80, over by 2.80 |

The same log held 7 searches and no timeout or crash. It also held 3 lines that were first counted as
refusals, and are not. There was one for each new environment, with no source and 68 characters long. That
is the length of the Lambda Web Adapter's own notice when a start passes 2 seconds, `INFO app is not ready
after 2000ms url=http://127.0.0.1:8080/healthz`, and the count's search for `not read` also matches `not
ready`. The lines were matched by their length, their number and the adapter's source (release 1.1.0),
not read out.

**Prod's round, 2027-01-01: within 8 s.** The first round on format 5 that caught a cold start: two first
searches on 4 environments, on index `4243dbe4c484b089`, which dev serves too. The bytes are the search
half's. The card half loaded once, and there was no refusal line. The image's digest was not recorded.

| Case | Init Duration (ms) | SQLite bytes, object bytes | Index load | Load parts (ms): manifest, reading, unzstd, object sha256, writes, open | Query, the rest (ms) | First search | With the cold start | 8 s reached at about, of this SQLite file |
|---|---:|---|---:|---|---|---:|---:|---:|
| (i) | 2467, on an earlier request | 574865408, 393212847 | 4.72 | 49, 1854, 1660, 293, 861, 2 | 40, 206 | 4.97 | | 0.94 GB |
| (ii) | 2504 | 574865408, 393212847 | 4.54 | 26, 1776, 1592, 285, 861, 3 | 37, 192 | 4.77 | 7.27 | 0.67 GB |

It stands in for dev's round, which had no cold start (the PM's ruling, 2027-01-01), and closes `v1-e39-t35`.
**The aim ruled for that task is missed.** The wait was to stay under 8 s until 2027-06-20, and its estimate
was 5.0 s. The search half grew from 528,052,224 bytes with the week of 2026-12-15 to 574,865,408 with the
week of 2026-12-29, about 23 MB a week. At that rate 0.67 GB is about four weeks away, near the end of
January. That rests on one round and two holiday weeks. Past 8 s nothing breaks: a new environment's first
search is slower. `v1-e39-t44` carries it on.

**Dev's round with `v1-e39-t44`, 2027-01-01: passed** (the PM's ruling that day; no new round is needed). The function has
4,096 MB and runs commit `4e9d00f`, on the same index. The log of the round held two first searches on 11
environments, both of case (i), so no search had its cold start inside it. The card half loaded once. The
image's digest was not recorded.

| Case | Init Duration (ms) | SQLite bytes, object bytes | Index load | The object arrived at (MB/s) | Load parts (ms): manifest, reading, unzstd, object sha256, writes, open | Query, the rest (ms) | First search | 8 s reached at about, of this SQLite file |
|---|---:|---|---:|---:|---|---|---:|---:|
| (i) | 6211, on an earlier request | 574865408, 393212847 | 2.30 | 173.6 | 27, 297, 1921, 304, 908, 3 | 37, 174 | 2.51 | 1.95 GB, without a cold start |
| (i) | 2881, on an earlier request | 574865408, 393212847 | 2.49 | 162.4 | 64, 797, 1606, 301, 734, 2 | 41, 338 | 2.87 | 1.76 GB, without a cold start |

**The load took about half of prod's 4.54 to 4.72 s** on the same bytes at 2,048 MB, and the object came faster than
the 130 MB/s the PM had ruled as the least. The parts overlap now, so they don't add up to the load.
**An ordinary wait with its cold start is about 5.8 s, under the 6.0 s ruled for the round:** the slower search's 2.87 s plus
a start of 2.88 s. That is a sum, because case (ii) itself was not measured. The 6.2 s start isn't counted. It was the
first after the deploy, 24 seconds after the new version went live, and the three later ones took 2863 to 2899 ms.
The deploy script's own check is normally that first request. `v1-e39-t44` stays open for its round in prod.

**Round 3 is index format 4's** (`v1-e39-t33`), on the index the weekly run of 2026-12-23 published;
it was the evening of 2026-12-24 in Chicago. **The 8 s target was missed.** With the cold start the wait is 10.07 s: 3.12 s less than round 2's, on an index 8% larger, and still over 8 s.
`v1-e39-t33` had estimated about 8.0 s at this size; decompression took 4,185 ms, against about 3,130 ms by that
estimate. **The gate before format 5 is passed**
([the rule](../runbooks/evidence-search.md#moving-the-index-to-format-5)): the object came at about 60 MB/s over
the whole load, under 108 MB/s, but *unzstd* is the largest part and *reading the object* is 11% of the load,
under a quarter.

## The coach's beta

[The checklist](../runbooks/evidence-search.md#the-coachs-beta-v1-e39-t10), on prod, once every item of
the promotion above is ticked (`v1-e39-t10` ac2, ac6). One column per debater, numbered in the order
they started, never named; each cell yes, no, or the count asked for. The coach keeps the screenshots.

**Each tester's first sign-in**

| | Debater 1 | Debater 2 | Debater 3 | Debater 4 | Debater 5 | Debater 6 | Debater 7 |
|---|---|---|---|---|---|---|---|
| Date | | | | | | | |
| Device (Chromebook, phone, other) | | | | | | | |
| Factors managed login offered (authenticator, email, both) | | | | | | | |
| Factor chosen | | | | | | | |
| The pilot's authenticator page appeared afterwards | | | | | | | |
| Reached the search page signed in, without help | | | | | | | |

**On a school Chromebook, on the school's network**

| Check | Yes / no | Date | Notes (no names) |
|---|---|---|---|
| 5. Sign in | | | |
| 6. Search by words, filtered by event, caselist and side | yes | 2026-12-28 | |
| 7. The result count shown | yes | 2026-12-28 | |
| 8. Open a card; its provenance line on the card page | yes | 2026-12-28 | |
| 9. *Back to results* returns to the same results | yes | 2026-12-28 | |
| 10. *Open on openCaselist* opens the team's page in a new tab | yes | 2026-12-28 | |
| 11. *Search by passage* finds the card a pasted sentence came from | yes | 2026-12-28 | |
| 12. *Copy card* into Google Docs, formatting kept | yes | 2026-12-28 | |
| 13. No provenance line in the pasted card | yes | 2026-12-28 | |
| 14. *Download .docx* and a cart open in Google Docs | yes | 2026-12-28 | |

Rows 6 to 16 are the coach's own check of the live site, in the coach's prod account, all eleven yes
(2026-12-28). They were not made on a school Chromebook, because the coach has none. **That check holds
nothing up (the coach's decision, 2026-12-28):** it is made at the first debater's own sign-in on one
and recorded then, and row 5 on the first school day.

**Once, with Word**

| Check | Yes / no | Date | Notes |
|---|---|---|---|
| 15. *Copy card* into Word, formatting kept | yes | 2026-12-28 | |
| 16. A downloaded card opens in Word with Verbatim | yes | 2026-12-28 | |

**Found in the beta**: each problem as one line, what it was and what was done (fixed in which deploy,
or accepted by the coach), with no tester named.

## The debaters' first week, and its review

Seven debaters with prod accounts, searching and cutting, for their first week (`v1-e42-t06`). No
search-only week comes before it (the coach, 2026-12-26).
Tallies are counts over the pilot's dates, counted from the audit log group's `searched`,
`card-viewed`, `card-copied` and `cards-downloaded` records; only the counts are copied here (data-use
policy, E39 gate items 4, 8 and 9). Themes are what debaters said, summarised by the coach, never
quoted with an identity.

| | Count |
|---|---:|
| Pilot dates (first, last) | |
| Debaters with an account | |
| Debaters who signed in at least once | |
| Days with at least one search | |
| Searches | |
| Card pages viewed | |
| Cards copied | |
| Files downloaded (cards in them) | |
| Sign-ins that needed the coach's help | |
| Sessions refused with *Search is not available right now* | |

| Theme | How many debaters raised it | What it means for the whole team |
|---|---:|---|
| | | |

**The review**: whether cutting goes on, the caps from then on, the decision on a content filter, the date, who decided (the coach, with the PM), and
the reasons in a sentence each.
