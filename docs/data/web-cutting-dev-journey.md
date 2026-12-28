<!-- docs-index: What the web-cutting journey on dev measured: each cut's cost, time, articles and outcome, beside ADR-0021's $0.10 (not run yet) -->
# Web cutting on dev: what the journey measured

**NOT RUN.** The journey waits for a tub and a cut worker in dev that hold `v1-e42-t22` and `v1-e42-t23`. The
operator runs it once, as a made-up student who has been granted cutting:
[the runbook](../runbooks/evidence-search.md#the-web-cutting-journey-on-dev-v1-e42-t05). The same run closes
`v1-e42-t05`'s ac2 and ac3, `v1-e42-t06`'s ac5 and `v1-e42-t23`'s ac7.

This page holds counts, codes, seconds and dollars. It never holds a sentence, a link, a title, a word of a card, an
account's name or an id.

## The run

| | |
|---|---|
| Date | NOT RUN |
| The tub's commit | |
| The cut worker's commit | |
| card.select version, and its version for a cut with a card type | |
| Steps passed, and any not seen | |
| A joined card was seen (`v1-e42-t22`) | |

## Each cut

Paste the table that `scripts/web_cut_dev_journey.py record` prints in place of this one.

| Cut | Asked with | Outcome | Cost | Seconds | Articles tried | Of those, no text to cut | Refused to the worker's address |
|---:|---|---|---:|---:|---:|---:|---|
| NOT RUN | | | | | | | |

## Beside the estimate

| | A job | Where it is from |
|---|---:|---|
| ADR-0021's planning figure | **$0.10** | [the ADR](../adr/0021-students-cut-a-card-on-the-tub.md): one card, and an allowance for a first article that fails |
| Measured in dev | NOT RUN | the average the `record` command prints |

## Where each number comes from

| Number | Source |
|---|---|
| Outcome code and cost | The `cut-finished` record in the audit log, `debate-dev-tub-audit`. A cost the worker could not know is written as unknown. The day's limit then counts the whole $0.75 |
| Seconds | From the job's `cut-requested` record to its `cut-finished` one. Both are in whole seconds, and the wait for the worker to start is in it |
| Articles tried | The worker's log, `debate-dev-tub-cut`: it writes one `reading-article` line for each article it asks for, ten at the most |
| Of those, no text to cut | The same log: a `reading-article` line with no `cutting` line before the next article or the end |
| Refused to the worker's address | **Can't be read today.** The worker's log and the job's record don't say why an article gave no text. A refusal by a publisher is one reason. A paywall, a missing page and a page that can't be read are others. So the column before it is the most that can have been refused, and not the number |
| card.select version | The commit the deployed worker was built from, by [`cut_worker_commit dev`](../runbooks/cut-worker.md#which-commit-the-deployed-worker-is-from) |
