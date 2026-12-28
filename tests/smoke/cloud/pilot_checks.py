"""The evidence search pilot's account-free checks, as validate-dev runs them against dev (`v1-e39-t10`,
and web cutting's, `v1-e42-t05`).

Each check takes an `httpx.Client` whose base URL is the pilot's own origin, sends a handful of
requests with no session and no cookie, and asserts on the answers. None signs in or
sends a secret: validate-dev holds no account and no TOTP seed for the pilot (the PM's
amendment of 2026-10-21). The signed-in journey is the operator's (`scripts/tub_dev_journey.py`).

What they hold, from what the pilot is built to answer:

* `/healthz` answers `{"status":"ok"}`, `private, no-store` (the deploy script's own check);
* a page asked for without a session is sent, `302`, to managed login's `/oauth2/authorize` on the
  login host, with the pilot's own callback as `redirect_uri` (`v1-e39-t05`), and Cut a card is such a
  page;
* without a session nothing is said of a cut job (`v1-e42-t05`): its page, status, copy and file are sent
  to managed login, and starting or deleting a cut is `401` with one fixed answer. No answer names the
  job, and an id that no job has and one that is no id at all are answered alike;
* the page `/signed-out`, which needs no session, links `app.js` and `app.css` at content-hashed paths,
  `/static/<the first 16 hex of the file's sha256>/<name>`, each served
  `public, max-age=31536000, immutable`; a path whose digest is not the file's is `404` and not cached
  (`v1-e39-t06`);
* every answer carries CloudFront's Content-Security-Policy, exactly as the distribution sends it
  (`v1-e39-t04`). :func:`answer` checks it on each response the other checks read.

A `POST` carries the SHA-256 of its body in `x-amz-content-sha256`, as `app.js` sends it. Without it Lambda
refuses the request before the function runs, and the check would prove nothing about the app.

The expected values are written here by hand. `packages/debate_api/tests/test_cloud_smoke_checks.py`
runs every check against the real app behind the CSP that `distribution.tf` writes, and against
broken versions of it, so a check that cannot fail does not pass for long.
"""

from __future__ import annotations

import hashlib
import re
from typing import Final
from urllib.parse import parse_qs, unquote, urlsplit

import httpx

__all__ = [
    "BASE_URL_VARIABLE",
    "DEV_PILOT_URL",
    "IMMUTABLE",
    "PRIVATE_NO_STORE",
    "answer",
    "check_a_cut_jobs_pages_need_a_session",
    "check_cuts_are_not_started_or_deleted_without_a_session",
    "check_health",
    "check_pages_need_a_session",
    "check_static_assets_are_content_hashed",
    "expected_content_security_policy",
]

DEV_PILOT_URL: Final = "https://tub.dev.wfbdebate.com/"
"""What validate-dev checks. The pilot's own host, through CloudFront, never the function URL."""

BASE_URL_VARIABLE: Final = "TUB_SMOKE_BASE_URL"
"""Points the checks at another origin. Not a `DEBATE_*` name, which validate-dev's driver withholds."""

PRIVATE_NO_STORE: Final = "private, no-store"
IMMUTABLE: Final = "public, max-age=31536000, immutable"

PAGES_NEEDING_A_SESSION: Final = ("/", "/search?q=reserve+margin", "/account", "/cut")
"""A page, a search, the account page and Cut a card: each is sent to sign-in, and none is answered."""

MADE_UP_JOB: Final = "5e0c" * 8
"""A cut job's id by its shape, 32 hex digits, that names no job."""

BADLY_FORMED_JOB: Final = "no-job-has-an-id-spelled-as-this"
"""What stands where a job's id does, and is not one: 32 characters, not hex digits."""

JOB_PAGES: Final = ("", "/status", "/copy", "/card.docx")
"""What a job answers by `GET`, after `/cut/<job id>`: its page, its status, its card's copy and its file."""

SIGNED_OUT: Final = {"message": "You are signed out. Sign in again.", "location": "/"}
"""All that a `POST` without a session is told, with a `401`."""

CUT_FORM_WITH_NOTHING_TO_CUT: Final = b"token=dev-cloud-smoke-check&sentence=&link=&topic="
"""The cut form as the page sends it, with no sentence and no link. Even an app that let it in would refuse
it, so no failure of this check can start a cut."""

_ASSET_LINK: Final = re.compile(r'(?:href|src)="(/static/([0-9a-f]{16})/(app\.(?:css|js)))"')
_MEDIA_TYPES: Final = {"app.css": "text/css", "app.js": "text/javascript"}
_NOT_THE_DIGEST: Final = "0" * 16
_NEW_FOR_EVERY_SIGN_IN: Final = frozenset({"state", "nonce", "code_challenge"})


def expected_content_security_policy(origin: httpx.URL) -> str:
    """CloudFront's CSP for the pilot at `origin`: `form-action` names its login host, `auth.<host>`."""
    return "; ".join(
        [
            "default-src 'self'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "base-uri 'none'",
            f"form-action 'self' https://auth.{origin.host}",
        ]
    )


def answer(client: httpx.Client, path: str, *, post: bytes | None = None) -> httpx.Response:
    """`GET path`, or `POST` with the body `post`, as a new browser sends it, following no redirect. The
    answer must carry the edge's CSP.

    The client's cookie jar is emptied first: a `302` to sign-in sets a sign-in transaction cookie,
    and a check that sent it back would no longer be asking as someone without a session.
    """
    client.cookies.clear()
    if post is None:
        response = client.get(path)
    else:
        response = client.post(
            path,
            content=post,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "x-amz-content-sha256": hashlib.sha256(post).hexdigest(),
            },
        )
    csp = response.headers.get_list("content-security-policy")
    assert csp == [expected_content_security_policy(client.base_url)], (
        f"{response.request.method} {path}: {response.status_code}, CSP {csp}"
    )
    return response


