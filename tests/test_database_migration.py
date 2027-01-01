
import numpy as np
import pandas as pd
import pytest

from backend.database.migration.converters import (
    to_text,
    to_int,
    to_float,
    to_bool,
    to_datetime,
    to_geography,
    parse_osm_identity,
)


@pytest.mark.parametrize(
    "value",
    [None, np.nan, pd.NA],
)
def test_missing_values(value):

    assert to_text(value) is None
    assert to_int(value) is None
    assert to_float(value) is None
    assert to_bool(value) is None
    assert to_datetime(value) is None


@pytest.mark.parametrize(
    "value, expected",
    [
        (100, 100),
        (100.0, 100),
        ("100", 100),
        (np.int64(100), 100),
        ("9007199254740993", 9007199254740993),
    ],
)
def test_integer_conversion(value, expected):

    result = to_int(value)

    assert result == expected
    assert type(result) is int


@pytest.mark.parametrize(
    "value",
    [1.5, "abc", float("inf")],
)
def test_invalid_integer(value):

    with pytest.raises(ValueError):
        to_int(value)


def test_float_conversion():

    assert to_float(np.float64(2.5)) == 2.5


def test_infinite_float():

    with pytest.raises(ValueError):
        to_float(float("inf"))


@pytest.mark.parametrize(
    "value, expected",
    [
        (True, True),
        (False, False),
        ("true", True),
        ("false", False),
        (1, True),
        (0, False),
    ],
)
def test_boolean_conversion(value, expected):

    assert to_bool(value) is expected


def test_invalid_boolean():

    with pytest.raises(ValueError):
        to_bool("unknown")


def test_text_conversion():

    assert to_text("  New Delhi  ") == "New Delhi"
    assert to_text("   ") is None


def test_timestamp_conversion():

    result = to_datetime(
        "2026-12-01T12:00:00+05:30"
    )

    assert result.isoformat() == (
        "2026-12-01T06:30:00+00:00"
    )


def test_naive_timestamp_rejected():

    with pytest.raises(ValueError):
        to_datetime("2026-12-01T12:00:00")


def test_geography_coordinate_order():

    result = to_geography(
        28.6139,
        77.2090,
    )

    assert result.srid == 4326

    assert result.data == (
        "POINT(77.209 28.6139)"
    )


@pytest.mark.parametrize(
    "latitude, longitude",
    [
        (91, 77),
        (-91, 77),
        (28, 181),
        (28, -181),
        (None, 77),
    ],
)
def test_invalid_geography(
    latitude,
    longitude,
):

    with pytest.raises(ValueError):

        to_geography(
            latitude,
            longitude,
        )


@pytest.mark.parametrize(
    "value, expected",
    [
        ("node_123", ("node", 123)),
        ("way_456", ("way", 456)),
        ("relation_789", ("relation", 789)),
    ],
)
def test_osm_identity(value, expected):

    assert parse_osm_identity(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "unknown_123",
        "node_0",
        "node_-1",
        "node_abc",
        "123",
        None,
    ],
)
def test_invalid_osm_identity(value):

    with pytest.raises(ValueError):

        parse_osm_identity(value)
