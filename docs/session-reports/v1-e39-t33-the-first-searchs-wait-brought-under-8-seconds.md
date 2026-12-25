# Session report: v1-e39-t33-the-first-searchs-wait-brought-under-8-seconds

| | |
|---|---|
| Task | `v1-e39-t33-the-first-searchs-wait-brought-under-8-seconds` — The first search after a cold start waits under ADR-0019's 8 seconds again |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t33-the-first-searchs-wait-brought-under-8-seconds.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t33-the-first-searchs-wait-brought-under-8-seconds.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t33-the-first-searchs-wait-brought-under-8-seconds` |
| Session status | PARTIAL: built and tested as ruled; dev's measurement (ac2) waits for the merge, two releases and a weekly run <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

The published search index is now one zstd object (index format 4, level 9) where it was gzip, and the
pilot's function no longer hashes the decompressed file. On today's real index, the finished code loads
in 1.7 to 1.8 s on the operator's Mac against 4.1 to 4.3 s for gzip. **On dev's function the first search
is estimated at 5.3 s, and 7.6 s with the cold start, against 11.0 s and 13.3 s today.** That is an
estimate with about 0.4 s to spare, and the index's growth, about 64 MB a week, would use that up in
about two weeks ([follow-up](#follow-up-work)). Only a round on dev after the merge can show that the wait
is under 8 s, so the Goal stays `InProgress`.

The function reads the old gzip indexes as well as the new one, so it is deployed first, then the weekly
run's image. Publishing still checks both digests.

## Proposal (before building)

### How it was measured, 2026-12-19

* **The object:** dev's current index, `ff205f4a3c8344b2`, the one `v1-e39-t32` measured:
  1,349,345,280 SQLite bytes, 500,731,041 gzip. The operator downloaded it and its digest matched.
* **Where:** dev's own function image (`debate-dev-tub:d1424f5a…`, arm64), on the operator's Mac, with
  `--network none` and `--cpus 1.16`, the share Lambda gives 2,048 MB. The PM named the run image; the
  function's image is the one that loads the index, so it was used for loading and the run image for
  compressing.
* **What ran:** the holder's download loop with another decoder in it
  ([the script](#the-benchmark-script)). Chunks arrive at 1,250 Mbps and each costs 1.8 ms of CPU, the
  function's own reading cost. The written file was held in memory, because the Docker disk made the same
  writes take 0.4 to 8.2 s. Three runs each, in rotated order. Every run's file had the manifest's
  sha256.

### The decoders

| Object and decoder | Object bytes | Decode, three runs (s) | Against today's gzip | Whole load, median (s) | Peak memory |
|---|---|---|---|---|---|
| gzip, zlib 1.2.11 (today) | 500,731,041 | 4.77, 4.86, 5.20 | 1 | 7.48 | 22 MiB |
| gzip, ISA-L (`isal` 1.9.1) | same object | 3.59, 3.65, 3.80 | 0.75 | 6.07 | 22 MiB |
| gzip, zlib-ng (`zlib-ng` 1.1.0) | same object | 2.61, 2.70, 2.94 | 0.56 | 4.88 | 21 MiB |
| zstd level 3 (`backports.zstd` 1.9.0) | 468,090,895 (-6.5%) | 1.26, 1.51, 1.57 | 0.31 | 4.16 | 26 MiB |
| **zstd level 9** (`backports.zstd`) | 411,339,470 (-17.9%) | 1.45, 1.65, 1.85 | 0.34 | 4.03 | 28 MiB |
| zstd level 9 (`zstandard` 0.26.0) | same object | 1.51, 1.51, 2.31 | 0.31 | 3.62 | 47 MiB |
| zstd level 12 (`backports.zstd`) | 404,252,225 (-19.3%) | 1.42, 1.44, 1.59 | 0.30 | 3.62 | 27 MiB |

The zstd levels and the two zstd packages are within each other's spread. Level 19 was dropped: it took
20.6 s for a 134 MB sample on 8 CPUs.

**Threads save less than `v1-e39-t32`'s table says** (its "up to 3.9 s"). The function has about 1.16
CPUs, and nearly all the load is CPU work. Two runs each, reading and hashing in one thread and writing
in another:

| | One thread | Threads | Saved |
|---|---|---|---|
| zstd level 9, both hashes | 4.03 s (median of 3) | 3.59, 3.25 s | about 15% |
| zstd level 9, object hash only | 3.08 s (one run) | 2.95, 2.93 s | about 5%: near the 2.6 s the download takes at the cap |
| zlib-ng, both hashes | 4.88 s (median of 3) | 4.28, 4.46 s | about 10% |

### What that means on the function (estimates)

Round two's parts (the mean of its two environments), with gunzip multiplied by the ratio above, and
reading and the object's hash by the object's size. Add 0.30 s for the query and the rest of the
request, and 2.28 s for the cold start. "Threads" takes 14% off the load.

| Change | First search | With the cold start | With the cold start, at 1.7 GB |
|---|---|---|---|
| Today | 11.0 s | 13.3 s | 16.1 s |
| zlib-ng | 8.0 s | 10.3 s | 12.2 s |
| zlib-ng, object hash only | 7.0 s | 9.3 s | 11.1 s |
| zlib-ng, object hash only, threads | 6.1 s | 8.4 s | not worked out |
| zstd level 9 | 6.3 s | 8.5 s | 10.1 s |
| **zstd level 9, object hash only** | **5.3 s** | **7.6 s** | 8.9 s |
| zstd level 9, object hash only, threads | 4.6 s | 6.9 s | not worked out |

**The risk in these figures:** the ratios come from this Mac's cores, not Lambda's. Counting the cold
start, the recommended row stays under 8 s while zstd takes up to 0.40 of gunzip's time. The three runs
gave 0.30 to 0.38, so the margin is thin (about 0.4 s). Without the cold start it holds up to 0.73. The
threads row is optimistic with one hash, where the benchmark saved about 5%, not 14%.

### The image, the build and the publish

* **The function's image:** `backports.zstd` is a 0.48 MB wheel (1.3 MB unpacked) on a 651 MB image, and
  imports in 14 ms. `zstandard` is 5.1 MB (21 MB unpacked). Both have arm64 Linux wheels for Python 3.12.
  `backports.zstd` has the standard library's own interface, so Python 3.14 can drop the package.
* **The weekly run:** compressing today's index at level 9 took 7.1 and 6.4 s on 8 CPUs, the run task's
  size, at a 517 MiB peak of its 32 GB. ADR-0020 records 93 s for gzip on an index of 834,973,696 bytes.
  Two runs gave the same bytes, and on October's index so did 3 and 8 workers, so a rebuild still gives
  the same object.
* **The publish path:** build, publish's own check and the holder change together. The upload and the
  download are 89 MB smaller.

### Reading old indexes during the switch

The index gets **format 4**: the same SQLite schema, with the object `search-index.sqlite.zst`. The new
function reads formats 1 to 3 as gzip and 4 as zstd. This uses rules already in place:

* `built_from` compares the format, so the next weekly run rebuilds and publishes format 4 even when no
  card changed. The format is in the SQLite file too, so the index gets a new id and the old one stays
  whole in its own directory.
* A function that does not know format 4 refuses it. An environment with an index loaded goes on serving
  it, and a new one answers "Search is not available". So **the function is deployed before any format 4
  index is published**, in each environment.
* Rolling the function back past this change needs a format 3 index. The runbook's rollback check
  changes from 3 to 4.
* An older `debate-research` cannot read a format 4 manifest, so the Mac's build is updated before it is
  used to publish.
* The earlier seasons' indexes stay gzip and load as they do today, until each is rebuilt.

### Questions for the PM

**Q1. Which compression?**
* (A) zstd, format 4. **Recommended.** It is the only choice estimated under 8 s with the cold start.
* (B) zlib-ng over today's object. No format change and no wait for a weekly run, but about 9.3 s with
  the cold start, and over 8 s without it when the index reaches 1.7 GB (8.8 s).
* (C) zlib-ng now and zstd after. Two deploys and two dependencies for a few days' gain.

**Q2. Which level and package?**
* (A) Level 9 with `backports.zstd`. **Recommended:** 18% smaller for 7 s of compression, and the
  standard library's interface.
* (B) Level 12: 7 MB smaller again. On October's index it took twice level 9's time (8.2 s against 4.0 s).
* (C) `zstandard` in place of `backports.zstd`: as fast, 16 times the size unpacked.

**Q3. Is the file's sha256 dropped on the function?** The review of `v1-e39-t32` says it is. ADR-0019
(c) 2 and 3 name both digests, so this confirms it.
* (A) Drop it on the function only. **Recommended**, for about 0.94 s. The object's sha256 is still
  checked against the pointer, the size against the manifest, and zstd's own checksum over the decoded
  bytes (its cost is in the figures above). Publish still checks both sha256s before anything is
  uploaded. What is lost: a cryptographic check that the function decoded and wrote the bytes it should
  have. Format 1 to 3 objects have gzip's CRC-32 in the checksum's place.
* (B) Keep both: about 8.5 s with the cold start.

**Q4. Are threads added now?** The same review adds them on top.
* (A) Not yet: build Q1 to Q3, measure on dev, and add threads only if the wait with the cold start is
  over 8 s. **Recommended**, because they save 0.1 to 0.6 s in the benchmark and make the refusal paths
  harder to get right.
* (B) Now, in the same change: more margin, and one deploy fewer if it is needed.

**Q5. What must be under 8 s?** `v1-e39-t32` judged the search request alone. Its review counted the cold
start.
* (A) The wait with the cold start, the classroom's case. **Recommended:** it is what the student waits.
* (B) The search request alone, with the cold start reported beside it.

**Q6. The scope.** The change needs more than `constraints.packages` lists:
* `debate_core.domain` (the format and the manifest) and `debate_core.integrations` (the writer, and the
  zstd adapter, so that the application layer imports no compression package);
* `packages/debate_cli` and `tests/smoke` (they name the gzip file);
* `docs/architecture` and `docs/guides`;
* `pyproject.toml` and `uv.lock`: the package joins `debate_core`'s `tub` extra, which the API and the CLI
  both install, and an import rule keeps it inside its adapter. The operator runs `uv lock`, which needs
  the network.

`uv.lock` is shared test ground, so `affected_tests.py` will select the whole suite and refuse to run it.
* (A) Widen the packages as listed. Run the affected set to the end before the lock commit, then hand
  over one whole-selection run under agreement 10. **Recommended.**
* (B) Widen them, and leave the whole selection to the pull request's `ci`.

**Q7. How does dev get its first format 4 index?** After the merge: the function's deploy to dev, then a
run-image release, then a publish.
* (A) The next weekly run publishes it, and round three is measured after that. **Recommended:** it is
  the normal path, as the spec says.
* (B) The operator starts an extra run of the cloud task, if the pilot's date cannot wait.

Prod follows the same order, by its own steps.

### The PM's rulings of 2026-12-19

* **Q1: A.** zstd, as index format 4.
* **Q2: A.** Level 9, with `backports.zstd`.
* **Q3: A.** The SQLite file's sha256 is dropped on the function only. ADR-0019 (c) 2 and 3 are amended to
  match. Publish still checks both digests.
* **Q4: A.** No threads unless dev measures over 8 s with the cold start. This changes the review of
  `v1-e39-t32`, which had added threads on top of the decoder.
* **Q5: A.** The 8 s target is the wait including the cold start.
* **Q6: A.** The scope is widened to `debate_core.domain`, `debate_core.integrations`,
  `packages/debate_cli`, `tests/smoke`, `docs/architecture`, `docs/guides`, `pyproject.toml` and `uv.lock`.
  The spec records it.
* **Q7: A.** The first format 4 index is the next weekly run's, after the function's deploy and the
  run-image release.
* The whole affected set runs to the end (`hard_stop.py 600 affected_tests.py --run --slow`) before the
  report and after any sync.

### The finished code on the real index, 2026-12-19

The index of the benchmark, through the writer and the holder as committed, on the operator's Mac
(no CPU limit, the object read from the disk). Two loads each:

| | Load (s) | Reading | Decompressing | Object sha256 | File writes |
|---|---|---|---|---|---|
| Format 3, gzip, 500,731,041 bytes | 4.31, 4.12 | 72, 48 ms | 3,529, 3,553 ms | 190, 192 ms | 520, 330 ms |
| Format 4, zstd, 411,339,469 bytes | 1.79, 1.70 | 40, 36 ms | 1,233, 1,244 ms | 152, 154 ms | 359, 268 ms |

Decompressing took 0.35 of gzip's time, against the benchmark's 0.34. Writing the object took 4.96 s.
Dev's real format 3 manifest, read and written back by the new model, gave the same bytes. The format 4
copy was made from format 3's file by changing its version number, and deleted afterwards.

### The benchmark script

Run as `python3 -I load_bench.py <object> <SQLite sha256> --codec <name> --rate 156250000 --recv-ms 1.8
--wheels <folder>`, in a container with `--network none --cpus 1.16 --memory 3500m --shm-size 700m --tmpfs
/tmp:size=1500m`.

<details><summary>load_bench.py</summary>

```python
"""One index load, as SearchIndexHolder._download does it, with another decoder or with threads.

The object is copied to /dev/shm first. The bucket is simulated: 1 MiB chunks arrive at RATE bytes/s with a
4 MiB receive window, and each costs RECV_MS of CPU (the function's own 'reading the object', round two).
Prints one JSON line of figures: no row of the index is read or printed.
"""

import argparse, ctypes, hashlib, json, os, queue, resource, shutil, sys, threading, time, zlib

MIB = 1024 * 1024
ap = argparse.ArgumentParser()
ap.add_argument("object")
ap.add_argument("sqlite_sha256")
ap.add_argument("--codec", required=True)
ap.add_argument("--mode", choices=["serial", "threads"], default="serial")
ap.add_argument("--no-file-sha", action="store_true")
ap.add_argument("--rate", type=float, default=0.0)
ap.add_argument("--recv-ms", type=float, default=0.0)
ap.add_argument("--wheels")
a = ap.parse_args()
if a.wheels:
    sys.path.insert(0, a.wheels)


class StockZstd:
    """libzstd.so.1 of the image through ctypes: a stand-in until a binding's wheel is here."""

    class Buf(ctypes.Structure):
        _fields_ = [("p", ctypes.c_void_p), ("size", ctypes.c_size_t), ("pos", ctypes.c_size_t)]

    def __init__(self):
        L = self.L = ctypes.CDLL("libzstd.so.1")
        L.ZSTD_createDStream.restype = ctypes.c_void_p
        L.ZSTD_DCtx_setParameter.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        L.ZSTD_decompressStream.argtypes = [ctypes.c_void_p] * 3
        L.ZSTD_decompressStream.restype = ctypes.c_size_t
        self.d = L.ZSTD_createDStream()
        L.ZSTD_DCtx_setParameter(self.d, 100, 27)
        self.out = ctypes.create_string_buffer(MIB)
        self.eof = False

    def feed(self, chunk):
        src = ctypes.create_string_buffer(chunk, len(chunk))
        i = self.Buf(ctypes.addressof(src), len(chunk), 0)
        while True:
            o = self.Buf(ctypes.addressof(self.out), MIB, 0)
            r = self.L.ZSTD_decompressStream(self.d, ctypes.byref(o), ctypes.byref(i))
            if self.L.ZSTD_isError(ctypes.c_size_t(r)):
                raise ValueError("zstd")
            if o.pos:
                yield ctypes.string_at(self.out, o.pos)
            self.eof = r == 0
            if i.pos == i.size and o.pos < MIB:
                return


class ZlibLike:
    def __init__(self, module):
        self.d = module.decompressobj(wbits=31)

    def feed(self, chunk):
        pending = chunk
        while pending:
            yield self.d.decompress(pending, MIB)
            pending = self.d.unconsumed_tail or self.d.unused_data

    @property
    def eof(self):
        return self.d.eof


class ZstandardLib:
    def __init__(self):
        import zstandard

        self.d = zstandard.ZstdDecompressor(max_window_size=1 << 27).decompressobj(write_size=MIB)

    def feed(self, chunk):
        yield self.d.decompress(chunk)

    @property
    def eof(self):
        return self.d.eof


class BackportsZstd:
    def __init__(self):
        from backports import zstd

        self.d = zstd.ZstdDecompressor(options={zstd.DecompressionParameter.window_log_max: 27})

    def feed(self, chunk):
        yield self.d.decompress(chunk, MIB)
        while not self.d.eof and not self.d.needs_input:
            yield self.d.decompress(b"", MIB)

    @property
    def eof(self):
        return self.d.eof


def make(codec):
    if codec == "zlib":
        return ZlibLike(zlib)
    if codec == "zlib-ng":
        from zlib_ng import zlib_ng

        return ZlibLike(zlib_ng)
    if codec == "isal":
        from isal import isal_zlib

        return ZlibLike(isal_zlib)
    return {"zstd-stock": StockZstd, "zstandard": ZstandardLib, "backports.zstd": BackportsZstd}[codec]()


shutil.copyfile(a.object, "/dev/shm/object")
os.sync()
size = os.path.getsize("/dev/shm/object")
parts = dict.fromkeys(["read", "object_sha", "decode", "file_sha", "write"], 0.0)
timer = time.perf_counter


def burn(ms):
    end = time.thread_time() + ms / 1000
    block = bytes(64 * 1024)
    while time.thread_time() < end:
        hashlib.sha256(block).digest()


def bucket():
    """Chunks at the rate, a 4 MiB window: the sender stops while four chunks wait unread."""
    arrived = timer()
    taken = []
    with open("/dev/shm/object", "rb", buffering=0) as f:
        n = 0
        while chunk := f.read(MIB):
            if a.rate:
                room = taken[n - 4] if n >= 4 else 0.0
                arrived = max(arrived, room) + len(chunk) / a.rate
                wait = arrived - timer()
                if wait > 0:
                    time.sleep(wait)
            if a.recv_ms:
                burn(a.recv_ms)
            taken.append(timer())
            n += 1
            yield chunk


objh, fileh, dec = hashlib.sha256(), hashlib.sha256(), make(a.codec)
out = open("/tmp/index.part", "xb")
t0, c0 = timer(), time.process_time()
if a.mode == "serial":
    mark = t0

    def lap(name):
        global mark
        now = timer()
        parts[name] += now - mark
        mark = now

    for chunk in bucket():
        lap("read")
        objh.update(chunk)
        lap("object_sha")
        for data in dec.feed(chunk):
            lap("decode")
            if not a.no_file_sha:
                fileh.update(data)
                lap("file_sha")
            out.write(data)
            lap("write")
        lap("decode")
else:
    q1, q2 = queue.Queue(4), queue.Queue(4)

    def reader():
        for chunk in bucket():
            objh.update(chunk)
            q1.put(chunk)
        q1.put(None)

    def writer():
        while (data := q2.get()) is not None:
            if not a.no_file_sha:
                fileh.update(data)
            out.write(data)

    ts = [threading.Thread(target=reader), threading.Thread(target=writer)]
    [t.start() for t in ts]
    while (chunk := q1.get()) is not None:
        for data in dec.feed(chunk):
            q2.put(data)
    q2.put(None)
    [t.join() for t in ts]
out.close()
total, cpu = timer() - t0, time.process_time() - c0
assert dec.eof, "not one whole stream"
hwm = next(int(l.split()[1]) for l in open("/proc/self/status") if l.startswith("VmHWM"))
check = hashlib.file_digest(open("/tmp/index.part", "rb"), "sha256").hexdigest()
print(
    json.dumps(
        {
            "codec": a.codec,
            "mode": a.mode,
            "file_sha": not a.no_file_sha,
            "object": size,
            "sqlite": os.path.getsize("/tmp/index.part"),
            "total": round(total, 2),
            "cpu": round(cpu, 2),
            **({k: round(v, 2) for k, v in parts.items()} if a.mode == "serial" else {}),
            "hwm_mib": hwm // 1024,
            "right_bytes": check == a.sqlite_sha256,
        }
    )
)
```

</details>

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-first-searchs-wait-brought-under-8-s` | Built; its dev measurement waits | Refactor first (the decoder behind a port, no behaviour change), then 101 tests red, then format 4 |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1, the ruled change built, tests first, integrity checks as ruled | PASS | Red: 101 failed, 304 passed at `bc98127`, against names that did nothing new. Green: every affected test, [below](#the-affected-set-and-the-checks). [The mutants](#the-tests-shown-to-fail) |
| ac2, the wait on dev's function after the deploy, under 8 s or the PM rules | NOT RUN | It needs the merge, the function's deploy, the run-image release and a weekly run, which are the operator's. [The steps](#operator-follow-ups) |
| Node: index load tests pass | PASS | `pytest packages/debate_api/tests packages/debate_core/tests -k "index_holder or cold or first_search"` → 79 passed in 18 s |

### The affected set and the checks

The selection is 520 of 876 test files, 13,396 fast tests and 43 slow ones. **All have passed, but not in
one 600-second run.** Two runs of the whole fast part were stopped at the limit with about 98% done, one
while another session was measuring on the Mac. Nothing hung: run in two parts, the same tests take 551 s.

| Part, each under `hard_stop.py 600` | Result |
|---|---|
| Fast, all but the next row: 459 files | 12,811 passed, **1 failed**, in 308 s |
| Fast, `tests/smoke` and `bucket_mode`: 61 files | 584 passed in 239 s |
| Slow tests: 9 files | 43 passed in 57 s |

The failure was `test_no_python_version_is_named_outside_the_one_declaration`: this task's text named a
Python version in three files. The text was reworded, in two comments and one document, and no code changed
after the run. Then `tests/architecture`, `tests/docs`, the codec's tests and `test_installation.py` were
run again: 575 passed. The two larger parts were not repeated alone: the whole selection below ran them.

**The whole selection, run by the operator on 2026-12-19 at `af56843`:** 26,597 passed, 2 xfailed and
**2 failed**, in 784 s. Both failures are on the operator's Mac and not in this task:

* `test_the_labeled_pr_subset_holds_the_baseline` and
  `test_nothing_committed_holds_a_plain_digest_of_a_corpus_file` read the parser's evaluation files, which
  are never committed, through a path list in the operator's home folder. The folder `LD Debate` is now
  called `LD-Debate`, so 13 of the list's 31 paths led nowhere.
* With a temporary copy of the list that had the new name, all 31 files were found and both tests passed,
  in 31 s. The copy was deleted. The operator corrected the list on 2026-12-21, and both tests pass with it.
* The branch changes nothing under `tests/evals` or in the parser.

| Check | Result |
|---|---|
| `ruff format --check .`, `ruff check .`, `uv run pyright` | clean, 0 errors |
| `lint-imports`, `check_thin_handlers.py` | 23 contracts kept; 79 handlers within 25 statements |
| `validate_specs.py` | OK: 760 files, 42 epics, 695 tasks, 23 releases |
| `check_links.py`, `docs_index.py --check-descriptions`, `check_command_blocks.py --base origin/dev` | all OK |
| `uv lock --check --offline` | the lock matches |

### The tests, shown to fail

* **Red run:** against a skeleton that only had the new names, 101 tests failed for what was missing: a
  gzip object where zstd was expected, a manifest without its zstd keys, a second hash, the old log line,
  a verdict without the cold start. Two of the 101 failed on a mistake in the test and were corrected
  (`BuiltSearchIndex` has no `sqlite`).
* **Mutants:** 21, each in its own copy, on the integrity rules. 19 were caught at first. The two that
  survived were real gaps, each now covered by a test and caught by its assertion:
  * *A format 3 index counted as unchanged.* The weekly cloud run starts from a manifest restored from
    the bucket, where the format check alone causes the rebuild. The test covered only a machine that
    still had the files. Without that check, no weekly run would have published format 4.
  * *Publish not comparing the object's digest.* The digest was still compared after the upload, so the
    pointer was safe, but the rule is to refuse before anything is uploaded.
* The mutant that dropped the function's object digest was caught only by a count of hashes. That digest
  is now the function's only tie to what publish checked, so it has a test of its own: a whole object of
  the right size under another digest is refused.

## Files changed

* **`debate_core.domain`:** `search_index.py`, format 4, the object's name by format, and a manifest that
  holds its own format's object and level and refuses the other's.
* **`debate_core.application`:** the new port `ports/search_index_object.py`; the holder (one hash, two
  sizes, the parts line); the publisher (both digests, by the port); the build; the weekly stage's wording.
* **`debate_core.integrations.local`:** the new `search_index_object.py`, the only module that names a
  compression library for the index; `search_index.py` writes through it.
* **`debate_api`, `debate_cli`:** the containers pass the decoder; `tub index`'s wording.
* **`debate_core.testing`:** a published index of any format, for tests.
* **`scripts/first_search_wait.py`:** reads both parts lines and judges the wait with the cold start.
* **Dependencies:** `backports.zstd` in `debate-core`'s `tub` extra, `uv.lock`, and an import contract that
  keeps it in `integrations.local`.
* **Docs:** ADR-0019 (c) 2, 3 and 7; the runbooks (a new *Moving the index to format 4*, the rollback
  check, the log lines); the data model and its schema; the guide; the store layout.
* **Tests:** beside each of these, with `tests/smoke`, `tests/scripts` and `tests/architecture`.

## Deviations from the spec

* **Three places outside the widened scope:** `tests/scripts` (the round script's own test),
  `tests/architecture` (the new contract's two probes) and `debate_core.testing` (the published index the
  tests share). Each is the test side of a file that is in scope.
* **The affected set was not run as one literal command.** `affected_tests.py` refuses to run while
  `pyproject.toml` or `uv.lock` has changed. The accepted plan was to set those files aside, but the smoke
  tests install the real CLI, which then lacks its zstd library. So the selection was computed from the
  committed tree before the lock's commit, and run by that script's own command and slow-test function
  with the final files in place. It was also split into parts, since it does not fit one 600-second run.
* **No threads**, as ruled. This changes `v1-e39-t32`'s review, which had added them.

## Decisions and assumptions

* **`gzip_bytes` keeps its name** in the run record, and so does `GZIP_BYTES_WARNING`. The record's schema
  is pinned and its history is read week on week. Both now mean the compressed object's bytes, and the
  texts say so.
* **The refusal `INDEX_DIGEST_MISMATCH` became `INDEX_SIZE_MISMATCH`**, since the size is what is checked.
* **The one hash applies to the old formats too**, so the function's deploy saves about a second before any
  format 4 index exists. Every format's publish checked both digests.
* **The object does not depend on the machine's cores:** zstd's threaded mode gives the same bytes with 1
  or 8 threads, and other bytes without it, so it is always on.

## Operator follow-ups

**Done, 2026-12-19:** the index object's download, the four decoder packages, and `uv lock`.

**Done, 2026-12-19:** the whole selection (working agreement 10, because `uv.lock` and `pyproject.toml`
changed), with [the result above](#the-affected-set-and-the-checks), and the downloaded index deleted.

**Done, 2026-12-21:** the evaluation's path list has the folder's new name. All 31 files are found, and the
two tests that failed in the whole selection pass on the operator's Mac.

**1. After the merge, in dev, in this order** (*Moving the index to format 4* in
[the runbook](../runbooks/evidence-search.md#moving-the-index-to-format-4)):

1. Deploy dev's function.
2. Release the run image that carries this task. Its format check must print `OK`.
3. Let the next Wednesday run publish format 4.
4. Measure a round of the first search after a cold start, and record it in
   [the table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start). Case (ii) with the cold
   start is judged against 8 s, and closes ac2. Over it, the PM rules on threads.

**2. Prod** takes the same order at its next promotion: the function first, then the run image.

## Follow-up work

* **The weekly size warning is at an old line.** It fires past 400,000,000 bytes of compressed object, and
  ADR-0019 moved that trigger to about 800 MB on 2026-11-05. Format 4's object is 411 MB, so every weekly
  run will go on warning. Raising the constant is the PM's call (E39).
* **The room this buys is small.** By the same estimate, the wait with the cold start passes 8 s at about
  1.46 GB of SQLite, and reaches 8.9 s at the weekly warning's 1.7 GB. The index grew from 0.84 GB on
  2026-10-22 to 1.35 GB on 2026-12-17, about 64 MB a week, so it reaches 1.46 GB in about two weeks from
  that date. Dev's round may already be near the line. The PM may want the next step (threads, or a
  smaller index) planned now.
* **The earlier seasons' indexes stay gzip** until each is rebuilt. They load with one hash fewer.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-21

**Notes:** Built as ruled 2026-12-19 (Q1–Q7 all A). Tests first (101 red), 21 mutants with the 2 survivors closed by new tests. Affected set passed in parts. The whole selection's 2 failures were local eval paths, fixed by the operator 2026-12-21. The deviations (three test-side dirs out of scope, split affected run under the lock exception) are accepted. ac2 stays open: deploy dev function -> release run image -> Wednesday run publishes format 4 -> measure the round with the cold start against 8 s. Over 8 s means threads. Follow-ups: (1) plan the next load-time step now, since the margin is about 0.4 s and growth of about 64 MB/week crosses 8 s in about 2 weeks; (2) raise GZIP_BYTES_WARNING to ADR-0019's about 800 MB.

### PM record, 2026-12-25: ac2 closed by a ruling, not by meeting 8 seconds

Not a review; nothing above is changed. Dev's round of 2026-12-24, on format 4 at 1,458,192,384 bytes of SQLite,
gave 8.00 s in case (i) and 7.69 s in case (ii), which is 10.07 s with the cold start. **The 8 s target was
missed.** The
figures are in [the table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start). ac2 asks for the
figure recorded and, over 8 s, for the PM's ruling on what follows. The ruling: format 5, `v1-e39-t35`, carries the
fix, and threads are not added here. The Goal is Succeeded on that ruling. The student pilot now waits on
`v1-e39-t35`'s measurement instead of this one.
