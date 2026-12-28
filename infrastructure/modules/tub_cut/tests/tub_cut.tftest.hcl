# Offline tests for the tub_cut module, the cut worker of ADR-0021 (v1-e42-t08).
#
# `mock_provider "aws"` means no credentials, no network and no AWS account.
#
#   terraform -chdir=infrastructure/modules/tub_cut init -backend=false
#   terraform -chdir=infrastructure/modules/tub_cut test
#
# What these runs hold the module to, and the spec criterion each serves:
#
#   ac2  the worker's role entry by entry, against ADR-0021's table written out by hand: no evidence
#        bucket, no Cognito, no Query, and the audit log appended to and nothing else. The tub's half
#        is in ../evidence_search/tests, which takes the ARNs `tub_access` is held to here.
#   ac3  the function's environment is six names, and no DEBATE_ variable.
#   ac4  the result bucket's lifecycle and versioning.
#   ac6  the job table's one index: owner, then created_at, keys only.

mock_provider "aws" {
  mock_data "aws_region" {
    defaults = {
      name = "us-east-1"
    }
  }

  mock_data "aws_caller_identity" {
    defaults = {
      account_id = "111122223333"
    }
  }

  mock_data "aws_partition" {
    defaults = {
      partition = "aws"
    }
  }

  mock_resource "aws_ecr_repository" {
    defaults = {
      repository_url = "111122223333.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub-cut"
    }
  }

  mock_resource "aws_iam_role" {
    defaults = {
      arn = "arn:aws:iam::111122223333:role/debate-dev-tub-cut"
    }
  }
}

variables {
  name_prefix          = "debate-dev-tub-cut"
  environment          = "dev"
  bucket_suffix        = "a7508de8"
  audit_log_group_name = "debate-dev-tub-audit"
  routing_file         = "../../../config/model_routing.prod.yaml"
  image_digest         = "sha256:00000000000000000000000000000000000000000000000000000000000000aa"

  # Not a module input: the worker's role, written out by hand from ADR-0021's permissions table.
  expected_worker_role = {
    "dynamodb:GetItem"    = ["arn:aws:dynamodb:us-east-1:111122223333:table/debate-dev-tub-cut"]
    "dynamodb:UpdateItem" = ["arn:aws:dynamodb:us-east-1:111122223333:table/debate-dev-tub-cut"]
    "s3:PutObject"        = ["arn:aws:s3:::debate-dev-tub-cuts-a7508de8/jobs/*"]
    "bedrock:InvokeModel" = [
      "arn:aws:bedrock:us-east-1:111122223333:inference-profile/us.anthropic.claude-sonnet-4-6",
      "arn:aws:bedrock:us-east-1:111122223333:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0",
      "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-sonnet-4-6",
      "arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-sonnet-4-6",
      "arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-sonnet-4-6",
      "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
      "arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
      "arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-haiku-4-5-20251001-v1:0",
    ]
    "ssm:GetParameter" = [
      "arn:aws:ssm:us-east-1:111122223333:parameter/debate-dev-tub-cut/openalex-key",
      "arn:aws:ssm:us-east-1:111122223333:parameter/debate-dev-tub-cut/api-data-gov-key",
      "arn:aws:ssm:us-east-1:111122223333:parameter/debate-dev-tub-cut/anthropic-key",
    ]
    "logs:CreateLogStream" = [
      "arn:aws:logs:us-east-1:111122223333:log-group:debate-dev-tub-audit:*",
      "arn:aws:logs:us-east-1:111122223333:log-group:debate-dev-tub-cut:*",
    ]
    "logs:PutLogEvents" = [
      "arn:aws:logs:us-east-1:111122223333:log-group:debate-dev-tub-audit:*",
      "arn:aws:logs:us-east-1:111122223333:log-group:debate-dev-tub-cut:*",
    ]
  }
}

# ---------------------------------------------------------------------------------------------
# ac2: the worker's role
# ---------------------------------------------------------------------------------------------

