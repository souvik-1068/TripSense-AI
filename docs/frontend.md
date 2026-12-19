# TripSense AI — Frontend Documentation

## Overview

The TripSense AI frontend is a responsive React application that connects to the FastAPI backend to provide personalized travel recommendations, budget estimation, local place discovery, transportation recommendations and itinerary generation.

## Technology Stack

- React
- Vite
- JavaScript
- Tailwind CSS
- React Router
- Lucide React
- Recharts
- Leaflet and React Leaflet
- Fetch API
- Vitest
- React Testing Library
- Oxlint

## Application Pages

| Route | Feature |
|---|---|
| `/` | Dashboard and API status |
| `/plan` | Personalized destination recommendations |
| `/destinations` | Destination catalog and filters |
| `/budget` | Budget estimation and expense visualization |
| `/places` | Restaurant, cafe and nightlife discovery |
| `/transport` | Transportation and rental discovery |
| `/itinerary` | Multi-day itinerary generation and maps |

## Running the Application

Start the backend from the project root:

```powershell
python -m uvicorn backend.main:application --reload
```

Start the frontend from a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Frontend URL: http://localhost:5173

Backend API documentation: http://127.0.0.1:8000/docs

## Environment Configuration

Create a frontend `.env` file using `.env.example`.

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

The API base URL is configured through Vite environment variables.

## Frontend Architecture

- `src/api`: Centralized API client and endpoint functions.
- `src/components`: Reusable forms, cards, charts, maps and feedback components.
- `src/pages`: Application pages.
- `src/layouts`: Shared application layout.
- `src/hooks`: Reusable API request management.
- `src/constants`: Navigation and travel configuration.
- `src/utils`: Formatting and utility functions.
- `src/tests`: Automated frontend tests.

## Reliability and Performance

The frontend implements request cancellation, request timeouts, API error handling, retry functionality, loading states, empty states, route-level lazy loading and a React error boundary.

## Testing

```powershell
npm test
npm run lint
npm run build
```

Interactive testing mode:

```powershell
npm run test:watch
```

## Limitations

- Detailed travel services cover five pilot destinations: Puri, Goa, Jaipur, Manali and Darjeeling.
- Travel prices are illustrative estimates.
- OpenStreetMap coverage and metadata may be incomplete.
- Restaurant ratings, menus and live opening status are not verified.
- Rental availability and transportation schedules are not verified.
- Itinerary travel times and attraction visit durations are heuristic estimates.
- Map lines represent geographic connections rather than navigable road routes.
- External map tiles require internet connectivity.
- Trip preferences are not persisted across sessions or synchronized across all pages.
- Public mapping and routing services are subject to their respective usage policies.

## Data Attribution

OpenStreetMap data is provided by OpenStreetMap contributors under the Open Database License.

Attribution: https://www.openstreetmap.org/copyright