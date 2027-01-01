
import sys
import time
from pathlib import Path

from sqlalchemy import text


ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from backend.database.session import get_engine

from backend.database.spatial import (
    prepare_connection,
    search_places_within_radius,
    search_nearest_places,
    search_places_by_category,
    get_available_categories,
    resolve_destination_id,
    search_destination_places,
    calculate_distance_m,
    calculate_distance_km,
    summarize_places_within_radius,
)


def timed_call(function, **kwargs):

    started = time.perf_counter()

    result = function(**kwargs)

    elapsed = (
        time.perf_counter() - started
    ) * 1000

    return result, elapsed


def print_places(places):

    for index, place in enumerate(places, start=1):

        name = place.name or "(Unnamed place)"

        print(
            f"{index:>2}. "
            f"{name[:40]:<40} "
            f"{place.category:<20} "
            f"{place.distance_m:>10.2f} m"
        )


def assert_sorted(places):

    distances = [
        place.distance_m
        for place in places
    ]

    assert distances == sorted(distances)


def assert_radius(places, radius_m):

    assert all(
        place.distance_m <= radius_m + 0.01
        for place in places
    )


def run_checks():

    engine = get_engine()

    print("=" * 75)
    print("TRIPSENSE AI V2 - POSTGIS SPATIAL QUERY CHECK")
    print("=" * 75)

    try:

        with engine.begin() as conn:

            prepare_connection(conn)

            destination = conn.execute(text("""
                SELECT
                    d.destination_id,
                    d.destination,
                    a.latitude,
                    a.longitude,
                    a.radius_m
                FROM tripsense.destinations d
                JOIN tripsense.collection_areas a
                    ON a.destination_id = d.destination_id
                JOIN tripsense.destination_features f
                    ON f.destination_id = d.destination_id
                WHERE f.has_osm_data IS TRUE
                ORDER BY
                    f.total_places DESC NULLS LAST,
                    d.destination_id
                LIMIT 1
            """)).mappings().one()

            destination_id = destination[
                "destination_id"
            ]

            destination_name = destination[
                "destination"
            ]

            latitude = destination["latitude"]

            longitude = destination["longitude"]

            radius_m = min(
                destination["radius_m"],
                5000,
            )

            print("\nTEST DESTINATION")
            print("-" * 75)

            print("Destination:", destination_name)
            print("Destination ID:", destination_id)
            print("Latitude:", latitude)
            print("Longitude:", longitude)
            print("Search radius:", radius_m, "metres")

            # --------------------------------------------------
            # TEST 1: RADIUS SEARCH
            # --------------------------------------------------

            print("\nTEST 1 - RADIUS SEARCH")

            places, elapsed = timed_call(
                search_places_within_radius,
                conn=conn,
                latitude=latitude,
                longitude=longitude,
                radius_m=radius_m,
                limit=10,
            )

            assert len(places) > 0
            assert len(places) <= 10

            assert_sorted(places)
            assert_radius(places, radius_m)

            print_places(places)

            print(f"Execution: {elapsed:.2f} ms")
            print("[PASS] Radius search")

            # --------------------------------------------------
            # TEST 2: EXACT NEAREST NEIGHBORS
            # --------------------------------------------------

            print("\nTEST 2 - EXACT NEAREST NEIGHBORS")

            exact, elapsed = timed_call(
                search_nearest_places,
                conn=conn,
                latitude=latitude,
                longitude=longitude,
                limit=10,
                exact=True,
            )

            assert len(exact) == 10

            assert_sorted(exact)

            print_places(exact)

            print(f"Execution: {elapsed:.2f} ms")
            print("[PASS] Exact nearest neighbors")

            # --------------------------------------------------
            # TEST 3: KNN NEAREST NEIGHBORS
            # --------------------------------------------------

            print("\nTEST 3 - KNN NEAREST NEIGHBORS")

            knn, elapsed = timed_call(
                search_nearest_places,
                conn=conn,
                latitude=latitude,
                longitude=longitude,
                limit=10,
                exact=False,
            )

            assert len(knn) == 10

            assert_sorted(knn)

            print_places(knn)

            exact_ids = {
                place.place_id
                for place in exact
            }

            knn_ids = {
                place.place_id
                for place in knn
            }

            overlap = (
                len(exact_ids & knn_ids)
                / len(exact_ids)
                * 100
            )

            print(f"Execution: {elapsed:.2f} ms")

            print(
                f"Exact/KNN result overlap: "
                f"{overlap:.2f}%"
            )

            print("[PASS] KNN query execution")

            # --------------------------------------------------
            # TEST 4: CATEGORY SEARCH
            # --------------------------------------------------

            print("\nTEST 4 - CATEGORY SEARCH")

            categories = get_available_categories(
                conn,
                destination_id=destination_id,
            )

            assert len(categories) > 0

            category = places[0].category

            print("Selected category:", category)

            filtered, elapsed = timed_call(
                search_places_by_category,
                conn=conn,
                latitude=latitude,
                longitude=longitude,
                radius_m=radius_m,
                categories=[category],
                limit=10,
            )

            assert len(filtered) > 0

            assert all(
                place.category == category
                for place in filtered
            )

            assert_radius(filtered, radius_m)

            print_places(filtered)

            print(f"Execution: {elapsed:.2f} ms")
            print("[PASS] Category filtering")

            # --------------------------------------------------
            # TEST 5: DESTINATION SEARCH
            # --------------------------------------------------

            print("\nTEST 5 - DESTINATION SEARCH")

            resolved_id = resolve_destination_id(
                conn,
                destination_name,
            )

            assert resolved_id == destination_id

            scoped, elapsed = timed_call(
                search_destination_places,
                conn=conn,
                destination_id=destination_id,
                latitude=latitude,
                longitude=longitude,
                radius_m=radius_m,
                limit=10,
                named_only=True,
            )

            assert len(scoped) > 0

            linked_ids = set(
                conn.execute(
                    text("""
                        SELECT place_id
                        FROM tripsense.destination_places
                        WHERE destination_id = :destination_id
                    """),
                    {
                        "destination_id": destination_id,
                    },
                ).scalars().all()
            )

            assert all(
                place.place_id in linked_ids
                for place in scoped
            )

            assert all(
                place.name and place.name.strip()
                for place in scoped
            )

            assert_radius(scoped, radius_m)

            print_places(scoped)

            print(f"Execution: {elapsed:.2f} ms")
            print("[PASS] Destination and name filtering")

            # --------------------------------------------------
            # TEST 6: DISTANCE CALCULATIONS
            # --------------------------------------------------

            print("\nTEST 6 - DISTANCE CALCULATIONS")

            same_point = calculate_distance_m(
                conn,
                latitude,
                longitude,
                latitude,
                longitude,
            )

            assert abs(same_point) < 0.000001

            distance_km = calculate_distance_km(
                conn,
                28.6139,
                77.2090,
                19.0760,
                72.8777,
            )

            reverse_distance_km = calculate_distance_km(
                conn,
                19.0760,
                72.8777,
                28.6139,
                77.2090,
            )

            assert 1100 < distance_km < 1200

            assert abs(
                distance_km - reverse_distance_km
            ) < 0.000001

            first_place = places[0]

            independent_distance = calculate_distance_m(
                conn,
                latitude,
                longitude,
                first_place.latitude,
                first_place.longitude,
            )

            assert abs(
                independent_distance
                - first_place.distance_m
            ) < 0.01

            print("Same-point distance:", same_point)

            print(
                "Delhi-Mumbai geographic distance:",
                f"{distance_km:.2f} km",
            )

            print("[PASS] Geographic distances")

            # --------------------------------------------------
            # TEST 7: SPATIAL AGGREGATION
            # --------------------------------------------------

            print("\nTEST 7 - SPATIAL AGGREGATION")

            summary, elapsed = timed_call(
                summarize_places_within_radius,
                conn=conn,
                latitude=latitude,
                longitude=longitude,
                radius_m=radius_m,
                destination_id=destination_id,
            )

            assert summary.total_places > 0

            assert (
                summary.named_places
                <= summary.total_places
            )

            assert sum(
                item.place_count
                for item in summary.categories
            ) == summary.total_places

            assert (
                summary.maximum_distance_m
                <= radius_m + 0.01
            )

            print("Total places:", summary.total_places)
            print("Named places:", summary.named_places)

            print(
                "Name coverage:",
                f"{summary.name_coverage * 100:.2f}%",
            )

            print(
                "Minimum distance:",
                f"{summary.minimum_distance_m:.2f} m",
            )

            print(
                "Maximum distance:",
                f"{summary.maximum_distance_m:.2f} m",
            )

            print(
                "Average distance:",
                f"{summary.average_distance_m:.2f} m",
            )

            print("\nTOP CATEGORIES")

            for item in summary.categories[:10]:

                print(
                    f"{item.category:<25} "
                    f"{item.place_count:>6,}"
                )

            print(f"Execution: {elapsed:.2f} ms")
            print("[PASS] Spatial aggregation")

            # --------------------------------------------------
            # TEST 8: EMPTY RESULTS
            # --------------------------------------------------

            print("\nTEST 8 - EMPTY RESULT HANDLING")

            empty = search_places_within_radius(
                conn=conn,
                latitude=0,
                longitude=0,
                radius_m=1,
                limit=10,
            )

            assert empty == []

            empty_summary = summarize_places_within_radius(
                conn=conn,
                latitude=0,
                longitude=0,
                radius_m=1,
            )

            assert empty_summary.total_places == 0

            assert empty_summary.average_distance_m is None

            print("[PASS] Empty result handling")

            # --------------------------------------------------
            # TEST 9: UNMAPPED DESTINATION
            # --------------------------------------------------

            print("\nTEST 9 - UNMAPPED DESTINATION")

            unmapped_id = conn.execute(text("""
                SELECT f.destination_id
                FROM tripsense.destination_features f
                WHERE f.has_osm_data IS FALSE
                  AND NOT EXISTS (
                      SELECT 1
                      FROM tripsense.collection_areas a
                      WHERE a.destination_id = f.destination_id
                  )
                ORDER BY f.destination_id
                LIMIT 1
            """)).scalar_one()

            unmapped = search_destination_places(
                conn=conn,
                destination_id=unmapped_id,
            )

            assert unmapped == []

            print("[PASS] Unmapped destination handling")

            print("\n" + "=" * 75)
            print("SPATIAL QUERY CHECK: PASSED")
            print("=" * 75)

    finally:

        engine.dispose()


if __name__ == "__main__":

    run_checks()
