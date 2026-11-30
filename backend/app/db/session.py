
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_database_settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create and reuse the database engine."""

    settings = load_database_settings()

    return create_engine(
        settings.database_url,

        # Check connections before using them.
        pool_pre_ping=True,

        # Maintain a small connection pool.
        pool_size=5,
        max_overflow=10,

        # Avoid waiting indefinitely for connections.
        pool_timeout=30,

        connect_args={
            "connect_timeout": 5
        }
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Create a reusable database session factory."""

    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False
    )
