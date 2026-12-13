"""Tracing stays a no-op unless explicitly configured."""

from app.config import Settings
from app.observability import NullTracer, build_tracer


def test_no_keys_means_no_tracer() -> None:
    settings = Settings(langfuse_public_key=None, langfuse_secret_key=None)

    assert isinstance(build_tracer(settings), NullTracer)


def test_null_tracer_accepts_events() -> None:
    tracer = build_tracer(Settings(langfuse_public_key=None, langfuse_secret_key=None))

    tracer.event("agent.analogy", concept="TF-09", ok=True)
