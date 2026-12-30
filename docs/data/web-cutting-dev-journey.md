<!-- docs-index: What the web-cutting journey on dev measured: each cut's cost, time, articles and outcome, beside ADR-0021's $0.10 -->
# Web cutting on dev: what the journey measured

**Run on 2026-12-29, and every step passed.** The operator ran it once, as a made-up student who had been granted cutting:
[the runbook](../runbooks/evidence-search.md#the-web-cutting-journey-on-dev-v1-e42-t05). It meets `v1-e42-t05`'s ac2 and
ac3, `v1-e42-t06`'s ac5 and `v1-e42-t23`'s ac7. **Three cuts cost $0.2327, or $0.0776 each.**

This page holds counts, codes, seconds and dollars. It never holds a sentence, a link, a title, a word of a card, what was
typed into a cite, an account's name or an id.

## The run

| | |
|---|---|
| Date | 2026-12-29 |
| The tub's commit | `f7016e6` |
| The cut worker's commit | `f7016e6` |
| card.select version, and its version for a cut with a card type | 1.1.0, and none for a cut with a card type |
| Steps passed, and any not seen | All passed. Not seen: a joined card |
| A joined card was seen (`v1-e42-t22`) | No. No cut of this run joined two distant parts, so that task's steps are still to be seen on dev |
| A card with a gap in its cite was seen and finished (`v1-e42-t26`, `v1-e42-t27`), and the parts that were missing | Yes. Cut 1 lacked the publication and the date, and was finished by hand. Cut 2 lacked the author and the date, and was left unfinished |
| The kind of page the second cut's link was to, such as "an explainer page with no date", and never its link | Not known: it was not written down |

A first try that day stopped before any cut. The account had no authenticator on the site yet, and the script took the site's
own *Set up your authenticator app* page for a sign-in. The student then set it up, and saw no Cut a card until they had signed
out and in again (`v1-e42-t37`).

## Each cut

| Cut | Asked with | Outcome | Cost | Seconds | Articles tried | Of those, no text to cut | Refused to the worker's address |
|---:|---|---|---:|---:|---:|---:|---|
| 1 | sentence | `DONE` | $0.1100 | 59 | 6 | 3 | 2 |
| 2 | link | `DONE` | $0.0328 | 14 | 1 | 0 | 0 |
| 3 | sentence | `ARTICLE_DOES_NOT_SUPPORT` | $0.0899 | 40 | 9 | 6 | 3 |

- **Cost:** $0.2327 for the three. None is of unknown cost.
- **Articles tried:** 16. With no text to cut: 9.
- **Refused to the worker's address:** 5 (HTTP 403).
- **No text for another reason:** `ERROR` 1 (HTTP 200) and `ROBOTS_DISALLOWED` 3.

## Beside the estimate

| | A job | Where it is from |
|---|---:|---|
| ADR-0021's planning figure | **$0.10** | [the ADR](../adr/0021-students-cut-a-card-on-the-tub.md): one card, and an allowance for a first article that fails |
| Measured in dev | $0.0776 | the average of three cuts, as the `record` command prints it. Three are too few to change the planning figure |

## Where each number comes from

| Number | Source |
|---|---|
| Outcome code and cost | The `cut-finished` record in the audit log, `debate-dev-tub-audit`. A cost the worker could not know is written as unknown. The day's limit then counts the whole $0.75 |
| Seconds | From the job's `cut-requested` record to its `cut-finished` one. Both are in whole seconds, and the wait for the worker to start is in it |
| Articles tried | The worker's log, `debate-dev-tub-cut`: it writes one `reading-article` line for each article it asks for, ten at the most |
| Of those, no text to cut | The same log: a `reading-article` line with no `cutting` line before the next article or the end |
| Refused to the worker's address | The same log: one line for each article that gave no text, with its access status and HTTP status. These are the ones whose status is `BLOCKED`: the site answered 403 with no sign of a paywall, or 451, or sent a page that tests for a robot. **It can't tell who was refused.** A site that refuses every program looks the same as one that refuses this address |
| No text for another reason | The same lines, by the code of every other status: `PAYWALLED`, `NOT_FOUND`, `ERROR`, which holds a throttle (HTTP 429) and a connection that was dropped, `ROBOTS_DISALLOWED`, which holds a site that refuses its robots.txt, and so on |
| Not known | An article with no text and no such line. A worker from before the second part of `v1-e42-t05` writes none. The record then says "not known", and never 0 |
| card.select version | The commit the deployed worker was built from, by [`cut_worker_commit dev`](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from) |
