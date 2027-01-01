
import math

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import pandas as pd

from geoalchemy2.elements import WKTElement


def is_missing(value) -> bool:

    return bool(pd.isna(value))


def to_text(value) -> str | None:

    if is_missing(value):
        return None

    result = str(value).strip()

    return result or None


def to_int(value) -> int | None:

    if is_missing(value):
        return None

    if isinstance(value, bool):
        raise ValueError("Boolean is not an integer field.")

    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(
            f"Invalid integer: {value!r}"
        ) from exc

    if not number.is_finite():
        raise ValueError("Non-finite integer value.")

    if number != number.to_integral_value():
        raise ValueError(
            f"Expected integer, received {value!r}"
        )

    return int(number)


def to_float(value) -> float | None:

    if is_missing(value):
        return None

    number = float(value)

    if not math.isfinite(number):
        raise ValueError(
            f"Non-finite numeric value: {value!r}"
        )

    return number


def to_bool(value) -> bool | None:

    if is_missing(value):
        return None

    normalized = str(value).strip().lower()

    if normalized in ("true", "1"):
        return True

    if normalized in ("false", "0"):
        return False

    raise ValueError(
        f"Invalid boolean: {value!r}"
    )


def to_datetime(value) -> datetime | None:

    if is_missing(value):
        return None

    timestamp = pd.Timestamp(value)

    if timestamp.tzinfo is None:
        raise ValueError(
            "Timestamp must include timezone information."
        )

    return timestamp.to_pydatetime().astimezone(
        timezone.utc
    )


def to_geography(
    latitude,
    longitude,
) -> WKTElement:

    lat = to_float(latitude)
    lon = to_float(longitude)

    if lat is None or lon is None:
        raise ValueError(
            "Geographic coordinates are required."
        )

    if not -90 <= lat <= 90:
        raise ValueError(
            f"Invalid latitude: {lat}"
        )

    if not -180 <= lon <= 180:
        raise ValueError(
            f"Invalid longitude: {lon}"
        )

    return WKTElement(
        f"POINT({lon} {lat})",
        srid=4326,
    )


def parse_osm_identity(
    value,
) -> tuple[str, int]:

    raw = to_text(value)

    if raw is None:
        raise ValueError("Missing OSM identity.")

    osm_type, separator, raw_id = raw.partition("_")

    if not separator:
        raise ValueError(
            f"Invalid OSM identity: {raw}"
        )

    if osm_type not in (
        "node",
        "way",
        "relation",
    ):
        raise ValueError(
            f"Invalid OSM type: {osm_type}"
        )

    osm_id = to_int(raw_id)

    if osm_id is None or osm_id <= 0:
        raise ValueError(
            f"Invalid OSM identifier: {raw_id}"
        )

    return osm_type, osm_id
