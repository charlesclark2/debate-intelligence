<!-- docs-index: For coaches: editing the position taxonomies a landscape report counts against, and seeding a new one -->
# Landscape taxonomies: a guide for coaches

A **landscape report** says what a caselist's teams are reading: which plans, which DAs, CPs, Ks, T
and theory, by how many teams. It counts against a **position taxonomy**, a list of positions you
keep in YAML. Each position lists the **aliases** it is read under: headings as teams write them,
reduced to one plain form. A report finds each pocket, hat or block heading in a disclosed file,
reduces it the same way, and counts the file under the position that claims it.

Where things are:

| What | Where |
|---|---|
| Which topic each caselist snapshot is on | [`config/landscape/topics.yaml`](../../config/landscape/topics.yaml) |
| A topic's positions | `config/landscape/taxonomies/<topic id>.yaml`, e.g. [`policy-2026-27-nhi.yaml`](../../config/landscape/taxonomies/policy-2026-27-nhi.yaml) |
| Positions every topic of an event shares: generic Ks, framework, theory | [`config/landscape/taxonomies/generic.yaml`](../../config/landscape/taxonomies/generic.yaml) |
| Your decisions on headings, the ones the matcher could not place and corrections of the ones it did | `config/landscape/overrides/<topic id>.yaml`, written for you from the review queue or the placements listing ([below](#the-review-queue-and-your-decisions)) |
| When a plan text that names no aff names the resolutional aff | `config/landscape/plan_texts/<topic id>.yaml`, e.g. [`policy-2026-27-nhi.yaml`](../../config/landscape/plan_texts/policy-2026-27-nhi.yaml) ([below](#the-resolutional-plan)) |
| Words for a plan's mechanisms, which mark a block of a CP file `files suggest` drafts | `config/landscape/plan_mechanisms/<topic id>.yaml`, e.g. [`policy-2026-27-nhi.yaml`](../../config/landscape/plan_mechanisms/policy-2026-27-nhi.yaml); yours to edit, as [the file-recipes guide](file-recipes.md#drafting-a-counterplan-file) says. No report reads it |
| Which positions get no AI summary, and which prompt and model your reading accepted | [`config/landscape/position_summaries.yaml`](../../config/landscape/position_summaries.yaml), yours to edit ([below](#a-positions-ai-summary-and-how-to-take-one-down)) |
| Which model may sort the cards no team labelled, for each event | [`config/landscape/card_roles.yaml`](../../config/landscape/card_roles.yaml), written for you once your picks pass a model ([below](#cards-sorted-by-ai)) |
| The ids published reports have released, which no edit may delete or change | [`config/landscape/released.yaml`](../../config/landscape/released.yaml), written for you ([below](#released-ids-and-the-lock-file)) |
| The checks every edit must pass | [`tests/config/test_landscape_taxonomies.py`](../../tests/config/test_landscape_taxonomies.py) and [`tests/config/test_landscape_released_ids.py`](../../tests/config/test_landscape_released_ids.py) |
| The models, the source of truth if this page and they disagree | `debate_core.domain.landscape` and `debate_core.integrations.landscape.yaml_taxonomy_repository` |

Matching headings to positions in a report is `v1-e32-t02`; the report itself is `v1-e32-t03`; the
`debate-research landscape` command is `v1-e32-t05`. This page is about the files (`v1-e32-t01`) and
the review queue that matching leaves for you (`v1-e32-t02`).

## A position

```yaml
  - id: states-cp
    label: States CP
    kind: cp
    side: neg
    aliases: [states cp, cp states, states counterplan]
```

| Field | What it is |
|---|---|
| `id` | Lowercase words joined by hyphens. Permanent: see [Ids are forever](#ids-are-forever) |
| `label` | The name debaters use, as a report prints it. Sentence case: `Court clog DA`, not `Court Clog DA` |
| `kind` | `aff`, `advantage`, `da`, `cp`, `k`, `t`, `theory`; for LD and PF also `value`, `criterion`, `contention`, `response` |
| `side` | `aff`, `neg` or `both`. In PF, pro is `aff` and con is `neg` |
| `parent` | Optional. The id of the position this one belongs to, such as an advantage's aff |
| `aliases` | The headings it is read under, in normalized form ([below](#an-alias-is-a-normalized-heading)) |
| `tag_keywords` | Optional. Words its card tags tend to carry, for the matcher's second look |
| `description` | Optional, and every position has one today. One sentence saying what the argument claims, which debaters read in every report ([below](#what-each-position-argues)). Never card text, and never a school's, team's or tournament's name |
| `events` | `generic.yaml` only: the events the position applies to, e.g. `[POLICY]` |
| `deprecated`, `merged_into` | How a position is retired ([below](#retire-or-merge-a-position)) |
| `scenarios`, `not_scenarios` | DAs and advantages only, optional: your names for its scenarios, and the heading words that are no scenario ([below](#your-scenario-lists)) |

A topic file has at least twelve positions that are not retired, and so does `generic.yaml`.

**`generic-k` is the kritik no named K holds.** In `generic.yaml` it is a card clearly related to a
kritik that does not fall under any of the named kritiks in the list (your wording of 2026-11-08). It
is not where a card the matcher is unsure of goes: a card that reads a named K belongs to that K. From
time to time you review the cards placed under `generic-k`, to find kritiks the landscape has not yet
recorded. Each one you find becomes a position of its own, with the headings it is read under as its
aliases ([Add a position](#add-a-position)); `v1-e32-t52`'s guided review is to have a mode for it.

## An alias is a normalized heading

Teams write one position many ways: `1NC — Spending DA Shell`, `2. spending DA`, `OFF---1NC`. Before
a heading is matched it is reduced to lowercase words of letters and digits: numbering, round names
(`1NC`, `2AR`), `Shell`, `Block`, `Off`, versions (`v2.0`), opponents (`vs ...`), tournament and
round labels are taken off, and `AT:`/`A2` is noted as an answer to the position rather than a
reading of it. So `1NC — Spending DA Shell` and `AT: Spending DA` are both `spending da`, and one
alias catches both. An alias is always written in that reduced form. To see what a heading reduces
to, run this in the repository, with your heading in the quotes:

```bash
uv run python -c "from debate_core.arguments.landscape.headings import normalize_heading; print(normalize_heading('1NC — Spending DA Shell'))"
```

It prints `NormalizedHeading(text='spending da', answer=False)`; `spending da` is the alias.

Two positions of one topic never share an alias, retired ones included, because a heading must lead
to one position. `generic.yaml` counts too: an alias it gives a Policy position cannot also be in the
Policy topic's file.

## What an alias may not hold

No team code, school or person's name, anywhere in these files. The check refuses:

* an alias with a two-letter word that is not debate vocabulary (`spending da qx` reads as a team's
  initials). A real two-letter word goes in the check's `SHORT_WORDS` in the same change;
* a label with a team-code shape (`QX`, `RiOs`) or a capitalized word after its first (`Spending DA
  Avery Quinlan` reads as a name);
* `school`, `high`, `academy`, `prep` and similar words in any field.

Aliases come from headings **at least two teams used**, or from you. A heading only one team wrote
can point at that team, so it is never seeded as an alias. Add one yourself only when you know it is
an ordinary name for the position.

## Check your edit

Every edit is checked by one command, which takes a few seconds:

```bash
uv run pytest tests/config
```

A mistake fails it with the file and the problem named, for example
`config/landscape/taxonomies/policy-2026-27-nhi.yaml: ... the alias 'courts cp' is claimed by
courts-cp and nhs-cp`. The same checks run on every pull request.

## Worked examples

### Add an alias

Teams start writing `fed cp` for the States CP. Check the reduced form, then add it to the list:

```yaml
  - id: states-cp
    label: States CP
    kind: cp
    side: neg
    aliases: [states cp, cp states, states counterplan, fed cp]
```

Bump `taxonomy_version` (a minor bump, [below](#bump-taxonomy_version)).

### Add a position

A new DA shows up in the review sheet's unplaced headings, say `medicaid da`. Add it with an id
that has never been used in this file:

```yaml
  - id: medicaid-da
    label: Medicaid DA
    kind: da
    side: neg
    aliases: [medicaid da, da medicaid]
```

### Split a DA

`economy-da` turns out to hold two arguments: a recession DA (`econ da`, `da econ`) and a stock
market DA (`economy da stocks`). The old id still names one of them, so keep it for that half and
add a new position for the other, moving its aliases:

```yaml
  - id: economy-da
    label: Economy DA
    kind: da
    side: neg
    aliases: [econ da, da econ, economy da, da economy]

  - id: economy-stocks-da
    label: Economy DA (stocks)
    kind: da
    side: neg
    aliases: [economy da stocks]
```

If neither half is what the old label meant, retire the old position (`deprecated: true`, no
`merged_into`, since it went two ways) and add two new ones. Earlier reports keep the old id; later
ones count the new two.

### Merge two K labels

`cap-k` and `capitalism-k` are one K. Keep `cap-k`, move the other's aliases to it, and retire the
other into it:

```yaml
  - id: cap-k
    label: Cap K
    kind: k
    side: neg
    events: [POLICY]
    aliases: [cap k, k cap, capitalism k, k capitalism]

  - id: capitalism-k
    label: Capitalism K
    kind: k
    side: neg
    events: [POLICY]
    deprecated: true
    merged_into: cap-k
```

An alias may stay on the retired position instead of moving, but never on both.

### Retire or merge a position

* **Retire** a position nobody reads any more: `deprecated: true`. It stays in the file.
* **Rename** one: retire the old id with `merged_into: <new id>` and add the new one. A label alone
  can change without a new id, as long as it still names the same argument.
* **Merge** two: retire one with `merged_into: <the other>`, as above.

`merged_into` and `parent` must name a position in the same file, a merged position must be
`deprecated: true`, and merges may not go round in a circle.

Search names some affirmative positions too. A topic preset in `config/argument_taxonomy.yaml` lists
the plan mechanisms a DA's link search adds a query for, each by its aff position's id and label
(v1-e08-t14). Renaming one of those positions, retiring it or changing its label fails a test until
the preset says the same. The preset also names the link templates each DA's mechanism queries cross
(v1-e08-t16). It names one of a DA's own templates by its id and its exact text, so reordering or
rewording a DA's link templates fails the file's load until the preset says the same.

A preset may also pair a politics DA's agenda item with its mechanisms (v1-e08-t23). Its
`agenda_link_templates` are its own templates, each naming its DA and both `{query}` (the
resolution's words or a mechanism) and `{bill}` (the agenda item a debater gives `--agenda`). The NHI
preset has one, the coach's `{query} costs political capital {bill}`. A link search with an agenda
item asks it on the resolution's words and each mechanism, right after the DA's own link templates.
Without one, the search says its link queries are generic. The load refuses:
- an agenda-item template whose DA never names `{bill}`;
- one that names any variable but `{query}`, `{bill}` and `{topic}`;
- a preset that sets `bill` itself, since the agenda item changes week to week and is the debater's
  to give.

No DA's link search on a topic may ask more than 42 queries. That is a cap on queries: at OpenAlex's
1,500-character search limit, 42 queries are about two OpenAlex requests a page, and the Federal
Register and GovInfo take one request per query. The NHI politics DA fills it exactly: 7 link
templates and 7 crossed or agenda-item templates on 5 subjects. So a mechanism added to a preset costs
every DA's link search one query per template it crosses, and on NHI it no longer fits.

## Ids are forever

A report classified under one version must mean the same thing under the next, so an id is never
deleted and never reused for a different argument, even after it is retired. Retire it instead. A
renamed position gets a new id; the old one points at it with `merged_into`.

## Released ids and the lock file

An id is *released* once a report counted under its version has been published. From then on the
check holds it to the rule above. [`config/landscape/released.yaml`](../../config/landscape/released.yaml)
records, for each topic and each released version, every position id with its kind and side, and a
*digest* of the positions: a sha256 of every field of every position, so any edit shows, but no text.
That covers retired positions, and generic.yaml's positions for the topic's event, since the report
counted those too. It holds nothing else: no labels, no counts. Until the first report is published
it is empty (`releases: []`), and every edit passes.

Against that file, `tests/config/test_landscape_released_ids.py` refuses, naming the file, the id
and the rule:

| Refused | What to do instead |
|---|---|
| A released id is missing from the file | Put it back and retire it: `deprecated: true`, with `merged_into` if it was renamed or merged |
| A released id's `kind` or `side` changed | Put it back as it was, retire it, and add a new id for the different argument |
| The file is at a released version, and anything in its positions differs from that version's: an id, a kind or side, an alias, a label, a tag keyword, in the topic's file or in generic.yaml | Bump `taxonomy_version`, in the file and in `topics.yaml` |
| The file's version is below one already released | Bump it past the released one |
| A `merged_into` names a retired position | Point it at the position the argument is counted under now |

A label may change: a rename that still names the same argument keeps its id. At a released version
it is an edit like any other, so it comes with a patch bump, as [the table below](#bump-taxonomy_version)
says. When the check finds a changed digest it cannot say which position changed, so it names the
topic's file "with generic.yaml merged in": look at `git diff` of both.

### When the operator writes it

The operator writes the lock **when a report under a new `taxonomy_version` is first published**,
that is, right after the first `debate-research landscape report --publish` whose report shows a
version the lock does not have yet. The version is the `Taxonomy version` row at the top of
`report.md`, and `taxonomy_version` in the command's `--json` output. Run it in a worktree up to
date with `dev`, with the topic id and that version:

```bash
uv run python scripts/release_landscape_taxonomy.py --topic policy-2026-27-nhi --version 1.1.0
```

It prints `Released policy-2026-27-nhi 1.1.0: N position ids written to ...`, where N is above
zero. It reads the committed files in `config/landscape/` and nothing else. It refuses, writing
nothing, when the topic's file is not at exactly that version (so a lock written late cannot record
a later edit), when that version is already in the lock, and when the files already break a
released id. Then check the files and look at what changed:

```bash
uv run pytest tests/config
git diff config/landscape/released.yaml
```

The diff adds one release, with the topic's ids. Commit `released.yaml` in the next PM batch or the
next task's pull request. A weekly report under a version that is already released needs nothing.

**The first published report** is `v1-e32-t05`'s first `--publish`, of the Policy topic at 1.1.0.
This check (`v1-e32-t08`) merges into `dev` before that publish (the PM's ruling of 2026-10-24). Right
after the publish, `v1-e32-t05`'s operator runs the command above for 1.1.0, exactly as written, runs
the two checks, and the lock is committed in a PM batch. Do it before any later edit bumps the file
(the mechanism child affs of `v1-e32-t09` come as 1.2.0 or later), because the command refuses a
version the file has moved past. `v1-e32-t05` merges after `v1-e32-t08`, so it adds this step to its
own first-publish instructions.

## Bump `taxonomy_version`

Every released edit bumps the version, `MAJOR.MINOR.PATCH`, in **two** places: the topic file's
`taxonomy_version` and that topic's `taxonomy_version` in `topics.yaml`. The check refuses the two
when they disagree, so a report always says which version it counted under.

| Change | Bump | Example |
|---|---|---|
| Wording that moves no count: a label, a description, tag keywords | Patch | `1.0.0` → `1.0.1` |
| Anything that can move a count: an alias added or removed, a position added, split, merged or retired, a scenario list edited | Minor | `1.0.0` → `1.1.0` |
| A rebuild: re-seeding the topic, or a new resolution under the same topic id | Major | `1.1.0` → `2.0.0` |

An edit to `generic.yaml` bumps its own version, and also the version of every topic of the events
the edited positions name, in its file and in `topics.yaml`, since that topic's counts move too.

## The topic map

`topics.yaml` lists each topic with its event, the resolution exactly as you gave it (or nothing,
until you do), its `taxonomy_version` when it has a taxonomy, and the caselist date ranges it covers.
Both ends of a range are included, and two ranges of one caselist may not overlap, so every snapshot
is on one topic or none. LD and PF change topic during a season: a new topic is a new entry with
its own range, and the old one keeps its range so that earlier snapshots still resolve. A topic with
no `taxonomy_version` has no taxonomy file, and a report on it says so.

**A topic's name on the site** is its preset's in
[`config/argument_taxonomy.yaml`](../../config/argument_taxonomy.yaml), so a new topic needs that too. The
landscape pages show a topic without one by its id, and a test fails while a topic with a
`taxonomy_version` has none.

These date ranges also decide which topics the tub's **Cut a card** form offers: each one from 30
days before its first range begins until its last one ends (`v1-e42-t36`).

### When a weekend holds two topics: tournament entries

LD's topic follows the tournament (`v1-e32-t06`, the PM's ruling of 2026-11-05). The de-extinction
topic starts with the Florida Blue Key tournament of October 30 to November 1, 2026, while that
weekend's other tournaments were still on space colonization, so the 2026-11-03 snapshot holds both.
A topic can list **tournament entries** beside its ranges:

```yaml
    tournaments:
      - caselist: hsld26
        name: Florida Blue Key Speech and Debate Tournament
        spellings: [bluekey, fbk]
        from: 2026-11-03
        to: 2026-11-03
```

A disclosure is placed by the first of these that applies:

1. **A tournament entry.** Its snapshot is between the entry's `from` and `to`, and the tournament its
   file name gives, lower-cased with everything but letters and digits taken out, holds one of the
   spellings: `Florida Blue Key Round Robin` becomes `floridabluekeyroundrobin`, which holds `bluekey`.
2. **The range** covering its snapshot.
3. **No topic**, as before.

A file's tournament is all there is to go on: a disclosure carries no tournament or round date. A
snapshot no range covers is on its entry's topic, and the report on it says it reads only the
entry's disclosures, with how many of the snapshot's that is. The week after it calls it a partial
base.

What the check refuses, naming the topics:

* an entry reaching back into the range of a topic that began before its own, which would move a
  snapshot that already resolves, unless it is an early tournament's (below);
* two topics' entries covering the same snapshot of a caselist;
* a spelling that is not lower-case letters and digits.

List only spellings two or more schools use, and never one naming a school or a team.

**A tournament that debates the next topic early** (`v1-e08-t30`, the PM's ruling of 2026-12-07) may be
an entry of the next topic. Its entry may reach back into the older topic's range on two conditions: that
range is the one immediately before its own topic's first range on the caselist, and the entry ends before
that first range begins. An entry reaching further back, or past its own topic's start, is refused.

The military AI topic's entries need no such reach (`v1-e32-t67`, the PM's rulings of 2026-12-26).
De-extinction ends 2026-12-21 and military AI starts 2026-12-29, so the 2026-12-22 snapshot between them is
on military AI through its three entries only, and its other disclosures are on no topic:

```yaml
    tournaments:
      - caselist: hsld26
        name: College Prep LD Invitational
        spellings: [collegeprep]
        from: 2026-12-22
        to: 2026-12-28
        earlier_topic_files_set_apart: true
```

### When one tournament debates both topics: files set apart

College Prep's varsity rounds were on military AI and its novice rounds on de-extinction, under one name,
so its entry alone would count de-extinction files as military AI. `earlier_topic_files_set_apart: true`
sorts them by their words (`v1-e32-t67`). For a disclosure whose tournament holds the entry's spelling, in
the entry's snapshots or any later one, the report reads the file's tags and headings:

| They hold | The file is |
|---|---|
| One of the earlier topic's `check_words`, none of this topic's | On the other topic: in no position, team count or trend |
| Both topics' words, only this topic's, or neither's | On this topic, as without the key |

The report gives the group one line, even at 0 (these counts are invented):

> **Other topic:** 7 of 900 files from this topic's early tournaments hold De-extinction's words in tags
> and headings and none of this topic's, and are in no position, team count or trend here. Files holding
> both topics' words (9) or neither's (240) stay on this topic.

An early tournament's public name may be its host school's. So where an entry with the key covers a
snapshot, the report says how many early tournaments there were and names none. The check refuses the key
unless the caselist has an earlier topic and both topics have `check_words`. Changing either topic's
`check_words` changes which files are set apart, so it needs the PM's word. An entry without the key,
Florida Blue Key's, works as it always has.

### Files disclosed late from an earlier topic's tournaments

Teams disclose some rounds weeks after the tournament. On hsld26's 2026-11-10 snapshot, the first week
on de-extinction by its range, 356 of 1,639 disclosures named a tournament first disclosed before the
topic began on 2026-11-06, and nearly all of them were space colonization files (`v1-e32-t51`). Since
the PM's ruling of 2026-11-12 a range can put them on the earlier topic:

```yaml
    label: De-extinction
    check_words: [de-extinct]
    caselists:
      - caselist: hsld26
        from: 2026-11-06
        to: 2026-12-21
        late_disclosures_on_earlier_topic: true
```

With the key on, a disclosure in the range's snapshots goes to the topic of the caselist's range just
before this one when all of these hold:

* no tournament entry matches it (an entry always wins);
* its tournament, reduced as for an entry, holds none of this topic's own entry spellings, so Florida
  Blue Key's files stay on de-extinction;
* that spelling was first seen, among the caselist's disclosures, in a snapshot before the range
  began.

No snapshot before the range moves, and no tournament or school is listed anywhere. A range with no
earlier topic of its caselist (Policy's season-long one) cannot take the key: the check refuses it.

The report says how many disclosures this was each week, beside "Part of a week", even when it is 0:

> **Earlier topic:** 356 of 1,639 disclosures this week (21.7%) name a tournament first disclosed
> before this topic began on 2026-11-06, and are counted on Space colonization, not here. Of their 336
> files, 2 hold only this topic's words in tags and headings, and 277 only the earlier topic's.

The second sentence is the check. It counts the files holding each topic's `check_words` in their tags
and headings, matched by letters and digits without case. In this line the words place no file; only an
entry with `earlier_topic_files_set_apart` decides by them. The line uses a
topic's `label` for its name, or its id when it has none. A rising count of files holding only this
topic's words means a new tournament is sharing an older one's spelling. Tell the PM.

## How a card is placed

Matching uses no model. For each card it reads the headings above it, outermost first, each reduced
the way an alias is written, and:

1. **The nearest heading that names a position places it.** Your decision on a heading (an override)
   is read first, then the aliases. A card under `Spending DA` > `Link` counts under the Spending DA,
   because `link` names nothing and `spending da` is the nearest heading above it that does.
2. **Under an `AT:` or `A2` heading it answers the position** rather than reading it, and a report never
   counts an answer as a read. That holds for everything under an answer heading too: `AT: DAs` >
   `Spending DA` answers the Spending DA. An `AT:` block *below* the position (`Spending DA` >
   `AT: Link Turn`) is the reading team's own block and still reads it.
3. **Tag keywords split a position into its children.** When a position has children with
   `tag_keywords` (an aff split by mechanism, say), a card under the parent goes to the child whose
   keyword its tag holds, and stays with the parent when no child's does, or when two do.
4. **A heading that matches nothing stays unplaced.** It is never guessed into the nearest-looking
   position, and a card under nothing but such headings goes to the review queue.

A heading an alias places wrongly is corrected with a decision, like a heading nothing placed: the
placements listing shows every heading that places cards ([below](#correcting-a-placement)).

## How an affirmative round's aff is identified

Headings name the plan in under a fifth of Policy affirmative files, so the report does not rely on
them for the aff. Each affirmative round gets its aff from the first of these that says it, and the
report shows which one did:

1. **Its plan text** (`PLAN_TEXT`). The paragraph directly under a heading or label such as `Plan`,
   `Plan Text` or `PT`, or a `Plan:` line holding the text itself, names an aff when it holds one of
   that aff's aliases or tag keywords. A child named with its parent counts as the child; two affs
   named together, two children of single payer included, count as neither. A paragraph that only
   looks like a plan text, with no label above it, identifies nothing, and neither does a text whose
   `should` has no federal actor before it (`The fifty states ... should`): that is a counterplan
   under a plan label, not the team's plan. A plan text that names no aff can still name the
   resolutional aff ([below](#the-resolutional-plan)).
2. **A card the matcher placed under an aff** in that round (`PLACED_CARD`), as for any position.
3. **The team's other rounds** (`TEAM_CARRY`). When every identified round of a team names one aff,
   its other affirmative rounds count under it too, but only rounds whose files hold no plan text of
   their own. A round whose plan text names something else, or no aff at all, is never carried into,
   and a team whose rounds name two affs carries nothing.

4. **A K-aff marker** (`KRITIKAL_AFF_MARKER`), for a round none of the above identifies. A file of the
   round holds no plan text and a marker of a kritikal affirmative, and the round counts under the
   topic's one K-aff position, `kritikal-aff` ([below](#kritikal-affirmatives)).
5. **The team's other K-aff rounds** (`KRITIKAL_AFF_CARRY`), as `TEAM_CARRY` carries a plan.
6. **A plan text under `Thus`** (`TRANSITION_PLAN_TEXT`), for a round none of the above identifies and
   none of whose files holds a plan text step 1 reads. Many teams write `Thus the plan:` over their plan
   text instead of a plan label ([below](#plan-texts-under-thus)).
7. **The team's other rounds, by such a plan text** (`TRANSITION_PLAN_CARRY`), as `TEAM_CARRY` carries
   one.

A round none of these identifies is counted as unidentified. The caselist's own round titles and cite
entries are not read: this project does not take them from the site this season.

Reading a plan text means opening the file again, since the parsed card store keeps cards only, so
what is read is kept beside the classification cache, at
`~/.debate-research/dev/landscape/plan_texts/<caselist>.jsonl`: where each plan text is, digests and
the aff ids it names. Never its words. Adding an alias or tag keyword to an aff makes the next run
read every affirmative file again (a few minutes on the Mac that holds the store).

### The advantages under each aff

report.md's **Advantages by affirmative** section lists, under each aff and each mechanism under it,
the 5 advantages the most teams read in its rounds, then "and N more, read by M teams". M counts each
team once, however many of the hidden advantages it reads.
* **Only plan texts and team carries put a round under an aff here.** A round whose aff only a placed
  card names, or that no signal identifies, is counted in the closing line of advantage reads with no
  assigned aff.
* **A round under a mechanism counts under the mechanism and once under single payer.** A team that
  reads the costs advantage under both counts as one team there.
* **An advantage's `parent` plays no part.** Neither does its name. An advantage is listed under the
  aff of the rounds whose files hold its cards, so setting `parent` cannot move it.
* **An aff or mechanism whose rounds read no advantage** gets no section. It is named in one closing
  line, with its rounds.

### Kritikal affirmatives

A kritikal affirmative has an advocacy statement or a method, and no plan, so its plan text names
nothing. Taxonomy 1.3.0 has one position for every K aff, `kritikal-aff` (the PM's ruling of
2026-10-25). The headings of K-aff files name the K they read in only a few files, so there is no
position per K.

**A round counts under it** when nothing above identifies it, none of its files holds a plan text, and
one of them holds a marker:
* **a role of the ballot:** the labels the CP texts' section reads ([below](#cp-texts-alternatives-roles-of-the-ballot-and-overviews));
* **an advocacy statement:** `Advocacy` or `Advocacy statement` over a paragraph, a paragraph opening
  `Advocacy:`, or a sentence opening `Our advocacy is`;
* **`The 1AC is`,** opening a sentence;
* **a method:** `Method` over a paragraph, a paragraph opening `Method:`, or a sentence opening `The`,
  `Our` or `My` with `method` or `methodology`, then `is`, `will` or `should` (`Our method is`, `The
  methodology should`).

`Methods` is not a marker: it heads a policy aff's study block.

A marker is counted and never quoted. An advocacy statement is not among the texts data-use policy 1.13
lets a report quote.

**The team's other rounds.** A team whose only identified aff is the K aff carries it into its other
affirmative rounds with no plan text, as `TEAM_CARRY` does. It is never carried into a round whose
own file reads an advantage, or holds a plan text under `Thus` naming a policy aff: that round is a
policy aff. A round refused for an advantage stays unidentified unless its plan text under `Thus`
identifies it, and the report counts both refusals.

**What report.md shows.** **Kritikal affirmatives** comes after Advantages by affirmative. It gives:
* the K-aff rounds and teams, by their own marker and by carry;
* the rounds refused for an advantage;
* the K families the K-aff files' headings name, with files and teams. That is a count of words in
  headings, never a placement, and nothing is read from a card's tag;
* how many affirmative rounds still have no identified aff.

The method table under **Unclassified** adds the refused rounds and a control: the rounds another
method identifies whose files hold a marker.

### Plan texts under `Thus`

On hspolicy26, most affirmative files whose plan text step 1 does not read hold it under `Thus the
plan`, `Thus plan` or a bare `Thus`, or as a paragraph opening `Thus the plan:` (the PM's rulings of
2026-10-26). The paragraph under one of these is read as step 1 reads a plan text:
* it must read like a plan: `should` with a federal actor before it, never the fifty states;
* it names an aff by the same aliases and tag keywords, and by the resolutional plan;
* card text is never read as one.

`Therefore`, `Hence` and `So` are not read: `Therefore` named another aff than the team's in 3 of the 6
places it was checked. Neither is a `should` sentence under no label.

**It never moves an aff.** It reads only rounds every step above leaves open, and only where no file
holds a plan text step 1 reads. Two affs named in one round count as neither. Its carry follows
`TEAM_CARRY`'s rules.

**What report.md shows.** The method table counts its two methods with the others, and adds two rows:
* the K-aff carries refused because the round's own file holds such a plan text naming a policy aff;
* a control: rounds another method identifies whose own file holds such a plan text naming another
  aff, by method. They keep the aff they have.

The labels are not config. Changing them is a code change, and it makes the next run read every
affirmative file again.

**The families are yours to edit,** in `config/landscape/kritikal_affs/<topic id>.yaml`:
* each family has an id, a label and its phrases, in lowercase words;
* a longer phrase is matched first, so `racial cap` is not also `cap`;
* a phrase may name one family only.

`uv run pytest tests/config` checks the file, which also names the K-aff position. An edit to it, like
a new alias, makes the next run read every affirmative file again.

## The plan-text sheet and your mechanisms

The plan-text sheet lists what plans teams read, grouped by the words that tell one plan text from
another. Words nearly every plan text shares (`united states federal government should establish`,
and the like) are left out as the frame. Each group shows its commonest plan text word for word, with
how many of its files hold it exactly, and a group one team reads is listed too (data-use policy 1.13).
No school or team is named beside a text, and a plan text that names a school is not shown. The
operator writes it outside the repository; it will not replace an answers file you have begun:

```bash
uv run python scripts/assign_landscape_affs.py sheet --caselist hspolicy26 --out ~/Documents/debate/landscape-seed
```

That writes `policy-2026-27-nhi-plan-texts.md` and `plan-text-answers.csv` there. For each cluster that
is a mechanism of single payer, fill the CSV's two last columns:

| Column | What to write |
|---|---|
| `mechanism_name` | A short name in sentence case, e.g. `Payroll levy` |
| `tag_keywords` | Words that mark the mechanism in a plan text or a card's tag, separated by `;`, e.g. `payroll levy; payroll tax` |

Leave both blank to keep a cluster under its aff. Each named mechanism becomes a child aff of single
payer in the taxonomy file with your keywords, and the version is bumped (a minor bump: new positions).
The next run reads every affirmative file again and counts rounds under the child their plan text
names. Your keywords also refine cards placed under single payer by their tags, as rule 3 above says.
Commas between keywords work as well as `;`.

**Your answers of 2026-10-24 are in taxonomy 1.2.0** (`v1-e32-t09`):
* nine mechanisms of single payer, as its children;
* thirteen other affs, with the ids you wrote in `aff_named`, such as `public-option-aff`.

A child's id is its mechanism name in kebab case plus `-aff`, such as `global-budgets-aff`. Each
label is your mechanism name in sentence case, because the configuration check reads a capital
after the first word as a person's name. Each position has your keywords and no alias. A cluster
you marked `none` gets no position.

### The resolutional plan

Every plan says "national health insurance", so `nhi-aff` has no keywords. Instead, a plan text with a
federal actor that names no aff names `nhi-aff` when every word of it is either:
* an English joining word (`the`, `of`, `in` and the like);
* one of the topic's **frame words**: those in at least 80% of the sheet's plan texts;
* one of its **resolutional words**: those of the clusters you marked `nhi-aff`.

`nhi-aff` is the least specific aff: when a file's plan texts, a round's files or a team's rounds name
it and exactly one other aff, they count as that other aff, and `nhi-aff` never makes a conflict.

A plan text with one other word stays unnamed. A text that writes `USFG` is an example, because
`usfg` is in neither list. Both lists are in `config/landscape/plan_texts/<topic id>.yaml`, one
lowercase word each. Adding a word is a configuration edit like an alias: `uv run pytest tests/config`
checks it, and the next run reads every affirmative file again. The words come from teams' plan
texts, so the check refuses one shaped like a team code or naming a school, as it does for an alias.

## CP texts, alternatives, roles of the ballot and overviews

The report quotes each CP's and each K's texts word for word, and counts each position's overviews.
They are the teams' own analytic words, read from each file's paragraphs, so the store's cards do not
hold most of them. A text belongs to the position its section is placed under: the nearest heading over
its label that an alias or your decision places, as a card is placed. A label under `1NC` or `OFF`, or
under headings that place nothing, is counted and never placed by a guess, so an alias or a decision you
add for such a heading places its texts too.

* **A CP text** is the paragraph a label holds or opens: `Text:`, `CP Text:`, `Counterplan:`, or a
  `Text` or `CP Text` heading over it. It holds `should`. Most teams write it with no label, so the
  first analytic with `should` in a block placed under a CP is its text too, when an **actor** is among
  the at most 12 words before its `should`: "The fifty states should ..." is a text, and "Our counter
  interpretation is that we should ..." is not.
* **An alternative** is a tag or analytic opening `The alternative is`, `The alt is` or `Our alternative
  is`, or the one under an `Alt` or `Alternative` heading. `Alt causes`, `Alt fails` and `Perm do the
  alt` answer an alternative, and are left out.
* **A role of the ballot** is under a `Role of the ballot`, `ROB`, `Role of the judge` or `ROJ` heading,
  or opens `The role of the ballot is`. A `Ballot` heading on its own is left out: it also heads
  ballot-PIK and presumption blocks.
* **An overview** is a heading `Overview`, `O/V`, `OV` or `OVW`, alone or with other words (`Impact
  overview`). Overviews are counted, never quoted: the data-use policy does not list them, and you
  decided on 2026-10-24 to keep it so.

**A CP text is shown whole** (since 2026-11-01): a text ending in a colon ("The fifty states
should:") is shown with the planks it lists ([below](#a-cps-planks)), and a text that stops with no full
stop, on a word or a dash, with the analytics right after it, up to the first card, heading or paragraph
that is not an analytic. That second shape is a plank list written without its colon ("The fifty states
should" and then "- Expand ..." and "- Fund ..."). Each line is a paragraph of the file, on a row of its
own under the text's rank in report.md. Nothing is joined across a heading or a card, and a text with no
actor is shown alone, as its list planks would be.

Each CP and K shows its 3 texts the most teams read, then how many more texts and teams there are.
Texts worded alike are one text, and a text naming a school of the caselist is withheld and counted. A CP
text is one text with every copy that opens with the same words, and its teams are all the teams reading
that opening. It shows the whole text, planks included, that the most of those teams read word for word,
and when its planks are read by fewer of them, the row says so: "12 (1 with these planks)". A whole text
naming a school in any line is passed over for the next one.

### A CP's planks

An advantage CP is a set of planks, each solving one of the aff's advantages, and a States CP often has
several too. The report's "Counterplan planks" section, after the CP texts in its negative part, shows
each CP's planks, as you ruled on 2026-10-25:

* **A list.** A CP text ending in a colon ("The fifty states should:") lists its planks in the
  paragraphs after it, up to the first card or heading. Each is an analytic or a plain paragraph of at
  most 60 words. Word's list numbers are not in the text, so the place is what makes them planks. A
  list plank names no actor itself, so it shows only when its CP text has one.
* **Separate planks.** Later in the CP text's block, another `should` analytic with an actor, or a
  paragraph opening `Plank 2:`, `2.` or `Second,`, is a plank too. The label is no part of its words.
* **What a plank solves.** Every advantage named by:
  * an alias of the advantage in the plank's own words, as whole words;
  * a list paragraph just above it that is only an advantage's alias (`Costs`), which is a label and
    not a plank;
  * or a card under a separate plank whose tag says `solves <alias>` or is an alias.

  A plan is never what a plank solves. A plank naming none is under "not named", never a guess. A card
  saying `solves` with words that are no alias is counted, and its words are never shown.

Each CP's planks are grouped by the advantage they solve. Each group shows its 3 planks the most teams
read, then how many more there are, and "not named" comes last. A plank naming two advantages is under
both, and counted once in the CP's total. Planks are counterplan text under the data-use policy, like
the CP texts above: in report.md only, never beside a school or team code, and a plank naming a school
is withheld and counted. Since one-word aliases (`costs`, `coverage`) name advantages here as well as
headings, the fill's `--quote` run prints how many planks each alias names, so an alias that names too
much shows.

The actors are in `config/landscape/analytic_texts/<topic id>.yaml`, one lowercase phrase each and no
`the` (`fifty states`, `usfg`, `congress`). Adding one is a configuration edit like an alias: `uv run
pytest tests/config` checks it, and the next run reads every file of the topic again, once (551
seconds for hspolicy26's first reading, on 2026-10-24). An edit to a position or a decision of yours
reads them again too, because a text's position is kept with it.

So after an edit to the taxonomy, your decisions or the actors, run the fill on its own first,
`uv run python scripts/read_landscape_texts.py --caselist <caselist>`, then the dry run and the
publish. After a taxonomy bump or a K-aff file edit, also refill the classifications
(`scripts/classify_landscape_positions.py classify`) and the plan texts
(`scripts/assign_landscape_affs.py plan-texts`) first: their caches are keyed on the taxonomy and on
the K-aff file too. A dry run writes no cache, so without the fill first the dry run and the publish would each
read every file again (the PM's ruling of 2026-10-24 on v1-e32-t11's question 4).

## How report.md is laid out

After its header (what the report was built from, and how to read its numbers) and a short contents
list, `report.md` comes in three parts (`v1-e32-t20`, from your read of 2026-10-25):

* **Affirmative**: the affs, advantages and the aff side's other positions, each advantage with its
  impact cards, what each runs through and its link chain, then **Advantages by affirmative** and
  **Kritikal affirmatives**.
* **Negative**: the DAs with their impact cards and link chains, the CPs, Ks and Ts, then the CP texts,
  alternatives and roles of the ballot.
* **Neither side**: positions either side reads, the overviews (counted on both sides), new this week,
  rising and falling, and what the report could not count.

**On the site** each part is a short list (`v1-e39-t43`), and each argument has a page of its own with its
link chain, impacts, framework cards, quoted texts and planks together, wherever `report.md` says them. How
things were counted is closed at the foot of each page. `report.md` itself is not changed: the site finds
each argument by its position id. The reading "5 of 6 teams" is shown when it is exactly the report's share
of teams. When it is not, because a team read the argument on the other side too, the page gives the
report's two numbers instead: "3 teams, share of teams 33.3%".

**What the tables withhold** (`v1-e32-t28`). A tag holding a word of a caselist school or a team code is
left empty in the impact cards, the link chains, `top_cards.csv` and `impact_cards.csv`, its row kept
with its rank, teams and cite, and the header counts the cells per table. A tournament's words are not
withheld: they are often your topic's own words, and without a team code they name no team.

### What each position argues

Under a position's heading, a report says in one line what the position argues (`v1-e32-t69`):

```text
What it argues: The plan sets off lawsuits that clog the courts and delay other rulings.
```

**The sentence is the platform's own.** It is the position's `description`, which you approved, from the
taxonomy version the report was counted with. It describes the kind of argument, not one team's version
of it: a team may read the position with another link or another impact. No model writes it, and nothing
in it is quoted from a team's file.

Where it is:

* **`report.md`**, once for each position, under the first heading the position has: its impact block (an
  advantage or a DA), its place in **Advantages by affirmative** (an aff or a mechanism), or its quoted
  texts or planks (a CP or a K). Table rows do not carry it, so a position that has only a row, such as a
  topicality or theory argument, a contention or a framework, has no line in the report.
* **The position's page in the school view**, at the top, for every position a team read.

A position with no description has no line. The line shows from the first weekly report made after the
weekly run's image holds `v1-e32-t69`. A report already published is not made again for it.

**Writing one.** Write for a debater who has never seen this file: say what the argument claims, not what
the position is for or how cards are filed under it. **The name check reads every one of these lines**, in
the report and in the school view, and no line is exempt. If a sentence holds a word that is also a
school's name, a team code or a tournament of the caselist, that week's report is held. Follow the
runbook's [held-week steps](../runbooks/landscape-report-from-the-cloud-run.md): read each hit in your
terminal, and accept it only if it names no team. If it does name one, reword the sentence. A new wording
is yours to approve, and is a taxonomy change like any other ([a patch bump](#bump-taxonomy_version)).

**Expect the first Policy report with these lines to be held.** On 2026-12-26 a count over the newest reports
found 4 of hspolicy26's new lines holding such a word, and none of hsld26's. Once accepted, the same lines do
not hold a later week.

### A position's AI summary, and how to take one down

Under *What it argues*, a position's page in the school view may hold one or two sentences a model wrote
from what teams disclosed (`v1-e32-t70`):

```text
Written by AI from what teams disclosed. Check the files. Teams say the plan sets off lawsuits that clog the courts.
```

It is in `schools.md` alone, never in `report.md` or a CSV. **None is shown until you have read 20 and
passed them**: the model has to get 18 right, invent nothing and name no one.

**To take a wrong summary down**, add the position to `left_out` in
[`config/landscape/position_summaries.yaml`](../../config/landscape/position_summaries.yaml), with a
reason that names no team, school or person:

```yaml
left_out:
  - position: bike-lanes-da
    reason: It says the lanes help shops, and teams say they hurt them.
```

`position` takes one position's id. A `topic` and a `kind` together take every position of that kind on that topic.
Then [check your edit](#check-your-edit). The next report prints that position without its summary, and no
model is asked about it again. This file is not a taxonomy: **don't bump `taxonomy_version`**, and no card
goes to a model again because of it. A report already published keeps the summary until it is made again, so
if it can't wait for the next one, tell the PM. To allow a summary again, delete the entry.

**Why a position may have none:**

* It is on the list. Policy's affs, `generic-k` and `generic-theory` are, by the PM's ruling of 2026-12-30.
* Too little is disclosed. It takes two teams, three different tags, and one tag that two teams read.
* The model said the tags don't support a true sentence, or its answer failed a check in code twice.
* The summary held a school's, a team's or a tournament's name, or a word that is also one. It is dropped,
  and nobody can accept it.
* What it was written from is gone, after a removal for example.

**What the checks can't catch** is a sentence made of the right words that says the reverse of what teams
argue. Only a person who reads the tags finds that, so tell the team the label means what it says.

### Cards sorted by AI

Most cards carry no label: on hspolicy26 a team labelled 17% of the cards under DAs and advantages, and on
hsld26 4%. For a card no team labelled, a model can choose the part it plays from its tag (`v1-e32-t76`).
Wherever the report shows such a card in a role, it says so:

```text
| Uniqueness (Sorted by AI) | 6 | Bike lanes are spreading now | Vale 24 |
* Rank 2: Fewer parking spots empty the shops (internal link, Sorted by AI)
```

`impact_cards.csv` then has two more columns, `sorted_by` and `internal_link_sorted_by`, which hold `ai` beside
such a card. The line under a link chain reads "No card found" in place of "No labelled card".

* **A team's label always wins.** When any team labelled a card, no model is asked. The role most teams gave
  it counts for every team that read it, with no mark. If two roles tie, the card stays as each team filed it.
* **The model is asked about the 40 most-read such cards of each position**, and sees the tag, the headings
  between it and the position's, and the tags just before and after it. It never sees the evidence or the cite.
* **It may also say** that a card answers the argument, replies to an answer, or is unclear, or that it is
  guessing. Such a card fills no place.
* **The tag shown is the one the model was asked about.**

**It is off for both events until your picks pass a model.** You sort 60 cards on a page before seeing what the
model said, and 60 more if the first score is close. An event where under 75% of the model's answers are right stays
off by itself. [`config/landscape/card_roles.yaml`](../../config/landscape/card_roles.yaml) holds the switch for each
event; to turn one off, set it back to `null`, and the next report of that event is as it was. This file is not a
taxonomy: **don't bump `taxonomy_version`**.

**To correct one card**, ask the team to label it: a heading such as `Link` over it is enough, and the next
report follows it.

## Who reads each position: the school view

Beside the report, each run writes the school view, `schools.md` and `schools.csv`, which name schools
and team codes exactly as disclosed and nothing else. `schools.md` lists them twice: **By school**, each
team's positions on each side, and **By position**, the negative's DAs, CPs, Ks and Ts and then the
affirmative side's positions, each with every team that read it, its side and its rounds, most rounds
first. In both lists each team links to its public openCaselist page, where its disclosures are, in a
**Team page** column that reads the same for a team in either list; `schools.csv` has the same link in
its `team_page` column. The link is built from the caselist, the school and the team code
alone, as the student search's card page builds it, so a team whose school or team code is not one word
of the page's address (a school with a space in it, say) has no link, and the view's **Team pages** row
counts them. On hspolicy26 through 2026-10-20, all 475 team codes at 155 schools had one.

**Round by round** (`v1-e32-t54`, policy 1.23). Under each school's table, `schools.md` lists the
school's teams, each with a link to its openCaselist page, or a note that it has none, and a link to its
rounds (`v1-e32-t57`): the table has no team page column of its own. Each team's rounds are under a
heading of its own, which the pilot shows as the team's page, one click from the school's:
`/landscape/<caselist>/schools/<school>/<team>`. A team's page lists its rounds under each of its
positions: first the positions the team reads, in the table's order,
then those it only answers, marked *(answers only)*. Each line is one round, newest snapshot first,
then by tournament and by round, latest first (elimination rounds before prelims, a higher prelim
before a lower one, a label the platform does not recognise after those it does). A line gives the
tournament and the round exactly as the team's filename gave them, the round's side, and `reads`, or
`AT` where the round's file answers the position. *One file for N rounds* marks a round whose file
holding the position the team disclosed for N of its rounds: a team that discloses one file for every
round of a tournament shows that file under each of them, so the mark says those lines may be one file
disclosed again rather than N rounds that each read it. `school_rounds.csv` holds the same lines, one
row each, with the round's first-seen snapshot and the count in `rounds_in_file`; `schools.csv` is
unchanged. No line holds a tag, cite or any other text of a card.

**The page budget** (`v1-e32-t57`). Every report measures each page the pilot cuts from `schools.md`
against ADR-0019's 153,600 bytes: the front page, each school, each team and each position; and, since
`v1-e39-t43`, each part's list and each argument's page it cuts from `report.md`. Its
`PAGES:` line says none reaches it, or names each that does; a page over it is published all the same,
and the runbook's dry run is where the operator stops and asks the PM. The largest school page today
is about 42 KB; at the size projected for the season's last snapshot, the school page and the largest
team's page are each about half the budget. A position whose page would pass 115,200 bytes, three
quarters of the budget, is on several pages (`v1-e32-t71`): each says which it is (*Page 2 of 3*) and
links to the ones before and after, the first gives the count of teams, and every team is on exactly one.
Teams stay in order of rounds, and a page ends between two schools.

The report itself, `report.md` and its CSVs, names no school or team, no tournament and no round, and
carries no link out of the page: report.md's contents list links only to its own headings. The view
stays on this machine, in the private bucket and on the pilot's landscape pages for the team's
signed-in members, like the report.

## Scenarios and link chains

Under each DA's and advantage's impact cards, the report shows what each impact runs through, and
beside them the position's **link chain**: its most-read card for each role. Both come only from what a
team wrote down, under the heading that places the card (`Midterms DA`), so nothing is guessed:

* **A role** is a heading under the position, or the first words of the card's tag: uniqueness (`U`,
  `UQ`, `Uniqueness`; `U` only at the start of a heading, never in a tag, where it is nearly always
  `U.S.`), link (`Link`, `Links`, `L`, a tag opening `The link`; never an answer: not `Link turn`, `The
  link turns`, `No link`, `Link defense` or `Links are non-unique`), internal link (`Internal link`, `Internal`, `IL`, `I/L`), impact (the impact cards'
  rule, and for an advantage a `Harms` or `Harm` heading), and for an advantage inherency and solvency.
  An `AT:` heading, or a heading naming two roles, labels none. The roles with no card are one line under
  the table: "No labelled card: uniqueness, link." When no role has one, the line stands alone.
* **A framework card is not an impact** (`v1-e32-t75`). A card that says how to compare impacts, or which
  ethics to judge by, sits under an advantage because the team filed it there. It has its own row,
  `Framework`, last in the impact table: the most-read one under the position. It has no rank, fills no
  role in the link chain and is not in `impact_cards.csv`. It still counts in the position's teams and is
  still in `top_cards.csv`. The tag is what says so, anywhere in it:
    * an ethics word: `util`, `utilitarian`, `utilitarianism`, `consequentialism`, `consequentialist`,
      `deontology`, `deontological`, `moral uncertainty` or `longtermist`;
    * `extinction`, `existential risk`, `existential threat`, `x-risk` or `future generations`, then
      `outweighs`, `first`, `comes first` or `goes first`, singular or plural;
    * `magnitude first`, `probability first`, `every framework` or `any framework`.

  A tag that weighs the position's own impact, such as `Warming outweighs`, stays an impact card. So does
  any card under a team's own Impact heading, whatever its tag says.
* **A card sorted by AI** is one no team labelled, whose role a model chose ([below](#cards-sorted-by-ai)).
  None is shown until you have accepted the model for that event.
* **Harms is an advantage's impact.** Policy debate no longer says "Harms": debaters call that part of an
  advantage its impact (the coach's word, 2026-10-27). So the report has no Harms row. A harms heading
  under an advantage labels its cards as the advantage's impact, and they are counted in its impact
  cards, its link chain's Impact row and `impact_cards.csv`, ranked with the cards labelled `Impact`.
  A DA's harms heading labels nothing.
* **A scenario** is a heading under the position: `Scenario 1: Dome`, a named heading such as `Dome`, or
  the words beside an impact or internal-link label (`Dome impact`, or under an advantage `Dome harms`).
  A name is shown only when two or more teams use it under the position, and never when it holds a word
  of a caselist school or team code. `Dome` and `Golden dome` are two names until your scenario list
  for the position merges them ([below](#your-scenario-lists)).
* **The internal link** under an impact card is the nearest card above it, under the same position
  heading, that a heading or its tag labels an internal link. **The link** is found the same way: the
  nearest card above it labelled a link.

**What each impact runs through** names an impact card's rank by the first of these it has, and says in
brackets where the name came from, so you can judge it:

1. `(scenario)`: its scenario name, yours where your list covers the position;
2. `(internal link)`: its labelled internal link's tag;
3. `(link)`: its labelled link's tag. The internal link comes first, as the step nearest the impact;
4. `(card above)`: the tag of the card directly above it in its block, when that card is no impact card
   and no framework card. It is only the card that stands just before the impact, and may not be its link.

```text
* Rank 1: Golden dome (scenario)
* Rank 2: Deficits spike interest rates (internal link)
* Rank 3: Tax hikes crush investment (link)
```

A rank none of these names is left out, since the table above already shows its tag, and the block is left
out when nothing names any rank. A link or a card above holding a word of a caselist school or team code is
withheld like a scenario name, and the next source names the rank.

Each kind says how many of its documents carry no scenario heading and no role label, how many ranks
each source names and how many are left out, and how many scenario names and tags were withheld. On
hspolicy26 (through 2026-10-27) the card above names 41 of 92 ranks, a link 13, a scenario 9 and an
internal link 4, and 25 are left out. A team that labels its blocks is what fills the scenario, internal
link and link; most 1AC advantages carry no label at all. A link names a rank only where a team put a
labelled link card above the impact under the same DA heading, and none names an advantage's.

### Your scenario lists

A DA or advantage may carry your list of its scenarios (`v1-e32-t22`). Where it does, the report names
that position's scenarios with your names and nothing else; a position with no list keeps the rule
above. Taxonomy 1.4.0 seeds a list on each DA and advantage where two or more teams used the same
heading words on hspolicy26 (through 2026-10-20), one entry per set of words, with the teams and
documents beside each as a comment:

```yaml
  - id: midterms-da
    ...
    scenarios:
      - {name: dome, forms: [dome]}                     # 15 teams (32 documents)
      - {name: golden dome, forms: [golden dome]}       # 5 teams (7 documents)
      - {name: too early, forms: [too early]}           # 2 teams (2 documents)
    not_scenarios: []
```

* **`name`** is what the report prints. **`forms`** are the heading words it is filed under, written as
  the report reads them: lowercase words, the words of a `Scenario 1: Dome` heading after its number, a
  named heading such as `Golden dome`, or the words beside an impact label (`Dome impact` is `dome`).
* **Merge** forms that are one scenario under one name. The report then counts the teams of every form
  together, so two forms one team each can show as a scenario two teams read:
  `- {name: Golden dome, forms: [dome, golden dome]}`.
* **Rename** by changing `name`, in the words a debater uses. Unlike a label, a name may carry capitals
  after its first word, for a proper noun: `War with China`. A name shaped like a team code (`QX dome`,
  `RiOs`) or holding a school word is still refused.
* **Drop** heading words that are no scenario (an answer filed without a marker, such as `too early`) by
  moving the form from `scenarios` to `not_scenarios`: `not_scenarios: [too early]`. A heading of those
  words then counts as no scenario heading at all, and names nothing.
* **Words not on the list show no scenario** for a position that has one. A new name teams start using
  after the seed shows nothing until you add it. The operator's dry run counts, per kind, the words two
  or more teams use under a position with a list that its list does not hold: when that count is above
  zero, it is time to look at the lists again. The words themselves are never printed.
* **Never write** a school or a team code in a name or a form: the report withholds a name holding one
  anyway, and counts it. Avoid a tournament's name too, though the report no longer withholds its words.
  Never change or remove an `id`. A form is listed once per position, and a name once.
* **A list edit moves counts,** so once the file's version is released it comes with a minor bump
  ([Bump `taxonomy_version`](#bump-taxonomy_version)); 1.4.0 is not released yet, so the seed's edit needs
  none. Check it with `uv run pytest tests/config`.

## The review queue and your decisions

Each run writes a review queue: the headings that cards nothing placed sit under, one row each, with
how many documents, teams and cards are under it and up to three candidate positions (positions
whose aliases share a word with it). It holds headings teams wrote, so it is kept on the Mac that
holds the store, at `~/.debate-research/dev/landscape/review/<caselist>/<topic id>-review-queue.csv`,
never in the repository. A heading fewer than two teams used is left out of it.

Your first pass over the Policy queue happens before the first `debate-research landscape report`
run (`v1-e32-t05`), which applies your decisions, so the first report counts with them.

**The order and the suggestion.** When a local model has been trained for the caselist, the queue
comes ordered by how sure that model is about the cards under each heading, surest first, and has a
`suggested_position` column before `decision`. The model reads only the cards' tags and the headings
that place nothing, and it places nothing: the report counts exactly what it would without it. Its
order is the useful part: on the 47 cards you labelled for it in October, its guess was right 13
times of 24 at or above its threshold, 4 of 17 just below it, and never far below it. So its position
is shown only at or above the threshold, as a suggestion you accept by copying it into `decision` or
override with your own, and even there it is wrong about half the time. Below the threshold the
column is blank, because the guess is usually wrong there; the row's place in the order is all it
tells you. Headings it knows nothing about come last, in the usual order. The run prints one line on
the order: by the model, or the usual order and why (no model trained yet, the taxonomy changed since,
or a removal reached a file it was trained on).

To decide, copy the CSV somewhere outside the repository, open it in a spreadsheet and fill the last
column, `decision`, for the rows you want to settle:

| Write in `decision` | When |
|---|---|
| A position id, e.g. `pharma-da` | The heading names that position. Every card under it counts there next run |
| `none` | The heading names no position: a block label such as `link`, `impact` or `solvency`. It stops coming back to the queue, and cards under it still count under a heading above it. It still labels their role in the link chain below, and never names a scenario |
| Nothing | You have not decided. The row comes back next run |

Then the operator applies the file in two steps. The first refuses an id the taxonomy does not have,
reads the caselist's store as it stood at the newest snapshot, and prints what each decision that
changes the rules does to its cards. It writes nothing:

```bash
uv run python scripts/classify_landscape_positions.py apply-decisions --topic policy-2026-27-nhi --caselist hspolicy26 --decisions ~/Documents/debate/landscape-review/policy-2026-27-nhi-decisions.csv
```

It ends with `Dry run: nothing written.` Read the summary above that line first. Each changed decision
gets one line: the heading, what decided it before and what it names now, and how many cards go where:

* to the position the decision names;
* under a heading above, to the same position or another;
* to their tag keyword alone, which is under the review threshold, so to the queue;
* to the queue;
* decided, because every heading over them is now ruled none.

Stop if a line moves more cards than you expected, or moves them where you did not mean them to go.
Otherwise run it again with `--execute`, which prints the same summary and then writes
`config/landscape/overrides/<topic id>.yaml`:

```bash
uv run python scripts/classify_landscape_positions.py apply-decisions --topic policy-2026-27-nhi --caselist hspolicy26 --decisions ~/Documents/debate/landscape-review/policy-2026-27-nhi-decisions.csv --execute
```

A decision that names the position an alias of the heading already places it under is counted
unchanged and written nowhere. The overrides file holds corrections, not confirmations. One heading
has one decision: when its reading row and its answer row are given different ones, the file is
refused.

The overrides file is checked like a taxonomy file (`uv run pytest tests/config`), including for team
codes and school names, since a decision copies a heading teams wrote into the repository. A heading
that names a school or a team, by any form, gets no decision: leave it blank. A decision changes
counts from the next run without a `taxonomy_version` bump.

### Correcting a placement

The queue lists only the headings nothing placed. A heading an alias placed wrongly, or one you ruled
on earlier and now see differently, is in the **placements listing**. Each run writes it beside the
queue, at `~/.debate-research/dev/landscape/review/<caselist>/<topic id>-placements.csv`. Like the
queue, it holds headings teams wrote, so it stays on the Mac and out of the repository. It has the
queue's columns and four more:

| Column | What it says |
|---|---|
| `placed_by` | `alias` (a taxonomy alias places the heading), `override` (your decision does), or `none` (you ruled it names no position) |
| `position` | The position the heading places its cards under; blank for `none` |
| `cards_inherited` | Of `cards`, those it places from further up: the heading over them names nothing, so this one decides |
| `cards_tag_names_another` | Of `cards`, those whose tag holds a keyword of another position (not the row's own, nor its parent or children) |

For a `none` row, `cards` counts the cards under it that no nearer heading places: the ones a position
written there would move. The rows with a position come first, most cards first, then the `none`
rows. At hspolicy26's 2026-11-03 snapshot the listing had 337 rows, and its 100 largest held 89% of
the placed cards, so read from the top. Sorting the sheet by `position` lets you check one position's headings together.

**A heading right as a heading but wrong for some of its cards.** `cards_tag_names_another` is how you
find one: a row where it is high has cards whose tags argue something else. A decision applies to
every card under a heading, so it cannot move just those cards. If you find such a heading, tell the
PM; correcting single cards is a later task if it is needed.

To correct a row, write in its `decision` and apply the file as above:

| Write in `decision` | What happens from the next run |
|---|---|
| Another position id | Every card the heading places moves there. Your decision is read before any alias, so it wins over the taxonomy's own alias for that heading |
| `none` | The heading is passed over, as any heading ruled none is. Each card under it goes to a heading further up if one names a position, otherwise to its tag keyword or the queue, or is decided when every heading over it is ruled none. On a large alias heading that sends most of its cards to the queue: run the first step and read its line before `--execute` |
| The row's own `position` | Nothing: you have confirmed it, and nothing is written |
| Nothing | Nothing changes |

## Your labelled sample of cards

The model stage is measured against cards you labelled by hand: a sample of 60 unplaced cards, in a CSV
kept outside the repository (`~/Documents/debate/landscape-review/policy-2026-27-nhi-coach-sample-labelled.csv`
for the Policy topic). `debate-research landscape evaluate` reads two of its columns, and a third when
it is there:

| Column | What you write |
|---|---|
| `sample_row` | Already filled: the card's row number. Leave it as it is |
| `position` | The position id the card argues, `at:` and the id for a card that answers a position (`at:politics-da`), `none` for a card that argues no position, or `unsure` or nothing for a card you will not label. Only a position id, with or without `at:`, or `none` is scored |
| `also` | Optional. A second position id you accept for the card, when it fits two positions equally well, written the same way. An answer naming either is scored right |

**Reading or answering (since `v1-e32-t46`).** A plain id says the card reads the position: it makes the
position's own argument. `at:<id>` says it answers it: the other side reads it against the position, as a
card in an affirmative file answering the politics DA does. `AT:` works as well as `at:`, and a space after
the colon is ignored; `at:none`, or `at:` with no id, is refused. The model is asked the same question, and
an answer naming your position with the other stance is scored wrong (`wrong_stance` in the breakdown). A
placement is scored as answering when the model says so, or when its file was disclosed only by the side
opposite the position's, which is how the report counts it too.

A second label is a position id of the taxonomy, never `none`, and never the same as the row's
`position` in both id and stance. The same id with the other stance (`politics-da` and `at:politics-da`)
says you accept either stance. A card labelled `none` takes none, since an answer naming any position is wrong for it. A
row you mark `unsure` or leave blank is not scored, so its `also` is not read. A sample without the
`also` column scores exactly as before. The breakdown counts how many cards were scored right on their
second label, and its table of label against answer stays on the first.

To check the file after an edit, without asking the model anything or reading any card, the operator
runs this in a checkout on the Mac that holds the store. It takes a few seconds:

```bash
uv run debate-research --json landscape evaluate --caselist hspolicy26 --snapshot 2026-10-20 --sample ~/Documents/debate/landscape-review/policy-2026-27-nhi-coach-sample-labelled.csv --sample-rows ~/.debate-research/dev/landscape/local-classifier/hspolicy26/policy-2026-27-nhi-coach-sample.jsonl --check-sample
```

It prints the labelled rows by the kind of their position, by their stance (`by_stance`, answers and
reads), and the second labels by their kind: counts only. A label the taxonomy does not have, or a second label that breaks the rules above, is refused
with `EVALUATION_REFUSED` and the row number.

## Seeding a new taxonomy

A taxonomy is seeded, not invented. For a new topic, the operator runs the seeding script over the
caselist's parsed store, on the Mac that holds it. It reads only, takes under a minute for a whole
Policy season, and writes a CSV of normalized headings with their document and team counts and a
suggested position for each, leaving out every heading fewer than two teams used. The CSV holds real
headings, so it lives outside the repository (the script refuses a path inside it) and is never
committed.

The topic must be in `topics.yaml` first, with its range for the caselist. Then, from the
repository, check that no `DEBATE_` override is set and no caselist pull is running; the first
command prints nothing when both are true:

```bash
env | grep '^DEBATE_'; pgrep -fl 'debate-research( --json)? caselist pull'
```

```bash
uv run python scripts/seed_landscape_taxonomy.py candidates --topic policy-2026-27-nhi --out ~/Documents/debate/landscape-seed/policy-2026-27-nhi-candidates.csv
```

Its last line names how many sources it read and how many candidate rows it wrote, and both must be
above zero. A run that reads no source, or writes no candidate, says `FAILED` and writes nothing.
With a draft taxonomy committed, the review sheet sets each position beside the counts behind its
aliases, then lists the headings most teams use that no position claims:

```bash
uv run python scripts/seed_landscape_taxonomy.py review --topic policy-2026-27-nhi --candidates ~/Documents/debate/landscape-seed/policy-2026-27-nhi-candidates.csv --out ~/Documents/debate/landscape-seed/policy-2026-27-nhi-review.md
```

In the sheet, `aff` and `neg` are the sides the teams disclosed the files on, not the side that reads
the position: an aff file's block answering a DA is titled with the DA and counts as aff.
