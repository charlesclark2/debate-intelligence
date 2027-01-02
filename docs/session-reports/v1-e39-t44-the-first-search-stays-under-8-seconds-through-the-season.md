# Session report: v1-e39-t44-the-first-search-stays-under-8-seconds-through-the-season

| | |
|---|---|
| Task | `v1-e39-t44-the-first-search-stays-under-8-seconds-through-the-season` — The first search after a cold start stays under 8 seconds through the season |
| Spec | [`plan_specs/v1/e39-evidence-search-pilot/t44-the-first-search-stays-under-8-seconds-through-the-season.yaml`](../../plan_specs/v1/e39-evidence-search-pilot/t44-the-first-search-stays-under-8-seconds-through-the-season.yaml) |
| Epic / release | `v1-e39-evidence-search-pilot` / `v1.7` |
| Branch | `task/v1-e39-t44-the-first-search-stays-under-8-seconds-through-the-season` |
| Session status | PARTIAL: the ruled change is built and tested; the two rounds of ac3 are the operator's <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**PARTIAL: the ruled change is built. What is left is the operator's: the applies, the deploys and one round on dev
and one on prod (ac3).** The Goal stays `InProgress`, so this merges with `--partial`.

* **The download** reads the object over four connections, with hashing and writing on threads of their own. Against
  the stand-in server at 4,096 MB it loads today's size in **2.64 s**, as the prototype does (2.64 s in the same runs).
* **The function's memory** is 4,096 MB, one value for dev and prod. The quota was still 1,250 Mbps at the last commit.
* **The cold start** builds its services in about 250 ms here, where it took about 500.
* **The log line** ends with the speed the object arrived at, and `first_search_wait.py` judges it against your ruling.
* **Every integrity check stays,** and no search result changes.

**Expected on dev:** about 5.0 s with the cold start, at prod's size of 2027-01-01. That is an estimate. Whether
4,096 MB really gets 152 MB/s is what dev's round settles.

**The cost is smaller than the proposal said:** about $0.13 a month more at measured use, and inside the free tier.

## The PM's rulings (2027-01-01)

On the proposal below (`1572a80`): **1 A, 2 A, 3 A, 4 A, 5 yes, 6 A, 7 A**, with these changes.

* A request never names the object's version. It uses `If-Match` with the first answer's entity tag, and the role
  doesn't change.
* 4,096 MB, or 5,120 if the quota reads 3,000 before the last commit. It did not.
* Back to the PM: dev's round over 6.0 s with the cold start, or the object under 130 MB/s (160 at 5,120).
* The load that starts with the app and the shared dictionary: not now.

**The read-only check (Q5), by the operator,** 30 days to 2027-01-01. It replaces the assumed use in the proposal's costs:

| Function | Memory | Requests | Running time | Cost at 2,048 MB | At 4,096 MB |
|---|---:|---:|---:|---:|---:|
| `debate-dev-tub` | 2,048 MB | 6,728 | 3,122,488 ms | $0.10 | $0.21 |
| `debate-prod-tub` | 2,048 MB | 2,350 | 892,696 ms | $0.03 | $0.06 |
| **Both** | | 9,078 | 4,015,184 ms | **$0.13** | **$0.27** |

The quota `L-14320ECE` read 1,250 Mbps; 3,000 was requested that day and is pending. The costs are upper bounds: x86's
price, and the running time taken as unchanged. The account's free 400,000 GB-seconds cover both (16,061 at 4,096 MB).

## What was built

**The download.** `S3SearchIndexSource.stream_object` asks for 8 MiB ranges over four connections and hands the bytes on
in order. The holder's `_download` decompresses on its own thread, with the hash and the writes each on another. The
card half and the season indexes go through the same code.

**When something fails.** Whatever fails, the threads and connections end first, then the file is deleted, then the error
leaves `_download`. Two limits are worth knowing:

* **Memory: about 80 MiB at most,** stated in both docstrings. The source holds seven pieces (56 MiB) and each step's
  queue eight chunks of a megabyte. In the container the process's peak grew by 44 MiB during a load.
* **A stalled connection is waited for.** Python can't interrupt a read, so the function's S3 client now gives up sooner:
  five seconds to connect, ten for the next byte, three tries. Before, it was boto3's minute and five tries, past the
  function's 30 seconds. This applies to the tub's S3 client alone.

**Built code beside the prototype,** same made-up file and object (sha256 `87d75444…`), 86 MB/s a connection and 156 MB/s
in all:

| At 4,096 MB | Built, load (s) | Prototype, same runs (s) | Prototype, in the proposal (s) |
|---|---:|---:|---:|
| Full CPU share | 2.61, 2.63, 2.64, 2.72 | 2.60, 2.64, 2.64, 2.69 | 2.61 |
| Half the CPU share | 2.60, 2.61, 2.62 | 2.60, 2.65 | 2.63 |

Its new log figure read 148 to 154 MB/s at the 156 the server was set to. An earlier set of five runs is left out: the
Mac was under other load (built 2.80 to 4.03 s, prototype 2.64 and 3.03 s).

| The cold start at 4,096 MB, eight starts each, taken in turn | Today's code | Built |
|---|---:|---:|
| Build the services, best | 502 ms | 248 ms |
| Build the services, median | 737 ms | 312 ms |

The Mac was busy in some of those starts, so the best ones are the fairer pair. The prototype went from 516 to 242. The
Cognito and audit-log clients are still built at the start, because sign-in needs them.

The made-up file, its object and the October index rebuilt as format 5 were deleted afterwards, with the stand-in's
container and network.

## Proposal (before building)

Sizes below are the **search half's SQLite bytes** unless a line says otherwise. Prod's today is 574,865,408 bytes,
from a 393,212,847-byte object (index `4243dbe4c484b089`, the week of 2026-12-29).

### 1. Why the estimate was 2.3 s too low

`v1-e39-t35` said 5.02 s for 528 MB. Growth to 575 MB explains 0.20 s. The other 2.05 s is the method:

