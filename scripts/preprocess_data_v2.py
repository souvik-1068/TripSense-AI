
import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

INPUT_PATH = RAW_DIR / "places_raw_v2.csv"

OUTPUT_PATH = PROCESSED_DIR / "places_cleaned_v2.csv"

REPORT_PATH = PROCESSED_DIR / "preprocessing_report_v2.json"

CATALOG_PATH = RAW_DIR / "destinations_v2.csv"

REQUIRED_COLUMNS = [
    "place_id",
    "destination",
    "name",
    "category",
    "latitude",
    "longitude",
    "cuisine",
    "opening_hours",
    "website",
    "source",
    "retrieved_at",
    "osm_type",
    "osm_id",
]

CATEGORY_GROUPS = {
    "food": {
        "restaurant",
        "cafe",
        "fast_food",
    },
    "nightlife": {
        "bar",
        "pub",
        "nightclub",
    },
    "accommodation": {
        "hotel",
        "hostel",
        "guest_house",
    },
    "attraction": {
        "attraction",
        "museum",
        "viewpoint",
        "monument",
        "memorial",
        "fort",
        "castle",
        "ruins",
        "park",
        "archaeological_site",
    },
    "rental": {
        "bicycle_rental",
        "motorcycle_rental",
        "car_rental",
    },
    "transport": {
        "bus_station",
        "bus_stop",
        "station",
        "taxi",
    },
}

CATEGORY_MAPPING = {
    category: group
    for group, categories in CATEGORY_GROUPS.items()
    for category in categories
}


# ==================================================
# 1. TEXT STANDARDIZATION
# ==================================================

def normalize_text(series):
    return (
        series.astype("string")
        .str.normalize("NFKC")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
        .replace("", pd.NA)
    )


# ==================================================
# 2. CATEGORY GROUPING
# ==================================================

def group_category(category):
    return CATEGORY_MAPPING.get(
        category,
        "other",
    )


# ==================================================
# 3. DATA CLEANING
# ==================================================

