# Session report: v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in

| | |
|---|---|
| Task | `v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` — Kritik guidance is tested once five kritik golden cards are in |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t24-kritik-guidance-tested-once-five-kritik-cards-are-in.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in` |
| Session status | COMPLETE (2026-12-25): recorded and judged. The kritik paragraph passes the rule and shows no gain that can be relied on. The PM ruled that dev stays on 1.4.0 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The kritik paragraph (card.select 1.5.0) passes `v1-e09-t17`'s rule for a type, and shows no gain that can be relied
on.** Over the six kritik cards, mean selection F1 goes from 0.812 to 0.834 (+0.021, −0.085 to +0.120). Without the two
hand-copied cards it goes from 0.764 to 0.771 (+0.007, −0.123 to +0.134). Three cards are better and three worse. The
full result is in [`docs/data/kritik-guidance-experiment.md`](../data/kritik-guidance-experiment.md).

All three criteria pass: the labeller's small breaks, a set of six kritik cards from five articles, and the recording.
Dev's version has not changed, by the PM's ruling below.

**No kritik version reaches prod from this result alone** (the PM's ruling of 2026-12-24): the set is small, and the
coach's guidance was drafted from these cards.

## Question for the PM: should dev cut kritik cards with 1.5.0?

**Ruled A (PM, 2026-12-25):** dev stays on 1.4.0. 1.5.0 is tested on new kritik cards its paragraph was not drafted from.

Dev stays on 1.4.0, which has no kritik paragraph. Moving it is not in this task.

* **A (recommended). No, not yet.** File a small task to test 1.5.0 on new kritik cards that the paragraph was not drafted
  from. Without the hand-copied cards the gain is +0.007, and `ld-106` became less steady: 1.4.0 gave one cut three times
  (0.868), and 1.5.0 gave 0.999, 0.285 and 0.758.
* **B. Yes, on dev only.** The rule passes, and 1.5.0 covers more of the coach's cut (0.877 against 0.762). The coach would
  see it at work sooner, on the same thin evidence.

## The PM's rulings (2026-12-24) and what was built

| Ruling | Built |
|---|---|
| Q1 A: the hand copy, kritik set only, as a written exception | [`golden_cards_kritik/README.md`](../../tests/fixtures/golden_cards_kritik/README.md) states it. `record` and the structure check take `USER_SUPPLIED` for that one link in that one folder. The main set's rule stands, and its README points to the exception |
| Q2 A: breaks of at most 12 characters a side, no letters but "Footnote" | `align_through_breaks` in `scripts/golden_snapshots.py`. The labeller prints every accepted break and `expected.json` lists it |
| Q3 A: one passage | A label runs through an accepted break |
| Q4 A: the sentence goes | card.select 1.5.0: 1.4.0's text plus the 156-word kritik paragraph. No type, and the other five types, render exactly as 1.4.0 |
| Q5 A: record after `v1-e09-t43` | The recording blocks, with a cost cap, are written after the sync |
| Q6: four paths | In the spec |

**The importer's initials are fixed.** A cutter's mark inside the cite's closing bracket is now removed and the bracket
kept. A new test fails if any committed cite in either set carries one.

### Every accepted break, by offset and length

From a rehearsal on the coach's real cards, in a scratch folder deleted afterwards. Nothing from it is committed; its
attestation was a stand-in, and the coach answers the real one. Offsets are into the saved article, lengths in compared
characters.

| Card | Card side | Article side | Where |
|---|---|---|---|
| 3 | 0 | 8 | 38066-38074, 38545-38553, 39899-39907, 43043-43051, 44270-44278, 45125-45133, 46037-46045, 46377-46385 |
| 3 | 0 | 10 | 40738-40749 |
| 3 | 0 | 1 | 39037-39038, 40707-40708 |
| 6 | 2 | 10 | 34566-34577, 35239-35250, 36078-36089, 36451-36462, 36982-36993, 37184-37195, 37993-38004, 38391-38402, 41945-41956, 42026-42037, 42607-42618, 42727-42738, 43244-43255, 43320-43331, 43741-43752, 45188-45199, 45347-45358, 46082-46093, 47017-47028, 47451-47462, 47551-47562, 48129-48140 |

Cards 3 and 6 label as one passage each. Card 8 labels as 2 passages and card 9 as 5, with no break: the gaps are
ellipses, three characters each, which the labeller has always left out. Cards 4 and 5 label as one passage each, with
no break. The committed labels list the same breaks as the rehearsal.

### The six cards

| Case | Card of the file | Source | Split |
|---|---|---|---|
| `ld-101` | 3 | Downey 2025 | dev |
| `ld-102` | 4 | Suchman 2020, hand copy | held-out |
| `ld-103` | 5 | Suchman 2020, hand copy | held-out |
| `ld-104` | 6 | Renic and Schwarz 2023 | dev |
| `ld-105` | 8 | Zimmer 2025 | dev |
| `ld-106` | 9 | Butler 2001 | dev |

The split is `v1-e09-t03`'s rule, not a choice. It puts the two hand-copied cards alone on the held-out side, so the dev
result is the result without them, and "all" is the result with them.

### The hand copy, to be disclosed with every result

* **Stored twice; only the second copy is used.** The first had no blank lines in its main text, so 5,786 words were one
  paragraph, and card.select cuts whole paragraphs. The coach added the blank lines: 37 paragraphs. In matching form the
  two copies are the same, character for character, so only blank lines changed.
* **The paragraph breaks are the coach's, and the coach cut the cards.** `ld-103` is exactly two of those paragraphs, and
  `ld-102` three but for 22 characters at its start. Whole-paragraph cutting can therefore match them almost exactly.
* **At least two endnote numbers start the next paragraph** instead of ending the one before. That is 2 or 3 characters
  each, and it is left as pasted.

## Proposal (2026-12-24)

Every figure here is a count, a length or an offset, from read-only scripts kept outside the repository. No card or
article text is quoted.

### The Lancaster retry: refused by robots.txt

`card-04-05-manuscript.json` says `ROBOTS_DISALLOWED`, `robots.txt on eprints.lancs.ac.uk refuses this URL (disallowed)`.
Nothing was stored. On 2026-12-15 the reason for the record page was different, `robots_unreachable`: the file could not
be read. It can be read now, and it disallows the PDF. Another retry would not help, and the spec forbids one.

### How many cards we reach

| Cards in | Cards | Articles | Reaches 5 |
|---|---|---|---|
| 3, 6, 9 | 3 | 3 | no |
| 3, 6, 8, 9 | 4 | 4 | no |
| 3, 4, 5, 6, 9 | 5 | 4 | yes |
| 3, 4, 5, 6, 8, 9 | 6 | 5 | yes |

Card 8 alone cannot reach 5. The other cards of the file stay out for `v1-e09-t17`'s reasons: 1, 2, 10 and 12 were
refused at the fetch, 7 stored only its abstract, and 11 has no link.

### The breaks in cards 3 and 6

Lengths are in compared characters, the form the labeller matches in, which leaves out spaces.

| | Card 3 | Card 6 |
|---|---|---|
| Card length | 7,664 | 12,433 |
| Breaks | 11 | 22 |
| Extra characters in the article, per break | 8 (8 times), 10 (once), 1 (twice) | 10 (22 times) |
| Extra characters in the card, per break | 0 | 2 (22 times) |
| Longest break | 10 | 10 |
| All breaks together, article side | 76 (1.0%) | 220 (1.8%) |

* **31 of the 33 are footnote markers.** The page's text has the word "Footnote" before the number. Card 3 has the
  number alone, and card 6 has it in a publisher's own symbols, which are not digits.
* **The other 2,** both in card 3, are one hyphen the article has and the card does not.
* Everything else matches exactly, from each card's first character to its last. `v1-e09-t17` counted 10 places in
  card 3, by a coarser measure.

### Questions for the PM

**Q1. May cards 4 and 5 use text the coach copies by hand from the PDF and stores with `fetch --paste`?**

What a golden case needs from its snapshot, and whether a pasted copy gives it:

| Need | A pasted copy |
|---|---|
| A saved copy whose digests match `case.json` | Yes |
| The card's words in order, within the break limit | Known only once it is stored |
| The whole article, since the model chooses from all of it. An excerpt would inflate the selection score | Only if all of it is copied |
| Real paragraphs, since 1.4.0 cuts by whole paragraphs | Only if a blank line is put between paragraphs. Pasted lines with no blank line between them become one paragraph |
| `ACCESSIBLE` and `PUBLISHER_RETRIEVED`, which `record` and the structure check require | **No.** It is `USER_SUPPLIED`, with status `UNKNOWN` |
| A source robots.txt does not disallow (the golden README's rule) | **No** |

* **A (recommended). Yes, for the kritik set only, as a written exception.** robots.txt governs the platform's
  fetches, and a person opening a public PDF is not one. The 31-card set keeps its rule. Conditions: the coach copies
  it from the PDF in a browser, never by a script; all of it; adding only blank lines between paragraphs and removing
  nothing; and without comparing it with the cards. If either card then fails to label, the task stops with the count.
* **B.** No. The task stops at 3 or 4 cards, and the kritik paragraph waits for new kritik cards (`v1-e09-t39`). Those
  would be a fairer test, because the paragraph was not drafted from them.

If A, the report and docs/data must say:

* the two cases are `USER_SUPPLIED`: robots.txt disallows the PDF, and the coach copied it by hand, with the date;
* their digests identify the coach's copy, not the publisher's file, so nobody can check them by fetching again;
* the paragraph breaks are the coach's, and they affect what the model can select;
* the source is the accepted manuscript, not the published article;
* the coach made both the cards and the copy, so a match shows that the two agree, not that the publisher's text does;
* the two cards are one article, and the result is also given without them.

**Q2. What is the length limit for a break?**

| Limit, on each side | Card 3 | Card 6 |
|---|---|---|
| 8 | refused, 1 break over | refused, 22 over |
| 10 | accepted | accepted |
| **12 (recommended)** | accepted | accepted |

* **A (recommended).** At most 12, which also fits a three-digit footnote number, **and** a break may hold no letters
  except the word "Footnote". Length alone would accept a card that dropped "not".
* **B.** At most 12 by length alone, as the spec is worded.

Either way, every break is reported by offset and length. The tolerance is tried only on a card that today's exact
matching refuses. All 31 current cards label exactly, with the labels already committed, so none can change.

**Q3. What does the label do at an accepted break?**

* **A (recommended).** It runs straight through, so the cut is one passage and holds the article's own footnote marker.
  This is `v1-e09-t43`'s rule for a cut.
* **B.** It splits there. Card 6 would become 23 passages with 22 omission marks.

**Q4. The kritik paragraph has one sentence that contradicts the rule after it.** It says "Leave out only a stretch that is
off the argument". 1.4.0's rule for every type, approved later, asks for one continuous passage.

* **A (recommended).** Remove that sentence, with the coach's yes (C2), and change nothing else. In cards 8 and 9 every
  omission mark is an ellipsis the article itself prints, so the coach left nothing out there.
* **B.** Keep the paragraph as approved.

**Q5. When is it recorded?** `v1-e09-t43` does affect the measurement.

* The base is card.select 1.4.0 given `kritik`, which renders as 1.2.0 and may answer with several passages. In
  `v1-e09-t43`'s count, 4 of 30 saved 1.2.0 answers did. The new version asks for one passage, so the joining would
  change mostly the base.
* **A (recommended).** Build now, and record only after `v1-e09-t43` is merged and this branch is synced.
* **B.** Record before. The base is then scored on cuts dev will no longer make, and its joined cards stop replaying.

Both arms would use dev's configuration: card.select on Sonnet 5.5 at high, and card.markup 2.0.0 on Sonnet 4.6. Three
samples each, as in `v1-e09-t17`, cost about **$4.10** for 6 cards or **$3.50** for 5. That is an estimate from 90
recorded cuts, and card 6 is longer than any of them.

**Q6. May these paths be added to the spec?**

| Path | Why |
|---|---|
| `scripts/golden_snapshots.py` | The check that offsets reproduce the card must accept the same breaks. Q1 A's exception is here too |
| `tests/golden` | The labeller's tests are here, and the scrub and structure checks must cover the new folder |
| `prompts/prompts.lock.json` | Locks card.select 1.5.0 |
| `tests/evals/baselines/card_spans_kritik` | The kritik reports, kept out of the folder the promotion gate reads |

### Questions for the coach

* **C1 (yes or no).** Card 8 is the Cambridge article from *Perspectives on Politics*, whose cite ends in someone else's
  initials. **Did you cut or re-cut this card yourself, so that its selection and underlining are your own, and have
  you checked that it names no student?** Anything but yes leaves it out.
* **C2 (yes or no).** May the sentence "Leave out only a stretch that is off the argument" be removed from the kritik
  paragraph, because a card is now always one unbroken passage?
* **C3 (yes or no), only if Q1 is A.** Will you copy the whole Lancaster PDF by hand, with a blank line between
  paragraphs?

**The coach's answers (2026-12-24):**

* **C1: re-cut by the coach.** "I did re-cut it myself." The answer does not mention the check for names, so that half
  is still open. Card 8 is not imported until the coach confirms it, which the import command also asks.
* **C2: yes.** The sentence may be removed. Q4 is still the PM's to rule.
* **C1, the name check: yes**, at the import's prompt, for all six cards.
* **C3: yes**, done: the whole PDF, with a blank line between paragraphs.
* **C4 (2026-12-25): all six confirmed as kritik.** The question was whether each of the six is a kritik card. The
  coach gave each card's role in the argument: `ld-101`, `ld-102` and `ld-103` "kritik link", `ld-105` "kritik impact",
  `ld-106` "kritik solvency/alternative". `ld-104` was first called "a link/impact card", and link and impact are card
  types of their own, so the session asked again: "a kritik link and impact card". All six are `confirmed` in
  `card_types.json`, before any recording, because each report keeps the set's digest and the digest covers the types.

### Two things found on the way

* **The importer would have published cutters' initials.** In all five of cards 3, 4, 5, 6 and 9 the mark sits inside
  the cite's closing bracket, where the import step does not look. Card 8's has a form that the `repair` command's
  check misses too. The build fixes this first, by a test shown failing, before any card is imported.
* **The coach's file has changed since 2026-12-15.** The words and the underlining of the six cards are the same.
  Highlighting was added to all six, and card 3 has a new tag. I would import from the current file.

### What the result can and cannot say

The paragraph was drafted from these cards, so the reading is in-sample. `v1-e09-t17`'s rule for a type passes when the
mean selection F1 is not worse by more than 0.05, so kritik could pass with no gain at all. The report will give the
difference itself beside the verdict.

### Order of work after the rulings

1. The importer's initials, then the labeller's breaks, each with tests shown failing first.
2. The coach's copy (Q1 A), then cards imported and labelled. **Stop with the count if it is under 5.**
3. The kritik set's split and types, and card.select 1.5.0, which renders the other five types as 1.4.0 does.
4. After `v1-e09-t43` merges: sync, then the operator's recordings, the replays and the verdict.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `kritik-guidance-tested-once-five-kritik-cards-are-in` | Done | `pytest tests/scripts tests/evals/card_spans -k "kritik or label"` → 33 passed. Recorded, replayed and judged |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the labeller's breaks | PASS | `pytest tests/golden` → 396 passed. Cards 3 and 6 are `ld-101` and `ld-104`, one passage each, with 11 and 22 breaks. The 31 committed cards: the same labels as before, 0 refused |
| ac2: at least 5 kritik cards | PASS | 6 cards, all confirmed as kritik by the coach (C4). `import_golden_card.py check --snapshots` on the set → snapshots verified 6 of 6, evidence reproduced 6 of 6, clean. On the main set → 31 of 31, clean. `label_golden_card.py --render-expected --check` → 6 compared, 0 differ |
| ac3: the kritik paragraph recorded and judged | PASS | The operator recorded six samples on 2026-12-25, each `exit=0`. All six replay offline and reproduce. As a type, +0.021 selection F1, and +0.007 without the hand-copied cards; the rule allows a fall of 0.05. Reported as in-sample |

## Files changed

* `scripts/`: the breaks and the hand-copy exception (`golden_snapshots.py`), the labels through breaks
  (`label_golden_card.py`), the cutter's mark, the exception and the case numbers (`import_golden_card.py`).
* `prompts/`: `card/select@1.5.0.md` and its lock entry.
* `tests/fixtures/`: the kritik set's folder (six cards, README, index, split and types), and a pointer in the main set's README.
* `tests/evals/baselines/card_spans_kritik/`: the six reports, scores and case IDs only.
* `docs/data/kritik-guidance-experiment.md`: the result.
* `tests/golden/` and `test_card_type_guidance.py`: below.
* The spec: the rulings and the four paths.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 28 (11 for the kritik set, 5 for the importer, 7 for card.select 1.5.0, 5 for the committed folders) | 0 | about 3 |

Three over 25: seven are one parametrized comparison of card.select 1.5.0 with 1.4.0 and its kritik case, and five are
the existing committed-folder checks run on the second folder.

**Shown failing first.** The breaks, the hand copy and the importer: 10 failed, 67 passed, before the code was
written. The import test then failed for a wrong reason, so it was run again on the old importer and failed at its
assertion. card.select 1.5.0 as a copy of 1.4.0: 1 failed, the kritik test, because the paragraph is not there.

**Planted breaks: 13 run, 12 caught, 1 survived and was fixed.** The survivor let the structure check take a hand copy
of any other link in the kritik set. An assertion was added, and the same break now fails.

The committed set's own test was shown failing on two plants: the Suchman cards on two sides, and four cards. The test that
ties the committed reports to the committed set failed alone when one card's label was moved by a character.

**A gap of my own, fixed.** The first version accepted a listed break in the **main** set as well, in both checks. The
ruling is for the kritik set only. A test was added, shown failing, and both checks now refuse it.
**The labeller had the same gap,** found by the PM's reading of `300116b`: it tried breaks for any card that exact
matching refused, in any folder, and wrote its `expected.json`. Now it tries them in the kritik set only. Its test was
shown failing first (1 failed, 10 passed), because the file was written. No committed label moved: both sets relabelled
from scratch in a copy give the same `expected.json` files, 6 and 31, byte for byte.

| Check | Result |
|---|---|
| `pytest tests/golden`, with the six cards | 396 passed |
| `test_card_type_guidance.py`, the model tests, and two evidence files | 1071 passed |
| `ruff check scripts tests`, `pyright`, `lint-imports` | clean; 0 errors; 24 kept |
| `lock_prompts.py --check`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py` | OK |
| **After the sync with `v1-e09-t43` (2026-12-25):** | |
| `ruff check .`, `ruff format --check .`, `pyright`, `lint-imports` | clean; clean; 0 errors; 24 kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `lock_prompts.py --check` | OK |
| `import_golden_card.py check --snapshots` on both sets; `--render-expected --check` on the kritik set | 6 of 6 and 31 of 31, clean; 6 compared, 0 differ |
| The affected set: `scripts/affected_tests.py --run --slow` | 192 of 901 test files: 7209 passed in 155 s, and the slow tests, 13 passed in 20 s |
| After the recording: `pytest tests/golden` | 397 passed. Only the reports, a data page, one test and this report were added after the affected set ran |
| **After the labeller's fix and the sync onto `073baa9` (2026-12-25):** | |
| `scripts/task sync` | No conflicts; all 16 commits unchanged by `git range-diff`; nothing pushed. `v1-e09-t34` had not merged |
| `pytest tests/golden` and `test_card_type_guidance.py`; `pytest tests/evals/card_spans` | 441 passed; 620 passed |
| `import_golden_card.py check --snapshots`, and `label_golden_card.py --render-expected --check` before the sync, on both sets | 6 of 6 and 31 of 31, clean; 6 and 31 compared, 0 differ. No committed `expected.json` changed |
| `lock_prompts.py --check`, `ruff check`, `ruff format --check`, `pyright`, `lint-imports` | OK; clean; clean; 0 errors; 24 kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| The affected set, once, with no other worktree testing | 217 of 904 test files: 8277 passed and 2 expected failures, already on dev, in 191 s; the slow tests, 13 passed in 21 s |
| Left to the pull request's CI | 8 test files, 39 tests, in `tests/smoke` and the CLI's `bucket_mode` |

