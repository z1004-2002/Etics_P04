"""Aperçu visuel du front (export Claude Design), sans connexion aux données.

Chaque écran de l'export est servi tel quel sur sa propre route ; une coque de navigation
permet de passer de l'un à l'autre. TODO(M10, M18) : brancher les écrans sur `/api/v1`.
"""

import base64
import gzip
import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

DESIGN_DIR = Path(__file__).resolve().parents[4] / "frontend" / "design"

_BUNDLE_BLOCK = r'<script type="__bundler/{name}">(.*?)</script>'


@dataclass(frozen=True)
class Screen:
    slug: str
    label: str
    html: str


# Ordre et noms des écrans de l'export (page_order), hors diagrammes UML de base de données.
_SLUGS = (
    ("documents", "Liste des documents"),
    ("document", "Document"),
    ("contrat", "Contrat structuré"),
    ("desaccords", "File des désaccords"),
    ("metriques", "Métriques"),
    ("droit", "Chatbot droit du travail"),
    ("import", "Import"),
    ("etats", "États (chargement, vide, erreur)"),
    ("base", "Base de données (UML)"),
    ("entrepot", "Entrepôt (UML)"),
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
    for (slug, label), key in zip(_SLUGS, order, strict=True):
        entry = manifest[key]
        raw = base64.b64decode(entry["data"])
        html = (gzip.decompress(raw) if entry.get("compressed") else raw).decode("utf-8")
        screens.append(Screen(slug, label, html))
    return screens


def _shell(screens: list[Screen], current: str) -> str:
    links = "".join(
        f'<a href="/{s.slug}"{" class=on" if s.slug == current else ""}>{escape(s.label)}</a>'
        for s in screens
    )
    return (
        '<!doctype html><html lang="fr"><meta charset="utf-8"><title>ETICS</title>'
        "<style>html,body{height:100%;margin:0;font:14px system-ui,sans-serif}"
        "body{display:flex;flex-direction:column}"
        "nav{display:flex;gap:4px;flex-wrap:wrap;padding:8px;background:#1f1e1d}"
        "nav a{color:#ddd;text-decoration:none;padding:6px 10px;border-radius:6px}"
        "nav a.on,nav a:hover{background:#44423f;color:#fff}"
        "iframe{flex:1;border:0;width:100%;background:#fff}</style>"
        f'<nav>{links}</nav><iframe src="/ecran/{current}" title="{current}"></iframe></html>'
    )


def create_visual_app() -> FastAPI:
    """Application FastAPI de prévisualisation (aucune donnée, aucun appel à la base)."""
    screens = load_screens()
    by_slug = {s.slug: s for s in screens}
    app = FastAPI(title="ETICS — aperçu visuel", docs_url=None, redoc_url=None)

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return _shell(screens, screens[0].slug)

    @app.get("/ecran/{slug}", response_class=HTMLResponse)
    def screen(slug: str) -> HTMLResponse:
        found = by_slug.get(slug)
        if found is None:
            return HTMLResponse("Écran inconnu.", status_code=404)
        return HTMLResponse(found.html)

    @app.get("/{slug}", response_class=HTMLResponse)
    def page(slug: str) -> HTMLResponse:
        if slug not in by_slug:
            return HTMLResponse("Écran inconnu.", status_code=404)
        return HTMLResponse(_shell(screens, slug))

    return app
