from datetime import datetime, timezone
from unittest.mock import Mock

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from sqlalchemy.exc import (
    OperationalError,
    InterfaceError,
    TimeoutError as DatabaseTimeoutError,
)

from backend.api_v2 import (
    router,
    get_repository,
)

from backend.database.repository_v2 import (
    TripRepositoryV2,
)

from backend.database.spatial.schemas import (
    SpatialPlace,
)


@pytest.fixture
def repository():

    return Mock(
        spec=TripRepositoryV2
    )


@pytest.fixture
def client(repository):

    app = FastAPI()

    app.include_router(router)

    app.dependency_overrides[
        get_repository
    ] = lambda: repository

    with TestClient(app) as test_client:

        yield test_client


@pytest.fixture
def destination():

    return {
        "destination_id": 21,
        "destination": "Delhi",
        "state": "Delhi",
        "category": "city",
        "interests": "culture history food",
        "daily_budget": 2000,
        "ideal_days": 3,
        "best_season": "winter",
        "has_osm_data": True,
    }


@pytest.fixture
def place():

    return SpatialPlace(
        place_id=1,
        osm_type="node",
        osm_id=12345,
        name="Sample Restaurant",
        category="restaurant",
        latitude=28.614,
        longitude=77.210,
        cuisine=None,
        opening_hours=None,
        website=None,
        source="openstreetmap",
        retrieved_at=datetime(
            2027,
            1,
            1,
            tzinfo=timezone.utc,
        ),
        distance_m=125.0,
    )


# ==================================================
# HEALTH TESTS
# ==================================================

def test_database_health(
    client,
    repository,
):

    repository.is_ready.return_value = True

    response = client.get(
        "/v2/database/health"
    )

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy",
        "source": "postgresql_postgis",
    }


def test_database_not_ready(
    client,
    repository,
):

    repository.is_ready.return_value = False

    response = client.get(
        "/v2/database/health"
    )

    assert response.status_code == 503


@pytest.mark.parametrize(
    "error",
    [
        OperationalError(
            None,
            None,
            Exception("Private connection details"),
        ),

        InterfaceError(
            None,
            None,
            Exception("Private connection details"),
        ),

        DatabaseTimeoutError(
            "Private connection details"
        ),
    ],
)
def test_database_connection_failures(
    client,
    repository,
    error,
):

    repository.is_ready.side_effect = error

    response = client.get(
        "/v2/database/health"
    )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Database temporarily unavailable."
    )

    assert (
        "Private connection details"
        not in response.text
    )


# ==================================================
# CATALOG TESTS
# ==================================================

