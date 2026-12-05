"""Faux adaptateurs en mémoire pour tester les cas d'usage sans E/S."""

import hashlib
import math
import re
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
    ExtractionPlan,
    IngestedDocument,
    Paragraph,
    PromptTemplate,
    StoredDocument,
    VectorHit,
    VectorItem,
)
from etics.application.errors import ExtractionRejectedError, TextExtractionError
from etics.application.read_models import DocumentContext, DocumentRef
from etics.domain.entities import LegalReference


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
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise TextExtractionError(f"Fichier illisible : {path.name}") from error
        return ExtractedText(
            sha256=hashlib.sha256(raw).hexdigest(),
            text=text,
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
        self,
        extraction: ContractExtraction | None = None,
        rejection: str | None = None,
        *,
        fail_after: int | None = None,
        failure: Exception | None = None,
    ) -> None:
        self._extraction = extraction
        self._rejection = rejection
        self._fail_after = fail_after
        self._failure = failure
        self.received: list[AnonymizedDocument] = []

    def extract_from(self, document: AnonymizedDocument) -> ContractExtraction:
        if self._failure is not None and len(self.received) >= (self._fail_after or 0):
            raise self._failure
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


class FakeInventory:
    """Liste les fichiers `.txt` du dossier, triés."""

    def list_documents(self, folder: Path) -> list[Path]:
        return sorted(folder.rglob("*.txt"))


class FakePlanner:
    """Estimation fixe : un appel et 100 jetons par document."""

    def plan(self, document: AnonymizedDocument) -> ExtractionPlan:
        return ExtractionPlan("fake-model", 1, 0, 100)


class InMemoryRawDocumentStore:
    """Range les fichiers en mémoire ; un contenu déjà vu est signalé comme présent."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save(self, filename: str, content: bytes) -> StoredDocument:
        sha256 = hashlib.sha256(content).hexdigest()
        for name, existing in self.files.items():
            if existing == content:
                return StoredDocument(name, sha256, already_present=True)
        self.files[filename] = content
        return StoredDocument(filename, sha256, already_present=False)


class InMemoryDocumentQueries:
    """Documents analysés en mémoire."""

    def __init__(self, contexts: Sequence[DocumentContext] = ()) -> None:
        self._contexts = {c.document_id: c for c in contexts}

    def list_documents(self, *, limit: int) -> list[DocumentRef]:
        refs = [
            DocumentRef(c.document_id, c.filename, len(c.clauses)) for c in self._contexts.values()
        ]
        return refs[:limit]

    def get_context(self, document_id: int) -> DocumentContext | None:
        return self._contexts.get(document_id)


class FakeEmbedder:
    """Sac de mots haché en 64 dimensions : deux textes proches ont des vecteurs proches."""

    DIMENSIONS = 64

    def embed_passages(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._vector(text)

    def _vector(self, text: str) -> tuple[float, ...]:
        vector = [0.0] * self.DIMENSIONS
        for word in re.findall(r"\w{4,}", text.lower()):
            digest = hashlib.sha256(word.encode()).digest()
            vector[digest[0] % self.DIMENSIONS] += 1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return tuple(x / norm for x in vector)


class InMemoryVectorStore:
    """Index en mémoire (similarité cosinus) ; `upsert` remplace l'élément du même identifiant."""

    def __init__(self) -> None:
        self.collections: dict[str, dict[str, VectorItem]] = {}

    def upsert(self, collection: str, items: Sequence[VectorItem]) -> None:
        stored = self.collections.setdefault(collection, {})
        stored.update({item.item_id: item for item in items})

    def search(
        self, collection: str, query_embedding: tuple[float, ...], limit: int
    ) -> list[VectorHit]:
        hits = [
            VectorHit(
                item.item_id,
                item.text,
                sum(a * b for a, b in zip(query_embedding, item.embedding, strict=True)),
                item.metadata,
            )
            for item in self.collections.get(collection, {}).values()
        ]
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit]


class InMemoryLegalReferenceRepository:
    """Références indexées par (nom, début de validité), comme la contrainte SQL."""

    def __init__(self) -> None:
        self.references: dict[tuple[str, object], LegalReference] = {}

    def upsert(self, references: Sequence[LegalReference]) -> int:
        inserted = 0
        for reference in references:
            key = (reference.name, reference.valid_from)
            if key not in self.references:
                self.references[key] = reference
                inserted += 1
        return inserted
