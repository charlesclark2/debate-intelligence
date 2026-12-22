# Session report: v1-e42-t02-cut-jobs-api-and-runner

| | |
|---|---|
| Task | `v1-e42-t02-cut-jobs-api-and-runner` — A cut job: the tub accepts a sentence or a link, runs find and cut in a worker, and keeps the result |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t02-cut-jobs-api-and-runner.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t02-cut-jobs-api-and-runner.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t02-cut-jobs-api-and-runner` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

No code yet. The [proposal](#proposal) below waits for the PM's rulings on its sixteen questions.

## Proposal

Written before any code, as the task asked. It rests on reading only: no test, build or Terraform
check has been run for it. The questions are under [Questions for the PM](#questions-for-the-pm).
The three prerequisites (`v1-e42-t01`, `v1-e08-t31`, `v1-e42-t07`) are `Succeeded`.

### 1. The build order, and the split

This is about two tasks. The pipeline's wiring, the job record and three AWS adapters are one. A new
Terraform module, an image, a deploy script and an operator sequence in two environments are the
other. They fail differently and are read by different means, so the cut goes between them (Q1).

For this session the code half is roughly one to two hours of work, most of it test runs, and the AWS
half about the same. Rulings, plan readings and the Wednesday rule set the calendar, not the writing.

**This task, `v1-e42-t02`: the job, in code.** Closes ac1, ac2, ac4 and ac6.

1. The job record, its states and its store port in `debate_core.application`, with an in-memory store.
2. The DynamoDB, S3 and Lambda-invoke adapters in `debate_core.integrations`, tested on moto.
3. The use case that runs one job: read, search, cut, verify, build the `.docx`, record the outcome.
4. `debate_workers`: its settings file, its composition root and its handler.
5. The tub's routes, registered and closed.

**A new task, `v1-e42-t08`: the worker in AWS.** Takes ac3 and ac5.

1. The Terraform module, its tests, and its wiring in dev and prod.
2. The worker's image, `scripts/tub_cut_deploy.sh` and its tests.
3. The runbook section and the operator blocks.

`v1-e42-t03` would depend on both, because it extends the Terraform as well as the code. It needs
`t08` merged, not applied.

### 2. The job record

One on-demand table, `debate-<env>-tub-cut`, keys `pk` and `sk`. A job is `pk = JOB#<job id>`,
`sk = JOB`.

| Field | What it is |
|---|---|
| `owner` | The session's Cognito subject. Never a username |
| `sentence`, `link`, `topic_id`, `card_type` | The input. `link` and `card_type` may be absent |
| `state`, `stage` | `QUEUED`, `RUNNING`, `DONE`, `FAILED`, and ADR-0021's five stages |
| `created_at`, `started_at`, `finished_at` | UTC |
| `claim_id` | A fresh random id for each claim |
| `failure_code` | A code. The plain words are chosen when it is read, so a log never holds them |
| `cost_microusd` | An integer. Absent when the cost is unknown |
| `expires_at` | `created_at` plus 7 days, the table's TTL attribute |

- **The job id** is a hash of the owner and the form's submission token, so a repeated click writes the
  same key and gets the same job back.
- **Creating** is a `TransactWriteItems` from the first day, holding one `Put` with "this key does not
  exist". `t03` adds its three reservations and its running-job lock to the same list, under other `pk`
  values (`SPEND#...`), and reads which one refused from the transaction's reasons. The record needs no
  change for it.
- **Starting.** The tub invokes the worker after the transaction. If the invoke fails, the tub marks the
  job `FAILED` at once.
- **Claiming** is one conditional update before anything else: `QUEUED`, not expired, and created less
  than 11 minutes ago. If it fails, the worker stops: no parameter read, no search, no model call.
- **Finishing** writes the card and the `.docx` to the bucket, then moves `RUNNING` to `DONE` only while
  `claim_id` is still this run's. It is also a transaction, so `t03` can settle the reservation in it.
- **A dead job** is judged when it is read: `QUEUED` for 11 minutes or `RUNNING` for 16 reads as failed.
  Nothing sweeps the table.
- **Expiry.** Every read compares `expires_at` with the clock and answers "not found" past it, whatever
  DynamoDB has deleted. The bucket has a 7-day lifecycle rule and no versioning. The table has no
  point-in-time recovery, which would keep a student's sentence for up to 35 more days.
- **Ownership.** One function loads a job for a subject. Another owner's job, an expired job and an
  unknown id all return the same nothing, and the route gives the same 404.
- **Listing** an owner's jobs (`t04`) and removing them (`t03`) use an index on `owner` and `created_at`
  that holds keys only.

**Two deadlines need a ruling.** ADR-0021 lets no model call start that could not finish by minute 14.
Prod's `complex_reasoning` route allows one call 600 seconds and up to its set number of attempts, so
read literally no selection could start after minute 4 (Q3). And "at most 3 articles tried" does not
say whether a paywalled page counts (Q2).

