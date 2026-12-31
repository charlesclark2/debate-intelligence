# Session report: v1-e41-t23-the-remove-smoke-file-no-longer-decides-the-slowest-part

| | |
|---|---|
| Task | `v1-e41-t23-the-remove-smoke-file-no-longer-decides-the-slowest-part` — The remove smoke file's setup no longer decides CI's slowest part |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t23-the-remove-smoke-file-no-longer-decides-the-slowest-part.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t23-the-remove-smoke-file-no-longer-decides-the-slowest-part.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t23-the-remove-smoke-file-no-longer-decides-the-slowest-part` |
| Session status | COMPLETE: the PM ruled on 2026-12-31 to close the task with nothing built. No code was written. |

## Summary

**The task closes with nothing built, as I recommended and the PM ruled on 2026-12-31.** The remove smoke file no longer decides the
slowest part. What decides it is which runner a part gets: GitHub's runners differ almost twofold in
speed, and in 14 of dev's last 16 full runs the slowest part was the one on the slowest runner.

On a normal pull request, spreading the file saves about 1 second (8 at most), and sharing one installation
among the tests that only read saves about 3. If the file cost nothing at all, the saving would be about
23 seconds, still under the half minute you set as the line.

Two things found on the way matter more. Test parts are over the 2-minute line on most pull requests, and
the repository's own rule for that is more parts (question 3). And a test that failed dev twice on 30 December found a real
fault: `landscape copy`, when interrupted, can return while its download still runs (section 6).

## The proposal

**Where the figures come from.** All of them were read on 2026-12-31 through the GitHub API; no CI run was
started. *Counted* means read from a run, or a sum or average of such figures. *Estimated* means worked out
from them with the method in "How the estimates were made".

* **Dev:** the last 16 full push runs that passed and still had their durations, 30 and 31 December. One
  failed push in between (52841418909) is left out because its failed part kept no durations.
* **Pull requests:** the last 20 passing `ci` runs on task branches, 29 to 31 December.
* A push part measures coverage and a pull request's does not, so push parts take longer. The two are kept
  apart throughout.

### 1. Today

**The pytest step, in seconds (counted)**

| | Fastest part | Average part | Slowest part | Range of the slowest |
|---|---|---|---|---|
| Dev's 16 pushes | 284 | 365 | 464 | 422 to 505 |
| 20 pull requests | 122 | 155 | 206 | 80 to 349 |

**The file no longer decides the slowest part (counted).**

* Over the 16 pushes the slowest part was part 1 five times, part 5 three times, and parts 2, 3, 4, 6, 7
  and 8 the other eight.
* The file ran whole, always in part 1, in 12 pushes. The slowest part averaged 463 s in those and 467 s in
  the four where the file was spread. How the file is dealt makes no visible difference.
* On pull requests the file was not chosen in 6 of 20, already spread in 11, and whole in 3. A pull
  request chooses fewer files, so its share is smaller and the file is usually over it.

**What decides it is the runner (estimated).** Comparing each file's time with its usual time gives each
part's runner speed. Over 128 parts it runs from 0.73 to 1.39 times the usual time. The slowest part was on
the slowest of its run's eight runners in 14 of 16 pushes, and on the second and fourth slowest in the other
two.

**Why it looked different in November.** The file took 911 s against a share of 775 s then. The suite has
grown around it: it now takes 796 to 1,206 s against a share of 934 to 1,267 s (counted). It still flips
between whole and spread, because its recorded time depends on the runner that recorded it. In 5 of these 16
runs it was over the share.

**One point the other way.** When the file is whole, its part is the slowest more often than chance: 5 of 12
pushes, and all 3 pull requests. In the pushes its part held about 3% more work than the average part
(estimated), and it was also on the slowest runner in all five. I can't rule out that the file slows its own
part a little. The most that could be worth is counted, not modelled: the gap between that part and the next
slowest. Over the 20 pull requests that gap averages **8 s**.

<details><summary>The 16 pushes to dev</summary>

"File / share" is the file's recorded seconds against an eighth of the run's. Runner speed is the slowest
part's: 1.00 is usual and higher is slower (estimated; the rest is counted).

| Run | Commit | pytest step, parts 1 to 8 (s) | Slowest | The file | File / share (s) | Its runner |
|---|---|---|---|---|---|---|
| 52908836579 | `9cc021c` | 392, 350, 381, 282, 349, 296, 281, 444 | part 8, 444 | whole, part 1 | 985 / 1054 (0.93) | 1.32 |
| 52908595467 | `97c6317` | 380, 294, 323, 339, 402, 299, 291, 422 | part 8, 422 | whole, part 1 | 935 / 1038 (0.90) | 1.23 |
| 52906100451 | `9195c08` | 346, 350, 264, 367, 453, 377, 310, 381 | part 5, 453 | whole, part 1 | 843 / 1074 (0.79) | 1.25 |
| 52904716401 | `e1171df` | 354, 451, 461, 401, 459, 352, 322, 446 | part 3, 461 | spread | 951 / 1206 (0.79) | 1.20 |
| 52853456316 | `56fce08` | 435, 289, 304, 361, 463, 321, 403, 427 | part 5, 463 | whole, part 1 | 1171 / 1130 (1.04) | 1.25 |
| 52847340463 | `20c646f` | 339, 457, 312, 419, 291, 303, 288, 290 | part 2, 457 | whole, part 1 | 897 / 1019 (0.88) | 1.34 |
| 52842996413 | `d409cf2` | 294, 272, 294, 459, 298, 317, 257, 313 | part 4, 459 | spread | 799 / 934 (0.86) | 1.28 |
| 52842347962 | `73a2b6f` | 411, 250, 271, 447, 421, 293, 457, 336 | part 7, 457 | whole, part 1 | 935 / 1080 (0.87) | 1.34 |
| 52841340118 | `2cdcf5e` | 505, 298, 350, 437, 298, 445, 295, 494 | part 1, 505 | whole, part 1 | 1191 / 1166 (1.02) | 1.36 |
| 52837202896 | `57e4066` | 308, 341, 373, 337, 309, 465, 333, 461 | part 6, 465 | whole, part 1 | 796 / 1101 (0.72) | 1.39 |
| 52824485537 | `4dae05f` | 271, 288, 326, 439, 487, 436, 369, 377 | part 5, 487 | spread | 886 / 1104 (0.80) | 1.27 |
| 52805055077 | `596950d` | 462, 444, 266, 316, 447, 273, 359, 290 | part 1, 462 | whole, part 1 | 1155 / 1075 (1.07) | 1.31 |
| 52804237378 | `ec34447` | 479, 312, 356, 261, 304, 429, 306, 407 | part 1, 479 | whole, part 1 | 1206 / 1083 (1.11) | 1.35 |
| 52697466352 | `d3e9054` | 284, 446, 462, 397, 277, 456, 409, 293 | part 3, 462 | spread | 902 / 1113 (0.81) | 1.27 |
| 52695984665 | `8bad818` | 473, 363, 381, 285, 409, 274, 319, 317 | part 1, 473 | whole, part 1 | 1189 / 1067 (1.11) | 1.33 |
| 52695294229 | `d57a97d` | 481, 470, 392, 428, 388, 448, 354, 440 | part 1, 481 | whole, part 1 | 1204 / 1267 (0.95) | 1.38 |

</details>

<details><summary>The 20 pull requests (all counted)</summary>

"`ci`" is from the first job's start to the end of the `ci` check.

| Run | Task | Test files | pytest step, by part (s) | Slowest | The file | `ci` (s) |
|---|---|---|---|---|---|---|
| 52910999146 | `v1-e09-t101` | 435 | 201, 145, 174, 198, 143, 186, 228, 220 | part 7, 228 | spread | 282 |
| 52907965337 | `v1-e42-t31` | 394 | 162, 146, 195, 234, 168, 211, 186, 143 | part 4, 234 | spread | 300 |
| 52905449389 | `v1-e32-t70` | 507 | 150, 202, 197, 189, 199, 176, 178, 176 | part 2, 202 | spread | 254 |
| 52904124886 | `v1-e43-t02` | 362 | 158, 157, 185, 202, 189, 235, 154, 186 | part 6, 235 | spread | 289 |
| 52847574665 | `v1-e42-t24` | 491 | 162, 173, 263, 202, 213, 172, 171, 187 | part 3, 263 | spread | 318 |
| 52836777529 | `v1-e43-t13` | 392 | 175, 143, 192, 221, 215, 213, 186, 149 | part 4, 221 | spread | 277 |
| 52834249088 | `v1-e09-t52` | 1009 | 271, 213, 225, 180, 181, 282, 222, 210 | part 6, 282 | spread | 1048 |
| 52804078246 | `v1-e42-t30` | 387 | 190, 220, 201, 254, 158, 143, 205, 196 | part 4, 254 | spread | 320 |
| 52695523898 | `v1-e09-t93` | 189 | 54, 84, 76, 68, 100, 80, 87 | part 5, 100 | not chosen | 160 |
| 52694389064 | `v1-e39-t39` | 275 | 101, 163, 195, 117, 104, 137, 131, 142 | part 3, 195 | spread | 244 |
| 52689134776 | `v1-e42-t37` | 148 | 60, 84, 75, 57, 110 | part 5, 110 | not chosen | 194 |
| 52688247010 | `v1-e43-t12` | 188 | 53, 74, 93, 71, 81, 87, 169 | part 7, 169 | not chosen | 220 |
| 52683428572 | `v1-e42-t36` | 361 | 130, 130, 228, 149, 125, 136, 196, 192 | part 3, 228 | spread | 287 |
| 52596318438 | `v1-e09-t95` | 706 | 349, 170, 211, 194, 183, 248, 194, 186 | part 1, 349 | whole, part 1 | 480 |
| 52594986461 | `v1-e42-t29` | 495 | 151, 220, 143, 220, 185, 177, 160, 162 | part 4, 220 | spread | 287 |
| 52587287747 | `v1-e40-t54` | 96 | 104, 121, 95, 86 | part 2, 121 | not chosen | 179 |
| 52582780510 | `v1-e09-t88` | 302 | 97, 80, 82, 88, 89, 128, 95, 123 | part 6, 128 | not chosen | 208 |
| 52578800497 | `v1-e42-t28` | 482 | 256, 161, 176, 160, 156, 182, 193, 214 | part 1, 256 | whole, part 1 | 305 |
| 52484547341 | `v1-e09-t81` | 61 | 53, 49, 80 | part 3, 80 | not chosen | 130 |
| 52481773917 | `v1-e42-t18` | 482 | 238, 168, 220, 158, 193, 168, 154, 187 | part 1, 238 | whole, part 1 | 304 |

</details>

### 2. The ways out

Each option replays the recorded runs with the same files and the same runners, changing only the deal or the
file's cost. The "today" pull-request figures are counted. Every other figure is estimated.

| Option | Slowest part, 12 pushes | Slowest part, 14 PRs with the file | Slowest part, all 20 PRs | Saved on a PR, average of 20 | All parts' pytest time, PR with the file |
|---|---|---|---|---|---|
| **Nothing (today)** | 468 s | 243 s | 206 s | | 1,484 s |
| Spread a file above 0.75 of a share | 463 s | 241 s | 204 s | 1 s | 1,485 s |
| Spread above 0.5 | 464 s | 241 s | 204 s | 1 s | 1,485 s |
| Spread above 0.25 | 464 s | 242 s | 205 s | 1 s | 1,486 s |
| Spread above 0.1 (about 15 files) | 462 s | 242 s | 205 s | 1 s | 1,486 s |
| One installation for the tests that only read, best case | 465 s | 239 s | 202 s | 3 s | 1,468 s |
| The same, as the workers would really share it | 470 s | 241 s | 204 s | 2 s | 1,484 s |
| Both: spread above 0.5 and the best-case sharing | 466 s | 241 s | 204 s | 1 s | 1,485 s |
| A prepared copy of the installation for every test | 450 s | 225 s | 193 s | 13 s | 1,390 s |
| *Ceiling: the file costs nothing* | 419 s | 210 s | 182 s | 23 s | 1,294 s |

* **A difference of 1 to 5 s here is noise.** Any change to the deal reshuffles which files land on which
  runner, which moved single pull requests by 10 s the wrong way and 37 s the right way. Averaged over many
  random runners instead, spreading above 0.5 saves 0.3 s on a pull request that holds the file.
* **Spreading costs no extra runner time.** Allowing for runner speed, the file takes about 902 s whole and
  861 s spread. Its costly setup is already rebuilt for every test, so there is nothing for more parts to
  repeat.
* **"Both" gains nothing over either.** Spread over eight parts, the tests that could share an installation
  are mostly on different runners.
* **The prepared copy is the only option with a real effect, and the least certain.** It assumes the file's
  cost halves; I did not build it. The copy would have to reproduce the bucket's version ids and the paths
  stored in the database, and would change the setup of all 42 removal tests to save 13 s.

### 3. What a shared installation would mean

The setup is almost all one fixture, `published`: three imports, a publish and a status check through the
installed command. It is about 10 of 12 s on the Mac. On a usual runner a test's setup is about 12 s
(estimated).

**14 of the 42 tests only read, and 28 change something.** I read all 42. A scratch probe (not committed)
then compared the data directory, the database's contents and every bucket version before and after a test.
It confirmed all 14 readers. It also ran 5 of the 28 and found changes in each; the other 23 are from reading.

| Starting state | Tests that only read | Setups saved at best |
|---|---|---|
| `published` | 7: the plan as a person reads it; prod without `--confirm-prod`; a sha256 held nowhere; a removal profile missing from the AWS config; the everyday profile named for a takedown; a source plan for a file one team holds; the same for two teams | 6 |
| `versions_left_under_a_delete_marker` | 3: versions left fail `status`; a refused version listing; `status` never deletes or downloads a version | 2 |
| `removed_with_its_later_upload` | 2: `status` after a complete removal; a plan that may not list versions | 1 |
| `an_old_index_too` | 1: old manifest and aggregate versions fail `status` | 0 |
| `revised_at_two_of_the_teams_paths` | 1: a later upload held at a second path | 0 |

So sharing saves 9 of 42 setups at best. pytest-xdist builds a shared fixture once per worker, and
`--dist worksteal` can't keep a group of tests on one worker, so it could be as few as 3.

**How a test that leaves something behind would be caught.** The shared fixture would do what the probe did:
compare files, database and bucket versions after each test, and fail that test by name if anything moved.
It would also have to check what those comparisons miss:

* **Settings.** Three of the seven `published` readers change the command's environment, one of them to prod.
* **The stand-in bucket's refusals.** Two readers tell it to refuse version listings.

**What it would weaken.** `tests/smoke/conftest.py` fails any check that leaves a stand-in server running. A
shared installation needs one running between tests, so that guard would need an exception. For 3 s, I don't
think that is worth it.

### 4. Every selected test is still in exactly one part

* **Spreading.** `parts_dealt` in `tests/pytest_plugins/run_in_parts.py` gives each test one part, whether
  its file is dealt whole or test by test. A fraction changes only which files `by_durations` leaves out of
  the deal, and every part collects those files. So the rule holds at every size.
* **Sharing an installation** doesn't touch the deal.
* **How the proof covers it.** The proof makes its deals with the same function CI uses, at every size from
  one part to eight, for the whole suite and for a small affected set. A new fraction would be covered without
  changing the proof.
* **A gap in the proof today.** Its invented durations never make a file heavier than a share for the whole
  suite, at any size. A deal that mixes whole and spread files is proved only for the small set at eight parts
  (3 files spread there). Dev's real runs mix them often. The rule holds by construction, so this is a gap in
  the evidence and not a fault (question 5).

### 5. What it saves on a normal pull request

| | Minutes saved |
|---|---|
| Spreading, at any fraction | about 0.02, and at most 0.13 |
| Sharing among the readers | 0.03 to 0.05 |
| A prepared copy for every test | about 0.2 |
| The file costing nothing | about 0.4 |

The slowest part was the last job to finish in 18 of the 20 pull requests, so a saving there does reach `ci`.
Every row is under half a minute, so by your rule **I recommend closing the task**.

**What would help.** The slowest part is over agreement 1's 2-minute line in 17 of the 20 pull requests, and
`ci` is over the 3-minute target in 17 and the 5-minute budget in 6 (counted). `ci.yml` says what to do then:
raise `MOST_PARTS`. On pull requests that hold the file, nine parts would save about 24 s and ten about 43 s
(estimated). These are more of the same free runners. Each extra part repeats about 25 s of startup, and two of
the 20 pull requests already had a part wait 86 s and 786 s for a runner, so it needs its own look
(question 3).

### 6. Tests a slow runner can fail

None was changed. I searched the tests for clocks, sleeps and time limits and read what I found, so a limit
written in an unusual way could be missing. I left out limits of 5 s or more on work that normally takes
milliseconds, and tests on virtual time.

**Failed on dev, or close to it**

| Test | Real time it allows | What was seen |
|---|---|---|
| `packages/debate_cli/tests/bucket_mode/test_landscape_copy_command.py::test_an_interrupted_step_leaves_no_local_copy` (3 cases) | Not the cause: the fault is in the command | Failed dev's pushes 52688743805 and 52841418909 on 30 December, on two different cases, and passed on the pushes after each. The test is right. See the correction below. |
| `packages/debate_core/tests/retrieval/test_author_notes.py::test_no_page_stalls_the_reading[10,000 bios]` | 5 s | 4.0 s on the Mac with coverage on, as a push runs it. Not seen failing yet. |
| `packages/debate_core/tests/application/test_author_sources.py::test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite` | 20 s, raised from 5 s on 29 December | At 5 s it was the failure in 34 of the last 40 failed `ci` runs. Since the change it has taken up to 12.5 s. |

**Correction to the first row (PM, 2026-12-31).** I had put this failure down to too little real time, as an
inference. The PM found the cause, and it is a fault in the command:

* SIGTERM and SIGHUP raise an exception in the main thread wherever it stands.
* When that is inside `ThreadPoolExecutor`'s start of a new thread, the executor never records the thread, so
  the loop's end does not wait for it.
* The command then deletes its local copy and returns while the download still runs.

The PM reproduced it with a small script on Python 3.12; I did not repeat that. The fault gets its own task.

**Little to spare, not seen failing**

| Test | Real time it allows |
|---|---|
| `packages/debate_core/tests/application/tub/test_usage_counting.py`: `test_an_action_raises_its_own_count_for_the_day_and_the_month_and_a_coachs_raises_none`, `test_a_minute_without_counts_starts_with_an_error_or_with_two_slow_ones_in_a_row` | 0.25 s for another thread to write a count |
| The same file: `test_a_count_that_hangs_is_waited_for_until_its_limit_and_no_longer[a-page]` | Back within 1.0 s of a 0.25 s wait |
| `packages/debate_api/tests/test_usage_counts.py`: the tests that check a count after a page | The same 0.25 s |
| `tests/scripts/test_hard_stop.py::test_hard_stop_ends_a_tree_that_obeys_term_without_kill` | 1 s for three processes to start |
| `tests/scripts/test_hard_stop.py::test_hard_stop_kills_every_process_of_a_tree_that_ignores_term` | 2 s for seven processes to start |
| `tests/scripts/test_hard_stop.py::test_hard_stop_gives_a_run_that_waited_its_whole_limit_and_no_more[1.2-3]` | 0.8 s beyond its own 1.2 s sleep |
| `packages/debate_core/tests/application/test_caselist_parse.py::test_each_parse_on_a_reused_worker_gets_the_whole_time_limit` | 0.5 s to parse a file, after a 1 s stall |
| The same file: `test_a_parse_past_the_time_limit_is_stopped_and_the_run_carries_on`, `test_a_worker_slow_to_start_counts_none_of_its_start_against_the_time_limit`, `test_a_parse_past_the_time_limit_after_a_slow_start_still_stops_as_a_timeout` | 1.5 s to parse a file |
| `packages/debate_core/tests/integrations/discovery/test_feed_parsing.py::test_an_entity_expansion_attack_is_refused_without_expanding` | 1.0 s |
| `tests/scripts/test_compare_card_clusters.py::test_one_key_answers_and_a_key_pressed_before_the_question_is_discarded` | 1.0 s for a key to reach a terminal |

### Questions for the PM

1. **Close this task with nothing built?** I recommend yes. No option saves half a minute, and the file no
   longer decides the slowest part.
2. **If you would rather build something, which?** I recommend spreading files above 0.5 of a share. It is a
   small change to one rule, it adds no runner time, and it stops the file flipping between whole and spread.
   Expect steadier deals, not a faster `ci`. I recommend against sharing an installation.
3. **File a separate task to raise `MOST_PARTS`?** I recommend yes, to ten. It should first check how many
   jobs the account can run at once, then compare the slowest part and the wait for runners over about ten pull
   requests before and after.
4. **File a task for the tests in section 6?** I recommend yes, starting with the three in the first table. The
   landscape copy test has already turned dev red twice.
5. **Should the whole-suite proof include a spread file?** I recommend yes, as a line in whichever task next
   touches the deal: give one file in its invented record more than a share.
6. **If you close it, how should the Goal be recorded?** ac1 asks for what is ruled to be built, and a ruling
   to build nothing leaves nothing to test. I recommend you amend ac1 to say so and set the phase yourself. I
   have left it `InProgress`.

**The PM's rulings, 2026-12-31, on the proposal at `5dee6cf`.** Every recommendation is accepted, with the
correction to section 6 above. The questions stay as they were asked.

1. Yes: the task closes with nothing built.
2. Nothing.
3. Yes, as a P3 task.
4. Yes, as two tasks. The fault in `landscape copy` is one of them.
5. Yes, in question 3's task.
6. As recommended: ac1 is amended to record the ruling. The PM had this session make the change and set the
   Goal's and the Plan's phase to `Succeeded`.


## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `the-remove-smoke-file-no-longer-decides` | Closed, nothing built | The proposal was made and ruled on. The PM ruled on 2026-12-31 that nothing is built. |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 (as amended): the proposal is ruled on by the PM, nothing is built, and the report gives the slowest part today and what each option would do to it | PASS | The PM's ruling of 2026-12-31 on `5dee6cf`: "close it with nothing built". The slowest part today is in section 1, and each option's effect on it in section 2. |
| Node: Slowest part tests pass (`uv run pytest tests/scripts -k "parts or durations"`) | NOT RUN | No code changed. |

## Files changed

* This report.
* The task's spec: ac1's description, and the Goal's and the Plan's phase.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None from the spec as amended. The PM's ruling of 2026-12-31 replaced ac1's description, which had asked for
what is ruled to be built.

## Decisions and assumptions

### How the estimates were made

* **Runner speed.** For each test file, its median seconds over the 16 pushes. A part's speed is the weighted
  median of its files' seconds over those medians, leaving out the remove smoke file and spread files, and
  repeated until it settles.
* **Step time.** A push part's step is 15 s plus 1.28 times its work over four workers, fitted on 128 parts
  and typically within 13 s. A pull request's was fitted the same way on the 20 averages: 10 s plus 0.85.
* **The replay.** Each option is dealt by the record the run restored, with the repository's greedy rule. At a
  fraction of 1.0 my copy gives the same deal as `by_durations`, and for the 7 pull requests that could be
  compared it put every file in the part `ci` did. For the 12 pull requests whose record is no longer kept, a record of
  usual times stands in. A push's runner speeds are measured. A pull request's are worked back from its step
  times, so they also absorb anything else that slowed that part.
* **12 of the 16 pushes** are replayed, those whose restored record is also kept. The model's "today" for them
  is 468 s and the counted average is 461 s.
* **Random runners.** The 0.3 s in section 2 and the nine and ten parts in section 5 redraw the measured
  speeds at random. That model gives 231 s for the slowest part on 13 pull requests with the file, against 240 s
  counted, so read its savings and not its totals. It leaves out any wait for a runner.
* **The sharing rows.** The file keeps 0.865 of its cost at best (9 setups saved) and 0.96 as shared by four
  workers (3 saved). The prepared copy keeps 0.5 whole and 0.6 spread, which is an assumption.

### Checks

| Command | Result |
|---|---|
| The remove smoke file with the probe, six workers, 115-second limit | Stopped at its limit with nothing failed. The Mac was at load 40 from other work. 9 tests had finished. |
| The 10 remaining read-only tests with the probe | 10 passed in 38 s |
| The time-limited tests of section 6 that are quick to run, with coverage | 250 passed in 35 s |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py` | All pass: 916 spec files, 5,786 links, no `#` comment in a command block |
| The affected set, ruff, pyright, lint-imports | Not run: no code changed, only this report and the task's spec |

The scripts are in this session's scratchpad and are not committed.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

The PM accepted three tasks on 2026-12-31. This session filed and started none of them.

* Raise `MOST_PARTS` (P3), and give the whole-suite proof a file that is spread (questions 3 and 5).
* The fault in `landscape copy`: an interrupted command can return while its download still runs (section 6).
* The other tests in section 6 that allow too little real time (question 4).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted as complete. Nothing is built, as ruled on 2026-12-31.

- **Read:** the changes since the proposal at 5dee6cf. ac1 has the ruling's words exactly, the Goal and the Plan are Succeeded, and nothing else in the spec changed.
- **Section 6:** its first row now says that the test is right and the fault is in `landscape copy`, with the cause.
- **Rulings 4 and 5:** the session read them rightly. The follow-ups are three tasks, already filed: v1-e32-t73 for the fault in `landscape copy`, v1-e41-t47 for the number of parts with the whole-suite proof's spread file, and v1-e41-t48 for the tests with too little real time.
- **Tests:** none, because no code changed. CI must be green before the merge.
