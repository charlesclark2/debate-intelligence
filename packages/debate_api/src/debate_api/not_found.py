"""What the pilot answers for a page that does not exist, for a route that must not say why it refused."""

from __future__ import annotations

from fastapi.responses import JSONResponse

__all__ = ["not_found"]


def not_found() -> JSONResponse:
    """The answer the framework gives a path no route claims, word for word."""
    return JSONResponse({"detail": "Not Found"}, status_code=404)
