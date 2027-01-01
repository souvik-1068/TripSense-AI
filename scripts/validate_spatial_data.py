
import sys
from pathlib import Path

from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from backend.database.session import get_engine


def validate_spatial_data():

    engine = get_engine()

    print("=" * 70)
    print("TRIPSENSE AI V2 - SPATIAL DATA VALIDATION")
    print("=" * 70)

    checks = {
        "Null geographic points": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE location IS NULL
        """,

        "Invalid latitude values": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE latitude NOT BETWEEN -90 AND 90
        """,

        "Invalid longitude values": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE longitude NOT BETWEEN -180 AND 180
        """,

        "Incorrect SRID values": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE ST_SRID(location::geometry) <> 4326
        """,

        "Incorrect geometry types": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE GeometryType(location::geometry) <> 'POINT'
        """,

        "Invalid geometries": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE NOT ST_IsValid(location::geometry)
        """,

        "Empty geometries": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE ST_IsEmpty(location::geometry)
        """,

        "Latitude mismatches": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE ABS(
                ST_Y(location::geometry) - latitude
            ) > 0.00000001
        """,

        "Longitude mismatches": """
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE ABS(
                ST_X(location::geometry) - longitude
            ) > 0.00000001
        """,

        "Duplicate OSM identities": """
            SELECT COUNT(*)
            FROM (
                SELECT osm_type, osm_id
                FROM tripsense.places
                GROUP BY osm_type, osm_id
                HAVING COUNT(*) > 1
            ) AS duplicates
        """,

        "Orphan destination-place links": """
            SELECT COUNT(*)
            FROM tripsense.destination_places dp
            LEFT JOIN tripsense.destinations d
                ON dp.destination_id = d.destination_id
            LEFT JOIN tripsense.places p
                ON dp.place_id = p.place_id
            WHERE d.destination_id IS NULL
               OR p.place_id IS NULL
        """,

        "Invalid collection area coordinates": """
            SELECT COUNT(*)
            FROM tripsense.collection_areas
            WHERE latitude NOT BETWEEN -90 AND 90
               OR longitude NOT BETWEEN -180 AND 180
               OR radius_m <= 0
        """,
    }

    failures = []

    try:

        with engine.connect() as conn:

            conn.execute(text("""
                SET LOCAL search_path
                TO public, extensions
            """))

            total_places = conn.execute(text("""
                SELECT COUNT(*)
                FROM tripsense.places
            """)).scalar_one()

            if total_places != 26205:
                raise RuntimeError(
                    f"Unexpected place count: {total_places}"
                )

            print(f"Total places: {total_places:,}")
            print()

            for name, query in checks.items():

                count = conn.execute(
                    text(query)
                ).scalar_one()

                status = "PASS" if count == 0 else "FAIL"

                print(
                    f"[{status}] "
                    f"{name:<40} {count:>5}"
                )

                if count != 0:
                    failures.append(name)

            bounds = conn.execute(text("""
                SELECT
                    MIN(latitude),
                    MAX(latitude),
                    MIN(longitude),
                    MAX(longitude)
                FROM tripsense.places
            """)).one()

            print("\nGEOGRAPHIC BOUNDARIES")
            print("-" * 70)

            print(f"Minimum latitude:  {bounds[0]:.6f}")
            print(f"Maximum latitude:  {bounds[1]:.6f}")
            print(f"Minimum longitude: {bounds[2]:.6f}")
            print(f"Maximum longitude: {bounds[3]:.6f}")

            print("\nVALIDATION SUMMARY")
            print("-" * 70)

            print("Checks executed:", len(checks))
            print("Checks failed:", len(failures))

            if failures:

                raise RuntimeError(
                    f"Spatial validation failed: {failures}"
                )

            print("\nSPATIAL DATA VALIDATION: PASSED")

    finally:

        engine.dispose()


if __name__ == "__main__":

    validate_spatial_data()
