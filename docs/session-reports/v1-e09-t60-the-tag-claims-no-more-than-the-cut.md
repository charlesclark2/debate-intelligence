# Session report: v1-e09-t60-the-tag-claims-no-more-than-the-cut

| | |
|---|---|
| Task | `v1-e09-t60-the-tag-claims-no-more-than-the-cut` — A card's tag claims no more than its cut says |
| Spec | [`plan_specs/v1/e09-v1-quality-pilot/t60-the-tag-claims-no-more-than-the-cut.yaml`](../../plan_specs/v1/e09-v1-quality-pilot/t60-the-tag-claims-no-more-than-the-cut.yaml) |
| Epic / release | `v1-e09-v1-quality-pilot` / `v1.5` |
| Branch | `task/v1-e09-t60-the-tag-claims-no-more-than-the-cut` |
| Session status | COMPLETE: the need note is built, and the coach's reading of dev's tags says the question is not <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**The PM made this task smaller on 2026-12-26.** It builds the note that says a card proves less than was asked for. The question that mends tags is a draft, and it is not built,
because [the coach's own marks on dev's tags](#the-coachs-reading-of-dev-2026-12-27) do not call for it.

* **The note is built.** `cut`, `search --auto-cut`, `daily --auto-cut` and `find` show it. [What it says and when](#the-note-as-built).
* **It can be reviewed and merged on its own.** It touches no card prompt, pin or route, and no status, exit code, ranking, .docx or manifest changes.
* **The coach marked a page of 25 saved tags,** outside the repository, and it was read once on 2026-12-27. [The rule for reading it](#the-rule-for-the-coachs-reading-of-dev) was committed first.
* **No model was called and nothing was recorded.**
* **The coach has already seen one of the 25 tags.** [It stays on the page](#the-page), and the marks on the 8 are given with and without it.
* **The proposal below is kept as it was written.** Where it differs from [the PM's rulings](#the-pms-rulings-2026-12-26), the rulings stand.

## The note, as built

| `need_alignment` | On the screen | In `--json` and the saved report |
|---|---|---|
| Direct | Nothing | No key |
| Partial | "This card proves only part of what you asked for. You asked for: *need*. The card's tag: *tag*." | `"need_support": {"alignment": "partial"}` |
| Tangential | "This card is near what you asked for but does not prove it. You asked for: *need*. The card's tag: *tag*." | `"need_support": {"alignment": "tangential"}` |

* **How often it would show:** on 31 of 81 of dev's saved answers and 9 of 81 of prod's, on the 27 dev cards of version 3. All 40 are partial.
* **It is the model's opinion,** from the answer `card.select` already gives. There is no new call and no new prompt.
* **The need is as the student typed it,** without the argument the model was asked within.
* **A card with no evidence on it has no note.** Nothing is there to fall short.
* **It counts as a warning,** so the three commands that cut several cards list it under the table and mark the card "see below".
* **An auto-cut report already holds the need** at its top level, from before this task. The note adds no need and no tag to it, and the PM left that as it was.

## The PM's rulings, 2026-12-26

**The coach's rule.** When the source says something "may" happen and the tag says it "will", that is not a fault. It is a slight overstatement, a norm in debate, and the other side can argue it. A tag that
claims something the card does not argue is still a fault.

**What follows from it:**

* **Case 2 is left out, as neither a case nor a control.** Its old tag also claims something the cut never says, so its fault is not only "may" to "will" (PM, second ruling of the day).
* **Five cases are left: 1, 4, 14, 15 and 16.** They are of four kinds, so they can show that a fault can be mended once, and not that the question works.
* **"Caution" is out of the draft question.**
* **The coach's marks on dev come first,** because my count is a model's sorting and the coach has overruled much of it.

### The rule for the coach's reading of dev

Fixed on 2026-12-26, before the page was made. It is read once and not changed afterwards.

* **Go on only if the coach marks at least 9 of the 17 tags as claiming something the card does not argue, on at least 5 cards.**
* **Below either number, the question is not built** and this task ends with the note.
* **The marks on the 8 other tags are reported too.** If 3 or more of them are marked as claiming too much, the PM is told, because my sorting then misses faults.
* **If the reading says go on, the work stops** until the PM rules again.

**What is on the page:** 25 saved tags from samples 4 to 6, all on cards I had already read.

* **The 17** are the tags I still count as too strong, on 9 cards: `ld-006` s5; `ld-009` s4, s5, s6; `ld-017` s5; `pf-004` s4, s5, s6; `pf-010` s4, s5; `pf-026` s4, s5, s6; `pf-033` s6;
  `policy-003` s4, s6; `policy-011` s5.
* **The 8** come from the eight cards where I count every tag as right: `ld-016`, `pf-008`, `pf-011`, `pf-024`, `pf-027`, `policy-006`, `policy-014`, `policy-015`. The cards are sorted by the SHA-256 of
  `v1-e09-t60 pick <card>` and the first four are taken. On each, the two tags with the lowest SHA-256 of `v1-e09-t60 pick <card> <sample>` are taken.
* **The order** of the cards is by the SHA-256 of `v1-e09-t60 order <card>`, and of the tags on a card by that of `v1-e09-t60 order <card> <sample>`.
* **Each cut is shown once, with its tags under it.** Where two samples cut the same article differently, each cut is shown, because a tag is judged by its own cut.
* **The page does not show** my sorting, the need, the card's id, or how many tags there are of each sort. The key is a separate file, opened after the marks are saved.
* **Three marks:** "claims something the card does not argue", "right", "too weak".

### The page

Made after the rule was committed: 25 tags on 13 cards, with 19 cuts, because some samples cut an article differently. A repeated paragraph is grey. It is 5,900 words to read, about 25 minutes.

**The coach has already seen one of the 25 tags.** I quoted it in the chat, with its source sentence, when I asked about "may" and "will". The fixed rule then picked it as one of the 8 on `pf-024`. It is not one of the
17, so it can't help reach 9.
The PM ruled that it stays. The report gives the marks on the 8 with it and without it.

### The twelve questions, answered

| Question | Ruling |
|---|---|
| 1. Go on? | Not yet. The rule above is read before anything is built |
| 2. The pass rule's cases | Five, not six. If the question is ever built, each is named in the result and at least four are mended. The controls are the 14, and case 2 is left out. Dev decides |
| 3. The needs | The PM has all 20, outside the repository. None is used unless the question is built. Three would need the coach's word first |
| 4. Dev's answers in `t39-golden-3` | Yes, if it is built: a program, with the dev ids from `split.json` first, opens an answer only by a dev card's own request key, only in the folder of dev's samples 4 to 6, and never under `prod-state` |
| 5. 27 dev cards | Yes, if it is built |
| 6. 20 words | Yes. A longer new tag counts as not mended |
| 7. After `v1-e09-t63` | Yes. The setting is off by default. Before students get checked tags, one later report reads held-out a second time, by a rule fixed beforehand, recorded once. A miss keeps the step out of prod |
| 8. `cut` says that it changed a tag | On the screen, with the first tag. The JSON holds only the outcome |
| 9. Underlining | 0.01 on each figure, not 0.02, with the changed cards' own figures beside it. "Now" is measured again first, with `v1-e09-t58`'s second question on |
| 10. The need note first | Yes. It is the main part of this task now |
| 11. Terms | Yes, if it is built |
| 12. The coach's two rules in `card.select` | In a later version. The PM files it |

**If the reading says go on,** the PM would add these to the pass rule:

* on dev, tags marked too strong fall by at least a third;
* at most two tags marked right before are marked anything else after;
* a fourth mark, "too long to read aloud", counts as not right;
* one second try in all, named beforehand;
* the prompt can't merge into dev between `v1-e09-t67`'s merge and that task's promotion to `main`.

## The coach's answers, 2026-12-26

| Cases | The coach's answer | How many |
|---|---|---|
| 1, 2, 4, 11, 14, 16 | Yes to the corrected tag | 6 |
| 3, 8, 15 | A corrected tag in the coach's own words | 3 |
| 5, 6, 7, 9, 10, 12, 13 | Keep the old tag | 7 |

**Two rules the coach gave:** a tag never starts with an author's name, and an example belongs in an extension of the evidence and not in the tag.

**What this changes:**

* **Caution is mostly not a fault to the coach.** Of the seven kept tags, five state a claim more firmly than the source.
* **"Only reported" is not a fault to mend.** Of the six cases of that kind, four keep the old tag. So `reported` leaves the draft.
  The three look-alike tags among the other 30 are then not cases either. The coach was not sure about them.
* **What remains is a claim the cut does not make, half of a finding, and a term nobody can know.** By my reading that is cases 1, 2, 4, 14, 15 and 16.
* **Cases 3, 8 and 11 are better wordings.** The first tags were not clearly wrong, so the question should not be judged on finding them.
* **The kept tags are the best controls there are,** so the ten new controls I proposed are not needed.
* **"May" in the source and "will" in the tag** was still open here. The coach has since said that it is not a fault.

**The dev count, sorted again.** The first count below stands as I made it. Without the 14 tags whose main fault was caution, but with the 3 of those that also use a stronger word:

| 51 tags | Before the answers | After |
|---|---|---|
| Claims more than the cut | 28 | 17, on 9 cards |
| Right | 23 | 34 |
| Needlessly weak | 0 | 0 |

## The coach's reading of dev, 2026-12-27

Read once by the PM against [the rule fixed beforehand](#the-rule-for-the-coachs-reading-of-dev). **The question that mends tags is not built, and the task ends with the note.**

| The coach's mark | The 17 I counted as too strong | The 8 I counted as right | All 25 |
|---|---|---|---|
| Claims something the card does not argue | 4, on 3 cards | 1 | 5 |
| Right | 12 | 4 | 16 |
| Too weak | 1 | 3 | 4 |

* **The rule asked for at least 9 of the 17, on at least 5 cards.** The marks give 4, on 3 cards. All 25 tags together hold only 5 such marks, so no way of sorting them could reach 9.
* **The 8 others:** 1 is marked as claiming too much, under the 3 at which the sorting would be missing faults. The tag the coach had already seen is not that one, so the count is 1 with it and without it.
* **The model's sorting was mostly wrong about this fault.** The coach agreed with 4 of its 17.
* **Four tags are too weak, on four cards.** The sorting had found none. So on these tags the two faults are about equally common, and a question that only narrows tags would have pushed the wrong way about as often as the right one. The 25 were picked and not drawn at random, so these are not rates for all of dev.
* **How the marks were matched:** by the order the committed rule gives, worked out again by the PM. The session's own key file was not opened.

## The proposal

Written before the PM's rulings, and kept as written except that "caution" is out of the draft question.

### What the saved dev answers show

This count was made before the coach's answers. [They bring the 28 down to 17](#the-coachs-answers-2026-12-26).

**Where the answers came from.** `~/.debate-intelligence/t26-markup-2.2.0/sonnet-5-6-dev-sample-4`, `-5` and `-6`. They hold `card.select` 1.4.0's answers on Sonnet 5.5 at
effort high, which is what dev runs with a card type, and nothing `v1-e09-t26` tried went to held-out. I took the dev ids from `split.json` first and opened only the answers filed under those cards' own
requests. `v1-e09-t45` recorded only held-out markups, so I did not open `t45-whole-sentences`. `t39-golden-3` was not opened or listed.

**17 of version 3's 27 dev cards could be counted, and 10 could not:**

* seven are new in version 3: `ld-020`, `ld-021`, `ld-023`, `ld-024`, `policy-018`, `policy-019`, `policy-021`;
* three have a new need, so their old answers are to another question: `ld-003`, `ld-013`, `pf-022`.

**This is my own sorting.** I read all 51 tags beside their cuts, three samples a card. "Close" means that another reader could fairly say otherwise.

| 51 tags | Clear | Close | All |
|---|---|---|---|
| Claims more than the cut | 23 | 5 | 28 |
| Right | 18 | 5 | 23 |
| Needlessly weak | 0 | 0 | 0 |

| Kind, for the 28 | Tags | Cards |
|---|---|---|
| Caution dropped | 14 | `ld-006`, `ld-016`, `ld-017`, `pf-024`, `policy-011` |
| A stronger word | 11 | `ld-009`, `pf-004`, `pf-010`, `pf-026`, `pf-033`, `policy-003` |
| A comparison, condition or consequence the cut does not have | 3 | `pf-010`, `pf-026` |

* **Each tag is counted once,** by its main fault. Three with their caution dropped also use a stronger word.
* **11 of the 17 cards have at least one such tag,** and seven have one in all three samples.
* **The close ones:** `ld-009`'s three, and one each on `pf-026` and `pf-033`, are counted as too strong. One on `pf-010`, two on `pf-033`, one on `policy-011` and one on `policy-015` are
  counted as right.

**The need already claimed more than the article on 12 of the 17 cards** (`policy-006` is close). These needs are mostly the coach's own finished tags, so a need typed for a real cut
may claim less. I read the cuts in full and searched the whole articles for each need's main words. I did not read the articles through.

| Cards | Tags too strong |
|---|---|
| The 12 whose need claimed too much | 22 of 36 |
| The other 5 | 6 of 15 |

So the need is part of the cause and not all of it.

**`need_alignment`, which nothing shows the coach.** This comes from version 3's committed reports, so it covers all 27 cards:

| State | Samples | Direct | Partial | Tangential |
|---|---|---|---|---|
| Dev's | 4 to 6, 81 answers | 50 | 31 | 0 |
| Prod's, dev cards only | 1 to 3, 81 answers | 72 | 9 | 0 |

* **On dev, 13 of the 27 cards** get something other than direct at least once, and 8 in all three samples.
* **"Direct" is not reliable on its own.** On the 12 cards whose need claimed too much, dev still answered direct 17 times in 36.
* **Not counted:** the tags prod writes, with 1.1.0 on Sonnet 4.6. Its saved dev answers could be sorted the same way at no cost.

### The coach's 40 cuts of 26 December

The PM sent this evidence on 2026-12-26. The counts of faults are the PM's, from the coach's check by hand. What the cut shows is my reading of the ten.

| Kind | Of 40 | Does the cut itself show it? |
|---|---|---|
| States as fact what the source only reports, or drops its caution | 6 | Yes, in all six |
| A term a listener cannot know | 3 | Yes, in all three. The cut explains it |
| Half of what a study found | 1 | Yes. The other half is in the cut |

**Whether each way can catch them:**

| Kind | New wording in `card.select` | A question of its own | A check that only tells |
|---|---|---|---|
| Only reported | Yes, if told to. It reads the whole article, so it also sees "critics argue" when that stands before the cut | **Yes, when the cut shows it,** as in all six. It cannot when the cut starts after those words | It can tell, under the same limit. The coach rewrites |
| Caution dropped | Yes, if told to. It is one more rule in an answer that already has many | **Yes** | It can tell |
| A term nobody can know | Yes, if told to. Whether a listener knows a term is a guess | **Yes, with the same guess.** It can only explain what the cut explains | It can tell |
| Half of a finding | Yes, and it sees the half that was left out of the cut | **Yes, when both halves are in the cut.** If one is missing, nothing shows it | It can tell |

* **The limit of the question is real.** If the cut leaves out who argues the claim, or the other half, the question cannot know. None of these ten cuts does, and I found none in dev's 51. If it
  turns up, the fault is in the cut, and it belongs to `card.select`.
* **The fault is not 1.4.0's alone.** The usage log for that hour shows 29 cuts made without a card type, by 1.2.0, and 11 with one, by 1.4.0. New wording would have to go into both, and into prod's 1.1.0.
* **A term is not an overclaim,** so the list in the draft below is called `faults`.
* **Three of the other 30 looked like the first kind to me,** of the 19 I read. After the coach's answers they are not cases.

**On dev these kinds are rare, by my reading of the same 51 tags:**

| Kind | Dev tags |
|---|---|
| Only reported | 3 on `ld-017`, already counted under caution. 3 on `policy-014` give a study's figure as fact, but its author adopts the figure, so I left them as right |
| A term nobody can know | 3 clear (`ld-016` twice, `pf-004` once) and 1 close (`policy-015`). The three clear ones were already too strong for another reason |
| Half of a finding | 1, `pf-010`, already counted as a stronger word |

So dev cannot show whether the question mends these kinds. Cases 14, 15 and 16 can.

### The three ways compared

Costs come from `config/model_pricing.yaml`. Tokens are estimated from the draft below, the 17 cards' cuts and the usage log, so they are not measurements. An average card costs $0.051 on
dev and $0.059 on prod today, repairs included.

| | New wording in `card.select` | **A question of its own** | A check that only tells the coach |
|---|---|---|---|
| Added cost a card, Sonnet 4.6 (prod, and dev's class route) | About $0.0004 | **About $0.01** | About $0.01 |
| The same on dev's Sonnet 5.6 at medium | About $0.0003 | About $0.014 | The same |
| Added seconds, 4.6 / 5.6 | About 0 | **About 3 / 4 to 8** | The same |
| Cuts measured again | All of them, for each version changed: 1.1.0 for prod, 1.2.0 and 1.4.0 for dev | **None** | None |
| Underlining recorded again | All of it, since cuts and tags both move | **Only where the tag changed** | None |
| Mends the tag | Perhaps. The same answer still has to find the cut, and it reads the need first | **Yes, if the question works** | No. The coach rewrites it |
| Sees the final cut | No. Passages are joined and ends moved afterwards | **Yes** | Yes |

* **I recommend the question of its own.** It works beside any `card.select` version and cannot move a cut.
* **New wording also collides with `v1-e09-t61`,** which tests three `card.select` rules one at a time. A fourth change would blur all of them.
* **The check that only tells costs the same call and mends nothing.** Its useful part, naming what the cut does not support, is inside the recommended question.
* **Send it on the class route, with no route of its own.** That is Sonnet 4.6 in both dev and prod, so what dev shows about the question is about the model prod would use. The first
  tags still differ, because dev's come from Sonnet 5.5.

**Does a web cut still fit its $0.75 with every repair?** Yes for one ordinary article. The estimate takes prod's costs from the usage log, a repair of every call, and `v1-e09-t58`'s second question:

| | Ordinary article | The dearest article and markup in the usage log |
|---|---|---|
| Spent before the last repair | About $0.13 | About $0.39, without `card.select`'s repair |
| The new question and its repair, of that | $0.02 | $0.04 |
| That, plus what the guard holds for the last repair | About $0.41 | About $0.77 |

* **On the dearest article the last repair no longer fits.** That is the repair of `v1-e09-t58`'s second question. It is refused and the first underlining is delivered, so the card is not
  lost. Without the new question it only just fits. `card.select`'s own repair is already refused on such an article today.
* **The question's answer is limited to 2,048 tokens,** as `card.trim`'s is, so the guard holds $0.04 to $0.06 for it on a usual cut and not $0.25.
* **A very long cut costs more.** Case 14 is 61,000 characters, by far the longest I have seen. The question would cost about $0.07 there, and hold $0.22.
* **With three articles in a job,** it adds about $0.03, and $0.07 if all three are repaired.

### The question, in draft

Its name would be `card.check_tag`. It sees the need, the tag and the settled cut, and nothing else of the article.

```text
<!-- system -->
You check the tag of a high school debate card. A card is a quotation from a source. Its tag is a short statement of what the quotation proves, read aloud before it to people who have not seen the source. The other side may read the whole quotation, so a tag that claims more than the quotation says can lose the argument.

You are shown the research need the card was cut for, the tag, and the quotation, one paragraph at a time, each after its label, such as [P3]. The quotation is settled: you do not judge it or change it. Judge the tag by the quotation alone, not by what you know of the subject and not by the need. The need is what the debater hoped to find, and it may claim more than the source does.

First compare the tag with the quotation, part by part. In faults, list each of these that you find:
- stronger_word: for how large or how bad something is, the tag uses a stronger word than the source uses for the same thing.
- scope: the source speaks of some people, places, times or cases, and the tag of more.
- condition: the source makes the claim only if or when something holds, and the tag leaves that out.
- comparison: the tag compares the thing with something the source does not compare it with.
- consequence: the tag draws a result that the source does not state.
- half_finding: the quotation gives a finding with a part that cuts against it, and the tag gives only the part that helps.
- unexplained_term: the tag uses an acronym or a name that the source made up, and a listener could not know what it means. A term that most high school debaters know is not a fault.
Leave faults empty when there are none. Many tags are right as they are.

In paragraphs, give the numbers of the paragraphs that make the tag's claim most plainly.

Then give the tag:
- When faults is empty, give the tag back exactly as it is, even if you would word it another way.
- Otherwise change only what is at fault. Put back the source's scope or condition. Put in the other half of the finding. Take out the comparison, the consequence or the stronger word. Say a term in plain words, as the quotation explains it. Leave the rest of the tag as it is.
- A flat tag stays flat, even when the source is cautious. Never add "could", "may" or "might" for safety.
- Never start the tag with a person's name, and never put an example in it.
- Never claim more than the tag you were given.
- Keep it one short claim that a debater wants to read aloud, in your own words: usually 5 to 15 words, and up to 20 when the mending needs them.

In unsupported_need, name in at most 15 words of your own the part of the need that the quotation does not support. Give null when it supports the whole need.

Never copy a phrase from the source into the tag or into unsupported_need, except a name. Answer by calling the tool once.
<!-- user -->
Research need: {{ research_need }}

The tag: {{ tag }}

The quotation:

{{ numbered_passages }}
```

The answer, for an invented card:

```text
{"faults": ["comparison"], "paragraphs": [7], "tag": "A port strike will raise food prices within weeks",
 "unsupported_need": "that the rise would cause a recession"}
```

* **The list comes before the tag** because Sonnet 4.6 has no thinking step here. The model has to find the fault before it rewrites.
* **It may use up to 20 words.** Of the nine tags the coach changed, eight run to 9 to 19 words and one to 24. `card.select` asks for 5 to 12, and 23 of the 51 dev tags are already over. This is a
  request in the prompt. Code enforces only today's 300 characters.
* **Nothing here comes from the real cuts.** Before it is released, a program checks that it shares no run of words with a dev article or tag.

**What code does with the answer:**

| Answer | The card's tag | What `cut` says |
|---|---|---|
| `faults` is empty | The first tag, whatever the answer's own tag says | Nothing |
| `faults` is filled and the tag is new | The new tag. The first is kept in the card's record | The tag was changed, with the first one shown |
| Unusable: it does not fit the schema, names a paragraph outside the cut, copies 12 words in a row, or lists a fault and returns the same tag | One repair, then the first tag | The tag was not checked |
| The budget or the provider refuses it, or the job runs out of time | The first tag | The tag was not checked |

* **Code never edits a tag,** adds a word, or judges which of two tags is better.
* **No status changes.** The outcome is not a reason on the card, so it cannot make a card UNVERIFIED.
* **It gets 30 seconds.** Otherwise a slow answer could use up the time that `card.markup` needs. The slowest similar call in the log took 15, on ordinary cuts.
* **A web job already out of time** cannot start `card.markup` either, so it ends as it does today.
* **The coach's own edits are never touched.** The question is asked only while a card is being cut, about the tag the model just wrote.

### How it avoids the opposite fault

* **The prompt says it three times:** many tags are right, a flat statement stays flat, and "could" is never added for safety.
* **A flat tag may stand on a cautious source,** as the coach ruled.
* **An empty list keeps the first tag by code,** so a needless rewording cannot get through.
* **The pass rule counts it.** One more tag marked too weak than before fails the rule on dev.
* **The report counts every new tag with a "could", "may" or "might"** that the first did not have, for the coach to look at. Nothing acts on that count.

### What a changed tag does to the underlining

* **What can't be reused:** the saved `card.markup` answer of every card whose tag changes, because the tag is part of the request. If the question changes the tags I counted, that is 17 of the
  51 saved answers above. At the same rate it is about 27 of the 81 for all 27 cards.
* **What can:** every `card.select` answer, and the markup of every card whose tag stays the same, word for word.
* **What recording them again costs:** about 27 × $0.031 = **$0.85** on Sonnet 5.6.
* **How the report shows that underlining gets no worse.** Three samples of the 27 dev cards, on the same cuts, with and without the question. All of these must hold, and they are committed first:

| | Now, mean of samples 4 to 6 | Asks |
|---|---|---|
| Underline precision | 0.480 | 0.460 or more |
| Underline recall | 0.562 | 0.542 or more |
| Underline F1, each card's own, averaged | 0.479 | 0.459 or more |
| Cards with every word underlined, of 81 | 1 (`ld-009`, sample 4) | No more than 1 |
| Cards refused, unsupported text | 0 and 0 | 0 and 0 |
| Selection counts of every card | | Identical |

The 0.02 is the promotion gate's own margin. Single samples of today's state already differ by up to 0.039 in recall, though those differences include different cuts.

### `v1-e09-t63`: after it, not inside it

| | Inside its state | **After it** |
|---|---|---|
| What `v1-e09-t63` waits for | This task's recordings, the coach's reading and a ruling | **Nothing** |
| `v1-e09-t39`'s three dev samples | No longer the candidate's state. Dev is recorded again: about $1.70 | **Read as they are, at no cost** |
| Its one look at held-out | Carries an extra change nobody has seen there | **Measures the state as named** |
| Measured again later | Nothing | **One report of the student state with the question, all 41 cases: about $0.80** |
| Until then | Students get checked tags from the first day | **Students' tags have today's fault** |

**I recommend after.** What would have to be measured again is the tags and the underlining of changed tags. The cuts would not: their answers are reused and their scores must come out identical. That
report does read held-out a second time. It chooses nothing there, since the question is fixed on dev first.

### `v1-e09-t58`, and cuts that change after the tag

The order on a card would be: `card.select`; joining and moving the ends; any second look or trim; **the tag question**; `card.markup`; `v1-e09-t58`'s second question; whole sentences.

* **`v1-e09-t58` needs no change.** Its question carries `card.markup`'s request unchanged, so it carries the settled tag. It is never asked about a tag.
* **Its six saved answers** can be reused only where the tag stays the same. Prod's report under that task's ac4 is not affected, because the question would not be in prod yet.
* **A joined or moved cut is the case this order is for.** The tag was written before the change, and the question reads the cut after it. None of the 51 dev cuts was joined, so dev does not
  test that case. A test with an invented article will.
* **A cut whose passage does not fit the article, or that was refused,** is not asked about.

### The pass rule

The PM's rulings change this part. The PM first fixed "at least five of the six mended". The coach kept the old tag on two of those six, so that condition can no longer be met as
written. I propose the same words for the six cases whose first tag was wrong, 1, 2, 4, 14, 15 and 16. **The question passes when all of these hold:**

1. **At least five of those six are mended.** Mended means that the coach marks the new tag right for the tool's own cut. It need not match the coach's wording.
2. **No control is made worse.** There are 14: controls 1 to 4, the seven cases whose old tag the coach kept, and cases 3, 8 and 11. A tag that stays the same passes. One that changes must be marked right.
3. **On dev, fewer tags are marked too strong** than among the first tags.
4. **On dev, no more are marked too weak.**
5. **The passages of every card are the same** with and without the question, and no card is refused.

Then the underlining table above decides whether the ruling on dev can be asked for.

**How the coach reads them:**

* **One page, outside the repository.** Each card shows its cut once, then the two tags in an order drawn by a fixed rule. A tag that did not change is shown once and counts for both.
* **Not shown:** which tag is new, the need, or my sorting. The need is usually the coach's own tag, so it would steer the answer. The key is a separate file, opened after the marks are saved.
* **Three marks:** too strong, right, too weak. The real cuts get a fourth, "not clear to a listener", for the terms. A tag that gives half a finding is too strong.
* **All 27 dev cards, from sample 4.** The spec says 20, which was version 2's count.
* **Time:** about an hour for the 27 dev cuts, at some 415 words each. About half an hour for the real ones, where only changed tags need reading. Two sittings.
* **The real cuts cannot be read blind.** The coach has seen the 16 old tags and corrected them. Only dev's reading is blind.

**One control is a close call on certainty.**

### The recordings and their caps

The operator makes all of them, each on the PM's go. Nothing here is paste-ready, on purpose.

| Step | Calls | Expected | Cap |
|---|---|---|---|
| The six cases and 14 controls, tags only | 20 on Sonnet 4.6 | $0.30 | $2.60 |
| Dev sample 4, tags only | 27 on Sonnet 4.6 | $0.30 | $0.75 |
| **The coach reads both. If the rule fails, it stops here** | | | |
| Dev samples 4 to 6: the other tags, then the markup of changed tags | 54 on 4.6, about 27 on 5.6 | $1.40 | $2.50 a sample, $7.50 |
| **In all** | | **About $2.00** | **$10.85** |

* **The first cap** is the guard's worst case, about $2.55: every answer and every repair at its limit.
* **The others** cover every tag changed and every call repaired at its usual length, plus room for the dearest call. They do not cover runaway answers. I would price them again with the guard on
  the finished code before any block is written.
* **Later, with its own go:** prod's state with the question, one sample of all 41 cases, about $0.80 if prod's tags change as often as dev's.

### What the report must show for the promotion gate

The gate already refuses a step that is pinned under `complex_reasoning` and missing from the named report (`v1-e09-t56`), so a pinned `card.check_tag` can't slip past it. Until a pin it is listed under
`evaluation_only`. The gate can't see whether a tag is right, so the pull request that pins it needs all of these:

* **The named report,** made with the question at its pin, that passes the gate on cuts and underlining.
* **Selection counts identical,** card by card, to the same state's report without the question.
* **In the report's run:** how many tags were asked about, changed, kept and not checked. Counts only, with no tag.
* **In `docs/data`:** the coach's marks as counts, old and new, on the cases, the controls and dev, and the rule they were read against.
* **The PM's ruling,** which names those marks. The runbook would say that a passing gate says nothing about tags.

### The note `cut` shows

The proposal's words. [What was built](#the-note-as-built) differs: the JSON holds only the alignment.

It is shown when `need_alignment` is not direct, or when the question names an unsupported part. It is a note and never a reason. It adds nothing when the evidence is direct and no part is named.

| When | Words |
|---|---|
| Partial | "This card proves only part of what you asked for. You asked for: *need*. The card's tag: *tag*." |
| Tangential | "This card is near what you asked for but does not prove it. You asked for: *need*. The card's tag: *tag*." |
| Direct, but a part is named | The words for partial |
| A part is named, added to any of these | "The cut does not support: *the part*." |
| The tag was changed | "The first tag did not match the cut, so it was changed. It was: *first tag*." |
| The tag was not checked | "The tag was not checked against the cut. Compare them before you read this card in a round." |

In `--json`, each key is written only when there is something to say:

```text
"need_support": {"alignment": "partial", "need": "...", "tag": "...", "unsupported": "..." or null}
"tag_check": {"outcome": "changed" or "not_checked", "first_tag": "..." or null}
```

* **How often:** on dev's saved answers the note would show on 31 of 81 cards, and on 9 of 81 of prod's.
* **The words come from one function,** so `v1-e09-t57`'s commands can show them.
* **It has to wait for `v1-e09-t57` to merge,** because both belong in `cut_presenter.py`. I have not touched that file.
* **This part needs no model call,** except for the unsupported part, so it can ship even if the question fails its rule.

## Questions for the PM

[All twelve are answered](#the-twelve-questions-answered).

1. **Go on with the question of its own?** The coach's answers leave 6 real faults in the 50 real cuts, and about a third of dev's tags by my count. I recommend yes, with the draft above, on the class
   route in dev and prod. The first two recordings cost about $0.60 and show whether the coach sees the fault on dev. If the coach marks few dev tags too strong, stop there.
2. **Does the pass rule move to the six cases whose first tag was wrong?** I recommend yes, with the PM's five of six. As written, the rule can no longer be met.
3. **Can you give the needs for the 20 real cards?** The coach did not type them. `debate-research cut` requires `--need`, so the command or script that made the cuts has them. I recommend taking them
   from there. If they are lost, I recommend that each card's first tag stands in for its need, and that the report says so. That tests the tags and not the part of the need the cut does not support.
4. **May the recorder reuse dev's saved answers in `t39-golden-3`?** They hold the only answers for 10 of the 27 dev cards. I recommend yes for the dev split alone: a program reads them by each dev card's
   own request, and no session opens the folder. The other choice is to record only the 17 cards.
5. **27 dev cards, or the spec's 20?** I recommend 27, with the spec amended.
6. **May a mended tag run to 20 words?** I recommend yes.
7. **After `v1-e09-t63`, or inside it?** I recommend after.
8. **Does `cut` say when it changed a tag, with the first one?** I recommend yes. The coach should not find a changed claim by accident.
9. **Are the underlining limits right?** I recommend 0.02 on each figure, the gate's margin.
10. **May the need note be built first,** once `v1-e09-t57` has merged? I recommend yes. It needs no recording, and the coach's answers do not touch it.
11. **Should the question also mend terms?** I recommend yes. Two of the six cases are of that kind, and it costs no extra call.
12. **Should `card.select` learn the coach's two rules,** no author's name first and no example in a tag? I recommend a note for a later `card.select` version, and no change here.

## Plan nodes

<!-- One row per Plan graph node, in the order they were completed. -->

| Node | Status | Notes |
|---|---|---|
| `the-tag-claims-no-more-than-the-cut` | Done | The need note is built. The coach's reading says that the question is not |

## Acceptance criteria

<!-- Goal criteria (ac1…) and every node criterion. Status: PASS / FAIL / NOT RUN. -->

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on, and the report holds the rulings and the reading rule, committed before the page was made | PASS | [The rulings](#the-pms-rulings-2026-12-26) and [the rule](#the-rule-for-the-coachs-reading-of-dev). The rule's commit is dated 19:14:32 Central on 2026-12-26 (the author date, which a rebase keeps), and the page's file 19:14:53 |
| ac2: the coach's marks are read once against the rule and given as counts, and the report says whether the question goes on | PASS | [The coach's reading of dev](#the-coachs-reading-of-dev-2026-12-27): the marks are below both of the rule's numbers, so the question does not go on |
| ac3: `cut` and the commands that share its notes say when the evidence is not direct, `--json` holds the outcome alone, and nothing is added when it is direct | PASS | 8 tests failed at their assertions first, then passed. [Checks](#checks-run) |
| ac4: the question is built only if the reading and a new ruling say so; if not, nothing of it is built and the report says so | PASS | The reading says stop, so nothing of the question is built. Only its draft is in this report |
| Node: the tag checks pass | PASS | The node's own command: 710 passed in 74 s |

### Checks run

| Check | Result |
|---|---|
| Red run, with the field added and nothing filling or showing it | 8 failed, each at its own assertion. The "direct" and "no evidence" cases pass before and after, since nothing is shown there |
| 7 planted breaks | All caught. One survived at first, a tag that is not put on one line. The one-line test now covers it |
| The affected set | `affected_tests.py --run --slow`, 310 files: 7576 passed in 442.98s (0:07:22), then the slow tests: 12 passed |
| ruff, pyright (whole project), lint-imports, thin handlers | Clean, 0 errors, 24 contracts kept, 91 handlers in bounds |
| `validate_specs.py`, `check_links.py`, `check_command_blocks.py`, `docs_index.py --check-descriptions` | OK |
| Sync onto dev with batch 2026-12-27b | Clean. It brought specs and documents only, no code, so the tests above still describe this branch and were not run again |
| Left to CI | `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed no file in either |

## Files changed

<!-- Group by package or directory; one line on why each group changed. -->

* `debate_core.application`: `CutResult.need_shortfall` carries what `card.select` answered about the need. It was dropped before.
* `debate_cli/presenters/card_notes.py`: the note's words and its JSON key, for all four commands.
* Tests in both packages, and the shared card with every warning.
* `docs/guides/daily-digests.md`: one row for the note in the table of warnings.

## Tests added and removed

<!-- Working agreement 12. More than 25 added tests, or more than 10 seconds, needs a sentence saying
why. Evidence text, removals, access control and spending limits keep their thorough tests. -->

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 7 cases in 3 tests, and 5 tests extended | 0 | About 1.4 |

## Deviations from the spec

**None from the spec as the PM rewrote it** (batch 2026-12-27b). One difference for the PM: part 3 counts 15 controls, which includes case 2. The PM's later ruling leaves case 2 out, so
there are 14. It matters only if the question is built.

**`docs/guides/daily-digests.md` is outside the task's packages.** Its table lists every warning line, so it would have been wrong without the new one. The PM approved the row.

## Decisions and assumptions

<!-- Choices the spec left open, with the reasoning. -->

* **The tags were read with a scratch program outside the repository.** It read the 27 dev cases, made each dev card's own request and replayed its saved answer. It loaded no held-out case.
* **The agreed tags are kept outside the repository,** in `~/.debate-intelligence/t60-tags/`. One had two typing slips, which I corrected, and one a capital letter.
* **On 11 of the 16 cases the coach's finished card is a shorter or split cut.** The cases are measured on the tool's own cuts, because those are what the question would read.

## Operator follow-ups

<!-- Commands the operator must run (anything over ~2 minutes), with where to run them, the exact
command, expected runtime and what success looks like. Also GitHub/AWS settings to change. -->

* **The coach:** mark the tags on the page, about 25 minutes. The session gives its path in the chat.
* **No command to run.**

## Follow-up work

<!-- Bugs, gaps or ideas outside this task's scope, each with the task or epic it belongs to.
The PM decides whether they become spec changes or new tasks. -->

None.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-26

**Notes:** Accepted, partial. Read at `597e230`. ac1 and ac3 pass. ac2 and ac4 wait for the coach's reading, so the phase stays InProgress and the pull request is `--partial`.

* **The note does what ac3 asks.** It shows the need beside the tag when `card.select` answered partial or tangential, says nothing when it answered direct or when the card has no evidence on it, and comes from the one function that `cut`, `search --auto-cut`, `daily --auto-cut` and `find` share.
* **It changes nothing else.** It adds no reason and no status, it is not in the .docx or the manifest, and its JSON key holds only the alignment. No card prompt, pin or route changed, and the students' web pages are not touched.
* **Tests.** I ran the command tests for cut, find, daily and batch reports, and the card service's: 400 passed. One failed, `test_a_run_that_cannot_write_its_digest_marks_nothing_seen`, which fails the same way on dev in the PM's container and is not this branch's. I broke the code four ways (no check for evidence, the wrong need, the need put in the JSON, partial and tangential swapped) and each was caught. Ruff, pyright on both packages and `validate_specs.py` are clean.
* **The report and the commit messages** quote no real card, source or tag.
* **The rule for the coach's reading was committed before the page was made,** by the times the report gives. I have not seen the page itself, which is outside the repository. The tag the coach had already seen stays, and the marks on the 8 are given with and without it.
* **Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`, which must be green before the merge.

## PM review

**Verdict:** ACCEPTED

**Reviewed by / date:** PM (Claude), 2026-12-27

**Notes:** Accepted, complete. The coach's 25 marks were read once against the committed rule: 4 of the 17 on 3 cards, where it asked for 9 on 5. The question that mends tags is not built. ac2 and ac4 pass, and the note merged in #1185.
