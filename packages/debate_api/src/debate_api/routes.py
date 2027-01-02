"""The pilot's routes: sign-in and the account (v1-e39-t05), the search pages (v1-e39-t06) and the
landscape pages (v1-e39-t17).

Each route parses its input, calls a use case in `debate_core.application.tub`, and renders or
answers. The gate in :mod:`debate_api.access` has already decided who may reach it and checked a
state-changing request's CSRF token, so a route reads the holder from `request.state.holder` and
never checks a session itself.

A state-changing route is a POST that `app.js` sends with `fetch`, and it answers JSON: a
`location` to go to next, or, through the app's error handlers, a `message` to show. The one exception is the
box that asks for a review, which also works without JavaScript (:mod:`debate_api.reviews`).

The search pages' handlers are in :mod:`debate_api.search_pages`; every one is a `GET`. Download
(`v1-e39-t08`) is :mod:`debate_api.download`'s, a POST like the rest, answered with the file or JSON. The
landscape pages' handlers are in :mod:`debate_api.landscape_pages`, every one a `GET` for any session. Web
cutting's are in :mod:`debate_api.cutting`, :mod:`debate_api.cut_pages` (`v1-e42-t04`) and
:mod:`debate_api.cite_form` (`v1-e42-t27`), open only on a function that was given its settings, and only to
an account given cutting. The coach's pages of students' cuts are :mod:`debate_api.coach_cut_pages`'s
(`v1-e42-t23`), every one a `GET`. The counts of how the site is used, and the request the cart sends for one,
are :mod:`debate_api.usage_counts`'s (`v1-e42-t30`), and debaters' feature requests are
:mod:`debate_api.feature_requests`'s (`v1-e42-t31`). Their reviews of the site, which the search page asks for
now and then, are :mod:`debate_api.reviews`'s (`v1-e42-t32`).
"""

from __future__ import annotations

from typing import Final, cast
from urllib.parse import parse_qs

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from debate_api.access import Access, RouteAccess
from debate_api.cite_form import fill_in_cite
from debate_api.coach_cut_pages import (
    debater_cuts_page,
    debaters_page,
    give_cutting_back,
    spending_page,
    stop_cutting,
    student_cut_page,
)
from debate_api.cookies import ALL_COOKIES, ENROLMENT_COOKIE, SESSION_COOKIE, SIGN_IN_COOKIE
from debate_api.cut_pages import cut_card_copy, cut_card_file, cut_form, cut_job_page
from debate_api.cutting import cut_status, remove_cut, start_cut
from debate_api.download import card_download
from debate_api.feature_requests import (
    delete_request,
    mark_request_done,
    request_form,
    request_was_sent,
    requests_page,
    send_request,
)
from debate_api.landscape_pages import (
    landscape_caselists,
    landscape_position,
    landscape_position_page,
    landscape_report,
    landscape_report_argument,
    landscape_report_part,
    landscape_school,
    landscape_school_view,
    landscape_team,
)
from debate_api.pages import IMMUTABLE, qr_code_svg
from debate_api.reviews import (
    delete_review,
    not_now,
    not_now_without_script,
    review_was_sent,
    send_review,
    send_review_without_script,
)
from debate_api.search_pages import card_copy, card_page, search_page
from debate_api.state import pilot_state
from debate_api.usage_counts import cart_added, count_sign_in, usage_page
from debate_core.application.tub.sessions import PendingEnrolment, Session
from debate_core.application.tub.sign_in import EnrolmentRequired, SignInRefusal, SignInRefused

__all__ = ["ACCOUNT_NOTICES", "ROUTE_ACCESS", "register_routes"]

