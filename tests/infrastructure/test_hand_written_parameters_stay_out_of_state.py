"""A parameter a person fills in stays out of state, and no later edit writes over it (`v1-e39-t38`).

The tub's cookie keys and the cut worker's provider keys are created with a placeholder, and a person
stores the real value. `terraform test` shows the write-only version; it cannot see a `lifecycle` block,
so that half is read from the text here. Measured with provider 5.100.0 (the task's report):

* `value`, even under `ignore_changes`, puts the stored value into state at the next refresh;
* any other change to the parameter but a tag's writes its value again, and with an unchanged
  `value_wo_version` the value written is empty. An ignored `description` cannot be that change.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

MODULES = Path(__file__).resolve().parents[2] / "infrastructure" / "modules"
HIDES_THE_WRITE_ONLY_VALUE = {"value", "insecure_value", "value_wo", "value_wo_version", "all"}


@pytest.mark.parametrize(
    ("module", "resource"), [("evidence_search", "cookie_keys"), ("tub_cut", "provider_key")]
)
def test_a_hand_written_parameter_is_write_only_and_a_new_description_leaves_it_alone(
    module: str, resource: str
) -> None:
    text = re.sub(r"(?m)^\s*#.*\n", "", (MODULES / module / "parameters.tf").read_text(encoding="utf-8"))
    [body] = re.findall(
        rf'^resource "aws_ssm_parameter" "{resource}" \{{\n(.*?)^\}}', text, re.MULTILINE | re.DOTALL
    )
    arguments = set(re.findall(r"^\s*(\w+)\s*=", body, re.MULTILINE))
    ignored = {
        name
        for names in re.findall(r"ignore_changes\s*=\s*([^\n]+)", body)
        for name in re.findall(r"\w+", names)
    }

    assert {"value_wo", "value_wo_version"} <= arguments
    assert not {"value", "insecure_value"} & arguments
    assert not ignored & HIDES_THE_WRITE_ONLY_VALUE
    assert "description" in ignored
