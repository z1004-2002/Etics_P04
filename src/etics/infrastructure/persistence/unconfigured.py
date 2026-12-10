"""Dépôt de substitution quand `DATABASE_URL` est absent : toute utilisation échoue clairement."""

from collections.abc import Mapping, Sequence
from decimal import Decimal

from etics.application.dataset import DatasetDocument, DocumentText
from etics.application.dto import DetectionDocument, IngestedDocument, TrainingSample
from etics.application.errors import ConfigurationError
from etics.application.evaluation import (
    ClauseFlagStat,
    ScoredDocument,
    SplitMembership,
    WarehouseReport,
)
from etics.application.review_sample import FlaggedClause
from etics.domain.entities import Contract, LegalReference, ToxicityAssessment
from etics.domain.services.splitting import SplitItem
from etics.domain.value_objects import AssessmentSource, Split

MESSAGE = "DATABASE_URL n'est pas défini (voir .env.example) : la base est requise."


class UnconfiguredIngestionRepository:
    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        raise ConfigurationError(MESSAGE)

    def save(self, ingested: IngestedDocument) -> int:
        raise ConfigurationError(MESSAGE)


class UnconfiguredLegalReferenceRepository:
    def upsert(self, references: Sequence[LegalReference]) -> int:
        raise ConfigurationError(MESSAGE)

    def list_values(self) -> list[LegalReference]:
        raise ConfigurationError(MESSAGE)

    def list_articles(self) -> list[LegalReference]:
        raise ConfigurationError(MESSAGE)


class UnconfiguredContractRepository:
    def list_with_hourly_rate(self) -> list[Contract]:
        raise ConfigurationError(MESSAGE)

    def update_smic_ratio(self, document_id: int, ratio: Decimal | None) -> None:
        raise ConfigurationError(MESSAGE)


class UnconfiguredSplitRepository:
    def list_labeled(self) -> list[SplitItem]:
        raise ConfigurationError(MESSAGE)

    def count_unlabeled(self) -> int:
        raise ConfigurationError(MESSAGE)

    def assign(self, assignment: Mapping[int, Split]) -> None:
        raise ConfigurationError(MESSAGE)


class UnconfiguredDetectionRepository:
    def documents_in_split(self, split: Split) -> list[DetectionDocument]:
        raise ConfigurationError(MESSAGE)

    def document_by_id(self, document_id: int) -> DetectionDocument | None:
        raise ConfigurationError(MESSAGE)

    def training_samples(self) -> list[TrainingSample]:
        raise ConfigurationError(MESSAGE)

    def clause_texts_outside_train(self) -> list[str]:
        raise ConfigurationError(MESSAGE)

    def scored_document_ids(
        self, split: Split, source: AssessmentSource, model: str, prompt_version: str
    ) -> set[int]:
        raise ConfigurationError(MESSAGE)


class UnconfiguredToxicityRepository:
    def save(self, assessments: Sequence[ToxicityAssessment]) -> None:
        raise ConfigurationError(MESSAGE)

    def list_for_clause(self, clause_id: int) -> list[ToxicityAssessment]:
        raise ConfigurationError(MESSAGE)


class UnconfiguredEvaluationRepository:
    def memberships(self) -> list[SplitMembership]:
        raise ConfigurationError(MESSAGE)

    def scores(self, split: Split) -> list[ScoredDocument]:
        raise ConfigurationError(MESSAGE)

    def clause_flag_stats(self, split: Split) -> list[ClauseFlagStat]:
        raise ConfigurationError(MESSAGE)


class UnconfiguredWarehouseLoader:
    def load(self) -> WarehouseReport:
        raise ConfigurationError(MESSAGE)


class UnconfiguredDatasetRepository:
    def list_documents(self) -> list[DatasetDocument]:
        raise ConfigurationError(MESSAGE)

    def list_texts(self) -> list[DocumentText]:
        raise ConfigurationError(MESSAGE)

    def assign_groups(self, groups: Mapping[int, str | None]) -> None:
        raise ConfigurationError(MESSAGE)


class UnconfiguredReviewQueries:
    def flagged_clauses(self) -> list[FlaggedClause]:
        raise ConfigurationError(MESSAGE)
