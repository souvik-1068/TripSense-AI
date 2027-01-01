
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]

CATALOG_PATH = ROOT / "data/raw/destinations_v2.csv"

FEATURE_PATH = (
    ROOT / "data/processed/destination_features_v2.csv"
)


def validate_sources():

    print("=" * 70)
    print("TRIPSENSE AI V2 - MIGRATION SOURCE VALIDATION")
    print("=" * 70)

    assert CATALOG_PATH.is_file()
    assert FEATURE_PATH.is_file()

    catalog = pd.read_csv(CATALOG_PATH)
    features = pd.read_csv(FEATURE_PATH)

    assert len(catalog) == 100
    assert len(features) == 100

    print("[PASS] Source row counts")

    assert catalog["destination_id"].notna().all()
    assert features["destination_id"].notna().all()

    assert catalog["destination_id"].is_unique
    assert features["destination_id"].is_unique

    assert set(catalog["destination_id"]) == set(
        features["destination_id"]
    )

    print("[PASS] Destination identity integrity")

    assert catalog["destination"].is_unique
    assert not catalog.isna().any().any()

    print("[PASS] Destination catalog completeness")

    assert (catalog["daily_budget"] > 0).all()
    assert (catalog["ideal_days"] > 0).all()

    print("[PASS] Positive budget and duration")

    # Ensure descriptive fields match between datasets.

    catalog_sorted = (
        catalog.sort_values("destination_id")
        .reset_index(drop=True)
    )

    features_sorted = (
        features.sort_values("destination_id")
        .reset_index(drop=True)
    )

    pd.testing.assert_frame_equal(
        catalog_sorted,
        features_sorted[catalog.columns],
        check_dtype=False,
    )

    print("[PASS] Catalog and feature consistency")

    for flag in (
        "has_osm_data",
        "has_collection_area",
    ):

        assert features[flag].notna().all()

        assert pd.api.types.is_bool_dtype(
            features[flag]
        ), flag

    mapped = features.loc[
        features["has_osm_data"]
    ]

    unmapped = features.loc[
        ~features["has_osm_data"]
    ]

    assert len(mapped) == 25
    assert len(unmapped) == 75

    print("[PASS] Geographic coverage")

    assert mapped["center_latitude"].between(
        -90, 90
    ).all()

    assert mapped["center_longitude"].between(
        -180, 180
    ).all()

    assert (mapped["radius_m"] > 0).all()

    print("[PASS] Geographic coordinate ranges")

    integer_columns = [
        "radius_m",
        "food_count",
        "nightlife_count",
        "accommodation_count",
        "attraction_count",
        "rental_count",
        "transport_count",
        "total_places",
        "named_places",
    ]

    for column in integer_columns:

        values = features[column].dropna()

        assert np.isfinite(values).all(), column

        assert (values >= 0).all(), column

        assert (values % 1 == 0).all(), column

    print("[PASS] Integer feature compatibility")

    assert (
        mapped["named_places"]
        <= mapped["total_places"]
    ).all()

    print("[PASS] Place count consistency")

    proportion_columns = [
        column
        for column in features.columns
        if column.endswith("_proportion")
    ]

    for column in proportion_columns:

        assert features[column].dropna().between(
            0, 1
        ).all(), column

    print("[PASS] Category proportion ranges")

    numeric = features.select_dtypes(
        include="number"
    )

    assert not np.isinf(
        numeric.to_numpy(dtype=float)
    ).any()

    print("[PASS] No infinite numeric features")

    geographic_columns = [
        column
        for column in features.columns
        if column not in catalog.columns
        and column not in (
            "has_osm_data",
            "has_collection_area",
            "destination_text",
        )
    ]

    assert unmapped[
        geographic_columns
    ].isna().all().all()

    print("[PASS] Unknown geographic values preserved")

    assert features["destination_text"].notna().all()

    print("[PASS] Destination text completeness")

    print("\n" + "=" * 70)
    print("SOURCE VALIDATION SUMMARY")
    print("=" * 70)

    print("Destinations:", len(catalog))
    print("Feature rows:", len(features))
    print("Mapped destinations:", len(mapped))
    print("Unmapped destinations:", len(unmapped))
    print("Reported place count:", int(
        mapped["total_places"].sum()
    ))

    print("\nCONFIRMED SOURCE VALIDATION: PASSED")


if __name__ == "__main__":
    validate_sources()
