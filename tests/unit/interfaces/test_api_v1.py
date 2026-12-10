"""API `/api/v1` avec dépôts en mémoire (TestClient) : routes, erreurs uniformes, contrat."""

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etics.application.dto import ClauseFinding, DocumentDetection
from etics.application.evaluation import MethodKey, ScoredDocument, SplitMembership
from etics.application.read_models import (
    AssessmentView,
    ClauseView,
    ClauseWithAssessments,
    DisagreementRow,
    DocumentDetail,
    DocumentStats,
    DocumentSummary,
    MethodVerdictRow,
)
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
from etics.domain.value_objects import LabelDataset, Split, ToxicityType
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.interfaces.api.app import create_app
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

UPLOAD_DETECTION = DocumentDetection(
    document_id=1,
    filename="c.txt",
    label_dataset=None,
    nb_clauses=1,
    nb_saved=1,
    verdict_level=70,
    verdict_is_toxic=True,
    findings=(ClauseFinding(1, ToxicityType.LEGALLY_TOXIC, 70, "Raison."),),
)

ASSESSMENT = AssessmentView(
    "regles", "", "", "toxique_juridiquement", 80, "Raison.", ("L1",), False, None
)
CLAUSE = ClauseWithAssessments(
    ClauseView(7, 1, "Texte anonymisé", "Objet", "non_concurrence"), (ASSESSMENT,)
)
SUMMARIES = [
    DocumentSummary(
        1,
        "a.pdf",
        "CDI",
        "dev",
        "toxique",
        "genere",
        80,
        75.0,
        max_source="llm_zero",
        max_justification="Clause jugée excessive.",
    ),
    DocumentSummary(2, "b.pdf", "CDD", "train", "non_toxique", None, None, None),
    DocumentSummary(3, "c.pdf", "CDI", "train", "non_toxique", None, 10, 50.0),
]
DETAIL = DocumentDetail(
    1, "a.pdf", "CDI", "genere", "dev", "toxique", "pdf", 3, {"trial_period_days": 90}
)
DISAGREEMENTS = [
    DisagreementRow(7, 1, "a.pdf", "Objet", "Texte anonymisé", {"regles/-/-": 10}, 70, 2, False),
    DisagreementRow(8, 1, "a.pdf", "Mobilité", "Texte", {"regles/-/-": 20}, 50, 2, True),
]


@pytest.fixture
def toxicity() -> InMemoryToxicityRepository:
    return InMemoryToxicityRepository()


