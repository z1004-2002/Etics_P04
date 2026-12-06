"""Routes `/api/v1` : minces, elles appellent uniquement les cas d'usage."""

import threading
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Query, Request, Response

from etics.application.dto import ChatMessage
from etics.application.errors import UploadRejectedError
from etics.application.read_models import DocumentFilter
from etics.container import ApiServices
from etics.domain.value_objects import AssessmentSource, ContractType, Origin, Split, ToxicityType
from etics.interfaces.api import schemas
from etics.interfaces.api.csv_export import disagreements_csv, documents_csv
from etics.interfaces.api.schemas import ErrorOut

MAX_PAGE_SIZE = 200
MAX_EXPORT_ROWS = 5000
UPLOAD_MODES = ("reel", "simulation")
_ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": ErrorOut},
    422: {"model": ErrorOut},
    503: {"model": ErrorOut},
}


def _document_filters(  # noqa: PLR0917 (paramètres de requête partagés avec l'export)
    split: Split | None,
    type: ContractType | None,
    origine: Origin | None,
    source: AssessmentSource | None,
    verdict: ToxicityType | None,
    level_min: int | None,
    level_max: int | None,
    disagreement_only: bool,
    search: str | None,
    sort: str | None,
    order: str,
) -> DocumentFilter:
    return DocumentFilter(
        split=split.value if split else None,
        contract_type=type.value if type else None,
        origin=origine.value if origine else None,
        source=source.value if source else None,
        verdict_type=verdict.value if verdict else None,
        level_min=level_min,
        level_max=level_max,
        disagreement_only=disagreement_only,
        search=search,
        sort=sort,
        order=order,
    )


