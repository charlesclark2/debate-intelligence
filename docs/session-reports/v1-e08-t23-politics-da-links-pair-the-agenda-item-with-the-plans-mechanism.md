# Session report: v1-e08-t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism

| | |
|---|---|
| Task | `v1-e08-t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism` — A politics DA's link queries pair the DA's agenda item with the plan's mechanism |
| Spec | [`plan_specs/v1/e08-research-workflows/t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism.yaml`](../../plan_specs/v1/e08-research-workflows/t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism.yaml) |
| Epic / release | `v1-e08-research-workflows` / `v1.4` |
| Branch | `task/v1-e08-t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism` |
| Session status | IN PROGRESS: the proposal waits for the PM's ruling; no code yet <!-- COMPLETE / PARTIAL / BLOCKED --> |

## Summary

**Waiting for the PM's ruling (ac1).** The proposal is below and the questions are in
[Questions for the PM](#questions-for-the-pm). No code has been written. The coach's template review
follows the ruling.

What the proposal recommends:
- **A new option, `--agenda "<bill>"`.** It sets the taxonomy's existing `{bill}` variable, the same
  one `--var bill=` sets today. Only an argument whose templates name `{bill}` takes it, which today
  means only the politics DA. A topic preset may not name a default agenda item.
- **One new agenda-item template,** crossed with the same five subjects as v1-e08-t16's crossing.
  Its five queries are asked right after the coach's seven reviewed queries.
- **The count stays under the cap of 42.** The NHI politics DA link search asks 42 queries with an
  agenda item and 37 without. Both are two OpenAlex requests a page.
- **A search with no agenda item says so.** The footer says its link queries are generic, and the
  JSON carries `"generic_links": true`.

**Two things in the spec need the PM's word:**
- ac2 says "every politics DA link query carries" the agenda item. Under this design only the five
  agenda-item queries do (question 7).
- ac3 compares against v1-e08-t14's 6 of 19. The brief compares against v1-e08-t16's 11 of 19
  (question 8).

## Plan nodes

| Node | Status | Notes |
|---|---|---|
| `politics-da-links-pair-the-agenda-item-w`: Agenda item in the link | Not started | Proposal committed; waiting for the PM's ruling, then the coach's template review |

## Acceptance criteria

| Criterion | Status | Evidence (command → result) |
|---|---|---|
| ac1: the proposal is ruled on by the PM and the coach has reviewed the new templates (operator) before they are used | NOT RUN | The proposal is below, with no code. It waits for the ruling, then the coach's review. |
| ac2: with an agenda item every politics DA link query carries it and the plan's mechanism, and without one the search says its link queries are generic, by tests on fixtures shown failing first | NOT RUN | After the ruling. See question 7 on the wording. |
| ac3: the operator repeats the Policy search with a real agenda item and the coach labels it blind; the PM records nDCG@10 and the relevant count against v1-e08-t14's (6 of 19) (operator) | NOT RUN | After the merge. The draft blocks are under [Operator follow-ups](#operator-follow-ups). |
| Node: `uv run pytest packages/debate_core/tests packages/debate_cli/tests -k "politics or agenda"` | NOT RUN | After the ruling |

## Proposal for the PM's ruling

**What I read and measured, all offline:**
- v1-e08-t14's and v1-e08-t16's reports, including t16's section 4 and its follow-up for this task;
- v1-e08-t20's report, which found OpenAlex's real limit (1,500 characters of `search=`);
- `config/argument_taxonomy.yaml` 1.6.0 and its NHI preset;
- `domain/argument_taxonomy.py`, `application/query_expansion.py`, the `search` command and its
  presenter, `integrations/discovery/openalex.py`, and the search smoke test.

**How I measured.** The script is in the session scratchpad, not committed. It builds today's 37
queries with the real `expand_with_templates`, renders the candidate agenda-item queries the same
way, and splits each set with the real `works_requests`. No request is sent. On today's 37 it gives
`[24, 13]` with a first request of 1,473 characters, which is the figure t20's pin holds.

The bill names in the measurements are invented, at three lengths:
- 9 characters, like a bill number;
- 24 characters, a short act's name;
- 45 characters, a long act's name.

No real bill, school, team or debater is named anywhere in this proposal.

### What is there today

- **`{bill}` is already a taxonomy variable.** It is "the agenda item a politics DA says the plan
  trades off with ... which only the request can give". The politics DA's uniqueness, internal-link
  and impact templates name it, and `--var bill=...` fills it.
- **No link template names `{bill}`.** v1-e08-t16's loader refuses `{bill}` in a crossed template.
  So a bill changes nothing in a link search today. I checked this: the NHI politics DA link search
  asks 37 queries with `--var bill=` and 37 without.
- **The cap's reason has changed.** `MAX_QUERIES_PER_SEARCH = 42` was set for one OpenAlex request
  a page. Since t20, OpenAlex's binding limit is 1,500 characters of search, so today's 37 are
  already two requests a page. The PM's ruling on t20 kept 42 as a cap on queries and asked for its
  docstring to be restated. That has not been done yet (question 6).

### 1. The option

**`--agenda "<bill>"`**: a bill's public name or number as the debater types it, for example
`--agenda "H.R. 1234"`.
- **It sets `{bill}`,** the same variable `--var bill=` sets. The variable is not new, so every
  `{bill}` template of the politics DA's other needs fills from it too, as `--var bill=` does today.
- **Giving both `--agenda` and `--var bill=` exits 2,** naming both.
- **An argument whose templates never name `{bill}` refuses it with exit 2.** This is the agenda
  item however it is given. Today only the politics DA names `{bill}` (and its aliases `ptx`,
  `politics`, `ptx-da`). The message: "midterms-da takes no agenda item; only an argument whose
  templates name {bill} does: politics-da". The rule reads the taxonomy, not the argument's name, so
  a future DA whose coach-reviewed templates name `{bill}` takes one with no code change.
- **A topic preset may not name a default agenda item.** The loader refuses a preset whose
  `variables` set `bill`. Today nothing refuses it, but no preset sets it. The reasons:
  - the variable's own description says only the request can give it;
  - each politics DA turns on its own agenda item, so one topic has many;
  - the agenda changes week to week, and a value written into the versioned, coach-reviewed taxonomy
    would go stale quietly.

**A search with no agenda item says so.** The statement is decided in `debate_core`, where the
taxonomy is.
- **When it applies:** a link search of an argument that takes an agenda item, where none of the
  search's queries names one. That covers:
  - no `--agenda`, with or without a topic;
  - `--agenda` on a topic that has no agenda-item templates;
  - `--agenda` with no `--topic`.
- **The footer** gets one line, under the "Expanded for politics-da / link" line. Without an agenda
  item:
  `Link queries are generic: no agenda item. Give the bill with --agenda to pair it with the plan's mechanisms.`
  With an agenda item that nothing pairs:
  `Link queries are generic: no topic with plan mechanisms pairs the agenda item; give --topic.`
- **The JSON:** `expansion.generic_links: true`. The field is left out when it is false, so every
  other search's JSON and stored record are unchanged.

**What the stored field costs** (question 1 B is the alternative without it):
- `packages/debate_core/schemas/search.schema.json` is regenerated (`scripts/export_schemas.py`).
- An older build reading a search this build stored refuses the new key, because `DomainModel` is
  `extra="forbid"`. Searches are stored in the local SQLite store only, so this matters only after a
  downgrade.

### 2. How the agenda item enters the queries

**Where the templates live: a new list on the topic preset, `agenda_link_templates`.** Each entry
names its DA by `argument` and gives the template's text. It is like t16's crossing-only entries,
except that its template names `{bill}`.
- **No argument entry changes.** `coach_reviewed_1_5_0.yaml` and its guard are untouched.
- **They are new entries**, so no coach-reviewed template changes. A separate list keeps them apart
  from t16's `mechanism_link_templates`, which the loader keeps to `{query}` and `{topic}`.
- **The loader's checks.** An agenda-item template:
  - names `{query}` and `{bill}`, may name `{topic}`, and names nothing else;
  - belongs to a DA whose own templates name `{bill}`;
  - is on a preset that has plan mechanisms;
  - is not listed twice.
- **The cap counts it** (section 3).

**How the queries are built.** Each agenda-item template is crossed with the same five subjects as
t16's crossing: the resolution's words, then each mechanism's phrase. `{query}` is the subject and
`{bill}` the agenda item. Each query ends with "United States" unless it already names it. A query is
recorded as `politics-da/link/policy-2026-27-nhi-agenda-1/single-payer-aff`, so it has the same
shape as t16's ids, and no stored shape changes.

**How this fits with t16's crossing (option A, recommended): added, right after the reviewed queries.**

| Order | With an agenda item | Without one |
|---|---|---|
| 1 | The coach's 7 reviewed queries, unchanged and first | The same |
| 2 | The agenda-item template on the 5 subjects | Skipped, and its ids recorded in `skipped_templates` as any `{bill}` template's are today |
| 3 | t16's 6 crossed templates on the 5 subjects, unchanged | The same: today's 37, in today's order |

**Why the agenda queries come before t16's crossing:** the providers that can't ask every query
reach the early ones first.
- **Crossref** sends queries in order while its pace allows (t16's measure: the first 28, 18 or 9 on
  the polite pool when it answers in 0.5, 1.5 or 2.5 seconds).
  - In places 8 to 12, the five agenda queries are all asked at 0.5 and 1.5 seconds, and 2 of them
    at 2.5 seconds.
  - Placed last, in 38 to 42, Crossref would never ask any of them.
- **OpenAlex's first joined request** carries them too.

**The draft template for the coach** (one, under option A):

`{query} costs political capital {bill}`

This is the agenda-item form of the coach's own crossing wording, `{query} costs political capital
Congress`. "Congress" is dropped because the bill names the fight. On NHI it asks:
- `national health insurance costs political capital <bill> United States`
- `single payer costs political capital <bill> United States`
- `Medicare for All costs political capital <bill> United States`
- `public option costs political capital <bill> United States`
- `Affordable Care Act costs political capital <bill> United States`

Two alternatives the coach may choose instead:
- `{query} partisan fight {bill}`: the agenda-item form of template 2;
- `{query} trades off with {bill}`: the politics DA's own trade-off link.

The review sheet is written after the ruling, with whatever option the PM chooses.

**Other ways it could fit together** (question 2):
- **B. In place of t16's crossing.** With an agenda item, its templates replace t16's 30 crossed
  queries. Every crossed query then names the bill and a subject, and without one the 37 stay as
  they are. This is the nearest to ac2's wording. It drops the generic crossing that gave
  v1-e08-t16's 11 of 19 on the very search that names a bill, so ac3 would no longer be the 37 plus
  five. The coach would review up to 7 templates (42 queries at 7). The agenda-item forms of all six
  crossed templates would be 37 queries.
- **D. Added, with a raised cap.** Two or three agenda-item templates on top of the 37 (section 3).

### 3. Queries per search under the cap of 42

The NHI politics DA link search (`national health insurance --topic policy-2026-27-nhi
--max-results 200`). "Requests a page" is OpenAlex's, measured with `works_requests` for bills of
9, 24 and 45 characters:

| Design | Queries with an agenda item | Requests a page (9 / 24 / 45) | Queries without one |
|---|---|---|---|
| Today (v1-e08-t16) | 37: the bill is ignored | 2 (`[24, 13]`) | 37 |
| **A: one agenda-item template, after the reviewed 7 (recommended)** | **7 + 5 + 30 = 42** | **2 / 2 / 2** | **37, said to be generic** |
| A, placed last instead | 42 | 2 / 2 / 2 (Crossref reaches none of the five) | 37 |
| D: cap raised to 47, two agenda templates | 47 | 2 / 3 / 3 | 37 |
| D: cap raised to 52, three agenda templates | 52 | 3 / 3 / 3 | 37 |
| B: two agenda templates in place of t16's crossing | 7 + 10 = 17 | 1 / 1 / 1 | 37 |
| B: six agenda templates in place of the crossing | 7 + 30 = 37 | 2 / 2 / 3 | 37 |
| B: seven in place of the crossing | 7 + 35 = 42 | 2 / 3 / 3 | 37 |

**What else a query costs:**
- The Federal Register and GovInfo take one request per query: 42 instead of 37. GovInfo's key
  allows 1,000 an hour (`data_gov.py`), so about 23 of these searches an hour instead of 27.
- The search stays PARTIAL on Crossref, as since t16 (the PM's ruling 3A there).
- A typed query of about 100 characters still fits under A: the limit is on the joined search's
  characters, and each request is under 1,500.

**Recommendation: A, staying at 42.** That is the PM's default, and t16's report sized it.
- **The cap needs no change.** The loader counts the politics DA on NHI as 7 + (6 + 1) × 5 = 42,
  exactly at the cap.
- **A raised cap buys little.** Under D, a second agenda-item template costs a third OpenAlex request
  a page for any bill name over about 10 characters. Every extra template is five more queries for
  the Federal Register and GovInfo.

**One cost under every design.** An agenda item with a parenthesis, a double quote, or an upper-case
AND, OR or NOT is asked alone under t20's rule, never joined or rewritten. Under A that is five
requests a page more. I propose to take that cost and not refuse such an agenda item. Refusing it
would mean the application layer reading `openalex.py`'s rule, which the import boundaries keep
apart.

### 4. Other DAs and topics

- **Only the politics DA takes an agenda item,** because only its templates name `{bill}`. The rule
  is in section 1. Every other argument refuses `--agenda` with exit 2 and never shows the generic
  line, so the midterms, economy, spending and federalism DAs, and all four LD DAs, are unchanged.
- **Only the NHI preset gets an agenda-item template.** The LD de-extinction preset has no mechanisms,
  so the loader refuses one there. A future Policy preset gets its own when the coach writes it.
- **The politics DA's other needs are unchanged.** Its uniqueness, internal-link and impact templates
  already name `{bill}`, and `--agenda` fills them as `--var bill=` does. `daily`'s politics preset
  asks uniqueness only, so it is unchanged too.
- **No reason found to widen this.** No other DA's reviewed templates name an agenda item.

### 5. The closing check (ac3)

The operator's blocks are under [Operator follow-ups](#operator-follow-ups). They have the same shape
as t16's, with new file names, and they assume option A. I rewrite them after the ruling if it
differs. They run after the merge, on a dev build that carries this task, with the agenda item the
coach names. The PM records:
- the relevant count;
- nDCG@10 ranked, and in provider order beside it;
- the comparison with t16's 11 of 19 (0.568 ranked, 0.679 in provider order) and t14's 6 of 19
  (question 8).

### 6. What the build would change (after the ruling and the coach's review)

**In this task's packages:**
- **`domain/argument_taxonomy.py`:**
  - `TopicPreset.agenda_link_templates` and its loader checks;
  - the refusal of a preset that sets `bill`;
  - the cap counting agenda-item templates;
  - `MAX_QUERIES_PER_SEARCH`'s docstring restated, as the PM ruled on t20 (question 6).
- **`domain/search.py`:** `SearchExpansion.generic_links`, left out when false.
- **`application/query_expansion.py`:**
  - the agenda-item crossing, after the reviewed queries;
  - the refusal of an agenda item for an argument that takes none;
  - the generic flag;
  - the module docstring.
- **The CLI:**
  - `--agenda`, and the exit-2 refusal of `--agenda` with `--var bill=`, in `commands/search.py`;
  - the footer line in `presenters/search_presenter.py`.
- **`config/argument_taxonomy.yaml`:** 1.6.0 becomes 1.7.0. The NHI preset gets the coach's
  agenda-item template, `coach_reviewed` once he has reviewed it.
- **`docs/guides/landscape-taxonomy.md`:** a preset's agenda-item templates and the agenda item's
  rules.
- **Tests, written first and shown failing against a skeleton** that accepts the new field and
  crosses nothing. Every expected query is written by hand:
  - the 42-query NHI expansion with an agenda item, and the 37 without it;
  - the agenda-item queries in places 8 to 12;
  - the generic flag in each of the three cases in section 1;
  - each loader refusal;
  - the cap with agenda-item templates, at 42 and 43;
  - `--agenda` refused on midterms-da, and refused together with `--var bill=`;
  - the committed preset's template against the coach's text;
  - the requests-a-page pin, with an agenda item, for the three bill lengths: `[23, 19]`, `[22, 20]`
    and `[21, 21]`;
  - the CLI's footer line and JSON field.

  The fixtures' bill names are invented. No test calls a live provider.
- **Mutants, about 20:** the agenda order, skipping without a bill, the generic rule, the cap's
  count, the loader checks, and the refusals.

**Outside the packages, for the PM to accept or refuse (question 5):**
- `packages/debate_core/schemas/search.schema.json`: regenerated for the new field.
- `packages/debate_cli/README.md` (the `search` section): `--agenda` and the generic line. t16's
  deviation 1 set the precedent that this is "the search guide".
- `tests/smoke/test_search_smoke.py`: `--agenda` in the installed build's help, and the offline
  search with and without it (working agreement 5).
- `packages/debate_core/README.md`: the module rows, if their wording changes.

**Not touched:**
- every argument entry and `coach_reviewed_1_5_0.yaml`;
- the ranking (`federated_ranking*.py`, `config/federated_ranking.yaml`), which is v1-e08-t29's;
- every saved search and label sheet;
- `debate_core.integrations`.

## Questions for the PM

```text
v1-e08-t23 proposal (session of 2026-12-02). No code yet. The build starts on your ruling and the
coach's review of the agenda-item template. Full proposal:
docs/session-reports/v1-e08-t23-politics-da-links-pair-the-agenda-item-with-the-plans-mechanism.md

Found first: {bill} is already a taxonomy variable, and --var bill=... fills it, but no link template
names it. t16's loader refuses {bill} in a crossed template, so a bill changes nothing in a link
search today (37 queries with or without it; checked).

1. The option and the generic statement.
   --agenda "<bill name or number>" sets {bill}; --agenda with --var bill= exits 2. An argument whose
   templates never name {bill} refuses an agenda item, however given, with exit 2: today that is all
   but the politics DA. No preset default: the loader refuses a preset that sets bill (the variable
   is the request's alone, each politics DA has its own agenda item, and it changes weekly).
   Without one, a link search of an argument that takes an agenda item says its links are generic:
   a footer line, and in the JSON expansion.generic_links: true (left out when false).
   A. Store generic_links on SearchExpansion (recommended): it is recorded with the search like the
      rest of the expansion. Costs: search.schema.json is regenerated, and an older build reading a
      search stored by this one refuses the key (local SQLite only, so only after a downgrade).
   B. Don't store it: carry it on the search outcome and add it to the JSON at the top level. No
      schema change, but the stored search doesn't say it.

2. How the agenda item enters the queries. A new preset list, agenda_link_templates (DA by
   argument, a text naming {query} and {bill}), crossed with t16's five subjects (the resolution's
   words + 4 mechanisms), "United States" added, ids politics-da/link/policy-2026-27-nhi-agenda-1/
   <subject>. No argument entry or reviewed template changes.
   A. Added: one template, its 5 queries right after the coach's 7 reviewed queries and before t16's
      30 crossed. 42 with an agenda item, today's 37 in today's order without one (recommended).
      Placed there, Crossref asks all 5 at 0.5 s and 1.5 s answers (2 at 2.5 s). Placed last, it
      would ask none.
   B. In place of t16's crossing: with an agenda item, 7 reviewed + k agenda templates x 5 (k up to
      7). Every crossed query names the bill. It drops the generic crossing that gave 11 of 19.
   D. Added with a raised cap: two or three templates, 47 or 52 queries (question 3).
   Draft template for the coach under A: "{query} costs political capital {bill}" (his own crossing
   wording, with the bill in place of "Congress"). Alternatives: "{query} partisan fight {bill}",
   "{query} trades off with {bill}".

