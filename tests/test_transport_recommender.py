
import numpy as np
import pandas as pd
import pytest

from services.transport_recommender import (
    TransportRecommender
)


@pytest.fixture
def transport_data(tmp_path):

    def make_record(
        place_id,
        name,
        category,
        latitude,
        longitude,
        metadata_score=0.33,
        destination="Goa"
    ):

        rental_categories = [
            "motorcycle_rental",
            "bicycle_rental",
            "car_rental"
        ]

        generated = name is None

        label = category.replace("_", " ").title()

        return {
            "place_id": place_id,
            "destination": destination,
            "name": name,
            "display_name": (
                name if not generated
                else f"Unnamed {label}"
            ),
            "name_is_generated": generated,
            "category": category,
            "category_label": label,
            "category_group": (
                "rental"
                if category in rental_categories
                else "transport"
            ),
            "latitude": latitude,
            "longitude": longitude,
            "metadata_score": metadata_score,
            "website": None,
            "opening_hours": None,
            "source": "synthetic_test",
            "retrieved_at": "2026-01-01"
        }

    records = [

        make_record(
            "node/1",
            "Rental A",
            "motorcycle_rental",
            0.01, 0,
            0.33
        ),

        make_record(
            "node/2",
            "Rental B",
            "motorcycle_rental",
            0.02, 0,
            1.0
        ),

        make_record(
            "node/3",
            "Far Rental",
            "motorcycle_rental",
            0.10, 0
        ),

        make_record(
            "node/4",
            "Bicycle Shop",
            "bicycle_rental",
            0, 0.01
        ),

        make_record(
            "node/5",
            None,
            "bus_stop",
            0, -0.01,
            0
        ),

        make_record(
            "node/6",
            "Railway Station",
            "station",
            -0.03, 0
        ),

        make_record(
            "node/7",
            "Taxi Stand",
            "taxi",
            0.015, 0
        ),

        make_record(
            "node/8",
            "Jaipur Rental",
            "motorcycle_rental",
            0.01, 0,
            destination="Jaipur"
        )
    ]

    path = tmp_path / "transport_places.csv"

    pd.DataFrame(records).to_csv(
        path,
        index=False
    )

    return path


@pytest.fixture
def recommender(transport_data):

    return TransportRecommender(
        data_path=transport_data
    )


@pytest.fixture
def query():

    return {
        "destination": "Goa",
        "latitude": 0,
        "longitude": 0,
        "radius_km": 5,
        "top_n": 10
    }


# Initialization tests

def test_initialization(recommender):

    assert len(recommender.df) == 8


def test_available_destinations(recommender):

    assert recommender.available_destinations() == [
        "Goa", "Jaipur"
    ]


def test_available_categories(recommender):

    categories = recommender.available_categories(
        "Goa"
    )

    assert "motorcycle_rental" in categories

    assert "bus_stop" in categories


def test_unknown_destination_categories(recommender):

    assert recommender.available_categories(
        "Mumbai"
    ) == []


# Distance tests

def test_same_location_distance():

    distance = (
        TransportRecommender.haversine_distance(
            0, 0, 0, 0
        )
    )

    assert distance == pytest.approx(0)


def test_known_haversine_distance():

    distance = (
        TransportRecommender.haversine_distance(
            0, 0, 0, 1
        )
    )

    assert distance == pytest.approx(
        111.19,
        abs=0.1
    )


def test_vectorized_distance():

    distances = (
        TransportRecommender.haversine_distance(
            0,
            0,
            np.array([0, 0.01, 0.02]),
            np.array([0, 0, 0])
        )
    )

    assert len(distances) == 3

    assert distances[0] == pytest.approx(0)

    assert distances[1] < distances[2]


# Recommendation tests

def test_motorcycle_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="motorcycle_rental"
    )

    assert len(results) == 2

    assert results["category"].eq(
        "motorcycle_rental"
    ).all()


def test_scooty_alias(recommender, query):

    results = recommender.recommend(
        **query,
        category="scooty"
    )

    assert len(results) == 2


def test_bicycle_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="bicycle"
    )

    assert len(results) == 1

    assert results.iloc[0]["display_name"] == (
        "Bicycle Shop"
    )


def test_bus_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="bus"
    )

    assert len(results) == 1

    assert results.iloc[0]["category"] == "bus_stop"


def test_public_transport_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="public_transport"
    )

    assert len(results) == 2

    assert set(results["category"]) == {
        "bus_stop",
        "station"
    }


def test_taxi_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="taxi"
    )

    assert len(results) == 1

    assert results.iloc[0]["category"] == "taxi"


def test_destination_filter(recommender, query):

    results = recommender.recommend(**query)

    assert not results.empty

    assert results["destination"].eq("Goa").all()


