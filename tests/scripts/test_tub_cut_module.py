"""What `terraform test` cannot show about the cut worker's module and its two environments (`v1-e42-t08`).

`infrastructure/modules/tub_cut/tests/` asserts both roles, the index, the lifecycle and the function
against a mocked provider. It cannot say that a resource is absent, that the deploy script derives the
same names, or that a lifecycle filter is empty, which a mock fills in. Those are read from the text here.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MODULE = REPO_ROOT / "infrastructure" / "modules" / "tub_cut"
ENVIRONMENTS = REPO_ROOT / "infrastructure" / "envs"
DEPLOY_SCRIPT = REPO_ROOT / "scripts" / "tub_cut_deploy.sh"

STARTS_A_FUNCTION = {
    "aws_lambda_function_url",
    "aws_lambda_permission",
    "aws_lambda_event_source_mapping",
    "aws_lambda_alias",
    "aws_cloudwatch_event_rule",
    "aws_scheduler_schedule",
}


def without_comments(text: str) -> str:
    return re.sub(r"(?m)^\s*#.*\n", "", text)


def module_text() -> str:
    return "".join(without_comments(path.read_text(encoding="utf-8")) for path in sorted(MODULE.glob("*.tf")))


def test_nothing_starts_the_cut_worker_but_an_invoke_iam_allows() -> None:
    resources = set(re.findall(r'^resource "(\w+)"', module_text(), re.MULTILINE))

    assert "aws_lambda_function" in resources
    assert resources & STARTS_A_FUNCTION == set()


def test_the_seven_day_rule_covers_every_object_in_the_result_bucket() -> None:
    text = without_comments((MODULE / "result_bucket.tf").read_text(encoding="utf-8"))
    [lifecycle] = re.findall(r'resource "aws_s3_bucket_lifecycle_configuration".*?\n\}\n', text, re.DOTALL)

    assert lifecycle.count("rule {") == 1
    assert "filter {}" in lifecycle


def test_no_provider_key_can_enter_state_through_the_module() -> None:
    """`value` would be read back into state on every refresh, the coach's key with it."""
    text = without_comments((MODULE / "parameters.tf").read_text(encoding="utf-8"))

    assert re.search(r"^\s*value_wo\s*=", text, re.MULTILINE)
    assert not re.search(r"^\s*(value|insecure_value)\s*=", text, re.MULTILINE)
    assert "aws_ssm_parameter" not in re.findall(r'^data "(\w+)"', module_text(), re.MULTILINE)


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_deploy_script_derives_the_name_terraform_gives_the_worker(environment: str) -> None:
    root = (ENVIRONMENTS / environment / "tub_cut.tf").read_text(encoding="utf-8")
    script = DEPLOY_SCRIPT.read_text(encoding="utf-8")

    assert 'name_prefix   = "${var.name_prefix}-${var.environment}-tub-cut"' in root
    assert 'resource_name="debate-${environment}-tub-cut"' in script
    names = without_comments((MODULE / "main.tf").read_text(encoding="utf-8"))
    for name in ("repository_name", "function_name", "log_group_name"):
        assert re.search(rf"^\s*{name}\s*= var\.name_prefix$", names, re.MULTILINE), name


def test_dev_and_prod_have_the_same_cut_worker() -> None:
    dev, prod = ((ENVIRONMENTS / name / "tub_cut.tf").read_bytes() for name in ("dev", "prod"))

    assert dev == prod
