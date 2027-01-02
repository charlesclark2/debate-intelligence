"""The audit record every account change and every access is written as (ADR-0019 (e) 3).

One JSON object per event, holding the format version, the time, the action, the actor's pool
subject and role, and the subject of the account it changed, the cards it reached, or a count.
Nothing else: never a username, an email address, a password, a code, a token, a query, a URL, an
IP address, a school, a team code or a word of evidence (gate item 4). Every field is an
identifier, a role, a time or a number, and a card is named only as `<caselist>/<cluster id>`,
which :class:`AuditRecord` checks, so no field can carry text. A pool subject is an
opaque identifier Cognito assigns; it says which account without naming anyone, and it stops
meaning anything once the account is removed.

The coach's `tub users` commands run on the coach's Mac under the `TubAccounts` permission set, not
as a pool user, so their records carry the role `coach` and no actor subject. The pilot's own
records, of a change on the account page and of a session it ended, carry the student's subject as
the actor.

`session-ended-no-second-factor` is the pilot's own: revalidation ended a session because its
account no longer had a second factor it may sign in with (PM ruling, 2026-10-20).

## Access records (`v1-e39-t07`, the PM's rulings of 2026-10-22)

* `card-viewed` and `card-copied`: one card each, written by the card page and Copy card before the
  card goes out. A record that cannot be written stops the card (:mod:`debate_core.application.tub.
  access_audit`).
* `cards-downloaded`: up to :data:`MAX_DOWNLOAD_CARDS` cards, defined here for `v1-e39-t08`'s
  download, under the same rule.
* `searched`: one per search, its first page only, with `count` the number of results on that
  page and no card. Searches are counted, never recorded with their words (ADR-0019 (e) 3): there
  is no field a query, a filter or a cursor could go into, and the cards a search found are not
  named, since they would say what it was about.

## The landscape pages (`v1-e39-t17`, gate item 11)

* `landscape-viewed`: one per landscape page view, written before the page goes out, under the card
  page's rule. It names the page's kind (:class:`~debate_core.domain.landscape_pages.LandscapePage`)
  and, for every page but the list of caselists, the bundle's caselist and snapshot. It never says
  which school or which position a page was: the kind is all a record holds of where a member was
  (the PM's ruling of 2026-10-25), as a search record holds none of its words.

## Cuts (`v1-e42-t02`, the PM's ruling of 2026-12-22, Q12)

* `cut-requested`: written by the tub when a student asks for a card, before the worker is started. A
  cut whose record cannot be written is not started. A coach's record says `cut_past_limit` when they chose
  the cut past their own daily or hourly limit (`v1-e42-t18`). Any other says nothing of it, and so does one
  from before that.
* `cut-finished`: written by the cut worker when its job ends, with `DONE` or the failure's code, and the
  cost in millionths of a dollar or `cut_cost_unknown`.
* `cut-copied` and `cut-downloaded` (`v1-e42-t04`, the PM's ruling of 2026-12-26): written by the tub before a
  student's own card goes to their clipboard or its Word file to them, with the job's outcome and cost as
  `cut-finished` has them. A record that cannot be written stops the card, as `card-copied` does.

* `card-cutting-allowed` and `card-cutting-withdrawn` (`v1-e42-t09`): the coach gave one account cutting, or
  took it back, with the account's subject.
* `cutting-turned-on` and `cutting-turned-off` (`v1-e42-t09`): the coach's switch, which is every account's,
  so the record names none.
* `student-cutting-stopped` and `student-cutting-given-back` (`v1-e42-t24`): a coach stopped one student's
  cutting on the site, or ended that stop. Each names the coach's account and the student's, by their opaque
  ids, and no cut. A stop ended on the coach's command line has no actor subject, as its other commands have
  none.

The four records of a cut name the job by its id and say whether it was asked with a sentence or a link.
No record has a field the sentence, the link, a title or a word of the card could go into.

## The coach's view of students' cuts (`v1-e42-t23`, the coach's decision of 2026-12-27)

* `student-cuts-listed`: a coach opened the list of what students cut: since `v1-e42-t28` the list of the
  students, and before it a page of all their cuts. It holds the coach's subject and nothing of the list.
* `one-students-cuts-listed` (`v1-e42-t28`): a coach opened a page of one student's cuts. It names that
  student's account by its opaque id, and no cut.
* `student-cut-viewed`: a coach opened one student's cut. It names the job by its id, and not whose it is.
* `cut-spending-viewed` (`v1-e42-t29`): a coach opened the month's spending, with each student's cuts and
  dollars. It holds the coach's subject, and no figure and no other account.
* `usage-counts-viewed` (`v1-e42-t30`): a coach opened the counts of how each student uses the site. It holds
  the coach's subject, and no count and no other account.

Each is written before the page goes out, and one that cannot be written stops the page. None can be built for
anyone but a coach.

## Debaters' feature requests (`v1-e42-t31`)

* `feature-requests-viewed`: a coach opened the list. It holds the coach's subject, and nothing of the list.
* `feature-request-marked-done` and `feature-request-deleted`: a coach did that to one, which is named by its
  random id, and not whose it is or what it says.

Each is written before the page goes out or anything is changed, and one that cannot be written stops that.
None can be built for anyone but a coach. A debater's sending is not recorded.

## Debaters' reviews of the site (`v1-e42-t32`)

* `reviews-viewed`: a coach opened the list. It holds the coach's subject, and nothing of the list.
* `review-deleted`: a coach deleted one, which is named by its random id, and not whose it is or what it says.

The same rules hold for both. That a debater was asked, answered or said "Not now" is not recorded.

`docs/data/tub-audit-record.schema.json` is this shape as a JSON Schema; a test holds the two
together.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
from typing import Final

from debate_core.application.tub.identity import Role
from debate_core.domain.caselist import CASELIST_SLUG_PATTERN
from debate_core.domain.file_recipe import RECIPE_STORE_PATTERN
from debate_core.domain.landscape_pages import LandscapePage

__all__ = [
    "ACCOUNT_SUBJECT_PATTERN",
    "AUDIT_FORMAT_VERSION",
    "CARD_REFERENCE_PATTERN",
    "CUT_JOB_ID_PATTERN",
    "CUT_OUTCOME_PATTERN",
    "FEATURE_REQUEST_ID_PATTERN",
    "MAX_DOWNLOAD_CARDS",
    "REVIEW_ID_PATTERN",
    "AuditAction",
    "AuditRecord",
    "card_reference",
]

AUDIT_FORMAT_VERSION: Final = 1
"""Raised when a field's meaning changes, so a reader of a 400-day-old record knows which it is.