3. The cap. Measured with works_requests (OpenAlex requests a page; invented bill names of 9 / 24 /
   45 characters): A 42 -> 2 / 2 / 2; D-47 -> 2 / 3 / 3; D-52 -> 3 / 3 / 3; B with 2 templates
   17 -> 1; B with 6 -> 37 -> 2 / 2 / 3; today's 37 -> 2 ([24, 13], t20's pin). Federal Register and
   GovInfo take one request per query (42; GovInfo's 1,000 an hour is about 23 such searches).
   Recommended: stay at 42 (A fits exactly: 7 + (6 + 1) x 5).

4. Other DAs and topics: only an argument whose templates name {bill} takes an agenda item (the
   politics DA today); only the NHI preset gets an agenda-item template; a preset without mechanisms
   may not list one; the politics DA's other needs fill {bill} as --var bill= does today; daily is
   unchanged (it asks politics uniqueness only). An agenda item with a parenthesis, a double quote or
   an upper-case AND/OR/NOT is asked alone under t20's rule (5 more requests a page); accept, don't
   refuse? (recommended: accept)

5. Files outside constraints.packages: packages/debate_core/schemas/search.schema.json (only under
   1A); packages/debate_cli/README.md's search section (t16's precedent); tests/smoke/
   test_search_smoke.py (--agenda in the installed help, and the offline search with and without it,
   per working agreement 5); packages/debate_core/README.md's module rows. Accept all four?
   (recommended: yes)

