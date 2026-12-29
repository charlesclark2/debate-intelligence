# Session report: v1-e43-t01-a-test-set-of-real-finds

| | |
|---|---|
| Task | `v1-e43-t01-a-test-set-of-real-finds` — A test set of real finds says how well a sentence finds its articles |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t01-a-test-set-of-real-finds.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t01-a-test-set-of-real-finds.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t01-a-test-set-of-real-finds` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This session stops at a proposal, as the spec asks. No code was written, and nothing was searched, recorded or
sent to a model. I measured on searches already saved on this Mac, read only, and give counts and ids alone.

**What I propose:**
- One script reads and searches the 20 sentences as `find` does, without cutting, and saves everything the
  sources answered. It takes about 10 to 15 minutes and at most $0.25.
- The coach grades about 430 rows on a local page, about 85 minutes in two rounds. The first round, about an
  hour, is enough for nDCG@10.
- The split rule and its order are written below, before the doubtful numbers are known to me.

**Look at these four first:**
1. **`find` can't search a PF sentence today.** It needs a topic, and no PF topic exists
   ([question 2](#questions-for-the-pm)).
2. **Every one of the five finds saved on this Mac was incomplete.** Semantic Scholar failed 12 of 20 calls and
   Crossref 11 of 20. I propose asking the failed calls again ([the search](#2-the-search)).
3. **The set can show a difference of about 0.12 in nDCG@10, not 0.05.** v1-e43-t06's rule of +0.05 would pass
   a ranking that is no better about 1 time in 6 ([the score](#5-the-score)).
4. **One extra question per sentence now, the card's type, saves v1-e43-t09 a sitting of its own.** That task's
   target of 17 of 20 also looks out of reach on PF ([the later tasks](#6-the-later-tasks)).

## What I measured on

The dev store holds 31 searches with their sources' full answers. Five of them are real `find` searches: 4
queries each, up to 20 results per query and source, 6 sources. The proposal's figures come from these five:
`01M9VT6BNQECJV7V30GSK9XZKW`, `01MA376WSCZXV4D8NXXJNBS8YY`, `01MAGZ2MWQKVG7PJ556CHGX79X`,
`01MAGZ3JVEEECFR95DGY7SERFX` and `01MAGZ4J31W5H0EHJBNSBC4MCS`.

- **A replay works.** I rebuilt all five from the store with today's code. All 100 stored scores came out the
  same, and a second replay gave the same order. It took about 0.05 seconds a search, with no network.
- **They hold 726 different articles**, 108 to 164 a search.
- **Five searches are few.** Their topics may not be like the coach's 20 sentences, so the row counts below are
  estimates.

## The proposal

### 1. The split

**Held out: two sentences from each event, six in all. Tuning: 8 LD, 3 Policy and 3 PF.** Two from each event
means no held-out event rests on one sentence.

**The rule needs no choice by anyone.** Each sentence's place is the SHA-256 of the text
`v1-e43-t01 find set split, sentence N`, smallest first. That gives these orders:

| Event | Order |
|---|---|
| LD | 3, 8, 2, 5, 9, 7, 6, 4, 1, 10 |
| Policy | 12, 14, 13, 15, 11 |
| PF | 20, 16, 19, 18, 17 |
| All 20 | 12, 20, 3, 8, 2, 5, 9, 14, 13, 15, 7, 6, 4, 1, 16, 10, 19, 11, 18, 17 |

1. The first doubtful sentence in the order of all 20 is held out.
2. Each event is then filled up to two held-out sentences with its first sentences that are not doubtful.
3. The rest are for tuning, with every other doubtful sentence.

So the held-out part has exactly one doubtful sentence and five others. With 5 doubtful sentences, tuning has 4
and ten others. If an event has too few sentences that are not doubtful, the rule stops and comes back to the PM.

**What is committed, and when.** Once the PM sends the doubtful numbers, `tests/evals/find_set/split.json` is
committed before the search is run. It holds each sentence's number, event, part, doubtful mark and digest. The
digest mixes in a random value kept in the private folder, so nobody can test a guessed sentence against it.
The score command reads the split from the last commit and refuses a changed copy.

### 2. The search

**No command today does this job.**

| Command today | Why it does not serve |
|---|---|
| `debate-research find "<sentence>" --topic <topic>` | It asks the right queries, then always opens pages and cuts. It has no way to stop after the search |
| `debate-research search "<sentence>" --topic <topic> --save <file>` | It asks the sentence as one query, where `find` asks 2 to 4 written by the model. The saved file has no snippets, so a ranking can't be replayed from it |

**I propose a script, `scripts/record_find_searches.py`,** which the operator runs once for all 20. It uses the
parts `find` uses: the same reading of the sentence, the same search and the same dev settings. For one sentence:

`.venv/bin/python scripts/record_find_searches.py --set ~/.debate-intelligence/find-test-set --only 7 --max-cost 0.25`

Without `--only` it does every sentence that is not saved yet, so a stopped run carries on. It refuses to write
inside a git folder.

**The sources in dev today:**

| Source | Asked for | Cost and limit | In the five saved finds (calls that failed) |
|---|---|---|---|
| OpenAlex | every topic | free; about 1,000 searches a day with a key, 100 without | 0 of 20 |
| Crossref | every topic | free; 3 a second with a contact email, 1 without | **11 of 20** |
| Semantic Scholar | every topic, with a key | free; 1 a second | **12 of 20** |
| News feeds (rss) | every topic | free | 0 of 20, but no result either |
| Google News | every topic, dev only | free, no key | 1 of 20 |
| GovInfo | the NHI and military AI topics | free; 1,000 an hour with a key | 0 of 20 |
| Federal Register | the NHI topic | free, no key | not asked |
| CRS reports | the military AI topic | free; GovInfo's key and a catalog on the Mac | not asked |

**PF has no topic.** `find` accepts three: `policy-2026-27-nhi`, `ld-2026-nov-dec-de-extinction` and
`ld-2027-jan-feb-military-ai`. Any PF name is refused before anything is asked. v1-e43-t02's run would meet the
same refusal. The way out is [question 2](#questions-for-the-pm).

**When a source fails.** All five saved finds ended partial, 24 of their 120 calls having failed. A set saved
that way would partly measure which source was busy that minute. So:
- The script saves the search as it ran. It then asks each failed call again, up to three times, a few seconds
  apart, and puts the answer in its place.
- **The main score uses the completed search.** The score of the search as it ran is printed beside it, at no
  cost to the coach. The gap says what the failures cost a real find.
- A sentence without OpenAlex, which gave 71 of the 100 top-20 results, is searched again. Any other source
  still missing is named, and the sentence is kept.
- Nothing is searched again once the grading page is built.

**Time.** A saved find took 2 to 10 seconds to search and 2 to 3 to read. With the repeated calls, 20 sentences
take **about 10 to 15 minutes**.

**What is saved.** One private file per sentence: the queries, the argument and need the model read, every
source's full answer with its snippets, the time, and the versions of the code, prompt and weights. The replay
uses the saved time, so an article's age never changes a score. The files are needed because the dev store is
not a safe home: it was replaced in November, and v1-e08-t05's search was lost with it.

### 3. The pool

**Ways of ranking measured on the five finds, all free:**

| Way | Its top ten shares with today's | In the pool? |
|---|---|---|
| Today's ranking | all | yes |
| The providers' own order | 4 to 7 | yes |
| Match with the sentence's own words, not the queries' | 1 to 8 | yes: the most different |
| Each source's own first result | not measured | yes: the only way news and government results are sure to be seen |
| Today's ranking on the web's four sources | 5 to 10 | no: in four of the five its whole top ten is there already; in the fifth, 5 rows are not |
| The sources' lists merged by place | 4 to 7 | no: it added 0.2 of a row a sentence to the providers' order |
| Today's ranking without recency | all | no: the same top ten in all five |

**How deep, in two rounds:**

| Round | Rows from | Rows a sentence, on the five finds |
|---|---|---|
| One | today's top 10, the providers' top 5, the sentence match's top 5, each source's first | 14 to 18, mean 17 |
| Two | today's 11 to 20 | 5 to 10 more, mean 8.2 |
| Doubtful sentences | today's top 10 only, the most a web cut opens | 10 |

**In all, for 15 ordinary and 5 doubtful sentences:**

| Seconds a row | Round one, 305 rows | Both rounds, 428 rows |
|---|---|---|
| 10 | 51 min | 71 min |
| **12, my estimate** | **61 min** | **86 min** |
| 15 | 76 min | 107 min |

- **Where 12 comes from.** On 2026-11-02 the coach marked 36 rows yes or no in at most 9 minutes, so at most 15
  seconds a row, in a spreadsheet and without snippets. Here a key press is faster and a snippet is slower. It
  is an estimate, and the page shows the real pace after the first sitting.
- **The coach may stop after round one.** Today's nDCG@10 is complete by then. Round two completes today's
  recall in the top 20.
- **At most 450 rows.** Completed searches may bring more rows than these five did. Above 450, round two is cut
  from rank 20 upwards.

### 4. The grading page

One HTML file in the private folder, opened in the browser. Nothing is sent anywhere.

- **Shown:** the sentence at the top, then one row at a time with its title, outlet, date and the first 60 words
  of the snippet. A key opens the rest (half the snippets run past 220 words). A row with no snippet says so;
  that was 10 of 131 rows in a similar pool.
- **Hidden:** rank, source, link, which way found it, the round, and whether the sentence is held out or
  doubtful.
- **Order:** rows are shuffled within a sentence. Sentences alternate between the events, so no event gets only
  the tired end of a sitting.

**What the coach is asked: "From what you see here, would you open this to cut a card for this sentence?"**

| Grade | Meaning |
|---|---|
| 3 | I'd open this first. It looks like it says just what the sentence says |
| 2 | I'd open it. It probably supports the sentence, or a good part of it |
| 1 | Right subject, but I don't expect a card for this sentence from it |
| 0 | No use for this sentence: another subject, or it argues the other side |

- **Card type.** Before a sentence's first row, one question: which type of card is this (uniqueness, link,
  internal link, impact, answers, kritik, or none of these)? It takes about 3 minutes in all.
- **Doubtful sentences.** If one gets a 2 or a 3, the page adds the rest of that sentence's rows.
- **Stopping and starting.** Every key press is kept in the browser, and the page opens where the coach
  stopped. "Save" downloads a file, and the page can load it again if the browser lost its copy. The file is
  JSON, so a double click does not open it in Excel, which overwrote the coach's labels on 2026-11-05.
- **A mistake.** The back key changes the last rows, and a list at the end of each sentence changes any of them.
  The last grade counts.
- **After a score has been read,** the grades are fixed by their digest. A correction makes a second version
  with its reason, and both scores are recorded.

### 5. The score

- **Relevant** means a 2 or a 3.
- **Recall in the top 20:** the relevant rows in the top 20, divided by all the sentence's relevant rows that
  were graded. An article nobody graded can't be in it, so it is recall of what is known.
- **nDCG@10:** grades 0, 1, 2 and 3 are worth 0, 1, 3 and 7, so background articles can't add up to a good one.
  It is divided by the best order of the sentence's graded rows.
- **By event and in all:** the mean over sentences, tuning and held-out apart. "In all" is the mean of the
  sentences, not of the three events.
- **A row nobody graded** is worth 0 in a top list. The figure is then called a lower bound, with the number of
  such rows beside it.
- **The coach's grades decide which sentences are scored.** One with no 2 or 3 has nothing to find and gets no
  recall or nDCG. A doubtful one with a 2 or 3 is scored like the others.
- **Sentences with nothing to find** are scored on one thing, once v1-e43-t02 has run its finds: in how many the
  find ended with no verified card. Until then the command prints "no finds run yet", never 0.
- **The held-out part** is printed only when asked for by name. Today's ranking is read on it once, for the
  baseline.

**The smallest difference the set can show.** For two rankings scored on the same sentences it is t × s / √n: n
sentences, s the spread of the difference from one sentence to the next, and t for 95% confidence.

- **s is about 0.17 for nDCG@10.** I gave the five finds' pooled rows random grades, 4,000 times for each case,
  and compared today's ranking with others: 0.14 to 0.20. The only real figures agree: v1-e08-t29's change moved
  the three labelled searches by 0, 0.320 and 0.123, a spread of 0.16.
- **For recall in the top 20** it is about 0.21, but anywhere from 0.09 to 0.36.

| Sentences scored | nDCG@10: smallest difference shown | A real difference found 4 times in 5 | Recall in the top 20: smallest shown |
|---|---|---|---|
| Tuning, 14 if none were doubtful | 0.10 | 0.14 | 0.12 |
| **Tuning, 10 (4 doubtful ones left out)** | **0.12** | **0.17** | **0.15** |
| Held-out, 5 | 0.21 | 0.28 | 0.26 |
| One event with 3 sentences | 0.42 | 0.53 | 0.52 |

Working for the bold row: 2.26 × 0.17 / √10 = 0.12. One sentence of ten moves the mean by up to 10 points, not
the spec's 7. **An event's own figure can warn, but it can't decide.**

**This touches v1-e43-t06's rule of +0.05.** In 100,000 trials with ten sentences, a ranking that is no better
passed it 18% of the time, and the best of three such rankings 44%. Asking also that the held-out part does not
fall brings that to 22%. The three Policy searches would lower it further; I did not model them.

### 6. The later tasks

| Task | Served as it is? | Still needed from the coach |
|---|---|---|
| v1-e43-t02, stages | Yes for the sentences, once PF has a topic. It searches live, so it may find articles nobody graded | The check by hand of pages called closed. No grades |
| v1-e43-t05, free copies | Yes. The saved answers hold the free copies' addresses. In the five finds 185 of 726 articles have one, and 83 of those look like PDFs by their address | Nothing for the count |
| v1-e43-t06, sorting again | The saved results, yes. The grades, only partly: a very different ranking had 0 to 5 ungraded rows in its top ten, 2.4 on average | One more sitting of about 15 minutes for the new rows, and a few for the winner's held-out rows |
| v1-e43-t07, several articles | Partly. At most 15 finds can give a pair, and 9 of 15 is the 60% it asks for. Chance alone gives that 30% of the time | The blind choices, and more sentences: about 80 pairs before 60% means something |
| v1-e43-t09, card type | Yes, with the card type question. The model's reading is saved, so the match needs no new call | Nothing more |

**Small changes now that save the coach time later:**
1. **Ask the card type on this page.** Three minutes now, and t09 needs no sitting.
2. **Let the page take added rows.** For t06, the coach then sees only the rows nobody graded. Putting t06's
   rankers in the first pool would cost the coach the same minutes and hold this task up for t06's own ruling,
   so I don't recommend it.
3. **Pool each source's first result.** v1-e43-t10 then has graded news rows. Today it would have little to go
   on: in the five finds the feeds gave nothing, and Google News gave 19 articles, none in a top 20. The web's
   four sources missed 20 of the 100 top-20 results.

**A problem for t09.** On a PF topic the model is offered only the arguments marked for PF. There are 2, both
frameworks, against 17 for LD and 26 for Policy. It would probably read "none" for most PF sentences, so 17 of 20 looks
out of reach unless PF gets more arguments.

### 7. What is private, and where it is

| Private: `~/.debate-intelligence/find-test-set/`, readable by the coach's account alone | In the repository |
|---|---|
| The sentences, each with its topic, and the random value | Each sentence's number, event, part, doubtful mark and digest |
| Each saved search and the model's reading | The digest of each saved search |
| The pool, the grading page and every version of the grades | The digest of the grades, and how many of each grade |
| The card types | The scores by event and part, in `docs/data/find-test-set.md` |

A second copy goes where the PM says, since losing the grades would cost the coach the sitting again.

**The tests, on made-up data, shown failing first:**
1. **The committed files hold only what is allowed.** Any key that is not on the list fails, and so does any
   text that is not an event, a part or a digest. This runs in CI on the real committed files.
2. **Nothing private is printed.** A made-up set has a marked word in its sentence, title, link, snippet and
   outlet. None may appear in the output, the errors or the logs of the commands.
3. **Nothing is written into a git folder.**

CI never has the private files, so it can't look for the real words. The score command therefore has a check for
the Mac. It looks through the branch's files and commits for any private title, link, or six words in a row of a
sentence or snippet, and prints only a count. It must print 0 before the branch is pushed, because the
repository is public.

### 8. The operator's blocks and the money

None of these can be run yet: the scripts do not exist. Paste-ready blocks come after the ruling.

| Block | What it does | Time | Most it can cost |
|---|---|---|---|
| Check the sentences | Reads the private file and prints how many sentences and topics it has | seconds | $0 |
| Check the sources | Names the sources each topic will ask and any missing key. Asks nothing | seconds | $0 |
| Record | Logs in to Bedrock, then reads and searches the 20 sentences and saves them | 10 to 15 min | **$0.25** |
| Build the page | Makes the pool and the page, and prints the number of rows | seconds | $0 |
| Bring in the grades | Checks the saved file and prints its digest and counts | seconds | $0 |
| Score, twice | Replays with no network, compares the two runs and runs the private-words check | seconds | $0 |

**The money is the reading of the sentences alone.** Haiku has read six sentences so far at $0.0032 each, so 20
cost about $0.07. The limit of $0.25 leaves room for second tries, and the budget guard holds it. The sources
are free.

## Questions for the PM

1. **The split.** Two held out from each event, by the order above, with one doubtful sentence among the six?
   *I recommend yes.* Please send the doubtful numbers with the ruling.
2. **The topics.** Which topic does each sentence belong to? And for PF, which has none:
   - **A:** a small task first adds the PF topic to `config/argument_taxonomy.yaml`, as the LD topics were.
   - **B:** the script gives the model the PF topic's words itself, and no config changes.

   *I recommend A.* `find` and v1-e43-t02's run need it anyway. It would also add the topic to the web's form,
   so the coach should know. B is enough for this task if A can't come first. Under B the model
   is offered all 41 arguments, not PF's 2.
3. **Failed calls.** Ask them again, and use the completed search for the main score with the search as it ran
   beside it? *I recommend yes.* Otherwise the set partly measures which source was busy.
4. **The pool.** Two rounds, about 305 and then 123 rows, never above 450? *I recommend yes.* If the coach has
   only an hour, round one alone gives nDCG@10.
5. **The grades.** Are the four meanings right, with an article that argues the other side a 0?
   *I recommend yes.* The coach should read the four lines before the page is built.
6. **The score.** A 2 or 3 is relevant, grades are worth 0, 1, 3 and 7, and the grades decide which sentences
   are scored? *I recommend yes.*
7. **v1-e43-t06's new rows.** A second sitting of about 15 minutes, only for rows nobody graded, rather than
   waiting for t06's rankers now? *I recommend the second sitting.* t06's rule should not be read before it.
8. **v1-e43-t06's rule.** Raise its +0.05 when t06 is proposed? *I recommend +0.10.* A ranking that is no better
   then passes 3% of the time, and the best of three 9%. The price is that a real gain of just 0.10 passes only
   half the time. It needs an edit to t06's spec, which is the PM's.
9. **The card type.** Ask it on this page, for v1-e43-t09? *I recommend yes.* Please also decide whether PF
   should get more arguments before t09 starts.
10. **Storage.** `~/.debate-intelligence/find-test-set/`, and where should the second copy go?
    *I recommend a folder that is not synced or shared,* such as an external disk.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-test-set-of-real-finds`: Find test set | Not started | The proposal is above. The node's tests come after the ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives how the sentences are shared out, how results are pooled, the grading page, the split and the storage, and the PM rules before any code | NOT RUN | The proposal is written and no code is. The PM's ruling is still to come |
