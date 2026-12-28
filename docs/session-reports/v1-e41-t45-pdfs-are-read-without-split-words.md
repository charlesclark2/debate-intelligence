# Session report: v1-e41-t45-pdfs-are-read-without-split-words

| | |
|---|---|
| Task | `v1-e41-t45-pdfs-are-read-without-split-words` — PDFs are read without split words, by moving one library in the lock |
| Spec | [`plan_specs/v1/e41-delivery-tooling-upkeep/t45-pdfs-are-read-without-split-words.yaml`](../../plan_specs/v1/e41-delivery-tooling-upkeep/t45-pdfs-are-read-without-split-words.yaml) |
| Epic / release | `v1-e41-delivery-tooling-upkeep` / `v1.8` |
| Branch | `task/v1-e41-t45-pdfs-are-read-without-split-words` |
| Session status | PARTIAL: everything a session can do is done. The pull request's CI is the one open criterion |

## Summary

**`uv.lock` now holds pypdf 7.4.2, and nothing else in it moved.** 6.21.2 splits 416 words across 4 of the 8 saved
PDFs, by this session's count. 7.4.2 reads every one of them whole and splits none that 6.21.2 reads whole. All 8
PDFs keep the same letters and digits in the same order.

**Nothing saved is affected.** Every replayed request is the same under both versions and still finds its answer, so
no request needs the PM's ruling. The coach's passage is found in `ld-007`, `ld-009` and `pf-014`. All 204 cards
stored on this Mac keep their verdict.

Two made-up PDFs show the fault, one for each of its two causes. Their tests fail on the old lock and pass on the new one.

The task stays `InProgress` because `ac5` also asks for green CI on the whole selection, which only the pull request can show.

## What was wrong in pypdf 6.21.2

A PDF can draw one word in pieces, with small moves between them. 6.21.2 judged the gaps wrongly in two ways:

| Cause | Saved PDFs it explains | Made-up PDF |
|---|---|---|
| It left the small moves inside a piece out of that piece's width, so the next piece looked one space away | `ld-009`, `pf-014`, `pf-018` | `letters_moved_apart_pdf` |
| It read a move back to the left, as kerning makes, as a space | most of `second-set/case-11` | `letters_moved_together_pdf` |

Each cause was checked on the saved PDFs, by switching that one rule in the library and counting the spaces again.
Ignoring letter spacing (`Tc`) was the first guess. It explains none of the first three PDFs, so no test was built on it.

Each made-up PDF also holds a true gap between two words with no space character. So a reader that joined every piece would fail too.

## The saved PDFs under both versions

Read from the bytes on this Mac, read only. No page was fetched.

| PDF | Split words, 6.21.2 → 7.4.2 | Paragraphs with one, 6.21.2 | Letters and digits the same, in order | Spaces before a mark that only 6.21.2 has | Coach's passage found, 6.21.2 / 7.4.2 |
|---|---|---|---|---|---|
| `ld-007` | 0 → 0 | 0 of 193 | Yes | 18 | yes / yes |
| `ld-009` | 30 → 0 | 22 of 190 | Yes | 16 | yes / yes |
| `pf-014` | 112 → 0 | 88 of 479 | Yes | 103 | yes / yes |
| `ld-018` | 0 → 0 | 0 of 48 | Yes | 0 | |
| `pf-018` | 2 → 0 | 2 of 375 | Yes | 0 | |
| `pf-025` | 0 → 0 | 0 of 417 | Yes | 66 | |
| `second-set/case-11` | 272 → 0 | 192 of 791 | Yes | 416 | |
| `second-set/case-13` | 0 → 0 | 0 of 3,082 | Yes | 3 | |

* **Punctuation is the same too, except in `second-set/case-11`,** where 7.4.2 leaves out 9 hyphens. `v1-e41-t43` found them to be line-end
  hyphens that 6.21.2 keeps inside a word.
* **Paragraphs do not move.** Each PDF has the same number of paragraphs, and each paragraph holds the same letters.
* **`ld-018` cannot be judged.** It is a scan whose own text layer runs words together. Each version separates about 50 places the other does not.
* **7.4.2 adds a few spaces:** 24 in `pf-018`, 2 in `ld-007` and 1 in `second-set/case-13`. None is counted as splitting a word.

