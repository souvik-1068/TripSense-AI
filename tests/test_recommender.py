
import pandas as pd
import pytest

from ml.recommender import DestinationRecommender


@pytest.fixture(scope="module")
def recommender():
    return DestinationRecommender()


def test_dataset_loaded(recommender):

    assert len(recommender.df) > 0


def test_tfidf_matrix(recommender):

    assert (
        recommender.tfidf_matrix.shape[0]
        == len(recommender.df)
    )

    assert recommender.tfidf_matrix.shape[1] > 0


def test_similarity_matrix(recommender):

    n = len(recommender.df)

    assert recommender.similarity_matrix.shape == (n, n)


def test_similar_destinations(recommender):

    results = recommender.recommend_similar("Goa")

    assert isinstance(results, pd.DataFrame)

    assert not results.empty


def test_exclude_input_destination(recommender):

    results = recommender.recommend_similar("Goa")

    assert "Goa" not in results["destination"].tolist()


def test_personalized_recommendations(recommender):

    results = recommender.recommend(
        interests="beach nightlife seafood",
        budget=10000,
        days=3
    )

    assert not results.empty


def test_budget_compliance(recommender):

    results = recommender.recommend(
        interests="beach",
        budget=10000,
        days=3
    )

    assert not results.empty

    assert (
        results["estimated_trip_cost"] <= 10000
    ).all()


def test_top_n(recommender):

    results = recommender.recommend(
        interests="beach nature",
        budget=20000,
        days=3,
        top_n=3
    )

    assert 0 < len(results) <= 3


def test_score_range(recommender):

    results = recommender.recommend(
        interests="mountain nature",
        budget=20000,
        days=3
    )

    assert not results.empty

    assert results["final_score"].between(
        0, 1 + 1e-9
    ).all()


def test_sorted_recommendations(recommender):

    results = recommender.recommend(
        interests="nature adventure",
        budget=20000,
        days=3
    )

    assert not results.empty

    assert results[
        "final_score"
    ].is_monotonic_decreasing


def test_empty_interests(recommender):

    with pytest.raises(ValueError):

        recommender.recommend(
            interests="",
            budget=10000,
            days=3
        )


def test_invalid_budget(recommender):

    with pytest.raises(ValueError):

        recommender.recommend(
            interests="beach",
            budget=-100,
            days=3
        )


def test_invalid_days(recommender):

    with pytest.raises(ValueError):

        recommender.recommend(
            interests="beach",
            budget=10000,
            days=0
        )


def test_unknown_destination(recommender):

    with pytest.raises(ValueError):

        recommender.recommend_similar(
            "Unknown Destination"
        )


def test_unknown_interests(recommender):

    results = recommender.recommend(
        interests="xyzabcunknownword",
        budget=10000,
        days=3
    )

    assert results.empty


def test_insufficient_budget(recommender):

    results = recommender.recommend(
        interests="beach",
        budget=1,
        days=3
    )

    assert results.empty


def test_save_and_load_model(recommender, tmp_path):

    model_path = recommender.save_model(tmp_path)

    assert model_path.exists()

    loaded = DestinationRecommender.load_model(
        model_path
    )

    original_results = recommender.recommend(
        interests="beach nightlife",
        budget=10000,
        days=3
    )

    loaded_results = loaded.recommend(
        interests="beach nightlife",
        budget=10000,
        days=3
    )

    pd.testing.assert_frame_equal(
        original_results,
        loaded_results
    )



def test_hybrid_score_range(recommender):

    results = recommender.recommend(
        interests="beach nightlife seafood",
        budget=20000,
        days=3,
        use_hybrid=True
    )

    assert not results.empty

    assert results["final_score"].between(
        0, 1 + 1e-9
    ).all()


def test_baseline_mode(recommender):

    results = recommender.recommend(
        interests="beach nightlife",
        budget=20000,
        days=3,
        use_hybrid=False
    )

    assert not results.empty

    assert (
        results["ranking_method"] == "baseline"
    ).all()

    assert (
        results["final_score"]
        == results["baseline_score"]
    ).all()


def test_osm_scores_available(recommender):

    scores = recommender.calculate_osm_scores(
        "food nightlife"
    )

    available = recommender.df["has_osm_data"]

    assert available.any()

    assert scores.loc[available].notna().all()

    assert scores.loc[available].between(
        0, 1
    ).all()


def test_missing_osm_fallback(recommender):

    results = recommender.recommend(
        interests="beach nature",
        budget=20000,
        days=3,
        top_n=20,
        use_hybrid=True
    )

    missing = results[
        ~results["has_osm_data"]
    ]

    assert not missing.empty

    assert missing["osm_score"].isna().all()

    assert (
        missing["final_score"]
        == missing["baseline_score"]
    ).all()


def test_unmapped_interest_fallback(recommender):

    results = recommender.recommend(
        interests="mountain snow",
        budget=20000,
        days=3,
        use_hybrid=True
    )

    assert not results.empty

    assert results["osm_score"].isna().all()

    assert (
        results["ranking_method"] == "baseline"
    ).all()


def test_hybrid_formula(recommender):

    results = recommender.recommend(
        interests="beach nightlife seafood",
        budget=20000,
        days=3,
        use_hybrid=True
    )

    hybrid = results[
        results["ranking_method"] == "hybrid"
    ]

    assert not hybrid.empty

    expected = (
        0.70 * hybrid["similarity_score"]
        + 0.15 * hybrid["duration_score"]
        + 0.15 * hybrid["osm_score"]
    )

    assert hybrid["final_score"].tolist() == (
        pytest.approx(expected.tolist())
    )
