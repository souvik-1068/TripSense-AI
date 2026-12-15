
from fastapi import APIRouter, HTTPException

from backend.dependencies import (
    PlannerDependency,
    PlannerLockDependency
)

from backend.schemas.discovery import (
    PlaceDiscoveryRequest,
    PlaceDiscoveryResponse
)


router = APIRouter(
    prefix="/places",
    tags=["Places"]
)


@router.post(
    "/recommend",
    response_model=PlaceDiscoveryResponse
)
def recommend_places(
    request: PlaceDiscoveryRequest,
    planner: PlannerDependency,
    lock: PlannerLockDependency
):

    try:
        with lock:
            return planner.discover_places(
                **request.model_dump()
            )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
