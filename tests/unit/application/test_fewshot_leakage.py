"""Garde-fou M8 : aucun exemple few-shot ne vient de `dev`, `test` ni d'un quasi-doublon."""

from pathlib import Path

import pytest

from etics.application.dto import DetectionDocument
from etics.application.errors import ConfigurationError
from etics.application.fewshot import ensure_no_leak
from etics.domain.entities import Clause
from etics.domain.value_objects import LabelDataset, Split
from etics.infrastructure.llm.fewshot_library import load_fewshot_library
from tests.fakes.fakes import InMemoryDetectionRepository

LIBRARY_PATH = Path(__file__).resolve().parents[3] / "prompts" / "fewshot_examples.yaml"
SIMILARITY = 0.8


def held_out_repository(*texts: str) -> InMemoryDetectionRepository:
    clauses = tuple(Clause(i, text) for i, text in enumerate(texts, start=1))
    document = DetectionDocument(1, "dev.pdf", LabelDataset.TOXIC, clauses)
    return InMemoryDetectionRepository({Split.DEV: [document], Split.TEST: []})


def test_shipped_library_is_within_limits_and_balanced() -> None:
    library = load_fewshot_library(LIBRARY_PATH)

    assert len(library.examples) <= 12
    toxic = [e for e in library.examples if e.toxicity_type.value != "saine"]
    assert len(toxic) == len(library.examples) // 2


def test_shipped_library_has_no_example_close_to_a_dev_or_test_clause() -> None:
    library = load_fewshot_library(LIBRARY_PATH)
    repository = held_out_repository("Le salarié perçoit un salaire mensuel brut de 2 000 euros.")

    ensure_no_leak(library, repository.clause_texts_outside_train(), SIMILARITY)


def test_a_copied_example_in_a_dev_document_is_detected() -> None:
    library = load_fewshot_library(LIBRARY_PATH)
    copied = library.examples[0].clause_text
    repository = held_out_repository(copied)

    with pytest.raises(ConfigurationError, match="Fuite few-shot"):
        ensure_no_leak(library, repository.clause_texts_outside_train(), SIMILARITY)


def test_a_near_duplicate_of_an_example_in_a_dev_document_is_detected() -> None:
    library = load_fewshot_library(LIBRARY_PATH)
    near = library.examples[3].clause_text + " Voir annexe."
    repository = held_out_repository(near)

    with pytest.raises(ConfigurationError, match="Fuite few-shot"):
        ensure_no_leak(library, repository.clause_texts_outside_train(), SIMILARITY)
