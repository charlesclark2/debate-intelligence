# Session report: v1-e09-t103-credentials-on-web-pages-are-read

| | |
|---|---|
| Task | `v1-e09-t103-credentials-on-web-pages-are-read` — Credentials on web pages are read |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t103-credentials-on-web-pages-are-read.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t103-credentials-on-web-pages-are-read.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t103-credentials-on-web-pages-are-read` |
| Session status | PARTIAL: built and checked, and the recording is the operator's |

## Summary

The five shapes of the spec are read on web pages, by the command line and the web worker with the same code. A role's word in the title of a
work is no longer a post. `cite.choose` 1.2.0 exists as a draft that asks for the higher or fuller of an author's two titles. Nothing releases or pins it.

**No eval card's request changes, so the 43 cards score as they did.** Of 272 stored dev sources, 26 web pages and one PDF change, and I read each by hand. None gains
another person's credential, and no stored PDF's author changes.

**The Goal stays InProgress: ac5, the recording, is the operator's.** Its rule is in [docs/data/cite-accuracy.md](../data/cite-accuracy.md#the-rule-for-recording-citechoose-120-v1-e09-t103),
and its block is [below](#operator-follow-ups), for the PM to read first. Three questions for the PM are [below](#questions-for-the-pm).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| credentials-on-web-pages | Built; its check passes | The recording (ac5) is open |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: each of the five shapes, by tests shown failing first | PASS | `test_credentials_on_web_pages.py`: 25 failed and 22 passed before the readers were wired in, and all pass now. The 22 are refusals, which hold on a reader that reads nothing |
| ac2: a neighbor's, an editor's and a captioned person's post, and initials that fit two people | PASS | The same file: `test_a_line_that_may_be_somebody_elses_is_nobodys` and `test_a_full_first_name_is_the_initials_only_where_one_person_fits` |
| ac3: the request asks for the higher or fuller title, in a new version | PASS | `test_from_1_2_0_the_model_is_told_to_write_the_higher_of_two_titles`, which failed before the file existed. It also holds every other line to 1.1.0's words |
| ac4: 43 eval cards and the stored dev sources, before and after | PASS | 43 cards: none changes. 272 sources: 27 change, [listed below](#the-stored-sources-that-change) |
| ac5: the recording | NOT RUN | The operator's, once the PM has read the block |
| Node: `uv run pytest packages/debate_core/tests -k "author_notes or cite_regions or credential or cite"` | PASS | 2,074 passed, 2 expected failures that were there before |

## The ruling on titles, by itself

Built first and compared straight after it, as ordered. **One source's request changes, `EC61D9`, and no eval card's.** Its first author now gets the university that the PDF prints,
as the other three authors do. Its authors are as they were. The new rows failed first: 7 failed, 119 passed.

A title is known by how it is set: in quotation marks, after "author of" or "wrote", in the list that follows, after "in" with a subtitle, or before a publisher and a year in parentheses.
A real post beside it is still read, and a credential may still name the work as a work, such as "author of" it.

## The stored sources that change

272 sources were read, 40 of them PDFs. 16 held-out snapshots were left out by their ids and never opened. Held-out eval cards were compared by hash. A stand-in for the model wrote the credentials,
so the table says what the page now offers, and not what Haiku would write.

| Source | What changed | Command line | Web worker |
|---|---|---|---|
| `X066WY` | The lines under each name | Gains | Gains |
| `8BG3ME` | The same, for all its authors | Gains | Gains |
| `7S5JSE` | The name's own line, whose button text hid the institution | Gains | Gains |
| `TX2BWX` | The note at the byline's star, for both authors | Gains | Gains |
| `Y9MZVN`, `XFG3A2`, `NXAVVC`, `2FH6R6` | The institution in the author tags | Gains | Gains |
| `VH0PMN` (stored twice), `4T2BPZ` | The full first name for the cite's initials | Gains | Gains |
| `VEJ7KW` | A post on the name's line with no mark between | Gains | Not asked: the author isn't verified |
| `TYVZB3` | A first-person bio on the author's own linked page | Gains | Reads no linked page |
| `YG7CGR` | An encyclopedia's author block. The cite had no author, and now has the one the block names | Gains | Not asked: the author isn't verified |
| `ASGGZ8` | The institution, in place of an entry of a reference list | Corrected | Corrected |
| `JWX466` | A button's word at the end of the institution is gone | Corrected | Corrected |
| `0B5E0Y`, `06S8W9` | An entry of a reference list is no credential | Keeps the linked page's | Loses the wrong one, and has none |
| `EC61D9` (PDF) | The ruling on titles | Corrected | Not asked |
| `K8QXQS`, `CA2E4Z`, `4B0HJP`, `QGXWA9`, `8R1RNP` | More of the author's own posts or departments in the request | Request only | Request only, for `4B0HJP` and `8R1RNP` |
| `7GE8MZ`, `RJDWNR`, `HY8X6Q` | An entry of a reference list or a piece of a photo's credit is gone from the request | Request only | Request only |

With the stand-in, sources that get a credential go from 146 to 160 on the command line, and from 104 to 113 the web's way.

On `XQ2J4F`, `QYQXKD` and `80ADXY` only the model can name the author. Their requests are unchanged, and our check now accepts the post printed beside that name.

## What each of the two gets, and what a pin would change

| | Command line (the coach) | Web worker (students) |
|---|---|---|
| The five shapes | All of them | All but the author's own linked page, which it never opens |
| When it asks the model | As today | As today: only for a verified author with no credential in the metadata |
| On dev, after this merges | The next dev build | The worker's next image |
| On prod | The next promotion | The next promotion and the worker's prod image |

**What a pin of 1.2.0 would change later. Nothing is pinned here.**

* **`cite_choose_version` in `config/profiles/dev.toml`** moves only the coach's cuts on dev. The worker refuses that setting.
* **`cite.choose` in `config/promoted.yaml`,** with `PROMOTED_CITE_CHOOSE_VERSION`, moves dev's web cuts at the worker's next image. At a promotion it moves prod's cuts, the coach's and the students'.
  [The promotion's first step](../runbooks/dev-to-main-promotion.md#the-coachs-sample-before-main-pins-a-new-citechoose) would then ask for ten cards of 1.2.0 read by the coach.

## Shapes left out, each with its reason

| Shape | Where | Why |
|---|---|---|
| A sentence of news that tells what somebody did | `9HPXBC` | The same words can hold what the person is. I found no rule that refuses one and keeps the other |
| The opening lines of a page whose title isn't found | `CBS5W3` | The model is never shown them. Finding the title is another reader's work |
| A linked page that the tool doesn't ask for today | `V04V11` | Condition 4 |
| A paper's HTML page that gives no author | `4B31FA` | The author is missing, not the credential |
| A list that prints each post over the name | `3GYZKR`, `BMY02D`, `37GKV1` | The line under a name may be the next person's, so none is offered |
| Author tags that list the names first and the institutions after them | Made-up page | They don't say whose each one is |

**Still possible:**

* **A linked headline right under a name,** not marked as a heading, that reads like a post would be taken for one. No stored source has it.
* **"Student of Professor Dana Pike"** with a capital on the role is an old limit of the check, and it stands.

## Files changed

* `debate_core/retrieval`: `work_titles.py`, `lines_by_a_name.py` and `full_first_names.py` are new. `author_notes.py` uses them, `citation_harvest.py` reads the author tags in their order, and
  `printed_credentials.py` makes two functions public with no change for PDFs.
* `debate_core/application/cite_choice.py`: the lines under a title are read as a web page's.
* `prompts/cite/choose@1.2.0.md`: the draft. 1.1.0 and the lock are untouched.
* `tests/evals/cites`, `scripts/run_cite_eval.py`: the no-worse rule, and `record_new_version.py`, the recording's one command.
* `docs/data/cite-accuracy.md`: the recording's rule and its starting figures.
* The tests named below, and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 90: 59 for the web shapes and their refusals, 12 for titles, 4 through a whole cite, 1 for the prompt, 14 for the recording | 0 | About 8 |

More than 25, because nearly all are rows of six tables, and each shape needs its refusals beside it: this is who a credential belongs to. The recording's 14 guard a spending limit. They take 5 of the seconds, since each runs a small
stand-in command. The tests of `v1-e09-t101`, `t102` and `t105` pass unedited.

**Each rule was taken out once.** 23 rules, one at a time: 19 failed a test at once. The other four showed rows that tested nothing, so I mended or added rows, and all 23 now fail one.

**A page of 4,000 starred names took 18 seconds** in my first version. It now takes 2, by a test that failed on that version. No stored source reads differently since.

## Closing checks

| Check | Result |
|---|---|
| `ruff check`, `ruff format --check` | pass |
| `pyright` (whole project) | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| thin handlers, schemas, prompt lock, links, document descriptions, command blocks, `validate_specs.py` | pass |
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **3 failed**, 17,818 passed; its slow tests, 120 passed. The three are fixed, see below |
| After the fix: every test file that loads the prompts, and the node's check | 72 files, 3,696 passed; 2,074 passed |
| Left to the pull request's CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode` |

