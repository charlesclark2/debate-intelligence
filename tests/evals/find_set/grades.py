"""Takes in the file the grading page saves, and keeps every version of the grades (v1-e43-t01).

A sitting's file is laid over the grades kept so far, so a short second sitting adds to the first. Nothing is
overwritten: each import that changes something is a new version. Once a score has been read from a version,
changing a grade in it needs a reason, which is kept with both versions.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final, cast

from tests.evals.find_set.grading_page import NO_CARD_TYPE
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.stopping import Stop

from debate_core.evidence.card_types import CardType

__all__ = ["READS_FILE", "GradesVersion", "import_grades", "latest_grades"]

FILE_FORMAT: Final = "find-grades/1"
READS_FILE: Final = "score-reads.json"
_TYPES: Final = {one.value for one in CardType} | {NO_CARD_TYPE}


@dataclass(frozen=True, slots=True, repr=False)
class GradesVersion:
    version: int
    grades: dict[str, int]
    """Each graded row's id and its grade."""
    card_types: dict[str, str]
    """Each sentence's number, as text, and the type of card the coach named for it."""
    reason: str | None = None

    @property
    def digest(self) -> str:
        document = json.dumps({"grades": self.grades, "card_types": self.card_types}, sort_keys=True)
        return hashlib.sha256(document.encode("utf-8")).hexdigest()

    @property
    def counts(self) -> dict[int, int]:
        """How many rows have each grade."""
        counted = Counter(self.grades.values())
        return {grade: counted[grade] for grade in (0, 1, 2, 3)}


def _name(version: int) -> str:
    return f"grades/version-{version}.json"


def latest_grades(folder: PrivateFolder) -> GradesVersion | None:
    versions = [int(name.removesuffix(".json").rpartition("-")[2]) for name in folder.names("grades/*.json")]
    if not versions:
        return None
    kept = folder.read_json(_name(max(versions)))
    return GradesVersion(max(versions), kept["grades"], kept["card_types"], kept["reason"])


def _checked(document: Any, pool: Mapping[str, Any], pages: object) -> tuple[dict[str, int], dict[str, str]]:
    if not isinstance(document, dict) or document.get("format") != FILE_FORMAT:
        raise Stop("the file is not one the grading page saves")
    if document.get("page") not in cast(list[str], pages or []):
        raise Stop("the file was saved by another page, such as the made-up one; nothing was imported")
    grades, types = document.get("grades"), document.get("card_types")
    if not isinstance(grades, dict) or not isinstance(types, dict):
        raise Stop("the file has no grades in it")
    known = {row["id"] for row in pool["rows"]}
    if not set(grades) <= known:
        raise Stop("the file grades a row that is not in the pool")
    if any(type(grade) is not int or grade not in (0, 1, 2, 3) for grade in grades.values()):
        raise Stop("the file has a grade that is not 0, 1, 2 or 3")
    if not set(types) <= set(pool["sentences"]) or not all(
        isinstance(one, str) and one in _TYPES for one in types.values()
    ):
        raise Stop("the file has a card type the page does not offer")
    return grades, types


def import_grades(
    folder: PrivateFolder, content: bytes, pool: Mapping[str, Any], *, reason: str | None, at: str
) -> tuple[GradesVersion, int]:
    """The grades with this file laid over them, and how many rows it changed. The same file twice adds no
    version."""
    try:
        document = json.loads(content)
    except ValueError:
        raise Stop("the grades file is not readable JSON") from None
    grades, types = _checked(document, pool, folder.read_json("pages.json"))
    before = latest_grades(folder)
    old = before.grades if before is not None else {}
    changed = sum(1 for row, grade in grades.items() if row in old and old[row] != grade)
    if before is not None:
        read = {one["digest"] for one in folder.read_json(READS_FILE) or []}
        if changed and before.digest in read and not (reason or "").strip():
            raise Stop(f"{changed} grades changed after a score was read; give the reason with --reason")
        merged = GradesVersion(
            before.version + 1, {**old, **grades}, {**before.card_types, **types}, reason if changed else None
        )
        if merged.digest == before.digest:
            return before, 0
    else:
        merged = GradesVersion(1, dict(grades), dict(types))
    folder.write_json(
        _name(merged.version),
        {
            "grades": merged.grades,
            "card_types": merged.card_types,
            "reason": merged.reason,
            "changed": changed,
            "imported_at": at,
        },
    )
    return merged, changed
