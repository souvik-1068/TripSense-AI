
# TripSense AI — System Architecture

```mermaid
flowchart TD
    U["User / Web Browser"]

    subgraph FE["Frontend — Vercel"]
        R["React + Vite"]
        UI["Tailwind CSS"]
        CH["Recharts"]
        MAP["Leaflet Maps"]
        API["Fetch API Client"]

        R --- UI
        R --- CH
        R --- MAP
        R --> API
    end

    subgraph BE["Backend — Render"]
        F["FastAPI REST API"]
        V["Pydantic Validation"]
        E["Error Handling and CORS"]
        TP["TripPlanner Service"]

        F --- V
        F --- E
        F --> TP

        TP --> DR["Destination Recommender"]
        TP --> BU["Budget Estimator"]
        TP --> PR["Place Recommender"]
        TP --> TR["Transport Recommender"]
        TP --> IT["Itinerary Optimizer"]
        TP --> RS["Routing Service"]
    end

    subgraph DATA["Local Data Layer"]
        D1["Destination Catalog"]
        D2["Destination Features"]
        D3["Travel Cost Dataset"]
        D4["Food and Nightlife Dataset"]
        D5["Transport Dataset"]
        D6["Attraction Dataset"]
    end

    U --> R
    API <-->|HTTPS / JSON| F

    DR --> D1
    DR --> D2
    BU --> D3
    PR --> D4
    TR --> D5
    IT --> D6

    RS <-->|Driving Route Request| OSRM["Public OSRM Service"]
    MAP --> OSM["OpenStreetMap Tiles"]
```

## Architecture Overview

TripSense AI follows a modular client-server architecture.

- The React frontend provides interactive travel planning interfaces.
- FastAPI exposes REST endpoints and validates incoming requests.
- TripPlanner coordinates recommendation, budgeting, discovery and itinerary services.
- Scikit-learn supports content-based recommendation.
- Processed CSV datasets provide local data access.
- OSRM provides optional driving-route information.
- Leaflet displays itinerary locations using OpenStreetMap tiles.

## Design Decisions

- Frontend and backend are independently deployed.
- Recommendation services are separated from presentation logic.
- Local CSV datasets avoid database hosting costs.
- External routing failures use a geographic-distance fallback.
- The application does not require paid AI APIs.

## Limitations

- The API is public and does not currently implement authentication.
- Dataset coverage varies by destination.
- Travel costs are illustrative estimates.
- The free backend hosting tier may experience cold starts.
