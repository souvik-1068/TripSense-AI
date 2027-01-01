from contextlib import contextmanager

from sqlalchemy import text

from backend.database.session import get_engine

from backend.database.spatial.queries import (
    prepare_connection,
    build_filters,
    get_collection_area,
    search_places_within_radius,
    search_nearest_places,
)

from backend.database.spatial.validators import (
    validate_limit,
    validate_destination_id,
)


class TripRepositoryV2:

    def __init__(self, engine=None):

        self._engine = engine

    @contextmanager
    def _connection(self):

        engine = (
            self._engine
            if self._engine is not None
            else get_engine()
        )

        with engine.begin() as conn:

            prepare_connection(conn)

            yield conn

    @staticmethod
    def _validate_destination(destination):

        if not isinstance(destination, str):

            raise ValueError(
                "Destination must be a string."
            )

        destination = destination.strip()

        if not destination:

            raise ValueError(
                "Destination cannot be empty."
            )

        return destination

    @staticmethod
    def _find_destination(conn, destination):

        row = conn.execute(
            text("""
                SELECT
                    d.*,
                    f.has_osm_data
                FROM tripsense.destinations d
                LEFT JOIN tripsense.destination_features f
                    ON f.destination_id =
                       d.destination_id
                WHERE LOWER(d.destination) =
                      LOWER(:destination)
            """),
            {
                "destination": destination,
            },
        ).mappings().one_or_none()

        return dict(row) if row is not None else None

    def is_ready(self):

        with self._connection() as conn:

            return bool(
                conn.execute(
                    text("""
                        SELECT EXISTS (
                            SELECT 1
                            FROM tripsense.destinations
                        )
                    """)
                ).scalar_one()
            )

    def list_destinations(self):

        with self._connection() as conn:

            rows = conn.execute(
                text("""
                    SELECT
                        d.*,
                        f.has_osm_data
                    FROM tripsense.destinations d
                    LEFT JOIN
                        tripsense.destination_features f
                        ON f.destination_id =
                           d.destination_id
                    ORDER BY d.destination
                """)
            ).mappings().all()

            return [
                dict(row)
                for row in rows
            ]

    def get_destination(self, destination):

        destination = self._validate_destination(
            destination
        )

        with self._connection() as conn:

            return self._find_destination(
                conn,
                destination,
            )

    def get_destination_features(
        self,
        destination_id,
    ):

        validate_destination_id(destination_id)

        with self._connection() as conn:

            row = conn.execute(
                text("""
                    SELECT *
                    FROM tripsense.destination_features
                    WHERE destination_id =
                          :destination_id
                """),
                {
                    "destination_id": destination_id,
                },
            ).mappings().one_or_none()

            return (
                dict(row)
                if row is not None
                else None
            )

    def search_nearby(
        self,
        latitude,
        longitude,
        radius_m,
        *,
        categories=None,
        limit=50,
        named_only=True,
        destination_id=None,
    ):

        with self._connection() as conn:

            return search_places_within_radius(
                conn,
                latitude,
                longitude,
                radius_m,
                categories=categories,
                limit=limit,
                named_only=named_only,
                destination_id=destination_id,
            )

    def nearest_places(
        self,
        latitude,
        longitude,
        *,
        limit=10,
        categories=None,
        destination_id=None,
        named_only=True,
        max_radius_m=None,
        exact=True,
    ):

        with self._connection() as conn:

            return search_nearest_places(
                conn,
                latitude,
                longitude,
                limit=limit,
                categories=categories,
                destination_id=destination_id,
                named_only=named_only,
                max_radius_m=max_radius_m,
                exact=exact,
            )

    def search_destination(
        self,
        destination,
        *,
        radius_m=None,
        categories=None,
        limit=20,
        named_only=True,
    ):

        destination = self._validate_destination(
            destination
        )

        validate_limit(limit)

        build_filters(
            radius_m=radius_m,
            categories=categories,
            named_only=named_only,
        )

        with self._connection() as conn:

            record = self._find_destination(
                conn,
                destination,
            )

            if record is None:

                return None

            destination_id = record[
                "destination_id"
            ]

            area = get_collection_area(
                conn,
                destination_id,
            )

            if (
                area is None
                or not record["has_osm_data"]
            ):

                return {
                    "destination": record,
                    "area": None,
                    "radius_m": None,
                    "places": [],
                }

            effective_radius = (
                float(area["radius_m"])
                if radius_m is None
                else float(radius_m)
            )

            latitude = float(area["latitude"])

            longitude = float(area["longitude"])

            places = search_places_within_radius(
                conn,
                latitude,
                longitude,
                effective_radius,
                destination_id=destination_id,
                categories=categories,
                limit=limit,
                named_only=named_only,
            )

            return {
                "destination": record,
                "area": dict(area),
                "radius_m": effective_radius,
                "places": places,
            }