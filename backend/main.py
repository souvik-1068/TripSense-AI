import os
import logging

from contextlib import asynccontextmanager
from threading import Lock
from backend.schemas.common import ErrorResponse
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.trip_planner import TripPlanner

from backend.config import (
    APP_NAME,
    APP_VERSION,
    APP_DESCRIPTION,
    ALLOWED_ORIGINS
)

from backend.errors import register_exception_handlers

from backend.routers import (
    destinations,
    budget,
    places,
    transport,
    itinerary,
    trips
)


logger = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info("Initializing TripSense AI services")

    app.state.trip_planner = TripPlanner()
    app.state.planner_lock = Lock()

    logger.info("TripSense AI services initialized")

    try:
        yield

    finally:
        del app.state.trip_planner
        del app.state.planner_lock

        logger.info("TripSense AI services stopped")



app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    lifespan=lifespan,
    responses={
        422: {
            "model": ErrorResponse,
            "description": "Request or service validation error"
        },
        500: {
            "model": ErrorResponse,
            "description": "Unexpected internal server error"
        }
    }
)



register_exception_handlers(app)


@app.get("/")
def root():
    return {
        "message": "Welcome to TripSense AI API",
        "version": app.version,
        "documentation": "/docs"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": APP_NAME
    }

application = CORSMiddleware(
    app=app,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)

app.include_router(destinations.router)
app.include_router(budget.router)
app.include_router(places.router)
app.include_router(transport.router)
app.include_router(itinerary.router)
app.include_router(trips.router)

if os.getenv(
    "TRIPSENSE_ENABLE_DB_API",
    "0",
).strip() == "1":

    from backend.api_v2 import router as router_v2

    application.app.include_router(router_v2)