
import json
from pathlib import Path
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from preprocess_data_v2 import CATEGORY_MAPPING
from engineer_features_v2 import (
    CATEGORY_GROUPS,
    engineer_destination_features,
    engineer_place_features,
)


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CONFIG_DIR = BASE_DIR / "data" / "config"

REPORT_PATH = (
    PROCESSED_DIR / "data_validation_report_v2.json"
)

MIN_DESTINATIONS = 100
MIN_MAPPED_DESTINATIONS = 25
TARGET_OSM_OBJECTS = 50000


DATASET_PATHS = {
    "catalog": RAW_DIR / "destinations_v2.csv",
    "raw": RAW_DIR / "places_raw_v2.csv",
    "cleaned": PROCESSED_DIR / "places_cleaned_v2.csv",
    "destinations": (
        PROCESSED_DIR / "destination_features_v2.csv"
    ),
    "places": (
        PROCESSED_DIR / "place_features_v2.csv"
    ),
    "areas": CONFIG_DIR / "collection_areas.csv",
}


# ==================================================
# 1. LOAD DATASETS
# ==================================================

def load_datasets():
    datasets = {}

    for name, path in DATASET_PATHS.items():
        if not path.is_file():
            raise FileNotFoundError(
                f"Missing dataset: {path}"
            )

        datasets[name] = pd.read_csv(path)

    return datasets


# ==================================================
# 2. VALIDATION REPORT
# ==================================================

class ValidationReport:

    def __init__(self):
        self.checks = []

    def check(
        self,
        name,
        condition,
        detail="",
        severity="error",
    ):
        if bool(condition):
            status = "PASS"

        elif severity == "warning":
            status = "WARNING"

        else:
            status = "FAIL"

        self.checks.append({
            "check": name,
            "status": status,
            "detail": str(detail),
        })

    def to_dict(self):
        passed = sum(
            item["status"] == "PASS"
            for item in self.checks
        )

        failed = sum(
            item["status"] == "FAIL"
            for item in self.checks
        )

        warnings = sum(
            item["status"] == "WARNING"
            for item in self.checks
        )

        return {
            "validated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "total_checks": len(self.checks),
            "passed": passed,
            "failed": failed,
            "warnings": warnings,
            "valid": failed == 0,
            "checks": self.checks,
        }


# ==================================================
# 3. DESTINATION CATALOG VALIDATION
# ==================================================

def validate_catalog(catalog, report):
    report.check(
        "Minimum destination count",
        len(catalog) >= MIN_DESTINATIONS,
        f"Destinations: {len(catalog)}",
    )

    report.check(
        "Unique destination IDs",
        catalog["destination_id"].is_unique,
    )

    report.check(
        "Unique destination names",
        catalog["destination"]
        .str.strip()
        .str.casefold()
        .is_unique,
    )

    report.check(
        "No missing catalog values",
        not catalog.isna().any().any(),
    )

    budgets = pd.to_numeric(
        catalog["daily_budget"],
        errors="coerce",
    )

    report.check(
        "Valid illustrative daily budgets",
        budgets.between(1, 100000).all(),
    )

    days = pd.to_numeric(
        catalog["ideal_days"],
        errors="coerce",
    )

    report.check(
        "Valid ideal trip duration",
        (
            days.between(1, 14)
            & days.mod(1).eq(0)
        ).all(),
    )


# ==================================================
# 4. GEOGRAPHIC DATA VALIDATION
# ==================================================

