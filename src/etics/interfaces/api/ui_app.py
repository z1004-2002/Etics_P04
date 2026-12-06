"""Sert le front branché (`frontend/app/`) et l'API `/api/v1`, même origine (M18).

`frontend/design/` n'est jamais touché ; les routes `/api/v1/*` sont enregistrées avant le
montage statique, donc elles restent prioritaires sur les fichiers de même nom.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from etics.container import ApiServices
from etics.interfaces.api.app import create_app

FRONTEND_APP_DIR = Path(__file__).resolve().parents[4] / "frontend" / "app"


def create_ui_app(services: ApiServices | None = None) -> FastAPI:
    """Construit l'API et y monte `frontend/app/` ; sans argument, services tirés de `.env`."""
    app = create_app(services)
    app.mount("/", StaticFiles(directory=FRONTEND_APP_DIR, html=True), name="front")
    return app
