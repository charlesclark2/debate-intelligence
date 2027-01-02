"""`debate-research find` on the build under test, offline, in replay (v1-e08-t31, working agreement 5).

The recorded tier reaches no provider and no model: the network guard refuses, and logs, every
connection. So the build is given what a recorded run would have left in its data directory, the
`search.claim` answer for the check's sentence written as a replay cassette in
`<data dir>/search/model-cassettes/`, where the build's search router replays from in its default mode,
and is told to enable only Semantic Scholar, which has no key in the run's environment, so no provider
is asked. The build then does everything a find does before it cuts: it refuses nothing on its command
line, loads its bundled taxonomy and prompts, replays the reading (matched on the prompt's id, version
and every variable, the taxonomy's argument list among them, so a build whose prompt or taxonomy differs
finds no cassette and falls open), prints it, and runs the search, which asks no provider and ends as
`search` ends, exit 1, with the reading in its details. With no cassette it falls open to the sentence
alone and says why.

The cut that follows a search with results is `search --auto-cut`'s, unchanged; it needs a provider to
answer, which this tier cannot reach. `packages/debate_cli/tests/test_find_command.py` runs the whole
command in replay, cuts included, from what record mode recorded, on every pull request that reaches it.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Final

from tests.smoke.installed_build import REPO_ROOT, InstalledCli

from debate_cli.container import SEARCH_CASSETTES_DIRECTORY
from debate_cli.exit_codes import ExitCode
from debate_core.application.claim_reading import CLAIM_PROMPT_ID, ClaimReader
from debate_core.application.query_expansion import ARGUMENT_TAXONOMY_PATH, load_argument_taxonomy
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.model_contracts import TaskClass
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.record_replay import CassetteDirectory
from debate_core.testing.fakes.model_router import ScriptedModelRouter

MILITARY_AI: Final = "ld-2027-jan-feb-military-ai"
SENTENCE: Final = "Autonomous weapons lower the threshold for war"
READING: Final[dict[str, Any]] = {
    "queries": ["autonomous weapons threshold for war", "military AI escalation risk"],
    "argument": "threshold-for-war",
    "need": "link",
}
NO_PROVIDER: Final = {"DEBATE_PROVIDERS__ENABLED": '["semantic_scholar"]'}
"""Enable only Semantic Scholar, which the run's environment has no key for: no provider is asked."""


def plant_the_reading(data_dir: Path) -> Path:
    """The reading's replay cassette, filed under the request this checkout's reader makes for it."""
    router = ScriptedModelRouter([READING])
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    reader = ClaimReader(
        load_argument_taxonomy(REPO_ROOT / ARGUMENT_TAXONOMY_PATH),
        guard=StructuredOutputGuard(router, registry),
    )
    asyncio.run(reader.read(SENTENCE, topic_id=MILITARY_AI))
    (request,) = router.calls
    return CassetteDirectory(data_dir / SEARCH_CASSETTES_DIRECTORY).write_structured(
        request,
        {
            "invoked_at": "2026-12-14T15:00:00Z",
            "output": READING,
            "prompt_id": request.prompt.prompt_id,
            "prompt_version": request.prompt.prompt_version,
            "provider_request_id": "smoke-request",
            "route": {
                "inference_profile": None,
                "max_tokens": 2048,
                "model_id": "recorded-model",
                "provider": "bedrock",
                "region": "example-region-1",
                "task_class": TaskClass.HIGH_VOLUME.value,
                "temperature": None,
                "timeout_seconds": 60.0,
            },
            "usage": {"input_tokens": 900, "latency_ms": 800.0, "output_tokens": 60},
        },
    )


def test_find_is_installed_with_its_options_and_exit_codes(installed_cli: InstalledCli) -> None:
    run = installed_cli.run("find", "--help", env={"COLUMNS": "200"})

    assert run.exit_code == 0, run.output
    for line in (
        "0  N cards are VERIFIED",
        "2  usage error",
        "8  short",
        "9  budget exceeded",
        "--topic",
        "--cards",
        "--output",
        "--card-format",
        "--since",
        "--max-cost",
    ):
        assert line in run.stdout


def test_an_installed_build_carries_the_claim_prompt_it_reads_a_sentence_with(
    installed_cli: InstalledCli,
) -> None:
    probe = (
        "import json\n"
        "from debate_cli.build_info import bundled_config_root\n"
        "root = bundled_config_root()\n"
        "print(json.dumps(None if root is None else (root / 'prompts/search/claim.md').is_file()))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe])

    assert run.exit_code == 0, run.output
    bundled = json.loads(run.stdout)
    if installed_cli.build.installed:
        assert bundled is True
    else:
        assert bundled is None, "the checkout's console script is not stamped: it reads the checkout's copy"


def test_find_replays_its_reading_prints_it_and_searches_its_queries_offline(
    installed_cli: InstalledCli,
) -> None:
    assert plant_the_reading(installed_cli.data_dir).parent.name == CLAIM_PROMPT_ID

    run = installed_cli.run("--json", "find", SENTENCE, "--topic", MILITARY_AI, env=NO_PROVIDER)

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    assert "Argument: threshold-for-war (Lowers the threshold for war)" in run.stderr
    assert "Need: link (Link)" in run.stderr
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert error["code"] == "NO_PROVIDER_ENABLED"
    details = error["details"]
    assert isinstance(details, dict)
    assert details["claim"] == {
        "sentence": SENTENCE,
        "queries": READING["queries"],
        "argument": "threshold-for-war",
        "need": "link",
        "fell_open": False,
        "warning": None,
        "prompt": "search.claim@1.0.0",
    }
    assert details["query"] == SENTENCE
    assert list(installed_cli.workdir.glob("*.docx")) == []


def test_find_with_no_recorded_reading_searches_the_sentence_alone_and_says_why_offline(
    installed_cli: InstalledCli,
) -> None:
    run = installed_cli.run("--json", "find", SENTENCE, "--topic", MILITARY_AI, env=NO_PROVIDER)

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    assert "Argument: none" in run.stderr
    assert "searched the sentence alone (MISSING_FIXTURE_ERROR)" in run.stderr
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    details = error["details"]
    assert isinstance(details, dict)
    claim = details["claim"]
    assert isinstance(claim, dict)
    assert (claim["queries"], claim["argument"], claim["fell_open"]) == ([SENTENCE], None, True)


def test_find_refuses_an_unknown_topic_listing_the_topics_offline(installed_cli: InstalledCli) -> None:
    run = installed_cli.run("find", SENTENCE, "--topic", "no-such-topic", env=NO_PROVIDER)

    assert run.exit_code == ExitCode.USAGE_ERROR, run.output
    assert MILITARY_AI in run.output
