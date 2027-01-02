# Session report: v1-e43-t02-each-find-reports-its-stages

| | |
|---|---|
| Task | `v1-e43-t02-each-find-reports-its-stages` — Each find reports how many articles it found, opened, was refused and cut, with time and cost |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t02-each-find-reports-its-stages.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t02-each-find-reports-its-stages.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t02-each-find-reports-its-stages` |
| Session status | COMPLETE: both parts are built, and the run and the hand check (ac4) were made on 2027-01-02 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Both parts are built, and the one run is done (PM's note, 2027-01-02).** Part 1 merged in #1324. This branch holds part 2: the
one run over the test sentences, the hand check and [the page of counts](../data/find-stages.md). All 20 finds finished for $1.81. What the
session wrote below, before the run, is unchanged. The result is in the [last PM review](#pm-review-2).

**Part 2, 2027-01-01** ([below](#part-2-the-one-run-and-the-hand-check-2027-01-01)):

- **The run** hands each saved search's ranking today to `find`'s own cutting code, and stops each find where the web stops. It
  searches nothing. It can't cost more than $3.00 over every paste, and never pays twice for a finished sentence.
- **It isn't likely to stop early:** about $2.20 for all 20 sentences, and all 20 finish in at least 94 of 100 tries (estimated).
- **The hand check** asks one question a page in a Chrome Incognito window. Closing the window loses no answer.
- **Five blocks** are ready for the PM to read. They were rehearsed offline with invented sentences.
- **One question for the PM:** the coach's approval of the [few other words on the page](#the-hand-checks-words-for-the-coach-to-approve).

**Part 1, 2026-12-30:**

- **`find` and `search --auto-cut`** put a `stages` block in their report and add the same line to a file in the data
  folder. The line says where each article ended, the seconds and dollars of each part, and why the find ended.
- **The web's cut** writes that line to the worker's log. The job's record and the card's files are unchanged, and only
  the worker needs a deploy.
- **`scripts/add_up_finds.py`** adds many finds up, with the command line and the web in two columns.
- **No find changes.** Measured or not, and with the measuring broken, the same made-up finds give the same entries,
  cards and model calls.
- **The two questions** were answered in the PM's review: both as built.

I made no live request or model call, and opened none of the coach's reports or sentences.

## Part 2: the one run and the hand check, 2027-01-01

Built, and nothing has been run. The PM's rulings 6 to 9 hold, with a limit of $3.00 for the whole run.

| Where | What |
|---|---|
| `scripts/run_find_test_set.py` | The commands: `run --dry-run`, `run --execute`, `hand-check`, `import-answers`, `write-page` |
| `tests/evals/find_set/find_run.py` | The run. It hands each saved search's ranking today to `find`'s own cutting code, and puts the web's stop (10 asked for, 3 cut) around it |
| `tests/evals/find_set/hand_check.py`, `hand_check.html` | The hand check's page |
| `tests/evals/find_set/find_run_page.py` | The page of counts, `docs/data/find-stages.md`. Only the command writes it, so it isn't in this branch |

No file of `find`, `search`, the web, v1-e43-t01's commands or the grading page is changed. The three tests from part 1's review
are in `232d532`. Each fails when its code is broken in the way the review named.

### The blocks

One at a time, in this order, from this worktree. Keep the worktree until the page is written. Only block 2 costs anything.

**If the branch is synced before the run,** and dev brought a change to the cutting code, block 2 stops. The PM then reads the change
and names the new commit in the block.

#### Block 1: the dry run

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t02-each-find-reports-its-stages && .venv/bin/python scripts/run_find_test_set.py run --dry-run
```

- **Time and cost:** seconds, $0.
- **Last line on success:** `DRY RUN: nobody was asked anything`
- **Above it:** the sentences still to do by number, the limits, the pins, and what the run has cost so far.
- **A stop leaves** everything as it was.

#### Block 2: the paid run

It stops if the script or the cutting code differs from `dca100c`. Then it does the dry run again, signs in to AWS if needed, and
keeps the Mac awake while it runs.

```bash
if ! cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t02-each-find-reports-its-stages; then echo "STOP: the worktree is not there; nothing was asked"
elif ! git diff --quiet dca100c -- scripts/run_find_test_set.py tests/evals/find_set packages/debate_core/src packages/debate_cli/src config prompts uv.lock; then echo "STOP: the script or the cutting code is not what the PM read; nothing was asked"
elif ! .venv/bin/python scripts/run_find_test_set.py run --dry-run; then echo "STOP: the dry run failed; nothing was asked"
elif ! aws sts get-caller-identity --profile debate-dev-bedrock > /dev/null 2>&1 && ! aws sso login --profile debate-dev-bedrock; then echo "STOP: the AWS sign-in failed; nothing was asked"
else caffeinate -i .venv/bin/python scripts/run_find_test_set.py run --execute --max-cost 3
fi
```

- **Time:** 20 to 40 minutes (estimated). Ctrl-C is safe.
- **Most it can cost:** $3.00 for the whole run, every earlier paste counted. About $2.20 is likely (estimated).
- **Last line on success:** `FINISHED: 20 of 20 finds`
- **If the last line starts with `NOT DONE`,** a model didn't answer, no site answered, or dev's daily limit refused a call. The line
  that starts with `stopped:` says which. Paste the block again.
- **If it starts with `STOPPED AT THE LIMIT`,** don't paste it again, and tell the PM. Blocks 3 to 5 work on the finds that finished.
- **If it starts with `STOP`,** it says why. If the same `STOP` comes twice, tell the PM.
- **It refuses:** a Wednesday in Chicago (checked again before each sentence), any `DEBATE_` variable, a second copy of itself, a
  missing or changed saved search, a split that isn't the committed one, grades that aren't imported, a limit above $3.00, a checkout
  without the four tasks, a missing key, and other prompts or models than the finished finds had.
- **A stop leaves** every finished find, which is never paid for again. The find under way is cut again next time, and what it had
  cost still counts.

