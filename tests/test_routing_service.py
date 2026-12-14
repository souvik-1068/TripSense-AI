
import json

from unittest.mock import Mock, patch

import pytest
import requests

from services.routing_service import RoutingService


# ==========================================
# TEST FIXTURES
# ==========================================

@pytest.fixture
def coordinates():

    return (
        15.5439,
        73.7553,
        15.4909,
        73.8278
    )


@pytest.fixture
def mock_response():

    response = Mock()

    response.json.return_value = {
        "code": "Ok",
        "routes": [
            {
                "distance": 12500,
                "duration": 1500
            }
        ]
    }

    return response


@pytest.fixture
def mock_session(mock_response):

    session = Mock()

    session.get.return_value = mock_response

    return session


@pytest.fixture
def routing_service(mock_session):

    return RoutingService(
        session=mock_session
    )


# ==========================================
# INITIALIZATION TESTS
# ==========================================

def test_default_configuration(routing_service):

    assert routing_service.timeout == 10

    assert routing_service.cache_ttl == 3600

    assert routing_service.max_cache_size == 256


def test_custom_configuration(mock_session):

    service = RoutingService(
        base_url="https://example.com/",
        timeout=5,
        cache_ttl=60,
        max_cache_size=10,
        session=mock_session
    )

    assert service.base_url == "https://example.com"

    assert service.timeout == 5

    assert service.cache_ttl == 60

    assert service.max_cache_size == 10


def test_initial_cache_statistics(routing_service):

    stats = routing_service.cache_info()

    assert stats["cached_routes"] == 0

    assert stats["cache_hits"] == 0

    assert stats["cache_misses"] == 0

    assert stats["api_requests"] == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("base_url", None),
        ("base_url", "invalid-url"),
        ("timeout", 0),
        ("timeout", -1),
        ("timeout", True),
        ("timeout", float("nan")),
        ("cache_ttl", -1),
        ("cache_ttl", float("inf")),
        ("max_cache_size", 0),
        ("max_cache_size", 2.5),
        ("max_cache_size", True)
    ]
)
def test_invalid_configuration(
    mock_session,
    field,
    value
):

    arguments = {
        "session": mock_session,
        field: value
    }

    with pytest.raises(ValueError):

        RoutingService(**arguments)


# ==========================================
# SUCCESSFUL ROUTING TESTS
# ==========================================

def test_successful_route(
    routing_service,
    coordinates
):

    result = routing_service.get_route(
        *coordinates
    )

    assert result["status"] == "success"

    assert result["routing_available"] is True

    assert result["source"] == "OSRM"

    assert result["profile"] == "driving"

    assert result["error"] is None


def test_distance_conversion(
    routing_service,
    coordinates
):

    result = routing_service.get_route(
        *coordinates
    )

    assert result["road_distance_km"] == 12.5

    assert result["distance_km"] == 12.5

    assert result["distance_type"] == "road_network"


def test_duration_conversion(
    routing_service,
    coordinates
):

    result = routing_service.get_route(
        *coordinates
    )

    assert result[
        "driving_duration_minutes"
    ] == 25.0


def test_geographic_distance(
    routing_service,
    coordinates
):

    result = routing_service.get_route(
        *coordinates
    )

    assert result["geographic_distance_km"] > 0


def test_osrm_coordinate_order(
    routing_service,
    mock_session,
    coordinates
):

    routing_service.get_route(*coordinates)

    requested_url = (
        mock_session.get.call_args.args[0]
    )

    expected_url = (
        "https://router.project-osrm.org"
        "/route/v1/driving/"
        "73.7553,15.5439;"
        "73.8278,15.4909"
    )

    assert requested_url == expected_url


def test_request_parameters(
    routing_service,
    mock_session,
    coordinates
):

    routing_service.get_route(*coordinates)

    arguments = (
        mock_session.get.call_args.kwargs
    )

    assert arguments["params"] == {
        "overview": "false",
        "steps": "false",
        "alternatives": "false"
    }

    assert arguments["timeout"] == 10


def test_identical_coordinates(
    routing_service,
    mock_session
):

    result = routing_service.get_route(
        15.5, 73.8,
        15.5, 73.8
    )

    assert result["status"] == "success"

    assert result["distance_km"] == 0

    assert result["road_distance_km"] == 0

    assert result[
        "driving_duration_minutes"
    ] == 0

    assert result["source"] == (
        "identical_coordinates"
    )

    mock_session.get.assert_not_called()


# ==========================================
# COORDINATE VALIDATION TESTS
# ==========================================

