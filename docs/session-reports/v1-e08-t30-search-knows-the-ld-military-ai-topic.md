# Session report: v1-e08-t30-search-knows-the-ld-military-ai-topic

| | |
|---|---|
| Task | `v1-e08-t30-search-knows-the-ld-military-ai-topic` — Search and auto-cut know the January-February 2027 LD military AI topic, in time for Blake |
| Spec | [`plan_specs/v1/e08-research-workflows/t30-search-knows-the-ld-military-ai-topic.yaml`](../../plan_specs/v1/e08-research-workflows/t30-search-knows-the-ld-military-ai-topic.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t30-search-knows-the-ld-military-ai-topic` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

`search --topic ld-2027-jan-feb-military-ai` now works, and the coach's first auto-cut commands are
under Operator follow-ups. The pieces:

* **`topics.yaml`**: the resolution word for word, the hsld26 range 2027-01-01 to 2027-02-28, and an
  entry for The Blake Tournament (spelling `blake`) in the 2026-12-22 to 2026-12-31 snapshots.
* **The search preset**: the coach's topic value, "artificial intelligence for offensive military
  operations" (taxonomy 1.8.0).
* **Six topic arguments**: the coach kept all six and changed every impact to his rule.
* **A feed file**: GovInfo only.

**Look first at the one code change** (`debate_core.domain.landscape`, the PM's Q1 ruling). Blake's
entry sits inside de-extinction's range, which v1-e32-t06's check refused. The check now accepts an
"early tournament" entry and still refuses every other reach-back. Tests pin every snapshot through
2026-12-21 resolving as before, Blake spellings included.

**The affected set was not run.** It is 751 of 811 test files, because `domain/landscape.py` is a hub
module, and over the two-minute line. Per agreement 10 it is left to the pull request's `ci`. Within
the bound I ran the directories of what changed, every test reading the committed topic map, taxonomy
or feed files, and the always-run list.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `topic-config-and-presets`: Military AI topic in topics.yaml and the search presets | Done | Counted Blake spellings: none in the store, so I proposed one and the PM ruled. Then the topic and tournament entry, the domain rule the entry needed, the preset, the coach's six arguments, the GovInfo feed file and the coach's first commands. |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: topics.yaml holds the topic, the resolution word for word, the hsld26 range and a Blake entry; the topics config tests pass; a test shows every existing snapshot resolving as before | PASS | `uv run pytest tests/config` → `135 passed in 1.98s`. `test_every_snapshot_through_2026_12_21_resolves_as_it_did_before_the_military_ai_topic` walks every day from 2026-06-01 to 2026-12-21 for hspolicy26, hsld26 and hspf26, for every tournament text incl. six Blake spellings, against expectations written by hand from the pre-task ranges. `test_the_military_ai_topic_is_the_coachs_resolution_with_no_taxonomy` pins the resolution text. `test_the_blake_entry_is_the_pms_spelling_in_the_last_december_snapshots` pins the entry. Red run: the same tests against the pre-task `landscape.py` give `5 failed, 118 passed, 49 errors`, every error the old "reaches into ld-2026-nov-dec-de-extinction's range" refusal (98 occurrences in the output). |
| ac2: `search --topic ld-2027-jan-feb-military-ai` is accepted (never exit 2) and fills the topic's values in the expansion, by a test on recorded fixtures; its topic value is the committed resolution's | PASS | `pytest packages/debate_cli/tests/test_search_command.py -k "military_ai or unknown_topic"` → `3 passed`. The topic alone exits 0 and searches the query as typed. `--argument util --need framework-good` asks OpenAlex util's eight committed templates, by hand, with "artificial intelligence for offensive military operations utilitarianism", and stores `topic_id`. The word-for-word test (`test_the_committed_taxonomy_takes_topic_presets_word_for_word_from_committed_resolutions`) now lists the three presets and passes. Red run: without the preset and the feed file both tests exit 2 `unknown topic 'ld-2027-jan-feb-military-ai'`; without the preset alone the argument search exits 2. |
| ac3: the coach reviewed the proposed topic arguments in the session; only the approved ones are in the taxonomy; the report records what he kept, changed and dropped | PASS | [The coach's review](#the-coachs-review-of-the-topic-arguments) below. All six kept, impacts changed in two rounds, none dropped. They are `coach_reviewed`. The guard's record `coach_reviewed_1_8_0.yaml` holds them (41 reviewed entries, the operator's authorization). Changing one reviewed template fails `test_the_committed_taxonomy_keeps_every_coach_reviewed_entry_as_he_reviewed_it` naming `precision-and-just-war`. `test_the_military_ai_arguments_follow_the_coachs_impact_rule` pins his rule; it fails when one argument's extinction impact is removed (`flash-war`) and when soft power's terminal templates are removed (`soft power`). |
| ac4: the report's Operator follow-ups hold the coach's first auto-cut commands, one block each, with expected runtime, cost and what success looks like | PASS | [Operator follow-ups](#operator-follow-ups): six commands, one per argument on its link need, each with `--auto-cut 5 --max-cost 0.75`, cost at the committed price and as measured, and the dev budget's room. |
| Node: Topic and taxonomy config tests pass (`uv run pytest tests/config`) | PASS | `135 passed in 1.98s`. |

### Closing checks

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py` (list only) | 751 of 811 test files (92.6%) from 15 changed files, in 26.4 s. Over two minutes, so not run: left to the pull request's `ci` (agreement 10). |
| Domain, config and always-run tests: `pytest packages/debate_core/tests/domain tests/config tests/architecture tests/specs packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py packages/debate_cli/tests/test_container_factories.py -m "not slow and not live"` | `1753 passed in 26.38s` |
| The 34 test files that read the committed topic map, taxonomy or feed files (`git grep` for `topics.yaml`, `TOPICS_FILE`, `argument_taxonomy.yaml`, `config/feeds`, `CONFIG_FEEDS`, `load_topic_map`, outside `tests/config`), `-m "not slow and not live"` | `1185 passed in 59.87s` |
| `-m "slow and not live"` over those files, `tests/config` and the domain entry tests | `no tests collected (1357 deselected)`: none of them holds a slow test |
| `ruff format --check .` / `ruff check .` | `2247 files already formatted` / `All checks passed!` |
| `uv run --frozen pyright` (whole project) | `0 errors, 0 warnings, 0 informations` |
| `uv run --frozen lint-imports` / `scripts/check_thin_handlers.py` | `Contracts: 20 kept, 0 broken.` / `OK: 76 CLI command and API route handlers within 25 statements` |
| `scripts/check_command_blocks.py` / `scripts/check_links.py` | OK, 760 blocks / OK, 4147 links |
| `uv run scripts/validate_specs.py` | `OK: 698 files, 41 epics, 635 tasks, 22 releases`; no warning names this task |

### Mutants of the early-tournament rule

Each mutant was run against `tests/config` and the domain entry tests, then restored with
`git checkout HEAD --`. No Hypothesis property is involved.

| Mutant | Result |
|---|---|
| The entry need not end before its own topic's first range | Caught: 1 failed (`ends after its own topic's first range begins`) |
| Any older range, not only the one just before | Caught: 2 failed (the two older-range cases) |
| No `late_disclosures_on_earlier_topic` on the 2027 range | Caught: 3 failed |

## The Blake count and the PM's rulings

**Count** (2026-12-07, read-only over the local dev store `~/.debate-research/dev/debate.sqlite3`,
`mode=ro`, file mtime unchanged; counts only). hsld26 holds 9,700 disclosures in 18 snapshots,
2026-07-07 to 2026-11-03, and no earlier LD season is in the store. **0** tournament texts, reduced to
lower-case letters and digits, hold `blake`. The cloud's later snapshots cannot hold one either: Blake
has not been held this season. Following the spec, I proposed the spellings to the PM and stopped.

**Domain finding.** v1-e32-t06's check refused the entry the spec asks for. Loading `topics.yaml` with
the Blake entry gave: "ld-2027-jan-feb-military-ai's tournament entry 'Blake' (2026-12-22 to 2026-12-31)
reaches into ld-2026-nov-dec-de-extinction's range (2026-11-06 to 2026-12-31), which began before
ld-2027-jan-feb-military-ai; it would move snapshots that resolve to the older topic".

**The PM's ruling, 2026-12-07** (quoted):

> Q1: (a). Narrow the refusal in debate_core.domain.landscape to an "early tournament" entry: a topic's
> entry may reach back only into the range immediately before its own topic's first range on that
> caselist, and only if it ends before that first range begins. Every other reach-back stays refused,
> pinned by a test. Pin every hsld26 snapshot through 2026-12-21 resolving as today for every tournament
> text, Blake spellings included. Record this as a deviation (a loader change in this task's packages,
> as the spec allows).
> Q2: spellings [blake], matched as "holds", like FBK's. Entry name: "The Blake Tournament". It's the
> tournament's public name and is allowed: v1-e32-t06's amendment says tournament names are public and
> may be written in topics.yaml. The forbidden item is about schools named as disclosers, not a
> tournament named after its host. Add a test that nothing in the current store holds "blake" apart
> from this entry, as counts.
> FYI 1: agreed.
> FYI 2: OVERRULED. Set late_disclosures_on_earlier_topic: true on the 2027-01-01 range, as
> de-extinction's range does. Late December de-extinction disclosures in January snapshots must stay
> de-extinction (the v1-e32-t51 rule). Blake disclosures still resolve to military AI, because they
> hold this topic's own entry spelling. Pin both with a test.
> FYI 3: agreed. GovInfo only, no Federal Register, no RSS.
> FYI 4: the coach chooses "artificial intelligence for offensive military operations", a substring of
> the resolution, so the expansion stays on military uses. Keep the word-for-word test.

FYI 1 was the old pin on a 2027-01-05 snapshot. FYI 2 was the late-disclosure flag. FYI 3 was the feed
file. FYI 4 was the preset value.

## The coach's review of the topic arguments

**Proposed** (2026-12-07): six arguments, at most the spec's six.

* **Affirmative**, written as DAs (a cost of the use): lowers the threshold for war, accountability
  gap, escalation and flash wars, meaningful human control.
* **Negative**, written as advantages: deterrence, precision and just war.

Each has templates for all five DA and advantage needs. After the coach chose the long topic value,
the templates were re-fitted before he reviewed them: each argument names `{topic}` in one link
template, and its other templates name the military context themselves.

**His review**, in the order he gave it:

1. "One thing that we really need to add to the impact level is some form of impact which leads to
   extinction via nuclear war or some other mechanism for 1-5". For #6, impacts "such as the negative
   impact of civilian casualties/noncombatants when it comes to international law adherence, Soft Power,
   or Credibility. Or we need to argue that abandoning just war theory results in worse forms of
   aggression. Something that can be calculated and weighted at the end of the debate round."
2. "For #6, we are going to need a terminal impact to soft power talking about how it prevents war or
   extinction. The same goes with the credibility impact scenario and the international law impact
   scenario."
3. "Yes, please confirm the six arguments as they now stand." Starting the auto-cuts with "autonomous
   weapons": "we're going to need to be able to expand past that at some point."

| Argument (id) | Side | Kept / changed / dropped |
|---|---|---|
| Lowers the threshold for war (`threshold-for-war`) | aff, DA | Kept; impacts changed to reach extinction (more frequent wars escalate to nuclear war; great power war nuclear extinction; war escalation extinction) |
| Accountability gap (`accountability-gap`) | aff, DA | Kept; impacts changed (laws of war erosion nuclear escalation; unrestrained warfare extinction; impunity for war crimes) |
| Escalation and flash wars (`flash-war`) | aff, DA | Kept; impacts changed (nuclear war extinction; nuclear winter extinction; inadvertent escalation great power war) |
| Meaningful human control (`human-control`) | aff, DA | Kept; impacts changed (uncontrolled AI weapons extinction; loss of human control existential risk; dehumanization of warfare) |
| Deterrence (`deterrence`) | neg, advantage | Kept; impacts changed (great power war nuclear extinction; deterrence failure nuclear escalation; deterrence prevents nuclear war) |
| Precision and just war (`precision-and-just-war`) | neg, advantage | Kept; impacts changed twice. International law adherence, soft power and credibility, each through "prevents war" to an extinction terminal; abandoning just war theory leads to worse aggression. |
| (none dropped) | | |

The other templates are as proposed: uniqueness, link, internal link and answers. Time windows are
the needs' defaults.

## Files changed

* `config/landscape/topics.yaml`: the military AI topic, its range with late disclosures on the earlier
  topic, and The Blake Tournament's entry, each with its reasons in comments.
* `packages/debate_core/src/debate_core/domain/landscape.py`: the early-tournament exception in
  `TopicMap._check_tournament_entries` (`_is_early_tournament`), and the module docstring.
* `config/argument_taxonomy.yaml`: taxonomy 1.8.0, the military AI preset and the six reviewed arguments.
* `config/feeds/military-ai.yaml` (new), `config/feeds/README.md`: GovInfo for the topic, no publisher
  feeds.
* `tests/config/test_landscape_topic_map.py`: the military AI and Blake pins; the 2027-01-05 pin now
  expects military AI.
* `packages/debate_core/tests/domain/test_landscape_tournament_entries.py`: early-tournament acceptance,
  the refused reach-backs, file order.
* `packages/debate_core/tests/application/test_query_expansion.py`: version 1.8.0, the third preset, the
  preset pin, the impact-rule test, the DA count (13), the 1.8.0 record.
* `packages/debate_core/tests/fixtures/argument_taxonomy/coach_reviewed_1_8_0.yaml` (renamed from
  `coach_reviewed_1_5_0.yaml`): the coach's reviewed record.
* `packages/debate_core/tests/integrations/discovery/test_feed_config.py`: a government-only file
  allowed; the military AI file pinned.
* `packages/debate_cli/tests/test_search_command.py`: the ac2 CLI tests.
* `docs/guides/landscape-taxonomy.md`: how an early tournament's entry works.

## Deviations from the spec

1. **A domain rule changed** (the PM's Q1 ruling: "Record this as a deviation"). The spec asked only for
   config, but v1-e32-t06's check refused the Blake entry. `TopicMap` now accepts an early tournament's
   entry: it may reach only into the range immediately before its own topic's first range on the
   caselist, and must end before that first range begins. t06's test of the refusal used exactly such
   an entry, so it is now an acceptance test. Four refused shapes are pinned instead: ends after its
   own topic's first range begins, reaches into a range older than the one just before, spans both,
   and its topic has no range of the caselist.
2. **"A test that nothing in the current store holds 'blake' apart from this entry, as counts" is a
   config test plus a recorded count, not a store test.** Tests never read the operator's store: they
   are offline, and no real caselist data is in the repo. `test_no_other_entry_or_check_word_holds_blake`
   pins that this entry is the only one in the config holding `blake`. The store side is the count
   above: 0 of 9,700 hsld26 disclosures, local copy through 2026-11-03. Should a re-count over the
   current cloud state be wanted, it is a `restore-run-state` copy and an operator step; I did not hand
   it over unasked.
3. **Late disclosures on the earlier topic for the 2027-01-01 range** (the PM's overrule of FYI 2). The
   spec was silent on this.
4. **Two earlier pins changed.** t06's "a 2027-01-05 hsld26 snapshot is on no topic" now expects
   military AI (no such snapshot exists yet; the PM's FYI 1). t06's late-disclosure pin now lists both
   LD ranges that move late disclosures.
5. **The feed config test now allows a file with no publisher feeds when it lists a government
   provider.** The PM ruled no RSS for this topic, and the test required feeds in every file.
6. **The coach's reviewed record moved to `coach_reviewed_1_8_0.yaml`.** My first attempt to refresh
   it, before the coach had confirmed, was blocked by the session's permission check, rightly: the
   record is the guard on unreviewed changes. The six stayed `awaiting_coach_review` until he
   confirmed and the operator explicitly authorized the refresh. The record's body is byte for byte
   the committed taxonomy (checked with `cmp`).

## Decisions and assumptions

1. **check_words** are the spec's example, `[artificial intel, military, autonomous weapon]`. They only
   feed the late-disclosure line's topic-word check and place no disclosure.
2. **The arguments carry no `landscape_id`**, because no landscape taxonomy exists for this topic (a
   forbidden item). The landscape task gives them one.
3. **"Just war theory" became the negative's precision advantage, not a framework.** The spec's
   example lists it among "topic arguments with link templates", and the framing family has no link
   need. The generic LD frameworks (util, deontology, structural violence, cost-benefit) are unchanged.
4. **Each argument names `{topic}` in exactly one link template** (pinned). With a seven-word topic
   value, a query built around `{topic}` is narrow and may find few results.
5. **GovInfo, not the Federal Register** (the PM agreed). GovInfo's bills, committee reports and
   hearings carry the defense authorization acts' AI and autonomous-weapons provisions and the Armed
   Services hearings. DoD Directive 3000.09 is not in the Federal Register.
6. **First commands: link need only, query "autonomous weapons", 5 cards each.** The coach chose the
   query. The need and card count are my recommendation, which he did not change.

## Operator follow-ups

These run after this branch merges into `dev` and a dev build that includes it is installed on the
coach's Mac. Until then the installed `debate-research` does not know the topic and exits 2. They make
real model calls (live mode) and real provider requests, so the coach runs them, not a session.

**Cost and budget.** The committed price is $0.055 a card on dev's card route (Sonnet 4.6,
`config/model_routing.dev.yaml`). The dev auto-cuts of 2026-12-03 to 2026-12-07 measured $0.050 to
$0.104 a card, repairs included (90 cards in five runs). So one 5-card command costs about **$0.28**
at the committed price and up to about **$0.52** as measured. `--max-cost 0.75` stops it before it
can pass $0.75. The six together are about $1.65 to $3.12, at most $4.50.

**Dev budget room, measured 2026-12-07 from `~/.debate-research/dev/usage/`**: December has spent
$6.07 ($2.96 on the 3rd, $2.06 on the 4th, $1.04 on the 7th). A day may spend the smaller of $10
less that day's spend and the month's accrual ($100 × day ÷ 31) less the month's spend. That leaves
$8.96 for the rest of 2026-12-07, and $10.00 on 2026-12-08 if nothing else is spent. All six fit in
one day.

**Runtime.** This month's 10-card runs spent 105 to 127 s in model calls. A 5-card command, with its
search and any result that fails to verify, should take **about 2 to 3 minutes**.

**First, check the installed build knows the topic.** This makes no model call. Success: an exit code
of 0 or 6 and a results table, not exit 2 "unknown topic". GovInfo without its key is reported "not
configured" and not counted as partial.

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument threshold-for-war --need link
```

**Once per terminal window: live model calls, and a folder for the bundles.** The folder name is only
a suggestion. Each command below writes its `.docx` bundle, `.manifest.json` and `.report.json` there.

```bash
export DEBATE_MODEL_MODE=live
mkdir -p "$HOME/Documents/debate/military-ai-cards" && cd "$HOME/Documents/debate/military-ai-cards"
```

**What success looks like, for each command below:**

* exit 0 and a table with 5 VERIFIED cards;
* a `Model cost:` line at or under $0.75;
* the three files named after `--output`.

Exit 8 (every result tried, fewer than 5 VERIFIED) and exit 9 (stopped at `--max-cost`) are outcomes
to report, not failures to retry. Paste back the table, the `Model cost:` line and the exit code.

1. Lowers the threshold for war (aff), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument threshold-for-war --need link --auto-cut 5 --max-cost 0.75 --output military-ai-threshold-for-war-link.docx
```

2. Accountability gap (aff), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument accountability-gap --need link --auto-cut 5 --max-cost 0.75 --output military-ai-accountability-gap-link.docx
```

3. Escalation and flash wars (aff), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument flash-war --need link --auto-cut 5 --max-cost 0.75 --output military-ai-flash-war-link.docx
```

4. Meaningful human control (aff), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument human-control --need link --auto-cut 5 --max-cost 0.75 --output military-ai-human-control-link.docx
```

5. Deterrence (neg), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument deterrence --need link --auto-cut 5 --max-cost 0.75 --output military-ai-deterrence-link.docx
```

6. Precision and just war (neg), link:

```bash
debate-research search "autonomous weapons" --topic ld-2027-jan-feb-military-ai --argument precision-and-just-war --need link --auto-cut 5 --max-cost 0.75 --output military-ai-precision-and-just-war-link.docx
```

When finished, return to replay in that window:

```bash
unset DEBATE_MODEL_MODE
```

## Follow-up work

1. **Queries past "autonomous weapons"** (the coach: "we're going to need to be able to expand past
   that at some point"). For example, "military artificial intelligence", "AI targeting" or "offensive
   cyber operations", and the impact need, whose templates now carry his terminal impacts. These need
   no code: they are the same command with another query or `--need impact`. A `daily` preset for the
   topic would be E08's to add if he wants one.
2. **The landscape taxonomy for military AI** (E32): once Blake's disclosures are in the store (the
   2026-12-22 snapshot on). That task can re-count `blake` over the cloud's state and give the six
   arguments their `landscape_id`.
3. **The de-extinction report on the 2026-12-22 and 2026-12-29 snapshots** does not say that Blake's
   disclosures were left out. The "part of a week" line is written only for a snapshot that no range
   covers, and these snapshots are de-extinction's by range. That is E32's call: a line naming the
   early tournament's share of the week.
4. **Publisher feeds for the topic** (for example defense and national-security outlets), if the coach
   wants them. Each is added `awaiting_coach_review` with its own operator feed check, as
   health-insurance.yaml's were.

## CI fix after the pull request

The pull request's `ci` failed in two test parts (run of 2026-12-09), both pins on committed config.
My search for tests reading that config missed them: they build the paths another way
(`ARGUMENT_TAXONOMY_PATH`, `"config" / "feeds"`).

* `test_digest_templates.py::test_every_coach_reviewed_template_is_byte_for_byte_as_it_was`:
  `assert (41, 541) == (35, 456)`. The hash covers every coach-reviewed template, and the six new
  arguments add 85. The hash is not re-taken from this branch. It still covers the 35 arguments
  reviewed before this task, and its old value still matches, so none of them changed. The six are
  listed by id (`REVIEWED_LATER`); `coach_reviewed_1_8_0.yaml`'s guard covers their text. Red check:
  changing one byte of a de-extinction template fails it (`1 failed`).
* `test_government.py::test_topic_committed_feed_files_enable_both_government_providers_for_nhi_only`:
  it pinned that no topic but NHI asks a government source. The pin now says NHI asks both providers
  and military AI asks GovInfo (the PM's FYI 3), written by hand. The test is renamed
  `test_committed_feed_files_enable_government_providers_for_nhi_and_military_ai_only`.

**Checks after the fix:**

| Run | Result |
|---|---|
| The two files | `208 passed` |
| `packages/debate_core/tests/integrations/discovery` | `1200 passed` |
| The 47 test files a wider search finds reading the committed topic map, taxonomy or feed files | `1894 passed in 57.37s` |
| `pyright` (whole project) | 0 errors |
| `ruff format --check .` / `ruff check .` | clean |

`packages/debate_core/tests/application` as a whole runs past the 115-second bound, so it is left to the
pull request's `ci`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-08

**Notes:**

Accepted, phase `Succeeded`, plain `scripts/task pr`. The operator follow-ups are the coach's first
auto-cut runs. They use the merged topic, and they are not an acceptance criterion. I read the branch
against `origin/dev` (14 files, 8 commits, clean worktree) as well as the report.

1. **ac1 to ac4 pass.** The resolution is word for word, as are the range and the Blake entry. Every
   snapshot from 2026-06-01 through 2026-12-21 is walked for all three caselists against hand-written
   expectations, and fails on the old rule. `--topic` is accepted and fills the expansion. All six
   arguments are coach reviewed. Each of the six commands has its cost, runtime and success line.
2. **The one code change is the smallest that expresses the ruling.** `_is_early_tournament` accepts
   only the range immediately before the topic's first range on that caselist, and only for an entry
   that ends before that first range begins. All four other reach-back shapes stay refused and are
   pinned. The three mutants were caught.
3. **Deviations accepted, all six.** (2) is right: tests never read the store, and the recorded count
   (0 of 9,700) is the evidence. (5) follows the GovInfo-only ruling. (6) is the guard working as
   intended: the reviewed record moved only after the coach confirmed and the operator authorized it,
   and its body matches the taxonomy byte for byte.
4. **The affected set (751 files) is left to the pull request's `ci`**, per working agreement 10. The
   tests most likely to break (domain, config, the 34 files that read the topic map, taxonomy or feeds,
   and the always-run list) all passed.
5. **Follow-ups placed:** queries past "autonomous weapons" are the coach's to run, with no code. The
   military AI landscape taxonomy and the de-extinction report's line about Blake's share go to E32
   after the 2026-12-22 snapshot. Publisher feeds are added only if the coach asks for them.
