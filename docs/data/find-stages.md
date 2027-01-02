<!-- docs-index: Where finds end, what each part takes and costs, measured once on the find test set's sentences (counts only) -->
# Where finds end

One run of `find` over 20 of the 20 sentences of the [find test set](find-test-set.md) (`v1-e43-t02`). `scripts/run_find_test_set.py write-page` wrote this page from the run's counts.

## How it was run

- **When:** 2027-01-02 (UTC), at commit `d65bdbd3a8309461af8b1316a95a2eed6b89eac2`.
- **What was searched:** nothing. Each find started from the sentence's saved search, in its completed version, in today's ranking.
- **When a find stopped:** at 1 verified card, 10 articles asked for (refused ones count) or 3 articles cut, as the web's cut does. The web's clock and its money limit for a job were not used.
- **Already in:** v1-e43-t12, v1-e43-t13, v1-e04-t12, v1-e09-t103. The second part of v1-e09-t21 was in.
- **Settings:** card.mark_again: 1.0.0; card.markup: 2.2.0; card.markup, whole sentences: yes; card.select: 1.2.0; card.select (typed): 1.4.0; card.select_again: not set; cite.choose: 1.1.0; providers: anthropic_api, bedrock.
- **Prompts, and in how many finds:** card.markup@2.2.0 (12), card.select@1.2.0 (20), cite.choose@1.1.0 (12), model.repair@1.0.0 (4).
- **Models, and in how many finds:** anthropic.claude-haiku-4-5-20251001-v1:0 (12), claude-sonnet-5-5 (20), claude-sonnet-5-6 (12).
- **It cost $1.81** in all, finds that were cut again included. A call whose price never came counts as the most it could cost.
- Held-out sentences are in the totals of their event and are shown nowhere else.

## Where the articles ended

A share is of the articles tried.

| Articles | All (20 finds) | LD (10 finds) | POLICY (10 finds) |
|---|---|---|---|
| Found | 400 | 200 | 200 |
| **Tried** | 82 | 41 | 41 |
| Not reached | 318 | 159 | 159 |
| Known to be closed, so not asked for | 0 (0%) | 0 (0%) | 0 (0%) |
| Behind a paywall | 0 (0%) | 0 (0%) | 0 (0%) |
| The site refused the tool | 23 (28%) | 14 (34%) | 9 (22%) |
| The site's robots rules forbid it | 8 (10%) | 2 (5%) | 6 (15%) |
| No page there | 0 (0%) | 0 (0%) | 0 (0%) |
| A kind of file the tool doesn't read | 0 (0%) | 0 (0%) | 0 (0%) |
| No usable answer | 1 (1%) | 0 (0%) | 1 (2%) |
| Too little text on the page | 4 (5%) | 1 (2%) | 3 (7%) |
| The page only shows the article as a PDF | 0 (0%) | 0 (0%) | 0 (0%) |
| A PDF refused as unreadable | 0 (0%) | 0 (0%) | 0 (0%) |
| A page whose markup was refused | 0 (0%) | 0 (0%) | 0 (0%) |
| Whole articles opened | 29 (35%) | 12 (29%) | 17 (41%) |
| Short pages read | 17 (21%) | 12 (29%) | 5 (12%) |
| Read the second way | 1 (1%) | 1 (2%) | 0 (0%) |

Of the pages that were read, whole articles + short pages:

| Pages read | All (20 finds) | LD (10 finds) | POLICY (10 finds) |
|---|---|---|---|
| Doesn't support the sentence | 19 + 15 (41%) | 8 + 11 (46%) | 11 + 4 (37%) |
| A model call failed, no card | 0 + 0 (0%) | 0 + 0 (0%) | 0 + 0 (0%) |
| No money left for its call | 0 + 0 (0%) | 0 + 0 (0%) | 0 + 0 (0%) |
| Out of time | 0 + 0 (0%) | 0 + 0 (0%) | 0 + 0 (0%) |
| Another failure, no card | 0 + 0 (0%) | 0 + 0 (0%) | 0 + 0 (0%) |
| Card with only its cite not confirmed | 2 + 1 (4%) | 0 + 1 (2%) | 2 + 0 (5%) |
| Card not verified | 0 + 0 (0%) | 0 + 0 (0%) | 0 + 0 (0%) |
| Card verified | 8 + 1 (11%) | 4 + 0 (10%) | 4 + 1 (12%) |

