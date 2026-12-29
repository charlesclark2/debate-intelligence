#!/usr/bin/env python3
"""Find golden-card candidates in the team's season folders, and copy the coach's picks into the repo.

`v1-e09-t01-golden-card-fixtures` builds the corpus the E09 evaluations are measured on: 24 to 30
cards the coach cut or re-cut, about a third each Policy, LD and PF, from every kind of source,
short and long.
The coach picks them; this script does the two mechanical steps around that choice.

## `list`: a shortlist the coach picks from

It walks the season folders read-only, parses every `.docx` with the platform's own parser
(:class:`~debate_core.integrations.docx_parser.DebateDocxParser`, the reading every other tool
uses, so a card here is a card everywhere), and classifies each whole card. It writes a balanced
shortlist of about 45 to a folder **outside the repository**, and prints counts only.

    uv run python scripts/import_golden_card.py list \\
        ~/Documents/debate/2024-2025 ~/Documents/debate/2025-2026 ~/Documents/debate/2026-2027 \\
        --output ~/golden-card-shortlist

The folder gets `shortlist.md`, for the coach to read (each candidate's ID, tag, cite and the first
words of its body), and `candidates.json`, which `import` reads to find each pick again (its file's
path and SHA-256 and its paragraphs). Both name files and carry team text, so the script refuses a
folder inside the repository. The terminal gets counts by event, season, source type, length band
and omission cut, and nothing else: no tag, cite, card text, name, path or file name.

**Which files.** Every `.docx` below the inputs, chosen exactly as
`scripts/analyze_team_formatting.py` chooses them (its `select_files`): Word lock files, byte-identical
duplicates and files under a folder named by `--exclude-dir` are left out. The defaults exclude
`Opencaselist` and `Camp Files`, the folders that hold other programs' files inside a season folder.

**Event** comes from the folder names, by `scripts/select_eval_files.py`'s rule: the outermost folder
whose name says LD (`LD`, `Lincoln`), PF (`PF`, `PFD`, `Public Forum`) or Policy. **Season** is the
nearest folder named like `2025-2026`. What that cannot tell, and does not guess: a file in a folder
that names no event (`Practice Speech`, a season folder's own root) is skipped and counted; a file
filed under one event but written for another is read as the folder's event; a folder whose name
says two events is read as the first rule that matches, LD before PF before Policy.

**Source type** comes from the cite: its link's host first, then the words of the publication.

* *government*: a `.gov` or `.mil` host or a national government's own domain (`.gov.uk`,
  `.gc.ca`, `europa.eu`), an intergovernmental body's (`un.org`, `who.int`, `imf.org`,
  `worldbank.org`, `oecd.org`, `nato.int`), or words such as `Congressional Research Service`,
  `Department of`, `Government Accountability Office`, `Ministry of`;
* *journal*: a DOI, a publisher's or index's host (`jstor.org`, `sciencedirect.com`,
  `springer.com`, `wiley.com`, `tandfonline.com`, `sagepub.com`, `academic.oup.com`, …), or words
  such as `Journal of`, `Law Review`, `Quarterly`, `Vol.`;
* *think tank*: a research institute's host (`brookings.edu`, `rand.org`, `csis.org`, `cfr.org`,
  `heritage.org`, `cato.org`, …) or words such as `Institute`, `Foundation`, `Center for`;
* *news*: a news organisation's host (`nytimes.com`, `reuters.com`, `apnews.com`, …) or its name;
* *unknown* otherwise. A host the tables do not know and a cite whose words say nothing are not
  guessed at: a university page, a blog, a company's site and a cite with no publication are unknown.

**Length band**: *short* when the body is one paragraph, *multi-paragraph* when it is more.
**Omission cut**: the body holds one of the style profile's ellipsis markers (`…`, `...`, `[…]`,
`[...]`, `***`). It cannot tell an ellipsis the cutter typed from one the author printed.

**Which cards** are candidates: whole cards (`FULL`, never a disclosure's first and last words),
with a tag and a cite, a body of at least :data:`MINIMUM_BODY_WORDS` words, a link or a DOI in the
cite (the source has to be fetched again), and nothing the lossless copier refuses (a table, a
picture, a text box, a footnote). Every card left out is counted by its first failing reason.

**The shortlist** takes about a third per event and, within an event, goes round every pairing of
source type and length band in turn, alternating cards with and without an omission cut, one card
per file until no other file is left. Candidates are taken in the order of their IDs, which are
keyed digests (below) and say nothing about who wrote a card or what it says.

**Candidate IDs** are stable: the event and the first ten hex digits of an HMAC-SHA256, under the
parser evaluation's digest key (`tests/evals/parser/digests.py`), of the file's bytes and the card's
first paragraph. The same file gives the same IDs on every run, and an ID joins to nothing without
the key, so one can be pasted into a command, a report or a case's `case.json`.

## `import`: the picked cards, scrubbed, into `tests/fixtures/golden_cards/`

    uv run python scripts/import_golden_card.py import --shortlist ~/golden-card-shortlist \\
        --ids policy-0a1b2c3d4e ld-...

For each ID it first asks the coach, in the terminal and by ID only, whether the coach cut or re-cut
the card and reviewed it for names (the product owner's ruling of 2026-11-14: debaters' own cuts are
not picked, and this attestation is the control in place of a roster denylist). Only `yes` imports
it; any other answer, or no terminal to ask in, refuses the pick, and `case.json` records the
attestation as `coach_cut_and_reviewed_for_names`. Then it re-reads the file (refusing one whose
bytes changed since the listing), finds the card again, and writes `<case_id>/team-card.docx` and
`<case_id>/case.json` under the fixtures folder, case ids numbered per event (`policy-001`,
`ld-001`, `pf-001`), then rewrites `INDEX.md`. The corpus's terms are in its `README.md`.

**A number is never given twice** (the PM's ruling of 2026-11-20). Each new case takes the number
after the highest ever given in its event: the highest of the corpus's cases and of the retired IDs
`INDEX.md`'s last line lists. A case leaves the corpus only by `record` (its source dropped) or
`retire` (below), and both add its ID to that line, so an ID in an earlier report always names the
card it named then.

The excerpt is the source package cut down to the card's own paragraphs: the source's style table,
numbering, theme and settings are kept, so the card looks as it was cut, and every other part
is left behind (headers and footers, comments, `people.xml`, custom XML, footnotes, media, the
extended properties, the settings part's template link and document variables). Then it is scrubbed:

* **cutter marks**: initials or a school code trailing the cite (`//JS`, `\\\\AD`, `[QZX JS]`,
  `(JS)`, `] -JS`, two to four capitals after the cite's closing link or bracket, a word or joined
  initials after the bracket that holds the link, or capitals after a comma), removed with the comma
  before them and a symbol after them, unless they are a file type, a wire, a country or an
  agency (`[PDF]`, `(AP)`, :data:`NOT_CUTTER_MARKS`), or, after a comma, a degree, a state or a
  university;
* **document metadata, comments and tracked-change authors**, by
  `scripts/scrub_docx_fixture.py`'s `scrub_package`: `docProps` author, `lastModifiedBy`, title and
  the rest blanked, comment markup removed, every `w:author` written `Redacted`;
* **an optional denylist**, only when `--denylist` names one, by the same scrub, and verified by
  it: a name left anywhere deletes the output.

The first two run on every import, denylist or not. With a denylist, a card whose body holds a
listed entry is refused, because replacing it would change the evidence the case exists to hold.
The excerpt is parsed again and must read as one card with the
source card's body text and formatting spans exactly; otherwise it is refused. What it prints per
case is counts of what was removed, never the removed text. A refusal names the ID and a reason
code, never the card.

`case.json` records the event, season, source type, length band, omission cut, the cite's link (the
source to record at the next step) and the research need: the card's tag, which says what the card
is for, written through the denylist when one is given. The coach may rewrite it when labelling.

## The denylist: optional, off by default

The product owner's ruling of 2026-11-14 replaced the roster denylist with the coach's attestation,
so `import` and `check` run without one, and none is read unless `--denylist` names it. A denylist
named that way is a plain text file outside the repository, one entry per line (names, school and
team codes, initials). Blank lines are ignored. Matching ignores case and spacing, and an entry of
four characters or fewer matches only as a whole word. **A named denylist that is missing, empty or
inside the repository is an error**: asking for a check and getting none would pass everything.

## `check`: no fixture carries metadata

    uv run python scripts/import_golden_card.py check

Reads every file under the fixtures folder: each `.docx` must carry no author or `lastModifiedBy`,
no company or manager, no comments or people part, and no tracked-change author but `Redacted`.
The one author allowed is the renderer's own name, `debate-research`, and only in a case's
`expected.docx`, which the platform's renderer wrote and which names the tool, never a person.
With `--denylist`, no file may hold a listed entry either. It prints counts, whether a denylist was
used, and the case paths that fail, never what matched.

With `--snapshots <folder>` it also checks every case against its source snapshot, the integrity
check of ac2 (the PM's amendment of 2026-11-14): each case's copy in the folder must be there and
hash to the digests `case.json` records, its text must be what the current normalizer makes of it,
and the case's `expected.json` offsets must reproduce the team card's evidence from it
(`scripts/golden_snapshots.py` says how both sides are compared). A missing snapshot, a changed
digest, a case with no offsets and offsets that do not reproduce the card each fail the check, by
case ID and reason, never by text.

It also prints every gap of every case: what the saved page has between two parts of the label and the
card does not hold, by case ID, place, size and kind (`v1-e09-t69`; `scripts/golden_gaps.py` says how each
kind is told). A gap of the author's running text with no approval in `case.json` fails the check. The
check asks nobody.

## `record`: each case's source snapshot, copied out of the store

    uv run python scripts/import_golden_card.py record --fetches ~/golden-card-fetches \\
        --store ~/.debate-research/dev --snapshots ~/.debate-intelligence/golden-snapshots

After the operator has run `debate-research fetch <source link> --json > <fetches>/<case_id>.json`
for every case, `record` reads each case's report:

* **ACCESSIBLE**, retrieved from the publisher: the snapshot is loaded from the store, every hash
  checked, its copy is written to `<snapshots>/<case_id>/`, and `case.json` gets its record
  (`snapshot`: URL, canonical and final URL, fetch date, access status, the raw bytes' SHA-256 and
  size, the normalized text's and the stored document's SHA-256, versions, paragraph count);
* **PAYWALLED, BLOCKED, ROBOTS_DISALLOWED, NOT_FOUND or UNSUPPORTED_TYPE**: the case is dropped from
  the corpus, its folder removed. A metered, truncated or registration-walled page is PAYWALLED;
* **ERROR**, a missing or unreadable report, or a report for another link: nothing happens to the
  case; fetch it again. An ERROR case is fetched again once (the PM's ruling of 2026-11-19), and
  `--drop-errors`, given after that retry, drops a case whose report is still ERROR. It changes
  nothing else.

Without `--execute` it is a dry run: it reads the reports and the store and prints what it would
do, and writes nothing (working agreement 11). The store's database is opened read-only. The
snapshot folder must be outside the repository and every worktree. It prints counts and case IDs,
never a page's text, title or host: the reports by access status, then by the case's source type
and access status (every source type listed, so a kind with no surviving case shows), then each
case dropped or not recorded. A dropped case's ID is retired (`INDEX.md`'s last line).

This is where a card first meets its saved page, so each gap it leaves there is printed. **A gap of the
author's running text is refused**: with `--execute` the coach is asked in the terminal, by case ID, about
each such gap on its own, and a case with one that is not approved is not recorded. Only `yes` approves,
no terminal approves nothing, and no option skips the question. `case.json` records an approval as the
gap's place, its size and the date (`approved_gaps`), never its text. It counts for that gap only: when
the page, the place or the size changes, the coach is asked again. A dry run asks nobody and says which
gaps are not approved.

## `retire`: take cases out of the corpus

    uv run python scripts/import_golden_card.py retire ld-014 pf-017 --execute

For a case that is in the corpus but cannot stay in it, such as one `label_golden_card.py` does
not label: removes its folder and adds its ID to `INDEX.md`'s retired line, so the number is never
given again. Every ID must be a case in the corpus, or nothing is retired (exit 2). Without
`--execute` it is a dry run that prints what it would retire. It prints case IDs only.

## `repair`: a coach's approved repair

    uv run python scripts/import_golden_card.py repair --approved ~/golden-card-repairs.json \\
        [--store ~/.debate-research/dev] [--execute]

Changes a case's `team-card.docx`, and what `case.json` says of it, as the coach approved. The
approved text is a JSON file **outside the repository** (`golden-card-repair/1`): for each case a new
`tag`; a `selection` the card is cut down to; `start_at_paragraph`; words to `append` after an
omission mark; words that directly follow the card on the page, to `extend` it with no mark; and
underlining to `add`, `remove` or have `only`. A stretch is its own text, or its
`from` and `through` words. Stretches are found in the comparison form labels are made in, as whole
words, and must be found exactly once where they are asked for; `remove` looks only among underlined
words. An `extend` that does not start at the page's next word after the card is refused, and its
words are plain. `website_lines` takes out lines of the website that were pasted into a card (an ad, a
related link), each given exactly and in full, in an entry of its own. It is refused if a line stands on
the saved page or at the card's start or end, or if what is left is not one unbroken passage of the page;
the marks on what stays do not move.

Every word written comes from the card or from the stored page, never from the file, except the tag and a
new case's cite. Highlighting is not touched.

An entry with `new` in place of a `case_id` adds a case from a page already in the store, in the
look of a `template` case, under the event's next unused number. It says where its selection came
from (`selection_origin`), and is refused without the coach's confirmation or with what looks like
a cutter's mark in its cite.

Each gap a repaired card leaves on its page is printed, and one of running text is asked about as `record`
asks; one that is not approved refuses the whole file.

If one entry does not apply exactly, nothing is written (exit 1). It prints case IDs, kinds of
change, gaps and reasons, never text. Label and render the cases afterwards with `label_golden_card.py`.

## `review`: the coach's sign-off sheet

    uv run python scripts/import_golden_card.py review --output ~/golden-card-shortlist/review.md

Writes, outside the repository, ac5's sheet: one row per case (ID, event, season, source type,
research need and the card's tag), then a sign-off line (the PM's ruling of 2026-11-25). It holds
the cards' tags, so it refuses a path inside the repository, and prints only the case count.

Owned by `v1-e09-t01-golden-card-fixtures`.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import itertools
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from enum import StrEnum
from io import BytesIO
from pathlib import Path
from typing import Any, Final, TextIO
from urllib.parse import urlsplit
from xml.sax.saxutils import quoteattr

from lxml import etree

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import golden_snapshots as snapshots  # noqa: E402
import scrub_docx_fixture as scrub  # noqa: E402
from analyze_team_formatting import select_files  # noqa: E402
from golden_gaps import (  # noqa: E402
    ApproveGap,
    Gap,
    LabelProblem,
    LabelRefused,
    SavedPage,
    find_gaps,
    gaps_of_card,
    keep_approvals,
    settle_gaps,
    terminal_gap_approval,
)
from tests.evals.parser.digests import MissingDigestKeyError, keyed_digest, require_key  # noqa: E402

from debate_core.application.snapshot_service import LoadedSnapshot  # noqa: E402
from debate_core.domain.caselist import SourceDocument, SourceFormat, SourceOrigin  # noqa: E402
from debate_core.domain.debate_files import (  # noqa: E402
    CardCompleteness,
    ParsedCard,
    ParsedDocument,
)
from debate_core.domain.enums import AccessStatus  # noqa: E402
from debate_core.domain.style_profile import RunEmphasis, StructuralUnit  # noqa: E402
from debate_core.evidence.docx_manifest_part import (  # noqa: E402
    MANIFEST_PART_NAME,
    MANIFEST_PROPERTIES_PART_NAME,
)
from debate_core.evidence.docx_renderer import DOCUMENT_AUTHOR  # noqa: E402
from debate_core.integrations.docx_file_writer.base_template import load_base_template  # noqa: E402
from debate_core.integrations.docx_file_writer.package_writer import write_package  # noqa: E402
from debate_core.integrations.docx_file_writer.run_copier import (  # noqa: E402
    HyperlinkTargets,
    UnsupportedCard,
    copy_card,
    open_source,
)
from debate_core.integrations.docx_parser import (  # noqa: E402
    DebateDocxParser,
    open_debate_docx,
)
from debate_core.integrations.docx_parser.package import hardened_xml_parser  # noqa: E402
from debate_core.integrations.docx_parser.parser import body_paragraphs  # noqa: E402

__all__ = [
    "DEFAULT_EXCLUDED_FOLDERS",
    "DEFAULT_SHORTLIST_SIZE",
    "FIXTURES_DIR",
    "MINIMUM_BODY_WORDS",
    "NO_DENYLIST",
    "Candidate",
    "CheckReport",
    "DenylistError",
    "ImportRefused",
    "ImportedCase",
    "LengthBand",
    "Listing",
    "SourceType",
    "build_excerpt",
    "check_fixtures",
    "check_snapshots",
    "choose_shortlist",
    "classify_source",
    "count_lines",
    "has_omission_cut",
    "import_candidates",
    "length_band",
    "list_candidates",
    "load_denylist",
    "main",
    "metadata_problems",
    "read_shortlist",
    "record_lines",
    "record_sources",
    "render_index",
    "render_review",
    "repair_cases",
    "source_link",
    "strip_cutter_mark",
    "team_card",
    "write_case",
    "write_index",
    "write_shortlist",
]

FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"
DEFAULT_EXCLUDED_FOLDERS: Final = ("Opencaselist", "Camp Files")
DEFAULT_SHORTLIST_SIZE: Final = 45

#: The shortest body a candidate may have. A golden case is measured on its warrants; a body of a
#: sentence or two has too little to select from to say anything about a selection.
MINIMUM_BODY_WORDS: Final = 20

#: How many words of a body the shortlist shows, so the coach can recognise the card.
OPENING_WORDS: Final = 15

#: Hex digits of the keyed digest in a candidate ID.
CANDIDATE_DIGEST_LENGTH: Final = 10

EXCERPT_NAME: Final = "team-card.docx"
#: A case's expected render (`label_golden_card.py --render-expected`), written by the platform's
#: renderer, which names itself, :data:`RENDERER_AUTHOR`, as the document's author.
EXPECTED_RENDER_NAME: Final = "expected.docx"
RENDERER_AUTHOR: Final = DOCUMENT_AUTHOR
#: The parts a render embeds its card manifest in, and their relationships: ids, offsets and the
#: card the render shows, never a person.
RENDERER_PARTS: Final = frozenset(
    {
        MANIFEST_PART_NAME.lstrip("/"),
        MANIFEST_PROPERTIES_PART_NAME.lstrip("/"),
        "customXml/_rels/item1.xml.rels",
    }
)
CASE_NAME: Final = "case.json"
INDEX_NAME: Final = "INDEX.md"
SHORTLIST_NAME: Final = "shortlist.md"
CANDIDATES_NAME: Final = "candidates.json"

EVENTS: Final = ("Policy", "LD", "PF")
_EVENT_SLUGS: Final = {"Policy": "policy", "LD": "ld", "PF": "pf"}

W_NS: Final = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS: Final = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
RELS_NS: Final = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT_TYPES_NS: Final = "http://schemas.openxmlformats.org/package/2006/content-types"
CORE_NS: Final = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC_NS: Final = "http://purl.org/dc/elements/1.1/"
EXTENDED_NS: Final = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"

_OFFICE_DOCUMENT_REL: Final = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
)
_CORE_PROPERTIES_REL: Final = (
    "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
)
_HYPERLINK_REL_SUFFIX: Final = "/hyperlink"

#: The document part's relationships an excerpt keeps, by the last segment of their type: what the
#: card's look depends on, and nothing that can carry anything else.
_KEPT_DOCUMENT_RELATIONSHIPS: Final = frozenset(
    {"styles", "stylesWithEffects", "settings", "numbering", "theme"}
)

#: Settings a source's `settings.xml` carries that an excerpt drops: the template link (a path that
#: routinely holds a user name) and the document variables and mail merge an add-in fills in.
_DROPPED_SETTINGS: Final = frozenset({"attachedTemplate", "docVars", "mailMerge"})

#: A section's links to headers and footers, which the excerpt does not keep.
_DROPPED_SECTION_REFERENCES: Final = frozenset({"headerReference", "footerReference"})

#: What a denylisted entry becomes in a tag or cite: plainly a removal, not a pseudonym.
REDACTED: Final = scrub.REDACTED_AUTHOR


def _w(tag: str) -> str:
    return f"{{{W_NS}}}{tag}"


# --------------------------------------------------------------------------------------------
# Classifying a card
# --------------------------------------------------------------------------------------------


class SourceType(StrEnum):
    NEWS = "news"
    THINK_TANK = "think tank"
    GOVERNMENT = "government"
    JOURNAL = "journal"
    UNKNOWN = "unknown"


class LengthBand(StrEnum):
    SHORT = "short"
    MULTI_PARAGRAPH = "multi-paragraph"


#: Hosts by registered domain. A host matches its entry or any subdomain of it.
_HOSTS: Final[Mapping[SourceType, frozenset[str]]] = {
    SourceType.GOVERNMENT: frozenset(
        """
            europa.eu un.org who.int imf.org worldbank.org oecd.org nato.int wto.org iaea.org
            ipcc.ch federalreserve.gov congress.gov
            """.split()  # noqa: SIM905 - a word list, kept readable
    ),
    SourceType.JOURNAL: frozenset(
        """
            doi.org jstor.org sciencedirect.com springer.com link.springer.com wiley.com
            tandfonline.com sagepub.com academic.oup.com cambridge.org muse.jhu.edu nature.com
            science.org pnas.org thelancet.com nejm.org bmj.com ncbi.nlm.nih.gov
            pubmed.ncbi.nlm.nih.gov ssrn.com papers.ssrn.com arxiv.org mdpi.com frontiersin.org
            plos.org journals.plos.org heinonline.org elsevier.com ieee.org ieeexplore.ieee.org
            annualreviews.org degruyter.com emerald.com cell.com
            """.split()  # noqa: SIM905 - a word list, kept readable
    ),
    SourceType.THINK_TANK: frozenset(
        """
            brookings.edu rand.org csis.org cfr.org heritage.org cato.org aei.org
            carnegieendowment.org urban.org newamerica.org cnas.org atlanticcouncil.org hoover.org
            piie.com stimson.org chathamhouse.org wilsoncenter.org belfercenter.org
            americanprogress.org thirdway.org manhattan-institute.org niskanencenter.org epi.org
            cbpp.org taxfoundation.org brookings.org csbaonline.org iiss.org rusi.org sipri.org
            crisisgroup.org wri.org rff.org itif.org bipartisanpolicy.org pewresearch.org
            mercatus.org lawfaremedia.org warontherocks.com fpri.org hudson.org migrationpolicy.org
            cgdev.org energypolicy.columbia.edu csis-website-prod.s3.amazonaws.com
            """.split()  # noqa: SIM905 - a word list, kept readable
    ),
    SourceType.NEWS: frozenset(
        """
            nytimes.com washingtonpost.com wsj.com reuters.com apnews.com bloomberg.com ft.com
            economist.com theguardian.com bbc.com bbc.co.uk cnn.com npr.org politico.com politico.eu
            axios.com thehill.com foreignpolicy.com foreignaffairs.com vox.com theatlantic.com
            forbes.com cnbc.com usatoday.com latimes.com nbcnews.com cbsnews.com abcnews.go.com
            foxnews.com aljazeera.com time.com newsweek.com businessinsider.com nikkei.com
            asia.nikkei.com scmp.com theverge.com wired.com propublica.org defensenews.com
            breakingdefense.com thediplomat.com nationalinterest.org newyorker.com nymag.com
            slate.com salon.com huffpost.com marketwatch.com barrons.com fortune.com yahoo.com
            news.yahoo.com japantimes.co.jp telegraph.co.uk independent.co.uk dw.com france24.com
            theconversation.com eenews.net statnews.com insidehighered.com chronicle.com edweek.org
            semafor.com newrepublic.com nationalreview.com reason.com
            """.split()  # noqa: SIM905 - a word list, kept readable
    ),
}

#: Government hosts by suffix: a country's government domain, or a US one.
_GOVERNMENT_SUFFIXES: Final = (
    ".gov",
    ".mil",
    ".gov.uk",
    ".gc.ca",
    ".gov.au",
    ".govt.nz",
    ".gov.in",
    ".go.jp",
    ".int",
)

#: Words in a cite that name a kind of publisher, checked in this order when the host says nothing.
#: News organisations' names come first because a newspaper may be called a *Journal*; government
#: before think tank because an agency's *Office* or *Center* is still an agency; the words a
#: newspaper's title is made of (*Times*, *News*, *Daily*) last, because an agency's briefing or an
#: institute's newsletter uses them too.
_CITE_WORDS: Final[tuple[tuple[SourceType, re.Pattern[str]], ...]] = (
    (
        SourceType.NEWS,
        re.compile(
            r"\b(New York Times|NYT|Washington Post|Wall Street Journal|WSJ|Reuters|Associated Press|"
            r"Bloomberg|Financial Times|The Economist|Guardian|BBC|CNN|NPR|Politico|Axios|The Hill|"
            r"Foreign Policy|Foreign Affairs|Vox|The Atlantic|Forbes|CNBC|USA Today|Los Angeles Times|"
            r"NBC News|CBS News|ABC News|Fox News|Al Jazeera|Newsweek|Business Insider|ProPublica|"
            r"Defense News|Breaking Defense|The Diplomat|National Interest|New Yorker|"
            r"The Conversation)\b"
        ),
    ),
    (
        SourceType.GOVERNMENT,
        re.compile(
            r"\b(Congressional Research Service|CRS|Government Accountability Office|GAO|"
            r"Congressional Budget Office|CBO|Department of|Dept\.? of|Ministry of|Secretary of|"
            r"Federal Reserve|Office of the|Bureau of|Agency|Senate|House of Representatives|"
            r"Committee on|White House|Parliament|Supreme Court|Inspector General|"
            r"Environmental Protection Agency|EPA|Pentagon|Commission)\b"
        ),
    ),
    (
        SourceType.THINK_TANK,
        re.compile(
            r"\b(Brookings|RAND|CSIS|Council on Foreign Relations|Heritage Foundation|Cato|"
            r"American Enterprise Institute|Carnegie|Atlantic Council|Hoover|Chatham House|"
            r"Wilson Center|Belfer|Center for American Progress|Institute|Foundation|"
            r"Center for|Centre for|Council|Think Tank)\b"
        ),
    ),
    (
        SourceType.JOURNAL,
        re.compile(
            r"(\bJournal\b|\bLaw Review\b|\bL\. ?Rev\.|\bReview of\b|\bQuarterly\b|\bAnnals of\b|"
            r"\bProceedings of\b|\bVol\.|\bVolume \d|\bIssue \d|\bpp\. ?\d|\bdoi\b)",
            re.IGNORECASE,
        ),
    ),
    (SourceType.NEWS, re.compile(r"\b(Times|Tribune|Herald|Gazette|Chronicle|News|Daily|Magazine|Weekly)\b")),
)

_URL: Final = re.compile(r"(?:https?://|www\.)[^\s\]\)>\"'”’]+", re.IGNORECASE)
_DOI: Final = re.compile(r"\b10\.\d{4,9}/[^\s\]\)>\"'”’]+")


def source_link(full_cite: str) -> str | None:
    """The cite's first link, or its DOI as a `https://doi.org/` link, or None."""
    match = _URL.search(full_cite)
    if match:
        link = match.group(0).rstrip(".,;:")
        return link if link.lower().startswith("http") else f"https://{link}"
    doi = _DOI.search(full_cite)
    return f"https://doi.org/{doi.group(0).rstrip('.,;:')}" if doi else None


