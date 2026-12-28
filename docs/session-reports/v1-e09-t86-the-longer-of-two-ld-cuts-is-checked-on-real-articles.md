# Session report: v1-e09-t86-the-longer-of-two-ld-cuts-is-checked-on-real-articles

| | |
|---|---|
| Task | `v1-e09-t86-the-longer-of-two-ld-cuts-is-checked-on-real-articles` — On LD, the longer of prod's cut and dev's cut is checked on real articles that nobody has scored |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t86-the-longer-of-two-ld-cuts-is-checked-on-real-articles.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t86-the-longer-of-two-ld-cuts-is-checked-on-real-articles.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t86-the-longer-of-two-ld-cuts-is-checked-on-real-articles` |
| Session status | COMPLETE: closed at the proposal by the PM's ruling of 2026-12-27, with nothing recorded <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The PM closed this task at the proposal. The longer cut on LD is untested on real articles. It did not fail.** Nothing was built or recorded, and the coach read nothing.

* **Why:** no result could have changed a decision. There are six LD needs, and at most three of them test length.
* **What is known in its favor:** on the ten golden LD cards the rule gives selection F1 0.901, against 0.793 for prod's version and 0.718 for dev's. It was found on those same cards, and without the best two its gain is 0.018.
* **What is known from real articles:** on six saved pairs, dev's cut is closer to a reviewer's corrected copy on three and prod's on three. That is not a test, because the coach has not marked those copies.
* **The free count on long articles:** 8 of the 43 articles are over 105,000 bytes, and 2 are over 152,000. [The table](#the-count-of-very-long-articles) has the rest.

## The PM's ruling

2026-12-27, on the proposal at `60f459e`: **close the task. Record nothing, build nothing, and the coach reads nothing.**

**Why:**

* **The result could not change a decision.** Six LD needs hold at most three that test length. The 12 saved pairs split 3 to 3 against the reviewer's copies on the six where the rule takes dev's cut. The coach ran those cuts, and v1-e09-t61 found that most of those dev cuts ran too long.
* **Even a pass would not carry the change.** Every student's cut would need two models and two selections, one of them outside the route prod runs on. Nine to twelve pairs, partly unblinded, are too few for that.
* **The guard for joined cuts, the one part that looked useful,** is handled for students by v1-e42-t22.

**The questions:**

| | Ruling |
|---|---|
| 1 | The coach says the framework needs are for both LD and Policy (2026-12-27). It does not change the ruling |
| 2 | Neither set is read |
| 3 | Yes in principle, as below |
| 4 to 8 | Not needed, because nothing is recorded |

**For anyone who tries this again: read length and the guard apart.** Otherwise the guard's pairs can carry a pass while the longer cut loses every trial of its own.

### The count of very long articles

v1-e42-t11 found that the budget guard refuses very long articles on prod's version. The PM asked how common they are among stage 1's needs. The first `card.select` 1.1.0 request was built for each need, and the bytes of its variables were counted, as the guard counts them. No model was called.

| Distinct articles | All | LD needs alone |
|---|---|---|
| **In all** | **43** | **6** |
| Over 105,000 bytes | 8 | 1 |
| Over 117,000 | 4 | 1 |
| Over 152,000 | 2 | 0 |
| Over 168,000 | 1 | 0 |

* **Repairs: 3 of the 9 answers that needed one were on articles over 105,000 bytes.** None of the 3 is an LD need. Eight of the 50 answers are on such articles, one each.
* **What the lines mean, by v1-e42-t11's sums:** past 105,000 bytes for a sentence, or 117,000 for a link, a repair no longer fits. Past 152,000 or 168,000, the first call is refused.
* **What is left out:** the 51st need, whose article could not be fetched. "LD needs" are the six in the coach's LD list.
* **These are the coach's needs, mostly framework arguments,** so students' articles may be shorter or longer.

## The proposal

"Prod's cut" is `card.select` 1.1.0 on Sonnet 4.6. "Dev's cut" is 1.4.0 with a type, on Sonnet 5.5 at effort high. Everything was counted offline from saved answers. Lengths are in characters unless words are named.

### 1. The needs that qualify

| | Needs |
|---|---|
| Needs in stage 1 of v1-e09-t73 | 51 |
| With a saved answer from prod's version | 50 |
| **LD needs, from the coach's LD list** | **6** |
| LD needs with a saved answer | 6 |
| LD needs whose article is in the golden set | 0 |
| The coach's LD test cuts on the dev site | 3, all of articles in the six |
| **LD needs that qualify** | **6** |

* **"About nine" counted three needs twice.** The dev site's three cuts have the same links as three of the six.
* **All six have a type,** given in the coach's own list: three answers, two uniqueness and one impact.
* **None is a link or internal-link card.** On the golden LD cards, three of the four cards where the rule takes dev's cut are of those types.
* **The other 45 needs are the coach's framework needs.** The files do not say whether they are LD. That is question 1.

### 2. Prod's saved cuts with a gap over 5,000

| Needs | Saved cuts | Largest gap over 5,000 |
|---|---|---|
| **The six LD needs** | **6** | **3** |
| Framework needs with a type | 12 | 1 |
| Framework needs with no type | 32 | 7 |
| All | 50 | 11, as v1-e09-t73 counted |

### 3. What the rule does where dev's cut has such a gap

**Recommendation: dev's cut is never taken when its own largest gap is over 5,000. Prod's stands.** The student then gets what they get today.

| Prod's cut | Dev's cut | The rule takes | The coach reads |
|---|---|---|---|
| No far gap | No far gap, and longer | Dev's, for length | Yes |
| No far gap | No far gap, and the same length or shorter | Prod's | No |
| Far gap | No far gap | Dev's, by the guard | Yes |
| No far gap | Far gap, even if longer | Prod's | No |
| Far gap | Far gap | Prod's | No |
| Any | No card: refused, or the article does not support the need | Prod's | No |

* **Longer** means more characters of the article from the cut's first to its last. The gap is measured with v1-e09-t73's own code.
* **It should be rare.** With a type, 1.4.0 named one passage in all 81 dev answers.
* **Where both have one, neither cut is good.** Taking the shorter would be a new rule that nobody has measured.

### 4. The cost

Six calls to `card.select` 1.4.0 on dev's route, once each, with no underlining. The articles hold 2,520 to 132,233 characters.

| | USD |
|---|---|
| Expected, no repairs | 0.23 |
| Expected, if every answer needs its one repair | 0.47 |
| The guard's worst case for the longest article: first call, then repair | 0.44, then 0.46 |
| Smallest cap that lets all six calls through with no repair | 0.44 |
| Smallest cap that also allows a repair on the longest article | 0.56 |
| Smallest cap that allows a repair on all six | 0.65 |

* **The $0.50 cap can lose the longest article.** If its answer needs a repair, the guard refuses it, and running the block again would not help. In stage 1, 9 of 50 answers needed a repair.
* **Recommendation: a cap of $0.70.** The money expected does not change.
* The expected cost comes from what 1.4.0 used on seven of the coach's own articles, at 700 output tokens a call. The longest article lies outside their range, so its $0.10 is the least certain part.

### 5. How the coach reads the pairs

* **Only pairs where the rule takes dev's cut.** The page does not say how many needs were left out, or why a pair is there.
* **One page on the coach's Mac, outside the repository.** Each pair shows the sentence asked for, then "Cut A" and "Cut B" as plain paragraphs of the article.
* **Nothing else is shown:** no tag, cite, underlining, word count, version or model. The tags are left out because the two versions word them differently.
* **Mixed order, fixed before the recording.** The pairs go by the SHA-256 of their need. Dev's cut is A in half of them, by a seed in the committed code. Which is which goes in a separate file, which the coach does not open until every pair is answered.
* **One question a pair:** "Which cut is better for this sentence?" The answer is A, B or "can't choose", with room for a note. **"Can't choose" counts for prod's cut,** because a rule that adds nothing should not be built.

**It will not be fully blind, and the result will say so:**

* **Length gives it away on the guard's pairs.** Prod's three joined cuts hold 17,239 words together, and one holds 11,920. Three minutes a card is too little to read them whole.
* **The coach has already seen prod's version cut three of the six,** on the dev site. Two of those are guard pairs.
* **For the longest one, the coach has also read v1-e09-t73's second cut,** and called it usable.

### 6. The stop rules

As the spec gives them, and as they would be committed:

> `taken` is every need where the rule takes dev's cut, for its length or by the guard. The rule is dropped if either holds:
>
> 1. `taken` holds fewer than three needs.
> 2. The coach prefers prod's cut, or can't choose, on half or more of the pairs in `taken`.
>
> Nothing is read until every pair has an answer. A need where dev's version makes no card is not in `taken`.

**I expect the first rule not to end the test.** The guard should take dev's cut on three needs, which is exactly the limit. It falls short only if one of those three dev cuts has a far gap or makes no card, and no other need makes up for it.

**That is a fault in the test.** The three guard pairs could carry it alone. If the coach prefers dev's cut on those three and prod's on one length pair, both rules pass, and the longer cut has lost its only trial.

**Recommendation: read length apart from the guard, before anything is recorded.**

> 1. The rule takes dev's cut **for its length** on fewer than three needs.
> 2. The coach prefers prod's cut, or can't choose, on half or more of the pairs, **counted over all of them and again over the length pairs alone.**

**With only the six needs, this first rule would very likely end the test.** All three needs without a far gap would have to come out longer. Dev's cut was longer on 4 of 10 golden LD cards and on 5 of the 11 framework pairs without a far gap. At those rates, three out of three happens less than 1 time in 10. So the six alone are not worth recording.

### A larger set that costs nothing more

**Twelve framework needs already have both cuts.** The coach cut them on 2026-12-26 with dev's version and a type, and the cards are in dev's store. Stage 1 of v1-e09-t73 asked prod's version about the same needs.

| The 12 pairs | |
|---|---|
| Both cuts identical | 6 |
| Dev's taken for its length | 5 |
| Dev's taken by the guard | 1 |
| Prod's longer, with no far gap | 0 |

**What the reviewer's corrected copies say about the six taken:**

| | Dev's cut closer | Prod's cut closer |
|---|---|---|
| Taken for length | 2 | 3 |
| Taken by the guard | 1 | 0 |

* **Read as if the reviewer were the coach, the second rule would drop it:** prod's is better on 3 of 6.
* **It is a warning and not a result.** The copies are one reviewer's, and the coach has not marked them. They are mostly much shorter than either cut, which favors the shorter one. "Closer" is F1 on matched words.
* **It fits what v1-e09-t61 found:** 9 of these 12 dev cuts ran long. On golden LD cards the fault is the opposite, since cuts stop early. A rule that takes the longer cut helps with only one of the two.

**Adding them gives 9 to 12 pairs, 5 to 8 of them for length.** That is about half an hour at three minutes a pair, and more if the coach reads the joined cuts whole. The recording stays the same six calls. Its limits:

* **The coach ran these cuts,** so may remember dev's.
* **The first rule is already known to pass on them,** since five are taken for length. Only the second rule would be a real test.
* **A saved card does not record its passages.** So a far gap in dev's cut can't be ruled out on the three taken cuts that are over 5,000 characters long. I would count them as having none, as in all 81 dev answers.

**The 32 framework needs with no type** would need the coach to give each one a type, and a recording of about $2.00. I don't recommend that now.

### The golden figures, checked

* **The spec's figures are right.** Every pairing of the three saved samples of each version gives 0.901, against 0.793 and 0.718. Without the best two cards the gain is 0.018.
* **Dev's cut is longer on 4 of the 10 cards,** and better each time in samples paired in order. Two of the four hold most of the gain.
* **The guard changes nothing there,** because no golden LD cut has a far gap.

## Questions for the PM

| | Question | Recommendation |
|---|---|---|
| 1 | Do the coach's framework needs count as LD needs? | Yes for the 12 with a type, if the coach confirms they are for LD rounds |
| 2 | Which set is read: the six alone, or the six and those 12? | The six and the 12. If question 1 is a no, record nothing and close the task as untestable on six needs |
| 3 | Are the stop rules read for length apart from the guard? | Yes, as in point 6, and committed before the recording |
| 4 | Does prod's cut stand wherever dev's cut has a far gap? | Yes, also when both have one |
| 5 | Does the cap go from $0.50 to $0.70? | Yes. The expected cost stays about $0.23 |
| 6 | Is "longer" counted in characters of the article, with a tie going to prod's? | Yes |
| 7 | Is the page right: plain text, A, B or "can't choose", with "can't choose" counting for prod's? | Yes |
| 8 | May the coach stop reading a very long cut once the answer is clear? | Yes, and the result says on how many pairs that happened |

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `the-longer-ld-cut-on-real-articles` | Closed by the ruling | The proposal was made and ruled on. Nothing was built |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, and the PM's ruling before any code or recording | PASS | [The proposal](#the-proposal) was committed at `60f459e`, and [the ruling](#the-pms-ruling) followed on 2026-12-27. No code or recording came before it |
| ac2: the stop rules committed as code, with tests | PASS | Answered by the ruling: nothing is recorded, so no stop rule is built. The three tests it names were not written |
| ac3: one recording under its cap, and the coach's reading | PASS | Answered by the ruling: no recording was made, and the coach read nothing |
| ac4: the result in `docs/data`, and nothing that `cut`, `find` or the web uses changed | PASS | Answered by the ruling: there is no result to put in `docs/data`. The branch changes only this report and this task's spec |
| Node: `uv run pytest tests/evals tests/scripts -k "card_span or longer"` | PASS | 1,116 passed, run in two parts: 1,107 in `tests/evals` and 9 in `tests/scripts`. They are the tests that were there before, since nothing was built |

The Goal is Succeeded because the PM closed the question. It does not mean that the rule was tested or passed.

## Files changed

* This report, and this task's own spec: its phase and a dated note.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

| Command | Result |
|---|---|
| `pytest tests/docs tests/specs` | 396 passed |
| `scripts/validate_specs.py`, `check_links.py`, `check_command_blocks.py --base origin/dev` | PASS |

The affected set was not run, because only this report and this task's spec changed. It is left to the pull request's CI, `tests/smoke` and `bucket_mode` included.

## Deviations from the spec

* **Two facts in the spec were wrong,** and a dated note there now corrects them by the PM's order. There are six LD needs and not about nine, and three of prod's six cuts have a gap over 5,000 characters where the spec knew of one.
* **Nothing after the proposal was done,** by the PM's ruling.

## Decisions and assumptions

* **How it was counted.** Stage 1's saved answers were replayed through the real selector, on a copy of dev's store. The scripts were temporary and are not committed.
* **The golden set was checked by link and by text hash.** No held-out text, answer or score was read. The golden figures use the ten LD dev cards only.
* **A need is LD if it is in the coach's LD list.** The saved plan does not record an event.
* **The guard's figures are its own arithmetic:** its pricing code was run on the six real requests and on a repair of each, with no call made.
* **The comparison with the reviewer's copies goes past what was asked.** It is here because it bears on whether the rule is worth testing, and the PM should know that I saw it before the stop rules were committed.

## Operator follow-ups

None.

## Follow-up work

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete, at f971d3b. The task closes at its proposal by the PM's ruling, with nothing built, recorded or read by the coach. The longer cut on LD stays **untested on real articles**. It did not fail, and "Succeeded" does not mean that it passed.

Checked by the PM: the branch changes only this report and the task's own spec. The ruling, the reasons and the two corrected facts are as given. No need, title, link or text of an article is in them. The document and spec tests are repeated when the pull request is opened, and CI must be green.

**The count of long articles was made by the session and not repeated by the PM.** With `v1-e42-t11`'s sums it says this about the version prod runs now. For a sentence, 2 of 43 articles (5%) are always refused, and 6 more (14%) are refused if the first answer needs a repair. 9 of all 50 answers needed one, and 3 of the 8 on the long articles did. So about 7 to 10 of every 100 cuts from articles like these would end with no card, and about 4 or 5 from a link. The counts are small, and students' articles may be shorter.
