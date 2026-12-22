# Session report: v1-e42-t07-links-lead-to-public-addresses-only

| | |
|---|---|
| Task | `v1-e42-t07-links-lead-to-public-addresses-only` — The article fetcher connects only to public addresses, whatever name a link uses |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t07-links-lead-to-public-addresses-only.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t07-links-lead-to-public-addresses-only.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t07-links-lead-to-public-addresses-only` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

## Proposal

Written before any code, as the task asked. Measured on this branch (httpx 0.28.1, httpcore 1.0.9,
no `h2`, Python 3.12.7). The questions are under [Questions for the PM](#questions-for-the-pm).

**Where the lookup sits.** In `_follow`, at gate 1, for every hop: the first URL, each redirect, and
each hop of a robots.txt fetch. A literal address and `localhost` are judged as today, with no lookup.
A name goes to an injected resolver (`async (host, port) -> addresses`). Production uses the loop's
`getaddrinfo`. If any answer is not public, the hop ends as `NonPublicAddress` before robots.txt is
read and before anything is sent. The lookup has to come before robots.txt: otherwise a private name's
robots fetch would fail its own check, and the URL would come back as `RobotsDisallowed`.

**Where the pinned connection sits.** httpcore opens every connection through a network backend,
`connect_tcp(host, port, ...)`, and then calls `start_tls(ssl_context, server_hostname=<the name>)`
(`httpcore/_async/connection.py`, lines 124 and 151). The fetcher's transport gets a pool whose
backend does not look anything up. For the name it is asked about, it connects to the addresses gate 1
checked for this request; a context variable, set while the fetcher sends, carries them. A backend
asked for a host it holds no checked answer for refuses to connect. The URL is unchanged, so:

* **TLS** is still verified against the name, by httpcore's own `server_hostname` and httpx's default
  context (`check_hostname`, `CERT_REQUIRED`). The `Host` header is the name, as httpx builds it.
* **Connection reuse** is kept. The pool keys connections by scheme, name and port, so a reused
  connection already went to an address that was checked for that same name, and its certificate was
  checked for that name. The other way to pin, rewriting the URL to the address and sending the name
  as `Host` and `sni_hostname`, keys the pool by address. Two names on one CDN address would then share
  a connection whose certificate was checked for only one of them, so reuse would have to be turned
  off. It would also put addresses into httpx's request log lines, and every existing respx route,
  which matches on the name, would stop matching.
* **Logs** keep naming the host. httpcore's trace logs the name it passed to `connect_tcp`, and the
  inner connection to the address is not traced.

**Behind a proxy.** The fetcher uses none today (`trust_env=False`, and no proxy argument). Behind a
proxy, the proxy does its own lookup. The pin would hold the connection to the proxy, and the name
could change its answer between the check and the proxy's lookup. So the rule is: no proxy, pinned by
a test. If a proxy is ever needed, the check moves into the proxy. ADR-0021's worker is a Lambda
function, which makes its outbound calls directly.

**A failed or slow lookup.** Today a name that does not resolve fails as httpx's `ConnectError`. It is
retried, and it ends as `RobotsDisallowed`, because the robots.txt fetch failed first and an
unreachable robots.txt refuses everything. With the lookup first, see Q5.

**Which ranges count as non-public.** Python's `ipaddress.is_global` alone misses some, measured on
this interpreter: `224.0.0.1`, `239.1.1.1`, `ff02::1` and `ff0e::1` (multicast), `::127.0.0.1`
(IPv4-compatible) and `64:ff9b::7f00:1` (NAT64 around 127.0.0.1) all come back as global. It does
catch `127/8`, `10/8`, `172.16/12`, `192.168/16`, `169.254/16` (including `169.254.169.254` and ECS's
`169.254.170.2`), `100.64/10`, `0/8`, `240/4`, `198.18/15`, the documentation ranges, `::1`, `::`,
`fe80::/10`, `fc00::/7` (including EC2's `fd00:ec2::254`), `::ffff:127.0.0.1`, 6to4, Teredo and
`2001:db8::/32`. See Q7.

### Questions for the PM

1. **Where the connection is pinned.** (a) In httpcore's network backend, as above. (b) By rewriting
   the URL to the address, with keep-alive off. **Recommend (a):** reuse stays safe, logs and the 105
   existing fetcher tests' routes are unchanged, and the pinned path can be tested on a fake backend.
2. **httpcore as a declared dependency.** (a) needs `httpcore.AsyncConnectionPool` and its backend
   interface. (a1) Declare `httpcore>=1.0,<2` in debate_core's `http` extra. That edits `pyproject.toml`
   and `uv.lock`, and updates debate_cli's `test_installation.py`, which pins the fetcher's third-party
   imports to `{"httpx"}` (outside this task's packages). The affected set then becomes the whole
   selection, which the script refuses to run, so this session runs no affected set and the PR's `ci`
   runs everything. That contradicts the brief's "run the whole affected set to the end". (a2) Declare
   nothing, and swap the backend inside httpx's transport through two private attributes. **Recommend
   (a1):** it is an import the code really makes. Either way the fetcher sets one private attribute,
   httpx's `AsyncHTTPTransport._pool`. That is checked when the fetcher is built, so an httpx upgrade
   that renames it fails loudly instead of fetching unpinned.
3. **Tests that inject a transport with no resolver.** The CLI's replay cassettes reach the fetcher
   through the container's `article_fetch_transport` in 6 files outside this task's packages
   (`test_crs_command`, `test_cut_command`, `test_daily_command`, `test_search_command`,
   `tests/cli/test_fetch_cli.py`, `tests/integration/e2e_harness.py`). With no resolver they would make
   a live lookup, which pytest-socket blocks, so the fetch fails. (a) An injected transport stands in
   for the network, so names are not looked up unless a resolver is injected too. Literals and
   `localhost` are still refused, and production never injects a transport. (b) Add an
   `article_fetch_resolver` seam to the container and a fake resolver to all 6. **Recommend (a).** The
   fetcher's own tests inject both.
4. **One lookup per hop.** The lookup comes before robots.txt, and its answer serves that hop's
   retries. The robots.txt fetch looks up its own hops. Reuse is kept (Q1). **Recommend as stated.**
5. **A lookup that fails.** (a) No answer, or a resolver error, is `TransportError` with reason
   `NameNotResolved`. A lookup slower than `connect_timeout_seconds` is `Timeout` with phase `connect`.
   Both are retried like a failed connection, up to `max_retries`, and then end the fetch. (b) Keep
   today's result: go on to robots.txt, which fails, so `RobotsDisallowed`. **Recommend (a):** "robots
   refuses" is the wrong answer for a name that does not exist, and nothing is fetched either way. The
   lookup runs in the loop's thread pool, and a timed-out lookup's thread finishes in the background.
6. **A name with several addresses.** It is refused if any address is not public. Otherwise the
   checked addresses are tried in the resolver's order, the first that connects wins, and all of them
   share one `connect_timeout_seconds`. **Recommend as stated.**
7. **The non-public rule.** An address is refused when it is not `is_global`, or it is multicast, or
   it is IPv4-compatible (`::/96`). An IPv4-mapped (`::ffff:0:0/96`) or NAT64 (`64:ff9b::/96`) address
   is judged by the IPv4 address inside it. A hand-written table test pins every range above, so a
   Python patch release that changes `is_global` shows up in a test. **Recommend as stated.**
8. **The setting, and what it refuses.** `http.strict_links: bool = False` ("links come from people,
   not from the operator's own searches"). When it is on, a port other than 80 or 443 (either scheme)
   is refused, and so is a URL with a user name or password, even an empty one (`http://@host/`). Both
   rules apply at every hop, redirects and robots.txt included. Both refusals are `NonPublicAddress`,
   with no new error kind and so no stored-schema change. The message names the host and the reason
   ("news.example.org:8080 is not on a standard port"). **Recommend as stated.** The alternative is a
   new error kind, which older builds could not read. With the setting off, a URL holding credentials
   still sends them as Basic auth, as today.
9. **No runbook change.** `t02` turns the setting on in the worker's profile, and the module
   docstring describes it. **Recommend as stated.**

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| | | |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| | | |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

## Deviations from the spec

None.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

None.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
