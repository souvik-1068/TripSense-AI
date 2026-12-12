
import numpy as np
import pandas as pd
import pytest

from ml.place_recommender import PlaceRecommender


@pytest.fixture
def sample_data():

    records = [
        ("node/1", "Seafood House", "Goa",
         "restaurant", "seafood", 0.01, 0),

        ("node/2", "Indian Kitchen", "Goa",
         "restaurant", "north_indian", 0.02, 0),

        ("node/3", "Coastal Kitchen", "Goa",
         "restaurant", "north_indian;seafood", 0.03, 0),

        ("node/4", "Coffee Corner", "Goa",
         "cafe", "coffee_shop", 0, -0.01),

        ("node/5", "Sunset Pub", "Goa",
         "pub", "unknown", -0.02, 0),

        ("node/6", "Unknown Cuisine", "Goa",
         "restaurant", "unknown", 0, 0.01),

        ("node/7", "Far Seafood", "Goa",
         "restaurant", "seafood", 0.10, 0),

        ("node/8", "Jaipur Kitchen", "Jaipur",
         "restaurant", "indian", 0.01, 0)
    ]

    rows = []

    for pid, name, destination, category, cuisine, lat, lon in records:

        clean = (
            ""
            if cuisine == "unknown"
            else cuisine.replace("_", " ").replace(";", " ")
        )

        rows.append({
            "place_id": pid,
            "name": name,
            "destination": destination,
            "category": category,
            "cuisine": cuisine,
            "latitude": lat,
            "longitude": lon,
            "combined_features": (
                f"{category} {clean}".strip()
            ),
            "metadata_score": 0.5,
            "opening_hours": None,
            "website": None,
            "source": "synthetic_test",
            "retrieved_at": "2026-01-01"
        })

    return pd.DataFrame(rows)


@pytest.fixture
def recommender(tmp_path, sample_data):

    path = tmp_path / "test_places.csv"

    sample_data.to_csv(path, index=False)

    return PlaceRecommender(path)


def test_dataset_loaded(recommender):

    assert len(recommender.df) == 8


def test_available_destinations(recommender):

    assert recommender.available_destinations() == [
        "Goa", "Jaipur"
    ]


def test_available_categories(recommender):

    assert recommender.available_categories("Goa") == [
        "cafe", "pub", "restaurant"
    ]


def test_destination_filter(recommender):

    result = recommender.recommend(
        "Jaipur", preferences="indian"
    )

    assert len(result) == 1

    assert result.iloc[0]["destination"] == "Jaipur"


def test_category_filter(recommender):

    result = recommender.recommend(
        "Goa",
        category="cafe",
        latitude=0,
        longitude=0
    )

    assert len(result) == 1

    assert result.iloc[0]["name"] == "Coffee Corner"


def test_nightlife_filter(recommender):

    result = recommender.recommend(
        "Goa",
        category="nightlife",
        latitude=0,
        longitude=0
    )

    assert len(result) == 1

    assert result.iloc[0]["category"] == "pub"


def test_case_insensitive_inputs(recommender):

    result = recommender.recommend(
        " GOA ",
        category=" RESTAURANT ",
        preferences=" SEAFOOD "
    )

    assert len(result) == 3


def test_same_location_distance():

    distance = PlaceRecommender.haversine_distance(
        0, 0, 0, 0
    )

    assert distance == pytest.approx(0)


def test_known_distance():

    distance = PlaceRecommender.haversine_distance(
        0, 0, 1, 0
    )

    assert distance == pytest.approx(
        111.195, abs=0.01
    )


def test_vectorized_distance():

    distances = PlaceRecommender.haversine_distance(
        0, 0,
        np.array([0, 1]),
        np.array([0, 0])
    )

    assert distances.shape == (2,)

    assert distances[0] == pytest.approx(0)


def test_radius_filter(recommender):

    result = recommender.recommend(
        "Goa",
        category="restaurant",
        latitude=0,
        longitude=0,
        radius_km=5
    )

    assert len(result) == 4

    assert result["distance_km"].le(5).all()

    assert "Far Seafood" not in result["name"].tolist()


def test_content_ranking(recommender):

    result = recommender.recommend(
        "Goa",
        category="restaurant",
        preferences="seafood",
        ranking_method="content"
    )

    assert len(result) == 3

    assert result["text_score"].gt(0).all()

    assert result["final_score"].is_monotonic_decreasing


