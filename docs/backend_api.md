
# TripSense AI — Backend API

## 1. Overview

The TripSense AI backend exposes destination recommendation,
budget estimation, place discovery, transportation recommendation,
and itinerary optimization services through a REST API.

The backend is implemented using FastAPI and Pydantic.

## 2. Technology Stack

- Python
- FastAPI
- Pydantic v2
- Uvicorn
- Pandas and NumPy
- Scikit-learn
- Pytest
- OpenStreetMap
- OSRM

## 3. Architecture

The backend separates HTTP routing, request validation,
business logic, and data processing.

- backend/main.py: Application initialization and routing
- backend/config.py: Environment-based configuration
- backend/errors.py: Centralized exception handling
- backend/dependencies.py: Shared service dependencies
- backend/routers/: REST API endpoints
- backend/schemas/: Request and response validation
- services/: Travel planning and optimization services
- ml/: Recommendation engines
- data/: Raw and processed datasets

A shared TripPlanner instance is initialized during
application startup.

A synchronization lock protects lazy service initialization
and routing cache access.

## 4. Installation

From the project root, install dependencies:

    python -m pip install -r requirements.txt

Start the backend:

    python -m uvicorn backend.main:application --reload

The development server runs at:

    http://127.0.0.1:8000

## 5. API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- OpenAPI: http://127.0.0.1:8000/openapi.json

An exported OpenAPI specification is available in
docs/openapi.json.

## 6. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | / | Application information |
| GET | /health | Application liveness |
| GET | /destinations | Destination catalog |
| POST | /recommendations | Destination recommendations |
| POST | /budget/estimate | Detailed budget estimation |
| POST | /places/recommend | Food and nightlife discovery |
| POST | /transport/recommend | Transportation discovery |
| POST | /transport/compare | Transportation cost comparison |
| POST | /itinerary/generate | Multi-day itinerary generation |
| POST | /trips/plan | Budget-aware trip planning |

## 7. Trip Planning Workflow

1. Submit interests, budget, duration, and traveler count.
2. Retrieve budget-aware destination recommendations.
3. Select a destination and provide location coordinates.
4. Request detailed budget estimation where supported.
5. Discover restaurants, nightlife, and transportation.
6. Compare transportation costs.
7. Generate a personalized multi-day itinerary.

## 8. Request Validation

Pydantic schemas validate request fields, supported
categories, numerical ranges, coordinates, and selected
cross-field constraints.

Unexpected request fields are rejected.

## 9. Error Handling

The API provides structured JSON error responses.

- HTTP 200: Successful request
- HTTP 404: Unknown endpoint
- HTTP 405: Unsupported HTTP method
- HTTP 422: Request or service validation failure
- HTTP 500: Unexpected internal server failure

Internal server errors are logged without exposing
stack traces to API consumers.

Empty recommendations and unsupported dataset coverage
may be returned as valid HTTP 200 responses.

## 10. CORS Configuration

The default permitted frontend origins are:

- http://localhost:5173
- http://127.0.0.1:5173

Additional deployment origins can be configured using
the TRIPSENSE_ALLOWED_ORIGINS environment variable.

Multiple origins must be comma-separated.

The backend entry point is backend.main:application,
which includes outer CORS middleware.

## 11. Dataset Coverage

The destination catalog contains 20 Indian destinations.

Detailed budget estimation and mapped place discovery
focus on five pilot destinations:

- Puri
- Goa
- Jaipur
- Manali
- Darjeeling

OpenStreetMap coverage may be incomplete.

Travel prices are illustrative estimates rather than
verified market prices.

## 12. Testing

Run the complete regression suite:

    python -m pytest tests/ -q

The test suite includes:

- Recommendation engine tests
- Budget estimation tests
- Data preprocessing tests
- Transportation and routing tests
- Itinerary optimization tests
- Pydantic schema validation tests
- API endpoint tests
- CORS and error-handling tests
- End-to-end travel planning tests
- OpenAPI contract tests

Automated routing tests use mocked external responses.

## 13. Limitations

- Travel prices are illustrative.
- Basic budget estimates have limited personalization.
- OpenStreetMap records may be incomplete or outdated.
- Restaurant ratings and live availability are not verified.
- Rental availability and prices are not verified.
- OSRM availability depends on an external service.
- Itinerary travel times and visit durations are heuristic.
- Itinerary optimization does not guarantee global optimality.
- Attraction entry fees are not fully integrated into budgets.
- Authentication and rate limiting are not implemented.
- Production load testing has not been completed.

## 14. Future Improvements

- React frontend integration
- Verified travel pricing datasets
- Improved geographic coverage
- Road-network-aware itinerary optimization
- Persistent user preferences
- Authentication and rate limiting
- Production deployment and monitoring
