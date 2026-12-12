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


JOINED_BODY = KEYWORDS_BODY.with_name("works_joined.body.json")


def test_the_builds_footer_counts_a_batching_providers_distinct_works(installed_cli: InstalledCli) -> None:
    """v1-e08-t19: the build's OpenAlex mapping, its count and its search presenter, over the hand-written
    joined body. No provider can answer offline, so the build's interpreter gives each of the body's three
    queries the works its README attributes to it (W1, W2 and W4; W2 and W4; W3 and W4), as one call
    asked together, and prints the footer and the JSON's providers. By hand: seven records, four works."""
    probe = (
        "import json, sys\n"
        "from datetime import UTC, datetime\n"
        "from debate_cli.presenters.search_presenter import footer_lines, search_payload\n"
        "from debate_core.application.federated_search_types import SearchOutcome\n"
        "from debate_core.domain import Search, SearchStatus\n"
        "from debate_core.domain.discovery import (\n"
        "    ProviderOutcome, ProviderQuery, ProviderResponse, ProviderStatus)\n"
        "from debate_core.integrations.discovery.openalex import candidate_from_work\n"
        "now = datetime(2026, 12, 12, tzinfo=UTC)\n"
        "body = json.load(open(sys.argv[1], encoding='utf-8'))\n"
        "w1, w2, w3, w4 = [candidate_from_work(work) for work in body['results']]\n"
        "answers = {'carbon tax revenue': (w1, w2, w4), 'carbon tax unpopular voters': (w2, w4),\n"
        "    'border adjustment': (w3, w4)}\n"
        "statuses = tuple(\n"
        "    ProviderStatus(provider='openalex', query=ProviderQuery(query=query),\n"
        "        outcome=ProviderOutcome.OK, elapsed_ms=1.0,\n"
        "        response=ProviderResponse(provider='openalex', results=found, elapsed_ms=1.0))\n"
        "    for query, found in answers.items()\n"
        ")\n"
        "search = Search(query='carbon tax revenue', status=SearchStatus.COMPLETE,\n"
        "    created_at=now, updated_at=now)\n"
        "outcome = SearchOutcome(search=search, provider_statuses=statuses, candidates=(), results=(),\n"
        "    provider_health=(), asked_together=frozenset({'openalex'}))\n"
        "payload = search_payload(outcome)\n"
        "print(json.dumps({'footer': footer_lines(outcome), 'providers': payload['providers'],\n"
        "    'calls': [call['results'] for call in payload['provider_calls']]}))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(JOINED_BODY)])

    assert run.exit_code == 0, run.output
    printed = json.loads(run.stdout)
    assert printed["footer"] == ["Providers: COMPLETE", "  openalex: ok, 4 results from 3 queries"]
    assert [(entry["provider"], entry["queries"], entry["results"]) for entry in printed["providers"]] == [
        ("openalex", 3, 4)
    ]
    assert printed["calls"] == [3, 2, 2]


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


CROSSREF_BODY = (
    REPO_ROOT
    / "packages"
    / "debate_core"
    / "tests"
    / "fixtures"
    / "discovery"
    / "crossref"
    / "works_query.body.json"
)

RESULT_KEYS = {
    "rank",
    "provider_order",
    "score",
    "lexical_score",
    "features",
    "contributions",
    "explanation",
    "title",
    "url",
    "canonical_url",
    "publication",
    "authors",
    "published_at",
    "date_precision",
    "source_type",
    "open_access",
    "open_access_url",
    "citation_count",
    "identifiers",
    "providers",
    "provider_record_ids",
    "matched_on",
    "field_sources",
    "article_id",
    "access_status",
}
"""Every key of a result in `search --json` with no subjects, by hand: v1-e08-t27's, and since v1-e08-t12
`date_precision`."""


def test_the_builds_search_json_names_each_dates_precision(installed_cli: InstalledCli) -> None:
    """v1-e08-t12: the build's own Crossref mapping and search presenter, over the hand-written works
    body and one undated work. No provider can answer offline, so the build's interpreter maps the body as
    the adapter does and prints the results as `search --json` writes them. By hand from the body: a
    year-only date is the year's first instant and reads `year`, a month-only one `month`, a whole day
    `day`, and an undated work null; the untitled item is dropped."""
    probe = (
        "import json, sys\n"
        "from datetime import UTC, datetime\n"
        "from debate_cli.presenters.search_presenter import search_payload\n"
        "from debate_core.application.federated_dedupe import merge_group\n"
        "from debate_core.application.federated_ranking import RankedCandidate\n"
        "from debate_core.application.federated_ranking_features import FEATURE_NAMES\n"
        "from debate_core.application.federated_search_types import SearchOutcome\n"
        "from debate_core.domain import Search, SearchStatus\n"
        "from debate_core.domain.discovery import CandidateResult\n"
        "from debate_core.integrations.discovery.crossref import candidate_from_item\n"
        "now = datetime(2026, 12, 3, tzinfo=UTC)\n"
        "items = json.load(open(sys.argv[1], encoding='utf-8'))['message']['items']\n"
        "found = [candidate_from_item(item, now=now) for item in items]\n"
        "found = [candidate for candidate in found if candidate is not None]\n"
        "found.append(CandidateResult(provider='crossref', provider_record_id='10.5555/undated',\n"
        "    title='An undated placeholder', url='https://doi.org/10.5555/undated'))\n"
        "ranked = tuple(\n"
        "    RankedCandidate(\n"
        "        candidate=merge_group([candidate]), rank=rank, total_score=0.0,\n"
        "        lexical_score=None, features=dict.fromkeys(FEATURE_NAMES),\n"
        "        contributions=dict.fromkeys(FEATURE_NAMES, 0.0), explanation='-',\n"
        "    )\n"
        "    for rank, candidate in enumerate(found, start=1)\n"
        ")\n"
        "search = Search(query='carbon capture subsidies', status=SearchStatus.COMPLETE,\n"
        "    created_at=now, updated_at=now)\n"
        "outcome = SearchOutcome(search=search, provider_statuses=(), candidates=tuple(found), results=(),\n"
        "    provider_health=(), ranked_candidates=ranked)\n"
        "print(json.dumps(search_payload(outcome)['results']))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(CROSSREF_BODY)])

    assert run.exit_code == 0, run.output
    results = json.loads(run.stdout)
    assert [
        (item["title"], item["published_at"], item.get("date_precision", "<no key>")) for item in results
    ] == [
        ("Pricing carbon capture under production subsidies", "2022-05-17T00:00:00+00:00", "day"),
        ("Subsidy design for capture plants", "2021-01-01T00:00:00+00:00", "year"),
        ("Who pays for stored carbon?", "2023-03-01T00:00:00+00:00", "month"),
        ("Capture subsidies and the cost of storage: a working paper", "2024-01-09T00:00:00+00:00", "day"),
        ("Auctioning capture credits", "2020-11-02T00:00:00+00:00", "day"),
        ("An undated placeholder", None, None),
    ]
    for item in results:
        assert set(item) == RESULT_KEYS, item["title"]


def test_the_builds_search_shows_the_fetched_article_a_results_doi_names(installed_cli: InstalledCli) -> None:
    """v1-e07-t29: the build's own Crossref mapping, Article matching over its SQLite adapter, and its
    search presenter, over the hand-written works body. No provider can answer offline, so the build's
    interpreter stores, in a scratch data directory, an Article an earlier `fetch` read at the publisher's
    page (the first work's DOI, ACCESSIBLE, one publisher snapshot), maps the body as the adapter does,
    matches the results and prints the table's Access column and the JSON's Article fields. By hand from
    the body: the first work, at its doi.org URL, names the fetched Article and reads ACCESSIBLE; the four
    others are registered, UNKNOWN; nothing is stored under the first work's doi.org URL."""
    probe = (
        "import asyncio, json, sys, tempfile\n"
        "from datetime import UTC, datetime\n"
        "from pathlib import Path\n"
        "from debate_cli.presenters.search_presenter import results_table, search_payload\n"
        "from debate_core.application.federated_dedupe import merge_group\n"
        "from debate_core.application.federated_ranking import RankedCandidate\n"
        "from debate_core.application.federated_ranking_features import FEATURE_NAMES\n"
        "from debate_core.application.federated_search_articles import ArticleMatchingStage\n"
        "from debate_core.application.federated_search_types import (\n"
        "    SearchOutcome, SearchRequest, SearchState)\n"
        "from debate_core.domain import AccessStatus, Article, ArticleIdentifiers, Search, SearchStatus\n"
        "from debate_core.integrations.discovery.crossref import candidate_from_item\n"
        "from debate_core.integrations.local import SqliteArticleRepository, SqliteDatabase\n"
        "from debate_core.testing.builders import build_source_snapshot\n"
        "from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator\n"
        "now = datetime(2026, 12, 3, tzinfo=UTC)\n"
        "publisher = 'https://publisher.example.org/articles/2022.0417'\n"
        "fetched = Article(article_id='01JSEEDEDART00000000000029', canonical_url=publisher,\n"
        "    title='An earlier fetch', access_status=AccessStatus.ACCESSIBLE,\n"
        "    identifiers=ArticleIdentifiers(doi='10.5555/invented.2022.0417'),\n"
        "    created_at=now, updated_at=now)\n"
        "items = json.load(open(sys.argv[1], encoding='utf-8'))['message']['items']\n"
        "found = [candidate_from_item(item, now=now) for item in items]\n"
        "ranked = tuple(\n"
        "    RankedCandidate(\n"
        "        candidate=merge_group([candidate]), rank=rank, total_score=0.0,\n"
        "        lexical_score=None, features=dict.fromkeys(FEATURE_NAMES),\n"
        "        contributions=dict.fromkeys(FEATURE_NAMES, 0.0), explanation='-',\n"
        "    )\n"
        "    for rank, candidate in enumerate((c for c in found if c is not None), start=1)\n"
        ")\n"
        "async def main(data_dir):\n"
        "    with SqliteDatabase.open(data_dir) as database:\n"
        "        articles = SqliteArticleRepository(database)\n"
        "        await articles.save(fetched)\n"
        "        await articles.save_snapshot(build_source_snapshot(article_id=fetched.article_id,\n"
        "            owner_id=None, organization_id=None, canonical_url=publisher, retrieved_at=now))\n"
        "        stage = ArticleMatchingStage(\n"
        "            articles, clock=FixedClock(now), ids=SequentialIdGenerator('ART'))\n"
        "        state = SearchState.start(\n"
        "            '01JSEARCH00000000000000029', SearchRequest(query='carbon capture'))\n"
        "        done = await stage.run(state.evolve(ranked_candidates=ranked))\n"
        "        doi_url = await articles.find_by_canonical_url('https://doi.org/10.5555/invented.2022.0417')\n"
        "    search = Search(query='carbon capture', status=SearchStatus.COMPLETE,\n"
        "        created_at=now, updated_at=now)\n"
        "    outcome = SearchOutcome(search=search, provider_statuses=(), candidates=(),\n"
        "        results=done.results,\n"
        "        provider_health=(), ranked_candidates=ranked, articles=done.articles)\n"
        "    table = results_table(outcome)\n"
        "    access = table.columns.index('Access')\n"
        "    print(json.dumps({\n"
        "        'table': [[row[1], row[access]] for row in table.rows],\n"
        "        'json': [[item['url'], item['article_id'], item['access_status']]\n"
        "            for item in search_payload(outcome)['results']],\n"
        "        'stored_under_doi_url': doi_url is not None,\n"
        "    }))\n"
        "with tempfile.TemporaryDirectory() as scratch:\n"
        "    asyncio.run(main(Path(scratch)))\n"
    )

    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(CROSSREF_BODY)])

    assert run.exit_code == 0, run.output
    printed = json.loads(run.stdout)
    assert printed["table"] == [
        ["Pricing carbon capture under production subsidies", "ACCESSIBLE"],
        ["Subsidy design for capture plants", "UNKNOWN"],
        ["Who pays for stored carbon?", "UNKNOWN"],
        ["Capture subsidies and the cost of storage: a working paper", "UNKNOWN"],
        ["Auctioning capture credits", "UNKNOWN"],
    ]
    first, *others = printed["json"]
    assert first == ["https://doi.org/10.5555/invented.2022.0417", "01JSEEDEDART00000000000029", "ACCESSIBLE"]
    assert [status for _, _, status in others] == ["UNKNOWN"] * 4
    assert len({article_id for _, article_id, _ in printed["json"]}) == 5
    assert printed["stored_under_doi_url"] is False


