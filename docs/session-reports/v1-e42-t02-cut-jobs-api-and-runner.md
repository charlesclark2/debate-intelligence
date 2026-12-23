# Session report: v1-e42-t02-cut-jobs-api-and-runner

| | |
|---|---|
| Task | `v1-e42-t02-cut-jobs-api-and-runner` — A cut job: the tub accepts a sentence or a link, runs find and cut in a worker, and keeps the result |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t02-cut-jobs-api-and-runner.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t02-cut-jobs-api-and-runner.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t02-cut-jobs-api-and-runner` |
| Session status | COMPLETE |

## Summary

The cut job exists in code: its record, its worker and its two routes. The worker cuts the same card
`debate-research find` cuts, shown by running both on the same recorded pages. **No student or coach can
start a job**: every path under `/cut` answers exactly as an unknown page does until `v1-e42-t03`. Nothing
is in AWS yet; that is `v1-e42-t08`, filed here.

ac1, ac2, ac4 and ac6 pass. ac6's "as it is deployed" is shown on the committed settings and the real
worker; `t08` tests the deployed function's own environment.

**The whole test selection was left to CI, which must be green before the merge.** A new field in
`settings.py`, which the root `conftest.py` imports, makes the affected set the whole selection, as do the
worker's `pyproject.toml` and `uv.lock`. Ruling 16's runs
all passed at the last code change: [the runs](#the-runs-under-ruling-16).

One thing to check: two of the six refused hosts rest on my memory, not on the repository
([the list](#the-hosts-a-web-cut-refuses-ruling-9)).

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

| Node | Status | Notes |
|---|---|---|
| `cut-jobs-api-and-runner` | PASS | The node's command: `uv run pytest packages/debate_api/tests packages/debate_workers/tests -k cut_job` → 168 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a sentence and a link each reach a verified card or a named failure | PASS | `test_cut_job_worker.py` runs the real worker over recorded pages: a sentence and a link each end with a VERIFIED card, and a paywall, a refused link, a dead search, the spending limit and a silent model each end with their own code. `test_cut_job_runner.py` covers the rest. `test_cut_job_parity.py`: same model calls and same card as `find --cards 1`, on four sets of pages |
| ac2: a student reads only their own jobs | PASS | `test_someone_elses_cut_job_answers_exactly_as_one_that_does_not_exist`, for a student and the coach: status, body and headers equal those of an unknown id and an unknown page |
| ac4: second delivery, non-Bedrock route, 7 days | PASS | A second delivery reads no key, searches nothing, calls no model. A worker whose routing file names another provider does not start, and its job stays queued. A job is readable a second before day 7 and unknown at it |
| ac6: strict links, and one way out for a link's requests | PASS | `test_cut_job_requests.py` runs a link job whole on the fetcher's own connection pool, with DNS, sockets, httpx, urllib, urllib3 and subprocesses all refused and recorded. Each of five planted second clients is caught. `test_cut_job_settings.py`: no variable or `.env` turns `strict_links` off. `test_crossref_doi.py`: 17 hostile DOIs reach only `api.crossref.org`, and five redirect statuses are not followed |
| Node: cut job tests pass | PASS | As above |

ac3 and ac5 moved to `v1-e42-t08` (ruling 1).

### Tests shown failing first

Each group was first run against code that refuses nothing.

| Tests | Against permissive code | Against the real code |
|---|---|---|
| Refused hosts and the fetcher | 9 failed, 178 passed | 187 passed |
| The three AWS adapters and the store contract | 14 failed, 24 passed | 38 passed |
| Record, limits, service and runner | 64 failed, 39 passed | 103 passed |
| Audit record and its schema | 13 failed, 89 passed; on the old schema 5 failed, 97 passed | 102 passed |
| Hostile DOIs | 9 failed, 38 passed | 47 passed |
| The worker's settings file, unchecked and open to a variable | 15 failed, 22 passed | 37 passed |
| Any provider's route allowed | 2 failed, 30 passed | 32 passed |
| Every library's log lines kept | 5 failed, 38 passed | 43 passed |
| Links not strict, no host refused | 14 failed, 55 passed | 69 passed |
| The fetcher's address check ignored | 10 failed, 30 passed | 40 passed |
| `/cut` open to any signed-in user | 20 failed, 427 passed | 447 passed |

A further 16 single changes were each made and undone. Fourteen were caught at once. Two were not, and both
were gaps in my tests:

* A second delivery that ran the job again passed, because the stand-in failed before the spending. It now
  works and is counted, and the change fails.
* The parity test did not notice a missing page-metadata reader. It now runs on four sets of pages and
  still does not, because the cards come out the same. The five planted-client tests do notice it.

### The runs under ruling 16

After the last code change (`44537c5`), rebased onto `origin/dev` at `6443216`, each to the end under
`hard_stop.py 600`:

| Run | Result |
|---|---|
| `packages/debate_workers/tests` and `packages/debate_api/tests`, whole | 1,397 passed |
| `debate_core` and `debate_cli`: the 167 files covering the change, in two halves | 2,710 and 3,112 passed |
| `tests/`: 135 files, the always-run group and all of `tests/architecture` among them | 4,370 passed |
| The slow tests of all these files (`scripts/ci_slow_tests.py`) | 42 passed |

Earlier tries found two things, both now fixed:

* **The race test failed once in 5,822.** Four deliveries at once gave the job to two. The fault was in the
  stand-in: moto checks a condition and then writes, with nothing held between, where DynamoDB does both as
  one step for an item. The test now sends moto one whole request at a time, in the worst order. It passed
  150 repeats, and a claim that reads first and writes second fails it.
* **`test_exposure.py` did not know the two new routes.** It does now, and a new test holds that no answer
  about a cut job may be stored by a browser, open or closed. Taking the header off `/cut` fails both.

The 167 files as one run were stopped at 600 seconds with 97% done and nothing failed, so they were split.
The few slow tests CI leaves to validate-dev were left out here too.

The files were chosen by the affected-tests script with `settings.py` and the package files left out, plus
every test file that names the HTTP settings, a profile or `config show`.

Other checks, whole project: `ruff check`, `ruff format --check`, `pyright` (0 errors), `lint-imports` (24 kept,
0 broken), `check_thin_handlers.py`, `validate_specs.py`, `docs_index.py --check-descriptions`,
`check_links.py` and `check_command_blocks.py` all pass.

## The places the pipeline fetches from (ac6)

| Request | Whose choice the host is | How it goes |
|---|---|---|
| Name lookup, `robots.txt`, the page, its redirects and retries | The link's, or a search result's | The address-checking fetcher, strict, with the refused hosts |
| The page's DOI at Crossref (the named exception) | Fixed: `api.crossref.org` | Its own client, no redirect followed |
| OpenAlex, Crossref, Federal Register, GovInfo | Fixed | Each provider's client. A link job asks none |
| DynamoDB, S3, Parameter Store, CloudWatch Logs, Bedrock | Fixed: AWS | The AWS SDK, as the worker's role |

The topic decides which government providers are asked, as in the CLI. The military AI topic also names
`crs`, which is not one of ADR-0021's four, so a web cut does not ask it.

## The hosts a web cut refuses (ruling 9)

Each with every subdomain, matched on whole labels, ignoring case and a trailing dot, at every redirect.

| Host | Whose | Where I got it |
|---|---|---|
| `opencaselist.com` | OpenCaselist, its API and OpenEv | The repository |
| `tabroom.com` | Tabroom | The repository |
| `wfbdebate.com`, `wfbdebate.org` | The team | Ruling 9 |
| `opencaselist.paperlessdebate.com` | OpenCaselist's older address | **My memory. Please confirm** |
| `debatecoaches.org` | OpenEv's and the caselists' older addresses | **My memory. Please confirm** |

The list is `debate_core.domain.refused_link_hosts`. The CLI refuses none of them unless
`http.refused_hosts` is set.

**OpenAlex's limits (ruling 14).** About 100 searches a day without a key and about 1,000 with one. The
source is the description of `providers.openalex_api_key` in `settings.py`, from the PM's ruling of
2026-10-21. I did not check it against OpenAlex's own pages.

## Files changed

* **`debate_core/application/cut_jobs/`**, `ports/cut_jobs.py`: the record, the limits, the runner, the
  service the tub calls, and the worker's settings.
* **`debate_core/integrations/cut_jobs/`**: DynamoDB, S3 and Lambda-invoke adapters.
* **`debate_core/domain/refused_link_hosts.py`**, `http_fetcher.py`, `settings.py`: hosts refused by name.
* **`debate_core/application/tub/audit.py`** and `docs/data/tub-audit-record.schema.json`: `cut-requested`
  and `cut-finished`.
* **`debate_core/testing/`**: the in-memory stand-ins and the store's contract tests.
* **`debate_workers`**: the wiring, the entry point, the log and the dependencies.
* **`debate_api`**: the two routes, and the rule for every path under `/cut`.
* **`config/cut_worker.toml`**: how a web cut runs, in dev and prod alike.
* **`pyproject.toml`**, `tests/architecture`: the worker's import rules, with 12 planted violations.
* **Specs and ADR-0021**: the rulings, and `v1-e42-t08`.

## Deviations from the spec

1. **No smoke check.** Ruling 15 allowed one in `tests/smoke`. Those checks are signed out, and signed out
   a closed route and an open one both ask for a sign-in, so it could never fail. The API's own tests
   compare every method and eleven paths with an unknown page.
2. **The status route carries the card as JSON**, as the spec says. `v1-e42-t04` may prefer to build its
   page from the service and drop it.

## Decisions and assumptions

* **A cut that cannot be audited is not started**, as with a download. If the worker cannot be started
  either, the job fails at once and nothing is spent.
* **`cut-finished` is the worker's alone.** A job that never started, or whose worker was stopped by AWS,
  has a `cut-requested` record and no `cut-finished`. `v1-e42-t03` should count such a job's reservation as
  spent.
* **An unknown cost** is `cut_cost_unknown: true` in the audit record and no figure anywhere. Any call that
  was cut off, or that got no answer, makes it unknown.
* **A provider key that is missing or still a placeholder** is a warning in the log. The search goes on:
  OpenAlex allows fewer, and GovInfo is not asked.
* **The worker's log keeps only its own lines.** Libraries write addresses and quote what they refuse, so
  their lines and every traceback are dropped. A failure is logged as an exception's type and place. That
  makes a strange failure harder to diagnose, and is the price of ruling 12.
* **The CLI's wiring is written a second time** in the worker, because one delivery package may not import
  another. The services are not. The parity test holds the two together.
* **An existing bug fixed on the way:** a link with no usable host raised an httpx error out of the
  fetcher. It is now a transport error like any other.

## Operator follow-ups

Confirm the two hosts marked in [the list](#the-hosts-a-web-cut-refuses-ruling-9). Nothing to apply or deploy. The Terraform, the image, the keys and the runbook are `v1-e42-t08`'s, and it says
first that no step redeploys the tub's function while the search index's format 5 waits for the PM.

## Follow-up work

* **`v1-e42-t03`** opens the routes by building `PilotServices.cutting` with who may cut. Until then the
  composition root always leaves it empty. Its reservation joins the same transaction as the job.
* **`v1-e42-t04`** needs an index on the job's `owner` to list a student's jobs, and the delete permission
  (ruling 13).
* **`v1-e42-t08`** as filed, with the worker's handler, read-back answer and environment now named in it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-22

**Notes:** Reviewed from the report. ac1, ac2, ac4 and ac6 pass as ruled 2026-12-22 (Q1-16). ac3 and ac5 moved to v1-e42-t08 by ruling 1, so this task closes complete. The runs under ruling 16 are after the last code change and on dev's current head, so no sync is needed. The whole selection is left to CI, as ruled: CI must be green before the merge. Deviations 1 and 2 are accepted. The split of the 167 files into two runs and the race test's one-request-at-a-time stand-in are accepted. The refused-host list stands, with opencaselist.paperlessdebate.com and debatecoaches.org kept: refusing an old address costs nothing. A job with cut-requested and no cut-finished counts as spent in v1-e42-t03. The owner index approved in ruling 4 is needed by v1-e42-t03 as well as v1-e42-t04, because `tub users remove` deletes an account's jobs; it belongs in v1-e42-t08's table.
