import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sqlalchemy import text


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
    search_places_within_radius,
    search_nearest_places,
)


RUNS = 5
LIMIT = 10
RADIUS_M = 5000

CSV_PATH = (
    PROJECT_ROOT
    / "data/processed/places_cleaned_v2.csv"
)

REPORT_PATH = (
    PROJECT_ROOT
    / "docs/v2/spatial-benchmark-results.json"
)

ORIGIN = """
ST_SetSRID(
    ST_MakePoint(:longitude, :latitude),
    4326
)::geography
"""

DISTANCE = f"""
ST_Distance(p.location, {ORIGIN}, true)
"""

COLUMNS = """
    p.place_id,
    p.osm_type,
    p.osm_id,
    p.name,
    p.category,
    p.latitude,
    p.longitude,
    p.cuisine,
    p.opening_hours,
    p.website,
    p.source,
    p.retrieved_at
"""

QUERY_PLANS = {

    "radius_search": f"""
        SELECT
            {COLUMNS},
            {DISTANCE} AS distance_m
        FROM tripsense.places p
        WHERE ST_DWithin(
            p.location,
            {ORIGIN},
            :radius_m,
            true
        )
        ORDER BY distance_m, p.place_id
        LIMIT :limit
    """,

    "exact_nearest": f"""
        SELECT
            {COLUMNS},
            {DISTANCE} AS distance_m
        FROM tripsense.places p
        ORDER BY distance_m, p.place_id
        LIMIT :limit
    """,

    "knn_nearest": f"""
        WITH candidates AS (
            SELECT
                {COLUMNS},
                {DISTANCE} AS distance_m
            FROM tripsense.places p
            ORDER BY p.location <-> {ORIGIN}
            LIMIT :limit
        )
        SELECT *
        FROM candidates
        ORDER BY distance_m, place_id
    """,
}


def summarize(values):

    return {
        "runs": len(values),
        "mean_ms": round(float(np.mean(values)), 3),
        "median_ms": round(float(np.median(values)), 3),
        "min_ms": round(float(np.min(values)), 3),
        "max_ms": round(float(np.max(values)), 3),
        "p95_ms": round(
            float(np.percentile(values, 95)),
            3,
        ),
    }


def measure(function):

    started = perf_counter()
    result = function()

    first_call = (
        perf_counter() - started
    ) * 1000

    measurements = []

    for _ in range(RUNS):

        started = perf_counter()

        result = function()

        measurements.append(
            (perf_counter() - started) * 1000
        )

    return {
        "first_call_ms": round(first_call, 3),
        **summarize(measurements),
    }, result


def walk_plan(node):

    yield node

    for child in node.get("Plans", []):

        yield from walk_plan(child)


def explain_query(conn, sql, parameters):

    plans = []

    for _ in range(RUNS):

        result = conn.execute(
            text(
                "EXPLAIN "
                "(ANALYZE, BUFFERS, FORMAT JSON) "
                + sql
            ),
            parameters,
        ).scalar_one()

        if isinstance(result, str):

            result = json.loads(result)

        plans.append(result[0])

    sample = plans[-1]

    nodes = list(
        walk_plan(sample["Plan"])
    )

    return {

        "planning": summarize([
            plan["Planning Time"]
            for plan in plans
        ]),

        "execution": summarize([
            plan["Execution Time"]
            for plan in plans
        ]),

        "node_types": sorted({
            node["Node Type"]
            for node in nodes
        }),

        "indexes": sorted({
            node["Index Name"]
            for node in nodes
            if "Index Name" in node
        }),

        "sample_plan": sample,
    }


def place_identities(places):

    return {
        (place.osm_type, int(place.osm_id))
        for place in places
    }


def calculate_overlap(reference, candidate):

    if not reference:
        return None

    return round(
        len(reference & candidate)
        / len(reference)
        * 100,
        2,
    )


def prepare_csv():

    df = pd.read_csv(CSV_PATH)

    return {

        "latitudes": np.radians(
            df["latitude"].to_numpy(dtype=float)
        ),

        "longitudes": np.radians(
            df["longitude"].to_numpy(dtype=float)
        ),

        "osm_types": df["osm_type"].to_numpy(),

        "osm_ids": df["osm_id"].to_numpy(),
    }


def csv_radius_search(data, latitude, longitude):

    lat = np.radians(latitude)
    lon = np.radians(longitude)

    delta_lat = data["latitudes"] - lat
    delta_lon = data["longitudes"] - lon

    a = (
        np.sin(delta_lat / 2) ** 2
        + np.cos(lat)
        * np.cos(data["latitudes"])
        * np.sin(delta_lon / 2) ** 2
    )

    distances = (
        2
        * 6371008.8
        * np.arcsin(
            np.sqrt(np.clip(a, 0, 1))
        )
    )

    eligible = np.flatnonzero(
        distances <= RADIUS_M
    )

    ordered = eligible[
        np.argsort(
            distances[eligible],
            kind="stable",
        )[:LIMIT]
    ]

    return {
        (
            str(data["osm_types"][index]),
            int(data["osm_ids"][index]),
        )
        for index in ordered
    }


