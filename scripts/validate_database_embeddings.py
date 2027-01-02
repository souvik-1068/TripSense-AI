import sys

from pathlib import Path

import numpy as np

from sqlalchemy import select, text


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from backend.database.session import get_engine

from backend.database.models import (
    DestinationEmbedding,
    PlaceEmbedding,
    Place,
)

from validate_semantic_embeddings import validate


def main():

    documents, vectors, manifest = validate()

    engine = get_engine()

    expected = {
        document["document_id"]: (
            index,
            document,
        )

        for index, document in enumerate(documents)
    }

    seen = set()

    with engine.begin() as connection:

        connection.execute(
            text(
                "SET LOCAL search_path "
                "TO public, extensions"
            )
        )

        destination_table = (
            DestinationEmbedding.__table__
        )

        place_table = PlaceEmbedding.__table__

        destination_query = select(
            destination_table
        )

        place_query = select(
            place_table,
            Place.osm_type,
            Place.osm_id,
        ).join(
            Place,
            place_table.c.place_id == Place.place_id,
        )

        for kind, statement in [
            ("destination", destination_query),
            ("place", place_query),
        ]:

            count = 0

            result = connection.execution_options(
                yield_per=256
            ).execute(statement)

            for row in result.mappings():

                if kind == "destination":

                    identity = (
                        f"destination:{row['destination_id']}"
                    )

                else:

                    identity = (
                        f"osm:{row['osm_type']}:{row['osm_id']}"
                    )

                if identity not in expected:

                    raise RuntimeError(
                        f"Unexpected embedding: {identity}"
                    )

                if identity in seen:

                    raise RuntimeError(
                        f"Duplicate embedding: {identity}"
                    )

                index, document = expected[identity]

                if row["content_hash"] != document["content_hash"]:

                    raise RuntimeError(
                        f"Content hash mismatch: {identity}"
                    )

                if row["document_text"] != document["text"]:

                    raise RuntimeError(
                        f"Document text mismatch: {identity}"
                    )

                if row["model_name"] != manifest["model"]:

                    raise RuntimeError(
                        f"Model mismatch: {identity}"
                    )

                if row["model_revision"] != manifest["model_revision"]:

                    raise RuntimeError(
                        f"Model revision mismatch: {identity}"
                    )

                actual = np.asarray(
                    row["embedding"],
                    dtype=np.float32,
                )

                if not np.array_equal(
                    actual,
                    vectors[index],
                ):

                    raise RuntimeError(
                        f"Vector mismatch: {identity}"
                    )

                seen.add(identity)

                count += 1

            print(
                f"[PASS] {kind}: {count:,} embeddings"
            )

        if seen != set(expected):

            raise RuntimeError(
                "Missing database embeddings"
            )

        sizes = connection.execute(
            text("""
                SELECT
                    pg_size_pretty(
                        pg_total_relation_size(
                            'tripsense.destination_embeddings'
                        )
                    ) AS destination_size,

                    pg_size_pretty(
                        pg_total_relation_size(
                            'tripsense.place_embeddings'
                        )
                    ) AS place_size,

                    pg_size_pretty(
                        pg_database_size(current_database())
                    ) AS database_size
            """)
        ).mappings().one()

        print("\nDATABASE STORAGE")

        for key, value in sizes.items():

            print(f"{key}: {value}")

    print(
        "\nTotal embeddings validated:",
        len(seen),
    )

    print("DATABASE EMBEDDING PARITY: PASSED")


if __name__ == "__main__":

    main()