"""Composition root : seul endroit où l'on instancie les adaptateurs concrets."""

from pathlib import Path

import groq
from sqlalchemy import Engine

from etics.application.errors import LLMUnavailableError
from etics.application.label_folders import LabelFolders
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.repositories import IngestionRepository, LegalReferenceRepository
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from etics.application.use_cases.browse_documents import BrowseDocuments
from etics.application.use_cases.compute_quality import ComputeQuality
from etics.application.use_cases.extract_contract import ExtractContract
from etics.application.use_cases.ingest_document import IngestDocument
from etics.application.use_cases.ingest_folder import IngestFolder
from etics.application.use_cases.inspect_document import InspectDocument
from etics.application.use_cases.load_legal_reference import LoadLegalReference
from etics.application.use_cases.preview_extraction import PreviewExtraction
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.infrastructure.config import Settings
from etics.infrastructure.extraction.file_inventory import FileSystemInventory
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.ocr import TesseractOcr
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer
from etics.infrastructure.legal.article_parser import RegexLegalArticleParser
from etics.infrastructure.llm.cache import DiskLlmCache
from etics.infrastructure.llm.groq_client import GroqLLMClient
from etics.infrastructure.llm.prompt_provider import FilePromptProvider
from etics.infrastructure.llm.rate_limiter import TokenRateLimiter
from etics.infrastructure.llm.stub_client import StubLLMClient
from etics.infrastructure.llm.usage import LLMUsageTracker, TokenLog
from etics.infrastructure.persistence.database import create_db_engine
from etics.infrastructure.persistence.document_queries import (
    PostgresDocumentQueries,
    UnconfiguredDocumentQueries,
)
from etics.infrastructure.persistence.ingestion_repository import PostgresIngestionRepository
from etics.infrastructure.persistence.other_repositories import PostgresLegalReferenceRepository
from etics.infrastructure.persistence.unconfigured import (
    UnconfiguredIngestionRepository,
    UnconfiguredLegalReferenceRepository,
)
from etics.infrastructure.quality_config import load_quality_config
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.infrastructure.system_clock import SystemClock
from etics.infrastructure.vector.chroma_store import ChromaStore
from etics.infrastructure.vector.e5_embedder import E5Embedder

REPO_ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = REPO_ROOT / "prompts"
QUALITY_CONFIG = REPO_ROOT / "config" / "quality.yaml"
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
        limiter=TokenRateLimiter(settings.groq_tokens_per_minute),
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


def build_analyze_uploaded_document(settings: Settings) -> AnalyzeUploadedDocument:
    """Analyse (ingestion) des fichiers rangés dans `<DATASET_DIR>/<NEW_DOCUMENTS_SUBDIR>`."""
    return AnalyzeUploadedDocument(
        ingest=build_ingest_folder(settings),
        directory=settings.dataset_dir / settings.new_documents_subdir,
    )


def build_browse_documents(settings: Settings) -> BrowseDocuments:
    if not settings.database_url:
        return BrowseDocuments(queries=UnconfiguredDocumentQueries())
    return BrowseDocuments(queries=PostgresDocumentQueries(create_db_engine(settings.database_url)))


def build_load_legal_reference(settings: Settings) -> LoadLegalReference:
    repository: LegalReferenceRepository = UnconfiguredLegalReferenceRepository()
    if settings.database_url:
        repository = PostgresLegalReferenceRepository(create_db_engine(settings.database_url))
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
