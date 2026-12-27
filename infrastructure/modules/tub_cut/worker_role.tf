# The worker's role: ADR-0021's permissions table, exactly, and tests/tub_cut.tftest.hcl checks it entry
# by entry. No evidence bucket, no Cognito, no Query, no invoke.
#
# Built with jsonencode rather than an aws_iam_policy_document data source, so the tests can read it
# under a mocked provider.

locals {
  # The two routes a cut calls: the sentence is read on high_volume, and the card is selected and marked
  # up on complex_reasoning. The file's other routes are not granted, and a route off Bedrock needs none.
  # The worker refuses to start on one, but for the card prompts' own routes to Anthropic, which it calls
  # with the key in parameters.tf and not with this role (ADR-0021 (7) 4, v1-e42-t14).
  worker_routes = [
    for name, route in yamldecode(file(var.routing_file)).routes : route
    if contains(["complex_reasoning", "high_volume"], name) && route.provider == "bedrock"
  ]

  # Where a `us.` profile may send a call, as ../bedrock_access has it. That module refuses a plan whose
  # routing files, this one among them, name a profile of any other geography.
  profile_destination_regions = ["us-east-1", "us-east-2", "us-west-2"]

  inference_profile_arns = sort(distinct([
    for route in local.worker_routes :
    "arn:${local.partition}:bedrock:${route.region}:${local.account_id}:inference-profile/${route.inference_profile}"
  ]))

  models_behind_profiles_arns = sort(distinct(flatten([
    for route in local.worker_routes : [
      for region in local.profile_destination_regions :
      "arn:${local.partition}:bedrock:${region}::foundation-model/${route.model_id}"
    ]
  ])))

  worker_policy = jsonencode({
    Version = "2012-10-17"
    # IAM refuses a statement with no resource, so the models' are left out when no route is Bedrock's.
    Statement = [for statement in local.worker_statements : statement if length(flatten([statement.Resource])) > 0]
  })

  worker_statements = [
    {
      # Claim a job, record its stage and end it. Never create, delete, query or scan.
      Sid      = "ReadAndUpdateTheJobTable"
      Effect   = "Allow"
      Action   = ["dynamodb:GetItem", "dynamodb:UpdateItem"]
      Resource = local.table_arn
    },
    {
      Sid      = "WriteAJobsResult"
      Effect   = "Allow"
      Action   = "s3:PutObject"
      Resource = local.job_objects_arn
    },
    {
      Sid      = "InvokeTheRoutedInferenceProfiles"
      Effect   = "Allow"
      Action   = "bedrock:InvokeModel"
      Resource = local.inference_profile_arns
    },
    {
      # A profile's call is authorised on the profile and on the model that serves it.
      Sid       = "InvokeTheModelsBehindTheProfilesThroughThemOnly"
      Effect    = "Allow"
      Action    = "bedrock:InvokeModel"
      Resource  = local.models_behind_profiles_arns
      Condition = { StringEquals = { "bedrock:InferenceProfileArn" = local.inference_profile_arns } }
    },
    {
      # SecureStrings under the AWS-managed aws/ssm key, whose policy lets SSM decrypt for a caller in
      # this account, so no key grant is needed.
      Sid    = "ReadItsOwnProviderKeys"
      Effect = "Allow"
      Action = "ssm:GetParameter"
      Resource = [
        for name in values(local.provider_key_names) :
        "arn:${local.partition}:ssm:${local.region}:${local.account_id}:parameter${name}"
      ]
    },
    {
      # No read, delete or retention action: it adds `cut-finished` to the audit log and can do nothing
      # else to it (Q12).
      Sid    = "AppendToTheAuditLogAndItsOwn"
      Effect = "Allow"
      Action = ["logs:CreateLogStream", "logs:PutLogEvents"]
      Resource = [
        "${local.log_groups_arn}:${var.audit_log_group_name}:*",
        "${local.log_groups_arn}:${local.log_group_name}:*",
      ]
    },
  ]
}

# tflint-ignore: aws_resource_missing_tags
resource "aws_iam_role" "worker" {
  name        = local.worker_role_name
  description = "The ${var.environment} cut worker's function (ADR-0021, Permissions stay separate)."

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "LambdaInThisAccountOnly"
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = "sts:AssumeRole"
        Condition = { StringEquals = { "aws:SourceAccount" = local.account_id } }
      },
    ]
  })
}

resource "aws_iam_role_policy" "worker" {
  name   = local.worker_role_name
  role   = aws_iam_role.worker.name
  policy = local.worker_policy
}

# Any other policy attached to the role, AWSLambdaBasicExecutionRole included, is removed at the next
# apply.
resource "aws_iam_role_policies_exclusive" "worker" {
  role_name    = aws_iam_role.worker.name
  policy_names = [aws_iam_role_policy.worker.name]
}

resource "aws_iam_role_policy_attachments_exclusive" "worker" {
  role_name   = aws_iam_role.worker.name
  policy_arns = []
}
