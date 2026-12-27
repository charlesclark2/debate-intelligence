"""Keeps an extraction library's own log off a person's terminal (v1-e09-t70).

A library's logger with no handler writes its warnings and tracebacks to stderr, above what the command
says. They can also quote a page's address. What a page's extraction came to is the extractor's to say, in
its result or the refusal it raises, so nothing is lost with them.
"""

from __future__ import annotations

import logging

__all__ = ["silence"]


def silence(*libraries: str) -> None:
    """Send nothing these libraries log to any handler but their own."""
    for library in libraries:
        logger = logging.getLogger(library)
        logger.propagate = False
        if not logger.handlers:
            logger.addHandler(logging.NullHandler())