**The affected run found one real fault.** The budget allows 6,000 tokens for the fixed part of a `cite.choose` request, and my first wording of the new line passed that by 162 bytes, counted at a token a byte.
The bound is a spending limit, so I left it alone and cut the line from 400 bytes to 225. The longest request now has 13 bytes to spare. Only the prompt's text changed, so I ran the tests that load it and not the whole
affected set again. A later version with one more sentence will need that allowance looked at first.

## Deviations from the spec

None in the code. The two rulings of 2027-01-01 aren't in the spec on this branch. I built to them, and changed nothing in the spec.

## Decisions and assumptions

* **The recording needed a command of its own.** `record_changed_cites.py` fills a few named cards at 1.1.0, and the harness's `--rule credentials` asks for a rise, where the spec asks only that nothing falls.
* **Each set passes the rule by itself,** since their scores are never added together.
* **The web's line replays and asks nothing,** as `v1-e42-t10` left it. Two cards have no recorded answer there, the same two as when 1.1.0 scored 0.538, so the figures compare like with like.
* **A credential from a hidden tag** is offered only when the page shows the author no institution. Its `raw` names the region, as for the page's own hidden data today. One from a linked page names that page's address.
* **16 held-out snapshots were left out** and 272 sources read. The earlier reports left out 14, before the store grew.

