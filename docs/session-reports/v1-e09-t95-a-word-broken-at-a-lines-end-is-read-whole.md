# Session report: v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole

| | |
|---|---|
| Task | `v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole` — A word that a PDF breaks at the end of a line is read whole |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t95-a-word-broken-at-a-lines-end-is-read-whole.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t95-a-word-broken-at-a-lines-end-is-read-whole.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole` |
| Session status | COMPLETE <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The ruled rule is built, and it makes no wrong join on the 38 stored PDFs.** It mends 175 of the 228 broken words that were open. Joined letters
such as "fi" are plain letters now. The new layout version is `pdf-layout-4`.

* **Three fewer than the proposal's 178.** Ruling B is why: a note no longer settles a word that starts with a part such as "under" or "ex".
* **"de-escalate" keeps its hyphen, and "de-cision" is joined.** The second group of first halves costs none of the 178.
* **Nothing else in the texts changes:** 175 hyphens and 550 joined letters, in 13 PDFs.
* **Nothing to record.** All 189 requests I replayed to `card.select`, `card.markup` and `cite.choose` are the same, repairs included. No golden snapshot was remade.
* **Saved cards don't move.** All 204 keep their verdict.
* **One ruling had nothing to change:** no schema holds a join, so the snapshot's schema is as it was ([ruling D](#saved-snapshots-and-ruling-d)).

There are [two small questions](#new-questions-for-the-pm). Neither holds up the merge.

## The finished code on the stored PDFs

The same 824 breaks and the same hand labels as the proposal, with the 2020 list.

| | Broken words mended, of 228 | Wrong | Either way, but joined | Left open, of 824 |
|---|---|---|---|---|
| The proposal's rule c, 2018 list | 178 | 0 | 0 | 646 |
| **The finished code, 2020 list** | **175** | **0** | **0** | **649** |

| Decided by | Joins | Its `JoinDecision` |
|---|---|---|
| The word list | 162 | `word_list` |
| A note or another line left out of the text | 8 | `joined_form_in_notes` |
| Another ending in the document | 5 | `related_form_in_document` |

* **What differs from the 178:** no new join, and three lost: two in `8d9f` and one in `6b10`. I read each. They are broken words that now stay broken.
* **The other 1,207 breaks are decided exactly as before.**
* **By PDF:** `6b10` 43, `531f` 34, `8d9f` 22, `6ca3` 20, `bf48` 16, `5b5c` 13, `70e3` 10, `fe23` 10, `052d` 5, `b35e` 2. `ld-007` is `5b5c`: 13 mended. `pf-014` is `7aac`: none.

**Why 53 broken words stay**

| Reason | Words |
|---|---|
| The first half is a part, such as "un" or "under" | 15 |
| Both halves are words | 14 |
| It starts with a capital | 13 |
| The list lacks it | 8 |
| A combining part before a word | 2 |
| It looks like part of an address | 1 |

**The second test,** on hyphens that articles print inside a line:

| Test | Words | Would lose the hyphen |
|---|---|---|
| Every hyphenated word, by the list alone | 4,716 different, in 16,681 places | 4 words, 4 places. The same 4 as in the proposal |
| Words that an article prints with a hyphen once, if all its other words stood in notes | 5,727 | 28 by notes, 3 by the list. I read them: each is the same word in another spelling |

The rule of `v1-e04-t04`, which stays as it is, would join 99 of those 5,727 when the other spelling is in the text.

## The two groups of first halves

**Parts, never joined by the new evidence (49):** anti, auto, bi, bio, co, counter, cross, cyber, eco, electro, ex, exo, extra, hyper, inter, intra, macro, mega,
meta, micro, mid, mini, mono, multi, non, over, para, photo, poly, post, pre, pro, proto, pseudo, psycho, quasi, re, self, semi, sub, super, supra, techno, trans,
tri, ultra, un, under, uni.

**Combining parts, not joined before a listed word (15):** crypto, de, empirico, endo, geo, giga, neo, neuro, ortho, robo, socio, technico, tele, thanato, thermo.

* **What the second group costs of the 178: none.** Two broken words stay open because of it, and the proposal left both open too.
* **Nine come from the search** of the 4,716 words: crypto, empirico, endo, giga, neuro, ortho, robo, technico and thanato.
* **"mis" was found too, and I left it out.** It would keep open four broken words that are mended now, and "mis-judge" and "misjudge" are one word.

## Joined letters and the recorded places

* **The table is fixed:** U+FB00 to U+FB04. A property test shows that U+FB05, U+FB06, an ellipsis, a raised and a lowered number, a wide letter and a loose accent stay.
* **They are made plain first.** So "ef-" before a joined "fi" is judged as "ef-" and "ficient".
* **The places stay right.** One made-up line has a joined letter, a power, a note's number and a broken word. The join, the power and the note's mark are each where they should be.
* **The check that names raised numbers a card lacks still reads the file's own text,** so a note's mark is given its place there, not in the longer text.
* **A cite's title and authors are plain too,** when they are read from a PDF's first page or its properties.
* **Credentials (ruling G):** with an older text that holds the joined letter, or one that holds the plain letters, the author's note is read once. With a text that lacks it, it is read, and none is lost.

## Saved snapshots and ruling D

* **The validator knows the three new decisions,** and refuses one that says it kept its hyphen.
* **The snapshot's schema has nothing to learn.** A snapshot records what was left out of a PDF. It doesn't record its joins, and neither does any other published schema. `export_schemas.py --check` finds all 10 up to date.
  So a join's decision can be read where the text is made, not from a saved snapshot. That was so before this task.
* **Snapshots saved before still load:** all 253 on dev and the one on prod, with every hash checked.
* **A build from before this task** loads a new snapshot, reads its text and doesn't call it outdated. I ran that build on a made-up one. It would only extract an article anew under its own rules if it had no saved text.

## Requests, before and after

Each eval was replayed twice, with the code before this task and with the finished code. The model was off and the network refused. I compared the requests' keys, and printed no card's words.

| Replay | Requests | Changed |
|---|---|---|
| Prod's card state, 40 golden cards, sample 1 | 40 `card.select`, 40 `card.markup`, 6 repairs | None |
| Dev's card state, 27 dev cards, sample 4 | 27 `card.select`, 27 `card.markup` | None |
| The golden cites | 30 `cite.choose`, 4 repairs | None |
| The second cite set | 13 `cite.choose`, 2 repairs | None |

The ids that change: none. There is no recording block.

## Time and memory on this Mac

| | |
|---|---|
| Working out the list's 77,950 words, once in a process | 0.12 to 0.14 s |
| Memory it keeps, and its peak while loading | 6.0 MB, 13.5 MB |
| Size in the package | 0.57 MB, the license included |
| The largest PDF (298 pages), read whole, before | 13.8 and 17.4 s of processor time |
| The same, after | 14.9 and 13.6 s |

The Mac was busy, so the two readings vary more than the change costs. The layout step alone takes about 0.25 s of it. Peak memory was 125 to 137 MB on both.

## New questions for the PM

1. **Should more combining parts be in the second group, which no stored article happens to print?** Such as "aero", "anglo", "ethno", "nano", "narco" and "petro". I recommend yes. They cost none of
   the 175, and the list would turn "petro-dollar" into "petrodollar". I left them out because your ruling asked for a search of the articles.
2. **Should the optional pre-commit hooks skip the three list files?** I recommend yes, in the next small task. The word file is over the hooks' 500 KB limit, and two of the files have blanks at line ends that a hook would strip.
   CI doesn't run those hooks, none is installed on this Mac, and the pin test catches any change.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `broken-words-are-read-whole` | Done | Its command: 139 passed in 25 s |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives the counts, each rule's errors and the choice about a list, and the PM has ruled before any code | PASS | [The proposal](#the-proposal-as-ruled-on) at `a8d6958`; the rulings of 2026-12-29 are in the spec. The first code came after |
| ac2: a broken word is read whole and a real hyphen stays, shown failing first | PASS | `test_pdf_layout.py::test_a_break_the_text_leaves_open_is_joined_only_as_ruled` and the two tests after it. [Red first](#tests-shown-failing-first) |
| ac3: a break that reads both ways, a name, a number, a range, an address and a formula stay | PASS | The same test has a row for each |
| ac4: joined letters are plain in the text, the card, the search and the Word file, and nothing else changes, shown failing first | PASS | `test_pdf_extractor.py::test_a_word_with_a_joined_letter_is_found_by_a_search_and_is_plain_in_the_card_and_the_word_file`, and the property test in `test_pdf_layout.py` |
| ac5: breaks settled, open and wrong, before and after | PASS | [The finished code on the stored PDFs](#the-finished-code-on-the-stored-pdfs): 824 open before, 649 after, 175 settled, 0 wrong |
| ac6: no golden snapshot remade, and changed requests listed | PASS | None remade. [None of 189 changed](#requests-before-and-after) |
| Node: `uv run pytest packages/debate_core/tests -k "pdf_layout or hyphen or pdf_extractor"` | PASS | 139 passed in 25 s |

## Checks run

| Check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow`, once on the final code | **Stopped at its 600-second bound, about 80% of the way.** 641 of 993 test files were chosen, because `extraction.py` reaches the root test setup, and the Mac's load was about 30. It named two failures, [both settled](#the-two-failures) |
| `ruff check .`, `ruff format --check .`, `lint-imports` | Clean; 24 contracts kept |
| `pyright`, the whole project | 0 errors |
| `export_schemas.py --check`, `check_thin_handlers.py` | OK |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev`, `docs_index.py --check-descriptions` | OK |
| The 37 test files that name the made-up PDFs or the changed modules, by name | 2,262 passed in 22 s |
| The 37 more that use the shared card and cite worlds, by name | 1,410 passed in 59 s |
| The `debate_core` wheel, built offline | It holds the word file, the affix file, the README and the pin |

**Left to the pull request's CI:** the last fifth or so of the affected set, apart from the files run by name above, and 595 tests in 62 files of `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. CI must be green before the merge.

