# TripSense AI

An intelligent, personalized travel planning system using machine learning, recommendation algorithms and itinerary optimization.

## Project Objective

To recommend suitable travel destinations, estimate travel expenses and generate personalized itineraries based on user preferences, budget, duration and interests.

## Planned Features

- Personalized destination recommendations
- Travel budget estimation
- Day-wise itinerary generation
- Restaurant and nightlife recommendations
- Bike and scooty rental recommendations
- Public and local transportation planning
- Route optimization
- Interactive maps
- User feedback system

## Technology Stack

- Python
- Pandas and NumPy
- Scikit-learn
- FastAPI
- React.js
- SQLite / PostgreSQL
- OpenStreetMap

## Project Status

Under development — Phase 1: Project setup and data collection.

## Dataset

The initial dataset contains 20 manually constructed Indian destination records for prototyping. Costs are illustrative estimates and have not yet been independently verified.

## Destination Recommendation Engine

TripSense AI implements a content-based destination recommendation engine using TF-IDF vectorization, cosine similarity, estimated budget filtering and trip-duration compatibility.

An experimental hybrid ranking approach incorporates real-world OpenStreetMap features.

### Implemented Features

- Personalized destination recommendations
- Similar-destination discovery
- Budget-constrained recommendations
- Trip-duration compatibility scoring
- OSM-based hybrid ranking
- Missing-data fallback mechanism
- Model serialization using Joblib
- Recommendation quality evaluation
- Automated software testing

### Dataset Statistics

| Metric | Value |
|---|---:|
| Destination catalog | 20 |
| Real-world place records | 5,103 |
| OSM-enriched destinations | 5 |
| TF-IDF vocabulary | 26 |
| Automated test cases | 23 |

### Run Recommendation Engine

```bash
python -m ml.recommender
```

### Run Model Evaluation

```bash
python -m scripts.evaluate_recommender
```

### Run Automated Tests

```bash
python -m pytest tests/ -v
```

### Detailed Documentation

See [Recommendation Engine Documentation](docs/recommendation_engine.md).

### Disclaimer

Travel costs are currently illustrative. OpenStreetMap features depend on available mapping coverage and should not be interpreted as verified venue availability or quality.


## Phase 4: Intelligent Travel Budget Estimation

TripSense AI includes a configurable rule-based
budget estimation engine integrated with the
destination recommendation system.

### Features

- Destination-specific expense estimation
- Group travel cost calculation
- Accommodation and vehicle sharing
- Budget, standard and premium travel styles
- Scooty, public transport and taxi options
- Activity and nightlife expense estimation
- Intercity transportation cost input
- Configurable contingency buffer
- Per-person and total group expense estimates
- Personalized budget compliance
- Integrated destination recommendations
- Basic fallback estimates for unsupported
  detailed cost profiles

### Budget Coverage

- 20 destinations supported by the recommendation engine
- 5 destinations with detailed cost profiles
- 15 destinations with basic fallback estimates

### Run the Budget Estimator

    python -m services.budget_estimator

### Run the Integrated TripPlanner

    python -m services.trip_planner

### Automated Testing

    python -m pytest tests/ -v

Test distribution:

| Component | Tests |
|---|---:|
| Recommendation Engine | 23 |
| Budget Estimator | 28 |
| TripPlanner Integration | 13 |
| Total | 64 |

### Documentation

- [Budget Estimation Engine](docs/budget_estimation.md)
- [Dataset Documentation](data/README.md)

### Data Disclaimer

Current travel cost estimates use illustrative
development data and are not live or verified
market prices.


## Phase 5 — Restaurant, Café and Nightlife Recommendations

TripSense AI includes a content-based and geographic place recommendation engine built using real OpenStreetMap establishment records.

### Features

- Personalized restaurant recommendations.
- Cuisine preference matching using TF-IDF and cosine similarity.
- Nearby café and nightlife discovery.
- Haversine geographic distance calculations.
- Destination, category and search radius filtering.
- Content-based, distance-based and hybrid ranking.
- Optional strict cuisine word matching.
- Explainable recommendation scores.
- Model persistence using Joblib.
- Integration with the existing TripPlanner service.
- JSON-compatible recommendation responses.

### Example Usage

```python
from services.trip_planner import TripPlanner

planner = TripPlanner()

result = planner.discover_places(
    destination="Goa",
    latitude=15.5439,
    longitude=73.7553,
    food_preferences="seafood",
    radius_km=5,
    top_n=5,
    include_nightlife=True
)

print(result)
```

### Ranking Evaluation

Six ranking configurations are compared using Precision@5, Recall@5, NDCG@5, geographic distance and search radius compliance.

The evaluation uses manually constructed queries and cuisine-derived proxy relevance labels.

### Run the Place Recommendation Engine

```bash
python scripts/prepare_food_places.py
python -m ml.place_recommender
python scripts/evaluate_place_recommender.py
```

### Automated Testing

```bash
python -m pytest tests/ -v
```

The project contains 126 automated test cases, including 62 tests introduced during Phase 5.

### Documentation

- [Place Recommendation Engine](docs/place_recommendation_engine.md)
- [Dataset Documentation](data/README.md)
- [Budget Estimation Engine](docs/budget_estimation.md)
- [Destination Recommendation Engine](docs/recommendation_engine.md)

