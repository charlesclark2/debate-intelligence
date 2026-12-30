# Session report: v1-e09-t52-credentials-found-by-a-search-for-the-author

| | |
|---|---|
| Task | `v1-e09-t52-credentials-found-by-a-search-for-the-author` — An author's credentials are looked for by name when no linked page states them |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t52-credentials-found-by-a-search-for-the-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t52-credentials-found-by-a-search-for-the-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t52-credentials-found-by-a-search-for-the-author` |
| Session status | COMPLETE: parts 4 and 5 are built, and every criterion still in the spec passes. The search by name is dropped |

## Summary

**An old role now has its year in the cite, and a bio cut off by "Read more" sends the tool to the author's own page.** The rules are
the PM's of 2026-12-30.

* **The saved pages (step 1):** of the 30 sources, 21 state a credential for the author, 3 give only past posts, 3 state none and 3
  refused.
* **Question 4, an author's page on another site: yes,** as a small task after v1-e09-t103. Of 7 pages, 4 state a post and none is
  another person's. Only 3 of the coach's 9 cards on these sources would gain.
* **The 238 stored sources, before and after:** 40 cites change. 34 gain a year, 5 roles are now "former", and one credential is dropped.
* **The eval cards:** the model is shown the same text for every one, so no recording is needed. The cite scores are the same as before.
* **Not built: reading the linked page for a past job.** No saved page gives the present one (0 of 5).

Three things to know before the merge:

* **An older build can't read a card cut by this one** when the card has a dated role ([Risks](#risks)).
* **The terminal doesn't print a cite,** and never did. It shows only the line that asks for a check.
* **CI has to run the whole test selection,** because the change reaches every test file.

## Step 1: what the saved pages say

I read all 37 saved pages by hand. Everything here is counted.

| Group | Sources | State a credential | Only past posts | State none | Refused |
|---|---|---|---|---|---|
| Author's page on the article's own site | 17 | 14 | 0 | 2: `KSJD7D` `FE970J` | 1: `R31YNQ` |
| Cut-off bio or past job | 6 | 3: `GG4EFG` `7B7RE3` `Q40VJ8` | 3: `F2E37Q` `0QRKJ7` `PXMAPF` | 0 | 0 |
| Another site | 7 | 4: `SJ4GQG` `6FBTJS` `DY1DSF` `343HCR` | 0 | 1: `RJDWNR` | 2: `TAEDKX` `AEQ08H` |
| **Total** | **30** | **21** | **3** | **3** | **3** |

The 14 on the same site: `8KAAQN` `V04V11` `K8QXQS` `JM2H2H` `7GE8MZ` `0B5E0Y` `51XRAK` `3JK0PS` `4PCHFR` `06S8W9` `QPVWYV` `646TX5` `Z1CXC9`
`Z96FSM`.

**A correction to the proposal.** I said that the look covered every source that was "not known". It didn't. `HBYWBH` links only a list of
works, so I left it out, and it is still not known. `JGSTTM` shares `Z1CXC9`'s page. Three of the 30 (`8KAAQN` `QPVWYV` `K8QXQS`) weren't in
the "not known" group. Of the 23 that were, 16 state a credential, 3 state none, 3 refused and 1 wasn't asked.

**The 7 on other sites:**

* **State a post:** 4. `6FBTJS`'s page does so for one of its two authors.
* **Name the author in full:** 4 of the 5 saved. The fifth, `RJDWNR`, is the site's own "not found" page.
* **Another person's page:** none.
* **Refused:** `TAEDKX` by robots.txt, and `AEQ08H` because the address no longer exists.

**The cut-off bios:** the linked page gives the whole bio for all 3 sources, on 4 pages. For `Q40VJ8`, that is one of its two authors.

