
from fastapi import APIRouter, HTTPException

from backend.dependencies import (
    PlannerDependency,
    PlannerLockDependency
)

from backend.schemas.itinerary import (
    ItineraryRequest,
    ItineraryResponse
)


router = APIRouter(
    prefix="/itinerary",
    tags=["Itinerary"]
)


@router.post(
    "/generate",
    response_model=ItineraryResponse
)
def generate_itinerary(
    request: ItineraryRequest,
    planner: PlannerDependency,
    lock: PlannerLockDependency
):

    try:
        with lock:
            return planner.generate_itinerary(
                **request.model_dump()
            )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
