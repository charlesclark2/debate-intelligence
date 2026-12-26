# Offline tests for this root's own budgets: the whole account's $400 a month and the two hosting
# budgets (task v1-e05-t27-the-platform-spends-at-most-400-dollars-a-month). The model spend budget's
# tests are with its module.
#
# `mock_provider "aws"` means no credentials, no network and no AWS account. Each run plans the budgets
# alone (`target`), so nothing here depends on the identity store, the trail or the organization.
#
# The figures are written by hand. The addresses below are invented.

mock_provider "aws" {}

variables {
  owner                            = "maintainer@example.org"
  budget_notification_emails       = ["maintainer@example.org"]
  model_budget_notification_emails = ["coach@example.org"]
}

run "the_whole_account_is_watched_against_400_usd_with_no_filter" {
  command = plan

  plan_options {
    target = [aws_budgets_budget.account_monthly]
  }

  assert {
    condition     = aws_budgets_budget.account_monthly.name == "debate-shared-account-monthly" && aws_budgets_budget.account_monthly.budget_type == "COST" && aws_budgets_budget.account_monthly.time_unit == "MONTHLY"
    error_message = "The account's budget is a monthly cost budget, debate-shared-account-monthly."
  }

  assert {
    condition     = tonumber(aws_budgets_budget.account_monthly.limit_amount) == 400 && aws_budgets_budget.account_monthly.limit_unit == "USD"
    error_message = "The limit is the coach's 400 USD a month."
  }

  assert {
    condition     = try(length(aws_budgets_budget.account_monthly.cost_filter), 0) == 0
    error_message = "The account's budget has no filter, so a charge with no tag of ours still counts."
  }

  assert {
    condition = sort([
      for n in aws_budgets_budget.account_monthly.notification :
      format("%s %s %s %s %s", n.notification_type, n.comparison_operator, n.threshold, n.threshold_type, join(",", n.subscriber_email_addresses))
      ]) == tolist([
      "ACTUAL GREATER_THAN 300 ABSOLUTE_VALUE coach@example.org",
      "ACTUAL GREATER_THAN 360 ABSOLUTE_VALUE coach@example.org",
      "FORECASTED GREATER_THAN 400 ABSOLUTE_VALUE coach@example.org",
    ])
    error_message = "The notices are actual spend above $300 and $360 and forecast spend above $400, each to the coach, and no others."
  }
}

run "the_two_hosting_budgets_are_25_usd_each_and_make_hostings_50" {
  command = plan

  plan_options {
    target = [aws_budgets_budget.environment_monthly]
  }

  assert {
    condition     = join(",", keys(aws_budgets_budget.environment_monthly)) == "dev,prod"
    error_message = "There are two environment budgets, dev and prod."
  }

  assert {
    condition     = tonumber(aws_budgets_budget.environment_monthly["dev"].limit_amount) == 25 && tonumber(aws_budgets_budget.environment_monthly["prod"].limit_amount) == 25
    error_message = "Dev and prod get 25 USD a month each: together the 50 kept for hosting."
  }

  assert {
    condition = alltrue([
      for environment in ["dev", "prod"] : sort([
        for n in aws_budgets_budget.environment_monthly[environment].notification :
        format("%s %s %s", n.notification_type, n.threshold, n.threshold_type)
      ]) == tolist(["ACTUAL 100 PERCENTAGE", "ACTUAL 50 PERCENTAGE", "ACTUAL 80 PERCENTAGE", "FORECASTED 100 PERCENTAGE"])
    ])
    error_message = "Each environment's notices are 50%, 80% and 100% of actual spend and 100% of forecast."
  }
}
