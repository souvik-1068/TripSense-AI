
from sqlalchemy import (
    bindparam,
    text,
)

from sqlalchemy.engine import Connection

from backend.database.spatial.schemas import (
    SpatialPlace,
    CategoryCount,
    SpatialSummary,
)

from backend.database.spatial.validators import (
    validate_coordinates,
    validate_radius,
    validate_limit,
    validate_destination_id,
    validate_categories,
)


# ==========================================================
# SHARED SQL EXPRESSIONS
# ==========================================================

ORIGIN_SQL = """
    ST_SetSRID(
        ST_MakePoint(
            :longitude,
            :latitude
        ),
        4326
    )::geography
"""


PLACE_COLUMNS = """
    p.place_id,
    p.osm_type,
    p.osm_id,
    p.name,
    p.category,
    p.latitude,
    p.longitude,
    p.cuisine,
    p.opening_hours,
    p.website,
    p.source,
    p.retrieved_at
"""


DISTANCE_SQL = f"""
    ST_Distance(
        p.location,
        {ORIGIN_SQL},
        true
    )
"""


def prepare_connection(conn: Connection):

    if not conn.in_transaction():

        raise RuntimeError(
            "Spatial queries require an active transaction."
        )

    conn.execute(text("""
        SET LOCAL search_path
        TO public, extensions
    """))


def build_filters(
    radius_m=None,
    categories=None,
    destination_id=None,
    named_only=False,
):

    conditions = []

    parameters = {}

    categories = validate_categories(categories)

    if not isinstance(named_only, bool):

        raise ValueError(
            "named_only must be a boolean."
        )

    if radius_m is not None:

        parameters["radius_m"] = validate_radius(
            radius_m
        )

        conditions.append(f"""
            ST_DWithin(
                p.location,
                {ORIGIN_SQL},
                :radius_m,
                true
            )
        """)

    if categories is not None:

        conditions.append(
            "p.category IN :categories"
        )

        parameters["categories"] = categories

    if destination_id is not None:

        parameters["destination_id"] = (
            validate_destination_id(destination_id)
        )

        conditions.append("""
            EXISTS (
                SELECT 1
                FROM tripsense.destination_places dp
                WHERE dp.place_id = p.place_id
                  AND dp.destination_id = :destination_id
            )
        """)

    if named_only:

        conditions.append("""
            p.name IS NOT NULL
            AND BTRIM(p.name) <> ''
        """)

    where_clause = (
        " WHERE " + " AND ".join(
            f"({condition})"
            for condition in conditions
        )
        if conditions
        else ""
    )

    return where_clause, parameters


def build_statement(sql, parameters):

    statement = text(sql)

    if "categories" in parameters:

        statement = statement.bindparams(
            bindparam(
                "categories",
                expanding=True,
            )
        )

    return statement


def execute_place_query(
    conn,
    sql,
    parameters,
):

    statement = build_statement(
        sql,
        parameters,
    )

    rows = conn.execute(
        statement,
        parameters,
    ).mappings().all()

    return [
        SpatialPlace(**dict(row))
        for row in rows
    ]


# ==========================================================
# STEP 274: RADIUS SEARCH
# ==========================================================

def search_places_within_radius(
    conn: Connection,
    latitude: float,
    longitude: float,
    radius_m: float,
    limit: int = 50,
    categories=None,
    destination_id=None,
    named_only: bool = False,
) -> list[SpatialPlace]:

    latitude, longitude = validate_coordinates(
        latitude,
        longitude,
    )

    radius_m = validate_radius(radius_m)

    limit = validate_limit(limit)

    where_clause, filters = build_filters(
        radius_m=radius_m,
        categories=categories,
        destination_id=destination_id,
        named_only=named_only,
    )

    parameters = {
        "latitude": latitude,
        "longitude": longitude,
        "limit": limit,
        **filters,
    }

    sql = f"""
        SELECT
            {PLACE_COLUMNS},
            {DISTANCE_SQL} AS distance_m
        FROM tripsense.places p
        {where_clause}
        ORDER BY distance_m ASC, p.place_id ASC
        LIMIT :limit
    """

    return execute_place_query(
        conn,
        sql,
        parameters,
    )


# ==========================================================
# STEP 275: NEAREST-NEIGHBOR SEARCH
# ==========================================================

