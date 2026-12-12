
import re
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data/processed/places_cleaned.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "data/processed/food_nightlife_places.csv"
)

VALID_CATEGORIES = {
    "restaurant",
    "cafe",
    "fast_food",
    "bar",
    "pub",
    "nightclub"
}


def has_known_value(series):

    values = (
        series.fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    return ~values.isin([
        "",
        "unknown",
        "none",
        "nan"
    ])


def clean_cuisine(value):

    if pd.isna(value):
        return ""

    value = str(value).lower().strip()

    if value in ["unknown", "none", "nan", ""]:
        return ""

    value = re.sub(r"[;,|]", " ", value)

    value = value.replace("_", " ")

    value = re.sub(r"\s+", " ", value)

    return value.strip()


def prepare_food_places(
    input_path=INPUT_PATH,
    output_path=OUTPUT_PATH
):

    places = pd.read_csv(input_path)

    required_columns = {
        "place_id",
        "destination",
        "name",
        "category",
        "category_group",
        "latitude",
        "longitude",
        "cuisine",
        "opening_hours",
        "website",
        "source",
        "retrieved_at"
    }

    missing_columns = (
        required_columns - set(places.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing columns: {missing_columns}"
        )

    original_count = len(places)

    # Filter relevant establishment categories

    food_places = places[
        places["category_group"].isin([
            "food",
            "nightlife"
        ])
        &
        places["category"].isin(VALID_CATEGORIES)
    ].copy()

    candidate_count = len(food_places)

    # Remove missing or invalid identifiers

    food_places = food_places.dropna(
        subset=["place_id", "destination"]
    ).copy()

    # Remove unnamed establishments

    food_places["has_valid_name"] = (
        has_known_value(food_places["name"])
        &
        ~food_places["name"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
        .eq("unnamed")
    )

    food_places = food_places[
        food_places["has_valid_name"]
    ].copy()

    food_places["name"] = (
        food_places["name"].str.strip()
    )

    food_places["destination"] = (
        food_places["destination"].str.strip()
    )

    # Validate geographic coordinates

    for column in ["latitude", "longitude"]:

        food_places[column] = pd.to_numeric(
            food_places[column],
            errors="coerce"
        )

    food_places = food_places[
        food_places["latitude"].between(-90, 90)
        &
        food_places["longitude"].between(-180, 180)
    ].copy()

    # Remove duplicate OSM records

    food_places = food_places.drop_duplicates(
        subset=["destination", "place_id"]
    ).reset_index(drop=True)

    # Cuisine normalization

    food_places["cuisine_clean"] = (
        food_places["cuisine"].apply(clean_cuisine)
    )

    # Metadata availability

    food_places["has_cuisine"] = (
        food_places["cuisine_clean"].ne("")
    )

    food_places["has_website"] = has_known_value(
        food_places["website"]
    )

    food_places["has_opening_hours"] = (
        has_known_value(food_places["opening_hours"])
    )

    metadata_columns = [
        "has_cuisine",
        "has_website",
        "has_opening_hours"
    ]

    food_places["metadata_score"] = (
        food_places[metadata_columns]
        .astype(int)
        .mean(axis=1)
    )

    # Content-based recommendation features

    food_places["combined_features"] = (
        food_places["category"]
        .str.replace("_", " ", regex=False)
        + " "
        + food_places["cuisine_clean"]
    ).str.lower().str.strip()

    final_columns = [
        "place_id",
        "destination",
        "name",
        "category",
        "category_group",
        "latitude",
        "longitude",
        "cuisine",
        "cuisine_clean",
        "opening_hours",
        "website",
        "has_cuisine",
        "has_website",
        "has_opening_hours",
        "metadata_score",
        "combined_features",
        "source",
        "retrieved_at"
    ]

    final_places = food_places[final_columns].copy()

    if final_places.empty:
        raise ValueError(
            "No valid recommendation places found."
        )

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    final_places.to_csv(
        output_path,
        index=False
    )

    print("=" * 60)
    print("TRIPSENSE AI - PLACE DATA PREPARATION")
    print("=" * 60)

    print("Original OSM records:", original_count)
    print("Candidate records:", candidate_count)
    print("Final records:", len(final_places))
    print("Removed records:", candidate_count - len(final_places))

    print("\nRecords per destination:")

    print(
        final_places["destination"].value_counts()
    )

    print("\nRecords per category:")

    print(
        final_places["category"].value_counts()
    )

    print("\nOutput:", output_path)

    return final_places


if __name__ == "__main__":

    prepare_food_places()
