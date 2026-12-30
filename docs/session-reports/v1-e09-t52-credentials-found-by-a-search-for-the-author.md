# Session report: v1-e09-t52-credentials-found-by-a-search-for-the-author

| | |
|---|---|
| Task | `v1-e09-t52-credentials-found-by-a-search-for-the-author` — An author's credentials are looked for by name when no linked page states them |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t52-credentials-found-by-a-search-for-the-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t52-credentials-found-by-a-search-for-the-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t52-credentials-found-by-a-search-for-the-author` |
| Session status | PARTIAL: the proposal is written and waits for the PM's ruling; no code |

## Summary

**I recommend not building a search by name now.** Of 238 stored sources, 41 state a credential in the source, or on a linked page that
is stored, and the tool misses it (counted). Fixing those needs no request. A search by name could help 38 at most (counted), and the
store already holds two different people with the same name.

* **The coach's 40 cuts of 2026-12-26:** 34 cards have no credential. For 14 of them the source, or a stored linked page, states one. For
  10 more the source links to a page that isn't stored. Only 10 could need a search (all counted).
* **Old credentials:** the year is worth showing, but "as of 2018" would sometimes be false. A web page's bio is often updated after the
  article. I recommend "as listed with the 2018 article", from two years on.
* **Two stored cards may carry a wrong credential,** `3TRMG9` and `DY1DSF`. Please have the coach check them
  ([where the tool accepts too much](#where-the-tool-accepts-too-much-today)).
* **One operator command is ready:** about 2 minutes, $0. It saves the 40 linked pages that aren't stored
  ([the operator block](#operator-follow-ups)).

No code, live request or model call was made. The Goal stays `InProgress`. The [eight questions](#questions-for-the-pm) are at the end of
the proposal.

## The proposal

**How to read the figures.** "Counted" means counted on the stored sources. "Estimated" means worked out from something else, and the text
says what. A source is named by the last six characters of its article id; all 238 are distinct.

### 1. The free count

#### What was read

| | Counted |
|---|---|
| Articles in the dev store on the operator's Mac, copied 2026-12-30 | 1,079 |
| Articles with a stored source | 251 |
| Left out: sources of held-out golden cards, matched by file hash and never opened | 13 |
| **Sources read** | **238** |
| Of these, behind at least one card | 164 |

Today's code ran on every source with the network blocked and no model. I then read by hand each source where it showed no role, and
checked what I found against today's check on credentials.

**What the count can't say:**

* The hand reading is mine alone. Nobody else has checked it.
* "Accepted today" means the words are shown to the model and would pass the check. It doesn't mean the model writes them.
* I couldn't count students' web cuts, which are in the cloud, cuts made on another machine, or anything deleted. Prod's local store
  holds one article, which I didn't open.
* About 15 sources have a DOI whose record isn't stored. I didn't look those up.

**The coach's own cuts are in the store:** the ten of 2026-12-25, the 40 and the four of 2026-12-26 (Chicago time), and two of 2026-12-30.

#### The result

| What the source shows | Sources | Behind cards |
|---|---|---|
| A role, accepted today (2 of these are another person's) | 94 | 64 |
| An institution or other credential, accepted today | 23 | 15 |
| **A credential is stated, in the source or a stored linked page, and missed** | **41** | **32** |
| The author's name links to a page on the same site that isn't stored: **not known** | 16 | 10 |
| The author's name links to a page on another site, never read today and not stored: **not known** | 7 | 5 |
| A linked page is stored and states none | 4 | 2 |
| Only an e-mail or postal address | 5 | 4 |
| A person is named and nothing states a credential | 29 | 24 |
| No person to credit | 19 | 8 |
| **Total** | **238** | **164** |

All counted.

#### Why the 41 are missed

| Kind | Sources | Behind cards | Source ids |
|---|---|---|---|
| The post is on the lines under the name, or in an encyclopedia's author block | 16 | 14 | `34NWV8` `Y9MZVN` `4B31FA` `WJTER0` `QPVWYV` `X066WY` `BSHXMQ` `ZRX130` `XQ2J4F` `HEKFQQ` `5ZJR30` `YG7CGR` `EC61D9` `AHKR12` `CBS5W3` `MZDQ5V` |
| A star or numbered note isn't joined to the name that carries the mark | 8 | 6 | `TX2BWX` `1ZRQYX` `JJTYTN` `PR8MN7` `TFF7SN` `0WQK0T` `7GK855` `99Q62P` |
| It stands only in the page's hidden tags or a link's text | 5 | 3 | `ASGGZ8` `XFG3A2` `7S5JSE` `8R1RNP` `NXAVVC` |
| It is in the heading of a thesis or a memo | 4 | 2 | `RWBVTH` `T581RX` `JJTYTK` `GDE5EW` |
| Name and role share a line with no mark between them | 3 | 2 | `VEJ7KW` `QYQXKD` `80ADXY` |
| A PDF has a bio, but its author wasn't found | 2 | 2 | `7Z7X09` `25NJWH` |
| The cite has initials and the page has the full first name | 2 | 2 | `VH0PMN` `4T2BPZ` |
| The author's own linked page is stored and speaks in the first person | 1 | 1 | `TYVZB3` |

* 21 of the 41 are PDFs, behind 19 cards. 20 are web pages, behind 16 cards (counted).
* **For 18 of the 41 the model is already shown the words, and our own check refuses them** because it can't tell they are about the
  author (counted). Most of the others are never shown.

The sources whose linked page isn't stored:

* **Same site (16):** `KSJD7D` `V04V11` `HBYWBH` `JM2H2H` `7GE8MZ` `0B5E0Y` `51XRAK` `3JK0PS` `4PCHFR` `06S8W9` `R31YNQ` `646TX5` `Z1CXC9`
  `JGSTTM` `FE970J` `Z96FSM`
* **Another site (7):** `343HCR` `6FBTJS` `RJDWNR` `DY1DSF` `AEQ08H` `SJ4GQG` `TAEDKX`

#### The coach's 34 cards without a credential

| What the source has | Cards | Source ids |
|---|---|---|
| States one, in the source or a stored linked page | 14 | `TFF7SN` `XQ2J4F` `0WQK0T` `HEKFQQ` `YG7CGR` `EC61D9` `7GK855` `AHKR12` `5ZJR30` (2 cards) `JTK4R1` `4T2BPZ` `VH0PMN` `TYVZB3` |
| Links the author's page on another site, not stored | 9 | `RJDWNR` (4 cards) `SJ4GQG` (3 cards) `TAEDKX` `AEQ08H` |
| Links same-site pages, not stored | 1 | `FE970J` |
| Gives only an e-mail or postal address | 3 | `G2BWC2` `G1WS9Q` `E7STWK` |
| Links a stored page that states none | 1 | `2868P4` |
| Names a person and states nothing | 6 | `QSHWCF` `5WQCQY` (2 cards) `SWZCWN` `EZZJB5` `FEVV0S` |

All counted. For `JTK4R1`, today's check accepts the institution, but the stored card has none. I don't know why the model left it out.

**The four later cards:** three state one (`99Q62P` `MZDQ5V` `CBS5W3`), and one links a stored page that states none (`RDNJRR`).

#### Where the tool accepts too much today

* **`3TRMG9`: probably wrong on a stored card.** The role that passes belongs to a person the document quotes. The card's credential is a
  bare title, which fits another person on the page.
* **`DY1DSF`: not supported.** The card gives one author an institution. The page names it only where the author thanks it for support.
  That may be the author's employer, but the page doesn't say so.
* **`3YER68`: could go wrong.** A page label under the author's name is read as the author's role. The stored card has no credential.
* **`HNYYG7`: probably out of date.** The page's hidden data gives a present job that the bio on the same page calls former. The stored
  card uses the present one.
* **`JM2H2H` `Z96FSM` `FE970J`: a false role blocks the search for a true one.** Text that isn't a role is taken for one, so the linked
  page isn't read.
* **`AD3XKN` `548NF2` `X9VZC2` `3GYZKR`: one wasted request a cut.** The author's link leads back to the article, and it is fetched again.

### 2. What needs no search

| Gap | The change | Sources it helps | Requests a cut | Seconds a cut |
|---|---|---|---|---|
| **The bio cut off by "Read more"** | A bio ending in "..." isn't whole, so the author's linked page is read too | 3: `GG4EFG` `7B7RE3` `Q40VJ8` | 1 an author | about 2, estimated |
| **Past jobs without the present one** | When every role stated for an author is past, the linked page is read too | 5 at most: `F2E37Q` `0QRKJ7` `T5YMRH` `PXMAPF` `Q40VJ8` | 1 an author | about 2, estimated |
| **The higher title left out** | When the page gives one author two titles, the model is told to write the higher or fuller one | 4 at most: `KMAQ8D` `NAXW8M` `JTK4R1` `AD3XKN` | 0 | 0 |
| **Papers and PDFs** | Join a marked note to its name; read the lines under the name and the heading of a thesis or memo | 21 | 0 | under 0.1, estimated |
| **Encyclopedia entries** | Read the entry's author block | 1 of 10: `YG7CGR` | 0 | 0 |
| **Other web pages** | Read the lines under the name, the hidden tags, first-person bios and full first names | 19 | 0 | under 0.1, estimated |

The source counts are counted. The 2 seconds comes from one stored cut, whose two author pages were saved 1.9 seconds apart. New requests
stay inside today's limit of 3 pages and 15 seconds a cut.

* **"Read more":** all three sources link the author's page on the same site. You counted one such bio in the ten cuts; I find two
  (`GG4EFG`, `7B7RE3`). Those pages aren't stored, so I don't know that they hold the whole bio.
* **Past jobs:** `F2E37Q` is the one in the ten cuts. All five link a same-site page, and whether it gives the present job isn't known.
* **Higher title:** I found no higher title left out on the stored pages of the ten cuts, so I can't say which cut you mean. It may be on
  a linked page. This change needs a new version of the prompt and one recording of the 43 cards, about $0.17 (estimated from
  v1-e09-t42's recording).
* **Encyclopedias are mostly out of reach here.** Nine of the ten entries are from one encyclopedia, and none of the nine states a post.
  Five link an author's home page on another site and four give only an e-mail address.
* **Never guess from an e-mail address.** Its domain suggests an institution, but it doesn't state a post, and it can be old.

**One more step, for you to rule on: the author's own page on another site.** v1-e09-t42 reads linked pages on the article's own site only.
In 7 sources, behind 9 of the coach's 34 cards (counted), the author's name links to another site. The article itself makes that tie, so
it isn't a match by name. I would allow it only when the link's text is the author's name and the page names the author in full. Profile
and social sites stay out. It costs one request an author.

### 3. Old credentials

**A web page's bio isn't dated by its article.** Five sources show it. `6930PF` and `Q40VJ8` are from 2018, and their bios mention later
posts. `PXMAPF`, `0QRKJ7` and `T5YMRH` describe a job as over. So the year depends on where the role was read:

| Where the role was read | What is true |
|---|---|
| Printed with a paper or PDF | Held when it was published |
| On the article's web page | Listed with that article; it may have been updated since |
| On the author's linked page | Listed there on the day it was fetched |

**The cheapest honest way.** When the cite is written, compare the publication date with the day the article was fetched. If the gap
reaches the ruled age, add the year to the credential. This takes no request, model call or new stored field. When the source has no
date, the cite gives no year and `cut` says why. A role from the author's linked page gets no year, because it is as of the fetch.

**When it starts: two years** from publication. The ages of the sources that show a credential today, at 2026-12-30:

| Article's age | Sources, of 117 | Of the 41 missed |
|---|---|---|
| 1 year or more | 79 | 25 |
| **2 years or more** | **58** | **23** |
| 3 years or more | 42 | 20 |
| 5 years or more | 24 | 17 |
| 10 years or more | 7 | 9 |
| No date | 5 | 14 |

All counted. The ten cuts can't fix the age. Their articles with credentials are from 2018 to 2021 or from 2025 and 2026, with nothing
between, so any start from two to five years would treat them alike. Two years is my judgment: one would mark two thirds of the sources.

**Wordings for the coach,** with a made-up author:

1. **Recommended:** "Mara Quell, senior fellow at the Harbor Institute (as listed with the 2018 article)". It is true in every case.
2. "Mara Quell, senior fellow at the Harbor Institute (as of 2018)". It is shorter, but false when the bio was updated later.
3. "Mara Quell, then a senior fellow at the Harbor Institute (2018)". It reads best aloud, but it says that the job has ended.

With any of them, `cut` adds: "Mara Quell's role comes from a 2018 article. Check whether it is current." **A present role found later is
shown beside the old one** with its page and date, and never replaces it.

### 4. A search by name

**I recommend not building it now.**

* **Little is left for it.** At most 38 sources, behind 30 cards, have a named author and no credential in the source or a stored linked
  page (counted). For the coach's 34 cards, at most 10. How many a search would answer isn't known.
* **The strong ties are missing where they are needed.** Nine sources carry an ORCID iD, but only one of those, `G8YZ04`, is among the 38
  (counted). About 6 of the 38 have a DOI of their own (counted by hand).
* **Same names are real here.** `6W4A0F` and `C9B35Y` are by two different people with one name. A match by name alone would have given
  one of them the other's post.
* **It would cost more to make safe than it returns.** It needs a new source, a rule on identity and a same-name test set.

**If you want it later,** I would look up the article's own DOI or ORCID iD, not a name. Crossref's DOI record is already fetched for
some cuts. In the stored records, 25 of 44 authors have an ORCID iD and 8 have an affiliation (counted, 18 works).

#### The sources

Items marked * are from general knowledge and weren't checked live. Terms and robots rules must be read before any build.

| Source | What it states | Terms, robots rules and key | Does it show when the role was held? |
|---|---|---|---|
| Publication's staff pages | Usually the present role | Each site's own terms*; the fetcher obeys robots.txt; no key | As of the fetch |
| Institution's directory | Present post | Each site's own terms*; robots.txt; no key. No common way to search them* | As of the fetch |
| ORCID | Posts the person lists, often with dates* | Public API; needs registered credentials*; public data is free to reuse* | Yes, when dates are filled in*; many records are empty* |
| OpenAlex | Institutions by paper and year* | Open data*; already used here. Free allowance about 100 searches a day | By paper, so near the article's date |
| Crossref | Affiliation printed with that paper | Free, no key; already used here | As of publication |
| General web search | Anything | A new paid provider and key, so it needs the coach's yes | No |

OpenAlex groups papers into authors by its own guess, so its author record isn't proof of identity.

#### The rule, if one is ever built

* **What ties a page to this author.** One of these: the same ORCID iD in the article or its record and on the page; the page lists this
  article by title or DOI; or the publication's own staff page links to this article.
* **What never ties.** A name, a name with a field of study, a photo, or a model's opinion. A shared co-author or institution isn't
  enough alone.
* **Two people fit, or the tie is weak:** no credential, and `cut` says so.
* **The same-name test.** Before the rule is written, the PM picks 20 authors who share a name with a published person, starting with
  `6W4A0F` and `C9B35Y`. Wrong matches must be 0, reported beside the cards helped. The operator saves the pages once.
* **What is sent:** the published name and the article's own identifiers. Nothing about the coach, a student or the argument.
* **Limits (estimated):** one request an author, inside today's 3 pages and 15 seconds. $0 with ORCID or Crossref, and no model decides
  identity. If a source is slow or refuses, the cut goes on without a credential.

#### Students' web cuts

These belong to v1-e42-t10. The web worker has neither the step that writes credentials nor the reader for linked pages, and prod refuses
the setting. Students would need `cite.choose` allowed in prod and both parts wired into the worker. The fixes in sections 2 and 3 are in
shared code, so they would come along.

### 5. The order to build in

Each row is one session. Every test is shown failing first, and none makes a live request.

| Order | Part | Helps | Tests that hold it |
|---|---|---|---|
| 1 | **Refuse what isn't the author's role:** page labels, quoted people, thank-you notes, and links back to the article | 10 sources | Author notes, author sources and cite choice: another person's role is refused in each shape |
| 2 | **Papers and PDFs:** marked notes, lines under the name, headings | 21 sources; 8 of the coach's 34 cards | Author notes and the PDF cite tests, with made-up PDFs. A note goes only to the name with its mark |
| 3 | **Web pages:** lines under the name, tags, encyclopedia block, first-person bios, full first names | 20 sources; 5 of the 34 cards | Author notes and cite choice. A neighbor's role on the next line is refused |
| 4 | **Cut-off bios and past jobs:** read the linked page (ac6) | 7 sources at most | Author sources: the page is read, the limits hold, a failed page doesn't fail the cut |
| 5 | **The year on an old credential** (ac5) | 58 sources at two years | Cite format and `cut` command: under, at and over the age, no date, and a linked page |
| 6 | **The author's page on another site,** if ruled in | 7 sources at most; 9 of the 34 cards | Author sources: refused when the page doesn't name the author in full |
| 7 | **The higher title,** with a new prompt version | 4 sources at most | The cite eval, recorded once by the operator |

The "Helps" figures are counted, and say what the source states. How many cards gain a credential isn't known until the model has run.

* **Part 1 comes first** because parts 2 and 3 let more text through, and a wrong credential is worse than none.
* **Parts 1 to 3 each end with two comparisons:** the 43 eval cards, where none may gain a wrong credential, and the 238 stored sources,
  where each source that changes is read by hand. If the text shown to the model changes, the operator records the eval once for all
  three (about $0.17, estimated).
* **Part 5 doesn't depend on the others** and can go first if the coach wants it soonest.

### Questions for the PM

1. **May the operator run the live look now?** It saves the 40 linked pages that aren't stored, so 30 sources move from "not known" to
   counted. **Recommend yes.** It is free and takes about 2 minutes. Parts 4 and 6 should wait for it.
2. **Is the search by name dropped from this task?** **Recommend yes.** That means removing or canceling ac2, ac3 and ac4, and ending
   ac1 at your ruling.
3. **Do you accept the build order, one session a part?** **Recommend yes,** as new tasks for parts 1 to 3, with parts 4 and 5 staying
   here as ac6 and ac5.
4. **May the tool read an author's page on another site when the author's name in the article links to it?** **Recommend yes,** under the
   two conditions in section 2, after the live look shows what those pages state.
5. **At what age does the year appear?** **Recommend two years** from publication.
6. **Which wording does the coach choose, and does it go in the cite or only in `cut`?** **Recommend wording 1, in the cite,** with the
   reminder in `cut`.
7. **Will the coach check `3TRMG9`, `DY1DSF` and `HNYYG7`?** **Recommend yes, now.** If the coach has used any of them, the cite may need
   a correction by hand.
8. **Will you add `debate_core.retrieval` to the packages of whichever task builds this?** The code that reads bylines and bios is there,
   and this spec's list leaves it out. **Recommend yes.**

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `credentials-found-by-a-search-for-the-a` | NOT RUN | The spec stops at a proposal until the PM rules |

## Acceptance criteria

| Criterion | Status | Evidence (command -> result) |
|---|---|---|
| ac1 | NOT RUN | The proposal is written, but the criterion also asks for a ruling. The rule on same names is proposed and not tested, since I recommend not building the search |
| ac2 | NOT RUN | No code before the ruling |
| ac3 | NOT RUN | No code before the ruling; it also needs an operator recording |
| ac4 | NOT RUN | No code before the ruling |
| ac5 | NOT RUN | No code before the ruling; the coach chooses the wording |
| ac6 | NOT RUN | No code before the ruling |
| Author search checks pass | NOT RUN | No code or test was changed |

**Checks run:**

| Check | Result |
|---|---|
| Today's code over the stored sources, network blocked | 242 stored copies of 238 articles read, 0 errors, 13 held-out sources skipped |
| Each source given one kind | 238 of 238, none twice |
| Dry run of the operator's script with a made-up transport | 40 of 40 saved, 65 requests counting robots.txt, 37 seconds |
| `uv run scripts/validate_specs.py` | OK: 912 files, 845 tasks |
| `scripts/check_links.py` | OK: 5,646 links and anchors |
| `scripts/check_command_blocks.py --base origin/dev` | OK: no `#` comments in 947 blocks |

No test, ruff, pyright or import check was run, because no code changed.

## Files changed

* `docs/session-reports/`: this report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Deviations from the spec

* **The rule on same names has no count of wrong matches,** which ac1 asks for. The test needs authors chosen by the PM and saved pages.
  I recommend not building the search, so I didn't prepare it.
* **The spec's packages leave out `debate_core.retrieval`** (question 8).

## Decisions and assumptions

* When an article was stored more than once, the latest copy was read.
* A source where any author's credential is missed counts once, under the first kind that applies.
* The count was made on a copy of the store, in a temporary folder outside the repository. The store itself wasn't changed.

## Operator follow-ups

**The live look, if the PM says yes to question 1.** It saves 40 linked pages for 30 sources, from 25 sites: 26 author pages or full texts
on the article's own site, 7 on other sites, 4 for cut-off bios and 3 for past jobs.

* **Cost:** $0, no model. About 65 requests, counting robots.txt, in about 2 minutes (estimated from the dry run).
* **What it runs:** v1-e09-t42's script, unchanged. It obeys robots.txt and waits two seconds between requests to one site. I copied it
  with a new address list to `~/.debate-intelligence/author-pages-for-t52/`, outside the repository.

```bash
cd /Users/charlesclark/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e09-t52-credentials-found-by-a-search-for-the-author
.venv/bin/python ~/.debate-intelligence/author-pages-for-t52/save_author_pages.py; echo "save exit=$?"
```

**Success** is a last line of `saved 40 of 40` and `save exit=0`. Fewer is still useful: a site that refuses is an answer too. What it
prints names sources by id only and is safe to paste. Don't paste `failures.txt` or `addresses.json`, which hold the links.

## Follow-up work

* **v1-e42-t10:** what students' web cuts need is at the end of section 4.
* **Stored cards that may be wrong:** `3TRMG9`, `DY1DSF` and `HNYYG7` (question 7).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
