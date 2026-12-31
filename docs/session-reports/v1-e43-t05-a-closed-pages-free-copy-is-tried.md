# Session report: v1-e43-t05-a-closed-pages-free-copy-is-tried

| | |
|---|---|
| Task | `v1-e43-t05-a-closed-pages-free-copy-is-tried` — When an article's page is closed, a free copy the search already knows is tried |
| Spec | [`plan_specs/v1/e43-finds-measured-from-sentence-to-card/t05-a-closed-pages-free-copy-is-tried.yaml`](../../plan_specs/v1/e43-finds-measured-from-sentence-to-card/t05-a-closed-pages-free-copy-is-tried.yaml) |
| Epic / release | `v1-e43-finds-measured-from-sentence-to-card` / `v1.10` |
| Branch | `task/v1-e43-t05-a-closed-pages-free-copy-is-tried` |
| Session status | PARTIAL: the task stops at the free check, by the rule set before it ran. Nothing is built |

## Summary

**The task stops, and nothing is built.** A [free check](#the-free-check-and-its-result) asked for the free copies that
six saved finds already name, and only 3 of the 19 whose main page was not read gave the right article. By the rule set
before the check ran, 3 to 6 needed at least 17 of the 50 other copies that OpenAlex and Crossref name to be right, and
11 were.

The proposal and the PM's rulings on it are kept below as they were made.

## The PM's rulings, 2026-12-30

The PM accepted the proposal at `d03af84` with these changes. Where the proposal below differs, these hold. **Only the
free check is written now.** The build waits for its result and for v1-e43-t02's part 2.

1. **The check comes first,** on the six saved finds and not on v1-e43-t01's sentences, so it can run now.
2. v1-e43-t01 doesn't wait.
3. **The stages: yes.** When the site that refused isn't known, the copy isn't tried after a block or a robots rule. The
   build keeps that site from then on. A copy that redirects to the refused site ends there.
4. The journal's name and date stay gaps on any copy not stated to be the published version.
5. The words are with the coach. Beside the card, "We couldn't read the article's main page" became "The article's main
   page couldn't be read". [The words](#the-words-for-the-coach-to-approve) below have the change.
6. Web pages and PDFs together, without v1-e09-t79.
7. Only the copies that OpenAlex and Crossref name.
8. A small shared module, with the journal's own PDF first.
9. A copy is one of the web's 10 fetches, with 60 seconds at most, and the same in `find`.
10. The `copies` block: yes, with a `not_tried` part by reason. `known` equals the tried plus the not tried, and
    `tried_after` equals `ended`.
11. v1-e43-t12's two sentences here, its two tests later.
12. The paid run is a switch in v1-e43-t02's part 2. The coach is asked about its $2.50 later.
13. The packages gain `scripts`, `docs/runbooks` and `tests/scripts`. The out-of-date lines are corrected in a PM batch.

**The rule of December 30.** The PM [changed it](#the-free-check-and-its-result) before the check ran. It
counts group A's copies that were read and are the right article, out of 19:

| Read and the right article | What happens |
|---|---|
| 7 or more | The build goes on |
| 4 to 6 | The PM decides from group B |
| 3 or fewer | The task stops there, and the report says so |

## The free check, and its result

**What it asked.** Do the free copies that the six saved finds already name answer, and are they the right article? Group
A is the 19 copies whose main page was not read. Group B is every other copy at another address among those finds' first
20 results. The build would use only the copies that OpenAlex and Crossref name, so group B is also counted for those
alone.

**The coach ran it on the dev store,** after the PM read the script. This is all it printed (counted):

```text
                                                           A           B  B, build's
copies at another address                                 19          62          50
not asked                                                  8           0           0
  the site that refused isn't known                        8           0           0
asked for                                                 11          62          50
read                                                       4          29          20
read and the right article                                 3          13          11
  PDFs among those                                         3          11           9
how the rest ended
  blocked                                                  4          14          13
  no_usable_answer: empty                                  1           0           0
  no_usable_answer: timeout                                0           3           3
  no_usable_answer: transport_error                        0           1           1
  read, but shows another title or none                    1          16           9
  robots_rule                                              0          12          11
  too short to be a whole article                          0           1           1
  too_little_text                                          2           2           1
Group A, read and the right article: 3 of 19
```

**The rule, set before it ran.** The dry run showed that only 11 of the 19 could be asked for. So the PM changed the rule
of December 30 before the check ran: 3 in group A no longer stops the task by itself, and group B has a bar. Nothing was
changed after the figures were seen.

| Group A, read and the right article | What happens | This result |
|---|---|---|
| 7 or more | The build goes on | |
| **3 to 6** | **The build goes on only if group B has at least 17 of the 50 that OpenAlex and Crossref name** | **3 in group A, and 11 of the 50. The task stops** |
| 2 or fewer | The task stops | |

Under the rule of December 30, 3 or fewer stopped the task, so the result is the same.

**Beside my estimates**

| | Estimated | Counted |
|---|---|---|
| Group A's copies that are read | About 4 or 5 of the 11 asked for | 4 |
| … and are the right article | Not estimated | 3 |
| The proposal's own estimate, before ruling 3 left out 8 copies | 6 to 10 of the 19 read | 4 |

**The limits of the check**

- **Some right articles may be missed.** Of the 50, 9 were read but showed another title or none, and some of them may be
  the right article. The check can't say how many. With 6 of them the count would have been 17. The rule counts only a
  copy that shows the title, so this doesn't change the decision.
- **Eight of the 19 were never asked for.** The site that refused their main page isn't known.
- **Group B is likely the easier one.** None of its main pages is recorded as having refused us.
- **It used the command line's size limit, 25 MB.** The web's is 5 MB, so the web might have read fewer.

**How it measured.** The script and its tests were made for this one question and are no longer on the branch. Commit
`c3edf64` holds both: `scripts/count_free_copies.py` and `tests/scripts/test_count_free_copies.py`.

- **The store** was copied to a temporary folder and only the copy was opened. The fetcher's records and pages went to
  that folder too, and it was deleted at the end. So no site was marked closed in the dev store.
- **Every request went through the product's own fetcher,** with dev's settings: public addresses, robots rules, the wait
  between requests, size, redirects and the access check. The hosts refused on the web were refused too.
- **Each copy got one try and at most 60 seconds.** No main page was asked for, and no model could be called.
- **After a block or a robots rule,** a copy was asked for only at another site. It could not lead back to the site that
  refused.
- **"Read"** means that the product's rules found a whole article: a page that is open and has at least 2,500
  characters.
- **"The right article"** also shows the article's title, by the product's `is_the_title`. It looked at the lines of the
  text and at the titles that the cite reader finds, such as a PDF's cover sheet.

**A correction to [part 2](#2-how-many-it-could-rescue).** It says that 11 of the 19 main links are DOI links and that the
other 8 name their site. Three of those 8 are handle links, which name no site either. So the site is known for 5 of the
19, not 8.

## How to read the figures

- **Counted** figures come from six real finds in a copy of the dev store: the five in v1-e43-t01's report, and one of
  December 30, 2026. Scripts printed counts alone.
- **One of the five has no saved report.** Its 12 articles are read from the store's statuses of the same hour, so they
  are less certain. They are in the totals of 50 and 27, and 4 of its copies are in the 19.
- **Estimated** figures say so, with what they rest on.
- **"Looks like a PDF"** means that the address contains "pdf", which is v1-e43-t01's rule.
- **The 20 sentences were not recorded at the proposal.** The folder held the sentences and no answers, so there was
  nothing to count.
- **"Main page"** is the search result's own link. **"Copy"** is the free copy's address in the same result.

## 1. What is known

| Source | Gives a copy's address | Says which version | Licence | File type | What we keep today |
|---|---|---|---|---|---|
| OpenAlex | Yes, with its best open location | Yes: draft, accepted or published, or nothing | Yes | Yes, when it gives a PDF link | The address, and that it is open |
| Semantic Scholar | Yes | **No** | Yes | Always given as a PDF | The address, and that it is open |
| Crossref | Yes, when a licence in force covers a version | Yes: accepted or published | Yes | Yes | The address, and that it is open |
| Federal Register | Yes, the official PDF | It is the official text | Public | PDF | The address, and that it is open |
| CRS reports | Yes, but it is the main link again | It is the official text | Public | PDF | The address, and that it is open |
| GovInfo | No. It only says the document is open | – | – | – | That it is open |
| News feeds, Google News | No | – | – | – | – |

- **The version, licence and file type are dropped in each source's adapter.** OpenAlex, Crossref and Semantic Scholar
  already send them in the answers we ask for, so keeping them takes no new request.
- **The address is lost in `batch_candidates()` and `further_candidates()`.** Both build a candidate from the main link
  alone. Until then the merged result still has it.
- **The web asks OpenAlex, Crossref and the government sources.** It doesn't ask Semantic Scholar.

Counted in the five finds, 185 of 726 articles have a copy's address, as v1-e43-t01 found:

| | Five finds | Sixth find |
|---|---|---|
| Articles | 726 | 111 |
| With a copy's address | 185 | 20 |
| … that is the main link again | 44 | 3 |
| … at another address | 141 | 17 |
| … that looks like a PDF | 83 | 9 |
| Named by OpenAlex / Semantic Scholar / Crossref | 98 / 84 / 3 | 20 / 0 / 0 |
| Among the finds' top 20 results | 85 of 100 | 16 of 20 |

**When two sources name different copies,** the merge keeps OpenAlex's, then Semantic Scholar's, then Crossref's. The
others stay in the merged record, unused. In the six finds, two sources named a copy for 7 articles, and never a
different one (counted). I'd keep that order. The version must come from the same source as the address: one source's
"published" must never be put on another source's link.

## 2. How many it could rescue

Counted, over all six finds:

| | Articles |
|---|---|
| Tried | 50 |
| Closed or not read | 27 |
| … with no copy's address | 4 |
| … with a copy that is the same address again | 4 |
| … **with a copy at another address** | **19** |
| of those 19, look like PDFs | 12 |
| of those 19, look like web pages | 7 |

- **Why the 19 main pages failed:** 10 blocked, 2 with the article in a PDF, 2 with too little text, 1 by a robots
  rule, 1 lost connection and 3 other errors. None was a paywall.
- **Who named the 19:** OpenAlex 18 and Crossref 1. Semantic Scholar named none, so the web would have known all 19.
- **Where they fall:** 9 in the sixth find, 4 in each of two others, 2 in another, and none in the remaining two.
  Two finds that ended with no verified card had 4 and 9 of them.
- **Have we asked those sites before?** 13 copies are on sites never asked. Another 4 are on sites that were asked and
  never read. The other 2 are on sites we have read.

**What the saved data can't tell:**

- Whether any copy would answer, or holds the same article.
- Which are drafts, what licence they have, and which are PDFs for certain.
- For 11 of the 19, whether the copy is on the site that refused us. Their main link is a DOI link, and the page it
  led to is not kept. Of the other 8, 7 are on a different site and 1 on the same one.

**Estimate:** a third to a half of the 19 would be read, so 6 to 10. It rests only on 23 of
the 50 main pages having been read (counted), which is no proof for these sites. That is why I'd check first.

## 3. When it is tried

The copy is asked for once, after the main page ends in one of these stages of v1-e43-t02:

| The main page's stage | Is the copy tried? |
|---|---|
| `known_closed` | Yes, and the main page is not asked again |
| `paywall`, `not_found`, `type_not_read` | Yes |
| `blocked`, `robots_rule` | Yes, but **only at another site** |
| `too_little_text`, `article_in_a_pdf`, `pdf_unreadable`, `markup_refused` | Yes |
| `no_usable_answer` | Yes for a time-out, a lost connection, an HTTP error, an empty page or one too large. **No** for a link that isn't allowed, or when the find ran out of time |
| Every stage after a page was read | **Never.** These are `does_not_support`, `model_failed`, `money_refused`, `out_of_time`, `no_card`, `only_the_cite`, `card_not_verified` and `card_verified` |

It is also never tried in these cases:

- The copy's address is the main link, or the address the main link led to, once both are in the store's plain form.
- An article, time or money limit, or the coach's switch, stopped the find.
- An earlier try of the copy's own address was recorded as closed.
- A second address was already tried for this article.

**Another site after a block or a robots rule.** Asking a blocked site again by another door is too close to getting
around it. Another site has its own rules, and the copy is checked against those.

**The copy goes through the whole fetcher.** It is a normal call to the same `retrieve`. So the public-address rule,
the refused hosts, the robots rules, the wait between requests, the size limit, the redirect limit and the access check
all apply, on every redirect. A copy behind a paywall or a login ends as closed. No request carries anything new.

**An earlier find's record of a closed page.** Today such an article is skipped in two places before any request. Both
would look for a copy first. The record of the main page is not changed.

## 4. What it costs

**The v1-e43-t13 limits**

- **Articles tried (40):** the copy adds none. It is the same article, at the same place in the results.
- **Articles read (20):** it takes a place only if it is read as a whole article, as any page does.
- **Time (10 minutes):** the copy's request is inside it, and none starts after it ends. Usually a few seconds
  (estimated). At worst about 5 minutes, when a site keeps asking us to wait (estimated from the fetcher's settings).
  So I'd give the copy 60 seconds at most.

**A web job**

- The copy counts as one of its 10 fetches, and as one of its 3 cuts if it is cut.
- It doesn't start after minute 8, and the switch is checked first.
- The $0.75 for each cut doesn't change. If a limit refuses the copy, the article keeps its main page's stage.

**Money:** nothing for the request. A copy that is read costs about $0.035 to choose a passage, and about $0.036 more
if a card is made (counted averages from v1-e43-t02). At 1 to 2 copies read in each find, that is **$0.05 to $0.15 more
for a find** (estimated).

**The line of counts.** An article still ends in one stage. If the copy was read, that is the copy's stage. If not, it
is the main page's. A new block beside the stages says what the copies did:

```text
"copies": {"known": 4, "tried_after": {"blocked": 2, "too_little_text": 1}, "ended": {"not_found": 1, "does_not_support": 1, "card_verified": 1}}
```

- `known` counts the unread main pages with a copy at another address. `tried_after` is by the main page's stage, and
  `ended` by the copy's. The two add up to the same number, and a line that doesn't add up can't be made.
- **An older line is still read.** Without the block, `add_up_finds.py` says "not recorded", never 0.
- An older `add_up_finds.py` refuses a new line, so use the newest one.

## 5. A draft

**The problem today.** Suppose a repository's page or first page names the journal's DOI. Today's rules then look the
DOI up and confirm the journal's name and date, even when the words are a draft's. It gets worse if the copy's address
holds the article's DOI, as 47 of the 205 copies do (counted). The store can then file the copy under the closed page's
own article. For seven days, a cut from the main link would quote the copy and say nothing.

**What I'd build**

1. **A copy is its own article in the store.** It is never filed under the main page's by a shared DOI. So the card's
   link is the address that was really read.
2. **The saved page keeps a mark:** that it is a copy, which source named it, the version that source gave, and the
   main link. A later cut from the same page says the same things. If the page was already saved without a mark, the
   card takes the mark from the search result.
3. **"Published" needs two things.** The source says so, and the copy shows the article's title and an author's last
   name. Then today's cite rules apply unchanged. If either is missing, the version counts as not stated.
4. **For any other copy, the journal's name and date never go on the card.** Both are left as gaps, even when a page, a
   cover sheet or Crossref gives them. Author and title are confirmed by today's rules, and nothing new is confirmed.
5. **arXiv stays as it is.** Its papers are cited from arXiv's own page, with arXiv's name and date, and the draft note
   below is added.

**Page numbers:** our cites never hold any, so there are none to carry over. The words below warn a debater who adds
them by hand.

### The words for the coach to approve

**In the cite itself,** as its last part, so it stays with the card in Copy card and in the Word file:

| The copy | Added to the cite |
|---|---|
| A draft | `cut from a draft, not the published version` |
| The accepted version | `cut from the accepted manuscript, not the published version` |
| Version not stated | `cut from a free copy that may not be the published version` |
| The published version | Nothing |

**Beside the card,** in the command line and on the student's page:

| The copy | The words |
|---|---|
| A draft | The article's main page couldn't be read, so this card was cut from a free copy at another address. That copy is a draft. Its words may differ from the published article. Don't give this card the published article's date or page numbers. |
| The accepted version | The article's main page couldn't be read, so this card was cut from a free copy at another address. That copy is the version the journal accepted, before its final editing. Its words may differ from the published article. Don't give this card the published article's date or page numbers. |
| Version not stated | The article's main page couldn't be read, so this card was cut from a free copy at another address. We don't know whether that copy is a draft or the published article, so its words may differ. Don't give this card the published article's date or page numbers unless you check that the words are the same. |
| The published version | The article's main page couldn't be read, so this card was cut from a free copy at another address. The copy is listed as the published version. |

**Above the cite form,** when the date or publication is a gap on a copy that isn't the published version:

> Use the date and publication shown on the copy you open. If it shows no date, say so below.

**A made-up draft card's cite on the web,** before the student fills the gaps:

```text
Quell [ADD YEAR] [Mara Quell; "Silt Rises"; [ADD PUBLICATION]; [ADD DATE]; https://repository.example/quell-silt; accessed January 4, 2027; cut from a draft, not the published version]
```

**A made-up published copy's cite:**

```text
Quell 24 [Mara Quell; "Silt Rises"; Harbor Review; May 3, 2024; https://repository.example/quell-silt; accessed January 4, 2027]
```

## 6. The cite

**What can confirm a PDF copy's cite today:**

- A repository's cover sheet, for each field on which its reference and another of its lines agree.
- The one DOI on its first page, when Crossref's title and an author's name match the page.
- arXiv's own page, for an arXiv paper.

**How many PDFs that covers.** v1-e09-t79 counted 40 stored PDFs:

- 6 confirmed author, title and date from the PDF alone. With arXiv's pages and the saved Crossref answers, it was 11.
- 8 had nothing left unconfirmed in the cite.

**So about 1 in 5 PDF copies could give a verified card,** and fewer under my draft rule, because only a copy stated to
be the published version can have the journal and date confirmed.

**Estimate for the six finds:**

| | Copies | Would be read | Would give a verified card |
|---|---|---|---|
| Look like PDFs | 12 | 4 to 6 | 0 or 1 |
| Look like web pages | 7 | 2 to 4 | 0 or 1 |

Cards that lack only part of the cite would add a few more. They are useful on the web: since v1-e42-t26 and t27, a
student gets such a card and fills in the gap.

**Should this wait, or do web pages first?** Neither.

- The spec says to wait for v1-e09-t72 if few would verify. That task is done, and so is v1-e09-t88, which reads cover
  sheets. I found no other task that would confirm these copies' cites. v1-e09-t79 confirms a PDF from the journal's
  own page, and here that page is closed.
- Web pages alone would drop 12 of the 19 copies. The code is the same for both, because the fetcher already reads PDFs.

## 7. v1-e09-t79

**One shared place, built here.** After the main page fails, one step in the walk asks: is there one other address for
this article? It takes at most one, and it records where the address came from.

- **Today** the only kind is the search result's copy.
- **When v1-e09-t79 is built,** the PDF that the journal's page declares is a second kind, and it goes first. It is the
  journal's own version, and its page can confirm the cite.
- If the declared PDF was tried, the search's copy is not. So an article never has more than two requests for its text.

v1-e09-t79 proposed to put its second request inside `ArticleService`, so that `cut` with a link has it too. A search's
copy isn't known there. So the shared part is a small module that both can call: it holds the choice of address, the
"only once" rule and the mark on the saved page. In `find`, the walk calls it. For `cut`, v1-e09-t79 would call it from
`ArticleService` and tell the walk that the one try is used.

## 8. Older tubs and workers

| What changes | What an older build does |
|---|---|
| The mark on a saved page (new optional field) | An older command line can't read that page's record. It is written only for a copy |
| The note in the card's cite (new optional field) | **An older tub can't open that card's result.** The student sees that the card can't be read. Other cards open as before |
| The job's record | A new field is ignored by an older tub, so its page lacks the words beside the card |
| The line of counts | An older `add_up_finds.py` refuses the line |
| A new tub with an old worker | Works. It finds no mark and shows nothing |

**Order:** the runbook's usual one. Turn cutting off, deploy the tub, deploy the worker from the same commit, check,
then turn cutting on when the PM says. Never on a Wednesday. Do dev first, then prod. **Don't put the older tub back**
once a copy's card exists, unless those cards may stop opening for a while. No Terraform change is needed.

## 9. The leftovers of v1-e43-t12

**The spec on dev doesn't list any.** I took them from v1-e43-t12's report and its PM review:

| Leftover | In this build? |
|---|---|
| `domain/discovery.py` says that `notes` hold only a failing feed | Yes. This build changes that file |
| `domain/argument_taxonomy.py` says that Crossref and Semantic Scholar are asked at most 9 queries a search | Yes. It is one sentence, in the same package |
| No test holds that a quick "too many requests" answer stays out of Crossref's usual answer time | No. This build doesn't change the timing |
| No test holds how a late answer counts for a source that isn't asked again | No, for the same reason |

The two tests should go to the next task that changes how sources are paced.

## 10. The run that measures it

**None of this was built.** The task stopped at the free check, so the commands below don't exist.

**Step 1, before the main build: a free check.** A small script reads saved search answers. It asks for the main page
of each sentence's first 10 results, and for the copy when the main page fails. It prints counts alone: how many copies were read, how many are
PDFs, and how many show the article's title. No model is asked.

- **On what:** the 20 sentences, once v1-e43-t01 has recorded them.
- **Cost:** $0. **Time:** about 15 to 30 minutes (estimated, for 200 main pages and about 75 copies).
- **I'd build the rest if at least a third of the copies are read.** Below that, stop and tell the coach.

**Step 2, after the build: with and without copies.** v1-e43-t02's part 2 plans one paid run over the same 20 sentences.
The copies would be a switch in that run, so the "without" half is paid for once. The added part cuts only from the
copies that were read.

| | Likely | At most |
|---|---|---|
| v1-e43-t02's own run | $2.10 to $2.30 (its estimate) | $3, its limit |
| What the copies add | $1.10 to $1.70 (estimated: 21 to 32 copies read, half giving a card) | $2.50, a limit in the script |

It answers ac4: how many finds reach a full article with and without copies, and how many added cards are verified.

**The commands would look like this. Don't run them: neither the first script nor the options exist yet.**

```text
.venv/bin/python scripts/count_free_copies.py --set ~/.debate-intelligence/find-test-set --dry-run
.venv/bin/python scripts/count_free_copies.py --set ~/.debate-intelligence/find-test-set --execute
.venv/bin/python scripts/run_find_test_set.py --free-copies --max-cost 2.50 --dry-run
.venv/bin/python scripts/run_find_test_set.py --free-copies --max-cost 2.50 --execute
```

**The smallest version that gives most of the value:** only the copies that OpenAlex and Crossref name, web pages and
PDFs, tried once, with the mark, the draft rule and the coach's words. In the six finds that covers all 19, and those two
sources are the ones that can say which version a copy is. It leaves out Semantic Scholar's version-less copies, which
would have rescued none. The draft rule can't be left out.

## 11. Files, and open tasks that touch them

| Files | Why | Open tasks on the same ones |
|---|---|---|
| `domain/discovery.py`, and the OpenAlex and Crossref adapters | Keep the version, licence and file type | None that I found |
| `application/federated_dedupe.py` | Take the version from the source that gave the address | v1-e43-t06 may |
| `application/batch_cut_service.py` | Pass the address on, and try it once | **v1-e42-t34, v1-e43-t07** |
| A new module for the second address | Shared with v1-e09-t79 | v1-e09-t79 |
| `application/article_service.py`, the saved page's model and schema | The mark, and a copy filed as its own article | **v1-e09-t79**, v1-e09-t96 |
| `application/citation_service.py`, `domain/citation.py` and the card's schema | The draft rule, and the note in the cite | v1-e09-t99, t90, t97, t101 to t103 |
| `application/find_stages.py`, `application/finds_added_up.py` | The `copies` block | v1-e43-t02 part 2 |
| `application/cut_jobs/limits.py`, `runner.py`, `page_words.py` and the job's record | The web's limits and words | v1-e42-t34, v1-e42-t21 |
| The tub's `cut_job.html` and `cite_form.html`; the command line's `card_notes.py` and find report | Show the words | v1-e42-t21, v1-e42-t10 |
| `domain/argument_taxonomy.py` | One out-of-date sentence | None that I found |
| `scripts/`, `docs/runbooks/cut-worker.md`, `docs/guides`, `docs/data` | The free check, and how to read the counts | v1-e43-t02 part 2 |

- **Don't build this beside v1-e42-t34, v1-e43-t07 or v1-e43-t02's part 2.** They change the same walk or counts.
- **`scripts/` and `docs/runbooks` aren't in this task's packages.** The spec needs both added.
- **The tests will be slow to check.** Nearly every test imports `domain/discovery.py`, so the affected set will be close
  to the whole suite. It should go to the pull request's CI.

## Questions for the PM

1. **May I write the free check first, and build the rest only if at least a third of the copies are read?**
   *Recommendation: yes. We have 19 addresses and no proof that one answers. The check costs no model money.*
2. **v1-e43-t01 can record from Thursday, December 31, and its answers won't say which version a copy is. Should it wait
   for that?** *Recommendation: no, let it record. The free check doesn't need the version. Before the paid run, the
   script can ask OpenAlex again for the articles with a copy, about 75 requests (estimated).*
3. **Is the list of stages in [part 3](#3-when-it-is-tried) right, with a copy after a block or a robots rule only at
   another site?** *Recommendation: yes. It may cost a few copies, but it keeps us clear of getting around a block.*
4. **May a copy that isn't stated to be the published version leave the journal's name and date as gaps, even when a
   cover sheet or Crossref gives them?** *Recommendation: yes. It is the only rule that never puts the journal's date on
   a draft. The cost is that most such cards are UNVERIFIED, and a student has to fill two gaps.*
5. **Does the coach approve the words in [part 5](#the-words-for-the-coach-to-approve)?** *Recommendation: yes, as
   written. The coach should look hardest at the notes inside the cite, because a judge or an opponent will see them.*
6. **Should the build cover web pages and PDFs together, without waiting for v1-e09-t79?** *Recommendation: yes. Web
   pages alone would drop 12 of the 19 copies, and v1-e09-t79 can't confirm these cites.*
7. **May the first build use only the copies that OpenAlex and Crossref name?** *Recommendation: yes. They named all 19.
   Semantic Scholar's can be added later as "version not stated".*
8. **May the shared second try be a small module that v1-e09-t79 calls later, with the journal's own PDF first?**
   *Recommendation: yes. Then each article has at most one second try, whichever task is built next.*
9. **On the web, may a copy count as one of the 10 fetches, with 60 seconds at most?** *Recommendation: yes. The limits
   stay as they are. I'd use the same 60 seconds in `find`.*
10. **May the counts gain the `copies` block, with the article still in one stage?** *Recommendation: yes. The stages
    still add up, and an older line reads as "not recorded".*
11. **Should this build correct v1-e43-t12's two sentences and leave its two tests?** *Recommendation: yes. The tests
    belong with a change to how sources are paced.*
12. **May the paid run be a switch in v1-e43-t02's part 2, with its own $2.50 limit?** *Recommendation: yes, so this task
    is built after that part. The "without" half is then paid for once.*
13. **Will you add `scripts` and `docs/runbooks` to this task's packages, and correct the two out-of-date lines listed
    under Deviations?** *Recommendation: yes.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-closed-pages-free-copy-is-tried` | Not built | The task stops: the free check gave 3 of 19 and 11 of 50, and 17 of the 50 were needed |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before any code | NOT RUN | The task stops at the free check, so the PM closes every criterion this way. This one's work was done: the proposal is below the rulings: when in part 3, drafts in part 5, the cite in part 6, the counts in part 2. The PM ruled on it at `d03af84`, before any code |
| ac2: the copy is tried only when the main page fails, once, under every rule | NOT RUN | The task stops at the free check, by the rule set before it ran. Nothing is built |
| ac3: the card and its record name the copy, and a draft's card says so | NOT RUN | The same reason |
| ac4: finds that reach a full article with and without it, and added cards verified (operator) | NOT RUN | The same reason |
| Node: `uv run pytest … -k "batch or access or cite"` | NOT RUN | The same reason. No code is left in the change |

## Files changed

- `docs/session-reports/v1-e43-t05-a-closed-pages-free-copy-is-tried.md`: the proposal, the rulings, the free check's
  result and the decision. Nothing else is left in the change.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

The free check had 8 tests, which left the branch with it. At `c3edf64` they passed, and so did the affected set: 61 test
files, 1,903 tests. No test was run after the script was removed, because no code is left in the change.

## Deviations from the spec

None in what was done. The free check's two files were outside the task's packages, by ruling 13, and
are gone. The proposal found three things in the spec that are out of date. They matter only if the task is ever opened
again:

1. **It says to wait for v1-e09-t72 if few copies would verify.** That task is done.
2. **It says that the web shows a student only a verified card.** Since v1-e42-t26 and t27, a student also gets a card
   that lacks only parts of its cite, and fills them in.
3. **It doesn't list the leftovers of v1-e43-t12,** which the PM's message says it does. [Part 9](#9-the-leftovers-of-v1-e43-t12)
   takes them from that task's report.

## Decisions and assumptions

- **The phase stays InProgress.** A PM batch cancels the task.
- **Every criterion is NOT RUN, as the PM asked.** ac1's work was done: the proposal was written, and the PM ruled on it
  before any code.
- **v1-e43-t01 and v1-e09-t79 were read in their own worktrees.** Nothing there was changed.
- **Checks run on the proposal:** `validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` and
  `docs_index.py --check-descriptions` all pass. The cites in part 5 were printed by today's `format_cite` from made-up
  values, and the draft note is the one part added by hand.

## Operator follow-ups

None. The commands in part 10 were the proposal's, and none of them exists.

## Follow-up work

- **Today's cite rules can put a journal's name and date on a draft** when someone cuts a repository link by hand
  ([part 5](#5-a-draft)). Stopping this task doesn't change that. The PM may want a task for it.
- **v1-e09-t79 builds its own second try,** if it goes on. The shared place in part 7 is not built.
- **v1-e43-t02's part 2 needs no switch for free copies,** and no $2.50 for them.
- **v1-e43-t12's two out-of-date sentences** in `domain/` are not corrected here (ruling 11). They go to the next task
  that changes that package.
- **v1-e43-t12's two missing tests** go to the next task that changes how sources are paced.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted, as a partial: the task stops at its free check, and nothing is built.

- **The result** is the coach's output, word for word: 3 of group A's 19, and 11 of the 50 copies that OpenAlex and Crossref name.
- **The rule** was set before the check ran, and 3 in group A needed at least 17 of the 50. It was not moved after the figures.
- **The limit** is stated: 9 of the 50 were read but showed another title or none. Reaching 17 would need 6 of them to be the right article, and the check counts only what shows its title.
- **The change** is this report and the spec's phase line. The script and its tests are off the branch, and `c3edf64` is named for them.
- **Checks:** `validate_specs.py` and `check_links.py` pass on the branch as it stands, which holds dev at 8bb9dc6e. No code is left, so no test was run.
- **What follows:** a PM batch sets the Goal to Cancelled and finds a home for v1-e43-t12's two sentences and two tests. The draft risk is v1-e43-t14's.
