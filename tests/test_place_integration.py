
import json

import pytest

from ml.place_recommender import PlaceRecommender
from services.trip_planner import TripPlanner


@pytest.fixture(scope="module")
def planner():

    return TripPlanner(
        place_recommender=PlaceRecommender()
    )


@pytest.fixture
def goa_query():

    return {
        "destination": "Goa",
        "latitude": 15.5439,
        "longitude": 73.7553,
        "radius_km": 5,
        "top_n": 5
    }


def test_lazy_initialization():

    planner = TripPlanner()

    assert planner.place_recommender is None


def test_supported_destination(planner, goa_query):

    result = planner.discover_places(**goa_query)

    assert result["coverage_available"] is True

    assert result["destination"] == "Goa"


def test_response_structure(planner, goa_query):

    result = planner.discover_places(**goa_query)

    for key in ["restaurants", "cafes", "nightlife"]:

        assert isinstance(result[key], list)


def test_restaurant_category(planner, goa_query):

    result = planner.discover_places(**goa_query)

    assert result["restaurants"]

    assert all(
        place["category"] == "restaurant"
        for place in result["restaurants"]
    )


def test_cafe_category(planner, goa_query):

    result = planner.discover_places(**goa_query)

    assert all(
        place["category"] == "cafe"
        for place in result["cafes"]
    )


def test_nightlife_categories(planner, goa_query):

    result = planner.discover_places(**goa_query)

    assert all(
        place["category"] in [
            "bar", "pub", "nightclub"
        ]
        for place in result["nightlife"]
    )


def test_nightlife_disabled(planner, goa_query):

    result = planner.discover_places(
        **goa_query,
        include_nightlife=False
    )

    assert result["nightlife"] == []

    assert result["nightlife_requested"] is False


def test_top_n_limit(planner, goa_query):

    result = planner.discover_places(**goa_query)

    for key in ["restaurants", "cafes", "nightlife"]:

        assert len(result[key]) <= 5


def test_radius_compliance(planner, goa_query):

    result = planner.discover_places(**goa_query)

    assert result["restaurants"]

    for key in ["restaurants", "cafes", "nightlife"]:

        assert all(
            place["distance_km"] <= 5
            for place in result[key]
        )


def test_unsupported_destination(planner):

    result = planner.discover_places(
        destination="Mumbai",
        latitude=19.076,
        longitude=72.8777
    )

    assert result["coverage_available"] is False

    assert result["restaurants"] == []

    assert result["cafes"] == []

    assert result["nightlife"] == []


def test_json_serialization(planner, goa_query):

    result = planner.discover_places(**goa_query)

    serialized = json.dumps(
        result,
        allow_nan=False
    )

    assert isinstance(serialized, str)


def test_unknown_food_preference(planner, goa_query):

    result = planner.discover_places(
        **goa_query,
        food_preferences="xyzabcunknown"
    )

    assert result["restaurants"] == []


def test_invalid_nightlife_flag(planner, goa_query):

    with pytest.raises(ValueError):

        planner.discover_places(
            **goa_query,
            include_nightlife="yes"
        )
