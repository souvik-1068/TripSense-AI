
import { lazy, Suspense } from 'react'

import {
  BrowserRouter,
  Routes,
  Route,
} from 'react-router-dom'

import AppLayout from './layouts/AppLayout'
import LoadingSpinner from './components/LoadingSpinner'

const Dashboard = lazy(() => import('./pages/Dashboard'))

const TripPlanner = lazy(() => import('./pages/TripPlanner'))

const Destinations = lazy(() => import('./pages/Destinations'))

const BudgetEstimator = lazy(() => import('./pages/BudgetEstimator'))

const PlacesExplorer = lazy(() => import('./pages/PlacesExplorer'))

const TransportExplorer = lazy(() => import('./pages/TransportExplorer'))

const ItineraryPlanner = lazy(() => import('./pages/ItineraryPlanner'))

const NotFound = lazy(() => import('./pages/NotFound'))

function App() {
  return (
    <BrowserRouter>
      <Suspense
        fallback={
          <LoadingSpinner message="Loading page..." />
        }
      >
        <Routes>
          <Route path="/" element={<AppLayout />}>

            <Route index element={<Dashboard />} />

            <Route
              path="plan"
              element={<TripPlanner />}
            />

            <Route
              path="destinations"
              element={<Destinations />}
            />

            <Route
              path="budget"
              element={<BudgetEstimator />}
            />

            <Route
              path="places"
              element={<PlacesExplorer />}
            />

            <Route
              path="transport"
              element={<TransportExplorer />}
            />

            <Route
              path="itinerary"
              element={<ItineraryPlanner />}
            />

            <Route path="*" element={<NotFound />} />

          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}

export default App
