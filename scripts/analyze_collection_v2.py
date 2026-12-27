
import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"

DATA_PATH = RAW_DIR / "places_raw_v2.csv"
REPORT_PATH = RAW_DIR / "collection_report_v2.json"

TARGET_RECORDS = 50000
TARGET_DESTINATIONS = 25


def main():
    report = json.loads(
        REPORT_PATH.read_text(encoding="utf-8")
    )

    if not report["complete"]:
        raise RuntimeError(
            "Collection is incomplete."
        )

    df = pd.read_csv(DATA_PATH)

    total_records = len(df)

    unique_objects = df["place_id"].nunique()

    mapped_destinations = df["destination"].nunique()

    if total_records != report["total_records"]:
        raise ValueError(
            "Dataset and report counts do not match."
        )

    print("\n" + "=" * 55)
    print("TRIPSENSE AI V2 - DATA COLLECTION ANALYSIS")
    print("=" * 55)

    print("\n1. Dataset overview")

    print(f"Rows: {total_records:,}")
    print(f"Columns: {len(df.columns)}")
    print(f"Unique OSM objects: {unique_objects:,}")
    print(f"Mapped destinations: {mapped_destinations}")

    print(
        f"Dataset size: "
        f"{DATA_PATH.stat().st_size / 1024**2:.2f} MiB"
    )

    print("\n2. Collection target progress")

    print(
        f"Record target: "
        f"{total_records:,}/{TARGET_RECORDS:,}"
    )

    print(
        f"Record progress: "
        f"{total_records / TARGET_RECORDS * 100:.2f}%"
    )

    print(
        f"Unique object progress: "
        f"{unique_objects / TARGET_RECORDS * 100:.2f}%"
    )

    print(
        f"Destination target: "
        f"{mapped_destinations}/{TARGET_DESTINATIONS}"
    )

    print("\n3. Records per destination")

    destination_counts = (
        df["destination"].value_counts()
    )

    print(destination_counts.to_string())

    print("\n4. Category distribution")

    print(
        df["category"].value_counts().to_string()
    )

    print("\n5. OSM object types")

    print(
        df["osm_type"].value_counts().to_string()
    )

    print("\n6. Missing value analysis")

    missing = pd.DataFrame({
        "missing_count": df.isna().sum(),
        "missing_percent": (
            df.isna().mean() * 100
        ).round(2),
    })

    print(missing.to_string())

    print("\n7. Duplicate analysis")

    duplicates = df.duplicated(
        subset=["destination", "place_id"]
    ).sum()

    print(
        f"Duplicate destination-object pairs: "
        f"{duplicates}"
    )

    print(
        f"Cross-area repeated records: "
        f"{total_records - unique_objects}"
    )

    print("\n8. Coordinate validation")

    valid_coordinates = (
        df["latitude"].between(-90, 90)
        & df["longitude"].between(-180, 180)
    )

    print(
        f"Valid coordinates: "
        f"{valid_coordinates.sum():,}"
    )

    print(
        f"Invalid coordinates: "
        f"{(~valid_coordinates).sum():,}"
    )

    print("\n9. Metadata coverage")

    for column in [
        "name",
        "cuisine",
        "opening_hours",
        "website",
    ]:
        coverage = (
            df[column].notna().mean() * 100
        )

        print(f"{column}: {coverage:.2f}%")

    print("\n10. Geographic concentration")

    top_five_share = (
        destination_counts.head(5).sum()
        / total_records
        * 100
    )

    print(
        f"Top 5 destinations account for "
        f"{top_five_share:.2f}% of records."
    )

    print("\n11. Collection checkpoint size")

    cache_files = list(
        (RAW_DIR / "osm_v2").glob("*.json")
    )

    cache_size = sum(
        file.stat().st_size
        for file in cache_files
    )

    print(f"Checkpoint files: {len(cache_files)}")

    print(
        f"Local checkpoint size: "
        f"{cache_size / 1024**2:.2f} MiB"
    )

    print("\nAnalysis completed.")


if __name__ == "__main__":
    main()
