"""Cas d'usage : inspecter les paragraphes numérotés d'un fichier (aucun LLM, aucune écriture)."""

from pathlib import Path

from etics.application.dto import InspectionReport
from etics.application.ports.anonymizer import Anonymizer
from etics.application.ports.paragraph_splitter import ParagraphSplitter
from etics.application.ports.text_extractor import TextExtractor


class InspectDocument:
    """Extraction, anonymisation puis découpe : ce que verrait le LLM."""

    def __init__(
        self,
        *,
        text_extractor: TextExtractor,
        anonymizer: Anonymizer,
        splitter: ParagraphSplitter,
    ) -> None:
        self._text_extractor = text_extractor
        self._anonymizer = anonymizer
        self._splitter = splitter

    def execute(self, path: Path) -> InspectionReport:
        extracted = self._text_extractor.extract(path)
        anonymized = self._anonymizer.anonymize(extracted.text)
        return InspectionReport(
            sha256=extracted.sha256,
            file_format=extracted.file_format,
            nb_pages=extracted.nb_pages,
            ocr_used=extracted.ocr_used,
            paragraphs=self._splitter.split(anonymized),
        )
