
import sys
from pathlib import Path

import pytest


SCRIPTS_DIR = (
    Path(__file__).resolve().parents[1]
    / "scripts"
)

sys.path.insert(0, str(SCRIPTS_DIR))

import validate_datasets_v2 as validator


@pytest.fixture(scope="module")
def datasets():
    return validator.load_datasets()


@pytest.fixture(scope="module")
def validation_result(datasets):
    return validator.run_validation(datasets)


# ==================================================
# REPORT BEHAVIOR
# ==================================================

def test_successful_validation_report():
    report = validator.ValidationReport()

    report.check("Example check", True)

    result = report.to_dict()

    assert result["passed"] == 1
    assert result["failed"] == 0
    assert result["valid"] is True


def test_failed_validation_report():
    report = validator.ValidationReport()

    report.check("Example check", False)

    result = report.to_dict()

    assert result["failed"] == 1
    assert result["valid"] is False


def test_warning_does_not_invalidate_report():
    report = validator.ValidationReport()

    report.check(
        "Collection target",
        False,
        severity="warning",
    )

    result = report.to_dict()

    assert result["warnings"] == 1
    assert result["valid"] is True


# ==================================================
# ACTUAL DATASET INTEGRATION
# ==================================================

def test_all_datasets_loaded(datasets):
    assert len(datasets) == 6

    for dataset in datasets.values():
        assert not dataset.empty


def test_complete_dataset_validation(
    validation_result,
):
    failures = [
        check
        for check in validation_result["checks"]
        if check["status"] == "FAIL"
    ]

    assert validation_result["valid"], failures


def test_minimum_destination_count(datasets):
    assert len(datasets["catalog"]) >= 100


def test_minimum_geographic_coverage(datasets):
    assert (
        datasets["cleaned"]["destination"]
        .nunique()
        >= 25
    )


def test_catalog_feature_row_count(datasets):
    assert (
        len(datasets["catalog"])
        == len(datasets["destinations"])
    )


def test_named_place_feature_count(datasets):
    assert (
        len(datasets["places"])
        == datasets["cleaned"]["has_name"].sum()
    )


def test_no_duplicate_cleaned_objects(datasets):
    assert not datasets["cleaned"].duplicated(
        ["destination", "place_id"]
    ).any()


# ==================================================
# CORRUPTION DETECTION
# ==================================================

def test_invalid_coordinate_detected(datasets):
    cleaned = datasets["cleaned"].copy()

    cleaned.loc[
        cleaned.index[0],
        "latitude",
    ] = 100

    report = validator.ValidationReport()

    validator.validate_geographic_data(
        datasets["raw"],
        cleaned,
        datasets["catalog"],
        datasets["areas"],
        report,
    )

    result = report.to_dict()

    assert any(
        item["check"] == "Valid geographic coordinates"
        and item["status"] == "FAIL"
        for item in result["checks"]
    )


def test_incorrect_category_group_detected(datasets):
    cleaned = datasets["cleaned"].copy()

    cleaned.loc[
        cleaned.index[0],
        "category_group",
    ] = "invalid"

    report = validator.ValidationReport()

    validator.validate_geographic_data(
        datasets["raw"],
        cleaned,
        datasets["catalog"],
        datasets["areas"],
        report,
    )

    assert any(
        item["check"] == "Consistent category grouping"
        and item["status"] == "FAIL"
        for item in report.checks
    )


def test_incorrect_metadata_score_detected(datasets):
    cleaned = datasets["cleaned"].copy()

    cleaned.loc[
        cleaned.index[0],
        "metadata_score",
    ] = 99

    report = validator.ValidationReport()

    validator.validate_metadata(
        cleaned,
        report,
    )

    assert any(
        item["check"]
        == "Consistent metadata completeness score"
        and item["status"] == "FAIL"
        for item in report.checks
    )


def test_stale_destination_features_detected(datasets):
    features = datasets["destinations"].copy()

    mapped_index = features.index[
        features["has_osm_data"]
    ][0]

    features.loc[
        mapped_index,
        "place_density",
    ] += 100

    report = validator.ValidationReport()

    validator.validate_destination_features(
        features,
        datasets["catalog"],
        datasets["cleaned"],
        datasets["areas"],
        report,
    )

    assert any(
        item["check"]
        == "Destination feature reproducibility"
        and item["status"] == "FAIL"
        for item in report.checks
    )


def test_stale_place_text_detected(datasets):
    features = datasets["places"].copy()

    features.loc[
        features.index[0],
        "place_text",
    ] = "corrupted text"

    report = validator.ValidationReport()

    validator.validate_place_features(
        features,
        datasets["cleaned"],
        report,
    )

    assert any(
        item["check"]
        == "Place feature reproducibility"
        and item["status"] == "FAIL"
        for item in report.checks
    )