@pytest.mark.parametrize(
    "coordinates",
    [
        (91, 0, 0, 0),
        (-91, 0, 0, 0),
        (0, 181, 0, 0),
        (0, -181, 0, 0),
        (0, 0, 91, 0),
        (0, 0, 0, 181),
        (float("nan"), 0, 0, 0),
        (0, float("inf"), 0, 0),
        (True, 0, 0, 0),
        ("15.5", 0, 0, 0),
        (None, 0, 0, 0)
    ]
)
def test_invalid_coordinates(
    routing_service,
    mock_session,
    coordinates
):

    with pytest.raises(ValueError):

        routing_service.get_route(
            *coordinates
        )

    mock_session.get.assert_not_called()


def test_invalid_cache_flag(
    routing_service,
    coordinates
):

    with pytest.raises(ValueError):

        routing_service.get_route(
            *coordinates,
            use_cache="yes"
        )


# ==========================================
# NETWORK FAILURE TESTS
# ==========================================

@pytest.mark.parametrize(
    "exception",
    [
        requests.exceptions.Timeout(
            "Simulated timeout"
        ),

        requests.exceptions.ConnectionError(
            "Simulated connection error"
        ),

        requests.exceptions.RequestException(
            "Simulated request error"
        )
    ]
)
def test_network_failure_fallback(
    routing_service,
    mock_session,
    coordinates,
    exception
):

    mock_session.get.side_effect = exception

    result = routing_service.get_route(
        *coordinates
    )

    assert result["status"] == "fallback"

    assert result["routing_available"] is False

    assert result["source"] == "Haversine"

    assert result["road_distance_km"] is None

    assert result[
        "driving_duration_minutes"
    ] is None

    assert result["distance_type"] == "great_circle"

    assert result["distance_km"] == (
        result["geographic_distance_km"]
    )

    assert result["error"] is not None


def test_http_error(
    routing_service,
    mock_response,
    coordinates
):

    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError(
            "503 Service Unavailable"
        )
    )

    result = routing_service.get_route(
        *coordinates
    )

    assert result["status"] == "fallback"

    assert result["routing_available"] is False


def test_invalid_json(
    routing_service,
    mock_response,
    coordinates
):

    mock_response.json.side_effect = ValueError(
        "Invalid JSON"
    )

    result = routing_service.get_route(
        *coordinates
    )

    assert result["status"] == "fallback"

    assert result["error"] == (
        "Invalid JSON response."
    )


# ==========================================
# RESPONSE VALIDATION TESTS
# ==========================================

@pytest.mark.parametrize(
    "payload",
    [
        None,

        [],

        {},

        {"code": "NoRoute"},

        {"code": "NoSegment"},

        {"code": "Ok"},

        {"code": "Ok", "routes": []},

        {"code": "Ok", "routes": None},

        {"code": "Ok", "routes": [None]},

        {
            "code": "Ok",
            "routes": [
                {"distance": -1, "duration": 60}
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {"distance": 1000, "duration": -1}
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {"distance": None, "duration": 60}
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {"distance": "1000", "duration": 60}
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {
                    "distance": float("nan"),
                    "duration": 60
                }
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {
                    "distance": 1000,
                    "duration": float("inf")
                }
            ]
        },

        {
            "code": "Ok",
            "routes": [
                {"distance": True, "duration": 60}
            ]
        }
    ]
)
def test_invalid_api_payload(
    routing_service,
    mock_response,
    coordinates,
    payload
):

    mock_response.json.return_value = payload

    result = routing_service.get_route(
        *coordinates
    )

    assert result["status"] == "fallback"

    assert result["routing_available"] is False

    assert result["road_distance_km"] is None

    assert result[
        "driving_duration_minutes"
    ] is None


# ==========================================
# CACHE TESTS
# ==========================================

def test_cache_hit(
    routing_service,
    mock_session,
    coordinates
):

    first = routing_service.get_route(
        *coordinates
    )

    second = routing_service.get_route(
        *coordinates
    )

    assert first["cached"] is False

    assert second["cached"] is True

    assert mock_session.get.call_count == 1


def test_cache_statistics(
    routing_service,
    coordinates
):

    routing_service.get_route(*coordinates)

    routing_service.get_route(*coordinates)

    stats = routing_service.cache_info()

    assert stats["cached_routes"] == 1

    assert stats["cache_hits"] == 1

    assert stats["cache_misses"] == 1

    assert stats["api_requests"] == 1


def test_cache_bypass(
    routing_service,
    mock_session,
    coordinates
):

    routing_service.get_route(
        *coordinates,
        use_cache=False
    )

    routing_service.get_route(
        *coordinates,
        use_cache=False
    )

    assert mock_session.get.call_count == 2

    assert len(routing_service.cache) == 0


