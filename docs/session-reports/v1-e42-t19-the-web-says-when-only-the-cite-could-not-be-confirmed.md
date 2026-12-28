# Session report: v1-e42-t19-the-web-says-when-only-the-cite-could-not-be-confirmed

| | |
|---|---|
| Task | `v1-e42-t19-the-web-says-when-only-the-cite-could-not-be-confirmed` — When a passage held up and only its cite could not be confirmed, the web says so |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t19-the-web-says-when-only-the-cite-could-not-be-confirmed.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t19-the-web-says-when-only-the-cite-could-not-be-confirmed.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t19-the-web-says-when-only-the-cite-could-not-be-confirmed` |
| Session status | PARTIAL: built and tested, with the coach's approved words. The cut in dev is open <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A web cut now ends with `CITE_NOT_CONFIRMED` when it made no verified card and at least one article's card failed for its cite and nothing else.
When the passage itself failed, today's code and words stay. The worker decides by the card's reason codes, never by a message's text.

**Look at first:** [the words](#the-words-approved-by-the-coach) a student reads. The coach approved them on 2026-12-27.

The phase stays InProgress, because the cut in dev (ac4) is the operator's.

## The words, approved by the coach

A student reads this under the heading "No card was cut":

> A passage was found, and it matches its article. But part of the cite, such as who wrote the article or when it was published, could not be confirmed, so no card is shown. Try another article. If you gave a link, you can also show it to your coach.

**The coach approved these words on 2026-12-27.** They replace this session's draft.

## The rule

| What the articles' cards failed for | The job ends with |
|---|---|
| One link: the cite alone | `CITE_NOT_CONFIRMED` |
| One link: the passage alone, or the passage and the cite | `NO_VERIFIED_CARD`, as today |
| A sentence, several articles: one card failed on the cite alone, in any position | `CITE_NOT_CONFIRMED` |
| A sentence, several articles: no card failed on the cite alone | `NO_VERIFIED_CARD`, as today |
| Cutting turned off, the spending limit, time run out, or an ending the AI company caused | As today. These still come first |

* **"The cite alone"** means the card's only reason code is `CITATION_UNVERIFIED`. The verifier names every check that failed, so a card with
  that one code has a passage that matched its article.
* **A reason code added later counts as the passage's,** so a new kind of failure is never called a cite problem by accident.

## What an old tub shows

A tub without this task still opens the page, and says "Something went wrong on our side. Try again, and tell your coach if it repeats."
That is untrue, so the tub is deployed before the worker. This holds only for a tub that has `v1-e42-t14`. An older one cannot open that
student's *Cut a card* page for up to seven days. The runbook now says both.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-web-says-when-only-the-cite-failed` | Built | Its command, `pytest packages/debate_core/tests packages/debate_api/tests -k cut`: 1,309 passed |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the cite alone gives the new code, a failed passage keeps today's, one article of each kind gives the new one, shown failing first | PASS | `test_cut_job_runner.py`. The failing run is commit `cd757e5` ([below](#shown-failing-first)) |
| ac2: the page shows the coach's approved words, with the accessibility checks passing unedited | PASS | [Approved on 2026-12-27](#the-words-approved-by-the-coach). `test_cut_job_record.py` holds them word for word, `test_cut_page.py` finds them on the page, and the unedited checks pass in Chromium at all three sizes |
| ac3: the counting, the cost, the audit record and the rule that no unverified card is stored or shown are unchanged | PASS | `test_cut_job_runner.py` checks for both endings: one cut counted, the same cost, the whole audit record, and no file stored |
| ac4: the runbook's order, and one cut in dev that fails on its cite alone (operator) | NOT RUN | The runbook has the order. [The cut in dev](#operator-follow-ups) is the operator's |

## Shown failing first

The tests were committed first (`cd757e5`), over a new code that nothing chose and that had stand-in words. Seven cases failed, each at its own assertion:

| Behavior | Before the rule |
|---|---|
| The cite alone, for a link and for a sentence | `NO_VERIFIED_CARD` |
| One article of each kind, in either order | `NO_VERIFIED_CARD` |
| One article that does not support the sentence, and one whose cite failed | `NO_VERIFIED_CARD` |
| Three articles that all failed on the cite | `NO_VERIFIED_CARD` |
| The words | The stand-in |

The passage alone, both on one card, the order of the endings and the old tub already behaved as they should, so they passed before and after.
To show that those tests can fail, I broke the finished code in ten ways, one at a time. Each was caught:

| Break | Cases that failed |
|---|---|
| A cite failure among other reasons is enough | 6 |
| Every article must fail on its cite | 2 |
| Only the first article is read | 1 |
| The words are read, not the codes | 10 |
| Every unverified card counts as a cite failure | 10 |
| The rule comes before cutting turned off / the AI company's ending / the spending limit / time run out | 4 / 3 / 2 / 1 |
| An old tub refuses a code it does not know | 2 |

