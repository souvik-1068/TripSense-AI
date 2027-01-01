import json
import os

from datetime import datetime, timezone
from unittest.mock import Mock

import pytest

from backend.database.repository_v2 import (
    TripRepositoryV2,
)

from backend.database.spatial.schemas import (
    SpatialPlace,
)

from services.database_discovery import (
    DatabaseDiscoveryService,
)


@pytest.fixture
def sample_place():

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


@pytest.fixture
def mapped_result(sample_place):

    return {

        "destination": {
            "destination_id": 21,
            "destination": "Delhi",
            "has_osm_data": True,
        },

        "area": {
            "latitude": 28.6139,
            "longitude": 77.209,
            "radius_m": 5000,
        },

        "radius_m": 5000.0,

        "places": [
            sample_place
        ],
    }


@pytest.fixture
def repository():

    return Mock(
        spec=TripRepositoryV2
    )


@pytest.fixture
def service(repository):

    return DatabaseDiscoveryService(
        repository=repository
    )


def test_repository_initialization_is_lazy(
    monkeypatch,
):

    engine_factory = Mock()

    monkeypatch.setattr(
        "backend.database.repository_v2.get_engine",
        engine_factory,
    )

    TripRepositoryV2()

    engine_factory.assert_not_called()


@pytest.mark.parametrize(
    "destination",
    [
        None,
        "",
        " ",
        123,
        True,
    ],
)
def test_invalid_destination(destination):

    repository = TripRepositoryV2()

    with pytest.raises(ValueError):

        repository.get_destination(
            destination
        )


def test_invalid_search_limit():

    repository = TripRepositoryV2()

    with pytest.raises(ValueError):

        repository.search_destination(
            "Delhi",
            limit=0,
        )


def test_successful_discovery(
    repository,
    service,
    mapped_result,
):

    repository.search_destination.return_value = (
        mapped_result
    )

    result = service.discover(
        "Delhi",
        limit=5,
    )

    assert result["status"] == "success"

    assert result["result_count"] == 1

    assert result["destination_id"] == 21

    assert result["has_osm_data"] is True

    assert result["source"] == (
        "postgresql_postgis"
    )

    assert result["places"][0]["name"] == (
        "Sample Restaurant"
    )


def test_parameter_forwarding(
    repository,
    service,
    mapped_result,
):

    repository.search_destination.return_value = (
        mapped_result
    )

    service.discover(
        "Delhi",
        categories=["restaurant"],
        radius_m=3000,
        limit=10,
        named_only=False,
    )

    repository.search_destination.assert_called_once_with(
        "Delhi",
        categories=["restaurant"],
        radius_m=3000,
        limit=10,
        named_only=False,
    )


def test_no_matching_places(
    repository,
    service,
    mapped_result,
):

    mapped_result["places"] = []

    repository.search_destination.return_value = (
        mapped_result
    )

    result = service.discover("Delhi")

    assert result["status"] == "no_results"

    assert result["has_osm_data"] is True

    assert result["result_count"] == 0


def test_unknown_destination(
    repository,
    service,
):

    repository.search_destination.return_value = None

    result = service.discover(
        "Unknown Destination"
    )

    assert result["status"] == (
        "unknown_destination"
    )

    assert result["destination_id"] is None

    assert result["result_count"] == 0

    assert result["places"] == []


def test_unmapped_destination(
    repository,
    service,
):

    repository.search_destination.return_value = {

        "destination": {
            "destination_id": 90,
            "destination": "Sample Destination",
            "has_osm_data": False,
        },

        "area": None,

        "radius_m": None,

        "places": [],
    }

    result = service.discover(
        "Sample Destination"
    )

    assert result["status"] == (
        "unmapped_destination"
    )

    assert result["has_osm_data"] is False

    assert result["search_origin"] is None

    assert result["radius_m"] is None


def test_json_serialization(
    repository,
    service,
    mapped_result,
):

    repository.search_destination.return_value = (
        mapped_result
    )

    result = service.discover("Delhi")

    serialized = json.dumps(
        result,
        allow_nan=False,
    )

    restored = json.loads(serialized)

    assert restored["places"][0]["distance_km"] == (
        pytest.approx(0.125)
    )

    assert restored["places"][0]["retrieved_at"] == (
        "2027-01-01T00:00:00+00:00"
    )


def test_database_failure_propagates(
    repository,
    service,
):

    repository.search_destination.side_effect = (
        RuntimeError("Database unavailable")
    )

    with pytest.raises(
        RuntimeError,
        match="Database unavailable",
    ):

        service.discover("Delhi")


@pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)
def test_live_destination_catalog():

    repository = TripRepositoryV2()

    destinations = (
        repository.list_destinations()
    )

    assert len(destinations) == 100

    assert sum(
        bool(item["has_osm_data"])
        for item in destinations
    ) == 25


@pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)
def test_live_destination_lookup():

    repository = TripRepositoryV2()

    result = repository.get_destination(
        "  delhi  "
    )

    assert result["destination"] == "Delhi"

    assert result["has_osm_data"] is True

    features = repository.get_destination_features(
        result["destination_id"]
    )

    assert features is not None


@pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)
def test_live_discovery_service():

    service = DatabaseDiscoveryService()

    result = service.discover(
        "Delhi",
        categories=["restaurant"],
        radius_m=5000,
        limit=5,
    )

    assert result["status"] == "success"

    assert result["result_count"] == 5

    assert all(
        place["category"] == "restaurant"
        for place in result["places"]
    )

    json.dumps(
        result,
        allow_nan=False,
    )


@pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)
def test_live_unmapped_destination():

    repository = TripRepositoryV2()

    service = DatabaseDiscoveryService(
        repository=repository
    )

    destination = next(
        item["destination"]
        for item in repository.list_destinations()
        if not item["has_osm_data"]
    )

    result = service.discover(
        destination
    )

    assert result["status"] == (
        "unmapped_destination"
    )

    assert result["result_count"] == 0