### 3. How the route stays closed

- **In code.** `build_pilot_services`, the only composition root the deployed function has, sets
  `cutting` to `None`, always. With it `None`, `/cut` and everything under it answers 404 to everyone,
  the coach included, before the form is read. No environment variable, parameter or group opens it. A
  test builds the services from an environment holding every plausible variable and still finds `None`.
  `t03` changes that line, together with its caps, group and switch.
- **A gap this would otherwise fall into.** `RouteAccess.access_of` looks the request's path up among the
  route templates and falls back to "any signed-in user". A path with an id in it never matches its
  template, so `/cut/<id>/status` would silently get that fallback, whatever level it was registered
  with. I would add a rule for the whole `/cut` prefix, with a test shown failing first.
- **In AWS.** The Terraform gives the tub's function no new environment variable, and the tub's function
  is not redeployed for this work.
- **What remains.** Someone with AWS rights could write a record and invoke the worker by hand. No
  student account has any.

### 4. How the worker reuses the CLI's services

`find` is already a thin command over `debate_core`: `ClaimReader`, `FederatedSearchService`, then
`BatchCutService` over `ArticleFetch` and `CardService`, then `ExportService`. The worker composes the
same classes, in the same order, asking for one card.

- **A link** goes to `BatchCutService` as its one candidate, so it takes the same path without the
  sentence reading or the search.
- **The limits sit around the pipeline.** The 3-article limit, the 8-minute rule and the stage updates
  are a wrapper on the port that retrieves an article. The 14-minute rule is a wrapper on the model
  router. `BatchCutService` does not change.
- **The proof that it is one pipeline** is a test: the same recorded answers through the CLI's
  `find --cards 1` and through the worker give the same card, field by field.
- **Settings** come from one committed file, `config/cut_worker.toml`, the same in dev and prod. It names
  prod's routing file, no draft prompt, no AWS profile, `strict_links = true`, a 5 MB page limit, $0.75
  a run, and the four search providers ADR-0021 lists. Dev's profile can't be used: it names draft
  prompts and Anthropic routes.
- **At start-up** the worker refuses to run if `strict_links` is off, if a draft prompt is set, if
  Semantic Scholar is enabled, or if any route's provider is not Bedrock. The router is also given
  Bedrock's factory alone, so there is nothing to call another provider with.
- **Its role** signs every call through the default credential chain.
- **Its data directory** is a new temporary folder for each job, deleted when the job ends.

One limit: `debate_workers` may not import `debate_cli`, so the wiring (about ten small factories) is
written a second time. The services are not. Moving the CLI's wiring to a shared place would touch the
CLI's container, which this spec does not allow and I don't recommend here.

### 5. Every request made because of a student's link (ac6)

| Request | Host chosen by | Goes through |
|---|---|---|
| The name lookup for each hop | The link | The fetcher's resolver |
| `robots.txt`, and its redirects | The link | The address-checking fetcher |
| The page, its redirects and retries | The link | The address-checking fetcher |
| Crossref's record for the page's DOI | Fixed: `api.crossref.org` | **Its own HTTP client, no redirects followed (Q8)** |
| Bedrock, DynamoDB, S3, Parameter Store, logs | Fixed: AWS | The AWS SDK |

`ArticleService` has the only call to the fetcher. A search of the HTML and PDF extractors found nothing
that fetches a URL. The four search providers are not asked for a link job; for a sentence job each has
a fixed host and follows no redirect. RSS feeds, the one search source that does follow redirects, are
not in the worker.

The test runs a link job whole with the socket layer, httpx and botocore each failing on any use except
the fetcher's transport and named stand-ins. It is run first with a planted second client, to show that
it catches one.

`strict_links` applies to search results too. A result on an odd port is skipped like an unreadable one.

**One gap.** ADR-0021 refuses OpenCaselist, OpenEv, Tabroom and the team's own hosts by name. `t03` does
that when the link is submitted. Nothing refuses a link that *redirects* to one of them (Q9).

### 6. Terraform, roles, image and the operator's order

A new module, `infrastructure/modules/tub_cut`, called from dev and prod with the same files. It holds
the table, the bucket (no public access, TLS only), the ECR repository, the worker function (`arm64`,
2,048 MB, 900 s, concurrency 3, retries 0, event age 600 s, no URL), its log group, its role and its
parameters.

**The worker's role, whole:**

| Action | On |
|---|---|
| `dynamodb:GetItem`, `UpdateItem` | The job table |
| `s3:PutObject` | The result bucket's `jobs/*` |
| `bedrock:InvokeModel` | The inference profiles prod's routing file gives `complex_reasoning` and `high_volume`, and the models behind them only through those profiles |
| `ssm:GetParameter` | Each of its own parameters, by name |
| `logs:CreateLogStream`, `PutLogEvents` | Its own log group, and the audit group if Q12 is A |

