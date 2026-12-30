# Session report: v1-e32-t70-a-written-summary-of-each-position

| | |
|---|---|
| Task | `v1-e32-t70-a-written-summary-of-each-position` — A model writes a short summary of what teams argue on each position, and the coach judges it before any debater sees one |
| Spec | [`plan_specs/v1/e32-argument-landscape/t70-a-written-summary-of-each-position.yaml`](../../plan_specs/v1/e32-argument-landscape/t70-a-written-summary-of-each-position.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t70-a-written-summary-of-each-position` |
| Session status | PARTIAL: a proposal, waiting for the PM's ruling |

## Summary

This session wrote a proposal and no code, and made no model call. It recommends going ahead, with
summaries for 27 LD and 69 Policy positions on today's reports, on Sonnet 4.6 only, tested on 20
positions rather than 40. The first full set costs about $0.32 for LD and $0.84 for Policy, and a
normal Policy week about $0.13 (all three estimated).

Four things to look at first:

- **Policy affs get no summary.** 21 of 24 hold no tag, because their rounds are placed by plan
  text, and the reports quote no plan text in either event (question 2).
- **Summaries would print only on a position's own page.** Removals and the yearly purge already
  delete the file behind that page. It is also the page that lists the teams, so the data-use
  policy needs a sentence from the PM (question 3).
- **The spec says a scan hit blocks the stage.** I recommend that a hit in a summary drops that one
  summary instead (question 5).
- **The checks can't tell a true sentence from a false one.** A reversed claim built from the right
  words passes every check. The coach's reading is the only guard against that.

The Goal stays `InProgress`. The twelve questions for the PM are [below](#questions-for-the-pm).

## Proposal

**How to read the figures.** *Counted* means a script read it from the saved reports on this Mac.
*Estimated* means a conversion or an assumption stands behind it, and the text says which. The newest
reports are LD (`hsld26`, military AI) of 2026-12-22 and Policy (`hspolicy26`) of 2026-12-15. Both
were made before `v1-e32-t69`, so the descriptions are taken from this branch's taxonomy.

A report keeps the five most-read cards of each position, so "tags" below means at most five.

### 1. What is held

The spec's minimum is two teams and three different tags. The last column is the rule I recommend,
explained under the tables. All figures are counted.

**LD, military AI: 43 positions read, of 51 in the taxonomy**

| Kind | Read | Description | Any tag | 3+ tags | Link or impact chain | Quoted text | Under the spec's minimum | Gets a summary under the recommended rule |
|---|---|---|---|---|---|---|---|---|
| Aff | 12 | 12 | 11 | 11 | 0 | 0 | 2 | 9 |
| Advantage | 7 | 7 | 7 | 7 | 5 | 0 | 1 | 6 |
| Disadvantage | 8 | 8 | 8 | 8 | 4 | 0 | 2 | 5 |
| Counterplan | 5 | 5 | 5 | 4 | 0 | 0 | 3 | 1 |
| Kritik | 2 | 2 | 2 | 2 | 0 | 2 | 0 | 1 |
| Topicality | 3 | 3 | 3 | 3 | 0 | 0 | 0 | 2 |
| Criterion | 5 | 5 | 5 | 5 | 0 | 0 | 1 | 3 |
| Theory | 1 | 1 | 1 | 1 | 0 | 0 | 0 | 0 |
| **Total** | **43** | **43** | **42** | **41** | **9** | **2** | **9** | **27** |

Of the 9 under the minimum, 7 have one team only, 1 has too few tags only, and 1 has both.

**Policy: 103 positions read, of 106 in the taxonomy**

| Kind | Read | Description | Any tag | 3+ tags | Link or impact chain | Quoted text | Under the spec's minimum | Gets a summary under the recommended rule |
|---|---|---|---|---|---|---|---|---|
| Aff | 24 | 24 | 3 | 1 | 0 | 0 | 23 | 0 |
| Advantage | 17 | 17 | 17 | 17 | 16 | 0 | 0 | 17 |
| Disadvantage | 20 | 20 | 20 | 20 | 20 | 0 | 0 | 20 |
| Counterplan | 15 | 15 | 15 | 15 | 0 | 13 | 0 | 14 |
| Kritik | 12 | 12 | 12 | 11 | 0 | 7 | 2 | 8 |
| Topicality | 8 | 8 | 8 | 8 | 0 | 0 | 0 | 7 |
| Theory | 7 | 7 | 7 | 6 | 0 | 0 | 1 | 3 |
| **Total** | **103** | **103** | **82** | **78** | **36** | **20** | **26** | **69** |

Of the 26 under the minimum, 1 has one team only, 20 have too few tags only, and 5 have both. Eight
disadvantages also have scenario names and internal links, and six counterplans have planks. The
quoted texts are 32 counterplan texts, 16 alternatives and 1 role of the ballot.

On the earlier LD topic's last report (2026-12-01), all 16 positions read clear the spec's minimum.
None has a chain or a quoted text.

**Why I recommend a stricter minimum.** Three rules are added to the spec's two:

- **At least one tag is read by two or more teams.** Two teams in a position doesn't mean its tags
  come from two teams. This drops 7 positions in LD and 5 in Policy whose tags each come from a
  single team. Without the rule, a summary would describe one team's file as what "teams" argue.
- **No catch-all positions.** `generic-k` and `generic-theory` hold unrelated arguments, so no one or
  two sentences can be true of them. This drops 2 in Policy.
- **No Policy affs.** One of 24 clears the minimum, `single-payer-aff`. It has 463 teams, and its
  most-read tag is read by 17 of them, so its tags don't show what the aff is.

**Are tags alone enough for LD's counterplans and kritiks?** Yes where two teams share at least one
tag, and otherwise no. I read the tags of the seven LD counterplans and kritiks with two or more teams.

| Position | Topic | Enough? | Why |
|---|---|---|---|
| `regulations-cp` | military AI | Yes | The tags say what it does and why it's better |
| `ukraine-pic` | military AI | Thin | Three of five tags are about what the resolution's words mean, and no tag is shared; the recommended rule drops it |
| `ld-cap-k` | military AI | Yes | The tags cover the link, the harm and the alternative |
| `ld-security-k` | military AI | Content yes, spread no | Every tag comes from a single team; the recommended rule drops it |
| `plants-pic` | de-extinction | Yes | The tags say what is left out and why |
| `ecofascism-k` | de-extinction | Partly | The harm is clear, the alternative isn't |
| `psychoanalysis-k` | de-extinction | Only as jargon | A summary would repeat terms a new debater doesn't know |

What LD lacks is the counterplan's own text. Teams labelled 18 counterplan texts in 17 files, and
none could be placed on a position. The spec's line that LD has no quoted texts is out of date: both
LD kritiks now have quoted alternatives, five in all.

### 2. The prompt

It would be `prompts/landscape/position_summary.md`, version 1.0.0, one position per call.

System message:

```text
You write one or two plain sentences for a high school debate team, saying what other teams argue when they read one position.

A position is one argument a topic's teams run: a plan, an advantage, a disadvantage, a counterplan, a kritik, a topicality or theory argument, or an ethical standard. The reader is a debater who has never seen this position and has a round against it tomorrow.

You get the position's kind, its name, and a numbered list of inputs. Each input has an id and says what it is:
- description: the coach's one line about the position. It is already printed above your sentences, so don't repeat it.
- tag: a claim a debater wrote above a piece of evidence, the most-read first.
- uniqueness, link, internal link, impact, inherency, solvency: a tag, with the part it plays in the argument.
- scenario: the name teams give one version of the impact.
- counterplan text, plank, alternative, role of the ballot: what a team asks the judge to vote for, in the team's words.

Except for the description, the inputs are lowercase and have no punctuation, so a number may have lost its decimal point or its unit. Some words were taken out, so an input may have a gap. Don't guess what was there.

Write:
1. What teams claim: the position's main point, more exact than the description.
2. Why they say it matters: the harm or the good they say follows.
If the inputs hold clearly different versions, say so, as in "Some versions say ...". One sentence is enough when the inputs support only one.

Rules:
- Say only what the inputs say. Don't add a fact, a cause, an example or background you know from elsewhere, even when it is true.
- Report the argument, never judge it. Write "Teams say" or "The argument is that" where a claim could be read as a fact.
- Keep the direction of each claim. If an input says a thing prevents war, never write that it causes war.
- Use your own words. Never repeat eight words in a row from an input.
- Name no person, school, team, tournament, author or publication. Don't say how many teams read anything, or which version is more common: "Teams say" is fine, "most teams" and "many teams" are not.
- Leave numbers out unless the argument makes no sense without one, and then use it exactly as an input has it.
- Use words a ninth grader knows. Explain a debate term in a few words, or don't use it.
- Start each sentence with Teams, They, The, This, It, Some, One, Other, If, When or Because.
- At most 30 words in a sentence. No list, no heading, no quotation marks.

With each sentence, give the ids of the inputs that say it. Every claim in the sentence must be in at least one of them. Give the fewest ids that cover it, and never an id that isn't in the list. The description's id may be given beside others, never alone.

If the inputs don't agree on one argument, or say too little to write a true sentence, return no sentences. That is a good answer, and better than a guess.

Answer by calling the tool once.
```

User message:

```text
The position's kind: {{ kind }}
Its name: {{ label }}

Its inputs, as a JSON list:

{{ inputs }}
```

The inputs, in this order: the description; the chain tags with their roles; the scenario names; up
to five most-read tags not already listed; up to three quoted texts of each kind; up to six planks.
Nothing says how many teams read an input, so the model can't repeat a count.

**Made-up inputs**, on an invented topic about city bike lanes:

```json
[
  {"id": "i1", "is": "description", "text": "Says new bike lanes hurt small shops downtown."},
  {"id": "i2", "is": "impact", "text": "empty storefronts wipe out jobs and drain the city budget"},
  {"id": "i3", "is": "link", "text": "bike lanes remove the curbside parking small shops rely on"},
  {"id": "i4", "is": "tag", "text": "downtown customers drive and will not come if they cannot park"},
  {"id": "i5", "is": "tag", "text": "lost sales tax means cuts to bus service"},
  {"id": "i6", "is": "internal link", "text": "thin margins mean a brief drop in sales closes a small shop"}
]
```

**A made-up answer:**

```json
{
  "sentences": [
    {
      "text": "Teams say new bike lanes take away the parking that customers of small downtown shops depend on, so those shops lose sales and close.",
      "supports": ["i3", "i4", "i6"]
    },
    {
      "text": "They say this matters because empty storefronts cost the city jobs and the tax money it needs for buses.",
      "supports": ["i2", "i5"]
    }
  ]
}
```

### 3. The checks in code

All examples use the made-up position above. A refused answer gets one retry, and then the position
has no summary. A school, team code or tournament gets no retry, because the retry message would
have to repeat the name.

| Check | An answer it refuses | A good answer it might refuse |
|---|---|---|
| Every id is in the list, none twice, and the description is never the only support | A sentence citing `i9`, or citing only `i1` | A true sentence that only the description supports |
| At most two sentences, 30 words each, 420 characters in all | A 34-word sentence | A clear sentence one word over |
| Every number, in digits or words, is in the cited inputs | "Sales fall 40 percent" when no cited input has 40 | "Half" where the input says 50 percent |
| A capitalised word past the first is in the taxonomy's text, or in two different inputs | "Teams cite Alvarez" when one tag has that name | A real agency's name that only one tag has |
| The first word is on the prompt's short list | "Alvarez says bike lanes close shops." | "Parking is what small shops live on." |
| No run of eight words copied from an input, and no whole tag of five or more words | "Teams say lost sales tax means cuts to bus service." | A plain claim that has only one short wording |
| No counting of teams ("most teams", "several schools") | "Most teams say shops close." | "Many teams of workers lose jobs." |
| No school, team code or tournament, by the bundle scan's own terms | A sentence naming a made-up "Northfield High" | A topic word that is also a school's name |

**Why eight words and not the repository's twelve.** Many tags are shorter than twelve words, so a
twelve-word limit would let them be copied whole. Among the inputs of positions that would get a
summary, 59 of 139 in LD and 296 of 512 in Policy are under twelve words (counted).

**How often would good sentences be refused?** I ran the word checks over the coach's own 96
descriptions of these positions, as a stand-in for good summaries (counted):

- A capitalised word was in no tag for 5 of 27 in LD and 7 of 69 in Policy. That is why the rule also
  allows words from the taxonomy's own text.
- The first word was in no input for 11 of 27 and 11 of 69. That is why the prompt gives a short list
  of first words.
- None shared a run of even six words with a tag.

Descriptions aren't summaries, so the recording will give the real rate.

**What the checks can't catch:**

- A reversed claim: "bike lanes bring shops customers", citing `i4`.
- Two true inputs joined into a cause that neither states.
- A tag that was filed under the wrong position, summarised accurately.
- One version of the argument presented as the only one.
- A person's name in lower case, or one that is in two inputs. No list of debaters' names exists.
- A number whose unit or decimal point was lost before the model saw it.

### 4. Where a name could still get in

| Step | How a school's or student's name could get in | What stops it | What is left |
|---|---|---|---|
| 1. A tag is chosen | A debater typed a school or team code in a tag | The report already withholds such tags (`v1-e32-t28`) | Names the caselist doesn't have |
| 2. The tag is scrubbed | Any other word from the caselist's names | The scrub takes caselist words out | Nicknames, abbreviations, misspellings, debaters, coaches, judges and camps |
| 3. A quoted text is chosen | A team named itself in an alternative | Withheld if it names a school, then scrubbed | As step 2 |
| 4. A scenario name is sent | As step 2 | Scrubbed | As step 2 |
| 5. The prompts are ready | Anything the scrub missed | The name scan runs over every prompt before the first call; a hit stops the calls | As step 2 |
| 6. The model answers | It adds a name no input had, which happened once in `v1-e32-t66` | The capitalised-word and first-word checks, then the name scan | A lower-case name, or one in two inputs |
| 7. A retry is sent | The first answer goes back to the model | No retry on a name hit | None known |
| 8. The cassette is saved | It keeps inputs and refused answers | The cassette scan, extended to the new prompt's variables | As step 2 |
| 9. The summary is saved and reused | A team that joins later makes an old word a name | Saved summaries are scanned again on every run | As step 2 |
| 10. The page is published, and copied to prod | Anything saved | The bundle scan reads the summary line for every kind of name, and the prod copy scans again | As step 2 |
| 11. Logs | An error message with the text | Logs hold counts and position ids only | None known |

The gap that stays open is a **debater's name in lower case, or in two inputs**. The coach's sample
page asks about it.

The scrub also takes out topic words that happen to be a school's or tournament's name. `v1-e32-t28`
counted 105 of 364 Policy tags holding a caselist word. I haven't counted what is lost from these
inputs, because a session may not screen tags against the caselist. The operator's dry run should
print that count before anything is recorded.

### 5. Reuse

I compared the five Policy reports in order. LD has one report per topic on this Mac, so its weekly
change **couldn't be measured**.

| From one report to the next | What else changed | Positions whose inputs changed, of those over the spec's minimum in both (counted) |
|---|---|---|
| Oct 20 to Oct 27 | Parser | 35 of 68 |
| Oct 27 to Nov 3 | Parser and taxonomy | 46 of 68 |
| **Nov 3 to Nov 10** | **Small taxonomy change only** | **23 of 73** |
| Nov 10 to Dec 15 | Five weeks | 65 of 73 |

Nov 3 to Nov 10 is the nearest to a normal week. In it, another 15 positions changed only in order or
team counts, which the model never sees.

How many summaries each rule would write, over the positions the recommended minimum allows:

| Rule | Oct 20 (first) | Oct 27 | Nov 3 | Nov 10 | Dec 15 | Basis |
|---|---|---|---|---|---|---|
| Write again on any change of inputs (the spec) | 55 | 31 | 46 | 23 | 65 | Counted |
| Keep while half of today's inputs are ones it was written from | 55 | 3 | 11 | 2 | 27 | Counted |
| **Keep while every input it cites is still held, and the half rule holds** | **55** | **20** | **24** | **11** | **50** | Estimated: assumes it cites its first four inputs |

**I recommend the third rule.** A saved summary is kept while all of these hold:

- its description, prompt version and model are unchanged;
- every input it cites is still an input of the position;
- at least half of today's inputs are ones it was written from;
- the position still clears the minimum.

Order, rank and team counts never cause a rewrite. The second rule is cheaper but would leave a
sentence standing after its support is gone, which matters for removals. A run with the model stage
off still prints saved summaries that pass these tests, and calls nothing.

### 6. Where summaries are kept, and how they are deleted

| Copy | Where | How long | A removal | The yearly purge |
|---|---|---|---|---|
| Printed | `schools.md` in the bundle, on the position's own page; **not** in `report.md` | As that file is kept today | Already deletes `schools.md` from every bundle of the caselist, on the Mac, dev and prod | Already deletes it for the season leaving the window |
| Saved | `<data dir>/landscape/position_summaries/<caselist>.jsonl` on the operator's Mac | The same clock as its sources | New runbook block: delete the caselist's file | One line added to Step 4's caches |
| Cassettes | `<data dir>/landscape/model-cassettes/` | As today's cassettes | Today's block, once the cassette command knows the new prompt | The same |

Today a recording on a second route goes to a directory of its own, which the removal and purge blocks
don't read until `v1-e32-t47`. With one model the build can keep the summaries' cassettes in the main
directory. With two, `v1-e32-t47` should come first.

**When the inputs are gone.** The saved file keeps digests of the inputs, the sentences, the cited
digests, the prompt version, the model and the date. It keeps no input text, so nobody could search it
for a removed school's words. That is why a removal deletes the caselist's whole file. The next report
writes the summaries again for at most about $0.84 in Policy or $0.32 in LD (estimated).

**Earlier topics' last reports.** Their summaries are in their own `schools.md`, so the same two
deletions reach them with no new code or access. The page then shows no summary, and nothing writes
one again.

**Why not `report.md`.** It is kept indefinitely and a removal never touches it, so a summary there
would outlive its sources. The price is that a debater sees a summary only after opening a position.

**What the policy needs from the PM.** The per-school view shows "Never more" than the school, team
code and rounds, and no card text beside them. A summary isn't card text, but it would be on the same
page. Suggested sentences:

> Per-school views: "Above the table, the position's description and its labelled summary may stand."
>
> Retention: "Saved position summaries: same clock as their sources, never for backfiles. Deleted
> whole for a caselist on a removal, and when their season leaves the two-season window."

`v1-e40-t57` will move the saved file into the weekly run's bucket state. The removal credential can't
delete there today, so that task needs the access.

### 7. The page

The line goes under the fixed line, as its own paragraph:

```text
**Written by AI from what teams disclosed. Check the files.** Teams say new bike lanes take away ...
```

I rendered the newest saved files in memory with filler of 420 characters, the longest the checks
allow. Sizes are counted from that filler.

| Page | Today | With a summary | Limit |
|---|---|---|---|
| Heaviest Policy position page | 114,506 bytes | 114,758 bytes | 115,200 |
| Heaviest LD position page | 36,919 bytes | 37,422 bytes | 115,200 |
| Heaviest page of the earlier LD topic | 38,440 bytes | 38,943 bytes | 115,200 |

A summary adds at most 503 bytes to a position's text, and about 333 at a more usual 250 characters.
The heaviest Policy page grows less because it is split to fit the limit. The number of pages doesn't
change. The page budget is 153,600 bytes with the site's frame, so there is room.

Printing summaries in `report.md` too would take Policy's heaviest part from 103,098 to 123,218 bytes.
That is over the 115,200 limit though inside the budget, and is a second reason not to.

**With no summary**, a debater sees today's page: the fixed line, then the table. There is no notice,
because "no summary" could read as "nothing to know". One line in the guide explains it.

### 8. The cost

There is no tokenizer on this Mac, and a token count from Bedrock would be a live request. So
characters are **counted** from the real inputs, and tokens are **estimated** at the rate of 95 kept
cassettes from earlier landscape runs. I used the high end: 0.30 tokens a character, 1,200 fixed, 170
out, and one answer in five retried. The operator's first recorded call gives the true figure.

A position sends 6 inputs in LD and 8 in Policy, and 81 and 96 words (medians, counted). The largest
is 366 words.

| What | Calls | Tokens in / out, before retries | Sonnet 4.6 | Haiku 4.5 |
|---|---|---|---|---|
| One position | 1 | 2,380 / 170 | $0.012 | $0.004 |
| The test, 20 positions | 20 | 47,600 / 3,400 | $0.24 | $0.08 |
| First LD report | 27 | 62,600 / 4,600 | $0.32 | $0.11 |
| First Policy report | 69 | 164,300 / 11,700 | $0.84 | $0.28 |
| Policy, a normal week | 11 | 26,200 / 1,900 | $0.13 | $0.04 |
| Policy, a week with a parser or taxonomy change | 24 | 57,100 / 4,100 | $0.29 | $0.10 |
| LD, a week, at most (all 27 rewritten) | 27 | 62,600 / 4,600 | $0.32 | $0.11 |

So a normal week is at most about $0.45 for both events on Sonnet, and $0.61 with a parser change.
The PM's estimates were $0.50 for an LD report and $1.15 for a Policy one. I recommend a cap of $1.50
for one report. At the cap the run stops calling, and the report is made with the summaries it has.

### 9. The test

**20 readings do, not 40.** I recommend testing Sonnet 4.6 alone:

- the difference between the models is about $0.30 in a normal week at most;
- `v1-e40-t57` grants the weekly run one model only;
- giving two models a try each raises the chance that a weak one passes by luck;
- one model keeps every cassette where a removal already looks (item 6).

**Don't go under 20 for a model.** The chance of passing, by how often the model is truly right
(computed; this ignores the invented-claim rule, which only makes passing harder):

| Pass mark | Right 95% of the time | 90% | 80% | 70% |
|---|---|---|---|---|
| **18 of 20** | 93% | 68% | 21% | 4% |
| 14 of 15 | 83% | 55% | 17% | 4% |
| 9 of 10 | 91% | 74% | 38% | 15% |

Ten readings would pass a model that is wrong one time in five more than a third of the time.

**The reading can stop early**, at one invented claim or at the third summary not marked right, since
the model can no longer pass.

**Which 20.** A draw with a fixed seed from the newest report of each event, over positions that clear
the minimum. Where a kind gives two or more, at least one comes from the half with fewer teams.

| Event | Aff | Advantage | Disadvantage | Counterplan | Kritik | Topicality | Theory | Criterion | Total |
|---|---|---|---|---|---|---|---|---|---|
| Policy | 0 | 2 | 3 | 2 | 2 | 1 | 1 | none in Policy | 11 |
| LD | 2 | 2 | 1 | 1 | 1 | 1 | 0 | 1 | 9 |

LD has one counterplan and one kritik that clear the minimum, so both are always drawn. A position
the model returns nothing for is replaced by the next in the draw, and counted.

**What the coach sees.** One local page, outside the repository, a position at a time:

- the name, kind, event and fixed line, then the summary as a debater would see it;
- the numbered inputs, with the ones each sentence cites marked;
- Right, Wrong or Unclear;
- two boxes: "says something no input says" and "names a person, school or team";
- a note, and a Save button that writes a CSV on the Mac. Only counts go in the repository.

**How long.** About 30 to 40 minutes for 20, and 60 to 80 for 40 (estimated at 1.5 to 2 minutes each).

**If Sonnet fails**, the coach's notes go to the PM, who decides between one revised prompt on 20 new
positions and closing the task with the stage off.

### 10. The files, and who else changes them

| Area | Files |
|---|---|
| New | `prompts/landscape/position_summary.md`; `domain/landscape_summaries.py`; `arguments/landscape/position_summaries.py` (inputs, minimum, checks, reuse); `application/landscape_summary_stage.py`; a store under `integrations/landscape/` with its port; the coach's page command |
| `debate_core`, changed | `application/landscape_run.py`, `landscape_report.py` and `landscape_scan.py`; `arguments/landscape/render.py` and `scan_hits.py`; `domain/landscape_report.py` |
| `debate_cli`, changed | `commands/landscape.py`, the cassette command, `container.py` |
| Prompts and docs | `prompts/prompts.lock.json`; `docs/guides/landscape-taxonomy.md`; a counts page in `docs/data/`; the removal and annual-purge runbooks |

`landscape_scan.py` also gets the corrected comment the spec asks for. `landscape_copy.py` needs no
change: it copies the bundle whole and scans it again.

**Open tasks that touch the same files:**

| Task | Phase | Shared files |
|---|---|---|
| `v1-e32-t62` | Pending | `render.py` and the golden reports |
| `v1-e32-t63` | Pending | `landscape_scan.py`, `render.py` |
| `v1-e32-t68` | Pending | `render.py`, `landscape_report.py`, the guide |
| `v1-e32-t48` | Pending | The report command's recording |
| `v1-e32-t42`, `v1-e32-t47` | Pending | The cassette command; the removal and purge blocks |
| `v1-e32-t52`, `v1-e32-t45` | Pending | `arguments` and `application`, probably not the same files; `t52` also the guide |
| `v1-e32-t67` | InProgress | The guide and the landscape modules |
| `v1-e40-t57` | Pending | Starts after this task |

`v1-e32-t71`, `v1-e32-t72` and `v1-e39-t39` are InProgress, but only operator or coach steps are left.

## Questions for the PM

1. **Is the stricter minimum right?** It adds one tag shared by two teams, and leaves out `generic-k`
   and `generic-theory`. *Recommended: yes.* It gives 27 LD and 69 Policy summaries, not 34 and 77.
2. **Do Policy affs go without?** *Recommended: yes, all 24, including `single-payer-aff`.* The other
   way is to quote plan texts in the report first, which is a task of its own.
3. **Do summaries print only on a position's page, in `schools.md`?** *Recommended: yes, with the two
   policy sentences in item 6 on dev before the build merges.*
4. **Are the eight-word copying limit and the capitalised-word rule right?** *Recommended: yes.* They
   refuse some good sentences, and the cost of that is a retry or no summary.
5. **Does a name hit drop one summary, or block the whole stage?** *Recommended: drop the one, print
   the fixed line and count it.* False hits are likely: `v1-e32-t69` had four on Policy's description
   lines. A hit in a prompt or a cassette would still stop the stage. Criterion ac3 needs its wording
   changed if you agree.
6. **Is the reuse rule in item 5 right?** *Recommended: yes.* It writes about 11 Policy summaries in a
   normal week, not 23.
7. **One model or two?** *Recommended: Sonnet 4.6 alone, 20 readings.* If you want both, have the
   coach read one model's 20 first, and the second's only if the first fails, with `v1-e32-t47` done
   before the recording. ac5 needs its wording
   changed either way.
8. **What are the caps?** *Recommended: $1 for the test and $1.50 for one report made by hand.*
9. **May the task's packages grow?** *Recommended: add `debate_core.integrations` for the saved file
   and `docs/runbooks` for the removal and purge steps.* Neither is in the spec's list.
10. **Who gives the removal credential access to the saved file in the bucket?** *Recommended:
    `v1-e40-t57`, in the change that puts the file there.*
11. **What do debaters see between this task and `v1-e40-t57`?** The weekly cloud report has no
    summaries until then, so each one replaces a report made by hand that has them. *Recommended:
    make one report by hand for ac6, tell the coach it lasts until the next weekly run, and start
    `v1-e40-t57` straight after.*
12. **In what order do the `render.py` tasks go?** *Recommended: `v1-e32-t62`, `t63` and `t68` first,
    since they are small, and this build after them.*

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `a-written-summary-of-each-position` | NOT STARTED | The spec stops the session at a proposal until the PM rules |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | NOT RUN | The proposal above gives the inputs, prompt, minimum, reuse rule and cost. The ruling is open. Token figures are converted from counted characters |
| ac2 | NOT RUN | No code before the ruling |
| ac3 | NOT RUN | No code before the ruling; question 5 would change its wording |
| ac4 | NOT RUN | No code before the ruling |
| ac5 | NOT RUN | The operator records and the coach reads, after the build; question 7 would change its wording |
| ac6 | NOT RUN | The operator's, after ac5 |
| Node: Position summaries checks pass | NOT RUN | No tests written |

## Files changed

- `docs/session-reports/`: this report.
- `plan_specs/`: the Goal's phase, set to `InProgress` when the task was started.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 0 | 0 | 0 |

No test was run, since no code changed.

## Deviations from the spec

Nothing was built differently. These parts of the spec don't match what I found, and the PM may want to
amend them:

1. **"LD has no quoted texts today."** Both LD kritiks on military AI have quoted alternatives.
2. **"The quoted plan ... texts."** Neither event's report quotes a plan text.
3. **"A hit blocks the stage."** Question 5 recommends otherwise for a saved summary.
4. **The packages** leave out `debate_core.integrations` and `docs/runbooks` (question 9).
5. **The measured cost** is part counted and part estimated, as item 8 says.

## Decisions and assumptions

- I read tags for the LD counterplan and kritik check, which policy 1.22 allows. I printed no evidence
  body, cite, school, team code, debater or kritik alternative.
- I matched no tag against school or team names, not even for a count. That screen is the operator's.
- The counting scripts read the saved reports in place. They are outside the repository and aren't
  committed. The only network use was `git fetch`.

## Operator follow-ups

None until the PM rules. After the build there are three: a dry run that counts the words the scrub
takes out, the recording of 20 positions, and one report made by hand.

## Follow-up work

- Placing LD counterplan texts on positions: 18 labelled, none placed (E32). It would give LD's
  counterplans the input they lack.
- Quoting plan texts in the reports, if Policy affs should have summaries (E32).


## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
