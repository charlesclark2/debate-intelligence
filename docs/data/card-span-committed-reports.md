<!-- docs-index: Which committed card span reports replay from dev, and why 13 are records that do not -->
# Committed card span reports: which replay from dev

The card span evaluation's committed reports (`tests/evals/baselines/card_spans/`) are replays of
recordings kept on the operator's Mac. This page says, for each one, whether dev can replay it today.
It is checked offline by `scripts/run_card_span_eval.py --as-recorded`. The pin
`COMMITTED_REPORTS_REPRODUCE` (`tests/evals/card_spans/test_card_span_runner.py`) holds the same
answer. Measured on 2026-12-17 (v1-e09-t23); v1-e09-t17's six samples, recorded and committed the
same day on today's schema, were added after it.

## Why 13 no longer replay

* **The schema is in the key.** A `model.repair` call carries the failed answer's whole JSON schema
  as a variable, and a cassette's key covers a call's variables. So a change to an answer's schema
  changes every repair's key.
* **v1-e09-t13 changed card.markup's schema.** On 2026-12-15 it changed `MarkupSuggestion`, which every
  card.markup version answers: at most 300 spans, and underline and highlight described anew. From
  then on, a markup repair recorded before that change is answered by no cassette.
* **card.select's schema has not changed.** `CardSelection` has been the same since v1-e05-t06.
* **What a report records now.** Each report records, for each prompt it repaired, the SHA-256 of the
  schema its repairs carried (`run.repair_schemas`). `--as-recorded` compares it with this checkout's
  and refuses a mismatch before it replays.

| Schema, as a repair carries it | SHA-256 |
|---|---|
| `CardSelection` | `d2012ad0437ec219d840e5c1c2ffb3ec80d5c2080f0b988329151ee670498a2d` |
| `MarkupSuggestion`, before v1-e09-t13 | `c55a434a52fc27e1684afb38c985399f42505941d9c652a0ac339f0bddff74b3` |
| `MarkupSuggestion`, since v1-e09-t13 | `cb8da6363a675bc395f8d83aceead8674c3242b143adfa81d706e762e6e24007` |

## Every committed report

"Record" means a report that does not replay from this checkout. It stands as the record of what was
measured. Every call it made replays from `54f73ad`, dev's last commit before v1-e09-t13's merge: each
of the 13 was replayed from that tree, offline, and reproduced (or, for the three marked
"(snap-and-merge record)", replayed to the end).

| Report | Repairs carried | From dev |
|---|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | card.select only | reproduces |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | card.select, card.markup before t13 | record |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6` (`config/promoted.yaml`'s) | card.select, card.markup before t13 | record |
| `…anthropic.claude-sonnet-4-6__dev` (snap-and-merge record) | card.select, card.markup before t13 | record |
| `…anthropic.claude-sonnet-4-6__dev__replayed` | card.select, card.markup before t13 | record |
| `…anthropic.claude-sonnet-4-6__held-out` (snap-and-merge record) | card.select, card.markup before t13 | record |
| `…anthropic.claude-sonnet-4-6__held-out__replayed` | card.select, card.markup before t13 | record |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` (snap-and-merge record) | card.select, card.markup before t13 | record |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed` | card.select, card.markup before t13 | record |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev` | none | reproduces |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5` | none | reproduces |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` (the 1.1.0 hybrid) | card.markup before t13 | record |
| `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5` (v1-e09-t13's candidate) | card.markup since t13 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | card.select, card.markup before t13 | record |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` (dev's) | card.markup before t13 | record |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | card.markup before t13 | record |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | card.markup before t13 | record |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` (the guidance arm, v1-e09-t17) | card.markup since t13 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` (the guidance arm, v1-e09-t17) | card.markup since t13 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` (the guidance arm, v1-e09-t17) | card.markup since t13 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` (the baseline arm, v1-e09-t17) | card.markup since t13 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` (the baseline arm, v1-e09-t17) | card.markup since t13 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` (the baseline arm, v1-e09-t17) | card.markup since t13 | reproduces |

## What a record still serves

* **Comparisons and the gate read figures, not replays.** `scripts/compare_card_span_reports.py` and
  the promotion gate (`scripts/compare_evals.py`) read a report's figures and never replay it. A record
  serves either one as it did before. The PM ruled that none of the 13 is recorded again (2026-12-17),
  `config/promoted.yaml`'s among them.
* **Dev's configuration** is card.select 1.2.0 on Sonnet 5.5 at high, with card.markup 1.1.0 on Sonnet
  4.6. Its current-schema measurement is v1-e09-t17's three 1.2.0-high baseline samples, recorded from
  2026-12-17 on today's schema. The committed 1.2.0-high report stays the record that v1-e09-t16's
  ruling was made on.
* **v1-e09-t26** decides whether to record a fresh 1.1.0 hybrid on today's schema to compare its
  candidates against, or to compare against the committed record.

## Figures recorded before 2026-12-15

Figures recorded before 2026-12-15 measured card.markup under the pre-v1-e09-t13 schema wording. The
schema reaches the model with every markup call, not only with a repair. That is true of every report
above except v1-e09-t13's candidate, including the three others that still replay: a first markup call's key
covers the schema's name, not its text, so those answers replay under today's wording without having
been given under it.
