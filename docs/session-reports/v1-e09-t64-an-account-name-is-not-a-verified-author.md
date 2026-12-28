# Session report: v1-e09-t64-an-account-name-is-not-a-verified-author

| | |
|---|---|
| Task | `v1-e09-t64-an-account-name-is-not-a-verified-author` — A site's account name, such as admin, is never a verified author |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t64-an-account-name-is-not-a-verified-author.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t64-an-account-name-is-not-a-verified-author.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t64-an-account-name-is-not-a-verified-author` |
| Session status | PARTIAL: the proposal is ready for the PM. No code is written |

## Summary

**I recommend one rule: a name is an account when it is one of a few account or role words, or is written like a login and the page never
spells it out as a person's full name.** Such a name is dropped, so `cite.choose` can look for the writer.

* **It changes 2 of the 120 dev sources, both rightly, and none of the 43 cards.** No request of the 43 changes, so there is nothing to record.
* **`policy-014` stays as it is.** Its data also gives a name written like a login, but its page shows the same name in full.
* **The third source from `v1-e09-t59` is not an account.** Its data gives the writer's own first name. The rule leaves it alone.

Six questions for the PM are [at the end](#questions-for-the-pm).

## The proposal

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
| `an-account-name-is-not-a-verified-autho` | Not started | Waits for the ruling |

## Acceptance criteria

| Criterion | Status | Evidence |
|---|---|---|
| ac1: the counts, `policy-014`'s page, one way picked, and a ruling | NOT RUN | The proposal above has the first three. The ruling is the PM's |
| ac2: an account gives no verified author, and a person the page states is cited | NOT RUN | No code before the ruling |
| ac3: a real one-word author and `policy-014` are unchanged | NOT RUN | No code before the ruling. The scratch copy leaves `policy-014` unchanged |
| ac4: no author gets worse on the 43 cards, integrity 0 | NOT RUN | No code before the ruling. In the scratch copy no final cite or score changes |
| Node: account names checks pass | NOT RUN | No code before the ruling |

## Files changed

This report only.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test was run, since no code changed.

## Deviations from the spec

None. One fact differs from it: the spec counts 3 sources of the 120 with an account as author. Two are accounts, and the third is the writer's first name.

## Decisions and assumptions

* **The goal stays InProgress** until the ruling and the build.
* **No name, site or title of a stored page is in this report.** "Mara Quell", "Harbor News", "Harbor Staff" and "tide" are made up.

## Operator follow-ups

None.

## Follow-up work

* **`policy-014` prints its author as an address, in lower case with a hyphen.** The page gives the proper spelling, so a small rule could print that. It
  would change that card's author, so it needs its own ruling. Two other stored copies have the same shape.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
