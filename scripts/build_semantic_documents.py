import csv
import hashlib
import json

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

DESTINATIONS = ROOT / "data/raw/destinations_v2.csv"

PLACES = ROOT / "data/processed/places_cleaned_v2.csv"

OUTPUT = ROOT / "data/semantic/semantic_documents.jsonl"


def clean(value):

    return " ".join(str(value or "").split())


def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def build_text(fields):

    parts = []

    for label, value in fields:

        value = clean(value)

        if value:

            parts.append(f"{label}: {value}.")

    return " ".join(parts)


def create_document(
    document_id,
    document_type,
    text,
    destination_id=None,
    osm_type=None,
    osm_id=None,
):

    return {
        "document_id": document_id,
        "document_type": document_type,
        "destination_id": destination_id,
        "osm_type": osm_type,
        "osm_id": osm_id,
        "text": text,
        "content_hash": hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest(),
    }


def build_documents():

    documents = []

    destinations = read_csv(DESTINATIONS)

    places = read_csv(PLACES)

    destination_names = {
        clean(row["destination"])
        for row in destinations
    }

    for row in destinations:

        destination_id = int(
            row["destination_id"]
        )

        text = build_text([
            ("Destination", row["destination"]),
            ("State", row["state"]),
            ("Category", row["category"]),
            ("Interests", row["interests"]),
            ("Best season", row["best_season"]),
        ])

        documents.append(
            create_document(
                document_id=f"destination:{destination_id}",
                document_type="destination",
                destination_id=destination_id,
                text=text,
            )
        )

    skipped_unnamed = 0

    for row in places:

        name = clean(row["name"])

        if not name:

            skipped_unnamed += 1
            continue

        destination = clean(row["destination"])

        if destination not in destination_names:

            raise ValueError(
                f"Unknown destination: {destination}"
            )

        osm_type = clean(row["osm_type"])

        osm_id = int(row["osm_id"])

        if osm_type not in {
            "node",
            "way",
            "relation",
        } or osm_id <= 0:

            raise ValueError("Invalid OSM identity")

        category = clean(
            row["category"]
        ).replace("_", " ")

        category_group = clean(
            row.get("category_group")
        ).replace("_", " ")

        text = build_text([
            ("Place", name),
            ("Category", category),
            ("Category group", category_group),
            ("Destination", destination),
            ("Cuisine", row.get("cuisine")),
        ])

        documents.append(
            create_document(
                document_id=f"osm:{osm_type}:{osm_id}",
                document_type="place",
                osm_type=osm_type,
                osm_id=osm_id,
                text=text,
            )
        )

    documents.sort(
        key=lambda document: document["document_id"]
    )

    return documents, skipped_unnamed


def validate_documents(documents):

    identities = set()

    for document in documents:

        identity = document["document_id"]

        if identity in identities:

            raise ValueError(
                f"Duplicate document: {identity}"
            )

        identities.add(identity)

        text = document["text"]

        if not text.strip():

            raise ValueError("Empty document")

        expected_hash = hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

        if document["content_hash"] != expected_hash:

            raise ValueError("Invalid content hash")

    destination_count = sum(
        document["document_type"] == "destination"
        for document in documents
    )

    if destination_count != 100:

        raise ValueError(
            f"Unexpected destination count: {destination_count}"
        )


def main():

    documents, skipped = build_documents()

    validate_documents(documents)

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT.open(
        "w",
        encoding="utf-8",
    ) as file:

        for document in documents:

            file.write(
                json.dumps(
                    document,
                    ensure_ascii=False,
                ) + "\n"
            )

    destination_count = sum(
        document["document_type"] == "destination"
        for document in documents
    )

    print("SEMANTIC CORPUS GENERATION")
    print("=" * 50)

    print("Destination documents:", destination_count)

    print(
        "Place documents:",
        len(documents) - destination_count,
    )

    print("Unnamed places skipped:", skipped)

    print("Total documents:", len(documents))

    print("Output:", OUTPUT)

    print("\nCORPUS VALIDATION: PASSED")


if __name__ == "__main__":

    main()