"""The weekly caselist pull: list, download, import, publish, and only then the optional stages.

`debate-research caselist pull` is a thin command over :class:`CaselistSyncService`. The service
composes the pieces other tasks built — the OpenCaselist source (`v1-e34-t01`), the archive
importer (`v1-e30-t03`), the OpenEv importer (`v1-e30-t04`), the publisher (`v1-e30-t05`) and the
status check — and the design is entirely about what happens when one of them is missing, slow or
refused.

## Weekly, and that is a policy, not a preference

`docs/policies/caselist-data-use.md` E34 gate 4 permits "weekly cadence at most, no polling faster
than archives are published", agreed with the OpenCaselist maintainer, whose confirmation (clause
12) is scoped to the weekly archives. ADR-0017 records that the daily cadence a superseded decision
record proposed contradicted that policy and was therefore wrong. Nothing in this module polls, and
the schedule it is run on is weekly (`ops/launchd/`).

## Capture first

Three stages are irreversible and therefore mandatory: **download**, **import** and **publish**.
They put the bytes somewhere durable — the inbox, the local evidence store, the bucket — and every
later stage is a derivation that can be recomputed from them. **Parse** (`v1-e31-t06`) and
**landscape** (`v1-e32-t05`) are therefore optional: each runs when its service was wired in and is
otherwise *skipped with a recorded reason*. Parse is wired in unless a setting turns it off
(`v1-e34-t17`; see "The parse stage" below); landscape does not exist yet. Neither a missing stage
nor a failing one can fail a run whose bytes are already safe.

The order is download, import, publish, parse, search index, landscape, report, retention. Goal
criterion ac1 lists parsing before publishing; the spec's own description ("the run still completes
download, import and publish before anything optional") is what is implemented, and the session
report records the difference.

## The daily download budget

OpenCaselist limits each user to **5 bulk downloads per day** (`weeklyLimiter` upstream, found by
`v1-e34-t01`), separately from the 10-file-per-minute limit the transport paces itself against.
That ceiling is budgeted in :meth:`CaselistSyncService.plan` across the configured caselists —
decided before anything is fetched rather than discovered when the server says no — and every
bulk download this machine starts is recorded in a ledger, so a second run starts from what is
left rather than from five.

The budget is a **rolling 24 hours**, not a calendar day (`v1-e34-t06`): a download may start only
if fewer than five started in the 24 hours before it. `v1-e34-t01` established the ceiling but not
which day the server counts, and neither does the data-use policy, so any calendar would be a guess
— and a calendar key hands out a fresh five at its midnight, which is twice the limit across a
boundary. It is :class:`~debate_core.integrations.opencaselist.pacing.RequestPacer`'s rule for the
per-minute limit one scale up, and it is conservative against a limiter counting any calendar in
any timezone. See :class:`DownloadLedger`.

If the server refuses anyway, a :class:`~debate_core.application.errors.ProviderRateLimited`
carrying a wait longer than :data:`SKIP_TODAY_SECONDS` means *skip today*: the remaining archives
are recorded as deferred, the run goes on to import and publish what it already has, and it exits
successfully. Under ADR-0017 the weekly back-catalogue makes a late download equivalent to a timely
one, so a deferred archive is a delay and not a loss.

## What is downloaded, and what is not

The downloads listing carries two archive kinds per caselist
(:class:`~debate_core.application.ports.caselist_source.ArchiveKind`):

* `WEEKLY` — `<slug>-weekly-<date>.zip`, the week's edits. **This is what a weekly sync pulls**,
  and only those dated after the latest snapshot the local manifests already hold.
* `FULL` — `<slug>-all-<date>.zip`, the whole caselist, regenerated rather than retained. The
  weekly run refreshes **at most one** of them, on a rotation (`v1-e34-t04`); see "The complete
  archive" below. The one-off back-catalogue fetch of the older weeklies is `v1-e30-t06`'s.
* `UNRECOGNISED` — a listed name following neither pattern, which the client refuses to date by
  guesswork. It is **never downloaded**: an archive with no date cannot be filed as a snapshot, and
  the importer's ordering rule is built on snapshot dates. It is counted and named in the run
  summary so that a new naming scheme upstream shows up as a number an operator can see rather than
  as a silently empty run.

## The complete archive

ADR-0017 makes the complete archive the corpus and the weeklies a history of edits, and its
decision 5 is why one is fetched at all: a sha256 an earlier snapshot held and the complete archive
does not is a disclosure withdrawn upstream, which no run of weeklies alone can see. A weekly's
path-level `REMOVED` cannot stand in for it, because a filename carries a per-team sequence number
and a path missing from one week is a rename as often as a withdrawal (`v1-e30-t06` ac2).

What stops a weekly fetch of every complete archive is the cap: five bulk downloads a day, three
caselists' weeklies already spend three, and a complete archive is the largest file the site
serves. So each run plans its weeklies first, against the same :class:`DownloadLedger`, and only
what they leave can buy a complete archive (:func:`decide_full_archives`):

* **At most one per run**, whatever is due.
* **Due** when the newest complete archive this machine holds is more than
  `caselist.full_archive_interval_days` (30 by default) older than the run, or when it holds none.
  A listed archive no newer than the newest held is `ALREADY_IMPORTED`.
* **Least recently refreshed first**: a caselist with none yet, then the oldest held. The others
  wait for the next run, which is what makes the rotation catch up by itself after a missed week.
* **Never at the weeklies' expense**: when the weeklies leave no allowance, the one in turn is
  `FULL_ARCHIVE_DEFERRED_FOR_WEEKLIES` and goes first next time.
* `caselist pull --full-archive <slug>` takes the run's one slot for that caselist whatever the
  interval or `caselist.full_archive_rotation` say, budgeted after the weeklies in the same way,
  and the run refuses (:class:`FullArchiveRefused`) before fetching anything when it cannot.

Every run says which rule applied, in the select stage's reason and in the summary's
`full_archive`, so a complete archive not fetched is a sentence an operator can read rather than an
absence. A complete archive already in the inbox and not imported is imported from there, without
a download and without taking the slot.

**Its own snapshot.** A complete archive shares its date with that week's weekly, so it is filed
apart from the weekly series: its manifest at `manifests/<slug>/full/<date>.jsonl`, its snapshot
named `full/<date>`, and no `(caselist, date)` snapshot or disclosure record in the repository,
because those tables are keyed by the weekly series' own key
(:meth:`~debate_core.application.caselist.import_service.CaselistImportService.import_full_archive`).
It is classified against the complete archive before it, not against a weekly; the weekly series'
:meth:`_latest_imported_snapshot` and the importer's previous snapshot never see one. Its sources
are content-addressed like any other, so what overlaps the weeklies costs no disk, only the
download.

**Withdrawals.** After the import, every sha256 that an earlier snapshot of the caselist held —
weekly or complete, dated before this one — and this archive does not is counted, in two numbers
(:func:`~debate_core.application.caselist.withdrawals.count_withdrawals`): *withdrawn* when no path
it was held at is in the archive any more, *superseded* when one is, holding other bytes (a
re-upload). Counts only, in the summary's `full_archive` and the import stage's reason, apart from
the weeklies' path-level `REMOVED`. Whether a withdrawal should suppress anything is a policy
question, not this module's.

## The inbox

Downloads land in one directory, which is what the importer reads. Two rules come from the
`v1-e34-t01` review:

* `<inbox>/.partial/` is skipped. It holds downloads in progress
  (:data:`~debate_core.integrations.opencaselist.inbox_writer.PARTIAL_DIRECTORY`), and a partial
  file is not an archive.
* **An archive whose name is already in the inbox is not downloaded again.** The client reports an
  identical file as `already_present`, but it streams the whole thing first, and every archive
  fetched spends one of the day's five.

## What leaves the inbox

Nothing used to: every weekly and camp download stayed after it was imported, so the inbox grew by
every week's windows and every camp download for the whole season (`v1-e34-t11`). The last
stage of a run, **retention**, removes a download once nothing can need it again. It runs after the
report stage, under the run lock, on every real run — one that downloaded nothing too, which is how
the first run after it shipped cleared the backlog — and a dry run lists what it would remove and
removes nothing. A file goes only when all of these hold:

* **Imported: a manifest on this machine came from these bytes.** A weekly archive's own week has a
  manifest whose `archive_sha256` is the file's digest, and a complete archive's own
  `manifests/<slug>/full/<date>.jsonl` likewise (`v1-e34-t04`, on the same conditions); a camp
  download's digest is the `archive_sha256` of a row in an OpenEv release manifest. That is also
  what holds a download waiting for `v1-e34-t06`'s import retry: the retry imports exactly the inbox
  files no manifest came from, so no separate hold is needed, and none is kept.
* **Confirmed: that snapshot is in sync in the bucket, as this run checked it.** The report stage's
  comparison for the snapshots this run published; for a snapshot an earlier run imported, a fresh
  comparison by the retention stage itself (:class:`CaselistStatusService`, the same one), never an
  earlier run's word. An environment with no bucket confirms nothing and removes nothing.
* **A camp download: the delivery record holds its digests.** Once its copy is gone the record is
  what lets the next run recognise a camp release as imported or removed (`v1-e34-t07`); without
  it the next run would download the file again.

**A weekly whose every member was removed or held** goes before retention, at the end of the import
that met the hold (`v1-e30-t21`). Every member was refused, by the suppression list or because a
removal holds its path, at least one by the hold, and its skipped members are junk withheld with
them. Its import stored nothing, and nothing in it can be imported again, so no publish has to be
confirmed before it goes. A complete archive holds the whole caselist, so it never holds removed or
held files alone, and retention judges it as before. It goes only as the bytes imported, and the import
stage's reason counts it. An archive that also holds anything else stays for retention, like every
imported archive: the rest is other teams' disclosures, which wait for their publish to be
confirmed, and a copy rewritten without the held upload would match no manifest and never leave.

**A camp release of junk alone** goes on a condition of its own (`v1-e34-t15`). Its import keeps
nothing, so no manifest row comes from its bytes and there is no snapshot to confirm: by the rules
above it stayed as `not_imported` for good, although no run imports it again (`v1-e34-t08`), and
a Word `~$` lock file in it names whoever had a document open. It goes when its id's delivery entry
exists, names no member, and names these bytes as what the id delivered. The entry is written only
once an import completes, and it is what the next run reads to neither fetch nor import the release
again. The summary names it by its OpenEv id and SHA-256 prefix, with the reason `junk_only`. A
camp download with no entry, or whose entry names members, is judged by the rules above.

Anything else stays, and the summary names it with the reason: a download not imported, a snapshot
not confirmed, a camp download the record does not cover, and any file whose name the pull does
not give a download. Nothing is kept longer, the newest week included. The usual reason to keep a
zip is a free re-import after a failed publish, but a zip is removed only after its publish is
confirmed, and a publish reads the local store, never the inbox. An imported week is
`ALREADY_IMPORTED` whether or not its zip is here (:func:`_decide_archive`, `v1-e30-t09`), and the
site keeps the weekly back-catalogue (ADR-0017), so a removed zip is never fetched again by a pull
and can be fetched by hand if ever needed.

A removal (`caselist remove`, `v1-e30-t09`) also deletes inbox files, the ones holding removed
bytes, under the same lock. The two cannot interleave, and each counts only the files it deleted:
retention judges the inbox as it finds it, after whatever a removal left.

## What is imported

The import stage works from the inbox against the manifests, not from what this run happened to
download (`v1-e34-t06`). Every weekly newer than a caselist's latest manifest that is in the inbox
is imported, whether this run fetched it or an earlier one did, so an archive whose import failed
is imported by the next run without spending a download on it. The same holds for an OpenEv file
in the inbox that its release manifest does not yet record.

A caselist's weeklies are imported oldest first, because the importer classifies each against the
one before it, and **a caselist stops at its first gap**: an import that fails, or an older week
this run did not obtain (the cap deferred it, or its download failed). Everything newer waits in the
inbox for a later run. Importing past a gap would give the newer week a manifest, the older week
would then no longer be newer than the latest manifest, and no run would ever fetch or import it.

**One archive's failure is that archive's** (`v1-e34-t19`). Whatever an import raises fails that
import and nothing else: the caselist stops at the gap, and the other caselists' weeks, the camp
files and the complete archive are still imported. That includes an `OSError`, which used to end
the run for a weekly or a complete archive. An archive in the inbox that the operating system will
not open, or that fails part-way through a read, is :class:`~debate_core.application.errors.
UnreadableArchive`, the code a download whose bytes cannot be hashed already had
(:func:`_entries_of`); any other `OSError` in an import, a full disk under the blob store say, is
recorded by its class alone under the code of an error nobody modelled.

## A camp file that was removed

A removal (`caselist remove`, `v1-e30-t07`) puts the file's sha256 on the suppression list and
takes its rows out of the release manifest, so nothing the manifest says marks the camp file as
handled any more. Left alone, every run would fetch it again — or import it again from the inbox —
for the importer to refuse, spending a download from a budget the site's maintainer sets
(`v1-e34-t07`). The run skips it instead, as :attr:`SelectionDecision.SKIPPED_AS_REMOVED`.

**The suppression list is the only record of what was removed.** The list is keyed by sha256, and
the listing gives an id and a path but no digest, so the run needs to know which bytes an id
delivered. :class:`OpenEvDeliveries` remembers that, per id, when an import of it completes: the
download's digest, the digest of its upstream path, and the digest of every member the importer
classified. It holds no removal state at all. Whether an id is removed is decided on every run, by
reading the list — the union of this machine's copy and the bucket's, when there is a bucket — and
asking whether it suppresses every member that id delivered. A removal made on another machine is
therefore honoured as soon as the bucket's copy says so; an `unsuppress` is honoured the same way,
and the file is fetched again. A remembered id whose bytes are neither recorded in the manifest nor
suppressed is reported in the select stage and fetched, never skipped on the memory's word.

What the memory does not know, it cannot use. A camp file this machine never imported, removed
somewhere else, is fetched once; the importer refuses it, the memory records what it delivered, and
the next run skips it. A file still in the inbox is read there instead, so it costs nothing.

**A camp path withdrawn on its own counts as removed for that id** (`v1-e30-t14`). When a removal
takes a later upload from its camp path while another release or a team keeps the bytes, the list
stops those bytes at that release's row path only
(:func:`~debate_core.application.ports.suppression.camp_path_disclosure`), and the row is gone. The
id's bytes are asked about at the row path the import would give them, `openev-<id>-<file name>` in
its release, so the id is `SKIPPED_AS_REMOVED` there and is not fetched every week for the importer
to refuse. The same bytes listed under another id, or in another release, are another row path and
are not stopped. A camp release that is a zip records its members at their own paths, which the
delivery record does not keep, so this asks only about a single document, which is what a
withdrawn later upload is.

## A camp file that changed upstream

**A camp file changes upstream only under a new id.** OpenCaselist has no route that replaces a
file's bytes: `POST /openev` refuses a path that exists, `DELETE /openev/{id}` is the only other
write, and ids are `AUTO_INCREMENT` (`server/v1/controllers/openev/`, `server/v1/db/caselist.sql`,
upstream at `fb2903e`, read by `v1-e34-t07`). A re-uploaded file therefore arrives as a new id,
usually at the same path.

**A revision is fetched** (`v1-e34-t08`). A listed id no manifest row holds is a revision when a row
of its release manifest at the same path names its own OpenEv id (`openev-<id>-…`, the name the sync
gives a download) and that id is listed nowhere upstream any more: the row is the old version. The
new id is fetched like any new camp file, paced and counted by the same rules, and the run summary
names it by ids alone (`revision_of` on its selection, and `openev-<old> -> openev-<new>` in the
select stage's reason). Nothing else is a revision, so nothing is fetched again on a guess. A row
naming no id is a hand import, which cannot say which upload it came from, and holds the file at its
path as before (`v1-e34-t06`); a row whose id is still listed is that id's. The old version is not
touched: its rows, its blobs and its delivery entry stay, and the new id's row sits beside them
under its own `openev-<new id>-…` path, because the importer keys a release's rows by path.

**A removal covers a camp's later upload of the same file** (PM decision, `v1-e34-t07`): the request
was about the material, and a revised file normally still contains it. Such an id is held back as
:attr:`SelectionDecision.SAME_PATH_AS_A_REMOVED_FILE` and logged, and the hold is decided before the
revision rule and wins over it. It asks the list about what the delivery record remembers at that
path and, for a revision, about the old rows' own bytes too: a removal made on another machine
leaves this machine's rows in place, and the record may not know the old id. The hold is asked
before a copy already in the inbox is read, so it holds that copy too (`v1-e34-t14`): an inbox copy
changes only whether a download is needed, never whether the file may be imported. A held copy is
left where it is, for retention and removal to decide about, and after `caselist unsuppress` the
next run imports it from the inbox. If the data-use policy is read the other way, that decision
becomes a download; after `caselist unsuppress` it is one.

## The parse stage

After the publish stage, the run parses what it imported (`v1-e34-t17`) and what earlier runs owe
(`v1-e40-t08`), through :class:`CaselistParseStage`, which
:class:`~debate_core.application.caselist_pull_parse.PullParseStage` implements over the parse
pipeline `caselist parse` runs. A run that imported nothing and owes nothing parses nothing and
rebuilds nothing.

**Which caselists.** First each caselist the parse-owed file names that the run follows, in the
order owed; then each the run finds with no directory of the running parser version; then each a
weekly archive or a camp release was imported into, once (:func:`caselists_to_parse`). A complete
archive names none: its sources are outside the namespaces the pipeline enumerates, so a run that
imported only one parses nothing.

**What is owed** (`v1-e40-t08`, :class:`ParseOwed`). A run killed after its publish stage and before
its parse left that week published and not parsed, and the next run, finding nothing new, parsed
nothing. So the publish stage records a parse owed for each snapshot the bucket confirmed, before the
pending-work file lets the snapshot go, and every later run's parse stage parses the caselists owed,
whether or not it imports anything. A caselist the run follows, `openev` included, whose parsed store
has no directory of the running parser version, though it has sources, owes a full parse, recorded
before it starts. An entry is cleared only when its caselist's parsed store is published complete:
never at the parse, so a parse whose publish failed is owed still. A caselist owed that the run does
not follow is left owed, and said. A removal keeps every entry, those of the snapshots it reached
included (`v1-e30-t34`): nothing is rebuilt after it, so the next run makes the parse, from the
manifests the removal rewrote, which no longer name the removed file. Only an environment that
publishes owes anything: one with no bucket has nothing to clear an entry by.

**The whole caselist is planned, and its skip key finds what is new.** The stage hands the pipeline
a caselist, never a snapshot. Every source already parsed under the running parser and profile
versions is skipped, so in a steady week what is parsed is that week's new sources, and anything an
earlier run left unparsed with them. The other choice, parsing only the imported snapshot's
sources, breaks after a parser-version bump: the new version's directory would hold one week's
sources and aggregates built from them alone, published as the current store. So:

* A caselist whose current version directory holds nothing — never parsed, or the first run after a
  parser or profile version changed — is parsed **in full**, minutes rather than seconds. The
  summary counts it (`full_parses`), so a full parse is never mistaken for a large week. Since
  `v1-e40-t08` the first run on a new parser version does this for every caselist it follows, before
  its index stage, so the index it builds is of the new version.
* A directory a killed run left partly filled is completed: what it recorded is skipped, the rest
  is parsed, and the aggregates are rebuilt from all of it.
* A caselist the run did not import into and owes nothing is not touched, whatever its directory
  holds.

**Published where the pull publishes.** With a bucket, each caselist's version directory is then
copied to it by the publisher `caselist parse --publish` uses, which uploads whatever the bucket
lacks of the whole directory, so a caselist a previous run could not publish is caught up by the
next run, which still owes its parse. It is not attempted once a login is known to be missing: the publish
stage pended on one, or the aggregates were just rebuilt from this machine's copy of the suppression
list alone, which must never be what is published.

**What a parse stage cannot do is touch what came before it.** The import and the raw publish are
finished, and written down, before the stage starts, and the stage writes nothing to the
pending-work file. Every way it can go wrong is a line in the summary:

* *Failed*, with the code of each failure (`error_codes`): a caselist whose failure rate is over the
  threshold in a run large enough for the rate to be judged
  (:data:`~debate_core.application.caselist_parse.PARSE_FAILURE_RATE_EXCEEDED`), an occurrence
  table, here or in the bucket, stamped with a newer fingerprint version than this build's, which is
  left as it was (`NEWER_FINGERPRINT_TABLE`, `v1-e34-t29`), a store that did not answer or
  refused, an object the bucket did not confirm (the code `caselist publish` reports it under),
  and anything the pipeline raised, a bug included, which is recorded by its class alone.
  The other caselists are still parsed. A store that did not answer, a refusal and a profile the
  AWS config does not define are true of every caselist still to publish, so the first caselist to
  meet one is the last offered to the bucket (`v1-e29-t09`).
* *Pending*, when the only thing missing is a login for the parsed store's publish. The pending-work
  file holds snapshots, a parsed store is a version directory, and what is owed of it is whatever
  the bucket lacks of the directory on this machine, which the publisher works out again each time;
  the parse-owed file keeps the caselist owed (`v1-e40-t08`). The command the stage names finishes
  it (below), as does the next pull with a session; `caselist pull --publish-pending` does not.

**Which command finishes each caselist** (`v1-e34-t31`). Every caselist whose parsed store the
stage did not publish complete is a :class:`ParsedStoreOwed` in the summary
(`parsed_stores_owed`) and in the run's details, and the stage's fix, its reason when pending and
the banners name each one's own command:

* `caselist parse --caselist <slug> --publish-only` (`v1-e31-t30`) when only the publish is owed:
  the stage rebuilt the caselist's aggregates, the list did not fall back to the run's own copy
  while it did, and the run's working copy is still there afterwards
  (`working_copy_outlives_the_run`, local mode).
* `caselist parse --caselist <slug> --publish`, which rebuilds first, for every other: aggregates
  rebuilt from the run's own copy of the list alone, which must never be what is published; a
  rebuild that raised; and every caselist of a run whose working copy goes with it, so that the
  directory `--publish-only` would publish, wherever it is run, is not the one the stage rebuilt.

Each caselist is decided by what the stage saw of it, never by the machine or the environment, and
what cannot be told is named `--publish`: details an earlier build wrote name no caselist, and their
banner gives :data:`~debate_core.application.sync_runs.PARSE_COMMAND`.

**A bucket-mode run names no command** (`v1-e40-t18`). Its working copy is on the cloud task's
ephemeral storage and the parsed store is the cloud run's, so either command, run on the operator's
Mac, would rebuild the Mac's own working copy and publish it over the cloud run's. The stage's fix,
its reason when pending and the banners name the cloud cure instead
(:func:`cloud_parse_cure`): the next cloud run, weekly or started by hand, whether or not it imports
into the caselist, restores the bucket's parsed store, parses what it lacks and publishes it
(`caselist-cloud-run.md`, "A failed parse stage"). The pull is told it is in bucket mode by the
composition root (`bucket_mode`); the banners read it from the run's details (`bucket_run`).

**Nor does a bucket-mode run point at the Mac otherwise** (`v1-e40-t22`). A stage over its failure
rate names the failures file the cloud run publishes with the parsed store, not `caselist parse
--failures`, which lists the Mac's own store (`caselist-cloud-run.md`, "A parse stage over its
failure rate"). A table a newer build stamped names a new image for the cloud run, not a build for
the weekly agent (:attr:`NewerFingerprintTable.cloud_fix
<debate_core.application.caselist.occurrence_table_guard.NewerFingerprintTable.cloud_fix>`).

The stage is not in :data:`REQUIRED_STAGES`, so by `v1-e34-t13`'s rule none of this changes the
command's exit status: the run captured everything.

## The search index stage

After parse, the student search pilot's index (`v1-e39-t09`): rebuilt from the parsed store when
its digests changed since the newest local index, and published to this environment's bucket when
`current.json` is behind it and there is a session.
:class:`~debate_core.application.search_index_refresh.SearchIndexRefresh` decides each step; this
module runs it, for the run's configured caselists plus `openev`, and records what it reports. It
runs whether or not the run imported anything, because a parse by hand or a removal changes the
store too. It is skipped when this run's parse stage failed, since an index of what a failed parse
left is not one to publish; and it is told the run has no session when the publish or the parse
stage pended for want of one, so that it builds and does not try the bucket. Like parse it is not in
:data:`REQUIRED_STAGES`: it can fail, and its publish can pend, without touching the exit status.
A pending index publish is in no file: what is owed is `current.json` naming another index than
the newest local one, which the next run with a session works out again.

## Credentials, and stages that come back later

The local stages need no AWS session. If the operator's SSO session has expired, the S3 adapter
raises :class:`~debate_core.application.errors.StoreCredentialsExpired`; the publish and report
stages are then recorded as **pending**, and the next run — or `caselist pull --publish-pending` —
completes them. What the publish owes is in a small local file, the pending-work file; what the
report stage did not compare is in the run's details (`v1-e34-t28`). Nothing that was captured is
lost by a login that timed out overnight.

**Only an expired session is pending** (`v1-e34-t13`). A refusal is not a login that timed out, and
logging in again fixes neither kind: a :class:`~debate_core.application.errors.LocalStoreAccessDenied`
is the operating system refusing a directory under this machine's data directory, and any other
:class:`~debate_core.application.errors.StoreAccessDenied` is the bucket refusing a profile that
is signed in and lacks a grant. Each fails its stage, with the fix that applies in the stage's
`hint`, and the snapshots not yet published stay owed for the run after the fix. A bucket that did
not answer (:class:`~debate_core.application.errors.StoreUnavailable`) fails the publish stage the
same way, and for the same reason the snapshots stay owed: the next run publishes them. A profile
the AWS config does not define (:class:`~debate_core.application.errors.StoreProfileNotConfigured`)
fails the stage with `STORE_PROFILE_NOT_CONFIGURED` and is not pending (`v1-e29-t07`).

**A manifest file is this machine's store too** (`v1-e34-t19`). A manifest is read and written by
the path the store names for it, and a `PermissionError` there is the same
:class:`~debate_core.application.errors.LocalStoreAccessDenied`, naming the manifest directory
(:mod:`debate_core.application.caselist.manifest`). In an import or in retention it fails the
stage, with the data-directory fix in its hint. In the selection there is no stage to fail and
nothing safe to go on with, so it stops the run before anything is fetched, exactly as an
unreadable manifest directory does.

**What the publisher raises instead of reporting fails the stage, not the run** (`v1-e34-t19`). A
local manifest with a line nobody can read is refused when the publish is planned
(:class:`~debate_core.application.caselist.publish_plan.UnreadableManifest`), outside the
publisher's own per-object accounting. It is that snapshot's failure, under that error's code: the
snapshot is not confirmed, so it stays owed, the snapshots after it are still published, and the
run goes on to its summary, its record and its notification.

**A pending stage keeps what it found first** (`v1-e34-t19`). When a snapshot has ended incomplete
on a code and the session then expires, the stage is pending and carries no error code, as ever.
The code is kept on the stage as an *earlier finding* (:attr:`StageRecord.earlier_findings`),
which the exit status never reads, so that the run can say a login alone will not finish the job.

**A check cut short is made again** (`v1-e34-t28`, the PM's ruling of 2026-10-22). The report stage
compares what the publish confirmed, snapshot by snapshot, and the pending-work file holds only
publishes. So when the session expired part-way through the comparison, or before it, because the
publish itself pended, what was published and not compared was owed by nothing: the next run
compared only what it published. The stage now names those snapshots
(:attr:`StageRecord.not_compared`), the run's details keep them, and the next `caselist pull`,
scheduled or by hand, or `caselist pull --publish-pending` hands the newest run's list back to the
report stage. It compares them after what that run publishes, by the same code and the same rules,
and a run cut short again owes what it did not reach. Slugs and snapshot names, nothing else.
Details an older build wrote have no list and owe nothing; only the newest run's list is read
(:func:`~debate_core.application.sync_runs.comparisons_owed_by_the_newest_run`), and a dry run
compares nothing. The run's record outcome is `publish_pending` for a report stage pending alone,
as for any stage waiting on the login.

## What the pending-work file holds

Every snapshot this machine has imported and the bucket has not confirmed complete: nothing more
is promised of it, and nothing less (`v1-e34-t18`). And, since the PM's ruling of 2026-10-16
(`v1-e34-t26`), every snapshot the report stage found with the bucket's manifest differing from
this machine's and nothing else, once (below). One function says what the publish stage owes,
:func:`snapshots_still_owed`, and the publish stage writes its answer down however the stage ends:
completed, failed on a code, stopped by a refusal or an outage, or pending on an expired session.
No ending keeps a rule of its own. Before this, the expired-session ending wrote only the snapshots
it had not reached, so one left incomplete earlier in the same stage was owed by nothing, and one
owed from before that the stage had just published stayed in the file.

* **Owed before it is attempted.** The stage writes the file before its first upload, with
  everything it is about to publish, and again when it ends. A run that is killed in between, as
  one is when the Mac shuts down under it, has therefore already written down what it owes. The
  file may then name a snapshot the bucket did confirm; the next run finds it complete and takes
  it off. It names too much for a week, never too little.
* **Confirmed means the publisher's word and no weaker one**:
  :attr:`~debate_core.application.caselist.publish_service.PublishReport.succeeded`, which is every
  source's digest read back from the bucket and the manifest after them. A snapshot that was
  attempted is not thereby confirmed.
* **A snapshot this machine holds no manifest for is not owed**
  (:class:`~debate_core.application.caselist.publish_service.NothingToPublish`). No run here can
  ever publish it, so owing it would fail every run from then on. The stage reports it, with its
  code, in the run that finds it, and it leaves the file.
* **A drifted manifest is owed again, once** (`v1-e34-t26`). This machine's manifest is the
  record and the bucket's copy follows it. The report stage compares what the publisher just
  confirmed; a snapshot it finds with a manifest mismatch alone goes back into the file, behind
  what is there, so the next run publishes it again and the mismatch is retried by itself. Any other
  drift, a manifest the bucket lacks or a source with other bytes, alone or beside it, is a
  person's and is owed nothing. Never a third time: a snapshot an earlier run owed again for this,
  and every run since still owed, that drifts again after its republish is reported for a person
  instead. The run log says which is which
  (:func:`~debate_core.application.sync_runs.snapshots_owed_again_for_drift`); :func:`run_pull`
  reads it and hands it to the run. The entries are the shape every other entry has, so a build
  from before this reads and publishes them.
* **A file that cannot be read is never written over** (:class:`PendingWorkUnreadable`). It may
  name snapshots nothing else remembers, and a run that took it for empty would replace it. The
  publish stage fails on it, with a hint naming the file by what it is for, and leaves it for a
  person. What the run itself imported needs nothing from the file and is published all the same;
  anything of that the bucket did not confirm is named in the stage's reason, because it could be
  written nowhere. Every state file here is written to a second file in the same directory, put on
  the disk, and renamed into place (:func:`write_state_file`), so neither a run that dies while writing
  nor a power cut just after it can be what cut it short.

## What a failed stage records

A sentence, for a person, and **the error code of each failure**, for the command
(:attr:`StageRecord.error_codes`, `v1-e34-t13`): the code
:func:`~debate_core.application.errors.reported_error_code` gives the exception, which is the one
the CLI reports that exception under when it ends a command. `caselist pull` decides its exit
status from the codes of the failed required stages (:attr:`RunSummary.failure_codes`): a run that
failed only on causes a retry may cure — a store or OpenCaselist not answering — is told apart from
one that met a verdict, such as an archive that cannot be read. Which codes a retry may cure is the
command's list, not this module's. The one failure this module renames is the site's daily
limiter refusing a camp download (:class:`DailyDownloadLimitReached`): it arrives as the same
rate-limit error a burst does, and it is a verdict for the day.

The one thing the local stages read from the bucket is the removal suppression list: the importers
and the skip of a removed camp file read both copies when there is a bucket. When the bucket's copy
cannot be read for want of a login — credentials missing or expired, and nothing else — they read
this machine's copy alone, and the run says so: `suppression_list_local_copy_only` in the summary
carries the reason, and the select or import stage that fell back adds a sentence to its own. An
access denial or an unreadable list is not a login that timed out, and still fails the import. See
:class:`~debate_core.application.caselist.suppression.LocalFallbackSuppressionList` for why this is
safe while one machine imports, and the condition for revisiting it.

## Which run a `caselist pull` is

:func:`run_pull` chooses between the three things the command can be asked for — a dry run, a
whole run, or completing the publishes an earlier run deferred — and runs the two that write
anything inside :class:`~debate_core.application.sync_runs.SyncRunMonitor`. It takes a factory for
this service rather than the service itself, because building it is where an API this installation
has not turned on is refused, and that refusal has to be recorded like any other.

## One run at a time

A run holds an exclusive lock on `<state_dir>/caselist-sync.lock` for its whole duration. A second
run exits immediately with :class:`SyncRunInProgress` rather than interleaving two imports of the
same caselist.

## What is logged and summarised

Counts, caselist slugs, snapshot dates, archive names and digests. Never the caselist_token, never
a school, a team code, a debater's initials, a disclosure path or a camp file's title
(`docs/policies/caselist-data-use.md` rule 4). The per-run JSON summary obeys the same rule: it is
written for an operator and for `v1-e34-t03`'s run log, and it carries no personal data at all.

A camp download is named `openev-<id>`, with `sha256 <first 12 hex>` where the run has its bytes,
the form the retention stage names it by. Its inbox name, `openev-<id>-<file name>`, carries the
camp file's title, so it stays in memory where the run needs it to find the file and is never
serialised; a failed fetch or import whose error quotes it has it taken out of the stage's reason
(`v1-e34-t12`).

A failed stage's reason, error codes and hint name no path on this machine either (`v1-e34-t13`): a
refused directory is named by its role, and an error that quotes a file under the data directory
or the inbox has that directory replaced by its name.

## When each stage ran, and how full the data volume got (`v1-e40-t03`)

ADR-0020 could not time a run's stages from what a run left behind, so the summary now says when
each stage that ran started and ended (:attr:`RunSummary.stage_times`), and the run's details keep
the same (:mod:`debate_core.application.sync_runs`). A stage a dry run only planned has no times.

The cloud run works on a restored copy in a fixed ephemeral volume of 100 GiB, which the season's
corpus grows into. With `storage.volume_warning_percent` set, as the cloud task sets it to 70, the
run reads how full the data directory's volume is after every stage it times and keeps the fullest
reading (:attr:`RunSummary.data_volume`); past the threshold, the summary says so, so the volume is
resized before a run fills it. Unset, the default and the Mac's case, nothing is read: a laptop's
disk is not the run's to judge. A reading that fails costs the run its reading, never a stage.

## How much memory each stage had used (`v1-e40-t31`)

The parse's measurement (`docs/data/caselist-parse-memory.md`) found the run's main process is what
grows, so the cloud task's size has to come from what real runs used. Each stage the run times also
records, as it ended, the container's memory high-water mark (its cgroup's peak) and the main
process's own, read by `v1-e40-t32`'s
:func:`~debate_core.application.caselist.memory_high_water.read_memory_high_water`
(:attr:`StageTime.memory`). Both are read on every machine; a figure that cannot be read, as the
container's on the Mac, is left out of the summary, never written as zero.

## What it logs as it goes (`v1-e40-t43`)

A run's result is one line when it ends, so the hand run of 2026-11-05 left its log empty for over an
hour, and a run downloading or parsing could not be told from one that had hung. The run now tells
its `on_line` of each step as it starts and as it ends, in
:mod:`~debate_core.application.caselist.step_lines`' lines, the ones `caselist backfile-import`
writes (`v1-e40-t32`):

* in bucket mode, the restore (:data:`RESTORE_STEP`), before any stage;
* each stage the run times, as `stage_times` records it, with that entry's seconds and memory
  figures, the stage's counts (:func:`_stage_counts`, under the summary's own names) and its
  outcome. A landscape stage with no landscape service installed has no lines;
* in bucket mode, each save of the run-state bundle (:data:`SAVE_BUNDLE_STEP`), after the publish
  stage and after the run, and the save of the state files at its end
  (:data:`SAVE_STATE_FILES_STEP`);
* during the parse, its progress: a line once it knows how many sources a caselist has, then every
  :data:`~debate_core.application.caselist.step_lines.PARSE_PROGRESS_INTERVAL_SECONDS`, and one
  when the caselist's last source is done, each with the sources done and left and the caselists
  done and left.

Step names and counts only: never a caselist, school, team, tournament, file name or path. A stage
that fails without raising ends `step_ended` with the outcome `failed`, and one that raises (a
SIGTERM's cancellation, an expired token) ends `step_failed`. Every line comes before the run's
result, which the CLI writes once this module has returned.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import shutil
import time
from collections.abc import Awaitable, Callable, Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from types import TracebackType
from typing import TYPE_CHECKING, Final, Protocol, Self, cast

from debate_core.application.caselist.backfiles import refuse_backfiles
from debate_core.application.caselist.evidence_listing import (
    LocalEvidence,
    local_file,
    snapshots_before_full_archive,
)
from debate_core.application.caselist.import_service import CaselistImportService, ImportReport
from debate_core.application.caselist.later_manifests import CompleteArchiveRecount, LaterManifests
from debate_core.application.caselist.manifest import (
    full_archive_manifest_key,
    manifest_key,
    read_manifest_file,
    read_manifest_lines,
    write_manifest,
    write_manifest_lines,
)
from debate_core.application.caselist.memory_high_water import MemoryHighWater, read_memory_high_water
from debate_core.application.caselist.occurrence_table_guard import NewerFingerprintTable
from debate_core.application.caselist.openev_import_service import (
    OpenEvImportReport,
    OpenEvImportService,
)
from debate_core.application.caselist.openev_manifest import (
    OpenEvUpstream,
    openev_manifest_key,
    openev_release_name,
)
from debate_core.application.caselist.pipeline import STORED_CLASSIFICATIONS, Classification
from debate_core.application.caselist.publish_plan import (
    InvalidPublishTarget,
    full_archive_date,
    full_archive_snapshot,
    manifest_prefix,
    snapshot_of_manifest_key,
    validate_publish_target,
)
from debate_core.application.caselist.publish_service import (
    CaselistPublishService,
    ManifestOutcome,
    NothingToPublish,
    SourceResult,
)
from debate_core.application.caselist.recent_run import RecentRunRecorded
from debate_core.application.caselist.status_service import (
    CASELIST_DRIFT,
    CaselistStatusService,
    NoCaselistEvidence,
    SnapshotStatus,
)
from debate_core.application.caselist.step_lines import (
    PARSE_PROGRESS_INTERVAL_SECONDS,
    OpenStep,
    ParseProgress,
    SourceProgress,
    StepEvent,
    StepLine,
    logged_step,
    say_nothing,
)
from debate_core.application.caselist.suppression import LocalFallbackSuppressionList, load_suppression_state
from debate_core.application.caselist_parse import PARSE_FAILURE_RATE_EXCEEDED
from debate_core.application.errors import (
    UNMODELLED_ERROR_CODE,
    DomainError,
    LocalStoreAccessDenied,
    ProviderRateLimited,
    StoreAccessDenied,
    StoreCredentialsExpired,
    StoreError,
    StoreProfileNotConfigured,
    StoreUnavailable,
    UnreadableArchive,
    reported_error_code,
    reported_error_message,
)
from debate_core.application.landscape_restored_copy import LANDSCAPE_RUNBOOK
from debate_core.application.ports.archive import ArchiveEntry, ArchiveMember
from debate_core.application.ports.caselist_session import KeychainFailure
from debate_core.application.ports.caselist_source import (
    OPENEV_INBOX_PREFIX,
    ArchiveKind,
    ArchiveListing,
    CaselistArchiveSource,
    CaselistAuthExpired,
    CaselistTokenMissing,
    DownloadedFile,
    OpenEvFile,
    openev_id_of_inbox_name,
    openev_inbox_name,
)
from debate_core.application.ports.parsed_store import OPENEV_STORE
from debate_core.application.ports.suppression import (
    SuppressionAction,
    SuppressionList,
    SuppressionState,
    camp_path_disclosure,
)
from debate_core.domain.caselist import CASELIST_SLUG_PATTERN, Acquisition, Event

if TYPE_CHECKING:  # pragma: no cover - sync_runs imports this module, so its types are named only
    from debate_core.application.sync_runs import (
        BucketRunDetails,
        SyncRunDetails,
        SyncRunMonitor,
        SyncRunRecord,
    )

__all__ = [
    "archive_entries",
    "BULK_DOWNLOAD_WINDOW",
    "CLOUD_FAILURE_RATE_RUNBOOK",
    "CLOUD_PARSE_STAGE_RUNBOOK",
    "CLOUD_REFUSED_TOKEN_SECRET_CURE",
    "CLOUD_REFUSED_TOKEN_SECRET_RUNBOOK",
    "DEFAULT_BULK_DOWNLOADS_PER_DAY",
    "DEFAULT_FULL_ARCHIVE_INTERVAL_DAYS",
    "INBOX_PARTIAL_DIRECTORY",
    "LOCK_FILENAME",
    "OPENEV_DELIVERIES_FILENAME",
    "PARSE_OWED_FILENAME",
    "PENDING_WORK_FILENAME",
    "RESTORE_STEP",
    "RUN_SUMMARY_SCHEMA_VERSION",
    "SAVE_BUNDLE_STEP",
    "SAVE_STATE_FILES_STEP",
    "SKIP_TODAY_SECONDS",
    "TOKEN_UNREADABLE_CODE",
    "ArchiveReader",
    "ArchiveSelection",
    "CaselistParseStage",
    "CaselistSyncService",
    "DailyDownloadLimitReached",
    "DataVolumeUsage",
    "DownloadLedger",
    "DriftKind",
    "FullArchiveImport",
    "FullArchivePlan",
    "FullArchiveRefused",
    "FullArchiveRotation",
    "InboxFileKind",
    "InboxFileVerdict",
    "InboxRetention",
    "LandscapeStage",
    "SearchIndexStage",
    "SearchIndexStageCounts",
    "SearchIndexStageReport",
    "LandscapeStageResult",
    "NoCaselistsConfigured",
    "OpenEvDeliveries",
    "OpenEvDelivery",
    "OpenEvSelection",
    "ParseStageCounts",
    "ParsedCaselist",
    "FullParseOwed",
    "ParseOwed",
    "ParseOwedUnreadable",
    "ParsedStoreOwed",
    "ParsesOwed",
    "PendingSnapshot",
    "PendingWork",
    "PendingWorkUnreadable",
    "PublishedParsedStore",
    "PullBracket",
    "PulledRun",
    "RetentionDecision",
    "RunSummary",
    "SelectionDecision",
    "SnapshotDrift",
    "StageOutcome",
    "StageRecord",
    "StageTime",
    "SyncPlan",
    "SyncRunInProgress",
    "SyncStage",
    "UndatedArchive",
    "UnknownSyncEvent",
    "VolumeReading",
    "append_state_line",
    "camp_path_of_manifest_row",
    "caselists_to_parse",
    "cloud_parse_cure",
    "decide_full_archives",
    "fix_for",
    "refused_its_token_secret",
    "full_archive_of_inbox_name",
    "inbox_files",
    "message_for",
    "next_cloud_run",
    "openev_id_of_inbox_name",
    "parse_command",
    "parses_owed_sentence",
    "read_volume",
    "remove_state_file",
    "run_pull",
    "search_index_stores",
    "snapshots_still_owed",
    "weekly_archive_of_inbox_name",
    "why_no_search_index_stage",
    "within_daily_budget",
    "write_state_file",
]

logger = logging.getLogger(__name__)

DEFAULT_BULK_DOWNLOADS_PER_DAY: Final = 5
"""OpenCaselist's own ceiling on bulk archive downloads per user per day (`weeklyLimiter`)."""

