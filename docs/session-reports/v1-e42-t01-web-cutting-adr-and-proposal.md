# Session report: v1-e42-t01-web-cutting-adr-and-proposal

| | |
|---|---|
| Task | `v1-e42-t01-web-cutting-adr-and-proposal` — ADR-0021: students cut a card on the tub, its jobs, spend caps, sign-in and data use |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t01-web-cutting-adr-and-proposal.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t01-web-cutting-adr-and-proposal.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t01-web-cutting-adr-and-proposal` |
| Session status | PARTIAL |

## Summary

[ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md) is written as **Proposed**. It decides the
task's seven items and the coach's eighth of 2026-12-17 (students reach the tub through wfbdebate.com),
each with what V2 replaces. The [proposal](#proposal) below holds ten numbered questions for the PM and the
data-use amendment as draft text. No policy file, product code, config or infrastructure changed.

**Look first at three things:**

- **Question 2.** The environment's $10 and $100 are kept in files on one machine, so the web and the coach's
  Mac cannot see each other's spending. I recommend lowering the command line's budget by the web's share.
- **Question 6.** I recommend that the web use prod's models in dev too, so card types do nothing on the web
  until a promotion.
- **A security gap that must close first.** The article fetcher does not check where a link's *name* leads. That
  has to be fixed before the tub accepts a link from a student.

The session is PARTIAL because both acceptance criteria are decisions by the PM and the coach. The Goal stays
`InProgress`.

## Proposal

For the PM to rule on and the coach to read. The reasons are in the ADR, linked by section.

### Questions for the PM

| # | Question | Options | Recommendation |
|---|---|---|---|
| 1 | How does the tub hand a job to the worker? ([1](../adr/0021-students-cut-a-card-on-the-tub.md#1-the-job-a-worker-function-started-asynchronously)) | **A.** An asynchronous Lambda call, no retries. **B.** An SQS queue. **C.** V2's Step Functions and Fargate now | **A.** A repeated job would spend twice, so a queue's redelivery is not wanted, and V2 replaces this part anyway |
| 2 | How do web cuts stay under the environment's $10 a day and $100 a month? ([2](../adr/0021-students-cut-a-card-on-the-tub.md#2-spending-reserved-before-the-job-held-again-before-each-call)) | **A.** A fixed share for the web, taken off the command line's budget: prod's CLI becomes $7 and $70, dev's $8 and $90. The month-to-date allowance does not apply to the web's share. **B.** One shared ledger in AWS that the CLI also uses | **A.** It cannot be exceeded and needs no change to how the CLI runs. B makes every model command depend on AWS |
| 3 | What are the pilot's caps in prod? | **A.** 5 cuts and $1.50 a student a day, $3 a day and $30 a month for the team, $0.75 a job. **B.** 3 cuts a student, $2 a day, $20 a month. **C.** A's team caps with 10 cuts a student | **A.** Five testers at five cuts is about $2.50 a day at $0.10 each. Dev gets 3 cuts, $2 and $10 under any option |
| 4 | Who may cut? ([3](../adr/0021-students-cut-a-card-on-the-tub.md#3-who-may-cut-a-cognito-group-the-coach-grants)) | **A.** A `card-cutting` group added to a student's account. **B.** A separate role. **C.** Every signed-in student | **A.** It is the pattern the tub already uses for its email second factor |
| 5 | May a student paste a link with no sentence, as the epic says? | **A.** No: a link needs a sentence saying what the card should prove. **B.** Yes, with a new prompt that picks an argument from the article | **A.** The pipeline's `cut` requires it. B is a second way of cutting and needs its own evaluation |
| 6 | Which models and prompts does the web use? ([7](../adr/0021-students-cut-a-card-on-the-tub.md#7-models-and-prompts-prods-in-both-environments)) | **A.** Prod's in both environments, all on Bedrock; the type picker appears when prod has a typed prompt. **B.** Dev's in dev, with an Anthropic API key in AWS, so types can be tried there | **A.** The dev journey then tests what students get, and one provider sees their sentences. The cost is no card types on the web until a promotion after `v1-e09-t30` |
| 7 | How long is a student's job kept? ([5](../adr/0021-students-cut-a-card-on-the-tub.md#5-data-what-is-sent-what-is-kept-for-how-long)) | **A.** 7 days, and the student can delete it sooner. **B.** The season. **C.** 24 hours | **A.** Long enough to come back for a card, short enough not to become a record of what a student was working on |
| 8 | Does the school need to be asked again? | **A.** Yes: the coach tells the activities director and IT that students will use an AI tool, before any student is granted cutting in prod. **B.** No: the approval of 2026-10-19 covers it | **A.** That approval was for searching cards. Dev work need not wait |
| 9 | How do students get from wfbdebate.com to the tub? ([8](../adr/0021-students-cut-a-card-on-the-tub.md#8-the-way-in-a-link-on-wfbdebatecom-to-tubwfbdebatecom)) | **A.** A "Debater login" link in the footer to `tub.wfbdebate.com`. **B.** The same link in the header, with a header redesign. **C.** Move the tub to `wfbdebate.com/tub` | **A.** The subdomain and its sign-in exist, so this is one small website task at no cost. It goes live when the search pilot opens to the whole team |
| 10 | Does the web search Semantic Scholar? | **A.** Not at first. **B.** Yes, on one key for the worker | **A.** Our own configuration says each student needs their own key, and I have not read its terms on a shared one. The other providers need no such decision |

**One approval besides the questions:** the spec changes in
[What each E42 task builds](../adr/0021-students-cut-a-card-on-the-tub.md#what-each-e42-task-builds). They split `t02`,
amend `t03` to `t06` and add a website task to E37. They follow from the recommendations, so they change if a ruling does.

### What the coach decides

1. **The policy amendment below** (the task's ac2). Nothing goes to students until it is approved.
2. **Telling the school** (question 8).
3. **Anthropic's guidelines for organizations serving minors.** Its usage policy applies them to products that reach
   Claude through a cloud provider. They ask that users are told they are dealing with AI, and that the
   organization's compliance with child-safety and privacy law is stated publicly, for example on its website. The
   tub's page covers the first. The second would be a sentence on wfbdebate.com, which the coach should word with the
   school. This is not legal advice.

### Draft: data-use policy, version 1.25

Not in force, and not in the policy file. Once the coach approves it, the text goes into
[`caselist-data-use.md`](../policies/caselist-data-use.md) in a pull request of its own, with the header and approval
tables updated. It loosens rules, so it needs the coach's approval before it takes effect.

**Scope, "In scope", a new bullet:**

> - What a student gives the tub's *Cut a card* page (E42): the argument sentence, the article link, the article fetched
>   for it, and the card made from it (version 1.25).

**Scope, "Out of scope", the article bullet becomes:**

> - Articles and publications retrieved by the article pipeline (E04), which have their own fetching rules (robots,
>   paywalls, §19), except an article fetched for a student's web cut (version 1.25).

**Permitted uses, a new row 9:**

> | 9 | **Students cutting cards** — a signed-in student the coach has granted cutting gives a sentence, or a sentence and a link, and gets back a card cut from a public article (E42, version 1.25) | Only under the E42 gate below. No disclosed or camp card is an input. |

**Model provider use, a new subsection at the end:**

> **A student's web cut (version 1.25).** The student's sentence, the topic and the text of the fetched article may be sent
> to Amazon Bedrock through the ModelRouter, under conditions 1, 2 and 5 above. Condition 3 does not apply: the whole
> article may be sent, since it is a public article and not a disclosed document. No username, account identifier, school
> or team code is part of a prompt. No other model provider is used for a web cut without a later version of this policy.
> Search providers receive short queries made from the sentence, or the sentence itself when that step fails, and a
> publisher receives a request for its page. Neither is told who asked.

**Personal data, a new table row:**

> | Web cuts (E42) | The sentence and the card, held under the account's opaque identifier and shown to that student only. Never beside a username, in a log, in a usage report or to another student. The coach sees counts and dollars per account. |

**Retention, two new rows:**

> | A student's web cut (E42): the sentence or link, the card and its file | 7 days, or until the student deletes it or the account is removed. Unreadable from then on, and erased within days | Expiry, automatically; `tub users remove` |
> | The article fetched for a web cut (E42) | While the job runs | The worker, when the job ends |

**Gates, a new section:**

> ### E42 — students cut a card on the tub (v1.9)
>
> Every item is proven by a named test or an operator record before a student is granted cutting in prod.
>
> 1. This policy (version 1.25 or later) is approved, and the school's activities director and IT have been told that
>    students will use an AI tool (open question 6).
> 2. **The coach grants cutting per student,** can take it back, and can switch cutting off for everyone.
> 3. **Spending is capped** per student and for the team, reserved before each job, and inside the environment's limits.
> 4. **A student reads only their own jobs.**
> 5. **Links are checked:** public internet addresses only, at every redirect; OpenCaselist, OpenEv, Tabroom and the team's
>    own hosts are refused; robots rules and paywalls are respected.
> 6. **The page tells the student** that an AI model chooses the passage, that they must check the card and its cite, and
>    not to type anyone's name or paste another team's card.
> 7. **Only a card whose words were checked against the article** can be copied or downloaded. It carries no provenance
>    line, and its page shows the article it came from.
> 8. **Every request, result, copy and download is audited** for 400 days without the sentence, the link, the title or any
>    card text.
> 9. **The tub's public function still calls no model and writes no evidence.** The worker cannot read the evidence bucket
>    or the accounts.

**Open question 6, added to its status:**

> Asked again for web cutting (version 1.25): the 2026-10-19 approval was for searching disclosed cards. *[The coach records
> the answer and its date here.]*

**Approval, a new paragraph:**

> Version 1.25 lets students the coach has granted cut cards from public articles on the tub (E42, ADR-0021). It adds a
> permitted use, a model-provider rule, retention and a gate. It changes nothing about disclosed or camp cards. *[Approved
> by the coach on DATE.]*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `web-cutting-adr-and-proposal` (ADR-0021 ruled) | Written, not ruled | The ADR and the amendment's draft are done. The ruling is the PM's and the approval the coach's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the ADR is accepted by the PM and decides the job, caps, role, limits, data use and routes, each with what V2 replaces | NOT RUN | Acceptance is the PM's. The ADR covers all six, plus the card page and the way in, in sections (1) to (8) and [What V2 replaces](../adr/0021-students-cut-a-card-on-the-tub.md#what-v2-replaces-and-what-it-keeps) |
| ac2: the coach approves the policy amendment (operator) | NOT RUN | Approval is the coach's. The text is drafted above and the policy file is unchanged |
| node: ADR-0021 exists | PASS | `test -f docs/adr/0021-students-cut-a-card-on-the-tub.md` → exit 0 |

**Checks:**

| Check | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, on commit `26e4d82` | exit 0: **2402 passed** in 118.56 s, 2 min 41 s in all. None of the selected files holds a slow test this run takes |
| `uv run scripts/validate_specs.py` | exit 0: OK, 757 files, 42 epics, 692 tasks |
| `uv run scripts/check_links.py` | exit 0: 4440 links and anchors |
| `uv run scripts/check_command_blocks.py --base origin/dev` | exit 0 |
| `uv run scripts/docs_index.py --check-descriptions` | exit 0 |
| `uv run ruff format --check .`, `uv run ruff check .`, `uv run lint-imports` | exit 0 each; 22 contracts kept |

Pyright was not run: no Python file changed. After the affected set ran, only this report changed, to record these results, and
the document checks were run again on it.

## Files changed

- `docs/adr/0021-students-cut-a-card-on-the-tub.md`: new, the record, Status Proposed.
- `docs/adr/README.md`: its index row, and 0022 as the next free number.
- `plan_specs/v1/e42-student-web-card-cutting/t01-web-cutting-adr-and-proposal.yaml`: the phase only, set to InProgress by
  the start commit.
- This report.

## Deviations from the spec

1. **An eighth item.** The coach's requirement of 2026-12-17 is not in the task's spec. It came with the session's brief and
   is decided in the ADR's section (8). The spec is not edited.
2. **A link needs a sentence.** The task and the epic say "a sentence, or a link". `debate-research cut` requires `--need`, so
   a link alone cannot be cut by the same pipeline (question 5).
3. **The reservation is made by the tub, not the worker.** `t03`'s spec says the worker reserves. Reserving at submission
   tells the student at once and stops a refused job from starting.
4. **Lambda's limit is no longer 15 minutes.** Its documentation, read 2026-12-17, gives 1,800 s. The worker keeps 900 s.
5. **The proposal is in this report,** because there is no proposals folder and working agreement 3 does not allow a new one.

## Decisions and assumptions

- **$0.10 a job is an estimate.** One live find's cost is on record ($0.2215 for 3 cards). The golden evaluation's $0.068 a card
  is the larger sample, without a reading call. `t05` replaces the figure with measurements.
- **The $0.75 job limit** comes from replaying the 30 golden cards' recorded tokens and costs against a limit, at an assumed 4
  bytes a token with each card's cost spread evenly over its calls. All 30 finish at $0.75 and 26 at $0.50. The ceilings
  in the ADR's table are computed by `RoutePricing.structured_ceiling` on the committed routing and pricing files.
- **The speed is thinly evidenced.** "About a minute" is `v1-e08-t31`'s expectation for a three-card find on the coach's Mac. No
  cut has run in Lambda.
- **What the documentation reading could not settle.** The `arm64` Lambda price did not load, so the ADR uses the higher rate, as
  ADR-0019 did. Anthropic's pages disagree on how long its own API keeps inputs: one says deleted within 30 days, another that
  they are not retained by default. The web uses Bedrock only, so this matters if question 6 is answered B or a later promotion
  moves the route.
- **Pages were read through a fetch tool** that returned some of them in part or as summaries. The quoted words should be read
  once more on the live pages before the policy relies on them.

## Operator follow-ups

None to run. After the rulings: the PM's answers to questions 1 to 10, and the coach's decision on the policy draft.

## Follow-up work

For the PM to place. None is started.

- **The fetcher's address check** (first half of `t02`, or a task of its own). `_non_public_host` in
  `packages/debate_core/src/debate_core/integrations/http_fetcher.py` refuses private addresses written as numbers and does not look
  up names. It matters little on the coach's Mac and is a blocker for web links.
- **The website link** (new, E37): the footer link and its address; permission, since `v1-e36-t04` forbids an active login link
  before the V2 app exists; and the website policy, which names `wfbdebate.org` as the public site and does not mention the tub.
- **Amendments to `t02` to `t06`,** as listed in the ADR.
- **After `v1-e09-t30`:** if prod's `card.select` moves to Anthropic's own API, web cutting needs a policy version and a key in AWS
  before it can follow.

## PM rulings (2026-12-17)

This section was added after the rulings. The text above is unchanged, so where the two differ, this one is current.

| Question | Ruling | In the PM's words |
|---|---|---|
| 1 | A | "async Lambda invoke, no retries" |
| 2 | A | "fixed web share off the CLI budget: prod CLI $7/$70, dev $8/$90; no month-to-date allowance on the web share" |
| 3 | A | "5 cuts and $1.50 per student per day, team $3/day and $30/month, $0.75 per job" |
| 4 | A | "card-cutting Cognito group the coach adds" |
| 5 | A | "no link without a sentence" |
| 6 | A | "prod's models and prompts in both environments, Bedrock only; card types wait for a promotion after v1-e09-t30" |
| 7 | A | "jobs kept 7 days, deletable sooner" |
| 8 | A | "the coach tells the activities director and IT before any prod grant; record it as a due-out" |
| 9 | A | "\"Debater login\" footer link on wfbdebate.com to tub.wfbdebate.com" |
| 10 | A | "no Semantic Scholar on the web at first" |

**Spec changes: "APPROVED: split t02, amend t03-t06, add the website link task in E37."** Made in this branch:

- `v1-e42-t07-links-lead-to-public-addresses-only`, new: the fetcher's address check, split from `t02`. `t02` now waits for it.
- `t02` to `t06` and the epic: amended, each change marked with the ruling.
- `v1-e37-t19-a-debater-login-link-in-the-footer`, new.

### The coach's approval of data-use policy 1.25 (ac2)

Relayed to this session on 2026-12-17: "Coach APPROVED data-use policy 1.25 as drafted (2026-12-17, ac2). Apply it to
docs/policies/caselist-data-use.md now, with the version bump and changelog line, and record the approval in the report."

Applied as drafted, with the header, the approval paragraph and the approval tables. The draft had two blanks to fill:

- **The approval date** is 2026-12-17.
- **The school's answer** (open question 6) is not known yet. It reads: "The coach tells the activities director and IT before any
  student is granted cutting in prod, and the answer and its date are recorded here." The approval table lists it as open.

### Due-out: telling the school

| What | Who | By | Recorded in |
|---|---|---|---|
| Tell the activities director and IT that students will use an AI tool to cut cards | The coach | Before any student is granted cutting in prod | The policy's open question 6: the date and the answer. `v1-e42-t06`'s ac3 checks it before the first grant |

### Draft: the public statement on students and AI

Written for: parents and students reading wfbdebate.com. For the coach to review; it is not published anywhere.

The coach's ruling of 2026-12-17: serving the models to students is approved "because the use is purely academic".

> **Students and AI**
>
> Our debaters use a team research tool to prepare for practice and tournaments. One part of it uses artificial intelligence
> (AI). A student writes an argument in a sentence, and the tool finds a published article and picks out a passage that
> supports it. The quoted words are the article's own, and students are taught to check the source before they use it.
>
> We use it for schoolwork only. Each student needs an account from the coach, and the tool tells students when they are using
> AI.
>
> We send the AI service the student's sentence and the article, and never the student's name. We keep a student's request for
> seven days.
>
> We follow the laws that protect children's safety and privacy online, including the Children's Online Privacy Protection Act
> (COPPA).
>
> Questions? Please write to the coach through our contact page.

**The coach should settle these before it is published:**

1. **"Purely academic" does not exempt us.** Anthropic's guidelines for organizations serving minors, dated March 16, 2026, and its
   usage policy, effective December 8, 2026, make no exception for academic use in the text read. The academic purpose is worth
   stating, and the guidelines still apply.
2. **The sentence about the law is a claim only the coach and the school can make.** The guidelines say compliance "should be clearly
   stated on the organization's website or similar public-facing documentation". This session has not checked it and is not a lawyer.
   COPPA concerns children under 13, so confirm that no account goes to one.
3. **"Students are taught to check the source"** has to be true. One short talk before the pilot would make it so.
4. **Publish it when it becomes true,** before the first student is granted cutting in prod. Until then the team's students do not use
   this part.

**How the design meets the measures the guidelines list:**

| Measure | Status |
|---|---|
| Only intended users have access | Covered: the coach makes each account, with a password and a second factor, and grants cutting per student |
| Users are told it is AI | Covered by `t04`: on the form and on the card's page |
| Monitoring and reporting | Partly: every job is audited and the coach sees counts per account, but by the policy nobody reads the sentences. A student reports a problem to the coach |
| Guidance for students on safe use | Partly: the page's instructions. The coach's talk completes it |
| Content moderation and filtering | **Not designed.** Students cannot chat with the model, and a card holds only an article's words and a tag. But any public article can come back, including one on a disturbing subject. Nothing filters it beyond the model's own refusals |
| Anthropic's child-safety system prompt | Not obtained. The guidelines say Anthropic "may provide" one to be used |

### Two questions still open

| # | Question | Options | Recommendation |
|---|---|---|---|
| 11 | Where does the statement go? | **A.** A short page linked in the website's footer, in a small E37 task of its own, published before the first prod grant. **B.** Inside `v1-e37-t19`. **C.** A paragraph on an existing page | **A.** The login link goes live when the search pilot opens, which may be before web cutting, and the statement would not be true yet |
| 12 | Does the pilot need a content filter beyond the model's own refusals? | **A.** No for the five testers: the coach reads a sample of their cards (`t06`) and decides for the team. **B.** Yes: add one to `t02` before any student | **A.** The words are from published articles and the topics are the season's. The coach should know of the gap when telling the school |

### Acceptance criteria after the rulings

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the ADR is accepted by the PM | NOT RUN | All ten questions are ruled as recommended and the spec changes approved. The message does not say the ADR is accepted, so its Status is still Proposed and the Goal `InProgress`. The PM's word, or a verdict of ACCEPTED, closes it |
| ac2: the coach approves the policy amendment | PASS | Approved 2026-12-17, relayed as quoted above. The policy is at version 1.25 |
| node: ADR-0021 exists | PASS | Unchanged |

### Deviations since the rulings

1. **`v1-e37-t19` does not list this task as a prerequisite.** It ships in v1.6 and this one in v1.9, and `validate_specs.py` refuses that. Its
   spec merges with the ruling it needs. While it is open, v1.6 cannot be marked `Succeeded`.
2. **`t02`'s packages and `t03`'s are wider than the ADR's table said.** Both need `debate_core.integrations` for the job table. `t03` also needs
   `infrastructure`, for the coach's permission to set the switch, and `docs/process`, which states the $10 and $100.
3. **The policy changes in this pull request,** not in one of its own as the draft said, on the PM's instruction.
4. **One file outside the task's packages:** `tests/docs/test_annual_purge_runbook.py`, two lines. It maps each retention row of the policy
   to a row of the annual purge runbook, so a policy version that adds rows must change it.

### Files changed since the rulings

- `docs/policies/caselist-data-use.md`: version 1.25.
- `plan_specs/v1/e42-student-web-card-cutting/`: `epic.yaml`, `t02` to `t06` amended, `t07` new.
- `plan_specs/v1/e37-calendar-and-announcements/`: `epic.yaml`, `t19` new.
- `docs/adr/0021-students-cut-a-card-on-the-tub.md`: its PM rulings section.
- `docs/runbooks/annual-purge.md` and `tests/docs/test_annual_purge_runbook.py`: policy 1.25's two retention rows.
- This report.

### Checks after the rulings

| Check | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, on `c1021c7` | exit 1: 1 failed, 3012 passed. `test_the_runbook_covers_every_row_of_the_policys_retention_table`: the annual purge runbook had no row for the policy's two new retention rows |
| The same, on `b2c9169`, with the two rows added | exit 0: **4557 passed** in 255.70 s, 4 min 59 s in all. Its slow step took 2 files, "pytest exited 5 after 14 s; passed" (no slow test in them to run) |
| That test alone, with its map changed and the runbook not yet | failed, naming the missing web-cut row; 25 passed in the file once the rows were added |
| `validate_specs.py` | exit 0: OK, 759 files, 42 epics, 694 tasks |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | exit 0 each |
| `ruff format --check .`, `ruff check .`, pyright on the changed test file | clean |

`origin/dev` had not moved at `c93d294`, so there was no sync. After the last run only this report changed, and the document checks
were run again on it.

## PM rulings on questions 11 to 13 (2026-12-17)

Added after the section above, whose text is unchanged. Where they differ, this one is current.

| Question | Ruling | In the PM's words | Done |
|---|---|---|---|
| 11 | A | "its own short page linked in the website footer, filed as a small E37 task, published before the first prod grant" | `v1-e37-t20-a-page-on-students-and-ai`, new. `v1-e42-t06` waits for it |
| 12 | A | "no content filter beyond the model's refusals for the five pilot testers; the coach reads a sample of their cards and decides for the team. The gap goes in the coach's note to the activities director and IT (Q8)" | `t06` amended, with a new ac4. The due-out below |
| 13 | Accepted | "ADR-0021 ACCEPTED. Set its Status to Accepted. The Goal stays InProgress until the PM review of your report" | The ADR and its index row say Accepted |

**`v1-e37-t20` is filed as `Blocked`.** It waits for the coach to approve the words and for web cutting to be ready for its first grant, since a page
merged earlier would be published while it was not yet true. The PM sets it to `Pending`.

### Due-out: the coach's note to the school

It now covers two things, before any student is granted cutting in prod: that students will use an AI tool, and that the pilot has no content
filter beyond the model's own refusals. The date and the answer go in the policy's open question 6.

A draft for the coach to change and send. Nothing has been sent.

Written for: the activities director and IT.

> Subject: Debate tool: students using AI to find evidence
>
> In October you approved our debate evidence tool for students. We would like to add one feature, and I want you to know about it before any
> student uses it.
>
> A student types an argument in one sentence. The tool finds a published article and uses an AI model to pick out a passage that supports the
> argument. The quoted words come from the article and are checked against it. Students cannot chat with the AI.
>
> We would start with five students. I give each one access myself and can turn the feature off at any time. The AI service gets the sentence
> and the article, and never a student's name. We keep a student's request for seven days.
>
> There is one gap you should know about. The tool can bring back a passage from any public article, and we have no content filter beyond the AI
> model's own refusals. During the trial I will read a sample of what comes back and decide whether we need a filter before the rest of the team
> uses it.
>
> The web filter needs to allow tub.wfbdebate.com and auth.tub.wfbdebate.com, as for the current tool.
>
> Do you have any concerns, or anything you would like us to do first?

### Acceptance criteria now

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the ADR is accepted by the PM and decides the job, caps, role, limits, data use and routes, each with what V2 replaces | PASS | "ADR-0021 ACCEPTED", the PM, 2026-12-17 |
| ac2: the coach approves the policy amendment | PASS | Approved 2026-12-17, version 1.25 |
| node: ADR-0021 exists | PASS | Unchanged |

Every criterion passes. The Goal stays `InProgress` until the PM's review, as the PM directed, so `t07` and `v1-e42`'s later tasks cannot start before
it is set to `Succeeded`.

### Checks on this version

| Check | Result |
|---|---|
| `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, on `9906245` | exit 0: **4557 passed** in 466.06 s, 9 min 34 s in all. Its slow step took 2 files, "pytest exited 5 after 28 s; passed" (no slow test in them to run) |
| `validate_specs.py` | exit 0: OK, 760 files, 42 epics, 695 tasks |
| `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | exit 0 each |
| `ruff format --check .`, `ruff check .` | clean |

**The affected set is close to its 600-second bound.** The same 4557 tests took 4 min 59 s on the run before. The difference was not
investigated. A slower moment would stop the run before it ends.

`origin/dev` was still at `c93d294`, so there was no sync. After the run only this report changed, and the document checks were run again on it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM, 2026-12-17. The session recorded the review at the PM's request, as the PM
wrote it.

**Notes:**

* ac1 PASS: ADR-0021 Accepted (Q1-Q10 A, Q11 A, Q12 A, Q13 accepted). ac2 PASS: coach approved policy
  1.25 on 2026-12-17. Node PASS. Set the Goal to Succeeded.
* Deviations CONFIRMED: the eighth item (coach's wfbdebate.com requirement); a link needs a sentence
  (Q5); the tub reserves at submission, not the worker; Lambda's limit is 1,800 s, the worker keeps
  900 s; the proposal sits in the report; e37-t19 doesn't list this task as a prerequisite (v1.6 stays
  open until it lands); t02 and t03 have wider packages; the policy changes in this PR;
  `tests/docs/test_annual_purge_runbook.py`, two lines.
* e37-t20 stays Blocked until the coach approves its wording and web cutting is ready for the first
  grant.
* Follow-ups for the next PM batch: the affected set nearing its 600 s bound (4:59 vs 9:34 for the same
  4,557 tests); recheck the quoted Anthropic pages on the live sites before the statement is published;
  the arm64 Lambda price.
* Coach due-outs (before the first prod grant): send the school note (AI tool + no extra content filter)
  and record its date and answer in open question 6; approve e37-t20's wording.
