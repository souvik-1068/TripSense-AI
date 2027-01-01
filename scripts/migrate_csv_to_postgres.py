
import argparse
import sys
import time

from pathlib import Path

import pandas as pd

from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from backend.database.session import get_engine

from backend.database.migration import (
    MigrationSettings,
)

from backend.database.migration.loaders import (
    load_destinations,
    load_collection_areas,
    load_places,
    load_destination_places,
    load_destination_features,
    get_table_counts,
)

from backend.database.migration.converters import (
    to_int,
    to_text,
)


def read_sources(settings):

    settings.validate_paths()

    catalog = pd.read_csv(
        settings.catalog_path,
        keep_default_na=False,
        na_values=[""],
    )

    areas = pd.read_csv(
        settings.collection_areas_path,
        keep_default_na=False,
        na_values=[""],
    )

    places = pd.read_csv(
        settings.places_path,
        dtype={
            "place_id": "string",
            "osm_type": "string",
            "osm_id": "string",
        },
        keep_default_na=False,
        na_values=[""],
        low_memory=False,
    )

    features = pd.read_csv(
        settings.feature_path,
        keep_default_na=False,
        na_values=[""],
    )

    return catalog, areas, places, features


def validate_sources(
    settings,
    catalog,
    areas,
    places,
    features,
):

    if len(catalog) != settings.expected_destinations:

        raise ValueError(
            "Unexpected destination count."
        )

    if len(features) != settings.expected_feature_rows:

        raise ValueError(
            "Unexpected feature count."
        )

    if len(places) != 26205:

        raise ValueError(
            "Unexpected source place count."
        )

    if len(areas) != 25:

        raise ValueError(
            "Unexpected collection area count."
        )

    if not catalog["destination_id"].is_unique:

        raise ValueError(
            "Duplicate destination IDs."
        )

    if not catalog["destination"].is_unique:

        raise ValueError(
            "Duplicate destination names."
        )

    if not features["destination_id"].is_unique:

        raise ValueError(
            "Duplicate feature IDs."
        )

    if set(catalog["destination_id"]) != set(
        features["destination_id"]
    ):

        raise ValueError(
            "Destination and feature IDs differ."
        )

    pd.testing.assert_frame_equal(
        catalog.sort_values("destination_id")
        .reset_index(drop=True),
        features[catalog.columns]
        .sort_values("destination_id")
        .reset_index(drop=True),
        check_dtype=False,
    )

    known_destinations = set(
        catalog["destination"]
    )

    if not set(places["destination"]).issubset(
        known_destinations
    ):

        raise ValueError(
            "Unknown destination in places dataset."
        )

    if not set(areas["destination"]).issubset(
        known_destinations
    ):

        raise ValueError(
            "Unknown collection area destination."
        )

    if areas["destination"].nunique() != 25:

        raise ValueError(
            "Unexpected collection destination count."
        )

    if places["destination"].nunique() != 25:

        raise ValueError(
            "Unexpected mapped destination count."
        )

    if not places["latitude"].between(-90, 90).all():

        raise ValueError("Invalid place latitude.")

    if not places["longitude"].between(-180, 180).all():

        raise ValueError("Invalid place longitude.")

    if not areas["latitude"].between(-90, 90).all():

        raise ValueError("Invalid collection latitude.")

    if not areas["longitude"].between(-180, 180).all():

        raise ValueError("Invalid collection longitude.")

    if not (areas["radius_m"] > 0).all():

        raise ValueError("Invalid collection radius.")

    if places[["osm_type", "osm_id"]].isna().any().any():

        raise ValueError("Missing OSM identity.")

    print("[PASS] Migration source validation")


def expected_counts(
    catalog,
    areas,
    places,
    features,
):

    identities = set()

    associations = set()

    for row in places.to_dict("records"):

        identity = (
            to_text(row["osm_type"]),
            to_int(row["osm_id"]),
        )

        identities.add(identity)

        associations.add((
            to_text(row["destination"]),
            *identity,
        ))

    return {
        "destinations": len(catalog),
        "collection_areas": len(
            areas.drop_duplicates()
        ),
        "places": len(identities),
        "destination_places": len(associations),
        "destination_features": len(features),
    }


