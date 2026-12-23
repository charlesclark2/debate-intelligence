"""The runbook's blocks that move the tub's cookie keys out of state and replace them (`v1-e39-t38`, ac3).

The functions are read out of `docs/runbooks/evidence-search.md` and run as the operator pastes them, with
`terraform`, `aws`, `curl` and `date` stubbed. The stubs keep a small world: the parameter's versions, the
function's description, and when each environment started. `/tmp` is a folder of the test's own, so a
broken delete can reach nobody's files. No key here is real.
"""

from __future__ import annotations

import json
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from tests.scripts.stub_calls import clear_calls, read_calls, write_stub

REPO_ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = REPO_ROOT / "docs" / "runbooks" / "evidence-search.md"
ROUTES = REPO_ROOT / "packages" / "debate_api" / "src" / "debate_api" / "routes.py"
PARAMETERS = Path("infrastructure/modules/evidence_search/parameters.tf")
TUESDAY, WEDNESDAY = "2", "3"
OLD_KEYS = {"current": "b2xkIGN1cnJlbnQga2V5" * 2, "previous": "b2xkIHByZXZpb3VzIGtl" * 2}
IMAGE = "111122223333.dkr.ecr.us-east-1.amazonaws.com/debate-{}-tub@sha256:" + "ab" * 32
ADDRESS = "module.evidence_search.aws_ssm_parameter.cookie_keys"
MOVE = {"actions": ["update"], "before": {"value_wo_version": None}, "after": {"value_wo_version": 1}}

TERRAFORM = r"""
[ "$2" = plan ] && touch "$WORLD/checkout/${1#-chdir=}/cookie-keys.tfplan"
[ "$2" = plan ] && echo 'Plan: 0 to add, 1 to change, 0 to destroy.'
[ "$2" = show ] && cat "$WORLD/plan.json"
[ "$2" = state ] && cat "$WORLD/state.json"
if [ "$2" = apply ]; then
  [ "$FAILS" = apply-before ] && exit 1
  python3 "$WORLD/put.py" '{"placeholder": "Not a key."}' > /dev/null
  [ "$FAILS" = apply-after ] && exit 1
fi
exit 0
"""

AWS = r"""
all="$*"
case "$1 $2" in
  "ssm put-parameter")
    [ "$FAILS" = put ] && exit 1
    file="${all##*file://}"; python3 "$WORLD/put.py" "$(cat "${file%% *}")"
    [ "$FAILS" = late ] && echo 400 > "$WORLD/later" ;;
  "ssm get-parameter") grep -q placeholder "$WORLD/newest" && echo True || echo False ;;
  "ssm get-parameter-history") cat "$WORLD/history.json" ;;
  "lambda get-function")
    case "$all" in
      *RevisionId*) printf '%s\trevision-7\n' "$IMAGE" ;;
      *LastUpdateStatus*) printf 'Successful\t%s\n' "$IMAGE" ;;
      *) echo "$IMAGE" ;;
    esac ;;
  "lambda update-function-code")
    [ "$FAILS" = update ] && exit 1
    touch "$WORLD/replaced" ;;
  "lambda update-function-configuration")
    description="${all##*--description }"; printf '%s' "${description%% --profile*}" > "$WORLD/description"
    touch "$WORLD/replaced" ;;
  "lambda get-function-configuration") cat "$WORLD/description" ;;
  "lambda wait") [ "$FAILS" = wait ] && grep -q 'new cookie keys' "$WORLD/description" && exit 1 ;;
  "logs filter-log-events") printf 'an-environment\tan-environment\n' ;;
  "logs describe-log-streams") [ "$FAILS" = older ] && echo 1000000000000 || echo 9999999999999 ;;
esac
exit 0
"""

CURL = r"""
case "$*" in
  *healthz*) [ "$FAILS" = health ] && exit 22; echo '{"status":"ok"}' ;;
  *callback*)
    if [ -e "$WORLD/replaced" ] && [ "$FAILS" != opens ]; then echo 'The sign-in took too long, or'; else
      echo 'Something about the sign-in did not check out, so'; fi ;;
esac
exit 0
"""

PUT = """
import json, pathlib, sys
world = pathlib.Path(sys.argv[0]).parent
history = json.loads((world / "history.json").read_text())
history["Parameters"].append({"Version": len(history["Parameters"]) + 1, "Value": sys.argv[1]})
(world / "history.json").write_text(json.dumps(history))
(world / "newest").write_text(sys.argv[1])
print(len(history["Parameters"]))
"""


def functions() -> str:
    [block] = [
        block
        for block in re.findall(r"^```bash\n(.*?)^```$", RUNBOOK.read_text("utf-8"), re.MULTILINE | re.DOTALL)
        if block.startswith("tub_keys_setup() {")
    ]
    return block


