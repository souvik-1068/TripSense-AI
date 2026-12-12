
import math
import re
from numbers import Real
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parents[1]

DATA_PATH = (
    BASE_DIR / "data/processed/food_nightlife_places.csv"
)

MODEL_PATH = (
    BASE_DIR / "ml/saved_models/place_recommender.joblib"
)


class PlaceRecommender:

    CATEGORY_MAP = {
        "restaurant": ["restaurant"],
        "cafe": ["cafe"],
        "fast_food": ["fast_food"],
        "bar": ["bar"],
        "pub": ["pub"],
        "nightclub": ["nightclub"],
        "food": ["restaurant", "cafe", "fast_food"],
        "nightlife": ["bar", "pub", "nightclub"],
        "all": [
            "restaurant",
            "cafe",
            "fast_food",
            "bar",
            "pub",
            "nightclub"
        ]
    }

    RESULT_COLUMNS = [
        "place_id",
        "name",
        "destination",
        "category",
        "cuisine",
        "latitude",
        "longitude",
        "distance_km",
        "text_score",
        "proximity_score",
        "final_score",
        "ranking_method",
        "metadata_score",
        "opening_hours",
        "website",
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

        # TF-IDF feature extraction

        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2)
        )

        self.tfidf_matrix = (
            self.vectorizer.fit_transform(
                self.df["combined_features"]
            )
        )

    def validate_dataset(self):

        required_columns = {
            "place_id",
            "name",
            "destination",
            "category",
            "cuisine",
            "latitude",
            "longitude",
            "combined_features",
            "metadata_score",
            "opening_hours",
            "website",
            "source",
            "retrieved_at"
        }

        missing = (
            required_columns - set(self.df.columns)
        )

        if missing:
            raise ValueError(
                f"Missing dataset columns: {missing}"
            )

        if self.df.empty:
            raise ValueError("Place dataset is empty.")

        # Validate required text fields

        for column in [
            "place_id",
            "name",
            "destination",
            "category",
            "combined_features"
        ]:

            if self.df[column].isna().any():
                raise ValueError(
                    f"Missing values in {column}"
                )

            self.df[column] = (
                self.df[column]
                .astype(str)
                .str.strip()
            )

            if self.df[column].eq("").any():
                raise ValueError(
                    f"Empty values in {column}"
                )

        # Validate coordinates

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

            raise ValueError("Invalid latitude values.")

        if not self.df["longitude"].between(
            -180, 180
        ).all():

            raise ValueError("Invalid longitude values.")

        self.df["metadata_score"] = pd.to_numeric(
            self.df["metadata_score"],
            errors="coerce"
        )

        if not self.df["metadata_score"].between(
            0, 1
        ).all():

            raise ValueError("Invalid metadata scores.")

        if not self.df["category"].isin(
            self.CATEGORY_MAP["all"]
        ).all():

            raise ValueError("Invalid place categories.")

        if self.df.duplicated(
            subset=["destination", "place_id"]
        ).any():

            raise ValueError("Duplicate place records.")

    @staticmethod
    def normalize_text(value):

        value = value.lower().strip()

        value = re.sub(r"[;,|_]", " ", value)

        return re.sub(r"\s+", " ", value).strip()

    @classmethod
    def matches_cuisine(cls, cuisine, preferences):

        if pd.isna(cuisine):
            return False

        cuisine_text = cls.normalize_text(
            str(cuisine)
        )

        preference_text = cls.normalize_text(
            preferences
        )

        if cuisine_text in [
            "", "unknown", "none", "nan"
        ]:
            return False

        requested_words = set(
            re.findall(r"\b\w+\b", preference_text)
        )

        cuisine_words = set(
            re.findall(r"\b\w+\b", cuisine_text)
        )

        return (
            bool(requested_words)
            and requested_words.issubset(cuisine_words)
        )

    @staticmethod
    def is_valid_number(value):

        return (
            isinstance(value, Real)
            and not isinstance(value, bool)
            and math.isfinite(value)
        )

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
            +
            np.cos(lat1)
            * np.cos(lat2)
            * np.sin(delta_lon / 2) ** 2
        )

        a = np.clip(a, 0, 1)

        return (
            2 * earth_radius
            * np.arcsin(np.sqrt(a))
        )

    def available_destinations(self):

        return sorted(
            self.df["destination"].unique().tolist()
        )

    def available_categories(self, destination=None):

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
            data["category"].unique().tolist()
        )

    def empty_results(self):

        return pd.DataFrame(
            columns=self.RESULT_COLUMNS
        )

    def recommend(
        self,
        destination,
        category="food",
        preferences="",
        latitude=None,
        longitude=None,
        radius_km=5,
        top_n=10,
        text_weight=0.7,
        ranking_method="hybrid",
        require_text_match=True,
        strict_cuisine=False
    ):

        # Input validation

        if (
            not isinstance(destination, str)
            or not destination.strip()
        ):

            raise ValueError(
                "Destination cannot be empty."
            )

        destination = destination.strip().lower()

        if not isinstance(category, str):
            raise ValueError(
                "Category must be a string."
            )

        category = self.normalize_text(
            category
        ).replace(" ", "_")

        if category not in self.CATEGORY_MAP:
            raise ValueError(
                f"Unsupported category: {category}"
            )

        if not isinstance(preferences, str):
            raise ValueError(
                "Preferences must be a string."
            )

        preferences = self.normalize_text(
            preferences
        )

        if type(top_n) is not int or top_n < 1:
            raise ValueError(
                "top_n must be a positive integer."
            )

        if (
            not self.is_valid_number(radius_km)
            or radius_km <= 0
        ):

            raise ValueError(
                "Radius must be positive."
            )

        if (
            not self.is_valid_number(text_weight)
            or not 0 <= text_weight <= 1
        ):

            raise ValueError(
                "Text weight must be between 0 and 1."
            )

        if ranking_method not in [
            "hybrid",
            "content",
            "distance"
        ]:

            raise ValueError(
                "Invalid ranking method."
            )

        if type(require_text_match) is not bool:
            raise ValueError(
                "require_text_match must be boolean."
            )

        # Validate user coordinates

        has_location = (
            latitude is not None
            and longitude is not None
        )

        if (
            (latitude is None)
            != (longitude is None)
        ):

            raise ValueError(
                "Provide both latitude and longitude."
            )

        if has_location:

            if (
                not self.is_valid_number(latitude)
                or not -90 <= latitude <= 90
            ):

                raise ValueError("Invalid latitude.")

            if (
                not self.is_valid_number(longitude)
                or not -180 <= longitude <= 180
            ):

                raise ValueError("Invalid longitude.")

        if (
            ranking_method == "distance"
            and not has_location
        ):

            raise ValueError(
                "Distance ranking requires coordinates."
            )

        if (
            ranking_method == "content"
            and not preferences
        ):

            raise ValueError(
                "Content ranking requires preferences."
            )

        if not has_location and not preferences:
            raise ValueError(
                "Provide preferences or coordinates."
            )

        # Filter destination and category

        candidates = self.df[
            (self.df["destination_key"] == destination)
            &
            self.df["category"].isin(
                self.CATEGORY_MAP[category]
            )
        ].copy()

        if candidates.empty:
            return self.empty_results()

        # Geographic filtering

        candidates["distance_km"] = np.nan
        candidates["proximity_score"] = np.nan

        if has_location:

            candidates["distance_km"] = (
                self.haversine_distance(
                    latitude,
                    longitude,
                    candidates["latitude"].to_numpy(),
                    candidates["longitude"].to_numpy()
                )
            )

            candidates = candidates[
                candidates["distance_km"] <= radius_km
            ].copy()

            if candidates.empty:
                return self.empty_results()

            candidates["proximity_score"] = (
                1 - candidates["distance_km"] / radius_km
            ).clip(0, 1)

        if strict_cuisine:

            cuisine_mask = candidates["cuisine"].apply(
                lambda value: self.matches_cuisine(
                    value,
                    preferences
                )
            )

            candidates = candidates[cuisine_mask].copy()

            if candidates.empty:
                return self.empty_results()
        
        # Calculate text similarity

        candidates["text_score"] = np.nan

        if preferences:

            query_vector = self.vectorizer.transform(
                [preferences]
            )

            candidate_matrix = self.tfidf_matrix[
                candidates.index.to_numpy()
            ]

            candidates["text_score"] = (
                cosine_similarity(
                    query_vector,
                    candidate_matrix
                ).ravel()
            )

            # Avoid presenting unrelated places
            # as confirmed preference matches.

            if require_text_match:

                candidates = candidates[
                    candidates["text_score"] > 0
                ].copy()

                if candidates.empty:
                    return self.empty_results()

        
        if type(strict_cuisine) is not bool:
            raise ValueError(
                "strict_cuisine must be boolean."
            )

        if strict_cuisine and not preferences:
            raise ValueError(
                "Strict cuisine matching requires preferences."
            )

        
        # Select effective ranking method

        effective_method = ranking_method

        if ranking_method == "hybrid":

            if not preferences:
                effective_method = "distance"

            elif not has_location:
                effective_method = "content"

        # Calculate final ranking scores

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

        # Deterministic ranking

        candidates = candidates.sort_values(
            by=[
                "final_score",
                "distance_km",
                "name",
                "place_id"
            ],
            ascending=[
                False,
                True,
                True,
                True
            ],
            na_position="last"
        )

        return (
            candidates[self.RESULT_COLUMNS]
            .head(top_n)
            .reset_index(drop=True)
        )

    def save_model(self, model_path=MODEL_PATH):

        model_path = Path(model_path)

        model_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        model_data = {
            "df": self.df,
            "vectorizer": self.vectorizer,
            "tfidf_matrix": self.tfidf_matrix
        }

        joblib.dump(
            model_data,
            model_path
        )

        return model_path

    @classmethod
    def load_model(cls, model_path=MODEL_PATH):

        model_data = joblib.load(model_path)

        model = cls.__new__(cls)

        model.df = model_data["df"]

        model.vectorizer = model_data["vectorizer"]

        model.tfidf_matrix = model_data["tfidf_matrix"]

        return model


if __name__ == "__main__":

    recommender = PlaceRecommender()

    print("=" * 60)
    print("TRIPSENSE AI - PLACE RECOMMENDATION ENGINE")
    print("=" * 60)

    print("\nTotal establishments:", len(recommender.df))

    print("\nAvailable destinations:")

    print(recommender.available_destinations())

    print("\nTF-IDF matrix shape:")

    print(recommender.tfidf_matrix.shape)

    results = recommender.recommend(
        destination="Goa",
        category="restaurant",
        preferences="seafood",
        latitude=15.5439,
        longitude=73.7553,
        radius_km=5,
        top_n=10
    )

    print("\nRecommended restaurants:")

    print(
        results[[
            "name",
            "category",
            "cuisine",
            "distance_km",
            "text_score",
            "final_score"
        ]].round(4).to_string(index=False)
    )

    model_path = recommender.save_model()

    print("\nModel saved:", model_path)
