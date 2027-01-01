
from dataclasses import dataclass
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True, slots=True)
class MigrationSettings:

    catalog_path: Path = (
        PROJECT_ROOT
        / "data/raw/destinations_v2.csv"
    )

    feature_path: Path = (
        PROJECT_ROOT
        / "data/processed/destination_features_v2.csv"
    )

    places_path: Path = (
        PROJECT_ROOT
        / "data/processed/places_cleaned_v2.csv"
    )

    collection_areas_path: Path = (
        PROJECT_ROOT
        / "data/config/collection_areas.csv"
    )

    batch_size: int = 1000

    expected_destinations: int = 100

    expected_mapped_destinations: int = 25

    expected_feature_rows: int = 100

    expected_source_place_rows: int = 26205

    expected_collection_areas: int = 25

    def __post_init__(self):

        if self.batch_size <= 0:

            raise ValueError(
                "Batch size must be positive."
            )

    def validate_paths(self):

        for path in (
            self.catalog_path,
            self.feature_path,
            self.places_path,
            self.collection_areas_path,
        ):

            if not path.is_file():

                raise FileNotFoundError(
                    f"Migration source missing: {path}"
                )

            if path.stat().st_size == 0:

                raise ValueError(
                    f"Migration source is empty: {path}"
                )
