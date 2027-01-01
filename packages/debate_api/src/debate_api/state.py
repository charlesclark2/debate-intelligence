"""What the app is built with, and the cookie reads and writes every part of it shares.

:class:`PilotServices` is what a composition root hands :func:`debate_api.app.create_app`: the
configuration, the cookie keys, the two sign-in use cases, the search index holder (`v1-e39-t06`),
the access audit (`v1-e39-t07`), the card download (`v1-e39-t08`), the landscape bundles
(`v1-e39-t17`), each camp's OpenEv word for the card page's camp link (`v1-e39-t28`), the clock, and
the backfile seasons' indexes (`v1-e39-t18`), none unless the composition root offers some, and web
cutting (`v1-e42-t02`), None on a function that was not given its table, bucket and worker, and the counts of
how the site is used (`v1-e42-t30`), None on one that was not given theirs, and debaters' feature requests
(`v1-e42-t31`), None on one that was not told it may keep them, and their reviews of the site (`v1-e42-t32`),
None on one that was not told that.
`debate_api.container` builds it from the function's environment; a test builds it from fakes.
:class:`PilotState` adds what the app derives from it once, and lives on `app.state.pilot` for the
gate and the routes.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, cast

from fastapi import Request, Response

from debate_api.configuration import CookieKeys, PilotConfiguration
from debate_api.cookies import (
    ENROLMENT_COOKIE,
    SESSION_COOKIE,
    SIGN_IN_COOKIE,
    CookieSealer,
    enrolment_from_payload,
    enrolment_payload,
    session_from_payload,
    session_payload,
    transaction_from_payload,
    transaction_payload,
)
from debate_api.landscape_markdown import RenderedBundle
from debate_api.pages import PageRenderer, StaticAsset
from debate_core.application.card_download import CardDownloadService
from debate_core.application.search_index_holder import SearchIndexHolder
from debate_core.application.season_indexes import SeasonIndexes
from debate_core.application.tub.access_audit import AccessAuditService
from debate_core.application.tub.account_page import AccountPageService
from debate_core.application.tub.landscape_pages import LandscapeShelf
from debate_core.application.tub.request_pages import CoachsRequests, RequestSending
from debate_core.application.tub.review_asking import ReviewAsking
from debate_core.application.tub.review_pages import CoachsReviews, ReviewAnswering
from debate_core.application.tub.sessions import (
    ENROLMENT_LIFETIME,
    SESSION_ABSOLUTE_LIFETIME,
    SIGN_IN_TRANSACTION_LIFETIME,
    PendingEnrolment,
    Session,
    SignInTransaction,
)
from debate_core.application.tub.sign_in import SignInService
from debate_core.application.tub.usage_counting import UsageCounting
from debate_core.application.tub.usage_page import SiteUsage

if TYPE_CHECKING:
    from debate_api.cutting import Cutting

__all__ = [
    "PilotServices",
    "PilotState",
    "RequestServices",
    "ReviewServices",
    "UsageServices",
    "pilot_state",
]


@dataclass(frozen=True, slots=True)
class UsageServices:
    """What counts how the site is used, and what shows the coach the counts (`v1-e42-t30`)."""

    counting: UsageCounting
    page: SiteUsage


@dataclass(frozen=True, slots=True)
class RequestServices:
    """What sends a debater's feature request, and what gives a coach them all (`v1-e42-t31`)."""

    sending: RequestSending
    coachs: CoachsRequests


@dataclass(frozen=True, slots=True)
class ReviewServices:
    """What asks a debater to review the site, what takes the answer, and what gives a coach them all
    (`v1-e42-t32`)."""

    asking: ReviewAsking
    answering: ReviewAnswering
    coachs: CoachsReviews


