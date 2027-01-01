#!/usr/bin/env python3
"""The card selection and underlining evaluation over the golden corpus (v1-e09-t03).

    uv run scripts/run_card_span_eval.py
    uv run scripts/run_card_span_eval.py --split all
    uv run scripts/run_card_span_eval.py --split all --model-mode record --max-cost 2
    uv run scripts/run_card_span_eval.py --split all --route deep_audit
    uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/<report>.json

Each distinct golden card (`tests/fixtures/golden_cards/`, `v1-e09-t01`) is cut as `debate-research
cut` cuts one, by the platform's own `CardService` over in-memory stores, and its selection and
underlining are scored against the coach's in scored characters (`tests/evals/card_spans/metrics.py`;
the definitions are the PM's ruling of 2026-12-02). A pair of cases on one snapshot and one need is
one card, cut once and counted once.

**Folders.** The snapshots (`--snapshots`), the cassettes (`--cassettes`) and the detail
(`--detail`) stay on this machine, outside every checkout: each is refused when it lies inside one,
since the repository is public. The cassettes of one route are in `<cassettes>/<route>/`, because a
cassette's key does not name the route. The report (`--reports`, `tests/evals/baselines/card_spans/`
by default) is committed: it holds counts, scores, prompt versions, the route and the cost, never a
tag, a rationale, an offset, a URL or a word of text.

**Splits.** `--split dev` (the default), `held-out` or `all`, from `split.json` beside the harness.
No prompt is tuned on held-out results.

**Modes.** Replay (the default) reads the cassettes and calls nothing; a call nobody recorded stops
the run. Record calls the model through the dev settings' Bedrock router, behind the usage log and the
budget, and needs `--max-cost`, the binding cap on the whole run; `--route deep_audit` sends
`card.select` and `card.markup` on that route of the routing file (the candidate model). A recording
writes its report into the detail folder only; the committed report is always the replay's, and a
replay compares itself with that recording and exits 2 unless it reproduces it. A recording refuses a
route folder that holds another model's answers, since a cassette's key does not name the model and
the recording would overwrite them. It also refuses a Claude API route that names no effort: the
models' own defaults differ, so the recording would not say which effort it measured (v1-e09-t36).

**Exit status.** 0: scored, and no card quotes text its snapshot does not hold at the model's offsets.
1: scored, and `unsupported_text_rate` is above 0 (ac3). 2: stopped before scoring, with no report
written: a folder inside a checkout, a missing snapshot or a changed digest, a corpus case the split
does not name, an unrecorded call, a recording with no `--max-cost`, a model refused by the budget or
by access, or a replay that does not reproduce its recording.

**A committed report, after its route moves** (`--as-recorded REPORT`, v1-e09-t08). A replay by route
reads `<cassettes>/<route>/` and scores it as the routing file's model for that route, and stops when
another model answered those cassettes. So once `complex_reasoning` moved to Sonnet 4.6 (2026-12-03),
a replay of Haiku 4.5's baseline by route is refused. `--as-recorded` takes the route's name and its
fields (model, profile, region, max_tokens, temperature) and the split from the report instead, checks
that this checkout cuts with the prompt versions and bodies the report records, replays, and compares
the result with the report: "this replay reproduces <report>" and exit 0, or exit 2. It writes no
report, so the committed one stands; the local detail is written as usual. `--route` or `--split`
that contradicts the report, or `--model-mode record`, is refused. Which committed reports this checkout
replays is in `docs/data/card-span-committed-reports.md`. Both 1.0.0 baselines and the promoted 1.1.0
report (v1-e09-t11, from v1-e09-t09's cassettes root) are records that do not replay from it (below),
and these three commands stop; run from `54f73ad` they reproduce:

    uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/\
card.select-1.0.0+card.markup-1.0.0__anthropic.claude-haiku-4-5-20251001-v1-0.json
    uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/\
card.select-1.0.0+card.markup-1.0.0__anthropic.claude-sonnet-4-6.json

    uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/\
card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6.json --cassettes \
~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0

**Dollars** (v1-e05-t26). A replay is not held to its report's `cost_usd`, which is its tokens at the prices
of the day it was made; every token count is still compared. What a replay writes keeps the dollars of the
recording or report it reproduces, and one line gives both totals when today's prices give another.

**A record, and its replayed report** (`--write-replayed`, v1-e09-t10). From `card.markup` 1.1.0 on,
`CardSelector` widens the model's markup spans to whole words and merges overlapping same-style spans
before the guard; a report names the revision of that snap and merge its cut ran
(`run.markup_snap_and_merge`; none in a report written before it). A report cut with the revision
this checkout runs at its `card.markup` version reproduces, figure for figure, unless its cassettes do not
answer this checkout's calls (the two reasons below). One cut with another, as v1-e09-t09's 1.1.0 and 1.2.0
rounds were, is a record of what was recorded: `--as-recorded` replays it to the end, every call answered
from its cassettes, does not compare its figures, and compares the replay instead with its replayed report
beside it, `<report stem>__replayed.json` (`run.replay_of` names the record), when there is one; exit 0, or
2 when the replayed report does not reproduce.
`--write-replayed` writes that replayed report and its
Markdown beside the record, which stays as it was. A plain replay never overwrites a record, and never
compares itself with a recording cut with another revision; both stop with exit 2. The three replayed
reports are written from the round's cassette root:

    uv run scripts/run_card_span_eval.py --as-recorded tests/evals/baselines/card_spans/\
card.select-1.1.0+card.markup-1.1.0__anthropic.claude-sonnet-4-6__dev.json \
--cassettes ~/.debate-intelligence/golden-cassettes-card-prompts/card.select-1.1.0+card.markup-1.1.0 \
--write-replayed

**A record that does not replay from this checkout** (v1-e09-t23). A `model.repair` request carries the
failed answer's whole JSON schema, so a change to an answer's schema changes every repair's cassette
key: since v1-e09-t13 changed `MarkupSuggestion` (300 spans, underline and highlight reworded), 13
committed reports stop at their first markup repair. A report records, for each prompt its run
repaired, the SHA-256 of the schema its repairs carried (`run.repair_schemas`; none for a run with no
repair). `--as-recorded` compares it with what this checkout's repair of that prompt carries, and
refuses a report whose repairs carried another before it replays anything (exit 2, naming the prompt
and both digests); `--write-replayed` is refused with it. Such a report is a record of what was
recorded: it replays from a commit whose repairs carry its schema (`54f73ad`, dev before v1-e09-t13's
merge, for the 13), and is recorded again only on the PM's ruling. A run that repaired prints the
schemas, one line per prompt.

**The same, for a card cut partway through a paragraph** (v1-e09-t25). `CardSelector` moves every cut to
its first paragraph's start and its last paragraph's end, and `card.markup` is asked about the moved cut,
so the markup recorded for a card cut partway through a paragraph answers no call this checkout makes. A
report records how many such cards its run has (`run.cards_cut_partway_through_a_paragraph`; a run with
none, as every run since is, has no such key). `--as-recorded` refuses a report that has any before it
replays anything, and `--write-replayed` with it, naming this reason beside the schema's when a report has
both. Seven committed reports that replayed until then stop for it; they replay from `c93d294`, dev before
v1-e09-t25's merge.

**The same, for a card cut as several passages** (v1-e09-t43). `CardSelector` joins a selection's passages
into one, so nothing between a cut's first and last word is left out, and `card.markup` is asked about the
joined cut. A report records how many of its cards were cut as several passages
(`run.cards_cut_as_several_passages`, absent for none, as for every run since), and is refused the same
way when it has any.

**The card's type, and samples** (v1-e09-t17). A `card.select` version that reads a card's type
(1.4.0 on) is given each card's from `--card-types` (the coach's, `tests/evals/card_spans/card_types.json`
by default): the file must name exactly the corpus's cases, and every card the run cuts must carry a
type the coach has confirmed, or the run stops. A version that reads no type is given none: its run reads
the file for the golden set's digest alone, confirmed or not. `--sample N` names one of several recordings
of the same versions and route, each into its own cassette root (a cassette's key is the call, and the
samples of one card are one call): the report, the recording and the detail are `<name>__sample-<N>`, and
the report's run records the sample, so `--as-recorded` replays it under its own name. The paired
comparison reads each arm's samples by those names.

**The same version with no type** (`--no-card-types`, v1-e09-t34). A cut whose type is not known sends such a
version none, which is other text. This option measures that: no card is given its type, the report is named
`<name>__no-types` before any sample's suffix, and its run says so (`run.card_types: none`). The promotion
gate asks for one when the version is to be the untyped pin. A version that reads no type refuses the option.

**Another recording's answers** (`--reuse FOLDER`, v1-e09-t18). A recording can read the cassettes roots of
earlier recordings first: a call one of them answered is copied into `--cassettes`, and only the others are
asked of the model (`tests/evals/card_spans/reused_answers.py`). So a second arm marks up the first arm's
own cuts, and after a golden card is repaired only that card is asked again. Every answer in the folder must
be from this run's models and efforts. Given the recording's own root, it goes on with one that stopped.

**A second look at each cut** (`--extend-version V`, v1-e09-t46). Each cut is then shown to `card.extend`,
which can only lengthen it, before `card.markup` marks it up; with no such option nothing is asked, and the
report is named and counted as ever. With `--cuts-only` the run stops at the cuts: `card.markup` is never
asked, and the report, `<name>__cuts`, gives each card's cut before the look and after it
(`tests/evals/card_spans/second_look.py`). Both kinds of recording need `--reuse`, and pay for one step
alone: a cuts recording asks the model only `card.extend`, and one that marks up only `card.markup`, each
with its repairs. A call before that step which no folder answers stops the run, since a new first cut would
not be the baseline's. A `card.extend` version still a draft is not recorded: the PM reads it first.
`python -m tests.evals.card_spans.second_look_rule` judges the reports.

**`card.select`'s cuts alone** (`--cuts-only` with neither `--extend-version` nor `--trim-version`,
v1-e09-t19). The run stops at the cuts `card.select` made, so a new version of it is judged before any markup
is paid for (`tests/evals/card_spans/select_cuts.py`, and the rule in `worked_examples_rule.py`).
`--only-card CASE-ID` cuts one card alone, for a version that changes one card's prompt, and the report is
named for it. `--leave-out-card CASE-ID` cuts every card but one, for a version that sends that card the words
an earlier one did, so its saved answer stands (v1-e09-t61): the report's run says so, and its name adds
`__without-CASE-ID`. No recording, of cuts or of cards, is made with a draft `card.select`.

**Underlining grown to whole sentences** (`--whole-sentences`, v1-e09-t45). Code then grows each phrase a
labelled `card.markup` version underlines to its whole sentence, after the answer is accepted. The calls are
the same, so one recording's answers are scored either way. The report is named `<name>__whole-sentences`
before any sample's suffix, and its run says so (`run.whole_sentences`), which `--as-recorded` reads.

**A look that labels what it passes** (`--extend-version 2.0.0`, v1-e09-t56) is given only to a cut
`card.select` 1.1.0 named as one passage. With `--cuts-only`, `--from-coachs-cuts` gives it each dev card cut
exactly where the coach cut it instead: `card.select` is not asked, and the report is `<name>__coachs-cuts`.
Each of those cuts is right already, so whatever the look changes is harm.
`python -m tests.evals.card_spans.short_cut_rule` judges both reports.

**A trim of each joined cut** (`--trim-version V`, v1-e09-t56). A cut whose `card.select` 1.1.0 answer named
several passages is shown to `card.trim`, which can only shorten it at its two ends; every other cut is left
as it is and nothing is asked. All else is as for a second look: `--cuts-only`, `--reuse`, one step paid for
at a time, and no recording with a draft. `python -m tests.evals.card_spans.trim_rule` judges the reports.

**The golden set, and its versions** (v1-e09-t37). Each report's run names the set it was scored on
(`run.golden_set`, defined in `tests/evals/card_spans/golden_set.py`), card types included, and the
comparison refuses reports of two sets. `golden_sets/versions.json` lists the versions. A run is scored on
the current one, and stops when the committed cards, types or split are not what it lists: a changed card is
a new version. A report on version 2 is named `<name>__golden-2`, before a sample's `__sample-<N>`; version
1's names stand. `--as-recorded` reads the version its report was scored on, version 1 from its frozen
files, and no replay writes over a report of another set. `--fixtures`, `--split-file` or `--card-types`
given by hand are read as given.

**An answer that is only too long** (v1-e09-t62). An answer of `card.select` or `card.markup` whose one fault
is an explanation over 1,000 characters is kept and its explanation shortened, where every run before
repaired it. A report's run names the rule's revision and counts those answers (`run.long_explanations`),
and a report with any is named `<name>__explanations-shortened`, before a sample's suffix. A report that names
no revision was made without the rule: `--as-recorded` replays it without, so it still reproduces, and no
replay writes over it. `--repair-long-explanations` replays any other saved answers as before the rule.

**An answer that does not support its need** (v1-e09-t70). A `card.select` answer that calls its evidence
`tangential` makes no card: its row is refused with `EVIDENCE_DOES_NOT_SUPPORT_NEED`, scores nothing and has
no `card.markup` call. Every run before that rule cut a card from one. `--as-recorded` reads which it was
from the report's own rows and replays it the same way, and no replay writes over a report made the other
way. `--cut-unsupported-needs` replays any other saved answers as before the rule. A `--cuts-only` run makes
no cards, so it scores such an answer's cut as before.

**A card with every word underlined** (`--mark-again-version V`, v1-e09-t58). An accepted `card.markup`
answer that underlines every word of its cut is then asked about once more by `card.mark_again`, on
`card.markup`'s route, and whole sentences are left off a card they would fill. Each card's row says what
became of its second question, and the run counts them (`run.every_word_underlined`); a run with no such
option has neither. A recording with `--reuse` may ask the model the second question alone. One the budget or
the provider refused stops the run. `--only-card` works for a run that marks up too: the report is
`<name>__<card>`, and `--as-recorded` reads the card from it. No recording is made with a draft.
`python -m tests.evals.card_spans.every_word_rule` judges the six second answers.

**Passages that lie far apart** (`--select-again-version V`, v1-e09-t73). A cut whose `card.select` answer
named passages more than 5,000 characters apart is asked about once more by `card.select_again`, on
`card.select`'s route, for one passage. Its row says what became of the second answer
(`second_selection`), and the run names the rule's revision and counts them (`run.far_passages`); a run with
no such option has neither. A recording with `--reuse` may ask the model that question and the `card.markup`
of a cut it changed, and nothing else. One the budget or the provider refused stops the run.
`python -m tests.evals.card_spans.far_passages_rule` judges the trial.

**The selection of a card whose markup was refused** (v1-e09-t38). A refused card scores 0 on every metric,
its selection too, though `card.markup` was the one refused. So each row and each mean also have
`selection_before_markup`: the same precision, recall and F1, with such a card scored on the selection it was
cut from. A card `card.select` was refused on, or whose answer does not support its need, scores 0 there too.
The last line and the tables show it only where it differs, no rule reads it, and a `--cuts-only` run has
none. A report made before has none either: it still reproduces, and no plain replay writes over it.
`--as-recorded REPORT --score-again-into FOLDER` writes that replay, with the new figures, into a folder
outside every checkout, once it has reproduced the report.

The local detail folder (`<detail>/<report stem>/`; `<report stem>__replayed/` for a record's
replay) holds `detail.json`, the model's offsets, tags and rationales per card, and `lowest-f1/`, the
five cards with the lowest selection F1 rendered as DOCX beside the case's `expected.docx`: how the
coach reviews the worst cases.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import Any, Final

REPO_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tests.evals.card_spans import split as splits  # noqa: E402
from tests.evals.card_spans.card_types import (  # noqa: E402
    CARD_TYPES_FILE,
    CardTypeError,
    check_covers,
    read_card_types,
    type_of_card,
)
from tests.evals.card_spans.corpus import (  # noqa: E402
    DEFAULT_CASSETTES,
    DEFAULT_DETAIL,
    DEFAULT_SNAPSHOTS,
    EXPECTED_DOCX_NAME,
    FIXTURES_DIR,
    CardGroup,
    GoldenCase,
    SetupError,
    group_cases,
    outside_checkout,
    read_corpus,
)
from tests.evals.card_spans.golden_set import (  # noqa: E402
    RUN_KEY,
    GoldenSetError,
    GoldenSetFiles,
    golden_set_digest,
    golden_set_files_of,
    golden_set_name,
    golden_set_of,
    golden_set_version,
)
from tests.evals.card_spans.report import (  # noqa: E402
    NO_CARD_TYPES,
    SELECTION_BEFORE_MARKUP,
    RunInfo,
    build_report,
    cuts_unsupported_needs,
    exit_status,
    long_explanation_rule,
    long_explanations,
    render_markdown,
    report_stem,
    reproduces,
    scores_selection_before_markup,
    shows_selection_before_markup,
    with_the_dollars_of,
)
from tests.evals.card_spans.reused_answers import ReusingRouter  # noqa: E402
from tests.evals.card_spans.runner import (  # noqa: E402
    CallRecord,
    CardRun,
    CardSeam,
    PromptVersions,
    run_groups,
    select_groups,
)
from tests.evals.card_spans.second_look import cuts_report, run_second_looks  # noqa: E402
from tests.evals.card_spans.second_look_rule import CUTS_FORMAT, THE_COACHS  # noqa: E402
from tests.evals.card_spans.select_cuts import run_select_cuts, select_cuts_report  # noqa: E402
from tests.evals.card_spans.select_cuts import summary as select_cuts_summary  # noqa: E402
from tests.evals.card_spans.worked_examples_rule import SELECT_CUTS_FORMAT  # noqa: E402

from debate_core.application.card_selection import (  # noqa: E402
    CARD_MARKUP_VERSION,
    CARD_SELECT_VERSION,
    EXTEND_LABELS_FROM_VERSION,
    SECOND_STEP_SELECT_VERSION,
    labels_what_it_passes,
    markup_sentence_rule,
    markup_snap_and_merge_revision,
    takes_card_type,
)
from debate_core.application.errors import DomainError  # noqa: E402
from debate_core.application.ports.model_router import ModelRouter  # noqa: E402
from debate_core.application.structured_output import (  # noqa: E402
    ASKS_AGAIN,
    REPAIR_PROMPT_ID,
    REPAIR_PROMPT_VERSION,
    RenderedPrompt,
    repair_prompt,
    repaired_prompt_id,
)
from debate_core.domain import Card  # noqa: E402
from debate_core.domain.model_contracts import ModelPrompt, TaskClass  # noqa: E402
from debate_core.evidence.card_rendering import CardToRender, CiteText, RenderRefused  # noqa: E402
from debate_core.evidence.card_types import CardType  # noqa: E402
from debate_core.evidence.docx_renderer import render_cards_docx  # noqa: E402
from debate_core.evidence.explanations import LONG_EXPLANATION_REVISION  # noqa: E402
from debate_core.evidence.far_passages import FAR_PASSAGES_REVISION  # noqa: E402
from debate_core.evidence.format_profile import load_format_profile  # noqa: E402
from debate_core.evidence.manifest import MANIFEST_VERSION, CardManifest, SnapshotReference  # noqa: E402
from debate_core.evidence.selection_contract import (  # noqa: E402
    CARD_EXTEND_PROMPT_ID,
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_SELECT_AGAIN_PROMPT_ID,
    CARD_TRIM_PROMPT_ID,
)
from debate_core.integrations.models.errors import UnknownPromptError  # noqa: E402
from debate_core.integrations.models.model_mode import ModelMode  # noqa: E402
from debate_core.integrations.models.prompt_registry import PromptRegistry  # noqa: E402
from debate_core.integrations.models.record_replay import RecordReplayModelRouter  # noqa: E402
from debate_core.integrations.models.routing_policy import (  # noqa: E402
    CLAUDE_PROVIDERS,
    ModelRoute,
    RoutingPolicy,
)
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing  # noqa: E402

__all__ = [
    "REPLAYED_SUFFIX",
    "RecordedReplay",
    "ReplayState",
    "checkout_prompts",
    "checkout_repair_schema",
    "held_to",
    "main",
    "recorded_replay",
    "repair_schema_mismatches",
    "replay_state",
    "replayed_stem",
    "replays_from_this_checkout",
    "reproduces_from_this_checkout",
    "stem_model",
]

PROMPT_IDS: Final = ("card.select", "card.markup", REPAIR_PROMPT_ID)
"""The prompts a cut calls when it is given no second look (:func:`_prompt_ids` has the rest), in order: the
report records each one's version and body digest, and its file name the first two's (v1-e09-t09 added
`model.repair`, which v1-e09-t04's gate matches on)."""
VERSION_OPTIONS: Final = {"card.select": "select_version", "card.markup": "markup_version"}
"""The prompt each version option names, by its attribute on the parsed arguments."""
ROUTES: Final = {"complex_reasoning": TaskClass.COMPLEX_REASONING, "deep_audit": TaskClass.DEEP_AUDIT}
"""The routes a card's calls may go on: the one the prompts declare, or the candidate standing in."""
DEFAULT_ROUTE: Final = "complex_reasoning"
DEFAULT_ROUTING_FILE: Final = REPO_ROOT / "config" / "model_routing.dev.yaml"
DEFAULT_REPORTS: Final = REPO_ROOT / "tests" / "evals" / "baselines" / "card_spans"
FORMAT_PROFILES_DIR: Final = REPO_ROOT / "config" / "format_profiles"
LOWEST: Final = 5
"""How many of the lowest-scoring cards the detail renders for the coach."""
DETAIL_NAME: Final = "detail.json"
RECORD_REPORT_NAME: Final = "record-report.json"
LOWEST_FOLDER: Final = "lowest-f1"
REPLAYED_SUFFIX: Final = "__replayed"
"""What a replayed report's name adds to its record's: `<record stem>__replayed.json` (v1-e09-t10)."""
WHOLE_SENTENCES_SUFFIX: Final = "__whole-sentences"
"""What the name of a report whose underlining code grew to whole sentences adds (v1-e09-t45)."""
NO_CARD_TYPES_SUFFIX: Final = "__no-types"
"""What the name of a report cut with no card type, at a version that reads one, adds (v1-e09-t34)."""
LONG_EXPLANATIONS_SUFFIX: Final = "__explanations-shortened"
"""What the name of a report with an answer whose explanation code shortened adds (v1-e09-t62)."""
COACHS_CUTS_SUFFIX: Final = "__coachs-cuts"
"""What the name of a report of looks at the coach's own cuts adds, in the same place (v1-e09-t56)."""
CUTS_SUFFIX: Final = "__cuts"
"""What the name of a cuts report adds, after any sample's: `<name>__cuts` (v1-e09-t46)."""
SAMPLE_SUFFIX: Final = "__sample-"
"""What a sample's name adds: `<name>__sample-<N>` (v1-e09-t17, the PM's ruling Q4 A of 2026-12-15)."""


def _arguments(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n", 1)[0] if __doc__ else None,
        epilog=(
            "--as-recorded replays a committed report on the route, split and prompts it records, "
            "whatever the routing file routes now, and exits 2 unless it reproduces the report; it "
            "writes no report. A report cut with another markup snap and merge than this checkout's is "
            "checked only as a record, and --write-replayed writes this checkout's replay beside it. "
            "The module's docstring has the committed baselines' commands."
        ),
    )
    parser.add_argument(
        "--split",
        choices=splits.SPLITS,
        help=f"default {splits.DEFAULT_SPLIT}; with --as-recorded, the report's",
    )
    parser.add_argument("--model-mode", choices=("replay", "record"), default="replay")
    parser.add_argument("--max-cost", type=float, metavar="USD", help="record: the cap on the whole run")
    parser.add_argument(
        "--route", choices=tuple(ROUTES), help=f"default {DEFAULT_ROUTE}; with --as-recorded, the report's"
    )
    parser.add_argument(
        "--select-version",
        help=f"the card.select version to cut with; default {CARD_SELECT_VERSION}, what cut runs; with "
        "--as-recorded, the report's",
    )
    parser.add_argument(
        "--markup-version",
        help=f"the card.markup version to cut with; default {CARD_MARKUP_VERSION}, what cut runs; with "
        "--as-recorded, the report's",
    )
    parser.add_argument(
        "--extend-version",
        help="give every cut a second look with this card.extend version, which can only lengthen it "
        "(v1-e09-t46); default none, what cut runs; with --as-recorded, the report's",
    )
    parser.add_argument(
        "--cuts-only",
        action="store_true",
        help="stop at the cuts, before any markup, and write a cuts report, <name>__cuts: with "
        "--extend-version or --trim-version the cuts that step made, and with neither card.select's own "
        "(v1-e09-t19)",
    )
    parser.add_argument(
        "--only-card",
        action="append",
        default=[],
        metavar="CASE-ID",
        help="without --extend-version or --trim-version: cut this card alone, and name it in the report "
        "(v1-e09-t19); may be given more than once; with --as-recorded, the report's",
    )
    parser.add_argument(
        "--leave-out-card",
        action="append",
        default=[],
        metavar="CASE-ID",
        help="with --cuts-only alone: do not cut this card, and say so in the report and its name "
        "(v1-e09-t61); may be given more than once",
    )
    parser.add_argument(
        "--from-coachs-cuts",
        action="store_true",
        help="with --cuts-only and an --extend-version that labels what it passes: look again at each dev "
        "card cut where the coach cut it, and write <name>__coachs-cuts (v1-e09-t56)",
    )
    parser.add_argument(
        "--trim-version",
        help="ask this card.trim version where the argument starts and ends in each cut that joined several "
        "passages, which can only shorten it (v1-e09-t56); default none, what cut runs; with "
        "--as-recorded, the report's",
    )
    parser.add_argument(
        "--mark-again-version",
        help="ask this card.mark_again version once about a card whose card.markup answer underlines every "
        "word, and leave whole sentences off a card they would fill (v1-e09-t58); default none, though cut "
        "asks at the version config/promoted.yaml pins (v1-e09-t68); with --as-recorded, the report's",
    )
    parser.add_argument(
        "--select-again-version",
        help="ask this card.select_again version once for one passage when card.select's lie far apart "
        "(v1-e09-t73); default none, what cut runs; with --as-recorded, the report's",
    )
    parser.add_argument("--routing-file", type=Path, default=DEFAULT_ROUTING_FILE)
    parser.add_argument("--environment", default="dev", help="record: the settings profile (dev)")
    parser.add_argument("--fixtures", type=Path, default=FIXTURES_DIR)
    parser.add_argument("--split-file", type=Path, default=splits.SPLIT_FILE)
    parser.add_argument(
        "--card-types",
        type=Path,
        default=CARD_TYPES_FILE,
        help="the coach's card types: part of the golden set's digest, and given to a version that reads one",
    )
    parser.add_argument(
        "--no-card-types",
        action="store_true",
        help="cut with no card type at a version that reads one, as a cut whose type is not known does; "
        "names the report <name>__no-types",
    )
    parser.add_argument(
        "--whole-sentences",
        action="store_true",
        help="grow each underlined phrase to its whole sentence in code, at a card.markup version that names "
        "sentences; names the report <name>__whole-sentences",
    )
    parser.add_argument(
        "--repair-long-explanations",
        action="store_true",
        help="replay as before v1-e09-t62: an answer whose only fault is a long explanation is repaired",
    )
    parser.add_argument(
        "--cut-unsupported-needs",
        action="store_true",
        help="replay as before v1-e09-t70: an answer that does not support its need is cut into a card",
    )
    parser.add_argument(
        "--sample",
        type=int,
        metavar="N",
        help="one of several recordings of the same versions and route; names the report <name>__sample-<N>",
    )
    parser.add_argument(
        "--reuse",
        type=Path,
        action="append",
        default=[],
        metavar="FOLDER",
        help="record: another recording's cassettes root, read first; a call it answered is copied into "
        "--cassettes and not asked of the model again",
    )
    parser.add_argument("--snapshots", type=Path, default=DEFAULT_SNAPSHOTS)
    parser.add_argument("--cassettes", type=Path, default=DEFAULT_CASSETTES)
    parser.add_argument("--reports", type=Path, default=DEFAULT_REPORTS)
    parser.add_argument("--detail", type=Path, default=DEFAULT_DETAIL)
    parser.add_argument(
        "--as-recorded",
        type=Path,
        metavar="REPORT",
        help=(
            "replay a committed report on the route it records, from that route's cassette folder, "
            "whatever the routing file routes now; exit 2 unless the replay reproduces it"
        ),
    )
    parser.add_argument(
        "--write-replayed",
        action="store_true",
        help=(
            "with --as-recorded, for a report cut with another markup snap and merge than this "
            f"checkout's: write this checkout's replay of it beside it, as <report>{REPLAYED_SUFFIX}.json"
        ),
    )
    parser.add_argument(
        "--score-again-into",
        type=Path,
        metavar="FOLDER",
        help=(
            "with --as-recorded, for a report that reproduces: write this checkout's replay, with every "
            "figure it scores, into FOLDER, outside every checkout; the committed report stands"
        ),
    )
    return parser.parse_args(argv)


# --------------------------------------------------------------------------------------------
# A committed report, replayed as it was recorded (v1-e09-t08)
# --------------------------------------------------------------------------------------------

ROUTE_FIELDS: Final = ("model_id", "inference_profile", "region", "max_tokens", "temperature")
"""What every report records of its route (`_route`), and what an `--as-recorded` replay takes from it."""
CALL_FIELDS: Final = ("provider", "effort")
"""What a report records of its route since v1-e09-t12, beside ROUTE_FIELDS: who answered the calls
and at which effort. Sonnet 5.5 is recorded at two effort levels on one model id, and the promotion
gate matches a report's `effort` with prod's route (`scripts/compare_evals.py`), so a report has to
say which it measured. A report written before has neither key, and an `--as-recorded` replay of it
takes none, so it replays exactly as before."""


@dataclass(frozen=True)
class RecordedReplay:
    """What a report says its run was: the route's name and fields, the split and the prompts."""

    route_name: str
    route: Mapping[str, Any]
    split: str
    prompts: list[dict[str, str]]
    markup_snap_and_merge: str | None = None
    """The revision of the markup snap and merge the report's cut ran; None for none, as before v1-e09-t10."""
    replay_of: str | None = None
    """For a replayed report, the file name of the record it replays."""
    prompt_routes: Mapping[str, Mapping[str, Any]] = field(default_factory=dict[str, Mapping[str, Any]])
    """The card prompts the run sent on routes of their own, each route's fields; none before v1-e09-t12."""
    sample: int | None = None
    """Which recording of its versions and route the report is, from 1; None before v1-e09-t17."""
    repair_schemas: Mapping[str, str] = field(default_factory=dict[str, str])
    """For each prompt the run repaired, the SHA-256 of the answer schema its repairs carried; none for a
    run that repaired nothing, or a report written before v1-e09-t23."""
    no_card_types: bool = False
    """Whether a version that reads a card's type was given none (v1-e09-t34)."""
    cards_cut_partway: int = 0
    """How many of the run's cards were cut partway through a paragraph, which this checkout cuts none
    (v1-e09-t25); 0 for a report that names no count."""
    cards_cut_as_several_passages: int = 0
    """How many of the run's cards were cut as several passages, which this checkout cuts none
    (v1-e09-t43); 0 for a report that names no count."""
    whole_sentences: bool = False
    """Whether the run's underlining was grown to whole sentences (v1-e09-t45)."""
    long_explanations: str | None = None
    """The revision of the rule for long explanations the run was made with; None for none, as before
    v1-e09-t62: its replay repairs such answers, as the run did."""
    far_passages: str | None = None
    """The revision of the rule for far-apart passages the run asked by (v1-e09-t73); None for a run that
    asked nothing of them."""
    only_cards: tuple[str, ...] = ()
    """The only cards the run cut, by id; none for a run of its whole split (v1-e09-t58)."""
    cuts_unsupported_needs: bool = False
    """Whether the run cut a card from an answer that does not support its need, as every run before
    v1-e09-t70 did. False for a report with no such answer, which reads the same either way."""


def recorded_replay(report: Path) -> RecordedReplay:
    """Read the route, split and prompts a committed report records; raise `SetupError` if it cannot."""
    try:
        document = json.loads(report.read_text(encoding="utf-8"))
        run, route, prompts = document["run"], document["route"], document["prompts"]
        recorded = RecordedReplay(
            route_name=run["route_name"],
            route=_recorded_route(route),
            split=run["split"],
            prompts=[
                {"prompt_id": p["prompt_id"], "version": p["version"], "body_sha256": p["body_sha256"]}
                for p in prompts
            ],
            markup_snap_and_merge=run.get("markup_snap_and_merge"),
            replay_of=run.get("replay_of"),
            prompt_routes={
                prompt_id: _recorded_route(prompt_route)
                for prompt_id, prompt_route in (document.get("prompt_routes") or {}).items()
            },
            sample=run.get("sample"),
            repair_schemas=dict(run.get("repair_schemas") or {}),
            no_card_types=run.get("card_types") == NO_CARD_TYPES,
            cards_cut_partway=int(run.get("cards_cut_partway_through_a_paragraph") or 0),
            cards_cut_as_several_passages=int(run.get("cards_cut_as_several_passages") or 0),
            whole_sentences=run.get("whole_sentences") is True,
            long_explanations=long_explanation_rule(document),
            far_passages=(run.get("far_passages") or {}).get("rule"),
            only_cards=tuple(run.get("only_cards") or ()),
            cuts_unsupported_needs=cuts_unsupported_needs(document),
        )
        cuts = document.get("format") == CUTS_FORMAT
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SetupError(f"{report} is not a card span report this harness can replay: {error!r}") from error
    if cuts:
        raise SetupError(
            f"{report} is a cuts report: replay it with --cuts-only, on the versions and routes it names"
        )
    if recorded.route_name not in ROUTES:
        raise SetupError(f"{report} records the route {recorded.route_name}, which no card call goes on")
    if recorded.split not in splits.SPLITS:
        raise SetupError(f"{report} records the split {recorded.split}, which split.json does not have")
    return recorded


def reproduces_from_this_checkout(recorded: RecordedReplay) -> bool:
    """Whether this checkout's replay of a report must reproduce its figures (v1-e09-t10).

    It must when the report's cut ran the markup snap and merge this checkout runs at the report's
    `card.markup` version, and its cassettes answer this checkout's calls
    (:func:`replays_from_this_checkout`, which :func:`replay_state` asks first).
    A report cut with another (v1-e09-t09's 1.1.0 and 1.2.0 rounds, cut with none) is a record of what
    was recorded, and its replay by this checkout is the replayed report beside it.
    """
    try:
        markup = _versions_of(recorded.prompts).markup
    except KeyError as error:
        raise SetupError(f"the report names no {error.args[0]} version") from error
    return recorded.markup_snap_and_merge == markup_snap_and_merge_revision(markup)


class ReplayState(StrEnum):
    """What this checkout's `--as-recorded` replay of a report is (v1-e09-t23, the PM's ruling Q1 A)."""

    REPRODUCES = "reproduces"
    """Replayed and compared figure for figure."""
    RECORD = "a record, replayed beside it"
    """Cut with another markup snap and merge: replayed to the end, compared with its replayed report."""
    DOES_NOT_REPLAY = "a record that does not replay from this checkout"
    """Its repairs carried an answer schema this checkout's repairs do not, or its run cut cards partway
    through a paragraph or as several passages and asked `card.markup` about cuts this checkout does not
    make: its cassettes do not answer this checkout's calls, and it is refused before any replay."""


def checkout_repair_schema(prompt_id: str, version: str) -> str:
    """The SHA-256 of the answer schema this checkout's repair of `prompt_id` at `version` carries."""
    schema = PromptRegistry.load(REPO_ROOT / "prompts").get(prompt_id, version).schema
    failed = ModelPrompt(prompt_id=prompt_id, prompt_version=version, variables={})
    carried = repair_prompt(failed, RenderedPrompt(system="unsent", user="unsent"), schema, ()).variables[
        "json_schema"
    ]
    assert isinstance(carried, str)
    return hashlib.sha256(carried.encode("utf-8")).hexdigest()


def repair_schema_mismatches(recorded: RecordedReplay) -> list[tuple[str, str, str]]:
    """Each prompt whose repairs, as the report records them, carried another answer schema than this
    checkout's: (prompt id, the recorded digest, this checkout's)."""
    named = {prompt["prompt_id"]: prompt["version"] for prompt in recorded.prompts}
    mismatches = []
    for prompt_id, digest in sorted(recorded.repair_schemas.items()):
        if prompt_id not in named:
            raise SetupError(f"the report names repairs of {prompt_id}, a prompt it does not record")
        # A second question's repair carries the schema of the prompt whose request it asks (v1-e09-t58).
        answers = ASKS_AGAIN.get(prompt_id, prompt_id)
        checkout = checkout_repair_schema(answers, named[answers])
        if checkout != digest:
            mismatches.append((prompt_id, digest, checkout))
    return mismatches


def replays_from_this_checkout(recorded: RecordedReplay) -> bool:
    """Whether this checkout's cassette keys can answer every call the report's run made (v1-e09-t23):
    its repairs carried this checkout's schemas, and no card was cut partway through a paragraph
    (v1-e09-t25) or as several passages (v1-e09-t43)."""
    return not _why_it_does_not_replay(recorded)


def _why_it_does_not_replay(recorded: RecordedReplay) -> list[tuple[str, str]]:
    """Each reason this checkout cannot answer the run's calls, with what it means for its cassettes."""
    reasons: list[tuple[str, str]] = []
    mismatches = repair_schema_mismatches(recorded)
    if mismatches:
        carried = "; ".join(
            f"its {prompt_id} repairs carried the answer schema {recorded_digest}, and this checkout's carry "
            f"{checkout}"
            for prompt_id, recorded_digest, checkout in mismatches
        )
        reasons.append(
            (
                carried,
                "A repair's cassette key covers the schema it carries, so its model.repair cassettes answer "
                "none of this checkout's repairs.",
            )
        )
    if recorded.long_explanations not in (None, LONG_EXPLANATION_REVISION):
        reasons.append(
            (
                f"its run kept long explanations by revision {recorded.long_explanations} of the rule, and "
                f"this checkout's is revision {LONG_EXPLANATION_REVISION}",
                "Another revision may keep other answers.",
            )
        )
    if recorded.far_passages not in (None, FAR_PASSAGES_REVISION):
        reasons.append(
            (
                f"its run asked about far-apart passages by revision {recorded.far_passages} of the rule, "
                f"and this checkout's is revision {FAR_PASSAGES_REVISION}",
                "Another revision may ask about other cuts, or keep other answers.",
            )
        )
    cuts = [
        f"its run cut cards {how} ({count}), and this checkout cuts none"
        for how, count in (
            ("partway through a paragraph", recorded.cards_cut_partway),
            ("as several passages", recorded.cards_cut_as_several_passages),
        )
        if count
    ]
    if cuts:
        reasons.append(
            (
                "; ".join(cuts),
                "card.markup is asked about the cut, so its card.markup cassettes for those cards answer "
                "none of this checkout's calls.",
            )
        )
    return reasons


def replay_state(recorded: RecordedReplay) -> ReplayState:
    """What an `--as-recorded` replay of the report is from this checkout."""
    if not replays_from_this_checkout(recorded):
        return ReplayState.DOES_NOT_REPLAY
    return ReplayState.REPRODUCES if reproduces_from_this_checkout(recorded) else ReplayState.RECORD


def replayed_stem(stem: str) -> str:
    """The name, without `.json`, of the replayed report of the report named `stem`."""
    return stem if stem.endswith(REPLAYED_SUFFIX) else f"{stem}{REPLAYED_SUFFIX}"


def _snap_and_merge(revision: str | None) -> str:
    return "no markup snap and merge" if revision is None else f"markup snap and merge revision {revision}"


def _checkout_cut(markup_version: str) -> str:
    revision = markup_snap_and_merge_revision(markup_version)
    named = "no markup snap and merge" if revision is None else f"revision {revision}"
    return f"this checkout cuts card.markup {markup_version} with {named}"


def checkout_prompts(
    select_version: str = CARD_SELECT_VERSION, markup_version: str = CARD_MARKUP_VERSION
) -> list[dict[str, str]]:
    """The prompt versions and body digests a run of this checkout cuts with, the pinned ones by default."""
    versions = PromptVersions(select=select_version, markup=markup_version)
    return _prompts(PromptRegistry.load(REPO_ROOT / "prompts"), versions)


def _versions_of(prompts: Sequence[Mapping[str, str]]) -> PromptVersions:
    """The versions a report's prompts name; a report that names no `model.repair` ran the pinned one."""
    named = {prompt["prompt_id"]: prompt["version"] for prompt in prompts}
    return PromptVersions(
        select=named["card.select"],
        markup=named["card.markup"],
        repair=named.get(REPAIR_PROMPT_ID, REPAIR_PROMPT_VERSION),
        extend=named.get(CARD_EXTEND_PROMPT_ID),
        trim=named.get(CARD_TRIM_PROMPT_ID),
        mark_again=named.get(CARD_MARK_AGAIN_PROMPT_ID),
        select_again=named.get(CARD_SELECT_AGAIN_PROMPT_ID),
    )


def _golden_files(arguments: argparse.Namespace) -> GoldenSetFiles | None:
    """The files of the version the report named by `--as-recorded` was scored on, or None: for any other
    run, and for one given its own fixtures, split or card types, which are read as given (v1-e09-t37)."""
    committed = (FIXTURES_DIR, splits.SPLIT_FILE, CARD_TYPES_FILE)
    given = (arguments.fixtures, arguments.split_file, arguments.card_types)
    if arguments.as_recorded is None or given != committed:
        return None
    try:
        return golden_set_files_of(json.loads(arguments.as_recorded.read_text(encoding="utf-8")))
    except GoldenSetError as error:
        raise SetupError(f"{arguments.as_recorded} does not replay from this checkout: {error}") from error


def _check_listed(arguments: argparse.Namespace, golden_set: str, split_digest: str) -> None:
    """Refuse the committed cards when `versions.json` does not list them with this split: a card, a type
    or the split was changed, and a report would name a set nothing else knows (v1-e09-t37)."""
    if arguments.fixtures != FIXTURES_DIR:
        return
    try:
        golden_set_files_of({"run": {"golden_set": golden_set, "split_digest": split_digest}})
    except GoldenSetError as error:
        raise SetupError(
            f"this run would name a golden set nothing else knows: {error}. A changed card, card type or "
            "split is a new version: freeze the last one and list the new one in golden_sets/versions.json"
        ) from error


def _resolve_as_recorded(arguments: argparse.Namespace) -> RecordedReplay | None:
    """Fill in `--route` and `--split` from the report named, refusing an option that contradicts it."""
    if arguments.write_replayed and arguments.as_recorded is None:
        raise SetupError(
            "--write-replayed needs --as-recorded REPORT: it writes this checkout's replay of a recorded "
            "report beside it"
        )
    if arguments.score_again_into is not None and arguments.as_recorded is None:
        raise SetupError("--score-again-into needs --as-recorded REPORT, the report it scores again")
    if arguments.as_recorded is None:
        arguments.route = arguments.route or DEFAULT_ROUTE
        arguments.split = arguments.split or splits.DEFAULT_SPLIT
        arguments.select_version = arguments.select_version or CARD_SELECT_VERSION
        arguments.markup_version = arguments.markup_version or CARD_MARKUP_VERSION
        return None
    report = arguments.as_recorded
    if arguments.model_mode == "record":
        raise SetupError(f"--as-recorded replays a committed report; it records nothing ({report})")
    recorded = recorded_replay(report)
    for option, given, wanted in (
        ("route", arguments.route, recorded.route_name),
        ("split", arguments.split, recorded.split),
    ):
        if given is not None and given != wanted:
            raise SetupError(f"{report} records the {wanted} {option}, not {given}: leave --{option} out")
    arguments.route, arguments.split = recorded.route_name, recorded.split
    if arguments.sample is not None and arguments.sample != recorded.sample:
        named = "no sample" if recorded.sample is None else f"sample {recorded.sample}"
        raise SetupError(f"{report} records {named}, not sample {arguments.sample}: leave --sample out")
    arguments.sample = recorded.sample
    if arguments.no_card_types and not recorded.no_card_types:
        raise SetupError(f"{report} was not cut with no card type: leave --no-card-types out")
    arguments.no_card_types = recorded.no_card_types
    if arguments.whole_sentences and not recorded.whole_sentences:
        raise SetupError(f"{report} was not grown to whole sentences: leave --whole-sentences out")
    arguments.whole_sentences = recorded.whole_sentences
    if arguments.repair_long_explanations and recorded.long_explanations is not None:
        raise SetupError(
            f"{report} was made with the rule for long explanations: leave --repair-long-explanations out"
        )
    arguments.repair_long_explanations = recorded.long_explanations is None
    arguments.cut_unsupported_needs = recorded.cuts_unsupported_needs
    try:
        versions = _versions_of(recorded.prompts)
    except KeyError as error:
        raise SetupError(f"{report} names no {error.args[0]} version") from error
    for prompt_id, option in VERSION_OPTIONS.items():
        given = getattr(arguments, option)
        wanted = versions.select if prompt_id == "card.select" else versions.markup
        if given is not None and given != wanted:
            raise SetupError(
                f"{report} records {prompt_id} {wanted}, not {given}: leave --{option.replace('_', '-')} out"
            )
    if arguments.extend_version not in (None, versions.extend):
        named = "no second look" if versions.extend is None else f"card.extend {versions.extend}"
        raise SetupError(f"{report} records {named}: leave --extend-version out")
    if arguments.trim_version not in (None, versions.trim):
        named = "no trim" if versions.trim is None else f"card.trim {versions.trim}"
        raise SetupError(f"{report} records {named}: leave --trim-version out")
    if arguments.mark_again_version not in (None, versions.mark_again):
        named = (
            "no second question"
            if versions.mark_again is None
            else f"{CARD_MARK_AGAIN_PROMPT_ID} {versions.mark_again}"
        )
        raise SetupError(f"{report} records {named}: leave --mark-again-version out")
    if arguments.select_again_version not in (None, versions.select_again):
        named = (
            "no question for one passage"
            if versions.select_again is None
            else f"{CARD_SELECT_AGAIN_PROMPT_ID} {versions.select_again}"
        )
        raise SetupError(f"{report} records {named}: leave --select-again-version out")
    if arguments.only_card and set(arguments.only_card) != set(recorded.only_cards):
        raise SetupError(f"{report} names the cards it cut itself: leave --only-card out")
    arguments.mark_again_version = versions.mark_again
    arguments.select_again_version = versions.select_again
    arguments.only_card = list(recorded.only_cards)
    arguments.select_version, arguments.markup_version = versions.select, versions.markup
    arguments.extend_version, arguments.trim_version = versions.extend, versions.trim
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    try:
        checkout = [_prompt(registry, p["prompt_id"], p["version"]) for p in recorded.prompts]
    except SetupError:
        checkout = None
    if recorded.prompts != checkout:
        named = ", ".join(f"{p['prompt_id']} {p['version']}" for p in recorded.prompts)
        raise SetupError(
            f"{report} was recorded with {named}; this checkout has not got those versions with those "
            "bodies, so its cassettes do not answer this checkout's calls"
        )
    reasons = _why_it_does_not_replay(recorded)
    if reasons:
        raise SetupError(
            f"{report} does not replay from this checkout: {'; '.join(reason for reason, _ in reasons)}. "
            f"{' '.join(meaning for _, meaning in reasons)} It is a record of what was recorded: replay it "
            "from a commit that repairs and cuts as its run did, or record it again"
        )
    if arguments.write_replayed and reproduces_from_this_checkout(recorded):
        raise SetupError(f"{report} reproduces from this checkout; it needs no replayed report")
    if arguments.score_again_into is not None:
        arguments.score_again_into = outside_checkout(arguments.score_again_into, "scored-again report")
        if not reproduces_from_this_checkout(recorded):
            raise SetupError(
                f"{report} is checked only as a record: --score-again-into is for one that reproduces"
            )
    return recorded


# --------------------------------------------------------------------------------------------
# The run's setup: prompts, route, router
# --------------------------------------------------------------------------------------------


def _prompt(registry: PromptRegistry, prompt_id: str, version: str) -> dict[str, str]:
    """One prompt's record in a report: its id, its exact version and its body's digest."""
    try:
        prompt = registry.get(prompt_id, version)
    except UnknownPromptError as error:
        raise SetupError(f"this checkout has no {prompt_id} {version}: {error}") from error
    return {
        "prompt_id": prompt.spec.prompt_id,
        "version": prompt.spec.version,
        "body_sha256": prompt.body_sha256,
    }


def _check_released(registry: PromptRegistry, prompt_id: str, version: str) -> None:
    """Refuse to record a draft: a draft may still change, and the PM reads the prompt before anything is
    recorded with it (v1-e09-t46)."""
    if not registry.get(prompt_id, version).spec.is_released:
        raise SetupError(
            f"{prompt_id} {version} is a draft: nothing is recorded with it before the PM has read it and "
            "it is released"
        )


def _prompt_ids(
    versions: PromptVersions, *, cuts_only: bool = False, coachs_cuts: bool = False
) -> tuple[str, ...]:
    """The prompts a run with `versions` may call, in the order a cut calls them."""
    select, markup, repair = PROMPT_IDS
    step = _step_of(versions.extend, versions.trim)
    if coachs_cuts and step is not None:
        return (step, repair)
    cuts = (select,) if step is None else (select, step)
    if cuts_only:
        return (*cuts, repair)
    if versions.select_again is not None:
        cuts = (*cuts, CARD_SELECT_AGAIN_PROMPT_ID)
    again = () if versions.mark_again is None else (CARD_MARK_AGAIN_PROMPT_ID,)
    return (*cuts, markup, *again, repair)


def _step_of(extend: str | None, trim: str | None) -> str | None:
    """The prompt asked about a cut between `card.select` and `card.markup`; None when neither is given.
    A cutter given both is refused where it is built."""
    if extend is not None:
        return CARD_EXTEND_PROMPT_ID
    return None if trim is None else CARD_TRIM_PROMPT_ID


def _prompts(
    registry: PromptRegistry, versions: PromptVersions, *, cuts_only: bool = False, coachs_cuts: bool = False
) -> list[dict[str, str]]:
    """The prompts a run with `versions` cuts with, each named by the exact version it asks for.

    Never the registry's latest: the runner asks `CardSelector` for these versions, so the report names
    what was cut (v1-e09-t09; until then it named the highest released version while cutting 1.0.0).
    """
    asked = {
        "card.select": versions.select,
        CARD_EXTEND_PROMPT_ID: versions.extend,
        CARD_TRIM_PROMPT_ID: versions.trim,
        "card.markup": versions.markup,
        CARD_MARK_AGAIN_PROMPT_ID: versions.mark_again,
        CARD_SELECT_AGAIN_PROMPT_ID: versions.select_again,
        REPAIR_PROMPT_ID: versions.repair,
    }
    return [
        _prompt(registry, prompt_id, str(asked[prompt_id]))
        for prompt_id in _prompt_ids(versions, cuts_only=cuts_only, coachs_cuts=coachs_cuts)
    ]


def _policy(routing_file: Path, route_name: str) -> RoutingPolicy:
    policy = RoutingPolicy.load(routing_file)
    if route_name != DEFAULT_ROUTE:
        policy = policy.standing_in(ROUTES[route_name], for_class=TaskClass.COMPLEX_REASONING)
    return policy


def _recorded_route(route: Mapping[str, Any]) -> dict[str, Any]:
    """A route as a report records it: ROUTE_FIELDS, and CALL_FIELDS when the report has them."""
    return {
        **{name: route[name] for name in ROUTE_FIELDS},
        **{name: route[name] for name in CALL_FIELDS if name in route},
    }


def _prompt_routes(
    policy: RoutingPolicy, prompt_ids: Sequence[str] = PROMPT_IDS
) -> dict[str, dict[str, Any]]:
    """The card prompts the routing file gives a route of their own, each route as a report records it."""
    return {
        prompt_id: _route(policy.prompt_routes[prompt_id])
        for prompt_id in prompt_ids
        if prompt_id in policy.prompt_routes
    }


def held_to(
    prompt_id: str,
    repaired: str | None,
    route: Mapping[str, Any],
    prompt_routes: Mapping[str, Mapping[str, Any]],
) -> Mapping[str, Any]:
    """The route a card call's answer must come from, as the router sends it (v1-e09-t16).

    A `model.repair` call whose failed prompt (`repaired`) has a route of its own goes on that route, so
    card.select's repair is held to card.select's model. A second question and its repair go on the route of
    the prompt it asks again, in the same way (v1-e09-t58 and t73). Otherwise a prompt with a route of its
    own is held to it (v1-e09-t12), and every other call to the run's route.
    """
    own = _own_route(prompt_id, repaired, prompt_routes)
    return route if own is None else prompt_routes[own]


EFFORT_UNNAMED: Final = "medium"
"""The effort a report's name leaves unsaid: every committed report on a route with an effort was
recorded at it (v1-e09-t12), so their names stand."""


def _named(route: Mapping[str, Any]) -> str:
    """A route's model as a report's name gives it: `<model>@<effort>` at an effort other than medium,
    so a recording at each level keeps its own name (v1-e09-t16)."""
    effort = route.get("effort")
    return str(route["model_id"]) + ("" if effort in (None, EFFORT_UNNAMED) else f"@{effort}")


def stem_model(
    route: Mapping[str, Any],
    prompt_routes: Mapping[str, Mapping[str, Any]],
    prompt_ids: Sequence[str] = PROMPT_IDS,
) -> str:
    """The model a report's stem names: the route's, or with prompt routes every model a call of the run is
    sent to, the select prompt's first, joined by `+`, so a hybrid's report never takes a one-model report's
    name. A model at an effort other than medium is named with it.

    A `model.repair` call is named by the route it is sent on, :func:`held_to`'s: the route of the call it
    repairs when that prompt has one (v1-e09-t16). So a run with card.select and card.markup on one model
    is named by that model alone, though the class route is another's (v1-e09-t13).
    """
    if not prompt_routes:
        return _named(route)
    card_prompts = [p for p in prompt_ids if p != REPAIR_PROMPT_ID]
    sent_to = [held_to(p, None, route, prompt_routes) for p in card_prompts] + [
        held_to(REPAIR_PROMPT_ID, p, route, prompt_routes) for p in card_prompts
    ]
    return "+".join(dict.fromkeys(_named(r) for r in sent_to))


def _route(route: ModelRoute) -> dict[str, Any]:
    return {
        "model_id": route.model_id,
        "inference_profile": route.inference_profile,
        "region": route.region,
        "max_tokens": route.max_tokens,
        "temperature": route.temperature,
        "provider": route.provider.value,
        "effort": None if route.effort is None else route.effort.value,
    }


def _recording_router(
    arguments: argparse.Namespace, registry: PromptRegistry, cassettes: Path
) -> ModelRouter:
    """The settings' router behind the usage log and the budget, `--max-cost` the run's cap.

    One router per provider the routing file names (v1-e05-t23): Bedrock's, and the Claude
    adapter's for a route on `anthropic_api` or `claude_platform_aws`, such as the candidate routes
    in config/candidate_routing.claude-5-5.yaml.
    """
    from debate_core.application.settings import load_settings
    from debate_core.integrations.claude_platform import real_routers
    from debate_core.integrations.models.factory import build_model_router

    settings = load_settings(
        environment=arguments.environment,
        overrides={
            "models": {
                "routing_file": arguments.routing_file.resolve(),
                "budget_usd_per_run": arguments.max_cost,
            }
        },
    )
    stand_ins = (
        {TaskClass.COMPLEX_REASONING: ROUTES[arguments.route]} if arguments.route != DEFAULT_ROUTE else None
    )
    return build_model_router(
        settings,
        mode=ModelMode.RECORD,
        real_router=real_routers(registry, settings),
        cassette_dir=cassettes,
        stand_ins=stand_ins,
    )


def _commit() -> str:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return completed.stdout.strip()


# --------------------------------------------------------------------------------------------
# The local detail: never committed
# --------------------------------------------------------------------------------------------


def _detail_row(run: CardRun, scores: Mapping[str, Any]) -> dict[str, Any]:
    answer = run.answer
    return {
        "case_ids": list(run.group.case_ids),
        "split": run.result.split,
        "scores": dict(scores),
        "refused": list(run.result.refused),
        "unsupported": list(run.result.unsupported),
        "verifier_codes": list(run.verifier_codes),
        "snap_moved_boundaries": run.snap_moved_boundaries,
        "passages_answered": run.passages_answered,
        "characters_joined": run.characters_joined,
        "underline_share": None if run.underline_share is None else asdict(run.underline_share),
        "model": {
            "passages": [list(part) for part in answer.passages],
            "underline": [list(span) for span in answer.underline],
            "highlight": [list(span) for span in answer.highlight],
            "tag": answer.tag,
            "argument_role": answer.argument_role,
            "need_alignment": answer.need_alignment,
            "select_rationale": answer.select_rationale,
            "markup_rationale": answer.markup_rationale,
        },
    }


def _cite_text(case: GoldenCase) -> CiteText:
    full = str(case.cite.get("full_cite") or case.case_id)
    short = str(case.cite.get("short_cite") or full.split("[", 1)[0].strip() or case.case_id)
    return CiteText(short_cite=short, full_cite=full if full.startswith(short) else f"{short} {full}")


def _render(run: CardRun, card: Card) -> bytes:
    manifest = CardManifest(
        manifest_version=MANIFEST_VERSION,
        generated_at=card.updated_at,
        cards=(card,),
        snapshots=(SnapshotReference.of(run.snapshot),),
    )
    profile = load_format_profile(card.format_profile, FORMAT_PROFILES_DIR)
    reasons = tuple(dict.fromkeys(run.verifier_codes))
    return render_cards_docx(manifest, [CardToRender(card, _cite_text(run.group.first), reasons)], profile)


def _lowest(runs: Sequence[CardRun], scores: Sequence[Mapping[str, Any]]) -> list[CardRun]:
    ranked = sorted(
        zip(runs, scores, strict=True),
        key=lambda pair: (pair[1]["selection_f1"] or 0.0, pair[0].group.first.case_id),
    )
    return [run for run, _ in ranked[:LOWEST]]


def _write_detail(folder: Path, runs: Sequence[CardRun], report: Mapping[str, Any]) -> list[str]:
    """`detail.json` and the lowest-scoring cards as DOCX; the cards that could not be rendered."""
    folder.mkdir(parents=True, exist_ok=True)
    scores = [row["scores"] for row in report["cards"]]
    detail = {
        "format": "card-span-eval-detail/1",
        "report": f"{folder.name}.json",
        "cards": [_detail_row(run, score) for run, score in zip(runs, scores, strict=True)],
    }
    (folder / DETAIL_NAME).write_text(
        json.dumps(detail, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    lowest = folder / LOWEST_FOLDER
    if lowest.exists():
        shutil.rmtree(lowest)
    lowest.mkdir()
    not_rendered = []
    for rank, run in enumerate(_lowest(runs, scores), start=1):
        case = run.group.first
        stem = f"{rank}-{case.case_id}"
        try:
            if run.card is None:
                raise RenderRefused("no card was made")
            (lowest / f"{stem}.model.docx").write_bytes(_render(run, run.card))
        except RenderRefused:
            not_rendered.append(case.case_id)
        expected = case.folder / EXPECTED_DOCX_NAME
        if expected.is_file():
            shutil.copyfile(expected, lowest / f"{stem}.expected.docx")
    return not_rendered


# --------------------------------------------------------------------------------------------
# The run
# --------------------------------------------------------------------------------------------


def _effort_differs(answered: str | None, wanted: Mapping[str, Any]) -> bool:
    """Whether an answer given at `answered` is another effort's than its route's (v1-e09-t16).

    Only an answer that names an effort is compared, and only with a route that records one: a refused
    answer names no route, Bedrock's routes and the test fakes set none, and a report written before
    v1-e09-t12 records no effort."""
    return answered is not None and "effort" in wanted and answered != wanted["effort"]


def _own_route(
    prompt_id: str, repaired: str | None, prompt_routes: Mapping[str, Mapping[str, Any]]
) -> str | None:
    """The prompt whose own route holds a call, as :func:`held_to` chooses it; None for the run's route."""
    owner = ASKS_AGAIN.get(repaired or prompt_id, repaired)
    if owner is not None and owner in prompt_routes:
        return owner
    return prompt_id if prompt_id in prompt_routes else None


def _check_answered_by(
    calls: Sequence[Any], route: Mapping[str, Any], prompt_routes: Mapping[str, Mapping[str, Any]]
) -> None:
    """Every call answered by the model, and at the effort, its route names (v1-e09-t12, v1-e09-t16).

    A call's route is the one :func:`held_to` gives it: a repair goes with the call it repairs.
    """
    strangers: dict[str, set[str]] = {}
    others: set[str] = set()
    efforts: dict[str, tuple[set[str], Any]] = {}
    for call in calls:
        wanted = held_to(call.prompt_id, call.repaired, route, prompt_routes)
        own = _own_route(call.prompt_id, call.repaired, prompt_routes)
        if call.model_id and call.model_id != wanted["model_id"]:
            if own is None:
                others.add(call.model_id)
            else:
                strangers.setdefault(own, set()).add(call.model_id)
        elif _effort_differs(call.effort, wanted):
            efforts.setdefault(own or call.prompt_id, (set(), wanted["effort"]))[0].add(str(call.effort))
    for prompt_id, models in sorted(strangers.items()):
        raise SetupError(
            f"{prompt_id} was answered by {', '.join(sorted(models))}, not by its route's model "
            f"{prompt_routes[prompt_id]['model_id']}: these cassettes are another candidate's recording. To "
            "replay a committed report recorded on them, name it with --as-recorded"
        )
    if others:
        raise SetupError(
            f"the cassettes were answered by {', '.join(sorted(others))}, not by the route's model "
            f"{route['model_id']}: they are another route's recording. To replay a committed report recorded "
            "on them, name it with --as-recorded"
        )
    for prompt_id, (given, wanted_effort) in sorted(efforts.items()):
        raise SetupError(
            f"{prompt_id} was answered at effort {', '.join(sorted(given))}, not at its route's effort "
            f"{wanted_effort}: these cassettes are another effort's recording. Replay them with the routing "
            "file they were recorded with"
        )


def _check_claude_routes_name_their_effort(
    arguments: argparse.Namespace, route: Mapping[str, Any], prompt_routes: Mapping[str, Mapping[str, Any]]
) -> None:
    """Refuse to record on a Claude API route that leaves its effort to the model (v1-e09-t36).

    The adapter sends no effort when the route names none, and the default is the model's own: high on
    Sonnet 5.5, medium on Sonnet 5.6. The report and the cassettes would then say no effort at all.
    Bedrock's routes name none, since that adapter sends none.
    """
    for name, fields in {arguments.route: route, **prompt_routes}.items():
        if fields["provider"] in CLAUDE_PROVIDERS and fields["effort"] is None:
            raise SetupError(
                f"{name} is recorded on {fields['model_id']} with no effort named, which leaves it to the "
                f"model's default: name an effort in {arguments.routing_file}"
            )


def _check_folder_free_of_other_models(
    cassettes: Path, route: Mapping[str, Any], prompt_routes: Mapping[str, Mapping[str, Any]] | None = None
) -> None:
    """Refuse to record into a route's folder that another model's answers fill (v1-e09-t08).

    A cassette's key names the prompt, its version, its variables and its schema, never the model. So
    once a route moves to another model, recording the same prompt versions there would overwrite the
    answers a committed baseline replays from: Haiku 4.5's in `complex_reasoning/` since 2026-12-03.

    A refused answer (v1-e05-t10) names its model at the top of the response, not in a route: a
    round's folder keeps the answers the guard refused before a repair, so they are read too
    (v1-e09-t09). One that names no model may be another model's, so it stops the recording.

    A prompt with a route of its own (v1-e09-t12) is held to that route's model; every other prompt to
    the route's; a repair to the route of the call it repairs (v1-e09-t16). The key names no effort
    either, so an answer that names one is held to its route's effort too (v1-e09-t16): recording at
    high into a root of medium answers would overwrite them.
    """
    routes = dict(prompt_routes or {})
    others: set[str] = set()
    for path in sorted(cassettes.rglob("*.json")) if cassettes.is_dir() else ():
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
            response = document["response"]
            refused = "problems" in response
            answered = response["model_id"] if refused else response["route"]["model_id"]
            effort = None if refused else response["route"].get("effort")
            prompt = ModelPrompt.model_validate(document["request"]["prompt"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise SetupError(f"{path} is not a cassette this harness can read: {error!r}") from error
        if answered is None:
            raise SetupError(
                f"{path} is a refused answer that names no model, so it may be another model's; "
                "record into another --cassettes root"
            )
        repaired = repaired_prompt_id(prompt)
        wanted = held_to(prompt.prompt_id, repaired, route, routes)
        own = _own_route(prompt.prompt_id, repaired, routes)
        if answered != wanted["model_id"]:
            if own is None:
                others.add(str(answered))
                continue
            raise SetupError(
                f"{cassettes} holds {own} answers from {answered}; recording {wanted['model_id']} "
                "there would overwrite them, since a cassette's key does not name the model. Record into "
                "another --cassettes root"
            )
        if _effort_differs(effort, wanted):
            raise SetupError(
                f"{cassettes} holds {own or prompt.prompt_id} answers from {answered} at effort {effort}; "
                f"recording {wanted['model_id']} at effort {wanted['effort']} there would overwrite them, "
                "since a cassette's key names no effort. Record into another --cassettes root"
            )
    if others:
        raise SetupError(
            f"{cassettes} holds answers from {', '.join(sorted(others))}; recording {route['model_id']} "
            "there would overwrite them, since a cassette's key does not name the model. Record into another "
            "--cassettes root"
        )


def _reusable(
    folder: Path, route_name: str, route: Mapping[str, Any], prompt_routes: Mapping[str, Mapping[str, Any]]
) -> Path:
    """The route's folder of a `--reuse` root, whose every answer is this run's own models' and efforts'
    (v1-e09-t18): the key names neither, so another model's answer would be reused as this one's."""
    source = outside_checkout(folder, "reused cassette") / route_name
    if not source.is_dir():
        raise SetupError(f"--reuse {folder} holds no cassettes for the {route_name} route")
    try:
        _check_folder_free_of_other_models(source, route, prompt_routes)
    except SetupError as other:
        raise SetupError(f"--reuse {folder} is not a recording on this run's routes: {other}") from other
    return source


def _run(arguments: argparse.Namespace, card_seam: CardSeam | None) -> int:
    as_recorded = _resolve_as_recorded(arguments)
    if arguments.sample is not None and arguments.sample < 1:
        raise SetupError(f"--sample numbers a recording from 1, not {arguments.sample}")
    recording = arguments.model_mode == "record"
    if recording and arguments.max_cost is None:
        raise SetupError("a recording needs --max-cost, the cap on the whole run, in USD")
    if recording and arguments.repair_long_explanations:
        raise SetupError("--repair-long-explanations is for a replay: a recording keeps such answers")
    if recording and arguments.cut_unsupported_needs:
        raise SetupError("--cut-unsupported-needs is for a replay: a recording makes no card of such answers")
    long_rule = None if arguments.repair_long_explanations else LONG_EXPLANATION_REVISION
    if arguments.reuse and not recording:
        raise SetupError("--reuse is for a recording: a replay reads --cassettes alone")
    if arguments.extend_version is not None and arguments.trim_version is not None:
        raise SetupError("a cut is given --extend-version or --trim-version, not both")
    if arguments.trim_version is not None and arguments.select_version != SECOND_STEP_SELECT_VERSION:
        raise SetupError(
            f"--trim-version is for the cuts of card.select {SECOND_STEP_SELECT_VERSION}, not "
            f"{arguments.select_version}"
        )
    labelled = arguments.extend_version is not None and labels_what_it_passes(arguments.extend_version)
    if labelled and arguments.select_version != SECOND_STEP_SELECT_VERSION:
        raise SetupError(
            f"--extend-version {arguments.extend_version} is for the cuts of card.select "
            f"{SECOND_STEP_SELECT_VERSION}, not {arguments.select_version}"
        )
    if arguments.from_coachs_cuts and not (labelled and arguments.cuts_only):
        raise SetupError(
            "--from-coachs-cuts needs --cuts-only and an --extend-version from "
            f"{EXTEND_LABELS_FROM_VERSION} on"
        )
    if arguments.from_coachs_cuts and arguments.split != splits.DEV:
        raise SetupError(f"--from-coachs-cuts reads dev cards alone, not the {arguments.split} split")
    step = _step_of(arguments.extend_version, arguments.trim_version)
    if arguments.only_card and step is not None:
        raise SetupError("--only-card is for a run without --extend-version or --trim-version")
    if arguments.leave_out_card and (step is not None or not arguments.cuts_only):
        raise SetupError("--leave-out-card is for --cuts-only without --extend-version or --trim-version")
    if arguments.leave_out_card and arguments.only_card:
        raise SetupError("a run is given --only-card or --leave-out-card, not both")
    if arguments.mark_again_version is not None and arguments.cuts_only:
        raise SetupError("--mark-again-version asks about the markup, and --cuts-only makes none")
    if arguments.select_again_version is not None and (step is not None or arguments.cuts_only):
        raise SetupError(
            "--select-again-version is for a run without --cuts-only, --extend-version or --trim-version"
        )
    if recording and step is not None and not arguments.reuse:
        option = "--trim-version" if step == CARD_TRIM_PROMPT_ID else "--extend-version"
        raise SetupError(f"a recording with {option} needs --reuse, the recording whose cuts it starts from")
    snapshot_folder = outside_checkout(arguments.snapshots, "snapshot")
    cassette_root = outside_checkout(arguments.cassettes, "cassette")
    detail_root = outside_checkout(arguments.detail, "detail")
    cassettes = cassette_root / arguments.route

    files = _golden_files(arguments)
    if files is not None:
        arguments.split_file, arguments.card_types = files.split, files.card_types
    cases = read_corpus(arguments.fixtures) if files is None else files.cases()
    assignments = splits.read_split(arguments.split_file)
    splits.check_covers(assignments, [case.case_id for case in cases])
    groups = select_groups(group_cases(cases), assignments, arguments.split)
    if arguments.only_card:
        groups = [group for group in groups if not set(group.case_ids).isdisjoint(arguments.only_card)]
        if len(groups) != len(set(arguments.only_card)):
            raise SetupError(f"--only-card names a card the {arguments.split} split does not hold")
    if arguments.leave_out_card:
        kept = [group for group in groups if set(group.case_ids).isdisjoint(arguments.leave_out_card)]
        if len(groups) - len(kept) != len(set(arguments.leave_out_card)):
            raise SetupError(f"--leave-out-card names a card the {arguments.split} split does not hold")
        groups = kept
    if not groups:
        raise SetupError(f"the {arguments.split} split holds no case")
    golden_set = golden_set_digest(cases, read_card_types(arguments.card_types))
    split_digest = splits.split_digest(arguments.split_file)
    _check_listed(arguments, golden_set, split_digest)

    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    if as_recorded is not None:
        versions = _versions_of(as_recorded.prompts)
        prompts = list(as_recorded.prompts)
    else:
        versions = PromptVersions(
            select=arguments.select_version,
            markup=arguments.markup_version,
            extend=arguments.extend_version,
            trim=arguments.trim_version,
            mark_again=arguments.mark_again_version,
            select_again=arguments.select_again_version,
        )
        prompts = _prompts(
            registry, versions, cuts_only=arguments.cuts_only, coachs_cuts=arguments.from_coachs_cuts
        )
    prompt_ids = _prompt_ids(versions, cuts_only=arguments.cuts_only, coachs_cuts=arguments.from_coachs_cuts)
    if as_recorded is not None:
        route = dict(as_recorded.route)
        prompt_routes = {prompt_id: dict(fields) for prompt_id, fields in as_recorded.prompt_routes.items()}
    else:
        policy = _policy(arguments.routing_file, arguments.route)
        route = _route(policy.route_for(TaskClass.COMPLEX_REASONING))
        prompt_routes = _prompt_routes(policy, prompt_ids)
    reads_type = takes_card_type(versions.select)
    if arguments.no_card_types and not reads_type:
        raise SetupError(f"card.select {versions.select} reads no card type: leave --no-card-types out")
    if arguments.whole_sentences and markup_sentence_rule(versions.markup) is None:
        raise SetupError(f"card.markup {versions.markup} names no sentence: leave --whole-sentences out")
    card_types = (
        _card_types(arguments.card_types, cases, groups)
        if reads_type and not arguments.no_card_types
        else None
    )
    pricing = ModelPricing.load(arguments.routing_file.parent / PRICING_FILE_NAME)
    revision = markup_snap_and_merge_revision(versions.markup)
    record_only = as_recorded is not None and not reproduces_from_this_checkout(as_recorded)
    replay_of = (
        (as_recorded.replay_of or arguments.as_recorded.name)
        if as_recorded is not None and (record_only or as_recorded.replay_of is not None)
        else None
    )
    reusing: ReusingRouter | None = None
    if recording:
        _check_released(registry, "card.select", versions.select)
        if versions.extend is not None:
            _check_released(registry, CARD_EXTEND_PROMPT_ID, versions.extend)
        if versions.trim is not None:
            _check_released(registry, CARD_TRIM_PROMPT_ID, versions.trim)
        if versions.mark_again is not None:
            _check_released(registry, CARD_MARK_AGAIN_PROMPT_ID, versions.mark_again)
        if versions.select_again is not None:
            _check_released(registry, CARD_SELECT_AGAIN_PROMPT_ID, versions.select_again)
        _check_claude_routes_name_their_effort(arguments, route, prompt_routes)
        _check_folder_free_of_other_models(cassettes, route, prompt_routes)
        reused_from = [_reusable(folder, arguments.route, route, prompt_routes) for folder in arguments.reuse]
        router = _recording_router(arguments, registry, cassettes)
        if reused_from:
            router = reusing = ReusingRouter(
                router, reused_from, cassettes, may_ask=_step_paid_for(arguments)
            )
    else:
        if not cassettes.is_dir():
            raise SetupError(
                f"no cassettes for the {arguments.route} route under {cassette_root}: record them first"
            )
        router = RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=cassettes)

    if arguments.cuts_only:
        select_alone = _step_of(versions.extend, versions.trim) is None
        run_cuts = (
            run_select_cuts
            if select_alone
            else partial(run_second_looks, from_the_coachs_cuts=arguments.from_coachs_cuts)
        )
        rows, calls = asyncio.run(
            run_cuts(
                groups,
                assignments,
                router=router,
                registry=registry,
                snapshot_folder=snapshot_folder,
                pricing=pricing,
                versions=versions,
                card_types=card_types,
                shortens_explanations=long_rule is not None,
            )
        )
        shortened = sum(row.get("explanations_shortened", 0) for row in rows)
        _check_answered_by(calls, route, prompt_routes)
        report = (select_cuts_report if select_alone else cuts_report)(
            rows,
            {
                "mode": arguments.model_mode,
                "split": arguments.split,
                "split_digest": split_digest,
                "route_name": arguments.route,
                "date": datetime.now(UTC).date().isoformat(),
                "commit": _commit(),
                **({} if arguments.sample is None else {"sample": arguments.sample}),
                "repair_schemas": _repair_schemas(calls),
                RUN_KEY: golden_set,
                **({"card_types": NO_CARD_TYPES} if arguments.no_card_types else {}),
                **({"only_cards": sorted(arguments.only_card)} if arguments.only_card else {}),
                **({"left_out": sorted(arguments.leave_out_card)} if arguments.leave_out_card else {}),
                **({"first_cuts": THE_COACHS} if arguments.from_coachs_cuts else {}),
                **long_explanations(long_rule, shortened),
            },
            prompts=prompts,
            route=route,
            prompt_routes=prompt_routes,
            answered_by=sorted({call.model_id for call in calls if call.model_id}),
        )
        model = stem_model(route, prompt_routes, prompt_ids)
        suffix = COACHS_CUTS_SUFFIX if arguments.from_coachs_cuts else CUTS_SUFFIX
        stem = _stem(arguments, prompts, model, golden_set, shortened) + suffix
        return _write_cuts(arguments, detail_root / stem / RECORD_REPORT_NAME, stem, report, reusing)

    runs, calls = asyncio.run(
        run_groups(
            groups,
            assignments,
            router=router,
            registry=registry,
            snapshot_folder=snapshot_folder,
            pricing=pricing,
            card_seam=card_seam,
            versions=versions,
            card_types=card_types,
            whole_sentences=arguments.whole_sentences,
            shortens_explanations=long_rule is not None,
            cuts_unsupported_needs=arguments.cut_unsupported_needs,
        )
    )
    answered_by = sorted({call.model_id for call in calls if call.model_id})
    _check_answered_by(calls, route, prompt_routes)
    repair_schemas = _repair_schemas(calls)

    info = RunInfo(
        mode=arguments.model_mode,
        split=arguments.split,
        split_digest=split_digest,
        route_name=arguments.route,
        route=route,
        prompts=prompts,
        answered_by=answered_by,
        date=datetime.now(UTC).date().isoformat(),
        commit=_commit(),
        markup_snap_and_merge=revision,
        replay_of=replay_of,
        prompt_routes=prompt_routes,
        sample=arguments.sample,
        repair_schemas=repair_schemas,
        cards_cut_partway_through_a_paragraph=sum(run.cut_partway for run in runs),
        cards_cut_as_several_passages=sum(run.several_passages for run in runs),
        golden_set=golden_set,
        markup_sentence_rule=markup_sentence_rule(versions.markup),
        card_types=NO_CARD_TYPES if arguments.no_card_types else None,
        whole_sentences=arguments.whole_sentences,
        long_explanations=long_rule,
        checks_every_word=versions.mark_again is not None,
        far_passages=None if versions.select_again is None else FAR_PASSAGES_REVISION,
        only_cards=arguments.only_card,
    )
    shortened = sum(run.result.explanations_shortened for run in runs)
    report = build_report([run.result for run in runs], info)
    stem = _stem(arguments, prompts, stem_model(route, prompt_routes, prompt_ids), golden_set, shortened)
    detail = detail_root / stem
    recorded = detail / RECORD_REPORT_NAME

    if not recording and recorded.is_file():
        recording_report = json.loads(recorded.read_text(encoding="utf-8"))
        recording_revision = (recording_report.get("run") or {}).get("markup_snap_and_merge")
        cut_with = _snap_and_merge(recording_revision)
        if recording_revision != revision:
            if as_recorded is None:
                print(
                    f"{stem}: the recording in {recorded} was cut with {cut_with}; "
                    f"{_checkout_cut(versions.markup)}, so this replay cannot reproduce it. Its report is "
                    "a record: replay that with --as-recorded REPORT --write-replayed; no report written"
                )
                return 2
            print(f"{stem}: the recording in {recorded} was cut with {cut_with}: not compared")
        elif not reproduces(recording_report, report):
            print(f"{stem}: this replay does not reproduce the recording in {recorded}; no report written")
            return 2
        else:
            print(f"{stem}: this replay reproduces the recording")
    replayed = None
    if as_recorded is not None and record_only:
        record = arguments.as_recorded
        replayed = record.parent / f"{replayed_stem(record.stem)}.json"
        print(
            f"{stem}: {record} is checked only as a record: it was cut with "
            f"{_snap_and_merge(as_recorded.markup_snap_and_merge)}; {_checkout_cut(versions.markup)}. "
            "Every call it made was answered and scored; its figures are not compared"
        )
        if arguments.write_replayed:
            pass
        elif replayed.is_file():
            if not reproduces(json.loads(replayed.read_text(encoding="utf-8")), report):
                print(
                    f"{stem}: this replay does not reproduce its replayed report {replayed}; nothing written"
                )
                return 2
            print(f"{stem}: this replay reproduces its replayed report {replayed}")
        else:
            print(f"{stem}: no replayed report beside it ({replayed.name}); write one with --write-replayed")
    elif as_recorded is not None:
        committed = json.loads(arguments.as_recorded.read_text(encoding="utf-8"))
        if not reproduces(committed, report):
            print(f"{stem}: this replay does not reproduce {arguments.as_recorded}; nothing written")
            return 2
        print(f"{stem}: this replay reproduces {arguments.as_recorded}")
    elif not recording:
        existing = arguments.reports / f"{stem}.json"
        standing = json.loads(existing.read_text(encoding="utf-8")) if existing.is_file() else report
        if golden_set_of(standing) != golden_set:
            print(
                f"{stem}: {existing} was scored on {golden_set_name(golden_set_of(standing))} of the golden "
                f"set, and this run on {golden_set_name(golden_set)}: no report written"
            )
            return 2
        existing_revision = (standing.get("run") or {}).get("markup_snap_and_merge")
        if existing_revision != revision:
            print(
                f"{stem}: {existing} is a record cut with {_snap_and_merge(existing_revision)}, and "
                f"{_checkout_cut(versions.markup)}: replay it with --as-recorded {existing} "
                "--write-replayed; no report written"
            )
            return 2
        if _made_under_another_rule(stem, existing, long_rule):
            return 2
        if cuts_unsupported_needs(standing) and not arguments.cut_unsupported_needs:
            print(
                f"{stem}: {existing} cut a card from an answer that does not support its need, and this run "
                "makes none: replay it with --as-recorded; no report written"
            )
            return 2
        if not scores_selection_before_markup(standing):
            print(
                f"{stem}: {existing} was made before a refused card's selection was scored by itself: "
                "replay it with --as-recorded; no report written"
            )
            return 2

    if as_recorded is None:
        beside = arguments.reports / f"{stem}.json"
    else:
        beside = arguments.as_recorded if replayed is None else replayed
    saved = () if recording else (beside, recorded)
    report, repriced = _with_the_dollars_recorded(stem, report, saved)
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if recording:
        detail.mkdir(parents=True, exist_ok=True)
        recorded.write_text(text, encoding="utf-8")
    elif as_recorded is None:
        arguments.reports.mkdir(parents=True, exist_ok=True)
        (arguments.reports / f"{stem}.json").write_text(text, encoding="utf-8")
        (arguments.reports / f"{stem}.md").write_text(render_markdown(report), encoding="utf-8")
    elif replayed is not None and arguments.write_replayed:
        replayed.write_text(text, encoding="utf-8")
        replayed.with_suffix(".md").write_text(render_markdown(report), encoding="utf-8")
        print(f"{stem}: wrote the replayed report {replayed}")
    elif arguments.score_again_into is not None:
        arguments.score_again_into.mkdir(parents=True, exist_ok=True)
        (arguments.score_again_into / arguments.as_recorded.name).write_text(text, encoding="utf-8")
        print(f"{stem}: scored again into {arguments.score_again_into / arguments.as_recorded.name}")
    not_rendered = _write_detail(detail_root / replayed_stem(stem) if replay_of else detail, runs, report)

    totals = report["totals"]
    print(
        f"{stem}: {totals['cards']} cards ({totals['cases']} cases), {totals['calls']} calls, "
        f"{totals['repairs']} repairs, unsupported_text_rate {report['unsupported_text_rate']:.3f}"
    )
    print(_figures_line(stem, report, arguments.split))
    if repriced is not None:
        print(repriced)
    _say_how_many_were_shortened(stem, shortened)
    for run in runs:
        _say_what_became_of(stem, run)
    if reusing is not None:
        print(f"{stem}: {reusing.summary()}; the cost above counts both")
    for prompt_id, digest in repair_schemas.items():
        print(f"{stem}: its repairs carried {prompt_id}'s answer schema {digest}")
    if not_rendered:
        print(f"not rendered for the coach: {', '.join(not_rendered)}")
    return exit_status(report)


def _step_paid_for(arguments: argparse.Namespace) -> frozenset[str] | None:
    """What a recording that reuses answers may ask the model: with a second look or a trim that step or
    `card.markup` (v1-e09-t46 and t56), and with a second question that question (v1-e09-t58), with the
    `card.markup` of a cut it changed when it asks for one passage (v1-e09-t73); None, for any other, is
    all."""
    step = _step_of(arguments.extend_version, arguments.trim_version)
    again = frozenset() if arguments.mark_again_version is None else frozenset({CARD_MARK_AGAIN_PROMPT_ID})
    if arguments.select_again_version is not None:
        again |= {CARD_SELECT_AGAIN_PROMPT_ID, "card.markup"}
    if step is None:
        return again or None
    return frozenset({step if arguments.cuts_only else "card.markup"}) | again


def _stem(
    arguments: argparse.Namespace,
    prompts: Sequence[Mapping[str, str]],
    model: str,
    golden_set: str,
    shortened: int,
) -> str:
    """The run's report's name, without `.json`."""
    stem = report_stem(prompts, model, arguments.split, golden_set_version(golden_set))
    if arguments.no_card_types:
        stem = f"{stem}{NO_CARD_TYPES_SUFFIX}"
    if arguments.whole_sentences:
        stem = f"{stem}{WHOLE_SENTENCES_SUFFIX}"
    if shortened:
        stem = f"{stem}{LONG_EXPLANATIONS_SUFFIX}"
    if arguments.sample is not None:
        stem = f"{stem}{SAMPLE_SUFFIX}{arguments.sample}"
    stem += "".join(f"__without-{card}" for card in sorted(arguments.leave_out_card))
    return stem + "".join(f"__{card}" for card in sorted(arguments.only_card))


def _made_under_another_rule(stem: str, existing: Path, rule: str | None) -> bool:
    """Whether a report standing at `existing` was made with another rule for long explanations than this
    run, or with none: it is left as it is, and the run says so (v1-e09-t62)."""
    if not existing.is_file():
        return False
    standing = long_explanation_rule(json.loads(existing.read_text(encoding="utf-8")))
    if standing == rule:
        return False

    def named(revision: str | None) -> str:
        return "repairing long explanations" if revision is None else f"rule revision {revision}"

    print(
        f"{stem}: {existing} was made with {named(standing)}, and this run with {named(rule)}: "
        "no report written"
    )
    return True


def _say_how_many_were_shortened(stem: str, shortened: int) -> None:
    if shortened:
        print(
            f"{stem}: {shortened} answer{'' if shortened == 1 else 's'} kept with the explanation shortened "
            f"(rule revision {LONG_EXPLANATION_REVISION})"
        )


def _say_what_became_of(stem: str, run: CardRun) -> None:
    """A line for a card asked about again, or left without whole sentences (v1-e09-t58): ids alone."""
    card = "/".join(run.group.case_ids)
    if run.result.second_answer is not None:
        print(
            f"{stem}: {card} was asked about again, every word being underlined: {run.result.second_answer}"
        )
    if run.result.second_selection is not None:
        print(f"{stem}: {card} was asked for one passage: {run.result.second_selection}")
    if run.result.whole_sentences_left_off:
        print(f"{stem}: whole sentences were left off {card}, which they would have filled")


def _with_the_dollars_recorded(
    stem: str, report: Mapping[str, Any], saved: Sequence[Path]
) -> tuple[Mapping[str, Any], str | None]:
    """`report` with the dollars of the first of `saved` it reproduces, and a line when they are not today's.

    A report's dollars are what its calls cost at the prices of its day, so a replay after a price change
    never writes its own over them (v1-e05-t26). A replay that reproduces none of `saved` keeps today's.
    """
    for path in saved:
        if not path.is_file():
            continue
        recorded = json.loads(path.read_text(encoding="utf-8"))
        if not reproduces(recorded, report):
            continue
        then, now = recorded["totals"]["cost_usd"], report["totals"]["cost_usd"]
        line = (
            f"{stem}: the recorded {_dollars(then)} is kept; "
            f"the same tokens cost {_dollars(now)} at today's prices"
        )
        return with_the_dollars_of(recorded, report), None if then == now else line
    return report, None


def _dollars(amount: float | None) -> str:
    return "unknown" if amount is None else f"${amount:.4f}"


def _write_cuts(
    arguments: argparse.Namespace,
    recorded: Path,
    stem: str,
    report: Mapping[str, Any],
    reusing: ReusingRouter | None,
) -> int:
    """Write a cuts report: a recording's to `recorded`, in the detail folder, and its replay's to
    `--reports`, once it reproduces the recording (v1-e09-t46)."""
    written = arguments.reports / f"{stem}.json"
    if arguments.model_mode == "record":
        written = recorded
    elif recorded.is_file():
        if not reproduces(json.loads(recorded.read_text(encoding="utf-8")), report):
            print(f"{stem}: this replay does not reproduce the recording in {recorded}; no report written")
            return 2
        print(f"{stem}: this replay reproduces the recording")
    rule = long_explanation_rule(report)
    if arguments.model_mode != "record" and _made_under_another_rule(stem, written, rule):
        return 2
    _say_how_many_were_shortened(stem, sum(card.get("explanations_shortened", 0) for card in report["cards"]))
    saved = () if arguments.model_mode == "record" else (written, recorded)
    report, repriced = _with_the_dollars_recorded(stem, report, saved)
    if repriced is not None:
        print(repriced)
    written.parent.mkdir(parents=True, exist_ok=True)
    written.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if report["format"] == SELECT_CUTS_FORMAT:
        print(select_cuts_summary(stem, report))
        if reusing is not None:
            print(f"{stem}: {reusing.summary()}")
        return 0
    totals, cards = report["totals"], report["cards"]
    trims = any(prompt["prompt_id"] == CARD_TRIM_PROMPT_ID for prompt in report["prompts"])
    asked = sum(1 for card in cards if card.get("asked", True))
    changed = sum(1 for card in cards if card["paragraphs_before"] or card["paragraphs_after"])
    if trims:
        change = f"{changed} of {asked} joined cuts shortened"
    elif any("overruled" in card for card in cards):
        looked = "cuts by the coach" if "first_cuts" in report["run"] else "cuts of one passage"
        overruled = sum(1 for card in cards if card["overruled"])
        change = (
            f"{changed} of {asked} {looked} lengthened, {overruled} ended by the labels and not the numbers"
        )
    else:
        change = f"{changed} lengthened"
    cost = _dollars(totals["cost_usd"])
    print(
        f"{stem}: {totals['cards']} cards, {change}, "
        f"{sum(1 for card in cards if not card['usable'])} {'answers' if trims else 'looks'} unusable, "
        f"{sum(1 for card in cards if not card['one_passage'])} not one unbroken passage; "
        f"{totals['calls']} calls, {totals['repairs']} repairs; "
        f"the {'trims' if trims else 'looks'} cost {cost}"
    )
    if reusing is not None:
        print(f"{stem}: {reusing.summary()}")
    return 0


def _repair_schemas(calls: Sequence[CallRecord]) -> dict[str, str]:
    """For each prompt the run repaired, the SHA-256 of the answer schema its repairs carried, as each
    `model.repair` request sent it (v1-e09-t23). One process sends one schema per prompt."""
    return {
        call.repaired: call.repair_schema
        for call in sorted(calls, key=lambda call: call.repaired or "")
        if call.repaired is not None and call.repair_schema is not None
    }


def _card_types(
    path: Path, cases: Sequence[GoldenCase], groups: Sequence[CardGroup]
) -> dict[tuple[str, ...], CardType]:
    """Each card's type for a version that reads one: the coach's, confirmed, or the run stops.

    The file must name exactly the corpus's cases, as the comparison's does, and every card this run
    cuts must carry one type its coach has confirmed: a proposed type is the session's guess, and the
    model is never cut for a guessed type (v1-e09-t17's forbidden list).
    """
    types = read_card_types(path)
    check_covers(types, [case.case_id for case in cases])
    by_card = {group.case_ids: type_of_card(group.case_ids, types) for group in groups}
    unconfirmed = sorted(case_id for key, kind in by_card.items() if not kind.confirmed for case_id in key)
    if unconfirmed:
        raise SetupError(
            f"the card types file {path} gives {', '.join(unconfirmed)} a type the coach has not confirmed; "
            "a card is cut only for a confirmed type"
        )
    return {key: CardType(kind.card_type) for key, kind in by_card.items()}


def _figures_line(stem: str, report: Mapping[str, Any], split: str) -> str:
    """The run's cost and its split's headline macro figures, in one line (v1-e09-t12).

    What an operator pastes back from a recording, so that a choice between recordings (two effort
    levels, say) is made on figures without anyone opening the local detail. Counts and scores only.
    The second selection mean ends the line when it is not the first (v1-e09-t38).
    """
    totals = report["totals"]
    overall = report["aggregates"][split]["overall"]
    macro = overall["macro"]

    def figure(name: str) -> str:
        value = macro.get(name)
        return "n/a" if value is None else f"{value:.3f}"

    before_markup = (
        f"; selection F1 before markup {overall[SELECTION_BEFORE_MARKUP]['f1']:.3f}"
        if shows_selection_before_markup(overall)
        else ""
    )
    return (
        f"{stem}: cost {_dollars(totals['cost_usd'])} ({totals['input_tokens']} input, "
        f"{totals['output_tokens']} output tokens); {split} macro over {overall['n']} cards: selection F1 "
        f"{figure('selection_f1')}, underline recall {figure('underline_recall')}, read-text completeness "
        f"{figure('read_text_completeness')}; {overall['refused']} refused{before_markup}"
    )


def main(argv: Sequence[str] | None = None, *, card_seam: CardSeam | None = None) -> int:
    """Run the evaluation; 0, 1 (unsupported text) or 2 (stopped before scoring, no report)."""
    arguments = _arguments(argv)
    try:
        return _run(arguments, card_seam)
    except (SetupError, splits.SplitError, CardTypeError) as error:
        print(f"stopped: {error}", file=sys.stderr)
    except DomainError as error:
        code = getattr(error, "code", None)
        print(f"stopped: {type(error).__name__}{f' ({code})' if code else ''}: {error}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
