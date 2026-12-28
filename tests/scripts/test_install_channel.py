"""`scripts/install_channel.sh`: what it installs, from where, on which Python, and when it refuses.

v1-e01-t09 ac2b: it never takes `debate-core` or `debate-cli` from an index.

Neither name is registered on PyPI, and the build this script installs is what a weekly launchd agent
runs unattended (v1-e34-t05). A squatter who registers either name must not be able to take over the
install. Third-party dependencies must still come from the index as normal.

These tests run the real script and the real `uv` against:

* a **release directory** holding synthetic `debate_core` / `debate_cli` wheels at a dev version,
  with `SHA256SUMS`, as `gh release download` would leave it;
* a **decoy index**, a PEP 503 directory served as `file://` and set as uv's *default* index (the
  stand-in for PyPI). It holds the one third-party dependency, `thirdparty-dep`, and squatted
  `debate-core` / `debate-cli` wheels: at the same dev version with a more specific wheel tag
  (`cpXY-none-any` for the running Python, which an installer prefers over `py3-none-any`), and at
  `99.0.0`.

Each synthetic `debate-research` prints which `debate_core` it imported, so the assertion is on
what actually runs rather than on what uv said it installed. A control test shows that the
`--find-links debate-cli==<version>` command this script used to run *does* take the decoy, so the
decoy index is live and the passing tests are not vacuous.

v1-e01-t14 adds three things, each tested here:

* **The interpreter comes from the wheel.** The synthetic `debate_core` wheel states the real
  `debate_core` pyproject's `requires-python` as its `Requires-Python`, and a `uv` shim first on
  `PATH` logs every call, so the tests see the specifier the script passed. Changing the wheel's
  bound changes the request; metadata the script cannot read makes it refuse before uv runs.
* **Rehearse, then replace.** Every check runs against an install in a temporary tool directory
  first, and a build that fails one leaves the previous install byte-for-byte as it was.
* **`--no-path-warning`** silences the PATH warning and nothing else.

v1-e01-t22 holds the real install to the rehearsal's resolution. The shim publishes a newer release
of the third-party dependency to the index the moment the rehearsal ends, and the real install must
still get the version the rehearsal checked. A control test shows that an unpinned second install
takes the newer one, so the publish is live.

v1-e01-t23 has both installs run on a Python uv manages (`--managed-python`). The stand-in for the
coach's anaconda is a copy of a uv-managed Python made outside uv's directory, which uv therefore
treats as one it does not manage. Put first on PATH with conda's base environment activated, as
`conda init` leaves a shell, it is the interpreter a plain `uv tool install` takes (a control test
shows it), and the build must not run on it. With no managed Python installed, uv must be left free
to download one: the shim records what the script allowed and then turns downloads off itself.

Offline: every URL is `file://`, the uv cache is a temporary directory, and the shim sets
`UV_PYTHON_DOWNLOADS=never` on every uv call, so uv never downloads a Python. The installs need a
Python that uv manages, that debate_core's `requires-python` admits and that uv can already find,
as CI's `uv python install` provides.

v1-e41-t43 holds both installs to the versions of the build's uv.lock, which a release carries as
`constraints.txt`. The index offers a newer `thirdparty-dep` than the file names, and the file's version
must be installed. What the file does not hold, and a file that is lost or altered, are refused.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "install_channel.sh"

VERSION = "0.1.0.dev7"
TAG = "v0.1.0-dev.7"
NEXT_VERSION = "0.1.0.dev8"
NEXT_TAG = "v0.1.0-dev.8"

CONSTRAINTS_FILE = "constraints.txt"

UV = shutil.which("uv")

# The one statement of the supported interpreter. The synthetic core wheel carries it, as the real
# wheel does, so these tests need no version of their own.
REQUIRES_PYTHON = tomllib.loads(
    (REPO_ROOT / "packages" / "debate_core" / "pyproject.toml").read_text("utf-8")
)["project"]["requires-python"]
# A bound no Python satisfies, so uv cannot find an interpreter and nothing is installed.
UNSATISFIABLE_BOUND = ">=9.1,<9.2"
# The tag an installer prefers over py3-none-any on the running Python.
RUNNING_PYTHON_TAG = f"cp{sys.version_info.major}{sys.version_info.minor}-none-any"

PATH_WARNING = "warning — `debate-research` on this PATH is"

# Settings in the caller's environment that change which Python uv picks; the tests choose their own.
# An activated conda environment is one of them (`CONDA_PREFIX`, `CONDA_DEFAULT_ENV`).
PYTHON_SELECTION_PREFIXES = ("CONDA", "_CONDA")
PYTHON_SELECTION = {"UV_PYTHON", "UV_MANAGED_PYTHON", "UV_NO_MANAGED_PYTHON", "UV_PYTHON_PREFERENCE"}


def without_python_selection(environment: dict[str, str]) -> dict[str, str]:
    return {
        name: value
        for name, value in environment.items()
        if not name.startswith(PYTHON_SELECTION_PREFIXES) and name not in PYTHON_SELECTION
    }


def write_wheel(
    directory: Path,
    name: str,
    version: str,
    *,
    requires: tuple[str, ...] = (),
    files: dict[str, str],
    console_scripts: dict[str, str] | None = None,
    tag: str = "py3-none-any",
    metadata_extra: str = "",
    with_metadata: bool = True,
) -> Path:
    """A minimal, valid wheel: the members given, METADATA, WHEEL, entry points and a RECORD.

    `metadata_extra` is appended to METADATA as it stands, header lines or a blank line and a body.
    """
    directory.mkdir(parents=True, exist_ok=True)
    distribution = name.replace("-", "_")
    info = f"{distribution}-{version}.dist-info"
    members = dict(files)
    if with_metadata:
        members[f"{info}/METADATA"] = (
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
            + "".join(f"Requires-Dist: {requirement}\n" for requirement in requires)
            + metadata_extra
        )
    members[f"{info}/WHEEL"] = f"Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: {tag}\n"
    if console_scripts:
        members[f"{info}/entry_points.txt"] = "[console_scripts]\n" + "".join(
            f"{command} = {target}\n" for command, target in console_scripts.items()
        )
    record = []
    for member, text in members.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).rstrip(b"=").decode()
        record.append(f"{member},sha256={digest},{len(text.encode())}")
    record.append(f"{info}/RECORD,,")
    members[f"{info}/RECORD"] = "\n".join(record) + "\n"
    path = directory / f"{distribution}-{version}-{tag}.whl"
    with zipfile.ZipFile(path, "w") as archive:
        for member, text in members.items():
            archive.writestr(member, text)
    return path


def core_files(origin: str) -> dict[str, str]:
    # Importing the third-party package proves it was installed, and from where the tests expect.
    return {"debate_core/__init__.py": f"import thirdparty_dep\n\nORIGIN = {origin!r}\n"}


def cli_files(origin: str, version: str, *, check_exit: int = 0, doctor_exit: int = 0) -> dict[str, str]:
    report = f'{{"version": "{version}", "channel": "dev", "cli": "{origin}", "core": debate_core.ORIGIN}}'
    return {
        "debate_cli/__init__.py": "",
        # `doctor` stands in for the real one (v1-e01-t14); anything else prints the version report.
        "debate_cli/app.py": (
            "import json\nimport sys\n\nimport debate_core\n\n\ndef main():\n"
            "    if 'doctor' in sys.argv[1:]:\n"
            f"        print('stand-in doctor, exiting {doctor_exit}')\n"
            f"        raise SystemExit({doctor_exit})\n"
            f"    print(json.dumps({report}))\n"
        ),
        # Stands in for the real post-install check (v1-e01-t17), which these wheels have nothing to
        # check with; its exit status is what install_channel.sh acts on.
        "debate_cli/installation.py": (
            f"print('stand-in installation check, exiting {check_exit}')\nraise SystemExit({check_exit})\n"
        ),
    }


def cli_wheel(
    directory: Path,
    origin: str,
    version: str,
    tag: str = "py3-none-any",
    *,
    core_version: str = VERSION,
    check_exit: int = 0,
    doctor_exit: int = 0,
) -> Path:
    return write_wheel(
        directory,
        "debate-cli",
        version,
        requires=(f"debate-core[opencaselist]=={core_version}",),
        files=cli_files(origin, version, check_exit=check_exit, doctor_exit=doctor_exit),
        console_scripts={"debate-research": "debate_cli.app:main"},
        tag=tag,
    )


@dataclass(frozen=True)
class Fixture:
    release: Path
    index_url: str
    tools: Path

    @property
    def installed(self) -> Path:
        return self.tools / "bin" / "debate-research"


def write_release(
    directory: Path,
    *,
    with_core: bool = True,
    check_exit: int = 0,
    doctor_exit: int = 0,
    version: str = VERSION,
    tag: str = TAG,
    core_metadata: str | None = f"Requires-Python: {REQUIRES_PYTHON}\n",
    core_bytes: bytes | None = None,
    constraints: str | None = None,
) -> Path:
    """The assets of a pre-release, as install_channel.sh finds them after `gh release download`.

    `core_metadata` is what the core wheel's METADATA says after its name, version and requirements
    (None: the wheel has no METADATA at all); `core_bytes` replaces the whole wheel file.
    `constraints` is the text of the build's constraints.txt (None: a build from before v1-e41-t43).
    """
    directory.mkdir(parents=True, exist_ok=True)
    if constraints is not None:
        (directory / CONSTRAINTS_FILE).write_text(constraints, encoding="utf-8")
    if with_core:
        core = write_wheel(
            directory,
            "debate-core",
            version,
            requires=("thirdparty-dep",),
            files=core_files("release"),
            metadata_extra=core_metadata or "",
            with_metadata=core_metadata is not None,
        )
        if core_bytes is not None:
            core.write_bytes(core_bytes)
    cli_wheel(
        directory, "release", version, core_version=version, check_exit=check_exit, doctor_exit=doctor_exit
    )
    (directory / "build-info.json").write_text(json.dumps({"version": version, "tag": tag}), encoding="utf-8")
    sums = [
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}"
        for path in sorted(directory.iterdir())
        if path.suffix in {".whl", ".json"} or path.name == CONSTRAINTS_FILE
    ]
    (directory / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return directory


def third_party_wheel(directory: Path, version: str) -> Path:
    """`thirdparty-dep` at `version`; the module says which version it is."""
    return write_wheel(
        directory, "thirdparty-dep", version, files={"thirdparty_dep/__init__.py": f"VERSION = {version!r}\n"}
    )


def write_decoy_index(root: Path, *, squat_versions: tuple[str, ...]) -> str:
    """A PEP 503 index holding the third-party dependency and squatted first-party wheels."""
    files = root / "files"
    third_party_wheel(files, "1.0")
    for version in squat_versions:
        for tag in ("py3-none-any", RUNNING_PYTHON_TAG):
            write_wheel(
                files,
                "debate-core",
                version,
                requires=("thirdparty-dep",),
                files=core_files(f"decoy {version} {tag}"),
                tag=tag,
                metadata_extra=f"Requires-Python: {REQUIRES_PYTHON}\n",
            )
            cli_wheel(files, f"decoy {version} {tag}", version, tag=tag)
    simple = root / "simple"
    for wheel in sorted(files.glob("*.whl")):
        add_to_index(simple, wheel)
    return simple.as_uri()


def add_to_index(simple: Path, wheel: Path) -> None:
    """List `wheel` on its project's page of the PEP 503 index at `simple`."""
    project = wheel.name.split("-", 1)[0].replace("_", "-")
    page = simple / project / "index.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    existing = page.read_text(encoding="utf-8") if page.exists() else ""
    page.write_text(existing + f'<a href="{wheel.as_uri()}">{wheel.name}</a>\n', encoding="utf-8")


