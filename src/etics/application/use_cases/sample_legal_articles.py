"""Échantillon d'articles à vérifier à la main (M14) ; réutilise la feuille de vérification M12."""

import random
from pathlib import Path

from etics.application.errors import VerificationSheetError
from etics.application.extraction_verification import VerificationRow
from etics.application.ports.repositories import LegalReferenceRepository
from etics.application.ports.verification_sheet import VerificationSheet
from etics.domain.entities import LegalReference

_FIELD = "texte"


class SampleLegalArticlesForVerification:
    """Tire des articles en base (graine fixée) et écrit la feuille à compléter à la main."""

    def __init__(self, *, repository: LegalReferenceRepository, sheet: VerificationSheet) -> None:
        self._repository = repository
        self._sheet = sheet

    def execute(self, path: Path, *, n: int, seed: int, overwrite: bool) -> int:
        articles = sorted(self._repository.list_articles(), key=lambda a: a.name)
        if not articles:
            raise VerificationSheetError("Aucun article en base : lancer `etics reference load`.")
        chosen = random.Random(seed).sample(articles, min(n, len(articles)))
        self._sheet.write([_row(a) for a in chosen], path, overwrite=overwrite)
        return len(chosen)


def _row(article: LegalReference) -> VerificationRow:
    return VerificationRow(
        document_id=article.ref_id or 0,
        filename=article.name,
        field=_FIELD,
        extracted=article.text or "",
        citation=article.source_url or "",
    )
