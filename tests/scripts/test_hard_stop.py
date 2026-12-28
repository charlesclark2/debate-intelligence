"""`scripts/hard_stop.py`: a session's time limit stops the run and every process it started (v1-e41-t05).

The commands under test are real process trees on this machine: a small program that forks
children and grandchildren which ignore SIGTERM, as a stuck xdist worker can, and one real
`pytest -n 2` run. Each process writes its pid to a file as it starts, and the `pid_dir` fixture
SIGKILLs any of them still alive when the test ends, so a failing test (or a mutant of the script)
leaves nothing running. No test waits near a real limit: the limits here are a second or two.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "hard_stop.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import task_helper  # noqa: E402

STOPPED_AT_LIMIT = 124
# How long a test waits for the script before it gives up, kills what it can and fails.
OUTER_TIMEOUT = 30.0

# The program a test runs under the script. It ignores SIGTERM and forks CHILDREN children, each of
# which forks GRANDCHILDREN grandchildren; the ignored SIGTERM is inherited by every fork. Every
# process records "<role>-<pid>" in PID_DIR, holding its process group, session and parent. When
# the whole tree has recorded itself the leader prints "tree ready" and then holds, or exits with
# the code given as LEADER (a number) and leaves the tree behind. A child given ESCAPE calls
# setsid() first, so it and its grandchildren are in a session and process group of their own, and
# points its stdout and stderr at /dev/null, as a daemon does, so the test's pipes can close.
TREE_PROGRAM = r"""
import os, signal, sys, time
from pathlib import Path

pid_dir = Path(sys.argv[1])
children, grandchildren, leader = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
escape = sys.argv[5:] == ["escape"]

def record(role):
    path = pid_dir / f"{role}-{os.getpid()}"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(f"{os.getpgid(0)} {os.getsid(0)} {os.getppid()}\n")
    temporary.rename(path)

def hold():
    while True:
        time.sleep(60)

signal.signal(signal.SIGTERM, signal.SIG_IGN)
record("leader")
for _ in range(children):
    if os.fork() == 0:
        if escape:
            os.setsid()
            nowhere = os.open(os.devnull, os.O_WRONLY)
            os.dup2(nowhere, 1)
            os.dup2(nowhere, 2)
        record("child")
        for _ in range(grandchildren):
            if os.fork() == 0:
                record("grandchild")
                hold()
        hold()
expected = 1 + children + children * grandchildren
while len([p for p in pid_dir.iterdir() if p.suffix != ".tmp"]) < expected:
    time.sleep(0.01)
print("tree ready", flush=True)
if leader == "hold":
    hold()
sys.exit(int(leader))
"""


# --------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------


def _alive(pid: int) -> bool:
    """Whether `pid` is a running process. A zombie is not running: it is waiting to be reaped."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True)
    return bool(state.stdout.strip()) and not state.stdout.strip().startswith("Z")


def _recorded(pid_dir: Path) -> dict[int, tuple[str, int, int, int]]:
    """pid -> (role, process group, session, parent) for every process that recorded itself."""
    recorded = {}
    for path in pid_dir.iterdir():
        if path.suffix == ".tmp":
            continue
        role, pid = path.name.rsplit("-", 1)
        group, session, parent = (int(field) for field in path.read_text().split())
        recorded[int(pid)] = (role, group, session, parent)
    return recorded


def _survivors(pids: list[int], within: float) -> list[int]:
    """The pids still running after up to `within` seconds; orphans take a moment to be reaped."""
    deadline = time.monotonic() + within
    while True:
        running = [pid for pid in pids if _alive(pid)]
        if not running or time.monotonic() > deadline:
            return running
        time.sleep(0.05)


@pytest.fixture
def pid_dir(tmp_path: Path) -> Iterator[Path]:
    directory = tmp_path / "pids"
    directory.mkdir()
    yield directory
    for pid in _recorded(directory):
        if _alive(pid):
            os.kill(pid, signal.SIGKILL)


def _start(
    *arguments: str, cwd: Path | None = None, env: dict[str, str] | None = None
) -> subprocess.Popen[str]:
    return subprocess.Popen(
        [sys.executable, str(SCRIPT), *arguments],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=cwd,
        env=env,
    )


