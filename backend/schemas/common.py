
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class APIRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        allow_inf_nan=False
    )


DestinationName = Annotated[
    str, Field(min_length=1, max_length=100)
]

Latitude = Annotated[
    float, Field(ge=-90, le=90)
]

Longitude = Annotated[
    float, Field(ge=-180, le=180)
]

TripDays = Annotated[
    int, Field(ge=1, le=14, strict=True)
]

Travelers = Annotated[
    int, Field(ge=1, le=20, strict=True)
]

TopN = Annotated[
    int, Field(ge=1, le=50, strict=True)
]

Interests = Annotated[
    str, Field(max_length=500)
]

PositiveBudget = Annotated[
    float, Field(gt=0)
]

NonNegativeAmount = Annotated[
    float, Field(ge=0)
]

RadiusKM = Annotated[
    float, Field(gt=0, le=50)
]

Weight = Annotated[
    float, Field(ge=0, le=1)
]

TravelStyle = Literal[
    "budget", "standard", "premium"
]

BudgetTransportMode = Literal[
    "scooty", "public", "taxi"
]

ItineraryTransportMode = Literal[
    "walking", "scooty", "public", "taxi"
]

RankingMethod = Literal[
    "content", "distance", "hybrid"
]


class LocationRequest(APIRequest):
    destination: DestinationName
    latitude: Latitude
    longitude: Longitude


class ValidationErrorDetail(BaseModel):
    field: str
    message: str
    type: str


class ErrorResponse(BaseModel):
    error: str
    detail: str | list[ValidationErrorDetail]