def _host(link: str) -> str:
    return (urlsplit(link).hostname or "").lower().removeprefix("www.")


def _host_type(host: str) -> SourceType | None:
    if not host:
        return None
    for source_type, hosts in _HOSTS.items():
        if any(host == known or host.endswith(f".{known}") for known in hosts):
            return source_type
    if host.endswith(_GOVERNMENT_SUFFIXES):
        return SourceType.GOVERNMENT
    return None


def classify_source(full_cite: str) -> SourceType:
    """News, think tank, government or journal, from the cite's link and then its words."""
    link = source_link(full_cite)
    if link is not None:
        by_host = _host_type(_host(link))
        if by_host is not None:
            return by_host
    if _DOI.search(full_cite):
        return SourceType.JOURNAL
    for source_type, words in _CITE_WORDS:
        if words.search(full_cite):
            return source_type
    return SourceType.UNKNOWN


def has_omission_cut(evidence_text: str, markers: Sequence[str]) -> bool:
    """Whether the body holds one of the profile's ellipsis markers."""
    return any(marker in evidence_text for marker in markers)


def length_band(body_paragraphs: int) -> LengthBand:
    return LengthBand.SHORT if body_paragraphs <= 1 else LengthBand.MULTI_PARAGRAPH


#: A cutter's mark at the end of a cite: initials or a school code behind `//` or `\\`, in a bracket
#: or parentheses of capitals, or behind a dash after the cite's closing bracket. The `//` form may
#: not follow a colon, so a link's `https://` is never read as one, and takes no dot or digit, so a
#: host or a date never is either.
_CUTTER_MARKS: Final = (
    re.compile(r"\s*(?<!:)(?://|\\\\)\s*[A-Za-z]{1,5}(?:[\s/-]+[A-Za-z]{1,5}){0,2}\s*$"),
    re.compile(r"\s*\[\s*[A-Z]{1,5}(?:[\s/-][A-Z]{1,5}){0,2}\s*\]\s*$"),
    re.compile(r"\s*\(\s*[A-Z]{1,5}(?:[\s/-][A-Z]{1,5}){0,2}\s*\)\s*$"),
    re.compile(r"(?<=[\])])\s*[-–—]{1,2}\s*[A-Z]{1,5}(?:[\s/][A-Z]{1,5})?\s*$"),
)
#: Two to four capitals after a link or a bracket that closes the cite: `https://example.org/a JS`,
#: `[..., 2026] JS`.
_MARK_AFTER_A_LINK: Final = re.compile(r"(?<=\S)\s+[A-Z]{2,4}\s*$")
#: Capitals after the year that ends what a closing bracket holds: `[…, accessed 7/12/2026 QZXMQ- JQT]`.
_MARK_AFTER_A_YEAR: Final = re.compile(r"(?<=\d{4})\s+[A-Z]{2,6}(?:\s*[-–—/ ]\s*[A-Z]{2,6}){0,2}\s*$")
#: A longer word right behind the slashes, alone or joined to others: `/ //quillonby`, `)//quillon-qz`.
#: It needs a space or a closing bracket before it, so a doubled slash inside a link is never one.
_LONG_MARK_BEHIND_SLASHES: Final = re.compile(
    r"(?:\s+|(?<=[\])]))(?://|\\\\)[A-Za-z]{1,20}(?:\s*[+|&-]\s*[A-Za-z]{1,20}){0,2}\s*$"
)
#: What may follow the bracket that holds the cite's link: one word of any case, or up to three joined
#: by a sign: `] quillon`, `] QZ + quillon`, `) qzx-|mqj|`. Two plain words are a title, and stay.
_MARK_AFTER_THE_LINKS_BRACKET: Final = re.compile(
    r"\s*\|?[A-Za-z]{1,20}\|?(?:\s*[+|&/-]+\s*\|?[A-Za-z]{1,20}\|?){0,2}\s*"
)
#: Capitals, or words joined by a plus or a bar, after a comma: `…/a, QZX`, `…/a/, qz + jx`.
_MARK_AFTER_A_COMMA: Final = re.compile(
    r"\s*,\s*(?:[A-Z]{2,6}(?:[\s/+|&-]+[A-Z]{1,6}){0,2}|[A-Za-z]{1,12}(?:\s*[+|]\s*[A-Za-z]{1,12}){1,2})\s*$"
)