run "worker_role_is_the_adr_table_entry_by_entry" {
  assert {
    condition = {
      for action in distinct(flatten([
        for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement : flatten([statement.Action])
      ])) :
      action => toset(flatten([
        for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement :
        flatten([statement.Resource]) if contains(flatten([statement.Action]), action)
      ]))
      } == {
      for action, resources in var.expected_worker_role : action => toset(resources)
    }
    error_message = "The worker's role must grant exactly ADR-0021's table: read and update the job table, write jobs/ in the result bucket, call the routed models, read its two keys, append to the audit log and its own log."
  }

  assert {
    condition = alltrue([
      for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement :
      statement.Effect == "Allow" && !contains(flatten([statement.Resource]), "*") &&
      alltrue([for action in flatten([statement.Action]) : !strcontains(action, "*")])
    ])
    error_message = "The worker's policy is an allow-list with no wildcard action and no statement on every resource."
  }

  assert {
    condition = length([
      for action in flatten([
        for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement : flatten([statement.Action])
      ]) : action
      if startswith(action, "cognito") || startswith(action, "kms:") || startswith(action, "lambda:") || contains(["dynamodb:Query", "dynamodb:Scan"], action)
    ]) == 0
    error_message = "The worker has no Cognito, key or invoke permission, and may not query or scan the job table or its index."
  }

  assert {
    condition = length([
      for resource in flatten([
        for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement : flatten([statement.Resource])
      ]) : resource
      if strcontains(resource, "evidence") || (startswith(resource, "arn:aws:s3:::") && !startswith(resource, "arn:aws:s3:::debate-dev-tub-cuts-a7508de8/jobs/"))
    ]) == 0
    error_message = "The worker reaches no evidence bucket: its only S3 resource is jobs/ in the result bucket."
  }

  assert {
    condition = toset(flatten([
      for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement : flatten([statement.Action])
      if anytrue([for resource in flatten([statement.Resource]) : strcontains(resource, "debate-dev-tub-audit")])
    ])) == toset(["logs:CreateLogStream", "logs:PutLogEvents"])
    error_message = "The worker may append to the audit log and do nothing else to it (Q12)."
  }

  assert {
    # A model is reachable only through a routed profile: the grant on the models themselves carries
    # the condition, and names both profiles and no other.
    condition = [
      for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement :
      try(toset(statement.Condition.StringEquals["bedrock:InferenceProfileArn"]), toset([]))
      if anytrue([for resource in flatten([statement.Resource]) : strcontains(resource, "::foundation-model/")])
      ] == [toset([
        "arn:aws:bedrock:us-east-1:111122223333:inference-profile/us.anthropic.claude-sonnet-4-6",
        "arn:aws:bedrock:us-east-1:111122223333:inference-profile/us.anthropic.claude-haiku-4-5-20251001-v1:0",
    ])]
    error_message = "The models behind the profiles may be called only through the routed profiles (bedrock:InferenceProfileArn)."
  }
}

run "worker_role_has_no_other_grant" {
  assert {
    condition = (
      aws_iam_role_policies_exclusive.worker.role_name == aws_iam_role.worker.name &&
      aws_iam_role_policies_exclusive.worker.policy_names == toset([aws_iam_role_policy.worker.name]) &&
      aws_iam_role_policy_attachments_exclusive.worker.role_name == aws_iam_role.worker.name &&
      length(aws_iam_role_policy_attachments_exclusive.worker.policy_arns) == 0
    )
    error_message = "The role's one inline policy is its only policy: any other, managed or inline, is removed at the next apply."
  }

  assert {
    condition = (
      length(jsondecode(aws_iam_role.worker.assume_role_policy).Statement) == 1 &&
      jsondecode(aws_iam_role.worker.assume_role_policy).Statement[0].Principal == { Service = "lambda.amazonaws.com" } &&
      jsondecode(aws_iam_role.worker.assume_role_policy).Statement[0].Condition.StringEquals["aws:SourceAccount"] == "111122223333"
    )
    error_message = "Only Lambda, in this account, may assume the worker's role."
  }

  assert {
    condition     = aws_lambda_function.worker[0].role == aws_iam_role.worker.arn
    error_message = "The worker's function must run as this role."
  }
}

run "a_route_on_another_provider_or_one_a_cut_never_calls_is_not_granted" {
  variables {
    routing_file = "tests/routing_files/a_route_on_another_provider.yaml"
  }

  assert {
    condition = toset(flatten([
      for statement in jsondecode(aws_iam_role_policy.worker.policy).Statement :
      flatten([statement.Resource]) if contains(flatten([statement.Action]), "bedrock:InvokeModel")
      ])) == toset([
      "arn:aws:bedrock:us-east-1:111122223333:inference-profile/us.anthropic.claude-haiku-example",
      "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-haiku-example",
      "arn:aws:bedrock:us-east-2::foundation-model/anthropic.claude-haiku-example",
      "arn:aws:bedrock:us-west-2::foundation-model/anthropic.claude-haiku-example",
    ])
    error_message = "The worker is granted the Bedrock profiles of complex_reasoning and high_volume, the two routes a cut calls, and no other."
  }
}