**What the tub's role gains, whole:**

| Action | On |
|---|---|
| `dynamodb:GetItem`, `PutItem`, `UpdateItem` | The job table |
| `dynamodb:Query` | The table's owner index |
| `s3:GetObject` | The result bucket's `jobs/*` |
| `lambda:InvokeFunction` | The worker function |

Both are compared with a written table in `terraform test`, the way the tub's role is today, so an added
action or resource fails. Named assertions say the tub has no `bedrock` action, and the worker no
evidence bucket, no `cognito` action and no wildcard. The ARNs come from the routing file, so a
promotion changes them through a plan.

**The image** holds the wheels, `config/` and `prompts/`. The deploy script follows
`scripts/tub_deploy.sh`: build, push by digest, update the function, read the digest back. It then
invokes the worker with a job id that does not exist. That proves that the image starts and its settings
are valid, at no model cost.

**An empty repository must not break other plans.** The tub's module looks up its newest image, and
that lookup fails when there is none. Copied here, it would make every dev and prod plan fail from the
merge until the first push. `caselist_run` avoids this with a digest variable that is null at first, and
I would do the same (Q10).

**The operator's order, for dev. Each is its own block, none on a Wednesday (2026-12-23 is one):**

1. `v1-e39-t37`'s dev apply, if it has not been done, because it would otherwise appear in this plan.
2. Plan with no image digest. The PM reads it. Expected: the new resources, and the tub's **role policy**
   changed. Any line naming the tub's **function** is a stop.
3. Apply.
4. Put the keys in Parameter Store.
5. Push the worker's image.
6. Plan with the digest. The PM reads it. Expected: the worker function and its settings, nothing else.
7. Apply, then the deploy script's read-back.

Prod is the same, after the promotion.

**The tub's function is not redeployed in any step.** `dev` now carries `v1-e39-t35`'s index format 5,
which must not be deployed until the PM clears it. The runbook section opens with that, and
`scripts/tub_deploy.sh` appears nowhere in it.

### 7. The provider keys

| Key | Needed? | Without it |
|---|---|---|
| OpenAlex | Optional, recommended | About 100 searches a day instead of about 1,000 |
| api.data.gov (GovInfo) | Needed for GovInfo | GovInfo reports itself not configured; the others still run |
| Crossref contact email | Optional | Crossref's slower public pool |

There is no Semantic Scholar key, no Anthropic key, and no key for the Federal Register or Bedrock.

Each is a SecureString under `/debate-<env>-tub-cut/`. Terraform creates it with a placeholder and
ignores its value afterwards. The operator sets the value. The worker reads it after a job is claimed,
treats the placeholder as absent, and never puts it in an environment variable or a log.

### Questions for the PM

1. **The split.** (A) As in section 1, with a new `v1-e42-t08` for AWS. (B) One task, one pull request.
   (C) One task, two pull requests, the first merged `--partial`. **Recommend A:** you can review the job
   without the Terraform, and `t08` can wait on an apply without holding this task open.
2. **What counts as an article tried.** (A) Only one that was read and cut. At most 3 are cut, and at
   most 10 are fetched. (B) Every fetch counts. **Recommend A:** the ADR expects many publishers to
   refuse AWS addresses, so under B three refusals would end a job that has spent almost nothing. The
   8-minute rule and $0.75 still bound it.
3. **The 14-minute rule.** (A) Cut each call off at minute 14, and start none with under 120 seconds
   left. (B) Lower the route's 600-second limit for the worker, so a call can start until later. (C) The
   literal rule: no selection starts after minute 4. **Recommend A:** it keeps the ADR's intent, that
   nothing outlasts minute 14. A call cut off may still be billed, so that job's cost is recorded as
   unknown and `t03` keeps its full $0.75.
4. **The record** as in section 2: the hashed job id, transactions from the first day, no point-in-time
   recovery, and an owner index. **Recommend as stated.**
5. **The closed route.** (A) Registered, with services that are always `None`, so 404 for everyone.
   (B) Not registered until `t03`. **Recommend A:** `t02`'s tests exercise the real routes and gate, and
   `t03` changes one line. The prefix rule is part of A.
6. **The worker's settings.** (A) One committed file for both environments. (B) New sections in
   `dev.toml` and `prod.toml`. **Recommend A:** dev and prod must behave the same, and one file cannot
   drift.
7. **Topic and card type.** The tub's image has no `config/`, so it does not know the topics. (A) The
   worker checks the topic and fails the job before any call; `t04` decides how its picker gets the list.
   The record carries a card type, and any type is refused until prod has a typed prompt. (B) Put the
   list in the tub's image now. **Recommend A:** B is `t04`'s page, and needs a tub deploy.
