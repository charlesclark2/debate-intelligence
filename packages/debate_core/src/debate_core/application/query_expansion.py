"""Query expansion: a search's query turned into the queries a debate argument and need call for.

The federated search's first stage (v1-e08-t04-argument-need-expansion). A search that names an
argument and a need (:class:`~debate_core.application.federated_search_types.ExpansionRequest`)
asks its providers the taxonomy's queries for that pair instead of the bare query;
:class:`QueryExpansionStage` is the stage, and a search without them passes through unchanged.

## Templates

:func:`expand_with_templates` is deterministic: the same request, taxonomy and clock give the same
queries in the same order. It

1. resolves the argument by id or alias, and the need among the needs of the argument's family
   (v1-e08-t08), refusing an unknown one with :class:`UnknownExpansionChoice`, which lists the valid
   choices: for a need, that argument's needs, so a framework asked for uniqueness lists "framework
   good" and answers;
2. fills the variables: `query` is the search's own, the topic preset's values and the request's
   own come next, and `topic` falls back to the query;
   a topic the taxonomy has no preset for gives no values, and the expansion says so (below);
3. renders every template of the pair whose variables are all filled, in the taxonomy's order, and
   records the others as skipped (the taxonomy guarantees one per pair always renders);
4. gives each query a `since`: the search's own when a person set one, otherwise the template's
   window, or the need's, counted back from the search's `until` or from now.

Two templates that render the same query are asked once.

## A topic only a feed file names

`search --topic` takes every id a feed file's `search_topics` names (v1-e07-t07), and the search
refuses any other before a stage runs
(:meth:`~debate_core.application.federated_search.SearchTopics.check`). Such an id need not be a
taxonomy preset (v1-e08-t13): none is one today, and the next debate topic's file could add one. The
expansion then takes no preset values, so `{topic}` is the query (or the topic the request gives), a
template naming another preset variable is skipped, and the expansion's `warning` says so
(:func:`no_preset_warning`), as the CLI prints it. The topic is still recorded as the expansion's
`topic_id`. A topic that is a preset expands with its values, whether or not a feed file also names it,
as the military AI topic is named by both.

## A DA's link on the topic's plan mechanisms

The coach's rule (2026-11-02): generic resolution links are fine, but links are usually to the
mechanism of the plan text. So a DA's link search on a topic preset that names plan mechanisms
(v1-e08-t14) asks the link templates as above, unchanged and first, and then crosses the link
templates the preset chose for that DA (v1-e08-t16,
:meth:`~debate_core.domain.argument_taxonomy.ArgumentTaxonomy.mechanism_link_templates`) with:

1. the resolution's words, the preset's `topic`, whatever was typed;
2. each mechanism's phrase, in the preset's order.

The crossing is template-major: the first chosen template on every subject, then the next. A DA the
preset does not name crosses its first link template that names only `{query}` and `{topic}`. Each
query ends with the preset's `country` unless it already names it, and is recorded under the
template's id with `/resolution` or the mechanism's landscape id after it
(`politics-da/link/4/medicare-for-all-aff`, or `politics-da/link/policy-2026-27-nhi-1/resolution`
for one of the preset's own crossing-only templates). The preset may not take any DA's link search
past :data:`~debate_core.domain.argument_taxonomy.MAX_QUERIES_PER_SEARCH`. Every other search is
unchanged.

## A politics DA's agenda item

Each politics DA turns on its own agenda item, a bill the debater names (`--agenda`, which fills
`{bill}`; v1-e08-t23). The coach's criterion: a politics DA link card is relevant only when it ties
the plan's mechanism to the political fight over a specific bill. So on a topic preset that lists
agenda-item templates for the DA
(:meth:`~debate_core.domain.argument_taxonomy.ArgumentTaxonomy.agenda_link_templates`), a link search
with an agenda item asks them, crossed with the same subjects, right after the DA's link templates
and before the crossed templates, recorded as `politics-da/link/policy-2026-27-nhi-agenda-1/<subject>`.
Without an agenda item they are skipped and recorded in `skipped_templates`.

A link search of an argument that takes an agenda item (any of whose templates names `{bill}`) none
of whose queries names one is generic, and its expansion says so (`generic_links`). An agenda item
given for an argument that takes none is refused with :class:`AgendaItemNotTaken`.

## A model's extra queries (`--expand-llm`)

Off unless the request asks for it (`ExpansionRequest.use_model`), and never needed. When asked, the
stage sends `search.expand` (:data:`EXPAND_PROMPT_ID`), told the argument, its family and every need of
that family (1.1.0, v1-e08-t11: a counterplan is asked about solvency, net benefit and competition, not
a DA's uniqueness and internal link), through the
:class:`~debate_core.application.structured_output.StructuredOutputGuard` on the `high_volume`
route, with `fail_closed=False`: an expansion produces no evidence, so a failure degrades to the
templates rather than failing the search. The answer must validate as :class:`QueryExpansion` and
pass :func:`model_query_problems`, or it is repaired once and then refused. A refused answer, a
model that cannot be reached and a budget refusal all leave the template queries to be asked alone,
with a warning recorded on the expansion and logged. Nothing a model says reaches a provider
without that validation, and the model is only ever asked for query strings and a short reason,
never for evidence text.

The expansion is recorded on the stored :class:`~debate_core.domain.search.Search`, so a search
says what it asked and why.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Final

import yaml
from pydantic import Field, JsonValue, ValidationError

from debate_core.application.budget import BudgetExceededError
from debate_core.application.errors import DomainError, OutputProblem, ProviderError, error_code_of
from debate_core.application.federated_search_types import ExpansionRequest, SearchRequest, SearchState
from debate_core.application.model_errors import ModelOutputError, ValidationPolicy
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.argument_taxonomy import (
    AGENDA_VARIABLE,
    MECHANISM_NEED,
    Argument,
    ArgumentKind,
    ArgumentTaxonomy,
    Need,
    QueryTemplate,
    RecencyDays,
    TopicPreset,
    template_variables,
)
from debate_core.domain.base import DomainModel, NonEmptyText
from debate_core.domain.discovery import ProviderQuery
from debate_core.domain.model_contracts import ModelPrompt, TaskClass
from debate_core.domain.search import (
    ExpandedQuery,
    QueryOrigin,
    SearchExpansion,
    SearchFilters,
    WindowSource,
)

__all__ = [
    "ARGUMENT_TAXONOMY_PATH",
    "DEFAULT_MAX_MODEL_QUERIES",
    "EXPANSION_POLICY",
    "EXPANSION_TASK_CLASS",
    "EXPAND_PROMPT_ID",
    "EXPAND_PROMPT_VERSION",
    "MAX_MODEL_QUERY_WORDS",
    "MECHANISM_NEED",
    "AgendaItemNotTaken",
    "InvalidArgumentTaxonomy",
    "QueryExpansion",
    "QueryExpansionStage",
    "SuggestedQuery",
    "UnknownExpansionChoice",
    "expand_with_templates",
    "load_argument_taxonomy",
    "model_query_problems",
    "no_preset_warning",
    "parse_argument_taxonomy",
    "provider_queries",
    "query_text_problems",
]

logger = logging.getLogger(__name__)

ARGUMENT_TAXONOMY_PATH: Final = Path("config/argument_taxonomy.yaml")
"""The committed taxonomy, relative to the repository root (and to an installed build's bundled
`config/`, which `scripts/stamp_build.py` copies whole)."""

EXPAND_PROMPT_ID: Final = "search.expand"
"""The registered prompt model expansion runs (`prompts/search/expand.md`)."""

EXPAND_PROMPT_VERSION: Final = "1.1.0"
"""The version of :data:`EXPAND_PROMPT_ID` the stage runs unless it is built with another, and the one
`config/promoted.yaml` promotes. 1.1.0 (v1-e08-t11) is sent the argument's family and that family's
needs; 1.0.0, still registered, listed the DA family's needs in its fixed text for every argument."""

