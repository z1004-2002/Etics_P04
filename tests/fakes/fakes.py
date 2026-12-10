"""Faux adaptateurs en mémoire pour tester les cas d'usage sans E/S."""

import hashlib
import math
import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from etics.application.dataset import DatasetDocument, DocumentText, ShortcutScore
from etics.application.dto import (
    AnonymizedDocument,
    AnonymizedText,
    ChatMessage,
    ClauseOutcome,
    ContractExtraction,
    DetectionDocument,
    DetectionPlan,
    DocumentDetection,
    ExtractedText,
    ExtractionPlan,
    IngestedDocument,
    Paragraph,
    PromptTemplate,
    StoredDocument,
    TrainingReport,
    TrainingSample,
    VectorHit,
    VectorItem,
)
from etics.application.errors import ExtractionRejectedError, TextExtractionError
from etics.application.evaluation import ClauseFlagStat, ScoredDocument, SplitMembership
from etics.application.read_models import (
    ClauseWithAssessments,
    DisagreementRow,
    DocumentContext,
    DocumentDetail,
    DocumentFilter,
    DocumentRef,
    DocumentStats,
    DocumentSummary,
    MethodVerdictRow,
)
from etics.domain.entities import Contract, LegalReference, ToxicityAssessment
from etics.domain.services.splitting import SplitItem
from etics.domain.value_objects import AssessmentSource, Split


