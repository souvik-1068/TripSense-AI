
import pandas as pd
import pytest

from scripts.prepare_food_places import (
    clean_cuisine,
    prepare_food_places
)


@pytest.fixture
def raw_places():

    records = [
        ("node/1", "Seafood House", "restaurant",
         "food", 15.5, "seafood;north_indian"),

        ("node/2", None, "restaurant",
         "food", 15.5, "indian"),

        ("node/3", "Invalid Location", "cafe",
         "food", 100, "coffee"),

        ("node/4", "Test Hotel", "hotel",
         "accommodation", 15.5, "unknown"),

        ("node/5", "Sunset Pub", "pub",
         "nightlife", 15.5, "unknown"),

        ("node/1", "Seafood House", "restaurant",
         "food", 15.5, "seafood;north_indian")
    ]

    return pd.DataFrame([
        {
            "place_id": pid,
            "destination": "Goa",
            "name": name,
            "category": category,
            "category_group": group,
            "latitude": lat,
            "longitude": 73.7,
            "cuisine": cuisine,
            "opening_hours": None,
            "website": None,
            "source": "synthetic_test",
            "retrieved_at": "2026-01-01"
        }
        for pid, name, category, group, lat, cuisine
        in records
    ])


def test_clean_cuisine():

    assert clean_cuisine(
        "Indian;seafood;north_indian"
    ) == "indian seafood north indian"


def test_missing_cuisine():

    assert clean_cuisine(None) == ""

    assert clean_cuisine("unknown") == ""


def test_preprocessing_filters(tmp_path, raw_places):

    input_path = tmp_path / "input.csv"
    output_path = tmp_path / "output.csv"

    raw_places.to_csv(input_path, index=False)

    result = prepare_food_places(
        input_path,
        output_path
    )

    assert len(result) == 2

    assert set(result["name"]) == {
        "Seafood House",
        "Sunset Pub"
    }


def test_feature_generation(tmp_path, raw_places):

    input_path = tmp_path / "input.csv"
    output_path = tmp_path / "output.csv"

    raw_places.to_csv(input_path, index=False)

    result = prepare_food_places(
        input_path,
        output_path
    )

    restaurant = result[
        result["name"] == "Seafood House"
    ].iloc[0]

    assert restaurant["combined_features"] == (
        "restaurant seafood north indian"
    )

    assert restaurant["metadata_score"] == pytest.approx(
        1 / 3
    )


def test_output_file_created(tmp_path, raw_places):

    input_path = tmp_path / "input.csv"
    output_path = tmp_path / "output.csv"

    raw_places.to_csv(input_path, index=False)

    prepare_food_places(input_path, output_path)

    assert output_path.exists()

    assert len(pd.read_csv(output_path)) == 2


def test_missing_required_column(tmp_path, raw_places):

    input_path = tmp_path / "input.csv"

    raw_places.drop(
        columns=["category"]
    ).to_csv(input_path, index=False)

    with pytest.raises(ValueError):

        prepare_food_places(
            input_path,
            tmp_path / "output.csv"
        )


def test_no_valid_establishments(tmp_path, raw_places):

    input_path = tmp_path / "input.csv"

    raw_places.iloc[[3]].to_csv(
        input_path,
        index=False
    )

    with pytest.raises(ValueError):

        prepare_food_places(
            input_path,
            tmp_path / "output.csv"
        )
