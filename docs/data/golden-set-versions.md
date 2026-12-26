<!-- docs-index: The golden set's three versions: what each repair changed, the labels' effect on saved answers, and the recordings version 3 still needs (v1-e09-t37, v1-e09-t39) -->
# The golden set's versions, and the labels' effect

**The golden set is at version 3 since 2026-12-26 (`v1-e09-t39`).** A new card span report is scored on it, holds
`__golden-3` in its name, and is never compared with a report on version 1 or 2. Version 3 has 42 cases: 27 on dev and
15 on held-out. How the versions are kept, and how to make the next one, is in the
[corpus README](../../tests/fixtures/golden_cards/README.md#the-set-has-versions). Every score on this page comes from
offline scoring of saved answers. No model was asked.

## Version 3

Eight cards are repaired and eleven are added, all by the coach's rulings of 2026-12-26. No case moved between splits.

| Card | Change | Asked again? |
|---|---|---|
| `ld-003` | Cut down to 112 words; new tag | Yes, the tag is the question |
| `ld-013` | New tag, and two broken underlines mended | Yes |
| `pf-022` | New tag, and 168 words | Yes |
| `ld-016` | Ends at 876 words, not 1,096 | No: rescored below |
| `ld-017` | Runs to 2,437 words, not 2,020 | No: rescored below |
| `pf-010` | 493 words; the figure that proves the tag is underlined | No: rescored below |
| `pf-001`, `pf-026` | Stop once the claim is proved | No: rescored below |
| `ld-020` to `ld-025`, `policy-018` to `policy-022` | Added | Yes, never recorded |

| Added card | Type | Split |
|---|---|---|
| `policy-019`, `policy-021`, `ld-024` | uniqueness | dev |
| `policy-020`, `policy-022` | uniqueness | held-out |
| `ld-020` | kritik | dev |
| `ld-025` | kritik | held-out |
| `ld-021`, `ld-023` | link | dev |
| `ld-022` | impact | held-out |
| `policy-018` | answers | dev |

All eleven are the coach's own cuts or re-cuts, so each grades selection and underlining. The split was fixed by a rule, and
committed, before any score on them.

| Cases by type | Uniqueness | Link | Internal link | Impact | Answers | Kritik | All |
|---|---|---|---|---|---|---|---|
| Dev, version 2 → 3 | 1 → 4 | 4 → 6 | 3 → 3 | 4 → 4 | 8 → 9 | 0 → 1 | 20 → 27 |
| Held-out, version 2 → 3 | 2 → 4 | 2 → 2 | 2 → 2 | 4 → 5 | 1 → 1 | 0 → 1 | 11 → 15 |

By event, dev has 10 LD, 9 PF and 8 Policy cases, and held-out has 5 of each. On dev, `ld-017` holds 17% of the coach's
selected characters. On held-out the largest shares are `pf-003`'s 19% and `policy-002`'s 18%.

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
* **`pf-001` is held-out, so only prod's answer is here.** Dev's state has no held-out figures on version 3 until `v1-e09-t63` records them.
* **On the four dev cards every committed version 2 report was read, not only these.** That is 92 saved answers, and they move the same way: `ld-016`'s
  and `pf-010`'s selection F1 rise in all 23, `ld-017`'s falls in 20 of 23 and `pf-026`'s in 21 of 23. Several reports are replays of one
  recording, so these are not 92 independent answers.

To run the four dev cards again, on the Mac that holds the saved answers (a few seconds). Do not add a held-out card: the command scores every
state's answers, dev's among them.

```zsh
.venv/bin/python -m tests.evals.card_spans.label_effect --card ld-016 --card ld-017 --card pf-010 --card pf-026
```

### Recordings version 3 still needs

None is made yet. The PM approved both on 2026-12-26, with their caps, and the coach records. Prod's needs 14 cards: `ld-003`, `ld-013` and
`pf-022`, whose tags are new, and the eleven added. Dev's needs the ten of them that are on dev. `--reuse` copies every other saved answer.

| Baseline | Samples | Expected | Cap a sample | Dearest single call, as the guard prices it |
|---|---|---|---|---|
| Dev's: card.select 1.4.0 on Sonnet 5.5 at high, card.markup 2.2.0 on Sonnet 5.6 at medium, whole sentences | 3, on the dev split alone (numbered 4 to 6, as the saved answers they reuse) | about $0.51 a sample, $1.52 in all | $1.60 | $0.32 |
| Prod's: card.select 1.1.0 and card.markup 2.0.0 on Sonnet 4.6 | 3, on both splits | about $0.74 a sample, or $0.90 with two repairs; $2.20 to $2.70 in all | $2.00 | $0.58 |

The expected costs come from the token counts of the saved answers, fitted to these cards' lengths. A dearest call is the repair of an
underlining whose cut is the longest page of all, with every output token used: `pf-022`'s for dev's, and `ld-025`'s for prod's.

**Dev's state has no held-out figures on version 3 until `v1-e09-t63` records them.** That task allows its candidate, which is dev's state, one
held-out look, after its pass rule is committed. So nothing here scores dev's state on a held-out card.

**In prod's three samples, the 27 cards not recorded again hold one saved answer, copied into each.** Only the 14 recorded cards have
three answers of their own. So never average the three samples over the whole set, and never read their agreement on the 27 as a
steady result: compare the 27 on one sample, and the 14 on three. In dev's state every dev card has three answers of its own.

**Once version 3 is on `main`, no card change can be promoted until prod's baseline and its floors move to it too.** The gate refuses to compare across versions. The steps are
in the [promotion runbook](../runbooks/prompt-promotion.md#moving-the-baseline-to-a-new-golden-set).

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
