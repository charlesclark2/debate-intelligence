# Session report: v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author

| | |
|---|---|
| Task | `v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` — A name from a menu, a list or a credit elsewhere on the page is never the cite's verified author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t71-a-name-from-elsewhere-on-the-page-is-not-its-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t71-a-name-from-elsewhere-on-the-page-is-not-its-author` |
| Session status | PROPOSAL, waiting for the PM's ruling. No code written. |

## Summary

**The cause in the spec is right, but the fault is wider than it says.** On all five pages the name comes from a menu, in a `nav`. The model
step is also shown excerpts of that menu, so taking the names off the candidate list is not enough. `rel="author"` links and `itemprop`
authors are read from the whole page too. One more stored page, `01MA7H2VMHB9EPAQNVMQC5ZYCP`, has a VERIFIED card with seven authors, and
six of them belong to other articles.

**Part 1 can merge alone, and I recommend that.** On the 165 stored dev articles it removes five wrong authors, corrects one list, and takes
the verified mark from two right authors. No author of the 43 cards changes before the model step. Three of the 43 need a new model answer,
for about $0.02.

**Part 2 should follow at once.** Part 1 alone leaves the five pages with no author. Their own "how to cite" line gives the right ones.

**Part 3 can wait.** It touches three stored pages.

No code, model call or live request was made. The numbers come from a trial version of the rules, kept outside the repository and run on the
stored pages. The built code has to give the same counts.

## Proposal

### 1. Where a name counts

One rule for all three: an element with a byline class, a `rel="author"` link and an `itemprop="author"`. Today each is read from anywhere on
the page.

**The article's own place** is found from its title: the heading that reads as the page's title, or else the line that does. A name counts as
the verified author when it stands in one of two places:

* under the title, within 20 lines, before the text starts (at most one line of more than 150 characters between), with no link to another
  article between;
* just above the title, with no long line and no link to another article between.

`v1-e09-t59` uses 14 lines. One right byline stands 16 lines under its title, after the share buttons, so I use 20. Share buttons, and links
that only hold the author's name, do not count as links to another article.

| Where the name stands | What happens |
|---|---|
| `nav`, `footer`, the page's head, or an element marked as a menu | Dropped |
| Comments, related or recommended articles, promotion boxes | Dropped |
| A `div` with no useful name, or a list | Dropped when its own entry or box links to another article: a linked heading, or a link of four or more words |
| Inside a link that holds more than the name | Dropped |
| The author's name is itself a link to the author's page | Counts. The link holds only the name |
| A sidebar that labels the name ("Author", "By") | Kept, unverified. Verified when each name also stands alone on a line under the title |
| A sidebar without such a label | Dropped |
| Elsewhere in the article's own column, such as the end | Kept, unverified, if every name reads as a person's |

"Dropped" means not the author, not a candidate and not an excerpt for the model. The same rule applies to a date read beside a byline. No
stored source takes its date from another article today, so that changes nothing now.

### 2. A real byline outside that place

| Page | Today | After part 1 |
|---|---|---|
| `01MA7G9D7FHJ493NB1X17GE8MZ`, `01MADXJQ67YT1J6VVJFQ0B5E0Y`, `01MADYYKDVDDH9M0W1Q106S8W9` | Right, verified, from a sidebar | No change. The names are repeated under the title |
| `01MAGW793MX7RBEWJBP10JXPC9` (also second-set `case-08`) | Right, verified, above the title | No change |
| `01MA7RM9E47D2BY1N58CWCX85S` | Right, verified, only in a labelled sidebar | Same author, **unverified** |
| `01MAGZ8QKBXFQKRVKZBXQYQXKD` | One of the page's two authors, verified, read from a "related" box | **No author from the page.** `cite.choose` still sees the lines under the title, which name both, and may give them unverified. The stored card already has both, unverified |

### 3. What `cite.choose` is shown

It gets the menu names in two ways: as candidates, and as short excerpts of the page. Both follow the rule above. After it, the
requests for the five pages hold none of the menu's names. The prompt stays at 1.1.0.

| | Requests that change |
|---|---|
| The 43 cards | **3**: `ld-006`, `policy-005`, `case-02` |
| The stored dev articles | 18 of 165. These have no recordings, so nothing to record |

**To record: 3 calls, about $0.02 at the dearest price seen ($0.008 a call), with a cap of $0.10.** The operator records in `fill` mode, which
replays the other 40.

