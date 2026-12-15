
import json
from unittest.mock import Mock, patch

import pytest

from services.trip_planner import TripPlanner
from services.itinerary_optimizer import ItineraryOptimizer


@pytest.fixture
def itinerary_request():

    return {
        "destination": "Jaipur",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "interests": "history heritage architecture",
        "days": 2,
        "daily_hours": 8,
        "transport_mode": "taxi",
        "max_attractions_per_day": 3,
        "start_time": "09:00",
        "preferred_break_time": "12:30",
        "break_minutes": 60,
        "radius_km": 10,
        "text_weight": 0.8,
        "ranking_method": "hybrid",
        "require_text_match": True,
        "candidate_limit": 20
    }


@pytest.fixture
def planner():

    return TripPlanner()


def test_itinerary_optimizer_lazy_initialization():

    with patch(
        "services.trip_planner.ItineraryOptimizer"
    ) as optimizer_class:

        planner = TripPlanner()

        assert planner.itinerary_optimizer is None

        optimizer_class.assert_not_called()


def test_injected_itinerary_optimizer():

    optimizer = Mock(spec=ItineraryOptimizer)

    planner = TripPlanner(
        itinerary_optimizer=optimizer
    )

    assert planner.itinerary_optimizer is optimizer


def test_itinerary_parameter_forwarding(
    itinerary_request
):

    optimizer = Mock(spec=ItineraryOptimizer)

    expected = {
        "status": "success"
    }

    optimizer.generate_itinerary.return_value = expected

    planner = TripPlanner(
        itinerary_optimizer=optimizer
    )

    result = planner.generate_itinerary(
        **itinerary_request
    )

    optimizer.generate_itinerary.assert_called_once_with(
        **itinerary_request
    )

    assert result == expected


def test_optimizer_initialized_only_once(
    itinerary_request
):

    with patch(
        "services.trip_planner.ItineraryOptimizer"
    ) as optimizer_class:

        planner = TripPlanner()

        planner.generate_itinerary(
            **itinerary_request
        )

        planner.generate_itinerary(
            **itinerary_request
        )

        optimizer_class.assert_called_once()

        assert (
            optimizer_class.return_value
            .generate_itinerary.call_count == 2
        )


def test_optimizer_validation_error_propagates(
    itinerary_request
):

    optimizer = Mock(spec=ItineraryOptimizer)

    optimizer.generate_itinerary.side_effect = (
        ValueError("Invalid itinerary request")
    )

    planner = TripPlanner(
        itinerary_optimizer=optimizer
    )

    with pytest.raises(
        ValueError,
        match="Invalid itinerary request"
    ):

        planner.generate_itinerary(
            **itinerary_request
        )


def test_real_itinerary_generation(
    planner,
    itinerary_request
):

    result = planner.generate_itinerary(
        **itinerary_request
    )

    assert result["destination"] == "Jaipur"

    assert result["status"] in {
        "success",
        "partial"
    }

    assert result["summary"]["scheduled_count"] > 0

    assert len(result["daily_schedules"]) == 2

    assert planner.itinerary_optimizer.validate_itinerary(
        result
    )


def test_direct_and_integrated_results_match(
    itinerary_request
):

    optimizer = ItineraryOptimizer()

    planner = TripPlanner(
        itinerary_optimizer=optimizer
    )

    direct = optimizer.generate_itinerary(
        **itinerary_request
    )

    integrated = planner.generate_itinerary(
        **itinerary_request
    )

    assert direct == integrated


def test_unsupported_destination(
    planner,
    itinerary_request
):

    result = planner.generate_itinerary(
        **{
            **itinerary_request,
            "destination": "UnsupportedCity"
        }
    )

    assert result["status"] == (
        "unsupported_destination"
    )

    assert result["summary"]["scheduled_count"] == 0

    assert result["coverage"]["coverage_available"] is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 0},
        {"latitude": 91},
        {"transport_mode": "invalid"},
        {"start_time": "25:00"}
    ]
)
def test_invalid_itinerary_requests(
    planner,
    itinerary_request,
    overrides
):

    with pytest.raises(ValueError):

        planner.generate_itinerary(
            **{
                **itinerary_request,
                **overrides
            }
        )


def test_integrated_response_json_compatibility(
    planner,
    itinerary_request
):

    result = planner.generate_itinerary(
        **itinerary_request
    )

    restored = json.loads(
        json.dumps(result, allow_nan=False)
    )

    assert restored == result


def test_destination_planning_remains_lazy(planner):

    result = planner.plan(
        interests="history",
        total_budget=20000,
        days=3,
        travelers=1
    )

    assert "recommendations" in result

    assert planner.itinerary_optimizer is None
