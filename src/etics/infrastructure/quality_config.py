"""Lecture de `config/quality.yaml`."""

import dataclasses
from pathlib import Path
from typing import Any

import yaml

from etics.application.errors import ConfigurationError
from etics.application.use_cases.compute_quality import QualityConfig
from etics.domain.entities import Contract
from etics.domain.value_objects import ContractType

_CONTRACT_FIELDS = {f.name for f in dataclasses.fields(Contract)}


def load_quality_config(path: Path) -> QualityConfig:
    """Charge la configuration et refuse un nom de champ ou de type de contrat inconnu."""
    try:
        raw: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as error:
        raise ConfigurationError(f"Configuration qualité illisible : {path} ({error})") from error
    tracked = tuple(raw.get("tracked_fields", ()))
    mentions: dict[ContractType, tuple[str, ...]] = {}
    for type_name, fields in (raw.get("mandatory_mentions") or {}).items():
        try:
            mentions[ContractType(type_name)] = tuple(fields or ())
        except ValueError as error:
            message = f"Type de contrat inconnu dans {path} : {type_name}"
            raise ConfigurationError(message) from error
    unknown = {*tracked, *(f for fields in mentions.values() for f in fields)} - _CONTRACT_FIELDS
    if unknown:
        raise ConfigurationError(f"Champs inconnus dans {path} : {sorted(unknown)}")
    return QualityConfig(tracked_fields=tracked, mandatory_mentions=mentions)
