# Session report: v1-e42-t42-the-copy-box-stands-above-the-card

| | |
|---|---|
| Task | `v1-e42-t42-the-copy-box-stands-above-the-card` — The copy and download box stands above the tag, the cite and the card |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t42-the-copy-box-stands-above-the-card.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t42-the-copy-box-stands-above-the-card.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t42-the-copy-box-stands-above-the-card` |
| Session status | PARTIAL: built, tested and approved by the coach; the PM closes ac5 <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

On a card's page the box with Copy card now comes before the tag, and the tag, the cite and the card's text follow
it together. On a card cut on the site, the sentence on the AI model and every warning come before the box, and
"The article it came from" is under the card. It is under the card on the coach's page for a debater's cut too. No
word on a page changed, and no route, audit record or policy rule.

**The coach approved the changes on 2027-01-01**, in this session, after being given the pictures: "I as the coach
approve all of those changes." The message doesn't say that the pictures were opened, so ac5 and the Goal are left for
the PM to close, as the kickoff asked. The pictures are on the operator's Mac. Open `~/.debate-intelligence/t42-copy-box/index.html`: 21 kinds of page, before and after, at a
Chromebook's and a phone's width.

There is one question for the PM, under [Question for the PM](#question-for-the-pm): the link to the article is now
below the form that finishes a cite.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `copy-box-above-the-card` | Done; the coach has approved the changes | The three templates, one style rule and their tests |

### What stands on each page, from top to bottom

Parts in *italics* are there only when they apply. "Back" is the link at the top, which did not move.

**A card found by search** (`card.html`)

| | Before | Now |
|---|---|---|
| 1 | Back | Back |
| 2 | The label, "Disclosed evidence, not platform-verified" | **The box** |
| 3 | Tag | The label |
| 4 | Cite | Tag |
| 5 | *Earlier season* | Cite |
| 6 | *Who disclosed it* | *Earlier season* |
| 7 | *The link to openCaselist or OpenEv* | *Who disclosed it* |
| 8 | In how many files | *The link to openCaselist or OpenEv* |
| 9 | **The box** | In how many files |
| 10 | The text | The text |
| 11 | Where it was disclosed | Where it was disclosed |

| Kind of page | What differs |
|---|---|
| Short | The text is the whole card |
| Long | The text is Read aloud, its line on the card's length, the read-aloud words, then Show the whole card |
| Download off | The box has Copy card and the line that download is off |
| Earlier season | It has the season's line |

**A card cut on the site** (`cut_job.html`)

| | Before | Now |
|---|---|---|
| 1 | Back | Back |
| 2 | The sentence on the AI model | The sentence on the AI model |
| 3 | Tag | *Only an abstract* |
| 4 | Cite | *Missing text, with its link to the article* |
| 5 | *Check the credentials*, or *none were found* | *Joins two distant parts* |
| 6 | The article it came from | *Every word is underlined* |
| 7 | *Only an abstract* | *A long card* |
| 8 | *Missing text, with its link to the article* | **The box**, or *Finish the cite*, or neither |
| 9 | *Joins two distant parts* | *Change what you added* |
| 10 | *Every word is underlined* | Tag |
| 11 | *A long card* | Cite |
| 12 | **The box**, or *Finish the cite*, or neither | *Check the credentials*, or *none were found* |
| 13 | *Change what you added* | The text |
| 14 | The text | The article it came from |
| 15 | What you asked for, and Remove from my list | What you asked for, and Remove from my list |

| Kind of page | What it has of the parts that vary |
|---|---|
| Plain | The box and no warning |
| Each warning | That warning and the box |
| The two lines about the cite | The line right under the cite, and the box |
| A cite to finish | The warnings that apply, then the form in the box's place. No Copy card and no Download |
| A cite already changed | The warnings that apply, the box, then Change what you added |
| A joined card, a student's | The joined warning, and neither box nor form |
| A joined card, the coach's own | The joined warning and the box |

**The coach's page for a debater's cut** (`coach_cut.html`): the facts on the cut and the form that stops cutting are
as they were. The card under them was tag, cite, the article it came from, the text. It is now tag, cite, the text,
the article it came from.

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: a card found by search, short and long, download on and off | PASS | `test_the_card_page_has_its_box_first_…` in `test_search_pages.py`, 8 cases. All 8 failed on the old template, each with `'card-label' != 'card-actions'` at the first part. The test lists every part of the card, so one between the tag and the text would show |
| ac2: a card cut on the site; every warning before the box; no box on a card that can't be saved | PASS | `test_a_cut_page_has_every_warning_then_the_box_…` in `test_cut_page.py`, 6 cases. All 6 failed on the old template, each at the part after the sentence on the AI model |
| ac3: the keyboard, the accessibility checks and the sizes | PASS | The three browser files, 59 tests at 1366x768, 1280x800 and 390x844 → `59 passed`. By Tab from Back, a cut's page now reaches the warning's link, then Copy card. On the old page Tab reached the article's link first, and the test failed there |
| ac4: the copy and the Word file | PASS | `test_copy_card.py`, `test_card_download.py` and the copy and file tests of `test_cut_page.py` and `test_cut_page_with_a_gap_in_its_cite.py` pass. No assertion about the copy or the file was edited, and no code that writes either changed |
| ac5: the coach has seen the pictures | NOT RUN | The coach approved the changes on 2027-01-01, after being given the pictures. The PM confirms that they were seen, and closes it |
| The box above the card checks pass | PASS | `uv run pytest packages/debate_api/tests -k "search_pages or cut_page or coach_cut"` → `325 passed in 70.63s` |

Checks: `ruff check`, `ruff format --check`, `pyright` on the whole project (0 errors), `lint-imports` (24 kept, 0 broken) and
`scripts/validate_specs.py` pass. A count of the three templates' words and tags, old against new, differs only in the
box's two new attributes.

The affected set: `scripts/affected_tests.py --run --slow` under the 600-second limit chose 107 of 1,038 test files.

- Its first part finished: `4418 passed in 404.85s`.
- The limit stopped its slow part with 106 of 108 tests done and none failed. The machine was busy with other work.
- All 108 passed when I ran their six browser files by name: 59 in the three files I changed, and 49 in
  the other three.

Left to the pull request's CI: 2 test files, 4 tests, in `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I
changed nothing in either.

