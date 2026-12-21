
# Itinerary Optimization Workflow

```mermaid
flowchart TD
    A["User Trip Preferences"]
    B["Load Mapped Attractions"]
    C["Filter by Destination and Radius"]
    D["Rank by Relevance and Proximity"]
    E["Initialize Daily Schedule"]
    F["Select Candidate Attraction"]
    G["Nearest Neighbor Route"]
    H["2-opt Route Improvement"]
    I["Estimate Travel and Visit Duration"]
    J{"Fits Daily Constraints?"}
    K["Accept Candidate"]
    L["Skip Candidate for Current Day"]
    M{"More Candidates?"}
    N["Insert Break and Return Travel"]
    O{"More Trip Days?"}
    P["Generate Timeline and Map Data"]
    Q["Return Itinerary and Unscheduled Places"]

    A --> B --> C --> D --> E
    E --> F --> G --> H --> I --> J

    J -->|Yes| K
    J -->|No| L

    K --> M
    L --> M

    M -->|Yes| F
    M -->|No| N

    N --> O
    O -->|Yes| E
    O -->|No| P --> Q
```

## Optimization Method

The itinerary optimizer uses ranked greedy attraction allocation,
nearest-neighbor route construction and 2-opt route improvement.

## Constraints

- Requested number of trip days.
- Daily available time.
- Maximum attractions per day.
- Estimated travel duration.
- Estimated attraction visit duration.
- Preferred break time and duration.
- Return to the accommodation location.
- No duplicate scheduled attractions.

## Distance Calculation

Geographic distance is calculated using the Haversine formula.

Travel durations are estimated using transport-specific speed,
distance adjustment and overhead assumptions.

## Output

- Daily attraction schedules.
- Estimated travel and visit durations.
- Break periods.
- Geographic route visualization.
- Unscheduled attractions.
- Methodology and limitations.

## Limitations

The algorithm is heuristic and does not guarantee global optimality.

It does not verify real-time traffic, attraction opening hours,
ticket availability or actual road-network travel times.
