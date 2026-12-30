# Session report: v1-e42-t36-the-cut-form-offers-the-topics-in-season

| | |
|---|---|
| Task | `v1-e42-t36-the-cut-form-offers-the-topics-in-season` — The cut form offers only the topics in season |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t36-the-cut-form-offers-the-topics-in-season.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t36-the-cut-form-offers-the-topics-in-season.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t36-the-cut-form-offers-the-topics-in-season` |
| Session status | COMPLETE |

## Summary

The tub's *Cut a card* form now offers a topic from 30 days before its first caselist range starts until its last
one ends, by the dates in `config/landscape/topics.yaml` and the day in Chicago. De-extinction is off the form today.
The day is read at each request. An event whose topics are all over keeps the one that ended last.

**Nothing changes for students until the tub is deployed.** Its image did not hold `topics.yaml`; from this commit the
deploy script stages it and refuses to build without it. One tub deploy is enough, with no Terraform and no worker
deploy for this task.

**The coach has one date to meet.** If the March and April LD topic starts on 2027-03-01, it must be in both config
files and deployed by Saturday 2027-01-30, or it shows late. Until it is there, military AI stays on the form.

The rule is `debate_core/application/cut_jobs/topics_in_season.py`. No wording on the page and no date in `topics.yaml`
changed. There is no question for the PM; one choice the spec left open is under Decisions.

## What the form offers

From today's committed config, worked out by the rule itself:

| Day | Policy | LD | Why |
|---|---|---|---|
| 2026-12-29 | National health insurance | Military AI | De-extinction ended on 2026-12-21. Military AI starts today, and was offered from 2026-11-29 |
| 2027-01-30 | National health insurance | Military AI | The first day a topic starting on 2027-03-01 would show. None is in the config |
| 2027-03-01 | National health insurance | Military AI | Military AI ended on 2027-02-28. It stays because LD has no other |
| 2027-07-01 | National health insurance | Military AI | Both are over. Each ended last in its event, so each stays |

## The image and the next deploy

* **Before this task the image did not hold `topics.yaml`,** as the PM found. `scripts/tub_deploy.sh` now lists it with
  the other files, copies it from what git tracks, and stops with "Nothing has been built or pushed" if it is missing.
* **The next tub deploy needs nothing extra.** The code and the file go out in the same image, so no order can put one
  there without the other. The form changes when that deploy lands, in dev and in prod separately.
* **The worker needs no deploy for this task.** It never reads the dates.

## What the coach adds for March and April

| What | Where |
|---|---|
| The topic: a new id, `event: LD`, the resolution as the coach gives it, and `hsld26`'s first and last day | `config/landscape/topics.yaml` |
| The same id, `format: LD`, and the topic's words, taken word for word from the resolution. `taxonomy_version` goes up | `config/argument_taxonomy.yaml` |

**By when.** 30 days before its first day. For a first day of 2027-03-01 that is **2027-01-30**, and by then it must be
merged and deployed, not only written. If the PM rules a later first day, as for military AI, the date moves with it.

**Both functions are deployed for a new topic,** in the runbook's order: cutting off, the tub, the worker, cutting on.
The worker has its own copy of the topic list, and it ends a cut on a topic it does not know with "That topic is not
one we can search. Pick another." The runbook's sentence about this named only prompts and the route, so I added topics.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-cut-form-offers-topics-in-season` | Done | Its command's selection passes: 547 tests, run as three parallel parts under `-n`, one per path (362, 131 and 54) |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the right topics on each edge, and midnight in Chicago | PASS | `test_cut_job_topics_in_season.py` over a made-up season: 31 and 30 days before a range, the day before, the first day, the last day, the day after, two topics newer first, between two ranges of one topic, and a gap. `test_a_cut_form_that_stays_up_past_midnight_in_chicago_offers_the_new_days_topics` asks one running reader at 05:59 and 06:00 UTC on 2026-11-29. All shown failing first |
| ac2: no event without a topic, every day | PASS | `test_every_event_with_a_topic_has_one_on_the_cut_form_every_day`, over the committed config from a year before its first range to a year after its last. It fails with the rule's fallback taken out |
| ac3: finished, waiting and running cuts, and a form opened earlier | PASS | `test_cuts_on_a_topic_the_cut_page_no_longer_offers_go_on_as_before_and_an_open_form_is_accepted`: listed, opened, copied, downloaded, finished, and a new form on the topic answered `202`. `test_a_cut_job_on_a_topic_the_form_no_longer_offers_is_finished`: the worker cuts de-extinction on 2027-01-20 |
| ac4: `find`, `search` and the worker take every topic | PASS | `test_find_and_search_take_every_topic_of_the_taxonomy_whatever_the_tubs_form_offers`, on the check both commands make, and the worker's test above |
| ac5: every committed topic has dates | PASS | `test_every_topic_of_the_argument_taxonomy_has_its_dates_in_topics_yaml`, which also holds the two files to the same event |

The PM's conditions:

| Condition | Evidence |
|---|---|
| 1. The day of the request | The midnight test above. It fails when the day is fixed at first use, and when it is UTC's |
| 2. Caselist ranges only | The made-up season has a tournament entry that would show its topic early. Counting entries fails three tests |
| 3. No image without the file, no silent fallback | `test_a_deploy_without_the_files_the_cut_form_follows_is_refused[config/landscape/topics.yaml]`. At run time an unreadable file gives today's words, "Card cutting can't be reached right now. Try again in a minute.", and is tried again at the next request |
| 4. An earlier form is accepted | ac3's test. It fails with a refusal by season put in |
| 5. A topic already chosen that has left | The form never opens with one chosen: `cut.html` marks no option as selected. A refusal is shown on the open page by the script and does not reload the form. So there was nothing to change |
| 6. The comment in `topics.yaml` | At the end of its header |
| 7. In `debate_core`, no topic id and no date in Python | `topics_in_season.py`, which holds only the 30 days |

