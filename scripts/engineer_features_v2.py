
import json
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
CONFIG_DIR = BASE_DIR / "data" / "config"

CATALOG_PATH = RAW_DIR / "destinations_v2.csv"

PLACES_PATH = (
    PROCESSED_DIR / "places_cleaned_v2.csv"
)

AREAS_PATH = CONFIG_DIR / "collection_areas.csv"

DESTINATION_OUTPUT = (
    PROCESSED_DIR / "destination_features_v2.csv"
)

PLACE_OUTPUT = (
    PROCESSED_DIR / "place_features_v2.csv"
)

REPORT_PATH = (
    PROCESSED_DIR / "feature_engineering_report_v2.json"
)

CATEGORY_GROUPS = [
    "food",
    "nightlife",
    "accommodation",
    "attraction",
    "rental",
    "transport",
]

METADATA_COLUMNS = {
    "has_name": "name_coverage",
    "has_cuisine": "cuisine_coverage",
    "has_opening_hours": "opening_hours_coverage",
    "has_website": "website_coverage",
}


# ==================================================
# 1. INPUT VALIDATION
# ==================================================

def validate_inputs(catalog, places, areas):
    required_catalog = {
        "destination_id",
        "destination",
        "state",
        "category",
        "interests",
        "daily_budget",
        "ideal_days",
        "best_season",
    }

    required_places = {
        "place_id",
        "destination",
        "name",
        "category",
        "category_group",
        "cuisine",
        "latitude",
        "longitude",
        *METADATA_COLUMNS.keys(),
    }

    required_areas = {
        "destination",
        "latitude",
        "longitude",
        "radius_m",
    }

    for name, df, required in [
        ("catalog", catalog, required_catalog),
        ("places", places, required_places),
        ("areas", areas, required_areas),
    ]:
        missing = required - set(df.columns)

        if missing:
            raise ValueError(
                f"{name}: missing columns {missing}"
            )

    if catalog["destination"].duplicated().any():
        raise ValueError(
            "Duplicate catalog destinations."
        )

    if areas["destination"].duplicated().any():
        raise ValueError(
            "Duplicate collection areas."
        )

    if places.duplicated(
        ["destination", "place_id"]
    ).any():
        raise ValueError(
            "Duplicate destination-object pairs."
        )

    catalog_names = set(catalog["destination"])
    area_names = set(areas["destination"])
    place_names = set(places["destination"])

    if not area_names.issubset(catalog_names):
        raise ValueError(
            "Unknown collection destination."
        )

    if not place_names.issubset(area_names):
        raise ValueError(
            "Places outside configured destinations."
        )

    if not places["category_group"].isin(
        CATEGORY_GROUPS
    ).all():
        raise ValueError(
            "Unsupported category group."
        )

    radius = pd.to_numeric(
        areas["radius_m"],
        errors="raise",
    )

    if not radius.between(1000, 15000).all():
        raise ValueError(
            "Invalid collection radius."
        )

    for column in METADATA_COLUMNS:
        if (
            places[column].isna().any()
            or not places[column].isin(
                [True, False]
            ).all()
        ):
            raise ValueError(
                f"Invalid metadata flag: {column}"
            )


# ==================================================
# 2. CATEGORY DIVERSITY
# ==================================================

def normalized_entropy(counts):
    counts = np.asarray(
        counts,
        dtype=float,
    )

    if (
        not np.isfinite(counts).all()
        or (counts < 0).any()
    ):
        raise ValueError(
            "Counts must be finite and nonnegative."
        )

    total = counts.sum()

    if total == 0:
        return np.nan

    if len(counts) <= 1:
        return 0.0

    probabilities = counts / total

    positive = probabilities[
        probabilities > 0
    ]

    entropy = -np.sum(
        positive * np.log(positive)
    )

    normalized = (
        entropy / np.log(len(counts))
    )

    return float(
        np.clip(normalized, 0, 1)
    )


# ==================================================
# 3. GEOGRAPHIC AGGREGATION
# ==================================================

def aggregate_places(places):
    counts = (
        places.groupby(
            ["destination", "category_group"]
        )
        .size()
        .unstack(fill_value=0)
        .reindex(
            columns=CATEGORY_GROUPS,
            fill_value=0,
        )
    )

    counts.columns = [
        f"{column}_count"
        for column in counts.columns
    ]

    counts["total_places"] = counts.sum(
        axis=1
    )

    named_counts = (
        places.groupby("destination")["has_name"]
        .sum()
        .rename("named_places")
    )

    metadata = (
        places.groupby("destination")[
            list(METADATA_COLUMNS)
        ]
        .mean()
        .rename(columns=METADATA_COLUMNS)
    )

    features = (
        counts
        .join(named_counts)
        .join(metadata)
        .reset_index()
    )

    return features


# ==================================================
# 4. DESTINATION TEXT FEATURES
# ==================================================