def _finish(run: subprocess.Popen[str]) -> tuple[int, str, str, float]:
    """Wait for the script; (exit code, stdout, stderr, seconds it took from now)."""
    started = time.monotonic()
    try:
        stdout, stderr = run.communicate(timeout=OUTER_TIMEOUT)
    except subprocess.TimeoutExpired:
        # Whatever the script failed to stop still holds its pipes open, so they never reach end of
        # file; the pid_dir fixture kills those processes.
        if run.poll() is not None:
            pytest.fail(
                f"hard_stop.py exited {run.returncode}, but processes it should have stopped still "
                f"held its output open {OUTER_TIMEOUT} s later"
            )
        run.kill()
        run.wait()
        pytest.fail(f"hard_stop.py was still running after {OUTER_TIMEOUT} s")
    return run.returncode, stdout, stderr, time.monotonic() - started


def _tree(
    tmp_path: Path, pid_dir: Path, children: int, grandchildren: int, leader: str, *extra: str
) -> list[str]:
    program = tmp_path / "tree.py"
    program.write_text(TREE_PROGRAM)
    return [sys.executable, str(program), str(pid_dir), str(children), str(grandchildren), leader, *extra]


# --------------------------------------------------------------------------------------------
# a run past its limit
# --------------------------------------------------------------------------------------------


def test_hard_stop_kills_every_process_of_a_tree_that_ignores_term(tmp_path: Path, pid_dir: Path) -> None:
    command = _tree(tmp_path, pid_dir, children=2, grandchildren=2, leader="hold")
    run = _start("--grace", "1", "2", *command)
    code, stdout, stderr, took = _finish(run)

    recorded = _recorded(pid_dir)
    roles = sorted(role for role, *_ in recorded.values())
    assert roles == ["child"] * 2 + ["grandchild"] * 4 + ["leader"], "the tree did not finish starting in 2 s"
    assert _survivors(list(recorded), within=3.0) == []
    assert code == STOPPED_AT_LIMIT
    assert "tree ready" in stdout
    assert "hard_stop: stopped the run at its 2-second limit" in stderr
    assert "sent KILL" in stderr
    # The limit, the 1-second grace and at most a few seconds more.
    assert took < 2 + 1 + 4


def test_hard_stop_ends_a_tree_that_obeys_term_without_kill(tmp_path: Path, pid_dir: Path) -> None:
    program = tmp_path / "obeys_term.py"
    program.write_text(TREE_PROGRAM.replace("signal.signal(signal.SIGTERM, signal.SIG_IGN)", ""))
    run = _start("--grace", "5", "1", sys.executable, str(program), str(pid_dir), "1", "1", "hold")
    code, _, stderr, took = _finish(run)

    assert len(_recorded(pid_dir)) == 3
    assert _survivors(list(_recorded(pid_dir)), within=3.0) == []
    assert code == STOPPED_AT_LIMIT
    assert "sent KILL" not in stderr
    assert took < 1 + 4, "a group that obeys TERM is not kept for the whole grace period"


# --------------------------------------------------------------------------------------------
# a run that finishes in time
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("exit_code", [0, 3])
def test_hard_stop_passes_a_command_in_time_through(exit_code: int) -> None:
    program = f"import sys; print('to stdout'); print('to stderr', file=sys.stderr); sys.exit({exit_code})"
    code, stdout, stderr, took = _finish(_start("10", sys.executable, "-c", program))

    assert (code, stdout, stderr) == (exit_code, "to stdout\n", "to stderr\n")
    assert took < 5, "a command that finishes is not held to its limit"


def test_hard_stop_passes_output_through_while_the_command_runs() -> None:
    program = "import time; print('first', flush=True); time.sleep(1.5); print('second')"
    run = _start("10", sys.executable, "-c", program)
    assert run.stdout is not None
    first = run.stdout.readline()
    still_running = run.poll() is None
    code, rest, _, _ = _finish(run)

    assert (first, still_running) == ("first\n", True)
    assert (code, rest) == (0, "second\n")


def test_hard_stop_reports_a_command_killed_by_a_signal_as_a_shell_does() -> None:
    program = "import os, signal; os.kill(os.getpid(), signal.SIGKILL)"
    code, _, _, _ = _finish(_start("10", sys.executable, "-c", program))

    assert code == 128 + signal.SIGKILL


def test_hard_stop_stops_what_a_command_in_time_left_running_in_its_group(
    tmp_path: Path, pid_dir: Path
) -> None:
    command = _tree(tmp_path, pid_dir, children=1, grandchildren=1, leader="5")
    code, stdout, stderr, _ = _finish(_start("--grace", "1", "10", *command))

    recorded = _recorded(pid_dir)
    assert len(recorded) == 3
    assert _survivors(list(recorded), within=3.0) == []
    assert code == 5
    assert "tree ready" in stdout
    assert "left processes running in its group" in stderr


# --------------------------------------------------------------------------------------------
# what a group kill cannot reach, and why pytest-xdist is not that case
# --------------------------------------------------------------------------------------------


