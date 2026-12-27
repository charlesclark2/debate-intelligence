"""Tests for `scripts/tub_cut_deploy.sh`, the operator's deploy path for the tub's cut worker.

As for `scripts/tub_deploy.sh` (`tests/scripts/test_tub_deploy.py`), the script runs against a throwaway
checkout, every tool it calls is a stub that records its argv, and `PATH` holds the stubs and a few
ordinary utilities. Nothing here builds an image or reaches a registry, an AWS account or the network.
`date` is a stub too, so a test says which day it is.

What is asserted (`v1-e42-t08`, ac5):

* the worker runs the pushed image by digest, never by tag, and the script reads the digest back;
* the read-back invokes the worker with a job id that does not exist, and only `not-claimed` passes;
* the script refuses to name the tub's own function, as an argument or as its own slip, and no call it
  makes names that function or its repository;
* an environment's first deploy pushes, and prints the line that makes Terraform create the function;
* nothing is pushed on a Wednesday in Chicago, and prod is built from a clean `main`;
* the image holds the files git tracks and no others.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from tests.scripts.stub_calls import clear_calls, read_calls, write_stub

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_NAME = "tub_cut_deploy.sh"
DEPLOY_SCRIPT = REPO_ROOT / "scripts" / SCRIPT_NAME
PYTHON_DECLARATION = REPO_ROOT / "packages" / "debate_core" / "pyproject.toml"

HEAD_SHA = "1" * 40
ACCOUNT_ID = "111122223333"
DIGEST = "sha256:" + "ab" * 32
OTHER_DIGEST = "sha256:" + "cd" * 32
REPOSITORY = f"{ACCOUNT_ID}.dkr.ecr.us-east-1.amazonaws.com/debate-dev-tub-cut"
NOT_CLAIMED = '{"outcome": "not-claimed"}'
TUESDAY, WEDNESDAY = "2", "3"

THE_TUB = re.compile(r"debate-(dev|prod)-tub(?!-cut|-deployer)")
"""The tub's own function, repository or log, as distinct from its cut worker and its deployer's profile."""

TRACKED = ("config/cut_worker.toml", "config/model_routing.prod.yaml", "prompts/prompts.lock.json")

ORDINARY_UTILITIES = (
    "bash",
    "env",
    "dirname",
    "basename",
    "cat",
    "cp",
    "sed",
    "head",
    "tr",
    "grep",
    "mktemp",
    "rm",
    "mkdir",
    "touch",
)


@dataclass(frozen=True)
class DeployRun:
    returncode: int
    stdout: str
    stderr: str
    calls: list[list[str]]

    def calls_to(self, tool: str) -> list[list[str]]:
        return [call[1:] for call in self.calls if call[0] == tool]

    def aws_calls(self, operation: str) -> list[list[str]]:
        return [call for call in self.calls_to("aws") if operation in call]

    @property
    def changed_something(self) -> bool:
        """Whether a run pushed an image or updated a function."""
        pushed = any(call[0] == "push" for call in self.calls_to("docker"))
        return pushed or bool(self.aws_calls("update-function-code"))


def option(call: list[str], name: str) -> str:
    return call[call.index(name) + 1]


@dataclass
class World:
    root: Path
    stub_dir: Path
    call_dir: Path

    weekday: str = TUESDAY
    branch: str = "main"
    porcelain: str = ""
    origin_main: str = HEAD_SHA
    docker_installed: bool = True
    docker_daemon: str = "running"
    build_fails: bool = False
    function: str = "exists"
    update_fails: bool = False
    running_image: str = f"{REPOSITORY}@{DIGEST}"
    function_error: str = "None"
    answer: str = NOT_CLAIMED
    invoke_fails: bool = False
    tracked: tuple[str, ...] = TRACKED
    environment: dict[str, str] = field(default_factory=dict[str, str])

    @property
    def state(self) -> Path:
        return self.root / ".stub-state"

    @property
    def script(self) -> Path:
        return self.root / "scripts" / SCRIPT_NAME

    def write_stubs(self) -> None:
        state = self.state
        write_stub(
            self.stub_dir,
            "date",
            f"""
