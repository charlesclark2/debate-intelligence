"""Run a command under a time limit that stops it and every process it started (v1-e41-t05).

    .venv/bin/python scripts/hard_stop.py [--grace SECONDS] SECONDS COMMAND [ARGUMENT ...]

Working agreement 10 bounds a session's test runs with this script, at 115 seconds:

    .venv/bin/python scripts/hard_stop.py 115 .venv/bin/python -m pytest tests/scripts -k hard_stop

Why not `perl -e 'alarm 115; exec @ARGV'`, which sessions used before: the alarm stops the one
process it is set on, the pytest controller, and nothing it started. In a probe on 2026-10-31 its
two xdist workers outlived it by about 5 seconds and then exited on their own, but the
subprocesses their tests had started ran on as orphans until they were killed by hand. A test that
runs a command or a parse pool leaves exactly that behind. `v1-e40-t22`'s run went on for about
30 minutes at load averages near 50 after its alarm, until it was killed by pid.

This script starts the command in a new session, so the command leads a process group of its own
and everything it starts joins that group: pytest-xdist's workers do (`execnet` starts them as
plain children), so do the subprocesses their tests start, and so does the pytest that `uv run`
starts. When the limit passes, the script
sends SIGTERM to the whole group, waits a grace period (5 seconds unless `--grace` says otherwise)
for it to be gone, sends SIGKILL to whatever is left, says on stderr that it stopped the run and at
what limit, and exits 124, the code GNU `timeout` uses. A SIGINT, SIGTERM or SIGHUP sent to the
script stops the group the same way, and the script exits 128 plus that signal's number.

A command that finishes in time exits with its own code, or with 128 plus the signal's number if a
signal killed it, as a shell reports it. Anything it left running in its group is stopped the same
way, and the script says so. Output is not touched: the command writes to the script's own stdout
and stderr, so nothing is buffered or reordered.

What a group kill cannot reach: a process that calls setsid() or setpgid() leaves the group, and
so do its children. Daemons do that; pytest and pytest-xdist do not, which
tests/scripts/test_hard_stop.py checks with a real `pytest -n 2` run whose tests each start a
subprocess. SIGKILL sent to this script
itself also leaves the group running, since nothing is left to stop it.

A command that waits its turn does not spend its limit waiting (v1-e41-t39). The script names a file in
the environment variable HARD_STOP_CLOCK; a command that writes the line `waiting` there stops the
clock, and one that then writes `running` starts it again from zero, with the whole limit ahead of it.
`scripts/affected_tests.py --run` does so while another worktree's run holds its lock
(scripts/one_run_at_a_time.py). A command that writes nothing is bounded from its start.

A stopped pytest run still names the tests that failed (v1-e41-t44). pytest names them only at its end,
which a stopped run never reaches, so the script names a second file, in HARD_STOP_FAILED_TESTS, and
tests/pytest_plugins/record_failed_tests.py writes each failing test there as it fails. After a stop, at
the limit or by a signal, the script prints those names on stderr, or that no test had failed, and that
the tests the run did not finish or reach are unknown. It says nothing of tests when no pytest run with
that plugin had started, and nothing more than before when the command ended by itself.

Python's standard library only, so it runs under any interpreter: macOS has no `setsid` command, and
`subprocess`'s `start_new_session` calls setsid() on macOS and Linux alike.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import FrameType

STOPPED_AT_LIMIT = 124
COMMAND_NOT_FOUND = 127
COMMAND_NOT_RUNNABLE = 126
DEFAULT_GRACE_SECONDS = 5.0
# SIGKILL cannot be caught, so a group lasts after it only while the kernel tears it down.
AFTER_KILL_SECONDS = 5.0
POLL_SECONDS = 0.05
# The environment variable naming the file a command writes its waits to, and the two lines it writes.
CLOCK = "HARD_STOP_CLOCK"
WAITING = "waiting"
RUNNING = "running"
CLOCK_POLL_SECONDS = 0.2
# The environment variable naming the file a pytest run writes its failing tests to.
FAILED_TESTS = "HARD_STOP_FAILED_TESTS"
FORWARDED_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


class _Interrupted(Exception):
    def __init__(self, signum: int) -> None:
        super().__init__(signum)
        self.signum = signum


def _raise_interrupted(signum: int, frame: FrameType | None) -> None:
    raise _Interrupted(signum)


def _say(message: str) -> None:
    print(f"hard_stop: {message}", file=sys.stderr, flush=True)


def _positive_seconds(text: str) -> float:
    try:
        seconds = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number of seconds: {text!r}") from None
    if not seconds > 0:
        raise argparse.ArgumentTypeError(f"must be more than 0 seconds: {text!r}")
    return seconds


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="hard_stop.py",
        description="Run COMMAND; after SECONDS, stop it and every process in its group.",
    )
    parser.add_argument(
        "--grace",
        type=_positive_seconds,
        default=DEFAULT_GRACE_SECONDS,
        help=f"seconds between SIGTERM and SIGKILL (default {DEFAULT_GRACE_SECONDS:g})",
    )
    parser.add_argument("seconds", type=_positive_seconds, help="the time limit")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="the command and its arguments")
    args = parser.parse_args(argv)
    if args.command[:1] == ["--"]:
        args.command = args.command[1:]
    if not args.command:
        parser.error("a command to run is required")
    return args


def _group_exists(group: int) -> bool:
    try:
        os.killpg(group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _signal_group(group: int, signum: int) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signum)


def _gone_within(run: subprocess.Popen[bytes], seconds: float) -> bool:
    """Wait up to `seconds` for the run's group to be empty, reaping the run's own process."""
    deadline = time.monotonic() + seconds
    while True:
        run.poll()
        if not _group_exists(run.pid):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(POLL_SECONDS)


def _ignore_signals() -> None:
    for signum in FORWARDED_SIGNALS:
        signal.signal(signum, signal.SIG_IGN)


def _stop_group(run: subprocess.Popen[bytes], grace: float) -> str:
    """TERM the run's group, then KILL what is left after `grace`; say how it ended."""
    _ignore_signals()
    _signal_group(run.pid, signal.SIGTERM)
    if _gone_within(run, grace):
        return f"sent TERM to process group {run.pid}, which ended"
    _signal_group(run.pid, signal.SIGKILL)
    if _gone_within(run, AFTER_KILL_SECONDS):
        return f"sent TERM to process group {run.pid}, then sent KILL after {grace:g} s"
    return (
        f"sent TERM to process group {run.pid}, then sent KILL after {grace:g} s, "
        f"and part of the group was still there {AFTER_KILL_SECONDS:g} s later"
    )