def test_the_build_shows_a_saved_year_only_date_as_the_year_within_its_file(
    installed_cli: InstalledCli,
) -> None:
    """v1-e08-t12: `search --within` on a hand-written saved file whose one result is dated to its year
    alone. The table shows `2021`, never `2021-01-01`, and the JSON passes `date_precision` through."""
    saved_file = installed_cli.workdir / "search-saved-year.json"
    saved_file.write_text(
        json.dumps(
            {
                "search_id": "01KAZ0000000000000000000T7",
                "query": "carbon capture",
                "status": "COMPLETE",
                "results": [
                    {
                        "rank": 1,
                        "title": "Subsidy design for capture plants",
                        "publication": None,
                        "published_at": "2021-01-01T00:00:00+00:00",
                        "date_precision": "year",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    table = installed_cli.run("search", "--within", str(saved_file), "subsidy", env={"COLUMNS": "200"})
    as_json = installed_cli.run("--json", "search", "--within", str(saved_file), "subsidy")

    assert table.exit_code == as_json.exit_code == 0, table.output + as_json.output
    [row] = [line for line in table.stdout.splitlines() if "Subsidy design" in line]
    assert "2021" in row
    assert "2021-01" not in table.stdout
    data = as_json.envelope()["data"]
    assert isinstance(data, dict)
    [item] = data["results"]
    assert (item["published_at"], item.get("date_precision", "<no key>")) == (
        "2021-01-01T00:00:00+00:00",
        "year",
    )


def test_crs_refresh_is_installed_and_without_a_key_names_the_setting(installed_cli: InstalledCli) -> None:
    """v1-e07-t12: the build carries `crs refresh`, the command that fills the CRS catalog. With no
    api.data.gov key in the run's environment it stops before asking Congress.gov anything, and the
    message names the setting."""
    run = installed_cli.run("--json", "crs", "refresh")

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert error["message"] == "crs: no api.data.gov key (DEBATE_PROVIDERS__API_DATA_GOV_KEY)"


def test_crs_on_the_military_ai_topic_before_the_catalog_is_filled_names_the_refresh(
    installed_cli: InstalledCli,
) -> None:
    """v1-e07-t12: the build's `config/feeds/military-ai.yaml` lists CRS. With CRS enabled and a key,
    but no catalog in the scratch data directory, CRS is not configured, its reason names the refresh,
    and nothing leaves the machine (the network guard fails the check on any attempt)."""
    run = installed_cli.run(
        "--json",
        "search",
        "autonomous weapon",
        "--topic",
        "ld-2027-jan-feb-military-ai",
        "--providers",
        "crs",
        env={"DEBATE_PROVIDERS__ENABLED": '["crs"]', "DEBATE_PROVIDERS__API_DATA_GOV_KEY": "smoke-key"},
    )

    assert run.exit_code == ExitCode.DOMAIN_FAILURE, run.output
    error = run.envelope()["error"]
    assert isinstance(error, dict)
    assert error["code"] == "NO_PROVIDER_ENABLED"
    details = error["details"]
    assert isinstance(details, dict)
    [crs] = details["providers"]
    assert (crs["provider"], crs["outcome"]) == ("crs", "not configured")
    assert any("run `debate-research crs refresh` once" in reason for reason in crs["reasons"])


def test_the_dev_build_enables_google_news_and_its_military_ai_topic_turns_it_on(
    installed_cli: InstalledCli,
) -> None:
    """v1-e07-t09, the PM's scope amendment of 2026-12-12, for the Blake Tournament: the dev profile enables
    Google News last, `doctor --providers` lists it as needing no key, and of the feed lists the build
    searches with, the military AI topic's alone turns it on. Nothing is asked of Google here: the network
    guard would fail the check."""
    shown = installed_cli.run("--json", "config", "show")
    doctor = installed_cli.run("--json", "doctor", "--providers")

    assert shown.exit_code == 0, shown.output
    assert doctor.exit_code == 0, doctor.output
    shown_data = shown.envelope()["data"]
    doctor_data = doctor.envelope()["data"]
    assert isinstance(shown_data, dict)
    assert isinstance(doctor_data, dict)
    assert shown_data["settings"]["providers.enabled"][-1] == "google_news"
    [google_news] = [row for row in doctor_data["providers"]["enabled"] if row["provider"] == "google_news"]
    assert (google_news["label"], google_news["summary"]) == ("Google News", "no key needed")
    probe = (
        "import json, sys\n"
        "from pathlib import Path\n"
        "from debate_cli.build_info import bundled_config_root\n"
        "from debate_core.integrations.discovery.feed_config import load_feed_directory\n"
        "root = bundled_config_root() or Path(sys.argv[1])\n"
        "topics = load_feed_directory(root / 'config' / 'feeds')\n"
        "print(json.dumps({topic.topic: topic.google_news.enabled for topic in topics}))\n"
    )
    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(REPO_ROOT)])
    assert run.exit_code == 0, run.output
    turned_on = {topic for topic, enabled in json.loads(run.stdout).items() if enabled}
    assert turned_on == {"military-ai"}


def test_feeds_seed_is_installed_and_refuses_an_unknown_topic_before_any_request(
    installed_cli: InstalledCli,
) -> None:
    """v1-e07-t28: the build carries `feeds seed`, the one-time seed of the feed history. A topic no bundled
    feed file names exits 2 listing the topics, before robots.txt or any feed is asked for (the network
    guard would fail the check on any attempt)."""
    run = installed_cli.run("--json", "feeds", "seed", "--topic", "no-such-topic")

    assert run.exit_code == ExitCode.USAGE_ERROR, run.output
    assert "no feed topic is named 'no-such-topic'" in run.output
    assert "military-ai" in run.output


def test_the_build_pages_only_the_wordpress_military_ai_feeds_when_seeding(
    installed_cli: InstalledCli,
) -> None:
    """v1-e07-t28: of the feed lists the build carries, only twelve military AI feeds name a paging
    parameter (`paged`), so `feeds seed` reads older pages of those feeds alone."""
    probe = (
        "import json, sys\n"
        "from pathlib import Path\n"
        "from debate_cli.build_info import bundled_config_root\n"
        "from debate_core.integrations.discovery.feed_config import load_feed_directory\n"
        "root = bundled_config_root() or Path(sys.argv[1])\n"
        "topics = load_feed_directory(root / 'config' / 'feeds')\n"
        "print(json.dumps(sorted([topic.topic, feed.url, feed.paging_parameter]\n"
        "    for topic in topics for feed in topic.feeds if feed.paging_parameter)))\n"
    )
    run = installed_cli.run_program([str(installed_cli.build.interpreter), "-c", probe, str(REPO_ROOT)])
    assert run.exit_code == 0, run.output
    assert json.loads(run.stdout) == [
        ["military-ai", "https://arstechnica.com/ai/feed/", "paged"],
        ["military-ai", "https://breakingdefense.com/feed/", "paged"],
        ["military-ai", "https://cset.georgetown.edu/feed/", "paged"],
        ["military-ai", "https://defensescoop.com/feed/", "paged"],
        ["military-ai", "https://thedefensepost.com/feed/", "paged"],
        ["military-ai", "https://theintercept.com/feed/", "paged"],
        ["military-ai", "https://warontherocks.com/feed/", "paged"],
        ["military-ai", "https://www.atlanticcouncil.org/feed/", "paged"],
        ["military-ai", "https://www.defensenews.com/feed/", "paged"],
        ["military-ai", "https://www.defensenews.com/unmanned/feed/", "paged"],
        ["military-ai", "https://www.justsecurity.org/feed/", "paged"],
        ["military-ai", "https://www.technologyreview.com/feed/", "paged"],
    ]
