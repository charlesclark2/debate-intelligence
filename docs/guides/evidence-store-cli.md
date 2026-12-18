<!-- docs-index: Using `debate-research store sync\|ls\|get`: environments, the dry-run default, the production guard, verification and resume -->
# Moving evidence with `debate-research store`

How to get evidence from your machine into the team's evidence bucket, and back. Three commands:
`store sync`, `store ls` and `store get`.

Spec: [`v1-e29-t05-evidence-sync-cli`](../../plan_specs/v1/e29-cloud-evidence-store/t05-evidence-sync-cli.yaml).
Key layout: [evidence-store-layout.md](../architecture/evidence-store-layout.md). Applying the
buckets and the credentials: [runbooks/evidence-store.md](../runbooks/evidence-store.md).

## The one thing to know first

**`store sync` does not write anything unless you say `--apply`.** On its own it lists both sides,
prints what it *would* do, and stops. That is the opposite of most sync tools and it is
deliberate: this command writes to the team's system of record, and the cheapest moment to notice
that your local store is not what you thought is before the upload. First see what would change:

```bash
debate-research store sync
```

Then do it:

```bash
debate-research store sync --apply
```

## Before the first run

You need an SSO session for the environment's evidence profile. The profiles come from Terraform
(`evidence_operator_profile_name`) and are set up once with `aws configure sso`:

| Environment | Bucket | Profile |
|---|---|---|
| `dev` | `debate-dev-evidence-a7508de8` | `debate-dev-evidence` |
| `prod` | `debate-prod-evidence-a7508de8` | `debate-prod-evidence` |

```bash
aws sso login --profile debate-dev-evidence
```

A session lasts hours, and syncing a whole corpus takes longer than one sitting, so you will meet
the expiry. It looks like this, and it is not an error you need to investigate:

```
STORE_CREDENTIALS_EXPIRED
the AWS session for s3://debate-dev-evidence-a7508de8 has expired: aws sso login --profile debate-dev-evidence
```

