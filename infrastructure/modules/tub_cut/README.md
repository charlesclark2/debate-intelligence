# `tub_cut` module

One environment's cut worker: the Lambda function that cuts one card for a student's request on the tub,
the table its jobs are in and the bucket their results go to. Spec:
[`v1-e42-t08-the-cut-worker-in-aws`](../../../plan_specs/v1/e42-student-web-card-cutting/t08-the-cut-worker-in-aws.yaml).
Decision: [ADR-0021](../../../docs/adr/0021-students-cut-a-card-on-the-tub.md). Operator steps:
[docs/runbooks/cut-worker.md](../../../docs/runbooks/cut-worker.md). The code is
[`packages/debate_workers`](../../../packages/debate_workers/README.md).

Called once from [`envs/dev`](../../envs/dev/tub_cut.tf) and once from
[`envs/prod`](../../envs/prod/tub_cut.tf), by the same file.

## What it creates

Everything is named `debate-<env>-tub-cut`, but for the bucket, `debate-<env>-tub-cuts-<suffix>`.

| File | Resources | Why it is the way it is |
|---|---|---|
| `main.tf` | Names and ARNs; the image repository | Every ARN a policy names is built from its name, so a first plan shows both roles in full. The last five images are kept |
| `job_table.tf` | The job table and its one index | On demand. `expires_at` is the TTL attribute, and there is no point-in-time recovery, so an expired job is gone. The index is owner, then `created_at`, and holds keys only: no sentence, link or cost |
| `result_bucket.tf` | The result bucket | Private, TLS only, objects expired at 90 days, as long as a job's record is kept. Versioning is off, and a rule still expires an older version after a day, in case someone turns it on |
| `parameters.tf` | The three provider keys' SecureStrings | Written with a placeholder through `value_wo`, so the key the coach stores never enters state |
| `worker_role.tf` | The worker's role | ADR-0021's permissions table, exactly. No evidence bucket and no Cognito. It appends to the audit log and does nothing else to it |
| `worker_function.tf` | The function, its event settings and its log | arm64, 2,048 MB, 900 s, reserved concurrency 3, no retry, an event dropped after 600 s. No URL and no trigger |

The tub's own grants on these, and TubDeployer's, are [`evidence_search`](../evidence_search/)'s, from the
`tub_access` output.

## Three things to keep

- **`image_digest` holds the function back.** Null creates everything else. Once it is set, a plan without
  it destroys the function. The deploy script moves the function to later images, which Terraform ignores.
- **`value_wo_version` stays 1, and nothing else about a key's parameter changes but its tags.** Raising
  the version writes the placeholder over the coach's key, and any other change sends an empty value. The
  description is ignored for that reason.
- **No `DEBATE_` variable in the function's environment.** How a cut runs is `config/cut_worker.toml`'s, in
  the image. `packages/debate_workers/tests/test_cut_worker_image.py` fails on one.

## Tests

`terraform -chdir=infrastructure/modules/tub_cut test` runs `tests/tub_cut.tftest.hcl` under a mocked
provider: the worker's role entry by entry, the index, the expiry, the function's settings and environment,
the parameters, and what the deployer and the tub are given. `tests/scripts/test_tub_cut_module.py` covers
what a mock cannot show, such as the absence of a function URL. `scripts/terraform_checks.sh` runs the first.
