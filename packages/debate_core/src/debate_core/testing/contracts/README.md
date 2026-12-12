# Repository contract tests

`debate_core.application.ports` says in prose what a `SnapshotStore`, an `ArticleRepository`, a
`CardRepository`, a `SearchRepository` and an `EvidenceObjectStore` do. This package says it in
tests, so that swapping V1's SQLite and filesystem adapters for V2's DynamoDB and S3 ones is a
change of wiring and not a change of behaviour (architecture proposal §16, §17).

There are five persistence contract classes, one per port, and a sixth for the model router
(`ModelRouterContract`, in `model_router.py`, whose docstring explains its opt-in):

| Contract | Port | Factory type |
|---|---|---|
| `SnapshotStoreContract` | `SnapshotStore` | `SnapshotStoreFactory` |
| `ArticleRepositoryContract` | `ArticleRepository` | `ArticleRepositoryFactory` |
| `CardRepositoryContract` | `CardRepository` | `CardRepositoryFactory` |
| `SearchRepositoryContract` | `SearchRepository` | `SearchRepositoryFactory` |
| `EvidenceObjectStoreContract` | `EvidenceObjectStore` | `EvidenceObjectStoreFactory` |

A seventh, `SearchProviderContract` in `search_provider.py` (v1-e07-t01-search-provider-contract),
holds every discovery adapter to one set of rules on that adapter's own recorded HTTP fixtures:
mapping, rate limits, server and transport failures, unreadable bodies, no resending of a
non-idempotent request, and no credential in any error, `repr` or log line. Its module docstring is
its walkthrough. Import it from `debate_core.testing.contracts.search_provider`; this package's
`__init__` does not re-export it.

The last one in the table arrived with the S3 adapters (`v1-e29-t04-s3-blob-store`) and is the first contract
whose two bindings are a cloud service and a local directory rather than two local implementations.
Its S3 binding runs against `moto`, through the fixtures in `tests/fixtures/moto_evidence_bucket.py`:
a contract binding for a cloud adapter opts in against a mock or an emulator, never an account.

## Opting a new adapter in

Subclass the contract in a class whose name starts with `Test`, and override one fixture:
`make_adapter`. That is the whole opt-in. Here is what a V2 DynamoDB card repository would add,
in full:

```python
# packages/debate_core/tests/contracts/test_dynamodb_card_repository_contract.py
import pytest

from debate_core.integrations.aws import DynamoDbCardRepository
from debate_core.testing.contracts.harness import CardRepositoryFactory
from debate_core.testing.contracts.repositories import CardRepositoryContract


class TestDynamoDbCardRepository(CardRepositoryContract):
    @pytest.fixture
    def make_adapter(self, cards_table: str) -> CardRepositoryFactory:
        return lambda: DynamoDbCardRepository(table_name=cards_table)
```

Every test in `CardRepositoryContract` now runs against that adapter, and a failure names the rule
it broke. Nothing else is registered, imported or configured.

### What `make_adapter` has to guarantee

**It returns a handle, not a store.** Calling it twice must give two handles onto *the same*
storage — two repository objects over one database, two clients over one table. That is how the
contracts stage the race the platform actually has to survive: two writers holding the same
`expected_revision` for one card, exactly one of whom may win. For an implementation where one
handle is all there is, returning the same object each time is a correct answer:

```python
    @pytest.fixture
    def make_adapter(self) -> CardRepositoryFactory:
        repository = InMemoryCardRepository()
        return lambda: repository
```

**The storage starts empty in every test.** `make_adapter` is a function-scoped fixture, so
whatever it builds over — a `tmp_path` directory, a per-test table — is fresh. No contract cleans
up after itself, and none of them tolerate leftovers from the test before.

**It reaches nothing real.** A cloud adapter opts in against moto or a local emulator, never an
account. The PR test suite makes no network calls (`docs/process/working-agreements.md`), so an
adapter whose harness cannot run offline is marked `@pytest.mark.slow` or `@pytest.mark.live` and
runs outside the PR path.

### The one optional fixture: `corrupt_blob`

`SnapshotStoreContract` also asks for `corrupt_blob`, and defaults it to `None`. Overriding it
turns on the test that a blob whose bytes no longer hash to its key is refused with
`BlobIntegrityError` rather than served — the property the whole evidence chain rests on
(architecture proposal §8). It cannot be staged through the port, because nothing in production
may rewrite a stored blob, so the binding has to supply the damage:

