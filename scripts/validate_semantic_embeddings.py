import hashlib
import json
import sys

from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.embedding_encoder import (
    MODEL_NAME,
    MODEL_REVISION,
    EMBEDDING_DIMENSION,
)


DATA = ROOT / "data/semantic"


def validate():

    corpus_bytes = (
        DATA / "semantic_documents.jsonl"
    ).read_bytes()

    documents = [
        json.loads(line)
        for line in corpus_bytes.decode(
            "utf-8"
        ).splitlines()
        if line.strip()
    ]

    manifest = json.loads(
        (DATA / "embedding_manifest.json")
        .read_text(encoding="utf-8")
    )

    vectors = np.load(
        DATA / "semantic_embeddings.npy",
        mmap_mode="r",
        allow_pickle=False,
    )

    total = len(documents)

    identities = {
        document["document_id"]
        for document in documents
    }

    checks = {
        "Nonempty corpus": total > 0,

        "Unique document identities":
            len(identities) == total,

        "Correct model":
            manifest["model"] == MODEL_NAME,

        "Correct model revision":
            manifest["model_revision"] == MODEL_REVISION,

        "Correct manifest dimensions":
            manifest["dimension"] == EMBEDDING_DIMENSION,

        "Matching corpus checksum":
            manifest["corpus_sha256"]
            == hashlib.sha256(corpus_bytes).hexdigest(),

        "Complete generation":
            manifest["completed"]
            == manifest["document_count"]
            == total,

        "Correct vector dimensions":
            vectors.shape == (
                total,
                EMBEDDING_DIMENSION,
            ),

        "Correct data type":
            vectors.dtype == np.float32,

        "Finite vector values":
            bool(np.isfinite(vectors).all()),

        "Normalized vectors":
            bool(np.allclose(
                np.linalg.norm(vectors, axis=1),
                1.0,
                atol=1e-4,
                rtol=0,
            )),
    }

    print("SEMANTIC EMBEDDING VALIDATION")
    print("=" * 50)

    for name, passed in checks.items():

        status = "PASS" if passed else "FAIL"

        print(f"[{status}] {name}")

    failed = sum(
        not passed
        for passed in checks.values()
    )

    print("\nDocuments:", total)

    print("Vector shape:", vectors.shape)

    print(
        "Raw vector size MiB:",
        round(vectors.nbytes / 1024**2, 2),
    )

    print("Checks executed:", len(checks))

    print("Checks failed:", failed)

    if failed:

        raise RuntimeError(
            "Embedding validation failed"
        )

    print("\nEMBEDDING VALIDATION: PASSED")

    return documents, vectors, manifest


if __name__ == "__main__":

    validate()