**How the words were counted.** Both readings hold the same letters, so each space can be placed exactly. A word counts as split when only one
version has a space between two of its letters, the joined form is a word, and at least one piece is not. The word list is the Mac's dictionary
and the words of the saved web pages. The count is therefore close and not exact:

* `v1-e41-t43` counted 431 (35, 123, 2 and 271) with its own list, in the same 4 PDFs.
* Not counted, because the joined form is not in the list: 2 places in `ld-009`, 4 in `pf-014`, 21 in `case-11` and 1 in `case-13`. Names and rare words are likely.
* Not counted, because every piece is a word by itself: 6 places in `ld-009`, 17 in `pf-014` and 3 in `case-11`.

**The passage check** puts each part of the label in the comparison form of `scripts/golden_snapshots.py` and looks for the parts in order in the
new text. It printed yes or no only. With one character of the passage changed it says no for all three. That form ignores spaces, so it shows that no letter is lost, not that the spaces are right.

## The replays, with the model off

Each replay ran once per version, on the same code, with the network refused inside the process.

| Replay | Runs | Requests | Same requests, in the same order | Not answered | Answers and scores |
|---|---|---|---|---|---|
| Dev cards, golden set 3: dev's pair, with and without the second question, `card.markup` 2.3.0 on two models, and prod's pair with `card.select_again` | 15 committed reports | 54 to 58 each | Yes | 0 | All 15 reproduce, and their details are identical |
| Cite eval, golden set, dev, `cite.choose` 1.1.0 | 1 | 24 | Yes | 0 | Identical |
| Cite eval, second set, `cite.choose` 1.1.0 | 1 | 15 | Yes | 0 | Identical |
| Cite eval, both sets, no model step | 2 | 0 | | | Identical |
| Cite request of `ld-007` and `pf-014`, request only | 2 | 1 each | Yes | 0 | Not opened |

* **`ld-009` is the only dev card from a PDF.** Its request could not change in the card replays, because they read its saved text. Whole reports were replayed, so all 27 dev cards are covered.
* **The held-out PDFs.** A cite request reads the saved PDF, so theirs could have changed. The check computed each request, compared it between versions, and saw that an answer is filed under it.
  It opened no label, score or answer. The golden cite eval itself ran on the dev split only.
* **All 8 PDFs** give the same title, author and date candidates under both versions.

## The cards stored on this Mac

| Store | Cards | From PDFs | Verified, 6.21.2 / 7.4.2 | Unverified, 6.21.2 / 7.4.2 |
|---|---|---|---|---|
| dev | 203 | 35 | 89 / 89 | 114 / 114 |
| prod | 1 | 0 | 1 / 1 | 0 / 0 |

* **Each card keeps its verdict,** its reasons and the checks it ran, card by card. Each also has the verdict the store holds for it. 112 of the unverified have an unconfirmed cite.
* **`scripts/list_cards_missing_text.py`** writes identical lists under both: 13 cards lack text or may show it wrongly, 36 could not be checked and 154 lack nothing. The lists went to the
  session's temporary folder. The coach's own list was not touched.
* The checks read copies of the databases. The originals have the same SHA-256 before and after.
* All 35 cards from PDFs were cut with pypdf 7.4.0 to 7.4.2, so none of them carries 6.21.2's split words.

## What this does not fix at once

**A PDF read in the last seven days is still answered from its stored text.** A page stored with split words can keep them for up to seven days after
the web's worker is deployed. A card cut from it in that time can print them.

