
import os

from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL, make_url


BASE_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class DatabaseSettings:
    database_url: URL = field(repr=False)

    pool_size: int = 3
    max_overflow: int = 2
    connect_timeout: int = 10


def load_database_settings():
    load_dotenv(
        BASE_DIR / ".env",
        override=False,
    )

    raw_url = os.getenv(
        "DATABASE_URL",
        "",
    ).strip()

    if not raw_url:
        raise RuntimeError(
            "DATABASE_URL is not configured."
        )

    try:
        url = make_url(raw_url)

    except Exception:
        raise ValueError(
            "Invalid DATABASE_URL format."
        ) from None

    if url.drivername != "postgresql+psycopg":
        raise ValueError(
            "DATABASE_URL must use "
            "postgresql+psycopg."
        )

    if not all([
        url.host,
        url.username,
        url.password,
        url.database,
    ]):
        raise ValueError(
            "Incomplete database credentials."
        )

    if url.query.get("sslmode") not in {
        "require",
        "verify-ca",
        "verify-full",
    }:
        raise ValueError(
            "An encrypted database connection "
            "is required."
        )

    pool_size = int(
        os.getenv("DB_POOL_SIZE", "3")
    )

    max_overflow = int(
        os.getenv("DB_MAX_OVERFLOW", "2")
    )

    connect_timeout = int(
        os.getenv("DB_CONNECT_TIMEOUT", "10")
    )

    if not 1 <= pool_size <= 10:
        raise ValueError(
            "DB_POOL_SIZE must be between 1 and 10."
        )

    if not 0 <= max_overflow <= 5:
        raise ValueError(
            "DB_MAX_OVERFLOW must be between 0 and 5."
        )

    if not 1 <= connect_timeout <= 60:
        raise ValueError(
            "DB_CONNECT_TIMEOUT must be "
            "between 1 and 60 seconds."
        )

    return DatabaseSettings(
        database_url=url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        connect_timeout=connect_timeout,
    )
