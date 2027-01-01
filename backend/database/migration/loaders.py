
from collections.abc import Iterable

import pandas as pd

from sqlalchemy import (
    Integer,
    Float,
    Boolean,
    select,
    func,
)
from sqlalchemy.dialects.postgresql import insert

from backend.database.models import (
    Destination,
    CollectionArea,
    Place,
    DestinationPlace,
    DestinationFeature,
)

from backend.database.migration.converters import (
    to_text,
    to_int,
    to_float,
    to_bool,
    to_datetime,
    to_geography,
)


# ==========================================================
# SHARED UTILITIES
# ==========================================================

def batches(
    records: list[dict],
    batch_size: int,
) -> Iterable[list[dict]]:

    for start in range(0, len(records), batch_size):

        yield records[start:start + batch_size]


def require(value, field):

    if value is None:

        raise ValueError(
            f"Required field missing: {field}"
        )

    return value


def insert_records(
    conn,
    table,
    records,
    batch_size,
    conflict_columns,
):

    for batch in batches(records, batch_size):

        statement = insert(table).values(batch)

        statement = statement.on_conflict_do_nothing(
            index_elements=conflict_columns
        )

        conn.execute(statement)


# ==========================================================
# STEP 259: DESTINATION CATALOG
# ==========================================================

def load_destinations(
    conn,
    dataframe,
    batch_size=1000,
):

    records = []

    for row in dataframe.to_dict("records"):

        record = {
            "destination_id": require(
                to_int(row["destination_id"]),
                "destination_id",
            ),
            "destination": require(
                to_text(row["destination"]),
                "destination",
            ),
            "state": require(
                to_text(row["state"]),
                "state",
            ),
            "category": require(
                to_text(row["category"]),
                "category",
            ),
            "interests": require(
                to_text(row["interests"]),
                "interests",
            ),
            "daily_budget": require(
                to_int(row["daily_budget"]),
                "daily_budget",
            ),
            "ideal_days": require(
                to_int(row["ideal_days"]),
                "ideal_days",
            ),
            "best_season": require(
                to_text(row["best_season"]),
                "best_season",
            ),
        }

        records.append(record)

    insert_records(
        conn,
        Destination.__table__,
        records,
        batch_size,
        ["destination_id"],
    )

    destination_map = {
        row["destination"]: row["destination_id"]
        for row in records
    }

    print(
        f"[PASS] Destination records processed: "
        f"{len(records):,}"
    )

    return destination_map


# ==========================================================
# STEP 260: COLLECTION AREAS
# ==========================================================

def load_collection_areas(
    conn,
    dataframe,
    destination_map,
    batch_size=1000,
):

    table = CollectionArea.__table__

    existing = {
        tuple(row)
        for row in conn.execute(
            select(
                table.c.destination_id,
                table.c.latitude,
                table.c.longitude,
                table.c.radius_m,
            )
        )
    }

    records = []

    for row in dataframe.to_dict("records"):

        destination = require(
            to_text(row["destination"]),
            "destination",
        )

        if destination not in destination_map:

            raise ValueError(
                f"Unknown collection destination: "
                f"{destination}"
            )

        record = {
            "destination_id": destination_map[
                destination
            ],
            "latitude": require(
                to_float(row["latitude"]),
                "latitude",
            ),
            "longitude": require(
                to_float(row["longitude"]),
                "longitude",
            ),
            "radius_m": require(
                to_int(row["radius_m"]),
                "radius_m",
            ),
        }

        key = (
            record["destination_id"],
            record["latitude"],
            record["longitude"],
            record["radius_m"],
        )

        if key not in existing:

            records.append(record)
            existing.add(key)

    for batch in batches(records, batch_size):

        conn.execute(
            insert(table),
            batch,
        )

    print(
        f"[PASS] New collection areas: "
        f"{len(records):,}"
    )


# ==========================================================
# STEP 261: OSM PLACES
# ==========================================================

