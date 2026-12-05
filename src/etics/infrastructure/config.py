"""Configuration par variables d'environnement (annexe B)."""

from pathlib import Path
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres du projet ; `.env` est lu s'il existe, jamais commité."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = ""
    groq_api_key: str = ""
    llm_backend: Literal["groq", "stub"] = "groq"
    groq_model_ingestion: str = "openai/gpt-oss-20b"
    groq_model_detection: str = "openai/gpt-oss-120b"
    groq_model_chat: str = "openai/gpt-oss-20b"
    groq_structured_mode: Literal["json_schema", "json_object"] = "json_object"
    groq_max_retries: int = 5
    groq_tokens_per_minute: int = 6000
    llm_max_calls_per_run: int = 200
    llm_token_budget: int = 150_000
    llm_cache_dir: Path = Path("data/llm_cache")
    ocr_enabled: bool = False
    dataset_dir: Path = Path("dataset")
    new_documents_subdir: str = "new"
    upload_max_mb: int = 20
    legal_pdf_dir: Path = Path("legal")
    label_folders: Annotated[list[str], NoDecode] = ["toxique", "non_toxique"]
    chat_max_history_turns: int = 6
    chat_max_context_chunks: int = 8
    chat_min_retrieval_score: float = 0.0
    chroma_path: Path = Path("data/chroma")
    embedding_model: str = "intfloat/multilingual-e5-base"
    data_dir: Path = Path("data")
    log_level: str = "INFO"

    @field_validator("label_folders", mode="before")
    @classmethod
    def _split_folders(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value
