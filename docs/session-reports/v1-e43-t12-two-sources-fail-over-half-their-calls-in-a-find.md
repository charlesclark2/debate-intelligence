# Session report: v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find

| | |
|---|---|
| Task | `v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find` — Why Semantic Scholar and Crossref fail over half their calls in a find is found and stopped |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t12-two-sources-fail-over-half-their-calls-in-a-find.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t12-two-sources-fail-over-half-their-calls-in-a-find.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find` |
| Session status | PARTIAL: built and tested. The five finds afterwards (ac5) are the operator's <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The PM ruled GO with changes on 2026-12-29, and the ruling is built. The Goal stays `InProgress`, because ac5 needs five
finds from the operator after the build is installed.

**What changed, for Crossref and Semantic Scholar only:**
- **Crossref** gets one query at a time. With a contact address, a second goes out only after 2 seconds without an answer.
- **Semantic Scholar** gets one query every 2 seconds instead of every 1.1.
- **A query answered 429** is asked once more, last in line, after the wait is over.
- **A query may be sent for longer:** until its answer could no longer come within the search's 15 seconds.
- **v1-e08-t32's defect is fixed.** An older request's answer no longer cancels the count of 429s.
- **A saved 429 now says what was going on,** and the cut worker logs one line of counts for each search.

**What it does on the test clock:** on a slow night like the check's, Crossref answers about 3.7 of a find's 4 queries,
up from 2.0. On a fast night it answers all 4, and its part of the search ends about a second later than before.

**What stays open:** why Semantic Scholar refuses us. Its new pace rests on few requests, and only the five finds will
show whether it helps.

**For the PM to look at first:** long searches now send some sources fewer queries
([the cost](#what-it-costs-a-long-search)), and two sentences in `domain/` are out of date
([deviations](#deviations-from-the-spec)).

## The free check of 2026-12-29

The operator ran the check of [part 7](#7-the-free-check) before the ruling.

| Source | How the request was sent | Sent | Answered 429 |
|---|---|---|---|
| Crossref | Alone | 10 | 0 |
| Crossref | With one other open | 2 | 0 |
| Crossref | With two others open | 2 | 2 |
| Semantic Scholar | In rounds at 1.1 seconds | 3 | 2 |
| Semantic Scholar | In rounds at 2 seconds | 6 | 2 |

- **Crossref** stated 3 a second and 3 at once throughout, and still refused a third open request. Twelve answers took
  4.7 to 7.4 seconds. This supports the cause in [part 3](#3-the-cause): too many requests open at once.
- **Semantic Scholar's cause is open.** All four refusals had the message for callers without a key, and one of them was
  a round's first request. The operator checks the key separately, and nothing here was changed for it. The 2 seconds
  rest on nine requests in the check and fourteen in the saved finds.

## What a four-query find now sends, and when

Seconds into the search, on the test clock. "Before" is this branch's code before the build. The web cut asks Crossref
without a contact address, and doesn't ask Semantic Scholar.

| What happens | Crossref in a find | Crossref in a web cut | Semantic Scholar in a find |
|---|---|---|---|
| Every answer takes 0.6 s | 0, 0.6, 1.2, 1.8. All 4, ends 2.4 (before: 1.6) | 0, 1, 2, 3. All 4, ends 3.6 (the same) | 0, 2, 4, 6. All 4, ends 6.6 (before: 3.9) |
| Every answer takes 6 s | 0, 2, 6, 8. All 4, ends 14.0 (before: 3 if none was refused, ends 6.7) | 0, 6. 2 answered, ends 12.0 (before: 1, ends 6.0) | 0, 6. 2 answered, ends 12.0 (before: 1, ends 6.0) |
| The 1st is refused and told to wait 2 s | 0, 2.2, 2.7, 3.2, and the 1st again at 3.7. All 4 | 0, 2.2, 3.2, 4.2, and again at 5.2. All 4 | 0, 2.2, 4.2, 6.2, and again at 8.2. All 4 |
| Two refused in a row | 2 requests, then none | 2 requests, then none | 2 requests, then none |
| It never answers | 0, 2, 10, 12. Ends 15.0 (before: 10.7) | 0, 10. Ends 15.0 (before: 10.0) | 0, 10. Ends 15.0 (before: 10.0) |

In the third row a 429 takes 0.2 seconds and an answer 0.5.

**My figures for changes A and B.** I ran 400 four-query searches. On the slow night, answers are spread evenly over
the check's 4.7 to 7.4 seconds. Crossref refuses a third open request, as the check saw.

| Case | Answers of 4, before | Answers of 4, now | Search ends (median), before | Now |
|---|---|---|---|---|
| Find, slow night | 2.0 | **3.7** | 6.7 s | 14.5 s, at worst 15.0 |
| Find, fast night (0.4 to 0.8 s) | 3.3 | **4.0** | 1.5 s | 2.4 s |
| Web cut, slow night | 1.1 | **2.0** | 6.3 s | 12.3 s |

- **The PM's 3.9 is my 3.7.** I didn't have the check's twelve real times, so I spread the answers evenly. All four came
  back in 66% of the searches.
- **A fast night isn't quite unchanged.** One at a time costs a find about a second.
- **A web cut on a slow night waits about 6 seconds longer,** not 5. No limit of it moved.

### What it costs a long search

A `search` that asks 42 queries now sends some sources fewer:

| Source | Answers in 0.6 s: before, now | Answers in 1.5 s: before, now |
|---|---|---|
| Crossref with a contact address | 28, 24 | 18, **9** |
| Crossref without one | 9, 14 | 6, 9 |
| Semantic Scholar | 9, 7 | 6, 7 |

The "before" numbers assume that Crossref refuses nothing, and the check shows that it does refuse a third open request.

## What was built

- **The pace** ([pace.py](../../packages/debate_core/src/debate_core/integrations/discovery/pace.py)). A source can hold
  its second request back until the open one has been silent for a time. Crossref uses 2 seconds and never has three
  open. It stays at one for good once an answer states a limit of one, and without a contact address.
- **The second try**
  ([resilience.py](../../packages/debate_core/src/debate_core/integrations/discovery/resilience.py)). A source has to
  opt in, and only these two do. If the wait ends too late, the query isn't queued again and its 429 stands.
- **The count of 429s** (the same file). An answer to a request sent before a 429 doesn't clear the count. A 429 to a
  request already open then isn't a second one in a row, and can only lengthen the wait. After two in a row, nothing more
  is sent in that search.
- **The cutoff** ([crossref.py](../../packages/debate_core/src/debate_core/integrations/discovery/crossref.py),
  [semantic_scholar.py](../../packages/debate_core/src/debate_core/integrations/discovery/semantic_scholar.py)). It is the
  search's 15 seconds less the reserve. The reserve itself is worked out as before.
- **The saved error** ([http_failures.py](../../packages/debate_core/src/debate_core/integrations/discovery/http_failures.py)).
  For example: `crossref: HTTP 429 (1 other request open, 2.0 s after the last one was sent, stated limits of 3 a second
  and 3 at once)`. Semantic Scholar's also says whether it was the message for callers without a key.
- **The cut worker's line** ([runner.py](../../packages/debate_core/src/debate_core/application/cut_jobs/runner.py)). For
  example: `cut job <id>: the search's calls: openalex 2 answered; crossref 1 answered, 1 rate_limited`.
