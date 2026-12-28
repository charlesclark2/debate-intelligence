# Session report: v1-e41-t43-the-installed-build-runs-the-tested-libraries

| | |
|---|---|
| Task | `v1-e41-t43-the-installed-build-runs-the-tested-libraries` — The installed command line runs the library versions the repository tested |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t43-the-installed-build-runs-the-tested-libraries.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t43-the-installed-build-runs-the-tested-libraries.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t43-the-installed-build-runs-the-tested-libraries` |
| Session status | PARTIAL. Built and tested; ac4 is the operator's. **Merges only after `v1-e41-t45` is on dev, and never on a Wednesday** |

## Summary

**An install now takes the library versions the tests ran on.** Each release carries `constraints.txt`: every
third-party package the command line needs, at the version in its commit's `uv.lock`, listed in `SHA256SUMS`.
`install_channel.sh` holds both the rehearsal and the real install to it. The weekly run's image runs the same
script, and its deploy script now fetches the file too.

**It never falls back without a word.** A package the lock does not hold is refused, and so is a build that
lists the file and lost it. Only a build from before this task installs the newest packages, and it says so in
one line. The checks of `v1-e01-t22` all stay.

**This must not merge yet.** The comparison found that the lock's pypdf breaks words in PDFs that the newer one
reads whole. The PM ruled that `v1-e41-t45` moves pypdf alone to 7.4.2 first, so the coach's PDF cuts never get
worse. This branch does not touch `uv.lock`.

## The comparison

### The two sets of versions

Both sets were installed on 2026-12-27 on uv's Python 3.12.13, from this branch's own wheels, in temporary
environments outside the checkout and the operator's tool directory. "Lock" is held to `uv export` of
`uv.lock` for `debate-cli`. "Newest" is what an install takes today. It equals the operator's installed build
in every package except `regex` (2026.12.30 against 2026.12.28).

| Package | Lock | Newest |
|---|---|---|
| trafilatura | 2.3.1 | 2.4.0 |
| pypdf | 6.21.2 | 7.4.2 |
| lxml | 6.1.3 | 6.2.1 |
| lxml-html-clean | 0.4.5 | 0.4.9 |
| courlan | 1.4.0 | 1.5.0 |
| charset-normalizer | 3.5.2 | 3.5.3 |
| htmldate | 1.11.0 | 1.11.0 |
| readability-lxml | 0.9 | 0.9 |
| python-docx | 1.2.0 | 1.2.0 |
| pydantic | 2.13.5 | 2.14.4 |
| markdown-it-py | 4.2.0 | 4.4.0 |
| pyyaml | 6.0.3 | 6.0.5 |
| httpx | 0.28.1 | 0.29.0 |
| python-dateutil | 2.9.0.post0 | 4.0.0 |

The lock's set holds 73 third-party packages and the newest 69.

### What was compared

90 saved pages under `~/.debate-intelligence`, read only, with nothing fetched. They are 62 golden snapshots
(47 of them cases in the repository, 15 on disk only), the 13 sources and 3 cite pages of the second cite set,
9 author pages, and 3 pages in `cite-check-pages`.

* **2 could not be compared:** `ld-102` and `ld-103` hold one pasted text and no page. A third copy of that
  text, a `.txt` file, is not counted among the 90.
* **4 are second copies of a page already in the list,** so 84 different pages were compared: 76 web pages
  and 8 PDFs. The duplicates differ under neither set.
* Each page went through the same extractor code twice, once per set. The session read the pages and their
  snapshot records. It opened no label, score or model answer.
* The Mac's own article store (`~/.debate-research`) was not read: the task names the evals' pages only.

### The result: 11 of 84 pages differ

| Page | Kind | Characters, lock to newest | What differs | Read better by |
|---|---|---|---|---|
| `ld-009` | PDF | 28,822 to 28,726 | Lock breaks 35 words, in 26 of 190 paragraphs, and puts 51 stray spaces before a mark | Newest, clearly |
| `pf-014` | PDF | 132,483 to 131,836 | Lock breaks 123 words, in 93 of 479 paragraphs, and 261 stray spaces | Newest, clearly |
| `second-set/case-11` | PDF | 216,901 to 215,656 | Lock breaks 271 words, in 185 of 791 paragraphs, and 57 stray spaces. In 9 more paragraphs it keeps a line-end hyphen inside a word | Newest, clearly |
| `pf-018` | PDF | 71,551 to 71,567 | Lock breaks 2 words. Newest puts 24 more spaces around footnote marks | Newest, slightly |
| `pf-025` | PDF | 101,919 to 101,851 | Lock has 54 stray spaces before a mark | Newest, slightly |
| `ld-007` | PDF | 68,023 to 67,996 | Lock has 18 stray spaces before a mark | Newest, slightly |
| `second-set/case-13` | PDF | 972,520 to 972,508 | Lock has 6 stray spaces before a mark | Newest, slightly |
| `ld-018` | PDF | 11,968 to 11,973 | A scan whose own text layer runs words together. Each set separates about 45 pairs the other does not | Can't tell |
| `second-set/case-08` | web | 4,930 to 4,755 | Newest leaves out two lines that only point to videos | Newest, slightly |
| `second-set/case-07` | web | 134,203 to 134,194 | Newest leaves out one heading of 8 characters | Can't tell |
| `author-page/f7230f73` | web | 2,190 to 2,212 | Newest adds one heading over a list of other stories | Lock, slightly |

* Seven of the 8 PDFs hold the same characters in the same order under both sets: only the spaces move. The
  eighth, `second-set/case-11`, also differs in those 9 hyphens. No PDF loses a word.
* **How a broken word was counted.** Both sets hold the same letters at that place, the joined form is a
  word, and at least one piece is not. The word list is the Mac's dictionary and the words of the saved web
  pages, so the count is close and not exact. The session also looked at samples from each PDF.
* No page's title, author, date or site hint differs.
* **lxml's version changed the text of no page.** It stays at the lock's version either way.
* **trafilatura stays at 2.3.1** (the PM's ruling). The three web pages that differ, for whoever looks at it
  later: `second-set/case-07`, `second-set/case-08` and `author-page/f7230f73`.

### Which package causes what

Each package was moved alone, with the rest held to the lock.

| Moved alone | Pages that change |
|---|---|
| pypdf 7.4.2 | All 8 PDFs, to exactly the newest set's text. No web page |
| pypdf 6.21.4, the last version 6 | None, so the fix is in version 7 |
| trafilatura 2.4.0 (it needs charset-normalizer 3.5.3, and courlan went to 1.5.0) | The 3 web pages, to exactly the newest set's text |
| lxml 6.2.1 with lxml-html-clean 0.4.9 | None |

**The SOCKS warning** goes away with the lock's versions: `doctor` prints it under the newest set and not
under the lock's. It comes with trafilatura 2.4.0. Moving pypdf alone does not bring it back.

### What the weekly run keeps

The new versions change neither a parsed caselist file nor a landscape report, on the test files.

* The `.docx` parser uses `lxml` for the file's XML and `pydantic` for what is stored. It does not use
  python-docx, trafilatura or pypdf. All 123 `.docx` files under `tests/` and `packages/` (121 parsed, 2
  refused) give byte-identical results under both sets.
* The landscape report is this repository's own code over `pydantic`, `pyyaml` and `markdown-it-py`. Its tests
  hold hand-written reports, and they pass under both sets: with the parser's tests, 2,498 passed and 2
  expected failures each time.
* These are test files, most of them made up. No real caselist file was compared.

### What the PM ruled on it, 2026-12-27

1. `v1-e41-t45` moves only pypdf to 7.4.2 in `uv.lock`, with its own check of the golden cards from PDFs
   (`ld-007`, `ld-009`, `pf-014`). This task was built meanwhile and merges only after that is on dev.
2. trafilatura does not move.

With pypdf 7.4.2 and everything else at the lock, the PDF, web page and page-metadata extractor tests and the
retrieval tests pass (1,148).

## What was built

* **The file.** Both release workflows run `uv export --package debate-cli --frozen` before they write
  `SHA256SUMS`. It is the tub's command with two differences: no hashes, and no comments. It keeps every
  platform's markers, so one file serves a Mac and the Linux image. It names 78 packages today.
* **The installer** checks the file with the other assets, gives it to both installs, then compares what the
  rehearsal took with it. A constraint only holds the packages it names, so this comparison is what refuses one
  the lock does not hold. It runs before the real install.
* **The image's script** downloads the file with the other assets. If it ever loses it, the installer inside the
  image refuses, because `SHA256SUMS` lists it.

**A real install was run** on a build stamped and packed from this branch, into a temporary tool directory:

| | trafilatura | pypdf | lxml |
|---|---|---|---|
| Installed on this Mac by the script | 2.3.1 | 6.21.2 | 6.1.3 |
| The same file resolved for Linux arm64, wheels only | 2.3.1 | 6.21.2 | 6.1.3 |

These are this branch's lock. After `v1-e41-t45`, pypdf reads 7.4.2 in both. No image was built, and the
operator's own install was not touched.

**Every place that lists or downloads the assets:**

| Place | What it needed |
|---|---|
| `release.yml`, `dev-prerelease.yml` | Write, list and publish the file |
| `install_channel.sh`, `caselist_run_deploy.sh` | Fetch it by name |
| `validate-dev.yml`, `scripts/validate_dev.py` | Nothing: they run those two scripts from the build's own commit |
| `check_stable_release.py`, `stamp_build.py` | Nothing: neither lists the assets, and the wheel check reads wheels only |
| `ops/launchd/install.sh` | Nothing: it uses the build already installed |

**An older copy of the installer refuses a newer build.** It checks `SHA256SUMS` and does not fetch the new file,
so it stops with "SHA256SUMS verification failed" and installs nothing. The install block below takes the script
from the build's own tag, so it cannot meet this.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `the-installed-build-runs-the-tested-lib` | Done | Its acceptance command passes |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: against an index with a newer release, the script installs the lock's version | PASS | `test_the_locked_version_is_installed_though_the_index_offers_a_newer_one`. Before the change: `assert '2.0' == '1.0'` |
| ac2: the assets hold the file with its checksum | PASS | `test_release_constraints_file.py` runs each workflow's own step and compares its file with `uv.lock`. Failed first |
| ac2: a file that does not match is refused | PASS | `test_a_constraints_file_that_is_not_the_published_one_is_refused[listed and altered]`. It passed before the change too: the old checksum check already caught it, and no test covered it |
| ac2: a file that is listed and missing is refused | PASS | The same test, `[listed and missing]`. Failed first, on the message that names the file |
| ac2: a build that lists none installs, with a line saying so | PASS | `test_a_build_from_before_the_constraints_file_installs_as_it_did_and_says_so`. Failed first |
| ac2: the run image's script fetches the file | PASS | `test_the_image_is_given_the_builds_locked_versions`. Failed first |
| ac3: the report gives the pages that differ by id, which set read each better, and whether parsed files or the landscape could change | PASS | [The comparison](#the-comparison): 11 of 84 differ, 8 PDFs and 3 web pages; parsed files and landscape unchanged |
| ac4: an install on the operator's Mac and the next image report the lock's versions | NOT RUN | The operator's, after `v1-e41-t45` and this task are on dev |
| Node: `uv run pytest tests/scripts -k install_channel` | PASS | 50 passed in 68 s |

A package the lock does not hold, and one at another version, are refused before the real install
(`test_what_the_lock_does_not_hold_is_refused_before_the_real_install`, failed first).

## Checks run

| Check | Result |
|---|---|
| The new tests on the unchanged scripts | 13 failed, 2 passed: the altered file above, and an existing test the filter also chose |
| The affected set, `--run --slow`, after the last code change | 130 test files, 3,800 passed in 319 s; 12 slow tests passed in 47 s |
| Left to the pull request's CI | 10 test files, 129 tests, in `tests/smoke` and `bucket_mode` |
| `ruff format --check`, `ruff check`, `lint-imports`, `shellcheck`, `scripts/actionlint.sh` | Clean |
| `pyright` on the three changed or new test files with new code | 0 errors |
| `uv run scripts/validate_specs.py` | Exit 0 |
| `scripts/check_command_blocks.py --base origin/dev`, `scripts/check_links.py` | Exit 0, both |
| The three operator blocks for the Mac | Run unedited in a temporary home, with stand-ins for `gh`, `date` and `pgrep`: six wrong states each refused, the right one installed |

## Files changed

* `scripts/install_channel.sh`, `scripts/caselist_run_deploy.sh`: fetch, check and hold to the file.
* `.github/workflows/release.yml`, `dev-prerelease.yml`: write, list and publish it.
* `ops/caselist_run/Dockerfile`: its header comment only.
* `tests/scripts/`: below.
* `docs/process/branching-and-environments.md`, `docs/runbooks/caselist-scheduled-sync.md`,
  `docs/runbooks/caselist-cloud-run.md`, `packages/debate_cli/README.md`: what a release holds, what the installer
  says, and how to read an image's versions.

The comparison's scripts, environments and extracted text are in the session's temporary folder and are not
committed, because they hold article text.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 functions, 10 cases | 0 | About 4 |

**Existing tests edited**, each because the list of assets or steps changed:

* `test_release_workflow.py::test_the_artifact_carries_exactly_what_install_channel_downloads_and_the_notes`
* `test_release_workflow.py::test_the_release_is_a_full_release_under_the_pushed_tag_with_the_changelog_notes`
* `test_dev_prerelease_workflow.py`: the `BUILD` list of steps, which two tests read

The helper `write_release` in `test_install_channel.py` takes an optional constraints file. No existing call changed.

## Deviations from the spec

None. The spec on dev now names `v1-e41-t45` as a prerequisite; this branch gets that text at its next sync.

## Decisions and assumptions

* **No hashes in the file.** `SHA256SUMS` covers the file itself. The versions are what the ruling asks for, and the
  packages came from PyPI without hashes before.
* **A `constraints.txt` that is there and not listed is refused,** as an unlisted wheel already is.
* The comparison read "large enough" as broken words printed inside a card's text, in 14 to 23 paragraphs of every
  100 in 3 of the 8 PDFs.

## Operator follow-ups

**Nothing here happens on a Wednesday:** no merge, no install, no new image. The blocks refuse one in Chicago time.

### 1. Before the merge

`v1-e41-t45` must be on dev. This only reads, and says whether the branch may be synced and merged.

**Operator command** (expected runtime ~5 s)
Where: your Mac, any shell
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
if [ "$(TZ=America/Chicago date +%u)" = "3" ]; then echo "STOP: it is Wednesday in Chicago; merge on another day"; elif ! git fetch --quiet origin dev; then echo "STOP: could not fetch dev"; elif git show origin/dev:uv.lock | grep -A1 '^name = "pypdf"$' | grep -qx 'version = "7.4.2"'; then echo "OK: dev's lock has pypdf 7.4.2; sync this branch, then merge it"; else echo "STOP: v1-e41-t45 is not on dev yet"; fi
```
After the sync the session runs the affected set again. The pull request opens with `--partial`, because ac4 is open.

