
import os


APP_NAME = "TripSense AI API"

APP_VERSION = "1.0.0"

APP_DESCRIPTION = (
    "Personalized travel recommendations, budget estimation, "
    "place discovery, transportation and itinerary optimization."
)

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "TRIPSENSE_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