def build_router(services: ApiServices) -> APIRouter:
    router = APIRouter(prefix="/api/v1")
    # Une analyse à la fois : le débit LLM et le plafond d'appels sont partagés.
    analysis_lock = threading.Lock()

    @router.get("/health", response_model=schemas.HealthOut, tags=["système"])
    def health() -> schemas.HealthOut:
        """État de l'API, de la base et des limites LLM configurées."""
        return schemas.health_out(services.health.execute())

    @router.get(
        "/documents", response_model=schemas.DocumentPageOut, responses=_ERRORS, tags=["documents"]
    )
    def list_documents(  # noqa: PLR0917 (paramètres de requête)
        split: Split | None = None,
        type: ContractType | None = None,
        origine: Origin | None = None,
        source: Annotated[
            AssessmentSource | None, Query(description="Méthode du niveau affiché")
        ] = None,
        verdict: Annotated[
            ToxicityType | None, Query(description="Type de toxicité au niveau max")
        ] = None,
        level_min: Annotated[int | None, Query(ge=0, le=100)] = None,
        level_max: Annotated[int | None, Query(ge=0, le=100)] = None,
        disagreement_only: Annotated[
            bool, Query(description="N'affiche que les documents avec une clause en désaccord")
        ] = False,
        search: Annotated[str | None, Query(description="Sous-chaîne du nom de fichier")] = None,
        sort: Annotated[Literal["max_level"] | None, Query()] = None,
        order: Annotated[Literal["asc", "desc"], Query()] = "desc",
        limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> schemas.DocumentPageOut:
        """Liste paginée des documents ; filtres, tri et compteurs globaux (`stats`)."""
        filters = _document_filters(
            split,
            type,
            origine,
            source,
            verdict,
            level_min,
            level_max,
            disagreement_only,
            search,
            sort,
            order,
        )
        items, total = services.documents.list_documents(filters, limit=limit, offset=offset)
        return schemas.DocumentPageOut(
            items=[
                schemas.summary_out(item, services.documents.is_toxic(item.max_level))
                for item in items
            ],
            total=total,
            limit=limit,
            offset=offset,
            stats=schemas.stats_out(services.documents.document_stats()),
        )

    @router.get("/documents/export.csv", responses=_ERRORS, tags=["documents"])
    def export_documents(  # noqa: PLR0917 (paramètres de requête)
        split: Split | None = None,
        type: ContractType | None = None,
        origine: Origin | None = None,
        source: AssessmentSource | None = None,
        verdict: ToxicityType | None = None,
        level_min: Annotated[int | None, Query(ge=0, le=100)] = None,
        level_max: Annotated[int | None, Query(ge=0, le=100)] = None,
        disagreement_only: bool = False,
        search: str | None = None,
        sort: Literal["max_level"] | None = None,
        order: Literal["asc", "desc"] = "desc",
    ) -> Response:
        """CSV des documents correspondant aux filtres (mêmes filtres que `/documents`)."""
        filters = _document_filters(
            split,
            type,
            origine,
            source,
            verdict,
            level_min,
            level_max,
            disagreement_only,
            search,
            sort,
            order,
        )
        items, _ = services.documents.list_documents(filters, limit=MAX_EXPORT_ROWS, offset=0)
        return Response(documents_csv(items), media_type="text/csv")

    @router.get("/disagreements/export.csv", responses=_ERRORS, tags=["relecture"])
    def export_disagreements(unverified_only: bool = False) -> Response:
        """CSV des désaccords (mêmes filtres que `/disagreements`)."""
        items, _ = services.documents.list_disagreements(
            unverified_only=unverified_only, limit=MAX_EXPORT_ROWS, offset=0
        )
        return Response(disagreements_csv(items), media_type="text/csv")

    @router.get(
        "/documents/{document_id}",
        response_model=schemas.DocumentDetailOut,
        responses=_ERRORS,
        tags=["documents"],
    )
    def get_document(document_id: int) -> schemas.DocumentDetailOut:
        """Document et champs structurés du contrat (valeurs normalisées, citations)."""
        return schemas.detail_out(services.documents.get_document(document_id))

    @router.get(
        "/documents/{document_id}/clauses",
        response_model=list[schemas.ClauseOut],
        responses=_ERRORS,
        tags=["documents"],
    )
    def get_clauses(
        document_id: int,
        source: Annotated[AssessmentSource | None, Query(description="Méthode choisie")] = None,
    ) -> list[schemas.ClauseOut]:
        """Clauses ordonnées (texte anonymisé) avec les résultats de la source choisie."""
        clauses = services.documents.get_clauses(document_id, source.value if source else None)
        return [schemas.clause_out(clause) for clause in clauses]

    @router.get(
        "/documents/{document_id}/verdict",
        response_model=schemas.VerdictsOut,
        responses=_ERRORS,
        tags=["documents"],
    )
    def get_verdict(document_id: int) -> schemas.VerdictsOut:
        """Verdict du document pour chaque méthode (seuil de verdict paramétré)."""
        verdicts = services.documents.get_verdicts(document_id)
        return schemas.VerdictsOut(
            document_id=document_id, verdicts=[schemas.verdict_out(v) for v in verdicts]
        )

    @router.post(
        "/clauses/{clause_id}/review",
        response_model=schemas.ReviewOut,
        responses=_ERRORS,
        tags=["relecture"],
    )
    def review_clause(clause_id: int, body: schemas.ReviewIn) -> schemas.ReviewOut:
        """Correction humaine facultative : nouvelle ligne `annotation`, jamais d'écrasement."""
        assessment = services.review.execute(
            clause_id,
            toxicity_type=body.toxicity_type,
            level=body.level,
            comment=body.comment,
            annotator=body.annotator,
        )
        return schemas.review_out(assessment)

    @router.get(
        "/disagreements",
        response_model=schemas.DisagreementPageOut,
        responses=_ERRORS,
        tags=["relecture"],
    )
    def list_disagreements(
        unverified_only: Annotated[
            bool, Query(description="N'affiche que les clauses sans correction humaine")
        ] = False,
        limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 50,
        offset: Annotated[int, Query(ge=0)] = 0,
    ) -> schemas.DisagreementPageOut:
        """Clauses où les méthodes divergent, non vérifiées d'abord puis par écart décroissant."""
        items, total = services.documents.list_disagreements(
            unverified_only=unverified_only, limit=limit, offset=offset
        )
        return schemas.DisagreementPageOut(
            items=[schemas.disagreement_out(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    @router.post("/chat", response_model=schemas.ChatOut, responses=_ERRORS, tags=["chat"])
    def ask_chat(body: schemas.ChatIn) -> schemas.ChatOut:
        """Chatbot ancré, sans état serveur : le front renvoie les derniers tours."""
        history = [ChatMessage(turn.role, turn.content) for turn in body.history]
        answer = services.chat.execute(body.question, document_id=body.document_id, history=history)
        return schemas.chat_out(answer)

    @router.get(
        "/metrics", response_model=schemas.MetricsOut, responses=_ERRORS, tags=["évaluation"]
    )
    def get_metrics(
        split: Split,
        confirm_test: Annotated[
            bool, Query(description="Autorise la mesure unique sur `test`")
        ] = False,
    ) -> schemas.MetricsOut:
        """Métriques au niveau document par méthode ; le seuil vient de `dev`."""
        return schemas.metrics_out(services.evaluate.execute(split, confirm_test=confirm_test))

    @router.post(
        "/documents", response_model=schemas.UploadOut, responses=_ERRORS, tags=["documents"]
    )
    async def post_document(
        request: Request,
        filename: Annotated[str, Query(description="Nom du fichier déposé")],
        mode: Annotated[str, Query(description="`reel` ou `simulation`")] = "reel",
        analyze: Annotated[bool, Query(description="Analyser après l'enregistrement")] = True,
    ) -> schemas.UploadOut:
        """Import d'un fichier (corps brut) puis ingestion ; `mode=simulation` n'écrit rien."""
        if mode not in UPLOAD_MODES:
            raise UploadRejectedError(f"Mode inconnu : {mode} (attendu : reel ou simulation).")
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > services.upload.max_bytes:
            raise UploadRejectedError("Fichier trop volumineux.")
        content = await request.body()
        return _store_and_analyze(
            services, analysis_lock, filename=filename, content=content, mode=mode, analyze=analyze
        )

    return router


def _store_and_analyze(
    services: ApiServices,
    lock: threading.Lock,
    *,
    filename: str,
    content: bytes,
    mode: str,
    analyze: bool,
) -> schemas.UploadOut:
    result = services.upload.execute(filename, content, dry_run=mode == "simulation")
    out = schemas.UploadOut(
        status=result.status.value, filename=result.filename, sha256=result.sha256
    )
    if mode == "simulation" or not analyze:
        return out
    with lock:
        out.analysis = schemas.analysis_out(services.analyze.execute(result.filename))
    return out
