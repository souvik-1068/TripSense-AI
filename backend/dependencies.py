
from typing import Annotated

from fastapi import Depends, Request

from services.trip_planner import TripPlanner


def get_trip_planner(request: Request) -> TripPlanner:
    return request.app.state.trip_planner


PlannerDependency = Annotated[
    TripPlanner,
    Depends(get_trip_planner)
]


def get_planner_lock(request: Request):
    return request.app.state.planner_lock


PlannerLockDependency = Annotated[
    object,
    Depends(get_planner_lock)
]