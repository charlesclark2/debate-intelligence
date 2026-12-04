"""debate_core ships the IANA time zone database itself, on every platform (`v1-e41-t28`).

Since `v1-e08-t25` every settings load resolves `daily.time_zone` (America/Chicago by default) through
zoneinfo, and `budget.py`, `backfile_import.py` and `search_index_prune.py` resolve America/Chicago
when they are imported. zoneinfo looks first in the system's database, the directories on its search
path, and only then in the `tzdata` package. Until this task the lock carried `tzdata` only on
Windows, through tzlocal's marker, so an image without a system database would have failed at import.

The resolution tests empty zoneinfo's search path, so the system's database cannot answer, and ask for
the zone with `ZoneInfo.no_cache`, so a zone another test already loaded from the system cannot answer
either. The control shows that, under those two conditions, nothing but `tzdata` can. The search path
is restored afterwards, so no other test sees it emptied.
"""

from __future__ import annotations

import sys
import tomllib
import zoneinfo
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from types import ModuleType
from typing import Any, Final, cast
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pytest

REPOSITORY: Final = Path(__file__).resolve().parents[3]

TZDATA_MODULES: Final = ("tzdata", "tzdata.zoneinfo", "tzdata.zoneinfo.America")
"""What zoneinfo imports to read America/Chicago from the package: `tzdata.zoneinfo.America`, and its
parents. Blocking all three stops a module already imported by an earlier test from answering."""


@contextmanager
def _system_time_zone_path_emptied() -> Generator[None]:
    previous = zoneinfo.TZPATH
    zoneinfo.reset_tzpath([])
    try:
        yield
    finally:
        zoneinfo.reset_tzpath(previous)


def _lock_package(lock: dict[str, Any], name: str) -> dict[str, Any]:
    return next(package for package in lock["package"] if package["name"] == name)


def test_america_chicago_resolves_from_tzdata_with_the_system_time_zone_path_emptied() -> None:
    with _system_time_zone_path_emptied():
        assert zoneinfo.TZPATH == ()
        zone = ZoneInfo.no_cache("America/Chicago")

        assert zone.key == "America/Chicago"
        assert zone.utcoffset(datetime(2026, 1, 15, 12)) == timedelta(hours=-6)
        assert zone.utcoffset(datetime(2026, 7, 15, 12)) == timedelta(hours=-5)


def test_without_tzdata_america_chicago_does_not_resolve_with_the_path_emptied(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The control: with the package out of reach, the emptied path finds no zone, so the test above
    cannot pass by reading the system's database."""
    modules = cast("dict[str, ModuleType | None]", sys.modules)
    for name in TZDATA_MODULES:
        monkeypatch.setitem(modules, name, None)

    with _system_time_zone_path_emptied(), pytest.raises(ZoneInfoNotFoundError):
        ZoneInfo.no_cache("America/Chicago")


def test_the_system_time_zone_path_is_restored_afterwards() -> None:
    before = zoneinfo.TZPATH

    with _system_time_zone_path_emptied():
        pass

    assert before == zoneinfo.TZPATH


def test_the_lock_installs_tzdata_for_debate_core_on_every_platform() -> None:
    lock = tomllib.loads((REPOSITORY / "uv.lock").read_text(encoding="utf-8"))
    core = _lock_package(lock, "debate-core")

    assert {"name": "tzdata"} in core["dependencies"]
    declared = [entry for entry in core["metadata"]["requires-dist"] if entry["name"] == "tzdata"]
    assert len(declared) == 1
    assert "marker" not in declared[0]
