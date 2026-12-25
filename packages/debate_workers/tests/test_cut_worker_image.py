"""The worker as it is deployed: the environment Terraform gives it and the files in its image (`v1-e42-t08`).

ADR-0021 (3): every worker, dev and prod, runs with strict links on and the refused hosts filled in, and
nothing about a deployment may turn either off. Two things reach a deployed worker besides its code: the
function's environment and the image's files. Both are read here from what builds them,
`infrastructure/modules/tub_cut/worker_function.tf` and `packages/debate_workers/Dockerfile`, so a setting
added to either fails here. `terraform test` holds the environment's values
(`infrastructure/modules/tub_cut/tests/`), and `tests/scripts/test_tub_cut_deploy.py` the staging.
"""

from __future__ import annotations

import importlib
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from debate_core.application.cut_jobs.record import CutState
from debate_core.application.cut_jobs.worker_settings import (
    CUT_WORKER_SETTINGS_PATH,
    load_cut_worker_settings,
)
from debate_core.domain.refused_link_hosts import REFUSED_LINK_HOSTS

from .cut_worker_world import ENVIRONMENT, REPOSITORY_ROOT, CutWorkerWorld

WORKER_FUNCTION = REPOSITORY_ROOT / "infrastructure" / "modules" / "tub_cut" / "worker_function.tf"
ENVIRONMENT_ROOTS = REPOSITORY_ROOT / "infrastructure" / "envs"
DOCKERFILE = REPOSITORY_ROOT / "packages" / "debate_workers" / "Dockerfile"


def function_environment(terraform: str) -> list[str]:
    """The names in the function's `environment` block, in order."""
    [block] = re.findall(r"environment \{\s*variables = \{\n(.*?)\n\s*\}\n", terraform, re.DOTALL)
    return [line.split("=")[0].strip() for line in block.splitlines()]


def dockerfile_instructions(dockerfile: str) -> list[tuple[str, str]]:
    """Every instruction and its argument, continued lines joined and comments left out."""
    lines = [line for line in dockerfile.splitlines() if not line.startswith("#")]
    joined = re.sub(r"\\\n\s*", "", "\n".join(lines))
    return [(line.split()[0], line.split(maxsplit=1)[1]) for line in joined.splitlines() if line.strip()]


@pytest.fixture(scope="module")
def image_files(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The image's files: what git tracks of `config/` and `prompts/`, as the deploy script stages them."""
    listed = subprocess.run(
        ["git", "-C", str(REPOSITORY_ROOT), "ls-files", "-z", "--", "config", "prompts"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    root = tmp_path_factory.mktemp("image-files")
    for path in filter(None, listed.split("\0")):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY_ROOT / path, root / path)
    return root


def test_the_functions_environment_is_the_names_the_worker_reads_and_no_setting() -> None:
    names = function_environment(WORKER_FUNCTION.read_text(encoding="utf-8"))

    assert sorted(names) == sorted(set(ENVIRONMENT) - {"AWS_REGION"})
    assert not [name for name in names if name.startswith("DEBATE_")]


def test_the_image_sets_no_variable_and_runs_the_workers_handler() -> None:
    instructions = dockerfile_instructions(DOCKERFILE.read_text(encoding="utf-8"))

    assert [name for name, _ in instructions] == ["ARG", "FROM", "COPY", "COPY", "RUN", "COPY", "RUN", "CMD"]
    assert instructions[0] == ("ARG", "PYTHON_VERSION")
    assert "DEBATE_" not in repr(instructions)
    [handler] = [argument for name, argument in instructions if name == "CMD"]
    module, _, function = handler.strip('[]"').rpartition(".")
    assert callable(getattr(importlib.import_module(module), function))


def test_the_images_files_are_where_the_function_is_told_they_are() -> None:
    told = re.search(r'image_files_root = "([^"]+)"', WORKER_FUNCTION.read_text(encoding="utf-8"))
    assert told

    copies = [
        argument
        for name, argument in dockerfile_instructions(DOCKERFILE.read_text(encoding="utf-8"))
        if name == "COPY"
    ]

    assert f"files/ {told.group(1)}/" in copies


def test_the_images_settings_keep_strict_links_and_every_refused_host(
    image_files: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in function_environment(WORKER_FUNCTION.read_text(encoding="utf-8")):
        monkeypatch.setenv(name, "set-by-terraform")

    settings = load_cut_worker_settings(image_files, data_dir=Path("/tmp/cut-job"))

    assert settings.http.strict_links is True
    assert set(settings.http.refused_hosts) == set(REFUSED_LINK_HOSTS)


def test_a_cut_job_runs_to_its_end_on_the_images_files_alone(
    cut_world: CutWorkerWorld, image_files: Path
) -> None:
    """The read-back stops before the prompts and taxonomy are read, so this shows they are there."""
    cut_world.queue()

    job = cut_world.run(cut_world.worker(environment={**ENVIRONMENT, "TUB_CUT_FILES_ROOT": str(image_files)}))

    assert (job.state, job.failure) == (CutState.DONE, None)


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_workers_model_grant_is_read_from_the_routing_file_it_runs(environment: str) -> None:
    root = (ENVIRONMENT_ROOTS / environment / "tub_cut.tf").read_text(encoding="utf-8")
    granted = re.findall(
        r'^\s*routing_file\s*= "\$\{path\.root\}/\.\./\.\./\.\./([^"]+)"', root, re.MULTILINE
    )
    settings = load_cut_worker_settings(REPOSITORY_ROOT, data_dir=Path("/tmp/cut-job"))

    assert [REPOSITORY_ROOT / path for path in granted] == [settings.models.routing_file]
    assert str(CUT_WORKER_SETTINGS_PATH) == "config/cut_worker.toml"