| ac2: the coach has written and graded the set, and the split was committed before any score was read (coach, operator) | NOT RUN | The sentences are written and approved. The split waits for the doubtful numbers, and the grading for the page |
| ac3: the replay runs with no network, gives the same figures twice, and its baseline is in docs/data by event, tuning and held-out apart | NOT RUN | After the grading |
| ac4: no sentence, title, link, snippet or grade tied to an article is in the repository, by test | NOT RUN | The tests are proposed in section 7. This report holds none of them |
| Node: `uv run pytest tests/evals -k find` | NOT RUN | No test is written before the ruling |

## Files changed

- `docs/session-reports/v1-e43-t01-a-test-set-of-real-finds.md`: this report. Nothing else changed.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Checks

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 50 test files, `1593 passed in 192.45s`; no slow test among them. Run on the committed proposal; only this report's wording changed after it |
| `scripts/validate_specs.py` | `OK: 903 files, 43 epics, 836 tasks, 24 releases` |
| `scripts/check_command_blocks.py --base origin/dev` | OK, this report included |
| `scripts/check_links.py` | `OK: 5567 relative links and anchors in 993 Markdown files` |
| `ruff format --check .`, `ruff check .`, `lint-imports` | all pass; `Contracts: 24 kept, 0 broken` |
| `pyright` | Not run: no Python file changed |

