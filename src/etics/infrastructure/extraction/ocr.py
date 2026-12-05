"""OCR optionnel (Tesseract, français + anglais)."""

import logging
from typing import Any

import pytesseract

from etics.application.errors import TextExtractionError

logger = logging.getLogger(__name__)

OCR_LANGUAGES = "fra+eng"
OCR_RESOLUTION = 300


class TesseractOcr:
    """Reconnaît le texte d'une page pdfplumber ; n'est instancié que si `OCR_ENABLED`."""

    def __call__(self, page: Any) -> str:
        image = page.to_image(resolution=OCR_RESOLUTION).original
        try:
            return str(pytesseract.image_to_string(image, lang=OCR_LANGUAGES))
        except pytesseract.TesseractNotFoundError as error:
            raise TextExtractionError("Le binaire tesseract est introuvable.") from error