### The two failures

* **`test_export_service.py::test_bundle_of_cards_in_the_rendering_profile_writes_todays_bytes` was caused by this task.** It pins a Word file's bytes, and one of its cards is cut from the made-up journal article, where "resur-rection" is now one word.
  I compared the file before and after. Only the article's text hash, in two places, and one id made from it differ. The printed document is the same byte for byte. I pinned the new bytes.
* **`test_author_notes.py::test_no_page_stalls_the_reading[10,000 bios]` ran out of time under the load.** By itself it takes 0.73 s of its five, and passes.

**One test fails on a busy Mac, with this task and without it:** `test_author_sources.py::test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite` has five seconds of clock time. At a load of 25 it ran out both on this
code and on the code before it. Its processor time is the same on both, about 2 s. Dev has since given it more time (#1296), which this branch doesn't have yet.

## Files changed

* **`debate_core/retrieval/`:** `broken_words.py` (the rule and the two groups), `english_words.py` (the list), `joined_letters.py`, `pdf_layout.py`, `extraction.py`.
* **`debate_core/retrieval/data/`:** `en_US.dic`, `en_US.aff`, `README_en_US.txt`, unmodified, and `en_US.sha256`. All three match your digests.
* **`debate_core/integrations/pdf_extractor.py`** and **`debate_core/application/author_sources.py`.**
* **Tests** in `packages/debate_core/tests`, the made-up PDF builder and one expectation in `tests/fixtures/extraction`, the spec and this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 10 tests, 66 cases with their rows | 0 | About 0.2 (the changed files' tests sum to 6.9 s before and 7.0 s after, in one process) |

The rows are over 25 because the rulings name so many words. Each is one line of a table.

**Expectations that changed,** each because of a ruling: "resur-rection" in the made-up journal article is now read whole; two made-up lines used "exam-ple", which the list now joins, and use "krit-ik" instead; the version pin says `pdf-layout-4`; and the exported Word file has [a new pin](#the-two-failures).

### Tests shown failing first

They ran against a skeleton with the new names and no rule: **31 failed.** Five of those had stopped at a mistake in my made-up PDF. With that mended, they failed at their own assertions too: a "fi" still one character in the text, the title, the card and the note.
The rows for hyphens that must stay passed on the skeleton, as they should. The planted breaks below show that they can fail.

### Planted breaks

20 rules were broken one at a time, and **all 20 are caught.** On the first try five were not: a hyphen printed elsewhere (three ways), a capital in the second half, and a note's place in the file's own text.
Each has a row or a test of its own now.

## Deviations from the spec

* **No schema file changed,** though ruling D allowed it. [Why](#saved-snapshots-and-ruling-d).
* **Two files in `tests/fixtures/extraction` changed.** They are outside the spec's package list, and the layout tests read them.

## Decisions and assumptions

* **A list decides only what the page prints.** It is asked about small-letter words. Its names are left out, so it can't make a surname of two halves.
* **A compound broken inside its last word** ("self-govern-ment") is judged by the two halves beside the break. The first hyphen stays.
* **"Printed elsewhere" includes the inside of a longer compound,** so "non-de-escalate" would protect "de-escalate".
* **The measuring scripts and hand labels stay outside the repository,** in `~/.debate-intelligence/t95-line-end-hyphens`, until you accept. They hold words of stored articles.

## Operator follow-ups

* **After you accept:** delete `~/.debate-intelligence/t95-line-end-hyphens`.
* **For the coach:** `~/.debate-intelligence/cards-with-broken-words-and-joined-letters.md` lists the ten dev cards, readable only by its owner. Five hold nine broken words, and a new cut mends eight. Six hold joined letters.

## Follow-up work

* `v1-e09-t98`: a word broken across two paragraphs.
* The two questions above, if you agree.

## The proposal, as ruled on

This is the text at `a8d6958`, unchanged but for its headings. Its figures are those of the stand-in rule with the 2018 list. The figures above replace them.

### 1. Today's rule

Over the 38 stored PDFs (2,047 pages), on dev's code:

| What the rule does with a line's end | Breaks |
|---|---|
| Joins: the document spells the word without the hyphen | 618 |
| Joins: a soft hyphen, printed only at a break | 97 |
| Keeps: the document spells it with the hyphen | 343 |
| Keeps: a dash, or no letter on one side | 149 |
| **Open: the hyphen stays because the document doesn't say** | **824** |
| All | 2,031 |

**`v1-e09-t53`'s figures.** 824 is right. "At least 189" broken words is right as a minimum: by hand I count 228, in 13 PDFs. Its "17 PDFs" I can't
reproduce. The 824 are in 31 PDFs.

| The 824, read by hand | Breaks | Right answer |
|---|---|---|
| Inside a web address | 397 | Keep |
| A broken word | 228 | Join |
| A real hyphen, or a dash printed as one | 164 | Keep |
| Reads either way, as "long-standing" and "longstanding" do | 31 | Keep |
| The line below belongs to other text | 4 | Keep |

**Dev cards.** Of the 35 cut from PDFs, 13 hold an open break and 5 hold a broken word, nine words in all. That matches the spec's 5.

**Today's joins look right.** They are 496 different words. I read the 247 that a dictionary could not clear, and none is wrong.

### 2. The rules, measured on the same breaks

**The sample is all 824 breaks**, so nothing was drawn. I labelled each from its two halves, and read the text around the unclear ones. For the PDFs of the held-out
cases `ld-007` and `pf-014` I read the halves only.

**A second test, because I built the rules on those same breaks.** In all 253 stored articles I took every word printed with a hyphen inside a line: 4,716 different words in
16,681 places. Each was treated as if a line broke at its hyphen. A good rule joins almost none.

| Rule | Broken words mended, of 228 | Wrong | Either way, but joined | Left open, of 824 | Real hyphens lost in the second test |
|---|---|---|---|---|---|
| **a1.** No list: the spelling anywhere in the document, notes too | 13 | 0 | 0 | 811 | 93, see below |
| **a2.** a1, and other endings of the same word | 67 | 0 | 2 | 755 | 113, see below |
| **a3.** a2, and a fixed set of word endings such as "-tion" and "-ment" | **114** | 0 | 2 | 708 | As a2 |
| **b1.** List only: join whenever the list has the joined word | 206 | 6 | 12 | 600 | 411 words, 1,291 places |
| **b2.** List only, with [its limits](#the-rule-i-recommend) | 169 | 0 | 0 | 655 | 4 words, 4 places |
| **c.** The document first, then b2, then a2 with b2's limits | **178** | **0** | **0** | 646 | b2's 4, and a1's 93 |

* **a1 and a2 have their own second test,** since they need the article. Of 5,692 words that an article prints with a hyphen once, 93 and 113 are spelled without it elsewhere in that article.
  These rules would join them. Today's rule has the same habit, and all 93 are the same word in another spelling. In rule c the endings add none to them.
* **Of b2's 4,** two look like broken words already printed that way, and two are real compounds. None turns into a different word.
* **b1 shows why the limits matter.** It would turn many compounds into one word.
* **The order in c.** A hyphen the document prints elsewhere always wins. On these breaks, asking the list first gives the same result.
* **A check from the other side:** of the 302 hyphens the document itself settles as real and that a list could touch, b2 joins none and b1 joins 22.

#### The rule I recommend

A break that today's rule leaves open is joined only if all of this holds:

1. It is not in a web address, both halves have at least two letters, and the second half starts with a small letter.
2. The document never prints the word with the hyphen, in any ending.
3. One of these says that it is one word:
   * the document prints it joined, anywhere, notes included;
   * the list has it joined;
   * the document prints it joined with another ending.

**The limits on the list and on the endings:**

* Nothing is joined when both halves are words by themselves ("in-formation").
* Nothing is joined when the first half is a part that often takes a hyphen, such as "re", "co", "pre", "un" or "anti".
* The list never touches a word that starts with a capital.

#### What it leaves

| Why a broken word stays broken | Breaks |
|---|---|
| Both halves are words | 17 |
| It starts with a capital: a name, a month, or a sentence's first word | 15 |
| The first half is a part like "re" or "un" | 9 |
| The list lacks it: rare words, misspellings, words broken twice | 8 |
| It looks like part of an address | 1 |
| All | 50 |

**Not counted in the 824: 132 paragraphs that end in a hyphen.** The word goes on in the next paragraph, often because a figure or a page's end is in between. The same rule would settle 41
of them, but joining them also joins two paragraphs. See question 7.

### 3. The word list

| | |
|---|---|
| Name | The American English Hunspell dictionary, `en_US`, made from Kevin Atkinson's SCOWL lists |
| Copy measured | The one on this Mac, inside R's `hunspell` package. Its note says LibreOffice's version 2018-11.01, updated December 2018 |
| Size | 49,270 entries, which give 77,735 small-letter words with their endings: 719 KB, or 202 KB compressed |
| License | **Not confirmed.** This copy has no license text. I remember it as a permissive one that asks for its notice to be kept. It must be read before anything is committed |
| Where it would live | `debate_core/retrieval/data/`, beside the public suffix list, with its SHA-256 and license |
| The cut worker's image | 0.2 MB more. No new package |
| Its memory | About 6 MB, of 2,048 MB. It loads once, in about 0.04 seconds |
| Reading time | The largest PDF (298 pages) takes about 0.3 seconds more |

* **A name, a debate term or a foreign word it lacks** keeps its hyphen, as today, unless the document prints it joined. So "kritik" mends itself in a paper that uses the word.
* **Adding the British list** mends 4 more by the list alone, and none more in rule c. I would leave it out.
* **The Mac's own list** (`web2`, from 1934) is a poor choice: with looser limits than b2's it mends 108, where this one mends 181, because it lacks most plurals and verb endings.

### 4. The breaks no rule may touch

Each made-up line was run through the recommended rule.

| Broken as | Result | Why |
|---|---|---|
| re- / sign | re-sign | "resign" is another word |
| co- / op | co-op | "coop" is another word |
| re- / cover, un- / ionized | Hyphen stays | The same |
| Smith- / Jones | Smith-Jones | The second half has a capital |
| Mr. But- / ler | But-ler | A list never joins a name, so this one stays broken |
| 2019- / 2024, 50- / 58, COVID- / 19 | Hyphen stays | A number |
| example.org/a-long- / standing/ | Hyphen stays | An address |
| x- / y | x-y | One letter: a formula |
| long- / term | long-term | Both halves are words |
| pre- / emptive, counter- / plan | Hyphen stays | A part that takes a hyphen |
| in- / formation | in-formation | Both halves are words. Safe, but still broken |
| govern- / ment, demon- / strate | government, demonstrate | Joined |

**The one risk I can name:** if a PDF skips a line and the two loose halves happen to make a listed word, they would be joined. It happens in none of the 4 such places.

### 5. Joined letters

| Character | Becomes | Places |
|---|---|---|
| U+FB01 | fi | 196 |
| U+FB00 | ff | 182 |
| U+FB02 | fl | 134 |
| U+FB03 | ffi | 36 |
| U+FB04 | ffl | 2 |
| All | | **550**, in 8 PDFs and 6 dev cards |

* **They are the right letters.** 549 words hold one. Written plainly, 529 are in the dictionaries. I read the other 20: they are names, two compounds and one misprint.
* **Nothing else changes.** The rule is a table of these five characters and no general clean-up. A general one (Unicode's NFKC) would also change ellipses, letters in formulas, lowered numbers and
  loose accents in these PDFs.
* **Proof, with the recommended rule:** old and new texts were compared letter by letter. In 38 of 38 PDFs, the only differences are 178 hyphens and these 550 characters.

**Today:**

| Where | With "find" stored as a joined letter |
|---|---|
| The evidence search index | "find" does not find it, by its own word splitter on a made-up line |
| Narrowing a saved search | Finds it |
| The Word file | Keeps the joined character as it is. I did not open one in Word to see how its search or fonts treat it |

### 6. What it costs

| | |
|---|---|
| Layout version | `pdf-layout-4`. The next cut from a stored PDF reads it again, as after `v1-e09-t53` |
| Stored PDFs whose text changes | 13 of 38: 10 by hyphens, and `1deb`, `8c08` and `caa6` by joined letters only |
| `card.select` and `card.markup` requests that change | **None.** They read the saved text, and no snapshot is remade |
| `cite.choose` requests that change | **None of 49:** 24 golden dev, 10 held-out, 15 in the second set |
| Price of recording | **$0** |

**The cite requests were replayed** with today's code and with the proposed rule standing in, with the model off and the network refused. I compared them by their keys, and deleted the output unopened.

**If a snapshot were made again on the PM's word,** this task would change three:

| Snapshot | Hyphens | Joined letters |
|---|---|---|
| `ld-007` (held-out) | 13 | 168 |
| `pf-025` (retired) | 0 | 4 |
| `case-11` (second set) | 44 | 0 |

* `ld-009`, `pf-014`, `ld-018`, `pf-018` and `case-13` would not change by this task. `v1-e09-t53` already changes most of them.
* Only `ld-007` is in today's card set. By the budget guard's rule, asking its `card.select` and `card.markup` again would hold at most about $0.60, and twice that if both answers needed a repair. I worked this out
  from the text's length. The guard itself was not run.

### 7. Cards already saved

* **They don't move.** A card is checked against its own saved text, never against a new reading of the PDF. So its words, its hash and its verdict stay. This follows from the code. Nothing is built, so there was nothing to run.
* **Ten dev cards would read better if cut again:** five with a broken word, six with joined letters, one of them with both. Their ids end in `Y211KX`, `W7EVWX`, `Z2PT73`, `XS1705`, `FHEM7R`, `8MF12X`,
  `EY01D3`, `REKBV9`, `CQX225` and `EHHFZN`.
* A new cut mends 8 of the 9 broken words. The ninth, in `Y211KX`, starts with a capital.

**One thing the build must handle:** the credentials step compares a PDF's notes with an older saved text, letter by letter. It must treat a joined letter and its plain letters as the same, or a note could be read twice.

### The eight questions

1. **May a word list settle a break?** I recommend yes, within the limits above. It takes the mended words from 114 to 178, and its limits lost 4 of 4,716 real hyphens in the second test.
2. **Is it the American Hunspell list?** I recommend yes, if its license allows it. The operator would download one fixed version, and the license is read before the commit.
3. **May the list join a word that starts with a capital, at the start of a sentence?** I recommend no. It would mend 4 more, but "Mr." looks like a sentence's end, so names would get through.
4. **Should words whose halves are both words stay broken, such as "in-formation"?** I recommend yes. It leaves 17, and the 9 after "re" or "un". Joining them is what turns "re-sign" into "resign".
5. **May another ending of the word in the same document count?** I recommend yes. It mends only 5 more, but it is what helps with a term the list lacks.
6. **Do the five joined letters become plain ones by a fixed table?** I recommend yes, and leaving the two rare ones (U+FB05 and U+FB06), which no stored PDF has.
7. **Should a word broken across two paragraphs be joined too?** I recommend not here. It moves paragraphs, so it deserves its own small task.
8. **Should the coach get a list of the ten cards?** I recommend yes, made by the build and kept outside the repository like `v1-e09-t53`'s.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. Every criterion passes and all the rulings are met.

- **What the PM read:** the new rule, the word list's reader, the joined letters, the changes to the layout and the credentials step, and the report. The three list files match the ruled digests, and the license ships with them.
- **Tried by the PM on made-up breaks:** "de-escalate", "geo-political", "socio-economic", "pre-empt" and "anti-trust" keep their hyphens; "re-sign" stays with "resign" in a note; "de-cision" and "govern-ment" are joined.
- **Tests, joined with dev at 79c101b:** 10,913 passed, 2 expected failures: 7,615 of the core's, 2,210 of the worker's, the evals', the docs' and the specs', and 1,088 of the command line's and the API's. 12 faults planted, 11 caught.
- **The one not caught:** no test fails when a half of one letter is allowed. The code has the limit, as ruled. A row such as "e-mail" goes into the follow-up below.
- **Not checked by the PM:** the figures on the 38 stored PDFs, the 189 requests and the 204 saved cards. They are the session's own.
- **Outside the package list:** the two fixture files are accepted, because the layout tests read them. No schema file needed a change.

**Rulings.** 1. Yes: "aero", "anglo", "ethno", "nano", "narco" and "petro" join the second group, in a small follow-up with the row above and a new layout version. It does not hold this merge: a wrong join there drops a hyphen and makes no other word. 2. Yes, in the same follow-up: the optional hooks skip the three list files.
