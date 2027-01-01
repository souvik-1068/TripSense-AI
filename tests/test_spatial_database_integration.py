import os

import pytest
from sqlalchemy import text

from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
    search_places_within_radius,
    search_nearest_places,
    search_destination_places,
    calculate_distance_km,
    summarize_places_within_radius,
)


pytestmark = pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)


DELHI_LATITUDE = 28.6139
DELHI_LONGITUDE = 77.209
RADIUS_M = 5000


@pytest.fixture(scope="module")
def connection():

    engine = get_engine()

    with engine.begin() as conn:

        prepare_connection(conn)

        yield conn


@pytest.fixture(scope="module")
def delhi_id(connection):

    return connection.execute(
        text("""
            SELECT destination_id
            FROM tripsense.destinations
            WHERE destination = 'Delhi'
        """)
    ).scalar_one()


def test_database_population(connection):

    count = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM tripsense.places
        """)
    ).scalar_one()

    assert count >= 26205


def test_radius_search(connection):

    results = search_places_within_radius(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        RADIUS_M,
        limit=20,
    )

    assert len(results) == 20

    assert all(
        0 <= place.distance_m <= RADIUS_M
        for place in results
    )

    distances = [
        place.distance_m
        for place in results
    ]

    assert distances == sorted(distances)


def test_category_filter(connection):

    results = search_places_within_radius(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        RADIUS_M,
        categories=["restaurant"],
        limit=10,
    )

    assert results

    assert all(
        place.category == "restaurant"
        for place in results
    )


def test_named_place_filter(connection):

    results = search_places_within_radius(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        RADIUS_M,
        named_only=True,
        limit=20,
    )

    assert results

    assert all(
        place.name and place.name.strip()
        for place in results
    )


def test_exact_nearest_matches_radius(connection):

    radius_results = search_places_within_radius(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        RADIUS_M,
        limit=10,
    )

    nearest_results = search_nearest_places(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        limit=10,
        exact=True,
    )

    assert len(radius_results) == 10

    assert [
        place.place_id
        for place in radius_results
    ] == [
        place.place_id
        for place in nearest_results
    ]


def test_knn_results(connection):

    results = search_nearest_places(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        limit=10,
        exact=False,
    )

    assert len(results) == 10

    assert len({
        place.place_id
        for place in results
    }) == 10

    distances = [
        place.distance_m
        for place in results
    ]

    assert distances == sorted(distances)


def test_destination_associations(
    connection,
    delhi_id,
):

    results = search_destination_places(
        connection,
        delhi_id,
        limit=20,
        named_only=True,
    )

    assert results

    for place in results:

        exists = connection.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1
                    FROM tripsense.destination_places
                    WHERE destination_id = :destination_id
                      AND place_id = :place_id
                )
            """),
            {
                "destination_id": delhi_id,
                "place_id": place.place_id,
            },
        ).scalar_one()

        assert exists


def test_geographic_distance(connection):

    distance = calculate_distance_km(
        connection,
        28.6139,
        77.2090,
        19.0760,
        72.8777,
    )

    assert 1140 <= distance <= 1150


def test_spatial_summary(connection):

    summary = summarize_places_within_radius(
        connection,
        DELHI_LATITUDE,
        DELHI_LONGITUDE,
        RADIUS_M,
    )

    expected = connection.execute(
        text("""
            SELECT COUNT(*)
            FROM tripsense.places
            WHERE ST_DWithin(
                location,
                ST_SetSRID(
                    ST_MakePoint(:longitude, :latitude),
                    4326
                )::geography,
                :radius,
                true
            )
        """),
        {
            "latitude": DELHI_LATITUDE,
            "longitude": DELHI_LONGITUDE,
            "radius": RADIUS_M,
        },
    ).scalar_one()

    assert summary.total_places == expected

    assert (
        0 <= summary.named_places
        <= summary.total_places
    )


def test_empty_geographic_region(connection):

    results = search_places_within_radius(
        connection,
        0,
        0,
        1000,
    )

    assert results == []


def test_unmapped_destination(connection):

    destination_id = connection.execute(
        text("""
            SELECT d.destination_id
            FROM tripsense.destinations d
            WHERE NOT EXISTS (
                SELECT 1
                FROM tripsense.collection_areas a
                WHERE a.destination_id =
                      d.destination_id
            )
            ORDER BY d.destination_id
            LIMIT 1
        """)
    ).scalar_one()

    results = search_destination_places(
        connection,
        destination_id,
    )

    assert results == []