Still 1 after `v1-e39-t07`, which adds actions and the `cards` field, and after `v1-e39-t17`, which adds
`landscape-viewed` and its `caselist`, `snapshot` and `page`: neither changes a field's meaning."""

CARD_REFERENCE_PATTERN: Final = "^" + RECIPE_STORE_PATTERN.strip("^$") + "/[0-9a-f]{64}$"
"""`hsld26/<64 hex>`: a card as the pilot addresses it, the store and the cluster id in it."""

CUT_JOB_ID_PATTERN: Final = "^[0-9a-f]{32}$"
"""A cut job's id (`v1-e42-t02`): a hash, which says nothing of what was asked."""

CUT_OUTCOME_PATTERN: Final = "^[A-Z][A-Z_]{1,39}$"
"""How a cut ended: `DONE` for a card, also one with a gap in its cite, or the failure's code."""

FEATURE_REQUEST_ID_PATTERN: Final = "^[0-9a-f]{32}$"
"""A feature request's random id (`v1-e42-t31`), without the moment it was sent."""

REVIEW_ID_PATTERN: Final = "^[0-9a-f]{32}$"
"""A review's random id (`v1-e42-t32`), in the same way."""

ACCOUNT_SUBJECT_PATTERN: Final = "^[0-9A-Za-z-]{1,128}$"
"""A pool subject: the opaque id Cognito gives an account."""

MAX_DOWNLOAD_CARDS: Final = 30
"""The most cards one download holds (ADR-0019 (d), the download cart)."""

_CARD_REFERENCE: Final = re.compile(CARD_REFERENCE_PATTERN)
_CASELIST: Final = re.compile(CASELIST_SLUG_PATTERN)


def card_reference(caselist: str, cluster_id: str) -> str:
    """A card as a record names it, `<caselist>/<cluster id>`, or :class:`ValueError`."""
    reference = f"{caselist}/{cluster_id}"
    if _CARD_REFERENCE.match(reference) is None:
        raise ValueError("a card is named by its store and its 64-character cluster id")
    return reference