- **The documents.** The four docstrings are corrected, and crossref.py has the lookup of 2026-12-29 and the forum link.
  [docs/data/find-source-failures.md](../data/find-source-failures.md) has the counts before, an empty column for after,
  the mark and the operator's block. The credentials guide and the CLI's README gave the old pace and are corrected.

## The proposal, as ruled on

This is the proposal of `bc1df47`. The PM answered its questions on 2026-12-29 and changed answer 2 (2 seconds, not 3)
and the cutoff. "Today" and "today's code" below mean the code before the build, and its part 7 has been run.

### 1. The failed calls

Each cell gives the query's place in line, and the seconds into the search when its call ended.

| Find | Crossref | Semantic Scholar |
|---|---|---|
| 1 | 3rd: 429 at 0.8. 4th: held at 1.0 | 2nd: 429 at 1.2. 3rd and 4th: held at 2.2 |
| 2 | 3rd: 429 at 1.1. 4th: held at 1.1 | 2nd: 429 at 1.2. 3rd and 4th: held at 2.2 |
| 3 | 1st: no answer in 10 s. 3rd: 429 at 0.9. 4th: 429 at 3.5 | 1st: 429 at 0.2. 2nd: 429 at 3.3. 3rd and 4th: held at 4.2 |
| 4 | 2nd and 3rd: 429 at 1.1. 4th: held at 1.3 | 3rd: 429 at 2.3 |
| 5 | 1st: no answer in 10 s. 4th: never sent, given up at 6.7 | 3rd: 429 at 2.4 |

