
import math
from numbers import Integral


MAX_RADIUS_M = 100_000.0
MAX_RESULTS = 500


def finite_number(value, name):

    if isinstance(value, bool):

        raise ValueError(
            f"{name} must be numeric."
        )

    try:

        result = float(value)

    except (TypeError, ValueError, OverflowError) as exc:

        raise ValueError(
            f"{name} must be numeric."
        ) from exc

    if not math.isfinite(result):

        raise ValueError(
            f"{name} must be finite."
        )

    return result


def validate_coordinates(latitude, longitude):

    latitude = finite_number(
        latitude,
        "Latitude",
    )

    longitude = finite_number(
        longitude,
        "Longitude",
    )

    if not -90 <= latitude <= 90:

        raise ValueError(
            "Latitude must be between -90 and 90."
        )

    if not -180 <= longitude <= 180:

        raise ValueError(
            "Longitude must be between -180 and 180."
        )

    return latitude, longitude


def validate_radius(radius_m):

    radius_m = finite_number(
        radius_m,
        "Radius",
    )

    if not 0 < radius_m <= MAX_RADIUS_M:

        raise ValueError(
            f"Radius must be between 0 and "
            f"{MAX_RADIUS_M:,.0f} metres, "
            f"excluding zero."
        )

    return radius_m


def validate_limit(limit):

    if (
        isinstance(limit, bool)
        or not isinstance(limit, Integral)
    ):

        raise ValueError(
            "Limit must be an integer."
        )

    limit = int(limit)

    if not 1 <= limit <= MAX_RESULTS:

        raise ValueError(
            f"Limit must be between 1 and {MAX_RESULTS}."
        )

    return limit


def validate_destination_id(destination_id):

    if (
        isinstance(destination_id, bool)
        or not isinstance(destination_id, Integral)
        or destination_id <= 0
        or destination_id > 2_147_483_647
    ):

        raise ValueError(
            "Destination ID must be a positive "
            "32-bit integer."
        )

    return int(destination_id)


def validate_categories(categories):

    if categories is None:

        return None

    if isinstance(categories, str):

        categories = [categories]

    try:

        values = list(categories)

    except TypeError as exc:

        raise ValueError(
            "Categories must be strings."
        ) from exc

    if not values:

        raise ValueError(
            "At least one category is required."
        )

    cleaned = []

    for category in values:

        if not isinstance(category, str):

            raise ValueError(
                "Category must be a string."
            )

        category = category.strip()

        if not category or len(category) > 100:

            raise ValueError(
                "Invalid category."
            )

        if category not in cleaned:

            cleaned.append(category)

    if len(cleaned) > 50:

        raise ValueError(
            "Too many categories."
        )

    return cleaned
