# Session report: v1-e32-t70-a-written-summary-of-each-position

| | |
|---|---|
| Task | `v1-e32-t70-a-written-summary-of-each-position` — A model writes a short summary of what teams argue on each position, and the coach judges it before any debater sees one |
| Spec | [`plan_specs/v1/e32-argument-landscape/t70-a-written-summary-of-each-position.yaml`](../../plan_specs/v1/e32-argument-landscape/t70-a-written-summary-of-each-position.yaml) |
| Epic / release | `v1-e32-argument-landscape` / `v1.2` |
| Branch | `task/v1-e32-t70-a-written-summary-of-each-position` |
| Session status | PARTIAL: built and tested; the recording, the coach's reading and the report by hand are the operator's |

## Summary

The stage is built as the PM ruled on 2026-12-30, and **nothing it writes can reach a debater yet**: a
summary is printed only once `config/landscape/position_summaries.yaml` accepts the prompt version and
model, and that entry is `null` until the coach's 20 pass. No model was called. No tag, name or summary
from a real report is in the repository.

Open, and not a session's to close: **ac5** (the recording and the coach's reading) and **ac6** (a report
made by hand). The Goal stays `InProgress`.

What the PM should read first:

1. [The two operator blocks](#the-operators-blocks). On the two newest reports saved on this Mac, the
   test draws 20 positions and can cost **$0.81 at most**, under its $1 cap (computed from counted
   characters at half a token each, every answer at full length and every one retried).
2. [Four things the rulings didn't cover](#deviations-from-the-spec), which I decided. The one that
   touches the coach's test: LD holds one counterplan and one kritik over the minimum, so an empty answer
   there had no "next in the draw". The rule now says where the replacement comes from. It was committed
   before anything was recorded.
3. **The weekly run replaces a report with summaries by one without**, until `v1-e40-t57` gives the run
   the saved file.

## What changed, by ruling

| Ruling | What was built |
|---|---|
| 1. The minimum | Two teams, three different tags, one tag that two teams read. 27 LD and 69 Policy positions clear it on the saved reports (counted) |
| 2. The list | `config/landscape/position_summaries.yaml` leaves out Policy's affs, `generic-k` and `generic-theory`. Every run reads it. A position on it is not sent, and its saved summary is not printed. It is no taxonomy, so a change bumps no version and sends no card again. A misspelled id is refused. [The guide](../guides/landscape-taxonomy.md#a-positions-ai-summary-and-how-to-take-one-down) says how the coach takes a summary down |
| 3. Where it prints | `schools.md` only, under *What it argues* and above the table |
| 4. The checks | A number passes only when the position's name or description has it; "one" always does. Capitals are compared without regard to case. The prompt's line on numbers says the same. A test reads the prompt's list of first words and runs each through every check |
| 5. Names | A hit in a summary drops it, prints the fixed line alone and is counted. It gets no retry, and no digest accepts it. A hit in a prompt stops the stage before its first call, and one in a cassette before the next. The report is made each time. The bundle scan reads the summary's line for every kind of name |
| 6. Reuse | The third rule: same description, prompt version and model, every cited input still held, and at least half of today's inputs seen before. Each run checks a saved summary again, for names, the checks and the list. With the stage off it prints those that pass and calls nothing |
| 7. The model | Claude Sonnet 4.6 on Amazon Bedrock, on a route of its own in dev's routing file. Any other provider or model on that route is refused. Prod has no route |
| 8. The caps | $1 for the test, counted over every recording of it, and $1.50 for one report. At the cap the calls stop and the report is made |
| 9. Packages | As ruled |
| 10. The saved file | `<data dir>/landscape/position_summaries/<caselist>.jsonl`, on the Mac alone. The copy of the landscape's state to the bucket names its files one by one, and this is not among them |
| 11, 12 | Nothing to build |
| The policy | Version 1.36, with Charlie's words in both places and no other rule changed |

**The removal.** [Its runbook](../runbooks/caselist-removal.md#the-saved-summaries-of-positions-e32) has a
new block for the saved file, an interrupted write's leftover and the coach's page. The cassette blocks
there already reach the new prompt's, retries included, and `caselist remove` already deletes every
`schools.md`. The block says to run before the report is published again.

**The purge.** The deletion is in [Step 2](../runbooks/annual-purge.md#step-2--landscape-school-views), with
the school views, and not in Step 4: a season that leaves the window becomes a backfile, and Step 4 never
reaches one. It takes the saved file and the new prompt's cassettes of every caselist that is a backfile
or has no bundle in the window. Other cassettes stay.

**The test for the coach.** The seed is `v1-e32-t70 position summaries, 2026-12-30`, and the rule is in
`summary_test_draw.py`. The draw is saved before the first call, and a second run goes on from it. I
rehearsed the page on made-up positions in Chromium at a phone's width. Marks and a note were still there
after the browser was closed. At the third summary not marked right it said the model could no longer
pass, and let me finish. The saved file held 20 rows, and the counting command read them. The page made no
request.

**The page's size**, with a summary of 420 characters (the longest allowed) on every position that
clears the minimum, through the real renderer over the saved reports. A summary adds 503 bytes to its page:

| Report | Heaviest position page before | After | Position pages before | After |
|---|---|---|---|---|
| Policy, 2026-12-15 | 114,506 bytes | 114,506 (it is a position with no summary) | 104 | 104 |
| LD, 2026-12-22 | 36,919 bytes | 37,422 | 43 | 43 |

The limit is 115,200 bytes a page, and a page past it is cut in two (`v1-e32-t71`).

## The operator's blocks

**Written, not run.** For the PM to read. Both print counts only. I rehearsed them in zsh with stand-ins
for `aws`, `uv` and `date`: each refused a Wednesday in Chicago and a set `DEBATE_` variable with no call
made, and a name planted in a step's output was not printed.

**1. The free dry run.** It restores one copy holding both caselists, parses it, and counts. It calls no
model. It ends `READY to record.`, or `STOP` when a prompt names someone, the cost at most is over $1, or
the reports hold too few positions.

**Operator command** (expected runtime 15 to 60 min, estimated from the landscape runbook's own steps: the
restore 3 to 10, a parse up to 20 when the bucket holds none, and up to 12 a caselist to read quoted texts)
Where: your Mac, in a new terminal window
```bash
WORKTREE="$HOME/Documents/debate/debate-intelligence-tool/debate-intelligence-worktrees/v1-e32-t70-a-written-summary-of-each-position"
COPY="$HOME/.debate-research/landscape-copy-summaries"
summaries_guard() {
  if [ "$(TZ=America/Chicago date +%u)" = 3 ]; then echo "STOP: it is Wednesday in Chicago, the cloud run's day"; return 1; fi
  if env | grep '^DEBATE_' > /dev/null; then echo "STOP: a DEBATE_ variable is set in this shell; open a new window"; return 1; fi
  if pgrep -f 'debate-research( --json)? caselist pull' > /dev/null; then echo "STOP: a caselist pull is running on this Mac"; return 1; fi
  cd "$WORKTREE" || return 1
}
summaries_quiet() {
  if SAID=$("$@" 2>&1); then SAID=; echo "done: a step"; return 0; fi
  echo "STOP: a step failed. Send the PM this code only: $(printf '%s' "$SAID" | grep -oE '"code": "[A-Z_]+"' | head -1)"
  SAID=
  return 1
}
if summaries_guard; then
  if [ -e "$COPY" ]; then
    echo "STOP: ${COPY} exists already; delete it with the last block first"
  elif aws sso login --profile debate-dev-evidence \
    && summaries_quiet caffeinate -i env DEBATE_ENV=dev uv run debate-research --json caselist restore-run-state --into "$COPY" --caselist hspolicy26 --caselist hsld26 --with-sources \
    && summaries_quiet caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist hspolicy26 \
    && summaries_quiet caffeinate -i env DEBATE_ENV=dev DEBATE_STORAGE__DATA_DIR="$COPY" uv run debate-research --json caselist parse --caselist hsld26; then
    caffeinate -i env DEBATE_ENV=dev uv run debate-research landscape summary-test plan --caselist hspolicy26 --caselist hsld26 --restored-copy "$COPY"
  fi
fi
```
Success is three `done: a step` lines and these six:

```text
Positions over the minimum: LD 27, POLICY 69.
Positions that would be sent: 20 of 20.
Words the scrub took out of them: <a count>.
Prompts that name someone: 0.
Cost at most: $0.81, with a cap of $1.00.
READY to record.
```

The counts will differ on a newer week. `Prompts that name someone` counts every position over the
minimum, not the 20 alone, since any of them may take another's place. **Send the PM the lines and wait.**

**2. The recording**, only after the PM has read those lines.

**Operator command** (expected runtime about 5 min, estimated at under 10 s a call, plus the few minutes the
report takes to build again; costs about $0.24 and $1 at most)
Where: your Mac, in the same window
```bash
if summaries_guard; then
  if [ ! -d "$COPY" ]; then
    echo "STOP: no copy at ${COPY}; run the dry run first"
  elif aws sso login --profile debate-dev-bedrock; then
    caffeinate -i env DEBATE_ENV=dev uv run debate-research landscape summary-test record --caselist hspolicy26 --caselist hsld26 --restored-copy "$COPY"
  fi
fi
```
Success is `Summaries ready: 20 of 20.` and the path of the coach's page. A `STOP:` line names one of four
causes: a name in a prompt, a name in a cassette, the cap, or the provider. Send the PM the lines before
running it again. Run again, it goes on from the saved draw and answers.

**Then delete the copy** with the landscape runbook's
[step 5](../runbooks/landscape-report-from-the-cloud-run.md#5-delete-the-copy), in the same window: `COPY` is
set and has the name that block expects.

**3. After the coach has read the page and pressed Save marks**, this counts the marks:

**Operator command** (expected runtime a few seconds)
Where: your Mac, in the same window, or any where `WORKTREE` is set as in the first block
```bash
cd "$WORKTREE" && env DEBATE_ENV=dev uv run debate-research landscape summary-test result --marks "$HOME/Downloads/position-summary-marks.csv"
```
It prints counts, then `PASS`, `FAIL` or `NOT FINISHED`.

## The proposal of 2026-12-30, as the PM read it

Kept as accepted at `451b140`. Where the sections above differ, they hold. One row of it was wrong: in
item 4, step 7, a retry does **not** send the first answer back. It carries the prompt again and what was
wrong, in words that quote nothing of the answer.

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

Part of the proposal, and all answered by the rulings of 2026-12-30 above.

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
| `a-written-summary-of-each-position` | PARTIAL | Built, with its checks passing. The recording, the coach's reading and the report by hand are the operator's |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1 | PASS | The proposal at `451b140`, accepted by the PM with rulings on 2026-12-30 |
| ac2 | PASS | `pytest packages/debate_core/tests/arguments/landscape/test_position_summaries.py` → 34 passed; 25 of its cases failed first against code that refuses nothing |
| ac3 | PASS | `pytest packages/debate_core/tests/application/test_landscape_position_summaries.py packages/debate_core/tests/application/test_landscape_scan.py` → passed; a name in a tag, a scenario, a quoted text, a prompt, an answer, a retry, a cassette and a saved summary, each shown failing first |
| ac4 | PASS | Same file: a second live run makes no call, another model's or another prompt version's summary is asked for again, and at the cap the report is made with what it has |
| ac5 | NOT RUN | The operator records, after the PM has read the block, and the coach reads |
| ac6 | NOT RUN | The operator's, after ac5 passes. To dev only |
| Node: Position summaries checks pass | PASS | `pytest packages/debate_core/tests -k "landscape and (summary or scan)"` → 235 passed in 14.87 s |

## Files changed

- `packages/debate_core`: the checks, the draw and the coach's page (`arguments/landscape/`), the stage and
  the test (`application/`), the saved file and the list's reader (`integrations/landscape/`), the bundle scan
  and the page.
- `packages/debate_cli`: `landscape report --position-summaries`, `landscape summary-test`, the container.
- `prompts/landscape/position_summary.md` and its lock; `config/`: the list, dev's route, `promoted.yaml`.
- `docs/`: the policy, the taxonomy guide, and the removal, purge and promotion runbooks.
- `plan_specs/`: this task's amendment.

## Tests added and removed

| Tests added | Tests removed | Seconds added |
|---|---|---|
| 83 | 0 | about 6, run one at a time |

That is over 25 tests. 61 of them are one rule or one kind of name each, in two files that take about a
second together, and names, removals and the spending cap keep thorough tests by agreement 12. The slowest
are the removal's and the purge's three, at 2.4 seconds: they run the runbooks' blocks in a shell. Lists
that pin dev's routes, the container's parts and the prompts were updated in ten existing test files.

**Shown failing first.** In a scratch copy with every rule switched off, 49 of the 87 cases the four core files
then held failed. Several run-level failures there had one shared cause, so I then broke 19 rules one at a time, each
in a scratch copy. 15 were caught at once, and one I had not finished writing. Three survived, each because
of a weak test, and I fixed the tests:

- a saved name was refused by the check on capitals before the scan saw it;
- the stage-off run had nothing left to ask about, so it could not show that it asks nothing;
- the changed report drew the same positions, so a second draw could not show.

All 19 are caught now, and so is a twentieth, the comparison of prompt versions, whose case I added last. The byte-for-byte case is held by the golden `schools.md` as well as by a run with
and without the stage.

| Check | Result |
|---|---|
| Affected set, once: `hard_stop.py 600 uv run scripts/affected_tests.py --run --slow` | **9 failed**, 13,582 passed in 518 s; its slow part, 32 passed. All nine came from this change and are fixed, below. I did not run the set again |
| The files of those nine, and everything the fixes touch, by name | 362, 179 and 152 passed |
| `ruff check`, `ruff format` | clean |
| `pyright`, whole project | 0 errors |
| `lint-imports` | 24 kept, 0 broken |
| `check_thin_handlers.py` | OK, 104 handlers |
| `check_command_blocks.py --base origin/dev`, `check_links.py`, `validate_specs.py` | OK |

**The nine failures.** Two new modules had names ending in `_test`, so the wheel check took them for test
files (3), and one command module imported another (1). I renamed both to `landscape_summary_trial.py` and moved
the shared policy check to `debate_cli/options/model_use.py`. The command is still `landscape summary-test`.
The other five pinned dev's list of prompt routes, which now has a third.

**Left to CI:** `tests/smoke` and `packages/debate_cli/tests/bucket_mode`. I changed no file in either.

## Deviations from the spec

1. **A kind that runs out of positions.** Part 9 replaces a position the model says nothing about with the next in its
   kind. LD's counterplan and kritik have none. The place now goes to the same event's other kinds, one from
   each in the table's order. Without it, one empty answer would have ended the test at 19.
2. **`landscape.position_summary` is on `evaluation_only`** in `config/promoted.yaml`. Every released prompt
   must be pinned or listed there, and prod sends this one nowhere. The file says the PM rules on each name,
   so this one needs your word. It comes off when a report made by the weekly run may ask.
3. **The `accepted` entry.** No ruling named a switch. The entry holds the prompt version and model the coach
   passed. `landscape report --position-summaries live` is refused while it is empty or names another.
4. **The purge's step.** The deletion is in Step 2, not Step 4, for the reason above.

## Decisions and assumptions

- The cost at most counts half a token a character. 95 earlier landscape calls ran at 0.30 at the highest.
- All of Policy's 69 at once would cost at most $2.80 by that count, over the $1.50 cap. I expect $0.84, so the
  cap should not stop it. If it does, the report has the summaries made so far, and the next run asks
  only for the rest.
- The 20 answers stay in the saved file, so ac6's report asks for the others only.
- A session may not screen real tags against school names, so I did not run the dry run on real reports.
  The figures above come from character and position counts.
- One command I tried was refused by a safety check, because its script ran `rm` on a temporary file. I
  rewrote the block to keep a step's output in memory, so it now writes no file at all.

**What the checks still can't catch** is a sentence made of the right words that reverses a claim, and a
debater's name in small letters. The coach's page asks about both.

## Operator follow-ups

1. The dry run, then the PM's reading, then the recording, then the coach's reading, as above.
2. When the marks are counted, delete `~/.debate-research/dev/landscape/position_summary_test/` and
   `position-summary-marks.csv` in Downloads. The page holds inputs from both caselists.
3. On a pass, a pull request sets `accepted` in `config/landscape/position_summaries.yaml`. Then ac6: one
   report by hand to dev with `--position-summaries live`, by the landscape runbook.

## Follow-up work

- `v1-e40-t57`: the saved file's place in the bucket, and the removal's access to it. Until then a weekly
  run replaces a report that has summaries with one that has none.
- Placing LD counterplan texts on positions: 18 labelled, none placed (E32). It would give LD's
  counterplans the input they lack.
- Quoting plan texts in the reports, if Policy's affs should have summaries (E32).


## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** ACCEPTED
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:** PM (Claude), 2026-12-30

**Notes:** Accepted, as a partial: the code, the prompt, the policy words and the operator's blocks are done. ac5 (the coach's reading of 20) and ac6 (one report by hand) come after the merge, so the Goal stays `InProgress`.

**What I checked.** I read the stage, the checks, the draw, the test, the page, the store, the scan's change and both runbooks against the rulings of 2026-12-30. The policy's two sentences are the coach's approved words. Joined with today's dev, the 3,241 tests closest to the change pass, slow ones included. I planted 14 faults one at a time: a name kept in a prompt, an answer, a cassette or a saved summary, a cap that ends the report, a report asking before the coach's pass, one team's file standing for "teams", and others. The tests catch 13. The fourteenth, one of two guards that keep a summary off a page while `accepted` is null, changes nothing by itself, because the second guard holds. I ran neither block, and I did not run the whole suite: the pull request's CI covers it and must be green before the merge.

**The four points under Deviations:**
1. A kind that runs out gives its place to the same event's other kinds: accepted. It was fixed before any recording.
2. `landscape.position_summary` on `evaluation_only`: yes, until the coach's reading passes and a weekly run may ask.
3. The `accepted` entry as the switch: accepted. It is set by a pull request after a pass, never by hand on one machine.
4. The purge's deletion in Step 2: accepted, for the reason given.

**The blocks.** Block 1 may run on Thursday 2026-12-31 or later, never on a Wednesday, after that day's other steps on the bucket: the restore holds dev's run lock. The PM reads its six lines before block 2. Block 2 costs about $0.24, and never over $1.00 over all its runs. This merges first, and the blocks then run from a worktree that holds dev, with `WORKTREE` set to it and nothing else changed.

**Known and accepted.** Until `v1-e40-t57`, a weekly run replaces a report that has summaries with one that has none. The checks can't catch a reversed claim or a debater's name in small letters: the coach's page asks about both.