# ---------------------------------------------------------------------------------------------
# ac6, and the table
# ---------------------------------------------------------------------------------------------

run "job_table_has_one_index_of_keys_by_owner_then_created_at" {
  assert {
    condition     = length(aws_dynamodb_table.jobs.global_secondary_index) == 1 && length(aws_dynamodb_table.jobs.local_secondary_index) == 0
    error_message = "The job table has exactly one index."
  }

  assert {
    condition = [
      for index in aws_dynamodb_table.jobs.global_secondary_index : [index.name, index.hash_key, index.range_key]
    ] == [["owner-created-at", "owner", "created_at"]]
    error_message = "The index's partition key is owner and its sort key is created_at."
  }

  assert {
    condition = alltrue([
      for index in aws_dynamodb_table.jobs.global_secondary_index :
      index.projection_type == "KEYS_ONLY" && length(coalesce(index.non_key_attributes, [])) == 0
    ])
    error_message = "The index holds keys only, so no sentence, link or cost is copied into it."
  }

  assert {
    condition = {
      for attribute in aws_dynamodb_table.jobs.attribute : attribute.name => attribute.type
    } == { pk = "S", sk = "S", owner = "S", created_at = "N" }
    error_message = "owner is a string and created_at a number, as the store writes them."
  }
}

run "job_table_is_on_demand_expires_its_items_and_keeps_no_backup" {
  assert {
    condition = (
      aws_dynamodb_table.jobs.name == "debate-dev-tub-cut" &&
      aws_dynamodb_table.jobs.hash_key == "pk" &&
      aws_dynamodb_table.jobs.range_key == "sk" &&
      aws_dynamodb_table.jobs.billing_mode == "PAY_PER_REQUEST"
    )
    error_message = "The job table is debate-<env>-tub-cut, on demand, keyed by pk and sk."
  }

  assert {
    condition     = aws_dynamodb_table.jobs.ttl[0].attribute_name == "expires_at" && aws_dynamodb_table.jobs.ttl[0].enabled
    error_message = "The table's TTL attribute is expires_at."
  }

  assert {
    condition     = !aws_dynamodb_table.jobs.point_in_time_recovery[0].enabled && !coalesce(aws_dynamodb_table.jobs.stream_enabled, false)
    error_message = "No point-in-time recovery and no stream: either would keep a student's sentence past its 90 days (Q4)."
  }
}

# ---------------------------------------------------------------------------------------------
# ac4, and the bucket
# ---------------------------------------------------------------------------------------------

run "results_and_every_version_of_them_are_gone_within_days_of_the_ninetieth" {
  assert {
    condition     = aws_s3_bucket_versioning.results.versioning_configuration[0].status == "Disabled"
    error_message = "The result bucket keeps no versions, so an expired object is erased and not hidden."
  }

  # The one rule by its place, never the whole list: a rule has a deprecated attribute, and Terraform
  # 1.16 panics printing a failed assertion over it (infrastructure/README.md, How to add a module, 6).
  assert {
    condition     = length(aws_s3_bucket_lifecycle_configuration.results.rule) == 1
    error_message = "The bucket has one lifecycle rule."
  }

  assert {
    condition     = aws_s3_bucket_lifecycle_configuration.results.rule[0].status == "Enabled"
    error_message = "The rule is on."
  }

  assert {
    condition = (
      length(aws_s3_bucket_lifecycle_configuration.results.rule[0].filter[0].tag) == 0 &&
      length(aws_s3_bucket_lifecycle_configuration.results.rule[0].filter[0].and) == 0
    )
    # An empty filter's prefix is the mock's own invention, so tests/scripts/test_tub_cut_module.py holds
    # the filter itself to be empty.
    error_message = "The rule is not narrowed by a tag."
  }

  assert {
    condition     = aws_s3_bucket_lifecycle_configuration.results.rule[0].expiration[0].days == 90
    error_message = "The rule expires an object at 90 days, as long as its job's record is kept (v1-e42-t23)."
  }

  assert {
    # Were versioning ever turned on by hand, an older version would still go a day after the object.
    condition     = aws_s3_bucket_lifecycle_configuration.results.rule[0].noncurrent_version_expiration[0].noncurrent_days == 1
    error_message = "The rule removes an older version after a day."
  }

  assert {
    condition     = aws_s3_bucket_lifecycle_configuration.results.rule[0].abort_incomplete_multipart_upload[0].days_after_initiation == 1
    error_message = "The rule removes an unfinished upload after a day."
  }

  assert {
    condition = (
      aws_s3_bucket_versioning.results.bucket == aws_s3_bucket.results.id &&
      aws_s3_bucket_lifecycle_configuration.results.bucket == aws_s3_bucket.results.id
    )
    error_message = "Both settings are the result bucket's."
  }
}

