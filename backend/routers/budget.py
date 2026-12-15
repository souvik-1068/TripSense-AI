
from fastapi import APIRouter, HTTPException

from backend.dependencies import PlannerDependency

from backend.schemas.budget import (
    BudgetRequest,
    BudgetResponse
)


router = APIRouter(
    prefix="/budget",
    tags=["Budget"]
)


@router.post(
    "/estimate",
    response_model=BudgetResponse
)
def estimate_budget(
    request: BudgetRequest,
    planner: PlannerDependency
):

    try:
        return planner.budget_estimator.estimate(
            **request.model_dump()
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc
