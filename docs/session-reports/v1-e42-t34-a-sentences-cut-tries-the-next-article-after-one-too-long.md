# Session report: v1-e42-t34-a-sentences-cut-tries-the-next-article-after-one-too-long

| | |
|---|---|
| Task | `v1-e42-t34-a-sentences-cut-tries-the-next-article-after-one-too-long` — A cut from a sentence goes on to the next article when one is too long for its limit |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t34-a-sentences-cut-tries-the-next-article-after-one-too-long.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t34-a-sentences-cut-tries-the-next-article-after-one-too-long.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t34-a-sentences-cut-tries-the-next-article-after-one-too-long` |
| Session status | COMPLETE |

## Summary

A web cut from a sentence now passes over an article whose call its own $0.75 has no room for, and tries the next one. It starts no
article once less than **$0.2973** is left, because no article could then give a card. Only the web's cut from a sentence asks for
this. `find`, `search --auto-cut`, `daily --auto-cut` and a cut from a link keep their rule, and so does every other refusal of
money. No limit is raised, and a cut still has one reservation.

**Deploy the worker alone.** The tub's code has no change it needs, and builds from before this one read the new worker's records.

The last part of `v1-e42-t10` (#1344), which pins `cite.choose` 1.1.0, was on dev, so dev is merged in (`00cdef7`). Nothing clashed,
and the credentials' call is counted.

**One question for you:** an article passed over still takes one of the 3 that a job may cut. I recommend keeping that. See Decisions.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The task's one node | Done | Its command, run in two parts: 210 passed in `debate_workers`, 1,752 passed in `debate_core` |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: a sentence's cut passes over one that doesn't fit and gives a card from the next, shown failing first | PASS | `test_a_sentences_cut_passes_over_an_article_too_long_and_gives_a_card_from_the_next`, in the whole worker on a made-up page of about 148,000 characters. In `b591fc3`, before the change, it ended `LIMIT_REACHED` with no card. The walk's own test is `test_an_article_the_runs_own_limit_refuses_is_passed_over_when_the_caller_asks` |
| ac2: never past what `v1-e42-t25` allows, and it ends at its limit when nothing left can fit | PASS | `test_a_sentences_cut_goes_on_while_the_least_a_card_needs_is_left_and_then_ends_at_its_limit` ($0.2996 left: goes on. $0.2949 left: ends). `test_two_cuts_at_once_that_go_on_never_take_the_same_money`, through the real guard. Three tests in `test_card_call_pricing.py` for the figure. `v1-e42-t25`'s own tests pass unchanged |
| ac3: `--max-cost`, the team's month, an unpriced call, the clock and the switch end the run as today, by their tests unchanged | PASS | No test of a command is changed. New beside them: `test_any_other_refusal_ends_the_walk_whatever_the_caller_asks` (day, month, month to date, no price), `test_what_ends_a_cut_job_after_it_passed_one_article_over_still_names_it` (declined, switch, clock) and `test_a_cut_job_another_limit_ends_does_not_blame_the_money_it_has_left`. Two rows of the web job's own tests did change: see Tests |
| ac4: the passed-over article is in the record as a code alone, and an older tub reads it | PASS, with a deviation | `test_the_record_of_a_cut_that_passed_one_article_over_is_an_ordinary_ones`, and the log half of ac1's test. Also once by hand: the record code of `97e850e` (dev today), `56fce08` (before `v1-e43-t02`) and `72e9576` (before `v1-e42-t25`) each read two records this worker wrote, one `DONE` and one `LIMIT_REACHED`, correctly |
| ac5: the two lines of the journey's script are true | PASS | `test_the_first_line_of_a_journey_says_what_it_is_held_to_by_devs_limits`, `test_a_form_still_open_after_every_cut_names_each_kind_of_cut_that_is_given_back` |

## The smallest useful call

The guard lets a call out when what is spent and the most the call may cost both fit in $0.75. So a card needs, at each of its calls,
what the earlier calls really cost at the least, and the whole hold of this one. The largest of those is the figure.

| Call, with no article in it | The guard's hold | Least already spent | Needed |
|---|---|---|---|
| `card.select` 1.1.0, Sonnet 4.6 | 6,002 tokens at $3.30 a million + 16,384 at $16.50 = $0.2901 | $0 | $0.2901 |
| `card.markup` 2.0.0, Sonnet 4.6 | the same, $0.2901 | the selection's 2,172 tokens of wording, $0.0072 | **$0.2973** |
| `cite.choose` 1.1.0, Haiku 4.5 | 6,002 at $1.10 + 2,048 at $5.50 = $0.0179 | both wordings, 2,172 + 2,018 tokens, $0.0138 | $0.0317 |

- The 6,000 tokens are the measured bound of `v1-e42-t25`, and 2,172 and 2,018 are its measured fixed parts. The other two tokens are the
  empty variables.
- The worker works it out for each job from the routes, the prices and the guard's own functions, so a new price moves it.
- It is a floor. An article just above it may still be refused, which costs nothing.
- **A card whose credentials' call no longer fits** is still given, `DONE`, with the cite its article states. `v1-e42-t10` built and tested
  that (`test_a_cut_near_its_limit_never_passes_it_for_its_credentials`), and it is unchanged.

## What a cut ends as

**The rule:** whatever ended the cut names it. If nothing did and there is no card, one article passed over for its size makes it
`LIMIT_REACHED`, whatever the other articles came to.

- The debater reads today's words for the limit, and the day's count comes back by `v1-e42-t25`'s rule. The dollars stay spent.
- Why: with any other ending the cut would count against the day although its own money kept it from an article.
- What ends a cut: the switch, a failure or a decline that ends the job, the clock, and too little money left.
- A failed call on Bedrock costs one article and doesn't end a cut. So after a passed-over article it also ends as `LIMIT_REACHED`.
- A card with a gap in its cite is still given, and still counts.

## The counts

An article passed over is counted in `money_refused`, the stage `v1-e43-t02` made. The stages add up to the articles tried, and tried
with not reached adds up to found, when the cut goes on and when it ends early. The line has one new end code, `TOO_LITTLE_LEFT`.
`v1-e42-t05`'s count of articles with no text doesn't rise.

## What no longer held in the spec

| The spec says | What the code does |
|---|---|
| The record gives the passed-over article a status of its own | The job's record names no article at all. Since `v1-e43-t02` the articles are counted in the worker's log line, which no tub reads, and `money_refused` was already there. See Deviations |
| With `v1-e42-t25`'s bound a refusal should be rare | Less rare since `v1-e05-t26` raised the prices 10%. From a sentence the first call now takes about 352 KB, from 417, and a selection with its repair about 180 KB, from 217 |
| The guard may not say which limit refused (your order, step 3) | It does: `BudgetExceededError.limit_name`. No code was added, and the message is never read |
| The team's month is one of the stops | The worker's guard holds the job's $0.75 alone. The team's day and month are checked when the cut is asked for. The walk still ends on them, by test |
| The $1.50 line is out of date | Only in the script. The runbook was corrected already |
| A card needs two calls | Three since today, with `cite.choose` |

## Files changed

- **`debate_core.application`:** the walk's option, the job's check before each article, and the rule for what it ends as.
- **`debate_core.integrations`:** `models/least_for_a_card.py`, the figure above.
- **`debate_workers`:** the wiring in `container.py`.
- **`scripts/web_cut_dev_journey.py`:** the two lines.
- **Docs:** ADR-0021 (1) 9 and (2), and "Where finds end" in `docs/runbooks/cut-worker.md`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 30 | 0 | About 11, in one process; 9 of them are the four whole-worker tests' real page reads |

- **More than 25,** because this is a spending limit: 18 of them are rows that each give one refusal or ending its own case.
- **Red first:** on a skeleton with no behavior (`b591fc3`), 22 new or changed tests failed. One of them, the two cuts at once, failed there
  because its guard was given no clock. It was fixed, and fails as it should when the walk doesn't pass an article over.
- **Planted breaks:** 17, each caught.
- **Changed tests of the web job:** the stand-in for the guard's error had no fields and now says which limit it is. Two rows changed with the
  behavior: one refused call no longer ends a sentence's job, so the first now runs out of money as well, and the second has no price
  to go on by.

## Checks

- **The affected set was stopped at its 600 seconds, twice.** The last run, after the last code change, got through 89% of its 6,789 tests
  with no failure. What it did not reach is left to the pull request's `ci`, with `tests/smoke` and
  `packages/debate_cli/tests/bucket_mode`, which the script always leaves. I changed no file in those two.
- **The first run found a real fault of mine,** in `test_tub_cut_runbook.py`. The runbook's commit check reads the worker's line
  `chooser=cite_chooser(` to say whether a deployed worker asks for credentials, and I had moved that call into a variable. The line is back,
  with a comment. Then the tests that read the changed files as text passed by name (639 and 90), and all of `debate_workers` (288).
- `ruff format --check`, `ruff check`, `pyright` on the whole project (0 errors), `lint-imports` (24 kept), `check_thin_handlers.py`,
  `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` and `validate_specs.py` pass.

## Deviations from the spec

- **ac4's "in the record".** The passed-over article is in the worker's line of counts, as a number beside a code, and not in the job's
  record, which has never listed an article. I read the criterion as met by the first and by the record having nothing new. If you want
  it in the record, that is a new field for the tub to read.

## Decisions and assumptions

- **An article passed over takes one of the 3 cuts.** Giving the place back would let a job try a fourth, which raises a limit. Three too long
  articles in a row therefore end the cut. Recommendation: keep it, and look at `money_refused` in the web's lines after a month.
- **The money is checked last,** after the switch, the clock and the count of articles, so each of those still names its own ending.
- **The check comes before an article is asked for.** With too little left, the job used to read the next article and be refused. If none of
  the rest could be read, it ended with another reason and counted. It now ends at its limit and comes back.
- **Without a price there is no figure,** so the first refused call ends the job, as before.

## Operator follow-ups

Deploy the cut worker after the merge, by [the runbook](../runbooks/cut-worker.md#a-new-image-later). That image also carries
`v1-e42-t10`'s pin, and for that one the tub goes first. Until then cuts end as they do today.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. A web cut from a sentence goes on past an article that the job's own $0.75 has no room for. It needs the worker's deploy and nothing else of its own.

- **Read:** the whole change at 207d9f04, on dev at 97e850eb. The guard still refuses every call that doesn't fit, so a cut can't pass its $0.75 by going on. Only a refusal by the job's own limit is passed over. No fault found.
- **Tests:** 1,486 passed: the walk, the job's runner, the prices, the finds' stages, `daily`, the journey's script, the runbook's checks and all of the worker. One more, in `test_daily_command.py`, fails in the PM's container on dev as well.
- **Planted faults:** 9. Eight were caught. The ninth gave a cut from a link the same option. It has one article, so it ends at its limit either way, and nothing a debater sees would differ.
- **Left to CI, which must be green before the merge:** the rest of the affected set, `tests/smoke` and the `bucket_mode` tests.
- **ac4: met as built.** The job's record lists no articles, so the count in the worker's line of counts is the right place. No new field for the tub.
- **The question: yes, a skipped article still takes one of the 3 places.** Giving it back would raise a limit. If `money_refused` shows up often in the web's lines, a later task looks at it again.
