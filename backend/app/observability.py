"""Optional agent tracing.

Langfuse is observability (traces, prompt versions, evals); it is not the
orchestrator. Agent flow stays in small Python functions, and this module is a
no-op unless Langfuse keys are configured and the optional package is installed.
"""

import logging
from typing import Any, Protocol

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)


class Tracer(Protocol):
    def event(self, name: str, **data: Any) -> None:
        """Record one agent event."""


class NullTracer:
    """Default tracer; keeps the app working with no external services."""

    def event(self, name: str, **data: Any) -> None:
        return None


class LoggingTracer:
    """Local fallback when tracing is wanted but Langfuse is unavailable."""

    def event(self, name: str, **data: Any) -> None:
        logger.info("agent_event name=%s data=%s", name, data)


class LangfuseTracer:
    """Thin wrapper that tolerates both Langfuse v2 and v3 client APIs."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def event(self, name: str, **data: Any) -> None:
        try:
            if hasattr(self._client, "start_as_current_span"):
                with self._client.start_as_current_span(name=name) as span:
                    span.update(metadata=data)
            else:
                self._client.trace(name=name, metadata=data)
        except Exception:
            logger.warning("Langfuse event failed: %s", name, exc_info=True)


def build_tracer(settings: Settings | None = None) -> Tracer:
    """Return a Langfuse tracer when configured, otherwise a no-op tracer."""
    resolved = settings or get_settings()
    if not resolved.tracing_configured:
        return NullTracer()

    try:
        from langfuse import Langfuse
    except ImportError:
        logger.warning("Langfuse keys are set but the package is missing; tracing disabled")
        return NullTracer()

    try:
        client = Langfuse(
            public_key=resolved.langfuse_public_key,
            secret_key=resolved.langfuse_secret_key.get_secret_value(),
            host=resolved.langfuse_host,
        )
    except Exception:
        logger.warning("Langfuse client could not start; tracing disabled", exc_info=True)
        return NullTracer()

    return LangfuseTracer(client)
