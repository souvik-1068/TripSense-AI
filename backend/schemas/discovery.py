
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from backend.schemas.common import (
    APIRequest,
    LocationRequest,
    DestinationName,
    Interests,
    RadiusKM,
    TopN,
    Weight,
    TripDays,
    Travelers,
    TravelStyle,
    NonNegativeAmount,
    PositiveBudget
)



TransportCategory = Literal[
    "all",
    "scooty",
    "motorcycle",
    "motorcycle_rental",
    "bicycle",
    "bicycle_rental",
    "car_rental",
    "rental",
    "bus",
    "bus_stop",
    "bus_station",
    "train",
    "station",
    "taxi",
    "public_transport",
    "transport"
]


class PlaceDiscoveryRequest(LocationRequest):
    food_preferences: Interests = ""
    radius_km: RadiusKM = 5
    top_n: TopN = 5
    include_nightlife: bool = True
    strict_cuisine: bool = False


class TransportDiscoveryRequest(LocationRequest):
    category: TransportCategory = "all"
    radius_km: RadiusKM = 5
    top_n: TopN = 5

    ranking_method: Literal[
        "distance", "hybrid"
    ] = "distance"

    proximity_weight: Weight = 0.9
    include_routes: bool = False

    route_limit: Annotated[
        int, Field(ge=1, le=5, strict=True)
    ] = 3


class TransportCostRequest(APIRequest):
    destination: DestinationName
    days: TripDays
    travelers: Travelers = 1
    travel_style: TravelStyle = "budget"

    nightlife_outings: Annotated[
        int, Field(ge=0, le=14, strict=True)
    ] = 0

    intercity_cost: NonNegativeAmount = 0

    buffer_percent: Annotated[
        float, Field(ge=0, le=100)
    ] = 10

    total_budget: PositiveBudget | None = None


    @model_validator(mode="after")
    def validate_nightlife_outings(self):

        if self.nightlife_outings > self.days:
            raise ValueError(
                "Nightlife outings cannot exceed trip days."
            )

        return self



from typing import Any


class PlaceDiscoveryResponse(BaseModel):
    destination: str
    coverage_available: bool
    radius_km: float | None = None
    food_preferences: str | None = None
    strict_cuisine: bool | None = None
    nightlife_requested: bool

    restaurants: list[dict[str, Any]]
    cafes: list[dict[str, Any]]
    nightlife: list[dict[str, Any]]

    distance_type: str | None = None
    message: str


class TransportDiscoveryResponse(BaseModel):
    destination: str
    coverage_available: bool
    category: str
    radius_km: float
    ranking_method: str
    distance_type: str
    routing_requested: bool
    route_limit: int
    routes_enriched: int
    result_count: int
    recommendations: list[dict[str, Any]]
    message: str


class TransportCostComparison(BaseModel):
    transport_mode: str
    local_transport_cost: float
    total_trip_cost: float
    cost_per_person: float
    within_budget: bool | None
    price_status: str


class TransportCostResponse(BaseModel):
    destination: str
    days: int
    travelers: int
    currency: Literal["INR"]
    lowest_estimated_cost_mode: str
    comparisons: list[TransportCostComparison]
    message: str

