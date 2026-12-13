"""FastAPI application entry point.

Run locally:
    uvicorn app.main:app --reload
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import agent, analyses, concepts, health, profiles, skills
from app.config import get_settings
from app.db import init_db
from app.observability import build_tracer

DESCRIPTION = """
Bridgeform teaches Terraform through the background you already have. Pick a
background (TypeScript/React, Python/Django, Java/Spring, C#/.NET, or
Docker/Kubernetes) and the app transfers your maturity onto each Terraform
concept, then shows the remaining climb as a dots-and-line journey.

Each concept comes with a bridge card: the shared idea, an anchor in your own
stack, and where the analogy breaks. The agent personalizes the bridge and writes
a short check; if the provider is unavailable it returns the curated bridge with
mode="fallback" instead of failing. OpenAPI is generated at `/openapi.json`.
"""

TAGS_METADATA = [
    {"name": "health", "description": "Liveness and optional-integration status."},
    {"name": "skills", "description": "Read-only catalog from skills.json."},
    {"name": "profiles", "description": "Persist a goal, background and known skills."},
    {"name": "analyses", "description": "Maturity gaps, verdicts and progress."},
    {"name": "concepts", "description": "Backgrounds and per-concept bridge cards."},
    {"name": "agent", "description": "Personalized bridge and quiz with fallback."},
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create tables once the app starts; tests override the database."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Build the application so tests can create isolated instances."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=DESCRIPTION,
        openapi_tags=TAGS_METADATA,
        lifespan=lifespan,
    )
    app.state.tracer = build_tracer(settings)
    app.include_router(health.router)
    app.include_router(skills.router)
    app.include_router(profiles.router)
    app.include_router(analyses.router)
    app.include_router(concepts.router)
    app.include_router(agent.router)
    return app


app = create_app()