def search_nearest_places(
    conn: Connection,
    latitude: float,
    longitude: float,
    limit: int = 10,
    categories=None,
    destination_id=None,
    named_only: bool = False,
    max_radius_m=None,
    exact: bool = True,
) -> list[SpatialPlace]:

    latitude, longitude = validate_coordinates(
        latitude,
        longitude,
    )

    limit = validate_limit(limit)

    if not isinstance(exact, bool):

        raise ValueError(
            "exact must be a boolean."
        )

    where_clause, filters = build_filters(
        radius_m=max_radius_m,
        categories=categories,
        destination_id=destination_id,
        named_only=named_only,
    )

    parameters = {
        "latitude": latitude,
        "longitude": longitude,
        "limit": limit,
        **filters,
    }

    if exact:

        sql = f"""
            SELECT
                {PLACE_COLUMNS},
                {DISTANCE_SQL} AS distance_m
            FROM tripsense.places p
            {where_clause}
            ORDER BY distance_m ASC, p.place_id ASC
            LIMIT :limit
        """

    else:

        # Geography KNN uses spherical distance
        # to select the nearest candidates.
        #
        # Returned distance_m values use the
        # more accurate spheroidal calculation.

        sql = f"""
            WITH candidates AS (
                SELECT
                    {PLACE_COLUMNS},
                    {DISTANCE_SQL} AS distance_m
                FROM tripsense.places p
                {where_clause}
                ORDER BY p.location <-> {ORIGIN_SQL}
                LIMIT :limit
            )
            SELECT *
            FROM candidates
            ORDER BY distance_m ASC, place_id ASC
        """

    return execute_place_query(
        conn,
        sql,
        parameters,
    )


# ==========================================================
# STEP 276: CATEGORY-FILTERED SEARCH
# ==========================================================

def search_places_by_category(
    conn: Connection,
    latitude: float,
    longitude: float,
    radius_m: float,
    categories,
    limit: int = 50,
    destination_id=None,
    named_only: bool = False,
) -> list[SpatialPlace]:

    categories = validate_categories(categories)

    if categories is None:

        raise ValueError(
            "Category search requires categories."
        )

    return search_places_within_radius(
        conn=conn,
        latitude=latitude,
        longitude=longitude,
        radius_m=radius_m,
        limit=limit,
        categories=categories,
        destination_id=destination_id,
        named_only=named_only,
    )


def get_available_categories(
    conn: Connection,
    destination_id=None,
) -> list[CategoryCount]:

    where_clause, parameters = build_filters(
        destination_id=destination_id,
    )

    sql = f"""
        SELECT
            p.category,
            COUNT(*) AS place_count
        FROM tripsense.places p
        {where_clause}
        GROUP BY p.category
        ORDER BY place_count DESC, p.category ASC
    """

    rows = conn.execute(
        text(sql),
        parameters,
    ).mappings().all()

    return [
        CategoryCount(**dict(row))
        for row in rows
    ]


# ==========================================================
# STEP 277: DESTINATION-SCOPED SEARCH
# ==========================================================

def resolve_destination_id(
    conn: Connection,
    destination: str,
) -> int:

    if (
        not isinstance(destination, str)
        or not destination.strip()
    ):

        raise ValueError(
            "Destination name is required."
        )

    destination = destination.strip()

    result = conn.execute(
        text("""
            SELECT destination_id
            FROM tripsense.destinations
            WHERE destination = :destination
        """),
        {
            "destination": destination,
        },
    ).scalar_one_or_none()

    if result is None:

        raise LookupError(
            f"Unknown destination: {destination}"
        )

    return int(result)


def get_collection_area(
    conn: Connection,
    destination_id: int,
):

    destination_id = validate_destination_id(
        destination_id
    )

    rows = conn.execute(
        text("""
            SELECT
                area_id,
                destination_id,
                latitude,
                longitude,
                radius_m
            FROM tripsense.collection_areas
            WHERE destination_id = :destination_id
            ORDER BY area_id
        """),
        {
            "destination_id": destination_id,
        },
    ).mappings().all()

    if not rows:

        return None

    if len(rows) > 1:

        raise ValueError(
            "Destination has multiple collection areas. "
            "An explicit search origin is required."
        )

    return dict(rows[0])


