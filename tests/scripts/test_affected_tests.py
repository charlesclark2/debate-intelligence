"""`scripts/affected_tests.py`: the test files a branch's changes can affect (v1-e01-t28).

Every case builds a small workspace in a temporary git repository, shaped like this one: two
workspace packages under `packages/*/src`, their tests, cross-package tests under `tests/`, a root
conftest with an autouse fixture and an ordinary one, scripts, fixtures and data. `BASE` is
committed on `dev`; a case branches, changes files, and runs the script as the operator would, in a
subprocess with the workspace as its working directory. The script finds the packages through
`sys.path`, so it must not run inside this process, where the real `debate_core` is imported.

The expected selections are written by hand from `BASE` (working agreement 6): each one names the
files a reader of `BASE` can see are reached, and the ones that are not.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "affected_tests.py"
CI_SELECTION = REPO_ROOT / "scripts" / "ci_test_selection.py"

ALWAYS = {
    "tests/architecture/test_layers.py",
    "tests/specs/test_specs.py",
    "packages/debate_cli/tests/test_app.py",
    "packages/debate_cli/tests/test_help_rendering.py",
}
# Walks the repository and parses every Python file it finds, so any Python change selects it.
READS_SOURCE = {"tests/test_reads_source.py"}
DOCS_CHECKS = {
    "tests/docs/test_links.py",
    "tests/scripts/test_check_command_blocks.py",
    "tests/scripts/test_docs_index.py",
}

CORE = "packages/debate_core/src/debate_core"
CORE_TESTS = "packages/debate_core/tests"

BASE: dict[str, str] = {
    "pyproject.toml": (
        "[tool.pytest.ini_options]\n"
        'testpaths = ["packages/debate_core/tests", "packages/debate_cli/tests", "tests"]\n'
    ),
    "uv.lock": "version = 1\n",
    ".github/workflows/ci.yml": "name: ci\n",
    "tests/pytest_plugins/run_in_parts.py": "PARTS = 1\n",
    "packages/debate_cli/pyproject.toml": (
        '[project]\nname = "debate-cli"\n\n[project.scripts]\ndebate-research = "debate_cli.app:main"\n'
    ),
    # The root conftest: one autouse fixture, one fixture a single test uses, one import no fixture uses.
    "conftest.py": (
        "import pytest\n"
        "from debate_core.clock import Clock\n"
        "from debate_core.router import Router\n"
        "from debate_core.unused_by_fixtures import THING\n"
        "\n"
        'SETTINGS = "root_settings.json"\n'
        "\n"
        "\n"
        "@pytest.fixture(autouse=True)\n"
        "def fixed_clock():\n"
        "    return Clock()\n"
        "\n"
        "\n"
        "@pytest.fixture\n"
        "def router():\n"
        "    return Router()\n"
    ),
    f"{CORE}/__init__.py": "",
    f"{CORE}/clock.py": "class Clock:\n    pass\n",
    f"{CORE}/router.py": "class Router:\n    pass\n",
    f"{CORE}/unused_by_fixtures.py": "THING = 1\n",
    f"{CORE}/domain.py": "VALUE = 1\n",
    f"{CORE}/service.py": "from debate_core.domain import VALUE\n\nDOUBLE = VALUE * 2\n",
    f"{CORE}/unrelated.py": "X = 1\n",
    f"{CORE}/nobody_imports.py": "Y = 1\n",
    f"{CORE}/conftest_dep.py": "Z = 1\n",
    f"{CORE}/writer_dep.py": "W = 1\n",
    f"{CORE}/script_dep.py": "S = 1\n",
    f"{CORE}/evidence/__init__.py": "from debate_core.evidence.alpha import A\n",
    f"{CORE}/evidence/alpha.py": "A = 1\n",
    f"{CORE}/evidence/beta.py": "B = 2\n",
    f"{CORE}/testing/__init__.py": "",
    f"{CORE}/testing/file_builder.py": "def build():\n    return 1\n",
    f"{CORE}/loader.py": 'from pathlib import Path\n\nPROFILES = Path(__file__).parent / "profiles"\n',
    f"{CORE}/profiles/one.yaml": "name: one\n",
    f"{CORE}/data/unnamed.dat": "nothing names this\n",
    f"{CORE}/data/suffix_list.dat": "com\n",
    f"{CORE}/suffixes.py": (
        'from pathlib import Path\n\nLIST = Path(__file__).parent / "data" / "suffix_list.dat"\n'
    ),
    f"{CORE}/messages.py": 'HELP = "see docs/runbooks/guide.md"\n',
    f"{CORE_TESTS}/test_domain.py": "from debate_core.domain import VALUE\n",
    f"{CORE_TESTS}/test_service.py": "from debate_core import service\n",
    f"{CORE_TESTS}/test_unrelated.py": "import debate_core.unrelated\n",
    f"{CORE_TESTS}/test_evidence_beta.py": "from debate_core.evidence.beta import B\n",
    f"{CORE_TESTS}/test_builder.py": "from debate_core.testing import file_builder\n",
    f"{CORE_TESTS}/test_loader.py": "from debate_core import loader\n",
    f"{CORE_TESTS}/test_messages.py": "from debate_core import messages\n",
    f"{CORE_TESTS}/test_suffixes.py": "from debate_core import suffixes\n",
    f"{CORE_TESTS}/test_writes_a_data_folder.py": (
        'def test_data(tmp_path):\n    (tmp_path / "data").mkdir()\n'
    ),
    f"{CORE_TESTS}/test_router_user.py": "def test_router(router):\n    assert router\n",
    f"{CORE_TESTS}/scenario.py": "SCENARIO = 1\n",
    f"{CORE_TESTS}/test_scenario.py": "from .scenario import SCENARIO\n",
    f"{CORE_TESTS}/sub/conftest.py": "from debate_core.conftest_dep import Z\n",
    f"{CORE_TESTS}/sub/test_sub.py": "def test_sub():\n    pass\n",
    f"{CORE_TESTS}/sub/test_sub_too.py": "def test_sub_too():\n    pass\n",
    "packages/debate_cli/src/debate_cli/__init__.py": "",
    "packages/debate_cli/src/debate_cli/app.py": (
        "from debate_core.service import DOUBLE\n\n\ndef main():\n    pass\n"
    ),
    "packages/debate_cli/tests/test_app.py": "import debate_cli.app\n\n\ndef test_app():\n    pass\n",
    "packages/debate_cli/tests/test_help_rendering.py": "def test_help():\n    pass\n",
    "packages/debate_cli/tests/test_unrelated_cli.py": "def test_nothing():\n    pass\n",
    "tests/runs_the_cli/test_installed_cli.py": (
        'import subprocess\n\n\ndef test_version():\n    subprocess.run(["debate-research", "--version"])\n'
    ),
    "tests/architecture/test_layers.py": "def test_layers():\n    pass\n",
    "tests/specs/test_specs.py": "def test_specs():\n    pass\n",
    "tests/docs/test_links.py": "def test_links():\n    pass\n",
    "tests/scripts/test_check_command_blocks.py": "def test_blocks():\n    pass\n",
    "tests/scripts/test_docs_index.py": "def test_index():\n    pass\n",
    "scripts/check_thing.py": "import debate_core.script_dep\n",
    "tests/scripts/test_check_thing.py": (
        "import sys\nfrom pathlib import Path\n\n"
        'sys.path.insert(0, str(Path(__file__).parents[2] / "scripts"))\n\n'
        "import check_thing\n"
    ),
    "tests/scripts/write_files.py": "import debate_core.writer_dep\n",
    "tests/scripts/test_runs_writer.py": (
        "import subprocess\nimport sys\nfrom pathlib import Path\n\n\n"
        "def test_writer():\n"
        '    subprocess.run([sys.executable, Path(__file__).parent / "write_files.py"])\n'
    ),
    "tests/fixtures/root_settings.json": "{}\n",
    "tests/fixtures/cards/build.py": "from pathlib import Path\n\nHERE = Path(__file__).parent\n",
    "tests/fixtures/cards/a.json": "{}\n",
    "tests/fixtures/cards/b.json": "{}\n",
    "tests/fixture_users/test_names_file.py": 'FIXTURE = "tests/fixtures/cards/a.json"\n',
    "tests/fixture_users/test_names_folder.py": (
        'from pathlib import Path\n\nCARDS = Path(__file__).parents[1] / "fixtures" / "cards"\n'
    ),
    "tests/fixture_users/test_docstring_only.py": '"""Once read a.json from the cards folder."""\n',
    "tests/fixture_users/test_uses_builder.py": "from tests.fixtures.cards.build import HERE\n",
    "tests/test_reads_source.py": (
        "import ast\nfrom pathlib import Path\n\n\n"
        "def test_sources_parse():\n"
        '    for path in Path(__file__).parents[1].rglob("*.py"):\n'
        "        ast.parse(path.read_text())\n"
    ),
    "tests/test_terraform.py": 'from pathlib import Path\n\nMAIN = Path("infrastructure") / "main.tf"\n',
    "infrastructure/main.tf": 'variable "x" {}\n',
    "docs/guide.md": "# Guide\n",
    "docs/runbooks/guide.md": "# Runbook\n",
    "site/content/page.md": "# Page\n",
    "plan_specs/v1/e01/t01-thing.yaml": "kind: Goal\n",
    "ops/unnamed.cfg": "nothing names this either\n",
}


@dataclass
class Result:
    status: int
    stdout: str
    stderr: str

    @property
    def selected(self) -> set[str]:
        return {line.split("  <- ")[0] for line in self.stdout.splitlines() if line.strip()}

    @property
    def whole(self) -> bool:
        return self.stdout.startswith("The whole selection is affected:")


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = root
        # Nor the clock of the hard_stop.py this suite may be running under (v1-e41-t39).
        self.env = {
            key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "HARD_STOP_"))
        }
        root.mkdir(parents=True)
        self.git("init", "-q", "-b", "dev")
        self.write(BASE)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")
        self.git("checkout", "-q", "-b", "task")

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            check=True,
            text=True,
        ).stdout

    def write(self, files: dict[str, str]) -> None:
        for name, text in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_text(text, encoding="utf-8")

    def commit(self, files: dict[str, str], message: str = "change") -> None:
        self.write(files)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def delete(self, *names: str) -> None:
        self.git("rm", "-q", *names)
        self.git("commit", "-q", "-m", "delete")

    def run(self, *args: str, env: dict[str, str] | None = None) -> Result:
        completed = subprocess.run(
            [sys.executable, str(SCRIPT), "--base", "dev", *args],
            cwd=self.root,
            env={**self.env, **(env or {})},
            capture_output=True,
            text=True,
            check=False,
        )
        return Result(completed.returncode, completed.stdout, completed.stderr)


@pytest.fixture
def workspace(tmp_path: Path) -> Workspace:
    return Workspace(tmp_path / "workspace")


def changed(path: str) -> dict[str, str]:
    return {path: BASE[path] + "\n# changed\n"}


def assert_selected(result: Result, expected: set[str]) -> None:
    assert result.status == 0, result.stderr
    assert not result.whole, result.stdout
    missing, extra = sorted(expected - result.selected), sorted(result.selected - expected)
    assert result.selected == expected, f"missing: {missing}, extra: {extra}\n{result.stderr}"


# --------------------------------------------------------------------------------------------
# A changed module selects every test that imports it, directly or through any chain, and no other
# --------------------------------------------------------------------------------------------


def test_a_changed_module_selects_its_direct_and_transitive_importers_and_nothing_else(
    workspace: Workspace,
) -> None:
    workspace.commit(changed(f"{CORE}/domain.py"))
    assert_selected(
        workspace.run(),
        {
            f"{CORE_TESTS}/test_domain.py",  # imports it
            f"{CORE_TESTS}/test_service.py",  # imports debate_core.service, which imports it
            "tests/runs_the_cli/test_installed_cli.py",  # runs debate-research: app -> service -> domain
        }
        | ALWAYS
        | READS_SOURCE,
    )


def test_importing_a_submodule_runs_its_packages_init_and_what_that_imports(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/evidence/alpha.py"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_evidence_beta.py"} | ALWAYS | READS_SOURCE)


def test_a_shared_test_helper_in_the_package_is_followed_through_a_from_import(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/testing/file_builder.py"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_builder.py"} | ALWAYS | READS_SOURCE)


def test_a_helper_beside_a_test_is_followed_through_a_relative_import(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE_TESTS}/scenario.py"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_scenario.py"} | ALWAYS | READS_SOURCE)


def test_a_changed_test_file_selects_itself(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE_TESTS}/test_unrelated.py"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_unrelated.py"} | ALWAYS | READS_SOURCE)


def test_a_module_nothing_imports_selects_only_the_always_run_list(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/nobody_imports.py"))
    assert_selected(workspace.run(), ALWAYS | READS_SOURCE)


def test_a_deleted_module_selects_the_tests_that_still_import_it(workspace: Workspace) -> None:
    workspace.delete(f"{CORE}/evidence/beta.py")
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_evidence_beta.py"} | ALWAYS | READS_SOURCE)


def test_a_script_imported_by_its_bare_name_is_followed(workspace: Workspace) -> None:
    workspace.commit(changed("scripts/check_thing.py"))
    assert_selected(workspace.run(), {"tests/scripts/test_check_thing.py"} | ALWAYS | READS_SOURCE)


def test_a_module_a_script_imports_selects_the_tests_of_that_script(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/script_dep.py"))
    assert_selected(workspace.run(), {"tests/scripts/test_check_thing.py"} | ALWAYS | READS_SOURCE)


def test_a_script_run_by_path_selects_the_tests_that_name_it(workspace: Workspace) -> None:
    workspace.commit(changed("tests/scripts/write_files.py"))
    assert_selected(workspace.run(), {"tests/scripts/test_runs_writer.py"} | ALWAYS | READS_SOURCE)


def test_a_module_a_script_run_by_path_imports_selects_the_tests_that_run_it(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/writer_dep.py"))
    assert_selected(workspace.run(), {"tests/scripts/test_runs_writer.py"} | ALWAYS | READS_SOURCE)


# --------------------------------------------------------------------------------------------
# conftest files
# --------------------------------------------------------------------------------------------


def test_a_changed_conftest_selects_every_test_beneath_it(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE_TESTS}/sub/conftest.py"))
    assert_selected(
        workspace.run(),
        {f"{CORE_TESTS}/sub/test_sub.py", f"{CORE_TESTS}/sub/test_sub_too.py"} | ALWAYS | READS_SOURCE,
    )


def test_what_a_conftest_imports_counts_for_every_test_beneath_it(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/conftest_dep.py"))
    assert_selected(
        workspace.run(),
        {f"{CORE_TESTS}/sub/test_sub.py", f"{CORE_TESTS}/sub/test_sub_too.py"} | ALWAYS | READS_SOURCE,
    )


def test_what_a_root_conftest_fixture_needs_selects_the_tests_using_that_fixture(
    workspace: Workspace,
) -> None:
    workspace.commit(changed(f"{CORE}/router.py"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_router_user.py"} | ALWAYS | READS_SOURCE)


def test_what_a_root_conftest_autouse_fixture_needs_selects_every_test(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/clock.py"))
    every_test = {
        name
        for name in BASE
        if Path(name).name.startswith("test_") and name.startswith(("packages/", "tests/"))
    }
    assert_selected(workspace.run(), every_test)


def test_a_root_conftest_import_no_fixture_uses_is_reported_and_selects_nothing_more(
    workspace: Workspace,
) -> None:
    workspace.commit(changed(f"{CORE}/unused_by_fixtures.py"))
    result = workspace.run()
    assert_selected(result, ALWAYS | READS_SOURCE)
    assert "The root conftest.py imports debate_core.unused_by_fixtures" in result.stderr


# --------------------------------------------------------------------------------------------
# Fixtures and data files
# --------------------------------------------------------------------------------------------


def test_a_changed_fixture_selects_the_tests_naming_it_or_its_folder_and_its_helpers_importers(
    workspace: Workspace,
) -> None:
    workspace.commit(changed("tests/fixtures/cards/a.json"))
    assert_selected(
        workspace.run(),
        {
            "tests/fixture_users/test_names_file.py",
            "tests/fixture_users/test_names_folder.py",
            "tests/fixture_users/test_uses_builder.py",  # imports build.py, which sits beside the fixture
        }
        | ALWAYS,
    )


def test_package_data_selects_the_tests_importing_the_module_that_names_its_folder(
    workspace: Workspace,
) -> None:
    workspace.commit(changed(f"{CORE}/profiles/one.yaml"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_loader.py"} | ALWAYS)


def test_a_generic_folder_name_like_data_is_not_taken_for_a_mention(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/data/suffix_list.dat"))
    assert_selected(workspace.run(), {f"{CORE_TESTS}/test_suffixes.py"} | ALWAYS)


def test_package_data_nothing_names_selects_every_test_of_its_package(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/data/unnamed.dat"))
    package_tests = {
        name for name in BASE if name.startswith(CORE_TESTS + "/") and Path(name).name.startswith("test_")
    }
    assert_selected(workspace.run(), package_tests | ALWAYS)


def test_a_data_file_nothing_names_outside_the_packages_is_the_whole_selection(workspace: Workspace) -> None:
    workspace.commit(changed("ops/unnamed.cfg"))
    result = workspace.run()
    assert result.status == 0
    assert result.whole
    assert "nothing names ops/unnamed.cfg" in result.stdout


def test_a_file_the_root_conftest_names_is_the_whole_selection(workspace: Workspace) -> None:
    workspace.commit(changed("tests/fixtures/root_settings.json"))
    result = workspace.run()
    assert result.status == 0
    assert result.stdout.startswith(
        "The whole selection is affected: the root conftest.py names tests/fixtures/root_settings.json"
    )


def test_a_package_module_naming_a_doc_in_a_message_does_not_read_it(workspace: Workspace) -> None:
    workspace.commit(changed("docs/runbooks/guide.md"))
    assert_selected(workspace.run(), DOCS_CHECKS | ALWAYS)


# --------------------------------------------------------------------------------------------
# What changed: the working tree, one commit, another branch tip
# --------------------------------------------------------------------------------------------


def test_uncommitted_and_untracked_changes_are_included(workspace: Workspace) -> None:
    workspace.write(changed(f"{CORE}/testing/file_builder.py"))
    workspace.write({f"{CORE_TESTS}/test_brand_new.py": "def test_new():\n    pass\n"})
    assert_selected(
        workspace.run(),
        {f"{CORE_TESTS}/test_builder.py", f"{CORE_TESTS}/test_brand_new.py"} | ALWAYS | READS_SOURCE,
    )


def test_diff_describes_one_commit_from_its_own_files_without_checking_it_out(workspace: Workspace) -> None:
    # At the described commit, test_late.py imports debate_core.domain; by HEAD it no longer does.
    workspace.commit({f"{CORE_TESTS}/test_late.py": "import debate_core.unrelated\n"}, "add test_late")
    workspace.commit(
        {**changed(f"{CORE}/domain.py"), f"{CORE_TESTS}/test_late.py": "import debate_core.domain\n"},
        "described",
    )
    described = workspace.git("rev-parse", "HEAD").strip()
    workspace.commit({f"{CORE_TESTS}/test_late.py": "import debate_core.unrelated\n"}, "later")
    workspace.write(changed(f"{CORE}/testing/file_builder.py"))  # uncommitted: not part of the commit
    result = workspace.run("--diff", described)
    assert_selected(
        result,
        {
            f"{CORE_TESTS}/test_domain.py",
            f"{CORE_TESTS}/test_service.py",
            f"{CORE_TESTS}/test_late.py",
            "tests/runs_the_cli/test_installed_cli.py",
        }
        | ALWAYS
        | READS_SOURCE,
    )


def test_head_describes_a_branch_tip_against_its_merge_base(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/testing/file_builder.py"))
    workspace.git("branch", "tip")
    workspace.commit(changed(f"{CORE}/domain.py"))
    assert_selected(workspace.run("--head", "tip"), {f"{CORE_TESTS}/test_builder.py"} | ALWAYS | READS_SOURCE)


def test_graph_selects_one_commits_changes_over_another_trees_imports(workspace: Workspace) -> None:
    # The described commit changes debate_core.domain. By the graph commit, test_domain.py no longer
    # imports it and test_graph_only.py, which does not exist at the described commit, does.
    workspace.commit(changed(f"{CORE}/domain.py"), "described")
    described = workspace.git("rev-parse", "HEAD").strip()
    workspace.commit(
        {
            f"{CORE_TESTS}/test_domain.py": "import debate_core.unrelated\n",
            f"{CORE_TESTS}/test_graph_only.py": "from debate_core.domain import VALUE\n",
        },
        "graph",
    )
    graph = workspace.git("rev-parse", "HEAD").strip()
    workspace.commit(changed(f"{CORE}/testing/file_builder.py"), "later")  # in neither: HEAD is not read
    importers_in_the_graph = {
        f"{CORE_TESTS}/test_service.py",
        f"{CORE_TESTS}/test_graph_only.py",
        "tests/runs_the_cli/test_installed_cli.py",
    }
    result = workspace.run("--diff", described, "--graph", graph)
    assert_selected(result, importers_in_the_graph | ALWAYS | READS_SOURCE)
    # BASE has 30 test files (13 in debate_core's tests, 3 in debate_cli's, 14 under tests/); the
    # graph commit adds one, and the share is out of the graph's 31.
    assert "8 of 31 test files" in result.stderr
    # Without --graph the same commit is read over its own files, where test_domain.py imports it.
    own_tree = workspace.run("--diff", described)
    assert_selected(
        own_tree,
        {
            f"{CORE_TESTS}/test_domain.py",
            f"{CORE_TESTS}/test_service.py",
            "tests/runs_the_cli/test_installed_cli.py",
        }
        | ALWAYS
        | READS_SOURCE,
    )


def test_graph_names_the_changed_files_its_tree_does_not_have(workspace: Workspace) -> None:
    workspace.commit(
        {
            f"{CORE}/brand_new.py": "NEW = 1\n",
            f"{CORE_TESTS}/test_brand_new.py": "from debate_core.brand_new import NEW\n",
        },
        "described",
    )
    described = workspace.git("rev-parse", "HEAD").strip()
    result = workspace.run("--diff", described, "--graph", "dev")
    # Over BASE neither file exists, so nothing imports the module and the new test is not a test file
    # of that tree; only the rules that do not need the files remain.
    assert_selected(result, ALWAYS | READS_SOURCE)
    assert (
        f"2 changed files are not in dev's tree, so only a file naming them reaches them: "
        f"{CORE}/brand_new.py, {CORE_TESTS}/test_brand_new.py"
    ) in result.stderr


def test_graph_cannot_be_combined_with_run(workspace: Workspace) -> None:
    result = workspace.run("--run", "--graph", "dev")
    assert result.status == 2
    assert "--run runs the working tree's tests, so it cannot be combined with --graph" in result.stderr


def test_explain_gives_the_chain_from_each_test_to_the_change(workspace: Workspace) -> None:
    workspace.commit(changed(f"{CORE}/domain.py"))
    lines = workspace.run("--explain").stdout.splitlines()
    assert (
        f"{CORE_TESTS}/test_service.py  <- imports debate_core.service ({CORE}/service.py), "
        f"which imports debate_core.domain ({CORE}/domain.py), which changed"
    ) in lines
    assert "tests/specs/test_specs.py  <- is always run" in lines


# --------------------------------------------------------------------------------------------
# Shared test ground, documentation and the folders pytest does not check
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "conftest.py",
        "tests/pytest_plugins/run_in_parts.py",
        "pyproject.toml",
        "packages/debate_cli/pyproject.toml",
        "uv.lock",
        ".github/workflows/ci.yml",
    ],
)
def test_shared_test_ground_reports_the_whole_selection_and_exits_zero(
    workspace: Workspace, path: str
) -> None:
    workspace.commit(changed(path))
    result = workspace.run()
    assert result.status == 0
    assert result.stdout == (
        f"The whole selection is affected: {path} is shared test ground. CI runs it on the pull "
        "request; a session does not (working agreement 10).\n"
    )


def test_a_docs_only_change_selects_the_docs_checks(workspace: Workspace) -> None:
    workspace.commit(changed("docs/guide.md"))
    assert_selected(workspace.run(), DOCS_CHECKS | ALWAYS)


def test_markdown_under_site_selects_the_docs_checks_and_says_pytest_does_not_test_the_site(
    workspace: Workspace,
) -> None:
    workspace.commit(changed("site/content/page.md"))
    result = workspace.run()
    assert_selected(result, DOCS_CHECKS | ALWAYS)
    assert "site/ changed: the site's own pnpm checks test it; pytest does not." in result.stderr


def test_terraform_selects_the_tests_reading_it_and_names_the_real_check(workspace: Workspace) -> None:
    workspace.commit(changed("infrastructure/main.tf"))
    result = workspace.run()
    assert_selected(result, {"tests/test_terraform.py"} | ALWAYS)
    assert "scripts/terraform_checks.sh is the real check" in result.stderr


def test_a_spec_change_selects_the_spec_tests(workspace: Workspace) -> None:
    workspace.commit(changed("plan_specs/v1/e01/t01-thing.yaml"))
    assert_selected(workspace.run(), ALWAYS)


# --------------------------------------------------------------------------------------------
# Quoted words and paths (v1-e01-t32). Each case commits files of its own on top of BASE, then
# describes one more commit with --diff HEAD, so BASE and the counts above stay as they are.
# --------------------------------------------------------------------------------------------


def describe(workspace: Workspace, setup: dict[str, str], change: dict[str, str]) -> Result:
    workspace.commit(setup, "setup")
    workspace.commit(change, "described")
    return workspace.run("--diff", "HEAD")


STAND_INS = {
    "tests/stand_ins/s3.py": "S3 = 1\n",
    "tests/stand_ins/abcd.py": "ABCD = 1\n",
    # Both words where a path is built from them, on a base the script cannot follow.
    "tests/clients/test_client_words.py": 'def stand_ins(root):\n    return root / "s3", root / "abcd"\n',
    # The same words as labels: not where a path is built, so they name no script at all.
    "tests/clients/test_client_labels.py": 'CLIENTS = {"s3": 1, "abcd": 2}\n',
    "tests/clients/test_imports_the_stand_in.py": "from tests.stand_ins import s3\n",
}


def test_a_quoted_word_shorter_than_four_letters_names_no_script(workspace: Workspace) -> None:
    result = describe(workspace, STAND_INS, {"tests/stand_ins/s3.py": "S3 = 2\n"})
    # `"s3"` is too short to be read as the stand-in; the test that imports the stand-in still reaches it.
    assert_selected(result, {"tests/clients/test_imports_the_stand_in.py"} | ALWAYS | READS_SOURCE)


def test_a_quoted_word_of_four_letters_still_names_its_script(workspace: Workspace) -> None:
    result = describe(workspace, STAND_INS, {"tests/stand_ins/abcd.py": "ABCD = 2\n"})
    assert_selected(result, {"tests/clients/test_client_words.py"} | ALWAYS | READS_SOURCE)


VERIFY_FIXTURES = {
    "tests/fixtures/verify/case.json": "{}\n",
    # A route ending in the folder's name: not a path from the root or from the test's folder.
    "tests/api/test_routes.py": 'ROUTE = "/account/email/verify"\n',
    # A path from the repository root.
    "tests/api/test_reads_from_the_root.py": 'CASES = "tests/fixtures/verify"\n',
    # A path from the test file's own folder, tests/.
    "tests/test_reads_beside_itself.py": 'CASES = "fixtures/verify"\n',
    # The same folder joined to the test file's folder, and an f-string's tail read from the root.
    "tests/api/test_joins_its_path.py": (
        'from pathlib import Path\n\nCASES = Path(__file__).parents[1] / "fixtures" / "verify"\n'
    ),
    "tests/api/test_formats_its_path.py": 'ROOT = "."\nCASES = f"{ROOT}/tests/fixtures/verify"\n',
    # A pattern denotes the folder before its wildcard.
    "tests/api/test_globs_the_folder.py": 'PATTERN = "tests/fixtures/verify/*.json"\n',
    # A word a path is built from, on a base the script cannot follow: it cannot tell, so it names it.
    "tests/api/test_joins_an_unknown_base.py": 'def cases(root):\n    return root / "verify"\n',
    # The folders a loop walks, to join each one later.
    "tests/api/test_walks_its_folders.py": (
        'def folders(root):\n    return [root / name for name in ("verify", "other")]\n'
    ),
    # A command's argument is not a path: it names no folder.
    "tests/cli/test_verify_command.py": 'ARGUMENTS = ["verify", "--json"]\n',
    # A command line is not one path: its words are searched, and the file's name is among them.
    "tests/api/test_runs_a_command.py": 'COMMAND = "jq . tests/fixtures/verify/case.json"\n',
}


def test_a_route_names_no_fixture_folder_but_a_path_to_it_does(workspace: Workspace) -> None:
    result = describe(workspace, VERIFY_FIXTURES, {"tests/fixtures/verify/case.json": '{"changed": 1}\n'})
    assert_selected(
        result,
        {
            "tests/api/test_reads_from_the_root.py",
            "tests/test_reads_beside_itself.py",
            "tests/api/test_joins_its_path.py",
            "tests/api/test_formats_its_path.py",
            "tests/api/test_globs_the_folder.py",
            "tests/api/test_joins_an_unknown_base.py",
            "tests/api/test_walks_its_folders.py",
            "tests/api/test_runs_a_command.py",
        }
        | ALWAYS,
    )


def test_explain_tells_a_path_to_a_file_from_a_word_that_names_it(workspace: Workspace) -> None:
    """The planted-break check runs the tests with a path to a change first (v1-e01-t40)."""
    case = "tests/fixtures/verify/case.json"
    workspace.commit(VERIFY_FIXTURES, "setup")
    workspace.commit({case: '{"changed": 1}\n'}, "described")
    lines = workspace.run("--diff", "HEAD", "--explain").stdout.splitlines()
    reasons = dict(line.split("  <- ", 1) for line in lines)
    by_path = {
        "tests/api/test_reads_from_the_root.py",
        "tests/test_reads_beside_itself.py",
        "tests/api/test_joins_its_path.py",
        "tests/api/test_formats_its_path.py",
        "tests/api/test_globs_the_folder.py",
    }
    by_word = {
        "tests/api/test_joins_an_unknown_base.py",
        "tests/api/test_walks_its_folders.py",
        "tests/api/test_runs_a_command.py",
    }
    assert {test: reasons[test] for test in by_path} == dict.fromkeys(
        by_path, f"has a path to {case}, which changed"
    )
    assert {test: reasons[test] for test in by_word} == dict.fromkeys(by_word, f"names {case}, which changed")


def test_a_folder_joined_to_the_files_own_folder_is_not_another_folder_of_that_name(
    workspace: Workspace,
) -> None:
    setup = {
        "tests/fixtures/landscape/report.txt": "shared\n",
        "packages/debate_cli/tests/fixtures/landscape/bundle.txt": "the CLI's own\n",
        "packages/debate_cli/tests/test_own_landscape.py": (
            'from pathlib import Path\n\nOWN = Path(__file__).resolve().parent / "fixtures" / "landscape"\n'
        ),
        # The same folder from a test one level down: parents[1] is packages/debate_cli/tests.
        "packages/debate_cli/tests/deeper/test_own_landscape_from_below.py": (
            "from pathlib import Path\n\n"
            'OWN = Path(__file__).resolve().parents[1] / "fixtures" / "landscape"\n'
        ),
        "tests/test_shared_landscape.py": (
            'from pathlib import Path\n\nSHARED = Path(__file__).parent / "fixtures" / "landscape"\n'
        ),
    }
    result = describe(workspace, setup, {"tests/fixtures/landscape/report.txt": "changed\n"})
    assert_selected(result, {"tests/test_shared_landscape.py"} | ALWAYS)


def test_a_module_named_only_in_an_f_strings_tail_is_data_not_a_read(workspace: Workspace) -> None:
    """The planted-break check names the modules it breaks in a clone; that does not select it."""
    setup = {
        "tests/scripts/test_plants_a_break.py": (
            f'CORE = "{CORE}"\nBREAKS = [f"{{CORE}}/nobody_imports.py", f"{{CORE}}/domain.py"]\n'
        ),
        "tests/scripts/test_reads_a_module_by_its_path.py": f'SOURCE = "{CORE}/nobody_imports.py"\n',
    }
    result = describe(workspace, setup, changed(f"{CORE}/nobody_imports.py"))
    assert_selected(result, {"tests/scripts/test_reads_a_module_by_its_path.py"} | ALWAYS | READS_SOURCE)


def reader(imports: str, body: str) -> dict[str, str]:
    """A test that parses one named file, then does `body` with its syntax tree or a folder."""
    return {
        "tests/readers/test_reader.py": (
            f"import ast\n{imports}from pathlib import Path\n\n\n"
            "def test_reads():\n"
            '    tree = ast.parse((Path(__file__).parent / "sample.py").read_text())\n'
            f"{body}"
        )
    }


# A walk on a name the file binds to the ast module walks a syntax tree, not a folder (v1-e41-t11).
@pytest.mark.parametrize(
    ("imports", "body"),
    [
        pytest.param("", "    assert list(ast.walk(tree))\n", id="ast.walk"),
        pytest.param("import ast as syntax\n", "    assert list(syntax.walk(tree))\n", id="an alias of ast"),
    ],
)
def test_a_syntax_tree_walk_on_one_named_file_is_not_a_directory_walk(
    workspace: Workspace, imports: str, body: str
) -> None:
    result = describe(workspace, reader(imports, body), changed(f"{CORE}/nobody_imports.py"))
    assert_selected(result, ALWAYS | READS_SOURCE)


# Each of these lists a folder, or may: when in doubt the rule fails toward more tests.
@pytest.mark.parametrize(
    ("imports", "body"),
    [
        pytest.param("import os\n", '    assert list(os.walk("packages"))\n', id="os.walk"),
        pytest.param("from os import walk\n", '    assert list(walk("packages"))\n', id="os's walk imported"),
        pytest.param("", '    assert list(Path("packages").walk())\n', id="Path().walk"),
        pytest.param("", "    assert list(Path(__file__).parent.walk())\n", id="a path's parent walked"),
        pytest.param("", '    root = Path("packages")\n    assert list(root.walk())\n', id="a path variable"),
        pytest.param("", '    assert list(Path("packages").rglob("*.py"))\n', id="rglob"),
        pytest.param("", '    assert list(Path("packages").glob("*.py"))\n', id="glob"),
        pytest.param("", '    assert list(Path("packages").iterdir())\n', id="iterdir"),
        pytest.param(
            "import os\n", '    assert list(ast.walk(tree)) and list(os.walk("packages"))\n', id="both walks"
        ),
        # `walk` here is ast's, but a bare call is not told apart from os's.
        pytest.param("from ast import walk\n", "    assert list(walk(tree))\n", id="ast's walk imported"),
        # The alias is also a parameter, which may be a path.
        pytest.param(
            "import ast as root\n",
            "    assert tree\n\n\ndef files(root):\n    return list(root.walk())\n",
            id="an alias rebound",
        ),
        pytest.param("", "    assert list(tree.ast.walk())\n", id="an attribute named ast"),
    ],
)
def test_a_walk_that_may_list_a_folder_still_reads_every_python_change(
    workspace: Workspace, imports: str, body: str
) -> None:
    result = describe(workspace, reader(imports, body), changed(f"{CORE}/nobody_imports.py"))
    assert_selected(result, {"tests/readers/test_reader.py"} | ALWAYS | READS_SOURCE)


def test_a_path_to_a_deleted_fixture_still_names_it(workspace: Workspace) -> None:
    workspace.delete("tests/fixtures/cards/a.json")
    assert_selected(
        workspace.run("--diff", "HEAD"),
        {
            "tests/fixture_users/test_names_file.py",
            "tests/fixture_users/test_names_folder.py",
            "tests/fixture_users/test_uses_builder.py",
        }
        | ALWAYS,
    )


# --------------------------------------------------------------------------------------------
# A conftest below the root, fixture by fixture (v1-e01-t32)
# --------------------------------------------------------------------------------------------

WORLD = f"{CORE_TESTS}/world"
WORLD_TESTS = {
    "light": f"{WORLD}/test_uses_light.py",
    "heavy": f"{WORLD}/test_uses_heavy.py",
    "none": f"{WORLD}/test_uses_no_fixture.py",
    "composed": f"{WORLD}/deeper/test_composed.py",
}
FIXTURE_WORLD = {
    f"{CORE}/world_light.py": "LIGHT = 1\n",
    f"{CORE}/world_heavy.py": "HEAVY = 1\n",
    f"{CORE}/world_lazy.py": "LAZY = 1\n",
    f"{CORE}/world_hooks.py": "def mark(items):\n    pass\n",
    f"{CORE}/world_unused.py": "NOTHING = 1\n",
    f"{WORLD}/cases/one.json": "{}\n",
    f"{WORLD}/conftest.py": (
        "from pathlib import Path\n\n"
        "import pytest\n"
        "from debate_core.world_heavy import HEAVY\n"
        "from debate_core.world_hooks import mark\n"
        "from debate_core.world_light import LIGHT\n"
        "from debate_core.world_unused import NOTHING\n\n"
        'CASES = Path(__file__).parent / "cases"\n\n\n'
        "@pytest.fixture\n"
        "def light():\n"
        "    mark([])\n"
        "    return LIGHT\n\n\n"
        "@pytest.fixture\n"
        "def heavy(light):\n"
        "    from debate_core.world_lazy import LAZY\n\n"
        "    return HEAVY + LAZY\n\n\n"
        "def pytest_collection_modifyitems(items):\n"
        "    mark(items)\n"
    ),
    f"{WORLD}/deeper/conftest.py": (
        "import pytest\n\n\n@pytest.fixture\ndef composed(heavy):\n    return heavy\n"
    ),
    WORLD_TESTS["light"]: "def test_light(light):\n    assert light\n",
    WORLD_TESTS["heavy"]: "def test_heavy(heavy):\n    assert heavy\n",
    WORLD_TESTS["none"]: "def test_plain():\n    pass\n",
    WORLD_TESTS["composed"]: "def test_composed(composed):\n    assert composed\n",
}


@pytest.mark.parametrize(
    ("module", "users"),
    [
        # `heavy` requests `light` (by its parameter alone), and the deeper conftest's `composed`
        # requests `heavy`.
        pytest.param("world_light", {"light", "heavy", "composed"}, id="a fixture and what requests it"),
        pytest.param("world_heavy", {"heavy", "composed"}, id="one fixture"),
        # Imported inside the fixture's own function: it counts for that fixture, as a top-level one does.
        pytest.param("world_lazy", {"heavy", "composed"}, id="an import inside a fixture"),
        # A hook runs for every test; `light` uses the same import, so it is not one nothing uses.
        pytest.param("world_hooks", {"light", "heavy", "none", "composed"}, id="a pytest hook"),
        # Nothing uses it, but an import that fails would fail every test beneath the conftest.
        pytest.param("world_unused", {"light", "heavy", "none", "composed"}, id="an import nothing uses"),
    ],
)
def test_what_a_conftests_fixture_needs_selects_the_tests_using_that_fixture(
    workspace: Workspace, module: str, users: set[str]
) -> None:
    result = describe(workspace, FIXTURE_WORLD, changed_text(FIXTURE_WORLD, f"{CORE}/{module}.py"))
    assert_selected(result, {WORLD_TESTS[user] for user in users} | ALWAYS | READS_SOURCE)


def test_a_file_a_conftest_names_still_selects_every_test_beneath_it(workspace: Workspace) -> None:
    result = describe(workspace, FIXTURE_WORLD, {f"{WORLD}/cases/one.json": '{"changed": 1}\n'})
    assert_selected(result, set(WORLD_TESTS.values()) | ALWAYS)


def test_a_conftest_reached_by_a_fixtures_import_and_by_a_name_reaches_every_test_beneath_it(
    workspace: Workspace,
) -> None:
    change = {
        **changed_text(FIXTURE_WORLD, f"{CORE}/world_light.py"),
        f"{WORLD}/cases/one.json": '{"changed": 1}\n',
    }
    result = describe(workspace, FIXTURE_WORLD, change)
    assert_selected(result, set(WORLD_TESTS.values()) | ALWAYS | READS_SOURCE)


def test_explain_names_the_fixture_a_test_reaches_a_change_through(workspace: Workspace) -> None:
    workspace.commit(FIXTURE_WORLD, "setup")
    workspace.commit(changed_text(FIXTURE_WORLD, f"{CORE}/world_lazy.py"), "described")
    lines = workspace.run("--diff", "HEAD", "--explain").stdout.splitlines()
    assert (
        f"{WORLD_TESTS['heavy']}  <- uses the heavy fixture of {WORLD}/conftest.py, which needs "
        f"debate_core.world_lazy ({CORE}/world_lazy.py), which changed"
    ) in lines


def changed_text(files: dict[str, str], path: str) -> dict[str, str]:
    return {path: files[path] + "\n# changed\n"}


# --------------------------------------------------------------------------------------------
# The root pyproject.toml, table by table (v1-e01-t32)
# --------------------------------------------------------------------------------------------

LINTED = (
    BASE["pyproject.toml"] + "addopts = \"-m 'not slow'\"\n\n"
    '[project]\nname = "workspace"\ndependencies = ["typer>=0.12"]\n\n'
    "[tool.importlinter]\n"
    'root_packages = ["debate_core", "debate_cli"]\n\n'
    "[[tool.importlinter.contracts]]\n"
    'name = "The domain imports no adapter"\n'
    'type = "forbidden"\n'
    'source_modules = ["debate_core.domain"]\n'
    'forbidden_modules = ["debate_core.integrations"]\n'
)
READS_THE_PYPROJECT = {"tests/test_reads_the_pyproject.py": 'PYPROJECT = "pyproject.toml"\n'}


def test_an_import_linter_only_root_pyproject_change_selects_the_architecture_tests(
    workspace: Workspace,
) -> None:
    contract = LINTED.replace('"debate_core.integrations"]', '"debate_core.integrations", "debate_cli"]')
    result = describe(
        workspace, {"pyproject.toml": LINTED, **READS_THE_PYPROJECT}, {"pyproject.toml": contract}
    )
    # tests/architecture is in the always-run list too; the test that names pyproject.toml is not chosen.
    assert_selected(result, ALWAYS)
    assert (
        "tests/architecture/test_layers.py  <- reads [tool.importlinter] of pyproject.toml, the only "
        "table that changed"
    ) in workspace.run("--diff", "HEAD", "--explain").stdout.splitlines()


def test_adding_the_import_linter_table_on_a_branch_selects_the_architecture_tests(
    workspace: Workspace,
) -> None:
    workspace.commit(
        {"pyproject.toml": BASE["pyproject.toml"] + LINTED[LINTED.index("[tool.importlinter]") :]}
    )
    assert_selected(workspace.run(), ALWAYS)


@pytest.mark.parametrize(
    "edit",
    [
        pytest.param(lambda text: text.replace("not slow", "not slow and not live"), id="the pytest table"),
        pytest.param(
            lambda text: text.replace("not slow", "not live").replace('"debate_cli"]', '"debate_api"]'),
            id="the pytest and import-linter tables",
        ),
        pytest.param(lambda text: text.replace("typer>=0.12", "typer>=0.13"), id="a dependency"),
        pytest.param(lambda text: text + "\n[tool.uv]\npackage = false\n", id="another tool's table"),
        pytest.param(lambda text: text + "\n# only a comment\n", id="only a comment"),
        pytest.param(lambda text: text + "\n[tool.importlinter\n", id="a file that does not parse"),
    ],
)
def test_any_other_root_pyproject_change_is_the_whole_selection(
    workspace: Workspace, edit: Callable[[str], str]
) -> None:
    result = describe(workspace, {"pyproject.toml": LINTED}, {"pyproject.toml": edit(LINTED)})
    assert result.status == 0
    assert result.stdout == (
        "The whole selection is affected: pyproject.toml is shared test ground. CI runs it on the pull "
        "request; a session does not (working agreement 10).\n"
    )


def test_a_packages_pyproject_is_the_whole_selection_whichever_table_changed(workspace: Workspace) -> None:
    package = "packages/debate_cli/pyproject.toml"
    linted = BASE[package] + '\n[tool.importlinter]\nroot_packages = ["debate_cli"]\n'
    result = describe(
        workspace, {package: linted}, {package: linted.replace('["debate_cli"]', '["debate_core"]')}
    )
    assert result.whole
    assert f"{package} is shared test ground" in result.stdout


# --------------------------------------------------------------------------------------------
# The container and the app (v1-e01-t39): an import inside a factory is that factory's, a
# command's `cli.services.X` reaches factory X, and a test that runs the app reaches the commands
# its literal arguments name. Each case commits CLI_WORLD over BASE's app.py, then describes one
# more commit.
# --------------------------------------------------------------------------------------------

CLI = "packages/debate_cli/src/debate_cli"
CLI_TESTS = "packages/debate_cli/tests"
RUNS = {
    "verify": f"{CLI_TESTS}/test_verify_command.py",
    "remove": f"{CLI_TESTS}/test_remove_command.py",
    "files": f"{CLI_TESTS}/test_files_command.py",
    "caselist help": f"{CLI_TESTS}/test_caselist_help.py",
    "help and verify": f"{CLI_TESTS}/test_help_and_verify.py",
    "files build help": f"{CLI_TESTS}/test_files_build_help.py",
    "verify, and remove through a fixture": f"{CLI_TESTS}/world/test_world_verify.py",
    "tub index build": f"{CLI_TESTS}/test_tub_index_build.py",
    "verify, and index build without tub": f"{CLI_TESTS}/test_index_build_without_tub.py",
    "unreadable": f"{CLI_TESTS}/test_runs_what_it_reads.py",
    "remove, by a helper": f"{CLI_TESTS}/test_caselist_by_a_helper.py",
    "verify, beside prose": f"{CLI_TESTS}/test_prose_names_nothing.py",
    "remove, installed": "tests/smoke/test_remove_smoke.py",
    "verify, installed": "tests/smoke/test_verify_smoke.py",
    # BASE's: `debate-research --version` names no command, so it cannot be told which one it runs.
    "version": "tests/runs_the_cli/test_installed_cli.py",
}
BUILDS_THE_PARSER = f"{CLI_TESTS}/test_container_parser.py"
WALKS_THE_CONTAINER = f"{CLI_TESTS}/test_every_factory.py"
# Calls the function that reads the container's source; the app imports the module for another one.
READS_THE_WIRING = f"{CLI_TESTS}/test_wiring_check.py"
# Imports a module whose module code reads the container by reflection.
READS_THE_INDEX = f"{CLI_TESTS}/test_factory_index.py"
# Beside a conftest whose fixture runs the app through a helper, and uses no fixture itself.
BESIDE_THE_WORLD = f"{CLI_TESTS}/world/test_world_plain.py"
ALL_RUNS = set(RUNS.values())
CANNOT_TELL = {RUNS["unreadable"], RUNS["version"], RUNS["help and verify"]}

CLI_WORLD = {
    f"{CORE}/store_adapter.py": "class StoreAdapter:\n    pass\n",
    f"{CORE}/parser_adapter.py": "class Parser:\n    pass\n",
    f"{CORE}/verify_rules.py": "RULES = 1\n",
    f"{CORE}/container_limits.py": "LIMIT = 1\n",
    f"{CLI}/container.py": (
        "from debate_core.container_limits import LIMIT\n"
        "from debate_core.verify_rules import RULES\n\n"
        "MOST = LIMIT\n\n\n"
        "class ServiceContainer:\n"
        "    def verified(self):\n"
        "        return RULES\n\n"
        "    def bucket(self):\n"
        "        from debate_core.store_adapter import StoreAdapter\n\n"
        "        return StoreAdapter()\n\n"
        "    def removal(self):\n"
        "        return self.bucket()\n\n"
        "    def parser(self):\n"
        "        from debate_core.parser_adapter import Parser\n\n"
        "        return Parser()\n"
    ),
    f"{CLI}/context.py": (
        "from debate_cli.container import ServiceContainer\n\n\n"
        "class CliContext:\n    services: ServiceContainer\n"
    ),
    f"{CLI}/commands/__init__.py": "",
    f"{CLI}/commands/verify.py": (
        "from debate_cli.context import CliContext\n\n\n"
        "def verify(cli: CliContext):\n    return cli.services.verified()\n"
    ),
    # Two spellings: `cli.services.X`, and `services = cli.services` then `services.X`.
    f"{CLI}/commands/caselist_remove.py": (
        "from debate_cli.context import CliContext\n\n\n"
        "def remove(cli: CliContext):\n    return cli.services.removal()\n\n\n"
        "def unsuppress(cli: CliContext):\n    services = cli.services\n    return services.removal()\n"
    ),
    # A third: the container handed to a helper, which asks it for the factory.
    f"{CLI}/commands/files.py": (
        "from debate_cli.context import CliContext\n\n\n"
        "def build(cli: CliContext):\n    return parse_with(cli.services)\n\n\n"
        "def parse_with(services):\n    return services.parser()\n"
    ),
    # A group inside a group: `tub index build`.
    f"{CLI}/commands/tub_index.py": (
        "from debate_cli.context import CliContext\n\n\n"
        "def build(cli: CliContext):\n    return cli.services.parser()\n"
    ),
    RUNS[
        "tub index build"
    ]: 'from debate_cli.app import main\n\n\ndef test_build():\n    main("tub", "index", "build")\n',
    # `index build` is not `tub index build`; the file names `verify`, so it can be told apart.
    RUNS["verify, and index build without tub"]: (
        "from debate_cli.app import main\n\n\n"
        'def test_build():\n    main("index", "build")\n\n\ndef test_verify():\n    main("verify")\n'
    ),
    f"{CLI}/command_registry.py": (
        "import typer\n\n"
        "from debate_cli.commands import caselist_remove, files, tub_index, verify\n\n\n"
        "def register_commands(app: typer.Typer) -> None:\n"
        '    app.command("verify")(verify.verify)\n\n'
        '    disclosed_evidence = command_group("caselist", "Caselist evidence.")\n'
        '    disclosed_evidence.command("remove")(caselist_remove.remove)\n'
        '    disclosed_evidence.command("unsuppress")(caselist_remove.unsuppress)\n'
        "    app.add_typer(disclosed_evidence)\n\n"
        '    evidence_files = command_group("files", "Evidence files.")\n'
        '    evidence_files.command("build")(files.build)\n'
        "    app.add_typer(evidence_files)\n\n"
        '    search_pilot = command_group("tub", "The search pilot.")\n'
        '    search_index = command_group("index", "Its index.")\n'
        '    search_index.command("build")(tub_index.build)\n'
        "    search_pilot.add_typer(search_index)\n"
        "    app.add_typer(search_pilot)\n\n\n"
        "def command_group(name: str, help_text: str) -> typer.Typer:\n"
        "    return typer.Typer(name=name, help=help_text)\n"
    ),
    f"{CLI}/app.py": (
        "from debate_cli.command_registry import register_commands\n"
        "from debate_cli.context import CliContext\n"
        "from debate_cli.wiring_check import describe_failure\n\n\n"
        "def main(*arguments):\n    pass\n"
    ),
    f"{CLI}/wiring_check.py": (
        'CONTAINER_MODULE = "debate_cli.container"\n\n\n'
        "def wired():\n    return CONTAINER_MODULE\n\n\n"
        "def describe_failure(error):\n    return str(error)\n"
    ),
    f"{CLI}/factory_index.py": (
        "from debate_cli.container import ServiceContainer\n\n"
        "INDEX = []\n"
        "for name in dir(ServiceContainer):\n    INDEX.append(name)\n"
    ),
    READS_THE_INDEX: "from debate_cli.factory_index import INDEX\n\n\ndef test_index():\n    assert INDEX\n",
    # A conftest whose fixture runs `caselist remove` through the installed CLI's helper, for a test
    # whose own arguments name only `verify`.
    f"{CLI_TESTS}/world/conftest.py": (
        "import pytest\nfrom tests.smoke.installed import run\n\n\n"
        '@pytest.fixture\ndef world():\n    return lambda: run("caselist", "remove", "--execute")\n'
    ),
    RUNS["verify, and remove through a fixture"]: (
        'from tests.smoke.installed import run\n\n\ndef test_verify(world):\n    world()\n    run("verify")\n'
    ),
    BESIDE_THE_WORLD: "def test_plain():\n    pass\n",
    READS_THE_WIRING: (
        "from debate_cli.wiring_check import wired\n\n\ndef test_wired():\n    assert wired()\n"
    ),
    # A helper that puts the group first, and the test that finishes the command.
    RUNS["remove, by a helper"]: (
        "from debate_cli.app import main\n\n\n"
        'def caselist(*arguments):\n    return main("caselist", *arguments)\n\n\n'
        'def test_remove():\n    caselist("remove", "--team", "T")\n'
    ),
    # Prose that mentions a command is not an argument.
    RUNS["verify, beside prose"]: (
        "from debate_cli.app import main\n\n\n"
        'def test_verify():\n    main("verify")\n    print("run caselist remove before you verify")\n'
    ),
    RUNS["verify"]: (
        "from typer.testing import CliRunner\n\nfrom debate_cli.app import main\n\n\n"
        'def test_verify():\n    CliRunner().invoke(main, ["verify", "--json"])\n'
    ),
    RUNS["remove"]: (
        "from debate_cli.app import main\n\n"
        'REMOVE = ("caselist", "remove", "--team", "T")\n\n\n'
        "def test_remove():\n    main(*REMOVE)\n"
    ),
    RUNS["files"]: 'from debate_cli.app import main\n\n\ndef test_build():\n    main("files", "build")\n',
    # The group alone shows its help, which lists every command in it.
    RUNS["caselist help"]: (
        "from debate_cli.app import main\n\n\n"
        'def test_help():\n    main("caselist")\n\n\ndef test_verify():\n    main("verify")\n'
    ),
    # The root's help lists every command, whatever else the file runs.
    RUNS["help and verify"]: (
        "from debate_cli.app import main\n\n\n"
        'def test_help():\n    main("--help")\n\n\ndef test_verify():\n    main("verify")\n'
    ),
    # A command's own help is that command's.
    RUNS["files build help"]: (
        'from debate_cli.app import main\n\n\ndef test_help():\n    main("files", "build", "--help")\n'
    ),
    # Its arguments come from a file, so no literal says which command it runs.
    RUNS["unreadable"]: (
        "import json\nfrom pathlib import Path\n\nfrom debate_cli.app import main\n\n\n"
        "def test_each_listed_command(tmp_path):\n"
        "    for arguments in json.loads(Path(tmp_path).read_text()):\n"
        "        main(*arguments)\n"
    ),
    # A helper that runs the installed CLI with whatever it is given: the tests that use it name the command.
    "tests/smoke/installed.py": (
        "import subprocess\n\n\ndef run(*arguments):\n"
        '    return subprocess.run(["debate-research", *arguments])\n'
    ),
    RUNS["remove, installed"]: (
        "from tests.smoke.installed import run\n\n\n"
        'def test_remove():\n    run("caselist", "remove", "--execute")\n'
    ),
    RUNS["verify, installed"]: (
        'from tests.smoke.installed import run\n\n\ndef test_verify():\n    run("verify")\n'
    ),
    BUILDS_THE_PARSER: (
        "from debate_cli.container import ServiceContainer\n\n\n"
        "def test_parser():\n    assert ServiceContainer().parser()\n"
    ),
    WALKS_THE_CONTAINER: (
        "from debate_cli.container import ServiceContainer\n\n\n"
        "def test_every_factory():\n"
        "    for name in vars(ServiceContainer):\n"
        "        getattr(ServiceContainer(), name)\n"
    ),
}


def described_in_the_cli_world(workspace: Workspace, change: dict[str, str], *args: str) -> Result:
    workspace.commit(CLI_WORLD, "setup")
    workspace.commit(change, "described")
    return workspace.run("--diff", "HEAD", *args)


def changed_in_the_world(path: str) -> dict[str, str]:
    return {path: CLI_WORLD[path] + "\n# changed\n"}


@pytest.mark.parametrize(
    ("module", "expected"),
    [
        # Imported inside `bucket`, which `removal` calls; `caselist remove` and `unsuppress` ask for
        # `removal`. The group's help lists them, and the tests that cannot be told apart run anything.
        pytest.param(
            "store_adapter",
            {RUNS["remove"], RUNS["remove, installed"], RUNS["remove, by a helper"], RUNS["caselist help"]}
            | {
                RUNS["verify, and remove through a fixture"],
                WALKS_THE_CONTAINER,
                READS_THE_WIRING,
                READS_THE_INDEX,
            }
            | CANNOT_TELL,
            id="an import inside a factory another factory calls",
        ),
        # Imported inside `parser`, which `files build` asks for through a helper it hands the container.
        pytest.param(
            "parser_adapter",
            {RUNS["files"], RUNS["files build help"], RUNS["tub index build"], BUILDS_THE_PARSER}
            | {WALKS_THE_CONTAINER, READS_THE_WIRING, READS_THE_INDEX}
            | CANNOT_TELL,
            id="an import inside a factory a helper asks for",
        ),
        # Imported at the top, but only `verified` uses it.
        pytest.param(
            "verify_rules",
            {RUNS["verify"], RUNS["verify, installed"], RUNS["verify, beside prose"], RUNS["caselist help"]}
            | {
                RUNS["verify, and remove through a fixture"],
                RUNS["verify, and index build without tub"],
                WALKS_THE_CONTAINER,
                READS_THE_WIRING,
                READS_THE_INDEX,
            }
            | CANNOT_TELL,
            id="a top-level import one factory uses",
        ),
        # Imported at the top and used by module code: importing the container runs it. The wiring
        # check reads the container's import statements, which did not change, so it is not reached.
        pytest.param(
            "container_limits",
            ALL_RUNS | {BUILDS_THE_PARSER, WALKS_THE_CONTAINER, READS_THE_INDEX},
            id="a top-level import module code uses",
        ),
    ],
)
def test_an_integration_reaches_the_tests_of_the_commands_whose_factories_import_it(
    workspace: Workspace, module: str, expected: set[str]
) -> None:
    result = described_in_the_cli_world(workspace, changed_in_the_world(f"{CORE}/{module}.py"))
    assert_selected(result, expected | ALWAYS | READS_SOURCE)


def test_a_command_module_reaches_the_tests_that_name_its_commands(workspace: Workspace) -> None:
    result = described_in_the_cli_world(workspace, changed_in_the_world(f"{CLI}/commands/caselist_remove.py"))
    assert_selected(
        result,
        {RUNS["remove"], RUNS["remove, installed"], RUNS["remove, by a helper"], RUNS["caselist help"]}
        | {RUNS["verify, and remove through a fixture"]}
        | CANNOT_TELL
        | ALWAYS
        | READS_SOURCE,
    )


@pytest.mark.parametrize("module", ["app.py", "command_registry.py", "context.py"])
def test_the_app_itself_reaches_every_test_that_runs_it(workspace: Workspace, module: str) -> None:
    result = described_in_the_cli_world(workspace, changed_in_the_world(f"{CLI}/{module}"))
    assert_selected(result, ALL_RUNS | ALWAYS | READS_SOURCE)


def test_a_registry_the_script_cannot_read_reaches_every_command(workspace: Workspace) -> None:
    looped = CLI_WORLD[f"{CLI}/command_registry.py"].replace(
        '    app.command("verify")(verify.verify)\n',
        '    for name, command in (("verify", verify.verify),):\n        app.command(name)(command)\n',
    )
    workspace.commit({**CLI_WORLD, f"{CLI}/command_registry.py": looped}, "setup")
    workspace.commit(changed_in_the_world(f"{CORE}/store_adapter.py"), "described")
    assert_selected(
        workspace.run("--diff", "HEAD"),
        ALL_RUNS | {WALKS_THE_CONTAINER, READS_THE_WIRING, READS_THE_INDEX} | ALWAYS | READS_SOURCE,
    )


def test_explain_names_the_factory_and_the_command_a_test_is_reached_through(workspace: Workspace) -> None:
    result = described_in_the_cli_world(
        workspace, changed_in_the_world(f"{CORE}/store_adapter.py"), "--explain"
    )
    reasons = dict(line.split("  <- ", 1) for line in result.stdout.splitlines())
    assert reasons[RUNS["remove, installed"]] == (
        "imports tests/smoke/installed.py, which runs debate_cli.app "
        f"({CLI}/app.py) for `caselist remove` and `caselist unsuppress`, "
        f"which registers debate_cli.commands.caselist_remove ({CLI}/commands/caselist_remove.py), "
        f"which asks for debate_cli.container's removal ({CLI}/container.py), "
        f"which calls debate_cli.container's bucket ({CLI}/container.py), "
        f"which imports debate_core.store_adapter ({CORE}/store_adapter.py), which changed"
    )


# --------------------------------------------------------------------------------------------
# A mention of the console script in a string (v1-e01-t44). It runs the app when the string, or a
# line of it, starts with the program, when it is the program alone or a path to it, and when the
# text before it is not a sentence. A sentence before it, or around the code span or quotes that
# hold it, makes it prose. Each case commits CLI_WORLD and its files, then describes a change to
# `caselist remove`'s module, which reaches every file that runs the app and names no command.
# --------------------------------------------------------------------------------------------

MENTIONS = "tests/mentions"
REMOVE_MODULE = f"{CLI}/commands/caselist_remove.py"
REACHES_REMOVE = (
    {RUNS["remove"], RUNS["remove, installed"], RUNS["remove, by a helper"], RUNS["caselist help"]}
    | {RUNS["verify, and remove through a fixture"]}
    | CANNOT_TELL
    | ALWAYS
    | READS_SOURCE
)
COMMAND_LINES = {
    f"{MENTIONS}/test_shell_command.py": (
        "import subprocess\n\n\ndef test_remove():\n"
        '    subprocess.run("debate-research caselist remove --team T", shell=True)\n'
    ),
    # A line of a script the test writes and runs, after a line that reads like words.
    f"{MENTIONS}/test_script_line.py": (
        "import subprocess\n\n\ndef test_version(tmp_path):\n"
        '    (tmp_path / "check.sh").write_text("echo checking the build\\n  debate-research --version\\n")\n'
        '    subprocess.run(["sh", str(tmp_path / "check.sh")])\n'
    ),
}
PROGRAM_ALONE = {
    f"{MENTIONS}/test_argument_list.py": (
        "import subprocess\n\n\ndef test_remove():\n"
        '    subprocess.run(["debate-research", "caselist", "remove", "--team", "T"])\n'
    ),
    f"{MENTIONS}/test_which.py": (
        "import shutil\nimport subprocess\n\n\ndef test_version():\n"
        '    subprocess.run([shutil.which("debate-research"), "--version"])\n'
    ),
}
PATHS_TO_THE_PROGRAM = {
    f"{MENTIONS}/test_path_to_the_program.py": (
        "import subprocess\nimport sys\n\n\ndef test_version():\n"
        '    subprocess.run([f"{sys.prefix}/bin/debate-research", "--version"])\n'
    ),
}
# Shell syntax, an option, a program that runs its arguments, or nothing before its quote: no sentence.
UNREADABLE_MENTIONS = {
    f"{MENTIONS}/test_after_an_assignment.py": (
        "import subprocess\n\n\ndef test_version():\n"
        '    subprocess.run("DEBATE_ENV=dev debate-research --version", shell=True)\n'
    ),
    f"{MENTIONS}/test_after_an_operator.py": (
        "import subprocess\n\n\ndef test_version():\n"
        '    subprocess.run("cd /tmp && debate-research --version", shell=True)\n'
    ),
    f"{MENTIONS}/test_after_a_runner.py": (
        "import subprocess\n\n\ndef test_version():\n"
        '    subprocess.run("uv run debate-research --version", shell=True)\n'
    ),
    f"{MENTIONS}/test_after_an_option.py": (
        "import subprocess\n\n\ndef test_version():\n"
        '    subprocess.run("sudo -u someone debate-research --version", shell=True)\n'
    ),
    f"{MENTIONS}/test_quoted_after_a_runner.py": (
        "import subprocess\n\n\ndef test_version():\n"
        "    subprocess.run(\"uv run 'debate-research' --version\", shell=True)\n"
    ),
    f"{MENTIONS}/test_quoted_with_nothing_before.py": (
        "import subprocess\n\n\ndef test_version():\n"
        "    subprocess.run(\"'debate-research' --version\", shell=True)\n"
    ),
}
MESSAGES = {
    f"{MENTIONS}/test_code_span_in_a_sentence.py": (
        'MESSAGE = "Run `debate-research caselist remove --team T` before you pull."\n'
    ),
    # A fragment a message joins into its sentence; a later span, after one with options.
    f"{MENTIONS}/test_code_spans.py": (
        "def hint(team):\n"
        '    return f"`debate-research caselist remove --team {team}`"\n\n\n'
        'BOTH = "Run `debate-research caselist remove --team A` and `debate-research caselist remove`."\n'
    ),
    f"{MENTIONS}/test_shell_line_in_a_code_span.py": (
        'MESSAGE = "Never run `aws sso login && debate-research caselist remove` from cron."\n'
    ),
    f"{MENTIONS}/test_text_before.py": 'MESSAGE = "Fix: debate-research caselist remove, then pull again."\n',
    f"{MENTIONS}/test_text_before_on_a_later_line.py": (
        'MESSAGE = "The pull stopped.\\n\\nFix: debate-research caselist remove"\n'
    ),
    f"{MENTIONS}/test_quoted_in_a_sentence.py": (
        "MESSAGE = \"Run 'debate-research caselist remove' before you pull.\"\n"
    ),
    # The data directory and a folder of the same name are not the program.
    f"{MENTIONS}/test_data_directory.py": (
        "from pathlib import Path\n\n"
        'DATA = Path.home() / ".debate-research"\nDEV = "~/.debate-research/dev"\n'
    ),
    f"{MENTIONS}/test_folder_of_that_name.py": 'STATE = "/var/lib/debate-research/dev"\n',
}
CONFTEST_MENTIONS = {
    f"{MENTIONS}/conftest.py": (
        "import subprocess\n\nimport pytest\n\n\n"
        '@pytest.fixture\ndef hint():\n    return "Run `debate-research caselist remove` first."\n\n\n'
        '@pytest.fixture\ndef version():\n    return subprocess.run(["debate-research", "--version"])\n'
    ),
    f"{MENTIONS}/test_uses_the_hint.py": "def test_hint(hint):\n    assert hint\n",
    f"{MENTIONS}/test_uses_the_version.py": "def test_version(version):\n    assert version\n",
}


def described_with_mentions(workspace: Workspace, files: dict[str, str], *args: str) -> Result:
    workspace.commit({**CLI_WORLD, **files}, "setup")
    workspace.commit(changed_in_the_world(REMOVE_MODULE), "described")
    return workspace.run("--diff", "HEAD", *args)


def test_a_string_that_starts_like_a_command_line_runs_the_app(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, COMMAND_LINES)
    assert_selected(result, REACHES_REMOVE | set(COMMAND_LINES))


def test_an_argument_list_or_a_lookup_that_names_the_program_alone_runs_the_app(
    workspace: Workspace,
) -> None:
    result = described_with_mentions(workspace, PROGRAM_ALONE)
    assert_selected(result, REACHES_REMOVE | set(PROGRAM_ALONE))


def test_a_path_to_the_program_runs_the_app(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, PATHS_TO_THE_PROGRAM)
    assert_selected(result, REACHES_REMOVE | set(PATHS_TO_THE_PROGRAM))


def test_a_mention_the_rule_cannot_read_as_a_sentence_runs_the_app(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, UNREADABLE_MENTIONS)
    assert_selected(result, REACHES_REMOVE | set(UNREADABLE_MENTIONS))


def test_a_mention_inside_a_message_is_prose(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, MESSAGES)
    assert_selected(result, REACHES_REMOVE)


def test_a_conftest_reads_a_mention_in_a_message_as_prose_too(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, CONFTEST_MENTIONS)
    assert_selected(result, REACHES_REMOVE | {f"{MENTIONS}/test_uses_the_version.py"})


def test_a_shell_script_is_read_whole_so_any_mention_in_it_runs_the_app(workspace: Workspace) -> None:
    files = {
        f"{MENTIONS}/remove.sh": "echo 'Fix: run debate-research doctor first'\n",
        f"{MENTIONS}/test_runs_the_script.py": (
            "import subprocess\nfrom pathlib import Path\n\n\ndef test_script():\n"
            '    subprocess.run(["sh", str(Path(__file__).parent / "remove.sh")])\n'
        ),
    }
    result = described_with_mentions(workspace, files)
    assert_selected(result, REACHES_REMOVE | {f"{MENTIONS}/test_runs_the_script.py"})


def test_every_mention_runs_reads_any_mention_as_a_run_as_before(workspace: Workspace) -> None:
    result = described_with_mentions(workspace, MESSAGES, "--every-mention-runs")
    assert_selected(result, REACHES_REMOVE | set(MESSAGES))


# --------------------------------------------------------------------------------------------
# A change to container.py itself (v1-e01-t43): a factory's code is that factory's, and anything
# that runs when the module is imported is the whole file's. Each case commits CLI_WORLD, with any
# extra files it names, then describes one more commit to container.py.
# --------------------------------------------------------------------------------------------

CONTAINER_FILE = f"{CLI}/container.py"
# What reading container.py as one file selects: the app through context.py, every file importing
# the container, and the wiring check, whose module names the container.
WHOLE_CONTAINER = ALL_RUNS | {BUILDS_THE_PARSER, WALKS_THE_CONTAINER, READS_THE_WIRING, READS_THE_INDEX}
# What reaches every part: the reflection, the source reader's caller and the index built by reflection.
EVERY_PART = {WALKS_THE_CONTAINER, READS_THE_WIRING, READS_THE_INDEX}
VERIFIED_TESTS = {
    RUNS["verify"],
    RUNS["verify, installed"],
    RUNS["verify, beside prose"],
    RUNS["caselist help"],
    RUNS["verify, and remove through a fixture"],
    RUNS["verify, and index build without tub"],
}
REMOVAL_TESTS = {
    RUNS["remove"],
    RUNS["remove, installed"],
    RUNS["remove, by a helper"],
    RUNS["caselist help"],
    RUNS["verify, and remove through a fixture"],
}


def container_edit(old: str, new: str, setup: dict[str, str] | None = None) -> dict[str, str]:
    container = (setup or CLI_WORLD)[CONTAINER_FILE]
    assert container.count(old) == 1, old
    return {CONTAINER_FILE: container.replace(old, new)}


def described_after(
    workspace: Workspace, change: dict[str, str], *args: str, setup: dict[str, str] | None = None
) -> Result:
    workspace.commit({**CLI_WORLD, **(setup or {})}, "setup")
    workspace.commit(change, "described")
    return workspace.run("--diff", "HEAD", *args)


def test_a_changed_factory_reaches_only_the_tests_that_ask_for_it(workspace: Workspace) -> None:
    result = described_after(
        workspace, container_edit("        return RULES\n", "        return RULES or None\n")
    )
    assert_selected(result, VERIFIED_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read by part. Parts changed: verified." in result.stderr


def test_a_changed_helper_reaches_the_tests_of_the_factories_that_call_it(workspace: Workspace) -> None:
    # `removal` calls `bucket`; nothing asks for `bucket` itself.
    result = described_after(
        workspace,
        container_edit("        return StoreAdapter()\n", "        return StoreAdapter() or None\n"),
    )
    assert_selected(result, REMOVAL_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE)


def test_a_helper_reaches_its_callers_callers(workspace: Workspace) -> None:
    # `bucket` calls `_store`, a function beside the class: `removal`'s tests are two calls away.
    setup = container_edit(
        "        return StoreAdapter()\n",
        "        return _store(StoreAdapter)\n",
    )
    setup[CONTAINER_FILE] += "\n\ndef _store(kind):\n    return kind()\n"
    change = container_edit("    return kind()\n", "    return kind() or None\n", setup)
    result = described_after(workspace, change, setup=setup)
    assert_selected(result, REMOVAL_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE)


@pytest.mark.parametrize(
    "decorator",
    ["", "    @property\n"],
    ids=["a new method", "a new property"],
)
def test_a_new_factory_reaches_only_what_names_it(workspace: Workspace, decorator: str) -> None:
    named = f"{CLI_TESTS}/test_archive.py"
    setup = {
        named: "from debate_cli.container import ServiceContainer\n\n\n"
        "def test_archive():\n    assert ServiceContainer().archive\n"
    }
    change = container_edit(
        "    def removal(self):\n",
        f"{decorator}    def archive(self):\n        return 1\n\n    def removal(self):\n",
    )
    result = described_after(workspace, change, setup=setup)
    assert_selected(result, {named} | EVERY_PART | ALWAYS | READS_SOURCE)


@pytest.mark.parametrize(
    ("postponed", "by_part"),
    [(False, False), (True, True)],
    ids=["evaluated when defined", "postponed by the __future__ import"],
)
def test_an_annotation_on_a_new_factory_runs_on_import_unless_postponed(
    workspace: Workspace, postponed: bool, by_part: bool
) -> None:
    future = "from __future__ import annotations\n\n" if postponed else ""
    setup = {CONTAINER_FILE: future + CLI_WORLD[CONTAINER_FILE]}
    change = container_edit(
        "    def removal(self):\n",
        "    def archive(self) -> Limit:\n        return 1\n\n    def removal(self):\n",
        setup,
    )
    result = described_after(workspace, change, setup=setup)
    if by_part:
        assert_selected(result, EVERY_PART | ALWAYS | READS_SOURCE)
    else:
        assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
        assert "is read as one file: the new archive runs code on import" in result.stderr


def test_a_file_that_runs_the_container_module_is_reached_by_any_part(workspace: Workspace) -> None:
    # A console script whose module is the container: the test that runs it names no module.
    runs_it = "tests/runs_the_cli/test_container_script.py"
    cli_project = (
        BASE["packages/debate_cli/pyproject.toml"] + 'debate-container = "debate_cli.container:main"\n'
    )
    setup = {
        "packages/debate_cli/pyproject.toml": cli_project,
        runs_it: 'import subprocess\n\n\ndef test_it():\n    subprocess.run(["debate-container"])\n',
    }
    result = described_after(
        workspace, container_edit("        return RULES\n", "        return RULES or None\n"), setup=setup
    )
    assert_selected(result, {runs_it} | VERIFIED_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE)


def test_a_comment_reaches_no_part(workspace: Workspace) -> None:
    result = described_after(
        workspace, container_edit("        return RULES\n", "        # The rules.\n        return RULES\n")
    )
    assert_selected(result, ALWAYS | READS_SOURCE)
    assert "Parts changed: none: only comments or layout." in result.stderr


def test_a_file_naming_the_container_module_another_way_is_still_reached_by_the_name(
    workspace: Workspace,
) -> None:
    # The module alone, and a dotted name built at run time: neither says which name it reads.
    imports_it = f"{CLI_TESTS}/test_imports_the_container_by_name.py"
    builds_a_name = f"{CLI_TESTS}/test_builds_a_container_name.py"
    setup = {
        imports_it: (
            'import importlib\n\n\ndef test_it():\n    importlib.import_module("debate_cli.container")\n'
        ),
        builds_a_name: (
            "def test_it(monkeypatch):\n"
            '    for name in ("RULES", "LIMIT"):\n'
            '        monkeypatch.setattr(f"debate_cli.container.{name}", 2)\n'
        ),
    }
    result = described_after(
        workspace, container_edit("        return RULES\n", "        return RULES or None\n"), setup=setup
    )
    assert_selected(
        result,
        {imports_it, builds_a_name} | VERIFIED_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE,
    )


@pytest.mark.parametrize(
    ("old", "new", "reason"),
    [
        pytest.param(
            "from debate_core.verify_rules import RULES\n",
            "from debate_core.verify_rules import RULES\nfrom debate_core.parser_adapter import Parser\n",
            "it loads debate_core.parser_adapter, which its imports did not load before (line 3)",
            id="an import added",
        ),
        pytest.param(
            "from debate_core.verify_rules import RULES\n\n",
            "from debate_core.verify_rules import RULES as RULE_SET\n\nRULES = RULE_SET\n\n",
            "it changes a module constant (line 4)",
            id="an import renamed",
        ),
        pytest.param(
            "MOST = LIMIT\n",
            "MOST = LIMIT + 1\n",
            "it changes a module constant (line 4)",
            id="a module constant",
        ),
        pytest.param(
            "from debate_core.container_limits import LIMIT\n",
            '"""The services."""\n\nfrom debate_core.container_limits import LIMIT\n',
            "it changes the module docstring (line 1)",
            id="the module docstring",
        ),
        pytest.param(
            "class ServiceContainer:\n",
            "class ServiceContainer:\n    name = 'services'\n\n",
            "it changes a class attribute of ServiceContainer (line 8)",
            id="a class attribute",
        ),
        pytest.param(
            "class ServiceContainer:\n",
            "class ServiceContainer:\n    def __init__(self):\n        self.cache = {}\n\n",
            "it changes ServiceContainer.__init__ (line 8)",
            id="__init__",
        ),
        pytest.param(
            "class ServiceContainer:\n",
            "@dataclass\nclass ServiceContainer:\n",
            "it changes ServiceContainer's bases and decorators",
            id="the container's decorator",
        ),
        pytest.param(
            "    def verified(self):\n",
            "    @property\n    def verified(self):\n",
            "it changes what defining verified runs on import",
            id="a factory's decorator",
        ),
        pytest.param(
            "    def removal(self):\n",
            "    def removal(self, limit=LIMIT):\n",
            "it changes what defining removal runs on import",
            id="a factory's default",
        ),
        pytest.param(
            "    def removal(self):\n",
            "    @cached\n    def archive(self):\n        return 1\n\n    def removal(self):\n",
            "the new archive runs code on import",
            id="a new factory with a decorator that runs code",
        ),
        pytest.param(
            "    def parser(self):\n",
            "    def docx_parser(self):\n",
            "it removes or renames parser",
            id="a factory renamed",
        ),
        pytest.param(
            "    def verified(self):\n        return RULES\n\n",
            "",
            "it removes or renames verified",
            id="a factory removed",
        ),
        pytest.param(
            "    def verified(self):\n        return RULES\n\n    def bucket(self):\n"
            "        from debate_core.store_adapter import StoreAdapter\n\n        return StoreAdapter()\n\n",
            "    def bucket(self):\n        from debate_core.store_adapter import StoreAdapter\n\n"
            "        return StoreAdapter()\n\n    def verified(self):\n        return RULES\n\n",
            "it moves a part",
            id="two factories swapped",
        ),
        pytest.param(
            "        return RULES\n",
            "        global MOST\n        MOST = 2\n        return RULES\n",
            "verified assigns a module name",
            id="a factory that assigns a module name",
        ),
    ],
)
def test_what_runs_when_the_module_is_imported_is_the_whole_file(
    workspace: Workspace, old: str, new: str, reason: str
) -> None:
    result = described_after(workspace, container_edit(old, new))
    assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read as one file: {reason}" in result.stderr


@pytest.mark.parametrize(
    ("old", "new", "by_part"),
    [("    MOST = 1\n", "    MOST = 2\n", False), ("        return 1\n", "        return 2\n", True)],
    ids=["its class body", "its method's code"],
)
def test_a_class_beside_the_container_runs_its_body_on_import(
    workspace: Workspace, old: str, new: str, by_part: bool
) -> None:
    setup = {
        CONTAINER_FILE: CLI_WORLD[CONTAINER_FILE]
        + "\n\nclass Limits:\n    MOST = 1\n\n    def least(self):\n        return 1\n"
    }
    result = described_after(workspace, container_edit(old, new, setup), setup=setup)
    if by_part:
        assert_selected(result, EVERY_PART | ALWAYS | READS_SOURCE)
    else:
        assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
        assert "is read as one file: it changes what defining Limits runs on import" in result.stderr


def test_a_part_module_code_uses_is_the_whole_file(workspace: Workspace) -> None:
    setup = container_edit("MOST = LIMIT\n", "def _most():\n    return LIMIT\n\n\nMOST = _most()\n")
    change = container_edit("    return LIMIT\n", "    return LIMIT + 1\n", setup)
    result = described_after(workspace, change, setup=setup)
    assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read by part. Parts changed: _most." in result.stderr


def test_a_side_that_does_not_parse_is_the_whole_file(workspace: Workspace) -> None:
    # The side before: the tree the graph is built from parses, so only the diff can fall back.
    broken = container_edit("    def parser(self):\n", "    def parser(self:\n")
    result = described_after(workspace, {CONTAINER_FILE: CLI_WORLD[CONTAINER_FILE]}, setup=broken)
    assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read as one file: one side does not parse." in result.stderr


def test_a_side_after_that_does_not_parse_is_the_whole_file_over_another_tree(workspace: Workspace) -> None:
    workspace.commit(CLI_WORLD, "setup")
    workspace.commit(container_edit("    def parser(self):\n", "    def parser(self:\n"), "described")
    result = workspace.run("--diff", "HEAD", "--graph", "HEAD~1")
    assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read as one file: one side does not parse." in result.stderr


def test_a_changed_part_the_graphs_tree_does_not_have_is_the_whole_file(workspace: Workspace) -> None:
    workspace.commit(CLI_WORLD, "setup")
    workspace.commit(
        container_edit(
            "    def removal(self):\n", "    def archive(self):\n        return 1\n\n    def removal(self):\n"
        ),
        "described",
    )
    result = workspace.run("--diff", "HEAD", "--graph", "HEAD~1")
    assert_selected(result, WHOLE_CONTAINER | ALWAYS | READS_SOURCE)
    assert f"{CONTAINER_FILE} is read as one file: this tree's container has no archive." in result.stderr


def test_whole_container_reads_a_change_to_it_as_the_whole_file(workspace: Workspace) -> None:
    edit = container_edit("        return RULES\n", "        return RULES or None\n")
    assert_selected(
        described_after(workspace, edit, "--whole-container"), WHOLE_CONTAINER | ALWAYS | READS_SOURCE
    )


def test_explain_names_the_changed_part_and_the_part_that_calls_it(workspace: Workspace) -> None:
    result = described_after(
        workspace,
        container_edit("        return StoreAdapter()\n", "        return StoreAdapter() or None\n"),
        "--explain",
    )
    reasons = dict(line.split("  <- ", 1) for line in result.stdout.splitlines())
    assert reasons[RUNS["remove, installed"]] == (
        "imports tests/smoke/installed.py, which runs debate_cli.app "
        f"({CLI}/app.py) for `caselist remove` and `caselist unsuppress`, "
        f"which registers debate_cli.commands.caselist_remove ({CLI}/commands/caselist_remove.py), "
        f"which asks for debate_cli.container's removal ({CLI}/container.py), "
        f"which calls debate_cli.container's bucket ({CLI}/container.py), which changed"
    )


# --------------------------------------------------------------------------------------------
# container.py's imports read by use, and `debate_cli.container.X` strings (v1-e41-t06)
# --------------------------------------------------------------------------------------------

# A second name in each module the container imports at the top, so an import can rebind a name
# without loading anything new.
MORE_NAMES = {
    f"{CORE}/verify_rules.py": "RULES = 1\nSTRICT_RULES = 2\n",
    f"{CORE}/container_limits.py": "LIMIT = 1\nLEAST = 0\n",
}
VERIFIED_PART = VERIFIED_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE
# `bucket`'s tests: `removal` calls it.
BUCKET_PART = REMOVAL_TESTS | EVERY_PART | CANNOT_TELL | ALWAYS | READS_SOURCE
# `parser` is asked for by `files build` and `tub index build`, and by the test that builds it.
PARSER_PART = (
    {BUILDS_THE_PARSER, RUNS["files"], RUNS["files build help"], RUNS["tub index build"]}
    | EVERY_PART
    | CANNOT_TELL
    | ALWAYS
    | READS_SOURCE
)
NO_PART = ALWAYS | READS_SOURCE
WHOLE = WHOLE_CONTAINER | ALWAYS | READS_SOURCE
RULES_IMPORT = "from debate_core.verify_rules import RULES\n"


def edited(text: str, *replacements: tuple[str, str]) -> str:
    for old, new in replacements:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


def container_setup(*replacements: tuple[str, str], files: dict[str, str] | None = None) -> dict[str, str]:
    """`MORE_NAMES`, with the container edited and any other files beside it."""
    return {
        **MORE_NAMES,
        CONTAINER_FILE: edited(CLI_WORLD[CONTAINER_FILE], *replacements),
        **(files or {}),
    }


def described_by_use(workspace: Workspace, setup: dict[str, str], *replacements: tuple[str, str]) -> Result:
    change = {CONTAINER_FILE: edited(setup[CONTAINER_FILE], *replacements)}
    return described_after(workspace, change, setup=setup)


@pytest.mark.parametrize(
    ("replacements", "expected", "rebound"),
    [
        pytest.param(
            [(RULES_IMPORT, "from debate_core.verify_rules import STRICT_RULES as RULES\n")],
            VERIFIED_PART,
            "RULES",
            id="a name bound to another name of the same module",
        ),
        pytest.param(
            [(RULES_IMPORT, "from debate_core.verify_rules import RULES, STRICT_RULES\n")],
            NO_PART,
            "STRICT_RULES",
            id="a name added that no part uses",
        ),
        pytest.param(
            [
                (RULES_IMPORT, "import debate_core.verify_rules\n"),
                ("        return RULES\n", "        return debate_core.verify_rules.RULES\n"),
            ],
            VERIFIED_PART,
            "RULES, debate_core",
            id="import a.b loads a, as from a.b import c does",
        ),
    ],
)
def test_an_import_that_loads_no_new_module_reaches_the_parts_using_the_names_it_rebinds(
    workspace: Workspace, replacements: list[tuple[str, str]], expected: set[str], rebound: str
) -> None:
    # The rules first, so that the import of debate_core.verify_rules is what first loads debate_core.
    setup = container_setup(
        (
            "from debate_core.container_limits import LIMIT\n" + RULES_IMPORT,
            RULES_IMPORT + "from debate_core.container_limits import LIMIT\n",
        )
    )
    result = described_by_use(workspace, setup, *replacements)
    assert_selected(result, expected)
    assert f"Its imports load the same modules and rebind {rebound}," in result.stderr


def test_a_name_removed_that_a_part_still_uses_reaches_that_parts_tests(workspace: Workspace) -> None:
    asks_strict = f"{CLI_TESTS}/test_strict.py"
    setup = container_setup(
        (RULES_IMPORT, "from debate_core.verify_rules import RULES, STRICT_RULES\n"),
        (
            "    def removal(self):\n",
            "    def strict(self):\n        return STRICT_RULES\n\n    def removal(self):\n",
        ),
        files={
            asks_strict: "from debate_cli.container import ServiceContainer\n\n\n"
            "def test_strict():\n    assert ServiceContainer().strict()\n"
        },
    )
    result = described_by_use(
        workspace, setup, ("from debate_core.verify_rules import RULES, STRICT_RULES\n", RULES_IMPORT)
    )
    assert_selected(result, {asks_strict} | EVERY_PART | ALWAYS | READS_SOURCE)


TYPE_CHECKING_IMPORT = "from typing import TYPE_CHECKING\n"
STORE_ADAPTER_IMPORT = "from debate_core.store_adapter import StoreAdapter\n"


@pytest.mark.parametrize(
    ("added", "by_use"),
    [
        (f"\nif TYPE_CHECKING:\n    {STORE_ADAPTER_IMPORT}", True),
        (STORE_ADAPTER_IMPORT, False),
    ],
    ids=["for the type checker only", "at run time"],
)
def test_an_import_for_the_type_checker_loads_nothing(workspace: Workspace, added: str, by_use: bool) -> None:
    # `bucket` imports StoreAdapter itself; nothing at the top loads its module.
    setup = container_setup(
        ("from debate_core.container_limits", f"{TYPE_CHECKING_IMPORT}from debate_core.container_limits")
    )
    result = described_by_use(workspace, setup, (RULES_IMPORT, RULES_IMPORT + added))
    if by_use:
        assert_selected(result, BUCKET_PART)
    else:
        assert_selected(result, WHOLE)
        assert (
            f"{CONTAINER_FILE} is read as one file: it loads debate_core.store_adapter, which its imports "
            "did not load before (line 4)."
        ) in result.stderr


def test_an_import_inside_a_part_is_that_parts(workspace: Workspace) -> None:
    result = described_by_use(
        workspace,
        container_setup(),
        (
            "        from debate_core.parser_adapter import Parser\n",
            "        from debate_core.store_adapter import StoreAdapter as Parser\n",
        ),
    )
    assert_selected(result, PARSER_PART)
    assert f"{CONTAINER_FILE} is read by part. Parts changed: parser." in result.stderr


@pytest.mark.parametrize(
    ("setup_replacements", "replacements", "reason"),
    [
        pytest.param(
            [],
            [(RULES_IMPORT, RULES_IMPORT + "from debate_core import store_adapter\n")],
            "it loads debate_core.store_adapter, which its imports did not load before (line 3)",
            id="a module loaded by from a import b",
        ),
        pytest.param(
            [],
            [(RULES_IMPORT, "from debate_core.container_limits import LIMIT as RULES\n")],
            "it no longer loads debate_core.verify_rules, which its imports loaded (line 2)",
            id="a module no longer loaded",
        ),
        pytest.param(
            [],
            [
                (
                    "from debate_core.container_limits import LIMIT\n" + RULES_IMPORT,
                    RULES_IMPORT + "from debate_core.container_limits import LIMIT\n",
                )
            ],
            "it changes the order in which its imports load modules",
            id="the same modules loaded in another order",
        ),
        pytest.param(
            [],
            [("import LIMIT\n", "import LEAST as LIMIT\n")],
            "it rebinds LIMIT, which code run on import uses",
            id="a name module code uses",
        ),
        pytest.param(
            [("MOST = LIMIT\n", 'MOST = LIMIT\n__all__ = ["RULES"]\n')],
            [(RULES_IMPORT, "from debate_core.verify_rules import STRICT_RULES as RULES\n")],
            "it rebinds RULES, which code run on import uses",
            id="a name __all__ lists",
        ),
        pytest.param(
            [("MOST = LIMIT\n", "MOST = LIMIT\n\n\ndef _rules():\n    return RULES\n")],
            [(RULES_IMPORT, "from debate_core.verify_rules import RULES, STRICT_RULES as _rules\n")],
            "it rebinds _rules, which module code binds too",
            id="a name a function beside the container binds too",
        ),
        pytest.param(
            [("MOST = LIMIT\n", "MOST = LIMIT\n\n\ndef _named(name):\n    return globals()[name]\n")],
            [(RULES_IMPORT, "from debate_core.verify_rules import STRICT_RULES as RULES\n")],
            "it rebinds RULES, and the module reads names by a name it computes",
            id="a module that reads its names by a computed name",
        ),
        pytest.param(
            [("MOST = LIMIT\n", "MOST = LIMIT\n\nfrom debate_core.parser_adapter import Parser\n")],
            [(RULES_IMPORT, "from debate_core.verify_rules import RULES, STRICT_RULES\n")],
            "it changes an import (line 2)",
            id="an import below module code, so imports are module code",
        ),
        pytest.param(
            [],
            [(RULES_IMPORT, "from debate_core.verify_rules import *\n")],
            "it changes an import (line 2)",
            id="a star import, which binds names it does not list",
        ),
    ],
)
def test_an_import_read_by_use_is_still_the_whole_file_when_it_loads_or_runs_something_else(
    workspace: Workspace,
    setup_replacements: list[tuple[str, str]],
    replacements: list[tuple[str, str]],
    reason: str,
) -> None:
    result = described_by_use(workspace, container_setup(*setup_replacements), *replacements)
    assert_selected(result, WHOLE)
    assert f"{CONTAINER_FILE} is read as one file: {reason}" in result.stderr


IMPORTS_RULES = f"{CLI_TESTS}/test_imports_rules.py"
PATCHES_RULES = f"{CLI_TESTS}/test_patches_rules.py"
PATCHES_VERIFIED = f"{CLI_TESTS}/test_patches_verified.py"
NAMERS = {
    # Imports a name the container imports.
    IMPORTS_RULES: "from debate_cli.container import RULES\n\n\ndef test_rules():\n    assert RULES\n",
    # Replaces that name, and a part, by their dotted names: neither imports anything from the CLI.
    PATCHES_RULES: 'def test_rules(monkeypatch):\n    monkeypatch.setattr("debate_cli.container.RULES", 2)\n',
    PATCHES_VERIFIED: (
        "def test_verified(monkeypatch):\n"
        '    monkeypatch.setattr("debate_cli.container.ServiceContainer.verified", lambda self: 2)\n'
    ),
}
REBIND_RULES = (RULES_IMPORT, "from debate_core.verify_rules import STRICT_RULES as RULES\n")


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        pytest.param(
            ("        return RULES\n", "        return RULES or None\n"),
            {PATCHES_VERIFIED} | VERIFIED_PART,
            id="a changed part",
        ),
        pytest.param(
            ("        return StoreAdapter()\n", "        return StoreAdapter() or None\n"),
            BUCKET_PART,
            id="another changed part",
        ),
        pytest.param(
            REBIND_RULES,
            {IMPORTS_RULES, PATCHES_RULES, PATCHES_VERIFIED} | VERIFIED_PART,
            id="a rebound name",
        ),
        pytest.param(("MOST = LIMIT\n", "MOST = LIMIT + 1\n"), set(NAMERS) | WHOLE, id="the whole file"),
    ],
)
def test_a_file_that_names_a_name_of_the_container_is_reached_by_that_name(
    workspace: Workspace, replacement: tuple[str, str], expected: set[str]
) -> None:
    result = described_by_use(workspace, container_setup(files=NAMERS), replacement)
    assert_selected(result, expected)


@pytest.mark.parametrize(
    ("replacement", "expected"),
    [
        pytest.param(
            ("    return kind()\n", "    return kind() or None\n"),
            {f"{CLI_TESTS}/test_patches_store.py"} | BUCKET_PART,
            id="the function it names",
        ),
        pytest.param(
            ("        return RULES\n", "        return RULES or None\n"), VERIFIED_PART, id="another part"
        ),
    ],
)
def test_a_string_naming_a_function_beside_the_container_reaches_that_part(
    workspace: Workspace, replacement: tuple[str, str], expected: set[str]
) -> None:
    setup = container_setup(
        ("        return StoreAdapter()\n", "        return _store(StoreAdapter)\n"),
        files={
            f"{CLI_TESTS}/test_patches_store.py": (
                "def test_store(monkeypatch):\n"
                '    monkeypatch.setattr("debate_cli.container._store", lambda kind: None)\n'
            )
        },
    )
    setup[CONTAINER_FILE] += "\n\ndef _store(kind):\n    return kind()\n"
    assert_selected(described_by_use(workspace, setup, replacement), expected)


def test_explain_names_the_rebound_name_a_part_and_a_file_use(workspace: Workspace) -> None:
    setup = container_setup(files=NAMERS)
    change = {CONTAINER_FILE: edited(setup[CONTAINER_FILE], REBIND_RULES)}
    result = described_after(workspace, change, "--explain", setup=setup)
    reasons = dict(line.split("  <- ", 1) for line in result.stdout.splitlines())
    assert reasons[RUNS["verify, installed"]] == (
        "imports tests/smoke/installed.py, which runs debate_cli.app "
        f"({CLI}/app.py) for `verify`, "
        f"which registers debate_cli.commands.verify ({CLI}/commands/verify.py), "
        f"which asks for debate_cli.container's verified ({CLI}/container.py), "
        "which uses RULES, which an import rebinds"
    )
    assert reasons[IMPORTS_RULES] == (
        f"uses RULES, which an import rebinds, from debate_cli.container ({CLI}/container.py), which changed"
    )
    assert reasons[PATCHES_RULES] == (
        f"names RULES, which an import rebinds, in debate_cli.container ({CLI}/container.py), which changed"
    )


@pytest.mark.parametrize(
    ("change", "whole_container", "expected"),
    [
        pytest.param(
            REBIND_RULES, False, {IMPORTS_RULES, PATCHES_RULES, PATCHES_VERIFIED} | VERIFIED_PART, id="by use"
        ),
        pytest.param(REBIND_RULES, True, set(NAMERS) | WHOLE, id="by use, --whole-container"),
        # A module a part's import brings: the part's tests, and the file replacing that part.
        pytest.param(None, False, {PATCHES_VERIFIED} | VERIFIED_PART, id="through a part"),
        pytest.param(None, True, VERIFIED_PART, id="through a part, --whole-container"),
    ],
)
def test_whole_container_reads_imports_and_container_names_as_before(
    workspace: Workspace, change: tuple[str, str] | None, whole_container: bool, expected: set[str]
) -> None:
    setup = container_setup(files=NAMERS)
    if change is None:
        described = {f"{CORE}/verify_rules.py": MORE_NAMES[f"{CORE}/verify_rules.py"] + "# changed\n"}
    else:
        described = {CONTAINER_FILE: edited(setup[CONTAINER_FILE], change)}
    flags = ("--whole-container",) if whole_container else ()
    assert_selected(described_after(workspace, described, *flags, setup=setup), expected)


# --------------------------------------------------------------------------------------------
# --run
# --------------------------------------------------------------------------------------------


def synthetic_packages_first(workspace: Workspace) -> dict[str, str]:
    """pytest in the workspace must import its packages, not the debate_core installed here. Its `-n auto`
    is one worker: a few small tests need no worker per core of a machine that is running this suite."""
    return {
        "PYTHONPATH": os.pathsep.join(str(path) for path in sorted(workspace.root.glob("packages/*/src"))),
        "PYTEST_XDIST_AUTO_NUM_WORKERS": "1",
    }


def test_run_runs_the_selection_and_exits_with_pytests_status(workspace: Workspace) -> None:
    workspace.commit({"tests/run_target/test_fails.py": "def test_fails():\n    assert False\n"})
    result = workspace.run("--run", env=synthetic_packages_first(workspace))
    assert result.status == 1
    assert "1 failed" in result.stdout
    assert f"Affected set: {len(ALWAYS | READS_SOURCE) + 1} test files, pytest exited 1" in result.stderr


def test_run_runs_nothing_when_the_whole_selection_is_affected(workspace: Workspace) -> None:
    workspace.commit(
        {"tests/run_target/test_fails.py": "def test_fails():\n    assert False\n", "uv.lock": "v\n"}
    )
    result = workspace.run("--run", env=synthetic_packages_first(workspace))
    assert result.status == 0
    assert result.whole
    assert "failed" not in result.stdout


# --------------------------------------------------------------------------------------------
# A session's run is shorter than CI's (v1-e41-t39): what `--run` leaves out, CI still chooses
# --------------------------------------------------------------------------------------------


def ci_chooses(workspace: Workspace) -> set[str]:
    """The test files a pull request into dev would run for the workspace's branch, or every test file."""
    outputs = workspace.root.parent / "ci-outputs.txt"
    event = [
        "--event",
        "pull_request",
        "--base-branch",
        "dev",
        "--base-sha",
        workspace.git("rev-parse", "dev"),
    ]
    subprocess.run(
        [sys.executable, str(CI_SELECTION), *map(str.strip, event), "--outputs", str(outputs)],
        cwd=workspace.root,
        env=workspace.env,
        capture_output=True,
        check=True,
    )
    listing = outputs.read_text(encoding="utf-8")
    chosen = re.search(r"^test_files<<(\S+)\n(.*?)^\1$", listing, re.MULTILINE | re.DOTALL)
    assert chosen is not None, listing
    return set(chosen.group(2).split())


