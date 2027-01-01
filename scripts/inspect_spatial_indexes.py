
import sys
from pathlib import Path

from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from backend.database.session import get_engine


def inspect_indexes():

    engine = get_engine()

    try:

        with engine.connect() as conn:

            print("=" * 70)
            print("TRIPSENSE AI V2 - DATABASE INDEX INSPECTION")
            print("=" * 70)

            indexes = conn.execute(text("""
                SELECT
                    t.relname AS table_name,
                    i.relname AS index_name,
                    am.amname AS index_type,
                    ix.indisunique AS is_unique,
                    ix.indisvalid AS is_valid,
                    pg_size_pretty(
                        pg_relation_size(i.oid)
                    ) AS index_size,
                    pg_get_indexdef(i.oid) AS definition
                FROM pg_index ix
                JOIN pg_class t
                    ON t.oid = ix.indrelid
                JOIN pg_class i
                    ON i.oid = ix.indexrelid
                JOIN pg_namespace n
                    ON n.oid = t.relnamespace
                JOIN pg_am am
                    ON am.oid = i.relam
                WHERE n.nspname = 'tripsense'
                ORDER BY t.relname, i.relname
            """)).mappings().all()

            spatial_indexes = []

            for row in indexes:

                print("\nTable:", row["table_name"])
                print("Index:", row["index_name"])
                print("Type:", row["index_type"])
                print("Unique:", row["is_unique"])
                print("Valid:", row["is_valid"])
                print("Size:", row["index_size"])
                print("Definition:", row["definition"])

                if (
                    row["table_name"] == "places"
                    and row["index_type"] == "gist"
                    and "location" in row["definition"]
                    and row["is_valid"]
                ):

                    spatial_indexes.append(row)

            print("\nINDEX SUMMARY")
            print("-" * 70)

            print("Total indexes:", len(indexes))
            print("Valid spatial indexes:", len(spatial_indexes))

            if len(spatial_indexes) != 1:

                raise RuntimeError(
                    "Expected exactly one valid location GiST index."
                )

            print(
                "Spatial index:",
                spatial_indexes[0]["index_name"],
            )

            print("\nTABLE STATISTICS")
            print("-" * 70)

            statistics = conn.execute(text("""
                SELECT
                    relname,
                    n_live_tup,
                    n_dead_tup,
                    seq_scan,
                    idx_scan,
                    last_analyze,
                    last_autoanalyze
                FROM pg_stat_user_tables
                WHERE schemaname = 'tripsense'
                ORDER BY relname
            """)).mappings().all()

            for row in statistics:

                print("\nTable:", row["relname"])
                print("Estimated live rows:", row["n_live_tup"])
                print("Estimated dead rows:", row["n_dead_tup"])
                print("Sequential scans:", row["seq_scan"])
                print("Index scans:", row["idx_scan"])
                print("Last analyze:", row["last_analyze"])
                print("Last autoanalyze:", row["last_autoanalyze"])

            print("\nINDEX INSPECTION: PASSED")

    finally:

        engine.dispose()


if __name__ == "__main__":

    inspect_indexes()
