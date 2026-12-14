
import json

from unittest.mock import Mock

import pytest
import requests

from services.trip_planner import TripPlanner

from services.routing_service import RoutingService


@pytest.fixture
def mock_session():

    response = Mock()

    response.json.return_value = {
        "code": "Ok",
        "routes": [
            {
                "distance": 2500,
                "duration": 600
            }
        ]
    }

    session = Mock()

    session.get.return_value = response

    return session


@pytest.fixture
def planner(mock_session):

    return TripPlanner(
        routing_service=RoutingService(
            session=mock_session
        )
    )


@pytest.fixture
def query():

    return {
        "destination": "Goa",
        "latitude": 15.5439,
        "longitude": 73.7553,
        "category": "all",
        "radius_km": 10,
        "top_n": 5
    }


def test_lazy_transport_initialization():

    planner = TripPlanner()

    assert planner.transport_recommender is None

    assert planner.routing_service is None


def test_transport_discovery(planner, query):

    result = planner.discover_transport(**query)

    assert result["coverage_available"] is True

    assert result["result_count"] > 0

    assert result["result_count"] <= 5


def test_destination_normalization(planner, query):

    query["destination"] = "  gOA  "

    result = planner.discover_transport(**query)

    assert result["destination"] == "Goa"


def test_unsupported_destination(planner, query):

    query["destination"] = "Mumbai"

    result = planner.discover_transport(**query)

    assert result["coverage_available"] is False

    assert result["recommendations"] == []

    assert result["result_count"] == 0


def test_radius_compliance(planner, query):

    result = planner.discover_transport(**query)

    assert all(
        item["distance_km"] <= 10 + 1e-8
        for item in result["recommendations"]
    )


def test_routing_disabled(
    planner,
    query,
    mock_session
):

    result = planner.discover_transport(**query)

    assert result["routing_requested"] is False

    assert result["routes_enriched"] == 0

    assert all(
        item["route"] is None
        for item in result["recommendations"]
    )

    mock_session.get.assert_not_called()


def test_routing_enabled(planner, query):

    result = planner.discover_transport(
        **query,
        include_routes=True,
        route_limit=2
    )

    assert result["routing_requested"] is True

    assert result["routes_enriched"] == min(
        2,
        result["result_count"]
    )

    assert result["recommendations"][0][
        "route"
    ]["status"] == "success"


def test_route_limit(
    planner,
    query,
    mock_session
):

    result = planner.discover_transport(
        **query,
        include_routes=True,
        route_limit=1
    )

    assert result["routes_enriched"] == 1

    assert mock_session.get.call_count <= 1

    assert all(
        item["route"] is None
        for item in result["recommendations"][1:]
    )


def test_routing_failure(
    planner,
    query,
    mock_session
):

    mock_session.get.side_effect = (
        requests.exceptions.Timeout()
    )

    result = planner.discover_transport(
        **query,
        include_routes=True,
        route_limit=1
    )

    assert result["result_count"] > 0

    route = result["recommendations"][0]["route"]

    assert route["status"] == "fallback"

    assert route["routing_available"] is False

    assert route["road_distance_km"] is None

    assert route[
        "driving_duration_minutes"
    ] is None


def test_unsupported_destination_no_api(
    planner,
    query,
    mock_session
):

    query["destination"] = "Mumbai"

    result = planner.discover_transport(
        **query,
        include_routes=True
    )

    assert result["recommendations"] == []

    mock_session.get.assert_not_called()


def test_transport_json_serialization(
    planner,
    query
):

    result = planner.discover_transport(
        **query,
        include_routes=True
    )

    encoded = json.dumps(
        result,
        allow_nan=False
    )

    assert json.loads(encoded) == result


@pytest.mark.parametrize(
    "field,value",
    [
        ("include_routes", "yes"),
        ("route_limit", 0),
        ("route_limit", 6),
        ("route_limit", True),
        ("route_limit", 2.5),
        ("radius_km", -1),
        ("latitude", 100),
        ("category", "airplane")
    ]
)
def test_invalid_transport_inputs(
    planner,
    query,
    field,
    value
):

    query[field] = value

    with pytest.raises(ValueError):

        planner.discover_transport(**query)


def test_cost_comparison(planner):

    result = planner.compare_transport_costs(
        destination="Goa",
        days=4,
        travelers=2,
        nightlife_outings=1
    )

    assert len(result["comparisons"]) == 3

    assert {
        item["transport_mode"]
        for item in result["comparisons"]
    } == {"scooty", "public", "taxi"}


def test_cost_comparison_sorted(planner):

    result = planner.compare_transport_costs(
        destination="Goa",
        days=4,
        travelers=2
    )

    costs = [
        item["total_trip_cost"]
        for item in result["comparisons"]
    ]

    assert costs == sorted(costs)


def test_expected_transport_costs(planner):

    result = planner.compare_transport_costs(
        destination="Goa",
        days=4,
        travelers=2,
        nightlife_outings=1,
        total_budget=15000
    )

    costs = {
        item["transport_mode"]: item
        for item in result["comparisons"]
    }

    assert costs["public"][
        "total_trip_cost"
    ] == pytest.approx(14740)

    assert costs["scooty"][
        "total_trip_cost"
    ] == pytest.approx(14960)

    assert costs["taxi"][
        "total_trip_cost"
    ] == pytest.approx(16500)

    assert costs["public"]["within_budget"]

    assert not costs["taxi"]["within_budget"]


def test_lowest_cost_mode(planner):

    result = planner.compare_transport_costs(
        destination="Goa",
        days=4,
        travelers=2
    )

    assert result[
        "lowest_estimated_cost_mode"
    ] == result["comparisons"][0][
        "transport_mode"
    ]


def test_unsupported_cost_destination(planner):

    with pytest.raises(ValueError):

        planner.compare_transport_costs(
            destination="Mumbai",
            days=4
        )


def test_invalid_cost_days(planner):

    with pytest.raises(ValueError):

        planner.compare_transport_costs(
            destination="Goa",
            days=0
        )


def test_cost_json_serialization(planner):

    result = planner.compare_transport_costs(
        destination="Goa",
        days=4,
        travelers=2
    )

    encoded = json.dumps(
        result,
        allow_nan=False
    )

    assert json.loads(encoded) == result


def test_existing_plan_still_works(planner):

    result = planner.plan(
        interests="beach seafood",
        total_budget=20000,
        days=3,
        travelers=2
    )

    assert "recommendations" in result

    assert len(result["recommendations"]) > 0
