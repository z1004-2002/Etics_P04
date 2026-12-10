"""Composition root : seul endroit où l'on instancie les adaptateurs concrets."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import groq
from sqlalchemy import Engine

from etics.application.document_detectors import (
    ClassifierDocumentDetector,
    PerClauseDocumentDetector,
)
from etics.application.dto import DocumentDetection
from etics.application.errors import LLMUnavailableError
from etics.application.label_folders import LabelFolders
from etics.application.llm_detector import LlmRagFewshotDetector
from etics.application.ports.api_queries import ApiQueries, HealthProbe
from etics.application.ports.contract_repository import ContractRepository
from etics.application.ports.dataset_repository import DatasetRepository
from etics.application.ports.detection_repository import DetectionRepository, SplitRepository
from etics.application.ports.evaluation_repository import EvaluationRepository, WarehouseLoader
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.repositories import (
    IngestionRepository,
    LegalReferenceRepository,
    ToxicityRepository,
)
from etics.application.ports.review_sheet import ReviewQueries
from etics.application.ports.toxicity_detector import DocumentDetector
from etics.application.token_usage import TokenTotals
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from etics.application.use_cases.ask_question import AskQuestion
from etics.application.use_cases.assign_splits import AssignSplits
from etics.application.use_cases.browse_documents import BrowseDocuments
from etics.application.use_cases.check_health import CheckHealth
from etics.application.use_cases.compute_quality import ComputeQuality
from etics.application.use_cases.dataset_quality import (
    AnalyzeDataset,
    CheckShortcuts,
    GroupNearDuplicates,
)
from etics.application.use_cases.detect_toxicity import DetectToxicity
from etics.application.use_cases.evaluate_methods import EvaluateMethods
from etics.application.use_cases.extract_contract import ExtractContract
from etics.application.use_cases.ingest_document import IngestDocument
from etics.application.use_cases.ingest_folder import IngestFolder
from etics.application.use_cases.inspect_document import InspectDocument
from etics.application.use_cases.load_legal_reference import LoadLegalReference
from etics.application.use_cases.load_warehouse import LoadWarehouse
from etics.application.use_cases.preview_extraction import PreviewExtraction
from etics.application.use_cases.query_documents import QueryDocuments
from etics.application.use_cases.recompute_smic_ratios import RecomputeSmicRatios
from etics.application.use_cases.review_clause import ReviewClause
from etics.application.use_cases.review_sample import ExportReviewSample, ImportReview
from etics.application.use_cases.sample_legal_articles import SampleLegalArticlesForVerification
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.application.use_cases.train_document_classifier import TrainDocumentClassifier
from etics.application.use_cases.verify_extraction import (
    MeasureExtractionAccuracy,
    SampleForVerification,
)
from etics.domain.services.document_verdict import MaxLevelPolicy
from etics.domain.services.splitting import SplitRatios
from etics.infrastructure.config import Settings
from etics.infrastructure.detection_config import load_rules_detector
from etics.infrastructure.evaluation_export import CsvEvaluationExport
from etics.infrastructure.extraction.file_inventory import FileSystemInventory
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.ocr import TesseractOcr
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer
from etics.infrastructure.legal.article_parser import RegexLegalArticleParser
from etics.infrastructure.llm.cache import DiskLlmCache
from etics.infrastructure.llm.fewshot_library import load_fewshot_library
from etics.infrastructure.llm.groq_client import GroqLLMClient
from etics.infrastructure.llm.prompt_provider import FilePromptProvider
from etics.infrastructure.llm.rate_limiter import TokenRateLimiter
from etics.infrastructure.llm.stub_client import StubLLMClient
from etics.infrastructure.llm.usage import LLMUsageTracker, TokenLog, summarize_token_log
from etics.infrastructure.ml.embeddings_classifier import EmbeddingsDocumentClassifier
from etics.infrastructure.ml.shortcut_baseline import SklearnShortcutBaseline
from etics.infrastructure.persistence.api_queries import (
    PostgresApiQueries,
    PostgresHealthProbe,
    UnconfiguredApiQueries,
    UnconfiguredHealthProbe,
)
from etics.infrastructure.persistence.contract_repository import PostgresContractRepository
from etics.infrastructure.persistence.database import create_db_engine
from etics.infrastructure.persistence.dataset_repository import (
    PostgresDatasetRepository,
    PostgresReviewQueries,
)
from etics.infrastructure.persistence.detection_repository import (
    PostgresDetectionRepository,
    PostgresSplitRepository,
)
from etics.infrastructure.persistence.document_queries import (
    PostgresDocumentQueries,
    UnconfiguredDocumentQueries,
)
from etics.infrastructure.persistence.evaluation_repository import (
    PostgresEvaluationRepository,
    PostgresWarehouseLoader,
)
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.persistence.other_repositories import (
    PostgresLegalReferenceRepository,
    PostgresToxicityRepository,
)
from etics.infrastructure.persistence.unconfigured import (
    UnconfiguredContractRepository,
    UnconfiguredDatasetRepository,
    UnconfiguredDetectionRepository,
    UnconfiguredEvaluationRepository,
    UnconfiguredIngestionRepository,
    UnconfiguredLegalReferenceRepository,
    UnconfiguredReviewQueries,
    UnconfiguredSplitRepository,
    UnconfiguredToxicityRepository,
    UnconfiguredWarehouseLoader,
)
from etics.infrastructure.quality_config import load_quality_config
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.infrastructure.review_sheet import CsvReviewSheet
from etics.infrastructure.system_clock import SystemClock
from etics.infrastructure.vector.chroma_store import ChromaStore
from etics.infrastructure.vector.e5_embedder import E5Embedder
from etics.infrastructure.verification_sheet import CsvVerificationSheet

REPO_ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = REPO_ROOT / "prompts"
QUALITY_CONFIG = REPO_ROOT / "config" / "quality.yaml"
DETECTION_CONFIG = REPO_ROOT / "config" / "detection.yaml"
FEWSHOT_LIBRARY = PROMPTS_DIR / "fewshot_examples.yaml"
TOKEN_LOG_NAME = "token_usage.jsonl"
# Formats que `FileTextExtractor` sait lire.
UPLOAD_EXTENSIONS = (".pdf", ".docx", ".txt")


def load_settings() -> Settings:
    """Paramètres lus depuis l'environnement et `.env`."""
    return Settings()


