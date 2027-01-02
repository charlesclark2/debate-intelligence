"""`debate-research fetch`'s use case: one retrieval or one pasted text, reported (v1-e04-t06).

:class:`~debate_core.application.article_service.ArticleService` (v1-e04-t05) decides everything:
whether a page is readable, what is stored, and why not. :class:`ArticleFetch` asks it one question
per run and turns the answer into a :class:`FetchReport`, the one shape the command prints for a
person and for a program. It adds two things the outcome does not carry:

* **The paragraph count**, read from the snapshot as stored. The snapshot is loaded through
  :meth:`~debate_core.application.snapshot_service.SnapshotService.load`, which re-hashes both blobs
  against the record, so a report that names a snapshot names one that is on this machine and whose
  hashes hold. A snapshot that fails that check is the
  :class:`~debate_core.application.errors.SnapshotIntegrityError` it raises, never a report.
* **The connection's lifetime.** The fetcher holds an HTTP client, which belongs to the event loop
  that used it; :class:`ArticleFetch` is an async context manager that closes it on the way out.

## What a report holds

URLs, the title the article is stored under, its identifiers, the access status with the
classifier's reason, rules version and evidence (status codes, counts, marker ids: never page text,
v1-e04-t03), and the snapshot's id, hashes, versions and paragraph count. Never a word of the page or
of the pasted text: evidence text is not output (architecture proposal §8). For a pasted copy, the
cite fields its user stated (`v1-e06-t12`), which are the user's words about the article, not its text,
and the access status its user reported for that copy (`v1-e04-t09`), one of
:data:`REPORTABLE_ACCESS_STATUSES` or UNKNOWN, which nothing checks: the report's and the snapshot's
`access_status` are the same report, and the schema holds a USER_SUPPLIED report to those values.

## The published result

:func:`render_fetch_result_schema` is the JSON Schema of the command's `--json` output, written to
`packages/debate_core/schemas/fetch_result.v1.json` by `scripts/export_schemas.py`, beside
`verify_result.v1.json`.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC
from types import MappingProxyType, TracebackType
from typing import Any, Final, Protocol, Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from debate_core.application.article_service import (
    ArticleService,
    InvalidSourceUrl,
    RetrievalOutcome,
    UserTextNotAttested,
    UserTextRejected,
)
from debate_core.application.errors import ProviderUnavailable, error_code_of_class
from debate_core.application.snapshot_service import SnapshotService
from debate_core.domain import AccessStatus, ArticleIdentifiers, Citation, ProvenanceMode
from debate_core.domain.enums import DatePrecision
from debate_core.domain.schema_export import JSON_SCHEMA_DIALECT
from debate_core.retrieval.access import AccessEvidence
from debate_core.retrieval.extraction import DocumentKind
from debate_core.retrieval.fetch_types import RobotsRefusalReason

__all__ = [
    "FETCH_RESULT_SCHEMA_FILENAME",
    "REPORTABLE_ACCESS_STATUSES",
    "SOURCE_NOT_ACCESSIBLE_CODE",
    "ArticleFetch",
    "Closeable",
    "FetchReport",
    "SnapshotSummary",
    "StatedCite",
    "render_fetch_result_schema",
    "reportable_statuses_phrase",
]

FETCH_RESULT_SCHEMA_FILENAME: Final = "fetch_result.v1.json"
"""The committed schema of `debate-research --json fetch`'s output, in `packages/debate_core/schemas/`."""

SOURCE_NOT_ACCESSIBLE_CODE: Final = "SOURCE_NOT_ACCESSIBLE"
"""The error code of a retrieval whose status is not ACCESSIBLE; the status itself is in the report.

One code for every status, because the statuses' own names are taken: `NOT_FOUND` is already the
code of :class:`~debate_core.application.errors.NotFound`, a record this machine does not have.
"""

REPORTABLE_ACCESS_STATUSES: Final[Mapping[AccessStatus, str]] = MappingProxyType(
    {
        AccessStatus.PAYWALLED: "you read it through a subscription, a library login or a registration",
        AccessStatus.NOT_FOUND: (
            "the page at --source-url no longer resolves; your copy is from print, an archive or a file "
            "you saved"
        ),
    }
)
"""The access statuses a user may report for their own pasted copy (`v1-e04-t09`), each with what the
user attests by reporting it. A reader can see each of these for themselves. Left out: ACCESSIBLE,
which says the platform retrieved the text; UNKNOWN, which is what no report is; and BLOCKED,
ROBOTS_DISALLOWED, UNSUPPORTED_TYPE and ERROR, which describe the platform's own fetcher (a bot wall,
its robots rule, its extractor, a failed request), not the copy a person read.
"""


def reportable_statuses_phrase() -> str:
    """The reportable statuses as a person reads them in a message: `PAYWALLED or NOT_FOUND`."""
    names = [status.value for status in REPORTABLE_ACCESS_STATUSES]
    return ", ".join(names[:-1]) + f" or {names[-1]}" if len(names) > 1 else names[0]


_REFUSAL_CODES: Final = tuple(
    error_code_of_class(refusal) for refusal in (InvalidSourceUrl, UserTextNotAttested, UserTextRejected)
)
"""The error codes of ArticleService's three refusals (exit 1): `INVALID_SOURCE_URL` and the two others."""


class Closeable(Protocol):
    """What holds the fetcher's connections: closed when the run is done."""

    async def aclose(self) -> None: ...


_DATE_LENGTHS: Final = {DatePrecision.DAY: 10, DatePrecision.MONTH: 7, DatePrecision.YEAR: 4}
"""How much of `YYYY-MM-DD` a date at each precision states."""


class StatedCite(BaseModel):
    """The cite fields a user stated for a pasted copy, as stored (`v1-e06-t12`); none is verified."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    authors: tuple[str, ...] = Field(description="The authors stated, in order; empty when none were.")
    title: str | None
    publication: str | None
    published_at: str | None = Field(
        description=(
            "The date stated, at its precision: YYYY-MM-DD, YYYY-MM or YYYY (`v1-e06-t13`); "
            "null when none was."
        )
    )
    date_precision: DatePrecision | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "`month` or `year` for a date stated without a day (`v1-e06-t13`); absent for a day, as before, "
            "and when no date was stated."
        ),
    )

    @classmethod
    def of(cls, stated: Citation) -> StatedCite:
        published, precision = stated.published_at.value, stated.published_at_precision
        day = published.astimezone(UTC).date().isoformat() if published is not None else None
        partial = published is not None and precision is not DatePrecision.DAY
        return cls(
            authors=stated.authors.value or (),
            title=stated.title.value,
            publication=stated.publication.value,
            published_at=day[: _DATE_LENGTHS[precision]] if day is not None else None,
            date_precision=precision if partial else None,
        )


class SnapshotSummary(BaseModel):
    """The stored snapshot a report names: ids, hashes, versions and counts, no text."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    snapshot_id: str
    provenance_mode: ProvenanceMode = Field(
        description="PUBLISHER_RETRIEVED, or USER_SUPPLIED for pasted text."
    )
    access_status: AccessStatus = Field(
        description=(
            "The status recorded on the snapshot: the classifier's, or for a USER_SUPPLIED copy the one "
            "its user reported, never checked (UNKNOWN when none was; v1-e04-t09)."
        )
    )
    sha256: str = Field(description="SHA-256 of the raw bytes, as stored.")
    normalized_text_hash: str = Field(description="SHA-256 of the normalized text.")
    paragraph_count: int = Field(ge=0, description="Paragraphs in the normalized text, as stored.")
    extractor_version: str
    normalizer_version: str
    content_type: str | None
    byte_size: int | None
    retrieved_at: AwareDatetime
    reused: bool = Field(description="Whether the snapshot was already stored before this run.")
    stated_cite: StatedCite | None = Field(
        default=None,
        exclude_if=lambda value: value is None,
        description=(
            "The cite fields its user stated for a USER_SUPPLIED copy, unverified; absent when none were. "
            "A copy stored again keeps the fields of the copy that answered, stated or not."
        ),
    )