| Kind | Crossref | Semantic Scholar |
|---|---|---|
| Answered 429 | 6 | 6 |
| Held after a 429, not sent | 3 | 6 |
| No answer in 10 seconds | 2 | 0 |
| Never sent, its turn came too late | 1 | 0 |
| Breaker open, or another error | 0 | 0 |
| **Failed, of 20** | **12** | **12** |

**How the record tells them apart.** Each call is saved with an outcome, its time and an error text.
- A 429 and a held call are both `rate_limited`. The text is `HTTP 429` for one and `holding off as the provider asked`
  for the other.
- A timeout and an open breaker have outcomes of their own.
- A call never sent is `ok`, marked partial, with `not asked` in its text. v1-e43-t01 counted outcomes, so it found 11.

**What it can't tell:**
- why a source answered 429: too fast, too many at once, or busy;
- whether Semantic Scholar recognised our key;
- when a request was sent. I work that out from the pace and the end times;
- which build ran.

No 429 named a wait of its own (`Retry-After`), so every hold was ours, 2 to 3 seconds after a first 429.

### 2. Before or after v1-e08-t32

No version is saved with a find. The behaviour shows it, because v1-e08-t32 made a queued query wait out a first hold.

| Find | When, in Chicago | v1-e08-t32 in the build? | How I know |
|---|---|---|---|
| 1 | Dec 14, 8:58 PM | No | It ran two days before the merge |
| 2 | Dec 17, 6:00 PM | No, though it ran 20 hours after the merge | Semantic Scholar's 3rd query was refused inside a first hold. Today's code sends it |
| 3, 4, 5 | Dec 23, 2:07 to 2:09 AM | Yes | In each, a query waited out the hold and was then sent |

I replayed finds 3 to 5 through today's code with their measured answer times. Every call ended the same way.

### 3. The cause

**Crossref: too many requests open at once. Likely, not proven.** It received 16 requests in the five finds:

| Our other requests open at that moment | Sent | Answered 429 |
|---|---|---|
| None | 5 | 0 |
| One | 6 | 2 |
| Two | 5 | 4 |

- **These finds do show v1-e08-t32's finding again.** Finds 2, 3 and 4 each had a 429 to a request sent at the
  documented pace.
- **Pace alone doesn't explain it.** Find 3's fourth request went at least 2 seconds after the one before it, and was
  refused with two others open.
- **A second trouble is slowness.** In finds 3 to 5 Crossref took 4 to 8 seconds to answer, and twice more than 10.
- **What would prove it:** the limit headers that Crossref sends with each answer. We read them and don't save them.

**Semantic Scholar: not known.** It received 14 requests, never two at once:

| Time since the request before | Sent | Answered 429 |
|---|---|---|
| First of the find | 5 | 1 |
| About 1.1 seconds | 6 | 4 |
| 2 seconds or more | 3 | 1 |

- A longer gap seems to help. But find 3 was refused on its first request, five days after the last saved search that
  asked Semantic Scholar.
- **What is missing is the 429's own message.** On 2026-11-12 Semantic Scholar answered our key with the words it uses
  for callers without one. If it does that now, no pace of ours cures it.

**The line to save:** on a 429, how many of our requests were open, the seconds since the last one, the limits the answer
stated, and whether the message was the one for callers without a key.

**The limits, as the repository quotes them:**

| Source | Limit | Read | Old? |
|---|---|---|---|
| Crossref, with a contact address | 3 a second, 3 at once | 2026-11-02 | **Yes, please look it up.** Its two pages already disagreed then, and it now behaves more strictly |
| Crossref, without one (the web) | 1 a second, 1 at once | 2026-11-02 | The same pages |
| Semantic Scholar, with a key | 1 a second on all endpoints | 2026-12-02 | No |

Crossref's page also says what to do after a 429: wait a short while, then retry slower or with fewer requests at once.

### 4. What a find does today

This is today's code on a test clock, with four queries. An answer takes 0.6 seconds, a 429 takes 0.2, and a hold lasts
2.5.