def _build_text_extractor(settings: Settings) -> FileTextExtractor:
    return FileTextExtractor(ocr=TesseractOcr() if settings.ocr_enabled else None)


def build_inspect_document(settings: Settings) -> InspectDocument:
    return InspectDocument(
        text_extractor=_build_text_extractor(settings),
        anonymizer=RegexAnonymizer(),
        splitter=BlankLineParagraphSplitter(),
    )


def _groq_sdk_factory(api_key: str) -> groq.Groq:
    if not api_key:
        raise LLMUnavailableError("GROQ_API_KEY n'est pas défini (voir .env.example).")
    # Les reprises sur 429 sont gérées par GroqLLMClient : on désactive celles du SDK.
    return groq.Groq(api_key=api_key, max_retries=0)


def build_llm_client(settings: Settings, model_id: str) -> LLMClient:
    if settings.llm_backend == "stub":
        return StubLLMClient()
    return GroqLLMClient(
        sdk_factory=lambda: _groq_sdk_factory(settings.groq_api_key),
        model_id=model_id,
        cache=DiskLlmCache(settings.llm_cache_dir),
        limiter=TokenRateLimiter(
            settings.groq_tokens_per_minute, min_interval=settings.groq_min_interval_seconds
        ),
        tracker=LLMUsageTracker(settings.llm_max_calls_per_run, settings.llm_token_budget),
        token_log=TokenLog(settings.llm_cache_dir / TOKEN_LOG_NAME),
        structured_mode=settings.groq_structured_mode,
        max_retries=settings.groq_max_retries,
    )


def build_extract_contract(settings: Settings) -> ExtractContract:
    return ExtractContract(
        llm=build_llm_client(settings, settings.groq_model_ingestion),
        prompts=FilePromptProvider(PROMPTS_DIR),
        clock=SystemClock(),
    )


def build_preview_extraction(settings: Settings) -> PreviewExtraction:
    return PreviewExtraction(
        text_extractor=_build_text_extractor(settings),
        anonymizer=RegexAnonymizer(),
        splitter=BlankLineParagraphSplitter(),
        extractor=build_extract_contract(settings),
    )


def _build_repository(settings: Settings) -> IngestionRepository:
    if not settings.database_url:
        return UnconfiguredIngestionRepository()
    engine: Engine = create_db_engine(settings.database_url)
    return PostgresIngestionRepository(engine)


def build_ingest_folder(settings: Settings) -> IngestFolder:
    text_extractor = _build_text_extractor(settings)
    extractor = build_extract_contract(settings)
    ingest = IngestDocument(
        text_extractor=text_extractor,
        anonymizer=RegexAnonymizer(),
        splitter=BlankLineParagraphSplitter(),
        contract_extractor=extractor,
        quality=ComputeQuality(config=load_quality_config(QUALITY_CONFIG)),
        repository=_build_repository(settings),
        clock=SystemClock(),
    )
    return IngestFolder(
        inventory=FileSystemInventory(),
        text_extractor=text_extractor,
        ingest=ingest,
        planner=extractor,
        label_folders=LabelFolders.from_names(settings.label_folders),
    )


