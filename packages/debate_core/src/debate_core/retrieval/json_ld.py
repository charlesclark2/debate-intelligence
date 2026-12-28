"""A page's JSON-LD as plain nodes: the one walk every reader of a page's schema.org markup shares.

Three readers look at a page's JSON-LD: the access classifier (:mod:`debate_core.retrieval.access`,
v1-e04-t03) for a declared article length, the HTML extractor (`debate_core.integrations.html_extractor`,
v1-e04-t04) for its paywall marker and metadata hints, and the citation harvester
(:mod:`debate_core.retrieval.citation_harvest`, v1-e06-t01) for cite fields. Each finds the
`<script type="application/ld+json">` blocks with its own HTML parser and hands their text here.
Until v1-e06-t01 the first two carried a copy each of this walk.

:func:`json_ld_nodes` parses each block and yields every top-level node, then the members of its
`@graph`, in page order. A block that is not JSON is skipped, as is anything in it that is not an
object. Nothing deeper is walked: an `author` or `publisher` inside a node is that node's business.
:func:`json_ld_people` is the exception, for what a page says of its author (v1-e09-t42): every node typed
`Person`, however deep.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Iterator, Sequence
from typing import Any, cast

__all__ = ["json_ld_nodes", "json_ld_people", "json_ld_publishers", "json_ld_types", "reviewed_authors"]


def json_ld_nodes(blocks: Iterable[str]) -> Iterator[dict[str, Any]]:
    """Every top-level JSON-LD node in `blocks`, `@graph` members included; non-JSON blocks skipped."""
    for block in blocks:
        try:
            parsed: object = json.loads(block)
        except ValueError:
            continue
        for node in cast(list[object], parsed) if isinstance(parsed, list) else [parsed]:
            if isinstance(node, dict):
                typed = cast(dict[str, Any], node)
                yield typed
                graph = typed.get("@graph")
                if isinstance(graph, list):
                    members = cast(list[object], graph)
                    yield from (
                        cast(dict[str, Any], member) for member in members if isinstance(member, dict)
                    )


def json_ld_types(node: dict[str, Any]) -> frozenset[str]:
    """The node's `@type`, a string or a list of strings, as a set; empty when it declares none."""
    declared = node.get("@type")
    if isinstance(declared, str):
        return frozenset({declared})
    if isinstance(declared, list):
        return frozenset(item for item in cast(list[object], declared) if isinstance(item, str))
    return frozenset()


def reviewed_authors(blocks: Iterable[str]) -> Iterator[str]:
    """The names of the authors of every work a typed review in `blocks` is about, wherever it is nested."""
    for node in _nodes_at_any_depth(blocks):
        if not any(kind.endswith("Review") for kind in json_ld_types(node)):
            continue
        for work in _listed(node.get("itemReviewed")):
            if not isinstance(work, dict):
                continue
            for author in _listed(cast(dict[str, Any], work).get("author")):
                name = cast(dict[str, Any], author).get("name") if isinstance(author, dict) else author
                if isinstance(name, str):
                    yield name


def _listed(value: object) -> list[object]:
    return cast(list[object], value) if isinstance(value, list) else [value]


def json_ld_people(blocks: Iterable[str]) -> Iterator[dict[str, Any]]:
    """Every node typed `Person` in `blocks`, at any depth, in page order; non-JSON blocks skipped.

    A line break inside a string is not JSON, and many sites write one in an author's description, so it is
    read as they meant it.
    """
    return (node for node in _nodes_at_any_depth(blocks) if "Person" in json_ld_types(node))


def _nodes_at_any_depth(blocks: Iterable[str]) -> Iterator[dict[str, Any]]:
    for block in blocks:
        try:
            waiting: list[object] = [json.loads(block, strict=False)]
        except (ValueError, RecursionError):
            continue
        while waiting:
            node = waiting.pop(0)
            if isinstance(node, dict):
                typed = cast(dict[str, Any], node)
                yield typed
                waiting[:0] = typed.values()
            elif isinstance(node, list):
                waiting[:0] = cast(list[object], node)


def json_ld_publishers(nodes: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every node's publisher, an `@id` followed to the node it names."""
    by_id = {node["@id"]: node for node in nodes if isinstance(node.get("@id"), str) and len(node) > 1}
    found: list[dict[str, Any]] = []
    for node in nodes:
        stated = node.get("publisher")
        for entry in cast(list[object], stated) if isinstance(stated, list) else [stated]:
            if isinstance(entry, dict):
                publisher = cast(dict[str, Any], entry)
                named = publisher.get("@id")
                found.append(by_id.get(named, publisher) if isinstance(named, str) else publisher)
    return found