## Checks run

| Check | Result |
|---|---|
| The four test files changed, by name | 288 passed |
| `browser/test_cut_page_in_chromium.py`, by name | 3 passed |
| Affected set, once (`hard_stop.py 600 ... affected_tests.py --run --slow`) | Run whole, 396 test files. Fast tests: 12,958 passed and 1 failed. Slow tests: 55 passed. The failure is not this task's ([below](#the-one-failure)) |
| `ruff check`, `ruff format --check` | Clean |
| `pyright`, whole project | 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 24 contracts kept; 91 handlers within the limit |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| **Left to the pull request's CI, which must be green before the merge** | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`: 61 files, 585 tests |

### The one failure

`test_doctor_fails_exactly_when_the_database_differs_or_an_integration_does_not_import`, in `test_doctor.py`. Hypothesis stopped it with "Input
generation is slow", because one input took 1.6 seconds to make while other work kept the Mac busy. No assertion failed. The file passes alone (40 tests),
and it tests nothing this task changed.

## Files changed

* **`debate_core`, `cut_jobs`:** `record.py` has the code and its words. `runner.py` has the worker's choice.
* **Tests:** `test_cut_job_runner.py`, `test_cut_job_record.py`, `test_cut_job_adapters.py`, `test_cut_page.py` and `test_cut_page_in_chromium.py`.
* **`docs/runbooks/cut-worker.md`:** the tub before the worker for this code, and what an older tub shows.

No source file in `debate_api` or `debate_workers` changed: the page already shows any code's words. No guide changed, because none lists the messages.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 4 (20 cases with the new rows of two existing tests) | 0 | about 15, in one process on a busy machine |

The seconds pass 10 because each runner case makes a real cut, so that only the verifier decides what verified. The Chromium test also opens one failed cut now. Three rows that expected today's code for a page with no author expect the new one.

## Deviations from the spec

* **`v1-e09-t70`, a prerequisite, is InProgress and not Succeeded.** Its code is on dev, and only its deploys are open. The brief said to build this
  task now, so I did.
* **The words are the ones the coach approved,** which differ a little from the spec's description of them.

## Decisions and assumptions

* **An article that could not be read, or does not support the sentence, does not hide a cite failure.** The spec says one such article is enough.
* **The page does not say which article it was.** For a sentence, it names no link, as for every other failure.
* **Nothing new is logged.** The worker's log and the audit record hold the code in the place where they held the old one.

## Operator follow-ups

**Wait until `v1-e42-t11` part 1 has merged,** so that dev is deployed once. That one deploy of the tub and one of the worker also serve the other
tasks the PM's review names. Choose the page in step 6 after that deploy, because more cites can be confirmed by then.