def test_zero_cache_ttl(
    mock_session,
    coordinates
):

    service = RoutingService(
        cache_ttl=0,
        session=mock_session
    )

    service.get_route(*coordinates)

    service.get_route(*coordinates)

    assert len(service.cache) == 0

    assert mock_session.get.call_count == 2


def test_cache_expiration(
    mock_session,
    coordinates
):

    service = RoutingService(
        cache_ttl=60,
        session=mock_session
    )

    with patch(
        "services.routing_service.time.monotonic"
    ) as clock:

        clock.return_value = 100

        first = service.get_route(
            *coordinates
        )

        clock.return_value = 159

        second = service.get_route(
            *coordinates
        )

        clock.return_value = 160

        third = service.get_route(
            *coordinates
        )

    assert first["cached"] is False

    assert second["cached"] is True

    assert third["cached"] is False

    assert mock_session.get.call_count == 2


def test_cache_capacity(mock_session):

    service = RoutingService(
        max_cache_size=2,
        session=mock_session
    )

    service.get_route(0, 0, 0.01, 0)

    service.get_route(0, 0, 0.02, 0)

    service.get_route(0, 0, 0.03, 0)

    assert len(service.cache) == 2


def test_lru_eviction(mock_session):

    service = RoutingService(
        max_cache_size=2,
        session=mock_session
    )

    route_a = (0, 0, 0.01, 0)

    route_b = (0, 0, 0.02, 0)

    route_c = (0, 0, 0.03, 0)

    service.get_route(*route_a)

    service.get_route(*route_b)

    # Make A the most recently used route.
    service.get_route(*route_a)

    # Adding C should evict B.
    service.get_route(*route_c)

    key_a = service.make_cache_key(*route_a)

    key_b = service.make_cache_key(*route_b)

    key_c = service.make_cache_key(*route_c)

    assert key_a in service.cache

    assert key_b not in service.cache

    assert key_c in service.cache


def test_directional_cache(
    routing_service,
    mock_session
):

    routing_service.get_route(
        0, 0, 0.01, 0
    )

    routing_service.get_route(
        0.01, 0, 0, 0
    )

    assert mock_session.get.call_count == 2

    assert len(routing_service.cache) == 2


def test_clear_cache(
    routing_service,
    mock_session,
    coordinates
):

    routing_service.get_route(*coordinates)

    routing_service.clear_cache()

    assert len(routing_service.cache) == 0

    result = routing_service.get_route(
        *coordinates
    )

    assert result["cached"] is False

    assert mock_session.get.call_count == 2


def test_failed_routes_not_cached(
    routing_service,
    mock_session,
    coordinates
):

    mock_session.get.side_effect = (
        requests.exceptions.Timeout()
    )

    routing_service.get_route(*coordinates)

    routing_service.get_route(*coordinates)

    assert len(routing_service.cache) == 0

    assert mock_session.get.call_count == 2


def test_cached_result_isolation(
    routing_service,
    coordinates
):

    first = routing_service.get_route(
        *coordinates
    )

    first["road_distance_km"] = 999

    second = routing_service.get_route(
        *coordinates
    )

    assert second["road_distance_km"] == 12.5

    second["road_distance_km"] = 888

    third = routing_service.get_route(
        *coordinates
    )

    assert third["road_distance_km"] == 12.5


# ==========================================
# JSON SERIALIZATION TESTS
# ==========================================

def test_success_json_serialization(
    routing_service,
    coordinates
):

    result = routing_service.get_route(
        *coordinates
    )

    encoded = json.dumps(
        result,
        allow_nan=False
    )

    decoded = json.loads(encoded)

    assert decoded == result


def test_fallback_json_serialization(
    routing_service,
    mock_session,
    coordinates
):

    mock_session.get.side_effect = (
        requests.exceptions.Timeout()
    )

    result = routing_service.get_route(
        *coordinates
    )

    encoded = json.dumps(
        result,
        allow_nan=False
    )

    decoded = json.loads(encoded)

    assert decoded == result

    assert decoded["road_distance_km"] is None


def test_consistent_response_schema(
    routing_service,
    mock_session,
    coordinates
):

    success = routing_service.get_route(
        *coordinates,
        use_cache=False
    )

    mock_session.get.side_effect = (
        requests.exceptions.Timeout()
    )

    fallback = routing_service.get_route(
        *coordinates,
        use_cache=False
    )

    identical = routing_service.get_route(
        0, 0, 0, 0
    )

    assert set(success.keys()) == (
        set(fallback.keys())
    )

    assert set(success.keys()) == (
        set(identical.keys())
    )
