
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


PLACE_REQUEST = {
    "destination": "Goa",
    "latitude": 15.5439,
    "longitude": 73.7553,
    "radius_km": 5,
    "top_n": 5,
    "include_nightlife": True
}


def test_place_recommendations(client):

    response = client.post(
        "/places/recommend",
        json=PLACE_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["coverage_available"] is True
    assert len(data["restaurants"]) <= 5
    assert len(data["cafes"]) <= 5
    assert len(data["nightlife"]) <= 5
    assert data["distance_type"] == "great_circle"


def test_place_radius_compliance(client):

    response = client.post(
        "/places/recommend",
        json=PLACE_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    places = (
        data["restaurants"]
        + data["cafes"]
        + data["nightlife"]
    )

    assert len(places) > 0

    for place in places:
        assert place["distance_km"] <= 5 + 1e-6


def test_nightlife_disabled(client):

    response = client.post(
        "/places/recommend",
        json={
            **PLACE_REQUEST,
            "include_nightlife": False
        }
    )

    assert response.status_code == 200
    assert response.json()["nightlife"] == []
    assert response.json()["nightlife_requested"] is False


def test_unsupported_destination(client):

    response = client.post(
        "/places/recommend",
        json={
            **PLACE_REQUEST,
            "destination": "Unknown City"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["coverage_available"] is False
    assert data["restaurants"] == []
    assert data["cafes"] == []
    assert data["nightlife"] == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"latitude": 91},
        {"longitude": 181},
        {"radius_km": 0},
        {"top_n": 0},
        {"destination": ""}
    ]
)
def test_invalid_place_requests(client, overrides):

    response = client.post(
        "/places/recommend",
        json={**PLACE_REQUEST, **overrides}
    )

    assert response.status_code == 422
