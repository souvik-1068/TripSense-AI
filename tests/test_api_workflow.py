
import pytest

from fastapi.testclient import TestClient

from backend.main import application


@pytest.fixture(scope="module")
def client():
    with TestClient(application) as test_client:
        yield test_client


PILOT_COORDINATES = {
    "Puri": (19.8135, 85.8312),
    "Goa": (15.5439, 73.7553),
    "Jaipur": (26.9124, 75.7873),
    "Manali": (32.2396, 77.1887),
    "Darjeeling": (27.0410, 88.2663)
}


def test_complete_trip_workflow(client):

    # 1. Request budget-aware destinations

    trip_response = client.post(
        "/trips/plan",
        json={
            "interests": "history heritage architecture",
            "total_budget": 30000,
            "days": 3,
            "travelers": 2,
            "travel_style": "budget",
            "transport_mode": "taxi",
            "top_n": 20
        }
    )

    assert trip_response.status_code == 200

    recommendations = trip_response.json()[
        "recommendations"
    ]

    # 2. Select a destination with detailed coverage

    supported = [
        item for item in recommendations
        if item["destination"] in PILOT_COORDINATES
        and item["estimation_method"] == "detailed"
    ]

    assert supported

    selected = supported[0]

    destination = selected["destination"]

    latitude, longitude = PILOT_COORDINATES[destination]

    location = {
        "destination": destination,
        "latitude": latitude,
        "longitude": longitude
    }

    # 3. Verify detailed budget consistency

    budget_response = client.post(
        "/budget/estimate",
        json={
            "destination": destination,
            "days": 3,
            "travelers": 2,
            "travel_style": "budget",
            "transport_mode": "taxi",
            "total_budget": 30000
        }
    )

    assert budget_response.status_code == 200

    budget = budget_response.json()

    assert budget["total_cost"] == pytest.approx(
        selected["estimated_cost"]
    )

    assert budget["within_budget"] is True

    # 4. Discover restaurants and nightlife

    places_response = client.post(
        "/places/recommend",
        json={
            **location,
            "radius_km": 10,
            "top_n": 5
        }
    )

    assert places_response.status_code == 200

    assert places_response.json()[
        "coverage_available"
    ] is True

    # 5. Discover transportation

    transport_response = client.post(
        "/transport/recommend",
        json={
            **location,
            "radius_km": 10,
            "top_n": 5,
            "include_routes": False
        }
    )

    assert transport_response.status_code == 200

    assert transport_response.json()[
        "coverage_available"
    ] is True

    # 6. Compare transportation costs

    comparison_response = client.post(
        "/transport/compare",
        json={
            "destination": destination,
            "days": 3,
            "travelers": 2,
            "total_budget": 30000
        }
    )

    assert comparison_response.status_code == 200

    comparisons = comparison_response.json()[
        "comparisons"
    ]

    taxi = next(
        item for item in comparisons
        if item["transport_mode"] == "taxi"
    )

    assert taxi["total_trip_cost"] == pytest.approx(
        budget["total_cost"]
    )

    # 7. Generate itinerary

    itinerary_response = client.post(
        "/itinerary/generate",
        json={
            **location,
            "interests": "history heritage architecture",
            "days": 3,
            "daily_hours": 8,
            "transport_mode": "taxi",
            "require_text_match": False
        }
    )

    assert itinerary_response.status_code == 200

    itinerary = itinerary_response.json()

    assert itinerary["destination"] == destination

    assert itinerary["status"] in {
        "success", "partial"
    }

    assert itinerary["summary"]["scheduled_count"] > 0

    assert len(itinerary["daily_schedules"]) == 3


def test_catalog_coverage_consistency(client):

    response = client.get("/destinations")

    assert response.status_code == 200

    mapped_destinations = {
        item["destination"]
        for item in response.json()["destinations"]
        if item["has_osm_data"]
    }

    assert mapped_destinations == set(PILOT_COORDINATES)


def test_insufficient_budget_workflow(client):

    response = client.post(
        "/trips/plan",
        json={
            "interests": "beach nature",
            "total_budget": 1,
            "days": 3,
            "affordable_only": True
        }
    )

    assert response.status_code == 200

    assert response.json()["recommendations"] == []


def test_openapi_endpoint_contract(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200

    paths = response.json()["paths"]

    expected = {
        "/": "get",
        "/health": "get",
        "/destinations": "get",
        "/recommendations": "post",
        "/budget/estimate": "post",
        "/places/recommend": "post",
        "/transport/recommend": "post",
        "/transport/compare": "post",
        "/itinerary/generate": "post",
        "/trips/plan": "post"
    }

    for path, method in expected.items():

        assert path in paths
        assert method in paths[path]


def test_openapi_error_contract(client):

    schema = client.get("/openapi.json").json()

    responses = schema["paths"][
        "/trips/plan"
    ]["post"]["responses"]

    for status in ["422", "500"]:

        assert status in responses

        response_schema = responses[status][
            "content"
        ]["application/json"]["schema"]

        assert response_schema["$ref"].endswith(
            "/ErrorResponse"
        )
