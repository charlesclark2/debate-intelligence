# debate_workers

Job handlers that run outside a request. The first is the tub's cut worker (`v1-e42-t02`, ADR-0021): a
Lambda function that takes one cut job's id, claims the job, runs the CLI's own find and cut services from
`debate_core`, and keeps the verified card.

* `cut_handler.py`: the function's entry point, `debate_workers.cut_handler.handler`.
* `container.py`: the composition root, the only module here that builds an adapter.
* `configuration.py`: the names its environment gives it (`v1-e42-t08` sets them).
* `worker_logging.py`: its log, which holds its own lines and no library's.

An arXiv paper's cite comes from its abstract page, as `cut`'s does (`v1-e42-t33`). The worker reads no other page for a cite.

How a cut runs is `config/cut_worker.toml`, the same in dev and prod.

`Dockerfile` is the image, built and deployed by `scripts/tub_cut_deploy.sh` (`v1-e42-t08`,
[the runbook](../../docs/runbooks/cut-worker.md)). Its table, bucket, role and function are
[`infrastructure/modules/tub_cut`](../../infrastructure/modules/tub_cut/README.md).

SQS and Step Functions workers for the other jobs are planned in
`plan_specs/v2/e13-async-jobs/t02-sqs-workers.yaml`.