def validate_geographic_data(
    raw,
    cleaned,
    catalog,
    areas,
    report,
):
    report.check(
        "Nonempty cleaned dataset",
        not cleaned.empty,
    )

    report.check(
        "Cleaned records do not exceed raw records",
        len(cleaned) <= len(raw),
    )

    report.check(
        "Unique destination-object pairs",
        not cleaned.duplicated(
            ["destination", "place_id"]
        ).any(),
    )

    report.check(
        "Valid geographic coordinates",
        (
            cleaned["latitude"].between(-90, 90)
            & cleaned["longitude"].between(-180, 180)
        ).all(),
    )

    report.check(
        "Place destination referential integrity",
        cleaned["destination"].isin(
            catalog["destination"]
        ).all(),
    )

    report.check(
        "Collection area referential integrity",
        cleaned["destination"].isin(
            areas["destination"]
        ).all(),
    )

    report.check(
        "Minimum mapped destination count",
        cleaned["destination"].nunique()
        >= MIN_MAPPED_DESTINATIONS,
    )

    report.check(
        "Valid OSM object types",
        cleaned["osm_type"].isin(
            ["node", "way", "relation"]
        ).all(),
    )

    osm_ids = pd.to_numeric(
        cleaned["osm_id"],
        errors="coerce",
    )

    report.check(
        "Valid OSM numeric IDs",
        (
            osm_ids.between(1, 2**53 - 1)
            & osm_ids.mod(1).eq(0)
        ).all(),
    )

    expected_ids = (
        cleaned["osm_type"].astype(str)
        + "_"
        + cleaned["osm_id"].astype(str)
    )

    report.check(
        "Consistent OSM object identities",
        cleaned["place_id"].eq(
            expected_ids
        ).all(),
    )

    report.check(
        "Valid category assignments",
        cleaned["category"].isin(
            CATEGORY_MAPPING
        ).all(),
    )

    expected_groups = (
        cleaned["category"].map(
            CATEGORY_MAPPING
        )
    )

    report.check(
        "Consistent category grouping",
        cleaned["category_group"].eq(
            expected_groups
        ).all(),
    )

    report.check(
        "Valid data provenance",
        cleaned["source"].eq(
            "OpenStreetMap"
        ).all(),
    )

    timestamps = pd.to_datetime(
        cleaned["retrieved_at"],
        errors="coerce",
        utc=True,
        format="mixed",
    )

    report.check(
        "Valid retrieval timestamps",
        timestamps.notna().all(),
    )

    raw_keys = pd.MultiIndex.from_frame(
        raw[["destination", "place_id"]]
    )

    cleaned_keys = pd.MultiIndex.from_frame(
        cleaned[["destination", "place_id"]]
    )

    report.check(
        "Cleaned objects originate from raw data",
        cleaned_keys.isin(raw_keys).all(),
    )

    unique_objects = cleaned["place_id"].nunique()

    report.check(
        "Unique OSM object collection target",
        unique_objects >= TARGET_OSM_OBJECTS,
        (
            f"{unique_objects:,} / "
            f"{TARGET_OSM_OBJECTS:,}"
        ),
        severity="warning",
    )


# ==================================================
# 5. METADATA VALIDATION
# ==================================================

def validate_metadata(cleaned, report):
    expected_flags = {
        "has_name": cleaned["name"].notna(),
        "has_cuisine": (
            cleaned["cuisine"].notna()
            & cleaned["cuisine"].ne("unknown")
        ),
        "has_opening_hours": (
            cleaned["opening_hours"].notna()
        ),
        "has_website": cleaned["website"].notna(),
    }

    for column, expected in expected_flags.items():
        report.check(
            f"Consistent metadata flag: {column}",
            cleaned[column].eq(expected).all(),
        )

    expected_score = pd.DataFrame(
        expected_flags
    ).astype(int).sum(axis=1)

    report.check(
        "Consistent metadata completeness score",
        cleaned["metadata_score"].eq(
            expected_score
        ).all(),
    )


# ==================================================
# 6. DESTINATION FEATURE VALIDATION
# ==================================================

