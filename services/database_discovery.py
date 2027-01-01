from dataclasses import asdict
from datetime import date, datetime

from backend.database.repository_v2 import (
    TripRepositoryV2,
)


class DatabaseDiscoveryService:

    SOURCE = "postgresql_postgis"

    def __init__(self, repository=None):

        self.repository = (
            repository
            if repository is not None
            else TripRepositoryV2()
        )

    @staticmethod
    def _serialize_place(place):

        data = asdict(place)

        retrieved_at = data.get(
            "retrieved_at"
        )

        if isinstance(
            retrieved_at,
            (date, datetime),
        ):

            data["retrieved_at"] = (
                retrieved_at.isoformat()
            )

        data["distance_km"] = (
            place.distance_km
        )

        return data

    def discover(
        self,
        destination,
        *,
        categories=None,
        radius_m=None,
        limit=20,
        named_only=True,
    ):

        result = (
            self.repository.search_destination(
                destination,
                categories=categories,
                radius_m=radius_m,
                limit=limit,
                named_only=named_only,
            )
        )

        if result is None:

            return {

                "status": "unknown_destination",

                "source": self.SOURCE,

                "destination": destination.strip(),

                "destination_id": None,

                "has_osm_data": False,

                "search_origin": None,

                "radius_m": None,

                "result_count": 0,

                "places": [],

                "message": (
                    "Destination not found "
                    "in the catalog."
                ),
            }

        record = result["destination"]

        area = result["area"]

        places = [
            self._serialize_place(place)
            for place in result["places"]
        ]

        if area is None:

            status = "unmapped_destination"

            message = (
                "Geographic place data is not "
                "available for this destination."
            )

        elif not places:

            status = "no_results"

            message = (
                "No places match the current "
                "search filters."
            )

        else:

            status = "success"

            message = (
                f"Found {len(places)} matching places."
            )

        origin = None

        if area is not None:

            origin = {
                "latitude": float(
                    area["latitude"]
                ),
                "longitude": float(
                    area["longitude"]
                ),
            }

        return {

            "status": status,

            "source": self.SOURCE,

            "destination": record["destination"],

            "destination_id": record[
                "destination_id"
            ],

            "has_osm_data": bool(
                record["has_osm_data"]
            ),

            "search_origin": origin,

            "radius_m": result["radius_m"],

            "result_count": len(places),

            "places": places,

            "message": message,
        }