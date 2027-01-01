from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
)

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

from sqlalchemy.exc import (
    DBAPIError,
    InterfaceError,
    OperationalError,
    TimeoutError as DatabaseTimeoutError,
)

from backend.database.repository_v2 import (
    TripRepositoryV2,
)

from services.database_discovery import (
    DatabaseDiscoveryService,
)


# ==================================================
# ROUTER CONFIGURATION
# ==================================================

router = APIRouter(
    prefix="/v2",
    tags=["TripSense V2 Database"],
)

DATABASE_SOURCE = "postgresql_postgis"


# ==================================================
# REUSABLE VALIDATION TYPES
# ==================================================

DestinationName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=120,
    ),
]

CategoryName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=64,
    ),
]

CategoryList = Annotated[
    list[CategoryName],
    Field(
        min_length=1,
        max_length=26,
    ),
]

Radius = Annotated[
    float,
    Field(
        gt=0,
        le=100000,
        allow_inf_nan=False,
    ),
]

ResultLimit = Annotated[
    int,
    Field(
        ge=1,
        le=100,
    ),
]

Latitude = Annotated[
    float,
    Field(
        ge=-90,
        le=90,
        allow_inf_nan=False,
    ),
]

Longitude = Annotated[
    float,
    Field(
        ge=-180,
        le=180,
        allow_inf_nan=False,
    ),
]

DestinationID = Annotated[
    int,
    Field(
        gt=0,
        le=2147483647,
    ),
]

DestinationPath = Annotated[
    str,
    Path(
        min_length=1,
        max_length=120,
        pattern=r"\S",
    ),
]


# ==================================================
# REQUEST SCHEMAS
# ==================================================

