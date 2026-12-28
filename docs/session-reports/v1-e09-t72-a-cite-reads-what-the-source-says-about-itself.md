# Session report: v1-e09-t72-a-cite-reads-what-the-source-says-about-itself

| | |
|---|---|
| Task | `v1-e09-t72-a-cite-reads-what-the-source-says-about-itself` — A cite reads the publication, title, authors and date a source states about itself, in encyclopedias and in PDFs |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t72-a-cite-reads-what-the-source-says-about-itself.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t72-a-cite-reads-what-the-source-says-about-itself.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t72-a-cite-reads-what-the-source-says-about-itself` |
| Session status | COMPLETE: the first piece, as ruled on 2026-12-28 |

## The PM's ruling, 2026-12-28

The proposal below (at 68829de) is accepted with these conditions. This session builds the first piece only: the rules
that read a web page. The PM files the other pieces as tasks of their own.

**The fourteen questions**

| Question | Ruling |
|---|---|
| 1 | Yes. The author line may verify an author, with the conditions under A. This replaces the part of `v1-e09-t59`'s ruling that left such a line unverified |
| 2 | Yes, with one change to condition 4, under B |
| 3 | Yes, with three more conditions, under D |
| 4 | Yes to both. Nothing is verified when two dates disagree |
| 5 | Yes, with C |
| 6 | Yes, each field only when the cover's reference and its other lines agree. In the PDF task |
| 7 | Yes, when page 1 states exactly one DOI, outside a footnote and a reference list. In the PDF task. No repository pages and no index searches |
| 8 | Yes. A marked gap is better than a wrong year |
| 9 | Yes. Only the last name after the title counts |
| 10 | No |
| 11 | Yes. When the repair saved the answer, print nothing. When both fail, print: "cite.choose gave no usable answer. The cite uses only what the page states: check its author." In the task for part 5 |
| 12 | Yes to all three, in the last task. How a cite shows two outlets is the coach's to approve, so that task asks first |
| 13 | Yes, as its own task |
| 14 | Yes to the order. The first piece takes the first three rows of the table of wrong values and the last two |

**Why question 1 has conditions.** Today's `read_author_line` was built for a line that never verifies. On made-up pages
whose metadata names nobody, it returns "Mara Quell" alone when she wrote the book under review, when a second name stands
after a bar or on the next line, and when her line belongs to another article's entry. It also returns the names of firms.

**A. The author line** verifies only when all of these hold. If one fails, the names are still used, unverified, except in a5.

* a1. The metadata names nobody, or an organization, or an account by `v1-e09-t64`'s rule, or the site, or the same people.
  "Same" is `same_person` for each name. A shared surname alone never verifies anything.
* a2. No further name stands with it: none after "|", "·", "/" or a spaced dash on its own line, no second "By" line, and
  no line under it that is only a person's name.
* a3. Under the title and before the text, nothing says somebody else wrote the article: "Reviewed by", "Review by",
  "Interview by", "As told to", "Adapted from" or "Excerpted from". "Medically reviewed by", "Fact-checked by", "Edited by",
  "Translated by" and "Photos by" do not count against it.
* a4. No heading or link that names a book review, and no typed Review whose item is by that person.
* a5. The next line does not open another article, and the line shares no box with another article's link. If either is so,
  the line is not used at all. `author_place`'s rule decides, with no second copy. This also holds for a line with the label "By".
* a6. `names_a_body` also refuses firms, universities and agencies whose names look like a person's. Whole names rather than
  single words, and none may be an author in the 43 cards or the stored sources. A name nobody thought of can still pass, and
  the module's docstring says so.
* The footnote mark after a name comes off. `v1-e09-t59`'s 14 lines stay.

**B. Names in links.** The seven conditions below, with this change: in a folder that may hold anybody (people, person,
profile, team) and with no "By" or "Authors" label, an office or role under the name is not enough by itself. It verifies only
when every name has one, and none of the names stands anywhere in the article's text outside an author bio. a3 and a5 hold here too.

**C. Co-authors.** The longer list wins only when it holds everyone the metadata names. It is verified only when every name on
it can be read and none is labelled as editor, reviewer, translator or photographer. More than one marked name with no byline
label gives no verified author.

**D. Printed dates.** The eight conditions below, and:

* d1. The day is not after the day the page was fetched.
* d2. A year, month or day in the page's own address counts as something the page states: if it disagrees, nothing is verified.
* d3. A page typed as an event, or whose line or the line before says "Hearing", "Remarks", "Delivered" or "Recorded", does not
  verify by its printed day.

**E. Also in this piece.** Part 11, the web half of part 3, part 6 whole, part 7, and the five rows of wrong values. For the row
whose publication is in another language, the page's own English statement wins. If it states none, it is left unverified.

**Limits.** No request to `cite.choose` may change, no prompt changes, and nothing is recorded. `format_cite`, the short cite,
the renderers and `cut_jobs` stay as they are (`v1-e42-t26` changes them). No commit may leave a page fully verified with an
author missing. A condition that loses a right author or date is listed for the PM and not loosened.

## Summary

The first piece is built: the rules that read what a web page prints about itself. **By the built code, web pages with all four
fields verified go from 146 to 158 of 213 stored dev sources, and from 20 to 22 of 27 golden cards.** The second set stays at 12 of
13. No field is newly verified and wrong, and no right value is lost. No request to `cite.choose` changes, no prompt changed,
and nothing was recorded.

**You expected 160 and 23.** Condition a1 stops one dev page and one golden card, whose metadata names a group of unexplained
letters. The third page no longer verifies because its verified author was wrong.

Replayed at no cost, the golden cards score **0.877, against 0.856**, and the second set 0.931 as before. Integrity is 0 on both.

**Please look first at** "Right values a condition stopped" and "Two new finds". Both finds are golden cards that verify a wrong or a
missing author today. Fixing either changes that card's request, so I left them.

## What was built, and the counts

The built code ran on the 253 dev snapshots and the 43 cards, offline, before the model step. "Before" is the branch's first commit.

| All four fields verified | Before | Expected | Built |
|---|---|---|---|
| Dev web pages | 146 of 213 | 160 | **158** |
| Dev PDFs | 3 of 38 | 3 | 3 |
| Golden cards, web pages | 20 of 27 | 23 | **22** |
| Golden cards, PDFs | 0 of 3 | 0 | 0 |
| Second set | 12 of 13 | 12 | 12 |
| Requests to `cite.choose` that change, of the 43 cards | – | 0 | **0** |

**Newly verified in all four fields (13 snapshots, 12 articles):** 01M7V43X0F3ZX2ABNWV5QEM9NJ, 01M7VXJV45939VENKNPZTE678K,
01M7VXKTWH0XGQA022P6TX2BWX, 01MA6JE1QZVVKPMYCKCP4VWHAE, 01MA6JJZ5W003Z8VSYT5X7P0NB, 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots),
01MADYNYCQAN4CPFDRMWBXS5Q4, 01MAGYDG2R7F9NXAM4Z32QM3WG, 01MAGZ6ZR98T1SEZFRBNQ40VJ8, 01MAGZE3M95KWCQ8CX8T1P19MY,
01MATAETMVCPCC6GB1QPEZZJB5 and 01MAWH3S4Q4VK065ZZXM87STB1. Cards: ld-006 and ld-017.

### What each rule adds

| Rule | A field newly verified on |
|---|---|
| A, the author line | 01M7V43X0F3ZX2ABNWV5QEM9NJ (ld-006), 01M7VXJV45939VENKNPZTE678K (ld-017), 01M7VXKTWH0XGQA022P6TX2BWX, 01MADYNYCQAN4CPFDRMWBXS5Q4, 01MATAETMVCPCC6GB1QPEZZJB5, 01MADYW6ESJWR6JF36E6H9RT6D |
| B, names in links | 01M9YJNJ2DB10H1MKCM3V04V11, 01MA6JE1QZVVKPMYCKCP4VWHAE, 01MA6JJZ5W003Z8VSYT5X7P0NB, 01MAT07GBTVTN25CRKFHC9B35Y, 01MAWH3S4Q4VK065ZZXM87STB1 |
| C, co-authors | The longer list on 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots), 01MAGZ6ZR98T1SEZFRBNQ40VJ8 and 01MATA4E12WV76HNK1TGFE970J. One string split in two on 01MADY03F0E2RN3HC8S11FWVA1 |
| D, printed dates | 01MA6JJZ5W003Z8VSYT5X7P0NB, 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots), 01MAGYDG2R7F9NXAM4Z32QM3WG, 01MAGZ6ZR98T1SEZFRBNQ40VJ8, 01MAGZE3M95KWCQ8CX8T1P19MY, 01MAR5KZT7F0NKFFT23VYYERM6, 01MA370S5D08M5ZCKZYAWWC019 |
| Part 7, the site's name | 01MAT071Z7NW2094P5EQJBSPYW. As marked guesses: 01M7VXJ6ZK50QYCRWQPNFH6X6Q (ld-013), 01M8ATMWSN8ZT8318811HWY47W (pf-035), 01M8ATMZXPVK3P098W96ZMDFXK, 01MADYW6ESJWR6JF36E6H9RT6D, 01MADZ4P5ND2J2QHRPDNR31YNQ |

01MA370S5D08M5ZCKZYAWWC019 is the page that offers several links for one DOI. The day is the work's own. Its author and title are still the link
service's, a row of your table that this piece does not take, and its cite is not fully verified.

### Right values a condition stopped

I loosened none of these.

| Source | The prototype verified | What stops it |
|---|---|---|
| 01M7V467T0X8W9DTY477FYQ39D | The author | a1: the metadata's author is a few letters that nothing on the page explains |
| policy-002 | The author | a1: the same |
| 01M8ATMZXPVK3P098W96ZMDFXK, 01MADZ4P5ND2J2QHRPDNR31YNQ | The author | a4: the site's menu links to its book reviews. The condition reads the whole page, as ruled |
| 01MAT9S0R87RKPSQH3EXAFQ3CX | The author | a2: two "By" lines, the first "by" the site's account |

The names are still used, marked. No date the prototype verified is lost.

**For your ruling, if you want a4's two back:** count only a book review heading or link in the article's own column. I have not tried it.

### When two dates disagree

* **The printed day is now shown, marked,** on 01MAGYHCNZJ02J1E28SMRKM77Z, 01MAGYHXPD7BTMQ1SMMFY9AQRQ and
  01MAWH3VRMH9NQ64XSCPQR0MQ6. Before, the cite had the wrong day.
* **The machine's day stays, marked,** on 01MAT071Z7NW2094P5EQJBSPYW, whose printed day is its last update.
* **Four stay verified and right:** the ones in the proposal's last row, with an issue's month or a submission day beside the publication day.
* **A printed day against a verified one:** on about 93 pages with both, they agree on every one.

### Months, years and upload folders

* **A tag's year or month replaces a later guess,** marked: 01MA3724C4G7K6EMXFNE4B0HJP, 01MA37790ZJTF94S22J1HBYWBH,
  01MA377M7M4WRRMGS3BKASGGZ8, 01MAGZ3WQ6DB0EY03AE4RR5PYT and 01MAGZ2YQ4DG0K4NV1DM7S5JSE.
* **Today's day is gone** from the six sources of part 11, in what `cite.choose` is offered too. On 01MAT07GBTVTN25CRKFHC9B35Y a day that
  reads two ways gives way to its month.

### The five rows of wrong values

| Source | Now |
|---|---|
| 01MADYJ6A85H3681V6VW343XZK | The two writers it prints, marked |
| 01MASYJ259TBDS668Z9ENGT9XH | The two writers it prints, verified |
| 01MAT07847390EQ94WK181K7PN | The guest writer, verified |
| 01M7VXJV45939VENKNPZTE678K (ld-017) | The page's own English statement of its publication |
| 01M7VXKTWH0XGQA022P6TX2BWX | The dash is off the publication, so its name comes off the title |

The same rules also corrected 01M7V43C17K69YTYVZ9XEDXFCJ, a second "staff reporter", and took a trailing bar off the publication of
01MAT9QZKMBFB3KTA2A7TYVZB3, 01MAT9S0R87RKPSQH3EXAFQ3CX and 01MATAG1HT7DFN7F572M2868P4. 01MA3A916MYBG96VD147VGW5ZK, the commission, lists its members, marked, as you ruled.

### Checked by hand

I read every newly verified field against its page's own lines. **None is wrong.** Two verified authors are gone: 01MA3A916MYBG96VD147VGW5ZK, named in the proposal, and
01MADYJ6A85H3681V6VW343XZK, which was wrong.

### Two new finds

Both are verified and wrong today, both were so before this task, and neither is in the proposal's table.

| Card | What is wrong | Why I left it |
|---|---|---|
| pf-024 (01M8ATKK1SN2QFC9R7YW970R26) | The metadata's author is verified. The page prints another writer, with no space after "By", so no rule reads the line | Reading it changes the card's request |
| pf-027 (01M8ATKYFZC1DQ6EMJPGCH8ZYK) | The structured data names one writer and the page's tags name two. **The cite is fully verified with an author missing** | The same |

Each needs one recording by the operator, about a cent by the estimate in the proposal.

### What can still go wrong

* A firm that is not on a6's list, and whose name looks like a person's, passes for one.
* Another article's entry under the title is not seen when its link has fewer than four words (part 10).
* A plain digit after a name, as a footnote mark, leaves the whole line unread.
* A date from Crossref is not compared with the printed day, and a verified date for machines is not compared with the address.

## Proposal (as it stood at 68829de)

### How it was measured

* **Sources:** every stored dev source (253 snapshots: 213 web pages, 38 PDFs, 2 pasted texts) and `v1-e09-t42`'s 43 cards
  (38 web pages, 5 PDFs). I replayed them offline with the network blocked, saved Crossref answers and saved abstract pages.
* **Rules:** each one below marked "tried" ran as a prototype outside the repository, over all of these. The others are
  marked "read by eye".
* **Held-out cards:** I used their stored pages, and opened no label, score or answer of theirs. Three saved repair requests
  turned out to belong to held-out cards; a script discarded them by address before their problems were read.
* **Faults** were reproduced on made-up pages and PDFs unless the text says otherwise.
* **Ids** are those of the dev store's articles. One article can have two snapshots, and both are counted.

| All four fields verified | Now | With the web rules below |
|---|---|---|
| Dev web pages | 146 of 213 | 160 |
| Dev web pages that have a card | 93 of 137 | 102 |
| Dev PDFs | 3 of 38 | 3 (see part 2 for what covers and DOIs could add) |
| Golden cards, web pages | 20 of 27 | 23 |
| Golden cards, PDFs | 0 of 3 | 0 |
| Second set | 12 of 13 | 12 |

### What confirms a cite most often, in order

| Order | Rule | Part | Dev sources that become fully verified | Web | Command line |
|---|---|---|---|---|---|
| 1 | The author line under the title counts | new | 6 | Yes | Yes |
| 2 | A cover sheet states the cite | 2 | up to 9 PDFs, by eye | Yes | Yes |
| 3 | A date printed with the title | 12 | 5, and 1 more together with rule 4 | Yes | Yes |
| 4 | Names in links under the title | 12 | 2, and 1 more together with rule 3 | Yes | Yes |
| 5 | A DOI on a PDF's first page | 2 | up to 4 more PDFs, by eye | Yes | Yes |
| 6 | The site's name after the title | 7 | 0 (1 publication gained) | Yes | Yes |
| – | Corrections, which verify nothing new | 3, 6, 8, 11 | 0 | Yes | Yes |
| – | `cite.choose`'s failures | 5 | 0 | No | Yes |

The web worker is built with Crossref but without the reader of saved cite pages. So, by my reading of its code, it
**cannot read an arXiv paper's abstract page**, and a paper's PDF or HTML copy cannot get a confirmed cite there. The command line
does read that page (question 13).

### New: the author line under the title

* **What the pages state:** "By" and a full name under the title.
* **Today:** `read_author_line` reads it, but `credit_the_author_line` returns at once when the cite has no author. When the
  metadata names somebody else, the line wins and stays unverified.
* **Rule (tried):** the line's names are the authors when the metadata names nobody. They are **verified** when the metadata
  names nobody, names only an organization or something that is no person, or has a tag that names the same person. They stay
  unverified when the metadata names a different person.
* **Gains an author:** 01M7VXKTWH0XGQA022P6TX2BWX, 01M8ATMZXPVK3P098W96ZMDFXK, 01MADYW6ESJWR6JF36E6H9RT6D and
  01MATAETMVCPCC6GB1QPEZZJB5.
* **Becomes verified, same name as today:** 01M7V43X0F3ZX2ABNWV5QEM9NJ, 01M7V467T0X8W9DTY477FYQ39D,
  01M7VXJV45939VENKNPZTE678K, 01MADYNYCQAN4CPFDRMWBXS5Q4, and the golden cards ld-006, ld-017 and policy-002.
* **Stays unverified:** 01MA6JC41YQ8S0NR0WZTZ0VV5S and 01MAR5JB1DYCB70YWW8WV6JXPA, whose metadata names another person.
* **Risk:** on the 42 sources that have both a readable line and a verified author, the line names the same people on 40, more
  people on 2 (part 8, where the line is right), and different people on none. One small fix comes with it: a footnote mark
  after a name ("*") must come off, or 01M7VXKTWH0XGQA022P6TX2BWX prints it.
* **Two of these sources hold another fault.** 01M7VXJV45939VENKNPZTE678K (and ld-017) has its publication in Chinese on an English-language
  page, and 01M7VXKTWH0XGQA022P6TX2BWX's ends in a dash. Both are verified today, and this rule would make their whole cite verified. Fix them
  in the same piece.
* **Changes `v1-e09-t59`'s ruling**, which left such a line unverified, so it needs yours.

### Part 12, first half: two dates that disagree

**Reproduced.** On a made-up page that prints "April 15, 2019" and has a tag reading "1/18/2023 1:21:08 AM", the harvester
refuses the tag, but the date library reads it. The cite says January 18, 2023, unverified. The library also swaps day and
month in this form: "4/8/2016" becomes August 4.

**Stored pages whose two dates disagree today: 13 dev snapshots, 12 articles. None of the 43 cards.**

| Kind | Sources | Which date the cite took |
|---|---|---|
| The part 12 shape: a refused form, months later than the printed day | 01MAGYHCNZJ02J1E28SMRKM77Z, 01MAGYHXPD7BTMQ1SMMFY9AQRQ, 01MAWH3VRMH9NQ64XSCPQR0MQ6 | The machine's, wrong, unverified |
| A refused form that means the printed day, read with day and month swapped | 01MAGYDG2R7F9NXAM4Z32QM3WG, 01MAGZE3M95KWCQ8CX8T1P19MY | The machine's, wrong, unverified |
| The printed day is the last update, and the machine's is the publication | 01MAT071Z7NW2094P5EQJBSPYW | The machine's, right, unverified |
| The page's record was created some days before the printed day | 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots), 01MAGZ6ZR98T1SEZFRBNQ40VJ8 | The printed day, unverified |
| An issue's month or a submission day beside the publication day | 01M9VT6DWTPSW5QHGDYCAD3XKN, 01M9VT6DWW52S90HPVZ4548NF2, 01M9YJKRFW519PMJ8ZGQX9VZC2, 01MA370S58C3N0JFKPP0H0WY02 | The publication day, verified, right |

**When a printed date may verify by itself (tried).** All of these must hold:

1. It is on a line of the page's own column, at most two lines above the title or ten below it, before the article's text and
   before any other article's title.
2. The line holds one whole day with the month in words, or a year-month-day date. Besides it, the line may hold only a weekday,
   a time, a reading time, "Published", "Posted", "Released" or "Date", or "By" and the authors.
3. The label is not "Updated", "Modified", "Transcript", "Event" or "Since", on that line or the one before.
4. Only one such day is printed there.
5. Nothing the page states for machines as its publication disagrees, in either reading of day and month. A record's creation
   day does not count as such a statement.
6. The day is not the page's stated last change.
7. Above the title, it is not the day the page was fetched. Some mastheads print today's date.
8. The page is not a paper's HTML copy on arXiv, which prints the day it was built.

**What the cite shows when two dates disagree.** Nothing is verified, as the PM recommends. The cite shows the printed day when
the machine's is in a refused form, and the machine's day otherwise. That gives the right day, marked, on the first two rows
above, and keeps the right one on the third. I found no rule that could safely say which date is the article's own.

**Gains a verified date:** 01MA6JJZ5W003Z8VSYT5X7P0NB, 01MAR5KZT7F0NKFFT23VYYERM6, 01MAGYDG2R7F9NXAM4Z32QM3WG,
01MAGZE3M95KWCQ8CX8T1P19MY, 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots) and 01MAGZ6ZR98T1SEZFRBNQ40VJ8.

**Risk:** where a page has both a verified date and such a printed line, the two agree on 94 of 94. Conditions 7 and 8
come from two dangers I found: the prototype took today's date from a made-up masthead, and one arXiv page prints the day it was built, 01MADY21ZXV76WAJ3DVCYMA93S.
Conditions 3 (the line before), 7 and 8 were not run again as one rule, so the build must repeat the count.

### Part 12, second half: authors in plain links

**Reproduced:** a made-up page with two names under its title, each linked to a page about the writer, gives no author today.

**When links under the title are the byline (tried).** All of these must hold:

1. They stand under the title in the page's own column, before the text, by the same limits as the author line.
2. The line holds nothing but those links, joined by "and" or commas, with "By" or a title such as "Dr" allowed.
3. Each link's text reads as a person's full name, and its address is on the same site and ends in that surname.
4. The address has a folder for writers (author, by, contributor, writer, staff, columnist, reporter, bio, expert). A folder that
   may hold anybody (people, person, profile, team) counts only under an "Authors" or "By" label, or when the next line is an
   office or role.
5. No name in the list lacks such a link, and the list does not end in "and".
6. The surname is in neither the title nor the first paragraphs. A person the story is about is in both.
7. The line above is no other label ("Reviewed by", "Photos by", "Topics"), and the next line is no link to another article.

| Made-up page | Result |
|---|---|
| Two writers' links under the date | Both names |
| A menu of writers, above or under the title | Nobody |
| A topic link to a person | Nobody |
| A person among other topics | Nobody |
| A related story's writer, below or above its link | Nobody |
| Share links, on another site or this one | Nobody |
| "Reviewed by" or "Photos by" and a linked name | Nobody |
| A second name with no link | Nobody |

**Gains an author:** 01M9YJNJ2DB10H1MKCM3V04V11, 01MA6JE1QZVVKPMYCKCP4VWHAE, 01MA6JJZ5W003Z8VSYT5X7P0NB,
01MAT07GBTVTN25CRKFHC9B35Y and 01MAWH3S4Q4VK065ZZXM87STB1.

**Risk:** on the 33 stored sources where the rule reads names and the author is already verified, it names the same people on 30,
more on 3 (part 8, where it is right), and different people on none. My first version was not safe. It verified one of two
authors on 01MASYHYZCMCV9Z19ZDM80ADXY and 01MAGZ8QKBXFQKRVKZBXQYQXKD, and on made-up pages it took a person who was a topic, a related story's
writer and a reviewer. Conditions 4 to 7 come from those. What is left is a topic link with a role printed under it, to somebody the
article's opening never names. I found none.

**A name with no link, "By" or mark must never verify.** I tried that too: on the 64 dev sources with a verified author and such a
line, it gave something else on 11 (mostly button texts, such as a share label) and only some of the authors on 6.

### Part 2: PDFs

**What the first pages of the 35 unverified PDFs state (read by eye):**

| What is there | Sources |
|---|---|
| A repository's cover sheet with a recommended citation (5) | 01MA370S5B0F2876297N9VZT68, 01MA372NNAMTBM7ERFAZ1ZRQYX, 01MA7HK4B9DENEN8VVFMVGAEZP, 01MAT9GKMXP7FYTS68R8TFF7SN, 01MATERZ0Q1Y2FY4AZTR99Q62P |
| Another repository's cover with the paper's own reference (3) | 01MA376Z08DXRTC67QWRJJTYTK, 01MAGYB3PMXMZASA6A5QWJTER0, 01MAT9XMGC39PHA3J099E7STWK |
| An archive's cover with title, author and source (1) | 01MATA54ZW11FWK7NJSSFEVV0S |
| The work's own DOI, and no cover (4) | 01MADZ187HWW0YJ6Z351HFV4DD, 01MAGZBMHAP2MW1VSVKR25NJWH, 01MATA3T28ZEJ0ZAP247EC61D9, 01MATETFQ7KXHEV1D2Z2MZDQ5V |
| The publisher's own reference to the chapter (1) | 01MAT9PZB3VWMWETTYQC5ZJR30 |
| Neither: a title and authors at most (21) | The rest: reports, theses, memos, working papers and journal articles without a cover |

**Reproduced:** a made-up PDF with a cover sheet gets its author and title from the file's properties, no publication, and the
file's creation month as its date. A DOI printed on page 1 is not read. "Microsoft Word - Tides final.docx" becomes the title.

| What could verify a field | Needs from outside | Dev PDFs it reaches | Chance of a wrong value |
|---|---|---|---|
| **The cover sheet** | Nothing | 9 | Low. The repository printed it for this file. Reading it wrongly is the risk, so a field counts only when the reference and the cover's own lines agree |
| **A DOI on page 1, confirmed by Crossref** | One Crossref lookup, which the web has too | 5 (one also has a cover) | Low, if Crossref's title is the page's title and one of its surnames is on page 1. Without that check, a DOI of a work the paper cites would pass |
| **The repository's own page for the paper** | One more page fetched and saved, and new wiring on the web | About 12, of which 8 have a cover | Low, but a site may refuse the fetch |
| **A scholarly index searched by title and authors** | A new kind of request, to a new service or endpoint | Unknown | Highest: a working paper and its journal version share a title and authors and differ in date and publication |
| **The file's properties** | – | – | Never |

**Recommended:** the cover sheet, then the DOI. Leave the other two. A file-name title ("Microsoft Word - ...", "....indb") is dropped:
01MA6K8HAZ9DRPSCSFPE7Z7X09, 01MA7G72D2Q0NDXAWNKHPR8MN7 and 01MAT9JWSS2GTPE7VBAF0WQK0T.

**Not known yet:** none of the five DOIs is in the saved Crossref answers, and I made no request. One has a prefix that may not be
Crossref's. On two covers (01MA7HK4B9DENEN8VVFMVGAEZP, 01MATERZ0Q1Y2FY4AZTR99Q62P) the publication is an essay or working-paper series and will be harder to read,
so 7 of the 9 is the safer count.

### Part 3: a date that is only the upload's

| Where the date of the 38 dev PDFs came from | Count | Year right | Year wrong | Page 1 does not say |
|---|---|---|---|---|
| The file's creation month | 18 | 4 | **12** | 2 |
| The upload folder in the address | 8 | 4 | 2 | 2 |
| A month on page 1 | 7 | 6 | 1 | 0 |
| arXiv or Crossref | 4 | – | – | – |
| None | 1 | – | – | – |

* **Rule:** the creation date never reaches a cite. The folder's month is used only when page 1 states the same year; otherwise
  the date is left out and the gap is marked, as `v1-e42-t26` does. A cover's year comes first.
* **What it costs:** four creation dates have the right year. The opening text states that year on all four, so reading it better
  brings them back.
* **The wrong one from page 1,** 01MA7GC62HT7FZFW1VZ66CH05K, is a date inside a footnote. Reproduced on a made-up PDF. A page-1
  date should stand on a line of its own, at the end of the byline or publisher's line, or after a date label.
* **The same fault on web pages:** on 01MA3724C4G7K6EMXFNE4B0HJP, 01MA37790ZJTF94S22J1HBYWBH, 01MA377M7M4WRRMGS3BKASGGZ8,
  01MAGZ3WQ6DB0EY03AE4RR5PYT and 01MAGZ2YQ4DG0K4NV1DM7S5JSE a tag states only the year or month, and the library's guess is a later day. The same year or month is
  printed on each page. Rule: use the tag's year or month, at that precision, when the page prints it too.
* **Risk:** this only removes dates or makes them less exact. None becomes verified by it.

### Part 11: a month becomes today's day

* **Reproduced** with "2016/04", "2016-04" and `<time datetime="2016-04">`: each gets the day on which the library runs.
* **Six stored sources, not three.** Beside the spec's, 01M9HS88XEMZ12JD0NT8DTF12T, 01M9YJNAW0ZY1ABM7Q1JD7RFWT and
  01MAGZ4VZMN1C2PZ50AWYWSE5S. On all six the cite's own date is right, from Crossref or a tag. The false day only reaches the list that
  `cite.choose` picks from. A page whose only date is a month would print it.
* **Rule (tried):** keep the library's day only when the page states that very day in a form that reads one way. Otherwise keep the
  month the page states, or nothing. This closes part 12's refused form too.
* **What else it changes:** the library's date is dropped on 12 dev sources: these six, the five wrong ones in part 12's table, and
  01MAT07GBTVTN25CRKFHC9B35Y, whose only date can be read two ways. None of the 43 cards changes.
* **Risk:** none. It only removes dates.

### Part 8: a co-author left out

* **Reproduced.** Where each writer has an element of their own marked as author, the byline reader stops at the first. Where one element
  holds both, it reads both.
* **Stored with one of two authors, verified:** 01MA7GAFV4ZRZ1FTWD4MYZXJ3S (two snapshots) and 01MAGZ6ZR98T1SEZFRBNQ40VJ8.
* **Related:** 01MA3A916MYBG96VD147VGW5ZK is a commission's report, and one member of many is its verified author.
  01MATA4E12WV76HNK1TGFE970J is an interview and belongs to `v1-e09-t80`.
* **The forum post read from a mirror** is 01MATEP04Y40BAYNAPP1RDNJRR, if I matched the spec's description rightly. The reader did not stop early there. The
  byline shows one name. The second person appears only as a topic link and as "one of us" in the text, so no safe rule reads them.
* **Rule:** take every marked name on the byline's own lines. When the author line or linked byline (above) names everyone the
  metadata names and more, the longer list is the author. When a byline shows a further name that cannot be read, the author stays
  unverified. More than one marked name with no byline label, as on the commission's cover, gives no verified author.
* **It must be built before or with the date rule.** Otherwise these three snapshots become fully verified with an author missing.
* **Risk:** a longer list could take in a photographer or editor. The person-name, place and label conditions guard against that.

### Part 4: pages with nothing verified

* **The three cards are, as best I can match them,** 01MAT9HSXPC22YRJBBF4XQ2J4F, 01MAT9ZAJEXVNSRSZNGDAEQ08H and 01MATEQBMJ6PE39W8881CBS5W3. The
  fourth page has the shape of 01M8ATMQ19QZYM346C2SB7S0WE and pf-033.
* **What they state:** a title and a name as plain lines, with no tag, no "By" and no link. One is a word processor's export with an empty
  `<title>`. One is a talk whose speaker stands in capitals. One prints "(year) name" and its journal in brackets. The fourth is a transcript.
* **What could read them:** only the plain line that failed above. Nothing should verify them by code alone.
* **An author `cite.choose` names, found by code as the page's byline:** I recommend no. Where `v1-e09-t71`'s rule finds a name in its
  own place, code already reads it without the model. On these pages it finds none. The web never asks, so students would gain nothing.
* **Also with nothing verified:** three arXiv HTML copies whose abstract page is not saved here, two chapters of books, one entry of a
  tracker, two magazine pages, one encyclopedia entry and one university page. The rules above reach the magazine pages and the tracker in part.

### Part 5: why `cite.choose` fails so often

**Counted on the 43 cards' recordings,** the only ones on this Mac that keep the kind. The 23 repairs outside the held-out cards:

| Version | Kind | Repairs |
|---|---|---|
| 1.0.0 | The answer did not call the tool | 8 |
| 1.0.0 | Credentials not in the passages shown | 8 |
| 1.0.0 | A list too long | 1 |
| **1.1.0** | **Credentials the page does not say of that author** | **5** |
| **1.1.0** | **The answer did not call the tool** | **1** |

* **The coach's cuts keep no kind.** The usage log has counts only. Inside cuts on 2026-12-26, 29 of 46 first answers of 1.1.0 needed a
  repair, against 6 of 53 calls the day before, most of them on these cards. So the recordings may not show the usual cause.
* **No read-only command can recover it,** because nothing saved the kind. I stop there on this part, as told.
* **Recommended now, with no model call:** log the kind and the field, never the words. Print nothing when the repair saved the answer.
  When both answers fail, print "cite.choose: no usable answer; the cite uses what the page states" or the PM's wording.
* **Later:** choose a fix from one batch of real cuts. Each repair costs about $0.005.
* **Risk:** none. No value changes.

### Part 6: two small fixes

* **The marker.** Reproduced with a structured-data address ending "#webpage". Five dev sources (01M8ATJC5DD6BV3YMD92PQ1PJ1,
  01MADYNYCQAN4CPFDRMWBXS5Q4, 01MAT9QZKMBFB3KTA2A7TYVZB3, 01MAT9S0R87RKPSQH3EXAFQ3CX, 01MATAG1HT7DFN7F572M2868P4) and one card, pf-021.
  The address in the `cite.choose` request has no marker, so no request changes.
* **Two authors in one string.** Reproduced with "and" and with a comma. Five dev PDFs. The rule as written splits three
  (01MA7HK4B9DENEN8VVFMVGAEZP, 01MADZ187HWW0YJ6Z351HFV4DD, 01MAT9GKMXP7FYTS68R8TFF7SN). On 01MA7GC62HT7FZFW1VZ66CH05K and
  01MADYMEE09G9V0XXTQES6Z6VW the string ends in "/" and the institution, so it stays whole. On one of the three the properties' order is not
  the cover's, and the cover should win.
* **A web page does it too:** 01MADY03F0E2RN3HC8S11FWVA1's structured data gives two people as one name, and it is verified.
* **Risk:** a body with "and" in its name. Every part must read as a person's name.

### Part 7: the site's name on a title

* **Reproduced:** `Title | Site` with no stated publication keeps the name on the title when the title comes from `<title>`.
* **The name alone must never verify.** On 97 stored sources with a publication and a name after the title, that name differs from the
  publication on 28. Mostly it is the publisher's platform, not the journal. On a blog it was the author, and on a few it is a short form.
* **Rule (tried):** what follows the page's own title after a bar, dot or spaced dash is the publication. It is verified only when the header or
  copyright line gives the same name, as in `v1-e09-t82`. Alone it is an unverified guess. Either way it comes off the title.
* **Risk:** where header or copyright line agreed with it, the name was the page's publication on 29 of 29.
* **Gains:** verified, 01MAT071Z7NW2094P5EQJBSPYW. As a guess, 01M7VXJ6ZK50QYCRWQPNFH6X6Q, 01M8ATMWSN8ZT8318811HWY47W,
  01M8ATMZXPVK3P098W96ZMDFXK, 01MADYW6ESJWR6JF36E6H9RT6D, 01MADZ4P5ND2J2QHRPDNR31YNQ and the cards ld-013 and pf-035.
  01MAGYJMFDCEYE56CT9XC8P84P has two names after its title; only the last should count.

### Part 9: a story from another outlet

* **Stored with the shape: 2 dev sources, none of the 43 cards.** 01MAWH3PKRTNMQJDNEMSHY8X6Q gives the network in brackets after the name.
  01MADYJ6A85H3681V6VW343XZK gives it after the last name and a comma.
* **Reproduced:** the cite names the station alone. Also, with the byline in a marked element, the brackets stay in the author's name.
* **Rule:** what follows the names in brackets, or after the last comma, is the source outlet when it is an organization's name and is not the site's own. The
  cite shows both: the station as the publication and "from" the network after it. The network is shown and never decides verification.
* **Risk:** a writer's employer or place in brackets. It would read as an outlet, so I would accept only capitals of two to five letters or a
  name that reads as a body, and never verify it.

### Part 10: two author shapes left open

Both reproduced on made-up pages: another article's writer becomes a verified author.

* **First: the name on its own line above the link.** It can be closed at less cost than `v1-e09-t71` found. Refuse such a name **unless its line
  has a label** ("By", "Contributors:"). By my prototype, every stored author that rests on the byline alone and stands above such a link has a label,
  01MA7H2VMHB9EPAQNVMQC5ZYCP included, and case-04 is not touched. At most policy-015's request changes.
* **Second: a link of fewer than four words that is no heading.** It looks like a link to the page's own section. Closing it changes pf-021's request.
* **Recommended:** close the first. Leave the second until a real page shows it.

### Wrong values that are verified today

I found these on the way. They are outside parts 2 to 12, or only touch them.

| Sources | What is verified and wrong |
|---|---|
| 01MADYJ6A85H3681V6VW343XZK | The author is a news service's account. The page prints two writers |
| 01MASYJ259TBDS668Z9ENGT9XH | The author is "staff reporter" with the paper's name. The page prints two writers |
| 01MAT07847390EQ94WK181K7PN | The author is the publishing institute. The page prints a guest writer |
| 01MA370S5D08M5ZCKZYAWWC019 | A page that offers several links for one DOI. Author and title are the link service's |
| 01M8ATJC5DD6BV3YMD92PQ1PJ1, pf-021 | The title ends in " - The", as the page's own tag does |
| 01M7VXJV45939VENKNPZTE678K, ld-017 | The publication is in Chinese for an English-language page |
| 01M7VXKTWH0XGQA022P6TX2BWX | The publication ends in a dash, so it stays on the title |

### Which pieces change a `cite.choose` request

| Piece | Cards of the 43 whose request changes | Cost |
|---|---|---|
| Author line, links, co-authors, printed dates, parts 3, 6, 7, 9 and 11 | None expected, if the names are applied after the list is made, as `v1-e09-t59` does | $0 |
| Part 2, covers and DOIs | None seen on the PDFs I opened; pf-014 and ld-007 to be checked when built | $0 |
| Part 10, first shape | At most policy-015 | About $0.003, or $0.01 with a repair |
| Part 10, second shape | pf-021 | The same |
| Part 5, only if a new prompt version follows | All 43 | About $0.17, as `v1-e09-t42`'s did |

**The budget guard holds more than is spent.** At this model's prices and 2,048 output tokens, it would hold about $0.015 for one call and
$0.03 with its repair: about $1.25 for all 43. I worked these out from the pricing file and did not run the guard. The build must confirm each "none" by comparing
requests before anything is recorded.

### Recommended split

1. **Authors and dates a web page prints:** the author line, linked names, co-authors, printed dates, part 11, the web half of part 3, part 6 and part 7.
   Built first. It helps students at once, and part 8 must ship with the dates.
2. **PDFs:** cover sheets, a DOI on page 1, and the PDF half of part 3.
3. **`cite.choose`'s line and its logged kinds:** part 5. Small, and independent of the others.
4. **Two outlets, and part 10's first shape:** last.

Part 4 needs no build of its own.

### Questions for the PM

1. **May the author line under the title verify an author** when the metadata names nobody, names no person, or agrees with it? *Recommended: yes.*
   This changes `v1-e09-t59`'s ruling.
2. **May names in links under the title verify,** under the seven conditions? *Recommended: yes.*
3. **May a date printed with the title verify by itself,** under the eight conditions? *Recommended: yes.*
4. **When two dates disagree, is nothing verified,** and does the cite show the printed day if the machine's form is refused, and the machine's
   otherwise? *Recommended: yes to both.*
5. **When a byline shows more names than the metadata, does the longer list win?** *Recommended: yes, and verified only when every name on it can be read.*
6. **May a repository's cover sheet verify** a PDF's title, authors, year and publication? *Recommended: yes, each field only when the cover's reference and its other lines agree.*
7. **May a DOI on page 1 verify through Crossref,** when Crossref's title is the page's and a surname matches? *Recommended: yes. No repository pages and no index searches for now.*
8. **Is a PDF's creation date never used, and a folder's month only when page 1 states the same year?** *Recommended: yes, although some cites then show no date.*
9. **Does a name after the title count as the publication** only when the header or copyright line agrees, and otherwise as a marked guess? *Recommended: yes.*
10. **Should an author `cite.choose` names ever be verified by code?** *Recommended: no.*
11. **For part 5, log the kinds first and fix the prompt after one batch of real cuts?** *Recommended: yes. Please also give the line's wording.*
12. **For parts 9 and 10,** show "from" the network after the station, close only part 10's first shape, and split "/institution" off a PDF's authors? *Recommended: yes to all three.*
13. **Should the web read an arXiv paper's abstract page,** as the command line does? *Recommended: yes, as its own task: it needs a fetch and a place to save the page.*
14. **Is the four-way split right, with the web page rules first, and who takes the table of wrong values?** *Recommended: yes, with the first three rows and the last two of the table in the first piece.*

**What I would read on the coach's two pages.** For the dates: whether the line beside the printed day says "Updated", and whether the page
states a last change. For the links: which folder the writers' addresses use, and whether a role stands under each name. If the folder is a general one with no label or role,
condition 4 leaves the author unread.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-cite-reads-what-the-source-says-about` | DONE | The authors are complete by themselves at 7186f6e, so that commit can merge alone |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The proposal below the counts, ruled on 2026-12-28 |
| ac3 | PASS | `test_dates_a_page_prints.py` → 88 passed. The tables on folders, tags and months failed before the code |
| ac5 | PASS | The counts above, by replay: 0 newly wrong, 0 right values lost, 0 of 43 requests changed. `run_cite_eval.py --model-mode replay` → golden 0.877, second set 0.931, integrity 0 |
| ac6 | PASS | `test_an_address_and_a_sites_name.py` and `test_page_metadata_readers.py` → 15 and 30 passed. Red first: the address and three PDF cases |
| ac7 | PASS | `test_authors_a_page_prints.py` → 123 passed. Red first: 78 failed, 46 passed |
| ac8 | PASS | `test_dates_a_page_prints.py`, each condition of D alone. Red first: 42 failed, 37 passed |
| ac9 | PASS | `test_an_address_and_a_sites_name.py`, and the wrong values in `test_authors_a_page_prints.py`. Red first: 8 failed for the address and the site's name |
| Node: cite fields from the source checks pass | PASS | `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "cite or citation or pdf_metadata"` → 1,713 passed, 2 expected failures, 19 s |

