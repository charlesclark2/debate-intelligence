<!-- docs-index: How many golden cards' cuts move to their paragraphs' edges at each card.select version, by replay, and what the move leaves: untyped cuts of several passages -->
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

## Known limit: a cut of several passages is not joined

The coach's answer goes further: a card is one stretch, so paragraphs 1, 3 and 7 are cut as 1 to 7. The PM
ruled that out of the code (2026-12-17, ruling Q1 B), because joining passages however far apart they are
adds up to 9,461 words to one card on prod's version, and on 1.2.0 at high lowers more cuts' F1 (10) than it
raises (7).

| What still breaks the rule after the move | Cards |
|---|---|
| **Untyped cuts of several passages, 1.2.0 at high** (committed; samples 1, 2, 3) | **4; 5, 4, 4 of 30** |
| Untyped cuts of several passages, 1.1.0 on Sonnet 4.6 (prod's version) | 16 of 30 |
| Of those 16, a middle edge partway through a paragraph | 2 |
| Typed cuts, 1.4.0 at high (three samples) | 0 of 90 |

On 1.2.0 at high every one of these cuts skips whole paragraphs; none has a middle edge partway through
one. A typed cut already comes back as one stretch, because card.select 1.4.0's prompt asks for it.