Log in again and re-run the same command. Everything that already transferred is journaled and is
skipped — see [Resuming](#resuming).

## Which environment, and therefore which bucket

`DEBATE_ENV` decides, and nothing else does. There is no `--bucket` flag, because a command that
could be pointed at production by a typo in an argument is a command that eventually is. `dev` is
the default in a source checkout.

```bash
DEBATE_ENV=dev  debate-research store sync
DEBATE_ENV=prod debate-research store sync
```

`DEBATE_ENV=test` names no bucket at all and every `store` command refuses to run under it. That
is what keeps a test run from reaching a real store.

`debate-research config show` prints the bucket, region and profile this run resolved, and where
each value came from.

## Publishing to production

A push to prod needs `--confirm-prod` on top of `--apply`. Run the dry run and read it first:

```bash
DEBATE_ENV=prod debate-research store sync
```

Then publish:

```bash
DEBATE_ENV=prod debate-research store sync --apply --confirm-prod
```

A dry run against prod needs no confirmation — reading the plan is how you decide whether to
confirm — and neither does `--pull`, which writes to your machine and not to the team's evidence.

## The two halves of the local store

The local evidence directory holds two trees, and they reach the bucket differently:

| On disk | In the bucket | |
|---|---|---|
| `<data_dir>/objects/manifests/hsld26/2026-09-15.jsonl` | `manifests/hsld26/2026-09-15.jsonl` | named objects: same key both sides |
| `<data_dir>/blobs/sha256/ab/cd/abcd…` | `<corpus prefix>/sha256/ab/cd/abcd…` | content-addressed: needs `--blob-prefix` |

A blob's key is the SHA-256 of its own bytes and carries no record of which archive it belongs to,
so you have to say:

```bash
debate-research store sync --blob-prefix raw/caselist/hsld26 --apply
debate-research store sync --blob-prefix raw/openev/2026 --apply
```

Without it, a run that has blobs to move stops and says so rather than filing a season's
disclosures under a guess.

`--prefix` is a different thing: it *filters* by bucket key, for when you want one part of the
store.

```bash
debate-research store sync --prefix manifests/hsld26/
```

## What the summary means

```
        push dev -> debate-dev-evidence-a7508de8
┌──────────────┬─────────┬──────────┐
│ Action       │ Objects │ Bytes    │
├──────────────┼─────────┼──────────┤
│ new          │ 2314    │ 298.7 MB │
│ changed      │ 1       │ 42.1 KB  │
│ skipped      │ 0       │ 0 B      │
│ would_delete │ 3       │ 1.2 MB   │
└──────────────┴─────────┴──────────┘
 Planned only; nothing was transferred. 1 head request(s). Re-run with --apply to move it.
```

| Action | What it means |
|---|---|
| `new` | Not in the bucket. Will be uploaded. |
| `changed` | In the bucket with different bytes. Will be overwritten. **Named objects only** — a manifest that gained rows is the normal case. |
| `skipped` | Already there and identical, or outside the documented prefixes. Also, either way: anything under `manifests/_suppression/` (the suppression list and removal log, which only `caselist remove` and `unsuppress` append to), a blob whose sha256 is on the removal suppression list (`v1-e30-t07`), anything under `parsed/`, on either side, which only `caselist parse --publish` publishes (`v1-e29-t12`), the run-state bundle under `manifests/_run-state/` (`v1-e40-t04`), and the weekly run's lock and state under `reports/sync/`, on either side, which only the run and its seeds write (`v1-e40-t27`). On a push only: a blob named only by manifest rows at a path a removal holds (`v1-e30-t22`), and a manifest `caselist publish` withholds, because a row of it names a removed file or sits at a path a removal holds (`v1-e30-t25`). Its reason is the publisher's own message, which names the rows by digest or by the request holding the path, and its fix is the publisher's too: run the same removal again on this machine. A manifest the publisher cannot read is skipped too, with the key and line number it refuses. **Which of these each skip was** is in `skipped_reasons` in `--json`, and a withheld or unreadable manifest gets a line under the table: see [Why something was skipped](#why-something-was-skipped). |
| `would_delete` | In the bucket and not on your machine. **Reported and left alone.** |
| `mismatched` | A content-addressed key whose two sides differ. Never written over, and it fails the run — see below. |

`would_delete` is never acted on. V1's sync does not delete, the everyday profiles *cannot*
delete, and removing evidence is a separate procedure with its own credential
([runbooks/caselist-removal.md](../runbooks/caselist-removal.md)). A large `would_delete` count
usually just means your machine holds less than the bucket does.

### Why something was skipped

`--json` breaks the `skipped` count down by kind under `skipped_reasons` (`v1-e29-t11`). Each kind
the run has carries its `count` and up to three 12-character `key_prefixes`, such as `manifests/hs`
or `raw/caselist`. A key outside the documented prefixes is counted with no prefix, because its first
characters can be anything, a school's name included. A kind the run has none of is absent.

| Kind | What was skipped |
|---|---|
| `identical` | Already in the bucket (on a pull, on your machine) with the same bytes |
| `journaled` | In the bucket, and the journal says this machine sent these bytes |
| `held_only_blob` | Push only: a blob only rows at a path a removal holds name |
| `withheld_manifest` | Push only: a manifest `caselist publish` withholds |
| `unreadable_manifest` | Push only: a manifest `caselist publish` cannot read |
| `suppressed_source` | A blob whose sha256 is on the removal suppression list |
| `suppression_record` | The suppression list and removal log under `manifests/_suppression/` |
| `parsed_store` | Anything under `parsed/`, either way and on either side: `caselist parse --publish` publishes the parsed store |
| `run_state` | The run-state bundle under `manifests/_run-state/`, either way and on either side |
| `run_lock_and_state` | Anything under `reports/sync/`, either way and on either side: the weekly run's lock, its state files and the landscape's state, which the run and its seeds write (`v1-e40-t27`). `reports/sync-runs/` and `reports/sync-run-details/` are not under it, and move as any report does |
| `another_keyspace` | A key the other local tree owns: a file under `objects/raw/…` |
| `undocumented_prefix` | A key under none of the documented prefixes |

The two publisher kinds also carry `messages`, the publisher's message for each manifest word for
word, and `request_ids`, the removal requests those messages name. When a push leaves such a
manifest on your machine, the table says so on a line of its own:

```
 WITHHELD MANIFESTS: 1 manifest(s) the publisher withholds, left on this machine (RM-2026-01). Run
 the same removal again on this machine (caselist remove … --request RM-2026-01) to rewrite them,
 then push again; --json has the publisher's message for each.
```

Run that removal again as the [removal runbook](../runbooks/caselist-removal.md) writes it, then
push again. A manifest the publisher cannot read gets an `UNREADABLE MANIFESTS` line instead; its
message in `--json` names the key and the line number. A run that skipped anything under `parsed/`
says so on a `PARSED STORE` line: `store sync` never moves the parsed store, and
`caselist parse --publish` is what publishes it. One that skipped anything under `reports/sync/` says
so on a `RUN LOCK AND STATE` line, with the count and nothing else:

```
 RUN LOCK AND STATE: 8 object(s) under reports/sync/ left as they are on both sides. store sync never
 moves the weekly run's lock or its state: the run and its seed write them.
```

Before `v1-e40-t27` a pull copied them into `<data_dir>/objects/reports/sync/`, and a push sent the
copies back over the run's. Such a copy is read by nothing; `store sync` leaves it where it is.
Every other kind stays a count in the table.

### A stale parsed copy

Before `v1-e29-t12` a pull copied the bucket's `parsed/` into `<data_dir>/objects/parsed/`, which
nothing reads; the parsed store is `<data_dir>/parsed/`. A dry run, either way, says so on stderr
when that copy exists, with its file count and the command that removes it, both with your
data directory's real path:

```
STALE PARSED COPY: <data_dir>/objects/parsed holds <n> file(s) an earlier store sync --pull copied
from the bucket. Nothing reads them, and store sync no longer moves them. Remove them with: rm -r
<data_dir>/objects/parsed
```

Nothing deletes it for you. Run the command it prints once; the line is not in `--json`'s payload
or the journal.

The dry run looks for that copy before it plans anything, so the line comes first, ahead of the
table or of a refusal. A bare `store sync` on a machine with blobs still prints it, and then
refuses with `UNSYNCABLE_KEYSPACE` until you give `--blob-prefix`, exactly as it did before. If the
check itself cannot be made, for example because the directory cannot be read, the line says so
with the error code, and the run goes on to the plan, whose result it reports as usual:

```
STALE PARSED COPY: could not look for one (STORE_ACCESS_DENIED); the plan below does not depend on it.
```

```bash
debate-research --json store sync | jq '.data.skipped_reasons'
```

## Verification

Every upload is confirmed by asking the bucket, separately, what it now holds: the SHA-256 the
store records must match what was sent. Every download is re-hashed before it is allowed into the
local store, and a blob is additionally checked against the digest its own key states.

An object that fails to verify is marked failed, the run carries on with the rest, and the command
exits non-zero with the count and the first key. Re-run the same command — everything that did
verify is journaled and will be skipped.

`mismatched` is the serious one. A key that is the SHA-256 of its own bytes cannot legitimately
hold two different things, so the two stores disagreeing about one means something already went
wrong. Nothing is overwritten, the run fails, and it needs a person: check the object's version
history in the bucket before touching either side.

## Resuming

Every verified transfer is appended to a journal, one line at a time, flushed as it goes:

```
<data_dir>/sync-journal/<environment>.jsonl
```

So a sync you interrupt — Ctrl-C, a closed laptop, an expired session — is resumed by running the
same command again. It lists both sides afresh, and an object that is both present in the bucket
and journaled at the digest you would send costs nothing at all to skip: no download, no upload,
not even a `HeadObject`.

The journal is never on its own a reason to skip something. If the bucket no longer holds an
object, it is uploaded again whatever the journal says; if your local copy changed, it is
re-uploaded. Deleting the journal is safe — the next run just pays for a few more `HeadObject`
calls.

## Reading the store

`store ls` on its own lists every documented prefix; given a prefix, it lists that one.

```bash
debate-research store ls
debate-research store ls manifests/hsld26/
debate-research store get manifests/hsld26/2026-09-15.jsonl
debate-research store get manifests/hsld26/2026-09-15.jsonl -o /tmp/manifest.jsonl
```

`store get` with no `-o` puts the object where the local store keeps it, verifying it on the way
in, which is where a later `sync` expects to find it.

Note that `ls` with no prefix lists the eight documented prefixes in turn rather than the bucket
root: the operator credential may list each prefix and may *not* list the bucket itself, on
purpose.

## Scripting it

`--json` prints one object on stdout and puts every diagnostic on stderr. A successful run is
`status: "ok"` with the payload under `data`; a failed one is `status: "error"` with the same
payload under `error.details`, so a consumer keeps every count either way.

```bash
debate-research --json store sync | jq '.data.counts'
```

Exit codes: `0` success, `1` a failure you have to deal with (an object that would not verify, a
mismatch, no bucket for this environment, a prod push with no `--confirm-prod`), `2` a bad command
line, `3` the bucket did not answer: it was unavailable, your SSO session expired, or it refused
access. A `3` may succeed if you run the same command again later (after `aws sso login`, for an
expired session); a `1` will not until you deal with what it names. An `--apply` run that carried
on past failed objects is a `3` only when every one of them failed because the bucket did not
answer.

A `3` is also this computer refusing one of its own evidence folders: the error is
`STORE_ACCESS_DENIED`, it names the folder by what it is for ("the manifest directory", "the blob
directory"), and its hint names the setting `storage.data_dir`. Logging in to AWS does not help
there. Check that your user can read and write the data directory, then run the command again.
Until `v1-e34-t13` a folder that could not be read looked empty, so `store sync` reported nothing
to push and `caselist status` reported everything as missing.

A `3` with `STORE_ACCESS_DENIED` that names the bucket is the bucket refusing your profile: you are
signed in, and the profile's permission set does not grant what the command asked for. The hint
says so and points at [runbooks/evidence-store.md](../runbooks/evidence-store.md), which lists what
each profile is granted. Logging in again does not change a grant.

A `1` with `STORE_PROFILE_NOT_CONFIGURED` is a profile name this computer's AWS config does not
define. The message names the setting the name came from: `storage.s3.aws_profile` in the
environment's profile, `DEBATE_REMOVAL_PROFILE` for a takedown, or `AWS_PROFILE`. Correct the
setting, or add the profile as
[runbooks/evidence-store.md](../runbooks/evidence-store.md#step-4--add-the-dev-sso-profiles)
describes. Logging in does not help, and neither does running the command again.

## The first sync of a whole corpus

A first push of the hsld26 caselist snapshots is roughly 2,300 files and about 300 MB. That is one
`ListObjectsV2` page-through per prefix, no `HeadObject` calls at all (every object is new), and
2,300 single-part `PutObject` calls — each a few hundred kilobytes, well under the 64 MiB
multipart threshold. Expect it to run for longer than a few minutes, so it is an operator step,
not something a session starts:

```bash
aws sso login --profile debate-dev-evidence
DEBATE_ENV=dev debate-research --verbose store sync \
  --blob-prefix raw/caselist/hsld26 --apply
```

Run the dry run first and check the counts against what you expect to be on disk. If the session
expires part-way through, log in again and run the same command: it resumes.

The bulk load itself is [`v1-e30-t06`](../../plan_specs/v1/e30-caselist-ingestion/)'s to schedule;
this is the command it uses.
