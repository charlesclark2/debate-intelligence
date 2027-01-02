<!-- docs-index: For the coach: `debate-research find`, one sentence saying what a card should prove, searched and its best cards cut; what it prints, writes and costs; and how to check your card files for text left out -->
# Find the card from one sentence

`debate-research find` takes one sentence saying what a card should prove and the topic it is for,
searches for it, and cuts the best cards it finds. It is `search --auto-cut` without the query, the
`--argument` and the `--need`: you write the claim, and the tool works out what to search for.

```console
$ debate-research find "Autonomous weapons lower the threshold for war" --topic ld-2027-jan-feb-military-ai
```

## What it prints first: how it read your sentence

Before it searches, a model reads the sentence and the tool prints what it made of it:

```text
Argument: threshold-for-war (Lowers the threshold for war)
Need: link (Link)
Age limit: none. If your sentence is about how things stand now, add --since and a date.
Queries: autonomous weapons threshold for war | military AI escalation risk
```

* **Queries** are what every search provider is asked: two to four, in place of your sentence.
* **Argument** and **Need** are the argument on the topic your sentence is part of and the part of it
  the card is for, from the arguments the tool knows for that topic. When none fits, both say `none`.
  They are there so you can see how it read you. They do not change what is searched or how the cards
  are cut.

If the model cannot be used (nothing was recorded for it, it could not be reached, its answer did not
make sense, or the budget did not allow the call), the tool searches your sentence as it is, prints
`Argument: none` and `Need: none`, and a `Warning:` line says why. The find still goes on.

If a search provider turns queries away, for example `Skipped: crossref: 1 of 4 queries answered HTTP
429, 3 not sent while holding off as it asked`, a `Skipped:` line after `Ranked` names it and says why,
and the find still cuts from what the other providers found.

## When your sentence is about now: give a date

If your sentence says how things stand now, an old article can't support it. Add `--since` and a date, and older
articles are left out:

```console
$ debate-research find "The Senate is short of the votes" --topic policy-2026-27-nhi --since 2026-11-03
```

**When to give one.** Uniqueness is usually about now. **An answer about now needs a date too,** such as "the
economy is already in a recession". Philosophy, a framework or an impact usually doesn't: good evidence for those
can be any age. The tool never decides this for you. With no `--since`, a find takes articles of any age.

**Which date.**

* **If something has just changed,** give the day it changed, such as the day of the election or of the new law. An
  article from before it can't say what comes next.
* **Otherwise,** give a day about a year back.

The day can be today or earlier. The tool never moves it.

**What it says then:**

```text
Age limit: 2026-11-03, the date you gave.
Left out for age: 4 older articles. The sources were asked only for newer ones, so most old articles never came.
Only 6 articles are from 2026-11-03 or later. An earlier date would bring more.
No date: 1 article. It was kept. Check when it was written.
```

* **`Left out for age`** counts only older articles that a source sent anyway.
* **An article that gives only its year or month** is kept if any day in it could be late enough. "2026" is kept for
  a date in November 2026, so check it.
* **A date can lose articles that have none.** The news sources and the CRS reports leave those out, and other
  sources may too. Any that come are kept, and the list shows them as `undated`.

## What it cuts

The results are cut in rank order, skipping any that are paywalled, blocked or closed to robots, until
three cards are VERIFIED (`--cards N` for another number) or 20 articles were read.

**An article that can't be read is not one of the 20.** The tool goes on to the next result in its place. A
page that does not support your sentence and holds under 2,500 characters is not counted either: it is mostly
a catalog entry or an abstract, and not the article. A find still ends:

* after 40 articles were tried, read or not;
* after 10 minutes of cutting. The first 20 results are tried however long they take, and none past them is
  started after that;
* when `--max-cost` is reached.

One line under the table says how it went: `Articles: 33 tried, 20 read, 12 could not be read, 1 held too
little text to count. Stopped: it read as many articles as one run may.`

**Every card is cut for your sentence**: the
model is asked for evidence that proves exactly what you wrote, never for the argument or need it
guessed. A card that does not verify is still saved, but only in the bundle's separate "UNVERIFIED —
not finished cards" section, and never counts toward the number you asked for.

