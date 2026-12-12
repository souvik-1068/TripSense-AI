
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_PATH = BASE_DIR / "data" / "raw" / "places_raw.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def clean_data(df):

    df = df.copy()

    print(f"Original records: {len(df)}")

    # Standardize text columns
    text_columns = [
        "name",
        "destination",
        "category",
        "cuisine"
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Treat empty names as missing
    df["name"] = df["name"].replace("", pd.NA)

    # Remove places without essential information
    df = df.dropna(
        subset=["place_id", "destination", "latitude", "longitude"]
    )

    # Convert coordinates to numeric values
    df["latitude"] = pd.to_numeric(
        df["latitude"], errors="coerce"
    )

    df["longitude"] = pd.to_numeric(
        df["longitude"], errors="coerce"
    )

    # Remove invalid geographical coordinates
    df = df[
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    ].copy()

    # Standardize categories
    df["category"] = (
        df["category"]
        .str.lower()
        .fillna("unknown")
        .replace("", "unknown")
    )

    # Keep missing cuisine information explicit
    df["cuisine"] = (
        df["cuisine"]
        .str.lower()
        .fillna("unknown")
        .replace("", "unknown")
    )

    # Remove repeated OSM objects within each destination
    df = df.drop_duplicates(
        subset=["destination", "place_id"]
    )

    # Identify named places for recommendations
    df["has_name"] = df["name"].notna()

    df = df.reset_index(drop=True)

    print(f"Cleaned records: {len(df)}")
    print(f"Named places: {df['has_name'].sum()}")

    return df


def group_category(category):

    groups = {
        "food": [
            "restaurant", "cafe", "fast_food"
        ],
        "nightlife": [
            "bar", "pub", "nightclub"
        ],
        "accommodation": [
            "hotel", "hostel", "guest_house"
        ],
        "attraction": [
            "attraction", "museum", "viewpoint",
            "monument", "memorial", "fort",
            "castle", "ruins", "park",
            "archaeological_site"
        ],
        "rental": [
            "bicycle_rental",
            "motorcycle_rental",
            "car_rental"
        ],
        "transport": [
            "bus_station", "bus_stop",
            "station", "taxi"
        ]
    }

    for group, categories in groups.items():
        if category in categories:
            return group

    return "other"


def main():

    df = pd.read_csv(RAW_PATH)

    cleaned_df = clean_data(df)

    cleaned_df["category_group"] = (
        cleaned_df["category"].apply(group_category)
    )

    output_path = PROCESSED_DIR / "places_cleaned.csv"

    cleaned_df.to_csv(output_path, index=False)

    print("\nCategory distribution:")
    print(cleaned_df["category_group"].value_counts())

    print(f"\nCleaned dataset saved to: {output_path}")


if __name__ == "__main__":
    main()
