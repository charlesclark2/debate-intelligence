"""An installation holds what the CLI wires, and says how to fix itself when it does not (v1-e01-t17).

Three things are pinned here. The post-install check's list of integrations is the container's,
and grimp, the import graph import-linter is built on, agrees with it. `debate-cli`'s declared
extras supply every third-party module a wired integration imports, which is the fast,
checkout-side twin of the post-install check and catches a dropped extra at PR time. And a
missing optional dependency is reported as reinstall-at-a-tag to an installed build and as
`uv sync` to a checkout, never the other way round.

Every expected value below is written by hand from the container and the pyprojects, not read back
from the code under test.
"""

from __future__ import annotations

import ast
import json
import sys
import tomllib
import types
from collections.abc import Iterable
from importlib import metadata
from pathlib import Path
from typing import Any

import grimp
import pytest
import typer
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from typer.testing import CliRunner

from debate_cli import installation
from debate_cli.app import create_app
from debate_cli.build_info import BuildInfo
from debate_cli.exit_codes import ExitCode
from debate_cli.installation import (
    InstallationReport,
    UnfollowableWiring,
    check_installation,
    incomplete_installation_failure,
    wired_integrations,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
CLI_PYPROJECT = REPOSITORY_ROOT / "packages/debate_cli/pyproject.toml"
CORE_PYPROJECT = REPOSITORY_ROOT / "packages/debate_core/pyproject.toml"
CORE_SOURCE = REPOSITORY_ROOT / "packages/debate_core/src"

CHECKOUT = BuildInfo(version="0.1.0", channel="local", commit=None, tag=None, built_at=None, run_id=None)
INSTALLED = BuildInfo(
    version="0.1.0.dev40",
    channel="dev",
    commit="0" * 40,
    tag="v0.1.0-dev.40",
    built_at="2026-10-01T12:00:00Z",
    run_id="1",
)

runner = CliRunner()


# ---------------------------------------------------------------------------------------------
# Which integrations the container wires
# ---------------------------------------------------------------------------------------------


def test_the_container_wires_these_integrations() -> None:
    # Read by hand from debate_cli/container.py: six module-level imports from `local`, the
    # `local` package itself, `macos_notifier` inside sync_notifier, `docx_parser` inside the parse
    # and retention factories, `models.routing_policy` at module level for the startup check of the
    # routing file (v1-e05-t03), `opencaselist` under TYPE_CHECKING and inside two factories, `s3`
    # inside four factories, `s3.version_directories` inside the retention factory (v1-e31-t16),
    # `cloudwatch_audit` and `cognito` inside the pilot accounts factory (v1-e39-t05), and
    # `landscape.classification_store`, `landscape.plan_text_store` and
    # `landscape.yaml_taxonomy_repository` at module level for the landscape run (v1-e32-t05), with
    # `landscape.analytic_text_store` for its analytic texts (v1-e32-t11), and
    # `secrets_manager` inside the caselist secret factory (v1-e40-t02),
    # `docx_file_writer.writer` inside the file build factory (v1-e33-t03), `sns` inside
    # sync_notifier (v1-e40-t05), and for the landscape's model stage (v1-e32-t07) `models.factory`,
    # `models.model_mode` and `models.prompt_registry` at module level, with `bedrock` inside its
    # factory for a record or live run; and for `fetch` (v1-e04-t06) `http_fetcher`, `html_extractor`
    # and `pdf_extractor` inside the article fetch factory; and `models.usage` at module level for the
    # usage log `usage` reads and every real model call is recorded in (v1-e05-t07); and
    # `models.record_replay` inside the landscape cassettes factory and under TYPE_CHECKING (v1-e32-t34);
    # and for `cut` (v1-e06-t06) `crossref_doi` inside the card cutting factory, whose other imports
    # (`local`, `models.prompt_registry`, `models.factory`, `models.model_mode`, `bedrock`) are wired already;
    # and for `search` (v1-e08-t05) `discovery.feed_cache`, `discovery.feed_config`, `discovery.feeds`,
    # `discovery.google_news_rss` and `discovery.openalex` inside the discovery providers factory, with
    # `discovery.registry` there and under TYPE_CHECKING, and `discovery.feed_config` under TYPE_CHECKING too;
    # and `discovery.crossref` in the same factory (v1-e07-t03), with `discovery.federal_register` and
    # `discovery.govinfo` there (v1-e07-t07), and `discovery.semantic_scholar` there too (v1-e07-t04);
    # `discovery.crs_reports` in that factory, in the CRS catalog refresh and under TYPE_CHECKING
    # (v1-e07-t12); `discovery.feed_history` in that factory and in the feed history seed, with
    # `discovery.feed_seed` there (v1-e07-t28);
    # and `models.errors` inside the card and search model router factories, and under TYPE_CHECKING, for
    # the live-mode hint of a refusal under the replay default (v1-e06-t09).
    # Since v1-e05-t23 the three model router factories import `claude_platform`, whose `real_routers`
    # builds Bedrock's factory too, in place of `bedrock`, so `bedrock` is no longer imported directly.
    # `cut_jobs` is inside the coach's cutting factories and under TYPE_CHECKING (v1-e42-t09), with
    # `cut_jobs.tub_activity` (v1-e42-t30), `cut_jobs.feature_requests` (v1-e42-t31) and `cut_jobs.reviews`
    # (v1-e42-t32) in the one of an account's removal, and
    # `cost_explorer` inside the factory of `usage --month --aws`'s bill (v1-e05-t27), and
    # `page_pdf` inside the batch cutting factory, for how short a page's text is an abstract's (v1-e43-t13).
    assert wired_integrations() == (
        "debate_core.integrations.cite_pages",
        "debate_core.integrations.claude_platform",
        "debate_core.integrations.cloudwatch_audit",
        "debate_core.integrations.cognito",
        "debate_core.integrations.cost_explorer",
        "debate_core.integrations.crossref_doi",
        "debate_core.integrations.cut_jobs",
        "debate_core.integrations.cut_jobs.feature_requests",
        "debate_core.integrations.cut_jobs.reviews",
        "debate_core.integrations.cut_jobs.tub_activity",
        "debate_core.integrations.discovery.crossref",
        "debate_core.integrations.discovery.crs_reports",
        "debate_core.integrations.discovery.federal_register",
        "debate_core.integrations.discovery.feed_cache",
        "debate_core.integrations.discovery.feed_config",
        "debate_core.integrations.discovery.feed_history",
        "debate_core.integrations.discovery.feed_seed",
        "debate_core.integrations.discovery.feeds",
        "debate_core.integrations.discovery.google_news_rss",
        "debate_core.integrations.discovery.govinfo",
        "debate_core.integrations.discovery.openalex",
        "debate_core.integrations.discovery.registry",
        "debate_core.integrations.discovery.semantic_scholar",
        "debate_core.integrations.docx_file_writer.writer",
        "debate_core.integrations.docx_parser",
        "debate_core.integrations.html_extractor",
        "debate_core.integrations.http_fetcher",
        "debate_core.integrations.landscape.analytic_text_store",
        "debate_core.integrations.landscape.card_role_rules",
        "debate_core.integrations.landscape.card_role_store",
        "debate_core.integrations.landscape.classification_store",
        "debate_core.integrations.landscape.plan_text_store",
        "debate_core.integrations.landscape.position_summary_rules",
        "debate_core.integrations.landscape.position_summary_store",
        "debate_core.integrations.landscape.yaml_taxonomy_repository",
        "debate_core.integrations.local",
        "debate_core.integrations.local.fs_version_store",
        "debate_core.integrations.local.macos_notifier",
        "debate_core.integrations.local.parsed_store",
        "debate_core.integrations.local.run_state_files",
        "debate_core.integrations.local.search_index",
        "debate_core.integrations.local.search_index_object",
        "debate_core.integrations.local.sqlite_caselist_repository",
        "debate_core.integrations.local.suppression_list",
        "debate_core.integrations.local.version_directories",
        "debate_core.integrations.models.errors",
        "debate_core.integrations.models.factory",
        "debate_core.integrations.models.model_mode",
        "debate_core.integrations.models.prompt_registry",
        "debate_core.integrations.models.prompt_route_findings",
        "debate_core.integrations.models.record_replay",
        "debate_core.integrations.models.routing_policy",
        "debate_core.integrations.models.usage",
        "debate_core.integrations.opencaselist",
        "debate_core.integrations.page_blocks",
        "debate_core.integrations.page_metadata",
        "debate_core.integrations.page_pdf",
        "debate_core.integrations.pdf_extractor",
        "debate_core.integrations.s3",
        "debate_core.integrations.s3.fencing",
        "debate_core.integrations.s3.run_lock_object",
        "debate_core.integrations.s3.version_directories",
        "debate_core.integrations.secrets_manager",
        "debate_core.integrations.sns",
    )


def test_grimp_sees_the_same_integrations_in_the_container() -> None:
    """An independent reading of the same imports: import-linter's graph library."""
    graph = grimp.build_graph("debate_cli", "debate_core", cache_dir=None)
    seen = {
        module
        for module in graph.find_modules_directly_imported_by("debate_cli.container")
        if module.startswith("debate_core.integrations.")
    }
    ours = set(wired_integrations())

    # grimp names `local.archive_reader` for `from debate_core.integrations.local import
    # archive_reader`; importing `local` is what imports it, so its parent standing in is enough.
    assert {module for module in seen if module not in ours and module.rsplit(".", 1)[0] not in ours} == set()
    assert {module for module in ours if module not in seen} == set()


SYNTHETIC_CONTAINER = '''
"""Mentions debate_core.integrations.docx_parser in a docstring, which wires nothing."""
from typing import TYPE_CHECKING

from debate_core.integrations.local import FsSnapshotStore
from debate_core.integrations import s3

if TYPE_CHECKING:
    from debate_core.integrations.opencaselist import OpenCaselistClient

NOTE = 1
"""An attribute docstring naming debate_core.integrations.local.macos_notifier."""


class Container:
    def notifier(self):
        """Builds the notifier from debate_core.integrations.local.macos_notifier."""
        import debate_core.integrations.local.macos_notifier
        return debate_core.integrations.local.macos_notifier
'''


def test_every_kind_of_import_statement_counts_and_docstrings_do_not() -> None:
    assert wired_integrations(SYNTHETIC_CONTAINER) == (
        "debate_core.integrations.local",
        "debate_core.integrations.local.macos_notifier",
        "debate_core.integrations.opencaselist",
        "debate_core.integrations.s3",
    )


@pytest.mark.parametrize(
    "wiring",
    [
        'importlib.import_module("debate_core.integrations.docx_parser")',
        "import_module(name)",
        '__import__("debate_core.integrations.s3")',
        'ADAPTER = "debate_core.integrations.docx_parser"',
    ],
)
def test_wiring_the_check_cannot_follow_is_refused_not_skipped(wiring: str) -> None:
    with pytest.raises(UnfollowableWiring):
        wired_integrations(f"import importlib\n{wiring}\n")


# ---------------------------------------------------------------------------------------------
# The post-install check
# ---------------------------------------------------------------------------------------------


def test_this_checkout_is_a_complete_installation() -> None:
    report = check_installation()

    assert report.complete, report.as_dict()
    assert report.declared_extras == (
        "aws",
        "claude",
        "docx",
        "extraction",
        "feeds",
        "http",
        "opencaselist",
        "tub",
    )


def test_an_integration_that_does_not_import_makes_the_installation_incomplete() -> None:
    def no_boto3(module: str) -> object:
        if module == "debate_core.integrations.s3":
            # What debate_core.integrations.s3 raises without boto3: no `name`, a checkout's advice.
            raise ModuleNotFoundError(
                "debate_core.integrations.s3 needs boto3, which is an optional dependency of "
                "debate-core: install it with `uv sync --all-packages --extra aws` from the workspace root"
            )
        return object()

    report = check_installation(import_module=no_boto3, installed=lambda name: name != "boto3")

    assert report.covered
    assert not report.complete
    assert report.failed == {
        "debate_core.integrations.s3": "ModuleNotFoundError: needs boto3 (debate-core[aws])"
    }
    assert report.missing_distributions == {"boto3": "aws"}
    assert "uv sync" not in json.dumps(report.as_dict())


def test_a_declared_extra_whose_distributions_are_absent_makes_it_incomplete() -> None:
    report = check_installation(installed=lambda name: name != "lxml")

    assert report.failed == {}
    assert report.missing_distributions == {"lxml": "docx"}
    assert not report.complete


@pytest.mark.parametrize(
    ("imported", "failed", "covered"),
    [
        (("a", "b", "c"), {}, True),
        (("a", "b"), {"c": "ModuleNotFoundError"}, True),
        (("a", "b"), {}, False),
        ((), {}, False),
    ],
)
def test_coverage_means_every_wired_integration_was_tried(
    imported: tuple[str, ...], failed: dict[str, str], covered: bool
) -> None:
    wired = ("a", "b", "c") if imported or failed else ()
    report = InstallationReport(wired=wired, imported=imported, failed=failed)

    assert report.covered is covered
    assert report.complete is (covered and not failed)


def test_the_check_exits_zero_and_reports_json_for_this_checkout(capsys: pytest.CaptureFixture[str]) -> None:
    assert installation.main(["--json"]) == 0

    report = json.loads(capsys.readouterr().out)
    assert report["complete"] is True
    assert report["covered"] is True
    assert len(report["imported"]) == len(report["wired"]) == 64


# ---------------------------------------------------------------------------------------------
# The declaration supplies what the wired integrations import (the PR-time guard)
# ---------------------------------------------------------------------------------------------


def undeclared_imports(cli_dependencies: Iterable[str], wired: Iterable[str]) -> dict[str, set[str]]:
    """Third-party distributions each wired integration imports that `cli_dependencies` do not provide."""
    provided = _provided_distributions(cli_dependencies)
    owners = metadata.packages_distributions()
    gaps: dict[str, set[str]] = {}
    for module in wired:
        for top_level in _third_party_imports(module):
            for distribution in owners.get(top_level, [top_level]):
                if canonicalize_name(distribution) not in provided:
                    gaps.setdefault(module, set()).add(canonicalize_name(distribution))
    return gaps


def _cli_dependencies() -> list[str]:
    return list(tomllib.loads(CLI_PYPROJECT.read_text(encoding="utf-8"))["project"]["dependencies"])


def _with_core_extras(extras: str) -> list[str]:
    return [
        f"debate-core[{extras}]" if canonicalize_name(Requirement(line).name) == "debate-core" else line
        for line in _cli_dependencies()
    ]


def _provided_distributions(cli_dependencies: Iterable[str]) -> set[str]:
    core = tomllib.loads(CORE_PYPROJECT.read_text(encoding="utf-8"))["project"]
    pending: list[Requirement] = []
    for line in cli_dependencies:
        requirement = Requirement(line)
        if canonicalize_name(requirement.name) == "debate-core":
            pending += [Requirement(dependency) for dependency in core["dependencies"]]
            for extra in requirement.extras:
                pending += [Requirement(dependency) for dependency in core["optional-dependencies"][extra]]
        else:
            pending.append(requirement)
    provided: set[str] = set()
    seen: set[tuple[str, frozenset[str]]] = set()
    while pending:
        requirement = pending.pop()
        name = canonicalize_name(requirement.name)
        if (name, frozenset(requirement.extras)) in seen:
            continue
        seen.add((name, frozenset(requirement.extras)))
        provided.add(name)
        for line in metadata.requires(name) or ():
            dependency = Requirement(line)
            if dependency.marker is None or any(
                dependency.marker.evaluate({"extra": extra}) for extra in requirement.extras or {""}
            ):
                pending.append(dependency)
    return provided


def _third_party_imports(module: str) -> set[str]:
    """Top-level third-party modules imported anywhere in `module` (the whole package if it is one)."""
    path = CORE_SOURCE / Path(*module.split("."))
    files = sorted(path.rglob("*.py")) if path.is_dir() else [path.with_suffix(".py")]
    found: set[str] = set()
    for file in files:
        tree = ast.parse(file.read_text(encoding="utf-8"))
        type_checking = {
            id(child)
            for node in ast.walk(tree)
            if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.unparse(node.test)
            for statement in node.body
            for child in ast.walk(statement)
        }
        for node in ast.walk(tree):
            if id(node) in type_checking:
                continue
            if isinstance(node, ast.Import):
                found.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                found.add(node.module.split(".")[0])
    return {name for name in found if name not in sys.stdlib_module_names and name not in {"debate_core"}}


def test_debate_cli_declares_every_distribution_its_wired_integrations_import() -> None:
    assert undeclared_imports(_cli_dependencies(), wired_integrations()) == {}


def test_dropping_the_aws_extra_leaves_the_s3_adapter_without_boto3() -> None:
    """`claude`'s `anthropic[aws]` brings boto3 too (v1-e05-t23), so both are dropped to see the gaps."""
    assert (
        undeclared_imports(
            _with_core_extras("claude,docx,extraction,http,opencaselist,tub"), wired_integrations()
        )
        == {}
    )
    gaps = undeclared_imports(
        _with_core_extras("docx,extraction,http,opencaselist,tub"), wired_integrations()
    )

    # The pilot's two adapters (v1-e39-t05), the caselist secrets' (v1-e40-t02) and the alert
    # topic's (v1-e40-t05) take boto3 from the same extra; the Claude adapter signs with botocore.
    assert gaps == {
        "debate_core.integrations.claude_platform": {"anthropic", "botocore", "httpx2"},
        "debate_core.integrations.s3": {"boto3", "botocore"},
        "debate_core.integrations.cognito": {"boto3", "botocore"},
        "debate_core.integrations.cloudwatch_audit": {"boto3", "botocore"},
        "debate_core.integrations.cost_explorer": {"boto3", "botocore"},
        "debate_core.integrations.cut_jobs": {"boto3", "botocore"},
        "debate_core.integrations.cut_jobs.feature_requests": {"botocore"},
        "debate_core.integrations.cut_jobs.reviews": {"botocore"},
        "debate_core.integrations.cut_jobs.tub_activity": {"botocore"},
        "debate_core.integrations.secrets_manager": {"boto3", "botocore"},
        "debate_core.integrations.sns": {"boto3", "botocore"},
        # The bucket's run lock (v1-e40-t04) reads a conditional write's refusal off botocore's error.
        "debate_core.integrations.s3.run_lock_object": {"botocore"},
    }


def test_dropping_the_claude_extra_leaves_the_claude_adapter_without_its_sdk() -> None:
    """The Claude adapter (v1-e05-t23) takes the Anthropic SDK and its HTTP client from `claude`."""
    gaps = undeclared_imports(
        _with_core_extras("aws,docx,extraction,http,opencaselist,tub"), wired_integrations()
    )

    assert gaps == {"debate_core.integrations.claude_platform": {"anthropic", "httpx2"}}


def test_dropping_the_tub_extra_leaves_two_adapters_without_cryptography_and_zstd() -> None:
    """`opencaselist` goes too: on Linux, its `keyring` brings `cryptography` through `SecretStorage`."""
    gaps = undeclared_imports(_with_core_extras("aws,claude,docx,extraction,http"), wired_integrations())

    assert gaps == {
        "debate_core.integrations.cognito": {"cryptography"},
        # The published search index's object, zstd since format 4 (v1-e39-t33).
        # Wired by name, and read again in its package's scan: nothing else in `local` imports it.
        "debate_core.integrations.local": {"backports-zstd"},
        "debate_core.integrations.local.search_index_object": {"backports-zstd"},
        "debate_core.integrations.opencaselist": {"keyring"},
    }


def test_dropping_the_opencaselist_extra_leaves_the_client_without_keyring() -> None:
    gaps = undeclared_imports(_with_core_extras("aws,claude,docx,extraction,http,tub"), wired_integrations())

    assert gaps == {"debate_core.integrations.opencaselist": {"keyring"}}


def test_dropping_the_http_extra_leaves_the_client_without_httpx() -> None:
    """httpx has its own extra since v1-e04-t02 (PM ruling 2026-10-21), shared by every HTTP adapter."""
    gaps = undeclared_imports(
        _with_core_extras("aws,claude,docx,extraction,opencaselist,tub"), wired_integrations()
    )

    # The article fetcher behind `fetch` (v1-e04-t06), the Crossref client behind `cut`'s cites
    # (v1-e06-t06), and the discovery adapters behind `search` (v1-e08-t05) take httpx from the same extra.
    assert gaps == {
        "debate_core.integrations.crossref_doi": {"httpx"},
        "debate_core.integrations.discovery.crossref": {"httpx"},
        "debate_core.integrations.discovery.crs_reports": {"httpx"},
        "debate_core.integrations.discovery.federal_register": {"httpx"},
        "debate_core.integrations.discovery.feed_seed": {"httpx"},
        "debate_core.integrations.discovery.feeds": {"httpx"},
        "debate_core.integrations.discovery.google_news_rss": {"httpx"},
        "debate_core.integrations.discovery.govinfo": {"httpx"},
        "debate_core.integrations.discovery.openalex": {"httpx"},
        "debate_core.integrations.discovery.semantic_scholar": {"httpx"},
        # httpcore since v1-e42-t07: the fetcher's connections go only to the addresses it checked.
        "debate_core.integrations.http_fetcher": {"httpcore", "httpx"},
        "debate_core.integrations.opencaselist": {"httpx"},
    }


def test_dropping_the_extraction_extra_leaves_the_extractors_without_their_libraries() -> None:
    """`fetch` (v1-e04-t06) wires both extractors; lxml still arrives through the `docx` extra."""
    gaps = undeclared_imports(
        _with_core_extras("aws,claude,docx,http,opencaselist,tub"), wired_integrations()
    )

    assert gaps == {
        "debate_core.integrations.html_extractor": {"htmldate", "readability-lxml", "trafilatura"},
        "debate_core.integrations.pdf_extractor": {"pypdf"},
    }


def test_once_the_docx_parser_is_wired_dropping_the_docx_extra_is_caught() -> None:
    """The container does not wire the parser yet (v1-e31-t06 will); when it does, this applies.

    Since `fetch` (v1-e04-t06), trafilatura in the `extraction` extra brings lxml too, so dropping
    `docx` alone leaves no gap; dropping both shows what the docx modules need.
    """
    wired = (*wired_integrations(), "debate_core.integrations.docx_parser")

    assert undeclared_imports(_with_core_extras("aws,claude,extraction,http,opencaselist,tub"), wired) == {}
    assert undeclared_imports(_with_core_extras("aws,claude,http,opencaselist,tub"), wired) == {
        "debate_core.integrations.docx_parser": {"lxml"},
        # The file builder's writer (v1-e33-t03) reads and writes OOXML with lxml as the parser does.
        "debate_core.integrations.docx_file_writer.writer": {"lxml"},
        "debate_core.integrations.html_extractor": {"htmldate", "lxml", "readability-lxml", "trafilatura"},
        "debate_core.integrations.pdf_extractor": {"pypdf"},
    }
    assert undeclared_imports(_cli_dependencies(), wired) == {}


# ---------------------------------------------------------------------------------------------
# The message a missing optional dependency produces (ac3)
# ---------------------------------------------------------------------------------------------


def test_a_checkout_is_told_which_uv_sync_to_run() -> None:
    failure = incomplete_installation_failure(
        ModuleNotFoundError("No module named 'lxml'", name="lxml"), CHECKOUT
    )

    assert failure is not None
    message, hint, details = failure
    assert message == (
        "This checkout's environment does not include lxml (debate-core's `docx` extra), "
        "which this command needs."
    )
    assert hint == "From the workspace root, run `uv sync --all-packages --extra docx`."
    assert details == {"missing": "lxml", "extras": "docx", "installation": "checkout"}


def test_an_installed_build_is_told_to_reinstall_at_a_fixed_tag_and_never_to_run_uv_sync() -> None:
    error = ModuleNotFoundError(
        "debate_core.integrations.s3 needs boto3: install it with `uv sync --all-packages --extra aws`"
    )
    failure = incomplete_installation_failure(error, INSTALLED, installed=lambda name: name != "boto3")

    assert failure is not None
    message, hint, details = failure
    assert message == (
        "This installed build of debate-research (v0.1.0-dev.40, dev channel) is incomplete: it does "
        "not include boto3 (debate-core's `aws` extra), which this command needs."
    )
    assert hint == (
        "Reinstall a complete build with `scripts/install_channel.sh <tag>` at a fixed release tag: "
        "`v0.1.0-dev.40` again if a package was removed from it by hand, or a newer tag if this build "
        "was published without it (`gh release list` shows them)."
    )
    assert details == {"missing": "boto3", "extras": "aws", "installation": "installed build"}
    assert "uv sync" not in message + hint + json.dumps(details)


def test_a_module_no_extra_provides_is_still_reported_as_a_bug() -> None:
    error = ModuleNotFoundError("No module named 'shrubbery'", name="shrubbery")

    assert incomplete_installation_failure(error, INSTALLED) is None
    assert incomplete_installation_failure(error, CHECKOUT) is None


def test_an_unnamed_error_with_every_optional_dependency_present_is_a_bug() -> None:
    assert incomplete_installation_failure(ModuleNotFoundError("something else"), INSTALLED) is None


def missing_lxml() -> None:
    """A command that reaches the docx parser in an installation without lxml."""
    raise ModuleNotFoundError("No module named 'lxml'", name="lxml")


@pytest.fixture
def pull_without_lxml() -> typer.Typer:
    app = create_app()
    app.command("pull")(missing_lxml)
    return app


def _stamp(monkeypatch: pytest.MonkeyPatch, info: BuildInfo) -> None:
    """Make this process look like a published build, as test_version.py does."""
    module = types.ModuleType("debate_cli._build_info")
    module.BUILD_INFO = {key: value for key, value in info.as_dict().items() if value is not None}  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "debate_cli._build_info", module)