def on_dev(workspace: Workspace, files: dict[str, str]) -> None:
    """Commit files to dev, so that the branch starts with them unchanged."""
    workspace.git("checkout", "-q", "dev")
    workspace.commit(files, "setup")
    workspace.git("checkout", "-q", "-B", "task")


# Apart from the marker's name, so that ci_slow_tests' text check does not take this file for a slow one.
SLOW = "slow"
# Both groups reach debate_core.domain, and every test in them fails, so a run that took one is red.
SLOW_GROUPS = {
    "tests/smoke/test_smoke.py": (
        "import pytest\nfrom debate_core.domain import VALUE\n\n\n"
        "def test_quick():\n    assert not VALUE\n\n\n"
        f"@pytest.mark.{SLOW}\ndef test_slow():\n    assert not VALUE\n"
    ),
    "packages/debate_cli/tests/bucket_mode/test_bucket.py": (
        'import pytest\nfrom debate_core.domain import VALUE\n\n\n@pytest.mark.parametrize("day", [1, 2])\n'
        "def test_quick(day):\n    assert not VALUE\n"
    ),
}


@pytest.mark.parametrize(("flags", "tests_left"), [(["--run"], 3), (["--run", "--slow"], 4)])
def test_a_run_leaves_the_two_slow_groups_to_ci_which_still_chooses_them(
    workspace: Workspace, flags: list[str], tests_left: int
) -> None:
    on_dev(workspace, SLOW_GROUPS)
    smoke = "tests/smoke/test_smoke.py"
    workspace.commit({**changed(f"{CORE}/domain.py"), smoke: SLOW_GROUPS[smoke] + "# changed\n"})

    result = workspace.run(*flags, env=synthetic_packages_first(workspace))

    assert result.status == 0, result.stdout + result.stderr
    assert not SLOW_GROUPS.keys() & result.selected
    assert f"Left to the pull request's CI: 2 test files, {tests_left} tests" in result.stderr
    assert f"run those by name: {smoke}\n" in result.stderr
    assert SLOW_GROUPS.keys() <= ci_chooses(workspace)


