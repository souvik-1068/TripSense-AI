
# TripSense AI — Technical Architecture

## Overview

TripSense AI is an end-to-end intelligent travel planning
application combining content-based recommendation,
geographic data processing, budget estimation and
heuristic itinerary optimization.

## Architecture Diagrams

| Diagram | Description |
|---|---|
| [System Architecture](architecture/system-architecture.md) | Complete application structure |
| [ML Pipeline](architecture/ml-pipeline.md) | Recommendation and ranking methodology |
| [Data Pipeline](architecture/data-pipeline.md) | Data collection and preprocessing |
| [Itinerary Workflow](architecture/itinerary-workflow.md) | Scheduling and route optimization |
| [Deployment Architecture](architecture/deployment-architecture.md) | Production hosting and communication |

## Technology Stack

| Layer | Technology |
|---|---|
| Programming | Python, JavaScript |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Recommendation | TF-IDF, Cosine Similarity |
| Geographic Distance | Haversine Formula |
| Optimization | Greedy Allocation, Nearest Neighbor, 2-opt |
| Backend | FastAPI, Pydantic, Uvicorn |
| Frontend | React, Vite, Tailwind CSS |
| Visualization | Recharts, Leaflet |
| Geographic Data | OpenStreetMap, Overpass API |
| Routing | OSRM |
| Testing | Pytest, Vitest, React Testing Library |
| Deployment | Render, Vercel |
| Version Control | Git, GitHub |

## Data Architecture

The application uses local CSV datasets rather than a
hosted database.

The destination catalog contains 20 destinations.
Detailed OSM-derived discovery data covers five pilot
destinations.

## Application Services

- Destination recommendation.
- Trip budget estimation.
- Personalized trip planning.
- Food and nightlife discovery.
- Transportation discovery and cost comparison.
- Optional driving-route enrichment.
- Daily itinerary generation.

## Reliability

- Structured API validation and error responses.
- Request timeout and cancellation handling.
- Backend health status and manual retry.
- Geographic-distance fallback when routing is unavailable.
- Automated backend and frontend regression tests.

## Technical Limitations

- No user authentication or persistent user accounts.
- No application-level API rate limiting.
- Illustrative travel cost assumptions.
- Incomplete geographic data coverage.
- Heuristic rather than globally optimal itineraries.
- Potential cold starts on free backend hosting.
- No verified live rental or restaurant availability.

## Related Documentation

- [Backend API](backend_api.md)
- [Frontend Documentation](frontend.md)
- [OpenAPI Specification](openapi.json)

## Live Application

https://trip-sense-ai.vercel.app/
