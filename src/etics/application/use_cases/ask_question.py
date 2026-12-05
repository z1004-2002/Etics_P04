"""Chatbot ancré sur le contrat ou le référentiel juridique."""

from etics.application.ports.embedder import Embedder
from etics.application.ports.llm_client import LLMClient
from etics.application.ports.vector_store import VectorStore


class AskQuestion:
    """Chatbot ancré sur le contrat ou le référentiel juridique."""

    def __init__(self, *, llm: LLMClient, embedder: Embedder, vector_store: VectorStore) -> None:
        self._llm = llm
        self._embedder = embedder
        self._vector_store = vector_store

    def execute(self, question: str) -> str:
        raise NotImplementedError("TODO(M19)")