_VERSIONS_WITHOUT_FAMILY: Final = frozenset({"1.0.0"})
"""Versions of :data:`EXPAND_PROMPT_ID` written before v1-e08-t11, which take no `family` or
`family_needs`: a stage built at one sends what that version takes, so it still renders."""

EXPANSION_TASK_CLASS: Final = TaskClass.HIGH_VOLUME
"""The task class the prompt declares and is routed as: a short, cheap call."""

EXPANSION_POLICY: Final = ValidationPolicy(fail_closed=False)
"""An expansion writes no evidence, so a refused answer falls back to the templates."""

DEFAULT_MAX_MODEL_QUERIES: Final = 3
"""How many extra queries a model is asked for unless the stage is built with another number."""

MAX_MODEL_QUERY_WORDS: Final = 12
"""The longest query a model may suggest, in words: a search query, not a sentence of evidence."""

_MAX_SCHEMA_QUERIES: Final = 5
"""The most suggestions :class:`QueryExpansion` holds, whatever the stage asks for."""


class InvalidArgumentTaxonomy(ConfigurationError):
    """`config/argument_taxonomy.yaml` could not be read, or does not validate."""


class UnknownExpansionChoice(DomainError):
    """A search named an argument, need, topic or variable the taxonomy does not have, or a need the
    argument's family does not have.

    Carries the valid choices, so the CLI can print them rather than a bare refusal.
    """

    def __init__(
        self,
        kind: str,
        value: str,
        choices: Sequence[str],
        *,
        argument: str | None = None,
        message: str | None = None,
    ) -> None:
        self.kind = kind
        """`argument`, `need`, `topic`, `variable` or `agenda item`."""
        self.value = value
        """What the search named, as given."""
        self.choices = tuple(choices)
        """Every valid id, in the taxonomy's order: for a need, the needs of the argument's family."""
        self.argument = argument
        """For a need, the argument whose needs `choices` are; otherwise None."""
        if message is None and argument is None:
            message = f"unknown {kind} {value!r}; the {kind}s are: {', '.join(self.choices)}"
        elif message is None:
            message = f"{argument} has no {kind} {value!r}; its {kind}s are: {', '.join(self.choices)}"
        super().__init__(message)