#: Capitals a cite ends with that are not anybody's initials: a file type, a country, a wire, an
#: agency or a publisher's own abbreviation.
NOT_CUTTER_MARKS: Final = frozenset(
    """
        PDF HTML DOI URL AP UPI AFP UN US USA EU UK NATO GAO CRS CBO EPA DOD DOE OECD IMF WHO CSIS
        RAND AEI CFR NBER NYT WSJ BBC CNN NPR CNBC FT ABC CBS NBC REDACTED
        """.split()  # noqa: SIM905 - a word list, kept readable
)
#: Capitals that can end a cite after a comma, besides those above: degrees, a company's form, the
#: states and some universities.
_NOT_MARKS_AFTER_A_COMMA: Final = NOT_CUTTER_MARKS | frozenset(
    """
        BA BS MA MS MD JD LLB LLM MBA MFA MPA MPH MPP MSC PHD DPHIL EDD RN ESQ JR SR II III IV
        LLC LLP INC LTD PLC MIT UCLA USC NYU LSE UNC UVA CUNY SUNY
        AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MI MN MO MT NE NV NH NJ NM NY NC
        ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY
        """.split()  # noqa: SIM905 - a word list, kept readable
)


def _is_a_mark(text: str, words_of_its_own: frozenset[str] = NOT_CUTTER_MARKS) -> bool:
    words = re.findall(r"[A-Za-z]+", text)
    return bool(words) and not all(word.upper() in words_of_its_own for word in words)


def _without_symbols(text: str) -> str:
    """`text` without the spaces and symbols, such as an emoji, that it ends in."""
    end = len(text)
    while end and (
        text[end - 1].isspace() or unicodedata.category(text[end - 1]) in ("So", "Sk", "Mn", "Cf")
    ):
        end -= 1
    return text[:end]


def _links_bracket_end(cite: str) -> int | None:
    """Just past the last closing bracket of `cite`, when what that bracket holds has a link in it."""
    end = max(cite.rfind("]"), cite.rfind(")")) + 1
    depth = 0
    for position in range(end - 1, -1, -1):
        depth += (cite[position] in "])") - (cite[position] in "[(")
        if depth == 0:
            return end if _URL.search(cite, position, end) else None
    return None


def _cutter_mark(cite: str) -> tuple[int, int] | None:
    """Where the cutter's mark at the end of `cite` is, or None. Inside a closing bracket, the bracket is
    the cite's own (`v1-e09-t24`: the coach's cites end `. // QZX MQ]`). A comma before a mark, and a
    symbol after it, go with it (`v1-e09-t66`)."""
    text = _without_symbols(cite)
    comma = _MARK_AFTER_A_COMMA.search(text)
    if comma:
        if _is_a_mark(comma.group(0), _NOT_MARKS_AFTER_A_COMMA):
            return comma.start(), len(cite)
        return None
    for pattern in (*_CUTTER_MARKS, _LONG_MARK_BEHIND_SLASHES):
        match = pattern.search(text)
        if match and match.start() > 0 and _is_a_mark(match.group(0)):
            return match.start(), len(cite)
    match = _MARK_AFTER_A_LINK.search(text)
    if match and _is_a_mark(match.group(0)):
        before = text[: match.start()].split()
        if before and (before[-1].endswith(("]", ")")) or _URL.fullmatch(before[-1].rstrip(".,;:"))):
            return match.start(), len(cite)
    after = _links_bracket_end(text)
    if (
        after is not None
        and _MARK_AFTER_THE_LINKS_BRACKET.fullmatch(text, after)
        and _is_a_mark(text[after:])
    ):
        return after, len(cite)
    held = cite.rstrip().rstrip("])").rstrip()
    if held != cite.rstrip():
        inside = _without_symbols(held)
        comma = _MARK_AFTER_A_COMMA.search(inside)
        if comma:
            if _is_a_mark(comma.group(0), _NOT_MARKS_AFTER_A_COMMA):
                return comma.start(), len(held)
            return None
        for pattern in (_CUTTER_MARKS[0], _LONG_MARK_BEHIND_SLASHES, _MARK_AFTER_A_YEAR):
            match = pattern.search(inside)
            if match and match.start() > 0 and _is_a_mark(match.group(0)):
                return match.start(), len(held)
    return None


def strip_cutter_mark(cite: str) -> tuple[str, int]:
    """`cite` without a cutter's mark at its end, and how many marks were removed (0 or 1)."""
    mark = _cutter_mark(cite)
    return (cite, 0) if mark is None else (cite[: mark[0]] + cite[mark[1] :], 1)


# --------------------------------------------------------------------------------------------
# The denylist
# --------------------------------------------------------------------------------------------


class DenylistError(RuntimeError):
    """A denylist named with `--denylist` is missing, empty, inside the repository, or unreadable."""


#: What `import` and `check` use unless `--denylist` names a file (product owner's ruling,
#: 2026-11-14): no entries, so nothing is replaced, refused or reported for a name. The metadata,
#: comment and tracked-change scrub and the cutter-mark rule do not depend on it.
NO_DENYLIST: Final = scrub.ReplacementList(replacements=())


def _inside_repository(path: Path) -> bool:
    try:
        path.resolve().relative_to(REPO_ROOT.resolve())
    except ValueError:
        return False
    return True


def load_denylist(path: Path) -> scrub.ReplacementList:
    """Read the roster denylist: one entry per line, each replaced by `Redacted`.

    Never returns an empty list. A missing file, a file with no entries and a file inside the
    repository are errors, because a scrub against nothing passes everything.
    """
    if _inside_repository(path):
        raise DenylistError("the denylist names real students; it must live outside the repository")
    if not path.is_file():
        raise DenylistError(f"no denylist at {path}; create it first (one name or code per line)")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as error:
        raise DenylistError(f"the denylist at {path} cannot be read: {type(error).__name__}") from error
    entries = list(dict.fromkeys(" ".join(line.split()) for line in lines if line.strip()))
    if not entries:
        raise DenylistError(
            f"the denylist at {path} lists nothing; a scrub against nothing passes everything"
        )
    replacements = tuple(scrub.Replacement(find=entry, replace=REDACTED) for entry in entries)
    for replacement in replacements:
        if replacement.pattern.search(REDACTED):
            raise DenylistError(
                f"a denylist entry matches the word {REDACTED!r} itself; the scrub would never converge"
            )
    return scrub.ReplacementList(replacements=replacements, source_path=path)


# --------------------------------------------------------------------------------------------
# Listing candidates
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Candidate:
    """One card the coach may pick. Holds team text and a path: it is written only outside the repo."""

    candidate_id: str
    event: str
    season: str
    source_type: SourceType
    length_band: LengthBand
    omission_cut: bool
    body_words: int
    path: str
    sha256: str
    first_element_index: int
    last_element_index: int
    tag: str
    full_cite: str
    opening_words: str

    def to_json(self) -> dict[str, Any]:
        return asdict(self) | {"source_type": self.source_type.value, "length_band": self.length_band.value}

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Candidate:
        return cls(
            **{
                **data,
                "source_type": SourceType(data["source_type"]),
                "length_band": LengthBand(data["length_band"]),
            }
        )


@dataclass
class Listing:
    """What a walk of the season folders found. The counts are what reaches the terminal."""

    candidates: list[Candidate] = field(default_factory=list)
    files_read: int = 0
    skipped_files: Counter[str] = field(default_factory=Counter)
    cards_read: int = 0
    left_out: Counter[str] = field(default_factory=Counter)


LEFT_OUT_NOT_WHOLE: Final = "not a whole card (a disclosure's first and last words, or a cite alone)"
LEFT_OUT_NO_TAG: Final = "no tag"
LEFT_OUT_NO_CITE: Final = "no cite"
LEFT_OUT_SHORT_BODY: Final = f"a body under {MINIMUM_BODY_WORDS} words"
LEFT_OUT_NO_LINK: Final = "no link or DOI in the cite"
LEFT_OUT_UNCOPYABLE: Final = "holds a table, picture, text box or footnote the copier refuses"
SKIPPED_UNPARSABLE: Final = "the parser refuses the file"

#: The day the parser is told a team file was seen. A team file has no snapshot; nothing here reads it.
_UNDATED: Final = date(2000, 1, 1)


def _source_document(content: bytes, sha256: str) -> SourceDocument:
    # A team file is neither a caselist disclosure nor a camp release; the origin only feeds the
    # provenance of the parsed cards, which nothing here keeps, so it is read as a camp file's.
    return SourceDocument(
        sha256=sha256,
        byte_size=len(content),
        source_format=SourceFormat.DOCX,
        origin=SourceOrigin.OPENEV,
        caselist=None,
        first_seen_snapshot=_UNDATED,
        last_seen_snapshot=_UNDATED,
    )


def _parse(parser: DebateDocxParser, content: bytes) -> ParsedDocument | None:
    sha256 = hashlib.sha256(content).hexdigest()
    parsed = parser.parse(content, _source_document(content, sha256), source_path="team-file.docx")
    return parsed if isinstance(parsed, ParsedDocument) else None


def _units(document: ParsedDocument) -> Callable[[int], StructuralUnit]:
    by_index = {section.element_index: section.unit for section in document.sections}
    return lambda index: by_index.get(index, StructuralUnit.OTHER)


def _body_paragraph_count(document: ParsedDocument, card: ParsedCard) -> int:
    first, last = card.provenance.first_element_index, card.provenance.last_element_index
    return sum(
        1
        for section in document.sections
        if first <= section.element_index <= last
        and section.unit is StructuralUnit.EVIDENCE
        and section.text.strip()
    )


def _left_out_because(card: ParsedCard) -> str | None:
    if card.completeness is not CardCompleteness.FULL:
        return LEFT_OUT_NOT_WHOLE
    if card.tag is None:
        return LEFT_OUT_NO_TAG
    if not card.full_cite.strip():
        return LEFT_OUT_NO_CITE
    if len(card.evidence_text.split()) < MINIMUM_BODY_WORDS:
        return LEFT_OUT_SHORT_BODY
    if source_link(card.full_cite) is None:
        return LEFT_OUT_NO_LINK
    return None


def candidate_id(event: str, content: bytes, first_element_index: int, key: bytes) -> str:
    digest = keyed_digest(content + f"\0{first_element_index}".encode(), key)
    return f"{_EVENT_SLUGS[event]}-{digest[:CANDIDATE_DIGEST_LENGTH]}"


@dataclass(frozen=True)
class _FileToRead:
    path: Path
    season: str
    event: str
    content: bytes


@dataclass
class _FileRead:
    candidates: list[Candidate] = field(default_factory=list)
    cards_read: int = 0
    left_out: Counter[str] = field(default_factory=Counter)
    parsed: bool = True


_WORKER_PARSER: DebateDocxParser | None = None


def _read_one_file(item: _FileToRead, key: bytes) -> _FileRead:
    global _WORKER_PARSER  # noqa: PLW0603 - one parser per worker process
    if _WORKER_PARSER is None:
        _WORKER_PARSER = DebateDocxParser()
    parser = _WORKER_PARSER
    document = _parse(parser, item.content)
    result = _FileRead()
    if document is None:
        result.parsed = False
        return result
    markers = parser.profile.cite.wiki_ellipsis_markers
    units = _units(document)
    base_style_ids = load_base_template().style_ids
    opened = None
    sha256 = hashlib.sha256(item.content).hexdigest()
    for card in document.cards:
        result.cards_read += 1
        reason = _left_out_because(card)
        if reason is None:
            if opened is None:
                opened = open_source(item.content)
            copied = copy_card(
                opened,
                first_element_index=card.provenance.first_element_index,
                last_element_index=card.provenance.last_element_index,
                units=units,
                profile=parser.profile,
                base_style_ids=base_style_ids,
                hyperlinks=HyperlinkTargets(),
            )
            if isinstance(copied, UnsupportedCard):
                reason = LEFT_OUT_UNCOPYABLE
        if reason is not None:
            result.left_out[reason] += 1
            continue
        assert card.tag is not None
        words = card.evidence_text.split()
        result.candidates.append(
            Candidate(
                candidate_id=candidate_id(item.event, item.content, card.provenance.first_element_index, key),
                event=item.event,
                season=item.season,
                source_type=classify_source(card.full_cite),
                length_band=length_band(_body_paragraph_count(document, card)),
                omission_cut=has_omission_cut(card.evidence_text, markers),
                body_words=len(words),
                path=str(item.path),
                sha256=sha256,
                first_element_index=card.provenance.first_element_index,
                last_element_index=card.provenance.last_element_index,
                tag=card.tag,
                full_cite=card.full_cite,
                opening_words=" ".join(words[:OPENING_WORDS]),
            )
        )
    return result


def list_candidates(
    inputs: Sequence[Path], exclude_dirs: Iterable[str], key: bytes, *, workers: int = 1
) -> Listing:
    """Every candidate card below `inputs`, with counts of everything left out."""
    selection = select_files(inputs, exclude_dirs)
    listing = Listing(files_read=len(selection.files), skipped_files=Counter(selection.skipped))
    items = [_FileToRead(f.path, f.season, f.event, f.content) for f in selection.files]
    if workers <= 1:
        reads = [_read_one_file(item, key) for item in items]
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            reads = list(pool.map(_read_one_file, items, [key] * len(items)))
    for read in reads:
        if not read.parsed:
            listing.skipped_files[SKIPPED_UNPARSABLE] += 1
            listing.files_read -= 1
            continue
        listing.cards_read += read.cards_read
        listing.left_out.update(read.left_out)
        listing.candidates.extend(read.candidates)
    listing.candidates.sort(key=lambda candidate: candidate.candidate_id)
    return listing


# --------------------------------------------------------------------------------------------
# The shortlist
# --------------------------------------------------------------------------------------------


def _event_shares(size: int) -> dict[str, int]:
    share, extra = divmod(size, len(EVENTS))
    return {event: share + (1 if position < extra else 0) for position, event in enumerate(EVENTS)}


_Bucket = tuple[SourceType, LengthBand]


def _pick_for_event(pool: Sequence[Candidate], share: int) -> list[Candidate]:
    """Round the event's source-type and length-band buckets, cuts alternating, new files first."""
    buckets: dict[_Bucket, list[Candidate]] = {
        (source_type, band): [c for c in pool if c.source_type is source_type and c.length_band is band]
        for source_type in SourceType
        for band in LengthBand
    }
    last_cut: dict[_Bucket, bool] = {}
    files_used: set[str] = set()
    picked: list[Candidate] = []
    for new_file_only in (True, False):
        progress = True
        while len(picked) < share and progress:
            progress = False
            for bucket, waiting in buckets.items():
                if len(picked) >= share:
                    break
                options = [c for c in waiting if not new_file_only or c.path not in files_used]
                if not options:
                    continue
                wanted_cut = not last_cut.get(bucket, False)
                pick = next((c for c in options if c.omission_cut is wanted_cut), options[0])
                waiting.remove(pick)
                last_cut[bucket] = pick.omission_cut
                files_used.add(pick.path)
                picked.append(pick)
                progress = True
    return picked


def choose_shortlist(candidates: Sequence[Candidate], size: int = DEFAULT_SHORTLIST_SIZE) -> list[Candidate]:
    """About a third per event, round every source type and length band, cuts alternating.

    Deterministic: the same candidates give the same shortlist, taken in candidate-ID order.
    """
    chosen: list[Candidate] = []
    for event, share in _event_shares(size).items():
        pool = sorted((c for c in candidates if c.event == event), key=lambda c: c.candidate_id)
        chosen.extend(_pick_for_event(pool, share))
    return chosen