The model also sees short passages around a candidate's surname, cut from the whole page. Limiting those to the article's column would change
27 of the 43 requests, and the five pages do not need it. I recommend leaving it.

### 4. The page's own "how to cite" line

**Headings trusted**, alone on a line in the article's column: "How to cite", "How to cite this ...", "Cite this ..." (page, article, entry,
paper, report, chapter), and "Suggested", "Recommended" or "Preferred citation". Not a bare "Citation" or "Cite as".

**The line** is the first of the next three that holds this page's own title, whole. This is the check that it cites this page.

**The authors** are what stands before that title, without the year. A book's editors stand after the title, so they are never read. The line is
refused when the part before the title says "In", "ed.", "eds.", "edited by" or "et al.". Names may be "Surname, I." or full names, and are
printed as the page gives them.

**A reference list never counts:** it has neither the heading nor this page's title.

**May it verify an author? I recommend yes,** because it is the page's own statement about itself. It is used only when Crossref, the metadata
and the byline name nobody. If they name someone else, today's result stands. No stored page has that conflict.

| Stored pages with a trusted heading and their own title | Result |
|---|---|
| The five pages | The right authors, verified |
| `01MADXS88JMD77JNF8SHPN6QJD` | No author from the page today. The right one, verified |
| `01MA376Z0DHEJX0C2043Y35HAJ`, `01MA6JHM699E0AZN2ZZWJM2H2H`, `01MAGZ2YQ191GGZTZXPCXFG3A2` | Same people as today. No change |
| `01MA7QJG5X6845KG2Z9P3GYZKR` | "et al.", so refused. No change |

On the other pages with such words, a list of links, an access note or an arXiv number follows, and nothing is read. None of the 43 cards
changes. The year and the book stay with `v1-e09-t72`.

### 5. An interview

**A page counts as an interview** when at least two people's names each open three or more paragraphs as a label ("Name:"). The speaker of a
paragraph is the nearest label at or above it. "Ms. Surname:" is matched to the full name the page gives.

The cite is resolved after the passage is chosen and marked, so the code knows which words are read aloud: the highlighted ones, or the
underlined ones when nothing is highlighted.

| Case | Author on the cite | Note on the card |
|---|---|---|
| One person speaks every word read aloud | That person, unverified | "This is an interview. The page's label says these are NAME's words. Check it." |
| Two people's words are read aloud | Both, in the order they speak, unverified | "This passage has two speakers, NAME and NAME. Check whose words you read." |
| It cannot tell | The page's own authors, unverified | "This is an interview, and the speaker could not be told. Check who is speaking." |

An interview's author is never verified.

| Stored interview | Today | After part 3 |
|---|---|---|
| `01MADYV8DK3P0QYXFY4ZS6F8YG` | No author | The one speaker. Right |
| `01MATA4E12WV76HNK1TGFE970J` | Host and producer, unverified | Guest and host. Right: a third of the highlighted words are the host's |
| `01MADZ23YMVG3Q7PQZNSFVEWE0` | Both people in the exchange, **verified** | The one who gives the answer, **unverified**. Right |

None of the 43 cards is an interview.

### 6. The counts

All 165 stored dev articles (166 snapshots) and the 43 cards. The dev counts are before the model step, so they are also what the web gets.

| | Part 1 | Part 2, after part 1 | Part 3 |
|---|---|---|---|
| Wrong author removed | 5 | 0 | 0 |
| Author gained | 0 | 6 | 1 |
| Author corrected | 1 | 0 | 2 |
| Right author no longer taken from the page | 1 | 0 | 0 |
| Right author kept, no longer verified | 1 | 0 | 0 |
| Dev articles with a verified author (110 today) | 103 | 109 | 108 |
| Changed among the 43 cards, before the model step | 0 | 0 | 0 |

**Part 1, every source whose author changes:**

| Article | Change | Right? |
|---|---|---|
| `01MATA0F1SCXX4PN14WVVH0PMN` | Wrong verified author removed | Yes |
| `01MATA196RCAMEFNYYSSSWZCWN` | Wrong verified author removed | Yes |
| `01MATA23KH39ZW3QQHJHQSHWCF` | Wrong verified author removed | Yes |
| `01MATA3338QC02FWY7WV5WQCQY` | Wrong verified author removed | Yes |
| `01MATAHWGYKYQ6VHEV844T2BPZ` | Wrong verified author removed | Yes |
| `01MA7H2VMHB9EPAQNVMQC5ZYCP` | Seven authors become the one right one, verified | Yes |
| `01MAGZ8QKBXFQKRVKZBXQYQXKD` | One of two right authors, verified, becomes none before the model step | A loss, with the reason in section 2 |
| `01MA7RM9E47D2BY1N58CWCX85S` | Right author, no longer verified | A loss of the mark, with the reason in section 2 |

