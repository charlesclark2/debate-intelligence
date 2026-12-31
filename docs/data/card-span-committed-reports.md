<!-- docs-index: Which committed card span reports replay from dev, and why 25 are records that do not -->
# Committed card span reports: which replay from dev

The card span evaluation's committed reports (`tests/evals/baselines/card_spans/`) are replays of
recordings kept on the operator's Mac. This page says, for each one, whether dev can replay it today.
It is checked offline by `scripts/run_card_span_eval.py --as-recorded`. The pin
`COMMITTED_REPORTS_REPRODUCE` (`tests/evals/card_spans/test_card_span_runner.py`) holds the same
answer. Measured on 2026-12-17 (v1-e09-t23, then v1-e09-t25), on 2026-12-22 for
v1-e09-t36's eight, on 2026-12-23 for v1-e09-t18's six, on 2026-12-24 for v1-e09-t26's nine and for the
other 37 again (v1-e09-t43), and on 2026-12-25 for v1-e09-t48's one, v1-e09-t49's two, v1-e09-t55's one and v1-e09-t45's nine, and on 2026-12-26 for v1-e09-t62's one, v1-e09-t58's six, v1-e09-t39's six and v1-e09-t63's three. All 47 before v1-e09-t63's were replayed again that day. v1-e09-t54's six and v1-e09-t73's three were replayed on 2026-12-27, and v1-e09-t68's one on 2026-12-28. **60 of the 85 reports reproduce; 25 are records**, for one or more of three reasons.

**The 19 with `__golden-3` in their name were scored on version 3 of the golden set, the 35 with `__golden-2` on version 2, and the other 31 on version 1.** The set
has been at version 3 since v1-e09-t39 (2026-12-26, [golden-set-versions.md](golden-set-versions.md)). `--as-recorded` reads the version a report was
scored on, so 6 of those 31 replay against version 1's frozen files. All 6 were replayed that way on 2026-12-24 and
reproduced. The 35 replay against version 2's frozen files. No report is compared with one on another version. No report was edited.
`tests/evals/card_spans/test_golden_versions.py` fails if a committed report names a set or a split that is
not listed.

**All but 26 were made before long explanations were shortened** (v1-e09-t62). Such an answer was repaired then and is kept
now. Each of these 59 reports names no rule (`run.long_explanations`), so `--as-recorded` repairs those answers as its run
did, and 34 of them still reproduce. The 26 made under the rule are v1-e09-t62's one, v1-e09-t58's six, v1-e09-t39's six, v1-e09-t63's three, v1-e09-t54's six, v1-e09-t73's three and v1-e09-t68's one. A plain replay under the rule writes a report beside them, `<name>__explanations-shortened`,
when it kept any, and never writes over one of them.

**Every one was made before an answer that does not support its need stopped making a card** (v1-e09-t70, 2026-12-27).
A card whose answer said `tangential` was cut and scored then. It is a card not made now: its row is refused with
`EVIDENCE_DOES_NOT_SUPPORT_NEED`, scores nothing and asks for no markup. No report changes for it. `--as-recorded` reads from
a report's rows that such cards were cut and cuts them again, and a plain replay writes over no such report. The 24
dev reports that replay were replayed under the new rule on 2026-12-27, and all 24 reproduced, 11 of them with
such a card. The reports with held-out cards were not replayed that day.

**None of the 85 has `selection_before_markup`,** the selection scored apart from its markup (v1-e09-t38,
2026-12-28). A replay leaves the figure out when the report compared with it has none, so which reports replay did
not change and none was edited. A report that has it must reproduce it like any other figure. A plain replay writes
over no report without it. `--as-recorded REPORT --score-again-into FOLDER` writes the replay with the new figure
into a folder outside the checkout, for a report that reproduces.

## Dollars are not compared (v1-e05-t26, 2026-12-31)

* **Why.** A report's `cost_usd` is its tokens at the prices of the day it was made. A replay works its own out at
  today's prices, so the two differ once a price changes. `reproduces` leaves every `cost_usd` out, in each card's
  row, in the totals and in any nested block. Every other figure must match, each card's input and output tokens
  included. The same holds for a replay of a `--cuts-only` or `--cuts-from` recording.