### Disclaimer

Recommendations depend on recorded OpenStreetMap information. Establishment ratings, menu prices, current opening status and live availability are not verified. Geographic distances represent great-circle distances rather than road distances.


## Phase 6 — Transport Recommendation and Routing

### Implemented Features

- Geographic transportation facility discovery.
- Motorcycle, scooter, bicycle and car rental discovery.
- Bus, railway and taxi facility discovery.
- Haversine distance calculations.
- Distance-based and optional hybrid ranking.
- Optional OSRM road routing.
- Geographic fallback for routing failures.
- TTL and LRU route caching.
- Illustrative transport cost comparison.
- Central TripPlanner integration.
- Automated unit and integration testing.

### Implementation

| Component | File |
|---|---|
| Data preprocessing | `scripts/prepare_transport_data.py` |
| Transport recommendation | `services/transport_recommender.py` |
| Road routing | `services/routing_service.py` |
| Service integration | `services/trip_planner.py` |
| Evaluation | `scripts/evaluate_transport_recommender.py` |
| Exploratory analysis | `notebooks/06_transport_analysis.ipynb` |
| Documentation | `docs/transport_recommendation_engine.md` |

### Usage Example

```python
from services.trip_planner import TripPlanner

planner = TripPlanner()

transport = planner.discover_transport(
    destination="Goa",
    latitude=15.5439,
    longitude=73.7553,
    category="scooty",
    radius_km=10,
    top_n=5
)

costs = planner.compare_transport_costs(
    destination="Goa",
    days=4,
    travelers=2,
    total_budget=15000
)
```

### Reproduce the Results

```bash
python scripts/prepare_transport_data.py
python -m scripts.evaluate_transport_recommender
python -m pytest tests/ -q
```

### Limitations

Transportation recommendations use recorded OpenStreetMap facilities. Rental availability, live prices, schedules and provider quality are not verified.

OSRM routing uses a driving profile. Cost comparisons use illustrative price profiles.

Detailed methodology and evaluation results are available in [Transport Recommendation and Routing Documentation](docs/transport_recommendation_engine.md).


## Personalized Itinerary Optimization

TripSense AI generates personalized multi-day sightseeing itineraries using content-based attraction ranking and combinatorial route optimization.

### Features

- OpenStreetMap attraction discovery
- TF-IDF and cosine similarity ranking
- Geographic proximity filtering
- Haversine distance matrices
- Nearest neighbor and 2-opt route optimization
- Exact TSP reference evaluation
- Time-constrained multi-day attraction allocation
- Transportation-aware travel-time estimation
- Chronological scheduling and meal breaks
- JSON-compatible itinerary responses
- TripPlanner service integration

### Example Usage

```python
from services.trip_planner import TripPlanner

planner = TripPlanner()

itinerary = planner.generate_itinerary(
    destination="Jaipur",
    latitude=26.9124,
    longitude=75.7873,
    interests="history heritage architecture",
    days=3,
    daily_hours=8,
    transport_mode="taxi"
)

print(itinerary["summary"])
```

### Evaluation

```bash
python -m scripts.evaluate_itinerary_optimizer
```

### Testing

```bash
python -m pytest tests/ -q
```

Detailed documentation: [Itinerary Optimization Engine](docs/itinerary_optimization_engine.md)

Travel times and visit durations are heuristic estimates. Opening hours, entry fees and real-world transportation availability are not verified.


## Backend API

TripSense AI provides a REST API built with FastAPI
and Pydantic.

The backend integrates destination recommendation,
budget estimation, food and nightlife discovery,
transportation recommendation, and multi-day
itinerary optimization.

### Start the Backend

Install project dependencies:

    python -m pip install -r requirements.txt

Start the development server:

    python -m uvicorn backend.main:application --reload

### Interactive API Documentation

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

### Available Endpoints

| Method | Endpoint |
|--------|----------|
| GET | / |
| GET | /health |
| GET | /destinations |
| POST | /recommendations |
| POST | /budget/estimate |
| POST | /places/recommend |
| POST | /transport/recommend |
| POST | /transport/compare |
| POST | /itinerary/generate |
| POST | /trips/plan |

### Backend Features

- Shared service initialization
- Pydantic request and response validation
- Structured JSON responses
- Centralized error handling
- Configurable CORS
- Application lifecycle logging
- OpenAPI documentation
- Automated API and end-to-end tests

### Run Tests

    python -m pytest tests/ -q

### Technical Documentation

- [Backend API](docs/backend_api.md)
- [OpenAPI Specification](docs/openapi.json)



## React Frontend

TripSense AI provides a responsive travel planning interface built with React, Vite and Tailwind CSS.

### Frontend Features

- Personalized destination recommendations based on interests and budget.
- Searchable destination catalog.
- Detailed budget estimation and interactive expense charts.
- Restaurant, cafe and nightlife discovery.
- Transportation and rental recommendations.
- Multi-day itinerary generation with interactive maps and daily timelines.
- API health monitoring, loading states, error recovery and responsive navigation.

### Run the Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Ensure the FastAPI backend is running at `http://127.0.0.1:8000`.

### Frontend Quality Checks

```powershell
npm test
npm run lint
npm run build
```

For additional architecture, configuration and testing information, see [Frontend Documentation](docs/frontend.md).

## Author

Souvik