
# TripSense AI v2.0 — Requirements

## 1. Objective

Upgrade TripSense AI into an intelligent travel
planning platform with improved recommendation
quality, geographic coverage, itinerary optimization
and personalized planning.

## 2. Constraints

- Development budget: INR 0.
- Preserve the published v1.0.0 release.
- Keep production main stable during development.
- Use CPU-first local machine learning.
- Separate experimental and production dependencies.
- Verify free-tier service quotas before integration.

## 3. Mandatory Functional Requirements

- FR-01: Support at least 100 destinations.
- FR-02: Collect at least 50000 geographic records.
- FR-03: Cover at least 25 destinations in detail.
- FR-04: Implement PostgreSQL storage.
- FR-05: Implement geospatial proximity queries.
- FR-06: Implement BM25 recommendations.
- FR-07: Implement semantic recommendations.
- FR-08: Implement hybrid recommendation ranking.
- FR-09: Perform held-out model evaluation.
- FR-11: Implement constraint-aware itineraries.
- FR-12: Support reliable opening-hours constraints.
- FR-14: Implement secure user authentication.
- FR-15: Implement saved and editable trips.
- FR-16: Collect preferences and feedback.
- FR-21: Implement automated CI testing.
- FR-22: Publish a stable v2.0 release.

## 4. Conditional and Planned Requirements

- FR-10: ML budget prediction with reliable price data.
- FR-13: Conversational AI with grounded tool calling.
- FR-17: Weather forecast integration.
- FR-18: Weather-aware itinerary alternatives.
- FR-19: Group trip planning.
- FR-20: PDF itinerary export.

Conditional features require feasibility validation
before production deployment.

## 5. Non-Functional Requirements

- NFR-01: Zero paid service expenditure.
- NFR-02: Meet agreed performance targets.
- NFR-03: Remain within verified hosting limits.
- NFR-04: Input validation and authorization.
- NFR-05: User data privacy.
- NFR-06: Graceful external service failure.
- NFR-07: Preserve existing functionality.
- NFR-08: Modular and documented implementation.
- NFR-09: Versioned datasets and model artifacts.
- NFR-10: Preserve regression coverage.
- NFR-11: Accessible and responsive frontend.
- NFR-12: Transparent data and estimation limitations.
- NFR-13: Respect data and model licenses.
- NFR-14: Benchmark expanded datasets.
- NFR-15: Stable production release process.

## 6. ML Evaluation Requirements

Compare:

- Model A: TF-IDF baseline.
- Model B: BM25.
- Model C: Semantic embeddings.
- Model D: Hybrid ranking.
- Model E: Personalized ranking, if feasible.

Evaluation metrics:

- Precision@K
- Recall@K
- NDCG@K
- Catalog coverage
- Execution latency
- Memory consumption

Use held-out relevance judgments and avoid
evaluation leakage.

## 7. Provisional Performance Targets

- Module import: under 3 seconds.
- Planner initialization: under 500 milliseconds.
- Trip planning P95: under 200 milliseconds.
- Food discovery P95: under 200 milliseconds.
- Transport discovery P95: under 100 milliseconds.
- Transport comparison P95: under 50 milliseconds.
- Itinerary generation P95: under 1000 milliseconds.
- Production peak memory: under 80 percent of
  the verified hosting memory limit.

External network and LLM latency will be
evaluated separately.

## 8. Fallback Requirements

- Semantic failure: lexical recommendations.
- LLM failure: structured trip planner.
- Routing failure: labelled geographic estimates.
- Weather failure: standard itinerary.
- Solver failure: feasible or heuristic itinerary.
- Budget model failure: deterministic estimator.
- Insufficient feedback: non-personalized ranking.
- Database failure: controlled service error.
- Authentication failure: deny protected access.

## 9. Release Acceptance Criteria

- Mandatory requirements implemented and tested.
- Conditional requirements assessed for feasibility.
- Existing regression coverage preserved.
- No unresolved critical security defects.
- Performance and resource usage documented.
- Data sources and licenses documented.
- Production deployment verified.
- Total paid expenditure remains INR 0.
