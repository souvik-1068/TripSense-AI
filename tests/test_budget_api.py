
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


BUDGET_REQUEST = {
    "destination": "Goa",
    "days": 4,
    "travelers": 2,
    "travel_style": "budget",
    "transport_mode": "scooty",
    "nightlife_outings": 1,
    "intercity_cost": 0,
    "buffer_percent": 10,
    "total_budget": 20000
}


def test_valid_budget_estimation(client):

    response = client.post(
        "/budget/estimate",
        json=BUDGET_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_cost"] == pytest.approx(14960)
    assert data["cost_per_person"] == pytest.approx(7480)
    assert data["remaining_budget"] == pytest.approx(5040)
    assert data["within_budget"] is True
    assert data["currency"] == "INR"


def test_budget_breakdown_consistency(client):

    response = client.post(
        "/budget/estimate",
        json=BUDGET_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert sum(
        data["breakdown"].values()
    ) == pytest.approx(data["subtotal"])

    assert (
        data["subtotal"] + data["buffer_cost"]
    ) == pytest.approx(data["total_cost"])


def test_insufficient_budget(client):

    response = client.post(
        "/budget/estimate",
        json={
            **BUDGET_REQUEST,
            "total_budget": 5000
        }
    )

    assert response.status_code == 200
    assert response.json()["within_budget"] is False


def test_optional_budget(client):

    response = client.post(
        "/budget/estimate",
        json={
            **BUDGET_REQUEST,
            "total_budget": None
        }
    )

    assert response.status_code == 200
    assert response.json()["within_budget"] is None
    assert response.json()["remaining_budget"] is None


def test_unsupported_destination(client):

    response = client.post(
        "/budget/estimate",
        json={
            **BUDGET_REQUEST,
            "destination": "Unknown City"
        }
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"days": 0},
        {"travelers": 0},
        {"transport_mode": "walking"},
        {"travel_style": "invalid"},
        {"buffer_percent": -1},
        {"nightlife_outings": 5}
    ]
)
def test_invalid_budget_request(client, overrides):

    response = client.post(
        "/budget/estimate",
        json={**BUDGET_REQUEST, **overrides}
    )

    assert response.status_code == 422