def validate_destination_features(
    features,
    catalog,
    cleaned,
    areas,
    report,
):
    report.check(
        "One feature row per destination",
        (
            len(features) == len(catalog)
            and features["destination"].is_unique
        ),
    )

    report.check(
        "Complete destination feature coverage",
        set(features["destination"])
        == set(catalog["destination"]),
    )

    expected_mapped = features["destination"].isin(
        cleaned["destination"]
    )

    report.check(
        "Consistent geographic coverage flags",
        features["has_osm_data"].eq(
            expected_mapped
        ).all(),
    )

    mapped = features.loc[
        features["has_osm_data"]
    ]

    unmapped = features.loc[
        ~features["has_osm_data"]
    ]

    count_columns = [
        f"{group}_count"
        for group in CATEGORY_GROUPS
    ]

    proportion_columns = [
        f"{group}_proportion"
        for group in CATEGORY_GROUPS
    ]

    report.check(
        "Category counts match total places",
        mapped[count_columns]
        .sum(axis=1)
        .eq(mapped["total_places"])
        .all(),
    )

    report.check(
        "Aggregated counts match cleaned dataset",
        mapped["total_places"].sum()
        == len(cleaned),
    )

    report.check(
        "Category proportions sum to one",
        np.allclose(
            mapped[proportion_columns]
            .sum(axis=1)
            .to_numpy(dtype=float),
            1.0,
        ),
    )

    report.check(
        "Category proportions within valid range",
        mapped[proportion_columns]
        .apply(
            lambda column: column.between(0, 1)
        )
        .all()
        .all(),
    )

    report.check(
        "Category diversity within valid range",
        mapped["category_diversity"]
        .between(0, 1)
        .all(),
    )

    expected_density = (
        mapped["total_places"]
        / mapped["collection_area_km2"]
    )

    report.check(
        "Correct geographic density",
        np.allclose(
            mapped["place_density"],
            expected_density,
        ),
    )

    report.check(
        "Correct logarithmic transformation",
        np.allclose(
            mapped["log_place_density"],
            np.log1p(mapped["place_density"]),
        ),
    )

    unknown_columns = (
        count_columns
        + proportion_columns
        + [
            "total_places",
            "named_places",
            "place_density",
            "log_place_density",
            "category_diversity",
        ]
    )

    report.check(
        "Unknown geographic features preserved",
        unmapped[unknown_columns]
        .isna()
        .all()
        .all(),
    )

    report.check(
        "Nonempty destination text",
        features["destination_text"]
        .fillna("")
        .str.strip()
        .ne("")
        .all(),
    )

    # Recompute features to detect stale or inconsistent
    # generated CSV files.

    expected = engineer_destination_features(
        catalog,
        cleaned,
        areas,
    )

    actual = features.sort_values(
        "destination_id"
    ).reset_index(drop=True)

    # Normalize numeric representations after CSV loading.
    # Preserve missing values without replacing them with zero.

    actual = actual.copy()
    expected = expected.copy()

    numeric_columns = expected.select_dtypes(
        include="number"
    ).columns

    for column in numeric_columns:
        actual[column] = pd.to_numeric(
            actual[column],
            errors="raise",
        ).astype("float64")

        expected[column] = expected[column].astype(
            "float64"
        )

    try:
        pd.testing.assert_frame_equal(
            actual,
            expected,
            check_dtype=False,
            check_exact=False,
            rtol=1e-8,
            atol=1e-10,
        )

        report.check(
            "Destination feature reproducibility",
            True,
        )

    except AssertionError as exc:
        report.check(
            "Destination feature reproducibility",
            False,
            str(exc),
        )


# ==================================================
# 7. PLACE FEATURE VALIDATION
# ==================================================