Left to the pull request's `ci`: whatever the affected run leaves out by design, `tests/smoke` and the command
line's `bucket_mode` tests.

## Deviations from the spec

None. Two things in the specs don't match what I found, and both are questions above: PF has no topic, and 14
tuning sentences leave about 10 that can be scored.

## Decisions and assumptions

- **Five finds stand for 20 sentences** in every estimate of rows, failures and time.
- **About 5 sentences are doubtful,** as the spec says. The real numbers come with the ruling.
- **I read the private store and nothing else private.** It was opened read only, and its size and times are the
  same as before. I did not open the coach's sentences or a golden card folder. From the November label sheets I
  read only the files' dates.
- **The measuring scripts are not committed.** They are in this session's scratch folder.

## Operator follow-ups

None now. The blocks come after the ruling ([section 8](#8-the-operators-blocks-and-the-money)).

## Follow-up work

- **A PF topic for `find` and the web's form** ([question 2](#questions-for-the-pm)): a small task in the
  taxonomy, before v1-e43-t02's run.
- **Semantic Scholar and Crossref fail more than half their calls in a find.** That is a fault in the live
  search and outside this task. The PM decides whether it gets one of its own.
- **v1-e43-t06's rule and v1-e43-t09's target,** as in questions 8 and 9.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
