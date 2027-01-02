# Session report: v1-e43-t16-a-find-about-now-leaves-out-old-articles

| | |
|---|---|
| Task | `v1-e43-t16-a-find-about-now-leaves-out-old-articles` — A find can be asked to leave out old articles |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t16-a-find-about-now-leaves-out-old-articles.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t16-a-find-about-now-leaves-out-old-articles.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t16-a-find-about-now-leaves-out-old-articles` |
| Session status | PARTIAL: step 1, `find --since`, is built. The web cut's half of ac4 and the coach's ac5 are open <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Step 1 is built: `find --since DATE`.** The debater gives a date. The sources are asked for it, and older articles that
still come are left out before the list is cut to 20. The find says how many, and never moves the date.

**With no date, a find is as it was.** It asks the same and lists the same articles in the same order. I pinned that on the
code from before the change (`88d84e1`). It prints one new line, which says that a date can be given.

**Not changed:** `search`, `search --auto-cut`, `daily` and the web cut. No prompt, pin or ranking weight changed. I made no
model call and no live request, and I didn't open the coach's folders.

**This merges as partial.** The Goal stays `InProgress`, because two things are open:
- **ac4's web half** is step 2, a second pull request.
- **ac5** is [the coach's one find](#the-coachs-check-for-ac5), after this is on dev.

**For the PM:** there is [one question](#questions-for-the-pm), on how a find ends when a source failed and nothing is
left. Part of the affected set was [left to CI](#checks).

## The PM's rulings of 2027-01-02

The PM accepted the proposal as it stood at `5a2d32e`, and ruled:

1. **The option alone.** No rule, no count, and no marks by the coach.
2. **If a rule ever comes back,** it is its own task, and one wrong call ends it.
3. **The suggested wording goes into the spec:** the title, ac1 to ac5, the forbidden line and the packages. The description
   and the plan's text change to match. A comment says that the PM ruled it. The task's id and file name stay.
4. **The sources are asked for the date,** and older articles that still come are left out. Undated articles that come are
   kept.
5. **Part 6's words hold for `find`, with one change:** with no date, `Left out for age` is not printed. With a date it
   always is, also when it is 0. The coach is being asked to approve the words, and the PM sends any change.
6. **The tool never moves the date.**

**The PM's conditions for step 1:**
- With no `--since`, the requests, the articles and their order are today's, and only the one line is new.
- `search`, `search --auto-cut`, `daily` and the web cut don't change, and a test shows that `search --since` gives what it
  gave.
- Older articles are left out before the cut to 20.
- A date is read as the latest day it can mean. Today is allowed. A date in the future, or one that isn't a date, is an error
  before anything is asked or paid for.
- With none left, the find ends as one that found nothing, and no model is asked to cut. Its line of counts is still
  written.
- The count stands beside the stages. An older line says "not recorded" and never 0. The line has no date, title or word of
  the sentence. `add_up_finds` shows it, and older lines still add up.
- The guide says when to give a date and which.
- v1-e43-t19 adds `--type` after this.

## What was built

| File | Change |
|---|---|
| `application/age_limit.py`, new | The latest day a date can mean, and leaving older articles out |
| `federated_search_types.py`, `federated_ranking.py`, `federated_search.py` | A search request can ask for that. Only `find --since` does |
| `commands/find.py`, `presenters/find_age_presenter.py` (new) | The option, its errors and its lines |
| `find_count.py`, `find_stages.py`, `finds_added_up.py`, `scripts/add_up_finds.py` | The count of articles left out |
| `docs/guides/find-the-card.md` | When to give a date, and which |
| The task's spec, and its two lines in `epic.yaml` | Ruling 3 |

**How it behaves where the rulings left room:**
- **`Only 6 articles are from ...`** counts articles with a date, and is printed under 10. Undated ones have their own line.
- **No article with a date is left, but undated ones are:** the find says that none was found from that date on, and goes on
  with the undated ones.
- **No source answered:** the find says how many it left out, and doesn't suggest an earlier date.
- **The line of counts:** a `find` with no date records 0. `search --auto-cut` and the web record nothing, so they are shown
  as "not recorded".
- **The report:** `claim.age_limit` has the date and the counts. It is there only when a date was given.
- **"Today"** is the day in UTC, as in the rest of the tool. In the United States that is never behind the local day.

## The coach's check for ac5

**After this is merged and the coach's Mac has a dev build with it.** One find about something current, in the coach's own
words or the made-up sentence below. The block stops on a Wednesday and if the installed build has no `--since`.

```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: not on a Wednesday; nothing was asked"
elif ! debate-research find --help | grep -q -- --since; then echo "STOP: this build has no --since yet; nothing was asked"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock > /dev/null 2>&1 && ! aws sso login --profile debate-dev-bedrock; then echo "STOP: the AWS sign-in failed; nothing was asked"
else DEBATE_ENV=dev DEBATE_MODEL_MODE=live debate-research find "The Senate is short of the votes to pass national health insurance" --topic policy-2026-27-nhi --since 2026-11-03 --cards 1 --max-cost 0.50 --output ~/Desktop/find-about-now.docx
fi
```

- **Cost:** about $0.15, which was the middle of six real finds (v1-e43-t02). `--max-cost` allows at most $0.50.
- **Time:** one to three minutes (estimated).
- **Good looks like:**
  - `Age limit: 2026-11-03, the date you gave.` is printed before the search, and `Left out for age:` after it, with a number.
  - No article in the list has a day before 2026-11-03. `2026`, `2026-11` and `undated` are allowed.
  - The coach says that the articles tried are recent enough to speak to the sentence.
- **Exit 8, with no card, can still be a pass.** ac5 is about how recent the articles are, and not about the card.
- **For the report, counts only:** how many were left out, how many were tried, and how many of those were recent enough. No
  title, link or sentence.

## The proposal

**This part is kept as the PM accepted it** at `5a2d32e`. Where it differs from
[the rulings](#the-pms-rulings-of-2027-01-02), such as `Left out for age: none` with no date, the rulings hold.

### The two fixes side by side

| | The option | The rule |
|---|---|---|
| Who decides that age matters | the debater | the need the model read, and the sentence's own words |
| Can it hide good evidence unasked? | No | Yes |
| Answers about now | covered | not covered |
| After an election or a new law | the debater gives its date | a year's limit still lets in articles from before it |
| A debater who forgets | gets today's list, and a line about the option | may be helped |
| Needs the coach's marks and a count | No | Yes |
| Can this test set show that it is safe? | nothing to show | No: at most 4 sentences |

**I recommend the option alone.** A rule can come later, with more sentences about now.

### 1. When a sentence is about now

**With the option, when the debater says so,** by giving a date.

**If there were a rule, two things would have to agree:**
1. The reading names a need whose window in the taxonomy is a year or less. Today that is uniqueness alone.
2. The sentence itself has one of these words: now, currently, today, already, this year, this month, this session, status
   quo. The list is fixed here, before any count.

| The need | A "now" word | What the find does |
|---|---|---|
| uniqueness | yes | Uses the limit |
| uniqueness | no | Leaves nothing out |
| anything else | yes or no | Leaves nothing out |
| none, or the sentence couldn't be read | yes or no | Leaves nothing out |

**Agreement is still not proof.** These sentences are made up:

| Sentence | The likely reading | The rule | Right? |
|---|---|---|---|
| "The Senate is short of the votes today" | uniqueness | about now | Yes |
| "Conventional deterrence in East Asia is eroding" | uniqueness, no word | nothing left out | No, but it does no harm |
| "Great powers no longer fight over trade today" | uniqueness, by mistake | about now | **No: it hides good evidence of any age** |
| "Kant's view of dignity still binds soldiers today" | framing | nothing left out | Yes |

The third kind is a real risk. v1-e43-t09 found 3 answers and 1 internal link read as uniqueness. An answer to uniqueness is
about now, but an answer to an impact isn't, and nobody has counted which these 3 were.

**Every family and need the model is offered** for LD and Policy (taxonomy 1.8.0). "Yes" means only that the need is one of
the two things that must agree:

| Family | Need | Arguments, LD | Arguments, Policy | Window today | Could be about now under the rule? |
|---|---|---|---|---|---|
| DAs and advantages | **uniqueness** | 12 | 9 | **1 year; 30 days for the politics DA** | **Yes, with a "now" word** |
| | link | 12 | 9 | 5 years | No |
| | internal link | 12 | 9 | 5 years | No |
| | impact | 12 | 9 | any age | No |
| | answers | 12 | 9 | 5 years | No |
| Framing | framework good, answers | 4 | 2 | any age | No |
| Theory | interpretation, standards, voters, answers | 1 | 0 | any age | No |
| Counterplans | solvency, net benefit, answers | 0 | 5 | 5 years | No |
| | competition | 0 | 5 | any age | No |
| Kritiks | link | 0 | 10 | 5 years | No |
| | impact, alternative, framework, answers | 0 | 10 | any age | No |

### 2. Answers

**The reading can't tell an answer to uniqueness from an answer to an impact.** It has one need, `answers`, for both, and
v1-e43-t09 found that it named none of the coach's 6 answers as one.

**With the option this stops mattering.** The debater knows which one they are writing:

| A made-up answer | It answers | The debater |
|---|---|---|
| "The economy is already in a recession" | uniqueness | gives a date |
| "A recession does not lead to war" | an impact | gives none |

Under the rule, answers get no limit.

### 3. The date

**`find` gets `--since YYYY-MM-DD`,** as `search` has. It works for any sentence.
- **After an election or a new law,** the debater gives its date. The tool never guesses what changed.
- **At any other time,** the guide suggests a year back, which is the coach's own window for uniqueness, and a month back for
  the politics DA.
- **The date is never moved.** If few articles are left, the find says so, and the debater can give an earlier one.

**One option, and not a second one such as `--recent`.** A plain "recent" needs a length that we would choose, and a year is
too long after an election.

**The students' form gets the same date,** empty by default. Students make their finds there, so the option would
otherwise miss them. It is used only when the site searches for an article, and not when the student gives a link.

### 4. Where the limit acts

**In both places: the sources are asked for the date, and older articles that still come are left out.** The debater asked
for recent articles, and asking the sources brings some that today's search never sees.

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

**Two limits of this, for your ruling:**
- **Some undated articles are lost.** Three sources drop them in our own code, as they do for `search --since`. The code
  can't say whether the other five send them when they are given a date. Any that come are kept, and the table already shows
  them as `undated`.
- **The count isn't every old article.** A source can't tell us what it didn't send, and the three that filter here don't
  count what they drop. So the printed line says what it counts.

**The other way** is to ask the sources what they are asked today and only leave the old ones out. Every undated article
stays and the count is whole, but it brings no new recent article. I'd choose it only if losing undated articles matters
more to you.

**What "older" means.** An article is left out only if the latest day its date can mean is before the date given:
- A date with only a year counts as December 31, and one with only a month as that month's last day.
- January 1 with no stated precision counts as the whole year, because OpenAlex's dates come without a precision.

**Age in the score** then works as in `search --since`: by where the article stands between the date and today.

### 5. Too few left

**With the option, nothing widens.**

| What is left | What the find does |
|---|---|
| 10 or more | Goes on |
| 1 to 9 | Goes on, and says that an earlier date would bring more |
| None | Ends as a search that found nothing, and says the same |

Ten is the most articles that a web cut asks for (`cut_jobs/limits.py:131`).

**Under the rule,** the limit would be the coach's year, or 30 days for the politics DA. With under 10 dated articles
inside it, it would go back to 2 years and then 5, and older articles would stand below all the newer ones.

### 6. What is printed, for the coach to approve

**`find` with a date,** for the made-up sentence "Conventional deterrence in East Asia is eroding":

```text
Argument: deterrence (Deterrence)
Need: uniqueness (Uniqueness)
Age limit: 2026-01-02, the date you gave.
Queries: conventional deterrence eroding East Asia | East Asia military balance shift
Ranked 20 sources (complete)
Left out for age: 4 older articles. The sources were asked only for newer ones, so most old articles never came.
```

| When | The line |
|---|---|
| No date was given | `Age limit: none. If your sentence is about how things stand now, add --since and a date.` |
| No date was given, after the search | `Left out for age: none.` |
| Few are left | `Only 3 articles are from 2026-11-04 or later. An earlier date would bring more.` |
| None is left | `No article from 2026-11-04 or later was found. Try an earlier date.` |
| Some have no date | `No date: 3 articles. They were kept. Check when they were written.` |

`Left out for age` is printed by every find that searched. The report's `claim` gets the same facts.

**The students' form,** under the link:

| | Words |
|---|---|
| Label | `Only articles from this date on (optional)` |
| Help | `Use this if your sentence is about how things stand now. Leave it empty for articles of any age.` |

**The job's page,** only when a date was given. The worker's log line always has the count.

| When | Words |
|---|---|
| Always | `You asked for articles from January 2, 2026 or later. 4 older ones were left out.` |
| None was found | `No article from January 2, 2026 or later was found. Try an earlier date.` |
| The card's article has no date | `The search had no date for this article. Check that it is recent.` |

### 7. The count

**If you choose the option alone, I recommend not making this count.** It could end the rule, but no result of it could
start the rule. It would still need a page, two commands and the coach's time. It is fixed here in case you want it.

#### The coach's question

**One question for each of the 14 tuning sentences:**

> **Is this sentence about how things stand right now, so that an article over a year old couldn't support it?**
>
> `About now`   `Not about now`
>
> If you aren't sure, choose "Not about now".

The year is in the question because it is the rule's limit. So a wrong "about now" means exactly that the rule would hide
articles the coach would use.

**How the marks are taken:**
- **On a small page** in the private folder, like the grading page. It opens from the disk and asks no network anything. A
  command takes the answers in and makes the second copy.
- **It shows the sentence alone:** not the need, the card type, an article or a grade.
- **Once, and before any figure.** The count stops unless all 14 are marked, and the command refuses a second set.
- **The held-out sentences are not shown.**
- **It takes under five minutes,** by the 23 seconds a graded row took.
- No sentence, number or mark goes into a chat or the repository. The count prints the marks' digest.

**The marks aren't blind.** The coach has graded these sentences' articles and may know v1-e43-t09's figures.

#### What is counted

**The data:** the 14 tuning sentences, 7 LD and 7 Policy, and the completed searches. Age is measured from the time of each
saved search. The newest grades are used, and their version and digest are printed.

**First table: how often "about now" is the coach's,** for LD, Policy and both:

| What calls it about now | Called | The coach agrees | **Wrong: the coach says not** | Missed: the coach's, not called |
|---|---|---|---|---|
| **The rule: uniqueness and a "now" word** | | | **decides** | |
| Uniqueness alone | | | shown only | |
| A "now" word alone | | | shown only | |

The last two rows show which half went wrong. Neither can be built from this count.

**Second table: age,** by event, at 30 days, 1 year, 2 years and 5 years. It is printed three times: for the sentences the
coach marked about now, for those marked not, and for those the rule calls about now.

| Line | Counts |
|---|---|
| Listed articles older than the window | of the first 20 |
| Found articles older than the window | of all found, after duplicates are merged |
| Articles with no date | listed, and found |
| Dated January 1 with no precision | found |
| Sentences with too few left: under 10 found articles with a date inside | with all sources, and with the web's four |
| Older articles by grade | 2 or 3; 0 or 1; not graded |

#### How it is read, fixed now

**One sentence wrongly called about now ends the rule.** It doesn't end the task, because the option doesn't rest on the
rule. If you make the rule this task's only fix, that one sentence ends the task as a recorded miss.

| The count shows | Then |
|---|---|
| The rule calls one sentence or more about now that the coach marked not | The rule is ended. The option alone is built |
| The rule calls none about now | It has nothing to show for it. The option alone is built |
| It calls one or more, all rightly | It is **not** built on this. It may come back as its own task, with more sentences |
| Articles graded 2 or 3 over a year old, on sentences marked not | This is what wrong calls would hide. It is reported, and decides nothing |
| The same, on sentences marked about now | The mark and the grade disagree. It is reported, and the guide then doesn't suggest a year |
| Too few left at a year, on a sentence marked about now | The guide says that a year may bring few articles |

**Why one, and why a clean result isn't enough.** The rule can call at most 4 sentences, and fewer if some of those 4 are
held out or have no "now" word:

| Sentences called, none wrong | Chance of that if a quarter of its calls are really wrong | True share wrong it still allows, at 95% |
|---|---|---|
| 3 | 42% | up to 63% |
| 4 | 32% | up to 53% |
| 11 | 4% | up to 24% |

So it takes 11 calls with none wrong to say that under a quarter are wrong. At 4 in 20, that is about 55 sentences.

**With under four sentences marked about now,** the second table is a description too, and no window should be chosen by it.

#### What it can't show

- **That no useful article is dropped.** The coach gave articles too old for the sentence a 0 from the start. So on
  sentences marked about now, "none graded 2 or 3 is left out" is partly true by construction.
- **The more telling figure** is for the sentences marked not. There the coach had no reason to mark an old article down, so
  each 2 or 3 over a year old is a good article that a wrong call would hide.
- **The worth of ungraded articles.** They are counted apart.
- **What a source would send** if it were asked for the date. So it doesn't measure the option.
- **Anything about the held-out sentences.** The grades file holds all 20, so the script drops those six first. The cost is
  6 sentences of 20, and no check on sentences the rule wasn't chosen with.

**What it prints and touches:** counts alone. It prints no sentence or its number, and no title, link or date of an
article. It asks no model and no source, and the count writes nothing in the private folder. It stops if the code, the
taxonomy or the script differs from the commit the PM has read, as v1-e43-t09's does.

### 8. The live check

**None is needed before the build.** A find with a date asks the same sources about as many calls as one without.

**ac5 is the check:** the coach runs one sentence about now on dev, with a date. It is one find, and v1-e43-t02 measured the
middle cost of a find that cut at about $0.15.

**If you want to know sooner what the sources send,** the operator can ask the saved queries of four sentences again with a
date: 76 calls, at most 108 with retries, about two minutes and $0, because no model is asked. It needs a small script.

### 9. The build

**Step 1: `find --since`.** It can start after your ruling. A find without a date doesn't change, so it doesn't disturb
v1-e43-t02's baseline.

| File | Change |
|---|---|
| `application/age_limit.py`, new | What "older" means, and leaving those out |
| `federated_search_types.py`, `federated_ranking.py` | A search can ask that older articles be left out before the cut to 20, and the outcome says how many |
| `commands/find.py` and its presenters | `--since` and the lines |
| `find_stages.py`, `add_up_finds.py` | How many were left out for age |
| `docs/guides/find-the-card.md`, a smoke check | When to give a date, and which |

**Step 2: the students' form.** It is a second pull request, because it touches the tub.

| File | Change |
|---|---|
| `cut_jobs/record.py`, `service.py`, `runner.py` and the job's store | The job keeps its date and searches with it |
| The form and the job's page in `debate_api` | The field and the words |

**The tests, each shown failing first:**

| Test | Shows |
|---|---|
| Dates at the limit: a day, a month, a year, January 1, no date | No article is left out by a rounded date |
| A source that sends older articles anyway: none is listed, and the count is right | ac2 |
| 10, 3 and 0 left | The lines, and that the date is never moved |
| A web cut and a find with the same date and sources list the same articles | ac4 |
| A date in the future, or one that isn't a date, is refused on both | Plain errors |
| A job's record from before the change still opens | ac4 |

**How ac3 is shown.** One made-up search with old, new and undated articles is run with no date, for a sentence read as
uniqueness, one read as an answer and one that couldn't be read. The list is written by hand, and the requests to the
sources must be today's. This passes before the change, so it is shown to fail on a planted fault: a limit given to
uniqueness.

**If you choose the rule as well,** it needs the marks and the count first, as its own step after v1-e43-t09 merges: a page,
`tests/evals/find_set/old_articles.py`, and two commands in `scripts/find_test_set.py`.

## What the spec would say

If you choose the option alone, I suggest this wording. I haven't edited the spec.

| Part | Suggested wording |
|---|---|
| Title | A find can be asked to leave out old articles |
| ac1 | The proposal compares a rule that guesses with a date the debater gives, and the PM rules before any code. |
| ac2 | A find given a date lists no article dated before it, says how many older ones it left out, and never moves the date, by tests shown failing first. |
| ac3 | A find given no date lists the same articles in the same order as before, by test. |
| ac4 | The command line and the web cut take a date and follow it the same way, by test. |
| ac5 | The coach runs one sentence about now on dev with a date, and the articles tried are recent enough to speak to it. Counts only in the report (coach). |
| Forbidden | "An article left out for its age when the debater gave no date" in place of "... when the sentence is not about now" |
| Packages to add | `debate_core.integrations`, `debate_api`, `packages/debate_api/tests`, `tests/smoke` |

## Borders with other tasks

- **v1-e43-t06 (whether age counts in the score).** Neither task makes the other needless. A lower score only moves an old
  article down. With the option alone, a find without a date still relies on the score, so t06 matters more than before. If
  it makes age count only for sentences about now, it needs a way to know which those are, and v1-e43-t09 shows that the
  need alone isn't one.
- **v1-e43-t02 (where finds lose articles).** "Left out for age" stands before "found", because those articles never reach
  the walk. So it is a count beside the stages and not a stage. It is none on every find without a date. A line from before
  this change says nothing of it, which is not read as 0.
- **v1-e43-t09** is a recorded miss, and its step that would have changed `find.py` is not built. So nothing there blocks
  step 1. I read its branch and changed nothing in it.
- **v1-e43-t10 (news on the web).** The web has no news source, so a web cut with a late date will often find few articles.
- **v1-e43-t11 (how a sentence is read).** A better reading of "about now" belongs there.
- **v1-e43-t18 (solvency)** changes nothing here.

## Questions for the PM

The seven questions of the proposal are answered by [the rulings](#the-pms-rulings-of-2027-01-02). One is new:

1. **A source failed, and nothing is left after the date. How should the find end?** Today a find whose search was partial and
   found nothing ends with exit 8 and writes a report. One whose sources all answered ends with exit 7 and writes none. I
   kept both, so `--since` ends as each does today. In both, no model is asked to cut and the line of counts is written.
   *I recommend keeping it:* exit 7 says that every source answered, and that would not be true.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `old-articles-left-out`: Old articles are left out | Partly done | The command line is done. The web cut and its form are step 2 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal compares a rule with a date the debater gives, and the PM rules before any code | PASS | The proposal at `5a2d32e`, ruled on 2027-01-02. The first code is `88d84e1`, after it |
| ac2: a find given a date lists no older article, says how many it left out, and never moves the date | PASS | `test_find_since.py` and `test_age_limit.py`, [failing first](#shown-failing-first) and then passing |
| ac3: a find given no date lists the same articles in the same order | PASS | `test_a_find_with_no_date_asks_and_lists_what_it_did_before_there_was_one`: pinned and passing at `88d84e1`, before the change, and since |
| ac4: the command line and the web cut take a date and follow it the same way | NOT RUN | The command line takes one. The web cut is step 2 |
| ac5: the coach runs one sentence about now on dev with a date | NOT RUN | [The coach's](#the-coachs-check-for-ac5), after the merge |
| Node: `uv run pytest packages/debate_core/tests -k "find or claim_reading or ranking"` | PASS | 551 passed in 40 s |

## Shown failing first

**ac3's test was written first** and passes on the code before the change, in its own commit (`88d84e1`). It covers a
sentence read as uniqueness, one read as an answer, and one that couldn't be read. Its lists were read off that code.

**The other tests were run on a skeleton** that takes `--since` and leaves nothing out, says nothing, counts nothing and
refuses nothing. 10 failed for that reason. The rest are the rounding of dates, older tests, and a word that isn't a date,
which the option itself refuses.

**Then one fault at a time,** each in its own copy of the repository. With no fault, all 25 pass.

| Planted fault | Caught by |
|---|---|
| **Uniqueness gets a year's limit with no date given** (the one the PM asked for) | ac3's test, for uniqueness alone |
| The sources are not asked for the date | `test_a_find_with_a_date_asks_for_it_...` |
| Dates are not rounded | the same: the article from "2026" is lost |
| Undated articles are left out | three tests |
| Older ones are left out after the cut to 20 | `test_only_a_request_that_asks_for_it_...` |
| Every search leaves them out, `search --since` too | the same |
| An older line counts as 0 | `test_many_finds_are_added_up_...` |
| `Left out for age: 0` is not printed | `test_a_date_of_today_...`, where nothing came |
| A date in the future is taken | `test_a_wrong_command_line_exits_2_...` |

## Checks

**The affected set is 488 files, and the run was stopped at its 600-second limit.** 14,653 of its 15,231 tests had passed and
none had failed. The ranking and the search's types are read by most of the tests, and the machine was busy. So I then ran
the files closest to the change by name, and they all pass.

| Check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | Stopped at 600 s: 14,653 passed, 0 failed, 578 not run, and no slow test started |
| The node's command, `packages/debate_core/tests -k "find or claim_reading or ranking"` | 551 passed |
| `test_find*.py`, `test_search*.py`, `test_daily_command.py`, the find test set's commands, and the smoke checks of find and search | 386 passed |
| `test_age_limit.py`, `test_federated*.py`, the cut job's runner and its parity with `find`, `test_add_up_finds.py`, `tests/evals/find_set` | 611 passed |
| `ruff check .`, `ruff format --check .`, `pyright` (the whole project) | clean |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept; OK |
| `validate_specs.py`, `docs_index.py --check-descriptions`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |

**Left to the pull request's CI:** the 578 tests the run didn't reach, the tests marked slow (they start after the others, so
none ran), the rest of `tests/smoke`, and the CLI's `bucket_mode`
tests. CI must be green before the merge.

## Files changed

[What was built](#what-was-built) has the code. The tests are `test_find_since.py` and `test_age_limit.py` (new),
`test_find_command.py`, `test_add_up_finds.py` and the smoke check `test_find_smoke.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 5 tests (15 cases), and 2 cases in an older test | 0 | 2.5 |

