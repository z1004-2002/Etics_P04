"""Format d'erreur uniforme : `{"error": {"code": ..., "message": ...}}`."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from etics.application.errors import (
    ConfigurationError,
    EvaluationRefusedError,
    ExtractionRejectedError,
    LLMBudgetExceededError,
    LLMUnavailableError,
    NotFoundError,
    UploadRejectedError,
)
from etics.domain.errors import EticsError, InvalidValueError

logger = logging.getLogger(__name__)

# Du plus précis au plus général : la première classe qui correspond l'emporte.
_STATUS: tuple[tuple[type[EticsError], int, str], ...] = (
    (NotFoundError, 404, "not_found"),
    (UploadRejectedError, 422, "upload_rejected"),
    (ExtractionRejectedError, 422, "extraction_rejected"),
    (InvalidValueError, 422, "invalid_value"),
    (EvaluationRefusedError, 409, "evaluation_refused"),
    (LLMBudgetExceededError, 429, "llm_budget_exceeded"),
    (LLMUnavailableError, 503, "llm_unavailable"),
    (ConfigurationError, 503, "configuration"),
    (EticsError, 400, "error"),
)


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(EticsError)
    def business_error(request: Request, error: EticsError) -> JSONResponse:
        for kind, status, code in _STATUS:
            if isinstance(error, kind):
                return error_response(status, code, str(error))
        raise AssertionError("inaccessible")  # pragma: no cover

    @app.exception_handler(RequestValidationError)
    def invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
        details = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'])} : {item['msg']}"
            for item in error.errors()
        )
        return error_response(422, "validation", details)

    @app.exception_handler(Exception)
    def unexpected(request: Request, error: Exception) -> JSONResponse:
        logger.exception("Erreur inattendue sur %s", request.url.path)
        return error_response(500, "internal", "Erreur interne du serveur.")
