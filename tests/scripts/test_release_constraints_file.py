"""Both release workflows publish `constraints.txt`: the third-party versions of the commit's uv.lock
(v1-e41-t43). `scripts/install_channel.sh` holds the install to it (`test_install_channel.py`).

Each workflow's own step is run here, on this checkout's lock, and its file is compared with what the lock
says. The step needs no network: `uv export --frozen` only reads the lock.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
STEP = "Write constraints.txt, the third-party versions of this commit's uv.lock"


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not on PATH")
@pytest.mark.parametrize(("workflow", "job"), [("release.yml", "build"), ("dev-prerelease.yml", "publish")])
def test_the_release_carries_the_locks_versions_with_their_checksum(
    tmp_path: Path, workflow: str, job: str
) -> None:
    flow = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / workflow).read_text(encoding="utf-8"))
    steps = flow["jobs"][job]["steps"]
    names = [str(step.get("name", "")) for step in steps]
    assert names.index(STEP) < names.index("Write SHA256SUMS")
    assert "constraints.txt" in steps[names.index("Write SHA256SUMS")]["run"].splitlines()[0]
    published = [line for line in str(flow).split("gh release create")[1:] if "/constraints.txt" in line]
    assert len(published) == 1

    command = steps[names.index(STEP)]["run"].replace("dist/constraints.txt", f"{tmp_path}/constraints.txt")
    subprocess.run(
        ["bash", "-e", "-c", command],
        cwd=REPO_ROOT,
        env=os.environ | {"UV_OFFLINE": "1"},
        capture_output=True,
        check=True,
    )

    lines = (tmp_path / "constraints.txt").read_text(encoding="utf-8").splitlines()
    held = {(name, version) for name, version in (re.split("==| ;", line)[:2] for line in lines)}
    lock = tomllib.loads((REPO_ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    versions = {(package["name"], package["version"]) for package in lock if "version" in package}
    assert held <= versions
    # The page and PDF readers, and boto3 from another of the extras the command line declares.
    assert {"trafilatura", "pypdf", "lxml", "boto3"} <= {name for name, _ in held}
    assert not {name for name, _ in held if name.startswith("debate-")}, "the verified wheels decide those"
    # One file for a Mac and the Linux image: Linux's keychain packages are there, behind the marker.
    assert any(re.fullmatch(r"secretstorage==\S+ ; sys_platform == 'linux'", line) for line in lines)