ac2 and ac4 moved to later tasks with their parts.

**Each condition was also broken on purpose:** 38 changes to the code, one at a time. 35 were caught at once. Three were not, so I changed those
test pages, and now all 38 are caught, each by an assertion and none by a crash. The address-month rule came after that run and has only its own red run.

**Other checks:** the affected set, once (`scripts/affected_tests.py --run --slow`) → 11,111 passed in 472 s and 59 slow tests passed in 64 s, at the last change of code. After it only
two module docstrings were refilled, and the four test files above passed again. `ruff check`, `ruff format --check`, `pyright` on the whole project (0 errors), `lint-imports` (24
kept, 0 broken), `scripts/validate_specs.py`, `scripts/check_links.py`, `scripts/check_thin_handlers.py` and
`scripts/check_command_blocks.py --base origin/dev` all pass.

**Left to the pull request's CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. No file in either changed.

## Files changed

* `packages/debate_core/src/debate_core/retrieval/`: new `linked_names.py`, `printed_date.py` and `stated_dates.py`; `author_line.py`,
  `author_place.py`, `person_names.py`, `citation_harvest.py`, `own_publication.py`, `json_ld.py`, `page_title.py`, `own_column.py`
  and `author_notes.py`.
* `packages/debate_core/src/debate_core/application/`: new `printed_dates.py`; `citation_service.py` and `credited_authors.py`. Only
  imports in `cite_choice.py` and `author_sources.py`.
