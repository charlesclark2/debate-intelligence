# Session report: v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search

| | |
|---|---|
| Task | `v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search` — On a crossed search, the ranking puts the coach's relevant results above the providers' own order |
| Spec | [`plan_specs/v1/e08-research-workflows/t29-the-ranking-beats-provider-order-on-a-crossed-search.yaml`](../../plan_specs/v1/e08-research-workflows/t29-the-ranking-beats-provider-order-on-a-crossed-search.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search` |
| Session status | IN PROGRESS: waiting for the operator's positions block (ac1, step 1) <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This task is proposal first, and no code has changed. **Where it stands:** the positions block for
all three labelled searches is with the operator
([Operator follow-ups](#operator-follow-ups)). When its output is back I will say which features put
rows the coach marked not relevant above relevant ones on the two crossed searches (t14, t16), and
whether t05 behaves differently. Then I will propose a change with an offline replay block, and stop
for the PM's ruling.

The block reads the three saved searches, the three sheets and keys, and the dev store, and writes
nothing. It prints positions, template ids, provider names, feature values and the coach's marks,
and never a title, URL, snippet or label text. The session never opens a sheet or the store.

## Before the positions

What I read: the spec, the epic, `plan_specs/README.md`, v1-e08-t24's report (its positions, replay
and built-ranking blocks), v1-e08-t16's report and the PM's ac3 record, v1-e07-t27's record of the
dev.445 repeat, `docs/data/federated-ranking-labelled-searches.md`, `federated_ranking.py`,
`federated_ranking_features.py`, `config/federated_ranking.yaml`, the search presenter's JSON and
the store's tables.

**The three searches, as far as their records go.**

| Search | Saved file | Build | Ranking it was labelled under | Stored record |
|---|---|---|---|---|
| t05 | `search-policy-nhi.json` | 2026-11-02 | v1-e08-t03's (recency on a 90-day half-life) | gone: the dev store was replaced between 2026-11-02 and 2026-11-08 (t24) |
| t14 | `search-policy-nhi-mechanisms.json` | 2026-11-08 | the same | in the dev store on 2026-11-11 (t24); the block checks it is still there |
| t16 | `search-policy-nhi-crossing-dev445.json` | v1.1.0-dev.445, 2026-11-19 | t24's (recency unknown on a five-year window) and t21's DOI rule | expected in the dev store (the search ran with `DEBATE_ENV=dev`); the block checks |

So t16's labelled order should be today's order, and t05's and t14's are not: today's code gives
t05 0.767 and t14 0.459 (t24's lower bounds), where they were labelled at 0.746 and 0.438. The block
prints both orders and checks every recorded figure.

**What the block prints, per search.**
* The search's queries by template id and window, and each provider's outcome and counts.
* How it rebuilt the search. From a stored record it merges and ranks every provider answer twice
  with today's code: once as today ranks it, once with recency counted (the code t05 and t14 were
  labelled under). Each says how many of the saved ranks and features it reproduces. With no stored
  record it ranks the saved results from their saved features, with recency dropped where t24's
  rule drops it, as t24's replay did.
* **Positions and provenance**, one line per labelled row and per row the coach never saw that is
  in today's top ten:
  * today's rank, the rank the coach saw, the place in provider order, and the raw `provider_order`;
  * the first call that returned it (query number and provider), its providers and source type;
  * its best position in any call of each provider that returned it (`OA4` is fourth in an OpenAlex
    answer);
  * the queries whose calls returned it ("found by"), named when four or fewer;
  * the coach's mark (`y`, `n`, or `unseen`).
* **Features and contributions** for the same rows, today: all seven of each, and the total.
* **What BM25 read** (stored records only): title and snippet word counts, which provider supplied
  the snippet, BM25 of the title alone and of the snippet alone (each scaled over the same results),
  query words in each, and the share of the single best-covered query's words. t24 found the snippet
  carries the score, and only about a third of t14's results have one.
* **nDCG@10** four ways: as labelled, today's code, provider order by place among the saved
  results (the PM's convention), and by raw `provider_order`. Then a check against every recorded
  figure (`REPRODUCED` or `DIFFERS`), and how many unseen rows today's top ten holds.
* **Which features put a not-relevant row above a relevant one.** Over every labelled pair where a
  row marked not relevant ranks above one marked relevant today: per feature, how many pairs it
  favours the not-relevant row, by how much in total, in how many it is the largest lead, and in
  how many removing that feature's contribution alone would flip the pair. Then each feature's mean
  over relevant and not-relevant rows.

**How nDCG@10 is computed** (the PM's convention for t16): binary relevance, DCG over the top ten
with a 1 / log2(position + 1) discount, divided by the ideal ordering of the sheet's relevant rows
capped at ten. Provider order is the place among the saved results sorted by `provider_order`. A
row the coach never saw counts as not relevant, so a figure with unseen rows in its top ten is a
lower bound.

**t05's sheet.** t24 found no t05 sheet on the Desktop and took its labels from the PM's ac6 record
(ranks 1, 9 and 10 relevant, at provider positions 117, 441 and 257). The PM's brief now names
`labels-policy-nhi.csv` and `key-policy-nhi.csv`. If they are there, the block reads them and says
whether they agree with the record; if not, it uses the record as t24 did, after checking those
three positions against the saved file.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-ranking-beats-provider-order-on-a-cr`: Ranking on a crossed search | Not started | Proposal first: no code before the PM's ruling (ac1). |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the operator's positions block has run on the three labelled searches, and the PM has ruled on the proposal before any code | NOT RUN | The positions block is with the operator. |
| ac2: the ruled change holds by tests on fixtures shown failing first, and all three searches' replayed nDCG@10 are recorded beside today's (operator) | NOT RUN | Waits for ac1. |
| Node: `uv run pytest packages/debate_core/tests/application -k ranking` | NOT RUN | Waits for ac1. |

## Files changed

* `docs/session-reports/v1-e08-t29-…md`: this report.

## Deviations from the spec

None.

## Decisions and assumptions

* **The block runs the worktree's own code, read-only.** It uses `.venv/bin/python -I -B` from this
  worktree, which is dev at the task's start, and writes no bytecode. It opens the store with
  SQLite's `immutable=1`, which creates no `-wal` or `-shm` file. It stops if the store has an
  unmerged write-ahead log, if a `debate-research` command is running, or if a `DEBATE_` variable is
  set.
* **Nothing it prints can carry a title.** No title, URL, snippet, publisher or query word is
  printed: a query is named by its template id. The sheet's URLs are compared with the saved
  results' only to count disagreements. On an error it prints the exception's type and line, never
  its message, because a pydantic error quotes the value it refused.
* **Tested on invented data only.** I built a synthetic store and Desktop in the session scratchpad
  with invented words: two stored searches of 6 and 9 queries (one ranked under the recency rule,
  one without it), saved through the presenter's own result and call functions, with item sheets and
  keys, and a saved-only t05 file whose ranks 1, 9 and 10 sit at provider positions 117, 441 and 257.
  The block ran under zsh with `HOME` pointed at that folder, as pasted:
  * each stored search rebuilt all its saved ranks and features under the code it was ranked with
    (97 of 97, 171 of 171), and the other rebuild said how far it differs;
  * its nDCG@10 matched my hand calculation (relevant at 3, 6, 9, 24, 45 and 87: 0.350; provider
    places 4, 5, 7, 8, 20 and 34: 0.444);
  * with no t05 sheet it used the record and checked the three provider positions;
  * a missing saved search stopped it with the Desktop's matching file names, and a non-empty
    `-wal` file stopped it with its reason;
  * nothing under the synthetic `HOME` changed (sizes and modification times compared), and the
    worktree stayed clean.

  The block holds no `#` and no `!` (zsh history expansion), and only ASCII.

## Operator follow-ups

**Operator command: positions of the labelled rows, all three searches** (seconds; no network, no
model, no provider call, writes nothing)

Where: your Mac, any terminal; the block changes into this task's worktree itself. It reads:
* the three saved searches on your Desktop: `search-policy-nhi.json` (t05),
  `search-policy-nhi-mechanisms.json` (t14) and `search-policy-nhi-crossing-dev445.json` (t16);
* their sheets and keys: `labels-policy-nhi.csv` and `key-policy-nhi.csv` if they are there (t05's
  labels otherwise come from the PM's record), `labels-policy-nhi-mechanisms.csv` and
  `key-policy-nhi-mechanisms.csv`, `labels-policy-nhi-crossing-dev445-filled.csv` and
  `key-policy-nhi-crossing-dev445.csv`;
* the dev store `~/.debate-research/dev/debate.sqlite3`.

If a saved search or a t14 or t16 sheet has another name, the block stops and lists the Desktop's
`search-`, `labels-` and `key-policy-nhi` file names. Change the name in the command and paste it
again.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e08-t29-the-ranking-beats-provider-order-on-a-crossed-search
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -f 'debate-research ' > /dev/null; then echo "STOP: a debate-research command is running; let it finish first"; else .venv/bin/python -I -B - "$HOME/.debate-research/dev" "$HOME/Desktop/search-policy-nhi.json" "$HOME/Desktop/labels-policy-nhi.csv" "$HOME/Desktop/key-policy-nhi.csv" "$HOME/Desktop/search-policy-nhi-mechanisms.json" "$HOME/Desktop/labels-policy-nhi-mechanisms.csv" "$HOME/Desktop/key-policy-nhi-mechanisms.csv" "$HOME/Desktop/search-policy-nhi-crossing-dev445.json" "$HOME/Desktop/labels-policy-nhi-crossing-dev445-filled.csv" "$HOME/Desktop/key-policy-nhi-crossing-dev445.csv" <<'EOF'
import csv
import json
import math
import sqlite3
import sys
import traceback
from datetime import datetime
from pathlib import Path

RECORDED = {
    "t05": {"relevant": 3, "rows": 20, "labelled": 0.746, "provider": 0.000, "today": 0.767, "marked": {1: 117, 9: 441, 10: 257}},
    "t14": {"relevant": 6, "rows": 19, "labelled": 0.438, "provider": 0.746, "today": 0.459},
    "t16": {"relevant": 11, "rows": 19, "labelled": 0.568, "provider": 0.679, "today": 0.568},
}
FEATURES = ("bm25", "recency", "source_type", "peer_reviewed", "open_access", "citations", "provider_agreement")
SHORT = ("bm25", "rec", "src", "peer", "oa", "cite", "agree")
PROVIDER_SHORT = {"openalex": "OA", "crossref": "CR", "federal_register": "FR", "govinfo": "GI", "rss": "RS", "semantic_scholar": "SS"}


class Stop(Exception):
    pass


class Unbounded:
    def __init__(self, filters):
        self.source_types = filters.source_types
        self.since = filters.since
        self.until = filters.until
        self.max_results = 10**9


def num(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def ndcg_at_10(positions, relevant_count):
    if relevant_count == 0:
        return None
    dcg = sum(1 / math.log2(p + 1) for p in positions if p is not None and p <= 10)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(relevant_count, 10)))
    return dcg / ideal


def parse_time(text):
    return None if text is None else datetime.fromisoformat(text)


def saved_search(path):
    document = json.loads(path.read_text(encoding="utf-8"))
    if "results" not in document:
        document = document.get("data") or (document.get("error") or {}).get("details") or {}
    if not document.get("results") or not document.get("search_id"):
        raise Stop(f"{path.name} holds no saved search with results")
    return document


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        names = [(name or "").strip().lstrip(chr(0xFEFF)).strip().lower() for name in reader.fieldnames or []]
        reader.fieldnames = names
        return names, list(reader)


def relevance(text):
    word = (text or "").strip().lower()
    if word in ("y", "yes", "1", "true", "x"):
        return True
    if word in ("n", "no", "0", "false"):
        return False
    return None


def labelled_rows(labels_path, key_path, results_by_rank):
    names, rows = read_rows(labels_path)
    if "relevant" not in names:
        raise Stop(f"{labels_path.name} has no relevant column")
    if "rank" in names:
        keyed = {index: (int(row["rank"]), None) for index, row in enumerate(rows)}
        note = "rank column in the sheet"
    elif "item" in names:
        if key_path is None or not key_path.is_file():
            raise Stop(f"{labels_path.name} numbers its rows by item and its key file is missing")
        key_names, key_rows = read_rows(key_path)
        if not {"item", "rank", "provider_order"} <= set(key_names):
            raise Stop(f"{key_path.name} lacks item, rank or provider_order")
        by_item = {row["item"].strip(): (int(row["rank"]), int(row["provider_order"])) for row in key_rows}
        keyed = {}
        for index, row in enumerate(rows):
            item = (row.get("item") or "").strip()
            if item not in by_item:
                raise Stop(f"{labels_path.name}: an item the key does not hold (row {index + 1})")
            keyed[index] = by_item[item]
        note = f"items joined to {key_path.name}"
    else:
        raise Stop(f"{labels_path.name} has neither an item nor a rank column")
    out = []
    url_mismatch = 0
    order_mismatch = 0
    for index, row in enumerate(rows):
        rank, key_order = keyed[index]
        result = results_by_rank.get(rank)
        if result is None:
            raise Stop(f"{labels_path.name}: a row names rank {rank}, which the saved search lacks")
        sheet_url = (row.get("url") or "").strip()
        if sheet_url and sheet_url not in (result.get("url"), result.get("canonical_url")):
            url_mismatch += 1
        if key_order is not None and not key_order == result.get("provider_order"):
            order_mismatch += 1
        out.append((rank, relevance(row.get("relevant"))))
    note += f"; urls differing from the saved result {url_mismatch}; provider_order differing from the key {order_mismatch}"
    return out, note


def check_marked(name, results):
    marked = RECORDED[name].get("marked") or {}
    by_rank = {result["rank"]: result for result in results}
    for rank, order in marked.items():
        if by_rank.get(rank, {}).get("provider_order") is None or not by_rank[rank]["provider_order"] == order:
            raise Stop(f"the saved {name} search is not the one recorded: rank {rank} is not at provider position {order}")
    return marked


def recorded_rows(name, results):
    marked = RECORDED[name].get("marked")
    if not marked:
        raise Stop(f"{name}'s sheet is missing and no record gives its labels")
    check_marked(name, results)
    top = {x["rank"] for x in sorted(results, key=lambda x: x["rank"])[:10]} | {
        x["rank"] for x in sorted(results, key=lambda x: x["provider_order"])[:10]
    }
    rows = [(rank, rank in marked) for rank in sorted(top)]
    return rows, "no sheet: rows rebuilt from the saved search, labels from the PM's record (provider positions checked)"


def candidate_key(candidate):
    return (candidate.provider, candidate.provider_record_id, str(candidate.url), candidate.title)


def order_key(entry):
    published = entry["published"]
    return (-entry["total"], published is None, -published.timestamp() if published is not None else 0.0, entry["url"])


def load_store(data_dir, search_id):
    database = data_dir / "debate.sqlite3"
    wal = data_dir / "debate.sqlite3-wal"
    if not database.is_file():
        return None, None, "no store file"
    if wal.is_file() and wal.stat().st_size > 0:
        raise Stop("the store has an unmerged write-ahead log; close every debate-research and rerun")
    connection = sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)
    try:
        search_row = connection.execute("SELECT document FROM searches WHERE search_id = ?", (search_id,)).fetchone()
        status_rows = connection.execute(
            "SELECT document FROM search_provider_statuses WHERE search_id = ? ORDER BY position", (search_id,)
        ).fetchall()
    finally:
        connection.close()
    if search_row is None or not status_rows:
        return None, None, "the store holds no record of this search"
    return search_row[0], [row[0] for row in status_rows], "stored"


