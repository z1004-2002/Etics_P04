"""Composition root : seul endroit où l'on instancie les adaptateurs concrets."""

from pathlib import Path

import groq

from etics.application.errors import LLMUnavailableError
from etics.application.use_cases.extract_contract import ExtractContract
from etics.application.use_cases.inspect_document import InspectDocument
from etics.application.use_cases.preview_extraction import PreviewExtraction
from etics.infrastructure.config import Settings
from etics.infrastructure.extraction.file_text_extractor import FileTextExtractor
from etics.infrastructure.extraction.ocr import TesseractOcr
from etics.infrastructure.extraction.paragraph_splitter import BlankLineParagraphSplitter
from etics.infrastructure.extraction.regex_anonymizer import RegexAnonymizer
from etics.infrastructure.llm.cache import DiskLlmCache
from etics.infrastructure.llm.groq_client import GroqLLMClient
from etics.infrastructure.llm.prompt_provider import FilePromptProvider
from etics.infrastructure.llm.rate_limiter import TokenRateLimiter
from etics.infrastructure.llm.usage import LLMUsageTracker, TokenLog
from etics.infrastructure.system_clock import SystemClock

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"
TOKEN_LOG_NAME = "token_usage.jsonl"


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


def build_llm_client(settings: Settings, model_id: str) -> GroqLLMClient:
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