def search_destination_places(
    conn: Connection,
    destination_id: int,
    latitude=None,
    longitude=None,
    radius_m=None,
    categories=None,
    limit: int = 50,
    named_only: bool = False,
) -> list[SpatialPlace]:

    destination_id = validate_destination_id(
        destination_id
    )

    exists = conn.execute(
        text("""
            SELECT EXISTS (
                SELECT 1
                FROM tripsense.destinations
                WHERE destination_id = :destination_id
            )
        """),
        {
            "destination_id": destination_id,
        },
    ).scalar_one()

    if not exists:

        raise LookupError(
            f"Unknown destination ID: {destination_id}"
        )

    if (latitude is None) != (longitude is None):

        raise ValueError(
            "Latitude and longitude must be supplied together."
        )

    if latitude is None or radius_m is None:

        area = get_collection_area(
            conn,
            destination_id,
        )

        if area is None:

            return []

        if latitude is None:

            latitude = area["latitude"]

            longitude = area["longitude"]

        if radius_m is None:

            radius_m = area["radius_m"]

    return search_places_within_radius(
        conn=conn,
        latitude=latitude,
        longitude=longitude,
        radius_m=radius_m,
        limit=limit,
        categories=categories,
        destination_id=destination_id,
        named_only=named_only,
    )


# ==========================================================
# STEP 278: GEOGRAPHIC DISTANCE
# ==========================================================

def calculate_distance_m(
    conn: Connection,
    latitude_a: float,
    longitude_a: float,
    latitude_b: float,
    longitude_b: float,
) -> float:

    latitude_a, longitude_a = validate_coordinates(
        latitude_a,
        longitude_a,
    )

    latitude_b, longitude_b = validate_coordinates(
        latitude_b,
        longitude_b,
    )

    distance = conn.execute(
        text("""
            SELECT ST_Distance(
                ST_SetSRID(
                    ST_MakePoint(
                        :longitude_a,
                        :latitude_a
                    ),
                    4326
                )::geography,

                ST_SetSRID(
                    ST_MakePoint(
                        :longitude_b,
                        :latitude_b
                    ),
                    4326
                )::geography,

                true
            )
        """),
        {
            "latitude_a": latitude_a,
            "longitude_a": longitude_a,
            "latitude_b": latitude_b,
            "longitude_b": longitude_b,
        },
    ).scalar_one()

    return float(distance)


def calculate_distance_km(
    conn: Connection,
    latitude_a: float,
    longitude_a: float,
    latitude_b: float,
    longitude_b: float,
) -> float:

    return calculate_distance_m(
        conn,
        latitude_a,
        longitude_a,
        latitude_b,
        longitude_b,
    ) / 1000.0


# ==========================================================
# STEP 279: SPATIAL AGGREGATION
# ==========================================================

def summarize_places_within_radius(
    conn: Connection,
    latitude: float,
    longitude: float,
    radius_m: float,
    categories=None,
    destination_id=None,
    named_only: bool = False,
) -> SpatialSummary:

    latitude, longitude = validate_coordinates(
        latitude,
        longitude,
    )

    radius_m = validate_radius(radius_m)

    where_clause, filters = build_filters(
        radius_m=radius_m,
        categories=categories,
        destination_id=destination_id,
        named_only=named_only,
    )

    parameters = {
        "latitude": latitude,
        "longitude": longitude,
        **filters,
    }

    sql = f"""
        WITH matching_places AS (
            SELECT
                p.name,
                p.category,
                {DISTANCE_SQL} AS distance_m
            FROM tripsense.places p
            {where_clause}
        )
        SELECT
            category,

            COUNT(*) AS place_count,

            COUNT(*) FILTER (
                WHERE name IS NOT NULL
                  AND BTRIM(name) <> ''
            ) AS named_count,

            MIN(distance_m) AS min_distance_m,

            MAX(distance_m) AS max_distance_m,

            SUM(distance_m) AS total_distance_m

        FROM matching_places

        GROUP BY category

        ORDER BY place_count DESC, category ASC
    """

    rows = conn.execute(
        build_statement(sql, parameters),
        parameters,
    ).mappings().all()

    total_places = sum(
        row["place_count"]
        for row in rows
    )

    named_places = sum(
        row["named_count"]
        for row in rows
    )

    if total_places == 0:

        return SpatialSummary(
            total_places=0,
            named_places=0,
            minimum_distance_m=None,
            maximum_distance_m=None,
            average_distance_m=None,
            categories=(),
        )

    minimum_distance = min(
        row["min_distance_m"]
        for row in rows
    )

    maximum_distance = max(
        row["max_distance_m"]
        for row in rows
    )

    average_distance = sum(
        row["total_distance_m"]
        for row in rows
    ) / total_places

    category_counts = tuple(
        CategoryCount(
            category=row["category"],
            place_count=row["place_count"],
        )
        for row in rows
    )

    return SpatialSummary(
        total_places=total_places,
        named_places=named_places,
        minimum_distance_m=minimum_distance,
        maximum_distance_m=maximum_distance,
        average_distance_m=average_distance,
        categories=category_counts,
    )
