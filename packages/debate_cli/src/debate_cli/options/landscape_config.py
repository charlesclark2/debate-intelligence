"""`--config-dir`: the directory holding the landscape's `topics.yaml`, or the checkout's own.

Taken by `landscape report`, `landscape evaluate` and `files suggest`. It lived in
:mod:`debate_cli.commands.landscape` until v1-e01-t32.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import typer

from debate_cli.build_info import bundled_config_root
from debate_core.application.settings import find_repository_root

__all__ = ["LANDSCAPE_CONFIG", "landscape_config_dir", "this_builds_landscape_config"]

LANDSCAPE_CONFIG: Final = Path("config") / "landscape"


def landscape_config_dir(given: Path | None) -> Path:
    """`--config-dir`, or `config/landscape` in the checkout around the working directory."""
    if given is not None:
        return given
    root = find_repository_root()
    if root is None or not (root / LANDSCAPE_CONFIG).is_dir():
        raise typer.BadParameter(
            "no config/landscape/ in a checkout around this directory; name the directory holding "
            "topics.yaml with --config-dir",
            param_hint="--config-dir",
        )
    return root / LANDSCAPE_CONFIG


def this_builds_landscape_config() -> Path | None:
    """The landscape configuration this build carries (`v1-e40-t19`), or `None` when it carries none.

    An installed build's bundled copy, which `scripts/stamp_build.py` puts beside its profiles, or in a
    source checkout the one beside the code that runs, from any working directory. What the weekly
    run's landscape stage reads: the run has no `--config-dir`, and its image no checkout.
    """
    bundled = bundled_config_root()
    if bundled is not None:
        directory = bundled / LANDSCAPE_CONFIG
        return directory if directory.is_dir() else None
    root = find_repository_root(Path(__file__).resolve().parent)
    if root is None or not (root / LANDSCAPE_CONFIG).is_dir():
        return None
    return root / LANDSCAPE_CONFIG
