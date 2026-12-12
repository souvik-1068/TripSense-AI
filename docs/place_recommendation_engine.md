# TripSense AI — Place Recommendation Engine

## 1. Objective

The place recommendation engine provides personalized restaurant, café and nightlife recommendations using recorded OpenStreetMap establishment information, cuisine preferences and geographic proximity.

The engine combines content-based information retrieval with geographic filtering and weighted ranking.

## 2. Data Source

The establishment dataset is derived from OpenStreetMap records collected during Phase 2.

Source dataset:

`data/processed/places_cleaned.csv`

Recommendation dataset:

`data/processed/food_nightlife_places.csv`

The initial dataset covers Goa, Jaipur, Manali, Darjeeling and Puri.

OpenStreetMap data is attributed to OpenStreetMap contributors and is available under the Open Database License (ODbL).

## 3. Data Preparation

The preprocessing pipeline performs:

- Food and nightlife category filtering.
- Missing establishment name removal.
- Geographic coordinate validation.
- Duplicate record removal.
- Cuisine tag normalization.
- Metadata availability analysis.
- Combined text feature generation.

The reproducible preprocessing script is:

`scripts/prepare_food_places.py`

## 4. Supported Categories

- Restaurants
- Cafés
- Fast-food establishments
- Bars
- Pubs
- Nightclubs

Grouped searches support food, nightlife and all establishment categories.

## 5. Recommendation Methodology

### Content-Based Ranking

TF-IDF vectorization converts establishment categories and cuisine descriptions into numerical feature vectors.

The vectorizer uses unigrams and bigrams.

Cosine similarity measures lexical relevance between user preferences and establishment features.

### Geographic Ranking

The Haversine formula calculates great-circle distance between the traveler and an establishment.

Candidates outside the specified search radius are excluded.

The proximity score is calculated as:

`proximity_score = max(0, 1 - distance_km / radius_km)`

### Hybrid Ranking

The initial hybrid ranking configuration combines text relevance and geographic proximity:

`final_score = 0.7 * text_score + 0.3 * proximity_score`

The default weighting is provisional and is not claimed to be optimal for real-world traveler satisfaction.

When only preferences are provided, the hybrid method falls back to content-based ranking.

When only coordinates are provided, it falls back to distance-based ranking.

## 6. Cuisine Preference Matching

The engine supports:

- Positive lexical similarity.
- Optional strict cuisine word matching.
- Optional zero-relevance fallback recommendations.

Strict matching requires every requested word to appear in the recorded cuisine tags.

This is lexical matching rather than semantic understanding, exact cuisine phrase matching or dietary safety verification.

## 7. Model Persistence

The fitted TF-IDF vectorizer, sparse feature matrix and establishment dataset can be saved using Joblib.

Generated model artifact:

`ml/saved_models/place_recommender.joblib`

The artifact can be regenerated from the processed dataset and is excluded from version control.

Only trusted Joblib artifacts should be loaded.

## 8. Evaluation

Six ranking configurations are evaluated:

| Configuration | Text weight | Distance weight |
|---|---:|---:|
| Content | 1.0 | 0.0 |
| Distance | 0.0 | 1.0 |
| Hybrid 30 | 0.3 | 0.7 |
| Hybrid 50 | 0.5 | 0.5 |
| Hybrid 70 | 0.7 | 0.3 |
| Hybrid 90 | 0.9 | 0.1 |

Evaluation metrics include:

- Precision@5
- Recall@5
- NDCG@5
- Average geographic distance
- Search radius compliance
- Result coverage

The evaluation uses ten manually constructed queries and recorded cuisine tags as proxy relevance labels.

Evaluation files:

- `data/evaluation/place_recommendation_cases.csv`
- `data/evaluation/place_evaluation_results.csv`
- `data/evaluation/place_evaluation_summary.csv`

Queries without known relevant candidates are reported separately.

Because the relevance labels are derived from features used by the recommendation engine, the evaluation measures lexical retrieval behavior rather than independently validated user satisfaction.

## 9. TripPlanner Integration

The `TripPlanner.discover_places()` method integrates establishment discovery into the existing travel planning service.

It returns separate recommendation groups for restaurants, cafés and nightlife establishments.

The place recommendation model uses lazy initialization to avoid unnecessary fitting during destination-only requests.

Responses are converted into JSON-compatible Python objects for future FastAPI integration.

## 10. Automated Testing

Phase 5 introduces 62 automated test cases:

- Place recommendation engine: 42 tests.
- Preprocessing pipeline: 7 tests.
- Place discovery integration: 13 tests.

The combined project test suite contains 126 expected test cases.

Controlled synthetic fixtures are used to validate ranking, filtering, geographic distance and model persistence. Integration tests also exercise the collected establishment dataset.

## 11. Execution Instructions

```bash
python scripts/prepare_food_places.py
python -m ml.place_recommender
python scripts/evaluate_place_recommender.py
python -m services.trip_planner
python -m pytest tests/ -v
```

## 12. Limitations

- OpenStreetMap establishment coverage varies across destinations.
- Missing cuisine tags may hide relevant establishments.
- Customer ratings and menu prices are unavailable.
- Recorded opening hours do not establish current opening status.
- Metadata completeness is not a measure of establishment quality.
- Haversine distance does not represent road distance or travel time.
- Evaluation queries are manually constructed.
- Independent traveler relevance judgments are unavailable.
- The default hybrid ranking weights require further validation.

## 13. Future Improvements

- Expand establishment coverage across additional destinations.
- Collect independently labeled recommendation evaluation data.
- Introduce cuisine synonym normalization.
- Improve multilingual preference matching.
- Integrate road-network distance and travel-time estimates.
- Incorporate verified establishment information where available.
- Develop personalized ranking using real user feedback.