def validate_database(conn, expected):

    actual = get_table_counts(conn)

    print("\nDATABASE RECONCILIATION")
    print("-" * 65)

    for table, expected_count in expected.items():

        actual_count = actual[table]

        print(
            f"{table:<25} "
            f"Expected: {expected_count:>7,} "
            f"Actual: {actual_count:>7,}"
        )

        if actual_count != expected_count:

            raise RuntimeError(
                f"Row count mismatch: {table}"
            )

    invalid_locations = conn.execute(text("""
        SELECT COUNT(*)
        FROM tripsense.places
        WHERE location IS NULL
           OR ST_SRID(location::geometry) <> 4326
           OR ABS(
                ST_X(location::geometry) - longitude
              ) > 0.00000001
           OR ABS(
                ST_Y(location::geometry) - latitude
              ) > 0.00000001
    """)).scalar_one()

    if invalid_locations:

        raise RuntimeError(
            f"Invalid geographic points: "
            f"{invalid_locations}"
        )

    print("[PASS] Geographic coordinate integrity")

    duplicate_places = conn.execute(text("""
        SELECT COUNT(*)
        FROM (
            SELECT osm_type, osm_id
            FROM tripsense.places
            GROUP BY osm_type, osm_id
            HAVING COUNT(*) > 1
        ) AS duplicates
    """)).scalar_one()

    if duplicate_places:

        raise RuntimeError(
            "Duplicate OSM identities detected."
        )

    print("[PASS] OSM identity uniqueness")

    orphan_links = conn.execute(text("""
        SELECT COUNT(*)
        FROM tripsense.destination_places AS dp
        LEFT JOIN tripsense.destinations AS d
            ON dp.destination_id = d.destination_id
        LEFT JOIN tripsense.places AS p
            ON dp.place_id = p.place_id
        WHERE d.destination_id IS NULL
           OR p.place_id IS NULL
    """)).scalar_one()

    if orphan_links:

        raise RuntimeError(
            "Orphan destination-place associations."
        )

    print("[PASS] Association integrity")

    mapped = conn.execute(text("""
        SELECT COUNT(*)
        FROM tripsense.destination_features
        WHERE has_osm_data IS TRUE
    """)).scalar_one()

    unmapped = conn.execute(text("""
        SELECT COUNT(*)
        FROM tripsense.destination_features
        WHERE has_osm_data IS FALSE
    """)).scalar_one()

    if mapped != 25 or unmapped != 75:

        raise RuntimeError(
            "Unexpected geographic coverage."
        )

    invalid_unmapped = conn.execute(text("""
        SELECT COUNT(*)
        FROM tripsense.destination_features
        WHERE has_osm_data IS FALSE
          AND (
              total_places IS NOT NULL
              OR center_latitude IS NOT NULL
              OR center_longitude IS NOT NULL
          )
    """)).scalar_one()

    if invalid_unmapped:

        raise RuntimeError(
            "Missing geographic values not preserved."
        )

    print("[PASS] Geographic feature coverage")

    return actual


def migrate(dry_run):

    started = time.perf_counter()

    settings = MigrationSettings()

    print("=" * 70)
    print("TRIPSENSE AI V2 - CSV TO POSTGRESQL")
    print("=" * 70)

    print(
        "Mode:",
        "DRY RUN" if dry_run else "COMMIT",
    )

    print("Batch size:", settings.batch_size)

    catalog, areas, places, features = (
        read_sources(settings)
    )

    validate_sources(
        settings,
        catalog,
        areas,
        places,
        features,
    )

    expected = expected_counts(
        catalog,
        areas,
        places,
        features,
    )

    engine = get_engine()

    try:

        with engine.connect() as conn:

            transaction = conn.begin()

            try:

                conn.execute(text("""
                    SET LOCAL search_path
                    TO public, extensions
                """))

                # Serialize executions of this importer.

                conn.execute(text("""
                    SELECT pg_advisory_xact_lock(
                        1300264
                    )
                """))

                revision = conn.execute(text("""
                    SELECT version_num
                    FROM public.alembic_version
                """)).scalar_one()

                if revision != "0002":

                    raise RuntimeError(
                        f"Unexpected revision: {revision}"
                    )

                print("[PASS] Database revision 0002")

                before = get_table_counts(conn)

                # Accept an empty database or a complete
                # snapshot rerun. Reject partial populations.

                if (
                    any(before.values())
                    and before != expected
                ):

                    raise RuntimeError(
                        "Database contains a partial or "
                        "different dataset. Migration aborted."
                    )

                print("\nINITIAL DATABASE COUNTS")

                for table, count in before.items():

                    print(f"{table:<25} {count:>8,}")

                print("\nMIGRATION OPERATIONS")
                print("-" * 65)

                destination_map = load_destinations(
                    conn,
                    catalog,
                    settings.batch_size,
                )

                load_collection_areas(
                    conn,
                    areas,
                    destination_map,
                    settings.batch_size,
                )

                place_map = load_places(
                    conn,
                    places,
                    settings.batch_size,
                )

                load_destination_places(
                    conn,
                    places,
                    destination_map,
                    place_map,
                    settings.batch_size,
                )

                load_destination_features(
                    conn,
                    features,
                    settings.batch_size,
                )

                actual = validate_database(
                    conn,
                    expected,
                )

                if dry_run:

                    transaction.rollback()

                    print(
                        "\nDRY RUN PASSED"
                    )

                    print(
                        "Application data changes "
                        "rolled back."
                    )

                else:

                    transaction.commit()

                    print(
                        "\nMIGRATION COMMITTED"
                    )

                elapsed = (
                    time.perf_counter() - started
                )

                print("\n" + "=" * 70)
                print("MIGRATION SUMMARY")
                print("=" * 70)

                print(
                    "Validated records:",
                    f"{sum(actual.values()):,}",
                )

                print(
                    "Execution time:",
                    f"{elapsed:.2f} seconds",
                )

                print(
                    "Status: SUCCESS"
                )

            except Exception:

                if transaction.is_active:

                    transaction.rollback()

                print(
                    "\nMIGRATION FAILED - "
                    "transaction rolled back."
                )

                raise

    finally:

        engine.dispose()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description=(
            "TripSense AI CSV-to-PostgreSQL migration"
        )
    )

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate inserts and roll back.",
    )

    mode.add_argument(
        "--commit",
        action="store_true",
        help="Persist validated application data.",
    )

    args = parser.parse_args()

    migrate(dry_run=args.dry_run)
