# Session report: v1-e09-t42-author-credentials-are-found-far-more-often

| | |
|---|---|
| Task | `v1-e09-t42-author-credentials-are-found-far-more-often` — Author credentials are found far more often, each from a page that states them |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t42-author-credentials-are-found-far-more-often.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t42-author-credentials-are-found-far-more-often.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t42-author-credentials-are-found-far-more-often` |
| Session status | PARTIAL: built, recorded and passing, with the PM's fixes made; only the coach's ten cuts are open |

## Summary

**ac3 passes: credentials are on 25 of the 30 golden cards, against 18, and the quals score doubles, 0.365 to 0.731.** No other field
falls, no card's author gets worse, and every integrity count is 0. The Goal stays `InProgress`, because ac4 needs the coach's ten real
cuts, which the PM ruled come after a `--partial` merge.

* **The model now sees what an article says about its author,** wherever it stands: the bio, the byline, an "About the author"
  section, the page's hidden data.
* **When the article gives no role, one linked page may be read:** the author's own page, or a paper's full text. The limit is
  3 pages and 15 seconds a cut, and a page that fails never fails the cut.
* **Every word of a credential must stand in the text about that author.** I read the recorded credentials of all 36 cards that have them
  beside the text each cites. Every one is stated there, of the right person.
* **When nothing is found, `cut` says so and names the author,** on screen and in `--json`. The cite and the .docx never do.
* **Dev now uses `cite.choose` 1.1.0.** Prod is not touched.

**For the PM:** [the fixes after your review of `146e5f9`](#the-fixes-after-the-pms-review). A page can no longer make a cut hang, another
person's role is refused in both shapes you named, and the scores are unchanged.

## The PM's rulings

Ruled 2026-12-25, on the [questions](#questions) of the proposal below.

| Question | Ruling | Done |
|---|---|---|
| 1. How far to look | The linked author page, and a paper's full text from its own abstract page. No name searches here. | Built. Description and ac2 amended. [What the last 8 would need](#the-last-8). |
| 2. The article's bio first | Yes. No request when it gives a full credential. | Built. An institution alone is not a full credential, so the linked page is still tried. |
| 3. Limits | As proposed. A redirect must end on the same site. A failure never fails the cut or delays it past 15 seconds. | Built and tested |
| 4. Stricter check | Yes, listing what it removes. A true credential the text states must survive. | Built. [The list](#what-the-stricter-check-removes). |
| 5. The author on ld-017, pf-014, pf-035, policy-002 | By a general rule only. No other card's author may get worse. | Built: the page's own byline is one more author the model may pick. All four authors are now right, and no other card's author changed for the worse. |
| 6. Saying none were found | In what `cut` prints and in `--json`, naming the author; never in the cite or the .docx. | Built. ac4 amended. |
| 7. The gold | ld-017 and case 02 change. ld-015 only on the coach's answer. | Done. ld-015 changed on the coach's answer, which came [with the recording's output](#deviations-from-the-spec). |
| 8. Prod and web cuts | They stay in `v1-e42-t10`. | No pin moved |

**The gold changes.** The coach ruled all three on 2026-12-25. ld-017 accepts "staff reporter" as well as "staff writer". Case 02 takes
the role its page states; its gold is in the private folder, with the old file kept beside it. ld-015 accepts "reporter" as well as
"writer".

**They give the older arm nothing,** so [the code's gain and the gold's](#the-scores) can be told apart.

**Ruled after the PM's review of `146e5f9`:** merge `--partial` with only ac4 open; the coach's ten cuts use the dev build that merge makes;
pf-004 and case 08 stay as they are.

## The fixes after the PM's review

### No page makes a cut hang

**The fault was real, and the PM's three lines were not the only way to reach it.** One of the 121 sources already cut into the Mac's dev store
also hung. The pattern for the degrees after a name no longer backtracks (atomic and possessive, as the PM suggested). I then ran long,
awkward text through every other pattern in the module and through the whole cite. These stalled too, and are fixed:

| Text | Before | Now |
|---|---|---|
| The PM's three lines | Never ended | About 0.1 s for the whole cite |
| A long list of initials, as in a bibliography | Over 8 s | Under 0.1 s |
| "Dr" thousands of times | Over 8 s | Under 0.1 s |
| A long paragraph after a bio | Over 8 s | Under 0.1 s |
| A paper with 3,000 authors | Over 40 s | 0.25 s for the whole cite |
| One paragraph naming the author 3,000 times | 30 s, as the PM measured on theirs | 0.13 s for the whole cite, on mine |

**The caps:** 40 mentions of a name in one paragraph, 100 of a work's names, 50 notes a page. A bio after an author's 40th mention in a single
paragraph would be missed.

### Another person's role

**Both shapes are closed by one rule: a passage about the author ends where it turns to somebody else.** That is at "reports that", at someone
the author wrote to, met or interviewed, or at another person's name with a role beside it. "She" in the next sentence is then not taken
as the author.

**It costs nothing on the cards.** The regions, authors and dates offered to the model are identical on all 43, before and after. On the
dev store's other 120 sources, no note changed either.

**Still open,** because closing them would cut true bios, where an institution stands in the same place:
* another person named after "of" or "for": "wrote a profile of Dana Pike, chief economist at Tide Bank";
* someone unnamed, without "that": "reports the bank's chief economist agreed".

### The scores after the fixes

**Unchanged.** Both sets were replayed from the saved answers, with no model call: quals 0.731 on the golden cards and 0.769 on the second
set, every integrity count 0. Every card's cite is the same as before, and no saved answer failed to match.

### pf-033 scores 0 on quals, and its credential is true

The cite says "Director of the Clinical Laboratory Science Program at the University of Missouri; expert on the environmental consequences
of nuclear war". The page's bio states both, of this author, the first as the current job. The gold wants "Nuclear Age Peace Foundation". The page
says the author is an associate member there, and the model was shown that line, but it chose the job and the expertise instead. So pf-033 is
not one of the last 8 below: nothing more needs finding. The gold is unchanged.

### The last 8

For all 8, no page the article links to states what the gold asks for. Whether a search would find it was not measured.

| Card | What is missing | What it would have needed |
|---|---|---|
| policy-003 | Any credential; the linked page is a list of posts | A search for the author's name |
| pf-026 | Any credential; the gold's role came later, elsewhere | A search, and one that knows the date of a role |
| ld-007 | Any credential; the paper names no employer | A search |
| policy-011 | Any credential; the page has no bio | A search |
| Case 03 | Any credential | A search |
| Case 07 | Any credential; the paper names no employer | A search |
| pf-027 | The gold's more exact roles; it keeps a true, shorter one | A search, or an older copy of the author's page |
| Case 04 | The word "professor"; it keeps the institution | A search, such as the institution's staff page |

### What the stricter check removes

This compares the credentials recorded for `v1-e09-t41`'s arm with the ones recorded now.

| Card | Was | True? | Becomes |
|---|---|---|---|
| pf-008 | "columnist at" the publication | Not stated in the article | "Foreign policy writer and editor for" the publication, from the linked author page |
| pf-011 | "researcher at" the institution | Institution true, role not stated | Senior fellow and co-director of a program there, from the bio |
| pf-026 | "news analyst at" the publication | Not stated | None |
| pf-027, two authors | "researcher at" the institution | **True.** The text about them says only that they are researchers in a named division; the institution stands elsewhere on the page, as the publisher | "Researcher in" the division, without the institution |
| policy-006 | "writer at" the publication | Not stated | Research fellow at another institution, from the bio |
| policy-011 | An economist's title | **Untrue:** it is the title of someone the article quotes | None |
| Case 02 | "writer" | Not what the page states | The role the page states |
| Case 04 | "researcher at" the institution | Institution true, role not stated | The institution alone |
| Case 05, three authors | "researcher at" the institution | Institution true, role not stated | The institution alone |
| Case 06, three authors | "author at" the institution | Institution true, role not stated | The institution alone |
| Case 12 | Another person's job | **Untrue** | The role in the bio |

**pf-027 is the one true credential that gets shorter.** The text about the authors does not name the institution, so by ruling 4 I
left the check alone. The cite still names it as the publication.

### Two cards lost a true word

The model left these words out; the check did not remove them. Each card falls from 1 to 0.5.

| Card | Was | Now | The word |
|---|---|---|---|
| pf-004 | "Ambassador at the Wilson Center" | "President Emeritus, Wilson Center" | "Ambassador" is a title the author holds, but not at that center, so the old wording was wrong. The author's printed name still has it. |
| Case 08 | "reporter for" the institution | The institution alone | The page says only that the author "reported from" a city. The new prompt tells the model to add no role. |

**Both stay as they are, as the PM ruled.** Neither new wording is wrong, and pressing the model for a role risks bringing back the unsupported ones.

## The build

| Part | Where |
|---|---|
| What a page says about its author, its byline and its links | `debate_core/retrieval/author_notes.py` (new) |
| Which page is read, and the limits | `debate_core/application/author_sources.py` (new) |
| The check | `debate_core/application/cite_choice.py` |
| The prompt | `prompts/cite/choose@1.1.0.md` (new, a draft). 1.0.0 is unchanged. |
| One try, and the address a redirect ends on | `debate_core/integrations/http_fetcher.py`, `cite_pages.py` |
| "None were found" | `debate_cli/presenters/cut_presenter.py` |
| The eval | `scripts/run_cite_eval.py`: `--gold-file`, `--author-pages`, `--rule credentials`, and the new count `quals_unstated` |

**Cost:** $0.17 for all 43 cards, about $0.004 a card and $0.008 for the dearest single call. That is less than the $0.005 to $0.006 I expected.

## The scores

Each arm is scored on the old and the new gold. `v1-e09-t41`'s arm is replayed from its own code (`7d41997`), the new arm from its recording.
The new arm's replay matches what was recorded, apart from ld-015's new gold.

| Quals | Before, either gold | After, old gold | After, new gold | From the code | From the gold |
|---|---|---|---|---|---|
| Golden (26 cards) | 0.365 | 0.673 | **0.731** | +0.308 [+0.135, +0.500] | +0.058 |
| Second set (13 cards) | 0.423 | 0.731 | **0.769** | +0.308 [+0.038, +0.577] | +0.038 |

On the new gold:

| | Golden: before | Golden: after | Second set: before | Second set: after |
|---|---|---|---|---|
| Cards with quals | 18 of 30 | **25 of 30** | 8 of 13 | **11 of 13** |
| Quals, difference and 95% interval | | +0.365 [+0.173, +0.558] | | +0.346 [+0.077, +0.615] |
| Author | 0.822 | **0.956** | 1.000 | 1.000 |
| Date, title, publication | | no change | | no change |
| Cite score (mean of the five fields) | 0.756 | **0.856** | 0.862 | **0.931** |
| Integrity counts | 0 | 0 | 0 | 0 |

**ac3's rule passes on both sets and on either gold.** It also passes on the golden gold as it stood at the recording, before ld-015 changed
(0.692, +0.327 [+0.154, +0.519]).

**Still without credentials:** ld-007, ld-009, pf-026, policy-003, policy-011, and cases 03 and 07. ld-009 names no author. For the others,
`cut` would name the author.

## The operator's recording

**Run on 2026-12-25: `saved 9 of 9`, `golden exit=0`, `second set exit=0`.** It need not be run again. It saved the two author pages still missing
(pf-008 and case 08) and recorded `cite.choose` 1.1.0 on both sets, 48 calls in all.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t42-author-credentials-are-found-far-more-often
aws sso login --sso-session debate
.venv/bin/python ~/.debate-intelligence/author-pages/save_author_pages.py; echo "save exit=$?"
uv run --frozen scripts/run_cite_eval.py --arm cite.choose-1.1.0 --split all --choose 1.1.0 --model-mode fill --max-cost 0.60; echo "golden exit=$?"
uv run --frozen scripts/run_cite_eval.py --set arxiv-and-reports --arm cite.choose-1.1.0 --choose 1.1.0 --model-mode fill --max-cost 0.40; echo "second set exit=$?"
```