def uv_environment(fixture: Fixture, tmp_path: Path) -> dict[str, str]:
    """The process environment with the decoy as uv's default index and everything else disposable.

    `uv` on PATH is a shim that logs each call (see :func:`uv_calls`) and then runs the real uv.
    """
    environment = {
        name: value
        for name, value in without_python_selection(dict(os.environ)).items()
        if name != "VIRTUAL_ENV"
        and not name.startswith(("UV_INDEX", "UV_EXTRA_INDEX", "UV_FIND_LINKS", "UV_DEFAULT_INDEX"))
        and name not in {"UV_PRERELEASE", "UV_OFFLINE", "UV_NO_INDEX", "PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL"}
    }
    environment.update(
        {
            "UV_DEFAULT_INDEX": fixture.index_url,
            "UV_CACHE_DIR": str(tmp_path / "uv-cache"),
            "UV_TOOL_DIR": str(fixture.tools / "environments"),
            "UV_TOOL_BIN_DIR": str(fixture.tools / "bin"),
            "UV_PYTHON_DOWNLOADS": "never",
            "UV_NO_CONFIG": "1",
            "PATH": f"{uv_shim(tmp_path)}{os.pathsep}{os.environ.get('PATH', '')}",
        }
    )
    return environment


def uv_shim(tmp_path: Path) -> Path:
    """A directory holding a `uv` that appends `UV_TOOL_DIR<TAB>arguments` to a log, then runs uv.

    Three settings in the script's environment change what happens around the real uv (v1-e01-t22):

    * `UV_SHIM_AFTER_REHEARSAL`: a shell script run once, at the first uv call made outside the
      rehearsal's tool directory after one made inside it, i.e. the moment the rehearsal ends and
      before anything that follows it. A test uses it to publish a newer release to the index.
    * `UV_SHIM_IGNORE_CONSTRAINTS`: drop `--constraints FILE` before running uv, as a uv that
      ignored the option would.
    * `UV_SHIM_FREEZE_EXTRA`: a line added to what `uv pip freeze` prints.

    And three more (v1-e01-t23):

    * Every call's `UV_PYTHON_DOWNLOADS`, as the script left it (`unset` when it is not set), is
      logged beside its arguments (see :func:`uv_downloads`). Then the shim sets it to `never`, so
      whatever the script allowed, the real uv never downloads a Python in a test.
    * `UV_SHIM_WITHOUT_MANAGED_PYTHON`: reject `--managed-python` exactly as uv 0.6.7 and older do.
    * `UV_SHIM_IGNORE_MANAGED_PYTHON`: drop `--managed-python`, as a uv that ignored it would.
    """
    assert UV is not None
    directory = tmp_path / "uv-shim"
    directory.mkdir(exist_ok=True)
    shim = directory / "uv"
    seen = tmp_path / "uv-shim-rehearsal-seen"
    ran = tmp_path / "uv-shim-after-rehearsal-ran"
    downloads = tmp_path / "uv-downloads.log"
    shim.write_text(
        "#!/bin/sh\n"
        f"printf '%s\\t%s\\n' \"${{UV_TOOL_DIR:-}}\" \"$*\" >> '{tmp_path / 'uv-calls.log'}'\n"
        f"printf '%s\\t%s\\n' \"${{UV_PYTHON_DOWNLOADS-unset}}\" \"$*\" >> '{downloads}'\n"
        "UV_PYTHON_DOWNLOADS=never\n"
        "export UV_PYTHON_DOWNLOADS\n"
        'if [ -n "${UV_SHIM_WITHOUT_MANAGED_PYTHON:-}" ]; then\n'
        "    for argument do\n"
        '        if [ "${argument}" = --managed-python ]; then\n'
        "            echo \"error: unexpected argument '--managed-python' found\" >&2\n"
        "            exit 2\n"
        "        fi\n"
        "    done\n"
        "fi\n"
        'if [ -n "${UV_SHIM_IGNORE_MANAGED_PYTHON:-}" ]; then\n'
        "    for argument do\n"
        "        shift\n"
        '        if [ "${argument}" = --managed-python ]; then continue; fi\n'
        '        set -- "$@" "${argument}"\n'
        "    done\n"
        "fi\n"
        'case "${UV_TOOL_DIR:-}" in\n'
        f"    *debate-research-rehearsal.*) : > '{seen}' ;;\n"
        "    *)\n"
        f"        if [ -n \"${{UV_SHIM_AFTER_REHEARSAL:-}}\" ] && [ -e '{seen}' ] && [ ! -e '{ran}' ]; then\n"
        f"            : > '{ran}'\n"
        '            sh "${UV_SHIM_AFTER_REHEARSAL}"\n'
        "        fi ;;\n"
        "esac\n"
        'if [ -n "${UV_SHIM_IGNORE_CONSTRAINTS:-}" ]; then\n'
        "    skip=\n"
        "    for argument do\n"
        "        shift\n"
        '        if [ -n "${skip}" ]; then skip=; continue; fi\n'
        '        if [ "${argument}" = --constraints ]; then skip=yes; continue; fi\n'
        '        set -- "$@" "${argument}"\n'
        "    done\n"
        "fi\n"
        'if [ -n "${UV_SHIM_FREEZE_EXTRA:-}" ] && [ "$1" = pip ] && [ "$2" = freeze ]; then\n'
        f"    '{UV}' \"$@\" || exit\n"
        "    printf '%s\\n' \"${UV_SHIM_FREEZE_EXTRA}\"\n"
        "    exit 0\n"
        "fi\n"
        f"exec '{UV}' \"$@\"\n",
        encoding="utf-8",
    )
    shim.chmod(0o755)
    return directory