def write_shortlist(directory: Path, shortlist: Sequence[Candidate]) -> None:
    """Write `shortlist.md` and `candidates.json` to `directory`, which must be outside the repo."""
    if _inside_repository(directory):
        raise SystemExit("the shortlist names files and carries team text; write it outside the repository")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / CANDIDATES_NAME).write_text(
        json.dumps([candidate.to_json() for candidate in shortlist], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (directory / SHORTLIST_NAME).write_text(_render_shortlist(shortlist), encoding="utf-8")


def _render_shortlist(shortlist: Sequence[Candidate]) -> str:
    lines = [
        "# Golden card shortlist",
        "",
        "Local to this machine: never commit, paste or send this file. It names the team's files.",
        "",
        "Pick 24 to 30 by ID, about a third per event, with every source type, short and",
        "multi-paragraph cards, and some cards with an omission cut. Pick only cards the coach cut",
        "or re-cut (never a debater's own cut, another program's card, the caselist's or a camp",
        "file's), whose source is still free to read with no paywall or login. Read each pick for",
        "names before importing it. Then run the import with the picked IDs: it asks about each one",
        "by ID, and only `yes` imports the card.",
        "",
    ]
    for event in EVENTS:
        picks = [c for c in shortlist if c.event == event]
        lines += [f"## {event} ({len(picks)})", ""]
        for c in picks:
            lines += [
                f"### {c.candidate_id}",
                "",
                f"- {c.season}, {c.source_type.value}, {c.length_band.value}, "
                f"{'omission cut' if c.omission_cut else 'no omission cut'}, {c.body_words} words",
                f"- Tag: {c.tag}",
                f"- Cite: {c.full_cite}",
                f"- Opens: {c.opening_words} ...",
                "",
            ]
    return "\n".join(lines)


def read_shortlist(directory: Path) -> list[Candidate]:
    data = json.loads((directory / CANDIDATES_NAME).read_text(encoding="utf-8"))
    return [Candidate.from_json(item) for item in data]


def _table(title: str, counts: Mapping[str, int]) -> list[str]:
    lines = [title]
    lines += [f"  {name}: {count}" for name, count in sorted(counts.items())] or ["  none"]
    return lines


def count_lines(listing: Listing, shortlist: Sequence[Candidate]) -> list[str]:
    """What `list` prints: counts only, safe to send to the PM."""

    def by(cards: Sequence[Candidate], key: Callable[[Candidate], str]) -> Counter[str]:
        return Counter(key(card) for card in cards)

    lines = [
        f"files read: {listing.files_read}",
        *_table("files skipped:", listing.skipped_files),
        f"cards read: {listing.cards_read}",
        *_table("cards left out, by first reason:", listing.left_out),
        f"candidates: {len(listing.candidates)}",
    ]
    for title, cards in (("candidates", listing.candidates), ("shortlist", shortlist)):
        lines += _table(f"{title} by event:", by(cards, lambda c: c.event))
        lines += _table(f"{title} by season:", by(cards, lambda c: c.season))
        lines += _table(f"{title} by source type:", by(cards, lambda c: c.source_type.value))
        lines += _table(f"{title} by length band:", by(cards, lambda c: c.length_band.value))
        lines += _table(
            f"{title} by omission cut:",
            by(cards, lambda c: "omission cut" if c.omission_cut else "no omission cut"),
        )
        lines += _table(
            f"{title} by event and source type:", by(cards, lambda c: f"{c.event}, {c.source_type.value}")
        )
    lines.append(f"shortlist: {len(shortlist)}")
    return lines


# --------------------------------------------------------------------------------------------
# The excerpt
# --------------------------------------------------------------------------------------------


def _parse_xml(data: bytes) -> etree._Element:
    return etree.fromstring(data, parser=hardened_xml_parser())


def _serialize(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _remove_text(paragraph: etree._Element, start: int, end: int) -> None:
    """Take the characters from `start` to `end` out of a paragraph, over however many runs they span."""
    offset = 0
    for node in paragraph.iter(_w("t")):
        text = node.text or ""
        first, last = max(0, start - offset), max(0, end - offset)
        if first < len(text) and last > 0:
            node.text = text[:first] + text[last:] or None
        offset += len(text)


def _paragraph_text(paragraph: etree._Element) -> str:
    return "".join(node.text or "" for node in paragraph.iter(_w("t")))


def _part_for_target(target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    parts: list[str] = ["word"]
    for segment in target.split("/"):
        if segment == "..":
            if parts:
                parts.pop()
        elif segment and segment != ".":
            parts.append(segment)
    return "/".join(parts)


def _references(paragraphs: Iterable[etree._Element]) -> set[str]:
    referenced: set[str] = set()
    for paragraph in paragraphs:
        for element in paragraph.iter():
            for name, value in element.attrib.items():
                if str(name).startswith(f"{{{R_NS}}}"):
                    referenced.add(str(value))
    return referenced


@dataclass(frozen=True)
class _Excerpt:
    content: bytes
    cutter_marks_removed: int
    parts_left_behind: int


def build_excerpt(content: bytes, card: ParsedCard, units: Callable[[int], StructuralUnit]) -> _Excerpt:
    """The source package cut down to `card`'s paragraphs, its cite's cutter mark removed.

    Not yet scrubbed: :func:`import_candidates` scrubs it. Keeps the source's own styles, numbering,
    theme and settings, so the card looks as the team cut it, and nothing else.
    """
    package = open_debate_docx(content)
    paragraphs = body_paragraphs(package.body)
    first, last = card.provenance.first_element_index, card.provenance.last_element_index
    kept = [paragraphs[index].element for index in range(first, last + 1)]
    copies = [etree.fromstring(etree.tostring(paragraph)) for paragraph in kept]

    cutter_marks = 0
    cite_positions = [
        position
        for position, index in enumerate(range(first, last + 1))
        if units(index) is StructuralUnit.CITE
    ]
    if cite_positions:
        cite = copies[cite_positions[-1]]
        mark = _cutter_mark(_paragraph_text(cite))
        if mark is not None:
            cutter_marks = 1
            _remove_text(cite, *mark)

    with zipfile.ZipFile(BytesIO(content)) as archive:
        names = [info.filename for info in archive.infolist() if not info.is_dir()]
        parts = {name: archive.read(name) for name in names}

    source_root = package.body.getparent()
    assert source_root is not None
    # The source's own root, namespaces and all, with nothing in its body but the card.
    document = etree.fromstring(etree.tostring(source_root), parser=hardened_xml_parser())
    body = document.find(_w("body"))
    assert body is not None
    for child in list(body):
        body.remove(child)
    for copied in copies:
        body.append(copied)
    section = package.body.find(_w("sectPr"))
    if section is not None:
        section = etree.fromstring(etree.tostring(section))
        for child in list(section):
            if etree.QName(child).localname in _DROPPED_SECTION_REFERENCES:
                section.remove(child)
        body.append(section)

    document_part = package.document_part
    rels_name = f"{document_part.rpartition('/')[0]}/_rels/{document_part.rpartition('/')[2]}.rels"
    referenced = _references(copies)
    kept_parts: dict[str, bytes] = {}
    rels_root = (
        _parse_xml(parts[rels_name]) if rels_name in parts else etree.Element(f"{{{RELS_NS}}}Relationships")
    )
    for relationship in list(rels_root):
        relationship_type = relationship.get("Type") or ""
        target = relationship.get("Target") or ""
        kind = relationship_type.rsplit("/", 1)[-1]
        if relationship.get("TargetMode") == "External":
            if relationship_type.endswith(_HYPERLINK_REL_SUFFIX) and relationship.get("Id") in referenced:
                continue
        elif kind in _KEPT_DOCUMENT_RELATIONSHIPS and _part_for_target(target) in parts:
            kept_parts[_part_for_target(target)] = parts[_part_for_target(target)]
            continue
        rels_root.remove(relationship)

    for name in list(kept_parts):
        if name.endswith("settings.xml"):
            settings = _parse_xml(kept_parts[name])
            for child in list(settings):
                if isinstance(child.tag, str) and etree.QName(child).localname in _DROPPED_SETTINGS:
                    settings.remove(child)
            kept_parts[name] = _serialize(settings)

    core = parts.get("docProps/core.xml")
    package_relationships = [(_OFFICE_DOCUMENT_REL, document_part)]
    if core is not None:
        package_relationships.append((_CORE_PROPERTIES_REL, "docProps/core.xml"))
    package_rels = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{RELS_NS}">'
        + "".join(
            f'<Relationship Id="rId{number}" Type={quoteattr(kind)} Target={quoteattr(target)}/>'
            for number, (kind, target) in enumerate(package_relationships, start=1)
        )
        + "</Relationships>"
    ).encode()

    written: dict[str, bytes] = {
        document_part: _serialize(document),
        rels_name: _serialize(rels_root),
        "_rels/.rels": package_rels,
        **kept_parts,
    }
    if core is not None:
        written["docProps/core.xml"] = core

    content_types = _parse_xml(parts["[Content_Types].xml"])
    for override in list(content_types.findall(f"{{{CONTENT_TYPES_NS}}}Override")):
        if (override.get("PartName") or "").lstrip("/") not in written:
            content_types.remove(override)
    ordered = [("[Content_Types].xml", _serialize(content_types))] + sorted(written.items())
    return _Excerpt(
        content=write_package(ordered),
        cutter_marks_removed=cutter_marks,
        parts_left_behind=len(
            [name for name in parts if name not in written and name != "[Content_Types].xml"]
        ),
    )


# --------------------------------------------------------------------------------------------
# Importing the coach's picks
# --------------------------------------------------------------------------------------------


class ImportRefused(Exception):
    """One pick could not be imported. The reason is a code and a sentence, never the card's text."""

    def __init__(self, candidate_id: str, reason: str) -> None:
        super().__init__(f"{candidate_id}: {reason}")
        self.candidate_id = candidate_id
        self.reason = reason


REFUSED_UNKNOWN_ID: Final = "not in the shortlist"
REFUSED_FILE_GONE: Final = "the file is no longer where the listing found it"
REFUSED_FILE_CHANGED: Final = "the file changed since the listing; list again"
REFUSED_CARD_GONE: Final = "the parser no longer reads the card there"
REFUSED_DENYLIST_IN_BODY: Final = "a denylist entry appears in the card's body; pick another card"
REFUSED_SCRUB_FAILED: Final = "the scrub could not remove every denylist entry"
REFUSED_REREAD_DIFFERS: Final = "the excerpt does not re-read as the card (body or spans differ)"
REFUSED_ALREADY_IMPORTED: Final = "already imported"
REFUSED_NOT_ATTESTED: Final = (
    "the coach did not confirm cutting or re-cutting this card and reviewing it for names "
    "(answer yes at the question, in a terminal)"
)

ATTESTATION_QUESTION: Final = (
    "{candidate_id}: did the coach cut or re-cut this card, and review it for names? Type yes to import it: "
)


def terminal_attestation(stdin: TextIO, stdout: TextIO) -> Callable[[str], bool]:
    """Ask the coach about each pick, by ID only. Only `yes` attests; no terminal attests nothing."""

    def ask(candidate_id: str) -> bool:
        if not stdin.isatty():
            return False
        stdout.write(ATTESTATION_QUESTION.format(candidate_id=candidate_id))
        stdout.flush()
        return stdin.readline().strip().lower() == "yes"

    return ask


@dataclass(frozen=True)
class ImportedCase:
    """What one import removed, in counts. Safe to print and to send."""

    case_id: str
    candidate_id: str
    parts_left_behind: int
    properties_blanked: int
    tracked_change_authors_redacted: int
    identity_attributes_dropped: int
    comment_markup_removed: int
    cutter_marks_removed: int
    denylist_replacements: int

    def summary(self) -> str:
        return (
            f"{self.case_id} ({self.candidate_id}): parts left behind {self.parts_left_behind}, "
            f"properties blanked {self.properties_blanked}, tracked-change authors redacted "
            f"{self.tracked_change_authors_redacted}, identity attributes dropped "
            f"{self.identity_attributes_dropped}, comment markup removed {self.comment_markup_removed}, "
            f"cutter marks removed {self.cutter_marks_removed}, "
            f"denylist replacements {self.denylist_replacements}"
        )


def write_case(case_dir: Path, case: Mapping[str, Any]) -> None:
    (case_dir / CASE_NAME).write_text(json.dumps(case, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _existing_cases(fixtures_dir: Path) -> list[dict[str, Any]]:
    return [
        json.loads(path.read_text(encoding="utf-8")) for path in sorted(fixtures_dir.glob(f"*/{CASE_NAME}"))
    ]


#: The kritik set's numbers start above the main set's, because both sets' saved pages share one local
#: folder by case ID (v1-e09-t24).
_KRITIK_NUMBERS_AFTER: Final = 100


def _next_case_id(event: str, taken: set[str], *, after: int = 0) -> str:
    """The number after the highest ever given in `event`: `taken` holds every case ID in the
    corpus and every retired one (the PM's ruling of 2026-11-20), so no number is given twice.
    The first number of all is the one after `after`."""
    prefix = f"{_EVENT_SLUGS[event]}-"
    numbers = [int(case_id[len(prefix) :]) for case_id in taken if case_id.startswith(prefix)]
    return f"{prefix}{max(numbers, default=after) + 1:03d}"


def _spans(card: ParsedCard) -> list[tuple[str, int, int, str | None]]:
    return [
        (span.emphasis.value, span.start_offset, span.end_offset, span.highlight_color)
        for span in card.formatting_spans
    ]


def _import_one(
    candidate: Candidate,
    denylist: scrub.ReplacementList,
    parser: DebateDocxParser,
    case_id: str,
    fixtures_dir: Path,
    today: date,
) -> ImportedCase:
    path = Path(candidate.path)
    if not path.is_file():
        raise ImportRefused(candidate.candidate_id, REFUSED_FILE_GONE)
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != candidate.sha256:
        raise ImportRefused(candidate.candidate_id, REFUSED_FILE_CHANGED)
    document = _parse(parser, content)
    card = None
    if document is not None:
        card = next(
            (
                c
                for c in document.cards
                if c.provenance.first_element_index == candidate.first_element_index
                and c.provenance.last_element_index == candidate.last_element_index
            ),
            None,
        )
    if document is None or card is None or card.tag is None:
        raise ImportRefused(candidate.candidate_id, REFUSED_CARD_GONE)
    if denylist.survivors(card.evidence_text):
        raise ImportRefused(candidate.candidate_id, REFUSED_DENYLIST_IN_BODY)

    excerpt = build_excerpt(content, card, _units(document))
    with tempfile.TemporaryDirectory() as scratch:
        unscrubbed = Path(scratch) / "unscrubbed.docx"
        scrubbed = Path(scratch) / "scrubbed.docx"
        unscrubbed.write_bytes(excerpt.content)
        try:
            result = scrub.scrub_package(unscrubbed, scrubbed, denylist)
        except scrub.ScrubError as error:
            raise ImportRefused(candidate.candidate_id, REFUSED_SCRUB_FAILED) from error
        with zipfile.ZipFile(scrubbed) as archive:
            scrubbed_parts = [(info.filename, archive.read(info.filename)) for info in archive.infolist()]
    final = write_package(scrubbed_parts)

    reread = _parse(parser, final)
    if reread is None or len(reread.cards) != 1:
        raise ImportRefused(candidate.candidate_id, REFUSED_REREAD_DIFFERS)
    (only,) = reread.cards
    if only.evidence_text != card.evidence_text or _spans(only) != _spans(card):
        raise ImportRefused(candidate.candidate_id, REFUSED_REREAD_DIFFERS)

    case_dir = fixtures_dir / case_id
    case_dir.mkdir(parents=True, exist_ok=False)
    (case_dir / EXCERPT_NAME).write_bytes(final)
    link = source_link(card.full_cite)
    case = {
        "case_id": case_id,
        "candidate_id": candidate.candidate_id,
        "event": candidate.event,
        "season": candidate.season,
        "source_type": candidate.source_type.value,
        "length_band": candidate.length_band.value,
        "omission_cut": candidate.omission_cut,
        "coach_cut_and_reviewed_for_names": True,
        "research_need": denylist.apply(card.tag),
        "source_link": denylist.apply(link) if link else None,
        "parser_version": parser.parser_version,
        "imported_on": today.isoformat(),
    }
    write_case(case_dir, case)
    return ImportedCase(
        case_id=case_id,
        candidate_id=candidate.candidate_id,
        parts_left_behind=excerpt.parts_left_behind + len(result.dropped_parts),
        properties_blanked=len(result.blanked_properties),
        tracked_change_authors_redacted=result.redacted_author_attributes,
        identity_attributes_dropped=result.dropped_identity_attributes,
        comment_markup_removed=result.removed_comment_elements,
        cutter_marks_removed=excerpt.cutter_marks_removed,
        denylist_replacements=result.replaced_occurrences,
    )


def import_candidates(
    shortlist: Sequence[Candidate],
    ids: Sequence[str],
    denylist: scrub.ReplacementList,
    fixtures_dir: Path,
    *,
    today: date,
    attest: Callable[[str], bool],
) -> tuple[list[ImportedCase], list[ImportRefused]]:
    """Import each picked ID the coach attests; return what was imported and what was refused.

    `attest` is asked about each known, not yet imported ID before its file is read: the coach
    confirms cutting or re-cutting the card and reviewing it for names (the product owner's
    ruling, 2026-11-14). A pick without it is refused. `denylist` is :data:`NO_DENYLIST` unless
    the operator named one.
    """
    by_id = {candidate.candidate_id: candidate for candidate in shortlist}
    existing = _existing_cases(fixtures_dir)
    taken = {case["case_id"] for case in existing} | set(retired_ids(fixtures_dir))
    imported_ids = {case["candidate_id"] for case in existing}
    parser = DebateDocxParser()
    imported: list[ImportedCase] = []
    refused: list[ImportRefused] = []
    for pick in dict.fromkeys(ids):
        candidate = by_id.get(pick)
        try:
            if candidate is None:
                raise ImportRefused(pick, REFUSED_UNKNOWN_ID)
            if pick in imported_ids:
                raise ImportRefused(pick, REFUSED_ALREADY_IMPORTED)
            if not attest(pick):
                raise ImportRefused(pick, REFUSED_NOT_ATTESTED)
            after = _KRITIK_NUMBERS_AFTER if snapshots.is_kritik_set(fixtures_dir) else 0
            case_id = _next_case_id(candidate.event, taken, after=after)
            imported.append(_import_one(candidate, denylist, parser, case_id, fixtures_dir, today))
            taken.add(case_id)
            imported_ids.add(pick)
        except ImportRefused as refusal:
            refused.append(refusal)
    write_index(fixtures_dir)
    return imported, refused


# --------------------------------------------------------------------------------------------
# INDEX.md
# --------------------------------------------------------------------------------------------

_INDEX_HEADER: Final = """# Golden card corpus

The cases E09's tests and evaluations are measured on (`v1-e09-t01-golden-card-fixtures`). Each
folder holds one card the coach cut or re-cut and reviewed for names: `team-card.docx`, the card's
own paragraphs copied out of the team file and scrubbed (document metadata, comments,
tracked-change authors and cutter marks), and `case.json`, what the table below says about it and
the source snapshot's digests, URL, fetch date and access status (the snapshot itself stays outside
the repository). Once labelled, a case also holds `expected.json`, the card's segments and spans as
offsets into that snapshot, and `expected.docx`, the card as the renderer draws it. What the corpus
keeps, and what it never does, is in `README.md`.

Written by `scripts/import_golden_card.py`, which rewrites this file after every import; do not
edit it by hand. The research need is the card's tag, which says what the card is for.

| Case | Event | Season | Source type | Length | Omission cut | Research need |
|---|---|---|---|---|---|---|
"""

_KRITIK_INDEX_HEADER: Final = _INDEX_HEADER.replace(
    """# Golden card corpus

The cases E09's tests and evaluations are measured on (`v1-e09-t01-golden-card-fixtures`). Each
folder""",
    """# The kritik set

A small golden set apart from the corpus, for `card.select`'s kritik guidance alone (`v1-e09-t24`). Each
folder""",
)


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


#: INDEX.md's last line: every case ID that has left the corpus, so none is given to another card.
_RETIRED_PREFIX: Final = "Retired: "


def retired_ids(fixtures_dir: Path) -> list[str]:
    """The IDs INDEX.md lists as retired, or none when it has no such line (or no INDEX.md)."""
    index = fixtures_dir / INDEX_NAME
    if not index.is_file():
        return []
    for line in index.read_text(encoding="utf-8").splitlines():
        if line.startswith(_RETIRED_PREFIX):
            listed = line[len(_RETIRED_PREFIX) :].removesuffix(".")
            return [] if listed == "none" else listed.split(", ")
    return []


def render_index(fixtures_dir: Path, retired: Iterable[str] = ()) -> str:
    """INDEX.md: the cases, their counts, and every retired ID, those it lists already and
    `retired`. A retired ID that is still a case in the corpus is an error."""
    present = {case["case_id"] for case in _existing_cases(fixtures_dir)}
    all_retired = sorted(set(retired_ids(fixtures_dir)) | set(retired))
    for case_id in all_retired:
        if case_id in present:
            raise ValueError(f"{case_id} is a case in the corpus, not retired")
    rows = [
        f"| `{case['case_id']}` | {case['event']} | {case['season']} | {case['source_type']} | "
        f"{case['length_band']} | {'yes' if case['omission_cut'] else 'no'} | "
        f"{_cell(case['research_need'])} |"
        for case in sorted(_existing_cases(fixtures_dir), key=lambda case: case["case_id"])
    ]
    header = _KRITIK_INDEX_HEADER if snapshots.is_kritik_set(fixtures_dir) else _INDEX_HEADER
    return (
        header
        + "".join(f"{row}\n" for row in rows)
        + "\n"
        + "".join(f"{line}\n" for line in corpus_count_lines(_existing_cases(fixtures_dir)))
        + f"{_RETIRED_PREFIX}{', '.join(all_retired) or 'none'}.\n"
    )


# The PM's ruling of 2026-11-20: a floor, not a share. At least 24 cases, and at least a third of
# that minimum in each event, however many cases the other events end with.
MINIMUM_CASES: Final = 24
MINIMUM_CASES_PER_EVENT: Final = MINIMUM_CASES // len(EVENTS)


def corpus_count_lines(cases: Sequence[Mapping[str, Any]]) -> list[str]:
    """The corpus's size, by event and by source type, every one listed so a zero shows."""
    events = Counter(case["event"] for case in cases)
    types = Counter(case["source_type"] for case in cases)
    return [
        f"{len(cases)} cases.",
        "By event: " + ", ".join(f"{event} {events[event]}" for event in EVENTS) + ".",
        "By source type: " + ", ".join(f"{kind.value} {types[kind.value]}" for kind in SourceType) + ".",
    ]


def corpus_size_problems(cases: Sequence[Mapping[str, Any]]) -> list[str]:
    """What keeps the corpus under ac1's floor: fewer than 24 cases, or fewer than 8 in an event."""
    problems = []
    if len(cases) < MINIMUM_CASES:
        problems.append(f"{len(cases)} cases, fewer than {MINIMUM_CASES}")
    events = Counter(case["event"] for case in cases)
    problems += [
        f"{event}: {events[event]} cases, fewer than {MINIMUM_CASES_PER_EVENT}"
        for event in EVENTS
        if events[event] < MINIMUM_CASES_PER_EVENT
    ]
    return problems


def write_index(fixtures_dir: Path, retired: Iterable[str] = ()) -> None:
    """Rewrite INDEX.md, keeping every ID it lists as retired and adding `retired`."""
    text = render_index(fixtures_dir, retired)
    fixtures_dir.mkdir(parents=True, exist_ok=True)
    (fixtures_dir / INDEX_NAME).write_text(text, encoding="utf-8")


def retire_cases(fixtures_dir: Path, case_ids: Sequence[str]) -> None:
    """Remove each case from the corpus and list its ID as retired; every ID must be a case."""
    present = {case["case_id"] for case in _existing_cases(fixtures_dir)}
    missing = [case_id for case_id in case_ids if case_id not in present]
    if missing:
        raise ValueError(f"{missing[0]} is not a case in the corpus")
    for case_id in case_ids:
        shutil.rmtree(fixtures_dir / case_id)
    write_index(fixtures_dir, retired=case_ids)


# --------------------------------------------------------------------------------------------
# Repairing a case as the coach approved
# --------------------------------------------------------------------------------------------

#: What a repair writes where words between two stretches are left out, as the renderer does.
OMISSION_MARK: Final = "…"

REPAIR_FORMAT: Final = "golden-card-repair/1"

REPAIR_MALFORMED: Final = "the repair is malformed"
REPAIR_UNKNOWN_CASE: Final = "not a case in the corpus"
REPAIR_UNREADABLE: Final = "the team card or its snapshot copy does not read"
REPAIR_NOT_LABELLED: Final = "the case's offsets do not reproduce its card; label it first"
REPAIR_NOT_FOUND: Final = "a stretch is not in the text, whole words, where it is asked for"
REPAIR_FOUND_TWICE: Final = "a stretch is in the text more than once, where it is asked for"
REPAIR_NOT_IN_CARD: Final = "the selection is on the page but not whole in the card"
REPAIR_NOT_ADJACENT: Final = "the added words are on the page but not directly after the card"
REPAIR_LINE_ON_THE_PAGE: Final = "a line to remove is the article's own text on the page"
REPAIR_LINE_AT_THE_EDGE: Final = "a line to remove is at the card's start or end"
REPAIR_NOT_ONE_PASSAGE: Final = "without the lines, the card is not one unbroken passage of the page"
REPAIR_WORD_COUNT: Final = "the selection or the added words do not have the approved number of words"
REPAIR_ALREADY_WHOLE: Final = "the card already starts at its paragraph's first word"
REPAIR_UNSPLITTABLE: Final = "a stretch ends inside a run that holds more than text"
REPAIR_NOT_CONFIRMED: Final = "the coach's confirmation is missing"
REPAIR_CUTTER_MARK: Final = "the cite carries what looks like a cutter's mark"
REPAIR_REREAD_DIFFERS: Final = "the repaired card does not re-read as approved"
REPAIR_LEAVES_TEXT_OUT: Final = LabelProblem.RUNNING_TEXT_LEFT_OUT.value

_REPAIR_KEYS: Final = frozenset(
    {
        "case_id",
        "new",
        "tag",
        "selection",
        "start_at_paragraph",
        "append",
        "extend",
        "underline",
        "website_lines",
    }
)
#: The keys that add the page's words to a card: its labels must say where it stands on the page.
_ADDING_KEYS: Final = frozenset({"start_at_paragraph", "append", "extend"})
_NEW_CASE_KEYS: Final = frozenset(
    {
        "event",
        "season",
        "selection_origin",
        "short_cite",
        "full_cite",
        "template",
        "snapshot_id",
        "coach_confirmed",
    }
)
_XML_SPACE: Final = "{http://www.w3.org/XML/1998/namespace}space"
#: What a run may hold beside its text and still be split: Word's own note of where a page broke.
_SPLIT_DROPS: Final = frozenset({_w("lastRenderedPageBreak")})
#: The team's character style for a short cite.
_CITE_STYLE: Final = "Style13ptBold"


class RepairRefused(Exception):
    """A repair that cannot be applied exactly: the case and a reason, never the card's text."""

    def __init__(self, case_id: str, reason: str) -> None:
        super().__init__(f"{case_id}: {reason}")
        self.case_id = case_id
        self.reason = reason


def _is_edge(text: str, position: int) -> bool:
    """Whether no word runs across `position`. A letter beside a digit is an edge: a footnote's
    number stands against the word it follows."""
    if not 0 < position < len(text):
        return True
    before, after = text[position - 1], text[position]
    return not ((before.isalpha() and after.isalpha()) or (before.isdigit() and after.isdigit()))


def _occurrences(
    text: str, stretch: str, *, start: int = 0, edge: Callable[[int], bool] | None = None
) -> list[tuple[int, int]]:
    """Where `stretch` stands in `text` from `start` on, in whole words, compared as a label is
    (`golden_snapshots.comparison_view`). The ranges are of `text` itself. `edge` says where else
    a stretch may start or end."""
    view = snapshots.comparison_view(text)
    wanted = snapshots.comparison_form(stretch)
    found: list[tuple[int, int]] = []
    at = view.text.find(wanted) if wanted else -1
    while at >= 0:
        first, last = view.positions[at], view.positions[at + len(wanted) - 1] + 1
        if first >= start and all(
            _is_edge(text, side) or (edge is not None and edge(side)) for side in (first, last)
        ):
            found.append((first, last))
        at = view.text.find(wanted, at + 1)
    return found


def _ranges_of(
    text: str, wanted: Any, *, start: int = 0, edge: Callable[[int], bool] | None = None
) -> list[tuple[int, int]]:
    """Every range `wanted` names: a stretch, or `from` its first words `through` its next last ones."""
    if isinstance(wanted, str):
        return _occurrences(text, wanted, start=start, edge=edge)
    if not isinstance(wanted, dict) or not {"from", "through"} <= set(wanted) <= {"from", "through", "words"}:
        raise ValueError
    ranges: list[tuple[int, int]] = []
    for first, opened in _occurrences(text, wanted["from"], start=start):
        ends = [end for begin, end in _occurrences(text, wanted["through"], start=first) if end >= opened]
        if ends:
            ranges.append((first, min(ends)))
    return ranges


def _the_one(case_id: str, ranges: Sequence[tuple[int, int]]) -> tuple[int, int]:
    if len(ranges) != 1:
        raise RepairRefused(case_id, REPAIR_FOUND_TWICE if ranges else REPAIR_NOT_FOUND)
    return ranges[0]


def _run_text(run: etree._Element) -> str:
    return "".join(node.text or "" for node in run.iter(_w("t")))


def _new_run(text: str, formatting: etree._Element | None) -> etree._Element:
    run = etree.Element(_w("r"))
    if formatting is not None:
        run.append(copy.deepcopy(formatting))
    node = etree.SubElement(run, _w("t"))
    node.text = text
    node.set(_XML_SPACE, "preserve")
    return run


class _CardBody:
    """A card's evidence paragraphs as one text, and edits to ranges of it.

    A stretch the edit does not name keeps its runs as they are. A run is split where a named
    stretch starts or ends inside it. Underlining is given, and taken away, by copying the
    formatting of the card's own first underlined and first plain run: the repaired card looks like
    the coach's. A run's highlighting is always its own.
    """

    def __init__(self, case_id: str, paragraphs: list[etree._Element], underlined: Sequence[bool]) -> None:
        self.case_id = case_id
        self.paragraphs = paragraphs
        self.state: dict[etree._Element, bool] = {}
        characters = iter(underlined)
        for index, paragraph in enumerate(paragraphs):
            if index:
                next(characters, None)
            for run in paragraph.iter(_w("r")):
                marks = [next(characters, False) for _ in _run_text(run)]
                self.state[run] = bool(marks) and marks[0]
        self.formats: dict[bool, etree._Element | None] = {}
        for run, is_underlined in self.state.items():
            if _run_text(run).strip():
                self.formats.setdefault(is_underlined, run.find(_w("rPr")))

    def _placed(self) -> list[tuple[int, int, etree._Element]]:
        placed: list[tuple[int, int, etree._Element]] = []
        offset = 0
        for paragraph in self.paragraphs:
            for run in paragraph.iter(_w("r")):
                length = len(_run_text(run))
                placed.append((offset, offset + length, run))
                offset += length
            offset += 1
        return placed

    @property
    def text(self) -> str:
        return "\n".join(
            "".join(_run_text(run) for run in paragraph.iter(_w("r"))) for paragraph in self.paragraphs
        )

    def _split_at(self, position: int) -> None:
        for start, end, run in self._placed():
            if start < position < end:
                held = [node for node in run if node.tag not in _SPLIT_DROPS | {_w("rPr")}]
                if [node.tag for node in held] != [_w("t")]:
                    raise RepairRefused(self.case_id, REPAIR_UNSPLITTABLE)
                text = _run_text(run)
                parts = [
                    _new_run(piece, run.find(_w("rPr")))
                    for piece in (text[: position - start], text[position - start :])
                ]
                run.addnext(parts[1])
                run.addnext(parts[0])
                for part in parts:
                    self.state[part] = self.state[run]
                parent = run.getparent()
                assert parent is not None
                parent.remove(run)
                del self.state[run]
                return

    def _runs_in(self, start: int, end: int) -> list[etree._Element]:
        self._split_at(start)
        self._split_at(end)
        return [run for first, last, run in self._placed() if first < last and start <= first and last <= end]

    def is_underlined(self, start: int, end: int) -> bool:
        text = self.text
        return all(
            self.state[run]
            for first, last, run in self._placed()
            if first < end and start < last and text[max(first, start) : min(last, end)].strip()
        )

    def underline_edge(self, position: int) -> bool:
        """Whether an underline starts or stops at `position`: a link's words may stand against the
        word before them, its space lost in the cutting."""
        beside = [self.state[run] for first, last, run in self._placed() if first < position <= last]
        after = [self.state[run] for first, last, run in self._placed() if first <= position < last]
        return beside[-1:] != after[:1]

    def underline(self, start: int, end: int, on: bool) -> None:
        for run in self._runs_in(start, end):
            if self.state[run] is on:
                continue
            properties = run.find(_w("rPr"))
            highlight = properties.find(_w("highlight")) if properties is not None else None
            wanted = self.formats.get(on)
            formatting = copy.deepcopy(wanted) if wanted is not None else etree.Element(_w("rPr"))
            for borrowed in formatting.findall(_w("highlight")):
                formatting.remove(borrowed)
            if on and wanted is None:
                etree.SubElement(formatting, _w("u")).set(_w("val"), "single")
            if highlight is not None:
                # The schema's order: a highlight stands before the underline.
                underline = formatting.find(_w("u"))
                if underline is not None:
                    underline.addprevious(copy.deepcopy(highlight))
                else:
                    formatting.append(copy.deepcopy(highlight))
            if properties is not None:
                run.remove(properties)
            run.insert(0, formatting)
            self.state[run] = on

    def keep(self, start: int, end: int) -> None:
        kept = set(self._runs_in(start, end))
        for paragraph in list(self.paragraphs):
            runs = list(paragraph.iter(_w("r")))
            for run in runs:
                if run not in kept:
                    parent = run.getparent()
                    assert parent is not None
                    parent.remove(run)
                    del self.state[run]
            if not any(run in kept for run in runs):
                parent = paragraph.getparent()
                assert parent is not None
                parent.remove(paragraph)
                self.paragraphs.remove(paragraph)

    def drop(self, start: int, end: int) -> None:
        """Take out the words from `start` to `end`, and the space that would be left doubled."""
        text = self.text
        while end < len(text) and text[end] == " " and (start == 0 or text[start - 1].isspace()):
            end += 1
        for run in self._runs_in(start, end):
            holder = run.getparent()
            assert holder is not None
            holder.remove(run)
            del self.state[run]
            if holder.tag == _w("hyperlink") and not list(holder.iter(_w("r"))):
                parent = holder.getparent()
                assert parent is not None
                parent.remove(holder)

    def _plain_run(self, text: str) -> etree._Element:
        run = _new_run(text, self.formats.get(False))
        for highlight in run.findall(f"{_w('rPr')}/{_w('highlight')}"):
            highlight.getparent().remove(highlight)  # type: ignore[union-attr]
        self.state[run] = False
        return run

    def prepend(self, text: str) -> None:
        paragraph = self.paragraphs[0]
        properties = paragraph.find(_w("pPr"))
        paragraph.insert(0 if properties is None else 1, self._plain_run(text))

    def append(self, text: str) -> None:
        """Add `text` to the last paragraph, plain: a paragraph of its own with no underlining would be
        read as no part of the card (:meth:`condense`)."""
        self.paragraphs[-1].append(self._plain_run(text))

    def condense(self) -> None:
        """Join each paragraph with no underlining to the one before it, as a cutter's condense
        does: the parser reads an unmarked paragraph under a card as no part of it."""

        def marked(paragraph: etree._Element) -> bool:
            return any(self.state[run] for run in paragraph.iter(_w("r")))

        joined: list[etree._Element] = []
        for paragraph in self.paragraphs:
            if not joined or (marked(paragraph) and marked(joined[-1])):
                joined.append(paragraph)
                continue
            joined[-1].append(self._plain_run(" "))
            for run in list(paragraph.iter(_w("r"))):
                joined[-1].append(run)
            parent = paragraph.getparent()
            assert parent is not None
            parent.remove(paragraph)
        self.paragraphs = joined


def _set_text(paragraph: etree._Element, pieces: Sequence[tuple[str, etree._Element | None]]) -> None:
    for child in list(paragraph):
        if child.tag != _w("pPr"):
            paragraph.remove(child)
    for text, formatting in pieces:
        paragraph.append(_new_run(text, formatting))


def _set_tag(paragraph: etree._Element, tag: str) -> None:
    first = next((run for run in paragraph.iter(_w("r")) if _run_text(run).strip()), None)
    formatting = None if first is None else first.find(_w("rPr"))
    _set_text(paragraph, [(tag, formatting)])


@dataclass
class _OpenCard:
    """A `team-card.docx` opened for editing: its tag, cite and evidence paragraphs."""

    parts: list[tuple[str, bytes]]
    root: etree._Element
    tag: etree._Element
    cite: etree._Element
    body: list[etree._Element]
    card: ParsedCard


def _open_card(case_id: str, content: bytes, parser: DebateDocxParser) -> _OpenCard:
    document = _parse(parser, content)
    if document is None or len(document.cards) != 1:
        raise RepairRefused(case_id, REPAIR_UNREADABLE)
    (card,) = document.cards
    with zipfile.ZipFile(BytesIO(content)) as archive:
        parts = [(info.filename, archive.read(info.filename)) for info in archive.infolist()]
    root = _parse_xml(dict(parts)["word/document.xml"])
    body = root.find(_w("body"))
    assert body is not None
    units = _units(document)
    by_unit: dict[StructuralUnit, list[etree._Element]] = {}
    for index, paragraph in enumerate(body.findall(_w("p"))):
        by_unit.setdefault(units(index), []).append(paragraph)
    tags, cites = by_unit.get(StructuralUnit.TAG, []), by_unit.get(StructuralUnit.CITE, [])
    evidence = [p for p in by_unit.get(StructuralUnit.EVIDENCE, []) if _paragraph_text(p).strip()]
    if len(tags) != 1 or not cites or not evidence:
        raise RepairRefused(case_id, REPAIR_UNREADABLE)
    return _OpenCard(parts, root, tags[0], cites[0], evidence, card)


def _underlined_characters(opened: _OpenCard) -> list[bool]:
    """One flag for each character of the body as :class:`_CardBody` joins it."""
    marks = [False] * len(opened.card.evidence_text)
    for span in opened.card.formatting_spans:
        if span.emphasis in (RunEmphasis.UNDERLINE, RunEmphasis.EMPHASIS):
            marks[span.start_offset : span.end_offset] = [True] * (span.end_offset - span.start_offset)
    return marks


def _close_card(opened: _OpenCard) -> bytes:
    """The package again, without the links nothing in the card uses any more."""
    referenced = _references([opened.root])
    written: list[tuple[str, bytes]] = []
    for name, data in opened.parts:
        if name == "word/document.xml":
            data = _serialize(opened.root)
        elif name == "word/_rels/document.xml.rels":
            relationships = _parse_xml(data)
            for relationship in list(relationships):
                kind = relationship.get("Type") or ""
                if kind.endswith(_HYPERLINK_REL_SUFFIX) and relationship.get("Id") not in referenced:
                    relationships.remove(relationship)
            data = _serialize(relationships)
        written.append((name, data))
    return write_package(written)


def _carries_a_mark(cite: str) -> bool:
    """A cutter's mark at the cite's end, or at the end of what its closing bracket holds."""
    return _cutter_mark(cite) is not None


@dataclass(frozen=True)
class RepairedCase:
    """One repaired case, ready to write."""

    case_id: str
    team_card: bytes
    case: dict[str, Any]
    changed: tuple[str, ...]
    snapshot: LoadedSnapshot | None = None
    gaps: tuple[Gap, ...] = ()
    gap_lines: tuple[str, ...] = ()

    def summary(self) -> str:
        return f"{self.case_id}: {', '.join(self.changed)}"


def _remove_website_lines(case_id: str, lines: Sequence[str], body: _CardBody, page: str) -> None:
    """Take `lines` out of the card, refusing any that could be the article's own words.

    Three refusals make that hold. A line that stands on the page is the article's. What is left must be one
    unbroken passage of the page, so no article words are missing inside it. And no line may be at the card's
    start or end, where article words could go with it and leave a shorter passage that still matches.
    """
    text = body.text
    ranges = sorted(_the_one(case_id, _occurrences(text, line)) for line in lines)
    if any(following[0] < earlier[1] for earlier, following in itertools.pairwise(ranges)):
        raise RepairRefused(case_id, REPAIR_MALFORMED)
    if any(_occurrences(page, line) for line in lines):
        raise RepairRefused(case_id, REPAIR_LINE_ON_THE_PAGE)
    words = [match.start() for match in re.finditer(r"\S", text)]
    if any(start <= edge < end for start, end in ranges for edge in (words[0], words[-1])):
        raise RepairRefused(case_id, REPAIR_LINE_AT_THE_EDGE)
    for start, end in reversed(ranges):
        body.drop(start, end)
    if len(_occurrences(page, body.text)) != 1:
        raise RepairRefused(case_id, REPAIR_NOT_ONE_PASSAGE)


def _repair_body(
    case_id: str, repair: Mapping[str, Any], body: _CardBody, page: str, segments: list[list[int]] | None
) -> list[str]:
    """Apply everything but the tag; return what changed. `segments` is None for a new case."""
    changed: list[str] = []
    selection = repair.get("selection")
    if selection is not None:
        start, end = _the_one(case_id, _ranges_of(page, selection))
        words = selection.get("words")
        if words is not None and len(page[start:end].split()) != words:
            raise RepairRefused(case_id, REPAIR_WORD_COUNT)
        if segments is not None:
            within = _occurrences(body.text, page[start:end])
            if not within:
                raise RepairRefused(case_id, REPAIR_NOT_IN_CARD)
            body.keep(*_the_one(case_id, within))
        changed.append("selection")
    if repair.get("start_at_paragraph"):
        assert segments is not None
        start = segments[0][0]
        paragraph = page.rfind("\n", 0, start) + 1
        if not page[paragraph:start].strip():
            raise RepairRefused(case_id, REPAIR_ALREADY_WHOLE)
        body.prepend(page[paragraph:start])
        changed.append("starts at its paragraph")
    if (lines := repair.get("website_lines")) is not None:
        _remove_website_lines(case_id, lines, body, page)
        changed.append(f"website lines removed ({len(lines)})")
    if (append := repair.get("append")) is not None:
        assert segments is not None
        start, end = _the_one(case_id, _ranges_of(page, append, start=segments[-1][1]))
        body.append(f" {OMISSION_MARK} {page[start:end]}")
        changed.append("words appended after an omission mark")
    if (extend := repair.get("extend")) is not None:
        assert segments is not None
        stops = segments[-1][1]
        following = _ranges_of(page, extend, start=stops)
        if not following:
            raise RepairRefused(case_id, REPAIR_NOT_FOUND)
        adjacent = [found for found in following if not page[stops : found[0]].strip()]
        if not adjacent:
            raise RepairRefused(case_id, REPAIR_NOT_ADJACENT)
        start, end = _the_one(case_id, adjacent)
        if "words" in extend and len(page[start:end].split()) != extend["words"]:
            raise RepairRefused(case_id, REPAIR_WORD_COUNT)
        body.append(f" {' '.join(page[start:end].split())}")
        changed.append("runs on, unbroken")
    underline = repair.get("underline") or {}
    text = body.text
    if "only" in underline:
        ranges = [_the_one(case_id, _ranges_of(text, wanted)) for wanted in underline["only"]]
        body.underline(0, len(text), False)
        for start, end in ranges:
            body.underline(start, end, True)
        changed.append(f"underlining replaced ({len(ranges)})")
    removed = [
        _the_one(
            case_id,
            [r for r in _ranges_of(text, wanted, edge=body.underline_edge) if body.is_underlined(*r)],
        )
        for wanted in underline.get("remove", ())
    ]
    added = [_the_one(case_id, _ranges_of(text, wanted)) for wanted in underline.get("add", ())]
    for on, ranges in ((False, removed), (True, added)):
        for start, end in ranges:
            body.underline(start, end, on)
    changed += [f"underlines removed ({len(removed)})"] * bool(removed)
    changed += [f"underlines added ({len(added)})"] * bool(added)
    return changed


def _well_formed(repair: Mapping[str, Any]) -> bool:
    if set(repair) - _REPAIR_KEYS or ("case_id" in repair) == ("new" in repair) or len(repair) < 2:
        return False
    extends = bool(_ADDING_KEYS & set(repair))
    underline = repair.get("underline", {})
    if not isinstance(underline, dict) or set(underline) - {"add", "remove", "only"}:
        return False
    if ("only" in underline and len(underline) > 1) or (extends and "selection" in repair):
        return False
    lines = repair.get("website_lines")
    if lines is not None and (
        set(repair) != {"case_id", "website_lines"}
        or not isinstance(lines, list)
        or not lines
        or not all(isinstance(line, str) and line.strip() for line in lines)
    ):
        return False
    if {"append", "extend"} <= set(repair) or not isinstance(repair.get("extend", {}), dict):
        return False
    if not isinstance(repair.get("selection", {}), dict) or not (repair.get("tag", "x") or "").strip():
        return False
    new = repair.get("new")
    if new is None:
        return True
    return (
        isinstance(new, dict)
        and set(new) == _NEW_CASE_KEYS
        and new["event"] in EVENTS
        and new["selection_origin"] in snapshots.SELECTION_ORIGINS
        and new["full_cite"].startswith(new["short_cite"])
        and {"tag", "selection", "underline"} <= set(repair)
        and not extends
    )


def _repair_one(
    repair: Mapping[str, Any],
    fixtures_dir: Path,
    snapshot_folder: Path,
    store_dir: Path,
    parser: DebateDocxParser,
    taken: set[str],
    today: date,
) -> RepairedCase:
    new = repair.get("new")
    named = str(repair.get("case_id") or "a new case")
    if not _well_formed(repair):
        raise RepairRefused(named, REPAIR_MALFORMED)
    case_id = named if new is None else _next_case_id(new["event"], taken)
    source_id = case_id if new is None else new["template"]
    if not (fixtures_dir / source_id / CASE_NAME).is_file():
        raise RepairRefused(case_id, REPAIR_UNKNOWN_CASE)
    opened = _open_card(case_id, (fixtures_dir / source_id / EXCERPT_NAME).read_bytes(), parser)
    body = _CardBody(case_id, opened.body, _underlined_characters(opened))
    if body.text != opened.card.evidence_text:
        # Underlining is read by character position, so the two readings must be the same text.
        raise RepairRefused(case_id, REPAIR_UNREADABLE)
    markers = parser.profile.cite.wiki_ellipsis_markers
    loaded: LoadedSnapshot | None = None
    segments: list[list[int]] | None = None
    cite = opened.card.full_cite

    if new is None:
        case = json.loads((fixtures_dir / case_id / CASE_NAME).read_text(encoding="utf-8"))
        try:
            record = snapshots.SnapshotRecord.from_json(case["snapshot"])
            page = snapshots.load_recorded_snapshot(snapshot_folder / case_id, record).text
        except (snapshots.SnapshotProblem, KeyError) as error:
            raise RepairRefused(case_id, REPAIR_UNREADABLE) from error
        saved = SavedPage(
            (snapshot_folder / case_id / snapshots.RAW_NAME).read_bytes(), record.content_type, page
        )
        expected = fixtures_dir / case_id / EXPECTED_NAME
        labelled = json.loads(expected.read_text(encoding="utf-8"))["segments"] if expected.is_file() else []
        segments = labelled
        extends = bool(_ADDING_KEYS & set(repair))
        if extends and not snapshots.reproduces(page, labelled, opened.card.evidence_text, markers):
            raise RepairRefused(case_id, REPAIR_NOT_LABELLED)
    else:
        if new["coach_confirmed"] is not True:
            raise RepairRefused(case_id, REPAIR_NOT_CONFIRMED)
        cite = new["full_cite"]
        link = source_link(cite)
        if _carries_a_mark(cite):
            raise RepairRefused(case_id, REPAIR_CUTTER_MARK)
        if link is None:
            raise RepairRefused(case_id, REPAIR_MALFORMED)
        try:
            loaded = snapshots.load_from_store(store_dir, new["snapshot_id"])
        except snapshots.StoreError as error:
            raise RepairRefused(case_id, REPAIR_UNREADABLE) from error
        page = loaded.normalized.text
        saved = SavedPage(loaded.raw_bytes, loaded.snapshot.content_type, page)
        style = etree.Element(_w("rPr"))
        etree.SubElement(style, _w("rStyle")).set(_w("val"), _CITE_STYLE)
        _set_text(opened.cite, [(new["short_cite"], style), (cite[len(new["short_cite"]) :], None)])
        start, end = _the_one(case_id, _ranges_of(page, repair["selection"]))
        template, formats = opened.body[0], body.formats
        for number, words in enumerate(line for line in page[start:end].split("\n") if line.strip()):
            paragraph = template if number == 0 else copy.deepcopy(template)
            if number:
                opened.body[-1].addnext(paragraph)
                opened.body.append(paragraph)
            else:
                for spare in opened.body[1:]:
                    spare.getparent().remove(spare)  # type: ignore[union-attr]
                opened.body = [template]
            plain = copy.deepcopy(formats.get(False))
            for highlight in [] if plain is None else plain.findall(_w("highlight")):
                plain.remove(highlight)  # type: ignore[union-attr]
            _set_text(paragraph, [(words, plain)])
        underlined_format = formats.get(True)
        body = _CardBody(case_id, opened.body, [])
        body.formats.setdefault(True, underlined_format)
        case = {
            "case_id": case_id,
            # No shortlist listed this card: its text came from the stored page.
            "candidate_id": None,
            "event": new["event"],
            "season": new["season"],
            "source_type": classify_source(cite).value,
            "length_band": "",
            "omission_cut": False,
            "coach_cut_and_reviewed_for_names": True,
            "selection_origin": new["selection_origin"],
            "research_need": "",
            "source_link": link,
            "parser_version": parser.parser_version,
            "imported_on": today.isoformat(),
            # The store keeps no final URL; only a fetch report names one.
            "snapshot": snapshots.SnapshotRecord.of(loaded, url=link, final_url=None).to_json(),
        }

    changed = ["new case"] if new is not None else []
    try:
        changed += _repair_body(case_id, repair, body, page, segments)
    except ValueError as error:
        raise RepairRefused(case_id, REPAIR_MALFORMED) from error
    if new is not None:
        body.condense()
    tag = repair.get("tag")
    if tag is not None:
        _set_tag(opened.tag, tag)
        changed.append("tag")
    content = _close_card(opened)
    reread = _parse(parser, content)
    if (
        reread is None
        or len(reread.cards) != 1
        or reread.cards[0].tag != (opened.card.tag if tag is None else tag)
        or reread.cards[0].full_cite != cite
        or snapshots.comparison_form(reread.cards[0].evidence_text) != snapshots.comparison_form(body.text)
        or metadata_problems(content)
    ):
        raise RepairRefused(case_id, REPAIR_REREAD_DIFFERS)
    card = reread.cards[0]
    if tag is not None:
        # The tag is what the model is asked for, so a new one is the case's research need too.
        case["research_need"] = tag
    case["omission_cut"] = has_omission_cut(card.evidence_text, markers)
    case["length_band"] = length_band(_body_paragraph_count(reread, card)).value
    gaps, unseen = _gaps_or_why_not(
        case_id, card, saved, markers, kritik=snapshots.is_kritik_set(fixtures_dir)
    )
    return RepairedCase(case_id, content, case, tuple(changed), loaded, gaps, unseen)


def _gaps_or_why_not(
    case_id: str, card: ParsedCard | None, page: SavedPage, markers: Sequence[str], *, kritik: bool
) -> tuple[tuple[Gap, ...], tuple[str, ...]]:
    """A card's gaps on its page, or the line that says why no label can be made, so none is seen.

    Such a card is no case either: `label_golden_card.py` refuses it for the same reason.
    """
    if card is None:
        return (), (f"gaps not seen: {case_id}: {TEAM_CARD_UNREADABLE}",)
    try:
        return gaps_of_card(card.evidence_text, page, markers, kritik=kritik), ()
    except LabelRefused as refused:
        return (), (f"gaps not seen: {case_id}: {refused}",)


def repair_cases(
    repairs: Sequence[Mapping[str, Any]],
    fixtures_dir: Path,
    snapshot_folder: Path,
    store_dir: Path,
    *,
    today: date,
    execute: bool,
    approve: ApproveGap,
) -> tuple[list[RepairedCase], list[RepairRefused]]:
    """Apply every repair, or, when one is refused, none. Without `execute`, write nothing.

    `approve` is asked about each gap of running text a repaired card has, once every repair applies and
    only with `execute`. One that is not approved is a refusal like any other.
    """
    parser = DebateDocxParser()
    taken = {case["case_id"] for case in _existing_cases(fixtures_dir)} | set(retired_ids(fixtures_dir))
    repaired: list[RepairedCase] = []
    refused: list[RepairRefused] = []
    for repair in repairs:
        try:
            one = _repair_one(repair, fixtures_dir, snapshot_folder, store_dir, parser, taken, today)
            taken.add(one.case_id)
            repaired.append(one)
        except RepairRefused as refusal:
            refused.append(refusal)
    asking = execute and not refused
    for place, one in enumerate(repaired):
        settled = settle_gaps(one.case, one.gaps, approve if asking else None, today)
        if settled.refused and asking:
            refused.append(RepairRefused(one.case_id, REPAIR_LEAVES_TEXT_OUT))
        keep_approvals(one.case, settled.approvals)
        repaired[place] = replace(one, gap_lines=one.gap_lines + settled.lines)
    if execute and not refused:
        for one in repaired:
            folder = fixtures_dir / one.case_id
            folder.mkdir(exist_ok=True)
            if one.snapshot is not None:
                snapshots.write_snapshot_copy(one.snapshot, snapshot_folder / one.case_id)
            (folder / EXCERPT_NAME).write_bytes(one.team_card)
            write_case(folder, one.case)
        write_index(fixtures_dir)
    return repaired, refused


# --------------------------------------------------------------------------------------------
# Checking the fixtures
# --------------------------------------------------------------------------------------------


def metadata_problems(package: bytes, *, rendered: bool = False) -> list[str]:
    """What in `package` still names a person: never the value, only where it is.

    `rendered` is for a document the platform's renderer wrote (a case's `expected.docx`): it names
    the tool as author and last editor (:data:`RENDERER_AUTHOR`), never a person, and embeds its
    card manifest as custom XML (:data:`RENDERER_PARTS`). Those two, by exact value and exact part
    name, are all it allows that a team file's excerpt may not hold.
    """
    tool_author = RENDERER_AUTHOR if rendered else None
    allowed_parts = RENDERER_PARTS if rendered else frozenset()
    problems: list[str] = []
    with zipfile.ZipFile(BytesIO(package)) as archive:
        names = [info.filename for info in archive.infolist() if not info.is_dir()]
        for name in names:
            if name in allowed_parts:
                continue
            if name in scrub.DROPPED_PARTS or name.startswith(scrub.DROPPED_PART_PREFIXES):
                problems.append(f"{name} is present")
        if "docProps/core.xml" in names:
            core = _parse_xml(archive.read("docProps/core.xml"))
            for namespace, tag in ((DC_NS, "creator"), (CORE_NS, "lastModifiedBy")):
                for element in core.iter(f"{{{namespace}}}{tag}"):
                    value = (element.text or "").strip()
                    if value and value != tool_author:
                        problems.append(f"docProps/core.xml {tag} is set")
        if "docProps/app.xml" in names:
            app = _parse_xml(archive.read("docProps/app.xml"))
            for tag in ("Company", "Manager"):
                for element in app.iter(f"{{{EXTENDED_NS}}}{tag}"):
                    if (element.text or "").strip():
                        problems.append(f"docProps/app.xml {tag} is set")
        for name in names:
            if not name.endswith((".xml", ".rels")):
                continue
            root = _parse_xml(archive.read(name))
            for element in root.iter():
                if not isinstance(element.tag, str):
                    continue
                for attribute, value in element.attrib.items():
                    local = etree.QName(attribute).localname
                    if local in scrub.AUTHOR_ATTRIBUTE_NAMES and value != scrub.REDACTED_AUTHOR:
                        problems.append(f"{name} carries an author name")
                    elif local == "initials":
                        problems.append(f"{name} carries initials")
    return sorted(set(problems))


@dataclass
class CheckReport:
    """What `check` found. Paths are relative to the fixtures folder; no matched text is kept."""

    docx_checked: int = 0
    text_files_checked: int = 0
    metadata_problems: list[tuple[str, str]] = field(default_factory=list)
    denylist_hits: list[tuple[str, int]] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.metadata_problems and not self.denylist_hits


_TAGS: Final = re.compile(r"<[^>]*>")


def _denylist_hits_in_package(package: bytes, denylist: scrub.ReplacementList) -> int:
    """Denylist entries found in any part: its name, its bytes as text, and its text without tags."""
    found: set[tuple[str, str]] = set()
    with zipfile.ZipFile(BytesIO(package)) as archive:
        for info in archive.infolist():
            raw = archive.read(info.filename).decode("utf-8", errors="ignore")
            readable = " ".join(_TAGS.sub(" ", raw).split())
            for text in (info.filename, raw, readable):
                found.update((info.filename, entry) for entry in denylist.survivors(text))
    return len(found)


def check_fixtures(fixtures_dir: Path, denylist: scrub.ReplacementList) -> CheckReport:
    report = CheckReport()
    for path in sorted(p for p in fixtures_dir.rglob("*") if p.is_file()):
        relative = path.relative_to(fixtures_dir).as_posix()
        hits = len(denylist.survivors(relative))
        if path.suffix == ".docx":
            report.docx_checked += 1
            content = path.read_bytes()
            rendered = path.name == EXPECTED_RENDER_NAME
            report.metadata_problems += [
                (relative, problem) for problem in metadata_problems(content, rendered=rendered)
            ]
            hits += _denylist_hits_in_package(content, denylist)
        else:
            report.text_files_checked += 1
            text = path.read_bytes().decode("utf-8", errors="ignore")
            hits += len(denylist.survivors(text))
        if hits:
            report.denylist_hits.append((relative, hits))
    return report


EXPECTED_NAME: Final = "expected.json"

NO_SNAPSHOT_RECORD: Final = "no snapshot record in case.json"
NO_OFFSETS: Final = "no expected.json offsets yet"
TEAM_CARD_UNREADABLE: Final = "the team card does not read as one card"
NOT_REPRODUCED: Final = "the offsets do not reproduce the team card's evidence"


def team_card(case_dir: Path, parser: DebateDocxParser) -> ParsedCard | None:
    """The one card a case's `team-card.docx` holds, as the parser reads it, or None."""
    document = _parse(parser, (case_dir / EXCERPT_NAME).read_bytes())
    if document is None or len(document.cards) != 1:
        return None
    return document.cards[0]


@dataclass
class SnapshotCheck:
    """What `check --snapshots` found: counts, and each failing case's ID and reason, no text."""

    cases: int = 0
    snapshots_verified: int = 0
    evidence_reproduced: int = 0
    problems: list[tuple[str, str]] = field(default_factory=list)
    gap_lines: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return self.cases > 0 and not self.problems


def check_snapshots(fixtures_dir: Path, snapshot_folder: Path) -> SnapshotCheck:
    """Every case against its local snapshot copy: digests, its offsets against the team card, and its gaps.

    Nobody is asked here: a gap of running text with no approval in `case.json` is a problem.
    """
    report = SnapshotCheck()
    parser = DebateDocxParser()
    markers = parser.profile.cite.wiki_ellipsis_markers
    for case in sorted(_existing_cases(fixtures_dir), key=lambda case: case["case_id"]):
        case_id = case["case_id"]
        report.cases += 1
        if not isinstance(case.get("snapshot"), dict):
            report.problems.append((case_id, NO_SNAPSHOT_RECORD))
            continue
        try:
            record = snapshots.SnapshotRecord.from_json(case["snapshot"])
            text = snapshots.load_recorded_snapshot(snapshot_folder / case_id, record)
        except snapshots.SnapshotProblem as problem:
            report.problems.append((case_id, problem.code.value))
            continue
        except KeyError:
            report.problems.append((case_id, NO_SNAPSHOT_RECORD))
            continue
        report.snapshots_verified += 1
        expected_path = fixtures_dir / case_id / EXPECTED_NAME
        if not expected_path.is_file():
            report.problems.append((case_id, NO_OFFSETS))
            continue
        card = team_card(fixtures_dir / case_id, parser)
        if card is None:
            report.problems.append((case_id, TEAM_CARD_UNREADABLE))
            continue
        expected = json.loads(expected_path.read_text(encoding="utf-8"))
        segments, breaks = expected.get("segments") or [], expected.get("breaks") or []
        if snapshots.reproduces(text.text, segments, card.evidence_text, markers) or (
            snapshots.is_kritik_set(fixtures_dir)
            and snapshots.reproduces_through_breaks(text.text, segments, card.evidence_text, markers, breaks)
        ):
            report.evidence_reproduced += 1
        else:
            report.problems.append((case_id, NOT_REPRODUCED))
            continue
        raw = (snapshot_folder / case_id / snapshots.RAW_NAME).read_bytes()
        settled = settle_gaps(case, find_gaps(SavedPage(raw, record.content_type, text.text), segments), None)
        report.gap_lines += settled.lines
        if settled.refused:
            report.problems.append((case_id, LabelProblem.RUNNING_TEXT_LEFT_OUT.value))
    return report


@dataclass
class RecordReport:
    """What `record` did, or would do: each case's outcome by ID, and the access statuses seen."""

    recorded: list[str] = field(default_factory=list)
    dropped: list[tuple[str, str]] = field(default_factory=list)
    not_recorded: list[tuple[str, str]] = field(default_factory=list)
    gap_lines: list[str] = field(default_factory=list)
    statuses: Counter[str] = field(default_factory=Counter)
    by_source_type: dict[str, Counter[str]] = field(
        default_factory=lambda: {source_type.value: Counter() for source_type in SourceType}
    )


def record_sources(
    fixtures_dir: Path,
    fetches_dir: Path,
    store_dir: Path,
    snapshot_folder: Path,
    *,
    execute: bool,
    drop_errors: bool = False,
    approve: ApproveGap,
    today: date,
) -> RecordReport:
    """Record every case's snapshot from its fetch report, or drop it; without `execute`, plan only.

    `drop_errors` is for after an ERROR case's one retry (the PM's ruling of 2026-11-19): a case
    whose report is still ERROR is dropped too. Every other outcome is unchanged by it.

    This is where a card first meets its saved page, so each gap it leaves there is found here. With
    `execute`, `approve` is asked about each gap of running text, and a case with one the coach does not
    approve is not recorded.
    """
    report = RecordReport()
    parser = DebateDocxParser()
    markers = parser.profile.cite.wiki_ellipsis_markers
    for case in sorted(_existing_cases(fixtures_dir), key=lambda case: case["case_id"]):
        case_id = case["case_id"]
        link = case.get("source_link") or ""
        manuscripts = snapshots.HAND_COPIED_LINKS if snapshots.is_kritik_set(fixtures_dir) else {}
        link = manuscripts.get(link, link)
        reading = snapshots.read_fetch_report(
            fetches_dir / f"{case_id}.json", link, hand_copied=link in manuscripts.values()
        )
        report.statuses[reading.access_status or "no report"] += 1
        report.by_source_type[case["source_type"]][reading.access_status or "no report"] += 1
        errored_again = drop_errors and reading.access_status == AccessStatus.ERROR.value
        if reading.outcome is snapshots.FetchOutcome.DROP or errored_again:
            assert reading.access_status is not None
            report.dropped.append((case_id, reading.access_status))
            if execute:
                shutil.rmtree(fixtures_dir / case_id)
                shutil.rmtree(snapshot_folder / case_id, ignore_errors=True)
            continue
        if reading.outcome is not snapshots.FetchOutcome.RECORD:
            report.not_recorded.append((case_id, reading.outcome.value))
            continue
        assert reading.snapshot_id is not None
        try:
            loaded = snapshots.load_from_store(store_dir, reading.snapshot_id)
        except snapshots.StoreError as error:
            report.not_recorded.append((case_id, str(error)))
            continue
        record = snapshots.SnapshotRecord.of(loaded, url=link, final_url=reading.final_url)
        if (case.get("snapshot") or {}).get("normalized_text_sha256") != record.normalized_text_sha256:
            # Another page: a gap approved on the old one is not a gap of this one, wherever it stands.
            keep_approvals(case, [])
        page = SavedPage(loaded.raw_bytes, record.content_type, loaded.normalized.text)
        card = team_card(fixtures_dir / case_id, parser)
        gaps, unseen = _gaps_or_why_not(
            case_id, card, page, markers, kritik=snapshots.is_kritik_set(fixtures_dir)
        )
        settled = settle_gaps(case, gaps, approve if execute else None, today)
        report.gap_lines += [*unseen, *settled.lines]
        if execute and settled.refused:
            report.not_recorded.append((case_id, LabelProblem.RUNNING_TEXT_LEFT_OUT.value))
            continue
        if execute:
            snapshots.write_snapshot_copy(loaded, snapshot_folder / case_id)
            case["source_link"] = link
            case["snapshot"] = record.to_json()
            keep_approvals(case, settled.approvals)
            write_case(fixtures_dir / case_id, case)
        report.recorded.append(case_id)
    if execute:
        write_index(fixtures_dir, retired=[case_id for case_id, _ in report.dropped])
    return report


def record_lines(report: RecordReport, *, execute: bool) -> list[str]:
    """What `record` prints: counts and case IDs, safe to send."""
    verb = ("recorded", "dropped") if execute else ("would record", "would drop")
    lines = _table("fetch reports by access status:", report.statuses)
    # The PM's request of 2026-11-19: which kinds of source survive, so the coach can lean his next
    # picks toward them. Every source type is listed, a type with no case as "no case".
    lines.append("fetch reports by source type and access status:")
    for source_type, statuses in report.by_source_type.items():
        counts = ", ".join(f"{status} {count}" for status, count in sorted(statuses.items()))
        lines.append(f"  {source_type}: {counts or 'no case'}")
    lines.append(f"{verb[0]}: {len(report.recorded)}")
    lines.append(f"{verb[1]}: {len(report.dropped)}")
    lines += [f"  {case_id}: {status}" for case_id, status in report.dropped]
    lines.append(f"not recorded: {len(report.not_recorded)}")
    lines += [f"  {case_id}: {reason}" for case_id, reason in report.not_recorded]
    lines += report.gap_lines
    if not execute:
        lines.append("dry run: nothing written; run again with --execute to record and drop")
    return lines


# The PM's ruling of 2026-11-25: one row per case, then one sign-off line, in the words of the
# scrub-and-signoff node's criterion.
REVIEW_SIGN_OFF: Final = (
    "Sign-off: I confirm this corpus represents how the team cuts cards across Policy, LD and PF, "
    "and that the span labels match my original cards. Signed: ____________  Date: ____________"
)


def render_review(fixtures_dir: Path) -> str:
    """The coach's review sheet: one row per case (ID, event, season, source type, research need and
    the card's tag), then the sign-off line. It holds the cards' tags, so it is written outside the
    repository."""
    cases = sorted(_existing_cases(fixtures_dir), key=lambda case: case["case_id"])
    lines = [
        "# Golden corpus: the coach's review",
        "",
        "Local to this machine: never commit, paste or send this file. It holds the cards' tags.",
        "",
        f"Each case's folder is under `{fixtures_dir}`. Open its `team-card.docx`, your card as it was",
        "imported, beside its `expected.docx`, the card as the platform renders it from the recorded",
        "source page with your underlining and highlighting carried over.",
        "",
        "| Case | Event | Season | Source type | Research need | Tag |",
        "|---|---|---|---|---|---|",
    ]
    for case in cases:
        expected_path = fixtures_dir / case["case_id"] / EXPECTED_NAME
        tag = (
            json.loads(expected_path.read_text(encoding="utf-8"))["tag"]
            if expected_path.is_file()
            else "not labelled"
        )
        lines.append(
            f"| `{case['case_id']}` | {case['event']} | {case['season']} | {case['source_type']} | "
            f"{_cell(case['research_need'])} | {_cell(tag)} |"
        )
    by_event = Counter(case["event"] for case in cases)
    lines += [
        "",
        f"{len(cases)} cases: " + ", ".join(f"{event} {by_event[event]}" for event in EVENTS) + ".",
        "",
        REVIEW_SIGN_OFF,
    ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="import_golden_card.py", description=(__doc__ or "").split("\n\n")[0]
    )
    commands = parser.add_subparsers(dest="command", required=True)

    listing = commands.add_parser("list", help="write a balanced shortlist outside the repo; print counts")
    listing.add_argument("inputs", nargs="+", type=Path, help="season folders to read")
    listing.add_argument(
        "--output", type=Path, required=True, help="folder outside the repo for the shortlist"
    )
    listing.add_argument("--exclude-dir", action="append", default=None, help="folder name to leave out")
    listing.add_argument("--size", type=int, default=DEFAULT_SHORTLIST_SIZE, help="shortlist size")
    listing.add_argument("--workers", type=int, default=os.cpu_count() or 1, help="parsing processes")

    importing = commands.add_parser("import", help="copy picked cards into the fixtures, scrubbed")
    importing.add_argument("--shortlist", type=Path, required=True, help="the folder `list` wrote")
    importing.add_argument("--ids", nargs="+", required=True, help="candidate IDs, space- or comma-separated")
    importing.add_argument("--denylist", type=Path, default=None, help="an optional denylist; off by default")
    importing.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)

    checking = commands.add_parser("check", help="no fixture carries metadata (or a denylist entry)")
    checking.add_argument("--denylist", type=Path, default=None, help="an optional denylist; off by default")
    checking.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)
    checking.add_argument(
        "--snapshots", type=Path, default=None, help="the local snapshot folder: verify digests and offsets"
    )

    recording = commands.add_parser("record", help="copy each case's snapshot out of the store, or drop it")
    recording.add_argument("--fetches", type=Path, required=True, help="the folder of fetch reports")
    recording.add_argument("--store", type=Path, required=True, help="the data folder the fetches used")
    recording.add_argument(
        "--snapshots",
        type=Path,
        default=snapshots.DEFAULT_SNAPSHOT_FOLDER,
        help="the local snapshot folder, outside the repository and every worktree",
    )
    recording.add_argument("--execute", action="store_true", help="record and drop; without it, a dry run")
    recording.add_argument(
        "--drop-errors",
        action="store_true",
        help="after the one retry of the ERROR cases: drop a case whose fetch failed again",
    )
    recording.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)

    reviewing = commands.add_parser("review", help="write the coach's review sheet outside the repo")
    reviewing.add_argument("--output", type=Path, required=True, help="the sheet, outside the repository")
    reviewing.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)

    retiring = commands.add_parser("retire", help="take cases out of the corpus; their IDs are never reused")
    retiring.add_argument("case_ids", nargs="+", metavar="CASE_ID", help="a case ID in the corpus")
    retiring.add_argument("--execute", action="store_true", help="retire them; without it, a dry run")
    retiring.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)

    repairing = commands.add_parser("repair", help="apply the coach's approved repairs to cases")
    repairing.add_argument(
        "--approved", type=Path, required=True, help="the approved repairs, a JSON file outside the repo"
    )
    repairing.add_argument(
        "--snapshots",
        type=Path,
        default=snapshots.DEFAULT_SNAPSHOT_FOLDER,
        help="the local snapshot folder, outside the repository and every worktree",
    )
    repairing.add_argument("--store", type=Path, default=None, help="the data folder a new case's page is in")
    repairing.add_argument("--execute", action="store_true", help="repair them; without it, a dry run")
    repairing.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)

    indexing = commands.add_parser("index", help="rewrite INDEX.md from the cases")
    indexing.add_argument("--fixtures", type=Path, default=FIXTURES_DIR, help=argparse.SUPPRESS)
    return parser