def build_destination_text(df):
    columns = [
        "destination",
        "state",
        "category",
        "interests",
    ]

    text = (
        df[columns]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
    )

    return (
        text.str.lower()
        .str.replace("_", " ", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )


# ==================================================
# 5. DESTINATION FEATURE ENGINEERING
# ==================================================

def engineer_destination_features(
    catalog,
    places,
    areas,
):
    validate_inputs(
        catalog,
        places,
        areas,
    )

    geographic = aggregate_places(places)

    collection_areas = areas.rename(
        columns={
            "latitude": "center_latitude",
            "longitude": "center_longitude",
        }
    )

    features = catalog.merge(
        collection_areas,
        on="destination",
        how="left",
        validate="one_to_one",
    )

    features = features.merge(
        geographic,
        on="destination",
        how="left",
        validate="one_to_one",
    )

    features["has_osm_data"] = (
        features["total_places"].notna()
    )

    features["has_collection_area"] = (
        features["radius_m"].notna()
    )

    count_columns = [
        f"{group}_count"
        for group in CATEGORY_GROUPS
    ]

    count_columns += [
        "total_places",
        "named_places",
    ]

    # Unmapped destinations retain missing values.
    # Missing coverage is not the same as zero places.

    for column in count_columns:
        features[column] = (
            features[column].astype("Int64")
        )

    features["radius_km"] = (
        features["radius_m"] / 1000
    )

    features["collection_area_km2"] = (
        np.pi * features["radius_km"] ** 2
    )

    features["place_density"] = (
        features["total_places"]
        / features["collection_area_km2"]
    )

    features["named_place_density"] = (
        features["named_places"]
        / features["collection_area_km2"]
    )

    features["log_place_density"] = np.log1p(
        features["place_density"].astype(float)
    )

    for group in CATEGORY_GROUPS:
        count_column = f"{group}_count"

        features[f"{group}_density"] = (
            features[count_column]
            / features["collection_area_km2"]
        )

        features[f"{group}_proportion"] = (
            features[count_column]
            / features["total_places"]
        )

    category_columns = [
        f"{group}_count"
        for group in CATEGORY_GROUPS
    ]

    features["category_diversity"] = np.nan

    mapped = features["has_osm_data"]

    if mapped.any():
        features.loc[
            mapped,
            "category_diversity",
        ] = features.loc[
            mapped,
            category_columns,
        ].apply(
            lambda row: normalized_entropy(
                row.to_numpy(dtype=float)
            ),
            axis=1,
        )

    features["destination_text"] = (
        build_destination_text(features)
    )

    return features.sort_values(
        "destination_id"
    ).reset_index(drop=True)


# ==================================================
# 6. PLACE TEXT FEATURES
# ==================================================

def engineer_place_features(places):
    named = places.loc[
        places["has_name"]
    ].copy()

    cuisine = (
        named["cuisine"]
        .fillna("")
        .astype(str)
        .str.lower()
        .str.strip()
        .replace("unknown", "")
    )

    named["place_text"] = (
        named["name"].fillna("").astype(str)
        + " "
        + named["category"].astype(str)
        + " "
        + named["category_group"].astype(str)
        + " "
        + cuisine
    )

    named["place_text"] = (
        named["place_text"]
        .str.lower()
        .str.replace(
            r"[_;]+",
            " ",
            regex=True,
        )
        .str.replace(
            r"\s+",
            " ",
            regex=True,
        )
        .str.strip()
    )

    return named.reset_index(drop=True)


# ==================================================
# 7. FEATURE VALIDATION
# ==================================================

def validate_features(features):
    mapped = features["has_osm_data"]

    mapped_features = features.loc[mapped]

    proportion_columns = [
        f"{group}_proportion"
        for group in CATEGORY_GROUPS
    ]

    if not np.allclose(
        mapped_features[
            proportion_columns
        ].sum(axis=1).to_numpy(dtype=float),
        1.0,
    ):
        raise ValueError(
            "Category proportions must sum to one."
        )

    if not mapped_features[
        "category_diversity"
    ].between(0, 1).all():
        raise ValueError(
            "Invalid diversity score."
        )

    if not mapped_features[
        "place_density"
    ].ge(0).all():
        raise ValueError(
            "Invalid place density."
        )

    if not features.loc[
        ~mapped,
        "total_places",
    ].isna().all():
        raise ValueError(
            "Unmapped destinations must retain "
            "unknown geographic counts."
        )

    if features[
        "destination_text"
    ].str.strip().eq("").any():
        raise ValueError(
            "Empty destination text."
        )


# ==================================================
# 8. MAIN PIPELINE
# ==================================================

def main():
    catalog = pd.read_csv(CATALOG_PATH)

    places = pd.read_csv(PLACES_PATH)

    areas = pd.read_csv(AREAS_PATH)

    destination_features = (
        engineer_destination_features(
            catalog,
            places,
            areas,
        )
    )

    place_features = engineer_place_features(
        places
    )

    validate_features(
        destination_features
    )

    destination_features.to_csv(
        DESTINATION_OUTPUT,
        index=False,
        encoding="utf-8",
    )

    place_features.to_csv(
        PLACE_OUTPUT,
        index=False,
        encoding="utf-8",
    )

    mapped = int(
        destination_features[
            "has_osm_data"
        ].sum()
    )

    report = {
        "destination_records": len(
            destination_features
        ),
        "destination_columns": len(
            destination_features.columns
        ),
        "mapped_destinations": mapped,
        "unmapped_destinations": (
            len(destination_features) - mapped
        ),
        "place_records": len(place_features),
        "place_columns": len(
            place_features.columns
        ),
        "category_groups": CATEGORY_GROUPS,
        "missing_geographic_features_preserved": True,
        "destination_features": list(
            destination_features.columns
        ),
    }

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\nFEATURE ENGINEERING SUMMARY")
    print("=" * 50)

    print(
        json.dumps(report, indent=2)
    )

    print(
        f"\nDestination dataset: "
        f"{DESTINATION_OUTPUT}"
    )

    print(
        f"Place dataset: {PLACE_OUTPUT}"
    )


if __name__ == "__main__":
    main()
