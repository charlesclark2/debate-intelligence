<!-- docs-index: How many golden cards' cuts move to their paragraphs' edges at each card.select version, by replay, and what joining a cut's several passages into one does to them -->
# Cuts moved to their paragraphs' edges: the replayed counts

The coach's rule (CQ2) is that a card never includes part of a paragraph. Since v1-e09-t25
`CardSelector` applies part of it in code, for every card.select version, typed or not:

* **Start:** the cut's first passage starts at its paragraph's first character.
* **End:** the cut's last passage ends at its paragraph's last character.

Only offsets move. The evidence is still sliced from the snapshot and verified, and card.markup is asked
about the moved cut. The rule is in `packages/debate_core/src/debate_core/evidence/paragraph_edges.py`.

Measured on 2026-12-17 on the 30 golden cards, by replaying each committed report's recorded card.select
answers through the shipped code with the move off and on. No model was called. With the move off, every
card's selection size equals its committed row (cards the report refused are left out).

## Cards moved

"Cards" counts the cards whose cut moved at either end. "Start" and "End" count each end, so a card moved
at both is in both. F1 is mean selection F1 without and with the move; a card refused only at its markup
is scored here on its selection, so these can read higher than the report's own figure.

| Recording (30 cards unless said) | Cards | Start | End | Words added | Selection F1 |
|---|---|---|---|---|---|
| **1.2.0 high, committed (dev's version)** | **3** | 1 (`ld-003`, 15 words) | 2 (`ld-016`, `policy-014`) | 96 | 0.626 to 0.631 |
| 1.2.0 high, v1-e09-t17 baseline sample 1 | 1 | 0 | 1 (`ld-016`) | 50 | 0.561 to 0.563 |
| 1.2.0 high, sample 2 | 2 | 0 | 2 (`ld-016`, `policy-005`) | 116 | 0.576 to 0.585 |
| 1.2.0 high, sample 3 | 3 | 0 | 3 (`ld-016`, `policy-005`, `policy-014`) | 147 | 0.619 to 0.633 |
| 1.4.0 high, guidance samples 1, 2, 3 (typed cuts) | 0, 0, 0 | 0 | 0 | 0 | unchanged |
| **1.1.0 on Sonnet 4.6 (prod's version)** | **2** | 1 (`pf-003`, 29 words) | 1 (`ld-016`, 31 words) | 60 | 0.521 to 0.522 |
| 1.1.0 on Sonnet 5.5, medium | 1 | 0 | 1 (`ld-016`) | 65 | 0.546 to 0.548 |
| 1.1.0 on Sonnet 5.5, medium, dev split (20 cards) | 1 | 0 | 1 (`ld-016`) | 65 | 0.534 to 0.538 |
| 1.1.0 with card.markup 1.3.0 (v1-e09-t13's candidate) | 1 | 0 | 1 (`ld-016`) | 50 | 0.576 to 0.578 |
| 1.1.0 hybrid, medium | 0 | 0 | 0 | 0 | unchanged |
| 1.2.0 medium | 1 | 0 | 1 (`ld-016`) | 9 | 0.533 to 0.533 |
| 1.2.0 on Sonnet 4.6, dev split (20 cards) | 1 | 1 (`policy-015`, 55 words) | 0 | 55 | 0.511 to 0.521 |
| 1.3.0 medium | 0 | 0 | 0 | 0 | unchanged |
| 1.3.0 high | 1 | 1 (`ld-003`, 15 words) | 0 | 15 | 0.636 to 0.637 |
| 1.0.0 on Sonnet 4.6 | 10 | 6 | 8 | 877 | 0.348 to 0.413 |
| 1.0.0 on Haiku 4.5 | 10 | 5 | 10 | 1,065 | 0.210 to 0.281 |

* **`ld-003` is the one start moved on 1.2.0 at high,** as v1-e09-t17 expected, by 15 words.
* **The move lowers a card's F1 once** in all these recordings: `ld-016` on 1.1.0 with Sonnet 4.6, by 0.003.
* **What it costs:** 7 committed reports no longer replay from dev
  ([card-span-committed-reports.md](card-span-committed-reports.md)).

## Several passages joined into one

The coach's answer goes further: a card is one stretch, so paragraphs 1, 3 and 7 are cut as 1 to 7.
v1-e09-t25 left that out of the code (the PM's ruling Q1 B of 2026-12-17). **Since v1-e09-t43 the code does
it, at every card.select version** (the PM's ruling of 2026-12-23): NSDA and WDCA rules do not allow a card to
leave out text between its first and last words, so the F1 below did not decide it.

Measured on 2026-12-24 as above: each committed report's recorded card.select answers replayed through the
shipped code, the join off and on, with v1-e09-t25's move on in both. No model was called. "Joined" counts the
cards whose answer named several passages. "Over 3,000" counts those whose join adds more than 3,000
characters, which `cut` reports. The 21 reports on card.select 1.4.0 have none, so nothing changes in them
(v1-e09-t26's nine were replayed on 2026-12-25).

| Recording (30 cards unless said) | Joined | Over 3,000 | Most words added to a card | Selection F1 | Cards up, down |
|---|---|---|---|---|---|
| **1.2.0 high on Sonnet 5.5, committed** | **4** | 0 | 286 | 0.631 to 0.627 | 1, 3 |
| 1.2.0 high, v1-e09-t17 baseline sample 1 | 5 | 0 | 359 | 0.563 to 0.574 | 2, 3 |
| 1.2.0 high, sample 2 | 4 | 1 | 650 | 0.585 to 0.599 | 2, 2 |
| 1.2.0 high, sample 3 | 4 | 1 | 623 | 0.632 to 0.643 | 2, 2 |
| 1.2.0 high, sample 4, dev split (20 cards) | 3 | 1 | 625 | 0.603 to 0.626 | 2, 1 |
| 1.2.0 high, sample 4, held-out split (10 cards) | 1 | 0 | 58 | 0.570 to 0.564 | 0, 1 |
| **1.1.0 on Sonnet 4.6 (prod's version)** | **16** | 8 | 9,461 | 0.522 to 0.549 | 7, 9 |
| the same, dev split (20 cards; two reports) | 9 | 5 | 2,449 | 0.514 to 0.557 | 4, 5 |
| the same, held-out split (10 cards; two reports) | 7 | 3 | 9,461 | 0.538 to 0.533 | 3, 4 |
| 1.1.0 on Sonnet 5.5, medium | 15 | 3 | 5,813 | 0.548 to 0.575 | 8, 7 |
| 1.1.0 on Sonnet 5.5, medium, dev split (20 cards) | 9 | 2 | 2,553 | 0.537 to 0.595 | 7, 2 |
| 1.1.0 with card.markup 1.3.0 (v1-e09-t13's candidate) | 14 | 3 | 5,813 | 0.578 to 0.601 | 9, 5 |
| 1.1.0 hybrid, medium | 16 | 3 | 5,813 | 0.543 to 0.594 | 10, 6 |
| 1.2.0 medium | 7 | 2 | 628 | 0.533 to 0.570 | 4, 1 |
| 1.2.0 on Sonnet 5.6, medium, dev split (20 cards) | 10 | 5 | 2,466 | 0.668 to 0.673 | 5, 5 |
| 1.2.0 on Sonnet 5.6, high, dev split (20 cards) | 14 | 7 | 2,466 | 0.668 to 0.665 | 7, 6 |
| 1.2.0 on Sonnet 5.6, high, held-out split (10 cards) | 5 | 3 | 5,469 | 0.569 to 0.653 | 3, 2 |
| 1.2.0 on Sonnet 4.6, dev split (20 cards; two reports) | 8 | 4 | 2,515 | 0.521 to 0.572 | 4, 3 |
| 1.3.0 medium | 13 | 5 | 2,612 | 0.598 to 0.609 | 5, 5 |
| 1.3.0 high | 17 | 6 | 5,613 | 0.637 to 0.610 | 8, 9 |
| 1.0.0 on Sonnet 4.6 | 20 | 6 | 2,553 | 0.413 to 0.514 | 13, 3 |
| 1.0.0 on Haiku 4.5 | 2 | 1 | 493 | 0.281 to 0.305 | 2, 0 |

* **Mean F1 rises in 19 of the 25 reports and falls in 6,** by at most 0.027 (1.3.0 at high).
* **Three of the 20 cards on 1.0.0 with Sonnet 4.6 lose no words when joined:** their passages were
  neighbouring paragraphs, with only the break between them.
* **What it costs:** 5 more committed reports no longer replay from dev
  ([card-span-committed-reports.md](card-span-committed-reports.md)).