@dataclass(frozen=True, slots=True)
class PilotServices:
    configuration: PilotConfiguration
    cookie_keys: CookieKeys
    sign_in: SignInService
    account_page: AccountPageService
    search_index: SearchIndexHolder
    access_audit: AccessAuditService
    card_download: CardDownloadService
    landscape: LandscapeShelf[RenderedBundle]
    openev_camp_words: Mapping[str, str]
    """The alias table's `openev` section: a canonical camp to OpenEv's word for its page."""
    landscape_topic_names: Callable[[], Mapping[str, str]]
    """What the landscape pages call each topic, by its id: read when first asked for, then kept."""
    clock: Callable[[], datetime]
    seasons: SeasonIndexes = field(default_factory=SeasonIndexes.none)
    """The backfile seasons' own indexes, one held at a time; `search_index` never reaches them."""
    cutting: Cutting | None = None
    """Web cutting, or None while it is closed: then no path under `/cut` exists for anyone."""
    usage: UsageServices | None = None
    """None on a function that was given no table to count in: it counts nothing and says nothing of it."""
    requests: RequestServices | None = None
    """None on a function that was not told it may keep feature requests: then no page of theirs exists."""
    reviews: ReviewServices | None = None
    """None on a function that was not told it may keep reviews of the site: then nobody is asked for one."""


@dataclass(frozen=True, slots=True)
class PilotState:
    services: PilotServices
    sealer: CookieSealer
    renderer: PageRenderer
    app_script: StaticAsset
    app_stylesheet: StaticAsset
    cut_script: StaticAsset
    cut_stylesheet: StaticAsset
    logo: StaticAsset

    @property
    def static_assets(self) -> tuple[StaticAsset, ...]:
        """Every file under `/static/`: every page's script, stylesheet and logo, and the cut pages' own."""
        return (self.app_script, self.app_stylesheet, self.cut_script, self.cut_stylesheet, self.logo)

    @property
    def public_origin(self) -> str:
        return self.services.configuration.public_origin

    # Reading --------------------------------------------------------------------------------

    def session_in(self, request: Request) -> Session | None:
        return session_from_payload(self.sealer.open(SESSION_COOKIE, request.cookies.get(SESSION_COOKIE)))

    def enrolment_in(self, request: Request) -> PendingEnrolment | None:
        return enrolment_from_payload(
            self.sealer.open(ENROLMENT_COOKIE, request.cookies.get(ENROLMENT_COOKIE))
        )

    def transaction_in(self, request: Request) -> SignInTransaction | None:
        return transaction_from_payload(self.sealer.open(SIGN_IN_COOKIE, request.cookies.get(SIGN_IN_COOKIE)))

    # Writing --------------------------------------------------------------------------------

    def write_session(self, response: Response, session: Session) -> None:
        remaining = session.started_at + SESSION_ABSOLUTE_LIFETIME - self.services.clock()
        self._write(
            response, SESSION_COOKIE, self.sealer.seal(SESSION_COOKIE, session_payload(session)), remaining
        )

    def write_enrolment(self, response: Response, enrolment: PendingEnrolment) -> None:
        remaining = enrolment.started_at + ENROLMENT_LIFETIME - self.services.clock()
        sealed = self.sealer.seal(ENROLMENT_COOKIE, enrolment_payload(enrolment))
        self._write(response, ENROLMENT_COOKIE, sealed, remaining)

    def write_transaction(self, response: Response, transaction: SignInTransaction) -> None:
        sealed = self.sealer.seal(SIGN_IN_COOKIE, transaction_payload(transaction))
        self._write(response, SIGN_IN_COOKIE, sealed, SIGN_IN_TRANSACTION_LIFETIME)

    @staticmethod
    def clear(response: Response, *names: str) -> None:
        for name in names:
            response.delete_cookie(name, path="/", secure=True, httponly=True, samesite="lax")

    @staticmethod
    def _write(response: Response, name: str, value: str, lifetime: timedelta) -> None:
        seconds = max(1, int(lifetime.total_seconds()))
        response.set_cookie(
            name, value, max_age=seconds, path="/", secure=True, httponly=True, samesite="lax"
        )


def pilot_state(request: Request) -> PilotState:
    """The app's :class:`PilotState`, as :func:`debate_api.app.create_app` stored it."""
    return cast(PilotState, request.app.state.pilot)
