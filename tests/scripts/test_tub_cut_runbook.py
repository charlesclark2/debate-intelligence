"""The cut worker's runbook: its order, its Wednesday refusals and what it never touches (`v1-e42-t08`, ac5).

`docs/runbooks/cut-worker.md` is what the operator pastes, for dev and then prod. Its blocks are read out
of it here, and those that change something are run with every tool stubbed: on a Wednesday none may reach
Terraform or AWS, and on another day each must do what its step says.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
from tests.scripts.stub_calls import clear_calls, read_calls, write_stub

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = REPO_ROOT / "docs" / "runbooks" / "cut-worker.md"
DIGEST = "sha256:" + "ab" * 32
TUESDAY, WEDNESDAY = "2", "3"
PILOT_LINES = 'evidence_search_deployer_user_names = ["x"]\nevidence_search_accounts_user_names = ["x"]\n'


def blocks() -> list[str]:
    return re.findall(r"^```bash\n(.*?)^```$", RUNBOOK.read_text(encoding="utf-8"), re.MULTILINE | re.DOTALL)


def first(environment: str, *words: str) -> int:
    """Where the first block for `environment` that holds every one of `words` is."""
    for number, block in enumerate(blocks()):
        if all(word in block for word in (*words, environment)):
            return number
    raise AssertionError(f"no block for {environment} holds {words}")


def order(environment: str) -> list[int]:
    return [
        first(environment, "plan -input=false", "-out=cut-worker.tfplan"),
        first(environment, "apply -input=false cut-worker.tfplan"),
        first(environment, f"store_cut_worker_key {environment} openalex-key"),
        first(environment, f"store_cut_worker_key {environment} api-data-gov-key"),
        first(environment, f"tub_cut_deploy.sh {environment} --dry-run"),
        first(environment, f"tub_cut_deploy.sh {environment}\n"),
        first(environment, "DIGEST=", f"envs/{environment}/owner.auto.tfvars"),
        first(environment, "plan -input=false", "-out=cut-worker-function.tfplan"),
        first(environment, "apply -input=false cut-worker-function.tfplan"),
        first(environment, f"tub_cut_deploy.sh {environment} --read-back"),
    ]


def test_the_runbook_gives_the_order_for_dev_and_then_for_prod() -> None:
    dev, prod = order("dev"), order("prod")

    assert dev == sorted(dev)
    assert prod == sorted(prod)
    assert dev[-1] < prod[0]


def test_the_runbook_says_first_that_no_step_redeploys_the_tub() -> None:
    after_the_title = RUNBOOK.read_text(encoding="utf-8").split("\n# ", 1)[1].split("\n\n")[1]

    assert after_the_title.startswith("**No step here redeploys the tub's own function")


def test_no_block_deploys_or_updates_the_tubs_own_function() -> None:
    for block in blocks():
        assert "scripts/tub_deploy.sh" not in block
        assert not re.search(r"--function-name debate-(dev|prod)-tub(?!-cut)", block)
        assert not re.search(r"--repository-name debate-(dev|prod)-tub(?!-cut)", block)


def test_no_block_applies_without_a_plan_somebody_has_read() -> None:
    applies = [block for block in blocks() if re.search(r"terraform\b.* apply\b", block)]

    assert len(applies) == 5
    for block in applies:
        assert re.search(r"apply -input=false (cut-worker(-function)?|cutting-access)\.tfplan", block)
        assert " plan -" not in block


@pytest.fixture
def pasted(tmp_path: Path) -> Pasted:
    return Pasted(tmp_path)


class Pasted:
    """One block, pasted into a shell whose `terraform`, `aws` and `date` are stubs."""

    def __init__(self, root: Path) -> None:
        self.checkout = root / "checkout"
        self.stubs = root / "stubs"
        self.stubs.mkdir()
        self.call_dir = root / "calls"
        for environment in ("dev", "prod"):
            directory = self.checkout / "infrastructure" / "envs" / environment
            directory.mkdir(parents=True)
            (directory / "tub_cut.tf").touch()
            for name in ("cut-worker", "cut-worker-function"):
                (directory / f"{name}.tfplan").touch()
            self.tfvars(environment).write_text(PILOT_LINES, encoding="utf-8")
        (self.checkout / "scripts").mkdir()
        write_stub(self.checkout / "scripts", "tub_cut_deploy.sh", "")
        write_stub(self.stubs, "terraform", "")
        write_stub(self.stubs, "aws", "echo 111122223333\n")
        self.calls: list[list[str]] = []

    def tfvars(self, environment: str) -> Path:
        return self.checkout / "infrastructure" / "envs" / environment / "owner.auto.tfvars"

    def run(self, block: str, *, weekday: str = TUESDAY, **environment: str) -> str:
        (self.stubs / "date").write_text(
            f'#!/bin/bash\n[ "$TZ" = America/Chicago ] && echo {weekday}\n', encoding="utf-8"
        )
        (self.stubs / "date").chmod(0o755)
        clear_calls(self.call_dir)
        bash = shutil.which("bash")
        assert bash
        completed = subprocess.run(
            [bash, "-c", block],
            capture_output=True,
            text=True,
            cwd=self.checkout,
            env={
                "PATH": f"{self.stubs}:/usr/bin:/bin",
                "WT": str(self.checkout),
                "MAIN_WT": str(self.checkout),
                "STUB_CALL_DIR": str(self.call_dir),
                **environment,
            },
            timeout=30,
        )
        self.calls = [call for call in read_calls(self.call_dir) if call[0] != "date"]
        return completed.stdout + completed.stderr


def changing_blocks() -> list[str]:
    """The blocks that apply, or point the function at another image, without the deploy script's refusal.

    `cutting_access_apply`, which only defines a function, is `tests/docs/test_cutting_access_runbook.py`'s.
    """
    return [
        block
        for block in blocks()
        if re.search(r"terraform\b.* apply\b|update-function-code", block)
        and not block.startswith("cutting_access_apply() (")
    ]


def test_the_runbooks_changing_blocks_are_the_four_applies_and_the_rollback() -> None:
    assert len(changing_blocks()) == 5


@pytest.mark.parametrize("number", range(5))
def test_a_block_that_changes_something_stops_on_a_wednesday(pasted: Pasted, number: int) -> None:
    block = changing_blocks()[number]

    said = pasted.run(block, weekday=WEDNESDAY)

    assert "STOP: it is Wednesday" in said
    assert pasted.calls == []
    pasted.run(block, weekday=TUESDAY)
    assert pasted.calls != []


def test_a_key_is_not_stored_on_a_wednesday(pasted: Pasted) -> None:
    [store] = [block for block in blocks() if block.startswith("store_cut_worker_key() {")]

    said = pasted.run(f"{store}\nstore_cut_worker_key dev openalex-key", weekday=WEDNESDAY)

    assert "STOP: it is Wednesday" in said
    assert pasted.calls == []


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_an_apply_applies_the_saved_plan_of_its_own_environment(pasted: Pasted, environment: str) -> None:
    pasted.run(blocks()[order(environment)[1]])

    assert pasted.calls == [
        [
            "terraform",
            f"-chdir=infrastructure/envs/{environment}",
            "apply",
            "-input=false",
            "cut-worker.tfplan",
        ]
    ]


@pytest.mark.parametrize("override", ["DEBATE_ENV", "TF_VAR_tub_cut_image_digest", "TF_DATA_DIR"])
def test_a_plan_or_apply_stops_on_a_leftover_override(pasted: Pasted, override: str) -> None:
    for number in (0, 1, 7, 8):
        said = pasted.run(blocks()[order("dev")[number]], **{override: "x"})

        assert "STOP: a DEBATE_ or Terraform override" in said
        assert pasted.calls == []


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_digest_goes_in_once_and_the_plan_wants_it(pasted: Pasted, environment: str) -> None:
    put, plan = (blocks()[order(environment)[number]] for number in (6, 7))
    assert "does not hold the digest line once" in pasted.run(plan)

    assert "STOP: DIGEST is not" in pasted.run(put)
    assert pasted.tfvars(environment).read_text(encoding="utf-8") == PILOT_LINES
    named = re.sub(r"DIGEST='[^']*'", f"DIGEST='{DIGEST}'", put)
    assert f'tub_cut_image_digest = "{DIGEST}"' in pasted.run(named)
    assert "STOP: owner.auto.tfvars already names" in pasted.run(named)

    assert pasted.tfvars(environment).read_text(encoding="utf-8").count(DIGEST) == 1
    pasted.run(plan)
    assert [call[2] for call in pasted.calls][:2] == ["init", "plan"]


def test_a_plan_without_the_tubs_two_lines_stops(pasted: Pasted) -> None:
    pasted.tfvars("dev").write_text("", encoding="utf-8")

    assert "STOP: owner.auto.tfvars lacks the tub's two lines" in pasted.run(blocks()[order("dev")[0]])
    assert pasted.calls == []
