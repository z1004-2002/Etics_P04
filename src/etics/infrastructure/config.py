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
    # Écart minimal entre deux appels : protège d'une limite serveur en requêtes/minute,
    # non surveillée par le plafond de jetons seul.
    groq_min_interval_seconds: float = 2.0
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
    split_train_pct: int = 80
    split_dev_pct: int = 10
    split_test_pct: int = 10
    split_seed: int = 42
    # À calibrer sur les documents réels (M13) : 3-grammes de mots, Jaccard ≥ seuil.
    near_duplicate_threshold: float = 0.8
    near_duplicate_ngram: int = 3
    shortcut_max_accuracy: float = 0.75
    # TODO(M15) : le seuil de verdict est choisi sur `dev`, jamais sur `test`.
    verdict_threshold_level: int = 50
    # Écart (en points) à partir duquel deux méthodes d'accord sur le type comptent comme
    # désaccord ; au-delà, un type différent suffit déjà. À calibrer par l'équipe.
    disagreement_min_gap: int = 20
    classifier_threshold: float = 0.5
    classifier_regularization: float = 1.0
    classifier_cv_folds: int = 5
    classifier_model_path: Path = Path("data/models/document_classifier.joblib")
    detection_rag_limit: int = 3
    fewshot_k: int = 4
    fewshot_leak_similarity: float = 0.8
    evaluation_min_precision: float = 0.7
    evaluation_bootstrap_resamples: int = 1000
    dwh_schema: str = "dwh"
    cors_origins: Annotated[list[str], NoDecode] = []
    embedding_model: str = "intfloat/multilingual-e5-base"
    smic_reference_name: str = "smic_horaire_brut"
    data_dir: Path = Path("data")
    log_level: str = "INFO"

    @field_validator("label_folders", "cors_origins", mode="before")
    @classmethod
    def _split_list(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value
