"""Cas d'usage : ingestion d'un fichier de contrat."""

import logging

from etics.application.dto import (
    AnonymizedDocument,
    IngestedDocument,
    IngestOutcome,
    IngestRequest,
    IngestStatus,
)
from etics.application.errors import ExtractionRejectedError
from etics.application.ports.anonymizer import Anonymizer
from etics.application.ports.clock import Clock
from etics.application.ports.contract_extractor import ContractExtractor
from etics.application.ports.paragraph_splitter import ParagraphSplitter
from etics.application.ports.repositories import IngestionRepository
from etics.application.ports.text_extractor import TextExtractor
from etics.domain.entities import Document
from etics.domain.value_objects import LabelDataset

logger = logging.getLogger(__name__)


class IngestDocument:
    """Extraction du texte → anonymisation → LLM → chargement, idempotent sur le `sha256`."""

    def __init__(
        self,
        *,
        text_extractor: TextExtractor,
        anonymizer: Anonymizer,
        splitter: ParagraphSplitter,
        contract_extractor: ContractExtractor,
        repository: IngestionRepository,
        clock: Clock,
    ) -> None:
        self._text_extractor = text_extractor
        self._anonymizer = anonymizer
        self._splitter = splitter
        self._contract_extractor = contract_extractor
        self._repository = repository
        self._clock = clock

    def execute(self, request: IngestRequest) -> IngestOutcome:
        extracted = self._text_extractor.extract(request.path)
        existing_id = self._repository.find_document_id_by_sha256(extracted.sha256)
        if existing_id is not None:
            logger.info("Document déjà ingéré : %s", request.path.name)
            return IngestOutcome(IngestStatus.DUPLICATE, document_id=existing_id)
        anonymized = self._anonymizer.anonymize(extracted.text)
        document = AnonymizedDocument(anonymized.text, self._splitter.split(anonymized))
        try:
            extraction = self._contract_extractor.extract_from(document)
        except ExtractionRejectedError as error:
            logger.warning("Extraction rejetée pour %s : %s", request.path.name, error)
            return IngestOutcome(IngestStatus.REJECTED, reason=str(error))
        stored = Document(
            sha256=extracted.sha256,
            filename=request.path.name,
            file_format=extracted.file_format,
            text_clean=anonymized.text,
            label_dataset=LabelDataset(request.label_dataset) if request.label_dataset else None,
            contract_type=extraction.contract_type,
            nb_pages=extracted.nb_pages,
            ocr_used=extracted.ocr_used,
            collected_at=self._clock.now(),
        )
        document_id = self._repository.save(
            IngestedDocument(stored, extraction.clauses, extraction.contract)
        )
        return IngestOutcome(IngestStatus.ACCEPTED, document_id=document_id)
