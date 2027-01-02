# Session report: v1-e43-t01-a-test-set-of-real-finds

| | |
|---|---|
| Task | `v1-e43-t01-a-test-set-of-real-finds` — A test set of real finds says how well a sentence finds its articles |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t01-a-test-set-of-real-finds.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t01-a-test-set-of-real-finds.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t01-a-test-set-of-real-finds` |
| Session status | COMPLETE: recorded, graded and scored by 2027-01-01 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**2027-01-01, added by the PM after the coach graded the set:** it is finished. The PM wrote this note, the
section "The grading and the scores", the last state of the criteria, and the new parts of
[the set's page](../data/find-test-set.md). No code changed. The rest of this report is the session's own, from before
the recording, and is left as it was.


The test set is built as the PM ruled on 2026-12-29, and **nothing has been recorded**. No search, request or
model call was made. I did not open the coach's sentences. The Goal stays `InProgress`.

**What there is now:**
- **A recorder** that reads and searches each sentence as `find` does, and stops before any page is opened.
- **A grading page** that opens from the disk, works by keyboard alone and keeps every key press.
- **The rest of the chain:** the split, the pool, the grades' import, the score and the private-words check.
- **A made-up page** for the coach to try first: `~/.debate-intelligence/find-test-set-try-out/grading-page.html`.

**No package's source changed**, so a live search or a find can't behave differently.

**What happens next:**
1. Done on 2026-12-29: the operator ran [block 1](#block-1-take-the-sentences-in) with 20 sentences, and the
   `split.json` it wrote is committed.
2. The PM accepted [block 3](#block-3-record) at `e36d743`. The coach runs it from Thursday, December 31.
3. The coach grades. The baseline comes last.

**The two gaps, closed:**
- **A call that was never sent counts as unanswered.** It is asked again, and named as missing if it still isn't
  sent. The recorder and the count of missing calls both use the rule in `skipped_queries.py`, through one function.
- **A later paste of block 3 fills what is still missing** in the sentences already saved, with no model call.

**The set records the search that finds make now.** v1-e43-t12 is merged into this branch: Crossref gets one query
at a time (a second only after 2 seconds without an answer), Semantic Scholar one every 2 seconds, and a query answered 429 is asked once more inside the search. The
recorder's own code didn't change, and three of its tests were corrected to the new pace.

**For the PM to know:**
- **The PM's block 3 also refuses a changed `split.json`,** because that file is in the folder it compares with
  `e36d743`. So a sentence can't be changed any more without a new commit for the block to name. The sentences as
  they are now pass.
- **The page keeps its grades in Safari and in Chrome.** The coach tried the made-up page in both on 2026-12-29:
  the grades were still there after closing the window and opening it again. The other checks of the page, such as
  using it by keyboard alone, ran in Chromium only.
- **The recording takes about 45 minutes if Semantic Scholar refuses all day.** [Block 3](#block-3-record) has the
  measured times.
- **Each of the recorder's further tries is now a small search of its own,** so it may ask a refused query twice.
  A query can be sent up to 8 times in one paste: twice in the search, and twice in each of three further tries.
  The source's pace and any wait it asks for are kept every time.
- **`RECORDED` doesn't mean that nothing is missing.** The line above it says what is. If Semantic Scholar still
  misses calls, the block should be pasted again some hours later, before the page is built.
- **About 440 rows are likely with 20 sentences,** close to the limit of 450, so round two may lose a few rows.

## What the ruling changed

| Ruling | How it is met |
|---|---|
| LD and Policy alone, three held out from each, 20 sentences or 15 | One rule gives both of the PM's lists. A test holds each list |
| The digests and the random value come from the first block | Block 1 wrote them on 2026-12-29, and `split.json` is committed, before any search |
| Nothing is searched before the split is committed | The recorder reads `split.json` from the last commit. It refuses a missing or changed one, and any sentence whose digest differs, by number |
| Failed calls: up to three more tries, spaced, waiting as asked up to a minute | A call that was never sent is one of them. At least 5, 15 and 30 seconds apart. OpenAlex and the feeds are asked again in one call, as the search asked them |
| Two rounds, never above 450 rows | Cut from rank 20 upwards when the pool is made. The page does the same when a doubtful sentence's other rows open |
| The question, the four lines and the card types | Word for word, held by a test. The type names are the students' form's own |
| Recall flatters today's ranking | Printed with every score, and in [the set's page](../data/find-test-set.md) |
| Added rows | `build-page --add <file>` makes a page of the added rows nobody has graded |
| The second copy | Made and checked by every import, which says so |
| **A.** Nothing changes a live search or a find | No file under `packages/*/src` changed. A test pins the calls `find` and `search --auto-cut` make, and holds the recorder to a find's |
| **B.** The page: no network, keyboard, nothing lost | Tested in Chromium, offline, by key presses alone, with the browser closed in the middle |
| **C.** No private word printed | Every command ends through one place that prints an unexpected error's type and line, never its message, and turns logs off. The private-words check reads files, commits and commit messages |

**The recorder keeps its searches out of the dev store.** `find` stores each search there. The recorder uses a
throwaway database in the private folder instead, so running it from this branch can't upgrade the store the
installed build uses. As with any find, the feeds' and Google News's answers go into the dev folder's own cache.

**The set's size and what it can show, for LD and Policy:**

| | 20 sentences | 15 sentences |
|---|---|---|
| Tuning sentences likely to be scored | 11 | 6 |
| Smallest nDCG@10 difference tuning can show | 0.11 | 0.18 |
| Rows in round one, estimated | 312 | 227 |
| Rows in both rounds, estimated | 443 | 317 |
| The coach's time at 12 seconds a row | 62 min, then 27 more | 45 min, then 18 more |

With 15 sentences the set is weak: v1-e43-t06's rule of +0.10 would be well under what 6 sentences can show.
**I recommend 20.**

## The operator's blocks

One at a time, in this order. Each is safe to paste again. Only block 3 costs anything.

### Block 1: take the sentences in

It copies the sentences into the private folder, makes the random value once, and writes `split.json` here.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds && .venv/bin/python scripts/find_test_set.py take-sentences
```

- **Time and cost:** seconds, $0.
- **Last line on success:** `TAKEN IN: tests/evals/find_set/split.json is written and waits for its commit`
- **A stop leaves** either the old files or the new ones, each whole. Paste it again.
- **Then** tell this session, which commits `split.json`.

### Block 2: check the sources

It names the sources each topic will ask, and refuses if a key or the CRS catalog is missing. It asks nobody.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds && .venv/bin/python scripts/record_find_searches.py --check
```

- **Time and cost:** seconds, $0.
- **Last line on success:** `CHECKED: nobody was asked anything`. Before it: seven sources for each topic, `0 of 20
  sentences saved` and `calls still missing: nothing is saved yet`.
- **A stop leaves** nothing.

### Block 3: record

**The PM accepted it at `e36d743`, and wrote the block as it stands here.** The coach may run it from Thursday,
December 31. It first checks that the recorder is the one the PM read, that the branch has v1-e43-t12, and what
block 2 checks. It logs in to Bedrock if needed. Then it does two things:
1. It reads and searches every sentence not saved yet.
2. It asks again the calls still missing in the sentences that an earlier paste saved. This makes no model call.

```bash
if ! cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds; then echo "STOP: the worktree is not there; nothing was asked"
elif ! git merge-base --is-ancestor e36d743 HEAD || ! git diff --quiet e36d743 -- scripts/record_find_searches.py tests/evals/find_set; then echo "STOP: the recorder is not the one the PM read; nothing was asked"
elif ! grep -q '^SECOND_AFTER_SECONDS' packages/debate_core/src/debate_core/integrations/discovery/crossref.py; then echo "STOP: this branch does not have v1-e43-t12 yet; nothing was asked"
elif ! .venv/bin/python scripts/record_find_searches.py --check; then echo "STOP: the check failed; nothing was asked"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock > /dev/null 2>&1 && ! aws sso login --profile debate-dev-bedrock; then echo "STOP: the AWS sign-in failed; nothing was asked"
else .venv/bin/python scripts/record_find_searches.py --max-cost 0.25
fi
```

- **Time, first paste:** 5 to 45 minutes. If a source refuses all day and asks for a minute's wait each time, just
  over an hour. Ctrl-C is safe.
- **Time, a later paste:** about 5 minutes if the missing source now answers, and about 30 if it still refuses, or
  45 if it asks for a minute's wait each time. Seconds if nothing is missing.
- **Most it can cost:** $0.25 for the whole set, every earlier paste counted. About $0.07 is likely.
  Asking for missing calls costs nothing.
- **Last line on success:** `RECORDED: every sentence is saved`
- **The line above it** counts the calls still missing for each source, over the whole set, such as
  `semantic_scholar 12 of 80`. If any are missing, paste the block again some hours later, before block 4.
- **If the last line is `NOT DONE`,** a sentence got no answer from OpenAlex. Paste the block again.
- **If the last line starts with `STOP`,** it says why. The block's own five stops ask no source anything.
- **It refuses:** a recorder or a `split.json` that differs from `e36d743`, a branch without v1-e43-t12, a
  Wednesday in Chicago (checked again before each sentence), any `DEBATE_` variable, a split that is not
  committed or was changed, a sentence that is not the committed one, a missing key, a second copy of itself, a
  limit above $0.25, and any search once the grading page is built.
- **A stop leaves** every sentence reported saved, whole. The one under way is searched again next time. Its
  reading is kept, so it is not paid for twice. A saved sentence whose missing calls were being asked again is
  as it was before, or has the new answers.

**What a later paste may change.** Only a missing call's own answer is added, with the time it came. The search as
it ran and the answers already there stay as they are. A paste that gets no answer leaves the file untouched.

**Where the times come from.** I measured one sentence with four queries on the tests' clock, and allowed about 8
seconds a sentence for the pause and the reading:

| Semantic Scholar | First paste, seconds a sentence | A later paste |
|---|---|---|
| Answers | 6, or 29 if every answer takes 6 seconds | 11 |
| Refuses every call and asks for 2 seconds | 130 | 83 |
| Refuses every call and asks for a minute | 181 | 126 |

**How the $0.25 holds.** Before a sentence's first call, the run's id is written in the private folder. What
those runs have cost is then read from the usage log. Each new call gets only what is left of the $0.25, and the
budget guard refuses a call whose most possible cost is above that.

### Block 4: build the page

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds && .venv/bin/python scripts/find_test_set.py build-page && open ~/.debate-intelligence/find-test-set/grading-page.html
```

- **Time and cost:** seconds, $0.
- **Last line on success:** it starts with `BUILT:`, and the page opens. The line above it counts the rows, and the first line
  the calls still missing for each source.
- **After this block nothing is searched again,** so a missing call stays missing. The page can be built with some.
- **A stop leaves** no page or a whole one. The same page is built each time, so a sitting is not lost.
- **For the coach:** use the same browser for every sitting. Press S at the end of each one to save a file.

### Block 5: bring the grades in

It takes the newest `find-grades-` file in Downloads, then makes the second copy in
`~/Documents/debate/find-test-set/copy/`.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds && .venv/bin/python scripts/find_test_set.py import-grades
```

- **Time and cost:** seconds, $0.
- **Last line on success:** `IMPORTED: the grades are kept`. The line above it says the second copy was made.
- **A stop leaves** the earlier grades whole. Pasted again, the same file adds no second version.

### Block 6: score the tuning part twice, and look for private words

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t01-a-test-set-of-real-finds && .venv/bin/python scripts/find_test_set.py score > ~/.debate-intelligence/find-test-set/score-1.txt && .venv/bin/python scripts/find_test_set.py score > ~/.debate-intelligence/find-test-set/score-2.txt && cmp ~/.debate-intelligence/find-test-set/score-1.txt ~/.debate-intelligence/find-test-set/score-2.txt && cat ~/.debate-intelligence/find-test-set/score-2.txt && .venv/bin/python scripts/find_test_set.py check-private-words
```

- **Time and cost:** under a minute, $0.
- **Last line on success:** `CLEAN: 0 private words in the branch`. The figures print only if both runs agree.
- **A stop leaves** the grades as they were.
- **After it,** the PM's word is needed once more: `score --write` and `score --held-out --write` make the
  baseline, and the held-out part is read there for the first time.

**Rehearsed offline.** I ran all six blocks as written, in a scratch home folder with invented sentences and
made-up sources, with network connections blocked:
- **Blocks 1 to 5 pasted twice** gave the same result both times, and block 3 no second charge.
- **Block 3 ran in full** for 20 invented sentences. In the pass over all six blocks it had one left to search.
- **Each refusal of block 3 that I tried held:** no sentences yet, a split not committed, a missing key, a
  `DEBATE_` variable, a limit of $0.26, a second copy, and a page already built. Tests cover the Wednesday, a
  changed sentence and money already spent.
- **Ctrl-C in the middle** kept the first sentence whole, and the next paste went on from there.
- **Block 6 stopped at first,** correctly: the invented words are in this branch's test helper. With other
  invented words it ended `CLEAN: 0 private words in the branch`.

**Block 3 rehearsed again after the change,** as written, for 20 invented sentences:

| Paste | Semantic Scholar | Result |
|---|---|---|
| First | refused every call | 20 sentences saved, `semantic_scholar 40 of 40` missing, a made-up $0.06 |
| Second | answered | 40 requests, all to Semantic Scholar. None missing, and no model call |
| Third | answered | no request at all |

- **In all 20 files, the search as it ran was the same by the byte** after the second paste.
- **Ctrl-C during a second paste** left three sentences with their new answers and 17 files as they were.
- **The waits were shortened** to fit the rehearsal. The tests hold the real ones, on a clock of their own.

**Block 3 rehearsed once more on the merged code,** in the PM's form, for 20 invented sentences:

| Paste | Semantic Scholar | Result |
|---|---|---|
| First | refused every call | 20 sentences saved, `semantic_scholar 40 of 40` missing, a made-up $0.06 |
| Second | answered | 40 requests, all to Semantic Scholar. None missing, and no model call |

- **Crossref refused a few queries once.** Three were answered by the search's own second try.
- **In all 20 files, the search as it ran was the same by the byte** after the second paste.
- **Four of the block's five stops were tried and held:** no worktree, a different split, a failed check and a failed
  sign-in. The stop for a branch without v1-e43-t12 was not tried.
- **The failed check was a real Wednesday,** December 30. The other pastes used a time-zone file in which it was
  still Tuesday.
- **Two things were arranged for the rehearsal.** The recorder's waits were shortened, and the name `e36d743` stood
  for a commit with the invented split.

The `aws` and `open` commands were stand-ins, so the Bedrock login is not rehearsed.

## The proposal, as accepted

**This part is kept as the PM accepted it at `306fa82`.** Where it differs from the ruling (PF, two held out from
each event, the counts of rows) or from v1-e43-t12 (the sources' pace, the times), the sections above hold.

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

## The grading and the scores (the PM, 2027-01-01)

**The recording.** All 20 sentences were recorded on 2026-12-31 for $0.078. Six of the 480 calls are still missing, all
of them Semantic Scholar's.

**The grading.** The coach graded 450 of the pool's 526 rows: 303 got a 0, 103 a 1, 39 a 2 and 5 a 3. All 20 sentences
have a card type. The other 76 rows were left out by rule: round two is cut from rank 20 upwards to stay within 450,
and a doubtful sentence's later rows are held back when its first ten get no 2 or 3.

**It took far longer than estimated.** Round one's 390 rows and 20 types took about 151 minutes, or 23 seconds a row.
The estimate was 12 seconds a row, and about an hour. Plan any later grading on 23 seconds.

**What the coach was told after 210 rows were graded.** The page and the four grades' words didn't change:
- Grade against the sentence itself, whichever side would read it. "Argues the other side" means that the article says
  the sentence is wrong.
- An article's date is part of what the coach sees. If its age alone means that no card would be cut from it for this
  sentence, it isn't worth opening. The coach had graded such articles 0 from the start, so no grade changed for this.
- "Answers" is for a sentence whose job is to beat the other team's argument, turns included.

**Solvency.** The page has no such card type. Three of the 20 sentences are solvency, and all three are recorded as
"None of these". Two of them had another type, and were changed after the grading and before any score was read. No
grade was touched.

**The scores** are in [the set's page](../data/find-test-set.md#scores). The tuning part was scored three times and the
held-out part twice, with the same figures each time. The main figure, nDCG@10 on the completed search, is **0.561** on
the ten tuning sentences that had something to find, and every row in it is graded. The held-out part was read for this
baseline alone, and no ranking was chosen with it.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-test-set-of-real-finds`: Find test set | Done | Its command passes. The set is recorded, graded and scored |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives how the sentences are shared out, how results are pooled, the grading page, the split and the storage, and the PM rules before any code | PASS | The proposal was committed at `306fa82` with no code. The PM ruled on 2026-12-29, and the first code commit, `16d8f50`, came after |
| ac2: the coach has written and graded the set, and the split was committed before any score was read (coach, operator) | PASS | The split was committed on 2026-12-29, before any search. The searches were recorded on 2026-12-31, and the coach finished grading on 2027-01-01: 450 rows and 20 card types. Only then was a score read |
| ac3: the replay runs with no network, gives the same figures twice, and its baseline is in docs/data by event, tuning and held-out apart | PASS | `score` and `score --held-out`, each run again, gave the same tables (`cmp`), and the replay uses no network, by test. [The set's page](../data/find-test-set.md#scores) has the baseline by event, tuning and held-out apart, and `baseline.json` has its digests |
| ac4: no sentence, title, link, snippet or grade tied to an article is in the repository, by test | PASS | The test passes with `baseline.json` in the folder: counts, scores and digests only. `check-private-words`, on the real sentences, titles and snippets with `baseline.json` there, ended `CLEAN: 0 private words in the branch` |
| Node: `uv run pytest tests/evals -k find` | PASS | `.venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/evals -k find -q` → `16 passed in 6.14s` |

## Files changed

- **The set's code,** `tests/evals/find_set/`: the split, the recorder, the pool, the page, the grades, the score,
  the private folder, the private-words check and the invented set the tests use.
- **The commands,** `scripts/record_find_searches.py` and `scripts/find_test_set.py`.
- **Tests:** two files in `tests/evals/find_set/`, and one each in `tests/scripts/`, `packages/debate_cli/tests/`
  and `packages/debate_api/tests/browser/`.
- **Documents:** [`docs/data/find-test-set.md`](../data/find-test-set.md) and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 34 (31 fast, 3 in a browser) | 0 | 34 s: 16 s for the fast ones, 18 s for the browser ones |

**Why more than 25 tests.** Three things can't be repaired afterwards: a private word in a public repository, money
spent twice, and an hour of the coach's grades. Most of the tests guard those. One test I had written, for damaged
private files, was removed as a repeat.

**Shown failing first.** Against a skeleton that refuses nothing, 26 of the 31 fast tests of that moment failed, and
all 3 browser tests. Of the 5 that passed, 4 were cases of the removed test. The fifth, on which files may be
committed, plants its own break.

**The four tests for the two gaps** were run before the change. The three that ask for something new failed, and so
did the two older tests that now also read the line of missing calls. The fourth, an answer in part left alone,
passed before and after, as it should.

**Three tests corrected after v1-e43-t12 was merged.** Each still proves what it did:
- **A find's calls and the recorder's are the same.** Semantic Scholar's pace is now 2 seconds.
- **The recorder waits 5 seconds before it asks again.** The refused call now fails the search's own second try too.
- **A call that was never sent is asked again.** "Too late" now lasts until the recorder's first wait. It was a count
  of how often the time limit is read.

One fault was planted for each, in a copy: one query fewer than a find, a wait of 4 seconds, and a never-sent call
counted as answered. Each test failed on its own fault.

**Planted faults before that.** Three more were planted in the new code. A later paste that asks answered calls again, and a
wrong time on an answer, were caught. The first paste's tries being lost was missed at first, and is now caught.
Before that, 20 faults were put in one at a time, and 18 were caught. The other two were a changed grade not
kept in the page's list, and card types that are not the form's. I made the tests stricter, and both are now caught.

## Checks

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 123 test files, `3668 passed in 283.90s`, then the slow tests, `3 passed in 24.79s`. Run on `71aa58b`, after the merge of dev at `80a6e91`; only documents changed after it |
| `ruff format --check .`, `ruff check .` | pass |
| `pyright`, the whole project and then the new files | 0 errors |
| `lint-imports` | `24 kept, 0 broken` |
| `scripts/check_thin_handlers.py` | OK, 99 handlers |
| `scripts/validate_specs.py` | `OK: 912 files, 43 epics, 845 tasks, 24 releases` |
| `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK, this report included |
| `scripts/docs_index.py --check-descriptions` | OK, all 100 documents |
| `scripts/find_test_set.py check-private-words`, against the real sentences | `CLEAN: 0 private words in the branch` |

**Left to the pull request's `ci`:** one file of 4 tests, among `tests/smoke` and the command line's `bucket_mode`
tests.

## Deviations from the spec

- **Two test files are outside the task's listed packages.** The recorder's test is in `packages/debate_cli/tests`,
  because it compares the recorder's calls with those of `find`. The page's test is in
  `packages/debate_api/tests/browser`, the one folder for which CI installs a browser.

## Decisions and assumptions

- **Only a sentence with an answer from OpenAlex counts as saved.** Any other source may still be missing after its
  tries. The recorder says which, and the search is kept.
- **A later paste searches the unsaved sentences first,** then asks for the missing calls.
- **The replay ranks a later answer as of the search's own time,** so a paste on another day doesn't change how old
  an article counts as.
- **The recorder stops before cutting,** so no page is opened and no card is made.
- **The estimates of rows and time still rest on five saved finds,** none of them the coach's sentences.
- **I did not open the coach's sentences, a held-out card or a golden folder's INDEX.md.** Block 1 made the
  real private folder. The one thing I made outside the repository, apart from scratch files, is the made-up page.

## Operator follow-ups

1. Done on 2026-12-29: the coach tried the made-up page in Safari and in Chrome, and the grades were kept.
2. Done on 2026-12-29: block 1, `20 sentences: 10 LD, 10 Policy`, `14 for tuning, 6 held out`.
3. Done on 2026-12-29: block 2, seven sources ready for each topic, `0 of 20 sentences saved`, $0.
4. Run [block 3](#block-3-record) from Thursday, December 31, and not on a Wednesday. Paste it again some hours
   later if calls are missing.
5. Then blocks 4 to 6, with the grading between 4 and 5.

**The sentences are fixed now.** Block 3 refuses a `split.json` other than the one at `e36d743`. To change a sentence
before the first search is saved, tell the PM first: the block would have to name a new commit.

## Follow-up work

Solvency as a card type of its own gets a proposal after v1-e43-t09's count (the PM, 2027-01-01). Nothing else is new. The two failing sources have their own task on dev now, v1-e43-t12, and v1-e43-t06's bar is +0.10 there.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. The set is recorded, graded and scored, and the next ranking task has a figure to beat.

- **What I checked:** the code against the rulings of 2026-12-29, the two scorings of each part, which agree, and the private-words check with the baseline in place, which ended CLEAN. `baseline.json` holds counts, scores and digests and nothing else. Dev's ranking changed in code since the branch began (v1-e43-t13), and I read that change: the order of the first twenty is the same, so the baseline is dev's too.
- **My own commit** brings the report, the set's page and the Goal up to the finished state. No code changed.
- **The figure to beat** is nDCG@10 of 0.561 on the tuning sentences' completed search, where every row is graded. Ten scored sentences can show a difference of about 0.12.
- **Recall is not for comparing** until a later ranking's new rows are graded, as the score itself says.
- **Seven of the 20 sentences** have no graded article worth a 2 or a 3. That says what the search brought, not whether evidence exists.
- **The time was misjudged:** 23 seconds a row, against the 12 planned. Later gradings are to be planned on 23.
- **Three rules have no test that fails when they break:** recall reads the first twenty, a baseline made from other searches is refused, and writing one part keeps the other. The code is right today. v1-e43-t06, which changes this score, adds the three tests first.