class FetchReport(BaseModel):
    """One run of `debate-research fetch`: the article, its access status and the snapshot, if any."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    correlation_id: str
    requested_url: str = Field(description="The URL as given (the source URL, for pasted text).")
    canonical_url: str = Field(description="The identity key the article is stored under.")
    final_url: str | None = Field(
        description="The URL that answered, after redirects; null when nothing was fetched."
    )
    article_id: str
    title: str = Field(
        description="The article's stored title: the page's own, or its URL when it gave none."
    )
    identifiers: ArticleIdentifiers
    access_status: AccessStatus = Field(
        description=(
            "The access classifier's status for a retrieval; for pasted text, the status its user reported "
            "for their own copy, as stored on the snapshot and never checked: "
            f"{reportable_statuses_phrase()}, or UNKNOWN when none was (v1-e04-t09)."
        )
    )
    reason: str = Field(description="One sentence for a person: why this status, or why no fetch was needed.")
    rules_version: str | None = Field(description="The paywall marker rules that classified the page.")
    evidence: AccessEvidence | None = Field(
        description="What the classification rests on; null when nothing was classified."
    )
    fetched: bool = Field(description="Whether the publisher was asked.")
    provenance_mode: ProvenanceMode | None = Field(
        description="The snapshot's provenance; null with no snapshot."
    )
    snapshot: SnapshotSummary | None = Field(
        description="The stored snapshot; null for every status but ACCESSIBLE."
    )
    pdf_address: str | None = Field(default=None, exclude=True)
    """The page's own address for its PDF, which `cut` alone prints (v1-e09-t70). Never in the JSON."""
    text_characters: int | None = Field(default=None, exclude=True)
    """How long the snapshot's saved text is, which a find's walk reads (v1-e43-t13). None with no
    snapshot. Never in the JSON."""
    unreadable_document: DocumentKind | None = Field(default=None, exclude=True)
    """What the document was when the extractor could not read it, which a find counts (v1-e43-t02). Never in
    the JSON."""
    robots_refusal: RobotsRefusalReason | None = Field(default=None, exclude=True)
    """Which of the three cases a ROBOTS_DISALLOWED page is, which picks `cut`'s sentence (v1-e04-t12). Never
    in the JSON, whose `reason` says it in words."""


