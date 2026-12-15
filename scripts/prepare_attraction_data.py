
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "places_cleaned.csv"
)

OUTPUT_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "attraction_places.csv"
)


CATEGORY_LABELS = {
    "attraction": "Tourist Attraction",
    "museum": "Museum",
    "viewpoint": "Viewpoint",
    "monument": "Monument",
    "memorial": "Memorial",
    "fort": "Fort",
    "castle": "Castle",
    "ruins": "Historical Ruins",
    "park": "Park",
    "archaeological_site": "Archaeological Site"
}


CATEGORY_INTERESTS = {
    "attraction":
        "sightseeing tourism",

    "museum":
        "history culture art education sightseeing",

    "viewpoint":
        "nature mountains scenery photography sightseeing",

    "monument":
        "history heritage architecture culture photography sightseeing",

    "memorial":
        "history heritage culture sightseeing",

    "fort":
        "history heritage architecture culture photography sightseeing",

    "castle":
        "history heritage architecture culture photography sightseeing",

    "ruins":
        "history heritage archaeology architecture sightseeing",

    "park":
        "nature relaxation outdoors family sightseeing",

    "archaeological_site":
        "history heritage archaeology culture education sightseeing"
}


CATEGORY_VISIT_MINUTES = {
    "attraction": 60,
    "museum": 90,
    "viewpoint": 30,
    "monument": 45,
    "memorial": 30,
    "fort": 120,
    "castle": 90,
    "ruins": 60,
    "park": 60,
    "archaeological_site": 90
}


VALID_ATTRACTION_CATEGORIES = list(
    CATEGORY_LABELS
)


FINAL_COLUMNS = [
    "place_id",
    "destination",
    "name",
    "category",
    "category_label",
    "category_group",
    "latitude",
    "longitude",
    "interest_tags",
    "combined_features",
    "estimated_visit_minutes",
    "duration_status",
    "estimated_entry_fee_inr",
    "entry_fee_status",
    "opening_hours",
    "opening_hours_status",
    "website",
    "has_name",
    "has_website",
    "has_opening_hours",
    "metadata_score",
    "source",
    "retrieved_at"
]


def has_known_value(series):
    """Identify meaningful non-placeholder values."""

    return ~(
        series.astype("string")
        .fillna("")
        .str.strip()
        .str.lower()
        .isin([
            "",
            "unknown",
            "none",
            "nan",
            "unnamed"
        ])
    )


def prepare_attraction_data(
    input_path=INPUT_PATH,
    output_path=OUTPUT_PATH
):
    """Prepare attraction records for itinerary optimization."""

    input_path = Path(input_path)
    output_path = Path(output_path)

    df = pd.read_csv(input_path)

    required_columns = [
        "place_id",
        "destination",
        "name",
        "category",
        "category_group",
        "latitude",
        "longitude",
        "opening_hours",
        "website",
        "source",
        "retrieved_at"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    original_count = len(df)

    # Filter supported attraction records.

    attractions = df[
        (df["category_group"] == "attraction")
        &
        df["category"].isin(
            VALID_ATTRACTION_CATEGORIES
        )
    ].copy()

    candidate_count = len(attractions)

    # Validate identifiers and names.

    attractions = attractions[
        has_known_value(attractions["place_id"])
        &
        has_known_value(attractions["destination"])
        &
        has_known_value(attractions["name"])
    ].copy()

    for column in [
        "place_id",
        "destination",
        "name"
    ]:
        attractions[column] = (
            attractions[column]
            .astype("string")
            .str.strip()
        )

    # Validate geographic coordinates.

    for column in ["latitude", "longitude"]:
        attractions[column] = pd.to_numeric(
            attractions[column],
            errors="coerce"
        )

    attractions = attractions[
        attractions["latitude"].between(-90, 90)
        &
        attractions["longitude"].between(-180, 180)
    ].copy()

    # Remove repeated identifiers.

    attractions = (
        attractions.drop_duplicates(
            subset=["destination", "place_id"]
        )
        .reset_index(drop=True)
    )

    if attractions.empty:
        raise ValueError(
            "No usable attraction records remain."
        )

    # Generate category and interest features.

    attractions["category_label"] = (
        attractions["category"]
        .map(CATEGORY_LABELS)
    )

    attractions["interest_tags"] = (
        attractions["category"]
        .map(CATEGORY_INTERESTS)
    )

    attractions["combined_features"] = (
        attractions["name"].str.lower()
        + " "
        + attractions["category_label"].str.lower()
        + " "
        + attractions["interest_tags"]
    ).str.replace(
        r"\s+",
        " ",
        regex=True
    ).str.strip()

    # Generate heuristic visit durations.

    attractions["estimated_visit_minutes"] = (
        attractions["category"]
        .map(CATEGORY_VISIT_MINUTES)
        .astype(int)
    )

    attractions["duration_status"] = (
        "heuristic_estimate"
    )

    # Unknown fees are not treated as free entry.

    attractions["estimated_entry_fee_inr"] = np.nan

    attractions["entry_fee_status"] = "unknown"

    # Generate metadata availability flags.

    attractions["has_name"] = has_known_value(
        attractions["name"]
    )

    attractions["has_website"] = has_known_value(
        attractions["website"]
    )

    attractions["has_opening_hours"] = (
        has_known_value(
            attractions["opening_hours"]
        )
    )

    attractions["metadata_score"] = (
        attractions[
            [
                "has_name",
                "has_website",
                "has_opening_hours"
            ]
        ]
        .mean(axis=1)
    )

    attractions["opening_hours_status"] = np.where(
        attractions["has_opening_hours"],
        "recorded_unverified",
        "unknown"
    )

    # Select canonical output schema.

    final = attractions[
        FINAL_COLUMNS
    ].reset_index(drop=True)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    final.to_csv(
        output_path,
        index=False
    )

    # Preprocessing summary.

    print("Attraction preprocessing completed.")

    print(
        "Original place records:",
        original_count
    )

    print(
        "Supported attraction candidates:",
        candidate_count
    )

    print(
        "Final attraction records:",
        len(final)
    )

    print(
        "Removed candidate records:",
        candidate_count - len(final)
    )

    print("\nDestination distribution:")

    print(
        final["destination"].value_counts()
    )

    print("\nCategory distribution:")

    print(
        final["category"].value_counts()
    )

    print("\nOutput path:", output_path)

    return final


if __name__ == "__main__":

    prepare_attraction_data()