### 2. The first build that has the file

After the merge, wait for its dev pre-release and its `validate-dev`. That run also builds the weekly run's image
from it, so it is the first proof on Linux. This block picks the newest build and checks it. It changes nothing but
the shell's `TAG`.

**Operator command** (expected runtime ~10 s)
Where: your Mac, a new terminal
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
choose_locked_build() {
  local newest pypdf state
  newest="$(gh release list --repo charlesclark2/debate-intelligence --limit 1 --json tagName --jq '.[0].tagName')"
  [ -n "$newest" ] || { echo "STOP: no release found; is gh signed in?"; return 1; }
  git fetch --quiet origin "refs/tags/${newest}:refs/tags/${newest}" || { echo "STOP: could not fetch $newest"; return 1; }
  gh release view "$newest" --repo charlesclark2/debate-intelligence --json assets --jq '.assets[].name' | grep -qx 'constraints.txt' || { echo "STOP: $newest has no constraints.txt; wait for a build made after the merge"; return 1; }
  pypdf="$(git show "${newest}:uv.lock" | grep -A1 '^name = "pypdf"$' | sed -n 's/^version = "\(.*\)"$/\1/p')"
  [ "$pypdf" = "7.4.2" ] || { echo "STOP: the lock of $newest holds pypdf $pypdf, not 7.4.2; the lock change is not in it"; return 1; }
  state="$(gh api "repos/charlesclark2/debate-intelligence/commits/$(git rev-parse "${newest}^{commit}")/status" --jq '[.statuses[] | select(.context == "validate-dev")][0].state')"
  [ "$state" = "success" ] || { echo "STOP: validate-dev on $newest says '${state}', not success; wait for it"; return 1; }
  TAG="$newest"
  echo "TAG=$TAG is ready to install"
}
TAG=""
choose_locked_build
```
Success is `TAG=<tag> is ready to install`. A `STOP:` line says what to wait for.

### 3. The install

It uses the installer from the build's own tag. The installer rehearses first, and leaves today's install alone if
anything fails there.

**Operator command** (expected runtime ~1 min)
Where: the same terminal
```bash
cd ~/Documents/debate/debate-intelligence-tool/debate-intelligence
install_locked_build() {
  local folder outcome
  [ "$(TZ=America/Chicago date +%u)" != "3" ] || { echo "STOP: it is Wednesday in Chicago, the weekly run's day; install on another day"; return 1; }
  [ -n "$TAG" ] || { echo "STOP: TAG is not set; run the first block in this shell"; return 1; }
  ! env | grep -qE '^(UV_TOOL_DIR|UV_TOOL_BIN_DIR|UV_CONSTRAINT|UV_OVERRIDE|DEBATE_[A-Z_]+)=' || { echo "STOP: a UV_ or DEBATE_ override is set in this shell; open a new one"; return 1; }
  ! pgrep -f 'bin/debate-research' > /dev/null || { echo "STOP: debate-research is running; wait for it to finish"; return 1; }
  folder="$(mktemp -d)"
  git show "${TAG}:scripts/install_channel.sh" > "${folder}/install_channel.sh" || { echo "STOP: could not read the installer of $TAG"; return 1; }
  sh "${folder}/install_channel.sh" "$TAG" > "${folder}/install.log" 2>&1
  outcome=$?
  grep -E '^Every third-party package|^This build lists no constraints|^install_channel:|^Installed debate-research' "${folder}/install.log"
  echo "install exit=${outcome}, log: ${folder}/install.log"
}
install_locked_build
```
Success is three lines: `Every third-party package is at the version of the build's uv.lock.`, `Installed
debate-research <version> from <tag>`, and `install exit=0`. A `warning` about `PATH` does not stop it.

### 4. The versions on the Mac

It asks the installed tool's own environment.

**Operator command** (expected runtime ~1 s)
Where: the same terminal
```bash
"$(uv tool dir)/debate-cli/bin/python" -c 'import importlib.metadata as m; [print(n, m.version(n)) for n in ("debate-cli", "lxml", "pypdf", "trafilatura")]'
```
Success is the new build's version, then `lxml 6.1.3`, `pypdf 7.4.2` and `trafilatura 2.3.1`. The SOCKS warning is
gone too.

### 5. The next new run image

**Don't build one only for this.** After the next image built for another reason, run "The image's library versions"
in [`caselist-cloud-run.md`](../runbooks/caselist-cloud-run.md). It prints the three versions in the image and in the
release's lock, and they must be the same.

## Follow-up work

None beyond `v1-e41-t45`. That task's version reaches the web's cut worker at its next deploy.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted as partial, at 7644d8e. ac1, ac2 and ac3 hold. ac4, the install on the coach's Mac and the next new run image, is the operator's, so the task stays InProgress.

**It merges only after `v1-e41-t45` is on `dev`, and never on a Wednesday.** No second run of the affected set is needed after `dev` is merged in: that change moves one line of the lock, the pull request's CI runs this branch's tests on the result, and the installer does not depend on which versions the lock holds. CI must be green.

Checked by the PM, joined with `dev` at d1646af3: all 50 tests of the installer and the constraints file passed, and so did both release workflows' tests and the document and spec tests. Six tests of the image's deploy script fail in the PM's container, and the same six fail there on `dev` without this change, because their made-up `PATH` finds no `rm`. The session's run and CI cover them. Eight planted faults were each caught: the rehearsal not held to the file, a lost file taken for an older build, a package outside the lock let through, the file not fetched by either script, not published by the dev release, not uploaded by the stable one, and left out of the checksums. Dropping `--no-dev` from the export changed no result, because the command line has no development packages of its own.

**An installer from before this task** fails safely: it refuses a newer build and leaves the installed one as it is. Nothing that runs by itself holds such a copy. `validate-dev` and the release workflows use the script of the build's own commit, the launchd install and the weekly run use a build that is already installed, and the run image takes the script from the checkout that builds it. So only a checkout that has not been moved to a newer `dev` can meet this. The blocks above avoid it by reading the script from the build's tag.
