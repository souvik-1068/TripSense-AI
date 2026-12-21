
# Production Deployment Architecture

```mermaid
flowchart TD
    DEV["Developer — Local Environment"]
    GH["GitHub Repository"]

    DEV -->|Git Push| GH

    GH -->|Frontend Deployment| V
    GH -->|Backend Deployment| R

    subgraph VERCEL["Vercel"]
        V["React Production Build"]
        SPA["Single Page Application"]
        V --> SPA
    end

    subgraph RENDER["Render"]
        R["Python Runtime"]
        UV["Uvicorn"]
        F["FastAPI Application"]
        D["Local CSV Datasets"]

        R --> UV --> F
        F --> D
    end

    U["Public User"]
    U -->|HTTPS| SPA
    SPA <-->|REST API / HTTPS| F

    F <-->|Optional Routing Requests| O["OSRM"]
    SPA --> M["OpenStreetMap Tiles"]
```

## Production Services

| Component | Hosting |
|---|---|
| React frontend | Vercel |
| FastAPI backend | Render |
| Source control | GitHub |
| Geographic data | OpenStreetMap |
| Optional routing | OSRM |

## Public URLs

Frontend:
https://trip-sense-ai.vercel.app/

Backend:
https://tripsense-ai-api.onrender.com/

API Documentation:
https://tripsense-ai-api.onrender.com/docs

## Production Configuration

- Environment-based frontend API URL.
- Explicit CORS origin configuration.
- Backend health endpoint.
- SPA route rewrites.
- Request timeout and cancellation handling.
- Backend connection status and manual retry.

## Hosting Limitations

The application uses free hosting tiers.

Backend cold starts may occur after inactivity. The frontend
provides connection feedback and extended request timeouts.

The API is publicly accessible and does not currently implement
authentication or application-level rate limiting.