#### Block 3: the hand check

It opens the page in a Chrome Incognito window.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t02-each-find-reports-its-stages && .venv/bin/python scripts/run_find_test_set.py hand-check
```

- **Time and cost:** 10 to 20 minutes for 20 to 35 pages (estimated), $0.
- **Last line on success:** `ANSWERED: N of N pages`, with the same number twice. It comes after **Finish** is pressed on the page.
- **A stop leaves** every answer given so far. To go on after closing the window, press Ctrl-C and paste the block again.

#### Block 4: the import

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t02-each-find-reports-its-stages && .venv/bin/python scripts/run_find_test_set.py import-answers
```

- **Time and cost:** seconds, $0.
- **Last line on success:** `IMPORTED: the answers are kept`. The lines above it count the answers for each class, and say that the second copy
  of the private folder was made.
- **A stop leaves** the answers as they were. It refuses while a page has no answer.

#### Block 5: the page, and the check for private words

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t02-each-find-reports-its-stages && .venv/bin/python scripts/run_find_test_set.py write-page && .venv/bin/python scripts/find_test_set.py check-private-words
```

- **Time and cost:** under a minute, $0.
- **Last line on success:** `CLEAN: 0 private words in the branch`. The line `WRITTEN: docs/data/find-stages.md, counts alone` comes first.
- **A stop leaves** the page written or not. Nothing may be committed or pushed until the last line is `CLEAN`.

### The cost, again

**It is not likely that $3.00 stops the run early.** All 20 sentences finish in at least 94 of 100 tries (estimated). I recommend
keeping $3.00. If the run does stop there, count the finds that finished and say how many on the page. It already does.

| | Figure | |
|---|---|---|
| Choosing the passage, `card.select` 1.2.0 on Sonnet 5.5 | $0.034 a call, 292 calls. In finds $0.031, 32 calls | Counted |
| Underlining, `card.markup` 2.2.0 on Sonnet 5.6 | $0.032 a call, 179 calls | Counted |
| The cite, `cite.choose` 1.1.0 on Haiku 4.5 | $0.0035 a call, 122 calls | Counted |
| The cite's second call | In 44 of the 122, at $0.0050. So about $0.005 a card in all | Counted |
| All 20 sentences | $1.70 to $2.30 likely, over $2.04 to $2.59 one time in ten | Estimated |
| What the guard sets aside before a choosing call | $0.20 usually, $0.44 one time in ten, $0.75 at most | Estimated |

- **The working.** I drew each of 18 cases 4,000 times from the counted calls, with the run's own stops. The cases differ in how many
  articles open (30%, 50% or 80%), how many of those support the sentence (20%, 50% or 70%), and whether the choosing calls are
  those of finds or of all work. I assumed that 70% of cards verify and that one underlining in ten is asked for again.
- **`cite.choose` 1.1.0 changes little.** It adds about a tenth of a cent a card. Dev had it from 2026-12-25, and the first estimate already
  held one cite call at $0.004. What that estimate lacked is the second call.
- **Why the range is wide.** The two saved finds that say so opened 7 of 13 and 12 of 40 articles (counted). That is too few to know the share.

### The hand check's words, for the coach to approve

The page asks the PM's question for each article, with its three answers. The article's own title is its link. Nothing says which
class the tool gave. These are the only other words:

| Where | Words |
|---|---|
| Tab and heading | Hand check |
| Count | 2 of 3 answered |
| When an answer can't be kept | That answer was not kept. Paste the block again in Terminal. |
| Button, once every page is answered | Finish |
| After Finish | Every answer is kept. You can close this window. |
| In Terminal | If no window opens, open an Incognito window in Chrome and go to (the address) |

**The page is served by the command, and isn't opened as a file.** Chrome forgets what an Incognito page stored when its last window
closes, so a file's answers would be lost. Each answer is written to the private folder before the page counts it. The address works
only on this Mac, has a random part, and ends with the command.

### What the figures mean

- **Ten articles and three cuts stop a find, and the web's clock and its $0.75 limit for a job don't.** A time limit would make the counts
  depend on the day.
- **A sentence isn't finished, and is cut again, when a model doesn't answer, no site answers, or a limit refuses a call.** So
  "a model call failed" on the page counts only refused requests and unusable answers.
- **A card's cite may ask Crossref or arXiv,** as `find` does. That isn't one of the ten articles.
- **The seconds of reading and searching come from the recording,** and the page says so. The searching's are its slowest source's. The
  reading's seconds and dollars can't be split by event.
- **v1-e09-t21's second part isn't in this checkout** (counted from the commits). The dry run and the page both say so. The page names it
  from the checkout as it was when the run began.
- **Held-out results** are in the totals by event, and in the one count of sentences with nothing to find.
- **Nothing is added to dev's own file of finds.** The usage log does get the run's calls, as for any paid command.

### What the tests show

Eight tests of the run and its page (17 cases), one browser test, and the three first tests. None asks a network or a model.

| Behavior | Shown by |
|---|---|
| Order, the web's stop, a second paste, private files, the throwaway store, the page's figures | `test_the_run_cuts_each_sentence_once_with_the_webs_stop_and_its_page_holds_counts_alone` |
| The limit over every paste, and no finished sentence paid for twice | `test_the_limit_holds_over_every_paste_…`, and the two tests after it |
| A sentence stopped by the moment is cut again | `test_a_sentence_stopped_by_something_of_the_moment_…` |
| The refusals, in the dry run too | `test_the_run_refuses_to_start`, 9 cases |
| A second copy, and a Wednesday that begins during the run | `test_a_second_copy_is_refused_…` |
| No sentence, title, link, outlet or query printed, however a command ends | Every test of the run looks for them |
| Each page once, its class hidden, and no answer lost | `test_the_hand_checks_page_…` and `test_find_hand_check_in_chromium.py` |

**Each was shown failing.** I broke the code in 37 ways, one at a time. 31 made a test fail at once. Six showed a gap in a test, and
each of the six now makes a test fail:
- a refusal at the limit that isn't remembered;
- a higher limit that doesn't let a refused run go on;
- the cost of a call whose price never came;
- the refusals in the dry run;
- a run that writes in dev's own data folder;
- an answer that the program refuses while the page says it was kept.

**One fault was found and fixed this way.** A run refused under a lower `--max-cost` stayed refused under a higher one.

**The blocks were rehearsed offline,** as written, in a scratch home folder with a copy of the branch. The 20 sentences, the sites and the
models' answers were made up, and every connection off the Mac was refused. In the rehearsal, `aws`, `open` and `caffeinate` were stand-ins.
- All five went from the dry run to `CLEAN`. Each was pasted twice and gave the same result, and block 2 made no second call.
- Ctrl-C in block 2's second find kept the first one, and the next paste went on.
- Calls made dearer stopped block 2 at $2.88, with 7 of 20 finished. Blocks 3 to 5 then worked on the 7.
- A changed script, a failed sign-in and a set variable each stopped block 2 before anything was asked.
- No private word was printed.
- **Not rehearsed:** the real sign-in and the real Chrome window.

### Question for the PM

**The coach's approval of the page's extra words** is the one thing open. *Recommendation: as they stand.*

## The PM's rulings, 2026-12-30

The PM accepted the proposal at `30a8eb2` with these changes. Where the proposal below differs, these hold.

- **Two parts.** Part 1 now: the stages, the seconds and dollars, the report's block, the file of lines, the worker's
  line, the adding script and the runbook's steps. Part 2 after v1-e43-t01 is on dev: the run's script and the
  hand-check page.
- **Short pages are counted apart.** Each stage of a page that was read has two counts, whole and short, by
  v1-e43-t13's own test. "Opened in full" is the whole ones alone.
- **"Found" is every ranked result handed to the walk,** because v1-e43-t13 lets a find go on past the 20th. Articles
  tried past the 20th are counted beside the stages.
- **The counts agree with the figures v1-e43-t13 prints,** and use its meaning of "tried" and its stop reasons.
- **The questions:**
  - 1, 2: yes, with the short pages and with every reason for "no usable answer" counted by its HTTP code.
  - 3: yes. Each line also has the date, the command, the topic's id and the versions of the tool, prompts and models. A
    failed write only warns.
  - 4: yes, the log alone. The line also has the job's own outcome. The dev journey's script must read a log that holds
    the line. The runbook says how to save the lines.
  - 5: a script.
  - 6: the run's limit is the coach's to choose, in part 2.
  - 7, 8, 9: yes, in part 2, after the coach's grading.
  - 10: yes to both. `daily` writes no line.
  - 11: after v1-e43-t13, and before v1-e42-t34, v1-e43-t05 and v1-e43-t07. One list of stages, and a test fails if an
    ending has none.
- **The conditions** are the rows of [What the tests show](#what-the-tests-show).

## What was built

| Where | What |
|---|---|
| `application/find_stages.py` | **The one list of 19 stages,** the one place that reads an entry's stage, and the line. A line whose counts don't add up can't be made |
| `application/find_meter.py` | The seconds and dollars of each part. It does nothing in `cut` and `daily` |
| `application/finds_added_up.py`, `scripts/add_up_finds.py` | Adding many finds up |
| `debate_cli/find_count.py` | The report's block, and one line a find in `<data dir>/find-stages/<month>.jsonl`, readable by its owner alone |
| `cut_jobs/runner.py`, the worker's `container.py` | The log line, `cut job <id>: stages: {…}` |
| `batch_cut_service.py`, `cut_jobs/limits.py` | Each entry keeps what its fetch said, and whether anyone was asked for the article |
| `article_service.py`, `article_fetch.py` | Whether a file nobody could read was a PDF or a web page. It is in no command's JSON |
| `docs/runbooks/cut-worker.md` | [How to save the web's lines and add finds up](../runbooks/cut-worker.md#where-finds-end-and-what-they-take-v1-e43-t02) |

**What an operator does after the merge:** deploy the worker in the runbook's usual order, then save its lines at least every
four weeks. The log keeps them for 30 days.

### What the tests show

| The PM's condition | Shown by |
|---|---|
| The 19 stages, whole and short, add up and agree with v1-e43-t13's figures | `test_find_stages.py`, over one made-up walk with every stage |
| An ending with no stage fails a test | The same file, over every access status, refusal and failure in the code |
| The web's endings and limits: 10 articles, 3 cuts, the clock, the switch, the model, the money | `test_cut_job_runner.py` |
| A failed search, nothing found, an unexpected error, an interrupted find | `test_find_counts_its_articles.py`, for both commands |
| Seconds add up with two cuts at once, on a test clock | `test_find_stages.py` |
| Dollars are the command's own, and one unknown price makes the total unknown | `test_find_counts_its_articles.py`, `test_cut_job_worker.py`, `test_find_stages.py` |
| Measured, not measured or measuring broken: the same find | `test_find_stages.py`, over real cuts. `test_cut_job_runner.py` for a web job |
| A line that can't be written only warns | `test_find_counts_its_articles.py` |
| The record keeps its fields, and the card's file has nothing of the counts | `test_cut_job_runner.py` |
| No word of a find or a job in the line, the log or what the script prints | `test_find_counts_its_articles.py`, `test_cut_job_worker.py` |
| An older report opens, and what it lacks is "not recorded" | `test_add_up_finds.py` |
| The dev journey's record is the same with the new line in the log | `test_web_cut_dev_journey_record.py` |
| `daily` writes no line and its report is as it was | `test_daily_command.py` |
| `search --auto-cut --max-results 5` reads 5 articles | `test_find_counts_its_articles.py` |

**Each was shown failing.** I broke the code in 33 ways, one at a time, and ran the tests of that behavior. 29 breaks made a
test fail. The other four:

- **Two showed a gap in a test, now closed.** A clock that fails once and then recovers, and an article's title written to
  the worker's log. Each break now makes a test fail.
- **Two change nothing that anyone sees.** One was a mistake of mine: it put the block where `daily` doesn't build its
  report. The same break in the right place fails `daily`'s test. In the other, the dev journey's script can take the new
  line for a stage of the job. Its figures stay the same, because it counts only the stages it knows.

## Questions after the build

1. **A card whose underlining the model got wrong is saved as `UNVERIFIED`. Is that "card made, not verified" (row 18), or
   "model failed" (row 13)?** *Recommendation: row 18, as built. A card was made, and the counts then agree with the
   report's own count of unverified cards. Row 13 is a model failure that left no card.*
2. **"Tried past the 20th result" means the 21st place and later, whatever `--max-results` says. Is that right?**
   *Recommendation: yes. The spec says the 20th, and a fixed place lets finds with different limits be compared.*

# The proposal, as accepted

## 1. What is known today

"Report" is the `.report.json` file beside the cards. "Usage log" is the dev file with one line for each model call.

| What the spec asks for | `find` and `search --auto-cut` | The web's cut |
|---|---|---|
| Articles found | **Lost from the report.** The dev database keeps the search's results | **Lost** |
| Articles tried | Saved: the report has one entry for each | **Lost.** The log has a line only for an article that gave no text |
| Opened in full | Saved, but not added up: the entry has a saved copy's id | **Lost** |
| Closed or refused, and why | Partly saved. The entry has the access status and a sentence. `ERROR` covers at least eight different reasons | Only logged: the status and the HTTP code, kept 30 days |
| PDF unreadable, or markup refused | **Lost.** Both are the same `ERROR`, and nothing says which kind of file it was | **Lost** |
| Second way of reading used | Saved with the article's copy in the database, not in the report | **Lost** |
| Cut and verified | Saved: each entry's card status | The job's outcome only. Other cards it made are lost |
| Seconds for the whole command | **Lost** | Saved: the record has the start and the finish |
| Seconds for each stage | **Lost.** The usage log has each model call's time, and the database each search call's | Roughly, from the times of the log's stage lines |
| Dollars for the whole command | Saved: `command_cost_usd` | Saved: the record's cost |
| Dollars for each article | Saved: each entry's `cost_usd` | **Lost** |
| Dollars for each stage | **Lost from the report.** The usage log has each call, but the report doesn't save the run's id, so the two can't be joined | **Lost.** The worker's usage log goes with its temporary folder |

Four more things matter for adding up:

- **A find that gets no results writes no report,** and neither does one whose search fails. Those finds can't be
  counted today.
- **The same sentence run twice overwrites its first report,** unless another `--output` is given.
- **The report holds the sentence,** and `find` names the file after its first six words. So a command that adds up
  reports must never print a file's name.
- **The web's "failed" articles include ones it never tried.** After its limit of 3 cuts or 10 articles, the shared code
  still writes a `FAILED` entry for each result that is left. Added up as they are, they would look like failures.

`usage` prints calls, tokens and dollars by day, prompt and model. It knows nothing about finds.

## 2. The stages

**Found** is the number of ranked results the search handed to the cut, at most 20.
**Found = tried + not reached.** An article is **tried** once the cut asks for it, or passes it over because an earlier
find learned it was closed. Each tried article ends in one row:

| | Stage | The event that ends it |
|---|---|---|
| | **Not opened** | |
| 1 | Known closed | An earlier find recorded it as closed, so it isn't asked for. Command line only |
| 2 | Paywall | The page is classed `PAYWALLED` |
| 3 | Blocked by the site | The page is classed `BLOCKED` |
| 4 | Robots rule | The page is classed `ROBOTS_DISALLOWED` |
| 5 | Not found | The site answers 404 or 410 |
| 6 | A type we don't read | The page is classed `UNSUPPORTED_TYPE` |
| 7 | No usable answer | A timeout, a failed connection, another HTTP error, an empty or too large file, or a link we may not ask for |
| 8 | Too little text | The page was read, and its text is under the minimum for an article |
| 9 | Article is in a PDF | The page shows its article as a PDF (v1-e09-t70) |
| 10 | PDF unreadable | A PDF arrived and the reader refused it |
| 11 | Markup refused | A web page arrived and the reader refused it |
| | **Opened in full** (a copy was saved) | |
| 12 | Doesn't support the sentence | The model finds no passage that supports it |
| 13 | Model failed | A model call fails, or its answer can't be used |
| 14 | Money refused | The spending limit refuses the next call |
| 15 | Out of time | The web's time limit ends the cut |
| 16 | No card, another reason | Any other failure after the copy was saved |
| 17 | Card made, only the cite not confirmed | The card is `UNVERIFIED`, and the cite is the only reason |
| 18 | Card made, not verified | The card is `UNVERIFIED` for any other reason |
| 19 | Card verified | The card is `VERIFIED` |

- **The first event that fits wins,** and the code returns there, so no article can end twice.
- **Each reason in row 7 is counted apart as well,** with its HTTP code. The parts add up to the row.
- **Second way of reading used** is counted beside the stages. It isn't an ending: the article goes on. In the dev
  database it gave the text of 9 of 223 saved web pages (counted).
- **An article the web never asked for is not reached,** whatever its entry says today.

**How a find ended** is one more field: enough cards, results ran out, money, a limit on articles, time, cutting turned
off, the model unavailable, nothing found, the search failed, or an unexpected error. After an unexpected error the
line has the find's seconds and dollars, and says its articles weren't recorded.

**Six made-up finds:**

- **A:** a find that gets its card.
- **B:** stops early, because the money ran out.
- **C:** fails after trying everything.
- **D:** a web cut given a link instead of a sentence.
- **E:** a web cut that stops at its limit of 3 cuts.
- **F:** a find whose search found nothing.

| | A | B | C | D | E | F | All |
|---|---|---|---|---|---|---|---|
| **Found** | 20 | 18 | 12 | 1 | 20 | 0 | **71** |
| Not reached | 13 | 15 | 0 | 0 | 14 | 0 | **42** |
| **Tried** | 7 | 3 | 12 | 1 | 6 | 0 | **29** |
| Known closed | 1 | 0 | 1 | 0 | 0 | 0 | 2 |
| Paywall | 1 | 0 | 1 | 0 | 0 | 0 | 2 |
| Blocked by the site | 2 | 1 | 3 | 0 | 2 | 0 | 8 |
| Robots rule | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| Not found | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| No usable answer | 0 | 0 | 0 | 0 | 1 | 0 | 1 |
| Too little text | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| PDF unreadable | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| Markup refused | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| *Not opened, together* | 5 | 1 | 9 | 0 | 3 | 0 | *18* |
| Doesn't support the sentence | 1 | 0 | 2 | 0 | 2 | 0 | 5 |
| Money refused | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| Only the cite not confirmed | 0 | 0 | 1 | 0 | 0 | 0 | 1 |
| Card made, not verified | 0 | 1 | 0 | 0 | 1 | 0 | 2 |
| Card verified | 1 | 0 | 0 | 1 | 0 | 0 | 2 |
| *Opened in full, together* | 2 | 2 | 3 | 1 | 3 | 0 | *11* |

18 not opened and 11 opened make the 29 tried. With the 42 not reached, that is the 71 found. Rows with no article in
any example are left out.

## 3. Seconds and dollars

**Seconds, for the whole command.** These parts run one after another: reading the sentence, searching, the articles,
writing the files. **The rest** is the command's time minus those four, so the sum is exact. In made-up find A,
2.1 + 6.4 + 31.5 + 0.4 + 0.6 = 41.0 seconds.

**Seconds, inside the articles part.** The command line may work on two or more articles at once. Then each moment is
shared equally by whatever is running. Say two articles start together:

| Moment | First article | Second article | Goes to opening | Goes to choosing the passage |
|---|---|---|---|---|
| 0 to 3 s | Opening | Opening | 3 s | 0 |
| 3 to 5 s | Choosing | Opening | 1 s | 1 s |
| 5 to 9 s | Choosing | Done | 0 | 4 s |
| **Sum** | | | **4 s** | **5 s** |

4 + 5 = 9 seconds, which is what the clock showed. Adding each article's own time would give 14. The stages here are
opening, choosing the passage, marking, the cite, and checking and saving. Time when nothing runs goes to "the rest".
The web works on one article at a time, so nothing overlaps there.

**Dollars.** Each model call is credited to the stage that made it: reading the sentence, choosing the passage, marking,
the cite, or other. A repair call goes to the stage it repairs. The command's own cost is the sum of the same calls, so
the two agree before rounding. If one call has no known price, the stage and the total both say "unknown", never 0. In
made-up find A, $0.003 + $0.048 + $0.030 + $0.003 = $0.084.

The command's cost counts model calls only, and so would these figures.

**How it is measured.** A thin wrapper around the article fetcher and the model router notes when each call starts and
ends. The code that chooses, marks and checks a card isn't touched.

## 4. The web's cut

**Recommendation: the log alone.** The worker writes one line when a job ends, beside the lines it writes today:

```text
cut job <id>: stages: {"version": 1, "ended": "article_limit", "found": 20, "not_reached": 14, "tried": {"blocked": 2, "no_usable_answer": 1, "does_not_support": 2, "not_verified": 1}, "seconds": {...}, "usd": {...}}
```

| Place | Does the tub read it? | What an older tub does with something new |
|---|---|---|
| The job's record | Yes, on every page about the cut | Ignores a new field. A new **stage** value makes the record unreadable and breaks that student's page |
| The card's result file | Yes, when it shows the card | Refuses the whole card, because the file allows no unknown field |
| The worker's log | Never | Nothing |

**Why the log is enough:**

- Nobody using the site needs these counts. They are for adding up.
- No older tub or worker can break, because the record and the result stay as they are. A test would hold both to
  today's fields.
- The log already carries only the job's id, codes and counts. A test would plant a sentence, a link, a title and a name
  in a job and look for them in the line.

**What the log can't do:**

- It is kept 30 days, so figures for a longer time have to be saved before then.
- A job killed outright writes no line. The adding command can't see it.

**Order of the deploys:** only the worker is deployed, by the steps in the
[runbook](../runbooks/cut-worker.md). For this change the tub can be older or newer. If the same build also carries
another task's change to the record, the runbook's order stands: the tub, then the worker. Its rules on turning cutting
off first and never on a Wednesday still apply.

**If the PM wants the counts in the record,** a new field is safe with an older tub, which ignores it. The tub should
still go first, then the worker. I'd keep it out until a page shows it.

## 5. The command that adds up many reports

**A script, `scripts/add_up_finds.py`.** The adding itself is a pure function in `debate_core.application`.

**What it reads:**

- **The new file of lines.** Each `find` or `search --auto-cut` adds one line of counts to a monthly file in the dev
  data folder, next to the usage log. It holds no sentence, link, title or name. A find with no results adds a line
  too, and running a sentence twice adds two. If the line can't be written, the command warns and ends as it would have.
- **The worker's log lines,** saved to a file by the operator.
- **Report files** given by hand, mainly older ones.

**What it prints:** the number of finds and how each ended; every stage's count and its share of the articles tried; the
share opened in full, which v1-e43-t04's scorecard needs; the middle and the slowest tenth of the seconds for each part;
the dollars for each stage; and the dollars for each verified card. Command line and web are separate columns. `--json`
gives the same as data.

**An older report** still gives its articles tried, opened in full, passed over by access status, cards verified and
not, and its cost. Everything else is "not recorded", never 0. Each figure says how many finds it rests on.

**A file it can't read** is named by its place in the list ("the 3rd file"), never by its name, and the script ends with
an error after adding up the others.

## 6. The one run

**Built since. [Part 2](#part-2-the-one-run-and-the-hand-check-2027-01-01) has the blocks and the newer estimate, and holds where
this section differs.**

**It can use v1-e43-t01's saved searches.** Each one holds every source's whole answer, and its code gives back today's
top 20 with no request. So this run doesn't read the sentences or search again. Two things follow:

- **`find` can't start from a saved search,** so a small script hands the saved results to the same cutting code. It
  uses a throwaway database, so no earlier find makes an article "known closed".
- **The seconds for reading and searching are taken from the recording:** the reading from the usage log, and the
  search from its slowest source. The search figure is therefore a close estimate, and the page would say so.

The coach has to make v1-e43-t01's recording first. Its plan allows that from December 31.

**Each find would stop as the web's does:** 1 card wanted, at most 10 articles opened and 3 cut. Otherwise a few hard
sentences could use up the money.

| | Figure | |
|---|---|---|
| One choosing call, on average | $0.035 | Counted, 273 calls |
| One marking call, on average | $0.032 | Counted, 169 calls |
| One cite call, on average | $0.004 | Counted, 112 calls |
| The six finds that cut, in the usage log | $0.05 to $1.00, middle about $0.15 | Counted, some with older prompts and models |
| All 20 sentences with these limits | **$2.10 to $2.30** likely, over $2.60 one time in ten | Estimated, by drawing 4,000 runs from the counted calls |
| The 14 tuning sentences alone | $1.45 to $1.60 likely, over $1.90 one time in ten | Estimated, the same way |
| Sentences finished under a $2 limit | about 14 to 16 of 20 | Estimated |
| Time | 20 minutes, 10 to 40 | Estimated |

A $2 limit really stops at about $1.70. Before each call, the budget guard sets aside the most the call could cost,
$0.20 to $0.35 (estimated). A $3 limit stops at about $2.70 in the same way, which should finish all 20 at least nine
times in ten. The estimates also rest on two guesses: that 50% to 70% of opened articles support the sentence, and that
60% to 70% of those cards verify. Most of the counted calls were made by other work, not by finds.

**The commands,** once built. The scripts don't exist yet, so this block is not to be run now:

```text
cd <the dev checkout>
.venv/bin/python scripts/run_find_test_set.py --max-cost 3 --dry-run

