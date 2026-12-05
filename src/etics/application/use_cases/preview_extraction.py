"""Cas d'usage : extraction LLM d'un fichier sans persistance (`etics extract`)."""

from pathlib import Path

from etics.application.dto import AnonymizedDocument, ContractExtraction, ExtractionPlan
from etics.application.ports.anonymizer import Anonymizer
from etics.application.ports.paragraph_splitter import ParagraphSplitter
from etics.application.ports.text_extractor import TextExtractor
from etics.application.use_cases.extract_contract import ExtractContract


class PreviewExtraction:
    """Extraction → anonymisation → LLM, sans rien écrire en base."""

    def __init__(
        self,
        *,
        text_extractor: TextExtractor,
        anonymizer: Anonymizer,
        splitter: ParagraphSplitter,
        extractor: ExtractContract,
    ) -> None:
        self._text_extractor = text_extractor
        self._anonymizer = anonymizer
        self._splitter = splitter
        self._extractor = extractor

    def plan(self, path: Path) -> ExtractionPlan:
        return self._extractor.plan(self._anonymized(path))

    def execute(self, path: Path) -> ContractExtraction:
        return self._extractor.extract_from(self._anonymized(path))

    def _anonymized(self, path: Path) -> AnonymizedDocument:
        anonymized = self._anonymizer.anonymize(self._text_extractor.extract(path).text)
        return AnonymizedDocument(anonymized.text, self._splitter.split(anonymized))
