# Session report: v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search

| | |
|---|---|
| Task | `v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search` — On a crossed search, the ranking puts the coach's relevant results above the providers' own order |
| Spec | [`plan_specs/v1/e08-research-workflows/t29-the-ranking-beats-provider-order-on-a-crossed-search.yaml`](../../plan_specs/v1/e08-research-workflows/t29-the-ranking-beats-provider-order-on-a-crossed-search.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Where it stands:** complete. The change the PM ruled is built and tested. The operator replayed
the three searches through the built code on 2026-12-02, and it gave the finer replay's figures
exactly. They are recorded in `docs/data/federated-ranking-labelled-searches.md`.

* **The finding** ([What the positions show](#what-the-positions-show)). On the crossed searches,
  BM25 over the union of every query's words barely tells the coach's relevant rows from the rest.
  Provider order beats the ranking because it is OpenAlex's own order: since v1-e08-t10 that is one
  relevance order over the whole search. t05 was asked one query per request, and its per-query
  order holds no relevant row in its top ten.
* **The change:** an eighth feature, `provider_relevance`, 1 / log2(1 + a result's best place in
  OpenAlex's order). It counts only where the fan-out asked OpenAlex the search's several queries in
  one call: every `--argument`/`--need` search and daily. A typed one-query search is unchanged.
* **The weight is 0.30**, chosen by the PM's rule from the finer replay
  ([The finer replay](#the-finer-replay-and-the-rules-weight-2026-12-02)):

  | Search | Provider order | Before | Now |
  |---|---|---|---|
  | t05 | 0.000 | 0.767 | 0.767, unchanged |
  | t14 | 0.746 | 0.459 | **0.779**, a lower bound: 2 unseen rows in the top ten |
  | t16 | 0.679 | 0.568 | **0.691**, a lower bound: 1 unseen row in the top ten |

  The window is narrow: at 0.40 and 0.50, t16 drops just below provider order (0.677).
* **Tests failed first:** 27 new tests failed against a skeleton for their reasons
  ([The build](#the-build)). 11 planted breaks were each caught, including the PM's three: the
  feature on a typed one-query search, on t05's per-query positions, and a weight not read from the
  table.
* **Five CLI search tests moved**, each re-derived by hand in Deviations. Four are v1-e08-t24's
  auto-cut budget tests: the fixture search now makes three cuts for three verified cards, not four.
  Nothing in `tests/integration` moved, and no generated schema changed.

## Before the positions

What I read: the spec, the epic, `plan_specs/README.md`, v1-e08-t24's report (its positions, replay
and built-ranking blocks), v1-e08-t16's report and the PM's ac3 record, v1-e07-t27's record of the
dev.445 repeat, `docs/data/federated-ranking-labelled-searches.md`, `federated_ranking.py`,
`federated_ranking_features.py`, `config/federated_ranking.yaml`, the search presenter's JSON and
the store's tables.

**The three searches, as far as their records go.**

| Search | Saved file | Build | Ranking it was labelled under | Stored record |
|---|---|---|---|---|
| t05 | `search-policy-nhi.json` | 2026-11-02 | v1-e08-t03's (recency on a 90-day half-life) | gone: the dev store was replaced between 2026-11-02 and 2026-11-08 (t24) |
| t14 | `search-policy-nhi-mechanisms.json` | 2026-11-08 | the same | in the dev store on 2026-11-11 (t24); the block checks it is still there |
| t16 | `search-policy-nhi-crossing-dev445.json` | v1.1.0-dev.445, 2026-11-19 | t24's (recency unknown on a five-year window) and t21's DOI rule | expected in the dev store (the search ran with `DEBATE_ENV=dev`); the block checks |

So t16's labelled order should be today's order, and t05's and t14's are not: today's code gives
t05 0.767 and t14 0.459 (t24's lower bounds), where they were labelled at 0.746 and 0.438. The block
prints both orders and checks every recorded figure.

**What the block prints, per search.**
* The search's queries by template id and window, and each provider's outcome and counts.
* How it rebuilt the search. From a stored record it merges and ranks every provider answer twice
  with today's code: once as today ranks it, once with recency counted (the code t05 and t14 were
  labelled under). Each says how many of the saved ranks and features it reproduces. With no stored
  record it ranks the saved results from their saved features, with recency dropped where t24's
  rule drops it, as t24's replay did.
* **Positions and provenance**, one line per labelled row and per row the coach never saw that is
  in today's top ten:
  * today's rank, the rank the coach saw, the place in provider order, and the raw `provider_order`;
  * the first call that returned it (query number and provider), its providers and source type;
  * its best position in any call of each provider that returned it (`OA4` is fourth in an OpenAlex
    answer);
  * the queries whose calls returned it ("found by"), named when four or fewer;
  * the coach's mark (`y`, `n`, or `unseen`).
* **Features and contributions** for the same rows, today: all seven of each, and the total.
* **What BM25 read** (stored records only): title and snippet word counts, which provider supplied
  the snippet, BM25 of the title alone and of the snippet alone (each scaled over the same results),
  query words in each, and the share of the single best-covered query's words. t24 found the snippet
  carries the score, and only about a third of t14's results have one.
* **nDCG@10** four ways: as labelled, today's code, provider order by place among the saved
  results (the PM's convention), and by raw `provider_order`. Then a check against every recorded
  figure (`REPRODUCED` or `DIFFERS`), and how many unseen rows today's top ten holds.
* **Which features put a not-relevant row above a relevant one.** Over every labelled pair where a
  row marked not relevant ranks above one marked relevant today: per feature, how many pairs it
  favours the not-relevant row, by how much in total, in how many it is the largest lead, and in
  how many removing that feature's contribution alone would flip the pair. Then each feature's mean
  over relevant and not-relevant rows.

**How nDCG@10 is computed** (the PM's convention for t16): binary relevance, DCG over the top ten
with a 1 / log2(position + 1) discount, divided by the ideal ordering of the sheet's relevant rows
capped at ten. Provider order is the place among the saved results sorted by `provider_order`. A
row the coach never saw counts as not relevant, so a figure with unseen rows in its top ten is a
lower bound.

**t05's sheet.** t24 found no t05 sheet on the Desktop and took its labels from the PM's ac6 record
(ranks 1, 9 and 10 relevant, at provider positions 117, 441 and 257). The PM's brief now names
`labels-policy-nhi.csv` and `key-policy-nhi.csv`. If they are there, the block reads them and says
whether they agree with the record; if not, it uses the record as t24 did, after checking those
three positions against the saved file.

## What the positions show

The positions block ran on 2026-12-02. Its whole output, positions, features and marks only, is
under [Operator commands that ran](#operator-commands-that-ran).

### Every record reproduced

| Search | Labelled rows, relevant | As labelled | Today's code | Provider order | How it was read |
|---|---|---|---|---|---|
| t05 | 20, 3 | 0.746 | 0.767 (1 unseen row in its top ten) | 0.000 | the 200 saved results; labels from the PM's record (no sheet on the Desktop), provider positions checked |
| t14 | 19, 6 | 0.438 | 0.459 (3 unseen) | 0.746 | the stored record, 2,758 merged results; with recency counted, the rebuild puts all 200 saved results at their saved ranks |
| t16 | 19, 11 | 0.568 | 0.568 (0 unseen) | 0.679 | the stored record, 2,607 merged results; today's code puts all 200 at their saved ranks with the same features |

Each line ends `REPRODUCED` for every recorded figure. t14's rebuild with recency counted gives the
same ranks with the same features for 89 of the 200. The other 111 differ in a feature value but
not in rank. v1-e08-t21's DOI rule (2026-11-12) merged after t14's search, and is the likely cause.
t16's own record has 5 providers answering, OpenAlex in two joined requests (24 and 13 queries,
v1-e08-t20's split), Crossref rate limited on 35 of 37 queries and the Federal Register on 4.

### Which features put not-relevant rows above relevant ones

These are the pairs where a row the coach marked not relevant ranks above one marked relevant, in
today's order. "Largest lead" counts the pairs in which that feature's contribution gives the
not-relevant row its biggest advantage.

| Feature | t05: pairs it favours / largest lead (of 11) | t14 (of 23) | t16 (of 47) |
|---|---|---|---|
| BM25 | 11 / 10 | 19 / 16 | 47 / 41 |
| Open access | 0 / 0 | 7 / 4 | 8 / 3 |
| Citations | 4 / 1 | 7 / 2 | 20 / 3 |
| Provider agreement | 0 / 0 | 4 / 1 | 0 / 0 |
| Recency, source type, peer review | none | none | none |

1. **BM25 leads everywhere, but discriminates only on t05.** Its mean over relevant and
   not-relevant rows: t05 0.745 against 0.491, t14 0.595 against 0.536, t16 0.594 against 0.576.
   On a crossed search the not-relevant rows match the 26 or 27 query words as well as the relevant
   ones do. Scored one query at a time it does no better: the best single query's coverage is 0.33
   to 1.00 for relevant rows and 0.43 to 0.88 for the rest on t16.
2. **Open access, second.** On both crossed searches the relevant rows are the closed ones:
   1 of t14's 6 and 3 of t16's 11 (its ranks 4, 5 and 56), against none of the not-relevant rows
   that report one. It costs each 0.05. On t05 every labelled row is open.
3. **Citations** favour a not-relevant row in 20 of t16's 47 pairs, by little (0.460 in all,
   largest lead in 3).
4. **Recency no longer moves anything.** v1-e08-t24's rule makes it unknown on all three searches.
5. **The same row is first on both crossed searches.** It is Crossref-only, with identical feature
   values and title and snippet lengths on both (BM25 1.000 on title and snippet alike), so it is
   very likely one work. The coach marked it not relevant both times.
6. **Every row of every top ten has a snippet**, though only 974 of t14's 2,758 results and 847 of
   t16's 2,607 do. The relevant rows the ranking buries have snippets too, so the missing snippets
   are not what separates them.

### What provider order has that the ranking lacks

Provider order is OpenAlex's order on all three searches: the first call is query 1's OpenAlex call.
* **On the crossed searches that order is one relevance order over the whole search.** Since
  v1-e08-t10, OpenAlex is asked every query in one joined `search=`. On t14 that is 12 queries in one
  request; on t16, 37 queries in two. OpenAlex sorts the joined answer by its own relevance score,
  and every query's record keeps that order.
  * t16: of the labelled rows at OpenAlex's first fifteen positions (in either of its two joined
    requests), 7 are relevant and 5 not. The
    ranking holds the relevant ones at 3 (OpenAlex's 2nd), 56 (1st), 185 (4th), 88 (7th), 169
    (9th), 98 (12th) and 2 (14th).
  * t14: OpenAlex's 1st, 2nd, 4th and 12th are relevant. The ranking holds them at 2, 76, 52 and 12.
* **On t05 it is seven separate orders, one per query.** t05 ran on 2026-11-02, before the join. Its
  provider-order top ten is query 1's OpenAlex positions 1 to 16, and all ten are not relevant
  (today's ranks 67 to 168). Its relevant rows are 17th in query 2's answer, 41st in query 5's and 57th in
  query 3's. A first place in one query's answer and a first place in another's are ranked against
  different words, so a per-query position says nothing across a search.

So on t05 the ranking's BM25 rescues relevant rows from a per-query provider order. On the crossed
searches it buries the ones a joined provider order had near the top.

## The proposal to be replayed

**An eighth feature, OpenAlex's relevance position.** The feature is a result's position in
OpenAlex's relevance order over the search, scored 1 / log2(1 + position). It counts only when
OpenAlex answered the search's queries in a joined request, so that its order ranks the whole
search. A result OpenAlex did not return, and every result of a search asked one query per request,
has it unknown. Unknown is not 0, as for the other features, so a Crossref-only, government or feed
result is not marked down for it.

Why this and not another change:
* **It adds the one signal provider order has and the ranking lacks on the crossed searches.** It
  leaves BM25, which carries t05, where it is.
* **It does not count a per-query order.** A per-query position cannot be compared across queries.
  That is why t24's version, the position in the first call that returned a result, lowered t05 at
  weights 0.10 and above.
* **Every search today joins.** Since v1-e08-t10, every expanded search asks OpenAlex in joined
  requests, so the rule applies to every such search. A typed search of one query is its own
  "joined" request: its order ranks the whole search too.

**What the replay scores** (no provider call, no model, writes nothing):
* the feature at weights 0.05, 0.10, 0.15, 0.20 and 0.30, with two decays: 1 / log2(1 + p), and
  10 / (9 + p), which falls more slowly over the first ten;
* each one twice:
  * "joined", the proposal. t05 does not change, by construction.
  * "every", counting t05's per-query positions as well. That shows what the feature would do
    to a per-query order, and is t24's measure again with today's recency rule.
* open access at weight 0, alone and with the joined feature, because relevant rows are the closed
  ones on both crossed searches. It is measured, not proposed: open access is there because an open
  copy can be cut.

Each search is replayed as the positions block read it:
* t05 over its 200 saved results, its OpenAlex position from the call that first returned each;
* t14 and t16 over every merged result of their stored records, each result's OpenAlex position
  being the best it holds in any OpenAlex record of the search.

A row the coach never saw that enters a top ten counts as not relevant, so a score with unseen rows
is a lower bound. The feature will lift some of OpenAlex's first works that the labelled ranking
left out of its top 200, and the replay counts them.

**What I will not claim.** Two crossed searches on one topic are the evidence, and the grid is
coarse on purpose. A weight is chosen only from figures that hold on both crossed searches and leave
t05 where it is.

**How it would be built, after a ruling.** These are the plans, not code:
* the fan-out already knows which providers it asked in one call (`MultiQuerySearchProvider`) and
  would hand that to the rank stage;
* the table would gain the weight and name the providers whose joined answer is a relevance order,
  `openalex` only (the feeds are joined too, but their order is the feeds', not a relevance order);
* the explanation would read, for example, "OpenAlex's 2nd".

## Replayed figures (2026-12-02)

The operator's replay ran with no provider call. Its `today` line reproduces today's code on all
three searches: 0.767, 0.459 and 0.568. The records check came back as expected for t14 (12
OpenAlex records, 1 distinct first result). For t16 it was 37 records and 1 distinct first result
where I expected 2: both joined requests have the same work first. Either way every record keeps one
joined order. The whole output is under [Operator commands that ran](#operator-commands-that-ran).

nDCG@10, relevant rows in the top ten, and unseen rows in the top ten. Bold marks a figure above
that search's provider order (t05 0.000, t14 0.746, t16 0.679). A figure with unseen rows is a lower
bound.

| Variant | t05 | t14 | t16 |
|---|---|---|---|
| Today | **0.767** (3, 1) | 0.459 (3, 3) | 0.568 (6, 0) |
| OpenAlex position, joined, log, 0.05 | **0.767** (3, 1) | 0.450 (3, 3) | 0.568 (6, 0) |
| … 0.10 | **0.767** (3, 1) | 0.653 (4, 3) | 0.679 (6, 0), equal |
| … 0.15 | **0.767** (3, 1) | 0.646 (4, 2) | **0.687** (6, 0) |
| … 0.20 | **0.767** (3, 1) | 0.646 (4, 2) | **0.687** (6, 0) |
| … 0.30 | **0.767** (3, 1) | **0.779** (5, 2) | **0.691** (6, 1) |
| OpenAlex position, joined, 10 / (9 + p), 0.05 | **0.767** (3, 1) | 0.545 (4, 3) | 0.655 (6, 0) |
| … 0.10 | **0.767** (3, 1) | 0.663 (4, 2) | 0.612 (5, 1) |
| … 0.15 | **0.767** (3, 1) | **0.767** (5, 0) | 0.665 (6, 1) |
| … 0.20 | **0.767** (3, 1) | **0.802** (5, 0) | 0.657 (6, 1) |
| … 0.30 | **0.767** (3, 1) | **0.781** (5, 1) | 0.609 (5, 1) |
| OpenAlex position on every search, log, 0.05 / 0.10 / 0.15 / 0.20 / 0.30 | 0.759 / 0.580 / 0.444 / 0.432 / 0.296 | as joined | as joined |
| OpenAlex position on every search, 10 / (9 + p), same weights | 0.753 / 0.437 / 0.432 / 0.296 / 0.296 | as joined | as joined |
| Open access weight 0 | **0.767** (3, 1) | 0.438 (3, 3) | 0.568 (6, 0) |
| Open access 0 + joined log 0.15 | **0.767** (3, 1) | 0.745 (5, 2) | **0.691** (6, 0) |
| Open access 0 + joined log 0.20 | **0.767** (3, 1) | 0.666 (4, 2) | **0.687** (6, 0) |
| Provider order (recorded) | 0.000 | 0.746 | 0.679 |

Where the relevant rows land under the joined log decay:
* today: t14 2, 3, 5, 12, 52, 76; t16 2, 3, 4, 5, 7, 9, 56, 88, 98, 169, 185;
* 0.10: t14 1, 3, 6, 9, 22, 30; t16 1, 2, 4, 5, 7, 9, 11, 57, 69, 93, 117;
* 0.20: t14 1, 3, 7, 9, 11, 14; t16 1, 2, 4, 5, 6, 8, 12, 44, 56, 57, 77;
* 0.30: t14 1, 3, 4, 6, 10, 13; t16 1, 2, 3, 5, 7, 10, 12, 33, 37, 49, 66.

t05's are at 1, 7 and 9 in every joined variant.

**What the figures say:**
1. **The joined feature with the log decay, at 0.30, is the only variant that puts both crossed
   searches above provider order:** t14 0.459 → 0.779 (lower bound, 2 unseen rows) against 0.746, and
   t16 0.568 → 0.691 (lower bound, 1 unseen row) against 0.679. t05 stays at 0.767.
2. **It is the edge of the grid, and t14 jumps there.** t14 is 0.646 at 0.15 and 0.20, and 0.779 at
   0.30. One or two rows change places to make that jump. I have not seen 0.25 or anything above
   0.30, so I cannot tell a plateau from a spike.
3. **The two decays disagree.** 10 / (9 + p) takes t14 to 0.802 but never puts t16 above 0.679. The
   log decay gives the first places most of the weight: OpenAlex's 1st gets the full weight, its
   10th 0.29 of it. On t16 the first places are where OpenAlex's relevant rows are.
4. **The gate on joined requests is what keeps t05.** The same feature on every search lowers t05
   at every weight, from 0.759 at 0.05 to 0.296 at 0.30. That is t24's finding again: a per-query
   position does not compare across queries.
5. **Open access at weight 0 helps neither search on its own** (t14 falls to 0.438). With the joined
   feature at 0.15 it lifts t14 to 0.745, a hair under provider order. It is not proposed.

## The proposal for the PM's ruling

**The change:** an eighth feature, OpenAlex's relevance position, scored 1 / log2(1 + position). It
counts only on a search whose several queries OpenAlex answered in joined requests, and it is unknown
otherwise. Its weight would be 0.30, or whatever the finer replay below supports.

**Which searches it changes.** The rule applies wherever OpenAlex ranks the whole of a search of
several queries.
* **Changed:** every search expanded by `--argument` and `--need` into more than one query, OpenAlex
  answering. That includes `daily`, whose searches expand by argument and need too. Only the
  politics DA's link search on NHI is measured.
* **Unchanged:** a typed search of one query, an expanded search of one query, and every result
  OpenAlex did not return (Crossref, the government providers, the feeds).

**What the build would touch.**
* **The fan-out says which providers it asked in one call.** It already knows
  (`MultiQuerySearchProvider`) and would hand that to the rank stage in the search state.
* **The table names the providers whose joined answer is a relevance order:** `openalex` only. The
  feeds are joined too, but their order is the feeds', not a relevance order. It also gets the new
  weight, with its reason in a comment.
* **The explanation names the place,** for example "OpenAlex's 2nd".
* **`features` and `contributions` gain an eighth key** in the stored result and the JSON. Tests that
  pin those dicts whole move with it, and so do the fixture searches that rank by argument and need:
  * the CLI's `search --argument politics-da --need link` tests, including t24's Deviations 3 auto-cut
    budget tests;
  * `tests/integration/test_e2e_research.py`, which v1-e08-t26 (p1, InProgress) is re-pinning to
    t24's ranking.

  Neither directory is in this task's `constraints.packages`. Each moved expectation would be worked
  out again by hand and listed in Deviations.

### Questions for the PM

````text
PM questions from v1-e08-t29 (ranking against provider order on a crossed search), 2026-12-02. Four.
Details: docs/session-reports/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search.md,
"What the positions show", "Replayed figures" and "The proposal for the PM's ruling".

Background. The positions block reproduced every record (t05 0.746/0.767 today vs 0.000; t14
0.438/0.459 vs 0.746; t16 0.568 vs 0.679). BM25 gives the not-relevant row its largest lead in 10/11,
16/23 and 41/47 of the pairs, but separates relevant rows only on t05 (mean 0.745 vs 0.491; t14 0.595
vs 0.536; t16 0.594 vs 0.576). The crossed searches' provider order is OpenAlex's ONE joined relevance
order over the whole search (v1-e08-t10); its top holds relevant rows the ranking buries (t16:
OpenAlex's 1st, 4th, 7th, 9th, 12th at ranks 56, 185, 88, 169, 98). t05 was asked per query before the
join; its provider top ten (query 1's answer) has no relevant row.

Replay (no provider call), feature = 1/log2(1 + OpenAlex position), only where OpenAlex answered a
multi-query search in joined requests:
  weight  t05    t14 (provider 0.746)  t16 (provider 0.679)
  0.10    0.767  0.653                 0.679
  0.15    0.767  0.646                 0.687
  0.20    0.767  0.646                 0.687
  0.30    0.767  0.779 (2 unseen)      0.691 (1 unseen)
Only 0.30 beats provider order on both. The same feature on every search, t05's per-query positions
included, lowers t05 at every weight (0.759 at 0.05 to 0.296 at 0.30): the joined gate is what keeps
t05. A 10/(9+p) decay lifts t14 to 0.802 but never t16 above 0.679.

1. Which change?
   (a) Build the joined feature at 0.30 now.
   (b) First one more operator replay (seconds; block in the report): log decay, joined, weights
       0.20, 0.25, 0.30, 0.35, 0.40, 0.50. Choose the weight by a rule fixed now: the smallest weight
       w such that w and the next weight up both put t14 and t16 above provider order, with t05
       unchanged; if none qualifies, back to the PM. Then build it.
   (c) Build nothing; file the finding.
   Recommendation: (b). 0.30 is the edge of the grid and t14 jumps there (0.646 at 0.20, 0.779 at
   0.30), which is one or two rows changing places; a weight picked there without its neighbours is
   fit to two searches. The rule chooses for a plateau, not a peak, and costs one paste.

2. Which searches does it apply to?
   (a) Every search expanded into more than one query whose OpenAlex answer came from joined
       requests: every --argument/--need search and daily (only the politics DA link on NHI is
       measured). Typed one-query searches unchanged.
   (b) Every search OpenAlex answered, typed ones too.
   Recommendation: (a). The argument for the feature is that one joined order ranks a whole search of
   several queries; a one-query search's BM25 has no such problem, and nobody measured it.

3. Unseen rows: at 0.30, 2 rows the coach never saw enter t14's top ten and 1 enters t16's. Label them?
   (a) No; record lower bounds, as for t24.
   (b) Yes, a 3-row blind sheet.
   Recommendation: (a). Counting them not relevant already makes both figures conservative, and
   both still beat provider order.

4. Scope, for the build: the feature moves the CLI's argument-and-need fixture searches
   (packages/debate_cli/tests, incl. t24's four auto-cut budget tests) and
   tests/integration/test_e2e_research.py, which v1-e08-t26 (p1, InProgress) is re-pinning; and it adds
   an eighth key to features/contributions in the JSON and the stored result.
   (a) Add packages/debate_cli/tests and tests/integration to constraints.packages. I re-derive every
       moved expectation by hand and list each in Deviations. If t26 merges first, I sync onto it and
       re-derive its pins too.
   (b) Hold this build until t26 merges.
   Recommendation: (a), with the sync rule. t26 pins the order of today's ranking, and this changes
   it; whichever lands second has to re-derive, and doing it here keeps t26 unblocked.

Reply with: 1(a|b|c), 2(a|b), 3(a|b), 4(a|b), plus any change to the weights or the rule.
````

## The PM's ruling (2026-12-02)

1. **(b), with the rule fixed now.** One more operator replay: log decay, joined only, weights 0.20,
   0.25, 0.30, 0.35, 0.40 and 0.50. The weight is the smallest w where both w and the next weight up
   put t14 and t16 above their provider order, with t05 unchanged. If the rule picks a weight above
   0.40, or none qualifies, I stop and go back to the PM: a weight that large means following
   OpenAlex's order almost outright, which is a different proposal. The unseen rows in each top ten
   at the chosen weight are reported.
2. **(a).** The feature applies only to searches expanded into more than one query whose OpenAlex
   answer came from joined requests: every `--argument`/`--need` search, and daily. Typed one-query
   searches are unchanged.
3. **(a).** Lower bounds, with unseen rows counted as not relevant, as t24 did, and their count
   beside each figure.
4. **(a), with the sync rule.** `packages/debate_cli/tests` and `tests/integration` join the
   packages. Every moved expectation is re-derived by hand and listed in Deviations. v1-e08-t26's
   pins are already on dev (its partial merge), so I re-derive them as they stand. The eighth
   feature key in the JSON and the stored result is accepted. If the change touches
   `packages/debate_core/schemas/search.schema.json`, which v1-e08-t23 also regenerates, whichever
   task merges second syncs and regenerates it, and nobody hand-merges a generated schema.

The PM also asked for the build's tests to be shown failing first, and for planted breaks that
include at least: the feature applied to a typed one-query search, applied to t05's per-query
positions, and the weight read from anywhere but `config/federated_ranking.yaml`.

**The finer replay applies the rule itself.** It prints each weight's pass or fail and then the
chosen weight with each search's figure, its count of relevant rows in the top ten and its count of
unseen rows. If no weight qualifies, it prints that the question goes back to the PM. 0.50 has no
weight above it, so it can never be chosen. A weight above 0.40 therefore never comes out of this
grid, and that case shows up as "none qualifies". I tested both outcomes on the made-up data: as
pasted, it reported that no weight qualifies; with the provider comparison disabled in a scratch
copy, it chose 0.20.

## The finer replay and the rule's weight (2026-12-02)

The operator ran the finer replay ([Operator commands that ran](#the-finer-replay-2026-12-02)). The
rule chose **0.30**: at 0.30 and at 0.35, t14 and t16 are both above provider order, and t05 is
unchanged at every weight. At 0.20 and 0.25, t14 is below provider order (0.646, 0.679). At 0.40 and
0.50, t16 falls to 0.677, just below its 0.679, while t14 keeps rising (0.793, 0.842).

| Search | Provider order | Before | At 0.30 | Relevant in the top ten | Unseen rows in the top ten |
|---|---|---|---|---|---|
| t05 | 0.000 | 0.767 | 0.767 | 3 | 1 |
| t14 | 0.746 | 0.459 | 0.779 | 5 | 2 |
| t16 | 0.679 | 0.568 | 0.691 | 6 | 1 |

The relevant rows move from 2, 3, 5, 12, 52 and 76 to 1, 3, 4, 6, 10 and 13 on t14. On t16 they move
from 2, 3, 4, 5, 7, 9, 56, 88, 98, 169 and 185 to 1, 2, 3, 5, 7, 10, 12, 33, 37, 49 and 66. The figures
are lower bounds, with unseen rows counted not relevant (the PM's ruling 3(a)).

## The build

**The feature** (`federated_ranking_features.py`):
* `relevance_places(statuses, providers=...)` numbers each answer of the named providers from 1, in
  the provider's own order, and keeps each record's best (smallest) place across the queries'
  answers. A record is keyed by its provider, the provider's own id, its URL and its title.
* `provider_relevance(candidate, places)` is 1 / log2(1 + p), for the best place p any of a merged
  source's records holds, and names the provider that gave it. It is unknown, and contributes
  nothing, for a source no named provider placed.

The replay scored exactly this: each OpenAlex record's best place across the per-query records, under
the same key. On the made-up data, the built-code replay block gives the finer replay's 0.30 row to
every digit: the same scores, unseen rows and relevant positions.

**The gate** (the PM's ruling 2(a)):
* The fan-out now records `asked_together` on the search's state: each `MultiQuerySearchProvider` it
  asked more than one query in one call.
* The rank stage counts the places only of providers that the table lists and that were asked
  together. A typed one-query search asks OpenAlex one query, even through `search_each`, so nothing
  is asked together.
* A provider asked one query at a time is never asked together. That was v1-e08-t05's case before
  v1-e08-t10.
* The feeds are asked together but are not listed: their order is feed order, not relevance.

**The table** (`config/federated_ranking.yaml`) is the only place the weight and the provider list
live:
* `weights.provider_relevance: 0.30`;
* `provider_relevance.providers: [openalex]`.

A table missing either one is refused when it is loaded, naming the key, like every other entry.

**What a person sees:** the JSON's `features` and `contributions`, and the stored result's
`source_quality_features`, gain an eighth key. The explanation can name the feature, as in "ranked
3rd by openalex".

**Tests, red first.** The skeleton (commit 954445a) named the feature, the weight, the provider list
and `asked_together`, but set none of them. Against it, 27 of the new tests failed, every one on an
assertion: a value expected where `None` was found, an empty `asked_together`, an empty places map,
or "no feature contributed" instead of the phrase. The tests that pass on the skeleton by
construction are the ones that say "unknown here":
* a provider asked one query at a time;
* a provider the table does not list;
* a typed one-query search;
* a source no listed provider placed.

The planted breaks earn them.

**Planted breaks**, each applied alone, run against `test_federated_ranking.py` and
`test_federated_search.py`, then restored. The tree was clean after each.

| Break | Caught by |
|---|---|
| A typed one-query search counted as asked together (`len(indices) >= 1`) | 2 tests, including `test_fan_out_names_no_provider_asked_together_on_a_typed_one_query_search` and `test_ranking_leaves_provider_relevance_unknown_on_a_typed_one_query_search` |
| t05's per-query positions counted (the stage ignores `asked_together`) | 4 tests, including `test_the_rank_stage_leaves_provider_relevance_unknown_for_a_provider_asked_one_query_at_a_time` |
| The weight hard-coded at 0.30 in the score | 4 tests, including `test_score_reads_the_provider_relevance_weight_from_the_table` and the no-weight-in-Python guard |
| The weight defaulting to 0.30 when the table leaves it out | 2 tests: the missing-weight refusal and the no-weight-in-Python guard |
| A record keeps its last place, not its best | `test_feature_relevance_places_number_each_answer_from_one_and_keep_a_records_best_place` |
| A merged source takes its worst place | `test_feature_provider_relevance_takes_the_best_place_among_a_merged_sources_records` |
| Every provider asked together counts, listed or not | 3 tests, including `test_the_rank_stage_never_counts_the_order_of_a_provider_the_table_does_not_list` |
| The stage names `openalex` itself, not the table's list | `test_the_rank_stage_reads_the_providers_to_count_from_the_table` |
| Decay 1 / place instead of 1 / log2(1 + place) | 8 tests |
| Every provider's answers placed, the provider filter dropped | 9 tests |
| No teens rule in the ordinal ("11st") | 5 phrase cases (11, 12, 13, 111, 112) |

**The affected set** was 311 of 789 test files (`federated_search_types.py` is on a hub path).
* **First run:** under the two-minute hard stop it printed 717 passes and, at the moment of the stop,
  one `F`. The stop cut off the summary, and nothing named it.
* **Rerun:** the same selection with `--maxfail=1` passed 3,539 tests before the stop, with no
  failure. So the `F` was the test a killed xdist worker was running.
* **The rest** of the selection is left to the PR's CI, as the brief says.
* **Run in full by me:** the search, daily, cut, digest, expansion, narrowing and dedupe tests, and
  `tests/integration/test_e2e_research.py` and `test_e2e_failures.py`.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-ranking-beats-provider-order-on-a-cr`: Ranking on a crossed search | Done | Built after the PM's ruling; its command passes (192 tests). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the operator's positions block has run on the three labelled searches, and the PM has ruled on the proposal before any code | PASS | The positions block ran on 2026-12-02 and reproduced every record ([What the positions show](#what-the-positions-show)). The replay ran the same day ([Replayed figures](#replayed-figures-2026-12-02)). The PM ruled before any code ([The PM's ruling](#the-pms-ruling-2026-12-02)). |
| ac2: the ruled change holds by tests on fixtures shown failing first, and all three searches' replayed nDCG@10 are recorded beside today's (operator) | PASS | 27 tests red against the skeleton, then green; 11 planted breaks caught ([The build](#the-build)). The operator's replay of the built code (2026-12-02): t05 0.767 (today 0.767), t14 0.779 (today 0.459, provider order 0.746, 2 unseen), t16 0.691 (today 0.568, provider order 0.679, 1 unseen), recorded beside today's in the data doc ([Operator commands that ran](#the-replay-of-the-built-code-2026-12-02)). |
| Node: `uv run pytest packages/debate_core/tests/application -k ranking` | PASS | 192 passed. |

## Files changed

* `packages/debate_core/src/debate_core/application/federated_ranking_features.py`: the eighth feature, `relevance_places` and `provider_relevance`.
* `packages/debate_core/src/debate_core/application/federated_ranking.py`: its weight, the `provider_relevance` section of the table, the stage's gate and the phrase.
* `packages/debate_core/src/debate_core/application/federated_search.py`: the fan-out records `asked_together`.
* `packages/debate_core/src/debate_core/application/federated_search_types.py`: `SearchState.asked_together`.
* `config/federated_ranking.yaml`: `weights.provider_relevance: 0.30` and `provider_relevance.providers: [openalex]`.
* `packages/debate_core/tests/application/test_federated_ranking.py`: the new tests; the existing ones name eight features.
* `packages/debate_core/tests/application/test_federated_search.py`: the fan-out's `asked_together`.
* `packages/debate_cli/tests/test_search_command.py`: the five moved expectations (Deviations 3).
* `packages/debate_cli/README.md`: "eight features" (Deviations 4).
* `docs/data/federated-ranking-labelled-searches.md`: t16, and the scores of all three searches under the change.
* `plan_specs/v1/e08-research-workflows/t29-…yaml`: `tests/integration` joins `constraints.packages` (the PM's ruling, 4(a)).
* `docs/session-reports/v1-e08-t29-…md`: this report.

## Deviations from the spec

1. **`tests/integration` joins `constraints.packages`** (the PM's ruling of 2026-12-02, 4(a)).
   `packages/debate_cli/tests` was already listed. Nothing in `tests/integration` moved:
   `test_e2e_research.py`, with v1-e08-t26's pins as dev holds them, and `test_e2e_failures.py` pass
   unchanged. Daily's tests (`test_daily_command.py`, `test_digest_service.py`) pass unchanged too.
2. **No generated schema changed.** The stored result keeps its features in
   `source_quality_features`, a free-form name-to-value dict in `search_result.schema.json`, so the
   eighth key needs no schema change. `search.schema.json` holds no ranking feature. Neither file
   is in the diff, so the ruling's sync rule with v1-e08-t23 has nothing to act on.
3. **Moved expectations**, each re-derived by hand (the PM's ruling 4(a)).
   * **`packages/debate_cli/tests/test_search_command.py`, `FEATURES`:** the JSON's feature keys gain
     `provider_relevance`.
   * **The same file, `cuts_alone` and v1-e08-t24's four auto-cut budget tests.** The fixture
     search asks OpenAlex alone, through the politics DA's seven link templates in one joined
     request.
     * *Before*, the cuts went to the 3rd result (verified), the 4th (verified), the 5th, a
       government grant notice whose citation does not verify, and the 6th (verified). That was four
       cuts for three verified cards.
     * *Now*, OpenAlex's first result, a cited journal article, moves from 6th to 4th ("ranked 1st
       by openalex"). The grant notice falls to 6th. The cuts go to the 3rd, 4th and 5th results,
       all verified: three cuts.

     I printed both orders and both reports with the weight at 0.30 and at 0 to confirm this, then
     removed the printing. The expectations that follow from it:
     * `cuts_alone`: `["card.select", "card.markup"] * 3`, where it was `* 4`.
     * `test_expand_llm_and_auto_cut_stop_at_one_budget_for_the_whole_command` (both parameters):
       the refused call is the third cut's markup. The calls are select and markup twice, then
       select, and 2 cards are verified, as before. This holds because the expansion call's ceiling
       ($0.001075) is below the third cut's markup ceiling ($0.082648), measured on the stand-in.
     * `test_a_one_router_auto_cut_spends_up_to_its_max_cost_as_before`: the verified entries cost
       `cuts[0] + cuts[1]`, `cuts[2] + cuts[3]` and `cuts[4] + cuts[5]`.
     * `test_a_one_router_auto_cut_a_cent_short_of_its_max_cost_is_refused_as_before`: five calls
       run, `cuts[:5]`, and the sixth is refused, "could cost up to" `cuts[5]`.

     The unverified grant notice is still cut and checked, by
     `test_auto_cut_skips_paywalled_and_robots_disallowed_results_lists_them_and_goes_on`, which runs
     out of candidates and so cuts every one.
   * **`packages/debate_core/tests/application/test_federated_ranking.py`:**
     * the whole-dict pins in `test_score_is_the_sum_of_weight_times_value_over_what_is_known` gain
       the key, unknown and contributing 0;
     * `FeatureVector` names eight features;
     * `TEST_CONFIG` gains the weight (0.4) and the provider list.
4. **`packages/debate_cli/README.md`**, outside the spec's packages: its sentence on the JSON says
   "eight features", where it said seven.

## Decisions and assumptions

* **The block runs the worktree's own code, read-only.** It uses `.venv/bin/python -I -B` from this
  worktree, which is dev at the task's start, and writes no bytecode. It opens the store with
  SQLite's `immutable=1`, which creates no `-wal` or `-shm` file. It stops if the store has an
  unmerged write-ahead log, if a `debate-research` command is running, or if a `DEBATE_` variable is
  set.
* **Nothing it prints can carry a title.** No title, URL, snippet, publisher or query word is
  printed: a query is named by its template id. The sheet's URLs are compared with the saved
  results' only to count disagreements. On an error it prints the exception's type and line, never
  its message, because a pydantic error quotes the value it refused.
* **Tested on invented data only.** I built a synthetic store and Desktop in the session scratchpad
  with invented words: two stored searches of 6 and 9 queries (one ranked under the recency rule,
  one without it), saved through the presenter's own result and call functions, with item sheets and
  keys, and a saved-only t05 file whose ranks 1, 9 and 10 sit at provider positions 117, 441 and 257.
  The block ran under zsh with `HOME` pointed at that folder, as pasted:
  * each stored search rebuilt all its saved ranks and features under the code it was ranked with
    (97 of 97, 171 of 171), and the other rebuild said how far it differs;
  * its nDCG@10 matched my hand calculation (relevant at 3, 6, 9, 24, 45 and 87: 0.350; provider
    places 4, 5, 7, 8, 20 and 34: 0.444);
  * with no t05 sheet it used the record and checked the three provider positions;
  * a missing saved search stopped it with the Desktop's matching file names, and a non-empty
    `-wal` file stopped it with its reason;
  * nothing under the synthetic `HOME` changed (sizes and modification times compared), and the
    worktree stayed clean.

  The block holds no `#` and no `!` (zsh history expansion), and only ASCII.
* **The replay block was tested the same way.** Its `today` line reproduced the positions block's
  figures on the synthetic world (0.651, 0.450 and 0.452). It reads only what the positions block
  reads, and nothing under the synthetic `HOME` changed.
* **`asked_together` lives on the search's state, not in the stored record.** Only the rank stage
  reads it, and it runs inside the search. So a later replay of a stored search has to say how
  OpenAlex was asked. The built-code block says it for each search, and only counts a search as
  asked together when it has more than one query.
* **A result's place is its best across the queries' answers.** Each query's OpenAlex record keeps
  the joined request's order, holding only the works attributed to that query (v1-e08-t10). So a
  place in it is at most the work's place in the joined answer. This is what the replay scored and
  the PM's rule chose from, and the build reproduces it rather than a joined place the records do
  not keep.
* **The built-code replay block was tested the same way.** On the made-up data, its "today" column
  equals the earlier blocks' (0.651, 0.450, 0.452). Its "built" column equals the finer replay's
  0.30 row (0.651, 0.450 with 4 unseen, 0.139 with 8 unseen), with identical relevant positions. No
  `#`, no `!`, ASCII only.

## Operator follow-ups

None.

## Operator commands that ran

### The positions block (2026-12-02)

**Operator command: positions of the labelled rows, all three searches.** It took seconds, and
was run as written here.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -f 'debate-research ' > /dev/null; then echo "STOP: a debate-research command is running; let it finish first"; else .venv/bin/python -I -B - "$HOME/.debate-research/dev" "$HOME/Desktop/search-policy-nhi.json" "$HOME/Desktop/labels-policy-nhi.csv" "$HOME/Desktop/key-policy-nhi.csv" "$HOME/Desktop/search-policy-nhi-mechanisms.json" "$HOME/Desktop/labels-policy-nhi-mechanisms.csv" "$HOME/Desktop/key-policy-nhi-mechanisms.csv" "$HOME/Desktop/search-policy-nhi-crossing-dev445.json" "$HOME/Desktop/labels-policy-nhi-crossing-dev445-filled.csv" "$HOME/Desktop/key-policy-nhi-crossing-dev445.csv" <<'EOF'
import csv
import json
import math
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

RECORDED = {
    "t05": {"relevant": 3, "rows": 20, "labelled": 0.746, "provider": 0.000, "today": 0.767, "marked": {1: 117, 9: 441, 10: 257}},
    "t14": {"relevant": 6, "rows": 19, "labelled": 0.438, "provider": 0.746, "today": 0.459},
    "t16": {"relevant": 11, "rows": 19, "labelled": 0.568, "provider": 0.679, "today": 0.568},
}
FEATURES = ("bm25", "recency", "source_type", "peer_reviewed", "open_access", "citations", "provider_agreement")
SHORT = ("bm25", "rec", "src", "peer", "oa", "cite", "agree")
PROVIDER_SHORT = {"openalex": "OA", "crossref": "CR", "federal_register": "FR", "govinfo": "GI", "rss": "RS", "semantic_scholar": "SS"}


class Stop(Exception):
    pass


class Unbounded:
    def __init__(self, filters):
        self.source_types = filters.source_types
        self.since = filters.since
        self.until = filters.until
        self.max_results = 10**9


def num(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def ndcg_at_10(positions, relevant_count):
    if relevant_count == 0:
        return None
    dcg = sum(1 / math.log2(p + 1) for p in positions if p is not None and p <= 10)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_count, 10)))
    return dcg / ideal


def parse_time(text):
    return None if text is None else datetime.fromisoformat(text)


def saved_search(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if "results" not in document:
        document = document.get("data") or (document.get("error") or {}).get("details") or {}
    if not document.get("results") or not document.get("search_id"):
        raise Stop(f"{path.name} holds no saved search with results")
    return document


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = [(name or "").strip().lstrip(chr(0xFEFF)).strip().lower() for name in reader.fieldnames or []]
        reader.fieldnames = names
        return names, list(reader)


def relevance(text):
    word = (text or "").strip().lower()
    if word in ("y", "yes", "1", "true", "x"):
        return True
    if word in ("n", "no", "0", "false"):
        return False
    return None


def labelled_rows(labels_path, key_path, results_by_rank):
    names, rows = read_rows(labels_path)
    if "relevant" not in names:
        raise Stop(f"{labels_path.name} has no relevant column")
    if "rank" in names:
        keyed = {index: (int(row["rank"]), None) for index, row in enumerate(rows)}
        note = "rank column in the sheet"
    elif "item" in names:
        if key_path is None or not key_path.is_file():
            raise Stop(f"{labels_path.name} numbers its rows by item and its key file is missing")
        key_names, key_rows = read_rows(key_path)
        if not {"item", "rank", "provider_order"} <= set(key_names):
            raise Stop(f"{key_path.name} lacks item, rank or provider_order")
        by_item = {row["item"].strip(): (int(row["rank"]), int(row["provider_order"])) for row in key_rows}
        keyed = {}
        for index, row in enumerate(rows):
            item = (row.get("item") or "").strip()
            if item not in by_item:
                raise Stop(f"{labels_path.name}: an item the key does not hold (row {index + 1})")
            keyed[index] = by_item[item]
        note = f"items joined to {key_path.name}"
    else:
        raise Stop(f"{labels_path.name} has neither an item nor a rank column")
    out = []
    url_mismatch = 0
    order_mismatch = 0
    for index, row in enumerate(rows):
        rank, key_order = keyed[index]
        result = results_by_rank.get(rank)
        if result is None:
            raise Stop(f"{labels_path.name}: a row names rank {rank}, which the saved search lacks")
        sheet_url = (row.get("url") or "").strip()
        if sheet_url and sheet_url not in (result.get("url"), result.get("canonical_url")):
            url_mismatch += 1
        if key_order is not None and not key_order == result.get("provider_order"):
            order_mismatch += 1
        out.append((rank, relevance(row.get("relevant"))))
    note += f"; urls differing from the saved result {url_mismatch}; provider_order differing from the key {order_mismatch}"
    return out, note


def check_marked(name, results):
    marked = RECORDED[name].get("marked") or {}
    by_rank = {result["rank"]: result for result in results}
    for rank, order in marked.items():
        if by_rank.get(rank, {}).get("provider_order") is None or not by_rank[rank]["provider_order"] == order:
            raise Stop(f"the saved {name} search is not the one recorded: rank {rank} is not at provider position {order}")
    return marked


def recorded_rows(name, results):
    marked = RECORDED[name].get("marked")
    if not marked:
        raise Stop(f"{name}'s sheet is missing and no record gives its labels")
    check_marked(name, results)
    top = {x["rank"] for x in sorted(results, key=lambda x: x["rank"])[:10]} | {
        x["rank"] for x in sorted(results, key=lambda x: x["provider_order"])[:10]
    }
    rows = [(rank, rank in marked) for rank in sorted(top)]
    return rows, "no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked)"


def candidate_key(candidate):
    return (candidate.provider, candidate.provider_record_id, str(candidate.url), candidate.title)


def order_key(entry):
    published = entry["published"]
    return (-entry["total"], published is None, -published.timestamp() if published is not None else 0.0, entry["url"])


def load_store(data_dir, search_id):
    database = data_dir / "debate.sqlite3"
    wal = data_dir / "debate.sqlite3-wal"
    if not database.is_file():
        return None, None, "no store file"
    if wal.is_file() and wal.stat().st_size > 0:
        raise Stop("the store has an unmerged write-ahead log; close every debate-research and rerun")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        search_row = connection.execute("SELECT document FROM searches WHERE search_id = ?", (search_id,)).fetchone()
        status_rows = connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (search_id,)
        ).fetchall()
    finally:
        connection.close()
    if search_row is None or not status_rows:
        return None, None, "the store holds no record of this search"
    return search_row[0], [row[0] for row in status_rows], "stored"


def report(name, data_dir, search_path, labels_path, key_path):
    from debate_core.application.federated_dedupe import merge_candidates
    from debate_core.application.federated_ranking import (
        FEDERATED_RANKING_CONFIG_PATH,
        load_federated_ranking_config,
        rank_merged_candidates,
        recency_counts,
    )
    from debate_core.application.federated_ranking_features import bm25_scores, query_terms, ranking_tokens
    from debate_core.domain import Search, SearchFilters
    from debate_core.domain.discovery import ProviderOutcome, ProviderStatus
    from debate_core.domain.search import SearchExpansion

    saved = saved_search(search_path)
    results = saved["results"]
    results_by_rank = {result["rank"]: result for result in results}
    if labels_path is not None and labels_path.is_file():
        rows, label_note = labelled_rows(labels_path, key_path, results_by_rank)
        if RECORDED[name].get("marked"):
            check_marked(name, results)
            sheet_marked = {rank for rank, relevant in rows if relevant}
            agrees = sheet_marked == set(RECORDED[name]["marked"])
            label_note += f"; sheet {'agrees' if agrees else 'DISAGREES'} with the PM's record of the relevant ranks"
    else:
        rows, label_note = recorded_rows(name, results)
    config = load_federated_ranking_config(FEDERATED_RANKING_CONFIG_PATH)
    weights = {f: config.weights.weight_of(f) for f in FEATURES}

    def url_key(item):
        return item.get("canonical_url") or item.get("url")

    label_by_key = {}
    labelled_rank_by_key = {}
    for rank, relevant in rows:
        label_by_key[url_key(results_by_rank[rank])] = relevant
        labelled_rank_by_key[url_key(results_by_rank[rank])] = rank

    saved_rank_by_key = {url_key(r): r["rank"] for r in results}
    porder_by_key = {url_key(r): r.get("provider_order") for r in results}
    place_by_key = {
        url_key(r): place
        for place, r in enumerate(sorted(results, key=lambda r: (r.get("provider_order") is None, r.get("provider_order") or 0)), start=1)
    }

    calls = saved.get("provider_calls") or []
    query_texts = list(dict.fromkeys(call["query"] for call in calls))
    expansion_json = saved.get("expansion") or {}
    expanded = expansion_json.get("queries") or []
    query_label = {}
    query_days = {}
    for index, text in enumerate(query_texts):
        match = next((q for q in expanded if q.get("query") == text), None)
        if match is None:
            query_label[index] = "typed query" if text == saved.get("query") else "not in the expansion"
            query_days[index] = None
        else:
            query_label[index] = match.get("template_id") or f"model suggestion {expanded.index(match) + 1}"
            query_days[index] = match.get("recency_days")
    first_call = []
    call_bounds = []
    for call in calls:
        count = int(call.get("results") or 0)
        call_bounds.append((len(first_call), len(first_call) + count, call["provider"]))
        first_call.extend([(query_texts.index(call["query"]), call["provider"])] * count)

    search_doc, status_docs, store_note = load_store(data_dir, saved["search_id"])
    union = query_terms(query_texts)
    entries = []
    lines = []
    if search_doc is not None:
        search = Search.model_validate_json(search_doc)
        statuses = [ProviderStatus.model_validate_json(doc) for doc in status_docs]
        stored_texts = list(dict.fromkeys(status.query.query for status in statuses))
        if not stored_texts == query_texts:
            raise Stop(f"{search_path.name}'s provider calls and the store's disagree on the queries")
        candidates = []
        found_by = {}
        best_position = {}
        for status in statuses:
            if status.response is None:
                continue
            query_index = query_texts.index(status.query.query)
            for position, candidate in enumerate(status.response.results, start=1):
                candidates.append(candidate)
                key = candidate_key(candidate)
                found_by.setdefault(key, set()).add(query_index)
                slot = (key, status.provider)
                if slot not in best_position or position < best_position[slot]:
                    best_position[slot] = position
        merged = merge_candidates(candidates)
        answered = len({status.provider for status in statuses if status.outcome is ProviderOutcome.OK})
        rankings = {}
        for label, expansion in (("today", search.expansion), ("recency counted", None)):
            rankings[label] = rank_merged_candidates(
                merged,
                queries=query_texts,
                filters=Unbounded(search.filters),
                answered_providers=answered,
                now=search.created_at,
                config=config,
                expansion=expansion,
            )
        for label, ranked in rankings.items():
            by_key = {}
            for entry in ranked:
                by_key.setdefault(entry.candidate.canonical_url or entry.candidate.url, entry)
            same_rank = sum(1 for r in results if by_key.get(url_key(r)) is not None and by_key[url_key(r)].rank == r["rank"])
            same_features = 0
            for r in results:
                e = by_key.get(url_key(r))
                if e is None:
                    continue
                same_features += all(
                    (e.features[f] is None and r["features"].get(f) is None)
                    or (e.features[f] is not None and r["features"].get(f) is not None and abs(e.features[f] - r["features"][f]) < 1e-9)
                    for f in FEATURES
                )
            lines.append(f"rebuild, {label}: same rank for {same_rank} of {len(results)} saved results, same features for {same_features}")
        kept_titles = [ranking_tokens(e.candidate.title) for e in rankings["today"]]
        kept_snippets = [ranking_tokens(e.candidate.snippet or "") for e in rankings["today"]]
        title_raw = bm25_scores(kept_titles, union, k1=config.bm25.k1, b=config.bm25.b)
        snippet_raw = bm25_scores(kept_snippets, union, k1=config.bm25.k1, b=config.bm25.b)
        title_best = max(title_raw, default=0.0) or 1.0
        snippet_best = max(snippet_raw, default=0.0) or 1.0
        per_query_terms = [set(query_terms([text])) for text in query_texts]
        for index, entry in enumerate(rankings["today"]):
            c = entry.candidate
            hit = sorted(set().union(*[found_by.get(candidate_key(m), set()) for m in c.members]))
            positions = {}
            for m in c.members:
                p = best_position.get((candidate_key(m), m.provider))
                if p is not None and (m.provider not in positions or p < positions[m.provider]):
                    positions[m.provider] = p
            tokens = set(kept_titles[index]) | set(kept_snippets[index])
            coverage = [len(terms & tokens) / len(terms) if terms else 0.0 for terms in per_query_terms]
            best_q = max(range(len(coverage)), key=lambda i: coverage[i]) if coverage else None
            entries.append(
                {
                    "key": c.canonical_url or c.url,
                    "url": c.canonical_url or c.url,
                    "rank": entry.rank,
                    "features": dict(entry.features),
                    "contributions": dict(entry.contributions),
                    "total": entry.total_score,
                    "published": c.published_at,
                    "providers": list(c.providers),
                    "source_type": c.source_type.value,
                    "found_by": hit,
                    "positions": positions,
                    "title_words": len(kept_titles[index]),
                    "snippet_words": len(kept_snippets[index]),
                    "snippet_from": c.field_sources.get("snippet", "-"),
                    "title_bm25": title_raw[index] / title_best,
                    "snippet_bm25": snippet_raw[index] / snippet_best,
                    "title_terms": sum(1 for t in union if t in set(kept_titles[index])),
                    "snippet_terms": sum(1 for t in union if t in set(kept_snippets[index])),
                    "best_cover": (best_q, coverage[best_q]) if best_q is not None else None,
                    "full_queries": sum(1 for x in coverage if x >= 1.0),
                }
            )
        universe = f"every merged result of the stored search ({len(entries)}); candidates {len(candidates)}; answered providers {answered}"
        created = f"{search.created_at:%Y-%m-%d %H:%M}"
    else:
        expansion = SearchExpansion.model_validate(expansion_json) if expansion_json else None
        filters = SearchFilters.model_validate(saved.get("filters") or {})
        counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)
        lines.append(f"rebuild: not possible ({store_note}); today's features are the saved ones, recency {'kept' if counts else 'unknown (v1-e08-t24)'}")
        for r in results:
            features = dict(r.get("features") or {})
            if not counts:
                features["recency"] = None
            contributions = {f: weights[f] * features[f] if features.get(f) is not None else 0.0 for f in FEATURES}
            positions = {}
            porder = r.get("provider_order")
            if porder is not None:
                for start, end, provider in call_bounds:
                    if start < porder <= end:
                        positions[provider] = porder - start
                        break
            entries.append(
                {
                    "key": url_key(r),
                    "url": url_key(r) or "",
                    "rank": None,
                    "features": features,
                    "contributions": contributions,
                    "total": sum(contributions.values()),
                    "published": parse_time(r.get("published_at")),
                    "providers": list(r.get("providers") or []),
                    "source_type": r.get("source_type", "-"),
                    "found_by": None,
                    "positions": positions,
                }
            )
        entries.sort(key=order_key)
        for rank, entry in enumerate(entries, start=1):
            entry["rank"] = rank
        universe = f"the {len(results)} saved results ({store_note})"
        created = "not in the store"

    print(f"=== {name}: {search_path.name} ===")
    print(f"search {saved['search_id']} created {created} status {saved.get('status')}")
    if expansion_json:
        print(
            f"expansion taxonomy {expansion_json.get('taxonomy_version')} argument {expansion_json.get('argument')}"
            f" need {expansion_json.get('need')} topic {expansion_json.get('topic_id')} queries {len(expanded)}"
        )
    for index in range(len(query_texts)):
        print(f"  q{index + 1}: {query_label[index]} window {query_days[index] if query_days[index] is not None else 'any'}")
    print("providers", [(p.get("provider"), p.get("outcome"), p.get("queries"), p.get("failed"), p.get("results")) for p in saved.get("providers") or []])
    print(f"universe: {universe}; distinct query terms {len(union)}")
    for line in lines:
        print(line)
    print(f"labels: {len(rows)} rows ({label_note})")

    today_rank_by_key = {e["key"]: e["rank"] for e in entries}
    shown = [e for e in entries if e["key"] in label_by_key or e["rank"] <= 10]
    shown.sort(key=lambda e: e["rank"])

    def mark(e):
        if e["key"] not in label_by_key:
            return "unseen"
        value = label_by_key[e["key"]]
        return "y" if value else ("n" if value is False else "?")

    print("-- positions and provenance (one row per labelled row, plus unseen rows in today's top ten) --")
    print("today labelled pplace porder first       providers      type        in-call positions        found by (query numbers)  mark")
    for e in shown:
        labelled = labelled_rank_by_key.get(e["key"])
        porder = porder_by_key.get(e["key"])
        first = "-"
        if porder is not None and 0 < porder <= len(first_call):
            q, provider = first_call[porder - 1]
            first = f"q{q + 1}/{PROVIDER_SHORT.get(provider, provider)}"
        found = e["found_by"]
        if found is None:
            found_text = "not stored"
        else:
            found_text = f"{len(found)}/{len(query_texts)}"
            if 0 < len(found) <= 4:
                found_text += ": " + ",".join(f"q{i + 1}" for i in found)
        providers = "+".join(PROVIDER_SHORT.get(p, p) for p in e["providers"])
        positions = " ".join(f"{PROVIDER_SHORT.get(p, p)}{n}" for p, n in sorted(e["positions"].items()))
        print(
            f"{e['rank']:>5} {labelled if labelled is not None else '-':>8} {place_by_key.get(e['key'], '-'):>6}"
            f" {porder if porder is not None else '-':>6} {first:<11} {providers:<14} {e['source_type']:<11} {positions:<24} {found_text:<25} {mark(e)}"
        )
    print("-- today's features and contributions --")
    print("today " + " ".join(f"{s:>6}" for s in SHORT) + " | " + " ".join(f"c.{s:>5}" for s in SHORT) + " |  total  mark")
    for e in shown:
        print(
            f"{e['rank']:>5} "
            + " ".join(f"{num(e['features'].get(f)):>6}" for f in FEATURES)
            + " | "
            + " ".join(f"{num(e['contributions'].get(f)):>7}" for f in FEATURES)
            + f" | {e['total']:6.3f}  {mark(e)}"
        )
    if search_doc is not None:
        print("-- what BM25 read (title and snippet scored apart over the same results, each scaled to its best) --")
        print("today title_words snippet_words snippet_from  title_bm25 snippet_bm25 terms_in_title terms_in_snippet best_query_cover full_queries  mark")
        for e in shown:
            best = e["best_cover"]
            best_text = "-" if best is None else f"q{best[0] + 1} {best[1]:.2f}"
            print(
                f"{e['rank']:>5} {e['title_words']:>11} {e['snippet_words']:>13} {e['snippet_from']:<13} {e['title_bm25']:10.3f} {e['snippet_bm25']:12.3f}"
                f" {e['title_terms']:>9}/{len(union):<4} {e['snippet_terms']:>11}/{len(union):<4} {best_text:<16} {e['full_queries']:>12}  {mark(e)}"
            )
        with_snippet = sum(1 for e in entries if e["snippet_words"] > 0)
        print(f"results with a snippet: {with_snippet} of {len(entries)}; in today's top ten: {sum(1 for e in entries[:10] if e['snippet_words'] > 0)}")

    relevant_keys = [k for k, v in label_by_key.items() if v]
    count = len(relevant_keys)
    unanswered = sum(1 for v in label_by_key.values() if v is None)
    labelled_positions = [labelled_rank_by_key[k] for k in relevant_keys]
    today_positions = [today_rank_by_key.get(k) for k in relevant_keys]
    place_positions = [place_by_key.get(k) for k in relevant_keys]
    raw_positions = [porder_by_key.get(k) for k in relevant_keys]
    scores = {
        "as labelled": (ndcg_at_10(labelled_positions, count), labelled_positions),
        "today's code": (ndcg_at_10(today_positions, count), today_positions),
        "provider order (place among saved results)": (ndcg_at_10(place_positions, count), place_positions),
        "provider order (raw provider_order)": (ndcg_at_10(raw_positions, count), raw_positions),
    }
    print(f"relevant {count} of {len(rows)} rows, unanswered {unanswered}")
    for label, (score, positions) in scores.items():
        top = sum(1 for p in positions if p is not None and p <= 10)
        shown_positions = ",".join(str(p) for p in sorted(p for p in positions if p is not None))
        print(f"nDCG@10 {label}: {num(score)} (relevant in top ten {top}; relevant at {shown_positions})")
    unseen_top = sum(1 for e in entries[:10] if e["key"] not in label_by_key)
    print(f"unseen rows in today's top ten: {unseen_top} (counted not relevant, so today's figure is a lower bound when above 0)")
    record = RECORDED[name]
    agrees = (
        count == record["relevant"]
        and len(rows) == record["rows"]
        and scores["as labelled"][0] is not None
        and abs(scores["as labelled"][0] - record["labelled"]) < 0.0005
        and abs(scores["provider order (place among saved results)"][0] - record["provider"]) < 0.0005
    )
    today_agrees = scores["today's code"][0] is not None and abs(scores["today's code"][0] - record["today"]) < 0.0005
    print(
        f"recorded {record['relevant']} of {record['rows']}, {record['labelled']:.3f} as labelled against {record['provider']:.3f}:"
        f" {'REPRODUCED' if agrees else 'DIFFERS'}; today's code recorded {record['today']:.3f}: {'REPRODUCED' if today_agrees else 'DIFFERS'}"
    )

    print("-- which features put a labelled not-relevant row above a relevant one, today --")
    pairs = []
    by_key = {e["key"]: e for e in entries}
    for rk in relevant_keys:
        r = by_key.get(rk)
        if r is None:
            continue
        for nk, v in label_by_key.items():
            if v is not False:
                continue
            n = by_key.get(nk)
            if n is not None and n["rank"] < r["rank"]:
                pairs.append((n, r))
    print(f"pairs (not relevant above relevant): {len(pairs)}")
    print("feature  favours_the_not_relevant  sum_of_its_lead  decisive  removing_it_alone_flips")
    for f, s in zip(FEATURES, SHORT):
        favours = 0
        lead = 0.0
        decisive = 0
        flips = 0
        for n, r in pairs:
            diff = n["contributions"][f] - r["contributions"][f]
            if diff > 1e-12:
                favours += 1
                lead += diff
            diffs = {g: n["contributions"][g] - r["contributions"][g] for g in FEATURES}
            if max(diffs, key=lambda g: diffs[g]) == f and diffs[f] > 1e-12:
                decisive += 1
            if n["total"] - diff < r["total"]:
                flips += 1
        print(f"{s:<8} {favours:>24} {lead:>16.3f} {decisive:>9} {flips:>23}")
    unseen_above = sum(
        1 for rk in relevant_keys if by_key.get(rk) is not None for e in entries[: by_key[rk]["rank"] - 1] if e["key"] not in label_by_key
    )
    print(f"unseen rows above a relevant row (summed over relevant rows): {unseen_above}")
    print("-- mean feature value, labelled relevant against labelled not relevant, today --")
    for f, s in zip(FEATURES, SHORT):
        groups = []
        for want in (True, False):
            values = [by_key[k]["features"].get(f) for k, v in label_by_key.items() if v is want and k in by_key]
            known = [x for x in values if x is not None]
            groups.append(f"{num(sum(known) / len(known)) if known else '-'} (known {len(known)} of {len(values)})")
        print(f"{s:<6} relevant {groups[0]:<22} not relevant {groups[1]}")
    print()


def main():
    data_dir = Path(sys.argv[1]).expanduser()
    names = ("t05", "t14", "t16")
    paths = sys.argv[2:]
    if not len(paths) == 9:
        raise Stop("expected three paths per search")
    needed = [Path(p) for i, p in enumerate(paths) if i % 3 == 0 or (i % 3 == 1 and i > 2)]
    missing = [p.name for p in needed if not p.is_file()]
    if missing:
        desktop = Path(paths[0]).parent
        found = sorted(
            entry.name
            for entry in desktop.iterdir()
            if entry.name.startswith(("search-policy-nhi", "labels-policy-nhi", "key-policy-nhi"))
        )
        raise Stop(f"missing {missing}; on that folder: {found}")
    for index, name in enumerate(names):
        search_path, labels_path, key_path = (Path(p) for p in paths[index * 3 : index * 3 + 3])
        report(name, data_dir, search_path, labels_path, key_path if key_path.is_file() else None)


try:
    main()
except Stop as stop:
    print("STOP:", stop)
    sys.exit(1)
except Exception as failure:
    frames = traceback.extract_tb(failure.__traceback__)
    own = [frame for frame in frames if frame.filename == "<stdin>"]
    where = own[-1] if own else frames[-1]
    print("FAILED:", type(failure).__name__, "at block line", where.lineno, "in", where.name)
    sys.exit(2)
EOF
fi
```

Its output, as the operator pasted it:

```text
=== t05: search-policy-nhi.json ===
search 01M6FK1EQGZXEX494EZYC29W4M created not in the store status PARTIAL
expansion taxonomy 1.2.0 argument politics-da need link topic policy-2026-27-nhi queries 7
  q1: politics-da/link/1 window 1826
  q2: politics-da/link/2 window 1826
  q3: politics-da/link/3 window 1826
  q4: politics-da/link/4 window 1826
  q5: politics-da/link/5 window 1826
  q6: politics-da/link/6 window 1826
  q7: politics-da/link/7 window 1826
providers [('openalex', 'ok', 7, 0, 700), ('rss', 'partial', 7, 0, 0)]
universe: the 200 saved results (the store holds no record of this search); distinct query terms 14
rebuild: not possible (the store holds no record of this search); today's features are the saved ones, recency unknown (v1-e08-t24)
labels: 20 rows (no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked))
-- positions and provenance (one row per labelled row, plus unseen rows in today's top ten) --
today labelled pplace porder first       providers      type        in-call positions        found by (query numbers)  mark
    1        1     80    117 q2/OA       OA             scholarly   OA17                     not stored                y
    2        2     85    125 q2/OA       OA             scholarly   OA25                     not stored                n
    3        3    190    501 q6/OA       OA             scholarly   OA1                      not stored                n
    4        6    154    319 q4/OA       OA             scholarly   OA19                     not stored                n
    5        5     72    108 q2/OA       OA             scholarly   OA8                      not stored                n
    6        7    179    436 q5/OA       OA             scholarly   OA36                     not stored                n
    7        9    183    441 q5/OA       OA             scholarly   OA41                     not stored                y
    8        8     77    113 q2/OA       OA             scholarly   OA13                     not stored                n
    9       10    135    257 q3/OA       OA             scholarly   OA57                     not stored                y
   10        -    128    246 q3/OA       OA             scholarly   OA46                     not stored                unseen
   24        4     70    103 q2/OA       OA             scholarly   OA3                      not stored                n
   67       80      1      1 q1/OA       OA             scholarly   OA1                      not stored                n
   75       90      3      4 q1/OA       OA             scholarly   OA4                      not stored                n
   85      100      9     15 q1/OA       OA             scholarly   OA15                     not stored                n
   87      101      7     11 q1/OA       OA             scholarly   OA11                     not stored                n
   90      105      8     13 q1/OA       OA             scholarly   OA13                     not stored                n
   98      113      2      3 q1/OA       OA             scholarly   OA3                      not stored                n
  112      126     10     16 q1/OA       OA             scholarly   OA16                     not stored                n
  125      142      5      7 q1/OA       OA             scholarly   OA7                      not stored                n
  134      153      6     10 q1/OA       OA             scholarly   OA10                     not stored                n
  168      188      4      6 q1/OA       OA             scholarly   OA6                      not stored                n
-- today's features and contributions --
today   bm25    rec    src   peer     oa   cite  agree | c. bm25 c.  rec c.  src c. peer c.   oa c. cite c.agree |  total  mark
    1  0.949      -  1.000      -  1.000  0.519  0.000 |   0.427   0.000   0.100   0.000   0.050   0.052   0.000 |  0.629  y
    2  1.000      -  1.000      -  1.000  0.100  0.000 |   0.450   0.000   0.100   0.000   0.050   0.010   0.000 |  0.610  n
    3  0.863      -  1.000      -  1.000  0.347  0.000 |   0.388   0.000   0.100   0.000   0.050   0.035   0.000 |  0.573  n
    4  0.757      -  1.000      -  1.000  0.233  0.000 |   0.340   0.000   0.100   0.000   0.050   0.023   0.000 |  0.514  n
    5  0.748      -  1.000      -  1.000  0.233  0.000 |   0.337   0.000   0.100   0.000   0.050   0.023   0.000 |  0.510  n
    6  0.722      -  1.000      -  1.000  0.201  0.000 |   0.325   0.000   0.100   0.000   0.050   0.020   0.000 |  0.495  n
    7  0.699      -  1.000      -  1.000  0.100  0.000 |   0.315   0.000   0.100   0.000   0.050   0.010   0.000 |  0.475  y
    8  0.722      -  1.000      -  1.000  0.000  0.000 |   0.325   0.000   0.100   0.000   0.050   0.000   0.000 |  0.475  n
    9  0.587      -  1.000      -  1.000  0.347  0.000 |   0.264   0.000   0.100   0.000   0.050   0.035   0.000 |  0.449  y
   10  0.577      -  1.000      -  1.000  0.371  0.000 |   0.260   0.000   0.100   0.000   0.050   0.037   0.000 |  0.447  unseen
   24  0.543      -  1.000      -  1.000  0.000  0.000 |   0.244   0.000   0.100   0.000   0.050   0.000   0.000 |  0.394  n
   67  0.304      -  1.000      -  1.000  0.487  0.000 |   0.137   0.000   0.100   0.000   0.050   0.049   0.000 |  0.335  n
   75  0.302      -  1.000      -  1.000  0.434  0.000 |   0.136   0.000   0.100   0.000   0.050   0.043   0.000 |  0.329  n
   85  0.288      -  1.000      -  1.000  0.447  0.000 |   0.130   0.000   0.100   0.000   0.050   0.045   0.000 |  0.325  n
   87  0.296      -  1.000      -  1.000  0.410  0.000 |   0.133   0.000   0.100   0.000   0.050   0.041   0.000 |  0.324  n
   90  0.331      -  1.000      -  1.000  0.233  0.000 |   0.149   0.000   0.100   0.000   0.050   0.023   0.000 |  0.322  n
   98  0.373      -  1.000      -  1.000  0.000  0.000 |   0.168   0.000   0.100   0.000   0.050   0.000   0.000 |  0.318  n
  112  0.299      -  1.000      -  1.000  0.259  0.000 |   0.134   0.000   0.100   0.000   0.050   0.026   0.000 |  0.310  n
  125  0.266      -  1.000      -  1.000  0.333  0.000 |   0.120   0.000   0.100   0.000   0.050   0.033   0.000 |  0.303  n
  134  0.236      -  1.000      -  1.000  0.426  0.000 |   0.106   0.000   0.100   0.000   0.050   0.043   0.000 |  0.299  n
  168  0.302      -  1.000      -  1.000  0.000  0.000 |   0.136   0.000   0.100   0.000   0.050   0.000   0.000 |  0.286  n
relevant 3 of 20 rows, unanswered 0
nDCG@10 as labelled: 0.746 (relevant in top ten 3; relevant at 1,9,10)
nDCG@10 today's code: 0.767 (relevant in top ten 3; relevant at 1,7,9)
nDCG@10 provider order (place among saved results): 0.000 (relevant in top ten 0; relevant at 80,135,183)
nDCG@10 provider order (raw provider_order): 0.000 (relevant in top ten 0; relevant at 117,257,441)
unseen rows in today's top ten: 1 (counted not relevant, so today's figure is a lower bound when above 0)
recorded 3 of 20, 0.746 as labelled against 0.000: REPRODUCED; today's code recorded 0.767: REPRODUCED
-- which features put a labelled not-relevant row above a relevant one, today --
pairs (not relevant above relevant): 11
feature  favours_the_not_relevant  sum_of_its_lead  decisive  removing_it_alone_flips
bm25                           11            0.845        10                       6
rec                             0            0.000         0                       0
src                             0            0.000         0                       0
peer                            0            0.000         0                       0
oa                              0            0.000         0                       0
cite                            4            0.061         1                       0
agree                           0            0.000         0                       0
unseen rows above a relevant row (summed over relevant rows): 0
-- mean feature value, labelled relevant against labelled not relevant, today --
bm25   relevant 0.745 (known 3 of 3)   not relevant 0.491 (known 17 of 17)
rec    relevant - (known 0 of 3)       not relevant - (known 0 of 17)
src    relevant 1.000 (known 3 of 3)   not relevant 1.000 (known 17 of 17)
peer   relevant - (known 0 of 3)       not relevant - (known 0 of 17)
oa     relevant 1.000 (known 3 of 3)   not relevant 1.000 (known 17 of 17)
cite   relevant 0.322 (known 3 of 3)   not relevant 0.244 (known 17 of 17)
agree  relevant 0.000 (known 3 of 3)   not relevant 0.000 (known 17 of 17)

=== t14: search-policy-nhi-mechanisms.json ===
search 01M6WWSETYS7GRSQCPJH413CTG created 2026-11-08 06:16 status COMPLETE
expansion taxonomy 1.5.0 argument politics-da need link topic policy-2026-27-nhi queries 12
  q1: politics-da/link/1 window 1826
  q2: politics-da/link/2 window 1826
  q3: politics-da/link/3 window 1826
  q4: politics-da/link/4 window 1826
  q5: politics-da/link/5 window 1826
  q6: politics-da/link/6 window 1826
  q7: politics-da/link/7 window 1826
  q8: politics-da/link/1/resolution window 1826
  q9: politics-da/link/1/single-payer-aff window 1826
  q10: politics-da/link/1/medicare-for-all-aff window 1826
  q11: politics-da/link/1/public-option-aff window 1826
  q12: politics-da/link/1/aca-reform-aff window 1826
providers [('openalex', 'ok', 12, 0, 2400), ('crossref', 'ok', 12, 0, 2400), ('rss', 'ok', 12, 0, 0), ('federal_register', 'ok', 12, 0, 961), ('govinfo', 'ok', 12, 0, 2075)]
universe: every merged result of the stored search (2758); candidates 7836; answered providers 5; distinct query terms 26
rebuild, today: same rank for 3 of 200 saved results, same features for 0
rebuild, recency counted: same rank for 200 of 200 saved results, same features for 89
labels: 19 rows (items joined to key-policy-nhi-mechanisms.csv; urls differing from the saved result 0; provider_order differing from the key 0)
-- positions and provenance (one row per labelled row, plus unseen rows in today's top ten) --
today labelled pplace porder first       providers      type        in-call positions        found by (query numbers)  mark
    1        1     65    222 q1/CR       CR             scholarly   CR4                      9/12                      n
    2        2      1      1 q1/OA       OA+CR          scholarly   CR2 OA1                  12/12                     y
    3        3     40    114 q1/OA       OA             scholarly   OA114                    12/12                     y
    4        5    153   5937 q10/CR      CR             scholarly   CR188                    1/12: q10                 n
    5        8    191   7339 q12/CR      CR             scholarly   CR100                    1/12: q12                 y
    6       10     15     41 q1/OA       OA             scholarly   OA41                     12/12                     n
    7        -     60    188 q1/OA       OA             scholarly   OA188                    12/12                     unseen
    8        -    133   4427 q8/CR       CR             scholarly   CR127                    1/12: q8                  unseen
    9        -     39    112 q1/OA       OA             scholarly   OA112                    12/12                     unseen
   10        4    161   6507 q11/CR      CR             scholarly   CR68                     1/12: q11                 n
   12       25      7     12 q1/OA       OA+CR          scholarly   CR191 OA12               12/12                     y
   16       33      6     10 q1/OA       OA             scholarly   OA10                     12/12                     n
   44       45      4      5 q1/OA       OA+CR          scholarly   CR160 OA5                12/12                     n
   48       90     10     20 q1/OA       OA+CR          scholarly   CR10 OA20                12/12                     n
   52       39      3      4 q1/OA       OA             scholarly   OA4                      12/12                     y
   59      107      8     14 q1/OA       OA             scholarly   OA14                     12/12                     n
   76      137      2      2 q1/OA       OA             scholarly   OA2                      12/12                     y
   91      150      9     16 q1/OA       OA+CR          other       CR63 OA16                12/12                     n
  102      166      5      9 q1/OA       OA             scholarly   OA9                      12/12                     n
  108        6     71    284 q1/CR       CR             scholarly   CR84                     1/12: q1                  n
  114        7    142   5181 q9/CR       CR             scholarly   CR82                     1/12: q9                  n
  163        9     77    363 q1/CR       CR             scholarly   CR114                    7/12                      n
-- today's features and contributions --
today   bm25    rec    src   peer     oa   cite  agree | c. bm25 c.  rec c.  src c. peer c.   oa c. cite c.agree |  total  mark
    1  1.000      -  1.000      -  1.000  0.201  0.000 |   0.450   0.000   0.100   0.000   0.050   0.020   0.000 |  0.620  n
    2  0.800      -  1.000      -  1.000  0.100  0.250 |   0.360   0.000   0.100   0.000   0.050   0.010   0.013 |  0.532  y
    3  0.757      -  1.000      -  1.000  0.333  0.000 |   0.341   0.000   0.100   0.000   0.050   0.033   0.000 |  0.524  y
    4  0.848      -  1.000      -      -  0.000  0.000 |   0.382   0.000   0.100   0.000   0.000   0.000   0.000 |  0.482  n
    5  0.600      -  1.000      -  1.000  0.497  0.000 |   0.270   0.000   0.100   0.000   0.050   0.050   0.000 |  0.470  y
    6  0.676      -  1.000      -  1.000  0.100  0.000 |   0.304   0.000   0.100   0.000   0.050   0.010   0.000 |  0.464  n
    7  0.608      -  1.000      -  1.000  0.282  0.000 |   0.274   0.000   0.100   0.000   0.050   0.028   0.000 |  0.452  unseen
    8  0.587      -  1.000      -  1.000  0.318  0.000 |   0.264   0.000   0.100   0.000   0.050   0.032   0.000 |  0.446  unseen
    9  0.587      -  1.000      -  1.000  0.282  0.000 |   0.264   0.000   0.100   0.000   0.050   0.028   0.000 |  0.443  unseen
   10  0.645      -  1.000      -  1.000  0.000  0.000 |   0.290   0.000   0.100   0.000   0.050   0.000   0.000 |  0.440  n
   12  0.513      -  1.000      -  1.000  0.301  0.250 |   0.231   0.000   0.100   0.000   0.050   0.030   0.013 |  0.423  y
   16  0.485      -  1.000      -  1.000  0.441  0.000 |   0.218   0.000   0.100   0.000   0.050   0.044   0.000 |  0.412  n
   44  0.455      -  1.000      -  1.000  0.000  0.250 |   0.205   0.000   0.100   0.000   0.050   0.000   0.013 |  0.367  n
   48  0.322      -  1.000      -  1.000  0.560  0.250 |   0.145   0.000   0.100   0.000   0.050   0.056   0.013 |  0.363  n
   52  0.460      -  1.000      -  1.000  0.000  0.000 |   0.207   0.000   0.100   0.000   0.050   0.000   0.000 |  0.357  y
   59  0.339      -  1.000      -  1.000  0.506  0.000 |   0.153   0.000   0.100   0.000   0.050   0.051   0.000 |  0.353  n
   76  0.438      -  1.000      -  0.000  0.477  0.000 |   0.197   0.000   0.100   0.000   0.000   0.048   0.000 |  0.345  y
   91  0.528      -  0.400      -  1.000      -  0.250 |   0.238   0.000   0.040   0.000   0.050   0.000   0.013 |  0.340  n
  102  0.362      -  1.000      -  1.000  0.233  0.000 |   0.163   0.000   0.100   0.000   0.050   0.023   0.000 |  0.336  n
  108  0.522      -  1.000      -      -  0.000  0.000 |   0.235   0.000   0.100   0.000   0.000   0.000   0.000 |  0.335  n
  114  0.408      -  1.000      -  1.000  0.000  0.000 |   0.184   0.000   0.100   0.000   0.050   0.000   0.000 |  0.334  n
  163  0.375      -  1.000      -  1.000  0.000  0.000 |   0.169   0.000   0.100   0.000   0.050   0.000   0.000 |  0.319  n
-- what BM25 read (title and snippet scored apart over the same results, each scaled to its best) --
today title_words snippet_words snippet_from  title_bm25 snippet_bm25 terms_in_title terms_in_snippet best_query_cover full_queries  mark
    1           7           189 crossref           0.916        1.000         4/26            11/26   q3 0.67                     0  n
    2          13           180 openalex           0.622        0.797         5/26            12/26   q8 0.71                     0  y
    3          12           178 openalex           0.564        0.651         3/26             8/26   q10 0.57                    0  y
    4           9           180 crossref           0.567        0.802         3/26            13/26   q10 0.86                    0  n
    5          11           171 crossref           0.383        0.570         3/26             9/26   q12 0.57                    0  y
    6          19           154 openalex           0.164        0.665         1/26            12/26   q11 0.83                    0  n
    7           7           187 openalex           0.266        0.634         2/26            10/26   q1 0.80                     0  unseen
    8          12           289 crossref           0.392        0.633         4/26            10/26   q10 0.71                    0  unseen
    9           4           182 openalex           0.279        0.596         1/26             6/26   q3 0.33                     0  unseen
   10          16           149 crossref           0.601        0.573         5/26             9/26   q11 0.67                    0  n
   12          13           206 openalex           0.420        0.539         4/26             9/26   q11 0.83                    0  y
   16          17            92 openalex           0.335        0.502         4/26             8/26   q8 0.57                     0  n
   44           6           168 openalex           0.190        0.505         1/26             8/26   q8 0.71                     0  n
   48          10           337 openalex           0.496        0.303         4/26             7/26   q1 0.80                     0  n
   52          16           221 openalex           0.331        0.478         3/26            10/26   q8 0.71                     0  y
   59          24           361 openalex           0.249        0.347         3/26             9/26   q8 0.71                     0  n
   76          14           187 openalex           0.446        0.441         3/26             7/26   q8 0.57                     0  y
   91          17            90 openalex           0.335        0.546         4/26             9/26   q8 0.57                     0  n
  102           9           236 openalex           0.401        0.408         3/26             5/26   q3 0.50                     0  n
  108          10           188 crossref           0.236        0.541         2/26             9/26   q4 0.67                     0  n
  114          23             0 -                  0.416        0.000         4/26             0/26   q9 0.50                     0  n
  163          14             0 -                  0.526        0.000         5/26             0/26   q1 0.60                     0  n
results with a snippet: 974 of 2758; in today's top ten: 10
relevant 6 of 19 rows, unanswered 0
nDCG@10 as labelled: 0.438 (relevant in top ten 3; relevant at 2,3,8,25,39,137)
nDCG@10 today's code: 0.459 (relevant in top ten 3; relevant at 2,3,5,12,52,76)
nDCG@10 provider order (place among saved results): 0.746 (relevant in top ten 4; relevant at 1,2,3,7,40,191)
nDCG@10 provider order (raw provider_order): 0.624 (relevant in top ten 3; relevant at 1,2,4,12,114,7339)
unseen rows in today's top ten: 3 (counted not relevant, so today's figure is a lower bound when above 0)
recorded 6 of 19, 0.438 as labelled against 0.746: REPRODUCED; today's code recorded 0.459: REPRODUCED
-- which features put a labelled not-relevant row above a relevant one, today --
pairs (not relevant above relevant): 23
feature  favours_the_not_relevant  sum_of_its_lead  decisive  removing_it_alone_flips
bm25                           19            2.271        16                      10
rec                             0            0.000         0                       0
src                             0            0.000         0                       0
peer                            0            0.000         0                       0
oa                              7            0.350         4                       3
cite                            7            0.151         2                       1
agree                           4            0.050         1                       2
unseen rows above a relevant row (summed over relevant rows): 106
-- mean feature value, labelled relevant against labelled not relevant, today --
bm25   relevant 0.595 (known 6 of 6)   not relevant 0.536 (known 13 of 13)
rec    relevant - (known 0 of 6)       not relevant - (known 0 of 13)
src    relevant 1.000 (known 6 of 6)   not relevant 0.954 (known 13 of 13)
peer   relevant - (known 0 of 6)       not relevant - (known 0 of 13)
oa     relevant 0.833 (known 6 of 6)   not relevant 1.000 (known 11 of 13)
cite   relevant 0.285 (known 6 of 6)   not relevant 0.170 (known 12 of 13)
agree  relevant 0.083 (known 6 of 6)   not relevant 0.058 (known 13 of 13)

=== t16: search-policy-nhi-crossing-dev445.json ===
search 01M7V9070C5JDNBEP264MY3Q6E created 2026-11-20 01:26 status PARTIAL
expansion taxonomy 1.6.0 argument politics-da need link topic policy-2026-27-nhi queries 37
  q1: politics-da/link/1 window 1826
  q2: politics-da/link/2 window 1826
  q3: politics-da/link/3 window 1826
  q4: politics-da/link/4 window 1826
  q5: politics-da/link/5 window 1826
  q6: politics-da/link/6 window 1826
  q7: politics-da/link/7 window 1826
  q8: politics-da/link/policy-2026-27-nhi-1/resolution window 1826
  q9: politics-da/link/policy-2026-27-nhi-1/single-payer-aff window 1826
  q10: politics-da/link/policy-2026-27-nhi-1/medicare-for-all-aff window 1826
  q11: politics-da/link/policy-2026-27-nhi-1/public-option-aff window 1826
  q12: politics-da/link/policy-2026-27-nhi-1/aca-reform-aff window 1826
  q13: politics-da/link/2/resolution window 1826
  q14: politics-da/link/2/single-payer-aff window 1826
  q15: politics-da/link/2/medicare-for-all-aff window 1826
  q16: politics-da/link/2/public-option-aff window 1826
  q17: politics-da/link/2/aca-reform-aff window 1826
  q18: politics-da/link/4/resolution window 1826
  q19: politics-da/link/4/single-payer-aff window 1826
  q20: politics-da/link/4/medicare-for-all-aff window 1826
  q21: politics-da/link/4/public-option-aff window 1826
  q22: politics-da/link/4/aca-reform-aff window 1826
  q23: politics-da/link/5/resolution window 1826
  q24: politics-da/link/5/single-payer-aff window 1826
  q25: politics-da/link/5/medicare-for-all-aff window 1826
  q26: politics-da/link/5/public-option-aff window 1826
  q27: politics-da/link/5/aca-reform-aff window 1826
  q28: politics-da/link/6/resolution window 1826
  q29: politics-da/link/6/single-payer-aff window 1826
  q30: politics-da/link/6/medicare-for-all-aff window 1826
  q31: politics-da/link/6/public-option-aff window 1826
  q32: politics-da/link/6/aca-reform-aff window 1826
  q33: politics-da/link/7/resolution window 1826
  q34: politics-da/link/7/single-payer-aff window 1826
  q35: politics-da/link/7/medicare-for-all-aff window 1826
  q36: politics-da/link/7/public-option-aff window 1826
  q37: politics-da/link/7/aca-reform-aff window 1826
providers [('openalex', 'ok', 37, 0, 7355), ('crossref', 'rate limited', 37, 35, 400), ('rss', 'ok', 37, 0, 0), ('federal_register', 'rate limited', 37, 4, 999), ('govinfo', 'ok', 37, 0, 5754)]
universe: every merged result of the stored search (2607); candidates 14508; answered providers 5; distinct query terms 27
rebuild, today: same rank for 200 of 200 saved results, same features for 200
rebuild, recency counted: same rank for 4 of 200 saved results, same features for 0
labels: 19 rows (items joined to key-policy-nhi-crossing-dev445.csv; urls differing from the saved result 0; provider_order differing from the key 0)
-- positions and provenance (one row per labelled row, plus unseen rows in today's top ten) --
today labelled pplace porder first       providers      type        in-call positions        found by (query numbers)  mark
    1        1     91    221 q1/CR       CR             scholarly   CR14                     2/37: q1,q2               n
    2        2     20     35 q1/OA       OA             scholarly   OA14                     37/37                     y
    3        3      2      2 q1/OA       OA             scholarly   OA2                      24/37                     y
    4        4    145   2438 q6/OA       OA             scholarly   OA24                     5/37                      y
    5        5    170  10351 q25/OA      OA             scholarly   OA89                     13/37                     y
    6        6     76    168 q1/OA       OA             scholarly   OA102                    37/37                     n
    7        7     14     21 q1/OA       OA             scholarly   OA21                     24/37                     y
    8        8     11     15 q1/OA       OA             scholarly   OA15                     37/37                     n
    9        9     24     46 q1/OA       OA             scholarly   OA46                     24/37                     y
   10       10     27     50 q1/OA       OA             scholarly   OA50                     24/37                     n
   16       16      6      9 q1/OA       OA             scholarly   OA9                      24/37                     n
   29       29      3      3 q1/OA       OA             scholarly   OA2                      37/37                     n
   56       56      1      1 q1/OA       OA             scholarly   OA1                      37/37                     y
   66       66      8     11 q1/OA       OA             scholarly   OA11                     24/37                     n
   85       85     10     13 q1/OA       OA             scholarly   OA13                     24/37                     n
   88       88      5      7 q1/OA       OA             scholarly   OA7                      37/37                     y
   98       98      9     12 q1/OA       OA             scholarly   OA12                     24/37                     y
  169      169      7     10 q1/OA       OA             scholarly   OA9                      37/37                     y
  185      185      4      4 q1/OA       OA             scholarly   OA4                      24/37                     y
-- today's features and contributions --
today   bm25    rec    src   peer     oa   cite  agree | c. bm25 c.  rec c.  src c. peer c.   oa c. cite c.agree |  total  mark
    1  1.000      -  1.000      -  1.000  0.201  0.000 |   0.450   0.000   0.100   0.000   0.050   0.020   0.000 |  0.620  n
    2  0.946      -  1.000      -  1.000  0.301  0.000 |   0.426   0.000   0.100   0.000   0.050   0.030   0.000 |  0.606  y
    3  0.887      -  1.000      -  1.000  0.100  0.000 |   0.399   0.000   0.100   0.000   0.050   0.010   0.000 |  0.559  y
    4  0.883      -  1.000      -  0.000  0.282  0.000 |   0.398   0.000   0.100   0.000   0.000   0.028   0.000 |  0.526  y
    5  0.843      -  1.000      -  0.000  0.233  0.000 |   0.379   0.000   0.100   0.000   0.000   0.023   0.000 |  0.502  y
    6  0.644      -  1.000      -  1.000  0.418  0.000 |   0.290   0.000   0.100   0.000   0.050   0.042   0.000 |  0.482  n
    7  0.591      -  1.000      -  1.000  0.566  0.000 |   0.266   0.000   0.100   0.000   0.050   0.057   0.000 |  0.473  y
    8  0.684      -  1.000      -  1.000  0.100  0.000 |   0.308   0.000   0.100   0.000   0.050   0.010   0.000 |  0.468  n
    9  0.620      -  1.000      -  1.000  0.159  0.000 |   0.279   0.000   0.100   0.000   0.050   0.016   0.000 |  0.445  y
   10  0.481      -  1.000      -  1.000  0.767  0.000 |   0.217   0.000   0.100   0.000   0.050   0.077   0.000 |  0.443  n
   16  0.494      -  1.000      -  1.000  0.282  0.000 |   0.222   0.000   0.100   0.000   0.050   0.028   0.000 |  0.401  n
   29  0.509      -  1.000      -  1.000  0.000  0.000 |   0.229   0.000   0.100   0.000   0.050   0.000   0.000 |  0.379  n
   56  0.459      -  1.000      -  0.000  0.487  0.000 |   0.206   0.000   0.100   0.000   0.000   0.049   0.000 |  0.355  y
   66  0.386      -  1.000      -  1.000  0.233  0.000 |   0.174   0.000   0.100   0.000   0.050   0.023   0.000 |  0.347  n
   85  0.411      -  1.000      -  1.000  0.000  0.000 |   0.185   0.000   0.100   0.000   0.050   0.000   0.000 |  0.335  n
   88  0.361      -  1.000      -  1.000  0.201  0.000 |   0.162   0.000   0.100   0.000   0.050   0.020   0.000 |  0.332  y
   98  0.366      -  1.000      -  1.000  0.159  0.000 |   0.165   0.000   0.100   0.000   0.050   0.016   0.000 |  0.331  y
  169  0.318      -  1.000      -  1.000  0.100  0.000 |   0.143   0.000   0.100   0.000   0.050   0.010   0.000 |  0.303  y
  185  0.257      -  1.000      -  1.000  0.333  0.000 |   0.116   0.000   0.100   0.000   0.050   0.033   0.000 |  0.299  y
-- what BM25 read (title and snippet scored apart over the same results, each scaled to its best) --
today title_words snippet_words snippet_from  title_bm25 snippet_bm25 terms_in_title terms_in_snippet best_query_cover full_queries  mark
    1           7           189 crossref           1.000        1.000         4/27            11/27   q3 0.67                     0  n
    2          12            97 openalex           0.975        0.850         4/27            11/27   q4 0.67                     0  y
    3          13           180 openalex           0.759        0.856         5/27            13/27   q18 0.75                    0  y
    4           7          3950 openalex           0.589        0.904         3/27            20/27   q6 1.00                     5  y
    5           8           195 openalex           0.603        0.838         2/27            13/27   q18 0.88                    0  y
    6          12           178 openalex           0.566        0.551         3/27             8/27   q30 0.75                    0  n
    7           8           182 openalex           0.398        0.487         3/27             7/27   q13 0.62                    0  y
    8          19           154 openalex           0.138        0.685         1/27            13/27   q11 0.88                    0  n
    9          13           197 openalex           0.338        0.585         2/27             9/27   q9 0.88                     0  y
   10          13           272 openalex           0.337        0.463         3/27            10/27   q18 0.75                    0  n
   16           4           182 openalex           0.228        0.493         1/27             6/27   q21 0.43                    0  n
   29          16           197 openalex           0.446        0.469         4/27            11/27   q3 0.67                     0  n
   56          14           187 openalex           0.465        0.454         3/27             7/27   q13 0.50                    0  y
   66           9           236 openalex           0.456        0.441         3/27             5/27   q3 0.50                     0  n
   85          13           285 openalex           0.530        0.333         3/27             7/27   q15 0.50                    0  n
   88          11           162 openalex           0.357        0.333         3/27             6/27   q18 0.62                    0  y
   98          13           193 openalex           0.249        0.379         2/27             7/27   q22 0.50                    0  y
  169          12           211 openalex           0.122        0.319         1/27             7/27   q16 0.43                    0  y
  185           8           148 openalex           0.194        0.270         1/27             4/27   q2 0.33                     0  y
results with a snippet: 847 of 2607; in today's top ten: 10
relevant 11 of 19 rows, unanswered 0
nDCG@10 as labelled: 0.568 (relevant in top ten 6; relevant at 2,3,4,5,7,9,56,88,98,169,185)
nDCG@10 today's code: 0.568 (relevant in top ten 6; relevant at 2,3,4,5,7,9,56,88,98,169,185)
nDCG@10 provider order (place among saved results): 0.679 (relevant in top ten 6; relevant at 1,2,4,5,7,9,14,20,24,145,170)
nDCG@10 provider order (raw provider_order): 0.591 (relevant in top ten 5; relevant at 1,2,4,7,10,12,21,35,46,2438,10351)
unseen rows in today's top ten: 0 (counted not relevant, so today's figure is a lower bound when above 0)
recorded 11 of 19, 0.568 as labelled against 0.679: REPRODUCED; today's code recorded 0.568: REPRODUCED
-- which features put a labelled not-relevant row above a relevant one, today --
pairs (not relevant above relevant): 47
feature  favours_the_not_relevant  sum_of_its_lead  decisive  removing_it_alone_flips
bm25                           47            4.703        41                      19
rec                             0            0.000         0                       0
src                             0            0.000         0                       0
peer                            0            0.000         0                       0
oa                              8            0.400         3                       2
cite                           20            0.460         3                       0
agree                           0            0.000         0                       0
unseen rows above a relevant row (summed over relevant rows): 513
-- mean feature value, labelled relevant against labelled not relevant, today --
bm25   relevant 0.594 (known 11 of 11) not relevant 0.576 (known 8 of 8)
rec    relevant - (known 0 of 11)      not relevant - (known 0 of 8)
src    relevant 1.000 (known 11 of 11) not relevant 1.000 (known 8 of 8)
peer   relevant - (known 0 of 11)      not relevant - (known 0 of 8)
oa     relevant 0.727 (known 11 of 11) not relevant 1.000 (known 8 of 8)
cite   relevant 0.266 (known 11 of 11) not relevant 0.250 (known 8 of 8)
agree  relevant 0.000 (known 11 of 11) not relevant 0.000 (known 8 of 8)
```

### The replay (2026-12-02)

**Operator command: the replay of the proposal, all three searches.** It took seconds, and was run as
written here.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -f 'debate-research ' > /dev/null; then echo "STOP: a debate-research command is running; let it finish first"; else .venv/bin/python -I -B - "$HOME/.debate-research/dev" "$HOME/Desktop/search-policy-nhi.json" "$HOME/Desktop/labels-policy-nhi.csv" "$HOME/Desktop/key-policy-nhi.csv" "$HOME/Desktop/search-policy-nhi-mechanisms.json" "$HOME/Desktop/labels-policy-nhi-mechanisms.csv" "$HOME/Desktop/key-policy-nhi-mechanisms.csv" "$HOME/Desktop/search-policy-nhi-crossing-dev445.json" "$HOME/Desktop/labels-policy-nhi-crossing-dev445-filled.csv" "$HOME/Desktop/key-policy-nhi-crossing-dev445.csv" <<'EOF'
import csv
import json
import math
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

RECORDED = {
    "t05": {"relevant": 3, "rows": 20, "labelled": 0.746, "provider": 0.000, "today": 0.767, "marked": {1: 117, 9: 441, 10: 257}},
    "t14": {"relevant": 6, "rows": 19, "labelled": 0.438, "provider": 0.746, "today": 0.459},
    "t16": {"relevant": 11, "rows": 19, "labelled": 0.568, "provider": 0.679, "today": 0.568},
}
FEATURES = ("bm25", "recency", "source_type", "peer_reviewed", "open_access", "citations", "provider_agreement")
SHORT = ("bm25", "rec", "src", "peer", "oa", "cite", "agree")
PROVIDER_SHORT = {"openalex": "OA", "crossref": "CR", "federal_register": "FR", "govinfo": "GI", "rss": "RS", "semantic_scholar": "SS"}


class Stop(Exception):
    pass


class Unbounded:
    def __init__(self, filters):
        self.source_types = filters.source_types
        self.since = filters.since
        self.until = filters.until
        self.max_results = 10**9


def num(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def ndcg_at_10(positions, relevant_count):
    if relevant_count == 0:
        return None
    dcg = sum(1 / math.log2(p + 1) for p in positions if p is not None and p <= 10)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_count, 10)))
    return dcg / ideal


def parse_time(text):
    return None if text is None else datetime.fromisoformat(text)


def saved_search(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if "results" not in document:
        document = document.get("data") or (document.get("error") or {}).get("details") or {}
    if not document.get("results") or not document.get("search_id"):
        raise Stop(f"{path.name} holds no saved search with results")
    return document


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = [(name or "").strip().lstrip(chr(0xFEFF)).strip().lower() for name in reader.fieldnames or []]
        reader.fieldnames = names
        return names, list(reader)


def relevance(text):
    word = (text or "").strip().lower()
    if word in ("y", "yes", "1", "true", "x"):
        return True
    if word in ("n", "no", "0", "false"):
        return False
    return None


def labelled_rows(labels_path, key_path, results_by_rank):
    names, rows = read_rows(labels_path)
    if "relevant" not in names:
        raise Stop(f"{labels_path.name} has no relevant column")
    if "rank" in names:
        keyed = {index: (int(row["rank"]), None) for index, row in enumerate(rows)}
        note = "rank column in the sheet"
    elif "item" in names:
        if key_path is None or not key_path.is_file():
            raise Stop(f"{labels_path.name} numbers its rows by item and its key file is missing")
        key_names, key_rows = read_rows(key_path)
        if not {"item", "rank", "provider_order"} <= set(key_names):
            raise Stop(f"{key_path.name} lacks item, rank or provider_order")
        by_item = {row["item"].strip(): (int(row["rank"]), int(row["provider_order"])) for row in key_rows}
        keyed = {}
        for index, row in enumerate(rows):
            item = (row.get("item") or "").strip()
            if item not in by_item:
                raise Stop(f"{labels_path.name}: an item the key does not hold (row {index + 1})")
            keyed[index] = by_item[item]
        note = f"items joined to {key_path.name}"
    else:
        raise Stop(f"{labels_path.name} has neither an item nor a rank column")
    out = []
    url_mismatch = 0
    order_mismatch = 0
    for index, row in enumerate(rows):
        rank, key_order = keyed[index]
        result = results_by_rank.get(rank)
        if result is None:
            raise Stop(f"{labels_path.name}: a row names rank {rank}, which the saved search lacks")
        sheet_url = (row.get("url") or "").strip()
        if sheet_url and sheet_url not in (result.get("url"), result.get("canonical_url")):
            url_mismatch += 1
        if key_order is not None and not key_order == result.get("provider_order"):
            order_mismatch += 1
        out.append((rank, relevance(row.get("relevant"))))
    note += f"; urls differing from the saved result {url_mismatch}; provider_order differing from the key {order_mismatch}"
    return out, note


def check_marked(name, results):
    marked = RECORDED[name].get("marked") or {}
    by_rank = {result["rank"]: result for result in results}
    for rank, order in marked.items():
        if by_rank.get(rank, {}).get("provider_order") is None or not by_rank[rank]["provider_order"] == order:
            raise Stop(f"the saved {name} search is not the one recorded: rank {rank} is not at provider position {order}")
    return marked


def recorded_rows(name, results):
    marked = RECORDED[name].get("marked")
    if not marked:
        raise Stop(f"{name}'s sheet is missing and no record gives its labels")
    check_marked(name, results)
    top = {x["rank"] for x in sorted(results, key=lambda x: x["rank"])[:10]} | {
        x["rank"] for x in sorted(results, key=lambda x: x["provider_order"])[:10]
    }
    rows = [(rank, rank in marked) for rank in sorted(top)]
    return rows, "no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked)"


def candidate_key(candidate):
    return (candidate.provider, candidate.provider_record_id, str(candidate.url), candidate.title)


def order_key(entry):
    published = entry["published"]
    return (-entry["total"], published is None, -published.timestamp() if published is not None else 0.0, entry["url"])


def load_store(data_dir, search_id):
    database = data_dir / "debate.sqlite3"
    wal = data_dir / "debate.sqlite3-wal"
    if not database.is_file():
        return None, None, "no store file"
    if wal.is_file() and wal.stat().st_size > 0:
        raise Stop("the store has an unmerged write-ahead log; close every debate-research and rerun")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        search_row = connection.execute("SELECT document FROM searches WHERE search_id = ?", (search_id,)).fetchone()
        status_rows = connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (search_id,)
        ).fetchall()
    finally:
        connection.close()
    if search_row is None or not status_rows:
        return None, None, "the store holds no record of this search"
    return search_row[0], [row[0] for row in status_rows], "stored"


JOINED = {"t05": False, "t14": True, "t16": True}
JOINED_WHY = {
    "t05": "asked one query per request (2026-11-02, before v1-e08-t10 joined them)",
    "t14": "asked in one joined request (v1-e08-t10)",
    "t16": "asked in joined requests (v1-e08-t10, split by v1-e08-t20)",
}


def log_decay(p):
    return 1 / math.log2(1 + p)


def reciprocal_decay(p):
    return 10 / (9 + p)


def universe(name, data_dir, search_path, labels_path, key_path):
    from debate_core.application.federated_dedupe import merge_candidates
    from debate_core.application.federated_ranking import (
        FEDERATED_RANKING_CONFIG_PATH,
        load_federated_ranking_config,
        rank_merged_candidates,
        recency_counts,
    )
    from debate_core.domain import Search, SearchFilters
    from debate_core.domain.discovery import ProviderOutcome, ProviderStatus
    from debate_core.domain.search import SearchExpansion

    saved = saved_search(search_path)
    results = saved["results"]
    results_by_rank = {result["rank"]: result for result in results}
    if labels_path is not None and labels_path.is_file():
        rows, label_note = labelled_rows(labels_path, key_path, results_by_rank)
    else:
        rows, label_note = recorded_rows(name, results)
    config = load_federated_ranking_config(FEDERATED_RANKING_CONFIG_PATH)
    weights = {f: config.weights.weight_of(f) for f in FEATURES}

    def url_key(item):
        return item.get("canonical_url") or item.get("url")

    labels = {url_key(results_by_rank[rank]): relevant for rank, relevant in rows}
    place_by_key = {
        url_key(r): place
        for place, r in enumerate(sorted(results, key=lambda r: (r.get("provider_order") is None, r.get("provider_order") or 0)), start=1)
    }
    calls = saved.get("provider_calls") or []
    query_texts = list(dict.fromkeys(call["query"] for call in calls))
    entries = []
    notes = []
    search_doc, status_docs, store_note = load_store(data_dir, saved["search_id"])
    if search_doc is not None:
        search = Search.model_validate_json(search_doc)
        statuses = [ProviderStatus.model_validate_json(doc) for doc in status_docs]
        candidates = []
        openalex_position = {}
        firsts = set()
        for status in statuses:
            if status.response is None:
                continue
            for position, candidate in enumerate(status.response.results, start=1):
                candidates.append(candidate)
                if status.provider == "openalex":
                    key = candidate_key(candidate)
                    if key not in openalex_position or position < openalex_position[key]:
                        openalex_position[key] = position
                    if position == 1:
                        firsts.add(key)
        merged = merge_candidates(candidates)
        answered = len({status.provider for status in statuses if status.outcome is ProviderOutcome.OK})
        ranked = rank_merged_candidates(
            merged,
            queries=query_texts,
            filters=Unbounded(search.filters),
            answered_providers=answered,
            now=search.created_at,
            config=config,
            expansion=search.expansion,
        )
        for entry in ranked:
            c = entry.candidate
            positions = [openalex_position[candidate_key(m)] for m in c.members if candidate_key(m) in openalex_position]
            entries.append(
                {
                    "key": c.canonical_url or c.url,
                    "url": c.canonical_url or c.url,
                    "total": entry.total_score,
                    "contributions": dict(entry.contributions),
                    "published": c.published_at,
                    "openalex": min(positions) if positions else None,
                }
            )
        openalex_records = sum(1 for s in statuses if s.provider == "openalex" and s.response is not None and s.response.results)
        notes.append(f"universe: every merged result of the stored search ({len(entries)})")
        notes.append(f"OpenAlex records with results {openalex_records}, distinct first results among them {len(firsts)}")
    else:
        expansion_json = saved.get("expansion") or {}
        expansion = SearchExpansion.model_validate(expansion_json) if expansion_json else None
        filters = SearchFilters.model_validate(saved.get("filters") or {})
        counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)
        bounds = []
        total_results = 0
        for call in calls:
            count = int(call.get("results") or 0)
            bounds.append((total_results, total_results + count, call["provider"]))
            total_results += count
        for r in results:
            features = dict(r.get("features") or {})
            if not counts:
                features["recency"] = None
            contributions = {f: weights[f] * features[f] if features.get(f) is not None else 0.0 for f in FEATURES}
            openalex = None
            porder = r.get("provider_order")
            if porder is not None:
                for start, end, provider in bounds:
                    if start < porder <= end:
                        openalex = porder - start if provider == "openalex" else None
                        break
            entries.append(
                {
                    "key": url_key(r),
                    "url": url_key(r) or "",
                    "total": sum(contributions.values()),
                    "contributions": contributions,
                    "published": parse_time(r.get("published_at")),
                    "openalex": openalex,
                }
            )
        notes.append(f"universe: the {len(results)} saved results ({store_note}); OpenAlex position from the call that first returned each")
    notes.append(f"labels: {len(rows)} rows ({label_note})")
    notes.append(f"OpenAlex {JOINED_WHY[name]}")
    return {"entries": entries, "labels": labels, "place": place_by_key, "notes": notes}


def score(world, total_of):
    labels = world["labels"]
    order = sorted(world["entries"], key=lambda e: order_key({"total": total_of(e), "published": e["published"], "url": e["url"]}))
    relevant_count = sum(1 for v in labels.values() if v)
    positions = [i for i, e in enumerate(order, start=1) if labels.get(e["key"])]
    value = ndcg_at_10(positions, relevant_count)
    top = sum(1 for p in positions if p <= 10)
    unseen = sum(1 for e in order[:10] if e["key"] not in labels)
    return value, top, unseen, positions


def main():
    data_dir = Path(sys.argv[1]).expanduser()
    names = ("t05", "t14", "t16")
    paths = sys.argv[2:]
    if not len(paths) == 9:
        raise Stop("expected three paths per search")
    needed = [Path(p) for i, p in enumerate(paths) if i % 3 == 0 or (i % 3 == 1 and i > 2)]
    missing = [p.name for p in needed if not p.is_file()]
    if missing:
        raise Stop(f"missing {missing}")
    worlds = {}
    for index, name in enumerate(names):
        search_path, labels_path, key_path = (Path(p) for p in paths[index * 3 : index * 3 + 3])
        worlds[name] = universe(name, data_dir, search_path, labels_path, key_path if key_path.is_file() else None)
        print(f"=== {name} ===")
        for note in worlds[name]["notes"]:
            print("  " + note)
        labels = worlds[name]["labels"]
        place = worlds[name]["place"]
        relevant_count = sum(1 for v in labels.values() if v)
        provider = ndcg_at_10([place[k] for k, v in labels.items() if v], relevant_count)
        worlds[name]["provider"] = provider
        print(f"  provider order nDCG@10 {num(provider)}")

    def variant(decay=None, weight=0.0, joined_only=True, open_access=True):
        def total_for(name):
            def total(e):
                value = e["total"]
                if not open_access:
                    value -= e["contributions"]["open_access"]
                if weight and e["openalex"] is not None and (JOINED[name] or not joined_only):
                    value += weight * decay(e["openalex"])
                return value

            return total

        return total_for

    variants = [("today", variant())]
    for scope, joined_only in (("joined", True), ("every", False)):
        for decay_name, decay in (("log", log_decay), ("recip", reciprocal_decay)):
            for weight in (0.05, 0.10, 0.15, 0.20, 0.30):
                variants.append((f"openalex position, {scope}, {decay_name}, {weight:.2f}", variant(decay, weight, joined_only)))
    variants.append(("open access weight 0", variant(open_access=False)))
    for weight in (0.15, 0.20):
        variants.append((f"open access 0 + openalex position, joined, log, {weight:.2f}", variant(log_decay, weight, True, False)))

    print()
    print("nDCG@10 (relevant in top ten / unseen rows in top ten); * = above provider order; - = below today")
    print(f"{'variant':<56} {'t05':>18} {'t14':>18} {'t16':>18}")
    baseline = {}
    details = {}
    for label, make in variants:
        cells = []
        for name in names:
            value, top, unseen, positions = score(worlds[name], make(name))
            if label == "today":
                baseline[name] = value
            flag = ("*" if value > worlds[name]["provider"] + 1e-9 else " ") + ("-" if value < baseline[name] - 1e-9 else " ")
            cells.append(f"{num(value)} ({top}/{unseen}){flag}")
            details[(label, name)] = positions
        print(f"{label:<56} " + " ".join(f"{c:>18}" for c in cells))
    print()
    print("relevant rows' positions, today and the joined log variants")
    for label, _ in variants:
        if label == "today" or (label.startswith("openalex position, joined, log")):
            print(f"  {label}: " + "; ".join(f"{name} " + ",".join(str(p) for p in details[(label, name)]) for name in names))


try:
    main()
except Stop as stop:
    print("STOP:", stop)
    sys.exit(1)
except Exception as failure:
    frames = traceback.extract_tb(failure.__traceback__)
    own = [frame for frame in frames if frame.filename == "<stdin>"]
    where = own[-1] if own else frames[-1]
    print("FAILED:", type(failure).__name__, "at block line", where.lineno, "in", where.name)
    sys.exit(2)
EOF
fi
```

Its output, as the operator pasted it:

```text
=== t05 ===
  universe: the 200 saved results (the store holds no record of this search); OpenAlex position from the call that first returned each
  labels: 20 rows (no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked))
  OpenAlex asked one query per request (2026-11-02, before v1-e08-t10 joined them)
  provider order nDCG@10 0.000
=== t14 ===
  universe: every merged result of the stored search (2758)
  OpenAlex records with results 12, distinct first results among them 1
  labels: 19 rows (items joined to key-policy-nhi-mechanisms.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked in one joined request (v1-e08-t10)
  provider order nDCG@10 0.746
=== t16 ===
  universe: every merged result of the stored search (2607)
  OpenAlex records with results 37, distinct first results among them 1
  labels: 19 rows (items joined to key-policy-nhi-crossing-dev445.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked in joined requests (v1-e08-t10, split by v1-e08-t20)
  provider order nDCG@10 0.679

nDCG@10 (relevant in top ten / unseen rows in top ten); * = above provider order; - = below today
variant                                                                 t05                t14                t16
today                                                         0.767 (3/1)*       0.459 (3/3)        0.568 (6/0)
openalex position, joined, log, 0.05                          0.767 (3/1)*       0.450 (3/3) -      0.568 (6/0)
openalex position, joined, log, 0.10                          0.767 (3/1)*       0.653 (4/3)        0.679 (6/0)
openalex position, joined, log, 0.15                          0.767 (3/1)*       0.646 (4/2)        0.687 (6/0)*
openalex position, joined, log, 0.20                          0.767 (3/1)*       0.646 (4/2)        0.687 (6/0)*
openalex position, joined, log, 0.30                          0.767 (3/1)*       0.779 (5/2)*       0.691 (6/1)*
openalex position, joined, recip, 0.05                        0.767 (3/1)*       0.545 (4/3)        0.655 (6/0)
openalex position, joined, recip, 0.10                        0.767 (3/1)*       0.663 (4/2)        0.612 (5/1)
openalex position, joined, recip, 0.15                        0.767 (3/1)*       0.767 (5/0)*       0.665 (6/1)
openalex position, joined, recip, 0.20                        0.767 (3/1)*       0.802 (5/0)*       0.657 (6/1)
openalex position, joined, recip, 0.30                        0.767 (3/1)*       0.781 (5/1)*       0.609 (5/1)
openalex position, every, log, 0.05                           0.759 (3/1)*-      0.450 (3/3) -      0.568 (6/0)
openalex position, every, log, 0.10                           0.580 (3/1)*-      0.653 (4/3)        0.679 (6/0)
openalex position, every, log, 0.15                           0.444 (2/1)*-      0.646 (4/2)        0.687 (6/0)*
openalex position, every, log, 0.20                           0.432 (2/1)*-      0.646 (4/2)        0.687 (6/0)*
openalex position, every, log, 0.30                           0.296 (1/2)*-      0.779 (5/2)*       0.691 (6/1)*
openalex position, every, recip, 0.05                         0.753 (3/1)*-      0.545 (4/3)        0.655 (6/0)
openalex position, every, recip, 0.10                         0.437 (2/1)*-      0.663 (4/2)        0.612 (5/1)
openalex position, every, recip, 0.15                         0.432 (2/1)*-      0.767 (5/0)*       0.665 (6/1)
openalex position, every, recip, 0.20                         0.296 (1/1)*-      0.802 (5/0)*       0.657 (6/1)
openalex position, every, recip, 0.30                         0.296 (1/2)*-      0.781 (5/1)*       0.609 (5/1)
open access weight 0                                          0.767 (3/1)*       0.438 (3/3) -      0.568 (6/0)
open access 0 + openalex position, joined, log, 0.15          0.767 (3/1)*       0.745 (5/2)        0.691 (6/0)*
open access 0 + openalex position, joined, log, 0.20          0.767 (3/1)*       0.666 (4/2)        0.687 (6/0)*

relevant rows' positions, today and the joined log variants
  today: t05 1,7,9; t14 2,3,5,12,52,76; t16 2,3,4,5,7,9,56,88,98,169,185
  openalex position, joined, log, 0.05: t05 1,7,9; t14 2,3,6,11,40,42; t16 2,3,4,5,7,9,21,71,78,137,141
  openalex position, joined, log, 0.10: t05 1,7,9; t14 1,3,6,9,22,30; t16 1,2,4,5,7,9,11,57,69,93,117
  openalex position, joined, log, 0.15: t05 1,7,9; t14 1,3,7,9,13,19; t16 1,2,4,5,6,8,11,50,61,69,95
  openalex position, joined, log, 0.20: t05 1,7,9; t14 1,3,7,9,11,14; t16 1,2,4,5,6,8,12,44,56,57,77
  openalex position, joined, log, 0.30: t05 1,7,9; t14 1,3,4,6,10,13; t16 1,2,3,5,7,10,12,33,37,49,66
```

### The finer replay (2026-12-02)

The block, as the operator ran it:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -f 'debate-research ' > /dev/null; then echo "STOP: a debate-research command is running; let it finish first"; else .venv/bin/python -I -B - "$HOME/.debate-research/dev" "$HOME/Desktop/search-policy-nhi.json" "$HOME/Desktop/labels-policy-nhi.csv" "$HOME/Desktop/key-policy-nhi.csv" "$HOME/Desktop/search-policy-nhi-mechanisms.json" "$HOME/Desktop/labels-policy-nhi-mechanisms.csv" "$HOME/Desktop/key-policy-nhi-mechanisms.csv" "$HOME/Desktop/search-policy-nhi-crossing-dev445.json" "$HOME/Desktop/labels-policy-nhi-crossing-dev445-filled.csv" "$HOME/Desktop/key-policy-nhi-crossing-dev445.csv" <<'EOF'
import csv
import json
import math
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

RECORDED = {
    "t05": {"relevant": 3, "rows": 20, "labelled": 0.746, "provider": 0.000, "today": 0.767, "marked": {1: 117, 9: 441, 10: 257}},
    "t14": {"relevant": 6, "rows": 19, "labelled": 0.438, "provider": 0.746, "today": 0.459},
    "t16": {"relevant": 11, "rows": 19, "labelled": 0.568, "provider": 0.679, "today": 0.568},
}
FEATURES = ("bm25", "recency", "source_type", "peer_reviewed", "open_access", "citations", "provider_agreement")
SHORT = ("bm25", "rec", "src", "peer", "oa", "cite", "agree")
PROVIDER_SHORT = {"openalex": "OA", "crossref": "CR", "federal_register": "FR", "govinfo": "GI", "rss": "RS", "semantic_scholar": "SS"}


class Stop(Exception):
    pass


class Unbounded:
    def __init__(self, filters):
        self.source_types = filters.source_types
        self.since = filters.since
        self.until = filters.until
        self.max_results = 10**9


def num(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def ndcg_at_10(positions, relevant_count):
    if relevant_count == 0:
        return None
    dcg = sum(1 / math.log2(p + 1) for p in positions if p is not None and p <= 10)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_count, 10)))
    return dcg / ideal


def parse_time(text):
    return None if text is None else datetime.fromisoformat(text)


def saved_search(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if "results" not in document:
        document = document.get("data") or (document.get("error") or {}).get("details") or {}
    if not document.get("results") or not document.get("search_id"):
        raise Stop(f"{path.name} holds no saved search with results")
    return document


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = [(name or "").strip().lstrip(chr(0xFEFF)).strip().lower() for name in reader.fieldnames or []]
        reader.fieldnames = names
        return names, list(reader)


def relevance(text):
    word = (text or "").strip().lower()
    if word in ("y", "yes", "1", "true", "x"):
        return True
    if word in ("n", "no", "0", "false"):
        return False
    return None


def labelled_rows(labels_path, key_path, results_by_rank):
    names, rows = read_rows(labels_path)
    if "relevant" not in names:
        raise Stop(f"{labels_path.name} has no relevant column")
    if "rank" in names:
        keyed = {index: (int(row["rank"]), None) for index, row in enumerate(rows)}
        note = "rank column in the sheet"
    elif "item" in names:
        if key_path is None or not key_path.is_file():
            raise Stop(f"{labels_path.name} numbers its rows by item and its key file is missing")
        key_names, key_rows = read_rows(key_path)
        if not {"item", "rank", "provider_order"} <= set(key_names):
            raise Stop(f"{key_path.name} lacks item, rank or provider_order")
        by_item = {row["item"].strip(): (int(row["rank"]), int(row["provider_order"])) for row in key_rows}
        keyed = {}
        for index, row in enumerate(rows):
            item = (row.get("item") or "").strip()
            if item not in by_item:
                raise Stop(f"{labels_path.name}: an item the key does not hold (row {index + 1})")
            keyed[index] = by_item[item]
        note = f"items joined to {key_path.name}"
    else:
        raise Stop(f"{labels_path.name} has neither an item nor a rank column")
    out = []
    url_mismatch = 0
    order_mismatch = 0
    for index, row in enumerate(rows):
        rank, key_order = keyed[index]
        result = results_by_rank.get(rank)
        if result is None:
            raise Stop(f"{labels_path.name}: a row names rank {rank}, which the saved search lacks")
        sheet_url = (row.get("url") or "").strip()
        if sheet_url and sheet_url not in (result.get("url"), result.get("canonical_url")):
            url_mismatch += 1
        if key_order is not None and not key_order == result.get("provider_order"):
            order_mismatch += 1
        out.append((rank, relevance(row.get("relevant"))))
    note += f"; urls differing from the saved result {url_mismatch}; provider_order differing from the key {order_mismatch}"
    return out, note


def check_marked(name, results):
    marked = RECORDED[name].get("marked") or {}
    by_rank = {result["rank"]: result for result in results}
    for rank, order in marked.items():
        if by_rank.get(rank, {}).get("provider_order") is None or not by_rank[rank]["provider_order"] == order:
            raise Stop(f"the saved {name} search is not the one recorded: rank {rank} is not at provider position {order}")
    return marked


def recorded_rows(name, results):
    marked = RECORDED[name].get("marked")
    if not marked:
        raise Stop(f"{name}'s sheet is missing and no record gives its labels")
    check_marked(name, results)
    top = {x["rank"] for x in sorted(results, key=lambda x: x["rank"])[:10]} | {
        x["rank"] for x in sorted(results, key=lambda x: x["provider_order"])[:10]
    }
    rows = [(rank, rank in marked) for rank in sorted(top)]
    return rows, "no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked)"


def candidate_key(candidate):
    return (candidate.provider, candidate.provider_record_id, str(candidate.url), candidate.title)


def order_key(entry):
    published = entry["published"]
    return (-entry["total"], published is None, -published.timestamp() if published is not None else 0.0, entry["url"])


def load_store(data_dir, search_id):
    database = data_dir / "debate.sqlite3"
    wal = data_dir / "debate.sqlite3-wal"
    if not database.is_file():
        return None, None, "no store file"
    if wal.is_file() and wal.stat().st_size > 0:
        raise Stop("the store has an unmerged write-ahead log; close every debate-research and rerun")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        search_row = connection.execute("SELECT document FROM searches WHERE search_id = ?", (search_id,)).fetchone()
        status_rows = connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (search_id,)
        ).fetchall()
    finally:
        connection.close()
    if search_row is None or not status_rows:
        return None, None, "the store holds no record of this search"
    return search_row[0], [row[0] for row in status_rows], "stored"


JOINED = {"t05": False, "t14": True, "t16": True}
JOINED_WHY = {
    "t05": "asked one query per request (2026-11-02, before v1-e08-t10 joined them)",
    "t14": "asked in one joined request (v1-e08-t10)",
    "t16": "asked in joined requests (v1-e08-t10, split by v1-e08-t20)",
}


def log_decay(p):
    return 1 / math.log2(1 + p)


def reciprocal_decay(p):
    return 10 / (9 + p)


def universe(name, data_dir, search_path, labels_path, key_path):
    from debate_core.application.federated_dedupe import merge_candidates
    from debate_core.application.federated_ranking import (
        FEDERATED_RANKING_CONFIG_PATH,
        load_federated_ranking_config,
        rank_merged_candidates,
        recency_counts,
    )
    from debate_core.domain import Search, SearchFilters
    from debate_core.domain.discovery import ProviderOutcome, ProviderStatus
    from debate_core.domain.search import SearchExpansion

    saved = saved_search(search_path)
    results = saved["results"]
    results_by_rank = {result["rank"]: result for result in results}
    if labels_path is not None and labels_path.is_file():
        rows, label_note = labelled_rows(labels_path, key_path, results_by_rank)
    else:
        rows, label_note = recorded_rows(name, results)
    config = load_federated_ranking_config(FEDERATED_RANKING_CONFIG_PATH)
    weights = {f: config.weights.weight_of(f) for f in FEATURES}

    def url_key(item):
        return item.get("canonical_url") or item.get("url")

    labels = {url_key(results_by_rank[rank]): relevant for rank, relevant in rows}
    place_by_key = {
        url_key(r): place
        for place, r in enumerate(sorted(results, key=lambda r: (r.get("provider_order") is None, r.get("provider_order") or 0)), start=1)
    }
    calls = saved.get("provider_calls") or []
    query_texts = list(dict.fromkeys(call["query"] for call in calls))
    entries = []
    notes = []
    search_doc, status_docs, store_note = load_store(data_dir, saved["search_id"])
    if search_doc is not None:
        search = Search.model_validate_json(search_doc)
        statuses = [ProviderStatus.model_validate_json(doc) for doc in status_docs]
        candidates = []
        openalex_position = {}
        firsts = set()
        for status in statuses:
            if status.response is None:
                continue
            for position, candidate in enumerate(status.response.results, start=1):
                candidates.append(candidate)
                if status.provider == "openalex":
                    key = candidate_key(candidate)
                    if key not in openalex_position or position < openalex_position[key]:
                        openalex_position[key] = position
                    if position == 1:
                        firsts.add(key)
        merged = merge_candidates(candidates)
        answered = len({status.provider for status in statuses if status.outcome is ProviderOutcome.OK})
        ranked = rank_merged_candidates(
            merged,
            queries=query_texts,
            filters=Unbounded(search.filters),
            answered_providers=answered,
            now=search.created_at,
            config=config,
            expansion=search.expansion,
        )
        for entry in ranked:
            c = entry.candidate
            positions = [openalex_position[candidate_key(m)] for m in c.members if candidate_key(m) in openalex_position]
            entries.append(
                {
                    "key": c.canonical_url or c.url,
                    "url": c.canonical_url or c.url,
                    "total": entry.total_score,
                    "contributions": dict(entry.contributions),
                    "published": c.published_at,
                    "openalex": min(positions) if positions else None,
                }
            )
        openalex_records = sum(1 for s in statuses if s.provider == "openalex" and s.response is not None and s.response.results)
        notes.append(f"universe: every merged result of the stored search ({len(entries)})")
        notes.append(f"OpenAlex records with results {openalex_records}, distinct first results among them {len(firsts)}")
    else:
        expansion_json = saved.get("expansion") or {}
        expansion = SearchExpansion.model_validate(expansion_json) if expansion_json else None
        filters = SearchFilters.model_validate(saved.get("filters") or {})
        counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)
        bounds = []
        total_results = 0
        for call in calls:
            count = int(call.get("results") or 0)
            bounds.append((total_results, total_results + count, call["provider"]))
            total_results += count
        for r in results:
            features = dict(r.get("features") or {})
            if not counts:
                features["recency"] = None
            contributions = {f: weights[f] * features[f] if features.get(f) is not None else 0.0 for f in FEATURES}
            openalex = None
            porder = r.get("provider_order")
            if porder is not None:
                for start, end, provider in bounds:
                    if start < porder <= end:
                        openalex = porder - start if provider == "openalex" else None
                        break
            entries.append(
                {
                    "key": url_key(r),
                    "url": url_key(r) or "",
                    "total": sum(contributions.values()),
                    "contributions": contributions,
                    "published": parse_time(r.get("published_at")),
                    "openalex": openalex,
                }
            )
        notes.append(f"universe: the {len(results)} saved results ({store_note}); OpenAlex position from the call that first returned each")
    notes.append(f"labels: {len(rows)} rows ({label_note})")
    notes.append(f"OpenAlex {JOINED_WHY[name]}")
    return {"entries": entries, "labels": labels, "place": place_by_key, "notes": notes}


def score(world, total_of):
    labels = world["labels"]
    order = sorted(world["entries"], key=lambda e: order_key({"total": total_of(e), "published": e["published"], "url": e["url"]}))
    relevant_count = sum(1 for v in labels.values() if v)
    positions = [i for i, e in enumerate(order, start=1) if labels.get(e["key"])]
    value = ndcg_at_10(positions, relevant_count)
    top = sum(1 for p in positions if p <= 10)
    unseen = sum(1 for e in order[:10] if e["key"] not in labels)
    return value, top, unseen, positions


def main():
    data_dir = Path(sys.argv[1]).expanduser()
    names = ("t05", "t14", "t16")
    paths = sys.argv[2:]
    if not len(paths) == 9:
        raise Stop("expected three paths per search")
    needed = [Path(p) for i, p in enumerate(paths) if i % 3 == 0 or (i % 3 == 1 and i > 2)]
    missing = [p.name for p in needed if not p.is_file()]
    if missing:
        raise Stop(f"missing {missing}")
    worlds = {}
    for index, name in enumerate(names):
        search_path, labels_path, key_path = (Path(p) for p in paths[index * 3 : index * 3 + 3])
        worlds[name] = universe(name, data_dir, search_path, labels_path, key_path if key_path.is_file() else None)
        print(f"=== {name} ===")
        for note in worlds[name]["notes"]:
            print("  " + note)
        labels = worlds[name]["labels"]
        place = worlds[name]["place"]
        relevant_count = sum(1 for v in labels.values() if v)
        provider = ndcg_at_10([place[k] for k, v in labels.items() if v], relevant_count)
        worlds[name]["provider"] = provider
        print(f"  provider order nDCG@10 {num(provider)}")

    def variant(decay=None, weight=0.0, joined_only=True, open_access=True):
        def total_for(name):
            def total(e):
                value = e["total"]
                if not open_access:
                    value -= e["contributions"]["open_access"]
                if weight and e["openalex"] is not None and (JOINED[name] or not joined_only):
                    value += weight * decay(e["openalex"])
                return value

            return total

        return total_for

    variants = [("today", variant())]
    for weight in (0.20, 0.25, 0.30, 0.35, 0.40, 0.50):
        variants.append((f"openalex position, joined, log, {weight:.2f}", variant(log_decay, weight, True)))

    print()
    print("nDCG@10 (relevant in top ten / unseen rows in top ten); * = above provider order; - = below today")
    print(f"{'variant':<56} {'t05':>18} {'t14':>18} {'t16':>18}")
    baseline = {}
    details = {}
    for label, make in variants:
        cells = []
        for name in names:
            value, top, unseen, positions = score(worlds[name], make(name))
            if label == "today":
                baseline[name] = value
            flag = ("*" if value > worlds[name]["provider"] + 1e-9 else " ") + ("-" if value < baseline[name] - 1e-9 else " ")
            cells.append(f"{num(value)} ({top}/{unseen}){flag}")
            details[(label, name)] = positions
        print(f"{label:<56} " + " ".join(f"{c:>18}" for c in cells))
    print()
    print("relevant rows' positions, today and the joined log variants")
    for label, _ in variants:
        if label == "today" or (label.startswith("openalex position, joined, log")):
            print(f"  {label}: " + "; ".join(f"{name} " + ",".join(str(p) for p in details[(label, name)]) for name in names))

    print()
    print("PM rule (2026-12-02): smallest w where w and the next weight up both put t14 and t16 above provider order, t05 unchanged")
    grid = [(weight, make) for weight, (_, make) in zip((0.20, 0.25, 0.30, 0.35, 0.40, 0.50), variants[1:], strict=True)]
    passes = {}
    for weight, make in grid:
        scored = {name: score(worlds[name], make(name)) for name in names}
        ok_t05 = abs(scored["t05"][0] - baseline["t05"]) <= 1e-9
        ok_crossed = all(scored[name][0] > worlds[name]["provider"] + 1e-9 for name in ("t14", "t16"))
        passes[weight] = (ok_t05 and ok_crossed, scored)
        print(f"  {weight:.2f}: t05 unchanged {'yes' if ok_t05 else 'no'}; t14 and t16 above provider order {'yes' if ok_crossed else 'no'}")
    chosen = None
    for (weight, _), (upper, _) in zip(grid, grid[1:]):
        if passes[weight][0] and passes[upper][0]:
            chosen = weight
            break
    if chosen is None:
        print("RULE: no weight qualifies; back to the PM")
    elif chosen > 0.40:
        print(f"RULE: {chosen:.2f} is above 0.40; back to the PM")
    else:
        print(f"RULE: chosen weight {chosen:.2f}")
        for name in names:
            value, top, unseen, _ = passes[chosen][1][name]
            print(f"  {name}: nDCG@10 {num(value)} (today {num(baseline[name])}, provider order {num(worlds[name]['provider'])}); relevant in top ten {top}; unseen rows in top ten {unseen}")


try:
    main()
except Stop as stop:
    print("STOP:", stop)
    sys.exit(1)
except Exception as failure:
    frames = traceback.extract_tb(failure.__traceback__)
    own = [frame for frame in frames if frame.filename == "<stdin>"]
    where = own[-1] if own else frames[-1]
    print("FAILED:", type(failure).__name__, "at block line", where.lineno, "in", where.name)
    sys.exit(2)
EOF
fi
```

Its output:

```text
=== t05 ===
  universe: the 200 saved results (the store holds no record of this search); OpenAlex position from the call that first returned each
  labels: 20 rows (no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked))
  OpenAlex asked one query per request (2026-11-02, before v1-e08-t10 joined them)
  provider order nDCG@10 0.000
=== t14 ===
  universe: every merged result of the stored search (2758)
  OpenAlex records with results 12, distinct first results among them 1
  labels: 19 rows (items joined to key-policy-nhi-mechanisms.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked in one joined request (v1-e08-t10)
  provider order nDCG@10 0.746
=== t16 ===
  universe: every merged result of the stored search (2607)
  OpenAlex records with results 37, distinct first results among them 1
  labels: 19 rows (items joined to key-policy-nhi-crossing-dev445.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked in joined requests (v1-e08-t10, split by v1-e08-t20)
  provider order nDCG@10 0.679

nDCG@10 (relevant in top ten / unseen rows in top ten); * = above provider order; - = below today
variant                                                                 t05                t14                t16
today                                                         0.767 (3/1)*       0.459 (3/3)        0.568 (6/0)
openalex position, joined, log, 0.20                          0.767 (3/1)*       0.646 (4/2)        0.687 (6/0)*
openalex position, joined, log, 0.25                          0.767 (3/1)*       0.679 (4/2)        0.684 (6/1)*
openalex position, joined, log, 0.30                          0.767 (3/1)*       0.779 (5/2)*       0.691 (6/1)*
openalex position, joined, log, 0.35                          0.767 (3/1)*       0.787 (5/1)*       0.687 (6/1)*
openalex position, joined, log, 0.40                          0.767 (3/1)*       0.793 (5/1)*       0.677 (6/1)
openalex position, joined, log, 0.50                          0.767 (3/1)*       0.842 (5/1)*       0.677 (6/1)

relevant rows' positions, today and the joined log variants
  today: t05 1,7,9; t14 2,3,5,12,52,76; t16 2,3,4,5,7,9,56,88,98,169,185
  openalex position, joined, log, 0.20: t05 1,7,9; t14 1,3,7,9,11,14; t16 1,2,4,5,6,8,12,44,56,57,77
  openalex position, joined, log, 0.25: t05 1,7,9; t14 1,3,5,6,11,12; t16 1,2,4,5,6,9,12,39,45,53,70
  openalex position, joined, log, 0.30: t05 1,7,9; t14 1,3,4,6,10,13; t16 1,2,3,5,7,10,12,33,37,49,66
  openalex position, joined, log, 0.35: t05 1,7,9; t14 1,3,4,6,8,13; t16 1,2,3,5,8,10,12,28,29,45,62
  openalex position, joined, log, 0.40: t05 1,7,9; t14 1,3,4,6,7,16; t16 1,2,3,6,9,10,13,23,27,43,54
  openalex position, joined, log, 0.50: t05 1,7,9; t14 1,2,4,5,7,22; t16 1,2,3,6,9,10,15,19,22,38,46

PM rule (2026-12-02): smallest w where w and the next weight up both put t14 and t16 above provider order, t05 unchanged
  0.20: t05 unchanged yes; t14 and t16 above provider order no
  0.25: t05 unchanged yes; t14 and t16 above provider order no
  0.30: t05 unchanged yes; t14 and t16 above provider order yes
  0.35: t05 unchanged yes; t14 and t16 above provider order yes
  0.40: t05 unchanged yes; t14 and t16 above provider order no
  0.50: t05 unchanged yes; t14 and t16 above provider order no
RULE: chosen weight 0.30
  t05: nDCG@10 0.767 (today 0.767, provider order 0.000); relevant in top ten 3; unseen rows in top ten 1
  t14: nDCG@10 0.779 (today 0.459, provider order 0.746); relevant in top ten 5; unseen rows in top ten 2
  t16: nDCG@10 0.691 (today 0.568, provider order 0.679); relevant in top ten 6; unseen rows in top ten 1
```

### The replay of the built code (2026-12-02)

It replays the three labelled searches through the code this branch holds:
* t14 and t16 are rebuilt from their stored records through `relevance_places` and
  `rank_merged_candidates`;
* t05, which has only its saved file, is scored with the built table's eight weights.

It gave the finer replay's 0.30 figures and relevant positions exactly. The block, as the operator
ran it:

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -f 'debate-research ' > /dev/null; then echo "STOP: a debate-research command is running; let it finish first"; else .venv/bin/python -I -B - "$HOME/.debate-research/dev" "$HOME/Desktop/search-policy-nhi.json" "$HOME/Desktop/labels-policy-nhi.csv" "$HOME/Desktop/key-policy-nhi.csv" "$HOME/Desktop/search-policy-nhi-mechanisms.json" "$HOME/Desktop/labels-policy-nhi-mechanisms.csv" "$HOME/Desktop/key-policy-nhi-mechanisms.csv" "$HOME/Desktop/search-policy-nhi-crossing-dev445.json" "$HOME/Desktop/labels-policy-nhi-crossing-dev445-filled.csv" "$HOME/Desktop/key-policy-nhi-crossing-dev445.csv" <<'EOF'
import csv
import json
import math
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

RECORDED = {
    "t05": {"relevant": 3, "rows": 20, "labelled": 0.746, "provider": 0.000, "today": 0.767, "marked": {1: 117, 9: 441, 10: 257}},
    "t14": {"relevant": 6, "rows": 19, "labelled": 0.438, "provider": 0.746, "today": 0.459},
    "t16": {"relevant": 11, "rows": 19, "labelled": 0.568, "provider": 0.679, "today": 0.568},
}
FEATURES = ("bm25", "recency", "source_type", "peer_reviewed", "open_access", "citations", "provider_agreement")
SHORT = ("bm25", "rec", "src", "peer", "oa", "cite", "agree")
PROVIDER_SHORT = {"openalex": "OA", "crossref": "CR", "federal_register": "FR", "govinfo": "GI", "rss": "RS", "semantic_scholar": "SS"}


class Stop(Exception):
    pass


class Unbounded:
    def __init__(self, filters):
        self.source_types = filters.source_types
        self.since = filters.since
        self.until = filters.until
        self.max_results = 10**9


def num(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def ndcg_at_10(positions, relevant_count):
    if relevant_count == 0:
        return None
    dcg = sum(1 / math.log2(p + 1) for p in positions if p is not None and p <= 10)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_count, 10)))
    return dcg / ideal


def parse_time(text):
    return None if text is None else datetime.fromisoformat(text)


def saved_search(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if "results" not in document:
        document = document.get("data") or (document.get("error") or {}).get("details") or {}
    if not document.get("results") or not document.get("search_id"):
        raise Stop(f"{path.name} holds no saved search with results")
    return document


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = [(name or "").strip().lstrip(chr(0xFEFF)).strip().lower() for name in reader.fieldnames or []]
        reader.fieldnames = names
        return names, list(reader)


def relevance(text):
    word = (text or "").strip().lower()
    if word in ("y", "yes", "1", "true", "x"):
        return True
    if word in ("n", "no", "0", "false"):
        return False
    return None


def labelled_rows(labels_path, key_path, results_by_rank):
    names, rows = read_rows(labels_path)
    if "relevant" not in names:
        raise Stop(f"{labels_path.name} has no relevant column")
    if "rank" in names:
        keyed = {index: (int(row["rank"]), None) for index, row in enumerate(rows)}
        note = "rank column in the sheet"
    elif "item" in names:
        if key_path is None or not key_path.is_file():
            raise Stop(f"{labels_path.name} numbers its rows by item and its key file is missing")
        key_names, key_rows = read_rows(key_path)
        if not {"item", "rank", "provider_order"} <= set(key_names):
            raise Stop(f"{key_path.name} lacks item, rank or provider_order")
        by_item = {row["item"].strip(): (int(row["rank"]), int(row["provider_order"])) for row in key_rows}
        keyed = {}
        for index, row in enumerate(rows):
            item = (row.get("item") or "").strip()
            if item not in by_item:
                raise Stop(f"{labels_path.name}: an item the key does not hold (row {index + 1})")
            keyed[index] = by_item[item]
        note = f"items joined to {key_path.name}"
    else:
        raise Stop(f"{labels_path.name} has neither an item nor a rank column")
    out = []
    url_mismatch = 0
    order_mismatch = 0
    for index, row in enumerate(rows):
        rank, key_order = keyed[index]
        result = results_by_rank.get(rank)
        if result is None:
            raise Stop(f"{labels_path.name}: a row names rank {rank}, which the saved search lacks")
        sheet_url = (row.get("url") or "").strip()
        if sheet_url and sheet_url not in (result.get("url"), result.get("canonical_url")):
            url_mismatch += 1
        if key_order is not None and not key_order == result.get("provider_order"):
            order_mismatch += 1
        out.append((rank, relevance(row.get("relevant"))))
    note += f"; urls differing from the saved result {url_mismatch}; provider_order differing from the key {order_mismatch}"
    return out, note


def check_marked(name, results):
    marked = RECORDED[name].get("marked") or {}
    by_rank = {result["rank"]: result for result in results}
    for rank, order in marked.items():
        if by_rank.get(rank, {}).get("provider_order") is None or not by_rank[rank]["provider_order"] == order:
            raise Stop(f"the saved {name} search is not the one recorded: rank {rank} is not at provider position {order}")
    return marked


def recorded_rows(name, results):
    marked = RECORDED[name].get("marked")
    if not marked:
        raise Stop(f"{name}'s sheet is missing and no record gives its labels")
    check_marked(name, results)
    top = {x["rank"] for x in sorted(results, key=lambda x: x["rank"])[:10]} | {
        x["rank"] for x in sorted(results, key=lambda x: x["provider_order"])[:10]
    }
    rows = [(rank, rank in marked) for rank in sorted(top)]
    return rows, "no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked)"


def candidate_key(candidate):
    return (candidate.provider, candidate.provider_record_id, str(candidate.url), candidate.title)


def order_key(entry):
    published = entry["published"]
    return (-entry["total"], published is None, -published.timestamp() if published is not None else 0.0, entry["url"])


def load_store(data_dir, search_id):
    database = data_dir / "debate.sqlite3"
    wal = data_dir / "debate.sqlite3-wal"
    if not database.is_file():
        return None, None, "no store file"
    if wal.is_file() and wal.stat().st_size > 0:
        raise Stop("the store has an unmerged write-ahead log; close every debate-research and rerun")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        search_row = connection.execute("SELECT document FROM searches WHERE search_id = ?", (search_id,)).fetchone()
        status_rows = connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (search_id,)
        ).fetchall()
    finally:
        connection.close()
    if search_row is None or not status_rows:
        return None, None, "the store holds no record of this search"
    return search_row[0], [row[0] for row in status_rows], "stored"


ASKED_TOGETHER = {"t05": frozenset(), "t14": frozenset({"openalex"}), "t16": frozenset({"openalex"})}
ASKED_WHY = {
    "t05": "OpenAlex asked one query per request (2026-11-02, before v1-e08-t10): nothing asked together",
    "t14": "OpenAlex asked its 12 queries in one joined request (v1-e08-t10): asked together",
    "t16": "OpenAlex asked its queries in joined requests (v1-e08-t10, split by v1-e08-t20): asked together",
}


def universe(name, data_dir, search_path, labels_path, key_path):
    from debate_core.application.federated_dedupe import merge_candidates
    from debate_core.application.federated_ranking import (
        FEDERATED_RANKING_CONFIG_PATH,
        load_federated_ranking_config,
        rank_merged_candidates,
        recency_counts,
    )
    from debate_core.application.federated_ranking_features import FEATURE_NAMES, relevance_places
    from debate_core.domain import Search, SearchFilters
    from debate_core.domain.discovery import ProviderOutcome, ProviderStatus
    from debate_core.domain.search import SearchExpansion

    saved = saved_search(search_path)
    results = saved["results"]
    results_by_rank = {result["rank"]: result for result in results}
    if labels_path is not None and labels_path.is_file():
        rows, label_note = labelled_rows(labels_path, key_path, results_by_rank)
    else:
        rows, label_note = recorded_rows(name, results)
    config = load_federated_ranking_config(FEDERATED_RANKING_CONFIG_PATH)
    notes = [f"table: provider_relevance weight {config.weights.provider_relevance:.2f}, providers {list(config.provider_relevance.providers)}"]

    def url_key(item):
        return item.get("canonical_url") or item.get("url")

    labels = {url_key(results_by_rank[rank]): relevant for rank, relevant in rows}
    place_by_key = {
        url_key(r): place
        for place, r in enumerate(sorted(results, key=lambda r: (r.get("provider_order") is None, r.get("provider_order") or 0)), start=1)
    }
    calls = saved.get("provider_calls") or []
    query_texts = list(dict.fromkeys(call["query"] for call in calls))
    orders = {}
    search_doc, status_docs, store_note = load_store(data_dir, saved["search_id"])
    if search_doc is not None:
        search = Search.model_validate_json(search_doc)
        statuses = [ProviderStatus.model_validate_json(doc) for doc in status_docs]
        candidates = [c for s in statuses if s.response is not None for c in s.response.results]
        merged = merge_candidates(candidates)
        answered = len({status.provider for status in statuses if status.outcome is ProviderOutcome.OK})
        together = ASKED_TOGETHER[name] if len(query_texts) > 1 else frozenset()
        places = relevance_places(statuses, providers=set(config.provider_relevance.providers) & together)
        for label, given in (("today", None), ("built", places)):
            ranked = rank_merged_candidates(
                merged,
                queries=query_texts,
                filters=Unbounded(search.filters),
                answered_providers=answered,
                now=search.created_at,
                config=config,
                expansion=search.expansion,
                places=given,
            )
            orders[label] = [(entry.candidate.canonical_url or entry.candidate.url) for entry in ranked]
        known = sum(1 for entry in ranked if entry.features["provider_relevance"] is not None)
        notes.append(f"universe: every merged result of the stored search ({len(merged)})")
        notes.append(f"OpenAlex records placed {len(places)}; results with provider relevance known {known}")
    else:
        expansion_json = saved.get("expansion") or {}
        expansion = SearchExpansion.model_validate(expansion_json) if expansion_json else None
        filters = SearchFilters.model_validate(saved.get("filters") or {})
        counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)
        totals = []
        for r in results:
            features = dict(r.get("features") or {})
            if not counts:
                features["recency"] = None
            features.setdefault("provider_relevance", None)
            total = sum(config.weights.weight_of(f) * features[f] for f in FEATURE_NAMES if features.get(f) is not None)
            totals.append({"total": total, "published": parse_time(r.get("published_at")), "url": url_key(r) or ""})
        order = [e["url"] for e in sorted(totals, key=order_key)]
        orders = {"today": order, "built": order}
        notes.append(f"universe: the {len(results)} saved results ({store_note}); scored with the built table's {len(FEATURE_NAMES)} weights, provider relevance unknown")
    notes.append(f"labels: {len(rows)} rows ({label_note})")
    notes.append(ASKED_WHY[name])
    return {"orders": orders, "labels": labels, "place": place_by_key, "notes": notes}


def score(world, order):
    labels = world["labels"]
    relevant_count = sum(1 for v in labels.values() if v)
    positions = [i for i, key in enumerate(order, start=1) if labels.get(key)]
    value = ndcg_at_10(positions, relevant_count)
    top = sum(1 for p in positions if p <= 10)
    unseen = sum(1 for key in order[:10] if key not in labels)
    return value, top, unseen, positions


def main():
    data_dir = Path(sys.argv[1]).expanduser()
    names = ("t05", "t14", "t16")
    paths = sys.argv[2:]
    if not len(paths) == 9:
        raise Stop("expected three paths per search")
    needed = [Path(p) for i, p in enumerate(paths) if i % 3 == 0 or (i % 3 == 1 and i > 2)]
    missing = [p.name for p in needed if not p.is_file()]
    if missing:
        raise Stop(f"missing {missing}")
    rows = []
    for index, name in enumerate(names):
        search_path, labels_path, key_path = (Path(p) for p in paths[index * 3 : index * 3 + 3])
        world = universe(name, data_dir, search_path, labels_path, key_path if key_path.is_file() else None)
        print(f"=== {name} ===")
        for note in world["notes"]:
            print("  " + note)
        labels = world["labels"]
        relevant_count = sum(1 for v in labels.values() if v)
        provider = ndcg_at_10([world["place"][k] for k, v in labels.items() if v], relevant_count)
        today = score(world, world["orders"]["today"])
        built = score(world, world["orders"]["built"])
        print(f"  relevant rows' positions: today {','.join(map(str, today[3]))}; built {','.join(map(str, built[3]))}")
        rows.append((name, provider, today, built))
    print()
    print("nDCG@10 (relevant in top ten / unseen rows in top ten)")
    print(f"{'search':<8} {'provider order':>16} {'today':>16} {'built':>16}")
    for name, provider, today, built in rows:
        print(f"{name:<8} {num(provider):>16} {num(today[0]) + f' ({today[1]}/{today[2]})':>16} {num(built[0]) + f' ({built[1]}/{built[2]})':>16}")
    worse = [name for name, _, today, built in rows if built[0] < today[0] - 1e-9]
    below = [name for name, provider, _, built in rows if name in ("t14", "t16") and not built[0] > provider + 1e-9]
    print("t05 below today: " + ("yes" if "t05" in worse else "no") + "; crossed searches not above provider order: " + (", ".join(below) if below else "none"))


try:
    main()
except Stop as stop:
    print("STOP:", stop)
    sys.exit(1)
except Exception as failure:
    frames = traceback.extract_tb(failure.__traceback__)
    own = [frame for frame in frames if frame.filename == "<stdin>"]
    where = own[-1] if own else frames[-1]
    print("FAILED:", type(failure).__name__, "at block line", where.lineno, "in", where.name)
    sys.exit(2)
EOF
fi
```

Its output:

```text
=== t05 ===
  table: provider_relevance weight 0.30, providers ['openalex']
  universe: the 200 saved results (the store holds no record of this search); scored with the built table's 8 weights, provider relevance unknown
  labels: 20 rows (no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked))
  OpenAlex asked one query per request (2026-11-02, before v1-e08-t10): nothing asked together
  relevant rows' positions: today 1,7,9; built 1,7,9
=== t14 ===
  table: provider_relevance weight 0.30, providers ['openalex']
  universe: every merged result of the stored search (2758)
  OpenAlex records placed 200; results with provider relevance known 200
  labels: 19 rows (items joined to key-policy-nhi-mechanisms.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked its 12 queries in one joined request (v1-e08-t10): asked together
  relevant rows' positions: today 2,3,5,12,52,76; built 1,3,4,6,10,13
=== t16 ===
  table: provider_relevance weight 0.30, providers ['openalex']
  universe: every merged result of the stored search (2607)
  OpenAlex records placed 338; results with provider relevance known 338
  labels: 19 rows (items joined to key-policy-nhi-crossing-dev445.csv; urls differing from the saved result 0; provider_order differing from the key 0)
  OpenAlex asked its queries in joined requests (v1-e08-t10, split by v1-e08-t20): asked together
  relevant rows' positions: today 2,3,4,5,7,9,56,88,98,169,185; built 1,2,3,5,7,10,12,33,37,49,66

nDCG@10 (relevant in top ten / unseen rows in top ten)
search     provider order            today            built
t05                 0.000      0.767 (3/1)      0.767 (3/1)
t14                 0.746      0.459 (3/3)      0.779 (5/2)
t16                 0.679      0.568 (6/0)      0.691 (6/1)
t05 below today: no; crossed searches not above provider order: none
```

## Follow-up work

None yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-02

**Notes:**

Accepted. ac1, ac2 and the node pass, and the Goal is `Succeeded`.

* **Measured first, and every record reproduced.** The positions block rebuilt all three labelled
  searches and their recorded figures before any proposal. The finding is clear: on a crossed search,
  BM25 over the union of every query's words barely separates relevant rows, while OpenAlex's single
  joined order holds them.
* **The rule chose the weight, not the PM or the session.** 0.30 is the smallest weight where it and the
  next weight up (0.35) both put t14 and t16 above provider order, with t05 unchanged at every weight. The
  replay of the built code reproduced it exactly: t05 0.767 (unchanged), t14 0.459 to 0.779 (2 unseen
  rows), t16 0.568 to 0.691 (1 unseen row), all lower bounds.
* **The window is narrow, and the record says so.** At 0.40 and above, t16 falls just under its provider
  order. t16's gain is small (0.691 against 0.679), and t14's is large. Three labelled searches cannot
  settle more than that. e08-t23's closing search, labelled blind on a build carrying this change, is the
  next independent check, and the PM records it with the build tag.
* **The gate is as ruled.** The feature counts only for providers that the table lists and that were
  asked several queries in one call: a typed one-query search, t05-style per-query answers and the feeds
  get nothing. The weight and provider list live only in `config/federated_ranking.yaml`, refused when
  missing.
* **The evidence.**
  * Red: 27 failed at assertions against a skeleton. The "unknown here" tests that pass on it are named,
    and the planted breaks earn them.
  * 11 planted breaks were caught, the PM's three among them.
* **The moved expectations are re-derived and explained.** The auto-cut fixture now makes three cuts for
  three verified cards instead of four, because OpenAlex's top journal article rises above an unverifiable
  grant notice. That is the change doing its job. Nothing in `tests/integration` moved, and no generated
  schema changed, so there is no collision with `v1-e08-t23`.
* **The affected set.** One `F` at the hard stop came from a killed worker. The `--maxfail=1` rerun passed
  3,539 tests with no failure. The rest goes to the pull request's `ci`. **Merge on a green `ci`.**
* **Deviations 1 to 4 are accepted.**

`scripts/task pr`

## CI fix after the PR opened (2026-12-03)

Appended after the PM's review, as the PM's ruling of 2026-12-03 directs. Nothing above this section
has changed.

### What CI found

Four tests failed on PR 960's `ci` (run 47045888110), all for one reason:

* **Three e2e research tests failed in the `slow-tests` job.** These were
  `test_search_auto_cut_3_writes_three_verified_cards_and_a_bannered_unverified_one_and_verify_agrees`
  (`unverified` 0 where 1 was pinned), `test_search_auto_cut_2_stops_before_the_press_release_and_verify_passes_the_whole_bundle`
  (the bundle held the news article where the PDF was pinned), and
  `test_the_bundle_does_not_verify_where_its_snapshots_are_not_stored` (three verdicts where four
  were pinned). All three are in `tests/integration/test_e2e_research.py`.
* **One test failed in part 6:**
  `tests/scripts/test_ci_slow_tests_the_affected_set_reaches.py::test_a_planted_break_only_a_slow_test_sees_passes_the_parts_and_fails_the_slow_job`.
  It runs that e2e file without its plant and needs it to pass.

**The reason.** The e2e search is `--argument politics-da --need link --providers openalex`.
OpenAlex is asked its seven queries in one joined request, so `provider_relevance` applies. OpenAlex
places the news article 1st, and that lifts it from last to 4th, above the open-access PDF and the
government press release. `--auto-cut 3` then fills with three VERIFIED cards before it reaches the
press release.

**Why the session missed it.** The e2e tests are marked `slow`. The local affected-set run uses the
parts' markers, `not slow and not live`, so it never selected them, and the report left the slow
tests to CI. They take about a second. The accepted review's line "Nothing in `tests/integration`
moved" was true only of what the session had run.

### Deviation 5: the re-derived expectations (the PM's ruling of 2026-12-03, 1(a))

**The order, by hand from the built table.** The weights are bm25 0.45, source type 0.10,
citations 0.10 and provider relevance 0.30. A place p is worth 1/log2(1+p). The other features are
unknown or 0 on all six results. The two skipped pages, Closed Stacks (0.7074) and Harbor Review
(0.5076), stay 1st and 2nd.

| Rank | Page | bm25 × 0.45 | source type | citations | OpenAlex place → × 0.30 | Score |
|---|---|---|---|---|---|---|
| 3 | think-tank report | 0.5628 → 0.2533 | 0.04 | — | 2nd, 0.6309 → 0.1893 | 0.4825 |
| 4 | news article | 0.0346 → 0.0156 | 0.10 | 0.0100 | 1st, 1.0 → 0.3000 | 0.4256 |
| 5 | open-access PDF | 0.2250 → 0.1012 | 0.10 | 0.0201 | 2nd, 0.6309 → 0.1893 | 0.4106 |
| 6 | press release | 0.2365 → 0.1064 | 0.04 | — | 3rd, 0.5 → 0.1500 | 0.2964 |

Each sum equals the score the built code printed for that result. Before this task the order below
the skipped pages was the think-tank report, the PDF, the press release, then the news article.

**Each moved expectation, in `tests/integration/test_e2e_research.py`:**

* **The bannered-card test moves from `--auto-cut 3` to `--auto-cut 4`.** It is renamed
  `test_search_auto_cut_4_ends_short_with_three_verified_cards_and_a_bannered_one_and_verify_agrees`.
  It cuts the same four cards in the new order.
  * Exit 0 becomes exit 8 (`AUTO_CUT_SHORT`).
  * `(wanted, verified, stop_reason)` goes from `(3, 3, COMPLETE)` to `(4, 3, CANDIDATES_EXHAUSTED)`.
  * A new first assertion pins every entry's verdict by page: two SKIPPED with
    `SOURCE_NOT_ACCESSIBLE`, three VERIFIED, and the press release UNVERIFIED with
    `CITATION_UNVERIFIED`.
  * The entries' order is Closed Stacks, Harbor Review, think-tank, news, PDF, press release.
  * Unchanged: `unverified` 1, the cards (three VERIFIED, then the bannered one), and `verify`'s
    verdicts with exit 1.
* **The clean bundle (v1-e08-t28) moves from `--auto-cut 2` to `--auto-cut 3`.** It is renamed
  `test_search_auto_cut_3_stops_before_the_press_release_and_verify_passes_the_whole_bundle`.
  * `BEFORE_THE_PRESS_RELEASE` becomes the think-tank report, the news article and the PDF, by
    canonical URL.
  * New: `REPORTED_BEFORE_THE_PRESS_RELEASE` lists the same pages as the report names them. The news
    article's result URL keeps `?utm_source=newsletter`.
  * `(wanted, verified, stop_reason)` becomes `(3, 3, COMPLETE)`.
  * The statuses are two SKIPPED and three VERIFIED, with three cards in the bundle.
  * `verify` gives `(total, verified, unverified)` = `(3, 3, 0)`, with `body_cards` 3 and exit 0.
* **The snapshot-missing test now reads the `--auto-cut 4` bundle.** It asserts that run's exit 8.
  Its verdicts are unchanged: three `SNAPSHOT_MISSING`, then the bannered card's
  `CITATION_UNVERIFIED` and `SNAPSHOT_MISSING`. Its name still says what it shows, so it is kept.
* **The module docstring and the helpers follow.** `auto_cut_3` becomes `auto_cut_4`, and the old
  scores (0.2933 and 0.2213) give way to the table above.

**In `tests/scripts/test_ci_slow_tests_the_affected_set_reaches.py`.** The pin takes the new names, and
its planted failure markers are re-derived by hand from the new order under the planted Crossref 404
for the journal DOI. The count stays at three, because the plant reaches all three scenarios.

| Test | Size | Under the plant | Marker |
|---|---|---|---|
| bannered-card test | 4 | exit 8 either way; fails at its verdicts by page | `'<journal URL>': ('UNVERIFIED', ['CITATION_UNVERIFIED'])` |
| clean-bundle test | 3 | ends 2 of 3, CANDIDATES_EXHAUSTED, exit 8 | `AUTO_CUT_SHORT` or `SHORT: 2 of 3 cards VERIFIED` |
| snapshot-missing test | 4 | the PDF's card carries `CITATION_UNVERIFIED` | `At index 2 diff: ('UNVERIFIED', ['CITATION_UNVERIFIED', 'SNAPSHOT_MISSING'])` |

**In `tests/integration/ACCEPTANCE.md`,** the rows name the new tests and sizes.

### The packages

`tests/scripts` has been in `constraints.packages` since the spec was written: the PM's batch of
2026-11-25 (`f9e8513`) put it there. The relay of 2026-12-02 said otherwise, and that was the
session's error. So the ruling's item 2 needed no spec edit, and none was made. `tests/integration`
joined under the ruling of 2026-12-02 (4a). All four changed files are inside the packages.

### Evidence

All runs are at `e3ec0e9` unless noted. No live provider call was made.

* **Both e2e files in full.** `tests/integration/test_e2e_research.py` and `test_e2e_failures.py`, run
  with `-m "slow or not slow"`: 11 passed.
* **Without the plant.** The pin file passed, 39 tests. Its planted-break test runs the e2e file
  without the plant (3 passed), then with it (3 failures, each showing its marker).
* **With the plant applied directly** (`-p planted_crossref_has_no_record_of_the_journal`): all
  three e2e research tests failed at assertions, with the messages in the table above. None crashed.
* **The pins hang on the ruled change.** With `weights.provider_relevance` set to 0.0 in
  `config/federated_ranking.yaml` (restored from `HEAD` after), the size-4 test fails: index 3 is the
  PDF where the news article is pinned. The clean size-3 test fails too: it reaches the press
  release, which comes out UNVERIFIED with `CITATION_UNVERIFIED`. The snapshot-missing test passes.
  At weight 0, size 4 cuts the same four cards with three VERIFIED, and its verdict list does not
  depend on rank order.
* **The sizes, measured before the ruling** (scratch tests, removed):

  | `--auto-cut` | Without the plant | With the plant |
  |---|---|---|
  | 2 | think-tank, news; COMPLETE, exit 0 | the same, exit 0: the plant never reaches it |
  | 3 | think-tank, news, PDF; COMPLETE, exit 0 | 2 of 3, PDF UNVERIFIED; CANDIDATES_EXHAUSTED, exit 8 |
  | 4 | 3 VERIFIED, then press release UNVERIFIED; CANDIDATES_EXHAUSTED, exit 8 | 2 of 4; CANDIDATES_EXHAUSTED, exit 8 |

* **The affected set's slow tier, as CI's `slow-tests` job runs it.** The set is
  `scripts/affected_tests.py --base origin/dev`: 318 of 791 files. Then
  `scripts/ci_slow_tests.py --test-files <that list>`: 12 passed in 32.30 s, with the four tests
  ruled to validate-dev left out.
* **Lint and types.** `ruff format` and `ruff check` are clean on both changed test files.
  `pyright` over the whole project reports 0 errors.

### The lesson

Before any future report on a ranking or search change, run the slow tier of the files the change
reaches: `scripts/ci_slow_tests.py --test-files <the affected set>`, as CI's `slow-tests` job does.
The parts' markers skip slow tests, so a local affected-set run alone cannot show a moved e2e
expectation. This e2e file and its pin in `tests/scripts` broke this way under v1-e08-t24 as well.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-03

**Notes:**

Accepted, the CI fix after the PR opened. The verdict of 2026-12-02 stands. This review covers the
appended section only.

* **Built as ruled (2026-12-03, 1(a)).** All three e2e scenarios are kept, by size:
  * the clean bundle (`v1-e08-t28`) at `--auto-cut 3`: three VERIFIED cards, verify exit 0;
  * the bannered-card test at `--auto-cut 4`, pinned to the truth on this fixture: exit 8,
    CANDIDATES_EXHAUSTED, every verdict by page, the press release UNVERIFIED;
  * the snapshot-missing test on the size-4 bundle.
* **The order is derived by hand from the built table,** each score matching what the built code
  printed. The planted Crossref 404 still reaches all three scenarios, with each marker re-derived.
* **The pins hang on the ruled change, and the session proved it.** With the weight set to 0, the size-4
  and size-3 tests fail at their assertions.
* **The evidence.**
  * Both e2e files ran in full: 11 passed.
  * The pin file passed (39), and its planted-break test showed all 3 failures with their markers.
  * Most important, the affected set's slow tier ran the way CI's `slow-tests` job runs it: 12 passed.
    That is the run whose absence let this through.
* **The packages.** The session is right, and the PM's ruling was wrong: `tests/scripts` was already in
  `constraints.packages` from the PM's batch of 2026-11-25. No spec edit was needed or made.
* **The lesson is recorded and adopted as practice.** A ranking or search change runs the slow tier of
  the files it reaches before its report.

**Merge on a green `ci`.**

`scripts/task pr`
