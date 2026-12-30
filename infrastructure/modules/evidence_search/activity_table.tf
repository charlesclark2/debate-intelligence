# The tub's table of what the site is used for (v1-e42-t30), one in each environment. It holds counts alone:
# each debater's by day, the team's by month, and a debater's username with the day of the last sign-in.
# debate_core.integrations.cut_jobs.tub_activity writes it. v1-e42-t31 adds requests and reviews to it, under
# partition keys of their own.
#
# It is not the table of cuts, because the cut worker can read every item of that one. Nothing here gives the
# worker anything.
#
# An item ends by its TTL, `expires_at`: a debater's after 90 days, the team's after 400. There is no
# point-in-time recovery, no stream and no backup, each of which would keep a removed debater's counts longer,
# and no index: every read is of one partition key.

# tflint-ignore: aws_resource_missing_tags
resource "aws_dynamodb_table" "activity" {
  name         = local.activity_table_name
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "pk"
  range_key    = "sk"

  attribute {
    name = "pk"
    type = "S"
  }

  attribute {
    name = "sk"
    type = "S"
  }

  ttl {
    attribute_name = "expires_at"
    enabled        = true
  }

  point_in_time_recovery {
    enabled = false
  }
}

locals {
  activity_table_name = "${var.name_prefix}-activity"

  # Written out, not read from the table, so that the plan which makes the table already shows whole the
  # two policies that name it. The PM reads them there before the apply.
  activity_table_arn = "arn:aws:dynamodb:${data.aws_region.current.name}:${data.aws_caller_identity.current.account_id}:table/${local.activity_table_name}"

  # The counts' own partitions. Requests and reviews get others, so neither statement below reaches them.
  usage_of_debaters = ["USAGE#DAYS", "USAGE#DEBATERS"]
  usage_partitions  = concat(local.usage_of_debaters, ["USAGE#TEAM"])

  function_activity_statement = {
    # An update adds to a count, and a query reads one kind of item for the coach's page. No GetItem, no
    # scan and no delete. ForAllValues is also true of a request with no key at all, which the Null test
    # refuses.
    Sid      = "CountHowTheSiteIsUsedAndReadTheCounts"
    Effect   = "Allow"
    Action   = ["dynamodb:UpdateItem", "dynamodb:Query"]
    Resource = local.activity_table_arn
    Condition = {
      "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = local.usage_partitions }
      Null                        = { "dynamodb:LeadingKeys" = "false" }
    }
  }

  accounts_activity_statement = {
    # `tub users remove` deletes an account's days, and marks the account so that a session still open
    # starts no new one. Neither call may ask for what it changed, so these credentials read no count.
    Sid      = "EraseARemovedAccountsCountsOfUse"
    Effect   = "Allow"
    Action   = ["dynamodb:DeleteItem", "dynamodb:UpdateItem"]
    Resource = local.activity_table_arn
    Condition = {
      "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = local.usage_of_debaters }
      Null                        = { "dynamodb:LeadingKeys" = "false" }
      StringEqualsIfExists        = { "dynamodb:ReturnValues" = "NONE" }
    }
  }
}
