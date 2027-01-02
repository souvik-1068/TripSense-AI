import json
import os

from unittest.mock import MagicMock, Mock

import numpy as np
import pytest

from sqlalchemy import bindparam, text

from backend.database.semantic_queries import (
    build_scope,
    build_search_statement,
    search_embeddings,
    validate_embedding,
    validate_query,
)

from services.semantic_search import (
    SemanticSearchService,
    reciprocal_rank_fusion,
)


@pytest.fixture
def vector():

    result = np.zeros(
        384,
        dtype=np.float32,
    )

    result[0] = 1.0

    return result


def test_valid_embedding(vector):

    result = validate_embedding(vector)

    assert result.shape == (384,)

    assert result.dtype == np.float32


@pytest.mark.parametrize(
    "value",
    [
        [],
        [1, 2, 3],
        np.zeros(384),
        np.ones(384),
        np.full(384, np.nan),
        np.full(384, np.inf),
    ],
)
def test_invalid_embeddings(value):

    with pytest.raises(ValueError):

        validate_embedding(value)


@pytest.mark.parametrize(
    "query",
    [
        None,
        "",
        "   ",
        123,
        "a" * 501,
    ],
)
def test_invalid_queries(query):

    with pytest.raises(ValueError):

        validate_query(query)


@pytest.mark.parametrize(
    "kind, filters",
    [
        ("invalid", {}),

        (
            "destination",
            {"max_daily_budget": -1},
        ),

        (
            "place",
            {"max_daily_budget": 1000},
        ),

        (
            "destination",
            {
                "latitude": 28,
                "longitude": 77,
                "radius_m": 5000,
            },
        ),

        (
            "place",
            {"latitude": 28},
        ),

        (
            "place",
            {
                "latitude": 100,
                "longitude": 77,
                "radius_m": 5000,
            },
        ),

        (
            "place",
            {
                "latitude": 28,
                "longitude": 77,
                "radius_m": 100001,
            },
        ),

        ("place", {"categories": []}),

        ("place", {"categories": [" "]}),

        ("place", {"destination_id": -1}),
    ],
)
def test_invalid_filters(kind, filters):

    with pytest.raises(ValueError):

        build_scope(
            kind,
            **filters,
        )


def test_parameterized_categories(vector):

    category = "restaurant' OR '1'='1"

    statement, parameters = (
        build_search_statement(
            "place",
            query_vector=vector,
            categories=[category],
        )
    )

    assert category not in statement.text

    assert parameters["categories"] == [
        category.lower()
    ]


def test_parameterized_keyword():

    query = "Delhi' OR '1'='1"

    statement, parameters = (
        build_search_statement(
            "place",
            mode="keyword",
            query_text=query,
        )
    )

    assert query not in statement.text

    assert parameters["query_text"] == query


def test_budget_filter(vector):

    statement, parameters = (
        build_search_statement(
            "destination",
            query_vector=vector,
            max_daily_budget=2500,
        )
    )

    assert "d.daily_budget <= :max_daily_budget" in (
        statement.text
    )

    assert parameters["max_daily_budget"] == 2500


def test_spatial_filter(vector):

    statement, parameters = (
        build_search_statement(
            "place",
            query_vector=vector,
            latitude=28.6139,
            longitude=77.209,
            radius_m=5000,
        )
    )

    assert "ST_DWithin" in statement.text

    assert parameters["radius_m"] == 5000


def test_rrf_combines_rankings():

    semantic = [
        {
            "document_id": "A",
            "semantic_score": 0.9,
        },
        {
            "document_id": "B",
            "semantic_score": 0.8,
        },
    ]

    keyword = [
        {
            "document_id": "B",
            "keyword_score": 0.7,
        },
        {
            "document_id": "C",
            "keyword_score": 0.5,
        },
    ]

    results = reciprocal_rank_fusion(
        semantic,
        keyword,
    )

    assert results[0]["document_id"] == "B"

    assert results[0]["semantic_rank"] == 2

    assert results[0]["keyword_rank"] == 1

    assert results[0]["rrf_score"] == (
        pytest.approx(
            1 / 62 + 1 / 61
        )
    )


def test_rrf_semantic_fallback():

    results = reciprocal_rank_fusion(
        [
            {"document_id": "A"},
            {"document_id": "B"},
        ],
        [],
    )

    assert [
        item["document_id"]
        for item in results
    ] == ["A", "B"]


def test_rrf_empty_results():

    assert reciprocal_rank_fusion(
        [],
        [],
    ) == []


def test_rrf_result_limit():

    results = reciprocal_rank_fusion(
        [
            {"document_id": "A"},
            {"document_id": "B"},
        ],
        [],
        limit=1,
    )

    assert len(results) == 1


def test_rrf_duplicate_rejection():

    with pytest.raises(ValueError):

        reciprocal_rank_fusion(
            [
                {"document_id": "A"},
                {"document_id": "A"},
            ],
            [],
        )


