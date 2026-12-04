"""`debate-research search` on the build under test, offline (v1-e08-t05, working agreement 5).

The recorded tier cannot reach a provider: the network guard refuses, and logs, every connection, and
a check fails on any attempt even when the command carried on. So the end-to-end check names a provider
the `dev` profile does not enable, or one it cannot configure on this machine (GovInfo, with no
api.data.gov key in the run's environment). The build then does everything a search does but call a
provider: it loads the dev profile's providers (since v1-e07-t13 OpenAlex, Crossref, the feeds over the
bundled `config/feeds/`, the Federal Register and GovInfo, and since v1-e07-t20 Semantic Scholar, which
has no key in the run's environment either), expands the query with the bundled
`config/argument_taxonomy.yaml`, loads the bundled ranking table, fans out to nothing, stores the
search, and reports the provider it could not ask. A build whose
profile enables a provider it has no adapter for stops earlier, with a configuration error, which is
why the check reads the error code and not only the exit code.
"""

from __future__ import annotations

import json

from tests.smoke.installed_build import REPO_ROOT, InstalledCli

from debate_cli.exit_codes import ExitCode


def test_search_is_installed_with_its_options_and_exit_codes(installed_cli: InstalledCli) -> None:
    run = installed_cli.run("search", "--help", env={"COLUMNS": "200"})

    assert run.exit_code == 0, run.output
    for line in (
        "0  complete",
        "2  usage error",
        "3  no provider answered",
        "6  partial",
        "7  every provider answered, and nothing matched",
        "8  auto-cut short",
        "9  budget exceeded",
        "--argument",
        "--need",
        "--agenda",
        "--expand-llm",
        "--providers",
        "--auto-cut",
        "--card-format",
        "--concurrency",
        "--max-cost",
    ):
        assert line in run.stdout


