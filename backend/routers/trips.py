
from fastapi import APIRouter, HTTPException

from backend.dependencies import PlannerDependency

from backend.schemas.budget import (
    TripPlanRequest,
    TripPlanResponse
)


router = APIRouter(
    prefix="/trips",
    tags=["Trip Planning"]
)


@router.post(
    "/plan",
    response_model=TripPlanResponse
)
def plan_trip(
    request: TripPlanRequest,
    planner: PlannerDependency
):

    try:
        return planner.plan(
            **request.model_dump()
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
