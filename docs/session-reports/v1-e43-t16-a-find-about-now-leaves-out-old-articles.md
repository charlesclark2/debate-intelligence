# Session report: v1-e43-t16-a-find-about-now-leaves-out-old-articles

| | |
|---|---|
| Task | `v1-e43-t16-a-find-about-now-leaves-out-old-articles` — A find for a sentence about now leaves out articles too old to support it |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t16-a-find-about-now-leaves-out-old-articles.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t16-a-find-about-now-leaves-out-old-articles.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t16-a-find-about-now-leaves-out-old-articles` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling. Nothing is built or counted <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is the proposal alone.** No code, test, script, prompt or setting changed. I made no model call and no request to a
source, and I didn't open the coach's folders. The Goal stays `InProgress`.

**What I recommend:**
- **A sentence is about now when the model reads its need as uniqueness.** Every other sentence lists what it lists today.
- **The limit is the coach's own:** one year, and 30 days for the politics DA.
- **`find` gets `--since`,** for an election or a new law. It wins over any limit.
- **Old articles are left out after the search,** from what the sources sent. That is small, adds no calls, and is the
  only way the saved searches can measure.
- **If under 10 recent articles are left,** the limit goes back to two years and then five. The newer articles are still
  tried first.

**ac1 stays open until the count.** The PM rules on this design first. Then the count is built and run, and the PM rules
on the build. [Part 7](#7-the-count) fixes the count, its windows and how it is read, before anyone has seen a figure.

**For the PM to look at first:**
- **Answers get no limit in this design,** although the coach saw old articles for some of them. The reading can't tell an
  answer to uniqueness from an answer to an impact ([part 2](#2-answers)).
- **Asking sources only for recent articles would lose undated ones,** which the spec says must stay
  ([part 4](#4-where-the-limit-acts)).
- **The students' page needs new words and more packages** ([question 9](#questions-for-the-pm)).

## The proposal

### 1. When a sentence is about now

**The rule:** the reading names a need whose window in the taxonomy is a year or less. Today that is uniqueness alone.

Every family and need the model is offered for LD and Policy (taxonomy 1.8.0):

| Family | Need | Arguments, LD | Arguments, Policy | Window today | About now? |
|---|---|---|---|---|---|
| DAs and advantages | **uniqueness** | 12 | 9 | **1 year; 30 days for the politics DA** | **Yes** |
| | link | 12 | 9 | 5 years | No |
| | internal link | 12 | 9 | 5 years | No |
| | impact | 12 | 9 | any age | No |
| | answers | 12 | 9 | 5 years | No, see part 2 |
| Framing | framework good, answers | 4 | 2 | any age | No |
| Theory | interpretation, standards, voters, answers | 1 | 0 | any age | No |
| Counterplans | solvency, net benefit, answers | 0 | 5 | 5 years | No |
| | competition | 0 | 5 | any age | No |
| Kritiks | link | 0 | 10 | 5 years | No |
| | impact, alternative, framework, answers | 0 | 10 | any age | No |

The politics DA is the only argument whose searches set a window of their own. All four of its uniqueness searches say 30
days.

**When there is no need to go by, nothing is left out.** That covers a reading that names no argument and one that fell
open. In both, `claim_reading.py` gives no argument and no need.

**The sentence's own words don't decide.** Words such as "now" and "today" also stand in sentences that old evidence
supports:

| A made-up sentence | What it needs | What the word "today" would do |
|---|---|---|
| "Kant's view of dignity still binds soldiers today" | philosophy of any age | hide it |
| "Great powers no longer fight over trade today" | an answer to an impact, of any age | hide it |
| "The Senate is short of the votes today" | recent news | help |

A missed sentence stays as it is today, and the coach can add `--since`.

### 2. Answers

**The reading can't tell the two kinds apart.** It gives one argument and one need, and the only need for an answer is
`answers`. The model is told that this is "Evidence answering the other side's version of the argument".

| A made-up answer | It answers | About now? |
|---|---|---|
| "The economy is already in a recession" | uniqueness | Yes |
| "A recession does not lead to war" | an impact | No |

**So answers get no limit.** For an answer about now, the coach adds `--since`.

**Two other ways, and why not yet:**
- **An answer with a "now" word is about now.** The count measures this, so the PM can add it on evidence
  ([part 7](#7-the-count)).
- **A separate need for answers to uniqueness.** This is the better fix in the long run. But it changes what the model is
  offered, and so how every sentence is read. It belongs with v1-e43-t11, and after v1-e43-t02's paid run.

### 3. The windows

| A sentence about now | First limit | Then, if too few are left |
|---|---|---|
| Uniqueness of the politics DA | 30 days | 1 year, 2 years, 5 years |
| Any other uniqueness | 1 year | 2 years, 5 years |

The first limits are the coach's, from 2026-11-02. Five years is the longest limit he set for anything.

**After a change, a date is the better fix.** A forecast from October 2026 is inside a year's window, and it can't say what
the Congress elected in November will do. A shorter window for everyone would hide good evidence in every ordinary month.
Only the coach knows what changed and when, so the tool doesn't guess.

**`find` gets `--since YYYY-MM-DD`,** as `search` has:
- It wins over any limit, as it does in `search` (`query_expansion.py:327`), and it works for any sentence.
- The sources are asked for that date, and older articles they still send are left out.
- It is never widened. If few are left, the find says so.
- Three sources then drop articles with no date, as they do for `search --since`
  ([part 4](#4-where-the-limit-acts)). Any others that come are kept and marked.
- Age then counts in the score as it does for `search --since`, by where the article stands between the date and today.
- An early date turns the limit off: `--since 1900-01-01`.

The students' form gets no date field in this task.

### 4. Where the limit acts

**I recommend leaving old articles out after the search.** The sources are asked what they are asked today.

| Source | Asked for a date? | What the code does with an article that has no date |
|---|---|---|
| OpenAlex | Yes, `from_publication_date` | Keeps it, if the source sends it |
| Crossref | Yes, `from-pub-date` | Keeps it, if sent |
| Semantic Scholar | Yes, `publicationDateOrYear` | Keeps it, if sent |
| GovInfo | Yes, `publishdate:range` | Keeps it, if sent |
| Federal Register | Yes, `publication_date` | Keeps it, if sent |
| Google News | Yes, `after:`, and checked again here | **Drops it** |
| News feeds | No. The tool filters what it read | **Drops it** |
| CRS reports | No. The tool filters its own list | **Drops it** |

The code can't say whether the first five send undated articles when they are given a date.

**Why after the search:**
- **Undated articles stay.** With a date, three sources drop them, and the others may.
- **The count is true.** An article that a source never sent can't be counted as left out.
- **The best recent matches are already there.** OpenAlex, Crossref, Semantic Scholar, GovInfo and the Federal Register
  answer by relevance. So the recent articles they sent are the ones they ranked highest. Asking again brings recent
  articles that match less well.
- **It costs no call and no time.** Crossref and Semantic Scholar already refuse or miss calls at today's number.

**When asking again would help:** when few recent articles came at all. Then the sources would be asked once more, for the
first limit only, before the limit is widened. I'd build that only if the count shows the need
([question 4](#questions-for-the-pm)).

**How it is done:** today's ranking runs on everything, as now. Then the old articles are taken out and the rest are
numbered again. This happens before the list is cut to 20, so later articles move up. No score changes.

**What "older" means.** An article is left out only if the latest day its date can mean is before the limit:
- A date with only a year counts as December 31, and one with only a month as that month's last day.
- **January 1 with no stated precision counts as the whole year.** OpenAlex's dates come without a precision, so January 1
  may mean "some time that year". Without this rule, a find today would leave out every such article from 2026, one day
  too old.

### 5. Too few left

**The number is 10 articles with a date inside the limit.** A web cut asks for at most 10 articles
(`cut_jobs/limits.py:131`), so every dated article it tries is recent. Undated articles don't count toward the 10.

| What is left | What the find does |
|---|---|
| 10 or more inside the first limit | Leaves out the rest |
| Fewer | Goes back to the next limit, until there are 10 |
| Fewer than 10 inside five years | Goes on with those, and says the list is short |
| None with a date inside five years | Leaves nothing out, lists what it lists today, and says so |
| `--since`, few or none left | Keeps the date. With none left, it ends as a search that found nothing |

**Articles from a wider limit go below all the newer ones,** in today's order within each group. So an old article is tried
only after every recent one. This is a place in the list, not a score.

**An undated article stays where it is in today's order,** in the first group, and is marked.

### 6. What is printed, for the coach to approve

**`find`,** for the made-up sentence "Conventional deterrence in East Asia is eroding", run on January 2, 2027:

```text
Argument: deterrence (Deterrence)
Need: uniqueness (Uniqueness)
Age limit: 1 year, because your sentence is about now. To set your own date, add --since.
Queries: conventional deterrence eroding East Asia | East Asia military balance shift
Ranked 20 sources (complete)
Left out for age: 61 articles from before 2026-01-02.
No date: 3 articles. They were kept. Check when they were written.
```

| When | The line |
|---|---|
| Not about now | `Age limit: none, because your sentence is not read as being about now.` |
| No argument fits | `Age limit: none, because no argument on this topic fits your sentence.` |
| The sentence could not be read | `Age limit: none, because your sentence could not be read.` |
| The coach gave a date | `Age limit: 2026-11-04, the date you gave.` |
| No limit | `Left out for age: none.` |
| Widened | `Left out for age: 22 articles from before 2025-01-02. Only 6 were from the last year, so the limit went back to 2 years. The newer ones are tried first.` |
| Short at five years | `Left out for age: 4 articles from before 2022-01-02. Only 7 newer ones were found.` |
| Nothing inside five years | `Left out for age: none. Every article with a date is over 5 years old. Check that the card is still true.` |
| Few left after the coach's date | `Left out for age: 58 articles from before 2026-11-04. Only 3 are left. An earlier date would bring more.` |

`Left out for age` is printed by every find that searched. In the table, an undated article has "no date" beside its
access. The report's `claim` gets the same facts.

**The web cut.** The worker's log line always has the count. The job's page, with or without a card, gets these sentences:

| When | On the page |
|---|---|
| There was a limit | `Your sentence is about now, so 12 articles from before January 2, 2026 were left out.` |
| It was widened | `Few recent articles were found, so articles up to 2 years old were also tried.` |
| The card's article has no date | `The search had no date for this article. Check that it is recent.` |

With no limit the page says nothing new.

### 7. The count

**Which data.** The 14 tuning sentences, 7 LD and 7 Policy, and the completed searches. Age is measured from the time of
each saved search. The newest version of the grades is used, and its number and digest are printed.

**What each word means:**
- **Listed:** today's first 20 for the sentence. **Found:** every article after duplicates are merged.
- **Older:** by [part 4's rule](#4-where-the-limit-acts) for dates.
- **Too few:** under 10 found articles with a date inside the window.
- **The coach's type:** the card type he gave the sentence on the grading page.

**First table: the sentences,** for LD, Policy and both:

| Line | Split by |
|---|---|
| Read as uniqueness, so about now; and how many of these are the politics DA | the coach's type: uniqueness, or anything else |
| Read as `answers` on a DA or an advantage, with a "now" word | the same, and answers |
| Read as `answers` on a DA or an advantage, without one | the same |
| Read as another need | the same |
| No need named | the same |

The "now" words are fixed here: now, currently, today, already, this year, this month, this session, status quo.

**Second table: the sentences about now,** by event, at 30 days, 1 year, 2 years and 5 years:

| Line | Counts |
|---|---|
| Listed articles older than the window | of the first 20 |
| Found articles older than the window | of all found |
| Articles with no date | listed, and found |
| Dated January 1 with no precision | found |
| Sentences with too few left | with all sources, and with the web's four alone |
| Older articles by grade | 2 or 3; 0 or 1; not graded |

The grades line is printed twice: for sentences the coach also called uniqueness, and for the others. The same table is
printed for answers with a "now" word.

**Last lines: what the find would do,** with its first limit and its widening: how many articles it leaves out, and how
many of them are graded 2 or 3, in the same two groups.

**How it is read, fixed now:**

| The count shows | Then |
|---|---|
| The find leaves out no article graded 2 or 3 | The limits stand, and it is built |
| One or more, on a sentence the coach also called uniqueness | The window is too short. The first limit becomes 2 years if that leaves none out. If not, it comes back to the PM |
| One or more, on a sentence he called something else | The need is not a safe rule. Only `--since` is built |
| No sentence is both read as uniqueness and called so by the coach | The rule has nothing to show for it. Only `--since` is built |
| A sentence about now with too few left at 1 year, all sources counted | [The live check](#8-the-live-check) comes before the ruling on asking again |
| Too few with the web's four sources only | It goes to v1-e43-t10, which owns the web's sources. Nothing changes here |
| At least two answers with a "now" word that he called answers or uniqueness, and none graded 2 or 3 left out | The PM may add those answers to the rule |

No result makes a window shorter.

**What it can't show:**
- **That no useful article is dropped.** The coach gave articles too old for the sentence a 0 from the start. So on a real
  uniqueness sentence, "none graded 2 or 3 left out" is partly true by construction. One that is left out would be a real
  warning.
- **The more telling figure** is the one for sentences read as uniqueness that the coach called something else. There he
  had less reason to mark an old article down, so a 2 or 3 left out is evidence that the rule hides good articles.
- **The worth of ungraded articles.** He graded 450 rows, and the searches hold more. They are counted apart.
- **Whether the recent articles are better,** or what a source would send if asked again.

**The held-out sentences stay unread.** The grades file holds all 20 sentences, so the script drops those six before it
counts. The cost is 6 sentences of 20, and no check of the rule on sentences it wasn't chosen with. The coach's own find
(ac5) is then the only fresh check.

**There may be very few sentences about now.** Spread evenly over the five needs of a DA, 14 sentences would give about 3.
That is a guess. If none of them loses a useful article, this is what it still allows:

| Sentences about now | True share that could lose one, at 95% |
|---|---|
| 3 | up to 63% |
| 4 | up to 53% |
| 6 | up to 39% |
| 10 | up to 26% |

**With under four, I advise the PM** not to choose or change a window by the count. It can still stop the build, by the rows
above. Otherwise the coach's own limits stand, because they are his rule and not our finding. After ten real finds about
now, `add_up_finds.py` can show how much was left out and how often the limit was widened.

**What it prints and touches:** counts alone. It prints no sentence or its number, and no title, link or date of an
article. It asks no model and no source, and writes nothing in the private folder. It stops if the code, the taxonomy or
the script differs from the commit the PM has read, as v1-e43-t09's count does.

### 8. The live check

**It is not needed before the build,** unless a sentence about now has too few left at one year.

**What it would ask:** for each such sentence, the saved queries again, with the first limit as the date. Nothing is read by
a model, because the queries are saved. The news feeds and CRS are not asked: they answer newest first, so their saved
answers already hold what they would send.

| Calls for a sentence with four queries | LD | Policy |
|---|---|---|
| OpenAlex, all queries in one request | 1 | 1 |
| Crossref | 4 | 4 |
| Semantic Scholar | 4 | 4 |
| GovInfo | 4 | 4 |
| Google News | 4 | 4 |
| Federal Register | not asked | 4 |
| **In all** | **17** | **21** |

- **For four sentences, two from each event:** 76 calls, and at most 108 if Crossref and Semantic Scholar refuse every
  query once. About two minutes.
- **Cost: $0.** The sources are free, and no model is asked.
- **If the sentences were read again,** each reading has cost about $0.0032. The most the budget guard could allow is
  $0.025 for LD and $0.030 for Policy, at Haiku 4.5's prices in `config/model_pricing.yaml`.
- **It would print** how many articles inside the limit each source sent, how many of them are new, and how many have no
  date. It needs a small script, built only then. The operator runs it, and not on a Wednesday.

**ac5 is the coach's one find** after the build. v1-e43-t02 measured the middle cost of a find that cut at about $0.15.

### 9. The build

**Step 1, after the ruling and v1-e43-t09's merge: the rule and the count.** Nothing is connected to a find yet.

| File | Change |
|---|---|
| `application/age_limit.py`, new | The rule, the dates, the leaving out and the widening |
| `tests/evals/find_set/old_articles.py`, new | The count |
| `scripts/find_test_set.py` | A command, `count-old-articles` |

The count uses the same rule that would be built.

**Step 2, after the count, the second ruling and v1-e43-t02's paid run:** that run is the baseline, and this changes what
finds list.

| File | Change |
|---|---|
| `federated_search_types.py` | A search request can carry an age limit, and the outcome says what was left out. Without one, both are as today |
| `federated_ranking.py` | The rank stage leaves the old ones out after scoring, before the cut to 20 |
| `federated_search.py` | Passes the result on |
| `commands/find.py` and its presenters | The limit, `--since` and the lines |
| `cut_jobs/runner.py` | The same limit for a web cut, and its log line |
| `find_stages.py`, `add_up_finds.py` | How many were left out for age, and whether the limit was widened |
| The job's record, its store and its page | The web's sentences |
| `docs/guides/find-the-card.md`, a smoke check | The coach's guide, and `--since` |

**One place for both.** `find` and the web cut each make one search request from the reading (`find.py:180`,
`runner.py:382`). Both would get the limit from the same function, so they can't differ.

**The tests, each shown failing first:**

| Test | Shows |
|---|---|
| Every need in the taxonomy, no need, and a reading that fell open: only uniqueness has a limit | The rule |
| Dates at the limit: a day, a month, a year, January 1, no date | No article is left out by a rounded date |
| 10 left, 9 left, none in five years | The number, the widening and the order |
| A find about now lists none that is older, and prints how many | ac2 |
| `--since` wins over the limit, and is never widened | Part 3 |
| A web cut and a find with the same reading and sources list the same articles | ac4 |
| A job's record from before the change still opens, and the page has the coach's words | ac4 |

**How ac3 is shown.** One made-up search with old, new and undated articles is run for every need that isn't about now, for
no need and for a fallen-open reading. The expected list is written by hand. The requests to the sources must also be the
same as today. This passes before the change, so it is shown to fail on a planted fault: a limit given to links. The
older tests that pin a find's order stay as they are.

## Borders with other tasks

- **v1-e43-t06 (whether age counts in the score).** Neither task makes the other needless. A lower score only moves an old
  article down, and a find can try 40. If t06 takes age out of the score, this limit is all that keeps old articles away
  from a sentence about now. t06 also has to say for which sentences age counts, and it can use this task's rule.
- **The find test set's score** replays today's ranking with no age limit, so 0.561 stays true. If a later task scores a
  list with the limit, articles from below rank 20 move up. Any that nobody graded must be graded first.
- **v1-e43-t02 (where finds lose articles).** "Left out for age" stands before "found". In t02, found means every result
  handed to the walk, and these never are. So it is a count beside the stages and not a stage: ranked = left out for age +
  found. A line from before this change says nothing of it, which is not read as 0.
- **v1-e43-t09** is in review. I read its branch and changed nothing in it. Its step 3 also changes `find.py`, so it
  shouldn't be built beside step 2 here.
- **v1-e43-t10 (news on the web).** The web has no news source, so a web cut about now will have too few more often.
- **v1-e43-t18 (solvency).** A new solvency need with a window over a year gets no limit, with no change here.

## Questions for the PM

1. **The rule.** About now means a need with a window of a year or less, which is uniqueness alone? Nothing is left out
   when no need is named? *I recommend yes.*
2. **Answers.** No limit for now, with the "now" words measured by the count? *I recommend yes.* A wrong limit hides good
   evidence, and `--since` covers the rest.
3. **The limits.** One year, and 30 days for the politics DA, then wider? *I recommend yes.* They are the coach's.
4. **Where it acts.** After the search only, and asking the sources again only if the count and the live check show the
   need? *I recommend yes.*
5. **Too few.** Under 10 with a date, back to two and then five years, with older articles below newer ones?
   *I recommend yes.*
6. **`--since` on `find`.** For any sentence, winning over every limit? *I recommend yes.* The spec forbids leaving an
   article out for its age when the sentence isn't about now. Please rule that a date the coach types is allowed.
7. **The count.** As [part 7](#7-the-count) fixes it, with its reading table? *I recommend yes.* Please change the table
   now if you would read a result another way.
8. **The words** in [part 6](#6-what-is-printed-for-the-coach-to-approve). Will you put them to the coach?
   *I recommend asking now,* so that step 2 doesn't wait.
9. **The students' page.** May it say what was left out? *I recommend yes,* because the spec says a find must say so, and a
   student never sees the log. The packages would need `debate_core.integrations`, `debate_api`,
   `packages/debate_api/tests` and `tests/smoke`.
10. **The order.** Step 1 after v1-e43-t09 merges, and step 2 after v1-e43-t02's paid run? *I recommend yes.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `old-articles-left-out`: Old articles are left out | Not started | It waits for the PM's two rulings |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives the rule, the windows and the free count by event, and the PM rules before any code | NOT RUN | The rule, the windows and the count's design are here. The count itself comes after the ruling, and the operator runs it |
| ac2: a find about now lists nothing older than its window, says how many it left out, and widens | NOT RUN | Step 2 |
| ac3: any other find lists the same articles in the same order | NOT RUN | Step 2. Nothing in this branch can change a find |
| ac4: the command line and the web cut follow the same rule | NOT RUN | Step 2 |
| ac5: the coach runs one uniqueness sentence on dev | NOT RUN | The coach's, after the build |
| Node: `uv run pytest packages/debate_core/tests -k "find or claim_reading or ranking"` | NOT RUN | There is no code to test |

Checks on this report:

| Check | Result |
|---|---|
| `scripts/validate_specs.py` | OK: 943 files |
| `scripts/docs_index.py --check-descriptions` | every document has its description |
| `scripts/check_links.py` | OK |
| `scripts/check_command_blocks.py --base origin/dev` | OK |

No test suite was run, as the PM asked. Only this report changed.

## Files changed

This report alone. The commit that started the task set the Goal to `InProgress`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

- **The proposal has no figures from the saved searches.** The spec asks for the count in the proposal. The PM ruled that
  the count comes after the ruling on the design.
- **The spec's packages are too few for the students' page** ([question 9](#questions-for-the-pm)).
- **The node's command covers `debate_core` alone.** ac4's tests are also in `debate_cli` and `debate_workers`, and step 2
  would run those by name.

## Decisions and assumptions

- **What I read for the figures here:** the code, the taxonomy, and the reports of v1-e43-t01, t02, t09 and t13. I ran one
  offline script on the taxonomy to list the windows and the most a reading can cost. It is not in the repository.
- **PF is left out,** as the PM said.
- **A student's own card type is not used.** No type can be named on the page today. If one can later, a student's
  "uniqueness" would be a better sign than the model's.

## Operator follow-ups

None now. The count's command block comes with step 1.

## Follow-up work

- **A need for answers to uniqueness,** apart from other answers: v1-e43-t11, which owns how a sentence is read.
- **`search --argument --need` asks the sources for a window and doesn't check what comes back.** I have no sign that a
  source ignores the date. If the PM wants it checked, the same function could do it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
