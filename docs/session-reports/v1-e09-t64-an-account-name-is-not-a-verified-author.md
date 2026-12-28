# Session report: v1-e09-t64-an-account-name-is-not-a-verified-author

| | |
|---|---|
| Task | `v1-e09-t64-an-account-name-is-not-a-verified-author` — A site's account name, such as admin, is never a verified author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t64-an-account-name-is-not-a-verified-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t64-an-account-name-is-not-a-verified-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t64-an-account-name-is-not-a-verified-author` |
| Session status | COMPLETE: built to the PM's ruling of 2026-12-27. 67 tests of the affected set are left to CI |

## Summary

**A site's account, such as "admin", is no longer an author.** It is dropped with its credentials. Its place goes to a person the page names, or to
nobody, and then the card is UNVERIFIED and `cut` quotes the account.

* **The counts are the proposal's, exactly.** The 43 cards are unchanged: every author, status, score and request, with integrity 0. Of the 120 dev sources,
  2 change, and of the other 132 copies, 1. `policy-014` and both copies with its shape stay as they were.
* **Those counts show that the rule does no harm there, not how well it finds accounts.** I chose it on the same pages, and they hold only three accounts.
  The tests carry the rest: 151, on made-up pages. 80 of them fail on the code before this task.
* **Nothing was recorded, and no model or site was called.**

