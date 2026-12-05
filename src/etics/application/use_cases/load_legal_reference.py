"""Chargement du Code du travail depuis des PDF locaux : analyse, base, index vectoriel."""

import logging
from datetime import date
from pathlib import Path

from etics.application.dto import VectorItem
from etics.application.errors import TextExtractionError
from etics.application.legal import (
    LegalArticleParser,
    LegalFileReport,
    LegalLoadReport,
    ParsedArticle,
)
from etics.application.ports.document_inventory import DocumentInventory
from etics.application.ports.embedder import Embedder
from etics.application.ports.repositories import LegalReferenceRepository
from etics.application.ports.text_extractor import TextExtractor
from etics.application.ports.vector_store import VectorStore
from etics.domain.entities import LegalReference

logger = logging.getLogger(__name__)

LEGAL_COLLECTION = "reference_juridique"


def vector_id(article: ParsedArticle) -> str:
    """Identifiant stable (numéro + version) : l'indexation est idempotente."""
    return f"article:{article.number}:{article.version or 'sans-version'}"


class LoadLegalReference:
    """PDF → articles (parseur) → `reference_juridique` → index vectoriel. Aucun LLM."""

    def __init__(
        self,
        *,
        inventory: DocumentInventory,
        text_extractor: TextExtractor,
        parser: LegalArticleParser,
        repository: LegalReferenceRepository,
        embedder: Embedder,
        store: VectorStore,
    ) -> None:
        self._inventory = inventory
        self._text_extractor = text_extractor
        self._parser = parser
        self._repository = repository
        self._embedder = embedder
        self._store = store

    def execute(self, folder: Path, *, default_version: date | None = None) -> LegalLoadReport:
        reports: list[LegalFileReport] = []
        articles: list[ParsedArticle] = []
        for path in self._pdf_files(folder):
            report = self._analyze(path, default_version)
            reports.append(report)
            if report.parse is not None:
                articles.extend(report.parse.articles)
        inserted = self._repository.upsert([self._to_reference(a) for a in articles])
        indexed = self._index(articles)
        return LegalLoadReport(tuple(reports), inserted, indexed)

    def _pdf_files(self, folder: Path) -> list[Path]:
        return [p for p in self._inventory.list_documents(folder) if p.suffix.lower() == ".pdf"]

    def _analyze(self, path: Path, default_version: date | None) -> LegalFileReport:
        try:
            extracted = self._text_extractor.extract(path)
        except TextExtractionError as error:
            logger.warning("PDF non analysable : %s (%s)", path.name, error)
            return LegalFileReport(path, error=str(error))
        return LegalFileReport(path, self._parser.parse(extracted, default_version=default_version))

    @staticmethod
    def _to_reference(article: ParsedArticle) -> LegalReference:
        return LegalReference(
            kind="article", name=article.number, text=article.text, valid_from=article.version
        )

    def _index(self, articles: list[ParsedArticle]) -> int:
        if not articles:
            return 0
        embeddings = self._embedder.embed_passages([a.text for a in articles])
        items = [
            VectorItem(
                vector_id(article),
                embedding,
                article.text,
                {
                    "number": article.number,
                    "hierarchy": " > ".join(article.hierarchy),
                    "version": article.version.isoformat() if article.version else "",
                },
            )
            for article, embedding in zip(articles, embeddings, strict=True)
        ]
        self._store.upsert(LEGAL_COLLECTION, items)
        return len(items)
