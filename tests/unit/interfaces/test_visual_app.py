"""Aperçu visuel : chaque écran de l'export est servi sur sa route."""

import pytest
from fastapi.testclient import TestClient

from etics.interfaces.api.visual_app import DESIGN_DIR, create_visual_app

pytestmark = pytest.mark.skipif(
    not any(DESIGN_DIR.glob("*.html")), reason="export de design absent (frontend/design)"
)


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_visual_app())


def test_home_shows_navigation_and_first_screen(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert 'href="/metriques"' in response.text
    assert 'src="/ecran/documents"' in response.text


@pytest.mark.parametrize("slug", ["documents", "document", "contrat", "metriques", "droit"])
def test_screen_is_served_standalone(client: TestClient, slug: str) -> None:
    response = client.get(f"/ecran/{slug}")

    assert response.status_code == 200
    assert "ETICS" in response.text


def test_unknown_screen_is_404(client: TestClient) -> None:
    assert client.get("/inconnu").status_code == 404