* **A report keeps its dollars.** What a replay writes when it reproduces a recording or a committed report, a plain
  replay's report and `--score-again-into` included, carries that report's dollars and not today's. A replay that
  reproduces neither is another measurement, and is priced at today's.
* **What the command says.** When the totals differ, one line gives both: the recorded dollars, and the same tokens at
  today's prices.
* **Reports made before 2026-12-31 hold Claude's costs on Bedrock about 10% low.** They were priced at AWS's global
  price, and our routes pay the regional one. Costs on the Claude API were right. So two reports from either side of
  that day are compared by tokens, not by dollars.
* **One rule reads dollars.** `tests/evals/card_spans/markup_choice_rule.py` breaks a tie by the dollars a card cost.
  Give it reports from one side of that day only.

## Reason 1: the markup repairs' schema (13 reports, v1-e09-t23)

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
| `LabelledMarkup`, card.markup 2.0.0 (v1-e09-t18) | `df5e1bb631b6881181d1465d24eae945bd20732df65ab6ddb796979e972e5e0b` |

## Reason 2: a card cut partway through a paragraph (18 reports, v1-e09-t25)

* **The cut moves.** Since v1-e09-t25 every cut starts at its first paragraph's start and ends at its last
  paragraph's end ([card-span-paragraph-edges.md](card-span-paragraph-edges.md)).
* **card.markup is asked about the moved cut,** so a moved card's recorded markup answers no call this
  checkout makes. One such card stops a report's replay.
* **What a report records.** The number of its cards cut partway through a paragraph
  (`run.cards_cut_partway_through_a_paragraph`, absent for none). `--as-recorded` refuses a report that has
  any, before it replays. The counts were added to the 18 reports from a replay of their card.select
  answers; no score changed. No run since the move has any.
* **Seven reports stop for this reason alone,** and eleven of the 13 above have it too.

## Reason 3: a card cut as several passages (25 reports, v1-e09-t43)

* **The cut is joined.** Since v1-e09-t43 a cut of several passages runs from the first one's start to the last
  one's end, so nothing between its first and last word is left out
  ([ADR-0018](../adr/0018-card-evidence-omissions.md), amended 2026-12-23).
* **card.markup is asked about the joined cut,** so the markup recorded for such a card answers no call this
  checkout makes. One such card stops a report's replay.
* **What a report records.** The number of its cards cut as several passages
  (`run.cards_cut_as_several_passages`, absent for none), refused before a replay as in reason 2. The counts
  were added to the 25 reports from a replay of their card.select answers; no score changed.
* **Five reports stop for this reason alone:** v1-e09-t36's five on card.select 1.2.0. All 20 that already
  stopped have it too. Of the 56 that reproduce, 45 are on card.select 1.4.0, whose prompt asks for one stretch. The
  others are v1-e09-t48's on 1.1.0: 12 of its 30 answers named several passages, and it was recorded with them joined. v1-e09-t49's two are on 1.1.1: the answer used named one passage on every dev card and two on 2 of the 10 held-out cards (`pf-021`, `policy-002`), which were recorded joined.
  v1-e09-t55's is on v1-e09-t48's own cuts, and v1-e09-t62's is the same pair with long explanations shortened. v1-e09-t58's three on `policy-015` ask again about one of those cuts. v1-e09-t39's three of prod's state are v1-e09-t62's pair again, on version 3.