class DiscoveryRequestV2(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    destination: DestinationName

    categories: CategoryList | None = None

    radius_m: Radius | None = None

    limit: ResultLimit = 20

    named_only: bool = True


class NearbyRequestV2(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    latitude: Latitude

    longitude: Longitude

    radius_m: Radius = 5000

    destination_id: DestinationID | None = None

    categories: CategoryList | None = None

    limit: ResultLimit = 20

    named_only: bool = True


# ==================================================
# RESPONSE SCHEMAS
# ==================================================

class DatabaseHealthResponseV2(BaseModel):

    status: Literal["healthy"]

    source: Literal["postgresql_postgis"]


class DestinationResponseV2(BaseModel):

    destination_id: int

    destination: str

    state: str

    category: str

    interests: str | list[str]

    daily_budget: float

    ideal_days: int

    best_season: str

    has_osm_data: bool | None


class DestinationCatalogResponseV2(BaseModel):

    count: int

    destinations: list[DestinationResponseV2]


class DestinationFeaturesResponseV2(BaseModel):

    destination_id: int

    destination: str

    features: dict[str, Any]


class CoordinatesResponseV2(BaseModel):

    latitude: float

    longitude: float


class PlaceResponseV2(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
    )

    place_id: int

    osm_type: str

    osm_id: int

    name: str | None

    category: str

    latitude: float

    longitude: float

    cuisine: str | None

    opening_hours: str | None

    website: str | None

    source: str

    retrieved_at: datetime | None

    distance_m: float

    distance_km: float


class DiscoveryResponseV2(BaseModel):

    status: Literal[
        "success",
        "no_results",
        "unmapped_destination",
        "unknown_destination",
    ]

    source: Literal["postgresql_postgis"]

    destination: str

    destination_id: int | None

    has_osm_data: bool

    search_origin: CoordinatesResponseV2 | None

    radius_m: float | None

    result_count: int

    places: list[PlaceResponseV2]

    message: str


class NearbyResponseV2(BaseModel):

    source: Literal["postgresql_postgis"]

    search_origin: CoordinatesResponseV2

    radius_m: float

    result_count: int

    places: list[PlaceResponseV2]


# ==================================================
# DEPENDENCY INJECTION
# ==================================================

def get_repository():

    return TripRepositoryV2()


RepositoryDependency = Annotated[
    TripRepositoryV2,
    Depends(get_repository),
]


# ==================================================
# DATABASE ERROR HANDLING
# ==================================================

def database_call(operation, *args, **kwargs):

    try:

        return operation(
            *args,
            **kwargs,
        )

    except (
        OperationalError,
        InterfaceError,
        DatabaseTimeoutError,
    ):

        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable.",
        ) from None

    except DBAPIError as error:

        if error.connection_invalidated:

            raise HTTPException(
                status_code=503,
                detail="Database temporarily unavailable.",
            ) from None

        raise


# ==================================================
# DATABASE HEALTH ENDPOINT
# ==================================================

@router.get(
    "/database/health",
    response_model=DatabaseHealthResponseV2,
)
def database_health(
    repository: RepositoryDependency,
):

    ready = database_call(
        repository.is_ready
    )

    if not ready:

        raise HTTPException(
            status_code=503,
            detail="Database is not ready.",
        )

    return {
        "status": "healthy",
        "source": DATABASE_SOURCE,
    }


# ==================================================
# DESTINATION CATALOG
# ==================================================

@router.get(
    "/destinations",
    response_model=DestinationCatalogResponseV2,
)
def list_destinations(
    repository: RepositoryDependency,
):

    destinations = database_call(
        repository.list_destinations
    )

    return {
        "count": len(destinations),
        "destinations": destinations,
    }


# ==================================================
# DESTINATION DETAILS
# ==================================================

@router.get(
    "/destinations/{destination}",
    response_model=DestinationResponseV2,
)
def get_destination(
    destination: DestinationPath,
    repository: RepositoryDependency,
):

    result = database_call(
        repository.get_destination,
        destination,
    )

    if result is None:

        raise HTTPException(
            status_code=404,
            detail="Destination not found.",
        )

    return result


# ==================================================
# DESTINATION FEATURES
# ==================================================

@router.get(
    "/destinations/{destination}/features",
    response_model=DestinationFeaturesResponseV2,
)
def get_destination_features(
    destination: DestinationPath,
    repository: RepositoryDependency,
):

    record = database_call(
        repository.get_destination,
        destination,
    )

    if record is None:

        raise HTTPException(
            status_code=404,
            detail="Destination not found.",
        )

    features = database_call(
        repository.get_destination_features,
        record["destination_id"],
    )

    if features is None:

        raise HTTPException(
            status_code=404,
            detail="Destination features not found.",
        )

    return {
        "destination_id": record[
            "destination_id"
        ],
        "destination": record["destination"],
        "features": features,
    }


# ==================================================
# DESTINATION-BASED DISCOVERY
# ==================================================

@router.post(
    "/places/discover",
    response_model=DiscoveryResponseV2,
)
def discover_places(
    request: DiscoveryRequestV2,
    repository: RepositoryDependency,
):

    service = DatabaseDiscoveryService(
        repository=repository
    )

    return database_call(
        service.discover,
        request.destination,
        categories=request.categories,
        radius_m=request.radius_m,
        limit=request.limit,
        named_only=request.named_only,
    )


# ==================================================
# COORDINATE-BASED DISCOVERY
# ==================================================

@router.post(
    "/places/nearby",
    response_model=NearbyResponseV2,
)
def search_nearby_places(
    request: NearbyRequestV2,
    repository: RepositoryDependency,
):

    places = database_call(
        repository.search_nearby,
        request.latitude,
        request.longitude,
        request.radius_m,
        categories=request.categories,
        limit=request.limit,
        named_only=request.named_only,
        destination_id=request.destination_id,
    )

    return {

        "source": DATABASE_SOURCE,

        "search_origin": {
            "latitude": request.latitude,
            "longitude": request.longitude,
        },

        "radius_m": request.radius_m,

        "result_count": len(places),

        "places": places,
    }