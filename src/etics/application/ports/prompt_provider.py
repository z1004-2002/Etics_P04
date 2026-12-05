"""Port de chargement des prompts versionnés."""

from typing import Protocol

from etics.application.dto import PromptTemplate


class PromptProvider(Protocol):
    def load(self, name: str) -> PromptTemplate: ...
