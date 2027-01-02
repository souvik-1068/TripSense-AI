import json
import math

import numpy as np

from sqlalchemy import bindparam, text

from backend.database.spatial.validators import (
    validate_coordinates,
    validate_destination_id,
    validate_limit,
)

from services.embedding_encoder import (
    MODEL_NAME,
    MODEL_REVISION,
    EMBEDDING_DIMENSION,
)


SOURCES = {

    "destination": {

        "from": """
            tripsense.destination_embeddings e
            JOIN tripsense.destinations d
                ON d.destination_id = e.destination_id
        """,

        "columns": """
            d.destination_id AS entity_id,
            d.destination_id,
            d.destination,
            d.state,
            d.category,
            d.daily_budget,
            d.ideal_days,
            d.best_season
        """,

        "category": "d.category",
    },

    "place": {

        "from": """
            tripsense.place_embeddings e
            JOIN tripsense.places p
                ON p.place_id = e.place_id
        """,

        "columns": """
            p.place_id AS entity_id,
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
            p.source
        """,

        "category": "p.category",
    },
}


def validate_query(query):

    if not isinstance(query, str):

        raise ValueError(
            "Query must be a string."
        )

    query = query.strip()

    if not query or len(query) > 500:

        raise ValueError(
            "Query must contain 1 to 500 characters."
        )

    return query


def validate_embedding(vector):

    try:

        vector = np.asarray(
            vector,
            dtype=np.float32,
        )

    except (TypeError, ValueError) as error:

        raise ValueError(
            "Invalid embedding values."
        ) from error

    if vector.shape != (
        EMBEDDING_DIMENSION,
    ):

        raise ValueError(
            "Embedding must contain 384 dimensions."
        )

    if not np.isfinite(vector).all():

        raise ValueError(
            "Embedding contains nonfinite values."
        )

    if not np.isclose(
        np.linalg.norm(vector),
        1.0,
        atol=1e-4,
        rtol=0,
    ):

        raise ValueError(
            "Embedding must be normalized."
        )

    return vector


def positive_number(value, name):

    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):

        raise ValueError(
            f"{name} must be a positive finite number."
        )

    return float(value)


def build_scope(
    kind,
    *,
    destination_id=None,
    categories=None,
    max_daily_budget=None,
    latitude=None,
    longitude=None,
    radius_m=None,
):

    if kind not in ("destination", "place"):

        raise ValueError(
            "Kind must be destination or place."
        )

    source = SOURCES[kind]

    conditions = [
        "e.model_name = :model_name",
        "e.model_revision = :model_revision",
    ]

    parameters = {
        "model_name": MODEL_NAME,
        "model_revision": MODEL_REVISION,
    }

    columns = source["columns"]

    if destination_id is not None:

        validate_destination_id(
            destination_id
        )

        parameters["destination_id"] = (
            destination_id
        )

        if kind == "destination":

            conditions.append(
                "d.destination_id = :destination_id"
            )

        else:

            conditions.append("""
                EXISTS (
                    SELECT 1
                    FROM tripsense.destination_places dp
                    WHERE dp.place_id = p.place_id
                      AND dp.destination_id = :destination_id
                )
            """)

    if categories is not None:

        if (
            not isinstance(categories, (list, tuple))
            or not categories
            or any(
                not isinstance(item, str)
                or not item.strip()
                for item in categories
            )
        ):

            raise ValueError(
                "Categories must be nonempty strings."
            )

        parameters["categories"] = sorted({
            item.strip().lower()
            for item in categories
        })

        conditions.append(
            f"LOWER({source['category']}) "
            f"IN :categories"
        )

    if max_daily_budget is not None:

        if kind != "destination":

            raise ValueError(
                "Budget filtering applies to destinations."
            )

        parameters["max_daily_budget"] = (
            positive_number(
                max_daily_budget,
                "Daily budget",
            )
        )

        conditions.append(
            "d.daily_budget <= :max_daily_budget"
        )

    geographic_values = (
        latitude,
        longitude,
        radius_m,
    )

    if any(
        value is not None
        for value in geographic_values
    ):

        if kind != "place":

            raise ValueError(
                "Radius filtering applies to places."
            )

        if any(
            value is None
            for value in geographic_values
        ):

            raise ValueError(
                "Latitude, longitude and radius are required."
            )

        latitude, longitude = (
            validate_coordinates(
                latitude,
                longitude,
            )
        )

        radius_m = positive_number(
            radius_m,
            "Radius",
        )

        if radius_m > 100000:

            raise ValueError(
                "Radius cannot exceed 100000 metres."
            )

        parameters.update({
            "latitude": latitude,
            "longitude": longitude,
            "radius_m": radius_m,
        })

        origin = """
            ST_SetSRID(
                ST_MakePoint(
                    :longitude,
                    :latitude
                ),
                4326
            )::geography
        """

        conditions.append(
            f"""
            ST_DWithin(
                p.location,
                {origin},
                :radius_m,
                true
            )
            """
        )

        columns += f"""
            , ST_Distance(
                p.location,
                {origin},
                true
            ) AS distance_m
        """

    elif kind == "place":

        columns += (
            ", NULL::double precision AS distance_m"
        )

    return (
        source["from"],
        columns,
        conditions,
        parameters,
    )