def test_hard_stop_cannot_reach_a_child_that_started_its_own_session(tmp_path: Path, pid_dir: Path) -> None:
    command = _tree(tmp_path, pid_dir, 1, 1, "hold", "escape")
    code, _, _, _ = _finish(_start("--grace", "1", "1", *command))

    recorded = _recorded(pid_dir)
    escaped = sorted(pid for pid, (role, *_) in recorded.items() if role != "leader")
    leader = [pid for pid, (role, *_) in recorded.items() if role == "leader"]
    assert code == STOPPED_AT_LIMIT
    assert _survivors(leader, within=3.0) == []
    # The documented limit: setsid() takes a process out of the group, so the kill misses it and
    # its own children. The pid_dir fixture kills them.
    assert _survivors(escaped, within=0.5) == escaped


# Two tests for two xdist workers. Each records its worker, then starts a subprocess and records
# that, and waits on it, as a test that runs a command or a parse pool does. The subprocesses are
# what outlives a stopped controller: in a probe on 2026-10-31, with the perl alarm on the
# controller, the workers exited on their own about 5 s later and their subprocesses ran on.
XDIST_TESTS = """
import os, subprocess
from pathlib import Path

import pytest

def record(role, pid, parent):
    path = Path(os.environ["HARD_STOP_PID_DIR"]) / f"{role}-{pid}"
    path.with_suffix(".tmp").write_text(f"{os.getpgid(pid)} {os.getsid(pid)} {parent}\\n")
    path.with_suffix(".tmp").rename(path)

@pytest.mark.parametrize("n", [1, 2])
def test_hold(n):
    record("worker", os.getpid(), os.getppid())
    held = subprocess.Popen(["sleep", "60"])
    record("subprocess", held.pid, os.getpid())
    held.wait()
"""


def test_hard_stop_reaches_xdist_workers_and_their_subprocesses_which_stay_in_the_run_s_group(
    tmp_path: Path, pid_dir: Path
) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "pytest.ini").write_text("[pytest]\n")
    (project / "test_hold.py").write_text(XDIST_TESTS)
    env = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST_")}
    env["HARD_STOP_PID_DIR"] = str(pid_dir)
    pytest_command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        "-n",
        "2",
        "-p",
        "no:randomly",
        "-p",
        "no:cacheprovider",
    ]
    run = _start("--grace", "1", "60", *pytest_command, cwd=project, env=env)

    deadline = time.monotonic() + OUTER_TIMEOUT
    while len(_recorded(pid_dir)) < 4 and time.monotonic() < deadline and run.poll() is None:
        time.sleep(0.05)
    recorded = _recorded(pid_dir)
    # Stopping the script stops its run the same way the limit does, without waiting for it.
    run.send_signal(signal.SIGTERM)
    code, _, stderr, _ = _finish(run)

    workers = {pid: parent for pid, (role, _, _, parent) in recorded.items() if role == "worker"}
    held = {pid: parent for pid, (role, _, _, parent) in recorded.items() if role == "subprocess"}
    assert (len(workers), len(held)) == (2, 2), f"the xdist workers did not start: {stderr}"
    # The workers' parent is the pytest controller, which leads the session and process group the
    # script made; neither xdist nor a test's subprocess starts another.
    [controller] = set(workers.values())
    assert set(held.values()) == set(workers)
    assert {(group, session) for _, group, session, _ in recorded.values()} == {(controller, controller)}
    assert _survivors(list(recorded), within=3.0) == []
    assert code == 128 + signal.SIGTERM
    assert "hard_stop: received SIGTERM" in stderr


# --------------------------------------------------------------------------------------------
# a run that waits its turn (v1-e41-t39)
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("seconds_after_the_wait", "exit_code"), [(1.2, 3), (60, STOPPED_AT_LIMIT)])
def test_hard_stop_gives_a_run_that_waited_its_whole_limit_and_no_more(
    seconds_after_the_wait: float, exit_code: int
) -> None:
    program = (
        "import os, sys, time\n"
        "def tell(state):\n"
        "    with open(os.environ['HARD_STOP_CLOCK'], 'a') as clock:\n"
        "        clock.write(state + '\\n')\n"
        "time.sleep(1.2); tell('waiting'); time.sleep(2.5); tell('running')\n"
        f"time.sleep({seconds_after_the_wait}); sys.exit(3)\n"
    )
    code, _, stderr, took = _finish(_start("2", sys.executable, "-c", program))

    assert code == exit_code, stderr
    assert took < 1.2 + 2.5 + 2 + 4