def validate_place_features(
    place_features,
    cleaned,
    report,
):
    report.check(
        "Place features contain only named places",
        place_features["has_name"].all(),
    )

    report.check(
        "Place feature count matches named places",
        len(place_features)
        == cleaned["has_name"].sum(),
    )

    report.check(
        "Unique place feature associations",
        not place_features.duplicated(
            ["destination", "place_id"]
        ).any(),
    )

    report.check(
        "Nonempty place text",
        place_features["place_text"]
        .fillna("")
        .str.strip()
        .ne("")
        .all(),
    )

    expected = engineer_place_features(cleaned)

    keys = ["destination", "place_id"]

    actual = place_features.sort_values(
        keys
    ).reset_index(drop=True)

    expected = expected.sort_values(
        keys
    ).reset_index(drop=True)

    try:
        pd.testing.assert_frame_equal(
            actual,
            expected,
            check_dtype=False,
            check_exact=False,
            rtol=1e-8,
            atol=1e-10,
        )

        report.check(
            "Place feature reproducibility",
            True,
        )

    except AssertionError as exc:
        report.check(
            "Place feature reproducibility",
            False,
            str(exc),
        )


# ==================================================
# 8. SPECIALIZED DATASET VALIDATION
# ==================================================

def validate_specialized_datasets(
    cleaned,
    report,
):
    expected_groups = {
        "named_places_v2.csv": CATEGORY_GROUPS,

        "food_nightlife_places_v2.csv": [
            "food",
            "nightlife",
        ],

        "attraction_places_v2.csv": [
            "attraction",
        ],

        "transport_places_v2.csv": [
            "transport",
            "rental",
        ],

        "accommodation_places_v2.csv": [
            "accommodation",
        ],
    }

    keys = ["destination", "place_id"]

    for filename, groups in expected_groups.items():
        path = PROCESSED_DIR / filename

        if not path.is_file():
            report.check(
                f"Specialized dataset: {filename}",
                False,
                "File missing.",
            )

            continue

        actual = pd.read_csv(path)

        expected = cleaned.loc[
            cleaned["has_name"]
            & cleaned["category_group"].isin(groups)
        ]

        try:
            pd.testing.assert_frame_equal(
                actual.sort_values(keys)
                .reset_index(drop=True),

                expected.sort_values(keys)
                .reset_index(drop=True),

                check_dtype=False,
                check_exact=False,
                rtol=1e-8,
                atol=1e-10,
            )

            report.check(
                f"Specialized dataset: {filename}",
                True,
                f"{len(actual):,} records",
            )

        except AssertionError as exc:
            report.check(
                f"Specialized dataset: {filename}",
                False,
                str(exc),
            )


# ==================================================
# 9. COMPLETE VALIDATION PIPELINE
# ==================================================

def run_validation(datasets):
    report = ValidationReport()

    catalog = datasets["catalog"]
    raw = datasets["raw"]
    cleaned = datasets["cleaned"]
    features = datasets["destinations"]
    place_features = datasets["places"]
    areas = datasets["areas"]

    validate_catalog(
        catalog,
        report,
    )

    validate_geographic_data(
        raw,
        cleaned,
        catalog,
        areas,
        report,
    )

    validate_metadata(
        cleaned,
        report,
    )

    validate_destination_features(
        features,
        catalog,
        cleaned,
        areas,
        report,
    )

    validate_place_features(
        place_features,
        cleaned,
        report,
    )

    validate_specialized_datasets(
        cleaned,
        report,
    )

    return report.to_dict()


# ==================================================
# 10. MAIN
# ==================================================

def main():
    datasets = load_datasets()

    result = run_validation(datasets)

    REPORT_PATH.write_text(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nTRIPSENSE AI V2 - DATA VALIDATION")
    print("=" * 65)

    for item in result["checks"]:
        print(
            f"[{item['status']}] "
            f"{item['check']}"
        )

        if item["detail"]:
            print(f"    {item['detail']}")

    print("\nVALIDATION SUMMARY")
    print("=" * 65)

    print("Total checks:", result["total_checks"])
    print("Passed:", result["passed"])
    print("Failed:", result["failed"])
    print("Warnings:", result["warnings"])
    print("Dataset valid:", result["valid"])

    print(f"\nReport: {REPORT_PATH}")

    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