def _repair_command(arguments: argparse.Namespace, today: date, approve: ApproveGap) -> int:
    if _inside_repository(arguments.approved):
        print("the approved repairs quote the cards; keep them outside the repository", file=sys.stderr)
        return 2
    folder = arguments.snapshots.expanduser()
    if not snapshots.outside_every_checkout(folder, REPO_ROOT):
        print("the snapshot folder must be outside the repository and every worktree", file=sys.stderr)
        return 2
    approved = json.loads(arguments.approved.expanduser().read_text(encoding="utf-8"))
    repairs = approved.get("repairs") or []
    if approved.get("format") != REPAIR_FORMAT or not repairs:
        print(f"the approved repairs are not a {REPAIR_FORMAT} file", file=sys.stderr)
        return 2
    if arguments.store is None and any("new" in repair for repair in repairs):
        print("a new case needs --store, the data folder its page was fetched into", file=sys.stderr)
        return 2
    repaired, refused = repair_cases(
        repairs,
        arguments.fixtures,
        folder,
        arguments.store or folder,
        today=today,
        execute=arguments.execute,
        approve=approve,
    )
    for one in repaired:
        print(one.summary())
        for line in one.gap_lines:
            print(line)
    for refusal in refused:
        print(f"refused {refusal}")
    written = arguments.execute and not refused
    print(f"{'repaired' if written else 'would repair'} {len(repaired)}, refused {len(refused)}")
    if refused:
        print("nothing written: every repair in the file must apply")
        return 1
    print(
        "next: label_golden_card.py, then label_golden_card.py --render-expected"
        if written
        else "dry run: nothing written; run again with --execute to repair"
    )
    return 0