## What was run

* **Red first:** the new tests against a rule that offered every topic and the old deploy script: 19 failed, 277 passed.
  18 failed for their reason. The nineteenth was a mistake in my page test, which compared the order of two cuts
  made at the same moment; it is ac3's test, about behavior that must not change, so its proof is the break below.
* **17 deliberate breaks** of the rule, the reader, the job service, the worker and the CLI, each in a throwaway copy:
  16 caught. The survivor read only a topic's first range; the made-up season now has a case that catches it.
* **The affected set,** `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`: **stopped at its 600-second limit** (exit 124),
  at 93% of the 10,970 not-slow tests, with no test failed. Its slow pass never started. The rest is CI's, by working agreement 10
* **The tests nearest the change, by name, after that stop:** every test file that names a file I changed, the reader or
  the tub's container, with `tests/architecture` and `tests/specs`: 2,590 not-slow and 64 slow tests passed, none skipped.
* **Left to the pull request's CI, which must be green before the merge:** the last 7% of the affected set's not-slow tests,
  the rest of its slow ones, `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed no file in the last two.
* **Whole-repo checks:** `ruff check`, `ruff format --check`, `pyright` on the four packages and the changed tests (0 errors),
  `lint-imports` (24 kept), `check_thin_handlers.py`, `check_links.py`, `check_command_blocks.py`,
  `docs_index.py --check-descriptions` and `validate_specs.py` all pass
* Not done: a deploy, a real image build, a live model call.

## Files changed

* `debate_core`: `cut_jobs/topics_in_season.py` is the rule. `choices.py` applies it, and `choice_files.py` reads the
  dates, keeps the files and works out the topics at each request.
* `debate_api`: `container.py` gives the reader the clock. A comment in the `Dockerfile` counts the files.
* `scripts/tub_deploy.sh` and `docs/runbooks/evidence-search.md`: the file in the image, and in the runbook's list.
* `config/landscape/topics.yaml`: the comment only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 24, of which 11 are days in one table | 1, which said that the form offers every topic | About 3.3, in one process |

## Deviations from the spec

1. **Files outside the spec's packages.** The PM allowed `scripts/tub_deploy.sh`, its test and the runbook's list. Beside
   those, one test went into `packages/debate_workers/tests` and one into `packages/debate_cli/tests`, because ac3 and
   ac4 are about the worker, `find` and `search`, and one runbook sentence now names topics too.
2. **It ran beside `v1-e42-t30`,** by the PM's ruling of 2026-12-29.

## Decisions and assumptions

* **Before an event's first topic is near, that topic is offered.** The spec keeps the topic that ended last, and on such
  a day none has ended, while ac2 wants no event without a topic. It does not arise in today's season.
* **A topic with no dates comes first in its event,** since it is most likely a new one. The function's log names it, so
  even an emptied `topics.yaml` never offers every topic unsaid. The committed-config test refuses it before that.
* **A topic only in `topics.yaml` changes nothing on the form.** Military AI stays until its successor is in
  `config/argument_taxonomy.yaml` too.
* **The dates file's reader is loaded when the form is first opened,** not when the function starts. It takes about 30 ms
  on this Mac, which a function that only searches need not spend.

## Operator follow-ups

None for the merge. The form changes at the next tub deploy, by
[the runbook's step](../runbooks/evidence-search.md#step-8--deploy-dev-as-tubdeployer-and-check-it-through-cloudfront).

## Follow-up work

* **The March and April topic needs a task, or an operator's edit, in January,** with the coach's resolution and dates,
  in time for both deploys by 2027-01-30.
* `docs/guides/landscape-taxonomy.md` tells the coach how to edit `topics.yaml` and does not say that its dates now
  decide the form. The file's own comment does. One sentence there would help; it was outside this task's files.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. All five criteria pass and the six conditions are met.

- **What the PM read:** the rule, the form's choices, the files' reader, the deploy script, the comment in `topics.yaml`, the runbook's change and the report. The image has every library the new reader needs.
- **Tried by the PM:** from only the files the deploy script lists, the form offers national health insurance and military AI today, and also on 2027-01-30 and 2027-07-01.
- **Tests, on dev at 79ca843, which the branch already holds:** 2,830 passed: 1,770 of the API's and 1,060 of the cut jobs', the configuration's, `find`'s, the worker's and the specs'. 8 faults planted in the rule and the reader, 8 caught.
- **Not checked by the PM:** the deploy script's own tests don't run in the PM's container, with or without this change. They run on the Mac in the pull request's block, and in CI. The rest of the affected set is CI's, which must be green before the merge.

**Rulings.** 1. Before an event's first topic is near, that first topic is offered: accepted. It is the only way to keep "no event without a topic", and it doesn't arise this season. 2. The two test files outside the package list are accepted, because ac3 and ac4 are about the worker, `find` and `search`. 3. The follow-ups go to the next PM batch: the March and April topic, due on dev and deployed by 2027-01-30 if it starts on 2027-03-01, and one sentence in `docs/guides/landscape-taxonomy.md` that its dates also decide the form.
