<!-- docs-index: The golden set's three versions: what each repair changed, the labels' effect on saved answers, and version 3's baselines, floors and labels with more than one part (v1-e09-t37, v1-e09-t39) -->
# The golden set's versions, and the labels' effect

**The golden set is at version 3 since 2026-12-26 (`v1-e09-t39`).** A new card span report is scored on it, holds
`__golden-3` in its name, and is never compared with a report on version 1 or 2. Version 3 has 41 cases: 27 on dev and
14 on held-out. How the versions are kept, and how to make the next one, is in the
[corpus README](../../tests/fixtures/golden_cards/README.md#the-set-has-versions). The labels' effect comes from
offline scoring of saved answers, with no model asked. Version 3's baselines were recorded by the operator on 2026-12-26.

**The set's three PDFs, `ld-007`, `ld-009` and `pf-014`, were read with pypdf 6.21.2, by their snapshot records.** The lock moved to 7.4.2 on 2026-12-27 (`v1-e41-t45`), and their saved text was not made again, so it keeps the words 6.21.2 splits.

## Version 3

Eight cards are repaired and ten are added, all by the coach's rulings of 2026-12-26. No case moved between splits.

**An eleventh card, `ld-025`, was taken out before the version was merged** (the coach's decision and the PM's ruling, 2026-12-26). Its label had two parts, 534 and 792
characters long, with 14,916 characters of the article between them. The coach's rule of 2026-12-23 is that no text inside a card is left out. The reason is that rule,
and not a score. Nothing replaces it, and its number is not used again. It was the only held-out kritik card, so held-out has none.

| Card | Change | Asked again? |
|---|---|---|
| `ld-003` | Cut down to 112 words; new tag | Yes, the tag is the question |
| `ld-013` | New tag, and two broken underlines mended | Yes |
| `pf-022` | New tag, and 168 words | Yes |
| `ld-016` | Ends at 876 words, not 1,096 | No: rescored below |
| `ld-017` | Runs to 2,437 words, not 2,020 | No: rescored below |
| `pf-010` | 493 words; the figure that proves the tag is underlined | No: rescored below |
| `pf-001`, `pf-026` | Stop once the claim is proved | No: rescored below |
| `ld-020` to `ld-024`, `policy-018` to `policy-022` | Added | Yes, never recorded |

| Added card | Type | Split |
|---|---|---|
| `policy-019`, `policy-021`, `ld-024` | uniqueness | dev |
| `policy-020`, `policy-022` | uniqueness | held-out |
| `ld-020` | kritik | dev |
| `ld-021`, `ld-023` | link | dev |
| `ld-022` | impact | held-out |
| `policy-018` | answers | dev |

All ten are the coach's own cuts or re-cuts, so each grades selection and underlining. The split was fixed by a rule, and
committed, before any score on them.

| Cases by type | Uniqueness | Link | Internal link | Impact | Answers | Kritik | All |
|---|---|---|---|---|---|---|---|
| Dev, version 2 → 3 | 1 → 4 | 4 → 6 | 3 → 3 | 4 → 4 | 8 → 9 | 0 → 1 | 20 → 27 |
| Held-out, version 2 → 3 | 2 → 4 | 2 → 2 | 2 → 2 | 4 → 5 | 1 → 1 | 0 → 0 | 11 → 14 |

By event, dev has 10 LD, 9 PF and 8 Policy cases, and held-out has 4 LD, 5 PF and 5 Policy. On dev, `ld-017` holds 17% of the coach's
selected characters. On held-out the largest shares are `pf-003`'s 20% and `policy-002`'s 19%.

### The labels' effect, version 2 to version 3

Each row is one saved answer scored under both labels, so **the change is what the repair did, never what a model or a
prompt did. No model or prompt is chosen from this table.** Each answer first reproduced its committed report's own counts under
version 2. Prod's state is card.select 1.1.0 with card.markup 2.0.0, and dev's is card.select 1.4.0 with card.markup 2.2.0 and
whole sentences.

| Card | State | Selection F1 | Underline precision | Underline recall |
|---|---|---|---|---|
| `ld-016` | prod's | 0.181 → 0.225 (+0.045) | 0.409 → 0.409 (+0.000) | 0.085 → 0.124 (+0.039) |
| `ld-016` | dev's, sample 4 | 0.837 → 0.958 (+0.121) | 0.507 → 0.507 (+0.000) | 0.317 → 0.462 (+0.146) |
| `ld-016` | dev's, sample 5 | 0.837 → 0.958 (+0.121) | 0.462 → 0.462 (+0.000) | 0.373 → 0.545 (+0.172) |
| `ld-016` | dev's, sample 6 | 0.837 → 0.958 (+0.121) | 0.454 → 0.454 (+0.000) | 0.357 → 0.520 (+0.164) |
| `ld-017` | prod's | 0.904 → 0.999 (+0.095) | 0.322 → 0.322 (+0.000) | 0.490 → 0.490 (+0.000) |
| `ld-017` | dev's, sample 4 | 0.192 → 0.161 (-0.031) | 0.520 → 0.520 (+0.000) | 0.121 → 0.121 (+0.000) |
| `ld-017` | dev's, sample 5 | 0.192 → 0.161 (-0.031) | 0.520 → 0.520 (+0.000) | 0.121 → 0.121 (+0.000) |
| `ld-017` | dev's, sample 6 | 0.192 → 0.161 (-0.031) | 0.520 → 0.520 (+0.000) | 0.121 → 0.121 (+0.000) |
| `pf-001` | prod's | 0.475 → 0.568 (+0.093) | 0.236 → 0.236 (+0.000) | 0.544 → 0.756 (+0.212) |
| `pf-010` | prod's | 0.151 → 0.202 (+0.051) | 0.000 → 0.193 (+0.193) | 0.000 → 0.325 (+0.325) |
| `pf-010` | dev's, sample 4 | 0.355 → 0.472 (+0.117) | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) |
| `pf-010` | dev's, sample 5 | 0.622 → 0.784 (+0.162) | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) |
| `pf-010` | dev's, sample 6 | 0.504 → 0.650 (+0.146) | 0.000 → 0.148 (+0.148) | 0.000 → 0.325 (+0.325) |
| `pf-026` | prod's | 0.366 → 0.327 (-0.039) | 0.228 → 0.185 (-0.043) | 0.718 → 0.705 (-0.013) |
| `pf-026` | dev's, sample 4 | 0.366 → 0.327 (-0.039) | 0.306 → 0.243 (-0.063) | 0.852 → 0.821 (-0.031) |
| `pf-026` | dev's, sample 5 | 0.366 → 0.327 (-0.039) | 0.306 → 0.243 (-0.063) | 0.852 → 0.821 (-0.031) |
| `pf-026` | dev's, sample 6 | 0.366 → 0.327 (-0.039) | 0.344 → 0.273 (-0.071) | 0.852 → 0.821 (-0.031) |

* **The answers for `ld-017` that rise are prod's kind,** which already ran past the old end. Dev's three stop far earlier, so the
  longer label lowers them.
* **`pf-026` falls** because the answers take in the examples the coach's rule now leaves out.
* **`pf-001` is held-out, so only prod's answer is here.** Dev's state has no held-out figures on version 3 until `v1-e09-t78` records them.
* **On the four dev cards every committed version 2 report was read, not only these.** That is 92 saved answers, and they move the same way: `ld-016`'s
  and `pf-010`'s selection F1 rise in all 23, `ld-017`'s falls in 20 of 23 and `pf-026`'s in 21 of 23. Several reports are replays of one
  recording, so these are not 92 independent answers.

To run the four dev cards again, on the Mac that holds the saved answers (a few seconds). Do not add a held-out card: the command scores every
state's answers, dev's among them.

```zsh
.venv/bin/python -m tests.evals.card_spans.label_effect --card ld-016 --card ld-017 --card pf-010 --card pf-026
```

### Version 3's baselines

Recorded on 2026-12-26, three samples each, and committed as six reports. No card was refused, no text was unsupported, and every replay reproduces its report.
Each figure is the mean per card (macro). `policy-002` and `policy-016`
are one card under two case ids, asked and scored once. So prod's 41 cases are 40 cards, and the 14 held-out cases are 13. The six reports were made again from the same saved
answers when `ld-025` was taken out, with no model call. Every other card's figures are the same as before.

**Never average prod's three samples over the whole set.** The 27 cards that were not recorded again hold one saved answer, copied into each sample. Only the
13 recorded cards have three answers of their own. So the two groups stand in separate tables below, and are different cards: do not compare one group with the other.

#### Prod's state: card.select 1.1.0 and card.markup 2.0.0 on Sonnet 4.6

What each sample's report says, over all its cards. This is what the promotion gate reads, one sample at a time.

| Split | Event | Cards | Selection F1, samples 1 / 2 / 3 | Underline recall, samples 1 / 2 / 3 |
|---|---|---|---|---|
| All | overall | 40 | 0.680 / 0.680 / 0.681 | 0.567 / 0.564 / 0.561 |
| All | Policy | 12 | 0.731 / 0.731 / 0.731 | 0.573 / 0.552 / 0.574 |
| All | LD | 14 | 0.760 / 0.760 / 0.764 | 0.589 / 0.601 / 0.571 |
| All | PF | 14 | 0.555 / 0.555 / 0.555 | 0.539 / 0.539 / 0.539 |
| Dev | overall | 27 | 0.657 / 0.657 / 0.659 | 0.518 / 0.520 / 0.521 |
| Dev | Policy | 8 | 0.683 / 0.683 / 0.683 | 0.540 / 0.527 / 0.565 |
| Dev | LD | 10 | 0.791 / 0.791 / 0.797 | 0.541 / 0.557 / 0.529 |
| Dev | PF | 9 | 0.484 / 0.484 / 0.484 | 0.473 / 0.473 / 0.473 |
| Held-out | overall | 13 | 0.728 / 0.728 / 0.728 | 0.668 / 0.657 / 0.643 |
| Held-out | Policy | 4 | 0.828 / 0.828 / 0.828 | 0.639 / 0.601 / 0.594 |
| Held-out | LD | 4 | 0.682 / 0.682 / 0.682 | 0.711 / 0.711 / 0.675 |
| Held-out | PF | 5 | 0.684 / 0.684 / 0.684 | 0.657 / 0.657 / 0.657 |

**The 27 cards with one saved answer:**

| Split | Event | Cards | Selection F1 | Underline recall |
|---|---|---|---|---|
| Dev | overall | 17 | 0.558 | 0.479 |
| Dev | Policy | 5 | 0.550 | 0.493 |
| Dev | LD | 4 | 0.776 | 0.500 |
| Dev | PF | 8 | 0.454 | 0.459 |
| Held-out | overall | 10 | 0.753 | 0.631 |
| Held-out | Policy | 2 | 0.958 | 0.382 |
| Held-out | LD | 3 | 0.730 | 0.753 |
| Held-out | PF | 5 | 0.684 | 0.657 |

**The 13 newly recorded cards, three answers each:**

| Split | Event | Cards | Selection F1, samples 1 / 2 / 3 | Underline recall, samples 1 / 2 / 3 |
|---|---|---|---|---|
| Dev | overall | 10 | 0.824 / 0.824 / 0.831 | 0.585 / 0.590 / 0.592 |
| Dev | Policy | 3 | 0.905 / 0.905 / 0.905 | 0.617 / 0.583 / 0.683 |
| Dev | LD | 6 | 0.800 / 0.800 / 0.811 | 0.569 / 0.595 / 0.548 |
| Dev | PF | 1 | 0.727 / 0.727 / 0.727 | 0.584 / 0.584 / 0.584 |
| Held-out | overall | 3 | 0.644 / 0.644 / 0.644 | 0.791 / 0.741 / 0.685 |
| Held-out | Policy | 2 | 0.698 / 0.698 / 0.698 | 0.895 / 0.821 / 0.806 |
| Held-out | LD | 1 | 0.537 / 0.537 / 0.537 | 0.583 / 0.583 / 0.441 |

No PF card on held-out was recorded again. An event here has one to six cards, so a figure can turn on a single card.

#### Dev's state, on the dev split alone

card.select 1.4.0 on Sonnet 5.5 at high, card.markup 2.2.0 on Sonnet 5.6 at medium, whole sentences. Every card has three answers of its own.

| Event | Cards | Selection F1, samples 4 / 5 / 6 | Underline recall, samples 4 / 5 / 6 |
|---|---|---|---|
| overall | 27 | 0.720 / 0.767 / 0.750 | 0.545 / 0.584 / 0.556 |
| Policy | 8 | 0.768 / 0.867 / 0.854 | 0.666 / 0.695 / 0.665 |
| LD | 10 | 0.702 / 0.722 / 0.729 | 0.429 / 0.482 / 0.434 |
| PF | 9 | 0.697 / 0.729 / 0.680 | 0.568 / 0.600 / 0.594 |

**Dev's state has no held-out figures on version 3.** `v1-e09-t63`'s candidate, which was dev's state, missed its rule on dev, so held-out was
not recorded. The one look goes to the next candidate (`v1-e09-t78`), after that one passes a rule of its own on dev. So nothing here scores dev's state on a held-out card.

#### The floors for version 3

**The PM approved these on 2026-12-26,** LD's after `ld-025` was taken out. `config/eval_thresholds.yaml` holds them since `v1-e09-t67`, and the gate applies them: they are on `main` since that day (#1180).
The rule is version 2's: prod's baseline for each event over both splits, less 5 points, rounded down. The baseline is sample 1, which `config/promoted.yaml` names since `v1-e09-t67`.

| Event | Selection F1: sample 1 → floor | Underline recall: sample 1 → floor | Lowest underline recall of the three samples |
|---|---|---|---|
| Policy | 0.731 → **0.68** | 0.573 → **0.52** | 0.552 |
| LD | 0.760 → **0.70** | 0.589 → **0.53** | 0.571 |
| PF | 0.555 → **0.50** | 0.539 → **0.48** | 0.539 |

All three samples of prod's state clear these floors. They are higher than version 2's because the cards changed, not because anything cuts better.

#### Chance alone can fail the gate's 2-point rule

The gate lets held-out selection F1 and underline recall fall at most 2 points below the baseline. **With sample 1 as the baseline and the same prompts and model, sample 3
fails:** its held-out underline recall is 0.643 against 0.668, which is 2.4 points lower. Sample 2 passes. Only 3 of the 13 held-out cards were asked again,
so the real spread between two runs is probably wider than this. Selection F1 hardly moves: 0.728 in all three.
The PM kept the rule and sample 1 on 2026-12-26: a miss still blocks a pin.

#### What the recordings cost

| Baseline | Cards asked | New spend, samples in order | In all | Cap a sample |
|---|---|---|---|---|
| Dev's | 10 | $0.47, $0.47, $0.47 | $1.41 | $1.60 |
| Prod's | 14 | $0.72, $0.67, $0.71 | $2.10 | $2.00 |

These are what was spent, `ld-025`'s $0.36 included. A report's own cost is about $1.38 for dev's and $2.35 for prod's: it counts the saved answers it reused, and not `ld-025`.

### Labels with more than one part

A label has more than one part where the coach's card does not hold what the saved page has at that point. Version 3 has 15 such cases, which are 14 cards. **No gap holds the
article's own running text.** Each is something the page puts between or inside its paragraphs, or the article's own ellipsis. None is changed: the PM rules on them later.

| Case | Split | Gaps, in characters | What each gap is |
|---|---|---|---|
| `ld-007` | held-out | 359 | A footnote at the foot of a page, in two blocks of 86 and 267. The sentence goes on over the page |
| `ld-009` | dev | 20, 3, 1, 1 | A page header; a full stop and a paragraph break; two ellipses |
| `ld-015` | held-out | 2 | An ellipsis |
| `ld-017` | dev | 29, 5 | An illustration's credit; an ellipsis |
| `ld-021` | dev | 2, 1 | Two ellipses |
| `pf-001` | held-out | 4 | An ellipsis |
| `pf-003` | held-out | 36, 54, 3 | Two headings; an ellipsis |
| `pf-004` | dev | 1, 2 | Two ellipses |
| `pf-008` | dev | 3, 3 | Two ellipses |
| `pf-014` | held-out | 23, 3, 215 | A page header; an ellipsis; footnotes in three blocks (69, 29 and 64) and the next page's header (43) |
| `policy-002`, `policy-016` | held-out | 2 | An ellipsis |
| `policy-003` | dev | 3 | An ellipsis |
| `policy-006` | dev | 3 | An ellipsis |
| `policy-018` | dev | 28, 42 | Two headings. Its card shows no mark there: `case.json` says `omission_cut` false |

The held-out gaps were sorted by a script, and nobody read their text. It used where each block stands on the page, its type size, and the page's own HTML. The footnotes are in
9 or 10 point type at the foot of a page whose body is 11 or 12. The page headers are the first line of a page. `pf-003`'s headings are short bold lines, each a paragraph of its own.

`import_golden_card.py check --snapshots` prints these gaps from the saved pages, by case, place, size and kind
(`v1-e09-t69`). It fails on a gap of running text the coach has not approved, and such a card can no longer be recorded
or labelled.

### What version 3 still needs

* **The next candidate on held-out:** `v1-e09-t78`, one look. `v1-e09-t63` did not use it.
* **Prod's baseline and floors on `main`:** done on 2026-12-26 (`v1-e09-t67`, #1180), with nothing recorded, so a card change can be promoted again. The steps are in the [promotion runbook](../runbooks/prompt-promotion.md#moving-the-baseline-to-a-new-golden-set).

## Version 2

The coach repaired five held-out cards, and the 20 dev cards did not change. The PM ruled on 2026-12-22 (`v1-e09-t37`). Every card span
figure recorded before it, `v1-e09-t36`'s included, is on version 1.

### What changed

| Card | Change | Asked again? |
|---|---|---|
| `ld-007` | Underlining moved to the argument; its last sentence finished | No: rescored below |
| `pf-001` | Eight one- and two-word underlines removed | No: rescored below |
| `pf-003` | Starts at its paragraph's first word; new tag | Yes, the tag is the question |
| `pf-021` | Cut to two paragraphs (399 words); new tag | Yes |
| `ld-011` → `ld-019` | Replaced by a new card | Yes |

**One card no longer dominates the pooled figures.** On held-out, `pf-021` held 42% of the coach's selected
characters in version 1 and holds 6% in version 2. The largest share is now `pf-003`'s, 24%.

### The labels' effect, version 1 to version 2

Each row is one saved answer, scored under version 1's label and then under version 2's. The answer is the same
both times, so **the change is what the repair did, never what a model or a prompt did. No model or prompt is
chosen from these tables.** Each answer first reproduced its committed report's own counts under version 1.

* **`ld-007`:** underline recall rose for all 21 answers, by 0.06 to 0.60. The new label underlines the
  second paragraph's argument, which the answers had marked more of than the wildlife paragraph's. Selection F1 moved by 0.04 at
  most, up for the 15 answers that select the finished sentence and down for the 6 that do not.
* **`pf-001`:** small. Selection did not change. Underline recall rose by at most 0.06, and precision fell by at
  most 0.04.

Several reports are replays of one recording, so the rows are not 21 independent answers.

#### The labels' effect on `ld-007`: 21 saved answers

| Report | Selection F1 | Underline precision | Underline recall |
|---|---|---|---|
| `select-1.0.0+markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | 0.195 → 0.183 (-0.013) | 0.000 → 0.192 (+0.192) | 0.000 → 0.057 (+0.057) |
| `select-1.0.0+markup-1.0.0__anthropic.claude-sonnet-4-6` | 0.789 → 0.753 (-0.035) | 0.432 → 0.573 (+0.141) | 0.368 → 0.853 (+0.484) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6` | 0.863 → 0.899 (+0.037) | 0.314 → 0.455 (+0.141) | 0.204 → 0.517 (+0.312) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6__held-out` | 0.863 → 0.899 (+0.037) | 0.313 → 0.453 (+0.140) | 0.201 → 0.507 (+0.306) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6__held-out__replayed` | 0.863 → 0.899 (+0.037) | 0.314 → 0.455 (+0.141) | 0.204 → 0.517 (+0.312) |
| `select-1.1.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.916 → 0.953 (+0.037) | 0.348 → 0.653 (+0.305) | 0.172 → 0.563 (+0.391) |
| `select-1.1.0+markup-1.1.0__claude-sonnet-5-5` | 0.916 → 0.953 (+0.037) | 0.000 → 1.000 (+1.000) | 0.000 → 0.130 (+0.130) |
| `select-1.1.0+markup-1.3.0__claude-sonnet-5-5` | 1.000 → 0.963 (-0.037) | 0.585 → 0.682 (+0.097) | 0.214 → 0.436 (+0.222) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.646 → 0.613 (-0.032) | 0.156 → 0.691 (+0.535) | 0.089 → 0.691 (+0.602) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | 0.924 → 0.961 (+0.037) | 0.348 → 0.354 (+0.006) | 0.263 → 0.467 (+0.204) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__held-out__sample-4` | 0.924 → 0.961 (+0.037) | 0.228 → 0.417 (+0.189) | 0.187 → 0.599 (+0.411) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` | 0.924 → 0.961 (+0.037) | 0.299 → 0.447 (+0.149) | 0.232 → 0.607 (+0.375) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` | 0.646 → 0.613 (-0.032) | 0.182 → 0.665 (+0.482) | 0.096 → 0.610 (+0.514) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` | 0.924 → 0.961 (+0.037) | 0.306 → 0.530 (+0.224) | 0.189 → 0.571 (+0.382) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` | 0.646 → 0.613 (-0.032) | 0.341 → 0.886 (+0.545) | 0.129 → 0.586 (+0.457) |
| `select-1.3.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.916 → 0.953 (+0.037) | 0.437 → 0.397 (-0.040) | 0.384 → 0.610 (+0.226) |
| `select-1.3.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | 0.870 → 0.907 (+0.037) | 0.410 → 0.560 (+0.150) | 0.206 → 0.491 (+0.285) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` | 0.863 → 0.899 (+0.037) | 0.433 → 0.577 (+0.144) | 0.187 → 0.436 (+0.249) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` | 0.870 → 0.907 (+0.037) | 0.382 → 0.514 (+0.132) | 0.180 → 0.424 (+0.244) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` | 0.863 → 0.899 (+0.037) | 0.290 → 0.902 (+0.612) | 0.099 → 0.535 (+0.437) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` | 0.870 → 0.907 (+0.037) | 0.454 → 0.524 (+0.070) | 0.187 → 0.378 (+0.191) |

#### The labels' effect on `pf-001`: 21 saved answers

| Report | Selection F1 | Underline precision | Underline recall |
|---|---|---|---|
| `select-1.0.0+markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0` | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) |
| `select-1.0.0+markup-1.0.0__anthropic.claude-sonnet-4-6` | 0.300 → 0.300 (+0.000) | 0.226 → 0.208 (-0.018) | 0.353 → 0.367 (+0.013) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6` | 0.643 → 0.643 (+0.000) | 0.288 → 0.279 (-0.009) | 0.657 → 0.720 (+0.063) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6__held-out` | 0.643 → 0.643 (+0.000) | 0.289 → 0.281 (-0.009) | 0.657 → 0.720 (+0.063) |
| `select-1.1.0+markup-1.1.0__anthropic.claude-sonnet-4-6__held-out__replayed` | 0.643 → 0.643 (+0.000) | 0.288 → 0.279 (-0.009) | 0.657 → 0.720 (+0.063) |
| `select-1.1.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.708 → 0.708 (+0.000) | 0.425 → 0.406 (-0.019) | 0.340 → 0.367 (+0.027) |
| `select-1.1.0+markup-1.1.0__claude-sonnet-5-5` | 0.708 → 0.708 (+0.000) | 1.000 → 1.000 (+0.000) | 0.414 → 0.468 (+0.054) |
| `select-1.1.0+markup-1.3.0__claude-sonnet-5-5` | 0.708 → 0.708 (+0.000) | 0.447 → 0.407 (-0.040) | 0.571 → 0.587 (+0.016) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.597 → 0.597 (+0.000) | 0.303 → 0.297 (-0.007) | 0.332 → 0.367 (+0.035) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | 0.597 → 0.597 (+0.000) | 0.300 → 0.293 (-0.007) | 0.332 → 0.367 (+0.035) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__held-out__sample-4` | 0.597 → 0.597 (+0.000) | 0.522 → 0.483 (-0.039) | 0.521 → 0.544 (+0.023) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` | 0.597 → 0.597 (+0.000) | 0.539 → 0.539 (+0.000) | 0.325 → 0.367 (+0.042) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` | 0.638 → 0.638 (+0.000) | 0.345 → 0.335 (-0.009) | 0.279 → 0.307 (+0.028) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` | 0.638 → 0.638 (+0.000) | 0.359 → 0.359 (+0.000) | 0.429 → 0.485 (+0.056) |
| `select-1.2.0+markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` | 0.538 → 0.538 (+0.000) | 0.223 → 0.202 (-0.021) | 0.458 → 0.468 (+0.010) |
| `select-1.3.0+markup-1.1.0__claude-sonnet-5-5+anthropic.claude-sonnet-4-6` | 0.676 → 0.676 (+0.000) | 0.269 → 0.261 (-0.008) | 0.657 → 0.720 (+0.063) |
| `select-1.3.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6` | 0.742 → 0.742 (+0.000) | 0.315 → 0.311 (-0.005) | 0.489 → 0.544 (+0.055) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-1` | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) | 0.000 → 0.000 (+0.000) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-2` | 0.638 → 0.638 (+0.000) | 0.285 → 0.278 (-0.006) | 0.332 → 0.367 (+0.035) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-5@high+anthropic.claude-sonnet-4-6__sample-3` | 0.677 → 0.677 (+0.000) | 0.413 → 0.413 (+0.000) | 0.325 → 0.367 (+0.042) |
| `select-1.4.0+markup-1.1.0__claude-sonnet-5-6@high+anthropic.claude-sonnet-4-6__held-out` | 0.396 → 0.396 (+0.000) | 0.317 → 0.317 (+0.000) | 0.429 → 0.485 (+0.056) |

