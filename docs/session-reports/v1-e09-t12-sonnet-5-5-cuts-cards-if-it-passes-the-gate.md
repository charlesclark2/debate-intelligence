# Session report: v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate

| | |
|---|---|
| Task | `v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` — Sonnet 5.5 is measured on the golden cards, and dev's card cutting moves to it if it clears main's thresholds |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t12-sonnet-5-5-cuts-cards-if-it-passes-the-gate` |
| Session status | IN PROGRESS <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

<!-- 3-6 sentences: what was built, how it fits the epic, anything the PM should look at first. -->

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

* **Started blocked (2026-12-11).** v1-e05-t23, a prerequisite, was not merged when the session
  opened: PR #1012 was open with CI running, and its Goal was `Pending` on dev. No work beyond what is
  listed here was done before it merged.
* **How the installed build finds the Claude API key** (read from t23's branch, nothing run). The key,
  `providers.anthropic_api_key`, is read from only two places. One is an exported
  `DEBATE_PROVIDERS__ANTHROPIC_API_KEY`. The other is the `.env` at the root of the checkout around the
  working folder, or, outside any checkout, the working folder's own `.env` (`_default_dotenv_path` in
  `settings.py`). The per-user file `~/.debate-research/<env>.env` refuses it by name
  (`USER_CREDENTIAL_EXCLUSIONS`). An installed build run from any other folder fails on the first
  anthropic_api call with "providers.anthropic_api_key is not set"; it does not fall back to Bedrock.
* **PM ruling 1, 2026-12-11:** for Blake, the coach runs the installed build from inside the main
  checkout, and `settings.py` does not change. Allowing the key in the per-user file is a follow-up for
  the PM to file after Blake. Checked the same day: the main checkout's `.env` sets only three provider
  keys (the Claude API, OpenAlex and Semantic Scholar; names listed, no values read). It sets no
  `DEBATE_ENV`, data folder or routing file. So inside the checkout the installed build keeps its dev
  environment, bundled configuration and data, and gains only the keys.
* **PM ruling 2, 2026-12-11:** the spec's description named Claude Platform on AWS. It now names
  provider anthropic_api, the first-party API that the candidate routing file and the recordings use
  (the spec is amended in this branch, with the ruling as a comment).
* **The coach's installed build was behind dev.** It was `1.1.0.dev496` (`240870d`), from before
  v1-e09-t11 (card prompts 1.1.0 promoted) and v1-e09-t10 (snap and merge). On 2026-12-11 the operator
  installed `v1.1.0-dev.505` (`fa71505`) with `scripts/install_channel.sh`. The rehearsal and the real
  install both passed doctor: 47 of 47 integrations import. The PM plans the last reinstall before
  Blake for Wed Dec 16.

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
