# Session report: v1-e42-t10-a-students-card-carries-the-authors-credentials

| | |
|---|---|
| Task | `v1-e42-t10-a-students-card-carries-the-authors-credentials` — A student's web card carries the author's credentials, as the coach's cuts do |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t10-a-students-card-carries-the-authors-credentials` |
| Session status | PARTIAL. The proposal is accepted and part 1 of 5 is built. The Goal stays InProgress |

## Summary

**Part 1 is built (2026-12-30).** A student's card page now says, under the cite, when the site found no credentials for a confirmed author. A
card whose author was withheld no longer keeps that author's name. Parts 2 to 5 are not started. What was built, how it was tested and which
deploys it needs are in [Part 1](#part-1-the-plain-line-and-the-withheld-name), and the PM's rulings are in
[the note of 2026-12-30](#the-pms-rulings-2026-12-30). There is [one question for the PM](#one-question-from-part-1).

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
| The one build node | PARTIAL | Part 1 of 5 is built. Parts 2 to 5 are later sessions |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal is ruled on | PASS | Accepted with changes on 2026-12-30: see [the rulings](#the-pms-rulings-2026-12-30) |
| ac2: a web card carries the credentials, and the harvested cite when the step fails | NOT RUN | Parts 2 and 3 |
| ac3: no cut passes $0.75, and each added page obeys the worker's rules | NOT RUN | Parts 2 and 3. Sections 3 and 4 give the design |
| ac4: the page's words, and one dev web cut | NOT RUN | The words for a card with none are built. The words for credentials a model wrote are part 3, and the dev web cut is part 5, the operator's |
| ac5: an arXiv link carries the abstract page's cite | NOT RUN here | Built by `v1-e42-t33`, whose Goal is still InProgress for the operator's check. Left out of this task by the brief |

The Goal stays InProgress, so this merges as partial.

## Files changed

* `debate_core`: `application/cut_jobs/finished_card.py`, `application/cut_jobs/page_words.py`, `application/cite_gaps.py`. Neither `domain` nor
  `evidence` changed.
* `debate_api`: `cut_pages.py`, `templates/cut_job.html`, and a comment in `static/cut.css`.
* Tests: `test_cut_page_words.py`, `test_finished_web_card.py`, `test_cut_job_runner.py`, `test_cut_page.py`.
* This report.

`origin/dev` was merged in first (`715c5e3`). It has since gained `v1-e42-t31`, which merges with no conflict (checked, not merged).

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 6 (18 cases) | 0 | About 0.5 (measured) |

## Checks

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

None in part 1. The rulings change the spec in three places, for the PM to write in before part 2:

* the web takes the credentials alone (question 2);
* linked pages are left out (ruling 3). The spec has the worker read every source that `v1-e09-t42` was ruled to read;
* the packages. Parts 2 to 4 also touch `debate_cli` and its tests, `debate_core.integrations`, `prompts`, `scripts` and `tests/evals`, which the
  spec doesn't list.

## Decisions and assumptions

* **The line has the same box as the site's other things to check,** such as "Check the date. This site could not confirm it."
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

* Show the coach the four sample pages.
* After the merge, the tub's deploy for the line and the worker's for the withheld name, when the PM says so. See [Which deploys it
  needs](#which-deploys-it-needs).

## Follow-up work

* **A withheld author's name in the stored card** is fixed by part 1.
* **`cut` on the command line can say an author has no credentials when they do,** if the cite has an initial and the credentials have the whole name.
  It uses the rule in `author_sources.py`, which part 1 left alone. Part 2 changes that file, so I recommend fixing it there.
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
