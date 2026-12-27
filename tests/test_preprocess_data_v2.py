
import sys
from pathlib import Path

import pandas as pd
import pytest


SCRIPTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "scripts"
)

sys.path.insert(0, str(SCRIPTS_DIR))

import preprocess_data_v2 as processor


def make_record(**changes):
    record = {
        "place_id": "node_1",
        "destination": "Puri",
        "name": "Example Restaurant",
        "category": "restaurant",
        "latitude": 19.8135,
        "longitude": 85.8312,
        "cuisine": "seafood",
        "opening_hours": "09:00-22:00",
        "website": "https://example.com",
        "source": "OpenStreetMap",
        "retrieved_at": "2026-12-26T00:00:00Z",
        "osm_type": "node",
        "osm_id": 1,
    }

    record.update(changes)

    return record


def clean(*records):
    return processor.clean_data(
        pd.DataFrame(records),
        {"Puri", "Goa"},
    )


def test_valid_record_preserved():
    result, report = clean(make_record())

    assert len(result) == 1
    assert report["total_removed"] == 0


def test_missing_columns_rejected():
    with pytest.raises(ValueError):
        processor.clean_data(
            pd.DataFrame({"name": ["Example"]}),
            {"Puri"},
        )


def test_text_normalization():
    result, _ = clean(
        make_record(
            name="  Example   Restaurant  "
        )
    )

    assert (
        result.iloc[0]["name"]
        == "Example Restaurant"
    )


def test_category_standardization():
    result, _ = clean(
        make_record(category=" RESTAURANT ")
    )

    assert result.iloc[0]["category"] == "restaurant"

    assert result.iloc[0]["category_group"] == "food"


def test_unknown_destination_removed():
    result, report = clean(
        make_record(destination="Unknown")
    )

    assert result.empty
    assert report["invalid_destinations_removed"] == 1


@pytest.mark.parametrize(
    "latitude,longitude",
    [
        (100, 85),
        (19, 200),
        (None, 85),
        ("invalid", 85),
    ],
)
def test_invalid_coordinates_removed(
    latitude,
    longitude,
):
    result, report = clean(
        make_record(
            latitude=latitude,
            longitude=longitude,
        )
    )

    assert result.empty
    assert report["invalid_coordinates_removed"] == 1


def test_invalid_osm_type_removed():
    result, report = clean(
        make_record(osm_type="invalid")
    )

    assert result.empty
    assert report["invalid_osm_identity_removed"] == 1


def test_negative_osm_id_removed():
    result, _ = clean(
        make_record(osm_id=-1)
    )

    assert result.empty


def test_fractional_osm_id_removed():
    result, _ = clean(
        make_record(osm_id=1.5)
    )

    assert result.empty


def test_mismatched_place_id_removed():
    result, report = clean(
        make_record(place_id="way_99")
    )

    assert result.empty
    assert report["mismatched_ids_removed"] == 1


def test_invalid_source_removed():
    result, report = clean(
        make_record(source="Unknown")
    )

    assert result.empty
    assert report["invalid_provenance_removed"] == 1


def test_invalid_timestamp_removed():
    result, _ = clean(
        make_record(retrieved_at="invalid")
    )

    assert result.empty


def test_unsupported_category_removed():
    result, report = clean(
        make_record(category="school")
    )

    assert result.empty
    assert report["unsupported_categories_removed"] == 1


def test_missing_name_preserved():
    result, _ = clean(
        make_record(name=None)
    )

    assert len(result) == 1
    assert not bool(result.iloc[0]["has_name"])


def test_missing_cuisine_marked_unknown():
    result, _ = clean(
        make_record(cuisine=None)
    )

    assert result.iloc[0]["cuisine"] == "unknown"
    assert not bool(result.iloc[0]["has_cuisine"])


def test_missing_opening_hours_preserved():
    result, _ = clean(
        make_record(opening_hours=None)
    )

    assert pd.isna(result.iloc[0]["opening_hours"])

    assert not bool(
        result.iloc[0]["has_opening_hours"]
    )


def test_complete_metadata_score():
    result, _ = clean(make_record())

    assert result.iloc[0]["metadata_score"] == 4


def test_empty_metadata_score():
    result, _ = clean(
        make_record(
            name=None,
            cuisine=None,
            opening_hours=None,
            website=None,
        )
    )

    assert result.iloc[0]["metadata_score"] == 0


def test_exact_duplicate_removed():
    result, report = clean(
        make_record(),
        make_record(),
    )

    assert len(result) == 1
    assert report["exact_duplicates_removed"] == 1


def test_duplicate_prefers_complete_metadata():
    result, _ = clean(
        make_record(
            website=None,
            cuisine=None,
        ),
        make_record(),
    )

    assert len(result) == 1
    assert result.iloc[0]["metadata_score"] == 4


def test_duplicate_prefers_newer_timestamp():
    result, _ = clean(
        make_record(
            name="Old Name",
            retrieved_at="2025-01-01T00:00:00Z",
        ),
        make_record(
            name="New Name",
            retrieved_at="2026-01-01T00:00:00Z",
        ),
    )

    assert result.iloc[0]["name"] == "New Name"


def test_same_name_different_objects_preserved():
    result, _ = clean(
        make_record(),
        make_record(
            place_id="node_2",
            osm_id=2,
        ),
    )

    assert len(result) == 2


def test_cross_destination_association_preserved():
    result, report = clean(
        make_record(destination="Puri"),
        make_record(destination="Goa"),
    )

    assert len(result) == 2
    assert report["unique_osm_objects"] == 1
    assert report["cross_area_repeated_records"] == 1


@pytest.mark.parametrize(
    "category,expected_group",
    [
        ("restaurant", "food"),
        ("nightclub", "nightlife"),
        ("hotel", "accommodation"),
        ("museum", "attraction"),
        ("motorcycle_rental", "rental"),
        ("bus_stop", "transport"),
        ("unknown", "other"),
    ],
)
def test_category_group_mapping(
    category,
    expected_group,
):
    assert (
        processor.group_category(category)
        == expected_group
    )
