
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


RECOMMENDATION_REQUEST = {
    "interests": "history heritage architecture",
    "budget": 15000,
    "days": 3,
    "top_n": 5
}


def test_destination_catalog(client):

    response = client.get("/destinations")

    assert response.status_code == 200

    data = response.json()

    assert data["result_count"] == 20
    assert len(data["destinations"]) == 20
    assert data["currency"] == "INR"


def test_destination_catalog_fields(client):

    data = client.get("/destinations").json()

    for destination in data["destinations"]:
        assert destination["destination"]
        assert destination["daily_budget"] > 0
        assert destination["ideal_days"] > 0
        assert isinstance(destination["has_osm_data"], bool)


def test_valid_recommendation(client):

    response = client.post(
        "/recommendations",
        json=RECOMMENDATION_REQUEST
    )

    assert response.status_code == 200

    data = response.json()

    assert 0 < data["result_count"] <= 5
    assert data["result_count"] == len(
        data["recommendations"]
    )


def test_recommendation_budget_compliance(client):

    response = client.post(
        "/recommendations",
        json=RECOMMENDATION_REQUEST
    )

    assert response.status_code == 200

    for item in response.json()["recommendations"]:
        assert item["estimated_trip_cost"] <= 15000


def test_recommendation_ranking(client):

    response = client.post(
        "/recommendations",
        json=RECOMMENDATION_REQUEST
    )

    assert response.status_code == 200

    scores = [
        item["final_score"]
        for item in response.json()["recommendations"]
    ]

    assert scores == sorted(scores, reverse=True)


@pytest.mark.parametrize(
    "overrides",
    [
        {"budget": -100},
        {"days": 0},
        {"interests": ""},
        {"top_n": 0},
        {"unknown_field": True}
    ]
)
def test_invalid_recommendation(client, overrides):

    response = client.post(
        "/recommendations",
        json={**RECOMMENDATION_REQUEST, **overrides}
    )

    assert response.status_code == 422


def test_no_affordable_destinations(client):

    response = client.post(
        "/recommendations",
        json={
            **RECOMMENDATION_REQUEST,
            "budget": 1
        }
    )

    assert response.status_code == 200
    assert response.json()["recommendations"] == []
    assert response.json()["result_count"] == 0
