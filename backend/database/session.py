
from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database.config import (
    load_database_settings,
)


@lru_cache(maxsize=1)
def get_engine():
    settings = load_database_settings()

    return create_engine(
        settings.database_url,

        pool_size=settings.pool_size,

        max_overflow=settings.max_overflow,

        pool_pre_ping=True,

        pool_recycle=300,

        pool_timeout=15,

        connect_args={
            "connect_timeout": (
                settings.connect_timeout
            ),
        },

        echo=False,
        hide_parameters=True,
    )


@lru_cache(maxsize=1)
def get_session_factory():
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False,
    )


def get_db():
    session = get_session_factory()()

    try:
        yield session

    except Exception:
        session.rollback()
        raise

    finally:
        session.close()
