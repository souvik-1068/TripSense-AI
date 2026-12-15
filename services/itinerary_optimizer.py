import re
import math
import json

from sklearn.feature_extraction.text import TfidfVectorizer

from sklearn.metrics.pairwise import cosine_similarity
from pathlib import Path
from numbers import Integral, Real
from itertools import permutations

import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = (
    BASE_DIR
    / "data"
    / "processed"
    / "attraction_places.csv"
)


class ItineraryOptimizer:
    """Geographic route optimization for tourist attractions."""

    EARTH_RADIUS_KM = 6371.0

    DEFAULT_TEXT_WEIGHT = 0.8

    DEFAULT_RADIUS_KM = 10.0

    RANKING_METHODS = {

        "content",

        "distance",

        "hybrid"

    }

    ITINERARY_LIMITS = {
        "max_days": 14,
        "min_daily_hours": 1,
        "max_daily_hours": 16,
        "max_attractions_per_day": 8,
        "max_candidates": 200,
        "max_radius_km": 50,
        "max_interest_characters": 500,
        "candidate_multiplier": 3,
        "minimum_candidate_pool": 30
    }

    RANKING_RESULT_COLUMNS = [

        "place_id",

        "destination",

        "name",

        "category",

        "latitude",

        "longitude",

        "interest_tags",

        "estimated_visit_minutes",

        "metadata_score",

        "distance_km",

        "text_score",

        "proximity_score",

        "final_score",

        "ranking_method"

    ]

    REQUIRED_COLUMNS = [
        "place_id",
        "destination",
        "name",
        "category",
        "latitude",
        "longitude",
        "interest_tags",
        "combined_features",
        "estimated_visit_minutes",
        "metadata_score"
    ]

    TRAVEL_PROFILES = {

        "walking": {

            "speed_kmph": 4,

            "distance_factor": 1.20,

            "overhead_minutes": 0

        },

        "scooty": {

            "speed_kmph": 25,

            "distance_factor": 1.30,

            "overhead_minutes": 5

        },

        "taxi": {

            "speed_kmph": 22,

            "distance_factor": 1.30,

            "overhead_minutes": 5

        },

        "public": {

            "speed_kmph": 15,

            "distance_factor": 1.40,

            "overhead_minutes": 10

        }

    }

    def __init__(self, data_path=DATA_PATH):

        self.df = pd.read_csv(data_path)

        self.validate_dataset()

        self.df = self.df.reset_index(drop=True)

        self.df["destination_key"] = (

            self.df["destination"]

            .astype("string")

            .str.strip()

            .str.lower()

        )

        self.df["ranking_features"] = (

            self.df["combined_features"]

            .apply(self.normalize_text)

        )

        self.vectorizer = TfidfVectorizer(

            stop_words="english",

            ngram_range=(1, 2),

            sublinear_tf=True

        )

        self.tfidf_matrix = (

            self.vectorizer.fit_transform(

                self.df["ranking_features"]

            )

        )

    @staticmethod
    def is_valid_number(value):

        return (
            isinstance(value, Real)
            and not isinstance(value, (bool, np.bool_))
            and math.isfinite(value)
        )

    @staticmethod
    def is_valid_integer(value):

        return (
            isinstance(value, Integral)
            and not isinstance(value, (bool, np.bool_))
        )

    def validate_dataset(self):

        missing_columns = [
            column
            for column in self.REQUIRED_COLUMNS
            if column not in self.df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}"
            )

        if self.df.empty:
            raise ValueError(
                "Attraction dataset is empty."
            )

        text_columns = [
            "place_id",
            "destination",
            "name",
            "category",
            "interest_tags",
            "combined_features"
        ]

        for column in text_columns:

            normalized = (
                self.df[column]
                .astype("string")
                .fillna("")
                .str.strip()
            )

            if normalized.str.lower().isin([
                "",
                "unknown",
                "none",
                "nan",
                "unnamed"
            ]).any():

                raise ValueError(
                    f"Invalid values in {column}."
                )

            self.df[column] = normalized

        numeric_columns = [
            "latitude",
            "longitude",
            "estimated_visit_minutes",
            "metadata_score"
        ]

        for column in numeric_columns:

            self.df[column] = pd.to_numeric(
                self.df[column],
                errors="coerce"
            )

            if not np.isfinite(
                self.df[column].to_numpy(dtype=float)
            ).all():

                raise ValueError(
                    f"Invalid numeric values in {column}."
                )

        if not self.df["latitude"].between(
            -90, 90
        ).all():

            raise ValueError(
                "Latitude must be between -90 and 90."
            )

        if not self.df["longitude"].between(
            -180, 180
        ).all():

            raise ValueError(
                "Longitude must be between -180 and 180."
            )

        durations = self.df[
            "estimated_visit_minutes"
        ]

        if (
            (durations <= 0).any()
            or (durations % 1 != 0).any()
        ):

            raise ValueError(
                "Visit durations must be positive whole minutes."
            )

        if not self.df["metadata_score"].between(
            0, 1
        ).all():

            raise ValueError(
                "Metadata scores must be between 0 and 1."
            )

        duplicate_keys = self.df.assign(
            destination_key=(
                self.df["destination"]
                .str.lower()
            )
        )

        if duplicate_keys.duplicated(
            subset=["destination_key", "place_id"]
        ).any():

            raise ValueError(
                "Duplicate attraction identifiers detected."
            )

    def available_destinations(self):

        return sorted(
            self.df["destination"].unique().tolist()
        )

    def get_attractions(self, destination):

        if (
            not isinstance(destination, str)
            or not destination.strip()
        ):

            raise ValueError(
                "Destination must be a non-empty string."
            )

        destination_key = (
            destination.strip().lower()
        )

        return (
            self.df[
                self.df["destination_key"]
                == destination_key
            ]
            .drop(columns=["destination_key"])
            .copy()
            .reset_index(drop=True)
        )

    @classmethod
    def validate_coordinates(cls, coordinates):

        try:

            raw = np.asarray(
                coordinates,
                dtype=object
            )

        except (TypeError, ValueError) as error:

            raise ValueError(
                "Invalid coordinate collection."
            ) from error

        if (
            raw.ndim != 2
            or raw.shape[1] != 2
            or raw.shape[0] == 0
        ):

            raise ValueError(
                "Coordinates must have shape (n, 2), with n >= 1."
            )

        if not all(
            cls.is_valid_number(value)
            for value in raw.flat
        ):

            raise ValueError(
                "Coordinates must contain finite numeric values."
            )

        coordinates = raw.astype(float)

        latitudes = coordinates[:, 0]

        longitudes = coordinates[:, 1]

        if (
            (latitudes < -90).any()
            or (latitudes > 90).any()
        ):

            raise ValueError(
                "Latitude must be between -90 and 90."
            )

        if (
            (longitudes < -180).any()
            or (longitudes > 180).any()
        ):

            raise ValueError(
                "Longitude must be between -180 and 180."
            )

        return coordinates

    @classmethod
    def build_distance_matrix(cls, coordinates):

        coordinates = cls.validate_coordinates(
            coordinates
        )

        radians = np.radians(coordinates)

        latitudes = radians[:, 0]

        longitudes = radians[:, 1]

        delta_latitude = (
            latitudes[None, :]
            - latitudes[:, None]
        )

        delta_longitude = (
            longitudes[None, :]
            - longitudes[:, None]
        )

        a = (
            np.sin(delta_latitude / 2) ** 2
            +
            np.cos(latitudes[:, None])
            * np.cos(latitudes[None, :])
            * np.sin(delta_longitude / 2) ** 2
        )

        a = np.clip(a, 0, 1)

        matrix = (
            2
            * cls.EARTH_RADIUS_KM
            * np.arcsin(np.sqrt(a))
        )

        np.fill_diagonal(matrix, 0.0)

        return matrix

    @staticmethod
    def validate_distance_matrix(matrix):

        try:

            raw = np.asarray(matrix)

            if raw.dtype.kind not in "iuf":
                raise ValueError(
                    "Distance matrix must be numeric."
                )

            matrix = raw.astype(float)

        except (TypeError, ValueError) as error:

            raise ValueError(
                "Invalid distance matrix."
            ) from error

        if (
            matrix.ndim != 2
            or matrix.shape[0] != matrix.shape[1]
            or matrix.shape[0] == 0
        ):

            raise ValueError(
                "Distance matrix must be non-empty and square."
            )

        if not np.isfinite(matrix).all():

            raise ValueError(
                "Distance matrix must contain finite values."
            )

        if (matrix < 0).any():

            raise ValueError(
                "Distances cannot be negative."
            )

        if not np.allclose(
            np.diag(matrix),
            0,
            atol=1e-8,
            rtol=0
        ):

            raise ValueError(
                "Distance matrix diagonal must be zero."
            )

        if not np.allclose(
            matrix,
            matrix.T,
            atol=1e-8,
            rtol=1e-8
        ):

            raise ValueError(
                "Geographic distance matrix must be symmetric."
            )

        return matrix

    @classmethod
    def validate_start_index(cls, start_index, size):

        if (
            not cls.is_valid_integer(start_index)
            or start_index < 0
            or start_index >= size
        ):

            raise ValueError(
                "Invalid starting location index."
            )

    @classmethod
    def calculate_route_distance(cls, matrix, route):

        matrix = cls.validate_distance_matrix(
            matrix
        )

        if not isinstance(
            route,
            (list, tuple, np.ndarray)
        ):

            raise ValueError(
                "Route must be a sequence of location indices."
            )

        if isinstance(route, np.ndarray) and route.ndim != 1:

            raise ValueError(
                "Route must be one-dimensional."
            )

        for index in route:

            if (
                not cls.is_valid_integer(index)
                or index < 0
                or index >= len(matrix)
            ):

                raise ValueError(
                    "Route contains an invalid location index."
                )

        if len(route) < 2:

            return 0.0

        route = np.asarray(
            route,
            dtype=int
        )

        return float(
            matrix[
                route[:-1],
                route[1:]
            ].sum()
        )

    @classmethod
    def original_order_route(
        cls,
        matrix,
        start_index=0,
        return_to_start=True
    ):

        matrix = cls.validate_distance_matrix(
            matrix
        )

        cls.validate_start_index(
            start_index,
            len(matrix)
        )

        if not isinstance(return_to_start, bool):

            raise ValueError(
                "return_to_start must be a boolean."
            )

        route = [int(start_index)]

        route.extend(
            index
            for index in range(len(matrix))
            if index != start_index
        )

        if return_to_start:

            route.append(int(start_index))

        return route

    @classmethod
    def nearest_neighbor(
        cls,
        matrix,
        start_index=0,
        return_to_start=True
    ):

        matrix = cls.validate_distance_matrix(
            matrix
        )

        cls.validate_start_index(
            start_index,
            len(matrix)
        )

        if not isinstance(return_to_start, bool):

            raise ValueError(
                "return_to_start must be a boolean."
            )

        unvisited = set(
            range(len(matrix))
        )

        unvisited.remove(start_index)

        current = int(start_index)

        route = [current]

        while unvisited:

            next_location = min(
                unvisited,
                key=lambda index: (
                    matrix[current, index],
                    index
                )
            )

            route.append(next_location)

            unvisited.remove(next_location)

            current = next_location

        if return_to_start:

            route.append(int(start_index))

        return route

    @staticmethod
    def normalize_text(value):

        if not isinstance(value, str):

            return ""

        value = value.lower().strip()

        value = re.sub(

            r"[;,|_/-]+",

            " ",

            value

        )

        value = re.sub(

            r"\s+",

            " ",

            value

        )

        return value.strip()

    @classmethod
    def estimate_travel_minutes(
        cls,
        distance_km,
        transport_mode="taxi"
    ):

        if (

            not cls.is_valid_number(distance_km)

            or distance_km < 0

        ):

            raise ValueError(

                "Distance must be finite and non-negative."

            )

        if (

            not isinstance(transport_mode, str)

            or transport_mode not in cls.TRAVEL_PROFILES

        ):

            raise ValueError(

                "Unsupported transport mode."

            )

        if distance_km == 0:

            return 0

        profile = cls.TRAVEL_PROFILES[transport_mode]

        return math.ceil(

            distance_km

            * profile["distance_factor"]

            / profile["speed_kmph"]

            * 60

            + profile["overhead_minutes"]

        )

    @classmethod
    def build_travel_time_matrix(
        cls,
        distance_matrix,
        transport_mode="taxi"
    ):

        matrix = cls.validate_distance_matrix(

            distance_matrix

        )

        if (

            not isinstance(transport_mode, str)

            or transport_mode not in cls.TRAVEL_PROFILES

        ):

            raise ValueError(

                "Unsupported transport mode."

            )

        profile = cls.TRAVEL_PROFILES[transport_mode]

        travel_matrix = np.ceil(

            matrix

            * profile["distance_factor"]

            / profile["speed_kmph"]

            * 60

            + profile["overhead_minutes"]

        )

        travel_matrix[matrix == 0] = 0

        np.fill_diagonal(travel_matrix, 0)

        return travel_matrix.astype(int)

    @classmethod
    def validate_daily_constraints(
        cls,
        daily_minutes,
        break_minutes,
        transport_mode
    ):

        if (

            not cls.is_valid_integer(daily_minutes)

            or not 1 <= daily_minutes <= 1440

        ):

            raise ValueError(

                "daily_minutes must be an integer "

                "between 1 and 1440."

            )

        if (

            not cls.is_valid_integer(break_minutes)

            or not 0 <= break_minutes <= daily_minutes

        ):

            raise ValueError(

                "break_minutes must be between "

                "zero and daily_minutes."

            )

        if (

            not isinstance(transport_mode, str)

            or transport_mode not in cls.TRAVEL_PROFILES

        ):

            raise ValueError(

                "Unsupported transport mode."

            )

    @classmethod
    def validate_allocation_candidates(
        cls,
        candidates
    ):

        if not isinstance(candidates, pd.DataFrame):

            raise ValueError(

                "Candidates must be a pandas DataFrame."

            )

        required_columns = {

            "place_id",

            "name",

            "destination",

            "latitude",

            "longitude",

            "estimated_visit_minutes",

            "final_score"

        }

        missing_columns = (

            required_columns

            - set(candidates.columns)

        )

        if missing_columns:

            raise ValueError(

                f"Missing candidate columns: "

                f"{sorted(missing_columns)}"

            )

        if candidates.empty:

            return

        for column in [

            "place_id",

            "name",

            "destination"

        ]:

            valid = candidates[column].map(

                lambda value:

                isinstance(value, str)

                and bool(value.strip())

            )

            if not valid.all():

                raise ValueError(

                    f"Invalid candidate {column}."

                )

        if candidates["place_id"].str.strip().duplicated().any():

            raise ValueError(

                "Duplicate attraction IDs are not allowed."

            )

        destination_count = (

            candidates["destination"]

            .str.strip()

            .str.lower()

            .nunique()

        )

        if destination_count != 1:

            raise ValueError(

                "Candidates must belong to one destination."

            )

        cls.validate_coordinates(

            candidates[

                ["latitude", "longitude"]

            ].to_numpy(dtype=object)

        )

        for duration in candidates[

            "estimated_visit_minutes"

        ]:

            if (

                not cls.is_valid_integer(duration)

                or duration <= 0

            ):

                raise ValueError(

                    "Visit durations must be positive integers."

                )

        for score in candidates["final_score"]:

            if (

                not cls.is_valid_number(score)

                or not 0 <= score <= 1

            ):

                raise ValueError(

                    "Final scores must be between 0 and 1."

                )

    
    def evaluate_daily_group(
        self,
        attractions,
        latitude,
        longitude,
        daily_minutes=480,
        break_minutes=60,
        transport_mode="taxi"
    ):

        self.validate_coordinates([
            [latitude, longitude]
        ])

        self.validate_daily_constraints(
            daily_minutes,
            break_minutes,
            transport_mode
        )

        self.validate_allocation_candidates(
            attractions
        )

        if attractions.empty:

            return {

                "attraction_count": 0,
                "visit_minutes": 0,
                "travel_minutes": 0,
                "break_minutes": 0,
                "total_minutes": 0,
                "available_minutes": int(daily_minutes),
                "remaining_minutes": int(daily_minutes),
                "geographic_distance_km": 0.0,
                "feasible": True,
                "route": [0, 0]

            }

        coordinates = np.vstack([

            [latitude, longitude],

            attractions[
                ["latitude", "longitude"]
            ].to_numpy(dtype=float)

        ])

        distance_matrix = (
            self.build_distance_matrix(
                coordinates
            )
        )

        travel_matrix = (
            self.build_travel_time_matrix(
                distance_matrix,
                transport_mode
            )
        )

        initial_route = self.nearest_neighbor(
            travel_matrix
        )

        optimized = self.two_opt(
            travel_matrix,
            initial_route
        )

        route = [
            int(index)
            for index in optimized["route"]
        ]

        visit_minutes = int(

            attractions[
                "estimated_visit_minutes"
            ].sum()

        )

        travel_minutes = int(

            sum(

                travel_matrix[origin, destination]

                for origin, destination in zip(
                    route[:-1],
                    route[1:]
                )

            )

        )

        geographic_distance = (
            self.calculate_route_distance(
                distance_matrix,
                route
            )
        )

        total_minutes = (

            visit_minutes

            + travel_minutes

            + break_minutes

        )

        return {

            "attraction_count": len(attractions),

            "visit_minutes": visit_minutes,

            "travel_minutes": travel_minutes,

            "break_minutes": int(break_minutes),

            "total_minutes": int(total_minutes),

            "available_minutes": int(daily_minutes),

            "remaining_minutes": int(
                daily_minutes - total_minutes
            ),

            "geographic_distance_km": round(
                float(geographic_distance),
                4
            ),

            "feasible": bool(
                total_minutes <= daily_minutes
            ),

            "route": route

        }

    

    
    def allocate_attractions(
        self,
        candidates,
        latitude,
        longitude,
        days=3,
        daily_minutes=480,
        max_attractions_per_day=4,
        break_minutes=60,
        transport_mode="taxi"
    ):

        # ---------------------------------
        # 1. Validate inputs
        # ---------------------------------

        self.validate_coordinates([
            [latitude, longitude]
        ])

        self.validate_daily_constraints(
            daily_minutes,
            break_minutes,
            transport_mode
        )

        self.validate_allocation_candidates(
            candidates
        )

        if (

            not self.is_valid_integer(days)

            or days <= 0

        ):

            raise ValueError(
                "days must be a positive integer."
            )

        if (

            not self.is_valid_integer(
                max_attractions_per_day
            )

            or max_attractions_per_day <= 0

        ):

            raise ValueError(

                "max_attractions_per_day "

                "must be a positive integer."

            )

        # ---------------------------------
        # 2. Prepare ranked candidate pool
        # ---------------------------------

        remaining = candidates.copy()

        sort_columns = ["final_score"]

        ascending = [False]

        if "metadata_score" in remaining.columns:

            sort_columns.append("metadata_score")

            ascending.append(False)

        if "distance_km" in remaining.columns:

            sort_columns.append("distance_km")

            ascending.append(True)

        sort_columns.extend([
            "name",
            "place_id"
        ])

        ascending.extend([
            True,
            True
        ])

        remaining = remaining.sort_values(

            sort_columns,

            ascending=ascending

        ).reset_index(drop=True)

        initial_candidate_count = len(remaining)

        daily_allocations = []

        # ---------------------------------
        # 3. Allocate attractions by day
        # ---------------------------------

        for day in range(1, days + 1):

            selected_indices = []

            for index in remaining.index:

                if (

                    len(selected_indices)

                    >= max_attractions_per_day

                ):

                    break

                trial_indices = (

                    selected_indices + [index]

                )

                trial_group = remaining.loc[
                    trial_indices
                ].copy()

                feasibility = (
                    self.evaluate_daily_group(

                        attractions=trial_group,

                        latitude=latitude,

                        longitude=longitude,

                        daily_minutes=daily_minutes,

                        break_minutes=break_minutes,

                        transport_mode=transport_mode

                    )
                )

                if feasibility["feasible"]:

                    selected_indices.append(index)

            # -----------------------------
            # 4. Finalize the daily group
            # -----------------------------

            selected = remaining.loc[
                selected_indices
            ].copy().reset_index(drop=True)

            final_feasibility = (
                self.evaluate_daily_group(

                    attractions=selected,

                    latitude=latitude,

                    longitude=longitude,

                    daily_minutes=daily_minutes,

                    break_minutes=break_minutes,

                    transport_mode=transport_mode

                )
            )

            route = final_feasibility["route"]

            visit_indices = [

                index - 1

                for index in route[1:-1]

            ]

            ordered_attractions = selected.iloc[
                visit_indices
            ].copy().reset_index(drop=True)

            ordered_attractions["visit_order"] = range(

                1,

                len(ordered_attractions) + 1

            )

            attraction_records = json.loads(

                ordered_attractions.to_json(

                    orient="records",

                    force_ascii=False

                )

            )

            daily_allocations.append({

                "day": int(day),

                "status": (

                    "allocated"

                    if attraction_records

                    else "no_attractions_allocated"

                ),

                "attractions": attraction_records,

                "feasibility": final_feasibility

            })

            # Remove accepted attractions
            # from subsequent days.

            remaining = remaining.drop(

                index=selected_indices

            ).reset_index(drop=True)

        # ---------------------------------
        # 5. Explain unscheduled candidates
        # ---------------------------------

        unscheduled_records = []

        for index in remaining.index:

            attraction = remaining.loc[
                [index]
            ].copy()

            single_feasibility = (
                self.evaluate_daily_group(

                    attractions=attraction,

                    latitude=latitude,

                    longitude=longitude,

                    daily_minutes=daily_minutes,

                    break_minutes=break_minutes,

                    transport_mode=transport_mode

                )
            )

            record = json.loads(

                attraction.to_json(

                    orient="records",

                    force_ascii=False

                )

            )[0]

            record["unscheduled_reason"] = (

                "exceeds_daily_time_limit"

                if not single_feasibility["feasible"]

                else "not_selected_by_greedy_allocation"

            )

            unscheduled_records.append(record)

        # ---------------------------------
        # 6. Calculate summary statistics
        # ---------------------------------

        scheduled_count = sum(

            len(day["attractions"])

            for day in daily_allocations

        )

        total_visit_minutes = sum(

            day["feasibility"]["visit_minutes"]

            for day in daily_allocations

        )

        total_travel_minutes = sum(

            day["feasibility"]["travel_minutes"]

            for day in daily_allocations

        )

        total_break_minutes = sum(

            day["feasibility"]["break_minutes"]

            for day in daily_allocations

        )

        total_minutes = (

            total_visit_minutes

            + total_travel_minutes

            + total_break_minutes

        )

        total_available_minutes = int(

            days * daily_minutes

        )

        return {

            "allocation_method": (
                "ranked_greedy_with_route_feasibility"
            ),

            "route_algorithm": (
                "nearest_neighbor_2opt"
            ),

            "travel_time_status": (
                "heuristic_estimate"
            ),

            "distance_type": "great_circle",

            "transport_mode": transport_mode,

            "days": int(days),

            "daily_minutes": int(daily_minutes),

            "max_attractions_per_day": int(
                max_attractions_per_day
            ),

            "candidate_count": initial_candidate_count,

            "scheduled_count": scheduled_count,

            "unscheduled_count": len(
                unscheduled_records
            ),

            "total_visit_minutes": total_visit_minutes,

            "total_travel_minutes": total_travel_minutes,

            "total_break_minutes": total_break_minutes,

            "total_minutes": total_minutes,

            "total_available_minutes": (
                total_available_minutes
            ),

            "utilization_percentage": round(

                total_minutes

                / total_available_minutes

                * 100,

                2

            ),

            "daily_allocations": daily_allocations,

            "unscheduled_attractions": (
                unscheduled_records
            )

        }

    @staticmethod
    def clock_to_minutes(clock_time):

        if (
            not isinstance(clock_time, str)
            or re.fullmatch(
                r"[0-9]{2}:[0-9]{2}",
                clock_time
            ) is None
        ):
            raise ValueError(
                "Time must use HH:MM format."
            )

        hours, minutes = map(
            int,
            clock_time.split(":")
        )

        if not 0 <= hours <= 23:
            raise ValueError("Invalid hour.")

        if not 0 <= minutes <= 59:
            raise ValueError("Invalid minute.")

        return hours * 60 + minutes


    @classmethod
    def minutes_to_clock(cls, total_minutes):

        if (
            not cls.is_valid_integer(total_minutes)
            or not 0 <= total_minutes <= 1440
        ):
            raise ValueError(
                "Minutes must be between 0 and 1440."
            )

        hours, minutes = divmod(
            int(total_minutes),
            60
        )

        return f"{hours:02d}:{minutes:02d}"

    
    def build_daily_event_templates(
        self,
        attractions,
        latitude,
        longitude,
        transport_mode="taxi"
    ):

        self.validate_coordinates([
            [latitude, longitude]
        ])

        self.validate_daily_constraints(
            480,
            0,
            transport_mode
        )

        if not isinstance(attractions, list):

            raise ValueError(
                "Attractions must be a list."
            )

        if not attractions:
            return []

        if not all(
            isinstance(item, dict)
            for item in attractions
        ):
            raise ValueError(
                "Attraction records must be dictionaries."
            )

        attraction_df = pd.DataFrame(attractions)

        self.validate_allocation_candidates(
            attraction_df
        )

        coordinates = np.vstack([

            [latitude, longitude],

            attraction_df[
                ["latitude", "longitude"]
            ].to_numpy(dtype=float)

        ])

        distance_matrix = (
            self.build_distance_matrix(
                coordinates
            )
        )

        travel_matrix = (
            self.build_travel_time_matrix(
                distance_matrix,
                transport_mode
            )
        )

        templates = []

        previous_name = "Accommodation"

        for index, attraction in enumerate(
            attractions,
            start=1
        ):

            templates.append({

                "event_type": "travel",

                "title": (
                    f"Travel to {attraction['name']}"
                ),

                "duration_minutes": int(
                    travel_matrix[index - 1, index]
                ),

                "origin": previous_name,

                "destination": attraction["name"],

                "transport_mode": transport_mode,

                "geographic_distance_km": round(
                    float(
                        distance_matrix[
                            index - 1, index
                        ]
                    ),
                    4
                ),

                "travel_time_status": "heuristic_estimate"

            })

            templates.append({

                "event_type": "visit",

                "title": attraction["name"],

                "duration_minutes": int(
                    attraction["estimated_visit_minutes"]
                ),

                "place_id": attraction["place_id"],

                "category": attraction.get("category"),

                "latitude": float(
                    attraction["latitude"]
                ),

                "longitude": float(
                    attraction["longitude"]
                ),

                "visit_order": index,

                "duration_status": "heuristic_estimate"

            })

            previous_name = attraction["name"]

        last_index = len(attractions)

        templates.append({

            "event_type": "travel",

            "title": "Return to accommodation",

            "duration_minutes": int(
                travel_matrix[last_index, 0]
            ),

            "origin": previous_name,

            "destination": "Accommodation",

            "transport_mode": transport_mode,

            "geographic_distance_km": round(
                float(
                    distance_matrix[last_index, 0]
                ),
                4
            ),

            "travel_time_status": "heuristic_estimate"

        })

        return templates

    def insert_preferred_break(
        self,
        templates,
        start_minutes,
        break_minutes,
        preferred_break_minutes
    ):
            
            for value in [
                start_minutes,
                preferred_break_minutes
            ]:

                if (
                    not self.is_valid_integer(value)
                    or not 0 <= value <= 1439
                ):
                    raise ValueError(
                        "Invalid clock minute."
                    )

            if (
                not self.is_valid_integer(break_minutes)
                or break_minutes < 0
            ):
                raise ValueError(
                    "Invalid break duration."
                )

            events = [
                event.copy()
                for event in templates
            ]

            if not events or break_minutes == 0:
                return events

            current_minutes = start_minutes

            possible_positions = []

            for index, event in enumerate(events):

                current_minutes += event[
                    "duration_minutes"
                ]

                if event["event_type"] == "visit":

                    possible_positions.append({

                        "insert_index": index + 1,

                        "break_start": current_minutes,

                        "location": event["title"]

                    })

            if not possible_positions:

                raise ValueError(
                    "No valid break placement available."
                )

            selected = min(

                possible_positions,

                key=lambda position: (

                    abs(
                        position["break_start"]
                        - preferred_break_minutes
                    ),

                    position["break_start"],

                    position["insert_index"]

                )

            )

            events.insert(

                selected["insert_index"],

                {

                    "event_type": "break",

                    "title": "Meal and rest break",

                    "duration_minutes": int(
                        break_minutes
                    ),

                    "location": selected["location"],

                    "preferred_start_time": (
                        self.minutes_to_clock(
                            preferred_break_minutes
                        )
                    )

                }

            )

            return events

    def assign_event_times(
        self,
        templates,
        start_minutes
    ):

        if (
            not self.is_valid_integer(start_minutes)
            or not 0 <= start_minutes <= 1439
        ):
            raise ValueError(
                "Invalid schedule start."
            )

        timeline = []

        current_minutes = int(start_minutes)

        for event_number, template in enumerate(
            templates,
            start=1
        ):

            if template.get("event_type") not in {

                "travel",

                "visit",

                "break"

            }:
                raise ValueError(
                    "Unsupported event type."
                )

            duration = template.get(
                "duration_minutes"
            )

            if (
                not self.is_valid_integer(duration)
                or duration < 0
            ):
                raise ValueError(
                    "Invalid event duration."
                )

            end_minutes = (
                current_minutes + int(duration)
            )

            if end_minutes > 1440:

                raise ValueError(
                    "Schedule crosses midnight."
                )

            event = {

                **template,

                "event_number": event_number,

                "start_minute": current_minutes,

                "end_minute": end_minutes,

                "start_time": self.minutes_to_clock(
                    current_minutes
                ),

                "end_time": self.minutes_to_clock(
                    end_minutes
                )

            }

            timeline.append(event)

            current_minutes = end_minutes

        return timeline

    
    def validate_timeline(
        self,
        timeline,
        start_minutes,
        feasibility
    ):

        current_minutes = start_minutes

        duration_totals = {

            "travel": 0,

            "visit": 0,

            "break": 0

        }

        visited_ids = []

        for expected_number, event in enumerate(
            timeline,
            start=1
        ):

            event_type = event["event_type"]

            if event_type not in duration_totals:

                raise ValueError(
                    "Invalid timeline event type."
                )

            if event["event_number"] != expected_number:

                raise ValueError(
                    "Invalid event numbering."
                )

            if event["start_minute"] != current_minutes:

                raise ValueError(
                    "Timeline contains a gap or overlap."
                )

            duration = event["duration_minutes"]

            if (
                not self.is_valid_integer(duration)
                or duration < 0
            ):
                raise ValueError(
                    "Invalid timeline duration."
                )

            if event["end_minute"] != (
                current_minutes + duration
            ):

                raise ValueError(
                    "Inconsistent event end time."
                )

            if event["start_time"] != (
                self.minutes_to_clock(
                    event["start_minute"]
                )
            ):

                raise ValueError(
                    "Inconsistent formatted start time."
                )

            if event["end_time"] != (
                self.minutes_to_clock(
                    event["end_minute"]
                )
            ):

                raise ValueError(
                    "Inconsistent formatted end time."
                )

            duration_totals[event_type] += duration

            if event_type == "visit":

                visited_ids.append(
                    event["place_id"]
                )

            current_minutes = event["end_minute"]

        expected_totals = {

            "travel": feasibility["travel_minutes"],

            "visit": feasibility["visit_minutes"],

            "break": feasibility["break_minutes"]

        }

        if duration_totals != expected_totals:

            raise ValueError(
                "Timeline durations do not match allocation."
            )

        if len(visited_ids) != len(set(visited_ids)):

            raise ValueError(
                "Duplicate attraction visits."
            )

        if len(visited_ids) != feasibility[
            "attraction_count"
        ]:

            raise ValueError(
                "Attraction count mismatch."
            )

        total_minutes = (
            current_minutes - start_minutes
        )

        if total_minutes != feasibility[
            "total_minutes"
        ]:

            raise ValueError(
                "Total schedule duration mismatch."
            )

        if total_minutes > feasibility[
            "available_minutes"
        ]:

            raise ValueError(
                "Daily time limit exceeded."
            )

        if timeline:

            if timeline[0]["event_type"] != "travel":

                raise ValueError(
                    "Schedule must begin with travel."
                )

            if timeline[0].get("origin") != (
                "Accommodation"
            ):

                raise ValueError(
                    "Schedule must start at accommodation."
                )

            if (
                timeline[-1]["event_type"] != "travel"
                or timeline[-1].get("destination")
                != "Accommodation"
            ):

                raise ValueError(
                    "Schedule must return to accommodation."
                )

        return True

    
    def generate_daily_schedule(
        self,
        day_allocation,
        latitude,
        longitude,
        transport_mode="taxi",
        start_time="09:00",
        preferred_break_time="12:30"
    ):

        self.validate_coordinates([
            [latitude, longitude]
        ])

        if not isinstance(day_allocation, dict):

            raise ValueError(
                "Daily allocation must be a dictionary."
            )

        required_keys = {

            "day",

            "status",

            "attractions",

            "feasibility"

        }

        if not required_keys.issubset(
            day_allocation
        ):

            raise ValueError(
                "Incomplete daily allocation."
            )

        start_minutes = self.clock_to_minutes(
            start_time
        )

        preferred_break_minutes = (
            self.clock_to_minutes(
                preferred_break_time
            )
        )

        feasibility = day_allocation["feasibility"]

        available_minutes = feasibility[
            "available_minutes"
        ]

        self.validate_daily_constraints(

            available_minutes,

            feasibility["break_minutes"],

            transport_mode

        )

        if not feasibility["feasible"]:

            raise ValueError(
                "Cannot schedule an infeasible allocation."
            )

        latest_return = (
            start_minutes + available_minutes
        )

        if latest_return > 1440:

            raise ValueError(
                "Daily scheduling window crosses midnight."
            )

        templates = self.build_daily_event_templates(

            attractions=day_allocation["attractions"],

            latitude=latitude,

            longitude=longitude,

            transport_mode=transport_mode

        )

        templates = self.insert_preferred_break(

            templates=templates,

            start_minutes=start_minutes,

            break_minutes=feasibility[
                "break_minutes"
            ],

            preferred_break_minutes=(
                preferred_break_minutes
            )

        )

        timeline = self.assign_event_times(

            templates,

            start_minutes

        )

        self.validate_timeline(

            timeline,

            start_minutes,

            feasibility

        )

        expected_ids = [

            attraction["place_id"]

            for attraction in day_allocation[
                "attractions"
            ]

        ]

        actual_ids = [

            event["place_id"]

            for event in timeline

            if event["event_type"] == "visit"

        ]

        if actual_ids != expected_ids:

            raise ValueError(
                "Scheduled attraction order changed."
            )

        total_minutes = sum(

            event["duration_minutes"]

            for event in timeline

        )

        end_minutes = (
            start_minutes + total_minutes
        )

        break_event = next(

            (

                event

                for event in timeline

                if event["event_type"] == "break"

            ),

            None

        )

        return {

            "day": day_allocation["day"],

            "status": day_allocation["status"],

            "start_time": start_time,

            "end_time": self.minutes_to_clock(
                end_minutes
            ),

            "latest_return_time": (
                self.minutes_to_clock(
                    latest_return
                )
            ),

            "attraction_count": len(actual_ids),

            "visit_minutes": feasibility[
                "visit_minutes"
            ],

            "travel_minutes": feasibility[
                "travel_minutes"
            ],

            "break_minutes": feasibility[
                "break_minutes"
            ],

            "total_minutes": total_minutes,

            "remaining_minutes": (
                available_minutes - total_minutes
            ),

            "geographic_distance_km": feasibility[
                "geographic_distance_km"
            ],

            "preferred_break_time": (
                preferred_break_time
            ),

            "actual_break_time": (

                break_event["start_time"]

                if break_event is not None

                else None

            ),

            "break_time_deviation_minutes": (

                abs(

                    break_event["start_minute"]

                    - preferred_break_minutes

                )

                if break_event is not None

                else None

            ),

            "schedule_status": "heuristic_estimate",

            "timeline": timeline

        }

    
    def generate_schedules(
        self,
        allocation,
        latitude,
        longitude,
        start_time="09:00",
        preferred_break_time="12:30"
    ):

        if not isinstance(allocation, dict):

            raise ValueError(
                "Allocation must be a dictionary."
            )

        required_keys = {

            "days",

            "transport_mode",

            "daily_minutes",

            "daily_allocations",

            "scheduled_count",

            "total_minutes"

        }

        if not required_keys.issubset(allocation):

            raise ValueError(
                "Incomplete multi-day allocation."
            )

        self.validate_coordinates([
            [latitude, longitude]
        ])

        start_minutes = self.clock_to_minutes(
            start_time
        )

        self.clock_to_minutes(
            preferred_break_time
        )

        self.validate_daily_constraints(

            allocation["daily_minutes"],

            0,

            allocation["transport_mode"]

        )

        if (
            start_minutes + allocation["daily_minutes"]
            > 1440
        ):

            raise ValueError(
                "Daily scheduling window crosses midnight."
            )

        daily_allocations = allocation[
            "daily_allocations"
        ]

        if len(daily_allocations) != allocation["days"]:

            raise ValueError(
                "Allocation day count mismatch."
            )

        schedules = []

        for expected_day, day in enumerate(
            daily_allocations,
            start=1
        ):

            if day["day"] != expected_day:

                raise ValueError(
                    "Invalid allocation day order."
                )

            if day["feasibility"]["available_minutes"] != (
                allocation["daily_minutes"]
            ):

                raise ValueError(
                    "Inconsistent daily time budget."
                )

            schedule = self.generate_daily_schedule(

                day_allocation=day,

                latitude=latitude,

                longitude=longitude,

                transport_mode=allocation[
                    "transport_mode"
                ],

                start_time=start_time,

                preferred_break_time=(
                    preferred_break_time
                )

            )

            schedules.append(schedule)

        visited_ids = [

            event["place_id"]

            for day in schedules

            for event in day["timeline"]

            if event["event_type"] == "visit"

        ]

        if len(visited_ids) != len(set(visited_ids)):

            raise ValueError(
                "Duplicate attraction across days."
            )

        if len(visited_ids) != allocation[
            "scheduled_count"
        ]:

            raise ValueError(
                "Scheduled attraction count mismatch."
            )

        total_minutes = sum(

            day["total_minutes"]

            for day in schedules

        )

        if total_minutes != allocation["total_minutes"]:

            raise ValueError(
                "Multi-day duration mismatch."
            )

        return {

            "days": allocation["days"],

            "transport_mode": allocation[
                "transport_mode"
            ],

            "daily_start_time": start_time,

            "preferred_break_time": (
                preferred_break_time
            ),

            "scheduled_count": len(visited_ids),

            "total_minutes": total_minutes,

            "total_visit_minutes": sum(

                day["visit_minutes"]

                for day in schedules

            ),

            "total_travel_minutes": sum(

                day["travel_minutes"]

                for day in schedules

            ),

            "total_break_minutes": sum(

                day["break_minutes"]

                for day in schedules

            ),

            "total_remaining_minutes": sum(

                day["remaining_minutes"]

                for day in schedules

            ),

            "schedule_status": "heuristic_estimate",

            "daily_schedules": schedules

        }

    @classmethod
    def calculate_candidate_limit(
        cls,
        days,
        max_attractions_per_day
    ):

        limits = cls.ITINERARY_LIMITS

        if (
            not cls.is_valid_integer(days)
            or not 1 <= days <= limits["max_days"]
        ):
            raise ValueError("Invalid trip duration.")

        if (
            not cls.is_valid_integer(
                max_attractions_per_day
            )
            or not 1 <= max_attractions_per_day
            <= limits["max_attractions_per_day"]
        ):
            raise ValueError(
                "Invalid daily attraction limit."
            )

        return min(
            limits["max_candidates"],
            max(
                limits["minimum_candidate_pool"],
                days
                * max_attractions_per_day
                * limits["candidate_multiplier"]
            )
        )

    
    def validate_itinerary_request(
        self,
        destination,
        latitude,
        longitude,
        interests,
        days,
        daily_hours,
        transport_mode,
        max_attractions_per_day,
        start_time,
        preferred_break_time,
        break_minutes,
        radius_km,
        text_weight,
        ranking_method,
        require_text_match,
        candidate_limit
    ):

        limits = self.ITINERARY_LIMITS

        if (
            not isinstance(destination, str)
            or not destination.strip()
        ):
            raise ValueError(
                "Destination must be a nonempty string."
            )

        self.validate_coordinates([
            [latitude, longitude]
        ])

        if not isinstance(interests, str):
            raise ValueError(
                "Interests must be a string."
            )

        if len(interests) > limits[
            "max_interest_characters"
        ]:
            raise ValueError(
                "Interest text is too long."
            )

        if (
            not self.is_valid_integer(days)
            or not 1 <= days <= limits["max_days"]
        ):
            raise ValueError(
                "Days must be between 1 and 14."
            )

        if (
            not self.is_valid_number(daily_hours)
            or not limits["min_daily_hours"]
            <= daily_hours
            <= limits["max_daily_hours"]
        ):
            raise ValueError(
                "Daily hours must be between 1 and 16."
            )

        daily_minutes_float = float(daily_hours) * 60

        daily_minutes = round(daily_minutes_float)

        if not math.isclose(
            daily_minutes_float,
            daily_minutes,
            rel_tol=0,
            abs_tol=1e-8
        ):
            raise ValueError(
                "Daily hours must convert to whole minutes."
            )

        self.validate_daily_constraints(
            daily_minutes,
            break_minutes,
            transport_mode
        )

        if (
            not self.is_valid_integer(
                max_attractions_per_day
            )
            or not 1 <= max_attractions_per_day
            <= limits["max_attractions_per_day"]
        ):
            raise ValueError(
                "Maximum attractions per day "
                "must be between 1 and 8."
            )

        start_minutes = self.clock_to_minutes(
            start_time
        )

        self.clock_to_minutes(
            preferred_break_time
        )

        if start_minutes + daily_minutes > 1440:
            raise ValueError(
                "Daily scheduling window crosses midnight."
            )

        if (
            not self.is_valid_number(radius_km)
            or not 0 < radius_km
            <= limits["max_radius_km"]
        ):
            raise ValueError(
                "Radius must be greater than zero "
                "and at most 50 km."
            )

        if (
            not self.is_valid_number(text_weight)
            or not 0 <= text_weight <= 1
        ):
            raise ValueError(
                "Text weight must be between 0 and 1."
            )

        if (
            not isinstance(ranking_method, str)
            or ranking_method not in self.RANKING_METHODS
        ):
            raise ValueError(
                "Unsupported ranking method."
            )

        if not isinstance(require_text_match, bool):
            raise ValueError(
                "require_text_match must be a boolean."
            )

        if (
            ranking_method == "content"
            and not self.normalize_text(interests)
        ):
            raise ValueError(
                "Content ranking requires interests."
            )

        if candidate_limit is None:

            candidate_limit = (
                self.calculate_candidate_limit(
                    days,
                    max_attractions_per_day
                )
            )

        elif (
            not self.is_valid_integer(candidate_limit)
            or not 1 <= candidate_limit
            <= limits["max_candidates"]
        ):
            raise ValueError(
                "Candidate limit must be between 1 and 200."
            )

        return {
            "destination": destination.strip(),
            "latitude": float(latitude),
            "longitude": float(longitude),
            "interests": interests.strip(),
            "days": int(days),
            "daily_hours": float(daily_hours),
            "daily_minutes": int(daily_minutes),
            "transport_mode": transport_mode,
            "max_attractions_per_day": int(
                max_attractions_per_day
            ),
            "start_time": start_time,
            "preferred_break_time": preferred_break_time,
            "break_minutes": int(break_minutes),
            "radius_km": float(radius_km),
            "text_weight": float(text_weight),
            "ranking_method": ranking_method,
            "require_text_match": require_text_match,
            "candidate_limit": int(candidate_limit)
        }

    @staticmethod
    def classify_itinerary_status(
        coverage_available,
        candidate_count,
        scheduled_count,
        scheduled_days,
        requested_days
    ):

        if not coverage_available:
            return "unsupported_destination"

        if candidate_count == 0:
            return "no_matching_attractions"

        if scheduled_count == 0:
            return "insufficient_time"

        if scheduled_days < requested_days:
            return "partial"

        return "success"

    
    def validate_itinerary(self, itinerary):

        request = itinerary["request"]
        summary = itinerary["summary"]
        coverage = itinerary["coverage"]
        schedules = itinerary["daily_schedules"]

        if len(schedules) != request["days"]:
            raise ValueError(
                "Incorrect number of daily schedules."
            )

        visited_ids = []

        total_visit = 0
        total_travel = 0
        total_break = 0
        total_remaining = 0
        scheduled_days = 0
        total_distance = 0.0

        for expected_day, day in enumerate(
            schedules,
            start=1
        ):

            if day["day"] != expected_day:
                raise ValueError(
                    "Incorrect schedule day order."
                )

            visits = [
                event
                for event in day["timeline"]
                if event["event_type"] == "visit"
            ]

            if len(visits) != day["attraction_count"]:
                raise ValueError(
                    "Daily attraction count mismatch."
                )

            if len(visits) > request[
                "max_attractions_per_day"
            ]:
                raise ValueError(
                    "Daily attraction limit exceeded."
                )

            if visits:
                scheduled_days += 1

            visited_ids.extend(
                event["place_id"]
                for event in visits
            )

            if day["total_minutes"] > request[
                "daily_minutes"
            ]:
                raise ValueError(
                    "Daily time budget exceeded."
                )

            if day["remaining_minutes"] < 0:
                raise ValueError(
                    "Negative remaining time."
                )

            if day["total_minutes"] + (
                day["remaining_minutes"]
            ) != request["daily_minutes"]:
                raise ValueError(
                    "Daily time accounting mismatch."
                )

            feasibility = {
                "travel_minutes": day["travel_minutes"],
                "visit_minutes": day["visit_minutes"],
                "break_minutes": day["break_minutes"],
                "attraction_count": day["attraction_count"],
                "total_minutes": day["total_minutes"],
                "available_minutes": request["daily_minutes"]
            }

            self.validate_timeline(
                timeline=day["timeline"],
                start_minutes=self.clock_to_minutes(
                    request["start_time"]
                ),
                feasibility=feasibility
            )

            expected_end = self.minutes_to_clock(
                self.clock_to_minutes(
                    request["start_time"]
                ) + day["total_minutes"]
            )

            if day["end_time"] != expected_end:
                raise ValueError(
                    "Incorrect daily end time."
                )

            if day["start_time"] != request["start_time"]:
                raise ValueError(
                    "Incorrect daily start time."
                )

            expected_latest_return = self.minutes_to_clock(
                self.clock_to_minutes(
                    request["start_time"]
                ) + request["daily_minutes"]
            )

            if day["latest_return_time"] != (
                expected_latest_return
            ):
                raise ValueError(
                    "Incorrect daily return deadline."
                )

            total_visit += day["visit_minutes"]
            total_travel += day["travel_minutes"]
            total_break += day["break_minutes"]
            total_remaining += day["remaining_minutes"]
            total_distance += day["geographic_distance_km"]

        if len(visited_ids) != len(set(visited_ids)):
            raise ValueError(
                "Duplicate scheduled attractions."
            )

        unscheduled_ids = [
            attraction["place_id"]
            for attraction in itinerary[
                "unscheduled_attractions"
            ]
        ]

        if len(unscheduled_ids) != len(
            set(unscheduled_ids)
        ):
            raise ValueError(
                "Duplicate unscheduled attractions."
            )

        if set(visited_ids) & set(unscheduled_ids):
            raise ValueError(
                "Scheduled and unscheduled attractions overlap."
            )

        if len(visited_ids) != summary["scheduled_count"]:
            raise ValueError(
                "Scheduled attraction count mismatch."
            )

        if len(unscheduled_ids) != summary[
            "unscheduled_count"
        ]:
            raise ValueError(
                "Unscheduled attraction count mismatch."
            )

        if len(visited_ids) + len(unscheduled_ids) != (
            summary["candidate_count"]
        ):
            raise ValueError(
                "Candidate accounting mismatch."
            )

        if summary["candidate_count"] != (
            coverage["candidate_count"]
        ):
            raise ValueError(
                "Coverage candidate count mismatch."
            )

        if summary["candidate_count"] > (
            request["candidate_limit"]
        ):
            raise ValueError(
                "Candidate limit exceeded."
            )

        if not coverage["coverage_available"] and (
            summary["candidate_count"] != 0
        ):
            raise ValueError(
                "Unsupported destination has candidates."
            )

        if scheduled_days != summary["scheduled_days"]:
            raise ValueError(
                "Scheduled day count mismatch."
            )

        if summary["requested_days"] != request["days"]:
            raise ValueError(
                "Requested day count mismatch."
            )

        if total_visit != summary["total_visit_minutes"]:
            raise ValueError(
                "Visit duration mismatch."
            )

        if total_travel != summary["total_travel_minutes"]:
            raise ValueError(
                "Travel duration mismatch."
            )

        if total_break != summary["total_break_minutes"]:
            raise ValueError(
                "Break duration mismatch."
            )

        if total_remaining != summary[
            "total_remaining_minutes"
        ]:
            raise ValueError(
                "Remaining duration mismatch."
            )

        total_minutes = (
            total_visit + total_travel + total_break
        )

        if total_minutes != summary["total_minutes"]:
            raise ValueError(
                "Total duration mismatch."
            )

        total_available = (
            request["days"] * request["daily_minutes"]
        )

        if total_available != summary[
            "total_available_minutes"
        ]:
            raise ValueError(
                "Available duration mismatch."
            )

        if total_minutes + total_remaining != total_available:
            raise ValueError(
                "Overall time accounting mismatch."
            )

        expected_utilization = round(
            total_minutes / total_available * 100,
            2
        )

        if summary["utilization_percentage"] != (
            expected_utilization
        ):
            raise ValueError(
                "Utilization percentage mismatch."
            )

        if not math.isclose(
            summary["total_geographic_distance_km"],
            round(total_distance, 4),
            rel_tol=0,
            abs_tol=1e-8
        ):
            raise ValueError(
                "Geographic distance mismatch."
            )

        expected_status = self.classify_itinerary_status(
            coverage["coverage_available"],
            summary["candidate_count"],
            summary["scheduled_count"],
            summary["scheduled_days"],
            request["days"]
        )

        if itinerary["status"] != expected_status:
            raise ValueError(
                "Incorrect itinerary status."
            )

        # Reject NaN, Infinity and unsupported JSON types.
        json.dumps(
            itinerary,
            allow_nan=False,
            ensure_ascii=False
        )

        return True


    def generate_itinerary(
        self,
        destination,
        latitude,
        longitude,
        interests="",
        days=3,
        daily_hours=8,
        transport_mode="taxi",
        max_attractions_per_day=4,
        start_time="09:00",
        preferred_break_time="12:30",
        break_minutes=60,
        radius_km=10.0,
        text_weight=0.8,
        ranking_method="hybrid",
        require_text_match=True,
        candidate_limit=None
    ):

        # ---------------------------------
        # 1. Validate the complete request
        # ---------------------------------

        request = self.validate_itinerary_request(
            destination=destination,
            latitude=latitude,
            longitude=longitude,
            interests=interests,
            days=days,
            daily_hours=daily_hours,
            transport_mode=transport_mode,
            max_attractions_per_day=max_attractions_per_day,
            start_time=start_time,
            preferred_break_time=preferred_break_time,
            break_minutes=break_minutes,
            radius_km=radius_km,
            text_weight=text_weight,
            ranking_method=ranking_method,
            require_text_match=require_text_match,
            candidate_limit=candidate_limit
        )

        # ---------------------------------
        # 2. Determine destination coverage
        # ---------------------------------

        supported_destinations = {
            name.strip().lower(): name
            for name in self.available_destinations()
        }

        destination_key = request[
            "destination"
        ].lower()

        coverage_available = (
            destination_key in supported_destinations
        )

        canonical_destination = (
            supported_destinations.get(
                destination_key,
                request["destination"]
            )
        )

        request["destination"] = canonical_destination

        if coverage_available:

            mapped_attraction_count = len(
                self.get_attractions(
                    canonical_destination
                )
            )

            # -----------------------------
            # 3. Rank attraction candidates
            # -----------------------------

            candidates = self.rank_attractions(
                destination=canonical_destination,
                latitude=request["latitude"],
                longitude=request["longitude"],
                interests=request["interests"],
                radius_km=request["radius_km"],
                top_n=request["candidate_limit"],
                text_weight=request["text_weight"],
                ranking_method=request["ranking_method"],
                require_text_match=request[
                    "require_text_match"
                ]
            )

        else:

            mapped_attraction_count = 0

            candidates = self.empty_ranking_results()

        # ---------------------------------
        # 4. Allocate attractions
        # ---------------------------------

        allocation = self.allocate_attractions(
            candidates=candidates,
            latitude=request["latitude"],
            longitude=request["longitude"],
            days=request["days"],
            daily_minutes=request["daily_minutes"],
            max_attractions_per_day=request[
                "max_attractions_per_day"
            ],
            break_minutes=request["break_minutes"],
            transport_mode=request["transport_mode"]
        )

        # ---------------------------------
        # 5. Generate detailed schedules
        # ---------------------------------

        schedule = self.generate_schedules(
            allocation=allocation,
            latitude=request["latitude"],
            longitude=request["longitude"],
            start_time=request["start_time"],
            preferred_break_time=request[
                "preferred_break_time"
            ]
        )

        daily_schedules = schedule["daily_schedules"]

        scheduled_days = sum(
            day["attraction_count"] > 0
            for day in daily_schedules
        )

        # ---------------------------------
        # 6. Classify the outcome
        # ---------------------------------

        status = self.classify_itinerary_status(
            coverage_available=coverage_available,
            candidate_count=len(candidates),
            scheduled_count=schedule["scheduled_count"],
            scheduled_days=scheduled_days,
            requested_days=request["days"]
        )

        messages = {
            "success": (
                "An itinerary was generated with attractions "
                "scheduled on every requested day."
            ),
            "partial": (
                "An itinerary was generated, but some days "
                "have no scheduled attractions."
            ),
            "unsupported_destination": (
                "Attraction dataset coverage is unavailable "
                "for this destination."
            ),
            "no_matching_attractions": (
                "No attractions satisfy the current "
                "interest and location filters."
            ),
            "insufficient_time": (
                "No candidate attractions could be allocated "
                "within the requested daily time constraints."
            )
        }

        # ---------------------------------
        # 7. Calculate summary statistics
        # ---------------------------------

        total_available_minutes = (
            request["days"] * request["daily_minutes"]
        )

        total_distance = sum(
            day["geographic_distance_km"]
            for day in daily_schedules
        )

        effective_ranking_methods = sorted(
            set(
                candidates["ranking_method"].tolist()
            )
        )

        # ---------------------------------
        # 8. Construct the complete response
        # ---------------------------------

        itinerary = {
            "status": status,
            "message": messages[status],
            "destination": canonical_destination,

            "request": request,

            "coverage": {
                "coverage_available": coverage_available,
                "mapped_attraction_count": (
                    mapped_attraction_count
                ),
                "candidate_count": len(candidates),
                "candidate_limit": request["candidate_limit"],
                "supported_destinations": (
                    self.available_destinations()
                ),
                "source": "OpenStreetMap",
                "coverage_status": "incomplete_mapping_possible"
            },

            "summary": {
                "requested_days": request["days"],
                "scheduled_days": scheduled_days,
                "empty_days": (
                    request["days"] - scheduled_days
                ),
                "candidate_count": len(candidates),
                "scheduled_count": schedule["scheduled_count"],
                "unscheduled_count": allocation[
                    "unscheduled_count"
                ],
                "total_visit_minutes": schedule[
                    "total_visit_minutes"
                ],
                "total_travel_minutes": schedule[
                    "total_travel_minutes"
                ],
                "total_break_minutes": schedule[
                    "total_break_minutes"
                ],
                "total_minutes": schedule["total_minutes"],
                "total_available_minutes": (
                    total_available_minutes
                ),
                "total_remaining_minutes": schedule[
                    "total_remaining_minutes"
                ],
                "total_geographic_distance_km": round(
                    float(total_distance),
                    4
                ),
                "utilization_percentage": round(
                    schedule["total_minutes"]
                    / total_available_minutes
                    * 100,
                    2
                )
            },

            "daily_schedules": daily_schedules,

            "unscheduled_attractions": allocation[
                "unscheduled_attractions"
            ],

            "methodology": {
                "requested_ranking_method": request[
                    "ranking_method"
                ],
                "effective_ranking_methods": (
                    effective_ranking_methods
                ),
                "allocation_method": (
                    "ranked_greedy_with_route_feasibility"
                ),
                "route_algorithm": "nearest_neighbor_2opt",
                "route_objective": "estimated_travel_minutes",
                "distance_type": "great_circle",
                "travel_time_status": "heuristic_estimate",
                "visit_duration_status": "heuristic_estimate",
                "break_placement": (
                    "nearest_attraction_completion_time"
                ),
                "optimality_guaranteed": False
            },

            "limitations": [
                "OpenStreetMap attraction coverage may be incomplete.",
                "Travel times are heuristic estimates.",
                "Visit durations are estimated by attraction category.",
                "Opening hours are not verified or enforced.",
                "Entry fees and ticket availability are not verified.",
                "Actual road routes and live traffic are not used.",
                "Public transport schedules are not used.",
                "Meal break locations are not verified restaurants.",
                "The greedy allocation is not globally optimal.",
                "The candidate pool may exclude additional attractions."
            ]
        }

        # ---------------------------------
        # 9. Validate candidate identity
        # ---------------------------------

        candidate_ids = set(
            candidates["place_id"].tolist()
        )

        scheduled_ids = {
            event["place_id"]
            for day in daily_schedules
            for event in day["timeline"]
            if event["event_type"] == "visit"
        }

        unscheduled_ids = {
            attraction["place_id"]
            for attraction in itinerary[
                "unscheduled_attractions"
            ]
        }

        if scheduled_ids | unscheduled_ids != candidate_ids:
            raise ValueError(
                "Candidate identity accounting mismatch."
            )

        # ---------------------------------
        # 10. Validate and return
        # ---------------------------------

        self.validate_itinerary(itinerary)

        return itinerary



    @classmethod
    def compare_routes(
        cls,
        coordinates,
        start_index=0,
        return_to_start=True
    ):

        matrix = cls.build_distance_matrix(
            coordinates
        )

        baseline_route = cls.original_order_route(
            matrix,
            start_index,
            return_to_start
        )

        optimized_route = cls.nearest_neighbor(
            matrix,
            start_index,
            return_to_start
        )

        baseline_distance = cls.calculate_route_distance(
            matrix,
            baseline_route
        )

        optimized_distance = cls.calculate_route_distance(
            matrix,
            optimized_route
        )

        distance_saved = (
            baseline_distance
            - optimized_distance
        )

        improvement = (
            distance_saved / baseline_distance * 100
            if baseline_distance > 0
            else 0.0
        )

        return {
            "algorithm": "nearest_neighbor",
            "distance_type": "great_circle",
            "location_count": len(matrix),
            "start_index": int(start_index),
            "return_to_start": return_to_start,
            "baseline_route": baseline_route,
            "optimized_route": optimized_route,
            "baseline_distance_km": round(
                baseline_distance, 4
            ),
            "optimized_distance_km": round(
                optimized_distance, 4
            ),
            "distance_saved_km": round(
                distance_saved, 4
            ),
            "improvement_percentage": round(
                improvement, 4
            )
        }

    @classmethod
    def validate_closed_tour(cls, matrix, route):

        if not isinstance(
            route,
            (list, tuple, np.ndarray)
        ):

            raise ValueError(
                "Route must be a sequence."
            )

        if (
            isinstance(route, np.ndarray)
            and route.ndim != 1
        ):

            raise ValueError(
                "Route must be one-dimensional."
            )

        route = list(route)

        size = len(matrix)

        if len(route) != size + 1:

            raise ValueError(
                "Closed tour must visit every location once."
            )

        for index in route:

            if (
                not cls.is_valid_integer(index)
                or index < 0
                or index >= size
            ):

                raise ValueError(
                    "Invalid route index."
                )

        if route[0] != route[-1]:

            raise ValueError(
                "Closed tour must return to its start."
            )

        if sorted(route[:-1]) != list(range(size)):

            raise ValueError(
                "Route contains missing or repeated locations."
            )

        return [int(index) for index in route]


    @staticmethod
    def _route_distance_unchecked(matrix, route):

        indices = np.asarray(
            route,
            dtype=int
        )

        return float(

            matrix[
                indices[:-1],
                indices[1:]
            ].sum()

        )

    @classmethod
    def exact_tsp(
        cls,
        matrix,
        start_index=0
    ):

        matrix = cls.validate_distance_matrix(
            matrix
        )

        size = len(matrix)

        cls.validate_start_index(
            start_index,
            size
        )

        if size > 9:

            raise ValueError(
                "Exact TSP supports at most 8 attractions."
            )

        start_index = int(start_index)

        remaining = [

            index

            for index in range(size)

            if index != start_index

        ]

        best_route = None

        best_distance = float("inf")

        evaluated_routes = 0

        for order in permutations(remaining):

            route = [
                start_index,
                *order,
                start_index
            ]

            distance = (
                cls._route_distance_unchecked(
                    matrix,
                    route
                )
            )

            evaluated_routes += 1

            if distance < best_distance:

                best_distance = distance

                best_route = route

        return {

            "algorithm": "exact_tsp",

            "route": best_route,

            "distance_km": best_distance,

            "evaluated_routes": evaluated_routes,

            "optimal": True,

            "distance_type": "great_circle"

        }

    
    @classmethod
    def two_opt(
        cls,
        matrix,
        route,
        max_iterations=100
    ):

        matrix = cls.validate_distance_matrix(
            matrix
        )

        best_route = cls.validate_closed_tour(
            matrix,
            route
        )

        if (
            not cls.is_valid_integer(max_iterations)
            or max_iterations <= 0
        ):

            raise ValueError(
                "max_iterations must be a positive integer."
            )

        initial_distance = (
            cls._route_distance_unchecked(
                matrix,
                best_route
            )
        )

        best_distance = initial_distance

        history = [initial_distance]

        iterations = 0

        converged = False

        tolerance = 1e-10

        while iterations < max_iterations:

            best_delta = -tolerance

            best_swap = None

            for i in range(
                1,
                len(best_route) - 2
            ):

                for j in range(
                    i + 1,
                    len(best_route) - 1
                ):

                    a = best_route[i - 1]
                    b = best_route[i]

                    c = best_route[j]
                    d = best_route[j + 1]

                    old_distance = (
                        matrix[a, b]
                        + matrix[c, d]
                    )

                    new_distance = (
                        matrix[a, c]
                        + matrix[b, d]
                    )

                    delta = (
                        new_distance
                        - old_distance
                    )

                    if delta < best_delta:

                        best_delta = delta

                        best_swap = (i, j)

            if best_swap is None:

                converged = True

                break

            i, j = best_swap

            candidate_route = best_route.copy()

            candidate_route[i:j + 1] = (
                candidate_route[i:j + 1][::-1]
            )

            candidate_distance = (
                cls._route_distance_unchecked(
                    matrix,
                    candidate_route
                )
            )

            if candidate_distance >= (
                best_distance - tolerance
            ):

                break

            best_route = candidate_route

            best_distance = candidate_distance

            history.append(best_distance)

            iterations += 1

        distance_saved = (
            initial_distance
            - best_distance
        )

        improvement = (

            distance_saved
            / initial_distance
            * 100

            if initial_distance > 0

            else 0.0

        )

        return {

            "algorithm": "two_opt",

            "route": best_route,

            "initial_distance_km": initial_distance,

            "distance_km": best_distance,

            "distance_saved_km": distance_saved,

            "improvement_percentage": improvement,

            "iterations": iterations,

            "converged": converged,

            "history": history,

            "distance_type": "great_circle"

        }

    @classmethod
    def optimality_gap(
        cls,
        heuristic_distance,
        optimal_distance
    ):

        for value in [
            heuristic_distance,
            optimal_distance
        ]:

            if (
                not cls.is_valid_number(value)
                or value < 0
            ):

                raise ValueError(
                    "Distances must be finite and non-negative."
                )

        if heuristic_distance < optimal_distance - 1e-8:

            raise ValueError(
                "Heuristic distance cannot be below the optimum."
            )

        if optimal_distance == 0:

            return (
                0.0
                if heuristic_distance == 0
                else None
            )

        return max(

            0.0,

            (
                heuristic_distance
                - optimal_distance
            )

            / optimal_distance

            * 100

        )

    
    @classmethod
    def optimize_route(
        cls,
        coordinates,
        start_index=0,
        algorithm="nearest_neighbor_2opt",
        max_iterations=100
    ):

        supported_algorithms = {

            "original_order",

            "nearest_neighbor",

            "nearest_neighbor_2opt",

            "exact_tsp"

        }

        if (
            not isinstance(algorithm, str)
            or algorithm not in supported_algorithms
        ):

            raise ValueError(
                "Unsupported optimization algorithm."
            )

        if (
            not cls.is_valid_integer(max_iterations)
            or max_iterations <= 0
        ):

            raise ValueError(
                "max_iterations must be a positive integer."
            )

        matrix = cls.build_distance_matrix(
            coordinates
        )

        cls.validate_start_index(
            start_index,
            len(matrix)
        )

        baseline_route = cls.original_order_route(
            matrix,
            start_index
        )

        baseline_distance = (
            cls._route_distance_unchecked(
                matrix,
                baseline_route
            )
        )

        iterations = 0

        evaluated_routes = None

        converged = None

        history = []

        if algorithm == "original_order":

            route = baseline_route.copy()

        elif algorithm == "nearest_neighbor":

            route = cls.nearest_neighbor(
                matrix,
                start_index
            )

        elif algorithm == "nearest_neighbor_2opt":

            initial_route = cls.nearest_neighbor(
                matrix,
                start_index
            )

            result = cls.two_opt(
                matrix,
                initial_route,
                max_iterations
            )

            route = result["route"]

            iterations = result["iterations"]

            converged = result["converged"]

            history = result["history"]

        else:

            result = cls.exact_tsp(
                matrix,
                start_index
            )

            route = result["route"]

            evaluated_routes = result[
                "evaluated_routes"
            ]

        optimized_distance = (
            cls._route_distance_unchecked(
                matrix,
                route
            )
        )

        distance_saved = (
            baseline_distance
            - optimized_distance
        )

        improvement = (

            distance_saved
            / baseline_distance
            * 100

            if baseline_distance > 0

            else 0.0

        )

        return {

            "algorithm": algorithm,

            "distance_type": "great_circle",

            "location_count": len(matrix),

            "start_index": int(start_index),

            "return_to_start": True,

            "baseline_route": baseline_route,

            "optimized_route": route,

            "baseline_distance_km": round(
                baseline_distance, 4
            ),

            "optimized_distance_km": round(
                optimized_distance, 4
            ),

            "distance_saved_km": round(
                distance_saved, 4
            ),

            "improvement_percentage": round(
                improvement, 4
            ),

            "iterations": iterations,

            "evaluated_routes": evaluated_routes,

            "converged": converged,

            "optimality_guaranteed": (
                algorithm == "exact_tsp"
            ),

            "convergence_history": [
                round(value, 8)
                for value in history
            ]

        }

    @classmethod
    def distances_from_reference(
        cls,
        latitude,
        longitude,
        coordinates
    ):

        reference = cls.validate_coordinates(

            [[latitude, longitude]]

        )[0]

        coordinates = cls.validate_coordinates(

            coordinates

        )

        reference_radians = np.radians(

            reference

        )

        coordinate_radians = np.radians(

            coordinates

        )

        delta_latitude = (

            coordinate_radians[:, 0]

            - reference_radians[0]

        )

        delta_longitude = (

            coordinate_radians[:, 1]

            - reference_radians[1]

        )

        a = (

            np.sin(delta_latitude / 2) ** 2

            +

            np.cos(reference_radians[0])

            * np.cos(coordinate_radians[:, 0])

            * np.sin(delta_longitude / 2) ** 2

        )

        a = np.clip(a, 0, 1)

        return (

            2

            * cls.EARTH_RADIUS_KM

            * np.arcsin(np.sqrt(a))

        )

    @classmethod
    def empty_ranking_results(cls):

        return pd.DataFrame(

            columns=cls.RANKING_RESULT_COLUMNS

        )

    
    def rank_attractions(
        self,
        destination,
        latitude,
        longitude,
        interests="",
        radius_km=10.0,
        top_n=20,
        text_weight=0.8,
        ranking_method="hybrid",
        require_text_match=True
    ):

        # ---------------------------------
        # 1. Validate user inputs
        # ---------------------------------

        if (
            not isinstance(destination, str)
            or not destination.strip()
        ):

            raise ValueError(
                "Destination must be a non-empty string."
            )

        self.validate_coordinates([
            [latitude, longitude]
        ])

        if not isinstance(interests, str):

            raise ValueError(
                "Interests must be a string."
            )

        if (
            not self.is_valid_number(radius_km)
            or radius_km <= 0
        ):

            raise ValueError(
                "radius_km must be positive and finite."
            )

        if (
            not self.is_valid_integer(top_n)
            or top_n <= 0
        ):

            raise ValueError(
                "top_n must be a positive integer."
            )

        if (
            not self.is_valid_number(text_weight)
            or not 0 <= text_weight <= 1
        ):

            raise ValueError(
                "text_weight must be between 0 and 1."
            )

        if (
            not isinstance(ranking_method, str)
            or ranking_method not in self.RANKING_METHODS
        ):

            raise ValueError(
                "Unsupported attraction ranking method."
            )

        if not isinstance(require_text_match, bool):

            raise ValueError(
                "require_text_match must be a boolean."
            )

        normalized_interests = self.normalize_text(
            interests
        )

        if (
            ranking_method == "content"
            and not normalized_interests
        ):

            raise ValueError(
                "Content ranking requires interests."
            )

        # ---------------------------------
        # 2. Filter by destination
        # ---------------------------------

        destination_key = (
            destination.strip().lower()
        )

        candidates = self.df[
            self.df["destination_key"]
            == destination_key
        ].copy()

        if candidates.empty:

            return self.empty_ranking_results()

        # ---------------------------------
        # 3. Calculate geographic distances
        # ---------------------------------

        candidates["distance_km"] = (
            self.distances_from_reference(
                latitude,
                longitude,
                candidates[
                    ["latitude", "longitude"]
                ].to_numpy(dtype=float)
            )
        )

        candidates = candidates[
            candidates["distance_km"]
            <= radius_km
        ].copy()

        if candidates.empty:

            return self.empty_ranking_results()

        # ---------------------------------
        # 4. Calculate proximity scores
        # ---------------------------------

        candidates["proximity_score"] = (
            1
            - candidates["distance_km"]
            / radius_km
        ).clip(0, 1)

        candidates["text_score"] = 0.0

        effective_method = ranking_method

        # ---------------------------------
        # 5. Calculate text relevance
        # ---------------------------------

        if (
            normalized_interests
            and ranking_method != "distance"
        ):

            query_vector = self.vectorizer.transform(
                [normalized_interests]
            )

            if query_vector.nnz == 0:

                if (
                    require_text_match
                    or ranking_method == "content"
                ):

                    return self.empty_ranking_results()

                effective_method = "distance"

            else:

                candidate_indices = (
                    candidates.index.to_numpy()
                )

                text_scores = cosine_similarity(

                    query_vector,

                    self.tfidf_matrix[
                        candidate_indices
                    ]

                ).flatten()

                candidates["text_score"] = np.clip(
                    text_scores,
                    0,
                    1
                )

                if require_text_match:

                    candidates = candidates[
                        candidates["text_score"] > 0
                    ].copy()

                if candidates.empty:

                    return self.empty_ranking_results()

                if (
                    ranking_method == "hybrid"
                    and not candidates["text_score"].gt(0).any()
                ):

                    effective_method = "distance"

        elif ranking_method == "hybrid":

            effective_method = "distance"

        # ---------------------------------
        # 6. Calculate final ranking score
        # ---------------------------------

        if effective_method == "content":

            candidates["final_score"] = (
                candidates["text_score"]
            )

        elif effective_method == "distance":

            candidates["final_score"] = (
                candidates["proximity_score"]
            )

        else:

            candidates["final_score"] = (

                text_weight
                * candidates["text_score"]

                +

                (1 - text_weight)
                * candidates["proximity_score"]

            )

        candidates["ranking_method"] = (
            effective_method
        )

        # ---------------------------------
        # 7. Deterministic ranking
        # ---------------------------------

        candidates = candidates.sort_values(

            by=[
                "final_score",
                "metadata_score",
                "distance_km",
                "name",
                "place_id"
            ],

            ascending=[
                False,
                False,
                True,
                True,
                True
            ]

        )

        # ---------------------------------
        # 8. Return the attraction shortlist
        # ---------------------------------

        return (

            candidates[
                self.RANKING_RESULT_COLUMNS
            ]

            .head(top_n)

            .reset_index(drop=True)

        )


 

if __name__ == "__main__":

    optimizer = ItineraryOptimizer()

    print(
        "Available destinations:",
        optimizer.available_destinations()
    )

    attractions = (
        optimizer.get_attractions("Jaipur")
        .sort_values("place_id")
        .head(10)
    )

    if attractions.empty:

        print("No Jaipur attractions available.")

    else:

        coordinates = np.vstack([
            [26.9124, 75.7873],
            attractions[
                ["latitude", "longitude"]
            ].to_numpy(dtype=float)
        ])

        result = optimizer.compare_routes(
            coordinates
        )

        print("\nRoute comparison:")

        for key, value in result.items():

            print(f"{key}: {value}")

   
