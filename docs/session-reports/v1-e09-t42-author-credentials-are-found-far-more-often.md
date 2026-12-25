# Session report: v1-e09-t42-author-credentials-are-found-far-more-often

| | |
|---|---|
| Task | `v1-e09-t42-author-credentials-are-found-far-more-often` — Author credentials are found far more often, each from a page that states them |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t42-author-credentials-are-found-far-more-often.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t42-author-credentials-are-found-far-more-often.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t42-author-credentials-are-found-far-more-often` |
| Session status | PARTIAL: a proposal, waiting for the PM's ruling |

## Summary

**This is a proposal. No code is written, and nothing was asked live of a site or a model.**

Most missing credentials are in the article already. Across the 30 golden cards and the 13 of the second set, 25
cards have missing, wrong or incomplete credentials. **The article states them on 14 of the 25.** The model step
never saw them: it is shown the first place an author's name appears, which is usually the byline, and the bio is
further down or in the page's hidden data (JSON-LD). Whenever it was shown all the gold's words, it got full marks:
14 cards of 14.

* **First, show the model the author's bio.** It fixes the most cards, needs no request, and adds about $0.0002 a card.
* **Second, when the article states nothing, follow its own links:** to the author's page, and from a paper's abstract
  page to the paper. The operator saved those pages on 2026-12-25 ([what they state](#what-the-saved-pages-state)). They
  fix 3 more cards, not the 5 hoped for, because some author pages are only a list of posts.
* **That leaves 8 of the 25.** The coach wants a second attempt whenever the page states nothing. For these 8, only a search
  for the author's name could go further, and the spec forbids one. How far to go is question 1.
* **Some credentials written today are wrong.** On 2 of the 25 cards with model-written credentials, the role is someone
  else's. On 9 more the model supplied a role, such as "researcher", that the text it cited does not state. The check has
  to be tightened in the same change.

Expected on the golden cards: quals from 0.365 to about 0.77, of which 0.04 is ld-015 and depends on the gold (question 7).

## Where the missing credentials are stated

Method: scratch scripts, with the network blocked, read the stored bytes of each page, the regions each recorded
call was shown, and the gold. The author's name and the gold's words were searched for in the whole page, and each
hit was read by hand. The starting point is `v1-e09-t41`'s arm with the model step.

| Where it is stated | No credentials today | Wrong or incomplete today | Cards |
|---|---|---|---|
| **Elsewhere in the article** | ld-017, pf-001, pf-014, pf-022, pf-035, policy-002, policy-014, policy-015; case 01 | pf-011, pf-033, policy-006; cases 02, 12 | **14** |
| **Perhaps on the author page the article links to** ([2 do](#what-the-saved-pages-state)) | ld-015, policy-003; case 10 | pf-026, pf-027 | **5** |
| **In the paper's full text**, linked from the abstract page that was cut | case 09 | | **1** |
| **Nowhere the tool can read** | ld-007; cases 03, 07 | policy-011; case 04 | **5** |
| **All** | **16** | **9** | **25** |

* **Not counted:** the 14 cards that score in full, and the 4 whose gold expects no credentials (ld-009, ld-011, pf-008,
  pf-010).
* **Abstract pages and index records fix none.** arXiv's abstract pages state no employer. Crossref, which `cut` already
  asks, has no affiliation for the second set's two DOIs, and has one for 3 of the 16 works in the Mac's cache. The golden
  cards' only DOI, pf-027's, is not in that cache.
* **Case 04** states the institution, which the cite has. The gold's "professor" is not on the page.
* **pf-027** already has a true credential from the article. The gold wants more exact * **pf-027** already has a true credential from the article. The gold wants more exact roles, which its author page does not
  give. Under the rule proposed below that page would not be read.
* **Case 07 and ld-007** are papers that name their authors and no employer.

**Why the 14 were missed:**

| Cause | Cards |
|---|---|
| The right author was known, but the bio was not shown | pf-001, pf-011, pf-022, policy-006, policy-014, policy-015; cases 01, 02, 12 |
| The cite had no author, or the wrong one, so no bio was looked for | ld-017, pf-014, pf-033, pf-035, policy-002 |

### What the saved pages state

The operator saved all 7 on 2026-12-25. I read them offline.

| Card | Page | States a credential? |
|---|---|---|
| ld-015 | Author page | **Yes:** a current role, "Reporter, Political Capital", and that the author was a "breaking news writer" before. The gold wants "writer" (question 7). |
| Case 10 | Two author pages | **Yes, both:** each states a current role and the employer. |
| Case 09 | The paper's full text | **Yes:** an affiliation for each author, the gold's institution among them. |
| policy-003 | Author page | No. A list of posts. |
| pf-026 | Author page | No. A list of posts. The gold's role is one the author held later, somewhere else. |
| pf-027 | Author page | A current role and past ones, in German; none is the gold's. |

**Still unfixed, 8 of the 25:** policy-003, pf-026, ld-007, policy-011 and cases 03 and 07 would have no credentials.
pf-027 and case 04 would keep a true one that is less than the gold asks for.

### The same question on the coach's other cuts

The two sets are small, and the second was picked for its faults. So I also read the other 108 sources behind cards in the
Mac's dev store, cut 2026-12-15 to 2026-12-23. These are my own readings, with no gold, and only counts are given. The
cites are as stored, so they predate `v1-e09-t41`, and the earliest predate the model step.

| Sources with no credentials: 60 of 108 | Count |
|---|---|
| The article states them | **29** |
| The article links an author page and states none | 3 |
| A landing page for a paper or thesis that states none | 7 |
| A person is named and nothing states a credential | 7 |
| No person to credit: an organization, a wire service, no byline, a book | 14 |

The order is the same: the article first, by a wide margin. Of the 46 with a person to credit, 29 are fixable from the
article alone.

## Credentials that are wrong today

| Model-written credentials | The two sets (25) | The dev store (43) |
|---|---|---|
| Someone else's role or institution | 2 (policy-011, case 12) | 2 |
| A role the source does not state of the author, such as "researcher", "writer" or "author at" | 9 | 17 |

Today's check covers only words with a capital letter or a digit. So "researcher" passes, and so does another person's
role when it stands near the byline. On policy-011 the cite gives the reporter the title of an economist the article quotes.

## Sources, ranked

| Rank | Source | Cards it can fix, of 25 | Added cost a card | Requests | Recommend |
|---|---|---|---|---|---|
| 1 | **The author's bio in the article** | **14** (13 hold the gold's words; ld-017 says "staff reporter" where the gold says "staff writer") | about $0.0002 | 0 | Yes |
| 2 | **The linked author page**, when the article states none | **2** (ld-015, case 10) | about $0.0012, on those cards only | up to 3 | Yes |
| 3 | **The paper's full text**, linked from its abstract page, when that page states none | **1** (case 09), and 7 of the dev store's sources are such pages | about $0.0005, on those cards only | 1 | Yes |
| 4 | More index records | 0 | 0 | 1 | No |
| 5 | A search for the author's name | at most the 8 left; not measured | not measured | not measured | Not in this task |

**Total cost.** The model step costs about $0.0046 a card today, repairs included. With these sources it would be about
$0.005 on most cards, $0.006 when a linked page is read, and at most about $0.01 if the answer also needs its one repair.

## What I would build

**1. The author's notes, cut by code from the article** and shown to the model as new regions:
* the page's JSON-LD entry for that author, matched by name: job title, employer, affiliation, description;
* the passage where the author's name is followed by "is", "covers", "teaches" and so on, wherever it stands;
* the "About the author" section, in pages and PDFs;
* the lines just under the title, which also give the author where the cite has none or the wrong one.

A scratch version reached the gold's words on 13 of the 14 cards and added about 430 characters a call on average.

**2. The second attempt: the linked author page,** read only when the article states nothing for an author:
* **Which link:** its text, or its JSON-LD entry, is the author's own name, and it is on the article's own site. A link
  marked "author" is not enough: some pages mark other writers that way.
* **Which words:** the page must state the author's full name, and only that person's bio is shown to the model.
* **Limits:** at most 3 pages and 15 seconds a cut, with no retries, through `cut`'s fetcher and its robots and address rules.
* **Kept once** beside the arXiv abstract pages. Any failure leaves the cut working, without that credential.
* **For a paper cut from its abstract page,** the full text that page links to is read instead, once, and only the affiliations
  beside its authors' names are shown. It counts toward the same 3 pages and 15 seconds.

**3. A stricter check, for every source:**
* every word of the credential, small words and endings aside, must stand in the text it cites;
* that text must be about this author: their own bio, byline or JSON-LD entry, not a paragraph that mentions them;
* where the source gives an institution and no role, the cite gives the institution alone;
* a credential that still fails after one repair is dropped by itself. Today the whole answer is lost, authors included.

**4. What the cite records.** Each credential names the page it came from and stays unverified. When none is found, `cut`
says so and names the author. Nothing says so today.

**Measuring it.** `cite.choose` becomes 1.1.0, so all 43 cards are recorded again: about $0.30, capped at $1. A new integrity
count, which must be 0, counts credentials the named page does not state.

| Expected | Today | With the article's bio | With the second attempt too |
|---|---|---|---|
| Golden quals score (26 cards) | 0.365 | about 0.73 | about 0.77 |
| Golden cards with credentials (of 30) | 18 | about 23 | about 24 |
| Second set quals score (13 cards) | 0.423 | about 0.58 to 0.62 | about 0.73 to 0.77 |

These assume the model keeps using what it is shown. The count rises by less than the fixes because the stricter check
empties about 3 cards whose credentials no page states: pf-008, pf-026 and policy-011.

## Where it works

| | Today | What it needs | Which task |
|---|---|---|---|
| The coach's cuts in dev | The model step is on | This task | This one |
| The coach's cuts in prod | `models.cite_choose_version` is refused | `cite.choose` promoted through the gate, then the setting allowed | `v1-e42-t10`'s proposal |
| Students' web cuts | The worker wires no chooser and no page reader, and its settings refuse the version | The same promotion, then both wired in the worker | `v1-e42-t10` |

At $0.01 at most, a student's card would use just over 1% of the $0.75 a cut may spend. The step comes last, and a budget
refusal leaves the harvested cite. Prod already routes this call to Haiku 4.5 on Bedrock, as dev does.

## The operator's command

**Run by the operator on 2026-12-25: `saved 7 of 7`, `save exit=0`.** It saved the linked pages once: author pages for ld-015,
policy-003, pf-026, pf-027 and case 10 (two), and case 09's full text. It need not be run again.

The script and the addresses are in `~/.debate-intelligence/author-pages`, outside every checkout, because two cases are
private. It uses dev's fetcher, calls no model, and does not ask again for a page it has. I tested it with a stand-in for the
network. It should take under a minute.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t42-author-credentials-are-found-far-more-often
.venv/bin/python ~/.debate-intelligence/author-pages/save_author_pages.py; echo "save exit=$?"
```

