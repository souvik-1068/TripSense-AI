from services.transport_recommender import (
    TransportRecommender
)

from services.routing_service import (
    RoutingService
)
import math
import json

from ml.recommender import DestinationRecommender
from services.budget_estimator import BudgetEstimator
from ml.place_recommender import PlaceRecommender
from services.itinerary_optimizer import ItineraryOptimizer

class TripPlanner:

    def compare_transport_costs(
        self,
        destination,
        days,
        travelers=1,
        travel_style="budget",
        nightlife_outings=0,
        intercity_cost=0,
        buffer_percent=10,
        total_budget=None
    ):

        comparisons = []

        for mode in [
            "scooty",
            "public",
            "taxi"
        ]:

            estimate = self.budget_estimator.estimate(
                destination=destination,
                days=days,
                travelers=travelers,
                travel_style=travel_style,
                transport_mode=mode,
                nightlife_outings=nightlife_outings,
                intercity_cost=intercity_cost,
                buffer_percent=buffer_percent,
                total_budget=total_budget
            )

            comparisons.append({

                "transport_mode": mode,

                "local_transport_cost": (
                    estimate["breakdown"][
                        "local_transport"
                    ]
                ),

                "total_trip_cost": (
                    estimate["total_cost"]
                ),

                "cost_per_person": (
                    estimate["cost_per_person"]
                ),

                "within_budget": (
                    estimate["within_budget"]
                ),

                "price_status": (
                    estimate["price_status"]
                )
            })

        comparisons.sort(
            key=lambda item: (
                item["total_trip_cost"],
                item["transport_mode"]
            )
        )

        return {
            "destination": destination,
            "days": days,
            "travelers": travelers,
            "currency": "INR",
            "lowest_estimated_cost_mode": (
                comparisons[0]["transport_mode"]
            ),
            "comparisons": comparisons,
            "message": (
                "Costs use illustrative price "
                "profiles. Transport availability "
                "and current prices are not verified."
            )
        }

    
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
        radius_km=10,
        text_weight=0.8,
        ranking_method="hybrid",
        require_text_match=True,
        candidate_limit=None
    ):
        """
        Generate a personalized multi-day itinerary.

        The itinerary optimizer handles ranking,
        allocation, routing, scheduling and validation.
        """

        if self.itinerary_optimizer is None:
            self.itinerary_optimizer = ItineraryOptimizer()

        return self.itinerary_optimizer.generate_itinerary(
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

    def __init__(
        self,
        recommender=None,
        budget_estimator=None,
        place_recommender=None,
        transport_recommender=None,
        routing_service=None,
        itinerary_optimizer=None
    ):

        self.recommender = (
            recommender
            if recommender is not None
            else DestinationRecommender()
        )

        self.budget_estimator = (
            budget_estimator
            if budget_estimator is not None
            else BudgetEstimator()
        )

        self.place_recommender = place_recommender

        self.transport_recommender = (
            transport_recommender
        )

        self.routing_service = routing_service
        self.itinerary_optimizer = itinerary_optimizer

    def plan(
        self,
        interests,
        total_budget,
        days,
        travelers=1,
        travel_style="budget",
        transport_mode="public",
        nightlife_outings=0,
        intercity_cost=0,
        buffer_percent=10,
        top_n=5,
        affordable_only=True
    ):

        # Input validation

        if not isinstance(interests, str) or not interests.strip():
            raise ValueError("Interests cannot be empty.")

        if not math.isfinite(total_budget) or total_budget <= 0:
            raise ValueError("Budget must be positive.")

        if type(days) is not int or days < 1:
            raise ValueError("Days must be positive.")

        if type(travelers) is not int or travelers < 1:
            raise ValueError("Travelers must be positive.")

        if type(top_n) is not int or top_n < 1:
            raise ValueError("Top N must be positive.")

        if travel_style not in BudgetEstimator.STYLE_MULTIPLIERS:
            raise ValueError("Invalid travel style.")

        if transport_mode not in BudgetEstimator.TRANSPORT_MODES:
            raise ValueError("Invalid transport mode.")

        if (
            type(nightlife_outings) is not int
            or not 0 <= nightlife_outings <= days
        ):
            raise ValueError("Invalid nightlife outings.")

        if not math.isfinite(intercity_cost) or intercity_cost < 0:
            raise ValueError("Invalid intercity cost.")

        if (
            not math.isfinite(buffer_percent)
            or not 0 <= buffer_percent <= 100
        ):
            raise ValueError("Invalid buffer percentage.")

        if type(affordable_only) is not bool:
            raise ValueError("affordable_only must be boolean.")

        # Retrieve the complete relevant candidate pool.
        # Do not apply the user's actual budget yet.

        catalog = self.recommender.df

        catalog_size = len(catalog)

        candidate_budget = float(
            catalog["daily_budget"].max() * days
        )

        candidates = self.recommender.recommend(
            interests=interests,
            budget=candidate_budget,
            days=days,
            top_n=catalog_size
        )

        supported_destinations = set(
            self.budget_estimator.available_destinations()
        )

        recommendations = []

        for _, candidate in candidates.iterrows():

            destination = str(candidate["destination"])

            # Detailed budget estimation

            if destination in supported_destinations:

                estimate = self.budget_estimator.estimate(
                    destination=destination,
                    days=days,
                    travelers=travelers,
                    travel_style=travel_style,
                    transport_mode=transport_mode,
                    nightlife_outings=nightlife_outings,
                    intercity_cost=intercity_cost,
                    buffer_percent=buffer_percent,
                    total_budget=total_budget
                )

                estimated_cost = estimate["total_cost"]

                estimation_method = "detailed"

                budget_breakdown = estimate["breakdown"]

                price_status = estimate["price_status"]

                budget_note = (
                    "Detailed estimate using destination cost profiles."
                )

            # Basic fallback estimation

            else:

                base_cost = (
                    float(candidate["estimated_trip_cost"])
                    * travelers
                )

                subtotal = base_cost + intercity_cost

                estimated_cost = round(
                    subtotal * (1 + buffer_percent / 100),
                    2
                )

                estimation_method = "basic"

                budget_breakdown = None

                price_status = "illustrative"

                budget_note = (
                    "Basic catalog estimate. Travel style, "
                    "transport preferences, nightlife and group "
                    "sharing are not modeled."
                )

            remaining_budget = round(
                total_budget - estimated_cost,
                2
            )

            within_budget = estimated_cost <= total_budget

            # Apply final personalized budget filter

            if affordable_only and not within_budget:
                continue

            recommendations.append({
                "destination": destination,
                "category": str(candidate["category"]),
                "interests": str(candidate["interests"]),
                "recommendation_score": round(
                    float(candidate["final_score"]), 6
                ),
                "estimated_cost": estimated_cost,
                "cost_per_person": round(
                    estimated_cost / travelers, 2
                ),
                "within_budget": bool(within_budget),
                "remaining_budget": remaining_budget,
                "estimation_method": estimation_method,
                "budget_breakdown": budget_breakdown,
                "price_status": price_status,
                "budget_note": budget_note
            })

        # Preserve recommendation ranking.
        # Use estimated cost as a secondary sorting criterion.

        recommendations.sort(
            key=lambda item: (
                -item["recommendation_score"],
                item["estimated_cost"]
            )
        )

        return {
            "interests": interests,
            "days": days,
            "travelers": travelers,
            "total_budget": total_budget,
            "travel_style": travel_style,
            "transport_mode": transport_mode,
            "affordable_only": affordable_only,
            "currency": "INR",
            "recommendations": recommendations[:top_n]
        }


    def discover_places(
        self,
        destination,
        latitude,
        longitude,
        food_preferences="",
        radius_km=5,
        top_n=5,
        include_nightlife=True,
        strict_cuisine=False
    ):

        if not isinstance(destination, str):
            raise ValueError(
                "Destination must be a string."
            )

        if not destination.strip():
            raise ValueError(
                "Destination cannot be empty."
            )

        if type(include_nightlife) is not bool:
            raise ValueError(
                "include_nightlife must be boolean."
            )

        if not isinstance(food_preferences, str):
            raise ValueError(
                "Food preferences must be a string."
            )

        if type(strict_cuisine) is not bool:
            raise ValueError(
                "strict_cuisine must be boolean."
            )

        if strict_cuisine and not food_preferences.strip():
            raise ValueError(
                "Strict cuisine matching requires preferences."
            )

        if self.place_recommender is None:

            self.place_recommender = PlaceRecommender()

        engine = self.place_recommender

        if (
            not engine.is_valid_number(latitude)
            or not -90 <= latitude <= 90
        ):
            raise ValueError("Invalid latitude.")

        if (
            not engine.is_valid_number(longitude)
            or not -180 <= longitude <= 180
        ):
            raise ValueError("Invalid longitude.")

        if (
            not engine.is_valid_number(radius_km)
            or radius_km <= 0
        ):
            raise ValueError("Radius must be positive.")

        if type(top_n) is not int or top_n < 1:
            raise ValueError(
                "top_n must be a positive integer."
            )

        supported = {
            name.lower(): name
            for name in engine.available_destinations()
        }

        destination_key = destination.strip().lower()

        if destination_key not in supported:

            return {
                "destination": destination.strip(),
                "coverage_available": False,
                "restaurants": [],
                "cafes": [],
                "nightlife": [],
                "nightlife_requested": include_nightlife,
                "message": (
                    "Place data is unavailable for "
                    "this destination."
                )
            }

        destination = supported[destination_key]

        common_query = {
            "destination": destination,
            "latitude": latitude,
            "longitude": longitude,
            "radius_km": radius_km,
            "top_n": top_n
        }

        restaurants = engine.recommend(
            **common_query,
            category="restaurant",
            preferences=food_preferences,
            strict_cuisine=strict_cuisine
        )

        cafes = engine.recommend(
            **common_query,
            category="cafe",
            ranking_method="distance"
        )

        nightlife = engine.empty_results()

        if include_nightlife:

            nightlife = engine.recommend(
                **common_query,
                category="nightlife",
                ranking_method="distance"
            )

        def to_records(frame):

            return json.loads(
                frame.to_json(
                    orient="records",
                    force_ascii=False
                )
            )

        return {
            "destination": destination,
            "coverage_available": True,
            "radius_km": radius_km,
            "food_preferences": food_preferences,
            "strict_cuisine": strict_cuisine,
            "nightlife_requested": include_nightlife,
            "restaurants": to_records(restaurants),
            "cafes": to_records(cafes),
            "nightlife": to_records(nightlife),
            "distance_type": "great_circle",
            "message": (
                "Recommendations are based on recorded "
                "OpenStreetMap data. Current opening "
                "status, prices and availability are "
                "not verified."
            )
        }



    def discover_transport(
        self,
        destination,
        latitude,
        longitude,
        category="all",
        radius_km=5,
        top_n=5,
        ranking_method="distance",
        proximity_weight=0.9,
        include_routes=False,
        route_limit=3
    ):

        if not isinstance(include_routes, bool):

            raise ValueError(
                "include_routes must be a boolean."
            )

        if (
            isinstance(route_limit, bool)
            or not isinstance(route_limit, int)
            or not 1 <= route_limit <= 5
        ):

            raise ValueError(
                "route_limit must be an integer "
                "between 1 and 5."
            )

        if self.transport_recommender is None:

            self.transport_recommender = (
                TransportRecommender()
            )

        engine = self.transport_recommender

        results = engine.recommend(
            destination=destination,
            category=category,
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            top_n=top_n,
            ranking_method=ranking_method,
            proximity_weight=proximity_weight
        )

        supported = {
            name.strip().lower(): name
            for name in engine.available_destinations()
        }

        destination_key = (
            destination.strip().lower()
        )

        coverage_available = (
            destination_key in supported
        )

        records = json.loads(
            results.to_json(
                orient="records",
                force_ascii=False
            )
        )

        if include_routes and records:

            if self.routing_service is None:

                self.routing_service = (
                    RoutingService()
                )

        for index, record in enumerate(records):

            record["route"] = None

            if (
                include_routes
                and index < route_limit
            ):

                record["route"] = (
                    self.routing_service.get_route(
                        latitude,
                        longitude,
                        record["latitude"],
                        record["longitude"]
                    )
                )

        if not coverage_available:

            message = (
                "Transport dataset coverage "
                "is unavailable for this destination."
            )

        elif not records:

            message = (
                "No matching mapped transport "
                "facilities were found within "
                "the selected radius."
            )

        else:

            message = (
                "Results are based on recorded "
                "OpenStreetMap data. Provider "
                "availability, prices and operating "
                "status are not verified."
            )

        return {

            "destination": supported.get(
                destination_key,
                destination.strip()
            ),

            "coverage_available": (
                coverage_available
            ),

            "category": category,

            "radius_km": radius_km,

            "ranking_method": ranking_method,

            "distance_type": "great_circle",

            "routing_requested": include_routes,

            "route_limit": route_limit,

            "routes_enriched": sum(
                record["route"] is not None
                for record in records
            ),

            "result_count": len(records),

            "recommendations": records,

            "message": message
        }


if __name__ == "__main__":

    planner = TripPlanner()

    result = planner.plan(
        interests="beach nightlife seafood",
        total_budget=15000,
        days=4,
        travelers=2,
        travel_style="budget",
        transport_mode="scooty",
        nightlife_outings=1,
        top_n=5
    )

    print("=" * 60)
    print("TRIPSENSE AI - INTEGRATED TRIP PLANNER")
    print("=" * 60)

    print(json.dumps(result, indent=4))