| What happens | Crossref: sent at | Answered, and ends | Semantic Scholar: sent at | Answered, and ends |
|---|---|---|---|---|
| All answered | 0, 0.3, 0.7, 1.0 | 4, at 1.6 s | 0, 1.1, 2.2, 3.3 | 4, at 3.9 s |
| 2nd query answered 429 | 0, 0.3 | **1**, at 0.7 s | 0, 1.1, 3.8, 4.9 | 3, at 5.5 s |
| First two sent both answered 429 | 0, 2.7 | 0, at 3.0 s | 0, 2.7 | 0, at 3.8 s |
| 1st never answered | 0, 0.3, 0.7, 1.0 | 3, at 10 s | 0 | **0**, at 10 s |
| Every answer takes 6 s | 0, 0.3, 0.7 | 3, at 6.7 s | 0 | 1, at 6.0 s |

**The defect is the bold 1 for Crossref.** The first query's answer arrives after the second query's 429. The code takes
it as a sign that Crossref has recovered and sets its count of 429s to zero, but the hold stays. The waiting rule needs a
count of exactly one, so it refuses the queue. Find 1's own times do this too: today's code would still lose its fourth
query, though v1-e08-t32's report expected to save it. It needs two requests open at once, so only Crossref with a
contact address has it.

### 5. The choices

**What an answer is worth.** Each source answered 8 calls in the five finds. In their top-20 lists, 100 places in all,
Crossref alone supplied 4 and Semantic Scholar alone 20. One card was verified from an article that only Semantic Scholar
found, and none from Crossref's.

**Crossref.** The five finds got 8 answers of 20. The estimates use their measured answer times and assume that a request
sent alone is never refused.

| Choice | Search ends, all answered | Answers | Verdict |
|---|---|---|---|
| Fix the defect only | 1.6 s | Saves up to one or two after a single 429 | Yes, but not enough |
| One at a time | 2.4 s | About 10 of 20. One request with no answer loses all four | No |
| **One at a time, a second after 3 s of silence** | **2.4 s** | **About 13 of 20** | **Yes** |
| **Ask a refused query again, once** | 5.1 s after one 429, not 4.5 | One more after a single 429 | **Yes** |
| Two queries instead of four | 1.2 s | Gives up two answers in every find | No |
| Slower pace, still three at once | 2.1 s at 2 a second | Doesn't touch the likely cause | No |
| Longer than 10 s for its line | Up to 15 s | Helps only on a slow night | No |
| Several queries in one request | - | The repository quotes no way to do it | No |
| Leave it out | - | Loses about 4 places in 100 | Only if the check fails |

**Semantic Scholar.** The estimates assume that the shares in part 3 hold. That is 14 requests, so they are rough.

| Choice | Search ends, all answered | Answers of 4 | Finds with all 4 |
|---|---|---|---|
| Today | 3.9 s | 2.0 | 3% |
| Ask a refused query again, once | 3.9 s | 2.4 | 21% |
| One request every 2 seconds | 6.6 s | 2.7 | 24% |
| **Both** | **6.6 s, or about 9.3 s after one 429** | **2.9** | **47%** |
| Both, and its line open to 13 s | up to 15 s | 3.1 | 57% |
| Both, with two queries only | 2.6 s | 1.7 of 2 | 80%, by asking for less |
| Leave it out | - | 0. Loses about 20 places in 100 | - |

One request for several queries exists only in its bulk search, which the PM ruled out on 2026-12-03 because its results
don't come in order of relevance.

**What stays as it is:**
- After two 429s in a row a source is left alone for the rest of the search.
- A wait that a source asks for is kept.
- A search ends within 15 seconds, and each call within 10.

**One cost outside finds.** A `search` with 11 queries sends Semantic Scholar at most 5 of them instead of 9. On the
shares above it would still get slightly more answers, about 3.1 against 2.6, because fewer are refused.

### 6. A web cut

- **It asks Crossref without a contact address:** one request a second, one at a time. So it already works the way I
  propose for finds, and the defect can't happen there.
- **The one change is the second try.** After a single 429, four queries give 4 answers by 6.3 seconds, not 3 by 5.3.
- **No limit moves.** The search keeps its 15 seconds, each call its 10, and no article starts after minute 8. One 429
  costs an article walk about 1 of its 480 seconds.
- **Nobody can say today how often Crossref fails on the web.** The worker's log drops these lines and its search is
  deleted with the job. I propose one line per job with counts by source and kind, and no words of the search.