def test_an_installed_build_carries_the_taxonomy_ranking_table_and_feed_lists_it_searches_with(
    installed_cli: InstalledCli,
) -> None:
    """Every feed list this checkout commits, beside the taxonomy, the table and the prompt (v1-e08-t09)."""
    feed_lists = sorted(
        f"config/feeds/{path.name}" for path in (REPO_ROOT / "config" / "feeds").glob("*.yaml")
    )
    assert "config/feeds/politics.yaml" in feed_lists
    names = [
        "config/argument_taxonomy.yaml",
        "config/federated_ranking.yaml",
        *feed_lists,
        "prompts/search/expand.md",
    ]
    probe = (
        "import json, sys\n"
        "from debate_cli.build_info import bundled_config_root\n"
        "root = bundled_config_root()\n"
        "names = sys.argv[1:]\n"
        "print(json.dumps(None if root is None else {name: (root / name).is_file() for name in names}))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, *names])

    assert run.exit_code == 0, run.output
    bundled = json.loads(run.stdout)
    if installed_cli.build.installed:
        assert bundled == dict.fromkeys(names, True)
    else:
        assert bundled is None, "the checkout's console script is not stamped: it reads the checkout's copy"


def test_search_runs_offline_and_names_the_provider_it_could_not_ask(installed_cli: InstalledCli) -> None:
    """Since v1-e07-t20 the dev profile enables Semantic Scholar, and the run's environment has no key for
    it, so the reason is the missing key with its cure, not "not enabled in settings"."""
    run = installed_cli.run(
        "--json",
        "search",
        "health insurance",
        "--argument",
        "politics-da",
        "--need",
        "link",
        "--providers",
        "semantic_scholar",
    )

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert (error["code"], error["exit_code"]) == ("NO_PROVIDER_ENABLED", 1)
    details = error["details"]
    assert isinstance(details, dict)
    assert details["results"] == []
    assert details["narrowing"] == []
    semantic_scholar = (
        "no Semantic Scholar key (DEBATE_PROVIDERS__SEMANTIC_SCHOLAR_API_KEY); request one through the "
        "form on Semantic Scholar's API page, semanticscholar.org/product/api"
    )
    assert [(entry["provider"], entry["outcome"], entry["reasons"]) for entry in details["providers"]] == [
        ("semantic_scholar", "not configured", [semantic_scholar])
    ]
    expansion = details["expansion"]
    assert (expansion["argument"], expansion["need"], expansion["model_requested"]) == (
        "politics-da",
        "link",
        False,
    )
    assert expansion.get("generic_links") is True


def test_an_agenda_item_pairs_the_politics_links_with_the_bundled_nhi_template(
    installed_cli: InstalledCli,
) -> None:
    """v1-e08-t23: the bundled taxonomy's NHI preset pairs `--agenda` with the plan's mechanisms right
    after the seven reviewed link queries, 42 in all, and the search is not generic."""
    run = installed_cli.run(
        "--json",
        "search",
        "national health insurance",
        "--argument",
        "politics-da",
        "--need",
        "link",
        "--topic",
        "policy-2026-27-nhi",
        "--agenda",
        "H.R. 1234",
        "--providers",
        "semantic_scholar",
    )

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert (error["code"], error["exit_code"]) == ("NO_PROVIDER_ENABLED", 1)
    details = error["details"]
    assert isinstance(details, dict)
    expansion = details["expansion"]
    assert isinstance(expansion, dict)
    queries = expansion["queries"]
    assert isinstance(queries, list)
    assert len(queries) == 42
    assert [query["template_id"] for query in queries[7:12]] == [
        f"politics-da/link/policy-2026-27-nhi-agenda-1/{subject}"
        for subject in (
            "resolution",
            "single-payer-aff",
            "medicare-for-all-aff",
            "public-option-aff",
            "aca-reform-aff",
        )
    ]
    assert queries[8]["query"] == "single payer costs political capital H.R. 1234 United States"
    assert "generic_links" not in expansion


def test_an_unknown_argument_exits_2_listing_the_arguments(installed_cli: InstalledCli) -> None:
    run = installed_cli.run(
        "search", "health insurance", "--argument", "nonsense-da", "--need", "link", env={"COLUMNS": "200"}
    )

    assert run.exit_code == ExitCode.USAGE_ERROR, run.output
    assert "politics-da" in run.stderr


def test_a_need_outside_the_arguments_family_exits_2_listing_its_needs(installed_cli: InstalledCli) -> None:
    """v1-e08-t08: a framework's needs are framework-good and answers; it has no uniqueness."""
    run = installed_cli.run(
        "search", "health insurance", "--argument", "util", "--need", "uniqueness", env={"COLUMNS": "200"}
    )

    assert run.exit_code == ExitCode.USAGE_ERROR, run.output
    assert "framework-good" in run.stderr
    assert "internal-link" not in run.stderr


def test_a_topic_alone_names_the_government_provider_it_could_not_ask(installed_cli: InstalledCli) -> None:
    """v1-e07-t07: `--topic` stands alone. Since v1-e07-t13 the dev profile enables both government
    providers, so the reason is GovInfo's missing key, not "not enabled in settings": the build's own
    profile enables it. The Federal Register takes no key, so asking it would leave the machine, and this
    offline tier does not. Since v1-e07-t23 the reason, named with --providers, carries its cure, and the
    message names GovInfo's state instead of "none of govinfo is enabled"."""
    run = installed_cli.run(
        "--json",
        "search",
        "health insurance",
        "--topic",
        "policy-2026-27-nhi",
        "--providers",
        "govinfo",
    )

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert (error["code"], error["exit_code"]) == ("NO_PROVIDER_ENABLED", 1)
    details = error["details"]
    assert isinstance(details, dict)
    govinfo = (
        "no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY); "
        "get a free key at api.data.gov/signup to ask GovInfo"
    )
    assert [(entry["provider"], entry["outcome"], entry["reasons"]) for entry in details["providers"]] == [
        ("govinfo", "not configured", [govinfo]),
    ]
    assert error["message"] == f"no provider was asked:\n  govinfo: not configured: {govinfo}"
    assert "expansion" not in details or details["expansion"] is None


def test_an_unknown_topic_exits_2_listing_the_topics(installed_cli: InstalledCli) -> None:
    run = installed_cli.run(
        "search", "health insurance", "--topic", "policy-2025-26-nhi", env={"COLUMNS": "200"}
    )

    assert run.exit_code == ExitCode.USAGE_ERROR, run.output
    assert "policy-2026-27-nhi" in run.stderr


KEYWORDS_BODY = (
    REPO_ROOT
    / "packages"
    / "debate_core"
    / "tests"
    / "fixtures"
    / "discovery"
    / "openalex"
    / "works_keywords.body.json"
)


def test_the_build_suggests_narrower_searches_from_a_pages_keywords(installed_cli: InstalledCli) -> None:
    """v1-e08-t15: the build's own adapter, rules and presenter, over the hand-written keywords body.

    No provider can answer offline, so the build's interpreter maps the body's works as the adapter
    does, ranks them in the body's order and prints each suggested command. By hand from the body: the
    five keywords two or more works share, by count, then name; the apostrophe closed and reopened."""
    probe = (
        "import json, sys\n"
        "from debate_cli.presenters.search_narrowing import SearchCommandLine\n"
        "from debate_core.application.federated_dedupe import merge_group\n"
        "from debate_core.application.federated_ranking import RankedCandidate\n"
        "from debate_core.application.federated_ranking_features import FEATURE_NAMES\n"
        "from debate_core.application.search_narrowing import narrowing_suggestions\n"
        "from debate_core.integrations.discovery.openalex import candidate_from_work\n"
        "works = json.load(open(sys.argv[1], encoding='utf-8'))['results']\n"
        "page = [\n"
        "    RankedCandidate(\n"
        "        candidate=merge_group([candidate_from_work(work)]), rank=rank, total_score=0.0,\n"
        "        lexical_score=None, features=dict.fromkeys(FEATURE_NAMES),\n"
        "        contributions=dict.fromkeys(FEATURE_NAMES, 0.0), explanation='-',\n"
        "    )\n"
        "    for rank, work in enumerate(works, start=1)\n"
        "]\n"
        "suggestions = narrowing_suggestions('de-extinction', page)\n"
        "print(json.dumps([SearchCommandLine().for_query(item.query) for item in suggestions]))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(KEYWORDS_BODY)])

    assert run.exit_code == 0, run.output
    assert json.loads(run.stdout) == [
        "debate-research search 'de-extinction conservation ethics'",
        "debate-research search 'de-extinction animal welfare'",
        "debate-research search 'de-extinction nature'\\''s value'",
        "debate-research search 'de-extinction biodiversity conservation'",
        "debate-research search 'de-extinction genetic rescue'",
    ]


def test_the_build_narrows_a_saved_search_within_its_file_asking_no_provider(
    installed_cli: InstalledCli,
) -> None:
    """v1-e08-t27: `search --within` on a saved file written by hand in `--save`'s shape. `welfare` is in
    no title: ranks 1 and 3 carry the subject `animal welfare`, rank 2 does not. The recorded tier's
    network guard fails the check on any connection, so a build that asked a provider fails here."""

    def result(rank: int, title: str, *subjects: str) -> dict[str, object]:
        saved: dict[str, object] = {"rank": rank, "title": title, "publication": None, "published_at": None}
        if subjects:
            saved["subjects"] = [
                {"name": name, "scheme": "openalex_keyword", "id": None} for name in subjects
            ]
        return saved

    saved_file = installed_cli.workdir / "search-saved.json"
    saved_file.write_text(
        json.dumps(
            {
                "search_id": "01KAZ0000000000000000000T7",
                "query": "de-extinction",
                "status": "COMPLETE",
                "results": [
                    result(1, "An invented ledger of costs", "animal welfare"),
                    result(2, "A placeholder essay", "conservation ethics"),
                    result(3, "An invented field report", "animal welfare", "genetic rescue"),
                ],
                "providers": [{"provider": "openalex", "outcome": "ok"}],
            }
        ),
        encoding="utf-8",
    )

    run = installed_cli.run("--json", "search", "--within", str(saved_file), "welfare")
    missing = installed_cli.run("--json", "search", "--within", str(saved_file) + ".missing", "welfare")

    assert run.exit_code == 0, run.output
    data = run.envelope()["data"]
    assert isinstance(data, dict)
    assert [item["rank"] for item in data["results"]] == [1, 3]
    assert (data["providers"], data["provider_calls"]) == ([], [])
    assert (data["within"]["kept"], data["within"]["of"], data["within"]["matched_on"]) == (
        2,
        3,
        ["title", "subjects"],
    )
    assert missing.exit_code == ExitCode.USAGE_ERROR, missing.output
