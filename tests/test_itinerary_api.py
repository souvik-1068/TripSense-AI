
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


ITINERARY_REQUEST = {
    "destination": "Jaipur",
    "latitude": 26.9124,
    "longitude": 75.7873,
    "interests": "history heritage architecture",
    "days": 2,
    "daily_hours": 8,
    "transport_mode": "taxi",
    "max_attractions_per_day": 3,
    "candidate_limit": 20
}


def test_generate_itinerary(client):

    response = client.post(
        "/itinerary/generate",
        json=ITINERARY_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] in {"success", "partial"}
    assert data["summary"]["scheduled_count"] > 0
    assert len(data["daily_schedules"]) == 2


def test_daily_constraints(client):

    response = client.post(
        "/itinerary/generate",
        json=ITINERARY_REQUEST
    )

    assert response.status_code == 200

    for day in response.json()["daily_schedules"]:

        assert day["total_minutes"] <= 480
        assert day["attraction_count"] <= 3

        assert day["total_minutes"] == (
            day["visit_minutes"]
            + day["travel_minutes"]
            + day["break_minutes"]
        )


def test_no_duplicate_attractions(client):

    response = client.post(
        "/itinerary/generate",
        json=ITINERARY_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    place_ids = [
        event["place_id"]
        for day in data["daily_schedules"]
        for event in day["timeline"]
        if event["event_type"] == "visit"
    ]

    assert len(place_ids) == len(set(place_ids))

    assert len(place_ids) == (
        data["summary"]["scheduled_count"]
    )


def test_timeline_continuity(client):

    response = client.post(
        "/itinerary/generate",
        json=ITINERARY_REQUEST
    )

    assert response.status_code == 200

    for day in response.json()["daily_schedules"]:

        timeline = day["timeline"]

        for previous, current in zip(
            timeline, timeline[1:]
        ):
            assert previous["end_time"] == (
                current["start_time"]
            )


def test_itinerary_methodology(client):

    response = client.post(
        "/itinerary/generate",
        json=ITINERARY_REQUEST
    )

    assert response.status_code == 200

    methodology = response.json()["methodology"]

    assert methodology["route_algorithm"] == (
        "nearest_neighbor_2opt"
    )

    assert methodology["distance_type"] == "great_circle"
    assert methodology["optimality_guaranteed"] is False


def test_unsupported_destination(client):

    response = client.post(
        "/itinerary/generate",
        json={
            **ITINERARY_REQUEST,
            "destination": "Unknown City"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "unsupported_destination"
    assert data["coverage"]["coverage_available"] is False
    assert data["summary"]["scheduled_count"] == 0


def test_no_matching_attractions(client):

    response = client.post(
        "/itinerary/generate",
        json={
            **ITINERARY_REQUEST,
            "interests": "zzzxxyyqqq",
            "require_text_match": True
        }
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "no_matching_attractions"
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 0},
        {"latitude": 100},
        {"daily_hours": 17},
        {"max_attractions_per_day": 9},
        {"start_time": "25:00"},
        {"candidate_limit": 201},
        {"start_time": "20:00", "daily_hours": 8}
    ]
)
def test_invalid_itinerary_request(client, overrides):

    response = client.post(
        "/itinerary/generate",
        json={**ITINERARY_REQUEST, **overrides}
    )

    assert response.status_code == 422
