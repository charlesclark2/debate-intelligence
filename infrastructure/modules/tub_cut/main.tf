# One environment's cut worker: the function that cuts a card for a student's request on the tub, the
# table its jobs are in and the bucket their results go to. Decision: ADR-0021 (1). Spec:
# v1-e42-t08-the-cut-worker-in-aws. The code is v1-e42-t02's, in packages/debate_workers.
#
# Called once from infrastructure/envs/dev and once from infrastructure/envs/prod. It hard-codes no
# account id or region.
#
#   main.tf             the names and ARNs, and the image repository
#   job_table.tf        the job table and its one index
#   result_bucket.tf    the result bucket, its seven-day expiry and its TLS-only policy
#   parameters.tf       the two provider keys' parameters
#   worker_role.tf      the worker's role, whole
#   worker_function.tf  the function, its log group and its event settings
#
# What the tub's own function and its deployer may do to these is ../evidence_search's to grant, from
# `tub_access` (outputs.tf).
#
# **Every ARN a policy names is built from the name here,** not read from the resource. A new
# resource's ARN is unknown until it is applied, and one unknown value makes a plan print the whole
# policy as "(known after apply)". Built from names, both roles are readable in the plan the PM reads
# before anything is applied (ac1). The tests hold each name to its resource's.
#
# Applies and deploys are operator-run (docs/runbooks/cut-worker.md).

data "aws_region" "current" {}

data "aws_caller_identity" "current" {}

data "aws_partition" "current" {}

locals {
  partition  = data.aws_partition.current.partition
  region     = data.aws_region.current.name
  account_id = data.aws_caller_identity.current.account_id

  # scripts/tub_cut_deploy.sh derives the function's and the repository's name on its own, so a deploy
  # never reads Terraform state. Renaming either is a change to the script too.
  table_name        = var.name_prefix
  owner_index_name  = "owner-created-at"
  bucket_name       = "${var.name_prefix}s-${var.bucket_suffix}"
  repository_name   = var.name_prefix
  function_name     = var.name_prefix
  log_group_name    = var.name_prefix
  worker_role_name  = var.name_prefix
  parameter_path    = "/${var.name_prefix}"
  result_key_prefix = "jobs/"

  table_arn       = "arn:${local.partition}:dynamodb:${local.region}:${local.account_id}:table/${local.table_name}"
  bucket_arn      = "arn:${local.partition}:s3:::${local.bucket_name}"
  job_objects_arn = "${local.bucket_arn}/${local.result_key_prefix}*"
  repository_arn  = "arn:${local.partition}:ecr:${local.region}:${local.account_id}:repository/${local.repository_name}"
  function_arn    = "arn:${local.partition}:lambda:${local.region}:${local.account_id}:function:${local.function_name}"
  log_groups_arn  = "arn:${local.partition}:logs:${local.region}:${local.account_id}:log-group"

  repository_images_kept = 5
}

# Terraform owns the configuration and scripts/tub_cut_deploy.sh the code, as for the tub. Tags are
# mutable because nothing runs by tag.
#
# Tagged through the calling root's provider `default_tags`, which tflint cannot see from here.
# tflint-ignore: aws_resource_missing_tags
resource "aws_ecr_repository" "worker" {
  name                 = local.repository_name
  image_tag_mutability = "MUTABLE"
  force_delete         = false

  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "worker" {
  repository = aws_ecr_repository.worker.name

  policy = jsonencode({
    rules = [
      {
        rulePriority = 1
        description  = "Keep the last ${local.repository_images_kept} images."
        selection = {
          tagStatus   = "any"
          countType   = "imageCountMoreThan"
          countNumber = local.repository_images_kept
        }
        action = { type = "expire" }
      },
    ]
  })
}