Older tests changed only where the one new line is printed, and in the lists of options.

## Deviations from the spec

- **Two lines of `epic.yaml` changed.** The epic's own plan said that this task's find decides what is about now. Ruling 3
  asks that no line still says so.
- **The node's command covers `debate_core` alone.** The tests in `debate_cli` and `scripts` were run by name.

## Decisions and assumptions

- **Older articles are taken out after scoring.** So every score is what `search --since` gives, and only the places change.
- **Three sources drop older and undated articles in our own code.** Those are not in the count, as part 4 of the proposal
  says. The printed line and the guide say what the count covers.
- **Lines of counts stay version 1.** Older lines are read as before. A build from before this can't read a new `find` line.
- **Room for `--type`** (v1-e43-t19): the date is its own option and its own argument to the search. Nothing here reads the
  card's type.

## Operator follow-ups

- [The coach's check for ac5](#the-coachs-check-for-ac5), after the merge and a dev build.

## Follow-up work

- **Step 2: the web cut and its form,** in this task.
- **A rule for sentences about now** would be its own task, by ruling 2.
- **`search --since` asks for the date and doesn't check what comes back.** It didn't change here. I have no sign that a
  source ignores the date.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (step 1, partial: ac4's web half and ac5 stay open)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2027-01-02, on commit `64d6633`

**Notes:**

- **The question: keep it.** When a source failed and the date leaves nothing, the find ends with exit 8 and its report. Exit 7
  says that every source answered, and that would not be true.
- **The words:** the coach approved all six lines for `find` on 2027-01-02. I compared them with the code. The singular forms
  are fine.
- **With no date, nothing else changes.** The test for it was pinned on the old code in its own commit, and it fails when
  uniqueness alone gets a year's limit.
- **Joined with dev at `7dddcc43`** there is no conflict. I planted 17 faults in the joined code and 15 were caught.
  Two small ones were not: saying "Only ... articles" at exactly ten, and counting the articles past the first
  20. Step 2 adds both cases to tests that exist.
- **The stopped run is covered.** The pull request's CI chooses the same affected set and has no 600-second limit, and a
  separate job runs its slow tests. So CI runs the 578 tests that this run didn't reach. CI must be green before the merge.
- **The two lines of `epic.yaml`** are right to change.
- **ac5's check is good as written.** It needs a dev build that has `--since`, so the PM gives a block that installs one first.
- **Step 2 is next,** the date on the students' form. It starts after this merges, from a prompt that the PM writes.