## Questions for the PM

1. **May one line of the rule be read by the coach?** No score says that a card gained another person's credentials. The command writes the cards that differ to a file on the Mac, held-out ones marked.
   I recommend that the coach reads it and sends back only the case ids and yes or no.
2. **Is $0.30 right as the cap?** The spec estimated $0.17. The recorded answers' sizes, priced again over 49 calls, come to $0.19. I recommend $0.30, which leaves room for a few repairs more.
3. **May an article whose only role is inside a book's title open the author's linked page?** The title used to count as a role, so the page wasn't asked for. Now it can be, on the command line alone. It is the same page
   the tool opens for any author without a role, and no stored source does it, but condition 4 can be read more strictly. I recommend leaving it.

## Operator follow-ups

**The recording. Wait for the PM's word on this block.** Run it in a new terminal window, on any day but a Wednesday. It takes about 5 minutes (estimated), costs about $0.19 (estimated), and stops at $0.30.

```zsh
if ! cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t103-credentials-on-web-pages-are-read; then
  echo "STOP: the worktree is not there; no call was made"
elif env | grep -q '^DEBATE_'; then
  echo "STOP: a DEBATE_ variable is set in this window; open a new one"
elif ! git diff --quiet HEAD; then
  echo "STOP: a committed file has changed, so the rule or the prompt may not be the one the PM read; no call was made"
elif ! aws sso login --sso-session debate; then
  echo "STOP: the AWS sign-in failed; no call was made"
else
  uv run --frozen python -m tests.evals.cites.record_new_version 1.2.0 --max-cost 0.30 || [ $? -eq 3 ] || echo "STOP: the command broke off; send back everything it printed"
fi
```

* **Success** is a last line that begins `SUCCESS:`, with the calls, the cost and "the counted lines pass". It names a file of the cards whose credentials changed, to be read on this Mac and not pasted.
* **`MISS:`** is a result too. It names the lines that failed. Don't run it again: dev and prod stay on 1.1.0.
* **`STOP:`** means send back that line. A Wednesday in Chicago, a changed file, or another starting figure stops it before any call.
* **A stop half way leaves** the answers recorded so far in `~/.debate-intelligence`, no report of 1.2.0 if it stopped while asking, and nothing changed on dev or prod. The same block then asks only the cards still without an
  answer. Its cap is then $0.30 more.

Rehearsed with the network off, on copies of the recorded answers and with a stand-in for the model: a whole run (49 calls, `SUCCESS`), and one broken off after 20 answers and then finished by the same command.

## Follow-up work

* After the recording: its result in `docs/data/cite-accuracy.md`, the two new reports in `tests/evals/baselines/cites`, and dev's setting if it passes.
* I suggest no task for the shapes left out.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
