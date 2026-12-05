"""Application FastAPI : API HTTP mince au-dessus des cas d'usage (aucune logique métier)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from etics.container import ApiServices, build_api_services, load_settings
from etics.interfaces.api.errors import register_error_handlers
from etics.interfaces.api.routes.v1 import build_router

API_VERSION = "1.0.0"


def create_app(services: ApiServices | None = None) -> FastAPI:
    """Construit l'API ; sans argument, les services viennent de `.env` (base jointe à l'appel)."""
    settings = load_settings()
    app = FastAPI(
        title="ETICS API",
        version=API_VERSION,
        description=(
            "Contrats de travail → données structurées → clauses toxiques. "
            "Schémas stables sous `/api/v1` ; textes anonymisés ; vérité terrain = dossier."
        ),
    )
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )
    register_error_handlers(app)
    app.include_router(build_router(services or build_api_services(settings)))
    return app
