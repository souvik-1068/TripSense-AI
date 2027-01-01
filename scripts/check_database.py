
import sys
import time

from pathlib import Path

from sqlalchemy import text


BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from backend.database.session import get_engine


def main():
    engine = None

    try:
        engine = get_engine()

        start = time.perf_counter()

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            ).scalar_one()

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            version = connection.execute(
                text("SELECT version()")
            ).scalar_one()

            database = connection.execute(
                text("SELECT current_database()")
            ).scalar_one()

            database_size = connection.execute(
                text("""
                    SELECT pg_size_pretty(
                        pg_database_size(
                            current_database()
                        )
                    )
                """)
            ).scalar_one()

            extensions = connection.execute(
                text("""
                    SELECT
                        name,
                        default_version,
                        installed_version
                    FROM pg_available_extensions
                    WHERE name IN (
                        'postgis',
                        'vector'
                    )
                    ORDER BY name
                """)
            ).mappings().all()

        print("\nTRIPSENSE AI - DATABASE CHECK")
        print("=" * 55)

        print("Connection: SUCCESS")
        print(f"Database: {database}")
        print(f"PostgreSQL: {version}")
        print(f"Database size: {database_size}")

        print(
            f"Initial connection and query: "
            f"{elapsed_ms:.2f} ms"
        )

        print("\nEXTENSION AVAILABILITY")
        print("-" * 55)

        for extension in extensions:
            installed = (
                extension["installed_version"]
                or "Not installed"
            )

            print(
                f"{extension['name']}: "
                f"Available "
                f"{extension['default_version']} | "
                f"Installed: {installed}"
            )

        available = {
            extension["name"]
            for extension in extensions
        }

        missing = {
            "postgis",
            "vector",
        } - available

        if missing:
            print(
                "Required extensions unavailable:",
                ", ".join(sorted(missing)),
            )

            return 1

        print("\nDatabase setup check: PASSED")

        return 0

    except Exception as exc:
        print("\nDatabase setup check: FAILED")

        print(
            "Error type:",
            type(exc).__name__,
        )

        print(
            "Check database credentials, "
            "project status, connection URL "
            "and network connectivity."
        )

        return 1

    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
