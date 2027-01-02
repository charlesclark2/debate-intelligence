"""`config/landscape/card_roles.yaml`: for which events a model's roles are accepted (`v1-e32-t76`).

Read on every landscape run, and a file of its own, so a change to it changes no taxonomy version. A directory
with no such file, such as one a test plants, accepts nothing: no card is asked about and no report changes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

from pydantic import ValidationError

from debate_core.application.ports.taxonomy_repository import TaxonomyConfigError
from debate_core.domain.landscape_card_roles import CardRoleRules
from debate_core.integrations.landscape.yaml_taxonomy_repository import read_config_file

__all__ = ["CARD_ROLES_FILE", "load_card_role_rules"]

CARD_ROLES_FILE: Final = "card_roles.yaml"


def load_card_role_rules(config_dir: Path) -> CardRoleRules:
    path = config_dir / CARD_ROLES_FILE
    if not path.is_file():
        return CardRoleRules()
    try:
        return CardRoleRules.model_validate(read_config_file(path))
    except ValidationError as error:
        raise TaxonomyConfigError(str(path), str(error)) from error
