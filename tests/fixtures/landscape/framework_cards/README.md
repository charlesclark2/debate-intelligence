# The synthetic caselist with framework cards (`v1-e32-t75`)

A card that says how to compare impacts, or which ethics to judge by, is a **framework card**. Until
`v1-e32-t75` its tag could make it the top impact of an advantage, because the tag opens with `extinction`.
Now it fills no impact row, no link-chain role and no row of impact_cards.csv. It prints in a row of its own,
`Framework`, last in the position's impact table. It stays in the position, its team count and top_cards.csv.
A team's own Impact heading over such a card wins: the card stays an impact (the PM's rulings of 2027-01-01).

Every tag here is made up. This directory's [`edits.yaml`](edits.yaml) changes six tags and nothing else:

| File | What it holds |
|---|---|
| `edits.yaml` | The six tag edits, by file and paragraph |
| `impact_sections.md` | report.md's "Advantages: impact cards" and "Disadvantages: impact cards" sections, written by hand |
| `impact_cards.csv` | The whole impact_cards.csv, written by hand from `../golden/impact_cards.csv` |

Everything else report.md holds is `../golden/report.md`'s but for the header's count of tags left empty.

## The edits, through 2026-09-15, by hand

Teams: `a1` is `XX`, `a3` `VV`, `a4` `KK`, `a5` `QQ`, `b6` `WW`.

| Card | Cluster | New tag | Framework by |
|---|---|---|---|
| `a1` paragraph 6 | 2 | `[2] Extinction outweighs---future people count too` | `extinction outweighs`, past the number |
| `a3` paragraph 3 | 2 | the same | the same |
| `a5` paragraph 9 | 38 | `Default to util in every round` | `util` |
| `a4` paragraph 0 | 6 | `The aff wins under any framework, per Birchmoor` | `any framework` |
| `a4` paragraph 3 | 3 | `Extinction comes first: drug prices set the odds` | nothing: its heading `drug prices impact` wins |
| `b6` paragraph 3 | 24 | `Judge by consequentialism, not by rights` | `consequentialism` |

## What the report says

**Costs advantage.**
* **Impact cards.** `a1`'s copy of cluster 2 was rank 1 and is no impact now. Cluster 3 (`a4`, by its heading)
  and cluster 37 (`a3`'s `Extinction from a debt crisis`) move up to ranks 1 and 2.
* **The Framework row.** Two clusters hold a framework card: 2, with two teams (`XX`, `VV`), and 38, with one
  (`QQ`). One row shows, the most-read: cluster 2. Its two copies carry the same tag and two cites, `Okafor 25`
  and `Okafor '25`, one each, so the first in text order shows.
* **What each impact runs through.** `economic collapse` still has its two teams, but no rank is filed under
  it. Neither rank has a scenario, an internal link or a link, and the card above each is in another block. So
  nothing names a rank, and the block is left out.
* **The link chain.** Impact is the new rank 1 and Solvency is as before. The other four roles are one line.

**Innovation advantage.** It has no impact card, and one framework card (`a4`, `KK`). Its tag holds
`birchmoor`, a school's word, so the cell is left empty and counted in the header with the impact cards: 1.

**Advantage documents.** `a3` and `a4` carry an impact, and `a1` no longer does: 4 of 6 have none, up from 3.
`a1` keeps its scenario heading and `a5` its own, so 1 of 6 (`a6`) has no scenario heading and no role label.

**Provider strikes DA.** `b6`'s card is under `impact turns`, which labels nothing, so the position has no
impact card and one framework card. Every role is empty, so the one line stands alone, with no table.

**The other DAs** are `../golden/report.md`'s, unchanged.

**top_cards.csv.** Cluster 2 still has four teams under the Costs advantage, `VV` by its framework copy alone,
and cluster 38 is still listed, with its new tag.
