# Session report: v1-e09-t88-a-pdfs-cover-sheet-or-doi-confirms-its-cite

| | |
|---|---|
| Task | `v1-e09-t88-a-pdfs-cover-sheet-or-doi-confirms-its-cite` — A PDF's cover sheet, or a DOI on its first page, confirms its cite |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t88-a-pdfs-cover-sheet-or-doi-confirms-its-cite.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t88-a-pdfs-cover-sheet-or-doi-confirms-its-cite.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t88-a-pdfs-cover-sheet-or-doi-confirms-its-cite` |
| Session status | COMPLETE |

## Summary

A PDF's cite can now be verified from its own first page: by a repository's cover sheet, or by the one DOI the page states. The day a file was made, a file's name, and an upload folder whose year the page never states no longer reach a cite.

* **Verified PDFs: 3 of 38 before, 6 after.** Verified fields went from 15 to 35. No verified value was lost.
* **The rise is smaller than the spec's "7 to 9 more".** Two covers state their publication only in the reference, three state title and authors only there, and one has no reference at all. By ruling 1 those stay unverified.
* **`pf-014` and `ld-007` ask `cite.choose` exactly what they asked before.** One other card changed: `ld-009`, in its dates. The operator recorded its answer on 2026-12-29, with one call for $0.0036, and no card's score changed.
* **One verified title is longer than its paper's own title,** because the cover is wrong twice in the same way. See "Checked by hand".

## The counts before any change

Taken on the branch's first commit, with no model and no request, over the 38 PDFs stored in dev. The one dev golden card from a PDF is `ld-009`, and the second set has two, `case-11` and `case-13`. `pf-014` and `ld-007` are held-out, so I compared only digests of their requests and did not open them.