def test_both_passes_deal_their_tests_with_worksteal(workspace: Workspace) -> None:
    records_its_dist = (
        "from pathlib import Path\n\n\ndef pytest_configure(config):\n"
        '    if not hasattr(config, "workerinput"):\n'
        '        with (Path(config.rootpath) / "dist.txt").open("a") as file:\n'
        '            file.write(config.getoption("dist") + "\\n")\n'
    )
    slow = f"import pytest\n\n\n@pytest.mark.{SLOW}\ndef test_slow():\n    pass\n"
    workspace.commit({"tests/both/conftest.py": records_its_dist, "tests/both/test_slow.py": slow})

    result = workspace.run("--run", "--slow", env=synthetic_packages_first(workspace))

    assert result.status == 0, result.stdout + result.stderr
    assert (workspace.root / "dist.txt").read_text().split() == ["worksteal", "worksteal"]


def test_the_failures_of_both_passes_reach_the_file_hard_stop_names(
    workspace: Workspace, tmp_path: Path
) -> None:
    fails = "import pytest\n\n\ndef test_quick():\n    assert False\n\n\n"
    fails += f"@pytest.mark.{SLOW}\ndef test_slow():\n    assert False\n"
    workspace.commit({"tests/both/test_fails.py": fails})
    failed = tmp_path / "failed-tests"
    env = synthetic_packages_first(workspace)
    env["PYTHONPATH"] = os.pathsep.join([env["PYTHONPATH"], str(REPO_ROOT / "tests" / "pytest_plugins")])
    env |= {"PYTEST_ADDOPTS": "-p record_failed_tests", "HARD_STOP_FAILED_TESTS": str(failed)}

    result = workspace.run("--run", "--slow", env=env)

    assert result.status == 1, result.stdout + result.stderr
    named = [line for line in failed.read_text(encoding="utf-8").splitlines() if line]
    assert named == [f"tests/both/test_fails.py::{test}" for test in ("test_quick", "test_slow")]