* `packages/debate_core/src/debate_core/integrations/`: `html_extractor.py` and `pdf_extractor.py`.
* Tests and `tests/fixtures/citation/printed_page.py`, which writes the made-up pages.
* `docs/data/cite-accuracy.md`, a new baseline report in `tests/evals/baselines/cites/`, this task's spec and this report.

`format_cite`, the short cite, the renderers and `cut_jobs` are unchanged.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 27 tests in 3 new files, most of them tables (226 cases), and 5 cases in `test_page_metadata_readers.py` | 0 | About 2 |

Two tests, in `test_credited_authors.py` and `test_an_account_is_not_an_author.py`, now expect a verified author. They stated the part of
`v1-e09-t59`'s ruling that this one replaces.

## Deviations from the spec

* **ac3 is reworded to what the proposal says.** My first wording asked the page to print the month of an upload folder, and of any tag.
  The ruling asks for the folder's year. A month that a tag states is kept, marked, by part 11.
* **Condition a4 reads the whole page,** menus too. That is the ruling's text, and it costs two right authors.
* **Condition d2 is checked for a printed day only.** A date the page states for machines, verified as before, is not compared with the address.

## Decisions and assumptions

* **Unexplained letters are somebody else.** a1 lists nobody, an organization, an account, the site or the same people. A few letters are none
  of these, so the line stays marked.