DEFAULT_FULL_ARCHIVE_INTERVAL_DAYS: Final = 30
"""How old a caselist's newest complete archive may be before the rotation refreshes it (`v1-e34-t04`)."""

SKIP_TODAY_SECONDS: Final = 3600.0
"""A `Retry-After` at or above this is the daily limiter, not a burst: stop fetching, run on.

An hour rather than a day, because the transport already sleeps through anything shorter than
`caselist.max_retry_wait_seconds` (300 s by default) and reports the rest. Any wait this long means
no further archive is coming today, whatever number the server chose to state.
"""

INBOX_PARTIAL_DIRECTORY: Final = ".partial"
"""Downloads in progress, written by the client. Never read as an archive (v1-e34-t01 review)."""

LOCK_FILENAME: Final = "caselist-sync.lock"
PENDING_WORK_FILENAME: Final = "caselist-sync-pending.json"
PARSE_OWED_FILENAME: Final = "caselist-sync-parse-owed.json"
"""The parses this machine's runs owe (`v1-e40-t08`). See :class:`ParseOwed`."""

DOWNLOAD_LEDGER_FILENAME: Final = "caselist-sync-download-starts.json"
"""When each bulk download started, for the rolling window. See :class:`DownloadLedger`."""

OPENEV_DELIVERIES_FILENAME: Final = "caselist-sync-openev-deliveries.json"
"""What each OpenEv id delivered when this machine imported it. See :class:`OpenEvDeliveries`."""

OPENEV_DELIVERIES_SCHEMA_VERSION: Final = 1

BULK_DOWNLOAD_WINDOW: Final = timedelta(hours=24)
"""How far back the daily bulk-download ceiling counts: a rolling day, not a calendar one."""

DOWNLOAD_LEDGER_SCHEMA_VERSION: Final = 1

RUN_SUMMARY_SCHEMA_VERSION: Final = 5
"""The shape of :meth:`RunSummary.as_json`.

Version 2 (`v1-e34-t06`) reports the download window as `bulk_download_window_start` and
`bulk_downloads_spent_in_window`. The summaries written before it carry no version and report
`bulk_downloads_spent_today` instead; nothing reads them back, and `caselist runs` reads the run
log (:mod:`debate_core.application.sync_runs`), whose records have neither field.

A key added since leaves the version as it is (`v1-e34-t07`'s rule): it changes no existing key, and
nothing reads a summary back. Under version 2 these were `note`, `openev_skipped_as_removed`
(`v1-e34-t07`), `inbox_retention` (`v1-e34-t11`) and an OpenEv selection's `revision_of`
(`v1-e34-t08`). Under version 5 it is `earlier_findings` on every entry of `stages` (`v1-e34-t19`):
unlike `error_codes`, nothing is decided from it, so the rule applies and the version stays. So are
`drift` on every entry of `stages` and the top-level `held_by_request` (`v1-e34-t23`): the report
stage's findings with their kind, and the uploads a removal's hold refused, by request. So are
`openev_id` and `reason` on an `inbox_retention` entry removed as a camp release of junk alone
(`v1-e34-t15`): a removed entry carried no `reason` before, and its one value, `junk_only`, is one
no `kept` entry carries, so a filter on `kept[].reason` reads what it read before.

Version 3 (`v1-e34-t12`) removes an OpenEv selection's `inbox_name`, `openev-<id>-<file name>`,
because a camp file's name is its title, and adds `inbox_file`, the start of the download's SHA-256
when the run had its bytes. A key removed is not additive, so the version moves. No code reads the
summary back; the operator reads it with `jq`, and a filter on `inbox_name` now finds nothing.

Version 4 (`v1-e34-t13`) adds `error_codes` and `hint` to every entry of `stages`. Additive, and
the version moves all the same (PM decision): the two are what the command's exit status is decided
from, so a reader has to be able to tell a summary that has no failure codes from one written before
there were any. Nothing reads a summary back, of any version. What `caselist runs` and the run
monitor read is the run log (:mod:`debate_core.application.sync_runs`), whose record schema this
does not touch, so a newer build and the installed agent's older one read each other's records.

Version 5 (`v1-e34-t17`) replaces `cards_parsed` and `parse_failures` with one object, `parse`: the
parse stage's counts (:class:`ParseStageCounts`), or `null` when the stage parsed nothing. Two keys
removed, so the version moves; no stage ever filled them, and both were `0` in every summary
written. The run log's record schema is untouched again: the stage's counts reach `caselist runs`
in the parse stage's `reason`, which every build reads. Under version 5, `search_index` (`v1-e39-t09`)
is added: the search index stage's index id, sizes and warnings (:class:`SearchIndexStageCounts`),
or `null` when the stage did not run. A key added, so the version stays. So are `stage_times` and
`data_volume` (`v1-e40-t03`): when each stage started and ended, and how full the data directory's
volume got, or `null` when the run read no volume. So is each stage time's `memory` (`v1-e40-t31`):
the memory high-water marks that could be read as the stage ended, left out when none could.
"""
RUN_SUMMARY_DIRECTORY: Final = "caselist-sync-runs"

OPENEV_PUBLISH_TARGET: Final = "openev"
"""What `caselist publish --caselist` takes for camp files (`publish_plan.validate_publish_target`)."""


# ------------------------------------------------------------------------------------------------
# What the run is made of
# ------------------------------------------------------------------------------------------------


class SyncStage(StrEnum):
    """The stages of one run, in the order they are attempted."""

    SELECT = "select"
    """List each caselist's archives and the OpenEv files, and decide what to fetch."""

    DOWNLOAD = "download"
    IMPORT = "import"
    PUBLISH = "publish"
    """Sources and manifests to the evidence bucket. Needs an AWS session."""

    PARSE = "parse"
    """Optional (`v1-e31-t06`, wired by `v1-e34-t17`). Skipped with a reason when it is turned off."""

    SEARCH_INDEX = "search_index"
    """Optional (`v1-e39-t09`). Rebuilds the search pilot's index when the parsed store changed, and
    publishes it; its publish needs an AWS session and pends without one."""

    LANDSCAPE = "landscape"
    """Optional (`v1-e32-t05`). Skipped with a reason when no landscape service was wired in."""

    REPORT = "report"
    """Confirm the published snapshots against the bucket. Needs an AWS session, so it can pend."""

    RETENTION = "retention"
    """Remove imported downloads whose snapshot the bucket confirms from the inbox (`v1-e34-t11`)."""


#: The stages that put bytes somewhere durable. A run is a failure only if one of these is.
REQUIRED_STAGES: Final = (SyncStage.SELECT, SyncStage.DOWNLOAD, SyncStage.IMPORT, SyncStage.PUBLISH)

#: The stages that need an AWS session and are deferred together when it has expired.
DEFERRABLE_STAGES: Final = (SyncStage.PUBLISH, SyncStage.REPORT)


class StageOutcome(StrEnum):
    """How one stage of a run ended."""

    COMPLETED = "completed"
    PLANNED = "planned"
    """A dry run worked out what the stage would do and did none of it."""

    SKIPPED = "skipped"
    """Not applicable to this run, with a reason: nothing to do, or no service wired in."""

    PENDING = "pending"
    """Deferred to a later run, recorded in the pending-work file. Credentials had expired.

    That and nothing else (`v1-e34-t13`): a store that refused the request, on this machine or in
    the bucket, is :attr:`FAILED`, because logging in again does not fix it.

    The parse stage is pending on the same cause and is in no file (`v1-e34-t17`): what it owes is
    its parsed store's publish, which the next publish of that store works out from the bucket.
    """

    FAILED = "failed"
    """Attempted and did not succeed. Fatal only for a stage in :data:`REQUIRED_STAGES`.

    The record's `error_codes` say on what, one code for each failure.
    """


class DriftKind(StrEnum):
    """What differs in a snapshot the report stage found not in sync (`v1-e34-t23`).

    The first two are `v1-e30-t12`'s :class:`~debate_core.application.caselist.status_service.
    MismatchKind`; the other two are the rest of what makes a snapshot drift.
    """

    MANIFEST = "manifest"
    """The bucket holds the snapshot's manifest with other bytes: this machine rewrote it after it
    was published, and `caselist publish` uploads it again."""

    SOURCE = "source"
    """The bucket holds a source with other bytes than its key names, which needs a person."""

    MISSING = "missing"
    """A manifest or a source is missing on one side."""

    SUPPRESSED_ROWS = "suppressed_rows"
    """This machine's manifest has a stored row the suppression list stops: a removal unfinished."""


_DRIFT_KIND_WORDS: Final = {
    DriftKind.MANIFEST: "manifest mismatch",
    DriftKind.SOURCE: "source mismatch",
    DriftKind.MISSING: "something missing",
    DriftKind.SUPPRESSED_ROWS: "suppressed rows",
}


@dataclass(frozen=True, slots=True)
class SnapshotDrift:
    """One snapshot the report stage found not in sync, and what differs. A slug, a name and kinds."""

    caselist: str
    snapshot: str
    kinds: tuple[DriftKind, ...]

    @classmethod
    def of(cls, status: SnapshotStatus) -> SnapshotDrift:
        kinds = (
            (DriftKind.MANIFEST,) * status.manifest_mismatched
            + (DriftKind.SOURCE,) * bool(status.source_mismatches)
            + (DriftKind.MISSING,) * status.incomplete
            + (DriftKind.SUPPRESSED_ROWS,) * bool(status.suppressed_rows)
        )
        return cls(caselist=status.caselist, snapshot=status.snapshot, kinds=kinds)

    @property
    def sentence(self) -> str:
        """`<caselist> <snapshot> (<what differs>)`, as the stage's reason names it."""
        named = f"{self.caselist} {self.snapshot}"
        return f"{named} ({', '.join(_DRIFT_KIND_WORDS[one] for one in self.kinds)})" if self.kinds else named

    def as_json(self) -> dict[str, object]:
        return {
            "caselist": self.caselist,
            "snapshot": self.snapshot,
            "kinds": [str(one) for one in self.kinds],
        }


@dataclass(frozen=True, slots=True)
class StageRecord:
    """One stage's outcome, and the one sentence that says why it was that."""

    stage: SyncStage
    outcome: StageOutcome
    reason: str | None = None
    error_codes: tuple[str, ...] = ()
    """The error code of each failure a :attr:`StageOutcome.FAILED` stage recorded, once each, in
    the order they were met; empty for every other outcome (`v1-e34-t13`).

    The code :func:`~debate_core.application.errors.reported_error_code` gives the failure:
    `STORE_UNAVAILABLE`, `PROVIDER_UNAVAILABLE`, `UNREADABLE_ARCHIVE`. See "What a failed stage
    records" in the module docstring.
    """

    hint: str | None = None
    """The fix that applies, when the failure has one a sentence can state; else `None`.

    Set for a store that refused the stage: a permission under this machine's data directory, or a
    grant the AWS profile lacks. It names a directory by its role and never by its path.
    """

    earlier_findings: tuple[str, ...] = ()
    """What a :attr:`StageOutcome.PENDING` stage had already found when the session expired: the
    error code of each failure it met first, once each, in the order they were met (`v1-e34-t19`).

    A publish that left a snapshot incomplete on a checksum mismatch and then lost its session is
    pending, and :attr:`error_codes` stays empty: `v1-e34-t13`'s rule that a pending stage carries
    no failure code for the exit is unchanged, and nothing here is read by
    :attr:`RunSummary.failure_codes`. But the login alone will not finish that publish, and until
    the retry reports it this is the only place that says so. Empty for every other outcome: a
    failed stage's codes are its :attr:`error_codes`.
    """

    drift: tuple[SnapshotDrift, ...] = ()
    """The report stage's findings: each snapshot it found not in sync, and what differs
    (`v1-e34-t23`). On a failed stage, and on one pending on an expired session for what it found
    before the session expired. Empty for every other stage."""

    not_compared: tuple[PendingSnapshot, ...] = ()
    """What a pending report stage was to compare and did not, because the session had expired
    (`v1-e34-t28`): what the run published, and what an earlier run's check owed, that it never
    reached. The run's details keep it, and the next pull or `caselist pull --publish-pending`
    compares exactly these. Empty for every other stage and outcome."""

    def as_json(self) -> dict[str, object]:
        return {
            "stage": str(self.stage),
            "outcome": str(self.outcome),
            "reason": self.reason,
            "error_codes": list(self.error_codes),
            "hint": self.hint,
            "earlier_findings": list(self.earlier_findings),
            "drift": [one.as_json() for one in self.drift],
            # Additive (`v1-e34-t28`): the version stays.
            "not_compared": [one.as_json() for one in self.not_compared],
        }


@dataclass(frozen=True, slots=True)
class StageTime:
    """When one stage of a run started and ended, by the run's own clock (`v1-e40-t03`)."""

    stage: SyncStage
    started_at: datetime
    finished_at: datetime
    memory: MemoryHighWater | None = None
    """The memory high-water marks read as the stage ended (`v1-e40-t31`), or `None` when none was read."""

    @property
    def duration_seconds(self) -> float:
        return (self.finished_at - self.started_at).total_seconds()

    def as_json(self) -> dict[str, object]:
        body: dict[str, object] = {
            "stage": str(self.stage),
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat(),
            "duration_seconds": round(self.duration_seconds, 3),
        }
        figures = self.memory.as_json() if self.memory is not None else {}
        if figures:
            # Additive (`v1-e40-t31`): the version stays, and a figure that was not read is left out.
            body["memory"] = figures
        return body


@dataclass(frozen=True, slots=True)
class VolumeReading:
    """How big the volume a directory is on is, and how much of it is used, in bytes."""

    total_bytes: int
    used_bytes: int


def read_volume(directory: Path) -> VolumeReading:
    """The volume `directory` is on, as :func:`shutil.disk_usage` reads it."""
    usage = shutil.disk_usage(directory)
    return VolumeReading(total_bytes=usage.total, used_bytes=usage.used)


@dataclass(frozen=True, slots=True)
class DataVolumeUsage:
    """The fullest the data directory's volume was after any stage of a run (`v1-e40-t03`).

    Bytes, a percentage and a stage name, never a path. ADR-0020 (1) 2: the cloud run's ephemeral
    volume is enlarged once a run passes `warning_percent`, before a run fills it.
    """

    total_bytes: int
    peak_used_bytes: int
    peak_after: SyncStage
    """The stage after which the volume was fullest."""

    warning_percent: int

    @property
    def peak_percent(self) -> float:
        return 100.0 * self.peak_used_bytes / self.total_bytes if self.total_bytes else 0.0

    @property
    def passed_warning(self) -> bool:
        """Strictly past the threshold, compared in whole bytes: exactly 70% has not passed 70%."""
        return self.peak_used_bytes * 100 > self.warning_percent * self.total_bytes

    @property
    def warning(self) -> str | None:
        """The sentence the summary carries when the volume passed the threshold, else `None`."""
        if not self.passed_warning:
            return None
        return (
            f"the data volume was {self.peak_percent:.1f}% used after the {self.peak_after} stage, "
            f"past the {self.warning_percent}% warning: enlarge it before a run fills it"
        )

    def as_json(self) -> dict[str, object]:
        return {
            "total_bytes": self.total_bytes,
            "peak_used_bytes": self.peak_used_bytes,
            "peak_percent": round(self.peak_percent, 1),
            "peak_after": str(self.peak_after),
            "warning_percent": self.warning_percent,
            "warning": self.warning,
        }


class SelectionDecision(StrEnum):
    """What the run decided to do about one listed archive or OpenEv file, and why."""

    DOWNLOAD = "download"
    ALREADY_IMPORTED = "already_imported"
    """Its date is not newer than the latest snapshot the local manifests hold.

    For a complete archive: not newer than the newest complete archive this machine holds.
    """

    ALREADY_IN_INBOX = "already_in_inbox"
    """In the inbox and not yet in a manifest: imported from there, without fetching it again."""

    FULL_ARCHIVE_ROTATION_OFF = "full_archive_rotation_off"
    """A complete archive, and this installation's rotation is off (`caselist.full_archive_rotation`).

    `caselist pull --full-archive <slug>` still fetches one. See "The complete archive".
    """

    FULL_ARCHIVE_NOT_DUE = "full_archive_not_due"
    """A complete archive of a caselist refreshed within `caselist.full_archive_interval_days`."""

    FULL_ARCHIVE_WAITS_ITS_TURN = "full_archive_waits_its_turn"
    """Due, but another caselist's goes first: at most one complete archive per run."""

    FULL_ARCHIVE_DEFERRED_FOR_WEEKLIES = "full_archive_deferred_for_weeklies"
    """Due and first in turn, but this run's weeklies left none of the day's bulk downloads."""

    FULL_ARCHIVE_NOT_NEWEST = "full_archive_not_newest"
    """A complete archive older than another the same caselist lists: only the newest is wanted."""

    UNRECOGNISED_NAME = "unrecognised_name"
    """A listed name matching neither archive pattern, so it has no date to file it under."""

    OVER_DAILY_BUDGET = "over_daily_budget"
    """Beyond the 5-per-day bulk ceiling once this run's share was allocated."""

    DEFERRED_BY_RATE_LIMIT = "deferred_by_rate_limit"
    """The server applied the daily limiter mid-run. Fetched on a later run, not lost."""

    NO_EVENT_CONFIGURED = "no_event_configured"
    """An OpenEv file whose event neither its tags nor the configuration state."""

    SKIPPED_AS_REMOVED = "skipped_as_removed"
    """An OpenEv file every member of which the removal suppression list stops.

    Fetching it would only hand the importer bytes it must refuse. Decided from the list on every
    run; see "A camp file that was removed" in this module's docstring.
    """

    SAME_PATH_AS_A_REMOVED_FILE = "same_path_as_a_removed_file"
    """A new OpenEv id at the upstream path of a camp file that was removed.

    How OpenEv re-publishes a file, since nothing upstream replaces bytes under an id. Held back
    rather than fetched: a removal covers a camp's later upload of the same file (PM decision,
    `v1-e34-t07`), and the run says which id it held back.
    """

    SUPPRESSION_LIST_UNREADABLE = "suppression_list_unreadable"
    """Fetched by this machine before, recorded nowhere now, and the list could not be read.

    It may have been removed, and nothing can say until the list can be read, so it is left for a
    run that can read it rather than fetched on a guess.
    """


@dataclass(frozen=True, slots=True)
class ArchiveSelection:
    """One listed archive, and what this run decided about it."""

    caselist: str
    name: str
    kind: ArchiveKind
    archive_date: date | None
    decision: SelectionDecision
    listing: ArchiveListing | None = None
    """The listing itself, for the download stage. Absent from the JSON summary."""

    @property
    def wanted(self) -> bool:
        return self.decision is SelectionDecision.DOWNLOAD

    @property
    def deferred_by_cap(self) -> bool:
        """Wanted, and left for a later run by the daily bulk-download cap (`v1-e34-t03` ac5).

        Both ways the cap shows up count: the budget this run planned against
        (`OVER_DAILY_BUDGET`) and the server's own limiter mid-run (`DEFERRED_BY_RATE_LIMIT`).

        A weekly only. A complete archive the cap held back is the rotation's business, said in
        the summary's `full_archive`: counted here it would read as weekly backlog in the run log,
        whose growing-backlog warning is about weeks waiting to be fetched (`v1-e34-t03`).
        """
        return self.kind is not ArchiveKind.FULL and self.decision in _DEFERRED_BY_CAP

    def deferred(self) -> ArchiveSelection:
        """The same selection, marked as left for a later run by the daily limiter."""
        return ArchiveSelection(
            caselist=self.caselist,
            name=self.name,
            kind=self.kind,
            archive_date=self.archive_date,
            decision=SelectionDecision.DEFERRED_BY_RATE_LIMIT,
            listing=self.listing,
        )

    def as_json(self) -> dict[str, object]:
        return {
            "caselist": self.caselist,
            "archive": self.name,
            "kind": str(self.kind),
            "archive_date": self.archive_date.isoformat() if self.archive_date else None,
            "decision": str(self.decision),
        }


@dataclass(frozen=True, slots=True)
class OpenEvSelection:
    """One listed OpenEv camp file, and what this run decided about it.

    Named by its `openev_id`, and by the start of its SHA-256 once the run has its bytes. Its inbox
    name and its upstream path both carry the camp file's name, which is its title, so neither is
    ever in the summary (`docs/policies/caselist-data-use.md` rule 4, `v1-e34-t12`).
    """

    openev_id: int
    inbox_name: str
    """`openev-<id>-<file name>`, where the download lands. For finding the file; never serialised."""

    year: int
    event: Event | None
    decision: SelectionDecision
    file: OpenEvFile | None = None
    note: str | None = None
    """Why the decision deserves an operator's eye, when it does. Ids and codes only, never a path."""

    revision_of: int | None = None
    """The OpenEv id this file was uploaded again in place of, when the run takes it as a revision.

    Set only when the file is fetched or imported from the inbox. See "A camp file that changed
    upstream" in the module docstring (`v1-e34-t08`). An id, never a path or a title.
    """

    download_sha256: str | None = None
    """The SHA-256 of its bytes, when this run has them: found in the inbox, or fetched by this run."""

    @property
    def wanted(self) -> bool:
        return self.decision is SelectionDecision.DOWNLOAD

    @property
    def label(self) -> str:
        """How a stage's reason names it: `openev-<id>`, and `(sha256 <first 12 hex>)` when known."""
        if self.download_sha256 is None:
            return f"openev-{self.openev_id}"
        return f"openev-{self.openev_id} ({_sha256_label(self.download_sha256)})"

    def with_download(self, sha256: str) -> OpenEvSelection:
        """The same selection, knowing the bytes this run fetched."""
        return replace(self, download_sha256=sha256)

    def as_json(self) -> dict[str, object]:
        return {
            "openev_id": self.openev_id,
            # Named as `inbox_retention` names the same file, so the two can be read together.
            "inbox_file": _sha256_label(self.download_sha256) if self.download_sha256 else None,
            "year": self.year,
            "event": str(self.event) if self.event is not None else None,
            "decision": str(self.decision),
            "note": self.note,
            "revision_of": self.revision_of,
        }


@dataclass(frozen=True, slots=True)
class FullArchiveRotation:
    """The complete-archive rotation's setting. See "The complete archive" in the module docstring.

    `None` in its place, on :class:`CaselistSyncService`, is the rotation turned off: only
    `--full-archive <slug>` fetches one then.
    """

    interval: timedelta = timedelta(days=DEFAULT_FULL_ARCHIVE_INTERVAL_DAYS)
    """How old the newest complete archive held may be before the caselist is due again."""


@dataclass(frozen=True, slots=True)
class FullArchivePlan:
    """What one run's rotation decided, and the one sentence that says why. Slugs and dates only."""

    rotation: bool
    """Whether the rotation is on (`caselist.full_archive_rotation`)."""

    interval_days: int | None
    """The rotation's interval, or `None` when it is off."""

    requested: str | None
    """The caselist `--full-archive` asked for, or `None` for the rotation's own choice."""

    fetch: str | None
    """The caselist whose complete archive this run downloads, or `None`."""

    first_in_turn: str | None
    """The caselist the rotation (or `--full-archive`) put first, fetched or not."""

    allowance_after_weeklies: int
    """What this run's weeklies left of the day's bulk downloads."""

    last_refreshed: Mapping[str, date | None]
    """Per caselist of the run, the date of the newest complete archive this machine holds."""

    reason: str
    """Why: which rule applied, for the select stage's reason and the summary."""

    def as_json(self) -> dict[str, object]:
        return {
            "rotation": self.rotation,
            "interval_days": self.interval_days,
            "requested": self.requested,
            "fetch": self.fetch,
            "first_in_turn": self.first_in_turn,
            "allowance_after_weeklies": self.allowance_after_weeklies,
            "last_refreshed": {
                caselist: one.isoformat() if one is not None else None
                for caselist, one in sorted(self.last_refreshed.items())
            },
            "reason": self.reason,
        }


@dataclass(frozen=True, slots=True)
class FullArchiveImport:
    """One complete archive this run imported, and what it showed was withdrawn. Counts only.

    `withdrawn` and `superseded` are the two halves of
    :class:`~debate_core.application.caselist.withdrawals.WithdrawalCount`; neither is the weeklies'
    path-level `REMOVED`, which a manifest's summary row carries and this never does.
    """

    caselist: str
    snapshot: str
    """`full/<date>`."""

    byte_size: int
    """The archive's size: the number the first real fetch measures (`v1-e34-t04`)."""

    withdrawn: int
    superseded: int
    earlier_snapshots: int
    """How many earlier snapshots of the caselist, weekly and complete, it was compared against."""

    def as_json(self) -> dict[str, object]:
        return {
            "caselist": self.caselist,
            "snapshot": self.snapshot,
            "bytes": self.byte_size,
            "withdrawn": self.withdrawn,
            "superseded": self.superseded,
            "earlier_snapshots": self.earlier_snapshots,
        }

    def sentence(self) -> str:
        return (
            f"complete archive {self.caselist} {self.snapshot}: {self.withdrawn} withdrawn, "
            f"{self.superseded} superseded against {self.earlier_snapshots} earlier snapshot(s)"
        )


@dataclass(frozen=True, slots=True)
class SyncPlan:
    """What a run intends to do, worked out from listings alone, before anything is fetched."""

    caselists: tuple[str, ...]
    archives: tuple[ArchiveSelection, ...]
    openev: tuple[OpenEvSelection, ...]
    bulk_downloads_allowed: int
    """What was left of the five when this plan was made."""

    bulk_downloads_spent_in_window: int
    """Bulk downloads started in the 24 hours before this plan was made."""

    bulk_download_window_start: datetime
    """Where those 24 hours began: the plan's own time less :data:`BULK_DOWNLOAD_WINDOW`."""

    full_archive: FullArchivePlan | None = None
    """What the rotation decided this run, and why; `None` only for a run that never planned."""

    @property
    def archives_to_download(self) -> tuple[ArchiveSelection, ...]:
        """The archives to fetch: weeklies oldest first, the order they must be imported in, then
        the complete archive, last, so that a daily limiter met part way defers it before a week."""
        return tuple(
            sorted(
                (one for one in self.archives if one.wanted),
                key=lambda one: (
                    one.kind is ArchiveKind.FULL,
                    one.archive_date or date.min,
                    one.caselist,
                    one.name,
                ),
            )
        )

    @property
    def openev_to_download(self) -> tuple[OpenEvSelection, ...]:
        return tuple(sorted((one for one in self.openev if one.wanted), key=lambda one: one.openev_id))

    @property
    def nothing_new(self) -> bool:
        """Nothing to fetch *and* nothing the cap held back: see :attr:`RunSummary.nothing_new`."""
        return (
            not self.archives_to_download
            and not self.openev_to_download
            and not any(one.deferred_by_cap for one in self.archives)
        )


# ------------------------------------------------------------------------------------------------
# What leaves the inbox
# ------------------------------------------------------------------------------------------------


class RetentionDecision(StrEnum):
    """What the retention stage decided about one inbox file. See "What leaves the inbox"."""

    REMOVE = "remove"
    """Imported, its snapshot confirmed in the bucket, and for a camp download, recorded."""

    JUNK_ONLY = "junk_only"
    """Removed: a camp download whose delivery entry names these bytes and no member. Its import
    kept nothing, so there is no snapshot to confirm, and the entry is what the next run reads
    (`v1-e34-t15`)."""

    NOT_IMPORTED = "not_imported"
    """No manifest on this machine came from these bytes: the next pull imports it, or none will."""

    NOT_CONFIRMED = "not_confirmed"
    """Imported, and its snapshot is not in sync in the bucket, or the bucket could not be checked."""

    NO_DELIVERY_RECORD = "no_delivery_record"
    """A camp download the OpenEv delivery record does not hold the digests of."""

    UNCLASSIFIED = "unclassified"
    """A file whose name the pull does not give a download, or one that cannot be read."""

    @property
    def removes(self) -> bool:
        """Whether the file leaves the inbox: :attr:`REMOVE`, or :attr:`JUNK_ONLY` for its own reason."""
        return self in (RetentionDecision.REMOVE, RetentionDecision.JUNK_ONLY)


_KEPT_BECAUSE: Final = {
    RetentionDecision.NOT_IMPORTED: "not imported",
    RetentionDecision.NOT_CONFIRMED: "publish not confirmed in the bucket",
    RetentionDecision.NO_DELIVERY_RECORD: "the delivery record does not hold its digests",
    RetentionDecision.UNCLASSIFIED: "not a download the pull names",
}

_REMOVED_BECAUSE: Final = {
    RetentionDecision.JUNK_ONLY: "imported, and it held junk alone",
}
"""Why a file left, when it left for a reason of its own: the stage's reason gives it in brackets."""


class InboxFileKind(StrEnum):
    """What an inbox file is, by the name `caselist pull` gave it."""

    WEEKLY_ARCHIVE = "weekly_archive"
    FULL_ARCHIVE = "full_archive"
    """`<slug>-all-<date>.zip` (`v1-e34-t04`)."""
    CAMP_DOWNLOAD = "camp_download"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class InboxFileVerdict:
    """One inbox file, as the run summary names it, and what retention decided about it.

    `name` is a weekly archive's caselist and date (`hsld26 2026-09-15`), a complete archive's
    caselist and snapshot (`hsld26 full/2026-10-06`), or for anything else the
    first twelve hex digits of its SHA-256: a camp download's file name is a camp's title, and a
    name somebody gave a file by hand can say anything (`docs/policies/caselist-data-use.md` rule 4).
    """

    name: str
    kind: InboxFileKind
    decision: RetentionDecision
    byte_size: int
    path: Path
    """Where it is. Never in the summary: the inbox's own path is the operator's home directory."""
    openev_id: int | None = None
    """A camp release of junk alone's OpenEv id, by which it is named beside its SHA-256 prefix
    (`v1-e34-t15`). `None` for every other file, which is named as before."""

    def as_json(self) -> dict[str, object]:
        body: dict[str, object] = {"name": self.name, "kind": str(self.kind), "bytes": self.byte_size}
        if self.openev_id is not None:
            body["openev_id"] = self.openev_id
        if self.decision is not RetentionDecision.REMOVE:
            body["reason"] = str(self.decision)
        return body


