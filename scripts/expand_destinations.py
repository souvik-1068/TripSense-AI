
from io import StringIO
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

INPUT_PATH = RAW_DIR / "destinations.csv"
OUTPUT_PATH = RAW_DIR / "destinations_v2.csv"

COLUMNS = [
    "destination_id",
    "destination",
    "state",
    "category",
    "interests",
    "daily_budget",
    "ideal_days",
    "best_season",
]

# Manually curated destination metadata.
# Budgets are illustrative estimates, not observed prices.

NEW_DESTINATIONS = """Delhi|Delhi|City|history food shopping architecture|2500|4|October-March
Agra|Uttar Pradesh|Heritage|history architecture culture photography|1800|2|October-March
Amritsar|Punjab|Spiritual|spiritual history food culture|1800|3|October-March
Gangtok|Sikkim|Mountain|mountain nature culture photography|2500|4|March-May
Pondicherry|Puducherry|Beach|beach architecture cafes relaxation|2500|3|October-March
Shimla|Himachal Pradesh|Mountain|mountain nature snow relaxation|2500|3|March-June
Dharamshala|Himachal Pradesh|Mountain|mountain spiritual culture trekking|2000|3|March-June
Dalhousie|Himachal Pradesh|Mountain|mountain nature relaxation photography|2200|3|March-June
Spiti Valley|Himachal Pradesh|Adventure|mountain adventure trekking monasteries|3000|6|June-September
Kinnaur|Himachal Pradesh|Mountain|mountain nature trekking photography|2500|4|May-October
Bir Billing|Himachal Pradesh|Adventure|paragliding adventure mountain nature|2200|3|October-November
Kullu|Himachal Pradesh|Mountain|mountain adventure rafting nature|2200|3|March-June
Mussoorie|Uttarakhand|Mountain|mountain nature waterfalls relaxation|2200|3|March-June
Nainital|Uttarakhand|Mountain|mountain lakes nature family|2200|3|March-June
Haridwar|Uttarakhand|Spiritual|spiritual temples culture history|1500|2|October-March
Auli|Uttarakhand|Adventure|snow skiing mountain adventure|3500|4|January-March
Chopta|Uttarakhand|Adventure|trekking mountain nature camping|2000|3|April-June
Jim Corbett|Uttarakhand|Nature|wildlife safari forest photography|3500|3|November-June
Almora|Uttarakhand|Mountain|mountain nature culture spiritual|1800|3|March-June
Ranikhet|Uttarakhand|Mountain|mountain nature relaxation forest|1800|3|March-June
Leh|Ladakh|Adventure|mountain adventure monasteries photography|3500|5|June-September
Nubra Valley|Ladakh|Nature|mountain desert nature photography|3500|3|June-September
Srinagar|Jammu and Kashmir|Nature|lakes gardens mountain romantic|3000|4|April-October
Gulmarg|Jammu and Kashmir|Adventure|snow skiing mountain adventure|4000|3|December-March
Pahalgam|Jammu and Kashmir|Mountain|mountain nature trekking rivers|3000|3|April-September
Jaisalmer|Rajasthan|Heritage|desert history architecture camping|2500|3|October-March
Jodhpur|Rajasthan|Heritage|history forts architecture culture|2200|3|October-March
Pushkar|Rajasthan|Spiritual|spiritual lakes culture desert|1800|2|October-March
Mount Abu|Rajasthan|Mountain|mountain lakes nature relaxation|2500|3|October-March
Bikaner|Rajasthan|Heritage|history desert forts food|1800|2|October-March
Chittorgarh|Rajasthan|Heritage|history forts architecture culture|1800|2|October-March
Ranthambore|Rajasthan|Nature|wildlife safari forest photography|4000|3|October-March
Ajmer|Rajasthan|Spiritual|spiritual history culture architecture|1500|2|October-March
Ahmedabad|Gujarat|City|history food architecture shopping|2200|3|November-February
Vadodara|Gujarat|Heritage|history palaces culture architecture|2000|2|November-February
Dwarka|Gujarat|Spiritual|spiritual temples beach culture|1800|2|October-March
Somnath|Gujarat|Spiritual|spiritual temples beach history|1800|2|October-March
Kutch|Gujarat|Nature|desert culture handicrafts photography|3000|4|November-February
Gir|Gujarat|Nature|wildlife safari forest nature|3500|3|December-March
Saputara|Gujarat|Mountain|mountain lakes nature family|1800|2|October-February
Pune|Maharashtra|City|food nightlife history culture|2500|3|October-March
Lonavala|Maharashtra|Mountain|mountain waterfalls trekking nature|2500|2|June-September
Mahabaleshwar|Maharashtra|Mountain|mountain nature lakes relaxation|2500|3|October-June
Nashik|Maharashtra|City|spiritual vineyards food culture|2200|3|October-March
Alibaug|Maharashtra|Beach|beach forts seafood relaxation|2500|2|October-March
Chhatrapati Sambhajinagar|Maharashtra|Heritage|history caves architecture culture|2000|3|October-March
Tarkarli|Maharashtra|Beach|beach scuba diving seafood adventure|2500|3|October-March
Bengaluru|Karnataka|City|nightlife cafes shopping gardens|3000|3|October-March
Mysuru|Karnataka|Heritage|history palaces culture architecture|2200|3|October-March
Chikmagalur|Karnataka|Nature|coffee mountain trekking nature|2500|3|September-March
Udupi|Karnataka|Spiritual|spiritual beach food culture|1800|3|October-March
Murudeshwar|Karnataka|Beach|beach spiritual diving photography|2200|2|October-March
Badami|Karnataka|Heritage|history caves architecture culture|1800|2|October-March
Dandeli|Karnataka|Adventure|rafting wildlife forest adventure|2500|3|October-March
Kochi|Kerala|City|history seafood culture architecture|2500|3|October-March
Varkala|Kerala|Beach|beach yoga cafes relaxation|2500|3|October-March
Kovalam|Kerala|Beach|beach seafood relaxation family|2800|3|October-March
Wayanad|Kerala|Nature|forest waterfalls trekking wildlife|2500|4|October-March
Thekkady|Kerala|Nature|wildlife forest spices nature|2500|3|October-March
Kumarakom|Kerala|Nature|backwaters birds romantic relaxation|3000|3|November-February
Chennai|Tamil Nadu|City|beach food culture temples|2500|3|November-February
Madurai|Tamil Nadu|Spiritual|spiritual temples history food|1800|2|October-March
Rameswaram|Tamil Nadu|Spiritual|spiritual temples beach culture|1800|2|October-March
Kanyakumari|Tamil Nadu|Beach|beach spiritual sunrise photography|1800|2|October-March
Kodaikanal|Tamil Nadu|Mountain|mountain lakes nature romantic|2500|3|April-June
Mahabalipuram|Tamil Nadu|Heritage|history beach architecture culture|2200|2|November-February
Thanjavur|Tamil Nadu|Heritage|history temples architecture culture|1800|2|October-March
Hyderabad|Telangana|City|food history architecture shopping|2500|3|October-March
Warangal|Telangana|Heritage|history forts temples architecture|1800|2|October-March
Visakhapatnam|Andhra Pradesh|Beach|beach seafood mountain nature|2200|3|October-March
Araku Valley|Andhra Pradesh|Nature|mountain coffee waterfalls nature|2200|3|October-March
Tirupati|Andhra Pradesh|Spiritual|spiritual temples culture mountain|1800|2|October-March
Sundarbans|West Bengal|Nature|wildlife mangroves boating photography|3000|3|November-February
Kalimpong|West Bengal|Mountain|mountain nature monasteries relaxation|2000|3|March-May
Santiniketan|West Bengal|Heritage|culture art history handicrafts|1800|2|November-February
Cherrapunji|Meghalaya|Nature|waterfalls caves trekking nature|2500|3|October-April
Dawki|Meghalaya|Nature|rivers boating camping photography|2200|2|November-April
Kaziranga|Assam|Nature|wildlife safari grasslands photography|3500|3|November-April
Guwahati|Assam|City|spiritual rivers food culture|2200|3|October-March
Tawang|Arunachal Pradesh|Mountain|mountain monasteries snow culture|3000|5|April-October"""


