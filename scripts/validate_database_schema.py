
from pathlib import Path
import sys

from sqlalchemy import inspect, text


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from backend.database.base import Base, DB_SCHEMA
from backend.database.session import get_engine

import backend.database.models


EXPECTED_TABLES = {
    "destinations": 8,
    "places": 13,
    "collection_areas": 5,
    "destination_places": 2,
    "destination_features": 37,
}


def validate_schema():

    engine = get_engine()

    print("=" * 70)
    print("TRIPSENSE AI V2 - DATABASE SCHEMA VALIDATION")
    print("=" * 70)

    try:

        with engine.connect() as conn:

            conn.execute(text("""
                SET LOCAL search_path TO public, extensions
            """))

            inspector = inspect(conn)

            # 1. Schema validation

            assert DB_SCHEMA in inspector.get_schema_names()

            print("\n[PASS] Application schema exists")

            # 2. Table validation

            actual_tables = set(
                inspector.get_table_names(
                    schema=DB_SCHEMA
                )
            )

            assert actual_tables == set(EXPECTED_TABLES), (
                f"Unexpected tables: {actual_tables}"
            )

            print("[PASS] All five application tables exist")

            # 3. Column validation

            print("\nTABLE STRUCTURE")
            print("-" * 70)

            total_columns = 0
            total_foreign_keys = 0
            total_primary_keys = 0
            total_unique_constraints = 0
            total_check_constraints = 0

            for table_name, expected_count in (
                EXPECTED_TABLES.items()
            ):

                columns = inspector.get_columns(
                    table_name,
                    schema=DB_SCHEMA,
                )

                model_table = Base.metadata.tables[
                    f"{DB_SCHEMA}.{table_name}"
                ]

                actual_columns = {
                    column["name"]
                    for column in columns
                }

                model_columns = set(
                    model_table.columns.keys()
                )

                assert len(columns) == expected_count
                assert actual_columns == model_columns

                for column in columns:

                    model_column = model_table.c[
                        column["name"]
                    ]

                    assert (
                        column["nullable"]
                        == model_column.nullable
                    ), (
                        f"Nullability mismatch: "
                        f"{table_name}.{column['name']}"
                    )

                primary_key = (
                    inspector.get_pk_constraint(
                        table_name,
                        schema=DB_SCHEMA,
                    )
                )

                assert set(
                    primary_key["constrained_columns"]
                ) == set(
                    model_table.primary_key.columns.keys()
                )

                foreign_keys = inspector.get_foreign_keys(
                    table_name,
                    schema=DB_SCHEMA,
                )

                for foreign_key in foreign_keys:

                    assert (
                        foreign_key["referred_schema"]
                        == DB_SCHEMA
                    )

                    assert (
                        foreign_key["options"]
                        .get("ondelete") == "CASCADE"
                    )

                unique_constraints = (
                    inspector.get_unique_constraints(
                        table_name,
                        schema=DB_SCHEMA,
                    )
                )

                check_constraints = (
                    inspector.get_check_constraints(
                        table_name,
                        schema=DB_SCHEMA,
                    )
                )

                total_columns += len(columns)
                total_primary_keys += 1
                total_foreign_keys += len(foreign_keys)
                total_unique_constraints += len(
                    unique_constraints
                )
                total_check_constraints += len(
                    check_constraints
                )

                print(
                    f"[PASS] {table_name:<25} "
                    f"{len(columns):>2} columns"
                )

            assert total_columns == 65
            assert total_primary_keys == 5
            assert total_foreign_keys == 4
            assert total_unique_constraints == 2
            assert total_check_constraints == 38, (
                f"Expected 38 check constraints, "
                f"found {total_check_constraints}"
            )

            print("\n[PASS] Column and constraint counts")

            # 4. PostGIS geography validation

            geography = conn.execute(text("""
                SELECT
                    type,
                    srid,
                    coord_dimension
                FROM extensions.geography_columns
                WHERE f_table_schema = 'tripsense'
                  AND f_table_name = 'places'
                  AND f_geography_column = 'location'
            """)).mappings().one()

            assert geography["type"].upper() == "POINT"
            assert geography["srid"] == 4326
            assert geography["coord_dimension"] == 2

            print("[PASS] Geography POINT, SRID 4326")

            # 5. Spatial index validation

            indexes = conn.execute(text("""
                SELECT
                    indexname,
                    indexdef
                FROM pg_indexes
                WHERE schemaname = 'tripsense'
                  AND tablename = 'places'
            """)).mappings().all()

            spatial_indexes = [
                index
                for index in indexes
                if "using gist" in (
                    index["indexdef"].lower()
                )
                and "location" in (
                    index["indexdef"].lower()
                )
            ]

            assert len(spatial_indexes) == 1

            assert (
                spatial_indexes[0]["indexname"]
                == "idx_places_location"
            )

            print("[PASS] Exactly one spatial GiST index")

            # 6. Extension validation

            extensions = conn.execute(text("""
                SELECT extname, extversion
                FROM pg_extension
                WHERE extname IN ('postgis', 'vector')
            """)).all()

            installed_extensions = dict(extensions)

            assert "postgis" in installed_extensions
            assert "vector" in installed_extensions

            print("[PASS] PostGIS and pgvector installed")

            # 7. Migration revision validation

            revision = conn.execute(text("""
                SELECT version_num
                FROM public.alembic_version
            """)).scalar_one()

            assert revision == "0002"

            print("[PASS] Alembic revision 0002")

            # 8. Row count validation

            print("\nTABLE ROW COUNTS")
            print("-" * 70)

            total_rows = 0

            for table_name in EXPECTED_TABLES:

                count = conn.execute(
                    text(
                        f"SELECT COUNT(*) FROM "
                        f"{DB_SCHEMA}.{table_name}"
                    )
                ).scalar_one()

                total_rows += count

                print(
                    f"{table_name:<25} {count:>8,}"
                )

            assert total_rows >= 0

            print(
                f"\n[INFO] Application records: "
                f"{total_rows:,}"
            )

            # 9. Database size

            database_size = conn.execute(text("""
                SELECT pg_size_pretty(
                    pg_database_size(current_database())
                )
            """)).scalar_one()

            # Final report

            print("\n" + "=" * 70)
            print("VALIDATION SUMMARY")
            print("=" * 70)

            print("Schema:", DB_SCHEMA)
            print("Tables:", len(actual_tables))
            print("Columns:", total_columns)
            print("Primary keys:", total_primary_keys)
            print("Foreign keys:", total_foreign_keys)
            print(
                "Unique constraints:",
                total_unique_constraints,
            )
            print(
                "Check constraints:",
                total_check_constraints,
            )
            print("Spatial indexes:", len(spatial_indexes))
            print("PostGIS:", installed_extensions["postgis"])
            print("pgvector:", installed_extensions["vector"])
            print("Alembic revision:", revision)
            print("Application rows:", total_rows)
            print("Database size:", database_size)

            print("\nDATABASE SCHEMA VALIDATION: PASSED")

    finally:

        engine.dispose()


if __name__ == "__main__":
    validate_schema()