class ArticleFetch:
    """Retrieves one URL, or stores one pasted text, through ArticleService, and reports it."""

    def __init__(
        self, *, articles: ArticleService, snapshots: SnapshotService, connection: Closeable
    ) -> None:
        self._articles = articles
        self._snapshots = snapshots
        self._connection = connection

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self._connection.aclose()

    async def retrieve(self, url: str, *, refresh: bool = False) -> FetchReport:
        """Retrieve `url`; `refresh` asks the publisher even when a stored snapshot is fresh.

        A refused or failed retrieval is a report with its status and no snapshot. Raises
        :class:`~debate_core.application.article_service.InvalidSourceUrl` for a URL with no
        canonical form.
        """
        return await self._report(await self._articles.retrieve(url, refresh=refresh))

    async def ingest_pasted(
        self,
        *,
        source_url: str,
        text: str,
        attested: bool,
        stated_citation: Citation | None = None,
        reported_access_status: AccessStatus | None = None,
    ) -> FetchReport:
        """Store `text` as USER_SUPPLIED under the article for `source_url`; nothing is fetched.

        `stated_citation` is the cite fields the user states for it (`v1-e06-t12`), stored unverified.
        `reported_access_status` is the status the user reports for their copy (`v1-e04-t09`), one of
        :data:`REPORTABLE_ACCESS_STATUSES`, stored on the snapshot as reported; None reports none.
        Raises ValueError for any other status, before anything is read or stored, and otherwise what
        :meth:`ArticleService.ingest_user_text` raises, and then nothing is stored:
        `UserTextNotAttested` unless `attested` is True, `InvalidSourceUrl`, `UserTextRejected`.
        """
        if reported_access_status is not None and reported_access_status not in REPORTABLE_ACCESS_STATUSES:
            raise ValueError(
                f"{reported_access_status.value} is not a status a user may report for their own copy; "
                f"report {reportable_statuses_phrase()}, or none"
            )
        outcome = await self._articles.ingest_user_text(
            source_url=source_url,
            text=text,
            attested=attested,
            stated_citation=stated_citation,
            reported_access_status=reported_access_status,
        )
        return await self._report(outcome)

    async def user_supplied_copy(self, url: str) -> FetchReport:
        """The newest text a user supplied for `url`, as stored; nothing is fetched.

        Raises what :meth:`ArticleService.user_supplied_copy` raises: `NoUserSuppliedCopy` when none
        is stored, `InvalidSourceUrl` for a URL with no canonical form.
        """
        return await self._report(await self._articles.user_supplied_copy(url))

    async def _report(self, outcome: RetrievalOutcome) -> FetchReport:
        snapshot = outcome.snapshot
        summary = None
        text_characters = None
        if snapshot is not None:
            loaded = await self._snapshots.load(snapshot)
            text_characters = len(loaded.normalized.text)
            summary = SnapshotSummary(
                snapshot_id=snapshot.snapshot_id,
                provenance_mode=snapshot.provenance_mode,
                access_status=snapshot.access_status,
                sha256=snapshot.sha256,
                normalized_text_hash=snapshot.normalized_text_hash,
                paragraph_count=len(loaded.normalized.paragraphs),
                extractor_version=snapshot.extractor_version,
                normalizer_version=snapshot.normalizer_version,
                content_type=snapshot.content_type,
                byte_size=snapshot.byte_size,
                retrieved_at=snapshot.retrieved_at,
                reused=outcome.snapshot_reused,
                stated_cite=StatedCite.of(snapshot.stated_citation) if snapshot.stated_citation else None,
            )
        return FetchReport(
            correlation_id=outcome.correlation_id,
            requested_url=outcome.requested_url,
            canonical_url=outcome.canonical_url,
            final_url=outcome.final_url,
            article_id=outcome.article.article_id,
            title=outcome.article.title,
            identifiers=outcome.article.identifiers,
            access_status=outcome.access_status,
            reason=outcome.reason,
            rules_version=outcome.rules_version,
            evidence=outcome.decision.evidence if outcome.decision is not None else None,
            fetched=outcome.fetched,
            provenance_mode=snapshot.provenance_mode if snapshot is not None else None,
            snapshot=summary,
            pdf_address=outcome.pdf_address,
            text_characters=text_characters,
            unreadable_document=outcome.unreadable_document,
            robots_refusal=outcome.robots_refusal,
        )