class AuditAction(StrEnum):
    """What happened. The coach's commands, the student's own changes, then the pilot's own."""

    ACCOUNT_ADDED = "account-added"
    ACCOUNTS_LISTED = "accounts-listed"
    ACCOUNT_RESET = "account-reset"
    ACCOUNT_DISABLED = "account-disabled"
    ACCOUNT_ENABLED = "account-enabled"
    ACCOUNT_REMOVED = "account-removed"
    EMAIL_SECOND_FACTOR_ALLOWED = "email-second-factor-allowed"
    EMAIL_SECOND_FACTOR_WITHDRAWN = "email-second-factor-withdrawn"
    CARD_CUTTING_ALLOWED = "card-cutting-allowed"
    CARD_CUTTING_WITHDRAWN = "card-cutting-withdrawn"
    CUTTING_TURNED_ON = "cutting-turned-on"
    CUTTING_TURNED_OFF = "cutting-turned-off"
    BACKUP_EMAIL_ADDED = "backup-email-added"
    BACKUP_EMAIL_REMOVED = "backup-email-removed"
    AUTHENTICATOR_REGISTERED = "authenticator-registered"
    SESSION_ENDED_NO_SECOND_FACTOR = "session-ended-no-second-factor"
    SEARCHED = "searched"
    CARD_VIEWED = "card-viewed"
    CARD_COPIED = "card-copied"
    CARDS_DOWNLOADED = "cards-downloaded"
    LANDSCAPE_VIEWED = "landscape-viewed"
    CUT_REQUESTED = "cut-requested"
    CUT_FINISHED = "cut-finished"
    CUT_COPIED = "cut-copied"
    CUT_DOWNLOADED = "cut-downloaded"
    STUDENT_CUTS_LISTED = "student-cuts-listed"
    STUDENT_CUT_VIEWED = "student-cut-viewed"
    ONE_STUDENTS_CUTS_LISTED = "one-students-cuts-listed"
    CUT_SPENDING_VIEWED = "cut-spending-viewed"
    USAGE_COUNTS_VIEWED = "usage-counts-viewed"
    STUDENT_CUTTING_STOPPED = "student-cutting-stopped"
    STUDENT_CUTTING_GIVEN_BACK = "student-cutting-given-back"
    FEATURE_REQUESTS_VIEWED = "feature-requests-viewed"
    FEATURE_REQUEST_MARKED_DONE = "feature-request-marked-done"
    FEATURE_REQUEST_DELETED = "feature-request-deleted"
    REVIEWS_VIEWED = "reviews-viewed"
    REVIEW_DELETED = "review-deleted"


_ONE_CARD: Final = frozenset({AuditAction.CARD_VIEWED, AuditAction.CARD_COPIED})
_CUTS: Final = frozenset(
    {
        AuditAction.CUT_REQUESTED,
        AuditAction.CUT_FINISHED,
        AuditAction.CUT_COPIED,
        AuditAction.CUT_DOWNLOADED,
    }
)
_COACHS_VIEWS: Final = frozenset(
    {
        AuditAction.STUDENT_CUTS_LISTED,
        AuditAction.ONE_STUDENTS_CUTS_LISTED,
        AuditAction.STUDENT_CUT_VIEWED,
        AuditAction.CUT_SPENDING_VIEWED,
        AuditAction.USAGE_COUNTS_VIEWED,
    }
)
_STOPS: Final = frozenset({AuditAction.STUDENT_CUTTING_STOPPED, AuditAction.STUDENT_CUTTING_GIVEN_BACK})
_ONE_REQUEST: Final = frozenset(
    {AuditAction.FEATURE_REQUEST_MARKED_DONE, AuditAction.FEATURE_REQUEST_DELETED}
)
_JOB_ID: Final = re.compile(CUT_JOB_ID_PATTERN)
_OUTCOME: Final = re.compile(CUT_OUTCOME_PATTERN)
_SUBJECT: Final = re.compile(ACCOUNT_SUBJECT_PATTERN)
_REQUEST_ID: Final = re.compile(FEATURE_REQUEST_ID_PATTERN)
_REVIEW_ID: Final = re.compile(REVIEW_ID_PATTERN)