**The past jobs:** no linked page gives a present job. That is 0 of 5: the three pages, `T5YMRH` (which shares `0QRKJ7`'s page) and
`Q40VJ8`'s second author.

### Question 4: read an author's page on another site?

**I recommend yes, as a small task after v1-e09-t103,** and only when the link's text is the author's name and the page names the author
in full. The tie held on every page. The gain is small: `SJ4GQG`'s 3 cards, of the coach's 9 on these sources. `RJDWNR`'s 4 cards would get
nothing, and `TAEDKX`'s and `AEQ08H`'s pages refused. I built nothing for it.

## Step 2: the year on an old role (part 5)

One author reads as the coach worded it: "Mara Quell, senior fellow at the Harbor Institute (as of 2018)". Several authors keep today's
shape, with the year after each old role: "Mara Quell and Tobin Asher (Mara Quell, senior fellow at the Harbor Institute (as of 2018);
Tobin Asher, editor at Tide News)".

| Where | What it shows |
|---|---|
| Word file | The cite with the year |
| Web card | The same cite, written by the same code |
| Terminal | No cite. The Credentials row says "Mara Quell's role is as of 2018. Check whether it is current." |
| `--json` | `credentials_as_of`, with each author and year; `credentials_undated`, with names |

* **The year is decided when the cite is written.** The stored credential never holds it. The card stores one small note beside it:
  whose role it is, and the bio's own year when it has one.
* **The age is counted to the day the article was fetched,** so a cite doesn't change from one day to the next.
* **Cards stored before this print as they did.** So does a credential that somebody edits.

## Step 3: cut-off bios and past jobs (part 4)

* **A cut-off bio** ends in "..." or in the page's own "Read more". Then the author's page is read, under today's limits: the article's own
  site, 3 pages and 15 seconds a cut. When that page fails, the cut keeps what the bio says.
* **A past role is marked "former"** by code, when the page's sentences say it is over. The author's own page wins when it states the role
  as present. The bio a reader sees wins over the page's hidden data. When the two can't be told apart, there is no credential.

## Before and after on the 238 sources

The model couldn't be called. In its place a script answered with the stored card's own credential for 61 sources, and with one made by a
simple rule for the rest. So the counts show what the new rules do to a credential, not what the model would write.

| | Counted |
|---|---|
| Sources with a credential, before and after | 91, 90 |
| Cites that changed | 40 |
| Cites with a year | 34, of which 18 are behind stored cards |
| Credentials changed | 6 |
| Sources where the model is shown more text | 4: `YZXJ3S` `Q40VJ8` `GG4EFG` `7B7RE3` |
| Eval cards where the model is shown other text | 0 |
| New pages that would be asked for | 0 beyond those already saved |

I read each changed source by hand.

* **The six credentials:** `HNYYG7` `7GE8MZ` `0QRKJ7` `0B5E0Y` `ZGBKBJ` now say "former" for a job their page gives as over. `N7H9YV` has none
  now, because its credential put a past job at the author's present workplace.
* **The 34 years:** 29 are the web article's year, 4 are a PDF's (`3TRMG9` `4JQQ3J` `5ZM47G` `9VZT68`), and one is a later year from the bio
  itself (`RKM77Z`). No stored page prints a date for a bio, so rule (c) is held by tests alone.
* **No year, and `cut` says why:** `VGW5ZK` has no date. In `6930PF` only the hidden data gives the role, and the bio on the page gives
  another, so nobody can tell which is older.
* **The other web cites with a year:** `14H3N8` `1Q9SAM` `34FA9A` `3YER68` `405Q8W` `4CCZ3T` `6W4A0F` `81K7PN` `8AXSNN` `8TYMM4` `8WNT09` `AFQ3CX`
  `BDB0ZD` `BWJ2AX` `BXBQKQ` `C9B35Y` `CH8ZYK` `HWE3EN` `KTV6W3` `PWN2X8` `QR0MQ6` `RS0Z7A` `TE678K` `W7RMHN` `XN7D57` `Y9AQRQ` `YN9SN1` `YWSE5S`
  `YZXJ3S`.

