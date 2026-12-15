
import numpy as np
import pandas as pd
import pytest

from scripts.prepare_attraction_data import (
    prepare_attraction_data,
    CATEGORY_VISIT_MINUTES,
    FINAL_COLUMNS,
)


@pytest.fixture
def attraction_records():

    base = {
        "destination": "Jaipur",
        "category": "fort",
        "category_group": "attraction",
        "latitude": 26.9124,
        "longitude": 75.7873,
        "opening_hours": "09:00-17:00",
        "website": "https://example.com",
        "source": "OpenStreetMap",
        "retrieved_at": "2026-01-01"
    }

    valid_fort = {
        **base,
        "place_id": "node/1",
        "name": "Sample Fort"
    }

    return pd.DataFrame([
        valid_fort,

        {
            **base,
            "place_id": "node/2",
            "name": "Sample Museum",
            "category": "museum",
            "opening_hours": None,
            "website": None
        },

        # Duplicate
        valid_fort.copy(),

        # Missing name
        {
            **base,
            "place_id": "node/3",
            "name": None
        },

        # Invalid coordinates
        {
            **base,
            "place_id": "node/4",
            "name": "Invalid Location",
            "latitude": 95
        },

        # Non-attraction
        {
            **base,
            "place_id": "node/5",
            "name": "Sample Restaurant",
            "category": "restaurant",
            "category_group": "food"
        },

        # Placeholder name
        {
            **base,
            "place_id": "node/6",
            "name": "unknown"
        },

        # Missing destination
        {
            **base,
            "place_id": "node/7",
            "name": "Missing Destination",
            "destination": None
        },

        # Missing identifier
        {
            **base,
            "place_id": None,
            "name": "Missing Identifier"
        }
    ])


@pytest.fixture
def prepared_attractions(
    attraction_records,
    tmp_path
):

    input_path = tmp_path / "input.csv"
    output_path = tmp_path / "output.csv"

    attraction_records.to_csv(
        input_path,
        index=False
    )

    result = prepare_attraction_data(
        input_path=input_path,
        output_path=output_path
    )

    return result, output_path


def test_invalid_records_are_removed(
    prepared_attractions
):

    result, _ = prepared_attractions

    assert len(result) == 2

    assert set(result["place_id"]) == {
        "node/1",
        "node/2"
    }


def test_output_schema_and_export(
    prepared_attractions
):

    result, output_path = prepared_attractions

    assert list(result.columns) == list(FINAL_COLUMNS)

    assert output_path.is_file()

    exported = pd.read_csv(output_path)

    pd.testing.assert_frame_equal(
        result.reset_index(drop=True),
        exported.reset_index(drop=True),
        check_dtype=False
    )


def test_category_visit_duration(
    prepared_attractions
):

    result, _ = prepared_attractions

    for _, row in result.iterrows():

        assert row["estimated_visit_minutes"] == (
            CATEGORY_VISIT_MINUTES[row["category"]]
        )

        assert row["duration_status"] == (
            "heuristic_estimate"
        )


def test_interest_features(
    prepared_attractions
):

    result, _ = prepared_attractions

    fort = result.loc[
        result["category"] == "fort"
    ].iloc[0]

    assert "history" in fort["interest_tags"]

    assert "heritage" in fort["interest_tags"]

    assert "sample fort" in fort["combined_features"]


def test_metadata_scores(
    prepared_attractions
):

    result, _ = prepared_attractions

    fort = result.loc[
        result["category"] == "fort"
    ].iloc[0]

    museum = result.loc[
        result["category"] == "museum"
    ].iloc[0]

    assert fort["metadata_score"] == pytest.approx(1.0)

    assert museum["metadata_score"] == pytest.approx(
        1 / 3
    )


def test_unknown_entry_fees(
    prepared_attractions
):

    result, _ = prepared_attractions

    assert result["estimated_entry_fee_inr"].isna().all()

    assert (
        result["entry_fee_status"] == "unknown"
    ).all()


def test_opening_hours_status(
    prepared_attractions
):

    result, _ = prepared_attractions

    statuses = result.set_index(
        "place_id"
    )["opening_hours_status"]

    assert statuses["node/1"] == "recorded_unverified"

    assert statuses["node/2"] == "unknown"


def test_missing_required_column(
    attraction_records,
    tmp_path
):

    input_path = tmp_path / "invalid.csv"

    attraction_records.drop(
        columns=["latitude"]
    ).to_csv(
        input_path,
        index=False
    )

    with pytest.raises(ValueError):

        prepare_attraction_data(
            input_path=input_path,
            output_path=tmp_path / "output.csv"
        )


def test_empty_attraction_dataset(
    attraction_records,
    tmp_path
):

    input_path = tmp_path / "empty.csv"

    attraction_records.iloc[:0].to_csv(
        input_path,
        index=False
    )

    with pytest.raises(ValueError):

        prepare_attraction_data(
            input_path=input_path,
            output_path=tmp_path / "output.csv"
        )
