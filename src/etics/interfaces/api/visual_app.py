"""Aperçu visuel du front (export Claude Design), sans connexion aux données.

Chaque écran de l'export est servi tel quel, sous le nom de fichier que ses propres liens de
navigation utilisent (`Main.dc.html`, `Desaccords.dc.html`…) : la navigation d'origine fonctionne
donc sans rien modifier. TODO(M10, M18) : brancher les écrans sur `/api/v1`.
"""

import base64
import gzip
import json
import re
import threading
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from etics.application.errors import NotFoundError, UploadRejectedError
from etics.application.use_cases.analyze_uploaded_document import AnalyzeUploadedDocument
from etics.application.use_cases.browse_documents import BrowseDocuments
from etics.application.use_cases.store_uploaded_document import StoreUploadedDocument
from etics.container import (
    build_analyze_uploaded_document,
    build_browse_documents,
    build_store_uploaded_document,
    load_settings,
)
from etics.domain.errors import EticsError

FRONTEND_DIR = Path(__file__).resolve().parents[4] / "frontend"
DESIGN_DIR = FRONTEND_DIR / "design"
APP_DIR = FRONTEND_DIR / "app"

_BUNDLE_BLOCK = r'<script type="__bundler/{name}">(.*?)</script>'


@dataclass(frozen=True)
class Screen:
    filename: str
    html: str


# Noms de fichier visés par les liens de l'export, dans l'ordre de `page_order`.
_FILENAMES = (
    "Main.dc.html",
    "Document.dc.html",
    "Fiche.dc.html",
    "Desaccords.dc.html",
    "Metriques.dc.html",
    "DroitTravail.dc.html",
    "Import.dc.html",
    "Etats.dc.html",
    "BaseDonnees.dc.html",
    "Entrepot.dc.html",
)
HOME_SCREEN = "Main.dc.html"
ASSISTANT_SCREEN = "Assistant.dc.html"
IMPORT_SCREEN = "Import.dc.html"
# Écrans de l'export remplacés par une version de `frontend/app/` (même nom de fichier).
_REPLACEMENTS = {"DroitTravail.dc.html": ASSISTANT_SCREEN, IMPORT_SCREEN: IMPORT_SCREEN}
_NAV_REWRITES = (
    ("DroitTravail.dc.html", ASSISTANT_SCREEN),
    (">Droit du travail<", ">Assistant IA<"),
)


def _block(source: str, name: str) -> str:
    match = re.search(_BUNDLE_BLOCK.format(name=name), source, re.DOTALL)
    if match is None:
        raise ValueError(f"Bloc « {name} » absent de l'export de design.")
    return match.group(1)


def load_screens(design_dir: Path = DESIGN_DIR) -> list[Screen]:
    """Décompresse les écrans de l'export ; le fichier source n'est jamais modifié."""
    files = sorted(design_dir.glob("*.html"))
    if not files:
        raise FileNotFoundError(f"Aucun export de design dans {design_dir}.")
    source = files[0].read_text(encoding="utf-8")
    manifest = json.loads(_block(source, "manifest"))
    order = json.loads(_block(source, "page_order"))
    screens = []
    for filename, key in zip(_FILENAMES, order, strict=True):
        entry = manifest[key]
        raw = base64.b64decode(entry["data"])
        html = (gzip.decompress(raw) if entry.get("compressed") else raw).decode("utf-8")
        screens.append(Screen(filename, html))
    return screens


def _with_assistant_navigation(html: str) -> str:
    """Adapte le menu des écrans de l'export en mémoire ; le fichier source reste intact."""
    for old, new in _NAV_REWRITES:
        html = html.replace(old, new)
    return html


def screens_by_filename() -> dict[str, Screen]:
    """Écrans servis : export de design (menu adapté) + page de l'assistant."""
    served = {
        s.filename: Screen(s.filename, _with_assistant_navigation(s.html))
        for s in load_screens()
        if s.filename not in _REPLACEMENTS
    }
    for name in {ASSISTANT_SCREEN, IMPORT_SCREEN}:
        served[name] = Screen(name, (APP_DIR / name).read_text(encoding="utf-8"))
    return served


_NAV = (
    ("Main.dc.html", "Documents"),
    ("Desaccords.dc.html", "Désaccords"),
    ("Metriques.dc.html", "Métriques"),
    ("Assistant.dc.html", "Assistant IA"),
    ("BaseDonnees.dc.html", "Données"),
    ("Import.dc.html", "Import"),
)

_NOT_FOUND_STYLE = (
    "body{margin:0;min-height:100vh;background:#F4F8FB;color:#12222E;"
    "font-family:Inter,system-ui,sans-serif}"
    "header{background:#fff;border-bottom:1px solid #D6E2EA}"
    ".bar{max-width:1440px;margin:0 auto;padding:10px 32px;display:flex;flex-wrap:wrap;"
    "align-items:center;gap:24px}"
    ".brand{text-decoration:none;color:#12222E;display:flex;flex-direction:column}"
    ".brand b{font-family:'Exo 2',Inter,sans-serif;font-size:21px;letter-spacing:.06em}"
    ".brand span{font-size:12px;color:#4A5B68}"
    "nav{display:flex;flex-wrap:wrap;gap:4px;flex:1 1 auto}"
    "nav a{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;"
    "text-decoration:none;color:#4A5B68;font-weight:500;font-size:14px;"
    "border-bottom:3px solid transparent}"
    "nav a:hover{color:#12222E;border-bottom-color:#EC3A82}"
    "main{max-width:720px;margin:0 auto;padding:96px 32px;text-align:center}"
    ".code{font-family:'Exo 2',Inter,sans-serif;font-weight:700;font-size:96px;color:#EC3A82;"
    "margin:0;line-height:1}"
    "h1{font-family:'Exo 2',Inter,sans-serif;font-size:28px;margin:16px 0 8px}"
    "p{color:#4A5B68;font-size:15px;margin:0 0 28px}"
    ".back{display:inline-flex;align-items:center;min-height:44px;padding:0 18px;"
    "border-radius:8px;background:#0A6E96;color:#fff;font-weight:600;font-size:14px;"
    "text-decoration:none}"
)