[Five things for the PM to know](#for-the-pm-to-know) come from building it. None needs an answer before the merge.

## What was built

| Where | What |
|---|---|
| `retrieval/account_names.py`, new | Whether a name is an account: the word list, the login's form, and the full name that saves a login |
| `retrieval/citation_harvest.py` | Which full names on the page count, whose names are the site's, and who comes next |
| `application/credited_authors.py` | Drops the account after `t59`'s author line, so anybody beside it keeps today's status. Also the note |
| `application/citation_service.py` | Applies it to a retrieved page only. Takes the account off the model's list, and keeps `t59`'s issuer rule off |
| `retrieval/json_ld.py`, `own_statement.py` | `t59`'s reading of a publisher named by `@id` moved, so both rules share it |
| `docs/data/cite-accuracy.md` | The rule and its counts |

**The four findings in the ruling, settled:**

| Finding | What happens now |
|---|---|
| a. The site's name can save an account | The site's, publication's, publisher's or a typed organization's name never counts as the full name, and never takes the account's place as a person |
| b. The account's credentials stay behind | They go, and so does a bio about it. That also holds where Crossref gives the authors |
| c. An organization can step in | Not the site, the publication or the publisher, nor for `cite.choose` to pick. Any other typed organization stands, verified |
| d. "Posted by admin" is read whole | The four openings are read as "By" when judging an account. What other bylines give is unchanged |

**Step 3 as ruled:** a full name counts only as the whole text of a byline, an author link or a link to that login's own page, with the article's title, or as the
opening of the bio that typed data gives that login. All three stored pages keep their author this way.

**Who takes the account's place, in order:** the author line under the title, unverified; the next place that names only people, with its usual status; the
"how to cite" line; a typed organization that is not the site; whoever `cite.choose` names, unverified; nobody.

## The counts on the finished code

| Set | Changed | Which |
|---|---|---|
| The 43 cards | 0 | Golden 0.856 and second set 0.931, as before. Integrity 0 |
| The 120 dev sources | 2 | `01MA7FH9918R87AEZDX2JXC7NM`, `01MA7G8E4TVRXM5YH9MNSK4N09`: account dropped |
| The other 132 copies | 1 | `01MAT9S0RV1WPX5Q06GMX0FCZC`: account dropped |

All three have no author before the model step, carry the note, and give `cite.choose` exactly the request the proposal predicted. No other field of any source changed.

## For the PM to know

1. **An unmarked "By Mara Quell" line does not save "mara-quell".** The ruling counts an element that names an author, and a plain paragraph is none by its
   markup. The cite is then credited to "Mara Quell" from that line, unverified as `t59` ruled, where today the login is verified. No stored page has this.
2. **A personal site named after its writer loses a login.** On a site called "Mara Quell", the login "mara-quell" is dropped, because the site's name never counts. That follows
   finding a. I did not count the site's address as its name there, so "maraquell" on `maraquell.example` stays. For an organization the address does count as the site.
3. **"Posted by admin in News" is not caught.** The words after the name make it no account, and it stays the verified author, as today. Nor is an
   organization that typed data calls "admin", since a typed organization stays.
4. **"Posted by Mara Quell" is still printed whole,** as today. The ruling let me change that only if the counts held. I left it, because
   "Published by" would then turn a publisher into a verified author.
5. **A "how to cite" line gives initials,** so a cite may say "M. Quell" there. That is `t71`'s rule.

## The proposal

**Kept as the PM ruled on it, at `367a971`.** Where the two differ, the ruling and [What was built](#what-was-built) hold: "staff", "editor" and "contributor" are off
the list, "guest" stands only before author, user or admin, and step 3 is tighter.

### How it was measured

I tried each way in a scratch copy of the rules, outside the repository, with the network blocked and the dev store read-only. No model was called.

* **The 43 cards** were replayed with their saved answers. All 43 have one.
* **The 120 dev sources** are `v1-e09-t59`'s, with today's code: 82 have a verified author before the model step. They have no saved answers, so I
  can say what the model would be shown, not what it would answer.
* **The Mac's other 132 stored copies** are a wider check. The open letter's page, which `t59` counts apart, changes under no way.
* **Ids are of stored copies,** as in `t59`'s report. `t71` and `t82` list articles instead.

### 1. The ways compared

| Way | Accounts found, of the 2 in the 120 | Wrong changes in the 43 and the 120 | `policy-014` |
|---|---|---|---|
| A. A short list of account and role words | 1 | 0 | Kept |
| B. Written like a login: one run of letters, none a capital | 2 | 1 | **Lost** |
| C. The page's profile address ends in the same one-word name | 1 | 1 | **Lost** |
| **D. A, or B unless the page spells the name out in full** | **2** | **0** | **Kept** |

**I pick D.** It is the only one that finds both accounts and changes nothing wrongly.

* **A alone** misses a login made from somebody's name.
* **B alone** takes the right author from `policy-014`.
* **C alone** misses an account whose page gives no profile address, and would drop any real one-word author who has a profile page.
  If C also counts names of several words, it is far worse: most sites put the writer's name in that address.

**How D reads a name:**

1. **The list, as the whole name, in any case:** admin, administrator, webmaster, sysadmin, superuser, user, guest, editor, author, moderator, staff,
   contributor. "Site", "web", "blog", "wp", "guest", "super" or "system" may stand before one, as in "site-admin".
2. **Or a login's form:** no space and no capital letter, in a script that has capitals.
3. **But not when the page shows its reader a person's full name with the same letters.** "mara-quell" is a person where the page says "Mara Quell".

One word alone is never the test: "Quell", "AFP" and a name in Chinese characters all stay. A typed organization, and "Harbor Staff", stay too.

**The list adds nothing on the stored pages,** where every "admin" is in lower case and so already has a login's form. It is there for "Admin" and
"Editor". Only "admin" has been seen. The other words are my guess.

### 2. Every source each way would change

"Dropped" means the account goes and no verified author is left before the model step.

| Way | The 43 cards | The 120 dev sources |
|---|---|---|
| A | None | `01MA7FH9918R87AEZDX2JXC7NM`: dropped, right |
| B | `policy-014`: dropped, **wrong** | `01MA7FH9918R87AEZDX2JXC7NM` and `01MA7G8E4TVRXM5YH9MNSK4N09`: dropped, both right |
| C | `policy-014`: dropped, **wrong**. `policy-002`: same author, but an account leaves the model's list, right | `01MA7G8E4TVRXM5YH9MNSK4N09`: dropped, right |
| **D** | **None** | **`01MA7FH9918R87AEZDX2JXC7NM` and `01MA7G8E4TVRXM5YH9MNSK4N09`: dropped, both right** |

**On the other 132 copies,** `01MAT9S0RV1WPX5Q06GMX0FCZC` also names only "admin", and every way drops it, rightly. B and C also wrongly drop
`01M7V45NYYNEJABBPXHKG7K2XA` and `01M7VXMD2NQ3TT2B6M7ZZKKTP0`, which have `policy-014`'s shape. D keeps both. C also takes an account off the
model's list on `01M7V467TNE55X2336N67A104A`, with the same author.

**The third source from `t59`, `01MADXVAXVXQ7356JPQ08QH6K1`, changes under none of these ways.** The data gives the writer's first name, and the page's
"By" line gives the full name. On the stored card the model had already named the person in full. Only a rule against one-word names would catch it.

<details>
<summary>C with names of several words: 9 of the 43 and 20 of the 120 change author, and only one is right</summary>

* **The 43, all wrong:** `ld-003`, `ld-006`, `pf-003`, `pf-008`, `pf-011`, `pf-021`, `policy-014`, `policy-015`, `case-01`.
* **The 120, right:** `01MA7G8E4TVRXM5YH9MNSK4N09`.
* **The 120, wrong:** `01MA6K7E44APXBARN0N4KZHER1`, `01MA7SB9Q08V0D94E50T64ZEAG`, `01MA6J8E9VV2MFZYSQEBPWFWZS`, `01MAGVZDEQGRZE9RYAS0PAM1JA`,
  `01MA7N0GTH40AQKPV7M78GV60K`, `01MA7GAFY5W3JGY5SGSBD7TMC0`, `01MADXQ4TE9G8QCRYRCCTQXP31`, `01MA6J0NMBRC244FVQG64BYYXK`,
  `01MADZ23ZST6HGXJEZ1QZSP1MA`, `01MAGYETAG9F2GJ30KJG9X1QMC`, `01MAGZ6ZV1GAEBPK92EMRMJJS8`, `01MA6JHM96XD5GRCV5MMNBGCHQ`,
  `01MA7G9D80XPFR1182VMYP09TC`, `01MADXJQ6QWHY1MTSQ00XZAW7K`, `01MADYYKE9ZT20XC4SSEP89E33`, `01MADYFDF5EZK7F05H3QMF8PVK`,
  `01M9VH0N62W8P6Q00V27T4EYTK`, `01MA7N1Y6EPAP537CQMPEHMBG2`, `01MAGZ8X7SNN57F7WVPYHKYWSJ`.
* **Same author, read from another place:** `case-12`, `01MAGWA7Y87C56NJ2ZY5TT3BXP`, `01MADXX1D47X7T5NY9ECMW4NWK`, `01MA6JGFWMHJZN8A8F0HMMQGYA` and
  `01MA6JFGQ6HPKCGZW6WRQPK07V`. On `policy-002` the author stays too.

</details>

### 3. What `policy-014`'s page states

* **Its typed data names the author in the form of an address:** first name and surname in lower case, joined by a hyphen. That is one word, and it
  is what the cite holds, verified.
* **The page shows the same name in full,** with capitals and a space, in the links to that author's profile. A short bio, also in the typed data,
  starts with the full name.

So the author is right, and only the spelling is an address's. **Under D the author and the status stay exactly as they are.** The cite also keeps
printing the hyphenated form, since this task may not change it. See [Follow-up work](#follow-up-work).

### 4. What happens to the account's name

**It is dropped, not kept unverified.** `cite.choose` is shown the lines under the title only when the cite has no author. On
`01MA7FH9918R87AEZDX2JXC7NM` the writer's name stands there. The model does not see that line today, and would.

The author is then the first of these that the page gives:

1. The author line under the title, unverified, as `v1-e09-t59` ruled.
2. The next place that names an author, if every name there reads as a person's. It keeps that place's usual status.
3. Whoever `cite.choose` names from the page, unverified.
4. Nobody.

| Source | Before the model step | What the model would be shown |
|---|---|---|
| `01MA7FH9918R87AEZDX2JXC7NM` | No author | The writer's name, for the first time. The page has a stray "?" inside it, so the model may still fail |
| `01MA7G8E4TVRXM5YH9MNSK4N09` | No author. The byline runs names and jobs together, so code does not take it | Both writers, as today. The stored card from 2026-12-23 names both |
| `01MAT9S0RV1WPX5Q06GMX0FCZC` | No author | The writer, as today, without "admin" on the list. The stored card names the writer |

**With nobody found, the card is UNVERIFIED,** and `cut` adds this to its reason:

> The page names no writer, only the account "admin" that posted it. Find out who wrote it before you use this card.

* **The account's name is quoted,** so a coach who knows it as a pen name can put it back.
* **The note is `cut`'s.** `verify` later says only that the author is not verified, as with `t59`'s note.
* **The short cite then starts with the publication's name,** "Harbor News 26", as for every cite with no author today. The author field stays empty.
* **On the web no model is asked,** so all three sources would end in "No card was cut", with the words for a cite that could not be confirmed.
  Today they can give a verified card credited to an account.

### 5. Recording

**None: 0 calls, $0.** Under D no request of the 43 changes, and every final cite and score is the same. `cite.choose` stays at 1.1.0. For comparison,
A needs 0 calls, B needs 1 and C needs 2, at about $0.003 each by `t71`'s recording.

### Limits to know

* **A real pen name in lower case, such as "tide", is dropped** unless the page also gives the full name. No stored page has one.
* **An account written in capitals, like `policy-002`'s, is not caught.** It looks the same as a news agency's initials. On that card the page's author line
  already wins.
* **A first name used as an account is not caught,** as on `01MADXVAXVXQ7356JPQ08QH6K1`.
* **Stored cards keep their authors** until they are cut again.

## Questions for the PM

**All six are answered by the ruling of 2026-12-27.**

1. **Is D the rule?** I recommend yes. It finds both accounts among the 120 and changes no right author.
2. **Is the word list right?** I recommend it as written. Only "admin" is measured, but none of the words is a likely one-word author.
3. **Is the account dropped, rather than kept unverified?** I recommend dropping it. The model then sees the lines under the title, and no cite prints
   "admin 15". The cost is a real lower-case pen name, which the note quotes.
4. **May `01MADXVAXVXQ7356JPQ08QH6K1` stay as it is, with a first name as its verified author?** I recommend yes. It names the right person, and
   `cite.choose` has already given the full name. A rule for it would be about short names, not accounts.
5. **When an account is dropped, does `t59`'s rule that credits an organization with its own statement stay off?** I recommend yes, because this
   spec says a site's name never takes an account's place. The cost is that a press release posted by "admin" has no author until the coach adds it.
   No stored page has this.
6. **Are the note's words right, and may the short cite keep starting with the publication when there is no author?** I recommend yes to both. The short
   cite's rule is older and covers every cite with no author, so changing it belongs in its own task.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-account-name-is-not-a-verified-autho` | Done | `pytest packages/debate_core/tests tests/evals -k "cite or citation or author"`, in two parts: 2,327 passed, 2 expected failures |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the counts, `policy-014`'s page, one way picked, and a ruling | PASS | The proposal at `367a971`, and the PM's ruling of 2026-12-27 |
| ac2: an account gives no verified author, and a person the page states is cited | PASS | `test_an_account_is_not_an_author.py`, `test_cut_job_on_an_accounts_page.py`. On the old code 80 of the 151 fail, each because the account is still credited or offered |
| ac3: a real one-word author and `policy-014` are unchanged | PASS | The "stays" tests, with a hyphen, a dot, an underscore and an accent. `policy-014` replays with the same author and status |
| ac4: no author gets worse on the 43 cards, integrity 0 | PASS | `run_cite_eval.py --choose 1.1.0`, replayed on both sets: exit 0, same scores, integrity 0. Every final cite is identical |
| Node: account names checks pass | PASS | `pytest packages/debate_core/tests tests/evals -k "cite or citation or author"`, in two parts: 2,327 passed, 2 expected failures |

## Checks

| Check | Result |
|---|---|
| Affected set, `affected_tests.py --run --slow` with `hard_stop.py 600` | **Stopped at 600 seconds, at 99%: 10,656 of 10,723 tests passed, none failed, and 67 had not reported.** The load was near 40, with two other worktrees testing. Its slow pass never started |
| The tests nearest the change, run again after that (the plan node's command, in two parts) | 2,327 passed, 2 expected failures |
| The slow tests the affected set reaches: end to end, browser and Word | 55 passed. 1 skipped, since LibreOffice is not installed here |
| `ruff check .`, `ruff format .`, `pyright` on the whole project, `lint-imports` | Clean. 0 errors, 24 contracts kept |
| `check_thin_handlers.py`, `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| 27 deliberate breaks of the rule, one at a time | All caught. The first round missed one, so I made that test stricter |

**Left to CI:**

* `tests/smoke` and the CLI's `bucket_mode` tests. I changed no file in either.
* The 67 tests that had not reported. The run prints only dots, so I can't name them.
* The LibreOffice test, and the slow planted-break tests of `affected_tests.py`, which this task does not touch.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 151, in two new files | 0 | About 2 in one process |

* **The runner's test is in its own file.** A real harvested page whose only author is "admin" ends in `CITE_NOT_CONFIRMED` with the approved words, and the same page by a
  person gives a card.
* **The two limits have tests:** "tide" and an untyped "openferry" are dropped, and the note quotes them.

## Deviations from the spec

None. One fact differs from it: the spec counts 3 sources of the 120 with an account as author. Two are accounts, and the third is the writer's first name.

## Decisions and assumptions

* **"A place `t71` lets a name count" is read as the place where `t71` may verify a name:** with the article's title. A name kept only as a guess, away from the title, saves no login.
* **When the author line shares the login's name, the line's names are cited.** Otherwise dropping "mara-quell" beside "Tobin Asher" would lose Mara Quell.
* **A name that typed data gives an organization is no login,** even where the author tag repeats it in lower case.
* **The note quotes one account,** the one that was cited.
* **Every name in this report and in the tests is made up.**

## Operator follow-ups

None. Stored cards keep their authors until they are cut again.

## Follow-up work

* **`policy-014` prints its author as an address, in lower case with a hyphen.** The page gives the proper spelling, so a small rule could print that. It
  would change that card's author, so it needs its own ruling. Two other stored copies have the same shape.
* **"Posted by admin in News" and "Posted by Mara Quell"** could be one small task about what a byline's opening and ending words are.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at f509cac. The rule is the one the PM ruled on, and the four findings in the ruling are settled in the code.

Checked by the PM, joined with dev on 2026-12-27: 11,508 tests of the application, retrieval, evidence, cite eval, spec and document folders pass, 34 skipped. Eight faults planted in the finished code (the word list, the login's form, the site's name, the place of a full name, the credentials, the site as an organization, the note, the line's status) are each caught. The counts on the stored pages are the session's and were not repeated. The 67 tests that had not reported are left to CI, which must be green.

**The first two things to know are accepted as they are.** Tried on made-up pages, a card that is verified today becomes unverified in these cases:

* The data gives a login and the writer stands in an unmarked "By" line under the title. The same happens when the login is not the full name, such as "mquell", even if the line is marked as a byline. The cite then names the right person, unverified. Today it is verified and prints the login.
* The site carries the writer's own name and the data gives a login. The cite then has no author, even with a byline.

A link to the writer's own page, or a marked byline with the same letters, keeps the login verified. On the web, each case ends with no card from that article: a cut from a sentence goes on to its next article, and a cut from a link ends with the coach's approved words.

**How often: not seen in the 252 stored copies.** So it is probably under about 1 article in 80, and that is a bound and not a measurement. The accounts themselves were 3 of the 252, all rightly dropped. No follow-up task now. If a debater's card is lost this way, the thing to try first is letting a login and a byline that agree verify the byline's name.
