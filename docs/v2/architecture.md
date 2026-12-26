
# TripSense AI v2.0 — System Architecture

## 1. Architecture Overview

TripSense AI v2.0 will use a modular monolith
architecture with a React frontend, FastAPI backend,
PostgreSQL database and offline ML pipeline.

The architecture prioritizes maintainability,
resource efficiency, reproducibility and zero-cost
development.

## 2. Presentation Layer

- React
- Tailwind CSS
- React Router
- Leaflet
- Recharts
- Vercel deployment

The frontend communicates with the backend through
validated REST API contracts.

## 3. Application Layer

- FastAPI
- Pydantic request and response validation
- Authentication and authorization
- Application service orchestration
- Centralized exception handling
- Structured logging

Existing v1.0 functionality will be preserved.

## 4. Service Layer

The application will contain the following services:

- Destination recommendation
- Place recommendation
- Budget estimation and prediction
- Transportation discovery
- Road routing
- Itinerary optimization
- Conversational AI orchestration
- Weather integration
- Personalization
- Saved trips and group planning

Services will remain modular within one backend.

## 5. Data Access Layer

- SQLAlchemy
- Psycopg
- Repository abstraction
- Alembic database migrations
- Bounded connection pooling

Database access will be separated from business logic.

## 6. Database Layer

Proposed infrastructure:

- Supabase PostgreSQL
- PostGIS
- pgvector
- Supabase Auth

Core entities:

- Destinations
- Places
- Destination embeddings
- Travel costs
- User profiles
- User preferences
- Saved trips
- Recommendation feedback
- Trip members

The final schema will be implemented in Phase 13.

Original CSV datasets will be retained as versioned
data snapshots.

## 7. Recommendation Architecture

The recommendation pipeline will include:

1. User preference extraction.
2. Candidate eligibility filtering.
3. Lexical retrieval using TF-IDF or BM25.
4. Semantic retrieval using embeddings.
5. Contextual suitability scoring.
6. Score normalization and fusion.
7. Optional personalization.
8. Ranked top-K recommendations.

Production model selection will depend on held-out
evaluation and resource benchmarking.

## 8. Offline ML Pipeline

- Data collection
- Data validation
- Data preprocessing
- Feature engineering
- Embedding generation
- Model experimentation
- Held-out evaluation
- Model artifact versioning

Experimental ML development will initially use
Python 3.12 and CPU-based execution.

Large training dependencies will remain separate
from the production backend.

## 9. Budget Prediction

The existing deterministic estimator will remain
available as a baseline and fallback.

Supervised regression will only be introduced if
sufficient reliable observed travel cost data exists.

Illustrative prices will not be represented as
verified real-world training labels.

## 10. Itinerary Optimization

Google OR-Tools will be evaluated for:

- Attraction selection
- Route optimization
- Daily time constraints
- Reliable opening-hours constraints
- Visit duration constraints
- Attraction priorities
- Break scheduling

The existing heuristic optimizer will remain
available as a fallback and evaluation baseline.

Solver execution limits will protect API reliability.

## 11. Conversational AI

The AI assistant will use structured tool calling.

Workflow:

1. Interpret the user request.
2. Extract structured parameters.
3. Validate parameters.
4. Execute approved application services.
5. Generate a grounded response.

The LLM will not have unrestricted database access
or arbitrary code execution capabilities.

Provider failures and quota exhaustion will trigger
the structured trip planner fallback.

## 12. Authentication and Authorization

Supabase Auth will provide user authentication.

The backend will validate access tokens and enforce
resource ownership and group membership permissions.

Database row-level security will be used where
applicable.

Secrets will remain outside source control.

## 13. External Integrations

Candidate integrations:

- OpenStreetMap and Overpass for geographic data.
- OSRM for road-network routing.
- Open-Meteo for weather forecasts.
- A free-tier LLM provider for conversational AI.

All integrations require timeout handling, quota
awareness, source attribution and graceful failure.

## 14. Deployment

Proposed deployment:

- Frontend: Vercel.
- Backend: Render.
- Database and authentication: Supabase.
- ML development: Local CPU environment.
- Experiment tracking: Local MLflow.
- CI: GitHub Actions.

Production memory, dependency compatibility and
free-tier quotas must be verified before release.

## 15. Architecture Constraints

- Development expenditure must remain INR 0.
- Existing production main must remain stable.
- Production inference must remain lightweight.
- Existing regression coverage must be preserved.
- External service failures must be handled safely.
- User data must be protected.
- Data and model licensing must be respected.

## 16. Architecture Status

Logical architecture selected.

Detailed implementation decisions will be validated
during the relevant development phases.

Production deployment feasibility remains subject
to measured resource usage and provider limits.
