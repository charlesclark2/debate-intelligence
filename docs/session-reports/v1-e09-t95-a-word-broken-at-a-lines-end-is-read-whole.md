# Session report: v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole

| | |
|---|---|
| Task | `v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole` — A word that a PDF breaks at the end of a line is read whole |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t95-a-word-broken-at-a-lines-end-is-read-whole.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t95-a-word-broken-at-a-lines-end-is-read-whole.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t95-a-word-broken-at-a-lines-end-is-read-whole` |
| Session status | PARTIAL: the proposal is ready for the PM's ruling. No code is written <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**I propose joining broken words with the document's own spelling first, and a word list second.** On the 38 stored PDFs this mends 178 of the
228 broken words that today's rule leaves, and I found no wrong join. It would mend 8 of the 9 broken words in the dev cards.

* **Today's 824 open breaks are mostly not broken words.** I read all of them: 228 are broken words, 397 are inside web addresses, 164 are real hyphens,
  31 read either way, and in 4 the next line belongs to other text.
* **A word list is worth it.** Without one, the best rule mends 114 of the 228.
* **Joined letters:** five characters, 550 places. They can become plain letters with nothing else changed.
* **Cost:** a new layout version, no snapshot remade, no request changed and nothing to record.

The ruling needs answers to [eight questions](#questions-for-the-pm). No product code, test or snapshot was changed, and nothing was asked of a model or a website.

## 1. Today's rule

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

## 2. The rules, measured on the same breaks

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

### The rule I recommend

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

### What it leaves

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

## 3. The word list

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

## 4. The breaks no rule may touch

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

## 5. Joined letters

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

## 6. What it costs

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

## 7. Cards already saved

* **They don't move.** A card is checked against its own saved text, never against a new reading of the PDF. So its words, its hash and its verdict stay. This follows from the code. Nothing is built, so there was nothing to run.
* **Ten dev cards would read better if cut again:** five with a broken word, six with joined letters, one of them with both. Their ids end in `Y211KX`, `W7EVWX`, `Z2PT73`, `XS1705`, `FHEM7R`, `8MF12X`,
  `EY01D3`, `REKBV9`, `CQX225` and `EHHFZN`.
* A new cut mends 8 of the 9 broken words. The ninth, in `Y211KX`, starts with a capital.

**One thing the build must handle:** the credentials step compares a PDF's notes with an older saved text, letter by letter. It must treat a joined letter and its plain letters as the same, or a note could be read twice.

## Questions for the PM

1. **May a word list settle a break?** I recommend yes, within the limits above. It takes the mended words from 114 to 178, and its limits lost 4 of 4,716 real hyphens in the second test.
2. **Is it the American Hunspell list?** I recommend yes, if its license allows it. The operator would download one fixed version, and the license is read before the commit.
3. **May the list join a word that starts with a capital, at the start of a sentence?** I recommend no. It would mend 4 more, but "Mr." looks like a sentence's end, so names would get through.
4. **Should words whose halves are both words stay broken, such as "in-formation"?** I recommend yes. It leaves 17, and the 9 after "re" or "un". Joining them is what turns "re-sign" into "resign".
5. **May another ending of the word in the same document count?** I recommend yes. It mends only 5 more, but it is what helps with a term the list lacks.
6. **Do the five joined letters become plain ones by a fixed table?** I recommend yes, and leaving the two rare ones (U+FB05 and U+FB06), which no stored PDF has.
7. **Should a word broken across two paragraphs be joined too?** I recommend not here. It moves paragraphs, so it deserves its own small task.
8. **Should the coach get a list of the ten cards?** I recommend yes, made by the build and kept outside the repository like `v1-e09-t53`'s.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `broken-words-are-read-whole` | Not started | It waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal gives the counts, each rule's errors and the choice about a list, and the PM has ruled | NOT RUN | The proposal is above. The PM's ruling is still to come |
| ac2: a broken word is read whole, and a real hyphen stays, by tests | NOT RUN | No code before the ruling |
| ac3: names, numbers, ranges, addresses and formulas stay, by tests | NOT RUN | The same. [Made-up lines](#4-the-breaks-no-rule-may-touch) were tried on the stand-in only |
| ac4: joined letters become plain in the text, the card, the search and the Word file | NOT RUN | The same |
| ac5: breaks settled, open and wrong, before and after | NOT RUN | The same. The figures above are the stand-in's, and must be taken again on the finished code |
| ac6: no snapshot remade, and changed requests listed | NOT RUN | None remade and none changed so far. To be shown again on the finished code |
| Node: `uv run pytest packages/debate_core/tests -k "pdf_layout or hyphen or pdf_extractor"` | NOT RUN | Nothing to test yet |

**The Goal stays `InProgress`.**

## Checks run

| Check | Result |
|---|---|
| `scripts/affected_tests.py --run --slow`, once | 50 test files, 1,593 passed in 129 s |
| `ruff check .`, `ruff format --check .`, `lint-imports` | Clean; 24 contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| `pyright` | Not run: no Python file changed |

**Left to the pull request's CI:** 4 tests in one file of `tests/smoke`.

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None.

## Decisions and assumptions

* **The measuring scripts are not worth keeping in the repository.** They stand in for code the build will write, and the hand labels hold words of stored articles.
* **The labels are worth keeping for the build,** which needs them for ac5. Labels and scripts are in `~/.debate-intelligence/t95-line-end-hyphens`, readable only by its owner. Delete the folder when the task closes.
* **The dev database was copied, and only the copy was opened.** I deleted the copy and the texts read from the PDFs.

## Operator follow-ups

None before the ruling. If the list is approved, its download will be one.

## Follow-up work

* Words broken across two paragraphs, if the PM agrees with question 7.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
