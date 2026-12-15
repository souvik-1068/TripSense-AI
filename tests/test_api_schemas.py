
import pytest

from pydantic import ValidationError

from backend.schemas.destination import RecommendationRequest
from backend.schemas.budget import BudgetRequest, TripPlanRequest
from backend.schemas.discovery import (
    PlaceDiscoveryRequest,
    TransportDiscoveryRequest,
    TransportCostRequest
)
from backend.schemas.itinerary import ItineraryRequest


LOCATION = {
    "destination": "Jaipur",
    "latitude": 26.9124,
    "longitude": 75.7873
}


@pytest.mark.parametrize(
    "schema, payload",
    [
        (
            RecommendationRequest,
            {"interests": "history", "budget": 15000, "days": 3}
        ),
        (
            BudgetRequest,
            {"destination": "Goa", "days": 4}
        ),
        (
            TripPlanRequest,
            {"interests": "nature", "total_budget": 20000, "days": 3}
        ),
        (PlaceDiscoveryRequest, LOCATION),
        (TransportDiscoveryRequest, LOCATION),
        (
            TransportCostRequest,
            {"destination": "Goa", "days": 4}
        ),
        (ItineraryRequest, LOCATION)
    ]
)
def test_valid_requests(schema, payload):
    request = schema(**payload)

    assert isinstance(request.model_dump(), dict)


@pytest.mark.parametrize(
    "overrides",
    [
        {"interests": ""},
        {"interests": "   "},
        {"budget": 0},
        {"budget": -100},
        {"days": 0},
        {"days": 15},
        {"days": True},
        {"top_n": 0},
        {"top_n": 51},
        {"unexpected_field": "invalid"}
    ]
)
def test_invalid_recommendation_requests(overrides):

    payload = {
        "interests": "history",
        "budget": 15000,
        "days": 3
    }

    with pytest.raises(ValidationError):
        RecommendationRequest(
            **{**payload, **overrides}
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"destination": ""},
        {"travelers": 0},
        {"travelers": 21},
        {"travel_style": "luxury"},
        {"transport_mode": "walking"},
        {"nightlife_outings": 4},
        {"intercity_cost": -100},
        {"buffer_percent": 101},
        {"total_budget": -1}
    ]
)
def test_invalid_budget_requests(overrides):

    payload = {
        "destination": "Goa",
        "days": 3
    }

    with pytest.raises(ValidationError):
        BudgetRequest(**{**payload, **overrides})


@pytest.mark.parametrize(
    "overrides",
    [
        {"latitude": 91},
        {"longitude": -181},
        {"latitude": float("nan")},
        {"radius_km": 0},
        {"radius_km": 51},
        {"top_n": 0}
    ]
)
def test_invalid_place_requests(overrides):

    with pytest.raises(ValidationError):
        PlaceDiscoveryRequest(
            **{**LOCATION, **overrides}
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "airplane"},
        {"ranking_method": "content"},
        {"proximity_weight": 1.1},
        {"route_limit": 0},
        {"route_limit": 6}
    ]
)
def test_invalid_transport_requests(overrides):

    with pytest.raises(ValidationError):
        TransportDiscoveryRequest(
            **{**LOCATION, **overrides}
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 0},
        {"days": 15},
        {"daily_hours": 0.5},
        {"daily_hours": 17},
        {"daily_hours": 1.001},
        {"transport_mode": "airplane"},
        {"max_attractions_per_day": 9},
        {"start_time": "25:00"},
        {"preferred_break_time": "12:70"},
        {"start_time": "20:00", "daily_hours": 8},
        {"break_minutes": 481},
        {"candidate_limit": 201},
        {"candidate_limit": 0},
        {"text_weight": -0.1},
        {"ranking_method": "content", "interests": ""}
    ]
)
def test_invalid_itinerary_requests(overrides):

    with pytest.raises(ValidationError):
        ItineraryRequest(
            **{**LOCATION, **overrides}
        )


def test_itinerary_default_values():

    request = ItineraryRequest(**LOCATION)

    assert request.days == 3
    assert request.daily_hours == 8
    assert request.transport_mode == "taxi"
    assert request.start_time == "09:00"


def test_itinerary_supports_walking():

    request = ItineraryRequest(
        **LOCATION,
        transport_mode="walking"
    )

    assert request.transport_mode == "walking"


def test_transport_cost_has_no_transport_mode():

    request = TransportCostRequest(
        destination="Goa",
        days=4
    )

    assert "transport_mode" not in request.model_dump()


def test_itinerary_midnight_boundary():

    request = ItineraryRequest(
        **LOCATION,
        start_time="16:00",
        daily_hours=8
    )

    assert request.start_time == "16:00"