def _stop_early(run: subprocess.Popen[bytes], grace: float, failed_tests: Path, why: str) -> None:
    """Stop a run that had not ended, and say why, how, and which tests had failed by then."""
    _ignore_signals()  # before the file is read: a signal then must not leave the group running
    failures = _failures_so_far(failed_tests)  # before TERM, which can itself fail the test it interrupts
    how = _stop_group(run, grace)
    _say(f"{why}: {how}.")
    if failures is not None:
        _say(failures)


def _failures_so_far(failed_tests: Path) -> str | None:
    """What a stopped pytest run had reported; None when no pytest run had, or the file is gone."""
    try:
        text = failed_tests.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if not text:
        return None
    *whole, last = text.split("\n")
    # A pytest run starts with an empty line, and two runs of one command can fail the same test.
    names = list(dict.fromkeys(line for line in whole if line))
    if last:
        names.append(f"{last} (cut off)")
    failed = "no test" if not names else "1 test" if len(names) == 1 else f"{len(names)} tests"
    heading = f"{failed} had failed before the stop. The tests it did not finish or reach are unknown."
    return "\n  ".join([heading, *names])


def _wait_within(run: subprocess.Popen[bytes], seconds: float, clock: Path) -> int:
    """The command's return code; TimeoutExpired once it has run for `seconds`, its waits left out."""
    deadline = time.monotonic() + seconds
    lines_read = 0
    while True:
        lines = clock.read_text(encoding="utf-8").split("\n")[:-1]  # whole lines only
        waiting = lines[-1:] == [WAITING]
        if len(lines) != lines_read and not waiting:
            deadline = time.monotonic() + seconds
        lines_read = len(lines)
        left = CLOCK_POLL_SECONDS if waiting else deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired(run.args, seconds)
        with contextlib.suppress(subprocess.TimeoutExpired):
            return run.wait(timeout=min(left, CLOCK_POLL_SECONDS))


def _exit_code(returncode: int) -> int:
    return 128 - returncode if returncode < 0 else returncode


def main(argv: list[str] | None = None) -> int:
    args = _parse(sys.argv[1:] if argv is None else argv)
    for signum in FORWARDED_SIGNALS:
        signal.signal(signum, _raise_interrupted)
    try:
        with tempfile.TemporaryDirectory(prefix="hard-stop-") as scratch:
            clock = Path(scratch) / "clock"
            clock.touch()
            failed_tests = Path(scratch) / "failed-tests"
            failed_tests.touch()
            return _run(args, clock, failed_tests)
    except _Interrupted as interrupted:  # before the command started, or after it ended
        return 128 + interrupted.signum


def _run(args: argparse.Namespace, clock: Path, failed_tests: Path) -> int:
    run: subprocess.Popen[bytes] | None = None
    env = {**os.environ, CLOCK: str(clock), FAILED_TESTS: str(failed_tests)}
    try:
        run = subprocess.Popen(args.command, start_new_session=True, env=env)
        returncode = _wait_within(run, args.seconds, clock)
    except FileNotFoundError:
        _say(f"command not found: {args.command[0]}")
        return COMMAND_NOT_FOUND
    except PermissionError:
        _say(f"command cannot be run: {args.command[0]}")
        return COMMAND_NOT_RUNNABLE
    except subprocess.TimeoutExpired:
        assert run is not None
        _stop_early(run, args.grace, failed_tests, f"stopped the run at its {args.seconds:g}-second limit")
        return STOPPED_AT_LIMIT
    except _Interrupted as interrupted:
        name = signal.Signals(interrupted.signum).name
        if run is None:
            return 128 + interrupted.signum
        why = f"received {name} before the {args.seconds:g}-second limit; stopped the run"
        _stop_early(run, args.grace, failed_tests, why)
        return 128 + interrupted.signum
    if _group_exists(run.pid):
        how = _stop_group(run, args.grace)
        code = _exit_code(returncode)
        _say(f"the command exited with {code} but left processes running in its group: {how}.")
    return _exit_code(returncode)


if __name__ == "__main__":
    sys.exit(main())