case "$*" in
  "+%u") [ "${{TZ:-}}" = "America/Chicago" ] && cat "{state}/weekday" || echo "no-zone" ;;
  *) echo "20261222T000000Z" ;;
esac
""",
        )
        write_stub(
            self.stub_dir,
            "git",
            f"""
for argument in "$@"; do
  case "${{argument}}" in
    ls-files)
      cat "{state}/tracked"
      case " $* " in *" --others "*) [ ! -e config/.env ] || printf 'config/.env\\0' ;; esac
      exit 0
      ;;
    status) cat "{state}/porcelain"; exit 0 ;;
    --abbrev-ref) cat "{state}/branch"; exit 0 ;;
    fetch) exit 0 ;;
    origin/main) cat "{state}/origin-main"; exit 0 ;;
    HEAD) echo "{HEAD_SHA}"; exit 0 ;;
  esac
done
""",
        )
        # `docker login` reads its stdin, so the `aws` that writes it never meets a closed pipe.
        write_stub(
            self.stub_dir,
            "docker",
            f"""
case "${{1:-}} ${{2:-}}" in
  "login "*) cat > "{state}/docker-login-stdin" ;;
  "info "*) [ "$(cat "{state}/daemon")" = "running" ] ;;
  "buildx build")
    [ ! -e "{state}/build-fails" ] || exit 1
    cp -R "${{@: -1}}" "{state}/context"
    ;;
  "image inspect") image="${{@: -1}}"; echo "${{image%:*}}@{DIGEST}" ;;
esac
""",
        )
        if not self.docker_installed:
            (self.stub_dir / "docker").unlink()
        write_stub(
            self.stub_dir,
            "uv",
            """
previous=""
wheel="stub"
for argument in "$@"; do
  case "${previous}" in
    --output-file) echo "boto3==0.0.0 --hash=sha256:00" > "${argument}" ;;
    --package) wheel="${argument}" ;;
    --out-dir) touch "${argument}/${wheel}.whl" ;;
  esac
  previous="${argument}"
done
""",
        )
        write_stub(
            self.stub_dir,
            "aws",
            f"""
echo "${{AWS_PROFILE:-}}" >> "{state}/profiles"
case "$*" in
  *"sts get-caller-identity"*) echo "{ACCOUNT_ID}" ;;
  *"ecr get-login-password"*) echo "stub-registry-password" ;;
  *"lambda get-function-configuration"*)
    case "$(cat "{state}/function")" in
      missing) echo "An error occurred (ResourceNotFoundException): Function not found" >&2; exit 254 ;;
      denied) echo "An error occurred (AccessDeniedException): not authorized" >&2; exit 254 ;;
    esac
    ;;
  *"lambda update-function-code"*) [ ! -e "{state}/update-fails" ] || exit 254 ;;
  *"lambda get-function "*) cat "{state}/running-image" ;;
  *"lambda invoke"*)
    [ ! -e "{state}/invoke-fails" ] || exit 254
    cat "{state}/answer" > "${{@: -1}}"
    cat "{state}/function-error"
    ;;