6. MAX_QUERIES_PER_SEARCH's docstring still gives t16's reason (one OpenAlex request a page). Your
   t20 review restated it: a cap on queries, about two OpenAlex requests a page at the 1,500-
   character limit. Restate it here, since this task changes the cap's count? (recommended: yes)

7. ac2's wording: "with an agenda item every politics DA link query carries it and the plan's
   mechanism". Under A only the 5 agenda-item queries do. The coach's 7 reviewed queries can't
   without changing them, and t16's 30 don't. Amend ac2 to "every agenda-item link query carries the
   agenda item and the resolution's words or a mechanism, and comes right after the reviewed
   queries"? (recommended under A; under B only the 7 reviewed queries lack it)

8. ac3's baseline: the spec says v1-e08-t14's 6 of 19; your brief says t16's 11 of 19 (0.568 ranked,
   0.679 provider order). Record against both, t16's first, since A adds to t16's search?
   (recommended: yes; amend the spec's ac3 if you want it in the record)

Reply with: e.g. "1A 2A 3 stay 42 4 accept 5 yes 6 yes 7 amend 8 both", or your changes.
```

## Files changed

None yet: the proposal only.

## Deviations from the spec

None yet. Questions 5, 7 and 8 above are the spec points the PM's ruling settles.

## Decisions and assumptions

1. **The measurements use the ac3 search's own settings:** `national health insurance`, `--topic
   policy-2026-27-nhi`, `--max-results 200`, the link window, and t20's `MAX_SEARCH_CHARS` of 1,500.
   The bill names are invented and differ only in length. An agenda item's characters count as
   Python counts them, as t20 assumed.
2. **The Crossref figures are t16's**, measured on virtual time (the first 28, 18 or 9 queries on
   the polite pool). Nothing in Crossref has changed since.
3. **"Generic" means no query of the link search names the agenda item.** It is not that one was
   left out, so a search without `--topic` says it too.

## Operator follow-ups

**ac3: after the merge, on an installed dev build that carries it.** These are drafts for option A,
and I rewrite them after the PM's ruling if it differs. I ran command 3's summary line on an invented
42-query envelope in the session scratchpad, and it printed the six success lines below. They make
the same live calls as t16's ac3:
- OpenAlex: two joined requests a page, so four;
- the publisher feeds;
- Crossref, which sends only some of the 42 queries;
- the Federal Register and GovInfo, 42 requests each.

They write only to dev's local data directory and three files on your Desktop. They print exit codes,
counts and template ids, never the bill or a title. No model is called. Each command takes under a
minute, then the coach's time.

**Operator command 1: the coach's agenda item** (seconds)
Where: your Mac, a new terminal. Put the bill the coach names between the quotes, spelled as he
spells it: a bill's public name or number, nothing else.
```bash
AGENDA_ITEM='<the bill the coach names>'
```

**Operator command 2: check the installed build** (seconds)
Where: the same terminal
```bash
debate-research --json --version | python3 -I -c 'import json, sys; print(json.load(sys.stdin)["data"]["tag"])'
```
Success looks like the tag of a dev pre-release built after this merge. Command 3 proves the build
carries the change.

**Operator command 3: the Policy NHI search, politics DA link, with the agenda item** (under a minute)
Where: the same terminal
```bash
case "$AGENDA_ITEM" in ""|"<"*) echo "STOP: set AGENDA_ITEM to the coach's bill first (command 1)" ;; *) if env | grep -q '^DEBATE_'; then echo "STOP: DEBATE_ overrides are set in this shell"; else cd "$HOME" && env DEBATE_ENV=dev debate-research --json search "national health insurance" --argument politics-da --need link --topic policy-2026-27-nhi --agenda "$AGENDA_ITEM" --max-results 200 --save "$HOME/Desktop/search-policy-nhi-agenda.json" > /tmp/search-policy-nhi-agenda.json; echo "exit $?"; python3 -I -c 'import json, sys; e = json.load(open(sys.argv[1])); r = e.get("error") or {}; d = e.get("data") or r.get("details") or {}; x = d.get("expansion") or {}; q = x.get("queries") or []; c = [y.get("template_id") or "" for y in q]; a = [i for i, t in enumerate(c, start=1) if "-agenda-" in t]; c = [t for t in c if t.count("/") == 3]; print("code", r.get("code"), "exit_code", r.get("exit_code")); print("status", d.get("status"), "results", len(d.get("results") or [])); print("taxonomy", x.get("taxonomy_version"), "queries", len(q), "warning", x.get("warning"), "generic_links", x.get("generic_links")); print("agenda", len(a), "places", a, "bill given", "bill" in (x.get("variables") or {})); print("crossed", len(c), "templates", sorted({t.rsplit("/", 2)[1] for t in c})); print("providers", [(p["provider"], p["outcome"], p["results"]) for p in d.get("providers") or []])' /tmp/search-policy-nhi-agenda.json; fi ;; esac
```
Success looks like:
- `exit 6`, with `code SEARCH_PARTIAL exit_code 6`, because Crossref can't reach all 42 queries.
  `exit 0` and `code None` is fine too.
- `status PARTIAL` (or `COMPLETE`) and `results` above zero;
- `taxonomy 1.7.0 queries 42 warning None generic_links None`;
- `agenda 5 places [8, 9, 10, 11, 12] bill given True`;
- `crossed 35 templates ['2', '4', '5', '6', '7', 'policy-2026-27-nhi-1', 'policy-2026-27-nhi-agenda-1']`;
- `providers` naming `openalex` and `rss`, each with a count, and `crossref` if it is enabled.

**Stop there and don't make the sheet if you see any of these:**
- `queries 37` or `taxonomy 1.6.0`: the build predates this merge.
- `generic_links True` or `agenda 0`: the agenda item did not reach the link queries.

Paste back the six lines. The titles stay in the saved file.

**Operator command 4: the coach's blind sheet and its key** (seconds, then the coach's time)
Where: the same terminal, after command 3 saved its file. It is t16's block with new file names. It
writes two files to your Desktop, from the top 10 by the ranking and the top 10 by raw provider order
(up to 20 rows):
- **`labels-policy-nhi-agenda.csv`**, for the coach: `item`, `title`, `url` and an empty `relevant`,
  in title order with no rank;
- **`key-policy-nhi-agenda.csv`**, for the scoring session only: `item`, `rank`, `provider_order`.
```bash
python3 -I -c 'import csv, json, sys; d = json.load(open(sys.argv[1])); r = d["results"]; top = {x["rank"] for x in sorted(r, key=lambda x: x["rank"])[:10]} | {x["rank"] for x in sorted(r, key=lambda x: x["provider_order"])[:10]}; rows = sorted((x for x in r if x["rank"] in top), key=lambda x: ((x["title"] or "").casefold(), x["url"] or "")); s = csv.writer(open(sys.argv[2], "w", newline="")); k = csv.writer(open(sys.argv[3], "w", newline="")); s.writerow(["item", "title", "url", "relevant"]); k.writerow(["item", "rank", "provider_order"]); [(s.writerow([i, x["title"], x["url"], ""]), k.writerow([i, x["rank"], x["provider_order"]])) for i, x in enumerate(rows, start=1)]; print(sys.argv[2], len(rows), "rows; key", sys.argv[3])' "$HOME/Desktop/search-policy-nhi-agenda.json" "$HOME/Desktop/labels-policy-nhi-agenda.csv" "$HOME/Desktop/key-policy-nhi-agenda.csv"
```
Success looks like one line naming the labels file, with between 10 and 20 rows, and the key file.
- **The coach gets the labels file only.** He marks `relevant` `y` or `n` on each row, under his
  criterion of 2026-11-08: a politics DA link card is relevant only when it ties the plan's mechanism
  to the political fight over a specific bill.
- **The key stays with you** until he has answered.
- **Then the filled labels file, the key and the saved search file go to the PM.** The PM records the
  relevant count, nDCG@10 ranked and nDCG@10 in provider order. The comparison is with t16's 11 of 19
  (0.568 ranked, 0.679 in provider order) and t14's 6 of 19 (question 8).

## Follow-up work

None yet.

## PM review

<!-- Completed by the PM only. scripts/task pr refuses to open a PR unless the last Verdict in
this report is ACCEPTED. A later review is appended after this one; this one is never edited. -->

**Verdict:** PENDING
<!-- ACCEPTED / CHANGES_REQUESTED -->

**Reviewed by / date:**

**Notes:**
