
import time
from pathlib import Path

import pandas as pd

from services.transport_recommender import (
    TransportRecommender
)


BASE_DIR = Path(__file__).resolve().parents[1]

EVALUATION_DIR = BASE_DIR / "data" / "evaluation"

CASES_PATH = (
    EVALUATION_DIR / "transport_evaluation_cases.csv"
)

RESULTS_PATH = (
    EVALUATION_DIR / "transport_evaluation_results.csv"
)

SUMMARY_PATH = (
    EVALUATION_DIR / "transport_evaluation_summary.csv"
)

TOP_K = 5

CONFIGURATIONS = [
    ("distance", "distance", 1.0),
    ("hybrid_90", "hybrid", 0.9),
    ("hybrid_70", "hybrid", 0.7),
    ("hybrid_50", "hybrid", 0.5)
]


def evaluate():

    recommender = TransportRecommender()

    cases = pd.read_csv(CASES_PATH)

    records = []

    for case in cases.itertuples(index=False):

        query = {
            "destination": case.destination,
            "category": case.category,
            "latitude": float(case.latitude),
            "longitude": float(case.longitude),
            "radius_km": float(case.radius_km),
            "top_n": TOP_K
        }

        baseline = recommender.recommend(
            **query,
            ranking_method="distance"
        )

        baseline_ids = set(
            baseline["place_id"]
        )

        for (
            config_name,
            ranking_method,
            proximity_weight
        ) in CONFIGURATIONS:

            start = time.perf_counter()

            results = recommender.recommend(
                **query,
                ranking_method=ranking_method,
                proximity_weight=proximity_weight
            )

            elapsed_ms = (
                time.perf_counter() - start
            ) * 1000

            has_results = not results.empty

            result_ids = set(
                results["place_id"]
            )

            overlap = (
                len(result_ids & baseline_ids)
                / len(baseline_ids)
                if baseline_ids
                else None
            )

            records.append({

                "case_id": case.case_id,

                "destination": case.destination,

                "category": case.category,

                "configuration": config_name,

                "result_count": len(results),

                "coverage": int(has_results),

                "mean_distance_km": (
                    results["distance_km"].mean()
                    if has_results else None
                ),

                "first_result_distance_km": (
                    results.iloc[0]["distance_km"]
                    if has_results else None
                ),

                "mean_metadata_score": (
                    results["metadata_score"].mean()
                    if has_results else None
                ),

                "radius_compliance": (
                    results["distance_km"]
                    .le(case.radius_km + 1e-8)
                    .mean()
                    if has_results else None
                ),

                "top_k_overlap": overlap,

                "execution_time_ms": elapsed_ms
            })

    results_df = pd.DataFrame(records)

    summary = (
        results_df.groupby(
            "configuration",
            sort=False
        )
        .agg(
            queries=("case_id", "count"),

            covered_queries=("coverage", "sum"),

            coverage=("coverage", "mean"),

            mean_result_count=(
                "result_count", "mean"
            ),

            mean_distance_km=(
                "mean_distance_km", "mean"
            ),

            mean_first_distance_km=(
                "first_result_distance_km", "mean"
            ),

            mean_metadata_score=(
                "mean_metadata_score", "mean"
            ),

            radius_compliance=(
                "radius_compliance", "mean"
            ),

            mean_top_k_overlap=(
                "top_k_overlap", "mean"
            ),

            median_execution_ms=(
                "execution_time_ms", "median"
            )
        )
        .reset_index()
    )

    EVALUATION_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results_df.to_csv(
        RESULTS_PATH,
        index=False
    )

    summary.to_csv(
        SUMMARY_PATH,
        index=False
    )

    print("Evaluation queries:", len(cases))

    print("Configurations:", len(CONFIGURATIONS))

    print("Evaluation records:", len(results_df))

    print("\nEvaluation summary:\n")

    print(
        summary.round(4).to_string(index=False)
    )

    return results_df, summary


if __name__ == "__main__":

    evaluate()