def uv_calls(tmp_path: Path) -> list[tuple[str, str]]:
    """Every uv call the script made, as `(UV_TOOL_DIR, arguments)`."""
    log = tmp_path / "uv-calls.log"
    if not log.exists():
        return []
    return [tuple(line.split("\t", 1)) for line in log.read_text(encoding="utf-8").splitlines()]  # type: ignore[misc]


def uv_downloads(tmp_path: Path) -> list[tuple[str, str]]:
    """Every uv call the script made, as `(UV_PYTHON_DOWNLOADS as the script left it, arguments)`."""
    log = tmp_path / "uv-downloads.log"
    if not log.exists():
        return []
    return [tuple(line.split("\t", 1)) for line in log.read_text(encoding="utf-8").splitlines()]  # type: ignore[misc]


def tool_installs(tmp_path: Path) -> list[tuple[str, str]]:
    return [
        (tool_dir, arguments)
        for tool_dir, arguments in uv_calls(tmp_path)
        if arguments.startswith("tool install")
    ]


def install(
    fixture: Fixture, tmp_path: Path, *options: str, tag: str = TAG, **environment: str
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["sh", str(SCRIPT), *options, "--dir", str(fixture.release), tag],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path) | environment,
        check=False,
    )


def run_installed(fixture: Fixture) -> dict[str, str]:
    output = subprocess.run([str(fixture.installed)], capture_output=True, text=True, check=True).stdout
    return json.loads(output.strip().splitlines()[-1])


