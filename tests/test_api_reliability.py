
from unittest.mock import patch

import pytest

from fastapi.testclient import TestClient
from backend.main import app, application


@pytest.fixture(scope="module")
def client():
    with TestClient(
        application,
        raise_server_exceptions=False
    ) as test_client:
        yield test_client


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]
)
def test_allowed_cors_origins(client, origin):

    response = client.options(
        "/trips/plan",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type"
        }
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == origin


def test_disallowed_cors_origin(client):

    response = client.options(
        "/trips/plan",
        headers={
            "Origin": "https://unknown-example.com",
            "Access-Control-Request-Method": "POST"
        }
    )

    assert response.status_code == 400

    assert "access-control-allow-origin" not in (
        response.headers
    )


def test_cors_actual_response(client):

    response = client.get(
        "/health",
        headers={
            "Origin": "http://localhost:5173"
        }
    )

    assert response.status_code == 200

    assert response.headers[
        "access-control-allow-origin"
    ] == "http://localhost:5173"


def test_validation_error_format(client):

    response = client.post(
        "/recommendations",
        json={
            "interests": "beach",
            "budget": -100,
            "days": 0
        }
    )

    assert response.status_code == 422

    data = response.json()

    assert data["error"] == "validation_error"

    fields = {
        error["field"]
        for error in data["detail"]
    }

    assert "body.budget" in fields
    assert "body.days" in fields


def test_missing_request_fields(client):

    response = client.post(
        "/trips/plan",
        json={}
    )

    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_malformed_json(client):

    response = client.post(
        "/recommendations",
        content='{"interests":',
        headers={
            "Content-Type": "application/json"
        }
    )

    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_not_found_error_format(client):

    response = client.get("/unknown-endpoint")

    assert response.status_code == 404

    assert response.json() == {
        "error": "http_error",
        "detail": "Not Found"
    }


def test_method_not_allowed(client):

    response = client.get("/trips/plan")

    assert response.status_code == 405
    assert response.json()["error"] == "http_error"
    assert "POST" in response.headers["allow"]


def test_service_validation_error(client):

    with patch.object(
        app.state.trip_planner.budget_estimator,
        "estimate",
        side_effect=ValueError("Invalid destination")
    ):

        response = client.post(
            "/budget/estimate",
            json={
                "destination": "Unknown City",
                "days": 3
            }
        )

    assert response.status_code == 422

    assert response.json() == {
        "error": "http_error",
        "detail": "Invalid destination"
    }


def test_unexpected_server_error(client):

    with patch.object(
        app.state.trip_planner.recommender,
        "recommend",
        side_effect=RuntimeError(
            "Private internal error details"
        )
    ):

        response = client.post(
            "/recommendations",
            json={
                "interests": "beach",
                "budget": 10000,
                "days": 3
            }
        )

    assert response.status_code == 500

    assert response.json() == {
        "error": "internal_server_error",
        "detail": "An unexpected server error occurred."
    }

    assert "Private internal error details" not in (
        response.text
    )


def test_health_after_failed_request(client):

    client.post("/trips/plan", json={})

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_cors_on_unexpected_server_error(client):

    with patch.object(
        app.state.trip_planner.recommender,
        "recommend",
        side_effect=RuntimeError("Internal failure")
    ):

        response = client.post(
            "/recommendations",
            json={
                "interests": "beach",
                "budget": 10000,
                "days": 3
            },
            headers={
                "Origin": "http://localhost:5173"
            }
        )

    assert response.status_code == 500

    assert response.headers[
        "access-control-allow-origin"
    ] == "http://localhost:5173"

    assert response.json()["error"] == (
        "internal_server_error"
    )
