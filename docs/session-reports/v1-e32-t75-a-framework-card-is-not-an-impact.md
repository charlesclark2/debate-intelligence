# Session report: v1-e32-t75-a-framework-card-is-not-an-impact

| | |
|---|---|
| Task | `v1-e32-t75-a-framework-card-is-not-an-impact` — A framework card is not ranked as an impact, and the impact blocks stop repeating themselves |
| Spec | [`plan_specs/v1/e32-argument-landscape/t75-a-framework-card-is-not-an-impact.yaml`](../../plan_specs/v1/e32-argument-landscape/t75-a-framework-card-is-not-an-impact.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t75-a-framework-card-is-not-an-impact` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

A framework card, such as the made-up "Extinction outweighs: future people count too", is no longer ranked as an
impact. It prints in its own row, `Framework`, last in the impact table, and stays in the position, its team count
and `top_cards.csv`. A rank is no longer named by its own tag, and the roles with no card are one line.

* **The PM ruled on 2027-01-01**, and the coach approved the example on 2026-12-31. [The rulings](#the-rulings-2027-01-01)
  are below the counts.
* **Policy through 2026-10-27:** 92 impact rows before and after, and 4 changed, in two advantages. That is what the
  proposal predicted.
* **LD through 2026-12-29:** 14 rows, then 13, with 3 changed, all in one advantage (the PM's count).
* **The report gets a little shorter, not a lot.** Policy's `report.md` is 862 bytes smaller (57,453 to 56,591). Its
  DA part shrinks by 1,274, but its advantage part grows by 140, because 9 Framework rows are new there.
* Reports already published stay as they are.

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

## The rulings, 2027-01-01

**The LD count, run by the coach** with this task's script on hsld26 through 2026-12-29 (military AI, taxonomy 1.0.0):

| What | Count |
|---|---|
| Tags the words find | 3, on 17 cards, read by 6 teams. The PM read all three: each is a framework tag |
| Of those cards, impact cards today | 9 |
| Of those cards, under an Impact heading | 0 |
| Tags that could be either | 3, on 10 cards, none an impact card today |

The PM's answers to [the seven questions](#questions-for-the-pm):

1. **The words:** yes, as proposed, anywhere in the tag, for both events.
2. **"Warming outweighs" and the others:** they stay impact cards.
3. **A team's own Impact heading wins** over the words.
4. **One Framework row,** last in the impact table, with the card the most teams read.
5. **The card above still names a rank,** with its mark. The coach approved the example in section 7 on 2026-12-31,
   this included.
6. **When every role is empty,** the one line stands alone with no table.
7. **The LD block** is not needed: the PM ran the count on a copy that was already on the Mac.

## What changed in the reports

### The impact rows

| | Policy, 2026-10-27 | LD, 2026-12-29 |
|---|---|---|
| Rows, before and after | 92, 92 | 14, 13 |
| Rows changed | 4: 3 in one advantage and 1 in another | 3, all in one advantage |
| Advantage documents with no labelled impact | 765, then 795 of 1,219 | 63, then 72 |
| DA documents with no labelled impact | 384 of 683, no change | 31, no change |
| Ranks named by their own tag | 63, then 0 | 14, then 0 |
| Ranks named by the card above | 2, then 41 | 0, then 13 |
| Ranks named by nothing, so left out | 1, then 25 | 0, then 0 |
| "What each impact runs through" blocks | 33, then 31 | 8, then 8 |
| Empty rows in the link-chain tables | 83, then 0 | 65, then 0 |
| Positions with every role empty | 3 | 6 |
| Framework rows | 12: 9 advantages and 3 DAs | not counted |

LD's figures are the PM's. Policy's are from the new code and the code at `e4cd033`, run side by side, read-only, over
the same inputs. The position counts and `top_cards.csv` are identical in both runs, so no framework card left a
position or its team count. None of the 12 rows has a withheld tag. `debate.sqlite3` has the same SHA-256 as before,
and no file in the data directory changed.

### The size of each part, in bytes of `report.md`

| Part | Policy advantages | Policy DAs | LD, both kinds (after is estimated) |
|---|---|---|---|
| The counts at the top | 700, then 672 | 647, then 618 | 1,320, then about 1,260 |
| Position names and impact tables | 6,896, then 8,403 | 8,293, then 8,550 | 2,202, then about 2,500 |
| What each impact runs through | 3,645, then 3,572 | 4,209, then 3,341 | 1,129, then about 1,400 |
| Link chains | 7,185, then 5,919 | 7,878, then 7,244 | 4,247, then about 2,340 |
| The whole part | 18,426, then 18,566 | 21,027, then 19,753 | 8,898, then about 7,500 |

* **LD's "before" is measured** on the published report of 2026-12-22. **Its "after" is estimated.** The link chains
  are that report's own, with the empty rows made one line. The runs-through figure takes 13 ranks at Policy's 88
  bytes a line, and the tables assume 3 Framework rows.
* **LD's runs-through part grows a little,** because a card above has a longer tag than the impact it replaces.
* Policy's `report.md` also gains 272 bytes in "How to read the numbers", for the new sentences.

## The proposal

As sent on 2026-12-31, and built as written here except where a ruling or a note says otherwise.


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
| [2] Extinction outweighs---future people count too | Framework (added by the PM) |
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
* **Policy's rank 1 has a withheld tag.** Its Framework row was expected to have an empty tag too. Built, it shows a
  tag: the row counts every framework copy, and their commonest tag is another one.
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

All seven were ruled on 2027-01-01: [the rulings](#the-rulings-2027-01-01).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-framework-card-is-not-an-impact` | Done | The criterion's command passes; see below |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the counts and the proposed words are sent to the PM and ruled on | PASS | Both events counted; ruled on 2027-01-01 |
| ac2: the Framework row | PASS | `pytest .../test_framework_cards.py` → 24 passed. 13 of them failed first |
| ac3: no repeated rank, and the empty roles on one line | PASS | The six changed goldens and the new one, written before the code, failed first and now pass |
| ac4: the rows changed and each part's size, for both events | PASS | [What changed in the reports](#what-changed-in-the-reports). LD's "after" sizes are estimated, as the PM asked |
| Node: `pytest packages/debate_core/tests -k "landscape and (impact or chain or render)"` | PASS | 386 passed in 49 s, with `-n 4` |

**The red run.** The goldens were committed first (`2206086`), then the tests with a rule that finds nothing
(`4e5bb2f`): 49 failed and 442 passed, 46 at an assertion and 3 on the old five-source order. The seventh new test,
that a framework card stays in the position, passed from the start, because nothing had moved it. It fails when the
code drops framework cards from the position.

**Planted breaks.** Eight, each in a scratch copy, and each caught by the new file: the heading not winning, a
framework card as the card above, a framework tag as an impact, framework cards dropped from the position, the
leading number not skipped, two Framework rows, the one line missing from the scan's fixed lines, and a withheld
framework tag not counted.

## Files changed

- `packages/debate_core/src/debate_core/arguments/landscape/`: `impacts.py` (the words), `link_chains.py` (no role, and
  a tag names no rank), `render.py` (the row, the shorter block, the one line, "How to read").
- `packages/debate_core/src/debate_core/domain/landscape_report.py`: the report's framework cards, and no `TAG` source.
- `packages/debate_core/src/debate_core/application/landscape_report.py`: picks each position's framework card.
- `docs/guides/landscape-taxonomy.md`: "Scenarios and link chains".
- `tests/fixtures/landscape/`: the new `framework_cards/`, the golden report, five variants and their READMEs.
- `packages/debate_api/tests/fixtures/landscape_pages_golden/`: three pages. The site's code did not change.
- Tests: the new `test_framework_cards.py`, and the files that pinned the tag as a source.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 7 functions, 24 cases | 5 functions and 2 cases, all pinning the tag as a source | about 6 on one process, and 23 when the Mac was busiest |

**Checks**

| Check | Result |
|---|---|
| Changed files' tests | 597 passed |
| Affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 8,691 passed in 351 s, then 97 slow tests passed in 113 s |
| Left to the pull request's CI | 40 files, 510 tests: `tests/smoke/` and the CLI's `bucket_mode/`. I changed none of them |
| `uv run pyright` | 0 errors |
| `ruff check` and `ruff format --check` | OK |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py` | OK |
| `scripts/check_links.py` and `scripts/check_command_blocks.py --base origin/dev` | OK |
| `uv run scripts/validate_specs.py` | OK |

## Deviations from the spec

None. The newest snapshots the spec asks for are not in the Mac's store, so Policy's full count is on 2026-10-27, as
the PM's brief allows.

## Decisions and assumptions

- **"Come first" and "go first" count too.** The proposal lists `comes first` and `goes first`. The script both counts
  used also took the plural, so the rule does.
- **A harms heading over an advantage's card wins as an Impact heading does.** Since `v1-e32-t29` it labels the
  advantage's impact.
- **"Link chain:" goes with the table.** Where the one line stands alone, no heading line is left above nothing.
- **A framework card just above an impact names nothing.** The rule does not look further up for another card.
- **A framework card fills no role,** so a document with only framework cards counts as one with no role label: 688
  to 715 of Policy's advantage documents.
- **The script stays outside the repository.** It applies the proposed words, and no code of the rule may land before
  the ruling. It is used once.
- **The script leaves out more tags than the report does:** also any that looks like it names an author.

## Operator follow-ups

None. The LD block that stood here was removed: the PM ran the count on a copy that was already on the Mac, so no copy
needs restoring.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. It changes how the next landscape reports are written. Reports already published stay as they are.

- **Read:** the code at 98cbc24, the guide and the new golden, against the rulings of 2027-01-01. Framework cards leave the impact rows, the chain and `impact_cards.csv`, and stay in the position's counts. No fault found.
- **Tests:** joined with dev at ecd3deea, 3,910 passed: every landscape test outside `tests/smoke` and `bucket_mode`, `tests/docs` and `tests/specs`.
- **Planted faults:** 8. Seven were caught. One was not: no test fails if a card with framework words under a team's own Impact heading gets a Framework row as well as its impact row. The code is right today. A later change to these rows adds the test.
- **Not repeated:** the Policy counts of ac4, whose data is on the coach's Mac. The LD sizes stay marked as estimates.
- **Left to CI, which must be green before the merge:** `tests/smoke` and the `bucket_mode` tests.
- **Choice 1, "come first" and "go first" count too: yes.** Both counts were made that way.
- **Choice 2, a Harms heading wins as an Impact heading does: yes.** It already labels an advantage's impact.
- **Choice 3, no "Link chain:" heading over the one line: yes.**
- **When the coach sees it:** in reports written by a tool that holds this task. The weekly cloud run needs a new image for that.