**Recommendation: leave `is_outdated` and the layout rules' version as they are.** The pages renew themselves within a week, and the Mac's cards show no
6.21.2 text. Making old text outdated would read every stored PDF again, to save a few days once.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `pdfs-read-without-split-words` | Done | Its command, `test_pdf_extractor.py`, passes: 20 passed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: only pypdf's entry changes, to 7.4.2; `uv lock --check` passes; the worker's export names 7.4.2 | PASS | `uv lock --upgrade-package pypdf==7.4.2` → "Updated pypdf v6.21.2 -> v7.4.2". Old and new lock compared entry by entry: one entry differs. `uv lock --check` → exit 0. The `uv export` of `scripts/tub_cut_deploy.sh`, with the same options → `pypdf==7.4.2` with both hashes |
| ac2: a made-up PDF that 6.21.2 reads with a split word is read whole, by a test shown failing on the old lock | PASS | `test_a_word_drawn_in_pieces_is_read_whole`, two cases. Old lock → 2 failed, 18 passed, each with "The econ omy grew last year.". New lock → 20 passed |
| ac3: split words and letters for each saved PDF, and the coach's passage in three | PASS | [The saved PDFs under both versions](#the-saved-pdfs-under-both-versions) |
| ac4: the replays give the answers they gave, or each changed request is named; nothing remade or recorded | PASS | [The replays](#the-replays-with-the-model-off): no request changed. Nothing was recorded, and no golden text was made again |
| ac5, first half: every stored card keeps its verdict | PASS | [The cards stored on this Mac](#the-cards-stored-on-this-mac): 204 of 204 |
| ac5, second half: the pull request's CI is green on the whole selection | NOT RUN | There is no pull request yet. It must be green before the merge |
| Node: `uv run pytest packages/debate_core/tests/integrations/test_pdf_extractor.py` | PASS | 20 passed |

## Checks run

| Check | Result |
|---|---|
| PDF, web page, page metadata and passage-check extractor tests, and all of `tests/retrieval` | 1,237 passed |
| All of `tests/evals` | 1,586 passed, in three parts. A first run in one part was stopped at its 115-second limit at about 95%, with no failure, while another session was using the machine |
| Card eval, eval comparison and missing-text script tests, fixture hygiene, import contracts, article service, cites, card service end to end, installation | 297 passed |
| `scripts/affected_tests.py` | The whole selection, because of `uv.lock`. Not run here: left to CI, `tests/smoke`, `bucket_mode` and the slow tests included |
| `ruff format --check .`, `ruff check .`, `lint-imports` | Clean; 24 contracts kept |
| `pyright packages/debate_core tests/fixtures/extraction` | 0 errors |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py` | Exit 0 |

## Files changed

* `uv.lock`: pypdf's entry, 6.21.2 to 7.4.2.
* `tests/fixtures/extraction/build_pdf_fixtures.py`: the two made-up PDFs, and a way to draw text with moves inside it. The committed PDFs are unchanged byte for byte.
* `packages/debate_core/tests/integrations/test_pdf_extractor.py`: one test with two cases.
* `docs/data/golden-set-versions.md`: the golden set's three PDFs were read with 6.21.2, as their snapshot records say.

The comparison's scripts stay outside the repository, in the session's temporary folder. The article text and card copies they made there were deleted.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 1 test, 2 cases | 0 | under 0.1 |

## Deviations from the spec

None.

## Decisions and assumptions

* **The held-out PDFs' cite requests were compared by key.** The PM asked for both sets of the cite eval, and also for no score or answer of a held-out card. This meets both.
* **The network was used twice, for packages only:** `uv lock` asked PyPI for its index, and `uv sync` took the pypdf 7.4.2 wheel, whose hash is in the lock. Nothing was installed outside this worktree and the temporary folder.

## Operator follow-ups

* **No deploy is needed only for this.** The web's cut worker takes the new version at its next deploy, which is already planned after `v1-e42-t23`. This must be on dev before that deploy.
* `v1-e41-t43` merges only after this is on dev.

## Questions for the PM

1. **May this merge with `--partial` once CI is green?** Recommendation: yes. Green CI is the only open criterion, and no session can show it before the pull request exists.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at 9cb3b2c. Only pypdf's entry in `uv.lock` moves, to 7.4.2.

**The question, ruled: no `--partial`.** Green CI is a condition of every merge here, so it can't be what keeps a task open after its merge. The Goal is set to Succeeded in the commit that carries this review, by the PM's ruling. `ac5`'s second half is therefore NOT RUN in the table above and is met only by the merge itself: **this must not merge until every check on the pull request is green, on the whole selection.** If a check fails because of the new version, the Goal goes back to InProgress.

Checked by the PM, joined with dev on 2026-12-27: `uv lock --check` passes and the lock differs from dev's in that one entry. The new test fails on 6.21.2 with "econ omy" in both cases and passes on 7.4.2. Of the integration, retrieval, eval, spec, document and installer tests, 8,707 pass. One fails, `test_a_stored_blob_is_read_only`, which tests a file permission and not PDFs. It fails on dev in the PM's container too, so it is not from this change. The readings of the saved PDFs, the replays and the stored cards are the session's and were not repeated.

Agreed: `is_outdated` and the layout rules' version stay as they are, and no deploy is needed only for this. It must be on dev before the deploy that follows `v1-e42-t23`, and `v1-e41-t43` merges after it.
