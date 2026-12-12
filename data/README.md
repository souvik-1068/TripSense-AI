# TripSense AI — Dataset Documentation

## Data Sources

### OpenStreetMap

- Source: https://www.openstreetmap.org/
- Collection method: Overpass API
- API endpoint: https://overpass-api.de/api/interpreter
- License: Open Database License (ODbL) 1.0
- Attribution: © OpenStreetMap contributors
- Copyright information: https://www.openstreetmap.org/copyright
- License: https://opendatacommons.org/licenses/odbl/1-0/

## Pilot Destinations

Puri, North Goa, Jaipur, Manali and Darjeeling.

## Dataset Files

- `raw/destinations.csv`: Manually constructed prototype dataset containing illustrative budget estimates.
- `raw/osm/`: Cached original API responses, queries and retrieval timestamps.
- `raw/places_raw.csv`: Extracted OpenStreetMap records.
- `processed/places_cleaned.csv`: Cleaned and categorized place records.
- `processed/destination_features.csv`: Aggregated destination-level features.

## Data Processing

The preprocessing pipeline validates geographical coordinates, removes repeated place identifiers, standardizes text and groups place categories.

## Limitations

- OpenStreetMap coverage varies between destinations.
- Missing information does not establish that a service is unavailable.
- Search regions are approximate and do not represent complete administrative boundaries.
- Ratings, current prices, rental availability and public transport schedules are not guaranteed to be available.
- Prototype budget values are illustrative and must not be treated as verified travel expenditure data.

## Licensing

OpenStreetMap-derived datasets are made available under ODbL 1.0. Attribution and applicable share-alike requirements must be preserved when distributing these datasets.


## Travel Cost Data

### travel_costs.csv

Contains illustrative travel expense profiles for
five Indian destinations.

All prices are expressed in INR.

| Field | Unit |
|---|---|
| destination | Destination name |
| hotel_per_night | Per room per night |
| food_per_day | Per person per day |
| scooty_per_day | Per vehicle per day |
| fuel_per_day | Per vehicle per day |
| public_transport_per_day | Per person per day |
| taxi_per_day | Per vehicle per day |
| activity_per_day | Per person per day |
| nightlife_per_outing | Per person per outing |
| price_status | Price provenance status |

These values are manually constructed for development
and functional testing. They are not verified market
prices or OpenStreetMap-derived price information.

### price_observations.csv

Reserved for future collection of real-world
travel price observations.

The schema records:

- Destination
- Cost category
- Provider
- Price in INR
- Pricing unit
- Travel style
- Observation date
- Service date
- Source URL
- Additional notes

Verified observations will be maintained separately
from illustrative development data.

The current observation dataset contains no
verified price records.


## Phase 5 — Food and Nightlife Establishment Dataset

### Processed Recommendation Dataset

File: `data/processed/food_nightlife_places.csv`

This dataset is derived from the cleaned OpenStreetMap establishment records collected during Phase 2.

The dataset contains named food and nightlife establishments with valid geographic coordinates.

### Dataset Schema

| Column | Description |
|---|---|
| place_id | OpenStreetMap element identifier |
| destination | Destination name |
| name | Recorded establishment name |
| category | Establishment category |
| category_group | Food or nightlife grouping |
| latitude | Geographic latitude |
| longitude | Geographic longitude |
| cuisine | Original recorded cuisine tags |
| cuisine_clean | Normalized cuisine text |
| opening_hours | Recorded opening-hours metadata |
| website | Recorded establishment website |
| has_cuisine | Cuisine information availability |
| has_website | Website information availability |
| has_opening_hours | Opening-hours information availability |
| metadata_score | Metadata completeness score |
| combined_features | Text features used for TF-IDF |
| source | Original data source |
| retrieved_at | Data retrieval timestamp |

### Preprocessing

The processed dataset can be regenerated using:

```bash
python scripts/prepare_food_places.py
```

Unnamed establishments, invalid coordinates and duplicate records are excluded from the recommendation dataset.

The original cleaned dataset is retained.

### Evaluation Datasets

- `evaluation/place_recommendation_cases.csv`: manually constructed recommendation queries.
- `evaluation/place_evaluation_results.csv`: per-query ranking evaluation results.
- `evaluation/place_evaluation_summary.csv`: aggregated evaluation metrics.

The evaluation uses recorded cuisine tags as proxy relevance labels. These labels are not independent human judgments.

### Data Attribution

Source: OpenStreetMap contributors.

License: Open Database License (ODbL).

https://www.openstreetmap.org/copyright

### Data Limitations

Establishment coverage, cuisine tags, websites and opening-hours information may be incomplete or outdated.

Customer ratings, menu prices and live establishment availability are not provided.

Missing records do not establish that an establishment or service is unavailable in the real world.