# Transport Recommendation and Routing Engine

## 1. Overview

The TripSense AI transportation subsystem provides geographic transport facility discovery, rental recommendations, optional road routing and illustrative transportation cost comparisons.

The subsystem combines OpenStreetMap data, geographic distance calculations, configurable ranking algorithms, OSRM routing and the existing budget estimation engine.

## 2. Data Source

Transportation records originate from OpenStreetMap through the Overpass API.

The pilot dataset covers:

- Goa
- Jaipur
- Manali
- Darjeeling
- Puri

The original dataset contains 597 transportation and rental candidate records before Phase 6 preprocessing.

The processed dataset is stored at:

`data/processed/transport_places.csv`

## 3. Data Preprocessing

The preprocessing pipeline performs:

- Supported category filtering.
- Identifier and destination validation.
- Geographic coordinate validation.
- Duplicate removal.
- Removal of unnamed rental providers.
- Retention of unnamed transport facilities.
- Generation of descriptive display names.
- Metadata availability analysis.
- Metadata completeness scoring.

Generated display names are explicitly identified and do not represent verified business names.

The preprocessing pipeline is implemented in:

`scripts/prepare_transport_data.py`

## 4. Supported Transport Categories

| Category | Description |
|---|---|
| motorcycle_rental | Motorcycle and scooter rental facilities |
| bicycle_rental | Bicycle rental facilities |
| car_rental | Car rental facilities |
| bus_stop | Bus stops |
| bus_station | Bus stations |
| station | Railway stations in the collected dataset |
| taxi | Taxi stands |

Category aliases simplify user-facing transport queries.

Motorcycle rental records do not guarantee that automatic scooters are available.

## 5. Recommendation Algorithm

The recommendation engine is implemented in:

`services/transport_recommender.py`

The recommendation pipeline consists of:

1. Input validation.
2. Destination filtering.
3. Category filtering.
4. Haversine distance calculation.
5. Search radius filtering.
6. Candidate ranking.
7. Deterministic sorting.
8. Top-N result selection.

### Distance-Based Ranking

Distance-based ranking prioritizes geographically nearby facilities using great-circle distance.

### Hybrid Ranking

Hybrid ranking combines proximity and metadata completeness using configurable weights.

Metadata completeness is calculated using the availability of recorded names, websites and opening hours.

Metadata completeness does not measure provider quality, customer satisfaction, safety or availability.

Distance-based ranking is the default in the TripPlanner transport interface.

## 6. Road Routing

Road routing is implemented in:

`services/routing_service.py`

The routing service uses the OSRM driving profile to obtain estimated road-network distances and driving durations.

OSRM requests use longitude-latitude coordinate ordering.

The service validates coordinates, request configuration and API responses.

### Failure Handling

When road routing is unavailable, the service returns a Haversine geographic distance fallback.

Unavailable road distances and driving durations are represented as null values rather than fabricated estimates.

### Caching

The routing service implements:

- Time-to-live caching.
- Bounded least-recently-used eviction.
- Directional route cache keys.
- Cache bypass functionality.
- Cache statistics.
- Cached response isolation.

The default cache lifetime is 3,600 seconds, with a maximum capacity of 256 cached routes.

## 7. Transport Cost Comparison

Transportation costs are calculated using the existing BudgetEstimator service.

Supported cost comparison modes are:

- Scooty.
- Public transportation.
- Taxi.

The comparison considers trip duration, traveler count, travel style, nightlife outings, intercity costs and budget buffers.

The underlying price profiles are illustrative and are not verified current market prices.

The lowest estimated cost mode is not necessarily the most suitable transportation option.

## 8. TripPlanner Integration

The central TripPlanner service exposes two transportation methods:

### discover_transport()

Discovers nearby mapped transportation facilities using destination, category, geographic coordinates, search radius and ranking preferences.

Optional road routing enrichment is disabled by default.

When enabled, routing is restricted to a limited number of top-ranked results.

### compare_transport_costs()

Compares estimated trip costs across scooty, public transportation and taxi modes.

Existing destination recommendation, budget estimation and food discovery functionality remains available.

## 9. Evaluation Methodology

The evaluation uses 15 manually constructed transport queries and four ranking configurations:

- Distance baseline.
- Hybrid with 90% proximity weight.
- Hybrid with 70% proximity weight.
- Hybrid with 50% proximity weight.

The evaluation generates 60 query-configuration records.

Metrics include:

- Query coverage.
- Mean recommendation distance.
- First-ranked result distance.
- Metadata completeness.
- Radius compliance.
- Top-K overlap with distance ranking.
- Local execution time.

Evaluation files:

- `data/evaluation/transport_evaluation_cases.csv`
- `data/evaluation/transport_evaluation_results.csv`
- `data/evaluation/transport_evaluation_summary.csv`

These metrics describe geographic and metadata trade-offs rather than independently validated user satisfaction.

## 10. Automated Testing

The transportation subsystem includes automated tests for:

- Transport recommendation.
- Dataset preprocessing.
- Geographic calculations.
- Input validation.
- API response validation.
- Network failure handling.
- Geographic fallback.
- TTL expiration.
- LRU eviction.
- JSON serialization.
- TripPlanner integration.
- Transportation cost comparison.

Routing tests use mocked API responses to avoid external network dependencies.

Run the complete test suite using:

`python -m pytest tests/ -q`

## 11. Reproducibility

Generate the processed transportation dataset:

`python scripts/prepare_transport_data.py`

Run the transportation evaluation:

`python -m scripts.evaluate_transport_recommender`

Run the automated tests:

`python -m pytest tests/ -q`

Exploratory analysis and experiments are available in:

`notebooks/06_transport_analysis.ipynb`

## 12. Limitations

- OpenStreetMap coverage varies by destination.
- Missing records do not establish real-world absence.
- Rental availability and prices are not verified.
- Recorded opening hours may be incomplete or outdated.
- Geographic distance does not represent road distance.
- OSRM driving estimates do not represent public transit journeys.
- Live traffic conditions are not modeled.
- Public transportation schedules and fares are unavailable.
- Metadata completeness is not a provider quality metric.
- Evaluation queries are manually constructed.
- Independent user relevance labels are unavailable.
- Public OSRM service availability is not guaranteed.
- Production concurrency and load behavior require further validation.

## 13. Future Improvements

- Expand transportation coverage.
- Collect verified rental price observations.
- Integrate public transportation schedules where available.
- Introduce route distance matrices.
- Optimize multi-stop daily itineraries.
- Validate recommendations through independent user feedback.
- Introduce production-ready routing infrastructure.

## 14. Attribution

Transportation data originates from OpenStreetMap contributors and is available under the Open Database License.

https://www.openstreetmap.org/copyright

Road routing is provided through the OSRM project.

https://project-osrm.org/

## 15. Actual Evaluation Results

| configuration | coverage | mean_distance_km | mean_first_distance_km | mean_metadata_score | radius_compliance | mean_top_k_overlap |
| --- | --- | --- | --- | --- | --- | --- |
| distance | 0.6667 | 1.4404 | 1.0211 | 0.3333 | 1.0 | 1.0 |
| hybrid_90 | 0.6667 | 1.4447 | 1.0211 | 0.34 | 1.0 | 0.98 |
| hybrid_70 | 0.6667 | 1.5019 | 1.3607 | 0.3667 | 1.0 | 0.94 |
| hybrid_50 | 0.6667 | 1.7028 | 1.3607 | 0.4133 | 1.0 | 0.84 |