run "result_bucket_is_private_and_tls_only" {
  assert {
    condition     = aws_s3_bucket.results.bucket == "debate-dev-tub-cuts-a7508de8" && !aws_s3_bucket.results.force_destroy
    error_message = "The result bucket is debate-<env>-tub-cuts-<suffix>."
  }

  assert {
    condition = (
      aws_s3_bucket_public_access_block.results.block_public_acls &&
      aws_s3_bucket_public_access_block.results.block_public_policy &&
      aws_s3_bucket_public_access_block.results.ignore_public_acls &&
      aws_s3_bucket_public_access_block.results.restrict_public_buckets &&
      aws_s3_bucket_ownership_controls.results.rule[0].object_ownership == "BucketOwnerEnforced"
    )
    error_message = "All four public access blocks are on, and ACLs are off."
  }

  assert {
    condition = jsondecode(aws_s3_bucket_policy.results.policy).Statement == [
      {
        Sid       = "DenyInsecureTransport"
        Effect    = "Deny"
        Principal = { AWS = "*" }
        Action    = "s3:*"
        Resource = [
          "arn:aws:s3:::debate-dev-tub-cuts-a7508de8",
          "arn:aws:s3:::debate-dev-tub-cuts-a7508de8/*",
        ]
        Condition = { Bool = { "aws:SecureTransport" = "false" } }
      },
    ]
    error_message = "The bucket's policy refuses plain HTTP and grants nothing to anyone."
  }

  assert {
    condition = alltrue([
      for rule in aws_s3_bucket_server_side_encryption_configuration.results.rule :
      rule.apply_server_side_encryption_by_default[0].sse_algorithm == "AES256"
    ])
    error_message = "Results are encrypted at rest with S3's own key, so neither role needs a key permission."
  }
}

# ---------------------------------------------------------------------------------------------
# The function
# ---------------------------------------------------------------------------------------------

run "worker_function_has_the_settings_adr_0021_gives_it" {
  assert {
    condition = (
      aws_lambda_function.worker[0].function_name == "debate-dev-tub-cut" &&
      aws_lambda_function.worker[0].architectures == tolist(["arm64"]) &&
      aws_lambda_function.worker[0].memory_size == 2048 &&
      aws_lambda_function.worker[0].timeout == 900 &&
      aws_lambda_function.worker[0].reserved_concurrent_executions == 3
    )
    error_message = "The worker is arm64, 2,048 MB, 900 s, with reserved concurrency 3 (ADR-0021 (1) 1)."
  }

  assert {
    condition = (
      aws_lambda_function_event_invoke_config.worker[0].function_name == "debate-dev-tub-cut" &&
      aws_lambda_function_event_invoke_config.worker[0].maximum_retry_attempts == 0 &&
      aws_lambda_function_event_invoke_config.worker[0].maximum_event_age_in_seconds == 600 &&
      length(aws_lambda_function_event_invoke_config.worker[0].destination_config) == 0
    )
    error_message = "A job is never retried and waits at most 600 s in Lambda's queue (ADR-0021 (1) 3)."
  }

  assert {
    condition = (
      aws_lambda_function.worker[0].package_type == "Image" &&
      aws_lambda_function.worker[0].image_uri == "111122223333.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub-cut@sha256:00000000000000000000000000000000000000000000000000000000000000aa"
    )
    error_message = "The function is created from the image the digest names, never from a tag."
  }

  assert {
    condition = (
      aws_lambda_function.worker[0].logging_config[0].log_group == "debate-dev-tub-cut" &&
      aws_cloudwatch_log_group.worker.name == "debate-dev-tub-cut" &&
      aws_cloudwatch_log_group.worker.retention_in_days == 30
    )
    error_message = "The worker logs to its own group, kept 30 days as the tub's application log is."
  }
}

