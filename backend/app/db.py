"""SQLite engine, session factory and the FastAPI session dependency."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    """Declarative base shared by every table."""


_settings = get_settings()
engine = create_engine(
    _settings.database_url,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def init_db() -> None:
    """Create tables on startup and add columns introduced after the first release."""
    from app.models import db as _db  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _ensure_columns()
    _backfill_tracks()


def _backfill_tracks() -> None:
    """Give pre-track analyses their real track instead of the column default."""
    from app.services import concepts as _concepts  # deferred: services import config only

    try:
        tracks = {concept.code: concept.track for concept in _concepts.load_concepts()}
    except Exception:  # noqa: BLE001 — data problems surface through the API anyway
        return
    if not tracks:
        return
    with engine.begin() as connection:
        from sqlalchemy import text as _text

        for code, track in tracks.items():
            if track == "foundations":
                continue
            connection.execute(
                _text(
                    "UPDATE concept_scores SET track = :track "
                    "WHERE concept_code = :code AND track = 'foundations'"
                ),
                {"track": track, "code": code},
            )


# Columns added after the first prototype; SQLite needs an explicit ALTER TABLE.
_ADDED_COLUMNS: dict[str, list[tuple[str, str]]] = {
    "profiles": [("stack_id", "VARCHAR(40) NOT NULL DEFAULT 'typescript'")],
    "analyses": [("stack_id", "VARCHAR(40) NOT NULL DEFAULT 'typescript'")],
    "concept_scores": [
        ("start_maturity", "FLOAT NOT NULL DEFAULT 0"),
        ("target_maturity", "FLOAT NOT NULL DEFAULT 4"),
        ("current_maturity", "FLOAT NOT NULL DEFAULT 0"),
        ("track", "VARCHAR(20) NOT NULL DEFAULT 'foundations'"),
    ],
}


def _ensure_columns() -> None:
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as connection:
        for table, columns in _ADDED_COLUMNS.items():
            existing = {
                row[1]
                for row in connection.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
            }
            for name, definition in columns:
                if name not in existing:
                    connection.exec_driver_sql(
                        f"ALTER TABLE {table} ADD COLUMN {name} {definition}"
                    )


def get_db() -> Iterator[Session]:
    """Yield one session per request and close it afterwards."""
    with SessionLocal() as session:
        yield session
