
from backend.database.spatial.schemas import (
    SpatialPlace,
    CategoryCount,
    SpatialSummary,
)

from backend.database.spatial.queries import (
    prepare_connection,
    search_places_within_radius,
    search_nearest_places,
    search_places_by_category,
    get_available_categories,
    resolve_destination_id,
    get_collection_area,
    search_destination_places,
    calculate_distance_m,
    calculate_distance_km,
    summarize_places_within_radius,
)


__all__ = [
    "SpatialPlace",
    "CategoryCount",
    "SpatialSummary",
    "prepare_connection",
    "search_places_within_radius",
    "search_nearest_places",
    "search_places_by_category",
    "get_available_categories",
    "resolve_destination_id",
    "get_collection_area",
    "search_destination_places",
    "calculate_distance_m",
    "calculate_distance_km",
    "summarize_places_within_radius",
]
