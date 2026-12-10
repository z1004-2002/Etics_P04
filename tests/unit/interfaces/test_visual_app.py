"""Aperçu visuel : chaque écran de l'export est servi sur sa route."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etics.application.dto import DocumentDetection
from etics.application.read_models import ClauseView, DocumentContext
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from etics.application.use_cases.browse_documents import BrowseDocuments
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.interfaces.api.visual_app import DESIGN_DIR, create_visual_app
from tests.fakes.fakes import FakeDocumentToxicityDetection, InMemoryDocumentQueries
from tests.unit.application.test_ingest_folder import Setup

pytestmark = pytest.mark.skipif(
    not any(DESIGN_DIR.glob("*.html")), reason="export de design absent (frontend/design)"
)


@pytest.fixture(scope="module")
def upload_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return tmp_path_factory.mktemp("new")


@pytest.fixture(scope="module")
def client(upload_dir: Path) -> TestClient:
    uploads = StoreUploadedDocument(
        store=FileSystemRawDocumentStore(upload_dir),
        allowed_extensions=(".pdf",),
        max_bytes=1024,
    )
    analysis = AnalyzeUploadedDocument(
        ingest=Setup().folder,
        detection=FakeDocumentToxicityDetection(DocumentDetection(1, "x", None, 0, 0)),
        directory=upload_dir,
    )
    context = DocumentContext(
        5, "demo.pdf", {"employer_name": "ACME"}, (ClauseView(10, 1, "Texte anonymisé", "Objet"),)
    )
    browse = BrowseDocuments(queries=InMemoryDocumentQueries([context]))
    return TestClient(create_visual_app(uploads, analysis, browse))


def test_home_serves_the_documents_screen(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "Liste des documents" in response.text


@pytest.mark.parametrize(
    "filename",
    ["Desaccords.dc.html", "Metriques.dc.html", "Assistant.dc.html", "Import.dc.html"],
)
def test_screen_is_served_under_the_name_its_links_use(client: TestClient, filename: str) -> None:
    response = client.get(f"/{filename}")

    assert response.status_code == 200
    assert "ETICS" in response.text


def test_unknown_screen_shows_the_not_found_page(client: TestClient) -> None:
    response = client.get("/inconnu")

    assert response.status_code == 404
    assert "Page introuvable" in response.text
    assert 'href="/Metriques.dc.html"' in response.text


def test_assistant_replaces_the_labour_law_chatbot_in_the_menu(client: TestClient) -> None:
    documents = client.get("/").text

    assert "Assistant.dc.html" in documents
    assert "DroitTravail.dc.html" not in documents
    assert "Droit du travail" not in documents


def test_assistant_page_is_about_one_document(client: TestClient) -> None:
    page = client.get("/Assistant.dc.html").text

    assert "un seul contrat" in page
    assert "pas un avis juridique" in page
    assert "label_dataset" not in page


def test_upload_saves_the_file_in_the_new_documents_folder(
    client: TestClient, upload_dir: Path
) -> None:
    response = client.post("/upload?filename=nouveau.pdf&mode=reel", content=b"%PDF-demo")

    assert response.status_code == 200
    assert response.json()["status"] == "saved"
    assert (upload_dir / "nouveau.pdf").read_bytes() == b"%PDF-demo"


def test_upload_simulation_writes_nothing(client: TestClient, upload_dir: Path) -> None:
    response = client.post("/upload?filename=simule.pdf&mode=simulation", content=b"%PDF-x")

    assert response.json()["status"] == "checked"
    assert not (upload_dir / "simule.pdf").exists()


def test_upload_of_an_unsupported_format_is_rejected(client: TestClient) -> None:
    response = client.post("/upload?filename=malware.exe", content=b"x")

    assert response.status_code == 422
    assert "Format non pris en charge" in response.json()["message"]


def test_import_page_posts_through_the_single_api_client(client: TestClient) -> None:
    page = client.get("/Import.dc.html").text

    assert "window.EticsApi.importDocument" in page
    assert "dataset/new" in page


def test_analyze_runs_the_pipeline_on_an_uploaded_file(
    client: TestClient, upload_dir: Path
) -> None:
    (upload_dir / "a_analyser.txt").write_text("contrat", encoding="utf-8")

    response = client.post("/analyze?filename=a_analyser.txt")

    assert response.status_code == 200
    assert response.json()["status"] == "accepte"
    assert response.json()["document_id"] is not None


def test_analyze_of_an_unknown_file_is_rejected(client: TestClient) -> None:
    response = client.post("/analyze?filename=absent.pdf")

    assert response.status_code == 422


def test_documents_api_lists_analyzed_documents(client: TestClient) -> None:
    response = client.get("/api/v1/documents")

    assert response.json() == [{"id": 5, "filename": "demo.pdf", "clause_count": 1}]


def test_document_api_returns_contract_fields_and_clauses(client: TestClient) -> None:
    body = client.get("/api/v1/documents/5").json()

    assert body["contract"] == {"employer_name": "ACME"}
    assert body["clauses"][0]["text"] == "Texte anonymisé"


def test_document_api_unknown_id_is_404(client: TestClient) -> None:
    assert client.get("/api/v1/documents/999").status_code == 404


def test_import_page_links_to_the_assistant_after_analysis(client: TestClient) -> None:
    assert "Assistant.dc.html?document_id=" in client.get("/Import.dc.html").text
