# The tub's table of what the site is used for (v1-e42-t30), one in each environment. It holds counts: each
# debater's by day, the team's by month, and a debater's username with the day of the last sign-in. Under
# partition keys of their own it also holds debaters' feature requests (v1-e42-t31) and their reviews of the
# site (v1-e42-t32), which are words. debate_core.integrations.cut_jobs.tub_activity writes the first,
# .feature_requests the second and .reviews the third.
#
# It is not the table of cuts, because the cut worker can read every item of that one. Nothing here gives the
# worker anything.
#
# An item ends by its TTL, `expires_at`: a debater's counts after 90 days, the team's after 400, a request
# and a review after 365. There is no point-in-time recovery, no stream and no backup, each of which would keep
# what a removed debater did or wrote longer, and no index: every read is of one partition key.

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

  # The counts' own partitions. The requests have others, so the two statements on counts don't reach them.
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

  # A feature request (v1-e42-t31), what finds an account's, and what counts a day's. The second kind has a
  # partition for each account and holds no words.
  requests         = "REQUESTS"
  request_finders  = "REQUESTS#OF#*"
  request_day_sent = "REQUESTS#DAYS"

  function_request_statements = [
    {
      # The coach's pages list, mark and delete, and a debater's page sends. No scan. The tub's one
      # other delete on the table is of a review, below.
      Sid      = "KeepListMarkAndDeleteFeatureRequests"
      Effect   = "Allow"
      Action   = ["dynamodb:Query", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.requests] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      # Written and deleted with its request. The tub can't look for one account's requests.
      Sid      = "KeepWhatFindsAnAccountsFeatureRequests"
      Effect   = "Allow"
      Action   = ["dynamodb:PutItem", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = [local.request_finders] }
        Null                      = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      Sid      = "CountADebatersFeatureRequestsOfADay"
      Effect   = "Allow"
      Action   = "dynamodb:UpdateItem"
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.request_day_sent] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
      }
    },
  ]

  accounts_request_statements = [
    {
      # `tub users remove` finds an account's requests without reading one, and deletes this last.
      Sid      = "FindARemovedAccountsFeatureRequests"
      Effect   = "Allow"
      Action   = ["dynamodb:Query", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = [local.request_finders] }
        Null                      = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      # Neither this nor the next may ask for what it changed, so no command's answer has a request in it.
      Sid      = "EraseARemovedAccountsFeatureRequests"
      Effect   = "Allow"
      Action   = "dynamodb:DeleteItem"
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.requests] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
        StringEqualsIfExists        = { "dynamodb:ReturnValues" = "NONE" }
      }
    },
    {
      # The mark that keeps a session still open from sending another.
      Sid      = "RefuseARemovedAccountsFeatureRequests"
      Effect   = "Allow"
      Action   = "dynamodb:UpdateItem"
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.request_day_sent] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
        StringEqualsIfExists        = { "dynamodb:ReturnValues" = "NONE" }
      }
    },
  ]

  # A review of the site (v1-e42-t32), what finds an account's, and when each debater was asked for one. The
  # last two hold no words. They have statements of their own, so that v1-e42-t31's did not change.
  reviews        = "REVIEWS"
  review_finders = "REVIEWS#OF#*"
  review_asked   = "REVIEWS#ASKED"

  function_review_statements = [
    {
      # The coach's list reads and deletes, and a debater's page sends. No scan, and no update of one.
      Sid      = "KeepListAndDeleteReviews"
      Effect   = "Allow"
      Action   = ["dynamodb:Query", "dynamodb:PutItem", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.reviews] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      # Written and deleted with its review. The tub can't look for one account's reviews.
      Sid      = "KeepWhatFindsAnAccountsReviews"
      Effect   = "Allow"
      Action   = ["dynamodb:PutItem", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = [local.review_finders] }
        Null                      = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      # Read for the one debater whose page it is, and written in the same step that decides to ask.
      Sid      = "AskADebaterForAReviewOnlyOnceInThirtyDays"
      Effect   = "Allow"
      Action   = ["dynamodb:Query", "dynamodb:UpdateItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.review_asked] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
      }
    },
  ]

  accounts_review_statements = [
    {
      # `tub users remove` finds an account's reviews without reading one, and deletes this last.
      Sid      = "FindARemovedAccountsReviews"
      Effect   = "Allow"
      Action   = ["dynamodb:Query", "dynamodb:DeleteItem"]
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringLike" = { "dynamodb:LeadingKeys" = [local.review_finders] }
        Null                      = { "dynamodb:LeadingKeys" = "false" }
      }
    },
    {
      # Neither this nor the next may ask for what it changed, so no command's answer has a review in it.
      Sid      = "EraseARemovedAccountsReviews"
      Effect   = "Allow"
      Action   = "dynamodb:DeleteItem"
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.reviews] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
        StringEqualsIfExists        = { "dynamodb:ReturnValues" = "NONE" }
      }
    },
    {
      # The mark takes the place of when the account was asked, and keeps a session still open from sending.
      Sid      = "RefuseARemovedAccountsReviews"
      Effect   = "Allow"
      Action   = "dynamodb:UpdateItem"
      Resource = local.activity_table_arn
      Condition = {
        "ForAllValues:StringEquals" = { "dynamodb:LeadingKeys" = [local.review_asked] }
        Null                        = { "dynamodb:LeadingKeys" = "false" }
        StringEqualsIfExists        = { "dynamodb:ReturnValues" = "NONE" }
      }
    },
  ]
}