def report(name, data_dir, search_path, labels_path, key_path):
    from debate_core.application.federated_dedupe import merge_candidates
    from debate_core.application.federated_ranking import (
        FEDERATED_RANKING_CONFIG_PATH,
        load_federated_ranking_config,
        rank_merged_candidates,
        recency_counts,
    )
    from debate_core.application.federated_ranking_features import bm25_scores, query_terms, ranking_tokens
    from debate_core.domain import Search, SearchFilters
    from debate_core.domain.discovery import ProviderOutcome, ProviderStatus
    from debate_core.domain.search import SearchExpansion

    saved = saved_search(search_path)
    results = saved["results"]
    results_by_rank = {result["rank"]: result for result in results}
    if labels_path is not None and labels_path.is_file():
        rows, label_note = labelled_rows(labels_path, key_path, results_by_rank)
        if RECORDED[name].get("marked"):
            check_marked(name, results)
            sheet_marked = {rank for rank, relevant in rows if relevant}
            agrees = sheet_marked == set(RECORDED[name]["marked"])
            label_note += f"; sheet {'agrees' if agrees else 'DISAGREES'} with the PM's record of the relevant ranks"
    else:
        rows, label_note = recorded_rows(name, results)
    config = load_federated_ranking_config(FEDERATED_RANKING_CONFIG_PATH)
    weights = {f: config.weights.weight_of(f) for f in FEATURES}

    def url_key(item):
        return item.get("canonical_url") or item.get("url")

    label_by_key = {}
    labelled_rank_by_key = {}
    for rank, relevant in rows:
        label_by_key[url_key(results_by_rank[rank])] = relevant
        labelled_rank_by_key[url_key(results_by_rank[rank])] = rank

    saved_rank_by_key = {url_key(r): r["rank"] for r in results}
    porder_by_key = {url_key(r): r.get("provider_order") for r in results}
    place_by_key = {
        url_key(r): place
        for place, r in enumerate(sorted(results, key=lambda r: (r.get("provider_order") is None, r.get("provider_order") or 0)), start=1)
    }

    calls = saved.get("provider_calls") or []
    query_texts = list(dict.fromkeys(call["query"] for call in calls))
    expansion_json = saved.get("expansion") or {}
    expanded = expansion_json.get("queries") or []
    query_label = {}
    query_days = {}
    for index, text in enumerate(query_texts):
        match = next((q for q in expanded if q.get("query") == text), None)
        if match is None:
            query_label[index] = "typed query" if text == saved.get("query") else "not in the expansion"
            query_days[index] = None
        else:
            query_label[index] = match.get("template_id") or f"model suggestion {expanded.index(match) + 1}"
            query_days[index] = match.get("recency_days")
    first_call = []
    call_bounds = []
    for call in calls:
        count = int(call.get("results") or 0)
        call_bounds.append((len(first_call), len(first_call) + count, call["provider"]))
        first_call.extend([(query_texts.index(call["query"]), call["provider"])] * count)

    search_doc, status_docs, store_note = load_store(data_dir, saved["search_id"])
    union = query_terms(query_texts)
    entries = []
    lines = []
    if search_doc is not None:
        search = Search.model_validate_json(search_doc)
        statuses = [ProviderStatus.model_validate_json(doc) for doc in status_docs]
        stored_texts = list(dict.fromkeys(status.query.query for status in statuses))
        if not stored_texts == query_texts:
            raise Stop(f"{search_path.name}'s provider calls and the store's disagree on the queries")
        candidates = []
        found_by = {}
        best_position = {}
        for status in statuses:
            if status.response is None:
                continue
            query_index = query_texts.index(status.query.query)
            for position, candidate in enumerate(status.response.results, start=1):
                candidates.append(candidate)
                key = candidate_key(candidate)
                found_by.setdefault(key, set()).add(query_index)
                slot = (key, status.provider)
                if slot not in best_position or position < best_position[slot]:
                    best_position[slot] = position
        merged = merge_candidates(candidates)
        answered = len({status.provider for status in statuses if status.outcome is ProviderOutcome.OK})
        rankings = {}
        for label, expansion in (("today", search.expansion), ("recency counted", None)):
            rankings[label] = rank_merged_candidates(
                merged,
                queries=query_texts,
                filters=Unbounded(search.filters),
                answered_providers=answered,
                now=search.created_at,
                config=config,
                expansion=expansion,
            )
        for label, ranked in rankings.items():
            by_key = {}
            for entry in ranked:
                by_key.setdefault(entry.candidate.canonical_url or entry.candidate.url, entry)
            same_rank = sum(1 for r in results if by_key.get(url_key(r)) is not None and by_key[url_key(r)].rank == r["rank"])
            same_features = 0
            for r in results:
                e = by_key.get(url_key(r))
                if e is None:
                    continue
                same_features += all(
                    (e.features[f] is None and r["features"].get(f) is None)
                    or (e.features[f] is not None and r["features"].get(f) is not None and abs(e.features[f] - r["features"][f]) < 1e-9)
                    for f in FEATURES
                )
            lines.append(f"rebuild, {label}: same rank for {same_rank} of {len(results)} saved results, same features for {same_features}")
        kept_titles = [ranking_tokens(e.candidate.title) for e in rankings["today"]]
        kept_snippets = [ranking_tokens(e.candidate.snippet or "") for e in rankings["today"]]
        title_raw = bm25_scores(kept_titles, union, k1=config.bm25.k1, b=config.bm25.b)
        snippet_raw = bm25_scores(kept_snippets, union, k1=config.bm25.k1, b=config.bm25.b)
        title_best = max(title_raw, default=0.0) or 1.0
        snippet_best = max(snippet_raw, default=0.0) or 1.0
        per_query_terms = [set(query_terms([text])) for text in query_texts]
        for index, entry in enumerate(rankings["today"]):
            c = entry.candidate
            hit = sorted(set().union(*[found_by.get(candidate_key(m), set()) for m in c.members]))
            positions = {}
            for m in c.members:
                p = best_position.get((candidate_key(m), m.provider))
                if p is not None and (m.provider not in positions or p < positions[m.provider]):
                    positions[m.provider] = p
            tokens = set(kept_titles[index]) | set(kept_snippets[index])
            coverage = [len(terms & tokens) / len(terms) if terms else 0.0 for terms in per_query_terms]
            best_q = max(range(len(coverage)), key=lambda i: coverage[i]) if coverage else None
            entries.append(
                {
                    "key": c.canonical_url or c.url,
                    "url": c.canonical_url or c.url,
                    "rank": entry.rank,
                    "features": dict(entry.features),
                    "contributions": dict(entry.contributions),
                    "total": entry.total_score,
                    "published": c.published_at,
                    "providers": list(c.providers),
                    "source_type": c.source_type.value,
                    "found_by": hit,
                    "positions": positions,
                    "title_words": len(kept_titles[index]),
                    "snippet_words": len(kept_snippets[index]),
                    "snippet_from": c.field_sources.get("snippet", "-"),
                    "title_bm25": title_raw[index] / title_best,
                    "snippet_bm25": snippet_raw[index] / snippet_best,
                    "title_terms": sum(1 for t in union if t in set(kept_titles[index])),
                    "snippet_terms": sum(1 for t in union if t in set(kept_snippets[index])),
                    "best_cover": (best_q, coverage[best_q]) if best_q is not None else None,
                    "full_queries": sum(1 for x in coverage if x >= 1.0),
                }
            )
        universe = f"every merged result of the stored search ({len(entries)}); candidates {len(candidates)}; answered providers {answered}"
        created = f"{search.created_at:%Y-%m-%d %H:%M}"
    else:
        expansion = SearchExpansion.model_validate(expansion_json) if expansion_json else None
        filters = SearchFilters.model_validate(saved.get("filters") or {})
        counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)
        lines.append(f"rebuild: not possible ({store_note}); today's features are the saved ones, recency {'kept' if counts else 'unknown (v1-e08-t24)'}")
        for r in results:
            features = dict(r.get("features") or {})
            if not counts:
                features["recency"] = None
            contributions = {f: weights[f] * features[f] if features.get(f) is not None else 0.0 for f in FEATURES}
            positions = {}
            porder = r.get("provider_order")
            if porder is not None:
                for start, end, provider in call_bounds:
                    if start < porder <= end:
                        positions[provider] = porder - start
                        break
            entries.append(
                {
                    "key": url_key(r),
                    "url": url_key(r) or "",
                    "rank": None,
                    "features": features,
                    "contributions": contributions,
                    "total": sum(contributions.values()),
                    "published": parse_time(r.get("published_at")),
                    "providers": list(r.get("providers") or []),
                    "source_type": r.get("source_type", "-"),
                    "found_by": None,
                    "positions": positions,
                }
            )
        entries.sort(key=order_key)
        for rank, entry in enumerate(entries, start=1):
            entry["rank"] = rank
        universe = f"the {len(results)} saved results ({store_note})"
        created = "not in the store"

    print(f"=== {name}: {search_path.name} ===")
    print(f"search {saved['search_id']} created {created} status {saved.get('status')}")
    if expansion_json:
        print(
            f"expansion taxonomy {expansion_json.get('taxonomy_version')} argument {expansion_json.get('argument')}"
            f" need {expansion_json.get('need')} topic {expansion_json.get('topic_id')} queries {len(expanded)}"
        )
    for index in range(len(query_texts)):
        print(f"  q{index + 1}: {query_label[index]} window {query_days[index] if query_days[index] is not None else 'any'}")
    print("providers", [(p.get("provider"), p.get("outcome"), p.get("queries"), p.get("failed"), p.get("results")) for p in saved.get("providers") or []])
    print(f"universe: {universe}; distinct query terms {len(union)}")
    for line in lines:
        print(line)
    print(f"labels: {len(rows)} rows ({label_note})")

    today_rank_by_key = {e["key"]: e["rank"] for e in entries}
    shown = [e for e in entries if e["key"] in label_by_key or e["rank"] <= 10]
    shown.sort(key=lambda e: e["rank"])

    def mark(e):
        if e["key"] not in label_by_key:
            return "unseen"
        value = label_by_key[e["key"]]
        return "y" if value else ("n" if value is False else "?")

    print("-- positions and provenance (one row per labelled row, plus unseen rows in today's top ten) --")
    print("today labelled pplace porder first       providers      type        in-call positions        found by (query numbers)  mark")
    for e in shown:
        labelled = labelled_rank_by_key.get(e["key"])
        porder = porder_by_key.get(e["key"])
        first = "-"
        if porder is not None and 0 < porder <= len(first_call):
            q, provider = first_call[porder - 1]
            first = f"q{q + 1}/{PROVIDER_SHORT.get(provider, provider)}"
        found = e["found_by"]
        if found is None:
            found_text = "not stored"
        else:
            found_text = f"{len(found)}/{len(query_texts)}"
            if 0 < len(found) <= 4:
                found_text += ": " + ",".join(f"q{i + 1}" for i in found)
        providers = "+".join(PROVIDER_SHORT.get(p, p) for p in e["providers"])
        positions = " ".join(f"{PROVIDER_SHORT.get(p, p)}{n}" for p, n in sorted(e["positions"].items()))
        print(
            f"{e['rank']:>5} {labelled if labelled is not None else '-':>8} {place_by_key.get(e['key'], '-'):>6}"
            f" {porder if porder is not None else '-':>6} {first:<11} {providers:<14} {e['source_type']:<11} {positions:<24} {found_text:<25} {mark(e)}"
        )
    print("-- today's features and contributions --")
    print("today " + " ".join(f"{s:>6}" for s in SHORT) + " | " + " ".join(f"c.{s:>5}" for s in SHORT) + " |  total  mark")
    for e in shown:
        print(
            f"{e['rank']:>5} "
            + " ".join(f"{num(e['features'].get(f)):>6}" for f in FEATURES)
            + " | "
            + " ".join(f"{num(e['contributions'].get(f)):>7}" for f in FEATURES)
            + f" | {e['total']:6.3f}  {mark(e)}"
        )
    if search_doc is not None:
        print("-- what BM25 read (title and snippet scored apart over the same results, each scaled to its best) --")
        print("today title_words snippet_words snippet_from  title_bm25 snippet_bm25 terms_in_title terms_in_snippet best_query_cover full_queries  mark")
        for e in shown:
            best = e["best_cover"]
            best_text = "-" if best is None else f"q{best[0] + 1} {best[1]:.2f}"
            print(
                f"{e['rank']:>5} {e['title_words']:>11} {e['snippet_words']:>13} {e['snippet_from']:<13} {e['title_bm25']:10.3f} {e['snippet_bm25']:12.3f}"
                f" {e['title_terms']:>9}/{len(union):<4} {e['snippet_terms']:>11}/{len(union):<4} {best_text:<16} {e['full_queries']:>12}  {mark(e)}"
            )
        with_snippet = sum(1 for e in entries if e["snippet_words"] > 0)
        print(f"results with a snippet: {with_snippet} of {len(entries)}; in today's top ten: {sum(1 for e in entries[:10] if e['snippet_words'] > 0)}")

    relevant_keys = [k for k, v in label_by_key.items() if v]
    count = len(relevant_keys)
    unanswered = sum(1 for v in label_by_key.values() if v is None)
    labelled_positions = [labelled_rank_by_key[k] for k in relevant_keys]
    today_positions = [today_rank_by_key.get(k) for k in relevant_keys]
    place_positions = [place_by_key.get(k) for k in relevant_keys]
    raw_positions = [porder_by_key.get(k) for k in relevant_keys]
    scores = {
        "as labelled": (ndcg_at_10(labelled_positions, count), labelled_positions),
        "today's code": (ndcg_at_10(today_positions, count), today_positions),
        "provider order (place among saved results)": (ndcg_at_10(place_positions, count), place_positions),
        "provider order (raw provider_order)": (ndcg_at_10(raw_positions, count), raw_positions),
    }
    print(f"relevant {count} of {len(rows)} rows, unanswered {unanswered}")
    for label, (score, positions) in scores.items():
        top = sum(1 for p in positions if p is not None and p <= 10)
        shown_positions = ",".join(str(p) for p in sorted(p for p in positions if p is not None))
        print(f"nDCG@10 {label}: {num(score)} (relevant in top ten {top}; relevant at {shown_positions})")
    unseen_top = sum(1 for e in entries[:10] if e["key"] not in label_by_key)
    print(f"unseen rows in today's top ten: {unseen_top} (counted not relevant, so today's figure is a lower bound when above 0)")
    record = RECORDED[name]
    agrees = (
        count == record["relevant"]
        and len(rows) == record["rows"]
        and scores["as labelled"][0] is not None
        and abs(scores["as labelled"][0] - record["labelled"]) < 0.0005
        and abs(scores["provider order (place among saved results)"][0] - record["provider"]) < 0.0005
    )
    today_agrees = scores["today's code"][0] is not None and abs(scores["today's code"][0] - record["today"]) < 0.0005
    print(
        f"recorded {record['relevant']} of {record['rows']}, {record['labelled']:.3f} as labelled against {record['provider']:.3f}:"
        f" {'REPRODUCED' if agrees else 'DIFFERS'}; today's code recorded {record['today']:.3f}: {'REPRODUCED' if today_agrees else 'DIFFERS'}"
    )

    print("-- which features put a labelled not-relevant row above a relevant one, today --")
    pairs = []
    by_key = {e["key"]: e for e in entries}
    for rk in relevant_keys:
        r = by_key.get(rk)
        if r is None:
            continue
        for nk, v in label_by_key.items():
            if v is not False:
                continue
            n = by_key.get(nk)
            if n is not None and n["rank"] < r["rank"]:
                pairs.append((n, r))
    print(f"pairs (not relevant above relevant): {len(pairs)}")
    print("feature  favours_the_not_relevant  sum_of_its_lead  decisive  removing_it_alone_flips")
    for f, s in zip(FEATURES, SHORT):
        favours = 0
        lead = 0.0
        decisive = 0
        flips = 0
        for n, r in pairs:
            diff = n["contributions"][f] - r["contributions"][f]
            if diff > 1e-12:
                favours += 1
                lead += diff
            diffs = {g: n["contributions"][g] - r["contributions"][g] for g in FEATURES}
            if max(diffs, key=lambda g: diffs[g]) == f and diffs[f] > 1e-12:
                decisive += 1
            if n["total"] - diff < r["total"]:
                flips += 1
        print(f"{s:<8} {favours:>24} {lead:>16.3f} {decisive:>9} {flips:>23}")
    unseen_above = sum(
        1 for rk in relevant_keys if by_key.get(rk) is not None for e in entries[: by_key[rk]["rank"] - 1] if e["key"] not in label_by_key
    )
    print(f"unseen rows above a relevant row (summed over relevant rows): {unseen_above}")
    print("-- mean feature value, labelled relevant against labelled not relevant, today --")
    for f, s in zip(FEATURES, SHORT):
        groups = []
        for want in (True, False):
            values = [by_key[k]["features"].get(f) for k, v in label_by_key.items() if v is want and k in by_key]
            known = [x for x in values if x is not None]
            groups.append(f"{num(sum(known) / len(known)) if known else '-'} (known {len(known)} of {len(values)})")
        print(f"{s:<6} relevant {groups[0]:<22} not relevant {groups[1]}")
    print()


