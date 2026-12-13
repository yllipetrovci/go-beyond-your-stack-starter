"""Liveness endpoint that also reports which optional integrations are on."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.models.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness and configuration status",
)
def health(settings: Annotated[Settings, Depends(get_settings)]) -> HealthResponse:
    return HealthResponse(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        llm="configured" if settings.llm_configured else "unconfigured",
        tracing="configured" if settings.tracing_configured else "unconfigured",
    )
