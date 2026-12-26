# Session report: v1-e09-t39-more-golden-cards-are-repaired-and-added

| | |
|---|---|
| Task | `v1-e09-t39-more-golden-cards-are-repaired-and-added` — Four more weak golden cards are repaired, and the coach's own cuts are added |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t39-more-golden-cards-are-repaired-and-added.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t39-more-golden-cards-are-repaired-and-added` |
| Session status | PARTIAL |

## Summary

Version 2 of the golden set is frozen, the repair tool can run a card on unbroken, and all eight repairs the
coach approved are in. The coach confirmed the 14 questioned cards, so none leaves.

Two rounds with the coach and one fetch of each page gave 11 new cards, 7 for dev and 4 for held-out. Their split
is settled below, before any score. The website-lines key is built and the branch is on dev as of 2026-12-26.
**The import waits for the coach's name review.** Version 3 is not listed, so three tests fail on this branch and
it cannot merge yet. No model was called.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `more-golden-cards-are-repaired-and-added` | In progress | Version 2 frozen, the repair key built, the eight repairs in. The new cards and version 3 wait |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the coach's rulings and the list of cards, before any fixture changes | NOT RUN to its end, for the name review | Recorded below before any fixture changed (`47fefc7`). `ld-013`'s tag and the 14 questioned cards were answered later the same day. The type of the two open cards was answered too |
| ac2: the repairs and cards are in the next version, and the tests pass | NOT RUN | The eight repairs are in. The new cards wait |
| ac3: the rescored figures and the recordings needed are in `docs/data` | NOT RUN | Waits for version 3 |
| Node: `uv run pytest tests/golden tests/evals/card_spans -k "golden or split"` | NOT RUN | `pytest tests/golden tests/evals/card_spans tests/evals/cites` → 4 failed, 1292 passed; one of the four was then mended and its file passes. The three left hold the committed cards to the listed version, which is still 2 |

## Files changed

| Files | Why |
|---|---|
| `tests/evals/card_spans/golden_sets/version-2/` | Version 2, frozen before any card changed. Its digest and split digest are the listed ones |
| `tests/evals/card_spans/corpus.py`, `golden_set.py` | A frozen case can say that its selection is a tool's cut |
| `scripts/import_golden_card.py` | `repair` takes `extend` and `website_lines` |
| Eight cases in `tests/fixtures/golden_cards/`, and `INDEX.md` | The approved repairs |
| `tests/fixtures/golden_cards/README.md` | Says that version 2 is frozen |
| `tests/golden/test_repair_golden_card.py`, `tests/evals/card_spans/test_golden_versions.py` | Their tests |
| `tests/evals/card_spans/test_second_look_rule.py`, `tests/golden/test_docx_goldens.py` | Two tests that read a card the repairs changed |

The approved text is in `~/Documents/debate/golden-cards-version-3/`, outside the repository.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 19 cases: 6 for `extend`, 10 for `website_lines`, 3 for the frozen version 2 | 0 | about 1 |

**Red run, before the code:** 7 failed, 53 passed. Six failed because `extend` was not a known key, and one
because the frozen `ld-019` did not say that it is a tool's cut. After the code: 60 passed.

**Two existing tests failed on the repaired cards and were mended, with their assertions unchanged.** The one
on `v1-e09-t46`'s rule now reads the frozen version 2, which the rule was fixed on. The one that shifts an
underline by a character used `ld-003`, whose first underline now starts at the card's first word; it uses
`ld-006`.

**Nine planted breaks, nine caught,** each at an assertion: an omission mark written, no check that the
words are next to the card, words before the card allowed, the word count not checked, stale labels
accepted, `append` and `extend` together, the added words underlined, the tool cut dropped from the frozen
file, and one frozen byte changed.

**`website_lines`:** against a version that took the lines out and refused nothing, 9 failed and 41 passed, each of
the nine because the repair went through. After the refusals: 50 passed. Eight planted breaks, eight caught.

## Deviations from the spec

