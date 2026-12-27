"""What the cut worker is told by its function's environment: names, and where its files are (`v1-e42-t02`).

Every value here is one of an environment's own resources, which Terraform sets (`v1-e42-t08`). How a cut
runs is `config/cut_worker.toml`'s, the same in dev and prod, and no variable can change it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from debate_core.application.settings import ConfigurationError

__all__ = ["CutWorkerConfiguration"]

_DEFAULT_REGION: Final = "us-east-1"


@dataclass(frozen=True, slots=True)
class CutWorkerConfiguration:
    """The names of the worker's table, bucket, log group and parameters, and its files' directory."""

    table: str
    result_bucket: str
    audit_log_group: str
    openalex_key_parameter: str
    api_data_gov_key_parameter: str
    files_root: Path
    """The directory holding `config/` and `prompts/`: the image's copy."""
    anthropic_key_parameter: str | None = None
    """Where the key to Anthropic's own service is (`v1-e42-t14`). None on a function made before it: the
    worker still starts, and only a cut whose route needs the key ends."""
    region: str = _DEFAULT_REGION

    @classmethod
    def from_environment(cls, environ: Mapping[str, str]) -> CutWorkerConfiguration:
        """The configuration in `environ`; a :class:`ConfigurationError` names the first variable missing."""

        def required(name: str) -> str:
            value = environ.get(name, "").strip()
            if not value:
                raise ConfigurationError(f"the cut worker needs {name} in its environment", field=name)
            return value

        return cls(
            table=required("TUB_CUT_TABLE"),
            result_bucket=required("TUB_CUT_RESULT_BUCKET"),
            audit_log_group=required("TUB_AUDIT_LOG_GROUP"),
            openalex_key_parameter=required("TUB_CUT_OPENALEX_KEY_PARAMETER"),
            api_data_gov_key_parameter=required("TUB_CUT_API_DATA_GOV_KEY_PARAMETER"),
            files_root=Path(required("TUB_CUT_FILES_ROOT")),
            anthropic_key_parameter=environ.get("TUB_CUT_ANTHROPIC_KEY_PARAMETER", "").strip() or None,
            region=environ.get("AWS_REGION", "").strip() or _DEFAULT_REGION,
        )