@dataclass(frozen=True, slots=True)
class InboxRetention:
    """What the retention stage removed and kept, or for a dry run would remove and would keep."""

    dry_run: bool
    removed: tuple[InboxFileVerdict, ...] = ()
    """Removed; for a dry run, what a real run would remove now."""
    kept: tuple[InboxFileVerdict, ...] = ()
    failed: tuple[tuple[InboxFileVerdict, str], ...] = ()
    """Decided removable, and the removal raised: the file and the error's class."""
    once_imported: tuple[str, ...] = ()
    """A dry run only: weeklies this run would import, and so remove once the bucket confirms them."""
    camp_downloads_once_imported: int = 0

    @property
    def bytes_freed(self) -> int:
        return sum(one.byte_size for one in self.removed)

    def as_json(self) -> dict[str, object]:
        gone = [one.as_json() for one in self.removed]
        return {
            "dry_run": self.dry_run,
            "removed": [] if self.dry_run else gone,
            "bytes_freed": 0 if self.dry_run else self.bytes_freed,
            "would_remove": gone if self.dry_run else [],
            "bytes_would_free": self.bytes_freed if self.dry_run else 0,
            "kept": [one.as_json() for one in self.kept],
            "not_removed_after_an_error": [{**one.as_json(), "error": error} for one, error in self.failed],
            "would_remove_once_imported": list(self.once_imported),
            "camp_downloads_would_remove_once_imported": self.camp_downloads_once_imported,
        }

    def sentence(self) -> str:
        """The stage's reason: every file by name, the bytes, and why each kept file stays."""
        if self.dry_run:
            head = f"would remove {len(self.removed)} file(s), {self.bytes_freed} bytes"
        else:
            head = f"{len(self.removed)} file(s) removed, {self.bytes_freed} bytes freed"
        if self.removed:
            head += ": " + "; ".join(
                _named(group) + (f" ({_REMOVED_BECAUSE[reason]})" if reason in _REMOVED_BECAUSE else "")
                for reason, group in _by_decision(self.removed).items()
            )
        parts = [head]
        if self.kept:
            parts.append(
                f"{len(self.kept)} kept: "
                + "; ".join(
                    f"{_named(group)} ({_KEPT_BECAUSE[reason]})"
                    for reason, group in _by_decision(self.kept).items()
                )
            )
        if self.failed:
            parts.append(
                f"{len(self.failed)} could not be removed: "
                + "; ".join(f"{_named([one])} ({error})" for one, error in self.failed)
            )
        if self.once_imported or self.camp_downloads_once_imported:
            later = list(self.once_imported)
            if self.camp_downloads_once_imported:
                later.append(f"{self.camp_downloads_once_imported} camp download(s)")
            parts.append(
                "once this run has imported them and the bucket confirms their publish, also "
                + ", ".join(later)
            )
        return "; ".join(parts)


_MAX_NAMED: Final = 250
"""Names one retention sentence lists before it says how many more; a whole season is about 120."""


def _by_decision(files: Sequence[InboxFileVerdict]) -> dict[RetentionDecision, list[InboxFileVerdict]]:
    """`files` grouped by what was decided about them, in the order each decision first appears."""
    grouped: dict[RetentionDecision, list[InboxFileVerdict]] = {}
    for one in files:
        grouped.setdefault(one.decision, []).append(one)
    return grouped


def _named(files: Sequence[InboxFileVerdict]) -> str:
    """Weeklies by caselist and date, camp downloads and other files by count and SHA-256 prefix, and a
    camp release of junk alone by its OpenEv id as well (`openev-960 sha256 <first 12 hex>`)."""
    weeklies = [
        one.name for one in files if one.kind in (InboxFileKind.WEEKLY_ARCHIVE, InboxFileKind.FULL_ARCHIVE)
    ]
    camp = [
        one.name if one.openev_id is None else f"openev-{one.openev_id} {one.name}"
        for one in files
        if one.kind is InboxFileKind.CAMP_DOWNLOAD
    ]
    other = [one.name for one in files if one.kind is InboxFileKind.OTHER]
    parts: list[str] = []
    if weeklies:
        parts.append(_listed(weeklies))
    if camp:
        parts.append(f"{len(camp)} camp download(s), {_listed(camp)}")
    if other:
        parts.append(f"{len(other)} other file(s), {_listed(other)}")
    return ", ".join(parts)


def _listed(names: Sequence[str]) -> str:
    shown = ", ".join(names[:_MAX_NAMED])
    return shown if len(names) <= _MAX_NAMED else f"{shown} and {len(names) - _MAX_NAMED} more"


# ------------------------------------------------------------------------------------------------
# The optional stages, as the ports they will be
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ParsedCaselist:
    """What parsing one caselist's unparsed sources and rebuilding its aggregates did. Counts only."""

    version: str
    """The version directory the run wrote: the one to publish."""

    attempted: int = 0
    """Sources handed to the parser."""

    skipped: int = 0
    """Sources already parsed under the running parser and profile versions, and not parsed again."""

    unsupported: int = 0
    """Of those attempted, the ones in a format V1 does not read: an outcome, not a failure."""

    failed: int = 0
    cards: int = 0
    """Cards in the sources this run parsed, not in the whole store."""

    tried: int = 0
    """Attempted, less the unsupported: what the failure rate is a share of."""

    full_parse: bool = False
    """The version directory held nothing, so every source of the caselist was parsed: a first
    parse, or the first after a parser or profile version changed."""

    failure_rate_exceeded: bool = False
    """The share of `tried` that `failed` is over the threshold, in a run large enough to be judged
    (:attr:`~debate_core.application.caselist_parse.ParseRunReport.exceeds_threshold`)."""


@dataclass(frozen=True, slots=True)
class PublishedParsedStore:
    """What copying one caselist's version directory to the bucket did."""

    uploaded: int = 0
    failure_codes: tuple[str, ...] = ()
    """The error code of each object the bucket did not confirm; empty when the store is complete
    there (:attr:`~debate_core.application.caselist.parsed_publish.ParsedPublishReport.failure_codes`)."""


PARSE_PUBLISH_ONLY: Final = "--publish-only"
PARSE_PUBLISH: Final = "--publish"


def parse_command(caselist: str, *, publish_only: bool) -> str:
    """The command that finishes one caselist's parsed store, as the run names it (`v1-e34-t31`)."""
    flag = PARSE_PUBLISH_ONLY if publish_only else PARSE_PUBLISH
    return f"debate-research caselist parse --caselist {caselist} {flag}"


CLOUD_PARSE_STAGE_RUNBOOK: Final = 'caselist-cloud-run.md, "A failed parse stage"'
"""The runbook section a bucket-mode run's parse stage points to (`v1-e40-t18`): what the cloud cure
is, how to start a run by hand, and why nothing is published from the operator's Mac."""

CLOUD_FAILURE_RATE_RUNBOOK: Final = 'caselist-cloud-run.md, "A parse stage over its failure rate"'
"""The runbook section a bucket-mode parse stage over its failure rate points to (`v1-e40-t22`): where
the cloud run's failures are, and that why they failed is the PM's."""


def next_cloud_run(does: str, *, runbook: str) -> str:
    """A bucket-mode cure, in the words every one of them shares (`v1-e40-t28`): what the next cloud run
    `does`, that it is the weekly run or one started by hand, the `runbook` section that says more, and
    that nothing is published from the operator's Mac.

    One sentence for every banner and hint that names the cloud run instead of a command on this
    machine: the parse stage's (:func:`cloud_parse_cure`, `v1-e40-t18`), the publish's and a manifest's
    owed again (`v1-e40-t25`), and a failed or stopped run's and a growing backlog's (`v1-e40-t28`).
    """
    return (
        f"the next cloud run {does}: the weekly run, or one started by hand ({runbook}); never a publish "
        "from the operator's Mac"
    )


def cloud_parse_cure(caselists: Sequence[str]) -> str:
    """What finishes a bucket-mode run's unpublished parsed stores, as its banner names it (`v1-e40-t18`).

    No command: the cloud run owns the parsed store, and a command run on the operator's Mac would
    rebuild the Mac's own working copy and publish it over the cloud run's. The caselist's parse
    stays owed until its parsed store is published complete, and every run parses what is owed
    whether or not it imports into the caselist (`v1-e40-t08`), so the cure is the next cloud run,
    weekly or started by hand. Until `v1-e40-t08` it was the next cloud run that imported into the
    caselist. `caselists` empty, as in details a build before `v1-e34-t31` wrote, names the caselist
    by the stage.
    """
    named = _and_listed(caselists) if caselists else "each caselist the parse stage names"
    return next_cloud_run(f"publishes the parsed store of {named}", runbook=CLOUD_PARSE_STAGE_RUNBOOK)


@dataclass(frozen=True, slots=True)
class ParsedStoreOwed:
    """A caselist whose parsed store the parse stage did not publish complete, and what finishes it.

    `v1-e34-t31`. Caselist slugs and a flag: nothing a run record may not hold.
    """

    caselist: str
    publish_only: bool = False
    """`caselist parse --publish-only` finishes it: the stage rebuilt the caselist's aggregates from
    every copy of the suppression list, and the run keeps the working copy they are in, so only the
    publish is owed. Otherwise `--publish`, which rebuilds first: the aggregates may come from the
    run's own copy of the list alone, which must never be what is published, or the stage did not
    rebuild them, or the directory they are in went with the run."""

    @property
    def command(self) -> str:
        return parse_command(self.caselist, publish_only=self.publish_only)

    def as_json(self) -> dict[str, object]:
        return {"caselist": self.caselist, "publish_only": self.publish_only}


@dataclass(frozen=True, slots=True)
class ParseStageCounts:
    """What the parse stage did, over every caselist it parsed. Integers and nothing else.

    This is the whole of what a run summary says about the stage (`v1-e34-t17` ac3): no caselist,
    no version, no digest. The stage's `reason` names the caselists a person has to act on.
    """

    caselists: int = 0
    """Caselists the stage parsed: those a weekly archive or a camp release was imported into."""

    full_parses: int = 0
    """Of those, the ones parsed in full because their version directory held nothing."""

    attempted: int = 0
    skipped: int = 0
    unsupported: int = 0
    failed: int = 0
    cards: int = 0
    uploaded: int = 0
    """Objects of the parsed store this run put in the bucket: per-source files and aggregates."""

    not_published: int = 0
    """Caselists whose parsed store this run did not publish complete, in an environment that
    publishes. Zero where there is no bucket."""

    def as_json(self) -> dict[str, int]:
        return {
            "caselists": self.caselists,
            "full_parses": self.full_parses,
            "attempted": self.attempted,
            "skipped": self.skipped,
            "unsupported": self.unsupported,
            "failed": self.failed,
            "cards": self.cards,
            "uploaded": self.uploaded,
            "not_published": self.not_published,
        }


@dataclass(frozen=True, slots=True)
class SearchIndexStageCounts:
    """The index the search index stage left current, and its size (`v1-e39-t09`). No store, no path.

    The sizes are the PM's amendment of 2026-10-20 (`v1-e39-t02` second review): every build reports
    its SQLite bytes and bytes per document, and a warning past ADR-0019's lines.
    """

    index_id: str
    """The newest index on this machine once the stage ran: the one it built, or the one it kept."""

    built: bool
    """The stage built it in this run; otherwise it was already there, built from the same digests."""

    published: bool
    """The stage published it in this run, so `current.json` names it."""

    documents: int
    sqlite_bytes: int
    gzip_bytes: int
    bytes_per_document: int | None
    """SQLite bytes over documents, rounded down; `None` for an index of no document."""

    warnings: tuple[str, ...] = ()
    """A sentence for each of ADR-0019's size lines the index has passed."""

    removed: int = 0
    """Superseded index directories the stage removed from this machine after it built this one."""

    bytes_freed: int = 0
    """What removing them freed."""

    previous_index_id: str | None = None
    """The index `current.json` named when the stage read it, when that was another index: what the
    growth below is measured against (`v1-e39-t14`). `None` when the stage did not read it, nothing
    was published yet, or it already named this index."""

    documents_growth: int | None = None
    """Documents in this index less those in the previous one; negative for a shrink."""

    sqlite_bytes_growth: int | None = None
    """SQLite bytes, likewise."""

    gzip_bytes_growth: int | None = None
    """Gzip object bytes, likewise."""

    not_cards_by_store: Mapping[str, Mapping[str, int]] | None = None
    """Documents the build left out as no card, by store and then by why (`cite_only`,
    `no_cite_few_words`), when the stage built this index (`v1-e39-t12`). `None` when it kept one
    already built: the count is in the build's result, not in the manifest (PM ruling 2026-10-22)."""

    def as_json(self) -> dict[str, object]:
        return {
            "index_id": self.index_id,
            "built": self.built,
            "published": self.published,
            "documents": self.documents,
            "sqlite_bytes": self.sqlite_bytes,
            "gzip_bytes": self.gzip_bytes,
            "bytes_per_document": self.bytes_per_document,
            "warnings": list(self.warnings),
            "removed": self.removed,
            "bytes_freed": self.bytes_freed,
            "previous_index_id": self.previous_index_id,
            "documents_growth": self.documents_growth,
            "sqlite_bytes_growth": self.sqlite_bytes_growth,
            "gzip_bytes_growth": self.gzip_bytes_growth,
            "not_cards_by_store": None
            if self.not_cards_by_store is None
            else {store: dict(counts) for store, counts in self.not_cards_by_store.items()},
        }


@dataclass(frozen=True, slots=True)
class SearchIndexStageReport:
    """What the search index stage did, as the run records it."""

    outcome: StageOutcome
    reason: str
    """The stage's sentence. On a failure, what the stage did and the index still current; the
    failure's own sentence is added by the run."""

    counts: SearchIndexStageCounts | None = None
    """The index the stage left current, or `None` when it reached none."""

    failure: Exception | None = None
    """What failed the stage, for a :attr:`StageOutcome.FAILED` report; the run records its code."""

    hint: str | None = None
    """The fix for a failure, when it has one beyond the error's own."""

    local_copy_only: str | None = None
    """Why the build read this machine's copy of the suppression list alone, or `None`."""


class SearchIndexStage(Protocol):
    """The search index stage, as this run needs it (`v1-e39-t09`).

    Implemented by :class:`~debate_core.application.search_index_refresh.SearchIndexRefresh`. It
    reports every outcome, failures included, rather than raising one.
    """

    async def refresh(self, stores: Sequence[str], *, no_session: str | None) -> SearchIndexStageReport:
        """Keep the index of `stores` current. `no_session` is why the run knows it has no login."""
        ...


class LandscapeCaselistOutcome(StrEnum):
    """How the landscape stage ended for one caselist (`v1-e40-t19`)."""

    PUBLISHED = "published"
    HELD = "held"
    """Written, and not published: the scan found hits no acceptance covers."""
    SKIPPED = "skipped"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class LandscapeCaselistReport:
    """One caselist's landscape report in the weekly run: counts, versions and codes, never a path.

    What the run's details keep of it (:class:`~debate_core.application.sync_runs.LandscapeDetails`),
    and the held publish's alert reads. :attr:`failure` is the error itself, for the run to word as it
    words every stage's failure; it is never kept.
    """

    caselist: str
    outcome: LandscapeCaselistOutcome
    reason: str
    snapshot: date | None = None
    topic_id: str | None = None
    taxonomy_version: str | None = None
    overrides_digest: str | None = None
    cards: int = 0
    lookups: int = 0
    hits: int = 0
    misses: int = 0
    """Keys the matcher placed in this run: not cached, or cached under an id that is gone."""
    cache_entries_restored: int = 0
    cache_entries_saved: int = 0
    cache_entries_replaced: int = 0
    """Entries of a taxonomy version the run moved off, placed again under the new one: never a second
    placement of the same key."""
    taxonomy_moves: tuple[str, ...] = ()
    review_queue_rows: int = 0
    unaccepted_hits: int = 0
    files_uploaded: int = 0
    files_unchanged: int = 0
    model_calls: int = 0
    sources_fetched: int = 0
    """Raw sources fetched from the bucket for the report: those the run's volume lacked."""
    fetch_seconds: float | None = None
    """Seconds fetching those sources; None when the stage fetches none (the PM's ruling of 2026-12-03)."""
    text_caches_seconds: float | None = None
    """Seconds reading the plan and analytic texts, the refill on a fresh volume (ruling 2's bound)."""
    placement_seconds: float | None = None
    """Seconds classifying every key, the cache read and each key placed (:attr:`misses`)."""
    publish_seconds: float | None = None
    """Seconds publishing the bundle or holding it."""
    total_seconds: float | None = None
    """Seconds for the caselist from its state's restore to its save, every phase above included."""
    failure: Exception | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True, slots=True)
class LandscapeStageResult:
    """What regenerating the argument-landscape reports did (`v1-e32-t05`), by caselist (`v1-e40-t19`)."""

    reports_written: int = 0
    caselists: tuple[LandscapeCaselistReport, ...] = ()


class CaselistParseStage(Protocol):
    """The parse pipeline, as this run needs it: one caselist at a time, parse and publish apart.

    Implemented by :class:`~debate_core.application.caselist_pull_parse.PullParseStage`
    (`v1-e34-t17`). Apart, because the run decides between the two whether a publish may follow, and
    because a publish that fails must not cost the counts of a parse that did not. It must be built
    over the suppression list this run was built with, as the importers are: the run reads that
    list's fallback count to know that the aggregates it is about to publish were rebuilt from every
    copy of the list.
    """

    async def parse_new_sources(
        self, caselist: str, *, progress: SourceProgress | None = None
    ) -> ParsedCaselist:
        """Parse whatever of `caselist` is not parsed yet, and rebuild its aggregates.

        `progress`, when given, is told how many sources it will parse, then how many are done after
        each one: the run's progress lines (`v1-e40-t43`).
        """
        ...

    async def publish(self, caselist: str, version: str) -> PublishedParsedStore:
        """Copy `caselist`'s version directory `version` to the bucket. Called only where there is one."""
        ...


class LandscapeStage(Protocol):
    """Landscape regeneration, as this run needs it (`v1-e40-t19`).

    Implemented by :class:`~debate_core.application.caselist.landscape_stage.WeeklyLandscapeStage`.
    It is given only the caselists this run parsed to the end, and reports every outcome, failures
    included, rather than raising one.
    """

    async def regenerate(self, *, caselists: Sequence[str]) -> LandscapeStageResult: ...


type ArchiveReader = Callable[[Path], Iterable[ArchiveEntry]]
"""Reads a downloaded `.zip` into importable entries.

The composition root closes `debate_core.integrations.local.archive_reader.read_archive` over this
installation's size ceilings and passes the result; the application layer names no adapter.
"""


# ------------------------------------------------------------------------------------------------
# Failures
# ------------------------------------------------------------------------------------------------


class SyncRunInProgress(DomainError):
    """Another `caselist pull` holds the run lock. This one did nothing at all.

    The message names the lock by its file name in the data directory and never by its path, which
    is under the home directory: the command prints it, and the agent's stdout log keeps it
    (`v1-e34-t16`). :attr:`lock_path` is where it is.
    """

    def __init__(self, lock_path: Path) -> None:
        self.lock_path = lock_path
        super().__init__(
            f"another caselist sync is already running (it holds the run lock, {lock_path.name} in "
            "the data directory); this run did nothing. Wait for it to finish, or remove the lock "
            "file if no process holds it."
        )


class NoCaselistsConfigured(DomainError):
    """The run was asked to pull nothing: no `--caselist` and none in the profile."""

    def __init__(self) -> None:
        super().__init__(
            "no caselist to pull: pass --caselist <slug> (repeatable), or set caselist.sync_caselists "
            "in this environment's profile"
        )


class FullArchiveRefused(DomainError):
    """`caselist pull --full-archive <slug>` cannot fetch it this run, so the run fetched nothing.

    Raised after selection and before any download: the day's allowance is gone once the weeklies
    are planned, the caselist lists no complete archive, or the newest listed is already held.
    The message is the rotation's own reason, slugs and dates only.
    """

    def __init__(self, caselist: str, reason: str) -> None:
        self.caselist = caselist
        super().__init__(
            f"no complete archive of {caselist} is fetched this run, and nothing else was: {reason}"
        )


class DailyDownloadLimitReached(DomainError):
    """The site's daily limiter refused a download this run cannot defer: a verdict for the day.

    OpenCaselist answers a download over the day's cap with the same 429 a burst gets, and the
    client reports both as :class:`~debate_core.application.errors.ProviderRateLimited`; only the
    wait tells them apart (:data:`SKIP_TODAY_SECONDS`). A weekly archive over the cap is deferred
    and the stage completes. A camp download has no deferral, so the stage fails, and it must not
    fail under the rate-limit code: that one is on the command's list of failures a retry may cure,
    and running the same command again today cannot cure this. Deliberately not a
    :class:`~debate_core.application.errors.ProviderError` (`v1-e34-t13`).
    """

    def __init__(self, limited: ProviderRateLimited) -> None:
        self.retry_after_seconds = limited.retry_after_seconds
        super().__init__(
            f"OpenCaselist's daily download limit was reached, so nothing more is fetched today: {limited}"
        )


class ManifestsNotWritable(DomainError):
    """The local evidence store cannot name a file for a manifest, so a run cannot write one."""

    def __init__(self) -> None:
        super().__init__(
            "this local evidence store cannot name a file for an object key, so `caselist pull` "
            "cannot write the manifests it imports; build it with object_path_for set"
        )


class PendingWorkUnreadable(DomainError):
    """The pending-work file is there, and is not what this module writes.

    Never read as nothing owed, and never written over (`v1-e34-t18`): the file may name snapshots
    that nothing else remembers, and the run that replaced it would lose them. Names the file by
    what it is for and never by where it is. A verdict, not something a retry cures: the file is
    the same next week, and a person has to look at it.
    """

    def __init__(self, problem: str) -> None:
        self.problem = problem
        """What is wrong with it, in words that quote nothing the file holds."""
        super().__init__(
            f"the pending-work file under storage.data_dir could not be read ({problem}), "
            "so it was left as it is"
        )


# ------------------------------------------------------------------------------------------------
# Small pieces of durable state
# ------------------------------------------------------------------------------------------------


class RunLock:
    """An exclusive, non-blocking lock on one file, held for the length of a run.

    `flock` rather than a lock file whose existence is the lock: a run killed with `SIGKILL` leaves
    the file behind, and an existence check would then refuse every later run until somebody
    noticed. A lock the kernel drops when the process dies is the one an unattended weekly job
    needs.
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self._descriptor: int | None = None

    def __enter__(self) -> Self:
        import fcntl

        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(descriptor)
            raise SyncRunInProgress(self.path) from None
        os.write(descriptor, f"{os.getpid()}\n".encode())
        self._descriptor = descriptor
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._descriptor is None:
            return
        import fcntl

        with contextlib.suppress(OSError):
            fcntl.flock(self._descriptor, fcntl.LOCK_UN)
        os.close(self._descriptor)
        self._descriptor = None


@dataclass(frozen=True, slots=True)
class PendingSnapshot:
    """One snapshot whose publish is owed, as the pending-work file records it."""

    caselist: str
    snapshot: str

    def as_json(self) -> dict[str, str]:
        return {"caselist": self.caselist, "snapshot": self.snapshot}


class PendingWork:
    """The publishes this machine still owes: imported here, not yet confirmed complete in the bucket.

    A small JSON file rather than a queue: what is owed is a handful of `(caselist, snapshot)`
    pairs, publishing is idempotent, and a file an operator can read is the right weight for
    something that usually exists because somebody's SSO session timed out. What belongs in it is
    :func:`snapshots_still_owed`'s to say; see "What the pending-work file holds" in this module's
    docstring.

    The file is `{"publish": [{"caselist": "<slug>", "snapshot": "<name>"}, ...]}`, each entry a
    target `caselist publish` would accept: a week (`2026-09-01`), a complete archive
    (`full/2026-09-15`) or a camp release (`openev`, `2026-policy`). There is no file when nothing
    is owed.

    `on_written` is called with the path after every write or removal: in bucket mode, the save of
    the file to the bucket (`v1-e40-t04`).
    """

    def __init__(self, path: Path, *, on_written: Callable[[Path], None] | None = None) -> None:
        self.path = Path(path)
        self._on_written = on_written

    def read(self) -> tuple[PendingSnapshot, ...]:
        """What is owed, in the order it was recorded; nothing when there is no file.

        Raises :class:`PendingWorkUnreadable` for a file that is there and is not, in every entry,
        what :meth:`write` writes. Reading around the part that cannot be read would be the same
        loss one entry at a time: the next write would leave it out.
        """
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ()
        except (OSError, UnicodeDecodeError) as failed:
            raise PendingWorkUnreadable(type(failed).__name__) from failed
        try:
            body: object = json.loads(text)
        except ValueError:
            raise PendingWorkUnreadable("it is not JSON") from None
        entries = cast("dict[str, object]", body).get("publish") if isinstance(body, dict) else None
        if not isinstance(entries, list):
            raise PendingWorkUnreadable('it has no "publish" list')
        owed: list[PendingSnapshot] = []
        for number, entry in enumerate(cast("list[object]", entries), start=1):
            fields = cast("dict[str, object]", entry) if isinstance(entry, dict) else {}
            caselist, snapshot = fields.get("caselist"), fields.get("snapshot")
            if not isinstance(caselist, str) or not isinstance(snapshot, str):
                raise PendingWorkUnreadable(f"entry {number} does not name a caselist and a snapshot")
            try:
                validate_publish_target(caselist, snapshot)
            except InvalidPublishTarget:
                raise PendingWorkUnreadable(
                    f"entry {number} names a caselist or a snapshot that has no place in the store"
                ) from None
            owed.append(PendingSnapshot(caselist=caselist, snapshot=snapshot))
        return tuple(owed)

    def write(self, owed: Sequence[PendingSnapshot]) -> None:
        """Record exactly `owed`, removing the file when nothing is left to do.

        Only ever called with what :func:`snapshots_still_owed` returned, by a caller that has read
        the file: one that cannot be read is not this method's to replace.
        """
        if not owed:
            remove_state_file(self.path)
        else:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            write_state_file(self.path, {"publish": [one.as_json() for one in owed]})
        if self._on_written is not None:
            self._on_written(self.path)


def snapshots_still_owed(
    previously_owed: Iterable[PendingSnapshot],
    targets: Iterable[PendingSnapshot],
    *,
    confirmed: Iterable[PendingSnapshot],
    without_local_manifest: Iterable[PendingSnapshot],
) -> tuple[PendingSnapshot, ...]:
    """What the pending-work file must hold: the one rule, for every way a publish stage ends.

    Everything owed before the stage and everything it set out to publish, less what the bucket
    confirmed complete. So a snapshot that ended incomplete is owed, one the stage never reached is
    owed, and one owed from before that nobody attempted is still owed, without any of them having
    to be listed: a snapshot is owed until something says otherwise, and only two things do.

    Args:
        previously_owed: What the file held when the stage began. These keep their place.
        targets: What the stage set out to publish, attempted or not. Those not owed before follow.
        confirmed: The targets whose publish the publisher reported complete in this run
            (:attr:`~debate_core.application.caselist.publish_service.PublishReport.succeeded`).
        without_local_manifest: The targets the publisher found no manifest for on this machine
            (:class:`~debate_core.application.caselist.publish_service.NothingToPublish`). No run
            here can publish them, so they are not owed; the stage reports them instead.
    """
    settled = {*confirmed, *without_local_manifest}
    return tuple(dict.fromkeys(one for one in (*previously_owed, *targets) if one not in settled))


def _snapshots_named(snapshots: Iterable[PendingSnapshot]) -> str:
    """`<caselist> <snapshot>, …`, as a stage's reason names snapshots."""
    return ", ".join(f"{one.caselist} {one.snapshot}" for one in snapshots)


_PARSER_VERSION: Final = re.compile(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}-[a-z]+-[0-9]+")
"""A parser version as the parsers name themselves: `2026.10.27-docx-7`."""


@dataclass(frozen=True, slots=True)
class FullParseOwed:
    """A caselist whose parsed store has no directory of the running parser version (`v1-e40-t08`)."""

    caselist: str
    parser_version: str

    def as_json(self) -> dict[str, str]:
        return {"caselist": self.caselist, "parser_version": self.parser_version}


@dataclass(frozen=True, slots=True)
class ParsesOwed:
    """What the parse-owed file holds: snapshots published and not yet parsed, and full parses owed."""

    snapshots: tuple[PendingSnapshot, ...] = ()
    full_parses: tuple[FullParseOwed, ...] = ()

    @property
    def caselists(self) -> tuple[str, ...]:
        """Each caselist owed, once, in the order owed: the snapshots' first, then the full parses'."""
        return tuple(dict.fromkeys(one.caselist for one in (*self.snapshots, *self.full_parses)))

    def __bool__(self) -> bool:
        return bool(self.snapshots or self.full_parses)

    def as_json(self) -> dict[str, object]:
        return {
            "full_parses": [one.as_json() for one in self.full_parses],
            "snapshots": [one.as_json() for one in self.snapshots],
        }


class ParseOwedUnreadable(DomainError):
    """The parse-owed file is there, and is not what this module writes.

    Never read as nothing owed and never written over, as the pending-work file is not
    (:class:`PendingWorkUnreadable`): it may name a week nothing else remembers is unparsed. Named by
    what it is for, never by where it is.
    """

    def __init__(self, problem: str) -> None:
        self.problem = problem
        """What is wrong with it, in words that quote nothing the file holds."""
        super().__init__(
            f"the parse-owed file under storage.data_dir could not be read ({problem}), "
            "so it was left as it is"
        )


class ParseOwed:
    """The parses this machine's runs owe: published here, not yet parsed and published (`v1-e40-t08`).

    A run killed after its publish stage and before its parse left that week published and not
    parsed, and the next run, finding nothing new to import, parsed nothing: the parse stage parsed
    only what its own run imported. So the publish stage records a parse owed for each snapshot the
    bucket confirms, and the parse stage of every later run parses the caselists owed, whether or not
    it imports anything. An entry is cleared only when its caselist's parsed store is published
    complete: a parse that completes and whose publish fails is still owed. A parser version the
    store has no directory of owes a full parse of the caselist, recorded before it starts, so that
    a run stopped part-way through it leaves it owed rather than a directory that looks held.

    The file is `{"full_parses": [{"caselist": "<slug>", "parser_version": "<version>"}, ...],
    "snapshots": [{"caselist": "<slug>", "snapshot": "<name>"}, ...]}`, each snapshot a target
    `caselist publish` would accept. Caselist slugs, snapshot names and a parser version: never a
    school, a team code or a path, and :meth:`owe` refuses anything else before it writes. There is
    no file when nothing is owed. It is a file of its own, not a key of the pending-work file, so
    that a build before `v1-e40-t08`, which rewrites the pending-work file with the one key it knows,
    never drops an entry, and never reads one either.

    `on_written` is called with the path after every write or removal: in bucket mode, the save of
    the file to the bucket (`v1-e40-t04`).
    """

    def __init__(self, path: Path, *, on_written: Callable[[Path], None] | None = None) -> None:
        self.path = Path(path)
        self._on_written = on_written

    def read(self) -> ParsesOwed:
        """What is owed, in the order it was recorded; nothing when there is no file.

        Raises :class:`ParseOwedUnreadable` for a file that is there and is not, in every entry,
        what :meth:`owe` writes.
        """
        try:
            text = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return ParsesOwed()
        except (OSError, UnicodeDecodeError) as failed:
            raise ParseOwedUnreadable(type(failed).__name__) from failed
        try:
            body: object = json.loads(text)
        except ValueError:
            raise ParseOwedUnreadable("it is not JSON") from None
        fields = cast("dict[str, object]", body) if isinstance(body, dict) else {}
        snapshots, full_parses = fields.get("snapshots"), fields.get("full_parses")
        if not isinstance(snapshots, list) or not isinstance(full_parses, list):
            raise ParseOwedUnreadable('it has no "snapshots" and "full_parses" lists')
        try:
            return ParsesOwed(
                snapshots=tuple(
                    _owed_snapshot(cast("dict[str, object]", one) if isinstance(one, dict) else {})
                    for one in cast("list[object]", snapshots)
                ),
                full_parses=tuple(
                    _owed_full_parse(cast("dict[str, object]", one) if isinstance(one, dict) else {})
                    for one in cast("list[object]", full_parses)
                ),
            )
        except ValueError:
            raise ParseOwedUnreadable(
                "an entry names a caselist, a snapshot or a parser version that has no place in the store"
            ) from None

    def owe(
        self, *, snapshots: Iterable[PendingSnapshot] = (), full_parses: Iterable[FullParseOwed] = ()
    ) -> None:
        """Add what is not owed already, after what is. Raises `ValueError`, writing nothing, for an
        entry that is not a caselist slug with a snapshot name or a parser version."""
        snapshots, full_parses = tuple(snapshots), tuple(full_parses)
        for snapshot in snapshots:
            _owed_snapshot(snapshot.as_json())
        for full_parse in full_parses:
            _owed_full_parse(full_parse.as_json())
        owed = self.read()
        more = ParsesOwed(
            snapshots=tuple(dict.fromkeys((*owed.snapshots, *snapshots))),
            full_parses=tuple(dict.fromkeys((*owed.full_parses, *full_parses))),
        )
        if more != owed:
            self._write(more)

    def clear_caselist(self, caselist: str) -> None:
        """Clear every entry of `caselist`: its parsed store was just published complete."""
        owed = self.read()
        self._clear(owed, lambda one: one.caselist == caselist)

    def _clear(self, owed: ParsesOwed, cleared: Callable[[PendingSnapshot | FullParseOwed], bool]) -> None:
        left = ParsesOwed(
            snapshots=tuple(one for one in owed.snapshots if not cleared(one)),
            full_parses=tuple(one for one in owed.full_parses if not cleared(one)),
        )
        if left != owed:
            self._write(left)

    def _write(self, owed: ParsesOwed) -> None:
        if not owed:
            remove_state_file(self.path)
        else:
            write_state_file(self.path, owed.as_json())
        if self._on_written is not None:
            self._on_written(self.path)


def _owed_snapshot(fields: Mapping[str, object]) -> PendingSnapshot:
    """One snapshot entry, checked: exactly a caselist and a snapshot `caselist publish` accepts."""
    caselist, snapshot = fields.get("caselist"), fields.get("snapshot")
    if (
        set(fields) != {"caselist", "snapshot"}
        or not isinstance(caselist, str)
        or not isinstance(snapshot, str)
    ):
        raise ValueError("a parse owed names a caselist and a snapshot, and nothing else")
    try:
        validate_publish_target(caselist, snapshot)
    except InvalidPublishTarget as invalid:
        raise ValueError(str(invalid)) from None
    return PendingSnapshot(caselist=caselist, snapshot=snapshot)


def _owed_full_parse(fields: Mapping[str, object]) -> FullParseOwed:
    """One full-parse entry, checked: exactly a caselist and a parser version."""
    caselist, version = fields.get("caselist"), fields.get("parser_version")
    if (
        set(fields) != {"caselist", "parser_version"}
        or not isinstance(caselist, str)
        or not isinstance(version, str)
        or _PARSER_VERSION.fullmatch(version) is None
    ):
        raise ValueError("a full parse owed names a caselist and a parser version, and nothing else")
    try:
        validate_publish_target(caselist, None)
    except InvalidPublishTarget as invalid:
        raise ValueError(str(invalid)) from None
    return FullParseOwed(caselist=caselist, parser_version=version)


def parses_owed_sentence(owed: ParsesOwed) -> str | None:
    """What `caselist runs` and `caselist status` say of the parses owed; `None` when none is."""
    sentences: list[str] = []
    if owed.snapshots:
        sentences.append(
            f"Parse owed: {_snapshots_named(owed.snapshots)}. The next caselist pull parses and publishes "
            f"{'them' if len(owed.snapshots) > 1 else 'it'}, whether or not it imports anything."
        )
    versions = tuple(dict.fromkeys(one.parser_version for one in owed.full_parses))
    for version in versions:
        named = ", ".join(one.caselist for one in owed.full_parses if one.parser_version == version)
        sentences.append(
            f"Full parse owed under parser version {version}: {named}. The next caselist pull parses "
            "and publishes it before it builds the search index."
        )
    return " ".join(sentences) or None


class DownloadLedger:
    """When this machine started each bulk archive download, counted over a rolling 24 hours.

    A download may start at `now` only if fewer than `limit` started in `(now - 24h, now]`: the
    rule :class:`~debate_core.integrations.opencaselist.pacing.RequestPacer` applies to the
    per-minute limit, one scale up (see this module's docstring). Five at `T` are still counted at
    `T + 23h59m` and released at `T + 24h`. A start later than `now` counts too, so a clock set
    back cannot hand out an allowance.

    The file is `{"schema_version": 1, "bulk_download_starts": [<ISO 8601 UTC>, ...]}`, pruned to
    the window on every write.

    ## Reading what it cannot trust

    An unreadable ledger does not say "nothing spent", because nothing spent means five available.
    A file here that is not a ledger this class wrote is read as `limit` downloads started when
    the file was last written (its mtime): fully spent for 24 hours, then released.

    This file is the only one counted. The builds before `v1-e34-t06` kept a calendar-day ledger,
    `caselist-sync-downloads.json`, which the builds after it read beside this one while an
    old-format build still ran against the same state directory. None has since `v1-e34-t09`, which
    removed that read: a copy left behind is neither read nor removed.
    """

    def __init__(
        self,
        path: Path,
        *,
        limit: int = DEFAULT_BULK_DOWNLOADS_PER_DAY,
        on_written: Callable[[Path], None] | None = None,
    ) -> None:
        self.path = Path(path)
        self.limit = limit
        self._on_written = on_written

    @staticmethod
    def window_start(now: datetime) -> datetime:
        """The start of the 24 hours a download at `now` is counted against. Not itself inside it."""
        return now - BULK_DOWNLOAD_WINDOW

    def starts(self) -> tuple[datetime, ...]:
        """Every download start this ledger accounts for, oldest first."""
        return tuple(sorted(self._own_starts()))

    def spent_in_window(self, now: datetime) -> int:
        """Downloads started in the 24 hours before `now`, or after it."""
        since = self.window_start(now)
        return sum(1 for started in self.starts() if started > since)

    def remaining_at(self, now: datetime) -> int:
        return max(self.limit - self.spent_in_window(now), 0)

    def record(self, started_at: datetime) -> None:
        """Add one download that started at `started_at`. A dry run never calls this."""
        _require_aware(started_at)
        since = self.window_start(started_at)
        kept = [started for started in self._own_starts() if started > since]
        kept.append(started_at)
        write_state_file(
            self.path,
            {
                "schema_version": DOWNLOAD_LEDGER_SCHEMA_VERSION,
                "bulk_download_starts": [started.astimezone(UTC).isoformat() for started in sorted(kept)],
            },
        )
        if self._on_written is not None:
            self._on_written(self.path)

    def _own_starts(self) -> tuple[datetime, ...]:
        if not self.path.is_file():
            return ()
        starts = _parsed_starts(_read_json_object(self.path))
        if starts is None:
            logger.warning(
                "caselist sync: the download ledger is not one this build wrote; counting it as spent"
            )
            return self._spent_when_written(self.path, self.limit)
        return starts

    @staticmethod
    def _spent_when_written(path: Path, downloads: int) -> tuple[datetime, ...]:
        """`downloads` starts at the moment `path` was last written, the latest any of them can be."""
        try:
            written = datetime.fromtimestamp(path.stat().st_mtime, UTC)
        except OSError:  # gone since it was found: there is nothing left to count
            return ()
        return (written,) * downloads