1. **`ld-016` ends at 876 words, not about 808.** The spec's end, before the paragraphs on other minerals,
   is at 876 words. The 808-word end is one paragraph earlier. The coach was shown both and chose 876. The
   pass rules of `v1-e09-t19` and `v1-e09-t56` hold the 808-word end; the spec already retires them.
2. **`import_golden_card.py repair` cannot make `ld-017`'s longer end.** Its `append` puts an omission mark
   before the added text, and this card runs on unbroken. **Ruled 2026-12-26:** add the key. The PM added
   `scripts` and `tests/scripts` to this task's packages for it. The spec on dev does not say so yet, and
   I left it for the PM's batch. The key's tests are in `tests/golden`, beside the rest of `repair`'s.
3. **Fourteen cards already in the set come from files named like another program's disclosures:** `ld-003`,
   `ld-016`, `ld-017`, `pf-001`, `pf-008`, `pf-010`, `pf-011`, `pf-014`, `pf-021`, `pf-024`, `pf-026`,
   `pf-027`, `pf-033` and `pf-035`. Each `case.json` records a cut or re-cut by the coach, and the README
   refuses another program's cards. The coach was told this and asked to object to any that was not the
   coach's cut. **Answered 2026-12-26:** the coach re-cut all 14, and added that they could be checked again.
   All 14 stay. No check beyond the coach's word was made.
4. **The frozen format gained one optional key, `selection_origin`.** Version 1's format has nowhere to say
   that a selection is a tool's cut. Without it, a replay of a version 2 report would lose the line that
   gives held-out selection F1 without `ld-019`. Version 1's files have not changed.

## Decisions and assumptions

### The coach's rulings, 2026-12-26

| Case | Ruling |
|---|---|
| `ld-003` | Repair approved: 112 words, new tag, 4 underlined stretches |
| `ld-013` | Repair approved: 234 words, 5 underlined stretches, new tag. The coach would have kept the old tag if helium-3 were a rare earth element; it is an isotope of helium, and the coach then approved the new one |
| `pf-010` | Repair approved: 493 words, 3 underlined stretches, same tag |
| `pf-022` | Repair approved: 168 words, new tag, 4 underlined stretches. It stays an answers card |
| `ld-017` | The longer end, 2,437 words. Nothing in the added section is underlined |
| `ld-016` | Ends at 876 words |
| `pf-026` | The shorter end, 101 words where the label has 117 |
| `policy-015` | No change |
| `pf-001` | The shorter end. It is held-out, so the text is only in the approved file |
| `ld-009`, `policy-003`, `policy-006`, `policy-011` | Not asked: they do not run on into more examples |

### The PM's rulings, 2026-12-26

1. Build in the order proposed, with the split as proposed.
2. Caps of $1.60 a sample for dev's state and $2.00 for prod's. Each must also cover the dearest single call
   on top of the expected spend, and may go up to $2.50 and $3.00 for that. The PM sees the guard's own
   pricing before the coach gets a command.
3. No more samples of prod's 27 unchanged cards. `docs/data` will say that they have one sample and the 16
   have three, so that nobody averages them together.
4. `ld-016` ends at 876 words. The PM amends the spec.
5. The key for an unbroken extension, with a test shown failing first.
6. Version 3 waits for the coach's answer on each of the 14 cards, and leaves out any the coach did not cut
   or re-cut. If dev then has fewer than four uniqueness cards, the PM is told first, and no card moves
   between splits.

**On the short count and the website lines, later the same day:**

7. One short round and no more: five or six uniqueness candidates, and two or three kritik cards or answers to
   kritiks. Every card the coach confirms and whose page saves comes in, by the split rule. If no uniqueness card
   does, version 3 goes on with three on dev. Only the coach labels a card kritik.
8. A key that takes exact website lines out of a card, on written terms, used on `ld-1dc56bb5bd` and
   `ld-4b1b2f9cb5` only after the coach approves the lines.
9. One fetch of each page, with one retry for a server error. The split is committed before any score exists.
   Then version 3 is listed and the guard prices the recordings on dev's current code. Nothing is recorded.

