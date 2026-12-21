
# Data Collection and Processing Pipeline

```mermaid
flowchart TD
    A["OpenStreetMap"]
    B["Overpass API"]
    C["collect_osm_data.py"]
    D["places_raw.csv"]
    E["preprocess_data.py"]
    F["Data Cleaning and Normalization"]
    G["Category Grouping"]
    H["places_cleaned.csv"]

    A --> B --> C --> D --> E
    E --> F --> G --> H

    H --> I["Destination Feature Aggregation"]
    H --> J["Food and Nightlife Preparation"]
    H --> K["Transport Data Preparation"]
    H --> L["Attraction Data Preparation"]

    I --> M["destination_features.csv"]
    J --> N["food_nightlife_places.csv"]
    K --> O["transport_places.csv"]
    L --> P["attraction_places.csv"]

    Q["Manual Destination Catalog"]
    R["destinations.csv"]
    S["Manual Travel Cost Assumptions"]
    T["travel_costs.csv"]

    Q --> R
    S --> T

    M --> U["Recommendation Services"]
    N --> U
    O --> U
    P --> U
    R --> U
    T --> U
```

## Data Sources

- OpenStreetMap geographic data collected through Overpass API.
- Manually prepared destination catalog.
- Illustrative travel cost assumptions.

## Original OSM Collection

| Destination | Raw Records |
|---|---:|
| Goa | 2955 |
| Jaipur | 1365 |
| Manali | 428 |
| Darjeeling | 260 |
| Puri | 95 |
| Total | 5103 |

## Processing Operations

- Data cleaning and normalization.
- Geographic coordinate handling.
- Place category grouping.
- Metadata preparation.
- Destination-level feature aggregation.
- Feature-specific dataset preparation.

## Attribution

OpenStreetMap data © OpenStreetMap contributors.

OpenStreetMap data is available under the Open Database License.

https://www.openstreetmap.org/copyright

## Limitations

- Mapping coverage is incomplete and geographically uneven.
- Collection radii differ between destinations.
- Raw records are not independent ML training examples.
- Rental availability and opening hours are not verified live.
- Travel cost assumptions are illustrative rather than market quotes.