SETTINGS_FILE = f"{CORE}/application/settings.py"
LIMITS_FILE = f"{CORE}/application/limits.py"
SELECTION_FILE = f"{CORE}/application/card_selection.py"
SELECTION_MODULE = "debate_core.application.card_selection"


def settings_world(mention: str) -> dict[str, str]:
    """The root conftest replaces a function of settings.py for every test; settings.py holds `mention`."""
    return {
        "conftest.py": (
            "import pytest\n\nfrom debate_core.application import settings\n\n\n"
            "@pytest.fixture(autouse=True)\ndef no_credentials(monkeypatch):\n"
            '    monkeypatch.setattr(settings, "folder", lambda: None)\n'
        ),
        f"{CORE}/application/__init__.py": "",
        SETTINGS_FILE: (
            "from debate_core.application.limits import MOST\n\n"
            f"HELP = {mention!r}\n\n\ndef folder():\n    return MOST\n"
        ),
        LIMITS_FILE: "MOST = 1\n",
        SELECTION_FILE: "VERSION = 1\n",
        f"{CORE}/startup.py": "from debate_core.application.settings import HELP\n",
        f"{CORE_TESTS}/test_selection.py": f"from {SELECTION_MODULE} import VERSION\n",
        f"{CORE_TESTS}/test_startup.py": "from debate_core.startup import HELP\n",
    }


