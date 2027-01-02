import pytest

from scripts.evaluate_semantic_retrieval import (
    calculate_metrics,
)


def test_perfect_ranking():

    result = calculate_metrics(
        ["a", "b", "c"],
        {
            "a": 2,
            "b": 1,
            "c": 0,
        },
        k=3,
    )

    assert result["precision_at_k"] == (
        pytest.approx(2 / 3)
    )

    assert result["pooled_recall_at_k"] == 1

    assert result["mrr_at_k"] == 1

    assert result["ndcg_at_k"] == 1


def test_reciprocal_rank():

    result = calculate_metrics(
        ["a", "b", "c"],
        {
            "a": 0,
            "b": 2,
            "c": 1,
        },
        k=3,
    )

    assert result["mrr_at_k"] == 0.5

    assert result["ndcg_at_k"] < 1


def test_partial_recall():

    result = calculate_metrics(
        ["a", "b"],
        {
            "a": 2,
            "b": 0,
            "c": 2,
            "d": 1,
        },
        k=2,
    )

    assert result["precision_at_k"] == 0.5

    assert result["pooled_recall_at_k"] == (
        pytest.approx(1 / 3)
    )


def test_empty_retrieval():

    result = calculate_metrics(
        [],
        {"a": 2},
    )

    assert result["precision_at_k"] == 0

    assert result["pooled_recall_at_k"] == 0

    assert result["mrr_at_k"] == 0

    assert result["ndcg_at_k"] == 0


def test_no_relevant_documents():

    result = calculate_metrics(
        ["a"],
        {"a": 0},
    )

    assert result["precision_at_k"] == 0

    assert result["pooled_recall_at_k"] is None

    assert result["ndcg_at_k"] is None


def test_duplicate_results_rejected():

    with pytest.raises(ValueError):

        calculate_metrics(
            ["a", "a"],
            {"a": 2},
        )


def test_missing_judgment_rejected():

    with pytest.raises(KeyError):

        calculate_metrics(
            ["unknown"],
            {"a": 2},
        )