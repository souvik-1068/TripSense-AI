
import pandas as pd
import pytest

from scripts.prepare_transport_data import (
    prepare_transport_data,
    has_known_value,
    FINAL_COLUMNS
)


@pytest.fixture
def raw_transport_data(tmp_path):

    def make_record(
        place_id,
        name,
        category,
        group,
        latitude=15.5,
        longitude=73.8,
        website=None,
        opening_hours=None
    ):

        return {
            "place_id": place_id,
            "destination": "Goa",
            "name": name,
            "category": category,
            "category_group": group,
            "latitude": latitude,
            "longitude": longitude,
            "website": website,
            "opening_hours": opening_hours,
            "source": "synthetic_test",
            "retrieved_at": "2026-01-01"
        }

    records = [

        make_record(
            "node/1",
            "Bike Rental",
            "motorcycle_rental",
            "rental",
            website="https://example.com",
            opening_hours="09:00-18:00"
        ),

        make_record(
            "node/2",
            None,
            "motorcycle_rental",
            "rental"
        ),

        make_record(
            "node/3",
            None,
            "bus_stop",
            "transport"
        ),

        make_record(
            "node/4",
            "Invalid Coordinates",
            "taxi",
            "transport",
            latitude=100
        ),

        make_record(
            "node/5",
            "Restaurant",
            "restaurant",
            "food"
        ),

        make_record(
            "node/6",
            "Railway Station",
            "station",
            "transport"
        ),

        make_record(
            "node/1",
            "Bike Rental",
            "motorcycle_rental",
            "rental"
        ),

        make_record(
            "node/7",
            "Unknown",
            "bicycle_rental",
            "rental"
        ),

        make_record(
            None,
            "Missing Identifier",
            "taxi",
            "transport"
        )
    ]

    input_path = tmp_path / "places_cleaned.csv"

    output_path = tmp_path / "transport_places.csv"

    pd.DataFrame(records).to_csv(
        input_path,
        index=False
    )

    return input_path, output_path


@pytest.fixture
def processed_data(raw_transport_data):

    input_path, output_path = raw_transport_data

    return prepare_transport_data(
        input_path=input_path,
        output_path=output_path
    )


def test_final_record_count(processed_data):

    assert len(processed_data) == 3


def test_unnamed_rentals_removed(processed_data):

    rentals = processed_data[
        processed_data["category_group"]
        == "rental"
    ]

    assert len(rentals) == 1

    assert rentals["has_name"].all()


def test_unnamed_bus_stop_retained(processed_data):

    bus_stops = processed_data[
        processed_data["category"] == "bus_stop"
    ]

    assert len(bus_stops) == 1

    assert bus_stops.iloc[0]["display_name"] == (
        "Unnamed Bus Stop"
    )


def test_generated_name_flag(processed_data):

    bus_stop = processed_data[
        processed_data["category"] == "bus_stop"
    ].iloc[0]

    assert bool(bus_stop["name_is_generated"])

    assert not bool(bus_stop["has_name"])


def test_invalid_coordinates_removed(processed_data):

    assert processed_data["latitude"].between(
        -90, 90
    ).all()

    assert "node/4" not in (
        processed_data["place_id"].tolist()
    )


def test_non_transport_removed(processed_data):

    assert "restaurant" not in (
        processed_data["category"].tolist()
    )


def test_duplicate_records_removed(processed_data):

    assert not processed_data.duplicated(
        subset=["destination", "place_id"]
    ).any()


def test_missing_identifier_removed(processed_data):

    assert processed_data["place_id"].notna().all()


def test_complete_metadata_score(processed_data):

    rental = processed_data[
        processed_data["place_id"] == "node/1"
    ].iloc[0]

    assert rental["metadata_score"] == (
        pytest.approx(1.0)
    )


def test_missing_metadata_score(processed_data):

    bus_stop = processed_data[
        processed_data["category"] == "bus_stop"
    ].iloc[0]

    assert bus_stop["metadata_score"] == (
        pytest.approx(0.0)
    )


def test_partial_metadata_score(processed_data):

    station = processed_data[
        processed_data["category"] == "station"
    ].iloc[0]

    assert station["metadata_score"] == (
        pytest.approx(1 / 3)
    )


def test_final_columns(processed_data):

    assert list(processed_data.columns) == (
        FINAL_COLUMNS
    )


def test_output_file_created(raw_transport_data):

    input_path, output_path = raw_transport_data

    prepare_transport_data(
        input_path=input_path,
        output_path=output_path
    )

    assert output_path.exists()

    exported = pd.read_csv(output_path)

    assert len(exported) == 3


def test_missing_required_column(raw_transport_data):

    input_path, output_path = raw_transport_data

    df = pd.read_csv(input_path)

    df = df.drop(columns=["latitude"])

    df.to_csv(input_path, index=False)

    with pytest.raises(ValueError):

        prepare_transport_data(
            input_path=input_path,
            output_path=output_path
        )


def test_empty_valid_dataset(raw_transport_data):

    input_path, output_path = raw_transport_data

    df = pd.read_csv(input_path)

    df["category_group"] = "food"

    df.to_csv(input_path, index=False)

    with pytest.raises(ValueError):

        prepare_transport_data(
            input_path=input_path,
            output_path=output_path
        )


def test_metadata_placeholder_values():

    values = pd.Series([
        None,
        "",
        "Unknown",
        "None",
        "NaN",
        "Unnamed",
        "Valid Name"
    ])

    results = has_known_value(values)

    assert results.tolist() == [
        False,
        False,
        False,
        False,
        False,
        False,
        True
    ]


def test_numeric_missing_metadata():

    values = pd.Series([
        float("nan"),
        float("nan")
    ])

    results = has_known_value(values)

    assert results.tolist() == [
        False,
        False
    ]
