<!-- docs-index: Publishing a caselist's landscape report from the weeks the cloud run pulled: restore a copy, parse it, dry run, publish, delete the copy -->
# A landscape report from the cloud run's weeks

Since the cutover (2026-10-27) the weekly caselist run is the cloud task, and the weeks it pulls are in
the dev bucket. Your dev data directory (`~/.debate-research/dev`) stops at this Mac's last pull, so a
report run over it alone reads "through 2026-10-20" whatever the cloud has pulled since. This runbook
publishes a caselist's landscape report from the newest week (`v1-e40-t17`, the PM's ruling of
2026-10-30):

1. restore a copy of the run's state from the dev bucket, with the caselist's raw sources;
2. parse the copy with this build, into the copy;
3. dry run the report over the copy, and read its counts;
4. publish it;
5. delete the copy.

**What lives where.** `landscape report --restored-copy <copy>` reads the caselist's cards from the
copy: its manifests, its parsed store, its suppression list, the cloud run's log and the raw sources.
Since `v1-e40-t19` the weekly cloud run builds the reports itself, and the landscape's state is the dev
bucket's: each caselist's classification cache, scan acceptances, review queue and placements listing,
under `reports/sync/landscape/` (the PM's ruling of 2026-11-25). Once the bucket is seeded (see
[The weekly stage and its state](#the-weekly-stage-and-its-state)), a report from a copy restores that
state into your dev data directory first, and a publish saves it back under the run lock, so the hand
path and the weekly run keep one cache. Before the seed it reads and writes your data directory's state
alone, as it always has, and saves none to the bucket: only the seed does that. Everything else stays in
your dev data directory: the plan-text and analytic-text caches, the model cassettes, the model usage
log that dev's budget is counted from, and the bundle under `reports/landscape/`. So a card classified
once is never classified again because a copy went away. `--json` says what the report did with the
bucket's state in `bucket_state`: `seeded`, the cache entries restored and saved, and the files saved.

**This runbook is now for a week the weekly stage did not publish**: one it held for scan hits no
acceptance covers, one it failed, or one it skipped. The run's details and its alert email say which,
with counts only.

**When.** Never on a Wednesday, the cloud run's day, and never while the run lock is held: the restore
and the publish both take the dev run lock, and stop with `RUN_LOCK_HELD` while a run holds it. Every
block below refuses a Wednesday. Thursday after the run has recorded, or any later day, is the time.

**What refuses what.** In dev, which is in bucket mode, `landscape report --publish` without
`--restored-copy` is refused with `PUBLISH_NEEDS_A_RESTORED_COPY`: the data directory's newest snapshot
is not the newest week. A report over a copy whose newest parsed directory is not this build's parser
version is refused with `PARSED_VERSION_NOT_IN_STORE`, which is what step 2 is for. A `--restored-copy`
naming the data directory, a directory inside it or holding it, or one inside a checkout is refused with
`RESTORED_COPY_REFUSED`. One naming a directory with no `debate-research-restored-copy.json` at its root,
the marker `caselist restore-run-state` writes in every copy it makes, is refused with
`RESTORED_COPY_UNMARKED` before anything is read or locked (`v1-e40-t23`): restore the copy again with
step 1.

**Run it from the checkout until a newer build is installed** (`v1-e32-t67`). A build from before that
task refuses the checkout's `topics.yaml`, whose military AI entries hold a key it does not know. So for
every caselist, not only hsld26, put `cd "$CFG/../.."` in place of `cd "$HOME"` and `uv run debate-research`
in place of `debate-research` in the blocks of steps 1 to 4, from the checkout pulled up to date on `dev`.
Once the installed build carries `v1-e32-t67`, run them as written.

**One caselist per pass, in one terminal window**, which keeps `CASELIST`, `COPY` and `CFG` from the first
block to the last. The output files under `/tmp` hold counts, except the scan's lines, which can name a school
or a team: those are for your terminal only, and the last block deletes the files.

## Before you start

The build on this Mac must be a dev release carrying `v1-e40-t17`. An installed build carries no landscape
configuration (`config/landscape/`: the topics, the taxonomies, the plan and analytic texts), so steps 3
and 4 name it with `--config-dir "$CFG"`, from your checkout on `dev`. Without it the report stops with
`Invalid value for --config-dir` (exit `2`) before it reads or writes anything, as the first proof run
found on 2026-10-30. Pull that checkout first, with `git -C <checkout> pull --ff-only`, so its
configuration is dev's. Set the caselist, then check the build, the configuration, the day and the room:

**Operator command** (expected runtime a few seconds)
Where: your Mac, in a new terminal window
```bash
CASELIST=hspolicy26
COPY="$HOME/.debate-research/landscape-copy-${CASELIST}"
CFG="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence/config/landscape"
debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
debate-research landscape report --help | grep -c -- '--restored-copy'
git -C "$CFG" rev-parse --abbrev-ref HEAD
grep -c -E "caselist: ${CASELIST}\$" "$CFG/topics.yaml"
date +%A
df -g "$HOME" | awk 'NR == 2 { print $4 " GB free" }'
```
Success looks like a tag of the release carrying `v1-e40-t17` or later, then a count of 1 or more,
`dev`, a count of `1` (the caselist has a topic in the checkout's `topics.yaml`), a day that is not
Wednesday, and 15 GB free or more. A count of `0` means the build is older: install a
newer dev release first. The copy needs about 6 GB for hspolicy26: its raw sources (1.1 GB through
2026-10-20, measured from the manifests, plus the cloud's weeks) and the parsed store step 2 writes
(the data directory's hspolicy26 parsed store is 4.0 GB).

## 1. Restore the copy, with the caselist's raw sources

The block refuses a Wednesday, a shell with a `DEBATE_` override, a pull running on this Mac and a copy
that exists already. Then it signs in to dev and restores, holding the dev run lock while it reads. It
fetches every raw source of the caselist the restored manifests name (no `--snapshot`), each checked
against its digest, because a report re-reads the quoted texts from their sources on every run.

**Operator command** (expected runtime ~3 to 10 min: 1.1 GB of hspolicy26 sources through 2026-10-20 in
3,869 objects, plus the cloud's weeks; the cutover's restore moved 9.1 GB in about 4.5 minutes on this
Mac, so most of the time is the number of objects, not their size)
Where: your Mac, in the window that set `CASELIST` and `COPY`
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -fl 'debate-research( --json)? caselist pull'; then echo "STOP: a caselist pull is running (above)"; elif [ -e "$COPY" ]; then echo "STOP: ${COPY} exists already"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && caffeinate -i env DEBATE_ENV=dev debate-research --json caselist restore-run-state --into "$COPY" --caselist "$CASELIST" --with-sources > /tmp/landscape-restore.json; echo "exit $?"; grep -oE '"(manifests|parsed_version|parsed_objects|named|fetched|fetched_bytes|suppressed)": ("[^"]*"|[0-9]+)|"code": "[A-Z_]+"' /tmp/landscape-restore.json; fi
```
Before it fetches it prints `Fetching <n> raw source(s), <bytes> bytes, that <m> restored manifest(s)
name; <s> skipped as the suppression list holds them.` Success looks like `exit 0`, then
`"parsed_version": "2026.11.03-docx-9"` (this build's), and `"fetched"` equal to `"named"` less
`"suppressed"`, above zero.

`"parsed_objects"` above zero is expected from the 2026-11-11 run on, which publishes the parsed store
of `2026.11.03-docx-9` to the dev bucket; step 2 then parses only what the copy lacks. `0` means this
build's version is not in the bucket yet (a restore brings back only this build's version), and step 2
parses the whole caselist.

A stop says the directory is not a copy to publish from. Delete it with step 5 before anything else, and:

* `RUN_LOCK_HELD`: a cloud run holds the lock; wait for it to record, then run step 1 again.
* `RESTORED_SOURCES_INCOMPLETE`: a source a manifest names is neither in the bucket nor suppressed. Tell
  the PM, with the file; do not go on.
* `TOO_LITTLE_ROOM_FOR_SOURCES`: make room, then run step 1 again.

## 2. Parse the copy with this build, into the copy

`landscape report` reads the parsed store of this build's parser version. `caselist parse` writes it,
and the parsed store's card statistics, into the data directory it runs over. So this one command runs
with `DEBATE_STORAGE__DATA_DIR` naming the copy, set by `env` for that command alone, and never with
`--publish`: it writes nothing in your dev data directory and nothing to any bucket. It is the only
place in this runbook where that variable is set. First its dry run, which writes nothing:

**Operator command** (expected runtime under a minute)
Where: your Mac, in the same window
```bash
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; else cd "$HOME" && env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json caselist parse --caselist "$CASELIST" --dry-run > /tmp/landscape-parse-dry-run.json; echo "exit $?"; grep -oE '"(version|parser_version|sources|skipped|suppressed|to_parse)": ("[^"]*"|[0-9]+)|"code": "[A-Z_]+"' /tmp/landscape-parse-dry-run.json; fi
```
Success looks like `exit 0`, `"parser_version": "2026.11.03-docx-9"`, and `"sources"` above zero. With
`"parsed_objects": 0` in step 1, `"to_parse"` equals `"sources"`; with a restored directory, it is
what that directory lacks, and `0` means the copy is parsed already: go to step 3.
`"parser_version": "2026.10.27-docx-7"` or older means the build is older than the parser bump: stop, delete the
copy, and install a newer release.

Then the parse, under `caffeinate`:

**Operator command** (expected runtime ~16 to 20 min for hspolicy26 from nothing: 4,342 sources took
981 s on 2026-10-30, `v1-e40-t17`'s proof run, against 611 to 747 s for 2,657 sources in October
(`docs/data/caselist-parse-report.md`); much less when step 1 restored a directory)
Where: your Mac, in the same window
```bash
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; else cd "$HOME" && caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" debate-research --json caselist parse --caselist "$CASELIST" > /tmp/landscape-parse.json; echo "exit $?"; grep -oE '"(version|attempted|parsed|cards|failure_rate|threshold_exceeded|elapsed_seconds)": ("[^"]*"|[0-9.]+|true|false)|"code": "[A-Z_]+"' /tmp/landscape-parse.json; fi
```
Success looks like `exit 0`, `"version"` starting `2026.11.03-docx-9`, `"parsed"` and `"cards"` above
zero, and `"threshold_exceeded": false`. `PARSE_FAILURE_RATE_EXCEEDED` (exit `1`): stop and send the PM
the file, which holds counts only.

## 3. The dry run, and its counts

The report over the copy, writing nothing but the plan-text and analytic-text caches, in your data
directory (`v1-e32-t30`): not the classification cache, not the review queue, not the bundle, not the
bucket, and nothing in the copy. It signs in to dev, because it asks the bucket which files would go up, and it
says how many cards it would ask the model about.
With `--model-mode none` that is 0, and it asks none.

**Operator command** (expected runtime ~5 to 12 min the first time this build reports the caselist, a
few minutes after: the plan-text and analytic-text caches hold only `2026.10.20-docx-6` readings, or
readings of older rules (a rules bump such as `v1-e32-t35`'s `analytic-texts-3`), so
the first report on this build reads every on-topic source again, and the dry run keeps what it read in
those two caches for step 4 (a build before `v1-e32-t30` keeps none of it); the analytic texts' first
fill took 551 s on 2026-10-24)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && caffeinate -i env DEBATE_ENV=dev debate-research --json landscape report --caselist "$CASELIST" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --publish --dry-run > /tmp/landscape-dry-run.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; c = d.get("counts") or {}; m = (d.get("classification") or {}).get("model") or {}; s = d.get("scan") or {}; print("code", (e.get("error") or {}).get("code")); print("snapshot", d.get("snapshot"), "parsed_version", d.get("parsed_version"), "stale", (d.get("staleness") or {}).get("stale")); print("sources", c.get("sources"), "cards", c.get("cards"), "counted", c.get("cards_counted"), "positions", c.get("positions")); print("would_ask", m.get("would_ask"), "held_back", m.get("held_back"), "model_calls", d.get("model_calls")); print("scan_hits", len(s.get("hits") or []), "not_yet_accepted", s.get("not_yet_accepted"), "digest", s.get("digest")); print("scan_exempted_lines", sum(one.get("lines") or 0 for one in s.get("exempted") or [])); print("planned", [one["action"] for one in (d.get("publish") or {}).get("planned") or []]); t = d.get("text_caches") or {}; print("text_caches_read", [(t.get(k) or {}).get("read") for k in ("plan_texts", "analytic_texts")]); print("topic", d.get("topic_id"), d.get("taxonomy_version"), "other_topic_files", d.get("other_topic_files")); p = d.get("pages") or {}; print("pages_checked", p.get("checked"), "pages_over_budget", len(p.get("over_budget") or []), "largest_page", (p.get("largest") or {}).get("kind"), (p.get("largest") or {}).get("bytes"), "largest_position_page", (p.get("largest_position") or {}).get("bytes"), "budget", p.get("budget"))' /tmp/landscape-dry-run.json; fi
```
Success looks like:

* `exit 0` and `code None`;
* `snapshot` the newest week the cloud imported (later than `2026-10-20`), and `parsed_version`
  starting `2026.11.03-docx-9`;
* `stale False`;
* `sources`, `cards` and `counted` above zero;
* `would_ask 0`, `held_back 0` and `model_calls 0`;
* `scan_exempted_lines`: how many of the report's own fixed lines the scan passed over (`v1-e32-t60`),
  a count the PM records each week; `0` from a build before it;
* `not_yet_accepted 0`, and `planned` eight entries (seven from a build before `v1-e32-t54`), each
  `UPLOAD` or `UNCHANGED`;
* `text_caches_read` two numbers, above zero the first time this build reports the caselist (`[None,
  None]` from a build before `v1-e32-t30`);
* `topic` the topic you expect with its taxonomy version, and `other_topic_files` (`v1-e32-t67`): how many
  files an early tournament's entry had read, set apart as the other topic's, or kept with both topics'
  words or neither's. `None` for a caselist whose topic has no such entry;
* `pages_checked` above zero and `pages_over_budget 0` (`v1-e32-t57`): no page the pilot cuts from
  `schools.md` reaches ADR-0019's `budget 153600` bytes. `largest_page` is the largest page's kind and
  bytes and `largest_position_page` the largest position page's bytes, which the PM records each week.
  A build before `v1-e32-t57` prints `pages_checked None`. From `v1-e32-t71` on, a position past 115,200
  bytes is cut into pages at or under that, and each is measured as the site sends it, so
  `pages_checked` counts every one and `largest_position_page` stays at or under 115,200.

**Send the PM these lines** before the publish. They hold counts only. **Stop** on:

* `PARSED_VERSION_NOT_IN_STORE` (exit `2`): step 2 did not parse the copy. Run it.
* a `snapshot` of `2026-10-20` or earlier: the copy is not the cloud's newest week. Tell the PM.
* `stale True`: the cloud run's last record failed, or the week is old. Run the same command without
  `--json` and read the line that starts `STALE:`; tell the PM.
* `not_yet_accepted` above zero: the scan found lines no earlier publish accepted. Read them with the
  next block; they are for this terminal only, never for a report, a document, an issue or a commit.
* `pages_over_budget` above zero: a landscape page would send ADR-0019's budget or more, and the
  publish would publish it all the same (the PM's ruling of 2026-11-07). Send the PM the
  `pages_over_budget` line, which holds counts and bytes only, and do not publish until the PM says.
  The pages' names can be a school or a team code: read them with the block after the scan's, for this
  terminal only. **An older run image can still name a position page that the site no longer sends**: an
  image from before `v1-e32-t71` measures each position as one page, while the site, once deployed with
  that task, cuts the same `schools.md` into several. When every page named is a position's and the image
  is that old, it is harmless, holds nothing, and ends with the next image. Say so to the PM with the line.

**Operator command** (expected runtime a second)
Where: your Mac, in the same window, only when `not_yet_accepted` is above zero
```bash
python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; [print(h["file"], h["line"], h["kind"], h["text"]) for h in (d.get("scan") or {}).get("hits") or []]' /tmp/landscape-dry-run.json
```
It prints every hit, the ones accepted before among them. If no line names a team, publish with the
digest the dry run printed, in step 4's second block. If one does, stop and tell the PM that a hit names
a team, without the line.

**Operator command** (expected runtime a second)
Where: your Mac, in the same window, only when `pages_over_budget` is above zero
```bash
python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; [print(p["kind"], p["school"] or "", p["page"], p["bytes"]) for p in (d.get("pages") or {}).get("over_budget") or []]' /tmp/landscape-dry-run.json
```
It prints each page over the budget: its kind, a team's school, its heading and its bytes. These name
schools and team codes, so they are for this terminal only. Tell the PM only the kinds and bytes.

**A model run** (`v1-e32-t06`'s LD report, never hspolicy26's proof): steps 3 and 4 run from the
checkout `CFG` sits in, pulled up to date on `dev` with the caselist's taxonomy. In each of their
blocks, put `cd "$CFG/../.."` in place of `cd "$HOME"`, `uv run debate-research` in place of
`debate-research`, and `--model-mode live` in place of `--model-mode none`. The model stage reads its
prompt from the checkout's `prompts/` and refuses a run outside a checkout, so neither the installed
build nor a block run from `$HOME` can ask the model. Then `would_ask` is the number of cards the
publish would send to the model and
`held_back` the number over `--max-model-items` left for a later run. The PM reads both before the
publish block runs.

## Before replacing a report on another topic

A bundle is stored by caselist and snapshot, not by topic. When `topics.yaml` moves a snapshot to another
topic, publishing it writes over the report the old topic had. hsld26's 2026-12-22 is one: the weekly run
of 2026-12-23 may have published it on de-extinction, and `v1-e32-t67` puts it on military AI. Before the
first publish on the new topic, this block says whether the dev bucket holds a report of that week and, if
it does, saves the whole bundle. It only reads the bucket.

**Where the saved copy goes.** In your dev data directory, as a bundle under a date the caselist has no
snapshot of: here `reports/landscape/hsld26/2026-12-21/`, the old topic's last day. The copy names schools
and team codes, so it stays out of the repository. A removal and the
[annual purge](annual-purge.md#step-2--landscape-school-views) both read every bundle under
`reports/landscape/` whose directory is a date, and delete its school views with the others. Do not rename
the directory or add a file to it: either one stops both of them.

**Operator command** (expected runtime under a minute; reads the bucket, writes only the saved copy)
Where: your Mac, in the window that set `CASELIST`
```bash
OLD_WEEK=2026-12-22
SAVED="$HOME/.debate-research/dev/reports/landscape/${CASELIST}/2026-12-21"
BUCKET=debate-dev-evidence-a7508de8
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif [ -z "$CASELIST" ]; then echo "STOP: set CASELIST"; elif [ -e "$SAVED" ]; then echo "STOP: ${SAVED} exists already"; elif ! aws sso login --profile debate-dev-evidence; then echo "STOP: the sign-in failed"; elif ! FOUND=$(aws s3api list-objects-v2 --no-cli-pager --profile debate-dev-evidence --bucket "$BUCKET" --prefix "reports/landscape/${CASELIST}/${OLD_WEEK}/" --query 'length(Contents || `[]`)' --output text); then echo "STOP: the bucket could not be listed"; elif [ "$FOUND" = 0 ]; then echo "NO OLDER REPORT of ${OLD_WEEK}: nothing to save"; elif mkdir -p "$SAVED" && aws s3 cp --recursive --only-show-errors --profile debate-dev-evidence "s3://${BUCKET}/reports/landscape/${CASELIST}/${OLD_WEEK}/" "$SAVED/"; then echo "SAVED $(find "$SAVED" -type f | wc -l | tr -d ' ') of ${FOUND} file(s)"; grep -E '^\| (Topic|Taxonomy version|Snapshot) \|' "$SAVED/report.md"; else echo "STOP: the copy failed; delete ${SAVED} and run this again"; fi
```
Success is one of two endings. `NO OLDER REPORT` means there is nothing to save. `SAVED 8 of 8 file(s)`, the
two numbers equal, is followed by the old report's snapshot, topic and taxonomy version. Send the PM the
lines. On any `STOP`, or two different numbers, do not publish.

## 4. Publish

The same report, written to the data directory and uploaded to `reports/landscape/<caselist>/<snapshot>/`
in the dev bucket, under the dev run lock. Only after the PM has read the dry run's lines.

**Operator command** (expected runtime a few minutes with a build carrying `v1-e32-t30`: the dry run
filled the plan-text and analytic-text caches, so the publish parses no source again but the few holding
a text the report quotes; about as long as the dry run with a build before it)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && caffeinate -i env DEBATE_ENV=dev debate-research --json landscape report --caselist "$CASELIST" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --publish > /tmp/landscape-publish.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; p = d.get("publish") or {}; print("code", (e.get("error") or {}).get("code"), "cause", ((e.get("error") or {}).get("details") or {}).get("cause_code"), "retry_after", ((e.get("error") or {}).get("details") or {}).get("retry_after_seconds")); print("snapshot", d.get("snapshot"), "model_calls", d.get("model_calls"), "cards", (d.get("counts") or {}).get("cards")); print("uploaded", len(p.get("uploaded") or []), "unchanged", len(p.get("unchanged") or []), "refused", p.get("refused")); g = d.get("pages") or {}; print("pages_over_budget", len(g.get("over_budget") or []), "largest_page", (g.get("largest") or {}).get("kind"), (g.get("largest") or {}).get("bytes"), "largest_position_page", (g.get("largest_position") or {}).get("bytes"))' /tmp/landscape-publish.json; fi
```
Success looks like `exit 0`, `code None cause None retry_after None`, the dry run's `snapshot` and `cards`, `model_calls 0`, and
`uploaded` plus `unchanged` equal to 8 (7 from a build before `v1-e32-t54`), the dry run's
`pages_over_budget`, `largest_page` and `largest_position_page` (send the PM these, which it records),
with `uploaded` above zero
for a week not published before, and above zero the first time a build carrying `v1-e32-t54` publishes
a week published before it: `school_rounds.csv` is new, and `schools.md` holds the round lists.
`RUN_LOCK_HELD`: a run holds the lock; wait and run this block again. In a model run, `MODEL_STAGE_INTERRUPTED`
with exit `3` means the model was throttled or did not answer (`error.details.cause_code` says which): the
cards it answered are cached, so run the same block again later and it asks only about the rest
(`v1-e32-t32`). On exit `3`, wait the `retry_after_seconds` the block prints as `retry_after`, when it is
not `None`, and then run the same block again; Bedrock's
throttling states no wait today, so the key is usually absent (`v1-e32-t33`). The same code with exit
`1` is a refused call: stop and tell the PM. `landscape evaluate` exits the same way when its model stage
stops: `3` for a throttle or a model that did not answer, `1` for a refused call, both with
`MODEL_STAGE_INTERRUPTED`, and `1` with `EVALUATION_BELOW_BAR` for an evaluation that ran to the end
under the bar. `STORE_CREDENTIALS_EXPIRED`: run it
again, which signs in first. A scan refusal (exit `1`, `refused` naming the scan) means hits the dry run
did not show: read them as step 3 says, then the next block.

When the dry run found hits you read and accepted, set `DIGEST` to the digest it printed and publish with
it. It is accepted only while it is the digest of the hits this run finds:

**Operator command** (expected runtime as the block above)
Where: your Mac, in the same window
```bash
DIGEST=
if [ -z "$DIGEST" ]; then echo "STOP: set DIGEST to the dry run's digest"; elif [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif [ ! -d "$COPY" ]; then echo "STOP: no copy at ${COPY}"; elif [ ! -f "$CFG/topics.yaml" ]; then echo "STOP: no topics.yaml in ${CFG}"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && caffeinate -i env DEBATE_ENV=dev debate-research --json landscape report --caselist "$CASELIST" --restored-copy "$COPY" --config-dir "$CFG" --model-mode none --publish --accept-scan-hits "$DIGEST" > /tmp/landscape-publish.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or (e.get("error") or {}).get("details") or {}; p = d.get("publish") or {}; print("code", (e.get("error") or {}).get("code")); print("snapshot", d.get("snapshot"), "model_calls", d.get("model_calls")); print("uploaded", len(p.get("uploaded") or []), "unchanged", len(p.get("unchanged") or []), "refused", p.get("refused"), "accepted_now", (d.get("scan") or {}).get("accepted_now")); g = d.get("pages") or {}; print("pages_over_budget", len(g.get("over_budget") or []), "largest_page", (g.get("largest") or {}).get("kind"), (g.get("largest") or {}).get("bytes"), "largest_position_page", (g.get("largest_position") or {}).get("bytes"))' /tmp/landscape-publish.json; fi
```
Success is the block above's, with `accepted_now True`. The acceptance is recorded in your dev data
directory, so next week's publish stops only on new hits.

## 5. Delete the copy

After the publish, or after any stop. The copy holds raw disclosures that a removal does not reach, so it
is kept for the length of these steps and no longer
([data-use policy](../policies/caselist-data-use.md)). This also deletes this runbook's files under
`/tmp`, which can hold the scan's lines.

Then it looks for any restored copy left on this Mac, wherever it is, as the annual purge's
[step 1](annual-purge.md#step-1--no-working-copy-left-on-this-mac) does: by the marker,
`debate-research-restored-copy.json`, that `caselist restore-run-state` writes at the root of every copy
since `v1-e40-t21`, at any depth in your home folder and `/tmp`. The list never includes the dev or
prod data directory. The search walks your whole home folder: about a minute.

**Operator command** (expected runtime about a minute)
Where: your Mac, in the window that set `COPY`
```bash
case "$COPY" in "$HOME/.debate-research/landscape-copy-"*) rm -rf "$COPY" && echo "removed ${COPY}" ;; *) echo "STOP: ${COPY} is not a landscape copy" ;; esac
rm -f /tmp/landscape-restore.json /tmp/landscape-parse-dry-run.json /tmp/landscape-parse.json /tmp/landscape-dry-run.json /tmp/landscape-publish.json
find -H "$HOME" /tmp \( -path "$HOME/Library" -o -path "$HOME/.Trash" \) -prune -o -type f -name debate-research-restored-copy.json -print 2>/dev/null | sed 's|/debate-research-restored-copy.json$||' | grep -vxF -e "$HOME/.debate-research/dev" -e "$HOME/.debate-research/prod" | awk '{ print } END { print "restored copies: " NR }'
```
Success looks like `removed …`, then `restored copies: 0`: no restored copy is left on this Mac. A
directory listed above the count is a copy left behind: a landscape copy (its name starts
`landscape-copy-`) is deleted by setting `COPY` to it and running this block again; any other with the
deleting block of the runbook that restored it, as the annual purge's step 1 says.

## The weekly stage and its state

The weekly cloud run's landscape stage (`v1-e40-t19`) reports each caselist the run parsed to the end,
in bucket mode: it restores the caselist's state from the bucket, places with the deterministic matcher
and the coach's overrides only what the cache lacks, with no model, publishes the report when every scan
hit is accepted, and saves the state, the review queue and the placements listing back. It reads the
landscape configuration the run's image carries (`config/landscape/` but `released.yaml`), so the
coach's decisions and a taxonomy change reach it with the next image. `caselist runs` and the run's
details give each caselist's outcome, the taxonomy version and overrides digest it placed with, and its
counts.

It skips a caselist, with a reason, when nothing new was imported for it, when its parse did not finish
in the run, when `topics.yaml` puts its snapshot on no topic or on a topic with no taxonomy yet, and
every caselist until the bucket is seeded. `caselist.build_landscape_reports`, set by
`DEBATE_CASELIST__BUILD_LANDSCAPE_REPORTS` in the run task's environment, turns the stage off; that is
a Terraform change, on a day the PM names, never a Wednesday.

**A held week.** The alert says how many scan hits held the report, never a hit. Run steps 1 to 5
above for that caselist. Step 3's dry run lists the hits in your terminal; the publish with the digest
records the acceptance, and the save puts it in the bucket, so the next weekly run publishes past those
hits by itself.

### A week's phase seconds

Every cloud run starts on a fresh volume, so every week's stage reads its caselists' plan texts and
analytic texts again into empty caches (the PM's ruling of 2026-11-25, 2 (a)). A weekly stage is
therefore that full refill, the raw-source fetch, and the placement of the week's new keys. The run's
details keep, for each caselist, the seconds of each phase and the total from restoring its state to
saving it, beside its counts:

| Field | What it times |
|---|---|
| `fetch_seconds` | Fetching the raw sources the volume lacks |
| `text_caches_seconds` | The plan-text and analytic-text refill: ruling 2's 15-minute bound |
| `placement_seconds` | Classifying every key; `misses` are the keys placed in the run |
| `publish_seconds` | Publishing the bundle, or holding it |
| `total_seconds` | The caselist, from restore to save |

A **cold** run, after a taxonomy move or a cache purge, shows as `misses` near `lookups`, with its time.
Only the run's 6-hour deadline bounds one (the PM's ruling of 2026-12-03). Ruling 8's 30 minutes covers
the weekly stage.

Read them after a weekly run, with a Mac build carrying `v1-e40-t19`. An earlier build passes over the
`landscape` key and prints `no landscape details`. A read, on a day that is not a Wednesday:

**Operator command** (expected runtime ~1 min)
Where: your Mac, a build with `v1-e40-t19`
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research --json caselist runs --remote --last 1 > /tmp/landscape-phase-seconds-weekly.json; echo "exit $?"; python3 -I - /tmp/landscape-phase-seconds-weekly.json <<'PHASES'
import json, sys
from datetime import datetime
for run in json.load(open(sys.argv[1]))["data"]["runs"]:
    details = run["details"] or {}
    print(run["run_id"], run["outcome"])
    for one in details.get("stage_times", []):
        if one["stage"] == "landscape":
            took = datetime.fromisoformat(one["finished_at"]) - datetime.fromisoformat(one["started_at"])
            print("  landscape stage seconds", round(took.total_seconds(), 1), "over 1800" if took.total_seconds() > 1800 else "")
    caselists = (details.get("landscape") or {}).get("caselists")
    if caselists is None:
        print("  no landscape details")
    for one in caselists or []:
        refill = one.get("text_caches_seconds")
        print(" ", one["caselist"], one["outcome"], "taxonomy", one.get("taxonomy_version"), "lookups", one["lookups"], "misses", one["misses"], "sources_fetched", one["sources_fetched"])
        print("    fetch", one.get("fetch_seconds"), "refill", refill, "placement", one.get("placement_seconds"), "publish", one.get("publish_seconds"), "total", one.get("total_seconds"), "refill over 900" if refill is not None and refill > 900 else "")
PHASES
rm -f /tmp/landscape-phase-seconds-weekly.json; fi
```
Success looks like `exit 0`, the run's id and outcome, a `landscape stage seconds` line, and two lines
for each caselist the stage reported, with counts and seconds only. Send the PM every line it printed.
`refill over 900` on a caselist means its text-cache refill passed ruling 2's 15 minutes. The PM then
opens a follow-up task for ruling 2 (b), which saves the text caches with the state.
`over 1800` means the weekly stage passed ruling 8's 30 minutes. The PM is told, and
`caselist.build_landscape_reports` (ruling 7) remains available to turn the stage off.

### Seed the bucket, once

The bucket holds no landscape state until this seed copies your dev data directory's up: until then
the weekly stage skips every caselist, naming this command. Run it once, with a dev release carrying
`v1-e40-t19`, after the last hand publish and before the first weekly run whose image carries the
stage, on a day that is not a Wednesday.

**Done on 2026-12-26,** after the new image below. The dry run read `written False already_seeded False`,
and the seed read `written True` with the same counts: hsld26 44,924 cache entries (32,263 on de-extinction
1.0.0 and 12,661 on military AI 1.0.0) and hspolicy26 225,186, all on 1.5.1. Do not run it again: from here a
dry run reads `already_seeded True`. hspf26 has no state on the Mac, so it was not seeded.

The run of 2026-12-23 was the first whose image carries the stage, and it skipped hsld26, hspolicy26 and
hspf26, because the bucket had never been seeded. The rest of that run completed. So hspolicy26 has no report
of 2026-12-22, and its next one counts the same disclosures. The run of 2026-12-30 is the first that can
publish.

**The run's image first, then the seed.** The stage reads `topics.yaml` and the taxonomies its image
carries, not this checkout's. The image applied on 2026-12-25, `v1.2.0-dev.7`, still had hsld26 on de-extinction
through 2026-12-31, so with a seeded bucket it could have published the week of 2026-12-29 as de-extinction.
`v1.2.0-dev.42`, applied on 2026-12-26 before the seed, has the military AI topic, and so has `v1.2.0-dev.56`, applied
later that day, which also says what each position argues (`v1-e32-t69`). After any change to a topic's dates or a taxonomy,
[a new image](caselist-cloud-run.md#a-new-image-later) is applied before the first Wednesday it matters for.

First the seed's dry run, which writes nothing:

**Operator command** (expected runtime a few seconds)
Where: your Mac, in a new terminal window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -fl 'debate-research( --json)? caselist pull'; then echo "STOP: a caselist pull is running (above)"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research --json landscape state seed > /tmp/landscape-seed.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or {}; print("code", (e.get("error") or {}).get("code"), "written", d.get("written"), "already_seeded", d.get("already_seeded")); [print(one["caselist"], "cache_entries", one["cache_entries"], "acceptances", one["acceptances"], "review_files", one["review_files"]) for one in d.get("caselists") or []]' /tmp/landscape-seed.json; fi
```
Success looks like `exit 0`, `code None written False already_seeded False`, and a line for
`hspolicy26` with `cache_entries` above zero (151,684 on 2026-11-25). Send the PM these lines. **Stop**
on `already_seeded True`: the bucket was seeded before, and a second seed replaces its state with this
Mac's, which may be older. Ask the PM before running anything with `--replace`.

Then the seed, holding the dev run lock while it writes:

**Operator command** (expected runtime under a minute)
Where: your Mac, in the same window
```bash
if [ "$(date +%u)" = 3 ]; then echo "STOP: it is Wednesday, the cloud run's day"; elif env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; elif pgrep -fl 'debate-research( --json)? caselist pull'; then echo "STOP: a caselist pull is running (above)"; else aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research --json landscape state seed --execute > /tmp/landscape-seed.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); d = e.get("data") or {}; print("code", (e.get("error") or {}).get("code"), "written", d.get("written")); [print(one["caselist"], "cache_entries", one["cache_entries"]) for one in d.get("caselists") or []]' /tmp/landscape-seed.json; rm -f /tmp/landscape-seed.json; fi
```
Success looks like `exit 0`, `code None written True`, and the dry run's `cache_entries`, above zero.
`LANDSCAPE_STATE_ALREADY_SEEDED` (exit `1`) means another seed ran between the two blocks: nothing was
written; tell the PM. `RUN_LOCK_HELD`: a run holds the lock; wait for it to record and run the block again.

### The coach's review files

The weekly stage saves each caselist's review queue and placements listing in the bucket. This copies
them to a folder for the coach, outside any checkout (they hold real headings). It reads the bucket and
writes nothing to it, so it needs no lock; it signs in to read:

**Operator command** (expected runtime a few seconds)
Where: your Mac, in a new terminal window
```bash
CASELIST=hspolicy26
REVIEW="$HOME/Documents/landscape-review/${CASELIST}"
if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else mkdir -p "$REVIEW" && aws sso login --profile debate-dev-evidence && cd "$HOME" && env DEBATE_ENV=dev debate-research landscape review fetch --caselist "$CASELIST" --into "$REVIEW"; echo "exit $?"; fi
```
Success looks like `exit 0` and a table naming the topic's `-review-queue.csv` and `-placements.csv`.
"The bucket holds no review file of this caselist yet" means no weekly run has reported it. The coach
decides in those files, and `scripts/classify_landscape_positions.py apply-decisions` turns the
decisions into the checkout's overrides as before
([landscape taxonomy guide](../guides/landscape-taxonomy.md)). Its summary counts the cards each decision
moves from the parsed store in your dev data directory, which may lag the bucket's newest week.