class AgendaItemNotTaken(UnknownExpansionChoice):
    """A search gave an agenda item (`--agenda`, or `--var bill=`) for an argument whose templates never
    name {bill} (v1-e08-t23). Only the politics DA takes one today.

    Its choices are the arguments that take one, so the CLI exits 2 listing them.
    """

    def __init__(self, argument: str, value: str, takers: Sequence[str]) -> None:
        super().__init__(
            "agenda item",
            value,
            takers,
            argument=argument,
            message=(
                f"{argument} takes no agenda item; only an argument whose templates name {{bill}} does: "
                f"{', '.join(takers)}"
            ),
        )


# ---------------------------------------------------------------------------------------------
# Loading the taxonomy
# ---------------------------------------------------------------------------------------------


def parse_argument_taxonomy(text: str, *, source: str) -> ArgumentTaxonomy:
    """Read a taxonomy from YAML text; `source` names it in a refusal."""
    try:
        document: object = yaml.safe_load(text)
    except yaml.YAMLError:
        raise InvalidArgumentTaxonomy(f"{source} is not valid YAML", source=source) from None
    if not isinstance(document, dict):
        raise InvalidArgumentTaxonomy(f"{source} must be a mapping of sections", source=source)
    try:
        return ArgumentTaxonomy.model_validate(document)
    except ValidationError as invalid:
        problem = invalid.errors()[0]
        field = ".".join(str(part) for part in problem["loc"])
        where = f"{field}: " if field else ""
        raise InvalidArgumentTaxonomy(
            f"{source}: {where}{problem['msg']}", field=field or None, source=source
        ) from None


