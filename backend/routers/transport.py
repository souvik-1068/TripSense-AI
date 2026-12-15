
from fastapi import APIRouter, HTTPException

from backend.dependencies import (
    PlannerDependency,
    PlannerLockDependency
)

from backend.schemas.discovery import (
    TransportDiscoveryRequest,
    TransportDiscoveryResponse,
    TransportCostRequest,
    TransportCostResponse
)


router = APIRouter(
    prefix="/transport",
    tags=["Transportation"]
)


@router.post(
    "/recommend",
    response_model=TransportDiscoveryResponse
)
def recommend_transport(
    request: TransportDiscoveryRequest,
    planner: PlannerDependency,
    lock: PlannerLockDependency
):

    try:
        with lock:
            return planner.discover_transport(
                **request.model_dump()
            )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc


@router.post(
    "/compare",
    response_model=TransportCostResponse
)
def compare_transport(
    request: TransportCostRequest,
    planner: PlannerDependency
):

    try:
        return planner.compare_transport_costs(
            **request.model_dump()
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