def _error_of(result: Any) -> dict[str, Any]:
    lines = result.stdout.splitlines()
    assert len(lines) == 1, lines
    envelope = json.loads(lines[0])
    assert isinstance(envelope, dict)
    error = envelope["error"]
    assert isinstance(error, dict)
    return error


def test_the_cli_tells_an_installed_build_to_reinstall(
    pull_without_lxml: typer.Typer, monkeypatch: pytest.MonkeyPatch
) -> None:
    _stamp(monkeypatch, INSTALLED)

    result = runner.invoke(pull_without_lxml, ["--json", "pull"])

    assert result.exit_code == ExitCode.INTERNAL_ERROR
    error = _error_of(result)
    assert error["code"] == "INTERNAL_ERROR"
    assert error["details"]["installation"] == "installed build"
    assert "scripts/install_channel.sh" in error["hint"]
    assert "v0.1.0-dev.40" in error["hint"]
    assert "uv sync" not in result.stdout + result.stderr
    assert "bug" not in error["hint"]


def test_the_cli_tells_a_checkout_to_sync(pull_without_lxml: typer.Typer) -> None:
    result = runner.invoke(pull_without_lxml, ["--json", "pull"])

    assert result.exit_code == ExitCode.INTERNAL_ERROR
    error = _error_of(result)
    assert error["details"]["installation"] == "checkout"
    assert error["hint"] == "From the workspace root, run `uv sync --all-packages --extra docx`."
    assert "install_channel.sh" not in result.stdout


def test_the_human_form_for_an_installed_build_names_the_fix(
    pull_without_lxml: typer.Typer, monkeypatch: pytest.MonkeyPatch
) -> None:
    _stamp(monkeypatch, INSTALLED)

    result = runner.invoke(pull_without_lxml, ["pull"])

    assert result.exit_code == ExitCode.INTERNAL_ERROR
    flat = " ".join(result.stderr.split())
    assert "is incomplete" in flat
    assert "install_channel.sh" in flat
    assert "uv sync" not in flat
