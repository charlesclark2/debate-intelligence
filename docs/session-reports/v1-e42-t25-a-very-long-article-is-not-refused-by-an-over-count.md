# Session report: v1-e42-t25-a-very-long-article-is-not-refused-by-an-over-count

| | |
|---|---|
| Task | `v1-e42-t25-a-very-long-article-is-not-refused-by-an-over-count` — A very long article is not refused by an over-count |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t25-a-very-long-article-is-not-refused-by-an-over-count.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t25-a-very-long-article-is-not-refused-by-an-over-count.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t25-a-very-long-article-is-not-refused-by-an-over-count` |
| Session status | PARTIAL: stage 1, the proposal, is done. Stage 2 waits for the PM's ruling |

## Summary

**Stage 1 is done and stops here for the PM's ruling. No product code has changed.**

- **The figure.** For the four calls the cut worker makes about an article, count 6,000 tokens for the prompt's wording and the
  schema, plus 0.35 tokens a byte for `card.select` and its repair, or 0.65 for `card.markup` and its repair. Every saved
  call's real count is at most 67% of that.
- **What it fixes.** `pf-014`'s repair needs $0.608 where it needed $0.863. The repair on the article of about 204,000
  characters needs $0.715 where it needed $1.12. All 40 golden cards fit.
- **How often a card is lost for this.** Of the 43 real articles, 42 fit from a sentence and 43 from a link, repair included. Today it is
  36 and 39.
- **What it costs.** This bound can be passed, so `ac4` can't hold as it is written. No saved text comes near passing $0.75. Question 5
  asks for the ruling.

The nine questions are [at the end of the proposal](#questions-for-the-pm).

## Stage 1: the proposal

"Bytes" are the guard's own: the request's variables as compact JSON. Dollars are Sonnet 4.6's prices, $3 a million tokens in and $15 out.

**The web runs one set of routes.** `config/cut_worker.toml` names prod's routing file for dev and prod alike. So a web cut in either
environment uses `card.select` 1.1.0 and `card.markup` 2.0.0 on Sonnet 4.6. Dev's Sonnet 5.5 and 5.6 routes are the command line's alone.

### 1. Real tokens against the guard's bytes

**Where the counts come from.** Each saved call holds the input tokens the provider reported with its answer (Bedrock's or Anthropic's own
`usage`). That is what is billed, so it already includes the wording, the system prompt and the schema. No call uses prompt caching.
There are 4,825 saved card calls under `~/.debate-intelligence`, 2,174 of them distinct. A script read them and printed counts only. For
`pf-014` nothing but its counts was looked at.

**The four calls a web cut makes, all on Sonnet 4.6:**

| Call | Saved | Distinct | Longest, bytes | Fixed part, tokens | Highest tokens a byte after the fixed part |
|---|---|---|---|---|---|
| `card.select` 1.1.0 | 485 | 97 | 212,266 | 2,172 | 0.259 |
| Its repair | 66 | 23 | 167,848 | 1,269 | 0.257 |
| `card.markup` 2.0.0 | 473 | 223 | 27,698 | 2,018 | 0.516 |
| Its repair | 44 | 37 | 34,764 | about 0 | 0.510 |

- The fixed part is where a straight line through the calls meets zero bytes.
- The last column is over the longer requests (20,000 bytes for a selection, 5,000 for a markup) whose text passes
  [the test in part 3](#3-the-figure-and-which-text-it-is-for).
- `card.markup` costs twice as much a byte because every word carries its number.

**How it changes with length.** Highest real tokens for each byte, with nothing taken off:

| Bytes | `card.select` | Its repair | `card.markup` | Its repair |
|---|---|---|---|---|
| Under 3,000 | 1.39 | none | 2.64 | none |
| 3,000 to 10,000 | 1.01 | none | 1.16 | 0.45 |
| 10,000 to 20,000 | 0.48 | 0.37 | 0.69 | 0.48 |
| 20,000 to 40,000 | 0.35 | 0.32 | 0.58 | 0.49 |
| 40,000 to 80,000 | 0.30 | 0.28 | none | none |
| 80,000 to 120,000 | 0.39 | 0.28 | none | none |
| Over 120,000 | 0.26 | 0.26 | none | none |

It falls with length, because the fixed part is spread over more text. The one exception, 0.39, is a real article of 113,757 bytes whose
words run together with no spaces between them.

**Too few to measure, so they stay at one token a byte:**

| Call | Saved |
|---|---|
| `card.mark_again` 1.0.0, Sonnet 4.6 (the web asks it too) | 9, of 4 distinct requests |
| `card.select_again` 1.0.0, Sonnet 4.6 | 11, of 9 distinct |
| Repair of `card.select`, Sonnet 5.5 | 1 |
| Repair of `card.markup`, Sonnet 5.5 | 10, over three versions |
| Any repair, Sonnet 5.6 | 0 |

Every other model and version is in [the full table](#every-model-and-version).

### 2. The wording, the system prompt and the schema

**A rate on its own does not cover them on a short request, so the bound adds them as 6,000 tokens.** That is 2.8 times prod's highest
fixed part (2,172), and it costs $0.018.

**Today's bound misses them too.** On 103 of the 380 distinct requests behind the four calls, the real count is above one token a byte, by
up to 1,520 tokens (half a cent). The spec says one token a byte was high enough to cover them. On short requests it was not.

With the 6,000 added, the real count as a share of the new bound is highest here:

| Bytes | `card.select` | Its repair | `card.markup` | Its repair |
|---|---|---|---|---|
| Under 3,000 | 44% | none | 43% | none |
| 3,000 to 10,000 | 49% | none | 56% | 32% |
| 10,000 to 20,000 | 53% | 42% | 63% | 47% |
| 20,000 to 40,000 | 58% | 50% | 67% | 58% |
| 40,000 to 80,000 | 64% | 54% | none | none |
| 80,000 to 120,000 | 64% | 59% | none | none |
| Over 120,000 | 65% | 61% | none | none |

### 3. The figure, and which text it is for

**The bound, in tokens:** 6,000, plus the rate for each byte of text like what was measured, plus one for each other byte.

| Call, on Sonnet 4.6 | Rate | Over the highest seen |
|---|---|---|
| `card.select` 1.1.0 and its repair | 0.35 | 35% |
| `card.markup` 2.0.0 and its repair | 0.65 | 26% |

The selection's rate has a ceiling as well as a floor: above about 0.39, the 204,000-character article's repair stops fitting.

**The text is judged in pieces of about 2,000 characters,** so one table or list of links does not decide for a whole article. Labels such as
`[P3]` and the markup's word numbers are set aside first. A piece gets the rate only if all of these hold:

- At least 20% of its words are among 51 very common English words, such as "the", "of" and "that".
- At least 65% of its characters are plain English letters.
- At least 12% are spaces.
- At most 3% are outside plain ASCII.

**Any unbroken run of more than 30 characters,** such as a link, counts one token a byte wherever it stands. So does anything that isn't a
text value, and any piece that fails a line above.

**Tried on made-up text, 8,000 characters of each:** English prose got the rate for all of it. Spanish, German, French, Dutch, Chinese,
Russian, a table of numbers, links, a reference list, words run together and random letters got it for none.

**Tried on the saved articles:** 92% of the bytes behind `card.select` 1.1.0 get the rate. For the 204,000-character article it is all but
115 bytes, for `pf-014` all but 5,411. The run-together article gets it for 13%.

**Its limit:** a piece that is about half English and half another language can still get the rate. No saved call shows what such text
costs. The 35% margin is what covers it.

### 4. If a call goes above the bound

**By how much a cut could pass $0.75:**

| | The 204,000-character article's repair | The longest first call the bound would allow (463,000 bytes, a link) |
|---|---|---|
| At the highest rate measured | $0.40, no pass | $0.38, no pass |
| At the densest text ever saved, the run-together article's | $0.48, no pass | $0.55, no pass |
| Every byte a token, longest saved answer | $0.91, over by $0.16 | $1.42, over by $0.67 |
| Every byte a token, and all 16,384 tokens of answer | $1.15, over by $0.40 | $1.65, over by $0.90 |

- **To pass $0.75 with the longest saved answer,** the text would need 0.79 tokens a byte in the first column and 0.53 in the second. The
  densest saved text has 0.39.
- **The answer allowance is the cushion.** The guard sets aside $0.246 for an answer, and the longest saved selection cost $0.010.

**What the guard does next.** It reads what the job has really spent, so it refuses every later call and the job ends `LIMIT_REACHED`. The
worker makes one call at a time, so at most one call in a job can pass the bound.

**Whether the limits still hold:**

| Limit | With a bound that can be passed |
|---|---|
| A cut's $0.75 | Can be passed once, by the amounts above |
| The account's $1.50 a day | A cut starts only with a whole $0.75 left, and one runs at a time. So the day can end over by one call's excess, and no new cut starts |
| The team's day and month | The same, for each cut running at that moment: at most four |
| What is counted | The whole real cost, over $0.75 too. The settlement adds the excess to all three tallies |
| A cut of unknown cost | Keeps $0.75, as today. If its unseen call had passed the bound, the tallies would be short by the excess |

**So `ac4` can't be met as written.** It says that a call past its bound can't take an account or the team past its limit. A bound that can't
be passed is today's, and today's refuses this article. Question 5 has the wording I recommend.

### 5. The sums again

The method is v1-e42-t11's: the search at $0.0486, each first answer at its saved cost, a repair with ten long problems for every call, and
an unsaved repair at the highest measured cost. With today's bound it gives v1-e42-t11's own $0.712 and $0.814 again, and its $0.863 to a tenth of a cent. On
the 43 articles it gives v1-e09-t86's 8, 4, 2 and 1.

| What the guard needs, from a sentence | Today | Proposed |
|---|---|---|
| `pf-014`, first selection | $0.712 | $0.469 |
| `pf-014`, its repair | **$0.863** | $0.608 |
| `pf-014`, then the markup | $0.558 | $0.570 |
| `pf-014`, then the markup's repair | $0.616 | $0.623 |
| The 204,000-character article (212,266 bytes), first selection | **$0.931** | $0.535 |
| The same article, its repair | **$1.123** | $0.715 |

From a link, each is $0.049 less: $0.559 for `pf-014`'s repair and $0.666 for the long article's.

- **Golden cards that still don't fit: none of the 40,** from a sentence or a link, with every call repaired. The highest need is $0.623.
  If `card.mark_again` is asked after all that, it needs $0.678 at one token a byte. If it were ever refused, the first card would still be given.
- **The new lengths.** In ordinary English, a selection and its repair fit up to about 217,000 bytes from a sentence and 243,000 from a
  link. The first call alone fits up to about 416,000 and 463,000.

**The 43 real articles:**

| | Sentence, today | Sentence, proposed | Link, today | Link, proposed |
|---|---|---|---|---|
| The first selection fits | 41 | 43 | 42 | 43 |
| Its repair fits too | 36 | **42** | 39 | **43** |

The one left is the run-together article, whose repair needs $0.787 from a sentence. **By the same kind of estimate as the PM's, no card about
once in 100 cuts from a sentence or less, and none seen from a link.** The counts are small and mostly framework arguments.

**One thing the earlier sums missed: a very long cut.** The markup's request grows with the cut, about 10 bytes a word. Of the 50 saved
selections, 5 make cuts of 7,800 to 11,900 words, or requests of about 78,000 to 119,000 bytes. Today the longest is refused at its markup
($0.765, from a sentence). The proposed rate lets it through ($0.659), though not a repair of it. After a repaired selection on the 204,000-character article,
a cut of about 4,800 words still fits. No saved markup is longer than 27,698 bytes, so these long ones rest on the rate staying level.

### 6. What else the bound reaches

`RoutePricing` prices every guarded call. With the figure listed for prod's two versions on Sonnet 4.6 only:

| Where | What changes |
|---|---|
| The cut worker, dev and prod | The four calls above |
| The command line on prod's routes: `cut`, `find`, `search --auto-cut` | The same four calls. `--max-cost` and prod's $7 a day refuse fewer long articles |
| The command line on dev's routes | Nothing: Sonnet 5.5 and 5.6 are not listed |
| Evals: `run_card_span_eval.py` | A recording of these versions stops later under the same `--max-cost`. Replays are not guarded, so no report changes |
| Landscape, search and cite prompts, `run_cite_eval.py`, embeddings, rerank | Nothing, to the cent |

A short request's bound goes up, by at most $0.018. The refusal message shows the new figure.

**I recommend it applies there too.** It is the same call to the same model, and most of the measured calls came from the command line and
the evals. A bound for the web alone would be a second rule to keep true.

### 7. The day's cut, before stage 2

- **Whose cut.** `settlement_of` knows the account's role. The spec says a student's cut. The coach's own cut would come back too unless the
  rule asks for the role (question 8).
- **What then limits a day.** Only the dollars and the six requests an hour. At $0.16 a cut (`pf-014`'s first selection), an account is
  stopped after 5. If only the sentence was read (about $0.003), the six an hour are the limit. No cost takes the account past
  $1.50, except by the excess in part 4.
- **A cut stopped at its limit after a card with a gap in its cite** ends `DONE`, with that card (question 9).

### Every model and version

"Highest after the fixed part" is over the longer requests that pass the test, with their number in brackets.

| Model | Call | Saved | Distinct | Longest, bytes | Highest tokens a byte, and where | Fixed part | Highest after it |
|---|---|---|---|---|---|---|---|
| Haiku 4.5 | Repair of `card.select` 1.0.0 | 8 | 8 | 146,703 | 0.42 at 9,696 | too few | too few |
| Haiku 4.5 | `card.markup` 1.0.0 | 29 | 29 | 2,551 | 3.20 at 560 | too few | too few |
| Haiku 4.5 | `card.select` 1.0.0 | 30 | 30 | 139,087 | 1.22 at 2,082 | 1,783 | 0.246 (8) |
| Sonnet 4.6 | Repair of `card.markup` 1.0.0 | 5 | 5 | 8,795 | 0.47 at 6,308 | too few | too few |
| Sonnet 4.6 | Repair of `card.markup` 1.1.0 | 140 | 124 | 25,576 | 0.43 at 7,278 | 1,568 | 0.228 (124) |
| Sonnet 4.6 | Repair of `card.markup` 1.2.0 | 6 | 6 | 12,256 | 0.40 at 8,183 | too few | too few |
| Sonnet 4.6 | Repair of `card.markup` 2.0.0 | 44 | 37 | 34,764 | 0.49 at 34,764 | -534 | 0.510 (37) |
| Sonnet 4.6 | Repair of `card.markup` 2.1.0 | 8 | 8 | 15,167 | 0.45 at 14,833 | too few | too few |
| Sonnet 4.6 | Repair of `card.markup` 2.2.0 | 2 | 2 | 15,283 | 0.45 at 13,921 | too few | too few |
| Sonnet 4.6 | Repair of `card.select_again` 1.0.0 | 3 | 3 | 146,288 | 0.27 at 104,401 | too few | too few |
| Sonnet 4.6 | Repair of `card.select` 1.0.0 | 9 | 8 | 84,110 | 0.33 at 18,783 | too few | too few |
| Sonnet 4.6 | Repair of `card.select` 1.1.0 | 66 | 23 | 167,848 | 0.37 at 12,139 | 1,269 | 0.257 (16) |
| Sonnet 4.6 | Repair of `card.select` 1.1.1 | 6 | 6 | 148,687 | 0.32 at 18,862 | too few | too few |
| Sonnet 4.6 | Repair of `card.select` 1.2.0 | 3 | 3 | 32,009 | 0.32 at 17,951 | too few | too few |
| Sonnet 4.6 | Repair of `card.select` 1.4.0 | 27 | 15 | 59,407 | 0.35 at 14,685 | 2,159 | 0.222 (8) |
| Sonnet 4.6 | `card.mark_again` 1.0.0 | 9 | 4 | 5,878 | 0.61 at 4,428 | too few | too few |
| Sonnet 4.6 | `card.markup` 1.0.0 | 40 | 40 | 4,745 | 2.42 at 755 | too few | too few |
| Sonnet 4.6 | `card.markup` 1.1.0 | 690 | 578 | 19,177 | 2.55 at 793 | 1,889 | 0.232 (23) |
| Sonnet 4.6 | `card.markup` 1.2.0 | 20 | 20 | 5,664 | 2.06 at 1,058 | too few | too few |
| Sonnet 4.6 | `card.markup` 2.0.0 | 473 | 223 | 27,698 | 2.64 at 926 | 2,018 | 0.516 (96) |
| Sonnet 4.6 | `card.markup` 2.1.0 | 17 | 17 | 7,482 | 1.88 at 1,596 | 2,208 | 0.521 (6) |
| Sonnet 4.6 | `card.markup` 2.2.0 | 60 | 60 | 8,461 | 2.22 at 1,345 | 2,248 | 0.520 (17) |
| Sonnet 4.6 | `card.select_again` 1.0.0 | 11 | 9 | 140,312 | 0.30 at 26,233 | too few | too few |
| Sonnet 4.6 | `card.select` 1.0.0 | 40 | 30 | 139,087 | 1.22 at 2,082 | 1,784 | 0.246 (8) |
| Sonnet 4.6 | `card.select` 1.1.0 | 485 | 97 | 212,266 | 1.39 at 2,082 | 2,172 | 0.259 (29) |
| Sonnet 4.6 | `card.select` 1.1.1 | 30 | 30 | 139,087 | 1.44 at 2,082 | 2,324 | 0.243 (8) |
| Sonnet 4.6 | `card.select` 1.2.0 | 20 | 20 | 48,327 | 1.45 at 2,082 | 2,701 | 0.227 (5) |
| Sonnet 4.6 | `card.select` 1.4.0 | 60 | 20 | 48,349 | 1.58 at 2,104 | 2,948 | 0.226 (5) |
| Sonnet 5.5 | Repair of `card.markup` 1.3.0 | 4 | 4 | 10,427 | 0.49 at 8,090 | too few | too few |
| Sonnet 5.5 | Repair of `card.markup` 2.2.0 | 5 | 5 | 15,296 | 0.51 at 15,296 | too few | too few |
| Sonnet 5.5 | Repair of `card.markup` 2.3.0 | 1 | 1 | 13,174 | 0.51 at 13,174 | too few | too few |
| Sonnet 5.5 | Repair of `card.select` 1.2.0 | 1 | 1 | 86,299 | 0.35 at 86,299 | too few | too few |
| Sonnet 5.5 | `card.markup` 1.1.0 | 50 | 50 | 4,287 | 2.85 at 802 | too few | too few |
| Sonnet 5.5 | `card.markup` 1.3.0 | 49 | 49 | 6,473 | 2.80 at 847 | too few | too few |
| Sonnet 5.5 | `card.markup` 2.2.0 | 60 | 60 | 8,461 | 2.55 at 1,345 | 2,630 | 0.582 (17) |
| Sonnet 5.5 | `card.markup` 2.3.0 | 81 | 80 | 8,461 | 2.81 at 1,211 | 2,744 | 0.582 (23) |
| Sonnet 5.5 | `card.select` 1.1.0 | 130 | 30 | 139,087 | 1.74 at 2,082 | 2,582 | 0.354 (8) |
| Sonnet 5.5 | `card.select` 1.2.0 | 210 | 30 | 139,087 | 1.82 at 2,082 | 2,750 | 0.354 (8) |
| Sonnet 5.5 | `card.select` 1.3.0 | 60 | 30 | 139,087 | 1.94 at 2,082 | 2,991 | 0.354 (8) |
| Sonnet 5.5 | `card.select` 1.4.0 | 1262 | 49 | 139,112 | 1.99 at 2,104 | 3,112 | 0.353 (12) |
| Sonnet 5.5 | `card.select` 1.5.0 | 18 | 6 | 120,508 | 0.41 at 59,364 | too few | too few |
| Sonnet 5.5 | `card.select` 1.6.0 | 3 | 1 | 27,317 | 0.44 at 27,317 | too few | too few |
| Sonnet 5.5 | `card.select` 1.7.0 | 60 | 20 | 48,349 | 2.52 at 2,104 | 4,727 | 0.328 (5) |
| Sonnet 5.5 | `card.select` 1.8.0 | 60 | 20 | 48,349 | 2.53 at 2,104 | 4,747 | 0.328 (5) |
| Sonnet 5.5 | `card.select` 1.9.0 | 78 | 26 | 48,417 | 2.04 at 2,104 | 3,715 | 0.330 (5) |
| Sonnet 5.6 | `card.markup` 2.2.0 | 171 | 117 | 15,876 | 2.80 at 1,211 | 2,769 | 0.578 (33) |
| Sonnet 5.6 | `card.markup` 2.3.0 | 81 | 80 | 8,461 | 2.90 at 1,211 | 2,852 | 0.582 (23) |
| Sonnet 5.6 | `card.select` 1.2.0 | 50 | 30 | 139,087 | 1.89 at 2,082 | 2,891 | 0.354 (8) |
| Sonnet 5.6 | `card.select` 1.4.0 | 50 | 30 | 139,112 | 2.06 at 2,104 | 3,216 | 0.354 (8) |

### Questions for the PM

1. **The figure.** 6,000 tokens, plus 0.35 a byte for `card.select` 1.1.0 and its repair, and 0.65 for `card.markup` 2.0.0 and its repair,
   on Sonnet 4.6? *Recommended: yes.*
2. **Which text gets it.** The test in part 3, piece by piece, with one token a byte for whatever fails it? *Recommended: yes.*
3. **Which calls.** Only those four? `card.mark_again` is not in the spec's list, and has 4 distinct requests. The versions on Sonnet 5.5 and
   5.6 have almost no saved repairs. *Recommended: only those four, with a test that fails when the web worker's versions or model move to one
   that isn't listed.* The web can't move to a newer model without that measurement, or long articles are refused again.
4. **Longer than anything measured.** Does the rate apply past 212,266 bytes for a selection and 27,698 for a markup? *Recommended: yes,* because
   the rate falls or stays level with length. The markup is the less certain of the two.
5. **`ac4`.** Accept that one call can take a cut, and so an account's or the team's day or month, over by its excess? *Recommended: yes, with
   `ac4` amended to:* "a call that goes past its bound is the last of its job, its whole cost is counted, and no new cut starts once a limit
   has no room for $0.75, by test."
6. **A warning when a bound is passed.** One log line with the call's bound and its real tokens, and no text? *Recommended: yes.* Otherwise
   nobody would learn that the figure is wrong.
7. **The command line and the evals.** Does the bound apply there? *Recommended: yes.*
8. **The coach's own cut.** Does its count come back too when it reaches its limit? *Recommended: yes, for every account, with the spec
   amended.* The coach can't know an article's length either. The joined card's rule left the coach out because the coach can save that card.
9. **Stopped at the limit, but with a card.** Does a cut that gives a card with a gap in its cite still count? *Recommended: yes, it counts,*
   because the person has a card. A line in `spending.py` says such a stop counts as it would with no card, so stage 2 would correct it.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `measured-input-bound` | Not started | It waits for the ruling on the figure |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the PM has ruled on the figure, its margin and which text keeps one token a byte | NOT RUN | The proposal is above. The ruling is the PM's |
| ac2: `pf-014`'s repair and a 204,000-character article fit $0.75, by test | NOT RUN | Stage 2. The sums say $0.608 and $0.715 |
| ac3: no saved card call is above its new bound, and everything else keeps today's | NOT RUN | Stage 2. On the saved calls the highest is 67% of the bound |
| ac4: the limits are unchanged, and a call past its bound can't pass an account's or the team's | NOT RUN | It can't hold as written: question 5 |
| ac5: the day's count comes back once, and the page has the approved words | NOT RUN | Stage 2 |
| Node: `pytest … -k "cut or pricing"` | NOT RUN | No code has changed |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

This report only.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

- **One token a byte did not cover the prompt's wording on short requests.** The spec says it was high enough. See part 2.
- **`ac4` can't hold with any bound that can be passed.** See part 4 and question 5.
- **The spec leaves out `card.mark_again`,** which the web worker has asked since `v1-e09-t68`. See question 3.

## Decisions and assumptions

- **The measuring scripts are not committed.** They ran once, read-only, on saved calls outside the repository. The tables hold what they found.

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

- **A sentence's cut ends at the first article the guard refuses,** and doesn't try the next one, which may be shorter
  (`BatchCutService`, as designed for `--max-cost`). With the proposed bound this should be rare.
- **An article whose words run together** is hard to cut as well as dear to send. Reading its spaces back is the extractor's work.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
