"""Lecture de `prompts/fewshot_examples.yaml` (bibliothèque rédigée par l'équipe)."""

from pathlib import Path
from typing import Any

import yaml

from etics.application.dto import FewshotExample
from etics.application.errors import ConfigurationError
from etics.application.fewshot import FewshotLibrary
from etics.domain.value_objects import ToxicityType


def load_fewshot_library(path: Path) -> FewshotLibrary:
    try:
        raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise ConfigurationError(f"Bibliothèque few-shot illisible : {path} ({error})") from error
    try:
        examples = tuple(
            FewshotExample(
                clause_text=str(item["clause_text"]).strip(),
                toxicity_type=ToxicityType(item["toxicity_type"]),
                level=int(item["level"]),
                justification=str(item["justification"]).strip(),
                clause_type=item.get("clause_type"),
            )
            for item in raw.get("examples") or ()
        )
    except (KeyError, ValueError, TypeError) as error:
        raise ConfigurationError(f"Exemple few-shot invalide dans {path} : {error!r}") from error
    return FewshotLibrary(examples)
