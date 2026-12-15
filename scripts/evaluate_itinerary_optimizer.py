
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from services.itinerary_optimizer import ItineraryOptimizer
from services.trip_planner import TripPlanner


BASE_DIR = Path(__file__).resolve().parents[1]

OUTPUT_DIR = BASE_DIR / "data" / "evaluation"

DESTINATIONS = {
    "Puri": (19.8135, 85.8312),
    "Goa": (15.5439, 73.7553),
    "Jaipur": (26.9124, 75.7873),
    "Manali": (32.2396, 77.1887),
    "Darjeeling": (27.0410, 88.2663)
}

ALGORITHMS = [
    "original_order",
    "nearest_neighbor",
    "nearest_neighbor_2opt",
    "exact_tsp"
]


def evaluate_routes(optimizer):

    records = []

    for destination, coordinates in DESTINATIONS.items():

        attractions = optimizer.get_attractions(destination)

        for sample_size in [3, 5, 7]:

            if len(attractions) < sample_size:
                continue

            for seed in [42, 43, 44]:

                sample = attractions.sample(
                    n=sample_size,
                    random_state=seed
                )

                route_coordinates = np.vstack([
                    coordinates,
                    sample[
                        ["latitude", "longitude"]
                    ].to_numpy()
                ])

                results = {}

                for algorithm in ALGORITHMS:

                    start = perf_counter()

                    result = optimizer.optimize_route(
                        coordinates=route_coordinates,
                        algorithm=algorithm
                    )

                    runtime_ms = (
                        perf_counter() - start
                    ) * 1000

                    results[algorithm] = {
                        "result": result,
                        "runtime_ms": runtime_ms
                    }

                exact_distance = results[
                    "exact_tsp"
                ]["result"]["optimized_distance_km"]

                for algorithm, evaluation in results.items():

                    result = evaluation["result"]

                    distance = result[
                        "optimized_distance_km"
                    ]

                    route = result["optimized_route"]

                    route_valid = (
                        route[0] == 0
                        and route[-1] == 0
                        and sorted(route[:-1])
                        == list(range(sample_size + 1))
                    )

                    records.append({
                        "destination": destination,
                        "sample_size": sample_size,
                        "seed": seed,
                        "algorithm": algorithm,
                        "baseline_distance_km": result[
                            "baseline_distance_km"
                        ],
                        "optimized_distance_km": distance,
                        "distance_saved_km": result[
                            "distance_saved_km"
                        ],
                        "improvement_percentage": result[
                            "improvement_percentage"
                        ],
                        "optimality_gap_percentage": (
                            optimizer.optimality_gap(
                                distance,
                                exact_distance
                            )
                        ),
                        "runtime_ms": evaluation[
                            "runtime_ms"
                        ],
                        "route_valid": route_valid
                    })

    return pd.DataFrame(records)


def evaluate_itineraries(planner):

    records = []

    test_destinations = {
        **DESTINATIONS,
        "Mumbai": (19.0760, 72.8777)
    }

    for destination, coordinates in test_destinations.items():

        for days in [1, 3]:

            start = perf_counter()

            result = planner.generate_itinerary(
                destination=destination,
                latitude=coordinates[0],
                longitude=coordinates[1],
                interests="",
                days=days,
                daily_hours=8,
                transport_mode="taxi",
                max_attractions_per_day=4,
                break_minutes=60,
                radius_km=10,
                ranking_method="distance"
            )

            runtime_ms = (
                perf_counter() - start
            ) * 1000

            summary = result["summary"]

            valid = planner.itinerary_optimizer.validate_itinerary(
                result
            )

            candidate_count = summary["candidate_count"]

            scheduled_count = summary["scheduled_count"]

            scheduled_ids = [
                event["place_id"]
                for day in result["daily_schedules"]
                for event in day["timeline"]
                if event["event_type"] == "visit"
            ]

            constraints_satisfied = (
                len(scheduled_ids)
                == len(set(scheduled_ids))
                == scheduled_count
                and len(result["daily_schedules"]) == days
                and all(
                    day["total_minutes"] <= 480
                    and day["attraction_count"] <= 4
                    for day in result["daily_schedules"]
                )
            )

            records.append({
                "destination": destination,
                "days": days,
                "status": result["status"],
                "coverage_available": result[
                    "coverage"
                ]["coverage_available"],
                "candidate_count": candidate_count,
                "scheduled_count": scheduled_count,
                "unscheduled_count": summary[
                    "unscheduled_count"
                ],
                "scheduling_rate_percentage": (
                    scheduled_count / candidate_count * 100
                    if candidate_count else None
                ),
                "total_visit_minutes": summary[
                    "total_visit_minutes"
                ],
                "total_travel_minutes": summary[
                    "total_travel_minutes"
                ],
                "total_break_minutes": summary[
                    "total_break_minutes"
                ],
                "utilization_percentage": summary[
                    "utilization_percentage"
                ],
                "constraints_satisfied": constraints_satisfied,
                "response_valid": valid,
                "runtime_ms": runtime_ms
            })

    return pd.DataFrame(records)


def main():

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    optimizer = ItineraryOptimizer()

    planner = TripPlanner(
        itinerary_optimizer=optimizer
    )

    route_results = evaluate_routes(optimizer)

    route_summary = (
        route_results.groupby("algorithm")
        .agg(
            evaluated_cases=("algorithm", "size"),
            mean_distance_km=(
                "optimized_distance_km", "mean"
            ),
            mean_improvement_percentage=(
                "improvement_percentage", "mean"
            ),
            mean_optimality_gap_percentage=(
                "optimality_gap_percentage", "mean"
            ),
            max_optimality_gap_percentage=(
                "optimality_gap_percentage", "max"
            ),
            median_runtime_ms=(
                "runtime_ms", "median"
            ),
            route_validity_rate=(
                "route_valid", "mean"
            )
        )
        .reset_index()
    )

    route_summary["route_validity_rate"] *= 100

    planning_results = evaluate_itineraries(planner)

    assert route_results["route_valid"].all()

    assert planning_results[
        "constraints_satisfied"
    ].all()

    assert planning_results[
        "response_valid"
    ].all()

    route_results.to_csv(
        OUTPUT_DIR / "itinerary_route_evaluation.csv",
        index=False
    )

    route_summary.to_csv(
        OUTPUT_DIR / "itinerary_route_summary.csv",
        index=False
    )

    planning_results.to_csv(
        OUTPUT_DIR / "itinerary_planning_evaluation.csv",
        index=False
    )

    print("\nROUTE EVALUATION")

    print(route_summary.round(4).to_string(index=False))

    print("\nITINERARY EVALUATION")

    print(planning_results.round(4).to_string(index=False))

    print("\nEvaluation files saved to:", OUTPUT_DIR)


if __name__ == "__main__":
    main()
