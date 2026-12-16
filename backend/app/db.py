from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from .config import get_settings


class Base(DeclarativeBase):
    pass


def _normalize(url: str) -> str:
    # Neon / Supabase / Heroku hand out postgres:// URLs; SQLAlchemy needs the driver.
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


_url = _normalize(get_settings().database_url)
# Fail fast (instead of hanging requests) when the database is unreachable.
engine = create_engine(
    _url,
    pool_pre_ping=True,
    pool_timeout=10,
    connect_args={"connect_timeout": 5} if _url.startswith("postgresql") else {},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
