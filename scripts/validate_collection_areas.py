
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

CONFIG_PATH = (
    BASE_DIR / "data" / "config" / "collection_areas.csv"
)

CATALOG_PATH = (
    BASE_DIR / "data" / "raw" / "destinations_v2.csv"
)


def load_collection_areas():
    areas = pd.read_csv(CONFIG_PATH)
    catalog = pd.read_csv(CATALOG_PATH)

    required_columns = {
        "destination",
        "latitude",
        "longitude",
        "radius_m",
    }

    if set(areas.columns) != required_columns:
        raise ValueError("Invalid configuration schema.")

    if areas.isna().any().any():
        raise ValueError("Missing configuration values.")

    areas["destination"] = (
        areas["destination"].astype(str).str.strip()
    )

    if areas["destination"].eq("").any():
        raise ValueError("Empty destination name.")

    if areas["destination"].duplicated().any():
        raise ValueError("Duplicate collection destinations.")

    for column in [
        "latitude",
        "longitude",
        "radius_m",
    ]:
        areas[column] = pd.to_numeric(
            areas[column], errors="raise"
        )

    if not areas["latitude"].between(-90, 90).all():
        raise ValueError("Invalid latitude.")

    if not areas["longitude"].between(-180, 180).all():
        raise ValueError("Invalid longitude.")

    if not areas["radius_m"].between(1000, 15000).all():
        raise ValueError("Unsupported collection radius.")

    if not areas["radius_m"].mod(1).eq(0).all():
        raise ValueError("Radius must be an integer.")

    areas["radius_m"] = areas["radius_m"].astype(int)

    unknown = (
        set(areas["destination"])
        - set(catalog["destination"])
    )

    if unknown:
        raise ValueError(
            f"Destinations missing from catalog: {unknown}"
        )

    return areas


def main():
    areas = load_collection_areas()

    print("Collection configuration is valid.")
    print(f"Collection areas: {len(areas)}")

    print(
        f"Minimum radius: "
        f"{areas['radius_m'].min() / 1000:.1f} km"
    )

    print(
        f"Maximum radius: "
        f"{areas['radius_m'].max() / 1000:.1f} km"
    )

    print("\nConfigured destinations:")
    print(areas.to_string(index=False))


if __name__ == "__main__":
    main()