8. **The Crossref lookup.** The link's page supplies the DOI, but the host is fixed. (A) Keep it as a
   named exception, with a test that its host never changes and it follows no redirect. (B) Send it
   through the address-checking transport too. (C) Leave it out of web jobs. **Recommend A:** your rule is
   about hosts the link chose, and this one it did not. C would give web cards worse cites than the CLI's.
9. **A redirect to a host refused by name.** (A) This task gives the fetcher a list of refused hosts,
   checked at every hop, and `t03` uses the same list at submission. (B) `t03` does both. (C) Submission
   only. **Recommend A:** the policy's E42 gate says these hosts are refused, and the fetcher is this
   task's package. I need the team's own host names; I would use `wfbdebate.com` and everything under it.
10. **Applying in two steps.** (A) A digest variable, null at first. (B) The tub's newest-image lookup.
    **Recommend A**, for the reason in section 6.
11. **Who deploys the worker.** (A) Extend the existing TubDeployer set with the worker's repository, its
    function's code, and invoking it for the read-back. (B) A new permission set. **Recommend A:** it is
    the same person and the same job. An invoke can only run a job already queued.
12. **The audit records.** No spec assigns ADR-0021's four new actions. (A) This task writes
    `cut-requested` from the tub and `cut-finished` from the worker, and `t04` writes the download and
    copy. The worker may then append to the audit group. (B) All four in `t04`. **Recommend A:** the
    policy requires them, and `t04` cannot reach the worker.
13. **Deleting a job.** `t04` lets a student delete one, but its packages leave out `infrastructure`, and
    the ADR gives the tub only reads on the bucket. (A) `t08` adds `DeleteItem` on the table and
    `DeleteObject` on `jobs/*` to the tub's role now, and the ADR's table is amended. (B) `t04` gains
    `infrastructure`. **Recommend B:** no permission is granted before the code that uses it.
14. **The keys.** (A) OpenAlex and api.data.gov, no contact email. (B) All three. (C) None at first.
    **Recommend A.** The email is a person's address sent with every lookup, so it is the coach's choice.
15. **Packages to add to this spec.** Root `pyproject.toml` (its import rules forbid `debate_workers` the
    libraries it now needs), `packages/debate_workers/pyproject.toml`, `uv.lock`, `tests/architecture`,
    `docs/data/tub-audit-record.schema.json` if Q12 is A, and `tests/smoke` if you want a closed-route
    check there. **Recommend all of them.** You said to leave `docs/data` alone for `v1-e09-t36`; this is
    one file in it that `t36` should not touch, so please confirm.
16. **The affected set.** Changing a package's `pyproject.toml` or `uv.lock` selects the whole suite, and
    the script then runs nothing. (A) I run the full affected set on the last commit before those two
    files change, then the worker's and the always-run tests after it, and the pull request's CI runs
    everything. (B) The operator runs the whole selection once. **Recommend A**, as you ruled for `t07`.

## PM rulings (2026-12-22)

All sixteen questions were ruled as recommended, with conditions. The conditions, in short:

* **Q1.** `v1-e42-t08` filed on this branch with ac3 and ac5. `t03` depends on both.
* **Q2.** 3 cut, 10 fetched. ADR-0021 (1) item 9 amended.
* **Q3.** No new article after minute 8. A repair call follows the same rule. An unknown cost is recorded
  as unknown, never as 0.
* **Q4.** As stated. In `t08`, result objects are gone within days of day 7, older versions included.
* **Q5.** A path under `/cut` never falls back to "any signed-in user", and answers exactly as an unknown
  page does until `t03`, for the coach too.
* **Q6.** The settings file holds nothing of one environment. Table, bucket and parameter names come from
  the function's environment.
* **Q8.** ac6 names the exception. A hostile DOI reaches only `api.crossref.org`, and no redirect is followed.
* **Q9.** The team's hosts are `wfbdebate.com` and `wfbdebate.org`, with their subdomains. Whole labels,
  ignoring case and a trailing dot. Off for the CLI unless configured.
* **Q12.** No audit record or log line holds the sentence, the link, the title or any card text.
* **Q13.** B: the PM amends `t04`. The ADR's table is amended here.
* **Q14.** No contact email. The coach stores the keys himself.
* **Q15.** In `docs/data`, only `tub-audit-record.schema.json`.
* **Q16.** After the last code change: `debate_workers` and `debate_api` in full, every `debate_core` and
  `debate_cli` file covering the change, and the always-run group with `tests/architecture`, each to the end
  under `hard_stop.py 600`. This replaces the brief's affected-set line. The whole selection is left to CI.

`v1-e39-t37`'s dev apply was done on 2026-12-22 (10,240 MB read back). Its prod apply is pending.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
