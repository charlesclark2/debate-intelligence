# The worker's function (ADR-0021 (1) 1 and 3): one job a run, started by the tub's asynchronous invoke
# and by nothing else. It has no URL, no trigger and no permission for another account or service.
#
# It exists once var.image_digest names a pushed image. scripts/tub_cut_deploy.sh moves it to later
# images, and Terraform ignores them.

locals {
  create_function = var.image_digest != null

  # Where packages/debate_workers/Dockerfile puts config/ and prompts/.
  image_files_root = "/opt/cut-worker"
}

# Named debate-<env>-..., not /aws/lambda/..., so that ADR-0010's debate-prod-* deny reaches it. It holds
# job ids, stages and codes, never a sentence, a link or a word of a card (debate_workers.worker_logging).
#
# tflint-ignore: aws_resource_missing_tags
resource "aws_cloudwatch_log_group" "worker" {
  name              = local.log_group_name
  retention_in_days = 30
}

# tflint-ignore: aws_resource_missing_tags
resource "aws_lambda_function" "worker" {
  count = local.create_function ? 1 : 0

  function_name = local.function_name
  description   = "The ${var.environment} cut worker: cuts one card for a job the tub queued (ADR-0021)."
  role          = aws_iam_role.worker.arn

  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.worker.repository_url}@${var.image_digest}"
  architectures = ["arm64"]

  memory_size                    = 2048
  timeout                        = 900
  reserved_concurrent_executions = 3

  logging_config {
    log_format = "Text"
    log_group  = aws_cloudwatch_log_group.worker.name
  }

  # Names, never a value: the worker reads the keys from Parameter Store once it has claimed a job.
  # How a cut runs is config/cut_worker.toml's, in the image, and no variable can change it. So there is
  # no DEBATE_ variable here, and one would be ignored.
  environment {
    variables = {
      TUB_CUT_TABLE                      = local.table_name
      TUB_CUT_RESULT_BUCKET              = local.bucket_name
      TUB_AUDIT_LOG_GROUP                = var.audit_log_group_name
      TUB_CUT_OPENALEX_KEY_PARAMETER     = local.provider_key_names["openalex-key"]
      TUB_CUT_API_DATA_GOV_KEY_PARAMETER = local.provider_key_names["api-data-gov-key"]
      TUB_CUT_ANTHROPIC_KEY_PARAMETER    = local.provider_key_names["anthropic-key"]
      TUB_CUT_FILES_ROOT                 = local.image_files_root
    }
  }

  lifecycle {
    ignore_changes = [image_uri]
  }

  # Its grants exist before it first runs.
  depends_on = [aws_iam_role_policy.worker]
}

# A repeated job would spend again, so Lambda never retries one. The worker's claim stops a second
# delivery of the same event, which Lambda does not rule out.
resource "aws_lambda_function_event_invoke_config" "worker" {
  count = local.create_function ? 1 : 0

  function_name                = aws_lambda_function.worker[0].function_name
  maximum_retry_attempts       = 0
  maximum_event_age_in_seconds = 600
}