def render_fetch_result_schema() -> dict[str, Any]:
    """The JSON Schema of `debate-research --json fetch`'s output, for every outcome but a bug.

    The CLI's standard envelope (``debate_cli.output``, ``schema_version`` 1) with this command's
    payloads in it: the report under ``data`` for an ACCESSIBLE page or stored pasted text (exit 0);
    the same report under ``error.details`` for any other status (exit 3); a refusal's facts for an
    invalid URL, unattested or rejected text (exit 1); and the CLI-wide shapes of a usage error
    (exit 2) and a fetcher that could not run (exit 3). The exit codes are numbers because
    ``debate_core`` cannot import the CLI's ``ExitCode``; the CLI's tests hold the two together.
    """
    report = FetchReport.model_json_schema(mode="serialization")
    definitions: dict[str, Any] = report.pop("$defs")
    definitions["FetchReport"] = report
    report_ref = {"$ref": "#/$defs/FetchReport"}
    pasted_statuses = (AccessStatus.UNKNOWN, *REPORTABLE_ACCESS_STATUSES)
    pasted = [
        {
            "properties": {
                "provenance_mode": {"const": ProvenanceMode.USER_SUPPLIED.value},
                "access_status": {"const": status.value},
                "snapshot": {"properties": {"access_status": {"const": status.value}}},
            }
        }
        for status in pasted_statuses
    ]
    accessible = {
        "allOf": [
            report_ref,
            {
                "properties": {"snapshot": {"$ref": "#/$defs/SnapshotSummary"}},
                "anyOf": [
                    {
                        "properties": {
                            "access_status": {"const": AccessStatus.ACCESSIBLE.value},
                            "provenance_mode": {"not": {"const": ProvenanceMode.USER_SUPPLIED.value}},
                        }
                    },
                    *pasted,
                ],
            },
        ]
    }
    not_accessible = {
        "allOf": [
            report_ref,
            {
                "properties": {
                    "access_status": {"not": {"const": AccessStatus.ACCESSIBLE.value}},
                    "snapshot": {"type": "null"},
                    "provenance_mode": {"type": "null"},
                }
            },
        ]
    }

    def failure(code: Any, exit_code: int, details: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "type": "object",
            "additionalProperties": False,
            "required": ["code", "message", "exit_code", "details", "hint"],
            "properties": {
                "code": code,
                "message": {"type": "string"},
                "exit_code": {"const": exit_code},
                "details": details,
                "hint": {"type": ["string", "null"]},
            },
        }

    def outcome(title: str, status: str, data: Mapping[str, Any], error: Mapping[str, Any]) -> dict[str, Any]:
        return {"title": title, "properties": {"status": {"const": status}, "data": data, "error": error}}

    return {
        "$schema": JSON_SCHEMA_DIALECT,
        "title": "debate-research fetch --json output",
        "description": (
            "One JSON object on stdout per run. Exit 0: the page is ACCESSIBLE, or pasted text was "
            "stored as USER_SUPPLIED with the access status its user reported (UNKNOWN when none was); "
            "the report is under data. Exit 3: any other access status, with "
            "the report and no snapshot under error.details, or a fetcher that could not run. Exit 1: "
            "the URL names no source, or pasted text was not attested or was rejected; nothing was "
            "stored. Exit 2: usage error."
        ),
        "type": "object",
        "additionalProperties": False,
        "required": ["schema_version", "status", "command", "data", "error"],
        "properties": {
            "schema_version": {"const": 1},
            "status": {"enum": ["ok", "error"]},
            "command": {"type": ["string", "null"]},
            "data": True,
            "error": True,
        },
        "oneOf": [
            outcome("Readable, or pasted text stored (exit 0)", "ok", accessible, {"type": "null"}),
            outcome(
                "Not accessible (exit 3)",
                "error",
                {"type": "null"},
                failure({"const": SOURCE_NOT_ACCESSIBLE_CODE}, 3, not_accessible),
            ),
            outcome(
                "Refused: no source URL, unattested or rejected text (exit 1)",
                "error",
                {"type": "null"},
                failure({"enum": list(_REFUSAL_CODES)}, 1, {"type": "object"}),
            ),
            outcome(
                "Usage error (exit 2)",
                "error",
                {"type": "null"},
                failure({"const": "USAGE_ERROR"}, 2, {"type": "object"}),
            ),
            outcome(
                "The fetcher could not run (exit 3)",
                "error",
                {"type": "null"},
                failure({"const": error_code_of_class(ProviderUnavailable)}, 3, {"type": "object"}),
            ),
        ],
        "$defs": definitions,
    }