# --------------------------------------------------------------------------------------------
# a stopped run names the tests that failed (v1-e41-t44)
# --------------------------------------------------------------------------------------------

FAILED_TESTS = "HARD_STOP_FAILED_TESTS"
PLUGIN_SETTINGS = (
    f"[pytest]\npythonpath = {REPO_ROOT / 'tests' / 'pytest_plugins'}\naddopts = -p record_failed_tests\n"
)
# Once every test but the one that holds has been reported to the controller, starts hard_stop.py's
# clock, which the command below stopped, so the limit passes after the failures and never before.
# `trylast`: after the plugin has heard of the same report.
ALL_BUT_ONE_REPORTED = """
import os
from pathlib import Path

import pytest

finished = []

@pytest.hookimpl(trylast=True)
def pytest_runtest_logreport(report):
    if "PYTEST_XDIST_WORKER" in os.environ or report.when != "teardown":
        return
    finished.append(report.nodeid)
    if len(finished) == {others}:
        with open(os.environ["HARD_STOP_CLOCK"], "a") as clock:
            clock.write("running\\n")
        Path("all-but-one-reported").touch()
"""
# It fails when the stop's TERM reaches it, as a test holding the bucket lock does: not a failure the run
# had before it was stopped.
HOLDS = """
import signal, time

def terminated(signum, frame):
    raise RuntimeError

def test_holds():
    signal.signal(signal.SIGTERM, terminated)
    time.sleep(60)
"""
FAILURES = """
import subprocess, sys

import pytest

def test_passes():
    pass

@pytest.mark.parametrize("case", ["one word", "x"])
def test_fails(case):
    assert case == "x"

@pytest.fixture
def broken_setup():
    raise RuntimeError

@pytest.fixture
def broken_teardown():
    yield
    raise RuntimeError

def test_setup_error(broken_setup):
    pass

def test_teardown_error(broken_teardown):
    pass

def test_fails_twice(broken_teardown):
    assert False

def test_that_runs_pytest_over_a_made_up_failure():
    inner = subprocess.run([sys.executable, "-m", "pytest", "-n", "0"], cwd="inner", capture_output=True)
    assert inner.returncode == 1, inner.stdout
"""
FAILING_FILES = {"test_failures.py": FAILURES, "test_uncollected.py": "import no_such_module\n"}
NAMED = [
    "test_failures.py::test_fails[one word]",
    "test_failures.py::test_fails_twice",
    "test_failures.py::test_setup_error",
    "test_failures.py::test_teardown_error",
    "test_uncollected.py",
]
UNREACHED = "The tests it did not finish or reach are unknown."


def _said(stderr: str) -> list[str]:
    """hard_stop.py's own lines, which come last, once the run is gone. An xdist worker that outlives its
    controller for a moment may have warned of it before them."""
    _, start, rest = stderr.partition("hard_stop: ")
    return (start + rest).splitlines()


def _run_of(
    tmp_path: Path, files: dict[str, str], others: int, workers: int, limit: str
) -> subprocess.Popen[str]:
    """hard_stop.py over a pytest run of `files`, its clock stopped until `others` tests are reported."""
    project = tmp_path / "project"
    (project / "inner").mkdir(parents=True)
    for folder in (project, project / "inner"):
        (folder / "pytest.ini").write_text(PLUGIN_SETTINGS)
    (project / "conftest.py").write_text(ALL_BUT_ONE_REPORTED.replace("{others}", str(others)))
    for name, text in files.items():
        (project / name).write_text(text)
    (project / "inner" / "test_inner.py").write_text("def test_made_up():\n    assert False\n")
    env = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST_")}
    wait_then_run = 'echo waiting >> "$HARD_STOP_CLOCK"; exec "$@"'
    options = ["-n", str(workers), "-p", "no:cacheprovider", "--continue-on-collection-errors"]
    command = ["sh", "-c", wait_then_run, "sh", sys.executable, "-m", "pytest", *options, "--ignore=inner"]
    return _start("--grace", "1", limit, *command, cwd=project, env=env)


@pytest.mark.parametrize("workers", [0, 2])
def test_hard_stop_names_each_test_that_failed_before_the_limit_once(tmp_path: Path, workers: int) -> None:
    code, _, stderr, _ = _finish(_run_of(tmp_path, FAILING_FILES | {"test_holds.py": HOLDS}, 7, workers, "1"))

    assert code == STOPPED_AT_LIMIT
    said, *after = _said(stderr) or [""]
    assert said.startswith("hard_stop: stopped the run at its 1-second limit: sent TERM to process group ")
    # Not `test_made_up`: a run that a test starts is no part of the run that was stopped.
    heading = f"hard_stop: 5 tests had failed before the stop. {UNREACHED}"
    assert sorted(after) == [*(f"  {name}" for name in NAMED), heading]


