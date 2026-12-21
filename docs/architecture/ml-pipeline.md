
# Machine Learning Recommendation Pipeline

```mermaid
flowchart TD
    A["Destination Catalog"]
    B["Category and Interest Features"]
    C["TF-IDF Vectorizer"]
    D["Destination Feature Matrix"]

    U["User Interests"]
    Q["Transform User Query"]
    S["Cosine Similarity"]

    T["Trip Duration Score"]
    O["Available OSM Destination Features"]
    R["Hybrid Recommendation Score"]
    F["Relevance and Budget Constraints"]
    K["Ranked Destination Recommendations"]
    P["TripPlanner Budget Evaluation"]

    A --> B --> C --> D
    U --> Q
    C --> Q
    D --> S
    Q --> S

    S --> R
    T --> R
    O --> R

    R --> F --> K --> P
```

## Recommendation Method

The destination recommendation engine uses content-based filtering.

TF-IDF converts destination descriptions and user interests into
numerical feature vectors. Cosine similarity measures their relevance.

## Baseline Ranking

Baseline Score =
0.85 × Text Similarity + 0.15 × Duration Score

## Hybrid Ranking

Hybrid Score =
0.70 × Text Similarity +
0.15 × Duration Score +
0.15 × OSM Score

When suitable OSM features are unavailable, the engine falls back
to baseline ranking.

## Place Recommendation

Food and nightlife recommendations combine textual relevance
with geographic proximity when both signals are available.

## Evaluation

The recommendation engine was evaluated using manually prepared
relevance judgments and automated regression tests.

## Limitations

- Ranking scores are not probabilities.
- Evaluation labels are not independent real-user feedback.
- The system does not use collaborative filtering.
- OSM feature coverage is available for five pilot destinations.
- Recommendation quality depends on available metadata.