def load_argument_taxonomy(path: Path) -> ArgumentTaxonomy:
    """Load the taxonomy at `path` (the committed one is :data:`ARGUMENT_TAXONOMY_PATH`)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as unreadable:
        raise InvalidArgumentTaxonomy(
            f"{path} could not be read: {unreadable.strerror}", source=str(path)
        ) from None
    return parse_argument_taxonomy(text, source=str(path))


# ---------------------------------------------------------------------------------------------
# Template expansion
# ---------------------------------------------------------------------------------------------


def no_preset_warning(topic_id: str, *, topic_given: bool) -> str:
    """What an expansion on a topic the taxonomy has no preset for says (v1-e08-t13): what filled {topic}."""
    filled = "the value given" if topic_given else "the query"
    return f"topic {topic_id} has no preset in the argument taxonomy, so {{topic}} is {filled}"


def _resolve(
    taxonomy: ArgumentTaxonomy, wanted: ExpansionRequest, query: str
) -> tuple[Argument, Need, TopicPreset | None, dict[str, str]]:
    """The argument, need and topic preset `wanted` names, and the value of every variable it fills.

    A topic with no preset gives no values: the search has already refused one nobody configured."""
    argument = taxonomy.find_argument(wanted.argument)
    if argument is None:
        raise UnknownExpansionChoice("argument", wanted.argument, [entry.id for entry in taxonomy.arguments])
    family = taxonomy.family_of(argument)
    need = family.find_need(wanted.need)
    if need is None:
        raise UnknownExpansionChoice(
            "need", wanted.need, [entry.id for entry in family.needs], argument=argument.id
        )
    values: dict[str, str] = {"query": query}
    topic: TopicPreset | None = None
    if wanted.topic_id is not None:
        topic = taxonomy.find_topic(wanted.topic_id)
        if topic is not None:
            values.update(topic.variables)
    for name in wanted.variables:
        if name not in taxonomy.variables:
            settable = [variable for variable in taxonomy.variables if variable != "query"]
            raise UnknownExpansionChoice("variable", name, settable)
    if AGENDA_VARIABLE in wanted.variables and not taxonomy.takes_agenda_item(argument):
        takers = [entry.id for entry in taxonomy.arguments if taxonomy.takes_agenda_item(entry)]
        raise AgendaItemNotTaken(argument.id, wanted.variables[AGENDA_VARIABLE], takers)
    values.update(wanted.variables)
    values.setdefault("topic", query)
    return argument, need, topic, values


def _since(days: RecencyDays, filters: SearchFilters, now: datetime) -> tuple[datetime | None, bool]:
    """The `since` a window gives, and whether it is the search's own rather than the window's."""
    if filters.since is not None:
        return filters.since, True
    if days == "any":
        return None, False
    anchor = filters.until if filters.until is not None else now
    return anchor - timedelta(days=days), False


def _expanded(
    text: str,
    *,
    days: RecencyDays,
    source: WindowSource,
    filters: SearchFilters,
    now: datetime,
    template_id: str | None = None,
    template: str | None = None,
    rationale: str | None = None,
) -> ExpandedQuery:
    since, from_request = _since(days, filters, now)
    return ExpandedQuery(
        query=text,
        origin=QueryOrigin.MODEL if rationale is not None else QueryOrigin.TEMPLATE,
        template_id=template_id,
        template=template,
        rationale=rationale,
        since=since,
        recency_days=None if days == "any" else days,
        window=WindowSource.REQUEST if from_request else source,
    )


def _same_query(text: str) -> str:
    return " ".join(text.casefold().split())


def _template_query(
    text: str, template: QueryTemplate, template_id: str, need: Need, filters: SearchFilters, now: datetime
) -> ExpandedQuery:
    own_window = template.recency_days is not None
    return _expanded(
        text,
        days=template.recency_days if template.recency_days is not None else need.recency_days,
        source=WindowSource.TEMPLATE if own_window else WindowSource.NEED,
        filters=filters,
        now=now,
        template_id=template_id,
        template=template.text,
    )


def _naming(text: str, country: str) -> str:
    """`text` ending with `country`, unless it already names it."""
    if f" {_same_query(country)} " in f" {_same_query(text)} ":
        return text
    return f"{text} {country}"


def _crossed_queries(
    templates: Sequence[tuple[str, QueryTemplate]],
    need: Need,
    topic: TopicPreset,
    filters: SearchFilters,
    now: datetime,
    *,
    agenda: dict[str, str],
) -> list[ExpandedQuery]:
    """A DA's link queries crossing `templates` with the resolution's words and each of the topic's plan
    mechanisms, template-major; `agenda` fills {bill} in an agenda-item template."""
    subjects = [("resolution", topic.variables["topic"])]
    subjects += [(mechanism.landscape_id, mechanism.phrase) for mechanism in topic.mechanisms]
    return [
        _template_query(
            _naming(
                template.render({"query": subject, "topic": subject, **agenda}), topic.variables["country"]
            ),
            template,
            f"{template_id}/{suffix}",
            need,
            filters,
            now,
        )
        for template_id, template in templates
        for suffix, subject in subjects
    ]


def _names_the_agenda_item(query: ExpandedQuery) -> bool:
    return query.template is not None and AGENDA_VARIABLE in template_variables(query.template)


def expand_with_templates(
    taxonomy: ArgumentTaxonomy, request: SearchRequest, *, now: datetime
) -> SearchExpansion:
    """The template queries for the request's argument and need, each with its date window.

    Raises :class:`UnknownExpansionChoice` for an argument, need or variable the taxonomy does not
    have, and `ValueError` for a request that names no argument and need. A topic it has no preset for
    is expanded without one, and the expansion's `warning` says so.
    """
    wanted = request.expansion
    if wanted is None:
        raise ValueError("the request names no argument and need to expand by")
    argument, need, topic, values = _resolve(taxonomy, wanted, request.query)
    candidates: list[ExpandedQuery] = []
    skipped: list[str] = []
    for number, template in enumerate(argument.templates[need.id], start=1):
        template_id = f"{argument.id}/{need.id}/{number}"
        if not template.variables <= values.keys():
            skipped.append(template_id)
            continue
        candidates.append(
            _template_query(template.render(values), template, template_id, need, request.filters, now)
        )
    if (
        topic is not None
        and topic.mechanisms
        and argument.kind is ArgumentKind.DA
        and need.id == MECHANISM_NEED
    ):
        filters = request.filters
        paired = taxonomy.agenda_link_templates(topic, argument)
        if AGENDA_VARIABLE in values:
            agenda = {AGENDA_VARIABLE: values[AGENDA_VARIABLE]}
            candidates += _crossed_queries(paired, need, topic, filters, now, agenda=agenda)
        else:
            skipped += [template_id for template_id, _ in paired]
        crossed = taxonomy.mechanism_link_templates(topic, argument)
        candidates += _crossed_queries(crossed, need, topic, filters, now, agenda={})
    queries: list[ExpandedQuery] = []
    seen: set[str] = set()
    for candidate in candidates:
        if _same_query(candidate.query) not in seen:
            seen.add(_same_query(candidate.query))
            queries.append(candidate)
    generic = (
        need.id == MECHANISM_NEED
        and taxonomy.takes_agenda_item(argument)
        and not any(_names_the_agenda_item(query) for query in queries)
    )
    return SearchExpansion(
        taxonomy_version=taxonomy.taxonomy_version,
        argument=argument.id,
        need=need.id,
        topic_id=wanted.topic_id,
        variables=values,
        queries=tuple(queries),
        skipped_templates=tuple(skipped),
        model_requested=wanted.use_model,
        warning=(
            no_preset_warning(wanted.topic_id, topic_given="topic" in wanted.variables)
            if wanted.topic_id is not None and topic is None
            else None
        ),
        generic_links=generic,
    )


def provider_queries(expansion: SearchExpansion, filters: SearchFilters) -> tuple[ProviderQuery, ...]:
    """What every provider is asked: each expanded query under the search's filters and its own `since`."""
    return tuple(
        ProviderQuery(query=query.query, filters=filters.evolve(since=query.since))
        for query in expansion.queries
    )


