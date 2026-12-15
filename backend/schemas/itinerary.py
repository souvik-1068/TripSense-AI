
from typing import Annotated
from typing import Any, Literal

from pydantic import BaseModel
from pydantic import Field, model_validator

from backend.schemas.common import (
    LocationRequest,
    Interests,
    TripDays,
    ItineraryTransportMode,
    RadiusKM,
    Weight,
    RankingMethod
)


ClockTime = Annotated[
    str,
    Field(pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
]


class ItineraryRequest(LocationRequest):
    interests: Interests = ""
    days: TripDays = 3

    daily_hours: Annotated[
        float, Field(ge=1, le=16)
    ] = 8

    transport_mode: ItineraryTransportMode = "taxi"

    max_attractions_per_day: Annotated[
        int, Field(ge=1, le=8, strict=True)
    ] = 4

    start_time: ClockTime = "09:00"
    preferred_break_time: ClockTime = "12:30"

    break_minutes: Annotated[
        int, Field(ge=0, le=960, strict=True)
    ] = 60

    radius_km: RadiusKM = 10
    text_weight: Weight = 0.8
    ranking_method: RankingMethod = "hybrid"
    require_text_match: bool = True

    candidate_limit: Annotated[
        int, Field(ge=1, le=200, strict=True)
    ] | None = None

    @model_validator(mode="after")
    def validate_schedule_constraints(self):

        daily_minutes = self.daily_hours * 60

        if abs(daily_minutes - round(daily_minutes)) > 1e-8:
            raise ValueError(
                "Daily hours must represent whole minutes."
            )

        hours, minutes = map(
            int, self.start_time.split(":")
        )

        start_minutes = hours * 60 + minutes

        if start_minutes + daily_minutes > 1440:
            raise ValueError(
                "Daily schedule cannot extend past midnight."
            )

        if self.break_minutes > daily_minutes:
            raise ValueError(
                "Break duration exceeds daily available time."
            )

        if (
            self.ranking_method == "content"
            and not self.interests.strip()
        ):
            raise ValueError(
                "Content ranking requires interests."
            )

        return self

    
class ItinerarySummary(BaseModel):
    requested_days: int
    scheduled_days: int
    empty_days: int
    candidate_count: int
    scheduled_count: int
    unscheduled_count: int

    total_visit_minutes: int
    total_travel_minutes: int
    total_break_minutes: int
    total_minutes: int
    total_available_minutes: int
    total_remaining_minutes: int

    total_geographic_distance_km: float
    utilization_percentage: float


class DailySchedule(BaseModel):
    day: int
    status: str
    start_time: str
    end_time: str
    latest_return_time: str

    attraction_count: int
    visit_minutes: int
    travel_minutes: int
    break_minutes: int
    total_minutes: int
    remaining_minutes: int

    geographic_distance_km: float

    preferred_break_time: str
    actual_break_time: str | None
    break_time_deviation_minutes: int | None

    schedule_status: str
    timeline: list[dict[str, Any]]


class ItineraryResponse(BaseModel):
    status: Literal[
        "success",
        "partial",
        "unsupported_destination",
        "no_matching_attractions",
        "insufficient_time"
    ]

    message: str
    destination: str

    request: dict[str, Any]
    coverage: dict[str, Any]

    summary: ItinerarySummary

    daily_schedules: list[DailySchedule]
    unscheduled_attractions: list[dict[str, Any]]

    methodology: dict[str, Any]
    limitations: list[str]