def clean_data(df, valid_destinations):
    df = df.copy()

    missing_columns = (
        set(REQUIRED_COLUMNS) - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    report = {
        "original_records": len(df),
    }

    text_columns = [
        "place_id",
        "destination",
        "name",
        "category",
        "cuisine",
        "opening_hours",
        "website",
        "source",
        "retrieved_at",
        "osm_type",
    ]

    for column in text_columns:
        df[column] = normalize_text(df[column])

    df["category"] = (
        df["category"].str.lower()
    )

    df["osm_type"] = (
        df["osm_type"].str.lower()
    )

    # Validate destination membership.

    valid_mask = df["destination"].isin(
        valid_destinations
    )

    report["invalid_destinations_removed"] = int(
        (~valid_mask).sum()
    )

    df = df.loc[valid_mask].copy()

    # Validate geographic coordinates.

    for column in ["latitude", "longitude"]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    valid_coordinates = (
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    )

    report["invalid_coordinates_removed"] = int(
        (~valid_coordinates).sum()
    )

    df = df.loc[valid_coordinates].copy()

    # Validate OSM identity.

    df["osm_id"] = pd.to_numeric(
        df["osm_id"],
        errors="coerce",
    )

    valid_identity = (
        df["osm_type"].isin(
            ["node", "way", "relation"]
        )
        & df["osm_id"].notna()
        & df["osm_id"].between(1, 2**53 - 1)
        & df["osm_id"].mod(1).eq(0)
    )

    report["invalid_osm_identity_removed"] = int(
        (~valid_identity).sum()
    )

    df = df.loc[valid_identity].copy()

    df["osm_id"] = df["osm_id"].astype("int64")

    expected_ids = (
        df["osm_type"]
        + "_"
        + df["osm_id"].astype("string")
    )

    matching_ids = (
        df["place_id"]
        .eq(expected_ids)
        .fillna(False)
    )

    report["mismatched_ids_removed"] = int(
        (~matching_ids).sum()
    )

    df = df.loc[matching_ids].copy()

    # Validate source and retrieval timestamp.

    timestamps = pd.to_datetime(
        df["retrieved_at"],
        errors="coerce",
        utc=True,
        format="mixed",
    )

    valid_provenance = (
        df["source"].eq("OpenStreetMap").fillna(False)
        & timestamps.notna()
    )

    report["invalid_provenance_removed"] = int(
        (~valid_provenance).sum()
    )

    df = df.loc[valid_provenance].copy()

    df["retrieved_at"] = (
        timestamps.loc[df.index]
        .dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    )

    # Validate supported categories.

    supported = df["category"].isin(
        CATEGORY_MAPPING
    )

    report["unsupported_categories_removed"] = int(
        (~supported).sum()
    )

    df = df.loc[supported].copy()

    df["category_group"] = (
        df["category"].map(CATEGORY_MAPPING)
    )

    # Preserve missing metadata.

    df["cuisine"] = (
        df["cuisine"]
        .str.lower()
        .fillna("unknown")
    )

    df["has_name"] = df["name"].notna()

    df["has_cuisine"] = (
        df["cuisine"].ne("unknown")
    )

    df["has_opening_hours"] = (
        df["opening_hours"].notna()
    )

    df["has_website"] = (
        df["website"].notna()
    )

    # Prefer records with more available metadata.

    df["metadata_score"] = (
        df[
            [
                "has_name",
                "has_cuisine",
                "has_opening_hours",
                "has_website",
            ]
        ]
        .astype(int)
        .sum(axis=1)
    )

    df = df.sort_values(
        ["metadata_score", "retrieved_at"],
        ascending=[False, False],
        kind="stable",
    )

    # Remove repeated destination-object pairs.

    before_deduplication = len(df)

    df = df.drop_duplicates(
        subset=["destination", "place_id"],
        keep="first",
    )

    report["exact_duplicates_removed"] = (
        before_deduplication - len(df)
    )

    # Preserve cross-destination associations.

    report["cross_area_repeated_records"] = int(
        len(df) - df["place_id"].nunique()
    )

    df = df.sort_values(
        ["destination", "category", "place_id"]
    ).reset_index(drop=True)

    report.update({
        "cleaned_records": len(df),
        "total_removed": (
            report["original_records"] - len(df)
        ),
        "unique_osm_objects": int(
            df["place_id"].nunique()
        ),
        "mapped_destinations": int(
            df["destination"].nunique()
        ),
        "named_places": int(
            df["has_name"].sum()
        ),
        "unnamed_places": int(
            (~df["has_name"]).sum()
        ),
        "category_groups": {
            str(key): int(value)
            for key, value in
            df["category_group"].value_counts().items()
        },
    })

    return df, report


# ==================================================
# 4. GENERATE SPECIALIZED DATASETS
# ==================================================

def create_specialized_datasets(df):
    named = df.loc[df["has_name"]].copy()

    datasets = {
        "named_places_v2.csv": named,

        "food_nightlife_places_v2.csv": named.loc[
            named["category_group"].isin(
                ["food", "nightlife"]
            )
        ],

        "attraction_places_v2.csv": named.loc[
            named["category_group"].eq(
                "attraction"
            )
        ],

        "transport_places_v2.csv": named.loc[
            named["category_group"].isin(
                ["transport", "rental"]
            )
        ],

        "accommodation_places_v2.csv": named.loc[
            named["category_group"].eq(
                "accommodation"
            )
        ],
    }

    counts = {}

    for filename, dataset in datasets.items():
        output_path = PROCESSED_DIR / filename

        dataset.to_csv(
            output_path,
            index=False,
            encoding="utf-8",
        )

        counts[filename] = len(dataset)

        print(
            f"{filename}: {len(dataset):,} records"
        )

    return counts


# ==================================================
# 5. MAIN PIPELINE
# ==================================================

def main():
    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    raw = pd.read_csv(INPUT_PATH)

    catalog = pd.read_csv(CATALOG_PATH)

    valid_destinations = set(
        catalog["destination"]
    )

    cleaned, report = clean_data(
        raw,
        valid_destinations,
    )

    if cleaned.empty:
        raise RuntimeError(
            "No valid records after cleaning."
        )

    cleaned.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8",
    )

    print("\nSPECIALIZED DATASETS")
    print("=" * 50)

    report["specialized_datasets"] = (
        create_specialized_datasets(cleaned)
    )

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nPREPROCESSING SUMMARY")
    print("=" * 50)

    print(
        json.dumps(report, indent=2)
    )

    print(f"\nCleaned dataset: {OUTPUT_PATH}")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