def _parsed_starts(body: dict[str, object] | None) -> tuple[datetime, ...] | None:
    """The starts a ledger this class wrote records, or `None` if `body` is not one."""
    if body is None or body.get("schema_version") != DOWNLOAD_LEDGER_SCHEMA_VERSION:
        return None
    raw = body.get("bulk_download_starts")
    if not isinstance(raw, list):
        return None
    starts: list[datetime] = []
    for value in cast("list[object]", raw):
        if not isinstance(value, str):
            return None
        try:
            started = datetime.fromisoformat(value)
        except ValueError:
            return None
        if started.tzinfo is None:
            return None
        starts.append(started)
    return tuple(starts)


def _require_aware(moment: datetime) -> datetime:
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError("a download start must be timezone-aware")
    return moment


@dataclass(frozen=True, slots=True)
class OpenEvDelivery:
    """What one OpenEv id's download held when this machine last imported it. Digests only."""

    download_sha256: str
    """The download itself: the single document, or the camp release's zip."""

    path_sha256: str | None
    """The SHA-256 of the file's upstream path (`OpenEvFile.path`), never the path itself."""

    member_sha256: frozenset[str]
    """Every member the importer classified, stored or refused. Junk it skipped has no digest."""

    def as_json(self) -> dict[str, object]:
        return {
            "download_sha256": self.download_sha256,
            "path_sha256": self.path_sha256,
            "member_sha256": sorted(self.member_sha256),
        }


class OpenEvDeliveries:
    """Which bytes each OpenEv id delivered, so a removed one can be recognised before it is fetched.

    The suppression list names digests and the OpenEv listing names ids, and a digest is only known
    once the bytes are in hand. This file joins the two for every id this machine has imported:
    `{"schema_version": 1, "deliveries": {"<openev id>": {"download_sha256": ..., "path_sha256":
    ..., "member_sha256": [...]}}}`.

    **It records no removal.** There is no field here that says an id was removed, suppressed or
    refused, so it cannot disagree with the suppression list about any of those: whether an id is
    removed is asked of the list on every run (:meth:`CaselistSyncService._select_openev`). What it
    records is a fact about upstream — these bytes came from that id — which no removal and no
    un-suppress changes. Like the suppression list it holds no name: digests and ids only.

    Written after each import of an OpenEv download completes, never by a dry run, and by a removal
    that deletes an id's copy from the inbox when this record does not yet know what the id
    delivered (`v1-e30-t09`, :meth:`remember_if_unknown`): the inbox copy was the only other place
    those digests could be read from, and without them the next run would fetch the removed file
    again. A file that cannot be read is treated as empty, with a warning: what it would have said is
    recovered by the next download of each id, which costs that download once and nothing worse,
    since the importer refuses a removed file on its own.
    """

    def __init__(self, path: Path, *, on_written: Callable[[Path], None] | None = None) -> None:
        self.path = Path(path)
        self._on_written = on_written

    def read(self) -> dict[int, OpenEvDelivery]:
        """Every id this machine has imported, and what it delivered."""
        if not self.path.is_file():
            return {}
        deliveries = _parsed_deliveries(_read_json_object(self.path))
        if deliveries is None:
            logger.warning(
                "caselist sync: the OpenEv delivery record is not one this build wrote; ignoring it, "
                "so a removed camp file this machine cannot recognise may be fetched once more"
            )
            return {}
        return deliveries

    def upstream_paths(self) -> dict[int, str]:
        """`{openev id: SHA-256 of its upstream path}` for every id this record knows the path of.

        What a release-manifest row's `upstream_path_sha256` is (`v1-e30-t14`): the removal plan
        reads it beside the rows, and `caselist reimport-openev-metadata` writes it onto the rows of
        a release imported before the rows carried it.
        """
        return {
            openev_id: delivery.path_sha256
            for openev_id, delivery in self.read().items()
            if delivery.path_sha256 is not None
        }

    def remember_if_unknown(self, openev_id: int, delivery: OpenEvDelivery) -> bool:
        """Record `delivery` for `openev_id` unless the record already holds that id. True if it wrote.

        What an import recorded is never replaced: it carries the upstream path's digest, which a
        removal reading the bytes off the inbox cannot know.
        """
        if openev_id in self.read():
            return False
        self.record(openev_id, delivery)
        return True

    def record(self, openev_id: int, delivery: OpenEvDelivery) -> None:
        """Remember what `openev_id` delivered, replacing anything remembered for it before."""
        deliveries = self.read()
        deliveries[openev_id] = delivery
        write_state_file(
            self.path,
            {
                "schema_version": OPENEV_DELIVERIES_SCHEMA_VERSION,
                "deliveries": {str(one): deliveries[one].as_json() for one in sorted(deliveries)},
            },
        )
        if self._on_written is not None:
            self._on_written(self.path)


_SHA256_HEX: Final = re.compile(r"^[0-9a-f]{64}$")


def _parsed_deliveries(body: dict[str, object] | None) -> dict[int, OpenEvDelivery] | None:
    """The deliveries a record :class:`OpenEvDeliveries` wrote holds, or `None` if `body` is not one."""
    if body is None or body.get("schema_version") != OPENEV_DELIVERIES_SCHEMA_VERSION:
        return None
    raw = body.get("deliveries")
    if not isinstance(raw, dict):
        return None
    deliveries: dict[int, OpenEvDelivery] = {}
    for key, value in cast("dict[str, object]", raw).items():
        if not key.isdigit() or not isinstance(value, dict):
            return None
        fields = cast("dict[str, object]", value)
        download = fields.get("download_sha256")
        path = fields.get("path_sha256")
        members = fields.get("member_sha256")
        if (
            not _is_sha256(download)
            or not (path is None or _is_sha256(path))
            or not isinstance(members, list)
        ):
            return None
        listed = cast("list[object]", members)
        if not all(_is_sha256(one) for one in listed):
            return None
        deliveries[int(key)] = OpenEvDelivery(
            download_sha256=cast("str", download),
            path_sha256=cast("str | None", path),
            member_sha256=frozenset(cast("list[str]", listed)),
        )
    return deliveries


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256_HEX.match(value) is not None


def _read_json_object(path: Path) -> dict[str, object] | None:
    """The JSON object at `path`, or `None` when there is none, or it is not readable as one.

    A state file this module wrote and something else corrupted is not a reason to fail a run
    when the worst it costs is a download: the ledger and the delivery record are recoverable from
    what the server and the manifests say, so an unreadable one is treated as saying nothing. The
    pending-work file is not read with this (`v1-e34-t18`): what it names may be remembered nowhere
    else, so :meth:`PendingWork.read` refuses one it cannot read.
    """
    if not path.is_file():
        return None
    try:
        body: object = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return cast("dict[str, object]", body) if isinstance(body, dict) else None


def write_state_file(path: Path, body: Mapping[str, object]) -> None:
    """Write `body` to `path` atomically and durably, so no run leaves half a state file.

    To a second file in the same directory, renamed over `path` once it is complete: a rename
    within one directory replaces the name in one step, so a reader finds the old file or the new
    one and never part of either. It is what lets :meth:`PendingWork.read` refuse a file cut short
    without ever having been the cause of one.

    **On the disk before it has the name, and the name on the disk after** (`v1-e34-t19`). A rename
    orders names, not bytes: after a power cut the name can point at a file whose contents never
    left the page cache, which is a state file cut short by the very write meant to prevent one.
    So the second file is flushed and fsynced before the rename, and the directory is fsynced after
    it. This is every state file this module writes: the pending-work file, the download ledger,
    the OpenEv delivery record and each run's summary; and, since `v1-e34-t23`, the run monitor's
    list of records still owed to the bucket (:mod:`debate_core.application.sync_runs`).

    An `fsync` that fails is a write that failed: the `OSError` is raised as it is, as a failed
    write always was here. Before the rename, `path` still holds what it held.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.incoming")
    with temporary.open("w", encoding="utf-8") as stream:
        stream.write(json.dumps(body, sort_keys=True, indent=2) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    _fsync_directory(path.parent)


def append_state_line(path: Path, line: bytes) -> None:
    """Append `line` to the log at `path` in one write, and put it on the disk before returning.

    The run log and the run details (`v1-e34-t23`): an append has no second file to rename, so the
    rule of :func:`write_state_file` is the part of it that applies. The line goes in a single
    `O_APPEND` write, so two writers cannot interleave; the file is fsynced holding it; and the
    directory is fsynced after, because the first append is the one that gave the file its name.
    A failed `fsync` is a failed append, raised as the operating system's own `OSError`.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        os.write(descriptor, line)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    _fsync_directory(path.parent)


def remove_state_file(path: Path) -> None:
    """Remove the state file at `path`, when there is one, and put its going on the disk.

    What a state file that owes nothing any more becomes (`v1-e34-t23`): a name the disk still held
    after a power cut would bring back a file that owes what was since published.
    """
    path.unlink(missing_ok=True)
    if path.parent.is_dir():
        _fsync_directory(path.parent)