## Deviations from the spec

None beyond the paths the PM added.

## Decisions and assumptions

* **The kritik set's case IDs start at `ld-101`**, so both sets can share the operator's snapshot folder, which is
  keyed by case ID.
* **In the kritik set, any gap that is not an accepted break refuses the card.** The main set splits a card at text the
  cutter dropped without a mark; Q3 rules that out here.
* **Digits alone are allowed in a break**, as ruled. So a break could hide a changed number of up to 12 characters. The 33
  breaks measured are 31 footnote markers and 2 hyphens.
* **`case.json` records the PDF's link for cards 4 and 5**, not the cite's, because the PDF is what was copied.

## Operator follow-ups

* **Done:** the paste (`"paragraph_count": 37`) and the import (`imported 6, refused 0`).
* **Done:** the coach's C4 answer, for all six cards.
* **Done:** the sync onto dev with `v1-e09-t43` (`c8fe3ab`), by `scripts/task sync` on 2026-12-25. No conflicts, all 12
  commits unchanged by `git range-diff`, and nothing pushed.
* **Done:** the recording, below, on 2026-12-25. $4.39 and 13 minutes. Nothing is left to run.

### Record both versions, three samples each

**Done on 2026-12-25.** One block for all six samples, the two versions in turn. It writes only under `~/.debate-intelligence/t24-kritik-guidance/`,
and nothing in the repository changes. It needs an AWS session and the Claude API key.

