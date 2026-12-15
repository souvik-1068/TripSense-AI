
from typing import Annotated, Literal
from typing import Any
from pydantic import BaseModel, Field, model_validator

from backend.schemas.common import (
    APIRequest,
    DestinationName,
    Interests,
    TripDays,
    Travelers,
    TopN,
    PositiveBudget,
    NonNegativeAmount,
    TravelStyle,
    BudgetTransportMode
)


class TravelCostOptions(APIRequest):
    days: TripDays
    travelers: Travelers = 1
    travel_style: TravelStyle = "budget"
    transport_mode: BudgetTransportMode = "public"

    nightlife_outings: Annotated[
        int, Field(ge=0, le=14, strict=True)
    ] = 0

    intercity_cost: NonNegativeAmount = 0

    buffer_percent: Annotated[
        float, Field(ge=0, le=100)
    ] = 10

    @model_validator(mode="after")
    def validate_nightlife_outings(self):
        if self.nightlife_outings > self.days:
            raise ValueError(
                "Nightlife outings cannot exceed trip days."
            )

        return self


class BudgetRequest(TravelCostOptions):
    destination: DestinationName
    total_budget: PositiveBudget | None = None


class TripPlanRequest(TravelCostOptions):
    interests: Interests = Field(min_length=1)
    total_budget: PositiveBudget
    top_n: TopN = 5
    affordable_only: bool = True


class BudgetBreakdown(BaseModel):
    accommodation: float
    food: float
    local_transport: float
    activities: float
    nightlife: float
    intercity_transport: float


class BudgetResponse(BaseModel):
    destination: str
    days: int
    nights: int
    travelers: int
    rooms: int
    vehicles: int
    travel_style: TravelStyle
    transport_mode: BudgetTransportMode
    nightlife_outings: int
    breakdown: BudgetBreakdown
    subtotal: float
    buffer_percent: float
    buffer_cost: float
    total_cost: float
    cost_per_person: float
    total_budget: float | None
    within_budget: bool | None
    remaining_budget: float | None
    currency: Literal["INR"]
    price_status: str


class PlannedDestination(BaseModel):
    destination: str
    category: str
    interests: str

    recommendation_score: float

    estimated_cost: float
    cost_per_person: float

    within_budget: bool
    remaining_budget: float

    estimation_method: Literal["detailed", "basic"]

    budget_breakdown: dict[str, Any] | None

    price_status: str
    budget_note: str


class TripPlanResponse(BaseModel):
    interests: str
    days: int
    travelers: int
    total_budget: float

    travel_style: TravelStyle
    transport_mode: BudgetTransportMode

    affordable_only: bool
    currency: Literal["INR"]

    recommendations: list[PlannedDestination]