def _fsync_directory(directory: Path) -> None:
    """Put `directory`'s own entries on the disk: the rename that just happened in it."""
    descriptor = os.open(directory, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


# ------------------------------------------------------------------------------------------------
# The run summary
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RunSummary:
    """Everything one run did, in the shape the console table and the JSON file both read.

    Numbers, slugs, dates, archive names and digests only. No token, no school, no team code, no
    disclosure path, no camp file title — this file is written to disk and, from `v1-e34-t03`, to
    the bucket, and `docs/policies/caselist-data-use.md` rule 4 governs both.
    """

    run_id: str
    started_at: datetime
    finished_at: datetime
    dry_run: bool
    caselists: tuple[str, ...]
    stages: tuple[StageRecord, ...]
    archives: tuple[ArchiveSelection, ...] = ()
    openev: tuple[OpenEvSelection, ...] = ()
    archives_downloaded: int = 0
    openev_downloaded: int = 0
    files_imported: int = 0
    """Members whose bytes an importer filed: new, carried forward, revised or duplicate."""

    files_duplicate: int = 0
    """Of those, the ones whose bytes the store already held under another path."""

    files_skipped: int = 0
    """Archive members no importer will take: macOS junk, lock files, symlinks, unsafe paths."""

    blobs_stored: int = 0
    """Distinct files the blob store did not already have. Zero on a re-run with nothing new."""
    parse: ParseStageCounts | None = None
    """The parse stage's counts, or `None` when it parsed nothing: turned off, or nothing imported."""

    parsed_stores_owed: tuple[ParsedStoreOwed, ...] = ()
    """Each caselist whose parsed store the parse stage did not publish complete, with the command
    that finishes it, in the order the stage met them (`v1-e34-t31`). Empty when nothing is owed."""

    search_index: SearchIndexStageCounts | None = None
    """The index the search index stage left current, or `None` when the stage reached none."""

    objects_published: int = 0
    """Objects the publish stage uploaded from the raw store: sources and manifests (`v1-e34-t28`)."""

    manifests_published: int = 0
    """Of those, the manifests (`v1-e34-t28`): every one of a republish that uploaded a manifest alone."""

    reports_written: int = 0
    landscape: tuple[LandscapeCaselistReport, ...] = ()
    """The landscape stage's report of each caselist it considered (`v1-e40-t19`); empty when it did not
    run. The run's details keep it; the summary's JSON does not, so its keys stay as they were."""
    snapshots_imported: tuple[str, ...] = ()
    pending_publish: tuple[str, ...] = ()
    bulk_downloads_allowed: int = 0
    """What was left of the five when the run planned."""

    bulk_downloads_spent_in_window: int = 0
    """Bulk downloads started in the 24 hours before the run planned, by this run's ledger."""

    bulk_download_window_start: datetime | None = None
    """Where those 24 hours began, or `None` when the run never planned (`--publish-pending`)."""

    suppression_list_local_copy_only: str | None = None
    """Why the suppression list was read from this machine's copy alone, or `None` if it was not.

    Set when the bucket's copy needed a login the run did not have; see "Credentials, and stages
    that come back later" in the module docstring.
    """

    inbox_retention: InboxRetention | None = None
    """What the retention stage removed and kept, or `None` when it judged nothing (`v1-e34-t11`)."""

    full_archive: FullArchivePlan | None = None
    """What the complete-archive rotation decided, and why; `None` when the run never planned."""

    full_archive_imports: tuple[FullArchiveImport, ...] = ()
    """The complete archives this run imported, each with its withdrawal counts (`v1-e34-t04`)."""

    full_archive_recounts: tuple[CompleteArchiveRecount, ...] = ()
    """Complete archives imported before, counted again after a weekly dated before them (`v1-e30-t18`)."""

    held_by_request: Mapping[str, int] = field(default_factory=lambda: dict[str, int]())
    """Uploads the imports refused because a removal holds their path, by that removal's request id
    (`v1-e30-t13`'s :attr:`~debate_core.application.caselist.import_service.ImportReport.held_by_request`,
    summed over the run's imports, `v1-e34-t23`). Request ids and counts: never a path."""

    stage_times: tuple[StageTime, ...] = ()
    """When each stage the run carried out started and ended, in the run's order (`v1-e40-t03`). A
    stage a dry run only planned has none."""

    data_volume: DataVolumeUsage | None = None
    """The fullest the data directory's volume was after a stage, or `None` when the run read none:
    `storage.volume_warning_percent` unset, or every reading failed (`v1-e40-t03`)."""

    @property
    def archives_seen(self) -> int:
        return len(self.archives)

    @property
    def archives_deferred(self) -> int:
        """Archives this run wanted and the daily bulk-download cap left for a later run."""
        return sum(1 for one in self.archives if one.deferred_by_cap)

    @property
    def archives_wanted(self) -> int:
        """Archives newer than what this machine held: those fetched plus those the cap deferred.

        The number `archives_downloaded` is to be read against. When the two differ the run was
        truncated by the cap, which a caption reporting only "N downloaded" cannot show
        (`v1-e34-t03` ac5).
        """
        return sum(1 for one in self.archives if one.wanted or one.deferred_by_cap)

    @property
    def openev_skipped_as_removed(self) -> int:
        """Camp files not fetched because the suppression list stops everything they deliver."""
        return sum(1 for one in self.openev if one.decision is SelectionDecision.SKIPPED_AS_REMOVED)

    @property
    def duration_seconds(self) -> float:
        return (self.finished_at - self.started_at).total_seconds()

    @property
    def succeeded(self) -> bool:
        """True when no stage that puts bytes somewhere durable failed.

        A parse or landscape stage that failed is reported and does not make the run a failure:
        the captured bytes are already safe and the derivation can be recomputed.
        """
        return not any(
            record.outcome is StageOutcome.FAILED and record.stage in REQUIRED_STAGES
            for record in self.stages
        )

    @property
    def failure_codes(self) -> tuple[str, ...]:
        """The error code of every failure behind a failed required stage, once each; empty on success.

        What `caselist pull` decides its exit status from (`v1-e34-t13`): the run may succeed on a
        retry only when every code here is one a retry may cure. A failed required stage that
        recorded no code contributes
        :data:`~debate_core.application.errors.UNMODELLED_ERROR_CODE`, which is on nobody's list of
        those, so a failure nobody classified is never reported as transient. A stage outside
        :data:`REQUIRED_STAGES` contributes nothing, as it decides nothing about :attr:`succeeded`.
        """
        codes: list[str] = []
        for record in self.stages:
            if record.outcome is StageOutcome.FAILED and record.stage in REQUIRED_STAGES:
                codes.extend(record.error_codes or (UNMODELLED_ERROR_CODE,))
        return tuple(dict.fromkeys(codes))

    @property
    def nothing_new(self) -> bool:
        """True when there was nothing to fetch and nothing waiting to be published.

        Not true of a run that *was not allowed* to fetch. A run whose every candidate the daily
        cap deferred downloads nothing, imports nothing and owes no publish, and used to report
        "none newer than what this machine already holds" against a store that held none of them
        — measured in dev on 2026-09-24 (`v1-e34-t03` ac6, `docs/data/caselist-sync-runs.md`).
        """
        return (
            self.archives_downloaded == 0
            and self.openev_downloaded == 0
            and self.archives_deferred == 0
            and not self.snapshots_imported
            and not self.pending_publish
        )

    def stage(self, stage: SyncStage) -> StageRecord | None:
        return next((record for record in self.stages if record.stage is stage), None)

    def as_json(self) -> dict[str, object]:
        """The summary as it is written to disk and returned by `caselist pull --json`."""
        return {
            "schema_version": RUN_SUMMARY_SCHEMA_VERSION,
            "run_id": self.run_id,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat(),
            "duration_seconds": round(self.duration_seconds, 3),
            "dry_run": self.dry_run,
            "succeeded": self.succeeded,
            "nothing_new": self.nothing_new,
            "caselists": list(self.caselists),
            "stages": [record.as_json() for record in self.stages],
            "archives_seen": self.archives_seen,
            "archives_wanted": self.archives_wanted,
            "archives_downloaded": self.archives_downloaded,
            "archives_deferred": self.archives_deferred,
            "openev_seen": len(self.openev),
            "openev_downloaded": self.openev_downloaded,
            "openev_skipped_as_removed": self.openev_skipped_as_removed,
            "files_imported": self.files_imported,
            "files_duplicate": self.files_duplicate,
            "files_skipped": self.files_skipped,
            "blobs_stored": self.blobs_stored,
            "parse": self.parse.as_json() if self.parse is not None else None,
            # Additive (`v1-e34-t31`): the version stays.
            "parsed_stores_owed": [one.as_json() for one in self.parsed_stores_owed],
            # Additive (`v1-e39-t09`): the version stays.
            "search_index": self.search_index.as_json() if self.search_index is not None else None,
            "objects_published": self.objects_published,
            # Additive (`v1-e34-t28`): the version stays.
            "manifests_published": self.manifests_published,
            "reports_written": self.reports_written,
            "snapshots_imported": list(self.snapshots_imported),
            "pending_publish": list(self.pending_publish),
            "bulk_downloads_allowed": self.bulk_downloads_allowed,
            "bulk_downloads_spent_in_window": self.bulk_downloads_spent_in_window,
            "bulk_download_window_start": (
                self.bulk_download_window_start.isoformat() if self.bulk_download_window_start else None
            ),
            "suppression_list_local_copy_only": self.suppression_list_local_copy_only,
            "inbox_retention": self.inbox_retention.as_json() if self.inbox_retention is not None else None,
            # Additive (`v1-e34-t07`'s rule): the version stays. Withdrawals live here and nowhere
            # near a weekly's path-level REMOVED, which only the manifests carry.
            "full_archive": (
                {
                    **self.full_archive.as_json(),
                    "imported": [one.as_json() for one in self.full_archive_imports],
                }
                if self.full_archive is not None
                else None
            ),
            # Additive, like `full_archive` (`v1-e30-t18`): a complete archive imported by an earlier
            # run and counted again by this one, which a run that planned no refresh has as well.
            "full_archive_recounted": [one.as_json() for one in self.full_archive_recounts],
            # Additive (`v1-e34-t23`): uploads a removal's hold refused, by request id.
            "held_by_request": dict(sorted(self.held_by_request.items())),
            # Additive (`v1-e40-t03`): when each stage ran, and how full the data volume got.
            "stage_times": [one.as_json() for one in self.stage_times],
            "data_volume": self.data_volume.as_json() if self.data_volume is not None else None,
            "selections": [one.as_json() for one in self.archives],
            "openev_selections": [one.as_json() for one in self.openev],
        }


# ------------------------------------------------------------------------------------------------
# The service
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _StageFailure:
    """One failure a stage records instead of raising: its sentence, its codes, and its fix if any."""

    sentence: str
    codes: tuple[str, ...]
    hint: str | None = None


@dataclass
class _RunTally:
    """What a run has accumulated so far. Mutable, private, and never leaves this module."""

    stages: list[StageRecord] = field(default_factory=lambda: list[StageRecord]())
    archives: tuple[ArchiveSelection, ...] = ()
    openev: tuple[OpenEvSelection, ...] = ()
    downloaded_archives: list[tuple[ArchiveSelection, DownloadedFile]] = field(
        default_factory=lambda: list[tuple[ArchiveSelection, DownloadedFile]]()
    )
    downloaded_openev: list[tuple[OpenEvSelection, DownloadedFile]] = field(
        default_factory=lambda: list[tuple[OpenEvSelection, DownloadedFile]]()
    )
    files_imported: int = 0
    files_duplicate: int = 0
    files_skipped: int = 0
    blobs_stored: int = 0
    parse: ParseStageCounts | None = None
    parsed_stores_owed: tuple[ParsedStoreOwed, ...] = ()
    search_index: SearchIndexStageCounts | None = None
    objects_published: int = 0
    manifests_published: int = 0
    reports_written: int = 0
    landscape: tuple[LandscapeCaselistReport, ...] = ()
    parse_taken_up: list[str] = field(default_factory=lambda: list[str]())
    """The caselists the parse stage set out to parse in this run (`v1-e40-t19`)."""
    parse_completed: list[str] = field(default_factory=lambda: list[str]())
    """Of those, the ones it parsed to the end, under the failure-rate threshold: what the landscape
    stage reports (`v1-e40-t19`)."""
    snapshots_imported: list[str] = field(default_factory=lambda: list[str]())
    publish_targets: list[PendingSnapshot] = field(default_factory=lambda: list[PendingSnapshot]())
    published: list[PendingSnapshot] = field(default_factory=lambda: list[PendingSnapshot]())
    pending_publish: list[PendingSnapshot] = field(default_factory=lambda: list[PendingSnapshot]())
    bulk_downloads_allowed: int = 0
    bulk_downloads_spent_in_window: int = 0
    bulk_download_window_start: datetime | None = None
    suppression_list_local_copy_only: str | None = None
    confirmed: set[PendingSnapshot] = field(default_factory=lambda: set[PendingSnapshot]())
    """Snapshots the report stage found in sync in the bucket this run."""
    inbox_retention: InboxRetention | None = None
    full_archive: FullArchivePlan | None = None
    full_archive_imports: list[FullArchiveImport] = field(default_factory=lambda: list[FullArchiveImport]())
    full_archive_recounts: dict[tuple[str, str], CompleteArchiveRecount] = field(
        default_factory=lambda: dict[tuple[str, str], CompleteArchiveRecount]()
    )
    """Each caselist's newest complete archive, counted again after an earlier-dated weekly; the last wins."""
    held_copies_taken_out: int = 0
    """Archives that held nothing but removed or held files, taken out of the inbox once imported."""
    held_by_request: dict[str, int] = field(default_factory=lambda: dict[str, int]())
    """Uploads the imports refused at a held path, by request id (`v1-e34-t23`)."""
    owed_for_drift: frozenset[PendingSnapshot] = frozenset()
    """What an earlier run owed again because its manifest drifted, and every run since has still
    owed (`v1-e34-t26`): the report stage owes none of these a third time. From the caller, which
    reads the run log (:func:`~debate_core.application.sync_runs.snapshots_owed_again_for_drift`)."""
    comparisons_owed: tuple[PendingSnapshot, ...] = ()
    """What the newest run's report stage was cut short before comparing, for this run's report stage
    to compare (`v1-e34-t28`). From the caller, which reads the run's details
    (:func:`~debate_core.application.sync_runs.comparisons_owed_by_the_newest_run`)."""
    stage_times: list[StageTime] = field(default_factory=lambda: list[StageTime]())
    data_volume: DataVolumeUsage | None = None
    """The fullest reading so far, when the run reads its volume (`v1-e40-t03`)."""
    on_line: Callable[[StepLine], None] = say_nothing
    """Where each stage's start and end lines, and the parse's progress lines, go (`v1-e40-t43`)."""

    def count_held(self, held_by_request: Mapping[str, int]) -> None:
        for request_id, count in held_by_request.items():
            self.held_by_request[request_id] = self.held_by_request.get(request_id, 0) + count

    def record(self, stage: SyncStage, outcome: StageOutcome, reason: str | None = None) -> None:
        self.stages.append(StageRecord(stage=stage, outcome=outcome, reason=reason))

    def pend(
        self,
        stage: SyncStage,
        reason: str,
        found_first: Sequence[_StageFailure] = (),
        *,
        drift: Sequence[SnapshotDrift] = (),
        not_compared: Sequence[PendingSnapshot] = (),
    ) -> None:
        """Record `stage` as pending on a login, with what it had already found as earlier findings.

        Their codes go to :attr:`StageRecord.earlier_findings` and never to its `error_codes`: a
        pending stage decides nothing about the exit (`v1-e34-t13`). The report stage's `drift`
        goes with them (`v1-e34-t23`), and what it did not reach (`not_compared`, `v1-e34-t28`).
        """
        self.stages.append(
            StageRecord(
                stage=stage,
                outcome=StageOutcome.PENDING,
                reason=reason,
                earlier_findings=tuple(dict.fromkeys(code for one in found_first for code in one.codes)),
                drift=tuple(drift),
                not_compared=tuple(not_compared),
            )
        )

    def fail(
        self,
        stage: SyncStage,
        reason: str,
        failures: Sequence[_StageFailure],
        *,
        fix: str | None = None,
        drift: Sequence[SnapshotDrift] = (),
    ) -> None:
        """Record `stage` as failed on `failures`: every code once, and each distinct fix.

        `fix` is one that belongs to how the stage ended and to no single failure; it comes last.
        """
        hints = list(dict.fromkeys(hint for hint in (*(one.hint for one in failures), fix) if hint))
        self.stages.append(
            StageRecord(
                stage=stage,
                outcome=StageOutcome.FAILED,
                reason=reason,
                error_codes=tuple(dict.fromkeys(code for one in failures for code in one.codes)),
                hint=" ".join(hints) or None,
                drift=tuple(drift),
            )
        )

    def outcome_of(self, stage: SyncStage) -> StageOutcome | None:
        """How the latest record of `stage` ended, or `None` when it has not been recorded."""
        return next((record.outcome for record in reversed(self.stages) if record.stage is stage), None)

    def add_to_reason(self, stage: SyncStage, sentence: str) -> None:
        """Append `sentence` to the reason the latest record of `stage` gives.

        A reason that ends a sentence loses its full stop to the semicolon (`v1-e40-t22`): a pending
        parse stage's reason ends with its fix, and read `…stage").; this machine's copy…` before.
        """
        for index in range(len(self.stages) - 1, -1, -1):
            record = self.stages[index]
            if record.stage is stage:
                reason = f"{record.reason.removesuffix('.')}; {sentence}" if record.reason else sentence
                self.stages[index] = replace(record, reason=reason)
                return


@dataclass(frozen=True, slots=True)
class _JudgedLocally:
    """One inbox file after the retention checks that need no bucket. Private to the stage."""

    name: str
    kind: InboxFileKind
    byte_size: int
    path: Path
    decision: RetentionDecision | None
    """The first local check it failed, :attr:`RetentionDecision.JUNK_ONLY` for a camp release of
    junk alone, which no bucket is asked about, or `None` when only the bucket's confirmation is left."""
    snapshots: frozenset[PendingSnapshot] = frozenset()
    """The snapshots its bytes were imported into, which the bucket must hold in sync.

    Never empty when :attr:`decision` is `None`: a file is imported only by being in one.
    """
    openev_id: int | None = None
    """See :attr:`InboxFileVerdict.openev_id`."""


@dataclass(frozen=True, slots=True)
class _ImportQueue:
    """One caselist's weeklies for the import stage: those to import in order, and those behind a gap."""

    ready: tuple[tuple[ArchiveSelection, Path], ...]
    waiting: int
    """In the inbox, and newer than a week this run could not import or did not obtain."""


class CaselistSyncService:
    """Runs one weekly pull: select, download, import, publish, then the optional stages.

    Built by the composition root from the services the other tasks own::

        service = CaselistSyncService(
            source=container.opencaselist_client(),
            archive_importer=container.caselist_import(),
            openev_importer=container.openev_import(),
            local=local_evidence,
            read_archive=reader,
            event_for_caselist=event_for_caselist,
            inbox=settings.caselist.inbox_dir,
            state_dir=settings.storage.data_dir,
            suppression=container.suppression_list(),  # the importers' list: both copies
            publisher=container.caselist_publish(),   # None when no bucket is configured
        )

    Args:
        source: Where archives and OpenEv files are listed and fetched from (`v1-e34-t01`).
        archive_importer: The weekly-archive importer (`v1-e30-t03`).
        openev_importer: The OpenEv camp-file importer (`v1-e30-t04`).
        local: This machine's evidence store, read for the latest snapshot per caselist and
            written for each import's manifest. Its `object_path_for` must be set.
        read_archive: Reads a downloaded `.zip` into importable entries.
        event_for_caselist: Which event a caselist slug debates, or `None` when this build does
            not know. A caselist whose event is unknown is not imported, because the event decides
            which sides are legal on a disclosure.
        inbox: Where downloads land and where the importer reads them from.
        state_dir: Where the run lock, the pending-work file, the download ledger, the OpenEv
            delivery record and the run summaries live. The environment's data directory.
        suppression: The removal suppression list, read to skip camp files a removal has taken
            out. Required, with no default, and it should be the very list the importers were
            built with — the union of this machine's copy and the bucket's when there is a bucket —
            so the skip and the importers' refusal can never read two different lists.
        publisher: The S3 publisher (`v1-e30-t05`), or `None` for an environment with no bucket.
        status: The local-against-bucket comparison used by the report stage, or `None`.
        parse: The parse stage (`v1-e34-t17`), built over this same `suppression`, or `None` when
            `caselist.parse_imported_sources` turns it off.
        search_index: The search index stage (`v1-e39-t09`), or `None` where none is wired in.
        search_index_turned_off: `caselist.refresh_search_index` is off. The stage is then skipped
            with that setting's name as the reason, and never left out of the run.
        landscape: The weekly landscape stage (`v1-e40-t19`), or `None` where none is wired in.
        no_landscape: Why none is wired in, the stage's skip reason then: the setting that turned it
            off, a run outside bucket mode, or a build with no landscape configuration.
        openev_event: The event to file OpenEv files under when their own tags do not say.
        openev_year: The OpenEv release year to list, or `None` for the API's current year.
        bulk_downloads_per_day: The upstream ceiling; never raised above
            :data:`DEFAULT_BULK_DOWNLOADS_PER_DAY`.
        clock: Returns an aware `datetime`; the run's timestamps and the download window come from it.
        full_archive_rotation: The complete-archive rotation (`v1-e34-t04`), or `None` for it off,
            the default here; the composition root builds it from `caselist.full_archive_rotation`
            and `caselist.full_archive_interval_days`. Off, `--full-archive` still fetches one.
        read_full_archive: Reads a downloaded complete archive, within the complete archive's own
            size ceilings (`caselist.max_full_archive_bytes`). Defaults to `read_archive`.
        volume_warning_percent: `storage.volume_warning_percent`: past this share of the data
            directory's volume used after a stage, the summary warns (`v1-e40-t03`). `None`, the
            default, reads no volume.
        read_volume: How the data directory's volume is read; :func:`read_volume` unless a test
            stubs it.
        read_memory: How the memory high-water marks are read as each stage ends (`v1-e40-t31`):
            `v1-e40-t32`'s
            :func:`~debate_core.application.caselist.memory_high_water.read_memory_high_water`
            unless a test stubs it.
        backfile_caselists: `caselist.backfile_caselists`. A run asked for one of them, by
            `--caselist` or `--full-archive`, is refused with :class:`BackfileIsNotPulled` before
            anything is listed (`v1-e34-t34`).
        working_copy_outlives_the_run: The data directory the run works in is still there after
            it, so `caselist parse --publish-only` can publish a version directory the parse stage
            rebuilt and did not publish (`v1-e34-t31`). True in local mode. Not in bucket mode: the
            cloud run's working copy is on the task's ephemeral storage, and the parsed store a
            later run restores is the bucket's. Off, the default, every parsed store owed is named
            with `--publish`.
        bucket_mode: The run is a bucket-mode run, the cloud run's (`v1-e40-t18`): the parsed store
            is the cloud run's, so a parsed store the stage did not publish is named with the cloud
            cure (:func:`cloud_parse_cure`), never a command that publishes from the operator's
            working copy. The composition root's `_in_bucket_mode`. Off, the default, is local mode.
        full_parse_owed: Whether a caselist's parsed store has no directory of the running parser
            version though the caselist has sources, and which version that is (`v1-e40-t08`):
            :meth:`~debate_core.application.caselist_pull_parse.PullParseStage.full_parse_owed`.
            The parse stage asks it of every caselist the run follows, `openev` included, and parses
            each it names in full before the index stage. `None`, the default, asks nothing.
    """

    def __init__(
        self,
        *,
        source: CaselistArchiveSource,
        archive_importer: CaselistImportService,
        openev_importer: OpenEvImportService,
        local: LocalEvidence,
        read_archive: ArchiveReader,
        event_for_caselist: Callable[[str], Event | None],
        inbox: Path,
        state_dir: Path,
        suppression: SuppressionList,
        publisher: CaselistPublishService | None = None,
        status: CaselistStatusService | None = None,
        parse: CaselistParseStage | None = None,
        search_index: SearchIndexStage | None = None,
        search_index_turned_off: bool = False,
        landscape: LandscapeStage | None = None,
        no_landscape: str | None = None,
        openev_event: Event | None = None,
        openev_year: int | None = None,
        bulk_downloads_per_day: int = DEFAULT_BULK_DOWNLOADS_PER_DAY,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
        full_archive_rotation: FullArchiveRotation | None = None,
        read_full_archive: ArchiveReader | None = None,
        later_manifests: LaterManifests | None = None,
        volume_warning_percent: int | None = None,
        read_volume: Callable[[Path], VolumeReading] = read_volume,
        read_memory: Callable[[], MemoryHighWater] = read_memory_high_water,
        state_written: Callable[[Path], None] | None = None,
        after_publish: Callable[[], Awaitable[object]] | None = None,
        backfile_caselists: Sequence[str] = (),
        working_copy_outlives_the_run: bool = False,
        bucket_mode: bool = False,
        full_parse_owed: Callable[[str], Awaitable[str | None]] | None = None,
    ) -> None:
        self._source = source
        self._full_parse_owed = full_parse_owed
        self._working_copy_outlives_the_run = working_copy_outlives_the_run
        self._bucket_mode = bucket_mode
        # A backfile (`v1-e34-t34`) is never pulled, by the weekly run or by hand: refused in `plan`.
        self._backfiles = tuple(backfile_caselists)
        # Bucket mode (`v1-e40-t04`): each state file is saved as it is written, a download's start
        # before the download, and the run-state bundle after a publish that confirmed everything.
        self._state_written = state_written
        self._after_publish = after_publish
        self._volume_warning_percent = volume_warning_percent
        self._read_volume = read_volume
        self._read_memory = read_memory
        self._archives = archive_importer
        # The importer's own repository, local store and suppression list unless told otherwise, so
        # that no pull imports a weekly without measuring the later manifests again (`v1-e30-t18`).
        self._later_manifests = later_manifests or LaterManifests(
            caselists=archive_importer.caselists, local=local, suppression=suppression
        )
        self._openev_importer = openev_importer
        self._local = local
        self._read_archive = read_archive
        self._read_full_archive = read_full_archive or read_archive
        self._rotation = full_archive_rotation
        self._event_for_caselist = event_for_caselist
        self._inbox = Path(inbox)
        self._state_dir = Path(state_dir)
        self._publisher = publisher
        self._status = status
        self._parse = parse
        self._search_index = search_index
        self._no_search_index = _SEARCH_INDEX_TURNED_OFF if search_index_turned_off else _NO_SEARCH_INDEX
        self._landscape = landscape
        self._no_landscape = no_landscape or _NO_LANDSCAPE
        self._openev_event = openev_event
        self._openev_year = openev_year
        self._clock = clock
        self._ledger = DownloadLedger(
            self._state_dir / DOWNLOAD_LEDGER_FILENAME,
            limit=min(bulk_downloads_per_day, DEFAULT_BULK_DOWNLOADS_PER_DAY),
            on_written=state_written,
        )
        self._pending = PendingWork(self._state_dir / PENDING_WORK_FILENAME, on_written=state_written)
        self._parse_owed = ParseOwed(self._state_dir / PARSE_OWED_FILENAME, on_written=state_written)
        self._suppression = suppression
        self._deliveries = OpenEvDeliveries(
            self._state_dir / OPENEV_DELIVERIES_FILENAME, on_written=state_written
        )
        self._local_directories = _named_directories(
            (self._inbox, "the inbox"), (self._state_dir, "the data directory")
        )

    # --------------------------------------------------------------------------------------
    # Entry points
    # --------------------------------------------------------------------------------------

    @property
    def pending_work(self) -> PendingWork:
        """The publishes this machine still owes, so a command can report them without a run."""
        return self._pending

    @property
    def parse_owed(self) -> ParseOwed:
        """The parses this machine's runs still owe (`v1-e40-t08`)."""
        return self._parse_owed

    async def plan(self, caselists: Sequence[str], *, full_archive: str | None = None) -> SyncPlan:
        """Decide what a run would fetch, using listing calls only and writing nothing.

        This is the whole of `--dry-run`: no download, no import, no upload, no state file. It is
        also the first stage of a real run, so the two can never disagree about what was selected.

        The weeklies are budgeted first; the complete-archive rotation then decides from what they
        leave (:func:`decide_full_archives`). `full_archive` is `--full-archive <slug>`: that
        caselist's newest complete archive takes the run's one slot, still after the weeklies, and
        the caselist is pulled too when it is not among `caselists`.
        """
        refuse_backfiles([*caselists, full_archive], self._backfiles)
        caselists = _with_requested(caselists, full_archive)
        if not caselists:
            raise NoCaselistsConfigured
        now = self._clock()
        allowed = self._ledger.remaining_at(now)
        inbox_names = self._inbox_names()
        selections: list[ArchiveSelection] = []
        full_listings: list[ArchiveListing] = []
        listed_order: list[tuple[str, str]] = []
        for caselist in caselists:
            weekly, full, order = await self._select_archives(caselist, inbox_names=inbox_names)
            selections.extend(weekly)
            full_listings.extend(full)
            listed_order.extend(order)
        selections = within_daily_budget(selections, allowed=allowed)
        # After the weeklies, from what they left, never before (ac3).
        left = max(allowed - sum(1 for one in selections if one.wanted), 0)
        full_selections, full_plan = decide_full_archives(
            full_listings,
            caselists=caselists,
            last_refreshed={caselist: await self._newest_full_archive(caselist) for caselist in caselists},
            inbox_names=inbox_names,
            allowance=left,
            today=now.date(),
            rotation=self._rotation,
            requested=full_archive,
        )
        decided = {(one.caselist, one.name): one for one in (*selections, *full_selections)}
        openev = await self._select_openev(inbox_names=inbox_names)
        return SyncPlan(
            caselists=tuple(caselists),
            archives=tuple(decided[key] for key in listed_order),
            openev=tuple(openev),
            bulk_downloads_allowed=allowed,
            bulk_downloads_spent_in_window=self._ledger.spent_in_window(now),
            bulk_download_window_start=self._ledger.window_start(now),
            full_archive=full_plan,
        )

    async def run(
        self,
        caselists: Sequence[str],
        *,
        dry_run: bool = False,
        full_archive: str | None = None,
        owed_for_drift: Collection[PendingSnapshot] = (),
        comparisons_owed: Sequence[PendingSnapshot] = (),
        on_line: Callable[[StepLine], None] | None = None,
    ) -> RunSummary:
        """One whole pull. Holds the run lock for its duration.

        `on_line` hears each stage's start and end as it happens, and the parse's progress
        (`v1-e40-t43`; "What it logs as it goes" in the module docstring).

        `owed_for_drift` is what earlier runs owed again because the bucket's manifest drifted from
        this machine's, and every run since has still owed; see "What the pending-work file holds"
        in the module docstring (`v1-e34-t26`). :func:`run_pull` reads it from the run log.

        `comparisons_owed` is what the newest run published and its report stage did not compare,
        as for :meth:`publish_pending`: the report stage compares them after what this run
        publishes (`v1-e34-t28`, the PM's condition of 2026-10-22). A dry run is handed none.

        Raises :class:`SyncRunInProgress` at once if another run holds the lock, and
        :class:`NoCaselistsConfigured` if asked to pull nothing. Everything else is an outcome in
        the returned :class:`RunSummary` rather than an exception, because a run that got half way
        has captured bytes worth recording — the exceptions being an expired OpenCaselist token
        (policy E34 gate 5: the run stops and the operator is told), a store this machine cannot
        write manifests to, a manifest directory the operating system will not let the selection
        read, or a manifest file in one (:class:`~debate_core.application.errors.LocalStoreAccessDenied`,
        raised before anything is fetched, because a run that cannot see what it holds would fetch
        it all again),
        and a `full_archive` (`--full-archive <slug>`) the run cannot fetch,
        :class:`FullArchiveRefused`, raised before anything is downloaded. A dry run reports that
        refusal in its summary instead of raising it.
        """
        caselists = _with_requested(caselists, full_archive)
        if not caselists:
            raise NoCaselistsConfigured
        started = self._clock()
        with RunLock(self._state_dir / LOCK_FILENAME):
            tally = _RunTally(
                owed_for_drift=frozenset(owed_for_drift),
                comparisons_owed=tuple(comparisons_owed),
                on_line=on_line or say_nothing,
            )
            fallbacks = self._suppression_fallbacks()
            plan = await self._timed(
                SyncStage.SELECT,
                tally,
                lambda: self._selection_stage(caselists, tally, full_archive=full_archive),
            )
            self._note_local_copy_only(tally, SyncStage.SELECT, since=fallbacks)
            if tally.comparisons_owed:
                tally.add_to_reason(SyncStage.SELECT, _check_owed(tally.comparisons_owed))
            if full_archive is not None and not dry_run:
                _refuse_unless_fetchable(plan, full_archive)
            if dry_run:
                self._plan_remaining_stages(plan, tally)
            else:
                await self._execute(plan, tally)
            await self._timed(
                SyncStage.RETENTION, tally, lambda: self._retention_stage(tally, plan=plan, dry_run=dry_run)
            )
            summary = self._summarise(started, caselists, tally, dry_run=dry_run)
        if not dry_run:
            self._write_summary(summary)
        _log_summary(summary)
        return summary

    async def publish_pending(
        self,
        *,
        owed_for_drift: Collection[PendingSnapshot] = (),
        comparisons_owed: Sequence[PendingSnapshot] = (),
        on_line: Callable[[StepLine], None] | None = None,
    ) -> RunSummary:
        """Complete the publishes an earlier run deferred, and the check it was cut short on.

        What `caselist pull --publish-pending` runs after `aws sso login`. It takes the same lock,
        so it cannot overlap a scheduled run, and it drains the pending-work file: each snapshot
        the bucket confirms complete is removed from it, and everything else stays owed, whatever
        ended the stage (:func:`snapshots_still_owed`). A file that cannot be read is left as it
        is, and the publish stage fails on it (:class:`PendingWorkUnreadable`). `owed_for_drift` is
        :meth:`run`'s.

        `comparisons_owed` is what the newest run published and its report stage did not compare,
        because the session expired first (`v1-e34-t28`, the PM's ruling of 2026-10-22). The report
        stage compares exactly those, after what this run publishes, as it compares anything:
        :func:`run_pull` reads them from that run's details, for :meth:`run` as for this. Nothing
        else is compared again. `on_line` is :meth:`run`'s: its publish and report stages are told.
        """
        started = self._clock()
        with RunLock(self._state_dir / LOCK_FILENAME):
            tally = _RunTally(
                owed_for_drift=frozenset(owed_for_drift),
                comparisons_owed=tuple(comparisons_owed),
                on_line=on_line or say_nothing,
            )
            try:
                selected = f"{len(self._pending.read())} snapshot(s) owed"
            except PendingWorkUnreadable:
                # The publish stage reads it again and is the one that fails on it, with the fix.
                selected = "what is owed could not be read"
            if tally.comparisons_owed:
                selected += f"; {_check_owed(tally.comparisons_owed)}"
            tally.record(SyncStage.SELECT, StageOutcome.COMPLETED, selected)
            for stage in (SyncStage.DOWNLOAD, SyncStage.IMPORT):
                tally.record(stage, StageOutcome.SKIPPED, "publish-pending does no fetching or importing")
            await self._timed(SyncStage.PUBLISH, tally, lambda: self._publish_stage(tally))
            for stage in (SyncStage.PARSE, SyncStage.SEARCH_INDEX, SyncStage.LANDSCAPE):
                tally.record(stage, StageOutcome.SKIPPED, "publish-pending runs no derived stages")
            await self._timed(SyncStage.REPORT, tally, lambda: self._report_stage(tally))
            tally.record(
                SyncStage.RETENTION,
                StageOutcome.SKIPPED,
                "publish-pending removes nothing from the inbox; the next pull does",
            )
            summary = self._summarise(started, (), tally, dry_run=False)
        self._write_summary(summary)
        _log_summary(summary)
        return summary

    # --------------------------------------------------------------------------------------
    # Selection
    # --------------------------------------------------------------------------------------

    async def _selection_stage(
        self, caselists: Sequence[str], tally: _RunTally, *, full_archive: str | None = None
    ) -> SyncPlan:
        """Run :meth:`plan` as a stage, recording a listing that failed rather than raising it."""
        try:
            plan = await self.plan(caselists, full_archive=full_archive)
        except ProviderRateLimited as limited:
            now = self._clock()
            plan = SyncPlan(
                caselists=tuple(caselists),
                archives=(),
                openev=(),
                bulk_downloads_allowed=0,
                bulk_downloads_spent_in_window=self._ledger.spent_in_window(now),
                bulk_download_window_start=self._ledger.window_start(now),
            )
            tally.record(SyncStage.SELECT, StageOutcome.SKIPPED, f"OpenCaselist is rate limiting: {limited}")
            tally.archives, tally.openev = plan.archives, plan.openev
            return plan
        tally.archives, tally.openev = plan.archives, plan.openev
        tally.bulk_downloads_allowed = plan.bulk_downloads_allowed
        tally.bulk_downloads_spent_in_window = plan.bulk_downloads_spent_in_window
        tally.bulk_download_window_start = plan.bulk_download_window_start
        tally.full_archive = plan.full_archive
        fetch = len(plan.archives_to_download) + len(plan.openev_to_download)
        deferred = sum(1 for one in plan.archives if one.deferred_by_cap)
        listed = f"{len(plan.archives)} archive(s) and {len(plan.openev)} OpenEv file(s) listed; "
        # What the run counted against, so nobody has to open the ledger to see it (ac2b).
        window = (
            f"{plan.bulk_downloads_spent_in_window} of {self._ledger.limit} bulk download(s) spent in "
            f"the 24 hours from {plan.bulk_download_window_start.astimezone(UTC):%Y-%m-%d %H:%M} UTC, "
            f"{plan.bulk_downloads_allowed} left"
        )
        if deferred:
            wanted = fetch + deferred
            detail = (
                f"{listed}{fetch} to fetch of {wanted} wanted, {deferred} deferred by the daily "
                f"download cap; {window}"
            )
        else:
            detail = f"{listed}{fetch} to fetch; {window}"
        full = f"; {plan.full_archive.reason}" if plan.full_archive is not None else ""
        tally.record(
            SyncStage.SELECT,
            StageOutcome.COMPLETED,
            detail + full + _removal_sentence(plan.openev) + _revision_sentence(plan.openev),
        )
        return plan

    async def _select_archives(
        self, caselist: str, *, inbox_names: frozenset[str]
    ) -> tuple[list[ArchiveSelection], list[ArchiveListing], list[tuple[str, str]]]:
        """Decide about every weekly and undated archive one caselist lists.

        Returns those decisions, the complete archives it lists, which :func:`decide_full_archives`
        decides once the weeklies are budgeted, and every listed name in listing order.
        """
        latest = await self._latest_imported_snapshot(caselist)
        selections: list[ArchiveSelection] = []
        full: list[ArchiveListing] = []
        order: list[tuple[str, str]] = []
        for listing in await self._source.list_archives(caselist):
            order.append((caselist, listing.name))
            if listing.kind is ArchiveKind.FULL and listing.archive_date is not None:
                full.append(listing)
                continue
            selections.append(
                ArchiveSelection(
                    caselist=caselist,
                    name=listing.name,
                    kind=listing.kind,
                    archive_date=listing.archive_date,
                    decision=_decide_archive(listing, latest=latest, inbox_names=inbox_names),
                    listing=listing,
                )
            )
        return selections, full, order

    async def _latest_imported_snapshot(self, caselist: str) -> date | None:
        """The newest snapshot of the weekly series this machine holds a manifest for, or `None`.

        Read from the manifests rather than from the repository, because a manifest is what says a
        snapshot was imported *and* is what the publisher and `v1-e34-t03` read. One source of
        truth for "we already have this week".

        **The weekly series only.** A complete archive (`manifests/<slug>/full/<date>.jsonl`) is
        dated with the newest weekly, so counting it would mark every older weekly not yet imported
        `ALREADY_IMPORTED` and strand the back-catalogue (`v1-e34-t04` ac0). Its key is
        `manifests/<slug>/full/<date>.jsonl`, which `snapshot_of_manifest_key` names only when asked;
        this does not ask.

        **By the manifest's name, not its rows** (`v1-e34-t23`). The date is in the key. This used to
        read every row of every manifest, through `read_local_snapshots`, so a manifest with a line
        nobody can read stopped the run here, before any stage, although nothing here needed the
        line. The stage that does need it fails on it: the publish of that week, or the import of a
        week after it. Each manifest is still opened, through the reader that says a file this user
        may not open is :class:`~debate_core.application.errors.LocalStoreAccessDenied`: a manifest
        nobody can open is one whose week cannot be known to be held, and that still stops the run
        before anything is fetched (`v1-e34-t19`).
        """
        found: list[date] = []
        for info in await self._local.objects.list_objects(manifest_prefix(caselist)):
            named = snapshot_of_manifest_key(caselist, info.key, full_archives=False)
            held = _parsed_date(named) if named is not None else None
            if held is None:
                continue
            async with local_file(self._local.objects, self._local.object_path_for, info.key) as path:
                read_manifest_file(path)
            found.append(held)
        return max(found) if found else None

    async def _newest_full_archive(self, caselist: str) -> date | None:
        """The date of the newest complete archive of `caselist` this machine holds a manifest for.

        From the key names alone: `manifests/<slug>/full/<date>.jsonl`. What the rotation measures
        "last refreshed" by, so a refresh counts once it is imported, not once it is downloaded.
        """
        dates = [
            found
            for info in await self._local.objects.list_objects(manifest_prefix(caselist))
            if (named := snapshot_of_manifest_key(caselist, info.key, full_archives=True)) is not None
            and (found := full_archive_date(named)) is not None
        ]
        return max(dates, default=None)

    async def _select_openev(self, *, inbox_names: frozenset[str]) -> list[OpenEvSelection]:
        """Decide about every OpenEv camp file the API lists for the configured year.

        "Already imported" is decided against what the release manifest records, not against the
        name the sync would give the file (`v1-e34-t06` ac3): a camp file imported by hand through
        `caselist import-openev` is recorded under its own path. See :func:`_match_listed_openev`,
        which also says which listed files are revisions of an id no longer listed (`v1-e34-t08`). A
        file the manifest does not record is then judged against the suppression list before it is
        fetched or imported from the inbox (`v1-e34-t07`): see :meth:`_judge_unrecorded`. A revision
        is judged there too, so the removed-path hold is decided before the revision is fetched.
        """
        files = await self._source.list_openev(year=self._openev_year)
        listed_anywhere = frozenset(file.openev_id for file in files)
        placed: list[tuple[OpenEvFile, int, Event | None]] = []
        by_release: dict[tuple[int, Event], list[OpenEvFile]] = {}
        for file in files:
            event = _openev_event_of(file, self._openev_event)
            year = file.year or self._openev_year or self._clock().year
            placed.append((file, year, event))
            if event is not None:
                by_release.setdefault((year, event), []).append(file)
        recorded = {release: self._recorded_openev(*release) for release in by_release}
        matched = {
            release: _match_listed_openev(listed, recorded[release].paths, listed_anywhere=listed_anywhere)
            for release, listed in by_release.items()
        }
        remembered = self._deliveries.read()
        suppression = _SuppressionReadOnce(self._suppression)
        selections: list[OpenEvSelection] = []
        for file, year, event in placed:
            inbox_name = openev_inbox_name(file)
            note: str | None = None
            revision_of: int | None = None
            inbox_digest: str | None = None
            if event is None:
                decision = SelectionDecision.NO_EVENT_CONFIGURED
            elif file.openev_id in matched[(year, event)].held:
                decision = SelectionDecision.ALREADY_IMPORTED
            else:
                release = recorded[(year, event)]
                replaces = matched[(year, event)].revisions.get(file.openev_id, frozenset())
                in_inbox = inbox_name in inbox_names
                inbox_digest = _digest_of(self._inbox / inbox_name) if in_inbox else None
                if inbox_digest is not None and inbox_digest in release.download_digests:
                    # Imported already: a manifest row came from these very bytes (a camp release
                    # that is a zip records its members, not its own name).
                    decision = SelectionDecision.ALREADY_IMPORTED
                else:
                    judged, note = await self._judge_unrecorded(
                        file,
                        release,
                        remembered,
                        suppression,
                        in_inbox=(self._inbox / inbox_name, inbox_digest) if inbox_digest else None,
                        replaces=replaces,
                        camp_path=camp_path_disclosure(openev_release_name(year, event), inbox_name),
                    )
                    # Otherwise in the inbox, its import failed or never ran, and this run imports
                    # it (v1-e34-t06 ac1); or it is new, or a revision, and this run fetches it.
                    decision = judged or (
                        SelectionDecision.ALREADY_IN_INBOX if in_inbox else SelectionDecision.DOWNLOAD
                    )
                    if judged is None and replaces:
                        # Ids are AUTO_INCREMENT upstream: the highest is the version uploaded last.
                        revision_of = max(replaces)
                        logger.info(
                            "caselist sync: OpenEv file %d is a revision of %d, which is no longer listed",
                            file.openev_id,
                            revision_of,
                        )
            selections.append(
                OpenEvSelection(
                    openev_id=file.openev_id,
                    inbox_name=inbox_name,
                    year=year,
                    event=event,
                    decision=decision,
                    file=file,
                    note=note,
                    revision_of=revision_of,
                    download_sha256=inbox_digest,
                )
            )
        return selections

    async def _judge_unrecorded(
        self,
        file: OpenEvFile,
        release: _RecordedOpenEv,
        remembered: Mapping[int, OpenEvDelivery],
        suppression: _SuppressionReadOnce,
        *,
        in_inbox: tuple[Path, str] | None,
        replaces: frozenset[int] = frozenset(),
        camp_path: str | None = None,
    ) -> tuple[SelectionDecision | None, str | None]:
        """Whether a camp file the manifest does not record was removed, and so must not be fetched.

        Returns a decision, or `None` to fetch it (or import it from the inbox) as before, and a
        note for the operator. The suppression list decides; the delivery record, the inbox and the
        old rows of a revision only say which digests to ask it about (see "A camp file that was
        removed" in the module docstring):

        * A remembered id that delivered no member at all — a camp release of junk alone: it was
          imported, and holds nothing to import again or to remove, so `ALREADY_IMPORTED`
          (`v1-e30-t09` Follow-up 4, `v1-e34-t08`).
        * An id the record does not know, at the upstream path of a remembered id whose members are
          all suppressed, or a revision (`replaces`, the old ids whose rows are at its path) one of
          whose old rows' bytes are all suppressed: `SAME_PATH_AS_A_REMOVED_FILE`, a policy default
          (:meth:`_removed_path_hold`). The old rows are asked as well as the record because a
          removal made on another machine leaves this machine's rows in place, and the record may
          not know the old id. This is asked first, before a copy in the inbox is read, and decides
          for the copy too (`v1-e34-t14`): the copy can be there only because it was downloaded
          before this machine knew of the removal, and a held copy is left in the inbox untouched.
        * Every member this id delivered — by the record, or by its copy in the inbox — is
          suppressed: `SKIPPED_AS_REMOVED`. Suppressed is the whole file, or the file at the row
          path this id would be imported at (`camp_path`, `v1-e30-t14`), which a removal that
          withdrew that camp path stops.
        * Every member is recorded in the release manifest or suppressed — a camp release some of
          whose members were removed: `ALREADY_IMPORTED`.
        * A remembered id whose bytes are neither: fetched, with a note. The usual cause is an
          `unsuppress`, which is why it is fetched rather than skipped on the record's word.

        With a list that cannot be read, nothing here can tell removed from not: a remembered id or
        a re-upload is left for a later run — a re-upload whose copy is in the inbox as well, rather
        than imported on a guess — and any other file in the inbox goes on to an import that will
        meet the same unreadable list and fail with its own reason.
        """
        delivery = remembered.get(file.openev_id)
        from_record = delivery is not None
        if delivery is not None and not delivery.member_sha256:
            return SelectionDecision.ALREADY_IMPORTED, None
        if delivery is None:
            # Before the inbox copy is read (`v1-e34-t14`): a copy changes whether a download is
            # needed, never whether the file may be imported.
            held = await self._removed_path_hold(file, release, remembered, suppression, replaces=replaces)
            if held is not None:
                return held
            if in_inbox is not None:
                delivery = self._delivery_in_inbox(*in_inbox)
        if delivery is not None and delivery.member_sha256:
            members = delivery.member_sha256
            state = await suppression.state()
            if state is None:
                if members <= release.stored_digests:
                    return SelectionDecision.ALREADY_IMPORTED, None
                return (SelectionDecision.SUPPRESSION_LIST_UNREADABLE if from_record else None), None

            def stopped(one: str) -> bool:
                return state.suppresses(one, disclosure=camp_path)

            if all(stopped(one) for one in members):
                return SelectionDecision.SKIPPED_AS_REMOVED, None
            recorded = members & release.stored_digests
            if recorded and all(one in recorded or stopped(one) for one in members):
                return SelectionDecision.ALREADY_IMPORTED, None
            if not from_record:
                return None, None
            lifted = any(
                (latest := state.latest.get(one)) is not None
                and latest.action is SuppressionAction.UNSUPPRESS
                for one in members
            )
            note = (
                "fetched by this machine before; neither recorded in the release manifest nor "
                "suppressed now" + (", its suppression having been lifted" if lifted else "")
            )
            logger.warning("caselist sync: OpenEv file %d was %s; fetching it again", file.openev_id, note)
            return None, note
        return None, None

    async def _removed_path_hold(
        self,
        file: OpenEvFile,
        release: _RecordedOpenEv,
        remembered: Mapping[int, OpenEvDelivery],
        suppression: _SuppressionReadOnce,
        *,
        replaces: frozenset[int],
    ) -> tuple[SelectionDecision, str | None] | None:
        """The removed-path hold (`v1-e34-t07`) for an id the delivery record does not know, or `None`.

        Asks the list about every earlier id at `file`'s upstream path: what the delivery record
        remembers there, and for a revision the old rows' own bytes (`v1-e34-t08`). It is asked
        whether or not the inbox holds a copy of `file` (`v1-e34-t14`). With no earlier id it reads
        nothing; with one and a list that cannot be read, the file waits.
        """
        path = _path_digest(file.path)
        earlier = [
            one.member_sha256
            for openev_id, one in remembered.items()
            if openev_id != file.openev_id and one.path_sha256 == path and one.member_sha256
        ]
        earlier.extend(old for one in sorted(replaces) if (old := release.digests_named_by_id.get(one)))
        if not earlier:
            return None
        state = await suppression.state()
        if state is None:
            return SelectionDecision.SUPPRESSION_LIST_UNREADABLE, None
        if any(all(state.suppresses_source(member) for member in one) for one in earlier):
            note = "a new id at the upstream path of a camp file that was removed; the removal covers it"
            logger.warning("caselist sync: OpenEv file %d is %s", file.openev_id, note)
            return SelectionDecision.SAME_PATH_AS_A_REMOVED_FILE, note
        return None

    def _delivery_in_inbox(self, path: Path, digest: str) -> OpenEvDelivery | None:
        """What a download still in the inbox delivered, read from its bytes: a zip's members, or itself.

        `None` for a zip that cannot be read, which the import will then refuse with its reason.
        """
        if path.suffix.lower() != ".zip":
            return OpenEvDelivery(download_sha256=digest, path_sha256=None, member_sha256=frozenset({digest}))
        try:
            members = frozenset(
                entry.sha256 for entry in self._read_archive(path) if isinstance(entry, ArchiveMember)
            )
        except (DomainError, OSError):
            return None
        return OpenEvDelivery(download_sha256=digest, path_sha256=None, member_sha256=members)

    def _recorded_openev(self, year: int, event: Event) -> _RecordedOpenEv:
        """What the release's manifest already records, for the "already imported" checks.

        Every row with a classification is a stored member. A member the removal suppression list
        stops has no row at all (`v1-e30-t07`), and a removal takes the rows of the file it removes
        out, so a removed camp file is not recognised from here: it is judged against the list
        (:meth:`_judge_unrecorded`). A skipped member (macOS junk such as `__MACOSX/…/._<name>.docx`)
        has a row with no classification; it is not a camp file, and its name can read like one. Nor
        does its row say the download it came from was imported: a camp release whose every file
        was removed keeps its `.DS_Store` row, and that row alone must not make it "already
        imported".
        """
        return self._recorded_openev_at(openev_manifest_key(year, event))

    def _recorded_openev_at(self, key: str) -> _RecordedOpenEv:
        """:meth:`_recorded_openev` for the release manifest at `key`."""
        paths: set[str] = set()
        stored: set[str] = set()
        digests: set[str] = set()
        named: dict[int, set[str]] = {}
        for line in read_manifest_lines(self._manifest_path(key)):
            try:
                row: object = json.loads(line)
            except ValueError:
                continue
            if not isinstance(row, dict):
                continue
            fields = cast("dict[str, object]", row)
            if fields.get("classification") is None:
                continue
            path = fields.get("path")
            sha256 = fields.get("sha256")
            if isinstance(path, str):
                paths.add(path)
                openev_id = openev_id_of_inbox_name(_PATH_SEPARATORS.split(path)[-1])
                if openev_id is not None and isinstance(sha256, str):
                    named.setdefault(openev_id, set()).add(sha256)
            if fields.get("classification") in _STORED_CLASSIFICATION_NAMES and isinstance(sha256, str):
                stored.add(sha256)
            download = fields.get("archive_sha256")
            if isinstance(download, str):
                digests.add(download)
        return _RecordedOpenEv(
            paths=frozenset(paths),
            stored_digests=frozenset(stored),
            download_digests=frozenset(digests),
            digests_named_by_id={one: frozenset(found) for one, found in named.items()},
        )

    def _inbox_names(self) -> frozenset[str]:
        """The files already in the inbox, by name.

        `<inbox>/.partial/` is skipped: it holds downloads in progress, and a `.part` file is not
        an archive (`v1-e34-t01` review). Anything else that is not a regular file is skipped too.
        """
        if not self._inbox.is_dir():
            return frozenset()
        return frozenset(
            entry.name
            for entry in self._inbox.iterdir()
            if entry.is_file() and entry.name != INBOX_PARTIAL_DIRECTORY and not entry.name.startswith(".")
        )

    # --------------------------------------------------------------------------------------
    # A dry run
    # --------------------------------------------------------------------------------------

    def _plan_remaining_stages(self, plan: SyncPlan, tally: _RunTally) -> None:
        """Say what each remaining stage would do, and do none of it (ac2)."""
        fetch = len(plan.archives_to_download) + len(plan.openev_to_download)
        in_inbox = sum(
            1 for one in (*plan.archives, *plan.openev) if one.decision is SelectionDecision.ALREADY_IN_INBOX
        )
        tally.record(
            SyncStage.DOWNLOAD,
            StageOutcome.PLANNED,
            # The inbox by its role, never its path, which is under the home directory (`v1-e34-t16`).
            f"would download {fetch} file(s) into the inbox",
        )
        tally.record(
            SyncStage.IMPORT,
            StageOutcome.PLANNED,
            f"would import {fetch} downloaded file(s) and {in_inbox} already in the inbox, oldest first, "
            "and write their manifests",
        )
        tally.record(
            SyncStage.PUBLISH,
            StageOutcome.PLANNED if self._publisher is not None else StageOutcome.SKIPPED,
            "would publish the imported snapshots and their sources"
            if self._publisher is not None
            else _NO_BUCKET,
        )
        tally.record(
            SyncStage.PARSE,
            StageOutcome.PLANNED if self._parse is not None else StageOutcome.SKIPPED,
            (
                "would parse the sources the imported snapshots add and rebuild their caselists' aggregates"
                + (", and publish the parsed store" if self._publisher is not None else "")
            )
            if self._parse is not None
            else _PARSE_TURNED_OFF,
        )
        tally.record(
            SyncStage.SEARCH_INDEX,
            StageOutcome.PLANNED if self._search_index is not None else StageOutcome.SKIPPED,
            "would rebuild the search index if the parsed store changed since the newest one, and "
            "publish it if current.json is behind it"
            if self._search_index is not None
            else self._no_search_index,
        )
        tally.record(
            SyncStage.LANDSCAPE,
            StageOutcome.PLANNED if self._landscape is not None else StageOutcome.SKIPPED,
            "would report each caselist this run parses to the end, place what the landscape cache lacks "
            "with no model, and publish"
            if self._landscape is not None
            else self._no_landscape,
        )
        tally.record(
            SyncStage.REPORT,
            StageOutcome.PLANNED if self._status is not None else StageOutcome.SKIPPED,
            "would confirm the published snapshots against the bucket"
            if self._status is not None
            else _NO_BUCKET,
        )

    # --------------------------------------------------------------------------------------
    # A real run
    # --------------------------------------------------------------------------------------

    async def _execute(self, plan: SyncPlan, tally: _RunTally) -> None:
        await self._timed(SyncStage.DOWNLOAD, tally, lambda: self._download_stage(plan, tally))
        fallbacks = self._suppression_fallbacks()
        await self._timed(SyncStage.IMPORT, tally, lambda: self._import_stage(tally))
        self._note_local_copy_only(tally, SyncStage.IMPORT, since=fallbacks)
        await self._timed(SyncStage.PUBLISH, tally, lambda: self._publish_stage(tally))
        if self._after_publish is not None:
            with logged_step(
                SAVE_BUNDLE_STEP, tally.on_line, monotonic=self._seconds, memory=self._read_memory
            ):
                await self._after_publish()
        await self._timed(SyncStage.PARSE, tally, lambda: self._parse_stage(plan, tally))
        await self._timed(SyncStage.SEARCH_INDEX, tally, lambda: self._search_index_stage(plan, tally))
        await self._timed(SyncStage.LANDSCAPE, tally, lambda: self._landscape_stage(plan, tally))
        await self._timed(SyncStage.REPORT, tally, lambda: self._report_stage(tally))

    async def _timed[T](self, stage: SyncStage, tally: _RunTally, work: Callable[[], Awaitable[T]]) -> T:
        """Carry out one stage, recording when it started and ended and the memory high-water marks
        as it ended (`v1-e40-t31`), then read the volume (`v1-e40-t03`).

        By the run's clock, which gives the summary its own start and finish, so a stage's times
        always lie within the run's.

        The stage's start and end are told to the run's `on_line` as they happen (`v1-e40-t43`): the
        end line with the stage's seconds and memory figures as `stage_times` records them, its
        counts, and how the stage ended. A stage that raised (a SIGTERM's cancellation, an expired
        token) ends `step_failed`. A landscape stage with no landscape service installed says nothing.
        """
        told = stage is not SyncStage.LANDSCAPE or self._landscape is not None
        if told:
            tally.on_line(StepLine(StepEvent.STARTED, str(stage)))
        started = self._clock()
        raised = True
        try:
            done = await work()
            raised = False
            return done
        finally:
            timed = StageTime(
                stage=stage, started_at=started, finished_at=self._clock(), memory=self._read_memory()
            )
            tally.stage_times.append(timed)
            self._read_volume_after(stage, tally)
            if told:
                outcome = tally.outcome_of(stage)
                tally.on_line(
                    StepLine(
                        StepEvent.FAILED if raised else StepEvent.ENDED,
                        str(stage),
                        timed.duration_seconds,
                        _stage_counts(stage, tally),
                        timed.memory,
                        str(outcome) if outcome is not None else None,
                    )
                )

    def _seconds(self) -> float:
        """The run's clock in seconds, for the lines of the steps that are not stages (`v1-e40-t43`)."""
        return self._clock().timestamp()

    def _read_volume_after(self, stage: SyncStage, tally: _RunTally) -> None:
        """Keep the fullest reading of the data directory's volume, when the run reads it at all."""
        if self._volume_warning_percent is None:
            return
        try:
            reading = self._read_volume(self._state_dir)
        except OSError as error:
            # The error's class and no message: a message would quote the data directory's path.
            logger.warning(
                "Could not read the data volume after the %s stage (%s)", stage, type(error).__name__
            )
            return
        peak = tally.data_volume
        if peak is None or reading.used_bytes > peak.peak_used_bytes:
            tally.data_volume = DataVolumeUsage(
                total_bytes=reading.total_bytes,
                peak_used_bytes=reading.used_bytes,
                peak_after=stage,
                warning_percent=self._volume_warning_percent,
            )

    async def _download_stage(self, plan: SyncPlan, tally: _RunTally) -> None:
        """Fetch the selected archives oldest-first, then the OpenEv files.

        Oldest-first because the archive importer classifies each archive against the week before
        it, and a newer archive imported first would mark this week's files as removed. The daily
        limiter refusing an archive stops the fetching without failing the stage (`skip today`).
        Anything else that stops it fails the stage, which records that failure's error code: a
        5xx, a timeout or a burst rate limit that outlasted the client's retries arrives as the
        provider failure it is, and an expired token, a refused archive and a size ceiling as
        theirs (`v1-e34-t13`).
        """
        wanted = list(plan.archives_to_download)
        openev_wanted = list(plan.openev_to_download)
        if not wanted and not openev_wanted:
            deferred = sum(1 for one in plan.archives if one.deferred_by_cap)
            tally.record(
                SyncStage.DOWNLOAD,
                StageOutcome.SKIPPED,
                f"nothing fetched: {deferred} archive(s) deferred by the daily download cap"
                if deferred
                else "nothing new to download",
            )
            return

        deferred_from: int | None = None
        deferral: str | None = None
        failure: _StageFailure | None = None
        self._inbox.mkdir(parents=True, exist_ok=True)
        for index, selection in enumerate(wanted):
            listing = selection.listing
            if listing is None:  # pragma: no cover - a selection to download always carries one
                continue
            started = self._clock()
            if self._state_written is not None:
                # Bucket mode: the start is in the bucket's ledger before the download starts, so no
                # task that dies mid-download can lose it from the count of five a day (ADR-0020 (3)).
                self._ledger.record(started)
            try:
                downloaded = await self._source.download_archive(listing, self._inbox)
            except ProviderRateLimited as limited:
                if _is_daily_limiter(limited):
                    deferred_from = index
                    deferral = f"OpenCaselist's daily download limit was reached: {limited}"
                    break
                failure = self._failure(limited)
                break
            except DomainError as refused:
                failure = self._failure(refused, about=selection.name)
                break
            tally.downloaded_archives.append((selection, downloaded))
            # Recorded even when the bytes were `already_present`: the client streamed the whole
            # archive before it could tell, and the server counted the download.
            if self._state_written is None:
                self._ledger.record(started)

        if deferred_from is not None:
            tally.archives = _mark_deferred(tally.archives, wanted[deferred_from:])

        if failure is None and deferred_from is None:
            for openev_selection in openev_wanted:
                file = openev_selection.file
                if file is None:  # pragma: no cover - a selection to download always carries one
                    continue
                try:
                    downloaded = await self._source.download_openev(file, self._inbox)
                except ProviderRateLimited as limited:
                    # No deferral for a camp download, so the day's verdict fails the stage; under
                    # its own code, never the rate limit's, which a re-run may cure.
                    stopped = DailyDownloadLimitReached(limited) if _is_daily_limiter(limited) else limited
                    failure = self._camp_failure(openev_selection, stopped)
                    break
                except (DomainError, OSError) as refused:
                    failure = self._camp_failure(openev_selection, refused)
                    break
                tally.downloaded_openev.append((openev_selection, downloaded))
                tally.openev = tuple(
                    one.with_download(downloaded.sha256)
                    if one.openev_id == openev_selection.openev_id
                    else one
                    for one in tally.openev
                )

        fetched = len(tally.downloaded_archives) + len(tally.downloaded_openev)
        if failure is not None:
            tally.fail(SyncStage.DOWNLOAD, f"{fetched} fetched, then: {failure.sentence}", [failure])
            return
        tally.record(
            SyncStage.DOWNLOAD,
            StageOutcome.COMPLETED,
            f"{fetched} file(s) fetched" + (f"; {deferral}" if deferral else ""),
        )

    async def _import_stage(self, tally: _RunTally) -> None:
        """Import what is in the inbox and not yet in a manifest, archives before camp files.

        See "What is imported" in this module's docstring: the inbox rather than this run's
        downloads, oldest first per caselist, and a caselist stops at its first gap.
        """
        archive_queues = self._archive_import_queues(tally)
        openev_queue = self._openev_import_queue(tally)
        full_queue = self._full_archive_import_queue(tally)
        if not any(queue.ready for queue in archive_queues) and not openev_queue and not full_queue:
            waiting = sum(queue.waiting for queue in archive_queues)
            tally.record(
                SyncStage.IMPORT,
                StageOutcome.SKIPPED,
                f"nothing to import; {waiting} archive(s) in the inbox wait for an older week"
                if waiting
                else "nothing to import",
            )
            return
        failures: list[_StageFailure] = []
        held_back = 0
        for queue in archive_queues:
            for position, (selection, path) in enumerate(queue.ready):
                try:
                    await self._import_archive(
                        selection, self._downloaded(tally, selection.name, path), tally
                    )
                except (DomainError, OSError) as refused:
                    # One archive's failure is that archive's (`v1-e34-t19`): the caselist stops at
                    # this gap, and the other caselists, the camp files and the complete archive
                    # are still imported.
                    failures.append(self._failure(refused, about=selection.name))
                    held_back += len(queue.ready) - position - 1 + queue.waiting
                    break
            else:
                held_back += queue.waiting
        for openev_selection, path in openev_queue:
            try:
                await self._import_openev(
                    openev_selection, self._downloaded(tally, openev_selection.inbox_name, path), tally
                )
            except (DomainError, OSError) as refused:
                failures.append(self._camp_failure(openev_selection, refused))
        # Last: after this run's weeklies, so that its withdrawals are counted against them too.
        for full_selection, path in full_queue:
            try:
                await self._import_full_archive(
                    full_selection, self._downloaded(tally, full_selection.name, path), tally
                )
            except (DomainError, OSError) as refused:
                failures.append(self._failure(refused, about=full_selection.name))
        withdrawals = "".join(
            f"; {one.sentence()}"
            for one in (*tally.full_archive_imports, *tally.full_archive_recounts.values())
        )
        waiting = (
            f"; {held_back} archive(s) in the inbox held back for a later run, behind an older week"
            if held_back
            else ""
        )
        held = (
            f"; {sum(tally.held_by_request.values())} upload(s) refused at a path a removal holds ("
            + ", ".join(
                f"{request_id}: {count}" for request_id, count in sorted(tally.held_by_request.items())
            )
            + ")"
            if tally.held_by_request
            else ""
        )
        taken_out = held + (
            f"; {tally.held_copies_taken_out} archive(s) taken out of the inbox, which held only files "
            "removed or held at a removed path"
            if tally.held_copies_taken_out
            else ""
        )
        if failures:
            tally.fail(
                SyncStage.IMPORT,
                f"{len(tally.snapshots_imported)} imported{withdrawals}; {len(failures)} refused: "
                + "; ".join(one.sentence for one in failures)
                + taken_out
                + waiting,
                failures,
            )
            return
        tally.record(
            SyncStage.IMPORT,
            StageOutcome.COMPLETED,
            f"{len(tally.snapshots_imported)} snapshot(s) imported, {tally.blobs_stored} new file(s) stored"
            + withdrawals
            + taken_out
            + waiting,
        )

    def _archive_import_queues(self, tally: _RunTally) -> list[_ImportQueue]:
        """Per caselist, the weeklies to import in order, up to its first gap, and what waits behind it.

        The candidates are every weekly newer than the caselist's latest manifest, which is exactly
        the selections decided `DOWNLOAD`, `ALREADY_IN_INBOX` or deferred by the cap. One is ready
        when it is in the inbox: fetched by this run, or decided `ALREADY_IN_INBOX`. The first that
        is not — deferred, or its download failed — is a gap, and nothing newer is imported.
        """
        fetched = {selection.name for selection, _ in tally.downloaded_archives}
        by_caselist: dict[str, list[ArchiveSelection]] = {}
        for selection in tally.archives:
            # The weekly series only: a complete archive is its own queue, never a gap in this one.
            if selection.kind is not ArchiveKind.WEEKLY:
                continue
            if selection.decision in _NEWER_THAN_HELD and selection.archive_date is not None:
                by_caselist.setdefault(selection.caselist, []).append(selection)
        queues: list[_ImportQueue] = []
        for candidates in by_caselist.values():
            candidates.sort(key=lambda one: (one.archive_date or date.min, one.name))
            ready: list[tuple[ArchiveSelection, Path]] = []
            waiting = 0
            gap = False
            for selection in candidates:
                in_inbox = (
                    selection.name in fetched or selection.decision is SelectionDecision.ALREADY_IN_INBOX
                )
                if in_inbox and not gap:
                    ready.append((selection, self._inbox / selection.name))
                    continue
                gap = True
                waiting += 1 if in_inbox else 0
            queues.append(_ImportQueue(ready=tuple(ready), waiting=waiting))
        return queues

    def _full_archive_import_queue(self, tally: _RunTally) -> list[tuple[ArchiveSelection, Path]]:
        """The complete archives to import: fetched by this run, or in the inbox and not yet imported."""
        fetched = {selection.name for selection, _ in tally.downloaded_archives}
        return [
            (selection, self._inbox / selection.name)
            for selection in tally.archives
            if selection.kind is ArchiveKind.FULL
            and selection.archive_date is not None
            and (selection.name in fetched or selection.decision is SelectionDecision.ALREADY_IN_INBOX)
        ]

    async def _import_full_archive(
        self, selection: ArchiveSelection, downloaded: DownloadedFile, tally: _RunTally
    ) -> None:
        """Import one complete archive as its own snapshot, and count what it shows was withdrawn.

        See "The complete archive" in the module docstring. Its baseline and the earlier snapshots
        its withdrawals are counted against are read from this machine's manifests before its own
        is written; its manifest goes to `manifests/<slug>/full/<date>.jsonl`, never to the weekly
        key of the same date; and it is published as snapshot `full/<date>`.
        """
        event = self._event_for_caselist(selection.caselist)
        if event is None:
            raise UnknownSyncEvent(selection.caselist)
        if selection.archive_date is None:  # pragma: no cover - never selected without a date
            raise UndatedArchive(selection.name)
        previous, earlier = await snapshots_before_full_archive(
            self._local, selection.caselist, selection.archive_date
        )
        report = await self._archives.import_full_archive(
            _entries_of(self._read_full_archive, downloaded.path),
            caselist=selection.caselist,
            archive_date=selection.archive_date,
            event=event,
            archive_sha256=downloaded.sha256,
            previous=previous,
            earlier=earlier,
        )
        write_manifest(
            report, self._manifest_path(full_archive_manifest_key(selection.caselist, selection.archive_date))
        )
        self._count_archive(report, tally)
        tally.count_held(report.held_by_request)
        snapshot = full_archive_snapshot(selection.archive_date)
        tally.snapshots_imported.append(f"{report.caselist} {snapshot}")
        tally.publish_targets.append(PendingSnapshot(caselist=report.caselist, snapshot=snapshot))
        withdrawals = report.withdrawals
        assert withdrawals is not None  # import_full_archive always counts them
        tally.full_archive_imports.append(
            FullArchiveImport(
                caselist=report.caselist,
                snapshot=snapshot,
                byte_size=downloaded.byte_size,
                withdrawn=withdrawals.withdrawn,
                superseded=withdrawals.superseded,
                earlier_snapshots=withdrawals.earlier_snapshots,
            )
        )

    def _openev_import_queue(self, tally: _RunTally) -> list[tuple[OpenEvSelection, Path]]:
        """The camp files to import: fetched by this run, or already in the inbox and not recorded."""
        fetched = {selection.openev_id for selection, _ in tally.downloaded_openev}
        return [
            (selection, self._inbox / selection.inbox_name)
            for selection in sorted(tally.openev, key=lambda one: one.openev_id)
            if selection.openev_id in fetched or selection.decision is SelectionDecision.ALREADY_IN_INBOX
        ]

    def _downloaded(self, tally: _RunTally, name: str, path: Path) -> DownloadedFile:
        """What this run's download of `name` returned, or the same facts read off the inbox file."""
        for selection, downloaded in tally.downloaded_archives:
            if selection.name == name:
                return downloaded
        for openev_selection, downloaded in tally.downloaded_openev:
            if openev_selection.inbox_name == name:
                return downloaded
        return _inbox_file(path)

    async def _import_archive(
        self, selection: ArchiveSelection, downloaded: DownloadedFile, tally: _RunTally
    ) -> None:
        event = self._event_for_caselist(selection.caselist)
        if event is None:
            raise UnknownSyncEvent(selection.caselist)
        if selection.archive_date is None:  # pragma: no cover - never selected for download
            raise UndatedArchive(selection.name)
        report = await self._archives.import_archive(
            _entries_of(self._read_archive, downloaded.path),
            caselist=selection.caselist,
            snapshot=selection.archive_date,
            event=event,
            archive_sha256=downloaded.sha256,
            acquisition=Acquisition.API,
        )
        write_manifest(report, self._manifest_path(manifest_key(selection.caselist, selection.archive_date)))
        # Before the snapshot is counted as imported: a failure here is this archive's, so it is not
        # published, its inbox copy is kept, and importing it again measures them all again.
        remeasured = await self._later_manifests.after_weekly_import(report)
        self._take_out_if_removed_or_held_alone(report, downloaded, tally)
        self._count_archive(report, tally)
        tally.count_held(report.held_by_request)
        tally.snapshots_imported.append(f"{report.caselist} {report.snapshot.isoformat()}")
        tally.publish_targets.append(
            PendingSnapshot(caselist=report.caselist, snapshot=report.snapshot.isoformat())
        )
        for snapshot in remeasured.rewritten:
            rewritten = PendingSnapshot(caselist=report.caselist, snapshot=snapshot)
            if rewritten not in tally.publish_targets:
                tally.publish_targets.append(rewritten)
        if remeasured.complete_archive is not None:
            recount = remeasured.complete_archive
            tally.full_archive_recounts[(recount.caselist, recount.snapshot)] = recount

    async def _import_openev(
        self, selection: OpenEvSelection, downloaded: DownloadedFile, tally: _RunTally
    ) -> None:
        if selection.event is None:  # pragma: no cover - never selected for download
            raise UnknownSyncEvent("openev")
        key = openev_manifest_key(selection.year, selection.event)
        path = self._manifest_path(key)
        path_sha256 = _path_digest(selection.file.path) if selection.file is not None else None
        report = await self._openev_importer.import_release(
            self._openev_entries(downloaded),
            year=selection.year,
            event=selection.event,
            imported_on=self._clock().date(),
            archive_sha256=downloaded.sha256,
            recorded_manifest=read_manifest_lines(path),
            # Every row of it carries which upstream file it was (v1-e30-t14): digests and an id, and
            # OpenEv's own camp word from the listing when it is one address word (v1-e30-t31).
            upstream=OpenEvUpstream(
                openev_id=selection.openev_id,
                path_sha256=path_sha256,
                camp=selection.file.camp if selection.file is not None else None,
            ),
        )
        write_manifest_lines(report.manifest_lines, path)
        # Which bytes this id delivered, so that a later run can ask the suppression list about
        # them before fetching it again. Refused members are included: they are what it delivered.
        self._deliveries.record(
            selection.openev_id,
            OpenEvDelivery(
                download_sha256=downloaded.sha256,
                path_sha256=path_sha256,
                member_sha256=frozenset(
                    entry.sha256
                    for entry in report.entries
                    if entry.sha256 is not None and entry.classification is not None
                ),
            ),
        )
        self._count_openev(report, tally)
        label = f"{OPENEV_PUBLISH_TARGET} {report.release}"
        if label not in tally.snapshots_imported:
            tally.snapshots_imported.append(label)
        target = PendingSnapshot(caselist=OPENEV_PUBLISH_TARGET, snapshot=report.release)
        if target not in tally.publish_targets:
            tally.publish_targets.append(target)

    def _openev_entries(self, downloaded: DownloadedFile) -> Iterable[ArchiveEntry]:
        """The members of one OpenEv download: a zip's, or the single file it is.

        OpenEv publishes both — a camp's whole release as a `.zip`, and individual documents. A
        single document becomes one member named as it sits in the inbox, which is the name the
        camp-metadata parser already knows to take the `openev-<id>-` prefix off
        (`debate_core.application.caselist.camp_metadata`).

        A download the operating system will not let be read, when it is opened or part-way
        through, is :class:`~debate_core.application.errors.UnreadableArchive`, as a weekly is
        (:func:`_entries_of`). Until `v1-e34-t23` the `OSError` reached the import stage as itself
        and was recorded as an error nobody modelled.
        """
        if downloaded.path.suffix.lower() == ".zip":
            return _entries_of(self._read_archive, downloaded.path)
        try:
            data = downloaded.path.read_bytes()
        except OSError as unreadable:
            raise _unreadable_in_the_inbox(downloaded.path, unreadable) from unreadable
        return [
            ArchiveMember(
                path=downloaded.path.name,
                sha256=downloaded.sha256,
                byte_size=downloaded.byte_size,
                data=data,
            )
        ]

    async def _publish_stage(self, tally: _RunTally) -> None:
        """Publish what was imported, plus everything an earlier run left owed.

        An expired AWS session is not a failure of the run: the stage is `PENDING`, and the next
        run — or `caselist pull --publish-pending` — completes it. Everything already captured is
        on this machine either way.

        A store that refused, or did not answer, is a failure of the stage and nothing else
        (`v1-e34-t13`): it records the store's error code, and for a refusal the fix that applies,
        which is never a login. It would be true of every snapshot still to go, so the stage stops
        there. A profile the AWS config does not define fails the stage the same way, with
        `STORE_PROFILE_NOT_CONFIGURED`, and is not pending (`v1-e29-t07`).

        Anything else the publisher raises for one snapshot, a manifest it cannot read when it
        plans for one, is that snapshot's failure under the error's own code, and the stage goes on
        to the next (`v1-e34-t19`). A stage that ends pending keeps the codes of what ended
        incomplete before the session expired as its earlier findings, and no error code.

        **However it ends, the pending-work file then holds what :func:`snapshots_still_owed`
        says** (`v1-e34-t18`): every snapshot owed before or imported by this run that the bucket
        did not confirm complete, so the run after the login, the fix or the outage publishes them
        without importing anything again. The same is written before the first upload, with nothing
        yet confirmed, for the run that is killed and never reaches an ending. See "What the
        pending-work file holds" in the module docstring, which also says why a snapshot with no
        manifest here is reported and not owed, and what happens when the file cannot be read.
        """
        unreadable: _StageFailure | None = None
        try:
            previously_owed = self._pending.read()
        except PendingWorkUnreadable as cannot_read:
            previously_owed = ()
            unreadable = self._failure(cannot_read)
        targets = list(dict.fromkeys((*tally.publish_targets, *previously_owed)))
        if unreadable is not None and (not targets or self._publisher is None):
            tally.fail(SyncStage.PUBLISH, unreadable.sentence, [unreadable])
            return
        if not targets:
            tally.record(SyncStage.PUBLISH, StageOutcome.SKIPPED, "nothing new to publish")
            return
        if self._publisher is None:
            tally.record(SyncStage.PUBLISH, StageOutcome.SKIPPED, _NO_BUCKET)
            return

        without_local_manifest: list[PendingSnapshot] = []

        def record_what_is_owed() -> tuple[PendingSnapshot, ...]:
            """The one place the stage decides what is owed, and the one place it writes it down."""
            owed = snapshots_still_owed(
                previously_owed,
                targets,
                confirmed=tally.published,
                without_local_manifest=without_local_manifest,
            )
            tally.pending_publish = list(owed)
            if unreadable is None:
                self._pending.write(owed)
            return owed

        # Owed before it is attempted: a run killed part-way never reaches the line that follows
        # the loop, and what it imported would otherwise be written down nowhere.
        record_what_is_owed()
        sources = manifests = 0
        incomplete: list[_StageFailure] = []
        stopped: _StageFailure | None = None
        expired: StoreCredentialsExpired | None = None
        left = 0
        for index, target in enumerate(targets):
            named = f"{target.caselist} {target.snapshot}"
            try:
                plan = await self._publisher.plan(target.caselist, target.snapshot)
                report = await self._publisher.execute(plan)
            except StoreCredentialsExpired as no_session:
                expired = no_session
                break
            except (StoreAccessDenied, StoreProfileNotConfigured, StoreUnavailable) as refused:
                stopped = self._failure(refused)
                left = len(targets) - index
                break
            except NothingToPublish as nothing:
                incomplete.append(
                    _StageFailure(f"{named}: no local manifest", (reported_error_code(nothing),))
                )
                without_local_manifest.append(target)
                continue
            except (DomainError, OSError) as failed:
                # Anything else the publisher raises instead of reporting (`v1-e34-t19`): a local
                # manifest with a line nobody can read, when it plans, for one. It is this
                # snapshot's failure, under its own code. The snapshot is not confirmed, so it
                # stays owed, and the ones after it are still published.
                incomplete.append(self._failure(failed, about=named))
                continue
            # A manifest is an object it uploads too (`v1-e34-t28`): a republish of a manifest alone
            # used to say `0 object(s) uploaded`.
            sources += report.count(SourceResult.UPLOADED)
            manifests += sum(one.manifest is ManifestOutcome.UPLOADED for one in report.snapshots)
            if report.succeeded:
                tally.published.append(target)
                continue
            incomplete.append(
                _StageFailure(f"{named}: " + ", ".join(report.failed_sha256), report.failure_codes)
            )
        published = sources + manifests
        tally.objects_published, tally.manifests_published = published, manifests
        # A parse owed for each snapshot confirmed, before the pending-work file lets it go
        # (`v1-e40-t08`): a run killed between the two writes owes the parse, never neither.
        self._owe_parses(tally.published)
        owed = record_what_is_owed()

        reason = f"{published} object(s) published"
        if incomplete:
            reason += "; incomplete: " + "; ".join(one.sentence for one in incomplete)
        if unreadable is not None:
            # Not pending even when the session had expired: pending means written down for a
            # later run, and nothing could be. The reason names what is owed and is in no file.
            if expired is not None:
                reason += f"; nothing more was attempted: {expired}"
            if stopped is not None:
                reason += f"; {left} snapshot(s) not attempted: {stopped.sentence}"
            if owed:
                reason += "; not recorded as owed: " + ", ".join(
                    f"{one.caselist} {one.snapshot}" for one in owed
                )
            failures = [*incomplete, *([stopped] if stopped is not None else []), unreadable]
            tally.fail(SyncStage.PUBLISH, f"{reason}; {unreadable.sentence}", failures)
            return
        if expired is not None:
            # Pending, with no failure code for the exit, as ever. What ended incomplete before the
            # session expired is kept beside it: the login will not publish that (`v1-e34-t19`).
            tally.pend(
                SyncStage.PUBLISH,
                f"{reason}{'; ' if incomplete else ', '}{len(owed)} snapshot(s) left for a later run: "
                f"{expired}",
                found_first=incomplete,
            )
            return
        if incomplete or stopped is not None:
            failures = list(incomplete)
            if stopped is not None:
                reason += f"; {left} snapshot(s) left for a later run: {stopped.sentence}"
                failures.append(stopped)
            tally.fail(SyncStage.PUBLISH, reason, failures)
            return
        tally.record(
            SyncStage.PUBLISH,
            StageOutcome.COMPLETED,
            f"{published} object(s) uploaded across {len(targets)} snapshot(s): {sources} source(s) and "
            f"{manifests} manifest(s)",
        )

    def _owe_parses(self, confirmed: Sequence[PendingSnapshot]) -> None:
        """A parse owed for each snapshot the bucket confirmed, where a parse stage parses (`v1-e40-t08`).

        A complete archive owes none, as it names no caselist to parse (:func:`caselists_to_parse`).
        A parse-owed file that cannot be read is left as it is: the parse stage reads it again and
        is the one that fails on it.
        """
        if self._parse is None:
            return
        owed = [one for one in confirmed if full_archive_date(one.snapshot) is None]
        if not owed:
            return
        with contextlib.suppress(ParseOwedUnreadable):
            self._parse_owed.owe(snapshots=owed)

    async def _full_parses_owed(
        self, plan: SyncPlan, failures: list[_StageFailure], *, parsed_anyway: Collection[str]
    ) -> tuple[FullParseOwed, ...]:
        """Each caselist the run follows, `openev` included, whose parsed store has no directory of
        the running parser version (`v1-e40-t08`). A check that raised is that caselist's failure.

        `parsed_anyway` is not asked: what the run imported into or owes already is parsed, in full if
        its directory holds nothing, and its entries keep it owed until its store is published.
        """
        if self._full_parse_owed is None:
            return ()
        found: list[FullParseOwed] = []
        for store in search_index_stores(plan.caselists):
            if store in parsed_anyway:
                continue
            try:
                version = await self._full_parse_owed(store)
            except Exception as failed:
                failures.append(self._failure(failed, about=store))
                continue
            if version is not None:
                found.append(FullParseOwed(caselist=store, parser_version=version))
        return tuple(found)

    async def _parse_stage(self, plan: SyncPlan, tally: _RunTally) -> None:
        """Parse what this run imported and what earlier runs owe, and publish the parsed store.

        See "The parse stage" in this module's docstring. Nothing here can undo or withhold what the
        stages before it did (`v1-e34-t17`): they are finished and written down, this stage writes
        nothing to the pending-work file, and whatever the pipeline raises is caught, a bug
        included, and recorded as a failure of this stage. One caselist's failure does not stop the
        others from being parsed.

        **What is owed comes first** (`v1-e40-t08`): the caselists the parse-owed file names that
        this run follows, in the order owed, then each the run finds with no directory of the
        running parser version, then those it imported into. An entry is cleared when its
        caselist's parsed store is published complete, and at no other point of the stage.
        """
        if self._parse is None:
            tally.record(SyncStage.PARSE, StageOutcome.SKIPPED, _PARSE_TURNED_OFF)
            return
        publishing = self._publisher is not None
        failures: list[_StageFailure] = []
        unreadable = False
        try:
            parses_owed = self._parse_owed.read()
        except ParseOwedUnreadable as cannot_read:
            parses_owed, unreadable = ParsesOwed(), True
            failures.append(self._failure(cannot_read))
        followed = search_index_stores(plan.caselists)
        imported = caselists_to_parse(tally.publish_targets)
        bumped = await self._full_parses_owed(
            plan, failures, parsed_anyway={*imported, *parses_owed.caselists}
        )
        if bumped and publishing and not unreadable:
            # Before the parse starts, so that a run stopped part-way leaves the rest owed.
            try:
                self._parse_owed.owe(full_parses=bumped)
            except (DomainError, OSError) as unrecorded:
                failures.append(self._failure(unrecorded))
        owed_followed = tuple(one for one in parses_owed.caselists if one in followed)
        caselists = tuple(dict.fromkeys((*owed_followed, *(one.caselist for one in bumped), *imported)))
        not_followed = tuple(one for one in parses_owed.caselists if one not in followed)
        if not caselists:
            reason = _ONLY_COMPLETE_ARCHIVES if tally.publish_targets else "nothing new was imported"
            if not_followed:
                reason += f"; {_left_owed(not_followed)}"
            if failures:
                tally.fail(
                    SyncStage.PARSE, f"{reason}; " + "; ".join(one.sentence for one in failures), failures
                )
            else:
                tally.record(SyncStage.PARSE, StageOutcome.SKIPPED, reason)
            return
        # Why no login is to be had, once that is known: nothing more is sent to the bucket then.
        no_session = (
            "the publish stage found no AWS session"
            if tally.outcome_of(SyncStage.PUBLISH) is StageOutcome.PENDING
            else None
        )
        stopped: _StageFailure | None = None
        not_published: list[str] = []
        # What finishes each of them, decided from what the stage saw of that caselist (`v1-e34-t31`):
        # `--publish-only` only for a rebuild that read every copy of the list, in a working copy
        # that is still there after the run. Everything else rebuilds first.
        owed: list[ParsedStoreOwed] = []
        parsed_caselists: list[ParsedCaselist] = []
        uploaded = 0
        before_the_stage = self._suppression_fallbacks()

        def unpublished(caselist: str, *, rebuilt_from_every_copy: bool) -> None:
            not_published.append(caselist)
            publish_only = rebuilt_from_every_copy and self._working_copy_outlives_the_run
            owed.append(ParsedStoreOwed(caselist=caselist, publish_only=publish_only))

        tally.parse_taken_up.extend(caselists)
        for number, caselist in enumerate(caselists):
            fallbacks = self._suppression_fallbacks()
            # Counts only, never the caselist's name (`v1-e40-t43`).
            progress = ParseProgress(
                tally.on_line,
                monotonic=self._seconds,
                memory=self._read_memory,
                interval=PARSE_PROGRESS_INTERVAL_SECONDS,
                also={"caselists_done": number, "caselists_left": len(caselists) - number},
            )
            try:
                parsed = await self._parse.parse_new_sources(caselist, progress=progress)
            except Exception as failed:
                failures.append(self._failure(failed, about=caselist))
                if publishing:
                    unpublished(caselist, rebuilt_from_every_copy=False)
                continue
            every_copy = self._suppression_fallbacks() == fallbacks
            parsed_caselists.append(parsed)
            if not parsed.failure_rate_exceeded:
                tally.parse_completed.append(caselist)
            if parsed.failure_rate_exceeded:
                failures.append(
                    _StageFailure(
                        f"{caselist}: {parsed.failed} of the {parsed.tried} source(s) tried failed, "
                        "over the failure-rate threshold",
                        (PARSE_FAILURE_RATE_EXCEEDED,),
                        _CLOUD_FAILURE_RATE_FIX if self._bucket_mode else _FAILURE_RATE_FIX,
                    )
                )
            if not publishing:
                continue
            if not every_copy:
                # These aggregates were rebuilt from the run's own copy of the list alone. They
                # stay in its working copy until a run that read every copy rebuilds them.
                no_session = no_session or "the suppression list's bucket copy needed an AWS login"
            if no_session is not None or stopped is not None:
                unpublished(caselist, rebuilt_from_every_copy=every_copy)
                continue
            try:
                published = await self._parse.publish(caselist, parsed.version)
            except StoreCredentialsExpired as expired:
                no_session = str(expired)
                unpublished(caselist, rebuilt_from_every_copy=every_copy)
                continue
            except (StoreAccessDenied, StoreProfileNotConfigured, StoreUnavailable) as refused:
                # True of every caselist still to publish, so none of them is tried.
                stopped = self._failure(refused)
                unpublished(caselist, rebuilt_from_every_copy=every_copy)
                continue
            except Exception as failed:
                failures.append(self._failure(failed, about=caselist))
                unpublished(caselist, rebuilt_from_every_copy=every_copy)
                continue
            uploaded += published.uploaded
            if published.failure_codes:
                failures.append(
                    _StageFailure(
                        f"{caselist}: {len(published.failure_codes)} object(s) of the parsed store not "
                        "confirmed in the bucket",
                        tuple(dict.fromkeys(published.failure_codes)),
                    )
                )
                unpublished(caselist, rebuilt_from_every_copy=every_copy)
            elif not unreadable:
                # Published complete: the one point at which what it owed is cleared (`v1-e40-t08`).
                try:
                    self._parse_owed.clear_caselist(caselist)
                except (DomainError, OSError) as uncleared:
                    failures.append(self._failure(uncleared, about=caselist))

        tally.parse = ParseStageCounts(
            caselists=len(parsed_caselists),
            full_parses=sum(one.full_parse for one in parsed_caselists),
            attempted=sum(one.attempted for one in parsed_caselists),
            skipped=sum(one.skipped for one in parsed_caselists),
            unsupported=sum(one.unsupported for one in parsed_caselists),
            failed=sum(one.failed for one in parsed_caselists),
            cards=sum(one.cards for one in parsed_caselists),
            uploaded=uploaded,
            not_published=len(not_published),
        )
        tally.parsed_stores_owed = tuple(owed)
        reason = _parse_stage_sentence(tally.parse, publishing=publishing)
        reason += _what_was_owed(owed_followed, bumped, imported=imported, not_followed=not_followed)
        named = ", ".join(not_published)
        if stopped is not None:
            failures.append(stopped)
        if failures:
            reason += "; " + "; ".join(one.sentence for one in failures)
            if not_published:
                reason += f"; the parsed store of {named} is not published"
                reason += f" ({no_session})" if no_session is not None else ""
            tally.fail(
                SyncStage.PARSE,
                reason,
                failures,
                fix=_unpublished_parsed_store_fix(owed, bucket_mode=self._bucket_mode) if owed else None,
            )
        elif not_published:
            tally.record(
                SyncStage.PARSE,
                StageOutcome.PENDING,
                f"{reason}; the parsed store of {named} is not published, for want of an AWS login "
                f"({no_session}): {_unpublished_parsed_store_fix(owed, bucket_mode=self._bucket_mode)}",
            )
        else:
            tally.record(SyncStage.PARSE, StageOutcome.COMPLETED, reason)
        self._note_local_copy_only(tally, SyncStage.PARSE, since=before_the_stage)

    async def _search_index_stage(self, plan: SyncPlan, tally: _RunTally) -> None:
        """Keep the search pilot's index current: rebuild it when the store changed, publish it when behind.

        See "The search index stage" in this module's docstring. Every decision is the stage's
        (:class:`~debate_core.application.search_index_refresh.SearchIndexRefresh`); this records
        it. Nothing here can touch what an earlier stage did, and a bug in the stage is caught and
        recorded as its failure.
        """
        if self._search_index is None:
            tally.record(SyncStage.SEARCH_INDEX, StageOutcome.SKIPPED, self._no_search_index)
            return
        if tally.outcome_of(SyncStage.PARSE) is StageOutcome.FAILED:
            tally.record(SyncStage.SEARCH_INDEX, StageOutcome.SKIPPED, _PARSE_FAILED_SO_NO_INDEX)
            return
        no_session = next(
            (
                f"the {stage} stage found no AWS session"
                for stage in (SyncStage.PUBLISH, SyncStage.PARSE)
                if tally.outcome_of(stage) is StageOutcome.PENDING
            ),
            None,
        )
        stores = search_index_stores(plan.caselists)
        try:
            report = await self._search_index.refresh(stores, no_session=no_session)
        except Exception as failed:
            failure = self._failure(failed)
            tally.fail(SyncStage.SEARCH_INDEX, failure.sentence, [failure])
            return
        tally.search_index = report.counts
        if report.local_copy_only is not None and tally.suppression_list_local_copy_only is None:
            tally.suppression_list_local_copy_only = report.local_copy_only
        if report.failure is not None:
            failure = self._failure(report.failure)
            tally.fail(
                SyncStage.SEARCH_INDEX, f"{report.reason}; {failure.sentence}", [failure], fix=report.hint
            )
            return
        tally.record(SyncStage.SEARCH_INDEX, report.outcome, report.reason)

    async def _landscape_stage(self, plan: SyncPlan, tally: _RunTally) -> None:
        """Report each caselist this run parsed to the end, and say why of every other (`v1-e40-t19`).

        A caselist the parse stage did not take up had nothing new; one it took up and did not finish
        is skipped too, since its report would count a half-parsed week. The stage itself skips, with
        its own reason, a caselist on no topic or one with no taxonomy yet. A caselist's failure is the
        stage's, reported with that caselist's code, and never the run's: the run-state bundle was saved
        after the publish, before this stage began.
        """
        if self._landscape is None:
            tally.record(SyncStage.LANDSCAPE, StageOutcome.SKIPPED, self._no_landscape)
            return
        waiting: list[LandscapeCaselistReport] = []
        ready: list[str] = []
        for caselist in plan.caselists:
            if caselist in tally.parse_completed:
                ready.append(caselist)
                continue
            if self._parse is None:
                reason = f"{caselist}: the parse stage is turned off, so this run parsed nothing to report"
            elif caselist in tally.parse_taken_up:
                reason = f"{caselist}'s parse did not finish in this run"
            else:
                reason = f"nothing new was imported for {caselist}"
            waiting.append(
                LandscapeCaselistReport(
                    caselist=caselist, outcome=LandscapeCaselistOutcome.SKIPPED, reason=reason
                )
            )
        reported: tuple[LandscapeCaselistReport, ...] = ()
        if ready:
            try:
                result = await self._landscape.regenerate(caselists=ready)
            except (DomainError, OSError) as failed:
                failure = self._failure(failed)
                tally.fail(SyncStage.LANDSCAPE, failure.sentence, [failure])
                return
            reported = result.caselists
            tally.reports_written = result.reports_written
        order = {caselist: number for number, caselist in enumerate(plan.caselists)}
        reports = tuple(sorted((*waiting, *reported), key=lambda one: order.get(one.caselist, len(order))))
        tally.landscape = reports
        reasons = "; ".join(one.reason for one in reports) or (
            f"{tally.reports_written} report(s) written" if tally.reports_written else "no caselist to report"
        )
        failures = [
            self._failure(one.failure, about=one.caselist)
            for one in reports
            if one.outcome is LandscapeCaselistOutcome.FAILED and one.failure is not None
        ]
        if any(one.outcome is LandscapeCaselistOutcome.FAILED for one in reports):
            tally.fail(
                SyncStage.LANDSCAPE,
                "; ".join([reasons, *(one.sentence for one in failures)]),
                failures or [_StageFailure(reasons, (LANDSCAPE_REPORT_NOT_PUBLISHED,), _LANDSCAPE_FIX)],
                fix=_LANDSCAPE_FIX,
            )
        elif tally.reports_written or any(
            one.outcome is not LandscapeCaselistOutcome.SKIPPED for one in reports
        ):
            tally.record(SyncStage.LANDSCAPE, StageOutcome.COMPLETED, reasons)
        else:
            tally.record(SyncStage.LANDSCAPE, StageOutcome.SKIPPED, reasons)

    async def _report_stage(self, tally: _RunTally) -> None:
        """Confirm in the bucket what this run says it published.

        The one stage after publish that still needs an AWS session, so it pends with publish
        rather than claiming a confirmation nobody made. It pends for that and nothing else
        (`v1-e34-t13`): after a publish that failed it confirms what did publish, and a bucket that
        refuses the comparison fails this stage, with the fix that applies.

        A snapshot it finds with a manifest mismatch and nothing else is owed again, however the
        stage ends, unless it was owed again for that already (:meth:`_owe_drifted_manifests_again`,
        `v1-e34-t26`).

        **What it compares**: what this run published, and then what the newest run's check was
        cut short before comparing (:attr:`_RunTally.comparisons_owed`, which every pull and
        `--publish-pending` is handed). **When the session expires** first, what it had not compared
        yet is :attr:`StageRecord.not_compared`, and the run's details keep it for the next pull or
        `--publish-pending` (`v1-e34-t28`). A snapshot it did compare is not in it, whatever the
        comparison found: that finding is the stage's drift and earlier findings, as before.
        """
        if self._status is None:
            tally.record(SyncStage.REPORT, StageOutcome.SKIPPED, _NO_BUCKET)
            return
        to_compare = list(dict.fromkeys((*tally.published, *tally.comparisons_owed)))
        if tally.outcome_of(SyncStage.PUBLISH) is StageOutcome.PENDING:
            tally.pend(SyncStage.REPORT, "the publish it would confirm is pending", not_compared=to_compare)
            return
        if not to_compare:
            tally.record(
                SyncStage.REPORT,
                StageOutcome.SKIPPED,
                "the publish did not complete, so nothing was published to confirm"
                if tally.outcome_of(SyncStage.PUBLISH) is StageOutcome.FAILED
                else "nothing new was published",
            )
            return
        confirmed = 0
        drifted: list[_StageFailure] = []
        found: list[SnapshotDrift] = []
        # Snapshot by snapshot, and only the ones this run published or a cut-short check owed. A
        # caselist-wide check would report an older snapshot somebody imported by hand and never
        # published as drift of this run, which it is not: completing that one is `caselist publish`'s.
        for index, target in enumerate(to_compare):
            named = f"{target.caselist} {target.snapshot}"
            try:
                report = await self._status.status(target.caselist, target.snapshot)
            except StoreCredentialsExpired as expired:
                # What was found before the expiry is kept (`v1-e34-t23`), and what was not reached
                # is named, for the next pull or `--publish-pending` to compare (`v1-e34-t28`).
                not_compared = to_compare[index:]
                if not drifted:
                    tally.pend(SyncStage.REPORT, str(expired), not_compared=not_compared)
                    return
                tally.pend(
                    SyncStage.REPORT,
                    f"{confirmed} snapshot(s) confirmed; not in sync before the session expired: "
                    + ", ".join(one.sentence for one in drifted)
                    + self._owe_drifted_manifests_again(tally, found)
                    + f"; {expired}",
                    found_first=drifted,
                    drift=found,
                    not_compared=not_compared,
                )
                return
            except StoreAccessDenied as refused:
                # True of every snapshot still to compare, and not a login: the stage fails here.
                failure = self._failure(refused, about=named)
                tally.fail(
                    SyncStage.REPORT,
                    f"{confirmed} snapshot(s) confirmed; the comparison was refused: {failure.sentence}"
                    + self._owe_drifted_manifests_again(tally, found),
                    [*drifted, failure],
                    drift=found,
                )
                return
            except (NoCaselistEvidence, DomainError) as failed:
                drifted.append(self._failure(failed, about=named))
                continue
            in_sync = [snapshot for snapshot in report.snapshots if snapshot.in_sync]
            confirmed += len(in_sync)
            tally.confirmed.update(PendingSnapshot(one.caselist, one.snapshot) for one in in_sync)
            for one in report.drifted:
                drift = SnapshotDrift.of(one)
                found.append(drift)
                drifted.append(_StageFailure(drift.sentence, (CASELIST_DRIFT,)))
        if drifted:
            tally.fail(
                SyncStage.REPORT,
                f"{confirmed} snapshot(s) confirmed; not in sync: "
                + ", ".join(one.sentence for one in drifted)
                + self._owe_drifted_manifests_again(tally, found),
                drifted,
                drift=found,
            )
            return
        tally.record(
            SyncStage.REPORT, StageOutcome.COMPLETED, f"{confirmed} snapshot(s) confirmed in the bucket"
        )

    def _owe_drifted_manifests_again(self, tally: _RunTally, found: Sequence[SnapshotDrift]) -> str:
        """Owe again each snapshot in `found` whose manifest alone drifted, once; say so for the reason.

        The PM's ruling of 2026-10-16, amending `v1-e34-t18`'s rule (see "What the pending-work file
        holds" in the module docstring). This machine's manifest is the record and the bucket's copy
        follows it, so a manifest mismatch with nothing else beside it goes back into the
        pending-work file, behind what is there, and the next run publishes it again. Any other
        drift, a source with other bytes or something missing, alone or beside it, is a person's.

        Never a third time: a snapshot an earlier run owed again for this, and every run since still
        owed (:attr:`_RunTally.owed_for_drift`), was published again and confirmed, and drifted
        again. Owing it again would loop silently, so the reason says a person should look. A file
        that cannot be read is not written over (:class:`PendingWorkUnreadable`), and the reason
        says what it could not record.

        :attr:`_RunTally.pending_publish` becomes what the file then holds, so the run's record lists
        what is owed again, and the notification can tell it from what is not.
        """
        drifted = [
            PendingSnapshot(one.caselist, one.snapshot) for one in found if one.kinds == (DriftKind.MANIFEST,)
        ]
        again = [one for one in drifted if one in tally.owed_for_drift]
        owe = [one for one in drifted if one not in tally.owed_for_drift]
        said = ""
        if owe:
            try:
                owed_before = self._pending.read()
            except PendingWorkUnreadable:
                said += (
                    "; not recorded as owed, because the pending-work file could not be read: "
                    + _snapshots_named(owe)
                )
            else:
                owed = tuple(dict.fromkeys((*owed_before, *owe)))
                self._pending.write(owed)
                tally.pending_publish = list(owed)
                said += "; owed again, for the next run to publish: " + _snapshots_named(owe)
        if again:
            said += (
                "; drifted again after it was owed again and published, so not owed a third time; "
                "a person should look: " + _snapshots_named(again)
            )
        return said

    async def _retention_stage(self, tally: _RunTally, *, plan: SyncPlan, dry_run: bool) -> None:
        """Remove what nothing can need again from the inbox; a dry run lists it and removes nothing.

        See "What leaves the inbox" in this module's docstring. Called inside the run lock, after
        the report stage, whatever the stages before it did: a run that fetched nothing still
        clears what earlier runs left.
        """
        if self._status is None:
            tally.record(SyncStage.RETENTION, StageOutcome.SKIPPED, _NOTHING_TO_CONFIRM_AGAINST)
            return
        files = inbox_files(self._inbox)
        if not files:
            tally.record(SyncStage.RETENTION, StageOutcome.SKIPPED, "the inbox holds nothing")
            return
        try:
            verdicts = await self._judge_inbox(files, confirmed=frozenset(tally.confirmed))
        except StoreError as unreadable:
            # A manifest directory that cannot be listed is not one that holds nothing: a camp
            # download would be judged against no release at all. Nothing leaves the inbox on that,
            # and the run's own stages stand as they are (`v1-e34-t13`).
            failure = self._failure(unreadable)
            tally.fail(
                SyncStage.RETENTION,
                f"nothing was removed: what the inbox holds could not be judged ({failure.sentence})",
                [failure],
            )
            return
        removable = tuple(one for one in verdicts if one.decision.removes)
        kept = tuple(one for one in verdicts if not one.decision.removes)
        if dry_run:
            once_imported, camp_once_imported = _imported_by(plan)
            tally.inbox_retention = InboxRetention(
                dry_run=True,
                removed=removable,
                kept=kept,
                once_imported=once_imported,
                camp_downloads_once_imported=camp_once_imported,
            )
            tally.record(SyncStage.RETENTION, StageOutcome.PLANNED, tally.inbox_retention.sentence())
            return
        removed: list[InboxFileVerdict] = []
        failed: list[tuple[InboxFileVerdict, str]] = []
        for one in removable:
            try:
                one.path.unlink()
            except OSError as refused:
                failed.append((one, type(refused).__name__))
                continue
            removed.append(one)
        tally.inbox_retention = InboxRetention(
            dry_run=False, removed=tuple(removed), kept=kept, failed=tuple(failed)
        )
        if failed:
            # An `OSError` on a file the run was about to remove: nothing this project modelled.
            tally.fail(
                SyncStage.RETENTION,
                tally.inbox_retention.sentence(),
                [_StageFailure(tally.inbox_retention.sentence(), (UNMODELLED_ERROR_CODE,))],
            )
            return
        tally.record(SyncStage.RETENTION, StageOutcome.COMPLETED, tally.inbox_retention.sentence())

    async def _judge_inbox(
        self, files: Sequence[Path], *, confirmed: frozenset[PendingSnapshot]
    ) -> list[InboxFileVerdict]:
        """Decide about every inbox file: the local checks first, then one bucket check per caselist."""
        releases = await self._openev_releases_by_download()
        remembered = self._deliveries.read()
        judged = [self._judge_locally(path, releases, remembered) for path in files]
        # Only what passed every local check costs a bucket request, and only what this run's report
        # stage did not already confirm.
        wanted = {snapshot for one in judged if one.decision is None for snapshot in one.snapshots}
        in_sync = confirmed | await self._confirm_in_bucket(wanted - confirmed)
        return [
            InboxFileVerdict(
                name=one.name,
                kind=one.kind,
                decision=one.decision
                or (
                    RetentionDecision.REMOVE if one.snapshots <= in_sync else RetentionDecision.NOT_CONFIRMED
                ),
                byte_size=one.byte_size,
                path=one.path,
                openev_id=one.openev_id,
            )
            for one in judged
        ]

    def _judge_locally(
        self, path: Path, releases: Mapping[str, frozenset[str]], remembered: Mapping[int, OpenEvDelivery]
    ) -> _JudgedLocally:
        """The checks that need no bucket: what the file is, and whether it is imported and recorded."""
        name = path.relative_to(self._inbox).as_posix()
        size = _size_of(path)
        digest = _digest_of(path)
        if digest is None:
            return _JudgedLocally(
                "a file that could not be read",
                InboxFileKind.OTHER,
                size,
                path,
                RetentionDecision.UNCLASSIFIED,
            )
        weekly = weekly_archive_of_inbox_name(name)
        if weekly is not None:
            caselist, week = weekly
            imported = self._imported_archive_digest(caselist, week) == digest
            return _JudgedLocally(
                f"{caselist} {week.isoformat()}",
                InboxFileKind.WEEKLY_ARCHIVE,
                size,
                path,
                None if imported else RetentionDecision.NOT_IMPORTED,
                frozenset({PendingSnapshot(caselist, week.isoformat())}),
            )
        full = full_archive_of_inbox_name(name)
        if full is not None:
            # On the weekly's conditions, nothing loosened (`v1-e34-t11`): its own manifest names
            # these bytes, and that snapshot is confirmed in the bucket.
            caselist, archive_date = full
            snapshot = full_archive_snapshot(archive_date)
            imported = self._imported_full_archive_digest(caselist, archive_date) == digest
            return _JudgedLocally(
                f"{caselist} {snapshot}",
                InboxFileKind.FULL_ARCHIVE,
                size,
                path,
                None if imported else RetentionDecision.NOT_IMPORTED,
                frozenset({PendingSnapshot(caselist, snapshot)}),
            )
        openev_id = openev_id_of_inbox_name(name)
        if openev_id is None:
            return _JudgedLocally(
                _sha256_label(digest), InboxFileKind.OTHER, size, path, RetentionDecision.UNCLASSIFIED
            )
        in_releases = releases.get(digest, frozenset())
        delivery = remembered.get(openev_id)
        if not in_releases:
            # A camp release of junk alone (`v1-e34-t15`): no row came from its bytes, because the
            # importer classified nothing in it, and its id's entry, written only once an import
            # completes, names these bytes and no member. The next run reads the entry and neither
            # fetches nor imports it again (`_judge_unrecorded`), so the copy is needed by nothing.
            if delivery is not None and not delivery.member_sha256 and delivery.download_sha256 == digest:
                return _JudgedLocally(
                    _sha256_label(digest),
                    InboxFileKind.CAMP_DOWNLOAD,
                    size,
                    path,
                    RetentionDecision.JUNK_ONLY,
                    openev_id=openev_id,
                )
            decision: RetentionDecision | None = RetentionDecision.NOT_IMPORTED
        # The next run looks the record up by id (`_judge_unrecorded`), so an entry for the id is
        # what lets it recognise the file once the copy is gone.
        elif delivery is None:
            decision = RetentionDecision.NO_DELIVERY_RECORD
        else:
            decision = None
        return _JudgedLocally(
            _sha256_label(digest),
            InboxFileKind.CAMP_DOWNLOAD,
            size,
            path,
            decision,
            frozenset(PendingSnapshot(OPENEV_PUBLISH_TARGET, one) for one in in_releases),
        )

    async def _confirm_in_bucket(self, snapshots: Iterable[PendingSnapshot]) -> frozenset[PendingSnapshot]:
        """Which of `snapshots` the bucket holds in sync now: the status comparison, run afresh.

        One comparison per caselist, of the one snapshot asked about or of the whole caselist when
        more are, because a caselist's weeklies share most of their sources and the comparison
        heads each source once. A bucket that cannot be read confirms nothing; the files wait for
        a run that can read it.
        """
        if self._status is None:  # pragma: no cover - the stage returns before asking
            return frozenset()
        by_caselist: dict[str, set[str]] = {}
        for one in snapshots:
            by_caselist.setdefault(one.caselist, set()).add(one.snapshot)
        found: set[PendingSnapshot] = set()
        for caselist, asked in sorted(by_caselist.items()):
            try:
                report = await self._status.status(caselist, next(iter(asked)) if len(asked) == 1 else None)
            except (DomainError, OSError) as unreadable:
                logger.warning(
                    "caselist sync: the bucket could not be compared for %s (%s), so nothing of it "
                    "leaves the inbox this run",
                    caselist,
                    type(unreadable).__name__,
                )
                continue
            found.update(
                PendingSnapshot(one.caselist, one.snapshot)
                for one in report.snapshots
                if one.in_sync and one.snapshot in asked
            )
        return frozenset(found)

    def _imported_archive_digest(self, caselist: str, week: date) -> str | None:
        """The `archive_sha256` this machine's manifest for a week records: the bytes imported."""
        return self._summary_digest(manifest_key(caselist, week))

    def _imported_full_archive_digest(self, caselist: str, archive_date: date) -> str | None:
        """The `archive_sha256` this machine's manifest for a complete archive records."""
        return self._summary_digest(full_archive_manifest_key(caselist, archive_date))

    def _summary_digest(self, key: str) -> str | None:
        for line in read_manifest_lines(self._manifest_path(key)):
            try:
                row: object = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and cast("dict[str, object]", row).get("kind") == "summary":
                digest = cast("dict[str, object]", row).get("archive_sha256")
                return digest if isinstance(digest, str) else None
        return None

    async def _openev_releases_by_download(self) -> dict[str, frozenset[str]]:
        """For every camp download digest a release manifest row came from, the releases it is in."""
        found: dict[str, set[str]] = {}
        for info in await self._local.objects.list_objects(manifest_prefix(OPENEV_PUBLISH_TARGET)):
            release = snapshot_of_manifest_key(OPENEV_PUBLISH_TARGET, info.key)
            if release is None:
                continue
            for digest in self._recorded_openev_at(info.key).download_digests:
                found.setdefault(digest, set()).add(release)
        return {digest: frozenset(releases) for digest, releases in found.items()}

    # --------------------------------------------------------------------------------------
    # Counting, summarising, writing
    # --------------------------------------------------------------------------------------

    def _take_out_if_removed_or_held_alone(
        self, report: ImportReport, downloaded: DownloadedFile, tally: _RunTally
    ) -> None:
        """Remove the inbox copy of an archive that held only removed or held files, once imported.

        See "What leaves the inbox". Only the bytes imported: a copy that changed since, or cannot be
        read, is left for retention to judge, and so is one the file system refuses to remove.
        """
        if not report.removed_or_held_alone or _digest_of(downloaded.path) != downloaded.sha256:
            return
        try:
            downloaded.path.unlink()
        except OSError as refused:
            logger.warning(
                "caselist sync: an imported archive of %s held only removed or held files and could not "
                "be taken out of the inbox (%s); retention judges it",
                report.caselist,
                type(refused).__name__,
            )
            return
        tally.held_copies_taken_out += 1

    def _count_archive(self, report: ImportReport, tally: _RunTally) -> None:
        tally.files_imported += sum(
            report.count(name)
            for name in (
                Classification.NEW,
                Classification.UNCHANGED,
                Classification.CHANGED,
                Classification.DUPLICATE,
            )
        )
        tally.files_duplicate += report.count(Classification.DUPLICATE)
        tally.files_skipped += sum(report.skipped.values())
        tally.blobs_stored += report.newly_stored_blobs

    def _count_openev(self, report: OpenEvImportReport, tally: _RunTally) -> None:
        tally.files_imported += sum(
            report.count(name)
            for name in (
                Classification.NEW,
                Classification.UNCHANGED,
                Classification.CHANGED,
                Classification.DUPLICATE,
            )
        )
        tally.files_duplicate += report.count(Classification.DUPLICATE)
        tally.files_skipped += sum(report.skipped.values())
        tally.blobs_stored += report.newly_stored_blobs

    def _suppression_fallbacks(self) -> int:
        """How many reads of the list have fallen back to this machine's copy so far."""
        if isinstance(self._suppression, LocalFallbackSuppressionList):
            return self._suppression.fallbacks
        return 0

    def _note_local_copy_only(self, tally: _RunTally, stage: SyncStage, *, since: int) -> None:
        """Say on `stage`, and in the summary, that it read this machine's copy of the list alone."""
        if not isinstance(self._suppression, LocalFallbackSuppressionList):
            return
        if self._suppression.fallbacks == since:
            return
        reason = self._suppression.local_only_reason
        tally.suppression_list_local_copy_only = reason
        tally.add_to_reason(stage, f"this machine's copy of the suppression list alone was read: {reason}")

    def _failure(self, error: Exception, *, about: str | None = None) -> _StageFailure:
        """One failure as a stage records it: a sentence, the error's code, and its fix if it has one.

        The sentence is the error's own message when this project wrote it, and its class alone
        when it did not, with an `OSError`'s errno: its text quotes the path it failed on. It is
        :func:`~debate_core.application.errors.reported_error_message`, so that one `OSError` reads
        the same in a stage's reason as everywhere else (`v1-e29-t09`, `v1-e34-t23`). `about` names
        what failed, an archive or a snapshot, in front of it. A directory of this machine that a
        message quotes is replaced by its name.
        """
        message = message_for(error, bucket_mode=self._bucket_mode)
        sentence = f"{about}: {message}" if about else message
        return _StageFailure(
            self._naming_no_local_directory(sentence),
            (reported_error_code(error),),
            fix_for(error, bucket_mode=self._bucket_mode),
        )

    def _camp_failure(self, selection: OpenEvSelection, error: DomainError | OSError) -> _StageFailure:
        """:meth:`_failure` for a camp download: named by id and digest, never by its file name."""
        return _StageFailure(
            self._naming_no_local_directory(
                _camp_download_refused(selection, error, bucket_mode=self._bucket_mode)
            ),
            (reported_error_code(error),),
            fix_for(error, bucket_mode=self._bucket_mode),
        )

    def _naming_no_local_directory(self, text: str) -> str:
        """`text` with the inbox's and the data directory's paths replaced by what they are."""
        for path, name in self._local_directories:
            text = text.replace(path, name)
        return text

    def _manifest_path(self, key: str) -> Path:
        path_for = self._local.object_path_for
        if path_for is None:
            raise ManifestsNotWritable
        return path_for(key)

    def _summarise(
        self, started: datetime, caselists: Sequence[str], tally: _RunTally, *, dry_run: bool
    ) -> RunSummary:
        finished = self._clock()
        return RunSummary(
            run_id=started.strftime("%Y%m%dT%H%M%SZ"),
            started_at=started,
            finished_at=finished,
            dry_run=dry_run,
            caselists=tuple(caselists),
            stages=tuple(tally.stages),
            archives=tally.archives,
            openev=tally.openev,
            archives_downloaded=len(tally.downloaded_archives),
            openev_downloaded=len(tally.downloaded_openev),
            files_imported=tally.files_imported,
            files_duplicate=tally.files_duplicate,
            files_skipped=tally.files_skipped,
            blobs_stored=tally.blobs_stored,
            parse=tally.parse,
            parsed_stores_owed=tally.parsed_stores_owed,
            search_index=tally.search_index,
            objects_published=tally.objects_published,
            manifests_published=tally.manifests_published,
            reports_written=tally.reports_written,
            landscape=tally.landscape,
            snapshots_imported=tuple(tally.snapshots_imported),
            pending_publish=tuple(f"{one.caselist} {one.snapshot}" for one in tally.pending_publish),
            bulk_downloads_allowed=tally.bulk_downloads_allowed,
            bulk_downloads_spent_in_window=tally.bulk_downloads_spent_in_window,
            bulk_download_window_start=tally.bulk_download_window_start,
            suppression_list_local_copy_only=tally.suppression_list_local_copy_only,
            inbox_retention=tally.inbox_retention,
            full_archive=tally.full_archive,
            full_archive_imports=tuple(tally.full_archive_imports),
            full_archive_recounts=tuple(tally.full_archive_recounts.values()),
            held_by_request=dict(tally.held_by_request),
            stage_times=tuple(tally.stage_times),
            data_volume=tally.data_volume,
        )

    def _write_summary(self, summary: RunSummary) -> Path:
        """Write the run's JSON summary under `<state_dir>/caselist-sync-runs/`, and return it."""
        destination = self._state_dir / RUN_SUMMARY_DIRECTORY / f"{summary.run_id}.json"
        write_state_file(destination, summary.as_json())
        return destination

    def summary_path(self, summary: RunSummary) -> Path:
        """Where :meth:`run` wrote (or, for a dry run, would have written) this run's summary."""
        return self._state_dir / RUN_SUMMARY_DIRECTORY / f"{summary.run_id}.json"


# ------------------------------------------------------------------------------------------------
# Run modes
# ------------------------------------------------------------------------------------------------


class PullBracket(Protocol):
    """What a pull does around its run for the bucket's run lock and state (`v1-e40-t04`).

    :class:`~debate_core.application.caselist.bucket_run.BucketRun`, named here by its shape because
    it is built over this module. See that module for what each step does and in which mode.
    """

    @property
    def bucket_mode(self) -> bool: ...

    def watching(self, task: asyncio.Task[object]) -> None: ...

    async def refuse_after_a_recent_run(self) -> None: ...

    async def start(
        self, caselists: Sequence[str], *, dry_run: bool, restore_parsed: bool = True
    ) -> None: ...

    async def after_run(self) -> None: ...

    async def finish(self) -> None: ...

    def details(self) -> BucketRunDetails | None: ...

    def as_terminated(self, cancelled: asyncio.CancelledError) -> BaseException: ...


RESTORE_STEP: Final = "restore"
"""A bucket-mode run's restore, around :meth:`PullBracket.start`, as its line names it (`v1-e40-t43`)."""

SAVE_BUNDLE_STEP: Final = "save_bundle"
"""A bucket-mode run's save of the run-state bundle to the bucket: after the publish stage, and after
the run (`v1-e40-t43`)."""

SAVE_STATE_FILES_STEP: Final = "save_state_files"
"""A bucket-mode run's save of its state files to the bucket at its end, before the lock is released
(`v1-e40-t43`)."""


def _restore_counts(details: BucketRunDetails | None) -> dict[str, int]:
    """The restore's counts, from what the run's details record of it: how many, never which."""
    restored = details.restore if details is not None else None
    if restored is None:
        return {}
    return {
        "state_files": restored.state_files,
        "parsed_objects": restored.parsed_objects,
        "parsed_bytes": restored.parsed_bytes,
        "parsed_kept": restored.parsed_kept,
    }


@dataclass(frozen=True, slots=True)
class PulledRun:
    """What one `caselist pull` produced, in whichever mode it ran."""

    summary: RunSummary
    record: SyncRunRecord | None
    """The run log's record of this run (`v1-e34-t03`), or `None` for a dry run, which records nothing."""
    summary_path: Path | None
    """Where the run's JSON summary was written, or `None` for a dry run, which writes nothing."""
    details: SyncRunDetails | None = None
    """What the record cannot hold, kept beside it (`v1-e34-t19`): each failed stage's codes and
    hint, and the parse stage's counts. `None` for a dry run, like the record."""


async def run_pull(
    sync_service: Callable[[], CaselistSyncService],
    caselists: Sequence[str],
    *,
    dry_run: bool,
    publish_pending: bool,
    monitor: Callable[[], SyncRunMonitor],
    progress: Callable[[str], None],
    full_archive: str | None = None,
    bracket: PullBracket | None = None,
    on_line: Callable[[StepLine], None] | None = None,
    monotonic: Callable[[], float] = time.monotonic,
    memory: Callable[[], MemoryHighWater] = read_memory_high_water,
    scheduled: bool = False,
) -> PulledRun:
    """Run one `caselist pull`: a dry run, a whole run, or `--publish-pending`.

    Args:
        sync_service: Builds (or returns the already built) :class:`CaselistSyncService`. Called
            only once the run has started, so that a refusal to build it is part of the run.
        caselists: The slugs to pull; empty for `--publish-pending`.
        dry_run: List what would be fetched, write nothing and record nothing.
        publish_pending: Only complete the publishes an earlier run deferred. Never together with
            `dry_run`; the command refuses that combination before calling this.
        monitor: Builds the run monitor. Not called for a dry run.
        progress: Where a one-line account of what is starting goes (the CLI's `--verbose`).
        full_archive: `--full-archive <slug>`: that caselist's complete archive takes the run's one
            slot (`v1-e34-t04`), and the caselist is pulled too. Never with `publish_pending`.
        bracket: The bucket's run lock and state around the run (:class:`PullBracket`, `v1-e40-t04`).
            It starts inside the monitor, so that a refusal is recorded, and ends after the monitor
            has recorded the run. `None` is local mode without the lock check, as before it.
        on_line: Hears each step of the run as it starts and ends, and the parse's progress
            (`v1-e40-t43`; "What it logs as it goes" in the module docstring): in bucket mode the
            restore and the saves to the bucket, and in every mode each stage of the service.
        monotonic: Seconds, for the restore's and the saves' lines; the stages' are the run's clock.
        memory: The memory high-water marks for the restore's and the saves' lines.
        scheduled: `--scheduled`, which only the weekly schedule passes (`v1-e40-t44`): before the lock,
            the bracket refuses the run when the bucket's run log records a run started within 24
            hours (:meth:`PullBracket.refuse_after_a_recent_run`). Never with `dry_run` or
            `publish_pending`, which the command refuses first. A hand run is never asked.

    Raises :class:`NoCaselistsConfigured` when asked to pull no caselist, and whatever the service
    or the monitor raise; the monitor has recorded and announced it first.
    """
    record: SyncRunRecord | None = None
    details: SyncRunDetails | None = None
    caselists = _with_requested(caselists, full_archive)
    emit = on_line or say_nothing
    restored = False
    task = asyncio.current_task()
    if bracket is not None and task is not None:
        bracket.watching(task)

    def logged(name: str) -> contextlib.AbstractContextManager[OpenStep]:
        return logged_step(name, emit, monotonic=monotonic, memory=memory)

    async def start(bracket: PullBracket, *, dry_run: bool, restore_parsed: bool = True) -> None:
        nonlocal restored
        if not bracket.bucket_mode:
            # Local mode restores nothing: it only refuses a seeded bucket, so it has no line.
            await bracket.start(caselists, dry_run=dry_run, restore_parsed=restore_parsed)
            return
        with logged(RESTORE_STEP) as restoring:
            await bracket.start(caselists, dry_run=dry_run, restore_parsed=restore_parsed)
            restoring.counts.update(_restore_counts(bracket.details()))
        restored = True

    if dry_run:
        # A dry run writes nothing (v1-e34-t02 ac2), so it leaves no run record either.
        if not caselists:
            raise NoCaselistsConfigured
        if bracket is not None:
            await start(bracket, dry_run=True)
        progress(f"pulling {', '.join(caselists)} (dry run)")
        summary = await sync_service().run(caselists, dry_run=True, full_archive=full_archive, on_line=emit)
    else:
        watching = monitor()

        async def one_run() -> RunSummary:
            # Inside the monitor, so that a refusal — no caselist, the API not turned on, an
            # expired token, another run holding the lock — is recorded and announced too.
            try:
                if not publish_pending and not caselists:
                    raise NoCaselistsConfigured
                if scheduled and bracket is not None:
                    # Before the lock, the restore and the sync service: a scheduled pull after a
                    # recent run takes nothing and calls no provider (`v1-e40-t44`).
                    await bracket.refuse_after_a_recent_run()
                if bracket is not None:
                    # The lock and the restore first: the run log read next is the restored one.
                    await start(bracket, dry_run=False, restore_parsed=not publish_pending)
                summary = await pulled(
                    # What earlier runs owed again for drift is read from their records (`v1-e34-t26`).
                    watching.snapshots_owed_again_for_drift(),
                    # And the check the newest run's report stage was cut short on, which a pull makes
                    # as a drain does (`v1-e34-t28`).
                    watching.comparisons_owed(),
                )
                if bracket is not None and bracket.bucket_mode:
                    with logged(SAVE_BUNDLE_STEP):
                        await bracket.after_run()
                elif bracket is not None:
                    await bracket.after_run()
                return summary
            except asyncio.CancelledError as cancelled:
                if bracket is None:
                    raise
                raise bracket.as_terminated(cancelled) from None

        async def pulled(
            owed_for_drift: frozenset[PendingSnapshot], comparisons_owed: tuple[PendingSnapshot, ...]
        ) -> RunSummary:
            if publish_pending:
                progress("completing the publishes an earlier run deferred")
                return await sync_service().publish_pending(
                    owed_for_drift=owed_for_drift, comparisons_owed=comparisons_owed, on_line=emit
                )
            progress(f"pulling {', '.join(caselists)}")
            return await sync_service().run(
                caselists,
                full_archive=full_archive,
                owed_for_drift=owed_for_drift,
                comparisons_owed=comparisons_owed,
                on_line=emit,
            )

        try:
            monitored = await watching.watch(
                one_run,
                caselists=caselists,
                mode="publish_pending" if publish_pending else "run",
                bucket_run=bracket.details if bracket is not None else lambda: None,
            )
        finally:
            if bracket is not None and restored:
                # After the monitor has recorded the run, and before the result is written: so the
                # result stays the last line of the log (`v1-e40-t43`).
                with logged(SAVE_STATE_FILES_STEP):
                    await bracket.finish()
            elif bracket is not None:
                await bracket.finish()
        summary, record, details = monitored.summary, monitored.record, monitored.details

    written_to = sync_service().summary_path(summary) if not summary.dry_run else None
    return PulledRun(summary=summary, record=record, summary_path=written_to, details=details)


# ------------------------------------------------------------------------------------------------
# Selection rules
# ------------------------------------------------------------------------------------------------

_DEFERRED_BY_CAP: Final = frozenset(
    {SelectionDecision.OVER_DAILY_BUDGET, SelectionDecision.DEFERRED_BY_RATE_LIMIT}
)

_NEWER_THAN_HELD: Final = frozenset(
    {
        SelectionDecision.DOWNLOAD,
        SelectionDecision.ALREADY_IN_INBOX,
        SelectionDecision.OVER_DAILY_BUDGET,
        SelectionDecision.DEFERRED_BY_RATE_LIMIT,
    }
)
"""The decisions a weekly newer than the caselist's latest manifest can get: the import candidates."""

_NO_BUCKET: Final = "this environment names no evidence bucket, so nothing is published from here"
_NOTHING_TO_CONFIRM_AGAINST: Final = (
    "this environment names no evidence bucket, so no publish can be confirmed and nothing leaves the inbox"
)
_PARSE_TURNED_OFF: Final = (
    "the parse stage is turned off (caselist.parse_imported_sources); `caselist parse` does it by hand"
)
_ONLY_COMPLETE_ARCHIVES: Final = "only a complete archive was imported, and complete archives are not parsed"
_FAILURE_RATE_FIX: Final = (
    "`debate-research caselist parse --caselist <slug> --failures` lists the sources that failed, "
    "with their reasons."
)
_CLOUD_FAILURE_RATE_FIX: Final = (
    "The cloud run's failed sources are listed in failures.jsonl of the caselist's parsed store in the "
    "bucket, once the run has published it, never in the operator's Mac's own store; why they failed is "
    f"the PM's to look into ({CLOUD_FAILURE_RATE_RUNBOOK})."
)
""":data:`_FAILURE_RATE_FIX` in bucket mode (`v1-e40-t22`): `--failures` reads the parsed store of the
machine it runs on, and the cloud run's is the one in the bucket."""


def _unpublished_parsed_store_fix(owed: Sequence[ParsedStoreOwed], *, bucket_mode: bool) -> str:
    """The parse stage's fix for the parsed stores it did not publish: each caselist's own command.

    `v1-e34-t31`. Before it, one sentence named `caselist parse --caselist <slug> --publish` for
    every caselist, and a stage whose rebuild was done and whose publish alone failed was rebuilt
    again by hand. In bucket mode, no command (`v1-e40-t18`): the cloud run publishes the parsed
    store it owns, and a command run on the operator's Mac would publish the Mac's working copy over it.
    """
    if bucket_mode:
        return (
            f"The cloud run publishes the parsed store of {_and_listed([one.caselist for one in owed])}, "
            "never the operator's Mac, whose working copy is not the one the cloud run owns: the next "
            "weekly run rebuilds it and publishes it, whether or not it imports into the caselist, and "
            f"so does a run started by hand ({CLOUD_PARSE_STAGE_RUNBOOK})."
        )
    publish_only = [one.command for one in owed if one.publish_only]
    rebuild = [one.command for one in owed if not one.publish_only]
    sentences: list[str] = []
    if len(publish_only) == 1:
        sentences.append(
            f"{_commands_named(publish_only)} publishes the parsed store as this run rebuilt it from "
            "every copy of the suppression list, and rebuilds nothing."
        )
    elif publish_only:
        sentences.append(
            f"{_commands_named(publish_only)} each publish the parsed store as this run rebuilt it "
            "from every copy of the suppression list, and rebuild nothing."
        )
    if len(rebuild) == 1:
        sentences.append(
            f"{_commands_named(rebuild)} publishes a caselist's parsed store: it parses nothing already "
            "parsed, rebuilds the aggregates and uploads what the bucket lacks."
        )
    elif rebuild:
        sentences.append(
            f"{_commands_named(rebuild)} each publish a caselist's parsed store: each parses nothing "
            "already parsed, rebuilds the aggregates and uploads what the bucket lacks."
        )
    # Whatever the next pull imports: since `v1-e40-t08` it parses what is owed (`v1-e40-t25`).
    sentences.append("The next pull does the same; `caselist pull --publish-pending` does not.")
    return " ".join(sentences)


def _commands_named(commands: Sequence[str]) -> str:
    return _and_listed([f"`{one}`" for one in commands])


def _and_listed(names: Sequence[str]) -> str:
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


_NO_LANDSCAPE: Final = "no landscape stage is wired into this run"
"""The landscape stage's skip reason where the composition root gave no reason of its own."""

LANDSCAPE_REPORT_NOT_PUBLISHED: Final = "LANDSCAPE_REPORT_NOT_PUBLISHED"
"""The code of a caselist whose report was written and not published for a reason other than the scan."""

_LANDSCAPE_FIX: Final = (
    "Read the run's landscape lines in `caselist runs`, then report the caselist by hand with "
    + LANDSCAPE_RUNBOOK
)

_NO_SEARCH_INDEX: Final = (
    "no search index stage is wired in: an environment that names no evidence bucket has none"
)
_SEARCH_INDEX_TURNED_OFF: Final = (
    "turned off by setting (caselist.refresh_search_index); `tub index build` and "
    "`tub index publish` do it by hand"
)
_PARSE_FAILED_SO_NO_INDEX: Final = (
    "the parse stage failed in this run, so the index is not rebuilt from what it left; "
    "the previous index stays current"
)


def _stage_counts(stage: SyncStage, tally: _RunTally) -> dict[str, int]:
    """What a stage's end line counts (`v1-e40-t43`): numbers from the run's tally, never a name.

    The names are the run summary's own where it has the same count, so a stage line and the
    result read alike.
    """
    match stage:
        case SyncStage.SELECT:
            return {
                "archives_seen": len(tally.archives),
                "archives_wanted": sum(1 for one in tally.archives if one.wanted or one.deferred_by_cap),
                "archives_deferred": sum(1 for one in tally.archives if one.deferred_by_cap),
                "openev_seen": len(tally.openev),
            }
        case SyncStage.DOWNLOAD:
            files = (
                *(file for _, file in tally.downloaded_archives),
                *(file for _, file in tally.downloaded_openev),
            )
            return {
                "archives_downloaded": len(tally.downloaded_archives),
                "openev_downloaded": len(tally.downloaded_openev),
                "downloaded_bytes": sum(file.byte_size for file in files if not file.already_present),
            }
        case SyncStage.IMPORT:
            return {
                "snapshots_imported": len(tally.snapshots_imported),
                "files_imported": tally.files_imported,
                "files_duplicate": tally.files_duplicate,
                "files_skipped": tally.files_skipped,
                "blobs_stored": tally.blobs_stored,
                "held_by_request": sum(tally.held_by_request.values()),
            }
        case SyncStage.PUBLISH:
            return {
                "objects_published": tally.objects_published,
                "manifests_published": tally.manifests_published,
                "pending_publish": len(tally.pending_publish),
            }
        case SyncStage.PARSE:
            return tally.parse.as_json() if tally.parse is not None else {}
        case SyncStage.SEARCH_INDEX:
            index = tally.search_index
            return {"documents": index.documents, "removed": index.removed} if index is not None else {}
        case SyncStage.LANDSCAPE:
            return {"reports_written": tally.reports_written}
        case SyncStage.REPORT:
            return {"snapshots_confirmed": len(tally.confirmed)}
        case SyncStage.RETENTION:
            kept = tally.inbox_retention
            if kept is None:
                return {}
            return {
                "files_removed": len(kept.removed),
                "files_kept": len(kept.kept),
                "bytes_freed": kept.bytes_freed,
            }


def _check_owed(comparisons_owed: Sequence[PendingSnapshot]) -> str:
    """What the select stage says of the comparisons this run owes (`v1-e34-t28`)."""
    return (
        f"the report stage's check of {len(comparisons_owed)} snapshot(s) an earlier run published "
        "was cut short, and is owed to this run"
    )


def caselists_to_parse(imported: Iterable[PendingSnapshot]) -> tuple[str, ...]:
    """The caselists a run that imported these snapshots parses, each once, in the order imported.

    A caselist and not its snapshots: the parse pipeline plans over the whole caselist, and its
    skip key finds what is new (see "The parse stage" in this module's docstring). A camp release is
    the caselist `openev`. A complete archive (`full/<date>`) names nothing to parse: its sources are
    outside the namespaces the pipeline enumerates (`v1-e31-t06`), and parsing its caselist would
    rebuild every aggregate to change none.
    """
    return tuple(dict.fromkeys(one.caselist for one in imported if full_archive_date(one.snapshot) is None))


def search_index_stores(caselists: Sequence[str]) -> tuple[str, ...]:
    """The stores the search index stage indexes for a run of `caselists`: each once, then `openev`.

    The one list of them. The stage hands it to the refresh, and `doctor --search-index`
    (`v1-e34-t30`) checks the same stores before a run meets them.
    """
    return (*dict.fromkeys(caselists), OPENEV_STORE)


def why_no_search_index_stage(*, bucket_named: bool, refresh_search_index: bool) -> str | None:
    """Why a run has no search index stage, in the words its summary records; `None` when it has one.

    The stage is wired in only where the environment names a bucket and
    `caselist.refresh_search_index` is on. The setting is said first, as the run says it. The
    composition root wires the stage by this rule, and `doctor --search-index` says by it whether
    its check applies.
    """
    if not refresh_search_index:
        return _SEARCH_INDEX_TURNED_OFF
    if not bucket_named:
        return _NO_SEARCH_INDEX
    return None


def _left_owed(caselists: Sequence[str]) -> str:
    """Why a parse owed was not made: the run does not follow the caselist (`v1-e40-t08`)."""
    return f"the parse owed for {', '.join(caselists)} is left owed, as this run does not follow it"


def _what_was_owed(
    owed: Sequence[str],
    bumped: Sequence[FullParseOwed],
    *,
    imported: Sequence[str],
    not_followed: Sequence[str],
) -> str:
    """What the parse stage's sentence adds of what it parsed because it was owed (`v1-e40-t08`)."""
    said: list[str] = []
    as_owed = [one for one in owed if one not in imported and one not in {b.caselist for b in bumped}]
    if as_owed:
        said.append(f"parsed as owed, with nothing new imported into it: {', '.join(as_owed)}")
    for version in dict.fromkeys(one.parser_version for one in bumped):
        named = ", ".join(one.caselist for one in bumped if one.parser_version == version)
        said.append(
            f"parsed in full, as the parsed store held no directory of parser version {version}: {named}"
        )
    if not_followed:
        said.append(_left_owed(not_followed))
    return "".join(f"; {one}" for one in said)


def _parse_stage_sentence(counts: ParseStageCounts, *, publishing: bool) -> str:
    """The parse stage's counts as one sentence: what `caselist runs` shows of the stage."""
    sentence = (
        f"{counts.caselists} caselist(s) parsed: {counts.attempted} source(s) attempted, "
        f"{counts.skipped} skipped as parsed already, {counts.unsupported} unsupported, "
        f"{counts.failed} failed, {counts.cards} card(s)"
    )
    if counts.full_parses:
        sentence += (
            f"; {counts.full_parses} of them parsed in full, into a version directory that held nothing"
        )
    if publishing:
        sentence += f"; {counts.uploaded} object(s) of the parsed store uploaded"
    return sentence


def _decide_archive(
    listing: ArchiveListing, *, latest: date | None, inbox_names: frozenset[str]
) -> SelectionDecision:
    """What a run does about one listed weekly or undated archive. See this module's docstring.

    A dated complete archive never comes here: :func:`decide_full_archives` decides it, once the
    weeklies are budgeted.
    """
    if listing.kind is not ArchiveKind.WEEKLY or listing.archive_date is None:
        return SelectionDecision.UNRECOGNISED_NAME
    if latest is not None and listing.archive_date <= latest:
        return SelectionDecision.ALREADY_IMPORTED
    if listing.name in inbox_names:
        return SelectionDecision.ALREADY_IN_INBOX
    return SelectionDecision.DOWNLOAD


def decide_full_archives(
    listings: Sequence[ArchiveListing],
    *,
    caselists: Sequence[str],
    last_refreshed: Mapping[str, date | None],
    inbox_names: frozenset[str],
    allowance: int,
    today: date,
    rotation: FullArchiveRotation | None,
    requested: str | None = None,
) -> tuple[list[ArchiveSelection], FullArchivePlan]:
    """Decide every listed complete archive, after the weeklies: the rotation's rules, in one place.

    See "The complete archive" in the module docstring. `listings` are the complete archives the
    run's caselists list; `last_refreshed` the date of the newest one this machine holds per
    caselist; `allowance` what the run's weeklies left of the day's bulk downloads; `requested` the
    caselist `--full-archive` named.
    """
    newest: dict[str, ArchiveListing] = {}
    for listing in listings:
        held = newest.get(listing.caselist)
        if held is None or (listing.archive_date or date.min, listing.name) > (
            held.archive_date or date.min,
            held.name,
        ):
            newest[listing.caselist] = listing
    decided: dict[str, SelectionDecision] = {}
    due: list[str] = []
    for listing in listings:
        if newest[listing.caselist] is not listing:
            decided[listing.name] = SelectionDecision.FULL_ARCHIVE_NOT_NEWEST
    for caselist, listing in newest.items():
        last = last_refreshed.get(caselist)
        listed = listing.archive_date or date.min
        if last is not None and listed <= last:
            decided[listing.name] = SelectionDecision.ALREADY_IMPORTED
        elif listing.name in inbox_names:
            decided[listing.name] = SelectionDecision.ALREADY_IN_INBOX
        elif caselist == requested:
            due.append(caselist)
        elif rotation is None:
            decided[listing.name] = SelectionDecision.FULL_ARCHIVE_ROTATION_OFF
        elif last is not None and today - last <= rotation.interval:
            decided[listing.name] = SelectionDecision.FULL_ARCHIVE_NOT_DUE
        else:
            due.append(caselist)
    # Least recently refreshed first: none held before any held, then the oldest held, then the
    # order the caselists were configured in. `--full-archive` takes the slot outright.
    position = {caselist: index for index, caselist in enumerate(caselists)}
    first = (
        requested
        if requested in due
        else min(
            due,
            key=lambda caselist: (
                last_refreshed.get(caselist) is not None,
                last_refreshed.get(caselist) or date.min,
                position.get(caselist, len(position)),
                caselist,
            ),
            default=None,
        )
    )
    for caselist in due:
        if caselist != first:
            # At most one complete archive in a run, whatever is due (ac2).
            decided[newest[caselist].name] = SelectionDecision.FULL_ARCHIVE_WAITS_ITS_TURN
        elif allowance < 1:
            # Never at the weeklies' expense (ac3): they were budgeted first and left nothing.
            decided[newest[caselist].name] = SelectionDecision.FULL_ARCHIVE_DEFERRED_FOR_WEEKLIES
        else:
            decided[newest[caselist].name] = SelectionDecision.DOWNLOAD
    selections = [
        ArchiveSelection(
            caselist=listing.caselist,
            name=listing.name,
            kind=listing.kind,
            archive_date=listing.archive_date,
            decision=decided[listing.name],
            listing=listing,
        )
        for listing in listings
    ]
    fetch = next((one.caselist for one in selections if one.decision is SelectionDecision.DOWNLOAD), None)
    plan = FullArchivePlan(
        rotation=rotation is not None,
        interval_days=rotation.interval.days if rotation is not None else None,
        requested=requested,
        fetch=fetch,
        first_in_turn=first,
        allowance_after_weeklies=allowance,
        last_refreshed={caselist: last_refreshed.get(caselist) for caselist in caselists},
        reason=_full_archive_reason(
            selections,
            caselists=caselists,
            last_refreshed=last_refreshed,
            today=today,
            allowance=allowance,
            rotation=rotation,
            requested=requested,
            first=first,
        ),
    )
    return selections, plan


_FULL_ARCHIVE_STATE: Final = {
    SelectionDecision.DOWNLOAD: "fetched this run",
    SelectionDecision.ALREADY_IN_INBOX: "in the inbox, imported from there",
    SelectionDecision.ALREADY_IMPORTED: "the newest listed is already held",
    SelectionDecision.FULL_ARCHIVE_ROTATION_OFF: "rotation off",
    SelectionDecision.FULL_ARCHIVE_NOT_DUE: "not due",
    SelectionDecision.FULL_ARCHIVE_WAITS_ITS_TURN: "due, waits its turn",
    SelectionDecision.FULL_ARCHIVE_DEFERRED_FOR_WEEKLIES: (
        "due and first in turn, deferred: the weeklies left no bulk download"
    ),
    SelectionDecision.DEFERRED_BY_RATE_LIMIT: "deferred: OpenCaselist's daily limit was reached",
}


def _full_archive_reason(
    selections: Sequence[ArchiveSelection],
    *,
    caselists: Sequence[str],
    last_refreshed: Mapping[str, date | None],
    today: date,
    allowance: int,
    rotation: FullArchiveRotation | None,
    requested: str | None,
    first: str | None,
) -> str:
    """The rotation's reason: what happened, then each caselist's state. Slugs, dates and counts."""
    newest = {
        one.caselist: one
        for one in selections
        if one.decision is not SelectionDecision.FULL_ARCHIVE_NOT_NEWEST
    }
    fetched = next((one for one in newest.values() if one.decision is SelectionDecision.DOWNLOAD), None)
    if fetched is not None:
        why = (
            "as --full-archive asked"
            if fetched.caselist == requested
            else "least recently refreshed of those due"
        )
        head = f"complete archive: {fetched.caselist}'s is fetched this run, {why}"
    elif first is not None:
        head = f"complete archive: none fetched; {first} is first in turn"
    elif rotation is None and requested is None:
        head = "complete archive: none fetched; the rotation is off (caselist.full_archive_rotation)"
    else:
        head = "complete archive: none fetched"
    interval = f", interval {rotation.interval.days} days" if rotation is not None else ""
    parts = [f"{head}; {allowance} bulk download(s) left after the weeklies{interval}"]
    for caselist in caselists:
        last = last_refreshed.get(caselist)
        refreshed = (
            f"last refreshed {last.isoformat()}, {(today - last).days} days ago"
            if last is not None
            else "never refreshed"
        )
        listed = newest.get(caselist)
        state = _FULL_ARCHIVE_STATE.get(listed.decision, str(listed.decision)) if listed else "none listed"
        parts.append(f"{caselist}: {state} ({refreshed})")
    return "; ".join(parts)


def _with_requested(caselists: Sequence[str], requested: str | None) -> tuple[str, ...]:
    """The run's caselists, with the one `--full-archive` names added when it is not among them."""
    if requested is None or requested in caselists:
        return tuple(caselists)
    return (*caselists, requested)


def _refuse_unless_fetchable(plan: SyncPlan, requested: str) -> None:
    """Raise :class:`FullArchiveRefused` unless the run gets `requested`'s complete archive."""
    wanted = (SelectionDecision.DOWNLOAD, SelectionDecision.ALREADY_IN_INBOX)
    if any(
        one.caselist == requested and one.kind is ArchiveKind.FULL and one.decision in wanted
        for one in plan.archives
    ):
        return
    reason = plan.full_archive.reason if plan.full_archive is not None else "OpenCaselist could not be listed"
    raise FullArchiveRefused(requested, reason)


def within_daily_budget(selections: Sequence[ArchiveSelection], *, allowed: int) -> list[ArchiveSelection]:
    """Keep at most `allowed` downloads, shared round-robin across the caselists.

    Round-robin rather than globally oldest-first, because one caselist with a long back-catalogue
    would otherwise spend the whole day's allowance and the others would get nothing week after
    week. Within a caselist the oldest is always taken first, so what is deferred is always the
    newest — and the newest is the one certain to still be listed next week.
    """
    wanted_by_caselist: dict[str, list[ArchiveSelection]] = {}
    for selection in selections:
        if selection.wanted:
            wanted_by_caselist.setdefault(selection.caselist, []).append(selection)
    for queue in wanted_by_caselist.values():
        queue.sort(key=lambda one: (one.archive_date or date.min, one.name))

    granted: set[int] = set()
    remaining = max(allowed, 0)
    while remaining > 0 and any(wanted_by_caselist.values()):
        for queue in wanted_by_caselist.values():
            if remaining == 0 or not queue:
                continue
            granted.add(id(queue.pop(0)))
            remaining -= 1

    return [
        selection
        if not selection.wanted or id(selection) in granted
        else ArchiveSelection(
            caselist=selection.caselist,
            name=selection.name,
            kind=selection.kind,
            archive_date=selection.archive_date,
            decision=SelectionDecision.OVER_DAILY_BUDGET,
            listing=selection.listing,
        )
        for selection in selections
    ]


def _mark_deferred(
    selections: Sequence[ArchiveSelection], deferred: Sequence[ArchiveSelection]
) -> tuple[ArchiveSelection, ...]:
    """Re-decide the named selections as deferred by the daily limiter, keeping listing order."""
    names = {(one.caselist, one.name) for one in deferred}
    return tuple(one.deferred() if (one.caselist, one.name) in names else one for one in selections)


def _removal_sentence(openev: Sequence[OpenEvSelection]) -> str:
    """What the removal suppression list did to this run's camp files, for the select stage's reason.

    The run log keeps that reason, so `caselist runs --json` shows a removed file as skipped rather
    than as nothing at all. Counts and ids only.
    """

    def ids(decision: SelectionDecision) -> list[int]:
        return [one.openev_id for one in openev if one.decision is decision]

    parts: list[str] = []
    if skipped := ids(SelectionDecision.SKIPPED_AS_REMOVED):
        parts.append(f"{len(skipped)} OpenEv file(s) skipped as removed")
    if same_path := [one for one in openev if one.decision is SelectionDecision.SAME_PATH_AS_A_REMOVED_FILE]:
        # By `label`: a held copy already in the inbox is named by its digest too (`v1-e34-t14`).
        listed = ", ".join(one.label for one in same_path)
        parts.append(f"{len(same_path)} held back as a new id at a removed file's path ({listed})")
    if unreadable := ids(SelectionDecision.SUPPRESSION_LIST_UNREADABLE):
        parts.append(f"{len(unreadable)} not fetched because the suppression list could not be read")
    taken_again = (SelectionDecision.DOWNLOAD, SelectionDecision.ALREADY_IN_INBOX)
    if noted := [one.openev_id for one in openev if one.decision in taken_again and one.note is not None]:
        listed = ", ".join(f"openev-{one}" for one in noted)
        parts.append(
            f"{len(noted)} fetched before and neither recorded nor suppressed now, so taken again ({listed})"
        )
    return "; " + "; ".join(parts) if parts else ""


def _revision_sentence(openev: Sequence[OpenEvSelection]) -> str:
    """Which camp files this run takes as revisions, old id to new, for the select stage's reason.

    The run log keeps that reason. OpenEv ids only: never a title, a path or an inbox name.
    """
    revised = [(one.revision_of, one.openev_id) for one in openev if one.revision_of is not None]
    if not revised:
        return ""
    listed = ", ".join(f"openev-{old} -> openev-{new}" for old, new in revised)
    return f"; {len(revised)} taken as a revision of an id no longer listed ({listed})"


def _camp_download_refused(
    selection: OpenEvSelection, refused: DomainError | OSError, *, bucket_mode: bool = False
) -> str:
    """A camp download's failed fetch or import, for a stage's reason: by id and digest, never by name.

    The error's own message can name the file: the archive reader says which file it could not read,
    by its inbox name (`openev-<id>-<file name>`), and a camp file's name is its title. Every name the
    file goes by, here and upstream, is replaced by "the download" (`v1-e34-t12`).

    An `OSError` — the inbox refusing the write — is given by its class and errno alone
    (:func:`~debate_core.application.errors.reported_error_message`): its message quotes the path it
    failed on. It used to end the run, and `caselist pull --json` printed that message as the
    command's error; it is now the fetch failing, like any other refusal of that file. A file the
    import cannot read is :class:`~debate_core.application.errors.UnreadableArchive` by then
    (`v1-e34-t23`).
    """
    if not isinstance(refused, DomainError):
        return f"{selection.label}: {reported_error_message(refused)}"
    message = message_for(refused, bucket_mode=bucket_mode)
    file = selection.file
    names = {selection.inbox_name}
    if file is not None:
        names.update((file.path, file.path.lstrip("/"), _PATH_SEPARATORS.split(file.path)[-1]))
        if file.filename:
            names.add(file.filename)
    for name in sorted((one for one in names if one), key=len, reverse=True):
        message = message.replace(name, "the download")
    return f"{selection.label}: {message}"


_UNREADABLE_PENDING_WORK_FIX: Final = (
    "Open the pending-work file under storage.data_dir: it lists the snapshots this machine has "
    "imported and not yet published, and this run left it untouched because it could not be read. "
    "docs/runbooks/caselist-scheduled-sync.md gives its name and its shape, and says what to do "
    "when it cannot be repaired. It is not the AWS session."
)

_TOKEN_MISSING_ON_THIS_MACHINE_FIX: Final = (
    "No caselist_token is stored on this machine for the environment: log in again with "
    "`debate-research caselist auth login`."
)
"""A run outside bucket mode that found no caselist_token (`v1-e34-t35`), in `v1-e34-t33`'s words."""

TOKEN_UNREADABLE_CODE: Final = "CASELIST_TOKEN_UNREADABLE"
"""The code of the token store's `CaselistTokenUnreadable`, which is an adapter's error this layer
may not import: told apart by its code, as `caselist runs` tells an expired login by its class name."""

_TOKEN_UNREADABLE_ON_THIS_MACHINE_FIX: Final = (
    "The caselist_token stored on this machine for the environment cannot be read: log out with "
    "`debate-research caselist auth logout`, then log in again with `debate-research caselist auth login`."
)
"""A run outside bucket mode whose caselist_token could not be read (`v1-e34-t36`): the error's own
fix, in `v1-e34-t35`'s words. The logout deletes the record without reading it."""


TOKEN_SECRET_READ: Final = "GetSecretValue"
"""The operation a run's read of its caselist_token secret is refused at (`ManagedSecret.read`): the only
Secrets Manager read a pull or a backfile import makes, whose refusal is a `StoreAccessDenied` like a
bucket's (an IAM or a decrypt refusal alike, `v1-e40-t40`)."""

CLOUD_REFUSED_TOKEN_SECRET_RUNBOOK: Final = 'caselist-cloud-run.md, "A run refused its token secret"'
"""The runbook section a bucket-mode run its token secret refused points to (`v1-e40-t50`)."""

CLOUD_REFUSED_TOKEN_SECRET_CURE: Final = (
    "send the PM the run's id and its code, STORE_ACCESS_DENIED; the error class is in caselist runs "
    f"--remote --json ({CLOUD_REFUSED_TOKEN_SECRET_RUNBOOK}); never an IAM or key-policy change by hand"
)
"""The fix of a bucket-mode run whose read of its caselist_token secret was refused (`v1-e40-t50`, the PM's
ruling of 2026-11-14): a person is needed, and the PM is told the code.

The run role's IAM policy, or the token key's policy, no longer lets it read the secret, and no retry and
no login cures that (`caselist-cloud-run.md`, which says never to change either policy by hand). It names
the code, `STORE_ACCESS_DENIED`, and where the class is read, never the class itself: no notification
names an exception's class (`v1-e34-t19`). It is :func:`fix_for`'s answer in bucket mode, so the run's
details, its notice and the command's output give the same words."""


def refused_its_token_secret(error: BaseException) -> bool:
    """Whether `error` is a refused read of the caselist_token secret, told by its structured `operation`.

    Never by its message: a bucket's refusal is the same class and code, at another operation, and keeps
    its own words (`v1-e40-t50`).
    """
    return (
        isinstance(error, StoreAccessDenied)
        and not isinstance(error, LocalStoreAccessDenied)
        and error.operation == TOKEN_SECRET_READ
    )


def message_for(error: BaseException, *, bucket_mode: bool = False) -> str:
    """What `error` says of itself where a stage's reason, a run's record or the command's output quotes it.

    :func:`~debate_core.application.errors.reported_error_message`, except for an expired login in bucket
    mode (`v1-e40-t35`): there it is what was refused alone (:attr:`CaselistAuthExpired.refusal`), without
    the Mac's "Run `debate-research caselist auth login` again". The cloud run's caselist_token is the one
    the Wednesday 03:00 login renews, and a login by hand would be a second login that week
    (`caselist-cloud-run.md`, "A run refused for an expired login"); the cure is the notice's
    (:data:`~debate_core.application.sync_runs.CLOUD_AUTH_EXPIRED_CURE`) and the command's hint. On the Mac
    the message is the error's own, word for word.

    So for no caselist_token, and one that cannot be read, in bucket mode (`v1-e40-t40`): what is missing
    (:attr:`CaselistTokenMissing.finding`), or what cannot be read, without the Mac's login, or its logout
    and then login. Their cure is the command's hint
    (:data:`~debate_core.application.sync_runs.CLOUD_NO_TOKEN_CURE`).
    """
    if bucket_mode and isinstance(error, CaselistAuthExpired):
        return error.refusal
    if bucket_mode and isinstance(error, CaselistTokenMissing):
        return error.finding
    if bucket_mode and reported_error_code(error) == TOKEN_UNREADABLE_CODE:
        return _unreadable_token(error)
    return reported_error_message(error)


def _unreadable_token(error: BaseException) -> str:
    """What the token store's `CaselistTokenUnreadable` says before the Mac's logout and login.

    The error is an adapter's, which this layer may not import, so its first clause is said here from
    its `backend`, in the store's own words (a test keeps the two in step).
    """
    backend = getattr(error, "backend", None)
    where = f"in the {backend} backend " if isinstance(backend, str) and backend else ""
    return f"the caselist_token stored {where}is not readable"


def fix_for(error: BaseException, *, bucket_mode: bool = False) -> str | None:
    """The fix a refused store calls for, or `None` for a failure with no fix a sentence can state.

    Told apart by the error's type and never by its message (`v1-e34-t13`): the filesystem adapters
    raise :class:`~debate_core.application.errors.LocalStoreAccessDenied`, whose `resource` is the
    directory's role, and any other :class:`~debate_core.application.errors.StoreAccessDenied`
    came from the bucket. Neither is fixed by a login, and neither sentence offers one. The
    bucket's refusal, and a profile the AWS config does not define, carry the fix the store's
    adapter wrote, and that is the one given (`v1-e29-t07`). An occurrence table a newer build
    stamped carries its own, which names both versions and the store (`v1-e34-t29`); in bucket mode,
    the one that names a new image for the cloud run rather than the weekly agent (`v1-e40-t22`). A
    keychain that refused the token store carries the fix for its cause (`v1-e34-t33`): the cloud
    run's token is in Secrets Manager, so only a run on this Mac meets one. A missing caselist_token
    carries the login outside bucket mode and nothing in it (`v1-e34-t35`): the cloud run's token is
    the secret the Wednesday login renews, which no login on this machine puts right, so its notice
    stays as it was. An unreadable caselist_token carries the logout and then the login outside bucket
    mode, and nothing in it, for the same reason (`v1-e34-t36`).

    In bucket mode a refused read of the caselist_token secret carries the escalation to the PM
    (:data:`CLOUD_REFUSED_TOKEN_SECRET_CURE`, `v1-e40-t50`): no retry and no login cures it. On the Mac it
    is the bucket's refusal it has always been.

    Public because the run monitor asks the same question of an error that ended a run before any
    stage could record it (`v1-e34-t19`): that run's notification carries the same fix.
    """
    if bucket_mode and refused_its_token_secret(error):
        return CLOUD_REFUSED_TOKEN_SECRET_CURE
    if isinstance(error, LocalStoreAccessDenied):
        return (
            f"This machine refused {error.resource}: check that this user can read and write it, "
            "under the environment's data directory (storage.data_dir). It is a permission on "
            "this machine, not the AWS session."
        )
    if isinstance(error, StoreAccessDenied) and error.hint:
        return f"The bucket refused {error.operation}: {error.hint}."
    if isinstance(error, StoreProfileNotConfigured) and error.hint:
        return f"The bucket was never reached: {error.hint}."
    if isinstance(error, PendingWorkUnreadable):
        return _UNREADABLE_PENDING_WORK_FIX
    if isinstance(error, NewerFingerprintTable):
        return error.cloud_fix if bucket_mode else error.fix
    if isinstance(error, KeychainFailure):
        return error.hint
    if isinstance(error, RecentRunRecorded):
        # The run it found and the cure, a hand run (`v1-e40-t44`, the PM's ruling 4).
        return error.hint
    if isinstance(error, CaselistTokenMissing) and not bucket_mode:
        return _TOKEN_MISSING_ON_THIS_MACHINE_FIX
    if reported_error_code(error) == TOKEN_UNREADABLE_CODE and not bucket_mode:
        return _TOKEN_UNREADABLE_ON_THIS_MACHINE_FIX
    return None


def _named_directories(*directories: tuple[Path, str]) -> tuple[tuple[str, str], ...]:
    """Each directory's path, as given and with links resolved, beside its name; longest path first.

    Longest first so that an inbox inside the data directory is named as the inbox.
    """
    named: dict[str, str] = {}
    for directory, name in directories:
        for spelling in (str(directory), str(directory.resolve())):
            named.setdefault(spelling, name)
    return tuple(sorted(named.items(), key=lambda one: len(one[0]), reverse=True))


def _imported_by(plan: SyncPlan) -> tuple[tuple[str, ...], int]:
    """What a run of `plan` would import: weeklies by caselist and date, and how many camp downloads.

    A dry run says these would leave the inbox too, once imported and confirmed; it cannot say
    whether the import and the publish would succeed, so it does not count them as removed.
    """
    would_import = (SelectionDecision.DOWNLOAD, SelectionDecision.ALREADY_IN_INBOX)
    weeklies = tuple(
        f"{one.caselist} {full_archive_snapshot(one.archive_date)}"
        if one.kind is ArchiveKind.FULL
        else f"{one.caselist} {one.archive_date.isoformat()}"
        for one in sorted(
            plan.archives,
            key=lambda one: (one.caselist, one.kind is ArchiveKind.FULL, one.archive_date or date.min),
        )
        if one.decision in would_import and one.archive_date is not None
    )
    return weeklies, sum(1 for one in plan.openev if one.decision in would_import)


def _is_daily_limiter(limited: ProviderRateLimited) -> bool:
    """Whether a rate limit means "not today" rather than "in a moment"."""
    wait = limited.retry_after_seconds
    return wait is not None and wait >= SKIP_TODAY_SECONDS


def _openev_event_of(file: OpenEvFile, configured: Event | None) -> Event | None:
    """The event a camp file belongs to: what its own tags say, or what the run was configured with.

    A tag is read only when it is exactly one of the events the domain knows. Anything else is not
    a guess this makes: a camp file filed under the wrong event would be counted in the wrong
    release manifest for the rest of the season.
    """
    for tag in file.tags:
        for event in Event:
            if tag.strip().upper() == str(event).upper():
                return event
    return configured


@dataclass(frozen=True, slots=True)
class _RecordedOpenEv:
    """What one OpenEv release manifest records: member paths and bytes, and the downloads they came from."""

    paths: frozenset[str]
    stored_digests: frozenset[str]
    download_digests: frozenset[str]
    digests_named_by_id: Mapping[int, frozenset[str]] = field(
        default_factory=lambda: dict[int, frozenset[str]]()
    )
    """The bytes of the rows whose file name says which OpenEv id they came from (`openev-<id>-…`).

    What a revision's old rows hold, for the removed-path hold to ask the list about (`v1-e34-t08`).
    """


_STORED_CLASSIFICATION_NAMES: Final = frozenset(str(one) for one in STORED_CLASSIFICATIONS)


class _SuppressionReadOnce:
    """The suppression list as one selection reads it: at most once, and only if a decision needs it.

    Most runs list no camp file the manifest has lost track of, and those never read the list. A
    list that cannot be read — the bucket's copy refused, or a torn line; an expired session falls
    back to this machine's copy before it gets here — is `None` here, logged once, and the
    decisions that need it say so (see :meth:`CaselistSyncService._judge_unrecorded`); the
    selection itself does not fail.
    """

    def __init__(self, suppression: SuppressionList) -> None:
        self._suppression = suppression
        self._read = False
        self._state: SuppressionState | None = None

    async def state(self) -> SuppressionState | None:
        if not self._read:
            self._read = True
            try:
                self._state = await load_suppression_state(self._suppression)
            except (DomainError, OSError) as unreadable:
                logger.warning(
                    "caselist sync: the suppression list could not be read (%s), so no camp file "
                    "this machine has fetched before is fetched this run",
                    type(unreadable).__name__,
                )
        return self._state


def _sha256_label(digest: str) -> str:
    """`sha256 <first 12 hex>`: how a summary names a file it may not name by its file name (`v1-e34-t11`)."""
    return f"sha256 {digest[:12]}"


def _path_digest(path: str) -> str:
    """The SHA-256 of an OpenEv file's upstream path: what the delivery record keeps instead of it."""
    return hashlib.sha256(path.encode("utf-8")).hexdigest()


_OPENEV_INBOX_PREFIX: Final = OPENEV_INBOX_PREFIX
"""What the sync puts in front of a camp file's name (`openev_inbox_name`), and which file it was."""


_WEEKLY_INBOX_NAME: Final = re.compile(
    r"^(?P<caselist>[a-z]+[0-9]{2})-weekly-(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})\.zip$"
)
"""`<slug>-weekly-<date>.zip`, as `caselist pull` names a weekly archive (the site's own name)."""

_CASELIST_SLUG: Final = re.compile(CASELIST_SLUG_PATTERN)


def weekly_archive_of_inbox_name(name: str) -> tuple[str, date] | None:
    """The caselist and week an inbox file was downloaded as (`<slug>-weekly-<date>.zip`), or `None`."""
    weekly = _WEEKLY_INBOX_NAME.match(name)
    if weekly is None or _CASELIST_SLUG.match(weekly["caselist"]) is None:
        return None
    try:
        return weekly["caselist"], date.fromisoformat(weekly["date"])
    except ValueError:
        return None


_FULL_ARCHIVE_INBOX_NAME: Final = re.compile(
    r"^(?P<caselist>[a-z]+[0-9]{2})-all-(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})\.zip$"
)
"""`<slug>-all-<date>.zip`, as `caselist pull` names a complete archive (the site's own name)."""


def full_archive_of_inbox_name(name: str) -> tuple[str, date] | None:
    """The caselist and date an inbox file was downloaded as a complete archive, or `None`."""
    full = _FULL_ARCHIVE_INBOX_NAME.match(name)
    if full is None or _CASELIST_SLUG.match(full["caselist"]) is None:
        return None
    try:
        return full["caselist"], date.fromisoformat(full["date"])
    except ValueError:
        return None


def inbox_files(directory: Path) -> list[Path]:
    """Every regular file under the inbox, by name: not `.partial/`, not dot files, not links.

    What a removal purges (`v1-e30-t09`) and what the retention stage judges, so the two see the
    same files. `.partial/` holds downloads in progress and a dot directory a removal's staged
    rewrite; neither is a download.
    """
    if not directory.is_dir():
        return []
    found: list[Path] = []
    for current, directories, filenames in os.walk(directory, followlinks=False):
        here = Path(current)
        directories[:] = sorted(
            one for one in directories if not one.startswith(".") and one != INBOX_PARTIAL_DIRECTORY
        )
        for filename in sorted(filenames):
            path = here / filename
            if not filename.startswith(".") and path.is_file() and not path.is_symlink():
                found.append(path)
    return found


_PATH_SEPARATORS: Final = re.compile(r"[\\/]+")
_NOT_A_NAME_CHARACTER: Final = re.compile(r"[\W_]+")


def _comparable_components(path: str) -> tuple[str, ...]:
    """A path's components as names rather than spellings: case, spacing and punctuation aside.

    `Tamarack/TSF-Estuary Solvency Advocate.docx`, as imported by hand, and
    `openev-512-TSF-Estuary_Solvency_Advocate.docx`, as the sync names it once its prefix is off,
    end in the same component.
    """
    return tuple(
        comparable
        for part in _PATH_SEPARATORS.split(path)
        if (comparable := _NOT_A_NAME_CHARACTER.sub("_", part.casefold()).strip("_"))
    )


def camp_path_of_manifest_row(path: str) -> tuple[int | None, tuple[str, ...]]:
    """The OpenEv id a release-manifest row names, if it names one, and its camp path as names.

    A row the sync wrote is named `openev-<id>-<file name>`. With that prefix off, what is left is
    compared as names, component by component (:func:`_comparable_components`): the same for every
    upload of one camp file, whichever id it was given. This is how a revision is matched to the
    row it revises (:func:`_match_listed_openev`, `v1-e34-t08`), and how a removal finds a later
    upload at a removed camp file's path among a release's rows (`v1-e30-t11`). A row that names no
    id, a hand import, cannot say which upload it came from.
    """
    *folders, name = _PATH_SEPARATORS.split(path)
    prefixed = _OPENEV_INBOX_PREFIX.match(name)
    if prefixed is None:
        return None, _comparable_components(path)
    return int(prefixed.group(1)), _comparable_components("/".join([*folders, name[prefixed.end() :]]))


@dataclass(frozen=True, slots=True)
class _ReleaseMatch:
    """What a release manifest's rows say about the release's listed camp files."""

    held: frozenset[int]
    """Recorded already, however they were imported: not fetched again."""

    revisions: Mapping[int, frozenset[int]]
    """Listed files at the path of rows naming an id listed nowhere, each with those ids.

    A file in :attr:`held` may be here too, when another row holds it; the selection asks `held`
    first, so it is held.
    """


def _match_listed_openev(
    listed: Sequence[OpenEvFile], recorded_paths: Iterable[str], *, listed_anywhere: frozenset[int]
) -> _ReleaseMatch:
    """Which listed camp files a release manifest already records, and which revise one it records.

    A recorded path names a listed file in one of two ways:

    * **By id.** A file name starting `openev-<id>-` is one the sync downloaded, or a copy of one,
      and `<id>` says which.
    * **By path.** Compared component by component from the file name up with each listed file's
      own path, the listed file sharing the longest tail is the one recorded — provided no other
      listed file shares a tail as long. A tie decides nothing: two camps' `Topicality.docx`
      imported without its folder could be either, and a wrong guess would leave a camp file the
      store does not hold undownloaded for good. Both are fetched instead, and the one already held
      costs a download and a `DUPLICATE` row.

    A path matched only by path holds the file, with one exception (`v1-e34-t08`): a row that names
    its own id, where that id is listed nowhere upstream (`listed_anywhere`, the whole listing, not
    this release's part of it). OpenEv changes a file only by deleting it and uploading it again,
    so that row is an old version, and the listed file at its path is its **revision**: not held.
    A row that names no id, a hand import, cannot say which upload it came from, and still holds
    the file at its path; so does a row whose id is still listed. A file any row holds is held,
    whatever else is at its path: the selection asks :attr:`_ReleaseMatch.held` first.
    """
    ids = {file.openev_id for file in listed}
    by_name: dict[str, list[tuple[int, tuple[str, ...]]]] = {}
    for file in listed:
        components = _comparable_components(file.path)
        if components:
            by_name.setdefault(components[-1], []).append((file.openev_id, components))
    held: set[int] = set()
    revised: dict[int, set[int]] = {}
    for path in recorded_paths:
        named, components = camp_path_of_manifest_row(path)
        if named is not None and named in ids:
            held.add(named)
            continue
        if not components:
            continue
        shared = [
            (_shared_tail(components, candidate), openev_id)
            for openev_id, candidate in by_name.get(components[-1], [])
        ]
        longest = max((length for length, _ in shared), default=0)
        winners = [openev_id for length, openev_id in shared if length == longest]
        if len(winners) != 1:
            continue
        if named is not None and named not in listed_anywhere:
            revised.setdefault(winners[0], set()).add(named)
        else:
            held.add(winners[0])
    return _ReleaseMatch(
        held=frozenset(held),
        revisions={new: frozenset(old) for new, old in revised.items()},
    )


def _shared_tail(one: tuple[str, ...], other: tuple[str, ...]) -> int:
    """How many trailing components two paths have in common."""
    shared = 0
    for left, right in zip(reversed(one), reversed(other), strict=False):
        if left != right:
            break
        shared += 1
    return shared


_DIGEST_CHUNK_BYTES: Final = 1024 * 1024


def _digest_of(path: Path) -> str | None:
    """The SHA-256 of a file's bytes, or `None` when it cannot be read."""
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(_DIGEST_CHUNK_BYTES), b""):
                digest.update(chunk)
    except OSError:
        return None
    return digest.hexdigest()


