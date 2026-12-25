# Changelog

Each release of the Debate Research & Argument Intelligence Platform has a section here, newest
first, in the manner of [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The release specs
in [`plan_specs/releases/`](plan_specs/releases/) say what each release is for, and the session
reports in [`docs/session-reports/`](docs/session-reports/) say how each task was done and checked.
Dev pre-releases (`vX.Y.Z-dev.N`) are not listed; each is a build of `dev` on the way to the next
version here.

**A stable release's number is a product number.** The minor number goes up by one at each stable
release. The plan has release labels of its own, v1.0 to v1.9, which only group epics (large pieces of
work, numbered E01 on). So `v1.1.0` below is the second stable release, not plan release v1.1.

The PM writes a release's section before its tag is cut from `main`. It ends with two lists, the epics
that are complete and the epics that are in the build unfinished, and every V1 epic is in exactly one
of them. The release workflow (`.github/workflows/release.yml`) publishes the section as the GitHub
Release's notes, so its links are full addresses at the tag. It refuses a tag whose section is missing
or says "Not yet released", leaves an epic out, or calls an epic complete before it is.

## v1.2.0: Not yet released

The PM writes the rest of this section before its tag is cut.

### Known limits

* **Cards cut with `v1.1.0` can have text missing from the middle.** NSDA and WDCA rules do not allow that,
  so do not read one in a round before checking it. From this release a cut keeps everything between its first
  and last words, and `verify` warns about an older card that does not.
* **A production cut can come out much longer than the argument needs.** Production still chooses passages with
  an older prompt (`card.select` 1.1.0), which often picks several, and everything between them is now kept.
  Shorten such a card from either end, never from the middle.

## v1.1.0: The first build to install

The first stable build with files to install (`v1.0.0` was a tag alone). It is for the coach's Mac, and
[its README](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/packages/debate_cli/README.md#install-a-stable-release-beside-a-dev-build) says how to
install it.

### What you can do with it

* **Cut a card from one sentence.** `debate-research find` takes what a card should prove, searches for
  it and cuts the best cards it finds into one Word file, with a manifest and a report beside it. `cut`
  makes a card from one article you choose.
* **Trust what it cut.** Every card's words are compared with a saved copy of its source. A card that
  does not match is marked `UNVERIFIED` and never shown as finished. `verify` checks a card file again
  later, edits by hand included.
* **Follow the news on a topic.** `search` asks scholarly, news and government sources at once, and
  `daily` writes a digest of what is new, grouped by argument.
* **See what other teams read.** Disclosed caselists and camp files are collected and split into cards.
  `landscape report` shows which positions are being read, and with which cards.
* **Build a file.** `files build` puts chosen cards into a Verbatim-style Word file and records where
  each one came from.
* **Watch the cost.** `usage` shows a day's model spend. The build refuses a call that would pass $10 in
  a day or $100 in a month.

### Also in this release

* The team website, with its calendar, announcements and donation page.
* The student evidence search, in pilot: a sign-in-only web page over the same cards.
* The weekly caselist run, which now happens in the cloud instead of on the coach's Mac. That is true of
  the development environment only. Production's weekly run stays off until the student search there has
  been redeployed from this release.

### Known limits

* Students cannot cut cards on the web yet.
* Do not publish the student search's production index with this build until that search has been
  redeployed from the same release. The older one cannot read the new index.

### Epics complete

* [v1.0, foundation](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.0.yaml): E01, E02, E03
* [v1.2, argument landscape and file building](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.2.yaml): E33
* [v1.4, research from the command line](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.4.yaml): E08

### Epics in this build, unfinished

* [v1.1, caselist evidence store](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.1.yaml): E29, E30, E31, E34
* [v1.2, argument landscape and file building](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.2.yaml): E05, E32
* [v1.3, from a link to a verified card](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.3.yaml): E04, E06
* [v1.4, research from the command line](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.4.yaml): E07
* [v1.5, quality checks and packaging](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.5.yaml): E09
* [v1.6, team website](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.6.yaml): E36, E37, E38
* [v1.7, student evidence search](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.7.yaml): E39
* [v1.8, weekly run in the cloud, and upkeep](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.8.yaml): E40, E41
* [v1.9, students cut a card on the web](https://github.com/charlesclark2/debate-intelligence/blob/v1.1.0/plan_specs/releases/v1.9.yaml): E42

## v1.0.0: Foundation and verified evidence core

Tagged 2026-10-16 on `main` at `896d4c1`, the merge commit of promotion #274.

The first release ([`plan_specs/releases/v1.0.yaml`](plan_specs/releases/v1.0.yaml)): the
repository and its delivery process, the domain core, and deterministic evidence verification,
before any language model is involved. Its three epics, E01, E02 and E03, are complete: 40 tasks,
each with a session report and a PM review.

### For students and coaches

* **`debate-research verify <manifest.json>`** re-cuts every card in a JSON card manifest from the
  source snapshot stored on this machine and compares it exactly. A card is `VERIFIED` only when its
  evidence reproduces character for character; anything else is `UNVERIFIED` and is listed as
  such, never presented as finished. Exit 0 means every card verified, 1 means at least one did not,
  and 2 is a usage error or a manifest that fails its schema.
* **`debate-research --version`** names the build, its channel, its environment and the commit it
  was built from, so a report of a problem can say exactly which build it came from.

### Evidence integrity (E03)

* Text normalization is deterministic and versioned, and covered by property-based tests.
* Every snapshot carries a SHA-256 provenance hash. Evidence on a card is addressed by character
  offsets into a stored snapshot, never stored as free text.
* An edit policy says what may change on a card (omissions, marked interpolations) and what may not,
  and the verifier enforces it.

### Domain core (E02)

* Pydantic models for articles, source snapshots, cards and their spans, citations, searches and
  results, matching the cloud data model, with owner and organization fields from the start.
* Every store and provider is reached through a port. The local filesystem and SQLite
  implementations pass a reusable contract suite that later cloud implementations must also pass.
* Settings and configuration per environment, with `dev` and `prod` kept apart.
* Import-boundary contracts keep cloud SDKs, HTTP clients and delivery frameworks out of the domain
  and application layers, checked in CI.

### Repository and delivery (E01)

* A uv workspace on the one supported Python, declared once in
  `packages/debate_core/pyproject.toml`, with ruff, pyright, pytest and spec validation, all run by
  CI on every pull request into `dev` or `main`.
* Two environments, `dev` and `main` (ADR-0013). Every merge to `dev` publishes a dev pre-release,
  which `validate-dev` installs and smoke-tests before a promotion into `main` may merge. Promotion
  guards, a sweep that re-runs them, and a back-merge job keep hotfixes on `main` from being lost.
* Installed builds carry every integration their commands need and run on a Python that uv manages.
  The install is the exact build that was checked.
* An unexpected error never prints its message on the command line, and a failure that may succeed
  on retry has its own exit code.
* The task workflow (`scripts/task`): a spec per task, a session report per session, a PM review
  before any pull request, and partial merges that can be resumed.
* The architecture proposal and ADR-0001 to 0009 under [`docs/`](docs/).

### Also on `main`, ahead of their releases

Work for later v1 releases merged before this tag and is in it, unfinished: the S3 evidence store
(E29), caselist ingestion (E30), debate file parsing (E31), the weekly caselist sync (E34), and the
team website and calendar (E36, E37). Each is described in its release's section when that release
is tagged; until then, [ROADMAP.md](ROADMAP.md) shows where each stands.