Each card is one unbroken passage: nothing between its first and last word is left out.

When a card needs a look before a round, the table says `see below` and the lines under it name the card and
say what to check: [Cards to check before a round](daily-digests.md#cards-to-check-before-a-round).

## The files

Three files are written, as `search --auto-cut` writes them:

* the bundle, `--output`, a .docx with your sentence as its block heading. Without `--output` it is
  named after the sentence's first six words, in the folder you run it from:
  `autonomous-weapons-lower-the-threshold-for.docx`;
* its manifest, `<name>.manifest.json`, beside it;
* its report, `<name>.report.json`, beside it: what happened to every result tried, how many articles were
  read (`articles`), why it stopped (`stop_reason`), the cost, and under
  `claim` how the sentence was read (the queries, the argument and need, and the warning if it fell
  back to the sentence). With `--since`, `age_limit` there has the date, how many articles were left out, and how
  many of the rest have a date.

`--card-format` picks the bundle's team format profile, as on `search --auto-cut`.

## What it costs

A find makes one small model call to read the sentence and two for each card it cuts. An article that is read
and does not support your sentence costs one. A site that refuses the tool costs nothing. `--max-cost USD`
is the most the whole command may spend, the reading's call and every cut's together: a call that
could take it past that is refused before it is made, and the find stops there with what it has cut
(exit `9`). The report's `command_cost_usd` is what the whole command spent; `cost_usd` is the cuts'
alone.

## Real model calls

As with `cut` and `search --auto-cut`, a find only replays calls recorded on this machine until you ask
for real ones. To make real model calls in this shell:

```console
$ export DEBATE_MODEL_MODE=live
```

[Real model calls](daily-digests.md#real-model-calls) in the daily digest guide says more.

## When it ends

| Exit | Means |
|---|---|
| `0` | The number of cards you asked for are VERIFIED. |
| `1`, `3`, `7` | The search gave nothing to cut, as `search` would say: no provider was set up to ask, none answered, or nothing matched. Nothing is written. |
| `2` | Something on the command line was wrong, such as a topic the tool does not know (the known ones are listed). Nothing is asked. |
| `8` | Fewer cards than you asked for are VERIFIED: the results ran out, or one of the limits above ended it. |
| `9` | The budget stopped it short. The cards already cut are written. |

## Check the cards you already have for text left out

NSDA and WDCA rules do not allow a card to leave out text between its first and last words, even with a mark
such as "…". Cards the tool cut before `v1-e09-t43` (December 2026) can have such a gap. Every .docx the tool
writes carries its own record of what was cut, so `verify` can find them.

To check a whole folder, and the folders inside it, go to the folder and paste the rest:

```bash
cd ~/Documents/cards
for f in **/*.docx(N); do
  n=$(debate-research --json verify "$f" 2>/dev/null | grep -o '"code": *"TEXT_LEFT_OUT"' | wc -l | tr -d ' ')
  if [ "$n" -gt 0 ]; then echo "$n card(s) leave text out: $f"; fi
done
```

It takes about a second for each file, prints a line for each one with a gap, and changes nothing. No lines
means it found none. To see which cards in a file, and how many characters each leaves out:

```console
$ debate-research verify "Block files/old cut.docx"
```

A card with a gap says `TEXT_LEFT_OUT` under its status. The status itself does not change: `VERIFIED` still
means that the words the card does quote are the source's. **It cannot be read in a round as it stands.** Do
one of these:

* **Cut it again.** That costs about $0.07, and the new card is one passage.
* **Shorten it by hand in Word** to one side of the gap: delete everything before the gap, or everything after
  it. Run `verify` on the file again, and the warning is gone.

The tool never changes a file you may have edited, so nothing is fixed until you do one of them.

**What this check cannot find:**

* **A file the tool did not write,** such as a team file cut by hand. It has no record to check against, and
  the loop above passes over it without a word.
* **Text the tool never had,** because it was lost when the web page or PDF was read. The card then matches the
  tool's copy exactly. Compare the card with the original page if a sentence reads oddly.
