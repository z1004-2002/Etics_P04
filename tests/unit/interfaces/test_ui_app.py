"""Fumée M18 : le front (`frontend/app/`) et l'API sont servis ensemble, même origine."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etics.application.dto import DocumentDetection
from etics.application.read_models import DocumentStats
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from etics.application.use_cases.ask_question import AskQuestion
from etics.application.use_cases.check_health import CheckHealth
from etics.application.use_cases.evaluate_methods import EvaluateMethods
from etics.application.use_cases.query_documents import QueryDocuments
from etics.application.use_cases.review_clause import ReviewClause
from etics.application.use_cases.search_legal_reference import SearchLegalReference
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.container import ApiServices
from etics.domain.services.document_verdict import MaxLevelPolicy
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.interfaces.api.ui_app import create_ui_app
from tests.fakes.fakes import (
    FakeDocumentToxicityDetection,
    FakeEmbedder,
    FakeHealthProbe,
    FakeLLMClient,
    FakePromptProvider,
    FixedClock,
    InMemoryApiQueries,
    InMemoryEvaluationRepository,
    InMemoryToxicityRepository,
    InMemoryVectorStore,
)
from tests.unit.application.test_ingest_folder import Setup


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    queries = InMemoryApiQueries([], [], {}, {}, [], stats=DocumentStats(0, 0, 0, 0))
    policy = MaxLevelPolicy(threshold=50)
    services = ApiServices(
        documents=QueryDocuments(queries=queries, policy=policy),
        review=ReviewClause(
            queries=queries,
            toxicity=InMemoryToxicityRepository(),
            clock=FixedClock(datetime(2026, 5, 1, tzinfo=UTC)),
        ),
        evaluate=EvaluateMethods(
            repository=InMemoryEvaluationRepository([], {}), min_precision=0.7
        ),
        upload=StoreUploadedDocument(
            store=FileSystemRawDocumentStore(tmp_path), allowed_extensions=(".txt",), max_bytes=100
        ),
        chat=AskQuestion(
            llm=FakeLLMClient([{"answerable": True, "answer": "Réponse.", "citations": []}]),
            embedder=FakeEmbedder(),
            legal_search=SearchLegalReference(embedder=FakeEmbedder(), store=InMemoryVectorStore()),
            documents=QueryDocuments(queries=queries, policy=policy),
            prompts=FakePromptProvider(),
        ),
        analyze=AnalyzeUploadedDocument(
            ingest=Setup().folder,
            detection=FakeDocumentToxicityDetection(DocumentDetection(1, "x", None, 0, 0)),
            directory=tmp_path,
        ),
        health=CheckHealth(
            probe=FakeHealthProbe("ok"),
            llm_backend="stub",
            llm_model="m",
            llm_max_calls_per_run=5,
            llm_token_budget=50,
        ),
    )
    yield TestClient(create_ui_app(services))


def test_home_serves_the_front_page(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "ETICS" in response.text


def test_health_endpoint_responds_on_the_same_origin(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.parametrize(
    "filename",
    [
        "Main.dc.html",
        "Document.dc.html",
        "Fiche.dc.html",
        "Desaccords.dc.html",
        "Metriques.dc.html",
        "Assistant.dc.html",
        "BaseDonnees.dc.html",
        "Import.dc.html",
        "api.js",
    ],
)
def test_front_assets_are_served_statically(client: TestClient, filename: str) -> None:
    response = client.get(f"/{filename}")

    assert response.status_code == 200


def test_api_routes_take_priority_over_the_static_mount(client: TestClient) -> None:
    response = client.get("/api/v1/documents")

    assert response.status_code == 200
    assert response.json()["items"] == []
