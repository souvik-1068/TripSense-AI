
import argparse
import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from validate_collection_areas import load_collection_areas


# ==================================================
# 1. CONFIGURATION
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = BASE_DIR / "data" / "raw"
CACHE_DIR = RAW_DIR / "osm_v2"

OUTPUT_PATH = RAW_DIR / "places_raw_v2.csv"
PARTIAL_PATH = RAW_DIR / "places_raw_v2_partial.csv"
REPORT_PATH = RAW_DIR / "collection_report_v2.json"

OVERPASS_URL = (
    "https://overpass-api.de/api/interpreter"
)

QUERY_VERSION = "2.0"

MAX_ATTEMPTS = 3
REQUEST_TIMEOUT = 150
REQUEST_DELAY = 30
BASE_RETRY_DELAY = 60

HEADERS = {
    "User-Agent": (
        "TripSense-AI/2.0 StudentProject "
        "(https://github.com/souvik-1068/TripSense-AI)"
    )
}

COLUMNS = [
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

CATEGORY_RULES = {
    "amenity": {
        "restaurant",
        "cafe",
        "fast_food",
        "bar",
        "pub",
        "nightclub",
        "bicycle_rental",
        "motorcycle_rental",
        "car_rental",
        "bus_station",
        "taxi",
    },
    "tourism": {
        "attraction",
        "museum",
        "viewpoint",
        "hotel",
        "hostel",
        "guest_house",
    },
    "historic": {
        "monument",
        "memorial",
        "fort",
        "castle",
        "ruins",
        "archaeological_site",
    },
    "leisure": {"park"},
    "highway": {"bus_stop"},
    "railway": {"station"},
}

logger = logging.getLogger("osm_collector_v2")


# ==================================================
# 2. UTILITY FUNCTIONS
# ==================================================

def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json_atomic(path, payload):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    temporary_path.write_text(
        json.dumps(
            payload,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    temporary_path.replace(path)


def write_csv_atomic(path, dataframe):
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    dataframe.to_csv(
        temporary_path,
        index=False,
        encoding="utf-8",
    )

    temporary_path.replace(path)


# ==================================================
# 3. OVERPASS QUERY GENERATION
# ==================================================

def build_query(latitude, longitude, radius_m):
    latitude = float(latitude)
    longitude = float(longitude)
    radius_m = int(radius_m)

    selectors = []

    for tag, categories in CATEGORY_RULES.items():
        pattern = "|".join(sorted(categories))

        selector = (
            f'nwr["{tag}"~"^({pattern})$"]'
            f"(around:{radius_m},"
            f"{latitude},{longitude});"
        )

        selectors.append(selector)

    body = "\n".join(selectors)

    return (
        "[out:json][timeout:120];\n"
        "(\n"
        f"{body}\n"
        ");\n"
        "out center;"
    )


# ==================================================
# 4. CACHE MANAGEMENT
# ==================================================

def query_fingerprint(query):
    content = f"{QUERY_VERSION}\n{query}"

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()[:20]


def get_cache_path(destination, query):
    slug = "".join(
        char if char.isalnum() else "_"
        for char in destination.lower()
    )

    fingerprint = query_fingerprint(query)

    return CACHE_DIR / (
        f"{slug}_{fingerprint}.json"
    )


def validate_response(data):
    if not isinstance(data, dict):
        raise ValueError("Invalid Overpass response.")

    if data.get("remark"):
        raise RuntimeError(
            str(data["remark"])
        )

    if not isinstance(data.get("elements"), list):
        raise ValueError(
            "Response has no valid elements list."
        )


def load_cache(cache_path, query):
    if not cache_path.exists():
        return None

    try:
        payload = json.loads(
            cache_path.read_text(
                encoding="utf-8"
            )
        )

        if payload["query"] != query:
            raise ValueError("Cache query mismatch.")

        if payload["query_version"] != QUERY_VERSION:
            raise ValueError("Cache version mismatch.")

        if not payload.get("retrieved_at"):
            raise ValueError("Missing retrieval date.")

        validate_response(payload["data"])

        return payload

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
    ) as error:
        logger.warning(
            "Invalid cache %s: %s",
            cache_path.name,
            error,
        )

        return None


# ==================================================
# 5. NETWORK REQUEST AND RETRY HANDLING
# ==================================================

class OverpassClient:

    def __init__(self, session):
        self.session = session
        self.last_request_finished = None

    def throttle(self):
        if self.last_request_finished is None:
            return

        elapsed = (
            time.monotonic()
            - self.last_request_finished
        )

        remaining = REQUEST_DELAY - elapsed

        if remaining > 0:
            time.sleep(remaining)

    def request(self, query):
        last_error = None

        for attempt in range(
            1,
            MAX_ATTEMPTS + 1,
        ):
            self.throttle()

            retry_after = 0

            try:
                logger.info(
                    "Overpass request %s/%s",
                    attempt,
                    MAX_ATTEMPTS,
                )

                try:
                    response = self.session.post(
                        OVERPASS_URL,
                        data={"data": query},
                        headers=HEADERS,
                        timeout=REQUEST_TIMEOUT,
                    )
                finally:
                    self.last_request_finished = (
                        time.monotonic()
                    )

                # Retry only temporary HTTP failures.
                if response.status_code in {
                    429, 500, 502, 503, 504
                }:
                    retry_header = response.headers.get(
                        "Retry-After", ""
                    )

                    if retry_header.isdigit():
                        retry_after = int(retry_header)

                    raise RuntimeError(
                        f"Temporary HTTP error: "
                        f"{response.status_code}"
                    )

                response.raise_for_status()

                data = response.json()

                validate_response(data)

                return data

            except requests.HTTPError as error:
                # Permanent HTTP errors should not
                # be repeatedly requested.
                raise RuntimeError(
                    f"Non-retryable HTTP error: {error}"
                ) from error

            except (
                requests.RequestException,
                ValueError,
                RuntimeError,
            ) as error:
                last_error = error

                logger.warning(
                    "Request failed: %s",
                    error,
                )

                if attempt == MAX_ATTEMPTS:
                    break

                delay = max(
                    BASE_RETRY_DELAY * (2 ** (attempt - 1)),
                    retry_after,
                )

                logger.info(
                    "Retrying after %s seconds.",
                    delay,
                )

                time.sleep(delay)

        raise RuntimeError(
            f"Overpass request failed: {last_error}"
        )


# ==================================================
# 6. FETCH AND CHECKPOINT
# ==================================================

def fetch_places(
    client,
    destination,
    latitude,
    longitude,
    radius_m,
    cache_only=False,
):
    query = build_query(
        latitude,
        longitude,
        radius_m,
    )

    cache_path = get_cache_path(
        destination,
        query,
    )

    cached = load_cache(
        cache_path,
        query,
    )

    if cached is not None:
        logger.info(
            "Using checkpoint for %s",
            destination,
        )

        return cached, "cache"

    if cache_only:
        raise RuntimeError(
            f"No valid checkpoint for {destination}"
        )

    data = client.request(query)

    payload = {
        "destination": destination,
        "retrieved_at": utc_now(),
        "query_version": QUERY_VERSION,
        "query": query,
        "endpoint": OVERPASS_URL,
        "data": data,
    }

    write_json_atomic(
        cache_path,
        payload,
    )

    return payload, "download"


# ==================================================
# 7. CATEGORY EXTRACTION
# ==================================================

def extract_category(tags):
    for tag, supported in CATEGORY_RULES.items():
        value = tags.get(tag)

        if value in supported:
            return value

    return "unknown"


# ==================================================
# 8. OSM RECORD EXTRACTION
# ==================================================

def extract_places(destination, payload):
    records = []

    seen = set()

    skipped = {
        "invalid_identity": 0,
        "invalid_coordinates": 0,
        "unsupported_category": 0,
        "duplicate": 0,
    }

    for element in payload["data"]["elements"]:
        osm_type = element.get("type")
        osm_id = element.get("id")

        if (
            osm_type not in {"node", "way", "relation"}
            or not isinstance(osm_id, int)
            or osm_id <= 0
        ):
            skipped["invalid_identity"] += 1
            continue

        place_id = f"{osm_type}_{osm_id}"

        if place_id in seen:
            skipped["duplicate"] += 1
            continue

        tags = element.get("tags") or {}
        center = element.get("center") or {}

        latitude = element.get(
            "lat",
            center.get("lat"),
        )

        longitude = element.get(
            "lon",
            center.get("lon"),
        )

        try:
            latitude = float(latitude)
            longitude = float(longitude)

            if not (
                -90 <= latitude <= 90
                and -180 <= longitude <= 180
            ):
                raise ValueError(
                    "Coordinates outside valid range."
                )

        except (TypeError, ValueError):
            skipped["invalid_coordinates"] += 1
            continue

        category = extract_category(tags)

        if category == "unknown":
            skipped["unsupported_category"] += 1
            continue

        record = {
            "place_id": place_id,
            "destination": destination,
            "name": (
                tags.get("name:en")
                or tags.get("name")
            ),
            "category": category,
            "latitude": latitude,
            "longitude": longitude,
            "cuisine": tags.get("cuisine"),
            "opening_hours": tags.get("opening_hours"),
            "website": (
                tags.get("website")
                or tags.get("contact:website")
            ),
            "source": "OpenStreetMap",
            "retrieved_at": payload["retrieved_at"],
            "osm_type": osm_type,
            "osm_id": osm_id,
        }

        records.append(record)
        seen.add(place_id)

    return records, skipped


# ==================================================
# 9. COLLECTION PIPELINE
# ==================================================

def collect_areas(areas, cache_only=False):
    all_records = []

    report = {
        "query_version": QUERY_VERSION,
        "started_at": utc_now(),
        "requested_destinations": len(areas),
        "destinations": [],
    }

    consecutive_failures = 0

    with requests.Session() as session:
        client = OverpassClient(session)

        for area in areas.itertuples(index=False):
            destination = area.destination

            logger.info(
                "Collecting %s",
                destination,
            )

            started = time.monotonic()

            try:
                payload, origin = fetch_places(
                    client=client,
                    destination=destination,
                    latitude=area.latitude,
                    longitude=area.longitude,
                    radius_m=area.radius_m,
                    cache_only=cache_only,
                )

                records, skipped = extract_places(
                    destination,
                    payload,
                )

                all_records.extend(records)

                report["destinations"].append({
                    "destination": destination,
                    "status": "success",
                    "origin": origin,
                    "retrieved_at": payload["retrieved_at"],
                    "raw_elements": len(
                        payload["data"]["elements"]
                    ),
                    "accepted_records": len(records),
                    "skipped": skipped,
                    "elapsed_seconds": round(
                        time.monotonic() - started,
                        3,
                    ),
                })

                consecutive_failures = 0

                logger.info(
                    "%s: %s accepted records",
                    destination,
                    len(records),
                )

            except (
                requests.RequestException,
                RuntimeError,
                ValueError,
                OSError,
            ) as error:
                consecutive_failures += 1

                report["destinations"].append({
                    "destination": destination,
                    "status": "failed",
                    "error": str(error),
                })

                logger.error(
                    "%s failed: %s",
                    destination,
                    error,
                )

                # Stop network requests if the service
                # appears repeatedly unavailable.
                if (
                    consecutive_failures >= 2
                    and not cache_only
                ):
                    logger.warning(
                        "Repeated failures. "
                        "Stopping collection for now."
                    )
                    break

    df = pd.DataFrame(
        all_records,
        columns=COLUMNS,
    )

    df = df.drop_duplicates(
        subset=["destination", "place_id"]
    ).reset_index(drop=True)

    successful = sum(
        item["status"] == "success"
        for item in report["destinations"]
    )

    failed = sum(
        item["status"] == "failed"
        for item in report["destinations"]
    )

    report.update({
        "finished_at": utc_now(),
        "successful_destinations": successful,
        "failed_destinations": failed,
        "unattempted_destinations": (
            len(areas) - successful - failed
        ),
        "total_records": len(df),
        "unique_osm_objects": int(
            df["place_id"].nunique()
        ),
        "cross_area_duplicate_records": (
            len(df) - df["place_id"].nunique()
        ),
        "destinations_with_records": int(
            df["destination"].nunique()
        ),
        "complete": successful == len(areas),
    })

    return df, report


# ==================================================
# 10. COMMAND-LINE INTERFACE
# ==================================================

def parse_arguments():
    parser = argparse.ArgumentParser(
        description=(
            "TripSense AI v2.0 OSM collector"
        )
    )

    selection = parser.add_mutually_exclusive_group(
        required=True
    )

    selection.add_argument(
        "--destination",
        nargs="+",
        help="One or more destination names.",
    )

    selection.add_argument(
        "--all",
        action="store_true",
        help="Collect all configured destinations.",
    )

    parser.add_argument(
        "--cache-only",
        action="store_true",
        help="Use existing checkpoints without networking.",
    )

    return parser.parse_args()


# ==================================================
# 11. MAIN EXECUTION
# ==================================================

def main():
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | %(message)s"
        ),
    )

    args = parse_arguments()

    areas = load_collection_areas()

    if args.destination:
        requested = {
            name.casefold()
            for name in args.destination
        }

        available = {
            name.casefold()
            for name in areas["destination"]
        }

        unknown = requested - available

        if unknown:
            raise SystemExit(
                f"Unknown destinations: {sorted(unknown)}"
            )

        areas = areas[
            areas["destination"]
            .str.casefold()
            .isin(requested)
        ].copy()

    df, report = collect_areas(
        areas,
        cache_only=args.cache_only,
    )

    if args.all:
        report_path = REPORT_PATH

        if report["complete"] and not df.empty:
            output_path = OUTPUT_PATH
        else:
            output_path = PARTIAL_PATH
    else:
        report_path = (
            RAW_DIR / "collection_pilot_report.json"
        )

        output_path = (
            RAW_DIR / "places_pilot_v2.csv"
        )

    write_csv_atomic(
        output_path,
        df,
    )

    write_json_atomic(
        report_path,
        report,
    )

    print("\n" + "=" * 50)
    print("COLLECTION SUMMARY")
    print("=" * 50)

    print(
        "Requested destinations:",
        report["requested_destinations"],
    )

    print(
        "Successful destinations:",
        report["successful_destinations"],
    )

    print(
        "Failed destinations:",
        report["failed_destinations"],
    )

    print(
        "Unattempted destinations:",
        report["unattempted_destinations"],
    )

    print(
        "Total records:",
        report["total_records"],
    )

    print(
        "Unique OSM objects:",
        report["unique_osm_objects"],
    )

    print(
        "Destinations with records:",
        report["destinations_with_records"],
    )

    print(
        "Collection complete:",
        report["complete"],
    )

    print(f"\nDataset: {output_path}")
    print(f"Report: {report_path}")

    if not report["complete"] or df.empty:
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