def installed_third_party_version(tool_directory: Path) -> str:
    """The `thirdparty-dep` version the tool environment under `tool_directory` actually imports."""
    python = tool_directory / "debate-cli" / "bin" / "python"
    return subprocess.run(
        [str(python), "-c", "import thirdparty_dep; print(thirdparty_dep.VERSION)"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


pytestmark = pytest.mark.skipif(UV is None, reason="uv is not on PATH")


@pytest.fixture(params=["same-version squat", "higher-version squat"])
def fixture(request: pytest.FixtureRequest, tmp_path: Path) -> Fixture:
    squats = (VERSION,) if request.param == "same-version squat" else (VERSION, "99.0.0")
    return Fixture(
        release=write_release(tmp_path / "release"),
        index_url=write_decoy_index(tmp_path / "decoy-index", squat_versions=squats),
        tools=tmp_path / "tools",
    )


def test_install_channel_takes_both_first_party_wheels_from_the_release_and_never_the_decoy(
    fixture: Fixture, tmp_path: Path
) -> None:
    result = subprocess.run(
        ["sh", str(SCRIPT), "--dir", str(fixture.release), TAG],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path),
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert run_installed(fixture) == {
        "version": VERSION,
        "channel": "dev",
        "cli": "release",
        "core": "release",
    }


def test_without_the_release_core_wheel_the_install_fails_instead_of_using_the_index(
    tmp_path: Path,
) -> None:
    fixture = Fixture(
        release=write_release(tmp_path / "release", with_core=False),
        index_url=write_decoy_index(tmp_path / "decoy-index", squat_versions=(VERSION, "99.0.0")),
        tools=tmp_path / "tools",
    )

    result = subprocess.run(
        ["sh", str(SCRIPT), "--dir", str(fixture.release), TAG],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path),
        check=False,
    )

    assert result.returncode != 0
    assert f"has no debate_core wheel for version {VERSION}" in result.stderr
    assert not fixture.installed.exists()


def test_an_installed_build_whose_integration_check_fails_fails_the_install(tmp_path: Path) -> None:
    """`--version` passing is not enough: the build must pass `python -m debate_cli.installation`."""
    fixture = Fixture(
        release=write_release(tmp_path / "release", check_exit=1),
        index_url=write_decoy_index(tmp_path / "decoy-index", squat_versions=()),
        tools=tmp_path / "tools",
    )

    result = subprocess.run(
        ["sh", str(SCRIPT), "--dir", str(fixture.release), TAG],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path),
        check=False,
    )

    assert result.returncode != 0
    assert "stand-in installation check, exiting 1" in result.stdout
    assert f"the build installed from {TAG} is incomplete" in result.stderr
    assert "Installed debate-research" not in result.stdout


def test_control_the_old_find_links_install_is_taken_over_by_a_same_version_squat(tmp_path: Path) -> None:
    """Why the script changed: the command it used to run installs the squatter's debate_core."""
    assert UV is not None
    fixture = Fixture(
        release=write_release(tmp_path / "release"),
        index_url=write_decoy_index(tmp_path / "decoy-index", squat_versions=(VERSION,)),
        tools=tmp_path / "tools",
    )

    subprocess.run(
        [
            UV,
            "tool",
            "install",
            "--force",
            "--python",
            REQUIRES_PYTHON,
            "--find-links",
            str(fixture.release),
            f"debate-cli=={VERSION}",
        ],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path),
        check=True,
    )

    report = run_installed(fixture)
    assert report["core"].startswith("decoy"), report
    assert report["cli"].startswith("decoy"), report


# ------------------------------------------------------------------------------------------------
# v1-e01-t14 ac1: the interpreter comes from the debate_core wheel's Requires-Python
# ------------------------------------------------------------------------------------------------


def no_squats(tmp_path: Path, **release: Any) -> Fixture:
    return Fixture(
        release=write_release(tmp_path / "release", **release),
        index_url=write_decoy_index(tmp_path / "decoy-index", squat_versions=()),
        tools=tmp_path / "tools",
    )


