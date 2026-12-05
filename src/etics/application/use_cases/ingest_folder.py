"""Cas d'usage : ingestion d'un dossier de contrats, avec étiquette déduite du dossier parent."""

import logging
from collections import defaultdict
from pathlib import Path

from etics.application.dto import (
    ExtractedText,
    IngestItem,
    IngestReport,
    IngestRequest,
    IngestStatus,
)
from etics.application.errors import (
    LLMBudgetExceededError,
    LLMUnavailableError,
    TextExtractionError,
)
from etics.application.label_folders import LabelFolders
from etics.application.ports.contract_extractor import ExtractionPlanner
from etics.application.ports.document_inventory import DocumentInventory
from etics.application.ports.text_extractor import TextExtractor
from etics.application.use_cases.ingest_document import IngestDocument
from etics.domain.value_objects import LabelDataset

logger = logging.getLogger(__name__)


class IngestFolder:
    """Inventaire → extraction du texte → contrôle des étiquettes → ingestion de chaque document."""

    def __init__(
        self,
        *,
        inventory: DocumentInventory,
        text_extractor: TextExtractor,
        ingest: IngestDocument,
        planner: ExtractionPlanner,
        label_folders: LabelFolders,
    ) -> None:
        self._inventory = inventory
        self._text_extractor = text_extractor
        self._ingest = ingest
        self._planner = planner
        self._label_folders = label_folders

    def execute(self, folder: Path, *, dry_run: bool = False) -> IngestReport:
        return self.execute_paths(self._inventory.list_documents(folder), dry_run=dry_run)

    def execute_paths(self, paths: list[Path], *, dry_run: bool = False) -> IngestReport:
        """Ingère des fichiers précis (même traitement qu'un dossier)."""
        extracted, failures = self._read_all(paths)
        conflicts = self._label_conflicts(extracted)
        items: list[IngestItem] = []
        stopped: str | None = None
        for path in sorted({*extracted, *failures}):
            label = self._label_folders.resolve(path)
            warning = None if label else f"dossier parent inconnu : « {path.parent.name} »"
            rejection = failures.get(path) or conflicts.get(path)
            if rejection is not None:
                status, reason = IngestStatus.REJECTED, rejection
            elif stopped is not None:
                status, reason = IngestStatus.NOT_PROCESSED, stopped
            elif dry_run:
                status, reason = IngestStatus.PLANNED, None
            else:
                item, stopped = self._ingest_one(path, label, extracted[path], warning)
                items.append(item)
                continue
            items.append(IngestItem(path, label, status, None, reason, warning))
        if dry_run:
            return self._plan(items, extracted)
        return IngestReport(tuple(items))

    def _read_all(self, paths: list[Path]) -> tuple[dict[Path, ExtractedText], dict[Path, str]]:
        extracted: dict[Path, ExtractedText] = {}
        failures: dict[Path, str] = {}
        for path in paths:
            try:
                extracted[path] = self._text_extractor.extract(path)
            except TextExtractionError as error:
                failures[path] = str(error)
        return extracted, failures

    def _label_conflicts(self, extracted: dict[Path, ExtractedText]) -> dict[Path, str]:
        """Un même `sha256` rangé dans deux dossiers d'étiquettes différentes : rejet bloquant."""
        by_hash: dict[str, list[Path]] = defaultdict(list)
        for path, text in extracted.items():
            by_hash[text.sha256].append(path)
        conflicts: dict[Path, str] = {}
        for paths in by_hash.values():
            labels = {self._label_folders.resolve(p) for p in paths} - {None}
            if len(labels) > 1:
                reason = "même sha256 présent dans deux dossiers d'étiquettes différentes"
                conflicts.update(dict.fromkeys(paths, reason))
        return conflicts

    def _ingest_one(
        self, path: Path, label: LabelDataset | None, extracted: ExtractedText, warning: str | None
    ) -> tuple[IngestItem, str | None]:
        """Renvoie l'item et, si le LLM n'est plus utilisable, le motif d'arrêt du dossier."""
        try:
            outcome = self._ingest.execute_extracted(IngestRequest(path, label), extracted)
        except (LLMBudgetExceededError, LLMUnavailableError) as error:
            logger.error("Arrêt de l'ingestion : %s", error)
            reason = str(error)
            item = IngestItem(path, label, IngestStatus.NOT_PROCESSED, None, reason, warning)
            return item, reason
        item = IngestItem(
            path,
            label,
            outcome.status,
            outcome.document_id,
            outcome.reason,
            warning,
            outcome.quality,
        )
        return item, None

    def _plan(self, items: list[IngestItem], extracted: dict[Path, ExtractedText]) -> IngestReport:
        plans = [
            self._planner.plan(self._ingest.prepare(extracted[item.path]))
            for item in items
            if item.status is IngestStatus.PLANNED
        ]
        return IngestReport(
            tuple(items),
            dry_run=True,
            model_id=plans[0].model_id if plans else "",
            nb_calls=sum(p.nb_calls for p in plans),
            nb_cached=sum(p.nb_cached for p in plans),
            estimated_prompt_tokens=sum(p.estimated_prompt_tokens for p in plans),
        )
