<!-- docs-index: The coach's labelled federated searches and each ranking change's nDCG@10 on them (counts and scores only) -->
# Federated ranking on the coach's labelled searches

This page records the federated searches the coach has labelled blind, and every ranking change
scored against them. It records counts and scores only: no title, URL, snippet or card text from a
search or a sheet appears here.

A labelled sheet is built from one saved search. It holds the ranking's top ten and the providers'
top ten, merged, in title order, with no rank shown, and the coach marks each row relevant or not.
**nDCG@10** gives a relevant row in the first ten 1 / log2(position + 1), and divides by the score of
the best possible order of the sheet's relevant rows. "Provider order" is a result's place among
the saved results sorted by `provider_order`, its first appearance in fan-out order. A change is
scored by replaying the saved search through it, with no provider call. A row the coach never saw
that enters a replayed top ten counts as not relevant, so such a score is a **lower bound**, and
the table says how many such rows entered.

## The labelled searches

All three are the Policy NHI topic's politics DA link search ("national health insurance",
`--argument politics-da --need link --topic policy-2026-27-nhi --max-results 200`). Every query of
all three asked a five-year window (1,826 days, the coach's window for a link).

| Search | Run | Taxonomy | Queries | Providers that answered (results) | Sheet rows | Relevant | What a replay can read |
|---|---|---|---|---|---|---|---|
| v1-e08-t05 ac6 | 2026-11-02 | 1.2.0 | 7 (one OpenAlex request each) | OpenAlex (700), rss (0, one feed unreadable) | 20 | 3 | its 200 saved results only: the dev store was replaced between 2026-11-02 and 2026-11-08, and its stored record went with it |
| v1-e08-t14 ac3 | 2026-11-08 | 1.5.0 | 12 (7 link templates and 5 mechanism queries; one joined OpenAlex request) | OpenAlex (2,400), Crossref (2,400), Federal Register (961), GovInfo (2,075), rss (0) | 19 | 6 | its whole stored record: 2,758 merged results |
| v1-e08-t16 ac3, on v1.1.0-dev.445 | 2026-11-20 | 1.6.0 | 37 (7 link templates crossed with the topic's mechanisms; OpenAlex in joined requests, split by v1-e08-t20); PARTIAL | OpenAlex (7,355), GovInfo (5,754), Federal Register (999; 4 of 37 calls rate-limited), Crossref (400; 35 of 37 rate-limited), rss (0) | 19 | 11 | its whole stored record: 2,607 merged results |

t05's sheet is not on the operator's Mac. Its labels are the PM's ac6 record: ranks 1, 9 and 10
relevant, at provider positions 117, 441 and 257, and every other row not relevant. Every replay
checks those three positions against the saved search before it uses them.

## Scores

| Ranking | Measured | t05 nDCG@10 | t05 relevant in top ten | t14 nDCG@10 | t14 relevant in top ten |
|---|---|---|---|---|---|
| Provider order | at labelling | 0.000 | 0 | 0.746 | 4 |
| The ranking as built in v1-e08-t03 (recency on a 90-day half-life) | at labelling | 0.746 | 3 | 0.438 | 3 |
| Recency unknown when every query's window is longer than 365 days or any age, with no `--since` (v1-e08-t24, the PM's ruling of 2026-11-11) | replayed by the operator, 2026-11-11 | **0.767**, a lower bound: 1 unseen row in the top ten | 3 | **0.459**, a lower bound: 3 unseen rows in the top ten | 3 |

The built code, run by the operator on 2026-11-11 over the same saved and stored records, gives the
same two figures. After v1-e08-t24, the relevant rows sit:
* on t05 at 1, 7 and 9 (they were at 1, 9 and 10);
* on t14 at 2, 3, 5, 12, 52 and 76 (they were at 2, 3, 8, 25, 39 and 137).

t14's ranking is still below its provider order. The PM has filed the follow-up: rows found only by
Crossref, ranked on their abstracts' BM25.

### Changes measured and not taken (v1-e08-t24, replayed 2026-11-11)

| Change | t05 | t14 | Why not |
|---|---|---|---|
| Recency as the position in the queries' five-year window | 0.605 | 0.268 | It lowers both searches; lowering t05 is forbidden |
| The providers' own position, 1 / log2(1 + position in the first call that returned the result), weight 0.02 or 0.05 | 0.746 | 0.438 | It changes neither top ten |
| The same, weight 0.10 or 0.20 | 0.437 or 0.296 | 0.430 or 0.420 | It lowers both searches |
| The same added to window recency, weights 0.02 to 0.20 | 0.605 to 0.296 | 0.268 to 0.410 | It lowers both searches |

## Scores on all three searches (v1-e08-t29)

Both crossed searches had the ranking below provider order. On them, BM25 over the union of every
query's words barely separated the coach's relevant rows from the rest (mean scaled BM25 0.595
against 0.536 on t14, 0.594 against 0.576 on t16; 0.745 against 0.491 on t05), while OpenAlex's own
order, one relevance order over the whole search since its queries go out joined (v1-e08-t10), held
the relevant rows near its top. The change, ruled by the PM on 2026-12-02, is an eighth feature:
`provider_relevance`, 1 / log2(1 + the result's best place in the order of a provider the table
lists), known only where the fan-out asked that provider the search's several queries in one call.
t05's queries were asked one request each, so it is unknown on t05 by construction.

The weight was chosen by a rule the PM fixed before the replay that applied it: the smallest weight
w at which w and the next weight up both put t14 and t16 above provider order, with t05 unchanged,
over 0.20, 0.25, 0.30, 0.35, 0.40 and 0.50; above 0.40, or none, back to the PM. It chose **0.30**.
Each cell is nDCG@10, then the relevant rows in the top ten and the unseen rows in it; a figure with
unseen rows is a lower bound.

| Ranking | Measured | t05 | t14 | t16 |
|---|---|---|---|---|
| Provider order | at labelling | 0.000 (0 relevant) | 0.746 (4 relevant) | 0.679 (6 relevant) |
| v1-e08-t24's ranking, as before this change | replayed by the operator, 2026-12-02 | 0.767 (3 relevant, 1 unseen) | 0.459 (3 relevant, 3 unseen) | 0.568 (6 relevant, 0 unseen) |
| OpenAlex's own order where it answered the queries together, weight 0.30 (v1-e08-t29) | replayed by the operator, 2026-12-02 | **0.767** (3 relevant, 1 unseen) | **0.779** (5 relevant, 2 unseen) | **0.691** (6 relevant, 1 unseen) |
| The same, as built (`provider_relevance` in `config/federated_ranking.yaml`) | the built code, run by the operator over the same records, 2026-12-02 | **0.767** (3 relevant, 1 unseen) | **0.779** (5 relevant, 2 unseen) | **0.691** (6 relevant, 1 unseen) |

The built code gives the replay's figures and positions exactly. It placed 200 OpenAlex records on
t14 and 338 on t16, and none on t05, whose queries OpenAlex was asked one at a time.

After the change the relevant rows sit:
* on t05 at 1, 7 and 9, as before;
* on t14 at 1, 3, 4, 6, 10 and 13 (they were at 2, 3, 5, 12, 52 and 76);
* on t16 at 1, 2, 3, 5, 7, 10, 12, 33, 37, 49 and 66 (they were at 2, 3, 4, 5, 7, 9, 56, 88, 98, 169
  and 185).

The rule's window is narrow. At 0.35 both still beat provider order (t14 0.787, t16 0.687), but at
0.40 and 0.50 t16 falls just below it (0.677 against 0.679) while t14 keeps rising (0.793, 0.842).

### Changes measured and not taken (v1-e08-t29, replayed 2026-12-02)

| Change | t05 | t14 | t16 | Why not |
|---|---|---|---|---|
| OpenAlex's order where joined, log decay, weight 0.05 to 0.25 | 0.767 | 0.450 to 0.679 | 0.568 to 0.687 | Not above provider order on t14 at any of them, nor on t16 at 0.05 or 0.10 (0.679 equals it) |
| The same at 0.40 or 0.50 | 0.767 | 0.793 or 0.842 | 0.677 | Below provider order on t16 |
| OpenAlex's order where joined, decay 10 / (9 + place), weights 0.05 to 0.30 | 0.767 | 0.545 to 0.802 | 0.609 to 0.665 | Never above provider order on t16 |
| OpenAlex's order on every search, t05's per-query places included, either decay | 0.759 down to 0.296 | as joined | as joined | It lowers t05 at every weight, which is forbidden |
| Open access weighed 0 | 0.767 | 0.438 | 0.568 | It lowers t14, and moves t16 nowhere |
| Open access weighed 0, with OpenAlex's order joined at 0.15 or 0.20 | 0.767 | 0.745 or 0.666 | 0.691 or 0.687 | Below provider order on t14 |

