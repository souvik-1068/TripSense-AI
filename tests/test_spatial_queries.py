
from datetime import datetime, timezone

import pytest

from backend.database.spatial.validators import (
    validate_coordinates,
    validate_radius,
    validate_limit,
    validate_destination_id,
    validate_categories,
)

from backend.database.spatial.schemas import (
    SpatialPlace,
    CategoryCount,
    SpatialSummary,
)

from backend.database.spatial.queries import (
    build_filters,
    build_statement,
)


# ==========================================================
# COORDINATE VALIDATION
# ==========================================================

@pytest.mark.parametrize(
    "latitude,longitude",
    [
        (0, 0),
        (90, 180),
        (-90, -180),
        (28.6139, 77.2090),
        (19.0760, 72.8777),
    ],
)
def test_valid_coordinates(latitude, longitude):

    assert validate_coordinates(
        latitude,
        longitude,
    ) == (latitude, longitude)


@pytest.mark.parametrize(
    "latitude,longitude",
    [
        (91, 0),
        (-91, 0),
        (0, 181),
        (0, -181),
        (float("nan"), 0),
        (0, float("inf")),
        (None, 0),
        ("invalid", 0),
        (True, 0),
    ],
)
def test_invalid_coordinates(latitude, longitude):

    with pytest.raises(ValueError):

        validate_coordinates(
            latitude,
            longitude,
        )


# ==========================================================
# RADIUS VALIDATION
# ==========================================================

@pytest.mark.parametrize(
    "radius",
    [
        0.1,
        1,
        100,
        5000,
        100000,
    ],
)
def test_valid_radius(radius):

    assert validate_radius(radius) == radius


@pytest.mark.parametrize(
    "radius",
    [
        0,
        -1,
        100001,
        float("inf"),
        float("nan"),
        None,
        True,
        "invalid",
    ],
)
def test_invalid_radius(radius):

    with pytest.raises(ValueError):

        validate_radius(radius)


# ==========================================================
# RESULT LIMIT VALIDATION
# ==========================================================

@pytest.mark.parametrize(
    "limit",
    [
        1,
        10,
        50,
        500,
    ],
)
def test_valid_limit(limit):

    assert validate_limit(limit) == limit


@pytest.mark.parametrize(
    "limit",
    [
        0,
        -1,
        501,
        1.5,
        "10",
        True,
        None,
    ],
)
def test_invalid_limit(limit):

    with pytest.raises(ValueError):

        validate_limit(limit)


# ==========================================================
# DESTINATION VALIDATION
# ==========================================================

@pytest.mark.parametrize(
    "destination_id",
    [
        1,
        25,
        100,
        2147483647,
    ],
)
def test_valid_destination_id(destination_id):

    assert validate_destination_id(
        destination_id
    ) == destination_id


@pytest.mark.parametrize(
    "destination_id",
    [
        0,
        -1,
        2147483648,
        True,
        "1",
        1.5,
        None,
    ],
)
def test_invalid_destination_id(destination_id):

    with pytest.raises(ValueError):

        validate_destination_id(destination_id)


# ==========================================================
# CATEGORY VALIDATION
# ==========================================================

def test_none_categories():

    assert validate_categories(None) is None


def test_single_category():

    assert validate_categories(
        "restaurant"
    ) == ["restaurant"]


def test_multiple_categories():

    assert validate_categories(
        ["restaurant", "cafe"]
    ) == ["restaurant", "cafe"]


def test_duplicate_categories():

    assert validate_categories(
        ["restaurant", "restaurant", "cafe"]
    ) == ["restaurant", "cafe"]


def test_category_whitespace():

    assert validate_categories(
        [" restaurant ", " cafe "]
    ) == ["restaurant", "cafe"]


@pytest.mark.parametrize(
    "categories",
    [
        [],
        "",
        " ",
        [""],
        [None],
        [123],
        ["a" * 101],
        list(map(str, range(51))),
        123,
    ],
)
def test_invalid_categories(categories):

    with pytest.raises(ValueError):

        validate_categories(categories)


# ==========================================================
# SQL FILTER CONSTRUCTION
# ==========================================================

def test_empty_filters():

    where, parameters = build_filters()

    assert where == ""

    assert parameters == {}


def test_radius_filter():

    where, parameters = build_filters(
        radius_m=5000,
    )

    assert "ST_DWithin" in where

    assert parameters["radius_m"] == 5000


def test_category_filter():

    where, parameters = build_filters(
        categories=["restaurant", "cafe"],
    )

    assert "p.category IN :categories" in where

    assert parameters["categories"] == [
        "restaurant",
        "cafe",
    ]


def test_destination_filter():

    where, parameters = build_filters(
        destination_id=1,
    )

    assert "destination_places" in where

    assert parameters["destination_id"] == 1


def test_named_only_filter():

    where, parameters = build_filters(
        named_only=True,
    )

    assert "p.name IS NOT NULL" in where

    assert parameters == {}


def test_combined_filters():

    where, parameters = build_filters(
        radius_m=5000,
        categories=["restaurant"],
        destination_id=1,
        named_only=True,
    )

    assert "ST_DWithin" in where

    assert "p.category IN" in where

    assert "destination_places" in where

    assert "p.name IS NOT NULL" in where

    assert len(parameters) == 3


def test_category_values_are_parameterized():

    category = "test' OR '1'='1"

    where, parameters = build_filters(
        categories=[category],
    )

    assert category not in where

    assert parameters["categories"] == [category]

    statement = build_statement(
        "SELECT 1 " + where,
        parameters,
    )

    assert category not in str(statement)


def test_invalid_named_only():

    with pytest.raises(ValueError):

        build_filters(named_only="true")


# ==========================================================
# RESULT SCHEMAS
# ==========================================================

def test_spatial_place_distance_conversion():

    place = SpatialPlace(
        place_id=1,
        osm_type="node",
        osm_id=123,
        name="Test place",
        category="restaurant",
        latitude=28.6,
        longitude=77.2,
        cuisine=None,
        opening_hours=None,
        website=None,
        source="OpenStreetMap",
        retrieved_at=datetime.now(timezone.utc),
        distance_m=1500.0,
    )

    assert place.distance_km == 1.5


def test_spatial_summary_name_coverage():

    summary = SpatialSummary(
        total_places=100,
        named_places=75,
        minimum_distance_m=10,
        maximum_distance_m=5000,
        average_distance_m=1000,
        categories=(
            CategoryCount(
                category="restaurant",
                place_count=100,
            ),
        ),
    )

    assert summary.name_coverage == 0.75


def test_empty_spatial_summary():

    summary = SpatialSummary(
        total_places=0,
        named_places=0,
        minimum_distance_m=None,
        maximum_distance_m=None,
        average_distance_m=None,
        categories=(),
    )

    assert summary.name_coverage == 0.0

    assert summary.categories == ()