class World:
    """A checkout, the parameter with the old keys in it, and the stubbed tools."""

    def __init__(self, root: Path, environment: str = "dev") -> None:
        self.root, self.environment = root, environment
        self.checkout = root / "checkout"
        self.stubs = root / "stubs"
        self.directory = self.checkout / "infrastructure" / "envs" / environment
        for directory in (self.stubs, self.directory, (self.checkout / PARAMETERS).parent):
            directory.mkdir(parents=True)
        shutil.copy(REPO_ROOT / PARAMETERS, self.checkout / PARAMETERS)
        (self.directory / "owner.auto.tfvars").write_text(
            'evidence_search_deployer_user_names = ["x"]\nevidence_search_accounts_user_names = ["x"]\n'
        )
        self.tmp = root / "the-tmp-folder"
        self.tmp.mkdir()
        self.saved_plan = self.directory / "cookie-keys.tfplan"
        self.saved_plan.touch()
        self.plan({ADDRESS: MOVE})
        self.history([json.dumps({"placeholder": "Not a key."}), json.dumps(OLD_KEYS)])
        (root / "description").write_text("The tub.")
        (root / "put.py").write_text(PUT)
        write_stub(self.stubs, "terraform", TERRAFORM)
        write_stub(self.stubs, "aws", AWS)
        write_stub(self.stubs, "curl", CURL)
        for name, body in {
            "python3": f'exec "{sys.executable}" "$@"',
            "sleep": "exit 0",
            "git": f'[ "$1" = branch ] && echo main || echo "worktree {self.checkout}"',
            "date": '[ "$1" = +%u ] && echo "$WEEKDAY" && exit\n'
            'echo $(($(/bin/date +%s) + $(cat "$WORLD/later" 2> /dev/null || echo 0)))',
        }.items():
            (self.stubs / name).write_text(f"#!/bin/bash\n{body}\n")
            (self.stubs / name).chmod(0o755)
        self.calls: list[str] = []

    def plan(self, changes: dict[str, object]) -> None:
        resources = [{"address": address, "change": change} for address, change in changes.items()]
        (self.root / "plan.json").write_text(json.dumps({"resource_changes": resources}))

    def history(self, values: list[str]) -> None:
        versions = [{"Version": number, "Value": value} for number, value in enumerate(values, 1)]
        (self.root / "history.json").write_text(json.dumps({"Parameters": versions}))
        (self.root / "newest").write_text(values[-1])

    def newest_keys(self) -> dict[str, str]:
        return json.loads((self.root / "newest").read_text())

    def run(self, command: str, *, fails: str = "", weekday: str = TUESDAY, answers: str = "") -> str:
        clear_calls(self.root / "calls")
        bash = shutil.which("bash")
        assert bash
        completed = subprocess.run(
            [bash, "-c", f"{functions()}\n{command}".replace("/tmp/", f"{self.tmp}/")],
            input=answers,
            capture_output=True,
            text=True,
            cwd=self.checkout,
            env={
                "PATH": f"{self.stubs}:/usr/bin:/bin",
                "TMPDIR": str(self.root),
                "WORLD": str(self.root),
                "STUB_CALL_DIR": str(self.root / "calls"),
                "IMAGE": IMAGE.format(self.environment),
                "FAILS": fails,
                "WEEKDAY": weekday,
            },
            timeout=60,
        )
        self.calls = [" ".join(call) for call in read_calls(self.root / "calls")]
        return completed.stdout + completed.stderr

    def order_of(self, *words: str) -> list[int]:
        return [next(number for number, call in enumerate(self.calls) if word in call) for word in words]


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


COMMANDS = ("plan", "sitting", "resume", "state", "saved_plans", "delete_saved_plans")


@pytest.mark.parametrize("command", COMMANDS)
def test_every_block_refuses_a_wednesday_and_a_checkout_older_than_the_migration(
    world: World, command: str
) -> None:
    assert "STOP: it is Wednesday" in world.run(f"tub_keys_{command} dev", weekday=WEDNESDAY)
    assert world.calls == []

    parameters = world.checkout / PARAMETERS
    parameters.write_text(parameters.read_text("utf-8").replace("  value_wo_version = 1\n", ""), "utf-8")
    assert "STOP: this checkout is older than v1-e39-t38" in world.run(f"tub_keys_{command} dev")
    assert world.calls == []
    assert world.saved_plan.exists()


