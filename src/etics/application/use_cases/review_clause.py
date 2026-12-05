"""Correction humaine facultative d'une clause : une nouvelle ligne tracée, jamais d'écrasement."""

from etics.application.errors import NotFoundError
from etics.application.ports.api_queries import ApiQueries
from etics.application.ports.clock import Clock
from etics.application.ports.repositories import ToxicityRepository
from etics.domain.entities import ToxicityAssessment
from etics.domain.value_objects import AssessmentSource, ToxicityLevel, ToxicityType

DEFAULT_ANNOTATOR = "relecteur"


class ReviewClause:
    """Écrit dans `toxicite` avec `source = annotation` et `is_gold = true`.

    La version du prompt porte l'horodatage : chaque correction est une ligne distincte, donc
    une correction ultérieure n'efface pas la précédente.
    """

    def __init__(self, *, queries: ApiQueries, toxicity: ToxicityRepository, clock: Clock) -> None:
        self._queries = queries
        self._toxicity = toxicity
        self._clock = clock

    def execute(
        self,
        clause_id: int,
        *,
        toxicity_type: ToxicityType,
        level: int,
        comment: str = "",
        annotator: str | None = None,
    ) -> ToxicityAssessment:
        if not self._queries.clause_exists(clause_id):
            raise NotFoundError(f"Clause introuvable : {clause_id}")
        moment = self._clock.now()
        name = (annotator or "").strip() or DEFAULT_ANNOTATOR
        assessment = ToxicityAssessment(
            clause_id=clause_id,
            source=AssessmentSource.ANNOTATION,
            toxicity_type=toxicity_type,
            level=ToxicityLevel(level),
            justification=comment.strip(),
            model=name,
            prompt_version=moment.isoformat(),
            is_gold=True,
            annotator=name,
            created_at=moment,
        )
        self._toxicity.save([assessment])
        return assessment
