"""Aperçu visuel : chaque écran de l'export est servi sur sa route."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.infrastructure.raw_document_store import FileSystemRawDocumentStore
from etics.interfaces.api.visual_app import DESIGN_DIR, create_visual_app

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
    return TestClient(create_visual_app(uploads))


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


def test_import_page_posts_to_the_upload_route(client: TestClient) -> None:
    page = client.get("/Import.dc.html").text

    assert "/upload?mode=" in page
    assert "dataset/new" in page