## The coach's ten cuts

**The build to use: the dev build made when this branch merges,** as the PM ruled. A build made before that writes credentials the old way, so
its cuts would not count.

**What to look for:**
* a wrong credential, or one that belongs to someone else;
* **a past role written as a current one.** The check does not catch it: "was a professor" on the page lets "professor" through;
* **a role joined to the wrong institution, when the page gives the author several.** The check does not catch it: it asks only that each
  word is stated about the author. For both of these, only the prompt guards against it;
* "none were found" where the page plainly states one;
* whether the coach still adds any by hand.

**These will be the first cuts to ask a live site for an author's page.** The eval reads saved copies, so it cannot show how
often a site refuses.

## The proposal

Written and ruled on before the build, and kept as it was ruled on. Where it says "today", it means before this task.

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

### Where the missing credentials are stated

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

#### What the saved pages state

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

#### The same question on the coach's other cuts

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

### Credentials that are wrong today

| Model-written credentials | The two sets (25) | The dev store (43) |
|---|---|---|
| Someone else's role or institution | 2 (policy-011, case 12) | 2 |
| A role the source does not state of the author, such as "researcher", "writer" or "author at" | 9 | 17 |

Today's check covers only words with a capital letter or a digit. So "researcher" passes, and so does another person's
role when it stands near the byline. On policy-011 the cite gives the reporter the title of an economist the article quotes.

