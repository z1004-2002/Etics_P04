"""Cas d'usage : ingestion d'un fichier de contrat (un document, une transaction)."""

import dataclasses
import logging

from etics.application.dto import (
    AnonymizedDocument,
    ExtractedText,
    IngestedDocument,
    IngestOutcome,
    IngestRequest,
    IngestStatus,
)
from etics.application.errors import ExtractionRejectedError, LLMResponseError
from etics.application.ports.anonymizer import Anonymizer
from etics.application.ports.clock import Clock
from etics.application.ports.contract_extractor import ContractExtractor
from etics.application.ports.paragraph_splitter import ParagraphSplitter
from etics.application.ports.repositories import IngestionRepository
from etics.application.ports.text_extractor import TextExtractor
from etics.application.use_cases.compute_quality import ComputeQuality
from etics.domain.entities import Document

logger = logging.getLogger(__name__)


class IngestDocument:
    """Extraction du texte → anonymisation → LLM → qualité → chargement, idempotent (`sha256`)."""

    def __init__(
        self,
        *,
        text_extractor: TextExtractor,
        anonymizer: Anonymizer,
        splitter: ParagraphSplitter,
        contract_extractor: ContractExtractor,
        quality: ComputeQuality,
        repository: IngestionRepository,
        clock: Clock,
    ) -> None:
        self._text_extractor = text_extractor
        self._anonymizer = anonymizer
        self._splitter = splitter
        self._contract_extractor = contract_extractor
        self._quality = quality
        self._repository = repository
        self._clock = clock

    def execute(self, request: IngestRequest) -> IngestOutcome:
        return self.execute_extracted(request, self._text_extractor.extract(request.path))

    def prepare(self, extracted: ExtractedText) -> AnonymizedDocument:
        """Anonymise puis découpe : la seule forme de texte que le LLM peut recevoir."""
        anonymized = self._anonymizer.anonymize(extracted.text)
        return AnonymizedDocument(anonymized.text, self._splitter.split(anonymized))

    def execute_extracted(self, request: IngestRequest, extracted: ExtractedText) -> IngestOutcome:
        existing_id = self._repository.find_document_id_by_sha256(extracted.sha256)
        if existing_id is not None:
            logger.info("Document déjà ingéré : %s", request.path.name)
            return IngestOutcome(IngestStatus.DUPLICATE, document_id=existing_id)
        document = self.prepare(extracted)
        try:
            extraction = self._contract_extractor.extract_from(document)
        except (ExtractionRejectedError, LLMResponseError) as error:
            logger.warning("Extraction rejetée pour %s : %s", request.path.name, error)
            return IngestOutcome(IngestStatus.REJECTED, reason=str(error))
        report = self._quality.execute(document, extraction)
        if report.blocking:
            reason = "; ".join(f"{f.rule} ({f.message})" for f in report.blocking)
            logger.warning("Contrôle qualité bloquant pour %s : %s", request.path.name, reason)
            return IngestOutcome(IngestStatus.REJECTED, reason=reason, quality=report)
        stored = Document(
            sha256=extracted.sha256,
            filename=request.path.name,
            file_format=extracted.file_format,
            text_clean=document.text,
            label_dataset=request.label_dataset,
            contract_type=extraction.contract_type,
            nb_pages=extracted.nb_pages,
            ocr_used=extracted.ocr_used,
            collected_at=self._clock.now(),
        )
        contract = dataclasses.replace(
            extraction.contract, completeness_pct=report.completeness_pct
        )
        document_id = self._repository.save(
            IngestedDocument(stored, extraction.clauses, contract, report.findings)
        )
        return IngestOutcome(IngestStatus.ACCEPTED, document_id=document_id, quality=report)