### 7. The free check

**Run it before the ruling, if possible.** It costs nothing and takes about a minute, or up to four if the sources are
slow. It sends **at most 16 requests to each source**, on four made-up topics. It stays inside the documented limits, ends
a round at its first 429 and waits before the next. It prints no key, address, topic or title. I rehearsed it offline
against stand-in answers, and it has not been run live.

The best time is an evening when the coach would use `find`. Paste back everything it prints.

```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find
.venv/bin/python - <<'EOF'
import asyncio
from time import monotonic

import httpx

from debate_cli import package_version
from debate_core.application.settings import load_settings
from debate_core.domain.discovery import ProviderQuery
from debate_core.integrations.discovery.crossref import CROSSREF_WORKS_URL, user_agent, works_parameters
from debate_core.integrations.discovery.semantic_scholar import PAPER_SEARCH_URL, paper_search_parameters

TOPICS = ("public library funding", "urban bicycle lanes", "coastal erosion control", "school lunch nutrition")
SHOWN = ("x-rate-limit-limit", "x-rate-limit-interval", "x-concurrency-limit", "retry-after")
settings = load_settings(environment="dev")
email, key = settings.providers.contact_email, settings.providers.semantic_scholar_api_key


async def ask(client, source, topic):
    query = ProviderQuery(query=topic)
    if source == "crossref":
        address = email.get_secret_value().strip()
        agent = {"User-Agent": user_agent(settings.http, package_version(), contact_email=address)}
        return await client.get(CROSSREF_WORKS_URL, params=works_parameters(query, contact_email=address), headers=agent)
    agent = {"User-Agent": settings.http.user_agent(package_version()), "x-api-key": key.get_secret_value().strip()}
    return await client.get(PAPER_SEARCH_URL, params=paper_search_parameters(query), headers=agent)


async def turn(client, source, gap, at_once):
    began, is_open, refused, wait = monotonic(), set(), [], 3.0

    async def one(number, topic):
        nonlocal wait
        sent, others = monotonic(), len(is_open)
        is_open.add(number)
        try:
            answer = await ask(client, source, topic)
            said, status = answer.headers, answer.status_code
            limits = " ".join(f"{name}={said.get(name, '-')}" for name in SHOWN)
            keyless = "apply for a key" in answer.text.lower() if status == 429 else "-"
        except httpx.HTTPError as error:
            status, limits, keyless = type(error).__name__, "", "-"
        is_open.discard(number)
        if status in (403, 429):
            refused.append(status)
            asked = said.get("retry-after", "")
            wait = max(wait, float(asked) if asked.isdigit() else 60.0 if asked else 10.0)
        print(f"{source} gap={gap:.2f} at_once={at_once} request={number} sent={sent - began:.2f} others_open={others} "
              f"status={status} took={monotonic() - sent:.2f} keyless_message={keyless} {limits}", flush=True)

    slots, tasks = asyncio.Semaphore(at_once), []

    async def held(number, topic):
        try:
            await one(number, topic)
        finally:
            slots.release()

    for number, topic in enumerate(TOPICS, 1):
        await slots.acquire()
        if refused:
            break
        tasks.append(asyncio.create_task(held(number, topic)))
        await asyncio.sleep(gap)
    await asyncio.gather(*tasks)
    return None if 403 in refused else wait


async def rounds(client, source, secret, shapes):
    if secret is None:
        print(f"{source}: no contact email or key is set, so it is not asked")
        return
    for place, (gap, at_once) in enumerate(shapes * 2, 1):
        wait = await turn(client, source, gap, at_once)
        if wait is None:
            print(f"{source}: answered 403, so it is not asked again")
            return
        if place < 4:
            await asyncio.sleep(wait)


async def main():
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False, trust_env=False) as client:
        await asyncio.gather(
            rounds(client, "crossref", email, ((0.35, 1), (0.35, 3))),
            rounds(client, "semantic_scholar", key, ((1.1, 1), (2.0, 1))),
        )


asyncio.run(main())
EOF
```

