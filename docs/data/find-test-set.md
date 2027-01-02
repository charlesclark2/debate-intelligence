<!-- docs-index: The find test set: how well a sentence finds its articles, how its searches are kept, graded and scored, and what may be compared (counts and scores only) -->
# The find test set

This set says how well `debate-research find` turns a sentence into the articles a card could be cut from
(`v1-e43-t01`). **The baseline is in [Scores](#scores):** the coach finished grading on
2027-01-01, and today's ranking has its first score.

The sentences, the articles and each row's grade are the coach's and are private. This page holds counts,
digests and scores alone.

## What is in it

- **15 or 20 sentences** from the coach: numbers 1 to 10 are LD on `ld-2027-jan-feb-military-ai`, the rest
  Policy on `policy-2026-27-nhi`. Four are doubtful: they may have no good evidence to find (4, 7, 10 and 15).
- **Six are held out**, three from each event, one of them doubtful. The rest are for tuning. A held-out
  sentence is never used to choose a ranking, and its score is printed only when asked for by name.
- **The split is a rule**, in `tests/evals/find_set/split.py`, that reads numbers, events and doubtful marks. It
  was fixed on 2026-12-29, before anything was searched.

| | Held out | Tuning |
|---|---|---|
| With 20 sentences | 2, 3, 8, 12, 15, 20 | 1, 4, 5, 6, 7, 9, 10, 11, 13, 14, 16, 17, 18, 19 |
| With 15 | 2, 3, 8, 12, 14, 15 | 1, 4, 5, 6, 7, 9, 10, 11, 13 |

`tests/evals/find_set/split.json` holds each sentence's digest, keyed by a private random value. Nothing is
recorded or scored unless the private sentences match it, as the last commit holds it.

## How a search is kept

`scripts/record_find_searches.py` reads each sentence with `find`'s own reader, asks every source through
`find`'s own search, and stops there: no page is opened and nothing is cut.

- **The search is the one finds have had since v1-e43-t12** (2026-12-29): one Crossref query at a time (a second only
  after 2 seconds without an answer), a Semantic Scholar query every 2 seconds, and a second try inside the search
  for a query that was answered 429.
- **The search as it ran** is kept whole, with every source's full answer.
- **The completed search** is the same with each unanswered call asked up to three more times. It gives the main
  score, so the set does not measure which source was busy that minute.
- **An unanswered call** is one that failed, or that was never sent because its turn came too late. The rule is
  the application's own (`debate_core/application/skipped_queries.py`). An answer that is partial for another
  reason, such as one feed that failed, counts as an answer.
- **A later run fills what is still missing** in the sentences already saved, up to three more tries a call, with
  no model call, until the grading page is built. It adds answers, each with the time it came, and changes
  nothing else. The recorder and `build-page` print how many calls each source still misses.
- **A replay** hands the kept answers to the search's own dedupe and ranking, at the time the search was made.
  It asks nobody anything.

## How it is graded

The pool for a sentence has two rounds, never above 450 rows in all:

1. today's top 10, the first 5 in the sources' own order, the 5 that best match the sentence's own words, and
   each source's own first result;
2. the rest of today's top 20, cut from rank 20 upwards if there are too many.

A doubtful sentence starts with today's top 10. Its other rows are added if one of the ten gets a 2 or a 3.

The page shows a title, an outlet, a date and a passage, and never a rank or a source. It asks: "From what you
see here, would you open this to cut a card for this sentence?"

| Grade | Meaning |
|---|---|
| 3 | I'd open this first. It looks like it says just what the sentence says |
| 2 | I'd open it. It probably supports the sentence, or a good part of it |
| 1 | Right subject, but I don't expect a card for this sentence from it |
| 0 | No use for this sentence: another subject, or it argues the other side |

**The coach graded 450 of 526 rows:** 303 zeros, 103 ones, 39 twos and 5 threes. The page has no card type for
solvency, so the three sentences that are solvency are recorded as "None of these".

**What was made clear on 2027-01-01, after 210 rows were graded.** The words above didn't change:
- "Argues the other side" means that the article says the sentence is wrong, whichever team would read it.
- An article too old for the sentence isn't worth opening. The coach had graded such articles 0 from the start.

**A row takes about 23 seconds** to grade: round one's 390 rows took about 151 minutes.

## How it is scored

- **nDCG@10:** grades 0, 1, 2 and 3 are worth 0, 1, 3 and 7, over the best order of the sentence's graded rows.
- **Recall in the top 20:** the 2s and 3s in the top 20, over all the sentence's 2s and 3s.
- **A row nobody graded** is worth nothing and is counted, and the figure is then a lower bound.
- **A sentence with no 2 or 3** has nothing to find and gets neither figure.

**Recall flatters today's ranking.** The pool holds all of today's top 20 and only part of the other ways'.
**No later task may compare recall without grading its new rows first.**

**Only a large difference counts.** The score prints, beside each figure, the smallest difference that many
sentences can show. With 11 tuning sentences scored it is about 0.11 for nDCG@10 and 0.14 for recall; with five
held out, 0.21 and 0.26. One event's own figure can warn, but it can't decide.

## Using it in a later task

- **To score today's ranking:** `.venv/bin/python scripts/find_test_set.py score`. It needs the private folder,
  `~/.debate-intelligence/find-test-set/`, on the coach's Mac.
- **To have a new ranking's rows graded:** `build-page --add <file>`, with the file listing each new row as
  `{"number", "key"}`. The page then shows only added rows that nobody has graded.
- **To count how often the card type a find would read is the coach's** (`v1-e43-t09`): `count-card-types`. It prints
  counts alone and writes nothing. On 2027-01-02 it was the coach's in 8 of 20 sentences, and none of the coach's 6
  answers was read as one, so `find` still cuts untyped. That task's report has the counts and the operator's block.
- **Before any push** of a branch that touched the set: `check-private-words`, which must end in `CLEAN`.

## Scores

Today's ranking, 2027-01-01, on version 1 of the grades. `tests/evals/find_set/baseline.json` holds these figures with
the digests of the grades, the ranking and the searches.

**Tuning, 14 sentences:**

| Search | Event | Sentences scored | Nothing to find | nDCG@10 | Recall in the top 20 | Ungraded in the top 10, and in the top 20 |
|---|---|---|---|---|---|---|
| Completed | LD | 6 | 1 | 0.659 | 0.967 | 0, 15 |
| Completed | Policy | 4 | 3 | 0.413 | 0.750 | 0, 18 |
| Completed | **All** | 10 | 4 | 0.561 | 0.880 | 0, 33 |
| As it ran | LD | 6 | 1 | 0.573 | 0.717 | 2, 29 |
| As it ran | Policy | 4 | 3 | 0.396 | 0.750 | 0, 20 |
| As it ran | **All** | 10 | 4 | 0.502 | 0.730 | 2, 49 |

**Held out, 6 sentences.** Read once, for this baseline:

| Search | Event | Sentences scored | Nothing to find | nDCG@10 | Recall in the top 20 | Ungraded in the top 10, and in the top 20 |
|---|---|---|---|---|---|---|
| Completed | LD | 2 | 1 | 0.622 | 0.800 | 0, 11 |
| Completed | Policy | 1 | 2 | 0.589 | 1.000 | 0, 4 |
| Completed | **All** | 3 | 3 | 0.611 | 0.867 | 0, 15 |
| As it ran | LD | 2 | 1 | 0.644 | 0.900 | 0, 16 |
| As it ran | Policy | 1 | 2 | 0.589 | 1.000 | 0, 4 |
| As it ran | **All** | 3 | 3 | 0.625 | 0.933 | 0, 20 |

- **The figure to beat is 0.561:** nDCG@10 on the tuning sentences' completed search. Every row in it is graded. Ten
  sentences can show a difference of about 0.12 and no smaller.
- **Every recall here is uncertain.** Some rows at places 11 to 20 were left ungraded, to keep the grading within 450,
  and an ungraded row counts as worth nothing.
- **"Nothing to find" is about the search, not the sentence.** None of the articles graded for it got a 2 or a 3. Good
  evidence may still exist that the search didn't bring.
- **The held-out part scored only three sentences,** so it can show a difference of 0.42 and no smaller. It can warn of
  a collapse, and decide nothing else.
- **The calls that failed on the day** cost about 0.06 on the tuning part (0.502 against 0.561). That is less than the
  set can show.