Of the 43 cards, 40 replay to exactly the same cite. The other three keep their author before the model step, and need the recording before
their final cite can be stated. Parts 2 and 3 were counted by their own rules and not replayed through the model step.

### 7. The order

**Part 1 merges alone.** It needs only the three recordings. Part 2 needs none and changes none of the 43 requests, so it can follow within a
day. Part 3 changes when the cite learns about the passage, and can come after `v1-e09-t64` and `v1-e09-t72`. Neither part 2 nor part 3 holds
web cutting. Until part 2 lands, the five pages give no card on the web, which is better than a wrong author.

### 8. What the web shows

**Today:** a student gets only VERIFIED cards. When the author is unverified or missing, the worker drops the card.

* From a sentence, it tries the next article, up to three.
* From a link, the student reads "No card was cut" and "No passage held up when it was checked against its article. Try another." That is not
  true here: the passage held up, and only the author could not be confirmed.

**After `v1-e42-t11`:** the same. It takes the "unverified" marks out of the Word file and names unconfirmed fields on the finished card's page,
and only VERIFIED cards reach that page.

So today a student can be given a card with a wrong verified author. After part 1 they get no card from such a page. The worker has no model
step for cites, so nothing fills the gap there except part 2.

## Questions for the PM

| | Question | Recommendation |
|---|---|---|
| 1 | Is the rule in section 1 right, with 20 lines under the title? | Yes. At 14, one right author loses the verified mark |
| 2 | Do you accept the two losses in section 2? | Yes. One was right by chance, from a related article's box. The other stands only in a sidebar |
| 3 | A labelled sidebar name that is not repeated under the title: unverified, or verified? | Unverified. The spec forbids a verified author from a sidebar |
| 4 | Leave the passages around a surname as they are? | Yes. Changing them costs 27 recordings and fixes no stored page |
| 5 | May the page's own "how to cite" line verify an author? | Yes, when nothing else on the page or in Crossref names one |
| 6 | Is an interview's speaker never verified, even when the label is clear? | Yes for now. It costs `01MADZ23YMVG3Q7PQZNSFVEWE0` its verified mark, and an interview then gives no card on the web |
| 7 | When two speakers are both read aloud, name both? | Yes, with the note |
| 8 | How do the three parts ship? | Part 1 as this task. File parts 2 and 3 as tasks of their own, part 2 next and part 3 after `v1-e09-t72`. The other way is to merge this task `--partial` twice |
| 9 | Should the web say that only the author could not be confirmed? | Yes, as an E42 task. It is not needed before the first grant |

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-name-from-elsewhere-on-the-page-is-no` | Not started | Waits for the PM's ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1 | NOT RUN | The rules and counts are above. The ruling is the PM's |
| ac2 | NOT RUN | No code before the ruling |
| ac3 | NOT RUN | No code before the ruling |
| ac4 | NOT RUN | No code before the ruling |
| ac5 | NOT RUN | No code before the ruling. It also needs the operator's recording |
| Node: names from elsewhere checks pass | NOT RUN | No code before the ruling |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

None in code. The spec needs these corrections:

1. **"Six pages" are five.** The sixth card is a second cut of `01MATA3338QC02FWY7WV5WQCQY`.
2. **The model step is given the menu as excerpts, not only as candidates.** The sixth card's six names came from the excerpts.
3. **`rel="author"` and `itemprop` have the same fault,** as `01MA7H2VMHB9EPAQNVMQC5ZYCP` shows. So one VERIFIED card from before the coach's
   run also names people who did not write the page.
4. **"Never offered from a sidebar" would lose right authors.** Three stored pages state theirs in one. Section 1 keeps them, by the lines under
   the title.

## Decisions and assumptions

* The goal stays InProgress.
* The five pages are named by article id only, and no person is named in this report.
* The dev store was only read. The trial rules are not in the repository.

## Operator follow-ups

None before the ruling. After part 1 is built: the recording in section 3.

## Follow-up work

* The web's message when only the cite could not be confirmed (question 9), for E42.
* The five VERIFIED cards and the one from `01MA7H2VMHB9EPAQNVMQC5ZYCP` keep their wrong authors in the dev store until they are cut again.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