def test_hybrid_service(
    monkeypatch,
    vector,
):

    encoder = Mock()

    encoder.encode_queries.return_value = (
        vector.reshape(1, -1)
    )

    engine = MagicMock()

    retrieval = Mock(
        side_effect=[
            [
                {
                    "document_id": "A",
                    "semantic_score": 0.9,
                },
                {
                    "document_id": "B",
                    "semantic_score": 0.8,
                },
            ],
            [
                {
                    "document_id": "B",
                    "keyword_score": 0.7,
                },
            ],
        ]
    )

    monkeypatch.setattr(
        "services.semantic_search.search_embeddings",
        retrieval,
    )

    monkeypatch.setattr(
        "services.semantic_search.prepare_connection",
        Mock(),
    )

    service = SemanticSearchService(
        encoder=encoder,
        engine=engine,
    )

    result = service.search(
        "Mountain travel",
        mode="hybrid",
        limit=5,
        max_daily_budget=3000,
    )

    encoder.encode_queries.assert_called_once_with(
        ["Mountain travel"]
    )

    assert retrieval.call_count == 2

    for call in retrieval.call_args_list:

        assert call.kwargs[
            "max_daily_budget"
        ] == 3000

    assert result["results"][0][
        "document_id"
    ] == "B"


def test_keyword_mode_skips_inference(
    monkeypatch,
):

    encoder = Mock()

    engine = MagicMock()

    monkeypatch.setattr(
        "services.semantic_search.prepare_connection",
        Mock(),
    )

    monkeypatch.setattr(
        "services.semantic_search.search_embeddings",
        Mock(return_value=[]),
    )

    service = SemanticSearchService(
        encoder=encoder,
        engine=engine,
    )

    service.search(
        "Delhi",
        mode="keyword",
    )

    encoder.encode_queries.assert_not_called()


# ==================================================
# OPTIONAL LIVE DATABASE TESTS
# ==================================================

live_database = pytest.mark.skipif(
    os.getenv("TRIPSENSE_RUN_DB_TESTS") != "1",
    reason="Live database tests are opt-in.",
)


@pytest.fixture(scope="module")
def connection():

    from backend.database.session import get_engine

    from backend.database.spatial.queries import (
        prepare_connection,
    )

    with get_engine().begin() as conn:

        prepare_connection(conn)

        yield conn


@pytest.fixture(scope="module")
def delhi_vector(connection):

    value = connection.execute(
        text("""
            SELECT CAST(embedding AS text)
            FROM tripsense.destination_embeddings
            WHERE destination_id = 21
        """)
    ).scalar_one()

    return np.asarray(
        json.loads(value),
        dtype=np.float32,
    )


@live_database
def test_live_exact_self_similarity(
    connection,
    delhi_vector,
):

    result = search_embeddings(
        connection,
        "destination",
        query_vector=delhi_vector,
        limit=5,
    )

    assert result[0]["destination_id"] == 21

    assert result[0]["semantic_score"] == (
        pytest.approx(1.0, abs=1e-5)
    )


@live_database
def test_live_numpy_parity(
    connection,
    delhi_vector,
):

    rows = connection.execute(
        text("""
            SELECT
                destination_id,
                CAST(embedding AS text) AS vector
            FROM tripsense.destination_embeddings
        """)
    ).mappings().all()

    expected = {}

    for row in rows:

        vector = np.asarray(
            json.loads(row["vector"]),
            dtype=np.float64,
        )

        score = (
            np.dot(vector, delhi_vector)
            /
            (
                np.linalg.norm(vector)
                * np.linalg.norm(delhi_vector)
            )
        )

        expected[row["destination_id"]] = score

    actual = search_embeddings(
        connection,
        "destination",
        query_vector=delhi_vector,
        limit=10,
    )

    assert len(actual) == 10

    selected = set()

    for row in actual:

        identity = row["destination_id"]

        selected.add(identity)

        assert row["semantic_score"] == (
            pytest.approx(
                expected[identity],
                abs=1e-5,
            )
        )

    unselected = set(expected) - selected

    if unselected:

        assert min(
            expected[item]
            for item in selected
        ) >= max(
            expected[item]
            for item in unselected
        ) - 1e-5


@live_database
def test_live_filtered_places(
    connection,
    delhi_vector,
):

    results = search_embeddings(
        connection,
        "place",
        query_vector=delhi_vector,
        destination_id=21,
        categories=["restaurant"],
        latitude=28.6139,
        longitude=77.209,
        radius_m=5000,
        limit=10,
    )

    assert results

    assert all(
        item["category"] == "restaurant"
        for item in results
    )

    assert all(
        item["distance_m"] <= 5000
        for item in results
    )

    statement = text("""
        SELECT COUNT(*)
        FROM tripsense.destination_places
        WHERE destination_id = 21
          AND place_id IN :ids
    """).bindparams(
        bindparam("ids", expanding=True)
    )

    count = connection.execute(
        statement,
        {
            "ids": [
                item["place_id"]
                for item in results
            ],
        },
    ).scalar_one()

    assert count == len(results)


@live_database
def test_live_keyword_search(connection):

    results = search_embeddings(
        connection,
        "place",
        mode="keyword",
        query_text="Delhi restaurant",
        destination_id=21,
        categories=["restaurant"],
        limit=10,
    )

    assert results

    assert all(
        item["keyword_score"] > 0
        for item in results
    )


@live_database
def test_live_empty_search(
    connection,
    delhi_vector,
):

    results = search_embeddings(
        connection,
        "place",
        query_vector=delhi_vector,
        categories=["nonexistent_category"],
        limit=10,
    )

    assert results == []