def test_a_plan_is_kept_for_the_pm_only_when_it_is_the_migration_alone(world: World) -> None:
    world.saved_plan.unlink()

    assert f"{ADDRESS}: value_wo_version null to 1\nOK: " in world.run("tub_keys_plan dev")
    assert stat.S_IMODE(world.saved_plan.stat().st_mode) == 0o600

    away = {**MOVE, "before": {"value_wo_version": 1}, "after": {"value_wo_version": None}}
    storage = {"actions": ["update"], "before": {"ephemeral_storage": 1}, "after": {"ephemeral_storage": 2}}
    for changes in ({ADDRESS: MOVE, "a.function": storage}, {ADDRESS: away}, {}):
        world.plan(changes)
        assert "STOP: " in world.run("tub_keys_plan dev")
        assert not world.saved_plan.exists()


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_the_sitting_replaces_both_keys_and_every_environment_on_the_same_image(
    tmp_path: Path, environment: str
) -> None:
    world = World(tmp_path, environment)

    image = IMAGE.format(environment)

    said = world.run(f"tub_keys_sitting {environment}")

    assert said.startswith("This signs everyone out of https://tub.")
    assert "STOP" not in said and "NOT PROVEN" not in said
    assert "Finished: go on to the browser check." in said
    steps = world.order_of(
        " apply -input=false cookie-keys.tfplan",
        f"ssm put-parameter --name /debate-{environment}-tub/cookie-keys",
        f"update-function-code --function-name debate-{environment}-tub --image-uri {image}",
        "wait function-updated",
        "healthz",
    )
    assert steps == sorted(steps)
    new = world.newest_keys()
    assert not set(new.values()) & set(OLD_KEYS.values()) and new["current"] != new["previous"]
    assert not any(key in said + "\n".join(world.calls) for key in (*new.values(), *OLD_KEYS.values()))
    assert not world.saved_plan.exists() and not list(world.root.glob("tmp*"))


@pytest.mark.parametrize(
    ("fails", "says", "never_reached"),
    [
        ("apply-before", "the old keys are still in place", "put-parameter"),
        ("apply-after", "Run now: tub_keys_resume dev", "put-parameter"),
        ("put", "Run now: tub_keys_resume dev", "update-function-code"),
        ("update", "Run now: tub_keys_resume dev", "healthz"),
        ("health", "Run now: tub_keys_resume dev", "filter-log-events"),
        ("opens", "STOP: a cookie from before still opens", "nothing"),
        ("older", "Run: tub_keys_resume dev description", "nothing"),
    ],
)
def test_a_sitting_that_fails_says_what_to_run_and_deletes_the_plan(
    world: World, fails: str, says: str, never_reached: str
) -> None:
    said = world.run("tub_keys_sitting dev", fails=fails)

    assert says in said
    assert "Finished" not in said
    assert not any(never_reached in call for call in world.calls)
    assert not world.saved_plan.exists()


def test_the_resume_block_needs_no_plan_and_says_when_its_old_cookie_check_ran_late(world: World) -> None:
    world.saved_plan.unlink()

    said = world.run("tub_keys_resume dev", fails="late")

    assert "NOT PROVEN" in said and "Finished" in said
    assert not any(call.startswith("terraform") for call in world.calls)
    assert not set(world.newest_keys().values()) & set(OLD_KEYS.values())


@pytest.mark.parametrize(("fails", "says"), [("", "Finished"), ("wait", "STOP: the environments were not")])
def test_the_fallback_puts_the_description_back_even_when_a_step_fails(
    world: World, fails: str, says: str
) -> None:
    said = world.run("tub_keys_resume dev description", fails=fails)

    assert says in said
    assert any("--description The tub. (new cookie keys)" in call for call in world.calls)
    assert (world.root / "description").read_text() == "The tub."


def test_the_state_check_stops_on_a_state_that_holds_any_key_the_parameter_ever_held(world: World) -> None:
    def state(version: int | None, value: str) -> None:
        attributes = {"value": value, "value_wo_version": version}
        resource = {
            "type": "aws_ssm_parameter",
            "name": "cookie_keys",
            "instances": [{"attributes": attributes}],
        }
        (world.root / "state.json").write_text(json.dumps({"resources": [resource]}))

    state(1, "")
    assert "OK: the current state holds none of the 2 keys" in world.run("tub_keys_state dev")
    for version, value in ((1, json.dumps(OLD_KEYS)), (None, "")):
        state(version, value)
        said = world.run("tub_keys_state dev")
        assert "STOP" in said and "OK" not in said
        assert not any(key in said for key in OLD_KEYS.values())


def test_a_saved_plan_is_deleted_only_when_the_operator_says_so(world: World) -> None:
    plans = [world.saved_plan, world.directory / "waiting.tfplan", world.tmp / "caselist-new-image-plan.json"]
    for plan in plans:
        plan.touch()

    listed = world.run("tub_keys_saved_plans dev")
    assert all(str(plan) in listed for plan in plans)
    world.run("tub_keys_delete_saved_plans dev", answers="n\n" * 3)
    assert all(plan.exists() for plan in plans)
    world.run("tub_keys_delete_saved_plans dev", answers="y\n" * 3)
    assert not any(plan.exists() for plan in plans)


def test_the_words_the_old_cookie_check_reads_are_the_apps_own() -> None:
    routes = ROUTES.read_text("utf-8")

    for words in ("did not check out", "took too long"):
        assert routes.count(words) == 1
        assert f'*"{words}"*' in functions()