| Part (ms) | `v1-e39-t35`'s method at today's size | Prod, 2027-01-01, case (ii) | Off by | Why |
|---|---:|---:|---:|---|
| Cold start | 2,280 | 2,504 | +224 | The app has grown since round two |
| Manifest and open | 76 | 29 | -47 | |
| **Reading the object** | 696 | 1,776 | **+1,080** | It was scaled by size from a round where slow gunzip hid the wait for the bucket |
| **unzstd** | 880 | 1,592 | **+712** | It used the Mac's zstd-to-gzip ratio, 0.34. On the function the ratio is 0.57 |
| Object sha256 | 341 | 285 | -56 | |
| File writes | 653 | 861 | +208 | Writes cost 1.1 ms per MB in round two and 1.4 to 1.5 in every round since |
| Query and the rest | 300 | 229 | -71 | |
| **Total** | **5,226** | **7,276** | **+2,050** | |

**The missing idea: bytes arrive while the function works.** When unpacking was slow, each chunk was already
waiting, so *reading the object* looked cheap. Format 5 halved the work, and the function now waits for the bucket.

**The bandwidth was misread.** The quota reads 1,250 Mbps, but AWS gives a function a share that
[grows with its memory](https://aws.amazon.com/about-aws/whats-new/2026/08/aws-lambda-network-bandwidth/): 625 Mbps
at 2 GB, up to 3,000 at 10 GB. A 2,048 MB function never gets 1,250.
[One published test](https://dev.classmethod.jp/en/articles/lambda-network-bandwidth-3000mbps/) (arm64, same-region
bucket, quota raised) measured 689 Mbps on one connection at 2,048 MB, which is 86 MB/s. Prod's two loads ran at 84
and 87 MB/s. `v1-e39-t35`'s own table did give the floor at 625 Mbps, 4.5 s for its slightly smaller object, but the
estimate didn't use it.

**The corrected method.** A load takes the longer of two things, plus 0.06 s:

* the function's own work: 2.87 ms per MB of SQLite to unzstd (5.06 to gunzip), 1.41 to write (1.13 in round two),
  and 2.55 per MB of object to receive and hash;
* the object's size divided by what the connection delivers.

| Round | Own work (s) | One connection at 86 MB/s (s) | Predicted load | Measured | Corrected method | `v1-e39-t35`'s method |
|---|---:|---:|---:|---:|---:|---:|
| 2, 2026-12-17, (i) and (ii) | 10.63 | 5.88 | 10.63 | 10.82, 10.58 | -2%, +1% | fitted to it |
| Prod, 2026-12-28 | 10.19 | 5.88 | 10.19 | 10.53 | -3% | -7% |
| 3, 2026-12-25, (i) and (ii) | 7.44 | 5.26 | 7.44 | 7.66, 7.45 | -3%, 0% | -29%, -27% |
| **Prod, 2027-01-01, (i) and (ii)** | 3.52 | 4.63 | 4.63 | 4.72, 4.54 | **-2%, +2%** | **-44%, -42%** |

Round 1 logged no parts, so it can't be checked. The work figures are fitted to rounds 2 and 3, so only the last
row is a real test: nothing in it was fitted to that round, and the 86 MB/s is someone else's measurement.

### 2. What was measured here, and how it carries over

* **The index.** This Mac holds no index of today's size, and nothing was fetched. It holds dev's of 2026-10-22
  (`f29b81c276dd67c5`, 50,434 documents, format 1). The repository's writer rebuilt it as format 5: a search half of
  328,339,456 bytes and a 225,799,623-byte object, 0.688 of it, where prod's is 0.684.
* **Today's size is made up:** that search half followed by part of itself again, to exactly 574,865,408 bytes. Its
  object is 400,813,981 bytes, 2% larger than prod's.
* **Where.** The function's own image, arm64, in Docker, with the CPU share Lambda gives each memory size. A stand-in
  server on a private network served the object over TLS at a set speed. The code was this branch's, with the real
  download step.
* **The check on the set-up.** At 86 MB/s the committed code took 4.79 and 4.68 s here, against 4.54 and 4.72 s on
  prod.
* **Carrying figures over.** Network time carries over as it is, because the speed is set. CPU doesn't: prod's load
  needs about 3.45 s of CPU, and this Mac used 1.3 to 2.3 s in the prototype's runs. So each run was repeated at half
  the CPU share.

| A scratch prototype: four connections, and hashing and writing on their own threads | Load, full share (s) | Load, half share (s) |
|---|---:|---:|
| 2,048 MB, 101 MB/s | 4.01 | 4.35 |
| 3,072 MB, 140 MB/s | 2.90 | 2.97 |
| 4,096 MB, 156 MB/s | 2.61 | 2.63 |
| 5,120 MB, 217 MB/s | 1.88 | 1.89 |
| Threads on one connection, 2,048 MB, 86 MB/s | 4.72 | |
| The committed code at 4,096 MB, still 86 MB/s | 4.74 | |

### 3. The cold start, 2.5 s on prod

Medians of five starts in the container, files already in memory:

| Step | Here (ms) | What it is |
|---|---:|---|
| Python starts | 80 | |
| Import uvicorn | 46 | |
| Import the app | 578 | About 1,160 modules. FastAPI with pydantic is the largest single part, about 110 ms. The rest is spread thin over our own modules |
| Build the services | 405 | Eight AWS clients, each loading its own definitions: about 255. Two parameters read one after the other: 120. The parser and small files: about 20 |
| Build the routes | 34 | |
| The server answers `/healthz` | 22 | |
| **Total** | **1,150** | 1,140 to 1,290. The very first start, with no file in memory, took 3,100 |

* **Ours: at least 2.0 s of the 2.5.** The adapter logs a notice when the app isn't ready after 2,000 ms, and on
  2026-12-28 it did so once for each of the three new environments. So the same steps run about 1.8 times slower there.
* **Lambda's and the adapter's: at most about 0.5 s.** Lambda also reads the image's files on first use, which falls
  inside our steps and can't be separated here.
* **More memory doesn't shorten it.** At 4,096 MB's share the total was the same, because importing uses one thread.
* **What can go:** one shared AWS session, and building the clients that sign-in and search don't use only when they are
  needed. Here that cut *Build the services* from about 515 to 240 ms in a side-by-side run. On the function that is
  about **0.4 s**, give or take 0.1. Cutting imports further means splitting modules across the app for perhaps
  another 0.2 s, so it isn't proposed.

### 4. The options

**The growth rates, all as the search half's.** The 64 and 80 MB a week were format 4's whole file, and the search half
is 0.391 of that (528,052,224 of 1,349,345,280):

| Rate | Search half, MB a week | Size on 2027-06-20 |
|---|---:|---:|
| The last two weeks, averaged | 23 | 1.15 GB |
| 64 MB of format 4 | 25 | 1.19 GB |
| 80 MB of format 4, the fall's average | 31 | 1.34 GB |
| *The week to 2026-12-23 alone* | *43* | *1.62 GB* |

**23 is the average of one busy week and one holiday week.** Format 4's file grew 109 MB in the week to 2026-12-23,
which is 43 of the search half, and only about 4 the week after. January may look more like 31 to 43 than 23.

**The speeds.** AWS's line gives 115 MB/s at 3,072 MB, 152 at 4,096 and 189 at 5,120. The published test measured more:
140 at 3,072 and 217 at 5,120. The tables use AWS's line. Our 1,250 Mbps quota is 156 MB/s, so 4,096 MB uses nearly
all of it, and 5,120 needs a larger quota, which is free.

Waits include the cold start and are for a search that is a new environment's first request:

| Option | Today (s) | 8 s at (GB) | Date at 23 / 25 / 31 MB a week | At 43 | Wait on 2027-06-20 at 23 / 31 (s) | $ a month, more than now |
|---|---:|---:|---|---|---:|---:|
| Nothing | 7.3 | 0.67 | 01-26 / 01-24 / 01-19 | 01-13 | 11.8 / 13.3 | 0 |
| (1) 3,072 MB alone | 7.3 | 0.66 | 01-24 / 01-22 / 01-17 | 01-12 | 11.9 / 13.5 | 0.18 |
| (1) 4,096 MB alone | 7.2 | 0.69 | 02-01 / 01-29 / 01-23 | 01-17 | 11.6 / 13.0 | 0.36 |
| (1) 5,120 MB alone | 7.0 | 0.72 | 02-11 / 02-08 / 01-31 | 01-22 | 11.1 / 12.5 | 0.55 |
| (2) Threads alone, one connection | 7.3 | 0.66 | 01-24 / 01-22 / 01-17 | 01-12 | 11.9 / 13.4 | 0 |
| (2) Threads and four connections, 2,048 MB | 7.1 | 0.71 | 02-09 / 02-07 / 01-30 | 01-21 | 11.0 / 12.3 | 0 |
| (1)+(2) at 3,072 MB | 6.2 | 0.87 | 03-28 / 03-23 / 03-06 | 02-16 | 9.7 / 10.8 | 0.18 |
| **(1)+(2) at 4,096 MB** | **5.4** | **1.15** | **06-20 / 06-09 / 05-08** | 04-03 | 8.0 / 8.9 | **0.36** |
| (1)+(2) at 5,120 MB, quota raised | 4.9 | 1.43 | 09-12 / 08-27 / 07-09 | 05-20 | 7.0 / 7.7 | 0.55 |
| (3) Shorter cold start alone | 6.9 | 0.72 | 02-10 / 02-07 / 01-30 | 01-22 | 11.4 / 12.9 | 0 |
| **(1)+(2)+(3) at 4,096 MB** | **5.0** | **1.24** | **07-17 / 07-04 / 05-28** | 04-18 | 7.6 / 8.5 | **0.36** |
| (1)+(2)+(3) at 5,120 MB, quota raised | 4.5 | 1.54 | 10-15 / 09-27 / 08-03 | 06-07 | 6.6 / 7.3 | 0.55 |
| (4) One environment kept ready, 2,048 MB | about 0.2 for one student, 7.3 for the next | never for that one; 0.67 for the next | 01-26 / 01-24 / 01-19 for the next | 01-13 | 11.8 / 13.3 for the next | 17.50 to 21.90 |
| (5) Load started with the app, added to (1)+(2) at 4,096 MB | 4.4 | 1.37 | 08-26 / 08-11 / 06-26 | 05-10 | 7.0 / 7.9 | 0.36 and a little more |

Dates are in 2027, counted from 2026-12-30. The row for four connections at 2,048 MB uses the published test's 101 MB/s,
because prod already runs faster than AWS's line there.

**(5), the option the spec doesn't name,** starts the index load in the background as the app starts, so the two overlap.
Here it saved 0.8 s of 4.2; about 1.0 s is assumed on the function. It has a real cost: an environment that only serves
sign-in would also fetch the index, and Lambda freezes an environment between requests, so a half-finished load must be
able to resume.

**Smaller objects help again,** now that the network is the limit. A shared dictionary for the card text made those rows
21% smaller, about 10% off the object, or 0.25 s at 4,096 MB. It needs a format 6, so it is a later step.

| Option | Code | Terraform | Weekly swap of the index | Card half | A class searching at once |
|---|---|---|---|---|---|
| (1) | None | `function_memory_mb`, its test and ADR-0019 (a) 1 | As today alone; 2.6 s instead of 4.5 with (2) | As the swap | Helps each student the same: each new environment has its own bandwidth |
| (2) | The holder's download step, a ranged read in the bucket adapter, the parts log line and `first_search_wait.py` | None: a ranged read is the same `s3:GetObject` | Faster only with four connections | The same code, so faster too | As (1) |
| (3) | The client builders and `container.py` | None | None | None | As (1) |
| (4) | The index loaded before the environment is ready; the deploy script publishes a version and moves an alias | An alias, its function URL and permissions, and the provisioned setting | The ready environment still pays it, in one student's request | Still loaded on the first card | **Helps one student.** Everyone else starts cold |
| (5) | The container starts the load; a load that can resume | None | None | None | As (1) |

**Integrity and results.** No option changes a search result, and every check stays: the object's sha256, both sizes, and
zstd's checksum, all before the file is opened. With four connections the pieces are hashed and unpacked in order, and
each request names the object's version, so pieces of two objects can't mix.

*(Corrected 2027-01-01 by the PM's ruling.)* No request names a version: S3 then asks for `s3:GetObjectVersion`, which the
function's role leaves out on purpose. Each request after the first sends `If-Match` with the first answer's entity tag,
which `s3:GetObject` allows. Another tag is refused (412), and the load ends with nothing left on disk.

**The costs.** *(Replaced 2027-01-01 by the operator's measured use, [above](#the-pms-rulings-2027-01-01).)*

* **Use:** the repository holds no month of measured use. Its only counts are 7 searches in the coach's checks of
  2026-12-28 and 2 in the round of 2027-01-01. So this uses ADR-0019 (g)'s assumption for both environments: 40,000
  requests of 0.25 s and 300 cold loads a month.
* **Price:** $0.0000166667 per GB-second, from [AWS's page](https://aws.amazon.com/lambda/pricing/), read 2027-01-01.
  That is the x86 price, used as an upper bound as the ADR does; arm64 is reported at 20% less, but AWS's arm64 table
  didn't load.
* **Result:** $0.41 a month at 2,048 MB, $0.59 at 3,072, $0.77 at 4,096 and $0.96 at 5,120. All are inside the free
  400,000 GB-seconds (24,400 now, 46,500 at 4,096), so the bill stays $0 unless other functions use that up.
* **Four connections** also mean about 50 bucket reads a load where there was one, about 14,000 more a month. They
  weren't priced; ADR-0019 (g) puts 6,000 at well under a cent.
* **(4)** is 2 GB held for a whole month at $0.0000041667: $21.90, or about $17.50 if arm64 is 20% less. That is 4 to 6%
  of the $400 total, for each environment of the app, and the free tier doesn't apply to it. At 4,096 MB it doubles.

### 5. Recommendation

1. **Build (2) with four connections, (1) at 4,096 MB and (3)'s client change as one change.** About 5.0 s today. It
   reaches the aim at 23 and 25 MB a week, and falls about three weeks short at 31 (2027-05-28).
2. **Ask AWS for the 3,000 Mbps quota now.** It is free, and the last request took four days. It changes nothing at
   4,096 MB or costs, and makes 5,120 MB a one-value change.
3. **If growth runs at 31 MB a week or more, go to 5,120 MB** (2027-08-03 at 31). At 43 MB a week even that reaches 8 s
   on about 2027-06-07, and (5) is the next step.

**The figure that shows it isn't enough:** dev's first round at 4,096 MB. About 5.0 s and a load of 2.7 s are expected
at today's size. If the object arrives at **under 130 MB/s over the load**, the bandwidth isn't what AWS's line says, and
the 2027 dates above don't hold.

**What is least certain:** that an account with a 1,250 Mbps quota gets 152 MB/s at 4,096 MB. Only the round settles it.

### A read-only check for the PM to rule on (Q5)

*(Run by the operator on 2027-01-01, by ruling 5.)* **Not to be run until the PM says so.** It settles two doubts: that the quota still reads 1,250, and how much the app is
really used. It changes nothing and prints only numbers.

**Operator command** (expected runtime under a minute; read-only)
Where: your Mac, anywhere
```bash
cd "${HOME}"; B="$(date -u -v-30d +%Y-%m-%dT%H:%M:%SZ)"; E="$(date -u +%Y-%m-%dT%H:%M:%SZ)"; echo "quota Mbps: $(aws service-quotas get-service-quota --profile debate-admin --region us-east-1 --service-code lambda --quota-code L-14320ECE --query Quota.Value --output text --no-cli-pager)"; for F in debate-dev-tub debate-prod-tub; do echo "${F} memory MB: $(aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name "${F}" --query MemorySize --output text --no-cli-pager)"; for M in Invocations Duration; do echo "${F} ${M}, 30 days: $(aws cloudwatch get-metric-statistics --profile debate-admin --region us-east-1 --namespace AWS/Lambda --metric-name "${M}" --dimensions "Name=FunctionName,Value=${F}" --start-time "${B}" --end-time "${E}" --period 2592000 --statistics Sum --query 'sum(Datapoints[].Sum)' --output text --no-cli-pager)"; done; done
```
Success looks like seven lines: `quota Mbps: 1250.0`, then for each function its memory (`2048`), its requests and its
milliseconds of running time.

### Questions for the PM

1. **Which change?** (A) Four connections with threads, 4,096 MB and the cheaper client building, as one change.
   (B) The same without the cold-start part. (C) Four connections at 2,048 MB first, memory later. (D) One environment
   kept ready. **Recommended: A.** C gains 0.2 s, and D helps one student for about $20 a month.
2. **Which growth rate must the aim hold at?** (A) 23 MB a week, with 5,120 MB as the planned next step. (B) 31 MB a week,
   which means 5,120 MB from the start. **Recommended: A.** January's weekly runs will show the rate before it matters.
3. **Ask for the 3,000 Mbps quota now?** (A) Yes, by the operator. (B) Only when it is needed. **Recommended: A.**
4. **What sends this back to you?** (A) Dev's round at 4,096 MB is over 6.0 s with the cold start, or the object arrives
   at under 130 MB/s. (B) Only a round over 8 s. **Recommended: A,** so a wrong bandwidth shows before prod.
5. **May the operator run the read-only check above?** (A) Yes, before building. (B) No. **Recommended: A.**
6. **The parts log line.** With overlapping steps the parts no longer add up to the load. (A) Keep each step's own time,
   add the object's MB/s over the load, and change `first_search_wait.py` and the runbook to match. (B) Log the total
   only. **Recommended: A,** because the parts are what explained this miss.
7. **Keep (5) and the shared dictionary for later?** (A) Yes, each as its own task if a round calls for it. (B) Build (5)
   now. **Recommended: A.** (5) is the one option that makes sign-in fetch the index.

### The scripts

Kept outside the repository, except the two a reader needs to check the figures. The copies of card text made for the
measurement (the October index as format 5 and the made-up file) were deleted on 2027-01-01, with the stand-in
containers. The October index itself was only read.

<details><summary>model.py: the corrected method, every date and every cost</summary>

```python
"""Corrected estimate. Sizes: the SEARCH HALF's SQLite bytes; object = 0.684 of them (393,212,847 / 574,865,408)."""

from datetime import date, timedelta

S0 = 574.865408
R = 393.212847 / S0
COLD, REST, FIX = 2.504, 0.229, 0.03
D0 = date(2026, 12, 30)
END = date(2027, 6, 20)
CPU = 6.0e-3  # s per MB of search half: decode 2.83, write 1.50, and sha 0.73 + reading 1.8 per object MB (x0.684)
G = {"23": 23.4, "25.0 (64)": 25.0, "31.3 (80)": 31.3, "42.6": 42.6}


def check():
    rows = [
        ("r2 i", 1349.3, 500.7, 5.06, 1.13, 0.70, 47.9, 10.82),
        ("r2 ii", 1349.3, 500.7, 5.06, 1.13, 0.70, 47.9, 10.58),
        ("prod 12-28", 1349.3, 500.7, 5.06, 1.5, 0, 0, 10.53),
        ("r3 i", 1458.2, 446.8, 2.87, 1.41, 0, 0, 7.66),
        ("r3 ii", 1458.2, 446.8, 2.87, 1.41, 0, 0, 7.45),
        ("01-01 i", 574.9, 393.2, 2.87, 1.41, 0, 0, 4.72),
        ("01-01 ii", 574.9, 393.2, 2.87, 1.41, 0, 0, 4.54),
    ]
    for n, s, o, d, w, fs, _, m in rows:
        t = FIX + 0.03 + (d * s + w * s + fs * s + (0.75 + 1.8) * o) / 1000
        net = FIX + 0.03 + o / 86
        print(
            f"{n:11} own work {t:5.2f}  stream {net:5.2f}  predicted {max(t, net):5.2f}  measured {m:5.2f}  {100 * (max(t, net) / m - 1):+.0f}%"
        )


def load(s, rate, vcpu, thr, extra):
    c = CPU * s
    return FIX + extra + max(s * R / rate, c / vcpu if thr else c)


def row(n, rate, vcpu, thr, extra, cold=COLD):
    f = lambda s: cold + REST + load(s, rate, vcpu, thr, extra)
    lo, hi = 100, 9000
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < 8 else (lo, m)
    ds = [str(D0 + timedelta(weeks=(lo - S0) / g)) for g in G.values()]
    end = [f"{f(S0 + g * (END - D0).days / 7):.1f}" for g in G.values()]
    print(
        f"{n:50} today {f(S0):4.2f}  8 s at {lo / 1000:4.2f} GB | "
        + " ".join(ds)
        + " | at 06-20 "
        + " ".join(end)
    )


check()
print("rates", list(G))
print({k: round(S0 + g * (END - D0).days / 7) for k, g in G.items()})
row("today", 86.9, 1, 0, 0)
row("1: 3,072 one thread", 86, 1, 0, 0)
row("1: 4,096 one thread", 89.5, 1, 0, 0)
row("1: 5,120 one thread", 94, 1, 0, 0)
row("2 alone, one stream", 86.9, 1.16, 1, 0.05)
row("2 alone, ranges, low (78)", 78, 1.16, 1, 0.4)
row("2 alone, ranges, 101", 101, 1.16, 1, 0.4)
for m, lo, hi, v in (
    ("3,072", 115, 140, 1.74),
    ("4,096", 152, 156, 2.32),
    ("5,120 (quota raised)", 189, 217, 2.89),
):
    row(f"1+2 {m} low", lo, v, 1, 0.05)
    row(f"1+2 {m} high", hi, v, 1, 0.05)
    row(f"1+2+3 {m} low", lo, v, 1, 0.05, COLD - 0.4)
row("3 alone", 86.9, 1, 0, 0, COLD - 0.4)
row("1+2 4,096, load starts with the app (-1.0)", 152, 2.32, 1, 0.05, COLD - 1.0)
row("1+2+3 4,096, load starts with the app", 152, 2.32, 1, 0.05, COLD - 1.4)
print("cost")
for g in (2, 3, 4, 5):
    gs = g * (40000 * 0.25 + 300 * {2: 7.3, 3: 6.3, 4: 5.4, 5: 4.9}[g])
    print(
        g,
        "GB",
        round(gs),
        "GB-s",
        round(gs * 0.0000166667, 2),
        "x86",
        round(gs * 0.0000133334, 2),
        "arm | one provisioned",
        round(g * 2628000 * 0.0000041667, 2),
        "x86",
        round(g * 2628000 * 0.0000041667 * 0.8, 2),
        "arm -20%",
    )
```

</details>

<details><summary>load.py: the committed download step and the prototype, against the stand-in server</summary>

```python
"""args: mode:conn:rate[:streams] ... ; mode 'now' is the committed holder's own _download; 'pipe' the scratch prototype."""

import sys, os, time, json, hashlib, threading, queue, collections, ssl, urllib.request
from pathlib import Path
from types import SimpleNamespace as NS
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, UTC
from botocore.config import Config
import boto3
from debate_core.application import search_index_holder as H
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.s3 import S3SearchIndexSource

SIZE = int(os.environ["OBJ"])
OUT = 574865408
SHA = os.environ["SHA"]
MIB = 1 << 20
RANGE = 8 * MIB
cl = boto3.client("s3", config=Config(max_pool_connections=16, s3={"addressing_style": "path"}))
ctx = ssl.create_default_context(cafile="/tls/c.pem")
d = Path("/tmp/x")
d.mkdir(exist_ok=True)
hold = H.SearchIndexHolder(
    S3SearchIndexSource(bucket="b", client=cl),
    directory=d,
    open_reader=None,
    object_decoder=object_decoder,
    clock=lambda: datetime.now(UTC),
)
pub = H._PublishedHalf(
    "reports/tub/search/today.zst", SHA, NS(published_object=NS(bytes=SIZE), sqlite_file=NS(bytes=OUT))
)


def now(n):
    p = H._LoadParts()
    f = d / "a.sqlite"
    t = time.perf_counter()
    hold._download("x", pub, 5, f, p)
    s = time.perf_counter() - t
    f.unlink()
    return s, [round(x) for x in p.milliseconds()]


def pipe(streams):
    """ranges fetched in parallel, taken in order; this thread hashes and decodes; one thread writes"""
    t = time.perf_counter()
    stop = threading.Event()

    def get(i):
        a = i * RANGE
        b = min(a + RANGE, SIZE) - 1
        r = cl.get_object(Bucket="b", Key="reports/tub/search/today.zst", Range=f"bytes={a}-{b}")["Body"]
        out = []
        while c := r.read(MIB):
            out.append(c)
        return out

    def one():
        r = cl.get_object(Bucket="b", Key="reports/tub/search/today.zst")["Body"]
        while c := r.read(MIB):
            yield c

    f = d / "b.sqlite"
    w = queue.Queue(16)
    hq = queue.Queue(16)
    h = hashlib.sha256()
    n = [0]

    def wr():
        with f.open("xb") as o:
            while (x := w.get()) is not None:
                n[0] += o.write(x)

    def ha():
        while (x := hq.get()) is not None:
            h.update(x)

    def chunks():
        if streams == 1:
            q = queue.Queue(32)

            def rd():
                for c in one():
                    q.put(c)
                q.put(None)

            threading.Thread(target=rd).start()
            while (c := q.get()) is not None:
                yield c
            return
        N = (SIZE + RANGE - 1) // RANGE
        with ThreadPoolExecutor(streams) as ex:
            dq = collections.deque()
            i = 0
            while i < N or dq:
                while i < N and len(dq) < streams + 2:
                    dq.append(ex.submit(get, i))
                    i += 1
                yield from dq.popleft().result()

    T = [threading.Thread(target=wr), threading.Thread(target=ha)]
    [x.start() for x in T]
    dec = object_decoder(5)
    for c in chunks():
        hq.put(c)
        for x in dec.decode(c):
            w.put(x)
    w.put(None)
    hq.put(None)
    [x.join() for x in T]
    assert h.hexdigest() == SHA and n[0] == OUT and dec.finished
    s = time.perf_counter() - t
    f.unlink()
    return s, []


for a in sys.argv[1:]:
    m = a.split(":")
    urllib.request.urlopen(f"https://stub/cfg?conn={m[1]}&rate={m[2]}", context=ctx).read()
    u = time.process_time()
    s, parts = now(1) if m[0] == "now" else pipe(int(m[3]))
    print(
        json.dumps(
            {
                "case": a,
                "cpus": os.environ["CPUS"],
                "s": round(s, 2),
                "cpu_s": round(time.process_time() - u, 2),
                "parts": parts,
            }
        ),
        flush=True,
    )
```

</details>

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-first-search-through-the-season` | Built; not done until ac3 | Its one command passes |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The proposal (`1572a80`) weighs the four options and a fifth, and the PM ruled on it on 2027-01-01 before any code |
| ac2 | PASS | Tests first: 22 failed on the old code, then all passed. Every refusal test of the holder is unchanged and passes. ADR-0019 (a) 1, (c) 7, (c) 8 and (g) are amended |
| ac3 | NOT RUN | The operator's rounds on dev and prod, after the merge. Steps below |
| Index load tests pass | PASS | The node's command, by `-k index_holder or cold or first_search or search_index` → 502 passed in 31 s |

## Files changed

| Where | What |
|---|---|
| `debate_core/integrations/s3/search_index_source.py` | The object in pieces over four connections |
| `debate_core/application/search_index_holder.py`, `ports/search_index_source.py` | The hash and the writes on their own threads; the speed in the log line; the port says what closing promises |
| `debate_core/integrations/aws_session.py` (new) | The shared session, and a client built on first use |
| `debate_core/integrations/`: `s3/client.py`, `cognito`, `cloudwatch_audit`, `parameter_store`, `cut_jobs` | Each client builder takes the shared session. Without one it does what it did, so the CLI and the workers are unchanged |
| `debate_api/container.py`, `app_logging.py` | The function shares one session and leaves web cutting's four clients to first use |
| `infrastructure/modules/evidence_search/` | 4,096 MB, its test and the README |
| `scripts/first_search_wait.py` | Reads both lines, prints the speed and judges it by the memory in the `REPORT` line |
| ADR-0019, `docs/runbooks/evidence-search.md`, `docs/data/search-index.md` | The corrected method, the ruling, the estimates, what a round should show and what to do when it misses |

## Tests added and removed

* **Added: 14 tests, 27 cases, about 0.6 s.** None removed. Seven existing tests changed: four for the new log line, two
  for stand-ins that now take the shared session, and Terraform's for the memory.
* **Red first:** 22 cases failed on the old code, 16 new and 6 changed. Nine new ones passed there, because that code has
  no threads and builds every client at the start: the four failures in a download and the five wrong settings. Planted
  breaks show those fail.
* **Planted breaks:** 21, each in a copy of the source. 19 were caught at once. Two were not, and each now has a test:
  the limit on the object's bytes while it is received, which no test held before this task either, and the speed's
  formula. All 21 are caught now.
* **No test depends on a speed or a sleep.** The timers are the tests' own, and the threads are held by events.

| What the PM asked for | Test |
|---|---|
| Pieces join in order when they arrive out of order | `test_pieces_join_in_order_when_a_later_one_arrives_first` |
| Each integrity check still refuses | The holder's existing refusal tests, and `test_an_object_longer_than_its_manifest_says_stops_at_the_byte_past_it` |
| A failure in each thread leaves no file and no thread | `test_whatever_fails_in_a_download_leaves_no_file_no_thread_and_no_connection` |
| A changed tag is refused | `test_an_object_rewritten_while_it_is_read_is_refused_and_every_thread_has_ended` |
| No request names a version | `test_an_object_is_asked_for_in_ranges_of_the_first_answers_tag_and_never_by_version` |
| Search results are the same | `test_a_slow_disk_holds_the_download_back_and_the_file_is_the_published_one` compares the whole file, and the reader is untouched |
| A wrong setting still stops the start | `test_a_wrong_setting_still_stops_the_app_at_its_start_and_not_at_a_clients_first_use` |

## Checks

| Check | Result |
|---|---|
| The affected set, once, `--run --slow` | **Did not finish.** `hard_stop.py` stopped it at its 600 s, about 88% through its 420 files, with no failure up to then. The rest is left to CI (agreement 10). The Mac was under other load |
| 59 of those files by name: architecture, docs, the workers, and the S3, Cognito, cut job and log adapters | 1,682 passed in 101 s |
| The eight changed test files, by name | 266 passed in 8 s |
| `ruff check`, `ruff format` | Passed |
| `uv run --frozen pyright`, whole project | 0 errors |
| `uv run --frozen lint-imports` | 24 contracts kept |
| `scripts/check_thin_handlers.py` | Passed |
| `terraform test` and `fmt` on `evidence_search`, offline | 31 passed; no plan was made |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | Passed |

**Left to the pull request's CI:** what the stopped run didn't reach, `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either changed.

## Deviations from the spec

* **A breach of working agreement 10, in the proposal's session.** While checking this report, a failed file pattern left
  a test command with no file list, so it started the whole suite. `hard_stop.py` ended it at 115 s, with no failure up
  to then. Every test command since names its files.
* **The S3 client's shorter timeouts** were not in the ruling. They are what makes "nothing goes on working" hold when a
  connection stalls.

Two of the spec's expectations didn't hold:

* Option (1) was "expected to be the smallest change". It is, but alone it gains at most 0.3 s, because one thread can't
  use a second CPU and one connection barely speeds up.
* ADR-0019 (c) 8 read the raised quota as 1,250 Mbps for the function. At 2,048 MB it isn't, and (c) 8 now says so.

## Decisions and assumptions

* Dates count from 2026-12-30, the day after the week the measured index holds.
* The object stays 0.684 of the search half as it grows.
* **The speed is a floor.** It is the object's bytes over the time to its last chunk, so it reads low if the function is
  ever the slower side. *Reading the object* is then short, and the runbook says how to tell.
* **A wrong endpoint for one AWS service.** boto3 reads variables such as `AWS_ENDPOINT_URL_LAMBDA` when it builds a
  client, but web cutting's clients ignore them by their own setting, so building those later hides no setting.

## Operator steps

**For the PM to read before any of them runs.** Nothing here has been run.

**The order: the apply, then the deploy, then the round.** Either half is safe alone, so a stop between them breaks nothing:

* **The apply alone:** today's code at 4,096 MB. It still loads in about 4.7 s, because one connection gets little faster.
* **The deploy alone:** the new code at 2,048 MB. It loads in about 4.0 to 4.4 s here, and its extra 80 MiB fits beside the
  1,012 MB the function was last measured at.

The apply goes first because the round follows the deploy at once, on environments that have both halves.

### Dev

**Operator command, dev's plan** (expected runtime ~1 min; changes nothing)
Where: `$WT`, a checkout of `dev` with `v1-e39-t44` merged, its `infrastructure/envs/dev/owner.auto.tfvars` in place
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset these first: $(env | grep '^DEBATE_' | cut -d= -f1 | tr '\n' ' ')"; elif ! grep -qE 'function_memory_mb += 4096' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this checkout does not hold v1-e39-t44"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/dev/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the pilot's two lines"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev plan -input=false -out=function-memory.tfplan && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev show -json function-memory.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\(.address) \($c.actions | join("+")): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))"'; fi
```
Success looks like `Plan: 0 to add, 1 to change, 0 to destroy.`, with `memory_size` going `2048 -> 4096`, and this last line alone:

```text
module.evidence_search.aws_lambda_function.pilot update: memory_size
```
**Stop at anything else**, and send the PM the whole output. Another change means `dev` holds a task's unapplied Terraform,
or `owner.auto.tfvars` is stale.

**Operator command, dev's apply** (expected runtime ~1 min)
Where: `$WT`, after the PM has read the plan, not on a Wednesday
```bash
cd "$WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset the DEBATE_ overrides first"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/dev apply -input=false function-memory.tfplan && rm infrastructure/envs/dev/function-memory.tfplan; fi
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-dev-tub --query '[MemorySize,EphemeralStorage.Size,Timeout,LastUpdateStatus]' --output text
```
Success looks like `Apply complete! Resources: 0 added, 1 changed, 0 destroyed.`, then `4096 10240 30 Successful`.
`InProgress` means the update is still running: run the last line again.

**Operator command, the rehearsal** (expected runtime ~3 min; no AWS call)
Where: `$WT`
```bash
cd "$WT"
git pull --ff-only
uv sync --all-packages
scripts/tub_deploy.sh dev --dry-run
```
Success looks like the image built and the script stopping before the push.

**Operator command, dev's deploy** (expected runtime ~3 min; changes dev's function)
Where: `$WT`
```bash
cd "$WT"
scripts/tub_deploy.sh dev
```
Success looks like `{"status":"ok"}` and `Deployed <sha> to dev`, where `<sha>` holds `v1-e39-t44`'s merge.

**Operator command, the round's start** (expected runtime about a second)
Where: your Mac, anywhere, right after the deploy
```bash
cd "${HOME}"; date -u +%s > "${HOME}/first-search-start-seconds"; echo "start $(date -u +%Y-%m-%dT%H:%M:%SZ)"
```
Then, in Chrome:

1. Open `https://tub.dev.wfbdebate.com/` in a new tab and sign in. Open a second tab on its `/search` page.
2. Search `nuclear war` in tab 1 and, within three seconds, `climate change` in tab 2. Tab 2's search is the cold start.
3. When both pages are shown, open one card from tab 1. It shows its text: that is the card half, by the same new code.

**Operator command, the round's figures** (expected runtime a few seconds; read-only)
Where: `$WT`
```bash
cd "$WT"; S="$(cat "${HOME}/first-search-start-seconds")"; J="$(mktemp)"; aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-dev-tub-app --start-time "$((S * 1000))" --output json > "${J}" && uv run scripts/first_search_wait.py "${J}"; echo "exit $?"; echo "card halves loaded: $(grep -c 'card half loaded in' "${J}")"; rm -f "${J}"
```
Success looks like `exit 0`, `First searches measured: 2`, one `(case i)` and one `(case ii)`, and at least 1 card half
loaded. On each environment, `the object arrived at` should be `not under the 130 MB/s ruled`, and case (ii) *with the cold
start* should be 6.0 s or less. About 150 MB/s and 5.0 s are expected.

**Stop and take the output to the PM** if either misses. The runbook's
[round section](../runbooks/evidence-search.md#the-first-search-after-a-cold-start-v1-e39-t32) says how to read a miss.
Otherwise record the lines in
[the first-search table](../data/evidence-search-pilot.md#the-first-search-after-a-cold-start), with the
`8 s reached at about` size.

### Prod, at the promotion

Only after dev's round passes. The promotion's prod plan may carry other tasks' changes, so the PM reads all of it. For the
tub's function it should show `memory_size` and whatever those tasks name, and nothing destroyed.

**Operator command, prod's plan** (expected runtime ~1 min; changes nothing)
Where: the `main` worktree, after the promotion
```bash
MAIN_WT=/path/to/your/main/worktree
cd "$MAIN_WT"
git pull --ff-only
uv sync --all-packages
if env | grep -q '^DEBATE_'; then echo "STOP: unset the DEBATE_ overrides first"; elif ! grep -qE 'function_memory_mb += 4096' infrastructure/modules/evidence_search/main.tf; then echo "STOP: this checkout does not hold v1-e39-t44"; elif [ "$(grep -c -E 'evidence_search_(deployer|accounts)_user_names' infrastructure/envs/prod/owner.auto.tfvars)" != 2 ]; then echo "STOP: owner.auto.tfvars lacks the pilot's two lines"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod init -input=false > /dev/null && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod plan -input=false -out=function-memory.tfplan && AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod show -json function-memory.tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"] and .change.actions != ["read"]) | .change as $c | "\(.address) \($c.actions | join("+")): \([($c.after // {}) | keys[] | select(($c.before // {})[.] != $c.after[.])] | join(", "))"'; fi
```
Success looks like `0 to destroy` and a line for `module.evidence_search.aws_lambda_function.pilot` that names `memory_size`.

**Operator command, prod's apply** (expected runtime ~1 min)
Where: the `main` worktree, after the PM has read the plan, not on a Wednesday
```bash
cd "$MAIN_WT"
if env | grep -q '^DEBATE_'; then echo "STOP: unset the DEBATE_ overrides first"; elif [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the weekly run's day; apply tomorrow"; else AWS_PROFILE=debate-admin terraform -chdir=infrastructure/envs/prod apply -input=false function-memory.tfplan && rm infrastructure/envs/prod/function-memory.tfplan; fi
aws lambda get-function-configuration --profile debate-admin --region us-east-1 --function-name debate-prod-tub --query '[MemorySize,EphemeralStorage.Size,Timeout,LastUpdateStatus]' --output text
```
Success looks like the apply's line with nothing destroyed, then `4096 10240 30 Successful`.

**Operator command, prod's deploy** (expected runtime ~3 min; changes prod's function)
Where: the `main` worktree
```bash
cd "$MAIN_WT"
scripts/tub_deploy.sh prod
```
Success looks like `clean, on main, and equal to origin/main.`, then `Deployed <sha> to prod`.

Then the round: dev's start block, the same three steps on `https://tub.wfbdebate.com/`, and this read.

**Operator command, prod's figures** (expected runtime a few seconds; read-only)
Where: the `main` worktree
```bash
cd "$MAIN_WT"; S="$(cat "${HOME}/first-search-start-seconds")"; J="$(mktemp)"; aws logs filter-log-events --profile debate-admin --region us-east-1 --log-group-name debate-prod-tub-app --start-time "$((S * 1000))" --output json > "${J}" && uv run scripts/first_search_wait.py "${J}"; echo "exit $?"; echo "card halves loaded: $(grep -c 'card half loaded in' "${J}")"; rm -f "${J}"
```
Success looks like dev's, with case (ii) under 8 s. Record it the same way. Both rounds recorded close ac3.

## Follow-up work

* **The load that starts with the app** (option 5), ruled "not now". About 1.0 s, an estimate. Sign-in would then fetch the
  index too, and a half-finished load must be able to resume.
* **A shared dictionary for the card text,** ruled "not now". About 10% off the object, and it needs a format 6.
* **5,120 MB,** the planned next step if the index grows faster than 23 MB a week. It waits for the 3,000 Mbps quota.
* **A class of more than ten.** The function runs at most ten environments (ADR-0019 (a) 1) and each answers one request
  at a time, so an eleventh request during ten cold loads is refused, not queued. Shorter loads make that window
  smaller and don't remove it. It wasn't measured here.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, partial. The Goal stays `InProgress` for ac3's two rounds. No fault that holds the merge.

**What I checked**

- I read the download, the two steps beside it, the shared session, the clients built on first use and the log line. Every ruling is met: `If-Match` and never a version, every check made before the file is opened, both limits held while bytes arrive, and the threads ended before an error leaves `_download`.
- I ran the built source and its real S3 client against a small server of my own. The object came back whole, and again after one refused request. A changed tag, a connection that dropped and one that stalled each ended in an error, and no thread was left.
- Joined with dev at 37adc7d0, the site's tests and the closest files of the index, S3, sign-in, cut jobs, workers, scripts and docs passed: 4,244 tests. Your stopped affected run is CI's to finish, and it must be green before the merge.
- I planted 13 faults of my own and the tests caught nine. Nothing holds these yet: the S3 client's two time limits and that the site asks for them, the lock around the shared session, and a piece that stops early once a download has failed. The code does each today. The next PM batch adds tests for the limits and the lock, and the merge doesn't wait for them.

**The S3 client's shorter limits: kept.** They are right for a client that a student's page waits for, and they reach the tub's own S3 client alone. One correction to the report: a server that accepts a request and never begins its answer, three times running, took 31 s here, which is past the function's 30. Lambda then ends the environment, so nothing is left working, but the student gets a plain error. That needs three stalls in a row, so it waits: if it ever shows in the log, two tries give 20 s.

**Operator steps.** They are safe, but don't run dev's as written. `v1-e42-t32`'s settings are also unapplied on dev, so the plan would show four changes and not one. The PM's file has one plan, one apply and one deploy for both tasks, and then this task's round. It opens four search tabs and not two, because two left dev's round of 2026-12-30 without a cold start. Prod's steps wait for the promotion, where one plan carries every task.

**What sends it back:** dev's round over 6.0 s with the cold start, or the object under 130 MB/s. Until prod has this change, its round is repeated after each weekly publish.