@pytest.mark.parametrize(
    ("mention", "is_prose"),
    [
        (f"unset is the version the manifest pins with {SELECTION_MODULE}.VERSION, which prod keeps", True),
        (f"enforced by the selector ({SELECTION_MODULE}) for each card", True),
        (SELECTION_MODULE, False),
        (f"python -m {SELECTION_MODULE}", False),
        (f"import json, {SELECTION_MODULE}", False),
    ],
)
def test_a_module_named_in_a_package_modules_prose_is_no_dependency(
    workspace: Workspace, mention: str, is_prose: bool
) -> None:
    on_dev(workspace, settings_world(mention))
    workspace.commit({SELECTION_FILE: "VERSION = 2\n"})

    chosen = ci_chooses(workspace)

    by_import = ALWAYS | READS_SOURCE | {f"{CORE_TESTS}/test_selection.py"}
    assert chosen == by_import if is_prose else chosen > by_import | {f"{CORE_TESTS}/test_domain.py"}


@pytest.mark.parametrize("path", [SETTINGS_FILE, LIMITS_FILE], ids=["settings", "a module it imports"])
def test_a_settings_change_runs_what_reaches_it_another_way_and_ci_runs_every_test(
    workspace: Workspace, path: str
) -> None:
    world = settings_world("the coach's settings")
    on_dev(workspace, world)
    workspace.commit({path: world[path] + "# changed\n"})

    result = workspace.run("--run", env=synthetic_packages_first(workspace))

    assert result.selected & {f"{CORE_TESTS}/test_startup.py", f"{CORE_TESTS}/test_domain.py"} == {
        f"{CORE_TESTS}/test_startup.py"
    }
    every_test = {path for path in workspace.git("ls-files").split() if Path(path).name.startswith("test_")}
    assert ci_chooses(workspace) == every_test
    left = len(every_test - result.selected)
    assert f"Left to the pull request's CI: {left} test files that reach" in result.stderr