## Questions

**For the PM**

1. **When the article states nothing, how far does the second attempt go?** (a) The author page the article links to: fixes 2
   cards. (b) That, and a paper's full text from its abstract page: fixes 3. (c) Those, and a search for the author's name: could
   reach some of the last 8, and is not measured. I recommend (b). The spec allows (a) only, so (b) needs its description and ac2
   to allow the full text. (c) means lifting the ban on name searches, which is there because two people share a name. I would
   decide it after the coach reads his ten cuts (ac4), as its own task.
2. **Build the article's bio first, as the main source?** I recommend yes. It covers 14 of the 25 cards and makes no request.
3. **Are these the right limits for linked pages:** same site as the article, a link or JSON-LD entry that carries the author's own
   name, the full name on the page, at most 3 pages and 15 seconds a cut, no retries? I recommend yes. For a full text, the link
   is the abstract page's own.
4. **Tighten the check in the same change, accepting that some cards lose a credential they have now?** I recommend yes. About 3
   golden cards lose one, and only what no page states.
5. **May this task also fix the author on cards whose cite has none or the wrong one** (ld-017, pf-014, pf-035, policy-002)?
   I recommend yes. Their credentials cannot be found otherwise, and it uses the same text.
6. **When every attempt fails, may `cut` say so in what it prints, naming the author, and not in the cite itself?** I recommend yes,
   so the note cannot end up in a round. ac4 says "a cite without credentials says that none were found", so please confirm that
   this meets it.