## Files changed

| Where | Why |
|---|---|
| `templates/card.html`, `cut_job.html`, `coach_cut.html` | The parts moved. The box is also marked as a group named by the card's tag |
| `static/app.css` | The card's text used to get its space from the box above it. A rule now gives it that space itself |
| `search_pages.py` | One docstring that lists the page's order |
| `tests/page_parts.py` | New: lists every part of a card on its page, in order |
| The tests of the three pages, and three browser files | The new order, and the checks that relied on the old one |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 2 tests, 14 cases. The coach's page and the keyboard are checked inside tests that were there | No whole test. Two checks that the lines about the cite come before the box went, as they no longer do, and the new table holds their place | 0.7 |

Three planted breaks, each caught: the long-card warning put after the box, the label put above the box, and the
space above the card's text taken away.

## Deviations from the spec

None in what was built. Two facts differ from what the kickoff says:

- **The marks around the card's body in `card.html`.** The kickoff says that the function uses them. Nothing in the
  function reads them. Only the tests do, to weigh the page without its card. They still hold the same text.
- **Made-up cards.** The pictures use cards, schools and a cite made for them, not the tests' own. The page's header is
  the site's own, with the team's logo.

## Decisions and assumptions

**Where the parts that the spec doesn't name went.** Each is beside what it is about.

- *Earlier season*, the link to openCaselist or OpenEv, and the count of files stay under the cite. They are lines on
  who disclosed the card. The link is the one thing to select between the tag and the text.
- The two lines on the author's credentials stay right under the cite.
- *Only an abstract*, *missing text*, *joined*, *every word* and *long card* keep their order, before the box.
- The line that download is off stays in the box.

**Where the form that finishes a cite went: after every warning, where the box will be.** By keyboard and screen
reader, a student hears that the cite is not finished, then every warning, then the form.

- A warning can mean that the card should be cut again. They hear that before they fill in a form for it.
- The warning about missing text has a link to the article, so there Tab reaches the article before the fields.
- After Save the cite, Copy card is in the same place.
- Putting it under the cite would have put fields between the tag and the text, which ac2 rules out.

Its heading, Finish the cite, now comes before the page's h1. The accessibility checks pass.

**What a screen reader hears at the box.** The tag now comes after the box, so Tab would reach Copy card before a word
about which card it copies. The box is marked as a group named by the tag. A screen reader says the tag, then "Copy
card", then "Keeps its formatting". This adds no heading and no word to the page. It was checked in Chromium's
accessibility tree, and not with a real screen reader.

**What relied on the old order.**

- One style did: the text had no space of its own above it, and would have touched the line over it.
- No script did. Each one finds the buttons and their messages by name.
- Three browser checks did, and were rewritten.

## Operator follow-ups

The coach has approved the changes. The pictures, on the Mac where they were made:

```
open ~/.debate-intelligence/t42-copy-box/index.html
```

The script that made them is beside them, as `test_t42_pictures.py`. It is not in the repository.

After the merge, the change reaches debaters with the tub's next deploy.

### Question for the PM

**Should the form that finishes a cite have a link to the article?** It tells the student to open the article and find
the missing parts there. The article's link used to be just above the form. It is now under the card, below the form,
as the spec asks. Only a card with the missing-text warning also has a link above the form.

- **Leave it.** The link is still on the page, and the guide's "Open the article from the card's page" is still true.
  On a phone the student scrolls past the form and the card to reach it.
- **Add a link to the form, in a task of its own.** It adds words to the page, which this task may not do.

I recommend adding the link, in a small follow-up, and not holding this merge for it. The pictures *A cite to finish*
show the page as it is, so the coach can say whether it matters.

## Follow-up work

The link to the article in the form that finishes a cite, if the PM agrees with the recommendation above (E42).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, complete. On a card's page the box with Copy card now stands above the tag, and the tag, the cite and the text follow it with no button between them, as the coach asked. Read at 9acb808 and joined with today's dev.

- **Read:** the three templates, the style rule and the new tests. On a cut's page the sentence on the AI model and the warnings about the card come before the box. The two lines about the cite's credentials come right under the cite, after the box, as the spec asks. A card that can't be saved still has neither box nor Download. No word on a page changed, and nothing that writes the copy or the Word file did.
- **Run by the PM:** every test of `debate_api`, the docs and the specs (2,772 passed), and the three browser files (56 of 59; the other three stop at the same place on dev in the PM's container, and passed on the session's Mac). Seven planted faults were all caught: a warning after the box, the box under the cite, the article above the text on both pages, the box on a student's joined card, the box's name taken away, and a line about the credentials dropped. CI covers the rest.
- **ac5 is closed.** The coach confirmed on 2027-01-01 that they looked at the pictures, before and after, and approved them. A commit by the PM sets ac5 to PASS and the Goal to Succeeded.
- **The form that finishes a cite** comes after every warning, where the box will be: accepted. A student hears a warning that may mean cutting again before filling anything in.
- **The box as a group named by the tag:** accepted. It adds no word to the page.
- **The link to the article in that form:** yes, as a small follow-up in E42. The form tells the student to open the article, and its link is now below the card. The coach approves the words first.
- **When debaters see it:** with the site's next deploy. It needs no plan and no apply.