.venv/bin/python scripts/run_find_test_set.py --max-cost 3 --execute

.venv/bin/python scripts/run_find_test_set.py hand-check
```

The first prints what would run and its cost, and makes no call. The second does the run and can be started again where
it stopped, with the money already spent still counted. The tuning sentences go first and the two events take turns, so
a run that stops early is still a fair part of the set. The cards and each sentence's outcome go to the coach's private
folder by number. v1-e43-t01's score needs those outcomes for its four doubtful sentences.

**The hand check: about 10 to 20 minutes of the coach's time (estimated).** The third command opens a local page with
every article classed `PAYWALLED` or `BLOCKED`. The coach opens each link in a private browser window and answers one
question:

> Can you read the whole article here, without paying or signing in? **Yes / No / The page is gone**

- **How many pages:** 20 to 35 (estimated). In the six finds, 11 of the 47 articles asked for were blocked and none was
  paywalled (counted, but approximate).
- **A free article on a metered site** is a Yes. The private window keeps the coach's earlier visits from using up the
  free ones.
- **Only the totals are committed:** how many of each class were wrong.

## 7. What could be left out

**The smaller part with most of the value:** the counts and how each find ended, the find's total seconds and dollars,
the web's log line, and the script that adds them up. That answers how often a sentence reaches a full article, why it
doesn't, and what a verified card costs. I estimate it at two thirds of the work.

**What it would leave out:** the seconds and dollars of each stage. The spec asks for both, and v1-e43-t07 will need to
know where the time goes. The wrapper that measures them is small, so I'd build them now.

**I would leave these out:**

- **`daily --auto-cut`.** It shares the cutting code, but the spec doesn't name it, and it starts from a digest, not a
  sentence.
- **Seconds for each article** in the report. Nothing planned uses them.
- **Anything in the web's record** or on a page.

## 8. The files the build would change

| Where | Files | Why |
|---|---|---|
| `debate_core.application` | A new module for the stages and the adding up; `batch_cut_service.py` | The counts, the clock, and each call's stage |
| | `article_service.py`, `article_fetch.py` | Whether a refused file was a PDF or a web page. Left out of `fetch`'s and `cut`'s JSON |
| | `cut_jobs/runner.py`, `cut_jobs/limits.py` | The web's line, and telling "never asked for" from "failed" |
| `debate_workers` | `container.py` | Reading the calls' costs before the job's folder is deleted |
| `debate_cli` | `search_auto_cut.py`, `commands/find.py`, `commands/search.py`, `search_run.py`, `container.py`, `presenters/batch_report_presenter.py` | The report's new block and the new line |
| `scripts` | `add_up_finds.py`, `run_find_test_set.py`, with tests | Parts 5 and 6 |
| Documents | A page in `docs/data` for the baseline; `docs/runbooks/cut-worker.md` | The run's counts, and how to save the worker's lines |

All of these are in the spec's packages. The new block in the report is an added field; I found no code that reads these
reports back today.

**Open tasks that change the same code.** Their specs name the same packages, and the overlap in files is my reading of
them, except where it says counted.

| Task | Shared code | What I suggest |
|---|---|---|
| v1-e42-t34 | `batch_cut_service.py`, `runner.py`, `limits.py`. A passed-over article gets its own ending | Never at the same time. It adds a stage to this list |
| v1-e43-t05 | `batch_cut_service.py`. A second address for one article | After this one, as its spec says. An article still ends once |
| v1-e43-t07 | `batch_cut_service.py`. Reads several articles before cutting | After this one. Its articles read but not cut need a stage |
| v1-e09-t79 | `article_service.py`, `article_fetch.py`, and the worker | Not at the same time |
| v1-e42-t33 | The worker's fetching and `runner.py` | Not at the same time |
| v1-e42-t30 | `debate_cli/container.py` and `cut-worker.md` (counted, in its branch) | Small. Whichever merges second syncs |
| v1-e42-t11, t14, t16, t20, t21, t40 and v1-e05-t26 | The worker's `container.py` or `cut_jobs` | Small. The second one syncs |
| v1-e04-t12 | An unreachable robots file would no longer count as a robots rule | No shared file. It moves articles from row 4 to row 7, so the baseline should say which came first |
| v1-e09-t83, t89, t96 | The report or the cut's messages | Small. The second one syncs |

## The proposal's questions, ruled on 2026-12-30

1. **Are the 19 stages right?** *Recommendation: yes, with row 7's reasons also counted one by one.*
2. **Does an article passed over as known closed count as tried?** *Recommendation: yes, in its own row. The find did
   reach it and couldn't use it. An article the web never asked for counts as not reached.*
3. **May each command add one line of counts to a new file in the dev data folder, besides the block in its report?**
   *Recommendation: yes. Without it, finds with no results and finds run twice are lost, and the adding script would
   have to open files that hold the coach's sentences.*
4. **Is the worker's log alone enough for the web?** *Recommendation: yes. Nothing goes in the record or the result, and
   only the worker is deployed.*
5. **Should the adding command be a script or a new `debate-research` command?** *Recommendation: a script. Only the
   operator and v1-e43-t04's scorecard use it.*
6. **May the one run cost up to $3 instead of $2?** *Recommendation: yes. $2 likely finishes 14 to 16 of the 20
   sentences. If it stays at $2, the 14 tuning sentences go first and the page says how many finished.*
7. **Should each find in the run stop at the web's limits (10 opened, 3 cut)?** *Recommendation: yes. It keeps the cost
   known and matches what a student gets. The page would say that `find` itself has no such limit.*
8. **Should the run include the 6 held-out sentences?** *Recommendation: yes. Nothing is tuned on this run, and later
   tasks will need their baseline. The committed page gives totals by event, and no single sentence's result.*
9. **Is the coach's hand check right as one question for each page, in a private window?** *Recommendation: yes, for
   10 to 20 minutes of the coach's time.*
10. **Is it right to build the seconds and dollars of each stage now, and to leave out `daily --auto-cut`?**
    *Recommendation: yes to both.*
11. **Should this be built before v1-e42-t34, v1-e43-t05 and v1-e43-t07?** *Recommendation: yes. Each of them adds or
    moves an ending, and this list gives them one place to do it.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `each-find-reports-its-stages` | Built, ac4 open | The run and the hand check are the coach's, once the PM has read the blocks |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before any code | PASS | Proposal at `30a8eb2`, ruled on 2026-12-30. The first code is `ddca221` |
| ac2: made-up finds that cover every ending add up, by tests shown failing first | PASS | `pytest test_find_stages.py test_find_counts_its_articles.py test_cut_job_runner.py test_cut_job_worker.py` → all pass. The breaks are [above](#what-the-tests-show) |
| ac3: no private words in a log or the figures, and an older record opens | PASS | `pytest test_find_counts_its_articles.py test_cut_job_worker.py test_add_up_finds.py` → all pass |
| ac4: the run and the hand check in `docs/data` | PASS | The coach ran blocks 1 to 5 on 2027-01-02: `FINISHED: 20 of 20 finds`, $1.81; `ANSWERED: 22 of 22 pages`; `IMPORTED`; `CLEAN: 0 private words in the branch`. The counts, with the middle and the slowest tenth of the times, are in [find-stages.md](../data/find-stages.md) |
| Node: find stages checks pass (`uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "batch or find"`) | NOT RUN | It collects two whole test folders. The files that test a find, a batch cut or a web job were run by name instead, [below](#tests-added-and-removed) |

## Files changed

**Part 2:** six new files, listed [above](#part-2-the-one-run-and-the-hand-check-2027-01-01) with their two test files, and new tests in
`test_find_stages.py` and `test_cut_job_limits.py`. No existing code is changed.

**Part 1:**

- **New:** `find_stages.py`, `find_meter.py` and `finds_added_up.py` in `debate_core.application`; `debate_cli/find_count.py`;
  `scripts/add_up_finds.py`.
- **Changed in `debate_core.application`:** `batch_cut_service.py`, `card_service.py`, `article_service.py`,
  `article_fetch.py`, `cut_jobs/runner.py`, `cut_jobs/limits.py`.
- **Changed in `debate_cli` and `debate_workers`:** `commands/find.py`, `commands/search.py`, `search_auto_cut.py`,
  `search_run.py`, `container.py`, `presenters/batch_report_presenter.py`; the worker's `container.py`.
- **Documents:** `docs/runbooks/cut-worker.md` and this report.

## Tests added and removed

**Part 2:**

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 11 tests, 21 cases, one of them a slow browser test. One more test checks one more thing | 0 | About 13 in one process, and 3 in the slow job |

No behavior was replaced, so no test was removed.

| Check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once, at `dca100c` | 25 test files chosen. 954 tests and the slow one passed |
| `ruff check .`, `ruff format --check .` | OK |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py`, `scripts/export_schemas.py --check` | OK |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK |

