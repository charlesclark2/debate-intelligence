"""The budgets' plan check, run on synthetic plans (`v1-e05-t16`; the $400 month since `v1-e05-t27`).

`docs/runbooks/aws-account-baseline.md` checks the organization root's plan in `terraform show
-json`'s shape before the PM reads it: `MODELBUDGETPLAN` prints `PLAN OK` only for the model budget
updated in place and the whole account's budget created, each with the coach's limit, notices and
filter, both hosting budgets at $25, and nothing else in the root changed, so no permission set or
account assignment. The code is read out of the runbook, between its heredoc markers, and run as the
operator runs it (`python3 -I -` with the plan's JSON as its argument), so a change to the runbook is
what is tested. So is `HOSTINGFIGURES`, which sets the two hosting figures in the untracked tfvars.

Every plan here is written by hand: no account, no real address, nothing from a real plan.
"""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import pytest

RUNBOOK = Path(__file__).resolve().parents[2] / "docs" / "runbooks" / "aws-account-baseline.md"
ADDRESS: Final = "module.model_spend_budget.aws_budgets_budget.model_spend"
ACCOUNT: Final = "aws_budgets_budget.account_monthly"
DEV: Final = 'aws_budgets_budget.environment_monthly["dev"]'
PROD: Final = 'aws_budgets_budget.environment_monthly["prod"]'
COACH: Final = ["coach@example.org"]

Plan = dict[str, Any]


def check_code(marker: str = "MODELBUDGETPLAN") -> str:
    """The Python between `<<'<marker>'` and its closing line in the runbook."""
    text = RUNBOOK.read_text(encoding="utf-8")
    [found] = re.findall(rf"<<'{marker}'\n(.*?)\n{marker}\n", text, flags=re.DOTALL)
    return found