What joining does to selection F1 is in
[card-span-paragraph-edges.md](card-span-paragraph-edges.md#several-passages-joined-into-one).

## Every committed report

"Record" means a report that does not replay from this checkout. It stands as the record of what was
measured, and replays from an earlier commit:

* **The 13 with reason 1:** from `54f73ad`, dev's last commit before v1-e09-t13's merge. Each was replayed
  from that tree, offline, and reproduced (or, for the three marked "(snap-and-merge record)", replayed to
  the end).
* **The 7 with reason 2 and not reason 1:** from `c93d294`, dev before v1-e09-t25. Each was replayed from that tree,
  offline, and reproduced.
* **The 5 with reason 3 alone:** from `d17cd2c`, dev before v1-e09-t43. Each was replayed from that tree,
  offline, and reproduced.

"Cut partway" is the number of its cards cut partway through a paragraph, and "Several passages" the number
cut as several passages.

| Report | Repairs carried | Cut partway | Several passages | From dev |
|---|---|---|---|---|
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | card.select only | 10 | 2 | record (reasons 2, 3) |
| `card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6` | card.select, card.markup before t13 | 10 | 20 | record (reasons 1, 2, 3) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6` (promoted by v1-e09-t11, on version 1) | card.select, card.markup before t13 | 2 | 16 | record (reasons 1, 2, 3) |
| `card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__golden-2` (prod's baseline until v1-e09-t55, v1-e09-t48) | card.select, card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.1.1+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-2` (the one-passage pair, v1-e09-t49) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.1+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2` (the same pair on all 30 cards, v1-e09-t49) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2` (card.markup 2.0.0 on prod's own cuts, `config/promoted.yaml`'s until v1-e09-t62, v1-e09-t55) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-2__explanations-shortened` (the same pair with long explanations shortened, `config/promoted.yaml`'s until v1-e09-t67, v1-e09-t62) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__sample-1` (`config/promoted.yaml`'s until v1-e09-t68, from v1-e09-t67: prod's state on version 3, v1-e09-t39) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__sample-2` (prod's state on version 3, v1-e09-t39) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__sample-3` (prod's state on version 3, v1-e09-t39) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `…anthropic.claude-sonnet-4-6__dev` (snap-and-merge record) | card.select, card.markup before t13 | 1 | 9 | record (reasons 1, 2, 3) |
| `…anthropic.claude-sonnet-4-6__dev__replayed` | card.select, card.markup before t13 | 1 | 9 | record (reasons 1, 2, 3) |
| `…anthropic.claude-sonnet-4-6__held-out` (snap-and-merge record) | card.select, card.markup before t13 | 1 | 7 | record (reasons 1, 2, 3) |
| `…anthropic.claude-sonnet-4-6__held-out__replayed` | card.select, card.markup before t13 | 1 | 7 | record (reasons 1, 2, 3) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev` (snap-and-merge record) | card.select, card.markup before t13 | 1 | 8 | record (reasons 1, 2, 3) |
| `card.select-1.2.0+card.markup-1.2.0__anthropic.claude-sonnet-4-6__dev__replayed` | card.select, card.markup before t13 | 1 | 8 | record (reasons 1, 2, 3) |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5__dev` | none | 1 | 9 | record (reasons 2, 3) |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5` | none | 1 | 15 | record (reasons 2, 3) |
| `card.select-1.1.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` (the 1.1.0 hybrid) | card.markup before t13 | 0 | 16 | record (reasons 1, 3) |
| `card.select-1.1.0+card.markup-1.3.0__claude-sonnet-5-5` (v1-e09-t13's candidate) | card.markup since t13 | 1 | 14 | record (reasons 2, 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | card.select, card.markup before t13 | 1 | 7 | record (reasons 1, 2, 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` (dev's) | card.markup before t13 | 3 | 4 | record (reasons 1, 2, 3) |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | card.markup before t13 | 0 | 13 | record (reasons 1, 3) |
| `card.select-1.3.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | card.markup before t13 | 1 | 17 | record (reasons 1, 2, 3) |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` (the guidance arm, v1-e09-t17) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` (the guidance arm, v1-e09-t17) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` (the guidance arm, v1-e09-t17) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` (the baseline arm, v1-e09-t17) | card.markup since t13 | 1 | 5 | record (reasons 2, 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` (the baseline arm, v1-e09-t17) | card.markup since t13 | 2 | 4 | record (reasons 2, 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` (the baseline arm, v1-e09-t17) | card.markup since t13 | 3 | 4 | record (reasons 2, 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6+anthropic.claude-sonnet-4-6__dev` (v1-e09-t36) | card.markup since t13 | 0 | 10 | record (reason 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__dev` (v1-e09-t36) | card.markup since t13 | 0 | 14 | record (reason 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` (v1-e09-t36) | card.markup since t13 | 0 | 5 | record (reason 3) |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-6+anthropic.claude-sonnet-4-6__dev` (v1-e09-t36) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__dev` (v1-e09-t36) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` (v1-e09-t36) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__sample-4` (the baseline, v1-e09-t36) | card.markup since t13 | 0 | 3 | record (reason 3) |
| `card.select-1.2.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__held-out__sample-4` (the baseline, v1-e09-t36) | card.markup since t13 | 0 | 1 | record (reason 3) |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-4` (the baseline, v1-e09-t18) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-5` (the baseline, v1-e09-t18) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-6` (the baseline, v1-e09-t18) | card.markup since t13 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-4` (the new format, v1-e09-t18) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-5` (the new format, v1-e09-t18) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__golden-2__sample-6` (the new format, v1-e09-t18) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-4` (Sonnet 4.6, v1-e09-t26) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-5` (Sonnet 4.6, v1-e09-t26) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-6` (Sonnet 4.6, v1-e09-t26) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-2__sample-4` (Sonnet 5.5, v1-e09-t26) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-2__sample-5` (Sonnet 5.5, v1-e09-t26) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-2__sample-6` (Sonnet 5.5, v1-e09-t26) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__sample-4` (Sonnet 5.6, v1-e09-t26) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__sample-5` (Sonnet 5.6, v1-e09-t26) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__sample-6` (Sonnet 5.6, v1-e09-t26) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__whole-sentences__sample-4` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__whole-sentences__sample-5` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-2__whole-sentences__sample-6` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__whole-sentences__sample-4` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__whole-sentences__sample-5` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__whole-sentences__sample-6` (Sonnet 5.6, whole sentences, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__sample-4` (Sonnet 5.6, as answered, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__sample-5` (Sonnet 5.6, as answered, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__held-out__golden-2__sample-6` (Sonnet 5.6, as answered, v1-e09-t45) | none | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__dev__golden-2__sample-1__policy-015` (`policy-015` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__dev__golden-2__sample-2__policy-015` (`policy-015` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__dev__golden-2__sample-3__policy-015` (`policy-015` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-1__pf-010` (`pf-010` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-2__pf-010` (`pf-010` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.0.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__dev__golden-2__sample-3__pf-010` (`pf-010` asked about again, every word being underlined, v1-e09-t58) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-4` (dev's state on version 3's dev cards, v1-e09-t39) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-5` (dev's state on version 3's dev cards, v1-e09-t39) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-6` (dev's state on version 3's dev cards, v1-e09-t39) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-4` (the same answers with the second question on, v1-e09-t63) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-5` (the same answers with the second question on, v1-e09-t63) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.2.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-6` (the same answers with the second question on, v1-e09-t63) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-4` (card.markup 2.3.0 on Sonnet 5.6, which did not pass its rule, v1-e09-t54) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-5` (card.markup 2.3.0 on Sonnet 5.6, which did not pass its rule, v1-e09-t54) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-6__dev__golden-3__whole-sentences__sample-6` (card.markup 2.3.0 on Sonnet 5.6, which did not pass its rule, v1-e09-t54) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-3__whole-sentences__sample-4` (card.markup 2.3.0 on Sonnet 5.5, which did not pass its rule, v1-e09-t54) | none | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-3__whole-sentences__sample-5` (card.markup 2.3.0 on Sonnet 5.5, which did not pass its rule, v1-e09-t54) | card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.4.0+card.markup-2.3.0+card.mark_again-1.0.0__claude-sonnet-5-5@high+claude-sonnet-5-5__dev__golden-3__whole-sentences__sample-6` (card.markup 2.3.0 on Sonnet 5.5, which did not pass its rule, v1-e09-t54) | none | 0 | 0 | reproduces |
| `card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-3__explanations-shortened__sample-1` (prod's dev cards, `pf-033` asked about for one passage, v1-e09-t73) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-3__explanations-shortened__sample-2` (prod's dev cards, `pf-033` asked about for one passage, v1-e09-t73) | card.select | 0 | 0 | reproduces |
| `card.select-1.1.0+card.select_again-1.0.0+card.markup-2.0.0__anthropic.claude-sonnet-4-6__dev__golden-3__explanations-shortened__sample-3` (prod's dev cards, `pf-033` asked about for one passage, v1-e09-t73) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |
| `card.select-1.1.0+card.markup-2.0.0+card.mark_again-1.0.0__anthropic.claude-sonnet-4-6__golden-3__explanations-shortened__sample-1` (`config/promoted.yaml`'s since v1-e09-t68: prod's state on version 3 with the second question on, asked about `ld-013`, `policy-015` and `policy-022`) | card.select, card.markup 2.0.0 | 0 | 0 | reproduces |

## What a record still serves

* **Comparisons and the gate read figures, not replays.** `scripts/compare_card_span_reports.py` and
  the promotion gate (`scripts/compare_evals.py`) read a report's figures and never replay it. A record
  serves either one as it did before. The PM ruled that none of the 13 is recorded again (2026-12-17).
  Prod's pair was recorded anew on version 2 of the golden set (v1-e09-t48), which is another report.
* **Dev's configuration** since 2026-12-25 marks up every cut with card.markup 2.2.0 on Sonnet 5.6 at medium, its underlining
  grown to whole sentences. A typed cut selects with card.select 1.4.0 on Sonnet 5.5 at high, and v1-e09-t45's six
  `__whole-sentences` samples measured that ([the comparison](card-span-whole-sentences.md)). An untyped cut selects with 1.2.0,
  and that pair is unmeasured. Since 2026-12-26 it also asks `card.mark_again` about a card with every word underlined, and leaves
  whole sentences off a card they would fill (v1-e09-t58). v1-e09-t63's three measure that on version 3's dev cards. No answer among them needed the second question; on `ld-009` in sample 4 whole sentences were left off. From 2026-12-23 it was card.markup 2.0.0 on Sonnet 4.6, which v1-e09-t18's three measured.
* **Untyped cuts before 2026-12-23** ran card.select 1.2.0 on Sonnet 5.5 at high, with card.markup 1.1.0 on Sonnet
  4.6. The current-schema measurement of that is v1-e09-t17's three 1.2.0-high baseline samples, recorded from
  2026-12-17 on today's schema and cut before v1-e09-t25's move. The committed 1.2.0-high report stays
  the record that v1-e09-t16's ruling was made on. v1-e09-t36's sample 4 (2026-12-22) is the one measured
  since the move. It is a record too since v1-e09-t43, for its joined cuts.
* **v1-e09-t26's candidate, card.markup 2.2.0,** was compared with v1-e09-t18's 2.0.0 samples on the dev cards, and none
  of its three models passed ([the comparison](card-span-markup-right-sentences.md)).
* **v1-e09-t54's candidate, card.markup 2.3.0,** was compared with dev's state on version 3's dev cards, on Sonnet 5.6 and on
  Sonnet 5.5, and neither passed ([the comparison](card-span-markup-one-for-each-reason.md)). No pin names it.

## Figures recorded before 2026-12-15

Figures recorded before 2026-12-15 measured card.markup under the pre-v1-e09-t13 schema wording. The
schema reaches the model with every markup call, not only with a repair. That is true of every report
above except v1-e09-t13's candidate, v1-e09-t17's six samples, v1-e09-t36's eight reports, v1-e09-t18's six, v1-e09-t26's nine, v1-e09-t48's one, v1-e09-t49's two, v1-e09-t55's one, v1-e09-t62's one, v1-e09-t58's six, v1-e09-t45's nine, v1-e09-t39's six and v1-e09-t54's six. A first markup call's key covers the
schema's name, not its text, so such an answer can replay under today's wording without having been given
under it.
