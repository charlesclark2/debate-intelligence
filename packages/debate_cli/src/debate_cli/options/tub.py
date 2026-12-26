"""The options `tub users` and `tub cutting` share: which pilot, and the profile to reach it with."""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated

import typer

__all__ = ["EnvironmentOption", "PilotEnvironment", "ProfileOption"]


class PilotEnvironment(StrEnum):
    DEV = "dev"
    PROD = "prod"


EnvironmentOption = Annotated[
    PilotEnvironment,
    typer.Option("--env", help="Which pilot: dev or prod. Its profile, pool and audit log follow from it."),
]
ProfileOption = Annotated[
    str | None,
    typer.Option("--profile", help="The AWS profile to use. Default: debate-<env>-tub-accounts."),
]
