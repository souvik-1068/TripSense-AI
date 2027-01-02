from unittest.mock import Mock

import numpy as np
import pytest

from services.embedding_encoder import (
    EmbeddingEncoder,
    EMBEDDING_DIMENSION,
)


@pytest.fixture
def model():

    model = Mock()

    def encode(texts, **kwargs):

        vectors = np.zeros(
            (
                len(texts),
                EMBEDDING_DIMENSION,
            ),
            dtype=np.float32,
        )

        vectors[:, 0] = 1.0

        return vectors

    model.encode.side_effect = encode

    return model


@pytest.fixture
def encoder(model):

    return EmbeddingEncoder(
        model=model
    )


def test_lazy_initialization():

    encoder = EmbeddingEncoder()

    assert encoder._model is None


def test_query_encoding(
    encoder,
    model,
):

    result = encoder.encode_queries(
        ["Mountain holiday"]
    )

    assert result.shape == (1, 384)

    assert result.dtype == np.float32

    assert (
        model.encode.call_args.args[0]
        == ["query: Mountain holiday"]
    )

    assert (
        model.encode.call_args.kwargs[
            "normalize_embeddings"
        ]
        is True
    )


def test_document_encoding(
    encoder,
    model,
):

    result = encoder.encode_documents(
        [
            "Manali mountains",
            "Goa beaches",
        ],
        batch_size=2,
    )

    assert result.shape == (2, 384)

    assert model.encode.call_args.args[0] == [
        "passage: Manali mountains",
        "passage: Goa beaches",
    ]

    assert (
        model.encode.call_args.kwargs[
            "batch_size"
        ] == 2
    )


@pytest.mark.parametrize(
    "texts",
    [
        [],
        "",
        None,
        [" "],
        [None],
        [123],
    ],
)
def test_invalid_texts(
    encoder,
    model,
    texts,
):

    with pytest.raises(ValueError):

        encoder.encode_queries(texts)

    model.encode.assert_not_called()


@pytest.mark.parametrize(
    "batch_size",
    [0, -1, True, 1.5],
)
def test_invalid_batch_size(
    encoder,
    batch_size,
):

    with pytest.raises(ValueError):

        encoder.encode_documents(
            ["Delhi"],
            batch_size=batch_size,
        )


def test_invalid_embedding_dimensions(
    encoder,
    model,
):

    model.encode.side_effect = None

    model.encode.return_value = np.zeros(
        (1, 100),
        dtype=np.float32,
    )

    with pytest.raises(
        RuntimeError,
        match="Unexpected embedding shape",
    ):

        encoder.encode_queries(
            ["Travel"]
        )


def test_nonfinite_embeddings(
    encoder,
    model,
):

    model.encode.side_effect = None

    model.encode.return_value = np.full(
        (1, 384),
        np.nan,
        dtype=np.float32,
    )

    with pytest.raises(
        RuntimeError,
        match="invalid values",
    ):

        encoder.encode_queries(
            ["Travel"]
        )


def test_non_normalized_embeddings(
    encoder,
    model,
):

    model.encode.side_effect = None

    model.encode.return_value = np.ones(
        (1, 384),
        dtype=np.float32,
    )

    with pytest.raises(
        RuntimeError,
        match="not normalized",
    ):

        encoder.encode_documents(
            ["Travel"]
        )