No usable answer, by reason: `empty` 1.

**Sentences with nothing to find:** 6 of 7 finds ended with no verified card.

## Seconds

The middle find, and the slowest tenth: nine finds in ten took that or less.

**The reading's and the searching's seconds come from the saved recording, not from this run.** The reading's are its model calls' own, and are not split by event. The searching's are the slowest source's, which is close to the whole search. They are in no total here.

| Seconds | All (20 finds) | LD (10 finds) | POLICY (10 finds) |
|---|---|---|---|
| **This run, from ranking to files** | 38.3, 60.2 | 38.3, 56.6 | 39.8, 64.9 |
| Reading the sentence (recording) | 2.1, 2.2 | not split | not split |
| Searching (recording) | 12.1, 13.4 | 11.9, 13.0 | 12.4, 13.7 |
| Opening articles | 21.0, 31.0 | 21.9, 26.4 | 19.7, 31.4 |
| Choosing the passage | 11.9, 18.7 | 12.8, 18.7 | 11.8, 14.8 |
| Underlining | 8.6, 12.6 | 3.6, 12.6 | 9.7, 12.4 |
| The cite | 2.4, 4.9 | 0.9, 3.3 | 3.3, 5.0 |
| Checking the card | 0.0, 0.2 | 0.0, 0.2 | 0.0, 0.2 |
| Writing the files | 0.0, 0.0 | 0.0, 0.0 | 0.0, 0.0 |
| Everything else | 0.1, 0.1 | 0.1, 0.1 | 0.1, 0.1 |

## Dollars

All finds together, and the middle find. The reading's dollars are the recording's.

| Dollars | All (20 finds) | LD (10 finds) | POLICY (10 finds) |
|---|---|---|---|
| **This run** | $1.8129, $0.0801 | $0.8559, $0.0790 | $0.9570, $0.0898 |
| Reading the sentence (recording) | $0.0780, $0.0039 | not split | not split |
| Opening articles | $0.0000, $0.0000 | $0.0000, $0.0000 | $0.0000, $0.0000 |
| Choosing the passage | $1.2315, $0.0650 | $0.5797, $0.0613 | $0.6518, $0.0650 |
| Underlining | $0.5099, $0.0201 | $0.2517, $0.0090 | $0.2582, $0.0229 |
| The cite | $0.0715, $0.0039 | $0.0245, $0.0017 | $0.0469, $0.0043 |
| Checking the card | $0.0000, $0.0000 | $0.0000, $0.0000 | $0.0000, $0.0000 |
| Writing the files | $0.0000, $0.0000 | $0.0000, $0.0000 | $0.0000, $0.0000 |
| Everything else | $0.0000, $0.0000 | $0.0000, $0.0000 | $0.0000, $0.0000 |
| **For each verified card** | $0.2014 | $0.2140 | $0.1914 |

## The hand check

The coach opened each of the 22 pages the run classed as closed, once, in a private window, and said whether the whole article can be read there without paying or signing in. **A class is wrong where it can.**

| Class | Pages | Yes | No | The page is gone | Class wrong |
|---|---|---|---|---|---|
| PAYWALLED | 0 | 0 | 0 | 0 | 0 |
| BLOCKED | 22 | 6 | 16 | 0 | 6 |

A page given both classes, by two finds, is in both rows.

**Added by the PM, 2027-01-02:** one of the 16 No answers is a page whose article is free to read as a PDF, one more click away. Counted as a
Yes, 7 of the 22 classes are wrong.