def load_existing_destinations():
    df = pd.read_csv(INPUT_PATH)

    if list(df.columns) != COLUMNS:
        raise ValueError(
            "Existing destination schema has changed."
        )

    return df


def create_new_destinations(start_id):
    df = pd.read_csv(
        StringIO(NEW_DESTINATIONS),
        sep="|",
        header=None,
        names=COLUMNS[1:],
    )

    df.insert(
        0,
        "destination_id",
        range(start_id, start_id + len(df)),
    )

    return df


def validate_catalog(df):
    if list(df.columns) != COLUMNS:
        raise ValueError("Invalid catalog schema.")

    if len(df) < 100:
        raise ValueError("Expected at least 100 destinations.")

    if df.isna().any().any():
        raise ValueError("Catalog contains missing values.")

    if df["destination_id"].duplicated().any():
        raise ValueError("Duplicate destination IDs.")

    names = (
        df["destination"]
        .astype(str)
        .str.strip()
        .str.casefold()
    )

    if names.duplicated().any():
        raise ValueError("Duplicate destination names.")

    for column in [
        "destination",
        "state",
        "category",
        "interests",
        "best_season",
    ]:
        if df[column].astype(str).str.strip().eq("").any():
            raise ValueError(
                f"Empty values in {column}."
            )

    budgets = pd.to_numeric(
        df["daily_budget"], errors="raise"
    )

    if not budgets.between(1, 100000).all():
        raise ValueError("Invalid daily budget.")

    days = pd.to_numeric(
        df["ideal_days"], errors="raise"
    )

    if not days.between(1, 14).all():
        raise ValueError("Invalid trip duration.")

    if not days.mod(1).eq(0).all():
        raise ValueError("Trip duration must be an integer.")

    valid_categories = {
        "Beach",
        "Mountain",
        "Heritage",
        "Spiritual",
        "Nature",
        "Adventure",
        "City",
    }

    if not df["category"].isin(valid_categories).all():
        raise ValueError("Unsupported destination category.")


def main():
    existing = load_existing_destinations()

    start_id = int(
        existing["destination_id"].max()
    ) + 1

    new = create_new_destinations(start_id)

    combined = pd.concat(
        [existing, new],
        ignore_index=True,
    )

    validate_catalog(combined)

    combined.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8",
    )

    print("\nDestination expansion completed.")
    print(f"Original destinations: {len(existing)}")
    print(f"New destinations: {len(new)}")
    print(f"Total destinations: {len(combined)}")
    print(f"Unique regions: {combined['state'].nunique()}")

    print("\nCategory distribution:")
    print(combined["category"].value_counts())

    print("\nBudget statistics (illustrative):")
    print(combined["daily_budget"].describe())

    print(f"\nDataset saved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
