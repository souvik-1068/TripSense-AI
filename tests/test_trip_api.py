
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


TRIP_REQUEST = {
    "interests": "beach nature sightseeing",
    "total_budget": 20000,
    "days": 4,
    "travelers": 2,
    "travel_style": "budget",
    "transport_mode": "scooty",
    "nightlife_outings": 1,
    "top_n": 5,
    "affordable_only": True
}


def test_plan_trip(client):

    response = client.post(
        "/trips/plan",
        json=TRIP_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["currency"] == "INR"
    assert data["travelers"] == 2
    assert 0 < len(data["recommendations"]) <= 5


def test_affordable_trip_recommendations(client):

    response = client.post(
        "/trips/plan",
        json=TRIP_REQUEST
    )

    assert response.status_code == 200

    for item in response.json()["recommendations"]:

        assert item["within_budget"] is True
        assert item["estimated_cost"] <= 20000
        assert item["remaining_budget"] >= 0


def test_trip_cost_consistency(client):

    response = client.post(
        "/trips/plan",
        json=TRIP_REQUEST
    )

    assert response.status_code == 200

    for item in response.json()["recommendations"]:

        assert item["cost_per_person"] == pytest.approx(
            item["estimated_cost"] / 2,
            abs=0.01
        )


def test_estimation_method(client):

    response = client.post(
        "/trips/plan",
        json=TRIP_REQUEST
    )

    assert response.status_code == 200

    for item in response.json()["recommendations"]:

        assert item["estimation_method"] in {
            "detailed", "basic"
        }

        if item["estimation_method"] == "detailed":
            assert item["budget_breakdown"] is not None

        else:
            assert item["budget_breakdown"] is None


def test_no_affordable_trips(client):

    response = client.post(
        "/trips/plan",
        json={
            **TRIP_REQUEST,
            "total_budget": 1
        }
    )

    assert response.status_code == 200
    assert response.json()["recommendations"] == []


def test_allow_unaffordable_trips(client):

    response = client.post(
        "/trips/plan",
        json={
            **TRIP_REQUEST,
            "total_budget": 1,
            "affordable_only": False
        }
    )

    assert response.status_code == 200

    recommendations = response.json()["recommendations"]

    assert len(recommendations) > 0

    assert all(
        item["within_budget"] is False
        for item in recommendations
    )


@pytest.mark.parametrize(
    "overrides",
    [
        {"total_budget": -100},
        {"days": 0},
        {"travelers": 0},
        {"interests": ""},
        {"transport_mode": "walking"},
        {"nightlife_outings": 5}
    ]
)
def test_invalid_trip_requests(client, overrides):

    response = client.post(
        "/trips/plan",
        json={**TRIP_REQUEST, **overrides}
    )

    assert response.status_code == 422