def test_uv_is_asked_for_the_python_the_core_wheel_requires(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    installs = tool_installs(tmp_path)
    assert len(installs) == 2, installs
    for _tool_dir, arguments in installs:
        assert f"--python {REQUIRES_PYTHON} " in arguments, arguments


def test_changing_the_bound_in_the_wheel_changes_what_uv_is_asked_for(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path, core_metadata=f"Requires-Python: {UNSATISFIABLE_BOUND}\n")

    result = install(fixture, tmp_path)

    assert result.returncode != 0
    installs = tool_installs(tmp_path)
    assert installs, "uv was never asked to install"
    assert all(f"--python {UNSATISFIABLE_BOUND} " in arguments for _tool_dir, arguments in installs), installs
    assert f"on a Python matching '{UNSATISFIABLE_BOUND}'" in result.stderr
    assert not fixture.installed.exists()


CORE_WHEEL = f"debate_core-{VERSION}-py3-none-any.whl"


@pytest.mark.parametrize(
    ("release", "refusal"),
    [
        pytest.param({"core_metadata": ""}, "states no Requires-Python", id="no Requires-Python line"),
        pytest.param(
            {"core_metadata": "Requires-Python: \n"}, "states no Requires-Python", id="empty Requires-Python"
        ),
        pytest.param(
            {"core_metadata": f"Summary: x\n\nRequires-Python: {REQUIRES_PYTHON}\n"},
            "states no Requires-Python",
            id="only in the description body",
        ),
        pytest.param(
            {"core_metadata": f"Requires-Python: {REQUIRES_PYTHON}\nRequires-Python: {REQUIRES_PYTHON}\n"},
            "more than once",
            id="stated twice",
        ),
        pytest.param(
            {"core_metadata": "Requires-Python: $(touch pwned)\n"},
            "is not a version specifier",
            id="not a specifier",
        ),
        pytest.param({"core_metadata": None}, "could not read", id="no METADATA in the wheel"),
        pytest.param({"core_bytes": b"not a zip archive"}, "could not read", id="not a zip archive"),
    ],
)
def test_metadata_that_cannot_be_read_makes_the_script_refuse_rather_than_guess(
    tmp_path: Path, release: dict[str, Any], refusal: str
) -> None:
    fixture = no_squats(tmp_path, **release)

    result = install(fixture, tmp_path)

    assert result.returncode == 1, result.stdout + result.stderr
    assert refusal in result.stderr
    assert CORE_WHEEL in result.stderr, "the refusal must name the wheel"
    assert "refusing to guess" in result.stderr
    assert tool_installs(tmp_path) == [], "uv was asked to install anyway"
    assert not fixture.installed.exists()
    assert not (tmp_path / "pwned").exists()


def test_the_script_holds_no_interpreter_version_of_its_own() -> None:
    text = SCRIPT.read_text(encoding="utf-8")

    assert "PYTHON_VERSION" not in text
    assert '--python "${REQUIRES_PYTHON}"' in text


# ------------------------------------------------------------------------------------------------
# v1-e01-t14 ac3 and ac5: rehearse in a temporary tool directory, then replace
# ------------------------------------------------------------------------------------------------


def snapshot(directory: Path) -> dict[str, tuple[object, ...]]:
    """Every entry under `directory`: kind, mode, mtime and content hash or link target."""
    entries: dict[str, tuple[object, ...]] = {}
    for path in sorted(directory.rglob("*")):
        info = path.lstat()
        relative = str(path.relative_to(directory))
        if path.is_symlink():
            entries[relative] = ("link", os.readlink(path), info.st_mode, info.st_mtime_ns)
        elif path.is_file():
            entries[relative] = (
                "file",
                hashlib.sha256(path.read_bytes()).hexdigest(),
                info.st_mode,
                info.st_mtime_ns,
            )
        else:
            entries[relative] = ("directory", info.st_mode)
    return entries


@pytest.mark.parametrize(
    ("failing", "message"),
    [
        pytest.param({"check_exit": 1}, "is incomplete", id="integration check"),
        pytest.param({"doctor_exit": 1}, "debate-research doctor failed", id="doctor"),
    ],
)
def test_a_build_failing_a_check_leaves_the_previous_install_byte_for_byte_untouched(
    tmp_path: Path, failing: dict[str, Any], message: str
) -> None:
    previous = no_squats(tmp_path)
    assert install(previous, tmp_path).returncode == 0
    # Running the build may write bytecode into its environment, so the snapshot is taken after.
    assert run_installed(previous)["version"] == VERSION
    before = snapshot(previous.tools)
    broken = Fixture(
        release=write_release(tmp_path / "next-release", version=NEXT_VERSION, tag=NEXT_TAG, **failing),
        index_url=previous.index_url,
        tools=previous.tools,
    )

    result = install(broken, tmp_path, tag=NEXT_TAG)

    assert result.returncode == 1, result.stdout + result.stderr
    assert message in result.stderr
    assert "failed a check in the rehearsal install" in result.stderr
    assert "the installed debate-research was not touched" in result.stderr
    assert snapshot(previous.tools) == before
    assert run_installed(previous)["version"] == VERSION
    # The one install uv was asked for went to a temporary directory, never to the real one.
    installs = tool_installs(tmp_path)[2:]
    assert len(installs) == 1, installs
    assert installs[0][0] != str(previous.tools / "environments")


def test_a_failing_doctor_fails_the_install_and_leaves_nothing_on_the_path(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path, doctor_exit=1)

    result = install(fixture, tmp_path)

    assert result.returncode == 1
    assert "stand-in doctor, exiting 1" in result.stdout
    assert "Installed debate-research" not in result.stdout
    assert not fixture.installed.exists()
    assert not (fixture.tools / "environments" / "debate-cli").exists()


def test_every_check_runs_in_the_rehearsal_and_again_after_the_real_install(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    for check in (
        '"version": "0.1.0.dev7"',
        "stand-in installation check, exiting 0",
        "stand-in doctor, exiting 0",
    ):
        assert result.stdout.count(check) == 2, (check, result.stdout)
    assert result.stdout.index("The rehearsal passed") > result.stdout.index("stand-in doctor, exiting 0")


def test_the_rehearsal_goes_to_a_temporary_directory_even_when_the_caller_chose_one(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    (rehearsal, _), (real, _) = tool_installs(tmp_path)
    assert real == str(fixture.tools / "environments")
    assert rehearsal != real
    assert "debate-research-rehearsal." in rehearsal
    assert not Path(rehearsal).exists(), "the rehearsal directory was left behind"
    assert run_installed(fixture)["version"] == VERSION


# ------------------------------------------------------------------------------------------------
# v1-e01-t14 ac6: --no-path-warning silences the PATH warning and nothing else
# ------------------------------------------------------------------------------------------------


def script_messages(stderr: str) -> list[str]:
    return [line for line in stderr.splitlines() if line.startswith("install_channel:")]


def test_the_path_warning_is_shown_without_the_option_and_not_with_it(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    without = install(fixture, tmp_path)
    quiet = install(fixture, tmp_path, "--no-path-warning")

    assert without.returncode == quiet.returncode == 0, without.stderr + quiet.stderr
    assert PATH_WARNING in without.stderr
    assert PATH_WARNING not in quiet.stderr
    assert script_messages(quiet.stderr) == []
    assert f"Installed debate-research {VERSION} from {TAG}" in quiet.stdout


@pytest.mark.parametrize("environment", [{"CI": "true"}, {"GITHUB_ACTIONS": "true"}, {"TERM": "dumb"}])
def test_the_warning_is_never_guessed_away_from_the_environment(
    tmp_path: Path, environment: dict[str, str]
) -> None:
    result = install(no_squats(tmp_path), tmp_path, **environment)

    assert result.returncode == 0, result.stderr
    assert PATH_WARNING in result.stderr


@pytest.mark.parametrize(
    "failing",
    [
        pytest.param({"check_exit": 1}, id="integration check"),
        pytest.param({"doctor_exit": 1}, id="doctor"),
        pytest.param({"core_metadata": ""}, id="unreadable metadata"),
    ],
)
def test_the_option_leaves_every_failure_as_it_was(tmp_path: Path, failing: dict[str, Any]) -> None:
    loud = install(no_squats(tmp_path / "loud", **failing), tmp_path / "loud")
    quiet = install(no_squats(tmp_path / "quiet", **failing), tmp_path / "quiet", "--no-path-warning")

    assert loud.returncode == quiet.returncode == 1
    assert script_messages(quiet.stderr) == [
        line.replace(str(tmp_path / "loud"), str(tmp_path / "quiet")) for line in script_messages(loud.stderr)
    ]
    assert script_messages(quiet.stderr)


def test_the_workflows_that_install_into_scratch_directories_pass_the_option() -> None:
    # validate-dev's driver passes it in scripts/validate_dev.py (tests/scripts/test_validate_dev.py).
    runs = [
        line.strip()
        for workflow in sorted((REPO_ROOT / ".github" / "workflows").glob("*.yml"))
        for line in workflow.read_text(encoding="utf-8").splitlines()
        if line.strip().startswith("sh scripts/install_channel.sh")
    ]

    assert runs, "no workflow runs scripts/install_channel.sh"
    assert all("--no-path-warning" in run for run in runs), runs


# ------------------------------------------------------------------------------------------------
# v1-e01-t22 ac1: the real install resolves exactly what the rehearsal resolved
# ------------------------------------------------------------------------------------------------

NEWER_THIRD_PARTY = "2.0"


def publish_newer_third_party_release(tmp_path: Path) -> Path:
    """A shell script that publishes `thirdparty-dep` 2.0 to the fixture's index when it runs.

    The wheel is built now, outside the index, and the script only moves it in and lists it, so
    publishing takes no Python and no time.
    """
    index = tmp_path / "decoy-index"
    staged = third_party_wheel(tmp_path / "unpublished", NEWER_THIRD_PARTY)
    published = index / "files" / staged.name
    page = index / "simple" / "thirdparty-dep" / "index.html"
    script = tmp_path / "publish-newer-release.sh"
    script.write_text(
        f"cp '{staged}' '{published}'\n"
        f"printf '%s\\n' '<a href=\"{published.as_uri()}\">{published.name}</a>' >> '{page}'\n",
        encoding="utf-8",
    )
    return script


def test_a_release_published_between_the_rehearsal_and_the_real_install_is_not_installed(
    tmp_path: Path,
) -> None:
    fixture = no_squats(tmp_path)
    publish = publish_newer_third_party_release(tmp_path)

    result = install(fixture, tmp_path, UV_SHIM_AFTER_REHEARSAL=str(publish))

    assert result.returncode == 0, result.stdout + result.stderr
    # The newer release really was on the index before the real install resolved.
    assert (tmp_path / "uv-shim-after-rehearsal-ran").exists()
    assert NEWER_THIRD_PARTY in (
        tmp_path / "decoy-index" / "simple" / "thirdparty-dep" / "index.html"
    ).read_text(encoding="utf-8")
    assert installed_third_party_version(fixture.tools / "environments") == "1.0"
    assert run_installed(fixture)["core"] == "release"


def test_control_an_unpinned_install_after_that_publish_takes_the_newer_release(tmp_path: Path) -> None:
    """Why the pins are needed: the same two installs without them resolve differently."""
    assert UV is not None
    fixture = no_squats(tmp_path)
    publish = publish_newer_third_party_release(tmp_path)
    command = [
        UV,
        "tool",
        "install",
        "--force",
        "--python",
        REQUIRES_PYTHON,
        f"debate-cli @ {(fixture.release / f'debate_cli-{VERSION}-py3-none-any.whl').as_uri()}",
        "--with",
        f"debate-core @ {(fixture.release / CORE_WHEEL).as_uri()}",
    ]
    environment = uv_environment(fixture, tmp_path)

    subprocess.run(command, capture_output=True, text=True, env=environment, check=True)
    first = installed_third_party_version(fixture.tools / "environments")
    subprocess.run(["sh", str(publish)], check=True)
    subprocess.run(command, capture_output=True, text=True, env=environment, check=True)
    second = installed_third_party_version(fixture.tools / "environments")

    assert (first, second) == ("1.0", NEWER_THIRD_PARTY)


def test_only_the_real_install_is_pinned_and_to_what_the_rehearsal_installed(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    (_, rehearsal), (_, real) = tool_installs(tmp_path)
    assert "--constraints" not in rehearsal
    assert "--constraints" in real
    # uv records the pins it was given in the tool's receipt; the first-party wheels are not among
    # them, because their verified file URLs already decide them.
    receipt = tomllib.loads(
        (fixture.tools / "environments" / "debate-cli" / "uv-receipt.toml").read_text("utf-8")
    )
    assert receipt["tool"]["constraints"] == [{"name": "thirdparty-dep", "specifier": "==1.0"}]
    assert "Pinning the real install to the 1 third-party distribution the rehearsal checked" in result.stdout


def test_a_uv_that_ignores_the_pins_is_caught_by_comparing_the_two_installs(tmp_path: Path) -> None:
    """A future uv that accepted `--constraints` and ignored it must not pass unnoticed."""
    fixture = no_squats(tmp_path)
    publish = publish_newer_third_party_release(tmp_path)

    result = install(fixture, tmp_path, UV_SHIM_AFTER_REHEARSAL=str(publish), UV_SHIM_IGNORE_CONSTRAINTS="1")

    assert result.returncode == 1, result.stdout + result.stderr
    assert "the real install is not the build the rehearsal checked" in result.stderr
    assert "-thirdparty-dep==1.0" in result.stderr
    assert f"+thirdparty-dep=={NEWER_THIRD_PARTY}" in result.stderr
    assert "Installed debate-research" not in result.stdout


@pytest.mark.parametrize(
    "line",
    [
        pytest.param("someone-elses-package @ https://example.invalid/package.whl", id="a third-party URL"),
        pytest.param("-e file:///somewhere/else", id="an editable install"),
        pytest.param("debate-core==0.1.0.dev7", id="first-party from an index"),
    ],
)
def test_a_rehearsal_holding_something_that_cannot_be_pinned_is_refused_before_the_real_install(
    tmp_path: Path, line: str
) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path, UV_SHIM_FREEZE_EXTRA=line)

    assert result.returncode == 1, result.stdout + result.stderr
    assert "cannot be pinned" in result.stderr
    assert line in result.stderr
    assert "the installed debate-research was not touched" in result.stderr
    assert len(tool_installs(tmp_path)) == 1, "the real install ran anyway"
    assert not fixture.installed.exists()


# ------------------------------------------------------------------------------------------------
# v1-e01-t23: the installed build runs on a Python that uv manages
# ------------------------------------------------------------------------------------------------

MANAGED_PYTHON_OPTION = "--managed-python"
WILL_DOWNLOAD = "uv will download one"


@pytest.fixture(scope="module")
def managed_python() -> Path:
    """A Python uv manages that debate_core's bound admits and that uv can find without a download."""
    assert UV is not None
    found = subprocess.run(
        [UV, "python", "find", "--system", MANAGED_PYTHON_OPTION, REQUIRES_PYTHON],
        capture_output=True,
        text=True,
        env=without_python_selection(dict(os.environ)) | {"UV_PYTHON_DOWNLOADS": "never"},
        check=False,
    )
    if found.returncode != 0:
        pytest.fail(
            f"uv manages no Python matching {REQUIRES_PYTHON!r}, so the installer cannot be tested "
            f"offline; `uv python install` installs one, as CI does. uv said: {found.stderr.strip()}"
        )
    return Path(found.stdout.strip())


def installation_root(executable: Path) -> Path:
    """The installation an interpreter belongs to: `<root>/bin/python3.X`, every link followed."""
    return executable.resolve().parent.parent


def unmanaged_copy(managed: Path, destination: Path) -> Path:
    """A copy of the `managed` Python at `destination`, outside uv's directory; returns its root.

    uv decides whether it manages an interpreter by where it is, so to uv this is a Python it does
    not manage, as anaconda's is: the same CPython, a different place. Only what an interpreter
    needs to run and to have a virtual environment made from it is copied: the executable, its
    libpython and the standard library, without site-packages.
    """
    executable = managed.resolve()
    source = installation_root(managed)
    (destination / "bin").mkdir(parents=True)
    shutil.copy2(executable, destination / "bin" / executable.name)
    for name in ("python3", "python"):
        (destination / "bin" / name).symlink_to(executable.name)
    (destination / "lib").mkdir()
    for library in (source / "lib").glob("libpython*"):
        shutil.copy2(library, destination / "lib" / library.name, follow_symlinks=False)
    shutil.copytree(
        source / "lib" / executable.name,
        destination / "lib" / executable.name,
        symlinks=True,
        ignore=shutil.ignore_patterns("site-packages", "__pycache__", "config-*", "test"),
    )
    (destination / "lib" / executable.name / "site-packages").mkdir()
    return destination


@pytest.fixture
def anaconda(tmp_path: Path, managed_python: Path) -> Path:
    """The stand-in for the coach's anaconda: a satisfying Python that uv does not manage."""
    return unmanaged_copy(managed_python, tmp_path / "anaconda3")


def first_on_path(tmp_path: Path, root: Path) -> str:
    """PATH with the uv shim, then `root`'s bin directory, then the rest."""
    return os.pathsep.join([str(uv_shim(tmp_path)), str(root / "bin"), os.environ.get("PATH", "")])


def conda_base_activated(tmp_path: Path, root: Path) -> dict[str, str]:
    """What `conda init` leaves in every shell: the base environment active and first on PATH."""
    return {"CONDA_PREFIX": str(root), "CONDA_DEFAULT_ENV": "base", "PATH": first_on_path(tmp_path, root)}


def tool_interpreter(tool_directory: Path) -> Path:
    """What the tool environment's `bin/python` resolves to."""
    return (tool_directory / "debate-cli" / "bin" / "python").resolve()


def test_both_installs_ask_uv_for_a_python_it_manages(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    installs = tool_installs(tmp_path)
    assert len(installs) == 2, installs
    for _tool_dir, arguments in installs:
        # Beside debate_core's own bound, which still decides the version (v1-e01-t14).
        assert MANAGED_PYTHON_OPTION in arguments.split(), arguments
        assert f"--python {REQUIRES_PYTHON} " in arguments, arguments


def test_a_conda_python_first_on_path_is_not_the_python_the_build_runs_on(
    tmp_path: Path, managed_python: Path, anaconda: Path
) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path, **conda_base_activated(tmp_path, anaconda))

    assert result.returncode == 0, result.stdout + result.stderr
    interpreter = tool_interpreter(fixture.tools / "environments")
    assert not interpreter.is_relative_to(anaconda.resolve()), interpreter
    assert interpreter.is_relative_to(installation_root(managed_python)), interpreter
    assert WILL_DOWNLOAD not in result.stdout
    assert run_installed(fixture)["core"] == "release"


def test_control_without_the_option_uv_installs_on_that_conda_python(tmp_path: Path, anaconda: Path) -> None:
    """Why the option is needed: the same install without it lands on the stand-in."""
    assert UV is not None
    fixture = no_squats(tmp_path)

    subprocess.run(
        [
            UV,
            "tool",
            "install",
            "--force",
            "--python",
            REQUIRES_PYTHON,
            f"debate-cli @ {(fixture.release / f'debate_cli-{VERSION}-py3-none-any.whl').as_uri()}",
            "--with",
            f"debate-core @ {(fixture.release / CORE_WHEEL).as_uri()}",
        ],
        capture_output=True,
        text=True,
        env=uv_environment(fixture, tmp_path) | conda_base_activated(tmp_path, anaconda),
        check=True,
    )

    assert tool_interpreter(fixture.tools / "environments").is_relative_to(anaconda.resolve())


def test_with_no_managed_python_uv_is_left_free_to_download_one_and_the_installer_says_so(
    tmp_path: Path, anaconda: Path
) -> None:
    """ac2. uv is allowed to download; the shim then refuses the download, to keep the test offline.

    The stand-in is first on PATH. Without the option uv would install on it (the PATH half of the
    control above), so the install failing here, offline, is the build refusing to run on it.
    """
    fixture = no_squats(tmp_path)
    environment = {
        name: value
        for name, value in uv_environment(fixture, tmp_path).items()
        if name != "UV_PYTHON_DOWNLOADS"
    } | {
        "UV_PYTHON_INSTALL_DIR": str(tmp_path / "no-managed-pythons"),
        "PATH": first_on_path(tmp_path, anaconda),
    }

    result = subprocess.run(
        ["sh", str(SCRIPT), "--dir", str(fixture.release), TAG],
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )

    assert f"No Python that uv manages matches '{REQUIRES_PYTHON}' yet" in result.stdout
    assert f"{WILL_DOWNLOAD} into {tmp_path / 'no-managed-pythons'}" in result.stdout
    installs = [
        (downloads, arguments)
        for downloads, arguments in uv_downloads(tmp_path)
        if arguments.startswith("tool install")
    ]
    assert installs, "uv was never asked to install"
    for downloads, arguments in installs:
        assert downloads != "never", "the script turned uv's Python downloads off"
        assert MANAGED_PYTHON_OPTION in arguments.split(), arguments
        assert "--no-python-downloads" not in arguments.split(), arguments
    # uv looked only among the Pythons it manages, found none, and was refused the download by the
    # shim; it did not fall back to the stand-in on PATH.
    assert result.returncode == 1, result.stdout + result.stderr
    assert "in managed installations" in result.stderr
    assert not fixture.installed.exists()
    assert not (fixture.tools / "environments" / "debate-cli").exists()


def test_a_uv_without_the_option_is_refused_before_anything_is_installed(tmp_path: Path) -> None:
    fixture = no_squats(tmp_path)

    result = install(fixture, tmp_path, UV_SHIM_WITHOUT_MANAGED_PYTHON="1")

    assert result.returncode == 1, result.stdout + result.stderr
    assert MANAGED_PYTHON_OPTION in result.stderr
    assert "uv 0.6.8" in result.stderr
    assert "nothing was installed" in result.stderr
    assert tool_installs(tmp_path) == []
    assert not fixture.installed.exists()


def test_a_uv_that_ignores_the_option_is_caught_in_the_rehearsal(tmp_path: Path, anaconda: Path) -> None:
    """Asking uv for a managed Python is not proof of one: the installer checks what it got."""
    fixture = no_squats(tmp_path)

    result = install(
        fixture, tmp_path, UV_SHIM_IGNORE_MANAGED_PYTHON="1", **conda_base_activated(tmp_path, anaconda)
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert "which is not a Python uv manages" in result.stderr
    assert str(anaconda) in result.stderr
    assert "the installed debate-research was not touched" in result.stderr
    assert len(tool_installs(tmp_path)) == 1, "the real install ran anyway"
    assert not fixture.installed.exists()


# ------------------------------------------------------------------------------------------------
# v1-e41-t43: third-party packages come at the versions of the build's uv.lock
# ------------------------------------------------------------------------------------------------

# As `uv export` writes it: a package of another platform stays, behind its marker.
LOCKED = "other-platform-dep==3.0 ; sys_platform == 'win32'\nthirdparty-dep==1.0\n"
NOT_LOCKED = "This build lists no constraints.txt"


def newer_release_on_the_index(tmp_path: Path, **release: Any) -> Fixture:
    """A build whose index already offers `thirdparty-dep` 2.0 beside 1.0."""
    fixture = no_squats(tmp_path, **release)
    subprocess.run(["sh", str(publish_newer_third_party_release(tmp_path))], check=True)
    return fixture


def test_the_locked_version_is_installed_though_the_index_offers_a_newer_one(tmp_path: Path) -> None:
    fixture = newer_release_on_the_index(tmp_path, constraints=LOCKED)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert installed_third_party_version(fixture.tools / "environments") == "1.0"
    assert NOT_LOCKED not in result.stdout


@pytest.mark.parametrize(
    ("constraints", "shim"),
    [
        pytest.param("some-other-dep==1.0\n", {}, id="a package the lock does not hold"),
        pytest.param(LOCKED, {"UV_SHIM_IGNORE_CONSTRAINTS": "1"}, id="a version the lock does not hold"),
    ],
)
def test_what_the_lock_does_not_hold_is_refused_before_the_real_install(
    tmp_path: Path, constraints: str, shim: dict[str, str]
) -> None:
    fixture = newer_release_on_the_index(tmp_path, constraints=constraints)

    result = install(fixture, tmp_path, **shim)

    assert result.returncode == 1, result.stdout + result.stderr
    assert f"thirdparty-dep=={NEWER_THIRD_PARTY}, which the build's uv.lock does not hold" in result.stderr
    assert "the installed debate-research was not touched" in result.stderr
    assert len(tool_installs(tmp_path)) == 1, "the real install ran anyway"
    assert not fixture.installed.exists()


def lose(constraints: Path) -> None:
    constraints.unlink()


def alter(constraints: Path) -> None:
    constraints.write_text(LOCKED.replace("==1.0", f"=={NEWER_THIRD_PARTY}"), encoding="utf-8")


def strike_from_the_checksums(constraints: Path) -> None:
    sums = constraints.with_name("SHA256SUMS")
    kept = [line for line in sums.read_text("utf-8").splitlines() if not line.endswith(CONSTRAINTS_FILE)]
    sums.write_text("\n".join(kept) + "\n", encoding="utf-8")


@pytest.mark.parametrize(
    ("damage", "refusal"),
    [
        pytest.param(lose, "SHA256SUMS lists constraints.txt, which is not in", id="listed and missing"),
        pytest.param(alter, "SHA256SUMS verification failed", id="listed and altered"),
        pytest.param(
            strike_from_the_checksums,
            "constraints.txt is not listed in SHA256SUMS",
            id="there and not listed",
        ),
    ],
)
def test_a_constraints_file_that_is_not_the_published_one_is_refused(
    tmp_path: Path, damage: Callable[[Path], None], refusal: str
) -> None:
    fixture = no_squats(tmp_path, constraints=LOCKED)
    damage(fixture.release / CONSTRAINTS_FILE)

    result = install(fixture, tmp_path)

    assert result.returncode == 1, result.stdout + result.stderr
    assert refusal in result.stderr
    assert tool_installs(tmp_path) == [], "uv was asked to install anyway"


def test_a_build_from_before_the_constraints_file_installs_as_it_did_and_says_so(tmp_path: Path) -> None:
    fixture = newer_release_on_the_index(tmp_path)

    result = install(fixture, tmp_path)

    assert result.returncode == 0, result.stdout + result.stderr
    assert installed_third_party_version(fixture.tools / "environments") == NEWER_THIRD_PARTY
    assert result.stdout.count(NOT_LOCKED) == 1
