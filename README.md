
<div align="center">

# TripSense AI

### Intelligent Travel Planning & Recommendation System

An end-to-end travel planning application combining machine learning,
geographic data processing, budget estimation, and heuristic
itinerary optimization.

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)

![Tests](https://img.shields.io/badge/Automated_Tests-741-brightgreen)
![Destinations](https://img.shields.io/badge/Destinations-20-blue)
![OSM Records](https://img.shields.io/badge/Raw_OSM_Records-5103-orange)
![Deployment](https://img.shields.io/badge/Deployment-Live-success)

[Live Demo](https://trip-sense-ai.vercel.app/) ·
[API Documentation](https://tripsense-ai-api.onrender.com/docs) ·
[Architecture](docs/architecture.md) ·
[Report an Issue](https://github.com/souvik-1068/TripSense-AI/issues)

</div>

---

## Overview

Planning a trip often requires switching between multiple platforms
for destination research, expense estimation, restaurant discovery,
transportation, and itinerary preparation.

TripSense AI brings these tasks together in a single application.

The system uses content-based recommendation techniques, geographic
proximity calculations, structured cost estimation, and heuristic
route optimization to generate personalized travel plans based on
user interests, budget, trip duration, and transportation preferences.

Unlike applications that rely entirely on external generative AI
services, TripSense AI implements its recommendation and
optimization logic directly using Python and Scikit-learn.

The application does not require paid AI APIs.

> The backend is hosted on a free Render instance. The first
> request after inactivity may take longer while the service starts.

## Live Application

| Service | URL |
|---|---|
| Frontend | [Launch TripSense AI](https://trip-sense-ai.vercel.app/) |
| Backend | [FastAPI Service](https://tripsense-ai-api.onrender.com/) |
| Interactive API Documentation | [Swagger UI](https://tripsense-ai-api.onrender.com/docs) |
| API Health | [Health Endpoint](https://tripsense-ai-api.onrender.com/health) |

## Application Preview

![TripSense AI Dashboard](docs/screenshots/dashboard.png)

## Project Highlights

| Metric | Value |
|---|---:|
| Destination catalog | 20 |
| Raw OpenStreetMap records collected | 5,103 |
| Destinations with detailed geographic data | 5 |
| REST API endpoints | 10 |
| Main application pages | 7 |
| Backend automated tests | 674 |
| Frontend automated tests | 67 |
| Combined automated test count | 741 |
| Maximum supported trip duration | 14 days |
| Paid AI API dependencies | 0 |

## Table of Contents

- [Key Features](#key-features)
- [Application Screenshots](#application-screenshots)
- [System Architecture](#system-architecture)
- [Machine Learning Methodology](#machine-learning-methodology)
- [Budget Estimation](#budget-estimation)
- [Itinerary Optimization](#itinerary-optimization)
- [Dataset and Data Processing](#dataset-and-data-processing)
- [Technology Stack](#technology-stack)
- [API Reference](#api-reference)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Testing and Quality Assurance](#testing-and-quality-assurance)
- [Performance](#performance)
- [Deployment](#deployment)
- [Documentation](#documentation)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)
- [Data Attribution](#data-attribution)
- [Author](#author)

## Key Features

### 1. Personalized Destination Recommendation

- Content-based recommendations using TF-IDF and cosine similarity.
- Interest-based destination matching.
- Budget and trip-duration constraints.
- Hybrid ranking using available OpenStreetMap destination features.
- Baseline ranking when detailed geographic features are unavailable.

### 2. Intelligent Trip Planning

- Personalized destination suggestions based on user preferences.
- Integration of recommendation and budget estimation services.
- Support for solo and group travel.
- Affordable destination filtering.
- Detailed or basic cost estimates depending on dataset coverage.

### 3. Travel Budget Estimation

- Accommodation, food, transportation, and activity expenses.
- Budget, standard, and premium travel styles.
- Group accommodation and vehicle-sharing calculations.
- Nightlife and intercity transportation expenses.
- Configurable contingency buffer.
- Per-person cost and remaining-budget calculations.
- Interactive expense breakdown charts.

### 4. Food and Nightlife Discovery

- Restaurant, cafe, and nightlife recommendations.
- Cuisine and preference-based filtering.
- Geographic proximity ranking.
- Configurable search radius.
- Available website and opening-hours metadata.
- Map links for discovered locations.

### 5. Transportation and Rental Discovery

- Motorcycle and scooty rental discovery.
- Bicycle and car rental discovery.
- Bus stops, bus stations, railway stations, and taxi locations.
- Geographic distance-based recommendations.
- Optional OSRM driving-route enrichment.
- Comparison of estimated scooty, public transportation, and taxi costs.

### 6. Automated Itinerary Optimization

- Interest-based attraction selection.
- Multi-day itinerary generation.
- Daily time and attraction-count constraints.
- Greedy attraction allocation.
- Nearest-neighbor route construction.
- 2-opt route improvement.
- Configurable breaks and return-to-accommodation scheduling.
- Interactive itinerary maps and timelines.

### 7. Responsive Web Application

- Seven dedicated application pages.
- Responsive desktop and mobile layouts.
- Interactive charts and maps.
- Structured loading, empty, and error states.
- API connection status and manual retry.
- Request timeout and cancellation handling.

## Application Screenshots

### Personalized Trip Planner

![Trip Planner](docs/screenshots/trip-planner.png)

### Destination Explorer

![Destination Explorer](docs/screenshots/destinations.png)

### Budget Estimator

![Budget Estimator](docs/screenshots/budget-estimator.png)

### Food and Nightlife Explorer

![Food and Nightlife](docs/screenshots/food-nightlife.png)

### Transportation Explorer

![Transportation Explorer](docs/screenshots/transportation.png)

### Itinerary Planner

![Itinerary Planner](docs/screenshots/itinerary.png)

## System Architecture

TripSense AI follows a modular client-server architecture.
The frontend communicates with a FastAPI backend through REST
endpoints, while specialized Python services implement the
recommendation, budgeting, discovery, and optimization logic.

```mermaid
flowchart TD
    U["User / Browser"]

    subgraph FRONTEND["Frontend — Vercel"]
        FE["React + Vite"]
        UI["Tailwind CSS"]
        CH["Recharts"]
        MAP["Leaflet"]
        API["Fetch API Client"]

        FE --- UI
        FE --- CH
        FE --- MAP
        FE --> API
    end

    subgraph BACKEND["Backend — Render"]
        FA["FastAPI REST API"]
        TP["TripPlanner Service"]

        FA --> TP

        TP --> DR["Destination Recommender"]
        TP --> BE["Budget Estimator"]
        TP --> PR["Place Recommender"]
        TP --> TR["Transport Recommender"]
        TP --> IT["Itinerary Optimizer"]
        TP --> RS["Routing Service"]
    end

    DB[("Local CSV Datasets")]
    OSRM["Public OSRM Service"]
    OSM["OpenStreetMap Tiles"]

    U --> FE
    API <-->|HTTPS / JSON| FA

    DR --> DB
    BE --> DB
    PR --> DB
    TR --> DB
    IT --> DB

    RS <-->|Optional Driving Routes| OSRM
    MAP --> OSM
```

The architecture separates user interface logic, API validation,
business logic, recommendation algorithms, and data access.

Detailed diagrams:

- [Complete System Architecture](docs/architecture/system-architecture.md)
- [Machine Learning Pipeline](docs/architecture/ml-pipeline.md)
- [Data Processing Pipeline](docs/architecture/data-pipeline.md)
- [Itinerary Optimization Workflow](docs/architecture/itinerary-workflow.md)
- [Deployment Architecture](docs/architecture/deployment-architecture.md)

## Machine Learning Methodology

### Content-Based Recommendation

The destination recommendation engine represents destinations
using descriptive categories and interest-related features.

TF-IDF converts these textual features into numerical vectors.
User interests are transformed using the same fitted vectorizer,
allowing cosine similarity to measure their relevance to each
destination.

### Recommendation Pipeline

```mermaid
flowchart LR
    A["Destination Features"] --> B["TF-IDF"]
    C["User Interests"] --> D["Query Vector"]
    B --> E["Cosine Similarity"]
    D --> E
    E --> F["Weighted Ranking"]
    G["Duration Score"] --> F
    H["Available OSM Features"] --> F
    F --> I["Feasibility Constraints"]
    I --> J["Ranked Recommendations"]
```

### TF-IDF Vectorization

Term Frequency–Inverse Document Frequency assigns weights
to terms according to their importance within the destination
catalog.

A simplified representation is:

$$
TFIDF(t,d)=TF(t,d)\times IDF(t)
$$

Where:

- `t` represents a term.
- `d` represents a destination document.
- `TF` represents term frequency.
- `IDF` represents inverse document frequency.

### Cosine Similarity

Cosine similarity measures the similarity between a user
preference vector and a destination feature vector.

$$
\operatorname{cosine}(A,B)=
\frac{A\cdot B}{\|A\|\|B\|}
$$

### Baseline Ranking

The baseline recommendation score combines textual relevance
and trip-duration suitability.

$$
S_{baseline}=0.85S_{text}+0.15S_{duration}
$$

### Hybrid Ranking

When suitable geographic features are available, the hybrid
ranking method incorporates an additional OSM-based signal.

$$
S_{hybrid}=0.70S_{text}+0.15S_{duration}+0.15S_{OSM}
$$

| Ranking Component | Baseline Weight | Hybrid Weight |
|---|---:|---:|
| Text similarity | 85% | 70% |
| Duration suitability | 15% | 15% |
| OSM-derived features | 0% | 15% |

Destinations without suitable OSM-derived features fall back
to baseline ranking.

### Place Recommendation

Food and nightlife recommendations combine textual relevance
with geographic proximity when both signals are available.

The default hybrid weighting is:

$$
S_{place}=0.70S_{text}+0.30S_{proximity}
$$

The effective ranking method adapts when textual preferences
or geographic coordinates are unavailable.

### Geographic Distance

The Haversine formula calculates approximate great-circle
distance between geographic coordinates.

$$
a=\sin^2\left(\frac{\Delta\phi}{2}\right)
+\cos(\phi_1)\cos(\phi_2)
\sin^2\left(\frac{\Delta\lambda}{2}\right)
$$

$$
d=2R\arcsin(\sqrt{a})
$$

Where:

- `R` is the approximate radius of Earth.
- `φ` represents latitude.
- `λ` represents longitude.

Geographic distance is distinguished from road-network distance
throughout the application.

### Recommendation Evaluation

The destination recommendation engine was evaluated using
manually prepared relevance judgments and automated tests.

Baseline and hybrid ranking approaches were compared during
development.

The evaluation labels are not independent real-user feedback.
Recommendation scores represent ranking signals rather than
calibrated probabilities.

The system does not claim supervised prediction accuracy or
collaborative filtering capabilities.

## Budget Estimation

The budget estimation service calculates trip expenses using
structured, destination-specific cost assumptions.

The main expense categories are:

| Category | Estimation Factors |
|---|---|
| Accommodation | Nights, rooms, travel style |
| Food | Travelers, days, travel style |
| Local transportation | Transportation mode, days, vehicle sharing |
| Activities | Travelers, days |
| Nightlife | Travelers, number of outings |
| Intercity transportation | User-provided cost |
| Contingency buffer | Configurable percentage |

The estimated trip cost is calculated as:

$$
C_{subtotal} =
C_{hotel}+C_{food}+C_{transport}+C_{activities}
+C_{nightlife}+C_{intercity}
$$

$$
C_{total}=C_{subtotal}\left(1+\frac{b}{100}\right)
$$

Where `b` is the contingency buffer percentage.

### Travel Styles

| Style | Accommodation and Food Multiplier |
|---|---:|
| Budget | 1.0 |
| Standard | 1.7 |
| Premium | 3.0 |

### Example Budget Calculation

Example: Goa, four days, two travelers, budget travel style,
scooty transportation, one nightlife outing, no additional
intercity expense, and a 10% contingency buffer.

| Expense | Estimated Cost |
|---|---:|
| Accommodation | ₹3,600 |
| Food | ₹4,000 |
| Local transportation | ₹2,200 |
| Activities | ₹2,400 |
| Nightlife | ₹1,400 |
| Intercity transportation | ₹0 |
| Subtotal | ₹13,600 |
| Contingency buffer | ₹1,360 |
| Total estimated trip cost | ₹14,960 |
| Estimated cost per person | ₹7,480 |

All costs are illustrative estimates rather than live
market prices or confirmed booking quotes.

## Itinerary Optimization

The itinerary optimization service generates daily schedules
from available attraction data and user-defined constraints.

### Optimization Strategy

1. Filter attractions by destination and search radius.
2. Rank candidates using textual relevance and proximity.
3. Allocate attractions to days using a ranked greedy strategy.
4. Construct candidate routes using nearest-neighbor ordering.
5. Improve route ordering using 2-opt.
6. Check estimated travel and visit durations against daily constraints.
7. Schedule breaks and return travel.
8. Generate daily timelines and geographic map data.
9. Report unscheduled attractions and methodology limitations.

### Optimization Workflow

```mermaid
flowchart TD
    A["User Preferences"]
    B["Attraction Filtering"]
    C["Candidate Ranking"]
    D["Greedy Daily Allocation"]
    E["Nearest Neighbor"]
    F["2-opt Improvement"]
    G{"Daily Constraints Satisfied?"}
    H["Accept Candidate"]
    I["Skip Candidate for Current Day"]
    J["Daily Timeline and Map"]

    A --> B --> C --> D
    D --> E --> F --> G
    G -->|Yes| H
    G -->|No| I
    H --> J
    I --> D
```

### Supported Constraints

- Trip duration.
- Daily available hours.
- Maximum attractions per day.
- Estimated attraction visit duration.
- Estimated transportation duration.
- Preferred break time and duration.
- Return to the accommodation location.
- No duplicate scheduled attractions.

The optimization objective is to improve estimated travel
efficiency while respecting daily scheduling constraints.

The approach is heuristic and does not guarantee a globally
optimal solution.

Itinerary travel times are estimated using geographic distance
and transportation-specific assumptions rather than verified
live traffic or transit schedules.

## Dataset and Data Processing

TripSense AI combines OpenStreetMap-derived geographic data
with manually prepared destination and travel cost datasets.

### Original OpenStreetMap Collection

| Destination | Raw Records |
|---|---:|
| Goa | 2,955 |
| Jaipur | 1,365 |
| Manali | 428 |
| Darjeeling | 260 |
| Puri | 95 |
| **Total** | **5,103** |

Detailed geographic discovery data is available for these
five pilot destinations.

The destination recommendation catalog contains 20 destinations.

### Data Processing Pipeline

```mermaid
flowchart TD
    A["OpenStreetMap"]
    B["Overpass API"]
    C["Raw Geographic Records"]
    D["Cleaning and Normalization"]
    E["Category Grouping"]
    F["Processed Geographic Dataset"]

    A --> B --> C --> D --> E --> F

    F --> G["Destination Features"]
    F --> H["Food and Nightlife"]
    F --> I["Transportation"]
    F --> J["Attractions"]

    G --> K["Application Services"]
    H --> K
    I --> K
    J --> K
```

### Data Files

| Dataset | Purpose |
|---|---|
| `destinations.csv` | Destination catalog and descriptive features |
| `travel_costs.csv` | Illustrative travel expense assumptions |
| `places_raw.csv` | Original collected geographic records |
| `places_cleaned.csv` | Cleaned and normalized geographic records |
| `destination_features.csv` | Aggregated destination-level features |
| `food_nightlife_places.csv` | Food and nightlife discovery |
| `transport_places.csv` | Transportation and rental discovery |
| `attraction_places.csv` | Itinerary attraction candidates |

### Data Quality Considerations

- OpenStreetMap coverage varies across destinations.
- Collection radii are not identical for all locations.
- Some records contain incomplete names or metadata.
- Opening hours and rental availability are not verified live.
- The 5,103 raw geographic records are not 5,103 independent
  machine learning training examples.
- Travel cost data is manually prepared and illustrative.

For additional information, see the
[Dataset Documentation](data/README.md).

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming Languages | Python, JavaScript |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Recommendation | TF-IDF, Cosine Similarity |
| Geographic Calculations | Haversine Formula |
| Optimization | Greedy Allocation, Nearest Neighbor, 2-opt |
| Backend | FastAPI, Pydantic, Uvicorn |
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Navigation | React Router |
| Charts | Recharts |
| Maps | Leaflet |
| Icons | Lucide React |
| Geographic Data | OpenStreetMap, Overpass API |
| External Routing | OSRM |
| Backend Testing | Pytest |
| Frontend Testing | Vitest, React Testing Library |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |
| Version Control | Git, GitHub |

## API Reference

The backend exposes 10 application endpoints.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API information |
| GET | `/health` | Backend health status |
| GET | `/destinations` | Destination catalog |
| POST | `/recommendations` | Destination recommendations |
| POST | `/budget/estimate` | Detailed budget estimation |
| POST | `/trips/plan` | Integrated personalized trip planning |
| POST | `/places/recommend` | Food and nightlife recommendations |
| POST | `/transport/recommend` | Transportation discovery |
| POST | `/transport/compare` | Transportation cost comparison |
| POST | `/itinerary/generate` | Multi-day itinerary generation |

### Example: Destination Recommendation

**Endpoint**

```http
POST /recommendations
```

**Request Body**

```json
{
  "interests": "beaches adventure nightlife",
  "budget": 20000,
  "days": 4,
  "top_n": 5,
  "use_hybrid": true
}
```

### Example: Trip Planning

**Endpoint**

```http
POST /trips/plan
```

**Request Body**

```json
{
  "interests": "beaches adventure nightlife",
  "total_budget": 20000,
  "days": 4,
  "travelers": 2,
  "travel_style": "budget",
  "transport_mode": "scooty",
  "nightlife_outings": 1,
  "intercity_cost": 0,
  "buffer_percent": 10,
  "top_n": 5,
  "affordable_only": true
}
```

### Example: Itinerary Generation

**Endpoint**

```http
POST /itinerary/generate
```

**Request Body**

```json
{
  "destination": "Jaipur",
  "latitude": 26.9124,
  "longitude": 75.7873,
  "interests": "history culture",
  "days": 3,
  "daily_hours": 8,
  "transport_mode": "taxi",
  "max_attractions_per_day": 4,
  "start_time": "09:00",
  "preferred_break_time": "12:30",
  "break_minutes": 60,
  "radius_km": 10,
  "ranking_method": "hybrid"
}
```

### Error Handling

The API uses structured validation and error responses.

Example validation error:

```json
{
  "error": "validation_error",
  "detail": [
    {
      "field": "body.days",
      "message": "Input should be greater than or equal to 1",
      "type": "greater_than_equal"
    }
  ]
}
```

Full API documentation:

- [Swagger UI](https://tripsense-ai-api.onrender.com/docs)
- [Backend API Documentation](docs/backend_api.md)
- [OpenAPI Specification](docs/openapi.json)

## Project Structure

The following tree shows the main project components.

```text
TripSense-AI/
│
├── backend/
│   ├── routers/
│   ├── config.py
│   ├── dependencies.py
│   ├── errors.py
│   └── main.py
│
├── data/
│   ├── raw/
│   │   ├── destinations.csv
│   │   ├── places_raw.csv
│   │   └── travel_costs.csv
│   ├── processed/
│   │   ├── places_cleaned.csv
│   │   ├── destination_features.csv
│   │   ├── food_nightlife_places.csv
│   │   ├── transport_places.csv
│   │   └── attraction_places.csv
│   ├── examples/
│   │   └── sample_itinerary.json
│   └── README.md
│
├── ml/
│   ├── recommender.py
│   └── place_recommender.py
│
├── services/
│   ├── budget_estimator.py
│   ├── trip_planner.py
│   ├── transport_recommender.py
│   ├── routing_service.py
│   └── itinerary_optimizer.py
│
├── scripts/
│   ├── collect_osm_data.py
│   └── preprocess_data.py
│
├── notebooks/
│   ├── 01_eda.ipynb
│   └── 02_real_data_eda.ipynb
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── tests/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.js
│   └── vercel.json
│
├── tests/
│
├── docs/
│   ├── architecture/
│   ├── screenshots/
│   ├── architecture.md
│   ├── backend_api.md
│   ├── frontend.md
│   └── openapi.json
│
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-prod.txt
├── render.yaml
└── README.md
```

## Getting Started

### Prerequisites

- Git
- Python 3.14.4, used in the deployed environment
- Node.js compatible with the frontend dependencies
- npm
- Internet access for optional routing and map tile requests

### 1. Clone the Repository

```bash
git clone https://github.com/souvik-1068/TripSense-AI.git
cd TripSense-AI
```

### 2. Create a Python Virtual Environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
source .venv/bin/activate
```

### 3. Install Backend Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the FastAPI Backend

Run from the project root:

```bash
python -m uvicorn backend.main:application --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

The application entry point includes the configured CORS
middleware.

### 5. Install Frontend Dependencies

Open a second terminal:

```bash
cd frontend
npm ci
```

### 6. Configure the Frontend Environment

Create a file named `.env` inside the `frontend` directory.

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Alternatively, copy the provided `.env.example` file and
adjust the value if necessary.

### 7. Start the Frontend

```bash
npm run dev
```

Open:

```text
http://localhost:5173
```

The application should display an API Online indicator when
the backend is running and responding successfully.

### 8. Create a Production Frontend Build

```bash
npm run build
```

To preview the build locally:

```bash
npm run preview
```

The preview normally runs at:

```text
http://localhost:4173
```

If required, configure the backend's
`TRIPSENSE_ALLOWED_ORIGINS` environment variable to include
the preview origin before starting the backend.

Windows PowerShell example:

```powershell
$env:TRIPSENSE_ALLOWED_ORIGINS="http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173"
```

Environment variables must be set in the backend process
environment before the server starts.

## Testing and Quality Assurance

TripSense AI includes automated tests for the recommendation
engines, application services, REST API, and frontend.

### Test Summary

| Test Suite | Test Count |
|---|---:|
| Backend — Pytest | 674 |
| Frontend — Vitest | 67 |
| **Combined** | **741** |

The final development regression run was reported as passing,
along with frontend lint and production build checks.

### Backend Testing

From the project root:

```bash
python -m pytest -q
```

Backend tests cover:

- Destination recommendation.
- Budget estimation.
- Integrated trip planning.
- Food and nightlife recommendation.
- Transportation discovery.
- Routing success and fallback behavior.
- Itinerary generation.
- Input validation.
- REST API contracts.
- End-to-end application workflows.

### Frontend Testing

```bash
cd frontend
npm run test -- --run
```

Frontend tests cover:

- Currency and distance formatting.
- API request and error handling.
- Request timeout and cancellation behavior.
- Backend connection status.
- Reusable interface components.
- Form validation.
- Trip planning workflows.

### Frontend Lint and Build

```bash
npm run lint
npm run build
```

### Production Verification

The deployed application was tested for:

- Public accessibility.
- Backend connectivity.
- Cross-origin request handling.
- Direct navigation to application routes.
- Core travel planning workflows.
- Responsive layouts.
- Backend cold-start feedback.
- Error handling and manual retry.

## Performance

Frontend performance was evaluated using Google Lighthouse.

### Lighthouse Audit Results

| Category | Local Production Preview | Deployed Application |
|---|---:|---:|
| Performance | 96 | 100 |
| Accessibility | 96 | 96 |
| Best Practices | 100 | 100 |
| SEO | 91 | 91 |

The production audit was performed on the deployed dashboard
using the Lighthouse mobile navigation audit.

![Production Lighthouse Audit](docs/screenshots/lighthouse-production.png)

[View Local Lighthouse Audit](docs/screenshots/lighthouse-audit.png)

Lighthouse scores represent measurements from individual
frontend audit runs and may vary with network conditions,
device characteristics, and browser environment.

They do not establish backend latency, security compliance,
recommendation accuracy, or complete accessibility compliance.

## Deployment

TripSense AI uses independently deployed frontend and backend
services.

```mermaid
flowchart LR
    DEV["Developer"]
    GH["GitHub Repository"]
    V["Vercel — React Frontend"]
    R["Render — FastAPI Backend"]
    D[("CSV Datasets")]
    U["Public User"]
    O["OSRM"]

    DEV -->|Git Push| GH
    GH --> V
    GH --> R
    U --> V
    V <-->|HTTPS REST API| R
    R --> D
    R <-->|Optional Routing| O
```

### Frontend Deployment

| Configuration | Value |
|---|---|
| Platform | Vercel |
| Framework | Vite |
| Root directory | `frontend` |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |

Production environment variable:

```env
VITE_API_BASE_URL=https://tripsense-ai-api.onrender.com
```

### Backend Deployment

| Configuration | Value |
|---|---|
| Platform | Render |
| Runtime | Python |
| Dependency file | `requirements-prod.txt` |
| Health check | `/health` |

Build command:

```bash
pip install -r requirements-prod.txt
```

Start command:

```bash
uvicorn backend.main:application --host 0.0.0.0 --port $PORT
```

The backend's `TRIPSENSE_ALLOWED_ORIGINS` environment variable
controls permitted browser origins.

The production frontend origin is:

```text
https://trip-sense-ai.vercel.app
```

### Reliability Measures

- Backend health endpoint.
- Structured API error responses.
- Explicit CORS configuration.
- Frontend request cancellation.
- Default API request timeout of 120 seconds.
- Transportation recommendation timeout of 180 seconds.
- Slow-connection feedback.
- Manual connection retry.
- Geographic-distance fallback for unavailable external routes.

Free hosting can introduce cold starts. The application
provides connection feedback rather than attempting to
artificially keep the backend running.

## Documentation

| Document | Description |
|---|---|
| [Technical Architecture](docs/architecture.md) | System design and implementation |
| [System Architecture](docs/architecture/system-architecture.md) | Component relationships |
| [ML Pipeline](docs/architecture/ml-pipeline.md) | Recommendation methodology |
| [Data Pipeline](docs/architecture/data-pipeline.md) | Data collection and processing |
| [Itinerary Workflow](docs/architecture/itinerary-workflow.md) | Optimization approach |
| [Deployment Architecture](docs/architecture/deployment-architecture.md) | Production infrastructure |
| [Backend API](docs/backend_api.md) | Backend documentation |
| [Frontend Documentation](docs/frontend.md) | Frontend implementation |
| [Dataset Documentation](data/README.md) | Data sources and limitations |
| [OpenAPI Specification](docs/openapi.json) | Machine-readable API contract |
| [Sample Itinerary](data/examples/sample_itinerary.json) | Example itinerary response |

## Limitations

TripSense AI is a functional portfolio project with the
following known limitations:

- Detailed geographic data covers five pilot destinations.
- OpenStreetMap coverage and metadata completeness vary.
- Travel costs are illustrative estimates rather than
  verified booking prices.
- Restaurant opening hours and rental availability are not
  verified in real time.
- Recommendation evaluation uses manually prepared relevance
  judgments rather than independent real-user feedback.
- Itinerary optimization does not guarantee global optimality.
- Itinerary travel durations are heuristic estimates.
- Public OSRM routing availability is not guaranteed.
- Free backend hosting may introduce cold starts.
- The API does not implement user authentication or
  application-level rate limiting.
- Persistent user accounts and saved itineraries are not
  currently supported.

## Future Improvements

Potential extensions include:

- Expand geographic coverage to additional destinations.
- Integrate verified and regularly updated travel cost data.
- Collect real-user feedback for recommendation evaluation.
- Introduce user authentication and saved trip plans.
- Migrate suitable datasets to PostgreSQL and PostGIS.
- Incorporate opening-hours-aware itinerary scheduling.
- Support road-network-aware itinerary optimization.
- Introduce additional caching and API rate limiting.
- Add continuous integration for automated test execution.
- Improve monitoring and deployment observability.

## Data Attribution

Geographic data is derived from OpenStreetMap.

© OpenStreetMap contributors.

OpenStreetMap data is available under the Open Database
License (ODbL).

- [OpenStreetMap Copyright and License](https://www.openstreetmap.org/copyright)
- [OpenStreetMap](https://www.openstreetmap.org/)
- [Overpass API](https://wiki.openstreetmap.org/wiki/Overpass_API)
- [OSRM](https://project-osrm.org/)

The destination catalog and travel cost assumptions are
manually prepared project datasets.

Third-party data and services remain subject to their
respective licenses and usage policies.

## Author

**Souvik Ghosh**

Developer of TripSense AI.

Interests include machine learning, data processing,
recommendation systems, optimization algorithms, and
full-stack application development.

[GitHub Profile](https://github.com/souvik-1068)

---

<div align="center">

**TripSense AI**

Machine Learning · Geographic Data · Optimization · Full-Stack Development

[Explore the Live Application](https://trip-sense-ai.vercel.app/)

</div>