To run it again, on the Mac that holds the saved answers (about a second):

```zsh
.venv/bin/python -m tests.evals.card_spans.label_effect --card ld-007 --card pf-001 --from-version 1 --to-version 2
```

### Recordings version 2 still needs

None was made for `v1-e09-t37`. Prod's was made on 2026-12-25 (`v1-e09-t48`). The other costs are what the same cards cost in the committed version 1 reports; `ld-019`'s is an
estimate, because it has never been recorded. A markup repair can add about $0.17 to a card.

| Baseline | Cards to record | Samples | About | When |
|---|---|---|---|---|
| Dev's: card.select 1.2.0 on Sonnet 5.5 at high (`v1-e09-t36`'s sample 4) | `pf-003` $0.04, `pf-021` $0.07, `ld-019` $0.03 | 1 | $0.14 | When a dev change is next measured on version 2 |
| Typed: card.select 1.4.0 (`v1-e09-t17`'s three samples) | the same three | 3 | about $0.15 a sample | In `v1-e09-t18`'s own recording |
| Prod's: card.select and card.markup 1.1.0 on Sonnet 4.6 | all 30 | 1 | $1.78, its actual cost | Made 2026-12-25, before the first card promotion ([runbook](../runbooks/prompt-promotion.md#moving-the-baseline-to-a-new-golden-set)) |

The first two ask only for the three cards, because `--reuse` copies every other saved answer. Prod's cannot reuse
any: its repairs carried an answer schema that has changed since. Sonnet 5.6's arms were not chosen, so they need
nothing.