ROUTE_ACCESS: Final = {
    "/healthz": Access.PUBLIC,
    "/static/{digest}/{name}": Access.PUBLIC,
    "/auth/callback": Access.PUBLIC,
    "/signed-out": Access.PUBLIC,
    "/auth/sign-out": Access.ENROLMENT,
    "/account/authenticator": Access.PENDING_ENROLMENT,
    "/": Access.SIGNED_IN,
    "/search": Access.SIGNED_IN,
    "/cards/{caselist}/{cluster_id}": Access.SIGNED_IN,
    "/cards/{caselist}/{cluster_id}/copy": Access.SIGNED_IN,
    "/download": Access.SIGNED_IN,
    "/cart/added": Access.SIGNED_IN,
    "/account": Access.SIGNED_IN,
    "/account/email": Access.SIGNED_IN,
    "/account/email/verify": Access.SIGNED_IN,
    "/account/email/remove": Access.SIGNED_IN,
    "/feature-request": Access.SIGNED_IN,
    "/feature-request/sent": Access.SIGNED_IN,
    "/review": Access.SIGNED_IN,
    "/review/not-now": Access.SIGNED_IN,
    "/review/sent": Access.SIGNED_IN,
    "/landscape": Access.SIGNED_IN,
    "/landscape/{caselist}": Access.SIGNED_IN,
    "/landscape/{caselist}/report/{part}": Access.SIGNED_IN,
    "/landscape/{caselist}/report/{part}/{position_id}": Access.SIGNED_IN,
    "/landscape/{caselist}/schools": Access.SIGNED_IN,
    "/landscape/{caselist}/schools/{school}": Access.SIGNED_IN,
    "/landscape/{caselist}/schools/{school}/{team}": Access.SIGNED_IN,
    "/landscape/{caselist}/positions/{position_id}": Access.SIGNED_IN,
    "/landscape/{caselist}/positions/{position_id}/{number}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/report/{part}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/report/{part}/{position_id}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/schools": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/schools/{school}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/schools/{school}/{team}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/positions/{position_id}": Access.SIGNED_IN,
    "/landscape/{caselist}/topics/{topic}/positions/{position_id}/{number}": Access.SIGNED_IN,
    "/coach": Access.COACH,
    "/coach/cuts": Access.COACH,
    "/coach/cuts/{job_id}": Access.COACH,
    "/coach/cuts/{job_id}/stop": Access.COACH,
    "/coach/cuts/{job_id}/give-back": Access.COACH,
    "/coach/debaters/{account}": Access.COACH,
    "/coach/spending": Access.COACH,
    "/coach/usage": Access.COACH,
    "/coach/requests": Access.COACH,
    "/coach/requests/{key}/done": Access.COACH,
    "/coach/requests/{key}/delete": Access.COACH,
    "/coach/reviews/{key}/delete": Access.COACH,
    "/cut": Access.CUTTING,
    "/cut/{job_id}": Access.CUTTING,
    "/cut/{job_id}/status": Access.CUTTING,
    "/cut/{job_id}/copy": Access.CUTTING,
    "/cut/{job_id}/card.docx": Access.CUTTING,
    "/cut/{job_id}/cite": Access.CUTTING,
    "/cut/{job_id}/delete": Access.CUTTING,
}
"""Every route's path and the access it needs. A route added without an entry here needs a session."""

ACCOUNT_NOTICES: Final = {
    "email-sent": "We sent a code to that address. Enter it below to confirm it.",
    "email-confirmed": "Your backup email is confirmed. When you sign in you can choose a code sent to it.",
    "email-removed": "Your backup email is removed.",
}
"""The account page's notices, chosen by a fixed key: the page never repeats what a URL says."""

_FORM_FIELDS_LIMIT: Final = 8


