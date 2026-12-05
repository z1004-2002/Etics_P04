"""Faux adaptateurs en mémoire pour tester les cas d'usage sans E/S."""

import hashlib
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from etics.application.dto import (
    AnonymizedDocument,
    AnonymizedText,
    ChatMessage,
    ContractExtraction,
    ExtractedText,
    IngestedDocument,
    Paragraph,
    PromptTemplate,
)
from etics.application.errors import ExtractionRejectedError


class FakeLLMClient:
    """Rejoue des réponses préparées et garde les messages reçus."""

    def __init__(self, responses: Sequence[dict[str, Any]] = ()) -> None:
        self.model_id = "fake-model"
        self._responses = list(responses)
        self.calls: list[Sequence[ChatMessage]] = []

    def generate_structured(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        self.calls.append(messages)
        return self._responses.pop(0)

    def is_cached(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> bool:
        return False


class FakeTextExtractor:
    """Lit le fichier en UTF-8 ; le texte « brut » peut contenir des données personnelles."""

    def extract(self, path: Path) -> ExtractedText:
        raw = path.read_bytes()
        return ExtractedText(
            sha256=hashlib.sha256(raw).hexdigest(),
            text=raw.decode("utf-8"),
            file_format=path.suffix.lstrip("."),
            nb_pages=1,
        )


class FakeAnonymizer:
    """Remplace `secret` par une balise ; enregistre les appels."""

    def __init__(self, secret: str = "Jean Dupont") -> None:
        self._secret = secret
        self.calls = 0

    def anonymize(self, text: str) -> AnonymizedText:
        self.calls += 1
        return AnonymizedText(text.replace(self._secret, "[NOM]"))


class FakeParagraphSplitter:
    """Un paragraphe par ligne non vide."""

    def split(self, text: AnonymizedText) -> tuple[Paragraph, ...]:
        lines = [line for line in text.text.splitlines() if line.strip()]
        return tuple(Paragraph(f"P{i}", line) for i, line in enumerate(lines, start=1))


class FakeContractExtractor:
    """Renvoie une extraction préparée, ou lève un rejet ; garde les documents reçus."""

    def __init__(
        self, extraction: ContractExtraction | None = None, rejection: str | None = None
    ) -> None:
        self._extraction = extraction
        self._rejection = rejection
        self.received: list[AnonymizedDocument] = []

    def extract_from(self, document: AnonymizedDocument) -> ContractExtraction:
        self.received.append(document)
        if self._rejection is not None:
            raise ExtractionRejectedError(self._rejection)
        assert self._extraction is not None
        return self._extraction


class InMemoryIngestionRepository:
    def __init__(self) -> None:
        self.saved: dict[int, IngestedDocument] = {}

    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        for document_id, ingested in self.saved.items():
            if ingested.document.sha256 == sha256:
                return document_id
        return None

    def save(self, ingested: IngestedDocument) -> int:
        document_id = len(self.saved) + 1
        self.saved[document_id] = ingested
        return document_id


class FixedClock:
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


class FakePromptProvider:
    def load(self, name: str) -> PromptTemplate:
        return PromptTemplate(version=name, text="Prompt de test.")
