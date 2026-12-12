
import sys
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))


from ml.place_recommender import PlaceRecommender


EVALUATION_DIR = BASE_DIR / "data/evaluation"

CASES_PATH = (
    EVALUATION_DIR / "place_recommendation_cases.csv"
)

TOP_K = 5


def calculate_ndcg(relevance, total_relevant, k):

    dcg = sum(
        value / np.log2(index + 2)
        for index, value in enumerate(relevance[:k])
    )

    ideal_count = min(total_relevant, k)

    idcg = sum(
        1 / np.log2(index + 2)
        for index in range(ideal_count)
    )

    return dcg / idcg if idcg else np.nan


def evaluate():

    recommender = PlaceRecommender()

    cases = pd.read_csv(CASES_PATH)

    configurations = [
        ("content", "content", 1.0),
        ("distance", "distance", 0.0),
        ("hybrid_30", "hybrid", 0.3),
        ("hybrid_50", "hybrid", 0.5),
        ("hybrid_70", "hybrid", 0.7),
        ("hybrid_90", "hybrid", 0.9)
    ]

    records = []

    for _, case in cases.iterrows():

        base_query = {
            "destination": case["destination"],
            "category": case["category"],
            "latitude": float(case["latitude"]),
            "longitude": float(case["longitude"]),
            "radius_km": float(case["radius_km"])
        }

        preferences = str(case["preferences"])

        # Construct the complete geographic candidate pool.

        candidates = recommender.recommend(
            **base_query,
            ranking_method="distance",
            top_n=len(recommender.df)
        )

        # Proxy relevance from recorded cuisine tags.

        relevant_mask = candidates["cuisine"].apply(
            lambda cuisine: recommender.matches_cuisine(
                cuisine,
                preferences
            )
        )

        relevant_ids = set(
            candidates.loc[
                relevant_mask, "place_id"
            ]
        )

        total_relevant = len(relevant_ids)

        for config, method, weight in configurations:

            results = recommender.recommend(
                **base_query,
                preferences=preferences,
                ranking_method=method,
                text_weight=weight,
                require_text_match=False,
                top_n=TOP_K
            )

            relevance = [
                int(pid in relevant_ids)
                for pid in results["place_id"]
            ]

            hits = sum(relevance)

            records.append({
                "case_id": int(case["case_id"]),
                "destination": case["destination"],
                "preferences": preferences,
                "configuration": config,
                "candidate_count": len(candidates),
                "relevant_candidates": total_relevant,
                "returned_places": len(results),
                "precision_at_5": hits / TOP_K,
                "recall_at_5": (
                    hits / total_relevant
                    if total_relevant else np.nan
                ),
                "ndcg_at_5": calculate_ndcg(
                    relevance,
                    total_relevant,
                    TOP_K
                ),
                "average_distance_km": (
                    results["distance_km"].mean()
                ),
                "radius_compliance": (
                    results["distance_km"]
                    .le(base_query["radius_km"])
                    .mean()
                ),
                "has_results": int(not results.empty)
            })

    results_df = pd.DataFrame(records)

    # Compare relevance only where known relevant
    # candidates actually exist.

    evaluable = results_df[
        results_df["relevant_candidates"] > 0
    ]

    if evaluable.empty:

        raise ValueError(
            "No evaluation cases have recorded "
            "relevant candidates."
        )

    summary = evaluable.groupby(
        "configuration"
    ).agg(
        evaluable_cases=("case_id", "count"),
        mean_precision_at_5=("precision_at_5", "mean"),
        mean_recall_at_5=("recall_at_5", "mean"),
        mean_ndcg_at_5=("ndcg_at_5", "mean"),
        mean_distance_km=("average_distance_km", "mean")
    )

    operational_summary = results_df.groupby(
        "configuration"
    ).agg(
        total_cases=("case_id", "count"),
        result_coverage=("has_results", "mean"),
        radius_compliance=("radius_compliance", "mean")
    )

    summary = summary.join(
        operational_summary
    ).reset_index()

    summary = summary.sort_values(
        ["mean_ndcg_at_5", "mean_distance_km"],
        ascending=[False, True]
    )

    results_df.to_csv(
        EVALUATION_DIR / "place_evaluation_results.csv",
        index=False
    )

    summary.to_csv(
        EVALUATION_DIR / "place_evaluation_summary.csv",
        index=False
    )

    print("=" * 60)
    print("TRIPSENSE AI - PLACE RANKING EVALUATION")
    print("=" * 60)

    print("\nTotal queries:", len(cases))

    print(
        "Evaluable queries:",
        evaluable["case_id"].nunique()
    )

    print("\nEvaluation summary:")

    print(
        summary.round(4).to_string(index=False)
    )

    print("\nQueries without known relevant candidates:")

    print(
        results_df.loc[
            results_df["relevant_candidates"] == 0,
            ["case_id", "destination", "preferences"]
        ].drop_duplicates().to_string(index=False)
    )

    return results_df, summary


if __name__ == "__main__":

    evaluate()
