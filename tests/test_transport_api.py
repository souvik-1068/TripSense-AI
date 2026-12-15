
from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


TRANSPORT_REQUEST = {
    "destination": "Goa",
    "latitude": 15.5439,
    "longitude": 73.7553,
    "category": "all",
    "radius_km": 10,
    "top_n": 5,
    "include_routes": False
}


COST_REQUEST = {
    "destination": "Goa",
    "days": 4,
    "travelers": 2,
    "travel_style": "budget",
    "nightlife_outings": 1,
    "total_budget": 20000
}


def test_transport_recommendations(client):

    response = client.post(
        "/transport/recommend",
        json=TRANSPORT_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["coverage_available"] is True
    assert 0 < data["result_count"] <= 5
    assert data["result_count"] == len(
        data["recommendations"]
    )


def test_transport_distance_ranking(client):

    response = client.post(
        "/transport/recommend",
        json=TRANSPORT_REQUEST
    )

    assert response.status_code == 200

    distances = [
        item["distance_km"]
        for item in response.json()["recommendations"]
    ]

    assert distances == sorted(distances)
    assert all(distance <= 10 + 1e-6 for distance in distances)


def test_transport_routing_disabled(client):

    response = client.post(
        "/transport/recommend",
        json=TRANSPORT_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["routing_requested"] is False
    assert data["routes_enriched"] == 0


def test_transport_routing_enabled(client):

    mocked_route = {
        "status": "success",
        "routing_available": True,
        "profile": "driving",
        "geographic_distance_km": 1.0,
        "road_distance_km": 1.5,
        "driving_duration_minutes": 5.0,
        "distance_km": 1.5,
        "distance_type": "road_network",
        "source": "OSRM",
        "cached": False,
        "error": None
    }

    with patch(
        "services.routing_service.RoutingService.get_route",
        return_value=mocked_route
    ) as mock_route:

        response = client.post(
            "/transport/recommend",
            json={
                **TRANSPORT_REQUEST,
                "include_routes": True,
                "route_limit": 2
            }
        )

    assert response.status_code == 200

    data = response.json()

    assert data["routing_requested"] is True
    assert 0 < data["routes_enriched"] <= 2
    assert mock_route.call_count == data["routes_enriched"]


def test_unsupported_transport_destination(client):

    response = client.post(
        "/transport/recommend",
        json={
            **TRANSPORT_REQUEST,
            "destination": "Unknown City"
        }
    )

    assert response.status_code == 200
    assert response.json()["coverage_available"] is False
    assert response.json()["recommendations"] == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"category": "airplane"},
        {"radius_km": 0},
        {"ranking_method": "content"},
        {"route_limit": 6},
        {"proximity_weight": -0.1}
    ]
)
def test_invalid_transport_requests(client, overrides):

    response = client.post(
        "/transport/recommend",
        json={**TRANSPORT_REQUEST, **overrides}
    )

    assert response.status_code == 422


def test_transport_cost_comparison(client):

    response = client.post(
        "/transport/compare",
        json=COST_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["comparisons"]) == 3
    assert data["currency"] == "INR"

    costs = {
        item["transport_mode"]: item["total_trip_cost"]
        for item in data["comparisons"]
    }

    assert costs["public"] == pytest.approx(14740)
    assert costs["scooty"] == pytest.approx(14960)
    assert costs["taxi"] == pytest.approx(16500)

    assert data["lowest_estimated_cost_mode"] == "public"


def test_transport_cost_sorting(client):

    response = client.post(
        "/transport/compare",
        json=COST_REQUEST
    )

    assert response.status_code == 200

    costs = [
        item["total_trip_cost"]
        for item in response.json()["comparisons"]
    ]

    assert costs == sorted(costs)


@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 0},
        {"travelers": 0},
        {"nightlife_outings": 5},
        {"total_budget": -100},
        {"transport_mode": "scooty"}
    ]
)
def test_invalid_transport_cost_requests(client, overrides):

    response = client.post(
        "/transport/compare",
        json={**COST_REQUEST, **overrides}
    )

    assert response.status_code == 422
