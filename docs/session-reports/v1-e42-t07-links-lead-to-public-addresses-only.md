# Session report: v1-e42-t07-links-lead-to-public-addresses-only

| | |
|---|---|
| Task | `v1-e42-t07-links-lead-to-public-addresses-only` — The article fetcher connects only to public addresses, whatever name a link uses |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t07-links-lead-to-public-addresses-only.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t07-links-lead-to-public-addresses-only.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t07-links-lead-to-public-addresses-only` |
| Session status | COMPLETE |

## Summary

The article fetcher now looks up every name it is about to request: the first URL, each redirect
hop and each robots.txt hop. It refuses the name, as the existing `NonPublicAddress`, if any address
the name resolves to is not public. That happens before robots.txt is read and before anything is
sent. The request then connects only to the addresses it checked. A new httpcore network backend
connects to nothing else and looks nothing up, while TLS and the `Host` header still use the name.
A new setting, `http.strict_links` (off by default; `t02` turns it on in the cut worker), refuses a
port other than 80 or 443 and a link holding a user name or password. All three acceptance criteria
pass. The 105 earlier fetcher tests pass unchanged. Of the 100 new tests, 99 were run first
against a refuse-nothing skeleton, where 81 failed. The other 18 are the complementary cases
(public addresses, standard ports, the setting off) and the production wiring, and mutants show the
wiring tests failing for their reason. The 100th, a spent connect timeout, was added afterwards,
and a mutant shows it failing. The PM may want to look first at how the pinned pool is
installed (`PinnedTransport`, which replaces httpx's private `_pool` and checks for it when built)
and at the one mutant that survived (Q7's IPv4-mapped unwrap, under Decisions).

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

## PM rulings (2026-12-21)

All nine questions were ruled as recommended, with these conditions, each met as follows:

* **Q1 (a), failing closed.** `PinnedNetworkBackend` holds no resolver, so it cannot look a name
  up. It refuses (`httpcore.ConnectError`, so `TransportError`) when this request checked nothing,
  checked another host, or checked no addresses. Two concurrent fetches never use each other's
  addresses: `test_limits_two_concurrent_fetches_never_use_each_others_addresses` holds both
  connections open together and checks each `Host` sent against the address its connection went to.
* **Q2 (a1).** `httpcore>=1.0,<2` is declared in debate_core's `http` extra (`uv.lock` relocked
  offline: two lines). The spec's `constraints.packages` gains `packages/debate_core/pyproject.toml`,
  `uv.lock` and `packages/debate_cli/tests`, with a comment naming the ruling. Because
  `pyproject.toml` and `uv.lock` select the whole suite, no affected set ran locally. The files
  the ruling names ran to the end instead (below).
* **Q3 (a)**, with `packages/debate_cli/tests/test_article_fetcher_wiring.py`: the container, with
  no transport registered, builds a fetcher that pins its connections and uses `SystemResolver`.
* **Q7**, plus `fec0::/10` and every row the PM listed, in `test_public_addresses.py`'s
  hand-written table.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `public-address-check` (Public addresses only) | Done | Tests red at `cf89c17`, green at `f38f185`, the shared connect timeout tightened at `e19d5e1`, httpcore declared at `8a0d00c`. Synced onto `origin/dev` (`10f3f33`) and rerun |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a name that resolves to a loopback, private, link-local or other non-public address is refused before any connection, on the first request, on a redirect and for robots.txt, by tests shown failing first | PASS | `test_limits_a_name_that_leads_to_a_non_public_address_is_refused_before_anything_is_sent` (11 answers: loopback, private, instance metadata, shared space, IPv6 loopback, link-local, unique local, mapped loopback, multicast, and two with one public and one private address). Each asserts nothing was requested (robots.txt included) and that the message names the host and no address. Also `..._a_redirect_to_a_name_that_leads_to_a_private_address_is_refused_before_it_is_requested` and `test_robots_a_robots_txt_redirect_to_a_name_that_leads_to_loopback_is_never_requested`. Red run on the skeleton (commit `cf89c17`): `hard_stop.py 115 pytest test_http_fetcher.py test_public_addresses.py test_article_fetcher_wiring.py -n 0` → `81 failed, 123 passed` (the 123 are the 105 earlier tests and 18 new ones the skeleton already satisfies, listed under Decisions). Green: `205 passed` |
| ac2: the connection goes to the address that was checked even when a second lookup would answer differently, and TLS still checks the host name, by tests on a fake resolver | PASS | `test_limits_the_connection_goes_to_the_checked_address_even_when_a_later_lookup_answers_loopback`: the resolver's third answer is `127.0.0.1`. There are exactly 2 lookups (one per hop) and every connection goes to the checked public address. `test_limits_tls_checks_the_host_name_and_the_host_header_is_the_name`: `start_tls` gets `server_hostname="news.example.org"` and a context with `check_hostname` on and `CERT_REQUIRED`, while the connection goes to `93.184.215.14:443`. These run the real httpx transport and httpcore pool over `FakeNetwork`, which opens no socket. Red: both failed on the skeleton (connections went to the name) |
| ac3: with the setting on, a port other than 80 or 443 and a link holding credentials are refused; with it off, neither is refused on those grounds; every earlier fetcher test still passes | PASS | `..._with_strict_links_a_port_or_credentials_are_refused_before_anything_is_sent` (7 cases: 8443, 8080, 22, user and password, user only, password only, empty user), `..._with_strict_links_a_redirect_to_a_port_or_credentials_is_refused...` (2), `..._with_strict_links_the_standard_ports_are_fetched` (4), `..._without_strict_links_a_port_or_credentials_are_not_refused_for_that` (2), and `test_strict_links_is_off_unless_turned_on`. All 105 tests the file held before this task pass unchanged |
| Node criterion: Fetcher tests pass (`uv run pytest packages/debate_core/tests/integrations/test_http_fetcher.py`) | PASS | `hard_stop.py 115 uv run pytest packages/debate_core/tests/integrations/test_http_fetcher.py` → `147 passed in 2.36s` |

**The PM's named runs (Q2), all to the end, slow tests included (`-m "not live"`, 12 slow
tests among them), each under `hard_stop.py 115`. Run before the sync and again after it; the
results after the sync:**

| Batch | Files | Result |
|---|---|---|
| Fetcher tests | `debate_core/tests/integrations/test_http_fetcher.py`, `test_public_addresses.py`, `test_one_retry_after_reader.py`; `application/test_card_service_e2e.py`, `test_snapshot_canonical_url.py`, `test_settings.py`; `retrieval/test_access.py` | `474 passed in 4.41s` |
| Injected-transport files (CLI), installation and container | `debate_cli/tests/test_crs_command.py`, `test_cut_command.py`, `test_daily_command.py`, `test_search_command.py`, `test_installation.py`, `test_article_fetcher_wiring.py`, `commands/test_doctor.py`, `test_container_factories.py` | `383 passed in 32.94s` |
| Injected-transport files (repository tests) | `tests/cli/test_fetch_cli.py`; `tests/integration/test_e2e_caselist.py`, `test_e2e_failures.py`, `test_e2e_research.py` (the users of `e2e_harness.py`) | `36 passed in 7.04s` |

**Whole-repository checks:**
* `ruff format --check .` → 2448 files already formatted.
* `ruff check .` → all checks passed.
* `pyright`, whole project → 0 errors, 0 warnings, in about 45 s. It ran before the sync, which
  brought only spec files.
* `lint-imports` → 23 contracts kept, 0 broken.
* `scripts/check_thin_handlers.py` → 79 handlers within 25 statements.
* `scripts/validate_specs.py` → OK, 768 files.
* `scripts/affected_tests.py` → "The whole selection is affected: packages/debate_core/pyproject.toml
  is shared test ground", so it ran nothing. The PR's `ci` runs the whole selection, as the ruling
  says.

**Mutants (20, the cap): 19 caught.** Each was applied to the committed source and restored with
`git checkout HEAD --`; the tree was clean afterwards. The run was the three new-test files, `-n 0`.

| Mutant | Caught by |
|---|---|
| multicast not refused | address table; the name-refusal test's multicast answer |
| NAT64 not unwrapped | address table (`64:ff9b::7f00:1`, `64:ff9b::a9fe:a9fe`) |
| site-local not refused | address table (`fec0::1`, `feff:ffff::1`) |
| IPv4-compatible not refused | address table (`::127.0.0.1`, `::8.8.8.8`) |
| zone id not refused | address table (`2606:4700::1111%en0`) |
| IPv4-mapped not unwrapped | **missed**, see Decisions |
| backend ignores which host was checked | `test_the_backend_refuses_a_host_other_than_the_one_checked_for_this_request` |
| checked answer kept in a shared variable, host unchecked | the concurrent-fetches test, and the other-host test |
| each address gets the whole connect timeout | `test_the_backend_connects_to_the_checked_addresses_in_order_until_one_answers` |
| backend tries only the first address | 4 tests, including the fetcher's fallback test |
| `any` instead of `all` over the answers | the two mixed-answer rows |
| names never looked up | 23 tests |
| no default system resolver | the fetcher's and the container's production-wiring tests |
| production transport unpinned | 9 tests, including both production-wiring tests |
| strict links ignores credentials | the empty-user and password-only rows |
| strict links ignores ports | 4 tests |
| strict links always on | the strict-links-off tests |
| a slow lookup reported as a missing name | the slow-lookup test |
| lookup failures not retried | the slow-lookup test and the missing-name tests |
| `localhost.` (trailing dot) not refused | the injected-transport test |

## Files changed

* **`packages/debate_core/src/debate_core/integrations/public_addresses.py`** (new): the rule
  (`is_public_address`), `SystemResolver`, the per-request checked answer (`pinned_to`, a context
  variable), `PinnedNetworkBackend` and `PinnedTransport`.
* **`.../integrations/http_fetcher.py`**: gate 1 becomes `_public_address_gate`: strict-link rules,
  `localhost` and literals, then the lookup with its retries. The gate's answer is carried into
  every attempt, and the constructor gains `resolver` and `network_backend`. There are two new
  read-only properties, `resolver` and `pins_connections`, and the module docstring is updated.
* **`.../application/settings.py`**: `HttpSettings.strict_links`, off by default.
* **`.../retrieval/fetch_types.py`**: `NonPublicAddress`'s docstring, which said names were not
  looked up.
* **`packages/debate_core/pyproject.toml`, `uv.lock`**: `httpcore` in the `http` extra (Q2).
* **Tests**: `test_http_fetcher.py` (42 new cases; the 105 earlier ones untouched, with the imports
  and the module docstring extended), `test_public_addresses.py` (new, 57 cases),
  `debate_cli/tests/test_article_fetcher_wiring.py` (new, 1 case), and `test_installation.py`, whose
  pin of the fetcher's third-party imports gains `httpcore`.
* **The spec**: `constraints.packages` (Q2), and the phase set to `Succeeded`.

## Deviations from the spec

* **`constraints.packages` widened by the PM's ruling (Q2)** to `packages/debate_core/pyproject.toml`,
  `uv.lock` and `packages/debate_cli/tests`, made by the session as the ruling asked.
* **No affected-set run before the report.** The brief asked for
  `hard_stop.py 600 affected_tests.py --run --slow`. The PM's Q2 ruling replaced it, because the
  whole selection is affected: the named files were run instead (above), and the PR's `ci` runs
  everything.

## Decisions and assumptions

* **The surviving mutant: the IPv4-mapped unwrap is kept.** On this interpreter (3.12.7),
  `ipaddress` already judges an IPv4-mapped address by the IPv4 address inside it (its `is_global`
  and `is_private` docstrings say so, `ipaddress.py` lines 1347 to 1370). So removing the explicit
  unwrap changes nothing here, and no test can tell. It is kept because only the minor version is
  pinned (`.python-version` is `3.12`, and the Dockerfiles take `PYTHON_VERSION`). A 3.12 patch
  release whose stdlib does not unwrap would otherwise let `::ffff:127.0.0.1` through, and the
  table's mapped rows would catch it there. Agreement 8 says such a check is usually removed. It
  is the PM's call.
* **The pin keys on httpx's `raw_host`, not `urlsplit`'s host.** httpcore asks the backend for the
  lower-cased, IDNA-encoded host (`bücher.de` becomes `xn--bcher-kva.de`), so the checked answer
  is recorded under that form, and an international name is pinned like any other. Messages still
  name the host as the URL spelled it.
* **A literal address is pinned to itself and not looked up.** `localhost.` (with the root's
  trailing dot) is now refused like `localhost`. Before, it reached the network.
* **Under strict links, an unparseable port counts as non-standard** and is refused.
* **18 new tests pass on the skeleton.** They are the complementary sides: 8 public-address rows,
  4 standard-port cases, 2 strict-links-off cases, the setting's default, a literal public address
  connected to without a lookup, and the two production-wiring tests (the skeleton already wired
  them). The mutants "no default system resolver" and "production transport unpinned" show the
  wiring tests failing for their reason.
* **`test_installation.py`'s "declares every distribution" test passes without the httpcore
  declaration.** It was run once with the declaration removed: that test passed, and only the
  http-extra pin failed. It counts httpx's own dependencies as declared. The declaration rests on
  the ruling, and the pin now records it.
* **The fake network's concurrency hold has a 5-second safety limit.** If the two fetches ever
  stopped overlapping, the test would fail at that limit rather than hang.

## CI failure on the pull request, and its fix

The PR's `ci` failed in `test (1)` on one test:
`tests/architecture/test_single_interpreter_source.py::test_no_python_version_is_named_outside_the_one_declaration`
(`1 failed, 2765 passed, 1 skipped`). The new module's docstring said "`is_global` as Python 3.12
implements the IANA registries" (`public_addresses.py`, line 41). It now says "as the interpreter
that `requires-python` names implements". That was the only mention the test found. It failed locally
the same way before the fix (`1 failed, 54 passed`) and passes after it.

**Why the session missed it.** `tests/architecture/` is on `scripts/affected_tests.py`'s always-run
list. Because this branch changes `pyproject.toml`, the script refused to run any selection, and the
named batches above did not include the always-run list. After the fix, the whole always-run list
ran to the end, slow tests included:
`hard_stop.py 115 pytest tests/architecture tests/specs packages/debate_cli/tests/test_app.py packages/debate_cli/tests/test_help_rendering.py packages/debate_cli/tests/test_container_factories.py -m "not live"`
→ `392 passed in 30.88s`. Also rerun: `tests/architecture` with both new-test files (`474 passed`),
`ruff format --check` and `ruff check` on the file (clean), and `pyright` on it (0 errors).

## Operator follow-ups

None. The PR's `ci` runs the whole selection, which `pyproject.toml` and `uv.lock` select (Q2).

## Follow-up work

* **`v1-e42-t02`**: turn on `http.strict_links` in the cut worker's settings. Until then, a URL
  holding a user name and password is still sent as Basic auth, as before this task.
* **E41 upkeep, if the PM wants it**: `test_installation.py`'s "declares every distribution"
  counts a declared package's own dependencies as declared. So a direct import of a transitive
  dependency, like this task's `httpcore` before the declaration, passes it.
* **A lookup the fetcher stops waiting for still finishes in its thread.** This is documented in
  `SystemResolver`. It matters only if a resolver hangs for long and many links are fetched at
  once, which the cut worker's one job per student does not do.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-21

**Notes:** Built as ruled 2026-12-21 (Q1-Q9 as recommended, with the conditions on Q1, Q2, Q3 and Q7 all met). ac1-ac3 PASS: 81 of 99 new tests red on the skeleton, 205 passed after, the 105 earlier fetcher tests unchanged. 19 of 20 mutants caught. The survivor, the explicit IPv4-mapped unwrap, is kept as an exception to agreement 8: only the Python minor version is pinned, and the check guards a security boundary. No local affected set, as ruled in Q2: the PR's ci runs the whole selection and must be green before the merge. Follow-ups for the next PM batch: v1-e42-t02 turns on http.strict_links in the cut worker, and shows that every request made for a student's link goes through this fetcher; E41 P3, test_installation.py's "declares every distribution" stops counting a dependency's own dependencies as declared.