def load_places(
    conn,
    dataframe,
    batch_size=1000,
):

    table = Place.__table__

    unique_records = {}

    for row in dataframe.to_dict("records"):

        osm_type = require(
            to_text(row["osm_type"]),
            "osm_type",
        )

        osm_id = require(
            to_int(row["osm_id"]),
            "osm_id",
        )

        if osm_type not in (
            "node",
            "way",
            "relation",
        ):

            raise ValueError(
                f"Invalid OSM type: {osm_type}"
            )

        if osm_id <= 0:

            raise ValueError(
                f"Invalid OSM ID: {osm_id}"
            )

        latitude = require(
            to_float(row["latitude"]),
            "latitude",
        )

        longitude = require(
            to_float(row["longitude"]),
            "longitude",
        )

        record = {
            "osm_type": osm_type,
            "osm_id": osm_id,
            "name": to_text(row["name"]),
            "category": require(
                to_text(row["category"]),
                "category",
            ),
            "latitude": latitude,
            "longitude": longitude,
            "location": to_geography(
                latitude,
                longitude,
            ),
            "cuisine": to_text(row["cuisine"]),
            "opening_hours": to_text(
                row["opening_hours"]
            ),
            "website": to_text(row["website"]),
            "source": require(
                to_text(row["source"]),
                "source",
            ),
            "retrieved_at": require(
                to_datetime(row["retrieved_at"]),
                "retrieved_at",
            ),
        }

        key = (osm_type, osm_id)

        previous = unique_records.get(key)

        if previous is None:

            unique_records[key] = record

        elif (
            record["retrieved_at"]
            > previous["retrieved_at"]
        ):

            unique_records[key] = record

        elif (
            record["retrieved_at"]
            == previous["retrieved_at"]
        ):

            comparable_fields = [
                field
                for field in record
                if field != "location"
            ]

            if any(
                record[field] != previous[field]
                for field in comparable_fields
            ):

                raise ValueError(
                    f"Conflicting OSM records: {key}"
                )

    records = list(unique_records.values())

    insert_records(
        conn,
        table,
        records,
        batch_size,
        ["osm_type", "osm_id"],
    )

    result = conn.execute(
        select(
            table.c.osm_type,
            table.c.osm_id,
            table.c.place_id,
        )
    )

    place_map = {
        (row.osm_type, row.osm_id): row.place_id
        for row in result
    }

    missing = (
        set(unique_records)
        - set(place_map)
    )

    if missing:

        raise RuntimeError(
            f"Missing database place IDs: "
            f"{len(missing)}"
        )

    print(
        f"[PASS] Source place rows: "
        f"{len(dataframe):,}"
    )

    print(
        f"[PASS] Unique OSM places processed: "
        f"{len(records):,}"
    )

    return place_map


# ==========================================================
# STEP 262: DESTINATION-PLACE ASSOCIATIONS
# ==========================================================

def load_destination_places(
    conn,
    dataframe,
    destination_map,
    place_map,
    batch_size=1000,
):

    unique_links = set()

    for row in dataframe.to_dict("records"):

        destination = require(
            to_text(row["destination"]),
            "destination",
        )

        osm_key = (
            to_text(row["osm_type"]),
            to_int(row["osm_id"]),
        )

        if destination not in destination_map:

            raise ValueError(
                f"Unknown destination: {destination}"
            )

        if osm_key not in place_map:

            raise ValueError(
                f"Unknown OSM identity: {osm_key}"
            )

        unique_links.add((
            destination_map[destination],
            place_map[osm_key],
        ))

    records = [
        {
            "destination_id": destination_id,
            "place_id": place_id,
        }
        for destination_id, place_id
        in sorted(unique_links)
    ]

    insert_records(
        conn,
        DestinationPlace.__table__,
        records,
        batch_size,
        ["destination_id", "place_id"],
    )

    print(
        f"[PASS] Destination-place links processed: "
        f"{len(records):,}"
    )

    return len(records)


# ==========================================================
# STEP 263: DESTINATION FEATURES
# ==========================================================

def load_destination_features(
    conn,
    dataframe,
    batch_size=1000,
):

    table = DestinationFeature.__table__

    records = []

    for row in dataframe.to_dict("records"):

        record = {}

        for column in table.columns:

            name = column.name

            if name not in row:

                raise ValueError(
                    f"Missing feature column: {name}"
                )

            value = row[name]

            if isinstance(column.type, Boolean):

                converted = to_bool(value)

            elif isinstance(column.type, Integer):

                converted = to_int(value)

            elif isinstance(column.type, Float):

                converted = to_float(value)

            else:

                converted = to_text(value)

            if not column.nullable:

                require(converted, name)

            record[name] = converted

        records.append(record)

    insert_records(
        conn,
        table,
        records,
        batch_size,
        ["destination_id"],
    )

    print(
        f"[PASS] Destination features processed: "
        f"{len(records):,}"
    )


# ==========================================================
# DATABASE ROW COUNTS
# ==========================================================

def get_table_counts(conn):

    models = [
        Destination,
        CollectionArea,
        Place,
        DestinationPlace,
        DestinationFeature,
    ]

    counts = {}

    for model in models:

        table = model.__table__

        count = conn.execute(
            select(func.count()).select_from(table)
        ).scalar_one()

        counts[table.name] = count

    return counts