| | Count | Article ids |
|---|---|---|
| All four fields verified | 3 | `01MAGW48JQPRNN3PKWMNBBW6SD`, `01MAR5HD4P4DDP3DK17A5ZM47G`, `01MATA7KC3YPQCAR7GJ07GK855` (all from arXiv's abstract page) |
| Three fields verified | 1 | `01MAGZ3R22C3FW982YZRSRJR88` (Crossref, by the DOI in its address; no publication) |
| A cover sheet with a recommended reference | 5 | `01MA370S5B0F2876297N9VZT68`, `01MA372NNAMTBM7ERFAZ1ZRQYX`, `01MA7HK4B9DENEN8VVFMVGAEZP`, `01MAT9GKMXP7FYTS68R8TFF7SN`, `01MATERZ0Q1Y2FY4AZTR99Q62P` |
| A cover sheet that is little more than its reference | 3 | `01MA376Z08DXRTC67QWRJJTYTK`, `01MAGYB3PMXMZASA6A5QWJTER0`, `01MAT9XMGC39PHA3J099E7STWK` |
| An archive's cover with labels and no reference | 1 | `01MATA54ZW11FWK7NJSSFEVV0S` |
| Exactly one DOI on page 1 | 4 | `01MAGYB3PMXMZASA6A5QWJTER0`, `01MAGZBMHAP2MW1VSVKR25NJWH`, `01MATA3T28ZEJ0ZAP247EC61D9`, `01MATETFQ7KXHEV1D2Z2MZDQ5V` |
| Date from the day the file was made | 18 | `01M7VXJYC6B221NKZR3ARWBVTH`, `01M7VXKYK1RDF8A6SKNM34NWV8`, `01MA370S5AVJH6QH910RT581RX`, `01MA370S5B0F2876297N9VZT68`, `01MA372NNAMTBM7ERFAZ1ZRQYX`, `01MA376Z08DXRTC67QWRJJTYTK`, `01MA376Z08DXRTC67QWRJJTYTN`, `01MA379BFY6DJTWACMA6GDE5EW`, `01MA7HK4B9DENEN8VVFMVGAEZP`, `01MAGYB3PMXMZASA6A5QWJTER0`, `01MAGZAP0T7K68D1QRW6BSHXMQ`, `01MAGZBMHAP2MW1VSVKR25NJWH`, `01MAT9GKMXP7FYTS68R8TFF7SN`, `01MAT9PZB3VWMWETTYQC5ZJR30`, `01MAT9XMGC39PHA3J099E7STWK`, `01MATA54ZW11FWK7NJSSFEVV0S`, `01MATERZ0Q1Y2FY4AZTR99Q62P`, `01MATETFQ7KXHEV1D2Z2MZDQ5V` |

**Against `v1-e09-t72`'s report:** the 3 verified and the 18 creation dates still hold. One figure does not: it lists `01MADZ187HWW0YJ6Z351HFV4DD` among the PDFs with a DOI on page 1, and that page has none.

## After: each newly verified field, checked by hand

I read each cover against the cite. All 20 fields say what the first page says.

| Article | Authors | Title | Publication | Year |
|---|---|---|---|---|
| `01MA370S5B0F2876297N9VZT68` | right | right | right | right |
| `01MA372NNAMTBM7ERFAZ1ZRQYX` | right | right | right | right |
| `01MATERZ0Q1Y2FY4AZTR99Q62P` | right | right | right, a working paper's series | right |
| `01MA7HK4B9DENEN8VVFMVGAEZP` | right | right | gap | right |
| `01MAT9GKMXP7FYTS68R8TFF7SN` | right | right by the cover, longer than the paper's own | shown, not verified | right |
| `01MAGYB3PMXMZASA6A5QWJTER0` | not verified | not verified | right | not verified |
| `01MAT9XMGC39PHA3J099E7STWK` | not verified | not verified | right | not verified |

**The title of `01MAT9GKMXP7FYTS68R8TFF7SN`:** the cover's title line and its reference both end with the heading of the journal's section, and page 2 shows the title without it. Page 1 agrees with itself, so ac4 holds as written, but the printed title is six words too long. See question 2.

**Right verified values lost: none.**

**How often the cover and Crossref disagree: not known for stored PDFs.** `01MAGYB3PMXMZASA6A5QWJTER0` is the only one with both a cover and a DOI, and no answer for its DOI is saved. Its own page names two years, 2017 and 2018, so a disagreement on the year is likely. On made-up PDFs a disagreement on the year, the journal or the authors leaves that field unverified.

## Which kinds of PDF still end with a gap

* **A cover whose publication stands only in the reference** (2). Publication is the one gap.
* **A cover that is little more than its reference** (3). Every value is shown, and only a journal the cover also names in a sentence is verified.
* **An archive's cover with labelled lines and no reference** (1). Nothing is verified.
* **Reports, memos and drafts with no cover and no DOI:** nothing is verified, as before.
* **A paper whose only date was the file's or the folder's** (12). It now has no date, where it had an unverified one.
* **A file whose only title was a file's name** (3). It now has no title.
* **A paper with one DOI on page 1** (4) needs a lookup. No answer is saved, so I could not measure it.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-pdfs-cite-from-its-first-page` | Done | Its command passes, see below |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a cover verifies a field when reference and lines agree | PASS | `test_pdf_cites_from_the_first_page.py`: agreement, eight ways to disagree or to state a field once, a reference alone, an organization. Red on the old code first |
| ac2: one DOI on page 1 | PASS | Same file: a match verifies. Two DOIs, a footnote, a possible footnote, a reference list, another title and a missing surname do not. A failed lookup leaves the cite as it was |
| ac3: no creation date, folder's month, file's name | PASS | Same file, 15 date cases, and `test_page_metadata_readers.py`. Red on the old code first |
| ac4: nothing verified and wrong, nothing lost, counts | PASS | The tables above. Of the 43 cards, replayed on the old and the new code, only `ld-009` differs, in an unverified date |
| ac5: requests compared, changed card recorded | PASS | Compared: `pf-014` and `ld-007` are the same, `ld-009` changed, and the other 40 did not. Recorded by the operator: `SUCCESS: 1 call(s), $0.0036, 1 changed case(s): ld-009` |
| ac6: an organization's comma | PASS | `test_the_full_cite_turns_a_persons_name_round_and_no_organizations` for a web page, and the cover test for a PDF. Red on the old code first |
| Plan node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "cite or citation or pdf"` | PASS | Run with `-n 6`: exit 0, 2,176 passed and 2 expected failures that were there before, in 40 s |
| The web and the command line give one cite (condition 7) | PASS | `test_a_cut_job_cites_a_pdf_with_a_cover_sheet_as_the_cut_command_cites_it` runs both. Red on the old code first |

**Red run.** The changed test files on the branch's first commit: 37 failed, 235 passed. The 42 cases of the new file, once complete: 32 failed, 10 passed. The ten are guards that hold on both.

**Mutants.** I broke 18 rules, each in its own copy. The tests caught 12, and I added cases for the other 6, which are now caught.

**The affected set** (`scripts/affected_tests.py --run --slow`): the main part is 286 test files, 11,349 passed in 293 s, exit 0. The slow part is 9 files, 101 passed in 87 s, exit 0.

I ran it twice. The first time the main part ran no test and exited 4: I had removed `_page_lines` from `pdf_extractor.py`, and `scripts/golden_gaps.py` imports it. I put it back and ran the main part again. The slow part had already passed, before the helper was back, and I did not repeat it.

**Other checks, all clean:** `ruff format --check .`, `ruff check .`, `pyright` (0 errors), `lint-imports` (24 kept, 0 broken), `scripts/validate_specs.py`, `check_links.py`, `check_thin_handlers.py` and `check_command_blocks.py`. After the last change to the code, the cites of the 38 stored PDFs were read again and are the same.

**Replay after the recording,** offline, with `scripts/run_cite_eval.py --choose 1.1.0`: the golden cards score 0.880 and the second set 0.931, with integrity 0 on both. The golden report equals the committed one in everything but its commit id. The operator's command had rewritten that file with only a new commit id and mode, so I restored it.

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed neither.

## Files changed

* **`debate_core/retrieval`:** four new modules: the cover sheet, the first page's dates, its DOI, and the file's properties. `report_cover.py` lost its own copy of the name rules and uses `author_line`'s. `pdf_layout.py` says which lines may be footnotes; the text it gives is the same, so its version is too.
* **`debate_core/integrations/pdf_extractor.py`:** `PdfMetadataReader` reads the first page once and uses the modules above. `_page_lines` stays, for `scripts/golden_gaps.py`.
* **`debate_core/application`:** `citation_service.py` looks up the page's DOI, and `cover_and_deposit.py`, new, sets the cover against Crossref.
* **Tests** in `debate_core` and `debate_workers`, and **`docs/data/cite-accuracy.md`**.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 48 cases, in 14 new functions and two existing tables | 1, for the creation date | About 6: 1.5 for the new file, the rest for the web and command-line test |

More than 25, because each ruling names several ways a value must *not* be verified, and each is one row.

## Deviations from the spec

* **`debate_workers/tests` was changed.** The spec does not list it, and condition 7's test can only live where both composition roots are.

## Decisions and assumptions

* **A publication needs a volume or a paper's number in the reference.** Otherwise a repository's shelf, "Faculty Publications", would verify as a journal.
* **A journal's short form counts as its name** when every word matches in order, as law reviews write it.
* **A folder's date that is not the cite's is still offered to `cite.choose`,** as on a web page. A model's choice is never verified. This also keeps `pf-014`'s request the same. The day a file was made is not offered.
* **When page 1 gives a date of its own, the folder's is not used,** even with the same year.
* **A line that may be a footnote** cannot give a DOI, unless it holds nothing else. It can give a date, which is never verified.
* **"Policy Brief | June 2021" counts as a publisher's line:** a bar, behind words that all begin with capitals.
* **When the cover and Crossref disagree,** the cite shows Crossref's value, unverified.
* **A DOI in the PDF's address works as before:** it is not checked against the page's title, since the ruling is about the page's own.

## Operator follow-ups

None. The one recording, `ld-009`, was made on 2026-12-29. Its answer stays outside the repository.

## Questions for the PM

1. **May an archive's labelled cover verify?** One stored PDF has one: title, author, source and publisher, each once, under labels. I recommend no for now. One statement is one statement, and it is one PDF of 38.
2. **Should a cover's title also be set against the paper's own first page?** It would have caught the title that is six words too long. I recommend a small P3 task: when page 2 shows a title in large type that is only the beginning of the cover's, the title is shown and not verified. It takes one verified PDF field away and adds none.
3. **May the operator look up the four DOIs, once?** It is four free Crossref requests, and it would show how many more PDFs verify and whether the one cover disagrees. I recommend yes, after the merge.
4. **`ld-009`'s key says February 2024,** the month of the meeting, while the document's own "Date:" line says 5 March 2024. The cite now shows the document's day. I recommend correcting the key.

## Follow-up work

* **Two authors with the surname first, in one string,** "Quell, M. and Asher, T.", stay one unverified name in a file's properties (`01MADYMEE09G9V0XXTQES6Z6VW`). The institution after the slash is gone.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-29

**Notes:** Accepted, complete. All six criteria hold.

* **What I read:** the cover sheet, the first page's DOI and dates, the file's properties, the comparison with Crossref, and the changes in the PDF reader and the cite service. A field is verified only when the reference and another line of the cover say the same. A page's DOI counts only when it is the only one there and Crossref's title and an author's surname are the page's own. A day a file was made reaches no cite.
* **Tests:** joined with dev at f7016e6, 4,074 related tests passed, none failed, and 2 failed as expected. I planted twelve faults and all twelve were caught. I also read ten made-up first pages of my own: a chapter in an edited book, an adviser under the author, "et al.", a posting year, a book review, a suggested citation on a report, a series, a year that Crossref gives otherwise, and two more. None verified a value that its page contradicts.
* **What I did not check:** the 20 newly verified fields on the stored PDFs. Those rest on the session's own reading. The rest of the suite is left to the pull request's CI, which must be green before the merge.
* **The test in `debate_workers`**, outside the packages, is accepted: condition 7 needs both composition roots.

**Answers.** 1. No: one statement verifies nothing, and it is one PDF of 38. 2. Yes, a small P3 task: a cover's title that is longer than the paper's own title on the next page is shown and not verified. It need not hold this merge, because the cover does print those words. 3. Yes, once, after the merge: four free lookups that send only the DOIs. 4. Recommended yes, but the key is the coach's: it changes only when the coach says so, in a PM batch.
