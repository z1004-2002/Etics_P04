"""Index vectoriel réel : Chroma (toujours) et modèle e5 (si RUN_E5_TESTS est défini)."""

import os
from pathlib import Path

import pytest

from etics.application.dto import VectorItem
from etics.application.use_cases.load_legal_reference import LEGAL_COLLECTION
from etics.infrastructure.config import Settings
from etics.infrastructure.vector.chroma_store import ChromaStore
from etics.infrastructure.vector.e5_embedder import E5Embedder
from tests.fakes.fakes import FakeEmbedder

pytestmark = pytest.mark.integration

PASSAGES = {
    "L1221-19": "La periode d'essai du contrat de travail a une duree maximale.",
    "R1234-2": "L'indemnite de licenciement suit un calcul reglementaire.",
    "D3141-3": "Les conges payes s'acquierent chaque mois de travail effectif.",
}


def items(embed: FakeEmbedder) -> list[VectorItem]:
    return [
        VectorItem(f"article:{number}", embed.embed_passages([text])[0], text, {"number": number})
        for number, text in PASSAGES.items()
    ]


def test_chroma_returns_the_closest_article_and_upsert_is_idempotent(tmp_path: Path) -> None:
    embed = FakeEmbedder()
    store = ChromaStore(tmp_path / "chroma")
    store.upsert(LEGAL_COLLECTION, items(embed))
    store.upsert(LEGAL_COLLECTION, items(embed))

    hits = store.search(LEGAL_COLLECTION, embed.embed_query("duree de la periode d'essai"), 5)

    assert len(hits) == 3
    assert hits[0].metadata["number"] == "L1221-19"


def test_chroma_search_on_a_missing_collection_is_empty(tmp_path: Path) -> None:
    assert ChromaStore(tmp_path).search("vide", (0.0,) * 64, 3) == []


def test_chroma_index_persists_between_instances(tmp_path: Path) -> None:
    embed = FakeEmbedder()
    ChromaStore(tmp_path).upsert(LEGAL_COLLECTION, items(embed))

    hits = ChromaStore(tmp_path).search(LEGAL_COLLECTION, embed.embed_query("conges payes"), 1)

    assert hits[0].metadata["number"] == "D3141-3"


def test_e5_ranks_the_relevant_article_first(tmp_path: Path) -> None:
    if not os.environ.get("RUN_E5_TESTS"):
        pytest.skip("RUN_E5_TESTS absent (modèle e5 non téléchargé automatiquement)")
    embedder = E5Embedder(Settings().embedding_model)
    passages = embedder.embed_passages(list(PASSAGES.values()))
    store = ChromaStore(tmp_path)
    store.upsert(
        LEGAL_COLLECTION,
        [
            VectorItem(f"article:{n}", e, t, {"number": n})
            for (n, t), e in zip(PASSAGES.items(), passages, strict=True)
        ],
    )

    hits = store.search(LEGAL_COLLECTION, embedder.embed_query("période d'essai"), 3)

    assert hits[0].metadata["number"] == "L1221-19"
