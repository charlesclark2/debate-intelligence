# Session report: v1-e32-t67-ld-landscape-report-on-military-ai

| | |
|---|---|
| Task | `v1-e32-t67-ld-landscape-report-on-military-ai` — The LD landscape report can be made on the military AI topic, from the week of its first tournaments |
| Spec | [`plan_specs/v1/e32-argument-landscape/t67-ld-landscape-report-on-military-ai.yaml`](../../plan_specs/v1/e32-argument-landscape/t67-ld-landscape-report-on-military-ai.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t67-ld-landscape-report-on-military-ai` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The LD landscape report can now be made on military AI from hsld26's 2026-12-22 snapshot. The dates, the
three early tournaments and the taxonomy 1.0.0 are in force as ruled on 2026-12-26. A tournament entry can
now set apart its files on the earlier topic, and the report counts them in one "Other topic" line. Kant is
generic.yaml's `kantian-ethics`, with the draft's four headings added; Policy's counts cannot move.

ac1 to ac4 are done. ac5 is the operator's, after the merge: the blocks are under
[Operator follow-ups](#operator-follow-ups). No model was called, nothing was published and no AWS call was
made. **Look first at question 1** under [Questions for the PM](#questions-for-the-pm): the report sorts files
by `topics.yaml`'s `check_words`, which are fewer words than the PM's counting script used.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `ld-landscape-report-on-military-ai` | Built; the publish is the operator's | `tests/config` passes: 138 tests |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | `pytest tests/config/test_landscape_topic_map.py`, rewritten for the ruled dates, against the old configuration → 5 failed, 43 passed. The 5 are the new dates and entries; the 43 include every snapshot through 2026-12-21. With the new configuration all pass |
| ac2 | PASS | 9 new synthetic tests (counting each parameter). With the rule switched off, 7 fail at their assertions; the other 2 say what an entry without the key does. Seven further breaks of the code were each caught. Without the key, 40 bundle files from five synthetic reports are byte for byte what the code before this task writes |
| ac3 | PASS | The counts and the ruling are [below](#the-per-entry-counts-and-the-pms-ruling-on-collegeprep), committed in `3771061`, before the commit that sets `taxonomy_version` |
| ac4 | PASS | 1.0.0 has 49 active positions, 51 with generic.yaml's two for LD; `pytest tests/config` → 138 passed. The coach's review is [below](#the-coachs-review) |
| ac5 | NOT RUN | The operator's, after the merge: the older-report check, the dry run, the PM's reading, the publish, and 2026-12-29 again on Thursday 2026-12-31 |
| node: `uv run pytest tests/config` | PASS | 138 passed |

**Checks before this report**

| Check | Result |
|---|---|
| `ruff check .` and `ruff format --check .` | Clean; 2,634 files |
| `pyright`, whole project | 0 errors |
| `lint-imports`; `check_thin_handlers.py` | 24 contracts kept; 86 handlers within 25 statements |
| `validate_specs.py`; `docs_index.py --check-descriptions` | OK, 749 tasks; 92 documents described |
| `check_links.py`; `check_command_blocks.py --base origin/dev` | 4,939 links OK; 895 shell blocks OK |
| The older-report block, as the runbook writes it, in zsh with a stand-in `aws` | 8 cases, each ending as it should; not run against the bucket |
| Affected set, `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 485 files: 13,290 passed, 1 failed in 358 s; slow tests 42 passed. The failure is fixed, below; the set was not run a second time |
| After the fix: every test file that names the landscape taxonomies, by name | 11 files and `tests/config`: 979 passed |
| Left to the pull request's CI | `tests/smoke` and the CLI's `bucket_mode` tests |

## The coach's review

The coach reviewed the position list on **2026-12-26** and approved it. Of the 51 drafted positions, 49 were
kept, 1 was changed (the Marx K is now the Cap K) and 1 was dropped (the moral statements K). That is 50
approved positions. Kant, one of them, is counted under generic.yaml's `kantian-ethics` by the PM's ruling, so
the topic's own file has 49. The draft's "other topic" entry was never a position and is not in the
repository.

## The per-entry counts, and the PM's ruling on `collegeprep`

Written and committed before `topics.yaml` gives military AI a `taxonomy_version`. The PM counted these
on 2026-12-26 from the operator's Mac, over hsld26's 2026-12-22 snapshot, and gave them to this session,
which did not count again. Each file is sorted by the topic words its tags and headings hold:

| Entry spelling | Files | Military AI only | Both topics | De-extinction only | Neither |
|---|---|---|---|---|---|
| `blake` | 229 | 171 | 5 | 0 | 53 |
| `johnedie` | 250 | 184 | 1 | 0 | 65 |
| `collegeprep` | 408 | 333 | 1 | 6 | 68 |
| `strake` | 188 | 104 | 2 | 1 | 81 |

`blake` and `johnedie` can count the same file, so the rows are not added up. The PM gave no separate
"not parsed" figure.

**The PM's ruling of 2026-12-26: `collegeprep` stays.** 6 of its 408 files (1.5%) are on the other topic,
far under the 1 in 10 the spec sets.

## Files changed

* **`config/landscape/`**: `topics.yaml` has the dates, the three entries and both version moves; the new
  taxonomy; generic.yaml 1.3.0 with the Kant headings; de-extinction 1.1.0, which that edit requires.
* **`packages/debate_core`**: the entry's key, its checks and the counts (`domain/landscape.py`), the sorting
  (`application/landscape_seeding.py`, which every report reads its files through), and the line
  (`arguments/landscape/render.py`). The other files pass the counts along.
* **`packages/debate_cli`**: `landscape report --json` gives `other_topic_files`.
* **`tests/config`**, and the two packages' tests.
* **`docs/guides/landscape-taxonomy.md`** and **`docs/runbooks/landscape-report-from-the-cloud-run.md`**: the
  key, running from the checkout until a newer build is installed, and saving a report before replacing it.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 11 (15 cases): 5 in `tests/config`, 6 in the packages | 5 (7 cases), which pinned the old dates, the Blake entry and "no taxonomy" | About 3 |

## Deviations from the spec

* **The coach's review was written here after `taxonomy_version` was set.** The spec as the PM amended it on
  `dev` during this session asks for the counts, the ruling and the review in this report first. The counts and
  the ruling were (`3771061`). The review itself came first, but its section here was written two commits after
  the taxonomy. All of it is on one unmerged branch, so nothing could be published in between.
* **The draft's "other topic" entry was never committed,** so no commit deletes it. The code is the commit
  before the taxonomy, and the entry is in neither.
* **The landscape report does not say that it has no breakdown of kritikal affs.** This topic has no
  kritikal-aff file, so that section is left out, as it is for de-extinction. The amended spec says the report
  "says so": question 3.

## Decisions and assumptions

* **Kant (ruling 5).** Both checks passed. None of the four headings is an alias in generic.yaml, in
  de-extinction's file or in Policy's. `kantian-ethics` names LD only, and Policy's merged taxonomy has the
  same digest before and after.
* **A whole file is set apart.** If a file was also disclosed from another tournament, none of it is counted.
* **The report names no early tournament.** All three public names are their host schools', and the spec says no
  line names one. So "Part of a week" and the trends' partial base say "its 3 early tournaments". Florida Blue
  Key's lines are unchanged.
* **A file set apart is not in "this report reads N of the snapshot's M disclosures".**
* **The saved copy goes to `~/.debate-research/dev/reports/landscape/hsld26/2026-12-21/`.** A removal and the
  annual purge both stop on a landscape directory that is not a date or on a file they do not know, so a
  directory named "saved" would block them. The caselist has no snapshot of that date. On a stand-in copy, the
  removal's own selection and the purge's own block both picked exactly its three files that name schools.
* **The utilitarianism position's id is `ld-util`, not the draft's `util`.** The affected set found that the
  search configuration has a `util` argument the coach reviewed, and an argument sharing a position's id must
  say so there. That file is outside this task. The draft already gives `ld-` to ids another file uses
  (`ld-cap-k`, `ld-security-k`). The label, side, description and aliases are as the coach approved them.
* **The aliases.** Every alias is a heading at least two teams used in the PM's candidates file, or one the
  coach's approval covers. Nothing else from that file is in the repository.

## Operator follow-ups

These run **after the merge**, from the checkout on `dev`, for hsld26, with `--model-mode none` and no
spending. **Never on a Wednesday.** They are
[the runbook's](../runbooks/landscape-report-from-the-cloud-run.md) blocks with `uv run` from the checkout,
in the order the spec sets. Before Wednesday 2026-12-30 they report 2026-12-22; from Thursday 2026-12-31,
2026-12-29. The PM reads block 6 before block 7 runs.

**1. Start: the checkout on `dev`, up to date**

**Operator command** (expected runtime ~1 to 3 min, most of it the sync)
Where: your Mac, in a new terminal window, kept for every block below
```bash
CASELIST=hsld26
COPY="$HOME/.debate-research/landscape-copy-${CASELIST}"
CFG="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence/config/landscape"
cd "$CFG/../.." && git rev-parse --abbrev-ref HEAD && git pull --ff-only && uv sync --all-packages && grep -c earlier_topic_files_set_apart: config/landscape/topics.yaml; date +%A; df -g "$HOME" | awk 'NR == 2 { print $4 " GB free" }'
```
Success looks like `dev`, a pull that ends up to date, a count of `3`, a day that is not Wednesday, and
15 GB free or more. A branch other than `dev`, or a count of `0`, means stop: the merge is not in this
checkout.

**2. Is there an older report of 2026-12-22, and its saved copy**

**Operator command** (expected runtime under a minute; reads the bucket, writes only the saved copy)
Where: your Mac, in the same window
```bash
OLD_WEEK=2026-12-22
SAVED="$HOME/.debate-research/dev/reports/landscape/${CASELIST}/2026-12-21"
BUCKET=debate-dev-evidence-a7508de8
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif [ -z "$CASELIST" ]; then echo "STOP: set CASELIST"; elif [ -e "$SAVED" ]; then echo "STOP: ${SAVED} exists already"; elif ! aws sso login --profile debate-dev-evidence; then echo "STOP: the sign-in failed"; elif ! FOUND=$(aws s3api list-objects-v2 --no-cli-pager --profile debate-dev-evidence --bucket "$BUCKET" --prefix "reports/landscape/${CASELIST}/${OLD_WEEK}/" --query 'length(Contents || `[]`)' --output text); then echo "STOP: the bucket could not be listed"; elif [ "$FOUND" = 0 ]; then echo "NO OLDER REPORT of ${OLD_WEEK}: nothing to save"; elif mkdir -p "$SAVED" && aws s3 cp --recursive --only-show-errors --profile debate-dev-evidence "s3://${BUCKET}/reports/landscape/${CASELIST}/${OLD_WEEK}/" "$SAVED/"; then echo "SAVED $(find "$SAVED" -type f | wc -l | tr -d ' ') of ${FOUND} file(s)"; grep -E '^\| (Topic|Taxonomy version|Snapshot) \|' "$SAVED/report.md"; else echo "STOP: the copy failed; delete ${SAVED} and run this again"; fi
```
Success is `NO OLDER REPORT`, or `SAVED 8 of 8 file(s)` (the two numbers equal) and the old report's
snapshot, topic and taxonomy version. Send the PM the lines. On any `STOP`, or two different numbers, do
not publish.

**3. Restore a copy of the cloud run's state**

**Operator command** (expected runtime ~3 to 10 min, as the runbook gives for hspolicy26; hsld26's own time is not recorded)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -fl 'debate-research( --json)? caselist pull'; then echo "STOP: a caselist pull is running (above)"; elif [ -e "$COPY" ]; then echo "STOP: ${COPY} exists already"; else aws sso login --profile debate-dev-evidence && cd "$CFG/../.." && caffeinate -i env DEBATE_ENV=dev uv run debate-research --json caselist restore-run-state --into "$COPY" --caselist "$CASELIST" --with-sources > /tmp/landscape-restore.json; echo "exit $?"; grep -oE '"(manifests|parsed_version|parsed_objects|named|fetched|fetched_bytes|suppressed)": ("[^"]*"|[0-9]+)|"code": "[A-Z_]+"' /tmp/landscape-restore.json; fi
```
Success looks like `exit 0`, `"parsed_version": "2026.11.03-docx-9"`, and `"fetched"` equal to `"named"`
less `"suppressed"`. The runbook's step 1 says what each stop means.

**4. What the copy still needs parsed**

**Operator command** (expected runtime under a minute)
Where: your Mac, in the same window
```bash
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; else cd "$CFG/../.." && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist "$CASELIST" --dry-run > /tmp/landscape-parse-dry-run.json; echo "exit $?"; grep -oE '"(version|parser_version|sources|skipped|suppressed|to_parse)": ("[^"]*"|[0-9]+)|"code": "[A-Z_]+"' /tmp/landscape-parse-dry-run.json; fi
```
Success looks like `exit 0`, `"parser_version": "2026.11.03-docx-9"` and `"sources"` above zero. If
`"to_parse"` is `0`, skip block 5.

**5. Parse it, only if `to_parse` is above 0**

**Operator command** (expected runtime ~10 min if the copy holds nothing parsed (6,889 sources took about 518 s on 2026-11-05), much less otherwise)
Where: your Mac, in the same window
```bash
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; else cd "$CFG/../.." && caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist "$CASELIST" > /tmp/landscape-parse.json; echo "exit $?"; grep -oE '"(version|attempted|parsed|cards|failure_rate|threshold_exceeded|elapsed_seconds)": ("[^"]*"|[0-9.]+|true|false)|"code": "[A-Z_]+"' /tmp/landscape-parse.json; fi
```
Success looks like `exit 0`, `"parsed"` and `"cards"` above zero, and `"threshold_exceeded": false`.

**6. The dry run, which publishes nothing**

**Operator command** (expected runtime ~5 to 12 min the first time)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$CFG/../.." && caffeinate -i env DEBATE_ENV=dev uv run debate-research --json landscape report --caselist "$CASELIST" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --publish --dry-run > /tmp/landscape-dry-run.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; c = d.get("counts") or {}; m = (d.get("classification") or {}).get("model") or {}; s = d.get("scan") or {}; print("code", (e.get("error") or {}).get("code")); print("snapshot", d.get("snapshot"), "parsed_version", d.get("parsed_version"), "stale", (d.get("staleness") or {}).get("stale")); print("sources", c.get("sources"), "cards", c.get("cards"), "counted", c.get("cards_counted"), "positions", c.get("positions")); print("would_ask", m.get("would_ask"), "held_back", m.get("held_back"), "model_calls", d.get("model_calls")); print("scan_hits", len(s.get("hits") or []), "not_yet_accepted", s.get("not_yet_accepted"), "digest", s.get("digest")); print("scan_exempted_lines", sum(one.get("lines") or 0 for one in s.get("exempted") or [])); print("planned", [one["action"] for one in (d.get("publish") or {}).get("planned") or []]); t = d.get("text_caches") or {}; print("text_caches_read", [(t.get(k) or {}).get("read") for k in ("plan_texts", "analytic_texts")]); print("topic", d.get("topic_id"), d.get("taxonomy_version"), "other_topic_files", d.get("other_topic_files")); p = d.get("pages") or {}; print("pages_checked", p.get("checked"), "pages_over_budget", len(p.get("over_budget") or []), "largest_page", (p.get("largest") or {}).get("kind"), (p.get("largest") or {}).get("bytes"), "largest_position_page", (p.get("largest_position") or {}).get("bytes"), "budget", p.get("budget"))' /tmp/landscape-dry-run.json; fi
```
Success looks like `exit 0`, `code None`, `snapshot 2026-12-22` (or `2026-12-29` from Thursday),
`topic ld-2027-jan-feb-military-ai 1.0.0`, `other_topic_files` with its counts, `stale False`,
`would_ask 0`, `model_calls 0`, `not_yet_accepted 0` and `pages_over_budget 0`. **Send the PM these lines
and stop.** They hold counts only.

**7. Publish, only after the PM has read block 6 and block 2**

**Operator command** (expected runtime a few minutes)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$CFG/../.." && caffeinate -i env DEBATE_ENV=dev uv run debate-research --json landscape report --caselist "$CASELIST" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --publish > /tmp/landscape-publish.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; p = d.get("publish") or {}; print("code", (e.get("error") or {}).get("code"), "cause", ((e.get("error") or {}).get("details") or {}).get("cause_code"), "retry_after", ((e.get("error") or {}).get("details") or {}).get("retry_after_seconds")); print("snapshot", d.get("snapshot"), "model_calls", d.get("model_calls"), "cards", (d.get("counts") or {}).get("cards")); print("uploaded", len(p.get("uploaded") or []), "unchanged", len(p.get("unchanged") or []), "refused", p.get("refused")); g = d.get("pages") or {}; print("pages_over_budget", len(g.get("over_budget") or []), "largest_page", (g.get("largest") or {}).get("kind"), (g.get("largest") or {}).get("bytes"), "largest_position_page", (g.get("largest_position") or {}).get("bytes"))' /tmp/landscape-publish.json; fi
```
Success looks like `exit 0`, `code None`, the dry run's `snapshot` and `cards`, `model_calls 0`, and
`uploaded` plus `unchanged` equal to 8. If block 6 showed `not_yet_accepted` above zero, use the runbook's
step 3 and its publish block with `DIGEST`, with the same two changes, instead.

**8. After the publish.** Delete the copy with the runbook's
[step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy), as written, in the same
window. It leaves the saved report alone. Then record the released ids, in a worktree up to date with `dev`,
and commit the file in the next PM batch:

**Operator command** (expected runtime a few seconds)
Where: a worktree up to date with `dev`, at its root
```bash
uv run python scripts/release_landscape_taxonomy.py --topic ld-2027-jan-feb-military-ai --version 1.0.0
```
Success looks like `Released ld-2027-jan-feb-military-ai 1.0.0: 51 position ids written to ...`.

**9. Thursday 2026-12-31.** The run of 2026-12-30 counts 2026-12-29 as de-extinction with today's image, and
may publish that. Run blocks 1 and 3 to 7 again: the hand report of 2026-12-29 writes over it and needs no
copy kept (the PM's ruling of 2026-12-26). Skip block 2, whose saved copy exists by then.

## Questions for the PM

1. **Should `check_words` match the words the PM counted with?** The spec sorts by `topics.yaml`'s
   `check_words`: `de-extinct` against `artificial intel`, `military` and `autonomous weapon`. The PM's script
   looked for more on both sides, such as `mammoth` and `jurassic`, or `drone` and `ukraine`. So the dry run's
   set-apart count can differ from the 7 in the table. A mammoth file that never says "de-extinct" stays on
   military AI. A file that says "de-extinct" and "drone" but none of the three military AI words is set apart.
   **Recommendation: publish with today's words, unless the dry run's `set_apart` is above about 15.** At 7 of
   roughly 1,000 files the difference is small, and changing the words also changes the late-disclosure check.
2. **Is it right that the report names none of the three tournaments?** **Recommendation: yes.** It follows the
   spec's words, and the bundle scan would otherwise be likely to stop the publish on a school's name.
3. **Should the landscape report itself say it has no breakdown of kritikal affs?** It leaves the section out
   without a word. A line would also appear on every other topic with no such file, which ac2's "byte for byte"
   rules out for an entry without the key. **Recommendation: publish without it, tell the coach in the message
   that hands the report over, and file the line as a small task.**

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Reviewed at `0805040`. Accepted as a partial: ac1 to ac4 hold, and ac5 is the operator's after the merge. The task stays InProgress until then.

* **Dates.** De-extinction ends 2026-12-21 and military AI's range starts 2026-12-29. The snapshot of 2026-12-22 is on military AI only through the three early tournaments.
* **Policy does not move.** `kantian-ethics` is the only entry of `generic.yaml` that changed, and it names LD only. **De-extinction's old reports stay as they are, but one made again would count more cards under Kant,** which is why it moves to 1.1.0.
* **Files set apart** are sorted only for an entry that has the key. Without it the report's text is unchanged.
* **The taxonomy** has 49 positions, 51 with the two shared LD ones, and no heading belongs to two of them.
* **Names.** The change holds the three tournaments' public names and one spelling, which the topic map needs. No student, team code or account detail is in it. The report names no tournament.
* **Checked by me:** the branch merges cleanly with dev at `ddb69bf`, and 3,332 related tests pass on the merged copy. The per-entry counts come from the operator's Mac and I did not count them again.
* **Question 1:** publish with today's words, unless the dry run's `set_apart` is above 15. Then stop, and the PM rules on the words.
* **Question 2:** yes, the report names none of the three tournaments.
* **Question 3:** publish without the line on kritikal affs. The PM tells the coach when the report is handed over and files the line as a small task.
* **Deviation accepted:** the coach's review came before the taxonomy, and its section here was written after it, on an unmerged branch.