def test_hard_stop_names_the_failures_of_a_run_a_signal_interrupts(tmp_path: Path) -> None:
    run = _run_of(tmp_path, FAILING_FILES | {"test_holds.py": HOLDS}, 7, 0, "60")
    deadline = time.monotonic() + OUTER_TIMEOUT
    while not (tmp_path / "project" / "all-but-one-reported").exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    run.send_signal(signal.SIGINT)
    code, _, stderr, _ = _finish(run)

    assert code == 128 + signal.SIGINT
    said, _, *names = _said(stderr) or ["", ""]
    assert said.startswith("hard_stop: received SIGINT before the 60-second limit; stopped the run: ")
    assert [name.strip() for name in sorted(names)] == NAMED


def test_hard_stop_says_so_when_no_test_had_failed_and_that_the_rest_are_unknown(tmp_path: Path) -> None:
    files = {"test_a_pass.py": "def test_passes():\n    pass\n", "test_holds.py": HOLDS}
    code, _, stderr, _ = _finish(_run_of(tmp_path, files, 1, 0, "1"))

    assert code == STOPPED_AT_LIMIT
    assert _said(stderr)[1:] == [f"hard_stop: no test had failed before the stop. {UNREACHED}"]


def test_hard_stop_adds_nothing_to_a_run_with_failures_that_ends_by_itself(tmp_path: Path) -> None:
    code, stdout, stderr, _ = _finish(_run_of(tmp_path, FAILING_FILES, 99, 0, "60"))

    assert (code, stderr) == (1, "")
    assert "FAILED test_failures.py::test_fails[one word]" in stdout


@pytest.mark.parametrize(
    ("before_it_holds", "said_after"),
    [
        (":", ""),  # not pytest: nothing was reported, and the message is the one it always was
        (f'rm "${FAILED_TESTS}"', ""),
        (
            f'printf "\\na.py::test_whole\\n\\na.py::test_whole\\na.py::test_\\377ha" >> "${FAILED_TESTS}"',
            f"hard_stop: 2 tests had failed before the stop. {UNREACHED}\n"
            "  a.py::test_whole\n  a.py::test_\\ufffdha (cut off)\n",
        ),
    ],
    ids=["nothing reported", "file gone", "a name twice and one half written"],
)
def test_hard_stop_says_it_stopped_the_run_whatever_became_of_the_file(
    before_it_holds: str, said_after: str
) -> None:
    env = {**os.environ, "PYTHONIOENCODING": "ascii"}
    run = _start("0.5", "sh", "-c", f"{before_it_holds}; exec sleep 60", env=env)
    code, _, stderr, _ = _finish(run)

    said, _, rest = stderr.partition("\n")
    assert re.fullmatch(
        r"hard_stop: stopped the run at its 0.5-second limit: sent TERM to process group \d+, which ended\.",
        said,
    )
    assert (code, rest) == (STOPPED_AT_LIMIT, said_after)


# --------------------------------------------------------------------------------------------
# usage
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("arguments", [["5"], ["0", "true"], ["-1", "true"], ["soon", "true"]])
def test_hard_stop_refuses_a_missing_command_or_a_limit_that_is_not_positive(arguments: list[str]) -> None:
    code, _, stderr, _ = _finish(_start(*arguments))

    assert code == 2
    assert "usage:" in stderr


def test_hard_stop_says_when_the_command_cannot_be_found(tmp_path: Path) -> None:
    code, _, stderr, _ = _finish(_start("5", str(tmp_path / "no-such-command")))

    assert code == 127
    assert "no-such-command" in stderr


# --------------------------------------------------------------------------------------------
# agreement 10 and the session prompt name it
# --------------------------------------------------------------------------------------------

HARD_STOP_RUN = ".venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest"


def _words(text: str) -> str:
    return " ".join(text.split())


def test_agreement_10_and_the_session_prompt_name_the_hard_stop_in_place_of_the_perl_alarm() -> None:
    agreements = (REPO_ROOT / "docs" / "process" / "working-agreements.md").read_text()
    agreement_10 = re.search(r"^## 10\..*?(?=^## 11\.)", agreements, re.MULTILINE | re.DOTALL)
    assert agreement_10 is not None

    for text in (agreement_10.group(0), task_helper.PROMPT):
        assert HARD_STOP_RUN in _words(text)
        assert "perl -e" not in text