**The cite eval,** replayed offline on the code before and after:

| Set | Cards | Before | After |
|---|---|---|---|
| Golden cards | 30 | 0.880 (quals 0.731) | 0.880 (quals 0.731) |
| arXiv papers and reports | 13 | 0.931 (quals 0.769) | 0.931 (quals 0.769) |

Every answer came from a recording, so no eval card's prompt changed.

## The PM's rulings on the eight questions, 2026-12-30

1. The live look was run: 37 of 40 pages saved.
2. The search by name is dropped, with ac2, ac3 and ac4. ac1 ends with the ruling.
3. The build order is accepted. Parts 1, 2 and 3 are v1-e09-t101, t102 and t103. Parts 4 and 5 are built here.
4. Decided after step 1; my recommendation is above.
5. Two years, to the day. A date known only by its year is old after two full calendar years.
6. The coach's wording: "(as of 2018)", in the cite.
7. The PM has checked the three stored cards.
8. `debate_core.retrieval` may change.

## The proposal, as accepted at 48c9d3d

It is kept as the PM ruled on it. Where step 1 or a ruling changes it, the sections above count.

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
| `credentials-found-by-a-search-for-the-a` | DONE | `uv run pytest packages/debate_core/tests -k "cite or credential"` -> 1,732 passed, 2 expected failures that were there before |

## Acceptance criteria

| Criterion | Status | Evidence (command -> result) |
|---|---|---|
| ac1 | PASS | Met by the PM's ruling of 2026-12-30 |
| ac2, ac3, ac4 | DROPPED | Dropped by the PM's ruling of 2026-12-30, and no longer in the spec |
| ac5 | PASS | `test_credential_years.py`, `test_credential_dates.py`, `test_author_sources.py`: one day under two years, exactly two, over; year-only and month-only dates; no date; rules (a) to (f); a year after the fetch; two authors with one old role; the unverified mark. `test_cut_command.py` cuts a 2018 article and checks the terminal, the JSON and the Word file. `test_finished_web_card.py` checks the web card |
| ac6 | PASS | `test_author_sources.py`: a bio ending in "...", or in "Read more" inside or after its paragraph, has the author's page read; a page that refuses leaves the cut going. The tests that hold v1-e09-t42's limits are unchanged and pass |
| Author search checks pass | PASS | The node's command above |

**Shown failing first.** With the new functions switched off, 45 of the 66 new tests failed, each at its own assertion. Tests that say something
must *not* happen pass on such code, so I also broke 21 rules one at a time. Four breaks weren't caught at first. I added or sharpened a
case for each, and all are caught now. One of those cases found a real gap: "Read more" inside the bio's own paragraph wasn't seen.

**Checks run:**

| Check | Result |
|---|---|
| `uv run scripts/affected_tests.py` | The whole selection, 1,009 test files, so it was not run (working agreement 10) |
| Every test file that names a changed module, the card's schema or the digest guide, outside `tests/smoke` and `bucket_mode` | 2,188 passed in 31 s |
| `ruff check .`, `ruff format --check .` | Clean |
| `pyright`, whole project | 0 errors |
| `lint-imports`; `scripts/check_thin_handlers.py` | 24 contracts kept; OK |
| `uv run scripts/export_schemas.py --check` | 10 schemas up to date |
| `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_command_blocks.py --base origin/dev` | OK |

**Left to the pull request's CI:** the whole selection, with `tests/smoke`, `bucket_mode` and the slow tests. It must be green before the
merge.

## Files changed

* `application/credential_years.py` (new): which year a role is as of, and when it is printed.
* `retrieval/credential_dates.py` (new): whether a page gives a role as past, and the year a bio tells.
* `application/`: `cite_choice.py`, `citation_service.py` and `author_sources.py` use them.
* `retrieval/`: `author_notes.py` and `cite_regions.py` say when a bio is cut off, and which page a text came from.
* `domain/citation.py`, `evidence/edit_policy.py` and `packages/debate_core/schemas/`: the note stored beside a credential.
* `packages/debate_cli/`: `presenters/card_notes.py` and the README.
* `docs/guides/daily-digests.md`: one row.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 66 | 0 | about 3 |