class FakeLLMClient:
    """Rejoue des réponses préparées et garde les messages reçus."""

    def __init__(self, responses: Sequence[dict[str, Any]] = ()) -> None:
        self.model_id = "fake-model"
        self._responses = list(responses)
        self.calls: list[Sequence[ChatMessage]] = []

    def generate_structured(
        self, messages: Sequence[ChatMessage], schema: dict[str, Any]
    ) -> dict[str, Any]:
        self.calls.append(messages)
        return self._responses.pop(0)

    def is_cached(self, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> bool:
        return False


class FakeTextExtractor:
    """Lit le fichier en UTF-8 ; le texte « brut » peut contenir des données personnelles."""

    def extract(self, path: Path) -> ExtractedText:
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise TextExtractionError(f"Fichier illisible : {path.name}") from error
        return ExtractedText(
            sha256=hashlib.sha256(raw).hexdigest(),
            text=text,
            file_format=path.suffix.lstrip("."),
            nb_pages=1,
        )


class FakeAnonymizer:
    """Remplace `secret` par une balise ; enregistre les appels."""

    def __init__(self, secret: str = "Jean Dupont") -> None:
        self._secret = secret
        self.calls = 0

    def anonymize(self, text: str) -> AnonymizedText:
        self.calls += 1
        return AnonymizedText(text.replace(self._secret, "[NOM]"))


class FakeParagraphSplitter:
    """Un paragraphe par ligne non vide."""

    def split(self, text: AnonymizedText) -> tuple[Paragraph, ...]:
        lines = [line for line in text.text.splitlines() if line.strip()]
        return tuple(Paragraph(f"P{i}", line) for i, line in enumerate(lines, start=1))


class FakeContractExtractor:
    """Renvoie une extraction préparée, ou lève un rejet ; garde les documents reçus."""

    def __init__(
        self,
        extraction: ContractExtraction | None = None,
        rejection: str | None = None,
        *,
        fail_after: int | None = None,
        failure: Exception | None = None,
    ) -> None:
        self._extraction = extraction
        self._rejection = rejection
        self._fail_after = fail_after
        self._failure = failure
        self.received: list[AnonymizedDocument] = []

    def extract_from(self, document: AnonymizedDocument) -> ContractExtraction:
        if self._failure is not None and len(self.received) >= (self._fail_after or 0):
            raise self._failure
        self.received.append(document)
        if self._rejection is not None:
            raise ExtractionRejectedError(self._rejection)
        assert self._extraction is not None
        return self._extraction


class InMemoryIngestionRepository:
    def __init__(self) -> None:
        self.saved: dict[int, IngestedDocument] = {}

    def find_document_id_by_sha256(self, sha256: str) -> int | None:
        for document_id, ingested in self.saved.items():
            if ingested.document.sha256 == sha256:
                return document_id
        return None

    def save(self, ingested: IngestedDocument) -> int:
        document_id = len(self.saved) + 1
        self.saved[document_id] = ingested
        return document_id


class FixedClock:
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


class FakePromptProvider:
    def load(self, name: str) -> PromptTemplate:
        return PromptTemplate(version=name, text="Prompt de test.")


class FakeInventory:
    """Liste les fichiers `.txt` du dossier, triés."""

    def list_documents(self, folder: Path) -> list[Path]:
        return sorted(folder.rglob("*.txt"))


class FakePlanner:
    """Estimation fixe : un appel et 100 jetons par document."""

    def plan(self, document: AnonymizedDocument) -> ExtractionPlan:
        return ExtractionPlan("fake-model", 1, 0, 100)


class InMemoryRawDocumentStore:
    """Range les fichiers en mémoire ; un contenu déjà vu est signalé comme présent."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save(self, filename: str, content: bytes) -> StoredDocument:
        sha256 = hashlib.sha256(content).hexdigest()
        for name, existing in self.files.items():
            if existing == content:
                return StoredDocument(name, sha256, already_present=True)
        self.files[filename] = content
        return StoredDocument(filename, sha256, already_present=False)


class InMemoryDocumentQueries:
    """Documents analysés en mémoire."""

    def __init__(self, contexts: Sequence[DocumentContext] = ()) -> None:
        self._contexts = {c.document_id: c for c in contexts}

    def list_documents(self, *, limit: int) -> list[DocumentRef]:
        refs = [
            DocumentRef(c.document_id, c.filename, len(c.clauses)) for c in self._contexts.values()
        ]
        return refs[:limit]

    def get_context(self, document_id: int) -> DocumentContext | None:
        return self._contexts.get(document_id)


class FakeEmbedder:
    """Sac de mots haché en 64 dimensions : deux textes proches ont des vecteurs proches."""

    DIMENSIONS = 64

    def embed_passages(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._vector(text)

    def _vector(self, text: str) -> tuple[float, ...]:
        vector = [0.0] * self.DIMENSIONS
        for word in re.findall(r"\w{4,}", text.lower()):
            digest = hashlib.sha256(word.encode()).digest()
            vector[digest[0] % self.DIMENSIONS] += 1.0
        norm = math.sqrt(sum(x * x for x in vector)) or 1.0
        return tuple(x / norm for x in vector)


class InMemoryVectorStore:
    """Index en mémoire (similarité cosinus) ; `upsert` remplace l'élément du même identifiant."""

    def __init__(self) -> None:
        self.collections: dict[str, dict[str, VectorItem]] = {}

    def upsert(self, collection: str, items: Sequence[VectorItem]) -> None:
        stored = self.collections.setdefault(collection, {})
        stored.update({item.item_id: item for item in items})

    def search(
        self, collection: str, query_embedding: tuple[float, ...], limit: int
    ) -> list[VectorHit]:
        hits = [
            VectorHit(
                item.item_id,
                item.text,
                sum(a * b for a, b in zip(query_embedding, item.embedding, strict=True)),
                item.metadata,
            )
            for item in self.collections.get(collection, {}).values()
        ]
        return sorted(hits, key=lambda hit: hit.score, reverse=True)[:limit]


class InMemoryLegalReferenceRepository:
    """Références indexées par (nom, début de validité), comme la contrainte SQL."""

    def __init__(self, seed: Sequence[LegalReference] = ()) -> None:
        self.references: dict[tuple[str, object], LegalReference] = {
            (r.name, r.valid_from): r for r in seed
        }

    def upsert(self, references: Sequence[LegalReference]) -> int:
        inserted = 0
        for reference in references:
            key = (reference.name, reference.valid_from)
            if key not in self.references:
                self.references[key] = reference
                inserted += 1
        return inserted

    def list_values(self) -> list[LegalReference]:
        return [r for r in self.references.values() if r.kind == "valeur"]

    def list_articles(self) -> list[LegalReference]:
        return [r for r in self.references.values() if r.kind == "article"]


class InMemoryContractRepository:
    """Contrats en mémoire ; `update_smic_ratio` garde la trace des écritures."""

    def __init__(self, contracts: Sequence[Contract] = ()) -> None:
        self._contracts = {c.document_id: c for c in contracts if c.document_id is not None}
        self.updates: dict[int, Decimal | None] = {}

    def list_with_hourly_rate(self) -> list[Contract]:
        return [c for c in self._contracts.values() if c.hourly_gross_rate is not None]

    def update_smic_ratio(self, document_id: int, ratio: Decimal | None) -> None:
        self.updates[document_id] = ratio


class InMemorySplitRepository:
    def __init__(self, items: Sequence[SplitItem], unlabeled: int = 0) -> None:
        self._items = list(items)
        self._unlabeled = unlabeled
        self.assignment: dict[int, Split] = {}

    def list_labeled(self) -> list[SplitItem]:
        return self._items

    def count_unlabeled(self) -> int:
        return self._unlabeled

    def assign(self, assignment: Mapping[int, Split]) -> None:
        self.assignment = dict(assignment)


class InMemoryDetectionRepository:
    """Documents rangés par split ; `training_samples` ne renvoie que le split `train`."""

    def __init__(
        self,
        by_split: Mapping[Split, Sequence[DetectionDocument]],
        *,
        already_scored: Mapping[Split, set[int]] | None = None,
    ) -> None:
        self._by_split = {split: list(docs) for split, docs in by_split.items()}
        self._already_scored = dict(already_scored or {})

    def documents_in_split(self, split: Split) -> list[DetectionDocument]:
        return self._by_split.get(split, [])

    def document_by_id(self, document_id: int) -> DetectionDocument | None:
        for docs in self._by_split.values():
            for document in docs:
                if document.document_id == document_id:
                    return document
        return None

    def scored_document_ids(
        self, split: Split, source: AssessmentSource, model: str, prompt_version: str
    ) -> set[int]:
        return set(self._already_scored.get(split, set()))

    def training_samples(self) -> list[TrainingSample]:
        return [
            TrainingSample(d.document_id, None, d.label_dataset, d.clauses)
            for d in self._by_split.get(Split.TRAIN, [])
            if d.label_dataset is not None
        ]

    def clause_texts_outside_train(self) -> list[str]:
        held_out = (*self._by_split.get(Split.DEV, []), *self._by_split.get(Split.TEST, []))
        return [clause.text for document in held_out for clause in document.clauses]


class InMemoryToxicityRepository:
    def __init__(self) -> None:
        self.saved: list[ToxicityAssessment] = []

    def save(self, assessments: Sequence[ToxicityAssessment]) -> None:
        self.saved.extend(assessments)

    def list_for_clause(self, clause_id: int) -> list[ToxicityAssessment]:
        return [a for a in self.saved if a.clause_id == clause_id]


class FakeDocumentToxicityDetection:
    """Remplace `DetectToxicity.execute_document` : rejoue un résultat préparé."""

    def __init__(self, result: DocumentDetection) -> None:
        self._result = result
        self.calls: list[int] = []

    def execute_document(self, document_id: int) -> DocumentDetection:
        self.calls.append(document_id)
        return self._result


class FakeDocumentDetector:
    """Rejoue des résultats préparés, un lot par document."""

    def __init__(
        self,
        batches: Sequence[Sequence[ClauseOutcome]],
        *,
        failure: Exception | None = None,
        fail_at: int = 0,
        plan: DetectionPlan | None = None,
    ) -> None:
        self.source = AssessmentSource.RULES
        self.model = "fake"
        self.prompt_version = "v0"
        self._batches = [list(batch) for batch in batches]
        self._failure = failure
        self._fail_at = fail_at
        self._plan = plan
        self.documents: list[DetectionDocument] = []

    def detect_document(self, document: DetectionDocument) -> list[ClauseOutcome]:
        if self._failure is not None and len(self.documents) == self._fail_at:
            raise self._failure
        self.documents.append(document)
        return self._batches[len(self.documents) - 1]

    def plan(self, documents: Sequence[DetectionDocument]) -> DetectionPlan | None:
        return self._plan


class FakeClassifierTrainer:
    def __init__(self) -> None:
        self.samples: list[TrainingSample] = []

    def train(self, samples: Sequence[TrainingSample]) -> TrainingReport:
        self.samples = list(samples)
        return TrainingReport(len(samples), 0, 0, None, None, Path("model.joblib"))


class InMemoryEvaluationRepository:
    def __init__(
        self,
        memberships: Sequence[SplitMembership],
        scores: Mapping[Split, Sequence[ScoredDocument]],
        stats: Sequence[ClauseFlagStat] = (),
    ) -> None:
        self._memberships = list(memberships)
        self._scores = {split: list(items) for split, items in scores.items()}
        self._stats = list(stats)

    def memberships(self) -> list[SplitMembership]:
        return self._memberships

    def scores(self, split: Split) -> list[ScoredDocument]:
        return self._scores.get(split, [])

    def clause_flag_stats(self, split: Split) -> list[ClauseFlagStat]:
        return self._stats


class InMemoryApiQueries:
    """Lectures de l'API en mémoire : filtres et pagination comme la version SQL."""

    def __init__(
        self,
        summaries: Sequence[DocumentSummary] = (),
        details: Sequence[DocumentDetail] = (),
        clauses: Mapping[int, Sequence[ClauseWithAssessments]] | None = None,
        verdicts: Mapping[int, Sequence[MethodVerdictRow]] | None = None,
        disagreements: Sequence[DisagreementRow] = (),
        *,
        stats: DocumentStats | None = None,
    ) -> None:
        self._summaries = list(summaries)
        self._details = {d.document_id: d for d in details}
        self._clauses = {k: list(v) for k, v in (clauses or {}).items()}
        self._verdicts = {k: list(v) for k, v in (verdicts or {}).items()}
        self._disagreements = list(disagreements)
        self._stats = stats or DocumentStats(0, 0, 0, 0)
        self.last_filters: DocumentFilter | None = None

    def list_documents(
        self, filters: DocumentFilter, *, limit: int, offset: int
    ) -> tuple[list[DocumentSummary], int]:
        self.last_filters = filters
        disagreeing_documents = {d.document_id for d in self._disagreements}
        matching = [
            s
            for s in self._summaries
            if filters.split in (None, s.split)
            and filters.contract_type in (None, s.contract_type)
            and filters.origin in (None, s.origin)
            and (not filters.search or filters.search.lower() in s.filename.lower())
            and (filters.level_min is None or (s.max_level or 0) >= filters.level_min)
            and (filters.level_max is None or (s.max_level or 0) <= filters.level_max)
            and filters.verdict_type in (None, s.verdict_type)
            and (not filters.disagreement_only or s.document_id in disagreeing_documents)
        ]
        if filters.sort == "max_level":
            matching.sort(key=lambda s: s.max_level or 0, reverse=filters.order != "asc")
        return matching[offset : offset + limit], len(matching)

    def document_stats(self) -> DocumentStats:
        return self._stats

    def get_document(self, document_id: int) -> DocumentDetail | None:
        return self._details.get(document_id)

    def list_clauses(
        self, document_id: int, source: str | None
    ) -> list[ClauseWithAssessments] | None:
        if document_id not in self._details:
            return None
        return [
            ClauseWithAssessments(
                c.clause,
                tuple(a for a in c.assessments if source in (None, a.source)),
            )
            for c in self._clauses.get(document_id, [])
        ]

    def list_verdict_rows(self, document_id: int) -> list[MethodVerdictRow] | None:
        if document_id not in self._details:
            return None
        return self._verdicts.get(document_id, [])

    def clause_exists(self, clause_id: int) -> bool:
        return any(c.clause.clause_id == clause_id for cs in self._clauses.values() for c in cs)

    def list_disagreements(
        self, *, unverified_only: bool, min_gap: int, limit: int, offset: int
    ) -> tuple[list[DisagreementRow], int]:
        matching = [
            d
            for d in self._disagreements
            if (d.nb_types > 1 or d.gap >= min_gap) and (not unverified_only or not d.verified)
        ]
        matching.sort(key=lambda d: (d.verified, -d.gap, d.clause_id))
        return matching[offset : offset + limit], len(matching)


class FakeHealthProbe:
    def __init__(self, status: str = "ok") -> None:
        self._status = status

    def database_status(self) -> str:
        return self._status


class InMemoryDatasetRepository:
    """Documents et textes en mémoire ; `groups` garde le dernier `assign_groups`."""

    def __init__(
        self, documents: Sequence[DatasetDocument] = (), texts: Sequence[DocumentText] = ()
    ) -> None:
        self._documents = list(documents)
        self._texts = list(texts)
        self.groups: dict[int, str | None] = {}

    def list_documents(self) -> list[DatasetDocument]:
        return self._documents

    def list_texts(self) -> list[DocumentText]:
        return self._texts

    def assign_groups(self, groups: Mapping[int, str | None]) -> None:
        self.groups = dict(groups)


class FakeShortcutBaseline:
    def __init__(self, score: ShortcutScore) -> None:
        self._score = score

    def evaluate(self, documents: Sequence[DatasetDocument], *, seed: int) -> ShortcutScore:
        return self._score