run "worker_environment_is_seven_names_and_nothing_that_changes_a_setting" {
  assert {
    condition = aws_lambda_function.worker[0].environment[0].variables == tomap({
      TUB_CUT_TABLE                      = "debate-dev-tub-cut"
      TUB_CUT_RESULT_BUCKET              = "debate-dev-tub-cuts-a7508de8"
      TUB_AUDIT_LOG_GROUP                = "debate-dev-tub-audit"
      TUB_CUT_OPENALEX_KEY_PARAMETER     = "/debate-dev-tub-cut/openalex-key"
      TUB_CUT_API_DATA_GOV_KEY_PARAMETER = "/debate-dev-tub-cut/api-data-gov-key"
      TUB_CUT_ANTHROPIC_KEY_PARAMETER    = "/debate-dev-tub-cut/anthropic-key"
      TUB_CUT_FILES_ROOT                 = "/opt/cut-worker"
    })
    error_message = "The worker's environment is the seven names debate_workers.configuration reads: no DEBATE_ variable and no key."
  }
}

run "without_a_digest_everything_but_the_function_is_there" {
  variables {
    image_digest = null
  }

  assert {
    condition     = length(aws_lambda_function.worker) == 0 && length(aws_lambda_function_event_invoke_config.worker) == 0
    error_message = "With no image pushed there is no function, so no other plan fails for want of one (Q10)."
  }

  assert {
    condition = (
      aws_ecr_repository.worker.name == "debate-dev-tub-cut" &&
      aws_dynamodb_table.jobs.name == "debate-dev-tub-cut" &&
      output.tub_access.function_arn == "arn:aws:lambda:us-east-1:111122223333:function:debate-dev-tub-cut"
    )
    error_message = "The repository, the table and what the tub is granted do not wait for the image."
  }
}

run "an_image_tag_in_place_of_a_digest_is_refused" {
  command = plan

  variables {
    image_digest = "latest"
  }

  expect_failures = [var.image_digest]
}

run "the_tubs_own_name_is_refused" {
  command = plan

  variables {
    name_prefix = "debate-dev-tub"
  }

  expect_failures = [var.name_prefix]
}

# ---------------------------------------------------------------------------------------------
# The parameters, and what the tub's module is handed
# ---------------------------------------------------------------------------------------------

run "provider_keys_are_never_terraforms_to_know" {
  assert {
    condition = {
      openalex     = [aws_ssm_parameter.provider_key["openalex-key"].name, aws_ssm_parameter.provider_key["openalex-key"].type]
      api_data_gov = [aws_ssm_parameter.provider_key["api-data-gov-key"].name, aws_ssm_parameter.provider_key["api-data-gov-key"].type]
      anthropic    = [aws_ssm_parameter.provider_key["anthropic-key"].name, aws_ssm_parameter.provider_key["anthropic-key"].type]
      } == {
      openalex     = ["/debate-dev-tub-cut/openalex-key", "SecureString"]
      api_data_gov = ["/debate-dev-tub-cut/api-data-gov-key", "SecureString"]
      anthropic    = ["/debate-dev-tub-cut/anthropic-key", "SecureString"]
    } && length(aws_ssm_parameter.provider_key) == 3
    error_message = "The three keys are SecureStrings under /debate-<env>-tub-cut/, and there is no contact email (Q14)."
  }

  assert {
    # The placeholder is written through the write-only argument. A parameter made with `value`, even
    # one whose changes are ignored, has the stored key read back into state at the next refresh.
    condition = alltrue([
      for key in ["openalex-key", "api-data-gov-key", "anthropic-key"] : aws_ssm_parameter.provider_key[key].value_wo_version == 1
    ])
    error_message = "The parameters are written with value_wo, so a stored key never reaches Terraform state."
  }
}

run "what_the_tub_and_its_deployer_are_given_names_these_resources" {
  assert {
    condition = output.tub_access == {
      job_table_arn   = "arn:aws:dynamodb:us-east-1:111122223333:table/debate-dev-tub-cut"
      owner_index_arn = "arn:aws:dynamodb:us-east-1:111122223333:table/debate-dev-tub-cut/index/owner-created-at"
      job_objects_arn = "arn:aws:s3:::debate-dev-tub-cuts-a7508de8/jobs/*"
      function_arn    = "arn:aws:lambda:us-east-1:111122223333:function:debate-dev-tub-cut"
      repository_arn  = "arn:aws:ecr:us-east-1:111122223333:repository/debate-dev-tub-cut"
    }
    error_message = "tub_access names this module's table, index, result objects, function and repository."
  }

  assert {
    condition = (
      aws_dynamodb_table.jobs.name == "debate-dev-tub-cut" &&
      one(aws_dynamodb_table.jobs.global_secondary_index).name == "owner-created-at" &&
      aws_ecr_repository.worker.name == "debate-dev-tub-cut" &&
      aws_lambda_function.worker[0].function_name == "debate-dev-tub-cut"
    )
    error_message = "The names in tub_access are the resources' own."
  }
}
