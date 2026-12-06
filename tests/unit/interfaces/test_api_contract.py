"""Contrat M18 : chaque chemin appelé par `frontend/app/api.js` existe dans `docs/openapi.json`.

Analyse statique du texte de `api.js` (pas d'exécution JS) : pour chaque méthode de
`window.EticsApi`, on vérifie que le fragment de chemin attendu est bien présent dans la
définition de la méthode, puis que le chemin complet (après résolution des paramètres) et sa
méthode HTTP figurent dans le schéma OpenAPI exporté.
"""

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
API_JS = REPO_ROOT / "frontend" / "app" / "api.js"
OPENAPI_JSON = REPO_ROOT / "docs" / "openapi.json"

# (nom de la méthode EticsApi, fragment de chemin attendu dans sa définition,
#  méthode HTTP, chemin OpenAPI résolu)
CONTRACT = [
    ("health:", '"/health"', "get", "/api/v1/health"),
    ("listDocuments:", '"/documents"', "get", "/api/v1/documents"),
    ("documentsExportCsvUrl:", '"/documents/export.csv"', "get", "/api/v1/documents/export.csv"),
    ("getDocument:", '"/documents/"', "get", "/api/v1/documents/{document_id}"),
    ("getClauses:", '"/documents/"', "get", "/api/v1/documents/{document_id}/clauses"),
    ("getVerdict:", '"/documents/"', "get", "/api/v1/documents/{document_id}/verdict"),
    ("reviewClause:", '"/clauses/"', "post", "/api/v1/clauses/{clause_id}/review"),
    ("listDisagreements:", '"/disagreements"', "get", "/api/v1/disagreements"),
    (
        "disagreementsExportCsvUrl:",
        '"/disagreements/export.csv"',
        "get",
        "/api/v1/disagreements/export.csv",
    ),
    ("getMetrics:", '"/metrics"', "get", "/api/v1/metrics"),
    ("chat:", '"/chat"', "post", "/api/v1/chat"),
    ("importDocument:", '"/documents"', "post", "/api/v1/documents"),
]


_DEFINITION_WINDOW = 400


def _method_definition(source: str, method_name: str) -> str:
    """Isole le texte définissant `method_name:` dans l'objet `window.EticsApi`."""
    start = source.find(method_name)
    assert start >= 0, f"Méthode EticsApi absente de api.js : {method_name}"
    return source[start : start + _DEFINITION_WINDOW]


@pytest.fixture(scope="module")
def api_js_source() -> str:
    return API_JS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def openapi_paths() -> dict[str, set[str]]:
    spec = json.loads(OPENAPI_JSON.read_text(encoding="utf-8"))
    return {path: set(methods) for path, methods in spec["paths"].items()}


@pytest.mark.parametrize("entry", CONTRACT)
def test_api_js_path_matches_openapi(
    api_js_source: str,
    openapi_paths: dict[str, set[str]],
    entry: tuple[str, str, str, str],
) -> None:
    method_name, fragment, http_method, resolved_path = entry
    definition = _method_definition(api_js_source, method_name)
    assert fragment in definition, f"{method_name} n'appelle plus {fragment}"

    assert resolved_path in openapi_paths, f"{resolved_path} absent de docs/openapi.json"
    assert http_method in openapi_paths[resolved_path], (
        f"{http_method.upper()} {resolved_path} absent de docs/openapi.json"
    )


def test_every_openapi_v1_path_is_reachable_from_a_contract_entry(
    openapi_paths: dict[str, set[str]],
) -> None:
    """Aucun endpoint de l'API n'est oublié par `api.js` sans justification."""
    covered = {(entry[3], method) for entry in CONTRACT for method in (entry[2],)}
    all_pairs = {(path, method) for path, methods in openapi_paths.items() for method in methods}

    assert all_pairs == covered