* **A link that shares or saves the article is no other article:** a preferred-source or meeting button, "available in" another language, or
  "download". One right date was lost to such a link until then.
* **"/" inside a name makes it no person's name.** So a PDF's "name/institution" stays whole, as part 6 says. Part 10's piece can split it.
* **A paper's HTML copy on arXiv never verifies by its printed day,** which is the day it was built.
* **01MATA4E12WV76HNK1TGFE970J** is an interview whose page names both people as authors. The cite now has both, as the page states. How an interview is credited is
  `v1-e09-t80`'s question.
* **Held-out cards:** the replay prints one total line for them with the others. I opened no label, answer or single card's score.

## Operator follow-ups

None.

## Follow-up work

* The two new finds, pf-024 and pf-027, each with a recording.
* Smaller oddities, all from before this task and none looked into: a login shown as the author on 01M7V45NY819PNJTJ60Y8KAAQN and 01M7VXMD24G531XR48SZHWE3EN, a first name alone on
  01MADXVAXCXYNSVRCW3PTSXMSZ, and an agency as the author where the page prints a writer on 01MASYJ7G3WZYAWKXZYBSSKCVJ.
* The later pieces, for the PM to file: PDFs (part 2 and half of part 3), `cite.choose`'s failures (part 5), two outlets and part 10, and arXiv
  abstract pages on the web (question 13).
