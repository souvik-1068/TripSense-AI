import hashlib
import json
import os
import sys

from pathlib import Path
from time import perf_counter

import numpy as np


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT))

from services.embedding_encoder import (
    EmbeddingEncoder,
    MODEL_NAME,
    MODEL_REVISION,
    EMBEDDING_DIMENSION,
)


DATA = ROOT / "data/semantic"

CORPUS = DATA / "semantic_documents.jsonl"

VECTORS = DATA / "semantic_embeddings.npy"

MANIFEST = DATA / "embedding_manifest.json"

BATCH_SIZE = 32

CHECKPOINT_SIZE = 256


def save_manifest(metadata):

    temporary = MANIFEST.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    os.replace(temporary, MANIFEST)


def main():

    corpus_bytes = CORPUS.read_bytes()

    corpus_hash = hashlib.sha256(
        corpus_bytes
    ).hexdigest()

    documents = [
        json.loads(line)
        for line in corpus_bytes.decode(
            "utf-8"
        ).splitlines()
        if line.strip()
    ]

    total = len(documents)

    if total == 0:

        raise ValueError("Corpus is empty")

    configuration = {
        "model": MODEL_NAME,
        "model_revision": MODEL_REVISION,
        "dimension": EMBEDDING_DIMENSION,
        "dtype": "float32",
        "normalized": True,
        "corpus_sha256": corpus_hash,
        "document_count": total,
    }

    shape = (
        total,
        EMBEDDING_DIMENSION,
    )

    if MANIFEST.exists():

        metadata = json.loads(
            MANIFEST.read_text(encoding="utf-8")
        )

        for key, value in configuration.items():

            if metadata.get(key) != value:

                raise RuntimeError(
                    f"Checkpoint mismatch: {key}"
                )

        vectors = np.lib.format.open_memmap(
            VECTORS,
            mode="r+",
        )

        if (
            vectors.shape != shape
            or vectors.dtype != np.float32
        ):

            raise RuntimeError(
                "Checkpoint vector format mismatch"
            )

        completed = metadata["completed"]

        if not 0 <= completed <= total:

            raise RuntimeError(
                "Invalid checkpoint position"
            )

    else:

        if VECTORS.exists():

            raise RuntimeError(
                "Vector file exists without manifest"
            )

        vectors = np.lib.format.open_memmap(
            VECTORS,
            mode="w+",
            dtype=np.float32,
            shape=shape,
        )

        vectors.flush()

        metadata = {
            **configuration,
            "completed": 0,
        }

        completed = 0

        save_manifest(metadata)

    print("SEMANTIC EMBEDDING GENERATION")
    print("=" * 50)

    print("Model:", MODEL_NAME)

    print("Documents:", total)

    print("Previously completed:", completed)

    if completed == total:

        print("All embeddings already generated")
        return

    encoder = EmbeddingEncoder()

    started = perf_counter()

    initial_completed = completed

    for start in range(
        completed,
        total,
        CHECKPOINT_SIZE,
    ):

        end = min(
            start + CHECKPOINT_SIZE,
            total,
        )

        texts = [
            document["text"]
            for document in documents[start:end]
        ]

        batch = encoder.encode_documents(
            texts,
            batch_size=BATCH_SIZE,
        )

        vectors[start:end] = batch

        vectors.flush()

        metadata["completed"] = end

        save_manifest(metadata)

        elapsed = perf_counter() - started

        processed = end - initial_completed

        rate = processed / max(elapsed, 0.001)

        remaining = (total - end) / rate

        print(
            f"{end:,}/{total:,} "
            f"({end / total * 100:.2f}%) | "
            f"{rate:.2f} docs/sec | "
            f"ETA: {remaining / 60:.1f} min",
            flush=True,
        )

    print(
        "Elapsed minutes:",
        round(
            (perf_counter() - started) / 60,
            2,
        ),
    )

    print("EMBEDDING GENERATION: COMPLETE")


if __name__ == "__main__":

    main()