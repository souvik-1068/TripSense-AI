# Itinerary Optimization Engine

## 1. Overview

The TripSense AI itinerary optimization engine generates personalized, time-constrained multi-day travel itineraries using OpenStreetMap attraction data, content-based recommendation and route optimization algorithms.

The engine is integrated into the central TripPlanner service.

## 2. Data

**Source:** OpenStreetMap via Overpass API.

**Processed dataset:** `data/processed/attraction_places.csv`

Pilot destinations:

- Puri
- Goa
- Jaipur
- Manali
- Darjeeling

Attraction preprocessing includes category filtering, coordinate validation, duplicate removal, interest feature generation, estimated visit durations and metadata completeness scoring.

OpenStreetMap data is available under the Open Database License (ODbL). Attribution: © OpenStreetMap contributors.

## 3. Personalized Ranking

The engine uses TF-IDF vectorization and cosine similarity to measure attraction relevance to user interests.

Geographic proximity is incorporated through a weighted hybrid ranking score.

Default weights:

- Text relevance: 80%
- Geographic proximity: 20%

The engine also supports content-only and distance-only ranking.

## 4. Route Optimization

Supported algorithms:

- Original-order baseline
- Nearest neighbor
- Nearest neighbor with 2-opt
- Exact TSP for small instances

The default route optimizer is nearest neighbor followed by 2-opt improvement.

Exact TSP is restricted to small instances because its computational complexity grows factorially.

Distances are calculated using the Haversine formula.

## 5. Multi-Day Allocation

Attractions are allocated using ranked greedy selection with route feasibility checks.

Constraints include daily time limits, maximum attractions per day, transportation mode, visit durations, meal and rest breaks, and duplicate prevention.

The engine accounts for scheduled and unscheduled candidates.

## 6. Detailed Scheduling

Daily schedules contain chronological travel, attraction visit and break events.

Each populated day starts and ends at the supplied accommodation or reference coordinates.

Break placement attempts to minimize deviation from the preferred break time.

## 7. Service Interface

The public integration method is:

`TripPlanner.generate_itinerary()`

The itinerary optimizer is initialized lazily and supports dependency injection.

Responses contain request details, coverage information, summary statistics, daily schedules, unscheduled attractions, methodology and limitations.

## 8. Evaluation

Evaluation script:

`scripts/evaluate_itinerary_optimizer.py`

Generated evaluation files:

- `data/evaluation/itinerary_route_evaluation.csv`
- `data/evaluation/itinerary_route_summary.csv`
- `data/evaluation/itinerary_planning_evaluation.csv`

Metrics include route distance reduction, optimality gap, runtime, route validity, scheduling rate, time utilization and constraint compliance.

Evaluation uses reproducible attraction samples and controlled itinerary requests.

## 9. Automated Testing

Relevant test files:

- `tests/test_prepare_attraction_data.py`
- `tests/test_itinerary_optimizer.py`
- `tests/test_itinerary_integration.py`

Tests cover preprocessing, distance calculations, route optimization, ranking, allocation, scheduling, request validation, response validation, JSON compatibility and TripPlanner integration.

Run the complete regression suite with:

`python -m pytest tests/ -q`

## 10. Limitations

- Travel-time estimates are heuristic and do not incorporate live traffic or public transportation schedules.
- Attraction visit durations are category-based estimates.
- Opening hours and entry fees are not verified or enforced.
- Geographic distances do not represent actual road distances.
- Multi-day allocation does not guarantee global optimality.
- OpenStreetMap coverage varies across destinations.
- Independent traveler relevance judgments are unavailable.
- Attraction entry fees are not synchronized with the budget estimator.

## 11. Future Improvements

Potential improvements include road-network distance matrices, verified opening-hour constraints, attraction price integration and user-feedback-based recommendation evaluation.