7. **May this task change the gold as the coach ruled below,** and score `v1-e09-t41`'s arm again on the changed gold, so that the
   pairs stay fair? I recommend yes.
8. **Keep prod and students' cuts in `v1-e42-t10`?** I recommend yes. This task's code would be shared, so that task wires it in.

**Answered by the coach, 2026-12-25**

* **When a page gives only an institution,** the cite gives just that, with no "researcher at" added. Yes.
* **When the page states no credential,** there should be a second attempt to find the author's. This led to question 1.
* **ld-017:** "staff reporter" and "staff writer" are both accepted.
* **Case 02:** the page's role is right, and the gold changes to it.

**Still for the coach:** on ld-015 the author page says "Reporter" today and "writer" of an earlier job. Should the gold accept
"reporter" too? I recommend yes, as on ld-017. Without it, a correct cite scores 0 on that card.

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the count, and the proposal ruled on | NOT RUN | The count is above. The ruling is the PM's. |
| ac2: the ruled sources are read within limits, by tests failing first | NOT RUN | No code before the ruling |
| ac3: the quals score rises on the golden cards, integrity 0 | NOT RUN | Needs the build, then the operator's recording |
| ac4: a cite says when none were found, and the coach has read ten real cuts | NOT RUN | Needs the build, then the coach |
| Node command | NOT RUN | No code changed |

The Goal stays `InProgress`.

## Deviations from the spec

None. The dev store's 108 sources were read as well as the two sets the spec names, to check the ranking.

## Checks

No code changed, so no tests were run, added or removed. `validate_specs.py`, `check_links.py` and `check_command_blocks.py`
pass. A search of this branch for the second set's 77 private terms finds none.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
