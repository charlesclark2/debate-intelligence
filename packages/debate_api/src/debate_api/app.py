"""The student search pilot's ASGI app (ADR-0019 (b)): sign-in, the session, the account and search pages.

v1-e39-t04 proved the infrastructure with a placeholder page; v1-e39-t05 puts sign-in in front of
everything (ADR-0019 (d)); v1-e39-t06 adds the search pages behind it, over the index the function
fetches the first time a search needs it.

It is a plain ASGI app with no Lambda code in it. In the image, uvicorn serves it on port 8080
with its access log off, because an access log line holds the client's address and the query
string (gate item 4); the Lambda Web Adapter forwards each function URL event to it. uvicorn calls
:func:`debate_api.container.create_app_from_environment` with `--factory`, which builds the services
from the function's environment and hands them to :func:`create_app`. A test passes its own
:class:`~debate_api.state.PilotServices`. This module never imports the composition root
(`v1-e39-t23`), so a test of the app reaches only the adapters its own services name.

What holds for every response:

* `Cache-Control: private, no-store` unless a route said otherwise ((a) 5): only the content-hashed
  script, stylesheet and logo under `/static/` are cacheable;
* no interactive API documentation, because FastAPI's pages load scripts from a third-party CDN and
  the pilot loads none ((b) 1);
* no CORS headers.

The order the layers are added in is the order that matters: the caching rule wraps everything,
then the gate (:mod:`debate_api.access`), then the routes and their error handlers.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response

from debate_api.access import RouteAccess, install_gate
from debate_api.cookies import CookieSealer
from debate_api.errors import install_error_handlers
from debate_api.pages import (
    PageRenderer,
    load_app_script,
    load_app_stylesheet,
    load_cut_script,
    load_cut_stylesheet,
    load_logo,
)
from debate_api.routes import register_routes
from debate_api.state import PilotServices, PilotState

__all__ = ["PRIVATE_NO_STORE", "create_app"]

PRIVATE_NO_STORE = "private, no-store"


async def private_no_store(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    response = await call_next(request)
    response.headers.setdefault("Cache-Control", PRIVATE_NO_STORE)
    return response


def create_app(services: PilotServices) -> FastAPI:
    """Build the app over `services`: the function's, from its composition root, or a test's own."""
    app = FastAPI(title="Team evidence search", docs_url=None, redoc_url=None, openapi_url=None)
    script, stylesheet = load_app_script(), load_app_stylesheet()
    cut_script, cut_stylesheet = load_cut_script(), load_cut_stylesheet()
    logo = load_logo()
    app.state.pilot = PilotState(
        services=services,
        sealer=CookieSealer(services.cookie_keys),
        renderer=PageRenderer(
            app_script=script,
            app_stylesheet=stylesheet,
            cut_script=cut_script,
            cut_stylesheet=cut_stylesheet,
            logo=logo,
            team_website=services.configuration.team_website,
            cart_cap=services.card_download.card_cap,
            may_cut=services.cutting.may_cut if services.cutting else lambda _session: False,
            counts_use=services.usage is not None,
            takes_requests=services.requests is not None,
        ),
        app_script=script,
        app_stylesheet=stylesheet,
        cut_script=cut_script,
        cut_stylesheet=cut_stylesheet,
        logo=logo,
    )
    routes = RouteAccess()
    register_routes(app, routes)
    install_error_handlers(app)
    install_gate(app, routes)
    app.middleware("http")(private_no_store)
    return app
