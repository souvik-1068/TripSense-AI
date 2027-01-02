import numpy as np


MODEL_NAME = "intfloat/multilingual-e5-small"

MODEL_REVISION = (
    "fd1525a9fd15316a2d503bf26ab031a61d056e98"
)

EMBEDDING_DIMENSION = 384

DEFAULT_BATCH_SIZE = 16


class EmbeddingEncoder:

    def __init__(
        self,
        *,
        model=None,
        local_files_only=True,
    ):

        self._model = model

        self.local_files_only = local_files_only

    def _get_model(self):

        if self._model is None:

            from sentence_transformers import (
                SentenceTransformer
            )

            self._model = SentenceTransformer(

                MODEL_NAME,

                revision=MODEL_REVISION,

                device="cpu",

                trust_remote_code=False,

                local_files_only=self.local_files_only,

                model_kwargs={
                    "use_safetensors": True,
                },
            )

        return self._model

    @staticmethod
    def _validate_texts(texts):

        if not isinstance(
            texts,
            (list, tuple),
        ):

            raise ValueError(
                "Texts must be a list or tuple."
            )

        if not texts:

            raise ValueError(
                "At least one text is required."
            )

        cleaned = []

        for text in texts:

            if (
                not isinstance(text, str)
                or not text.strip()
            ):

                raise ValueError(
                    "Each text must be a nonempty string."
                )

            cleaned.append(
                text.strip()
            )

        return cleaned

    def _encode(
        self,
        texts,
        prefix,
        batch_size,
    ):

        texts = self._validate_texts(
            texts
        )

        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or batch_size <= 0
        ):

            raise ValueError(
                "Batch size must be a positive integer."
            )

        prepared = [
            f"{prefix}: {text}"
            for text in texts
        ]

        embeddings = self._get_model().encode(

            prepared,

            batch_size=batch_size,

            normalize_embeddings=True,

            convert_to_numpy=True,

            show_progress_bar=False,
        )

        embeddings = np.asarray(
            embeddings,
            dtype=np.float32,
        )

        expected_shape = (
            len(texts),
            EMBEDDING_DIMENSION,
        )

        if embeddings.shape != expected_shape:

            raise RuntimeError(
                f"Unexpected embedding shape: "
                f"{embeddings.shape}"
            )

        if not np.isfinite(embeddings).all():

            raise RuntimeError(
                "Embeddings contain invalid values."
            )

        norms = np.linalg.norm(
            embeddings,
            axis=1,
        )

        if not np.allclose(
            norms,
            1.0,
            atol=1e-4,
            rtol=0,
        ):

            raise RuntimeError(
                "Embeddings are not normalized."
            )

        return embeddings

    def encode_queries(
        self,
        texts,
        batch_size=DEFAULT_BATCH_SIZE,
    ):

        return self._encode(
            texts,
            prefix="query",
            batch_size=batch_size,
        )

    def encode_documents(
        self,
        texts,
        batch_size=DEFAULT_BATCH_SIZE,
    ):

        return self._encode(
            texts,
            prefix="passage",
            batch_size=batch_size,
        )