It is over 25 because the PM listed the cases one by one, and a wrong "former" or a wrong year is a false claim in a round. Most are rows
of six tables, and 45 of them take 0.2 seconds together.

## Deviations from the spec

* **ac2, ac3 and ac4 aren't built:** dropped by the PM's ruling of 2026-12-30.
* **A past job alone doesn't send the reader to the author's page,** though the spec's description names it. No saved page helps, and the
  spec says to build only what the pages show to help.
* **Files outside the spec's packages:** `debate_core.evidence` (one line, so that an edit can't change a role's year),
  `packages/debate_core/schemas` (generated), `card_notes.py` and `docs/guides/daily-digests.md`. `debate_core.retrieval` was allowed by the
  ruling, and the spec lists it now.
* **The proposal said that no new stored field was needed. There is one,** `credentials_dated`. The rules depend on the page, which isn't
  at hand when the Word file or the web card is written.

## Decisions and assumptions

* **A date known only by its month** is old once two years have passed since that month's end.
* **A book that the bio calls forthcoming** doesn't date the bio. `YWSE5S` would have read 2022, the year of a book still to come.
* **A role that only the hidden data gives,** when the page shows another bio, has no year (`6930PF`). You asked for none where a case can't
  be told apart. I dropped the year and kept the role, and `cut` says to check it.
* **A pinned file hash in `test_export_service.py` was measured again.** Only the new note in the file's hidden data differs.

## Risks

* **Older builds.** A card with a dated role can't be read by a build from before this one, because its card format refuses keys it doesn't
  know. Update every machine that shares a store before cutting there.
* **`3TRMG9` and `3YER68`** would now print a year after a role that isn't the author's. Refusing that role is v1-e09-t101's.
* **Whether a role is past is read from English sentences by rule.** An unusual wording is left as it is, not guessed.

## Operator follow-ups

None. The live look has been run.

## Follow-up work

* **An author's page on another site,** if the PM rules yes on question 4.
* **`V04V11`:** its author's page states a post, but the bio starts without the author's name, so the tool still misses it. It is one of
  v1-e09-t103's shapes.
* **v1-e42-t10:** what students' web cuts need is at the end of section 4. The web worker has no model step for cites, so only a
  credential from a page's own data gets a year there.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted. The code and the report were read against the rulings of 2026-12-30, and they are met: two years, the six dating rules, "former" added by code, bios that are cut off, and no year inside the stored credential. Joined with dev at 4dae05f, the PM ran the fast tests of the core, the workers, the API, the command line, the evals, the docs and the scripts: 30,587 passed. Of the 109 that failed, 105 are in files that fail in the PM's container without this change too, and the other 4 ran out of disk there and pass when run again. The slow tests and `tests/smoke` were not run by the PM. The affected set was never run whole on this branch, so the pull request's CI must be green, with no required check skipped.

The PM planted 23 faults, and the tests chosen for them caught 20. The other three are gaps in the tests, not in the code, which was read and does what the rulings say: two on a revised encyclopedia entry, which shows its revision's year, and one on a year printed beside a bio that is later than the day the page was read. `v1-e09-t101` adds a test for each.

Correction on older builds: the report says that they can't read a new card that has a dated role. The PM tried it, and it is wider: dev's build of today refuses a new cite whose credential was read from the article, from a 2018 article and from a 2026 one alike. So every machine that shares a store is updated before anything is cut there with this build, and on the site the tub goes before the worker. Cards already saved are not affected.

Question 4: yes, as a small task after `v1-e09-t103`. A linked page on another site is read only when the link's text is the author's name and the page names the author in full. Profile and social sites stay out, and the limits stay at 3 pages and 15 seconds.
