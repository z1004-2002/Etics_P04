"""Composition root : seul endroit où l'on instancie les adaptateurs concrets."""

from etics.application.use_cases.inspect_document import InspectDocument
from etics.infrastructure.config import Settings
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.ocr import TesseractOcr
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer


def load_settings() -> Settings:
    """Paramètres lus depuis l'environnement et `.env`."""
    return Settings()


def build_inspect_document(settings: Settings) -> InspectDocument:
    ocr = TesseractOcr() if settings.ocr_enabled else None
    return InspectDocument(
        text_extractor=FileTextExtractor(ocr=ocr),
        anonymizer=RegexAnonymizer(),
        splitter=BlankLineParagraphSplitter(),
    )