# ---------------------------------------------------------------------------------------------
# A model's extra queries
# ---------------------------------------------------------------------------------------------


class SuggestedQuery(DomainModel):
    """One extra query a model suggests, and why, in its own words."""

    query: NonEmptyText = Field(max_length=120, description="A search engine query of a few words.")
    rationale: NonEmptyText = Field(max_length=300, description="One short sentence on what it should find.")


class QueryExpansion(DomainModel):
    """`search.expand`'s output schema: extra queries for one argument and need, with reasons."""

    queries: tuple[SuggestedQuery, ...] = Field(
        max_length=_MAX_SCHEMA_QUERIES, description="Queries the template queries do not already ask."
    )


def model_query_problems(expansion: QueryExpansion, *, max_queries: int) -> list[OutputProblem]:
    """What a schema-valid answer must also satisfy before any of it is asked: no more queries than
    were asked for, each one line of at most :data:`MAX_MODEL_QUERY_WORDS` words and no link.

    The messages never quote the answer.
    """
    problems: list[OutputProblem] = []
    if len(expansion.queries) > max_queries:
        problems.append(
            OutputProblem(
                loc=("queries",), type="too_many_queries", msg=f"at most {max_queries} queries were asked for"
            )
        )
    for index, suggestion in enumerate(expansion.queries):
        problems += query_text_problems(suggestion.query, ("queries", index, "query"))
    return problems


def query_text_problems(text: str, where: tuple[str | int, ...]) -> list[OutputProblem]:
    """What any query a model suggests must be, found at `where` in its answer: one line of at most
    :data:`MAX_MODEL_QUERY_WORDS` words, and no link. `search.claim`'s queries are held to it too
    (v1-e08-t31). The messages never quote the query."""
    problems: list[OutputProblem] = []
    if any(not character.isprintable() for character in text):
        problems.append(OutputProblem(loc=where, type="not_one_line", msg="a query is one line of text"))
    if len(text.split()) > MAX_MODEL_QUERY_WORDS:
        problems.append(
            OutputProblem(
                loc=where, type="query_too_long", msg=f"a query has at most {MAX_MODEL_QUERY_WORDS} words"
            )
        )
    if "://" in text or "www." in text.casefold():
        problems.append(OutputProblem(loc=where, type="query_is_a_link", msg="a query is words, not a link"))
    return problems


