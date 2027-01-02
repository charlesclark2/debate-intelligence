# Session report: v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model

| | |
|---|---|
| Task | `v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model` — A model sorts the cards no team labelled into uniqueness, link, internal link, impact, inherency, solvency or framework |
| Spec | [`plan_specs/v1/e32-argument-landscape/t76-an-unlabelled-card-gets-its-role-from-a-model.yaml`](../../plan_specs/v1/e32-argument-landscape/t76-an-unlabelled-card-gets-its-role-from-a-model.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model` |
| Session status | PARTIAL: built, and stopped before any model call as the PM asked. Both tests are the operator's and the coach's |

## Summary

**The stage and its tests are built. No model was called, and nothing a debater sees has changed.** Both events are off in
`config/landscape/card_roles.yaml`, and with them off every report file is byte for byte as before. The Goal stays
`InProgress`: ac1's measured cost, ac5 and ac6 need the recording and the coach.

* **The tests are ready to run.** The [operator's steps](#operator-follow-ups) are written for the PM to read first. On this
  Mac's Policy week the draw takes the coach's cards, 257 labelled cards, and all 56 framework tags, and no card names anyone.
* **Cost, estimated:** about $0.25 to ask Haiku about every drawn card and $0.70 for Sonnet, under the $3 cap over both.
* **Over a quarter of the asked Policy cards have unlike tags:** 336 of 1,197 have a copy whose tag shares under half its words
  with the tag the model gets ([ruling 13's count](#what-the-stage-asks-on-policy)). A printed row shows only the asked tag.
* **LD can barely test the model for free.** Teams labelled one advantage card and one DA card that can be drawn. LD rests on the
  coach's picks: 30 cards on each page.
* **Left for the PM to know:** a debater's own name typed in a tag would be sent, unless it is in a team code. No list of
  debaters exists ([ac3](#acceptance-criteria)).

Real tags are only in private files outside the repository. Every tag here is made up.

## The PM's rulings, 2027-01-01

The proposal (`636c8f8`) was accepted with these rulings. Where the proposal below says something else, these win.

| Question | Ruling | Where it is built |
|---|---|---|
| 1. Labelled cards in the free test | The coach approves one more sentence in the policy. The command refuses to run until the policy on the branch holds it | `labelled_cards_refusal`. Policy 1.40, on this branch, holds it |
| 2. A card another copy labels | Not asked about. All its teams count in that role, unmarked. The label most teams gave wins. On a tie nobody is asked, and the card stays as it is today. Tied cards are counted in the report | `settled` |
| 3. The definitions | Approved by the coach on 2027-01-01. In an advantage "the plan fixes the problem" is solvency and "the problem exists now" is uniqueness, and the prompt says both | `prompts/landscape/card_role.md` |
| 4. The coach's draw | Before any answer, from each position's ten most-read, at most three a position on each page of 60 | `coach_draw` |
| 5. Two steps | All 120 are drawn at once. The second page opens only when the first score is between 78% and 93%. At least 45 of 60, or 90 of 120, are answered. Haiku first, Sonnet only if Haiku fails. An event under 75% right stays off | `verdict`, `events_on` |
| 6. The framework bar | On the 20 found by meaning: at most 2 called an impact. The 36 found by words are reported beside it | `RoleTest.score` |
| 7. Cards under a team's `AT:` | Left out | `settled` |
| 8. Sending "advantage" or "disadvantage" | Yes | The prompt's user message |
| 9. Caps | $4 a run, and $3 for both tests together | `ROLES_CAP_USD`, `ROLE_TEST_CAP_USD` |
| 10. One call | 20 cards of one position | `batches` |
| 11. `v1-e40-t57` carries the roles | Yes, in a PM batch | Not here |
| 12. The classifier | None. The policy prohibits training on the corpus | Left out |
| 13. By card | Yes, with its most-read tag. A row shows the tag asked about. Cards whose copies' tags share under half their words are counted | `unlike_tags` |
| 14. `answer` and `reply` | Told apart by side, in the PM's words. Both fill nothing and count as one choice. The user message says who runs the argument. The 41 answer cards leave the free test | The prompt, the page, `scored` |

Also ruled: the draw and the recording read a restored copy, and the recording refuses another week than the draw's.

## What was built

**The stage** runs inside `landscape report`. `--card-roles saved`, the default, shows saved answers and calls nothing.
`--card-roles live` asks an accepted model about the cards with no answer, for at most $4. Each event has its own switch.

**The mark.** "Sorted by AI" stands beside the role in the link chain, the impact rows, the Framework row and "What each
impact runs through". `impact_cards.csv` gets two columns, `sorted_by` and `internal_link_sorted_by`. All of this appears
only for an event that is on. An example is in [section 9](#9-how-sorted-by-ai-looks), and a whole one is in
[`tests/fixtures/landscape/sorted_cards`](../../tests/fixtures/landscape/sorted_cards/README.md).

**The test** is `landscape role-test draw`, `record` and `score`. It keeps its files, mode 0600, in
`<data dir>/landscape/card_role_test/`. The draw file holds digests and ids, never a tag. The coach's pages do hold tags.

### How the test decides

| First page, of the answered cards | What happens |
|---|---|
| Under 45 answered, under 78% right, or more than 2 framework tags called an impact | FAIL |
| 93% or more right | PASS |
| From 78% to under 93% | The second page opens. PASS at 90 of 120 answered and 85% right over both |

Then each event alone: under 75% right stays off. "Can't tell" from the coach and a role from the model counts as wrong.

### What the stage asks on Policy

Counted by the built code on this Mac's hspolicy26 week (through 2026-10-27, resting on the files of 2026-10-20), read-only.

| Policy | Cards |
|---|---|
| Asked about, 37 positions | 1,197, in 66 calls |
| **Of those, a copy's tag shares under half its words with the asked one** | **336 (28%)** |
| Labelled by some copy, so settled without asking | 615 |
| **Labelled, and tied between two roles** | **66**: no prompt, and printed as today |
| Beyond the 40 a position | 2,920 |
| Asked cards that name a school, code or tournament after the scrub | 0 |

A first Policy run is estimated at $0.46 on Haiku ($1.55 at most) and $1.37 on Sonnet ($4.64 at most, so the $4 cap could
stop it). LD's two counts can't be taken now, since the copy is deleted. The draw prints both for each caselist.

### What the draw takes

| Cards | Policy | LD |
|---|---|---|
| The coach's, over both pages | 60: 36 from advantages, 24 from DAs | 60: 36 and 24 |
| Labelled, for the free test | 257 | about 2 |
| Framework tags by meaning, by words | 20 of 20, 36 of 36 | none |

Policy's free test, by role: uniqueness, link and impact have 30 each in DAs, and so does internal link. In advantages it is
uniqueness 30, impact 30, link 29, solvency 29, internal link 13 and inherency 6. Three of the framework tags are on labelled
cards, so about 262 labelled cards are sent, under the policy's 300.

**LD's shares fit its counts.** Both pages need 36 advantage cards from 7 positions and 24 DA cards from 8. The top tens hold 70
and 58 cards. The three smallest DAs hold 3, 3 and 4. A position with too few gives its place to the next, and the draw
names it.

**A fault this check found.** The PM's list cuts a tag at 200 characters, so the first version missed 2 of the 20 and 2 of
the 36. A cut tag is now found by its beginning, with a test that failed first.

# The accepted proposal

Kept as it was ruled on, with LD's counts added and the superseded parts replaced.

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
and not asking (ruling 2).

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

The coach ran the block on 2027-01-01: hsld26 through 2026-12-29, parser `2026.11.03-docx-9`, the military AI topic,
taxonomy 1.0.0.

| LD | 7 advantages | 8 DAs | Both |
|---|---|---|---|
| Counted cards | 1,840 | 236 | 2,076 |
| With a role today | 73 (4%) | 7 (3%) | 80 (4%) |
| Framework cards | 9 | 8 | 17 |
| Under the team's own answer heading | 0 | 2 | 2 |
| No words left after the name scrub | 10 | 1 | 11 |
| **With no role** | **1,748 (95%)** | **218 (92%)** | **1,966 (95%)** |
| Distinct tags with a role | 16 | 5 | 21 |
| **Distinct tags without one** | **328** | **96** | **424** |
| Forty tags a position: tags asked | 204 (62%) | 96 (all) | 300 (71%) |
| Forty tags a position: cards covered | 1,490 (85%) | 218 (all) | 1,708 (87%) |
| Forty cards a position: cards asked, no copy labelled | 196 | 91 | 287 |
| Chain rows filled | 5 of 42 | 4 of 32 | **9 of 74 (12%)** |

* **By card:** 290 cards, 287 of them with no label on any copy, cover 1,797 (91%) of the copies with no role.
* **What is filled:** the impact in 5 of 7 advantages. In the DAs, the link in 1 of 8 and the impact in 3.
* **The free test's supply is two cards:** one advantage impact and one DA link.
* A tag has 81 characters on average and 287 at most. 283 of the 300 asked tags have no sub-heading.
* **Nothing new to ask a week later:** from 2026-12-22 to 2026-12-29 no question changed.

## 2. The prompt

`prompts/landscape/card_role.md`, version 1.0.0. One position a call, up to 20 cards.

The text is [`prompts/landscape/card_role.md`](../../prompts/landscape/card_role.md): the proposed one, with rulings 3 and 14
written in and one line more in the user message, such as "The negative runs this disadvantage."

**The roles sent** are `uniqueness, link, internal_link, impact, framework, answer, reply, unclear` for a DA, and the same with
`inherency, solvency` for an advantage.

**The schema,** `CardRoleAnswers`:

| Field | Allowed |
|---|---|
| `cards` | 1 to 20 items, one per id sent |
| `cards[].id` | `c1` to `c20` |
| `cards[].role` | one of the ten words above |
| `cards[].sure` | `sure`, `likely` or `guess` |

There is no free text in an answer. So the model can't return a name, a quotation or a reason, which is how a name got into
`v1-e32-t66`'s cassette.

**What code does with it:**

* An id missing, repeated or not sent, or a role the position's kind doesn't allow, is refused. The call gets one retry.
  If that fails too, those cards have no role.
* `answer`, `reply` and `unclear` fill nothing. So does any role marked `guess`.
* `framework` may fill `v1-e32-t75`'s Framework row, with the mark.

**A made-up request,** on an invented topic:

```text
The argument: Harbor safety (advantage). The affirmative runs this advantage.
What it says: Old port wiring starts fires that close harbors.
The roles you may use: uniqueness, link, internal_link, impact, inherency, solvency, framework, answer, reply, unclear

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

## 3. What is sent, against the policy

| Field | Where it comes from | In the policy's paragraph? |
|---|---|---|
| Position's name | The committed taxonomy | Yes |
| Position's description | The committed taxonomy | Yes |
| Advantage or disadvantage, and the roles allowed | The committed taxonomy | Not named. It is our own word, not a team's (ruling 8) |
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
* A debater can paste **an author, a cite or a line of evidence** into a tag. Two guards are built: the pattern "Name 24"
  is taken out, and a tag over 60 words is never asked about or sent as a neighbour.

**The conditions named in the policy:** 1 (only through the ModelRouter, to Amazon Bedrock), 2 (zero retention, no
logging), 4 (no identifiers), 6 (made-up cassettes only in the repository) and 7 (saved answers) are met as
`v1-e32-t70` meets them.

## 4. The free test

**Policy 1.40 allows it:** at most 300 cards that teams did label, with the label's words taken out.

**How the cards are drawn.** A fixed seed, committed before anything is recorded. Distinct tags with exactly one role,
spread over the positions as evenly as the supply allows.

The numbers drawn are [above](#what-the-draw-takes). Answer cards are not drawn (ruling 14). Advantages can't be balanced:
13 internal links and 6 inherency cards are all there are.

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

**Time:** about 20 to 30 minutes a page, at 20 to 30 seconds a card (estimated). One sitting serves both models.

### Can 60 cards tell a good model from a poor one?

Only partly. The chance of reaching 85%, by how often the model is truly right (computed):

| Truly right | 75% | 80% | 85% | 90% | 95% |
|---|---|---|---|---|---|
| Answers 45 | 4% | 18% | 48% | 84% | 99% |
| Answers all 60 | 5% | 21% | 59% | 93% | 100% |
| **60 cards, then 60 more if the first score is close** (52 answered each time) | 1% | 9% | 50% | 95% | 100% |

* **A 75% model is caught.** An 80% one passes about one time in five.
* **Two tries make that worse.** If the two models' errors were independent, an 80% one gets through one page about one time in
  three, and the two-step reading about one time in six.
* A score of 85% on 60 cards means the truth is somewhere from 74% to 92%.
* **The framework bar can't fail by itself.** Of the 370 tags Policy's 30 would be drawn from, 11 speak of ethics or weighing. So
  I expect about one in Policy's 30, and with two or fewer "at most 2 called impacts" is always met.

**I recommend the two-step reading.** Of the cards answered in the first 60: under 78% right fails, 93% or more passes, and
anything between is settled by 60 more, at 85% of all. That costs the coach a second half hour only when it is close. Framework is
judged on the extra check in section 4.

## 6. No classifier

Ruled out (question 12): the policy prohibits training models on the corpus.

## 7. What it costs

**Every figure is the proposal's estimate;** the built code's own are [above](#what-the-stage-asks-on-policy). Characters are counted from Policy's real tags. Tokens use `v1-e32-t70`'s rate: 0.30 a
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
and $7.20 on Sonnet. So a $12 cap could never stop a run. I recommend $4 (ruling 9).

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

The 13 questions are ruled on, [above](#the-pms-rulings-2027-01-01). None is open.

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `an-unlabelled-card-gets-its-role-from-a` | Built; its check passes | Open until both tests are recorded |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal, ruled on, with each model's measured cost | NOT RUN | The counts of both events, the prompt and both draws are here and ruled on. The **measured** cost comes with the recording. Until then it is estimated |
| ac2: what is never sent, refused or unmarked | PASS | `test_landscape_card_roles.py`: a labelled card, a tied one and a framework card reach no prompt; nine kinds of bad answer are refused; `answer`, `reply`, `unclear` and a guess fill nothing; the hand-written golden holds every mark |
| ac3: planted names | PASS, with a gap to accept | A planted school, team code and tournament reach no prompt. One the scrub missed stops the stage before its first call, and one in a cassette stops it before the next. **A debater's own name is caught only when a team code holds it:** no list of debaters exists |
| ac4: no call for unchanged cards, and the cap | PASS | `test_an_answer_stands_until_something_it_was_given_for_changes`, `test_at_the_cap_the_report_is_made_with_the_answers_it_has` |
| ac5: both tests recorded | NOT RUN | The operator and the coach, with the blocks below |
| ac6: a report by hand on dev | NOT RUN | The operator, if a model passes |
| Node: `uv run pytest packages/debate_core/tests -k "landscape and (role or chain or scan)"` | PASS | 500 passed in 15 s |

## Files changed

| Area | Files |
|---|---|
| The stage | `domain/landscape_card_roles.py`, `arguments/landscape/card_role_inputs.py`, `application/landscape_role_stage.py`, `application/ports/card_role_store.py`, `integrations/landscape/card_role_store.py`, `card_role_rules.py` and `saved_answers.py` (the file writing of `v1-e32-t70`'s store, now shared), `prompts/landscape/card_role.md`, `config/landscape/card_roles.yaml` |
| The report | `application/landscape_report.py`, `application/landscape_run.py`, `domain/landscape_report.py`, `arguments/landscape/render.py`, `report_arguments.py` |
| The test | `arguments/landscape/role_test_draw.py` and `role_test_page.py`, `application/landscape_role_trial.py` |
| The command line | `commands/landscape.py`, `commands/landscape_role_trial.py`, `options/model_use.py`, `command_registry.py`, `container.py` |
| Documents and lists | The removal, purge and prompt-promotion runbooks, the taxonomy guide, `config/promoted.yaml`, `prompts.lock.json` |

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 46 cases, in 3 files | 0 | 7, in one process |

Eight older tests had their lists extended: the integration imports, the container's factories, the bucket-mode commands, the
config directory, the promoted list (one test renamed), the scan's fixed lines and the saved-answer blocks of the two runbooks.

**The order, as it happened.** The PM asked for section 10's tests first. **I wrote the stage's code before them.** The report
the tests compare against was written by hand before the stage ran on it. I then checked that the tests can fail:

| Check | Result |
|---|---|
| The stage's 27 cases, against a stage that does nothing and refuses nothing | 23 failed, 4 passed |
| Draw, score and command cases, against the same kind of skeleton | 16 failed, 2 passed |
| One rule broken at a time: 20 in the stage, 12 in the draw, score and command | All 32 caught |
| The cut framework tag | Failed, then fixed |

| Other check | Result |
|---|---|
| `scripts/hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **Stopped at 600 s, on its last line of dots, with one failure:** the scan's list lacked the new CSV header. Fixed. I was running other checks at the same time, which slowed it |
| Of its 530 files, the 83 about landscape, roles, prompts, removals and purges, after the fix | 2,410 passed |
| `bucket_mode/test_bucket_mode_lock.py`, by name | 53 passed |
| ruff check and format, pyright on the whole project, lint-imports, `check_thin_handlers.py` | Clean |
| `validate_specs.py`, `lock_prompts.py --check`, `check_links.py`, `docs_index.py --check-descriptions`, `check_command_blocks.py --base origin/dev` | OK |
| The coach's page, made-up cards, in Chrome | Opens and shows the first card |

**Left to the pull request's CI:** `tests/smoke`, the other `bucket_mode` files, the 137 slow tests the change reaches (mostly
browser tests), and the last tests the stop cut off.

## Deviations from the spec

* **Tests after code** for the stage, as said above.
* **"At least 45 of 60" and "85% right"** are read in the two steps of ruling 5. The spec's words wait for the PM's batch.

## Decisions and assumptions

- **No standing answer, no change.** When an event is on but nothing is saved for it, its report is today's. So the weekly
  cloud run's report loses the sorted roles until `v1-e40-t57` carries them.
- **The marks' edges:** exactly 93.0% passes at once, and exactly 78.0% opens the second page.
- **The framework bar fails a model at once,** and counts an impact the model was only guessing at.
- **Page 1 needs 45 answers by itself,** even when page 2 would bring the two together over 90.
- **The recording asks about all 120 coach's cards at once,** so a second page needs no second recording.
- **The free test avoids the coach's tags,** since those are drawn first. A label word in a neighbour's tag stays, as accepted.
- **A framework card by its words, or one under an `AT:` heading, keeps what its own team's file says** even when another copy
  is labelled.
- **The position summaries read the report without sorted roles,** since they would lose the mark.

## Operator follow-ups

**For the PM to read first. None has been run.** I rehearsed them in zsh with stand-ins for every program: each refused
Wednesday, a set `DEBATE_` variable and a missing copy, and a name in a failed step's output was not printed.

| Step | Time, estimated | Disk | Cost |
|---|---|---|---|
| 1. Restore and parse the copies | 15 to 45 min | About 9 GB. It stops under 15 GB free; this Mac has 30 | None |
| 2. Draw | 5 to 25 min, the first time it reads the quoted texts | Under 1 MB for the test, plus the report's text caches | None |
| 3. Record Haiku | 5 to 15 min, for about 55 calls | A few MB | About $0.25, and $3 at most |
| 4 and 5. Sort, then score | 20 to 30 min, then seconds | None | None |
| 6. Second page, if it opens | 20 to 30 min | None | None |
| 7. Record Sonnet, only if Haiku fails | 5 to 15 min | A few MB | About $0.70, inside the same $3 |
| 8. Delete the copies | 1 min | Gives back the 9 GB | None |

**Keep the copy until the score says PASS, or until Sonnet is recorded.** The recording refuses a newer week. Start after the
week's Wednesday run has finished, so there are days to spare. If this branch is merged and its worktree gone, change `WORKTREE` to a checkout of
`dev`.

**First, in a new window.** Every block after it needs these lines. In another window, paste them again.

**Operator command** (expected runtime a second)
Where: your Mac, in a new terminal window
```bash
WORKTREE="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t76-an-unlabelled-card-gets-its-role-from-a-model"
COPY="$HOME/.debate-research/landscape-copy-card-roles"
TAGS="$HOME/Documents/debate/pm-inbox/v1-e32-t75/tags-for-the-pm.md"
ROLES="$HOME/.debate-research/dev/landscape/card_role_test"
roles_guard() {
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday in Chicago, the cloud run's day"; return 1; fi
  if env | grep '^DEBATE_' > /dev/null; then echo "STOP: a DEBATE_ variable is set in this shell; open a new window"; return 1; fi
  if pgrep -f 'debate-research( --json)? caselist pull' > /dev/null; then echo "STOP: a caselist pull is running on this Mac"; return 1; fi
  cd "$WORKTREE" || return 1
}
roles_quiet() {
  if SAID=$("$@" 2>&1); then SAID=; echo "done: a step"; return 0; fi
  echo "STOP: a step failed. Send the PM this code only: $(printf '%s' "$SAID" | grep -oE '"code": "[A-Z_]+"' | head -1)"
  SAID=
  return 1
}
roles_guard && echo "ready"
```
Success is `ready`. A `STOP:` line says why not.

**1. Restore the copies and parse them.**

**Operator command** (expected runtime 15 to 45 min)
Where: your Mac, in the same window
```bash
if roles_guard; then
  if [ -e "$COPY" ]; then
    echo "STOP: ${COPY} exists already; delete it with the last block first"
  elif [ "$(df -g "$HOME" | awk 'NR == 2 { print $4 }')" -lt 15 ]; then
    echo "STOP: under 15 GB free on this Mac"
  elif aws sso login --profile debate-dev-evidence \
    && roles_quiet caffeinate -i env DEBATE_ENV=dev uv run debate-research --json caselist restore-run-state --into "$COPY" --caselist hspolicy26 --caselist hsld26 --with-sources \
    && roles_quiet caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist hspolicy26 \
    && roles_quiet caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist hsld26; then
    du -sh "$COPY"
  fi
fi
```
Success is three `done: a step` lines and the copy's size.

**2. Draw the cards.** It calls no model, and can be made only once.

**Operator command** (expected runtime 5 to 25 min)
Where: your Mac, in the same window
```bash
if roles_guard; then
  if [ ! -d "$COPY" ]; then
    echo "STOP: no copy at ${COPY}; restore it first"
  elif [ ! -f "$TAGS" ]; then
    echo "STOP: the PM's list of framework tags is not at ${TAGS}"
  else
    caffeinate -i env DEBATE_ENV=dev uv run debate-research landscape role-test draw --caselist hspolicy26 --caselist hsld26 --framework-tags "$TAGS" --restored-copy "$COPY"
  fi
fi
```
Success is a list of counts that ends with the page's path. **Send the PM the lines and wait.** They hold counts and position ids only.
The PM checks for 120 coach's cards, 20 framework tags by meaning, at most 300 labelled cards, and LD's counts of unlike tags
and ties.

**3. Record Haiku,** only after the PM has read those lines.

**Operator command** (expected runtime 5 to 15 min; costs about $0.25, and $3 at most)
Where: your Mac, in the same window
```bash
if roles_guard; then
  if [ ! -d "$COPY" ]; then
    echo "STOP: no copy at ${COPY}; the cards can only be asked about from the copy they were drawn from"
  elif aws sso login --profile debate-dev-bedrock; then
    caffeinate -i env DEBATE_ENV=dev uv run debate-research landscape role-test record --model haiku --max-cost 3.00 --restored-copy "$COPY"
  fi
fi
```
Success is `haiku: N of N drawn cards have a saved answer.` On a `STOP:` line, send it to the PM before running this again. Run
again, it goes on from the saved answers and under the same $3.

**4. Open the coach's page.** Sort the 60 cards, then press **Save picks**.

**Operator command** (expected runtime a second)
Where: your Mac, in the same window
```bash
roles_guard && open "$ROLES/page-1.html"
```

**5. Score the picks.**

**Operator command** (expected runtime a few seconds)
Where: your Mac, in the same window
```bash
roles_guard && env DEBATE_ENV=dev uv run debate-research landscape role-test score --model haiku --picks "$HOME/Downloads/card-role-picks-page-1.csv"
```
It prints counts, then `PASS`, `FAIL` or `NOT SETTLED`. Send the PM the lines.

**6. Only if it said `NOT SETTLED`:** open the second page, sort it, and press **Save picks**.

**Operator command** (expected runtime a second)
Where: your Mac, in the same window
```bash
roles_guard && open "$ROLES/page-2.html"
```
Then score both:

**Operator command** (expected runtime a few seconds)
Where: your Mac, in the same window
```bash
roles_guard && env DEBATE_ENV=dev uv run debate-research landscape role-test score --model haiku --picks "$HOME/Downloads/card-role-picks-page-1.csv" --picks "$HOME/Downloads/card-role-picks-page-2.csv"
```

**7. Only if Haiku failed, and the PM says so:** record Sonnet. The coach's picks are used again, so nothing is sorted twice.

**Operator command** (expected runtime 5 to 15 min; costs about $0.70, inside the same $3)
Where: your Mac, in the same window
```bash
if roles_guard; then
  if [ ! -d "$COPY" ]; then
    echo "STOP: no copy at ${COPY}; the cards can only be asked about from the copy they were drawn from"
  elif aws sso login --profile debate-dev-bedrock; then
    caffeinate -i env DEBATE_ENV=dev uv run debate-research landscape role-test record --model sonnet --max-cost 3.00 --restored-copy "$COPY"
  fi
fi
```
Then score it with step 5's block, with `sonnet` in place of `haiku`.

**8. Delete the copies.**

**Operator command** (expected runtime about a minute)
Where: your Mac, in the same window
```bash
if roles_guard; then
  case "$COPY" in "$HOME/.debate-research/landscape-copy-"*) rm -rf "$COPY" && echo "removed ${COPY}" ;; *) echo "STOP: ${COPY} is not a landscape copy" ;; esac
  find -H "$HOME" /tmp \( -path "$HOME/Library" -o -path "$HOME/.Trash" \) -prune -o -type f -name debate-research-restored-copy.json -print 2>/dev/null | sed 's|/debate-research-restored-copy.json$||' | grep -vxF -e "$HOME/.debate-research/dev" -e "$HOME/.debate-research/prod" | awk '{ print } END { print "restored copies: " NR }'
fi
```
Success is `removed …`, then `restored copies: 0`. A folder listed above the count is another copy left behind: see the
landscape runbook's [step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy).

**If a model passes,** the PM turns on the events the score names, in `config/landscape/card_roles.yaml`. ac6's report by hand on
dev comes after that. **The site has to be built from this branch's code before that report is published:** an older build
doesn't know "No card found:" or the marked Framework row, and would read them wrongly.

## Follow-up work

- `v1-e40-t57`: the saved roles in the weekly run, in a PM batch (ruling 11).
- The spec's words on the two-step reading, in the same batch.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2027-01-01

**Notes:** Accepted, partial, at 9d3ba5e with one commit by the PM on top that adds two tests and changes no code. What was asked for in the fourteen rulings is built, and both events are off. ac1's measured cost, ac5 and ac6 wait for the recording, the coach's picks and a report by hand, so the Goal stays `InProgress`.

- **With both events off, every report is as it was.** The stage returns before it reads anything, and a test compares every file byte for byte. The summaries of positions read the report without sorted roles, as decided.
- **ac3's gap is accepted for the merge.** A debater's own name typed in a tag is sent unless a team code holds it, because no list of debaters exists. `v1-e32-t70` has the same gap. But condition 4 of the data-use policy says that debater names are never part of a prompt, so the policy has to say this plainly. The PM drafts one sentence for the coach, and **neither this recording nor v1-e32-t70's runs before the coach approves it.** Schools, team codes and tournaments are taken out, and one that is missed stops the stage.
- **Tests.** Joined with dev 0fc915b4, 2,456 tests in and around what changed pass. The PM took out 24 rules one at a time, and a test failed for 17. Two of the other seven guard what the policy promises: the limit of 300 labelled cards, and counting a labelled framework card toward it. The PM's commit tests both, and that the coach's cards stay out of the free test.
- **Four are left without a test of their own,** and the code is right in each. The recording's second look for names repeats the draw's. An unfinished recording can't be scored without the check either, since a card has no answer. At most three cards a position, and the summaries reading the unsorted report, go to the PM's batch.
- **The operator's blocks are right, with two changes.** They run from the `dev-deploy` worktree, since this one goes after the merge, and on the same restored copy as v1-e32-t70's test, which saves about 9 GB and the second restore. The PM's own file has them in order. The draw's lines come to the PM before the recording.
- **The three choices hold:** a framework fault fails a model at once, page 1 needs 45 answers by itself, and all 120 cards are asked about at once.
- **Before a report with sorted roles is published, the site must run this code.** An older one reads the new lines wrongly.
- The affected set hit its time limit near the end. Pull request CI covers the rest and must be green before the merge.
