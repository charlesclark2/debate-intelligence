# Session report: v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model

| | |
|---|---|
| Task | `v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model` — A model sorts the cards no team labelled into uniqueness, link, internal link, impact, inherency, solvency or framework |
| Spec | [`plan_specs/v1/e32-argument-landscape/t76-an-unlabelled-card-gets-its-role-from-a-model.yaml`](../../plan_specs/v1/e32-argument-landscape/t76-an-unlabelled-card-gets-its-role-from-a-model.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model` |
| Session status | PARTIAL: the proposal, waiting for the PM's rulings. LD's counts are the operator's <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

This is the proposal the spec asks for. **No code of the stage is written and no model was called.** The Goal stays
`InProgress`.

* **Policy is counted. LD is not yet:** its block is [below](#operator-follow-ups), and it should run before the
  restored copy is deleted.
* **Ask by card, not by tag.** Teams write different tags on the same card. Forty cards a position cover 63% of the copies
  with no role, and forty tags cover 43% ([question 13](#questions-for-the-pm)).
* **The gap is in the advantages.** On Policy, 94% of an advantage's cards have no role, and 58 of its 102 chain rows
  are empty. On the DAs it is 44% of the cards and 25 of 80 rows.
* **It is cheap.** I estimate a first run of both events at about $0.75 on Claude Haiku 4.5 and $2.25 on Claude
  Sonnet 4.6, retries included. The spec's ceiling was $3 and $9.
* **Three things in the spec don't hold as written,** and I need rulings on them first:
  1. The free test sends cards that teams labelled. The policy's paragraph covers only cards **no** team labelled
     ([question 1](#questions-for-the-pm)).
  2. If the coach's 60 are drawn from cards that would print, "answers at least 45 of 60" can't fail, because every
     card that would print has an answer ([question 4](#questions-for-the-pm)).
  3. Sixty cards tell a 90% model from a 75% one, but not an 85% one from an 80% one
     ([question 5](#questions-for-the-pm)).

Real tags are only in private files outside the repository, for the PM. Every tag here is made up.

## 1. The counts

**What ran.** `count_card_roles.py`, read-only, kept in `~/Documents/debate/pm-inbox/v1-e32-t76`. It reads the
manifests, the parsed store and the suppression list, and counts with the report's own code. Framework cards are
`v1-e32-t75`'s, as ruled: the script's words are identical to the ones now on dev. It used no bucket, lock, publish or
model, and it writes nothing to the store.

`debate.sqlite3` had the same SHA-256 before and after the first run. By the end of the session it had another, last
written at 12:18 on 2027-01-01. The script never opens that file, and other sessions were using this Mac's store then. I
did not find out which one wrote it.

**Which Policy week.** The newest week this Mac has parsed in full is **2026-10-20**. The store also lists 2026-10-27
and 2026-11-03, but none of the 473 and 848 files those weeks added is parsed here. So counts "through 2026-10-27",
which `v1-e32-t75` used too, rest on the files of 2026-10-20. The totals agree with that task's: 31,677 counted cards
and 83 empty rows. Parser `2026.10.27-docx-7`, taxonomy 1.5.1.

### Cards and tags

| Policy | 17 advantages | 20 DAs | Both |
|---|---|---|---|
| Counted cards | 22,164 | 9,513 | 31,677 |
| With a role today | 781 (4%) | 4,446 (47%) | 5,227 (17%) |
| Framework cards, by the ruled words | 159 | 4 | 163 |
| Under the team's own answer heading (`AT:`) | 227 | 770 | 997 |
| No words left after the name scrub | 227 | 68 | 295 |
| **With no role** | **20,770 (94%)** | **4,225 (44%)** | **24,995 (79%)** |
| Distinct tags with a role | 296 | 2,403 | 2,699 |
| **Distinct tags without one** | **4,695** | **2,258** | **6,953** |
| Of those, read by two or more teams | 1,525 | 359 | 1,884 |

### What the cap of 40 takes in

| Policy | Advantages | DAs | Both |
|---|---|---|---|
| Positions with more than 40 such tags | 16 of 17 | 12 of 20 | 28 of 37 |
| Tags asked | 667 (14%) | 654 (29%) | **1,321 (19%)** |
| Cards those tags stand for | 9,139 (44%) | 1,600 (38%) | 10,739 (43%) |
| Asked tags read by two or more teams | 569 | 187 | 756 |
| Asked tags on a card some team did label | 76 | 200 | **276** |

The last row matters. The same card, in another team's file, already carries a team's label. I recommend using that label
and not asking ([question 2](#questions-for-the-pm)).

**By card instead.** The report ranks cards, and one card often carries several tags, some only a typing slip apart:

| Policy, forty a position | Advantages | DAs | Both |
|---|---|---|---|
| By tag: copies covered | 44% | 38% | **43%** |
| By card: cards asked | 649 | 633 | 1,282 |
| By card: copies covered | 66% | 51% | **63%** |
| By card, and no copy has a team's label | 598 | 437 | 1,035 |

### Chain rows filled today

| Policy | Filled | Empty |
|---|---|---|
| 17 advantages, 6 roles each | 44 of 102 (43%) | 58 |
| 20 DAs, 4 roles each | 55 of 80 (69%) | 25 |
| Both | **99 of 182 (54%)** | 83, all in a position with a tag to ask |

| Positions with the role filled | Uniqueness | Link | Internal link | Impact | Inherency | Solvency |
|---|---|---|---|---|---|---|
| Advantages, of 17 | 7 | 8 | 3 | 16 | 2 | 8 |
| DAs, of 20 | 15 | 13 | 10 | 17 | none | none |

**Filled rows can change too.** In 73 of the 99 filled rows, the position has a tag with no role that more teams read than the
row's own card. Any of those rows could be replaced, if the model sorts that card into the row's role.

### The supply for the free test

Distinct tags teams labelled, in Policy. "To draw from" leaves out a tag with under four words once the label's words
are gone.

| Role | Advantages: cards, tags | To draw from | DAs: cards, tags | To draw from |
|---|---|---|---|---|
| Uniqueness | 54, 37 | 35 | 1,341, 792 | 655 |
| Link | 33, 32 | 30 | 1,786, 945 | 874 |
| Internal link | 15, 15 | **14** | 387, 242 | 230 |
| Impact | 628, 177 | 90 | 963, 516 | 422 |
| Inherency | 8, 6 | **6** | none | none |
| Solvency | 44, 32 | 29 | none | none |
| Under an answer heading | 227, 161 | not a role | 770, 555 | not a role |

* **482 of the 628 advantage impacts** are labelled only by their own first words, such as "extinction". Nobody labelled
  them, so they are not test material.
* **Teams disagree with each other.** Two or more teams labelled the same tag 466 times, and on 58 of them (12%) the
  labels differ. So no model can score near 100% against the teams' labels.

### LD

Not counted here. `v1-e32-t75`'s count through 2026-12-29 gives the size: 7 advantages with 1,840 cards and 8 DAs with
236. 65 of the 74 chain rows were empty. So LD asks about at most 600 tags (15 positions at 40), and teams labelled very
little: only 9 chain rows were filled, and 86 cards were impact cards. **LD gives the free test next to no supply.**

## 2. The prompt

`prompts/landscape/card_role.md`, version 1.0.0. One position a call, up to 20 cards.

System message:

```text
You sort high school debate cards by the part each one plays in an argument.

A card is a quotation a debater reads in a round. Above it the debater writes a tag: one line that says what the card proves. You see tags, never the quotation. All the cards in one request belong to one argument, which is either an advantage (a reason the plan, or the affirmative side, is good) or a disadvantage (a reason it is bad).

The parts:
- uniqueness: what is true now, without the plan: a trend, a forecast, or a balance that holds or is failing.
- link: the plan, or the other side's position, causes the first change in this argument.
- internal_link: a step in the middle: one effect leads to the next, and it is neither the plan's first change nor the final harm.
- impact: the final harm or good, and how large, likely or soon it is: war, extinction, deaths, a collapse.
- inherency (advantages only): why the plan is not happening already: a law, a policy or a barrier in the way.
- solvency (advantages only): the plan works: it fixes the harm, or can be carried out.
- framework: how the judge should weigh or compare, or which ethics to use, and not a claim about this argument's own facts.
- answer: the card argues against this argument, or replies to an objection to it.
- unclear: the tag does not say which part it plays.

For each card you get an id, its tag, the headings just above it, and the tags of the cards before and after it in the same file. Everything is in lower case without punctuation. Some words were taken out, so there may be gaps. Don't guess what was there.

How to choose:
- Judge the card by its own tag. Use the headings and the cards beside it only to tell two parts apart. The cards beside it may play other parts.
- A card often runs from a cause to a war or a collapse. Choose impact when the tag's point is the final harm, and internal_link when its point is the step that leads there.
- "That causes", "it solves" and the like point to the card before.
- Choose only from the roles listed for this argument.
- Choose unclear when two parts fit equally well, or the tag is too short. A wrong part is worse than unclear.

Say how sure you are: sure, when the tag itself says it; likely, when the cards beside it settle it; guess, for anything less.

Answer every card once, by its id, by calling the tool once. Write nothing else.
```

User message:

```text
The argument: {{ label }} ({{ kind }}).
What it says: {{ description }}
The roles you may use: {{ roles }}

The cards, as a JSON list:

{{ cards }}
```

**The roles sent** are `uniqueness, link, internal_link, impact, framework, answer, unclear` for a DA, and the same with
`inherency, solvency` for an advantage.

**The schema,** `CardRoleAnswers`:

| Field | Allowed |
|---|---|
| `cards` | 1 to 20 items, one per id sent |
| `cards[].id` | `c1` to `c20` |
| `cards[].role` | one of the nine words above |
| `cards[].sure` | `sure`, `likely` or `guess` |

There is no free text in an answer. So the model can't return a name, a quotation or a reason, which is how a name got into
`v1-e32-t66`'s cassette.

**What code does with it:**

* An id missing, repeated or not sent, or a role the position's kind doesn't allow, is refused. The call gets one retry.
  If that fails too, those cards have no role.
* `answer` and `unclear` fill nothing. So does any role marked `guess`.
* `framework` may fill `v1-e32-t75`'s Framework row, with the mark.

**A made-up request,** on an invented topic:

```text
The argument: Harbor safety (advantage).
What it says: Old port wiring starts fires that close harbors.
The roles you may use: uniqueness, link, internal_link, impact, inherency, solvency, framework, answer, unclear

The cards, as a JSON list:

[
 {"id": "c1", "tag": "old wiring makes port fires likely this decade", "headings": [], "before": null, "after": "a port fire shuts the harbor for months"},
 {"id": "c2", "tag": "a port fire shuts the harbor for months", "headings": [], "before": "old wiring makes port fires likely this decade", "after": "that starves the coast"},
 {"id": "c3", "tag": "that starves the coast", "headings": [], "before": "a port fire shuts the harbor for months", "after": "federal inspectors fix the wiring"},
 {"id": "c4", "tag": "prefer our evidence", "headings": ["extra"], "before": null, "after": null}
]
```

**Its made-up answer:**

```json
{"cards": [
  {"id": "c1", "role": "uniqueness", "sure": "sure"},
  {"id": "c2", "role": "internal_link", "sure": "likely"},
  {"id": "c3", "role": "impact", "sure": "likely"},
  {"id": "c4", "role": "unclear", "sure": "sure"}
]}
```

**The coach should read the definitions first.** In an advantage, "the plan fixes it" could be a link or solvency, and "the
problem exists now" could be uniqueness or inherency. The prompt picks solvency and uniqueness. The test measures the
model against the coach, so the two must mean the same thing ([question 3](#questions-for-the-pm)).

## 3. What is sent, against the policy

| Field | Where it comes from | In the policy's paragraph? |
|---|---|---|
| Position's name | The committed taxonomy | Yes |
| Position's description | The committed taxonomy | Yes |
| Advantage or disadvantage, and the roles allowed | The committed taxonomy | Not named. It is our own word, not a team's ([question 8](#questions-for-the-pm)) |
| The tag | The card, scrubbed | Yes |
| The headings | Only those below the position's own heading, scrubbed | Yes, and narrower than "the headings over it" |
| The tags before and after | The cards beside it in the same file, under the same position heading, scrubbed | Yes |
| The id, `c1` to `c20` | The card's place in the call | Carries nothing |

**What a call looks like on Policy** (counted): a tag has 69 characters on average and 370 at most. 1,042 of the 1,321
asked tags have no sub-heading at all, and 249 have no tag before. So the model mostly has the tag and its two
neighbours.

**The scrub** is the one every landscape prompt uses (`card_tag` with `DisclosedNames`). It lower-cases the text and takes
out every school and team code of the caselist, and every disclosing team's school, code and tournament. It took words
out of 63 of the 1,321 asked tags.

**How I know what can't get in:**

| Not sent | Why it can't be |
|---|---|
| Evidence, cite | The request is built from a type with four fields: tag, headings, before and after. The report's card object holds no evidence, and its cite is never passed. A test pins the exact keys |
| School, team code, tournament | The scrub, then the name scan over every prompt before the first call. One hit, and nothing is asked |
| Round, file path, digest | Not a field. Saved digests stay on the Mac and are never sent |
| How many teams read it | Not a field, and nothing in the prompt says it |

**What is left, stated plainly.** A tag is whatever a debater typed.

* A **debater's name** in a tag would be sent. No list of names exists to check against. `v1-e32-t70` has the same gap.
* A debater can paste **an author, a cite or a line of evidence** into a tag. I recommend two guards: take out the pattern
  "Name 24", and never ask about a tag over 60 words.

**The conditions named in the policy:** 1 (only through the ModelRouter, to Amazon Bedrock), 2 (zero retention, no
logging), 4 (no identifiers), 6 (made-up cassettes only in the repository) and 7 (saved answers) are met as
`v1-e32-t70` meets them.

## 4. The free test

**It needs a ruling before it can run.** The paragraph allows sending a card "that no team labelled", and the first
sentence of condition 3 keeps every other matched card out. This test sends labelled ones. I recommend one more
sentence, for the coach to approve:

> To test the model, the same may be sent for at most 300 cards that teams did label, with the label's words taken out.

**How the cards are drawn.** A fixed seed, committed before anything is recorded. Distinct tags with exactly one role,
spread over the positions as evenly as the supply allows.

| Policy | Uniqueness | Link | Internal link | Impact | Inherency | Solvency | Answer | Total |
|---|---|---|---|---|---|---|---|---|
| Advantages | 30 | 30 | 14 | 30 | 6 | 29 | 20 | 159 |
| DAs | 30 | 30 | 30 | 30 | none | none | 21 | 141 |

"Answer" cards come from under a team's own `AT:` heading. Advantages can't be balanced: 14 internal links and 6
inherency cards are all there are, from 3 and 2 positions.

**How the label comes out:**

1. The label words of every role go, anywhere in the tag and in the sub-headings: `uniqueness`, `uq`, `link(s)`,
   `internal link(s)`, `il`, `impact(s)`, `harm(s)`, `inherency`, `inh`, `solvency`, `solv`.
2. A sub-heading left empty is not sent. An `AT:` heading is not sent at all.
3. The neighbours' tags stay as they are, as in real use. A label word stands in a neighbour's tag about as often for asked
   tags (118 of 1,321, 9%) as for labelled ones (267 of 2,701, 10%), so they give no extra hint.

**A tag that then says nothing** is one with under four words left. It is not drawn, and the next in the order takes its
place. In Policy that leaves out 22 advantage tags and 247 DA tags.

**An extra check that takes no coach time:** `v1-e32-t75` found 36 framework tags in Policy by its words and 20 more by meaning, and the
PM has both lists. Asking about those shows whether the model calls framework cards impacts. The coach's 60 will hold too
few to tell.

**What this test can't show:**

* how the model does on **LD**, or on an advantage's internal links and inherency;
* how it does on **unlabelled** cards: a team that labels its cards writes them differently;
* a score near 100%: the teams differ on 12% of shared tags.

So I recommend it as a check for a failure, with no pass mark of its own, and with the table of which role is mistaken for
which.

## 5. The coach's 60 cards

**The draw.** The spec draws from cards "that would print". Which cards print depends on the model's answers, so that draw
can't be made first. And a card that prints has an answer, so the 45 of 60 would be met by everyone. I recommend drawing
**before any answer**, from the cards likeliest to print:

* each position's ten most-read asked tags, by teams (370 in Policy, 276 of them read by two or more teams);
* 30 from each event: 18 from advantages and 12 from DAs, close to where the empty rows are;
* at most three from a position, in an order fixed by a committed seed;
* no tag that is also in the free test.

**The page.** One local file, like `v1-e32-t70`'s: no request, marks kept in the browser, a Save button that writes a CSV.

* It shows the position's name and description, then the tag, sub-headings and neighbours **exactly as the model gets them**.
* The coach picks one role, and may tick a second that would also be right. "Can't tell" is a choice.
* **The page holds no model answer.** A command compares the saved file with each model's answers afterwards, and prints
  counts.

**How a card is scored:**

| The coach picks | The model answers | Counts as |
|---|---|---|
| One or two roles | One of them | Answered, right |
| One or two roles | Another role | Answered, wrong |
| Can't tell | Any role | Answered, wrong: it would have printed |
| Anything | `unclear`, or any role with `guess` | Not answered |

**Time:** about 20 to 30 minutes, at 20 to 30 seconds a card (estimated). One sitting serves both models and the
classifier.

### Can 60 cards tell a good model from a poor one?

Only partly. The chance of reaching 85%, by how often the model is truly right (computed):

| Truly right | 75% | 80% | 85% | 90% | 95% |
|---|---|---|---|---|---|
| Answers 45 | 4% | 18% | 48% | 84% | 99% |
| Answers all 60 | 5% | 21% | 59% | 93% | 100% |
| **60 cards, then 60 more if the first score is close** (52 answered each time) | 1% | 9% | 50% | 95% | 100% |

* **A 75% model is caught.** An 80% one passes about one time in five.
* **Three tries make that worse.** With two models and the classifier, and if their errors were independent, an 80% one
  gets through about 40% of the time.
* A score of 85% on 60 cards means the truth is somewhere from 74% to 92%.
* **The framework bar can't fail by itself.** Of the 370 tags Policy's 30 would be drawn from, 11 speak of ethics or weighing. So
  I expect about one in Policy's 30, and with two or fewer "at most 2 called impacts" is always met.

**I recommend the two-step reading.** Of the cards answered in the first 60: under 78% right fails, 93% or more passes, and
anything between is settled by 60 more, at 85% of all. That costs the coach a second half hour only when it is close. Framework is
judged on the extra check in section 4.

## 6. The local classifier of v1-e32-t21

It costs no call and sends nothing anywhere. It would be TF-IDF and logistic regression on the tag, sub-headings and neighbours,
with the label words out.

**What it needs:** the labelled tags as rows, the "three teams carry a word" rule that keeps names out, and
scikit-learn. That is a development package here. If the classifier passed, an installed build and the weekly run's image
would need it too.

**Are there enough cards?**

| | Distinct tags to train on | Enough? |
|---|---|---|
| Policy DAs | 2,181 over 4 roles | Yes |
| Policy advantages | 204 over 6 roles, with 14 internal links and 6 inherency | **No** |
| LD | Almost none | **No**; it would have to learn from health care cards |
| Framework | 36 by the words, 20 by meaning | No |

So it can learn the DAs, which need it least, and not the advantages or LD. I expect it to fail. Scoring it is still
worth it, because it takes one script and no coach time. I would not build the wiring unless it passes.

## 7. What it costs

**Every figure is estimated.** Characters are counted from Policy's real tags. Tokens use `v1-e32-t70`'s rate: 0.30 a
character and 1,200 fixed a call. I allow 22 tokens an answer and one call in five asked twice. Prices are
`config/model_pricing.yaml`'s: Haiku 4.5 at $0.0011 in and $0.0055 out per 1,000 tokens, and Sonnet 4.6 at $0.0033 and
$0.0165.

| | Cards | Calls | Tokens in / out | Haiku 4.5 | Sonnet 4.6 |
|---|---|---|---|---|---|
| One call, no retry | 20 | 1 | 3,500 / 455 | $0.006 | $0.019 |
| First run, Policy | 1,321 | 70 | 286,000 / 36,000 | $0.51 | $1.54 |
| First run, LD, at most | 600 | 30 | 126,000 / 16,000 | $0.23 | $0.69 |
| A normal week, both events | 339 | at most 52 | 154,000 / 10,000 | $0.22 | $0.67 |
| The free test | 300 | about 40 | 122,000 / 9,000 | $0.18 | $0.55 |
| The coach's 60 | 60 | about 30 | 77,000 / 2,000 | $0.10 | $0.29 |
| **Both tests, both models** | | | | **$1.12 together** | |

**The normal week** is Policy's change from 2026-10-13 to 2026-10-20, the last week parsed in full: 233 new questions of 1,321. I
assume LD changes by the same share. Early in a topic it will be more, up to a first run.

If every call were asked twice and every answer ran to its limit, a first run of both events would cost $2.40 on Haiku
and $7.20 on Sonnet. So a $12 cap could never stop a run. I recommend $4 ([question 9](#questions-for-the-pm)).

The prompt is too short for the provider's prompt cache to matter.

## 8. Saved answers, the cap, the scan, a removal and the purge

| Part | Used again from `v1-e32-t70` | New |
|---|---|---|
| Saved answers | A file per caselist, written whole, holding digests and no text | `<data dir>/landscape/card_roles/<caselist>.jsonl`: the position, a digest of what was sent, the role, how sure, the prompt version, the model and the date |
| When a card is asked again | The idea of "still stands" | A saved answer stands while its tag, one file's sub-headings and neighbours for it, the description, the prompt version and the model are unchanged. It keeps its answer while any one copy still has that surrounding: 233 new questions in a Policy week, against 272 if any change asked again |
| The cap | The budget guard and its stop reason, with the report still made | Only the amount |
| The prompt scan | `name_scan` over every prompt before the first call | The new prompt's fields |
| The cassette scan | It reads what each call wrote, and a hit stops the stage | Nothing in an answer to scan but ids and fixed words |
| The switch | `accepted:` naming the prompt version and model, null until the coach's sample passes | `config/landscape/card_roles.yaml` |
| The coach's test | The draw, page and command pattern | Its own draw, page and scoring |
| A removal | The runbook's block | Two more names in its list: the saved file and the test's folder |
| The yearly purge | Step 2's script and its clock | The new folder and the new prompt's name |

**Two limits to know now:**

* **The weekly cloud run has no saved answers and may not call a model.** Like the summaries, sorted roles vanish from the
  report it makes, until a task like `v1-e40-t57` carries them. I recommend widening that task.
* **`report.md` is kept after a removal,** as it is today with its tags. A printed role stays there beside its tag. It holds no
  new text from the file.

## 9. How "Sorted by AI" looks

Made up, for the coach to approve later. Before, with `v1-e32-t75`'s changes in:

```text
**Harbor safety advantage**

| Rank | Teams | Tag | Cite | Scenario |
| 1 | 4 | Extinction. Port fires spread | Orrin 25 | |

What each impact runs through:

* Rank 1: Old wiring makes port fires likely (card above)

Link chain:

| Role | Teams | Tag | Cite |
| Impact | 4 | Extinction. Port fires spread | Orrin 25 |
| Solvency | 2 | The plan funds port inspectors | Reyes 25 |

No labelled card: uniqueness, link, internal link, inherency.
```

After:

```text
**Harbor safety advantage**

| Rank | Teams | Tag | Cite | Scenario |
| 1 (Sorted by AI) | 7 | Harbor closures starve the coast | Tamsin 25 | |
| 2 | 4 | Extinction. Port fires spread | Orrin 25 | |

What each impact runs through:

* Rank 1: A port fire shuts the harbor for months (internal link, Sorted by AI)
* Rank 2: A port fire shuts the harbor for months (internal link, Sorted by AI)

Link chain:

| Role | Teams | Tag | Cite |
| Uniqueness (Sorted by AI) | 6 | Old wiring makes port fires likely | Vale 24 |
| Internal link (Sorted by AI) | 5 | A port fire shuts the harbor for months | Lund 25 |
| Impact (Sorted by AI) | 7 | Harbor closures starve the coast | Tamsin 25 |
| Solvency | 2 | The plan funds port inspectors | Reyes 25 |

No card found: link, inherency.
```

* **A sorted card can push a team's labelled card down.** That is what "ranked together by teams" means, and the example shows
  it in the impact row.
* The mark also goes in "What each impact runs through", since the policy wants it wherever the role is shown.
* `impact_cards.csv` gets one last column, `sorted_by`, empty or `ai`.
* "How to read the numbers" gets one sentence: "A role marked Sorted by AI was chosen by a model from the tag. Check the file."
* The position summaries read the chain. A sorted role would reach them without its mark, so they should keep reading labelled
  roles only.

## 10. What the build changes

**On top of `v1-e32-t75`,** which merged into dev on 2027-01-01 (#1348), while this was being written. This branch started before
that. The build changes `landscape_report.py` and `render.py`, as that task did, so the branch is synced with dev first. The
framework words stay that task's. `card_roles` doesn't change: a card it gives a role, or that the words catch, is never
asked. The policy is at version 1.39 on dev. Its "Roles of cards" paragraph is the one read here.

| Area | Files |
|---|---|
| New | `prompts/landscape/card_role.md`; `domain/landscape_card_roles.py`; `arguments/landscape/card_role_inputs.py` (what is asked and sent, and the checks); `application/landscape_role_stage.py`; the store, its port and the rules reader; the draw, the page and the test's command; `config/landscape/card_roles.yaml` |
| Changed in `debate_core` | `application/landscape_report.py` (takes the sorted roles beside the labelled ones), `application/landscape_run.py`, `domain/landscape_report.py` (the mark), `arguments/landscape/render.py` |
| Changed in `debate_cli` | `commands/landscape.py`, `container.py` |
| Config and docs | dev's routes, `promoted.yaml`, `prompts.lock.json`, the taxonomy guide, a counts page in `docs/data/`, the removal and purge runbooks |

**Tests that fail first,** about 14:

1. a labelled card, a framework card and one under an `AT:` heading are never asked;
2. the request holds exactly the allowed fields, and a planted cite and evidence line are nowhere in it;
3. only the 40 most-read are asked, in a fixed order;
4. an unknown id, a missing one, or a role the kind doesn't allow is refused (one table of cases);
5. `answer`, `unclear` and `guess` fill nothing;
6. a planted school, code and tournament in a tag, a heading and a neighbour reach no prompt;
7. a name the scrub missed stops the stage before its first call;
8. a planted name in a cassette stops the stage;
9. unchanged cards make no call, and a changed tag, neighbour, description, prompt version or model makes one;
10. at the cap the calls stop and the report is made;
11. every printed sorted role carries its mark (one golden, written by hand first: chain, impact rows, runs-through, CSV);
12. with nothing accepted, the report is byte for byte today's;
13. the draw is the same for a seed, and the page holds no model answer;
14. the runbooks' blocks delete the new saved file.

## Questions for the PM

1. **May the free test send labelled cards?** The policy doesn't allow it today. *Recommended: ask the coach to approve the
   sentence in section 4. If not, drop the free test for the models and use the labelled cards for the classifier only.* The
   spec's ac2, "a labelled card is never sent", then needs "outside the free test".
2. **When another copy of the same card has a team's label, is that the card's role?** It is so for 276 of the 1,321 asked tags.
   *Recommended: yes. Don't ask about it. Once the stage is on, count all of that card's teams in that role, unmarked. Where
   the teams' labels differ, the most teams' label wins. While the stage is off, nothing changes.*
3. **Will the coach read the nine definitions before the recording?** *Recommended: yes, five minutes. The one to settle is
   that in an advantage "the plan fixes it" is solvency, not a link.*
4. **Are the coach's 60 drawn before any answer,** from each position's ten most-read tags? *Recommended: yes. Drawn from
   what would print, the 45 of 60 can't fail.*
5. **Is the two-step reading right,** with 60 more cards only when the first score is between 78% and 93%? *Recommended: yes. If
   you want one sitting only, keep 60 and accept that an 80% model passes about one time in five.*
6. **Is the framework bar judged on `v1-e32-t75`'s framework tags,** at no more than 1 in 10 called an impact? *Recommended:
   yes, beside the coach's 60.*
7. **Is a card under a team's own `AT:` heading left out?** There are 997 cards like it. *Recommended: yes. The team already said
   it is an answer.*
8. **Is the word "advantage" or "disadvantage" covered by the policy?** The paragraph lists the position's name and
   description only. *Recommended: yes, it is our own label. If you'd rather have it written, add it with question 1's sentence.*
9. **Is the cap $4 a run, not $12?** *Recommended: yes. A first run should cost under $2.50 on either model, so $4 stops a
   fault and not a report. One more dollar cap covers both tests together: $3.*
10. **Is one call 20 cards of one position?** *Recommended: yes. Forty a call would save about a quarter of the input cost, which
    is cents, and a failed call would lose twice as much.*
11. **May `v1-e40-t57` carry the sorted roles too?** Without it, each weekly report drops them. *Recommended: yes, and tell the
    coach before the first report made by hand.*
12. **Does the classifier get a score only?** *Recommended: yes. No wiring unless it passes.* The policy's prohibited uses
    name "training models on the corpus". `v1-e32-t21` trained on this Mac under your ruling, so I read that as allowed.
    Please confirm.
13. **May the stage ask by card, and send each card's most-read tag?** *Recommended: yes. It asks slightly less, covers half as many
    copies again, and matches how the report ranks.* The cap stays 40 a position.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-unlabelled-card-gets-its-role-from-a` | NOT STARTED | It waits for the PM's rulings on this proposal |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, ruled on | NOT RUN | The proposal is here with Policy's counts. Open: LD's counts (operator), the ruling, and the measured cost, which comes with the recording |
| ac2: what is never sent, refused or unmarked | NOT RUN | No code before the ruling |
| ac3: planted names | NOT RUN | No code before the ruling |
| ac4: no call for unchanged cards, and the cap | NOT RUN | No code before the ruling |
| ac5: both tests recorded | NOT RUN | The operator and the coach, after the build |
| ac6: a report by hand on dev | NOT RUN | The operator, if a model passes |
| Node: `pytest packages/debate_core/tests -k "landscape and (role or chain or scan)"` | NOT RUN | No code to test |

## Files changed

- This report. Nothing else in the repository.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test suite was run, as the PM asked: only this report changed.

| Check | Result |
|---|---|
| `uv run scripts/validate_specs.py` | OK |
| `scripts/check_links.py` | OK |
| `scripts/check_command_blocks.py --base origin/dev` | OK |

## Deviations from the spec

None made. Questions 1, 4, 6 and 9 ask to change the spec's words.

## Decisions and assumptions

- **A distinct tag** is the scrubbed words of a tag within one position, since that is what would be sent.
- **A tag seen in several files** is asked about once, with the sub-headings and neighbours the most teams' copies have. 762 of
  Policy's 1,321 asked tags have only one surrounding.
- **Neighbours stop at the position's heading.** A card from another argument just above would mislead.
- **Affs are not assigned and quoted texts are not read** in these counts, as in `v1-e32-t75`. Neither touches these cards.
- **The private tag list leaves out more than the report does:** 265 of 1,321 tags that hold a caselist word, look like they name
  an author, or have a capitalised word that is in neither the dictionary nor the taxonomy. It can still miss a surname that is
  an ordinary word.

## Operator follow-ups

**The LD count.** It only reads the restored copy. It uses no bucket, lock, network or model, and deletes nothing. It writes
three private files in `~/Documents/debate/pm-inbox/v1-e32-t76` (`ld-count.txt`, `ld-errors.txt`, `ld-tags.md`) and prints one
line. Rehearsed in zsh against a stand-in copy: a full run, a missing copy and a changed script each ended as described.
**Run it before the copy is deleted.**

**Operator command** (expected runtime under 1 minute)
Where: your Mac, in any terminal window
```bash
(
WT="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model"
DIR="$HOME/Documents/debate/pm-inbox/v1-e32-t76"
COPY="$HOME/.debate-research/prod-publish-2026-12-29"
SUM=76ae23044b0fd06f0e3b70d8c738bf5e036cb87f344f4770837c48a88caa7cb6
umask 077
if [ "$(shasum -a 256 "$DIR/count_card_roles.py" | cut -d' ' -f1)" != "$SUM" ]; then
  echo "STOP: the count script is not the one the report names"
elif [ ! -f "$COPY/debate-research-restored-copy.json" ]; then
  echo "STOP: no restored copy at ${COPY}"
elif "$WT/.venv/bin/python" -B "$DIR/count_card_roles.py" "$COPY" hsld26 "$WT/config/landscape" "$DIR/ld-tags.md" > "$DIR/ld-count.txt" 2> "$DIR/ld-errors.txt"; then
  echo "done: $(head -1 "$DIR/ld-count.txt")"
else
  echo "STOP: the count failed; its reason is in ${DIR}/ld-count.txt or ld-errors.txt"
fi
)
```
Success is one line, `done: hsld26 through 2026-12-29, … topic ld-2027-jan-feb-military-ai …`. `ld-count.txt` holds counts and
position ids only, so it may be pasted to the PM. `ld-tags.md` holds real tags and is for the PM to read on the Mac.

**Policy through 2026-12-29, if the PM wants it.** The same copy may hold that week, which this Mac's own store doesn't. The
same command with `hspolicy26` and other file names would count it. It isn't needed for a ruling.

## Follow-up work

- `v1-e40-t57`: the saved roles in the weekly run, with the saved summaries (question 11).

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
