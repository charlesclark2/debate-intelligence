"""Every workflow job names a fixed runner image, never a moving `-latest` label (v1-e01-t15 ac8).

GitHub moves `ubuntu-latest` to Ubuntu 26 from 2026-10-19. A new image brings a new python3, a new
shellcheck and a new gh, and any of them could change what a promotion check decides. Pinning makes
that change a pull request someone reviews instead of a date in GitHub's calendar.

uv is pinned the same way (PM ruling Q20 A, 2026-12-17). setup-uv with no version installs the
newest uv. On 2026-12-17 that was 0.14.0, outside the pyprojects' `uv_build>=0.11.7,<0.12`, so uv
could no longer build the wheels with its own backend and every offline build in
tests/scripts/test_wheel_contents.py failed. Moving uv is a pull request that bumps that range too.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_FILES = sorted((REPO_ROOT / ".github" / "workflows").glob("*.y*ml"))
# ubuntu-24.04-arm: validate-dev's image job builds the weekly cloud run's arm64 image natively
# (v1-e40-t03). Pinned like the other, never ubuntu-latest-arm.
PINNED_RUNNERS = {"ubuntu-24.04", "ubuntu-24.04-arm"}


def strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from strings(key)
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)


def test_there_are_workflows_to_check() -> None:
    assert len(WORKFLOW_FILES) >= 6


@pytest.mark.parametrize("path", WORKFLOW_FILES, ids=lambda path: path.name)
def test_every_job_runs_on_a_pinned_image(path: Path) -> None:
    flow = yaml.safe_load(path.read_text(encoding="utf-8"))
    for name, job in flow["jobs"].items():
        if "uses" in job:
            continue  # a call to a reusable workflow names its runners there
        assert job.get("runs-on") in PINNED_RUNNERS, f"{path.name}: job {name} runs on {job.get('runs-on')!r}"


@pytest.mark.parametrize("path", WORKFLOW_FILES, ids=lambda path: path.name)
def test_no_value_anywhere_in_a_workflow_names_a_latest_runner(path: Path) -> None:
    """A matrix or an env value could carry the label into runs-on through an expression."""
    flow = yaml.safe_load(path.read_text(encoding="utf-8"))
    offenders = [value for value in strings(flow) if "-latest" in value]
    assert offenders == [], f"{path.name}: {offenders}"


SETUP_UV = "astral-sh/setup-uv@"
WORKFLOWS_THAT_INSTALL_UV = {
    "ci.yml",
    "dev-prerelease.yml",
    "prompt-promotion.yml",
    "refresh-generated-files.yml",
    "release.yml",
    "validate-dev.yml",
}
MEMBER_PYPROJECTS = sorted((REPO_ROOT / "packages").glob("*/pyproject.toml"))
EXACT_VERSION = re.compile(r"\d+\.\d+\.\d+")


def setup_uv_steps(path: Path) -> list[dict[str, Any]]:
    flow = yaml.safe_load(path.read_text(encoding="utf-8"))
    return [
        step
        for job in flow["jobs"].values()
        for step in job.get("steps", [])
        if str(step.get("uses", "")).startswith(SETUP_UV)
    ]


def pinned_uv(step: dict[str, Any]) -> str:
    return str((step.get("with") or {}).get("version", ""))


def uv_build_requirements() -> dict[str, SpecifierSet]:
    requirements: dict[str, SpecifierSet] = {}
    for path in MEMBER_PYPROJECTS:
        build_system = tomllib.loads(path.read_text(encoding="utf-8"))["build-system"]
        assert build_system["build-backend"] == "uv_build", path
        listed = [Requirement(text) for text in build_system["requires"]]
        (uv_build,) = [item for item in listed if canonicalize_name(item.name) == "uv-build"]
        requirements[path.parent.name] = uv_build.specifier
    return requirements


def test_every_workflow_that_installs_uv_is_found() -> None:
    found = {path.name for path in WORKFLOW_FILES if setup_uv_steps(path)}
    assert found >= WORKFLOWS_THAT_INSTALL_UV


@pytest.mark.parametrize("path", WORKFLOW_FILES, ids=lambda path: path.name)
def test_every_setup_uv_step_pins_an_exact_uv_version(path: Path) -> None:
    unpinned = [
        (step.get("name", step["uses"]), pinned_uv(step))
        for step in setup_uv_steps(path)
        if not EXACT_VERSION.fullmatch(pinned_uv(step))
    ]
    assert unpinned == [], f"{path.name}: setup-uv steps without an exact version: {unpinned}"


def test_every_workflow_pins_the_same_uv() -> None:
    versions = {pinned_uv(step) for path in WORKFLOW_FILES for step in setup_uv_steps(path)}
    assert len(versions) == 1, versions


def test_the_pinned_uv_builds_the_wheels_with_its_own_backend() -> None:
    """uv builds offline with its own backend only inside every member's uv_build requirement."""
    requirements = uv_build_requirements()
    assert set(requirements) == {"debate_api", "debate_cli", "debate_core", "debate_workers"}
    versions = {pinned_uv(step) for path in WORKFLOW_FILES for step in setup_uv_steps(path)}
    outside = [
        (version, member, str(specifier))
        for version in sorted(versions)
        for member, specifier in requirements.items()
        if not EXACT_VERSION.fullmatch(version) or version not in specifier
    ]
    assert versions, "no setup-uv step found"
    assert outside == [], f"pinned uv outside a uv_build requirement: {outside}"
