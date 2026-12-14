
import math
import re

from numbers import Real
from pathlib import Path

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = (
    BASE_DIR / "data/processed/transport_places.csv"
)


class TransportRecommender:

    CATEGORY_MAP = {
        "motorcycle_rental": [
            "motorcycle_rental"
        ],

        "scooty": [
            "motorcycle_rental"
        ],

        "motorcycle": [
            "motorcycle_rental"
        ],

        "bicycle": [
            "bicycle_rental"
        ],

        "bicycle_rental": [
            "bicycle_rental"
        ],

        "car_rental": [
            "car_rental"
        ],

        "bus_stop": [
            "bus_stop"
        ],

        "bus_station": [
            "bus_station"
        ],

        "bus": [
            "bus_stop",
            "bus_station"
        ],

        "train": [
            "station"
        ],

        "station": [
            "station"
        ],

        "taxi": [
            "taxi"
        ],

        "rental": [
            "motorcycle_rental",
            "bicycle_rental",
            "car_rental"
        ],

        "public_transport": [
            "bus_stop",
            "bus_station",
            "station"
        ],

        "transport": [
            "bus_stop",
            "bus_station",
            "station",
            "taxi"
        ],

        "all": [
            "motorcycle_rental",
            "bicycle_rental",
            "car_rental",
            "bus_stop",
            "bus_station",
            "station",
            "taxi"
        ]
    }

    RESULT_COLUMNS = [
        "place_id",
        "destination",
        "name",
        "display_name",
        "name_is_generated",
        "category",
        "category_label",
        "category_group",
        "latitude",
        "longitude",
        "distance_km",
        "proximity_score",
        "metadata_score",
        "final_score",
        "ranking_method",
        "website",
        "opening_hours",
        "source",
        "retrieved_at"
    ]

    def __init__(self, data_path=DATA_PATH):

        self.df = pd.read_csv(data_path)

        self.validate_dataset()

        self.df = self.df.reset_index(drop=True)

        self.df["destination_key"] = (
            self.df["destination"]
            .str.strip()
            .str.lower()
        )

    def validate_dataset(self):

        required_columns = {
            "place_id",
            "destination",
            "name",
            "display_name",
            "name_is_generated",
            "category",
            "category_label",
            "category_group",
            "latitude",
            "longitude",
            "metadata_score",
            "website",
            "opening_hours",
            "source",
            "retrieved_at"
        }

        missing_columns = (
            required_columns - set(self.df.columns)
        )

        if missing_columns:
            raise ValueError(
                f"Missing dataset columns: "
                f"{sorted(missing_columns)}"
            )

        if self.df.empty:
            raise ValueError(
                "Transport dataset is empty."
            )

        for column in [
            "place_id",
            "destination",
            "display_name",
            "category",
            "category_label",
            "category_group"
        ]:

            if self.df[column].isna().any():
                raise ValueError(
                    f"Missing values in {column}."
                )

            self.df[column] = (
                self.df[column]
                .astype(str)
                .str.strip()
            )

            if self.df[column].eq("").any():
                raise ValueError(
                    f"Empty values in {column}."
                )

        self.df["latitude"] = pd.to_numeric(
            self.df["latitude"],
            errors="coerce"
        )

        self.df["longitude"] = pd.to_numeric(
            self.df["longitude"],
            errors="coerce"
        )

        if not self.df["latitude"].between(
            -90, 90
        ).all():

            raise ValueError(
                "Invalid latitude values."
            )

        if not self.df["longitude"].between(
            -180, 180
        ).all():

            raise ValueError(
                "Invalid longitude values."
            )

        self.df["metadata_score"] = pd.to_numeric(
            self.df["metadata_score"],
            errors="coerce"
        )

        if not self.df["metadata_score"].between(
            0, 1
        ).all():

            raise ValueError(
                "Invalid metadata scores."
            )

        if not self.df["category"].isin(
            self.CATEGORY_MAP["all"]
        ).all():

            raise ValueError(
                "Invalid transport categories."
            )

        expected_groups = np.where(
            self.df["category"].isin(
                self.CATEGORY_MAP["rental"]
            ),
            "rental",
            "transport"
        )

        if not (
            self.df["category_group"]
            == expected_groups
        ).all():

            raise ValueError(
                "Inconsistent category groups."
            )

        if self.df.duplicated(
            subset=["destination", "place_id"]
        ).any():

            raise ValueError(
                "Duplicate transport records."
            )

    @staticmethod
    def is_valid_number(value):

        return (
            isinstance(value, Real)
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

    @staticmethod
    def normalize_category(value):

        value = value.strip().lower()

        value = re.sub(
            r"[\s-]+",
            "_",
            value
        )

        return value

    @staticmethod
    def haversine_distance(
        lat1,
        lon1,
        lat2,
        lon2
    ):

        earth_radius = 6371.0

        lat1 = np.radians(lat1)
        lon1 = np.radians(lon1)

        lat2 = np.radians(lat2)
        lon2 = np.radians(lon2)

        delta_lat = lat2 - lat1
        delta_lon = lon2 - lon1

        a = (
            np.sin(delta_lat / 2) ** 2
            + np.cos(lat1)
            * np.cos(lat2)
            * np.sin(delta_lon / 2) ** 2
        )

        a = np.clip(a, 0, 1)

        return (
            2
            * earth_radius
            * np.arcsin(np.sqrt(a))
        )

    def available_destinations(self):

        return sorted(
            self.df["destination"]
            .unique()
            .tolist()
        )

    def available_categories(
        self,
        destination=None
    ):

        data = self.df

        if destination is not None:

            if not isinstance(destination, str):
                raise ValueError(
                    "Destination must be a string."
                )

            data = data[
                data["destination_key"]
                == destination.strip().lower()
            ]

        return sorted(
            data["category"]
            .unique()
            .tolist()
        )

    def empty_results(self):

        return pd.DataFrame(
            columns=self.RESULT_COLUMNS
        )

    def recommend(
        self,
        destination,
        latitude,
        longitude,
        category="all",
        radius_km=5,
        top_n=10,
        ranking_method="distance",
        proximity_weight=0.9
    ):

        # Validate destination

        if (
            not isinstance(destination, str)
            or not destination.strip()
        ):

            raise ValueError(
                "Destination cannot be empty."
            )

        destination = (
            destination.strip().lower()
        )

        # Validate coordinates

        if (
            not self.is_valid_number(latitude)
            or not -90 <= latitude <= 90
        ):

            raise ValueError(
                "Invalid latitude."
            )

        if (
            not self.is_valid_number(longitude)
            or not -180 <= longitude <= 180
        ):

            raise ValueError(
                "Invalid longitude."
            )

        # Validate category

        if not isinstance(category, str):

            raise ValueError(
                "Category must be a string."
            )

        category = self.normalize_category(
            category
        )

        if category not in self.CATEGORY_MAP:

            raise ValueError(
                f"Unsupported category: {category}"
            )

        # Validate radius

        if (
            not self.is_valid_number(radius_km)
            or radius_km <= 0
        ):

            raise ValueError(
                "Radius must be positive."
            )

        # Validate result count

        if type(top_n) is not int or top_n < 1:

            raise ValueError(
                "top_n must be a positive integer."
            )

        # Validate ranking method

        if ranking_method not in [
            "distance",
            "hybrid"
        ]:

            raise ValueError(
                "Invalid ranking method."
            )

        # Validate proximity weight

        if (
            not self.is_valid_number(
                proximity_weight
            )
            or not 0 <= proximity_weight <= 1
        ):

            raise ValueError(
                "Proximity weight must be "
                "between 0 and 1."
            )

        # Filter destination and category

        candidates = self.df[
            (
                self.df["destination_key"]
                == destination
            )
            & self.df["category"].isin(
                self.CATEGORY_MAP[category]
            )
        ].copy()

        if candidates.empty:

            return self.empty_results()

        # Calculate geographic distance

        candidates["distance_km"] = (
            self.haversine_distance(
                latitude,
                longitude,
                candidates["latitude"].to_numpy(),
                candidates["longitude"].to_numpy()
            )
        )

        # Apply search radius

        candidates = candidates[
            candidates["distance_km"]
            <= radius_km
        ].copy()

        if candidates.empty:

            return self.empty_results()

        # Calculate proximity score

        candidates["proximity_score"] = (
            1
            - candidates["distance_km"]
            / radius_km
        ).clip(0, 1)

        # Calculate final ranking score

        if ranking_method == "distance":

            candidates["final_score"] = (
                candidates["proximity_score"]
            )

        else:

            candidates["final_score"] = (
                proximity_weight
                * candidates["proximity_score"]

                + (1 - proximity_weight)
                * candidates["metadata_score"]
            )

        candidates["ranking_method"] = (
            ranking_method
        )

        # Deterministic ranking

        candidates = candidates.sort_values(
            by=[
                "final_score",
                "distance_km",
                "display_name",
                "place_id"
            ],
            ascending=[
                False,
                True,
                True,
                True
            ]
        )

        return (
            candidates[self.RESULT_COLUMNS]
            .head(top_n)
            .reset_index(drop=True)
        )


if __name__ == "__main__":

    recommender = TransportRecommender()

    print("=" * 55)
    print("TRIPSENSE AI — TRANSPORT RECOMMENDER")
    print("=" * 55)

    print(
        "Transport records:",
        len(recommender.df)
    )

    print(
        "Supported destinations:",
        recommender.available_destinations()
    )

    print("\nNearby motorcycle rental records in Goa:")

    results = recommender.recommend(
        destination="Goa",
        latitude=15.5439,
        longitude=73.7553,
        category="scooty",
        radius_km=10,
        top_n=5
    )

    if results.empty:

        print(
            "No matching mapped rental "
            "providers found."
        )

    else:

        print(
            results[[
                "display_name",
                "category",
                "distance_km",
                "final_score"
            ]].round(4).to_string(index=False)
        )

    print("\nNearby public transport facilities:")

    public_results = recommender.recommend(
        destination="Goa",
        latitude=15.5439,
        longitude=73.7553,
        category="public_transport",
        radius_km=5,
        top_n=5
    )

    print(
        public_results[[
            "display_name",
            "category",
            "distance_km"
        ]].round(4).to_string(index=False)
    )
