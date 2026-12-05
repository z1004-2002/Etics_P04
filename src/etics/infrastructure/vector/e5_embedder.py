"""Embeddings multilingual-e5 : préfixes « passage: » et « query: » exigés par le modèle."""

from collections.abc import Sequence

from sentence_transformers import SentenceTransformer

PASSAGE_PREFIX = "passage: "
QUERY_PREFIX = "query: "


class E5Embedder:
    """Charge le modèle à la première utilisation (le téléchargement est coûteux)."""

    def __init__(self, model_name: str) -> None:
        self._model_name = model_name
        self._model: SentenceTransformer | None = None

    def embed_passages(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        return self._encode([PASSAGE_PREFIX + text for text in texts])

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._encode([QUERY_PREFIX + text])[0]

    def _encode(self, texts: list[str]) -> list[tuple[float, ...]]:
        if self._model is None:
            self._model = SentenceTransformer(self._model_name)
        vectors = self._model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return [tuple(float(x) for x in vector) for vector in vectors]