* **Cost:** about $3.85 to $5.35 for all six, before repairs. **The cap is $1.50 a sample, so $9.00 at the very most** for
  one uninterrupted run.
* **Budget:** each sample starts only when $4.50 is left today and in the month to date: its cap, and $3 kept for the
  coach's cutting. Read on 2026-12-25: $10.00 and $16.86.
* **Time:** about 10 to 15 minutes, an estimate from `v1-e09-t17`'s 6 seconds a call.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in
W=/Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t24-kritik-guidance-tested-once-five-kritik-cards-are-in
T=${HOME}/.debate-intelligence/t24-kritik-guidance
K=${W}/tests/fixtures/golden_cards_kritik
if env | grep -q '^DEBATE_'; then
  echo "STOP: DEBATE_ overrides are set in this shell:"; env | grep -oE '^DEBATE_[A-Z_]*'
elif ! aws sts get-caller-identity --profile debate-dev-bedrock >/dev/null 2>&1; then
  echo "STOP: no AWS session for debate-dev-bedrock; run aws sso login --sso-session debate, then this again"
else
  for A in 1-1.4.0 1-1.5.0 2-1.4.0 2-1.5.0 3-1.4.0 3-1.5.0; do
    N=${A%%-*}
    V=${A#*-}
    O=${T}/select-${V}-sample-${N}/cassettes
    B=$(DEBATE_ENV=dev uv run --frozen --project ${W} debate-research --json usage | python3 -I -c 'import json,sys; l=json.load(sys.stdin)["data"]["limits"]; m=min(l["daily_remaining_usd"],l["accrued_remaining_usd"]); print("ok" if m>=4.50 else "short", f"{m:.2f}")')
    if [ "${B%% *}" != ok ]; then
      echo "STOP before ${V} sample ${N}: dev has under 4.50 USD left today or in the month to date [${B}]"; break
    fi
    echo "${V} sample ${N}: dev budget left ${B#* } USD"
    P=(); [ -d ${O}/complex_reasoning ] && P=(--reuse ${O})
    R=(uv run --frozen --project ${W} ${W}/scripts/run_card_span_eval.py --split all --select-version ${V} --markup-version 2.0.0 --sample ${N} --fixtures ${K} --split-file ${K}/split.json --card-types ${K}/card_types.json --cassettes ${O} --detail ${T}/detail)
    "${R[@]}" --model-mode record --max-cost 1.50 "${P[@]}" && "${R[@]}" --reports ${T}/reports
    X=$?
    echo "${V} sample ${N} exit=${X}"
    [ ${X} = 0 ] || break
  done
fi
```

**Success:** six lines from `1.4.0 sample 1 exit=0` to `1.5.0 sample 3 exit=0`, and no `STOP`. Paste back everything it prints.

* **`STOP`** says why, and no further call is made.
* **`exit=1`:** a card quoted text its source does not hold. Paste it, and stop.
* **`exit=2`:** it stopped before scoring, and the line above says why. Paste it.
* **If it is interrupted, or stops for budget,** run the same block again. Saved answers are reused, not paid for twice.
* **`failed validation and was repaired`** is a warning, not a failure.

**Where the figures come from.** Input is fitted on the saved answers of card.select 1.4.0 (129) and card.markup 2.0.0 (89),
and applied to these six articles. The top of the range has the model cutting 2.5 times the coach's length. The budget
guard refuses a call unless its worst case still fits, which is up to $0.41 here, so a cap near the expected cost would
stop a sample early.

**How the block was tested,** with no AWS or model call: it parses under `zsh -n`, and with `aws` and `uv` replaced by stubs
it ran the six samples in turn, reused saved answers on a second run, and stopped for a budget of $4.49, for a sample that
exited 2, for no AWS session, and for a `DEBATE_` variable left in the shell. The harness itself refused the first call
under a cap of $0.01.

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

* **1.5.0 on new kritik cards** (`v1-e09`), by the PM's ruling above. They need articles the tool can fetch itself, and the
  paragraph must not have been drafted from them.
* **The rationale's 1,000-character limit** caused 14 of the 17 repairs here. `v1-e09-t26` already raised it.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (complete)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** Accepted as complete. The code, the tests and the six reports were read on the branch. No test was run for this review.

* **The pull request waits on two things.** `v1-e09-t34` merges first. And the coach says yes to the full text of the six kritik cards going into this public repository, in `team-card.docx` and `expected.docx`, as the 31 main cards' text already does. That yes was asked for and had not been given when this was written. Nothing is pushed until it is.
* **ac1 to ac3 pass, and the Goal is Succeeded.**
* **Ruling on the report's question: A.** Dev stays on `card.select` 1.4.0. Version 1.5.0 is to be tested on new kritik cards that its paragraph was not drafted from; that task is to be filed.
* **No version that guides kritik is pinned before `v1-e09-t47`,** which makes the promotion gate refuse a typed version that guides a type with no golden card. This separate kritik set does not count as one.
* **The result shows no gain to rely on.** Selection F1 goes from 0.812 to 0.834 on six cards, and from 0.764 to 0.771 without the two hand-copied ones. The paragraph was drafted from these cards. The means, the cost and the repairs match the six committed reports.
* **The exceptions stay in the kritik folder.** The first reading found the labeller trying breaks in any folder. It now tries them in the kritik set only, and a test holds it to that. The main set's checks are no looser, and its labels did not move.
* **`card.select` 1.5.0 differs from 1.4.0 only by the kritik paragraph,** and no pin, route or threshold changed.
* **The sync onto `073baa9` changed none of the earlier commits.**
* **Not checked:** the intervals, the test results and the planted breaks are the report's. The pull request's `ci` must be green, `tests/smoke` and `bucket_mode` included.
