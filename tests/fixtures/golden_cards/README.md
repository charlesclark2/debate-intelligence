# Golden card corpus: what is kept here, and what is not

This folder holds E09's golden cases (`v1-e09-t01-golden-card-fixtures`), on the terms of the PM's
rulings of 2026-11-14. `INDEX.md` lists the cases; `scripts/import_golden_card.py` writes them.

## The team's cards are here

* Each case holds **one card**, copied out of a team file and scrubbed, never a whole file. The rule
  of 2026-10-26 (no team file is copied into the repository in any form) still stands; one scrubbed
  excerpt of a card the coach vouches for is outside it.
* Only cards **the coach cut or re-cut**, and **reviewed for names** by the coach (the product
  owner's ruling of 2026-11-14). A debater's own cut is not picked, nor is a card copied from
  another program, the caselist or a camp file, and the listing leaves out the `Opencaselist` and
  `Camp Files` folders entirely. The import asks the coach about each pick and refuses a card the
  coach does not confirm, and `case.json` records the answer (`coach_cut_and_reviewed_for_names`).
  That attestation is the control on names. A roster denylist is optional and off by default.
* **One exception: `ld-019`'s selection is a tool's cut, not the coach's** (the coach's decision and the
  PM's ruling of 2026-12-22, `v1-e09-t37`). The coach kept the cut, re-underlined it and reviewed it for
  names. Its `case.json` says so with `"selection_origin": "tool-cut"`, which no other case has. Its
  selection is the whole saved article, so an answer that selects everything scores 1.0 on it. Reports and
  comparisons therefore also print held-out selection F1 without it, for information only.
* Every import strips the document metadata, comments and tracked-change authors and the cutter
  mark at the end of the cite, and `import_golden_card.py check` fails on any metadata it finds.
* One allowance, in `expected.docx` only (PM ruling of 2026-11-16): the renderer's own name,
  `debate-research`, as author and last editor, and its three card-manifest custom XML parts
  (`customXml/item1.xml`, `customXml/itemProps1.xml`, `customXml/_rels/item1.xml.rels`). Any
  person's name, any other metadata, and the same name or parts in `team-card.docx` still fail.
  `tests/golden/test_label_golden_card.py` pins both halves.

## The source pages are not

The repository is public, so **no source page or snapshot enters it**, in this folder or anywhere
else. Each case's `case.json` records what identifies the page instead: the snapshot's SHA-256, raw
and normalized, its URL, the fetch date and access status. Its `expected.json` holds the card's
offsets into it.

The snapshots themselves live in a local fixtures folder outside the repository, on the operator's
machine. The operator's `import_golden_card.py check`, given that folder, verifies each digest and
reproduces the card's evidence from the offsets. CI never sees a snapshot. A source that is
paywalled, private (behind a login) or disallowed by robots is dropped from the corpus, not kept
as a case with a local snapshot.

That rule holds for every case in this folder, and the scripts enforce it. The separate kritik set has
**one written exception**, for one source the coach copies by hand; its terms are in
`../golden_cards_kritik/README.md` (the PM's ruling of 2026-12-24, `v1-e09-t24`).

## The set has versions

A score means something only beside others from the same labels. So the set has versions
(`v1-e09-t37`, the PM's rulings of 2026-12-22), listed in `tests/evals/card_spans/golden_sets/versions.json`
with each one's two digests: the golden set's (tags, articles, selections, underlining and card types) and
the split's. This folder is the current version, **version 3**. No score on one version is ever compared with
a score on another; every tool refuses.

* **Version 1 is frozen** in `tests/evals/card_spans/golden_sets/version-1/`: the offsets, needs and snapshot
  digests that scoring reads, with no evidence text and no cite. Its files are never edited, and a test holds
  them byte for byte. The reports scored on version 1 replay against it. `ld-011`'s saved article stays in
  the local snapshots folder for that reason.
* **Version 2 is frozen too,** in `golden_sets/version-2/` (`v1-e09-t39`, 2026-12-26), as it was before any
  card changed for version 3.
* **Changing any label, tag, article or type here makes a new version.** The harness stops on a set that
  `versions.json` does not list. To make version 4: freeze version 3 as version 2 is frozen, change the
  cards, list the new digests and set `current`. New reports then take `__golden-4` in their names.
* **The cite set stays on version 1** (`tests/evals/cites/cite_gold.json` says so). `ld-011` was retired for
  its card, not for its page.

| Version 2's change | What it was |
|---|---|
| `ld-007` | two underlines added and two removed; its last sentence finished, past a footnote, not underlined |
| `pf-001` | eight one- and two-word underlines removed |
| `pf-003` | starts at its paragraph's first word; new tag |
| `pf-021` | a new cut of two paragraphs, underlined anew; new tag |
| `ld-011` → `ld-019` | retired, and replaced on the held-out split |

| Version 3's change (`v1-e09-t39`, 2026-12-26) | What it was |
|---|---|
| `ld-003`, `ld-013`, `pf-022` | new tags; `ld-003` and `pf-022` are also shorter |
| `ld-016` | ends at 876 words, before the paragraphs on other minerals |
| `ld-017` | runs one section further, to 2,437 words |
| `pf-010` | shorter, with the figure that proves its tag underlined |
| `pf-001`, `pf-026` | shorter: they stop once the claim is proved |
| `ld-020` to `ld-024`, `policy-018` to `policy-022` | ten cards added, seven on dev and three held-out |

`ld-025` was imported for version 3 and taken out before it was merged: its label left out article text between its two
parts, and the coach's rule is that a card never does. No case moved between splits. Each added card is the coach's own cut or re-cut, confirmed one by one, so it
grades selection as well as underlining. `ld-019` is still the only card whose selection is a tool's.

**A coach's repair is applied by a command, never by hand:** `import_golden_card.py repair` reads the
approved text from a file kept outside the repository and changes `team-card.docx`. It writes nothing
unless every quoted stretch is found exactly once. Two kinds of repair have keys of their own: `extend` runs a
card on into the words that follow it on the page, and `website_lines` takes out exact lines the website put
in a pasted card, and refuses if what is left is not the page's own unbroken text. The labels and the render are then made again as for
any card.

**No card leaves out the article's own text** (`v1-e09-t69`). A gap is what the saved page has between two parts of a
card's label and the card does not hold. `import_golden_card.py record` and `repair` and `label_golden_card.py` print
every gap by case ID, place, size and kind, never its words. `import_golden_card.py check --snapshots` does the same for
the whole set. The kind is read from the saved page: a heading, page furniture (a page header or footer, a footnote, a
caption or credit, an ad, a share line, a related link), punctuation alone, or the author's running text. A gap the
script cannot place, or one that mixes running text with anything else, is running text.

A gap of running text is refused: the card is not recorded and gets no label. The only way past is the coach's approval
of that one gap, typed in the terminal when the script asks by case ID. `case.json` keeps the approval in
`approved_gaps`: the gap's place, its size and the date. When the page, the place or the size changes, the coach is asked
again.

## What each case holds

| File | What it is | Written by |
|---|---|---|
| `team-card.docx` | The coach's card, scrubbed | `import_golden_card.py import` |
| `case.json` | Event, season, source type, length, cut, research need, the coach's attestation, and `snapshot`: the digests, URL, fetch date and access status. `selection_origin` only when the selection is not the coach's own cut. `approved_gaps` only when the coach approved leaving out some of the article's text: each gap's place, size and date | `import`, then `import_golden_card.py record` |
| `expected.json` | The card: its segments and its underline and highlight spans as offsets into the snapshot, and the team's tag, cite and research need. Never evidence text | `label_golden_card.py` |
| `expected.docx` | The card rendered in `team-default` from `expected.json` and the snapshot, with the verifier's verdict | `label_golden_card.py --render-expected` |

The span labels are the coach's own: every card is one the coach cut or re-cut, so its underlining
and highlighting are carried over as they are, onto the snapshot's characters. A span's purpose
is recorded only where the team's format profile defines what a markup kind means, and is never
invented (PM ruling of 2026-11-16). Today every purpose is null: `team-default` sets sizes and a
highlight colour that its style profile counts as a reading colour, but a span's purpose can only
be claim, warrant, internal link or impact, and no profile maps a markup kind to one of those.

**What "reproduce" means** (ac2, the PM's ruling of 2026-11-20). A case's offsets reproduce the
coach's card in the platform's card-fingerprint matching form, the normalization
`debate_core.evidence.fingerprints.normalize_for_matching` applies to exact card fingerprints:
Unicode NFKC, casefold, every quotation mark one `'` or `"`, every dash `-`, invisible characters
removed. Whitespace, Verbatim's condense pilcrow `¶` and a hyphen that breaks a word at a line end
are not compared, and every letter, digit and other punctuation mark must match. It is matching
only: the offsets point only into the snapshot, and a case's evidence is always the snapshot's own
characters. `label_golden_card.py` and `import_golden_card.py check --snapshots` compare in the
same form.

**Case IDs are never reused** (the PM's ruling of 2026-11-20). The importer numbers each event's
cases after the highest number ever given in it, and `INDEX.md`'s last line lists every retired
ID: a case whose source `record` dropped, or one `import_golden_card.py retire` took out because
it does not label. An ID in an earlier report therefore always names the card it named then.

`expected.docx` carries the verifier's real verdict. The cite is the team's, typed by hand, so no
citation field is verified and every render is UNVERIFIED (`CITATION_UNVERIFIED`) with its banner.
Nothing sets VERIFIED by hand. A render is never edited by hand. It is regenerated, in one of two
ways (`v1-e09-t02-docx-golden-tests`, the PM's ruling of 2026-12-02):

* **after a change upstream of the renderer** (the labels, the card model, the verdict, citations
  harvested from the snapshots): the operator runs `label_golden_card.py --render-expected` over the
  snapshots, then `--check`;
* **after an intended change to the renderer:** `uv run pytest tests/golden --update-goldens`
  renders each case's recorded card again, with no snapshot, and is refused when `CI` is set. The
  coach reviews every rewritten `expected.docx` in the pull request.

CI checks, with no snapshot:

* the structure (`tests/golden/test_corpus_structure.py`);
* the scrub (`tests/golden/test_fixture_scrubbed.py`);
* each `expected.docx` against today's renderer, by replaying the card it records, and that card
  against `expected.json` and `case.json` in offsets (`tests/golden/test_docx_goldens.py`).

Only the operator's checks read the snapshots. `import_golden_card.py check --snapshots` checks the
offsets against them and prints every gap, and `label_golden_card.py --render-expected --check` checks every render
against them, comparing structure, not bytes. `tests/golden/README.md` says what each check catches.

`v1-e04-t06`'s rule that every fixture is synthetic, and `v1-e04-t07`'s prohibition on committing
a real page, hold here as everywhere.