def _size_of(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def _inbox_file(path: Path) -> DownloadedFile:
    """A file an earlier run left in the inbox, described the way its download was."""
    try:
        size = path.stat().st_size
    except OSError:
        size = 0
    digest = _digest_of(path) if size else None
    if digest is None:
        raise UnreadableArchive(path.name, "the file in the inbox is empty or could not be read")
    return DownloadedFile(
        path=path, sha256=digest, byte_size=size, source_name=path.name, already_present=True
    )


def _entries_of(read: ArchiveReader, archive: Path) -> Iterable[ArchiveEntry]:
    """A weekly or complete archive's entries, an `OSError` while reading it being the archive's own.

    An archive in the inbox that the operating system will not open, or that fails part-way through
    a read, is an archive that cannot be read: the code :func:`_inbox_file` already gives a download
    whose bytes cannot be hashed, and the one the runbook has the operator's answer for. Translated
    here, around the reader alone, so that an `OSError` from anything else an import does (a full
    disk under the blob store, say) is not mistaken for it. The reason gives the error's class and
    never its message, which quotes the path (`v1-e34-t19`).

    The reader is called here and now, as it always was, so one that refuses an archive outright
    still does so before the import starts; only the reading that follows is deferred.
    """
    try:
        entries = read(archive)
    except OSError as unreadable:
        raise _unreadable_in_the_inbox(archive, unreadable) from unreadable
    return _reading(entries, archive)


def archive_entries(read: ArchiveReader, archive: Path) -> Iterable[ArchiveEntry]:
    """A weekly or complete archive's entries, read as a pull reads them: `caselist backfile-import`'s too."""
    return _entries_of(read, archive)


def _reading(entries: Iterable[ArchiveEntry], archive: Path) -> Iterator[ArchiveEntry]:
    try:
        yield from entries
    except OSError as unreadable:
        raise _unreadable_in_the_inbox(archive, unreadable) from unreadable


def _unreadable_in_the_inbox(archive: Path, unreadable: OSError) -> UnreadableArchive:
    """By the error's class and errno (:func:`~debate_core.application.errors.reported_error_message`),
    never its text, which quotes the path; a camp download's name is replaced by its stage."""
    return UnreadableArchive(
        archive.name, f"the file in the inbox could not be read ({reported_error_message(unreadable)})"
    )


def _parsed_date(value: str) -> date | None:
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


class UnknownSyncEvent(DomainError):
    """A caselist whose event this build does not know, so its archive cannot be imported.

    Not a guess: the event decides whether `Aff` or `Pro` is a legal side, and filing a whole
    archive under the wrong one is worse than importing nothing and saying so.
    """

    def __init__(self, caselist: str) -> None:
        self.caselist = caselist
        super().__init__(
            f"this build does not know which event {caselist!r} debates, so `caselist pull` cannot "
            "import its archive; add the slug prefix to the table in debate_cli.caselist_events"
        )


class UndatedArchive(DomainError):
    """An archive with no date reached the importer, which files snapshots by date."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"{name} carries no archive date, so it cannot be filed as a snapshot")


def _log_summary(summary: RunSummary) -> None:
    """Counts, slugs and dates. No path, no school, no team code, no token (policy rule 4)."""
    retention = summary.inbox_retention if not summary.dry_run else None
    logger.info(
        "caselist sync run",
        extra={
            "run_id": summary.run_id,
            "dry_run": summary.dry_run,
            "succeeded": summary.succeeded,
            "caselists": list(summary.caselists),
            "archives_seen": summary.archives_seen,
            "archives_downloaded": summary.archives_downloaded,
            "openev_downloaded": summary.openev_downloaded,
            "files_imported": summary.files_imported,
            "blobs_stored": summary.blobs_stored,
            "objects_published": summary.objects_published,
            "pending_publish": len(summary.pending_publish),
            "inbox_files_removed": len(retention.removed) if retention is not None else 0,
            "inbox_bytes_freed": retention.bytes_freed if retention is not None else 0,
            "duration_seconds": round(summary.duration_seconds, 3),
            "stages": {str(record.stage): str(record.outcome) for record in summary.stages},
        },
    )