**Left to the pull request's CI, which must be green before the merge:** `tests/smoke` and the CLI's `bucket_mode` tests. I
changed no file in either.

**Part 1:**

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 20 tests, 41 cases, and one more case of the dev journey's record | 0 | About 10, in one process |

No behavior was replaced, so no test was removed. Three tests that list a report's keys now list `stages` too.

| Check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once | **Not finished.** Stopped at its 600-second limit with about 90% of its tests done, on a busy machine. One test had failed, `test_verified_is_set_only_by_the_evidence_verifier`. It is fixed and passes. I didn't run the set again |
| The 37 test files that cover the changed code, by name, after the last change | 1,197 passed in 62 s |
| `ruff check .` and `ruff format --check .` | OK |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py`, `scripts/export_schemas.py --check` | OK |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK |

**Left to the pull request's CI, which must be green before the merge:** the tests the stopped run didn't reach,
`tests/smoke` and the CLI's `bucket_mode` tests. I changed no file in the last two.

## Deviations from the spec

- **v1-e43-t01 wasn't on dev for part 1,** and the spec depends on it. The PM split the work so that part 1 needs nothing of it.
- **`card_service.py` has one changed statement.** The proposal said the code that cuts a card wouldn't be touched. The cite
  is looked up inside it, and nothing outside can tell that time from the rest of the cut. The change only says "this is the
  cite" to the meter.

## Decisions and assumptions

- **`stages` is "not recorded" as a whole when its counts don't add up.** A wrong count is never written.
- **A usage error leaves no line,** such as an unknown topic or a missing option. It isn't a find.
- **The script compares an older report's status, and doesn't match on it.** The check that only the verifier may set
  `VERIFIED` took the first form for code that sets it. The affected run found this, and that check is unchanged.
- **An interrupted find leaves a line** that says `INTERRUPTED`. The PM's list didn't name it.
- **The seconds in a report end just before the report is written,** because the report holds them.
- **A find that ends on an unexpected error** has its seconds and dollars, and its articles are "not recorded".
- The proposal's counted figures came from the dev usage log and database, opened read-only, as counts, times and costs.

## Operator follow-ups

**For part 2,** once the PM has read [the blocks](#the-blocks): the coach runs them, 1 to 5. `docs/data/find-stages.md` is then committed on a
branch, and ac4 and the Goal are closed there.

**For part 1:**

After the merge, on the PM's word:

1. Deploy dev's worker, in [the usual order](../runbooks/cut-worker.md#the-order-of-the-deploys).
2. [Save the web's lines](../runbooks/cut-worker.md#save-the-webs-lines) at least every four weeks.

## Follow-up work

- **v1-e42-t34, v1-e43-t05 and v1-e43-t07** each add their ending to `ArticleStage` in `find_stages.py`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, as a partial: part 1 is done. Part 2 (the run over the 20 sentences, ac4) waits for `v1-e43-t01`, so the Goal stays `InProgress`.

**What I checked.** I read the stages, the meter, the counts file, the adding-up script, the worker's line and the runbook against the rulings. No line or file can carry a sentence, a title, a link or an ARN: the fields take codes and numbers only. Joined with today's dev, the fast suite without `bucket_mode` and `tests/smoke` gives 28,867 passed and 104 failed. The 104 are the tests that also fail on dev in my container, and none is this task's. The node's own command, which the session did not run, is covered by that run. I planted 24 faults one at a time, and eight of the test files nearest to the change catch 21. I did not run the slow tests: the pull request's CI covers them, `bucket_mode` and `tests/smoke`, and must be green before the merge.

**Three small gaps in the tests, for part 2, none of them a fault in the code.** In those eight files, nothing fails when:
1. the pattern of a `Code` accepts any text, spaces and links too. This one guards privacy, so add its test first;
2. a web call with no token counts is not reported to the meter as unknown;
3. the time a cite takes is filed under checking.

**The two questions:**
1. A card whose underlining the model got wrong counts as "card made, not verified": yes, as built. A card exists, and the count matches the report's own.
2. "Tried past the 20th" means the 21st place and later, whatever `--max-results` says: yes, as built.

**After the merge.** Only the cut worker needs a deploy, with the next usual one.

## PM review 2

<!-- Completed by the PM only. This one covers part 2. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-02

**Notes:** Accepted, complete. ac4 passes, and the Goal is `Succeeded`.

**What I checked.** I read the run, the hand check, the page's writer and the blocks. Joined with dev at `7eef9315`, 67 tests of the closest files pass. I planted 19 faults, and those tests catch 16. One of the other three is covered by the browser test, which I read and did not run. I added up the page's counts: each column's stages make its articles tried, and the pages read make the same total in both tables. Before the run, `7eef9315` was merged so that v1-e09-t21's second part was in it. The coach approved the hand check's words on 2027-01-02.

**Two small gaps in the tests, neither a fault in the code.** Nothing fails when the "Class wrong" column differs from the Yes column, or when the page is written before the run is over. The page is written once, so no task follows.

**What the run shows,** over 20 finds stopped as the web stops them:
- 82 articles were tried. 46 were read. 31 were closed to the tool: 23 refused by the site and 8 by robots rules. The other 5 gave no usable text.
- **Most of the loss comes after the reading:** 34 of the 46 pages read did not support the sentence.
- 12 cards were made. 9 are verified, and the other 3 lack only a confirmed cite.
- Of the 13 sentences with something to find, 8 ended with a verified card. Of the 7 with nothing to find, 1 did.
- A find took 38 seconds in the middle and cost about 8 cents. A verified card cost about 20 cents.
- One run of 20 finds is a small sample. A few articles either way would move the shares.

**One answer of the hand check.** The coach answered No for one page whose article is free to read as a PDF, one more click away. The answers are kept as they were given, so the table says 6 of 22. By the question's meaning it is 7 of 22. A note under the table says so, added by the PM after the script wrote the page.

**What follows:**
1. **The pages a person can open and the tool can't:** no new task. These sites refuse programs, and the tool doesn't disguise itself as a browser. For the command line, `fetch --paste` with `--source-url` and then `cut --from-paste` already cuts text that the coach copies from a page they may lawfully read. Such a card stays UNVERIFIED, for its cite alone.
2. **v1-e09-t79 closes.** Its bar, set before the run, was 1 in 20 of the articles tried ending at a page that shows its article only as a PDF. The count is 0 of 82. The PDF one click away would not change that, because its page refused the tool first.
3. **Sorting comes next.** v1-e43-t06, then v1-e43-t07, work on the largest loss.
