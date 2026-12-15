
import pytest

from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["message"] == (
        "Welcome to TripSense AI API"
    )


def test_health_endpoint(client):

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_swagger_documentation(client):

    response = client.get("/docs")

    assert response.status_code == 200


def test_openapi_schema(client):

    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == (
        "TripSense AI API"
    )


def test_unknown_endpoint(client):

    response = client.get("/unknown-endpoint")

    assert response.status_code == 404
