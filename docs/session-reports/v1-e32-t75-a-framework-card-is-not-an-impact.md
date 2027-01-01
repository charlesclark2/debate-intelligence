# Session report: v1-e32-t75-a-framework-card-is-not-an-impact

| | |
|---|---|
| Task | `v1-e32-t75-a-framework-card-is-not-an-impact` — A framework card is not ranked as an impact, and the impact blocks stop repeating themselves |
| Spec | [`plan_specs/v1/e32-argument-landscape/t75-a-framework-card-is-not-an-impact.yaml`](../../plan_specs/v1/e32-argument-landscape/t75-a-framework-card-is-not-an-impact.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t75-a-framework-card-is-not-an-impact` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**First half only: the counts and a proposal. No rule is built, and the Goal stays `InProgress`** until the PM
rules on the words (ac1) and the second half is done.

* **Policy is counted in full** on hspolicy26 through 2026-10-27, the newest parsed week in the Mac's store:
  31,677 cards counted under 17 advantages and 20 DAs.
* **LD can't be counted from that store.** Its newest parsed hsld26 week is 2026-10-20, before military AI, and
  neither LD topic it holds has a DA or an advantage in a taxonomy. The published report of 2026-12-22 gives a
  floor, and [one operator block](#operator-follow-ups) gives the full count. It has not run.
* **The proposed words find 164 framework cards on Policy, and every tag I could show is a framework tag.** 38 of
  them are impact cards today. They fill 2 of 92 impact rows, one of them the top impact of an advantage.
* **A consequence to rule on:** with the tag gone, "What each impact runs through" is named mostly by the card
  above, where one was there but hidden behind the tag.

The real tags are in a private file outside the repository, for the PM. Examples here are made up.

## The counts

**What ran.** A read-only script, `count_framework_tags.py`, kept outside the repository. It reads manifests, the
parsed store and the suppression list, and counts with the report's own code at `8c3d846`. It used no bucket,
lock or model. `debate.sqlite3` has the same SHA-256 after as before, and no file in the data directory changed.
It took 74 s, and a second run gave the same figures. Affs are not assigned and texts are not read, as in
`v1-e32-t25`: neither touches these cards.

| Event | Source | What it can show |
|---|---|---|
| Policy | hspolicy26 through 2026-10-27, parsed `2026.10.27-docx-7`, taxonomy 1.5.1 | Every counted card |
| Policy | The published report of 2026-12-29 | The 101 impact rows; no other copies |
| LD | The published report of 2026-12-22 (military AI, taxonomy 1.0.0) | 14 impact rows and the 5 most-read cards of each position |

### Policy: the tags that speak of it

Distinct tags that speak of outweighing, moral uncertainty, future generations, util or what comes first:

| List | Tags | Cards | Impact cards today | Under an Impact heading |
|---|---|---|---|---|
| Framework by the proposed words | 36, read by 29 teams | 125 | 9 | 1 |
| Framework by the words, tag left out (a caselist word) | not listed | 39 | 29 | 0 |
| Could be either, such as "Warming outweighs" | 42 | 99 | 22 | 12 |
| A link, a turn or solvency, such as "Savings outweigh costs" | 60 | 202 | 3 | 3 |
| Framework by meaning, missed by the words | 20 | 67 | 2 | 2 |

The most teams on one framework tag is 8. I sorted the last three lists by reading each tag.

### LD: the floor

Two framework tags: one read by 4 teams, which is the coach's example and rank 1 of its advantage, and one read
by 2 teams under a DA, which is not an impact card. Two more could be either, read by 1 team each, neither an
impact card.

### What each impact runs through

| | Ranks | Named only by their own tag | Blocks | Blocks that hold nothing else |
|---|---|---|---|---|
| LD, 2026-12-22 | 14 | **14** | 8 | 8 |
| Policy, 2026-12-29 | 101 | **69** | 36 | 21 |
| Policy, 2026-10-27 | 92 | **63** | 33 | not counted |

Empty link-chain rows: 65 on LD's 15 positions, and 61 on Policy's 37 (both published reports). They take 2,512
and 2,383 bytes of `report.md`; the lines naming a rank by its tag take 865 and 4,223.

## The proposal

### 1. The words

Read as today's rule reads a tag: after one leading number or letter, as whole words, without case or punctuation.
A card is a framework card when its tag holds either of these, **anywhere in the tag**:

* **An ethics word:** `util`, `utilitarian`, `utilitarianism`, `consequentialism`, `consequentialist`,
  `deontology`, `deontological`, `moral uncertainty`, `longtermist`.
* **A comparing phrase, its words side by side:**
  * `extinction`, `existential risk(s)`, `existential threat(s)`, `x risk(s)` or `future generations`, followed by
    `outweigh(s)`, `first`, `comes first` or `goes first`;
  * `magnitude first` or `probability first`;
  * `every framework` or `any framework`.

**Why anywhere.** Only 14 of the 36 Policy tags open with the words. **Why not plain `outweighs`, `comes first` or
`future generations`:** 60 tags use them for a link, a turn or solvency.

| Made-up tag | Result |
|---|---|
| Extinction outweighs: future people count too | Framework |
| 2. Default to util in policy rounds | Framework |
| Even so, extinction comes first under any framework | Framework |
| Warming outweighs | Stays an impact card if it is one today |
| Outweighs on timeframe: the harbor floods by spring | Stays an impact card |
| Savings outweigh the cost of new ferries | Not an impact card today, and no change |

### 2. What moves, and what does not

| | Policy, 2026-10-27 | Policy, 2026-12-29 | LD, 2026-12-22 |
|---|---|---|---|
| Impact rows | 92 | 101 | 14 |
| Rows that are a framework card | 2 | at least 2 | 1 |
| The largest of them | 8 teams, rank 1 | 20 teams, rank 1 (the same card) | 4 teams, rank 1 |
| Rows that change, with the ones that move up | 4 | not counted | not counted |
| Advantage documents with no labelled impact | 765, then 795 | not counted | not counted |

* On Policy 2026-10-27, all 92 rows are still filled, and no DA row changes.
* "At least 2" because four other rows of that report have an empty tag, which I can't read there.
* **Policy's rank 1 has a withheld tag.** Its Framework row would show the teams and the cite with an empty tag,
  as its impact row does today.
* The "either" tags do not move. They mostly weigh the position's own impact against the other side's.
* The 20 missed tags do not move. Two are impact cards today, neither in a row. Words that caught them
  (`moral`, `ethical`, `consequences`) would also catch claims about costs and duties.

### 3. An Impact heading over a framework card

**Recommendation: the heading wins, for now.** On Policy, 1 of the 164 cards sits under a team's own Impact
heading, and it is in no impact row, so the counts don't support overriding the heading. The published LD report
doesn't say whether the coach's example sits under one. **If the LD count shows that it does, the words must win**,
or the fault stays. The block prints that column.

### 4. The Framework row

* **Where:** the last row of the position's impact table, under the ranks, with `Framework` in the Rank column. One
  row, the framework card the most teams read, ranked as impact cards are.
* **A position with a framework card and no impact card** keeps "no labelled impact card", then a table with that
  row alone.
* **Link chain:** a framework card fills no role, so Impact becomes the next impact card, or joins the empty roles.
  It also names no rank as the card above.
* **`impact_cards.csv`:** no framework card. `top_cards.csv` still lists it.
* **Counts:** it stays in the position, in its rounds and teams, and in the most-read cards.
* **Contents list:** no change. It lists `##` headings, and no heading is added.
* **The tub:** the report's Affirmative and Negative pages show the row from `report.md`, with no change to the
  site's code. Position pages show no impact cards, so they don't change. Reports already published stay as they are.
* **A withheld tag** is left empty and counted with the impact table's.

### 5. What each impact runs through

It prints only the ranks named by a scenario, an internal link, a link or the card above, and is left out when there
are none. The order is otherwise the same. This replaces `v1-e32-t25`'s rule that a tag may name a rank.

On Policy 2026-10-27, with both changes:

| Ranks named by | Today | Proposed |
|---|---|---|
| Scenario | 9 | 9 |
| Internal link | 4 | 4 |
| Link | 13 | 13 |
| Their own tag | 63 | 0 |
| The card above | 2 | 41 |
| Nothing, so not printed | 1 | 25 |
| Blocks printed | 33 | 31 |

So the block mostly stays, and its content changes. 37 of the 63 ranks named by their tag have a card above, which
the tag hid. The card above says where the impact sits, not what it does (`v1-e32-t14`), and the mark says so.

### 6. The empty roles

One line under the table: `No labelled card: uniqueness, link.` When every role is empty, the line stands alone with
no table. On Policy 2026-10-27 that is 1 advantage and 2 DAs.

### 7. A made-up example, for the coach

Before:

```text
**Harbor safety advantage**

| Rank | Teams | Tag | Cite | Scenario |
| 1 | 6 | Extinction outweighs: future people count too | Vale 24 | |
| 2 | 4 | Extinction. Port fires spread | Orrin 25 | |
| 3 | 2 | The impact is a trade collapse | Lund 25 | |

What each impact runs through:

* Rank 1: Extinction outweighs: future people count too (tag)
* Rank 2: Extinction. Port fires spread (tag)
* Rank 3: The impact is a trade collapse (tag)

Link chain:

| Role | Teams | Tag | Cite |
| Uniqueness | | no labelled card | |
| Link | | no labelled card | |
| Internal link | | no labelled card | |
| Impact | 6 | Extinction outweighs: future people count too | Vale 24 |
| Inherency | | no labelled card | |
| Solvency | 5 | The plan funds port inspectors | Reyes 25 |
```

After:

```text
**Harbor safety advantage**

| Rank | Teams | Tag | Cite | Scenario |
| 1 | 4 | Extinction. Port fires spread | Orrin 25 | |
| 2 | 2 | The impact is a trade collapse | Lund 25 | |
| Framework | 6 | Extinction outweighs: future people count too | Vale 24 | |

What each impact runs through:

* Rank 1: Old wiring makes port fires likely (card above)

Link chain:

| Role | Teams | Tag | Cite |
| Impact | 4 | Extinction. Port fires spread | Orrin 25 |
| Solvency | 5 | The plan funds port inspectors | Reyes 25 |

No labelled card: uniqueness, link, internal link, inherency.
```

### 8. The files to change

| File | Change |
|---|---|
| `arguments/landscape/impacts.py` | The words and `is_framework_card` |
| `arguments/landscape/link_chains.py` | A framework card has no role; a tag no longer names a rank |
| `domain/landscape_report.py` | The report's framework cards; `LeadInSource` loses `TAG` |
| `application/landscape_report.py` | Picks each position's framework card; it is never the card above |
| `arguments/landscape/render.py` | The row, the shorter block, the one line, the "How to read" bullets, the fixed lines the scan skips |
| `docs/guides/landscape-taxonomy.md` | "Scenarios and link chains" |

No change to the site's code, the CSV columns or the taxonomy. A position summary (`v1-e32-t70`) reads the chain, so
its input changes where a framework card was the Impact; this task runs no model.

**Goldens, by hand, before any code:**
* new: `tests/fixtures/landscape/framework_cards/` (`impact_sections.md`, `impact_cards.csv`, a README with the working);
* changed: `golden/report.md`, the `impact_sections.md` of the five variants there now, and the site's Affirmative
  and Negative report pages made from `golden/report.md`.

**Tests that fail first,** about 7 new:
1. the new golden's impact sections;
2. its `impact_cards.csv`;
3. a table of made-up tags: framework, either, neither;
4. an Impact heading over a framework tag, as ruled;
5. a framework card still counted in the position's teams and in `top_cards.csv`;
6. a framework card never names a rank as the card above;
7. a position with every role empty prints the line and no table.

The changed goldens cover the repeats. The tests that pin the tag as a source are deleted or changed: two in
`test_readable_impact_chains.py`, and one in `test_impacts.py` that calls a framework tag an impact card.

## Questions for the PM

1. **Are the words in section 1 approved, read anywhere in the tag?** Recommendation: yes. All 36 Policy tags and
   both LD tags they find are framework tags.
2. **Do tags such as "Warming outweighs", and those opening `outweighs`, `magnitude`, `timeframe` or `probability`,
   stay impact cards?** Recommendation: yes. They weigh the position's own impact. On Policy the "either" tags
   are 22 impact cards today, and 54 impact cards open with one of those four words.
3. **Do the words win over a team's own Impact heading?** Recommendation: no, unless the LD count shows the coach's
   example under one. Policy has 1 such card in 164.
4. **Is the Framework row the last row of the impact table, one row, the most-read card?** Recommendation: yes.
5. **Does the card above still name a rank?** It would name 41 of 92 on Policy instead of 2. Recommendation: yes, as
   the spec says. It is new information, and its mark says what it is. The coach should see this with the example.
6. **When every role is empty, does the one line replace the whole link-chain table?** Recommendation: yes.
7. **May the operator run the LD block?** Recommendation: yes, before you rule on questions 1 and 3. A restored copy
   from the prod publish of 2026-12-29 is also on the Mac. I did not read it, and the block makes and deletes its own,
   because the other copy belongs to that runbook.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-framework-card-is-not-an-impact` | Not started | Waits for the PM's ruling on the words |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the counts and the proposed words are sent to the PM and ruled on | NOT RUN | Policy counted and the proposal written. The LD count is the operator's, and the ruling is the PM's |
| ac2: the Framework row | NOT RUN | The rule is not built before the ruling |
| ac3: no repeated rank, and the empty roles on one line | NOT RUN | As ac2; the coach approves the example first |
| ac4: the rows changed and each part's size, for both events | NOT RUN | After the build |
| Node: `pytest packages/debate_core/tests -k "landscape and (impact or chain or render)"` | NOT RUN | No code changed |

## Files changed

- This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

**Checks.** Only this report changed, so no test suite ran, as the PM asked.

| Check | Result |
|---|---|
| `scripts/check_links.py` | OK |
| `scripts/check_command_blocks.py --base origin/dev` | OK, this report included |
| `uv run scripts/validate_specs.py` | OK, 933 files |

## Deviations from the spec

None. The newest snapshots the spec asks for are not in the Mac's store, so Policy's full count is on 2026-10-27, as
the PM's brief allows.

## Decisions and assumptions

- **The script stays outside the repository.** It applies the proposed words, and no code of the rule may land before
  the ruling. It is used once.
- **The script leaves out more tags than the report does:** also any that looks like it names an author.

## Operator follow-ups

**1. The LD count on military AI. Only after the PM has read this block.** It restores a copy of hsld26's state
without raw sources, counts, prints tags and counts only, and deletes the copy. The copy is deleted after a stop or
Ctrl-C too. It never deletes a copy it did not make, and it writes nothing to the bucket except the run lock that the
restore takes and gives back. It refuses a Wednesday.

I ran the block against stand-ins for the sign-in and the restore: a full run, a failed restore, a copy already
there, and Ctrl-C during the restore. Each ended as described.

**Operator command** (expected runtime 2 to 10 minutes for the restore, going by `v1-e32-t51`, then about a minute)
Where: your Mac, in a new terminal window
```bash
(
WT=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t75-a-framework-card-is-not-an-impact
COUNT=/Users/charlesclark/Documents/debate/pm-inbox/v1-e32-t75/count_framework_tags.py
SUM=68d9d27280ac4fb9675df77a38e9f49e1ddb0fd2296e6e5a745e6e06b89e7b6e
COPY="$HOME/.debate-research/landscape-copy-hsld26-t75"
OUT=/tmp/t75-restore.json
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; exit 1; fi
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; exit 1; fi
if pgrep -fl 'debate-research( --json)? caselist pull'; then echo "STOP: a caselist pull is running (above)"; exit 1; fi
if [ ! -x "$WT/.venv/bin/python" ]; then echo "STOP: no python in the worktree"; exit 1; fi
if [ "$(shasum -a 256 "$COUNT" | cut -d' ' -f1)" != "$SUM" ]; then echo "STOP: the count script is not the one the PM read"; exit 1; fi
if [ -e "$COPY" ]; then echo "STOP: ${COPY} exists already; nothing was deleted"; exit 1; fi
trap 'rm -rf "$COPY" "$OUT"; if [ -e "$COPY" ]; then echo "STOP: the copy is still at ${COPY}"; else echo "copy deleted"; fi' EXIT
trap 'exit 130' INT TERM HUP
aws sso login --profile debate-dev-evidence || { echo "STOP: the sign-in failed"; exit 1; }
cd "$HOME" || exit 1
caffeinate -i env DEBATE_ENV=dev debate-research --json caselist restore-run-state --into "$COPY" --caselist hsld26 > "$OUT"
CODE=$?
echo "restore exit $CODE"
grep -oE '"(manifests|parsed_version|parsed_objects|suppressed)": ("[^"]*"|[0-9]+)|"code": "[A-Z_]+"' "$OUT"
if [ "$CODE" != 0 ]; then echo "STOP: the restore failed"; exit 1; fi
"$WT/.venv/bin/python" -B "$COUNT" "$COPY" hsld26 "$WT/config/landscape"
echo "count exit $?"
)
```
Success looks like `restore exit 0`, a line naming hsld26 through 2026-12-29 and the topic
`ld-2027-jan-feb-military-ai`, the lists, `count exit 0` and `copy deleted`. Before you paste the output to the PM,
delete any line whose tag names a person or a school. On a `STOP`, paste that line. If the window or the Mac dies
before `copy deleted`, delete `landscape-copy-hsld26-t75` with
[the landscape runbook's step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy).

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
