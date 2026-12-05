"""Cache disque des réponses LLM : un résultat existant n'est jamais recalculé."""

import hashlib
import json
import os
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from etics.application.dto import ChatMessage


def cache_key(model_id: str, messages: Sequence[ChatMessage], schema: dict[str, Any]) -> str:
    """Empreinte du modèle, des messages (qui portent la version du prompt) et du schéma."""
    payload = {
        "model": model_id,
        "messages": [[m.role, m.content] for m in messages],
        "schema": schema,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class DiskLlmCache:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def get(self, key: str) -> dict[str, Any] | None:
        path = self._path(key)
        if not path.exists():
            return None
        result: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        return result

    def put(self, key: str, response: dict[str, Any]) -> None:
        """Écriture atomique : un arrêt en cours d'écriture ne laisse pas de fichier tronqué."""
        self._directory.mkdir(parents=True, exist_ok=True)
        temporary = self._path(key).with_suffix(".tmp")
        temporary.write_text(json.dumps(response, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, self._path(key))

    def _path(self, key: str) -> Path:
        return self._directory / f"{key}.json"
