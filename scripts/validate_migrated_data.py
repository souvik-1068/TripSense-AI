
import sys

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


def normalize(frame):

    frame = frame.copy()

    for column in frame.columns:

        if (
            pd.api.types.is_string_dtype(frame[column])
            or pd.api.types.is_object_dtype(frame[column])
        ):

            frame[column] = frame[column].map(
                lambda value: (
                    value.strip() or None
                    if isinstance(value, str)
                    else value
                )
            )

    return frame


def compare_frames(
    expected,
    actual,
    sort_columns,
):

    expected = normalize(expected)

    actual = normalize(actual)

    expected = expected.sort_values(
        sort_columns
    ).reset_index(drop=True)

    actual = actual.sort_values(
        sort_columns
    ).reset_index(drop=True)

    pd.testing.assert_frame_equal(
        expected,
        actual[expected.columns],
        check_dtype=False,
        check_exact=False,
        rtol=1e-10,
        atol=1e-10,
    )


def validate():

    settings = MigrationSettings()

    csv_options = {
        "keep_default_na": False,
        "na_values": [""],
    }

    catalog = pd.read_csv(
        settings.catalog_path,
        **csv_options,
    )

    areas = pd.read_csv(
        settings.collection_areas_path,
        **csv_options,
    )

    places = pd.read_csv(
        settings.places_path,
        dtype={
            "osm_id": "int64",
        },
        **csv_options,
    )

    features = pd.read_csv(
        settings.feature_path,
        **csv_options,
    )

    engine = get_engine()

    try:

        with engine.connect() as conn:

            conn.execute(text("""
                SET LOCAL search_path
                TO public, extensions
            """))

            print("=" * 70)
            print("TRIPSENSE AI V2 - DATA RECONCILIATION")
            print("=" * 70)

            # 1. Destination catalog

            db_catalog = pd.read_sql(
                text("""
                    SELECT *
                    FROM tripsense.destinations
                """),
                conn,
            )

            compare_frames(
                catalog,
                db_catalog,
                ["destination_id"],
            )

            print("[PASS] Destination catalog parity")

            # 2. Collection areas

            db_areas = pd.read_sql(
                text("""
                    SELECT
                        d.destination,
                        a.latitude,
                        a.longitude,
                        a.radius_m
                    FROM tripsense.collection_areas a
                    JOIN tripsense.destinations d
                        ON a.destination_id =
                           d.destination_id
                """),
                conn,
            )

            compare_frames(
                areas.drop_duplicates(),
                db_areas,
                ["destination"],
            )

            print("[PASS] Collection area parity")

            # 3. OSM place metadata

            place_columns = [
                "osm_type",
                "osm_id",
                "name",
                "category",
                "latitude",
                "longitude",
                "cuisine",
                "opening_hours",
                "website",
                "source",
                "retrieved_at",
            ]

            expected_places = places[
                place_columns
            ].copy()

            expected_places["retrieved_at"] = (
                pd.to_datetime(
                    expected_places["retrieved_at"],
                    utc=True,
                    format="mixed",
                )
            )

            expected_places = (
                expected_places
                .sort_values("retrieved_at")
                .drop_duplicates(
                    ["osm_type", "osm_id"],
                    keep="last",
                )
            )

            db_places = pd.read_sql(
                text("""
                    SELECT
                        osm_type,
                        osm_id,
                        name,
                        category,
                        latitude,
                        longitude,
                        cuisine,
                        opening_hours,
                        website,
                        source,
                        retrieved_at
                    FROM tripsense.places
                """),
                conn,
            )

            db_places["retrieved_at"] = (
                pd.to_datetime(
                    db_places["retrieved_at"],
                    utc=True,
                )
            )

            compare_frames(
                expected_places,
                db_places,
                ["osm_type", "osm_id"],
            )

            print("[PASS] OSM place metadata parity")

            # 4. Destination-place associations

            link_columns = [
                "destination",
                "osm_type",
                "osm_id",
            ]

            expected_links = places[
                link_columns
            ].drop_duplicates()

            db_links = pd.read_sql(
                text("""
                    SELECT
                        d.destination,
                        p.osm_type,
                        p.osm_id
                    FROM tripsense.destination_places dp
                    JOIN tripsense.destinations d
                        ON dp.destination_id =
                           d.destination_id
                    JOIN tripsense.places p
                        ON dp.place_id = p.place_id
                """),
                conn,
            )

            compare_frames(
                expected_links,
                db_links,
                link_columns,
            )

            print("[PASS] Association parity")

            # 5. Destination features

            duplicated_columns = [
                column
                for column in catalog.columns
                if column != "destination_id"
            ]

            expected_features = features.drop(
                columns=duplicated_columns
            )

            db_features = pd.read_sql(
                text("""
                    SELECT *
                    FROM tripsense.destination_features
                """),
                conn,
            )

            compare_frames(
                expected_features,
                db_features,
                ["destination_id"],
            )

            print("[PASS] Destination feature parity")

            print("\n" + "=" * 70)
            print("DATABASE-TO-CSV PARITY: PASSED")
            print("=" * 70)

    finally:

        engine.dispose()


if __name__ == "__main__":

    validate()