def test_distance_ranking(recommender):

    result = recommender.recommend(
        "Goa",
        category="restaurant",
        latitude=0,
        longitude=0,
        ranking_method="distance"
    )

    assert not result.empty

    assert result["distance_km"].is_monotonic_increasing


def test_hybrid_formula(recommender):

    result = recommender.recommend(
        "Goa",
        category="restaurant",
        preferences="seafood",
        latitude=0,
        longitude=0,
        text_weight=0.7
    )

    assert not result.empty

    expected = (
        0.7 * result["text_score"]
        + 0.3 * result["proximity_score"]
    )

    assert np.allclose(
        result["final_score"],
        expected
    )


def test_content_fallback(recommender):

    result = recommender.recommend(
        "Goa", preferences="seafood"
    )

    assert not result.empty

    assert result["ranking_method"].eq("content").all()


def test_distance_fallback(recommender):

    result = recommender.recommend(
        "Goa", latitude=0, longitude=0
    )

    assert not result.empty

    assert result["ranking_method"].eq("distance").all()


def test_top_n(recommender):

    result = recommender.recommend(
        "Goa",
        preferences="seafood",
        top_n=2
    )

    assert len(result) == 2


def test_unknown_destination(recommender):

    result = recommender.recommend(
        "Mumbai", preferences="seafood"
    )

    assert result.empty

    assert list(result.columns) == recommender.RESULT_COLUMNS


def test_unknown_preference(recommender):

    result = recommender.recommend(
        "Goa", preferences="xyzunknown"
    )

    assert result.empty


def test_optional_preference_fallback(recommender):

    result = recommender.recommend(
        "Goa",
        preferences="xyzunknown",
        latitude=0,
        longitude=0,
        require_text_match=False
    )

    assert not result.empty

    assert result["text_score"].eq(0).all()


def test_strict_cuisine_matching(recommender):

    result = recommender.recommend(
        "Goa",
        category="restaurant",
        preferences="north indian seafood",
        strict_cuisine=True
    )

    assert len(result) == 1

    assert result.iloc[0]["name"] == "Coastal Kitchen"


def test_unknown_cuisine_not_strict_match():

    assert not PlaceRecommender.matches_cuisine(
        "unknown", "seafood"
    )


def test_word_boundary_matching():

    assert not PlaceRecommender.matches_cuisine(
        "seafood", "food"
    )


def test_model_persistence(recommender, tmp_path):

    path = tmp_path / "test_model.joblib"

    recommender.save_model(path)

    loaded = PlaceRecommender.load_model(path)

    query = {
        "destination": "Goa",
        "preferences": "seafood",
        "latitude": 0,
        "longitude": 0
    }

    pd.testing.assert_frame_equal(
        recommender.recommend(**query),
        loaded.recommend(**query)
    )


@pytest.mark.parametrize(
    "invalid_kwargs",
    [
        {"category": "hotel"},
        {"top_n": 0},
        {"top_n": True},
        {"radius_km": 0},
        {"radius_km": float("nan")},
        {"text_weight": 1.5},
        {"latitude": 91, "longitude": 0},
        {"latitude": 0, "longitude": 181},
        {"latitude": 0},
        {"ranking_method": "invalid"},
        {"ranking_method": "distance"},
        {"preferences": 123},
        {"require_text_match": "yes"},
        {"strict_cuisine": "yes"}
    ]
)
def test_invalid_inputs(recommender, invalid_kwargs):

    query = {
        "destination": "Goa",
        "preferences": "seafood"
    }

    query.update(invalid_kwargs)

    with pytest.raises(ValueError):

        recommender.recommend(**query)


def test_missing_preferences_and_location(recommender):

    with pytest.raises(ValueError):

        recommender.recommend("Goa")


def test_missing_dataset_column(tmp_path, sample_data):

    path = tmp_path / "invalid.csv"

    sample_data.drop(
        columns=["latitude"]
    ).to_csv(path, index=False)

    with pytest.raises(ValueError):

        PlaceRecommender(path)


def test_invalid_dataset_coordinates(tmp_path, sample_data):

    path = tmp_path / "invalid.csv"

    sample_data.loc[0, "latitude"] = 100

    sample_data.to_csv(path, index=False)

    with pytest.raises(ValueError):

        PlaceRecommender(path)


def test_duplicate_dataset_records(tmp_path, sample_data):

    path = tmp_path / "duplicates.csv"

    duplicated = pd.concat([
        sample_data,
        sample_data.iloc[[0]]
    ])

    duplicated.to_csv(path, index=False)

    with pytest.raises(ValueError):

        PlaceRecommender(path)