### What is built

* **Version 2 is frozen.** Rendering version 1 again with the same code gives its committed file byte for
  byte, so the two have one format.
* **`extend`** adds the words that directly follow a card on its page, with no omission mark and no
  underlining, and refuses any that do not. On a scratch copy of the corpus it takes `ld-017` from 2,020
  words to the approved 2,437, with the same underlining.
* **All eight repairs are in:** `ld-003`, `ld-013`, `ld-016`, `ld-017`, `pf-001`, `pf-010`, `pf-022` and
  `pf-026`. Each has its approved word count, and every approved underline is there and no other. The other
  23 cards are unchanged. `import_golden_card.py check --snapshots`: 31 of 31 verified, 31 of 31 reproduced,
  `clean`. `label_golden_card.py --render-expected --check`: 31 compared, differ 0.

* **`website_lines`** takes out lines given exactly, one by one. It refuses a line that is not in the card once, a
  line that stands on the saved page, and a card that is not one unbroken passage of the page afterwards. I added
  one refusal the PM did not name: a line at the card's start or end, because article words could go with it and
  still leave a passage that matches. On scratch copies, both cards apply and match their pages.

### The coach's second round

The page is outside the repository. It has 11 questions: the exact lines for the two cards, six uniqueness cards
(`ld-044a486c9e`, `pf-487d16d2d9`, `ld-2b5e951cea`, `ld-cd4fe9f98e`, `ld-6cd555bf04`, `ld-82055f7cdb`), and three
from the kritik files (`ld-1bb06f5444`, `ld-db17368b84`, `policy-27ecacedbe`). I found no plain kritik card with a
page that looks public outside the file and articles `v1-e09-t24` used.

**The coach's answers, 2026-12-26:**

| Card | Answer |
|---|---|
| `ld-1dc56bb5bd`, `ld-4b1b2f9cb5` | The exact website lines may come out |
| `pf-487d16d2d9`, `ld-82055f7cdb` | Yes: the coach's cut, uniqueness, may be public |
| `ld-044a486c9e` | No: not the coach's cut |
| `ld-2b5e951cea`, `ld-cd4fe9f98e`, `ld-6cd555bf04` | No |
| `ld-1bb06f5444`, `ld-db17368b84` | Yes: "a Kritik affirmative solvency card" |
| `policy-27ecacedbe` | Yes: a "perm solvency card against a Settler Colonialism Kritik" |

I read the last three as `kritik`, `kritik` and `answers`, by the set's own definitions, and the coach confirmed all
three types the same day.

**The five pages, fetched once by the operator on 2026-12-26:**

| Card | Page | Usable |
|---|---|---|
| `ld-82055f7cdb` | saved | yes |
| `ld-1bb06f5444`, `ld-db17368b84` | saved | yes |
| `policy-27ecacedbe` | saved | no: two words stand in the other order on the page, so the card is not the page's words |
| `pf-487d16d2d9` | not fetched: the site's robots rules refuse it | no |

### The final split of the new cards, settled before any score

The rule is the one stated under "New cards", applied to the 11 cards whose page is saved and matches.

| Kind | Held-out | Dev |
|---|---|---|
| uniqueness, 5 | `policy-5bb3265b0f`, `policy-a1480d4dea` | `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c`, `ld-82055f7cdb` |
| kritik, 2 | `ld-db17368b84` | `ld-1bb06f5444` |
| link and impact, 3 | `ld-1dc56bb5bd` | `ld-1d4a434ac3`, `ld-4b1b2f9cb5` |
| answers, 1 | none | `policy-2bcb13d1cf` |

With `pf-027`, dev has the four uniqueness cards the PM asked for. The set becomes 42 cases, 27 on dev and 15 on
held-out. If the coach leaves a card out at the name review, the rule is applied again to the rest.

**Rehearsed on a scratch copy:** 11 imported, 11 pages recorded, both website-line repairs applied, and all 42
cases labelled, rendered and verified against their saved pages.