### Sources, ranked

| Rank | Source | Cards it can fix, of 25 | Added cost a card | Requests | Recommend |
|---|---|---|---|---|---|
| 1 | **The author's bio in the article** | **14** (13 hold the gold's words; ld-017 says "staff reporter" where the gold says "staff writer") | about $0.0002 | 0 | Yes |
| 2 | **The linked author page**, when the article states none | **2** (ld-015, case 10) | about $0.0012, on those cards only | up to 3 | Yes |
| 3 | **The paper's full text**, linked from its abstract page, when that page states none | **1** (case 09), and 7 of the dev store's sources are such pages | about $0.0005, on those cards only | 1 | Yes |
| 4 | More index records | 0 | 0 | 1 | No |
| 5 | A search for the author's name | at most the 8 left; not measured | not measured | not measured | Not in this task |

**Total cost.** The model step costs about $0.0046 a card today, repairs included. With these sources it would be about
$0.005 on most cards, $0.006 when a linked page is read, and at most about $0.01 if the answer also needs its one repair.

### What I would build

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

### Where it works

| | Today | What it needs | Which task |
|---|---|---|---|
| The coach's cuts in dev | The model step is on | This task | This one |
| The coach's cuts in prod | `models.cite_choose_version` is refused | `cite.choose` promoted through the gate, then the setting allowed | `v1-e42-t10`'s proposal |
| Students' web cuts | The worker wires no chooser and no page reader, and its settings refuse the version | The same promotion, then both wired in the worker | `v1-e42-t10` |