def build_search_statement(
    kind,
    *,
    mode="semantic",
    query_vector=None,
    query_text=None,
    limit=10,
    approximate=False,
    **filters,
):

    validate_limit(limit)

    (
        from_sql,
        columns,
        conditions,
        parameters,
    ) = build_scope(
        kind,
        **filters,
    )

    parameters["limit"] = limit

    if mode == "semantic":

        vector = validate_embedding(
            query_vector
        )

        parameters["query_vector"] = json.dumps(
            vector.tolist()
        )

        distance = """
            e.embedding OPERATOR(extensions.<=>)
            CAST(:query_vector AS extensions.vector)
        """

        if approximate:

            score = f"""
                ({distance}) AS cosine_distance
            """

            order = f"({distance}) ASC"

        else:

            # The additional arithmetic keeps this
            # query an exact-distance sort.
            score = f"""
                ({distance}) + 0.0 AS cosine_distance
            """

            order = (
                "cosine_distance ASC, entity_id ASC"
            )

    elif mode == "keyword":

        if approximate:

            raise ValueError(
                "Approximate mode is vector-only."
            )

        parameters["query_text"] = validate_query(
            query_text
        )

        from_sql += """
            CROSS JOIN (
                SELECT plainto_tsquery(
                    'english',
                    :query_text
                ) AS terms
            ) q
        """

        document_vector = """
            to_tsvector(
                'english',
                e.document_text
            )
        """

        conditions.append(
            f"{document_vector} @@ q.terms"
        )

        score = f"""
            ts_rank_cd(
                {document_vector},
                q.terms
            ) AS keyword_score
        """

        order = (
            "keyword_score DESC, entity_id ASC"
        )

    else:

        raise ValueError(
            "Unsupported retrieval mode."
        )

    sql = f"""
        SELECT
            {columns},
            e.document_text,
            {score}
        FROM {from_sql}
        WHERE {" AND ".join(conditions)}
        ORDER BY {order}
        LIMIT :limit
    """

    statement = text(sql)

    if "categories" in parameters:

        statement = statement.bindparams(
            bindparam(
                "categories",
                expanding=True,
            )
        )

    return statement, parameters


def search_embeddings(
    connection,
    kind,
    **options,
):

    statement, parameters = (
        build_search_statement(
            kind,
            **options,
        )
    )

    rows = connection.execute(
        statement,
        parameters,
    ).mappings().all()

    results = []

    for row in rows:

        item = dict(row)

        item["document_type"] = kind

        if kind == "destination":

            item["document_id"] = (
                f"destination:{item['destination_id']}"
            )

        else:

            item["document_id"] = (
                f"osm:{item['osm_type']}:{item['osm_id']}"
            )

        if "cosine_distance" in item:

            item["cosine_distance"] = float(
                item["cosine_distance"]
            )

            item["semantic_score"] = max(
                -1.0,
                min(
                    1.0,
                    1.0 - item["cosine_distance"],
                ),
            )

        if "keyword_score" in item:

            item["keyword_score"] = float(
                item["keyword_score"]
            )

        results.append(item)

    return results