def not_found_page() -> str:
    """Page 404 aux couleurs du design, avec la même navigation principale."""
    links = "".join(f'<a href="/{name}">{label}</a>' for name, label in _NAV)
    return (
        '<!doctype html><html lang="fr"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>ETICS — Page introuvable</title><style>{_NOT_FOUND_STYLE}</style></head><body>"
        '<header><div class="bar"><a class="brand" href="/"><b>ETICS</b>'
        "<span>Vérification des clauses toxiques</span></a>"
        '<nav aria-label="Navigation principale">'
        f"{links}</nav></div></header>"
        '<main><p class="code" aria-hidden="true">404</p><h1>Page introuvable</h1>'
        "<p>Cette adresse ne correspond à aucun écran d'ETICS.</p>"
        '<a class="back" href="/">Retour à la liste des documents</a></main></body></html>'
    )


def create_visual_app(
    uploads: StoreUploadedDocument | None = None,
    analysis: AnalyzeUploadedDocument | None = None,
    browse: BrowseDocuments | None = None,
) -> FastAPI:
    """Aperçu visuel : dépôt de fichiers et analyse d'un document déposé (`/upload`, `/analyze`)."""
    by_filename = screens_by_filename()
    settings = load_settings()
    store_upload = uploads or build_store_uploaded_document(settings)
    analyze = analysis or build_analyze_uploaded_document(settings)
    documents = browse or build_browse_documents(settings)
    # Une analyse à la fois : le débit LLM et le plafond d'appels sont partagés.
    analysis_lock = threading.Lock()
    app = FastAPI(title="ETICS — aperçu visuel", docs_url=None, redoc_url=None)

    def serve(filename: str) -> HTMLResponse:
        found = by_filename.get(filename)
        if found is None:
            return HTMLResponse(not_found_page(), status_code=404)
        return HTMLResponse(found.html)

    @app.post("/upload")
    async def upload(request: Request, filename: str, mode: str = "reel") -> JSONResponse:
        """Reçoit le fichier en corps brut ; `mode=simulation` contrôle sans enregistrer."""
        try:
            result = store_upload.execute(
                filename, await request.body(), dry_run=mode == "simulation"
            )
        except UploadRejectedError as error:
            return JSONResponse({"status": "rejected", "message": str(error)}, status_code=422)
        except EticsError as error:
            return JSONResponse({"status": "error", "message": str(error)}, status_code=500)
        return JSONResponse(
            {"status": result.status.value, "filename": result.filename, "sha256": result.sha256}
        )

    @app.post("/analyze")
    def analyze_document(filename: str) -> JSONResponse:
        """Analyse un fichier déjà déposé dans `dataset/new` (texte anonymisé avant le LLM)."""
        try:
            with analysis_lock:
                item = analyze.execute(filename)
        except UploadRejectedError as error:
            return JSONResponse({"status": "rejected", "message": str(error)}, status_code=422)
        except EticsError as error:
            return JSONResponse({"status": "error", "message": str(error)}, status_code=500)
        return JSONResponse(
            {
                "status": item.status.value,
                "document_id": item.document_id,
                "message": item.reason or "",
                "warning": item.warning or "",
            }
        )

    @app.get("/api/v1/documents")
    def list_documents() -> JSONResponse:
        """Documents analysés (identifiant, nom, nombre de clauses)."""
        try:
            refs = documents.list_documents()
        except EticsError as error:
            return JSONResponse({"status": "error", "message": str(error)}, status_code=500)
        return JSONResponse(
            [
                {"id": r.document_id, "filename": r.filename, "clause_count": r.clause_count}
                for r in refs
            ]
        )

    @app.get("/api/v1/documents/{document_id}")
    def document_context(document_id: int) -> JSONResponse:
        """Champs du contrat et clauses (texte anonymisé) d'un document analysé."""
        try:
            context = documents.get_context(document_id)
        except NotFoundError as error:
            return JSONResponse({"status": "not_found", "message": str(error)}, status_code=404)
        except EticsError as error:
            return JSONResponse({"status": "error", "message": str(error)}, status_code=500)
        return JSONResponse(
            {
                "id": context.document_id,
                "filename": context.filename,
                "contract": context.contract,
                "clauses": [
                    {
                        "id": c.clause_id,
                        "position": c.position,
                        "title": c.title,
                        "type": c.clause_type,
                        "text": c.text,
                    }
                    for c in context.clauses
                ],
            }
        )

    @app.get("/", response_class=HTMLResponse)
    def home() -> HTMLResponse:
        return serve(HOME_SCREEN)

    @app.get("/{filename}", response_class=HTMLResponse)
    def screen(filename: str) -> HTMLResponse:
        return serve(filename)

    return app
