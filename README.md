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

## Author

Souvik