At $0.01 at most, a student's card would use just over 1% of the $0.75 a cut may spend. The step comes last, and a budget
refusal leaves the harvested cite. Prod already routes this call to Haiku 4.5 on Bedrock, as dev does.

### The operator's command for the saved pages

**Run by the operator on 2026-12-25: `saved 7 of 7`, `save exit=0`.** It saved the linked pages once: author pages for ld-015,
policy-003, pf-026, pf-027 and case 10 (two), and case 09's full text. It need not be run again.

The script and the addresses are in `~/.debate-intelligence/author-pages`, outside every checkout, because two cases are
private. It uses dev's fetcher, calls no model, and does not ask again for a page it has. I tested it with a stand-in for the
network. It should take under a minute.

```zsh
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t42-author-credentials-are-found-far-more-often
.venv/bin/python ~/.debate-intelligence/author-pages/save_author_pages.py; echo "save exit=$?"
```

### Questions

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
| ac1: the count, and the proposal ruled on | PASS | [The count](#where-the-missing-credentials-are-stated); [ruled 2026-12-25](#the-pms-rulings) |
| ac2: read within the limits, a failure leaves the cut working, no other page is read, by tests failing first | PASS | `test_author_sources.py` and `test_author_notes.py`: 90 passed. [Each rule broken in turn](#tests) fails its test. |
| ac3: quals rise on the golden cards, more cards have them, no other field falls, integrity 0 | PASS | `run_cite_eval.py --rule credentials --compare`: "the credentials rule passes", exit 0. [The scores](#the-scores). |
| ac4: `cut` says when none were found; the coach has read ten real cuts | NOT RUN | The first half passes (`test_cut_command.py`). The ten cuts wait for the dev build the merge makes. |
| Node command: `uv run pytest packages/debate_core/tests tests/evals -k "cite or citation or quals"` | PASS | 1,733 passed, 2 expected failures that predate this task |

The Goal stays `InProgress`.

## Tests

* **Added: 42 tests.** 13 in `test_author_sources.py`, 20 in `test_author_notes.py`, and 9 in files that existed. **Removed: none.** The two new
  files take about 4 seconds. The 4 added after the PM's review hold 26 cases and take about 2 of them.
* **No test makes a request.** Pages in tests are made up; the saved pages stay out of the repository.
* **Failing first:** I broke 24 rules one at a time in scratch copies. 23 made a test fail at an assertion. The other was a second copy of the
  3-page limit, which could not change anything, so I removed it. Breaking the limit itself is caught.
  Among those caught: the page's site, the author's name on the link and on the page, one try only, a failed page, the time limit, and
  no request when the article gives a role.

* **The fixes, failing first:** on the code before them, 20 of the 26 new cases failed, each at its own assertion. The other 6 guard true bios.
  An alarm stops a test that would hang after 5 seconds, so it cannot hang the suite. I then broke each of the 19 new rules and limits in
  turn, and each made a test fail.

## Deviations from the spec

* **ld-015's gold changed after the recording, not before it.** Ruling 7 asked for the gold first. I asked the coach before the recording, and the answer came in the
  same message as its output. It adds 0.038 to the golden quals, and ac3 passes without it.
* **A full text offered only as a PDF is not read.** Only an HTML one is. The proposal counted 7 landing pages in the dev store as
  sources this could help; those that link only a PDF are not helped.
* **`cut_presenter.py` was not in the task's packages.** Ruling 6 needs it, so I added it to the list in the spec.
* **The dev store's 108 sources** were read as well as the two sets the spec names, to check the ranking.

## Checks

| Check | Result |
|---|---|
| The affected set, after the fixes: `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **All passed, exit 0:** 19,030 passed and 2 expected failures in 325 seconds, then the 42 slow tests in 41 seconds. |
| The changed test files, by name | 558 passed |
| `ruff format`, `ruff check`, `pyright` on the whole project, `lint-imports` | Clean; 24 import contracts kept |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `check_thin_handlers.py`, `docs_index.py --check-descriptions`, `lock_prompts.py --check` | Pass |
| The branch searched for the second set's 77 private terms, as whole words | None found |

**Left to the pull request's `ci`,** which must be green before the merge: `tests/smoke` and
`packages/debate_cli/tests/bucket_mode`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED (partial)
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-25

**Notes:** Read at `e1d606d`, after a first reading at `146e5f9` that asked for fixes. Merge with `--partial`: only ac4's ten real cuts are open, and the Goal stays `InProgress`.

* **No page I tried makes a cut hang.** The three lines that ran past 40 seconds now take about 0.1 s through the whole cite. I ran 34 more long, awkward inputs through the module and 31 of them through the cite. The slowest took 5 s (20,000 paragraphs that each open with a bio); an unlikely one, 40 mentions each followed by 1,200 characters of punctuation, took 2 to 5 s. No ordinary page has either shape, so neither blocks this.
* **The caps are sensible.** 40 mentions in a paragraph, 100 of a work's names and 50 notes a page are far above what a real article has.
* **Another person's role is refused in both shapes.** The rule cuts a passage short and keeps what the bio said before. It can lose a later credential, when a sentence between names somebody the author met or studied under, or says "that story". The report shows no loss on the 43 cards or the 120 dev sources, so this stands. The coach's ten cuts will show it as "none were found", or as a short credential, where the page states more.
* **Still open, and accepted:** another person after "of" or "for", or someone unnamed, as the report says. "Quell covers Dana Pike. She is chief economist ..." also still passes. Only the prompt guards against these.
* **pf-033** is explained, and the gold stays. The committed baseline gives 0.731 for quals and 0 for every integrity count, as the report says. I did not rerun the replay, because the saved pages and answers are on the coach's Mac.
* **On a trial merge with dev at `c965bae`:** no conflict. The tests of `debate_core`'s application and retrieval code, the fetcher, `cut`, the cut worker and the cite eval pass, except one caselist test that fails in the PM's environment on dev alone too. The prompt gate gives the same answer with and without this branch, and prod's `cite.choose` does not move.

**Next:** sync, merge `--partial`, then the coach's ten cuts on the dev build that merge makes. `v1-e09-t44` syncs after it.

## PM record, 2026-12-25: the coach's ten cuts are read, and the task is Succeeded

Added by the PM. Nothing above is changed, and this section is not a review. Dates are Chicago time. Counts only: the ten sources stay
out of this repository.

**ac4 passes.** The coach made ten real cuts on a dev build that has this task, and says that none of the credentials was added by hand.
What `cut` prints when none is found was built and tested before the merge.

The PM checked each cite against its source and the authors' own pages. The ten cards have 39 authors:

| Credentials | Authors |
|---|---|
| Right and current | 3 |
| Right but incomplete | 4 |
| Right when published, now out of date | 6 |
| Missing, though the source states them | 26, of whom 23 are on one card with 26 authors |
| Naming a wrong institution | 0 |

**Passing does not mean that the cites are finished.** The coach added nothing, and wants credentials as good as the tool can make them.

* **One person credited is not an author:** a journal's editor. An open letter by an organization got no author, which left its card
  unverified. Both are `v1-e09-t59-the-right-author-is-credited`.
* **A card with many authors** gets credentials for its first three, as designed, so 23 of the 26 missing are by that rule.
* **Six are true of the year of publication only.** `v1-e09-t52` takes that up, with the ones that are incomplete.