def main(
    argv: Sequence[str] | None = None,
    *,
    today: date | None = None,
    attest: Callable[[str], bool] | None = None,
    approve: ApproveGap | None = None,
) -> int:
    arguments = _build_parser().parse_args(argv)
    approve = approve or terminal_gap_approval(sys.stdin, sys.stdout)
    if arguments.command == "list":
        if _inside_repository(arguments.output):
            print(
                "the shortlist names files and carries team text; write it outside the repository",
                file=sys.stderr,
            )
            return 2
        excluded = (
            arguments.exclude_dir if arguments.exclude_dir is not None else list(DEFAULT_EXCLUDED_FOLDERS)
        )
        try:
            key = require_key()
        except MissingDigestKeyError as error:
            print(f"import_golden_card: {error}", file=sys.stderr)
            return 2
        listing = list_candidates(arguments.inputs, excluded, key, workers=arguments.workers)
        shortlist = choose_shortlist(listing.candidates, arguments.size)
        write_shortlist(arguments.output, shortlist)
        for line in count_lines(listing, shortlist):
            print(line)
        return 0
    if arguments.command == "retire":
        case_ids = list(dict.fromkeys(arguments.case_ids))
        present = {case["case_id"] for case in _existing_cases(arguments.fixtures)}
        for case_id in case_ids:
            if case_id not in present:
                print(f"{case_id} is not a case in the corpus; nothing retired", file=sys.stderr)
                return 2
        if arguments.execute:
            retire_cases(arguments.fixtures, case_ids)
        print(f"{'retired' if arguments.execute else 'would retire'}: {len(case_ids)}")
        for case_id in case_ids:
            print(f"  {case_id}")
        if not arguments.execute:
            print("dry run: nothing written; run again with --execute to retire")
        return 0
    if arguments.command == "repair":
        return _repair_command(arguments, today or date.today(), approve)
    if arguments.command == "index":
        write_index(arguments.fixtures)
        print(f"{INDEX_NAME}: {len(_existing_cases(arguments.fixtures))} cases")
        return 0
    if arguments.command == "review":
        if _inside_repository(arguments.output):
            print("the review sheet holds the cards' tags; write it outside the repository", file=sys.stderr)
            return 2
        output = arguments.output.expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render_review(arguments.fixtures), encoding="utf-8")
        print(f"review sheet: {len(_existing_cases(arguments.fixtures))} cases")
        return 0
    if arguments.command == "record":
        folder = arguments.snapshots.expanduser()
        if not snapshots.outside_every_checkout(folder, REPO_ROOT):
            print("the snapshot folder must be outside the repository and every worktree", file=sys.stderr)
            return 2
        if _inside_repository(arguments.fetches):
            print("the fetch reports name pages; keep them outside the repository", file=sys.stderr)
            return 2
        recorded = record_sources(
            arguments.fixtures,
            arguments.fetches.expanduser(),
            arguments.store,
            folder,
            execute=arguments.execute,
            drop_errors=arguments.drop_errors,
            approve=approve,
            today=today or date.today(),
        )
        for line in record_lines(recorded, execute=arguments.execute):
            print(line)
        return 0 if not recorded.not_recorded else 1
    try:
        denylist = NO_DENYLIST if arguments.denylist is None else load_denylist(arguments.denylist)
    except DenylistError as error:
        print(f"import_golden_card: {error}", file=sys.stderr)
        return 2
    if arguments.command == "import":
        ids = [part for value in arguments.ids for part in value.replace(",", " ").split()]
        imported, refused = import_candidates(
            read_shortlist(arguments.shortlist),
            ids,
            denylist,
            arguments.fixtures,
            today=today or date.today(),
            attest=attest or terminal_attestation(sys.stdin, sys.stdout),
        )
        for case in imported:
            print(case.summary())
        for refusal in refused:
            print(f"refused {refusal.candidate_id}: {refusal.reason}")
        print(f"imported {len(imported)}, refused {len(refused)}")
        return 0 if not refused else 1
    report = check_fixtures(arguments.fixtures, denylist)
    print(f"docx checked: {report.docx_checked}, other files checked: {report.text_files_checked}")
    for relative, problem in report.metadata_problems:
        print(f"metadata: {relative}: {problem}")
    for relative, hits in report.denylist_hits:
        print(f"denylist: {relative}: {hits} entr{'y' if hits == 1 else 'ies'} found")
    print(
        "denylist: off" if arguments.denylist is None else f"denylist: {len(denylist.replacements)} entries"
    )
    clean = report.clean
    if arguments.snapshots is not None:
        against = check_snapshots(arguments.fixtures, arguments.snapshots.expanduser())
        print(f"snapshots verified: {against.snapshots_verified} of {against.cases}")
        print(f"evidence reproduced: {against.evidence_reproduced} of {against.cases}")
        for line in against.gap_lines:
            print(line)
        for case_id, problem in against.problems:
            print(f"snapshot: {case_id}: {problem}")
        clean = clean and against.clean
    print("clean" if clean else "NOT CLEAN")
    return 0 if clean else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
