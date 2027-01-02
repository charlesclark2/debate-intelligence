# The synthetic caselist with sorted cards (`v1-e32-t76`)

A card that no team labelled gets its role from a model, and is marked `Sorted by AI` wherever that role is
shown. Where any copy of a card has a team's label, no model is asked and the role most teams gave is every
team's. This is the report with the stage on, written by hand before the stage was run on it. Every tag here
is made up, and the "model" is [`edits.yaml`](edits.yaml)'s list of answers.

| File | What it holds |
|---|---|
| `edits.yaml` | Two cards' headings, changed from [`../synthetic_caselist`](../synthetic_caselist/README.md), and the model's answers |
| `impact_sections.md` | report.md's "Advantages: impact cards" and "Disadvantages: impact cards" sections |
| `impact_cards_rows.csv` | impact_cards.csv from its header row on |

Through 2026-09-15. Teams: `a1` is `XX`, `a2` `ZZ`, `a3` `VV`, `a4` `KK`, `a5` `QQ`, `a6` `JJ`; `b1` is `YY` and
`JJ`, `b2` `QQ`, `b3` `WW`, `b4` `YY`, `b5` `ZZ`, `b6` `WW`. A number is a cluster.

## Cards a team's label settles

* **2, Costs advantage.** `a1`'s copy opens with `Extinction`, so it is an impact. `a2`, `a3` and `a5` label
  nothing. All four teams count in the impact row, with no mark, and the row shows `a1`'s labelled copy.
* **6, Innovation advantage.** `a2` has it under `IL`. `a4` and `a6` label nothing. Internal link, three teams.
* **14, Spending DA.** `b1`'s two teams have it under a link heading and `b2`'s one under an impact heading.
  Link wins, with `b5`'s team too: four. It is no impact row any more.

That is 3 cards, and no card is tied.

## Cards the model is asked about

| Cluster | Position | Teams | Answer |
|---|---|---|---|
| 38 | Costs advantage | 1 | uniqueness |
| 39 | Spending DA | 1 | impact: rank 2, since 39 comes before 42 |
| 41 | Spending DA | 1 | internal link: also what rank 3 runs through, and named so in impact_cards.csv |
| 20 | Midterms DA | 2 | internal link, asked with `b3`'s tag, the first in text order |
| 24 | Provider strikes DA | 1 | framework: the Framework row |

`b4`'s tag for 20 shares three of the seven words the two tags hold, under half: 1 card with unlike tags. The
row shows `b3`'s tag, the one that was asked about.

Cluster 43 is under the team's own `AT:` heading and is not asked about.

## What stays as the teams' labels make it

The two counts of documents with no labelled impact, and with no scenario heading and no role label.
