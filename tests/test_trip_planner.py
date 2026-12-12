
import pytest

from services.trip_planner import TripPlanner


@pytest.fixture(scope="module")
def planner():
    return TripPlanner()


def test_planner_returns_results(planner):
    result = planner.plan(
        interests="beach nightlife seafood",
        total_budget=20000,
        days=4,
        travelers=2
    )

    assert len(result["recommendations"]) > 0


def test_budget_compliance(planner):
    result = planner.plan(
        interests="beach nature",
        total_budget=15000,
        days=3,
        travelers=2
    )

    for item in result["recommendations"]:
        assert item["estimated_cost"] <= 15000
        assert item["within_budget"] is True


def test_detailed_estimation(planner):
    result = planner.plan(
        interests="beach nightlife seafood",
        total_budget=20000,
        days=4,
        travelers=2,
        transport_mode="scooty",
        nightlife_outings=1,
        top_n=20
    )

    goa = next(
        item for item in result["recommendations"]
        if item["destination"] == "Goa"
    )

    assert goa["estimation_method"] == "detailed"
    assert goa["estimated_cost"] == pytest.approx(14960)
    assert goa["budget_breakdown"] is not None


def test_basic_estimation_fallback(planner):
    result = planner.plan(
        interests="beach relaxation family",
        total_budget=20000,
        days=3,
        travelers=2,
        top_n=20
    )

    digha = next(
        item for item in result["recommendations"]
        if item["destination"] == "Digha"
    )

    assert digha["estimation_method"] == "basic"
    assert digha["budget_breakdown"] is None
    assert digha["estimated_cost"] == pytest.approx(7920)


def test_insufficient_budget(planner):
    result = planner.plan(
        interests="beach",
        total_budget=1,
        days=3,
        travelers=2
    )

    assert result["recommendations"] == []


def test_include_over_budget(planner):
    result = planner.plan(
        interests="beach",
        total_budget=1,
        days=3,
        affordable_only=False
    )

    assert len(result["recommendations"]) > 0

    assert all(
        not item["within_budget"]
        for item in result["recommendations"]
    )


def test_top_n(planner):
    result = planner.plan(
        interests="nature",
        total_budget=50000,
        days=3,
        top_n=2
    )

    assert 0 < len(result["recommendations"]) <= 2


def test_cost_per_person(planner):
    result = planner.plan(
        interests="beach",
        total_budget=50000,
        days=3,
        travelers=3
    )

    assert result["recommendations"]

    for item in result["recommendations"]:
        assert item["cost_per_person"] == pytest.approx(
            round(item["estimated_cost"] / 3, 2)
        )


def test_sorted_recommendations(planner):
    result = planner.plan(
        interests="beach nature",
        total_budget=50000,
        days=3
    )

    scores = [
        item["recommendation_score"]
        for item in result["recommendations"]
    ]

    assert scores == sorted(scores, reverse=True)


def test_invalid_budget(planner):
    with pytest.raises(ValueError):
        planner.plan(
            interests="beach",
            total_budget=-100,
            days=3
        )


def test_invalid_travelers(planner):
    with pytest.raises(ValueError):
        planner.plan(
            interests="beach",
            total_budget=10000,
            days=3,
            travelers=0
        )


def test_unknown_interests(planner):
    result = planner.plan(
        interests="xyzabcunknown",
        total_budget=10000,
        days=3
    )

    assert result["recommendations"] == []


def test_shared_cost_candidate_not_excluded(planner):
    result = planner.plan(
        interests="beach nightlife seafood",
        total_budget=7500,
        days=4,
        travelers=1,
        transport_mode="public",
        top_n=20,
        affordable_only=False
    )

    destinations = [
        item["destination"]
        for item in result["recommendations"]
    ]

    # Goa's original catalog estimate is Rs. 12,000.
    # It must remain a candidate for detailed estimation.
    assert "Goa" in destinations
