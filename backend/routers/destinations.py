
import json
from fastapi import APIRouter, HTTPException

from backend.dependencies import PlannerDependency

from backend.schemas.destination import (
    DestinationListResponse,
    RecommendationRequest,
    RecommendationResponse
)


router = APIRouter(tags=["Destinations"])


@router.get(
    "/destinations",
    response_model=DestinationListResponse
)
def list_destinations(planner: PlannerDependency):

    columns = [
        "destination",
        "state",
        "category",
        "interests",
        "daily_budget",
        "ideal_days",
        "best_season",
        "has_osm_data"
    ]

    destinations = planner.recommender.df[columns]

    records = json.loads(
        destinations.to_json(orient="records")
    )

    return {
        "destinations": records,
        "result_count": len(records)
    }


@router.post(
    "/recommendations",
    response_model=RecommendationResponse
)
def recommend_destinations(
    request: RecommendationRequest,
    planner: PlannerDependency
):

    try:
        recommendations = planner.recommender.recommend(
            **request.model_dump()
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc

    records = json.loads(
        recommendations.to_json(orient="records")
    )

    return {
        "recommendations": records,
        "result_count": len(records)
    }