| What it prints | What it means |
|---|---|
| Crossref: 429s with `at_once=3`, none with `at_once=1` | The cause is confirmed. Build as proposed |
| Crossref: 429s with both | It refuses us at any rate. Ask it two queries, or leave it out |
| Crossref: no 429 | It was not busy. Rule on the five finds, or run it once more |
| Crossref: a stated limit below 3, or 3 at once | The documented limit is old. Keep the stated one |
| Semantic Scholar: `keyless_message=True` | Our key probably isn't recognised. Write to Semantic Scholar before building its part |
| Semantic Scholar: 429s at `gap=1.10`, fewer at `gap=2.00` | The slower pace is right |
| Semantic Scholar: as many at both | Keep 1.1 seconds, and add only the second try |

### 8. The tests

All on a test clock with made-up sources, each shown failing first:
1. A find with four queries sends Crossref one at a time and Semantic Scholar at 0, 2, 4 and 6 seconds, and gets all 8
   answers.
2. When Crossref's first request gets no answer, the second goes at 3 seconds, and there are never three open.
3. A refused query is asked again once, last in line, and not before the wait that the source asked for. After two 429s
   in a row nothing more is sent.
4. An older request's answer doesn't cancel the wait after a 429 (the defect).
5. With both sources silent or refusing, the search still ends within 15 seconds.
6. A web cut with one 429 gets all four Crossref answers, one open at a time, and its limits are the same.

Tests 1 and 3 replace v1-e08-t32's tests of the old pace and of never asking again.

## Questions for the PM (answered 2026-12-29)

1. **Does the free check run before you rule?** I recommend yes. It could change the answer for either source.
2. **Crossref: one at a time, and a second after 3 seconds without an answer?** I recommend yes.
3. **Semantic Scholar: one request every 2 seconds?** I recommend yes, unless the check shows no gain. It adds about 3
   seconds to a find that takes about a minute, and a long `search` sends it fewer queries.
4. **May a refused query be asked once more?** I recommend yes, for these two sources only. It changes your ruling of
   2026-12-16 that it is never sent again.
5. **Is v1-e08-t32's defect fixed here?** I recommend yes. It is a small change in the same code.
6. **Where are the facts about a 429 saved?** I recommend in brackets after `HTTP 429` in the call's saved error. No new
   field is needed, but the coach would see them in the search's footer. The web gets its own line of counts (part 6).
7. **Which finds does the operator run afterwards (ac5)?** I recommend five ordinary finds at different hours, none with
   a sentence of v1-e43-t01's. A call that was never sent counts as failed. The mark to pass: Crossref answers at most 2
   of 20 with a 429, and Semantic Scholar fails at most 8 of 20. Crossref's timeouts are counted apart, because no
   change of ours makes it faster.
