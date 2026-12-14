"""Shared test fixtures.

Tests run against an in-memory SQLite database so they never touch the real
`backend/data/bridgeform.db` file, and each test gets a clean schema.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.db import Base, get_db
from app.main import create_app
from app.models import db as _db  # noqa: F401  (registers the tables)


@pytest.fixture(autouse=True)
def _force_llm_fallback(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Never spend money or wait on the network in tests.

    The repo `.env` may hold a real key for local runs; the suite must stay
    deterministic, so every test sees an unconfigured provider unless it
    explicitly stubs one (see test_agent_llm.py).
    """
    monkeypatch.setenv("LLM_API_KEY", "")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    with factory() as session:
        yield session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def client(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr("app.main.init_db", lambda: None)

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
