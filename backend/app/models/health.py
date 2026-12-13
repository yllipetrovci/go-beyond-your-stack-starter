"""Response models for the health endpoint."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    name: str
    version: str
    environment: str
    llm: Literal["configured", "unconfigured"]
    tracing: Literal["configured", "unconfigured"]