8. **Will you look up Crossref's limits?** I recommend it, for the reasons in part 3.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `two-sources-fail-in-a-find` (Two failing sources) | Built | ac5 is open: the operator's five finds |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the failed calls by source, kind and time, the cause or what is missing, and the PM's ruling before any code | PASS | Parts 1 to 3 below the ruling. The PM ruled on 2026-12-29, before the first code commit (`7b96775`) |
| ac2: a find with four queries gets every answer the ruling says it should | PASS | `test_four_crossref_queries_at_six_seconds_an_answer_are_all_sent_and_answered_in_the_search`, `test_a_refused_query_is_asked_again_once_after_the_wait_and_last_in_line`, `test_a_find_of_four_queries_asks_crossref_and_semantic_scholar_no_faster_than_their_paces`. Shown failing first ([how](#shown-failing-first)) |
| ac3: a search ends in time, and a web cut's limits are unchanged | PASS | `test_a_search_whose_source_is_silent_or_keeps_refusing_ends_within_its_deadline`, `test_a_web_cuts_search_waits_for_crossref_within_its_fifteen_seconds`, `test_a_search_that_took_all_its_seconds_leaves_minute_eight_where_it_was` |
| ac4: a wait is kept, and no source is asked faster than its limit | PASS | `test_a_hold_longer_than_the_time_left_means_no_second_try`, `test_a_late_429_that_asks_for_less_does_not_shorten_the_wait`, `test_the_polite_pool_sends_one_at_a_time_and_no_faster_than_three_a_second`, `test_crossref_without_a_contact_email_never_has_two_open_and_still_sends_later` |
| ac5: the operator's finds after the build | NOT RUN | Needs the merged build installed and five live finds (operator) |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "discovery or federated or find"` | PASS | 2280 passed in 55 s |

## Checks

| Command | Result |
|---|---|
| `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | 6854 passed in 6 min 38 s, then its 12 slow tests passed in 23 s |
| `uv run ruff check .` and `uv run ruff format --check .` | Clean |
| `uv run pyright` (whole project) | 0 errors |
| `uv run lint-imports` and the thin-handler check | 24 contracts kept, 99 handlers OK |
| `uv run scripts/validate_specs.py`, the link check and the command-block check | OK |

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed no file in either,
and I read the smoke tests that name these sources: none checks a text or number I changed.

**An earlier affected run was stopped.** It had chosen 737 test files, because I had corrected one docstring in
`domain/discovery.py`, which nearly every test imports. Without that edit it runs 176 of 997
([deviations](#deviations-from-the-spec)).

## Files changed

- **Code, `debate_core`:** `pace.py`, `resilience.py`, `crossref.py`, `semantic_scholar.py` and `http_failures.py` in
  `integrations/discovery`; `skipped_queries.py`, `cut_jobs/runner.py` and `provider_credentials.py` in `application`.
- **Documents:** `docs/data/find-source-failures.md` (new), `docs/guides/provider-credentials.md`,
  `packages/debate_cli/README.md`, the Crossref fixtures' `README.md` and this report.
- **Tests:** `test_refused_queries_asked_again.py` (new), `test_crossref.py`, `test_semantic_scholar.py`,
  `test_skipped_queries.py`, `test_cut_job_runner.py`, `test_cut_job_worker.py` with `cut_worker_world.py`,
  `test_find_command.py`, `test_search_command.py` and `test_doctor_providers.py`.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 39 cases: 33 in the new file, 3 of a web cut's search, 2 of the cut job runner, 1 of the counts by kind | 3 cases, at 0.5 seconds an answer, from three Crossref tests | About 5 in one process, start-up included |

### Shown failing first

- **On the code from before the build:** 18 of the new file's then 32 cases failed, and 5 of the cases added to the other
  files. The rest pass there because they describe what had to stay the same: no second try after a 403 or a 503, other
  sources unchanged, minute 8.
- **By planted breaks:** I broke 18 rules one at a time. The first run missed 2, so I added two tests. All 18 are now
  caught. Those two tests were shown failing only this way.

### Existing tests that changed

No test was dropped whole. `test_pace.py` is unchanged, and v1-e08-t32's tests in it still pass.

**`test_crossref.py`**
- `test_the_polite_pool_sends_three_at_a_time_a_third_of_a_second_apart`, now
  `test_the_polite_pool_sends_one_at_a_time_and_no_faster_than_three_a_second`
- `test_eleven_queries_on_the_polite_pool_are_all_answered_at_one_and_a_half_seconds`, now `…_at_one_second`
- `test_a_query_waiting_when_an_answer_moves_the_reserve_keeps_to_the_new_deadline`
- `test_a_query_released_late_that_runs_slow_is_still_a_timeout_cut_off_by_the_searchs_deadline`
- `test_a_429_holds_crossref_for_its_retry_after_and_one_without_for_the_first_backoff`
- These three have new numbers and lost their 0.5-second case:
  `test_eleven_queries_on_the_public_pool_send_what_fits_and_leave_the_breaker_closed`,
  `test_the_public_pool_case_on_the_loops_virtual_time_keeps_its_results_footer_and_not_asked_answers`,
  `test_the_public_pool_case_counts_not_asked_answers_apart_and_its_latency_from_answers_only`

**`test_semantic_scholar.py`**
- The test of the pace, now ending `…_is_half_the_published_one_a_second`
- The test of queries sent 1.1 seconds apart, now `…_two_seconds_apart_and_one_at_a_time`
- The test of eleven quick queries, now `…_send_seven_two_seconds_apart_and_answer_four_not_asked`
- `test_eleven_queries_send_what_fits_and_answer_the_rest_not_asked_with_the_breaker_closed`
- `test_a_429_with_retry_after_is_rate_limited_for_that_long`
- `test_the_nights_case_sends_two_requests_and_none_inside_the_second_hold`
- `test_the_nights_shape_of_failures_sends_nothing_once_the_breaker_opens`
- `test_a_retry_after_holds_semantic_scholar_for_its_seconds_and_its_queue_is_refused_meanwhile`
- `test_no_key_reaches_a_log_line_an_error_a_repr_or_a_health_snapshot`
- `test_the_nights_search_names_semantic_scholar_rate_limited_on_every_query` (its docstring only)

**The CLI's tests**
- `test_a_find_whose_crossref_answers_one_429_sends_its_other_queries_once_the_hold_ends`, now
  `test_a_find_whose_crossref_answers_one_429_asks_that_query_again_and_misses_nothing`
- `test_a_find_of_four_queries_asks_crossref_and_semantic_scholar_no_faster_than_their_paces`
- `test_a_find_whose_semantic_scholar_keeps_answering_429_sends_it_two_requests_and_says_so` (its docstring only)
- `test_on_the_committed_profile_without_a_contact_email_crossref_names_the_public_pool_in_the_footer`, and the fixture
  `crossref_refuses_once` in the same file
- Two expected texts in `test_doctor_providers.py`

## Deviations from the spec

- **Two sentences in `domain/` are now out of date, and I left them.** That package isn't in this task's list.
  - `domain/discovery.py` says that a provider's `notes` hold only a failing feed. They now also hold a second try.
  - `domain/argument_taxonomy.py` says that Crossref's public pool and Semantic Scholar are asked at most 9 queries a
    search. It is now up to 14 and 7.
- **I changed one document outside the list,** `docs/guides/provider-credentials.md`, because it told the coach the old
  pace.
- **The spec says that Crossref failed 11 of its 20 calls.** It was 12, as part 1 explains.
- **v1-e43-t01's tests weren't run.** Its branch wasn't on dev when I merged.

## Decisions and assumptions

- **A query answered on its second try is saved as answered, with a note.** Without the note, the 429 would be hidden
  from the mark. The footer shows it as `answered on its second try` and not as partial, and the counting block counts it
  under "queries that met a 429". A second try that gets no answer in time shows only as a timeout.
- **The fix of the defect covers these two sources only,** so that the others behave exactly as before.
- **A 429 no longer counts as an answer time.** Crossref's reserve comes from its usual answer time, and a quick refusal
  made it look faster than it is.
- **Crossref's "not asked" text still says that it allows 3 queries a second,** which is its documented limit.
- **How I read the store.** I opened it read-only and printed only counts and times. The counting block gives the same
  "before" counts as part 1. No store of ours has a second try yet, so I tested that part of it on a made-up one.
- Nothing was asked of a live source or a model. The scratch scripts are not committed.

## Operator follow-ups

After the merge, for ac5:
1. Install the build that has this change, and note its version and the time.
2. Run five ordinary finds that the coach wants anyway, at different hours. None may use a sentence of v1-e43-t01's.
3. Run the block in
   [docs/data/find-source-failures.md](../data/find-source-failures.md#counting-the-five-finds-after), and paste back what
   it prints. It is read-only and takes about a second.

The counts and the build's version then go into that page. The mark is at most 2 of 20 Crossref queries that met a 429,
and at most 8 of 20 Semantic Scholar calls failed. A miss is recorded as a miss.

## Follow-up work

- Correct the two sentences in `domain/`, in the next task that changes that package.
- If Semantic Scholar misses the mark, the operator's check of its key comes before any new pace.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, partial at 42e2561: ac1 to ac4 pass, and ac5 is the operator's five finds after the merged build is
installed. The PM read the code against the ruling of 2026-12-29 and joined the branch with dev at 7f46909. One import line
of `test_cut_job_worker.py` clashed, and the joined version keeps dev's line, which holds both names. On the join, 2,352
tests of the discovery adapters, `find`, `search`, the cut worker, the documents and the specs pass, and ruff, pyright and
the import contracts are clean. Of 16 faults the PM planted, the discovery tests and the cut and search tests catch 14.

Rulings:
1. **Fewer answers in a long search:** accepted, no change. A `find` and a web cut ask four queries, and those are what this
   task is for. The higher figure for Crossref assumed that it refuses nothing, and it does refuse.
2. **A query answered on its second try** counts toward the Crossref mark as one that met a 429, and doesn't count as a
   failed call. Both are as built.
3. **The two sentences in `domain/`:** right to leave them. The next task that changes that package corrects them.
4. **Two rules no test holds,** for the next task that changes these files: a 429's quick answer stays out of Crossref's
   usual answer time, and a late answer or late 429 of a source that doesn't ask again counts as it did before this task.
   The code does both today.
5. **v1-e43-t01:** its branch meets this one with no clash, but three of its tests hold the old pace and the old single try.
   This task merges first. v1-e43-t01 then merges dev and corrects those three before its recording.
