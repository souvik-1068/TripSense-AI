import argparse
import sys

from pathlib import Path

from sqlalchemy import select, text

from sqlalchemy.dialects.postgresql import insert


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from backend.database.session import get_engine

from backend.database.models import (
    Destination,
    Place,
    DestinationEmbedding,
    PlaceEmbedding,
)

from validate_semantic_embeddings import validate


BATCH_SIZE = 256


def upsert_batch(
    connection,
    model,
    records,
    primary_key,
):

    if not records:

        return

    table = model.__table__

    statement = insert(table)

    statement = statement.on_conflict_do_update(
        index_elements=[primary_key],

        set_={
            "embedding": statement.excluded.embedding,

            "document_text":
                statement.excluded.document_text,

            "content_hash":
                statement.excluded.content_hash,

            "model_name":
                statement.excluded.model_name,

            "model_revision":
                statement.excluded.model_revision,

            "embedded_at":
                statement.excluded.embedded_at,
        },

        where=(
            (
                table.c.content_hash
                != statement.excluded.content_hash
            )
            |
            (
                table.c.model_name
                != statement.excluded.model_name
            )
            |
            (
                table.c.model_revision
                != statement.excluded.model_revision
            )
        ),
    )

    connection.execute(
        statement,
        records,
    )


def migrate(commit=False):

    documents, vectors, manifest = validate()

    engine = get_engine()

    with engine.connect() as connection:

        transaction = connection.begin()

        try:

            connection.execute(
                text(
                    "SET LOCAL search_path "
                    "TO public, extensions"
                )
            )

            connection.execute(
                text(
                    "SELECT pg_advisory_xact_lock(1400336)"
                )
            )

            destination_ids = set(
                connection.execute(
                    select(Destination.destination_id)
                ).scalars()
            )

            place_ids = {
                (row.osm_type, row.osm_id): row.place_id

                for row in connection.execute(
                    select(
                        Place.osm_type,
                        Place.osm_id,
                        Place.place_id,
                    )
                )
            }

            destinations = []

            places = []

            expected_destinations = set()

            expected_places = set()

            embedded_at = connection.execute(
                text("SELECT now()")
            ).scalar_one()

            for index, document in enumerate(documents):

                record = {
                    "embedding": vectors[index].tolist(),

                    "document_text": document["text"],

                    "content_hash": document["content_hash"],

                    "model_name": manifest["model"],

                    "model_revision":
                        manifest["model_revision"],

                    "embedded_at": embedded_at,
                }

                if document["document_type"] == "destination":

                    identity = document["destination_id"]

                    if identity not in destination_ids:

                        raise ValueError(
                            f"Unknown destination: {identity}"
                        )

                    record["destination_id"] = identity

                    expected_destinations.add(identity)

                    destinations.append(record)

                elif document["document_type"] == "place":

                    identity = (
                        document["osm_type"],
                        document["osm_id"],
                    )

                    if identity not in place_ids:

                        raise ValueError(
                            f"Unknown OSM identity: {identity}"
                        )

                    place_id = place_ids[identity]

                    record["place_id"] = place_id

                    expected_places.add(place_id)

                    places.append(record)

                else:

                    raise ValueError(
                        "Unknown document type"
                    )

                if len(destinations) >= BATCH_SIZE:

                    upsert_batch(
                        connection,
                        DestinationEmbedding,
                        destinations,
                        "destination_id",
                    )

                    destinations.clear()

                if len(places) >= BATCH_SIZE:

                    upsert_batch(
                        connection,
                        PlaceEmbedding,
                        places,
                        "place_id",
                    )

                    places.clear()

                if (index + 1) % 2048 == 0:

                    print(
                        f"Processed {index + 1:,} documents",
                        flush=True,
                    )

            upsert_batch(
                connection,
                DestinationEmbedding,
                destinations,
                "destination_id",
            )

            upsert_batch(
                connection,
                PlaceEmbedding,
                places,
                "place_id",
            )

            actual_destinations = set(
                connection.execute(
                    select(
                        DestinationEmbedding.destination_id
                    )
                ).scalars()
            )

            actual_places = set(
                connection.execute(
                    select(PlaceEmbedding.place_id)
                ).scalars()
            )

            if actual_destinations != expected_destinations:

                raise RuntimeError(
                    "Destination embedding identity mismatch"
                )

            if actual_places != expected_places:

                raise RuntimeError(
                    "Place embedding identity mismatch"
                )

            print(
                "Destination embeddings:",
                len(actual_destinations),
            )

            print(
                "Place embeddings:",
                len(actual_places),
            )

            print(
                "Total embeddings:",
                len(actual_destinations)
                + len(actual_places),
            )

            if commit:

                transaction.commit()

                print("MIGRATION COMMITTED")

            else:

                transaction.rollback()

                print("DRY RUN PASSED — ROLLED BACK")

        except Exception:

            if transaction.is_active:

                transaction.rollback()

            raise


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    mode = parser.add_mutually_exclusive_group(
        required=True
    )

    mode.add_argument(
        "--dry-run",
        action="store_true",
    )

    mode.add_argument(
        "--commit",
        action="store_true",
    )

    arguments = parser.parse_args()

    migrate(commit=arguments.commit)