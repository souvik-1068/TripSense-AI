
from pydantic import BaseModel, Field

from backend.schemas.common import (
    APIRequest,
    Interests,
    PositiveBudget,
    TripDays,
    TopN
)


class RecommendationRequest(APIRequest):
    interests: Interests = Field(min_length=1)
    budget: PositiveBudget
    days: TripDays
    top_n: TopN = 5
    use_hybrid: bool = True


class DestinationRecommendation(BaseModel):
    destination: str
    category: str
    interests: str
    estimated_trip_cost: float
    similarity_score: float
    duration_score: float
    osm_score: float | None = None
    baseline_score: float
    final_score: float
    has_osm_data: bool
    ranking_method: str


class RecommendationResponse(BaseModel):
    recommendations: list[DestinationRecommendation]
    result_count: int


class DestinationInfo(BaseModel):
    destination: str
    state: str
    category: str
    interests: str
    daily_budget: float
    ideal_days: int
    best_season: str
    has_osm_data: bool


class DestinationListResponse(BaseModel):
    destinations: list[DestinationInfo]
    result_count: int
    currency: str = "INR"
    price_status: str = "illustrative"