* The proposal's rows this piece does not take: 01MA370S5D08M5ZCKZYAWWC019, and 01M8ATJC5DD6BV3YMD92PQ1PJ1 with pf-021.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-28

**Notes:** Accepted, complete, at 1190972: the first piece, as ruled on 2026-12-28. The later pieces are tasks of their own.

**What I checked**

- The code against each condition of A to E, and 46 made-up pages of my own.
- Joined with today's dev and v1-e42-t26: no conflict, so either may merge first. 19,227 related tests passed and one failed, a file-permission test that cannot pass where I ran it (as root). With dev alone, ruff, the format check and pyright are clean.
- No real page, person, link or private value is in the diff or the commit messages.

**158 and not 160.** Right. Two pages are held back by conditions I set, and their right authors still show, marked. The third had a wrong author, verified, and now shows both printed writers, marked: a correction, and not a loss.

**Your two questions**

1. a4 reads a book review link only in the article's own column: yes, in the follow-up below. This piece merges as built.
2. pf-024 and pf-027 in a small task: yes, and before the first student cuts. On the web no model reads the cite, so both faults reach a student there: I made both on invented pages. "By" with no space before the name is not read, so a wrong name in the metadata stays verified. And when the typed data names one writer and the page's tags name two, the first alone is verified.

**One more for that task, which I found.** Condition d3 looks only for the words I listed, so a day printed under a line such as "Comments due", "Deadline", "Effective date", "When", "Expires" or "Reprinted from ..." verifies as the day of publication. That is a gap in my ruling and not in the build. No stored page has it. A short line before the day that is a label, and not one of the known labels of publication, a name or a section, should leave the day marked.

**Known limit, accepted:** a firm whose name is shaped like a person's and is not listed can be verified as the author. The module says so.