class QueryExpansionStage:
    """The expand stage: the request's argument and need turned into the queries to ask."""

    def __init__(
        self,
        taxonomy: ArgumentTaxonomy,
        *,
        clock: Clock,
        guard: StructuredOutputGuard | None = None,
        prompt_version: str = EXPAND_PROMPT_VERSION,
        max_model_queries: int = DEFAULT_MAX_MODEL_QUERIES,
    ) -> None:
        """`guard` is what a model's extra queries are asked through; without one, a request that asks
        for them gets the template queries and a warning."""
        if not 1 <= max_model_queries <= _MAX_SCHEMA_QUERIES:
            raise ValueError(f"max_model_queries is 1 to {_MAX_SCHEMA_QUERIES}, got {max_model_queries}")
        self._taxonomy = taxonomy
        self._clock = clock
        self._guard = guard
        self._prompt_version = prompt_version
        self._max_model_queries = max_model_queries

    def __repr__(self) -> str:
        return f"QueryExpansionStage(taxonomy_version={self._taxonomy.taxonomy_version!r})"

    async def run(self, state: SearchState) -> SearchState:
        """Expand when the request names an argument and need; otherwise change nothing."""
        wanted = state.request.expansion
        if wanted is None:
            return state
        now = self._clock.now()
        expansion = expand_with_templates(self._taxonomy, state.request, now=now)
        if wanted.use_model:
            expansion = await self._with_model_queries(expansion, state.request, now)
        return state.evolve(queries=provider_queries(expansion, state.request.filters), expansion=expansion)

    async def _with_model_queries(
        self, expansion: SearchExpansion, request: SearchRequest, now: datetime
    ) -> SearchExpansion:
        """`expansion` with a model's validated suggestions after its template queries, or with a
        warning and nothing added when there are none to add."""
        if self._guard is None:
            return self._fell_back(expansion, "model expansion is not configured", code=None)
        argument = self._taxonomy.find_argument(expansion.argument)
        assert argument is not None  # the expansion was resolved against this taxonomy
        family = self._taxonomy.family_of(argument)
        need = family.need(expansion.need)
        variables: dict[str, JsonValue] = {
            "argument": f"{argument.label} ({argument.kind.value})",
            "need": need.label,
            "need_description": need.description,
            "query": request.query,
            "topic": expansion.variables["topic"],
            "template_queries": "\n".join(f"- {query.query}" for query in expansion.queries),
            "max_queries": self._max_model_queries,
        }
        if self._prompt_version not in _VERSIONS_WITHOUT_FAMILY:
            variables["family"] = family.label
            variables["family_needs"] = "\n".join(
                f"- {item.label}: {item.description}" for item in family.needs
            )
        prompt = ModelPrompt(
            prompt_id=EXPAND_PROMPT_ID, prompt_version=self._prompt_version, variables=variables
        )
        try:
            result = await self._guard.generate(
                EXPANSION_TASK_CLASS,
                prompt,
                QueryExpansion,
                policy=EXPANSION_POLICY,
                check=partial(model_query_problems, max_queries=self._max_model_queries),
            )
        except ModelOutputError as refused:
            return self._fell_back(
                expansion,
                "the model's queries did not validate after one repair",
                code=error_code_of(refused),
            )
        except (ProviderError, BudgetExceededError) as unavailable:
            return self._fell_back(expansion, "the model could not be asked", code=error_code_of(unavailable))
        seen = {_same_query(query.query) for query in expansion.queries}
        added: list[ExpandedQuery] = []
        for suggestion in result.output.queries:
            text = " ".join(suggestion.query.split())
            if _same_query(text) in seen:
                continue
            seen.add(_same_query(text))
            added.append(
                _expanded(
                    text,
                    days=need.recency_days,
                    source=WindowSource.NEED,
                    filters=request.filters,
                    now=now,
                    rationale=suggestion.rationale,
                )
            )
        if not added:
            return self._fell_back(
                expansion, "the model suggested no query the templates do not ask", code=None
            )
        return expansion.evolve(queries=(*expansion.queries, *added), model=result.metadata)

    @staticmethod
    def _fell_back(expansion: SearchExpansion, reason: str, *, code: str | None) -> SearchExpansion:
        warning = f"{reason}; searched with the template queries alone" + (f" ({code})" if code else "")
        logger.warning(
            "query expansion used its templates alone",
            extra={"argument": expansion.argument, "need": expansion.need, "error_code": code},
        )
        if expansion.warning is not None:
            warning = f"{expansion.warning}; {warning}"
        return expansion.evolve(warning=warning)
