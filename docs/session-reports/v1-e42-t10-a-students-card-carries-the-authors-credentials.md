# Session report: v1-e42-t10-a-students-card-carries-the-authors-credentials

| | |
|---|---|
| Task | `v1-e42-t10-a-students-card-carries-the-authors-credentials` — A student's web card carries the author's credentials, as the coach's cuts do |
| Spec | [`plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml`](../../plan_specs/v1/e42-student-web-card-cutting/t10-a-students-card-carries-the-authors-credentials.yaml) |
| Epic / release | `v1-e42-student-web-card-cutting` / `v1.9` |
| Branch | `task/v1-e42-t10-a-students-card-carries-the-authors-credentials` |
| Session status | PROPOSAL, waiting for the PM's ruling. No code is written |

## Summary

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

## The proposal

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

Every sentence marked **NEW** or **CHANGED** is the coach's to approve.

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
| The one build node | NOT RUN | Code waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the proposal is ruled on | NOT RUN | Written above. The ruling is the PM's |
| ac2: a web card carries the credentials, and the harvested cite when the step fails | NOT RUN | No code before the ruling |
| ac3: no cut passes $0.75, and each added page obeys the worker's rules | NOT RUN | No code before the ruling. Sections 3 and 4 give the design |
| ac4: the page's words, and one dev web cut | NOT RUN | No code before the ruling. The cut is the operator's |
| ac5: an arXiv link carries the abstract page's cite | NOT RUN here | Built by `v1-e42-t33`, whose Goal is still InProgress for the operator's check. Left out of this task by the brief |

The Goal stays InProgress.

## Files changed

* This report.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

## Checks

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py` | OK: 849 tasks |
| `uv run scripts/check_links.py` | OK: 5,731 links and anchors |
| `uv run scripts/check_command_blocks.py --base origin/dev` | OK |
| Tests, ruff, pyright, `lint-imports`, the affected set | Not run: no code changed |

## Deviations from the spec

None so far. The ruling would need to change the spec in three places:

* the web takes the credentials alone (question 2);
* linked pages wait for a policy sentence (question 3). The spec has the worker read every source that `v1-e09-t42` was ruled to read;
* the packages. Parts 2 to 4 also touch `debate_cli` and its tests, `debate_core.integrations`, `prompts`, `scripts` and `tests/evals`, which the
  spec doesn't list.

## Decisions and assumptions

* **The replay used a stand-in for the model.** It recorded what the model would be shown and answered nothing. So the counts say what the page
  offers, not what the model would write.
* **A stored credential was tested** against every passage shown for its author, not only the ones the model had cited.
* **A repair was counted as the cite's** when it came straight after a cite call, in the same run and on the same model.
* **DOI records that aren't saved here** counted as not found.
* **The scratch copies** of the dev store were deleted at the end.

## Operator follow-ups

None now. The deploys and the dev web cut come with part 5.

## Follow-up work

* **A withheld author's name can stay in the stored card.** When the author is a gap, `without_gaps` clears the author and the credentials, but
  not `credentials_dated`, the note `v1-e09-t52` added. That note holds both. I confirmed it with a made-up cite. No page shows it, and none of the
  207 saved cards would hit it today (counted). But `v1-e42-t26`'s rule is that nothing kept of the card holds the value. See question 10.
* **More than half of the cites inside a cut need a repair** (34 of 61, counted). Finding out why would nearly halve the step's cost. That is
  `v1-e09-t89`'s ground.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