def register_routes(app: FastAPI, routes: RouteAccess) -> None:
    """Attach every route to `app`, and record the access each needs from :data:`ROUTE_ACCESS`."""
    app.add_api_route("/healthz", healthz, methods=["GET"], include_in_schema=False)
    app.add_api_route("/static/{digest}/{name}", static_asset, methods=["GET"], include_in_schema=False)
    app.add_api_route("/auth/callback", callback, methods=["GET"], include_in_schema=False)
    app.add_api_route("/signed-out", signed_out, methods=["GET"], include_in_schema=False)
    app.add_api_route("/auth/sign-out", sign_out, methods=["POST"], include_in_schema=False)
    app.add_api_route("/account/authenticator", authenticator_page, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/account/authenticator", confirm_authenticator, methods=["POST"], include_in_schema=False
    )
    app.add_api_route("/", search_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/search", search_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cards/{caselist}/{cluster_id}", card_page, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/cards/{caselist}/{cluster_id}/copy", card_copy, methods=["GET"], include_in_schema=False
    )
    app.add_api_route("/download", card_download, methods=["POST"], include_in_schema=False)
    app.add_api_route("/cart/added", cart_added, methods=["POST"], include_in_schema=False)
    app.add_api_route("/account", account, methods=["GET"], include_in_schema=False)
    app.add_api_route("/account/email", add_email, methods=["POST"], include_in_schema=False)
    app.add_api_route("/account/email/verify", confirm_email, methods=["POST"], include_in_schema=False)
    app.add_api_route("/account/email/remove", remove_email, methods=["POST"], include_in_schema=False)
    app.add_api_route("/feature-request", request_form, methods=["GET"], include_in_schema=False)
    app.add_api_route("/feature-request", send_request, methods=["POST"], include_in_schema=False)
    app.add_api_route("/feature-request/sent", request_was_sent, methods=["GET"], include_in_schema=False)
    app.add_api_route("/review", send_review, methods=["POST"], include_in_schema=False)
    app.add_api_route("/review", send_review_without_script, methods=["GET"], include_in_schema=False)
    app.add_api_route("/review/not-now", not_now, methods=["POST"], include_in_schema=False)
    app.add_api_route("/review/not-now", not_now_without_script, methods=["GET"], include_in_schema=False)
    app.add_api_route("/review/sent", review_was_sent, methods=["GET"], include_in_schema=False)
    app.add_api_route("/landscape", landscape_caselists, methods=["GET"], include_in_schema=False)
    app.add_api_route("/landscape/{caselist}", landscape_report, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/landscape/{caselist}/report/{part}", landscape_report_part, methods=["GET"], include_in_schema=False
    )
    app.add_api_route(
        "/landscape/{caselist}/report/{part}/{position_id}",
        landscape_report_argument,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/schools", landscape_school_view, methods=["GET"], include_in_schema=False
    )
    app.add_api_route(
        "/landscape/{caselist}/schools/{school}", landscape_school, methods=["GET"], include_in_schema=False
    )
    app.add_api_route(
        "/landscape/{caselist}/schools/{school}/{team}",
        landscape_team,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/positions/{position_id}",
        landscape_position,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/positions/{position_id}/{number}",
        landscape_position_page,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}",
        landscape_report,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/report/{part}",
        landscape_report_part,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/report/{part}/{position_id}",
        landscape_report_argument,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/schools",
        landscape_school_view,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/schools/{school}",
        landscape_school,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/schools/{school}/{team}",
        landscape_team,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/positions/{position_id}",
        landscape_position,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route(
        "/landscape/{caselist}/topics/{topic}/positions/{position_id}/{number}",
        landscape_position_page,
        methods=["GET"],
        include_in_schema=False,
    )
    app.add_api_route("/coach", coach, methods=["GET"], include_in_schema=False)
    app.add_api_route("/coach/cuts", debaters_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/coach/cuts/{job_id}", student_cut_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/coach/cuts/{job_id}/stop", stop_cutting, methods=["POST"], include_in_schema=False)
    app.add_api_route(
        "/coach/cuts/{job_id}/give-back", give_cutting_back, methods=["POST"], include_in_schema=False
    )
    app.add_api_route(
        "/coach/debaters/{account}", debater_cuts_page, methods=["GET"], include_in_schema=False
    )
    app.add_api_route("/coach/spending", spending_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/coach/usage", usage_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/coach/requests", requests_page, methods=["GET"], include_in_schema=False)
    app.add_api_route(
        "/coach/requests/{key}/done", mark_request_done, methods=["POST"], include_in_schema=False
    )
    app.add_api_route(
        "/coach/requests/{key}/delete", delete_request, methods=["POST"], include_in_schema=False
    )
    app.add_api_route("/coach/reviews/{key}/delete", delete_review, methods=["POST"], include_in_schema=False)
    app.add_api_route("/cut", cut_form, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cut", start_cut, methods=["POST"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}", cut_job_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}/status", cut_status, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}/copy", cut_card_copy, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}/card.docx", cut_card_file, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}/cite", fill_in_cite, methods=["POST"], include_in_schema=False)
    app.add_api_route("/cut/{job_id}/delete", remove_cut, methods=["POST"], include_in_schema=False)
    for path, access in ROUTE_ACCESS.items():
        routes.register(path, access)


def _holder(request: Request) -> Session | PendingEnrolment:
    return cast(Session | PendingEnrolment, request.state.holder)


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)


def _enrolment(request: Request) -> PendingEnrolment:
    return cast(PendingEnrolment, request.state.holder)


async def _form(request: Request) -> dict[str, str]:
    """The urlencoded body `app.js` sent: the first value of each field, at most a handful of fields."""
    fields = parse_qs((await request.body()).decode("utf-8", "replace"), max_num_fields=_FORM_FIELDS_LIMIT)
    return {name: values[0] for name, values in fields.items() if values}


def _go(location: str) -> JSONResponse:
    return JSONResponse({"location": location})


# --------------------------------------------------------------------------------------------
# Session-free
# --------------------------------------------------------------------------------------------


async def healthz() -> JSONResponse:
    """The Lambda Web Adapter's readiness check, and the deploy script's check through CloudFront."""
    return JSONResponse({"status": "ok"})


async def static_asset(digest: str, name: str, request: Request) -> Response:
    """A script, a stylesheet or the logo, at its content-hashed path; any other path is not found."""
    for asset in pilot_state(request).static_assets:
        if (asset.name, asset.digest) == (name, digest):
            return Response(asset.content, media_type=asset.media_type, headers={"Cache-Control": IMMUTABLE})
    return Response(status_code=404, headers={"Cache-Control": "private, no-store"})


