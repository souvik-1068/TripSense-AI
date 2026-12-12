
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests


# Project directories
BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
CACHE_DIR = RAW_DIR / "osm"

CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Overpass API endpoint
OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter"
]

# Pilot destinations
# Format: latitude, longitude, radius in metres
DESTINATIONS = {
    "Puri": (19.8135, 85.8312, 5000),
    "Goa": (15.5439, 73.7553, 10000),
    "Jaipur": (26.9124, 75.7873, 10000),
    "Manali": (32.2396, 77.1887, 5000),
    "Darjeeling": (27.0410, 88.2663, 5000)
}



def request_overpass(query):

    last_error = None

    for url in OVERPASS_URLS:

        for attempt in range(1, 3):

            try:
                print(f"Connecting to {url}")
                print(f"Attempt {attempt}/2")

                response = requests.post(
                    url,
                    data={"data": query},
                    headers={
                        "User-Agent": "TripSense-AI/0.1 StudentProject"
                    },
                    timeout=120
                )

                response.raise_for_status()

                data = response.json()

                if data.get("remark"):
                    raise RuntimeError(data["remark"])

                if "elements" not in data:
                    raise RuntimeError("Invalid API response")

                print("API request successful!")
                return data

            except (
                requests.RequestException,
                ValueError,
                RuntimeError
            ) as error:

                last_error = error

                print(f"Request failed: {error}")
                print("Waiting before retrying...")

                time.sleep(30 * attempt)

        print("Switching to backup server...")

    raise RuntimeError(
        f"All Overpass requests failed: {last_error}"
    )


def fetch_places(city, latitude, longitude, radius):

    cache_file = CACHE_DIR / f"{city.lower()}.json"

    # Reuse previously downloaded data
    if cache_file.exists():
        print(f"Using cached data for {city}")

        with cache_file.open(encoding="utf-8") as file:
            return json.load(file)

    query = f"""
    [out:json][timeout:90];
    (
        nwr["tourism"~"^(attraction|museum|viewpoint|hotel|hostel|guest_house)$"]
        (around:{radius},{latitude},{longitude});

        nwr["amenity"~"^(restaurant|cafe|fast_food|bar|pub|nightclub|bicycle_rental|motorcycle_rental|car_rental|bus_station|taxi)$"]
        (around:{radius},{latitude},{longitude});

        nwr["historic"]
        (around:{radius},{latitude},{longitude});

        nwr["leisure"="park"]
        (around:{radius},{latitude},{longitude});

        nwr["highway"="bus_stop"]
        (around:{radius},{latitude},{longitude});

        nwr["railway"="station"]
        (around:{radius},{latitude},{longitude});
    );
    out center;
    """

    print(f"Downloading data for {city}...")

    data = request_overpass(query)

    payload = {
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "data": data
    }

    with cache_file.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)

    return payload


def extract_places(city, payload):

    records = []

    for element in payload["data"]["elements"]:

        tags = element.get("tags", {})
        center = element.get("center", {})

        latitude = element.get("lat", center.get("lat"))
        longitude = element.get("lon", center.get("lon"))

        category = (
            tags.get("amenity")
            or tags.get("tourism")
            or tags.get("historic")
            or tags.get("leisure")
            or tags.get("railway")
            or tags.get("highway")
            or "unknown"
        )

        record = {
            "place_id": f"{element['type']}_{element['id']}",
            "destination": city,
            "name": tags.get("name", tags.get("name:en")),
            "category": category,
            "latitude": latitude,
            "longitude": longitude,
            "cuisine": tags.get("cuisine"),
            "opening_hours": tags.get("opening_hours"),
            "website": tags.get("website"),
            "source": "OpenStreetMap",
            "retrieved_at": payload["retrieved_at"]
        }

        records.append(record)

    return records


def main():

    all_places = []

    for city, coordinates in DESTINATIONS.items():

        try:
            payload = fetch_places(city, *coordinates)
            places = extract_places(city, payload)

            all_places.extend(places)

            print(f"{city}: {len(places)} records collected")

            time.sleep(5)

        except (requests.RequestException, ValueError, RuntimeError) as error:
            print(f"Failed to collect {city}: {error}")
            print("Stopping. Retry later; successful downloads are cached.")
            return

    if not all_places:
        print("No records collected.")
        return

    df = pd.DataFrame(all_places)

    output_path = RAW_DIR / "places_raw.csv"

    df.to_csv(output_path, index=False, encoding="utf-8")

    print("\nData collection completed!")
    print(f"Total records: {len(df)}")
    print(f"Dataset saved to: {output_path}")


if __name__ == "__main__":
    main()
