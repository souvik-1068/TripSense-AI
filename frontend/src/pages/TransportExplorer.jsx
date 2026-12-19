
import { useState } from 'react'

import {
  Bike,
  Wallet,
  MapPin,
} from 'lucide-react'

import { travelApi } from '../api/travelApi'
import { useApiMutation } from '../hooks/useApiMutation'

import PageHeader from '../components/PageHeader'
import TransportSearchForm from '../components/TransportSearchForm'
import TransportCard from '../components/TransportCard'
import TransportCostComparison from '../components/TransportCostComparison'
import LoadingSpinner from '../components/LoadingSpinner'
import ErrorMessage from '../components/ErrorMessage'
import EmptyState from '../components/EmptyState'

import { formatLabel } from '../utils/formatters'

const tabs = [
  {
    key: 'discover',
    label: 'Discover transport',
    icon: Bike,
  },
  {
    key: 'compare',
    label: 'Compare costs',
    icon: Wallet,
  },
]

function TransportExplorer() {
  const [activeTab, setActiveTab] =
    useState('discover')

  const {
    data,
    loading,
    error,
    execute,
    retry,
  } = useApiMutation(travelApi.recommendTransport)

  const recommendations =
    data?.recommendations || []

  const successfulRoutes = recommendations.filter(
    (place) => place.route?.routing_available
  ).length

  return (
    <div>
      <PageHeader
        title="Transportation & Rentals"
        description="Discover local rentals, public transportation and estimated travel expenses."
      />

      <div
        role="group"
        aria-label="Transportation features"
        className="mb-6 grid gap-3 sm:grid-cols-2"
      >
        {tabs.map((tab) => {
          const Icon = tab.icon
          const selected = activeTab === tab.key

          return (
            <button
              key={tab.key}
              type="button"
              aria-pressed={selected}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-3 rounded-xl border p-4 text-left font-medium ${
                selected
                  ? 'border-teal-300 bg-teal-50 text-teal-800'
                  : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
              }`}
            >
              <Icon size={23} />
              {tab.label}
            </button>
          )
        })}
      </div>

      <div hidden={activeTab !== 'discover'}>

        <TransportSearchForm
          onSubmit={execute}
          loading={loading}
        />

        <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm leading-relaxed text-amber-900">
          Transportation locations use stored OpenStreetMap
          records. Rental availability, operating hours
          and prices are not verified. Optional road
          estimates use driving routes, not live traffic
          or public transport schedules.
        </p>

        <section
          aria-label="Transportation recommendations"
          aria-busy={loading}
          className="mt-8"
        >
          {loading ? (
            <LoadingSpinner message="Finding transportation and requested route estimates..." />

          ) : error ? (
            <ErrorMessage
              title="Unable to discover transportation"
              message={error}
              onRetry={retry}
            />

          ) : data ? (
            !data.coverage_available ? (
              <EmptyState
                icon={MapPin}
                title="Destination coverage unavailable"
                description={
                  data.message ||
                  'Transportation discovery is unavailable.'
                }
              />

            ) : (
              <>
                <h2 className="text-xl font-bold text-slate-900">
                  Transportation in {data.destination}
                </h2>

                <p className="mt-2 text-sm text-slate-500">
                  {recommendations.length} results
                  {' · '}
                  {data.radius_km} km radius
                  {' · '}
                  {formatLabel(data.ranking_method)} ranking
                </p>

                {data.routing_requested && (
                  <p className="mt-3 text-sm text-slate-600">
                    Road routing available for{' '}
                    {successfulRoutes} of{' '}
                    {data.routes_enriched || 0}{' '}
                    route-enriched results.
                  </p>
                )}

                {recommendations.length === 0 ? (
                  <div className="mt-5">
                    <EmptyState
                      title="No transportation found"
                      description="Try another category, increase the search radius or reset the coordinates."
                    />
                  </div>

                ) : (
                  <div className="mt-5 grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
                    {recommendations.map((place) => (
                      <TransportCard
                        key={place.place_id}
                        place={place}
                      />
                    ))}
                  </div>
                )}

                {data.message && (
                  <p className="mt-5 text-xs leading-relaxed text-slate-500">
                    {data.message}
                  </p>
                )}
              </>
            )

          ) : (
            <EmptyState
              icon={Bike}
              title="Find your local transportation"
              description="Choose a destination, location and transportation category to discover nearby rentals and transport services."
            />
          )}
        </section>

        <footer className="mt-8 space-y-2 text-xs text-slate-500">
          <p>
            Place data ©{' '}
            <a
              href="https://www.openstreetmap.org/copyright"
              target="_blank"
              rel="noopener noreferrer"
              className="text-teal-700 underline"
            >
              OpenStreetMap contributors
            </a>
            . Available under the Open Database License.
          </p>

          <p>
            Road routing provided by{' '}
            <a
              href="https://project-osrm.org/"
              target="_blank"
              rel="noopener noreferrer"
              className="text-teal-700 underline"
            >
              OSRM
            </a>
            .
          </p>
        </footer>

      </div>

      <div hidden={activeTab !== 'compare'}>
        <TransportCostComparison />
      </div>

    </div>
  )
}

export default TransportExplorer