def eventually(happened: Callable[[], bool], what: str) -> None:
    deadline = time.monotonic() + 60
    while not happened():
        assert time.monotonic() < deadline, f"after 60 s, still not: {what}"
        time.sleep(0.05)


@pytest.mark.parametrize("holder_is_killed", [False, True])
def test_a_second_worktrees_run_waits_for_the_first_and_its_clock_waits_too(
    workspace: Workspace, tmp_path: Path, holder_is_killed: bool
) -> None:
    second = tmp_path / "second-worktree"
    workspace.git("worktree", "add", "-q", "-b", "second", str(second), "dev")
    started, release, clock = tmp_path / "started", tmp_path / "release", tmp_path / "clock"
    (workspace.root / "tests/test_holds.py").write_text(
        "import time\nfrom pathlib import Path\n\n\ndef test_holds():\n"
        f"    Path({str(started)!r}).touch()\n"
        "    for _ in range(1200):\n"
        f"        if Path({str(release)!r}).exists():\n            return\n        time.sleep(0.05)\n"
    )
    clock.touch()
    env = {**workspace.env, **synthetic_packages_first(workspace)}

    def start(root: Path, log: Path, **more: str) -> subprocess.Popen[bytes]:
        with log.open("wb") as output:
            command = [sys.executable, str(SCRIPT), "--base", "dev", "--run"]
            return subprocess.Popen(
                command, cwd=root, env={**env, **more}, stdout=output, stderr=output, start_new_session=True
            )

    first_log, second_log = tmp_path / "first.log", tmp_path / "second.log"
    runs = [start(workspace.root, first_log)]
    try:
        eventually(started.exists, "the first run's test started")
        runs.append(start(second, second_log, HARD_STOP_CLOCK=str(clock)))
        waiting = f"waiting for the run in {workspace.root.resolve()} (process {runs[0].pid}), since 20"
        eventually(
            lambda: waiting in second_log.read_text() or runs[1].poll() is not None, "the second run waits"
        )
        assert waiting in second_log.read_text()
        assert clock.read_text() == "waiting\n"
        assert "chosen in" not in second_log.read_text(), "it is doing work while it waits"

        if holder_is_killed:
            os.killpg(runs[0].pid, signal.SIGKILL)
        release.touch()

        assert runs[1].wait(timeout=60) == 0, second_log.read_text()
        assert runs[0].wait(timeout=60) == (-signal.SIGKILL if holder_is_killed else 0), first_log.read_text()
        assert clock.read_text() == "waiting\nrunning\n"
    finally:
        release.touch()
        for run in runs:
            if run.poll() is None:
                os.killpg(run.pid, signal.SIGKILL)
                run.wait()


# --------------------------------------------------------------------------------------------
# Wiring: working agreement 10, the kickoff prompt and the task-workflow guide name the command
# --------------------------------------------------------------------------------------------


def test_the_agreement_the_prompt_the_guide_and_claude_md_state_the_rule_and_not_the_interim_one() -> None:
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import task_helper

    process = REPO_ROOT / "docs" / "process"
    agreements = (process / "working-agreements.md").read_text(encoding="utf-8")
    stated = {
        "agreement 10": agreements.split("\n## 10.", 1)[1].split("\n## ", 1)[0],
        "the kickoff prompt": task_helper.PROMPT,
        "the workflow guide": (process / "task-workflow.md").read_text(encoding="utf-8"),
        "CLAUDE.md": (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8"),
    }
    command = "scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow"
    for where, text in stated.items():
        words = " ".join(text.split())
        assert command in words, f"{where} does not give the command"
        assert "tests/smoke" in words and "bucket_mode" in words, f"{where} does not say what CI is left"
        assert "Until `v1-e41-t39` merges" not in words, f"the interim rule is still in {where}"
