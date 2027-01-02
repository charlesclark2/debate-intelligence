# Session report: v1-e42-t10-a-students-card-carries-the-authors-credentials

| | |
|---|---|
| Task | `v1-e42-t10-a-students-card-carries-the-authors-credentials` — A student's web card carries the author's credentials, as the coach's cuts do |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t10-a-students-card-carries-the-authors-credentials` |
| Session status | PARTIAL. Parts 1 to 3 of 5 and part 4's replay are merged. This change is part 4's release and pin of `cite.choose` 1.1.0, by the PM's ruling. Part 5 is the operator's and the coach's. The Goal stays InProgress |

## Summary

**`cite.choose` 1.1.0 is released and pinned (2026-12-31),** by the PM's ruling on my question from part 4. The replay's quals score is still 0.538, under the
0.65 the rule asked for, and [cite-accuracy.md](../data/cite-accuracy.md#a-students-web-cut-v1-e42-t10) keeps that as a miss. See
[The release and the pin](#the-release-and-the-pin).

**Nothing that runs changes at the merge.** Dev's web cuts gain the credentials at the next deploy of the tub and then the worker. The coach's prod command
line gains the whole step with the next stable build after the promotion. See [who gains what](#what-changes-with-the-pin-and-for-whom).

**Prod waits for the coach's sample.** The promotion runbook now starts with a check that says `STOP` until ten new cards have been read and recorded as
passed.

**Part 3 and part 4's replay were done on 2026-12-31 and are merged:** the worker is wired to the step and the pages have the coach's words. See
[Part 3](#part-3-the-worker-and-the-pages) and [Part 4](#part-4-the-replay-and-no-pin).

**Part 2 was built on 2026-12-31 and is merged:** the code the command line and the worker share. See [Part 2](#part-2-the-shared-code).

**Part 1 was built on 2026-12-30 and is merged.** A student's card page now says, under the cite, when the site found no credentials for a confirmed author. A
card whose author was withheld no longer keeps that author's name. What was built, how it was tested and which
deploys it needs are in [Part 1](#part-1-the-plain-line-and-the-withheld-name), and the PM's rulings are in
[the note of 2026-12-30](#the-pms-rulings-2026-12-30).

**The rest of this summary is the proposal as it was accepted.**

A student's web card almost never has the author's credentials. The worker leaves out one step, `cite.choose`, and that step is also the
only thing that reads the author's bio. On the saved dev sources, today's web code finds credentials for 8 of 207 cards. With the step, the
model would be shown a role for the author on 68 of 207 (both counted).

**I recommend five things:**

1. **Build the plain "no credentials" line first and alone.** It needs no model, no prompt and only the tub's deploy.
2. **On the web, take only the credentials from the model, never an author or a date.** Wired as the command line has it, the step would turn
   some finished cards into cards with a gap ([why](#the-main-risk-a-models-author-or-date-becomes-a-gap)).
3. **Keep the call on Amazon and show it the article alone at first.** Then no sentence of the policy or the site stops being true. Reading
   the author's own page needs a new policy sentence first.
4. **Pin `cite.choose` 1.1.0 for prod after `v1-e09-t101`,** which refuses a role that belongs to somebody else.
5. **Make the step unable to cost a student the card,** whatever goes wrong in it. Today an unexpected error in it would end
   the job with no card.

It would cost about $0.0075 and 4.5 seconds a card at the middle, and $0.012 and 9 seconds at the worst (counted on 61 of the coach's cuts).

**How to read the figures.** "Counted" was counted from saved records or run on saved sources. "Estimated" was worked out, and the text says
from what. Line numbers are from `ba65b3c`. `dev` has since gained `v1-e43-t02`, which changes `limits.py`, `runner.py` and the worker's
`container.py`, so the branch is synced before any build.

## The PM's rulings, 2026-12-30

The PM accepted the proposal at `00aec49` with these changes. **Where the proposal below says something else, this note stands.** The numbers are
those of the [questions](#questions-for-the-pm).

1. The plain line first and alone: yes.
2. On the web, only the model's credentials, never its author or date: yes.
3. The article alone, no linked page: yes.
4. Amazon's Haiku 4.5 only, held by a test: yes.
5. "The value it could not confirm" means the author, title, publication and date. No policy change.
6. Prod takes 1.1.0 once `v1-e09-t101` is merged, without waiting for `t102` or `t103`.
7. A quals score of at least 0.65, a rise clear of chance, and both counts at 0. The sample is ten cards with credentials written by 1.1.0, from
   dev, the coach's cuts or the web's, at least one from the web, and none with somebody else's role.
8. The coach's own prod cuts gain it with the same pin. The coach said yes to the whole on 2026-12-30.
9. Part 2 corrects the guard's count for this prompt. `search.claim`'s gap is a task of its own.
10. Part 1 fixes the withheld author's name.
11. Part 1 is this session, part 2 the next, parts 3 and 4 together after that.

**For part 2, also:** a failure in the cite step touches none of the job's three marks. The proposal names out of time and unavailable. The third
is `ended_by`, which a declined call sets and which ends the job.

**The coach's words.** The coach approved two sentences on 2026-12-30, to be used word for word. Both end with "or look the author up" or "or look
the authors up", which the proposal's section 8 did not have. With several authors and no credentials at all, the first sentence says "the authors"
both times.

## The PM's rulings on part 2, 2026-12-31

Part 2 is the shared code and nothing of parts 3 to 5. On part 1's question: yes, the page says nothing when several authors have credentials that
name none of them.

**Nothing changes for anybody yet.** The worker isn't wired to the step, and the coach's cuts keep the same request, answer and cite. The guard's count
is the one change they may see.

1. **One rule for which version.** It moves from the command line's container into `cite_choice.py`. The version is a constant tied to the pin in
   `config/promoted.yaml`. There is no pin yet, so it is None. Dev's setting still overrides it on the command line. The worker and prod's command
   line keep refusing that setting.
2. **Credentials only.** Every other field stays as the page states it, with the same marks. The model is asked only when a person is confirmed as
   the author and the page's metadata gives no credentials. Credentials are kept only for confirmed authors, are never verified, and pass every check
   of today's rules. An organization is never credited here.
3. **Linked pages off.** No linked page is asked for or read from the store, and nothing in the request comes from one. An arXiv paper's abstract page
   is read as today.
4. **No failure costs a card.** Whatever fails, the card keeps the harvested cite, and only an unexpected error's type is logged. A cancelled job is
   still cancelled, and a missing prompt still stops the program at its start. In a web job a failed cite call sets none of the three marks, its cost
   still counts, and an unknown cost still counts as the whole $0.75. In the line of counts the article keeps the stage it would have had, and the
   call's time and money are in the line.
5. **The guard's count** for `cite.choose` and its repair also covers the wording, the system prompt and the schema. No cap changes, and
   `search.claim` is a task of its own.
6. **The job's page** keeps saying that it is checking the card while the cite call runs. A later `card.select` or `card.markup` call still says that a
   passage is being cut.

## The PM's rulings on parts 3 and 4, 2026-12-31

Parts 3 and 4 are this session, and part 5 is the operator's. On part 2's question: yes, the command line's "no credentials" note gets a small task of its
own.

**Part 3, the worker and the page:**

1. The worker passes `cite_chooser(guard)`, credentials only and linked pages off. With no pin its cards are as they are today. It still refuses dev's setting.
2. The cite call and its repair go only to Amazon's Haiku 4.5, by a test on the worker's own routing.
3. Through the worker's own job, with the step turned on in the test: the credentials the article states, the harvested cite when the step fails, no linked
   page asked for, and never past $0.75.
4. The coach approved these words on 2026-12-31, to be used as they are:
   * On the card's page, when a model wrote the credentials: "Check the author's credentials in the article. An AI model wrote them, and this site could
     not confirm them." When no model wrote them, today's sentence stays.
   * On Cut a card: "An AI model chooses the passage, writes the tag, and looks in the article for the author's credentials." The tub shows it only once a
     version is promoted.
   * Other places that describe the model are listed with proposed words, and not changed.
5. The Word file and the copy carry no "unverified" mark. A card with a year on its credentials opens on the tub, and so does an old stored card.
6. ADR-0021 is corrected and records the rulings. The runbook's check names the version of `cite.choose`, and its order says why the tub goes first.

**Part 4, the replay, the release and the pin:**

7. `scripts/run_cite_eval.py` gets the web's way and runs on the 30 golden cards from the recorded 1.1.0 answers, against the same code with no chooser. Held-out
   cards are scored by the script alone. Cards with no recorded answer are counted, not recorded, and run apart with linked pages on. More than 5 of
   them stops the work before the pin.
8. The pin's rule: quals at least 0.65, with a rise whose interval is above 0; no other field falls by more than 0.02; 0 credentials the named page doesn't
   state, and 0 of the model's words shown as verified. The coach's sample of ten is part 5's.
9. If every line passes, 1.1.0 is released and pinned in one last commit. **If any line fails there is no release and no pin,** and parts 1 to 3 still merge.
10. `docs/data/cite-accuracy.md` gets the web's figures, as totals.

Nothing is fixed after a figure is seen, and no threshold moves.

## Part 1: the plain line and the withheld name

### What the page says

| The card's confirmed authors | The line under the cite |
|---|---|
| One, with no credentials | "This site found no credentials for the author. Look for them in the article, or look the author up." |
| Several, and none has credentials | "This site found no credentials for the authors. Look for them in the article, or look the authors up." |
| Several, and only some have credentials | "This site found no credentials for some of the authors. Look for them in the article, or look the authors up." |

* **Only the authors the tool looks for credentials for count:** the first three. The rule is `cut`'s own, in
  [author_sources.py](../../packages/debate_core/src/debate_core/application/author_sources.py).
* **No line** for an organization, for an author who is a gap, for one a student typed in, or for one the site only guessed. A gap in another part
  of the cite doesn't stop the line, whether or not the student has filled it in.
* **The tub works it out when it opens the stored card,** in
  [finished_card.py](../../packages/debate_core/src/debate_core/application/cut_jobs/finished_card.py). Nothing new is stored, so cards already cut show it too.
* **It is on the page only.** The copy and the Word file don't have it, and both are given as before.
* **An author written with an initial counts as having credentials** when the credentials give the whole name, such as "A. Quarry" beside "Ada Quarry,
  mason". `cut`'s own rule misses that, and the page would have said something untrue.

### The withheld name

`without_gaps` now clears `credentials_dated` when it clears the author. The tests look for the name in the whole stored card and in every part of
the Word file, its hidden data included. A stored card that already has the name still opens, and no page shows it.

**What the fix can't reach:** a card cut before the worker's deploy keeps the name in its stored card and in the hidden data of its Word file until
its 90 days end. None of the 207 saved dev cards has it (counted for the proposal). Prod's cards were not looked at.

### Which deploys it needs

| Change | Deploy | Why |
|---|---|---|
| The line | The tub's only | The tub writes the page from the card it already stores |
| The withheld name | The worker's only | The worker writes the stored card and its Word file |

Neither waits for the other, and neither needs Terraform, a pin or a setting. Alone or together, a deploy follows
[the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys): cutting off, the tub, the worker, the check, and cutting on when the PM
says so. Never on a Wednesday. The operator runs them.

### The sample pages

Four pages for the coach to open are in `~/.debate-intelligence/t10-no-credentials-line/` on the operator's Mac: one for each row of the table above,
and one where every author has credentials and there is no line. They are the site's real pages with made-up cards.

### How it was tested

**Failing first.** The tests ran against a skeleton that never gave a line and still kept the name: 9 failed and 260 passed, each failure at its own
check. They were the three sentences, the three cards that get them, a gap in another part (open and filled in), the withheld name in the stored card,
the same name in the worker's stored card and Word file, and the page.

**The cases with no line** can't fail that way, so each rule was broken on purpose, one at a time:

| Broken on purpose | What failed |
|---|---|
| The author need not be confirmed | The guessed author, and the one typed by hand |
| Organizations count | The organization |
| No limit of three authors | The fourth author with no credentials |
| An initial doesn't match a whole name | The author written with an initial |
| Credentials that name nobody count as missing | The two authors with credentials that name neither |
| The note with the author's name is kept | The stored card, and the worker's stored card and Word file |
| The line is added to the cite | The copy |
| The line is on every finished card | The card with credentials |

**A gap's own case** is held by the confirmed rule: a withheld author has no confirmed value left, so there is no separate rule to break.

**The Word file.** No code that writes one reads the line. The page test checks that a card without credentials gives its stored file unchanged. An
existing test of the worker already pins the tag, the whole cite and the text of a real Word file for a card without credentials
(`test_a_cut_job_whose_card_lacks_only_parts_of_its_cite_gives_it_with_their_marks`).

### One question from part 1

**When several authors have credentials that name none of them, should the page say nothing?** An example is two authors and "Masons at the Slate
Guild". The site can't tell whether that covers one author or both. The rulings don't cover it. I built it to say nothing, and I recommend keeping
that: "none for some of the authors" could be untrue. Nothing waits on the answer.

The PM's answer, 2026-12-31: yes, it says nothing.

## Part 2: the shared code

### What was built

| Ruling | How it works now | Where |
|---|---|---|
| 1. The version | `cite_chooser` gives the step at dev's setting, else at `PROMOTED_CITE_CHOOSE_VERSION`, else gives none. A version no prompt file has is refused before anything is fetched. A test holds the constant and the pin together | [cite_choice.py](../../packages/debate_core/src/debate_core/application/cite_choice.py) |
| 2. Credentials only | `CitationService(credentials_only=True)`. The request, the checks and the repair are those of the coach's cuts, so what was measured of 1.1.0 holds. The answer's author and date are then dropped. Each author's credentials go to the one confirmed author who is the same person, and are checked again as that author's | [citation_service.py](../../packages/debate_core/src/debate_core/application/citation_service.py) |
| 3. Linked pages | `CitationService(linked_pages=False)`. The reader of authors' pages gets no pages at all, from the network or the store. The abstract page is read by other code, which is unchanged | The same |
| 4. Failures | The whole step, from reading the page to dating the credentials, is inside one catch. A cancel passes through it. `WatchedModel` knows a cite call and its repair, and leaves the three marks alone for them | The same, and [limits.py](../../packages/debate_core/src/debate_core/application/cut_jobs/limits.py) |
| 5. The count | See [below](#the-guards-count) | [measured_input.py](../../packages/debate_core/src/debate_core/integrations/models/measured_input.py) |
| 6. The page | A cite call says "checking" and any other call after it says "cutting". It writes a stage only when it changes | `limits.py` |

**Credentials that could be somebody else's are left out.** That covers a name two of the authors could have, two people one author could be, and a role
that stands beside a co-author the answer didn't name.

### Nothing changes for the coach's cuts

The code of `dev` at `43f47a3` and this branch were run side by side, with the network blocked. All of these were counted.

| What was run | Cites that differ | Requests that differ |
|---|---|---|
| 174 saved dev sources with no step, as the web is today | 0 | None are sent |
| The same 174 with the step, and a stand-in that agrees with the page | 0 | 0 of 174 |
| The same, and a stand-in that writes credentials | 0 | 0 of 175 |
| The same, and a stand-in that picks the last author and date listed, and writes credentials | 0 | 0 of 175 |
| The eval's recorded 1.1.0 answers, 20 golden cards of the dev split | 0 | 0. A changed request would have no recorded answer |
| The eval's second set, 13 cards | 0 | 0, for the same reason |

The eval's reports and details are the same in every value but the commit they name. One of the 175 saved sources is a held-out golden card's, and was left out
unread. No held-out card was opened.

**What does differ for the coach's cuts,** apart from the count:

* **A cut that ended with no card now gets one.** When the step failed in a way nobody expected, or its configuration failed at the call, the whole cut
  ended with an error. Now the card has the harvested cite, and one warning in the log names the error's type. None of the runs above met this case.

### The credentials alone, on the same sources

| Counted on | Asked | Any other field changed | Cards with credentials |
|---|---|---|---|
| 174 saved dev sources, with the stand-in that writes credentials | 113 | 0 | From 8 to 69 |
| The same, with the stand-in that also changes the author and date | 113 | 0 | From 8 to 53 |
| 20 golden cards of the dev split, with the recorded answers | 14 | 0 | From 3 to 14. The coach's way gives 16 |
| 13 cards of the second set, with the recorded answers | 12 | 0 | From 0 to 10. The coach's way gives 11 |

* The stand-in copies words from the page, so its counts say what passes the checks, not how good a model's words are.
* With linked pages off, none of the requests for the saved sources held a linked page's words. The two sets of recorded answers were run with linked pages on, since a request
  without them may have no recorded answer.

### The guard's count

**It is a bound no request can pass, not a measured one.** The guard counts one token for each byte of the variables, as it does for any call, and adds 6,000
for all the rest. No tokenizer makes more than one token of a byte.

* **The rest is at most 5,061 bytes** (counted), for 1.1.0's first call: its wording, system prompt and tool with the schema. 1.0.0's is 4,307, and a
  repair's is about 2,200, because its variables already hold the first call's wording. That leaves about 900 tokens for the wording Anthropic itself
  adds to a tool call.
* **It holds for every version and model.** A test renders each registered version and its repair, and fails if one no longer fits.
* **On the 39 recorded calls,** the real count was at most 31% of the new bound. On 14 of them it was above the old one, by up to 875 tokens, which is
  about $0.0009 (all counted).

**What it changes for the coach's cuts.** Each cite call and each repair now counts $0.006 more before it starts. What a call really costs is
what gets recorded, as before.

* **A call that ran before can now be refused,** but only when the run, the day or the month is within $0.006 of its limit. The card then keeps the
  harvested cite, as for any refused cite call today.
* **While the call runs,** those $0.006 are held too. A second cut running beside it could be refused in the same narrow case.

### How it was tested

**Failing first.** The changed test files ran against `43f47a3`'s code with only the new names added: 42 failed and 402 passed, each failure at its own check.
The six new cases that pass there hold what must stay so, such as a cancel and an abstract page, and the breaks below cover them.

**The failures of ruling 4** each ran through the whole job, with the step wired in the test alone: the reader breaks, an answer is refused after its
repair, a call is declined, the model is unavailable, a call is cut off at minute 14, no money is left, and no time is left. Each job was compared with the same
job without the step. The card, its cite, the job's outcome, the articles tried and their stages are the same. The cost and the line's time and money are
the step's own. In the five cases with time left, the second article is still tried.

**Broken on purpose.** 18 breaks, one at a time, and the tests caught each one:

| Rule | Breaks |
|---|---|
| Whose credentials | No second check under the cite's own names; credentials kept by position, not by person; a name two authors could have; two people one author could be; a past role left as present |
| When it is asked | An unconfirmed author; an organization; credentials in the metadata |
| Failures | A cancel caught too; the error's text logged |
| The job | A repair not known as a cite call; an unknown cost not counted; a cut-off call that costs nothing; a page that never goes back to "cutting" |
| The rest | Linked pages off also stops the abstract page; the count without the wording; the wording's 6,000 made 5,000; the constant moved without the pin |

Two of them passed at first, so I added the test of credentials that may be somebody else's.

### What part 3 needs from this part

* **The wiring.** In the worker's container: `chooser=cite_chooser(guard)`, `credentials_only=True` and `linked_pages=False`. With no pin it gives no
  step, so the worker's cards stay the same until part 4.
* **A way to show the step in a test.** Setting `PROMOTED_CITE_CHOOSE_VERSION` in the test turns it on.
* **The test of ruling 4,** that the cite call goes only to Amazon's Haiku 4.5. Nothing here depends on the model.
* **The page's words** for credentials a model wrote.
* **ADR-0021.** Its part on the measured bound says that every other prompt keeps one token a byte. That is no longer so for `cite.choose`, and the web will use it
  from part 3.
* **For part 4:** the pin and the constant move together, and `cite.choose` joins the list of tied prompts in `test_promotion_manifest.py`.

### Deploys

None. The worker's own cards stay the same, and the coach's command line gets the code with its next build.

### One question from part 2

**Should the note that an author has no credentials be fixed on the command line, and when?** `cut` can name an author as having none when the cite has an
initial and the credentials have the whole name. I recommended fixing it in part 2. The rulings for part 2 keep the coach's cuts the same and don't name it, so I
left it alone. I recommend a small task of its own: it changes a note, never the cite.

## Part 3: the worker and the pages

### What was built

| Ruling | How it works now | Where |
|---|---|---|
| 1. The worker | `CitationService` gets `cite_chooser(guard)`, `credentials_only=True` and `linked_pages=False`. The constant is None, so no step is given and nothing is asked | [container.py](../../packages/debate_workers/src/debate_workers/container.py) |
| 2. Amazon alone | A test reads the file the worker routes with. It fails if the call or its repair goes to another model, or to Anthropic's own service. The worker's start already refuses a file that sends either to another provider | [test_cut_job_credentials.py](../../packages/debate_workers/tests/test_cut_job_credentials.py), [test_cut_job_anthropic.py](../../packages/debate_workers/tests/test_cut_job_anthropic.py) |
| 4. The card's page | The stored cite says whether a model wrote the credentials. If so the coach's new sentence shows, as its own sentence after any other part to check | [finished_card.py](../../packages/debate_core/src/debate_core/application/cut_jobs/finished_card.py), [page_words.py](../../packages/debate_core/src/debate_core/application/cut_jobs/page_words.py) |
| 4. Cut a card | The new sentence shows only when `PROMOTED_CITE_CHOOSE_VERSION` is set. It is None, so today's sentence stays | The same, and [cut.html](../../packages/debate_api/src/debate_api/templates/cut.html) |
| 6. The ADR and the runbook | The check of what is deployed also prints which `cite.choose` the worker asks for, or that it asks no model | [ADR-0021](../adr/0021-students-cut-a-card-on-the-tub.md), [cut-worker.md](../runbooks/cut-worker.md) |

### How it was tested

**Through the worker's own job,** with the step turned on in the test alone and a scripted model:

* The card has the credentials its article states, with their year. The Word file has them and no "unverified" mark. With no promoted version the same
  article gives the card it gives today, and no cite call is made.
* When the reader breaks, the answer is refused after its repair, or the model is unavailable, the card is there with its harvested cite. Part 2 holds the other
  failures of its ruling 4 through the job.
* An article that gives no credentials and links to its author's page: that page is never asked for.
* With $0.05, $0.03 and $0.015 left of the $0.75, the step makes two calls, one and none. The job never passes $0.75.

**On the tub,** a card with a model's credentials and a year opens, shows the new sentence, and its copy holds neither the sentence nor a mark. That an old
stored card still opens is held by part 1's test.

**Failing first.** Before the code, 7 of the first 9 worker cases failed, because the worker asked nothing. The other two expect no call. The page's words had 4
failures, and the runbook's check had 4. **Broken on purpose:** 12 faults, one at a time, and the tests caught each. Two passed at first, linked pages left on
and a count without the prompt's wording, so I added the case of the linked author's page and moved one amount of money.

### Other places that say what the model does

None was changed. Each stays true if a version is pinned, but says less than the whole. The proposed words are for the coach, and the policy's are the PM's.

| Where | Today | Proposed, for when a version is pinned |
|---|---|---|
| The card's page, first line (`cut_job.html`, and `gap_card_words` for a card with a gap) | "An AI model chose this passage and wrote the tag." | No change. The new sentence stands under the cite when it applies |
| ADR-0021, (6) point 2 | Quotes that sentence | No change |
| The data-use policy, students' cuts, item 6 | "The page tells the student that an AI model chooses the passage" | "The page tells the student that an AI model chooses the passage and looks in the article for the author's credentials" |
| Students and AI, on the team's site (a draft) | "the tool finds a published article and picks out a passage that supports it" | "the tool finds a published article, picks out a passage that supports it, and looks in the article for the author's credentials" |

### The sample pages

In `~/.debate-intelligence/t10-model-credentials/`, made by the site's own code from a made-up card:

* `1-credentials-an-ai-model-wrote.html`
* `2-credentials-no-model-wrote.html`
* `3-cut-a-card.html`, with the sentence that shows only once a version is pinned.

## Part 4: the replay, and no pin

**This section is how part 4 stood before the PM's ruling.** What came after is in [The release and the pin](#the-release-and-the-pin).

**1.1.0 is not released or pinned.** `cite.choose` stays a draft, and `config/promoted.yaml`, `prompts/prompts.lock.json`, the constant and
`test_promotion_manifest.py` are as they were.

### The figures

Counted on the 30 golden cards at `0662f3e`, from recorded answers. No model was called, nothing was recorded, and no held-out card was opened. The table for each
split is in [cite-accuracy.md](../data/cite-accuracy.md#a-students-web-cut-v1-e42-t10).

| The rule | No chooser | Web, with 1.1.0 | Result |
|---|---|---|---|
| Quals at least 0.65 (26 cards) | 0.077 | **0.538** | **Fails** |
| The rise's interval is above 0 | | +0.462, from +0.288 to +0.654 | Passes |
| Author, date, title, publication: none falls by more than 0.02 | 0.867, 0.900, 0.967, 0.833 | The same four | Passes |
| Credentials the named page doesn't state | 0 | 0 | Passes |
| A model's words shown as verified | 0 | 0 | Passes |

* **Cards with credentials:** 18 of 30, from 4. The cite score is 0.821, from 0.729.
* **No recorded answer with linked pages off:** 2 of 30, inside the limit of 5. They count above with their harvested cite. Run apart with linked pages on, both
  get credentials, and the one that is scored for quals scores 1.000. If both had an answer that good, the web would still be at most 0.577.
* **The coach's way on the same code** scores 0.731, as before. I ran it for comparison only, also with no model.

### Why the web is lower

| Cards | What happens on the web | Points of 26 |
|---|---|---|
| 14 | The model writes the credentials | 12.0 |
| 2 | The page's metadata states them, so nothing is asked | 2.0 |
| 6 | The page confirms no person as the author, so nothing is asked. The coach's way scores 4.0 on them | 0 |
| 3 | Asked, and nothing is written. The coach's way scores 0 on them too | 0 |
| 1 | No recorded answer. The coach's way scores 1.0 | 0 |

So the loss is in cards the rulings leave out, not in wrong credentials. **The threshold was my mistake.** I took 0.65 from the coach's 0.731, "less about 8
points of room", and didn't work out that the web's rules cap it at 20 of 26, or 0.769.

### What changes, and for whom

| When | Students | The coach |
|---|---|---|
| At the merge | Nothing | Nothing on the site. The runbook's check also names the version of `cite.choose` |
| Dev's next tub and worker deploy | Nothing: with no pin the worker asks no model for credentials, and both pages keep today's words | The same |
| Prod's next promotion | Nothing, for the same reason | Nothing. The coach's own prod cuts still don't ask |
| Once a version is pinned and deployed | Web cards get the credentials alone, and both new sentences can show | The coach's own prod cuts gain the step in full, with linked pages and the model's author and date |

### One question from part 4

**What must the web's quals score be for the pin?** The rulings say 0.65, and it stands until the PM changes it.

1. **Judge the web on what the step can do there.** Keep the clear rise, no fall in another field and both counts at 0, which all pass, and drop the level for the web.
   In its place, the coach's sample of ten new cards must pass before `dev` is promoted to `main`, so that prod waits for it. The release and the pin are then one
   small commit. **I recommend this.** It would be decided after seeing the result, which is its weakness, and the sample is the check that nobody has seen.
2. **Keep 0.65 and don't pin.** Students keep cards with few credentials until something raises the score.
3. **Ask about more cards.** Asking when no author is confirmed would show credentials beside an author the site only guessed. Reading linked pages needs a new
   policy sentence and the coach's approval. Both undo rulings of 2026-12-30.

## The release and the pin

### The PM's ruling on the pin, 2026-12-31

Option 1. The 0.65 line no longer decides the pin, and stays a recorded miss at 0.538. The whole ruling is in the third [PM review](#pm-review) below. The
brief asks for:

1. The release of 1.1.0, shown to change no request.
2. The pin under `high_volume`, with the constant in the same commit and the tied test.
3. In cite-accuracy.md, dated: the miss, why it was pinned all the same, what guards prod, and that a later version must score at least 0.538 the web's way.
   `--rule web` gets that level.
4. The coach's sample in the runbook's promotion steps, so that it can't be overlooked.
5. This report says what changes and for whom. A demand for a new report stops the work.

### What was built

* **The release and the pin are one commit, `4ed753e`.** It sets the prompt's status, its entry in the lock file, the pin and `PROMOTED_CITE_CHOOSE_VERSION`. It
  also corrects the comments and tests that said none is promoted.
* **The web rule's level is 0.538** in `tests/evals/cites/comparison.py`, and its docstring says that it is the pinned version's own score the web's way.
* **The runbook's step is `cite_choose_sample`,** a read-only block. It compares the pins on `origin/dev` and `origin/main`. It says `STOP` until the sample's row
  for dev's version says `Passed`. It is the first step of every promotion and comes again just before the merge.
* **The constant is read through a small function (`33f9045`).** With a version pinned, the type check called the case of no pin impossible and failed. That case has to
  stay, for when the pin is taken out. Nothing else about the step changed, and the file passes the type check with the pin and without it.
* **`v1-e05-t26` is merged in.** Its new prices made one conflict, in `test_cut_job_anthropic.py`. The cite call there is now counted at the new price.

### The release changes no request

A recorded answer is found by the prompt's id, version, variables and schema, and the status isn't one of them. I also replayed the recorded answers before the
release, after it, and again after merging `v1-e05-t26`. No model was called.

| Replay | Score before and after | Difference between the reports |
|---|---|---|
| 30 golden cards, the web's way | 0.821 (quals 0.538) | Only the prompt's status and the commit |
| 30 golden cards, the coach's way | 0.880 | The same |
| The second set, 13 cards | 0.931 | The same |

The folder of recorded answers holds 85 files before and after. The two golden cards that had no recorded answer the web's way still have none.

**The promotion check asks for no report.** `compare_evals.py gate` between `origin/main` and this branch passes, and says "`cite.choose` (high_volume): not
pinned → 1.1.0, gated by name only". So nothing automatic compares this prompt's scores, which is why the runbook's step matters.

### What changes with the pin, and for whom

| Who | When | What |
|---|---|---|
| Everybody | At the merge | Nothing that runs |
| Students' web cuts in dev | After the next deploy of the tub and then the worker, with cutting off first and never on a Wednesday | A card whose page confirms an author and states no credentials gets the ones the article states, and nothing else from the model. Both of the coach's new sentences can show. About $0.008 more a card at the middle and $0.013 at the worst (estimated: the proposal's counts, plus the 10% that `v1-e05-t26` adds) |
| The coach's command line on dev | Nothing | Dev's setting already asks for 1.1.0 |
| The coach's command line on prod | The next stable build after the promotion | The step in full: author, date and credentials, and up to three linked pages. Until then prod asks nothing |
| `find`, `search --auto-cut` and `daily` | With the command line they are part of | The same as `cut`, because they cite through the same code. `fetch` asks no model |
| Students' web cuts in prod | After the coach's sample, the promotion, and prod's deploys of the tub and then the worker | The same as in dev |
| The evals of card spans | Nothing | They don't ask for a cite |

**Turning it off again** was tried. With `4ed753e` reverted, the worker and the command line ask nothing, Cut a card shows its old sentence, and 759 tests pass. I
then undid the revert. A pull request lands on `dev` as one commit, though, so reverting that commit would also take out the runbook's step and the sample's record.
The runbook says to take out the release and the pin and keep the record.

### How it was tested

* **Neither half passes alone:** the pin without the constant fails 1 test, the constant without the pin 3, and the pin without the release 1.
* **The web rule** failed first at 0.538 under the old level. Now 0.538 passes and 0.537 fails.
* **The runbook's step** runs in the operator's shell, zsh, with a made-up version. Three planted faults were caught: `STOP` printed as `OK`, a `Failed` row that passes, and
  a zsh quirk that made my first version say `OK` when it couldn't read the pins. The first two were caught on the final wording as well.

### Questions for the PM

None of them holds up the merge.

1. **Should all ten cards of the sample be web cuts?** On the command line a role can come from the author's own page, which the article doesn't state, so a right card
   would fail. The command line also doesn't say that a model wrote it. **I recommend yes.** The runbook has your words, at least five, and says that all ten may be.
2. **Should the promotion pull request's template also name the step?** It is in `.github`, outside this task's packages, so I left it. **I recommend a one-line task**
   before the next promotion.
3. **Is it right that the cards are taken in the order they were cut, and none is swapped?** I added that, so that nobody can pick the sample, and that only counts are
   recorded. **I recommend keeping both.**

## The proposal

*As accepted at `00aec49`, and changed by [the rulings](#the-pms-rulings-2026-12-30). Its line numbers and its account of the code are from before
part 1.*

### 1. What each cut gets today

Both cuts use the same `CitationService`. The worker builds it without a chooser
([container.py:344](../../packages/debate_workers/src/debate_workers/container.py#L344)). The command line passes one
([container.py:709](../../packages/debate_cli/src/debate_cli/container.py#L709)) when dev's `models.cite_choose_version` is set.

| Step in `CitationService.resolve` | The coach's cut in dev | A web card |
|---|---|---|
| Read the page's own metadata, a PDF's metadata and Crossref | Yes | Yes |
| Read an arXiv paper's abstract page | Yes | Yes (`v1-e42-t33`) |
| Check the author line, printed date and account names | Yes | Yes |
| Read the article's passages about each author, such as a bio | Yes | **No** |
| Read up to 3 linked pages: the author's page or a paper's full text | Yes | **No** |
| Ask `cite.choose` for the author, the date and the credentials | Yes | **No** |
| Credit an organization's own statement to it | Yes, after an answer | **No** |
| Mark a past role "former" | Yes | Only for a role in the page's metadata |
| Give an old role its year | Yes | Only for a role in the page's metadata |
| Name the authors left without credentials | Yes | **No** |

All five "No" rows hang on one test, `if self._chooser is not None`
([citation_service.py:716](../../packages/debate_core/src/debate_core/application/citation_service.py#L716) and [739](../../packages/debate_core/src/debate_core/application/citation_service.py#L739)).

**Two settings keep it that way.** The worker's own check refuses `cite_choose_version` as a draft
([worker_settings.py:55](../../packages/debate_core/src/debate_core/application/cut_jobs/worker_settings.py#L55)). `_refuse_a_cite_choose_version_in_prod` refuses it for the command
line in prod. The worker never reaches that second check, because it builds its settings directly.

So the coach's own cuts in prod have no chooser either. "As the coach's cuts do" means the coach's cuts in dev.

### 2. What it brings

I copied the dev store on this Mac on 2026-12-30 and ran today's code over it, with the network blocked and no model. It holds 208 cards from
171 saved sources. One source belongs to a held-out golden card, so it was left out unread. That leaves **207 cards from 170 sources**.
Students' web cuts are in the cloud and aren't in these counts.

**What the saved cards carry now (counted, all 208).** 80 have credentials: 75 written by the model, and 5 from the page's metadata or
Crossref. Among the coach's 38 newest cards with a confirmed author (since 2026-12-25), 14 have them.

**What today's code finds on the same sources (counted).** "Shown a role" means the text given to the model states a role for the confirmed
author. It doesn't mean that the model writes it.

| | Sources, of 170 | Cards, of 207 |
|---|---|---|
| A person is confirmed as the author | 118 | 141 |
| **A web card today:** credentials from metadata or Crossref | **6** | **8** |
| **With the chooser:** those, or shown a role | **54** | **68** |
| The same, without the article's passages (`v1-e09-t42`) | 25 | 30 |
| The same, without linked pages (`v1-e09-t42`) | 53 | 67 |
| The same, without the cut-off bio rule (`v1-e09-t52`) | 54 | 68 |
| Confirmed author, and still nothing to show | 64 | 73 |

* **The article's passages do nearly all the work.**
* **The linked-page row is an undercount.** Today's code asks for 33 more pages that aren't saved here. `v1-e09-t52` found a credential on
  the linked pages of 21 of 30 sources, so the real gain is larger.
* **`v1-e09-t52`'s other rules add no credentials.** They mark a past role "former" and give an old one its year.
* **`v1-e09-t101`, `t102` and `t103` aren't built.** `v1-e09-t52` counted 41 sources, of 238, that state a credential the tool misses. That is
  the most those three could add.

**The 74 credentials the model wrote on these cards, against today's check (counted):**

| Written by | Pass today | Without the article's passages | Without linked pages |
|---|---|---|---|
| `cite.choose` 1.0.0, 57 cards | 27 | 18 | 27 |
| `cite.choose` 1.1.0, 17 cards | 16 | 5 | 15 |

The 30 older failures are why only 1.1.0 should reach students. It may use only words the page says about that author.

### The main risk: a model's author or date becomes a gap

This isn't in the spec, and it decides the design.

A value the model chose is never "verified". The web treats an unverified author or date as a gap: it takes the value out, prints
`[ADD AUTHOR]`, and blocks copying until the student types it in. The credentials go with the author. A cut from a sentence also moves on to
the next article, which costs more.

So if the web takes the model's author and date, as the command line does:

* **Cards that are finished today would get a gap.** On the saved cards, the model had chosen a different author from today's confirmed one on
  6 cards and a different date on 3 (counted).
* **Nothing is gained in return.** On 16 cards the model named an author where today's code confirms none (counted). Each would still be a gap.

**Recommended: on the web, take only the credentials.**

* The author and date stay as the page states them, exactly as today.
* Credentials are kept only when they are for the confirmed author.
* The model isn't asked when no person is confirmed as the author, or when the page's metadata already gives credentials. That leaves 112 of the
  170 sources (counted).

The cost is that a wrong author in the page's metadata stays wrong, as it does today. The card's page already says the author may be wrong.

### 3. The wiring

**What moves.** `_cite_chooser` is in the command line's container, which the worker may not import. Its rule moves into
[cite_choice.py](../../packages/debate_core/src/debate_core/application/cite_choice.py): which version is used, and whether a prompt file has it. Both containers call it. The version
comes from one constant tied to the pin in `config/promoted.yaml`, as `CARD_MARK_AGAIN_VERSION` is. Dev's setting still overrides it on the
command line. The worker keeps refusing that setting.

**What else changes in shared code:**

| Change | Why |
|---|---|
| A "credentials only" way to use the answer | The risk above |
| A switch for linked pages, off on the web at first | [Section 6](#6-which-company-the-call-goes-to) |
| Any failure in the step keeps the harvested cite | [Section 5](#5-when-the-step-fails) |
| The job's page keeps saying it is checking the card | `WatchedModel` takes any call after the markup for a new passage ([limits.py:335](../../packages/debate_core/src/debate_core/application/cut_jobs/limits.py#L335)) |

**Which pages the worker would fetch.** With linked pages off: none beyond today's article and arXiv abstract page. If they are turned on
later: at most 3 for each article cut, on the article's own site, or a paper's full text from its abstract page.

**Each would go through the worker's own fetcher.** The worker builds one `HttpArticleFetcher` and gives it to both the articles and the cite
pages. A linked page takes this path:

| Rule | Where |
|---|---|
| One try, 15 seconds, inside the job's 10 fetches, none after minute 8 | [limits.py:277](../../packages/debate_core/src/debate_core/application/cut_jobs/limits.py#L277) |
| The same fetcher as the article | `FileCitePages.fetch` calls `fetch_once` ([http_fetcher.py:322](../../packages/debate_core/src/debate_core/integrations/http_fetcher.py#L322)) |
| Public addresses only, and the refused hosts, at every redirect | [http_fetcher.py:431](../../packages/debate_core/src/debate_core/integrations/http_fetcher.py#L431) and [451](../../packages/debate_core/src/debate_core/integrations/http_fetcher.py#L451) |
| robots.txt, at every redirect | [http_fetcher.py:495](../../packages/debate_core/src/debate_core/integrations/http_fetcher.py#L495) |
| At most 5 MB, and 1 second between requests to a host | [http_fetcher.py:396](../../packages/debate_core/src/debate_core/integrations/http_fetcher.py#L396), `config/cut_worker.toml` |
| The page that answers is on the same site and names the author in full | `_believed` in [author_sources.py](../../packages/debate_core/src/debate_core/application/author_sources.py) |

### 4. Cost and time

**From the saved usage records (counted).** These are the coach's 61 dev cuts that used `cite.choose` 1.1.0. Each figure includes the repair,
the one second try the guard gives an answer that fails its checks.

| One cite | Middle | 95 of 100 were under | Worst |
|---|---|---|---|
| Cost | $0.0075 | $0.0096 | $0.0119 |
| Model time | 4.5 s | 7.2 s | 8.7 s |

* **34 of the 61 needed the repair.** That is why the middle is above the $0.004 a card in `v1-e09-t42`'s report. `v1-e09-t89` will log why an
  answer was refused. It isn't a reason to wait.
* **Worst for one job:** three articles cut, so about $0.036 (estimated, three times the worst).
* **Reading the page** takes 0.2 s at the middle and up to 1.5 s on this Mac (counted). It wasn't measured on Lambda.
* **Linked pages,** if they are turned on, add at most 15 s for each article.

**Can a cut still not pass $0.75?** Yes, with one small fix.

* Before every call the budget guard adds what the job has spent to the most the call could cost. It refuses the call if the sum passes $0.75.
  The cite call and its repair go through that guard, because the worker's one `StructuredOutputGuard` makes them.
* On the saved sources the guard would hold $0.012 for the call at the middle and $0.018 at the worst (counted). For the repair it would hold
  about $0.03 (estimated).
* **The fix.** For this prompt the guard counts the text sent but not the prompt's own wording. On a short article it can therefore count about
  $0.002 too little (estimated from the recorded token counts). A cut already within $0.002 of the limit could pass it. The build adds the wording to
  the count, so ac3 is true as written. The cap isn't touched.

**When too little money is left,** the guard refuses the cite call and the card keeps its harvested cite. A job would have to have spent more
than about $0.70 first. The dearest of the 61 cuts had spent $0.24 (counted).

**The time limit holds.** A model call starts only with 120 s left before minute 14, and is cut off at minute 14. Lambda stops the job at minute
15. Each cite call also has its own 60 s limit. After minute 12 no cite call starts, and the card keeps its harvested cite.

**One cost to know about.** If a cite call is cut off, nobody knows what it cost, so the job counts at the full $0.75 against the day's money.
That is today's rule for every call, and I would keep it.

### 5. When the step fails

**The student gets the card with the harvested cite, never no card.** The step runs after the card is cut and marked, and before it is saved.

Today the chooser already does this for a refused answer, a refused budget and a model that can't be reached
([cite_choice.py:751](../../packages/debate_core/src/debate_core/application/cite_choice.py#L751)). Three things aren't covered, and the build closes them:

| Gap today | What the student would see | The fix |
|---|---|---|
| An unexpected error, such as a page the reader can't parse | The job fails, with no card | Catch every error in the step, and log its type alone |
| A cite call that runs out of time marks the whole job as out of time | A card with a gap may say that the cut was stopped | A cite call never sets the job's outcome |
| A failed cite call marks the model as unavailable | The wrong reason, if a later article gives no card | The same |

A prompt that is missing from the image is different. The worker refuses to start, as it does for any wrong setting.

### 6. Which company the call goes to

| | Dev's web worker | Prod's web worker |
|---|---|---|
| Company | Amazon (Bedrock) | Amazon (Bedrock) |
| Model | Claude Haiku 4.5 | Claude Haiku 4.5 |
| Route | `high_volume` in `config/model_routing.prod.yaml`, the file both workers read | The same |

It is the route that already reads the student's sentence. If anyone moved it to Anthropic's own service, the worker would refuse it, because
only the two card prompts may go there. A test will hold that for this prompt.

**Would any words stop being true?** I checked each one:

| Words | With the article alone | With linked pages |
|---|---|---|
| Policy: Anthropic only "for choosing the passage and marking it up, and for nothing else" | True | True |
| Policy: "the text of the fetched article may be sent to a model" | True | **No.** The author's page isn't the fetched article |
| Policy: "a publisher receives a request for its page" | True | True, but it may get up to 3 more requests |
| Cut a card: "Your sentence and the article are sent to Amazon" | True | **Not the whole of it** |
| Students and AI: "the student's sentence and the article go to Amazon" | True | **Not the whole of it** |

**Recommended: Amazon, and the article alone.** Then none of the words changes. Linked pages come later, after the coach approves a policy
sentence and a change to both pages.

**One policy sentence to read with care.** Item 7 of the E42 gate says "The site never shows the student the value it could not confirm". It comes
right after the four parts a student can type in: author, title, publication and date. I read it as being about those four. If it also covers
credentials, showing any that a model wrote needs a policy change first ([question 5](#questions-for-the-pm)).

### 7. Prod's steps, in order

1. **`v1-e09-t101` is merged.** `v1-e09-t52` found one stored card that probably credits its author with the role of a person
   the document quotes. That would be a false claim in a round.
2. **Release `cite.choose` 1.1.0.** It is still marked `draft` and isn't in `prompts/prompts.lock.json`.
3. **Pin it under `high_volume`** in `config/promoted.yaml`, with the constant, in one pull request. The promotion check only lists a
   `high_volume` pin and compares nothing. So the numbers below go in that pull request, and the PM rules on them.
4. **Dev first,** by [the order of the deploys](../runbooks/cut-worker.md#the-order-of-the-deploys): cutting off, the tub, the worker, the
   check, cutting on. The tub must go first, because an older one can't read a card with a dated role.
5. **The operator makes one dev web cut that has credentials** (ac4), and the coach reads a sample.
6. **Promote `dev` to `main`,** then the same order in prod. Cutting stays off there until `v1-e42-t06` says otherwise.

**No setting and no Terraform.** Both workers read one settings file, and the version comes from the pin. The worker's role may already call Haiku
4.5, because it is granted the prod file's `high_volume` route.

**The metric and the threshold I recommend.** Replay the recorded answers on the 30 golden cards, the way the web would use them, against the
same code with no chooser. It needs no new model call.

| Rule | Threshold | Today, used as the command line does (counted) |
|---|---|---|
| Quals score | At least 0.65, and its rise is clear of chance (interval above 0) | 0.731 |
| Any other field's score | Falls by at most 0.02 | Can't fall: the web keeps the page's values |
| Credentials the named page doesn't state | 0 | 0 |
| Model's words shown as verified | 0 | 0 |
| The coach's sample of 10 dev web cuts with credentials | 0 that belong to somebody else | Not run |

The 0.65 is my judgement: 0.731 less about 8 points of room. The web's own score may differ from 0.731, and the replay will say.

**The coach's own prod cuts gain it in the same step.** Once the pin exists, prod's command line uses it, as it does `card.mark_again`. There it
works in full, with linked pages and the model's author and date, because the policy leaves the coach's own cuts out. Keeping the two apart
would need a second pin for no gain.

### 8. The words

Every sentence marked **NEW** or **CHANGED** is the coach's to approve. *The two about no credentials were approved in other words on 2026-12-30:
see [the rulings](#the-pms-rulings-2026-12-30).*

| Where | When | Words |
|---|---|---|
| Card's page | A model wrote the credentials | **CHANGED:** "Check the author's credentials in the article. An AI model wrote them, and this site could not confirm them." |
| Card's page | No model wrote them, and the site still can't confirm them | Unchanged: "Check the author's credentials. This site could not confirm them." |
| Card's page | A confirmed author, and no credentials | **NEW:** "This site found no credentials for the author. Look for them in the article." |
| Card's page | Several authors, and only some have them | **NEW:** "This site found no credentials for some of the authors. Look for them in the article." |
| Cut a card | Always | **CHANGED:** "An AI model chooses the passage, and writes the tag and the author's credentials." |
| Cite form | Always | No change |
| Word file and copy | Always | No "unverified" mark (`v1-e42-t11`), and a test on such a card |

* **"Found none" is true even when the step failed.** "The article gives none" would not be.
* **The link.** The spec wants the page the credentials came from. With the article alone, that is the article, which the page already links. If
  linked pages are turned on, the card must also store the author's page address. Today it is only inside the field's audit text.
* **The line isn't shown** when the author is an organization, or when the author is a gap or was typed in by the student. The student is already
  looking for the author then.

**The gaps a student fills in.** The form asks for four parts only: author, title, publication and date. Credentials aren't one, and I wouldn't add
them.

**A missing credential never blocks saving a card.** The fields a cite must have don't include credentials
([citation.py:36](../../packages/debate_core/src/debate_core/domain/citation.py#L36)), and copying is blocked only by the four gaps. On the saved cards, 43 are verified with no credentials
(counted). The build adds a test for the web page, the copy and the Word file.

### 9. Should the plain line come first, and alone?

**Yes.**

* It would show on 133 of the 141 cards with a confirmed author today (counted), so it helps now. With the chooser, that falls to about 73
  (counted as cards with nothing to show the model).
* The tub writes it from the card it already stores. So it needs only a tub deploy, and it also works on cards already cut.
* It needs no pin, no policy change and no other task. It needs only the coach's yes to two sentences.

### 10. The build, in parts

| Part | What | Main files | Waits for |
|---|---|---|---|
| 1 | The plain line | `cut_jobs/finished_card.py`, `cut_jobs/page_words.py`, `cut_pages.py`, `cut_job.html` | The coach's words |
| 2 | Shared code: credentials only, linked pages off, no failure costs a card, the call's full cost counted | `cite_choice.py`, `citation_service.py`, `author_sources.py`, `cut_jobs/limits.py`, `models/usage_router.py`, the command line's `container.py` | The PM's ruling |
| 3 | The worker uses it, and the page says a model wrote them | The worker's `container.py`, the files of part 1, `cut.html`, ADR-0021, the runbook's check of what is deployed | Part 2, the coach's words |
| 4 | The replay, the release and the pin | `prompts/cite/choose@1.1.0.md`, `prompts.lock.json`, `promoted.yaml`, `scripts/run_cite_eval.py`, `docs/data/cite-accuracy.md` | Part 3, `v1-e09-t101` |
| 5 | The deploys and the dev web cut | None | Part 4, the operator |
| Later | Linked pages on the web | The policy, both pages, `author_sources.py`, `finished_card.py` | The coach's policy sentence |

Until part 4 pins a version, the worker has none to use and gives the harvested cite. So parts 2 and 3 can merge without changing a student's card.

**Open tasks that change the same files** (from the specs on `dev`, 2026-12-30):

| Files | Tasks |
|---|---|
| Cite and author readers | `v1-e09-t80`, `t89`, `t97`, `t99`, `t101`, `t102`, `t103` |
| `limits.py`, `runner.py` | `v1-e42-t14`, `t18`, `t34`; `v1-e43-t07` |
| The worker's `container.py` | `v1-e42-t11`, `t14`, `t16`, `t21`, `t33`, `t40`; `v1-e09-t70`, `t79`; `v1-e43-t05`, `t07`, `t10`, `t12` |
| The card's page and its words | `v1-e42-t21`, `t35`; `v1-e09-t79`, `t83`, `t96`; `v1-e43-t05` |
| `promoted.yaml` | `v1-e42-t12`, `t13`, `t17`; `v1-e09-t76`, `t84`, `t85` |

`v1-e42-t35` rewrites the same page words for the coach, so part 1 should merge before it starts. `v1-e09-t103` brings a new prompt version, which
will need its own recording and its own move of the pin.

## Questions for the PM

*All eleven were answered on 2026-12-30: see [the rulings](#the-pms-rulings-2026-12-30).*

1. **Is the plain line built first and alone (part 1)?** I recommend yes.
2. **On the web, is only the model's credentials used, and never its author or date?** I recommend yes. Otherwise some finished cards get a gap.
3. **Does the web show the model the article alone at first, with no linked page?** I recommend yes. It keeps every sentence true, and costs 1 of the
   54 sources on today's saved pages. The real loss is larger, because 33 pages aren't saved here.
4. **Does the call stay on Amazon's Haiku 4.5, with the worker refusing any other company for it?** I recommend yes.
5. **Does "the value it could not confirm" in the policy's item 7 mean only the author, title, publication and date?** I recommend yes. If you read
   it wider, the coach must approve a policy change before part 3.
6. **Does prod take version 1.1.0 once `v1-e09-t101` is merged, without waiting for `t102` and `t103`?** I recommend yes.
7. **Is the threshold right?** I recommend a quals score of at least 0.65 with a clear rise, the two counts at 0, and the coach's sample of 10.
8. **Do the coach's own prod cuts gain it with the same pin?** I recommend yes.
9. **May part 2 correct the guard's count for this prompt?** I recommend yes. It makes the guard stricter and raises no cap. `search.claim` has
   the same small gap today, so say whether that goes in too. I recommend a task of its own.
10. **Who fixes the author's name that stays in a stored card?** See [Follow-up work](#follow-up-work). I recommend part 1, as a small fix with
    its own test. It would then need a worker deploy as well, but the line itself doesn't wait for that.
11. **Is each part its own session and pull request?** I recommend parts 1, 2 and 3 with 4 as three sessions.

## Only the coach can decide

* **The sentences** marked NEW or CHANGED in [section 8](#8-the-words).
* **Whether a debater should see credentials a model wrote** when the site can only say "check them". The Word file and the
  copy carry no mark, so the card's page is the only place that says so.
* **The policy sentence and the two pages' words,** if linked pages are ever turned on.
* **The added spending in prod.** The spec gives the coach any change to it. It is about $0.0075 a card for the web and the same for the coach's
  own prod cuts, inside the caps that stand.
* **The sample:** whether 10 dev web cuts are good enough for students.
* **When cutting is turned on,** as today.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| The one build node | PARTIAL | Parts 1 to 4 of 5 are built, and 1.1.0 is released and pinned. Part 5 is the operator's and the coach's |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal is ruled on | PASS | Accepted with changes on 2026-12-30: see [the rulings](#the-pms-rulings-2026-12-30) |
| ac2: a web card carries the credentials, and the harvested cite when the step fails | PASS | `test_cut_job_credentials.py`, through the worker's own job, shown failing first. The version it uses is now the pinned one |
| ac3: no cut passes $0.75, and each added page obeys the worker's rules | PASS | The same file, at `v1-e05-t26`'s prices: near the limit the step makes two calls, one or none, and the job never passes $0.75. No page is added: linked pages are off, and a test holds that none is asked for |
| ac4: the page's words, and one dev web cut | NOT RUN | The words, the line for a card with none and the Word file pass their tests. The dev web cut is the operator's. It can have the credentials after the next deploy of the tub and then the worker |
| ac5: an arXiv link carries the abstract page's cite | NOT RUN here | Built by `v1-e42-t33`, whose Goal is still InProgress for the operator's check. Left out of this task by the brief |

The Goal stays InProgress, so this merges as partial.

## Files changed

**The release and the pin:**

* `prompts/cite/choose@1.1.0.md`, `prompts/prompts.lock.json`, `config/promoted.yaml`.
* `debate_core`: `application/cite_choice.py`, and words only in `application/settings.py` and `application/cut_jobs/page_words.py`.
* `debate_workers`: a docstring in `container.py`.
* The eval: `tests/evals/cites/comparison.py`, and a docstring in `scripts/run_cite_eval.py`.
* Tests: `test_promotion_manifest.py`, `test_cite_choose_version_setting.py`, `test_cut_command.py`, `test_cut_job_worker.py`, `test_cut_job_anthropic.py`,
  `test_cut_job_parity.py`, `test_cut_job_credentials.py` (a docstring), `test_cite_comparison.py`, `tests/scripts/test_promotion_cite_sample.py` (new).
* Documents: ADR-0021, `docs/data/cite-accuracy.md`, the runbooks `dev-to-main-promotion.md`, `prompt-promotion.md` and `cut-worker.md`, and this report.

**Parts 3 and 4:**

* `debate_workers`: `container.py`.
* `debate_core`: `application/cut_jobs/page_words.py`, `application/cut_jobs/finished_card.py`.
* `debate_api`: `cut_pages.py`, `templates/cut.html`.
* The eval: `scripts/run_cite_eval.py`, `tests/evals/cites/runner.py`, `tests/evals/cites/comparison.py`.
* Tests: `test_cut_job_credentials.py` (new), `cut_worker_world.py`, `test_cut_job_anthropic.py`, `test_cut_job_settings.py`, `test_cut_page.py`,
  `test_cut_page_words.py`, `test_run_cite_eval.py`, `test_cite_comparison.py`, `tests/scripts/test_tub_cut_runbook.py`.
* Documents: ADR-0021, `docs/runbooks/cut-worker.md`, `docs/data/cite-accuracy.md` and this report.

**Part 2:**

* `debate_core`: `application/cite_choice.py`, `application/citation_service.py`, `application/cut_jobs/limits.py`, `application/budget.py` (a docstring),
  `integrations/models/measured_input.py`, `integrations/models/usage_router.py`. Neither `domain` nor `evidence` changed, nor did `author_sources.py`.
* `debate_cli`: `container.py`.
* Tests, all in `debate_core`: `test_cite_choice.py`, `test_cite_choice_in_a_cite.py`, `test_cite_choose_version_setting.py`, `test_author_sources.py`,
  `test_arxiv_cites.py`, `test_cut_job_limits.py`, `test_cut_job_runner.py`, `test_card_call_pricing.py`, `test_promotion_manifest.py`.
* This report.

**Part 1:**

* `debate_core`: `application/cut_jobs/finished_card.py`, `application/cut_jobs/page_words.py`, `application/cite_gaps.py`. Neither `domain` nor
  `evidence` changed.
* `debate_api`: `cut_pages.py`, `templates/cut_job.html`, and a comment in `static/cut.css`.
* Tests: `test_cut_page_words.py`, `test_finished_web_card.py`, `test_cut_job_runner.py`, `test_cut_page.py`.
* This report.

`origin/dev` was merged in first (`715c5e3`). It has since gained `v1-e42-t31`, which merges with no conflict (checked, not merged).

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| Part 1: 6 (18 cases) | 0 | About 0.5 (measured) |
| Part 2: 15 (46 cases), and 2 more cases of existing tests | 2 | About 15 on a very busy Mac, run one after another (measured) |
| Parts 3 and 4: 9 (19 cases), and more cases of 5 existing tests | 0 | About 15 on a very busy Mac, run one after another (measured) |
| The release and the pin: 2 (5 cases), and more cases of existing tests | 2 | About 1 (measured) |

The two removed with the pin were replaced. One held that a cut with no version set asks no model. The other held the constant to the pin, which the tied prompts' test
now does.

The two removed in part 2 were replaced. One held that a configuration error at the call ends the cut, which ruling 4 changes. The other held that the pin
is absent, which the test of the constant and the pin now covers.

## Checks

**The release and the pin:**

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| `ruff check .`, `ruff format --check .` | OK |
| `pyright`, the whole project | 0 errors, after `33f9045`. It found 1 error before that |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 kept, 0 broken; OK |
| `compare_evals.py gate`, from `origin/main` to this branch | Passes, and asks for no report |
| The affected set, once: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit** on a busy Mac, at 69% of the first pass. No test had failed. It never reached the slow tests. The selection was 673 files, because `settings.py` changed |
| The changed test files and every file that names the changed code, by name: 51 files | 2,931 passed |
| The slow tests of 11 of the 12 selected files that have them, by name | 110 passed, 1 skipped (LibreOffice isn't installed here) |
| After `33f9045`: the tests of the step, the worker, `cut`, the manifest, the runbooks and `tests/docs` | 754 passed |
| The smoke tests of `cut`, `find` and `daily`, by name, because the pin reaches those commands | 20 passed, before `v1-e05-t26` was merged in |

**Left to the pull request's CI,** which must be green before the merge: the rest of the affected set, the slow tests in
`tests/scripts/test_affected_tests_planted_breaks.py`, `tests/smoke`, and the command line's `bucket_mode` tests. No file in the last two changed. The change to
`settings.py` makes CI run every test.

The two browser files that failed once in the last part, `test_cut_page_in_chromium.py` and `test_web_cut_dev_journey.py`, passed at the first try.

`origin/dev` has since gained only the refreshed `ROADMAP.md` and docs index, which merge with no conflict (checked, not merged).

**Parts 3 and 4:**

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| `ruff check .`, `ruff format --check .` | OK |
| `pyright`, the whole project | 0 errors |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 kept, 0 broken; OK |
| The worker's tests and the changed page, words and runbook tests, after part 3 | 440 passed |
| `tests/evals/cites`, after part 4 | 124 passed |
| The affected set, once: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **The first pass is whole: 175 files, 6,631 passed.** The slow pass was **stopped at the 600-second limit** after 86 of its 96 tests, and **6 of them had failed** |
| The two files those 6 are in, by name: `test_cut_page_in_chromium.py`, `test_web_cut_dev_journey.py` | 45 passed |
| The other three files with slow browser tests, by name | 51 passed |

**The 6 failures.** They are browser tests of the cut pages, and all 6 passed when their two files ran again on the same code. A third run of those files with 11 workers, as
in the affected set, passed 43 of the 45 before its 115-second limit. The stopped run printed no reason for the failures, so I can't say what caused them. The Mac was very
busy, and the type check ran beside them, so I think they ran out of time. The two runs by name cover all 96 slow tests, so CI should be watched on these two files.

**Left to the pull request's CI,** which must be green before the merge: `tests/smoke` and the command line's `bucket_mode` tests. No file in either changed.

`origin/dev` has since gained `v1-e42-t38`. It shares no file with this branch and merges with no conflict (checked, not merged).

**Part 2:**

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | OK |
| The nine changed test files | 444 passed |
| `ruff check .`, `ruff format --check .` | OK |
| `pyright`, the whole project | 0 errors |
| `lint-imports`, `scripts/check_thin_handlers.py` | 24 kept, 0 broken; OK |
| The affected set, once: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit** on a busy Mac, at 81% of the first pass. No test had failed. It never reached the slow tests. The selection was 520 of 1,022 files |
| The 60 test files that name the changed code, by name | 3,519 passed |
| The slow tests in those 60 files | There are none |

**Left to the pull request's CI,** which must be green before the merge: the rest of the affected set and its slow tests, `tests/smoke`, and the command
line's `bucket_mode` tests. No file in either of those two changed.

**A mistake of mine.** Two of my commands started the whole suite, because their list of files came out empty. The rule is never to do that. Each was
stopped at its 115-second limit with no failure, and I count neither as a result.

**Part 1:**

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py` | OK: 849 tasks |
| `uv run scripts/check_links.py` | OK: 5,770 links and anchors |
| `uv run scripts/check_command_blocks.py --base origin/dev` | OK |
| The four changed test files | 269 passed |
| `ruff check` and `ruff format --check` on both packages | OK |
| `pyright`, the whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `scripts/check_thin_handlers.py` | OK |
| The affected set, once: `.venv/bin/python scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at its 600-second limit** on a busy Mac, at 99% of the first pass. No test had failed. It never reached the slow tests |
| The slow browser tests of the changed page, by name: `test_cut_page_in_chromium.py`, `test_tub_look_in_chromium.py`, `test_web_cut_dev_journey.py` | 65 passed in 77 s |
| 15 test files that use the changed code directly, by name | 607 passed in 29 s |

**Left to the pull request's CI,** which must be green before the merge: the tests the stopped run didn't reach (the end of the first pass and the
other slow tests), `tests/smoke`, and the command line's `bucket_mode` tests. This is agreement 10's case of a run the 600-second bound stops.


## Deviations from the spec

None in parts 1 and 2. The spec on `dev` now has the rulings and the wider package list. In parts 3 and 4:

* **`tests/scripts/test_tub_cut_runbook.py` isn't in the spec's packages.** It holds the test of the runbook's check, which ruling 6 changes.
* **Part 4 stopped before the pin,** by ruling 9, because the quals score is below 0.65. The PM then ruled for the pin.
* **`tests/scripts/test_promotion_cite_sample.py` isn't in the spec's packages either.** It runs the runbook's new step, as the brief's fourth item needs.

## Decisions and assumptions

* **The line has the same box as the site's other things to check,** such as "Check the date. This site could not confirm it."
* **Part 2: the model's credentials are asked for with the whole request,** author and date candidates included. A shorter request would be a new prompt
  version, with its own recording.
* **Part 2: a cite call's failure at Anthropic would still be logged** with its HTTP status and type, as any other. It sets no mark.
* **Part 4: the eval's rule for the web also keeps the credentials rule's other counts,** such as a model's field that doesn't name its prompt. All are 0.
* **The coach's page of a student's cut doesn't show the line.** It shows none of the page's notes about the cite today.
* **An author the site only guessed gets no line.** The ruling says "a confirmed author".

**From the proposal:**

* **The replay used a stand-in for the model.** It recorded what the model would be shown and answered nothing. So the counts say what the page
  offers, not what the model would write.
* **A stored credential was tested** against every passage shown for its author, not only the ones the model had cited.
* **A repair was counted as the cite's** when it came straight after a cite call, in the same run and on the same model.
* **DOI records that aren't saved here** counted as not found.
* **The scratch copies** of the dev store were deleted at the end.

## Operator follow-ups

* **Part 5:** after the merge, dev's tub and then its worker are deployed by [the runbook's order](../runbooks/cut-worker.md#the-order-of-the-deploys), when the PM
  says so. Then one dev web cut with credentials closes ac4, and the coach reads the ten cards.
* **Before the next promotion,** the coach approves the new words of the data-use policy and of the Students and AI page, and they are on `dev`.
* **The coach** can open the three sample pages. The words on them are the ones approved on 2026-12-31.
* Parts 2 to 4 need no deploy of their own. They go out with the next one, by the runbook's order.
* **From part 1:** the coach has approved the four sample pages.
* After the merge, the tub's deploy for the line and the worker's for the withheld name, when the PM says so. See [Which deploys it
  needs](#which-deploys-it-needs).

## Follow-up work

* **A withheld author's name in the stored card** is fixed by part 1.
* **`cut` on the command line can say an author has no credentials when they do,** if the cite has an initial and the credentials have the whole name.
  It uses the rule in `author_sources.py`, which parts 1 and 2 left alone. See [the question](#one-question-from-part-2).
* **`search.claim`'s small gap in the budget guard** is a task of its own (ruling 9).
* **More than half of the cites inside a cut need a repair** (34 of 61, counted). Finding out why would nearly halve the step's cost. That is
  `v1-e09-t89`'s ground.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, as a partial: part 1 of 5, the plain line and the withheld name.

- **Read:** the whole change at 736931b against the rulings and the coach's words. The sentences are word for word, the line stands under the cite, and the copy and the Word file don't have it. No fault found.
- **The coach** opened the four sample pages on 2026-12-30 and approved them.
- **Tests:** joined with dev, 4,669 passed and 3 failed: the site, the worker, the cut and cite tests of `debate_core`, `tests/docs` and `tests/specs`, their slow tests included. The three are keyboard tests in Chromium that fail on dev too in my container. After v1-e09-t101 merged I joined again, and the 904 closest tests pass. Lint, links, specs and the import rules are clean.
- **Planted faults:** 10, and the tests caught every one.
- **The site's start:** the page now uses the rule from `author_sources.py`. The app loads the same 1,103 modules as before, so its start isn't slower.
- **The question:** yes, the page says nothing when several authors have credentials that name none of them. "None for some of the authors" could be untrue.
- **The deploy:** it can go out with the next deploy of dev's tub and worker. It needs none of its own.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke` and `bucket_mode`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted, as a partial: part 2 of 5, the shared code. Nobody's cards change until part 4 pins a version.

- **Read:** the whole change to the code at 13c510c against the six rulings. The version has one rule, and the pin and the constant are tied. The credentials alone go only to the one author of the cite they are about, and are checked again as that author's. A failed cite call leaves the harvested cite and sets none of the job's three marks. No fault found.
- **Tests:** joined with dev at 80c72203, 3,780 passed in the 79 test files that name the changed code. 16 failed, all in `test_tub_deploy.py`, which fails the same way on dev in my container.
- **Planted faults:** 10, and the tests caught every one.
- **Not repeated:** the comparison on the 174 saved sources and the recorded answers. It needs the coach's store, so it stands on the session's own count.
- **The guard's count:** a bound that no request can pass is the right choice. The $0.006 is at today's price in the code. `v1-e05-t26` corrects that price, so it merges after this and works its figures out again.
- **The question:** yes, the command line's note gets a small task of its own, in the next PM batch. It never runs beside `v1-e09-t89`, `t102` or `t103`.
- **Still open:** ac2, ac3 and ac4 are NOT RUN. Parts 3 and 4 come next, together; part 5 is the operator's.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke` and `bucket_mode`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted, as a partial: part 3, and part 4's replay with no release and no pin. Nobody's cards or pages change at this merge.

- **Read:** the whole change at 8bfc82b against the ten rulings. The coach's two sentences are word for word, and the one on Cut a card shows only once a version is pinned. Stopping before the pin was right. No fault found.
- **The coach** opened the three sample pages on 2026-12-31 and approved them.
- **Tests:** joined with dev at 95344ced, 946 passed: the cut worker, the cut page and its words, the cite evaluation, the runbook's check, `tests/docs` and `tests/specs`.
- **Planted faults:** 8, and the tests caught every one.
- **Not repeated:** the replay on the 30 golden cards. Its answers are on the coach's Mac, so the figures stand on the session's own count.
- **The question, ruled: option 1.** The 0.65 line is a recorded miss at 0.538, and it stays one in `docs/data/cite-accuracy.md`. It no longer decides the pin. This is decided after the figure was seen, and the document says so.
  - **Why:** the level measures how many cards get credentials, not whether they are right. Six of the 26 cards are never asked about, by rulings that protect the author's name, so the web could reach 0.769 at most. A card left without credentials is no worse than today's, and its page says so. The counts of credentials the page doesn't state and of a model's words shown as verified are both 0, and the rise is clear of chance.
  - **What takes its place, set before anyone has seen it:** the coach reads ten new cards with credentials that a model wrote, at least five of them web cuts. All ten must give the cite's own author a role the article states. One that gives somebody else's role, or a role the article doesn't state, takes the pin out before `dev` is promoted to `main`.
  - **A later version of `cite.choose`** must score at least 0.538 the web's way.
- **The release and the pin** are one small commit of their own, after this merge. Option 3 stays closed: both of its halves undo rulings that hold.
- **The two other texts** the report lists, the data-use policy's and the Students and AI page's, go to the coach for approval. They are needed before prod has the pin, not before dev has it.
- **v1-e05-t26** changes the prices that `test_cut_job_credentials.py` is worked out from. It merges after this, with that test's three figures corrected.
- **Still open:** ac4's dev web cut is NOT RUN, and waits for the pin.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke` and `bucket_mode`. The six browser tests that failed once on the busy Mac are in `test_cut_page_in_chromium.py` and `test_web_cut_dev_journey.py`.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-31

**Notes:** Accepted, as a partial: the release and the pin of `cite.choose` 1.1.0. Nothing that runs changes at the merge. Dev's web cuts get the credentials at the next deploy of the tub and then the worker.

- **Read:** the whole change at d2ec49ec against the five items of the brief. The release and the pin are one commit, and the 0.65 line stays a recorded miss at 0.538. No fault found.
- **Tests:** joined with dev at 864d00ad, 2,409 passed: `cut`, `find`, `daily`, the cut worker, the pages and their words, the manifest, the cite evaluation, the runbooks, `tests/docs` and `tests/specs`. One more, in `test_daily_command.py`, fails in the PM's container on dev as well.
- **Planted faults:** 5. Four were caught: the pin without the constant, the constant without the pin, a `Failed` row that passes, and a lower web level. One was not: no test fails if `cite_choose_sample` takes one version's `Passed` for another's. The block itself is right, because it looks for dev's own version. A later change to that block adds the test.
- **Not repeated:** the replays, whose answers are on the coach's Mac.
- **Question 1: yes, all ten cards are web cuts.** "At least five" stays as the floor in the runbook, which already allows ten.
- **Question 2: yes.** The promotion pull request's template gets one line that names the step, in the next PM batch.
- **Question 3: yes, keep both rules.** The cards are the first ten, in the order they were cut, whose credentials a model wrote. Counts only are recorded.
- **The two other texts,** the data-use policy's and the Students and AI page's, were approved by the coach on 2026-12-31. They still have to be on `dev` before the promotion.
- **Still open:** ac4's dev web cut is NOT RUN.
- **Left to CI, which must be green before the merge:** the rest of the suite, `tests/smoke` and `bucket_mode`.
