<!-- docs-index: Data-use policy for OpenCaselist disclosures and OpenEv camp files -->
# Caselist and OpenEv data-use policy

| | |
|---|---|
| Policy version | 1.41 |
| Status | **Approved**, version 1.41, by Charlie, 2027-01-01; version 1.40, by Charlie, 2027-01-01; version 1.39, by Charlie, on the merge of its pull request; version 1.38, 2026-12-31; versions 1.35, 1.36 and 1.37, by Charlie, each on the merge of its pull request; version 1.34, 2026-12-29. What version 1.39 adds holds in an environment from the day the tub with `v1-e42-t32` is deployed there ([from when](#personal-data)). What version 1.37 adds holds in an environment from the day the tub with `v1-e42-t31` is deployed there ([from when](#personal-data)). What version 1.35 adds holds in an environment from the day the tub with `v1-e42-t30` is deployed there ([from when](#personal-data)). What version 1.32 added holds in an environment from the day `v1-e42-t27` is live there ([item 7](#e42--students-cut-a-card-on-the-tub-v19)). What version 1.30 added holds in an environment from the day the tub with `v1-e42-t23` is deployed there ([from when](#personal-data)). See [Approval](#approval). |
| Owner | Charlie Clark (product owner and head coach) |
| Written by | v1-e30-t01-caselist-data-use-policy implementation session, 2026-09-19 |
| Applies to | Everything the platform collects from OpenCaselist and OpenEv, and everything derived from it, in every environment |
| Approved by | Charlie Clark, product owner and head coach, 2026-09-19 (versions 1.0 and 1.1), 2026-10-01 (versions 1.3 and 1.4), 2026-10-10 (versions 1.5 and 1.6), 2026-10-11 (version 1.7), 2026-10-13 (version 1.8), 2026-10-15 (version 1.9), 2026-10-19 (version 1.10), 2026-10-22 (versions 1.11 and 1.12) and 2026-10-24 (versions 1.13, 1.14 and 1.15) and 2026-10-25 (versions 1.16, 1.17 and 1.18) and 2026-10-30 (version 1.19) and 2026-11-01 (versions 1.20 and 1.21) and 2026-11-02 (version 1.22) and 2026-11-05 (version 1.23) and 2026-11-12 (version 1.24) and 2026-12-17 (version 1.25) and 2026-12-25 (version 1.26) and 2026-12-26 (versions 1.27 and 1.28); version 1.29 records an answer and is approved by the merge of its pull request; 2026-12-27 (version 1.30) and 2026-12-28 (versions 1.31, 1.32 and 1.33) and 2026-12-29 (version 1.34); versions 1.35, 1.36 and 1.37 are each approved by the merge of its pull request; 2026-12-31 (version 1.38); version 1.39 is approved by the merge of its pull request; 2027-01-01 (version 1.40); 2027-01-01 (version 1.41) |
| Next review | Start of the 2027-28 season, or sooner if a source's terms change |

This is the policy that governs how the Debate Intelligence Platform collects, stores, uses and
removes evidence that **other teams disclose publicly** on
[opencaselist.com](https://opencaselist.com/) and camp files published through **OpenEv**. It is
not legal advice. Where a question needs a school, district or lawyer to answer, this policy says
so in [Open questions](#open-questions) rather than guessing.

It is written to be **more restrictive than the source terms require**. The OpenCaselist Terms &
Conditions were read on 2026-09-19 and are recorded in [Sources and terms](#sources-and-terms);
no term in them is stricter than a rule below. The OpenCaselist privacy page and OpenEv's
distribution terms have not been read, and were accepted as known gaps at approval
([open questions](#open-questions) 1 and 3). If a term read later turns out to be *stricter* than
a rule here, this policy is revised and re-approved before the affected work continues.

## Scope

**In scope**

- The weekly open-source archives, each holding about a week's changes, and the complete archive,
  the cumulative copy, for the HS LD, HS Policy and HS PF caselists
  (`hsld26`, `hspolicy26`, `hspf26` and their successors), however they are obtained — the
  operator's manual download today, the authenticated API client in E34 later.
- OpenEv camp files.
- Everything derived from them: content-addressed source blobs, snapshot manifests, parsed cards
  and fingerprints, position classifications, argument landscape reports, and team files built
  from disclosed or camp cards.
- What a student gives the tub's *Cut a card* page (E42): the argument sentence, the article link, the article fetched
  for it, and the card made from it (version 1.25).
- Every place that data lives: the operator's laptop, the dev evidence bucket, the prod evidence
  bucket, the weekly run's working copy in the team's AWS account while it runs (ADR-0020), a
  one-off backfile import's working copy there while it runs, a working copy restored on the
  operator's machine from a bucket for one step (version 1.18), the V1 CLI, and the V2 debate tub.
- Everyone with access: the operator, coaches, and (from V2) the team's debaters.

**Out of scope**

- The team's own cut cards, files and uploads, which are the team's work product.
- Articles and publications retrieved by the article pipeline (E04), which have their own fetching rules (robots,
  paywalls, §19), except an article fetched for a student's web cut (version 1.25).
- Tabroom results data. It is public and read-only, is not covered here, and must not be joined
  to caselist team codes (see [Personal data](#personal-data)).

## Sources and terms

> **Read 2026-09-19; privacy page and OpenEv terms still open.** The OpenCaselist Terms &
> Conditions at <https://opencaselist.com/terms> are public and were read on 2026-09-19; every
> clause that bears on this policy is in the [clause register](#clause-register) below, and
> Charlie confirmed the register at approval. Two sources remain unread: the OpenCaselist privacy
> page, and OpenEv's distribution terms together with the per-camp licensing notes carried in the
> files themselves. Both were accepted as known gaps at version 1.0
> ([open questions](#open-questions) 1 and 3) and are recorded here when read.

### Source register

| Source | What it is | What we take | How we take it | Terms recorded? |
|---|---|---|---|---|
| OpenCaselist — site and terms | `https://opencaselist.com/` — the high-school and college open-source disclosure wikis, browsed with a Tabroom account; Terms & Conditions at `https://opencaselist.com/terms` | Nothing directly; the site is where the archives and the terms live | Browser, operator's own Tabroom login | ☑ Terms & Conditions read 2026-09-19. ☐ Privacy page — [open question 1](#open-questions) |
| OpenCaselist — weekly open-source archives | Per-caselist archives of the open-source documents teams disclosed or changed in about a week (e.g. `hsld26-0915`); the complete archive holds every document disclosed this season | The archive `.zip`, unpacked into per-school / per-team-code / per-round documents | Manual download today (v1-e30-t03/t06); authenticated API later, gated by this policy (E34) | ☑ Covered by the site Terms & Conditions, read 2026-09-19 |
| OpenCaselist — API v1 | `https://api.opencaselist.com/` — documented API for caselists, schools, teams, rounds, cites, downloads and OpenEv (architecture proposal §21, reference 11) | Caselist and download listings, archive bytes, OpenEv listings | Not yet used. E34 only, with the operator's own `caselist_token`, at most 10 file downloads per minute | ☑ Covered by the site Terms & Conditions, read 2026-09-19, and the maintainer's confirmation of scheduled downloads (clause 12) |
| OpenEv camp files | Camp-published evidence files distributed through OpenCaselist's OpenEv section | The camp-file archives and their camp / year / event / title metadata | Manual download today (v1-e30-t04); API later (E34) | ☐ Not yet — [open question 3](#open-questions) |

### Clause register

OpenCaselist **Terms & Conditions**, <https://opencaselist.com/terms>, read **2026-09-19**.
Clauses are paraphrased; phrases in quotation marks are the site's own wording.

| # | Clause | What it says | What it means for us |
|---|---|---|---|
| 1 | Your Stuff | Uploaders keep ownership of their files; the site gets rights to store, archive and display them | The disclosing team owns its documents. The site's rights are the site's and are not passed on to us — nothing here licenses us to redistribute anything. This is the written basis for [Removal](#removal) being unconditional |
| 2 | Your Responsibilities | Don't copy, upload, download or share content unless you have the right to; content may be protected by others' intellectual property rights; the site is not responsible for user content | The clause that matters most to us. Downloading to prepare is the purpose teams disclose for; sharing beyond the team is not ours to do. This is the written backing for [Prohibited uses](#prohibited-uses) 1–3. The "others' intellectual property rights" point also reaches the *publishers* of the evidence inside a disclosed card, which is why [Attribution](#attribution) keeps the original cite intact and never presents a card as ours |
| 3 | Our Stuff | No rights in the Services, or in other users' content, are granted | There is no implied licence. Our use rests on the disclosure norm and on these terms, not on any grant from the site |
| 4 | Acceptable Use — rate limits | No downloading beyond set rate limits, "manual or automated" | Rate limits bind a human with a browser exactly as they bind a script. The terms state no rate; the maintainer set it at **10 file downloads per minute** (clause 12). That limit binds E34's client and the operator's manual downloads alike |
| 5 | Acceptable Use — security | No circumventing security or authentication; no accessing non-public areas | [Prohibited uses](#prohibited-uses) 4. The operator's own Tabroom login and nothing else |
| 6 | Acceptable Use — load | No overloading the service | One download at a time, bounded backoff, weekly cadence at most ([E34 gate](#e34--automated-caselist-download-v12) 4) |
| 7 | Acceptable Use — interfaces | No accessing, searching or creating accounts except through "publicly supported interfaces"; scraping and bulk account creation are the examples given | Settles one question and opens another. Scraping `opencaselist.com` HTML is out, which this policy already prohibited. The maintainer confirmed that scheduled archive downloads through the documented API at `api.opencaselist.com` are acceptable (clause 12) |
| 8 | Acceptable Use — commercial | No selling the Services | [Prohibited uses](#prohibited-uses) 3 |
| 9 | Acceptable Use — others' rights | No violating others' privacy or rights | The written backing for [Personal data](#personal-data). Team codes are treated as personal data about people who may be minors |
| 10 | Termination | Access may be suspended at the site's discretion | Access is a privilege, not an entitlement. A `401`/`403` stops the run and is escalated to Charlie, never worked around ([E34 gate](#e34--automated-caselist-download-v12) 5) |
| 11 | Modifications | The terms may change, and continued use means acceptance | The terms are re-read at the start of each season and whenever the site announces a change — see [Review and change control](#review-and-change-control) |
| 12 | Maintainer confirmation (not part of the published terms) | Asked by Charlie through the site's Contact channel; the maintainer replied on 2026-09-19 that scheduled downloads of the archives through the API are acceptable, with a rate limit of **10 file downloads per minute** as the only limit. Charlie re-read the reply on 2026-10-10 against the complete archive (`<caselist>-all-<date>.zip`, `v1-e34-t04`): it is about programmatic retrieval of the archives through the API, not one kind of archive, so it covers the weekly and the complete archives alike. On 2026-10-23 Charlie told the maintainer that the downloads are likely to move to a scheduled job in the cloud, and the maintainer is fine with it (version 1.12) | Resolves [open question 2](#open-questions) and satisfies [E34 gate](#e34--automated-caselist-download-v12) item 2. The client's default stays below the limit (8 per minute) and cannot be configured above 10. Charlie keeps the maintainer's reply on file; it is not committed |

**Assessment.** No term read on 2026-09-19 is stricter than a rule in this policy; the
[Prohibited uses](#prohibited-uses) already cover every relevant Acceptable Use item. The two
things the terms leave unstated, the download rate and whether the API may be used for scheduled
downloads, were answered by the maintainer on 2026-09-19 (clause 12).

### Still to read

Recorded in the clause register above when read, with URL and date.

**OpenCaselist privacy page** ([open question 1](#open-questions), accepted as a known gap at
version 1.0)

1. What it says about **minors**.
2. What it says the site itself **publishes** — school names, team codes, round reports.
3. Any **removal, takedown or withdrawal** channel the site offers a disclosing team, and how it
   relates to [Removal](#removal).

**OpenEv** ([open question 3](#open-questions), accepted as a known gap at version 1.0)

1. The page or file that states OpenEv's distribution terms, and the date read.
2. Per-camp licensing notes: camps publish under different conditions, and some state terms on
   the first page of the file or on the camp's own site. Record each camp represented in the
   corpus and what, if anything, it says.
3. Whether any camp file carries a licence that is *more* permissive (for example explicit
   permission to redistribute). This policy does not act on that; it only records it.

### Community disclosure norms

Separate from any written term, the circuit has norms about disclosure that this policy respects
whether or not the written terms require them. These are the coach's account of practice rather
than quoted rules, and Charlie confirmed them at approval on 2026-09-19:

- **Disclosure is for preparation.** Teams upload round reports, cites and open-source documents
  so opponents can prepare against them. Using a disclosed document to prepare for, or to
  build files around, a round is the expected use.
- **Disclosure is not publication.** A team that posts a 1AC to a caselist has not published a
  book. Re-hosting archives, posting other teams' documents where the circuit can find them
  outside the caselist, or passing them to people outside your program is outside the norm even
  when the document itself is public.
- **Credit follows the card.** Cards travel through the circuit; keeping the original cite intact
  is both an evidence-ethics rule and the norm. This policy's
  [Attribution](#attribution) rules exist to make that automatic.
- **Withdrawal is respected.** When a team asks for something to come down, it comes down, without
  the requester having to argue for it. See [Removal](#removal).
- **A file deleted or replaced upstream stays part of its round's record.** Teams routinely replace
  or tidy their files on the caselist, and a complete archive that no longer holds a file
  (`v1-e34-t04`'s *withdrawn* and *superseded* counts) is not a request to us. A file that was
  disclosed in a round is kept, under the same retention and attribution rules as everything else,
  and comes down only through [Removal](#removal). Decided by Charlie, 2026-10-10.
- **Camp files are gifts with expectations.** OpenEv files are released to the community for use
  in files and rounds, not for resale or re-publication under someone else's name.

## Permitted uses

The corpus may be used for the following, and only these:

| # | Use | Conditions |
|---|---|---|
| 1 | **Team-internal research and scouting** — reading what an opponent has disclosed, before or during a tournament | Team members only. Nothing leaves the team. |
| 2 | **Argument landscape reports** — aggregating the corpus into what positions are being read on the topic, by side, over time (E32) | Circuit-wide reports carry no team codes at all; per-school views are limited by [Personal data](#personal-data). A report may quote a team's own analytic text word for word (plan texts, counterplan texts, kritik alternatives and roles of the ballot), including a text only one team reads, never beside a school or team code. Such a report stays on the operator's machine and in the private buckets' `reports/` prefix, never the public site or the repository (version 1.13). Since version 1.16, a published report and its per-school view are also shown to the team's signed-in members on the student search pilot's landscape pages, under [the E39 gate](#e39--student-evidence-search-pilot-v17). Since version 1.28, so is the last bundle published on each earlier topic. |
| 3 | **Building and "plussing up" team files** — assembling disclosed and camp cards into the team's own files, extending them with new evidence (E33) | Cite kept verbatim, provenance in the file's sidecar (no line in the file's text since version 1.11), card marked `FILE_IMPORT`/unverified. Files stay inside the team. |
| 4 | **Parsing, hashing, fingerprinting, deduplication and indexing** of the corpus (E30, E31) | Derived artefacts inherit every rule in this policy, including removal. |
| 5 | **Parser and classifier evaluation** — measuring how well the platform reads real debate documents | Evaluation runs against the corpus in place; evaluation *fixtures* committed to the repository are synthetic (see [Personal data](#personal-data)). |
| 6 | **Operator reporting** — recording import, dedupe and publish results (e.g. `docs/data/caselist-backfill-2026-09.md`) | Aggregate counts only; no school, team code, filename or name in anything committed. |
| 7 | **Model-assisted classification of disclosed text, and summaries of positions** (version 1.28) | Only under [Model provider use](#model-provider-use). |
| 8 | **Backfiles** — earlier seasons' disclosures, from 2021-22 on, kept as a reservoir of evidence for research (1) and team files (3) on later topics and events (version 1.17) | Imported from OpenCaselist's complete archives under the same terms, rate limit and removal rules as the current season. Parsed, fingerprinted and indexed (4), and searchable on the student search pilot with the same provenance line as any disclosed card. Never classified into positions (2, 7) or given a per-school view. See [Retention](#retention). |
| 9 | **Students cutting cards** — a signed-in student the coach has granted cutting gives a sentence, or a sentence and a link, and gets back a card cut from a public article (E42, version 1.25) | Only under [the E42 gate](#e42--students-cut-a-card-on-the-tub-v19). No disclosed or camp card is an input. |

## Prohibited uses

None of the following is permitted, by anyone, in any environment, regardless of how convenient
it would be:

1. **Public redistribution or re-hosting.** No publishing the archives, the sources, the parsed
   cards or any file built from them to a public bucket, website, CDN, Drive folder, Discord,
   forum, git repository or package index.
2. **Sharing outside the team.** No sending disclosed documents, built files or per-school
   landscape views to another program, another coach, a camp, a judge, or anyone who is not a
   member of this team.
3. **Commercial use.** The corpus is not sold, licensed, bundled into a paid product, or used as
   a selling point for one.
4. **Circumventing OpenCaselist.** No bypassing the `caselist_token` login or any access control;
   no using another person's Tabroom credentials; no sharing the operator's token; no scraping
   `opencaselist.com` HTML in place of the documented API; no ignoring rate limits, `Retry-After`
   or a `401`/`403`.
5. **Presenting disclosed or camp cards as platform-verified.** Cards imported from a file are
   `FILE_IMPORT` and unverified; they never carry a verified status or badge (ADR-0006).
6. **Expanding or re-identifying team codes.** No expanding initials to names, no joining team
   codes to Tabroom entries, school rosters, social media or any other source, in V1 or V2.
7. **Profiling individuals.** The corpus is used to prepare against *positions* and *teams*, never
   to build a dossier on a named debater, and never for anything outside round preparation.
8. **Training or fine-tuning models** on the corpus, or sending it to any provider that trains on
   or retains inputs. See [Model provider use](#model-provider-use).
9. **Committing real data to the repository.** No real caselist or camp files, no excerpts, no
   real school names, team codes, debater names or real disclosure paths in fixtures, tests,
   cassettes, logs, session reports or documentation.
10. **Keeping copies outside the sanctioned stores.** The corpus lives in the operator's local
    evidence store and the dev and prod evidence buckets, and, while the weekly cloud run or a one-off
    backfile import runs, in its task's ephemeral storage, which is deleted when the task stops
    (ADR-0020, versions 1.18 and 1.19). Not in email, not in a personal Drive, not on a USB stick, not
    in a chat thread, not in a container image.

## Model provider use

**Decision: yes, disclosed and camp card text may be sent to the configured model provider through
the ModelRouter, under all of the conditions below.** The argument landscape (E32) cannot be built
without it, and the alternative — a human reading 2,000+ documents — is not real.

Conditions, all required:

1. **Only through the ModelRouter** (E05, ADR-0005), to the provider configured for the
   environment (AWS Bedrock). No other provider, no direct SDK call, and — explicitly — no pasting
   disclosed text into a consumer chat interface. A development or PM session with a model (a task
   session, a PM chat) is not the ModelRouter either. Card text, excerpts, and any listing that
   prints names from the caselist (the model evaluation's terminal hit listing prints schools, team
   codes and tournaments with words of card text around them) are read in the operator's terminal
   and never pasted into such a session. What goes to a session is counts (version 1.21). The
   exception (version 1.22): a tag, a plan text or a counterplan text, each a summary of an argument,
   may go to such a session. Evidence bodies, cites, and school names, team codes and debater names
   never do.
2. **No retention of our inputs, and no invocation logging, recorded for the account before the
   first full-corpus run** ([open question 4](#open-questions), resolved by the coach on 2026-11-01,
   version 1.20). What is recorded: AWS's
   [data retention page](https://docs.aws.amazon.com/bedrock/latest/userguide/data-retention.html),
   read 2026-11-01, says mode `none` writes no request or response data to durable storage and shares
   nothing with the model provider; the
   [data protection page](https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html),
   read the same day, says model providers have no access to prompts or completions; and the
   operator's check of 2026-11-01 found no model-invocation logging configured in us-east-1,
   us-east-2 or us-west-2. **A written no-training term was not found:** neither page states one
   any longer, and the operator found none in the Amazon Bedrock section of the
   [AWS Service Terms](https://aws.amazon.com/service-terms/), read 2026-11-01. The coach decided
   that zero retention with no logging is sufficient, since inputs that are never stored cannot be
   trained on later; if AWS publishes such a term, it is recorded here. Bedrock's account data
   retention mode is `none` (zero retention) in us-east-1, us-east-2 and us-west-2, the regions the
   inference profiles can run a call in, set by the operator on 2026-10-30 (version 1.19). Every model
   the routing files name that the account can call accepted calls under it. The setting is
   account-wide, and the AWS account is shared with the operator's other project, whose model also
   accepted calls under it.
3. **Bounded excerpts, never whole documents.** Only items the deterministic stage could not match
   are sent, and each carries a heading path, tag, short cite and a bounded excerpt
   (v1-e32-t07, the model stage split from v1-e32-t02).
4. **No identifiers in the prompt.** School names, team codes, debater names or initials,
   tournament and round labels and file paths are never part of a prompt, a cassette or a cached
   key that a prompt is built from. **For the summaries of positions and the roles of cards
   below (version 1.41):** No list of debaters is kept, so a debater's name that someone typed
   into a tag can't be recognized. It may then be sent with that tag, to Amazon Bedrock only and
   under condition 2.
5. **The model returns metadata only.** Position ids, confidence and a short rationale. Model
   output never contains or replaces tag, cite or evidence text — the evidence-integrity rule
   (ADR-0006) is absolute and is not relaxed for classification.
6. **Committed cassettes are synthetic.** Recorded fixtures in the repository are generated, not
   captured from the real corpus.
7. **Results are cached** by item fingerprint and prompt version so a weekly rerun re-sends only
   new items, and token spend is reported per run.

**Summaries of positions (version 1.28).** For each position in a landscape report, a model may write a summary of one
or two sentences on what teams argue. It may be sent, through the ModelRouter to Amazon Bedrock only, the position's
description, card tags, scenario and link chain labels, and the plan texts, counterplan texts, kritik alternatives and
roles of the ballot the report may already quote. Conditions 1, 2, 4, 6 and 7 apply. The first sentence of condition 3
and the metadata limit of condition 5 do not: matched items may be sent, and the model returns the summary and the ids
of the items behind it. No evidence body or cite is sent. A summary never replaces a tag, cite or evidence text, names
no school, team or student, and is labelled as written by AI wherever it is shown. Every saved summary passes the name
scan before it is published. No summary is shown to a debater until the coach has read a sample and accepted it.

**Roles of cards (version 1.38).** For a card that a landscape report counts under a disadvantage or an advantage and
that no team labelled, a model may choose its role in the argument, such as uniqueness, link or impact. It may be sent,
through the ModelRouter to Amazon Bedrock only, the position's name and description, the card's tag and the headings
over it, and the tags of the cards just before and after it. Conditions 1, 2, 4, 6 and 7 apply. The first sentence of
condition 3 does not, since the card's position is already known. Under condition 5 the model returns only a role from a
fixed list and how sure it is. No evidence body or cite is sent. A role a model chose is marked as sorted by AI wherever
it is shown, and none is shown to a debater until the coach has checked a sample and accepted it. Saved answers are kept
and deleted as the saved summaries of positions are. To test the model (version 1.40), the same may be sent for at most
300 cards that teams did label, with the label's words taken out. The model may also be told whether the position is an
advantage or a disadvantage.

**A student's web cut (version 1.27).** The student's sentence, the topic and the text of the fetched article may be
sent to a model through the ModelRouter, under condition 5 above. Condition 3 does not apply: the whole article may be
sent, since it is a public article and not a disclosed document. They may go to Amazon Bedrock, under condition 2. For
choosing the passage and marking it up, and for nothing else, they may also go to Claude through Anthropic's own
service, directly or through Claude Platform on AWS.

**What this changes.** Under our setting, Amazon Bedrock keeps nothing we send it, except what its systems flag as child
sexual abuse material. Anthropic deletes what we send and what it returns
within 30 days by default. If its safety systems flag a request as breaking its usage policy, it may keep that request
for up to 2 years and the scores from that check for up to 7 years, and it may keep data longer where the law requires.
Its commercial terms say it may not train models on what we send or receive. If Anthropic agrees to keep nothing, the
date is recorded here. Even then it may keep a flagged request.

**What stays the same.** No username, account identifier, school or team code is part of a prompt, and no provider is
told who asked. The page tells the student not to type anyone's name, since a name typed in the sentence would be sent
with it. Search providers receive short queries made from the sentence, or the sentence itself when that step fails,
and a publisher receives a request for its page. No provider but these two services is used for a web cut without a
later version of this policy.

**The coach's own cuts (version 1.26).** A public article the coach cuts from the command line is outside this policy
(see Scope). In dev and in prod, the card prompts may send its text to Claude through Anthropic's own service as well as
through Amazon Bedrock. Disclosed and camp text go to Amazon Bedrock only.

## Personal data

Disclosure paths carry personal data about people who may be minors. Treat every team code as
personal data about a minor (architecture proposal §14).

**What personal data the corpus contains**

- **School name** — from the archive's directory structure.
- **Team code** — usually the debaters' initials (`QX`), occasionally longer or containing a
  surname. This is the field that carries identity.
- **Names inside document bodies** — occasionally a debater's or coach's name appears in a header,
  footer, filename or document property.
- **Tournament and round labels** — which, combined with a team code, place a specific pair of
  students at a specific round.

**Rules**

1. **Keep the team code exactly as disclosed, and nothing more.** The domain model has a
   `TeamCode` and deliberately has no `debater_names` field (v1-e30-t02).
2. **Never expand, never join.** Initials are not resolved to names, and team codes are never
   joined to Tabroom entries, rosters, social media or any other source, in V1 or V2.
3. **Never in S3 keys or object metadata.** Sources are stored at content-addressed keys
   (`raw/caselist/<caselist-slug>/sha256/ab/cd/<hash>`, and `raw/openev/<year>/sha256/ab/cd/<hash>`
   for camp files); no school, team code or original filename appears in a key, a metadata field or
   a tag, and no key carries a file extension, because an extension would make identical bytes two
   objects (v1-e30-t05, docs/architecture/evidence-store-layout.md).
4. **Never in logs.** No school, team code, filename or disclosure path in application logs,
   error messages, tracebacks, metrics labels or telemetry — in any environment.
5. **Never in committed artefacts.** Fixtures, cassettes, tests, session reports, runbooks and
   `docs/data/` summaries use fictional schools and team codes (`Maple Grove`, `QX`) and aggregate
   counts.
6. **Never in the removal log or suppression list, or the records kept beside them.** Those carry
   sha256 values, dates, reason codes and request ids (v1-e30-t07). The records beside them carry
   the same, plus the digest of a held path (v1-e30-t13), the keys a removal reached (v1-e30-t15)
   and the caselist a withdrawn copy was taken from, by its slug, `openev` for a camp path
   (v1-e30-t16, v1-e30-t14); and the sha256 of each upload an import refused at a held path,
   beside that path's digest and the request holding it (v1-e30-t23).
7. **Never in a model prompt.** See [Model provider use](#model-provider-use).
8. **Names in document bodies are not extracted.** They are never parsed into a field, indexed as
   a name, or surfaced in a report. They remain where they are, inside a private source document
   visible only to team members.

**Where personal data is allowed to live** — and only here: the local evidence store on the
operator's machine, the weekly cloud run's working copy of that store on its task's ephemeral
storage while the run runs (ADR-0020), a one-off backfile import's working copy on its task's
ephemeral storage while that task runs (version 1.18), a working copy restored on the operator's
machine from a bucket for a comparison, a hand publish or a landscape report, for the length of
that step (versions 1.18 and 1.19), the `manifests/` prefix of the private dev and prod evidence
buckets (which holds the cloud run's run-state bundle, `manifests/_run-state/`), the
provenance sidecar of a built file, a file recipe under the data directory's `files/` (version
1.15), the per-school landscape view, and the student search pilot's
index (`reports/tub/search/` in the private buckets, and the copy its function holds while it runs),
in stored provenance columns that are never searchable (v1-e39-t02).

**What a report may show**

| Report | Maximum identity shown |
|---|---|
| Circuit-wide argument landscape (v1-e32-t03) | Nothing. No school, no team code. It may quote team-written plan, counterplan and alternative texts word for word, never beside either (version 1.13). Shown to the team's signed-in members on the pilot's landscape pages (version 1.16). |
| Per-school and trend views (v1-e32-t04) | **School plus team code, as disclosed. Never more**, except a link to the team's public OpenCaselist page built from the caselist, the school and the team code alone (version 1.14), and, in the per-school view, beside each position a team's disclosures hold, the tournament, round and side of each disclosure whose file holds it, as disclosed (version 1.23). No debater, no document path, and no card text beside a school or team code. Shown to the team's signed-in members on the pilot's landscape pages (version 1.16). Above a position's table, the view may also show the position's one-line description and its summary written by AI, neither of which names a school, team or student. |
| Operator import/publish summaries (`docs/data/`) | Aggregate counts only. |
| Built-file sidecar (E33) | School, team code, side, tournament, round — inside the team only. A built file's text carries none of them (version 1.11). |
| File recipe under the data directory's `files/` (E33) | A pin's side, tournament, round, and school and team code, each only when needed to tell two disclosures of the same bytes apart — inside the team only, on the operator's machine. A recipe is never written inside a git working tree, and a published recipe carries none of them (version 1.15). |
| Student search pilot (E39): result rows and card pages | School, team code, side, tournament, round in a card's provenance line — to signed-in team members only. Never searchable, and no search by debater. A copied or downloaded card carries none of them (version 1.11). |
| Web cuts (E42) | The sentence, the link, the card and the parts of the cite the student typed in are held with the student's username, and shown to that student and to the team's coaches. They are never shown to another student, and never put in a log or a usage report. |
| Removal log and suppression list (v1-e30-t07), and the records beside them (v1-e30-t13, t14, t15, t16, t23) | sha256, date, reason code, request id; a held path's digest, the keys a removal reached, and a caselist slug. |

**Access.** In V1, the operator only, with two exceptions, both on the student search pilot (E39,
v1.7), for the team's own debaters and coach signed in to accounts the coach creates, audited,
under [the E39 gate](#e39--student-evidence-search-pilot-v17): the provenance line shown above on a
card's page, and, since version 1.16, the newest published landscape report and its per-school
view on the pilot's landscape pages, and, since version 1.28, the last bundle published on each
earlier topic there.
The weekly cloud run (ADR-0020) acts for the operator under the
[E34 gate](#e34--automated-caselist-download-v12) and gives no person access. In V2,
authenticated members of the team's organization only, audited — see
[the debate tub gate](#v2-e35--debate-tub-v21).

**The coach reads web cuts.** A coach can see each student's web cuts by name: the sentence, the link, the article, and
the card or why there was none. The purpose is to find offensive or unsafe use, to stop an account, and to check the
quality of cards. A coach shares a cut only with school staff who need it, or with that student's parent. Every time a
coach opens the list or a cut, it is recorded.

**From when (version 1.30).** The rule above, and the 90 days in [Retention](#retention), hold in an environment from the
day the tub with `v1-e42-t23` is deployed there. Until that day the earlier rule holds there: a web cut is kept for 7 days,
or until the student deletes it, and only that student can read it.

**Usage counts.** The student search pilot counts, for each student, sign-ins, searches, and cards opened, added to the cart,
copied and downloaded. A coach can see the counts by name. The counts never say which card or what was searched for. The
purpose is to decide what to improve. A student's counts are kept for 90 days, and team totals without names for 400 days.
Students are told on the search page. Every time a coach opens the counts, it is recorded. Removing a student's account
erases their counts, requests and reviews. None of them is sent to an AI model or put in a log.

**From when (version 1.35).** The rule on usage counts, and their row in [Retention](#retention), hold in an environment from
the day the tub with `v1-e42-t30` is deployed there. Nothing is counted there before that day.

**Feature requests.** What a student sends as a feature request is kept with their username for one year, or until a coach
deletes it. Only coaches can read it. The site posts nothing publicly by itself. A coach may post the idea on GitHub by hand,
without the student's name or anything that shows who asked.

**From when (version 1.37).** The rule on feature requests, and their row in [Retention](#retention), hold in an environment
from the day the tub with `v1-e42-t31` is deployed there. No request can be sent there before that day.

**Reviews.** A student may be asked to review the site at most once every 30 days, and can always say no. The answers are kept
with their username for one year, or until a coach deletes them. Only coaches can read them.

**From when (version 1.39).** The rule on reviews, and their row in [Retention](#retention), hold in an environment from the
day the tub with `v1-e42-t32` is deployed there. No student is asked there before that day.

## Retention

A **season** runs 1 August to 31 July and is labelled like `2026-27`.

| Data | Kept for | Deleted by |
|---|---|---|
| Weekly caselist snapshots (source blobs and manifests) | The season they belong to, plus the following season; then, for seasons from 2021-22 on, as backfiles (next row) | Seasons before 2021-22: 31 August after the following season ends. From 2021-22 on, they become backfiles instead (version 1.17) |
| Backfiles: the disclosures of seasons from 2021-22 on, once outside the two-season window, and complete archives imported for those seasons (version 1.17) | Indefinitely, reviewed each September at the annual purge | By removal, or by a later policy version |
| Parsed cards, fingerprints and classifications derived from them | Same clock as their sources | With their sources |
| OpenEv camp files | The topic year they were cut for, plus the following season; then, for topic years from 2021 on, as backfiles (version 1.19) | Topic years before 2021: the same rule as the weekly snapshots. From 2021 on they are kept as backfiles instead (version 1.19) |
| Per-school landscape views | Same clock as their sources, never as backfiles | With their sources, or when their season leaves the two-season window (version 1.17) |
| Saved summaries of positions | As long as the per-school views they are printed in, and never for backfiles. | All of a caselist's are deleted on a removal, and when their season leaves the two-season window. |
| Circuit-wide landscape reports (no personal data) | Indefinitely | — |
| Team files built from disclosed cards | Indefinitely (team work product), but subject to [Removal](#removal) flagging | — |
| The student search pilot's index (E39) | Until the next build replaces it | Superseded index versions, noncurrent versions included, deleted within 30 days, and at once after a removal (v1-e39-t07) |
| The student search pilot's access audit (E39) | 400 days | Log retention, automatically |
| The student search pilot's usage counts (E39) | A student's counts for a day: 90 days from that day. The student's username, with the day of their last sign-in: 90 days from that sign-in. The team's totals for a month, with no name: 400 days from the first of that month. After that nobody can see them, and they are erased within days. Removing the student's account erases that student's counts and username sooner. | Expiry, automatically; `tub users remove` |
| A student's feature request (E42) | One year from the day it was sent, or until a coach deletes it. After that nobody can see it, and it is erased within days. Removing the student's account erases it sooner. | Expiry, automatically; a coach; `tub users remove` |
| A student's review of the site, and the record of when the student was last asked for one (E42) | One year, the review from the day it was sent and the record from the day it was made. A coach can delete a review sooner. After that nobody can see it, and it is erased within days. Removing the student's account erases both sooner. | Expiry, automatically; a coach; `tub users remove` |
| A student's web cut (E42): the sentence or link, the card, the parts of the cite the student typed in and the card's file | 90 days from the request. The student can open it for 7 days, or until they take it off their list. After 90 days nobody can open it, and it is erased within days. Removing the student's account erases it sooner. | Expiry, automatically; `tub users remove` |
| The article fetched for a web cut (E42) | While the job runs | The worker, when the job ends |
| What a web cut sends to Anthropic (version 1.27) | Up to 30 days, or longer if flagged, as [Model provider use](#model-provider-use) says | Anthropic. Deleting the job on the tub does not delete it |
| The weekly cloud run's working copy (ADR-0020) | The length of one run | Fargate, when the task stops |
| A one-off backfile import's working copy in the cloud (version 1.18) | The length of that task | Fargate, when the task stops |
| A working copy restored on the operator's machine from a bucket, for a comparison, a hand publish or a landscape report (versions 1.18 and 1.19) | The length of that step | The operator, at the end of the step, as the runbook that restores it says |
| The weekly cloud run's run-state bundle (`manifests/_run-state/`, ADR-0020) | Same clock as the manifests it holds | With them; a removal rewrites it and purges its noncurrent versions at once |
| Removal log and suppression list | Indefinitely — the suppression list must outlive the data it suppresses | — |
| S3 noncurrent object versions | Lifecycle from v1-e29-t03: Standard-IA after 30 days, expire after 365 days in prod and 30 days in dev | Automatically |

- **A landscape report on its way to prod.** A landscape report's eight files, saved on the operator's machine between dev
  and prod, are kept for the length of the two steps and deleted at the end, after a stop too. (Version 1.33, `v1-e32-t72`.)
- **Removal beats retention.** A removal request purges the object *and all of its noncurrent
  versions immediately* (v1-e30-t07); it does not wait for the lifecycle rule.
- **The annual purge is an operator task**, run each September for the season that has just aged
  out, in dev and prod, with the resulting counts recorded in `docs/data/`.
- **Local copies follow the same clock.** The operator's local evidence store is purged in the
  same run as the buckets.
- **Backfiles** (version 1.17). Seasons from 2021-22 on are kept indefinitely once they leave the
  two-season window, and earlier seasons' complete archives from 2021-22 on may be imported, as a
  reservoir of evidence ([Permitted uses](#permitted-uses) 8). Backfiles are never classified into
  positions or reported per school, so they are not a route to year-over-year trend analysis, which
  [open question 7](#open-questions) still answers no. Each September's annual purge reviews them
  and deletes per-school views of the season leaving the window. Seasons before 2021-22 are not
  imported. A season that becomes a backfile also loses what its classification made while it was
  current: its classification cache, review queue, plan and analytic texts, scan acceptances, local
  classifier files and model cassette entries, deleted with its per-school views (version 1.19).

## Attribution

Every disclosed or camp card that reaches a built file carries its origin with it. This is an
evidence-ethics rule first and a traceability rule second: it is what makes
[Removal](#removal) possible at all.

1. **The original cite is kept verbatim.** It is copied from the source document's own runs,
   byte-for-byte, never retyped, re-flowed or re-cased (v1-e33-t02). Correcting someone else's
   cite is not permitted; if it is wrong, the card is re-cut from the original article instead.
   The one exception is a character XML 1.0 forbids, which the parser replaces one for one with
   U+FFFD (Decision, PM with Charlie, 2026-10-18, v1-e31-t15).
2. **The provenance line is shown, not written into the card** (version 1.11). Wherever the team
   reads a card inside the platform (the student search pilot's card page, the V1 CLI's listings),
   its provenance line is shown below the cite:

   ```
   [Disclosed: hsld26 (2026-27) 2026-09-15 — Maple Grove QX, Aff vs. Riverbend Invitational Round 4]
   [OpenEv: Cascade Institute 2026 — Policy, Climate Adv CP]
   ```

   Disclosed cards name caselist slug and its season, snapshot date, school, team code, side,
   tournament and round; the season is written in words after the slug, from the year its season
   starts (a slug's two digits), as in `[Disclosed: hspolicy25 (2025-26) 2026-03-02 — Maple Grove QX,
   Aff vs. Riverbend Invitational Round 4]` (version 1.24). Camp cards name camp, year, event and file title. A built file, a copied card and a
   downloaded card carry **no** provenance line: the team's own files are themselves disclosed on
   the caselist, and republishing other schools' names and team codes in them adds nothing the
   team needs (Charlie, 2026-10-22). The provenance travels in the sidecar (rule 3) and, for a
   copy or download from the pilot, in its audit record.
3. **A machine-readable sidecar** accompanies every built file with the same provenance plus card
   fingerprint, source sha256 and element index, at `provenance_mode: FILE_IMPORT` (v1-e33-t02).
   The sidecar is what a removal request is matched against.
4. **Never presented as verified.** A `FILE_IMPORT` card is unverified: no verified status, no
   badge, no implication that the platform checked the card against its source article
   (ADR-0006). If the team wants a verified card, it re-cuts it from the original article, and the
   card then carries *article* provenance instead, with a note that it was found through the
   caselist.
5. **Attribution survives every move, in the record rather than the text.** Copying a card into
   another built file or exporting it carries its sidecar entry with it; copying or downloading it
   from the student search pilot (E39) writes an audit record naming its card cluster; opening it
   in the V2 debate tub shows its provenance. A card without provenance on record may not be added
   to a built file.
6. This is internal credit, not publication credit. Nothing built from the corpus is published, so
   attribution here exists for the team's own ethics, for rebuttal ("this is their card"), and for
   removal.

## Removal

**Anything in the corpus comes out on request, without the requester having to justify it.**

**Who may request removal**

- Any debater or coach from the team whose disclosure it is.
- A school, district or parent acting on their behalf.
- OpenCaselist / site administrators.
- A camp, for its own OpenEv file.
- This team's own coach, for anything imported in error or outside this policy.

**How**

By email to the coach at **ctcb57@gmail.com**. A request names the school and team code, or the
file, or the tournament and round — whatever the requester has. No reason is required and none is
weighed.

**Response times**

| Step | Within |
|---|---|
| Acknowledge the request | 3 business days |
| Source removed from dev and prod, sha256 suppressed | 7 calendar days of the request |
| Affected built files flagged, and rebuilt or withdrawn from use | 7 calendar days of the request |
| Written confirmation to the requester | With the removal, inside the same 7 days |

**What removal does**

- Deletes the source blob and its `Disclosure`, `CampFile` and manifest records locally.
- Deletes `raw/` and `parsed/` objects **and every noncurrent version** from the environment's
  evidence bucket, and rewrites manifests with superseded versions purged.
- **Covers later uploads at the removed path.** A request to take a file down is not a request to
  keep its revisions, so every later upload at the same path that the store holds is removed with
  it, in every step listed here. Only when the requester asks for the revisions to stay are they
  left in place. A camp's later upload at a removed camp path is also held when the sync next meets
  it. A caselist file removed whole by its sha256 also has its path held: a new upload at that
  path is refused when it is imported, and one already downloaded and waiting is taken out with
  the removal. Removing a team's disclosures holds no path, so the same removal is run again after
  the next import. A request that is about one version holds nothing. Until the weekly agent runs
  a build that applies the hold, the runbook has the same removal run again after each pull.
- Deletes the parsed cards derived from it.
- Deletes or rewrites the downloaded archives and camp files in the sync's download inbox that
  hold it, so no downloaded copy keeps the removed bytes.
- Rewrites the weekly cloud run's run-state bundle (`manifests/_run-state/`, ADR-0020), which holds
  the run's copy of the manifests and of the records named above, without them, and purges the
  bundle's noncurrent versions.
- **Appends the sha256 to the suppression list**, which the importers and the publisher consult, so
  no later archive, weekly or complete, can bring the file back.
- Flags every built file whose provenance sidecar cites that source, for rebuild or withdrawal.
- Records the removal with request id, date, reason code, environment and sha256 values — and no
  school, team code or name. Beside the suppression list and the removal log it keeps, in the same
  way and with no school, team code or name, the paths a removal holds, what each removal reached,
  and the caselist each withdrawn copy was taken from, by its slug (`openev` for a camp path).
  An import that refuses an upload at a held path records its sha256 in the same way, beside that
  path's digest and under the request holding it (`v1-e30-t23`). The same removal run again then
  stops those bytes after the archive they came in has gone: whole when no other path holds them,
  and withdrawn from the held path alone when one does.

**What removal does not do**

- It does not reach copies outside the team. By policy there are none; if one is ever found, that
  is an incident, and it is deleted in the same run and recorded.
- It does not remove the disclosure from OpenCaselist. That is the site's to do, and the requester
  is told so.
- It does not un-debate a round that already happened.

**Shared content.** If the same bytes were disclosed by another team as well, or are also a camp
file, only the requesting team's `Disclosure` records are dropped by default and the blob stays for
the other holder; removing the blob itself requires `--include-shared` and a judgement call by the
coach, who explains the outcome to the requester within the same 7 days. A camp file's later upload
that another release or a team also holds is withdrawn from its camp path in the same way, and stays
in the other release (`v1-e30-t14`).

**Steps:** [docs/runbooks/caselist-removal.md](../runbooks/caselist-removal.md), built around
`debate-research caselist remove --source <sha256> | --team <caselist>/<school>/<team>`
(v1-e30-t07), run against dev and then prod. The command covers the store, the bucket and the
suppression list and the sync's download inbox. One part of the runbook is still done by hand:
flagging built files that quoted a removed card.

## Dev environment exception

[ADR-0013](../adr/0013-two-environments-and-dev-main-promotion.md) and
[branching-and-environments.md](../process/branching-and-environments.md) say dev never holds real
student data — synthetic and scrubbed fixtures only. **This policy records one narrow exception.**

**The exception.** The public caselist and OpenEv corpus — including disclosure paths that carry
team codes (debater initials) and occasionally names — may be imported into the operator's local
store and published to the **dev** evidence bucket, for validation before the same store is
published to prod.

**Why it is necessary**

- The parser, the deduplication logic and the landscape pipeline have to work against real volume
  and real shapes: ~2,342 `.docx` and 32 `.pdf` across three HS LD weekly snapshots, plus
  ~106 OpenEv camp files (v1-e30-t06).
- Synthetic fixtures cannot reproduce what actually breaks the parser: malformed filenames,
  `(1)` and `-2` re-upload suffixes, hyphenated tournament names, missing round labels, tracked
  changes, and the range of Verbatim style profiles in the wild.
- Publishing to prod without a dev rehearsal contradicts the "validated in dev" promotion rule.
  Without this exception, the *only* place the real corpus could be exercised is prod.

**Why it is acceptable**

- The data is already public to anyone with a Tabroom login; dev adds no exposure the source does
  not already have.
- It is **not student account data**. No user records, no credentials, no work product of this
  team's own students.
- Dev access is limited to the team's operators through the `EvidenceOperator` permission set
  (v1-e29-t03), and the dev bucket carries the same controls as prod: all four block-public-access
  flags, SSE-KMS with a customer-managed key, TLS-only bucket policy, no public or CDN origin
  access.

**Limits — all of them binding**

1. **Corpus only.** Caselist archives and OpenEv files. No student account data, no Cognito or
   user-pool data, no team-private files, except the pilot validation accounts of limit 2.
2. **Operators only.** No student or general team access to dev, in V1 or V2, with one exception
   that ends at the student search pilot's promotion to prod (version 1.18): **at most two pilot
   validation students** may hold accounts in the dev pilot's user pool, created by the coach with
   `tub users add`, to validate the pilot before prod. Their accounts hold what a prod account
   holds and no more (E39 gate item 9), every item of the [E39 gate](#gates) holds on dev for them as
   it would on prod, and their names are in no committed file. At the promotion the coach removes
   both dev accounts (`tub users remove`), and the students move to prod accounts.
3. **Three locations.** The dev evidence bucket, the operator's local store, and, while a dev cloud
   run or a one-off backfile import runs, its task's ephemeral storage, deleted when the task stops
   (ADR-0020, version 1.18). No exports, no email attachments, no other buckets, no CI artefacts,
   no container images, no third-party tools.
4. **Never CI data.** CI keeps synthetic fixtures only; the real corpus never reaches a CI runner
   (working agreements §1).
5. **Same retention clock as prod**, with dev noncurrent versions expiring after 30 days.
6. **Removals apply to dev and prod together**, dev first, in the same runbook run.
7. **Does not extend to V2.** When the web app and the debate tub reach dev, their user accounts,
   sessions and uploads stay synthetic. This exception covers the evidence corpus and nothing else.
8. **Revisited at approval of each season's backfill.** If the operator's corpus ever stops being
   public — for example if a caselist moves behind a per-school permission — the exception lapses
   and dev goes back to synthetic data.

This is recorded as an exception here rather than as an amendment to ADR-0013; ADR-0013 is
unchanged. If the exception needs to outlive V1, a superseding ADR records it.

## Gates

Downstream work that cannot start, or cannot run for real, until its conditions below are met.

### E34 — automated caselist download (v1.2)

`v1-e34-t01` already forbids starting before this policy is approved. In addition, before the
first automated pull:

1. This policy is **approved** (the [Approval](#approval) section is filled in).
2. **The maintainer has confirmed scheduled downloads.** Satisfied 2026-09-19 (clause 12 of the
   [clause register](#clause-register)): scheduled archive downloads through the API, weekly and
   complete, are acceptable at **no more than 10 file downloads per minute**. The client defaults to 8 per minute,
   refuses a configuration above 10, and counts every file download (archives and OpenEv files)
   against the same limit. If the maintainer later withdraws or changes this, E34 stops until the
   policy is revised.
3. Access uses the **operator's own** Tabroom account and `caselist_token`, and nothing else.
   - **On the operator's Mac** the token is stored in the macOS keychain, or a `0600` gitignored
     file, and the password is never stored.
   - **For the weekly cloud run** (ADR-0020), the Tabroom username and password are stored in one
     AWS Secrets Manager secret and the token in another, in the team's account, both encrypted
     under a KMS key of their own that encrypts nothing else. They are stored nowhere else: never in
     a container image, a task's environment, a log, a file, Terraform state or the repository.
   - **Who can read them.** Only the scheduled login job's role can read the password, and it sends
     it only to OpenCaselist's login. The coach writes or replaces the password and never reads it
     back. Only the run's role reads the token, and it cannot read the password. The key policy and
     each secret's own policy both enforce this.
   - **Every read is logged.** The organization CloudTrail records every read of either secret
     (`GetSecretValue` and the KMS `Decrypt` it causes) and every change to who may read them, and
     keeps them at least a year. A change to who may read the password, and any attempt to read it
     by anyone but the login job, is emailed to the coach. An administrator of the account can
     reach the password only by first making such a change, which CloudTrail records and which
     emails the coach; moving prod into a separate AWS account would end that.
   - The token is a `SecretStr`, redacted from logs, exceptions and event hooks, wherever it is
     held; the token is never shared.
4. **Politeness is enforced in code**: a configurable minimum interval between requests, one
   download at a time, bounded backoff on 429/502/503/504 honouring `Retry-After`, and no HTML
   scraping. Weekly cadence at most — no polling faster than archives are published.
5. `401`/`403` **stop the run** (`CaselistAuthExpired`) and are never retried.
6. Every downloaded file goes through the importer, so the **suppression list is honoured** and a
   removed file can never be re-downloaded into the store.
7. A **run log and a stale-data warning** (v1-e34-t03) make silent failure visible.
8. The scheduled job runs on the operator's own machine or, from version 1.12, as one scheduled
   task in the team's AWS account (ADR-0020), and the operator remains the accountable human for it
   wherever it runs. Exactly one runner at a time can publish, and a failed or late run reaches the
   coach by email.

### E32 — model classification of the corpus

1. This policy is approved.
2. The provider's **zero retention and the absence of invocation logging are recorded** for the
   account ([Model provider use](#model-provider-use) condition 2; [open question 4](#open-questions),
   resolved 2026-11-01, version 1.20). Met: classification over real disclosed text may run,
   under the other conditions here.
3. A scan of the prompt inputs and cassettes for a sample run shows **no school name, team code or
   debater name** (v1-e32-t07 acceptance criterion ac4).
4. The circuit-wide report is verified to contain **no team codes** before it is shared with the
   team.

### E39 — student evidence search pilot (v1.7)

The pilot shows the team's own debaters other teams' disclosed cards, so it meets the same
conditions the V2 tub must, adapted to a pilot, before any student is given an account. Each item is
proven by a named test or operator record (v1-e39-t07, v1-e39-t10).

1. This policy (version 1.10 or later) is approved **and the removal runbook's pilot steps have
   been exercised end to end once** in dev and prod: after a removal, the card is gone from search,
   card pages and downloads within five minutes, and the rebuilt index no longer holds it. (Recorded for
   dev on 2026-11-07, `RM-2026-91`, and for prod on 2027-01-01, `RM-2026-93`.)
2. **Team-only access is proven**: an authorization matrix over every route for student and coach,
   signed in, expired, tampered and absent sessions. Accounts exist only because the coach created
   them: no self sign-up, and no Google or school account (ADR-0019). Every account has a password
   and a second factor.
3. **No public reachability**: the evidence buckets keep all four block-public-access flags; there
   is no public or CloudFront access to a bucket; only the pilot's function reads `raw/`, and it
   writes nothing there; signed-in responses are private and never cached.
4. **Every access is audited.** A card page view, copy, download and account change each write an
   append-only record holding the time, the account's identifier, its role, the action and card
   cluster ids: no query text, URL, token, name, team code, evidence text or IP address. Records are
   kept **400 days** and then expire.
5. **The suppression list governs the pilot**: a suppressed occurrence never enters the index and is
   hidden by the running function within five minutes of its removal.
6. **No sharing surface leaves the team**: no public links and no share-by-link. A student may copy
   or download a card for their own preparation; since version 1.11 it carries no provenance line,
   and its audit record names the card.
7. **Attribution survives into the pilot**: the provenance line is shown on every disclosed or camp
   card's page, and the label "Disclosed evidence, not platform-verified" with every card page
   (ADR-0006).
8. **Nothing beyond school plus team code** is shown about any debater; school, team code,
   tournament and round are never searchable, and there is no search by debater.
9. **Accounts hold the least personal data that works**: a username chosen by the coach, a role, and
   an email address only when a student adds one as a backup second factor. No real name, phone
   number or other attribute is collected. Removing a student who leaves deletes their account.
10. **School review**: answered — see [open question 6](#open-questions).
11. **The landscape pages** (versions 1.16 and 1.28) show the newest published bundle's `report.md`
    and per-school view, and for each earlier topic the last bundle published on it, to signed-in
    members only. They are read from the private bucket's `reports/`
    prefix and held no longer than five minutes, so a removal (`v1-e32-t13`) or a republish reaches
    them within five minutes. Each page view writes an audit record under item 4, naming the
    caselist, the snapshot and the page, and no school or team code. The pages offer no search, no
    download and no share link, and their only links out are the per-school view's OpenCaselist
    team pages (version 1.14).

### E42 — students cut a card on the tub (v1.9)

Every item is proven by a named test or an operator record before a student is granted cutting in prod.

1. This policy (version 1.25 or later) is approved, and the school's activities director and IT have been told that
   students will use an AI tool (open question 6). They are also told that a student's sentence may go to Anthropic and be
   kept for up to 30 days, and the coach records that no student given cutting is under 13 (version 1.27). **Answered
   2026-12-26** (version 1.29): the activities director and IT both approved students' cuts using Anthropic, with no
   conditions, and no debate student is under 13. The coach confirms that the message to the school said that
   Anthropic may keep a request for up to 30 days, so this item is met.
2. **The coach grants cutting per student,** can take it back, and can switch cutting off for everyone.
3. **Spending is capped** per student and for the team, reserved before each job, and inside the environment's limits.
4. **A student reads only their own cuts.** A coach can read every student's.
5. **Links are checked:** public internet addresses only, at every redirect; OpenCaselist, OpenEv, Tabroom and the team's
   own hosts are refused; robots rules and paywalls are respected.
6. **The page tells the student** that an AI model chooses the passage and looks in the article for the author's
   credentials, that they must check the card and its cite, and not to type anyone's name or paste another team's card.
   The page also names the company that the sentence and the article are sent to, and says how long it keeps them:
   Amazon keeps nothing, and Anthropic keeps them for up to 30 days, or longer if its safety checks flag them (version
   1.34). The page tells the student, above the form, that the coach can see everything they cut, and for how long.
7. **Only a card whose words were checked against the article** can be copied or downloaded. It carries no provenance
   line, and its page shows the article it came from. A card can also be copied or downloaded when its words were checked
   against the article but the site could not confirm its author, title, publication or date. The student must first type
   in each missing part, or say that the article gives no author or no date. The card's cite says which parts were added by
   hand and not confirmed, and the site never calls them confirmed. The site never shows the student the value it could not
   confirm. What the student types is kept with the cut, for the same 90 days. The student's coaches can see it. It is never
   sent to an AI model and never put in a log. (Version 1.32. From "A card can also" on, this holds in an environment from
   the day `v1-e42-t27` is live there. Until that day a card whose cite could not be confirmed is not given at all, or, where
   only `v1-e42-t26` is live, version 1.31's rule holds: it is given with a mark in place of the part.)
8. **Every request, result, copy and download is audited** for 400 days without the sentence, the link, the title or any
   card text. Every time a coach opens the list or a cut is recorded for 400 days, without the sentence, the link, the
   title or any card text.
9. **The tub's public function still calls no model and writes no evidence.** The worker cannot read the evidence bucket
   or the accounts.
10. **The team's public website says how the tool uses AI,** what is sent, how long it is kept, and how a parent can ask
    about it (version 1.27).

### v2-e35 — debate tub (v2.1)

1. This policy is approved **and the removal runbook has been exercised end to end at least once**
   in dev and prod.
2. **Team-only access is proven**, not asserted: an authorization matrix over every `/v1/tub` route
   for student, coach and administrator, same and other organization, unauthenticated, and for
   `ACTIVE` and `REMOVED` files (v2-e35-t05).
3. **No public reachability**: buckets keep all block-public-access flags, there is no public or
   CloudFront origin access, only the API role may presign, and downloads use short-lived
   presigned URLs.
4. **Every access is audited.** Download, bulk zip, upload, removal and restore each write an
   append-only record that contains no URLs, tokens, names, team codes, evidence text or IP
   addresses. Audit records are retained **400 days** and then expire.
5. **The takedown flow is wired to the V1 suppression list**; a `REMOVED` file stops listing and
   presigning immediately, and the next weekly snapshot cannot resurrect it.
6. **No sharing surface leaves the organization**: no public links, no cross-organization sharing,
   no "share by link".
7. **Attribution survives into the tub** — provenance is shown with every disclosed or camp card.
8. **Nothing beyond school plus team code** is displayed about any debater, and the tub does not
   offer search by debater.
9. School or district review, if [open question 6](#open-questions) concludes one is needed,
   is complete before students are given accounts.

## Open questions

Status as recorded at the version 1.1 approval on 2026-09-19. **Accepted** means Charlie
knowingly approved the policy without the answer; **open** means the answer is still needed
before the thing it gates.

| # | Question | Status | Who resolves it | What it blocks |
|---|---|---|---|---|
| 1 | What the OpenCaselist **privacy page** says about minors, about what the site itself publishes (school names, team codes, round reports), and about a withdrawal channel. The Terms & Conditions were read on 2026-09-19; the privacy page was not | **Accepted as a known gap**, 2026-09-19 | Charlie, when he next reads it | Nothing. Recorded in [Sources and terms](#sources-and-terms) when read |
| 2 | Two points the Terms & Conditions leave unstated: **(a)** the download rate limit, which is binding "manual or automated" but is never given as a number; **(b)** whether the documented API at `api.opencaselist.com` is a "publicly supported interface" for *scheduled* downloads | **Resolved** 2026-09-19 — the maintainer confirmed scheduled archive downloads through the API are acceptable, rate limit 10 file downloads per minute (clause 12) | Charlie | — |
| 3 | **OpenEv's distribution terms** and the per-camp licensing notes carried in the files | **Accepted as a known gap**, 2026-09-19 | Charlie, from the files and the camp sites | Nothing today — we redistribute nothing, so the risk is low. Revisit if camp files are ever handled differently from disclosures |
| 4 | Confirmation that the model provider does not retain or train on our inputs: the **AWS Bedrock data-protection documentation** (Bedrock does not store prompts or completions and does not use them to train models), recorded here by URL and date read, **plus** a check that no model-invocation logging to a third-party destination is enabled in the account | **Resolved** 2026-11-01 (version 1.20), by the coach's decision: zero retention (mode `none`, set 2026-10-30) and no invocation logging (checked 2026-11-01) are recorded; a written no-training term was not found in the docs or the AWS Service Terms read 2026-11-01, and the coach judged it unnecessary while nothing is retained ([Model provider use](#model-provider-use) condition 2) | Operator, from the AWS documentation and the account's Bedrock settings | [E32 gate](#e32--model-classification-of-the-corpus). Not a blocker for this approval; it blocks the first full-corpus classification run |
| 5 | The removal contact address to publish in [Removal](#removal) | **Resolved** 2026-09-19 — `ctcb57@gmail.com` | Charlie | — |
| 6 | Whether school or district review is needed before students (who may be minors) get accounts on the V2 tub. This policy does not answer it and is not legal advice | **Resolved for the E39 pilot** 2026-10-19 — Charlie reports that the school's activities director and IT approved the tool for students; IT's one condition is allowing the pilot's hostname through the school web filter, since students' Chromebooks can run little else. No district review is needed for the pilot. Asked again before the V2 tub, if its scope goes beyond the pilot's (uploads, sharing, other organizations). Asked again for web cutting (version 1.25): the 2026-10-19 approval was for searching disclosed cards. The coach tells the activities director and IT before any student is granted cutting in prod, and the answer and its date are recorded here. **Resolved for web cutting** 2026-12-26 (version 1.29) — the coach reports that the activities director approved, by text message, students' cuts using Anthropic, and that IT was told and approved. Neither set a condition. The coach's message to the school said that Anthropic may keep a request for up to 30 days. No formal school or district rule governs AI use now. The coach told the director that all debate students would use it, and confirms that none is under 13. Zero retention at Anthropic is not granted, and no grant waits on it. Asked again if the school or district adopts a rule. **Open again for the coach's view of students' cuts** (version 1.30): on 2026-12-28 the coach wrote to the activities director and IT that the coach can read each student's cuts by name for 90 days, and later will see how often each debater uses the site and what they write in feature requests and reviews. The message also asked whether the school has rules about surveying students, and what it expects if a student writes something worrying. **Answered** 2026-12-29 — the coach reports a text message saying to move forward with the plans for the tool, and that the yes covers IT too. No condition was reported. **Answered for reviews of the site** (version 1.39) — the coach asked the school around the start of December 2026 about surveying students for another purpose, such as a review of the season, and the school was fine with it. The coach takes that answer to cover reviews of the site too. The coach notifies the school if a student writes something worrying. The school set no other rule | Charlie, with the school | [E39 gate](#e39--student-evidence-search-pilot-v17) item 10; [v2-e35 gate](#v2-e35--debate-tub-v21) item 9 |
| 7 | Whether a season's corpus may be kept beyond two seasons for year-over-year trend analysis | **Resolved** 2026-09-19 — no, for trend analysis. **Revised** 2026-10-25 (version 1.17): seasons from 2021-22 on are kept as backfiles for research and team files, never classified or reported, so trend analysis over them is still not a permitted use | Charlie | — |
| 8 | Whether the `EvidenceOperator` permission set needs scoped delete rights for `caselist remove`, or whether removal runs under a separate elevated role | **Resolved by a spec change to v1-e29-t03 / v1-e30-t07 (PM)** | PM, in a separate specs pull request | Executing a real removal — see the [runbook](../runbooks/caselist-removal.md#manual-procedure-until-v1-e30-t07-ships) |

## Review and change control

- This policy is reviewed at the start of each season, and immediately whenever a source's terms
  change, a removal request cannot be honoured as written, or an incident occurs.
- Changes are made by pull request against this file, with the version bumped and the
  [Approval](#approval) section re-recorded. A change that loosens a rule needs the coach's
  approval before it takes effect; a change that tightens one takes effect on merge.
- Downstream specs cite this file by path, not by copying its rules, so there is one source of
  truth.

## Approval

**Version 1.41 of this policy is approved.** Publishing caselist and OpenEv imports, loading the
real corpus into dev, model classification over real disclosed text, and automated download (E34)
are unblocked, each still subject to its own conditions in [Gates](#gates). Version 1.1 recorded
the maintainer's confirmation of scheduled API downloads and the 10-per-minute rate limit.

Version 1.2 corrects rule 3, which still described the key form an earlier spec had proposed
(`raw/<caselist>/<sha256>.<ext>`) rather than the one the evidence store actually uses. It
loosens nothing: the rule that no school, team code or filename may appear in a key or in metadata
is unchanged, and the corrected form is narrower, because it also rules out the file extension.
Raised by the v1-e30-t05 session.

Version 1.3 replaces a sentence in [Removal](#removal) that said the runbook's manual section was
the procedure until v1-e30-t07 shipped. It has shipped; the sentence now says which parts the
command covers and which two are still manual. It loosens nothing. Version 1.3 also records the
approval of version 1.2's correction to rule 3: that text was written into this section, but the
header and the table below were never bumped, so under the standing rule below it had not been
recorded as approved. This approval covers both.

Version 1.4 adds the download inbox to [What removal does](#removal), now that v1-e30-t09 purges
it, and drops the inbox from the list of manual steps. It tightens the policy, so under
[Review and change control](#review-and-change-control) it takes effect on merge.

Version 1.5 adds one [community disclosure norm](#community-disclosure-norms): a file that a team
later deletes or replaces on the caselist stays part of its round's record and is kept, coming
down only through [Removal](#removal). `v1-e34-t04`'s complete-archive refresh made the question
concrete: hsld26's first complete archive no longer held 229 of the files its weekly series had
captured. It settles what the platform does with a file the source no longer carries, so it is
recorded as approved by the coach rather than taking effect on merge alone. Charlie decided it on
2026-10-10.

Version 1.6 corrects what [clause 12](#clause-register) records of the maintainer's reply. It said
"scheduled downloads of the weekly archives". Charlie re-read the reply on 2026-10-10, when
`v1-e34-t04`'s complete-archive rotation raised the question: it covers programmatic retrieval of
the archives through the API, with 10 file downloads per minute as the only limit, so it covers
the complete archive too. [E34 gate](#e34--automated-caselist-download-v12) item 2 says the same.
Version 1.6 also corrects a sentence in [Removal](#removal) that called the weekly archive
cumulative; a weekly archive holds about a week's changes, and the complete archive is the
cumulative one. The first change widens what the platform may do on a schedule, so it is recorded
as approved by the coach.

Version 1.7 adds later uploads to [What removal does](#removal), now that `v1-e30-t11` removes the
later uploads at a removed path with the file a request named, and says which revisions are not yet
held by the tooling. It tightens the policy, so under
[Review and change control](#review-and-change-control) it takes effect on merge.

Version 1.8 replaces the last sentence of that bullet, now that `v1-e30-t13` holds a caselist path
removed whole by its sha256: a new upload there is refused on import, and a revision waiting in the
download inbox is taken out with the removal. It says what still needs the removal run again: a
team's disclosures, which hold no path, and any import made by a build older than the hold. It
tightens the policy, so under [Review and change control](#review-and-change-control) it takes
effect on merge.

Version 1.9 makes three corrections and one addition, and loosens nothing:

- It removes the last places that called a weekly archive cumulative: the scope, the source
  register and the measured shapes under the dev exception. `v1-e30-t17` corrected the code and
  the runbooks; version 1.6 corrected one sentence of [Removal](#removal).
- [Personal data](#personal-data) rule 6, the report table and [What removal does](#removal) name
  the records kept beside the suppression list and the removal log since `v1-e30-t13`, `t15`,
  `t16` and `t14`. None identifies anyone.
- [Shared content](#removal) says that a camp file's later upload another holder keeps is withdrawn
  from its camp path, as `v1-e30-t14` built.

The last tightens the policy, so under [Review and change control](#review-and-change-control)
version 1.9 takes effect on merge, and merging its pull request records the approval below.

Version 1.10 lets the team's own debaters see disclosed and camp cards for the first time, through
the student search pilot (E39, v1.7). It adds the [E39 gate](#e39--student-evidence-search-pilot-v17),
the pilot's place in [Personal data](#personal-data) (where personal data may live, what it may show,
and who has access), two rows in [Retention](#retention), the pilot in Attribution rule 5, and the
answer to [open question 6](#open-questions): the school's activities director and IT approved the
tool for students. It loosens the policy, since V1 access was the operator's alone, so under
[Review and change control](#review-and-change-control) it needs the coach's approval: Charlie
directed the pilot on 2026-10-19, and merging its pull request records the approval below. No
student is given an account until every item of the E39 gate is met.

Version 1.11 takes the provenance line out of the text of built files, copied cards and downloaded
cards (Attribution rules 2 and 5, the E39 gate's items 6 and 7, Permitted use 3 and the report
table). The line is still shown on the pilot's card page, and the provenance is still on record, in
a built file's sidecar and in the pilot's audit record, so removal is unchanged. Charlie decided it
on 2026-10-22: the team's own files are disclosed on the caselist, and republishing other schools'
names and team codes in them is clutter. It shows less identity outside the platform and changes
what attribution looks like, so it is recorded as approved by the coach, and merging its pull
request records the approval below.

Version 1.12 lets the weekly run move off the coach's Mac into the team's AWS account
([ADR-0020](../adr/0020-weekly-caselist-run-in-the-cloud.md), epic E40), so that an unplugged laptop
never stops the debaters seeing updated evidence. Charlie decided it on 2026-10-22. It changes the
[E34 gate](#e34--automated-caselist-download-v12)'s access rule, item 3: for the cloud run the
Tabroom password and the `caselist_token` are stored in Secrets Manager under a KMS key of their
own, only the scheduled login job's role can read the password, only the run's role reads the token,
and every read is in CloudTrail. It changes item 8: the job may run as one scheduled task in the
account, one runner at a time, with the operator still accountable. Because the run holds a working
copy of the store while it runs, it also adds that copy, deleted when the run's task stops, to
[Scope](#scope), to the places personal data may live, to
[Prohibited uses](#prohibited-uses) 10 and to the [dev exception](#dev-environment-exception)'s
locations, and adds the run's run-state bundle to [Retention](#retention) and to what a
[removal](#removal) rewrites. [Clause 12](#clause-register) records that the maintainer was told
of the move on 2026-10-23 and is fine with it. It loosens the policy, since the password was never stored before and
the job ran only on the operator's machine, so under
[Review and change control](#review-and-change-control) it needs the coach's approval, and merging
its pull request records the approval below. Nothing else changes: the rate limit, the weekly cadence,
the `401`/`403` rule, the suppression list and every rule on personal data stand as they were.

Version 1.13 lets an argument landscape report (E32) quote a team's own analytic text word for
word: plan texts, counterplan texts, kritik alternatives and roles of the ballot. Charlie decided
it on 2026-10-24, from the coach's review of the first Policy report, choosing that a text only one
team reads may be quoted too, since disclosure already publishes it on OpenCaselist. It changes
[Permitted uses](#permitted-uses) 2 and the circuit-wide row of "What a report may show". Such a
quote never stands beside a school or team code. The report that carries it stays on the
operator's machine and in the private buckets' `reports/` prefix, never on the public site or in
the repository, and fixtures committed to the repository stay synthetic. A quoted text is derived
from its source like any other artefact (Permitted uses 4), so a [removal](#removal) of the source
removes it from the next report built. It loosens the policy, since no report quoted a team's
own words before, so under [Review and change control](#review-and-change-control) it needs the
coach's approval, and merging its pull request records the approval below. Nothing else changes.

Version 1.14 lets the per-school landscape view (E32) link each team to its public OpenCaselist
team page, `https://opencaselist.com/<caselist>/<school>/<team code>`, the form the student search
pilot already uses (`debate_core.domain.search_source_links`). Charlie decided it on 2026-10-24, so
the team can find where each DA, CP and K is read and open that team's disclosures before a
tournament. The link is built from the caselist, the school and the team code alone, which the view
already shows, so it discloses nothing new: no tournament, round, debater or document path. It
changes the per-school row of "What a report may show". The view stays on the operator's machine and
in the private buckets' `reports/` prefix. It loosens the policy, since that row allowed nothing
beyond school and team code before, so under [Review and change control](#review-and-change-control)
it needs the coach's approval, and merging its pull request records the approval below. Nothing
else changes.

Version 1.15 lets a file recipe that `files suggest` drafts (E33, `v1-e33-t03`) name a pin's school
and team code, as a built file's sidecar already may. A pin narrows only as far as it must, least
personal first: side, then tournament, then round, and a school and team code only where two teams
disclosed the same bytes. Charlie decided it on 2026-10-24, from the PM's ruling on `v1-e33-t03`'s
question. A recipe lives under the data directory's `files/` on the operator's machine, is never
written inside a git working tree, and loses every such field when published (`v1-e33-t05`). It
changes "Where personal data is allowed to live" and adds a row to "What a report may show". It
loosens the policy, since no recipe named a team before, so under
[Review and change control](#review-and-change-control) it needs the coach's approval, and merging
its pull request records the approval below. Nothing else changes.

Version 1.16 lets the student search pilot (E39) show the newest published argument landscape
report and its per-school view to the team's signed-in debaters and coach, on landscape pages of
its own (`v1-e39-t17`). Charlie decided it on 2026-10-25, so the team can read the reports in the
tool it already uses rather than as files on the operator's machine, choosing that every signed-in
member sees both. The pages carry nothing a report or view does not already hold under versions
1.13 and 1.14, and they meet the pilot's gate, with item 11 added. It changes
[Permitted uses](#permitted-uses) 2, both landscape rows of "What a report may show", the access
paragraph, and the E39 gate. It loosens the policy, since the reports were the operator's alone
before, so under [Review and change control](#review-and-change-control) it needs the coach's
approval, and merging its pull request records the approval below. Nothing else changes.

Version 1.17 keeps earlier seasons' disclosures, from 2021-22 on, as backfiles: a reservoir of
evidence the team can search and build files from on later topics and events. Charlie decided it on
2026-10-25: cards from earlier topics are used on current ones and on future LD and PF topics, and
OpenCaselist still publishes those seasons. The two-season window was this policy's own choice, not
a term of the source (the clause register holds no term on retention). Backfiles keep every other
rule: the terms, the rate limit, removal at once and in full, the suppression list, and the same
provenance line on the pilot. They are never classified into positions or reported per school, and
per-school views still end with their season's window. Seasons before 2021-22 are not imported. It
changes [Permitted uses](#permitted-uses) (a new use 8), [Retention](#retention) and
[open question 7](#open-questions). It loosens the policy, since nothing was kept past two seasons
before, so under [Review and change control](#review-and-change-control) it needs the coach's
approval, and merging its pull request records the approval below. Nothing else changes.

Version 1.18 names two working copies that the cloud cutover and the backfile imports make, and
keeps each for one step only. A **working copy restored on the operator's machine** from a bucket,
for the cutover's comparison or a hand publish to prod (`caselist restore-run-state`,
`v1-e40-t06`), is kept for the length of that step and then deleted, as the runbook that restores it
already does. A **one-off backfile import's working copy** on a cloud task's ephemeral storage
(version 1.17's backfiles, imported in the cloud because the operator's machine lacks the space) is
kept for the length of that task, as the weekly run's is. Both hold the same data as the stores they
were restored from or import into, under the same rules. Charlie decided the cloud import on
2026-10-25, and the PM adopted the restored copy's sentence from `v1-e40-t06`'s review. It changes
[Scope](#scope), "Where personal data is allowed to live", [Retention](#retention) and the
[Dev environment exception](#dev-environment-exception)'s limit 3. It names places data may live
that the policy did not name before. Version 1.18 also lets at most two pilot
validation students hold dev pilot accounts until the pilot's promotion to prod ([Dev environment
exception](#dev-environment-exception) limits 1 and 2): Charlie decided it on 2026-10-25, after
the PM found that two students he had given dev accounts to validate the pilot were outside limit 2
as written. Every E39 gate item holds for them on dev, and their dev accounts are removed at the
promotion. Both changes loosen the policy, so under
[Review and change control](#review-and-change-control) it needs the coach's approval, and merging
its pull request records the approval below. Nothing else changes.

Version 1.19 records four decisions of 2026-10-30. **Zero retention:** Bedrock's account data
retention mode is `none` in the three regions a call can run in, set by the operator after the
coach's decision of 2026-10-27, with every model the account can call checked under it, the
operator's other project's included ([Model provider use](#model-provider-use) condition 2; open
question 4, the written terms, stays open). **OpenEv camp files:** topic years from 2021 on are kept
as backfiles once they age out, as the caselists' seasons are, and earlier topic years are purged
([Retention](#retention)). **Backfile classifications:** a season that becomes a backfile loses its
classification state with its per-school views, since backfiles are never classified
([Retention](#retention), "Backfiles"). **Restored copies:** a working copy restored on the
operator's machine may also serve a landscape report (`v1-e40-t17`), for the length of that step
("Where personal data is allowed to live", [Retention](#retention)). It also adds a one-off backfile
import's working copy to [Prohibited uses](#prohibited-uses) 10, the one place version 1.18 missed
(`v1-e40-t09`). Keeping camp files longer and a third purpose for a restored copy loosen the policy;
the others tighten it or record a fact. Charlie approved version 1.19 on 2026-10-30, and merging its
pull request records the approval below. Nothing else changes.

Version 1.20 resolves [open question 4](#open-questions), the gate on model classification of the
real corpus ([E32](#e32--model-classification-of-the-corpus) item 2). It records AWS's data
retention and data protection pages, read 2026-11-01, Bedrock's zero-retention mode set on
2026-10-30, and the operator's check of 2026-11-01 that no model-invocation logging is configured in
any of the three regions a call can run in. A written no-training term was looked for in those pages
and in the Amazon Bedrock section of the AWS Service Terms and not found; the coach decided that zero
retention with no logging suffices ([Model provider use](#model-provider-use) condition 2, reworded
to say what is recorded). It loosens the policy, so it needs the coach's approval: Charlie approved
version 1.20 on 2026-11-01, and merging its pull request records the approval below. Nothing else
changes.

Version 1.21 records an incident and tightens [Model provider use](#model-provider-use) condition 1.
On 2026-11-01, during `v1-e32-t39` (the model evaluation's diagnosis), the operator pasted the
evaluation's terminal hit listing into the task session, against the runbook's instruction. The
listing named other teams' tournaments and team codes found in heading paths and cassettes, each
with up to four words of surrounding text. Nothing from it was written to any file, commit,
document, test or memory; the counts recorded came from the command's JSON alone. The safeguards:
the runbook's warning is now in bold before the command; the JSON carries marks that answer what the
listing was needed for; `v1-e32-t40`'s scrub and scan fixes reduce the listing to the names the
scrub misses; and condition 1 now says that a development or PM session is not the ModelRouter.
It tightens a rule, so it takes effect on merge, and merging its pull request records Charlie's
approval below. Nothing else changes.

Version 1.22 loosens [Model provider use](#model-provider-use) condition 1, by the coach's decision
of 2026-11-02: a tag, a plan text or a counterplan text may go to a development or PM session,
because each is a summary of an argument. Evidence bodies, cites, and school names, team codes and
debater names still never do. It also records the close of version 1.21's incident's follow-up: on
2026-11-02 hspolicy26's four model cassettes recorded under prompt 1.0.0, which held the 9 names the
scrub had missed (condition 4), were deleted with `landscape cassettes --delete` after their last
use. It loosens a rule, so it needs the coach's approval: Charlie approved version 1.22 on
2026-11-02, and merging its pull request records the approval below.

Version 1.23 loosens [What a report may show](#personal-data), by the coach's decision of 2026-11-05:
the per-school view may show, beside each position a team's disclosures hold, the tournament, round
and side of each disclosure whose file holds it, as disclosed. Round reports on OpenCaselist often
name only what a team went for in the last rebuttal, while its disclosed files carry everything it
read; the coach and the team's debaters need to see what evidence a team reads and produces, round
by round. The student search pilot's provenance line already shows the same fields to the same
audience (version 1.11). The view stays in the private buckets' `reports/` prefix and on the pilot's
landscape pages, for the team's signed-in members only; nothing new reaches the public site, the
repository, a log or a model prompt; the circuit-wide report still shows no identity; and a removal,
the purge and the season window reach the view's new file as they reach the rest of it
(`v1-e32-t54`). It loosens a rule, so it needs the coach's approval: Charlie approved version 1.23 on
2026-11-05, and merging its pull request records the approval below.

Version 1.24 changes [Attribution](#attribution) rule 2, by the coach's decision of 2026-11-12: a
disclosed card's provenance line names its season in words after the caselist slug, from the year
the season starts, so a card from an earlier season's backfile (`v1-e39-t18`) says which season it
came from, and a current card reads the same way. It adds no field about a person, school or team,
and changes nothing about where the line is shown or who sees it. Charlie approved version 1.24 on
2026-11-12, and merging its pull request records the approval below. Until the change ships, the
pilot's lines are unchanged.

Version 1.25 lets students the coach has granted cut cards from public articles on the tub (E42,
ADR-0021). It adds a permitted use, a model-provider rule, retention and a gate. It changes
nothing about disclosed or camp cards. Charlie approved version 1.25 on 2026-12-17, and merging
its pull request records the approval below.

Version 1.26 says which model providers may receive the text of a public article the coach cuts from the command line
(ADR-0023). Those cuts were already outside this policy. It changes nothing about disclosed or camp cards or a student's
web cut, which go to Amazon Bedrock only. Charlie approved version 1.26 on 2026-12-25, and merging its pull request
records the approval below.

Version 1.27 lets a student's web cut go to Claude through Anthropic's own service as well as to Amazon Bedrock, for
choosing the passage and marking it up and for nothing else (ADR-0023). It says what Anthropic may keep and for how long,
and adds to retention and to the E42 gate what the school, the students and the public are told. Anthropic's pages were
read on 2026-12-26. It changes nothing about disclosed or camp cards, which go to Amazon Bedrock only. Charlie approved
version 1.27 on 2026-12-26, and merging its pull request records the approval below.

Version 1.28 lets the landscape pages keep the last bundle published on each earlier topic, beside the newest one, and
lets a model write a short summary of each position in a landscape report, through Amazon Bedrock only. Charlie approved
version 1.28 on 2026-12-26, and merging its pull request records the approval below.

Version 1.29 records the school's answer on web cutting ([open question 6](#open-questions)) and in the E42
gate's item 1. It is a record: no rule changes, and the rest of that gate still has to be met. The facts are the coach's,
of 2026-12-26, and merging its pull request records the approval below.

Version 1.30 lets a coach read every student's web cuts by name, and keeps them for 90 days instead of 7 (`v1-e42-t23`,
ADR-0021). It changes the [personal data](#personal-data) table and adds a rule there, and changes
[retention](#retention) and items 4, 6 and 8 of the [E42 gate](#e42--students-cut-a-card-on-the-tub-v19). Its rule and its
90 days hold in an environment from the day the tub with that task is deployed there, and the earlier rule holds until
then. No student had cutting when it was approved. It loosens a rule, so it needs the coach's approval: Charlie approved
version 1.30 on 2026-12-27, and merging its pull request records the approval below.

Version 1.31 lets a student copy or download a card whose words were checked but whose author, title, publication or date
the site could not confirm, with a mark in the cite for the student to replace (`v1-e42-t26`, ADR-0006 and ADR-0021). It
changes item 7 of the [E42 gate](#e42--students-cut-a-card-on-the-tub-v19) and nothing else. It holds in an environment
from the day that task is live there, and the earlier rule holds until then. No student had cutting when it was approved.
It loosens a rule, so it needs the coach's approval: Charlie approved version 1.31 on 2026-12-28, and merging its pull
request records the approval below.

Version 1.32 asks the student to finish such a cite first (`v1-e42-t27`, ADR-0006 and ADR-0021). The card can't be copied or
downloaded until each missing part is typed in, or the student says that the article gives no author or no date, and the
cite says which parts were added by hand. It puts its sentences in place of version 1.31's in item 7 of the
[E42 gate](#e42--students-cut-a-card-on-the-tub-v19) and changes nothing else. It holds in an environment from the day that
task is live there. No student had cutting when it was approved. It keeps something new that a student types, so it needs
the coach's approval: Charlie approved version 1.32 on 2026-12-28, and merging its pull request records the approval below.

Version 1.33 says how long a landscape report's files stay on the operator's machine while they are copied from dev to prod
(`v1-e32-t72`): for the length of the two steps, and deleted at the end, after a stop too. It adds that rule to
[retention](#retention), and it holds from the merge of its pull request, which comes before the copy is first run. The rows
for web cuts in [personal data](#personal-data) and retention now also name the parts of the cite the student typed in, which
item 7 of the [E42 gate](#e42--students-cut-a-card-on-the-tub-v19) already covers. That is kept as long as the card, in an
environment from the day `v1-e42-t27` is live there. Nothing else changes. Charlie approved the words of both on
2026-12-28, and merging its pull request records the approval below.

Version 1.34 changes one sentence in item 6 of the [E42 gate](#e42--students-cut-a-card-on-the-tub-v19). The sentence was
written for cuts that go to Anthropic's own service, and the version of the tool that LD debaters start on runs on Amazon's
service instead. The page now has to name the company that receives a cut and say how long that company keeps it, whichever
of the two it is. The page did so already, so nothing on it changes, and no other rule does. It holds from the merge of its
pull request. Charlie approved version 1.34 on 2026-12-29, and merging its pull request records the approval below.

Version 1.35 lets the student search pilot count how often each student uses it, and lets a coach see the counts by name
(`v1-e42-t30`). It adds the rule to [personal data](#personal-data) and one row to [retention](#retention), and changes nothing
else. The counts are numbers. The [access audit](#e39--student-evidence-search-pilot-v17), which names cards, stays as it is,
and the site can't read it. It holds in an environment from the day that task is live there. Charlie approved the words of the
rule on 2026-12-28. The sentence that says from when, and the retention row, were written after that, and Charlie approves them
by the merge of its pull request.

Version 1.36 says where a position's description and its summary written by AI may stand in the per-school view, and how long
saved summaries are kept (`v1-e32-t70`). It adds a sentence to the [per-school row](#personal-data) and one row to
[retention](#retention), and changes no other rule. The summaries themselves are version 1.28's, and none is shown to a
debater until the coach has read a sample and accepted it. Charlie approved its words, and merging its pull request records
the approval below.

Version 1.37 lets a student send a coach a feature request, and lets coaches read it (`v1-e42-t31`). It adds the rule to
[personal data](#personal-data) and one row to [retention](#retention). The rule on usage counts now says that removing an
account erases the requests too. Nothing else changes. The site has no way to post on GitHub. If it gets one later, that is
another version of this policy. It holds in an environment from the day that task is live there. Charlie approved the words of
the rule on 2026-12-28, and those of its last sentence, on posting by hand, of the sentence that says from when and of the row
on 2026-12-30. Merging its pull request records the approval below.

Version 1.38 lets a model choose the role of a card that a landscape report counts under a disadvantage or an advantage
and that no team labelled, through Amazon Bedrock only (`v1-e32-t76`). It adds one paragraph to [Model provider
use](#model-provider-use) and changes no other rule. A role a model chose is marked as sorted by AI, and none is shown
to a debater until the coach has checked a sample and accepted it. It loosens a rule, so it needs the coach's approval:
Charlie approved its words on 2026-12-31, and merging its pull request records the approval below.

Version 1.39 lets the site ask a student to review it, at most once in 30 days, and lets coaches read the answers
(`v1-e42-t32`). It adds the rule to [personal data](#personal-data) and one row to [retention](#retention), and the rule on
usage counts now says that removing an account erases the reviews too. Nothing else changes. Charlie approved the words of the
rule on 2026-12-28. The sentence that says from when, the row and the note in question 6 were written after that, and Charlie
approves them by the merge of its pull request.

Version 1.40 lets the test of the card roles (`v1-e32-t76`) send a model at most 300 cards that teams did label, with
the label's words taken out, and lets the model be told whether the position is an advantage or a disadvantage. It adds
two sentences to the paragraph on roles of cards in [Model provider use](#model-provider-use) and changes no other rule.
It loosens a rule, so it needs the coach's approval: Charlie approved its words on 2027-01-01, and merging its pull
request records the approval below.

Version 1.41 changes one sentence in item 6 of the [E42 gate](#e42--students-cut-a-card-on-the-tub-v19) (`v1-e42-t10`).
The Cut a card page now has to tell the student that an AI model also looks in the article for the author's credentials.
For that page the model is sent nothing new: the article already goes to it. The page says so in an environment from the
day the tub with a pinned `cite.choose` is deployed there, and no model is asked for credentials on a student's cut
before then. It also corrects what [question 6](#open-questions) records of the school's answer on surveys
(`v1-e42-t32`): the coach had asked about surveys for another purpose. It also adds two sentences to condition 4 of
[Model provider use](#model-provider-use) for the summaries of positions (`v1-e32-t70`) and the roles of cards
(`v1-e32-t76`): a debater's name typed in a tag can't be recognized and may be sent with it. That loosens a rule, so it
needs the coach's approval, and Charlie approved its words on 2027-01-01. It changes no other rule. Charlie approved the
sentence on the Cut a card page on 2026-12-31 and the correction on 2027-01-01, and merging its pull request records the
approval below.

The standing rule for every future version: until this table records an approval of that version,
nothing this policy governs may happen under it.

| Field | Value |
|---|---|
| Policy version | 1.41 (2027-01-01); 1.40 (2027-01-01); 1.39 (on the merge of its pull request); 1.38 (2026-12-31); 1.37, 1.36 and 1.35 (each on the merge of its pull request); 1.34 (2026-12-29); 1.33, 1.32 and 1.31 (2026-12-28); 1.30 (2026-12-27); 1.29 (on the merge of its pull request); 1.28 and 1.27 (2026-12-26); 1.26 (2026-12-25); 1.25 (2026-12-17); 1.24 (2026-11-12); 1.23 (2026-11-05); 1.22 (2026-11-02); 1.21 and 1.20 (2026-11-01); 1.19 (2026-10-30); 1.18, 1.17 and 1.16 (2026-10-25); 1.15, 1.14 and 1.13 (2026-10-24); 1.12 and 1.11 (2026-10-22); 1.10 (2026-10-19); 1.9 (2026-10-15); 1.8 (2026-10-13); 1.7 (2026-10-11); 1.6 and 1.5 (2026-10-10); 1.4 and 1.3 approved 2026-10-01, 1.3 including version 1.2's correction to rule 3; 1.0 and 1.1 approved 2026-09-19 |
| Approved by | Charlie Clark |
| Role | Product owner and head coach |
| Approval date | 2027-01-01 (version 1.41); 2027-01-01 (version 1.40); On the merge of its pull request (version 1.39); 2026-12-31 (version 1.38); on the merge of its pull request (versions 1.37, 1.36 and 1.35); 2026-12-29 (version 1.34); 2026-12-28 (versions 1.33, 1.32 and 1.31); 2026-12-27 (version 1.30); on the merge of its pull request (version 1.29); 2026-12-26 (versions 1.28 and 1.27); 2026-12-25 (version 1.26); 2026-12-17 (version 1.25); 2026-11-12 (version 1.24); 2026-11-05 (version 1.23); 2026-11-02 (version 1.22); 2026-11-01 (versions 1.20 and 1.21); 2026-10-30 (version 1.19); 2026-10-25 (versions 1.18, 1.17 and 1.16; 1.15, 1.14 and 1.13: 2026-10-24; 1.12 and 1.11: 2026-10-22; 1.10: 2026-10-19; 1.9: 2026-10-15; 1.8: 2026-10-13; 1.7: 2026-10-11; 1.5 and 1.6: 2026-10-10; 1.3 and 1.4: 2026-10-01; 1.0 and 1.1: 2026-09-19) |
| Scope of approval | Sections [Scope](#scope) through [Review and change control](#review-and-change-control) of version 1.41, including the [clause register](#clause-register) read 2026-09-19 and the [community disclosure norms](#community-disclosure-norms), both confirmed by Charlie |
| Open questions resolved at approval | **5** — removal contact address is `ctcb57@gmail.com`. **7** — two-season retention stands. **8** — resolved by a PM spec change to v1-e29-t03 / v1-e30-t07. **2** (version 1.1) — maintainer confirmed scheduled API downloads at 10 file downloads per minute. **6** (version 1.10) — the school's activities director and IT approved the tool for students; no district review for the E39 pilot. **4** (version 1.20) — zero retention and no invocation logging recorded, by the coach's decision without a written no-training term. **6** (version 1.29) — the activities director and IT approved students' web cuts using Anthropic, with no conditions |
| Open questions accepted as known gaps | **1** — OpenCaselist privacy page unread. **3** — OpenEv distribution and per-camp terms unread |
| Open questions left open | **6** — for the V2 tub, if its scope goes beyond the pilot's |

A later version is approved by editing this table in a pull request, with the version bumped in
the header and in [Review and change control](#review-and-change-control).

## References

- [docs/runbooks/caselist-removal.md](../runbooks/caselist-removal.md) — the removal procedure.
- [ADR-0013: Two environments and dev→main promotion](../adr/0013-two-environments-and-dev-main-promotion.md)
  — the synthetic-data-only rule this policy takes a narrow exception to.
- [ADR-0006: Exact-source evidence verification](../adr/0006-exact-source-evidence-verification.md)
  — why disclosed cards are never platform-verified.
- [ADR-0005: Bedrock behind a model router](../adr/0005-bedrock-behind-model-router.md) — the only
  path by which disclosed text may reach a model.
- [ADR-0003: S3 as source of truth for raw artifacts](../adr/0003-s3-source-of-truth-for-raw-artifacts.md).
- [ADR-0020: The weekly caselist run in the cloud](../adr/0020-weekly-caselist-run-in-the-cloud.md)
  — where the cloud run's credentials and state live, and who can read them (version 1.12).
- Architecture proposal
  [§9 Search and Retrieval](../architecture/architecture_proposal.md#9-search-and-retrieval-architecture)
  (opponent data),
  [§13 Opponent intelligence](../architecture/architecture_proposal.md#13-v3-detailed-architecture),
  [§14 Security, Privacy, and Student Safety](../architecture/architecture_proposal.md#14-security-privacy-and-student-safety),
  [§19 Risks and Mitigations](../architecture/architecture_proposal.md#19-risks-and-mitigations),
  [§21 External Service Assumptions](../architecture/architecture_proposal.md#21-external-service-assumptions-and-references).
- Specs that depend on this policy: `plan_specs/v1/e30-caselist-ingestion/` (t03 importer, t05
  publish, t06 backfill, t07 removal), `plan_specs/v1/e32-argument-landscape/t02-position-classification.yaml`,
  `plan_specs/v1/e33-file-builder/t02-lossless-card-writer.yaml`,
  `plan_specs/v1/e34-caselist-sync/t01-caselist-api-client.yaml`,
  `plan_specs/v1/e40-cloud-caselist-run/` (the weekly run in the cloud),
  `plan_specs/v2/e35-debate-tub/t05-tub-access-and-removal.yaml`.
