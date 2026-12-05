"""Extraction pilotée par le LLM (implémente `ContractExtractor`)."""

from etics.application.dto import AnonymizedDocument, ContractExtraction
from etics.application.ports.llm_client import LLMClient


class ExtractContract:
    """Extraction pilotée par le LLM (implémente `ContractExtractor`)."""

    def __init__(self, *, llm: LLMClient) -> None:
        self._llm = llm

    def execute(self, document: AnonymizedDocument) -> ContractExtraction:
        raise NotImplementedError("TODO(M5)")
