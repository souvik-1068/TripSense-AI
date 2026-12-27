
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest


SCRIPTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "scripts"
)

sys.path.insert(0, str(SCRIPTS_DIR))

import collect_osm_v2 as collector


def make_payload(elements):
    return {
        "retrieved_at": "2026-12-26T00:00:00+00:00",
        "data": {
            "elements": elements,
        },
    }


def make_node(osm_id=1):
    return {
        "type": "node",
        "id": osm_id,
        "lat": 19.8135,
        "lon": 85.8312,
        "tags": {
            "name": "Example Restaurant",
            "amenity": "restaurant",
        },
    }


def test_query_contains_coordinates():
    query = collector.build_query(
        19.8135,
        85.8312,
        5000,
    )

    assert "around:5000,19.8135,85.8312" in query
    assert "out center;" in query


def test_fingerprint_is_deterministic():
    query = "example query"

    assert (
        collector.query_fingerprint(query)
        == collector.query_fingerprint(query)
    )


def test_radius_changes_fingerprint():
    query_a = collector.build_query(
        19.8135, 85.8312, 5000
    )

    query_b = collector.build_query(
        19.8135, 85.8312, 10000
    )

    assert (
        collector.query_fingerprint(query_a)
        != collector.query_fingerprint(query_b)
    )


def test_extract_restaurant():
    records, skipped = collector.extract_places(
        "Puri",
        make_payload([make_node()]),
    )

    assert len(records) == 1
    assert records[0]["place_id"] == "node_1"
    assert records[0]["category"] == "restaurant"
    assert records[0]["destination"] == "Puri"
    assert sum(skipped.values()) == 0


def test_extract_way_center():
    element = {
        "type": "way",
        "id": 2,
        "center": {
            "lat": 19.8,
            "lon": 85.8,
        },
        "tags": {
            "tourism": "hotel",
            "name": "Example Hotel",
        },
    }

    records, _ = collector.extract_places(
        "Puri",
        make_payload([element]),
    )

    assert len(records) == 1
    assert records[0]["place_id"] == "way_2"
    assert records[0]["latitude"] == 19.8


def test_extract_relation():
    element = {
        "type": "relation",
        "id": 3,
        "center": {
            "lat": 19.8,
            "lon": 85.8,
        },
        "tags": {
            "historic": "fort",
        },
    }

    records, _ = collector.extract_places(
        "Puri",
        make_payload([element]),
    )

    assert len(records) == 1
    assert records[0]["place_id"] == "relation_3"


def test_duplicate_objects_removed():
    node = make_node()

    records, skipped = collector.extract_places(
        "Puri",
        make_payload([node, node]),
    )

    assert len(records) == 1
    assert skipped["duplicate"] == 1


def test_invalid_coordinates_removed():
    node = make_node()
    node["lat"] = 100

    records, skipped = collector.extract_places(
        "Puri",
        make_payload([node]),
    )

    assert not records
    assert skipped["invalid_coordinates"] == 1


def test_missing_coordinates_removed():
    node = make_node()
    del node["lat"]

    records, skipped = collector.extract_places(
        "Puri",
        make_payload([node]),
    )

    assert not records
    assert skipped["invalid_coordinates"] == 1


def test_unsupported_category_removed():
    node = make_node()
    node["tags"] = {"amenity": "school"}

    records, skipped = collector.extract_places(
        "Puri",
        make_payload([node]),
    )

    assert not records
    assert skipped["unsupported_category"] == 1


def test_supported_category_priority():
    tags = {
        "amenity": "school",
        "tourism": "attraction",
    }

    assert (
        collector.extract_category(tags)
        == "attraction"
    )


def test_missing_name_preserved():
    node = make_node()
    del node["tags"]["name"]

    records, _ = collector.extract_places(
        "Puri",
        make_payload([node]),
    )

    assert len(records) == 1
    assert records[0]["name"] is None


def test_invalid_response_rejected():
    with pytest.raises(ValueError):
        collector.validate_response({})


def test_partial_response_rejected():
    with pytest.raises(RuntimeError):
        collector.validate_response({
            "elements": [],
            "remark": "Query timed out",
        })


def test_cache_roundtrip(tmp_path):
    query = collector.build_query(
        19.8135, 85.8312, 5000
    )

    payload = {
        "query": query,
        "query_version": collector.QUERY_VERSION,
        "retrieved_at": collector.utc_now(),
        "data": {"elements": []},
    }

    path = tmp_path / "cache.json"

    collector.write_json_atomic(
        path,
        payload,
    )

    assert collector.load_cache(path, query) == payload


def test_corrupt_cache_rejected(tmp_path):
    path = tmp_path / "cache.json"

    path.write_text(
        "invalid json",
        encoding="utf-8",
    )

    assert collector.load_cache(path, "query") is None


def test_cache_only_prevents_network(
    tmp_path,
    monkeypatch,
):
    monkeypatch.setattr(
        collector,
        "CACHE_DIR",
        tmp_path,
    )

    client = Mock()

    with pytest.raises(RuntimeError):
        collector.fetch_places(
            client,
            "Puri",
            19.8135,
            85.8312,
            5000,
            cache_only=True,
        )

    client.request.assert_not_called()


def test_successful_network_response():
    session = Mock()

    response = Mock()
    response.status_code = 200
    response.json.return_value = {
        "elements": [],
    }

    session.post.return_value = response

    client = collector.OverpassClient(session)

    result = client.request("example query")

    assert result == {"elements": []}
    assert session.post.call_count == 1


def test_retry_after_temporary_failure(monkeypatch):
    monkeypatch.setattr(
        collector.time,
        "sleep",
        lambda seconds: None,
    )

    session = Mock()

    failed = Mock()
    failed.status_code = 429
    failed.headers = {"Retry-After": "60"}

    successful = Mock()
    successful.status_code = 200
    successful.json.return_value = {
        "elements": [],
    }

    session.post.side_effect = [
        failed,
        successful,
    ]

    client = collector.OverpassClient(session)

    result = client.request("example query")

    assert result == {"elements": []}
    assert session.post.call_count == 2
