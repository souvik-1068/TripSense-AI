
import math
import time

from collections import OrderedDict
from numbers import Real

import requests

from services.transport_recommender import (
    TransportRecommender
)


class RoutingService:

    BASE_URL = "https://router.project-osrm.org"

    def __init__(
        self,
        base_url=BASE_URL,
        timeout=10,
        cache_ttl=3600,
        max_cache_size=256,
        session=None
    ):

        if not isinstance(base_url, str):
            raise ValueError("Invalid base URL.")

        if not base_url.startswith(
            ("https://", "http://")
        ):
            raise ValueError("Invalid base URL.")

        if (
            not self.is_valid_number(timeout)
            or timeout <= 0
        ):
            raise ValueError(
                "Timeout must be positive."
            )

        if (
            not self.is_valid_number(cache_ttl)
            or cache_ttl < 0
        ):
            raise ValueError(
                "Cache TTL cannot be negative."
            )

        if (
            type(max_cache_size) is not int
            or max_cache_size < 1
        ):
            raise ValueError(
                "Invalid maximum cache size."
            )

        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.max_cache_size = max_cache_size

        self.session = (
            session
            if session is not None
            else requests.Session()
        )

        self.cache = OrderedDict()

        self.api_requests = 0
        self.cache_hits = 0
        self.cache_misses = 0

    @staticmethod
    def is_valid_number(value):

        return (
            isinstance(value, Real)
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

    @classmethod
    def validate_coordinates(
        cls,
        latitude,
        longitude
    ):

        if (
            not cls.is_valid_number(latitude)
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Invalid latitude.")

        if (
            not cls.is_valid_number(longitude)
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Invalid longitude.")

    @staticmethod
    def make_cache_key(
        origin_latitude,
        origin_longitude,
        destination_latitude,
        destination_longitude
    ):

        return (
            float(origin_latitude),
            float(origin_longitude),
            float(destination_latitude),
            float(destination_longitude),
            "driving"
        )

    def get_cached_route(self, key):

        if key not in self.cache:

            self.cache_misses += 1

            return None

        timestamp, result = self.cache[key]

        if (
            time.monotonic() - timestamp
            >= self.cache_ttl
        ):

            del self.cache[key]

            self.cache_misses += 1

            return None

        self.cache.move_to_end(key)

        self.cache_hits += 1

        cached_result = result.copy()

        cached_result["cached"] = True

        return cached_result

    def store_route(self, key, result):

        if self.cache_ttl == 0:
            return

        self.cache[key] = (
            time.monotonic(),
            result.copy()
        )

        self.cache.move_to_end(key)

        while len(self.cache) > self.max_cache_size:

            self.cache.popitem(last=False)

    def clear_cache(self):

        self.cache.clear()

    def cache_info(self):

        return {
            "cached_routes": len(self.cache),
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "api_requests": self.api_requests,
            "cache_ttl_seconds": self.cache_ttl,
            "max_cache_size": self.max_cache_size
        }

    def fallback_result(
        self,
        geographic_distance,
        error_message
    ):

        return {
            "status": "fallback",
            "routing_available": False,
            "profile": "driving",
            "geographic_distance_km": round(
                geographic_distance, 4
            ),
            "road_distance_km": None,
            "driving_duration_minutes": None,
            "distance_km": round(
                geographic_distance, 4
            ),
            "distance_type": "great_circle",
            "source": "Haversine",
            "cached": False,
            "error": error_message
        }

    def get_route(
        self,
        origin_latitude,
        origin_longitude,
        destination_latitude,
        destination_longitude,
        use_cache=True
    ):

        self.validate_coordinates(
            origin_latitude,
            origin_longitude
        )

        self.validate_coordinates(
            destination_latitude,
            destination_longitude
        )

        if not isinstance(use_cache, bool):

            raise ValueError(
                "use_cache must be a boolean."
            )

        geographic_distance = float(
            TransportRecommender.haversine_distance(
                origin_latitude,
                origin_longitude,
                destination_latitude,
                destination_longitude
            )
        )

        # Identical coordinates require no API request.

        if (
            origin_latitude == destination_latitude
            and origin_longitude == destination_longitude
        ):

            return {
                "status": "success",
                "routing_available": True,
                "profile": "driving",
                "geographic_distance_km": 0.0,
                "road_distance_km": 0.0,
                "driving_duration_minutes": 0.0,
                "distance_km": 0.0,
                "distance_type": "road_network",
                "source": "identical_coordinates",
                "cached": False,
                "error": None
            }

        key = self.make_cache_key(
            origin_latitude,
            origin_longitude,
            destination_latitude,
            destination_longitude
        )

        if use_cache:

            cached_result = self.get_cached_route(
                key
            )

            if cached_result is not None:

                return cached_result

        # OSRM expects longitude before latitude.

        coordinates = (
            f"{float(origin_longitude)},"
            f"{float(origin_latitude)};"
            f"{float(destination_longitude)},"
            f"{float(destination_latitude)}"
        )

        url = (
            f"{self.base_url}"
            f"/route/v1/driving/{coordinates}"
        )

        params = {
            "overview": "false",
            "steps": "false",
            "alternatives": "false"
        }

        try:

            self.api_requests += 1

            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )

            response.raise_for_status()

            payload = response.json()

            if not isinstance(payload, dict):

                return self.fallback_result(
                    geographic_distance,
                    "Invalid API response."
                )

            if payload.get("code") != "Ok":

                return self.fallback_result(
                    geographic_distance,
                    "OSRM could not calculate a route."
                )

            routes = payload.get("routes")

            if (
                not isinstance(routes, list)
                or not routes
                or not isinstance(routes[0], dict)
            ):

                return self.fallback_result(
                    geographic_distance,
                    "No valid routes returned."
                )

            route = routes[0]

            distance = route.get("distance")
            duration = route.get("duration")

            if (
                not self.is_valid_number(distance)
                or distance < 0
                or not self.is_valid_number(duration)
                or duration < 0
            ):

                return self.fallback_result(
                    geographic_distance,
                    "Invalid route distance or duration."
                )

            road_distance = float(distance) / 1000

            driving_duration = float(duration) / 60

            result = {
                "status": "success",
                "routing_available": True,
                "profile": "driving",
                "geographic_distance_km": round(
                    geographic_distance, 4
                ),
                "road_distance_km": round(
                    road_distance, 4
                ),
                "driving_duration_minutes": round(
                    driving_duration, 2
                ),
                "distance_km": round(
                    road_distance, 4
                ),
                "distance_type": "road_network",
                "source": "OSRM",
                "cached": False,
                "error": None
            }

            if use_cache:

                self.store_route(key, result)

            return result

        except requests.exceptions.Timeout:

            return self.fallback_result(
                geographic_distance,
                "OSRM request timed out."
            )

        except requests.exceptions.RequestException:

            return self.fallback_result(
                geographic_distance,
                "OSRM request failed."
            )

        except ValueError:

            return self.fallback_result(
                geographic_distance,
                "Invalid JSON response."
            )


if __name__ == "__main__":

    import json

    routing = RoutingService()

    result = routing.get_route(
        origin_latitude=15.5439,
        origin_longitude=73.7553,
        destination_latitude=15.4909,
        destination_longitude=73.8278
    )

    print(
        json.dumps(
            result,
            indent=2,
            allow_nan=False
        )
    )

    print("\nCache statistics:")

    print(
        json.dumps(
            routing.cache_info(),
            indent=2
        )
    )
