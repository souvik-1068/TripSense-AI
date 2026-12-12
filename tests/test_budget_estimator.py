
import pytest
import pandas as pd

from services.budget_estimator import BudgetEstimator


@pytest.fixture(scope="module")
def estimator():
    return BudgetEstimator()


# Test 1: Dataset loading

def test_dataset_loaded(estimator):
    assert len(estimator.costs) == 5


# Test 2: Supported destinations

def test_available_destinations(estimator):
    assert set(estimator.available_destinations()) == {
        "Goa", "Puri", "Jaipur",
        "Manali", "Darjeeling"
    }


# Test 3: Known Goa trip calculation

def test_goa_trip_estimate(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=2,
        transport_mode="scooty",
        nightlife_outings=1
    )

    assert result["total_cost"] == pytest.approx(14960)
    assert result["cost_per_person"] == pytest.approx(7480)


# Test 4: Accommodation sharing

def test_room_calculation(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=3
    )

    assert result["rooms"] == 2
    assert result["nights"] == 3
    assert result["breakdown"]["accommodation"] == 7200


# Test 5: Scooty transportation

def test_scooty_transport(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=3,
        transport_mode="scooty"
    )

    assert result["vehicles"] == 2
    assert result["breakdown"]["local_transport"] == 4400


# Test 6: Public transportation

def test_public_transport(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=2,
        transport_mode="public"
    )

    assert result["breakdown"]["local_transport"] == 2000


# Test 7: Taxi transportation

def test_taxi_transport(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=5,
        transport_mode="taxi"
    )

    assert result["vehicles"] == 2
    assert result["breakdown"]["local_transport"] == 7200


# Test 8: Travel style comparison

def test_travel_styles(estimator):
    results = []

    for style in ["budget", "standard", "premium"]:
        result = estimator.estimate(
            destination="Goa",
            days=4,
            travelers=2,
            travel_style=style
        )

        results.append(result["total_cost"])

    assert results[0] < results[1] < results[2]


# Test 9: Budget compliance

def test_within_budget(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=2,
        transport_mode="scooty",
        nightlife_outings=1,
        total_budget=15000
    )

    assert result["within_budget"] is True
    assert result["remaining_budget"] == 40


# Test 10: Insufficient budget

def test_over_budget(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=2,
        transport_mode="scooty",
        nightlife_outings=1,
        total_budget=10000
    )

    assert result["within_budget"] is False
    assert result["remaining_budget"] == -4960


# Test 11: Contingency buffer

def test_buffer_calculation(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=3,
        buffer_percent=15
    )

    assert result["buffer_cost"] == pytest.approx(
        result["subtotal"] * 0.15
    )


# Test 12: Intercity transportation

def test_intercity_cost(estimator):
    result = estimator.estimate(
        destination="Goa",
        days=3,
        intercity_cost=2000
    )

    assert result["breakdown"]["intercity_transport"] == 2000


# Test 13: Single-day trip

def test_single_day_trip(estimator):
    result = estimator.estimate(
        destination="Puri",
        days=1,
        travelers=1
    )

    assert result["nights"] == 0
    assert result["rooms"] == 0
    assert result["breakdown"]["accommodation"] == 0
    assert result["total_cost"] == pytest.approx(715)


# Test 14: Unsupported destination

def test_unknown_destination(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("Mumbai", days=3)


# Test 15: Invalid duration

def test_invalid_days(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("Goa", days=0)


# Test 16: Invalid traveler count

def test_invalid_travelers(estimator):
    with pytest.raises(ValueError):
        estimator.estimate("Goa", days=3, travelers=0)


# Test 17: Invalid travel style

def test_invalid_style(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            travel_style="unknown"
        )


# Test 18: Invalid transportation

def test_invalid_transport(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            transport_mode="unknown"
        )


# Test 19: Invalid nightlife outings

def test_invalid_nightlife(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            nightlife_outings=4
        )


# Test 20: Negative intercity cost

def test_negative_intercity_cost(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            intercity_cost=-100
        )


# Test 21: Invalid buffer

def test_invalid_buffer(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            buffer_percent=110
        )


# Test 22: Negative budget

def test_negative_budget(estimator):
    with pytest.raises(ValueError):
        estimator.estimate(
            "Goa",
            days=3,
            total_budget=-100
        )


# Test 23: Missing dataset columns

def test_missing_columns(tmp_path):
    path = tmp_path / "invalid_costs.csv"

    pd.DataFrame({
        "destination": ["Goa"]
    }).to_csv(path, index=False)

    with pytest.raises(ValueError):
        BudgetEstimator(costs_path=path)


# Test 24: Negative dataset prices

def test_negative_dataset_price(estimator, tmp_path):
    data = estimator.costs.copy()
    data.loc[0, "hotel_per_night"] = -500

    path = tmp_path / "negative_costs.csv"
    data.to_csv(path, index=False)

    with pytest.raises(ValueError):
        BudgetEstimator(costs_path=path)


# Test 25: Duplicate destinations

def test_duplicate_destinations(estimator, tmp_path):
    data = pd.concat(
        [estimator.costs, estimator.costs.iloc[[0]]],
        ignore_index=True
    )

    path = tmp_path / "duplicate_costs.csv"
    data.to_csv(path, index=False)

    with pytest.raises(ValueError):
        BudgetEstimator(costs_path=path)


# Test 26: Missing price values

def test_missing_price(estimator, tmp_path):
    data = estimator.costs.copy()
    data.loc[0, "food_per_day"] = float("nan")

    path = tmp_path / "missing_prices.csv"
    data.to_csv(path, index=False)

    with pytest.raises(ValueError):
        BudgetEstimator(costs_path=path)


# Test 27: Case-insensitive destination matching

def test_destination_normalization(estimator):
    result = estimator.estimate(
        destination="  gOA  ",
        days=3
    )

    assert result["destination"] == "Goa"


# Test 28: Expense breakdown consistency

def test_breakdown_consistency(estimator):
    result = estimator.estimate("Goa", days=4)

    assert sum(result["breakdown"].values()) == pytest.approx(
        result["subtotal"]
    )

    assert result["subtotal"] + result["buffer_cost"] == pytest.approx(
        result["total_cost"]
    )