def callback(request: Request) -> Response:
    """Managed login's answer: a session, the authenticator page, or a page saying it did not finish."""
    state = pilot_state(request)
    try:
        outcome = state.services.sign_in.complete(
            transaction=state.transaction_in(request),
            state=request.query_params.get("state"),
            code=request.query_params.get("code"),
            provider_error=request.query_params.get("error"),
        )
    except SignInRefused as refused:
        response: Response = state.renderer.render(
            "sign_in_failed.html", status_code=400, message=_why(refused)
        )
        state.clear(response, SIGN_IN_COOKIE)
        return response
    if isinstance(outcome, EnrolmentRequired):
        response = RedirectResponse("/account/authenticator", status_code=303)
        state.write_enrolment(response, outcome.enrolment)
        state.clear(response, SIGN_IN_COOKIE, SESSION_COOKIE)
        return response
    count_sign_in(request, outcome.session)
    response = RedirectResponse(outcome.return_to, status_code=303)
    state.write_session(response, outcome.session)
    state.clear(response, SIGN_IN_COOKIE, ENROLMENT_COOKIE)
    return response


def _why(refused: SignInRefused) -> str:
    if refused.refusal in {SignInRefusal.NO_TRANSACTION, SignInRefusal.TOO_SLOW}:
        return "The sign-in took too long, or was started in another tab or browser."
    if refused.refusal is SignInRefusal.NO_ROLE:
        return "Your account is not set up for the search yet. Ask your coach."
    return "Something about the sign-in did not check out, so you were not signed in."


def signed_out(request: Request) -> HTMLResponse:
    """Where managed login's `/logout` returns to. Clears every pilot cookie again, in case."""
    state = pilot_state(request)
    response = state.renderer.render("signed_out.html")
    state.clear(response, *ALL_COOKIES)
    return response


# --------------------------------------------------------------------------------------------
# A session or a pending enrolment
# --------------------------------------------------------------------------------------------


async def sign_out(request: Request) -> JSONResponse:
    """Revoke the refresh token, clear every cookie, and go through managed login's `/logout`."""
    state = pilot_state(request)
    logout_url = await run_in_threadpool(state.services.sign_in.sign_out, _holder(request).refresh_token)
    response = _go(logout_url)
    state.clear(response, *ALL_COOKIES)
    request.state.cookies_written = True
    return response


def authenticator_page(request: Request) -> HTMLResponse:
    """A pending enrolment's QR page. The gate sends a full session to `/account` (PM ruling (d))."""
    state = pilot_state(request)
    enrolment = _enrolment(request)
    authenticator = state.services.account_page.begin_authenticator(enrolment)
    secret = authenticator.secret.reveal()
    return state.renderer.render(
        "authenticator.html",
        holder=enrolment,
        qr_svg=qr_code_svg(authenticator.uri),
        secret_groups=" ".join(secret[index : index + 4] for index in range(0, len(secret), 4)),
    )


async def confirm_authenticator(request: Request) -> JSONResponse:
    """Confirm the new authenticator; the pending enrolment becomes a session."""
    state = pilot_state(request)
    enrolment = _enrolment(request)
    code = (await _form(request)).get("code", "")
    groups = await run_in_threadpool(state.services.account_page.confirm_authenticator, enrolment, code)
    session = state.services.sign_in.finish_enrolment(enrolment, groups=groups)
    await run_in_threadpool(count_sign_in, request, session)
    response = _go(enrolment.return_to)
    state.write_session(response, session)
    state.clear(response, ENROLMENT_COOKIE)
    request.state.cookies_written = True
    return response


# --------------------------------------------------------------------------------------------
# A session
# --------------------------------------------------------------------------------------------


def coach(request: Request) -> HTMLResponse:
    state = pilot_state(request)
    return state.renderer.render(
        "coach.html",
        holder=_session(request),
        environment=state.services.configuration.environment,
        cutting_open=state.services.cutting is not None,
        usage_open=state.services.usage is not None,
        requests_open=state.services.requests is not None,
        reviews_open=state.services.reviews is not None,
    )


def account(request: Request) -> HTMLResponse:
    session = _session(request)
    state = pilot_state(request)
    view = state.services.account_page.view(session)
    notice = ACCOUNT_NOTICES.get(request.query_params.get("done", ""))
    return state.renderer.render("account.html", holder=session, account=view, notice=notice)


async def add_email(request: Request) -> JSONResponse:
    email = (await _form(request)).get("email", "")
    await run_in_threadpool(
        pilot_state(request).services.account_page.add_backup_email, _session(request), email
    )
    return _go("/account?done=email-sent")


async def confirm_email(request: Request) -> JSONResponse:
    code = (await _form(request)).get("code", "")
    await run_in_threadpool(
        pilot_state(request).services.account_page.confirm_backup_email, _session(request), code
    )
    return _go("/account?done=email-confirmed")


async def remove_email(request: Request) -> JSONResponse:
    await run_in_threadpool(pilot_state(request).services.account_page.remove_backup_email, _session(request))
    return _go("/account?done=email-removed")