def test_destination_catalog(
    client,
    repository,
    destination,
):

    repository.list_destinations.return_value = [
        destination
    ]

    response = client.get(
        "/v2/destinations"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["count"] == 1

    assert result["destinations"][0][
        "destination"
    ] == "Delhi"


def test_destination_details(
    client,
    repository,
    destination,
):

    repository.get_destination.return_value = (
        destination
    )

    response = client.get(
        "/v2/destinations/Delhi"
    )

    assert response.status_code == 200

    assert response.json()[
        "destination_id"
    ] == 21

    repository.get_destination.assert_called_once_with(
        "Delhi"
    )


def test_unknown_destination(
    client,
    repository,
):

    repository.get_destination.return_value = None

    response = client.get(
        "/v2/destinations/Unknown"
    )

    assert response.status_code == 404


def test_destination_features(
    client,
    repository,
    destination,
):

    repository.get_destination.return_value = (
        destination
    )

    repository.get_destination_features.return_value = {
        "destination_id": 21,
        "total_places": 8357,
        "food_count": 2571,
    }

    response = client.get(
        "/v2/destinations/Delhi/features"
    )

    assert response.status_code == 200

    assert response.json()["features"][
        "total_places"
    ] == 8357


def test_missing_destination_features(
    client,
    repository,
    destination,
):

    repository.get_destination.return_value = (
        destination
    )

    repository.get_destination_features.return_value = (
        None
    )

    response = client.get(
        "/v2/destinations/Delhi/features"
    )

    assert response.status_code == 404


# ==================================================
# DISCOVERY TESTS
# ==================================================

def test_successful_discovery(
    client,
    repository,
    destination,
    place,
):

    repository.search_destination.return_value = {

        "destination": destination,

        "area": {
            "latitude": 28.6139,
            "longitude": 77.209,
        },

        "radius_m": 5000.0,

        "places": [place],
    }

    response = client.post(
        "/v2/places/discover",
        json={
            "destination": "Delhi",
            "categories": ["restaurant"],
            "limit": 5,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["status"] == "success"

    assert result["result_count"] == 1

    assert result["places"][0]["category"] == (
        "restaurant"
    )

    assert result["places"][0][
        "distance_km"
    ] == pytest.approx(0.125)


def test_discovery_unknown_destination(
    client,
    repository,
):

    repository.search_destination.return_value = None

    response = client.post(
        "/v2/places/discover",
        json={
            "destination": "Unknown"
        },
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "unknown_destination"
    )


def test_discovery_unmapped_destination(
    client,
    repository,
    destination,
):

    destination["has_osm_data"] = False

    repository.search_destination.return_value = {
        "destination": destination,
        "area": None,
        "radius_m": None,
        "places": [],
    }

    response = client.post(
        "/v2/places/discover",
        json={
            "destination": "Delhi"
        },
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "unmapped_destination"
    )


def test_discovery_no_matching_places(
    client,
    repository,
    destination,
):

    repository.search_destination.return_value = {
        "destination": destination,

        "area": {
            "latitude": 28.6139,
            "longitude": 77.209,
        },

        "radius_m": 5000.0,

        "places": [],
    }

    response = client.post(
        "/v2/places/discover",
        json={
            "destination": "Delhi"
        },
    )

    assert response.status_code == 200

    assert response.json()["status"] == (
        "no_results"
    )


# ==================================================
# REQUEST VALIDATION
# ==================================================

@pytest.mark.parametrize(
    "payload",
    [
        {},

        {"destination": ""},

        {"destination": "   "},

        {"destination": 123},

        {
            "destination": "Delhi",
            "radius_m": -1,
        },

        {
            "destination": "Delhi",
            "radius_m": 100001,
        },

        {
            "destination": "Delhi",
            "limit": 0,
        },

        {
            "destination": "Delhi",
            "limit": 101,
        },

        {
            "destination": "Delhi",
            "limit": True,
        },

        {
            "destination": "Delhi",
            "categories": [],
        },

        {
            "destination": "Delhi",
            "categories": [""],
        },

        {
            "destination": "Delhi",
            "named_only": "yes",
        },

        {
            "destination": "Delhi",
            "unexpected": True,
        },
    ],
)
def test_invalid_discovery_requests(
    client,
    repository,
    payload,
):

    response = client.post(
        "/v2/places/discover",
        json=payload,
    )

    assert response.status_code == 422

    repository.search_destination.assert_not_called()


# ==================================================
# NEARBY SEARCH TESTS
# ==================================================

def test_nearby_search(
    client,
    repository,
    place,
):

    repository.search_nearby.return_value = [
        place
    ]

    response = client.post(
        "/v2/places/nearby",
        json={
            "latitude": 28.6139,
            "longitude": 77.209,
            "radius_m": 5000,
            "limit": 5,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["result_count"] == 1

    assert result["places"][0][
        "distance_m"
    ] == 125.0

    repository.search_nearby.assert_called_once_with(
        28.6139,
        77.209,
        5000.0,
        categories=None,
        limit=5,
        named_only=True,
        destination_id=None,
    )


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (91, 0),
        (-91, 0),
        (0, 181),
        (0, -181),
        (True, 77),
    ],
)
def test_invalid_nearby_coordinates(
    client,
    repository,
    latitude,
    longitude,
):

    response = client.post(
        "/v2/places/nearby",
        json={
            "latitude": latitude,
            "longitude": longitude,
        },
    )

    assert response.status_code == 422

    repository.search_nearby.assert_not_called()


def test_empty_nearby_results(
    client,
    repository,
):

    repository.search_nearby.return_value = []

    response = client.post(
        "/v2/places/nearby",
        json={
            "latitude": 0,
            "longitude": 0,
        },
    )

    assert response.status_code == 200

    assert response.json()["result_count"] == 0

    assert response.json()["places"] == []