<!-- docs-index: For the coach: `debate-research find`, one sentence saying what a card should prove, searched and its best cards cut; what it prints, writes and costs -->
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

## What it cuts

The results are cut in rank order, skipping any that are paywalled, blocked or closed to robots, until
three cards are VERIFIED (`--cards N` for another number). **Every card is cut for your sentence**: the
model is asked for evidence that proves exactly what you wrote, never for the argument or need it
guessed. A card that does not verify is still saved, but only in the bundle's separate "UNVERIFIED —
not finished cards" section, and never counts toward the number you asked for.

## The files

Three files are written, as `search --auto-cut` writes them:

* the bundle, `--output`, a .docx with your sentence as its block heading. Without `--output` it is
  named after the sentence's first six words, in the folder you run it from:
  `autonomous-weapons-lower-the-threshold-for.docx`;
* its manifest, `<name>.manifest.json`, beside it;
* its report, `<name>.report.json`, beside it: what happened to every result tried, the cost, and under
  `claim` how the sentence was read (the queries, the argument and need, and the warning if it fell
  back to the sentence).

`--card-format` picks the bundle's team format profile, as on `search --auto-cut`.

## What it costs

A find makes one small model call to read the sentence and two for each card it cuts. `--max-cost USD`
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
| `8` | Every result was tried and fewer cards than you asked for are VERIFIED. |
| `9` | The budget stopped it short. The cards already cut are written. |