def main():

    print("=" * 72)
    print("TRIPSENSE AI V2 - SPATIAL BENCHMARKS")
    print("=" * 72)

    started = perf_counter()

    csv_data = prepare_csv()

    csv_load_ms = (
        perf_counter() - started
    ) * 1000

    report = {
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "runs_per_benchmark": RUNS,

        "radius_m": RADIUS_M,

        "limit": LIMIT,

        "csv_load_ms": round(
            csv_load_ms,
            3,
        ),

        "query_benchmarks": {},

        "csv_comparisons": [],

        "knn_evaluation": [],
    }

    engine = get_engine()

    try:

        with engine.begin() as conn:

            prepare_connection(conn)

            areas = conn.execute(
                text("""
                    SELECT
                        d.destination_id,
                        d.destination,
                        a.latitude,
                        a.longitude
                    FROM tripsense.collection_areas a
                    JOIN tripsense.destinations d
                        ON d.destination_id =
                           a.destination_id
                    ORDER BY d.destination
                """)
            ).mappings().all()

            delhi = next(
                area
                for area in areas
                if area["destination"] == "Delhi"
            )

            latitude = float(delhi["latitude"])
            longitude = float(delhi["longitude"])

            parameters = {
                "latitude": latitude,
                "longitude": longitude,
                "radius_m": RADIUS_M,
                "limit": LIMIT,
            }

            functions = {

                "radius_search": lambda:
                    search_places_within_radius(
                        conn,
                        latitude,
                        longitude,
                        RADIUS_M,
                        limit=LIMIT,
                    ),

                "exact_nearest": lambda:
                    search_nearest_places(
                        conn,
                        latitude,
                        longitude,
                        limit=LIMIT,
                        exact=True,
                    ),

                "knn_nearest": lambda:
                    search_nearest_places(
                        conn,
                        latitude,
                        longitude,
                        limit=LIMIT,
                        exact=False,
                    ),
            }

            print("\n1. QUERY EXECUTION BENCHMARKS")

            for name, function in functions.items():

                timing, results = measure(function)

                plan = explain_query(
                    conn,
                    QUERY_PLANS[name],
                    parameters,
                )

                report["query_benchmarks"][name] = {
                    "client_latency": timing,
                    "server_plan": plan,
                    "result_count": len(results),
                }

                print(f"\n{name}")

                print(
                    "Client median:",
                    timing["median_ms"],
                    "ms",
                )

                print(
                    "Client P95:",
                    timing["p95_ms"],
                    "ms",
                )

                print(
                    "Server median:",
                    plan["execution"]["median_ms"],
                    "ms",
                )

                print(
                    "Server P95:",
                    plan["execution"]["p95_ms"],
                    "ms",
                )

                print("Indexes:", plan["indexes"])

            print("\n2. CSV VS POSTGIS")

            for area in areas:

                name = area["destination"]

                if name not in {
                    "Delhi",
                    "Mumbai",
                    "Goa",
                }:
                    continue

                lat = float(area["latitude"])
                lon = float(area["longitude"])

                csv_timing, csv_results = measure(
                    lambda: csv_radius_search(
                        csv_data,
                        lat,
                        lon,
                    )
                )

                db_timing, db_results = measure(
                    lambda: search_places_within_radius(
                        conn,
                        lat,
                        lon,
                        RADIUS_M,
                        limit=LIMIT,
                    )
                )

                overlap = calculate_overlap(
                    place_identities(db_results),
                    csv_results,
                )

                record = {

                    "destination": name,

                    "csv": csv_timing,

                    "postgis": db_timing,

                    "result_overlap_percent": overlap,
                }

                report["csv_comparisons"].append(
                    record
                )

                print(
                    f"{name:<15}"
                    f" CSV: {csv_timing['median_ms']} ms"
                    f" | PostGIS: "
                    f"{db_timing['median_ms']} ms"
                    f" | Overlap: {overlap}%"
                )

            print("\n3. KNN COVERAGE EVALUATION")

            for area in areas:

                lat = float(area["latitude"])
                lon = float(area["longitude"])

                filters = {
                    "destination_id": area[
                        "destination_id"
                    ],
                    "limit": LIMIT,
                }

                exact = search_nearest_places(
                    conn,
                    lat,
                    lon,
                    exact=True,
                    **filters,
                )

                knn = search_nearest_places(
                    conn,
                    lat,
                    lon,
                    exact=False,
                    **filters,
                )

                overlap = calculate_overlap(
                    place_identities(exact),
                    place_identities(knn),
                )

                record = {
                    "destination": area["destination"],
                    "exact_count": len(exact),
                    "knn_count": len(knn),
                    "overlap_percent": overlap,
                }

                report["knn_evaluation"].append(
                    record
                )

                print(
                    f"{area['destination']:<20}"
                    f" {overlap}% overlap"
                )

    finally:

        engine.dispose()

    overlaps = [
        item["overlap_percent"]
        for item in report["knn_evaluation"]
        if item["overlap_percent"] is not None
    ]

    report["knn_summary"] = {

        "destinations_evaluated": len(overlaps),

        "mean_overlap_percent": round(
            float(np.mean(overlaps)),
            2,
        ) if overlaps else None,

        "minimum_overlap_percent": (
            min(overlaps)
            if overlaps else None
        ),
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n4. KNN SUMMARY")

    for key, value in report["knn_summary"].items():

        print(f"{key}: {value}")

    print("\nReport:", REPORT_PATH)

    print("\nSPATIAL BENCHMARKS COMPLETED")


if __name__ == "__main__":

    main()