**After the merge: one cut in dev that fails on its cite alone (ac4).** Not on a Wednesday. The PM clears the tub's deploy first, as the runbook
says. `$WT` is the dev checkout kept for deploys, set up by [the runbook's first block](../runbooks/cut-worker.md#before-you-start), at a commit that holds
this task. The whole thing takes about 20 minutes. Each cut costs about $0.10, and never more than $0.75.

**1. Turn cutting off** (seconds; where: `$WT`)

```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like `Cutting is off in dev. No new cut starts, and a running one stops before its next article.`

**2. Deploy dev's tub** (~3 min; where: `$WT`)

```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else scripts/tub_deploy.sh dev; fi
```
Success looks like `{"status":"ok"}` and then `Deployed <sha> to dev: https://tub.dev.wfbdebate.com/`. If it fails, stop here: the worker must not go first.

**3. Deploy dev's worker** (~5 min; where: `$WT`)

```bash
cd "$WT"
scripts/tub_cut_deploy.sh dev
```
Success looks like `Deployed <commit> to dev's cut worker.`, with the same commit as the tub's.

**4. Check which commit the worker is from** (seconds, read-only; where: `$WT`)

```bash
cut_worker_commit() (
  name="debate-$1-tub-cut"
  case "$1" in dev | prod) ;; *) echo "STOP: say dev or prod"; exit 1 ;; esac
  image=$(aws lambda get-function --profile debate-admin --region us-east-1 --no-cli-pager --function-name "$name" --query Code.ResolvedImageUri --output text) || { echo "STOP: the function could not be read"; exit 1; }
  built_from=$(aws ecr describe-images --profile debate-admin --region us-east-1 --no-cli-pager --repository-name "$name" --image-ids "imageDigest=${image##*@}" --query 'imageDetails[0].imageTags[0]' --output text) || { echo "STOP: the image it runs is not in the repository"; exit 1; }
  echo "${name} runs an image built from ${built_from}"
  if ! printf '%s' "$built_from" | grep -qE '^[0-9a-f]{40}$'; then echo "STOP: that is not a commit alone, so what it holds is not known. Deploy the worker again from a clean checkout"; exit 1; fi
  if ! git cat-file -e "${built_from}^{commit}" 2> /dev/null; then echo "STOP: this checkout does not have that commit. Run git fetch origin, then paste this again"; exit 1; fi
  if git cat-file -e "${built_from}:packages/debate_core/src/debate_core/application/cut_jobs/spending.py" 2> /dev/null; then echo "OK: that commit holds v1-e42-t03"; else echo "STOP: that commit is older than v1-e42-t03. Deploy the worker again before cutting is turned on"; exit 1; fi
  if git grep -q 'def join_passages' "$built_from" -- packages/debate_core/src/debate_core/evidence/paragraph_edges.py 2> /dev/null; then echo "OK: that commit holds v1-e09-t43"; else echo "STOP: that commit is older than v1-e09-t43. Deploy the worker again before cutting is turned on"; exit 1; fi
)
cut_worker_commit dev
```
Success looks like the commit from step 3 and two lines that start `OK:`.

**5. Turn cutting on** (seconds; where: `$WT`)

```bash
cd "$WT"
if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day"; else uv run debate-research tub cutting on --env dev --worker-checked; fi
```
Success looks like `Cutting is on in dev, for you and for the accounts you gave it to.`

**6. Find a page (the coach).** Use a card you already have. In your run of 32 cuts on 2026-12-26, 20 cards failed on the cite alone.

* Open one of those Word files. Choose one whose article, when you open it, shows no author or no date. A cite that failed for another reason may be
  confirmed by now, because `v1-e09-t71` has changed how authors are read.
* If you are not sure that only the cite failed, this says so. It is free and asks no model (seconds, read-only; where: `$WT`, with your own file's path):

```bash
cd "$WT"
CARD='/path/to/your/card.docx'
uv run debate-research verify "$CARD"
```
Success looks like one UNVERIFIED card whose only reason is `CITATION_UNVERIFIED`.

* **Keep the link, the sentence and the file's name to yourself.** They go in the web form and nowhere else: not in the repository, this report, a
  message to the PM or a session.

**7. Cut from it.** Sign in to `https://tub.dev.wfbdebate.com/cut` as the coach. Paste the link, and type one sentence with no person's name in it that the
article supports. Success is the heading "No card was cut" with the approved words under it, and no card, Copy card or download on the page.

* **A card means the cite was confirmed this time.** Any other reason means something else stopped it. Try another page. Dev allows three cuts a day.
* **"Something went wrong on our side"** may mean that the tub is older than the worker. Stop, and check step 2.

**8. Turn cutting off again,** unless the PM wants it left on (seconds; where: `$WT`)

```bash
cd "$WT"
uv run debate-research tub cutting off --env dev
```
Success looks like the line in step 1. Then delete the cut from its page.

Tell the PM only the date, the commit, and whether the page showed the approved words. The same order, tub first, holds for prod.

## Follow-up work

* **The runbook's trial cut still lists the worker before the tub.** The PM gave that fix to `v1-e42-t11` in `v1-e42-t15`'s review, so I left it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, partial. Read at `fcda484`, and tried joined with dev `0d4117b9`. ac1 and ac3 pass. ac2 passes once the page has the words the coach approves, which goes in before the pull request. ac4 is the operator's, so the phase stays InProgress and the pull request is `--partial`.

* **The rule is right.** The new code needs a card whose only reason is `CITATION_UNVERIFIED`. The verifier lists every check that failed, so such a card's passage matched its article. A new kind of failure counts as the passage's. Cutting off, a limit and time run out still come first.
* **Nothing else moves.** No unverified card is stored or shown, and the counting, the cost and the audit record are as they were.
* **The words need to be true in every case.** The cite check covers five things: the author, the title, the publication, the date and the web address. The draft names three as if they were all. The PM recommends "part of the cite, such as who wrote the article or when it was published", which is true whichever one failed and no longer to read. "If you gave one" becomes a sentence of its own.
* **Tests.** 1,917 passed for the cut jobs and the worker, and 465 for the site, the specs and the documents. I broke the rule three ways and each was caught.
* **The one failure in the session's run,** a time check in `test_doctor.py`, does not block. The pull request's CI runs the whole selection and must be green.
* **Building before `v1-e09-t70` is Succeeded** is accepted: its code is on dev, and only its deploys are open.
* **One round of dev deploys.** The operator's steps wait until `v1-e42-t11` part 1 has merged. Then one deploy of the tub and one of the worker serve this task, `v1-e09-t70`, `v1-e09-t82`, `v1-e42-t15` and `v1-e42-t11`. In step 6, choose the page after that deploy, because more cites can be confirmed by then.