def check_health(client: httpx.Client) -> None:
    response = answer(client, "/healthz")

    assert response.status_code == 200, f"GET /healthz: {response.status_code} {response.text}"
    assert response.json() == {"status": "ok"}, f"GET /healthz: {response.text}"
    cache = response.headers.get("cache-control")
    assert cache == PRIVATE_NO_STORE, f"GET /healthz: Cache-Control {cache}"


def check_pages_need_a_session(client: httpx.Client) -> None:
    for path in PAGES_NEEDING_A_SESSION:
        _is_sent_to_sign_in(client, path, answer(client, path))


def check_a_cut_jobs_pages_need_a_session(client: httpx.Client) -> None:
    for page in JOB_PAGES:
        seen: list[object] = []
        for job in (MADE_UP_JOB, BADLY_FORMED_JOB):
            path = f"/cut/{job}{page}"
            response = answer(client, path)
            _is_sent_to_sign_in(client, path, response)
            _does_not_name_the_job(f"GET {path}", response, job)
            seen.append(_what_tells_answers_apart(response))
        made_up, badly_formed = seen
        assert made_up == badly_formed, (
            f"GET /cut/<id>{page} tells a badly formed id from a made-up one: {made_up} and {badly_formed}"
        )


def check_cuts_are_not_started_or_deleted_without_a_session(client: httpx.Client) -> None:
    _is_refused_signed_out(answer(client, "/cut", post=CUT_FORM_WITH_NOTHING_TO_CUT), "POST /cut")
    for job in (MADE_UP_JOB, BADLY_FORMED_JOB):
        path = f"/cut/{job}/delete"
        # One fixed answer for both, so neither names the job and the two cannot be told apart.
        _is_refused_signed_out(answer(client, path, post=b""), f"POST {path}")


def _is_sent_to_sign_in(client: httpx.Client, path: str, response: httpx.Response) -> None:
    origin = client.base_url
    assert response.status_code == 302, f"GET {path}: {response.status_code}"
    cache = response.headers.get("cache-control")
    assert cache == PRIVATE_NO_STORE, f"GET {path}: Cache-Control {cache}"
    location = urlsplit(response.headers["location"])
    went_to = f"{location.scheme}://{location.netloc}{location.path}"
    assert went_to == f"https://auth.{origin.host}/oauth2/authorize", f"GET {path} went to {went_to}"
    query = parse_qs(location.query)
    assert query.get("response_type") == ["code"], f"GET {path}: response_type {query.get('response_type')}"
    callback = query.get("redirect_uri")
    assert callback == [f"https://{origin.host}/auth/callback"], f"GET {path}: redirect_uri {callback}"


def _is_refused_signed_out(response: httpx.Response, request: str) -> None:
    assert response.status_code == 401, f"{request}: {response.status_code}"
    assert response.json() == SIGNED_OUT, f"{request}: {response.text}"
    cache = response.headers.get("cache-control")
    assert cache == PRIVATE_NO_STORE, f"{request}: Cache-Control {cache}"


def _does_not_name_the_job(request: str, response: httpx.Response, job: str) -> None:
    said = [response.text, *(unquote(value) for value in response.headers.values())]
    assert not any(job in one for one in said), f"{request}: the answer names the job"


def _what_tells_answers_apart(response: httpx.Response) -> object:
    """Everything the app chose in a redirect to sign-in, less the values that are new for every sign-in."""
    location = urlsplit(response.headers["location"])
    query = {
        name: "new each time" if name in _NEW_FOR_EVERY_SIGN_IN else values
        for name, values in parse_qs(location.query, keep_blank_values=True).items()
    }
    cookies = [cookie.split("=", 1)[0] for cookie in response.headers.get_list("set-cookie")]
    return response.status_code, response.content, location._replace(query="").geturl(), query, cookies


def check_static_assets_are_content_hashed(client: httpx.Client) -> None:
    page = answer(client, "/signed-out")
    assert page.status_code == 200, f"GET /signed-out: {page.status_code}"
    linked = {name: (path, digest) for path, digest, name in _ASSET_LINK.findall(page.text)}
    assert set(linked) == {"app.css", "app.js"}, f"/signed-out links {sorted(linked)}"

    for name, (path, digest) in sorted(linked.items()):
        asset = answer(client, path)

        assert asset.status_code == 200, f"GET {path}: {asset.status_code}"
        cache = asset.headers.get("cache-control")
        assert cache == IMMUTABLE, f"GET {path}: Cache-Control {cache}"
        media_type = asset.headers.get("content-type", "").split(";")[0]
        assert media_type == _MEDIA_TYPES[name], f"GET {path}: Content-Type {media_type}"
        actual = hashlib.sha256(asset.content).hexdigest()[:16]
        assert actual == digest, f"{path} is not its content's digest, {actual}"

    stale = f"/static/{_NOT_THE_DIGEST}/app.js"
    answered = answer(client, stale)
    assert answered.status_code == 404, f"GET {stale}: {answered.status_code}"
    cache = answered.headers.get("cache-control")
    assert cache == PRIVATE_NO_STORE, f"GET {stale}: Cache-Control {cache}"
