import re
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


BASE_DIR = Path(__file__).resolve().parents[1]

DESTINATIONS_PATH = (
    BASE_DIR / "data/raw/destinations.csv"
)

FEATURES_PATH = (
    BASE_DIR / "data/processed/destination_features.csv"
)

MODEL_DIR = BASE_DIR / "ml/saved_models"


class DestinationRecommender:

    OSM_INTEREST_MAPPING = {
        "food": "food_ratio",
        "seafood": "food_ratio",
        "street food": "food_ratio",
        "restaurant": "food_ratio",
        "cafe": "food_ratio",

        "nightlife": "nightlife_ratio",
        "bar": "nightlife_ratio",
        "pub": "nightlife_ratio",
        "clubbing": "nightlife_ratio",

        "history": "attraction_ratio",
        "heritage": "attraction_ratio",
        "culture": "attraction_ratio",
        "architecture": "attraction_ratio",
        "sightseeing": "attraction_ratio",
        "museum": "attraction_ratio",

        "bike rental": "rental_ratio",
        "scooty": "rental_ratio",
        "cycling": "rental_ratio",

        "public transport": "transport_ratio",
        "bus": "transport_ratio",
        "train": "transport_ratio"
    }

    def __init__(
        self,
        destinations_path=DESTINATIONS_PATH,
        features_path=FEATURES_PATH
    ):


        self.destinations = pd.read_csv(destinations_path)
        self.features = pd.read_csv(features_path)

        # Normalize destination names for merging
        self.destinations["destination"] = (
            self.destinations["destination"].str.strip()
        )

        self.features["destination"] = (
            self.features["destination"].str.strip()
        )

        # Combine prototype and real-world data
        self.df = self.destinations.merge(
            self.features,
            on="destination",
            how="left",
            validate="one_to_one",
            indicator=True
        )

        self.df["has_osm_data"] = (
            self.df["_merge"] == "both"
        )

        self.df = self.df.drop(columns=["_merge"])

        # Validate numeric features
        for column in ["daily_budget", "ideal_days"]:

            self.df[column] = pd.to_numeric(
                self.df[column],
                errors="raise"
            )

            if (
                not self.df[column].map(math.isfinite).all()
                or (self.df[column] <= 0).any()
            ):
                raise ValueError(
                    f"Invalid values in {column}"
                )

        # Create text features
        self.df["combined_features"] = (
            self.df["category"].fillna("") + " " +
            self.df["interests"].fillna("")
        ).str.lower().str.strip()

        # Fit TF-IDF vectorizer
        self.vectorizer = TfidfVectorizer(
            stop_words="english"
        )

        self.tfidf_matrix = (
            self.vectorizer.fit_transform(
                self.df["combined_features"]
            )
        )

        # Destination-to-destination similarity
        self.similarity_matrix = cosine_similarity(
            self.tfidf_matrix
        )

    def recommend_similar(
        self,
        destination,
        top_n=5
    ):

        if type(top_n) is not int or top_n <= 0:
            raise ValueError("top_n must be a positive integer")

        destination = destination.strip().lower()

        matches = self.df.index[
            self.df["destination"].str.lower()
            == destination
        ]

        if len(matches) == 0:
            raise ValueError("Destination not found")

        index = matches[0]

        scores = self.similarity_matrix[index]

        results = self.df[[
            "destination",
            "category",
            "interests",
            "daily_budget",
            "ideal_days"
        ]].copy()

        results["similarity_score"] = scores

        # Exclude the input destination
        results = results.drop(index)

        results = results[
            results["similarity_score"] > 0
        ]

        return results.sort_values(
            "similarity_score",
            ascending=False
        ).head(top_n).reset_index(drop=True)


    def calculate_osm_scores(self, interests):

        interests = interests.lower().strip()

        matched_columns = set()

        # Identify relevant OSM feature categories
        for keyword, column in self.OSM_INTEREST_MAPPING.items():

            pattern = r"\b" + re.escape(keyword) + r"\b"

            if re.search(pattern, interests):
                matched_columns.add(column)

        # Missing means unavailable, not zero
        scores = pd.Series(
            np.nan,
            index=self.df.index,
            dtype=float
        )

        if not matched_columns:
            return scores

        available = self.df["has_osm_data"]

        if not available.any():
            return scores

        normalized_features = []

        for column in sorted(matched_columns):

            if column not in self.df.columns:
                continue

            values = pd.to_numeric(
                self.df.loc[available, column],
                errors="coerce"
            )

            max_value = values.max()

            # Ignore features with no usable variation
            if pd.isna(max_value) or max_value <= 0:
                continue

            normalized = (
                values / max_value
            ).clip(0, 1)

            normalized_features.append(normalized)

        if not normalized_features:
            return scores

        feature_matrix = pd.concat(
            normalized_features,
            axis=1
        )

        scores.loc[available] = (
            feature_matrix.mean(axis=1, skipna=False)
        )

        return scores

    
    
    def recommend(
        self,
        interests,
        budget,
        days,
        top_n=5,
        use_hybrid=True
    ):

        # Validate inputs
        if not isinstance(interests, str):
            raise ValueError("Interests must be text")

        if not interests.strip():
            raise ValueError("Enter at least one interest")

        if not math.isfinite(budget) or budget <= 0:
            raise ValueError(
                "Budget must be positive and finite"
            )

        if type(days) is not int or days <= 0:
            raise ValueError(
                "Days must be a positive integer"
            )

        if type(top_n) is not int or top_n <= 0:
            raise ValueError(
                "top_n must be a positive integer"
            )

        columns = [
            "destination",
            "category",
            "interests",
            "estimated_trip_cost",
            "similarity_score",
            "duration_score",
            "osm_score",
            "baseline_score",
            "final_score",
            "has_osm_data",
            "ranking_method"
        ]

        user_vector = self.vectorizer.transform(
            [interests.lower()]
        )

        if user_vector.nnz == 0:
            return pd.DataFrame(columns=columns)

        scores = cosine_similarity(
            user_vector,
            self.tfidf_matrix
        ).flatten()

        results = self.df.copy()

        results["similarity_score"] = scores

        results["estimated_trip_cost"] = (
            results["daily_budget"] * days
        )

        # Budget and relevance filtering
        results = results[
            (results["estimated_trip_cost"] <= budget)
            & (results["similarity_score"] > 0)
        ].copy()

        # Return early if no eligible destinations exist
        if results.empty:
            return pd.DataFrame(columns=columns)

        # Duration compatibility
        results["duration_score"] = (
            np.minimum(results["ideal_days"], days)
            / np.maximum(results["ideal_days"], days)
        )

        # Baseline recommendation score
        results["baseline_score"] = (
            0.85 * results["similarity_score"]
            + 0.15 * results["duration_score"]
        )

        results["final_score"] = (
            results["baseline_score"]
        )

        results["ranking_method"] = "baseline"

        # Calculate OSM compatibility
        osm_scores = self.calculate_osm_scores(interests)

        results["osm_score"] = osm_scores.reindex(
            results.index
        )

        if use_hybrid:

            valid_osm = (
                results["has_osm_data"]
                & results["osm_score"].notna()
            )

            results.loc[valid_osm, "final_score"] = (
                0.70 * results.loc[
                    valid_osm, "similarity_score"
                ]
                + 0.15 * results.loc[
                    valid_osm, "duration_score"
                ]
                + 0.15 * results.loc[
                    valid_osm, "osm_score"
                ]
            )

            results.loc[
                valid_osm, "ranking_method"
            ] = "hybrid"

        results = results.sort_values(
            ["final_score", "destination"],
            ascending=[False, True]
        )

        return results[columns].head(
            top_n
        ).reset_index(drop=True)


    def save_model(self, model_dir=MODEL_DIR):

        model_dir = Path(model_dir)

        model_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        artifacts = {
            "vectorizer": self.vectorizer,
            "tfidf_matrix": self.tfidf_matrix,
            "similarity_matrix": self.similarity_matrix,
            "destination_data": self.df
        }

        model_path = (
            model_dir / "destination_recommender.joblib"
        )

        joblib.dump(artifacts, model_path)

        return model_path

    @classmethod
    def load_model(cls, model_path):

        artifacts = joblib.load(model_path)

        instance = cls.__new__(cls)

        instance.vectorizer = artifacts["vectorizer"]

        instance.tfidf_matrix = artifacts["tfidf_matrix"]

        instance.similarity_matrix = (
            artifacts["similarity_matrix"]
        )

        instance.df = artifacts["destination_data"]

        return instance


if __name__ == "__main__":

    recommender = DestinationRecommender()

    print("=" * 60)
    print("TRIPSENSE AI - DESTINATION RECOMMENDER")
    print("=" * 60)

    print("\nTotal destinations:", len(recommender.df))

    print(
        "Destinations with OSM data:",
        recommender.df["has_osm_data"].sum()
    )

    print(
        "TF-IDF matrix shape:",
        recommender.tfidf_matrix.shape
    )

    print("\nDestinations similar to Goa:")

    print(
        recommender.recommend_similar("Goa").to_string(
            index=False
        )
    )

    print("\nPersonalized recommendations:")

    recommendations = recommender.recommend(
        interests="beach nightlife seafood",
        budget=10000,
        days=3
    )

    print(recommendations.to_string(index=False))

    model_path = recommender.save_model()

    print("\nModel saved successfully:")
    print(model_path)
