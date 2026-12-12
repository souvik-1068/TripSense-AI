
import math
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]

COSTS_PATH = BASE_DIR / "data/raw/travel_costs.csv"


class BudgetEstimator:

    STYLE_MULTIPLIERS = {
        "budget": 1.0,
        "standard": 1.7,
        "premium": 3.0
    }

    TRANSPORT_MODES = {
        "scooty",
        "public",
        "taxi"
    }

    PRICE_COLUMNS = [
        "hotel_per_night",
        "food_per_day",
        "scooty_per_day",
        "fuel_per_day",
        "public_transport_per_day",
        "taxi_per_day",
        "activity_per_day",
        "nightlife_per_outing"
    ]

    def __init__(self, costs_path=COSTS_PATH):

        self.costs = pd.read_csv(costs_path)

        required_columns = {
            "destination",
            "price_status",
            *self.PRICE_COLUMNS
        }

        missing_columns = (
            required_columns - set(self.costs.columns)
        )

        if missing_columns:
            raise ValueError(
                f"Missing columns: {missing_columns}"
            )

        if self.costs.empty:
            raise ValueError("Cost dataset is empty.")

        if self.costs["destination"].isna().any():
            raise ValueError("Missing destination names.")

        self.costs["destination"] = (
            self.costs["destination"]
            .str.strip()
        )

        self.costs["destination_key"] = (
            self.costs["destination"].str.lower()
        )

        if self.costs["destination_key"].eq("").any():
            raise ValueError("Empty destination name.")

        if not self.costs["destination_key"].is_unique:
            raise ValueError("Duplicate destinations found.")

        for column in self.PRICE_COLUMNS:

            self.costs[column] = pd.to_numeric(
                self.costs[column],
                errors="coerce"
            )

            if not self.costs[column].map(
                math.isfinite
            ).all():
                raise ValueError(
                    f"Invalid prices in {column}"
                )

            if (self.costs[column] < 0).any():
                raise ValueError(
                    f"Negative prices in {column}"
                )

    def available_destinations(self):

        return sorted(
            self.costs["destination"].tolist()
        )

    def estimate(
        self,
        destination,
        days,
        travelers=1,
        travel_style="budget",
        transport_mode="public",
        nightlife_outings=0,
        intercity_cost=0,
        buffer_percent=10,
        total_budget=None
    ):

        # Validate destination

        if not isinstance(destination, str):
            raise ValueError(
                "Destination must be a string."
            )

        destination = destination.strip().lower()

        # Validate numerical inputs

        if type(days) is not int or days < 1:
            raise ValueError(
                "Days must be a positive integer."
            )

        if type(travelers) is not int or travelers < 1:
            raise ValueError(
                "Travelers must be a positive integer."
            )

        if (
            type(nightlife_outings) is not int
            or nightlife_outings < 0
            or nightlife_outings > days
        ):
            raise ValueError(
                "Nightlife outings must be between 0 and days."
            )

        if (
            not math.isfinite(intercity_cost)
            or intercity_cost < 0
        ):
            raise ValueError(
                "Intercity cost must be non-negative."
            )

        if (
            not math.isfinite(buffer_percent)
            or not 0 <= buffer_percent <= 100
        ):
            raise ValueError(
                "Buffer percentage must be between 0 and 100."
            )

        if total_budget is not None:
            if (
                not math.isfinite(total_budget)
                or total_budget < 0
            ):
                raise ValueError(
                    "Total budget must be non-negative."
                )

        # Validate travel preferences

        if travel_style not in self.STYLE_MULTIPLIERS:
            raise ValueError(
                "Travel style must be budget, standard or premium."
            )

        if transport_mode not in self.TRANSPORT_MODES:
            raise ValueError(
                "Transport must be scooty, public or taxi."
            )

        # Find destination cost profile

        matches = self.costs[
            self.costs["destination_key"] == destination
        ]

        if matches.empty:
            raise ValueError(
                f"Cost data unavailable for {destination}."
            )

        rates = matches.iloc[0]

        multiplier = self.STYLE_MULTIPLIERS[travel_style]

        # Accommodation

        nights = days - 1

        rooms = math.ceil(travelers / 2) if nights else 0

        accommodation_cost = (
            rooms
            * nights
            * rates["hotel_per_night"]
            * multiplier
        )

        # Food

        food_cost = (
            travelers
            * days
            * rates["food_per_day"]
            * multiplier
        )

        # Local transportation

        vehicles = 0

        if transport_mode == "scooty":

            vehicles = math.ceil(travelers / 2)

            transport_cost = (
                vehicles
                * days
                * (
                    rates["scooty_per_day"]
                    + rates["fuel_per_day"]
                )
            )

        elif transport_mode == "taxi":

            vehicles = math.ceil(travelers / 4)

            transport_cost = (
                vehicles
                * days
                * rates["taxi_per_day"]
            )

        else:

            transport_cost = (
                travelers
                * days
                * rates["public_transport_per_day"]
            )

        # Activities

        activity_cost = (
            travelers
            * days
            * rates["activity_per_day"]
        )

        # Nightlife

        nightlife_cost = (
            travelers
            * nightlife_outings
            * rates["nightlife_per_outing"]
        )

        # Expense breakdown

        breakdown = {
            "accommodation": round(float(accommodation_cost), 2),
            "food": round(float(food_cost), 2),
            "local_transport": round(float(transport_cost), 2),
            "activities": round(float(activity_cost), 2),
            "nightlife": round(float(nightlife_cost), 2),
            "intercity_transport": round(float(intercity_cost), 2)
        }

        subtotal = round(sum(breakdown.values()), 2)

        buffer_cost = round(
            subtotal * buffer_percent / 100,
            2
        )

        total_cost = round(subtotal + buffer_cost, 2)

        cost_per_person = round(
            total_cost / travelers,
            2
        )

        # Budget compliance

        within_budget = None
        remaining_budget = None

        if total_budget is not None:

            within_budget = bool(
                total_cost <= total_budget
            )

            remaining_budget = round(
                total_budget - total_cost,
                2
            )

        # Return structured result

        return {
            "destination": str(rates["destination"]),
            "days": days,
            "nights": nights,
            "travelers": travelers,
            "rooms": rooms,
            "vehicles": vehicles,
            "travel_style": travel_style,
            "transport_mode": transport_mode,
            "nightlife_outings": nightlife_outings,
            "breakdown": breakdown,
            "subtotal": subtotal,
            "buffer_percent": buffer_percent,
            "buffer_cost": buffer_cost,
            "total_cost": total_cost,
            "cost_per_person": cost_per_person,
            "total_budget": total_budget,
            "within_budget": within_budget,
            "remaining_budget": remaining_budget,
            "currency": "INR",
            "price_status": str(rates["price_status"])
        }


if __name__ == "__main__":

    import json

    estimator = BudgetEstimator()

    print("=" * 60)
    print("TRIPSENSE AI - BUDGET ESTIMATION ENGINE")
    print("=" * 60)

    print("\nAvailable destinations:")
    print(estimator.available_destinations())

    result = estimator.estimate(
        destination="Goa",
        days=4,
        travelers=2,
        travel_style="budget",
        transport_mode="scooty",
        nightlife_outings=1,
        intercity_cost=0,
        buffer_percent=10,
        total_budget=15000
    )

    print("\nEstimated trip budget:")

    print(json.dumps(result, indent=4))