def build_store_uploaded_document(settings: Settings) -> StoreUploadedDocument:
    """Les documents déposés sont rangés dans `<DATASET_DIR>/<NEW_DOCUMENTS_SUBDIR>`."""
    directory = settings.dataset_dir / settings.new_documents_subdir
    return StoreUploadedDocument(
        store=FileSystemRawDocumentStore(directory),
        allowed_extensions=UPLOAD_EXTENSIONS,
        max_bytes=settings.upload_max_mb * 1024 * 1024,
    )


class _LazyProductionDetection:
    """Construit `DetectToxicity` au premier appel seulement : la construction lit la base
    (fuite few-shot), ce qui échouerait au démarrage de l'API si `DATABASE_URL` est absent,
    avant même qu'un document soit importé."""

    def __init__(self, settings: Settings, method: "DetectionMethod") -> None:
        self._settings = settings
        self._method = method
        self._detect: DetectToxicity | None = None

    def execute_document(self, document_id: int) -> DocumentDetection:
        if self._detect is None:
            self._detect = build_detect_toxicity(self._settings, self._method)
        return self._detect.execute_document(document_id)


def build_analyze_uploaded_document(settings: Settings) -> AnalyzeUploadedDocument:
    """Ingestion puis détection (méthode de production, ADR 0004) des fichiers déposés
    dans `<DATASET_DIR>/<NEW_DOCUMENTS_SUBDIR>`."""
    return AnalyzeUploadedDocument(
        ingest=build_ingest_folder(settings),
        detection=_LazyProductionDetection(settings, DetectionMethod.LLM_RAG_FEWSHOT),
        directory=settings.dataset_dir / settings.new_documents_subdir,
    )


def build_browse_documents(settings: Settings) -> BrowseDocuments:
    if not settings.database_url:
        return BrowseDocuments(queries=UnconfiguredDocumentQueries())
    return BrowseDocuments(queries=PostgresDocumentQueries(create_db_engine(settings.database_url)))


def _build_legal_reference_repository(settings: Settings) -> LegalReferenceRepository:
    engine = _engine_or_none(settings)
    if engine:
        return PostgresLegalReferenceRepository(engine)
    return UnconfiguredLegalReferenceRepository()


def build_load_legal_reference(settings: Settings) -> LoadLegalReference:
    repository = _build_legal_reference_repository(settings)
    return LoadLegalReference(
        inventory=FileSystemInventory(),
        text_extractor=_build_text_extractor(settings),
        parser=RegexLegalArticleParser(),
        repository=repository,
        embedder=E5Embedder(settings.embedding_model),
        store=ChromaStore(settings.chroma_path),
    )


def build_search_legal_reference(settings: Settings) -> SearchLegalReference:
    return SearchLegalReference(
        embedder=E5Embedder(settings.embedding_model), store=ChromaStore(settings.chroma_path)
    )


class DetectionMethod(StrEnum):
    RULES = "rules"
    EMBEDDINGS = "embeddings"
    LLM_ZERO = "llm_zero"
    LLM_FEWSHOT = "llm_fewshot"
    LLM_RAG = "llm_rag"
    LLM_RAG_FEWSHOT = "llm_rag_fewshot"


_LLM_OPTIONS = {
    DetectionMethod.LLM_ZERO: (False, False),
    DetectionMethod.LLM_FEWSHOT: (False, True),
    DetectionMethod.LLM_RAG: (True, False),
    DetectionMethod.LLM_RAG_FEWSHOT: (True, True),
}


def _engine_or_none(settings: Settings) -> Engine | None:
    return create_db_engine(settings.database_url) if settings.database_url else None


def _build_split_repository(settings: Settings) -> SplitRepository:
    engine = _engine_or_none(settings)
    return PostgresSplitRepository(engine) if engine else UnconfiguredSplitRepository()


def _build_detection_repository(settings: Settings) -> DetectionRepository:
    engine = _engine_or_none(settings)
    return PostgresDetectionRepository(engine) if engine else UnconfiguredDetectionRepository()


def _build_toxicity_repository(settings: Settings) -> ToxicityRepository:
    engine = _engine_or_none(settings)
    return PostgresToxicityRepository(engine) if engine else UnconfiguredToxicityRepository()