```python
    @pytest.fixture
    def corrupt_blob(self, make_adapter: SnapshotStoreFactory) -> BlobCorruptor:
        store = make_adapter()
        return lambda key, replacement: store.tamper_for_tests(key, replacement)
```

A binding that leaves it alone skips those tests and runs the rest. The test is parametrized over
several kinds of damage, down to a single flipped bit, so a store that compared only lengths or
only a prefix is caught.

### Counting copies: `count_stored_blobs`

A second optional fixture, `count_stored_blobs`, returns how many copies the backing storage
physically holds (files under a directory, objects in a bucket). It turns on the test that putting
identical bytes twice occupies one copy, which equal keys alone do not show and which a snapshot's
"one stored copy of each blob" (`v1-e03-t02-hashing-provenance` ac3) rests on. Count what is there,
not distinct keys:

```python
    @pytest.fixture
    def count_stored_blobs(self, make_adapter: SnapshotStoreFactory) -> BlobCopyCounter:
        store = make_adapter()
        return lambda: sum(1 for path in store.root.rglob("*") if path.is_file())
```

## Running them

The first command runs every binding; the second only the snapshot store's.

```bash
uv run pytest packages/debate_core/tests/contracts
uv run pytest packages/debate_core/tests/contracts -k snapshot_store
```

The contracts' tests are `async def` and run on a real asyncio event loop, through the pytest
plugin that ships with `anyio`. The workspace's pytest configuration passes `--allow-unix-socket`
so the loop can build its self-pipe; `AF_INET` sockets stay blocked by `--disable-socket`, and the
suite stays offline. An adapter's *own* tests may keep driving their coroutines with a bare
`coroutine.send(None)` — the local adapters in
`packages/debate_core/tests/integrations/local/` do, to assert that they never suspend — but a
shared contract cannot, because a cloud adapter really does await.

## What the contracts do and do not cover

**They cover** what a use case is entitled to assume from any implementation: round-tripping a
stored entity field for field, `NotFound` from `get_*` against `None` from `find_*`, the
repository owning `revision`, the optimistic-concurrency check on cards, newest-first listing
order with the entity id as tie-break, and a cursor walk that visits every record once and then
stops.

**They deliberately do not cover** anything an adapter is free to decide, and the task spec for
`v1-e02-t04-repo-contract-tests` forbids reaching for it: how a cursor is spelled, which table or
directory a record lands in, what a file looks like on disk, whether a write is one statement or
two. Those belong in the adapter's own test module beside it — see
`packages/debate_core/tests/integrations/local/`, which keeps exactly that half.

Two rules were added to the ports in the course of writing these contracts, because the two V1
implementations answered differently and the ports had been silent. Both are now stated in
`ports/persistence.py`, implemented by both, and asserted here — which is the shape a
contract-suite finding should take. A new adapter has to satisfy them:

* **`save_results` rejects a ranking that names one article twice.** A ranking is a total order
  over distinct articles, so a repeated article is as meaningless as a repeated rank. SQLite
  already refused it — its primary key would anyway — and the in-memory fake used to store it,
  which meant a caller's bug survived every fake-backed test and only surfaced against real
  storage.
* **`find_by_canonical_url` returns the most recently created match**, `article_id` descending to
  break a tie — the same total order the `list_*` methods page in. Nothing makes a canonical URL
  unique, so without a stated rule the platform's deduplication key would answer differently per
  implementation. Whether the URL *should* be unique per owner is an article-service question and
  belongs to `v1-e04-t05`; the port only promises that the answer is deterministic.

`v1-e04-t08` added two lookups to `ArticleRepository`, and their rules are asserted here too:

* **`list_by_identifier` returns every match**, newest created first with the id breaking a tie,
  matched exactly as `ArticleIdentifiers` stores the value. It returns all of them rather than one
  because nothing makes a DOI unique (a search can register one work under two URLs), and which
  article a retrieval belongs to is `ArticleService`'s decision. An unknown identifier name is a
  `ValueError`.
* **`find_by_fetched_url` reads a publisher snapshot's `retrieved_url`**, or for a snapshot stored
  before that field existed its `canonical_url`, which then held the URL that answered. It never
  matches a USER_SUPPLIED snapshot, whatever URL it holds. The newest retrieval wins
  (`retrieved_at`, then `snapshot_id`, descending), and a snapshot whose article was deleted is
  passed over.

## Building entities for a contract

`debate_core.testing.builders` fills in complete, valid entities from a handful of keyword
arguments, with deterministic ids (`readable_id("CARD", 7)`) and timestamps. The contracts use it
throughout, and an adapter's own tests should too rather than restating a `Card`'s invariants.