def main():
    data_dir = Path(sys.argv[1]).expanduser()
    names = ("t05", "t14", "t16")
    paths = sys.argv[2:]
    if not len(paths) == 9:
        raise Stop("expected three paths per search")
    needed = [Path(p) for i, p in enumerate(paths) if i % 3 == 0 or (i % 3 == 1 and i > 2)]
    missing = [p.name for p in needed if not p.is_file()]
    if missing:
        desktop = Path(paths[0]).parent
        found = sorted(
            entry.name
            for entry in desktop.iterdir()
            if entry.name.startswith(("search-policy-nhi", "labels-policy-nhi", "key-policy-nhi"))
        )
        raise Stop(f"missing {missing}; on that folder: {found}")
    for index, name in enumerate(names):
        search_path, labels_path, key_path = (Path(p) for p in paths[index * 3 : index * 3 + 3])
        report(name, data_dir, search_path, labels_path, key_path if key_path.is_file() else None)


try:
    main()
except Stop as stop:
    print("STOP:", stop)
    sys.exit(1)
except Exception as failure:
    frames = traceback.extract_tb(failure.__traceback__)
    own = [frame for frame in frames if frame.filename == "<stdin>"]
    where = own[-1] if own else frames[-1]
    print("FAILED:", type(failure).__name__, "at block line", where.lineno, "in", where.name)
    sys.exit(2)
EOF
fi
```

**What success looks like:** three sections, `=== t05`, `=== t14` and `=== t16`. In each:
* `labels:` with 20, 19 and 19 rows, and `urls differing from the saved result 0` for a sheet;
* for t14 and t16, two `rebuild` lines; one of them should read the same rank for every saved
  result (t14: `recency counted`, t16: `today`). For t05, `rebuild: not possible`, which is expected;
* the tables, the four `nDCG@10` lines, and a `recorded … REPRODUCED` line.

A `DIFFERS`, a `STOP:` or a `FAILED:` line is still worth pasting back exactly as printed. **Paste
back everything the block prints.** It holds positions, counts, feature values, template ids,
provider names and search ids, and no title, URL, snippet, publisher or label text.

## Follow-up work

None yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
