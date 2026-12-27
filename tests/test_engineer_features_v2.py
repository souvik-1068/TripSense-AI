
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


SCRIPTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "scripts"
)

sys.path.insert(0, str(SCRIPTS_DIR))

import engineer_features_v2 as engine


@pytest.fixture
def catalog():
    return pd.DataFrame([
        {
            "destination_id": 1,
            "destination": "Puri",
            "state": "Odisha",
            "category": "Beach",
            "interests": "beach seafood culture",
            "daily_budget": 1500,
            "ideal_days": 2,
            "best_season": "October-March",
        },
        {
            "destination_id": 2,
            "destination": "Leh",
            "state": "Ladakh",
            "category": "Adventure",
            "interests": "mountain trekking",
            "daily_budget": 3500,
            "ideal_days": 5,
            "best_season": "June-September",
        },
    ])


@pytest.fixture
def areas():
    return pd.DataFrame([
        {
            "destination": "Puri",
            "latitude": 19.8135,
            "longitude": 85.8312,
            "radius_m": 5000,
        }
    ])


@pytest.fixture
def places():
    return pd.DataFrame([
        {
            "place_id": "node_1",
            "destination": "Puri",
            "name": "Example Restaurant",
            "category": "restaurant",
            "category_group": "food",
            "cuisine": "seafood",
            "latitude": 19.8135,
            "longitude": 85.8312,
            "has_name": True,
            "has_cuisine": True,
            "has_opening_hours": False,
            "has_website": False,
        },
        {
            "place_id": "node_2",
            "destination": "Puri",
            "name": "Example Museum",
            "category": "museum",
            "category_group": "attraction",
            "cuisine": "unknown",
            "latitude": 19.82,
            "longitude": 85.84,
            "has_name": True,
            "has_cuisine": False,
            "has_opening_hours": True,
            "has_website": False,
        },
    ])


@pytest.fixture
def features(catalog, places, areas):
    return engine.engineer_destination_features(
        catalog,
        places,
        areas,
    ).set_index("destination")


def test_uniform_entropy():
    assert engine.normalized_entropy(
        [1, 1, 1, 1, 1, 1]
    ) == pytest.approx(1.0)


def test_concentrated_entropy():
    assert engine.normalized_entropy(
        [10, 0, 0, 0, 0, 0]
    ) == pytest.approx(0.0)


def test_empty_entropy():
    assert np.isnan(
        engine.normalized_entropy(
            [0, 0, 0, 0, 0, 0]
        )
    )


def test_negative_counts_rejected():
    with pytest.raises(ValueError):
        engine.normalized_entropy(
            [1, -1, 2]
        )


def test_all_destinations_preserved(features):
    assert len(features) == 2


def test_mapped_destination_flag(features):
    assert bool(
        features.loc["Puri", "has_osm_data"]
    )


def test_unmapped_destination_flag(features):
    assert not bool(
        features.loc["Leh", "has_osm_data"]
    )


def test_unknown_counts_preserved(features):
    assert pd.isna(
        features.loc["Leh", "total_places"]
    )


def test_total_place_count(features):
    assert features.loc[
        "Puri", "total_places"
    ] == 2


def test_category_counts(features):
    assert features.loc[
        "Puri", "food_count"
    ] == 1

    assert features.loc[
        "Puri", "attraction_count"
    ] == 1


def test_absent_category_count(features):
    assert features.loc[
        "Puri", "nightlife_count"
    ] == 0


def test_collection_area(features):
    assert features.loc[
        "Puri", "collection_area_km2"
    ] == pytest.approx(
        np.pi * 25
    )


def test_place_density(features):
    assert features.loc[
        "Puri", "place_density"
    ] == pytest.approx(
        2 / (np.pi * 25)
    )


def test_log_density(features):
    assert features.loc[
        "Puri", "log_place_density"
    ] == pytest.approx(
        np.log1p(2 / (np.pi * 25))
    )


def test_category_proportion(features):
    assert features.loc[
        "Puri", "food_proportion"
    ] == pytest.approx(0.5)


def test_category_proportions_sum_to_one(features):
    columns = [
        f"{group}_proportion"
        for group in engine.CATEGORY_GROUPS
    ]

    assert features.loc[
        "Puri", columns
    ].sum() == pytest.approx(1.0)


def test_metadata_coverage(features):
    assert features.loc[
        "Puri", "name_coverage"
    ] == pytest.approx(1.0)

    assert features.loc[
        "Puri", "opening_hours_coverage"
    ] == pytest.approx(0.5)


def test_destination_text(features):
    text = features.loc[
        "Puri", "destination_text"
    ]

    assert "puri" in text
    assert "seafood" in text
    assert "odisha" in text


def test_unmapped_destination_has_text(features):
    assert "trekking" in features.loc[
        "Leh", "destination_text"
    ]


def test_place_text(places):
    result = engine.engineer_place_features(
        places
    )

    text = result.iloc[0]["place_text"]

    assert "restaurant" in text
    assert "seafood" in text


def test_unknown_cuisine_excluded(places):
    result = engine.engineer_place_features(
        places
    )

    assert "unknown" not in (
        result.iloc[1]["place_text"]
    )


def test_unnamed_places_excluded(places):
    places.loc[0, "has_name"] = False

    result = engine.engineer_place_features(
        places
    )

    assert len(result) == 1


def test_duplicate_places_rejected(
    catalog,
    places,
    areas,
):
    duplicated = pd.concat(
        [places, places],
        ignore_index=True,
    )

    with pytest.raises(ValueError):
        engine.engineer_destination_features(
            catalog,
            duplicated,
            areas,
        )


def test_unknown_destination_rejected(
    catalog,
    places,
    areas,
):
    places.loc[0, "destination"] = "Unknown"

    with pytest.raises(ValueError):
        engine.engineer_destination_features(
            catalog,
            places,
            areas,
        )


def test_invalid_radius_rejected(
    catalog,
    places,
    areas,
):
    areas.loc[0, "radius_m"] = 0

    with pytest.raises(ValueError):
        engine.engineer_destination_features(
            catalog,
            places,
            areas,
        )


def test_feature_validation(features):
    engine.validate_features(
        features.reset_index()
    )
