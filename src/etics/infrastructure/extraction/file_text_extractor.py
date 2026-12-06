"""Extraction de texte depuis un fichier PDF, DOCX ou TXT (déterministe, sans LLM)."""

import hashlib
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

import docx
import pdfplumber
from docx.table import Table

from etics.application.dto import ExtractedText
from etics.application.errors import TextExtractionError
from etics.infrastructure.extraction.text_cleaner import clean_pages

logger = logging.getLogger(__name__)

PageOcr = Callable[[Any], str]

# pdfminer garde polices et ressources en mémoire pour tout le document ouvert : les relire par
# lots (fermer/rouvrir) borne la RAM sur un très gros PDF (Code du travail, ~3500 pages).
_PDF_PAGE_BATCH = 200


class FileTextExtractor:
    """Implémente `TextExtractor` ; l'OCR n'est utilisé que sur les pages sans texte."""

    def __init__(self, ocr: PageOcr | None = None) -> None:
        self._ocr = ocr

    def extract(self, path: Path) -> ExtractedText:
        raw = path.read_bytes()
        sha256 = hashlib.sha256(raw).hexdigest()
        suffix = path.suffix.lower()
        if suffix == ".pdf":
            pages, ocr_used = self._read_pdf(path)
        elif suffix == ".docx":
            pages, ocr_used = [self._read_docx(path)], False
        elif suffix == ".txt":
            pages, ocr_used = [raw.decode("utf-8")], False
        else:
            raise TextExtractionError(f"Format non pris en charge : {path.suffix or path.name}")
        text = clean_pages(pages)
        if not text:
            raise TextExtractionError(
                f"Aucun texte extractible dans {path.name} (document scanné ? voir OCR_ENABLED)."
            )
        return ExtractedText(sha256, text, suffix.lstrip("."), len(pages), ocr_used, tuple(pages))

    def _read_pdf(self, path: Path) -> tuple[list[str], bool]:
        pages: list[str] = []
        ocr_used = False
        try:
            with pdfplumber.open(path) as pdf:
                total = len(pdf.pages)
            for start in range(0, total, _PDF_PAGE_BATCH):
                batch, used = self._read_pdf_batch(
                    path, range(start + 1, min(start + _PDF_PAGE_BATCH, total) + 1)
                )
                pages.extend(batch)
                ocr_used = ocr_used or used
        except TextExtractionError:
            raise
        except Exception as error:
            raise TextExtractionError(f"PDF illisible : {path.name} ({error})") from error
        return pages, ocr_used

    def _read_pdf_batch(self, path: Path, numbers: range) -> tuple[list[str], bool]:
        pages: list[str] = []
        ocr_used = False
        with pdfplumber.open(path, pages=list(numbers)) as pdf:
            for page in pdf.pages:
                text = page.extract_text() or ""
                if not text.strip() and self._ocr is not None:
                    logger.info("Page %d sans texte : OCR", page.page_number)
                    text, ocr_used = self._ocr(page), True
                pages.append(text)
                page.flush_cache()
        return pages, ocr_used

    @staticmethod
    def _read_docx(path: Path) -> str:
        try:
            document = docx.Document(str(path))
        except Exception as error:
            raise TextExtractionError(f"DOCX illisible : {path.name} ({error})") from error
        blocks: list[str] = []
        for item in document.iter_inner_content():
            if isinstance(item, Table):
                blocks.extend(
                    " | ".join(cell.text.strip() for cell in row.cells) for row in item.rows
                )
            else:
                blocks.append(item.text)
        return "\n".join(blocks)
