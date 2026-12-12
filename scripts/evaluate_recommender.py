
import math
from pathlib import Path

import pandas as pd

from ml.recommender import DestinationRecommender


BASE_DIR = Path(__file__).resolve().parents[1]

CASES_PATH = (
    BASE_DIR
    / "data/evaluation/recommendation_cases.csv"
)

OUTPUT_DIR = BASE_DIR / "data/evaluation"

K = 5


def precision_at_k(predicted, relevant, k=5):

    predicted = predicted[:k]

    hits = len(
        set(predicted) & set(relevant)
    )

    return hits / k


def recall_at_k(predicted, relevant, k=5):

    if not relevant:
        return 0.0

    predicted = predicted[:k]

    hits = len(
        set(predicted) & set(relevant)
    )

    return hits / len(relevant)


def ndcg_at_k(predicted, relevant, k=5):

    relevant = set(relevant)

    dcg = sum(
        1 / math.log2(i + 2)
        for i, destination in enumerate(predicted[:k])
        if destination in relevant
    )

    ideal_count = min(len(relevant), k)

    idcg = sum(
        1 / math.log2(i + 2)
        for i in range(ideal_count)
    )

    return dcg / idcg if idcg else 0.0


def main():

    recommender = DestinationRecommender()

    cases = pd.read_csv(CASES_PATH)

    catalog = set(
        recommender.df["destination"]
        .str.strip()
        .str.lower()
    )

    records = []

    for _, case in cases.iterrows():

        if pd.isna(case["relevant_destinations"]):
            continue

        relevant = {
            destination.strip().lower()
            for destination in str(
                case["relevant_destinations"]
            ).split("|")
            if destination.strip()
        }

        if not relevant:
            continue

        if not relevant.issubset(catalog):

            raise ValueError(
                f"Unknown destination in case "
                f"{case['case_id']}"
            )

        for use_hybrid in [False, True]:

            model_name = (
                "hybrid" if use_hybrid
                else "baseline"
            )

            results = recommender.recommend(
                interests=case["interests"],
                budget=float(case["budget"]),
                days=int(case["days"]),
                top_n=K,
                use_hybrid=use_hybrid
            )

            predicted = (
                results["destination"]
                .str.strip()
                .str.lower()
                .tolist()
            )

            budget_compliance = (
                results["estimated_trip_cost"]
                .le(case["budget"])
                .mean()
                if not results.empty
                else float("nan")
            )

            records.append({
                "case_id": case["case_id"],
                "model": model_name,
                "precision_at_5": precision_at_k(
                    predicted, relevant, K
                ),
                "recall_at_5": recall_at_k(
                    predicted, relevant, K
                ),
                "ndcg_at_5": ndcg_at_k(
                    predicted, relevant, K
                ),
                "budget_compliance": budget_compliance,
                "returned_count": len(predicted),
                "recommended_destinations": "|".join(
                    predicted
                )
            })

    if not records:

        print(
            "No labeled evaluation cases available."
        )

        print(
            "Complete relevant_destinations "
            "in recommendation_cases.csv first."
        )

        return

    results = pd.DataFrame(records)

    metrics = [
        "precision_at_5",
        "recall_at_5",
        "ndcg_at_5",
        "budget_compliance",
        "returned_count"
    ]

    summary = results.groupby(
        "model"
    )[metrics].mean()

    for model in summary.index:

        recommended = set()

        model_results = results[
            results["model"] == model
        ]

        for destinations in model_results[
            "recommended_destinations"
        ]:

            recommended.update(
                d for d in destinations.split("|") if d
            )

        summary.loc[model, "coverage"] = (
            len(recommended) / len(catalog)
        )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    results.to_csv(
        OUTPUT_DIR / "evaluation_results.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_DIR / "evaluation_summary.csv"
    )

    print("=" * 60)
    print("TRIPSENSE AI - MODEL EVALUATION")
    print("=" * 60)

    print(
        "\nLabeled cases:",
        results["case_id"].nunique()
    )

    print("\nEvaluation summary:")

    print(summary.round(4).to_string())

    print("\nEvaluation results saved.")


if __name__ == "__main__":
    main()
    