def test_destination_normalization(recommender, query):

    query["destination"] = "  gOA  "

    results = recommender.recommend(**query)

    assert not results.empty

    assert results["destination"].eq("Goa").all()


def test_radius_filter(recommender, query):

    results = recommender.recommend(
        **query,
        category="scooty"
    )

    assert "Far Rental" not in (
        results["display_name"].tolist()
    )

    assert results["distance_km"].le(5).all()


def test_top_n_limit(recommender, query):

    query["top_n"] = 1

    results = recommender.recommend(**query)

    assert len(results) == 1


def test_distance_ranking(recommender, query):

    results = recommender.recommend(
        **query,
        category="scooty"
    )

    assert results["display_name"].tolist() == [
        "Rental A",
        "Rental B"
    ]

    assert results[
        "distance_km"
    ].is_monotonic_increasing


def test_hybrid_ranking(recommender, query):

    results = recommender.recommend(
        **query,
        category="scooty",
        ranking_method="hybrid",
        proximity_weight=0.2
    )

    assert results.iloc[0]["display_name"] == (
        "Rental B"
    )


def test_hybrid_score_formula(recommender, query):

    results = recommender.recommend(
        **query,
        ranking_method="hybrid",
        proximity_weight=0.9
    )

    expected = (
        0.9 * results["proximity_score"]
        + 0.1 * results["metadata_score"]
    )

    assert np.allclose(
        results["final_score"],
        expected
    )


def test_score_bounds(recommender, query):

    results = recommender.recommend(**query)

    assert not results.empty

    assert results["final_score"].between(
        0, 1
    ).all()


def test_generated_display_name(recommender, query):

    results = recommender.recommend(
        **query,
        category="bus"
    )

    assert bool(
        results.iloc[0]["name_is_generated"]
    )

    assert results.iloc[0][
        "display_name"
    ].startswith("Unnamed")


def test_unknown_destination(recommender, query):

    query["destination"] = "Mumbai"

    results = recommender.recommend(**query)

    assert results.empty

    assert list(results.columns) == (
        recommender.RESULT_COLUMNS
    )


def test_no_matching_category(recommender, query):

    results = recommender.recommend(
        **query,
        category="car_rental"
    )

    assert results.empty


def test_no_results_within_radius(recommender, query):

    query["radius_km"] = 0.001

    results = recommender.recommend(**query)

    assert results.empty


def test_deterministic_results(recommender, query):

    first = recommender.recommend(**query)

    second = recommender.recommend(**query)

    pd.testing.assert_frame_equal(
        first,
        second
    )


# Input validation tests

@pytest.mark.parametrize(
    "field,value",
    [
        ("destination", ""),
        ("destination", None),
        ("latitude", 100),
        ("latitude", float("nan")),
        ("latitude", True),
        ("longitude", 200),
        ("longitude", float("inf")),
        ("radius_km", 0),
        ("radius_km", -5),
        ("radius_km", float("nan")),
        ("top_n", 0),
        ("top_n", 2.5),
        ("top_n", True),
        ("category", "airplane"),
        ("category", None),
        ("ranking_method", "invalid"),
        ("proximity_weight", -0.1),
        ("proximity_weight", 1.1)
    ]
)
def test_invalid_inputs(
    recommender,
    query,
    field,
    value
):

    query[field] = value

    with pytest.raises(ValueError):

        recommender.recommend(**query)


# Dataset validation tests

@pytest.mark.parametrize(
    "column,value",
    [
        ("latitude", 100),
        ("longitude", 200),
        ("metadata_score", 1.5),
        ("category", "invalid"),
        ("category_group", "food"),
        ("display_name", None)
    ]
)
def test_invalid_dataset_values(
    transport_data,
    column,
    value
):

    df = pd.read_csv(transport_data)

    df.loc[0, column] = value

    df.to_csv(
        transport_data,
        index=False
    )

    with pytest.raises(ValueError):

        TransportRecommender(
            data_path=transport_data
        )


def test_missing_dataset_column(transport_data):

    df = pd.read_csv(transport_data)

    df = df.drop(columns=["latitude"])

    df.to_csv(
        transport_data,
        index=False
    )

    with pytest.raises(ValueError):

        TransportRecommender(
            data_path=transport_data
        )


def test_duplicate_dataset_records(transport_data):

    df = pd.read_csv(transport_data)

    df = pd.concat(
        [df, df.iloc[[0]]],
        ignore_index=True
    )

    df.to_csv(
        transport_data,
        index=False
    )

    with pytest.raises(ValueError):

        TransportRecommender(
            data_path=transport_data
        )


def test_empty_dataset(transport_data):

    df = pd.read_csv(transport_data)

    df.iloc[0:0].to_csv(
        transport_data,
        index=False
    )

    with pytest.raises(ValueError):

        TransportRecommender(
            data_path=transport_data
        )