@pytest.fixture
def client(tmp_path: Path, toxicity: InMemoryToxicityRepository) -> Iterator[TestClient]:
    queries = InMemoryApiQueries(
        SUMMARIES,
        [DETAIL],
        {1: [CLAUSE]},
        {1: [MethodVerdictRow("regles", "", "", 80, 45.0, 1, 2)]},
        DISAGREEMENTS,
        stats=DocumentStats(3, 5, 1, 2),
    )
    policy = MaxLevelPolicy(threshold=50)
    memberships = [
        SplitMembership(i * 10 + j, split, label)
        for i, split in enumerate(Split)
        for j, label in enumerate(LabelDataset)
    ]
    scores = [
        ScoredDocument(10, LabelDataset.TOXIC, MethodKey("regles", "", ""), 90),
        ScoredDocument(11, LabelDataset.NON_TOXIC, MethodKey("regles", "", ""), 10),
    ]
    services = ApiServices(
        documents=QueryDocuments(queries=queries, policy=policy),
        review=ReviewClause(
            queries=queries,
            toxicity=toxicity,
            clock=FixedClock(datetime(2026, 5, 1, tzinfo=UTC)),
        ),
        evaluate=EvaluateMethods(
            repository=InMemoryEvaluationRepository(memberships, {Split.DEV: scores}),
            min_precision=0.7,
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
            detection=FakeDocumentToxicityDetection(UPLOAD_DETECTION),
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
    yield TestClient(create_app(services))


def test_health_reports_database_and_llm_limits(client: TestClient) -> None:
    body = client.get("/api/v1/health").json()

    assert body == {
        "status": "ok",
        "database": "ok",
        "llm": {"backend": "stub", "model": "m", "max_calls_per_run": 5, "token_budget": 50},
    }


def test_documents_are_paginated_with_the_predicted_verdict(client: TestClient) -> None:
    body = client.get("/api/v1/documents", params={"limit": 2}).json()

    assert (body["total"], body["limit"], body["offset"]) == (3, 2, 0)
    assert [(i["id"], i["predicted_toxic"]) for i in body["items"]] == [(1, True), (2, None)]


def test_documents_can_be_filtered_by_split_type_and_origin(client: TestClient) -> None:
    params = {"split": "train", "type": "CDI"}

    items = client.get("/api/v1/documents", params=params).json()["items"]

    assert [i["id"] for i in items] == [3]
    assert items[0]["predicted_toxic"] is False


def test_documents_can_be_searched_by_filename_substring(client: TestClient) -> None:
    items = client.get("/api/v1/documents", params={"search": "b."}).json()["items"]

    assert [i["id"] for i in items] == [2]


def test_documents_can_be_filtered_by_level_range(client: TestClient) -> None:
    items = client.get("/api/v1/documents", params={"level_min": 50}).json()["items"]

    assert [i["id"] for i in items] == [1]


def test_documents_expose_the_method_and_justification_behind_the_max_level(
    client: TestClient,
) -> None:
    items = client.get("/api/v1/documents").json()["items"]

    assert (items[0]["max_source"], items[0]["max_justification"]) == (
        "llm_zero",
        "Clause jugée excessive.",
    )
    assert (items[1]["max_source"], items[1]["max_justification"]) == (None, None)


def test_documents_can_be_sorted_by_max_level(client: TestClient) -> None:
    items = client.get("/api/v1/documents", params={"sort": "max_level", "order": "desc"}).json()[
        "items"
    ]

    assert [i["id"] for i in items] == [1, 3, 2]


def test_documents_page_exposes_global_stats(client: TestClient) -> None:
    body = client.get("/api/v1/documents").json()

    assert body["stats"] == {
        "total_documents": 3,
        "unverified_clauses": 5,
        "verdict_mismatch": 1,
        "disagreement_clauses": 2,
    }


def test_unknown_filter_value_is_a_uniform_validation_error(client: TestClient) -> None:
    response = client.get("/api/v1/documents", params={"split": "tout"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation"


def test_document_detail_exposes_the_structured_contract(client: TestClient) -> None:
    body = client.get("/api/v1/documents/1").json()

    assert body["contract"] == {"trial_period_days": 90}
    assert body["label_dataset"] == "toxique"


def test_clauses_carry_the_traceability_fields(client: TestClient) -> None:
    clauses = client.get("/api/v1/documents/1/clauses", params={"source": "regles"}).json()

    assessment = clauses[0]["assessments"][0]
    assert clauses[0]["text"] == "Texte anonymisé"
    assert {"source", "modele", "prompt_version"} <= set(assessment)
    assert (assessment["level"], assessment["cited_sources"]) == (80, ["L1"])


def test_clauses_of_another_source_have_no_assessment(client: TestClient) -> None:
    clauses = client.get("/api/v1/documents/1/clauses", params={"source": "llm_zero"}).json()

    assert clauses[0]["assessments"] == []


def test_verdict_is_given_per_method(client: TestClient) -> None:
    body = client.get("/api/v1/documents/1/verdict").json()

    assert body["verdicts"][0]["source"] == "regles"
    assert body["verdicts"][0]["is_toxic"] is True


@pytest.mark.parametrize(
    "path", ["/api/v1/documents/9", "/api/v1/documents/9/clauses", "/api/v1/documents/9/verdict"]
)
def test_unknown_document_gives_the_uniform_404(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_review_stores_a_gold_annotation_and_returns_it(
    client: TestClient, toxicity: InMemoryToxicityRepository
) -> None:
    body = {"toxicity_type": "saine", "level": 5, "comment": "Rien à signaler", "annotator": "Sam"}

    response = client.post("/api/v1/clauses/7/review", json=body)

    assert response.status_code == 200
    assert response.json()["is_gold"] is True
    assert (toxicity.saved[0].clause_id, toxicity.saved[0].is_gold) == (7, True)


def test_review_of_an_unknown_clause_is_a_404(client: TestClient) -> None:
    response = client.post("/api/v1/clauses/99/review", json={"toxicity_type": "saine", "level": 0})

    assert response.status_code == 404


@pytest.mark.parametrize("body", [{"toxicity_type": "saine", "level": 150}, {"level": 5}])
def test_invalid_review_is_rejected(client: TestClient, body: dict[str, object]) -> None:
    assert client.post("/api/v1/clauses/7/review", json=body).status_code == 422


def test_disagreements_are_sorted_unverified_first_then_by_gap(client: TestClient) -> None:
    body = client.get("/api/v1/disagreements").json()

    assert [i["clause_id"] for i in body["items"]] == [7, 8]
    assert body["items"][0]["verified"] is False


def test_disagreements_can_be_filtered_to_unverified_only(client: TestClient) -> None:
    body = client.get("/api/v1/disagreements", params={"unverified_only": True}).json()

    assert [i["clause_id"] for i in body["items"]] == [7]
    assert body["total"] == 1


def test_documents_export_csv_matches_the_same_filters(client: TestClient) -> None:
    response = client.get("/api/v1/documents/export.csv", params={"split": "train"})

    assert response.headers["content-type"].startswith("text/csv")
    assert "c.pdf" in response.text and "a.pdf" not in response.text


def test_disagreements_export_csv_lists_clauses(client: TestClient) -> None:
    response = client.get("/api/v1/disagreements/export.csv")

    assert response.headers["content-type"].startswith("text/csv")
    assert "Mobilité" in response.text


def test_chat_answers_without_server_side_state(client: TestClient) -> None:
    body = client.post(
        "/api/v1/chat", json={"question": "Quelle est la durée ?", "document_id": 1}
    ).json()

    assert body["answerable"] is True
    assert "Réponse." in body["answer"]
    assert body["citations"] == []


def test_metrics_are_given_at_document_level(client: TestClient) -> None:
    body = client.get("/api/v1/metrics", params={"split": "dev"}).json()

    method = body["methods"][0]
    assert method["threshold"] == 90
    assert (method["confusion"]["tp"], method["confusion"]["fp"]) == (1, 0)
    assert method["roc_auc"] == 1.0


def test_metrics_expose_calls_confidence_intervals_and_review_lists(client: TestClient) -> None:
    body = client.get("/api/v1/metrics", params={"split": "dev"}).json()

    method = body["methods"][0]
    assert method["nb_calls"] == 0  # source `regles` : pas d'appel LLM
    assert method["roc_auc_ci"]["lower"] <= method["roc_auc"] <= method["roc_auc_ci"]["upper"]
    assert method["false_negatives"] == []
    assert method["flagged_in_non_toxic"] == [11]  # score 10 > 0 pour un document non_toxique


def test_test_metrics_need_confirmation(client: TestClient) -> None:
    response = client.get("/api/v1/metrics", params={"split": "test"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "evaluation_refused"


def test_upload_simulation_checks_without_writing(client: TestClient, tmp_path: Path) -> None:
    response = client.post(
        "/api/v1/documents", params={"filename": "c.txt", "mode": "simulation"}, content=b"texte"
    )

    assert response.json()["status"] == "checked"
    assert list(tmp_path.iterdir()) == []


def test_upload_then_analysis_returns_the_document_id(client: TestClient) -> None:
    response = client.post("/api/v1/documents", params={"filename": "c.txt"}, content=b"contrat")

    body = response.json()
    assert (body["status"], body["analysis"]["status"]) == ("saved", "accepte")
    assert body["analysis"]["document_id"] == 1


def test_upload_then_analysis_also_returns_the_toxicity_verdict(client: TestClient) -> None:
    response = client.post("/api/v1/documents", params={"filename": "c.txt"}, content=b"contrat")

    analysis = response.json()["analysis"]
    assert (analysis["verdict_is_toxic"], analysis["verdict_level"]) == (True, 70)
    assert analysis["findings"] == [
        {
            "position": 1,
            "toxicity_type": "toxique_juridiquement",
            "level": 70,
            "justification": "Raison.",
        }
    ]


def test_upload_without_analysis_only_stores_the_file(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents", params={"filename": "c.txt", "analyze": "false"}, content=b"contrat"
    )

    assert response.json()["analysis"] is None


@pytest.mark.parametrize(
    ("params", "content"),
    [
        ({"filename": "c.exe"}, b"x"),
        ({"filename": "c.txt"}, b""),
        ({"filename": "c.txt"}, b"x" * 101),
        ({"filename": "c.txt", "mode": "autre"}, b"x"),
    ],
)
def test_rejected_uploads_use_the_uniform_error(
    client: TestClient, params: dict[str, str], content: bytes
) -> None:
    response = client.post("/api/v1/documents", params=params, content=content)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "upload_rejected"


def test_openapi_contract_lists_every_v1_route(client: TestClient) -> None:
    paths = set(client.get("/openapi.json").json()["paths"])

    assert paths == {
        "/api/v1/health",
        "/api/v1/documents",
        "/api/v1/documents/{document_id}",
        "/api/v1/documents/{document_id}/clauses",
        "/api/v1/documents/{document_id}/verdict",
        "/api/v1/documents/export.csv",
        "/api/v1/disagreements/export.csv",
        "/api/v1/clauses/{clause_id}/review",
        "/api/v1/disagreements",
        "/api/v1/metrics",
        "/api/v1/chat",
    }


def test_unexpected_errors_are_hidden_behind_a_generic_500(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("secret interne")

    monkeypatch.setattr(InMemoryApiQueries, "get_document", boom)
    safe_client = TestClient(client.app, raise_server_exceptions=False)

    response = safe_client.get("/api/v1/documents/1")

    assert response.status_code == 500
    assert response.json() == {
        "error": {"code": "internal", "message": "Erreur interne du serveur."}
    }


def test_cors_is_enabled_only_for_the_configured_origins(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:8080")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("DATASET_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_BACKEND", "stub")
    cors_client = TestClient(create_app())

    allowed = cors_client.get("/api/v1/health", headers={"Origin": "http://localhost:8080"})
    other = cors_client.get("/api/v1/health", headers={"Origin": "http://autre.example"})

    assert allowed.headers["access-control-allow-origin"] == "http://localhost:8080"
    assert "access-control-allow-origin" not in other.headers


def test_without_database_url_data_routes_answer_503_and_health_is_degraded(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("DATASET_DIR", str(tmp_path))
    monkeypatch.setenv("LLM_BACKEND", "stub")
    bare = TestClient(create_app())

    documents = bare.get("/api/v1/documents")
    health = bare.get("/api/v1/health").json()

    assert documents.status_code == 503
    assert documents.json()["error"]["code"] == "configuration"
    assert (health["status"], health["database"]) == ("degrade", "non_configuree")
