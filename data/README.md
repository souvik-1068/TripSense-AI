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