esac
""",
        )

    def write_state(self) -> None:
        shutil.rmtree(self.state, ignore_errors=True)
        self.state.mkdir()
        for name, value in {
            "weekday": self.weekday,
            "branch": self.branch,
            "porcelain": self.porcelain,
            "origin-main": self.origin_main,
            "daemon": self.docker_daemon,
            "function": self.function,
            "running-image": self.running_image,
            "function-error": self.function_error,
            "answer": self.answer,
            "tracked": "".join(f"{path}\0" for path in self.tracked),
        }.items():
            (self.state / name).write_text(value, encoding="utf-8")
        for name, wanted in {
            "build-fails": self.build_fails,
            "update-fails": self.update_fails,
            "invoke-fails": self.invoke_fails,
        }.items():
            if wanted:
                (self.state / name).touch()

    def run(self, *arguments: str) -> DeployRun:
        self.write_state()
        self.write_stubs()
        clear_calls(self.call_dir)
        completed = subprocess.run(
            [str(self.root / ".sandbox-bin" / "bash"), str(self.script), *arguments],
            capture_output=True,
            text=True,
            env={
                "PATH": f"{self.stub_dir}:{self.root / '.sandbox-bin'}",
                "HOME": str(self.root),
                "TMPDIR": str(self.root / ".tmp"),
                "STUB_CALL_DIR": str(self.call_dir),
                **self.environment,
            },
            cwd=self.root,
            timeout=60,
        )
        return DeployRun(completed.returncode, completed.stdout, completed.stderr, read_calls(self.call_dir))

    @property
    def profiles_used(self) -> set[str]:
        return set((self.state / "profiles").read_text(encoding="utf-8").splitlines())

    @property
    def staged(self) -> set[str]:
        """Every file in the build context the image was built from."""
        context = self.state / "context"
        return {str(path.relative_to(context)) for path in context.rglob("*") if path.is_file()}


@pytest.fixture
def world(tmp_path: Path) -> Iterator[World]:
    """A throwaway checkout with the script, the Python declaration and the files the image takes."""
    root = tmp_path / "checkout"
    (root / "scripts").mkdir(parents=True)
    shutil.copy2(DEPLOY_SCRIPT, root / "scripts" / SCRIPT_NAME)
    (root / "packages" / "debate_core").mkdir(parents=True)
    shutil.copy2(PYTHON_DECLARATION, root / "packages" / "debate_core" / "pyproject.toml")
    for path in TRACKED:
        (root / path).parent.mkdir(exist_ok=True)
        (root / path).write_text("{}\n", encoding="utf-8")
    (root / ".tmp").mkdir()

    sandbox = root / ".sandbox-bin"
    sandbox.mkdir()
    for utility in ORDINARY_UTILITIES:
        found = shutil.which(utility)
        assert found, f"{utility} is not on this machine's PATH"
        (sandbox / utility).symlink_to(found)

    stub_dir = tmp_path / "stub-bin"
    stub_dir.mkdir()
    yield World(root=root, stub_dir=stub_dir, call_dir=tmp_path / "calls")


# --- Push by digest ---------------------------------------------------------------------------


def test_the_worker_is_pointed_at_the_pushed_digest_and_never_at_a_tag(world: World) -> None:
    run = world.run("dev")

    assert run.returncode == 0, run.stderr
    assert [call[1] for call in run.calls_to("docker") if call[0] == "push"] == [f"{REPOSITORY}:{HEAD_SHA}"]
    [update] = run.aws_calls("update-function-code")
    assert option(update, "--function-name") == "debate-dev-tub-cut"
    assert option(update, "--image-uri") == f"{REPOSITORY}@{DIGEST}"


def test_a_deploy_waits_for_the_update_then_reads_the_digest_back_then_invokes(world: World) -> None:
    run = world.run("dev")

    assert run.returncode == 0, run.stderr
    lambda_calls = [call[call.index("lambda") + 1] for call in run.calls_to("aws") if "lambda" in call]
    assert lambda_calls == [
        "get-function-configuration",
        "update-function-code",
        "wait",
        "get-function",
        "invoke",
    ]
    assert f"debate-dev-tub-cut runs {REPOSITORY}@{DIGEST}" in run.stdout


def test_a_worker_left_on_another_digest_fails_the_deploy(world: World) -> None:
    world.running_image = f"{REPOSITORY}@{OTHER_DIGEST}"

    run = world.run("dev")

    assert run.returncode == 1
    assert OTHER_DIGEST in run.stderr
    assert "Deployed" not in run.stdout


def test_the_image_is_arm64_without_attestations_on_the_one_declared_python(world: World) -> None:
    declared = re.search(
        r'^requires-python = ">=(3\.\d+),', PYTHON_DECLARATION.read_text(encoding="utf-8"), re.MULTILINE
    )
    assert declared

    run = world.run("dev")

    [build] = [call for call in run.calls_to("docker") if call[:2] == ["buildx", "build"]]
    assert option(build, "--platform") == "linux/arm64"
    assert "--provenance=false" in build
    assert option(build, "--build-arg") == f"PYTHON_VERSION={declared.group(1)}"
    assert option(build, "--file") == str(world.root / "packages" / "debate_workers" / "Dockerfile")


def test_an_image_that_does_not_build_is_never_pushed(world: World) -> None:
    world.build_fails = True

    run = world.run("dev")

    assert run.returncode == 1
    assert "did not build" in run.stderr
    assert run.calls_to("aws") == []


def test_a_refused_update_says_the_worker_still_runs_the_previous_image(world: World) -> None:
    world.update_fails = True

    run = world.run("dev")

    assert run.returncode == 1
    assert "still runs the previous one" in run.stderr
    assert run.aws_calls("invoke") == []


def test_every_aws_call_is_the_deployers_and_the_registry_password_stays_off_the_command_line(
    world: World,
) -> None:
    run = world.run("dev")

    assert world.profiles_used == {"debate-dev-tub-deployer"}
    assert (world.state / "docker-login-stdin").read_text(encoding="utf-8").strip() == (
        "stub-registry-password"
    )
    assert not any("stub-registry-password" in word for call in run.calls for word in call)


# --- What goes in the image -------------------------------------------------------------------


def test_the_image_takes_the_files_git_tracks_and_no_others(world: World) -> None:
    for stray in ("config/.env", "config/owner.local.toml", "prompts/notes.txt"):
        (world.root / stray).write_text("DEBATE_HTTP__STRICT_LINKS=false\n", encoding="utf-8")

    run = world.run("dev", "--dry-run")

    assert run.returncode == 0, run.stderr
    assert world.staged == {
        "requirements.txt",
        "wheels/debate-core.whl",
        "wheels/debate-workers.whl",
        *(f"files/{path}" for path in TRACKED),
    }


@pytest.mark.parametrize("needed", ["config/cut_worker.toml", "prompts/prompts.lock.json"])
def test_an_image_without_a_file_the_worker_needs_is_not_built(world: World, needed: str) -> None:
    world.tracked = tuple(path for path in TRACKED if path != needed)

    run = world.run("dev", "--dry-run")

    assert run.returncode == 1
    assert needed in run.stderr
    assert not world.state.joinpath("context").exists()


# --- The read-back ----------------------------------------------------------------------------


def test_the_read_back_invokes_with_a_job_id_that_does_not_exist(world: World) -> None:
    run = world.run("dev")

    [invoke] = run.aws_calls("invoke")
    assert option(invoke, "--function-name") == "debate-dev-tub-cut"
    assert option(invoke, "--payload") == '{"job_id": "' + "0" * 32 + '"}'
    assert option(invoke, "--invocation-type") == "RequestResponse"
    assert NOT_CLAIMED in run.stdout


@pytest.mark.parametrize(
    ("answer", "function_error"),
    [
        ('{"outcome": "done"}', "None"),
        ('{"outcome": "failed"}', "None"),
        ("null", "None"),
        ("", "None"),
        ('{"errorType": "ConfigurationError"}', "Unhandled"),
        (NOT_CLAIMED, "Unhandled"),
    ],
)
@pytest.mark.parametrize("arguments", [("dev",), ("dev", "--read-back")])
def test_any_other_answer_fails_the_read_back(
    world: World, arguments: tuple[str, ...], answer: str, function_error: str
) -> None:
    world.answer, world.function_error = answer, function_error

    run = world.run(*arguments)

    assert run.returncode == 1
    assert "the worker" in run.stderr
    assert "Deployed" not in run.stdout
    assert "Read back:" not in run.stdout


def test_a_worker_that_cannot_be_invoked_fails_the_read_back(world: World) -> None:
    world.invoke_fails = True

    run = world.run("dev", "--read-back")

    assert run.returncode == 1
    assert "could not invoke debate-dev-tub-cut" in run.stderr


@pytest.mark.parametrize(
    ("answer", "passes", "said"),
    [
        ("accepted", True, "Anthropic accepts the key"),
        ("refused", False, "Anthropic refused the key"),
        ("no-key", False, "holds no key"),
        ("not-reached", False, "nothing is known of the key"),
    ],
)
def test_the_key_check_says_what_came_of_the_stored_key(
    world: World, answer: str, passes: bool, said: str
) -> None:
    """On a Wednesday too, with no Docker: it builds, pushes and updates nothing (`v1-e42-t14`)."""
    world.weekday, world.docker_installed = WEDNESDAY, False
    world.answer = f'{{"anthropic": "{answer}"}}'

    run = world.run("dev", "--check-anthropic-key")

    assert (run.returncode == 0) is passes
    assert said in run.stdout + run.stderr
    [invoke] = run.calls_to("aws")
    assert option(invoke, "--function-name") == "debate-dev-tub-cut"
    assert option(invoke, "--payload") == '{"check": "anthropic-key"}'
    assert not run.changed_something


@pytest.mark.parametrize("answer", [NOT_CLAIMED, '{"anthropic": "qxzv"}', "null"])
def test_a_key_check_of_a_worker_that_cannot_answer_it_says_so_and_repeats_nothing(
    world: World, answer: str
) -> None:
    """A worker from before v1-e42-t14 takes the check for a job it does not have."""
    world.answer = answer

    run = world.run("prod", "--check-anthropic-key")

    assert run.returncode == 1
    assert "cannot check the key" in run.stderr
    assert "qxzv" not in run.stdout + run.stderr


def test_the_read_back_alone_needs_no_docker_and_changes_nothing(world: World) -> None:
    world.docker_installed = False
    world.weekday = WEDNESDAY

    run = world.run("prod", "--read-back")

    assert run.returncode == 0, run.stderr
    [invoke] = run.calls_to("aws")
    assert option(invoke, "--function-name") == "debate-prod-tub-cut"
    assert world.profiles_used == {"debate-prod-tub-deployer"}


# --- Never the tub's own function -------------------------------------------------------------


@pytest.mark.parametrize("name", ["debate-dev-tub", "debate-prod-tub"])
def test_the_tubs_function_is_refused_as_an_argument(world: World, name: str) -> None:
    run = world.run("dev", name)

    assert run.returncode == 1
    assert f"'{name}' is the tub's own function" in run.stderr
    assert run.calls == []


@pytest.mark.parametrize("slip", ["debate-${environment}-tub", "debate-${environment}-web", "debate-tub-cut"])
@pytest.mark.parametrize("arguments", [("dev",), ("prod",), ("dev", "--dry-run"), ("dev", "--read-back")])
def test_a_script_that_names_another_function_refuses_before_it_does_anything(
    world: World, arguments: tuple[str, ...], slip: str
) -> None:
    text = world.script.read_text(encoding="utf-8")
    named = 'resource_name="debate-${environment}-tub-cut"'
    assert text.count(named) == 1
    world.script.write_text(text.replace(named, f'resource_name="{slip}"'), encoding="utf-8")

    run = world.run(*arguments)

    assert run.returncode == 1
    assert "is not a cut worker" in run.stderr
    assert run.calls == []


@pytest.mark.parametrize("environment", ["dev", "prod"])
@pytest.mark.parametrize("function", ["exists", "missing"])
def test_no_call_names_the_tubs_function_or_its_repository(
    world: World, environment: str, function: str
) -> None:
    world.function = function
    world.running_image = f"{REPOSITORY.replace('-dev-', f'-{environment}-')}@{DIGEST}"

    run = world.run(environment)

    assert run.returncode == 0, run.stderr
    assert run.changed_something
    named = [word for call in run.calls for word in call if THE_TUB.search(word)]
    assert named == []


def test_the_scan_for_the_tubs_function_finds_it() -> None:
    assert THE_TUB.search("--function-name debate-dev-tub")
    assert THE_TUB.search("x.amazonaws.com/debate-prod-tub@sha256:00")
    assert not THE_TUB.search("debate-dev-tub-cut debate-dev-tub-deployer")


# --- The first deploy -------------------------------------------------------------------------


def test_the_first_deploy_pushes_and_prints_the_line_that_creates_the_function(world: World) -> None:
    world.function = "missing"

    run = world.run("dev")

    assert run.returncode == 0, run.stderr
    assert f'tub_cut_image_digest = "{DIGEST}"' in run.stdout
    assert "infrastructure/envs/dev/owner.auto.tfvars" in run.stdout
    assert run.aws_calls("update-function-code") == []
    assert run.aws_calls("invoke") == []


def test_a_function_that_could_not_be_read_is_not_taken_for_a_first_deploy(world: World) -> None:
    world.function = "denied"

    run = world.run("dev")

    assert run.returncode == 1
    assert "AccessDeniedException" in run.stderr
    assert "tub_cut_image_digest" not in run.stdout


# --- When, and from what ----------------------------------------------------------------------


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_nothing_is_deployed_on_a_wednesday_in_chicago(world: World, environment: str) -> None:
    world.weekday = WEDNESDAY

    run = world.run(environment)

    assert run.returncode == 1
    assert "it is Wednesday in Chicago" in run.stderr
    assert [call[0] for call in run.calls] == ["date"]


@pytest.mark.parametrize("weekday", ["1", "2", "4", "5", "6", "7"])
def test_every_other_day_deploys(world: World, weekday: str) -> None:
    world.weekday = weekday

    assert world.run("dev").returncode == 0


def test_a_dry_run_builds_and_makes_no_aws_call(world: World) -> None:
    world.weekday = WEDNESDAY

    run = world.run("dev", "--dry-run")

    assert run.returncode == 0, run.stderr
    assert "nothing was pushed" in run.stdout
    assert run.calls_to("aws") == []
    assert not run.changed_something


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"branch": "dev"}, "not main"),
        ({"porcelain": " M config/cut_worker.toml\n"}, "uncommitted changes"),
        ({"origin_main": "2" * 40}, "is not origin/main"),
    ],
)
@pytest.mark.parametrize("arguments", [("prod",), ("prod", "--dry-run")])
def test_prod_is_built_from_a_clean_main_only(
    world: World, arguments: tuple[str, ...], changes: dict[str, str], said: str
) -> None:
    for name, value in changes.items():
        setattr(world, name, value)

    run = world.run(*arguments)

    assert run.returncode == 1
    assert said in run.stderr
    assert run.calls_to("uv") == []
    assert run.calls_to("aws") == []


def test_dev_may_be_deployed_from_work_in_progress_and_its_tag_says_so(world: World) -> None:
    world.branch, world.porcelain = "task/something", " M scripts/other.sh\n"

    run = world.run("dev")

    assert run.returncode == 0, run.stderr
    [push] = [call for call in run.calls_to("docker") if call[0] == "push"]
    assert "-uncommitted-" in push[1]


@pytest.mark.parametrize(
    ("changes", "said"),
    [
        ({"docker_installed": False}, "Docker is not installed or not on PATH"),
        ({"docker_daemon": "stopped"}, "its daemon is not answering"),
    ],
)
def test_without_docker_the_script_says_so_and_builds_nothing(
    world: World, changes: dict[str, object], said: str
) -> None:
    for name, value in changes.items():
        setattr(world, name, value)

    run = world.run("dev")

    assert run.returncode == 1
    assert said in run.stderr
    assert run.calls_to("uv") == []
    assert run.calls_to("aws") == []


@pytest.mark.parametrize(
    ("arguments", "said"),
    [
        ((), "say which environment"),
        (("dev", "prod"), "exactly one environment"),
        (("dev", "--dry-run", "--read-back"), "not both"),
        (("staging",), "unrecognised argument 'staging'"),
    ],
)
def test_an_unclear_command_is_refused(world: World, arguments: tuple[str, ...], said: str) -> None:
    run = world.run(*arguments)

    assert run.returncode == 1
    assert said in run.stderr
    assert run.calls == []