@dataclass(frozen=True, slots=True)
class AuditRecord:
    """One audit event. Every field is an identifier, a role, a time or a number."""

    time: datetime
    action: AuditAction
    actor_role: Role
    actor_subject: str | None = None
    """The pool subject of whoever acted, or `None` for the coach's command line."""
    account_subject: str | None = None
    """The pool subject of the account the action changed, when it changed one, or of the student whose cuts a
    coach listed."""
    count: int | None = None
    """How many: accounts in a listing, or results on a search's first page."""
    cards: tuple[str, ...] = ()
    """The cards an access reached, each as :func:`card_reference` names it."""
    caselist: str | None = None
    """The caselist of the landscape bundle a page showed."""
    snapshot: date | None = None
    """The snapshot of the landscape bundle a page showed."""
    page: LandscapePage | None = None
    """Which kind of landscape page was shown, never which school or position."""
    cut_job: str | None = None
    """The cut job's id."""
    cut_input: str | None = None
    """What a cut was asked with: `sentence` or `link`, never either's words."""
    cut_outcome: str | None = None
    """How a cut ended: `DONE`, or its failure's code."""
    cut_cost_microusd: int | None = None
    """What a finished cut cost, in millionths of a dollar. Absent when :attr:`cut_cost_unknown`."""
    cut_cost_unknown: bool = False
    """Whether a finished cut's cost could not be known: said outright, so it is never read as 0."""
    cut_past_limit: bool = False
    """Whether a coach chose the cut past their own daily or hourly limit (`v1-e42-t18`)."""
    feature_request: str | None = None
    """The random id of the feature request a coach marked or deleted."""
    review: str | None = None
    """The random id of the review a coach deleted."""

    def __post_init__(self) -> None:
        if self.count is not None and self.count < 0:
            raise ValueError("a count is never negative")
        for reference in self.cards:
            if _CARD_REFERENCE.match(reference) is None:
                raise ValueError("a card is named by its store and its 64-character cluster id")
        if self.action in _ONE_CARD and len(self.cards) != 1:
            raise ValueError(f"a {self.action.value} record names exactly one card")
        if self.action is AuditAction.CARDS_DOWNLOADED and not 1 <= len(self.cards) <= MAX_DOWNLOAD_CARDS:
            raise ValueError(f"a download holds 1 to {MAX_DOWNLOAD_CARDS} cards")
        if self.cards and self.action not in _ONE_CARD | {AuditAction.CARDS_DOWNLOADED}:
            raise ValueError(f"a {self.action.value} record names no card")
        if self.action is AuditAction.SEARCHED and (self.count is None or self.account_subject is not None):
            raise ValueError("a searched record carries its result count, and no account")
        if self.action in _STOPS:
            self._check_stop()
        self._check_feature_request()
        self._check_review()
        self._check_landscape_fields()
        self._check_cut_fields()

    def _check_stop(self) -> None:
        if self.actor_role is not Role.COACH:
            raise ValueError("only a coach stops a student's cutting or gives it back")
        if self.actor_subject is None and self.action is AuditAction.STUDENT_CUTTING_STOPPED:
            raise ValueError("a stop names the coach who made it")
        if self.account_subject is None or _SUBJECT.fullmatch(self.account_subject) is None:
            raise ValueError("a stop names the student's account by its opaque id")
        if self.count is not None:
            raise ValueError("a stop counts nothing")

    def _check_feature_request(self) -> None:
        if (self.feature_request is not None) is not (self.action in _ONE_REQUEST):
            raise ValueError("a change of one feature request names it, and no other record does")
        if self.action not in _ONE_REQUEST | {AuditAction.FEATURE_REQUESTS_VIEWED}:
            return
        if self.actor_role is not Role.COACH or self.actor_subject is None:
            raise ValueError(f"a {self.action.value} record names the coach")
        if self.feature_request is not None and _REQUEST_ID.fullmatch(self.feature_request) is None:
            raise ValueError("a feature request is named by its random id")
        if self.count is not None or self.account_subject is not None:
            raise ValueError("a feature request's record holds no count and no other account")

    def _check_review(self) -> None:
        if (self.review is not None) is not (self.action is AuditAction.REVIEW_DELETED):
            raise ValueError("a deleted review is named, and no other record names one")
        if self.action not in {AuditAction.REVIEWS_VIEWED, AuditAction.REVIEW_DELETED}:
            return
        if self.actor_role is not Role.COACH or self.actor_subject is None:
            raise ValueError(f"a {self.action.value} record names the coach")
        if self.review is not None and _REVIEW_ID.fullmatch(self.review) is None:
            raise ValueError("a review is named by its random id")
        if self.count is not None or self.account_subject is not None:
            raise ValueError("a review's record holds no count and no other account")

    def _check_cut_fields(self) -> None:
        if self.cut_past_limit and (
            self.action is not AuditAction.CUT_REQUESTED or self.actor_role is not Role.COACH
        ):
            raise ValueError("only a coach's request for a cut goes past a limit")
        finished = (self.cut_outcome, self.cut_cost_microusd)
        if self.action in _COACHS_VIEWS:
            self._check_coachs_view()
            return
        if self.action not in _CUTS:
            if (self.cut_job, self.cut_input, *finished) != (None,) * 4 or self.cut_cost_unknown:
                raise ValueError(f"a {self.action.value} record names no cut")
            return
        if self.cut_job is None or _JOB_ID.fullmatch(self.cut_job) is None:
            raise ValueError("a cut is named by its job id")
        if self.cut_input not in {"sentence", "link"}:
            raise ValueError("a cut was asked with a sentence or a link")
        if self.count is not None or self.account_subject is not None or self.actor_subject is None:
            raise ValueError("a cut's record names who asked for it, and no count or other account")
        if self.action is AuditAction.CUT_REQUESTED:
            if finished != (None, None) or self.cut_cost_unknown:
                raise ValueError("a cut that was only requested has no outcome or cost")
            return
        if self.cut_outcome is None or _OUTCOME.fullmatch(self.cut_outcome) is None:
            raise ValueError("a finished cut names its outcome's code")
        if (self.cut_cost_microusd is None) is not self.cut_cost_unknown:
            raise ValueError("a finished cut gives its cost, or says it is unknown")
        if self.cut_cost_microusd is not None and self.cut_cost_microusd < 0:
            raise ValueError("a cost is never negative")

    def _check_coachs_view(self) -> None:
        if self.actor_role is not Role.COACH or self.actor_subject is None:
            raise ValueError(f"a {self.action.value} record names the coach who opened it")
        others = (self.count, self.cut_input, self.cut_outcome, self.cut_cost_microusd)
        if others != (None,) * 4 or self.cut_cost_unknown:
            raise ValueError(f"a {self.action.value} record holds nothing of what was opened")
        if (self.cut_job is not None) is not (self.action is AuditAction.STUDENT_CUT_VIEWED):
            raise ValueError("a view of one cut names it, and a list names none")
        one_students = self.action is AuditAction.ONE_STUDENTS_CUTS_LISTED
        if (self.account_subject is not None) is not one_students:
            raise ValueError("a list of one student's cuts names their account, and no other view does")
        if self.account_subject is not None and _SUBJECT.fullmatch(self.account_subject) is None:
            raise ValueError("an account is named by its opaque id")
        if self.cut_job is not None and _JOB_ID.fullmatch(self.cut_job) is None:
            raise ValueError("a cut is named by its job id")

    def _check_landscape_fields(self) -> None:
        bundle = (self.caselist, self.snapshot)
        if self.action is not AuditAction.LANDSCAPE_VIEWED:
            if self.page is not None or bundle != (None, None):
                raise ValueError(f"a {self.action.value} record names no landscape page")
            return
        if self.page is None or self.count is not None or self.account_subject is not None:
            raise ValueError("a landscape-viewed record names its page kind, and no count or account")
        if self.page is LandscapePage.CASELISTS:
            if bundle != (None, None):
                raise ValueError("the list of caselists is no one bundle's page")
        elif self.snapshot is None or self.caselist is None or _CASELIST.match(self.caselist) is None:
            raise ValueError("a landscape page names its bundle's caselist and snapshot")

    def to_json(self) -> str:
        """The record as one line of JSON, keys sorted, with absent fields left out."""
        fields: dict[str, object] = {
            "format_version": AUDIT_FORMAT_VERSION,
            "time": self.time.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z"),
            "action": self.action.value,
            "actor_role": self.actor_role.value,
        }
        if self.actor_subject is not None:
            fields["actor_subject"] = self.actor_subject
        if self.account_subject is not None:
            fields["account_subject"] = self.account_subject
        if self.count is not None:
            fields["count"] = self.count
        if self.cards:
            fields["cards"] = list(self.cards)
        if self.caselist is not None:
            fields["caselist"] = self.caselist
        if self.snapshot is not None:
            fields["snapshot"] = self.snapshot.isoformat()
        if self.page is not None:
            fields["page"] = self.page.value
        for name in ("cut_job", "cut_input", "cut_outcome", "cut_cost_microusd"):
            value = getattr(self, name)
            if value is not None:
                fields[name] = value
        if self.cut_cost_unknown:
            fields["cut_cost_unknown"] = True
        if self.cut_past_limit:
            fields["cut_past_limit"] = True
        if self.feature_request is not None:
            fields["feature_request"] = self.feature_request
        if self.review is not None:
            fields["review"] = self.review
        return json.dumps(fields, sort_keys=True, separators=(",", ":"))
