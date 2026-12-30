<!-- docs-index: How many of a find's calls Crossref and Semantic Scholar fail, on five saved finds before v1-e43-t12 and five after it, with the command that counts them -->
# How often Crossref and Semantic Scholar fail in a find

A find asks each source four queries, so five finds make 20 calls to each. This page counts how those calls
ended, before and after `v1-e43-t12`. It has counts only: no sentence, link, title or query of a find.

`v1-e43-t12` changed four things for these two sources:
- Crossref is asked one query at a time, and a second only when the first has had no answer for 2 seconds.
- Semantic Scholar is asked one query every 2 seconds.
- A query answered 429 is asked once more, last.
- A query may be sent for as long as its answer could still come within the search's 15 seconds.

## The counts

| How the call ended | Crossref before | Crossref after | Semantic Scholar before | Semantic Scholar after |
|---|---|---|---|---|
| Answered on the first try | 8 | | 8 | |
| Answered on the second try, after a 429 | not possible | | not possible | |
| Answered 429 | 6 | | 6 | |
| Held after a 429, never sent | 3 | | 6 | |
| No answer in time | 2 | | 0 | |
| Never sent, its turn came too late | 1 | | 0 | |
| Breaker open, or another error | 0 | | 0 | |
| **Failed, of 20** | **12** | | **12** | |

The five finds before ran from December 14 to 23, 2026 (Chicago). The first two ran without `v1-e08-t32`'s change
and the last three with it.

The five finds after: not run yet. Their build: not recorded yet.

## The mark

The PM set it on 2026-12-29, before the five finds after were run.

- **Crossref:** at most 2 of 20 calls answered with a 429. Calls with no answer in time are counted apart.
- **Semantic Scholar:** at most 8 of 20 calls failed.
- A call never sent counts as failed.
- A miss is recorded as a miss. Nothing is tuned after it without a new ruling.

The finds are five ordinary ones the coach wants anyway, at different hours. None uses a sentence of
`v1-e43-t01`'s.

## Counting the five finds after

Install the build that has `v1-e43-t12`, and note its version and the time. After the five finds, put that time
in the first line, in Chicago time, and run the block. It opens the dev store read-only, takes the first five
searches made since then that asked both sources two or more queries, and prints counts. It takes about a second.
A long `search --argument` counts as such a search too, so run none until the five finds are done.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
SINCE="2027-01-04T18:00"
debate-research --version
python3 -I - "$SINCE" <<'PY'
import json, pathlib, sqlite3, sys
from collections import Counter
from datetime import datetime, timezone

since = datetime.fromisoformat(sys.argv[1]).astimezone()
store = pathlib.Path.home() / ".debate-research/dev/debate.sqlite3"
database = sqlite3.connect(f"file:{store}?mode=ro", uri=True)
SOURCES = ("crossref", "semantic_scholar")
REFUSED = "HTTP 429"


def local(made):
    moment = datetime.fromisoformat(made)
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone()


def kind(call):
    answer = call["response"] or {}
    said = call["error"] or answer.get("error") or ""
    if call["outcome"] == "ok" and answer.get("partial"):
        return "never sent" if "not asked" in said else "other"
    if call["outcome"] == "ok":
        again = any(REFUSED in note for note in answer.get("notes", ()))
        return "answered on the second try" if again else "answered on the first try"
    if call["outcome"] == "rate_limited":
        return "answered 429" if REFUSED in said else "held"
    return {"timeout": "no answer in time"}.get(call["outcome"], "breaker or other error")


totals = {source: Counter() for source in SOURCES}
finds = 0
for search, made in database.execute("select search_id, created_at from searches order by created_at"):
    if finds == 5 or local(made) < since:
        continue
    rows = database.execute("select document from search_provider_statuses where search_id = ?", (search,))
    calls = [call for (document,) in rows if (call := json.loads(document))["provider"] in SOURCES]
    asked = Counter(call["provider"] for call in calls)
    if any(asked[source] < 2 for source in SOURCES):
        continue
    finds += 1
    for source in SOURCES:
        kinds = Counter(kind(call) for call in calls if call["provider"] == source)
        totals[source] += kinds
        print(f"find {finds}, {local(made):%b %d %H:%M}, {source}: {dict(kinds)}")
print(f"finds counted: {finds}")
for source, kinds in totals.items():
    good = kinds["answered on the first try"] + kinds["answered on the second try"]
    refused = kinds["answered 429"] + kinds["answered on the second try"]
    print(f"{source}: {dict(kinds)}")
    print(f"{source}: failed {kinds.total() - good} of {kinds.total()}, queries that met a 429: {refused}")
PY
```

It worked when it says `finds counted: 5` and each source's last line says `of 20`. For the Crossref mark, read
"queries that met a 429", which counts a query answered on its second try too. A second try that then got no answer
in time shows only as "no answer in time".
