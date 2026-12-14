
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

INPUT_PATH = (
    BASE_DIR / "data/processed/places_cleaned.csv"
)

OUTPUT_PATH = (
    BASE_DIR / "data/processed/transport_places.csv"
)


RENTAL_CATEGORIES = [
    "motorcycle_rental",
    "bicycle_rental",
    "car_rental"
]

TRANSPORT_CATEGORIES = [
    "bus_stop",
    "bus_station",
    "station",
    "taxi"
]

VALID_CATEGORIES = (
    RENTAL_CATEGORIES + TRANSPORT_CATEGORIES
)


CATEGORY_LABELS = {
    "motorcycle_rental": "Motorcycle / Scooter Rental",
    "bicycle_rental": "Bicycle Rental",
    "car_rental": "Car Rental",
    "bus_stop": "Bus Stop",
    "bus_station": "Bus Station",
    "station": "Railway Station",
    "taxi": "Taxi Stand"
}


FINAL_COLUMNS = [
    "place_id",
    "destination",
    "name",
    "display_name",
    "name_is_generated",
    "category",
    "category_label",
    "category_group",
    "latitude",
    "longitude",
    "website",
    "opening_hours",
    "has_name",
    "has_website",
    "has_opening_hours",
    "metadata_score",
    "source",
    "retrieved_at"
]


def has_known_value(series):
    """Identify nonempty, meaningful metadata values."""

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


def prepare_transport_data(
    input_path=INPUT_PATH,
    output_path=OUTPUT_PATH
):
    """Prepare rental and transport recommendation data."""

    input_path = Path(input_path)
    output_path = Path(output_path)

    df = pd.read_csv(input_path)

    required_columns = {
        "place_id",
        "destination",
        "name",
        "category",
        "category_group",
        "latitude",
        "longitude",
        "website",
        "opening_hours",
        "source",
        "retrieved_at"
    }

    missing_columns = (
        required_columns - set(df.columns)
    )

    if missing_columns:
        raise ValueError(
            f"Missing dataset columns: "
            f"{sorted(missing_columns)}"
        )

    # Filter supported transport records

    transport = df[
        df["category_group"].isin([
            "rental",
            "transport"
        ])
        & df["category"].isin(VALID_CATEGORIES)
    ].copy()

    initial_count = len(transport)

    # Validate identifiers and destinations

    transport = transport[
        has_known_value(transport["place_id"])
        & has_known_value(transport["destination"])
    ].copy()

    transport["place_id"] = (
        transport["place_id"]
        .astype("string")
        .str.strip()
    )

    transport["destination"] = (
        transport["destination"]
        .astype("string")
        .str.strip()
    )

    # Validate geographic coordinates

    transport["latitude"] = pd.to_numeric(
        transport["latitude"],
        errors="coerce"
    )

    transport["longitude"] = pd.to_numeric(
        transport["longitude"],
        errors="coerce"
    )

    transport = transport[
        transport["latitude"].between(-90, 90)
        & transport["longitude"].between(-180, 180)
    ].copy()

    # Remove duplicate records

    transport = transport.drop_duplicates(
        subset=["destination", "place_id"]
    ).copy()

    # Calculate name availability

    transport["has_name"] = has_known_value(
        transport["name"]
    )

    # Remove unnamed rental providers

    unnamed_rentals = (
        transport["category"].isin(RENTAL_CATEGORIES)
        & ~transport["has_name"]
    )

    transport = transport[
        ~unnamed_rentals
    ].copy()

    # Generate category labels

    transport["category_label"] = (
        transport["category"].map(CATEGORY_LABELS)
    )

    # Ensure consistent category groups

    transport["category_group"] = "transport"

    transport.loc[
        transport["category"].isin(RENTAL_CATEGORIES),
        "category_group"
    ] = "rental"

    # Generate display names

    transport["display_name"] = (
        transport["name"]
        .astype("string")
        .str.strip()
    )

    unnamed_mask = ~transport["has_name"]

    transport.loc[
        unnamed_mask,
        "display_name"
    ] = (
        "Unnamed "
        + transport.loc[
            unnamed_mask,
            "category_label"
        ]
    )

    transport["name_is_generated"] = (
        ~transport["has_name"]
    )

    # Calculate metadata availability

    transport["has_website"] = has_known_value(
        transport["website"]
    )

    transport["has_opening_hours"] = (
        has_known_value(
            transport["opening_hours"]
        )
    )

    metadata_columns = [
        "has_name",
        "has_website",
        "has_opening_hours"
    ]

    transport["metadata_score"] = (
        transport[metadata_columns]
        .astype(int)
        .mean(axis=1)
    )

    # Select final columns

    transport = (
        transport[FINAL_COLUMNS]
        .reset_index(drop=True)
    )

    if transport.empty:
        raise ValueError(
            "No valid transport records remain."
        )

    # Export processed dataset

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    transport.to_csv(
        output_path,
        index=False
    )

    # Print preprocessing summary

    print("=" * 55)
    print("TRIPSENSE AI — TRANSPORT DATA PREPARATION")
    print("=" * 55)

    print("Original dataset records:", len(df))
    print("Transport candidates:", initial_count)
    print("Final transport records:", len(transport))

    print(
        "Removed transport records:",
        initial_count - len(transport)
    )

    print("\nCategory distribution:")

    print(
        transport["category"]
        .value_counts()
        .to_string()
    )

    print("\nDestination coverage:")

    print(
        pd.crosstab(
            transport["destination"],
            transport["category"]
        ).reindex(
            columns=VALID_CATEGORIES,
            fill_value=0
        ).to_string()
    )

    print(
        "\nGenerated display names:",
        transport["name_is_generated"].sum()
    )

    print("\nDataset saved to:", output_path)

    return transport


if __name__ == "__main__":
    prepare_transport_data()