def build_sample_for_verification(settings: Settings) -> SampleForVerification:
    engine = _engine_or_none(settings)
    queries: ApiQueries = PostgresApiQueries(engine) if engine else UnconfiguredApiQueries()
    config = load_quality_config(QUALITY_CONFIG)
    return SampleForVerification(
        queries=queries, sheet=CsvVerificationSheet(), fields=config.tracked_fields
    )


def build_measure_extraction_accuracy() -> MeasureExtractionAccuracy:
    return MeasureExtractionAccuracy(sheet=CsvVerificationSheet())


def build_sample_legal_articles(settings: Settings) -> SampleLegalArticlesForVerification:
    return SampleLegalArticlesForVerification(
        repository=_build_legal_reference_repository(settings), sheet=CsvVerificationSheet()
    )


def _build_contract_repository(settings: Settings) -> ContractRepository:
    engine = _engine_or_none(settings)
    return PostgresContractRepository(engine) if engine else UnconfiguredContractRepository()


def build_recompute_smic_ratios(settings: Settings) -> RecomputeSmicRatios:
    return RecomputeSmicRatios(
        contracts=_build_contract_repository(settings),
        references=_build_legal_reference_repository(settings),
        name=settings.smic_reference_name,
    )


def _build_dataset_repository(settings: Settings) -> DatasetRepository:
    engine = _engine_or_none(settings)
    return PostgresDatasetRepository(engine) if engine else UnconfiguredDatasetRepository()


def build_analyze_dataset(settings: Settings) -> AnalyzeDataset:
    return AnalyzeDataset(repository=_build_dataset_repository(settings))


def build_group_near_duplicates(settings: Settings) -> GroupNearDuplicates:
    return GroupNearDuplicates(
        repository=_build_dataset_repository(settings),
        threshold=settings.near_duplicate_threshold,
        ngram=settings.near_duplicate_ngram,
    )


def build_check_shortcuts(settings: Settings) -> CheckShortcuts:
    return CheckShortcuts(
        repository=_build_dataset_repository(settings),
        baseline=SklearnShortcutBaseline(cv_folds=settings.classifier_cv_folds),
        max_accuracy=settings.shortcut_max_accuracy,
        seed=settings.split_seed,
    )


def build_export_review(settings: Settings) -> ExportReviewSample:
    engine = _engine_or_none(settings)
    queries: ReviewQueries = (
        PostgresReviewQueries(engine) if engine else UnconfiguredReviewQueries()
    )
    return ExportReviewSample(queries=queries, sheet=CsvReviewSheet())


def build_import_review(settings: Settings) -> ImportReview:
    engine = _engine_or_none(settings)
    queries: ApiQueries = PostgresApiQueries(engine) if engine else UnconfiguredApiQueries()
    review = ReviewClause(
        queries=queries, toxicity=_build_toxicity_repository(settings), clock=SystemClock()
    )
    return ImportReview(sheet=CsvReviewSheet(), review=review)


def build_assign_splits(settings: Settings) -> AssignSplits:
    ratios = SplitRatios(settings.split_train_pct, settings.split_dev_pct, settings.split_test_pct)
    return AssignSplits(repository=_build_split_repository(settings), ratios=ratios)


def _build_classifier(settings: Settings) -> EmbeddingsDocumentClassifier:
    return EmbeddingsDocumentClassifier(
        embedder=E5Embedder(settings.embedding_model),
        model_path=settings.classifier_model_path,
        threshold=settings.classifier_threshold,
        seed=settings.split_seed,
        regularization=settings.classifier_regularization,
        cv_folds=settings.classifier_cv_folds,
    )


def build_train_classifier(settings: Settings) -> TrainDocumentClassifier:
    return TrainDocumentClassifier(
        repository=_build_detection_repository(settings), trainer=_build_classifier(settings)
    )


def _build_llm_detector(
    settings: Settings, repository: DetectionRepository, method: DetectionMethod
) -> LlmRagFewshotDetector:
    use_rag, use_fewshot = _LLM_OPTIONS[method]
    embedder = E5Embedder(settings.embedding_model)
    library = load_fewshot_library(FEWSHOT_LIBRARY)
    return LlmRagFewshotDetector(
        llm=build_llm_client(settings, settings.groq_model_detection),
        prompts=FilePromptProvider(PROMPTS_DIR),
        embedder=embedder,
        library=library,
        retriever=build_search_legal_reference(settings) if use_rag else None,
        use_rag=use_rag,
        use_fewshot=use_fewshot,
        rag_limit=settings.detection_rag_limit,
        fewshot_k=settings.fewshot_k,
        protected_texts=repository.clause_texts_outside_train() if use_fewshot else (),
        leak_similarity=settings.fewshot_leak_similarity,
    )