def run_check(plan: Plan, tmp_path: Path) -> str:
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps(plan), encoding="utf-8")
    ran = subprocess.run(
        [sys.executable, "-I", "-", str(plan_file)],
        input=check_code(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert ran.returncode == 0, ran.stderr
    [line] = ran.stdout.splitlines()
    return line


# ------------------------------------------------------------------------------------------------
# Synthetic plans
# ------------------------------------------------------------------------------------------------


def notice(kind: str, threshold: float) -> dict[str, object]:
    return {
        "comparison_operator": "GREATER_THAN",
        "notification_type": kind,
        "threshold": threshold,
        "threshold_type": "ABSOLUTE_VALUE",
        "subscriber_email_addresses": list(COACH),
        "subscriber_sns_topic_arns": [],
    }


def budget_after() -> dict[str, object]:
    return {
        "name": "debate-shared-bedrock-monthly",
        "budget_type": "COST",
        "limit_amount": "350",
        "limit_unit": "USD",
        "time_unit": "MONTHLY",
        "cost_filter": [
            {
                "name": "Service",
                "values": [
                    "Amazon Bedrock",
                    "Claude Haiku 4.5 (Amazon Bedrock Edition)",
                    "Claude Sonnet 4.6 (Amazon Bedrock Edition)",
                    "Cohere Rerank v3.5 (Amazon Bedrock Edition)",
                ],
            },
            {
                "name": "UsageType",
                "values": [
                    "USE1-MP:USE1_InputTokenCount-Units",
                    "USE1-MP:USE1_OutputTokenCount-Units",
                    "USE1-MP:USE1_search_units-Units",
                    "USE1-TitanEmbeddingV2-Text-input-tokens",
                ],
            },
        ],
        "notification": [
            notice("ACTUAL", 262.5),
            notice("ACTUAL", 315),
            notice("ACTUAL", 350),
            notice("FORECASTED", 350),
        ],
    }


def account_after() -> dict[str, object]:
    return {
        "name": "debate-shared-account-monthly",
        "budget_type": "COST",
        "limit_amount": "400",
        "limit_unit": "USD",
        "time_unit": "MONTHLY",
        "cost_filter": [],
        "notification": [notice("ACTUAL", 300), notice("ACTUAL", 360), notice("FORECASTED", 400)],
    }


def hosting(address: str, limit: str, actions: list[str]) -> dict[str, object]:
    return {
        "address": address,
        "type": "aws_budgets_budget",
        "change": {"actions": actions, "after": {"limit_amount": limit}},
    }


def unchanged(address: str, resource_type: str) -> dict[str, object]:
    return {"address": address, "type": resource_type, "change": {"actions": ["no-op"]}}


def the_plan() -> Plan:
    """The apply of 2026-12: the model budget and prod's hosting updated, the account's budget created."""
    return {
        "resource_changes": [
            {
                "address": ADDRESS,
                "type": "aws_budgets_budget",
                "change": {"actions": ["update"], "before": {}, "after": budget_after()},
            },
            {
                "address": ACCOUNT,
                "type": "aws_budgets_budget",
                "change": {"actions": ["create"], "before": None, "after": account_after()},
            },
            hosting(DEV, "25", ["no-op"]),
            hosting(PROD, "25", ["update"]),
            unchanged("aws_ssoadmin_permission_set.maintainer", "aws_ssoadmin_permission_set"),
            unchanged(
                'aws_ssoadmin_account_assignment.maintainer["mock-maintainer"]',
                "aws_ssoadmin_account_assignment",
            ),
            {
                "address": "data.aws_caller_identity.current",
                "type": "aws_caller_identity",
                "change": {"actions": ["read"]},
            },
        ]
    }


def change_at(plan: Plan, address: str = ADDRESS) -> dict[str, Any]:
    [change] = [c for c in plan["resource_changes"] if c["address"] == address]
    return change


def edit_after(edit: Callable[[dict[str, Any]], None], address: str = ADDRESS) -> Callable[[Plan], None]:
    def mutate(plan: Plan) -> None:
        edit(change_at(plan, address)["change"]["after"])

    return mutate


# ------------------------------------------------------------------------------------------------
# What passes
# ------------------------------------------------------------------------------------------------


def test_the_plan_is_ok(tmp_path: Path) -> None:
    assert run_check(the_plan(), tmp_path) == (
        "PLAN OK: the model budget updated in place, 350 USD a month, notices at 262.5, 315 and 350 actual"
        " and 350 forecast; the account budget created, 400 USD a month with no filter, notices at 300 and"
        " 360 actual and 400 forecast; both to 1 address(es); hosting 25 USD in dev and 25 in prod;"
        " permission set or assignment changes: 0"
    )


def test_amounts_aws_writes_as_decimals_are_the_same_amounts(tmp_path: Path) -> None:
    plan = the_plan()
    for address, amount in ((ADDRESS, "350.0"), (ACCOUNT, "400.0"), (DEV, "25.0"), (PROD, "25.0")):
        change_at(plan, address)["change"]["after"]["limit_amount"] = amount

    assert run_check(plan, tmp_path).startswith("PLAN OK: ")


# ------------------------------------------------------------------------------------------------
# What stops the apply
# ------------------------------------------------------------------------------------------------


def add_change(address: str, resource_type: str, actions: list[str]) -> Callable[[Plan], None]:
    def mutate(plan: Plan) -> None:
        plan["resource_changes"].append(
            {"address": address, "type": resource_type, "change": {"actions": actions}}
        )

    return mutate


def set_actions(actions: list[str], address: str = ADDRESS) -> Callable[[Plan], None]:
    def mutate(plan: Plan) -> None:
        change_at(plan, address)["change"]["actions"] = actions

    return mutate


def drop_forecast(after: dict[str, Any]) -> None:
    after["notification"] = [n for n in after["notification"] if n["notification_type"] != "FORECASTED"]


def the_old_notices(after: dict[str, Any]) -> None:
    """The $200 budget's notices (v1-e05-t21): $100, $160 and $200 actual, $200 forecast."""
    for planned, value in zip(after["notification"], (100, 160, 200, 200), strict=True):
        planned["threshold"] = value


def threshold(index: int, value: float) -> Callable[[dict[str, Any]], None]:
    def edit(after: dict[str, Any]) -> None:
        after["notification"][index]["threshold"] = value

    return edit


def as_percentages(after: dict[str, Any]) -> None:
    for planned in after["notification"]:
        planned["threshold_type"] = "PERCENTAGE"


def filter_values(key: str, edit: Callable[[list[str]], list[str]]) -> Callable[[dict[str, Any]], None]:
    def change(after: dict[str, Any]) -> None:
        for cost_filter in after["cost_filter"]:
            if cost_filter["name"] == key:
                cost_filter["values"] = edit(cost_filter["values"])

    return change


def project_tag_back(after: dict[str, Any]) -> None:
    after["cost_filter"].append({"name": "TagKeyValue", "values": ["user:Project$debate-intelligence"]})


def sns_topic(after: dict[str, Any]) -> None:
    after["notification"][0]["subscriber_sns_topic_arns"] = ["arn:aws:sns:us-east-1:111122223333:alerts"]


def nobody(after: dict[str, Any]) -> None:
    for planned in after["notification"]:
        planned["subscriber_email_addresses"] = []


def one_notice_elsewhere(after: dict[str, Any]) -> None:
    after["notification"][0]["subscriber_email_addresses"] = ["someone-else@example.org"]


def set_key(key: str, value: object) -> Callable[[dict[str, Any]], None]:
    def edit(after: dict[str, Any]) -> None:
        after[key] = value

    return edit


REFUSED: Final[dict[str, tuple[Callable[[Plan], None], str]]] = {
    "a permission set changed": (
        add_change("aws_ssoadmin_permission_set.maintainer", "aws_ssoadmin_permission_set", ["update"]),
        "permission set or assignment changes: 1",
    ),
    "an account assignment added": (
        add_change(
            'aws_ssoadmin_account_assignment.maintainer["someone"]',
            "aws_ssoadmin_account_assignment",
            ["create"],
        ),
        'other changes: aws_ssoadmin_account_assignment.maintainer["someone"] create',
    ),
    "another budget changed": (
        add_change("aws_budgets_budget.something_else", "aws_budgets_budget", ["update"]),
        "other changes: aws_budgets_budget.something_else update",
    ),
    "the model budget replaced": (
        set_actions(["delete", "create"]),
        "the model budget: delete/create, not update",
    ),
    "the account's budget not created": (
        set_actions(["no-op"], ACCOUNT),
        "the account budget: no-op, not create",
    ),
    "the account's budget at $350": (
        edit_after(set_key("limit_amount", "350"), ACCOUNT),
        "the account budget: the limit is 350, not 400",
    ),
    "the account's budget filtered to our tag": (
        edit_after(project_tag_back, ACCOUNT),
        "the account budget: the filter is ",
    ),
    "the account's $300 notice at $320": (
        edit_after(threshold(0, 320), ACCOUNT),
        "the account budget: the notices are ",
    ),
    "prod's hosting still at $50": (
        edit_after(set_key("limit_amount", "50"), PROD),
        'aws_budgets_budget.environment_monthly["prod"]: the limit is 50, not 25',
    ),
    "dev's hosting budget destroyed": (
        set_actions(["delete"], DEV),
        'aws_budgets_budget.environment_monthly["dev"] is delete',
    ),
    "the budget renamed": (
        edit_after(set_key("name", "debate-shared-model-monthly")),
        "the model budget is named ",
    ),
    "a daily budget": (edit_after(set_key("time_unit", "DAILY")), "not a monthly cost budget"),
    "the old $200 limit": (edit_after(set_key("limit_amount", "200")), "the limit is 200, not 350"),
    "the old notices at $100, $160 and $200": (edit_after(the_old_notices), "the notices are "),
    "the forecast notice dropped": (edit_after(drop_forecast), "the notices are "),
    "the $315 notice at $300": (edit_after(threshold(1, 300)), "the notices are "),
    "the forecast at $315": (edit_after(threshold(3, 315)), "the notices are "),
    "notices as percentages": (edit_after(as_percentages), "the notices are "),
    "a model service missing": (
        edit_after(filter_values("Service", lambda values: values[:-1])),
        "the filter is ",
    ),
    "a non-model service added": (
        edit_after(filter_values("Service", lambda values: [*values, "Amazon Simple Storage Service"])),
        "the filter is ",
    ),
    "a model usage type missing": (
        edit_after(filter_values("UsageType", lambda values: values[1:])),
        "the filter is ",
    ),
    "Nova Micro's usage type added": (
        edit_after(filter_values("UsageType", lambda values: [*values, "USE1-NovaMicro-input-tokens"])),
        "the filter is ",
    ),
    "the Project tag back in the filter": (edit_after(project_tag_back), "the filter is "),
    "a notice sent to an SNS topic": (edit_after(sns_topic), "a notice goes to an SNS topic"),
    "notices to nobody": (edit_after(nobody), "one non-empty list of addresses"),
    "one notice to someone else": (edit_after(one_notice_elsewhere), "one non-empty list of addresses"),
}


@pytest.mark.parametrize("mutate,reason", REFUSED.values(), ids=list(REFUSED))
def test_a_plan_that_differs_is_not_ok_and_says_why(
    mutate: Callable[[Plan], None], reason: str, tmp_path: Path
) -> None:
    plan = copy.deepcopy(the_plan())
    mutate(plan)

    line = run_check(plan, tmp_path)

    assert line.startswith("PLAN NOT OK: ")
    assert reason in line


def test_a_plan_without_the_budget_is_not_ok(tmp_path: Path) -> None:
    plan = the_plan()
    plan["resource_changes"] = [c for c in plan["resource_changes"] if c["address"] != ADDRESS]

    assert run_check(plan, tmp_path) == (
        "PLAN NOT OK: the model budget: missing, not update | permission set or assignment changes: 0"
    )


def test_the_check_prints_no_address(tmp_path: Path) -> None:
    for mutate, _ in [(lambda plan: None, ""), *REFUSED.values()]:
        plan = copy.deepcopy(the_plan())
        mutate(plan)

        assert "@" not in run_check(plan, tmp_path)


@pytest.mark.parametrize(
    ("before", "replaced"),
    [
        ('owner = "x"\nmonthly_budget_usd = {\n  dev  = 25\n  prod = 50\n}\naws_region = "r"\n', 1),
        ('owner = "x"\nmonthly_budget_usd = { dev = 25, prod = 50 }\naws_region = "r"\n', 1),
        ('owner = "x"\naws_region = "r"\n', 0),
    ],
    ids=["written over lines", "written on one line", "never set"],
)
def test_the_tfvars_block_leaves_one_25_and_25_and_every_other_line(
    before: str, replaced: int, tmp_path: Path
) -> None:
    tfvars = tmp_path / "terraform.tfvars"
    tfvars.write_text(before, encoding="utf-8")

    ran = subprocess.run(
        [sys.executable, "-I", "-", str(tfvars)],
        input=check_code("HOSTINGFIGURES"),
        capture_output=True,
        text=True,
        check=True,
    )

    assert ran.stdout == f"monthly_budget_usd: {replaced} block(s) replaced by dev 25, prod 25\n"
    assert tfvars.read_text(encoding="utf-8") == (
        'owner = "x"\naws_region = "r"\n\nmonthly_budget_usd = {\n  dev  = 25\n  prod = 25\n}\n'
    )
