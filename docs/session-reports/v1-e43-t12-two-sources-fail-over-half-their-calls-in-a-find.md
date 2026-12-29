# Session report: v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find

| | |
|---|---|
| Task | `v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find` — Why Semantic Scholar and Crossref fail over half their calls in a find is found and stopped |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t12-two-sources-fail-over-half-their-calls-in-a-find.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t12-two-sources-fail-over-half-their-calls-in-a-find.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t12-two-sources-fail-over-half-their-calls-in-a-find` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This is the proposal. No code, test or setting has changed. It waits for the PM's ruling.

**What the five saved finds show:**
- **The fault is still there after v1-e08-t32.** Finds 1 and 2 ran without it, finds 3 to 5 with it. Semantic Scholar
  went from 6 of 8 calls failed to 6 of 12, and Crossref from 4 of 8 to 8 of 12.
- **24 calls failed, not 23.** One Crossref call was never sent, and the store saves that as `ok`. So Crossref failed 12
  of its 20 calls, as Semantic Scholar did.
- **Crossref refuses when it is asked several things at once.** All six of its 429s went to a request sent while an
  earlier one was still open. It refused none of the five sent alone. We send up to three at once, which is its
  documented limit.
- **Semantic Scholar's cause can't be known from what is saved.** It refused 4 of 6 requests sent about 1.1 seconds after
  the last one, but also a first request of the night and one sent over 2 seconds later.
- **v1-e08-t32 has a defect on Crossref,** which the test clock showed. An older request's answer cancels the wait it
  added, so one 429 can still lose the rest of the queue ([part 4](#4-what-a-find-does-today)).

**What I recommend:**
- **Crossref:** one request at a time, and a second only after 3 seconds without an answer.
- **Semantic Scholar:** one request every 2 seconds instead of 1.1.
- **Both:** a refused query asked once more, at the end of the line. Fix the defect.
- **First:** the free check in [part 7](#7-the-free-check). It takes about a minute.

**This won't make every find complete.** On these few numbers, Semantic Scholar would answer about 2.9 of 4 queries
instead of 2.0, and about half of finds would still be partial because of it.

## The proposal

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

## Questions for the PM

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
| `two-sources-fail-in-a-find` (Two failing sources) | Proposal written | Nothing is built. It waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the failed calls by source, kind and time, the cause or what is missing, and the PM's ruling before any code | NOT RUN | The counts and causes are in parts 1 to 3. The PM's ruling is still to come |
| ac2: a find with four queries gets every answer the ruling says it should | NOT RUN | Waits for the ruling |
| ac3: a search ends in time, and a web cut's limits are unchanged | NOT RUN | Waits for the ruling |
| ac4: a wait is kept, and no source is asked faster than its limit | NOT RUN | Waits for the ruling |
| ac5: the operator's finds after the build | NOT RUN | After the build (operator) |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "discovery or federated or find"` | NOT RUN | No code changed |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None. The spec says that Crossref failed 11 of its 20 calls. It was 12, as part 1 explains.

## Decisions and assumptions

- **How I read the store.** I opened the database read-only, in the mode that writes no side files. Its size and time are
  the same as before. I printed outcomes, times, error texts, ranks, source names and counts, and no query, title or link.
  I did not open v1-e43-t01's sentences.
- **I also read dev's usage log,** for times and prompt names. It shows a sixth sentence read on Dec 23 at 2:09 AM with no
  saved search. I don't know why, and it is not counted here.
- **An older search agrees.** One on Dec 10 with three queries also had its second Crossref request refused while the
  first was open, and its first Semantic Scholar request refused. It was not a `find`, so it is not counted.
- **What was run and what was estimated.** Part 4 and the replays ran the repository's own code on its test clock. Part
  5's estimates come from a small simulator, which gave the same answers as the real code wherever I compared them.
- The scratch scripts are not committed.

## Operator follow-ups

The free check in [part 7](#7-the-free-check), if the PM agrees to question 1.

## Follow-up work

None beyond the questions.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