def _build_document_detector(
    settings: Settings, repository: DetectionRepository, method: DetectionMethod
) -> DocumentDetector:
    if method is DetectionMethod.RULES:
        return PerClauseDocumentDetector(load_rules_detector(DETECTION_CONFIG))
    if method is DetectionMethod.EMBEDDINGS:
        return ClassifierDocumentDetector(_build_classifier(settings))
    return PerClauseDocumentDetector(_build_llm_detector(settings, repository, method))


def build_detect_toxicity(settings: Settings, method: DetectionMethod) -> DetectToxicity:
    repository = _build_detection_repository(settings)
    return DetectToxicity(
        repository=repository,
        toxicity=_build_toxicity_repository(settings),
        detector=_build_document_detector(settings, repository, method),
        policy=MaxLevelPolicy(settings.verdict_threshold_level),
    )


def _build_evaluation_repository(settings: Settings) -> EvaluationRepository:
    engine = _engine_or_none(settings)
    return PostgresEvaluationRepository(engine) if engine else UnconfiguredEvaluationRepository()


def build_evaluate_methods(settings: Settings) -> EvaluateMethods:
    return EvaluateMethods(
        repository=_build_evaluation_repository(settings),
        min_precision=settings.evaluation_min_precision,
        bootstrap_resamples=settings.evaluation_bootstrap_resamples,
        bootstrap_seed=settings.split_seed,
    )


def build_evaluation_export() -> CsvEvaluationExport:
    return CsvEvaluationExport()


def build_token_usage_summary(settings: Settings) -> dict[str, TokenTotals]:
    return summarize_token_log(settings.llm_cache_dir / TOKEN_LOG_NAME)


def build_load_warehouse(settings: Settings) -> LoadWarehouse:
    engine = _engine_or_none(settings)
    loader: WarehouseLoader = UnconfiguredWarehouseLoader()
    if engine:
        loader = PostgresWarehouseLoader(engine, settings.dwh_schema)
    return LoadWarehouse(loader=loader)


@dataclass(frozen=True)
class ApiServices:
    """Cas d'usage exposés par l'API ; construits sans connexion (la base est jointe à l'appel)."""

    documents: QueryDocuments
    review: ReviewClause
    evaluate: EvaluateMethods
    upload: StoreUploadedDocument
    analyze: AnalyzeUploadedDocument
    health: CheckHealth
    chat: AskQuestion


def _build_api_queries(settings: Settings) -> ApiQueries:
    engine = _engine_or_none(settings)
    if not engine:
        return UnconfiguredApiQueries()
    return PostgresApiQueries(
        engine,
        verdict_threshold=settings.verdict_threshold_level,
        disagreement_min_gap=settings.disagreement_min_gap,
    )


def _build_query_documents(settings: Settings) -> QueryDocuments:
    return QueryDocuments(
        queries=_build_api_queries(settings),
        policy=MaxLevelPolicy(settings.verdict_threshold_level),
        disagreement_min_gap=settings.disagreement_min_gap,
    )


def build_ask_question(settings: Settings) -> AskQuestion:
    return AskQuestion(
        llm=build_llm_client(settings, settings.groq_model_chat),
        embedder=E5Embedder(settings.embedding_model),
        legal_search=build_search_legal_reference(settings),
        documents=_build_query_documents(settings),
        prompts=FilePromptProvider(PROMPTS_DIR),
        max_context_chunks=settings.chat_max_context_chunks,
        min_retrieval_score=settings.chat_min_retrieval_score,
        max_history_turns=settings.chat_max_history_turns,
    )


def build_api_services(settings: Settings) -> ApiServices:
    queries = _build_api_queries(settings)
    engine = _engine_or_none(settings)
    probe: HealthProbe = PostgresHealthProbe(engine) if engine else UnconfiguredHealthProbe()
    return ApiServices(
        documents=_build_query_documents(settings),
        review=ReviewClause(
            queries=queries, toxicity=_build_toxicity_repository(settings), clock=SystemClock()
        ),
        evaluate=build_evaluate_methods(settings),
        upload=build_store_uploaded_document(settings),
        analyze=build_analyze_uploaded_document(settings),
        health=CheckHealth(
            probe=probe,
            llm_backend=settings.llm_backend,
            llm_model=settings.groq_model_detection,
            llm_max_calls_per_run=settings.llm_max_calls_per_run,
            llm_token_budget=settings.llm_token_budget,
        ),
        chat=build_ask_question(settings),
    )
