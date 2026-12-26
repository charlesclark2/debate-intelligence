# Session report: v1-e09-t39-more-golden-cards-are-repaired-and-added

| | |
|---|---|
| Task | `v1-e09-t39-more-golden-cards-are-repaired-and-added` — Four more weak golden cards are repaired, and the coach's own cuts are added |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t39-more-golden-cards-are-repaired-and-added` |
| Session status | PARTIAL |

## Summary

This session did the coach's part and stopped for the PM. The coach read one page of 29 questions, kept
outside the repository because it holds card text, and answered every one on 2026-12-26. No fixture,
label, split, type or test has changed, no page was fetched and no model was called.

The coach approved the repairs to `ld-003`, `pf-010` and `pf-022`, ruled where `ld-017` and `ld-016` end,
and confirmed 13 new cards as the coach's own cuts: 5 uniqueness and 8 others. The ruling on `ld-013` and
the type of two new cards each need one more line from the coach.

**For the PM first:** `ld-016`'s end, the `ld-017` extension, which the repair tool cannot make yet, and
the origin of 14 cards already in the set. All three are under Deviations.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `more-golden-cards-are-repaired-and-added` | Coach's part done; the rest waits for the PM | Version 3 is not started |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach's rulings and the list of cards, before any fixture changes | NOT RUN to its end | Recorded below. Open: `ld-013`'s tag and the type of two new cards. `git status --short tests/` → no change |
| ac2: the repairs and cards are in the next version, and the tests pass | NOT RUN | Waits for the PM's go |
| ac3: the rescored figures and the recordings needed are in `docs/data` | NOT RUN | Waits for version 3. The recordings are estimated below |
| Node: `uv run pytest tests/golden tests/evals/card_spans -k "golden or split"` | NOT RUN | Nothing it reads has changed |

## Files changed

This report only. The approved text is in `~/Documents/debate/golden-cards-version-3/`, outside the repository.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

1. **`ld-016` ends at 876 words, not about 808.** The spec's end, before the paragraphs on other minerals,
   is at 876 words. The 808-word end is one paragraph earlier. The coach was shown both and chose 876. The
   pass rules of `v1-e09-t19` and `v1-e09-t56` hold the 808-word end; the spec already retires them.
2. **`import_golden_card.py repair` cannot make `ld-017`'s longer end.** Its `append` puts an omission mark
   before the added text, and this card runs on unbroken. It needs a small new key, and `scripts` is not in
   this task's `constraints.packages`.
3. **Fourteen cards already in the set come from files named like another program's disclosures:** `ld-003`,
   `ld-016`, `ld-017`, `pf-001`, `pf-008`, `pf-010`, `pf-011`, `pf-014`, `pf-021`, `pf-024`, `pf-026`,
   `pf-027`, `pf-033` and `pf-035`. Each `case.json` records a cut or re-cut by the coach, and the README
   refuses another program's cards. The coach was told this and asked to object to any that was not the
   coach's cut. The coach approved the questions on six of them without objecting, and said nothing about
   the other eight (`pf-008`, `pf-011`, `pf-014`, `pf-021`, `pf-024`, `pf-027`, `pf-033`, `pf-035`). That is
   not a confirmation of any of the 14.

## Decisions and assumptions

### The coach's rulings, 2026-12-26

| Case | Ruling |
|---|---|
| `ld-003` | Repair approved: 112 words, new tag, 4 underlined stretches |
| `ld-013` | **Open.** The coach would keep the tag if helium-3 is a rare earth element, and agrees that the text does not support the tag's claim on renewable energy. Helium-3 is an isotope of helium, not a rare earth element, so the proposed tag follows, with two underlines mended. The coach has not yet said yes to that tag |
| `pf-010` | Repair approved: 493 words, 3 underlined stretches, same tag |
| `pf-022` | Repair approved: 168 words, new tag, 4 underlined stretches. It stays an answers card |
| `ld-017` | The longer end, 2,437 words. Nothing in the added section is underlined |
| `ld-016` | Ends at 876 words |
| `pf-026` | The shorter end, 101 words where the label has 117 |
| `policy-015` | No change |
| `pf-001` | The shorter end. It is held-out, so the text is only in the approved file |
| `ld-009`, `policy-003`, `policy-006`, `policy-011` | Not asked: they do not run on into more examples |

### New cards

The coach was shown 20 and approved 13. Each yes says that the coach cut the card, that the type is right
and that its text may be public. Names are still reviewed at import.

| Card | Type | Proposed split |
|---|---|---|
| `policy-5bb3265b0f` | uniqueness | held-out |
| `policy-a1480d4dea` | uniqueness | held-out |
| `policy-7fb8fbd7bf` | uniqueness | dev |
| `policy-2ddb7f8a6c` | uniqueness | dev |
| `pf-5bf7ae539d` | uniqueness | dev |
| `ld-90da7f5266` | kritik or answers (open) | held-out |
| `ld-0e49455ef4` | kritik or answers (open) | dev |
| `ld-1dc56bb5bd` | impact | held-out |
| `ld-1d4a434ac3` | link | dev |
| `ld-4b1b2f9cb5` | link | dev |
| `ld-597ce17ea6` | link | dev |
| `policy-2bcb13d1cf` | answers | held-out |
| `policy-373aac0bc8` | answers | dev |

**Refused, 7:** `ld-d0e54b3179`, `ld-853351839d` and `ld-7203183a2b` were cut by the tool. `ld-adc903546c`,
`ld-f8f5b44cf4`, `ld-962d49ed5c` and `ld-207fcb7dc8` were refused with no reason given. My search left out
the tool's cuts that it could recognize, and it missed those three, so the coach's own yes is the only
evidence that a card is the coach's.

**The split rule**, fixed before any score. Within each kind, sort by `sha256("v1-e09-t39/split/3:" + id)`.
The first two uniqueness cards are held-out, as the PM set. In each other kind the first
`floor(n / 3 + 0.5)` are held-out. Link and impact count as one kind. No card already in the set moves. That
gives 8 dev and 5 held-out, and dev then has 4 uniqueness cards. If the coach calls the two open cards
answers, the rule is applied to all four answers cards together. A card whose page cannot be saved drops
out and the rule is applied to the rest, still before any score. `pf-5bf7ae539d` and `ld-90da7f5266` are
the likeliest to drop out, judging by the site.

### Recordings version 3 needs

Sixteen cards: the three with a new tag (`ld-003`, `ld-013`, `pf-022`) and the 13 new ones. `pf-010`,
`ld-016`, `ld-017`, `pf-026` and `pf-001` change labels only and are scored again from saved answers.

| State | Expected, three samples | If every call and repair ran to its limit |
|---|---|---|
| Dev's: `card.select` 1.4.0 and `card.markup` 2.2.0 | $2.88, at $0.18 a card | about $40 |
| Prod's: `card.select` 1.1.0 and `card.markup` 2.0.0 | $3.26, at $0.204 a card | about $58 |

The last column is an estimate: up to four calls a card and sample, each at 16,384 output tokens, with the
new pages taken at the set's mean length of 21,500 characters. The guard's own pricing of each command can
be run only when the new pages are saved. It refuses any call that could pass the cap, so the cap, and not
this column, is the most a run can spend.

Prod's state has only one sample on version 2. Three on the 27 other cards would need two more of each,
about $3.67 on top.

## Operator follow-ups

None until the PM approves the caps and the build.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