**A cutter's mark the importer does not know.** `policy-2ddb7f8a6c` and `policy-a1480d4dea` end their cites with a
comma and the coach's team mark, a form the importer's rule misses. The import names the mark in a one-line
denylist outside the repository, which turns it into `Redacted`. The importer itself is unchanged.

### The pages, fetched by the operator on 2026-12-26

| Card | Kind | Page | Usable |
|---|---|---|---|
| `policy-5bb3265b0f`, `policy-a1480d4dea`, `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c` | uniqueness | saved | yes |
| `ld-1d4a434ac3` | link | saved | yes |
| `policy-2bcb13d1cf` | answers | saved | yes |
| `ld-1dc56bb5bd` | impact | saved | not yet: the card holds a "read more" link from the website |
| `ld-4b1b2f9cb5` | link | saved | not yet: the card holds two sign-up lines from the website |
| `ld-0e49455ef4` | answers | the server answered 500, twice | no |
| `ld-597ce17ea6` | link | 33 characters extracted, twice | no |
| `ld-90da7f5266` | answers | blocked, 403 | no |
| `pf-5bf7ae539d` | uniqueness | paywalled | no |
| `policy-373aac0bc8` | answers | paywalled | no |

Beyond those website lines, the two "not yet" cards are the page's words, unbroken. `repair` cannot take words
out of the middle of a card.

**The split rule, applied to what is left, before any score:**

| Cards | Held-out | Dev |
|---|---|---|
| uniqueness, 4 | `policy-5bb3265b0f`, `policy-a1480d4dea` | `policy-7fb8fbd7bf`, `policy-2ddb7f8a6c` |
| link and impact, 1 | none | `ld-1d4a434ac3` |
| link and impact, 3, if the website lines may come out | `ld-1dc56bb5bd` | `ld-1d4a434ac3`, `ld-4b1b2f9cb5` |
| answers, 1 | none | `policy-2bcb13d1cf` |

With `pf-027`, dev has three uniqueness cards and held-out has four.

The coach's ruling on the two open types, 2026-12-26: `ld-0e49455ef4` and `ld-90da7f5266` are a kritik aff's
answers to the negative's kritiks, so they are answers cards. Neither page could be saved, so neither joins, and
version 3 has no kritik card.

### New cards

The coach was shown 20 and approved 13. Each yes says that the coach cut the card, that the type is right
and that its text may be public. Names are still reviewed at import.

The split below is the one first proposed. The one after the fetch is above.

| Card | Type | First proposed split |
|---|---|---|
| `policy-5bb3265b0f` | uniqueness | held-out |
| `policy-a1480d4dea` | uniqueness | held-out |
| `policy-7fb8fbd7bf` | uniqueness | dev |
| `policy-2ddb7f8a6c` | uniqueness | dev |
| `pf-5bf7ae539d` | uniqueness | dev |
| `ld-90da7f5266` | answers, by the coach's later ruling | held-out |
| `ld-0e49455ef4` | answers, by the coach's later ruling | dev |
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

**After the second round:** 14 cards, the three with a new tag and 11 new. That is about $2.52 for dev's state and
$2.86 for prod's, three samples each. What follows is the first estimate, for 16 cards.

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

**The name review.** The page `~/Documents/debate/golden-cards-version-3/name-review.md` shows the 11 cards as they
would go in. The command asks about each one; only `yes` imports it.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t39-more-golden-cards-are-repaired-and-added
G=${HOME}/Documents/debate/golden-cards-version-3
.venv/bin/python scripts/import_golden_card.py import --shortlist ${G}/shortlist-all --denylist ${G}/cutter-marks-to-remove.txt --ids ld-1bb06f5444 ld-1d4a434ac3 ld-1dc56bb5bd ld-4b1b2f9cb5 ld-82055f7cdb ld-db17368b84 policy-2bcb13d1cf policy-2ddb7f8a6c policy-5bb3265b0f policy-7fb8fbd7bf policy-a1480d4dea
```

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
