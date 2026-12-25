# Session report: v1-e09-t35-prods-provider-for-a-card-prompt-route-decided

| | |
|---|---|
| Task | `v1-e09-t35-prods-provider-for-a-card-prompt-route-decided` — Which provider and key a card prompt route uses in prod is decided, for the coach's CLI and for web cutting |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t35-prods-provider-for-a-card-prompt-route-decided.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t35-prods-provider-for-a-card-prompt-route-decided.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t35-prods-provider-for-a-card-prompt-route-decided` |
| Session status | PARTIAL <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**This is a proposal, waiting for the PM and the coach.** No ADR, runbook, policy, code or setting has changed.

**The recommendation:**

* **Bedrock is ruled out for now.** The operator read the account's quota on 2026-12-24: it is 0 for Sonnet 5.5 and
  Sonnet 5.6 in all three regions ([the reading](#operator-follow-ups)).
* **The coach's command line (CLI) may use the Claude API key in prod,** once a candidate passes the promotion gate.
* **Web cutting stays on Sonnet 4.6 on Bedrock.**
* **Nothing moves yet.** No card candidate can pass the gate today, whichever provider is chosen.
* **If AWS grants the quota later, the choice is made again,** because Bedrock for both is the simplest result.

**One possible gain needs no new provider.** card.markup 2.0.0 runs on Sonnet 4.6, which prod can already call. In dev's
setup it raised underline F1 from 0.381 to 0.490. If it passes the gate, both the CLI and the web get it (question 6).

The Goal stays `InProgress`: ac2 and ac3 wait for the ruling.

## Proposal

### Questions

| # | For | Question | Recommendation |
|---|---|---|---|
| 1 | Coach | Which provider does the **CLI** use in prod for a card prompt on Sonnet 5.5? **A** Claude API key, **B** Claude Platform on AWS, **C** Bedrock, **D** none, stay on Sonnet 4.6 | **A,** since the quota for C reads 0. Prod stays on D until a candidate passes the gate. If the quota is granted before then, C |
| 2 | Coach | Which provider does **web cutting** use? The same four | **D,** since the quota for C reads 0. Students' sentences then stay on Bedrock, where nothing is retained, and policy 1.25 stands as written |
| 3 | PM | May the CLI and the web run different models? | **Yes, if questions 1 and 2 are ruled as recommended.** The web gets its own routing file and its own prompt pins, merged before the CLI's route moves |
| 4 | Coach | If A: which key goes in `prod.env`? | **A second key, in its own Console workspace with its own spend limit.** Its limit equals prod's CLI budget: $100 a month today, $70 after `v1-e42-t09` |
| 5 | Coach | If A: does the data-use policy change? | **Add one clarifying paragraph (version 1.26, drafted below).** The policy does not cover the coach's own article cuts, so A breaks no rule. The paragraph says so, and keeps disclosed and camp text on Bedrock |
| 6 | PM | What is done about the underline rule? | **After v1.1.0, record prod's baseline on golden set version 2, then measure card.markup 2.0.0 with prod's own card.select 1.1.0,** both on Sonnet 4.6. About $2 a recording |
| 7 | PM | Where is the decision recorded? | **A new ADR-0023,** with a pointer from ADR-0021 (7) and ADR-0005. The CLI's provider is outside ADR-0021's subject |
| 8 | PM | When are the build tasks filed? | **File them with the ruling, as `Blocked` until a candidate passes the gate.** A key in prod that no route uses is only a risk |
| 9 | Coach | Does the operator ask AWS again for the Sonnet 5.5 quota? | **Yes, once, for all three regions.** AWS declined on 2026-11-04 and asked for a new request through Service Quotas after the next billing cycle. The task that held that step (`v1-e41-t20`) is cancelled, and the repository records no later request |

### What runs today, and what Friday's promotion changes

Read from `origin/dev` `c026af0` and `origin/main` `8803d27` on 2026-12-24.

| | card.select | card.markup |
|---|---|---|
| Dev's CLI, card type known | 1.4.0 on Sonnet 5.5, effort high, Claude API | 2.0.0 on Sonnet 4.6, Bedrock |
| Dev's CLI, type not known | 1.2.0, same route | 2.0.0 on Sonnet 4.6, Bedrock |
| Prod's files, on dev and on main alike | 1.1.0 on Sonnet 4.6, Bedrock | 1.1.0 on Sonnet 4.6, Bedrock |
| The cut worker, in dev and later in prod | Prod's | Prod's |

* **The promotion moves no card route or pin.** Prod's routes and pins are already the same on main and dev.
* **What changes is that somebody can run them.** The newest stable tag, v1.0.0, has no `cut` command. v1.1.0 is the
  first stable build that can cut a card, and it cuts on Sonnet 4.6.
* **The promotion also brings to main** policy 1.25 (main has 1.24), the cut worker's settings and Terraform, golden set
  version 2, and `v1-e09-t30`'s gate. Web cutting itself is not in prod: nobody has access to it, and its pages
  (`v1-e42-t04`) are not built.
* **The coach is not waiting on this decision to cut on Sonnet 5.5.** The dev build does it today.

### The four options

| | A: Claude API | B: Claude Platform on AWS | C: Bedrock | D: stay on Sonnet 4.6 |
|---|---|---|---|---|
| **CLI would run on** | Sonnet 5.5 for select, 4.6 for markup | The same | The same | 4.6 for both, as now |
| **Web would run on** | The same, if its policy, key and code change too | The same, if its policy, grant and code change too | The same | 4.6 for both, as now |
| **What blocks it** | `prod.env` refuses the key by name | The AWS Marketplace subscription, refused on 2026-12-11 | The account's quota: 0 in all three regions on 2026-12-24 | Nothing |
| **Who handles the text** | Anthropic | Anthropic, "the data processor for inference inputs and outputs" | AWS | AWS |
| **Kept by the provider** | Up to 30 days by default; none by arrangement with Anthropic's sales team | The same policy as the Claude API | Nothing: the account's mode is `none` | Nothing |
| **Policy change, CLI** | None needed; a clarifying paragraph advised | The same | None | None |
| **Policy change, web** | Yes, and the coach's approval | Yes, and the coach's approval | None | None |
| **Cost a card** | about $0.06 | about $0.06, if the Marketplace charges the listed price | about $0.06, not yet measured | $0.068 |
| **New recordings because of the provider** | None | None | Every candidate report, about $1.75 each | None |

**Where the key lives, and who can read it:**

| | CLI, on the coach's Mac | Web, in the worker |
|---|---|---|
| A | `~/.debate-research/prod.env`, readable only by the coach's own account (mode 600, checked before it is read). The code must first allow it there | A new encrypted parameter under `/debate-<env>-tub-cut/`, stored by the coach. The worker's role and account administrators can read it |
| B | No stored key: calls are signed with the coach's AWS sign-in. It needs a workspace id, which `prod.env` does not accept today | No stored key: the worker's own role signs. The workspace id needs a parameter |
| C, D | No stored key: the coach's AWS sign-in (`debate-prod-bedrock`) | No stored key: the worker's own role |

**Which spending caps see it:**

| Cap | A | B | C | D |
|---|---|---|---|---|
| The CLI's own budget, $10 a day and $100 a month, which refuses a call | Yes | Yes | Yes | Yes |
| The web's $0.75 a job, and the student and team caps | Yes | Yes | Yes | Yes |
| The AWS Budgets alarm, $200 a month, which only warns | **No** | **No**, until its filter is extended (`v1-e05-t24`) | **No**, until Sonnet 5.5 is added to its list | Yes |
| A Claude Console spend limit | Yes | Not established | No | No |

`v1-e42-t09` lowers prod's CLI budget to $7 a day and $70 a month, to make room for the web's $3 and $30.

**Cost a card, in detail.** From `config/model_pricing.yaml` and the committed reports:

| Setup | Mean a card | From |
|---|---|---|
| Prod today: 1.1.0 and 1.1.0 on Sonnet 4.6 | $0.068 | 30 cards |
| card.select 1.2.0 on Sonnet 5.5 at high, card.markup 1.1.0 | $0.056 | 150 cuts, five recordings |
| card.select 1.4.0 on Sonnet 5.5 at high, card.markup 2.0.0 | $0.058 | 90 cuts, three recordings |

The first two rows were scored on version 1 of the golden set and the third on version 2, so small differences mean
nothing. The pricing file gives Sonnet 5.5 the same price on Bedrock and on the Claude API: $2 and $10 a million tokens.
For the web, the cheaper input price also means longer articles fit under $0.75: about 293 KB at the first call, against
168 KB on Sonnet 4.6.

### What each option needs

**A, the Claude API key in prod**

* **CLI:** allow the key in `prod.env`; give prod's `card.select` its own route; record the route and version in
  `config/promoted.yaml`. A test should hold every other prod call to Bedrock, landscape classification above all,
  because once the key is there any route could use it.
* **Web:** a new policy version, the key in AWS, and changes to the worker, which refuses to start on any provider but
  Bedrock. I advise against it: it gives up "nothing is retained" for students' sentences, to gain a model that has not
  yet passed the gate.

**B, Claude Platform on AWS**

* **It does not avoid the policy question.** Anthropic operates it and processes the text, so the web needs the same
  policy change as A.
* **Its advantages:** no stored key, charges on the AWS bill, and existing Claude API reports match, because the model id
  is the same and the gate does not compare providers.
* **Its costs:** a working subscription, a grant in prod (`v1-e05-t24` covers dev only), the alarm's filter and a home for
  the workspace id. If the web ever has to leave Bedrock, B is a better way than A.

**C, Bedrock**

* **It is the simplest result,** because the CLI and the web stay together under today's policy.
* **It needs the most setup before recording:**
  * AWS must grant the quota;
  * the grant must read prompt routes (`v1-e41-t35`);
  * the **cut worker's own role has the same gap**, and no task covers it (`worker_role.tf` reads class routes only);
  * the budget alarm must list Sonnet 5.5;
  * a first call must show that Bedrock accepts Sonnet 5.5 at effort high, and under retention mode `none`.
* **Then every candidate is recorded again.** Bedrock's model ids start with `anthropic.`, so no Claude API report
  matches. Three samples of 30 cards cost about $5.25.
* **A small quota may not be enough.** Three web cuts at once could each send about 42,000 input tokens (168 KB at an
  assumed 4 bytes a token). If the quota is above 0 but low, the PM should judge it before choosing C.

**D, stay on Sonnet 4.6**

* **Prod keeps cutting as it does today.** Nothing is built, and nothing is given up yet, since no candidate can pass.
* **It still allows better prompts.** Any version measured on Sonnet 4.6 can be promoted to the CLI and the web together.

### If the CLI and the web run different models

* **Today one file decides both.** `config/model_routing.prod.yaml` is named by prod's profile, by
  `config/cut_worker.toml` and by both environments' `tub_cut.tf`.
* **If only the CLI's route moves to the Claude API, web cutting stops completely.** The worker refuses to start when any
  route in its file is not Bedrock's.
* **So the web's own file has to come first:** for example `config/model_routing.web.yaml`, named by `cut_worker.toml` and
  `tub_cut.tf`.
* **The web needs its own prompt pins too.** Both use the one card.select version in `config/promoted.yaml`. If the CLI's
  promotion moved that version, the web would run it on Sonnet 4.6, a pair nobody has passed through the gate. The gate
  would have to check two states, with a report for each.
* **This is the main cost of choosing A,** and why C is better if the quota allows it.

### What stays in the way, whatever is chosen

1. **The held-out underline rule.** A candidate may lose at most 0.02 of held-out underline recall against main's
   baseline. On golden set version 1, all 12 reports on the full set that gave a card prompt its own route lost between
   0.040 and 0.163.
2. **There is no baseline to compare with now.** The golden set is at version 2, and prod's baseline is on version 1. The
   gate refuses every card change until a new baseline is recorded (about $2.04), promoted by itself, and given new event
   floors by the PM.
3. **card.markup 2.0.0 may get past the rule, but this is not shown.**
   * Its three version 2 recordings have held-out underline recall of 0.539, 0.552 and 0.538. The 1.1.0 recordings beside
     them have 0.366, 0.351 and 0.348.
   * Prod's figure on version 2 is unknown. It was 0.424 on version 1. The two cards that could be rescored raise it to
     about 0.462, and three more changed cards need recording.
   * Those recordings use card.select 1.4.0, which needs a card type. Prod cannot promote a typed version until
     `v1-e09-t34`. One of the three also refused a card, and the gate allows no more refusals than the baseline has.
   * It also underlines more than the coach's golden cards do: 0.55 of a cut on average, against 0.35. No gate rule
     checks that.
4. **No newer markup prompt is coming.** `v1-e09-t26` finished on 2026-12-24 with no candidate passing on dev, so dev stays
   on 2.0.0 with Sonnet 4.6. Its report is not on dev yet; I read it on its branch.

**So the useful next step is question 6.** card.select 1.1.0 with card.markup 2.0.0, both on Sonnet 4.6, has never been
measured. If it passes, the CLI and the web both get it with no new provider, key or policy.

### Policy: what it says now

[Data-use policy](../policies/caselist-data-use.md) 1.25, "Model provider use":

* **Condition 1:** text goes "Only through the ModelRouter (E05, ADR-0005), to the provider configured for the environment
  (AWS Bedrock). No other provider". It governs disclosed and camp card text.
* **Condition 3:** "Bounded excerpts, never whole documents." It also governs disclosed and camp text.
* **Version 1.25, web cuts:** the sentence, the topic and the article's text "may be sent to Amazon Bedrock", condition 3
  does not apply, and "No other model provider is used for a web cut without a later version of this policy."
* **Scope:** articles are outside the policy, "except an article fetched for a student's web cut". So the coach's own CLI
  cuts are outside it.

**Draft 1, for option A or B on the CLI (question 5).** A new paragraph after the web-cut paragraph; conditions 1 and 3 do
not change:

> **The coach's own cuts (version 1.26).** A public article the coach cuts from the command line is outside this policy
> (see Scope). In dev and in prod, the card prompts may send its text to Claude through Anthropic's own service as well as
> through Amazon Bedrock. Disclosed and camp text, and a student's web cut, go to Amazon Bedrock only.

**Draft 2, only if the coach chooses A or B for the web (not recommended).** It replaces the web-cut paragraph's first and
fourth sentences:

> The student's sentence, the topic and the text of the fetched article may be sent to Amazon Bedrock or to Anthropic
> [through its own API / through Claude Platform on AWS], through the ModelRouter, under conditions 1 and 5 above, with
> Anthropic allowed as a provider for a web cut alone. Condition 2 is met on Bedrock. Anthropic deletes inputs and outputs
> within 30 days by default, keeps those flagged for breaking its usage policy for up to 2 years, and does not train on
> them by default. [Or, if arranged: Anthropic has confirmed zero data retention for the team's organization, on <date>.]
> No other model provider is used for a web cut without a later version of this policy.

Draft 2 would also change the E42 gate's first item to the new version. The coach would tell the school about the second
provider at the same time as about the AI tool (open question 6).

**Anthropic's terms, read on 2026-12-24** through a fetch tool. Read the live pages again before any policy text relies on
them.

* [Storage](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data): API inputs and
  outputs are deleted "within 30 days of receipt or generation". Flagged ones are kept "for up to 2 years".
* [Training](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training): "By default, we will not
  use your inputs or outputs from our commercial products" to train.
* [API retention](https://platform.claude.com/docs/en/build-with-claude/zero-data-retention): conversation content "is not
  retained by default". **This disagrees with the 30 days above,** and neither page explains it, so this proposal assumes
  30 days. Zero retention is arranged through Anthropic's sales team.
* [Claude Platform on AWS](https://platform.claude.com/docs/en/build-with-claude/claude-platform-on-aws): "follows the same
  data retention policy as the first-party Claude API".

### Build tasks each ruling needs

Outlines only. The full text is written after the ruling (ac3).

| Ruling | Tasks |
|---|---|
| A for the CLI, D for the web | 1. The web's own routing file, pins and gate check. 2. The Claude key allowed in `prod.env`, and a test that only card prompts may leave Bedrock. 3. The promotion of the passing candidate |
| C for both, if the quota is granted | 1. The operator's first call on Sonnet 5.5. 2. `v1-e41-t35`, then the same for the cut worker's role. 3. Sonnet 5.5 in the budget alarm's list. 4. Candidates recorded on Bedrock. 5. The promotion |
| B, for either | `v1-e05-t24`, then its prod half, and a home for the workspace id. For the web, also the worker's change and policy draft 2 |
| Question 6 | 1. Prod's baseline on version 2, promoted by itself, with the PM's floors. 2. card.select 1.1.0 with card.markup 2.0.0 on Sonnet 4.6, measured and, if it passes, promoted |

## Rulings of 2026-12-24

The PM relayed these on 2026-12-24. Every decision marked "Coach" is Charlie's, dated 2026-12-24. They were recorded here
before the ADR was written.

| # | By | Ruling |
|---|---|---|
| 1 | Coach | Accepted: the CLI may use the Claude API key in prod once a candidate passes the gate. Until then, Sonnet 4.6. If the quota is granted first, Bedrock |
| 2 | Coach | Accepted: web cutting stays on Sonnet 4.6 on Bedrock |
| 3 | PM | Accepted: the CLI and the web may run different models. File the web's own routing file with the option A tasks, and build it only when a CLI route is about to move |
| 4 | Coach | Accepted: a second key in its own Console workspace with its own limit. The key is created only when a route is ready to use it |
| 5 | Coach | Accepted, and Draft 1 is approved as written, as policy version 1.26 |
| 6 | PM | The order is accepted, with one change. After v1.1.0, prod's baseline is recorded on golden set version 2 and promoted by itself. Then **card.select 1.1.1**, not 1.1.0, is measured with card.markup 2.0.0, both on Sonnet 4.6. One set of recordings also serves `v1-e42-t11`. The underlining density risk is stated beside the result |
| 7 | PM | Accepted: ADR-0023 |
| 8 | PM | Accepted: the build tasks are filed as `Blocked` |
| 9 | Coach | Accepted: ask AWS once more, in all three regions, with a read-only check first. The request holds no personal details beyond what the form needs |
| Gaps | PM | The cut worker role's prompt routes and Sonnet 5.5 in the budget alarm go into one `Blocked` task, which opens only if AWS grants the quota |

card.select 1.1.1 is 1.1.0 plus the one-passage rule (`v1-e09-t34`). `v1-e09-t43` showed why it is needed: 8 of 30 saved
1.1.0 answers grow by more than 3,000 characters once their passages are joined.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `prods-provider-for-a-card-prompt-route-decided` | Proposed; waiting for the ruling | The ADR, the runbook and the build tasks follow it |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal sets out the four options for the CLI and web cutting, with key, policy, cost, caps and re-recording, and a numbered question and recommendation for each choice | PASS | [Proposal](#proposal) |
| ac2: the coach's decision is recorded, with its date, before the ADR is written | NOT RUN | Waits for the coach; the PM records it |
| ac3: the ADR and the runbook state the decision, any approved policy text is ready to apply, and the build tasks are written out | NOT RUN | Follows ac2. Policy drafts and task outlines are above |
| Node: `uv run scripts/check_links.py` | PASS | `OK: 4672 relative links and anchors in 834 Markdown files` |

### Checks

| Check | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | `1469 passed in 149.11s`, exit 0: 48 of 899 test files, none holding a slow test. Left to the pull request's CI: 1 file, 4 tests |
| `scripts/validate_specs.py` | `OK: 792 files, 42 epics, 727 tasks, 23 releases` |
| `scripts/check_command_blocks.py --base origin/dev` | OK |
| `scripts/docs_index.py --check-descriptions` | OK |
| `ruff format --check .`, `ruff check .` | OK, both |
| pyright, `lint-imports` | Not run: no Python file changed |

## Files changed

* This report. The task's spec changed only in its phase, set to `InProgress` when the task started.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None. Two of the spec's facts are fuller than it states:

* **The quota of 0 was an old reading.** The routing file's is from 2026-10-27, and the last one on record was from
  2026-12-03 (`v1-e09-t03`). The operator read it again on 2026-12-24, and it is still 0.
* **"Never matches a Bedrock route" is right, but it does not hold for option B.** A Claude API report does match a Claude
  Platform on AWS route.

## Decisions and assumptions

* **The proposal is in this report** because the repository has no proposals folder. `v1-e42-t01` did the same.
* **Costs are computed from the committed reports' recorded costs.** The cost on Bedrock (C) assumes the same token counts
  as on the Claude API. B's assumes the Marketplace charges the listed price.
* **The 0.462 estimate** is prod's version 1 held-out underline recall (0.424) plus the changes
  [golden-set-versions.md](../data/golden-set-versions.md) records for `ld-007` (+0.312) and `pf-001` (+0.063), over 10
  cards.
* **No key was read, no model was called and no AWS call was made.** Anthropic's public pages were read.

## Operator follow-ups

Both were run by the operator on 2026-12-24. They only read.

**1. The Bedrock quota for Claude Sonnet. Done: Sonnet 5.5 is 0 in all three regions, so C is ruled out for now.**

Cross-region tokens a minute, the same in us-east-1, us-east-2 and us-west-2:

| Model | Quota |
|---|---|
| Claude Sonnet 5, 5.5 and 5.6 | 0 |
| Claude Sonnet 4.6 | 6,000,000 |
| Claude Sonnet 4.5 V1 | 5,000,000 |
| Claude Sonnet 4.5 V1, 1M context | 1,000,000 |

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
for region in us-east-1 us-east-2 us-west-2; do echo "== ${region}"; aws service-quotas list-service-quotas --no-cli-pager --profile debate-admin --region "${region}" --service-code bedrock --query "Quotas[?contains(QuotaName, 'Cross-region model inference tokens per minute for Anthropic Claude Sonnet')].[QuotaName, Value]" --output text; done
```

Success looks like three region headings, each followed by a line for `Claude Sonnet 5.5` and one for `Claude Sonnet 4.6`,
each ending in a number. The Sonnet 5.5 numbers are the answer: `0.0` in any region rules out C for now. No Sonnet 5.5 line
means the reading failed, not that the quota is 0.

**2. The Marketplace support case. Not read: the command answered `SubscriptionRequiredException`,** so the account's
support plan does not allow it. The case's status can be read in the Support Center console, and is needed only if B is
wanted.

**Operator command** (expected runtime ~1 min)
Where: your Mac, anywhere

```bash
aws support describe-cases --no-cli-pager --profile debate-admin --region us-east-1 --display-id 179697534200131 --include-resolved-cases --no-include-communications --query 'cases[].[status, timeCreated]' --output text
```

Success looks like one line with a status, such as `resolved` or `pending-customer-action`, and a date.
`SubscriptionRequiredException` means the account's support plan does not allow this command: read the case's status in the
Support Center console instead. A resolved case does not prove that the subscription works.

## Follow-up work

For the PM to place. None is started.

* **The cut worker's role reads class routes only** (`infrastructure/modules/tub_cut/worker_role.tf`). A Bedrock prompt
  route in prod's file would be refused on the worker's first call. `v1-e41-t35` fixes the CLI's grant only.
* **No open task adds the 5.x models to the budget alarm.** `infrastructure/modules/model_spend_budget/main.tf` leaves it to
  `v1-e41-t20`, which is cancelled.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
