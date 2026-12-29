"""The model budget's plan check, run on synthetic plans (`v1-e05-t16`; its $339 since `v1-e05-t28`).

`docs/runbooks/aws-account-baseline.md` checks the organization root's plan in `terraform show
-json`'s shape before the PM reads it: `MODELBUDGETPLAN` prints `PLAN OK` only for one change, the model
budget updated in place, in its limit and its notices alone, with the coach's figures. Nothing is added,
destroyed or changed beside it: no other budget, permission set, account assignment or output. The code
is read out of the runbook, between its heredoc markers, and run as the operator runs it (`python3 -I -`
with the plan's JSON as its argument), so a change to the runbook is what is tested. So is
`HOSTINGFIGURES`, which sets the two hosting figures in the untracked tfvars.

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


def budget(limit: str, *actual: float) -> dict[str, Any]:
    return {
        "name": "debate-shared-bedrock-monthly",
        "budget_type": "COST",
        "limit_amount": limit,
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
            *(notice("ACTUAL", threshold) for threshold in actual),
            notice("FORECASTED", actual[-1]),
        ],
        "tags": {"Purpose": "model-spend-budget"},
    }


def unchanged(address: str, resource_type: str) -> dict[str, object]:
    return {"address": address, "type": resource_type, "change": {"actions": ["no-op"]}}


def the_plan() -> Plan:
    """The one change of v1-e05-t28: the model budget from $350 to $339, with its notices."""
    return {
        "resource_changes": [
            {
                "address": ADDRESS,
                "type": "aws_budgets_budget",
                "change": {
                    "actions": ["update"],
                    "before": budget("350.0", 262.5, 315, 350),
                    "after": budget("339", 254.25, 305.1, 339),
                },
            },
            unchanged(ACCOUNT, "aws_budgets_budget"),
            unchanged(DEV, "aws_budgets_budget"),
            unchanged(PROD, "aws_budgets_budget"),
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
        ],
        "output_changes": {"budget_names": {"actions": ["no-op"]}},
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
        "PLAN OK: one change, the model budget updated in place, 339 USD a month, notices at 254.25, 305.1"
        " and 339 actual and 339 forecast, to the same 1 address(es) as before; nothing added, destroyed or"
        " changed beside it; permission set or assignment changes: 0"
    )


def test_an_amount_aws_writes_as_a_decimal_is_the_same_amount(tmp_path: Path) -> None:
    plan = the_plan()
    change_at(plan)["change"]["after"]["limit_amount"] = "339.0"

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
    """The $350 budget's notices (v1-e05-t27): $262.50, $315 and $350 actual, $350 forecast."""
    for planned, value in zip(after["notification"], (262.5, 315, 350, 350), strict=True):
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


def everybody_elsewhere(after: dict[str, Any]) -> None:
    for planned in after["notification"]:
        planned["subscriber_email_addresses"] = ["someone-else@example.org"]


def one_notice_elsewhere(after: dict[str, Any]) -> None:
    after["notification"][0]["subscriber_email_addresses"] = ["someone-else@example.org"]


def an_old_copy_destroyed(plan: Plan) -> None:
    """A deposed object is a second entry at the budget's own address."""
    plan["resource_changes"].insert(
        0,
        {
            "address": ADDRESS,
            "type": "aws_budgets_budget",
            "deposed": "abcd1234",
            "change": {"actions": ["delete"]},
        },
    )


def the_account_budget_imported(plan: Plan) -> None:
    change_at(plan, ACCOUNT)["change"]["importing"] = {"id": "mock"}


def an_output_changed(plan: Plan) -> None:
    plan["output_changes"]["budget_names"]["actions"] = ["update"]


def the_plan_failed(plan: Plan) -> None:
    plan["errored"] = True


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
    "the model budget already changed": (set_actions(["no-op"]), "the model budget: no-op, not update"),
    "the account's budget created, as in the last apply": (
        set_actions(["create"], ACCOUNT),
        "other changes: aws_budgets_budget.account_monthly create",
    ),
    "the account's budget updated": (
        set_actions(["update"], ACCOUNT),
        "other changes: aws_budgets_budget.account_monthly update",
    ),
    "the account's budget imported": (
        the_account_budget_imported,
        "other changes: aws_budgets_budget.account_monthly no-op",
    ),
    "prod's hosting updated": (
        set_actions(["update"], PROD),
        'other changes: aws_budgets_budget.environment_monthly["prod"] update',
    ),
    "dev's hosting budget destroyed": (
        set_actions(["delete"], DEV),
        'other changes: aws_budgets_budget.environment_monthly["dev"] delete',
    ),
    "an old copy of the model budget destroyed": (
        an_old_copy_destroyed,
        "the model budget: delete, update, not update",
    ),
    "an output changed": (an_output_changed, "outputs change: budget_names"),
    "a plan that failed part of the way": (the_plan_failed, "the plan did not finish"),
    "the budget's tags changed too": (
        edit_after(set_key("tags", {})),
        "the model budget changes more than its limit and notices: tags",
    ),
    "the budget renamed": (
        edit_after(set_key("name", "debate-shared-model-monthly")),
        "the model budget is named ",
    ),
    "a daily budget": (edit_after(set_key("time_unit", "DAILY")), "not a monthly cost budget"),
    "the old $350 limit": (edit_after(set_key("limit_amount", "350")), "the limit is 350, not 339"),
    "the old notices at $262.50, $315 and $350": (edit_after(the_old_notices), "the notices are "),
    "the forecast notice dropped": (edit_after(drop_forecast), "the notices are "),
    "the $305.10 notice at $300": (edit_after(threshold(1, 300)), "the notices are "),
    "the forecast at $305.10": (edit_after(threshold(3, 305.1)), "the notices are "),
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
    "every notice to someone else": (edit_after(everybody_elsewhere), "not the addresses they go to now"),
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
